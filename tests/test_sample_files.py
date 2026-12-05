"""Renaming sounds and moving them to the Trash (SL-D follow-up)."""

import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.core.recorder import FileEditor, check_name
from biome.hal import trash
from test_gui import HAVE_QT
from test_samples import wav


def finish(editor, timeout=5.0):
    end = time.monotonic() + timeout
    while editor.busy and time.monotonic() < end:
        editor.poll()
        time.sleep(0.01)


class NameTests(unittest.TestCase):
    def test_names(self):
        self.assertEqual(check_name("  rain   on roof "), "rain on roof")
        for bad in ("", "   ", "a/b", "a:b", ".hidden", "x" * 121):
            with self.assertRaises(ValueError):
                check_name(bad)


class TrashTests(unittest.TestCase):
    def test_freedesktop_trash_remembers_where_it_came_from(self):
        home = Path(tempfile.mkdtemp())
        a = wav(home / "Music" / "rain drops.wav")
        b = wav(home / "Other" / "rain drops.wav")
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": ""}):
            trash.move_to_trash(a, platform="linux", home=home)
            trash.move_to_trash(b, platform="linux", home=home)
        files = home / ".local" / "share" / "Trash" / "files"
        self.assertFalse(a.exists())
        self.assertEqual(sorted(p.name for p in files.iterdir()),
                         ["rain drops 2.wav", "rain drops.wav"])
        info = (home / ".local/share/Trash/info/rain drops.wav.trashinfo").read_text()
        self.assertIn("[Trash Info]", info)
        self.assertIn(f"Path={a.resolve()}", unquote(info))

    def test_mac_asks_finder_with_the_path_as_an_argument(self):
        path = wav(Path(tempfile.mkdtemp()) / "x's \"odd\" name.wav")
        done = mock.Mock(returncode=0, stderr="")
        with mock.patch.object(trash.subprocess, "run", return_value=done) as run:
            trash.move_to_trash(path, platform="darwin")
        argv = run.call_args[0][0]
        self.assertEqual(argv[0], "osascript")
        self.assertEqual(argv[-1], str(path.resolve()))          # never inside the script
        self.assertNotIn(path.name, " ".join(argv[:-1]))
        refused = mock.Mock(returncode=1, stderr="execution error: Not authorized (-1743)")
        with mock.patch.object(trash.subprocess, "run", return_value=refused):
            with self.assertRaises(trash.TrashError) as ctx:
                trash.move_to_trash(path, platform="darwin")
        self.assertIn("Automation", str(ctx.exception))

    def test_missing_file(self):
        with self.assertRaises(trash.TrashError):
            trash.move_to_trash(Path(tempfile.mkdtemp()) / "gone.wav", platform="linux")


class EditorTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.messages, self.done, self.trashed = [], [], []
        self.e = FileEditor(log=self.messages.append, on_done=lambda: self.done.append(1),
                            trash=self.trashed.append)

    def test_rename_keeps_the_extension(self):
        a = wav(self.dir / "Take 1.wav")
        self.assertTrue(self.e.rename(a, "Kalimba"))
        finish(self.e)
        self.assertTrue((self.dir / "Kalimba.wav").exists())
        self.assertFalse(a.exists())
        self.assertEqual(self.messages[-1], "Renamed Take 1 to Kalimba.")
        self.assertEqual(self.done, [1])

    def test_rename_does_not_overwrite(self):
        a, _ = wav(self.dir / "a.wav"), wav(self.dir / "b.wav")
        self.assertFalse(self.e.rename(a, "b"))
        self.assertIn("b.wav is already there", self.messages[-1])
        self.assertFalse(self.e.rename(a, "x/y"))
        self.assertTrue(a.exists())

    def test_change_of_case_only(self):
        a = wav(self.dir / "rain.wav")
        self.assertTrue(self.e.rename(a, "Rain"))
        finish(self.e)
        self.assertEqual([p.name for p in self.dir.iterdir()], ["Rain.wav"])

    def test_delete_goes_to_the_trash(self):
        a = wav(self.dir / "a.wav")
        self.assertTrue(self.e.delete(a))
        finish(self.e)
        self.assertEqual(self.trashed, [a])
        self.assertEqual(self.messages[-1], "Moved a.wav to the Trash.")

    def test_trash_failure_is_reported(self):
        def refuse(path):
            raise trash.TrashError("Finder did not answer")
        e = FileEditor(log=self.messages.append, trash=refuse)
        e.delete(wav(self.dir / "a.wav"))
        finish(e)
        self.assertEqual(self.messages[-1], "Cannot delete a: Finder did not answer.")


@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class SamplesPageEditTests(unittest.TestCase):
    def setUp(self):
        from PySide6.QtWidgets import QApplication
        from biome.config import load_config
        from biome.core.control import ControlThread
        from biome.hal.controllers import load_profiles
        from biome.hal.midi import MidiManager
        from biome.ui.window import MainWindow
        from test_midi import ROY_INPUTS, ROY_OUTPUTS, FakeBackend
        from test_session import FakeEngine
        self.app = QApplication.instance() or QApplication([])
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "BIOME Samples"
        wav(self.root / "Recorded" / "Recording 1.wav")
        wav(self.root / "Textures" / "hum.wav")
        demo = self.tmp / "demo"
        wav(demo / "Bloom.wav")
        self.env = mock.patch.dict(os.environ, {"BIOME_SAMPLES": str(self.root),
                                                "BIOME_SETTINGS": str(self.tmp / "s.json")})
        self.env.start()
        config = load_config()
        config["presets"]["user_dir"] = str(self.tmp / "presets")
        config["samples"]["demo_folder"] = str(demo)
        self.control = ControlThread(config, engine=FakeEngine(),
                                     midi=MidiManager(backend=FakeBackend(ROY_INPUTS, ROY_OUTPUTS),
                                                      profiles=load_profiles()))
        self.trashed = []
        self.control.files.trash = self.trashed.append
        self.control.start()
        self.window = MainWindow(self.control, remember=False)
        self.window.show()
        self.window._show_page("samples")
        self.page = self.window.samples
        self.assertTrue(self.until(lambda: sum(1 for v in self.page.grid.slots if v.rel) == 3))
        # SP-A: demo first, then the user's sounds: Bloom, Recording 1, hum

    def tearDown(self):
        self.window.close()
        self.control.stop()
        self.env.stop()

    def until(self, predicate, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            self.app.processEvents()
            self.window.refresh()
            if predicate():
                return True
            time.sleep(0.01)
        return False

    def test_hold_rename(self):
        self.assertEqual(self.page.slot_of("Recorded/Recording 1.wav"), 1)
        self.page.grid.held.emit(1)
        self.assertTrue(self.page.edit_box.isVisible())
        self.assertEqual(self.page.name_edit.text(), "Recording 1")
        self.page.name_edit.setText("Kalimba line")
        self.page.rename_button.clicked.emit()
        self.assertFalse(self.page.edit_box.isVisible())
        self.assertTrue(self.until(lambda: self.page.slot_of("Recorded/Kalimba line.wav") == 1),
                        "the slot follows the renamed file")
        self.assertTrue((self.root / "Recorded" / "Kalimba line.wav").exists())

    def test_real_hold_opens_the_panel_and_does_not_play(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        sent = []
        real = self.control.command
        self.control.command = lambda *a: (sent.append(a), real(*a))
        grid = self.page.grid
        hum = grid._tile(2).center().toPoint()
        QTest.mousePress(grid, Qt.LeftButton, pos=hum)
        self.until(lambda: self.page.edit_box.isVisible(), timeout=1.5)
        QTest.mouseRelease(grid, Qt.LeftButton, pos=hum)
        self.assertTrue(self.page.edit_box.isVisible())
        self.assertEqual(self.page.editing, "Textures/hum.wav")
        self.assertFalse(any(c[0] == "sample_slot" for c in sent))
        QTest.mouseClick(grid, Qt.LeftButton, pos=grid._tile(1).center().toPoint())
        self.assertIn(("sample_slot", 1), sent)                            # a tap still plays

    def test_delete_needs_a_second_tap(self):
        self.page.open_edit("Textures/hum.wav")
        self.page.delete_button.clicked.emit()
        self.assertTrue(self.page.delete_button.checked)
        self.assertEqual(self.trashed, [])
        self.page.delete_button.clicked.emit()
        self.assertTrue(self.until(lambda: self.trashed == [self.root / "Textures" / "hum.wav"]))
        self.assertTrue(self.until(lambda: any("Moved hum.wav to the Trash" in m
                                               for m in self.control.snapshot().messages)))
        self.assertTrue(self.until(lambda: self.page.slot_of("Textures/hum.wav") is None),
                        "its slot is emptied")

    def test_cancel_and_escape(self):
        self.page.open_edit("Textures/hum.wav")
        self.page.cancel_button.clicked.emit()
        self.assertFalse(self.page.edit_box.isVisible())
        self.page.open_edit("Textures/hum.wav")
        self.window._escape()
        self.assertFalse(self.page.edit_box.isVisible())
        self.assertIs(self.window.pages.currentWidget(), self.page)

    def test_demo_sounds_cannot_be_changed(self):
        self.page.open_edit("Bloom.wav")
        self.assertFalse(self.page.edit_box.isVisible())
        self.control.command("sample_delete", "Bloom.wav")      # and not from elsewhere
        self.assertTrue(self.until(lambda: any("demo sounds cannot be changed" in m
                                               for m in self.control.snapshot().messages)))
        self.assertEqual(self.trashed, [])


if __name__ == "__main__":
    unittest.main()
