"""Wrap the two original lookout illustrations in self-contained, script-free SVGs."""
from base64 import b64encode
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "lookout"
# Coordinates are in the scene's 860 x 172 logical units (see lookout.html).
# The mobile camera starts 287 units farther into that same scene.
STARS = [
    (53, 34), (143, 18), (254, 36), (336, 13), (365, 36),
    (403, 20), (456, 40), (493, 14), (532, 30), (561, 10),
    (651, 25), (679, 10), (721, 27), (769, 12), (797, 33),
]
# Each mote follows an individual arc. Leave the lettering undisturbed.
FIREFLIES = [
    (366, 147), (438, 121), (464, 155), (502, 146), (520, 131),
    (565, 155), (583, 115), (613, 149), (632, 122), (651, 141),
    (674, 111), (683, 151), (715, 131), (738, 108), (761, 151),
    (776, 128), (793, 93), (819, 143), (845, 116),
]

EFFECTS = """<defs>
  <radialGradient id="amber">
    <stop stop-color="#fff6c3"/>
    <stop offset=".23" stop-color="#ffca65" stop-opacity=".68"/>
    <stop offset="1" stop-color="#ff992b" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="trail">
    <stop stop-color="#fbf8da"/>
    <stop offset="1" stop-color="#bceaf7" stop-opacity="0"/>
  </linearGradient>
  <g id="light">
    <circle r="6" fill="url(#amber)" opacity=".62"/>
    <circle r="1.12" fill="#ffedab"/>
  </g>
  <path id="spark" fill="#fff9e4" d="M0-3.7Q.35-.35 3 0Q.35.35 0 3.7Q-.35.35-3 0Q-.35-.35 0-3.7"/>
</defs>
<style>
  .night { opacity:0 }
  @media (prefers-reduced-motion:no-preference) {
    .night { opacity:1 }
    .window { animation:lamp 6.3s ease-in-out infinite }
    .star { animation:shine var(--time) ease-in-out var(--start) infinite }
    .fly { animation:wander var(--time) ease-in-out var(--start) infinite }
    .meteor { animation:cross 15s linear -1s infinite }
  }
  @keyframes lamp {
    0%,100% {opacity:.28} 16% {opacity:.8} 25% {opacity:.56}
    34% {opacity:.85} 59% {opacity:.38} 81% {opacity:.73}
  }
  @keyframes shine {
    0%,100%,48% {opacity:.07} 65% {opacity:.95} 82% {opacity:.2}
  }
  @keyframes wander {
    0%,100% {opacity:0;transform:translate(0,0)}
    21% {opacity:.88;transform:translate(var(--dx),-7px)}
    46% {opacity:.32;transform:translate(var(--bend),-15px)}
    66% {opacity:1;transform:translate(var(--end),-20px)}
    86% {opacity:0;transform:translate(var(--dx),-25px)}
  }
  @keyframes cross {
    0%,13% {opacity:0;transform:translate(0,0)}
    14.5% {opacity:.88}
    18.5%,100% {opacity:0;transform:translate(-157px,44px)}
  }
</style>
<g class="night" pointer-events="none">
  <g class="window">
    <ellipse cx="709" cy="70" rx="32" ry="24" fill="url(#amber)" opacity=".64"/>
    <path d="M700 66h3.5v7H700zM705 66h3v7h-3zM710 66h3v7h-3zM715 66h3v7h-3z" fill="#fff2ae" opacity=".74"/>
  </g>
  <g transform="translate(547 5)">
    <g class="meteor">
      <path d="M0 0L61-17" stroke="url(#trail)" stroke-width="1.25"/>
      <circle r="1.3" fill="#fffde8"/>
    </g>
  </g>"""


def draw(mobile=False):
    stem, x0, width = ("lookout-mobile", 287, 538) if mobile else ("lookout", 0, 860)
    data = b64encode((ASSETS / f"{stem}.jpg").read_bytes()).decode("ascii")
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="172" viewBox="{x0} 0 {width} 172" role="img">',
        '<title>Isaiah Anson · AI Engineer. A lit lookout tower above a moonlit forest.</title>',
        f'<image x="{x0}" width="{width}" height="172" xlink:href="data:image/jpeg;base64,{data}"/>',
        EFFECTS,
    ]
    for i, (x, y) in enumerate(STARS):
        if x < x0:
            continue
        out.append(f'  <g transform="translate({x} {y}) scale({.52+i%4*.13:.2f})"><use class="star" '
                   f'xlink:href="#spark" style="--time:{3.5+i%6*.66:.2f}s;--start:-{1.87*i:.2f}s"/></g>')
    for i, (x, y) in enumerate(FIREFLIES):
        if mobile and not 552 <= x < x0+width:
            continue
        dx = (4 + i % 6) * (-1 if i % 2 else 1)
        out.append(f'  <g transform="translate({x} {y})"><g class="fly" '
                   f'style="--dx:{dx}px;--bend:{dx//2}px;--end:{dx*2}px;'
                   f'--time:{4.9+i%7*.41:.2f}s;--start:-{i*2.49+.5:.2f}s">'
                   f'<use xlink:href="#light" transform="scale({.62+i%4*.16:.2f})"/></g></g>')
    return "\n".join(out + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    for mobile, file in [(False, "lookout.svg"), (True, "lookout-mobile.svg")]:
        (ASSETS / file).write_text(draw(mobile), encoding="utf-8", newline="\n")
