"""Instrument modules (Stage 1 onwards). Each instrument is a subclass of
`biome.instruments.base.Instrument` with its own mapping file in
config/controllers/mappings/<id>.json.

To add an instrument: write its module here and add its class to `INSTRUMENTS` (or
replace its placeholder). Nothing else in the core needs to change (DESIGN_SPEC.md §4).
The order here is the order on the home screen and the Launchpad selector.
"""

from .base import Instrument
from .mycelium import Mycelium
from .orbital import Orbital
from .placeholders import PLACEHOLDERS
from .prism import Prism
from .resonance import Resonance
from .sediment import Sediment
from .test_voice import TestVoice

INSTRUMENTS: dict[str, type[Instrument]] = {cls.id: cls for cls in (TestVoice, Mycelium, Sediment, Orbital, *PLACEHOLDERS, Prism, Resonance)}
DEFAULT_INSTRUMENT = TestVoice.id


def instrument_class(instrument_id: str | None = None) -> type[Instrument]:
    """The instrument with this id; the default one if the id is empty or unknown."""
    return INSTRUMENTS.get(instrument_id or DEFAULT_INSTRUMENT, INSTRUMENTS[DEFAULT_INSTRUMENT])
