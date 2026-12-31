"""Northern lights, stars and a signal at the Agentic HQ observatory.

Both crops share the same coordinates. The still holds the entire scene and wordmark.
Run with python tools/animate_hq.py after updating the two WebP stills.
"""
from base64 import b64encode

from section_art import ASSETS, CYCLE, SPARK, TICK, frames, spark

TITLE = "Agentic HQ. A radio observatory above a mountain lake under the northern lights."


def sky(mobile):
    # x, y, half width, half height, sky angle, phase. Follow the folds in the two
    # painted bands, keeping the light above the ridge and clear of the lettering.
    folds = [(1090, 238, 86, 45, -31, 0), (1197, 211, 138, 57, -20, 1.2),
             (1336, 132, 140, 57, -36, 2.4), (1344, 300, 113, 46, -18, 3.8),
             (1462, 247, 109, 45, -32, 5), (1890, 228, 109, 38, -30, 6.2),
             (1993, 179, 133, 51, -28, 7.4)]
    stars = [(272, 188, 1.8, 1.4), (570, 230, 2.1, 6.1), (766, 216, 1.7, 11.4),
             (931, 173, 2.0, 3.7), (1357, 196, 1.6, 9.1), (1558, 151, 1.7, 13)]
    if mobile:
        folds.extend([(1453, 54, 127, 50, -34, 3.4), (2063, 46, 110, 40, -32, 8.4)])
        stars.extend([(356, 28, 2.5, 8.1), (797, 97, 2.1, 13.8), (1146, 110, 1.9, 4.7),
                      (1800, 20, 2.2, 11)])
    parts = [
        f'<g transform="translate({x} {y}) rotate({angle}) scale({w} {h})">'
        f'<use class="veil" xlink:href="#fold" style="animation-delay:-{phase}s"/></g>'
        for x, y, w, h, angle, phase in folds
    ]
    parts.extend(spark(x, y, size, "#fff7d5", "star", -phase) for x, y, size, phase in stars)
    return "\n".join(parts)


def lake():
    # Only the taller phone crop includes the lake. Reflections break up into thin strips.
    ripples = [(986, 614, 89), (971, 623, 60), (1129, 657, 96), (1165, 667, 67),
               (1583, 624, 47), (1606, 639, 56), (1592, 653, 35), (1570, 662, 40)]
    return "\n".join(
        f'<ellipse class="ripple" cx="{x}" cy="{y}" rx="{width}" ry="3" '
        f'fill="url(#{"warm" if x > 1500 else "green"})" style="animation-delay:-{i * 1.5}s"/>'
        for i, (x, y, width) in enumerate(ripples)
    )


def draw(mobile=False):
    stem, top, height = ("agentic-hq-mobile", 0, 724) if mobile else ("agentic-hq", 122, 418)
    still = b64encode((ASSETS / (stem + ".webp")).read_bytes()).decode("ascii")
    # The lookout lamp peaks at 3.52 s. The telescope catches its light, then the pilot takes off.
    glow = frames("receive", ((0, 3.6), "opacity:0"), (4.3, "opacity:1"),
                  ((5.4, CYCLE), "opacity:0"), tick=TICK)
    # Translation is in the local coordinates of a fold, before it is scaled.
    curtain = frames("curtain", (0, "opacity:.08;transform:translateX(-.08px)"),
                     (3.4, "opacity:.9;transform:translateX(.03px)"),
                     (7.8, "opacity:.15;transform:translateX(.09px)"),
                     (12.2, "opacity:.54;transform:translateX(-.03px)"),
                     (CYCLE, "opacity:.08;transform:translateX(-.08px)"), tick=TICK)
    twinkle = frames("twinkle", ((0, 1), "opacity:0"), (2, "opacity:.85"),
                     ((3.3, 8.8), "opacity:0"), (9.6, "opacity:.54"),
                     ((10.8, CYCLE), "opacity:0"), tick=TICK)
    meteor = frames("meteor", ((0, 1.1), "opacity:0;transform:translate(888px,151px)"),
                    (1.6, "opacity:.7;transform:translate(788px,181px)"),
                    (2.2, "opacity:.92;transform:translate(668px,217px)"),
                    ((3, CYCLE), "opacity:0;transform:translate(508px,265px)"))
    shimmer = frames("shimmer", (0, "opacity:.05;transform:translateX(-9px)"),
                     (2, "opacity:.76;transform:translateX(9px)"),
                     (4, "opacity:.05;transform:translateX(-9px)"), tick=TICK, cycle=4)
    water_css = f".ripple{{animation:shimmer 4s infinite}}\n  {shimmer}" if mobile else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 width="2172" height="{height}" viewBox="0 {top} 2172 {height}" role="img">
<title>{TITLE}</title>
<defs>
<radialGradient id="warm">
  <stop stop-color="#fff4c0"/><stop offset=".28" stop-color="#ffba54" stop-opacity=".64"/>
  <stop offset="1" stop-color="#ff9639" stop-opacity="0"/>
</radialGradient>
<radialGradient id="green">
  <stop stop-color="#7dffd6" stop-opacity=".6"/>
  <stop offset="1" stop-color="#3bffd2" stop-opacity="0"/>
</radialGradient>
<linearGradient id="trail">
  <stop stop-color="#ffecbc"/><stop offset="1" stop-color="#ffca74" stop-opacity="0"/>
</linearGradient>
<g id="fold" fill="url(#green)">
  <ellipse rx="1" ry="1" opacity=".56"/>
  <g transform="skewX(-32)" opacity=".44">
    <ellipse cx="-.28" cy="-.24" rx=".11" ry=".78"/>
    <ellipse cx="-.06" cy="-.29" rx=".17" ry=".94"/>
    <ellipse cx=".14" cy="-.2" rx=".065" ry=".69"/>
    <ellipse cx=".28" cy="-.23" rx=".085" ry=".75"/>
  </g>
</g>
</defs>
<style>
.lamp,.star,.veil,.ripple,.meteor{{opacity:0}}
@media (prefers-reduced-motion:no-preference){{
  .veil{{animation:curtain {CYCLE}s infinite}}
  .star{{animation:twinkle {CYCLE}s infinite}}
  .meteor{{animation:meteor {CYCLE}s linear infinite}}
  .lamp{{animation:receive {CYCLE}s infinite}}
  .window{{animation-delay:.6s}}
  {glow}
  {curtain}
  {twinkle}
  {meteor}
{water_css}
}}
</style>
<image y="{top}" width="2172" height="{height}" xlink:href="data:image/webp;base64,{still}"/>
{sky(mobile)}
<g class="meteor">
  <path d="M0 -2L142 -43L0 2Z" fill="url(#trail)"/>
  <circle r="14" fill="url(#warm)"/><circle r="3" fill="#fffbe1"/>
</g>
{lake() if mobile else ""}
<g class="lamp" transform="translate(1649 202)">
  <circle r="43" fill="url(#warm)"/>
  <path transform="scale(4)" fill="#fffbe1" d="{SPARK}"/>
</g>
<g class="lamp window"><ellipse cx="1645" cy="450" rx="128" ry="48" fill="url(#warm)" opacity=".48"/></g>
</svg>
"""


if __name__ == "__main__":
    for mobile in (False, True):
        name = "agentic-hq-mobile.svg" if mobile else "agentic-hq.svg"
        (ASSETS / name).write_text(draw(mobile), encoding="utf-8", newline="\n")
