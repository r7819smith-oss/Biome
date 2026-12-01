import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biome.config import CONFIG_DIR, PLATFORM_FILES, detect_platform, find_scsynth, load_config, merge


class MergeTests(unittest.TestCase):
    def test_nested_values_merge_and_others_replace(self):
        base = {"audio": {"sample_rate": 48000, "device": None}, "profile": "standard"}
        overlay = {"audio": {"device": "X"}, "profile": "low_power", "_note": "ignored"}
        result = merge(base, overlay)
        self.assertEqual(result, {"audio": {"sample_rate": 48000, "device": "X"}, "profile": "low_power"})
        self.assertIsNone(base["audio"]["device"], "base must not be modified")


class RepositoryConfigTests(unittest.TestCase):
    def test_every_platform_file_is_valid_json_object(self):
        for name in ["defaults.json", *PLATFORM_FILES.values()]:
            with (CONFIG_DIR / name).open(encoding="utf-8") as f:
                self.assertIsInstance(json.load(f), dict, name)

    def test_each_platform_loads_with_safe_audio_defaults(self):
        for platform_name in PLATFORM_FILES:
            config = load_config(platform_name, use_user_settings=False)
            self.assertEqual(config["platform"], platform_name)
            self.assertEqual(config["audio"]["sample_rate"], 48000)
            self.assertLessEqual(config["audio"]["initial_master_db"], -12.0)
            self.assertLess(config["audio"]["limiter_ceiling_db"], 0.0)
            self.assertNotEqual(config["engine"]["scsynth_port"], 57110,
                                "must not clash with a SuperCollider IDE session")


class PlatformDetectionTests(unittest.TestCase):
    def test_environment_override(self):
        with mock.patch.dict(os.environ, {"BIOME_PLATFORM": "macos"}):
            self.assertEqual(detect_platform(), "macos")

    def test_invalid_override_is_rejected(self):
        with mock.patch.dict(os.environ, {"BIOME_PLATFORM": "windows"}):
            with self.assertRaises(ValueError):
                detect_platform()

    def test_darwin_maps_to_macos(self):
        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch("biome.config.platform.system", return_value="Darwin"):
            self.assertEqual(detect_platform(), "macos")


class FindScsynthTests(unittest.TestCase):
    def test_returns_first_existing_path_or_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "scsynth"
            real.write_text("")
            config = {"engine": {"scsynth_paths": [str(Path(tmp) / "missing"), str(real)]}}
            self.assertEqual(find_scsynth(config), real)
            config["engine"]["scsynth_paths"] = [str(Path(tmp) / "missing")]
            self.assertIsNone(find_scsynth(config))


class UserSettingsTests(unittest.TestCase):
    def test_saved_device_is_applied_and_can_be_cleared(self):
        from biome.config import save_user_settings
        with tempfile.TemporaryDirectory() as tmp:
            settings = Path(tmp) / "BIOME" / "settings.json"
            with mock.patch.dict(os.environ, {"BIOME_SETTINGS": str(settings)}):
                save_user_settings({"audio": {"device": "USB Audio CODEC"}}, "macos")
                config = load_config("macos")
                self.assertEqual(config["audio"]["device"], "USB Audio CODEC")
                self.assertEqual(config["audio"]["sample_rate"], 48000, "other values kept")
                save_user_settings({"audio": {"device": None}}, "macos")
                self.assertIsNone(load_config("macos")["audio"]["device"])

    def test_damaged_settings_file_gives_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings = Path(tmp) / "settings.json"
            settings.write_text("{not json")
            with mock.patch.dict(os.environ, {"BIOME_SETTINGS": str(settings)}):
                with self.assertRaisesRegex(ValueError, "damaged"):
                    load_config("macos")


if __name__ == "__main__":
    unittest.main()
