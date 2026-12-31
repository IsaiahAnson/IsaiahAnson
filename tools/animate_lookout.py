"""Add a warm lantern and four glints to the two Moonlit Lookout illustrations."""
from base64 import b64encode
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "lookout"

# One step per percentage point of the eight-second cycle (12.5 fps).
# Stagger the stars by whole steps so all five lights repaint together.
GLINTS = [(727, 18, -14), (662, 29, -8), (572, 14, -3), (542, 33, 3)]
EFFECTS = """  <radialGradient id="lit">
    <stop stop-color="#ffdd7e" stop-opacity=".88"/>
    <stop offset=".35" stop-color="#ffac42" stop-opacity=".4"/>
    <stop offset="1" stop-color="#ffac42" stop-opacity="0"/>
  </radialGradient>
</defs>
<style>
@media(prefers-reduced-motion:no-preference){
  .lamp{animation:warm 8s steps(44) infinite}
  .glint{animation:glow 8s steps(16) infinite}
  @keyframes warm{
    0%,100%{opacity:.19}
    44%{opacity:.84;animation-timing-function:steps(23)}
    67%{opacity:.36;animation-timing-function:steps(33)}
  }
  @keyframes glow{
    0%,55%,90%,100%{opacity:.12}
    71%{opacity:.88;animation-timing-function:steps(19)}
  }
}
</style>"""


def draw(mobile=False):
    stem, width, height, offset = ("lookout-mobile", 480, 184, 322) if mobile else ("lookout", 860, 178, 0)
    data = b64encode((ASSETS / f"{stem}.jpg").read_bytes()).decode("ascii")

    def position(x, y):
        # Match the bottom-aligned crop of the 860 x 172 scene in lookout.html.
        return f"translate({x - offset} {y + height - 172})"

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
        '<title>Isaiah Anson. A lit lookout tower above a moonlit forest.</title>',
        '<defs>',
        f'  <clipPath id="corners"><rect width="{width}" height="{height}" rx="9"/></clipPath>',
        EFFECTS,
        '<g clip-path="url(#corners)">',
        f'  <image width="{width}" height="{height}" xlink:href="data:image/jpeg;base64,{data}"/>',
        f'  <g transform="{position(707, 70)}">',
        '    <g class="lamp" opacity=".35">',
        '      <ellipse fill="url(#lit)" rx="47" ry="31"/>',
        '      <path fill="#ffe69d" d="M-7 -4h3v7h-3zM-2 -4h3v7h-3zM3 -4h3v7h-3z"/>',
        '    </g>',
        '  </g>',
    ]
    for x, y, delay in GLINTS:
        out.append(f'  <g transform="{position(x, y)}"><path class="glint" opacity=".22" '
                   f'style="animation-delay:{delay * 80}ms" fill="#ffe6ac" '
                   'd="M0-3.3Q.45-.3 2.6 0Q.3.45 0 3.3Q-.35.3-2.6 0Q-.35-.3 0-3.3"/></g>')
    return "\n".join(out + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    for mobile, file in [(False, "lookout.svg"), (True, "lookout-mobile.svg")]:
        (ASSETS / file).write_text(draw(mobile), encoding="utf-8", newline="\n")
