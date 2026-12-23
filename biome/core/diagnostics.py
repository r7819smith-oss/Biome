"""A light flight recorder (0.10.1a4; Roy: "something you could build in that picks up these
issues and helps identify what is happening").

It keeps, in memory and cheaply:
- every internal error, grouped by kind and place, with a count, the first and latest time, the
  stack trace, and what was going on the first time it happened (instruments playing, DSP, the
  last few things BIOME said);
- DSP peaks over 100% (the audio server cannot keep up: crackle), with the same context, at
  most one every PEAK_GAP_S seconds;
- the last few log lines, as "what happened just before".

It writes a plain-text report to a file (on a new kind of error, on a new peak, and now and then
while anything changed) and prints a one-line note to the log for each new kind, so
`macmini.sh logs` carries it too. The System page shows a grouped summary. Nothing here touches
audio; the work per control pass is a comparison and, rarely, a small write."""

from __future__ import annotations

import time
import traceback
from collections import deque
from pathlib import Path

PEAK_LIMIT = 100.0          # % : above this the server is not keeping up
PEAK_GAP_S = 10.0           # at most one peak note this often
MAX_GROUPS = 40
MAX_PEAKS = 30
RECENT = 14                 # log lines kept as "just before"
WRITE_GAP_S = 5.0           # the report is written at most this often after a new problem
WINDOWS_MIN = (5, 15, 30, 60)    # 0.10.63a1 (Roy: look back over the last 10-15 minutes): windows shown in the report
WINDOW_KEEP = 7200          # DSP readings kept (about an hour at two a second)
REFRESH_S = 30.0            # 0.10.1a10: and rewritten this often anyway, so a clean run shows it is alive


def _clock() -> str:
    return time.strftime("%H:%M:%S")


class Diagnostics:
    def __init__(self, path: Path | None = None, version: str = ""):
        self.path = Path(path) if path else None
        self.version = version
        self.started = time.strftime("%Y-%m-%d %H:%M:%S")
        self.groups: dict[str, dict] = {}
        self.peaks: list[dict] = []
        self.peak_count = 0
        self.worst_peak = 0.0
        self.recent: deque = deque(maxlen=RECENT)
        self._last_peak_at = -1e9
        self._dirty = False
        self._written_at = -1e9
        self.write_problem = ""
        self.began = time.monotonic()
        self.recalls = 0                    # scene recalls seen
        self.readings = 0                   # DSP readings taken
        self.max_avg = 0.0                  # highest average and peak seen at all (not only over 100%)
        self.max_peak = 0.0
        self.last_reading = ""              # clock time of the latest DSP reading
        self._window: deque = deque(maxlen=WINDOW_KEEP)     # (monotonic time, average, peak) of recent readings
        self._recall_times: deque = deque(maxlen=500)
        self.reopens: list = []             # 0.10.1a20: (time, why) of every audio reopen, latest last
        self.reopen_count = 0
        self.info = ""                      # audio buffer, rate and devices, set by the control thread

    # Recording ------------------------------------------------------------------

    def note(self, text: str) -> None:
        """Something BIOME said or did (the log): kept as the lead-up to the next problem."""
        self.recent.append(f"{_clock()} {text}")

    def error(self, exc: BaseException, context: str) -> bool:
        """Record an internal error. Returns True if it is a new kind (worth a log line)."""
        tb = traceback.extract_tb(exc.__traceback__)
        where = f"{Path(tb[-1].filename).name}:{tb[-1].lineno}" if tb else "?"
        key = f"{type(exc).__name__}: {exc} @ {where}"
        group = self.groups.get(key)
        if group is None:
            if len(self.groups) >= MAX_GROUPS:           # bounded: the oldest kind makes room
                self.groups.pop(next(iter(self.groups)))
            group = self.groups[key] = {
                "text": f"{type(exc).__name__}: {exc}", "where": where, "count": 0,
                "first": _clock(), "last": _clock(), "context": context,
                "before": list(self.recent),
                "trace": "".join(traceback.format_exception(exc)).strip()}
            new = True
        else:
            new = False
        group["count"] += 1
        group["last"] = _clock()
        self._dirty = True
        return new

    def reading(self, avg: float, peak: float) -> None:
        """Every DSP reading, so a clean run can be told from a report that never refreshed."""
        self.readings += 1
        self.max_avg = max(self.max_avg, avg)
        self.max_peak = max(self.max_peak, peak)
        self.last_reading = _clock()
        self._window.append((time.monotonic(), avg, peak))

    def reopen(self, why: str) -> None:
        self.reopen_count += 1
        self.reopens.append((_clock(), why))
        del self.reopens[:-30]
        self._dirty = True

    def recall(self) -> None:
        self.recalls += 1
        self._recall_times.append(time.monotonic())

    def peak(self, avg: float, peak: float, now: float, context: str) -> bool:
        """A DSP reading. Returns True when it is a new peak over the limit worth noting."""
        if peak <= PEAK_LIMIT:
            return False
        self.worst_peak = max(self.worst_peak, peak)
        if now - self._last_peak_at < PEAK_GAP_S:
            return False
        self._last_peak_at = now
        self.peak_count += 1
        self.peaks.append({"time": _clock(), "avg": avg, "peak": peak, "context": context,
                           "before": list(self.recent)})
        del self.peaks[:-MAX_PEAKS]
        self._dirty = True
        return True

    # Reading --------------------------------------------------------------------

    @property
    def error_total(self) -> int:
        return sum(g["count"] for g in self.groups.values())

    def summary_lines(self, limit: int = 4) -> list[str]:
        """For the System page: the most frequent kinds of error, then the peaks."""
        lines = []
        ranked = sorted(self.groups.values(), key=lambda g: -g["count"])
        for g in ranked[:limit]:
            lines.append(f"{g['count']} x {g['text'][:90]} ({g['where']})")
        if len(ranked) > limit:
            lines.append(f"... and {len(ranked) - limit} more kinds")
        if self.peak_count:
            lines.append(f"DSP over {PEAK_LIMIT:.0f}%: {self.peak_count} times, worst {self.worst_peak:.0f}%")
        return lines

    def running_line(self) -> str:
        secs = int(time.monotonic() - self.began)
        up = f"{secs // 3600} h {secs % 3600 // 60} min" if secs >= 3600 else f"{secs // 60} min {secs % 60} s"
        reading = (f"{self.readings} DSP readings, latest {self.last_reading}; highest average "
                   f"{self.max_avg:.0f}%, highest peak {self.max_peak:.0f}%" if self.readings
                   else "no DSP readings yet (no audio?)")
        return f"Running {up}. Scene recalls: {self.recalls}. {reading}."

    def window_lines(self, now: float | None = None) -> list[str]:
        """The last 5, 15, 30 and 60 minutes: DSP readings, highest average and peak, how many peaks over the
        limit, and scene recalls. Only what has been running that long is shown."""
        now = time.monotonic() if now is None else now
        up_min = (now - self.began) / 60.0
        lines = []
        for minutes in WINDOWS_MIN:
            if minutes > 5 and up_min < minutes * 0.5:           # not enough run time to say anything new
                continue
            since = now - minutes * 60.0
            vals = [(a, p) for t, a, p in self._window if t >= since]
            recalls = sum(1 for t in self._recall_times if t >= since)
            if not vals:
                lines.append(f"Last {minutes} min: no DSP readings (no audio?). Scene recalls {recalls}.")
                continue
            over = sum(1 for _a, p in vals if p > PEAK_LIMIT)
            avgs = sorted(a for a, _p in vals)
            lines.append(f"Last {minutes} min: highest average {max(avgs):.0f}%, typical average {avgs[len(avgs) // 2]:.0f}%, "
                         f"highest peak {max(p for _a, p in vals):.0f}%, readings over {PEAK_LIMIT:.0f}%: {over}, "
                         f"scene recalls {recalls} ({len(vals)} readings).")
        return lines

    def report(self) -> str:
        out = [f"BIOME diagnostics {self.version}, started {self.started}, written {_clock()}",
               f"Internal errors: {self.error_total} in {len(self.groups)} kinds. "
               f"DSP peaks over {PEAK_LIMIT:.0f}%: {self.peak_count} (worst {self.worst_peak:.0f}%).",
               self.running_line()] + self.window_lines() + ([self.info] if self.info else []) + \
              [f"Audio reopens: {self.reopen_count}" + (" (latest last)" if self.reopens else "")] + \
              [f"   {t}  {w}" for t, w in self.reopens[-12:]] + [""]
        for g in sorted(self.groups.values(), key=lambda g: -g["count"]):
            out += [f"== {g['count']} x {g['text']}  at {g['where']}  (first {g['first']}, latest {g['last']})",
                    f"   first time: {g['context']}", "   just before:"]
            out += [f"     {line}" for line in g["before"]] or ["     (nothing logged)"]
            out += ["   trace:"] + [f"     {line}" for line in g["trace"].splitlines()] + [""]
        if self.peaks:
            out += ["== DSP peaks over the limit (latest last)"]
            for p in self.peaks:
                out += [f"   {p['time']}  peak {p['peak']:.0f}%, average {p['avg']:.0f}%  {p['context']}"]
                out += [f"       before: {line}" for line in p["before"][-5:]]
        return "\n".join(out) + "\n"

    def write(self, now: float, force: bool = False) -> None:
        """Write the report file if something changed (and not more often than WRITE_GAP_S)."""
        if self.path is None:
            return
        stale = self._written_at > -1e8 and now - self._written_at >= REFRESH_S   # only once it exists
        if not (self._dirty or force or stale):
            return
        if not force and not stale and now - self._written_at < WRITE_GAP_S:
            return
        self._written_at = now
        self._dirty = False
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(self.report(), encoding="utf-8")
            self.write_problem = ""
        except OSError as exc:                       # never let a report stop the instrument
            self.write_problem = str(exc)
