"""BIOME's restrained dark look: near-black surfaces, soft grey text, one muted accent.

Sizes are given for the reference screen of 800 x 480 pixels (a typical 7-inch
touchscreen) and multiplied by the window's scale factor.
"""

BACKGROUND = "#0e1011"
PANEL = "#171a1c"
TRACK = "#22272a"
BORDER = "#2b3134"
TEXT = "#c8ccc9"
TEXT_DIM = "#7d8582"
ACCENT = "#5f9e96"        # muted sea-green
ACCENT_DIM = "#35524e"
OK = "#6fae7a"
WARN = "#c9a85a"
BAD = "#c25b4e"
MUTE = "#b8382c"

REFERENCE_SIZE = (800, 480)
MIN_TOUCH = 44            # smallest control height in reference pixels (finger size)
BASE_FONT = 13            # reference font size in pixels


def scale_for(width: int, height: int) -> float:
    rw, rh = REFERENCE_SIZE
    return max(0.75, min(3.0, min(width / rw, height / rh)))
