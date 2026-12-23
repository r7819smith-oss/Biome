"""When the visualiser must give way to the sound. Pure logic, no Qt, no network."""

from __future__ import annotations

DSP_LIMIT = 60.0        # percent (BIOME's average DSP figure, as the top bar shows it)
DSP_SECONDS = 5.0       # this long above the limit: quit
FEED_SECONDS = 5.0      # this long without ever hearing from BIOME (at start): quit
WAIT_AFTER = 2.5        # 0.10.73a1 (gig): this long without a reply after we had one: show "waiting for BIOME" and dim
WAIT_LIMIT = 600.0      # ...and give up (quit) only after this long
PAUSE_SECONDS = 2.0     # after a scene change starts: draw at the low rate (recalls are the heavy moment)


class Guard:
    """Call `update` with each poll result and `tick` every frame. `reason` says why it
    wants to stop (empty while all is well); `calm` is True while the picture should rest."""

    def __init__(self, dsp_limit: float = DSP_LIMIT, dsp_seconds: float = DSP_SECONDS,
                 feed_seconds: float = FEED_SECONDS, pause_seconds: float = PAUSE_SECONDS):
        self.dsp_limit = dsp_limit
        self.dsp_seconds = dsp_seconds
        self.feed_seconds = feed_seconds
        self.pause_seconds = pause_seconds
        self.reason = ""
        self._high_since: float | None = None
        self._last_good: float | None = None
        self._heard = False                             # BIOME has answered at least once
        self.waiting = False                            # BIOME went quiet: hold the picture, dim, reconnect by itself
        self._busy_until = 0.0
        self._scene_now = None

    def update(self, now: float, state: dict | None) -> None:
        """state is the /state reply, or None when the poll failed."""
        if state is None:
            return
        self._last_good = now
        self._heard = True
        self.waiting = False
        try:
            dsp = float(state["dsp"][0])
        except (KeyError, IndexError, TypeError, ValueError):
            dsp = 0.0
        if dsp > self.dsp_limit:
            if self._high_since is None:
                self._high_since = now
        else:
            self._high_since = None
        scene = state.get("scene_now")
        if state.get("scene_busy") or (self._scene_now is not None and scene != self._scene_now):
            self._busy_until = now + self.pause_seconds
        self._scene_now = scene

    def tick(self, now: float) -> None:
        if self.reason:
            return
        if self._last_good is None:
            self._last_good = now                       # the clock starts at the first frame
        silent = now - self._last_good
        if not self._heard:
            if silent > self.feed_seconds:
                self.reason = "BIOME stopped answering"
            return
        self.waiting = silent > WAIT_AFTER
        if self.waiting:
            self._high_since = None                     # old load figures say nothing while BIOME is away
            if silent > WAIT_LIMIT:
                self.reason = f"BIOME did not come back for {WAIT_LIMIT / 60:.0f} minutes"
        elif self._high_since is not None and now - self._high_since >= self.dsp_seconds:
            self.reason = f"BIOME's DSP stayed above {self.dsp_limit:.0f}% for {self.dsp_seconds:.0f} s"

    def calm(self, now: float) -> bool:
        return now < self._busy_until
