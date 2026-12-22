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
# Valley mist: x, y, half width, half height, drift, seconds. It never reaches the lettering.
MIST = [(486, 113, 104, 8, 38, 27), (610, 126, 120, 9, -44, 33), (720, 106, 96, 7, 34, 29), (600, 147, 150, 9, 40, 38)]
# The flock: place in the group, size, wing-beat offset.
BIRDS = [(0, 0, 1, 0), (-10, -5, .86, .7), (-11, 5, .8, 1.5), (-20, -8, .72, .35), (-23, 3, .64, 1.1)]

EFFECTS = """<defs>
  <clipPath id="card"><rect x="<!--x-->" width="<!--width-->" height="172" rx="<!--corner-->"/></clipPath>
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
  <radialGradient id="halo">
    <stop stop-color="#fffbe4" stop-opacity=".5"/>
    <stop offset=".24" stop-color="#f7f5da" stop-opacity=".46"/>
    <stop offset=".34" stop-color="#e2efd9" stop-opacity=".27"/>
    <stop offset=".6" stop-color="#c4dfd6" stop-opacity=".09"/>
    <stop offset="1" stop-color="#a9d0cf" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="mast">
    <stop stop-color="#ff8a5c" stop-opacity=".9"/>
    <stop offset=".3" stop-color="#ff6f45" stop-opacity=".4"/>
    <stop offset="1" stop-color="#ff6f45" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="mist">
    <stop stop-color="#b9d6d8" stop-opacity=".3"/>
    <stop offset=".5" stop-color="#a5c8ce" stop-opacity=".15"/>
    <stop offset="1" stop-color="#9fc3cb" stop-opacity="0"/>
  </radialGradient>
  <path id="bird" fill="none" stroke="#0f2430" stroke-width="1" stroke-linecap="round" d="M-4.3-1.5Q-1.9-2.5 0 .5Q1.9-2.5 4.3-1.5"/>
  <path id="spark" fill="#fff9e4" d="M0-3.7Q.35-.35 3 0Q.35.35 0 3.7Q-.35.35-3 0Q-.35-.35 0-3.7"/>
</defs>
<style>
  .night { opacity:0 }
  @media (prefers-reduced-motion:no-preference) {
    .night { opacity:1 }
    .meteor { animation:cross 16s linear -1.4s infinite }
    /* Any change redraws the whole picture, so slow motion changes ten times a second and the birds twenty, not sixty. */
    .window { animation:lamp 6.4s steps(8) infinite }
    .star { animation:shine var(--time) steps(var(--steps)) var(--start) infinite }
    .fly { animation:wander var(--time) steps(var(--steps)) var(--start) infinite }
    .halo { animation:breathe 9s steps(45) infinite }
    .mist { animation:roll var(--time) steps(var(--steps)) var(--start) infinite alternate }
    .flock { animation:pass 32s steps(48) -3s infinite }
    .wing { animation:beat 2.5s steps(4) var(--start) infinite }
    .mast { animation:blink 4s steps(2) infinite }
  }
  @keyframes lamp {
    0%,100% {opacity:.28} 12.5% {opacity:.8} 25% {opacity:.56}
    37.5% {opacity:.85} 62.5% {opacity:.38} 87.5% {opacity:.73}
  }
  @keyframes shine {
    0%,50%,100% {opacity:.07} 62.5% {opacity:.95} 75% {opacity:.2}
  }
  @keyframes wander {
    0%,100% {opacity:0;transform:translate(0,0)}
    20% {opacity:.88;transform:translate(var(--dx),-7px)}
    40% {opacity:.32;transform:translate(var(--bend),-14px)}
    60% {opacity:1;transform:translate(var(--end),-20px)}
    80% {opacity:0;transform:translate(var(--dx),-25px)}
  }
  @keyframes breathe { 0%,100% {opacity:.25} 50% {opacity:1} }
  @keyframes roll { from {transform:translateX(calc(var(--drift)*-1))} to {transform:translateX(var(--drift))} }
  @keyframes pass {
    0% {opacity:0;transform:translate(440px,52px)}
    7.5% {opacity:1;transform:translate(495px,50px)}
    15% {transform:translate(550px,47.6px)}
    22.5% {transform:translate(605px,44.2px)}
    30% {transform:translate(660px,38.6px)}
    37.5% {transform:translate(715px,31.4px)}
    45% {transform:translate(770px,22.8px)}
    52.5% {opacity:1;transform:translate(825px,13.6px)}
    60%,100% {opacity:0;transform:translate(880px,4px)}
  }
  @keyframes beat {
    0%,16%,32%,64%,100% {transform:scaleY(1)}
    8%,24%,40% {transform:scaleY(-.55)}
    48% {transform:scaleY(.3)}
  }
  @keyframes blink { 0%,10%,100% {opacity:0} 2.5%,7.5% {opacity:1} }
  @keyframes cross {
    0%,13% {opacity:0;transform:translate(0,0)}
    14.5% {opacity:.88}
    18.5%,100% {opacity:0;transform:translate(-157px,44px)}
  }
</style>
<g class="night" clip-path="url(#card)">
  <circle class="halo" cx="605" cy="54" r="76" fill="url(#halo)"/>
<!--sky-->
  <g class="mast" transform="translate(717 46)"><circle r="7" fill="url(#mast)"/><circle r="1.1" fill="#ffe3cf"/></g>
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


def mist(mobile):
    """Drifting banks between the ridges. A bank that could cross the lettering is left out."""
    text = 600 if mobile else 332
    return [f'  <ellipse class="mist" cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#mist)" '
            f'style="--drift:{drift}px;--time:{time}s;--steps:{time * 10};--start:-{time * .3:.1f}s"/>'
            for x, y, rx, ry, drift, time in MIST if x - rx - abs(drift) > text or y - ry > 126]


def flock():
    return ['  <g class="flock">'] + [
        f'    <g transform="translate({x} {y}) scale({size})"><use class="wing" xlink:href="#bird" style="--start:-{beat}s"/></g>'
        for x, y, size, beat in BIRDS] + ['  </g>']


def draw(mobile=False):
    stem, x0, width = ("lookout-mobile", 287, 538) if mobile else ("lookout", 0, 860)
    overlay = EFFECTS
    for slot, value in {"x": x0, "width": width, "corner": 10 if mobile else 8, "sky": "\n".join(mist(mobile) + flock())}.items():
        overlay = overlay.replace(f"<!--{slot}-->", str(value))
    data = b64encode((ASSETS / f"{stem}.jpg").read_bytes()).decode("ascii")
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="172" viewBox="{x0} 0 {width} 172" role="img">',
        '<title>Isaiah Anson · AI Engineer. A lit lookout tower above a moonlit forest.</title>',
        f'<image x="{x0}" width="{width}" height="172" clip-path="url(#card)" xlink:href="data:image/jpeg;base64,{data}"/>',
        overlay,
    ]
    for i, (x, y) in enumerate(STARS):
        if x < x0:
            continue
        out.append(f'  <g transform="translate({x} {y}) scale({.52+i%4*.13:.2f})"><use class="star" '
                   f'xlink:href="#spark" style="--time:{3.2+i%6*.8:.1f}s;--steps:{4+i%6};--start:-{1.9*i:.1f}s"/></g>')
    for i, (x, y) in enumerate(FIREFLIES):
        if mobile and not 552 <= x < x0+width:
            continue
        dx = (4 + i % 6) * (-1 if i % 2 else 1)
        out.append(f'  <g transform="translate({x} {y})"><g class="fly" '
                   f'style="--dx:{dx}px;--bend:{dx//2}px;--end:{dx*2}px;'
                   f'--time:{5+i%7*.5:.1f}s;--steps:{10+i%7};--start:-{i*2.5+.5:.1f}s">'
                   f'<use xlink:href="#light" transform="scale({.62+i%4*.16:.2f})"/></g></g>')
    return "\n".join(out + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    for mobile, file in [(False, "lookout.svg"), (True, "lookout-mobile.svg")]:
        (ASSETS / file).write_text(draw(mobile), encoding="utf-8", newline="\n")
