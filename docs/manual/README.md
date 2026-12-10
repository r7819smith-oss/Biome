# BIOME manual

`BIOME-Manual.pdf` is the player's manual and development log (current: 0.6.0a1).

To rebuild after a change (needs Node with Playwright for the PDF):

    python3 docs/manual/build.py

- `manual.src.html`: the text. `{{...}}` markers are filled in by `build.py`.
- `diagrams.py`: the Launchpad and Launch Control diagrams (follow the mapping files in
  `config/controllers/mappings/` when a layout changes).
- The version table is read from `CHANGELOG.md`; `build.py` has plain one-line
  summaries for versions whose first changelog sentence does not say it well.
- `screenshots.py`: renders the window offscreen to refresh `images/`.
