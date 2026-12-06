"""scsynth watchdog (coexistence safeguards, 0.6.0a4, AD-51).

If BIOME is force-killed (SIGKILL, or a launcher giving up on it), its audio server
would carry on running and keep sounding whatever was playing. BIOME starts this tiny
script beside each scsynth it starts: it checks twice a second that BIOME is still its
parent, and when BIOME is gone it asks that one scsynth (by its process id, never by
name) to stop, then kills it if it has not stopped within 2 seconds. It ends by itself
as soon as scsynth ends, so a normal quit leaves nothing behind.

Run as a plain file (`python watchdog.py <biome pid> <scsynth pid>`) so it needs
nothing from BIOME and starts in a fraction of a second.
"""

import os
import signal
import sys
import time

CHECK_S = 0.5
GRACE_S = 2.0


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def watch(biome_pid: int, scsynth_pid: int, check_s: float = CHECK_S) -> str:
    while True:
        if not alive(scsynth_pid):
            return "scsynth ended"
        if os.getppid() != biome_pid:                 # BIOME is gone: we were re-parented
            break
        time.sleep(check_s)
    try:
        os.kill(scsynth_pid, signal.SIGTERM)
    except OSError:
        return "scsynth already gone"
    deadline = time.monotonic() + GRACE_S
    while time.monotonic() < deadline:
        if not alive(scsynth_pid):
            return "stopped scsynth"
        time.sleep(0.1)
    try:
        os.kill(scsynth_pid, signal.SIGKILL)
    except OSError:
        pass
    return "killed scsynth"


def main(argv: list) -> int:
    signal.signal(signal.SIGINT, signal.SIG_IGN)      # Ctrl-C is for BIOME, which cleans up
    biome_pid, scsynth_pid = int(argv[1]), int(argv[2])
    result = watch(biome_pid, scsynth_pid)
    if result in ("stopped scsynth", "killed scsynth"):
        print(f"BIOME watchdog: BIOME (pid {biome_pid}) disappeared, so {result} "
              f"(pid {scsynth_pid}).", file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
