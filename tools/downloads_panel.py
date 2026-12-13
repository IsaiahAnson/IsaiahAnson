"""Draws the README's Thunderstore downloads panel: a counter, a bar toward the next milestone and a tube per mod.

make_mods_downloads_card.py calls draw() once a day with the live counts, and build_cavern.py calls it for the
preview page, so both give the same picture. Standard library only: the letter shapes, the background and the title
plate were made on Windows by build_cavern.py and are read from downloads_panel_data.json.
"""
import base64
import html
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_FILE = os.path.join(ROOT, "tools", "downloads_panel_data.json")
W, H = 860, 640
CYAN, AMBER, MINT = "#22e0ff", "#ffb547", "#35ffc8"
INK, SOFT, MUTED = "#f2fbff", "#cfe3ea", "#9db8c4"
# game: tube colour, liquid gradient, glow, colour of the number above the tube, x of its legend dot
GAMES = {
    "R.E.P.O.": (AMBER, "liqA", "hA", "#fff3d6", W - 222),
    "Grain Rot": (MINT, "liqT", "hT", "#dcfff4", W - 122),
}
# the two lines under each tube; the icon is assets/proj-<name in lower case>.png
LABELS = {
    "REPOPerformanceKit": ("Performance", "Kit"), "REPOPathfinder": ("REPO", "Pathfinder"), "REPOBlacklist": ("REPO", "Blacklist"),
    "RotRadarMinimap": ("Rot Radar", "Minimap"), "CoinBeams": ("Coin", "Beams"), "RotVitals": ("Rot", "Vitals"),
    "RotDurability": ("Rot", "Durability"), "GripandFlip": ("Grip and", "Flip"), "RotScaling": ("Rot", "Scaling"),
}


def next_goal(total):
    """The next round number above the total: every 25K up to 100K, then every 50K, then every 250K."""
    step = 25_000 if total < 100_000 else 50_000 if total < 500_000 else 250_000
    return (total // step + 1) * step


def tick_step(scale):
    """The widest round step that still puts two marks on the tubes."""
    best = 1
    for power in range(10):
        for m in (1, 2, 5):
            if scale * .9 // (m * 10 ** power) >= 2:
                best = m * 10 ** power
    return best


def short(n):
    return f"{n / 1000:g}K" if n >= 1000 else str(n)


class Lettering:
    """Text as reused glyph outlines, the same way build_readme.T() draws it."""

    def __init__(self, faces):
        self.faces, self.used = faces, {}

    def width(self, s, size, w, ls=0.0):
        f = self.faces[str(w)]
        return sum(f["glyphs"][c][1] for c in s) * size / f["upm"] + ls * max(len(s) - 1, 0)

    def text(self, x, y, s, size, fill, w=600, anchor="start", ls=0.0):
        f = self.faces[str(w)]
        k, adv, uses = size / f["upm"], 0.0, []
        for c in s:
            d, aw = f["glyphs"][c]
            if d:
                gid = self.used.setdefault((w, c), (f"n{len(self.used)}", d))[0]
                uses.append(f'<use xlink:href="#{gid}" x="{round(adv)}"/>')
            adv += aw + ls / k
        x -= self.width(s, size, w, ls) * {"start": 0, "middle": .5, "end": 1}[anchor]
        return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} -{k:.5f})" fill="{fill}">{"".join(uses)}</g>'

    def digit(self, c, size, fill):
        """One counter digit as a single path, so the gradient runs over the whole digit. Returns (svg, width)."""
        f = self.faces["digit"]
        d, aw = f["glyphs"][c]
        k = size / f["upm"]
        return f'<path transform="scale({k:.5f} -{k:.5f})" d="{d}" fill="{fill}"/>', aw * k

    def defs(self):
        return "".join(f'<path id="{gid}" d="{d}"/>' for gid, d in self.used.values())


def counter(L, total):
    """Glass drums with a lit digit on each. Returns (svg, x where the drums end)."""
    digits = f"{total:,}"
    cw, dh, gap, x, y = 66, 96, 9, 40, 96
    wide = sum(cw if c.isdigit() else 22 for c in digits) + gap * (len(digits) - 1)
    b = [f'<rect x="{x - 12}" y="{y - 12}" width="{wide + 24}" height="{dh + 24}" rx="18" fill="#03090d" stroke="url(#goldh)" stroke-width="3" filter="url(#sh)"/>']
    for i, c in enumerate(digits):
        if not c.isdigit():
            b.append(f'<path d="M{x + 9} {y + dh - 20}h7l-5 15h-5z" fill="#8ff5ff" filter="url(#blur2)"/>')
            x += 22 + gap
            continue
        v = int(c)
        b.append(f'<clipPath id="o{i}"><rect x="{x}" y="{y}" width="{cw}" height="{dh}" rx="9"/></clipPath><g clip-path="url(#o{i})"><rect x="{x}" y="{y}" width="{cw}" height="{dh}" fill="url(#drum)"/>'
                 f'<ellipse cx="{x + cw / 2}" cy="{y + dh / 2}" rx="46" ry="42" fill="url(#hC)"/><g class="roll" style="--r:{v * dh}px;animation-duration:{1.6 + min(i, 6) * .28:.2f}s">')
        for k in range(-1, v + 1):  # the digits that roll past on the way up from 0
            p, pw = L.digit(str((v - k) % 10), 78, "url(#digit)")
            b.append(f'<g transform="translate({x + cw / 2 - pw / 2:.1f} {y + dh / 2 + 28 - k * dh})">{p}</g>')
        b.append(f'</g><rect x="{x}" y="{y}" width="{cw}" height="{dh}" fill="url(#drumshade)"/><path d="M{x} {y + dh / 2}H{x + cw}" stroke="#000" stroke-opacity=".28"/></g>'
                 f'<rect x="{x + .7}" y="{y + .7}" width="{cw - 1.4}" height="{dh - 1.4}" rx="8.4" fill="none" stroke="#7fdfee" stroke-opacity=".5" stroke-width="1.3"/>')
        x += cw + gap
    return "".join(b), x


def road(L, total, goal):
    """The bar toward the next milestone. The percentage rounds down, so it never says 100% early."""
    bx, by, bw = 40, 232, W - 80
    end = bx + 3 + (bw - 6) * total / goal
    return (f'<rect x="{bx}" y="{by}" width="{bw}" height="22" rx="11" fill="#03090d" stroke="#6fb3c2" stroke-opacity=".8" stroke-width="1.4"/>'
            f'<clipPath id="road"><rect x="{bx + 3}" y="{by + 3}" width="{bw - 6}" height="16" rx="8"/></clipPath><g clip-path="url(#road)"><rect class="fillx" x="{bx + 3}" y="{by + 3}" width="{end - bx - 3:.1f}" height="16" fill="url(#road_g)"/>'
            f'<path d="M{bx + 8} {by + 7}H{max(bx + 8, end - 3):.0f}" stroke="#fff" stroke-opacity=".5" stroke-width="2" stroke-linecap="round"/></g>'
            f'<g class="breathe"><circle cx="{end:.1f}" cy="{by + 11}" r="24" fill="url(#hF)"/></g><circle cx="{end:.1f}" cy="{by + 11}" r="6" fill="#fff4d2"/>'
            + L.text(bx + 2, by + 46, f"{total * 100 // goal}% of the way to the next milestone", 17, SOFT, 600)
            + L.text(bx + bw - 2, by + 46, f"{goal:,}", 18, AMBER, 700, "end"))


def rack(y):
    return (f'<rect x="26" y="{y}" width="{W - 52}" height="11" rx="5.5" fill="url(#gold)"/>'
            f'<path d="M32 {y + 2.5}H{W - 32}" stroke="#fff6d8" stroke-opacity=".7"/>')


def tubes(L, mods):
    """One tube per mod on a shared scale. The scale follows the top mod, so its tube is always nearly full."""
    top, full, vw = 340, 176, 50
    base, rail = top + full, top + 62
    pitch = (W - 64) / len(mods)
    scale = max(mods[0][2], 1) * 1.0123
    step = tick_step(scale)
    b = [f'<g opacity=".5">{rack(rail)}</g>']
    for v in range(step, int(scale * .9) + 1, step):
        y = base - full * v / scale
        b.append(f'<path d="M34 {y:.1f}H{W - 26}" stroke="#9fe9f5" stroke-opacity=".2" stroke-dasharray="3 6"/>')
        if rail - 4 < y - 6 and y - 18 < rail + 15:  # the number would land on the rail: give it a dark backing
            tw = L.width(short(v), 15, 600)
            b.append(f'<rect x="{W - 33 - tw:.1f}" y="{y - 21:.1f}" width="{tw + 10:.1f}" height="19" rx="5" fill="#0a222c"/>')
        b.append(L.text(W - 28, y - 6, short(v), 15, MUTED, 600, "end"))
    for i, (name, game, n) in enumerate(mods):
        acc, liquid, glow, ink, _ = GAMES[game]
        cx = 32 + pitch * (i + .5)
        x = cx - vw / 2
        tube = f"M{x:.1f} {top}V{base - 14}Q{x:.1f} {base} {x + 14:.1f} {base}H{x + vw - 14:.1f}Q{x + vw:.1f} {base} {x + vw:.1f} {base - 14}V{top}Z"
        lh = full * n / scale
        sy = base - lh
        b.append(f'<ellipse cx="{cx:.1f}" cy="{base - lh / 2:.1f}" rx="62" ry="{lh / 2 + 34:.1f}" fill="url(#{glow})" opacity=".85"/>'
                 f'<clipPath id="t{i}"><path d="{tube}"/></clipPath><path d="{tube}" fill="#04121a" fill-opacity=".72"/>'
                 f'<g clip-path="url(#t{i})"><g class="fill"><rect x="{x:.1f}" y="{sy:.1f}" width="{vw}" height="{lh:.1f}" fill="url(#{liquid})"/>'
                 f'<ellipse cx="{cx:.1f}" cy="{sy:.1f}" rx="{vw / 2}" ry="{min(5, lh / 2):.1f}" fill="#fffbe8" opacity=".75"/></g>')
        r = random.Random(i + 5)
        for _ in range(min(6, int(lh // 14))):
            bx, rr = r.uniform(x + 10, x + vw - 10), r.uniform(1.6, 3.6)
            by = r.uniform(sy + lh * .55, base - 8)
            b.append(f'<circle class="bub" style="--up:{sy - by + 6:.0f}px;animation-delay:-{r.uniform(0, 5):.1f}s;animation-duration:{r.uniform(3.6, 6):.1f}s" cx="{bx:.1f}" cy="{by:.1f}" r="{rr:.1f}" fill="#fff" fill-opacity=".8"/>')
            b.append(f'<circle cx="{r.uniform(x + 10, x + vw - 10):.1f}" cy="{r.uniform(sy + 8, base - 8):.1f}" r="{rr * .7:.1f}" fill="#fff" opacity=".35"/>')
        b.append(f'</g><path d="{tube}" fill="url(#tube)"/><path d="{tube}" fill="none" stroke="#c9f6ff" stroke-opacity=".75" stroke-width="1.6"/>'
                 f'<path d="M{x + 8:.1f} {top + 12}V{base - 22}" stroke="#fff" stroke-opacity=".5" stroke-width="3" stroke-linecap="round"/>'
                 f'<rect x="{x - 5:.1f}" y="{top - 8}" width="{vw + 10}" height="11" rx="5.5" fill="#12333f" stroke="#c9f6ff" stroke-opacity=".75" stroke-width="1.4"/>'
                 + L.text(cx, top - 18, f"{n:,}", 18.5, ink, 700, "middle") + icon(name, i, cx - 22, base + 22, acc)
                 + "".join(L.text(cx, base + 85 + k * 17, t, 15, SOFT, 600, "middle") for k, t in enumerate(LABELS[name])))
    return "".join(b) + rack(base + 4)


def icon(name, i, x, y, stroke):
    with open(os.path.join(ROOT, "assets", f"proj-{name.lower()}.png"), "rb") as f:
        uri = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    box = f'x="{x:.1f}" y="{y}" width="44" height="44"'
    return (f'<clipPath id="i{i}"><rect {box} rx="9"/></clipPath><image {box} clip-path="url(#i{i})" xlink:href="{uri}"/>'
            f'<rect {box} rx="9" fill="none" stroke="{stroke}" stroke-opacity=".9"/>')


def draw(mods, as_of):
    """The panel as SVG text. mods is a list of (name, game, downloads); as_of is the date as it should read."""
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)
    L = Lettering(data["faces"])
    mods = sorted(mods, key=lambda m: -m[2])
    total = sum(m[2] for m in mods)
    goal = next_goal(total)
    drums, x = counter(L, total)
    x += 26
    body = [drums,
            L.text(x, 130, "downloads", 30, INK, 700, ls=.3), L.text(x, 157, f"across {len(mods)} published mods", 18.5, SOFT, 500),
            L.text(x, 181, f"as of {as_of}, updated daily", 16.5, MUTED, 500),
            road(L, total, goal), tubes(L, mods)]
    for game, (acc, _, _, _, gx) in GAMES.items():
        body.append(f'<circle cx="{gx}" cy="47" r="7" fill="{acc}" filter="url(#blur2)"/>' + L.text(gx + 14, 53, game, 17, SOFT, 600))
    alt = (f"Thunderstore downloads: {total:,} across {len(mods)} published mods as of {as_of}, {total * 100 // goal}% of the way to {goal:,}. "
           + ", ".join(f"{name} {n:,}" for name, _, n in mods) + ".")
    svg = data["shell"]
    for mark, text in (("@@GLYPHS@@", L.defs()), ("@@BODY@@", "".join(body)), ("@@ALT@@", html.escape(alt))):
        if mark not in svg:
            raise ValueError(f"downloads_panel_data.json has no {mark}; run build_cavern.py again on Windows")
        svg = svg.replace(mark, text)
    return svg
