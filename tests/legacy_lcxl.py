"""The Launch Control layout before 0.10.6a1 (the sparse layout), kept for tests.

The instruments still implement every action the old layout put on the Launch Control
(loop handles, locks, the Shift knob layer, rhythm buttons ...); those actions are now on
the Launchpad or the screen. Tests of that behaviour load the old mapping files from
tests/legacy_lcxl/ and switch the knob layers on. Tests of the real layout use
biome.core.session.load_mapping and tests/test_lcxl_sparse.py."""

import importlib
from pathlib import Path

from biome.core import session

LEGACY_DIR = Path(__file__).resolve().parent / "legacy_lcxl"
MODULES = ("mycelium", "orbital", "resonance", "prism", "sediment")


def set_knob_layers(on: bool) -> None:
    for name in MODULES:
        importlib.import_module(f"biome.instruments.{name}").KNOB_LAYER = on


def legacy_mapping(instrument: str = "test_voice") -> dict:
    """load_mapping() on the old files, and the Shift knob layers switched on (they stay on for
    the rest of the run; tests/test_lcxl_sparse.py switches them off again in its setUp)."""
    set_knob_layers(True)
    original = session.MAPPING_DIR
    session.MAPPING_DIR = LEGACY_DIR if (LEGACY_DIR / f"{instrument}.json").exists() else original
    try:
        return session.load_mapping(instrument)
    finally:
        session.MAPPING_DIR = original
