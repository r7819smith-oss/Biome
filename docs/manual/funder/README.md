# Funder / conference edition of the manual

A shortened, shareable edition of the player's manual (no deploy commands, hostnames, paths, test-build
notes or development log; adds an About page on how BIOME was made with Claude).

    python3 docs/manual/funder/build_funder.py

Reads `../manual.src.html` and the fragments here (`about.html`, `cover.html`, `today.html`,
`live-reliability.html`, `next.html`). Output: `BIOME-Overview-and-Guide-<version>.pdf`. The player's
manual (`../build.py`) is unchanged. Check the About page whenever facts change.
