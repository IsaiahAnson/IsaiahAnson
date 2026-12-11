"""Draws the profile README as one landscape hardware board, after assets/dashboard-banner.png.

    python tools/build_board.py
    python tools/build_board.py --preview preview.html --avatar picture.jpg

Four rows that stack with no gaps: header.svg (telemetry pod, name, radar), three module slices side by side
(mod-endpoint, mod-tools, mod-mods), profiler.svg and the three footer buttons. The drawing kit (lettering as
outlines, carbon plate, cables, plugs, glass panels, motion) is tools/build_readme.py, imported here; this file
only holds the layout. Needs fontTools and the Windows fonts Bahnschrift, Consolas and Georgia Italic.

Every figure on the board is a fact read on the snapshot date it shows (2026-12-10: 19 public repositories,
2,717 contributions in the last year, nine Thunderstore mods, 46,221 downloads). They are typed in here and in
build_readme.py, so update them when you redraw. The frame-time readout is labelled as an illustration.
"""
import argparse
import base64
import math
import os
import random
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_readme as K  # noqa: E402
from build_readme import (T, P, tw, wrap, seq, wire, trace, plug, coupler, clamp, panel, screw, brass, knob,  # noqa: E402
                          glowspot, shroom, EDGE, INK, SOFT, MUTED, TEAL, AMBER, RED, W, BX, BW)

EM, CY, VI, VIT, OR = "#2ee59d", "#00e5ff", "#a855f7", "#c9a0ff", "#ff6b2b"   # emerald, cyan, violet, violet text, amber-orange
SNAP = "2026-12-10"

# layout, in board coordinates (the board is 960 wide)
HH = 312                                  # header height
PX, PY, PW, PH = 36, 44, 320, 244         # telemetry pod
RCX, RCY, RR = 838, 150, 84               # radar centre and glass radius
FEED = 290                                # pod -> module 01 cable
TRUNK_X = 948                             # radar -> rack cable down the right edge
MH_ROW = 344                              # module row height
MY, MHT, MWD = 44, 270, 292               # module top, height, width
MXS = (24, 334, 644)                      # module left edges; slices are cut at 320 and 640
LX, RX = 60, 900                          # module 01 -> rack and module 03 -> rack cables
RY, RS = 52, 0.87                         # rack top and scale of the rack drawn by build_readme
RL, RRT = 480 - 436 * RS, 480 + 436 * RS  # rack left and right edges
RB = RY + 180 * RS                        # rack bottom
RMID = RY + 90 * RS
PH_ROW = round(RB) + 27                   # profiler row height


def out(x0, w, h, body, title, css=""):
    """One image. x0 shifts the window, so a row drawn in board coordinates can be cut into slices."""
    s = K.svg(w, h, body, title, css)
    return s.replace(f'viewBox="0 0 {w} {h}"', f'viewBox="{x0} 0 {w} {h}"', 1) if x0 else s


def rivet(x, y, r=4.2):
    pts = " ".join(f"{x + r * math.cos(math.radians(60 * k)):.1f},{y + r * math.sin(math.radians(60 * k)):.1f}" for k in range(6))
    return (f'<polygon points="{pts}" fill="#1b212a" stroke="#465160"/>'
            f'<circle cx="{x}" cy="{y}" r="{r * .38:.1f}" fill="#0a0d11" stroke="#66717f" stroke-width=".6"/>')


def seam(d, rivets=()):
    """A recessed joint between two chassis plates, with hex rivets."""
    s = (f'<path d="{d}" fill="none" stroke="#04060a" stroke-width="2.4"/>'
         f'<path d="{d}" fill="none" stroke="#2c3643" stroke-width="1" transform="translate(1.4 1.4)"/>')
    return s + "".join(rivet(x, y) for x, y in rivets)


def ctab(x, y, num, text, size=12.5, h=30):
    """Brushed-metal label tab with two chamfered corners."""
    wn = tw(f"{num} // ", size, 700, 0.5)
    w = wn + tw(text, size, 700, 0.5) + 28
    c = 8
    d = f"M{x + c} {y}H{x + w:.1f}V{y + h - c}L{x + w - c:.1f} {y + h}H{x}V{y + c}Z"
    s = (f'<path d="{d}" fill="#000" opacity=".5" transform="translate(0 3)"/>'
         f'<path d="{d}" fill="url(#gTab)" stroke="#8795a3" stroke-width="1.3"/>'
         f'<path d="{d}" fill="url(#gBrushed)"/>'
         f'<path d="M{x + c + 2} {y + 1.7}H{x + w - 3:.1f}" stroke="#fff" stroke-opacity=".45"/>'
         f'<circle cx="{x + w - 6:.1f}" cy="{y + 6}" r="1.3" fill="#0a0d11"/><circle cx="{x + 6}" cy="{y + h - 6}" r="1.3" fill="#0a0d11"/>')
    base = y + h / 2 + size * 0.35
    s += T(x + 14, base, f"{num} //", size, CY, 700, ls=0.5) + T(x + 14 + wn, base, text, size, INK, 700, ls=0.5)
    return s, w


def fit(text, maxw, size, w=700, ls=0.0, font="s", wd=84, floor=7.0):
    while tw(text, size, w, ls, font, wd) > maxw and size > floor:
        size -= 0.25
    return size


def edges(h, x0=0, w=W, top=False):
    """Carbon plate of one row, with the board's outer edge lines."""
    r = 18 if top else 0
    d = (f"M{x0 + r} 0H{x0 + w - r}" + (f"A{r} {r} 0 0 1 {x0 + w} {r}" if r else "") + f"V{h}H{x0}V{r}"
         + (f"A{r} {r} 0 0 1 {x0 + r} 0" if r else "") + "Z")
    s = f'<path d="{d}" fill="url(#carbon)"/>'
    if x0 == 0:
        s += f'<path d="M.75 {r}V{h}" stroke="#313c4a" stroke-width="1.5"/>'
    if x0 + w == W:
        s += f'<path d="M{W - .75} {r}V{h}" stroke="#313c4a" stroke-width="1.5"/>'
    if top:
        s += f'<path d="M{r} .75H{W - r}" stroke="#313c4a" stroke-width="1.5"/>'
    return s


# ------------------------------------------------------------------ header: telemetry pod, name, radar
def radar(cx, cy, R):
    HR, k = R + 12, R / 108
    s = f'<g transform="translate({cx},{cy})">'
    s += (f'<circle r="{HR + 1}" fill="#000" opacity=".45" transform="translate(0 4)"/>'
          f'<circle r="{HR}" fill="url(#gSteel)" stroke="#05070a" stroke-width="1.5"/>'
          f'<circle r="{HR - 2.5}" fill="none" stroke="#fff" stroke-opacity=".12"/>'
          f'<circle r="{R + 7}" fill="#04070a"/>'
          f'<circle r="{R + 3.5}" fill="none" stroke="#7fd8d0" stroke-opacity=".45" stroke-width="4.5" filter="url(#soft)"/>'
          f'<circle r="{R}" fill="url(#gRadar)" stroke="#9af3e9" stroke-width="1.5"/>')
    for f in (.25, .5, .75):
        s += f'<circle r="{R * f:.0f}" fill="none" stroke="{TEAL}" stroke-opacity=".34"/>'
    s += f'<path d="M{-R} 0H{R}M0 {-R}V{R}" stroke="{TEAL}" stroke-opacity=".3"/>'
    for i in range(48):
        a = math.radians(i * 7.5)
        r0 = R - (8 if i % 4 == 0 else 4.5)
        s += (f'<path d="M{r0 * math.cos(a):.1f} {r0 * math.sin(a):.1f}L{R * math.cos(a):.1f} {R * math.sin(a):.1f}" '
              f'stroke="{TEAL}" stroke-opacity=".6"/>')
    ex, ey = (R - 4) * math.cos(math.radians(-62)), (R - 4) * math.sin(math.radians(-62))
    s += (f'<g class="sweep"><g transform="rotate(-40)"><path d="M0 0L{ex:.1f} {ey:.1f}A{R - 4} {R - 4} 0 0 1 {R - 4} 0Z" '
          f'fill="url(#gSweep)"/><path d="M0 0L{R - 4} 0" stroke="#9dffee" stroke-width="2.2" filter="url(#soft)"/></g></g>')
    blips = [(-44, -52, TEAL, 5), (38, 46, EM, 6), (62, -18, CY, 4), (-58, 40, VI, 4.5), (-18, 26, CY, 3.5),
             (70, 62, EM, 4), (-74, -8, TEAL, 3.5), (20, -70, AMBER, 3.5)]
    for i, (bx, by, col, br) in enumerate(blips):
        bx, by, br = bx * k, by * k, br * k
        if i in (0, 1, 3, 5):
            s += (f'<circle class="ping" style="animation-delay:-{i * 0.8}s" cx="{bx:.1f}" cy="{by:.1f}" r="{br + 3:.1f}" fill="none" '
                  f'stroke="{col}" stroke-width="1.3" opacity=".0"/>')
        s += (f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{br + 4:.1f}" fill="none" stroke="{col}" stroke-opacity=".45"/>'
              f'<circle class="breathe" style="animation-delay:-{i * 0.5}s" cx="{bx:.1f}" cy="{by:.1f}" r="{br:.1f}" fill="{col}" filter="url(#soft)"/>')
    s += (f'<path d="M{-66 * k:.0f} {80 * k:.0f}L{-18 * k:.0f} {26 * k:.0f}L{38 * k:.0f} {46 * k:.0f}" fill="none" stroke="{VIT}" stroke-opacity=".6" stroke-dasharray="2 4"/>'
          '<circle r="3.4" fill="#d5fff8"/>'
          f'<path d="M{-R + 12} -24A{R - 9} {R - 9} 0 0 1 -24 {-R + 12}" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="6" stroke-linecap="round"/>')
    for a in (45, 135, 225, 315):       # the four bolted lugs
        s += (f'<g transform="rotate({a})"><rect x="{R + 5}" y="-9" width="16" height="18" rx="2" fill="url(#gBrass)" stroke="{EDGE}"/>'
              f'<circle cx="{R + 13}" cy="0" r="2.6" fill="#1b212a" stroke="{EDGE}"/></g>')
    return s + "</g>"


def header():
    H, HR = HH, RR + 12
    pb = PY + PH
    s = edges(H, top=True)
    s += seam(f"M368 0V{H}", ((368, 22), (368, H - 14))) + seam(f"M368 {H - 34}H{W}", ((724, H - 34), (930, H - 34)))
    s += seam("M0 22H368", ((16, 22),))
    s += glowspot(196, 170, 210, 150, "T") + glowspot(RCX, RCY, 170, 160, "P") + glowspot(540, 120, 190, 90, "T")
    rnd = random.Random(11)
    for i in range(14):                 # spores round the radar
        zx0, zx1, zy0, zy1 = ((690, 940, 14, 44), (700, 930, 256, 300), (716, 742, 60, 240))[i % 3]
        s += (f'<circle class="float" style="animation-delay:-{i * 0.7:.1f}s" cx="{rnd.uniform(zx0, zx1):.0f}" '
              f'cy="{rnd.uniform(zy0, zy1):.0f}" r="{rnd.uniform(1, 2.1):.1f}" fill="{rnd.choice([TEAL, EM, AMBER, VIT])}" opacity=".7"/>')
    # the name, sized to its column
    x0, colw = 384, 336
    size = 62.0
    for _ in range(5):
        size *= colw / P(x0, 0, "ISAIAH ANSON", size, "#fff", 700, ls=1.6, wd=88)[1]
    by = 116
    title, twid = P(x0, by, "ISAIAH ANSON", size, "url(#gTitle)", 700, ls=1.6, wd=88)
    te = x0 + twid + 8
    ty = by - size * 0.36               # mid-height of the capitals
    # cables: two feeds into the pod, pod -> module 01, name -> radar, radar -> the trunk down the right edge
    th = math.radians(214)
    jx, jy, ux, uy = RCX + HR * math.cos(th), RCY + HR * math.sin(th), -math.cos(th), -math.sin(th)
    s += wire(f"M-14 {PY + 62}H{PX - 3}", TEAL, 9, n=1, speed=60) + wire(f"M-14 {PY + 186}H{PX - 3}", VI, 9, n=1, speed=60)
    s += wire(f"M{FEED} {pb + 4}V{H + 14}", EM, 9, n=1, speed=60)
    s += wire(f"M{te + 5:.0f} {ty:.0f}C{te + 20:.0f} {ty:.0f} {jx - 22 * ux:.1f} {jy - 22 * uy:.1f} {jx + 4 * ux:.1f} {jy + 4 * uy:.1f}",
              CY, 7, n=1, speed=50)
    s += wire(f"M{RCX + HR - 4} {RCY}H{TRUNK_X - 8}Q{TRUNK_X} {RCY} {TRUNK_X} {RCY + 8}V{H + 14}", VI, 9, n=1)
    s += clamp(TRUNK_X, 270)
    # telemetry pod
    s += panel(PX, PY, PW, PH, CY)
    s += plug(PX, PY + 62, "r", TEAL, short=True) + plug(PX, PY + 186, "r", VI, short=True) + plug(FEED, pb, "u", EM)
    t, _ = ctab(PX + 12, PY - 17, "GITHUB TELEMETRY", "@IsaiahAnson", 12.5, 29)
    s += t
    lx = PX + 20
    s += seq(lx, PY + 40, [("REPOS:", INK), ("19 PUBLIC", EM), ("//", MUTED), ("COMMITS:", INK), ("ACTIVE", EM)], 10.5)
    weeks = K.CONTRIB
    for wi, week in enumerate(weeks):
        for di, n in enumerate(week):
            col = "#13232d" if n == 0 else "#0f5a43" if n <= 5 else "#1a8a63" if n <= 30 else "#27c48d" if n <= 100 else "#7dffd0"
            cls = f' class="breathe" style="animation-delay:-{(wi * 7 + di) % 9 * 0.4:.1f}s"' if n > 100 else ""
            s += f'<rect{cls} x="{lx + wi * 6.5:.1f}" y="{PY + 50 + di * 6.5:.1f}" width="5.2" height="5.2" rx="1.1" fill="{col}"/>'
    sx0, sx1, sy0, sy1 = lx + 138, lx + 196, PY + 54, PY + 93      # sparkline: contributions per week, log scale
    tot = [math.log1p(sum(wk)) for wk in weeks]
    pts = [(sx0 + i * (sx1 - sx0) / (len(tot) - 1), sy1 - v / max(tot) * (sy1 - sy0)) for i, v in enumerate(tot)]
    dsp = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    s += (f'<path d="M{sx0} {sy1 + 1.5}H{sx1}" stroke="{EM}" stroke-opacity=".3"/>'
          f'<path d="{dsp}" fill="none" stroke="{EM}" stroke-width="1.5" stroke-linejoin="round" filter="url(#soft)"/>')
    s += seq(lx, PY + 108, [("2,717", EM), ("CONTRIBUTIONS // LAST YEAR", SOFT)], 9)
    s += (f'<circle cx="{lx + 5.5}" cy="{PY + 124.5}" r="5.5" fill="{EM}"/>'
          f'<path d="M{lx + 2.8} {PY + 124.5}l2 2l3.4-3.9" fill="none" stroke="#062414" stroke-width="1.6" stroke-linecap="round"/>')
    s += seq(lx + 16, PY + 128.5, [("CI/CD WORKFLOWS:", INK), ("PASSING", EM)], 10.5)
    cxp = lx
    for name in ("AssetManagement: OK", "DatabaseBuddy: OK"):
        cw = tw(name, 8.2, 400, 0, "m") + 12
        s += (f'<rect x="{cxp:.1f}" y="{PY + 136}" width="{cw:.0f}" height="15" rx="7.5" fill="#0b151c" stroke="#5e7483"/>'
              + T(cxp + 6, PY + 146.6, name, 8.2, SOFT, 400, font="m"))
        cxp += cw + 6
    s += f'<path d="M{lx} {PY + 161}H{PX + PW - 20}" stroke="{CY}" stroke-opacity=".25"/>'
    s += T(lx, PY + 176, "VERIFIED GITHUB ACHIEVEMENTS", 9.5, INK, 700, ls=0.8)
    for i, (name, col, g_) in enumerate((("PULL SHARK", CY, K.A_SHARK), ("PAIR EXTRAORDINAIRE", AMBER, K.A_PAIR),
                                         ("YOLO", VIT, K.A_YOLO), ("QUICKDRAW", "#f2c94c", K.A_QUICK))):
        bx, byy = lx + 24 + i * 72, PY + 192
        hexp = " ".join(f"{bx + 11 * math.cos(math.radians(60 * k - 90)):.1f},{byy + 11 * math.sin(math.radians(60 * k - 90)):.1f}" for k in range(6))
        s += (f'<polygon points="{hexp}" fill="#0b151c" stroke="{col}" stroke-width="1.5" filter="url(#soft)"/>'
              f'<g transform="translate({bx} {byy}) scale(.8)" fill="none" stroke="{col}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{g_}</g>')
        for j, line in enumerate(wrap(name, 7.4, 60, 700, wd=80)[:2]):
            s += T(bx, byy + 20 + j * 8.4, line, 7.4, col, 700, "middle", 0.4, wd=80)
    s += T(lx, PY + PH - 14.5, f"SNAPSHOT {SNAP} // FIGURES READ FROM GITHUB", 7.6, MUTED, 400, None, 0.5, "m")
    # octocat in a target reticle
    hx, hy = PX + PW - 58, PY + 84
    s += (f'<circle cx="{hx}" cy="{hy}" r="38" fill="#0a2227" fill-opacity=".6" stroke="{TEAL}" stroke-opacity=".5"/>'
          f'<circle class="dash" cx="{hx}" cy="{hy}" r="43" fill="none" stroke="{CY}" stroke-opacity=".55" stroke-dasharray="2 12"/>'
          f'<path d="M{hx - 48} {hy}h10M{hx + 38} {hy}h10M{hx} {hy - 48}v10M{hx} {hy + 38}v10" stroke="{CY}" stroke-width="1.4"/>'
          f'<g class="glowp" transform="translate({hx - 30} {hy - 30}) scale(3.75)" filter="url(#soft)">'
          f'<path d="{K.OCTO}" fill="{CY}" fill-opacity=".16" stroke="#8df3ff" stroke-width=".28" fill-rule="evenodd"/></g>')
    for kk in range(8):
        s += f'<path d="M{hx - 30} {hy - 26 + kk * 7.5}H{hx + 30}" stroke="#04070a" stroke-opacity=".3"/>'
    # name, subtitle, two status slots
    s += P(x0, by, "ISAIAH ANSON", size, "url(#gTitle)", 700, ls=1.6, wd=88, extra=' filter="url(#glow)" opacity=".75"')[0]
    s += P(x0 + 1.2, by + 2.2, "ISAIAH ANSON", size, "#061016", 700, ls=1.6, wd=88, extra=' opacity=".7"')[0]
    s += title + f'<rect x="{te - 5:.1f}" y="{ty - 13:.1f}" width="11" height="26" rx="2.5" fill="url(#gBrassC)" stroke="{EDGE}"/>'
    s += (f'<clipPath id="tclip">{title}</clipPath><g clip-path="url(#tclip)">'
          f'<rect x="{x0}" y="{by - size * .74:.0f}" width="{twid:.0f}" height="{size * .2:.0f}" fill="#fff" opacity=".16"/>'
          f'<rect class="shine" x="{x0 - 110}" y="{by - size:.0f}" width="110" height="{size * 1.2:.0f}" fill="url(#gSheen)"/></g>')
    sub = "MENTAL_OPS // BIO-SYSTEMS INTEGRATION"
    ss = 20.0
    for _ in range(4):
        ss *= colw / P(x0, 0, sub, ss, "#fff", 700, ls=0.5, wd=86)[1]
    s += P(x0 + 1, by + 30, sub, ss, "url(#gSub)", 700, ls=0.5, wd=86, extra=' filter="url(#soft)" opacity=".6"')[0]
    s += P(x0 + 1, by + 30, sub, ss, "#d9ccff", 700, ls=0.5, wd=86)[0]
    s += T(x0 + 2, by + 47, "ENDPOINT · MAC · MDM SUPPORT // TIER 2/3", 9.2, MUTED, 400, font="m", ls=1)
    txt = "ACTIVE // OPEN TO TIER 2 & ENDPOINT ROLES"
    fs = fit(txt, colw - 46, 14, 700, 0.5)
    pw, py1 = tw(txt, fs, 700, 0.5) + 44, by + 60
    pw1 = pw
    s += (f'<rect x="{x0}" y="{py1}" width="{pw:.0f}" height="32" rx="8" fill="none" stroke="{EM}" stroke-opacity=".7" stroke-width="4" filter="url(#glow)"/>'
          f'<rect x="{x0}" y="{py1}" width="{pw:.0f}" height="32" rx="8" fill="#0c2b1b" stroke="{EM}" stroke-width="1.5"/>'
          f'<rect x="{x0 + 2}" y="{py1 + 2}" width="{pw - 4:.0f}" height="11" rx="5.5" fill="#fff" opacity=".06"/>'
          f'<circle cx="{x0 + 17}" cy="{py1 + 16}" r="7.5" fill="{EM}" opacity=".25"/>'
          f'<circle class="breathe" cx="{x0 + 17}" cy="{py1 + 16}" r="5" fill="{EM}"/>')
    s += T(x0 + 31, py1 + 16 + fs * .35, txt, fs, "#8dffbe", 700, ls=0.5)
    txt = "LOC: WASHINGTON, D.C. // DEPT: FEDERAL IT SUPPORT (DOE · TREASURY)"
    fs = fit(txt, colw - 40, 12, 600, 0.3)
    pw, py2 = tw(txt, fs, 600, 0.3) + 38, py1 + 42
    s += (f'<rect x="{x0}" y="{py2}" width="{pw:.0f}" height="28" rx="7" fill="#151d27" stroke="#66737f" stroke-width="1.2"/>'
          f'<path d="M{x0 + 7} {py2 + 1.5}H{x0 + pw - 7:.0f}" stroke="#fff" stroke-opacity=".18"/>'
          f'<path d="M{x0 + 15} {py2 + 7}a5.4 5.4 0 0 1 5.4 5.4c0 3.9-5.4 9.2-5.4 9.2s-5.4-5.3-5.4-9.2a5.4 5.4 0 0 1 5.4-5.4z" fill="{VI}"/>'
          f'<circle cx="{x0 + 15}" cy="{py2 + 12.4}" r="2" fill="#151d27"/>')
    s += T(x0 + 27, py2 + 14 + fs * .35, txt, fs, "#e4ecf1", 600, ls=0.3)
    # brass bus bar from the status slots toward the radar
    bxr, bye = x0 + pw1 + 3, py1 + 16
    bxe = RCX - math.sqrt(HR * HR - (bye - RCY) ** 2) - 1
    s += (f'<rect x="{bxr:.1f}" y="{bye - 3.5}" width="{bxe - bxr:.1f}" height="7" rx="2" fill="url(#gBrass)" stroke="{EDGE}"/>'
          f'<rect x="{bxr - 2:.1f}" y="{bye - 7.5}" width="6" height="15" rx="2" fill="url(#gBrassC)" stroke="{EDGE}"/>'
          f'<rect x="{bxe - 5:.1f}" y="{bye - 7.5}" width="6" height="15" rx="2" fill="url(#gBrassC)" stroke="{EDGE}"/>'
          f'<circle class="breathe" cx="{(bxr + bxe) / 2:.1f}" cy="{bye}" r="1.8" fill="{EM}"/>')
    s += radar(RCX, RCY, RR) + plug(jx, jy, 214 - 270, CY, short=True) + plug(RCX + HR, RCY, "l", VI, short=True)
    return out(0, W, H, s, "Isaiah Anson. MENTAL_OPS, bio-systems integration. Endpoint, Mac and MDM support, Tier 2/3. Active: open to "
               "Tier 2 and endpoint roles. Washington, D.C. area, federal IT support since 2022 (DOE, Treasury). GitHub telemetry "
               f"for @IsaiahAnson, snapshot {SNAP}: 19 public repositories, 2,717 contributions in the last year, CI passing on "
               "AssetManagement and DatabaseBuddy, achievements Pull Shark, Pair Extraordinaire, YOLO and Quickdraw.")


# ------------------------------------------------------------------ module row
def row_base(i):
    """What the three module slices share: the plate, its seams, and the couplers that bridge the slice joints."""
    x0, H = i * 320, MH_ROW
    s = edges(H, x0, 320)
    s += seam(f"M0 {H - 12}H{W}", ((16, H - 12), (325, H - 12), (635, H - 12), (930, H - 12)))
    s += seam(f"M325 0V{H}") + seam(f"M635 0V{H}")
    s += coupler(MXS[0] + MWD, MY + 150, MXS[1] - MXS[0] - MWD, CY, "r") + coupler(MXS[1] + MWD, MY + 150, MXS[2] - MXS[1] - MWD, AMBER, "r")
    return s


K_PAD = '<rect x="-11" y="-15" width="22" height="30" rx="3"/><path d="M-3 11H3"/>'


def key(x, y, acc, glyph_, label, w=46, h=60):
    s = (f'<rect x="{x}" y="{y + 4}" width="{w}" height="{h}" rx="9" fill="#000" opacity=".5"/>'
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="url(#gKey)" stroke="#a9c7d8" stroke-opacity=".7" stroke-width="1.1"/>'
         f'<rect x="{x + 4}" y="{y + 3.5}" width="{w - 8}" height="{h - 23}" rx="6.5" fill="url(#gKeyTop)" stroke="#d9f1ff" stroke-opacity=".35"/>'
         f'<path d="M{x + 10} {y + 5.6}H{x + w - 10}" stroke="#fff" stroke-opacity=".5" stroke-linecap="round"/>'
         f'<path d="M{x + 11} {y + h - 2.6}H{x + w - 11}" stroke="{acc}" stroke-width="2" stroke-linecap="round" filter="url(#soft)"/>')
    s += (f'<g transform="translate({x + w / 2},{y + 22}) scale(.64)" fill="none" stroke="#f4fbff" stroke-width="2.6" stroke-linecap="round" '
          f'stroke-linejoin="round" filter="url(#soft)">{glyph_}</g>')
    return s + T(x + w / 2, y + h - 8.5, label, 8.8, "#f4fbff", 700, "middle", 0.2, wd=80)


def mod_endpoint():
    mx, top, pb = MXS[0], MY, MY + MHT
    ix = mx + 20
    s = wire(f"M{FEED} -14V{top - 18}", EM, 9, n=1, speed=60) + wire(f"M{LX} {pb + 4}V{MH_ROW + 14}", TEAL, 9, n=1, speed=60)
    s += panel(mx, top, MWD, MHT, CY) + plug(FEED, top, "d", EM) + plug(LX, pb, "u", TEAL)
    s += ctab(mx + 12, top - 19, "01", "ENDPOINT & MDM SUPPORT", 12)[0]
    s += T(ix, top + 44, "APPLE · WINDOWS · IDENTITY // TIER 2/3", 8.6, MUTED, 400, None, 0.6, "m")
    ky, ty = top + 58, top + 214
    keys = [(K.K_MAC, "macOS", TEAL), (K_PAD, "iPad", TEAL), (K.K_CLOUD, "Intune", CY), (K.K_DIAMOND, "Entra ID", VIT), (K.K_LOCK, "BitLocker", CY)]
    for i, (_, _, acc) in enumerate(keys):       # PCB traces from each key down into the terminal bar
        kx, xt = ix + i * 51.5 + 23, mx + MWD / 2 + (i - 2) * 10
        if i == 2:
            d = f"M{kx} {ky + 60}V{ty}"
        else:
            sg = 1 if i < 2 else -1
            yb = top + 142 + abs(i - 2) * 16
            d = (f"M{kx} {ky + 60}V{yb - 8}Q{kx} {yb} {kx + 8 * sg} {yb}H{xt - 8 * sg}Q{xt} {yb} {xt} {yb + 8}V{ty}")
        s += trace(d, acc)
    for i, (glyph_, label, acc) in enumerate(keys):
        s += key(ix + i * 51.5, ky, acc, glyph_, label)
    for i in range(5):
        s += brass(mx + MWD / 2 + (i - 2) * 10 - 2.5, ty - 5, 5, 6)
    s += (f'<rect x="{ix}" y="{ty}" width="{MWD - 40}" height="30" rx="6" fill="#04080b" stroke="#33434f" stroke-width="1.2"/>'
          f'<rect x="{ix}" y="{ty}" width="{MWD - 40}" height="30" rx="6" fill="none" stroke="{CY}" stroke-opacity=".35" stroke-width="3" filter="url(#soft)"/>')
    line = "> ABM zero-touch -> Intune -> Entra ID"
    fs = fit(line, MWD - 66, 10.5, 400, 0, "m")
    lw = tw(line, fs, 400, 0, "m")
    s += T(ix + 11, ty + 19.5, line, fs, "#57e39a", 400, font="m")
    s += f'<rect class="cover" x="{ix + 11 + fs * 1.1:.1f}" y="{ty + 5}" width="{lw - fs:.0f}" height="20" fill="#04080b"/>'
    s += f'<g class="caret"><rect class="blink" x="{ix + 11 + lw + 5:.0f}" y="{ty + 8}" width="6" height="14" fill="#57e39a"/></g>'
    css = f"@keyframes caret{{from{{transform:translateX(-{lw - fs:.0f}px)}}55%,to{{transform:translateX(0)}}}}"
    alt = ("01 // Endpoint and MDM support: macOS, iPad, Intune, Entra ID, BitLocker. Apple Business Manager zero-touch "
           "enrollment into Intune with Entra ID sign-in. The full list is in the plain-text version below.")
    return s, alt, css


def mod_tools():
    mx, top = MXS[1], MY
    ix, iw = mx + 20, MWD - 40
    s = panel(mx, top, MWD, MHT, TEAL)
    s += ctab(mx + 12, top - 19, "02", "AI & IT TOOLS", 12)[0]
    x = ix
    cur = (ix, top + 50)
    for k, name in enumerate(("AssetManagement", "AgenticHQ", "DatabaseBuddy")):       # file tabs
        label = f"[{name}]"
        lw = tw(label, 8, 400, 0, "m") + 9
        if k == 0:
            s += (f'<rect x="{x:.1f}" y="{top + 38}" width="{lw:.0f}" height="20" rx="5" fill="#0a151d" stroke="{CY}" stroke-width="1.2"/>'
                  f'<rect x="{x:.1f}" y="{top + 38}" width="{lw:.0f}" height="20" rx="5" fill="none" stroke="{CY}" stroke-opacity=".5" stroke-width="3" filter="url(#soft)"/>')
            cur = (x + lw - 5, top + 53)
        else:
            s += f'<rect x="{x:.1f}" y="{top + 38}" width="{lw:.0f}" height="20" rx="5" fill="#0a151d" stroke="#5e7483"/>'
        s += T(x + 4.5, top + 51, label, 8, CY if k == 0 else SOFT, 400, font="m")
        x += lw + 4
    s += f'<rect x="{ix + iw - 22}" y="{top + 38}" width="22" height="20" rx="5" fill="#0a151d" stroke="#5e7483"/>' + T(ix + iw - 11, top + 51.5, "<>", 9, SOFT, 400, "middle", font="m")
    sy, sh = top + 66, 184
    s += (f'<rect x="{ix - 4}" y="{sy}" width="{iw + 8}" height="{sh}" rx="7" fill="#050b11" fill-opacity=".9" stroke="#33434f" stroke-width="1.2"/>'
          f'<path d="M{ix + 2} {sy + 1.4}H{ix + iw - 2}" stroke="#fff" stroke-opacity=".08"/>')
    s += T(ix + 4, sy + 17, "AssetManagement", 10.5, TEAL, 700, ls=0.2) + T(ix + 4 + tw("AssetManagement ", 10.5, 700, 0.2), sy + 17, "// IT ASSET CUSTODY DASHBOARD", 8.4, INK, 700, ls=0.3)

    def box(bx, by, bw, bh, label):
        return (f'<rect x="{bx:.1f}" y="{by}" width="{bw:.1f}" height="{bh}" rx="5" fill="#07111a" stroke="{TEAL}" stroke-opacity=".4"/>'
                + T(bx + 6, by + 12.5, label, 8, "#e4eef4", 600, wd=88))
    lw_, aw = 166, 80                   # left column and audit column widths
    ax = ix + iw - aw
    bw2 = (lw_ - 6) / 2
    y1 = sy + 26
    s += box(ix, y1, bw2, 54, "Custody Inventory")
    star = "M0 -6L1.8 -1.9L6 -1.9L2.6 1L3.9 5.5L0 2.8L-3.9 5.5L-2.6 1L-6 -1.9L-1.8 -1.9Z"
    s += f'<path d="{star}" transform="translate({ix + 16} {y1 + 29})" fill="none" stroke="#9fb4c1" stroke-width="1.2" stroke-linejoin="round"/>'
    for j, bh in enumerate((6, 10, 8, 12)):
        s += f'<rect x="{ix + 33 + j * 4.5:.1f}" y="{y1 + 35 - bh}" width="3" height="{bh}" rx="1" fill="{CY}"/>'
    s += f'<circle cx="{ix + 64}" cy="{y1 + 29}" r="6" fill="none" stroke="{TEAL}" stroke-width="2.4" stroke-dasharray="26 38" transform="rotate(-90 {ix + 64} {y1 + 29})"/>'
    for j, f in enumerate((.5, .8, .65)):
        s += (f'<rect x="{ix + 8 + j * 24}" y="{y1 + 44}" width="18" height="3" rx="1.5" fill="#1d3440"/>'
              f'<rect x="{ix + 8 + j * 24}" y="{y1 + 44}" width="{18 * f:.0f}" height="3" rx="1.5" fill="{CY}"/>')
    bx2 = ix + bw2 + 6
    s += box(bx2, y1, bw2, 54, "Approvals Workflow")
    for j in range(2):
        yy = y1 + 27 + j * 14
        s += (f'<path d="M{bx2 + 8:.1f} {yy}l3 3l5-6.5" fill="none" stroke="{EM}" stroke-width="1.8" stroke-linecap="round"/>'
              f'<rect x="{bx2 + 22:.1f}" y="{yy - 2.5}" width="{bw2 - 32 - j * 16:.1f}" height="3.5" rx="1.7" fill="#6d8797"/>')
    y2 = y1 + 60
    s += box(ix, y2, lw_, sh - 26 - 60 - 8, "Next.js + PostgreSQL")
    s += (f'<circle cx="{ix + 13}" cy="{y2 + 31}" r="6.5" fill="#0b151c" stroke="#e4eef4" stroke-width="1"/>' + T(ix + 13, y2 + 34, "N", 7.5, "#e4eef4", 700, "middle")
          + f'<g transform="translate({ix + 31} {y2 + 31})" fill="none" stroke="#9fb4c1" stroke-width="1.2"><ellipse cy="-4" rx="5.5" ry="2.2"/>'
            '<path d="M-5.5 -4V4c0 1.2 2.5 2.2 5.5 2.2s5.5-1 5.5-2.2V-4M-5.5 0c0 1.2 2.5 2.2 5.5 2.2s5.5-1 5.5-2.2"/></g>')
    wv = "M0 0h6l3 -6l4 11l4 -9l3 4h8l3 -5l4 8l3 -3h8"
    s += f'<path class="glowp" d="{wv}" transform="translate({ix + 44} {y2 + 32})" fill="none" stroke="{TEAL}" stroke-width="1.6" stroke-linejoin="round" filter="url(#soft)"/>'
    s += (f'<path d="M{ix + 10} {y2 + 52}a4 4 0 1 1 1.2 2.8M{ix + 10} {y2 + 57.5}v-3.2h3.2" fill="none" stroke="{EM}" stroke-width="1.3" stroke-linecap="round"/>'
          + T(ix + 21, y2 + 56.5, "CI: real-database tests", 7.6, SOFT, 400, font="m"))
    s += T(ix + 8, y2 + 76, "runs on demo data", 7.6, MUTED, 400, font="m")
    gx, gy, gr = ix + lw_ - 30, y2 + 34, 14       # radial gauge
    c = 2 * math.pi * gr
    s += (f'<circle cx="{gx}" cy="{gy}" r="{gr}" fill="none" stroke="#1d3440" stroke-width="6"/>'
          f'<circle class="glowp" cx="{gx}" cy="{gy}" r="{gr}" fill="none" stroke="{TEAL}" stroke-width="6" stroke-dasharray="{c * .72:.1f} {c:.1f}" '
          f'transform="rotate(-90 {gx} {gy})" filter="url(#soft)"/>')
    s += box(ax, y1, aw, sh - 34, "Audit Log")
    for j, col in enumerate((EM, EM, RED, EM, EM, EM, EM)):
        yy = y1 + 26 + j * 17.5
        s += (f'<rect x="{ax + 7}" y="{yy - 3.5:.1f}" width="6" height="7.5" rx="1.2" fill="none" stroke="#9fb4c1" stroke-width="1"/>'
              f'<rect x="{ax + 19}" y="{yy - 1.5:.1f}" width="{30 - (j * 7) % 11}" height="3.5" rx="1.7" fill="#6d8797"/>'
              f'<rect x="{ax + aw - 22}" y="{yy - 1.5:.1f}" width="15" height="3.5" rx="1.7" fill="{col}"/>')
    s += f'<path d="M0 0V12L3.2 9.2L5.4 14L7.6 13L5.4 8.2H9.6Z" transform="translate({cur[0]:.1f} {cur[1]})" fill="#fff" stroke="#05070a" stroke-width=".9" stroke-linejoin="round"/>'
    s += screw(mx + MWD - 16, top + 16, 3)
    alt = ("02 // AI and IT tools. AssetManagement, an IT asset custody dashboard: custody inventory, approvals workflow and audit "
           "log, built with Next.js and PostgreSQL and tested against a real database in CI. Also AgenticHQ, DatabaseBuddy and "
           "SecondNature, listed in the plain-text version below.")
    return s, alt, ""


def photo(x, y, w, h, inner, rot=0.0, tape=True):
    """A taped print on the journal page; `inner` is drawn in a w x h window."""
    s = (f'<g transform="rotate({rot} {x + w / 2} {y + h / 2})"><rect x="{x - 1.5}" y="{y - 1}" width="{w + 6}" height="{h + 6}" fill="#000" opacity=".22"/>'
         f'<rect x="{x - 3}" y="{y - 3}" width="{w + 6}" height="{h + 6}" fill="#f8f3e6" stroke="#b9a988" stroke-width=".8"/>'
         f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="#0a1218"/>{inner}</svg>')
    if tape:
        s += (f'<rect x="{x + w - 12}" y="{y - 5}" width="18" height="6" fill="#e0cf8c" opacity=".85" transform="rotate(24 {x + w - 3} {y - 2})"/>'
              f'<rect x="{x - 6}" y="{y + h - 1}" width="18" height="6" fill="#e0cf8c" opacity=".85" transform="rotate(24 {x + 3} {y + h + 2})"/>')
    return s + "</g>"


def mod_mods():
    mx, top, pb = MXS[2], MY, MY + MHT
    s = wire(f"M{TRUNK_X} -14V{MH_ROW + 14}", VI, 9, n=1) + clamp(TRUNK_X, top + 60) + clamp(TRUNK_X, pb - 30)
    s += wire(f"M{RX} {pb + 4}V{MH_ROW + 14}", AMBER, 9, n=1, speed=60)
    # riveted metal tray
    s += (f'<rect x="{mx - 1}" y="{top + 4}" width="{MWD + 2}" height="{MHT}" rx="12" fill="#000" opacity=".5"/>'
          f'<rect x="{mx}" y="{top}" width="{MWD}" height="{MHT}" rx="12" fill="url(#gSteel)" stroke="#05070a" stroke-width="1.5"/>'
          f'<path d="M{mx + 12} {top + 1.6}H{mx + MWD - 12}" stroke="#fff" stroke-opacity=".3"/>'
          f'<rect x="{mx + 6}" y="{top + 6}" width="{MWD - 12}" height="{MHT - 12}" rx="8" fill="#0d1218" stroke="#3d4855"/>'
          f'<rect x="{mx + 6}" y="{top + 6}" width="{MWD - 12}" height="{MHT - 12}" rx="8" fill="url(#gBrushed)"/>')
    for sx_, sy_ in ((mx + 16, top + 16), (mx + MWD - 16, top + 16), (mx + 16, pb - 16), (mx + MWD - 16, pb - 16)):
        s += rivet(sx_, sy_, 4)
    s += K.bracket(mx, top, MWD, MHT, 12) + plug(RX, pb, "u", AMBER)
    s += glowspot(mx + MWD / 2, top + 150, 150, 120, "A")
    # the open journal
    bx0, bx1, by0, by1 = mx + 14, mx + MWD - 14, top + 46, top + 256
    mid = (bx0 + bx1) / 2
    s += (f'<rect x="{bx0 + 2}" y="{by0 + 5}" width="{bx1 - bx0}" height="{by1 - by0}" rx="8" fill="#000" opacity=".45"/>'
          f'<rect x="{bx0}" y="{by0}" width="{bx1 - bx0}" height="{by1 - by0}" rx="8" fill="url(#gLeather)" stroke="#170f08" stroke-width="1.5"/>'
          f'<rect x="{bx0 + 4}" y="{by0 + 4}" width="{bx1 - bx0 - 8}" height="{by1 - by0 - 8}" rx="6" fill="none" stroke="#b08e60" stroke-opacity=".55" stroke-dasharray="5 4"/>')
    pl0, pr1, py0, py1 = bx0 + 7, bx1 - 7, by0 + 7, by1 - 7
    s += (f'<rect x="{pl0}" y="{py0 + 3}" width="{pr1 - pl0}" height="{py1 - py0}" fill="#b9a67c"/>'
          f'<path d="M{pl0} {py0}H{mid - 1}V{py1}H{pl0}Z" fill="url(#gPaper)"/><path d="M{mid + 1} {py0}H{pr1}V{py1}H{mid + 1}Z" fill="url(#gPaper)"/>'
          f'<rect x="{mid - 26}" y="{py0}" width="25" height="{py1 - py0}" fill="url(#gSpineL)"/><rect x="{mid + 1}" y="{py0}" width="25" height="{py1 - py0}" fill="url(#gSpineR)"/>'
          f'<path d="M{pl0} {py0 + .5}H{pr1}" stroke="#fff" stroke-opacity=".5"/>')
    ink, ink2 = "#2b1d0f", "#4d3b24"
    lx0, rx0, pwid = pl0 + 9, mid + 12, 104
    # left page: Grain Rot, R.E.P.O.
    s += T(lx0, py0 + 16, "Grain Rot", 12, ink, 400, font="g")
    art = ('<ellipse cx="26" cy="48" rx="26" ry="4" fill="#2a7a52"/>' + shroom(24, 47, 1.05, AMBER, 0) + shroom(42, 47, .6, TEAL, 1.3) + shroom(9, 47, .5, EM, 2.2)
           + f'<path d="M57 0H63L61.5 50H58.5Z" fill="{AMBER}" opacity=".7" filter="url(#glow)"/><ellipse cx="60" cy="47" rx="7" ry="2.4" fill="#ffe89a"/>'
           + "".join(f'<rect x="70" y="{7 + j * 7}" width="28" height="3.6" rx="1.8" fill="#1d2b33"/><rect x="70" y="{7 + j * 7}" width="{(20, 26, 13)[j]}" height="3.6" rx="1.8" fill="{(RED, EM, EM)[j]}"/>' for j in range(3))
           + f'<circle cx="86" cy="38" r="10.5" fill="#061317" stroke="{EM}"/><circle cx="86" cy="38" r="5.5" fill="none" stroke="{EM}" stroke-opacity=".6"/>'
             f'<path d="M86 38L94 31" stroke="{EM}" stroke-width="1.6" filter="url(#soft)"/><circle cx="90" cy="41" r="1.8" fill="{RED}"/><circle cx="81" cy="34" r="1.5" fill="{EM}"/>')
    s += photo(lx0 + 1, py0 + 26, pwid - 2, 48, art, -1.5)
    for j, line in enumerate(wrap("RotVitals, radar minimap, loot beams + 2 more", 8, pwid, 400, "g")[:2]):
        s += T(lx0, py0 + 88 + j * 9.5, line, 8, ink2, 400, font="g")
    s += T(lx0, py0 + 116, "R.E.P.O.", 11.5, ink, 700, ls=0.6)
    grid = "".join(f'<path d="M{g * 14 - 4} 0L{g * 14 - 18} 46" stroke="{CY}" stroke-opacity=".22"/>' for g in range(1, 10))
    grid += "".join(f'<path d="M0 {6 + g * 10}H102" stroke="{CY}" stroke-opacity=".22"/>' for g in range(4))
    trail = [(12, 33), (28, 24), (42, 29), (58, 18), (74, 22), (90, 11)]
    art = (grid + f'<path d="M{" L".join(f"{x} {y}" for x, y in trail)}" fill="none" stroke="{AMBER}" stroke-width="2.2" stroke-dasharray="1 5.5" stroke-linecap="round"/>'
           + f'<circle cx="12" cy="33" r="4" fill="{RED}" filter="url(#soft)"/><circle cx="58" cy="18" r="2.6" fill="{EM}"/><circle cx="90" cy="11" r="4" fill="{CY}" filter="url(#soft)"/>')
    s += photo(lx0 + 1, py0 + 124, pwid - 2, 42, art, 1.2)
    for j, line in enumerate(wrap("Pathfinder trails, blacklist, performance kit", 8, pwid, 400, "g")[:2]):
        s += T(lx0, py0 + 179 + j * 9.5, line, 8, ink2, 400, font="g")
    # right page: Risk of Rain 2, Supreme Commander, the tally
    s += T(rx0, py0 + 16, "Risk of Rain 2", 12, ink, 400, font="g")
    cells = ""
    for r_ in range(4):
        for c_ in range(6):
            hot = r_ == 2 and 1 <= c_ <= 4
            cells += (f'<rect x="{46 + c_ * 9}" y="{6 + r_ * 9.5}" width="7" height="7" rx="1.2" fill="{EM if hot else VI}" '
                      f'opacity="{1 if hot else (.25 + ((r_ * 5 + c_ * 3) % 4) * .12):.2f}"' + (' class="breathe"' if hot else "") + "/>")
    art = f'<g transform="translate(24 25) scale(.8)">{K.g_shield()}</g>' + cells
    s += photo(rx0 + 1, py0 + 26, pwid - 2, 48, art, 1.5)
    for j, line in enumerate(wrap("CompatShield: in-memory patches for game updates", 8, pwid, 400, "g")[:2]):
        s += T(rx0, py0 + 88 + j * 9.5, line, 8, ink2, 400, font="g")
    s += photo(rx0 + 3, py0 + 113, 42, 38, f'<g transform="translate(21 19) scale(.74)">{K.g_grid()}</g>', -5, tape=False)
    s += T(rx0, py0 + 170, "FA-Remaster", 8, ink2, 400, font="g") + T(rx0, py0 + 180, "Supreme Commander", 8, ink2, 400, font="g")
    nx, ny = rx0 + 55, py0 + 108
    s += (f'<g transform="rotate(3 {nx + 25} {ny + 27})"><rect x="{nx + 1.5}" y="{ny + 2}" width="50" height="54" fill="#000" opacity=".2"/>'
          f'<rect x="{nx}" y="{ny}" width="50" height="54" fill="#f3e7a6" stroke="#c9b767" stroke-width=".8"/>'
          f'<rect x="{nx + 15}" y="{ny - 5}" width="23" height="9" fill="#e0cf8c" opacity=".9"/>'
          + T(nx + 6, ny + 18, "Released:", 8.4, ink, 400, font="g") + T(nx + 6, ny + 32, "9 mods", 9.4, ink, 400, font="g")
          + T(nx + 6, ny + 46, "46K+ dl", 9.4, "#7a3a10", 400, font="g") + "</g>")
    for ry_ in (py0 + 34, py0 + 100, py0 + 166):        # binder rings
        s += (f'<circle cx="{mid - 9}" cy="{ry_}" r="2.6" fill="#2a1d12"/><circle cx="{mid + 9}" cy="{ry_}" r="2.6" fill="#2a1d12"/>'
              f'<ellipse cx="{mid}" cy="{ry_}" rx="10" ry="4" fill="none" stroke="#3d2c0d" stroke-width="4"/>'
              f'<ellipse cx="{mid}" cy="{ry_}" rx="10" ry="4" fill="none" stroke="url(#gBrass)" stroke-width="2.4"/>')
    s += (f'<g transform="translate({bx1 - 2} {top + 150})"><rect x="-9" y="-11" width="14" height="22" rx="2" fill="url(#gBrassC)" stroke="{EDGE}"/>'
          f'<path d="M5 -7h6a7 7 0 0 1 0 14h-6" fill="none" stroke="url(#gBrass)" stroke-width="2.2"/></g>')
    for i in range(5):
        s += (f'<circle class="float" style="animation-delay:-{i * 1.7:.1f}s" cx="{mx + 40 + i * 52}" cy="{top + 34 - (i % 2) * 6}" '
              f'r="{1.3 + (i % 3) * .4:.1f}" fill="{(EM, AMBER, TEAL, VIT, EM)[i]}" opacity=".8"/>')
    t, tabw = ctab(mx + 12, top - 19, "03", "MENTALIZE GAME MODS", 12)
    s += t
    # brass ribbon hanging off the tray's top right corner
    rx_, ry0, rh = mx + 12 + tabw + 7, top - 25, 31
    rw = TRUNK_X - 5 - rx_
    d = f"M{rx_:.1f} {ry0}H{rx_ + rw:.1f}L{rx_ + rw - 8:.1f} {ry0 + rh / 2}L{rx_ + rw:.1f} {ry0 + rh}H{rx_:.1f}L{rx_ + 8:.1f} {ry0 + rh / 2}Z"
    l1, l2 = "THUNDERSTORE RELEASES", "46K+ DOWNLOADS"
    f1, f2 = fit(l1, rw - 34, 7.6, 700, 0.6, floor=5.5), fit(l2, rw - 34, 13, 700, 0.5)
    s += (f'<g transform="rotate(-3 {rx_ + rw / 2:.1f} {ry0 + rh / 2})"><path d="{d}" fill="#000" opacity=".5" transform="translate(0 3)"/>'
          f'<path d="{d}" fill="url(#gBrass)" stroke="{EDGE}" stroke-width="1.3"/><path d="M{rx_ + 11:.1f} {ry0 + 2.6}H{rx_ + rw - 11:.1f}" stroke="#fff" stroke-opacity=".55"/>'
          + T(rx_ + rw / 2, ry0 + 11.5, l1, f1, "#2c1e06", 700, "middle", 0.6)
          + T(rx_ + rw / 2, ry0 + 25.5, l2, f2, "#1d1304", 700, "middle", 0.5) + "</g>")
    alt = ("03 // Mentalize game mods. Thunderstore releases: over 46,000 downloads across 9 mods as of December 2026. Grain Rot: "
           "RotVitals, RotRadarMinimap, CoinBeams, RotScaling, RotDurability. R.E.P.O.: REPOPathfinder, REPOBlacklist, "
           "REPOPerformanceKit. Risk of Rain 2: CompatShield, in-memory patching. Supreme Commander: FA-Remaster.")
    return s, alt, ""


# ------------------------------------------------------------------ profiler rack
def rack():
    """The rack face from build_readme.now_building, drawn at its own coordinates (top edge y = 64)."""
    PL, PR, ry, rh = K.PL, K.PR, 64, 180
    rb = ry + rh
    s = (f'<rect x="{PL - 1}" y="{ry + 5}" width="{PR - PL + 2}" height="{rh}" rx="10" fill="#000" opacity=".55"/>'
         f'<rect x="{PL}" y="{ry}" width="{PR - PL}" height="{rh}" rx="10" fill="url(#gSteel)" stroke="#05070a" stroke-width="1.5"/>'
         f'<rect x="{PL + 5}" y="{ry + 5}" width="{PR - PL - 10}" height="{rh - 10}" rx="6" fill="#141a21" stroke="#3d4855"/>'
         f'<rect x="{PL + 5}" y="{ry + 5}" width="{PR - PL - 10}" height="{rh - 10}" rx="6" fill="url(#gBrushed)"/>'
         f'<path d="M{PL + 12} {ry + 1.8}H{PR - 12}" stroke="#fff" stroke-opacity=".3"/>')
    for x in (PL + 12, PR - 24):
        s += f'<rect x="{x}" y="{ry + 44}" width="12" height="92" rx="6" fill="url(#gBrassH)" stroke="#3d2c0d"/>'
    for sx, sy in ((PL + 18, ry + 22), (PR - 18, ry + 22), (PL + 18, rb - 22), (PR - 18, rb - 22)):
        s += rivet(sx, sy, 4.6)
    # brushed plate with three knurled knobs, toggles and indicator pips
    s += ('<rect x="76" y="84" width="176" height="140" rx="6" fill="#1a212a" stroke="#05070a"/><rect x="76" y="84" width="176" height="140" rx="6" fill="url(#gBrushed)"/>'
          '<path d="M82 85.5H246" stroke="#fff" stroke-opacity=".2"/>')
    s += knob(116, 126, 22, -60) + knob(186, 126, 18, -130)
    s += '<rect x="230" y="92" width="14" height="124" rx="4" fill="#07090c" stroke="#39434f"/>' + brass(226, 118, 22, 12)
    s += '<rect x="88" y="172" width="124" height="6" rx="3" fill="#07090c" stroke="#39434f"/>' + brass(118, 167, 12, 16)
    s += knob(150, 206, 9, -40)
    for tx_, up in ((100, True), (122, False)):           # toggle switches
        ex_, ey_ = tx_ + (3 if up else -3), 198 if up else 213
        s += (f'<circle cx="{tx_}" cy="206" r="6.5" fill="#090c10" stroke="#39434f"/>'
              f'<path d="M{tx_} 206L{ex_} {ey_}" stroke="#c0903e" stroke-width="4" stroke-linecap="round"/>'
              f'<circle cx="{ex_}" cy="{ey_}" r="2.6" fill="#f6df9a" stroke="{EDGE}" stroke-width=".7"/>')
    for i, col in enumerate((EM, EM, AMBER, "#33404c")):  # LED pips
        cls = 'class="breathe" ' if i < 3 else ""
        s += (f'<circle cx="{178 + i * 11}" cy="206" r="4.5" fill="{col}" opacity=".22"/>'
              f'<circle {cls}style="animation-delay:-{i * .9}s" cx="{178 + i * 11}" cy="206" r="2.5" fill="{col}"/>')
    # CRT scope
    s += ('<clipPath id="scope"><rect x="270" y="94" width="232" height="120" rx="16"/></clipPath>'
          '<rect x="262" y="86" width="248" height="136" rx="12" fill="#0a0d11" stroke="#465160" stroke-width="2"/>'
          '<rect x="270" y="94" width="232" height="120" rx="16" fill="#03140f" stroke="#1f5645"/><g clip-path="url(#scope)">')
    for i in range(1, 8):
        s += f'<path d="M{270 + i * 30} 94V214" stroke="{EM}" stroke-opacity=".14"/>'
    for i in range(1, 4):
        s += f'<path d="M270 {94 + i * 30}H502" stroke="{EM}" stroke-opacity=".14"/>'
    beat = [(0, 0), (18, 0), (24, -7), (30, 0), (36, 0), (40, 9), (46, -40), (52, 24), (57, 0), (66, 0), (72, -10), (80, 0)]
    pts = [(270 + p * 80 + x, 156 + y) for p in range(4) for x, y in beat]
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    s += ('<ellipse cx="386" cy="156" rx="120" ry="52" fill="url(#gGlowG)"/>'
          f'<path class="scroll" d="{d}" fill="none" stroke="#4dffc6" stroke-width="2.4" stroke-linejoin="round" filter="url(#glow)"/>'
          '<path d="M276 100Q386 92 496 100" fill="none" stroke="#fff" stroke-opacity=".1" stroke-width="6"/></g>')
    # frame-time graph
    s += ('<rect x="524" y="86" width="356" height="136" rx="8" fill="#06080b" stroke="#465160" stroke-width="2"/>'
          '<path d="M568 98V210H870" fill="none" stroke="#39434f"/>')
    for gy in (126, 154, 182):
        s += f'<path d="M568 {gy}H870" stroke="#39434f" stroke-opacity=".4" stroke-dasharray="2 4"/>'
    s += T(561, 106, "60 FPS", 10, MUTED, 400, "end", font="m") + T(561, 206, "20 FPS", 10, MUTED, 400, "end", font="m")
    rnd = random.Random(5)
    line = []
    for i in range(51):
        x = 570 + i * 6
        y = 192 + rnd.uniform(-7, 5)
        if i in (8, 30, 41):
            y -= rnd.uniform(22, 34)
        if i == 18:
            y = 108
        if i in (17, 19):
            y = 164
        line.append((x, y))
    d = "M" + " L".join(f"{x} {y:.1f}" for x, y in line)
    s += (f'<path d="{d} L870 210 L570 210Z" fill="{OR}" opacity=".13"/>'
          f'<path d="{d}" fill="none" stroke="{OR}" stroke-width="2.2" stroke-linejoin="round" filter="url(#glow)"/>'
          f'<path d="{d}" fill="none" stroke="#ffd0b0" stroke-width=".8" stroke-linejoin="round"/>'
          f'<circle class="breathe" cx="678" cy="108" r="4.5" fill="{RED}" filter="url(#soft)"/>'
          f'<path d="M684 108H708" stroke="{RED}"/>'
          f'<circle class="ping" cx="678" cy="108" r="6" fill="none" stroke="{RED}" stroke-width="1.5" opacity="0"/>'
          '<path class="sweepx" d="M571 99V209" stroke="#ffd0b8" stroke-opacity=".55" stroke-width="1.4"/>')
    s += T(714, 112, "SPIKE DETECTED: +14.2ms", 13, "#ff7a4a", 700, ls=0.3)
    s += T(714, 129, "GC · MEMORY HOOK //", 12, SOFT, 600, ls=0.4) + T(714, 145, "DIAGNOSING RoR2 LAG", 12, SOFT, 600, ls=0.4)
    s += (f'<path d="M858 172L870 194H846Z" fill="#2a1a05" stroke="{AMBER}" stroke-width="1.6" stroke-linejoin="round" filter="url(#soft)"/>'
          f'<path d="M858 180V187M858 190V190.6" stroke="{AMBER}" stroke-width="1.8" stroke-linecap="round"/>')
    return s


def profiler():
    H = PH_ROW
    s = edges(H) + seam("M0 30H76", ((16, 30),)) + seam(f"M884 {H - 40}H{W}", ((944, H - 40),))
    s += seam(f"M{RL - 22:.0f} 0V{H}") + seam(f"M{RRT + 22:.0f} 0V{H}")
    # cables: module 01 and a spare feed into the left side, module 03 and the radar trunk into the right, three out to the buttons
    s += wire(f"M{LX} -14V{RMID - 30:.0f}Q{LX} {RMID - 14:.0f} {LX + 16} {RMID - 14:.0f}H{RL - 3:.0f}", TEAL, 9, n=1, speed=60)
    s += wire(f"M-14 {RMID + 26:.0f}H{RL - 3:.0f}", EM, 9, n=1, speed=60)
    s += wire(f"M{RX} -14V{RMID - 30:.0f}Q{RX} {RMID - 14:.0f} {RX - 16} {RMID - 14:.0f}H{RRT + 3:.0f}", AMBER, 9, n=1, speed=60)
    s += wire(f"M{TRUNK_X} -14V{RMID + 10:.0f}Q{TRUNK_X} {RMID + 26:.0f} {TRUNK_X - 16} {RMID + 26:.0f}H{RRT + 3:.0f}", VI, 9, n=1, speed=60)
    for x, col in zip(BX, (CY, AMBER, VI)):
        s += wire(f"M{x} {RB + 4:.0f}V{H + 14}", col, n=0)
    s += clamp(LX, 26) + clamp(RX, 26)
    # ventilation hump
    s += (f'<path d="M640 {RY + 1}L650 {RY - 13}H790L800 {RY + 1}Z" fill="url(#gSteel)" stroke="#05070a" stroke-width="1.4"/>'
          + "".join(f'<rect x="{662 + i * 12}" y="{RY - 9}" width="5" height="7" rx="1.5" fill="#04060a" stroke="#3d4855" stroke-width=".7"/>' for i in range(10)))
    s += f'<g transform="translate(480 {RY}) scale({RS}) translate(-480 -64)">{rack()}</g>'
    s += plug(RL, RMID - 14, "r", TEAL, short=True) + plug(RL, RMID + 26, "r", EM, short=True)
    s += plug(RRT, RMID - 14, "l", AMBER, short=True) + plug(RRT, RMID + 26, "l", VI, short=True)
    for x, col in zip(BX, (CY, AMBER, VI)):
        s += plug(x, RB, "u", col)
    s += ctab(RL + 14, RY - 22, "NOW BUILDING", "LAGLENS // RoR2 PROFILER", 14, 32)[0]
    s += T(332, RB + 17, "ILLUSTRATIVE ANIMATION", 9.5, MUTED, 400, "middle", 1.2, "m")
    s += T(628, RB + 17, "NOT LIVE TELEMETRY", 9.5, MUTED, 400, "middle", 1.2, "m")
    return out(0, W, H, s, "Now building: LagLens, a Risk of Rain 2 profiler for frame-time diagnostics, diagnosing frame drops "
               "and garbage-collection spikes. Illustrative animation, not live telemetry.")


# ------------------------------------------------------------------ assemble
MODULES = (("mod-endpoint", mod_endpoint, K.LINKEDIN), ("mod-tools", mod_tools, K.GH + "AssetManagement"),
           ("mod-mods", mod_mods, "https://thunderstore.io"))


def build(preview=None, avatar=None):
    shutil.rmtree(K.HUD, ignore_errors=True)
    os.makedirs(K.HUD)
    files = {"header": header()}
    for i, (name, fn, _) in enumerate(MODULES):
        base = row_base(i)
        body, alt, css = fn()
        files[name] = out(i * 320, 320, MH_ROW, base + body, alt, css)
    files["profiler"] = profiler()
    files["btn-linkedin"] = K.button(0, "LINKEDIN", "CONNECT", CY, K.B_LINK)
    files["btn-thunderstore"] = K.button(1, "THUNDERSTORE", "MOD RELEASES", AMBER, K.B_BOX)
    files["btn-repos"] = K.button(2, "GITHUB", "ALL REPOSITORIES", VIT, K.B_REPO)
    for name, text in files.items():
        with open(os.path.join(K.HUD, name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def img(name, width="100%"):
        return f'<img src="{K.REL}{name}.svg" width="{width}" align="top" alt="{K.alt_of(files[name])}" />'

    def row(pairs, widths):
        return "".join(f'<a href="{href}">{img(name, wd)}</a>' for (name, href), wd in zip(pairs, widths))

    L = ["<!-- One board, cut into SVG slices in assets/hud and drawn by tools/build_board.py. Keep each row on one line",
         "     with no spaces between its images. The text lives in each image's alt and in the block at the bottom. -->",
         '<p align="center">', img("header"),
         row([(n, href) for n, _, href in MODULES], ["33.333%"] * 3),
         img("profiler"),
         row([("btn-linkedin", K.LINKEDIN), ("btn-thunderstore", "https://thunderstore.io"),
              ("btn-repos", "https://github.com/IsaiahAnson?tab=repositories")],
             [f"{int(w / W * 100000) / 1000}%" for w in BW]),
         "</p>", "", "<details>", "<summary>Plain-text version</summary>", "",
         "**Isaiah Anson** · Endpoint, Mac & MDM Support (Tier 2/3) · Washington, D.C. area · federal IT specialist since 2022 · "
         f"open to Tier 2 and endpoint roles · [LinkedIn]({K.LINKEDIN})", "",
         f"GitHub snapshot {SNAP}: 19 public repositories · 2,717 contributions in the last year · CI passing on AssetManagement and "
         "DatabaseBuddy · achievements: Pull Shark, Pair Extraordinaire, YOLO, Quickdraw", "",
         "**01 // Endpoint & MDM support**", "",
         "- Apple & mobile: macOS, iPhone & iPad in Microsoft Intune, Apple Business Manager (ABM), zero-touch automated enrollment",
         "- Windows fleet: Windows 10/11, SCCM, Group Policy, BitLocker encryption, VDI & thin clients",
         "- Identity & Microsoft 365: Entra ID, Active Directory, MFA, Conditional Access, smart-card PIV/CAC sign-in, M365 accounts & licensing",
         "", "**02 // AI & IT tools**", ""]
    L += [f"- [{p[0]}]({K.GH}{p[0]}) ({p[2]}): {p[5]}" for p in K.PROJECTS]
    L += ["", "**03 // Mentalize game mods** (released on [Thunderstore](https://thunderstore.io); over 46,000 downloads across 9 mods as of December 2026)", ""]
    L += [f"- [{m[0]}]({K.GH}{m[0]}) · {m[2][2]} · {m[3]}: {m[1]}" for m in K.MODS]
    L += ["", "**Now building:** LagLens, a Risk of Rain 2 frame-time profiler.", "", "</details>", ""]
    readme = "\n".join(L)
    with open(os.path.join(K.ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(readme)
    total = sum(len(t.encode()) for t in files.values())
    big = max(files, key=lambda n: len(files[n]))
    print(f"{len(files)} slices, {total / 1024:.0f} KB in all (largest {big} {len(files[big]) / 1024:.0f} KB); README {len(readme)} chars")
    if not preview:
        return
    body = readme.split("-->", 1)[1].split("</p>")[0] + "</p>"
    plain = ('<details><summary>Plain-text version</summary><p class="note">Collapsed on the page. Holds the same content as '
             'selectable text with links, for search and screen readers.</p></details>')
    page = K.PAGE.replace("@@AVATAR@@", K.avatar_uri(avatar)).replace("@@README@@", body + plain)
    for name, text in files.items():
        uri = "data:image/svg+xml;base64," + base64.b64encode(text.encode()).decode()
        page = page.replace(f'src="{K.REL}{name}.svg"', f'src="{uri}"')
    with open(preview, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"preview {len(page) / 1024:.0f} KB at {preview}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Draws the profile README as a landscape hardware board.")
    ap.add_argument("--preview", metavar="FILE", help="also write a one-file preview page here")
    ap.add_argument("--avatar", metavar="FILE", help="profile picture for the preview page (needs Pillow)")
    args = ap.parse_args()
    build(args.preview, args.avatar)
