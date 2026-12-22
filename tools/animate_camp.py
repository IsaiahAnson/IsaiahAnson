"""Draw the motion over the campsite picture, desktop and phone.

The northern lights ripple, the lake glints and the fire burns. Once per cycle, as the sun comes up in the last heading,
a star falls into the fire and it flares. Readers who ask for reduced motion see the picture with a steady glow.
Run: python tools/animate_camp.py
"""
from base64 import b64encode
from random import Random

from section_art import ASSETS, SPARK, TICK, frames, num

TITLE = "A fox by a campfire under the northern lights."
# Everything below is in the desktop picture's own units, 860 x 128. The phone shows 420 of them, from x = 429.
SIZES = {False: ("camp", 0, 860, 8), True: ("camp-mobile", 429, 420, 9)}  # file, left edge, width, corner radius
FIRE = (624, 107)  # the foot of the flames
FALL = (-128, -100)  # where the star starts, seen from the middle of the fire

# Bright stars of the picture: x, y, size, seconds, delay.
STARS = [(66, 10, 1, 5.2, 1), (377, 17, 1, 6.1, 3.4), (345.5, 1.5, .9, 4.7, 2.2), (135, 28.5, .5, 5.6, 4), (212, 22.5, .45, 4.4, .6),
         (469, 33, .5, 4.9, 1.7), (574.5, 12.5, .6, 5.8, 3), (704, 33, .7, 5.1, .4), (733, 35, .65, 6.4, 2.6), (743.5, 28.5, .75, 4.6, 3.9)]
# Curtains of the northern lights: x, y, half width, half height. They stay above the mountains and clear of the trees.
LIGHTS = [(128, 22, 84, 16), (236, 24, 96, 20), (345, 21, 92, 18), (456, 24, 100, 18), (566, 20, 90, 20), (676, 16, 78, 14)]
# Lamps across the lake. Each one shimmers in the water.
LAMPS = (145, 152, 181, 197, 202, 241, 265, 403, 419, 436, 494, 503)
# Fireflies: x, y, drift, seconds, delay.
FLIES = [(118, 78, 16, -12, 9, 2), (60, 92, 22, -9, 11, 5), (92, 104, -18, -14, 10, 8), (486, 78, 18, -13, 10, 1), (532, 96, -16, -18, 12, 6),
         (672, 74, -12, -16, 11, 3), (776, 80, 20, -14, 10, 7), (806, 98, -18, -16, 12, 2), (838, 90, -14, 12, 9, 4), (822, 112, 16, -20, 13, 9)]
# Embers: x, y, radius, seconds, delay.
EMBERS = [(623, 94.73, .71, 2.4, 1.75), (618.32, 90.97, .97, 2.32, 4.12), (620.55, 97.49, .84, 3.94, 3.12), (627.83, 96.83, .71, 3.67, 4.02),
          (621.53, 100.21, .55, 2.32, 2.83), (630.55, 100.43, .93, 3.65, .06), (627.57, 95.84, .56, 3.19, 3.12), (621.17, 95.73, .61, 3.15, .83),
          (619.71, 98.4, .58, 3.58, 2.45), (629.69, 92.45, .49, 2.31, 4.36)]
# Sparks thrown up when the star lands: where each one goes.
BURST = [(-30, -34), (-19, -50), (-9, -42), (-3, -62), (6, -48), (13, -60), (21, -40), (31, -30), (-24, -20), (26, -18)]
# The painted flames, seen from FIRE: outline, colour, seconds, delay.
FLAMES = [("M-9-1Q-15-5-8-15Q-9-11-5-9Q-7-17-1-27Q-2-22 2-18Q8-13 3-9Q8-10 9-17Q15-7 7-1Z", "#ff7b1f", 1.3, 0),
          ("M-7-1Q-11-7-8-10Q-7-7-4-7Q-5-11-1-20Q0-17 2-12Q3-8 2-6Q6-6 8-12Q10-4 5-1Z", "#ffd347", .94, .4),
          ("M-4 0Q-6-5 0-12Q0-5 3-4L5-5 3 0Z", "#ffffce", .72, .2)]

STYLE = f"""
.fx{{opacity:0}}
.flame{{opacity:.4}}
@media (prefers-reduced-motion:no-preference){{
  .lights{{animation:breathe var(--t) steps(var(--n)) var(--s) infinite alternate}}
  .rays{{animation:slide var(--t) steps(var(--n)) infinite}}
  .star{{animation:twinkle var(--t) steps(var(--n)) var(--s) infinite}}
  .glint{{animation:glint var(--t) steps(var(--n)) var(--s) infinite}}
  .fly{{animation:fly var(--t) steps(var(--n)) var(--s) infinite}}
  .ember{{animation:drift var(--t) steps(var(--n)) var(--s) infinite}}
  .flame{{animation:warmth 4s steps(4) infinite}}
  .fire{{opacity:1}}
  .lick{{animation:lick var(--t) steps(var(--n)) var(--s) infinite alternate}}
  .leap{{animation:leap 16s infinite}}
  .fall{{animation:fall 16s linear infinite}}
  .flare{{animation:flare 16s infinite}}
  .burst{{animation:burst 16s infinite}}
  .blink{{animation:blink 16s step-end infinite}}
}}
@keyframes breathe{{from{{opacity:.25}}to{{opacity:1}}}}
@keyframes slide{{to{{transform:translateX(var(--x))}}}}
@keyframes twinkle{{0%,50%,100%{{opacity:0;transform:scale(.4)}}75%{{opacity:1;transform:scale(1)}}}}
@keyframes glint{{0%,50%,100%{{opacity:0;transform:translateX(-2px)}}75%{{opacity:.8;transform:translateX(2px)}}}}
@keyframes fly{{0%,100%{{opacity:0;transform:translate(0,0)}}25%{{opacity:.9;transform:translate(calc(var(--x)*.7),calc(var(--y)*.3))}}50%{{opacity:.35;transform:translate(var(--x),var(--y))}}75%{{opacity:.95;transform:translate(calc(var(--x)*.3),calc(var(--y)*.8))}}}}
@keyframes drift{{0%{{opacity:0;transform:none}}25%{{opacity:1;transform:translate(0,-9px)}}50%{{opacity:.9;transform:translate(1px,-17px)}}75%{{opacity:.75;transform:translate(-5px,-25px)}}100%{{opacity:0;transform:translate(-9px,-33px)}}}}
@keyframes warmth{{0%,100%{{opacity:.24}}10%{{opacity:.5}}20%{{opacity:.3}}30%{{opacity:.65}}40%{{opacity:.2}}50%{{opacity:.45}}60%{{opacity:.25}}70%{{opacity:.6}}80%{{opacity:.18}}90%{{opacity:.45}}}}
@keyframes lick{{0%{{transform:none}}33.33%{{transform:scale(1.02,1.12) skewX(-3deg)}}66.67%{{transform:scale(1.05,1.02) skewX(3deg)}}100%{{transform:scale(1,1.2) skewX(-1deg)}}}}
{frames("leap", ((0, 14.55), "transform:none"), (14.8, "transform:scale(1.12,1.75)"), (15.2, "transform:scale(1.06,1.35)"), (16, "transform:none"), tick=.05)}
{frames("fall", ((0, 13.85), f"opacity:0;transform:translate({FALL[0]}px,{FALL[1]}px)"), (14, "opacity:1"), (14.5, "opacity:1"), ((14.6, 16), "opacity:0;transform:translate(0,0)"))}
{frames("flare", ((0, 14.5), "opacity:0;transform:scale(.3)"), (14.7, "opacity:1;transform:scale(1)"), (15.1, "opacity:.6;transform:scale(1.06)"), (16, "opacity:0;transform:scale(1.1)"), tick=.05)}
{frames("burst", ((0, 14.55), "opacity:0;transform:translate(0,0)"), (14.8, "opacity:1;transform:translate(calc(var(--x)*.45),calc(var(--y)*.45))"), (15.4, "opacity:.9;transform:translate(calc(var(--x)*.85),calc(var(--y)*.85))"), (16, "opacity:0;transform:translate(var(--x),var(--y))"), tick=.05)}
{frames("blink", (0, "opacity:0"), (5, "opacity:1"), (5.16, "opacity:0"), (14.95, "opacity:1"), (15.1, "opacity:0"), (15.25, "opacity:1"), (15.4, "opacity:0"), (16, "opacity:0"))}
"""

DEFS = """<defs>
<clipPath id="card"><rect width="{width}" height="128" rx="{corner}"/></clipPath>
<radialGradient id="glow"><stop stop-color="#ffce6b" stop-opacity=".66"/><stop offset="1" stop-color="#f96419" stop-opacity="0"/></radialGradient>
<radialGradient id="flash"><stop stop-color="#ffd98a" stop-opacity=".8"/><stop offset=".3" stop-color="#f09a3a" stop-opacity=".45"/><stop offset="1" stop-color="#b8521a" stop-opacity="0"/></radialGradient>
<radialGradient id="fly"><stop stop-color="#ffd977" stop-opacity=".8"/><stop offset="1" stop-color="#ffb640" stop-opacity="0"/></radialGradient>
<radialGradient id="soft"><stop stop-color="#fff"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<linearGradient id="near" gradientUnits="userSpaceOnUse" x2="173" spreadMethod="repeat"><stop offset="0" stop-color="#7dffd0" stop-opacity=".06"/><stop offset=".05" stop-color="#7dffd0" stop-opacity=".3"/><stop offset=".11" stop-color="#7dffd0" stop-opacity=".1"/><stop offset=".16" stop-color="#7dffd0" stop-opacity=".42"/><stop offset=".21" stop-color="#7dffd0" stop-opacity=".2"/><stop offset=".27" stop-color="#7dffd0" stop-opacity=".34"/><stop offset=".36" stop-color="#7dffd0" stop-opacity=".03"/><stop offset=".47" stop-color="#7dffd0" stop-opacity=".08"/><stop offset=".52" stop-color="#7dffd0" stop-opacity=".38"/><stop offset=".56" stop-color="#7dffd0" stop-opacity=".16"/><stop offset=".62" stop-color="#7dffd0" stop-opacity=".46"/><stop offset=".7" stop-color="#7dffd0" stop-opacity=".06"/><stop offset=".83" stop-color="#7dffd0" stop-opacity=".02"/><stop offset=".9" stop-color="#7dffd0" stop-opacity=".22"/><stop offset=".95" stop-color="#7dffd0" stop-opacity=".1"/><stop offset="1" stop-color="#7dffd0" stop-opacity=".06"/></linearGradient>
<linearGradient id="far" gradientUnits="userSpaceOnUse" x2="251" spreadMethod="repeat"><stop offset="0" stop-color="#9ff5e6" stop-opacity=".03"/><stop offset=".08" stop-color="#9ff5e6" stop-opacity=".26"/><stop offset=".13" stop-color="#9ff5e6" stop-opacity=".12"/><stop offset=".2" stop-color="#9ff5e6" stop-opacity=".3"/><stop offset=".33" stop-color="#9ff5e6" stop-opacity=".02"/><stop offset=".41" stop-color="#9ff5e6" stop-opacity=".2"/><stop offset=".45" stop-color="#9ff5e6" stop-opacity=".08"/><stop offset=".5" stop-color="#9ff5e6" stop-opacity=".33"/><stop offset=".58" stop-color="#9ff5e6" stop-opacity=".14"/><stop offset=".64" stop-color="#9ff5e6" stop-opacity=".28"/><stop offset=".78" stop-color="#9ff5e6" stop-opacity=".02"/><stop offset=".86" stop-color="#9ff5e6" stop-opacity=".24"/><stop offset=".92" stop-color="#9ff5e6" stop-opacity=".09"/><stop offset="1" stop-color="#9ff5e6" stop-opacity=".03"/></linearGradient>
<linearGradient id="tail" gradientUnits="userSpaceOnUse" x2="-46" y2="-36"><stop stop-color="#fff6d8"/><stop offset="1" stop-color="#ffe2a0" stop-opacity="0"/></linearGradient>
<mask id="sky" maskUnits="userSpaceOnUse" x="0" y="0" width="860" height="60">{curtains}</mask>
</defs>"""


def when(time, start=0, parts=4, **more):
    """The length, head start and steps of a slow animation, rounded so that all of them change on the same ticks.

    Its keyframes divide it into this many equal parts (or a few of them together)."""
    steps = round(time / parts / TICK)
    return ('style="' + "".join(f"--{k}:{v};" for k, v in more.items())
            + f'--t:{num(steps * parts * TICK)}s;--s:-{num(round(start / TICK) * TICK)}s;--n:{steps}"')


def lake():
    """Light on the water: cool strokes anywhere on it, warm ones under each lamp."""
    rng, strokes = Random(1221), []
    for _ in range(44):
        y = rng.uniform(87, 118)
        x = rng.uniform(141 + 1.2 * (y - 86), 520 - 4 * (y - 86))  # between the two banks
        strokes.append((x, f'<path class="fx glint" {when(rng.uniform(3, 6), rng.uniform(0, 6))} stroke="#bdeee4" '
                           f'd="M{num(x)} {num(y)}h{num(rng.uniform(4, 11))}"/>'))
    for x in LAMPS:
        strokes.append((x, f'<path class="fx glint" {when(rng.uniform(2.2, 4), rng.uniform(0, 4))} stroke="#ffc766" '
                           f'd="M{num(x - 2.2)} 86h4.4M{num(x - 1.2)} 88.4h3.2M{num(x - 1.8)} 90.8h3"/>'))
    return strokes


def draw(mobile):
    file, left, width, corner = SIZES[mobile]
    seen = lambda items: "".join(text for x, text in items if x >= left)
    picture = b64encode((ASSETS / f"{file}.webp").read_bytes()).decode()
    curtains = "".join(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#soft)"/>' for x, y, rx, ry in LIGHTS)
    stars = seen((x, f'<g transform="translate({x} {y})scale({size})"><path class="fx star" {when(time, start)} d="{SPARK}"/></g>')
                 for x, y, size, time, start in STARS)
    flies = seen((x, f'<g transform="translate({x} {y})"><g class="fx fly" {when(time, start, x=f"{dx}px", y=f"{dy}px")}>'
                     '<circle r="5" fill="url(#fly)"/><circle r=".9" fill="#ffeab0"/></g></g>') for x, y, dx, dy, time, start in FLIES)
    embers = "".join(f'<circle class="fx ember" cx="{x}" cy="{y}" r="{r}" {when(time, start)}/>' for x, y, r, time, start in EMBERS)
    flames = "".join(f'<path class="lick" {when(time, start, 3)} fill="{color}" d="{d}"/>' for d, color, time, start in FLAMES)
    burst = "".join(f'<circle class="fx burst" r="{num(.7 + i % 3 * .25)}" style="--x:{x}px;--y:{y}px"/>' for i, (x, y) in enumerate(BURST))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="128" viewBox="0 0 {width} 128">
<title>{TITLE}</title>
<style>{STYLE}</style>
<image width="{width}" height="128" clip-path="url(#card)" xlink:href="data:image/webp;base64,{picture}"/>
{DEFS.format(width=width, corner=corner, curtains=curtains)}
<g clip-path="url(#card)"><g transform="translate({-left} 0)">
<g mask="url(#sky)">
<g class="fx lights" {when(7, 2, 1)}><rect class="rays" {when(44, 0, 1, x="173px")} x="-173" width="1033" height="60" fill="url(#near)"/></g>
<g class="fx lights" {when(9.5, 6, 1)}><rect class="rays" {when(71, 0, 1, x="-251px")} width="1111" height="60" fill="url(#far)"/></g>
</g>
<g fill="#f1fbf2">{stars}</g>
<g fill="none" stroke-width=".8" stroke-linecap="round">{seen(lake())}</g>
<circle class="flame" cx="624" cy="98" r="36" fill="url(#glow)"/>
<g class="fx blink"><circle cx="587.2" cy="85.7" r="1.7" fill="#d2742f"/><path d="M585.9 85.9Q587.2 86.8 588.5 85.8" fill="none" stroke="#3a1d12" stroke-width=".55" stroke-linecap="round"/></g>
<g transform="translate({FIRE[0]} {FIRE[1]})">
<circle class="fx flare" cy="-12" r="104" fill="url(#flash)" style="mix-blend-mode:screen"/>
<g fill="#ffe3a0" transform="translate(0 -18)">{burst}</g>
<g class="fx fire"><g class="leap">{flames}</g><path d="M-10 1.5L7.5-2.6M7.5 1.4L-7.5-2.8" stroke="#4e241c" stroke-width="3"/><path d="M-9-.2L7.6-3.9" stroke="#ffbd42" stroke-width=".87"/></g>
<g transform="translate(0 -14)"><g class="fx fall"><path d="M0 0L-46-36" stroke="url(#tail)" stroke-width="1.8" stroke-linecap="round"/><circle r="6" fill="url(#fly)"/><path d="{SPARK}" fill="#fffbe8"/></g></g>
</g>
<g fill="#ffd486">{embers}</g>
{flies}
</g></g>
</svg>
"""


if __name__ == "__main__":
    for mobile, (file, *_) in SIZES.items():
        (ASSETS / f"{file}.svg").write_text(draw(mobile), encoding="utf-8", newline="\n")
