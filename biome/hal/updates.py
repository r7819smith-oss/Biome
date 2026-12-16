"""Updates from GitHub on the Mac mini (UPD-A, AD-45).

Roy, 2026-12-04: "it would be cool if its systems page had a button to pull an update
from the GitHub", and "I like the startup option". This works only where BIOME runs
from the Mac mini's release folders (deploy/macmini on the MacBook sets them up):

  ~/BIOME/releases/<date>-v<version>-<commit>/   one folder per release, never changed
  ~/BIOME/current, previous, stable                links to releases
  ~/BIOME/bin/biomectl.sh, install_release.sh      the mini's own scripts

Anywhere else (the MacBook, the cloud, tests without that layout) `available` is
False and the System page shows no update buttons.

Steps, each started by a tap on the System page:

1. Check: asks GitHub (REST API, https://docs.github.com/en/rest) for the newest commit
   on the configured branch (`GET /repos/{repo}/commits/{branch}`), its version
   (`GET /repos/{repo}/contents/biome/__init__.py?ref=`) and whether it is ahead of
   the running commit (`GET /repos/{repo}/compare/{base}...{head}`). Nothing changes.
2. Download: the commit's files (`GET /repos/{repo}/tarball/{sha}`) go into a new
   release folder, which `install_release.sh` then prepares (Python environment),
   exactly as a deploy from the MacBook does. What is playing is not touched.
3. Restart: after a second tap, a small helper started outside BIOME asks
   `biomectl.sh use` to switch to the new release (BIOME fades out and stops first),
   then waits. The new BIOME writes run/update-ok once its window has been open a few
   seconds; without it within START_WAIT_S the helper switches back to the release
   that was playing and starts that. "Go back" (biomectl.sh rollback) is always there.

The repository is private, so the mini needs a read-only GitHub key: a fine-grained
personal access token limited to this one repository with read-only "Contents"
access. `python -m biome --github-key` asks for it, checks it with GitHub and keeps it
in the user settings folder, readable only by Roy's account (never in the code or a
release). Network and file work run on this module's own thread, never on the GUI
or control thread.
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import ssl
import subprocess
import tarfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.github.com"
START_WAIT_S = 90          # how long the helper waits for the new release to say it started
OK_AFTER_S = 5.0           # the window has been open this long: the release started properly
KEY_FILE = "github-key"
VERSION_RE = re.compile(r'^__version__ = "([^"]+)"', re.M)


def ssl_context() -> ssl.SSLContext:
    """Python from python.org on macOS has no certificates until its "Install
    Certificates" step has run; macOS's own list in /etc/ssl/cert.pem is used then."""
    ctx = ssl.create_default_context()
    if not ctx.cert_store_stats().get("x509_ca") and Path("/etc/ssl/cert.pem").is_file():
        ctx.load_verify_locations("/etc/ssl/cert.pem")
    return ctx


def http_fetch(url: str, token: str, accept: str = "application/vnd.github+json",
               timeout: float = 20.0) -> bytes:
    req = urllib.request.Request(url, headers={
        "Accept": accept, "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "BIOME-updater"})
    with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as resp:
        return resp.read()


def key_path(settings_path: Path) -> Path:
    return Path(settings_path).parent / KEY_FILE


def save_key(path: Path, token: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(token.strip() + "\n")
    os.chmod(path, 0o600)


def explain(exc: Exception) -> str:
    """A plain sentence for the System page."""
    if isinstance(exc, urllib.error.HTTPError):
        if exc.code in (401, 403):
            return "GitHub did not accept the key (expired, or not allowed to read BIOME)"
        if exc.code == 404:
            return "GitHub could not find BIOME's repository or branch with this key"
        return f"GitHub answered with an error ({exc.code})"
    if isinstance(exc, (urllib.error.URLError, TimeoutError, OSError)):
        return "Could not reach GitHub (is the mini on the internet?)"
    return f"Something went wrong ({exc.__class__.__name__})"


class Updater:
    """States: idle, checking, latest, available, downloading, ready, restarting,
    problem. `fetch(url, token, accept)` and `launch(args)` are replaceable for tests."""

    def __init__(self, config: dict, settings_path: Path, code_dir: Path | None = None,
                 fetch=http_fetch, launch=None, log=print, clock=time.time):
        u = config.get("updates", {})
        self.repo = u.get("repo", "")
        self.branch = u.get("branch", "")
        self.check_at_start = bool(u.get("check_at_start", True))
        # AD-51: off for gigs and under a launcher (--no-update, --gig-mode on): no
        # check at start and no update buttons. Confirming a restart still works.
        self.enabled = bool(u.get("enabled", True))
        self.home = Path(os.path.expanduser(u.get("home", "~/BIOME")))
        self.key_file = key_path(settings_path)
        self.code_dir = Path(code_dir) if code_dir else Path(__file__).resolve().parents[2]
        self.fetch, self.log, self.clock = fetch, log, clock
        self.launch = launch or self._launch
        self.state, self.problem, self.latest = "idle", "", None   # latest: dict
        self.ready_release = ""
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._ok_written = False

    # What is here -------------------------------------------------------------

    @property
    def available(self) -> bool:
        """Only in the mini's release layout, and only if a repository is configured."""
        try:
            under = self.code_dir.resolve().parent == (self.home / "releases").resolve()
        except OSError:
            return False
        return bool(self.repo and self.branch) and under and \
            (self.home / "bin" / "biomectl.sh").is_file()

    @property
    def has_key(self) -> bool:
        return self.key_file.is_file() and bool(self._key())

    def _key(self) -> str:
        try:
            return self.key_file.read_text().strip()
        except OSError:
            return ""

    def running(self) -> dict:
        """The running release: version, commit and name (from DEPLOYED.txt)."""
        info = {"name": self.code_dir.name, "commit": "", "version": ""}
        try:
            for line in (self.code_dir / "DEPLOYED.txt").read_text().splitlines():
                k, _, v = line.partition(" ")
                if k in ("commit", "version"):
                    info[k] = v.strip()
        except OSError:
            pass
        return info

    def previous(self) -> str:
        link = self.home / "previous"
        return Path(os.readlink(link)).name if link.is_symlink() else ""

    def view(self) -> tuple:
        with self._lock:
            return self.state, self.problem, dict(self.latest or {}), self.ready_release

    def _set(self, state: str, problem: str = "") -> None:
        with self._lock:
            self.state, self.problem = state, problem

    def busy(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _start(self, work) -> bool:
        if self.busy():
            return False
        self._thread = threading.Thread(target=work, name="biome-update", daemon=True)
        self._thread.start()
        return True

    # 1. Check ------------------------------------------------------------------

    def check(self, wait: bool = False) -> bool:
        if not (self.available and self.enabled and self.has_key):
            return False
        started = self._start(self._check)
        if wait and self._thread:
            self._thread.join()
        return started

    def _api(self, path: str, accept: str = "application/vnd.github+json") -> bytes:
        return self.fetch(f"{API}/repos/{self.repo}/{path}", self._key(), accept)

    def _check(self) -> None:
        self._set("checking")
        try:
            head = json.loads(self._api(f"commits/{self.branch}"))
            sha = head["sha"]
            subject = head["commit"]["message"].splitlines()[0]
            date = head["commit"].get("committer", {}).get("date", "")
            text = self._api(f"contents/biome/__init__.py?ref={sha}",
                             "application/vnd.github.raw").decode("utf-8", "replace")
            m = VERSION_RE.search(text)
            latest = {"sha": sha, "version": m.group(1) if m else "?", "subject": subject,
                      "date": date}
            here = self.running()["commit"]
            if here == sha:
                newer = False
            elif not here:
                newer = True
            else:
                try:
                    status = json.loads(self._api(f"compare/{here}...{sha}"))["status"]
                    newer = status in ("ahead", "diverged")
                except urllib.error.HTTPError as exc:
                    newer = exc.code == 404          # running commit not on GitHub
            with self._lock:
                self.latest = latest
            self._set("available" if newer else "latest")
            if newer:
                self.log(f"Update available: BIOME {latest['version']} ({sha[:7]}, {subject})")
        except Exception as exc:                     # noqa: BLE001 (shown, never raised)
            self._set("problem", explain(exc))
            self.log(f"Update check: {explain(exc)}")

    # 2. Download -----------------------------------------------------------------

    def download(self, wait: bool = False) -> bool:
        if self.state != "available" or not self.latest:
            return False
        started = self._start(self._download)
        if wait and self._thread:
            self._thread.join()
        return started

    def _existing(self, short: str) -> Path | None:
        for d in sorted((self.home / "releases").glob(f"*-{short}")):
            if (d / ".venv" / "bin" / "python").exists():
                return d
        return None

    def _download(self) -> None:
        latest = dict(self.latest)
        sha, short, version = latest["sha"], latest["sha"][:7], latest["version"]
        self._set("downloading")
        found = self._existing(short)
        if found is not None:                         # already copied (e.g. by a deploy)
            with self._lock:
                self.ready_release = found.name
            self._set("ready")
            return
        name = f"{time.strftime('%Y%m%d-%H%M%S', time.localtime(self.clock()))}-v{version}-{short}"
        part = self.home / "releases" / f"{name}.part"
        final = self.home / "releases" / name
        try:
            data = self._api(f"tarball/{sha}", "application/vnd.github+json")
            shutil.rmtree(part, ignore_errors=True)
            part.mkdir(parents=True)
            self._extract(data, part)
            (part / "DEPLOYED.txt").write_text(
                f"version  {version}\ncommit   {sha}\nref      origin/{self.branch}\n"
                f"subject  {latest['subject']}\n"
                f"deployed {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.clock()))}"
                " from GitHub (System page)\n")
            part.rename(final)
        except Exception as exc:                     # noqa: BLE001
            shutil.rmtree(part, ignore_errors=True)
            self._set("problem", explain(exc))
            self.log(f"Update download: {explain(exc)}")
            return
        log = self.home / "logs" / f"update-{name}.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "w") as out:
            rc = subprocess.call([str(self.home / "bin" / "install_release.sh"), str(final)],
                                 stdout=out, stderr=subprocess.STDOUT)
        if rc != 0 or not (final / ".venv" / "bin" / "python").exists():
            shutil.rmtree(final, ignore_errors=True)
            self._set("problem", f"Preparing the new version failed (see {log.name} in "
                                 "~/BIOME/logs); nothing was changed")
            return
        with self._lock:
            self.ready_release = name
        self.log(f"Update ready: {name}")
        self._set("ready")

    @staticmethod
    def _extract(data: bytes, into: Path) -> None:
        """GitHub's tarball has one top folder (owner-repo-sha); its contents go into
        `into`. tarfile's "data" filter refuses links out of the folder and odd files."""
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            members = []
            for m in tar.getmembers():
                parts = Path(m.name).parts
                if len(parts) < 2:
                    continue
                m.name = str(Path(*parts[1:]))
                members.append(m)
            tar.extractall(into, members=members, filter="data")

    # 3. Restart, go back, confirm ------------------------------------------------

    def helper_script(self, release: str, back_to: str, wait_s: int = START_WAIT_S) -> str:
        """Runs outside BIOME (it survives BIOME stopping). Switches, waits for the new
        release to say it started, otherwise goes back and starts the old one."""
        q = lambda s: "'" + str(s).replace("'", "'\\''") + "'"   # noqa: E731
        ctl = q(self.home / "bin" / "biomectl.sh")
        run = self.home / "run"
        return f"""
LOG={q(self.home / 'logs' / 'update-restart.log')}
exec >>"$LOG" 2>&1
mkdir -p {q(run)}
echo "== $(date '+%Y-%m-%d %H:%M:%S') switching to {release}"
sleep 1
{ctl} use {q(release)} || true
{ctl} start || true
for i in $(seq 1 {int(wait_s)}); do
  if [ -e {q(run / 'update-ok')} ]; then
    rm -f {q(run / 'update-pending')}
    echo "{release} started properly"
    exit 0
  fi
  sleep 1
done
echo "{release} did not start properly within {int(wait_s)} s: going back to {back_to}"
{ctl} use {q(back_to)} || true
{ctl} start || true
rm -f {q(run / 'update-pending')}
echo {q(release)} > {q(run / 'update-failed')}
"""

    def restart(self) -> bool:
        if self.state != "ready" or not self.ready_release:
            return False
        back_to = self.code_dir.name
        run = self.home / "run"
        run.mkdir(parents=True, exist_ok=True)
        for f in ("update-ok", "update-failed"):
            (run / f).unlink(missing_ok=True)
        (run / "update-pending").write_text(json.dumps(
            {"release": self.ready_release, "from": back_to, "at": self.clock()}))
        self._set("restarting")
        self.log(f"Restarting into {self.ready_release}")
        self.launch(["/bin/bash", "-c", self.helper_script(self.ready_release, back_to)])
        return True

    def restart_app(self) -> bool:
        """0.10.1a19 (Roy: a Restart button on the System page): relaunch BIOME as it is, through the same
        biomectl script `macmini.sh restart` uses. BIOME quits cleanly (voices fade, the audio server and
        controllers are released), and the mini's script starts it again from the current release. Scenes,
        presets and settings are on disk and come back."""
        if not self.available:
            return False
        self.log("Restarting BIOME (asked on the System page)")
        self.launch(["/bin/bash", "-c",
                     f"sleep 1; exec '{self.home / 'bin' / 'biomectl.sh'}' restart "
                     f">>'{self.home / 'logs' / 'update-restart.log'}' 2>&1"])
        return True

    def go_back(self) -> bool:
        if not (self.available and self.enabled and self.previous()):
            return False
        self._set("restarting")
        self.log(f"Going back to {self.previous()}")
        self.launch(["/bin/bash", "-c",
                     f"sleep 1; exec '{self.home / 'bin' / 'biomectl.sh'}' rollback "
                     f">>'{self.home / 'logs' / 'update-restart.log'}' 2>&1"])
        return True

    def confirm_started(self) -> None:
        """Called once BIOME's window has been open OK_AFTER_S: tells the helper this
        release started properly."""
        if self._ok_written:
            return
        self._ok_written = True
        pending = self.home / "run" / "update-pending"
        try:
            if json.loads(pending.read_text()).get("release") == self.code_dir.name:
                (self.home / "run" / "update-ok").write_text(self.code_dir.name + "\n")
        except (OSError, ValueError):
            pass

    def failed_update(self) -> str:
        """The release that was tried and switched back from, if the last restart failed."""
        try:
            return (self.home / "run" / "update-failed").read_text().strip()
        except OSError:
            return ""

    @staticmethod
    def _launch(args: list) -> None:
        subprocess.Popen(args, start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)


def save_key_interactive(config: dict, settings_path: Path, ask=None, fetch=http_fetch,
                         say=print) -> int:
    """`python -m biome --github-key`: asks for the key, checks it, keeps it."""
    import getpass
    repo = config.get("updates", {}).get("repo", "")
    token = (ask or getpass.getpass)("Paste the GitHub key (it is not shown), then press Return: ").strip()
    if not token:
        say("No key given; nothing changed.")
        return 1
    try:
        fetch(f"{API}/repos/{repo}", token, "application/vnd.github+json")
    except Exception as exc:                         # noqa: BLE001
        say(f"{explain(exc)}. The key was not saved.")
        return 1
    path = key_path(settings_path)
    save_key(path, token)
    say(f"Key works and is saved in {path} (readable only by you).")
    return 0
