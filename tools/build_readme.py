"""Draws the profile README as one continuous board: the SVG slices in assets/hud and README.md itself.

    python tools/build_readme.py
    python tools/build_readme.py --preview preview.html --avatar picture.jpg

Needs fontTools (pip install fonttools) and the Windows fonts Bahnschrift, Consolas and Georgia Italic.
--preview also writes a one-file page that shows the README as it looks on the profile, dark and light;
--avatar puts a profile picture on that page and needs Pillow.

The slices share one carbon-plate background and stack with no gaps, so cables run from panel to panel across
image edges. All lettering is drawn as outlines, so it looks the same on every device. The figures on the board
are facts read from GitHub and from Thunderstore's package-metrics API on the snapshot date the board shows
(2026-12-10: nine mods, 46,221 downloads). They are typed in below, so update them when you redraw. The one
exception is the frame-time readout under "Now building", which the board labels as an illustration.
"""
import argparse
import base64
import html
import math
import os
import random
import re
import shutil
import zlib

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # this file lives in tools/
HUD = os.path.join(ROOT, "assets", "hud")
REL = "assets/hud/"
FONTDIR = "C:/Windows/Fonts"

TEAL, CYAN, PURPLE, GREEN, AMBER, RED = "#2ee6c5", "#5fd4ff", "#b08cff", "#3ddc84", "#f2b450", "#ff5c4d"
INK, SOFT, MUTED = "#f2f7fa", "#cfdbe3", "#8fa3b0"
W, GLX, GRX, PL, PR, XA, XB = 960, 20, 940, 44, 916, 424, 536   # board, trunk cables, panel edges, twin feed cables
BW = (328, 304, 328)   # widths of the three footer slices (multiples of 8, so the carbon weave lines up)
BX = (184, 480, 776)   # centre of each footer button, where its cable lands
GAP = 88               # distance from one module's bottom edge to the next module's top edge

# ------------------------------------------------------------------ lettering as outlines
_tt, _faces = {}, {}
USED = {}      # glyphs the current image uses: (face id, glyph name) -> (element id, path data)
SPR = [0]      # cable counter of the current image
CLIP = [0]     # clip-path counter of the current image


def face(font="s", w=600, wd=84):
    key = (font, w, wd) if font == "s" else (font, w >= 650)
    if key not in _faces:
        if font == "s":
            fn, loc = "bahnschrift.ttf", {"wght": max(300, min(700, w)), "wdth": wd}
        elif font == "m":
            fn, loc = ("consolab.ttf" if w >= 650 else "consola.ttf"), None
        else:
            fn, loc = "georgiai.ttf", None
        if fn not in _tt:
            _tt[fn] = TTFont(os.path.join(FONTDIR, fn))
        tt = _tt[fn]
        gs = tt.getGlyphSet(location=loc) if loc else tt.getGlyphSet()
        _faces[key] = dict(gs=gs, cmap=tt.getBestCmap(), upm=tt["head"].unitsPerEm, cache={}, id=len(_faces))
    return _faces[key]


def _ntos(v):
    return str(round(v))


def glyph(F, ch):
    g = F["cmap"].get(ord(ch)) or F["cmap"][ord("-")]
    if g not in F["cache"]:
        pen = SVGPathPen(F["gs"], ntos=_ntos)
        F["gs"][g].draw(pen)
        F["cache"][g] = (pen.getCommands(), F["gs"][g].width)
    return g, F["cache"][g]


def tw(s, size, w=600, ls=0.0, font="s", wd=84):
    F = face(font, w, wd)
    return sum(glyph(F, ch)[1][1] for ch in s) * size / F["upm"] + ls * max(len(s) - 1, 0)


def wrap(s, size, maxw, w=600, font="s", wd=84, balance=False):
    """Word-wrap to maxw. balance=True evens the line lengths out, so no line ends up as a lone word."""
    def greedy(limit):
        lines, cur = [], ""
        for word in s.split():
            trial = (cur + " " + word).strip()
            if cur and tw(trial, size, w, 0, font, wd) > limit:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        return lines + [cur]
    lines = greedy(maxw)
    if balance and len(lines) > 1:
        lo, hi = maxw * .4, maxw
        for _ in range(14):
            mid = (lo + hi) / 2
            if len(greedy(mid)) <= len(lines):
                hi = mid
            else:
                lo = mid
        lines = greedy(hi)
    return lines


def two_lines(items, size, w=600, wd=84, sep=" · "):
    """Items on two lines, split where the longer line comes out shortest."""
    best = min(range(1, len(items)), key=lambda k: max(tw(sep.join(items[:k]), size, w, 0, "s", wd),
                                                       tw(sep.join(items[k:]), size, w, 0, "s", wd)))
    return [sep.join(items[:best]), sep.join(items[best:])]


def T(x, y, s, size, fill, w=600, anchor=None, ls=0.0, font="s", op=None, extra="", wd=84):
    """Text as reused glyph outlines."""
    F = face(font, w, wd)
    k = size / F["upm"]
    adv, uses = 0.0, []
    for ch in s:
        g, (d, aw) = glyph(F, ch)
        if d:
            key = (F["id"], g)
            if key not in USED:
                USED[key] = (f"g{len(USED)}", d)
            uses.append(f'<use xlink:href="#{USED[key][0]}" x="{round(adv)}"/>')
        adv += aw + ls / k
    width = (adv - ls / k) * k
    if anchor == "end":
        x -= width
    elif anchor == "middle":
        x -= width / 2
    o = f' opacity="{op}"' if op else ""
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} -{k:.5f})" fill="{fill}"{o}{extra}>{"".join(uses)}</g>'


def P(x, y, s, size, fill, w=700, ls=0.0, wd=84, extra=""):
    """Text as one path, for gradient fills and glows. Returns (svg, width)."""
    F = face("s", w, wd)
    k = size / F["upm"]
    adv, cmds = 0.0, []
    for ch in s:
        g = F["cmap"].get(ord(ch)) or F["cmap"][ord("-")]
        pen = SVGPathPen(F["gs"], ntos=_ntos)
        F["gs"][g].draw(TransformPen(pen, (1, 0, 0, 1, adv, 0)))
        cmds.append(pen.getCommands())
        adv += F["gs"][g].width + ls / k
    return (f'<path transform="translate({x:.1f} {y:.1f}) scale({k:.5f} -{k:.5f})" d="{"".join(cmds)}" fill="{fill}"{extra}/>',
            (adv - ls / k) * k)


# ------------------------------------------------------------------ shared defs, motion, wrapper
DEFS = (
    '<linearGradient id="gTitle" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#35f0cf"/>'
    '<stop offset=".48" stop-color="#63b6ff"/><stop offset="1" stop-color="#b98cff"/></linearGradient>'
    '<linearGradient id="gSub" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#7fa8ff"/>'
    '<stop offset="1" stop-color="#b88cff"/></linearGradient>'
    '<linearGradient id="gSteel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#46525f"/>'
    '<stop offset=".12" stop-color="#262e38"/><stop offset=".9" stop-color="#151a21"/><stop offset="1" stop-color="#0a0d11"/></linearGradient>'
    '<linearGradient id="gGlass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#27465a" stop-opacity=".9"/>'
    '<stop offset=".35" stop-color="#16303f" stop-opacity=".9"/><stop offset="1" stop-color="#0b1821" stop-opacity=".95"/></linearGradient>'
    '<linearGradient id="gTab" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b4a59"/>'
    '<stop offset=".5" stop-color="#222b35"/><stop offset="1" stop-color="#161c24"/></linearGradient>'
    '<linearGradient id="gKey" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5a7f96"/>'
    '<stop offset=".5" stop-color="#2b4658"/><stop offset="1" stop-color="#152632"/></linearGradient>'
    '<linearGradient id="gKeyTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3f6278" stop-opacity=".95"/>'
    '<stop offset="1" stop-color="#1b3442" stop-opacity=".95"/></linearGradient>'
    '<linearGradient id="gBrass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6df9a"/>'
    '<stop offset=".45" stop-color="#c0903e"/><stop offset="1" stop-color="#674818"/></linearGradient>'
    '<linearGradient id="gBrassH" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#f6df9a"/>'
    '<stop offset=".45" stop-color="#c0903e"/><stop offset="1" stop-color="#674818"/></linearGradient>'
    '<linearGradient id="gBrassC" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6b4c1a"/>'
    '<stop offset=".28" stop-color="#f8e3a3"/><stop offset=".62" stop-color="#bf8f3d"/><stop offset="1" stop-color="#553a12"/></linearGradient>'
    '<linearGradient id="gBoot" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0c0f14"/>'
    '<stop offset=".3" stop-color="#3c4652"/><stop offset=".7" stop-color="#1b2028"/><stop offset="1" stop-color="#07090c"/></linearGradient>'
    '<pattern id="braid" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="#171c23"/>'
    '<path d="M-1 1L1 -1M0 5L5 0M4 6L6 4" stroke="#3b4653" stroke-width="1.1"/>'
    '<path d="M-1 4L1 6M0 0L5 5M4 -1L6 1" stroke="#07090c" stroke-width="1.1"/></pattern>'
    '<linearGradient id="gPaper" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1e6ca"/>'
    '<stop offset="1" stop-color="#e3d4b0"/></linearGradient>'
    '<linearGradient id="gSpineL" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5a4426" stop-opacity="0"/>'
    '<stop offset="1" stop-color="#5a4426" stop-opacity=".5"/></linearGradient>'
    '<linearGradient id="gSpineR" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5a4426" stop-opacity=".5"/>'
    '<stop offset="1" stop-color="#5a4426" stop-opacity="0"/></linearGradient>'
    '<linearGradient id="gLeather" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#4f3823"/>'
    '<stop offset=".5" stop-color="#3a2817"/><stop offset="1" stop-color="#4f3823"/></linearGradient>'
    '<linearGradient id="gSweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2ee6c5" stop-opacity="0"/>'
    '<stop offset="1" stop-color="#2ee6c5" stop-opacity=".6"/></linearGradient>'
    '<radialGradient id="gRadar"><stop offset="0" stop-color="#14484a"/><stop offset=".7" stop-color="#0a2227"/>'
    '<stop offset="1" stop-color="#061317"/></radialGradient>'
    '<pattern id="carbon" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#0b0e13"/>'
    '<rect width="4" height="4" fill="#161b23"/><rect x="4" y="4" width="4" height="4" fill="#161b23"/>'
    '<path d="M0 4H4M4 8H8" stroke="#1f2630"/></pattern>'
    '<filter id="glow" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="3.4" result="b"/>'
    '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    '<filter id="soft" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="1.4" result="b"/>'
    '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    '<filter id="halo" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="7"/></filter>'
    '<linearGradient id="gSheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
    '<stop offset=".5" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    '<linearGradient id="gBrushed" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".07"/>'
    '<stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset=".7" stop-color="#fff" stop-opacity=".05"/>'
    '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    '<linearGradient id="gCone" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#2ee6c5" stop-opacity=".35"/>'
    '<stop offset="1" stop-color="#2ee6c5" stop-opacity="0"/></linearGradient>'
    + "".join(f'<radialGradient id="gGlow{k}"><stop offset="0" stop-color="{c}" stop-opacity=".2"/>'
              f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
              for k, c in (("T", "#2ee6c5"), ("P", "#b08cff"), ("A", "#f2b450"), ("G", "#3ddc84")))
)

# Motion is opt-in. Sprites are hidden and every shape rests at its final state unless the viewer allows motion;
# nothing blinks faster than once a second.
CSS = (
    ".spr,.cover,.shine{display:none}"
    "@keyframes ping{from{transform:scale(.5);opacity:.9}to{transform:scale(3.2);opacity:0}}"
    "@keyframes sheen{from{transform:translateX(0)}30%,to{transform:translateX(900px)}}"
    "@keyframes type{from{transform:scaleX(1)}55%,to{transform:scaleX(0)}}"
    "@keyframes dash{to{stroke-dashoffset:-64}}"
    "@keyframes scan{from{transform:translateY(0)}to{transform:translateY(94px)}}"
    "@keyframes sweepx{from{transform:translateX(0)}to{transform:translateX(298px)}}"
    "@keyframes rise{from{transform:translateY(0);opacity:0}20%{opacity:.9}to{transform:translateY(-44px);opacity:0}}"
    "@keyframes glowp{50%{opacity:.62}}"
    "@keyframes spin{to{transform:rotate(360deg)}}"
    "@keyframes blink{50%{opacity:0}}"
    "@keyframes breathe{50%{opacity:.3}}"
    "@keyframes scroll{to{transform:translateX(-80px)}}"
    "@keyframes float{50%{transform:translateY(-9px)}}"
    "@media (prefers-reduced-motion:no-preference){"
    ".spr,.cover,.shine{display:inline}"
    ".ping{transform-box:fill-box;transform-origin:center;animation:ping 3.4s ease-out infinite}"
    ".shine{animation:sheen 9s ease-in-out infinite}"
    ".cover{transform-box:fill-box;transform-origin:right center;animation:type 11s steps(62) infinite}"
    ".caret{animation:caret 11s steps(62) infinite}"
    ".dash{animation:dash 3s linear infinite}"
    ".scan{animation:scan 3.6s ease-in-out infinite alternate}"
    ".sweepx{animation:sweepx 7s linear infinite}"
    ".rise{animation:rise 6.5s ease-in infinite}"
    ".glowp{animation:glowp 4.2s ease-in-out infinite}"
    ".sweep{animation:spin 8s linear infinite}"
    ".blink{animation:blink 1.6s steps(1) infinite}"
    ".breathe{animation:breathe 3.6s ease-in-out infinite}"
    ".scroll{animation:scroll 2.6s linear infinite}"
    ".float{animation:float 9s ease-in-out infinite}}"
)


def svg(w, h, body, title, css=""):
    glyphs = "".join(f'<path id="{gid}" d="{d}"/>' for gid, d in USED.values())
    USED.clear()
    SPR[0] = 0
    CLIP[0] = 0
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}" role="img" aria-label="{html.escape(title)}"><title>{html.escape(title, quote=False)}</title>'
            f'<defs>{DEFS}{glyphs}</defs><style>{css}{CSS}</style>{body}</svg>\n')


# ------------------------------------------------------------------ board, cables, sprites
def board(w, h, x0=0, tl=0, tr=0, bl=0, br=0, L=True, R=True, plates=(), bottom=False):
    d = (f"M{tl} 0H{w - tr}" + (f"A{tr} {tr} 0 0 1 {w} {tr}" if tr else "") + f"V{h - br}"
         + (f"A{br} {br} 0 0 1 {w - br} {h}" if br else "") + f"H{bl}" + (f"A{bl} {bl} 0 0 1 0 {h - bl}" if bl else "")
         + f"V{tl}" + (f"A{tl} {tl} 0 0 1 {tl} 0" if tl else "") + "Z")
    s = f'<path d="{d}" fill="url(#carbon)"/>'
    for (x, y, pw, ph) in plates:   # machined plates sitting on the carbon
        s += (f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" rx="5" fill="#141921" fill-opacity=".82" stroke="#05070a" stroke-width="1.5"/>'
              f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" rx="5" fill="url(#gBrushed)"/>'
              f'<path d="M{x + 5} {y + 1.5}H{x + pw - 5}" stroke="#fff" stroke-opacity=".16"/>')
        for sx, sy in ((x + 9, y + 9), (x + pw - 9, y + 9), (x + 9, y + ph - 9), (x + pw - 9, y + ph - 9)):
            s += screw(sx, sy)
    if L:
        s += f'<path d="M.75 {tl}V{h - bl}" stroke="#313c4a" stroke-width="1.5"/>'
    if R:
        s += f'<path d="M{w - .75} {tr}V{h - br}" stroke="#313c4a" stroke-width="1.5"/>'
    if tl or tr:
        s += f'<path d="M{tl} .75H{w - tr}" stroke="#313c4a" stroke-width="1.5"/>'
    if bl or br or bottom:
        s += f'<path d="M{bl} {h - .75}H{w - br}" stroke="#313c4a" stroke-width="1.5"/>'
    return s


def screw(x, y, r=3.6):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="#1b212a" stroke="#465160"/>'
            f'<path d="M{x - r * .6:.1f} {y - r * .6:.1f}L{x + r * .6:.1f} {y + r * .6:.1f}" stroke="#66717f"/>')


def _poly(d):
    """A path of absolute M L H V C Q commands as a dense polyline."""
    toks = re.findall(r"[MLHVCQ]|-?\d+\.?\d*", d)
    i, x, y, cmd, out = 0, 0.0, 0.0, "M", []

    def take(n):
        nonlocal i
        v = [float(t) for t in toks[i:i + n]]
        i += n
        return v

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
            continue
        if cmd in "ML":
            x, y = take(2)
        elif cmd == "H":
            (x,) = take(1)
        elif cmd == "V":
            (y,) = take(1)
        else:
            pts = [(x, y)] + [tuple(take(2)) for _ in range(3 if cmd == "C" else 2)]
            for j in range(1, 24):
                t = j / 24
                c = ([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3] if cmd == "C"
                     else [(1 - t) ** 2, 2 * t * (1 - t), t * t])
                out.append((sum(c[m] * pts[m][0] for m in range(len(pts))), sum(c[m] * pts[m][1] for m in range(len(pts)))))
            x, y = pts[-1]
        out.append((x, y))
    return out


def ppoints(d, step):
    """Points (x, y, angle) every `step` px along a path."""
    p, out, acc, nxt = _poly(d), [], 0.0, 0.0
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        seg = math.hypot(bx - ax, by - ay)
        while seg and nxt <= acc + seg:
            t = (nxt - acc) / seg
            out.append((ax + (bx - ax) * t, ay + (by - ay) * t, math.atan2(by - ay, bx - ax)))
            nxt += step
        acc += seg
    return out


def wavy(x, y0, y1, amp=9, period=42):
    """A vertical path that weaves around x, for a vine winding round a cable."""
    d, y, side = f"M{x} {y0}", y0, 1
    while y < y1:
        ny = min(y + period / 2, y1)
        d += f"Q{x + side * amp} {(y + ny) / 2:.0f} {x} {ny:.0f}"
        side, y = -side, ny
    return d


def vine(d, seed=1, leaf=12):
    rnd = random.Random(seed)
    s = (f'<path d="{d}" fill="none" stroke="#0b2f21" stroke-width="4.4" stroke-linecap="round"/>'
         f'<path d="{d}" fill="none" stroke="#2f9d6c" stroke-width="1.8" stroke-linecap="round"/>')
    for i, (x, y, a) in enumerate(ppoints(d, leaf)[1:-1]):
        ang = math.degrees(a) + (58 if i % 2 else -58)
        s += f'<ellipse cx="6" rx="5.6" ry="2.4" fill="#3cc487" transform="translate({x:.1f} {y:.1f}) rotate({ang:.0f})"/>'
        if rnd.random() < 0.25:
            s += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#8dffd6" opacity=".25"/>'
                  f'<circle class="breathe" style="animation-delay:-{rnd.random() * 3:.1f}s" cx="{x:.1f}" cy="{y:.1f}" r="2.1" fill="#b6ffe6"/>')
    return s


def shroom(x, y, k=1.0, col=AMBER, delay=0.0):
    """A glowing mushroom growing up from (x, y)."""
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({k})">'
            f'<ellipse cy="-16" rx="18" ry="12" fill="{col}" opacity=".4" filter="url(#halo)"/>'
            '<path d="M-2.6 0C-3 -6 -2 -10 -1.6 -13H1.6C2 -10 3 -6 2.6 0Z" fill="#ece5cc"/>'
            f'<path class="glowp" style="animation-delay:-{delay}s" d="M-12 -12C-12 -23 12 -23 12 -12C8 -10 -8 -10 -12 -12Z" fill="{col}"/>'
            '<path d="M-12 -12C-8 -10 8 -10 12 -12" fill="none" stroke="#fff" stroke-opacity=".55"/>'
            '<circle cx="-5" cy="-15.5" r="1.5" fill="#fff" opacity=".85"/><circle cx="3" cy="-17.5" r="1.2" fill="#fff" opacity=".85"/>'
            '<circle cx="7" cy="-14" r="1" fill="#fff" opacity=".85"/></g>')


def cluster(x, y, cols=(AMBER, TEAL, PURPLE), k=1.0, seed=1):
    """Three mushrooms on a tuft of moss, with spores drifting up."""
    rnd = random.Random(seed)
    s = f'<ellipse cx="{x}" cy="{y}" rx="{26 * k:.0f}" ry="{3.6 * k:.1f}" fill="#2a7a52"/>'
    for dx in (-20, -9, 6, 18):
        s += f'<path d="M{x + dx * k:.0f} {y}q{2 * k:.1f} {-6 * k:.1f} {-1 * k:.1f} {-9 * k:.1f}" fill="none" stroke="#3cc487" stroke-width="1.4" stroke-linecap="round"/>'
    s += shroom(x - 13 * k, y, 0.68 * k, cols[1], 1.3) + shroom(x + 14 * k, y, 0.55 * k, cols[2], 2.6) + shroom(x, y, k, cols[0], 0)
    for i in range(5):
        s += (f'<circle class="rise" style="animation-delay:-{i * 1.3:.1f}s" cx="{x + rnd.uniform(-22, 22) * k:.0f}" '
              f'cy="{y - rnd.uniform(18, 30) * k:.0f}" r="{rnd.uniform(1.1, 2):.1f}" fill="{rnd.choice(cols)}" opacity=".75"/>')
    return s


def glowspot(cx, cy, rx, ry, k="T"):
    """Soft coloured light on the board. Keep it inside the image so slices still join."""
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#gGlow{k})"/>'


def plen(d):
    p = _poly(d)
    return sum(math.hypot(bx - ax, by - ay) for (ax, ay), (bx, by) in zip(p, p[1:]))


def sprite(pid, col, length, phase, small=False, speed=120.0):
    """A light packet that runs the cable, fading in and out, then waits off-stage until its next lap."""
    travel = length / speed
    lap = max(travel + 0.8, 3.0)
    f = travel / lap
    if small:
        shape = f'<circle r="4.6" fill="{col}" opacity=".3"/><circle r="2.1" fill="#fff"/>'
    else:
        shape = (f'<ellipse cx="-5" rx="13" ry="6" fill="{col}" opacity=".2"/>'
                 f'<path d="M4.5 0C4.5 2.6 0 3.1 -19 0C0 -3.1 4.5 -2.6 4.5 0Z" fill="{col}"/>'
                 '<circle cx="1.2" r="1.9" fill="#fff"/>')
    begin = f"-{phase * lap:.2f}s"
    return (f'<g class="spr" opacity="0">{shape}'
            f'<animateMotion dur="{lap:.2f}s" begin="{begin}" repeatCount="indefinite" rotate="auto" '
            f'keyTimes="0;{f:.3f};1" keyPoints="0;1;1" calcMode="linear"><mpath xlink:href="#{pid}"/></animateMotion>'
            f'<animate attributeName="opacity" dur="{lap:.2f}s" begin="{begin}" repeatCount="indefinite" '
            f'values="0;1;1;0;0" keyTimes="0;{f * .14:.3f};{f * .86:.3f};{f:.3f};1"/></g>')


def wire(d, col=TEAL, w=9, n=None, speed=120.0):
    """A braided cable with a glowing filament and light packets. Ends that leave the image overshoot it by 14 px."""
    SPR[0] += 1
    pid = f"w{SPR[0]}"
    length = plen(d)
    a = f'd="{d}" fill="none"'
    s = (f'<path {a} stroke="{col}" stroke-opacity=".1" stroke-width="{w + 9}"/>'
         f'<path {a} stroke="#000" stroke-opacity=".5" stroke-width="{w + 2}" transform="translate(2 3)"/>'
         f'<path {a} stroke="#05070a" stroke-width="{w + 2.4}"/>'
         f'<path id="{pid}" {a} stroke="url(#braid)" stroke-width="{w}"/>'
         f'<path {a} stroke="#c3d0dc" stroke-opacity=".13" stroke-width="{w * .46:.1f}"/>'
         f'<path {a} stroke="{col}" stroke-opacity=".3" stroke-width="3.6"/>'
         f'<path {a} stroke="{col}" stroke-opacity=".95" stroke-width="1.2"/>')
    n = max(1, round(length / 300)) if n is None else n
    rnd = random.Random(zlib.crc32(d.encode()) & 0xFFFF)
    base = rnd.random()
    for k in range(n):
        s += sprite(pid, col, length, (base + k / n) % 1, speed=speed)
    return s


def trace(d, col=CYAN, n=1):
    """A thin glowing circuit trace with a small packet."""
    SPR[0] += 1
    pid = f"w{SPR[0]}"
    length = plen(d)
    s = (f'<path d="{d}" fill="none" stroke="{col}" stroke-opacity=".25" stroke-width="5"/>'
         f'<path id="{pid}" d="{d}" fill="none" stroke="{col}" stroke-width="1.6" stroke-linejoin="round"/>')
    rnd = random.Random(zlib.crc32(d.encode()) & 0xFFFF)
    base = rnd.random()
    for k in range(n):
        s += sprite(pid, col, length, (base + k / n) % 1, small=True, speed=90.0)
    return s


EDGE = "#3d2c0d"   # outline of every brass part
_TURN = {"d": "", "u": " scale(1 -1)", "r": " rotate(-90) scale(-1 1)", "l": " rotate(90)"}


def _at(x, y, o):
    """Group drawn as if the cable arrives from above and the panel edge is the line y = 0."""
    return f'<g transform="translate({x:.1f} {y:.1f}){_TURN[o] if isinstance(o, str) else f" rotate({o:.1f})"}">'


def plug(x, y, o, col=AMBER, short=False):
    """Connector where a cable meets an edge at (x, y): rubber boot, brass barrel with a status band, flange.
    o says where the cable comes from: d = above, u = below, r = the left, l = the right, or an angle in degrees.
    short=True draws a 10 px gland for tight spots; the full plug is 24 px long."""
    if short:
        body = (f'<rect x="-7.5" y="-10" width="15" height="6.5" rx="1.5" fill="url(#gBrassC)" stroke="{EDGE}"/>'
                f'<rect x="-6.5" y="-8.2" width="13" height="1.6" rx=".8" fill="{col}"/>'
                f'<rect x="-10.5" y="-4.5" width="21" height="5.5" rx="1.8" fill="url(#gBrassC)" stroke="{EDGE}"/>')
    else:
        body = ('<path d="M-5.6 -24L-7.6 -15.5H7.6L5.6 -24Z" fill="url(#gBoot)" stroke="#05070a"/>'
                '<path d="M-6 -21.6H6M-6.7 -18.6H6.7" stroke="#05070a" stroke-opacity=".75"/>'
                f'<rect x="-8" y="-16" width="16" height="11.5" rx="2" fill="url(#gBrassC)" stroke="{EDGE}"/>'
                '<rect x="-8" y="-12.6" width="16" height="3.6" fill="#07090c"/>'
                f'<rect x="-7" y="-11.9" width="14" height="2.2" rx="1.1" fill="{col}"/>'
                f'<rect x="-11" y="-5" width="22" height="6" rx="2" fill="url(#gBrassC)" stroke="{EDGE}"/>'
                '<path d="M-9 -3.3H9" stroke="#fff" stroke-opacity=".3"/>')
    return _at(x, y, o) + body + "</g>"


def coupler(x, y, length, col=CYAN, o="d"):
    """Rigid brass link with a status light, from the edge at (x, y) across a gap of `length` (o: d = down, r = right)."""
    turn = "" if o == "d" else " rotate(-90) scale(-1 1)"
    if length >= 28:
        light = (f'<rect x="-3.4" y="8.5" width="6.8" height="{length - 17}" rx="3.4" fill="#07090c" stroke="{EDGE}"/>'
                 f'<rect class="breathe" x="-1.7" y="10.5" width="3.4" height="{length - 21}" rx="1.7" fill="{col}"/>')
    else:
        light = (f'<circle cy="{length / 2}" r="3.6" fill="#07090c" stroke="{EDGE}"/>'
                 f'<circle class="breathe" cy="{length / 2}" r="1.9" fill="{col}"/>')
    return (f'<g transform="translate({x} {y}){turn}">'
            f'<rect x="-8" y="3" width="16" height="{length - 6}" fill="url(#gBrassC)" stroke="{EDGE}"/>{light}'
            f'<rect x="-11" y="-1" width="22" height="6" rx="2" fill="url(#gBrassC)" stroke="{EDGE}"/>'
            f'<rect x="-11" y="{length - 5}" width="22" height="6" rx="2" fill="url(#gBrassC)" stroke="{EDGE}"/></g>')


def tee(x, y, edge, col=TEAL):
    """Brass T-fitting on the trunk cable at (x, y) with a rigid branch to the panel edge at x = edge."""
    d = 1 if edge > x else -1
    x0, x1 = sorted((x + 9 * d, edge - 3 * d))
    return (f'<rect x="{x0}" y="{y - 6}" width="{x1 - x0}" height="12" fill="url(#gBrass)" stroke="{EDGE}"/>'
            f'<rect x="{edge - (4.5 if d > 0 else 1)}" y="{y - 10.5}" width="5.5" height="21" rx="1.8" fill="url(#gBrass)" stroke="{EDGE}"/>'
            f'<rect x="{x - 9.5}" y="{y - 13}" width="19" height="26" rx="3" fill="url(#gBrassC)" stroke="{EDGE}"/>'
            f'<circle cx="{x}" cy="{y}" r="5.2" fill="#07090c" stroke="{EDGE}"/>'
            f'<circle class="breathe" cx="{x}" cy="{y}" r="2.8" fill="{col}"/>')


def clamp(x, y):
    """Saddle clamp that pins a trunk cable to the board."""
    return (f'<rect x="{x - 13}" y="{y - 4}" width="26" height="8" rx="2" fill="url(#gBrass)" stroke="{EDGE}"/>'
            f'<rect x="{x - 7.5}" y="{y - 5.5}" width="15" height="11" rx="3" fill="url(#gBrassC)" stroke="{EDGE}"/>'
            f'<circle cx="{x - 10.2}" cy="{y}" r="1.2" fill="{EDGE}"/><circle cx="{x + 10.2}" cy="{y}" r="1.2" fill="{EDGE}"/>')


TRUNK = 11   # width of the two gutter cables; feeds are 9


def gutters(h, left=True, right=True, x0=0, clamps=()):
    s = ""
    if left:
        s += wire(f"M{GLX - x0} -14V{h + 14}", TEAL, TRUNK)
    if right:
        s += wire(f"M{GRX - x0} -14V{h + 14}", PURPLE, TRUNK)
    for y in clamps:
        if left:
            s += clamp(GLX - x0, y)
        if right:
            s += clamp(GRX - x0, y)
    return s


# ------------------------------------------------------------------ glass panels, tabs
def panel(x, y, w, h, acc=CYAN, r=14, clamps=True):
    s = (f'<rect x="{x - 1}" y="{y + 4}" width="{w + 2}" height="{h}" rx="{r}" fill="#000" opacity=".5"/>'
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="url(#gSteel)" stroke="#05070a" stroke-width="1.5"/>'
         f'<path d="M{x + r} {y + 1.6}H{x + w - r}" stroke="#fff" stroke-opacity=".3"/>'
         f'<rect x="{x + 5}" y="{y + 5}" width="{w - 10}" height="{h - 10}" rx="{r - 4}" fill="#04070a"/>'
         f'<rect x="{x + 7}" y="{y + 7}" width="{w - 14}" height="{h - 14}" rx="{r - 5}" fill="url(#gGlass)" stroke="{acc}" stroke-opacity=".6" stroke-width="1.2"/>'
         f'<rect x="{x + 9}" y="{y + 9}" width="{w - 18}" height="{min(26, h / 3):.0f}" rx="{r - 7}" fill="#fff" opacity=".05"/>'
         f'<path d="M{x + 30} {y + h - 8}H{x + w - 30}" stroke="{acc}" stroke-width="9" stroke-opacity=".5" stroke-linecap="round" filter="url(#halo)"/>'
         f'<path d="M{x + 24} {y + h - 8}H{x + w - 24}" stroke="{acc}" stroke-width="2.6" stroke-linecap="round"/>'
         f'<path d="M{x + 40} {y + h - 8}H{x + w - 40}" stroke="#fff" stroke-opacity=".75" stroke-width="1"/>')
    CLIP[0] += 1
    cid = f"c{CLIP[0]}"
    s += (f'<clipPath id="{cid}"><rect x="{x + 7}" y="{y + 7}" width="{w - 14}" height="{h - 14}" rx="{r - 5}"/></clipPath>'
          f'<g clip-path="url(#{cid})" fill="#fff"><path d="M{x + w * .58:.0f} {y}h{w * .09:.0f}l{-h * .55:.0f} {h}h{-w * .09:.0f}Z" opacity=".035"/>'
          f'<path d="M{x + w * .71:.0f} {y}h{w * .025:.0f}l{-h * .55:.0f} {h}h{-w * .025:.0f}Z" opacity=".05"/></g>')
    if clamps:
        s += bracket(x, y, w, h, r)
    return s


def bracket(x, y, w, h, r=14, leg=9):
    """Brass brackets hugging a panel's four corners."""
    ds = (f"M{x} {y + r + leg}V{y + r}A{r} {r} 0 0 1 {x + r} {y}H{x + r + leg}",
          f"M{x + w - r - leg} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + r + leg}",
          f"M{x + w} {y + h - r - leg}V{y + h - r}A{r} {r} 0 0 1 {x + w - r} {y + h}H{x + w - r - leg}",
          f"M{x + r + leg} {y + h}H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + h - r - leg}")
    s = ""
    for d in ds:
        s += (f'<path d="{d}" fill="none" stroke="#2e2009" stroke-width="6" stroke-linecap="round"/>'
              f'<path d="{d}" fill="none" stroke="url(#gBrass)" stroke-width="4.2" stroke-linecap="round"/>'
              f'<path d="{d}" fill="none" stroke="#fff3c4" stroke-opacity=".5" stroke-width="1.1" stroke-linecap="round"/>')
    k = r * (1 - math.sqrt(.5))
    for px, py in ((x + k, y + k), (x + w - k, y + k), (x + w - k, y + h - k), (x + k, y + h - k)):
        s += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="1.4" fill="#2e2009"/>'
    return s


def tab(x, y, num, text, size=21, h=40):
    wtxt = tw(f"{num} // ", size, 700, 0.5) + tw(text, size, 700, 0.5)
    w = wtxt + 34
    s = (f'<rect x="{x}" y="{y + 3}" width="{w:.0f}" height="{h}" rx="8" fill="#000" opacity=".5"/>'
         f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" rx="8" fill="url(#gTab)" stroke="#8795a3" stroke-width="1.4"/>'
         f'<path d="M{x + 8} {y + 1.8}H{x + w - 8:.0f}" stroke="#fff" stroke-opacity=".45"/>'
         f'<rect x="{x + 3}" y="{y + 3}" width="{w - 6:.0f}" height="{h - 6}" rx="6" fill="none" stroke="#000" stroke-opacity=".45"/>')
    base = y + h / 2 + size * 0.35
    s += T(x + 17, base, f"{num} //", size, CYAN, 700, ls=0.5)
    s += T(x + 17 + tw(f"{num} // ", size, 700, 0.5), base, text, size, INK, 700, ls=0.5)
    return s, w


def brass(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="url(#gBrass)" stroke="#3d2c0d"/>'


# ------------------------------------------------------------------ hero
def manifold(x, y, w, h, ports):
    """Steel junction box: the radar's cable comes in at the side, one status light sits over each outlet."""
    s = (f'<rect x="{x}" y="{y + 3}" width="{w}" height="{h}" rx="6" fill="#000" opacity=".5"/>'
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="url(#gSteel)" stroke="#05070a" stroke-width="1.5"/>'
         f'<rect x="{x + 3.5}" y="{y + 3.5}" width="{w - 7}" height="{h - 7}" rx="3.5" fill="#11161d" stroke="#3d4855"/>'
         f'<path d="M{x + 7} {y + 1.6}H{x + w - 7}" stroke="#fff" stroke-opacity=".3"/>')
    s += screw(x + 13, y + h / 2, 3) + screw(x + w - 13, y + h / 2, 3)
    for px, col in ports:
        s += (f'<circle cx="{px}" cy="{y + h / 2}" r="6.5" fill="{col}" opacity=".22"/>'
              f'<circle class="breathe" cx="{px}" cy="{y + h / 2}" r="3" fill="{col}"/>')
    return s


def hero():
    H = 408
    cx, cy, R = 786, 184, 108
    HR = R + 15                                   # radius of the radar housing
    title, twid = P(56, 152, "ISAIAH ANSON", 90, "url(#gTitle)", 700, ls=2, wd=88)
    te = 56 + twid + 10
    s = board(W, H, tl=18, tr=18, plates=((30, 16, 330, 52),))
    s += glowspot(330, 150, 340, 140, "T") + glowspot(cx, cy, 210, 190, "P")
    rnd = random.Random(11)                       # spores, kept clear of the lettering
    zones = ((640, 930, 24, 54), (600, 925, 326, 398), (40, 395, 350, 398), (908, 930, 60, 320))
    for i in range(16):
        zx0, zx1, zy0, zy1 = zones[i % 4]
        s += (f'<circle class="float" style="animation-delay:-{i * 0.7:.1f}s" cx="{rnd.uniform(zx0, zx1):.0f}" '
              f'cy="{rnd.uniform(zy0, zy1):.0f}" r="{rnd.uniform(1, 2.2):.1f}" fill="{rnd.choice([TEAL, GREEN, AMBER, PURPLE])}" opacity=".7"/>')
    # cables: both trunks start here, the name feeds the radar, and the radar feeds the bus that powers the panels below
    th = math.radians(200)
    jx, jy, ux, uy = cx + HR * math.cos(th), cy + HR * math.sin(th), -math.cos(th), -math.sin(th)
    s += wire(f"M52 41H36Q{GLX} 41 {GLX} 57V{H + 14}", TEAL, TRUNK)
    s += wire(f"M{cx + HR - 4} {cy}H{GRX - 16}Q{GRX} {cy} {GRX} {cy + 16}V{H + 14}", PURPLE, TRUNK)
    s += wire(f"M{te + 5:.0f} 121C{te + 42:.0f} 121 {jx - 36 * ux:.1f} {jy - 36 * uy:.1f} {jx + 4 * ux:.1f} {jy + 4 * uy:.1f}",
              CYAN, 7, n=1, speed=60)
    s += wire(f"M{cx} {cy + HR + 4}V353Q{cx} 369 {cx - 16} 369H{XB + 38}", AMBER)
    s += wire(f"M{XA} 388V{H + 14}", GREEN, n=0) + wire(f"M{XB} 388V{H + 14}", AMBER, n=0)
    s += clamp(GLX, 250) + clamp(GRX, 340)
    s += vine(wavy(GLX, 100, 236), 3) + vine(wavy(GLX, 264, 396), 5)
    t, tabw = tab(56, 24, "OPERATOR", "@IsaiahAnson", 15, 34)
    s += t + plug(56, 41, "r", TEAL, short=True)
    s += P(56, 152, "ISAIAH ANSON", 90, "url(#gTitle)", 700, ls=2, wd=88, extra=' filter="url(#glow)" opacity=".75"')[0]
    s += title + f'<rect x="{te - 6:.1f}" y="104" width="13" height="34" rx="2.5" fill="url(#gBrassC)" stroke="{EDGE}"/>'
    s += (f'<clipPath id="tclip">{title}</clipPath><g clip-path="url(#tclip)">'
          '<rect class="shine" x="-110" y="70" width="110" height="100" fill="url(#gSheen)"/></g>')
    s += P(58, 194, "MENTAL_OPS // BIO-SYSTEMS INTEGRATION", 27, "url(#gSub)", 700, ls=0.6, wd=86)[0]
    s += T(59, 221, "ENDPOINT · MAC · MDM SUPPORT // TIER 2/3", 13, MUTED, 400, font="m", ls=1)
    txt = "ACTIVE // OPEN TO TIER 2 & ENDPOINT ROLES"
    pw = tw(txt, 20, 700, 0.6) + 60
    s += (f'<rect x="56" y="240" width="{pw:.0f}" height="42" rx="9" fill="none" stroke="{GREEN}" stroke-opacity=".7" stroke-width="5" filter="url(#glow)"/>'
          f'<rect x="56" y="240" width="{pw:.0f}" height="42" rx="9" fill="#0c2b1b" stroke="{GREEN}" stroke-width="1.6"/>'
          f'<rect x="58" y="242" width="{pw - 4:.0f}" height="14" rx="7" fill="#fff" opacity=".06"/>'
          f'<circle cx="79" cy="261" r="9" fill="{GREEN}" opacity=".25"/>'
          f'<circle class="breathe" cx="79" cy="261" r="6.5" fill="{GREEN}"/>')
    s += T(98, 268.5, txt, 20, "#8dffbe", 700, ls=0.6)
    txt = "LOC: WASHINGTON, D.C. AREA // FEDERAL IT SUPPORT SINCE 2022 (DOE · TREASURY)"
    pw = tw(txt, 16, 600, 0.3) + 56
    s += (f'<rect x="56" y="296" width="{pw:.0f}" height="38" rx="9" fill="#151d27" stroke="#66737f" stroke-width="1.3"/>'
          f'<path d="M64 297.6H{pw + 48:.0f}" stroke="#fff" stroke-opacity=".18"/>'
          f'<path d="M77 305a7 7 0 0 1 7 7c0 5-7 12-7 12s-7-7-7-12a7 7 0 0 1 7-7z" fill="{PURPLE}"/>'
          '<circle cx="77" cy="312" r="2.6" fill="#151d27"/>')
    s += T(94, 320.5, txt, 16, "#e4ecf1", 600, ls=0.3)
    # signal bus
    s += manifold(XA - 32, 354, XB - XA + 64, 30, ((XA, GREEN), (XB, AMBER)))
    s += T(480, 372.2, "SIGNAL BUS", 9, MUTED, 400, "middle", 1, "m")
    s += plug(XB + 32, 369, "l", AMBER, short=True) + plug(XA, 384, "u", GREEN) + plug(XB, 384, "u", AMBER)
    # radar
    s += f'<g transform="translate({cx},{cy})">'
    s += (f'<circle r="{HR + 1}" fill="#000" opacity=".45" transform="translate(0 4)"/>'
          f'<circle r="{HR}" fill="url(#gSteel)" stroke="#05070a" stroke-width="1.5"/>'
          f'<circle r="{R + 8}" fill="#04070a"/>'
          f'<circle r="{R + 4}" fill="none" stroke="#7fd8d0" stroke-opacity=".45" stroke-width="5" filter="url(#soft)"/>'
          f'<circle r="{R}" fill="url(#gRadar)" stroke="#9af3e9" stroke-width="1.6"/>')
    for r in (27, 54, 81):
        s += f'<circle r="{r}" fill="none" stroke="{TEAL}" stroke-opacity=".34"/>'
    s += f'<path d="M{-R} 0H{R}M0 {-R}V{R}" stroke="{TEAL}" stroke-opacity=".3"/>'
    for i in range(48):
        a = math.radians(i * 7.5)
        r0 = R - (9 if i % 4 == 0 else 5)
        s += (f'<path d="M{r0 * math.cos(a):.1f} {r0 * math.sin(a):.1f}L{R * math.cos(a):.1f} {R * math.sin(a):.1f}" '
              f'stroke="{TEAL}" stroke-opacity=".6"/>')
    ex, ey = (R - 4) * math.cos(math.radians(-62)), (R - 4) * math.sin(math.radians(-62))
    s += (f'<g class="sweep"><g transform="rotate(-40)"><path d="M0 0L{ex:.1f} {ey:.1f}A{R - 4} {R - 4} 0 0 1 {R - 4} 0Z" '
          f'fill="url(#gSweep)"/><path d="M0 0L{R - 4} 0" stroke="#9dffee" stroke-width="2.4" filter="url(#soft)"/></g></g>')
    blips = [(-44, -52, TEAL, 5), (38, 46, TEAL, 6), (62, -18, CYAN, 4), (-58, 40, PURPLE, 4.5), (-18, 26, CYAN, 3.5),
             (70, 62, GREEN, 4), (-74, -8, TEAL, 3.5), (20, -70, PURPLE, 3.5)]
    for i, (bx, by, col, br) in enumerate(blips):
        if i in (0, 1, 3, 5):
            s += (f'<circle class="ping" style="animation-delay:-{i * 0.8}s" cx="{bx}" cy="{by}" r="{br + 4}" fill="none" '
                  f'stroke="{col}" stroke-width="1.4" opacity=".0"/>')
        s += (f'<circle cx="{bx}" cy="{by}" r="{br + 5}" fill="none" stroke="{col}" stroke-opacity=".45"/>'
              f'<circle class="breathe" style="animation-delay:-{i * 0.5}s" cx="{bx}" cy="{by}" r="{br}" fill="{col}" filter="url(#soft)"/>')
    s += (f'<path d="M-66 80L-18 26L38 46" fill="none" stroke="{PURPLE}" stroke-opacity=".6" stroke-dasharray="2 4"/>'
          '<circle r="4" fill="#d5fff8"/>'
          f'<path d="M{-R + 14} -30A{R - 10} {R - 10} 0 0 1 -30 {-R + 14}" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="7" stroke-linecap="round"/>')
    for a in (45, 135, 225, 315):
        s += (f'<g transform="rotate({a})"><rect x="{R + 6}" y="-10" width="18" height="20" rx="2" fill="url(#gBrass)" stroke="{EDGE}"/>'
              f'<circle cx="{R + 15}" cy="0" r="2" fill="{EDGE}"/></g>')
    s += "</g>" + plug(jx, jy, -70, CYAN, short=True) + plug(cx, cy + HR, "u", AMBER) + plug(cx + HR, cy, "l", PURPLE, short=True)
    return svg(W, H, s, "Isaiah Anson. MENTAL_OPS, bio-systems integration. Endpoint, Mac and MDM support, Tier 2/3. "
               "Active: open to Tier 2 and endpoint roles. Washington, D.C. area, federal IT support since 2022 (DOE, Treasury).")


# ------------------------------------------------------------------ telemetry + brief
# GitHub figures read on 2026-12-10: 19 public repos; 2,717 contributions in the last year (GraphQL contribution
# calendar, last 20 weeks below, Sunday first); CI's latest run green on AssetManagement and DatabaseBuddy;
# the four achievements shown on the profile's achievements tab.
CONTRIB = [[0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0], [0, 9, 0, 0, 0, 6, 1], [6, 7, 1, 4, 3, 0, 0], [0, 0, 0, 0, 1, 0, 18],
           [0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 9, 31, 1], [1, 0, 1, 1, 0, 0, 0],
           [0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 3, 0], [0, 0, 0, 0, 477, 251, 114], [27, 111, 14, 70, 70, 16, 11],
           [51, 115, 12, 0, 0, 8, 0], [2, 0, 0, 85, 43, 22, 1], [1, 12, 0, 0, 9, 6, 0], [0, 0, 24, 0, 0, 0, 10],
           [9, 21, 61, 48, 42, 175, 76], [322, 80, 65, 115, 23]]
OCTO = ("M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94"
        "-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07"
        "-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27"
        ".68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95"
        ".29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z")
A_SHARK = '<path d="M-7 5C-4 -2 1 -6 6 -7C4 -2 5 2 7 5Z"/>'
A_PAIR = '<circle cx="-4" cy="-2" r="3"/><circle cx="4" cy="-2" r="3"/><path d="M-8 6C-8 2 0 2 0 6M0 6C0 2 8 2 8 6"/>'
A_YOLO = '<path d="M0 -7V2M0 6V6.5"/>'
A_QUICK = '<path d="M2 -7L-4 1H0L-2 7L4 -1H0Z"/>'


def seq(x, y, parts, size, w=700, ls=0.4, font="s"):
    s = ""
    for text, col in parts:
        s += T(x, y, text, size, col, w, ls=ls, font=font)
        x += tw(text + " ", size, w, ls, font)
    return s


def brief():
    top, ph = GAP - 24, 304
    pb = top + ph
    H = pb + 24
    mid = top + ph // 2
    paras = ["IT support specialist for federal users in the D.C. area: first on the Department of Energy service desk, "
             "then on Treasury contracts handling deskside, Mac and mobile device support.",
             "Outside work I build operational tools for IT, utilities for AI coding agents, and game mods as "
             "Mentalize on Thunderstore."]
    s = board(W, H) + glowspot(384, top + 110, 150, 130, "T") + gutters(H, clamps=(mid,))
    s += wire(f"M{XA} -14V{top - 18}", GREEN, speed=60) + wire(f"M{XB} -14V{top - 18}", AMBER, speed=60)
    s += wire(f"M{XA} {pb + 4}V{H + 14}", GREEN, n=0) + wire(f"M{XB} {pb + 4}V{H + 14}", AMBER, n=0)
    s += panel(PL, top, 426, ph, CYAN) + panel(490, top, 426, ph, TEAL)
    s += plug(XA, top, "d", GREEN) + plug(XB, top, "d", AMBER) + plug(XA, pb, "u", GREEN) + plug(XB, pb, "u", AMBER)
    s += coupler(470, mid, 20, CYAN, "r")
    s += cluster(858, top, (TEAL, AMBER, GREEN), 0.95, 4)
    t, _ = tab(56, top - 22, "GITHUB TELEMETRY", "@IsaiahAnson", 15, 34)
    s += t
    # left panel: figures
    s += seq(64, top + 50, [("REPOS:", INK), ("19 PUBLIC", GREEN)], 15)
    for wi, week in enumerate(CONTRIB):
        for di, n in enumerate(week):
            col = "#13232d" if n == 0 else "#0f5a43" if n <= 5 else "#1a8a63" if n <= 30 else "#27c48d" if n <= 100 else "#7dffd0"
            cls = f' class="breathe" style="animation-delay:-{(wi * 7 + di) % 9 * 0.4:.1f}s"' if n > 100 else ""
            s += f'<rect{cls} x="{64 + wi * 10}" y="{top + 62 + di * 10}" width="8" height="8" rx="1.6" fill="{col}"/>'
    s += seq(64, top + 152, [("2,717", GREEN), ("CONTRIBUTIONS // LAST YEAR", SOFT)], 12.5)
    s += (f'<circle cx="71" cy="{top + 175}" r="7" fill="{GREEN}"/>'
          f'<path d="M67.5 {top + 175}l2.6 2.6l4.4-5" fill="none" stroke="#062414" stroke-width="2" stroke-linecap="round"/>')
    s += seq(84, top + 180, [("CI WORKFLOWS:", INK), ("PASSING", GREEN)], 14)
    cxp = 64
    for name in ("AssetManagement: OK", "DatabaseBuddy: OK"):
        cw = tw(name, 10.5, 400, 0, "m") + 14
        s += (f'<rect x="{cxp}" y="{top + 191}" width="{cw:.0f}" height="18" rx="9" fill="#0b151c" stroke="#5e7483"/>'
              + T(cxp + 7, top + 203.5, name, 10.5, SOFT, 400, font="m"))
        cxp += cw + 8
    s += f'<path d="M64 {top + 225}H450" stroke="{CYAN}" stroke-opacity=".25"/>'
    s += T(64, top + 245, "VERIFIED GITHUB ACHIEVEMENTS", 11.5, INK, 700, ls=0.8)
    badges = []
    for name, col, g_ in (("PULL SHARK", CYAN, A_SHARK), ("PAIR EXTRAORDINAIRE", AMBER, A_PAIR),
                          ("YOLO", PURPLE, A_YOLO), ("QUICKDRAW", "#f2c94c", A_QUICK)):
        lines = wrap(name, 10, 62, 700, wd=80)[:2]
        badges.append((lines, col, g_, 26 + 7 + max(tw(ln, 10, 700, 0.4, wd=80) for ln in lines)))
    gap = (386 - sum(b[3] for b in badges)) / (len(badges) - 1)   # the same space between every badge
    x, by = 64.0, top + 269
    for lines, col, g_, bwid in badges:
        bx = x + 13
        pts = " ".join(f"{bx + 14 * math.cos(math.radians(60 * k - 90)):.1f},{by + 14 * math.sin(math.radians(60 * k - 90)):.1f}" for k in range(6))
        s += (f'<polygon points="{pts}" fill="#0b151c" stroke="{col}" stroke-width="1.7" filter="url(#soft)"/>'
              f'<g transform="translate({bx:.1f} {by})" fill="none" stroke="{col}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{g_}</g>')
        for j, line in enumerate(lines):
            s += T(x + 33, by + 3.5 - (len(lines) - 1) * 5.5 + j * 11, line, 10, col, 700, ls=0.4, wd=80)
        x += bwid + gap
    # left panel: hologram
    hx, hy = 384, top + 102
    s += (f'<path d="M{hx - 34} {hy + 82}L{hx - 50} {hy + 52}H{hx + 50}L{hx + 34} {hy + 82}Z" fill="url(#gCone)"/>'
          f'<ellipse cx="{hx}" cy="{hy + 84}" rx="36" ry="7" fill="#0b151c" stroke="{TEAL}" stroke-width="1.4"/>'
          f'<ellipse cx="{hx}" cy="{hy + 84}" rx="24" ry="4" fill="{TEAL}" opacity=".5" filter="url(#soft)"/>'
          f'<ellipse class="dash" cx="{hx}" cy="{hy + 60}" rx="56" ry="11" fill="none" stroke="{TEAL}" stroke-opacity=".7" stroke-dasharray="10 6"/>'
          f'<circle cx="{hx}" cy="{hy}" r="56" fill="none" stroke="{TEAL}" stroke-opacity=".35"/>'
          f'<circle class="dash" cx="{hx}" cy="{hy}" r="62" fill="none" stroke="{CYAN}" stroke-opacity=".5" stroke-dasharray="2 14"/>'
          f'<g class="glowp" transform="translate({hx - 48} {hy - 48}) scale(6)" filter="url(#soft)">'
          f'<path d="{OCTO}" fill="{TEAL}" fill-opacity=".2" stroke="#8dffe9" stroke-width=".22" fill-rule="evenodd"/></g>')
    for k in range(12):
        s += f'<path d="M{hx - 48} {hy - 44 + k * 8}H{hx + 48}" stroke="#04070a" stroke-opacity=".35"/>'
    s += f'<path class="scan" d="M{hx - 50} {hy - 47}H{hx + 50}" stroke="#d5fff8" stroke-width="1.6" opacity=".8"/>'
    s += T(hx, top + 211, "SNAPSHOT 2026-12-10", 9.5, MUTED, 400, "middle", 0.8, "m")
    # right panel: the brief
    s += T(528, top + 52, "OPERATOR BRIEF", 11.5, TEAL, 700, font="m", ls=2)
    s += f'<path d="M512 {top + 34}V{pb - 34}" stroke="{TEAL}" stroke-width="2.4" stroke-linecap="round"/>'
    y = top + 87
    for i, p in enumerate(paras):
        for line in wrap(p, 18, 366, 500, wd=92):
            s += T(528, y, line, 18, "#e2ecf1" if i == 0 else SOFT, 500, wd=92)
            y += 26
        y += 10
    return svg(W, H, s, "GitHub telemetry for @IsaiahAnson, snapshot 2026-12-10: 19 public repositories, 2,717 contributions in "
               "the last year, CI passing on AssetManagement and DatabaseBuddy, achievements Pull Shark, Pair Extraordinaire, "
               "YOLO and Quickdraw. Operator brief. " + " ".join(paras))


# ------------------------------------------------------------------ 01 endpoint
def keycap(x, y, acc, glyph, label, sz=80):
    s = (f'<rect x="{x}" y="{y + 5}" width="{sz}" height="{sz}" rx="13" fill="#000" opacity=".5"/>'
         f'<rect x="{x}" y="{y}" width="{sz}" height="{sz}" rx="13" fill="url(#gKey)" stroke="#a9c7d8" stroke-opacity=".7" stroke-width="1.2"/>'
         f'<rect x="{x + 5}" y="{y + 4}" width="{sz - 10}" height="{sz - 13}" rx="10" fill="url(#gKeyTop)" stroke="#d9f1ff" stroke-opacity=".35"/>'
         f'<path d="M{x + 14} {y + 6.5}H{x + sz - 14}" stroke="#fff" stroke-opacity=".5" stroke-linecap="round"/>'
         f'<path d="M{x + 16} {y + sz - 3}H{x + sz - 16}" stroke="{acc}" stroke-width="2" stroke-linecap="round" filter="url(#soft)"/>')
    s += (f'<g transform="translate({x + sz / 2},{y + 31})" fill="none" stroke="#f4fbff" stroke-width="2.1" stroke-linecap="round" '
          f'stroke-linejoin="round" filter="url(#soft)">{glyph}</g>')
    s += T(x + sz / 2, y + sz - 17, label, 12.5, "#f4fbff", 700, "middle", 0.2, wd=82)
    return s


K_MAC = '<rect x="-14" y="-12" width="28" height="18" rx="2"/><path d="M-19 10H19"/>'
K_MOBILE = '<rect x="-14" y="-14" width="18" height="26" rx="2.5"/><rect x="5" y="-5" width="10" height="17" rx="2" fill="#2b4658"/>'
K_CLOUD = '<path d="M-10 9a7 7 0 0 1 1-14a9 9 0 0 1 17 3a6 6 0 0 1-1 11z"/><path d="M-4 1l3 3l6-6"/>'
K_WIN = '<rect x="-13" y="-13" width="11" height="11"/><rect x="2" y="-13" width="11" height="11"/><rect x="-13" y="2" width="11" height="11"/><rect x="2" y="2" width="11" height="11"/>'
K_SERVER = '<rect x="-14" y="-13" width="28" height="10" rx="2"/><rect x="-14" y="2" width="28" height="10" rx="2"/><path d="M-9 -8h.5M-9 7h.5M-2 -8H9M-2 7H9"/>'
K_LOCK = '<rect x="-11" y="-3" width="22" height="16" rx="3"/><path d="M-6 -3V-8a6 6 0 0 1 12 0V-3M0 3V7"/>'
K_DIAMOND = '<path d="M0 -15L15 0L0 15L-15 0Z"/><path d="M0 -15L6 0L0 15M-15 0H15"/>'
K_TREE = '<circle cy="-10" r="3.5"/><path d="M0 -6V0M-11 5V0H11V5M0 0V5"/><circle cx="-11" cy="9" r="3"/><circle cy="9" r="3"/><circle cx="11" cy="9" r="3"/>'
K_CARD = '<rect x="-16" y="-11" width="32" height="22" rx="3"/><rect x="-11" y="-5" width="9" height="8" rx="1.5"/><path d="M3 -3H11M3 2H11"/>'


def sec_endpoint():
    top, ph = GAP - 24, 296
    pb = top + ph
    H = pb + 24
    ty = top + 236            # terminal top
    s = board(W, H) + gutters(H, clamps=(top + 40, top + 256))
    s += wire(f"M{XA} -14V{top - 18}", GREEN, speed=60) + wire(f"M{XB} -14V{top - 18}", AMBER, speed=60)
    s += wire(f"M{XA} {pb + 4}V{H + 14}", GREEN, n=0) + wire(f"M{XB} {pb + 4}V{H + 14}", AMBER, n=0)
    s += panel(PL, top, PR - PL, ph, CYAN)
    s += plug(XA, top, "d", GREEN) + plug(XB, top, "d", AMBER) + plug(XA, pb, "u", GREEN) + plug(XB, pb, "u", AMBER)
    s += tee(GLX, top + 148, PL, TEAL) + tee(GRX, top + 148, PR, PURPLE)
    t, _ = tab(56, top - 24, "01", "ENDPOINT & MDM SUPPORT")
    s += t
    groups = [
        ("APPLE & MOBILE", TEAL, ("Apple Business Manager (ABM)", "zero-touch automated enrollment"),
         [(K_MAC, "macOS"), (K_MOBILE, "iPhone · iPad"), (K_CLOUD, "Intune")]),
        ("WINDOWS FLEET", CYAN, ("Group Policy", "BitLocker encryption", "VDI & thin clients"),
         [(K_WIN, "Win 10 / 11"), (K_SERVER, "SCCM"), (K_LOCK, "BitLocker")]),
        ("IDENTITY & MICROSOFT 365", PURPLE, ("MFA", "Conditional Access", "smart-card sign-in", "M365 accounts & licensing"),
         [(K_DIAMOND, "Entra ID"), (K_TREE, "Active Dir."), (K_CARD, "PIV / CAC")]),
    ]
    ky = top + 106            # keycap top; keys are 80 wide, 8 apart, and the three groups sit 34 apart
    for i, (head, acc, sub, caps) in enumerate(groups):
        x = 62 + i * 290
        s += f'<rect x="{x + 1}" y="{top + 42}" width="3" height="16" rx="1.5" fill="{acc}"/>' + T(x + 12, top + 56, head, 17.5, INK, 700, ls=0.5)
        for j, line in enumerate(two_lines(sub, 13, 500, wd=90)):
            s += T(x + 12, top + 75 + j * 16, line, 13, SOFT, 500, wd=90)
        gcx = x + 128
        for j in range(3):
            cxk = x + j * 88 + 40
            if j == 1:
                d = f"M{cxk} {ky + 80}V{ty}"
            else:
                k = 1 if j == 0 else -1
                d = (f"M{cxk} {ky + 80}V{ky + 94}Q{cxk} {ky + 104} {cxk + 10 * k} {ky + 104}H{gcx - 14 * k}"
                     f"Q{gcx - 5 * k} {ky + 104} {gcx - 5 * k} {ky + 113}V{ty}")
            s += trace(d, acc)
        for j, (glyph_, label) in enumerate(caps):
            s += keycap(x + j * 88, ky, acc, glyph_, label)
    s += f'<rect x="60" y="{ty}" width="840" height="36" rx="7" fill="#04080b" stroke="#33434f" stroke-width="1.3"/>'
    s += f'<path d="M68 {ty + 1.5}H892" stroke="#fff" stroke-opacity=".08"/>'
    line = "> ABM zero-touch  ->  Intune enrollment  ->  Entra ID sign-in"
    s += T(76, ty + 23.5, line, 15, "#57e39a", 400, font="m")
    lw = tw(line, 15, 400, 0, "m")
    # the line types itself out: a cover shrinks off the text while the caret rides its edge
    s += f'<rect class="cover" x="{76 + 16.5:.1f}" y="{ty + 6}" width="{lw - 14:.0f}" height="24" fill="#04080b"/>'
    s += f'<g class="caret"><rect class="blink" x="{76 + lw + 9:.0f}" y="{ty + 9}" width="9" height="18" fill="#57e39a"/></g>'
    s += vine(wavy(GRX, top + 54, top + 126), 8) + vine(wavy(GRX, top + 170, top + 244), 9)
    s += cluster(852, top, (PURPLE, CYAN, TEAL), 0.9, 6)
    css = f"@keyframes caret{{from{{transform:translateX(-{lw - 14:.0f}px)}}55%,to{{transform:translateX(0)}}}}"
    return svg(W, H, s, "01 // Endpoint and MDM support. Apple and mobile: macOS, iPhone and iPad in Microsoft Intune, "
               "Apple Business Manager, zero-touch automated enrollment. Windows fleet: Windows 10/11, SCCM, Group Policy, "
               "BitLocker, VDI and thin clients. Identity and Microsoft 365: Entra ID, Active Directory, MFA, Conditional "
               "Access, smart-card PIV/CAC sign-in, M365 accounts and licensing.", css)


# ------------------------------------------------------------------ section heads
def sec_head(num, text, sub, mid="", ribbon=None, alt=""):
    H, py = 128, 36           # the plate sits nearer the section it names than the one above
    t, tabw = tab(56, py + 10, num, text)
    cap, size = XA - 50, 10.5              # the plate stops 20 px short of the feed cable
    while 28 + tw(sub, size, 400, 0.2, "m") + 24 > cap and size > 9:
        size -= 0.25
    pw = min(28 + max(tabw, tw(sub, size, 400, 0.2, "m")) + 24, cap)
    s = board(W, H, plates=((30, py, round(pw), 80),)) + gutters(H, clamps=(py + 40,))
    s += wire(f"M{XA} -14V{H + 14}", GREEN) + wire(f"M{XB} -14V{H + 14}", AMBER)
    s += t + T(58, py + 70, sub, size, MUTED, 400, font="m", ls=0.2)
    if ribbon:
        d = f"M738 {py + 9}H916L904 {py + 33}L916 {py + 57}H738L750 {py + 33}Z"
        s += (f'<path d="{d}" fill="#000" opacity=".5" transform="translate(0 4)"/>'
              f'<path d="{d}" fill="url(#gBrass)" stroke="{EDGE}" stroke-width="1.4"/>'
              f'<path d="M752 {py + 13}H902" stroke="#fff" stroke-opacity=".55"/>')
        s += T(827, py + 27, ribbon[0], 11, "#2c1e06", 700, "middle", 1.2)
        s += T(827, py + 49, ribbon[1], 20.5, "#1d1304", 700, "middle", 0.8)
        s += T(914, py + 77, ribbon[2], 10.5, AMBER, 400, "end", 0.6, "m")
    if mid:
        s += T(914, py + 44, mid, 10.5, CYAN, 400, "end", 0.6, "m")
    return svg(W, H, s, alt)


# ------------------------------------------------------------------ 02 project windows
def widget(x, y, w, h, label, kind, acc, seed):
    rnd = random.Random(seed)
    s = (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="6" fill="#07111a" fill-opacity=".85" stroke="{acc}" stroke-opacity=".4"/>'
         + T(x + 8, y + 15, label, 10.5, "#e4eef4", 600, wd=90))
    vx, vy, vw, vh = x + 9, y + 23, w - 18, h - 31
    if kind == "bars":
        n = 8
        for i in range(n):
            bh = rnd.uniform(.3, 1) * vh
            s += (f'<rect class="glowp" style="animation-delay:-{i * 0.5}s" x="{vx + i * vw / n:.1f}" y="{vy + vh - bh:.1f}" '
                  f'width="{vw / n - 3:.1f}" height="{bh:.1f}" rx="1.5" fill="{acc}"/>')
    elif kind == "checks":
        for i in range(2):
            yy = vy + 6 + i * 14
            s += (f'<path d="M{vx:.1f} {yy}l3.5 3.5l6-7" fill="none" stroke="{GREEN}" stroke-width="2"/>'
                  f'<rect x="{vx + 16:.1f}" y="{yy - 3}" width="{vw - 16 - i * 22:.1f}" height="4" rx="2" fill="#6d8797"/>')
    elif kind == "rows":
        for i, col in enumerate((GREEN, RED, GREEN)):
            yy = vy + 2 + i * 9.5
            s += (f'<rect x="{vx:.1f}" y="{yy:.1f}" width="{vw - 26:.1f}" height="4" rx="2" fill="#6d8797"/>'
                  f'<rect x="{vx + vw - 20:.1f}" y="{yy:.1f}" width="20" height="4" rx="2" fill="{col}"/>')
    elif kind == "donut":
        r = vh / 2 - 1
        c = 2 * math.pi * r
        s += (f'<circle cx="{vx + r + 2:.1f}" cy="{vy + vh / 2:.1f}" r="{r:.1f}" fill="none" stroke="#1d3440" stroke-width="6"/>'
              f'<circle cx="{vx + r + 2:.1f}" cy="{vy + vh / 2:.1f}" r="{r:.1f}" fill="none" stroke="{acc}" stroke-width="6" '
              f'stroke-dasharray="{c * .7:.1f} {c:.1f}" transform="rotate(-90 {vx + r + 2:.1f} {vy + vh / 2:.1f})"/>')
        for i in range(3):
            s += f'<rect x="{vx + 2 * r + 14:.1f}" y="{vy + 3 + i * 9}" width="{vw - 2 * r - 16 - i * 10:.1f}" height="4" rx="2" fill="#6d8797"/>'
    elif kind == "spark":
        pts = [(vx + i * vw / 9, vy + vh - rnd.uniform(.1, .95) * vh) for i in range(10)]
        s += f'<path d="M{" L".join(f"{px:.1f} {py:.1f}" for px, py in pts)}" fill="none" stroke="{acc}" stroke-width="2" stroke-linejoin="round" filter="url(#soft)"/>'
    elif kind == "nodes":
        pts = [(vx + 8, vy + vh - 5), (vx + vw * .35, vy + 5), (vx + vw * .62, vy + vh - 6), (vx + vw - 8, vy + 7)]
        s += f'<path d="M{" L".join(f"{px:.1f} {py:.1f}" for px, py in pts)}" fill="none" stroke="{acc}" stroke-opacity=".6"/>'
        for i, (px, py) in enumerate(pts):
            s += f'<circle class="breathe" style="animation-delay:-{i * .8}s" cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{acc}"/>'
    elif kind == "flow":
        bw = (vw - 20) / 3
        for i in range(3):
            bx = vx + i * (bw + 10)
            s += f'<rect x="{bx:.1f}" y="{vy + 4}" width="{bw:.1f}" height="{vh - 8}" rx="3" fill="none" stroke="{acc}" stroke-opacity="{.5 + i * .25}"/>'
            if i < 2:
                s += f'<path d="M{bx + bw + 2:.1f} {vy + vh / 2}h6m-3-3l3 3l-3 3" fill="none" stroke="#9fb4c1" stroke-width="1.3"/>'
    else:  # recall: gaps that grow
        xs = [0, .12, .3, .58, 1]
        base = vy + vh - 4
        s += f'<path d="M{vx:.1f} {base}H{vx + vw:.1f}" stroke="#6d8797"/>'
        for i in range(4):
            a, b = vx + xs[i] * vw, vx + xs[i + 1] * vw
            rad = (b - a) / 2
            s += f'<path d="M{a:.1f} {base}A{rad:.1f} {min(rad, vh - 6):.1f} 0 0 1 {b:.1f} {base}" fill="none" stroke="{acc}" stroke-opacity="{.5 + i * .15:.2f}" stroke-width="1.6"/>'
        for xx in xs:
            s += f'<circle cx="{vx + xx * vw:.1f}" cy="{base}" r="3.3" fill="{acc}"/>'
    return s


PROJECTS = [
    ("AssetManagement", "IT ASSET CUSTODY DASHBOARD", "Next.js + PostgreSQL + CI", TEAL,
     [("Custody Inventory", "donut"), ("Approvals Workflow", "checks"), ("Audit Log", "rows")],
     "Custody tracking for sensitive equipment: approvals workflow, chain of custody and audit logs. Tested against a real database in CI; runs on demo data."),
    ("AgenticHQ", "AI CODING AGENT MISSION CONTROL", "Node.js", PURPLE,
     [("Agent Runs", "nodes"), ("Routines", "checks"), ("Usage", "bars")],
     "A local dashboard for running AI coding agents, orchestrating routines, tracking usage and mapping workspaces."),
    ("DatabaseBuddy", "DOCS TO NOTION PIPELINE", "Pipedream + Notion + OpenAI", CYAN,
     [("OneDrive Scan", "rows"), ("AI Classify", "flow"), ("Notion KB", "bars")],
     "Scans OneDrive for IT documentation, classifies it with AI and fills structured Notion knowledge bases."),
    ("SecondNature", "SPACED-RECALL LEARNING APP", "HTML + JavaScript", AMBER,
     [("Spaced Recall", "recall"), ("Memory Chunks", "flow"), ("Trait Reinforcement", "spark")],
     "A single-file learning app with spaced recall, structured memory chunking and trait reinforcement."),
]


def card(idx, name, tagline, stack, acc, widgets, desc):
    right, last = idx % 2 == 1, idx >= 2
    by, bh, bw, link = 24, 264, 426, 32       # link: the gap between the two rows, bridged by a rigid coupler
    H = by + bh + (24 if last else link - by)
    bx = 10 if right else 44
    x0 = 480 if right else 0
    px, pcol = (XB - 480, AMBER) if right else (XA, GREEN)
    s = board(480, H, x0, L=not right, R=right) + gutters(H, not right, right, x0, clamps=(by + bh // 2,))
    if last:
        s += wire(f"M{px} {by + bh + 4}V{H + 14}", pcol, n=0)
    else:
        s += wire(f"M{px} -14V{by - 18}", pcol, n=0)
    s += panel(bx, by, bw, bh, acc)
    if last:
        s += coupler(px, by - link, link, pcol) + plug(px, by + bh, "u", pcol)
    else:
        s += plug(px, by, "d", pcol) + coupler(px, by + bh, link, pcol)
    ix, iw = bx + 20, bw - 40
    label = f"[ {name} ]"
    lw = tw(label, 13, 400, 0, "m") + 22
    s += (f'<rect x="{ix}" y="{by + 18}" width="{lw:.0f}" height="27" rx="6" fill="#0a151d" stroke="{acc}" stroke-width="1.3"/>'
          f'<rect x="{ix}" y="{by + 18}" width="{lw:.0f}" height="27" rx="6" fill="none" stroke="{acc}" stroke-opacity=".5" stroke-width="3" filter="url(#soft)"/>')
    s += T(ix + 11, by + 36.5, label, 13, acc, 400, font="m")
    for k, ch in enumerate("<>"):
        ax = ix + iw - 49 + k * 26
        s += f'<rect x="{ax}" y="{by + 20}" width="23" height="23" rx="5" fill="#0a151d" stroke="#5e7483"/>' + T(ax + 11.5, by + 36, ch, 13, SOFT, 400, "middle", font="m")
    s += T(ix + iw - 60, by + 36, "OPEN REPO", 10.5, MUTED, 400, "end", 0.8, "m")
    s += f'<path d="M{ix} {by + 57}H{ix + iw}" stroke="{acc}" stroke-opacity=".35"/>'
    s += T(ix, by + 84, name, 19, acc, 700, ls=0.2) + T(ix + tw(name, 19, 700, 0.2) + 7, by + 84, f"// {tagline}", 14.5, INK, 700, ls=0.3)
    lines = wrap(desc, 14, iw, 500, wd=90, balance=True)[:3]
    y0 = by + 108 + (3 - len(lines)) * 9      # shorter descriptions sit centred in the three-line slot
    for i, line in enumerate(lines):
        s += T(ix, y0 + i * 18, line, 14, SOFT, 500, wd=90)
    ww = (iw - 16) / 3
    for i, (wl, kind) in enumerate(widgets):
        s += widget(ix + i * (ww + 8), by + 160, ww, 62, wl, kind, acc, idx * 10 + i)
    s += f'<circle cx="{ix + 4}" cy="{by + 240}" r="3.4" fill="{acc}"/>' + T(ix + 14, by + 244, stack, 12, acc, 400, font="m")
    return svg(480, H, s, f"{name}: {desc} Built with {stack}.")


# ------------------------------------------------------------------ 03 mod journal
GR = ("GRAIN ROT", "#23795a", "Grain Rot")
RP = ("R.E.P.O.", "#b24a14", "R.E.P.O.")
RR = ("RISK OF RAIN 2", "#6b3fb5", "Risk of Rain 2")
SC = ("SUPREME COMMANDER", "#255f9e", "Supreme Commander")


def g_vitals():
    return (f'<rect x="-22" y="-22" width="44" height="6" rx="3" fill="#3a1414"/><rect x="-22" y="-22" width="30" height="6" rx="3" fill="{RED}"/>'
            f'<path d="M-16 8Q0 -18 16 8Z" fill="{AMBER}" filter="url(#soft)"/><rect x="-4" y="8" width="8" height="12" rx="3" fill="#e9dfc4"/>'
            '<circle cx="-5" cy="1" r="2" fill="#fff6d0"/><circle cx="5" cy="3" r="1.6" fill="#fff6d0"/>')


def g_radar():
    return (f'<circle r="22" fill="none" stroke="{TEAL}"/><circle r="12" fill="none" stroke="{TEAL}" stroke-opacity=".6"/>'
            f'<path d="M0 0L16 -15" stroke="{TEAL}" stroke-width="2" filter="url(#soft)"/>'
            f'<circle cx="9" cy="6" r="3" fill="{RED}"/><circle cx="-11" cy="-7" r="2.5" fill="{GREEN}"/><circle r="2" fill="#fff"/>')


def g_beam():
    return (f'<path d="M-5 -26H5L3 12H-3Z" fill="{AMBER}" opacity=".75" filter="url(#glow)"/>'
            '<ellipse cy="14" rx="13" ry="5" fill="#f7d774" stroke="#a87a1c"/><ellipse cy="12" rx="13" ry="5" fill="#ffe89a" stroke="#a87a1c"/>')


def g_scaling():
    bars = "".join(f'<rect x="{-22 + i * 12}" y="{20 - (8 + i * 9)}" width="8" height="{8 + i * 9}" rx="2" fill="{GREEN}" '
                   f'opacity="{0.5 + i * 0.16:.2f}"/>' for i in range(4))
    return bars + f'<path d="M-22 -4L18 -24M18 -24L9 -24M18 -24L14 -16" fill="none" stroke="{AMBER}" stroke-width="2"/>'


def g_durability():
    return ('<circle r="20" fill="none" stroke="#24333d" stroke-width="6"/>'
            f'<circle r="20" fill="none" stroke="{CYAN}" stroke-width="6" stroke-dasharray="86 126" transform="rotate(-90)" filter="url(#soft)"/>'
            '<path d="M-6 6L6 -6M3 -9L9 -3" stroke="#e9dfc4" stroke-width="3" stroke-linecap="round"/>')


def g_path():
    pts = [(-24, 14), (-10, 2), (2, 10), (14, -6), (24, -16)]
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    return (f'<path d="{d}" fill="none" stroke="{AMBER}" stroke-width="2.4" stroke-dasharray="1 6" stroke-linecap="round"/>'
            f'<circle cx="-24" cy="14" r="4.5" fill="{RED}" filter="url(#soft)"/><circle cx="24" cy="-16" r="4.5" fill="{CYAN}" filter="url(#soft)"/>')


def g_ban():
    return ('<rect x="-7" y="-5" width="14" height="10" rx="2" fill="#58707f"/>'
            f'<circle r="19" fill="none" stroke="{RED}" stroke-width="4" filter="url(#soft)"/>'
            f'<path d="M-13 -13L13 13" stroke="{RED}" stroke-width="4"/>')


def g_gauge():
    return ('<path d="M-22 10A22 22 0 0 1 22 10" fill="none" stroke="#24333d" stroke-width="6"/>'
            f'<path d="M-22 10A22 22 0 0 1 11 -9" fill="none" stroke="{GREEN}" stroke-width="6" filter="url(#soft)"/>'
            '<path d="M0 10L12 -8" stroke="#fff" stroke-width="2.5" stroke-linecap="round"/><circle cy="10" r="3.5" fill="#fff"/>')


def g_shield():
    return (f'<path d="M0 -24L19 -16V-2C19 11 10 18 0 23C-10 18 -19 11 -19 -2V-16Z" fill="#1b1230" stroke="{PURPLE}" stroke-width="2.5" filter="url(#soft)"/>'
            f'<path d="M-8 -1L-2 6L9 -8" fill="none" stroke="{GREEN}" stroke-width="3" stroke-linecap="round"/>')


def g_grid():
    s = "".join(f'<path d="M{-24 + i * 12} -22V22M-24 {-22 + i * 11}H24" stroke="{CYAN}" stroke-opacity=".3"/>' for i in range(5))
    return s + f'<path d="M-12 12L0 -14L12 12L0 5Z" fill="{CYAN}" filter="url(#soft)"/>'


MODS_L = [
    ("RotVitals", "Floating enemy health bars", GR, "UE4SS · Lua", g_vitals),
    ("RotRadarMinimap", "Real-time in-game minimap radar", GR, "UE4SS · Lua", g_radar),
    ("CoinBeams", "Loot beam indicators", GR, "UE4SS · Lua", g_beam),
    ("RotScaling", "Host-side enemy scaling", GR, "UE4SS · Lua", g_scaling),
    ("RotDurability", "Precise item durability & DPS", GR, "UE4SS · Lua", g_durability),
]
MODS_R = [
    ("REPOPathfinder", "In-world extraction guidance trails", RP, "BepInEx · C#", g_path),
    ("REPOBlacklist", "Configurable host-side item & enemy blacklists", RP, "BepInEx · C#", g_ban),
    ("REPOPerformanceKit", "Unity performance settings", RP, "BepInEx · C#", g_gauge),
    ("CompatShield", "In-memory patching that resolves breaking game updates without modifying disk files", RR, "BepInEx · C#", g_shield),
    ("FA-Remaster", "Threading, memory & lag diagnostic tools for 64-bit engine modifications", SC, "C++ · Lua", g_grid),
]
MODS = MODS_L + MODS_R


def mod_slice(r, right, name, desc, game, stack, glyph_):
    """One entry of the open journal: a slice of the left or right page, so each mod can link to its repo."""
    first, last = r == 0, r == 4
    top, bot = (40 if first else 0), (40 if last else 0)
    H = 112 + top + bot
    cy = top + 56
    x0 = 480 if right else 0
    gname, gcol, gnice = game
    s = board(480, H, x0, L=not right, R=right) + gutters(H, not right, right, x0, clamps=(cy,) if r in (0, 2, 4) else ())
    c0, c1 = (24 if first else 0), (H - 24 if last else H)       # cover top and bottom
    p0, p1 = (top if first else 0), (H - bot if last else H)     # page top and bottom
    px, pcol = (XB - 480, AMBER) if right else (XA, GREEN)
    if first:
        s += wire(f"M{px} -14V{c0 - 18}", pcol, n=0)
    if last:
        s += wire(f"M{px} {c1 + 4}V{H + 14}", pcol, n=0)
    ra, rb = (12 if first else 0), (12 if last else 0)
    if right:   # cover 0..436, page 0..424
        cover = (f"M0 {c0}H{436 - ra}" + (f"A{ra} {ra} 0 0 1 436 {c0 + ra}" if ra else "") + f"V{c1 - rb}"
                 + (f"A{rb} {rb} 0 0 1 {436 - rb} {c1}" if rb else "") + f"H0Z")
        s += f'<path d="{cover}" fill="url(#gLeather)" stroke="#170f08" stroke-width="1.5"/>'
        s += f'<path d="M431 {c0 + (8 if first else 0)}V{c1 - (8 if last else 0)}" stroke="#b08e60" stroke-opacity=".55" stroke-dasharray="5 4"/>'
        s += (f'<rect x="0" y="{p0}" width="428" height="{p1 - p0}" fill="#b9a67c"/><rect x="0" y="{p0}" width="424" height="{p1 - p0}" fill="url(#gPaper)"/>'
              f'<rect x="0" y="{p0}" width="46" height="{p1 - p0}" fill="url(#gSpineR)"/>')
        ring_x, hole_x, photo_x, tx, lim = 0, 17, 78, 130, 410
    else:       # cover 44..480, page 56..480
        cover = (f"M480 {c0}H{44 + ra}" + (f"A{ra} {ra} 0 0 0 44 {c0 + ra}" if ra else "") + f"V{c1 - rb}"
                 + (f"A{rb} {rb} 0 0 0 {44 + rb} {c1}" if rb else "") + "H480Z")
        s += f'<path d="{cover}" fill="url(#gLeather)" stroke="#170f08" stroke-width="1.5"/>'
        s += f'<path d="M49 {c0 + (8 if first else 0)}V{c1 - (8 if last else 0)}" stroke="#b08e60" stroke-opacity=".55" stroke-dasharray="5 4"/>'
        s += (f'<rect x="52" y="{p0}" width="428" height="{p1 - p0}" fill="#b9a67c"/><rect x="56" y="{p0}" width="424" height="{p1 - p0}" fill="url(#gPaper)"/>'
              f'<rect x="434" y="{p0}" width="46" height="{p1 - p0}" fill="url(#gSpineL)"/>')
        ring_x, hole_x, photo_x, tx, lim = 480, 463, 112, 164, 444
    if first:
        s += f'<path d="M{0 if right else 56} {p0 + .5}H{424 if right else 480}" stroke="#fff" stroke-opacity=".5"/>' + plug(px, c0, "d", pcol)
    if last:
        s += plug(px, c1, "u", pcol)
    else:
        s += f'<path d="M{24 if right else 70} {H - .5}H{410 if right else 456}" stroke="#a48c5c" stroke-opacity=".55" stroke-dasharray="2 3"/>'
    if r == 1 and not right:
        s += tee(GLX, cy, 44, TEAL)
    if r == 3 and right:
        s += tee(460, cy, 436, PURPLE)
    if first and not right:
        s += cluster(92, c0, (AMBER, GREEN, TEAL), 0.85, 21)
    if first and right:
        s += cluster(398, c0, (TEAL, PURPLE, AMBER), 0.75, 22)
    rnd = random.Random(r * 2 + right)
    for i in range(3):    # sparkles drifting beside the book
        sx = (444 + rnd.uniform(0, 8)) if right else (28 + rnd.uniform(0, 12))
        s += (f'<circle class="float" style="animation-delay:-{rnd.uniform(0, 9):.1f}s" cx="{sx:.0f}" cy="{rnd.uniform(14, H - 14):.0f}" '
              f'r="{rnd.uniform(1.2, 2.2):.1f}" fill="{rnd.choice([GREEN, AMBER, TEAL])}" opacity=".8"/>')
    # binder ring straddling the spine
    s += (f'<circle cx="{hole_x}" cy="{cy}" r="4.2" fill="#2a1d12"/>'
          f'<ellipse cx="{ring_x}" cy="{cy}" rx="17" ry="5.6" fill="none" stroke="#3d2c0d" stroke-width="5"/>'
          f'<ellipse cx="{ring_x}" cy="{cy}" rx="17" ry="5.6" fill="none" stroke="url(#gBrass)" stroke-width="3.2"/>')
    rot = -4 if (r + right) % 2 == 0 else 3
    s += (f'<g transform="translate({photo_x},{cy}) rotate({rot})"><rect x="-35" y="-38" width="74" height="82" fill="#000" opacity=".2"/>'
          '<rect x="-37" y="-41" width="74" height="82" fill="#f8f3e6" stroke="#b9a988"/>'
          f'<rect x="-32" y="-36" width="64" height="62" fill="#0a1218"/><g transform="translate(0,-5)">{glyph_()}</g>'
          '<rect x="-15" y="-47" width="30" height="11" fill="#e0cf8c" opacity=".85" transform="rotate(3)"/></g>')
    sw = tw(gname, 10.5, 700, 1.2) + 16
    s += f'<rect x="{tx}" y="{cy - 43}" width="{sw:.0f}" height="19" rx="3" fill="none" stroke="{gcol}" stroke-width="1.4"/>'
    s += T(tx + 8, cy - 29.5, gname, 10.5, gcol, 700, ls=1.2)
    s += T(lim, cy - 29.5, stack, 11, "#6d5a3c", 400, "end", font="m")
    s += T(tx, cy + 3, name, 23, "#2b1d0f", 700, ls=0.2)
    for i, line in enumerate(wrap(desc, 13.5, lim - tx, 400, "g")[:2]):
        s += T(tx, cy + 23 + i * 17, line, 13.5, "#4d3b24", 400, font="g")
    return svg(480, H, s, f"{name} ({gnice} mod, {stack.replace(' · ', ' and ')}): {desc}.")


# ------------------------------------------------------------------ now building
def knob(x, y, r, ang):
    a = math.radians(ang)
    s = f'<circle cx="{x}" cy="{y}" r="{r + 5}" fill="#090c10" stroke="#39434f"/>'
    for i in range(11):
        b = math.radians(-225 + i * 27)
        s += (f'<path d="M{x + (r + 7) * math.cos(b):.1f} {y + (r + 7) * math.sin(b):.1f}L{x + (r + 10) * math.cos(b):.1f} '
              f'{y + (r + 10) * math.sin(b):.1f}" stroke="#7b8794"/>')
    return s + (f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#gBrass)" stroke="#3d2c0d"/>'
                f'<circle cx="{x}" cy="{y}" r="{r - 6}" fill="#1b2028" stroke="#000"/>'
                f'<path d="M{x} {y}L{x + (r - 3) * math.cos(a):.1f} {y + (r - 3) * math.sin(a):.1f}" stroke="#f6df9a" stroke-width="2.5" stroke-linecap="round"/>')


def now_building():
    ry, rh = GAP - 24, 180
    rb = ry + rh
    H = rb + 28
    s = board(W, H)
    s += wire(f"M{XA} -14V{ry - 18}", GREEN, speed=60) + wire(f"M{XB} -14V{ry - 18}", AMBER, speed=60)
    s += wire(f"M{GLX} -14V{ry + 76}Q{GLX} {ry + 90} 34 {ry + 90}H40", TEAL, TRUNK)
    s += wire(f"M{GRX} -14V{ry + 76}Q{GRX} {ry + 90} 926 {ry + 90}H920", PURPLE, TRUNK)
    for x, col in zip(BX, (CYAN, AMBER, PURPLE)):
        s += wire(f"M{x} {rb + 4}V{H + 14}", col, n=0)
    s += clamp(GLX, 40) + clamp(GRX, 40)
    # rack body
    s += (f'<rect x="{PL - 1}" y="{ry + 5}" width="{PR - PL + 2}" height="{rh}" rx="10" fill="#000" opacity=".55"/>'
          f'<rect x="{PL}" y="{ry}" width="{PR - PL}" height="{rh}" rx="10" fill="url(#gSteel)" stroke="#05070a" stroke-width="1.5"/>'
          f'<rect x="{PL + 5}" y="{ry + 5}" width="{PR - PL - 10}" height="{rh - 10}" rx="6" fill="#141a21" stroke="#3d4855"/>'
          f'<path d="M{PL + 12} {ry + 1.8}H{PR - 12}" stroke="#fff" stroke-opacity=".3"/>')
    for x in (PL + 12, PR - 24):
        s += f'<rect x="{x}" y="{ry + 44}" width="12" height="92" rx="6" fill="url(#gBrassH)" stroke="#3d2c0d"/>'
    for sx, sy in ((PL + 18, ry + 22), (PR - 18, ry + 22), (PL + 18, rb - 22), (PR - 18, rb - 22)):
        s += screw(sx, sy)
    s += knob(116, 126, 22, -60) + knob(186, 126, 18, -130)
    s += '<rect x="230" y="92" width="14" height="124" rx="4" fill="#07090c" stroke="#39434f"/>' + brass(226, 118, 22, 12)
    s += '<rect x="88" y="172" width="124" height="6" rx="3" fill="#07090c" stroke="#39434f"/>' + brass(118, 167, 12, 16)
    for i, a in enumerate((-100, -40, -150)):
        s += knob(104 + i * 46, 208, 8, a)
    # scope
    s += ('<clipPath id="scope"><rect x="270" y="94" width="232" height="120" rx="16"/></clipPath>'
          '<rect x="262" y="86" width="248" height="136" rx="12" fill="#0a0d11" stroke="#465160" stroke-width="2"/>'
          '<rect x="270" y="94" width="232" height="120" rx="16" fill="#03140f" stroke="#1f5645"/><g clip-path="url(#scope)">')
    for i in range(1, 8):
        s += f'<path d="M{270 + i * 30} 94V214" stroke="{GREEN}" stroke-opacity=".14"/>'
    for i in range(1, 4):
        s += f'<path d="M270 {94 + i * 30}H502" stroke="{GREEN}" stroke-opacity=".14"/>'
    beat = [(0, 0), (18, 0), (24, -7), (30, 0), (36, 0), (40, 9), (46, -40), (52, 24), (57, 0), (66, 0), (72, -10), (80, 0)]
    pts = [(270 + p * 80 + x, 156 + y) for p in range(4) for x, y in beat]
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    s += (f'<path class="scroll" d="{d}" fill="none" stroke="#4dffa6" stroke-width="2.4" stroke-linejoin="round" filter="url(#glow)"/>'
          '<path d="M276 100Q386 92 496 100" fill="none" stroke="#fff" stroke-opacity=".1" stroke-width="6"/></g>')
    # frame-time graph
    s += ('<rect x="524" y="86" width="356" height="136" rx="8" fill="#06080b" stroke="#465160" stroke-width="2"/>'
          '<path d="M568 98V210H870" fill="none" stroke="#39434f"/>')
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
    s += (f'<path d="{d} L870 210 L570 210Z" fill="{RED}" opacity=".13"/>'
          f'<path d="{d}" fill="none" stroke="#ff7a3d" stroke-width="2.2" stroke-linejoin="round" filter="url(#glow)"/>'
          f'<circle class="breathe" cx="678" cy="108" r="4.5" fill="{RED}" filter="url(#soft)"/>'
          f'<path d="M684 108H708" stroke="{RED}"/>'
          f'<circle class="ping" cx="678" cy="108" r="6" fill="none" stroke="{RED}" stroke-width="1.5" opacity="0"/>'
          '<path class="sweepx" d="M571 99V209" stroke="#ffd0b8" stroke-opacity=".55" stroke-width="1.4"/>')
    s += glowspot(386, 156, 170, 110, "G") + cluster(846, ry, (GREEN, AMBER, TEAL), 0.9, 12)
    s += T(714, 112, "SPIKE DETECTED: +14.2ms", 13, "#ff6a5c", 700, ls=0.3)
    s += T(714, 129, "GC · MEMORY HOOK //", 12, SOFT, 600, ls=0.4) + T(714, 145, "DIAGNOSING RoR2 LAG", 12, SOFT, 600, ls=0.4)
    s += plug(XA, ry, "d", GREEN) + plug(XB, ry, "d", AMBER)
    s += plug(PL, ry + 90, "r", TEAL, short=True) + plug(PR, ry + 90, "l", PURPLE, short=True)
    for x, col in zip(BX, (CYAN, AMBER, PURPLE)):
        s += plug(x, rb, "u", col)
    t, _ = tab(56, ry - 24, "NOW BUILDING", "LAGLENS")
    s += t + T(XB + 30, ry - 11, "RoR2 FRAME-TIME PROFILER", 11, CYAN, 400, None, 0.8, "m")
    s += T(332, rb + 19, "ILLUSTRATIVE ANIMATION", 10.5, MUTED, 400, "middle", 1.2, "m")
    s += T(628, rb + 19, "NOT LIVE TELEMETRY", 10.5, MUTED, 400, "middle", 1.2, "m")
    return svg(W, H, s, "Now building: LagLens, a Risk of Rain 2 profiler for frame-time diagnostics, diagnosing frame drops "
               "and garbage-collection spikes. Illustrative animation, not live telemetry.")


def button(i, label, sub, acc, glyph_):
    Wb, top, bh, bw = BW[i], GAP - 28, 56, 280
    H = top + bh + 28
    x0 = sum(BW[:i])
    cxl = BX[i] - x0
    bx = cxl - bw // 2
    col = (CYAN, AMBER, PURPLE)[i]
    s = board(Wb, H, x0, bl=18 if i == 0 else 0, br=18 if i == 2 else 0, L=i == 0, R=i == 2, bottom=True)
    s += wire(f"M{cxl} -14V{top - 18}", col, speed=60)
    s += panel(bx, top, bw, bh, acc, 12, clamps=False) + plug(cxl, top, "d", col)
    s += (f'<g transform="translate({bx + 34},{top + 28})" fill="none" stroke="{acc}" stroke-width="2" stroke-linecap="round" '
          f'stroke-linejoin="round" filter="url(#soft)">{glyph_}</g>')
    s += T(bx + 60, top + 26, label, 17, INK, 700, ls=0.8) + T(bx + 60, top + 41, sub, 10.5, acc, 400, font="m", ls=0.8)
    s += f'<path d="M{bx + bw - 30} {top + 21}l7 7l-7 7" fill="none" stroke="{acc}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    return svg(Wb, H, s, f"{label}: {sub}")


B_LINK = '<rect x="-11" y="-11" width="22" height="22" rx="4"/><path d="M-5 -2V6M-5 -6V-5.5M0 6V-2M0 1C0 -3 6 -3 6 1V6"/>'
B_BOX = '<path d="M0 -12L11 -6V6L0 12L-11 6V-6Z"/><path d="M-11 -6L0 0L11 -6M0 0V12"/>'
B_REPO = '<path d="M-9 -12H9V12H-9Z"/><path d="M-4 -12V12M0 -5H5M0 0H5"/>'

# ------------------------------------------------------------------ assemble
LINKEDIN = "https://linkedin.com/in/isaiah-anson-b6544514b"
GH = "https://github.com/IsaiahAnson/"


def slug(name):
    return name.lower().replace(".", "").replace("-", "")


def alt_of(svg_text):
    return html.escape(html.unescape(svg_text.split("<title>")[1].split("</title>")[0]), quote=True)


def avatar_uri(path):
    """The profile picture for the preview page as a data URI; a plain grey tile when none is given."""
    if not path:
        blank = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2 2"><rect width="2" height="2" fill="#30363d"/></svg>'
        return "data:image/svg+xml;base64," + base64.b64encode(blank).decode()
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.open(path).convert("RGB").resize((296, 296), Image.LANCZOS).save(buf, "JPEG", quality=86)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def build(preview=None, avatar=None):
    shutil.rmtree(HUD, ignore_errors=True)
    os.makedirs(HUD)
    files = {"hero": hero(), "intro": brief(), "sec-endpoint": sec_endpoint(),
             "sec-tools": sec_head("02", "AI & IT TOOLS", "OPERATIONAL TOOLS // AGENTIC INFRASTRUCTURE",
                                   mid="4 WORKSPACES // SELECT ONE TO OPEN",
                                   alt="02 // AI and IT tools. Operational tools and agentic infrastructure."),
             "sec-mods": sec_head("03", "MENTALIZE GAME MODS", "GAME ENGINEERING // MEMORY PATCHING // PERFORMANCE FIXES",
                                  ribbon=("THUNDERSTORE RELEASES", "46K+ DOWNLOADS", "9 MODS // AS OF DEC 2026"),
                                  alt="03 // Mentalize game mods. Game engineering, memory patching and performance fixes. "
                                      "Thunderstore releases: over 46,000 downloads across 9 mods as of December 2026."),
             "now-building": now_building(),
             "btn-linkedin": button(0, "LINKEDIN", "CONNECT", CYAN, B_LINK),
             "btn-thunderstore": button(1, "THUNDERSTORE", "MOD RELEASES", AMBER, B_BOX),
             "btn-repos": button(2, "GITHUB", "ALL REPOSITORIES", PURPLE, B_REPO)}
    for i, p in enumerate(PROJECTS):
        files["card-" + slug(p[0])] = card(i, *p)
    for r in range(5):
        files["mod-" + slug(MODS_L[r][0])] = mod_slice(r, False, *MODS_L[r])
        files["mod-" + slug(MODS_R[r][0])] = mod_slice(r, True, *MODS_R[r])
    for name, text in files.items():
        with open(os.path.join(HUD, name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    # align="top" removes the text-baseline gap under each image, and a row's images sit on one line with no
    # space between them, so the slices join into one board.
    def img(name, width="100%"):
        return f'<img src="{REL}{name}.svg" width="{width}" align="top" alt="{alt_of(files[name])}" />'

    def row(pairs, widths):
        widths = [widths] * len(pairs) if isinstance(widths, str) else widths
        return "".join(f'<a href="{href}">{img(name, wd)}</a>' for (name, href), wd in zip(pairs, widths))

    L = ["<!-- One board, cut into SVG slices in assets/hud and drawn by tools/build_readme.py. Keep each row on one line",
         "     with no spaces between its images. The text lives in each image's alt and in the block at the bottom. -->",
         '<p align="center">', img("hero"), img("intro"), img("sec-endpoint"), img("sec-tools")]
    for i in range(0, 4, 2):
        L.append(row([("card-" + slug(p[0]), GH + p[0]) for p in PROJECTS[i:i + 2]], "50%"))
    L.append(img("sec-mods"))
    for r in range(5):
        L.append(row([("mod-" + slug(m[0]), GH + m[0]) for m in (MODS_L[r], MODS_R[r])], "50%"))
    L += [img("now-building"),
          row([("btn-linkedin", LINKEDIN), ("btn-thunderstore", "https://thunderstore.io"),
               ("btn-repos", "https://github.com/IsaiahAnson?tab=repositories")],
              [f"{int(w / W * 100000) / 1000}%" for w in BW]),
          "</p>", "", "<details>", "<summary>Plain-text version</summary>", "",
          "**Isaiah Anson** · Endpoint, Mac & MDM Support (Tier 2/3) · Washington, D.C. area · federal IT specialist since 2022 · "
          f"open to Tier 2 and endpoint roles · [LinkedIn]({LINKEDIN})", "",
          "**01 // Endpoint & MDM support**", "",
          "- Apple & mobile: macOS, iPhone & iPad in Microsoft Intune, Apple Business Manager (ABM), zero-touch automated enrollment",
          "- Windows fleet: Windows 10/11, SCCM, Group Policy, BitLocker encryption, VDI & thin clients",
          "- Identity & Microsoft 365: Entra ID, Active Directory, MFA, Conditional Access, smart-card PIV/CAC sign-in, M365 accounts & licensing",
          "", "**02 // AI & IT tools**", ""]
    L += [f"- [{p[0]}]({GH}{p[0]}) ({p[2]}): {p[5]}" for p in PROJECTS]
    L += ["", "**03 // Mentalize game mods** (released on [Thunderstore](https://thunderstore.io))", ""]
    L += [f"- [{m[0]}]({GH}{m[0]}) · {m[2][2]} · {m[3]}: {m[1]}" for m in MODS]
    L += ["", "**Now building:** LagLens, a Risk of Rain 2 frame-time profiler.", "", "</details>", ""]
    readme = "\n".join(L)
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(readme)
    total = sum(len(t.encode()) for t in files.values())
    big = max(files, key=lambda n: len(files[n]))
    print(f"{len(files)} slices, {total / 1024:.0f} KB in all (largest {big} {len(files[big]) / 1024:.0f} KB); "
          f"README {len(readme)} chars")
    if not preview:
        return
    # the README's own HTML inside a GitHub-like profile page, with every image inlined so it opens as one file
    body = readme.split("-->", 1)[1].split("</p>")[0] + "</p>"
    plain = ('<details><summary>Plain-text version</summary><p class="note">Collapsed on the page. Holds the same content as '
             'selectable text with links, for search and screen readers.</p></details>')
    page = PAGE.replace("@@AVATAR@@", avatar_uri(avatar)).replace("@@README@@", body + plain)
    for name, text in files.items():
        uri = "data:image/svg+xml;base64," + base64.b64encode(text.encode()).decode()
        page = page.replace(f'src="{REL}{name}.svg"', f'src="{uri}"')
    with open(preview, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"preview {len(page) / 1024:.0f} KB at {preview}")


PAGE = """<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Profile README preview</title>
<style>
  :root { color-scheme: dark; --bg:#0d1117; --fg:#e6edf3; --muted:#8d96a0; --line:#30363d; --head:#010409; --btn:#21262d; }
  :root[data-theme="light"] { color-scheme: light; --bg:#ffffff; --fg:#1f2328; --muted:#59636e; --line:#d1d9e0; --head:#f6f8fa; --btn:#f6f8fa; }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--bg); color:var(--fg); font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif; }
  header { background:var(--head); border-bottom:1px solid var(--line); padding:14px 32px; display:flex; gap:16px; align-items:center; }
  header span { color:var(--muted); }
  header button { margin-left:auto; font:inherit; color:var(--fg); background:var(--btn); border:1px solid var(--line); border-radius:6px; padding:5px 12px; cursor:pointer; }
  main { max-width:1280px; margin:0 auto; padding:32px; display:flex; gap:24px; align-items:flex-start; }
  aside { flex:0 0 296px; }
  aside img { width:296px; height:296px; border-radius:50%; border:1px solid var(--line); display:block; }
  aside h1 { font-size:24px; line-height:1.25; margin:16px 0 0; }
  aside .login { font-size:20px; font-weight:300; color:var(--muted); }
  aside p { font-size:16px; margin:16px 0; }
  .readme { flex:1; min-width:0; border:1px solid var(--line); border-radius:6px; padding:24px; }
  .readme .path { font:12px ui-monospace,SFMono-Regular,Consolas,monospace; color:var(--muted); margin-bottom:16px; }
  .readme .path b { color:var(--fg); font-weight:400; }
  /* the three rules GitHub applies that matter here: text size, line height, and images capped at the column */
  .markdown-body { font-size:16px; line-height:1.5; }
  .markdown-body p { margin:0 0 16px; }
  .markdown-body img { max-width:100%; height:auto; box-sizing:content-box; }
  .markdown-body summary { cursor:pointer; }
  .note { color:var(--muted); font-size:14px; }
  @media (max-width: 820px) { main { flex-direction:column; padding:16px; } aside { flex:none; } aside img { width:120px; height:120px; } }
</style>
</head>
<body>
<header><strong>IsaiahAnson</strong><span>Preview of the themed profile README (draft, not published)</span>
<button type="button" id="mode">Switch to light page</button></header>
<main>
  <aside>
    <img src="@@AVATAR@@" alt="Profile picture">
    <h1>Mentalize</h1><div class="login">IsaiahAnson</div>
    <p>I build game mods, AI agent tools and IT apps.</p>
  </aside>
  <section class="readme">
    <div class="path">IsaiahAnson / <b>README</b>.md</div>
    <div class="markdown-body">
@@README@@
    </div>
  </section>
</main>
<script>
  const root = document.documentElement, btn = document.getElementById('mode');
  if (location.hash === '#light') { root.dataset.theme = 'light'; btn.textContent = 'Switch to dark page'; }
  btn.addEventListener('click', () => {
    const light = root.dataset.theme !== 'light';
    root.dataset.theme = light ? 'light' : 'dark';
    btn.textContent = light ? 'Switch to dark page' : 'Switch to light page';
  });
</script>
</body>
</html>
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Draws the profile README and the SVG slices it is made of.")
    ap.add_argument("--preview", metavar="FILE", help="also write a one-file preview page here")
    ap.add_argument("--avatar", metavar="FILE", help="profile picture for the preview page (needs Pillow)")
    args = ap.parse_args()
    build(args.preview, args.avatar)
