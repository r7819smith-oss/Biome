"""Build the BIOME manual: manual.src.html -> manual.html -> BIOME-Manual.pdf.

    python3 docs/manual/build.py            # HTML and PDF (PDF needs Node and Playwright)
    python3 docs/manual/build.py --html     # HTML only

The controller diagrams come from diagrams.py; the version table from CHANGELOG.md.
"""

import html
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
import diagrams  # noqa: E402


def first_sentence(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^Roy[^:]*: \"[^\"]*\"\.?\s*", "", text)        # drop a leading quote of Roy
    text = re.sub(r"\*\*|`", "", text)
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    s = m.group(1) if m else text
    return s if len(s) < 230 else s[:227].rsplit(" ", 1)[0] + " …"


# Plain one-line summaries where the changelog's first sentence does not say it well.
OVERRIDES = {
    "0.5.0": "You approved the SEDIMENT release candidate unchanged (\"all approved\"). Stage 3 complete.",
    "0.5.0b9": "Choose your own 4-8 digit access code for the phone and iPad page on the System page; it is kept in BIOME's settings, never in the code on GitHub.",
    "0.5.0b8": "SEDIMENT's Launch Control layout 2: delay above fader 6, reverb above fader 7, the sound's character on the bottom row, Tempo on track ◄ ►, a smaller Shift layer.",
    "0.5.0b7": "While a grid slot is armed or recording you hear the input (at least -12 dB), so you know what you are about to record.",
    "0.5.0b6": "Record and Clear on the grid without holding: Record arms (the grid becomes a level meter), starts and stops; Clear asks, Clear again deletes.",
    "0.5.0b5": "Record into a slot, delete a slot with a confirm, import into the selected slot, and the 64 tiles on the iPad page.",
    "0.5.0b4": "SEDIMENT shaping: Erosion, Resample, Pitch drift, Movement, delay and reverb, Saturation and Diffusion; per-layer Direction, Tone and Width on the Shift layer; mute and latch buttons.",
    "0.5.0b3": "The Samples page becomes a grid of 64 coloured slots, the same on the Launchpad (Custom) and on the screen.",
    "0.5.0b1": "Fossils (Shift + pad keeps a moment; the row under the grid holds eight, also saved as WAV), loops between two pads, and the left column: Latch, Reverse, Loop length, Hold still.",
    "0.5.0a5": "SEDIMENT's Memory length, Memory in and Release together on strip 8.",
    "0.5.0a4": "Every audio start logs the devices and the real sample rate, and warns when it is not 48 kHz (after a fuzzy input you heard on SD-B).",
    "0.5.0a3": "The pads play: a lit pad brings its moment back as a grain cloud; up to four coloured layers; pressure for density; strips 1-4 control the layers.",
    "0.5.0a2": "Changing Sound in or out can no longer leave BIOME silent: a pair that cannot run together falls back to the last pair that worked.",
    "0.5.0a1": "SEDIMENT listens: it keeps the last two minutes of the input and shows them on the pads, newest at the top. Sound in on the System page.",
    "0.4.4rc1": "Update BIOME from GitHub on the mini's System page: check, download, restart into the new version, automatic fallback, Go back.",
    "0.4.3rc1": "Slower growth (down to 0.05) and the Build-up setting; Launchpad page buttons (Session OK, Note Back, Chord picture/controls, Custom Samples, Sequencer Presets, Projects Instruments); the arrows move the field square or the bars.",
    "0.4.2rc1": "Each MYCELIUM voice gets six knobs of its own (for example Drone: Motion, Shimmer, Sub / Drift, Width, Fade).",
    "0.4.1rc2": "The phone and iPad page fits the screen, with Controls, Presets and Sounds panels.",
    "0.4.1rc1": "The phone and iPad page: the field, species, presets and settings in Safari on your home Wi-Fi, after an access code.",
    "0.4.0rc1": "Two sample-playing species, Wanderer and Resonator (eight in all), two new presets, and everything from 0.3.6 to 0.3.16.",
    "0.3.16": "A tap on the Launch Control's Shift latches a second knob layer for every strip: Width, Fade and Detune for synth voices.",
    "0.0.12": "BIOME's first window: drag bars, level meters, status lights, a big mute button and a hold-to-play note, sized for a 7-inch touch screen.",
    "0.0.11": "The controllers play the Stage 0 test voice: pads with velocity and pressure, Launch Control knobs and faders, LED feedback.",
}


def version_log() -> str:
    log = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    rows = []
    for block in re.split(r"^## ", log, flags=re.M)[1:]:
        head, _, body = block.partition("\n")
        m = re.match(r"(\S+) \((.*)\)\s*$", head.strip())
        version, title = (m.group(1), m.group(2)) if m else (head.strip(), "")
        m2 = re.match(r"(\d[^\s:]*): (.*)$", head.strip())             # newer headings: "version: title (notes)"
        if m2:
            version, title = m2.group(1), re.sub(r"\s*\((not tested|includes|on main)[^)]*\)\s*$", "", m2.group(2))
        title = re.sub(r"\s*\([^()]*\b(Roy|waiting|tested)\b[^()]*\)\s*$", "", title)     # a trailing note about who asked or what is pending
        title = re.sub(r",? ?\d{4}-\d{2}-\d{2}$", "", title)
        date = re.search(r"(\d{4})-(\d{2})-(\d{2})", head)
        months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
        when = f" · {int(date.group(3))} {months[int(date.group(2)) - 1]}" if date else ""
        bullets = re.findall(r"^- (.*?)(?=^- |\Z)", body, flags=re.M | re.S)
        text = bullets[0] if bullets else body
        if len(first_sentence(text)) < 40 and len(bullets) > 1:
            text = bullets[1]
        summary = OVERRIDES.get(version) or first_sentence(text)
        rows.append(f"<tr><td>{html.escape(version)}</td><td>{html.escape(title)}{when}</td>"
                    f"<td>{html.escape(summary)}</td></tr>")
    return "\n".join(rows)


def build_html() -> Path:
    src = (HERE / "manual.src.html").read_text(encoding="utf-8")
    parts = {
        "LP_GLOBAL": diagrams.global_launchpad(),
        "LP_MYCELIUM": diagrams.mycelium_launchpad(),
        "LC_MYCELIUM": diagrams.mycelium_launch_control(),
        "LP_SEDIMENT": diagrams.sediment_launchpad(),
        "LC_SEDIMENT": diagrams.sediment_launch_control(),
        "VERSION_LOG": version_log(),
    }
    for key, value in parts.items():
        src = src.replace("{{" + key + "}}", value)
    out = HERE / "manual.html"
    out.write_text(src, encoding="utf-8")
    return out


if __name__ == "__main__":
    page = build_html()
    print("wrote", page)
    if "--html" not in sys.argv:
        subprocess.run(["node", str(HERE / "render_pdf.js"), str(page),
                        str(HERE / "BIOME-Manual.pdf")], check=True)
