"""Draws the profile README's hero and Most downloaded chart, dark and light, from the live Thunderstore counts.

make_mods_downloads_card.py calls draw() with the counts it fetched and writes the four images next to its own:
hero-dark.svg, hero-light.svg, mods-dark.svg, mods-light.svg. The README loads them from the stats branch.

Standard library only. The job runs on Linux without Segoe UI or Pillow, so the hero's text widths and the mod icons
were measured and encoded on Windows ahead of time (from HERO below) and are read from profile_cards_data.json.
Each image is a finished still by default. When the reader allows motion, the hero plays its entrance once and then
keeps a few slow loops going: glowing dots along the lines, a sheen across the title, the game name cycling, the
background glows drifting. The chart's bars grow in and a soft shine passes along them now and then.
"""
import json
import os
import re
from html import escape
from types import SimpleNamespace as NS

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile_cards_data.json")

# (game in MODS, name in the hero legend, colour)
GAMES = [("R.E.P.O.", "R.E.P.O.", "blue"), ("Grain Rot", "Grain Rot", "teal"), ("Risk of Rain 2", "RoR2", "violet")]
SUB = {"R.E.P.O.": "R.E.P.O. · BepInEx / C#", "Grain Rot": "Grain Rot · UE4SS / Lua",
       "Risk of Rain 2": "Risk of Rain 2 · BepInEx / C#"}
SUB_BY_PACKAGE = {"REPOPathfinder": "R.E.P.O. · with Pez"}
MOD_ICONS = ["repoperformancekit", "rotradarminimap", "compatshield"]  # one per game in the hero pill

# Every fixed string in the hero. The data file holds their measured widths, so after changing one, rerun the
# Windows measuring script; draw() refuses to run on widths measured for other text.
# No big title: the left column is a short block centred on the tiles, and the gradient line carries the wipe and sheen.
HERO = {
    "eyebrow": [["GAME MODS", "orange"], ["AI TOOLS", "violet"], ["IT APPS", "teal"]],
    "line": "What I build and ship, with live stats.",
    "lead": "Mods for",
    "pill": "Game mods on Thunderstore",
}
EYEBROW_Y = 100
LINE = dict(x=40, y=140, size=22, weight=700)
LEAD = dict(y=178, size=16)
PILL = dict(y=212, h=38, isz=28, istep=20, ix0=48, size=13.5)  # icon size, overlap step, first icon x

SANS = '-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif'
MONO = 'ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace'
OUT = "cubic-bezier(.2,.8,.2,1)"
INOUT = "cubic-bezier(.65,0,.35,1)"
IN = "cubic-bezier(.55,0,.9,.5)"
SPRING_FB = "cubic-bezier(.34,1.45,.64,1)"
SPRING = ("linear(0,.009,.035 2.1%,.141 4.4%,.723 12.9%,.938 16.7%,1.017 19.4%,1.067,1.099 24.3%,"
          "1.103 25.6%,1.088 28.1%,1.017 33.9%,.993 36.6%,.975 40.1%,.973 42.9%,1.002 54.6%,1.006 59.5%,1)")

BASE_CSS = f'''
text{{font-family:{SANS}}}
.m{{font-family:{MONO}}}
.n{{font-variant-numeric:tabular-nums}}
.fb{{transform-box:fill-box;transform-origin:50% 50%}}
.fl{{transform-box:fill-box;transform-origin:0 50%}}
.fbot{{transform-box:fill-box;transform-origin:50% 100%}}
'''

COMMON_MOTION = f'''
@keyframes up{{from{{opacity:0;transform:translateY(8px)}}}}
@keyframes fade{{from{{opacity:0}}}}
@keyframes growx{{from{{transform:scaleX(0)}}}}
@keyframes roll{{from{{transform:translateY(var(--d))}}}}
@keyframes pop{{0%{{opacity:0;transform:scale(.35,.55)}}45%{{opacity:1;transform:scale(1.2,.84)}}70%{{transform:scale(.93,1.07)}}86%{{transform:scale(1.03,.98)}}100%{{transform:scale(1)}}}}
.up{{animation:up 280ms {OUT} both}}
.fade{{animation:fade 260ms {OUT} both}}
.grow{{animation:growx 520ms {INOUT} both}}
.roll{{animation:roll 900ms cubic-bezier(.12,.75,.2,1) both}}
.pop{{animation:pop 380ms cubic-bezier(.3,.7,.4,1) both}}
'''

# One palette for every image on the page (final.py's cards use it too). Accents are bright enough to read as
# colour on a dark page and dark enough on white: each passes 4.5:1 as text on its own surfaces and chips.
DARK = NS(key="dark", bg="#0d1117", card="#141a24", edge="#2a3344", line="#212938",
          ink="#f5f8ff", soft="#cfd8e6", muted="#97a3b6", dim="#7f8b9d",
          blue="#4fb3ff", teal="#2dd4bf", violet="#a98bff", pink="#ff6ac1", orange="#ff9b45", orange_fg="#ffad66",
          chip="#1a2130", icon_bg="#1c2333", hi_op=.08, ring="#ffffff", ring_op=.10,
          hero=("#161b38", "#0b0e19"), tile=("#1c2240", "#141a2f"), tile_edge="#2f3858",
          glow=(.34, .26, .20), card_glow=.20, sh=("#000000", .45, .35),
          tint=.14, tint_edge=.45, pill=.16, flow="#5a5f9a", flow_op=.55, hot="#ffffff", hot_mix=.45, sheen=.55,
          bar_hi=.30, bar_glow=.45)
LIGHT = NS(key="light", bg="#ffffff", card="#ffffff", edge="#d3dae5", line="#e8ecf2",
           ink="#1a1f2b", soft="#2f3746", muted="#556072", dim="#687384",
           blue="#0a66d6", teal="#0b7a6e", violet="#7340e8", pink="#cc2277", orange="#c2410c", orange_fg="#a63a0b",
           chip="#f6f8fa", icon_bg="#f4f5fa", hi_op=0, ring="#1a1f2b", ring_op=.10,
           hero=("#ffffff", "#f2efff"), tile=("#ffffff", "#f8f7ff"), tile_edge="#dcd8f0",
           glow=(.16, .13, .10), card_glow=.09, sh=("#1f2328", .07, .09),
           tint=.08, tint_edge=.38, pill=.10, flow="#b9b3e6", flow_op=.9, hot="#ffffff", hot_mix=0, sheen=.6,
           bar_hi=.22, bar_glow=0)
THEMES = (DARK, LIGHT)


def x(s):
    return escape(s, quote=True)


def mix(hex_a, hex_b, t):
    a = [int(hex_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(a[i] + (b[i] - a[i]) * t):02x}" for i in range(3))


def svg(w, h, title, defs, body, motion, still=""):
    """still: CSS outside the motion query, for parts that must stay hidden when nothing moves."""
    css = BASE_CSS + still + "@media (prefers-reduced-motion:no-preference){" + COMMON_MOTION + motion + "}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-labelledby="t"><title id="t">{x(title)}</title><style>{css}</style><defs>{defs}</defs>{body}</svg>\n')


def dl(ms):
    return f'style="animation-delay:{ms}ms"'


def T(xx, y, s, size, fill, weight=400, mono=False, anchor=None, ls=None, cls=None, extra=""):
    a = f' text-anchor="{anchor}"' if anchor else ""
    l = f' letter-spacing="{ls}"' if ls else ""
    c = ' class="' + " ".join(filter(None, ["m" if mono else None, cls])) + '"' if (mono or cls) else ""
    wt = f' font-weight="{weight}"' if weight != 400 else ""
    return f'<text x="{xx:g}" y="{y:g}" font-size="{size:g}" fill="{fill}"{wt}{a}{l}{c}{extra}>{x(s)}</text>'


def odometer(digits_text, x0, base, size, weight, fill, pitch, comma_pitch, clip_id, delay0, step_ms=45, line=None):
    """Each digit is a vertical strip that rolls up to its final value; lower places roll further."""
    H = line or round(size * 1.2)
    out, cx = [], x0
    n_digits = sum(ch.isdigit() for ch in digits_text)
    di = 0
    for ch in digits_text:
        if not ch.isdigit():
            out.append(T(cx + comma_pitch / 2, base, ch, size, fill, weight, anchor="middle", cls="n"))
            cx += comma_pitch
            continue
        d = int(ch)
        place = n_digits - 1 - di
        steps = d + (20 if place == 0 else 10 if place == 1 else 4)
        seq = [(d - steps + k) % 10 for k in range(steps + 1)]
        cxm = cx + pitch / 2
        items = "".join(T(cxm, base - (steps - k) * H, str(v), size, fill, weight, anchor="middle", cls="n")
                        for k, v in enumerate(seq))
        out.append(f'<g clip-path="url(#{clip_id})"><g class="roll" style="--d:{steps * H}px;animation-delay:{delay0 + di * step_ms}ms">{items}</g></g>')
        cx += pitch
        di += 1
    return "".join(out), cx


def lift(t):
    c, a, b = t.sh
    return (f'<filter id="lift" x="-10%" y="-10%" width="120%" height="135%">'
            f'<feDropShadow dx="0" dy="1" stdDeviation="1" flood-color="{c}" flood-opacity="{a}"/>'
            f'<feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="{c}" flood-opacity="{b}"/></filter>')


def legend_w(data, s):
    """Width of an 11 px legend label, as Pillow measured Segoe UI (+7% slack for wider fonts)."""
    adv, kern = data["legend_adv"], data["legend_kern"]
    units = sum(adv[c] for c in s) + sum(kern.get(s[i:i + 2], 0) for i in range(len(s) - 1))
    return units / 64 * 1.07


def project_count(readme_path):
    """Count distinct project repositories linked from the profile, as Markdown links or as href attributes."""
    with open(readme_path, encoding="utf-8") as f:
        text = f.read()
    projects = {
        name.lower()
        for name in re.findall(
            r"(?:\]\(|\bhref=\")https://github\.com/IsaiahAnson/([a-z0-9_.-]+)(?:/[^)\"]*)?[)\"]",
            text,
            flags=re.IGNORECASE,
        )
    }
    if not projects:
        raise ValueError("README has no project repository links")
    return len(projects)


def cycle_keyframes(name, n):
    """One of n words shows at a time: in over the first 4% of the loop, out over the last 3% of its own share."""
    share = 100 / n
    return (f'@keyframes {name}{{0%{{opacity:0;transform:translateY(7px)}}4%{{opacity:1;transform:none}}'
            f'{share - 3:.2f}%{{opacity:1;transform:none}}{share:.2f}%,100%{{opacity:0;transform:translateY(-7px)}}}}')


def hero(t, st, data):
    S = data["static"]
    W, H = 840, 344
    lw, lx, pw = S["line_w"], S["lead_x"], S["pill_w"]
    acc = {k: getattr(t, k) for k in ("blue", "teal", "violet", "pink", "orange")}
    g1, g2, g3 = t.glow
    py, ph, isz, istep, ix0 = PILL["y"], PILL["h"], PILL["isz"], PILL["istep"], PILL["ix0"]
    cy = py + ph / 2
    sx = 40 + pw + 12          # where the lines leave the pill
    LX, LY, LS = LINE["x"], LINE["y"], LINE["size"]
    line_attrs = f'x="{LX}" y="{LY}" font-size="{LS}" font-weight="{LINE["weight"]}"'

    defs = [f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t.hero[0]}"/>'
            f'<stop offset="1" stop-color="{t.hero[1]}"/></linearGradient>']
    # Three soft colour fields, centred off the text so every label keeps its contrast; they drift when motion is on.
    for gid, gx, gy, r, col, op in (("ga", 330, -140, 400, t.violet, g1), ("gb", 800, 380, 400, t.blue, g2),
                                    ("gc", 640, -70, 300, t.pink, g3)):
        defs.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{gx}" cy="{gy}" r="{r}">'
                    f'<stop offset="0" stop-color="{col}" stop-opacity="{op}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
    defs += [f'<clipPath id="cc"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18"/></clipPath>',
             f'<linearGradient id="tile" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t.tile[0]}"/>'
             f'<stop offset="1" stop-color="{t.tile[1]}"/></linearGradient>', lift(t),
             '<filter id="cglow" x="-20%" y="-80%" width="140%" height="260%"><feGaussianBlur stdDeviation="9"/></filter>',
             f'<filter id="dg" filterUnits="userSpaceOnUse" x="{sx - 14:.0f}" y="84" width="{502 - (sx - 14):.0f}" '
             f'height="{cy + 16 - 84:.0f}"><feGaussianBlur stdDeviation="3.2"/></filter>',
             f'<linearGradient id="tg" gradientUnits="userSpaceOnUse" x1="{LX}" y1="0" x2="{LX + lw:.0f}" y2="0">'
             f'<stop offset="0" stop-color="{t.blue}"/><stop offset=".5" stop-color="{t.violet}"/><stop offset="1" stop-color="{t.pink}"/></linearGradient>',
             f'<linearGradient id="sg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
             f'<stop offset=".5" stop-color="#fff" stop-opacity="{t.sheen}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
             f'<clipPath id="tc"><text {line_attrs}>{x(HERO["line"])}</text></clipPath>']
    big = f'x="-60" y="-60" width="{W + 120}" height="{H + 120}"'
    b = [f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="url(#bg)"/>',
         f'<g clip-path="url(#cc)">'
         f'<rect class="au" style="--dx:-50px;--dy:34px" {big} fill="url(#ga)"/>'
         f'<rect class="au" style="--dx:-56px;--dy:-26px;animation-delay:-6s" {big} fill="url(#gb)"/>'
         f'<rect class="au" style="--dx:44px;--dy:30px;animation-delay:-11s" {big} fill="url(#gc)"/></g>',
         f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="{t.edge}"/>']

    # Eyebrow: the three kinds of project, each in its section's colour.
    spans = f'<tspan fill="{t.muted}"> · </tspan>'.join(f'<tspan fill="{acc[c]}">{x(w)}</tspan>' for w, c in HERO["eyebrow"])
    b.append(f'<g class="up" {dl(60)}><text x="40" y="{EYEBROW_Y}" font-size="11.5" font-weight="600" letter-spacing="2" class="m">{spans}</text></g>')

    # The line, in the gradient: a gradient block wipes across and pulls away, then a sheen crosses the letters every
    # few seconds. The sheen starts left of the text after the skew and ends right of it.
    d0 = 140
    top, hgt = LY - round(LS * .86), round(LS * 1.18)      # ascenders to descenders
    b.append(f'<g class="hide" style="animation-duration:{d0 + 260}ms"><text {line_attrs} fill="url(#tg)">{x(HERO["line"])}</text></g>')
    b.append(f'<rect class="wipe fl" style="--w:{lw:.0f}px;animation-delay:{d0}ms" x="{LX - 3}" y="{top}" '
             f'width="{lw:.0f}" height="{hgt}" rx="3" fill="url(#tg)"/>')
    b.append(f'<g clip-path="url(#tc)"><g transform="skewX(-18)"><rect class="sheen" style="--sx:{lw + 140:.0f}px" '
             f'x="{LX - 60}" y="{top - 6}" width="44" height="{hgt + 12}" fill="url(#sg)"/></g></g>')

    # "Mods for <game>": the game name keeps cycling, each in its own colour.
    ly = LEAD["y"]
    b.append(f'<g class="up" {dl(520)}>' + T(40, ly, HERO["lead"], LEAD["size"], t.muted) + '</g>')
    slot, t0 = 2600, 700
    for i, (full, _, col) in enumerate(GAMES):
        cls = "gw" if i == 0 else "gw gs"
        b.append(f'<g class="{cls}" style="animation-delay:{t0 + i * slot}ms">'
                 + T(lx, ly, full, LEAD["size"], getattr(t, col), 700) + '</g>')

    # The mods pill, one mod icon per game.
    tx0 = ix0 + istep * (len(MOD_ICONS) - 1) + isz + 12
    cfill = mix(t.hero[1], t.orange, t.pill)
    icons = []
    for k, slug in enumerate(MOD_ICONS):
        ix, iy = ix0 + k * istep, cy - isz / 2
        defs.append(f'<clipPath id="mi{k}"><rect x="{ix}" y="{iy}" width="{isz}" height="{isz}" rx="7"/></clipPath>')
        icons.append(f'<g class="pop fb" {dl(980 + k * 70)}><rect x="{ix - 2.5}" y="{iy - 2.5}" width="{isz + 5}" height="{isz + 5}" rx="9" fill="{cfill}"/>'
                     f'<image href="{data["hero_icons"][slug]}" x="{ix}" y="{iy}" width="{isz}" height="{isz}" clip-path="url(#mi{k})"/>'
                     f'<rect x="{ix + .5}" y="{iy + .5}" width="{isz - 1}" height="{isz - 1}" rx="6.5" fill="none" '
                     f'stroke="{t.ring}" stroke-opacity="{t.ring_op}"/></g>')
    b.append(f'<g class="ctaglow" opacity=".14"><rect x="40" y="{py}" width="{pw:.0f}" height="{ph}" rx="{ph / 2}" fill="{t.orange}" filter="url(#cglow)"/></g>'
             f'<g class="cta fl" {dl(760)}><rect x="40" y="{py}" width="{pw:.0f}" height="{ph}" rx="{ph / 2}" fill="{cfill}" '
             f'stroke="{t.orange}" stroke-opacity=".6"/><g>{"".join(icons)}</g>'
             + T(tx0, cy + PILL["size"] * .36, HERO["pill"], PILL["size"], t.orange_fg, 600) + '</g>')

    # Lines from the pill into two tiles. Dots of light keep travelling along them; each end pings as one arrives.
    tiles = [(488, 40, 156, 124), (652, 40, 156, 124), (488, 172, 320, 132)]
    ends = [(tiles[2][0], 238, t.pink, 0), (tiles[0][0], 102, t.orange, 1500)]   # (x, y, colour, delay offset)
    period, start = 4800, 1800
    lines, glows, cores, nodes = [], [], [], []
    for k, (ex, ey, col, off) in enumerate(ends):
        c1 = 472 if k == 0 else 478
        d = f'M{sx:.1f},{cy} H448 C{c1},{cy} {ex - 22},{ey} {ex},{ey}'
        lines.append(f'<path d="{d}" fill="none" stroke="{t.flow}" stroke-opacity="{t.flow_op}" stroke-width="1.6"/>')
        delay = start + off
        flow = 'pathLength="1" stroke-dasharray=".04 .96" stroke-dashoffset="1" stroke-linecap="round" fill="none"'
        glows.append(f'<path class="flow" style="animation-delay:{delay}ms" d="{d}" {flow} stroke="{col}" stroke-width="10"/>')
        cores.append(f'<path class="flow" style="animation-delay:{delay}ms" d="{d}" {flow} '
                     f'stroke="{mix(col, t.hot, t.hot_mix)}" stroke-width="3.6"/>')
        arrive = delay + round(period * .92)
        nodes.append(f'<circle class="ping fb" style="animation-delay:{arrive}ms" cx="{ex}" cy="{ey}" r="4" fill="none" stroke="{col}" stroke-width="1.5"/>'
                     f'<circle cx="{ex}" cy="{ey}" r="3.5" fill="{col}"/>')
    b.append(f'<g class="fade" {dl(1300)}>' + "".join(lines)
             + f'<circle class="pulse fb" cx="{sx:.1f}" cy="{cy}" r="5" fill="none" stroke="{t.orange}" stroke-width="1.5"/>'
             + f'<circle cx="{sx:.1f}" cy="{cy}" r="4.5" fill="{t.orange}"/></g>')
    b.append(f'<g filter="url(#dg)" opacity=".85">{"".join(glows)}</g>{"".join(cores)}')

    # Bento tiles fly in on an arc and squash a little on landing, with a hairline in each tile's colour on top.
    defs.append('<clipPath id="o0"><rect x="488" y="86" width="156" height="46"/></clipPath>'
                '<clipPath id="o1"><rect x="652" y="86" width="156" height="46"/></clipPath>'
                '<clipPath id="o2"><rect x="488" y="218" width="320" height="52"/></clipPath>')
    inner = []
    tx, ty, tw1, th = tiles[0]
    o_mods, _ = odometer(str(st["mods"]), tx + 18, ty + 80, 36, 800, t.ink, 22, 10, 'o0', 720)
    inner.append(T(tx + 18, ty + 32, 'MODS', 10.5, t.orange, 600, True, ls=1.3) + o_mods
                 + T(tx + 18, ty + 106, f'for {len(GAMES)} games', 12.5, t.muted))
    tx, ty, tw1, th = tiles[1]
    o_proj, _ = odometer(st["projects"], tx + 18, ty + 80, 36, 800, t.ink, 22, 10, 'o1', 760)
    inner.append(T(tx + 18, ty + 32, 'PROJECTS', 10.5, t.violet, 600, True, ls=1.3) + o_proj
                 + T(tx + 18, ty + 106, 'mods · AI · IT', 12.5, t.muted))
    tx, ty, tw1, th = tiles[2]
    odl, _ = odometer(st["downloads"], tx + 18, ty + 86, 40, 800, t.ink, 24, 11, 'o2', 860, 50, 50)
    games = [(nm, n, getattr(t, c)) for nm, n, c in st["games"]]
    tot = sum(g[1] for g in games) or 1
    seg_x, seg_w, segs = tx + 18, tw1 - 36, []
    cx = seg_x
    for nm, n, col in games:
        w = max(3, (seg_w - 4) * n / tot)
        segs.append(f'<rect x="{cx:.1f}" y="{ty + 98}" width="{w:.1f}" height="7" rx="2" fill="{col}"/>')
        cx += w + 2
    leg, lx2 = [], seg_x
    for nm, n, col in games:
        lab = f'{nm} {n:,}'
        leg.append(f'<circle cx="{lx2 + 3.5:.1f}" cy="{ty + 118.5}" r="3.5" fill="{col}"/>' + T(lx2 + 11, ty + 122.5, lab, 11, t.muted))
        lx2 += 11 + legend_w(data, lab) + 12
    st["legend_end"] = lx2 - 12
    inner.append(T(tx + 18, ty + 32, 'MOD DOWNLOADS', 10.5, t.pink, 600, True, ls=1.3)
                 + T(tx + tw1 - 18, ty + 32, 'updated daily', 12, t.muted, anchor='end') + odl
                 + f'<g class="grow fl" {dl(1180)}>' + ''.join(segs) + '</g>' + f'<g class="fade" {dl(1300)}>' + ''.join(leg) + '</g>')
    tile_acc = (t.orange, t.violet, t.pink)
    for i, ((tx, ty, tw1, th), content) in enumerate(zip(tiles, inner)):
        d = 300 + i * 90
        b.append(f'<g class="fx" {dl(d)}><g class="fy" {dl(d)}><g class="fo" {dl(d)}><g class="sq fbot" {dl(d + 300)}>'
                 f'<rect x="{tx}" y="{ty}" width="{tw1}" height="{th}" rx="14" fill="url(#tile)" stroke="{t.tile_edge}" filter="url(#lift)"/>'
                 f'<path d="M{tx + 16},{ty + .9}H{tx + tw1 - 16}" stroke="{tile_acc[i]}" stroke-opacity=".75" stroke-width="1.6" stroke-linecap="round"/>'
                 f'{content}</g></g></g></g>')
    # The line ends sit on the tiles' edges, so they go on top.
    b.append(f'<g class="fade" {dl(1300)}>' + "".join(nodes) + '</g>')

    n = len(GAMES)
    motion = f'''
.hide{{animation:hide linear}}
@keyframes hide{{from,to{{opacity:0}}}}
.wipe{{animation:wipe 520ms {INOUT} both}}
@keyframes wipe{{0%{{transform:translateX(0) scaleX(0)}}48%{{transform:translateX(0) scaleX(1)}}100%{{transform:translateX(var(--w)) scaleX(0)}}}}
.sheen{{animation:sheen 6.5s cubic-bezier(.45,0,.25,1) 1700ms infinite}}
@keyframes sheen{{0%{{transform:translateX(0)}}26%,100%{{transform:translateX(var(--sx))}}}}
.gw{{animation:gcycle {n * slot}ms ease-in-out infinite backwards}}
{cycle_keyframes("gcycle", n)}
.au{{animation:drift 16s ease-in-out infinite alternate}}
@keyframes drift{{to{{transform:translate(var(--dx),var(--dy))}}}}
.cta{{animation:ctain 420ms {SPRING_FB} both;animation-timing-function:{SPRING}}}
@keyframes ctain{{from{{transform:scale(.6)}}}}
.cta>*{{animation:fade 200ms {OUT} 760ms both}}
.ctaglow{{animation:glow 900ms {OUT} 1500ms both,breathe 3.6s ease-in-out 2400ms infinite alternate}}
@keyframes glow{{0%{{opacity:0}}45%{{opacity:.36}}100%{{opacity:.14}}}}
@keyframes breathe{{from{{opacity:.14}}to{{opacity:.32}}}}
.flow{{animation:flow {period}ms linear infinite}}
@keyframes flow{{0%{{stroke-dashoffset:1;opacity:0}}6%{{opacity:1}}92%{{opacity:1}}100%{{stroke-dashoffset:.04;opacity:0}}}}
.pulse{{animation:pulse 3.2s ease-out 1200ms infinite}}
@keyframes pulse{{0%{{opacity:.75;transform:scale(1)}}70%,100%{{opacity:0;transform:scale(2.6)}}}}
.ping{{animation:ping {period}ms ease-out infinite}}
@keyframes ping{{0%{{opacity:.85;transform:scale(1)}}22%,100%{{opacity:0;transform:scale(2.8)}}}}
.fx{{animation:fx 360ms {OUT} both}}
@keyframes fx{{from{{transform:translateX(80px)}}}}
.fy{{animation:fy 360ms {IN} both}}
@keyframes fy{{from{{transform:translateY(-46px)}}}}
.fo{{animation:fade 160ms linear both}}
.sq{{animation:sq 280ms {OUT} both}}
@keyframes sq{{0%{{transform:scale(1)}}35%{{transform:scale(1.035,.94)}}70%{{transform:scale(.99,1.02)}}100%{{transform:scale(1)}}}}
'''
    # With motion off: no wipe block, no moving dots or rings, and only the first game name. The still is the picture.
    still = '.wipe{transform:scaleX(0)}.gs,.flow,.pulse,.ping{opacity:0}'
    split = ", ".join(f"{full} {cnt:,}" for full, cnt in st["games_full"])
    games_txt = ", ".join(g for g, _, _ in GAMES[:-1]) + " and " + GAMES[-1][0]
    title = (f'Game mods, AI tools and IT apps. {HERO["line"]} Mods for {games_txt}, on Thunderstore. '
             f'{st["mods"]} mods, {st["projects"]} projects, {st["downloads"]} mod downloads: {split}.')
    return svg(W, H, title, ''.join(defs), ''.join(b), motion, still)


def mods(t, st, data):
    W, H = 840, 238
    X0, Y0, CW, CH = 10, 8, 820, 220
    L, R = X0 + 24, X0 + CW - 24
    defs = [lift(t), f'<clipPath id="mc"><rect x="{X0}" y="{Y0}" width="{CW}" height="{CH}" rx="14"/></clipPath>',
            f'<radialGradient id="mg" gradientUnits="userSpaceOnUse" cx="{X0 + 40}" cy="{Y0}" r="420"><stop offset="0" '
            f'stop-color="{t.orange}" stop-opacity="{t.card_glow}"/><stop offset="1" stop-color="{t.orange}" stop-opacity="0"/></radialGradient>',
            '<linearGradient id="shg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            '<stop offset=".5" stop-color="#fff" stop-opacity=".7"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
            '<filter id="bglow" x="-10%" y="-200%" width="120%" height="500%"><feGaussianBlur stdDeviation="4"/></filter>']
    body = [f'<rect x="{X0}" y="{Y0}" width="{CW}" height="{CH}" rx="14" fill="{t.card}" stroke="{t.edge}" filter="url(#lift)"/>',
            f'<rect x="{X0}" y="{Y0}" width="{CW}" height="{CH}" fill="url(#mg)" clip-path="url(#mc)"/>',
            f'<path d="M{X0 + 16},{Y0 + .9}H{X0 + CW - 16}" stroke="{t.orange}" stroke-opacity=".7" stroke-width="1.6" stroke-linecap="round"/>',
            T(L, Y0 + 32, 'MOST DOWNLOADED', 11, t.orange, 600, True, ls=1.4),
            T(R, Y0 + 32, f'top 3 of {st["mods"]} · {st["downloads"]} total', 12.5, t.muted, anchor='end'),
            f'<line x1="{L}" y1="{Y0 + 48}" x2="{R}" y2="{Y0 + 48}" stroke="{t.line}"/>']
    top3 = st["top3"]
    top = top3[0][3] or 1
    bx, bw, bh = X0 + 330, 356, 10
    isz = 40
    for i, (slug, nm, sub, n, col) in enumerate(top3):
        c = Y0 + 84 + i * 50
        ix = L + 26
        accent = getattr(t, col)
        defs.append(f'<clipPath id="ic{i}"><rect x="{ix}" y="{c - isz / 2}" width="{isz}" height="{isz}" rx="10"/></clipPath>'
                    f'<linearGradient id="bf{i}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{accent}"/>'
                    f'<stop offset="1" stop-color="{mix(accent, "#ffffff", t.bar_hi)}"/></linearGradient>')
        body.append(f'<g class="up" {dl(120 + i * 90)}>' + T(L + 4, c + 5, str(i + 1), 13, t.dim, 600, True)
                    + f'<image href="{data["mod_icons"][slug]}" x="{ix}" y="{c - isz / 2}" width="{isz}" height="{isz}" clip-path="url(#ic{i})"/>'
                    + f'<rect x="{ix + .5}" y="{c - isz / 2 + .5}" width="{isz - 1}" height="{isz - 1}" rx="9.5" fill="none" stroke="{t.ring}" stroke-opacity="{t.ring_op}"/>'
                    + T(ix + isz + 14, c - 2, nm, 15, t.ink, 600) + T(ix + isz + 14, c + 15, sub, 11.5, t.muted) + '</g>')
        w = bw * n / top
        y0 = c - bh / 2
        defs.append(f'<clipPath id="bc{i}"><rect x="{bx}" y="{y0}" width="{w:.1f}" height="{bh}" rx="{bh / 2}"/></clipPath>')
        body.append(f'<rect x="{bx}" y="{y0}" width="{bw}" height="{bh}" rx="{bh / 2}" fill="{t.line}"/>')
        if t.bar_glow:
            body.append(f'<rect class="grow fl" {dl(260 + i * 90)} x="{bx}" y="{y0}" width="{w:.1f}" height="{bh}" rx="{bh / 2}" '
                        f'fill="{accent}" opacity="{t.bar_glow}" filter="url(#bglow)"/>')
        body.append(f'<rect class="grow fl" {dl(260 + i * 90)} x="{bx}" y="{y0}" width="{w:.1f}" height="{bh}" rx="{bh / 2}" fill="url(#bf{i})"/>'
                    f'<g clip-path="url(#bc{i})"><rect class="shim" style="--sx:{w + 70:.0f}px;animation-delay:{1600 + i * 420}ms" '
                    f'x="{bx - 70}" y="{y0}" width="70" height="{bh}" fill="url(#shg)"/></g>')
        body.append(f'<g class="fade" {dl(620 + i * 90)}>' + T(R, c + 5, f'{n:,}', 15, t.ink, 600, anchor='end', cls='n') + '</g>')
    motion = '''
.shim{animation:shim 5.4s cubic-bezier(.45,0,.25,1) infinite backwards}
@keyframes shim{0%{opacity:1;transform:translateX(0)}24%{opacity:1;transform:translateX(var(--sx))}24.1%,100%{opacity:0;transform:translateX(var(--sx))}}
'''
    title = ('Most downloaded mods: ' + '; '.join(f'{nm} {n:,}' for _, nm, _, n, _ in top3)
             + f'. {st["downloads"]} downloads across {st["mods"]} mods.')
    return svg(W, H, title, ''.join(defs), ''.join(body), motion, '.shim{opacity:0}')


def stats(mods_list, counts, projects):
    """Numbers both images show. mods_list is MODS from make_mods_downloads_card.py: (name, namespace, package, game)."""
    known = {g for g, _, _ in GAMES}
    odd = sorted({game for _, _, _, game in mods_list} - known)
    if odd:
        raise ValueError("no hero colour for " + ", ".join(odd))
    colour = {g: c for g, _, c in GAMES}
    per_game = {g: sum(counts[pkg] for _, _, pkg, game in mods_list if game == g) for g, _, _ in GAMES}
    ranked = sorted(mods_list, key=lambda m: -counts[m[2]])  # stable: ties keep the MODS order
    top3 = [(name.lower(), name, SUB_BY_PACKAGE.get(pkg, SUB[game]), counts[pkg], colour[game])
            for name, _, pkg, game in ranked[:3]]
    total = sum(counts[pkg] for _, _, pkg, _ in mods_list)
    return {"projects": str(projects), "downloads": f"{total:,}", "mods": len(mods_list), "top3": top3,
            "games": [(short, per_game[g], c) for g, short, c in GAMES],
            "games_full": [(g, per_game[g]) for g, _, _ in GAMES]}


def draw(mods_list, counts, projects):
    """Returns {file name: SVG text} for the hero and the mods chart, dark and light."""
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)
    if data["static"].get("text") != HERO:
        raise ValueError("profile_cards_data.json was measured for other hero text; measure HERO again on Windows")
    st = stats(mods_list, counts, projects)
    files = {}
    for t in THEMES:
        files[f"hero-{t.key}.svg"] = hero(t, st, data)
        files[f"mods-{t.key}.svg"] = mods(t, st, data)
    if st["legend_end"] > 790:  # right edge of the downloads tile, less its padding
        print(f"note: the hero legend runs {st['legend_end'] - 790:.0f}px past the downloads tile")
    return files
