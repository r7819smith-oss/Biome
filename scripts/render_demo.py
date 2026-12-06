"""Render BIOME's demo sounds into samples/demo (milestone SL-D).

Plays a few short phrases on MYCELIUM's organism SynthDefs with a real scsynth, records
BIOME's mix (after the shared effects, before the master) with the same DiskOut
recorder the Record button uses, then writes each take as a 16-bit stereo WAV with its
peak at -6 dBFS. Plays quietly out of the audio device while it renders (master at
-30 dB); the files do not depend on the master level.

    PYTHONPATH=. .venv/bin/python scripts/render_demo.py [--out samples/demo]

Needs scsynth and an audio device (JACK on Linux). Runs in about half a minute.
"""

from __future__ import annotations

import argparse
import random
import struct
import sys
import tempfile
import time
from pathlib import Path

from biome.config import find_scsynth, load_config
from biome.core.recorder import RECORD_BUFFER
from biome.engine.engine import AudioEngine
from biome.engine.server import ScsynthServer

PEAK_DB = -6.0
A = 110.0


def hz(semitones: float) -> float:
    return A * 2 ** (semitones / 12)


# Each phrase: (file name, seconds to record, effects, events). An event is
# (time, synthdef, params, hold seconds); hold None leaves it for the clock phrase.
def phrases(r: random.Random) -> list:
    scale = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22, 24]       # A minor pentatonic-ish
    # Pluck organisms fire at random, `rate` times a second on average, while they live.
    plucks = [(i * 0.15, "biome_myc_pluck",
               {"freq": hz(12 + r.choice(scale)), "amp": 0.08, "bright": r.uniform(0.4, 0.8),
                "pan": r.uniform(-0.7, 0.7), "rate": 1.5, "attack": 0.05, "release": 1.5}, 3.0)
              for i in range(4)]
    return [
        ("Bloom chord.wav", 6.0, {"reverb": 0.45, "delay": 0.0},
         [(0.0, "biome_myc_bloom", {"freq": hz(f), "amp": 0.07, "bright": 0.6, "pan": p,
                                    "rate": 0.8, "motion": 0.5, "attack": 1.0,
                                    "release": 2.0}, 3.0)
          for f, p in ((0, -0.4), (7, 0.4), (16, 0.0))]),
        ("Pluck rain.wav", 5.5, {"reverb": 0.3, "delay": 0.35, "time": 0.42, "feedback": 0.35},
         plucks),
        ("Mist.wav", 6.0, {"reverb": 0.5, "delay": 0.0},
         [(0.0, "biome_myc_mist", {"freq": hz(12), "amp": 0.09, "bright": 0.5, "rate": 0.6,
                                   "motion": 0.6, "attack": 1.2, "release": 2.0}, 3.0)]),
        ("Drone low.wav", 6.5, {"reverb": 0.25, "delay": 0.0},
         [(0.0, "biome_myc_drone", {"freq": hz(-12), "amp": 0.1, "bright": 0.35, "rate": 0.3,
                                    "motion": 0.4, "attack": 1.0, "release": 2.5}, 3.5)]),
        ("Pulse.wav", 5.0, {"reverb": 0.3, "delay": 0.2, "time": 0.33, "feedback": 0.3},
         [(0.0, "biome_myc_clock", {"tempo": 96}, 4.0),
          (0.05, "biome_myc_pulse", {"freq": hz(7), "amp": 0.09, "bright": 0.6, "rate": 2.5,
                                     "tempo": 96, "attack": 0.1, "release": 0.8}, 3.4),
          (0.05, "biome_myc_pulse", {"freq": hz(19), "amp": 0.05, "bright": 0.4, "pan": 0.5,
                                     "rate": 5.0, "tempo": 96, "attack": 0.1,
                                     "release": 0.8}, 3.4)]),
    ]


def wav_frames(path: Path) -> tuple[int, int, list]:
    """(channels, sample rate, interleaved samples as floats) of a 24-bit PCM WAV from scsynth."""
    data = path.read_bytes()
    i, channels, rate, bits, body = 12, 2, 48000, 24, b""
    while i + 8 <= len(data):
        cid, size = data[i:i + 4], struct.unpack("<I", data[i + 4:i + 8])[0]
        if cid == b"fmt ":
            channels, rate = struct.unpack("<HI", data[i + 10:i + 16])
            bits = struct.unpack("<H", data[i + 22:i + 24])[0]
        elif cid == b"data":
            body = data[i + 8:i + 8 + size]
        i += 8 + size + (size & 1)
    if bits != 24:
        raise ValueError(f"expected 24-bit, got {bits}")
    samples = [int.from_bytes(body[j:j + 3], "little", signed=True) / 8388608.0
               for j in range(0, len(body) - 2, 3)]
    return channels, rate, samples


def write_wav16(path: Path, channels: int, rate: int, samples: list) -> None:
    peak = max((abs(s) for s in samples), default=0.0)
    gain = (10 ** (PEAK_DB / 20)) / peak if peak > 1e-6 else 0.0
    pcm = struct.pack(f"<{len(samples)}h", *(int(round(max(-1.0, min(1.0, s * gain)) * 32767))
                                             for s in samples))
    fmt = struct.pack("<HHIIHH", 1, channels, rate, rate * channels * 2, channels * 2, 16)
    path.write_bytes(b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVE"
                     + b"fmt " + struct.pack("<I", 16) + fmt
                     + b"data" + struct.pack("<I", len(pcm)) + pcm)


def trim_silence(channels: int, samples: list, floor_db: float = -60.0) -> list:
    """Drop the near-silent start (the server's latency) and end, keeping 10 ms."""
    floor = 10 ** (floor_db / 20) * max((abs(s) for s in samples), default=0.0)
    frames = len(samples) // channels
    loud = [f for f in range(frames)
            if max(abs(samples[f * channels + c]) for c in range(channels)) > floor]
    if not loud:
        return samples
    pad = 480
    start, end = max(0, loud[0] - pad), min(frames, loud[-1] + pad)
    return samples[start * channels:end * channels]


def render(engine: AudioEngine, name: str, seconds: float, fx: dict, events: list,
           tmp: Path) -> Path:
    engine.set_effects({"reverb": 0.0, "delay": 0.0, "size": 0.75, "time": 0.45,
                        "feedback": 0.4, **fx})
    time.sleep(0.4)                                   # let the effect sends settle
    raw = tmp / name
    done = []
    rec = engine.record_start(RECORD_BUFFER, str(raw), "int24", source="mix")
    begin = time.monotonic()
    pending = sorted(events, key=lambda e: e[0])
    live = []                                         # (release at, node)
    while time.monotonic() - begin < seconds:
        now = time.monotonic() - begin
        while pending and pending[0][0] <= now:
            _, synthdef, params, hold = pending.pop(0)
            live.append((now + hold, engine.synth_on(synthdef, params)))
        for item in [x for x in live if x[0] <= now]:
            engine.synth_release(item[1], 2.0)
            live.remove(item)
        time.sleep(0.005)
    for _, node in live:
        engine.synth_release(node, 0.5)
    engine.record_stop(rec, RECORD_BUFFER)
    end = time.monotonic() + 5
    while not done and time.monotonic() < end:
        while not engine.sample_events.empty():
            e = engine.sample_events.get()
            if e[:3] == ("done", "/b_close", RECORD_BUFFER):
                done.append(e)
        time.sleep(0.02)
    if not done:
        raise RuntimeError(f"{name}: the recording was not closed")
    time.sleep(1.2)                                   # the buffer number rests before reuse
    return raw


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="samples/demo")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    config = load_config()
    engine = AudioEngine(ScsynthServer(find_scsynth(config), config), config)
    engine.start()
    tmp = Path(tempfile.mkdtemp(prefix="biome-demo-"))
    try:
        engine.set_master_db(-30)
        for name, seconds, fx, events in phrases(random.Random(args.seed)):
            raw = render(engine, name, seconds, fx, events, tmp)
            channels, rate, samples = wav_frames(raw)
            samples = trim_silence(channels, samples)
            write_wav16(out / name, channels, rate, samples)
            print(f"{name}: {len(samples) / channels / rate:.1f} s")
        if engine.failures:
            print("Server reported:", "; ".join(engine.failures), file=sys.stderr)
            return 1
    finally:
        engine.stop(fade_s=0.2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
