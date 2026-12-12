# GitHub profile README

This repo is the public GitHub profile page. `README.md` is a stack of SVG slices from `assets/hud/`, drawn
by Python scripts in `tools/`, with a plain-text version at the bottom. Everything here is public.

## Parts

- `README.md`: the board images, their links and alt text, and the plain-text block.
- `assets/`: the drawn slices (`assets/hud/`) and older cards, chips and project images.
- `tools/build_readme.py`, `tools/build_board.py`: draw the board. They need fontTools and Windows fonts.
- `tools/make_mods_downloads_card.py`, `tools/profile_cards.py`: draw the download cards from Thunderstore.
- `.github/workflows/downloads-card.yml`: redraws those cards daily and force-pushes them to the `stats` branch.

## Commands

- Board: `python tools/build_board.py` (add `--preview preview.html` for a dark and light preview page).
- Cards: `python tools/make_mods_downloads_card.py --out-dir out --readme README.md`
- Tests: `python -m unittest discover -s tools -p "test_*.py"`

## Rules for every change

1. **Public page, public facts only.** No email, phone, home address, machine path, token or private
   detail in the README, alt text, SVGs or scripts. Link only to public repos and pages.
2. **Figures are facts on a snapshot date.** Counts on the board (repos, contributions, mods, downloads) are
   typed into `build_readme.py` and `build_board.py` with the date they show. A changed figure needs the
   date and the alt text and plain-text block updated to match. The profiler readout stays labelled as an
   illustration.
3. **The text lives in the alt text and the plain-text block.** Every image keeps an alt that says what the
   image says. A redraw that changes words in an SVG changes the alt and the plain-text block too.
4. **Rows stay on one line.** Each README row keeps its images on one line with no spaces between them,
   as the comment at the top of `README.md` says, or the board breaks apart.
5. **The card job writes nothing on failure.** `make_mods_downloads_card.py` uses the standard library only,
   and exits with an error when a count cannot be read, so the last good cards stay. Don't add a fallback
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
