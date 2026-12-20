"""Compact Thunderstore summary. Both sizes use the same validated daily counts."""
from collections import Counter
from html import escape
from random import Random

GAMES = ("R.E.P.O.", "Grain Rot")
INK, MUTED, GOLD, SEA = "#f8f3e7", "#bed0d8", "#edc58d", "#78b9bb"


def _in_text_zone(x, y, mobile):
    """Keep background stars clear of numbers, labels, subtitle, and bar."""
    if mobile:
        return (
            (12 <= x <= 348 and 8 <= y <= 72)       # total + downloads + subtitle
            or (12 <= x <= 105 and 72 <= y <= 96)   # R.E.P.O. label
            or (255 <= x <= 348 and 72 <= y <= 96)  # Grain Rot label
            or (12 <= x <= 348 and 92 <= y <= 114)  # progress bar
            or ((x <= 105 or x >= 255) and 112 <= y <= 138)  # counts
        )
    return (
        (16 <= x <= 326 and 12 <= y <= 84)          # total + downloads + subtitle
        or (348 <= x <= 445 and 24 <= y <= 48)      # R.E.P.O. label
        or (735 <= x <= 842 and 24 <= y <= 48)      # Grain Rot label
        or (348 <= x <= 842 and 44 <= y <= 66)      # progress bar
        or ((348 <= x <= 450 or 730 <= x <= 842) and 64 <= y <= 90)  # counts
    )


def horizon(w, h):
    """Draw the treeline below the numbers. Keep the entire reading area clear."""
    rng = Random(728)
    mobile = w <= 400
    parts = [
        '<defs><linearGradient id="twilight" x2="0" y2="1">'
        '<stop stop-color="#0b1c2b"/><stop offset=".63" stop-color="#132e40"/>'
        '<stop offset="1" stop-color="#2c535c"/></linearGradient></defs>',
        f'<rect width="{w}" height="{h}" fill="url(#twilight)"/>',
    ]
    for _ in range(w // 6):
        cx, cy = rng.randrange(w), rng.randrange(h - 12)
        r = rng.uniform(.26, .85)
        op = rng.uniform(.12, .44)
        if _in_text_zone(cx, cy, mobile):
            continue
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" '
                     f'fill="#e2f5ed" opacity="{op:.2f}"/>')
    # Vary the ridges by hand to place the summits between the columns.
    if w > 400:
        behind = 'M0 70L42 99L130 89L211 100L322 83L407 101L499 86L530 92L580 68L619 83L666 78L735 98L860 75'
        near = 'M0 92L55 104L146 97L220 105L320 92L426 103L515 93L546 96L620 78L677 89L736 98L860 86'
    else:
        behind = 'M0 128L60 142L140 123L165 130L200 115L234 133L272 128L328 145L360 125'
        near = 'M0 144L50 149L108 137L148 140L185 129L253 145L304 149L360 140'
    for ridge, color in ((behind, "#1e404f"), (near, "#142e3c")):
        parts.append(f'<path d="{ridge}V{h}H0Z" fill="{color}"/>')
    for x in range(0,w + 4,4):
        height = rng.uniform(3,11)
        if min(x,w-x)<18 or abs(x-w*.64)<w*.07:
            height *= 1.8
        parts.append(f'<path transform="translate({x} {h}) scale({height/10:.2f})" '
                     'd="M-3 0L-1-4H-2L0-10L2-4H1L3 0Z" fill="#091d28"/>')
    return ''.join(parts)


def draw(mods, as_of, *, mobile=False):
    games = Counter()
    for name, game, count in mods:
        if game not in GAMES or count < 0:
            raise ValueError(f"Invalid metrics for {name}")
        games[game] += count
    if set(games) != set(GAMES):
        raise ValueError("Missing game metrics")
    total = sum(games.values())
    a, b = GAMES
    w, h = (360, 150) if mobile else (860, 104)
    title = (f"Thunderstore downloads: {total:,} across {len(mods)} published mods as of {as_of}. "
             f"{a} {games[a]:,}, {b} {games[b]:,}.")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'font-family="Segoe UI, Helvetica, Arial, sans-serif" fill="{INK}" role="img">',
           f'<title>{escape(title)}</title>',
           horizon(w, h)]

    def label(x, y, text, size=15, color=INK, anchor="start", style=""):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                   f'text-anchor="{anchor}" {style}>{escape(text)}</text>')

    # One continuous strip shows the proportion attributable to each game.
    pad = 20 if mobile else 30
    left, right = (pad if mobile else 359), w - pad
    y = 104 if mobile else 56
    width = right - left
    split = round(width * games[a] / total, 3) if total else 0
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
                   '<path d="M335 42Q336 50 342 51Q336 52 335 60Q334 52 328 51Q334 50 335 42" fill="#f4c47c"/>')
    label(left, y - 14, a, 15, GOLD)
    label(right, y - 14, b, 15, SEA, "end")
    out.append(f'<rect x="{left}" y="{y-4}" width="{width}" height="7" fill="#354957"/>')
    if total:
        for x, length, color in ((left, split, GOLD), (left + split, width - split, SEA)):
            out.append(f'<rect x="{x}" y="{y-4}" width="{length:g}" height="7" fill="{color}"/>')
        if 7 < split < width - 7:
            out.append(f'<path transform="translate({left + split} {y-.5})" d="M0-7L5 0L0 7L-5 0Z" '
                       'stroke="#102332" stroke-width="1.8" fill="#fff2ce"/>')
    label(left, y + 27, f"{games[a]:,}", 16)
    label(right, y + 27, f"{games[b]:,}", 16, INK, "end")
    return "\n".join(out + ["</svg>\n"])
