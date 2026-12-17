"""Updates from GitHub on the Mac mini (UPD-A, AD-45). GitHub and the mini's scripts are
replaced by stand-ins; the restart helper runs for real with a fake biomectl.sh."""

import io
import json
import os
import stat
import subprocess
import tarfile
import tempfile
import time
import unittest
import urllib.error
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from biome.config import load_config
from biome.hal import updates
from biome.hal.updates import Updater, save_key_interactive
from test_gui import HAVE_QT

OLD = "a" * 40
NEW = "b" * 40


def tarball(files: dict, top="r7819smith-oss-Biome-bbbbbbb") -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, text in files.items():
            data = text.encode()
            info = tarfile.TarInfo(f"{top}/{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


class FakeGitHub:
    def __init__(self, compare="ahead", fail=None):
        self.calls, self.compare, self.fail = [], compare, fail

    def __call__(self, url, token, accept):
        self.calls.append((url, token, accept))
        if self.fail:
            raise self.fail
        path = url.split("/repos/r7819smith-oss/Biome", 1)[1]
        if path.startswith("/commits/"):
            return json.dumps({"sha": NEW, "commit": {"message": "Version 0.4.4rc1: things\n\nmore",
                                                      "committer": {"date": "2026-12-05"}}}).encode()
        if path.startswith("/contents/biome/__init__.py"):
            assert accept == "application/vnd.github.raw"
            return b'"""BIOME"""\n__version__ = "0.4.4rc1"\n'
        if path.startswith("/compare/"):
            if self.compare == 404:
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
            return json.dumps({"status": self.compare}).encode()
        if path.startswith("/tarball/"):
            return tarball({"requirements.txt": "mido==1.3.3\n",
                            "biome/__init__.py": '__version__ = "0.4.4rc1"\n'})
        if path == "":
            return b"{}"
        raise AssertionError(url)


def make_mini(root: Path) -> Path:
    """The mini's layout: ~/BIOME with bin, releases and the running release."""
    home = root / "BIOME"
    (home / "bin").mkdir(parents=True)
    (home / "logs").mkdir()
    running = home / "releases" / "20261204-225946-v0.4.3rc1-aaaaaaa"
    running.mkdir(parents=True)
    (running / "DEPLOYED.txt").write_text(f"version  0.4.3rc1\ncommit   {OLD}\nref      x\n")
    (home / "current").symlink_to(running)
    calls = home / "calls.log"
    script = home / "bin" / "biomectl.sh"
    script.write_text(f"#!/bin/bash\necho \"$*\" >> '{calls}'\n")
    install = home / "bin" / "install_release.sh"
    install.write_text("#!/bin/bash\nset -e\nmkdir -p \"$1/.venv/bin\"\ntouch \"$1/.venv/bin/python\"\n"
                       "echo installed\n")
    for f in (script, install):
        f.chmod(f.stat().st_mode | stat.S_IXUSR)
    return home


class UpdaterTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.home = make_mini(self.root)
        self.settings = self.root / "settings" / "settings.json"
        self.config = load_config(use_user_settings=False)
        self.config["updates"]["home"] = str(self.home)
        self.github = FakeGitHub()
        self.launched = []
        self.u = self.updater()
        updates.save_key(updates.key_path(self.settings), "github_pat_test")

    def updater(self, code_dir=None):
        return Updater(self.config, self.settings,
                       code_dir=code_dir or self.home / "releases" / "20261204-225946-v0.4.3rc1-aaaaaaa",
                       fetch=self.github, launch=self.launched.append, log=lambda t: None)

    def test_only_on_the_mini_layout(self):
        self.assertTrue(self.u.available)
        self.assertFalse(self.updater(code_dir=self.root).available, "the MacBook checkout")
        self.config["updates"]["home"] = str(self.root / "nowhere")
        self.assertFalse(self.updater().available)

    def test_the_key_is_kept_privately(self):
        path = updates.key_path(self.settings)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertTrue(self.u.has_key)
        path.unlink()
        self.assertFalse(self.u.check(), "no key: no check")

    def test_check_finds_a_newer_build(self):
        self.assertTrue(self.u.check(wait=True))
        state, problem, latest, _ = self.u.view()
        self.assertEqual(state, "available", problem)
        self.assertEqual(latest["version"], "0.4.4rc1")
        self.assertEqual(latest["subject"], "Version 0.4.4rc1: things")
        urls = [c[0] for c in self.github.calls]
        self.assertTrue(urls[0].endswith("/commits/claude/project-thread-why07s"))
        self.assertIn(f"/compare/{OLD}...{NEW}", urls[2])
        self.assertTrue(all(c[1] == "github_pat_test" for c in self.github.calls))

    def test_nothing_newer(self):
        for compare, state in (("identical", "latest"), ("behind", "latest"),
                               (404, "available")):
            self.github.compare = compare
            self.u.check(wait=True)
            self.assertEqual(self.u.view()[0], state, compare)

    def test_problems_are_explained(self):
        self.github.fail = urllib.error.HTTPError("u", 401, "Bad credentials", {}, None)
        self.u.check(wait=True)
        self.assertEqual(self.u.view()[0], "problem")
        self.assertIn("did not accept the key", self.u.view()[1])
        self.github.fail = urllib.error.URLError("offline")
        self.u.check(wait=True)
        self.assertIn("internet", self.u.view()[1])

    def test_download_makes_an_installed_release(self):
        self.u.check(wait=True)
        self.assertTrue(self.u.download(wait=True))
        state, problem, _, name = self.u.view()
        self.assertEqual(state, "ready", problem)
        self.assertTrue(name.endswith("-v0.4.4rc1-bbbbbbb"))
        rel = self.home / "releases" / name
        self.assertEqual((rel / "biome" / "__init__.py").read_text(), '__version__ = "0.4.4rc1"\n')
        self.assertIn(f"commit   {NEW}", (rel / "DEPLOYED.txt").read_text())
        self.assertTrue((rel / ".venv" / "bin" / "python").exists())
        self.assertEqual(os.readlink(self.home / "current"),
                         str(self.home / "releases" / "20261204-225946-v0.4.3rc1-aaaaaaa"),
                         "nothing switched yet")
        self.assertEqual(self.launched, [])

    def test_a_failed_install_leaves_nothing(self):
        (self.home / "bin" / "install_release.sh").write_text("#!/bin/bash\nexit 1\n")
        self.u.check(wait=True)
        self.u.download(wait=True)
        self.assertEqual(self.u.view()[0], "problem")
        self.assertEqual(len(list((self.home / "releases").iterdir())), 1)

    def test_bad_archives_are_refused(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            info = tarfile.TarInfo("top/../../escape.txt")
            info.size = 1
            tar.addfile(info, io.BytesIO(b"x"))
        target = self.root / "x"
        target.mkdir()
        with self.assertRaises(tarfile.TarError):
            Updater._extract(buf.getvalue(), target)
        self.assertFalse((self.root / "escape.txt").exists())

    def test_restart_starts_the_helper_and_confirm_writes_ok(self):
        self.u.check(wait=True)
        self.u.download(wait=True)
        name = self.u.view()[3]
        self.assertTrue(self.u.restart())
        pending = json.loads((self.home / "run" / "update-pending").read_text())
        self.assertEqual(pending["release"], name)
        self.assertEqual(pending["from"], "20261204-225946-v0.4.3rc1-aaaaaaa")
        self.assertEqual(self.launched[0][:2], ["/bin/bash", "-c"])
        new = self.updater(code_dir=self.home / "releases" / name)
        new.confirm_started()
        self.assertTrue((self.home / "run" / "update-ok").exists())

    def run_helper(self, ok_after=None, wait_s=3):
        script = self.u.helper_script("NEW", "OLD", wait_s=wait_s)
        script = script.replace("sleep 1\n", "sleep 0.1\n")
        p = subprocess.Popen(["/bin/bash", "-c", script])
        if ok_after is not None:
            time.sleep(ok_after)
            (self.home / "run").mkdir(exist_ok=True)
            (self.home / "run" / "update-ok").write_text("NEW\n")
        p.wait(timeout=wait_s + 10)
        return (self.home / "calls.log").read_text().splitlines()

    def test_helper_switches_and_stays_when_the_new_one_starts(self):
        (self.home / "run").mkdir(exist_ok=True)
        (self.home / "run" / "update-pending").write_text("{}")
        self.assertEqual(self.run_helper(ok_after=0.5, wait_s=30), ["use NEW", "start"])
        self.assertFalse((self.home / "run" / "update-pending").exists())

    def test_helper_goes_back_when_the_new_one_does_not_start(self):
        self.assertEqual(self.run_helper(wait_s=1), ["use NEW", "start", "use OLD", "start"])
        self.assertEqual((self.home / "run" / "update-failed").read_text().strip(), "NEW")
        self.assertEqual(self.u.failed_update(), "NEW")

    def test_go_back_uses_rollback(self):
        self.assertFalse(self.u.go_back(), "no previous release yet")
        (self.home / "previous").symlink_to(self.home / "releases")
        self.assertTrue(self.u.go_back())
        self.assertIn("biomectl.sh' rollback", self.launched[-1][2])

    def test_key_command(self):
        said = []
        self.assertEqual(save_key_interactive(self.config, self.settings, ask=lambda _: " new_key ",
                                              fetch=self.github, say=said.append), 0)
        self.assertEqual(updates.key_path(self.settings).read_text(), "new_key\n")
        self.github.fail = urllib.error.HTTPError("u", 401, "Bad", {}, None)
        self.assertEqual(save_key_interactive(self.config, self.settings, ask=lambda _: "bad",
                                              fetch=self.github, say=said.append), 1)
        self.assertEqual(updates.key_path(self.settings).read_text(), "new_key\n", "kept")


@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class SystemPageUpdates(unittest.TestCase):
    def test_restart_button_needs_two_taps_and_runs_the_mini_script(self):
        """0.10.1a19 (Roy: a Restart button on the System page)."""
        from PySide6.QtWidgets import QApplication
        from biome.ui.system import SystemPage
        QApplication.instance() or QApplication([])
        t = UpdaterTests("test_check_finds_a_newer_build")
        t.setUp()
        c = type("C", (), {"command": lambda *a: None,
                           "snapshot": lambda self: type("S", (), {"params": ()})()})()
        page = SystemPage(c, updater=t.u)
        self.assertFalse(page.restart_app.isHidden())
        self.assertEqual(page.restart_app.text, "Restart BIOME")
        page._restart_app_tapped()
        self.assertEqual(t.launched, [], "one tap only asks")
        self.assertEqual(page.restart_app.text, "Tap again to restart BIOME")
        page._restart_app_tapped()
        self.assertEqual(len(t.launched), 1)
        self.assertIn("biomectl.sh' restart", t.launched[0][2])
        plain = SystemPage(c)                                  # not on the mini: no button
        self.assertTrue(plain.restart_app.isHidden())

    def test_buttons_follow_the_steps(self):
        from PySide6.QtWidgets import QApplication
        from biome.ui.system import SystemPage
        QApplication.instance() or QApplication([])
        t = UpdaterTests("test_check_finds_a_newer_build")
        t.setUp()
        c = type("C", (), {"command": lambda *a: None,
                           "snapshot": lambda self: type("S", (), {"params": ()})()})()
        page = SystemPage(c, updater=t.u)
        self.assertTrue(page.update.isHidden(), "0.10.1a13: updates are under Advanced settings")
        page._show_advanced(True)
        self.assertFalse(page.update.isHidden())
        page.show_update()
        self.assertEqual(page.update.text, "Check for update")
        t.u.check(wait=True)
        page.show_update()
        self.assertEqual(page.update.text, "Download 0.4.4rc1")
        self.assertIn("Update available: 0.4.4rc1", page.update_note.text())
        t.u.download(wait=True)
        page.show_update()
        self.assertEqual(page.update.text, "Restart into 0.4.4rc1")
        page._update_tapped()
        self.assertEqual(page.update.text, "Tap again to restart")
        self.assertEqual(t.launched, [], "one tap never restarts")
        page._update_tapped()
        self.assertEqual(len(t.launched), 1)
        self.assertTrue(SystemPage(c).update.isHidden(), "no updater: no buttons")


if __name__ == "__main__":
    unittest.main()
