"""Compact Thunderstore summary. Both sizes use the same validated daily counts."""
from collections import Counter
from html import escape
from random import Random

# In bar order. Each game keeps its colour; the three also stay apart for colour-blind readers.
GAMES = {"R.E.P.O.": "#edc58d", "Grain Rot": "#78b9bb", "Risk of Rain 2": "#9d8be8"}
INK, MUTED = "#f8f3e7", "#bed0d8"
SHINE = 90  # width of the light that crosses the bar

# The numbers never move. Once every 16 seconds a light crosses the bar, and each game's mark answers when it is reached.
# Any change makes the browser redraw the whole panel, so the stars, haze and spark change five times a second, together.
STYLE = """<style>
.shine{opacity:0}
@media (prefers-reduced-motion:no-preference){
.star{animation:star 4.8s steps(12) infinite}
.haze{animation:haze 23s steps(115) infinite alternate}
.spark{animation:spark 4s steps(10) infinite}
.shine{animation:shine 16s linear infinite}
.mark{animation:mark 16s ease-out infinite}
}
@keyframes star{50%{opacity:.95}}
@keyframes haze{to{transform:translateX(46px)}}
@keyframes spark{50%{transform:scale(.62);opacity:.7}}
@keyframes shine{0%,78%{opacity:0;transform:none}79.5%,85.5%{opacity:1}87%,100%{opacity:0;transform:translateX(var(--x))}}
@keyframes mark{1.5%{transform:scale(1.75)}7%{transform:none}}
</style>"""


def _in_text_zone(x, y, mobile):
    """Keep background stars clear of the numbers, the labels and the bar."""
    if mobile:
        return 12 <= x <= 348 and 8 <= y <= 134
    return 12 <= y <= 88 and (16 <= x <= 326 or 348 <= x <= 842)  # total on the left, games on the right


def horizon(w, h):
    """Draw the treeline below the numbers. Keep the entire reading area clear."""
    rng = Random(728)
    mobile = w <= 400
    parts = [
        '<defs><linearGradient id="twilight" x2="0" y2="1">'
        '<stop stop-color="#0b1c2b"/><stop offset=".63" stop-color="#132e40"/>'
        '<stop offset="1" stop-color="#2c535c"/></linearGradient>'
        '<radialGradient id="haze"><stop stop-color="#b9dedb" stop-opacity=".3"/><stop offset="1" stop-color="#b9dedb" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="card"><rect width="{w}" height="{h}" rx="{7 if mobile else 8}"/></clipPath></defs>',
        f'<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="url(#twilight)"/>',
    ]
    for i in range(w // 6):
        cx, cy = rng.randrange(w), rng.randrange(h - 12)
        r = rng.uniform(.26, .85)
        op = rng.uniform(.12, .44)
        if _in_text_zone(cx, cy, mobile):
            continue
        twinkle = f'class="star" style="animation-delay:-{i % 7 * .8:.1f}s" ' if i % 3 == 0 else ""
        parts.append(f'<circle {twinkle}cx="{cx}" cy="{cy}" r="{r:.1f}" '
                     f'fill="#e2f5ed" opacity="{op:.2f}"/>')
    # Vary the ridges by hand to place the summits between the columns.
    if w > 400:
        behind = 'M0 70L42 99L130 89L211 100L322 83L407 101L499 86L530 92L580 68L619 83L666 78L735 98L860 75'
        near = 'M0 92L55 104L146 97L220 105L320 92L426 103L515 93L546 96L620 78L677 89L736 98L860 86'
    else:
        behind = 'M0 128L60 142L140 123L165 130L200 115L234 133L272 128L328 145L360 125'
        near = 'M0 144L50 149L108 137L148 140L185 129L253 145L304 149L360 140'
    parts.append(f'<path d="{behind}V{h}H0Z" fill="#1e404f"/>')
    for x, wide in ((.1, .17), (.47, .2), (.8, .16)):  # low cloud between the ridges
        parts.append(f'<ellipse class="haze" cx="{w * x:.0f}" cy="{h - 9}" rx="{w * wide:.0f}" ry="6" fill="url(#haze)"/>')
    parts.append(f'<path d="{near}V{h}H0Z" fill="#142e3c"/>')
    for x in range(0,w + 4,4):
        height = rng.uniform(3,11)
        if min(x,w-x)<18 or abs(x-w*.64)<w*.07:
            height *= 1.8
        parts.append(f'<path transform="translate({x} {h}) scale({height/10:.2f})" '
                     'd="M-3 0L-1-4H-2L0-10L2-4H1L3 0Z" fill="#091d28"/>')
    return ''.join(parts) + '</g>'


def bar_parts(games, left, width, gap=2, least=4):
    """(x, width, colour) for each game with downloads. A tiny share still gets a few pixels, so it can be seen."""
    shown = [game for game in GAMES if games[game]]
    total = sum(games.values())
    room = width - gap * (len(shown) - 1)
    tiny = [game for game in shown if room * games[game] / total < least]
    rest = total - sum(games[game] for game in tiny)
    parts, x = [], left
    for game in shown:
        length = least if game in tiny else (room - least * len(tiny)) * games[game] / rest
        parts.append((x, length, GAMES[game]))
        x += length + gap
    return parts


def draw(mods, as_of, *, mobile=False):
    games = Counter()
    for name, game, count in mods:
        if game not in GAMES or count < 0:
            raise ValueError(f"Invalid metrics for {name}")
        games[game] += count
    if set(games) != set(GAMES):
        raise ValueError("Missing game metrics")
    total = sum(games.values())
    w, h = (360, 150) if mobile else (860, 104)
    title = (f"Thunderstore downloads: {total:,} across {len(mods)} published mods as of {as_of}. "
             + " ".join(f"{game}: {games[game]:,}." for game in GAMES))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'font-family="Segoe UI, Helvetica, Arial, sans-serif" fill="{INK}" role="img">',
           f'<title>{escape(title)}</title>',
           STYLE,
           horizon(w, h)]

    def label(x, y, text, size=15, color=INK, anchor="start", style=""):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                   f'text-anchor="{anchor}" {style}>{escape(text)}</text>')

    # One bar shows each game's share, and the row under it names the games in the same order.
    pad = 20 if mobile else 30
    left, right = (pad if mobile else 359), w - pad
    y, column = (80, 105) if mobile else (33, 176)
    y_num = 39 if mobile else 47
    sz_num = 32 if mobile else 36
    if total < 1_000_000:
        out.append(
            f'<text x="{pad}" y="{y_num}" font-size="{sz_num}" fill="{INK}" '
            f'text-anchor="start" font-family="Georgia, serif">{escape(f"{total:,}")}'
            '<tspan dx="10" dy="-2" font-size="17" '
            'font-family="Segoe UI, Helvetica, Arial, sans-serif">downloads</tspan></text>'
        )
    else:
        label(pad, y_num, f"{total:,}", sz_num, style='font-family="Georgia, serif"')
        label(right if mobile else 315, y_num - 2, "downloads", 15, INK, "end")
    label(pad, 63 if mobile else 74, f"Thunderstore  ·  {len(mods)} mods  ·  {as_of}", 13 if mobile else 14, MUTED)
    if not mobile:
        out.append('<path d="M335 14V40M335 62V86" stroke="#52717b"/>'
                   '<g transform="translate(335 51)"><path class="spark" d="M0-9Q1-1 7 0Q1 1 0 9Q-1 1-7 0Q-1-1 0-9" fill="#f4c47c"/></g>')
    bar = bar_parts(games, left, right - left)
    for x, length, color in bar or [(left, right - left, "#354957")]:
        out.append(f'<rect x="{x:.3f}" y="{y - 4}" width="{length:.3f}" height="7" clip-path="url(#bar)" fill="{color}"/>')
    out.append(f'<defs><clipPath id="bar"><rect x="{left}" y="{y - 4}" width="{right - left}" height="7" rx="2.5"/></clipPath>'
               '<linearGradient id="shine"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".7" stop-color="#fff" stop-opacity=".7"/>'
               '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
               f'<g clip-path="url(#bar)"><rect class="shine" style="--x:{right - left + SHINE}px" x="{left - SHINE}" y="{y - 4}" '
               f'width="{SHINE}" height="7" fill="url(#shine)"/></g>')
    reached = {color: 12.6 + 1.3 * (x - left) / (right - left) for x, _, color in bar}  # seconds into the cycle
    for i, (game, color) in enumerate(GAMES.items()):
        x = left + column * i
        wait = f' class="mark" style="animation-delay:-{16 - reached[color]:.2f}s"' if color in reached else ""
        out.append(f'<g transform="translate({x + 4} {y + 23})"><path{wait} d="M0-6L4 0L0 6L-4 0Z" fill="{color}"/></g>')
        label(x + 15, y + 28, game, 14 if mobile else 15, MUTED)
        label(x + 15, y + 49, f"{games[game]:,}", 16)
    return "\n".join(out + ["</svg>\n"])
