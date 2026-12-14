"""Controller diagrams for the BIOME manual (HTML snippets).

The Launchpad Pro MK3 is drawn as its full 10 x 10 Programmer-mode layout: the Shift
corner and the top row, the left and right columns, the 8 x 8 grid, the row under the
grid (track select) and the outer bottom row. Labels follow the mapping files in
config/controllers/mappings/ (global.json plus the instrument's own file).
"""

from html import escape

TOP = ["◄", "►", "Session", "Note", "Chord", "Custom", "Sequencer", "Projects"]
LEFT = ["▲", "▼", "Clear", "Duplicate", "Quantise", "Fixed Length", "Play", "Record"]

# What every instrument shares (global.json).
GLOBAL_TOP = ["Move left", "Move right", "OK", "Back", "Picture / Controls", "Samples page",
              "Presets page", "Instruments page"]
GLOBAL_LEFT = {0: "Move up", 1: "Move down", 7: "Record line in"}
GLOBAL_RIGHT = {6: "All notes off", 7: "Mute"}


def _cell(cls, printed="", job="", colour=None):
    style = f' style="--c:{colour}"' if colour else ""
    p = f'<span class="p">{escape(printed)}</span>' if printed else ""
    j = f'<span class="j">{escape(job)}</span>' if job else ""
    return f'<div class="lp {cls}"{style}>{p}{j}</div>'


def launchpad(corner="", left=None, track=None, bottom=None, grid=None, grid_note="",
              title=""):
    """left/track/bottom: {index: (job, colour or None)}; grid: 8x8 list of colours or
    None, or a callable (x, y) -> (label, colour)."""
    left = left or {}
    track = track or {}
    bottom = bottom or {}
    cells = []
    cells.append(_cell("btn corner", "Shift", corner, "#6b7280" if corner else None))
    for i in range(8):
        cells.append(_cell("btn top", TOP[i], GLOBAL_TOP[i], "#55606e"))
    cells.append('<div class="lp blank"></div>')
    for y in range(8):
        job = GLOBAL_LEFT.get(y) or (left.get(y, ("", None))[0])
        col = "#55606e" if y in GLOBAL_LEFT else left.get(y, ("", None))[1]
        if y == 7:
            col = "#8b2b2b"
        cells.append(_cell("btn left", LEFT[y], job, col))
        for x in range(8):
            label, colour = ("", None)
            if callable(grid):
                label, colour = grid(x, y)
            cells.append(_cell("pad", "", label, colour))
        rj = GLOBAL_RIGHT.get(y, "")
        rc = {6: "#a35a10", 7: "#a11d1d"}.get(y)
        cells.append(_cell("btn right", "", rj, rc))
    cells.append('<div class="lp blank"></div>')
    for x in range(8):
        job, colour = track.get(x, ("", None))
        cells.append(_cell("btn track", "", job, colour))
    cells.append('<div class="lp blank"></div>')
    cells.append('<div class="lp blank"></div>')
    for x in range(8):
        job, colour = bottom.get(x, ("", None))
        cells.append(_cell("btn bottom", "", job, colour))
    cells.append('<div class="lp blank"></div>')
    cap = f'<div class="lpnote">{grid_note}</div>' if grid_note else ""
    head = f'<div class="lptitle">{escape(title)}</div>' if title else ""
    return (f'<figure class="lpwrap">{head}<div class="lpgrid">{"".join(cells)}</div>{cap}'
            f'<div class="lplegend">Row under the grid = the Pro’s track-select buttons; '
            f'the row below that = its outer bottom row.</div></figure>')


def launch_control(rows, title="", note=""):
    """rows: list of 8 strips, each a dict with top, mid, bot, fader, up, low and colour."""
    head = "".join(f"<th>Strip {i + 1}</th>" for i in range(8))
    def line(name, key):
        tds = []
        for s in rows:
            v = s.get(key, "")
            colour = s.get("colour")
            style = f' style="border-top:3px solid {colour}"' if colour and key == "top" else ""
            tds.append(f"<td{style}>{v}</td>")
        return f"<tr><th class='rowh'>{name}</th>{''.join(tds)}</tr>"
    body = "".join(line(n, k) for n, k in (("Top knob", "top"), ("Middle knob", "mid"),
                                           ("Bottom knob", "bot"), ("Fader", "fader"),
                                           ("Upper button", "up"), ("Lower button", "low")))
    t = f'<div class="lptitle">{escape(title)}</div>' if title else ""
    n = f'<div class="lpnote">{note}</div>' if note else ""
    return (f'<figure class="lcwrap">{t}<table class="lc"><tr><th></th>{head}</tr>{body}'
            f'</table>{n}</figure>')


# --- the diagrams used in the manual -------------------------------------------------

SPECIES = [("Drone", "#78c846"), ("Mist", "#6e96dc"), ("Pluck", "#f08c28"),
           ("Pulse", "#e64682"), ("Bloom", "#96e1d2")]


def global_launchpad():
    return launchpad(corner="the instrument’s modifier",
                     grid=lambda x, y: ("", None),
                     grid_note="The 8 x 8 grid belongs to the instrument (or to the page "
                               "that is open). Buttons left blank are the instrument’s own.",
                     title="Launchpad Pro MK3: buttons that work the same everywhere")


def mycelium_launchpad():
    import random
    rnd = random.Random(7)
    field = {}
    for _ in range(11):
        field[(rnd.randrange(8), rnd.randrange(8))] = rnd.choice(SPECIES)[1]
    return launchpad(
        corner="Freeze (hold + organism)",
        left={2: ("Hold + organism: remove", "#5a3b3b"), 3: ("Hold + organism: copy", "#3b4a5a"),
              4: ("Next scale (Shift: key)", "#3d5a3d"), 5: ("Thin out weakest", "#5a4b3b"),
              6: ("Pause / resume field", "#3d5a3d")},
        track={i: (n, c) for i, (n, c) in enumerate(SPECIES)} | {5: ("Fade whole field", "#6b5a3b")},
        bottom={i: (f"Seed {n}", c) for i, (n, c) in enumerate(SPECIES)},
        grid=lambda x, y: ("", field.get((x, y), "#1d2420")),
        grid_note="The grid is the field. Empty pad: plant the chosen species. Organism: "
                  "select it; hold 0.6 s to remove it; press harder to feed it. Each column "
                  "is a scale note; each row up is two scale notes higher.",
        title="MYCELIUM on the Launchpad Pro MK3")


def sediment_launchpad():
    def mem(x, y):
        level = 0.15 + 0.8 * abs(((x * 37 + y * 11) % 17) / 17 - 0.4)
        if y >= 6 and x < 3:
            level = 0.05
        r, g, b = int(60 + 150 * level), int(40 + 100 * level), int(15 + 40 * level)
        if (x, y) == (2, 1):
            return ("", "#2fb3a6")
        if (x, y) == (5, 3):
            return ("", "#e05a8a")
        return ("", f"rgb({r},{g},{b})")
    gold = "#c9a227"
    return launchpad(
        corner="Keep a fossil (Shift + pad, or Shift while playing)",
        left={2: ("Hold + pad: stop layer", "#5a3b3b"), 3: ("Latch", "#3b4a5a"),
              4: ("Reverse", "#3d5a3d"), 5: ("Loop length", "#5a4b3b"), 6: ("Hold still", "#3d5a3d")},
        track={i: (f"Fossil {i + 1}", gold) for i in range(8)},
        grid=mem,
        grid_note="The grid is the memory: the top row is the newest 15 seconds, each row "
                  "below is 15 seconds older; sound enters at the top right. Brightness = how "
                  "loud, earth to ochre = dull to bright. Press to play that moment; a "
                  "playing pad pulses in its layer’s colour.",
        title="SEDIMENT on the Launchpad Pro MK3")


def mycelium_launch_control():
    strips = []
    own = {"Drone": "Motion", "Mist": "Breath", "Pluck": "Activity", "Pulse": "Chaos",
           "Bloom": "Motion"}
    for i, (n, c) in enumerate(SPECIES):
        strips.append(dict(top=f"{n} {own[n].lower()}", mid="Tone",
                           bot="Octave", fader=f"{n} level", up="Fade species out / in",
                           low="Seed it", colour=c))
    brown = "#8a6a45"
    strips.append(dict(top="Growth", mid="Population", bot="Resources", fader="Delay send",
                       up="Fade whole field", low="Thin out", colour=brown))
    strips.append(dict(top="Spread", mid="Mutation", bot="Pulse tempo", fader="Reverb send",
                       up="", low="All notes off", colour=brown))
    strips.append(dict(top="Lifespan", mid="Harmony", bot="Movement", fader="Master volume",
                       up="", low="Mute", colour=brown))
    return launch_control(strips, "MYCELIUM on the Launch Control XL 3 (default strips)",
                          "Strips 1-5 follow the species placed on them (strip slots); the top knob is that species\u2019 own first knob. "
                          "Tap Shift for the second knob layer (lights go paler). Track ◄ ► "
                          "step the scale; Play pauses the field; page up/down step presets.")


def sediment_launch_control():
    cols = ["#2fb3a6", "#e05a8a", "#8a5ad6", "#5ab85a"]
    strips = [dict(top="Speed", mid="Grain size", bot="Scatter", fader=f"Layer {i + 1} level",
                   up="Mute layer", low="Latch layer", colour=c) for i, c in enumerate(cols)]
    ochre = "#b88a40"
    strips.append(dict(top="Erosion", mid="Resample", bot="Saturation", fader="Fossil level",
                       colour=ochre))
    strips.append(dict(top="Delay time", mid="Delay feedback", bot="Movement",
                       fader="Delay send", colour=ochre))
    strips.append(dict(top="Reverb size", mid="Diffusion", bot="Pitch drift",
                       fader="Reverb send", low="All notes off", colour=ochre))
    strips.append(dict(top="Memory length", mid="Memory in", bot="Release",
                       fader="Master volume", low="Mute", colour=ochre))
    return launch_control(strips, "SEDIMENT on the Launch Control XL 3 (layout 2)",
                          "Shift layer (tap Shift): strips 1-4 become Direction, Tone and "
                          "Width; strips 5-8 never change. Track ◄ ►: Tempo -1 / +1 bpm "
                          "(10 with Shift). Play: Hold still. Page up/down: presets.")
