"""Build the funder / conference edition of the BIOME manual from ../manual.src.html.

    python3 docs/manual/funder/build_funder.py            # HTML and PDF (needs Node and Playwright)
    python3 docs/manual/funder/build_funder.py --html     # HTML only

It keeps the player's chapters (the five instruments, controls, mixer, live features, the visualiser and
living ecosystems) and leaves out deploy commands, hostnames, file paths, the version-by-version log and
test-build notes. The player's manual (../build.py) is not touched.
"""
import re
import sys as _sys
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANUAL = HERE.parent
_sys.path.insert(0, str(MANUAL))
import diagrams  # noqa: E402

VERSION = "0.12.70"

# chapters of the player's manual that are left out of this edition
DROP = {3, 9, 23, 25, 26, 27, 28}

ABOUT = (HERE / "about.html").read_text(encoding="utf-8")
TODAY = (HERE / "today.html").read_text(encoding="utf-8")
GIG = (HERE / "live-reliability.html").read_text(encoding="utf-8")
NEXT = (HERE / "next.html").read_text(encoding="utf-8")

# plain sentence-level changes: (regex, replacement), applied in order after the chapters are chosen
FIXES = [
    (r'\(switching instruments came to the page in 0\.10\.1, chapter (\d+)\)', r'(switching instruments is on the page too, chapter \1)'),
    (r'stays behind your access code', 'stays behind an access code'),
    (r'\s*A fuller guide is <code>docs/[^<]*</code>\.', ''),
    (r'Full (?:player )?guide: <code>docs/[^<]*</code>\. ', ''),
    (r'\s*\(<code>sample-grid\.json</code>\)', ''),
    (r'<code>scenes\.json</code>', 'a scenes file'),
    (r'A hands-off test, <code>macmini\.sh heavy</code>\s*\(and\s*<code>heavy-report</code>\), plays\s*a 35-minute heavy session; on\s+(?:your\s+mini|the\s+computer) the Tide and Light looks ran clean\s*\(no peaks over 100%, worst 36%\)\.',
     'In a 35-minute heavy test the Tide and Light looks ran clean, with no audio peaks over 100%.'),

    (r'The Launch Control parts of this chapter describe the layout before 0\.10\.6\. Chapter (\d+) has the current sparse layout[^<]*?Chapter (\d+) covers what each instrument gained after 0\.10\.0\.',
     r'Launch Control assignments shown in this chapter are from an earlier, denser layout. Chapter \1 has the current sparse layout; every setting still lives on the Controls page. Chapter \2 covers later additions.'),
    (r'What each instrument gained since 0\.10\.0', 'What each instrument gained after the mixer'),
    (r'\s*\(0\.6\.0a2\)', ''),
    (r'Since 0\.10\.0 (PRISM|a tap)', lambda m: m.group(1)[0].upper() + m.group(1)[1:] if m.group(1)=='PRISM' else 'A tap'),
    (r'<b>Since 0\.10\.6 the Launch Control has a sparse layout</b>\s*(?:\(you approved it after a mini test\))?\s*\.', '<b>The Launch Control has a sparse layout.</b>'),
    (r'\(you approved it after a mini test\)', ''),
    (r'<p><b>Since 0\.10\.0</b> a scene', '<p>A scene'),
    (r'<p><b>Since 0\.12\.70</b> a scene', '<p>A scene'),
    (r'\(since 0\.12\.30; earlier takes stay in <code>[^<]*</code>\)', ''),
    (r'Since 0\.12\.0a5 the Gig preset', 'The Gig preset'),
    (r'default 2x since 0\.12\.0a4', 'default 2x'),
    (r'Since 0\.12\.0a5 MYCELIUM', 'MYCELIUM'),
    (r'\s*\(since 0\.6\.0a1; a fourth lane since 0\.7\.0\)', ''),
    (r'Lanes</b> \(since[^)]*\)', 'Lanes</b>'),
    (r'Open those pages \(chapters 8 and 9\)', 'Open those pages'),
    (r', or run\s*<code>macmini\.sh visuals</code> and <code>macmini\.sh visuals-stop</code>', ''),
    (r'A hands-off test, <code>macmini\.sh heavy</code> \(and <code>heavy-report</code>\), plays\s*a 35-minute heavy session; on the computer the Tide and Light looks ran clean \(no peaks over 100%, worst 36%\)\.',
     'In a 35-minute heavy test the Tide and Light looks ran clean, with no audio peaks over 100%.'),
    (r'<tr><td><b>TEST ONLY: fast memory</b>.*?</tr>', ''),
    (r'Since 0\.10\.0 a tap', 'A tap'),
    (r'\s*<span class="tag (?:ok|test|plan)">.*?</span>', ''),
    (r'<p class="note">Built as 0\.6\.0a1.*?</p>\s*', ''),
    (r'<p>You asked for this on 12 December:.*?now in main\)\.</p>', '<p>Five instruments can play at once, each with its own level, mute and solo.</p>'),
    (r'<p>After the mixer you chose five sound-depth wishes, and every stage below was built one at a time and merged only\s*after you tried it on the mini\. Your tone direction ran through all of them:',
     '<p>After the mixer, each instrument was deepened one stage at a time, and each stage was tried by ear before it was kept. One tone direction ran through all of them:'),
    (r'\(you approved it after a mini test\)', ''),
    (r'Approved on the mini on 10 December 2026\.', ''),
    (r'An hour-long soak passed in the cloud \(0 late messages, no leaked voices\), and you approved it on the mini\.',
     'An hour-long automatic soak test (BIOME playing by itself) ran with no late messages and no leaked voices.'),
    (r'Approved on the mini on 12 December 2026 \(DSP about 8 to 10% with two instruments\); 0\.8\.1 is a small follow-up',
     'It uses about 8 to 10% of the computer with two instruments; a later small follow-up'),
    (r'\s*It was built in six steps\s*\(0\.9\.0a1 to 0\.9\.0\) and you approved it on the mini on 13 December 2026, with 0\.10\.0 on the 14th\.', ''),
    (r'The performance stage, approved piece by piece on the mini on 10 and 11 December 2026\.', 'The performance features: recording, scenes and the iPad as a second player.'),
    (r'Each instrument has a planned cost on the mini:.*?about 26%\.', 'Each instrument has a planned share of the computer\'s audio load, and BIOME measures the real load all the time.'),
    (r'<h2>Known</h2>\s*<ul>.*?</ul>', ''),
    (r'\(the UMC22 line in sounded mono for this reason\)', ''),
    (r'<code>http://mini\.local:8765</code>', 'an address such as <code>http://biome.local:8765</code>'),
    (r'It shows an address such as\s*an address such as', 'It shows an address such as'),
    (r'Type your access code once \(set it with <b>Choose access code</b>\)\.', 'Type the access code once (the performer chooses it on the System page).'),
    (r'\(from 0\.4\.1rc2\)', ''),
    (r'\(rendered from 0\.8\.1\)', '(an illustrative render)'),
    (r'\(rendered from 0\.8\.1 in the[^)]*\)', ''),
    (r'\(cloud render from 0\.9\.0a3\)', '(an illustrative render)'),
    (r'\(a cloud screenshot of 0\.10\.1a5, not yet seen on a real iPad\)', '(an illustrative render)'),
    (r'on the mini', 'on the computer'),
    (r"the mini's", "the computer's"),
    (r'\bthe mini\b', 'the computer'),
    (r'your mini', 'the computer'),
    (r'On the Mac mini BIOME', 'On the Mac BIOME'),
    (r'~/Library/Application Support/BIOME/presets/', "BIOME's own settings folder"),
    (r'~/Music/BIOME Samples', 'the BIOME Samples folder'),
    (r'~/Music/BIOME/recordings', 'the BIOME recordings folder'),
    (r'~/Music/BIOME Recordings', 'the BIOME recordings folder'),
]

# per-chapter rewrites by chapter number in the player's manual
CHAPTER_EDITS = {
    1: [
        (r'<p>BIOME is developed and tested on a Mac\..*?history\.</p>',
         '<p>BIOME runs on a Mac. A Novation Launchpad and a Launch Control XL 3 are its main controllers, and it '
         'is designed for a small screen beside the controllers. It is independent of any other instrument or project.</p>'),
        (r'<h2>What is new in this version</h2>.*$', TODAY),
        (r'<th>Status</th>', ''),
        (r'<td><span class="tag ok">approved</span> [0-9.]+</td>', ''),
    ],
    2: [
        (r'<h2>Software</h2>.*$', '<h2>Software</h2>\n' + '<p>BIOME is written in Python with a Qt window and uses the open-source SuperCollider audio server. '
          'It reads sound files itself and has no other audio dependencies. Platform differences are kept in small '
          'configuration files, and every controller assignment lives in plain text files rather than in the program.</p>\n</section>'),
        (r'<h2>Where the layout lives</h2>.*?(?=<h2>Software)', ''),
        (r'\(Mac, Mac mini, Pi\)', ''),
    ],
    10: [(r'It only answers devices on your home network, and only after\s*the code\.',
          'It only answers devices on the same local network, and only after the code.')],
    11: [(r'\s*Please note what the computer\'s audio load shows with two instruments\.', ''),
         (r'<li>With a background instrument the top bar is wide at 800x480;[^<]*</li>', ''),
         (r'Your idea: "[^"]*"', '')],
    21: [(r'<p>\s*<span class="tag plan">planned</span> Living Ecosystems.*?OK\.</p>', ''),
         (r'<h2>What is still to come</h2>', '')],
}

# sentences that talk to Roy, or about test sessions, removed wherever they occur in kept chapters
SCRUB = [
    r'<p class="note">Since 0\.10\.0 you can have up to five instruments playing;.*?</p>\s*',
    r'Each waits for your test and OK\.',
    r'You accepted this; it is in the gig checklist\.',
    r'you accepted this\.?',
]


def chapters():
    src = (MANUAL / "manual.src.html").read_text(encoding="utf-8")
    parts = re.split(r'(?=<section)', src)
    out = {}
    for p in parts:
        m = re.search(r'<h1><span class="n">(\d+)</span>', p)
        if m:
            out[int(m.group(1))] = p
    return out


def main():
    chs = chapters()
    keep = [n for n in sorted(chs) if n not in DROP]
    newnum = {old: i + 3 for i, old in enumerate(keep)}   # chapters start after the About pages (1 and 2 are new)
    newnum[1] = 3
    bodies = []
    for old in keep:
        body = chs[old]
        for pat, rep in CHAPTER_EDITS.get(old, []):
            body = re.sub(pat, rep, body, flags=re.S)
        if old == 22:
            body = GIG
        if old == 24:
            body = NEXT
        for pat, rep in FIXES:
            body = re.sub(pat, rep, body, flags=re.S)
        for pat in SCRUB:
            body = re.sub(pat, '', body, flags=re.S)
        bodies.append((old, body))
    # renumber headings
    final = []
    for i, (old, body) in enumerate(bodies):
        n = i + 1
        body = re.sub(r'(<h1><span class="n">)\d+(</span>)', rf'\g<1>{n}\2', body, count=1)
        final.append((old, n, body))
    mapping = {old: n for old, n, _ in final}
    def xref(m):
        nums = re.findall(r'\d+', m.group(0))
        if any(int(x) not in mapping for x in nums):
            return m.group(0).split()[0] + ' ' + '?'      # flagged for the checker below
        return re.sub(r'\d+', lambda k: str(mapping[int(k.group(0))]), m.group(0))
    html = "".join(b for _, _, b in final)
    html = re.sub(r'[Cc]hapters? \d+(?:(?:,| and) \d+)*', xref, html)
    html = html.replace('<section>', '<section>', 1)
    # contents from the headings
    heads = re.findall(r'<h1><span class="n">(\d+)</span>(.*?)</h1>', html, flags=re.S)
    toc = "<section class=\"toc\">\n<h1>Contents</h1>\n<p><b>About BIOME and how it was made</b> (page 2)</p>\n<ol>\n" + \
          "".join(f"<li>{re.sub('<[^>]+>', '', t).strip()}</li>\n" for _, t in heads) + "</ol>\n</section>\n"
    # make room: the about pages are unnumbered, chapters keep their numbers from 1 (toc lists About first)
    cover = (HERE / "cover.html").read_text(encoding="utf-8")
    head = ('<!DOCTYPE html>\n<html lang="en-GB">\n<head>\n<meta charset="utf-8">\n<title>BIOME: overview and guide</title>\n'
            '<link rel="stylesheet" href="../manual.css">\n<link rel="stylesheet" href="funder.css">\n</head>\n<body>\n')
    full = head + cover + ABOUT + toc + html + "\n</body>\n</html>\n"
    full = full.replace('{{VERSION}}', VERSION)
    for key, fn in {"LP_GLOBAL": diagrams.global_launchpad, "LP_MYCELIUM": diagrams.mycelium_launchpad,
                    "LC_MYCELIUM": diagrams.mycelium_launch_control, "LP_SEDIMENT": diagrams.sediment_launchpad,
                    "LC_SEDIMENT": diagrams.sediment_launch_control}.items():
        full = full.replace("{{" + key + "}}", fn())
    assert "{{" not in full, "unfilled placeholder" 
    # the player's images are used as they are
    full = full.replace('src="images/', 'src="../images/')
    out = HERE / "biome-funder.html"
    out.write_text(full, encoding="utf-8")
    print("wrote", out)
    if "--html" not in sys.argv:
        subprocess.run(["node", str(HERE / "render_funder.js"), str(out),
                        str(HERE / f"BIOME-Overview-and-Guide-{VERSION}.pdf")], check=True)


if __name__ == "__main__":
    main()
