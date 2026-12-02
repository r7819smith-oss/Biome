"""Placeholder entries for BIOME's five instruments (Stage 1, milestone 1B).

They appear on the home screen and the Launchpad selector and can be chosen, so the
switching between instruments can be tried, but they make no sound: their pads show the
instrument's colour, dimly. Each is replaced by the real instrument in its own stage
(MYCELIUM in Stage 2, SEDIMENT 3, ORBITAL 4, RESONANCE 5, PRISM 6). Names, concepts and
colours are from DESIGN_SPEC.md §1 and §8; the exact RGB values are provisional.
"""

from .base import Instrument


class Placeholder(Instrument):
    available = False
    stage = 0

    @classmethod
    def parameters(cls) -> list:
        return []

    @classmethod
    def describe_controls(cls, mapping: dict) -> str:
        return f"{cls.name} is not built yet (Stage {cls.stage}): it makes no sound."

    def led_state(self, device: str, driver) -> dict:
        r, g, b = (c // 2 for c in self.palette[0])          # 0-255 to 0-127
        dim = (r // 4, g // 4, b // 4)
        return {driver.led_index("pad", x, y): dim for y in range(8) for x in range(8)}

    def visual_state(self) -> dict:
        return {"placeholder": True, "stage": self.stage}


def _placeholder(iid, name, concept, stage, palette):
    return type(name.title().replace(" ", ""), (Placeholder,),
                {"id": iid, "name": name, "concept": concept, "stage": stage, "palette": palette,
                 "__doc__": f"Placeholder for {name} ({concept}), built in Stage {stage}."})


Mycelium = _placeholder("mycelium", "MYCELIUM", "Living sound ecosystems", 2,
                        ((96, 128, 72), (150, 160, 110)))           # moss green, muted organic
Sediment = _placeholder("sediment", "SEDIMENT", "Audio memory and erosion", 3,
                        ((184, 138, 64), (140, 128, 116)))          # ochre, warm grey
Orbital = _placeholder("orbital", "ORBITAL", "Gravitational composition", 4,
                       ((40, 70, 150), (150, 215, 225)))            # deep blue, pale cyan
Prism = _placeholder("prism", "PRISM", "Sound decomposition", 6,
                     ((128, 80, 200), (200, 150, 230)))             # violet, spectral
Resonance = _placeholder("resonance", "RESONANCE", "Virtual acoustic sculpture", 5,
                         ((196, 188, 168), (170, 176, 180)))        # stone, ivory, metal

PLACEHOLDERS = (Mycelium, Sediment, Orbital, Prism, Resonance)
