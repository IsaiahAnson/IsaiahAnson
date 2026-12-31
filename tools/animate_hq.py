"""A brief glint travels from the Agentic HQ antenna to the control room.

Both crops have a baked-in mark and wordmark. Only the lights change.
Run with python tools/animate_hq.py after updating the two WebP stills.
"""
from base64 import b64encode

from section_art import ASSETS, CYCLE, SPARK, TICK, frames

TITLE = "Agentic HQ. A radio observatory above a mountain lake under the northern lights."


def draw(mobile=False):
    stem, top, height = ("agentic-hq-mobile", 0, 724) if mobile else ("agentic-hq", 122, 418)
    still = b64encode((ASSETS / (stem + ".webp")).read_bytes()).decode("ascii")
    # The lookout lamp peaks at 3.52 s. The telescope catches its light, then the pilot takes off.
    glow = frames("receive", ((0, 3.6), "opacity:0"), (4.3, "opacity:1"),
                  ((5.4, CYCLE), "opacity:0"), tick=TICK)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 width="2172" height="{height}" viewBox="0 {top} 2172 {height}" role="img">
<title>{TITLE}</title>
<defs><radialGradient id="warm">
  <stop stop-color="#fff4c0"/><stop offset=".28" stop-color="#ffba54" stop-opacity=".64"/>
  <stop offset="1" stop-color="#ff9639" stop-opacity="0"/>
</radialGradient></defs>
<style>
.lamp{{opacity:0}}
@media (prefers-reduced-motion:no-preference){{
  .lamp{{animation:receive {CYCLE}s infinite}}
  .window{{animation-delay:.6s}}
  {glow}
}}
</style>
<image y="{top}" width="2172" height="{height}" xlink:href="data:image/webp;base64,{still}"/>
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
