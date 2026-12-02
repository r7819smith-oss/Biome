"""Instrument modules (Stage 1 onwards). Each instrument is a subclass of
`biome.instruments.base.Instrument` with its own mapping file in
config/controllers/mappings/<id>.json.

To add an instrument: write its module here and add its class to `INSTRUMENTS`. Nothing
else in the core needs to change (DESIGN_SPEC.md §4).
"""

from .base import Instrument
from .test_voice import TestVoice

INSTRUMENTS: dict[str, type[Instrument]] = {cls.id: cls for cls in (TestVoice,)}
DEFAULT_INSTRUMENT = TestVoice.id


def instrument_class(instrument_id: str | None = None) -> type[Instrument]:
    return INSTRUMENTS[instrument_id or DEFAULT_INSTRUMENT]
