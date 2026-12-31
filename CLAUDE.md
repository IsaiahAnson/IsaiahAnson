# GitHub profile README

This repo is the public GitHub profile page. Edit the text and links in `README.md` directly.
The lookout illustration uses desktop and mobile crops. All published content is public.

## Parts

- `README.md` features three game plugins with direct Thunderstore package links. The full catalog links to their
  source repositories. Add new plugins to the catalog,
  update the totals in the text and include `assets/proj-<name>.png` (128 px, rounded like the others).
  Add Thunderstore releases to `MODS` in `tools/make_mods_downloads_card.py`.
- `assets/agentic-hq/` holds the desktop and Android screenshots for the two demo galleries.
- `assets/lookout/`: the hero, project marks, heading drawings, project banners and lakeside footer.
  `tools/lookout.html` and `tools/camp.html` draw the hero and campsite pictures, both sizes of each. The `tools/animate_*.py`
  scripts draw the motion over the pictures. `tools/section_art.py` draws the three heading drawings.
  `runpilot-banner.*` is the earlier RunPilot banner, kept but not shown.
- `tools/downloads_lookout.py`: the current downloads graphic, one colour per game, generated for desktop and mobile.
  A new game needs a colour in `GAMES` there and in `tools/profile_cards.py`.
- `assets/`: the drawn panels (`assets/cavern/`), the earlier board (`assets/hud/`) and older cards and images.
- `tools/build_cavern.py`: rebuilds the previous design and overwrites `README.md`. It embeds the art in `tools/cavern_art/` and
  uses `build_readme.py` for lettering. It needs fontTools, Pillow and Windows fonts.
- `tools/build_readme.py`, `tools/build_board.py`: drew the earlier boards. Running `build_board.py` puts the old
  README back.
- `tools/downloads_panel.py`: draws the archived cavern panel for `build_cavern.py`.
  `build_cavern.py` saves the letter shapes and background it needs in `tools/downloads_panel_data.json`.
- `tools/make_mods_downloads_card.py`, `tools/profile_cards.py`: the daily job and the older download cards.
- `.github/workflows/downloads-card.yml`: redraws the panel and cards daily from Thunderstore and force-pushes them
  to the `stats` branch. The README loads `downloads-panel.svg` and `downloads-mobile.svg` from there.

## Commands

- Hero: open `tools/lookout.html` in Chrome on Windows with Baskerville Old Face installed. Save both the default and `?mobile` versions in `assets/lookout/`. Run `python tools/animate_lookout.py` to embed both images in the animated SVGs. Keep the lettering still and respect reduced motion.
- Heading drawings: `python tools/section_art.py` draws both sizes, their stills and the three still icons.
- Agentic HQ: `python tools/animate_hq.py` adds the northern lights, stars, observatory signal and lake reflections
  over the WebP stills. Keep the capitals 92 pixels tall at 2172 pixels wide in both crops to match RunPilot.
  Capture the desktop and Android interfaces in isolated browser sessions with fictional data only.
  Check each capture for private details. Label local builds and demo data in both galleries.
  Link each preview to the full-size screenshot.
- Project banners: `python tools/animate_runpilot.py` redraws the RunPilot motion and retains the underlying picture.
  When the resting art changes for RunPilot, export both SVGs at their native sizes with reduced motion
  enabled in Chrome. Save the canvas as WebP at quality 0.95 alongside each SVG with the same stem.
- Footer: open `tools/camp.html` and save both pictures in `assets/lookout/`. Then run `python tools/animate_camp.py`.
- Cards: `python tools/make_mods_downloads_card.py --out-dir out --readme README.md`
- Tests: `python -m unittest discover -s tools -p "test_*.py"`

## Rules for every change

1. **Public page, public facts only.** No email, phone, home address, machine path, token or private
   detail in the README, alt text, SVGs or scripts. Link only to public repos and pages.
2. **Figures are live or rounded down.** The downloads panel is live and carries its own date. Counts typed
   into the README are snapshots rounded down ("4.4K+"), so they stay true as downloads grow. Don't put an exact count in README text.
   The tools dashboard stays labelled as demo data.
3. **The text lives in the alt text and under each panel.** Text inside an image can't be selected. Every image
   keeps an alt that says what the image says. A redraw that changes words in an SVG changes the alt and the
   text under the panel too. Every image link needs a name. Put an unlinked image inside `<picture>`: GitHub links any
   other image to its own file, and with an empty alt that link has no name.
4. **Mobile layout.** Keep both sizes of the hero, section drawings, RunPilot banner and downloads panel. Write `&nbsp;` for a space inside `<code>`, or the tag splits on phones. Test the native mod dropdown in both themes.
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
9. **Motion is decoration.** Place reduced-motion sources first in each picture for browsers that don't pass
   the preference into embedded SVGs. The download panel stays static. Every animation sits inside
   `@media (prefers-reduced-motion: no-preference)`. Names, words and numbers never move. The images share one clock
   that starts when the page loads, so a light can travel down the page every 16 seconds: keep new motion in step with that cycle.
   Any change inside a picture makes the browser redraw all of it, so slow motion (twinkles, water, mist, flames) runs in `steps()`
   that change five to twenty times a second, together. Only the travelling lights move on every frame.

## Working rules

- Never commit to `main` directly. One topic per branch and pull request.
- A change to `project_count` or the card scripts comes with a test in `tools/test_profile_cards.py`.

## Reviewing a pull request

- Check the change against the rules above first, then look for bugs.
- Say which rule a finding breaks and name the file and line.
- Flag a behaviour change in `tools/` that has no test.
- Skip style, colours and layout taste, and problems that were there before the pull request.
