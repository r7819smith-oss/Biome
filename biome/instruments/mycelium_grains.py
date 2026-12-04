"""MYCELIUM grain mode: the sound each species' grains read (SG-D, SG-D2).

Spore cloud (SG-D) always plays grains of a sound file. Since SG-D2 (Roy, 2026-12-04:
"any of the 5 voices could be a spore, assigning different samples to each") every
species can: its Sound switch chooses Synth (its own SynthDef) or Grains (the grain
SynthDef `biome_myc_spore`, reading that species' own sample). Each species has one
GrainSound: the chosen sound (a path under the sample folder, saved in presets), its
entry in the sample bank once loaded, and old entries waiting to be freed after their
grains have faded (ARCHITECTURE.md AD-40).

Wanderer and Resonator (SG-E) always read their sound, with their own voices (or
grains, if switched). A sound is loaded only when a voice of that species first needs it, whole and in
mono, so grains can read anywhere in it. Problems (missing, too long, out of memory)
are explained once in the message line, and the species stays silent meanwhile.
"""

from __future__ import annotations

MAX_S = 120.0               # grains need the whole sound loaded: at most 2 minutes
FREE_AFTER_S = 3.0          # an old sound is freed after its grains have faded


class GrainSound:
    def __init__(self, inst, name: str, default: str, max_s: float = MAX_S):
        self.inst = inst
        self.max_s = max_s
        self.name = name                # shown in messages, e.g. "Spore cloud"
        self.default = default
        self.rel = default
        self.loaded = None              # its Loaded entry in the sample bank
        self.problem = ""
        self.old: list = []             # (time to free, Loaded) after a change

    def _bank(self):
        return getattr(self.inst.host, "sample_bank", None)

    def buffer(self) -> int | None:
        """The buffer the grains read, once loaded; None until then. Loads the chosen
        sound on first use."""
        bank = self._bank()
        library = getattr(self.inst.host, "sample_library", None)
        if bank is None or library is None or not bank.ready:
            return None
        if self.loaded is None or self.loaded.state == "failed":
            if self.loaded is not None:              # failed: say so once, then try no more
                if not self.problem:
                    self.problem = self.loaded.problem or "it could not be loaded"
                    self.inst.log(f"{self.name}'s sound {self.rel}: {self.problem}")
                return None
            if self.problem:
                return None
            sample = library.find(self.rel)
            if sample is None:
                self.problem = "not in the sample library"
                self.inst.log(f"{self.name}'s sound {self.rel} is not in the sample "
                              "library: choose another on the Samples page.")
                return None
            if sample.seconds > self.max_s:
                self.problem = "too long"
                self.inst.log(f"{self.rel} is too long for {self.name} (at most "
                              f"{self.max_s / 60:.0f} minutes).")
                return None
            self.loaded = bank.acquire(sample, mono=True, stream=False)
            if self.loaded is None:
                self.problem = bank.problem
                self.inst.log(f"{self.name}'s sound could not be loaded: {bank.problem}")
                return None
        return self.loaded.buf if self.loaded.state == "ready" else None

    def choose(self, rel: str) -> None:
        if rel == self.rel and (self.loaded is not None or not self.problem):
            return
        self.rel, self.problem = rel, ""
        self.let_go()

    def let_go(self) -> None:
        """Stop using the loaded sound: it is freed once its grains have faded."""
        if self.loaded is not None:
            self.old.append((self.inst.clock() + FREE_AFTER_S, self.loaded))
            self.loaded = None

    def free_old(self, now: float) -> None:
        bank = self._bank()
        while self.old and self.old[0][0] <= now:
            _, loaded = self.old.pop(0)
            if bank is not None:
                bank.release(loaded)

    def release(self) -> None:
        """Switching away: free everything now."""
        bank = self._bank()
        if bank is not None:
            for _, loaded in self.old:
                bank.release(loaded)
            if self.loaded is not None:
                bank.release(self.loaded)
        self.loaded, self.old = None, []

    def forget(self) -> None:
        """The audio server restarted: the bank forgot every sound with it."""
        self.loaded, self.old = None, []
