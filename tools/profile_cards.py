"""Draws the profile README's hero and Most downloaded chart, dark and light, from the live Thunderstore counts.

make_mods_downloads_card.py calls draw() with the counts it fetched and writes the four images next to its own:
hero-dark.svg, hero-light.svg, mods-dark.svg, mods-light.svg. The README loads them from the stats branch.

Standard library only. The job runs on Linux without Segoe UI or Pillow, so the text widths and the mod icons were
measured and encoded on Windows ahead of time and are read from profile_cards_data.json. Each image is static by
default; its motion runs once, only when the reader has not asked for reduced motion.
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

DARK = NS(key="dark", bg="#0d1117", card="#161b22", edge="#30363d", line="#21262d",
          ink="#f0f6fc", soft="#c9d1d9", muted="#8b949e", dim="#7d8590",
          blue="#58a6ff", teal="#3fb8af", violet="#a78bfa", orange="#f0883e", orange_fg="#f0883e",
          hi_op=.07, ring="#ffffff", ring_op=.08,
          hero=("#121822", "#0d1117"), tile=("#1a212b", "#151b23"), glow_v=.16, glow_b=.12,
          sh=("#000000", .45, .35), pill_mix=.15)
LIGHT = NS(key="light", bg="#ffffff", card="#ffffff", edge="#d1d9e0", line="#eaeef2",
           ink="#1f2328", soft="#33393f", muted="#59636e", dim="#6e7781",
           blue="#0969da", teal="#0f766e", violet="#8250df", orange="#bc4c00", orange_fg="#953800",
           hi_op=0, ring="#1f2328", ring_op=.10,
           hero=("#ffffff", "#f6f8fa"), tile=("#ffffff", "#f6f8fa"), glow_v=.10, glow_b=.08,
           sh=("#1f2328", .07, .09), pill_mix=.10)
THEMES = (DARK, LIGHT)


def x(s):
    return escape(s, quote=True)


def mix(hex_a, hex_b, t):
    a = [int(hex_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(a[i] + (b[i] - a[i]) * t):02x}" for i in range(3))


def svg(w, h, title, defs, body, motion):
    css = BASE_CSS + "@media (prefers-reduced-motion:no-preference){" + COMMON_MOTION + motion + "}"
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


def highlight(t, x0, x1, y):
    """Top-edge highlight: light from above. Dark only; on white it would vanish anyway."""
    return f'<path d="M{x0},{y}H{x1}" stroke="#fff" stroke-opacity="{t.hi_op}"/>' if t.hi_op else ""


def legend_w(data, s):
    """Width of an 11 px legend label, as Pillow measured Segoe UI (+7% slack for wider fonts)."""
    adv, kern = data["legend_adv"], data["legend_kern"]
    units = sum(adv[c] for c in s) + sum(kern.get(s[i:i + 2], 0) for i in range(len(s) - 1))
    return units / 64 * 1.07


def project_count(readme_path):
    """Projects on the page: one table row per project with an icon, plus one per featured card."""
    with open(readme_path, encoding="utf-8") as f:
        text = f.read()
    rows = sum(1 for ln in text.splitlines() if ln.startswith('| <img src="assets/proj-'))
    cards = len(set(re.findall(r"assets/card-([a-z0-9-]+)-dark\.svg", text)))
    if not rows or not cards:
        raise ValueError(f"README count looks wrong: {rows} project rows, {cards} cards")
    return rows + cards


def hero(t, st, data):
    S = data["static"]
    W, H = 840, 344
    defs = (f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t.hero[0]}"/>'
            f'<stop offset="1" stop-color="{t.hero[1]}"/></linearGradient>'
            f'<radialGradient id="v" gradientUnits="userSpaceOnUse" cx="170" cy="30" r="330"><stop offset="0" stop-color="{t.violet}" '
            f'stop-opacity="{t.glow_v}"/><stop offset="1" stop-color="{t.violet}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="b" gradientUnits="userSpaceOnUse" cx="720" cy="340" r="360"><stop offset="0" stop-color="{t.blue}" '
            f'stop-opacity="{t.glow_b}"/><stop offset="1" stop-color="{t.blue}" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="cc"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18"/></clipPath>'
            f'<linearGradient id="tile" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t.tile[0]}"/>'
            f'<stop offset="1" stop-color="{t.tile[1]}"/></linearGradient>' + lift(t) +
            '<filter id="cglow" x="-20%" y="-80%" width="140%" height="260%"><feGaussianBlur stdDeviation="9"/></filter>')
    b = [f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="url(#bg)"/>',
         f'<g clip-path="url(#cc)"><rect width="{W}" height="{H}" fill="url(#v)"/><rect width="{W}" height="{H}" fill="url(#b)"/></g>',
         f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="{t.edge}"/>',
         f'<g class="up" {dl(60)}>' + T(40, 58, 'ENDPOINT · MAC · MDM · GAME MODS', 11.5, t.muted, 600, True, ls=2) + '</g>']
    # The name is revealed by a solid block that wipes across and pulls away.
    for i, (word, base, col) in enumerate([('Isaiah', 132, t.blue), ('Anson', 200, t.violet)]):
        wpx = S["name_w"][word]
        d0 = 140 + i * 120
        b.append(f'<g class="hide" style="animation-duration:{d0 + 250}ms">' + T(38, base, word, 68, t.ink, 800, ls=-1.8) + '</g>')
        b.append(f'<rect class="wipe fl" style="--w:{wpx:.0f}px;animation-delay:{d0}ms" x="36" y="{base - 54}" '
                 f'width="{wpx:.0f}" height="66" rx="3" fill="{col}"/>')
    b.append(f'<g class="up" {dl(560)}>' + T(40, 240, 'Endpoint, Mac and MDM support', 20, t.soft, 500) + '</g>')
    # Tool names cross-fade with a blur and settle on the last one.
    lead = 'Day to day:'
    lx = S["lead_x"]
    b.append(f'<g class="up" {dl(620)}>' + T(40, 274, lead, 15, t.muted) + '</g>')
    words = ['SCCM', 'Entra ID', 'BitLocker', 'Apple Business Manager', 'Intune']
    t0, slot = 700, 340
    for i, wd in enumerate(words):
        cls = 'wlast' if i == len(words) - 1 else 'w'
        b.append(f'<g class="{cls}" style="animation-delay:{t0 + i * slot}ms">' + T(lx, 274, wd, 15, t.ink, 600) + '</g>')
    ulw = S["ul_w"]
    b.append(f'<rect class="ul fl" x="{lx:.1f}" y="280" width="{ulw:.1f}" height="2" rx="1" fill="{t.blue}" '
             f'style="animation-delay:{t0 + 4 * slot + 220}ms"/>')

    # The one warm element: the mods pill, with one mod icon per game.
    label = 'Game mods as Mentalize on Thunderstore'
    py, ph = 296, 30
    cy = py + ph / 2
    isz, istep, ix0 = 22, 15, 46
    tx0 = ix0 + istep * (len(MOD_ICONS) - 1) + isz + 10
    pw = S["pill_w"]
    cfill = mix(t.bg, t.orange, t.pill_mix)
    icons = []
    for k, slug in enumerate(MOD_ICONS):
        ix, iy = ix0 + k * istep, cy - isz / 2
        defs += f'<clipPath id="mi{k}"><rect x="{ix}" y="{iy}" width="{isz}" height="{isz}" rx="6"/></clipPath>'
        icons.append(f'<g class="pop fb" {dl(980 + k * 70)}><rect x="{ix - 2}" y="{iy - 2}" width="{isz + 4}" height="{isz + 4}" rx="8" fill="{cfill}"/>'
                     f'<image href="{data["hero_icons"][slug]}" x="{ix}" y="{iy}" width="{isz}" height="{isz}" clip-path="url(#mi{k})"/>'
                     f'<rect x="{ix + .5}" y="{iy + .5}" width="{isz - 1}" height="{isz - 1}" rx="5.5" fill="none" '
                     f'stroke="{t.ring}" stroke-opacity="{t.ring_op}"/></g>')
    b.append(f'<g class="ctaglow" opacity=".12"><rect x="40" y="{py}" width="{pw:.0f}" height="{ph}" rx="15" fill="{t.orange}" filter="url(#cglow)"/></g>'
             f'<g class="cta fl" {dl(760)}><rect x="40" y="{py}" width="{pw:.0f}" height="{ph}" rx="15" fill="{cfill}" '
             f'stroke="{t.orange}" stroke-opacity=".55"/><g>{"".join(icons)}</g>'
             + T(tx0, py + 19.5, label, 13, t.orange_fg, 600) + '</g>')

    # Bento tiles fly in on an arc and squash a little on landing.
    tiles = [(488, 40, 156, 124), (652, 40, 156, 124), (488, 172, 320, 132)]
    defs += ('<clipPath id="o1"><rect x="652" y="86" width="156" height="46"/></clipPath>'
             '<clipPath id="o2"><rect x="488" y="218" width="320" height="52"/></clipPath>')
    inner = []
    tx, ty, tw1, th = tiles[0]
    inner.append(T(tx + 18, ty + 32, 'FEDERAL IT SINCE', 10.5, t.muted, 600, True, ls=1.3)
                 + T(tx + 18, ty + 80, '2022', 36, t.ink, 800, cls='n') + T(tx + 18, ty + 106, 'Energy → Treasury', 12.5, t.muted))
    tx, ty, tw1, th = tiles[1]
    o16, _ = odometer(st["projects"], tx + 18, ty + 80, 36, 800, t.ink, 22, 10, 'o1', 760)
    inner.append(T(tx + 18, ty + 32, 'PROJECTS', 10.5, t.muted, 600, True, ls=1.3) + o16
                 + T(tx + 18, ty + 106, 'IT · AI · game mods', 12.5, t.muted))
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
    inner.append(T(tx + 18, ty + 32, 'MOD DOWNLOADS', 10.5, t.muted, 600, True, ls=1.3)
                 + T(tx + tw1 - 18, ty + 32, f'{st["mods"]} mods', 12, t.dim, anchor='end') + odl
                 + f'<g class="grow fl" {dl(1180)}>' + ''.join(segs) + '</g>' + f'<g class="fade" {dl(1300)}>' + ''.join(leg) + '</g>')
    for i, ((tx, ty, tw1, th), content) in enumerate(zip(tiles, inner)):
        d = 300 + i * 90
        b.append(f'<g class="fx" {dl(d)}><g class="fy" {dl(d)}><g class="fo" {dl(d)}><g class="sq fbot" {dl(d + 300)}>'
                 f'<rect x="{tx}" y="{ty}" width="{tw1}" height="{th}" rx="14" fill="url(#tile)" stroke="{t.edge}" filter="url(#lift)"/>'
                 + highlight(t, tx + 14, tx + tw1 - 14, ty + .8) + f'{content}</g></g></g></g>')
    motion = f'''
.hide{{animation:hide linear}}
@keyframes hide{{from,to{{opacity:0}}}}
.wipe{{animation:wipe 520ms {INOUT} both}}
@keyframes wipe{{0%{{transform:translateX(0) scaleX(0)}}48%{{transform:translateX(0) scaleX(1)}}100%{{transform:translateX(var(--w)) scaleX(0)}}}}
.w{{animation:wcycle 480ms {INOUT}}}
@keyframes wcycle{{0%{{opacity:0;filter:blur(5px);transform:translateY(5px)}}28%{{opacity:1;filter:blur(0);transform:none}}72%{{opacity:1;filter:blur(0);transform:none}}100%{{opacity:0;filter:blur(5px);transform:translateY(-5px)}}}}
.wlast{{animation:wlast 220ms {OUT} both}}
@keyframes wlast{{from{{opacity:0;filter:blur(5px);transform:translateY(5px)}}}}
.ul{{animation:growx 260ms {OUT} both}}
.cta{{animation:ctain 420ms {SPRING_FB} both;animation-timing-function:{SPRING}}}
@keyframes ctain{{from{{transform:scale(.6)}}}}
.cta>*{{animation:fade 200ms {OUT} 760ms both}}
.ctaglow{{animation:glow 900ms {OUT} 1500ms both}}
@keyframes glow{{0%{{opacity:0}}45%{{opacity:.34}}100%{{opacity:.12}}}}
.fx{{animation:fx 360ms {OUT} both}}
@keyframes fx{{from{{transform:translateX(80px)}}}}
.fy{{animation:fy 360ms {IN} both}}
@keyframes fy{{from{{transform:translateY(-46px)}}}}
.fo{{animation:fade 160ms linear both}}
.sq{{animation:sq 280ms {OUT} both}}
@keyframes sq{{0%{{transform:scale(1)}}35%{{transform:scale(1.035,.94)}}70%{{transform:scale(.99,1.02)}}100%{{transform:scale(1)}}}}
'''
    # With motion off, the wipe blocks and the in-between tool names stay hidden: the final frame is the picture.
    defs_static = '<style>.wipe{transform:scaleX(0)}.w{opacity:0}</style>'
    split = ", ".join(f"{full} {n:,}" for full, n in st["games_full"])
    title = ('Isaiah Anson. Endpoint, Mac and MDM support. Day to day: Intune, SCCM, Entra ID, BitLocker and Apple Business Manager. '
             'Game mods as Mentalize on Thunderstore. Federal IT since 2022, Energy then Treasury. '
             f'{st["projects"]} projects. {st["downloads"]} mod downloads: {split}.')
    return svg(W, H, title, defs + defs_static, ''.join(b), motion)


def mods(t, st, data):
    W, H = 840, 222
    X0, Y0, CW, CH = 10, 8, 820, 200
    L, R = X0 + 24, X0 + CW - 24
    defs = [lift(t)]
    body = [f'<rect x="{X0}" y="{Y0}" width="{CW}" height="{CH}" rx="14" fill="{t.card}" stroke="{t.edge}" filter="url(#lift)"/>',
            highlight(t, X0 + 14, X0 + CW - 14, Y0 + .8),
            T(L, Y0 + 32, 'MOST DOWNLOADED', 11, t.muted, 600, True, ls=1.4),
            T(R, Y0 + 32, f'top 3 of {st["mods"]} · {st["downloads"]} total', 12.5, t.muted, anchor='end'),
            f'<line x1="{L}" y1="{Y0 + 48}" x2="{R}" y2="{Y0 + 48}" stroke="{t.line}"/>']
    top3 = st["top3"]
    top = top3[0][3] or 1
    bx, bw = X0 + 326, 360
    for i, (slug, nm, sub, n, col) in enumerate(top3):
        c = Y0 + 84 + i * 44
        ix = L + 30
        defs.append(f'<clipPath id="ic{i}"><rect x="{ix}" y="{c - 15}" width="30" height="30" rx="8"/></clipPath>')
        body.append(f'<g class="up" {dl(120 + i * 90)}>' + T(L + 6, c + 5, str(i + 1), 13, t.dim, 600, True)
                    + f'<image href="{data["mod_icons"][slug]}" x="{ix}" y="{c - 15}" width="30" height="30" clip-path="url(#ic{i})"/>'
                    + f'<rect x="{ix + .5}" y="{c - 14.5}" width="29" height="29" rx="7.5" fill="none" stroke="{t.ring}" stroke-opacity="{t.ring_op}"/>'
                    + T(ix + 44, c - 1, nm, 15, t.ink, 600) + T(ix + 44, c + 15, sub, 11.5, t.muted) + '</g>')
        w = bw * n / top
        body.append(f'<rect x="{bx}" y="{c - 4}" width="{bw}" height="8" rx="4" fill="{t.line}"/>'
                    f'<rect class="grow fl" {dl(260 + i * 90)} x="{bx}" y="{c - 4}" width="{w:.1f}" height="8" rx="4" fill="{getattr(t, col)}"/>')
        body.append(f'<g class="fade" {dl(620 + i * 90)}>' + T(R, c + 5, f'{n:,}', 15, t.ink, 600, anchor='end', cls='n') + '</g>')
    title = ('Most downloaded mods: ' + '; '.join(f'{nm} {n:,}' for _, nm, _, n, _ in top3)
             + f'. {st["downloads"]} downloads across {st["mods"]} mods.')
    return svg(W, H, title, ''.join(defs), ''.join(body), '')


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
    st = stats(mods_list, counts, projects)
    files = {}
    for t in THEMES:
        files[f"hero-{t.key}.svg"] = hero(t, st, data)
        files[f"mods-{t.key}.svg"] = mods(t, st, data)
    if st["legend_end"] > 790:  # right edge of the downloads tile, less its padding
        print(f"note: the hero legend runs {st['legend_end'] - 790:.0f}px past the downloads tile")
    return files
