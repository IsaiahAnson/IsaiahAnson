"""Draw the motion over the RunPilot picture, desktop and phone.

Play lights up, a light climbs the ridge, the beacon flares and the visor catches it. Then it starts again.
The picture is read back from each file and written out unchanged. Readers who ask for reduced motion see only that.
Run: python tools/animate_runpilot.py
"""
import random
import re

from section_art import ASSETS, CYCLE, Track, frames, num

TITLE = "RunPilot. A helmeted pilot looks toward a mountain beacon under a ringed planet."
# file, top of the crop, height, corner radius. The phone shows the same picture seven times smaller.
SIZES = {"runpilot.svg": (122, 418, 20), "runpilot-mobile.svg": (0, 724, 42)}
RUN = CYCLE  # one trip per cycle, following the observatory signal
TICK = .05  # seconds. Everything here changes twenty times a second, together (see TICK in section_art for why).

# Everything below is in the picture's own 2172 x 724 pixels.
BEACON = (1449, 291)
RIDGE = Track("M1073 449L1100 440L1130 428L1160 413L1183 417L1203 402L1216 406L1244 384L1272 391L1298 373"
              "L1322 364L1350 347L1372 353L1403 321L1415 320L1432 307L1449 291")
VISOR = "M1650 289Q1690 279 1732 289Q1741 322 1727 360Q1714 378 1682 392Q1664 402 1651 418Q1629 378 1629 348Q1632 312 1650 289Z"
# Depth, drops, seconds per pass, wind angle, typical length, width and peak alpha.
# The painting already has rain. Keep the moving streaks faint and behind the beacon.
RAIN = [
    ("far", 92, 3.2, 18, 32, 1.7, .25),
    ("mid", 46, 2, 19, 52, 2.3, .31),
    ("near", 18, 1.6, 20, 68, 3.2, .34),
]
PITCH = 544  # Taller than the sky plus the longest streak, so two copies always cover it.


def rainfall():
    """Tile along the wind. Only the three enclosing groups need to move."""
    rng = random.Random(173)
    layers = []
    for name, count, period, angle, length, width, alpha in RAIN:
        drops = []
        for i in range(count):
            x = round((i + rng.random()) * 2340 / count)
            y = round(rng.random() * PITCH) - 120
            w = num(width * rng.uniform(.76, 1.2))
            h = round(length * rng.uniform(.68, 1.29))
            opacity = num(alpha * rng.uniform(.5, 1))
            drops.append(f'<use xlink:href="#drop" transform="translate({x} {y}) scale({w} {h})" opacity="{opacity}"/>')
        steps = round(period / TICK)
        layers.append(f'<g transform="skewX(-{angle})"><g class="fx rain" style="--time:{period}s;--fall:{steps}">'
                      f'<g id="rain-{name}">' + "\n".join(drops) + f'</g><use xlink:href="#rain-{name}" y="-{PITCH}"/></g></g>')
    return "\n".join(layers)


def overlay(corner, top, height):
    tails = [(150, 3, "#ffd894", .35), (84, 4, "#ffe2a8", .55), (30, 5, "#fff1cd", .85), (.1, 26, "#ffc766", .3), (.1, 11, "#fffbe6", 1)]
    length = num(RIDGE.length)
    climb = "".join(
        f'<path class="fx climb" style="--tail:{num(tail)}px;--end:{num(tail - RIDGE.length)}px" d="{RIDGE.d}" stroke="{color}" '
        f'stroke-width="{width}" stroke-opacity="{alpha}" stroke-dasharray="{num(tail)} {length}"/>' for tail, width, color, alpha in tails)
    return f"""<style>
.fx {{opacity:0}}
@media (prefers-reduced-motion: no-preference) {{
  .play {{animation:play {RUN}s infinite}}
  .climb {{animation:climb {RUN}s infinite}}
  .flare {{animation:flare {RUN}s infinite}}
  .ring {{animation:ring {RUN}s infinite}}
  .glint {{animation:glint {RUN}s infinite}}
  .catch {{animation:catch {RUN}s infinite}}
  .play,.climb,.flare,.ring,.glint,.catch {{animation-delay:4.5s}}
  .rain {{opacity:1;animation:rain var(--time) steps(var(--fall)) infinite}}
}}
{frames("play", (0, "opacity:0"), (.35, "opacity:1"), (1.1, "opacity:.45"), (3.4, "opacity:.3"), ((4, RUN), "opacity:0"), cycle=RUN, tick=TICK)}
{frames("climb", ((0, .5), "opacity:0;stroke-dashoffset:var(--tail)"), (.7, f"opacity:1;stroke-dashoffset:calc(var(--tail) - {num(RIDGE.length / 15)}px)"), (3.5, "opacity:1;stroke-dashoffset:var(--end)"), ((3.7, RUN), "opacity:0;stroke-dashoffset:var(--end)"), cycle=RUN, tick=TICK)}
{frames("flare", ((0, 3.4), "opacity:0;transform:scale(.4)"), (3.7, "opacity:1;transform:scale(1.15)"), (4.4, "opacity:.62;transform:scale(1)"), (5.1, "opacity:.8;transform:scale(1.04)"), ((6.6, RUN), "opacity:0;transform:scale(.9)"), cycle=RUN, tick=TICK)}
{frames("ring", ((0, 3.55), "opacity:0;transform:scale(.2)"), (3.7, "opacity:.8;transform:scale(.36)"), (4.4, "opacity:.45;transform:scale(.74)"), ((5.6, RUN), "opacity:0;transform:scale(1)"), cycle=RUN, tick=TICK)}
{frames("glint", ((0, 3.6), "opacity:0;transform:translateX(0)"), (3.9, "opacity:.9;transform:translateX(35px)"), (4.9, "opacity:.9;transform:translateX(155px)"), ((5.2, RUN), "opacity:0;transform:translateX(190px)"), cycle=RUN, tick=TICK)}
{frames("catch", ((0, 3.5), "opacity:0;transform:scale(.3)"), (3.8, "opacity:1;transform:scale(1)"), (5, "opacity:.5;transform:scale(.8)"), ((6.4, RUN), "opacity:0;transform:scale(.6)"), cycle=RUN, tick=TICK)}
@keyframes rain {{from {{transform:translateY(0)}} to {{transform:translateY({PITCH}px)}}}}
</style>
<defs>
<clipPath id="card"><rect y="{top}" width="2172" height="{height}" rx="{corner}"/></clipPath>
<clipPath id="visor"><path d="{VISOR}"/></clipPath>
<linearGradient id="rain-light" x2="0" y2="1">
  <stop stop-color="#66bdcd" stop-opacity="0"/>
  <stop offset=".5" stop-color="#88d7e0" stop-opacity=".6"/>
  <stop offset=".87" stop-color="#d7fcff"/>
  <stop offset="1" stop-color="#e7feff" stop-opacity=".25"/>
</linearGradient>
<path id="drop" fill="url(#rain-light)" d="M0 0Q.55 .53 .5 .92Q0 1.08 -.5 .92Q-.55 .53 0 0Z"/>
<linearGradient id="sky-fade" x2="0" y2="1">
  <stop offset=".56" stop-color="white"/>
  <stop offset="1" stop-color="white" stop-opacity="0"/>
</linearGradient>
<mask id="open-sky" maskUnits="userSpaceOnUse" x="0" y="0" width="2172" height="410">
  <rect width="2172" height="310" fill="url(#sky-fade)"/>
  <path d="M910 0H1710L1570 300L1440 268L1190 410H924Z" fill="url(#sky-fade)"/>
  <path d="M1950 0H2172V370H2020Z" fill="url(#sky-fade)"/>
</mask>
<radialGradient id="glow">
  <stop stop-color="#fffcd2" stop-opacity=".98"/>
  <stop offset=".18" stop-color="#ffdc77" stop-opacity=".78"/>
  <stop offset=".53" stop-color="#ffa12b" stop-opacity=".35"/>
  <stop offset="1" stop-color="#ff9423" stop-opacity="0"/>
</radialGradient>
<linearGradient id="shine">
  <stop stop-color="#ff9a2e" stop-opacity="0"/>
  <stop offset=".5" stop-color="#ffb250" stop-opacity=".46"/>
  <stop offset="1" stop-color="#ff9a2e" stop-opacity="0"/>
</linearGradient>
</defs>
<g clip-path="url(#card)">
<g mask="url(#open-sky)">{rainfall()}</g>
<g fill="none" stroke-linecap="round" stroke-linejoin="round">{climb}</g>
<g transform="translate({BEACON[0]} {BEACON[1]})">
  <circle class="fx ring" r="92" fill="none" stroke="#ffdf9a" stroke-width="3"/>
  <g class="fx flare"><circle r="62" fill="url(#glow)"/><ellipse rx="92" ry="3.4" fill="url(#glow)"/><path fill="#fffde9" d="M0-27Q1.5-2 13 0Q1.5 2 0 25Q-1.5 2-13 0Q-1.5-2 0-27Z"/></g>
</g>
<g clip-path="url(#visor)">
  <g transform="translate(1580 270) skewX(-14.7)"><rect class="fx glint" width="62" height="160" fill="url(#shine)"/></g>
  <g transform="translate(1664 322)"><g class="fx catch"><circle r="26" fill="url(#glow)"/><path fill="#fffde9" d="M0-15Q1-1 8 0Q1 1 0 15Q-1 1-8 0Q-1-1 0-15Z"/></g></g>
</g>
<g class="fx play"><circle cx="1820" cy="350" r="56" fill="url(#glow)" opacity=".7"/><path d="M1810 332L1841 350L1809 369Z" fill="#fff0bd"/></g>
</g>"""


def draw(file):
    top, height, corner = SIZES[file]
    picture = re.search(r'xlink:href="(data:image/webp;base64,[^"]+)"', (ASSETS / file).read_text(encoding="utf-8")).group(1)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2172" height="{height}" '
            f'viewBox="0 {top} 2172 {height}" role="img">\n<title>{TITLE}</title>\n'
            f'<image width="2172" height="724" clip-path="url(#card)" xlink:href="{picture}"/>\n'
            f'{overlay(corner, top, height)}\n</svg>\n')


if __name__ == "__main__":
    for file in SIZES:
        (ASSETS / file).write_text(draw(file), encoding="utf-8", newline="\n")
