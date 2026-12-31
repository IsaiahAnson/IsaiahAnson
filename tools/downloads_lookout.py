"""Static Thunderstore summary. Both sizes use the same validated daily counts."""
from collections import Counter
from html import escape
from random import Random

# In bar order. Each game keeps its colour; the three also stay apart for colour-blind readers.
GAMES = {"R.E.P.O.": "#edc58d", "Grain Rot": "#78b9bb", "Risk of Rain 2": "#9d8be8"}
INK, MUTED = "#f8f3e7", "#bed0d8"


def _in_text_zone(x, y, mobile):
    """Keep background stars clear of the numbers, the labels and the bar."""
    if mobile:
        return 10 <= x <= 350 and 6 <= y <= 119
    return 14 <= y <= 90 and (14 <= x <= 315 or 341 <= x <= 666)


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
    for _ in range(w // 5):
        cx, cy = rng.randrange(w), rng.randrange(h - 12)
        r = rng.uniform(.26, .85)
        op = rng.uniform(.12, .44)
        if _in_text_zone(cx, cy, mobile):
            continue
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" '
                     f'fill="#e2f5ed" opacity="{op:.2f}"/>')
    # Vary the ridges by hand to place the summits between the columns.
    if w > 400:
        behind = 'M0 88L42 106L110 96L195 108L277 94L331 106L407 94L434 100L447 88L480 99L529 91L611 106L680 89'
        near = 'M0 104L55 115L132 103L209 112L255 101L338 110L391 101L427 106L459 96L526 109L595 103L680 107'
    else:
        behind = 'M0 111L60 125L109 113L157 127L209 114L234 122L272 119L328 126L360 111'
        near = 'M0 124L50 130L108 120L148 124L185 119L253 128L304 130L360 122'
    parts.append(f'<path d="{behind}V{h}H0Z" fill="#1e404f"/>')
    for x, wide in ((.1, .17), (.47, .2), (.8, .16)):  # low cloud between the ridges
        parts.append(f'<ellipse cx="{w * x:.0f}" cy="{h - (9 if mobile else 18)}" rx="{w * wide:.0f}" ry="6" fill="url(#haze)"/>')
    parts.append(f'<path d="{near}V{h}H0Z" fill="#142e3c"/>')
    for x in range(0, w + 4, 4):
        height = rng.uniform(3, 9 if mobile else 12)
        if min(x, w - x) < 18 or abs(x - w * .64) < w * .07:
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
    w, h = (360, 136) if mobile else (680, 125)
    title = (f"Thunderstore downloads: {total:,} across {len(mods)} published plugins as of {as_of}. "
             + " ".join(f"{game}: {games[game]:,}." for game in GAMES))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'font-family="Segoe UI, Helvetica, Arial, sans-serif" fill="{INK}" role="img">',
           f'<title>{escape(title)}</title>',
           horizon(w, h)]

    def label(x, y, text, size=15, color=INK, anchor="start", style=""):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                   f'text-anchor="{anchor}" {style}>{escape(text)}</text>')

    # One bar shows each game's share, and the row under it names the games in the same order.
    pad = 16 if mobile else 20
    left, right = (pad if mobile else 349), w - pad
    y, column = (71, 106) if mobile else (30, 100)
    y_num = 34 if mobile else 55
    sz_num = 34 if mobile else 42
    if total < 1_000_000:
        out.append(
            f'<text x="{pad}" y="{y_num}" font-size="{sz_num}" fill="{INK}" '
            f'text-anchor="start" font-family="Georgia, serif">{escape(f"{total:,}")}'
            '<tspan dx="10" dy="-2" font-size="18" '
            'font-family="Segoe UI, Helvetica, Arial, sans-serif">downloads</tspan></text>'
        )
    else:
        # Leave room for the units even if the total grows to nine digits.
        number = f"{total:,}"
        label(pad, y_num, number, min(sz_num, 345 // len(number)), style='font-family="Georgia, serif"')
        label(right if mobile else 309, y_num - 2, "downloads", 16, INK, "end")
    label(pad, 56 if mobile else 83, f"Thunderstore · {len(mods)} plugins · {as_of}", 15 if mobile else 14, MUTED)
    if not mobile:
        out.append('<path d="M329 18V41M329 65V88" stroke="#52717b"/>'
                   '<path transform="translate(329 53)" d="M0-9Q1-1 7 0Q1 1 0 9Q-1 1-7 0Q-1-1 0-9" fill="#f4c47c"/>')
    bar = bar_parts(games, left, right - left)
    for x, length, color in bar or [(left, right - left, "#354957")]:
        out.append(f'<rect x="{x:.3f}" y="{y - 4}" width="{length:.3f}" height="8" clip-path="url(#bar)" fill="{color}"/>')
    out.append(f'<defs><clipPath id="bar"><rect x="{left}" y="{y - 4}" width="{right - left}" height="8" rx="2.5"/></clipPath></defs>')
    name_y, count_y = (94, 116) if mobile else (60, 85)
    for i, (game, color) in enumerate(GAMES.items()):
        x = left + column * i
        out.append(f'<path transform="translate({x + 4} {name_y - 5})" d="M0-6L4 0L0 6L-4 0Z" fill="{color}"/>')
        label(x + 14, name_y, game, 15, MUTED)
        count = f"{games[game]:,}"
        label(x + 14, count_y, count, min(19, 160 // len(count)), style='font-weight="600"')
    return "\n".join(out + ["</svg>\n"])
