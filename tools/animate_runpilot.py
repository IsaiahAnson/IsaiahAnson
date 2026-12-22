"""Draw the motion over the RunPilot picture, desktop and phone.

Play lights up, a light climbs the ridge, the beacon flares and the visor catches it. Then it starts again.
The picture is read back from each file and written out unchanged. Readers who ask for reduced motion see only that.
Run: python tools/animate_runpilot.py
"""
from math import cos, pi, radians, sin
import re

from section_art import ASSETS, Track, frames, num

TITLE = "RunPilot. A helmeted pilot looks toward a mountain beacon under a ringed planet."
# file, top of the crop, height, corner radius. The phone shows the same picture seven times smaller.
SIZES = {"runpilot.svg": (122, 418, 20), "runpilot-mobile.svg": (0, 724, 42)}
RUN = 8  # seconds, half of the cycle the headings share
TICK = .05  # seconds. Everything here changes twenty times a second, together (see TICK in section_art for why).

# Everything below is in the picture's own 2172 x 724 pixels.
BEACON = (1449, 291)
RIDGE = Track("M1073 449L1100 440L1130 428L1160 413L1183 417L1203 402L1216 406L1244 384L1272 391L1298 373"
              "L1322 364L1350 347L1372 353L1403 321L1415 320L1432 307L1449 291")
VISOR = "M1650 289Q1690 279 1732 289Q1741 322 1727 360Q1714 378 1682 392Q1664 402 1651 418Q1629 378 1629 348Q1632 312 1650 289Z"
RINGS = (1326, 255.5, 286, 26, -19.8)  # centre, half width, half height, tilt
PLANET = (1322, 285, 138)
# Rain keeps to the open sky, away from the lettering: x, y, length, quarter seconds, delay.
RAIN = [(1010, 96, 84, 5, 0), (1118, 70, 66, 4, .6), (1196, 110, 92, 6, .3), (1322, 84, 70, 5, .9),
        (1436, 100, 88, 5, .15), (1540, 74, 74, 4, .75), (1612, 104, 80, 6, .45), (2010, 92, 86, 5, .55),
        (2104, 76, 70, 6, .1)]


def moon():
    """A small moon that follows the rings and goes behind the planet."""
    cx, cy, rx, ry, tilt = RINGS
    px, py, pr = PLANET
    steps, turns = [], 32
    for i in range(turns + 1):
        a = 2 * pi * i / turns
        u, v = rx * cos(a), ry * sin(a)  # v > 0 is the near side
        x = cx + u * cos(radians(tilt)) - v * sin(radians(tilt))
        y = cy + u * sin(radians(tilt)) + v * cos(radians(tilt))
        hidden = v < 0 and (x - px) ** 2 + (y - py) ** 2 < pr ** 2
        steps.append((i * 16 / turns, f"transform:translate({num(x)}px,{num(y)}px);opacity:{0 if hidden else num(.62 + .38 * sin(a))}"))
    return frames("orbit", *steps, tick=TICK)


def overlay(corner, top, height):
    tails = [(150, 3, "#ffd894", .35), (84, 4, "#ffe2a8", .55), (30, 5, "#fff1cd", .85), (.1, 26, "#ffc766", .3), (.1, 11, "#fffbe6", 1)]
    length = num(RIDGE.length)
    climb = "".join(
        f'<path class="fx climb" style="--tail:{num(tail)}px;--end:{num(tail - RIDGE.length)}px" d="{RIDGE.d}" stroke="{color}" '
        f'stroke-width="{width}" stroke-opacity="{alpha}" stroke-dasharray="{num(tail)} {length}"/>' for tail, width, color, alpha in tails)
    rain = "".join(f'<path class="fx rain" style="--time:{num(n / 4)}s;--start:-{delay}s;--n:{n};--fall:{n * 5}" transform="translate({x} {y})" '
                   f'd="M0 0L{num(-.325 * long)} {long}"/>' for x, y, long, n, delay in RAIN)
    return f"""<style>
.fx {{opacity:0}}
@media (prefers-reduced-motion: no-preference) {{
  .play {{animation:play {RUN}s infinite}}
  .climb {{animation:climb {RUN}s infinite}}
  .flare {{animation:flare {RUN}s infinite}}
  .ring {{animation:ring {RUN}s infinite}}
  .glint {{animation:glint {RUN}s infinite}}
  .catch {{animation:catch {RUN}s infinite}}
  .rain {{animation:rain var(--time) steps(var(--fall)) var(--start) infinite,wet var(--time) steps(var(--n)) var(--start) infinite}}
  .moon {{animation:orbit 16s linear infinite}}
}}
{frames("play", (0, "opacity:0"), (.35, "opacity:1"), (1.1, "opacity:.45"), (3.4, "opacity:.3"), ((4, RUN), "opacity:0"), cycle=RUN, tick=TICK)}
{frames("climb", ((0, .5), "opacity:0;stroke-dashoffset:var(--tail)"), (.7, f"opacity:1;stroke-dashoffset:calc(var(--tail) - {num(RIDGE.length / 15)}px)"), (3.5, "opacity:1;stroke-dashoffset:var(--end)"), ((3.7, RUN), "opacity:0;stroke-dashoffset:var(--end)"), cycle=RUN, tick=TICK)}
{frames("flare", ((0, 3.4), "opacity:0;transform:scale(.4)"), (3.7, "opacity:1;transform:scale(1.15)"), (4.4, "opacity:.62;transform:scale(1)"), (5.1, "opacity:.8;transform:scale(1.04)"), ((6.6, RUN), "opacity:0;transform:scale(.9)"), cycle=RUN, tick=TICK)}
{frames("ring", ((0, 3.55), "opacity:0;transform:scale(.2)"), (3.7, "opacity:.8;transform:scale(.36)"), (4.4, "opacity:.45;transform:scale(.74)"), ((5.6, RUN), "opacity:0;transform:scale(1)"), cycle=RUN, tick=TICK)}
{frames("glint", ((0, 3.6), "opacity:0;transform:translateX(0)"), (3.9, "opacity:.9;transform:translateX(35px)"), (4.9, "opacity:.9;transform:translateX(155px)"), ((5.2, RUN), "opacity:0;transform:translateX(190px)"), cycle=RUN, tick=TICK)}
{frames("catch", ((0, 3.5), "opacity:0;transform:scale(.3)"), (3.8, "opacity:1;transform:scale(1)"), (5, "opacity:.5;transform:scale(.8)"), ((6.4, RUN), "opacity:0;transform:scale(.6)"), cycle=RUN, tick=TICK)}
@keyframes rain {{from {{translate:0 0}} to {{translate:-105px 324px}}}}
@keyframes wet {{0%,100% {{opacity:0}} 20%,60% {{opacity:.34}}}}
{moon()}
</style>
<defs>
<clipPath id="card"><rect y="{top}" width="2172" height="{height}" rx="{corner}"/></clipPath>
<clipPath id="visor"><path d="{VISOR}"/></clipPath>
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
<g stroke="#a9d9d6" stroke-width="2.4" stroke-linecap="round">{rain}</g>
<g class="fx moon"><circle r="13" fill="url(#glow)" opacity=".7"/><circle r="4.6" fill="#fff6d8"/></g>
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
