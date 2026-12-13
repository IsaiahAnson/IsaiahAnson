# GitHub profile README

This repo is the public GitHub profile page. `README.md` is a stack of SVG panels from `assets/cavern/`, drawn
by Python scripts in `tools/`, with real text and links under each panel. Everything here is public.

## Parts

- `README.md`: the panels, their alt text, and the text and links under each one. `build_cavern.py` writes it.
- `assets/`: the drawn panels (`assets/cavern/`), the earlier board (`assets/hud/`) and older cards and images.
- `tools/build_cavern.py`: draws the panels and writes `README.md`. It embeds the art in `tools/cavern_art/` and
  uses `build_readme.py` for lettering. It needs fontTools, Pillow and Windows fonts.
- `tools/build_readme.py`, `tools/build_board.py`: drew the earlier boards. Running `build_board.py` puts the old
  README back.
- `tools/downloads_panel.py`: draws the README's downloads panel. The daily job and `build_cavern.py` both use it.
  `build_cavern.py` saves the letter shapes and background it needs in `tools/downloads_panel_data.json`.
- `tools/make_mods_downloads_card.py`, `tools/profile_cards.py`: the daily job and the older download cards.
- `.github/workflows/downloads-card.yml`: redraws the panel and cards daily from Thunderstore and force-pushes them
  to the `stats` branch. The README loads `downloads-panel.svg` from there.

## Commands

- README: `python tools/build_cavern.py` (add `--preview preview.html` for a dark and light preview page).
- Cards: `python tools/make_mods_downloads_card.py --out-dir out --readme README.md`
- Tests: `python -m unittest discover -s tools -p "test_*.py"`

## Rules for every change

1. **Public page, public facts only.** No email, phone, home address, machine path, token or private
   detail in the README, alt text, SVGs or scripts. Link only to public repos and pages.
2. **Figures are live or rounded down.** The downloads panel is live and carries its own date. Counts typed
   into `build_cavern.py` are a snapshot from the date in `AS_OF`, and the README and the mods panel only show
   them rounded down ("4.4K+"), so they stay true as downloads grow. Don't put an exact count in README text.
   The tools dashboard stays labelled as demo data.
3. **The text lives in the alt text and under each panel.** Text inside an image can't be selected. Every image
   keeps an alt that says what the image says. A redraw that changes words in an SVG changes the alt and the
   text under the panel too.
4. **Rows stay on one line.** The three link buttons at the bottom of `README.md` stay on one line with no
   spaces between them, or the row breaks apart.
5. **The card job writes nothing on failure.** `make_mods_downloads_card.py` and the modules it imports use the
   standard library only, and exit with an error when a count cannot be read or an image cannot be drawn, so the
   last good images stay. Don't add a fallback
   value, a partial write or a pip install to that path.
6. **Measured hero text.** `profile_cards_data.json` holds widths measured for the strings in `HERO`.
   `draw()` refuses to run when they don't match; don't remove that check. A HERO text change needs a new
   measurement.
7. **Main gets no bot commits.** The daily job pushes only to the `stats` branch.
8. **Claude workflows.** Both Claude workflows run `claude-opus-5-5`. `claude.yml` skips pull requests
   from forks and only answers the owner, members and collaborators; keep those guards.

## Working rules

- Never commit to `main` directly. One topic per branch and pull request.
- A change to `project_count` or the card scripts comes with a test in `tools/test_profile_cards.py`.

## Reviewing a pull request

- Check the change against the rules above first, then look for bugs.
- Say which rule a finding breaks and name the file and line.
- Flag a behaviour change in `tools/` that has no test.
- Skip style, colours and layout taste, and problems that were there before the pull request.
