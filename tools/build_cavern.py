"""Draws the profile README: the glowing panels in assets/cavern and README.md itself.

    python tools/build_cavern.py
    python tools/build_cavern.py --preview preview.html

Needs fontTools (pip install fonttools) and the Windows fonts Bahnschrift, Consolas and Georgia Italic; the lettering
helpers come from build_readme.py. Panels are 860 wide, close to the width GitHub gives a README, so 16px lettering
here is 16px on the page. Anything a reader may want to copy, search or click is real text in README.md as well,
because text inside an image can't be selected. The art in tools/cavern_art is embedded, since a README image can't load
other files.

Download counts come from Thunderstore's package-metrics API on the date in AS_OF. They are typed in below, so update
them when you redraw.
"""
import argparse
import base64
import html
import io
import math
import os
import random
import re

from PIL import Image, ImageDraw

import build_readme as kit
from build_readme import T, P, tw, wrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "tools", "cavern_art")
OUT = os.path.join(ROOT, "assets", "cavern")
REL = "assets/cavern/"
W = 860

MINT, CYAN, BLUE, VIOLET, AMBER, GREEN, CORAL = "#35ffc8", "#22e0ff", "#58a6ff", "#b592ff", "#ffb547", "#48f5a0", "#ff7a66"
INK, SOFT, MUTED = "#f2fbff", "#cfe3ea", "#9db8c4"

AS_OF = "December 12, 2026"
GH = "https://github.com/IsaiahAnson/"
LINKEDIN = "https://linkedin.com/in/isaiah-anson-b6544514b"
TS_GR = "https://thunderstore.io/c/grain-rot/p/Mentalize/"
TS_REPO = "https://thunderstore.io/c/repo/p/Mentalize/"

# repo, icon file in assets/, short line for the journal, line for the table, downloads (None: not on Thunderstore)
GRAIN = [
    ("RotRadarMinimap", "proj-rotradarminimap.png", "Live minimap radar", "Real-time in-game minimap radar", 4422),
    ("CoinBeams", "proj-coinbeams.png", "Light beams over loot", "Loot beams over coins and artifacts", 3517),
    ("RotVitals", "proj-rotvitals.png", "Floating enemy health bars", "Floating enemy health bars", 2583),
    ("RotDurability", "proj-rotdurability.png", "Uses left, plus DPS", "Item durability as uses left, plus DPS", 1366),
    ("GripandFlip", "proj-gripandflip.png", "Rotate held items, 3 axes", "3-axis rotation for held objects", 1315),
    ("RotScaling", "proj-rotscaling.png", "Enemies scale with depth", "Host-side enemy scaling by dungeon level", 797),
]
REPO = [
    ("REPOPerformanceKit", "proj-repoperformancekit.png", "Unity performance switches", "Unity performance switches in one config file", 23709),
    ("REPOPathfinder", "proj-repopathfinder.png", "Glowing trail to extraction", "In-world dot trail to extraction or the truck", 6935),
    ("REPOBlacklist", "proj-repoblacklist.png", "Block items and enemies", "Host-side item, valuable and enemy blacklist", 2380),
]
FA = ("FA-Remaster", "proj-fa-remaster.png", "Fixes and a Lag Watch tool", "Fork with fixes for modded games and a Lag Watch tool", None)
TOOLS = [
    ("AssetManagement", "Next.js · PostgreSQL · CI", "Custody tracking for sensitive equipment: approvals, chain of custody and audit logs. "
     "Tested against a real database in CI; runs on demo data."),
    ("AgenticHQ", "Node.js", "A local dashboard for running AI coding agents, orchestrating routines, tracking usage and mapping workspaces."),
    ("DatabaseBuddy", "Pipedream · Notion · OpenAI", "Scans OneDrive for IT documentation, classifies it with AI and fills structured Notion knowledge bases."),
    ("SecondNature", "HTML · JavaScript", "A single-file learning app with spaced recall, structured memory chunking and trait reinforcement."),
]
TOTAL = sum(m[4] for m in GRAIN + REPO)
STACK = [
    ("Endpoint & MDM", CYAN, ["Intune", "SCCM", "macOS", "iPad"]),
    ("AI & Automation", GREEN, ["Python", "Next.js", "Node.js", "PostgreSQL"]),
    ("Security & Ops", AMBER, ["Entra ID", "BitLocker", "MFA", "PIV/CAC"]),
    ("Game modding", VIOLET, ["C#", "Lua", "Unity", "BepInEx"]),
]
ROADMAP = [("Gameplay", "almost done", 2), ("Final models", "in progress", 1), ("Multiplayer", "next up", 0), ("Extras", "later", 0), ("Release", "later", 0)]

# ------------------------------------------------------------------ shared look
CSS = (
    "@keyframes breathe{50%{opacity:.45}}"
    "@keyframes drift{50%{transform:translate(var(--dx,8px),var(--dy,-12px));opacity:.35}}"
    "@keyframes run{from{stroke-dashoffset:var(--len)}to{stroke-dashoffset:0}}"
    "@keyframes bub{from{transform:translateY(0);opacity:0}25%{opacity:.85}to{transform:translateY(var(--up));opacity:0}}"
    "@keyframes roll{from{transform:translateY(var(--r))}to{transform:translateY(0)}}"
    "@keyframes fill{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
    "@keyframes fillx{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
    "@keyframes sway{50%{transform:rotate(1.4deg)}}"
    ".run,.bub{display:none}"
    "@media (prefers-reduced-motion:no-preference){"
    ".breathe{animation:breathe 5.5s ease-in-out infinite}"
    ".fly{animation:drift 9s ease-in-out infinite}"
    ".run{display:inline;animation:run 5s linear infinite}"
    ".bub{display:inline;animation:bub 5s ease-in infinite}"
    ".roll{animation:roll 2.2s cubic-bezier(.2,.8,.2,1)}"
    ".fill{transform-box:fill-box;transform-origin:50% 100%;animation:fill 2.2s cubic-bezier(.2,.8,.2,1)}"
    ".fillx{transform-box:fill-box;transform-origin:0 50%;animation:fillx 2.2s cubic-bezier(.2,.8,.2,1)}"
    ".sway{transform-box:fill-box;transform-origin:50% 100%;animation:sway 8s ease-in-out infinite}}"
)


def radial(i, c, *stops):
    return f'<radialGradient id="{i}">' + "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, a in stops) + "</radialGradient>"


def linear(i, stops, x2=0, y2=1):
    return (f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}">'
            + "".join(f'<stop offset="{s[0]}" stop-color="{s[1]}"' + (f' stop-opacity="{s[2]}"' if len(s) > 2 else "") + "/>" for s in stops) + "</linearGradient>")


DEFS = (
    linear("bg", [(0, "#0b2a35"), (.5, "#081c27"), (1, "#08131d")])
    + linear("edge", [(0, "#4fd8e6", .75), (.5, "#3f7f96", .4), (1, "#a77bff", .7)], 1, 1)
    + linear("plate", [(0, "#234453"), (.5, "#14303d"), (1, "#0d222d")])
    + linear("glass", [(0, "#ffffff", .09), (.4, "#ffffff", .03), (1, "#ffffff", .015)])
    + linear("thread", [(0, "#5ff3ff", .05), (.7, "#5ff3ff", .4), (1, "#a8fbff", .8)])
    + linear("key", [(0, "#45707f"), (.5, "#1f4150"), (1, "#112a36")])
    + linear("keytop", [(0, "#355a69"), (1, "#16323f")])
    + linear("gold", [(0, "#ffe9ad"), (.45, "#d9a441"), (1, "#85591b")])
    + linear("goldh", [(0, "#7d5418"), (.3, "#ffe9ad"), (.65, "#cf9838"), (1, "#6b4512")], 1, 0)
    + linear("title", [(0, MINT), (.5, "#6fd0ff"), (1, "#c2a0ff")], 1, 0)
    + linear("ember", [(0, "#fff0c2"), (.5, "#ffbe55"), (1, "#ff7d3c")])
    + linear("drum", [(0, "#02080c"), (.22, "#0c2530"), (.5, "#163b49"), (.78, "#0c2530"), (1, "#02080c")])
    + linear("digit", [(0, "#3fd9ea"), (.45, "#9ff8ff"), (1, "#ffffff")])
    + linear("tube", [(0, "#ffffff", .34), (.16, "#ffffff", .07), (.8, "#ffffff", .02), (1, "#ffffff", .2)], 1, 0)
    + "".join(radial("h" + k, c, (0, a), (.45, a * .35), (1, 0))
              for k, c, a in (("T", "#26d8d0", .34), ("C", CYAN, .34), ("V", "#8b5cff", .3), ("A", AMBER, .4), ("G", GREEN, .34), ("W", "#c9fdff", .9), ("F", "#ffc861", .95)))
    + '<filter id="blur2" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    + '<filter id="blur6" x="-40%" y="-60%" width="180%" height="220%"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    + '<filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#000" flood-opacity=".55"/></filter>'
    + '<filter id="shs" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="#2a1705" flood-opacity=".6"/></filter>'
)
HK = {CYAN: "C", GREEN: "G", AMBER: "A", VIOLET: "V", MINT: "T", BLUE: "C"}


def wrapsvg(w, h, body, title, defs=""):
    glyphs = "".join(f'<path id="{gid}" d="{d}"/>' for gid, d in kit.USED.values())
    kit.USED.clear()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}" role="img" aria-label="{html.escape(title)}"><title>{html.escape(title, quote=False)}</title>'
            f'<defs>{DEFS}{defs}{glyphs}</defs><style>{CSS}</style>{body}</svg>\n')


def data_uri(path, w=None):
    im = Image.open(path).convert("RGBA")
    if w and im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=88, method=6)
        return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode(), im.size
    kind = "png" if path.endswith("png") else "webp"
    with open(path, "rb") as f:
        return f"data:image/{kind};base64," + base64.b64encode(f.read()).decode(), im.size


def art(name, x, y, w, flip=False, rot=0, cls="", op=1):
    """A sprite from tools/cavern_art, w wide with its top-left corner at x, y."""
    uri, (iw, ih) = data_uri(os.path.join(ART, name + ".webp"))
    h = w * ih / iw
    t = f"translate({x + w / 2:.1f} {y + h / 2:.1f}) rotate({rot}) scale({-1 if flip else 1} 1)"
    o = f' opacity="{op}"' if op != 1 else ""
    img = f'<image x="{-w / 2:.1f}" y="{-h / 2:.1f}" width="{w}" height="{h:.1f}" xlink:href="{uri}"/>'
    return f'<g transform="{t}"{o}><g class="{cls}">{img}</g></g>' if cls else f'<g transform="{t}"{o}>{img}</g>'


def icon(file, x, y, s, r=10, stroke="#ffffff", so=.35):
    """A mod's own icon with rounded corners."""
    uri, _ = data_uri(os.path.join(ROOT, "assets", file))
    cid = "c" + re.sub(r"\W", "", file)
    return (f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{r}"/></clipPath>'
            f'<image x="{x}" y="{y}" width="{s}" height="{s}" clip-path="url(#{cid})" xlink:href="{uri}"/>'
            f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{r}" fill="none" stroke="{stroke}" stroke-opacity="{so}"/>')


def logo(name, x, y, s):
    """The tool repos' own marks, drawn on a 64px tile."""
    tile = {
        "AssetManagement": '<rect width="64" height="64" rx="14" fill="#1a4480"/><path d="M32 12 50 22v20L32 52 14 42V22zM14 22 32 32 50 22M32 32v20" fill="none" stroke="#fff" stroke-width="4" stroke-linejoin="round"/>',
        "AgenticHQ": '<rect width="64" height="64" rx="14" fill="#1d1533"/><rect x=".75" y=".75" width="62.5" height="62.5" rx="13.5" fill="none" stroke="#a37cff" stroke-opacity=".55" stroke-width="1.5"/>'
                     '<g transform="translate(6.8 6.8) scale(1.05)" fill="none" stroke="#a37cff" stroke-width="3" stroke-linecap="round"><circle cx="24" cy="24" r="7"/><ellipse cx="24" cy="24" rx="20" ry="8" transform="rotate(-24 24 24)" opacity=".7"/><circle cx="41" cy="16" r="2.5" fill="#a37cff" stroke="none"/></g>',
        "DatabaseBuddy": '<rect width="64" height="64" rx="14" fill="#0f3540"/><rect x=".75" y=".75" width="62.5" height="62.5" rx="13.5" fill="none" stroke="#2dd4bf" stroke-opacity=".55" stroke-width="1.5"/>'
                         '<g fill="none" stroke="#2dd4bf" stroke-width="3"><ellipse cx="32" cy="20" rx="15" ry="6"/><path d="M17 20v24a15 6 0 0 0 30 0v-24M17 32a15 6 0 0 0 30 0"/></g>',
        "SecondNature": '<linearGradient id="snT" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6D5CFF"/><stop offset="1" stop-color="#F472B6"/></linearGradient><rect width="64" height="64" rx="14" fill="url(#snT)"/>'
                        '<path d="M32 16 48 32 32 48 16 32ZM32 16V48M16 32H48" fill="none" stroke="#0A0A0E" stroke-opacity=".6" stroke-width="2"/><g fill="#0A0A0E"><circle cx="32" cy="16" r="5"/><circle cx="48" cy="32" r="5"/><circle cx="32" cy="48" r="5"/><circle cx="16" cy="32" r="5"/></g>',
    }[name]
    return f'<g transform="translate({x} {y}) scale({s / 64:.4f})">{tile}</g>'


def bar(x0, x1, y, h, col, cls=""):
    """A glowing level line. A rect, because a filter skips a path whose box has no height."""
    return f'<g filter="url(#blur2)"><rect class="{cls}" x="{x0:.1f}" y="{y - h / 2:.1f}" width="{x1 - x0:.1f}" height="{h}" rx="{h / 2}" fill="{col}"/></g>'


def glowart(name, x, y, w, k="C", **kw):
    """A sprite with its own light around it, slowly breathing."""
    uri, (iw, ih) = data_uri(os.path.join(ART, name + ".webp"))
    h = w * ih / iw
    return (f'<g class="breathe" style="animation-duration:6.5s"><ellipse cx="{x + w / 2:.0f}" cy="{y + h * .42:.0f}" rx="{w * .85:.0f}" ry="{h * .72:.0f}" fill="url(#h{k})"/></g>'
            + art(name, x, y, w, **kw))


def grass(x0, x1, base, tall, seed):
    """Blades along a level edge, tallest in the middle: they hide where a stem meets the ground."""
    r, s = random.Random(seed), []
    n = int((x1 - x0) / 2.6)
    for i in range(n):
        t = (i + r.uniform(0, 1)) / n
        x, h = x0 + (x1 - x0) * t, tall * r.uniform(.45, 1) * (1 - abs(2 * t - 1) ** 2.4 * .75)
        lean, half = r.uniform(-.42, .42) * h, r.uniform(.9, 1.6)
        s.append(f'<path d="M{x - half:.1f} {base}Q{x - half * .4 + lean * .2:.1f} {base - h * .6:.1f} {x + lean:.1f} {base - h:.1f}Q{x + half + lean * .3:.1f} {base - h * .5:.1f} {x + half:.1f} {base}Z" fill="{r.choice(("#0f4a48", "#156b62", "#1f8f7c", "#2fc7a4", "#63f0cf"))}"/>')
    return "".join(s)


def rooted(x, base, w, seed, flip=False):
    """The small mushroom group growing out of a level edge at y = base."""
    return (glowart("pair", x, base + 1.5 - w * .828, w, flip=flip)
            + f'<ellipse cx="{x + w * .5:.0f}" cy="{base}" rx="{w * .5:.0f}" ry="5" fill="url(#hT)"/>' + grass(x + w * .08, x + w * .95, base, w * .15, seed))


def worms(x0, x1, n, longest, seed, y=0):
    """Hanging glow-worm threads: a fine line strung with beads and a bright drop at the end."""
    r = random.Random(seed)
    s = []
    for i in range(n):
        x = x0 + (x1 - x0) * (i + r.uniform(.15, .85)) / n
        ln = longest * r.uniform(.28, 1) ** 1.3
        o = r.uniform(.55, 1)
        s.append(f'<g opacity="{o:.2f}"><path d="M{x:.1f} {y}v{ln:.0f}" stroke="url(#thread)" stroke-width="1"/>'
                 f'<rect x="{x - .5:.1f}" y="{y}" width="1" height="{ln:.0f}" fill="#7ff5ff" opacity=".28"/>'
                 f'<path d="M{x:.1f} {y + 3}v{ln - 4:.0f}" stroke="#b4fcff" stroke-width="2" stroke-linecap="round" stroke-dasharray=".1 {r.choice((6, 7, 9))}" opacity=".75"/>'
                 f'<g class="breathe" style="animation-delay:-{r.uniform(0, 5):.1f}s"><circle cx="{x:.1f}" cy="{y + ln:.0f}" r="10" fill="url(#hW)" opacity=".5"/></g>'
                 f'<path d="M{x:.1f} {y + ln - 7:.0f}c1.4 3.4 2.7 4.8 2.7 7a2.7 2.7 0 0 1-5.4 0c0-2.2 1.3-3.6 2.7-7z" fill="#e6feff"/></g>')
    return "".join(s)


def flies(w, h, n, seed, quiet=(), y0=40):
    """Drifting sparks, kept out of the quiet boxes (x0, y0, x1, y1) that hold lettering."""
    r = random.Random(seed)
    s, tries = [], 0
    while len(s) < n and tries < 400:
        tries += 1
        x, y, k = r.uniform(20, w - 20), r.uniform(y0, h - 16), r.uniform(.6, 1.25)
        if any(a - 14 < x < c + 14 and b - 14 < y < d + 22 for a, b, c, d in quiet):
            continue
        s.append(f'<g class="fly" style="--dx:{r.uniform(-14, 14):.0f}px;--dy:{r.uniform(-18, -5):.0f}px;animation-delay:-{r.uniform(0, 9):.1f}s">'
                 f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{8 * k:.1f}" fill="url(#hF)" opacity=".55"/><circle cx="{x:.0f}" cy="{y:.0f}" r="{1.5 * k:.1f}" fill="#fff0c9"/></g>')
    return "".join(s)


def panel(w, h, body, title, seed=1, glows=(("T", .12, .1, .55), ("V", .92, .95, .6)), threads=None, fireflies=9, defs="", quiet=()):
    """A rounded panel: smooth dark water colours, a few wide soft glows and nothing else behind the content."""
    r = random.Random(seed)
    s = [f'<clipPath id="pc"><rect width="{w}" height="{h}" rx="22"/></clipPath><g clip-path="url(#pc)"><rect width="{w}" height="{h}" fill="url(#bg)"/>']
    for k, x, y, sz in glows:
        s.append(f'<ellipse cx="{x * w:.0f}" cy="{y * h:.0f}" rx="{sz * w:.0f}" ry="{sz * w * .62:.0f}" fill="url(#h{k})"/>')
    for _ in range(6):
        s.append(f'<circle cx="{r.uniform(0, w):.0f}" cy="{r.uniform(0, h):.0f}" r="{r.uniform(26, 70):.0f}" fill="url(#h{r.choice("TCV")})" opacity="{r.uniform(.16, .34):.2f}"/>')
    if threads:
        s.append(worms(*threads))
    s.append(flies(w, h, fireflies, seed + 9, quiet))
    s.append(f'{body}</g><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="21" fill="none" stroke="url(#edge)" stroke-width="1.6"/>')
    return wrapsvg(w, h, "".join(s), title, defs)


def plate(x, y, num, text, size=23, sub=None):
    """The chamfered title plate."""
    a, b = f"{num} // ", text
    wa, wb = tw(a, size, 700, .4), tw(b, size, 700, .4)
    w, h, c = wa + wb + 46, 46, 12
    d = f"M{x + c} {y}H{x + w - c}L{x + w} {y + c}V{y + h - c}L{x + w - c} {y + h}H{x + c}L{x} {y + h - c}V{y + c}Z"
    i = f"M{x + c + 2} {y + 5}H{x + w - c - 2}L{x + w - 5} {y + c + 2}V{y + h - c - 2}L{x + w - c - 2} {y + h - 5}H{x + c + 2}L{x + 5} {y + h - c - 2}V{y + c + 2}Z"
    s = (f'<path d="{d}" fill="url(#plate)" stroke="#6fb3c2" stroke-width="1.5" filter="url(#sh)"/><path d="{i}" fill="none" stroke="#9fe9f5" stroke-opacity=".22"/>'
         + T(x + 22, y + 31, a, size, CYAN, 700, ls=.4) + T(x + 22 + wa, y + 31, b, size, INK, 700, ls=.4))
    if sub:
        s += T(x + w + 18, y + 30, sub, 17, MUTED, 500, ls=.3)
    return s


def card(x, y, w, h, acc, r=16, fill="#0a1c26", fo=.72):
    k = HK.get(acc, "C")
    cid = f"k{int(x)}_{int(y)}"
    return (f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" fill-opacity="{fo}" filter="url(#sh)"/>'
            f'<g clip-path="url(#{cid})"><ellipse cx="{x + w * .1:.0f}" cy="{y}" rx="{w * .62:.0f}" ry="{h * .95:.0f}" fill="url(#h{k})" opacity=".75"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#glass)"/></g>'
            f'<rect x="{x + .7}" y="{y + .7}" width="{w - 1.4}" height="{h - 1.4}" rx="{r - .7}" fill="none" stroke="{acc}" stroke-opacity=".6" stroke-width="1.4"/>'
            f'<path d="M{x + r} {y + 2}H{x + w - r}" stroke="#fff" stroke-opacity=".28"/>')


def chip(x, y, label, acc, size=17, h=34, w=None):
    tx = tw(label, size, 600, .2)
    w = w or tx + 28
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="#06141c" fill-opacity=".85" stroke="{acc}" stroke-opacity=".7" stroke-width="1.2"/>'
            f'<path d="M{x + h / 2:.1f} {y + 1.8}H{x + w - h / 2:.1f}" stroke="#fff" stroke-opacity=".2"/>'
            + T(x + w / 2, y + h / 2 + size * .36, label, size, INK, 600, "middle", .2)), w


# ------------------------------------------------------------------ header
def header():
    h = 400
    b = [f'<ellipse cx="{W / 2}" cy="128" rx="420" ry="120" fill="url(#hC)" opacity=".75"/>',
         art("name", -26, 12, 912),
         ]
    role = "Endpoint, Mac & MDM Support"
    b.append(T(W / 2, 272, role, 31, INK, 700, "middle", .6))
    b.append(T(W / 2, 303, "Tier 2/3  ·  federal IT since 2022 (DOE, Treasury)", 19, SOFT, 500, "middle", .3))
    t1, t2 = "Open to Tier 2 & endpoint roles", "Washington, D.C. area"
    w1 = tw(t1, 18.5, 700, .2) + 52
    x = W / 2 - w1 / 2
    b.append(f'<rect x="{x:.1f}" y="325" width="{w1:.1f}" height="40" rx="20" fill="#06231f" fill-opacity=".9" stroke="{GREEN}" stroke-width="1.4"/>'
             f'<g class="breathe"><circle cx="{x + 22:.1f}" cy="345" r="13" fill="url(#hG)"/></g><circle cx="{x + 22:.1f}" cy="345" r="5" fill="{GREEN}"/>'
             + T(x + 36, 351.5, t1, 18.5, "#d9ffec", 700, ls=.2))
    b.append(glowart("trio", 22, 212, 152))
    b.append(glowart("sprouts", 160, 330, 64))
    b.append(glowart("lotus", 634, 222, 212, "A"))
    alt = (f"Isaiah Anson. {role}, Tier 2/3. Federal IT since 2022 (DOE, Treasury). {t1}. "
           "The name is set in glowing glass letters above bioluminescent mushrooms and a lotus.")
    return panel(W, h, "".join(b), alt, 3, (("T", .5, .05, .62), ("V", .95, .8, .42), ("C", .04, .95, .36)), (14, W - 14, 30, 64, 5), 12, quiet=[(180, 70, 640, 400)]), alt


# ------------------------------------------------------------------ core stack
def ico(kind, col):
    g = {
        "device": '<rect x="-17" y="-14" width="26" height="18" rx="2.5"/><path d="M-21 9H5"/><rect x="8" y="-4" width="12" height="19" rx="2.5" fill="#0a1c26"/><path d="M13 11h2"/>',
        "chip": '<rect x="-11" y="-11" width="22" height="22" rx="4"/><rect x="-4.5" y="-4.5" width="9" height="9" rx="2"/><path d="M-6 -11v-6M0 -11v-6M6 -11v-6M-6 17v-6M0 17v-6M6 17v-6M-17 -6h6M-17 0h6M-17 6h6M11 -6h6M11 0h6M11 6h6"/>',
        "shield": '<path d="M0 -18 15 -12V0C15 9 8 15 0 19C-8 15 -15 9 -15 0V-12Z"/><path d="M-6.5 0l4.8 5L7 -5"/>',
        "pad": '<path d="M-11 -10H11C18 -10 20 -2 20 5C20 14 13 14 9 7H-9C-13 14 -20 14 -20 5C-20 -2 -18 -10 -11 -10Z"/><path d="M-10 -5v8M-14 -1h8"/><circle cx="8" cy="-3.5" r="1.4" fill="currentColor"/><circle cx="12.5" cy="1" r="1.4" fill="currentColor"/>',
    }[kind]
    return f'<g fill="none" stroke="{col}" color="{col}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" filter="url(#blur2)">{g}</g>'


def core():
    h, cw, ch = 452, 388, 156
    xs, ys = (28, W - 28 - cw), (92, 92 + ch + 24)
    cx, cy = W / 2, ys[0] + ch + 12
    b = [plate(28, 24, "CORE", "Stack", sub="what I run, build and secure")]
    kinds = ["device", "chip", "shield", "pad"]
    # living roots: light runs from the core out to each card
    for i, (name, acc, items) in enumerate(STACK):
        x, y = xs[i % 2], ys[i // 2]
        sx, sy = (-1 if i % 2 == 0 else 1), (-1 if i // 2 == 0 else 1)
        d = f"M{cx} {cy}C{cx} {cy + sy * 40} {cx + sx * 3} {cy + sy * 62} {cx + sx * 24} {cy + sy * 78}"
        b.append(f'<path d="{d}" fill="none" stroke="{acc}" stroke-width="7" stroke-opacity=".16" stroke-linecap="round"/>'
                 f'<path d="{d}" fill="none" stroke="{acc}" stroke-width="2.4" stroke-opacity=".8" stroke-linecap="round"/>'
                 f'<path class="run" style="--len:100;animation-duration:3.6s;animation-delay:-{i * .9}s" pathLength="100" d="{d}" fill="none" stroke="#fff" stroke-width="3" stroke-dasharray="9 91" stroke-linecap="round" filter="url(#blur2)"/>')
    for i, (name, acc, items) in enumerate(STACK):
        x, y = xs[i % 2], ys[i // 2]
        b.append(card(x, y, cw, ch, acc, 18))
        mx, my = x + 46, y + 45
        hexa = " ".join(f"{mx + 27 * math.cos(math.pi / 6 + k * math.pi / 3):.1f},{my + 27 * math.sin(math.pi / 6 + k * math.pi / 3):.1f}" for k in range(6))
        b.append(f'<g class="breathe" style="animation-delay:-{i * 1.3}s"><circle cx="{mx}" cy="{my}" r="46" fill="url(#h{HK[acc]})"/></g>'
                 f'<polygon points="{hexa}" fill="#07161e" stroke="{acc}" stroke-width="2" stroke-linejoin="round"/>'
                 f'<g transform="translate({mx} {my}) scale(.86)">{ico(kinds[i], acc)}</g>')
        b.append(T(x + 88, y + 54, name, 25, INK, 700, ls=.3))
        ws = [tw(t, 17, 600, .2) + 26 for t in items]
        gap = min(10, (cw - 36 - sum(ws)) / 3)
        px = x + 18
        for t, w in zip(items, ws):
            b.append(chip(px, y + 99, t, acc, 17, 36, w)[0])
            px += w + gap
    b.append(f'<g class="breathe"><circle cx="{cx}" cy="{cy}" r="46" fill="url(#hC)"/></g><circle cx="{cx}" cy="{cy}" r="10" fill="#0b2a35" stroke="#bdfbff" stroke-width="2"/><circle cx="{cx}" cy="{cy}" r="5" fill="#eaffff" filter="url(#blur2)"/>')
    b.append(rooted(738, 92, 96, 3))
    b.append(art("tri2", 640, 20, 84, rot=12))
    alt = "Core stack. " + " ".join(f"{n}: {', '.join(i)}." for n, _, i in STACK)
    return panel(W, h, "".join(b), alt, 11, (("C", .5, .58, .5), ("T", .05, 0, .45), ("V", .95, .95, .45)), None, 10, quiet=[(28, 92, 416, 424), (444, 92, 832, 424), (28, 20, 440, 74)]), alt


# ------------------------------------------------------------------ 01 endpoint
def endpoint():
    h = 452
    keys = [("macOS", GREEN, '<rect x="-20" y="-16" width="40" height="26" rx="3"/><path d="M-27 16H27"/>'),
            ("iPad", CYAN, '<rect x="-13" y="-19" width="26" height="38" rx="4"/><path d="M-3 14h6"/>'),
            ("Intune", BLUE, '<path d="M-14 13a10 10 0 0 1 1-20a13 13 0 0 1 25 4a8.5 8.5 0 0 1-1 16z"/><path d="M-6 2l4.5 4.5L8 -3"/>'),
            ("Entra ID", VIOLET, '<path d="M0 -20L20 0L0 20L-20 0Z"/><path d="M0 -20L8 0L0 20M-20 0H20"/>'),
            ("BitLocker", CYAN, '<rect x="-15" y="-4" width="30" height="22" rx="4"/><path d="M-8 -4v-7a8 8 0 0 1 16 0v7M0 5v5"/>')]
    b = [plate(28, 24, "01", "Endpoint & MDM support")]
    kw, kh, gap, y0 = 138, 122, 22, 96
    x0 = (W - 5 * kw - 4 * gap) / 2
    tx, ty, tW, tH = 60, 350, W - 120, 66
    for i, (name, acc, g) in enumerate(keys):
        x = x0 + i * (kw + gap)
        c = x + kw / 2
        e = W / 2 + (i - 2) * 26
        ym = y0 + kh + (42 if i in (0, 4) else 26)
        d = (f"M{c} {y0 + kh - 4}V{ym + 18}" + (f"Q{c} {ym + 34} {c + (16 if e > c else -16)} {ym + 34}H{e - (16 if e > c else -16)}Q{e} {ym + 34} {e} {ym + 50}" if abs(e - c) > 1 else "") + f"V{ty + 3}")
        b.append(f'<path d="{d}" fill="none" stroke="#03090d" stroke-width="9"/><path d="{d}" fill="none" stroke="{acc}" stroke-width="7" stroke-opacity=".22"/>'
                 f'<path d="{d}" fill="none" stroke="{acc}" stroke-width="2.6"/>'
                 f'<path class="run" style="--len:100;animation-duration:4.2s;animation-delay:-{i * .8}s" pathLength="100" d="{d}" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-dasharray="6 94" filter="url(#blur2)"/>')
    for i, (name, acc, g) in enumerate(keys):
        x = x0 + i * (kw + gap)
        b.append(f'<rect x="{x}" y="{y0 + 8}" width="{kw}" height="{kh}" rx="18" fill="#02070a" opacity=".7"/>'
                 f'<rect x="{x}" y="{y0}" width="{kw}" height="{kh}" rx="18" fill="url(#key)" stroke="#a9d7e2" stroke-opacity=".6" stroke-width="1.3"/>'
                 f'<rect x="{x + 7}" y="{y0 + 6}" width="{kw - 14}" height="{kh - 20}" rx="13" fill="url(#keytop)" stroke="#d9f9ff" stroke-opacity=".3"/>'
                 f'<path d="M{x + 22} {y0 + 8.5}H{x + kw - 22}" stroke="#fff" stroke-opacity=".45" stroke-linecap="round"/>'
                 f'<ellipse cx="{x + kw / 2}" cy="{y0 + 46}" rx="52" ry="40" fill="url(#h{HK[acc]})" opacity=".8"/>'
                 + bar(x + 34, x + kw - 34, y0 + kh - 6.5, 3.4, acc) +
                 f'<g transform="translate({x + kw / 2} {y0 + 45})" fill="none" stroke="#f4feff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" filter="url(#blur2)">{g}</g>'
                 + T(x + kw / 2, y0 + 92, name, 20, INK, 700, "middle", .2))
    b.append(f'<rect x="{tx}" y="{ty}" width="{tW}" height="{tH}" rx="14" fill="#030b0f" stroke="{CYAN}" stroke-width="1.8" filter="url(#blur6)"/>'
             f'<rect x="{tx + 4}" y="{ty + 4}" width="{tW - 8}" height="{tH - 8}" rx="11" fill="none" stroke="{CYAN}" stroke-opacity=".2"/>')
    line = "> zero-touch enrollment: ready to sign in"
    b.append(T(tx + 24, ty + 41, line, 22, "#7dffbf", 700, font="m"))
    cx = tx + 30 + tw(line, 22, 700, 0, "m")
    b.append(f'<rect class="breathe" style="animation-duration:1.6s" x="{cx:.0f}" y="{ty + 22}" width="11" height="24" fill="#7dffbf"/>')
    b.append(art("wing", 712, 6, 126))
    b.append(art("tri", 4, 248, 104, rot=-8))
    b.append(rooted(736, 350, 100, 5))
    alt = "01 // Endpoint and MDM support. macOS, iPad, Intune, Entra ID and BitLocker feed one zero-touch enrollment line."
    return panel(W, h, "".join(b), alt, 21, (("T", .1, .05, .5), ("C", .5, .9, .55), ("V", 1, .3, .4)), None, 9, quiet=[(28, 20, 820, 235), (60, 345, 800, 420)]), alt


# ------------------------------------------------------------------ 02 tools
def tools():
    h = 520
    b = [plate(28, 24, "02", "AI & IT tools")]
    tw_, gap, y = 192, 12, 92
    for i, (name, _, _) in enumerate(TOOLS):
        x, on = 28 + i * (tw_ + gap), i == 0
        b.append(f'<rect x="{x}" y="{y}" width="{tw_}" height="52" rx="13" fill="{"#0d3440" if on else "#0a1c26"}" fill-opacity=".95" stroke="{CYAN if on else "#4d7a89"}" stroke-width="{1.8 if on else 1.2}"/>'
                 + (bar(x + 16, x + tw_ - 16, y + 48.5, 3, CYAN) if on else "")
                 + logo(name, x + 11, y + 10, 32) + T(x + 52, y + 32.5, name, 17, INK if on else SOFT, 700))
    wx, wy, ww, wh = 28, 158, W - 56, 334
    b.append(card(wx, wy, ww, wh, CYAN, 18, "#06131b", .9))
    b.append(logo("AssetManagement", wx + 20, wy + 18, 46))
    b.append(T(wx + 80, wy + 40, "AssetManagement", 25, MINT, 700, ls=.2) + T(wx + 80, wy + 63, "IT asset custody dashboard", 17.5, SOFT, 500))
    px = wx + ww - 20
    for t, acc in (("CI tested", GREEN), ("PostgreSQL", CYAN), ("Next.js", "#dfeef4")):
        w = tw(t, 16, 600, .2) + 28
        px -= w
        b.append(chip(px, wy + 24, t, acc, 16, 33, w)[0])
        px -= 9
    cy, ch = wy + 84, 190
    c1, c2, c3 = wx + 20, wx + 280, wx + 540
    cw = 244
    for x, t in ((c1, "Custody inventory"), (c2, "Approval workflow"), (c3, "Audit log")):
        b.append(f'<rect x="{x}" y="{cy}" width="{cw}" height="{ch}" rx="13" fill="#0c222d" fill-opacity=".9" stroke="#4d8ea0" stroke-opacity=".55"/><rect x="{x}" y="{cy}" width="{cw}" height="{ch}" rx="13" fill="url(#glass)"/>'
                 + T(x + 16, cy + 29, t, 18.5, INK, 700))
    # inventory: a trend, bars and a ring
    pts = [(0, 34), (24, 24), (46, 30), (70, 14), (96, 20), (122, 4)]
    line = "M" + "L".join(f"{c1 + 16 + a} {cy + 52 + v}" for a, v in pts)
    b.append(f'<path d="{line}L{c1 + 138} {cy + 96}H{c1 + 16}Z" fill="{CYAN}" opacity=".13"/><path d="{line}" fill="none" stroke="{CYAN}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" filter="url(#blur2)"/>')
    for k, v in enumerate((26, 44, 34, 58, 48, 66)):
        b.append(f'<rect class="fill" x="{c1 + 18 + k * 21}" y="{cy + 174 - v}" width="13" height="{v}" rx="3" fill="{BLUE if k % 2 else CYAN}"/>')
    cxr, cyr, R = c1 + 194, cy + 118, 34
    C = 2 * math.pi * R
    b.append(f'<circle cx="{cxr}" cy="{cyr}" r="{R}" fill="none" stroke="#17414c" stroke-width="11"/><circle cx="{cxr}" cy="{cyr}" r="{R}" fill="none" stroke="{GREEN}" stroke-width="11" stroke-linecap="round" stroke-dasharray="{C * .72:.0f} {C:.0f}" transform="rotate(-90 {cxr} {cyr})" filter="url(#blur2)"/>')
    # approvals: request, approve, check out
    for k, (t, acc, done) in enumerate((("Request", GREEN, 1), ("Approve", GREEN, 1), ("Check out", AMBER, 0))):
        yy = cy + 64 + k * 46
        if k < 2:
            b.append(f'<path d="M{c2 + 32} {yy + 13}v20" stroke="{GREEN}" stroke-opacity=".6" stroke-width="2"/>')
        b.append(f'<circle cx="{c2 + 32}" cy="{yy}" r="13" fill="#07161e" stroke="{acc}" stroke-width="2.2"/>'
                 + (f'<path d="M{c2 + 26} {yy}l4.5 4.5l8 -9" fill="none" stroke="{acc}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>' if done else f'<circle class="breathe" cx="{c2 + 32}" cy="{yy}" r="5" fill="{acc}"/>')
                 + T(c2 + 56, yy + 6, t, 17.5, INK, 600)
                 + f'<rect x="{c2 + 150}" y="{yy - 4}" width="76" height="8" rx="4" fill="#17414c"/><rect class="fillx" x="{c2 + 150}" y="{yy - 4}" width="{76 if done else 34}" height="8" rx="4" fill="{acc}"/>')
    for k, (t, acc) in enumerate((("Checked out", GREEN), ("Approved", GREEN), ("Returned", CYAN), ("Flagged", CORAL))):
        yy = cy + 60 + k * 35
        b.append((f'<path d="M{c3 + 16} {yy - 17.5}h{cw - 32}" stroke="#4d8ea0" stroke-opacity=".3"/>' if k else "")
                 + f'<rect x="{c3 + 18}" y="{yy - 8}" width="16" height="16" rx="4" fill="none" stroke="{SOFT}" stroke-opacity=".7" stroke-width="1.6"/>'
                 + T(c3 + 46, yy + 6, t, 17, SOFT, 600) + f'<circle cx="{c3 + cw - 24}" cy="{yy}" r="12" fill="url(#h{HK.get(acc, "A")})"/><circle cx="{c3 + cw - 24}" cy="{yy}" r="5.5" fill="{acc}"/>')
    b.append(T(wx + 20, wy + wh - 22, "Every handoff approved, logged and traceable. Shown with demo data.", 17.5, SOFT, 500))
    b.append(rooted(706, 92, 98, 11, flip=True))
    b.append(glowart("sprouts", 548, 38, 66) + grass(554, 610, 92, 9, 14))
    alt = ("02 // AI and IT tools: AssetManagement, AgenticHQ, DatabaseBuddy and SecondNature. The open tab shows AssetManagement, an IT asset custody dashboard "
           "with inventory, approval workflow and audit log, built with Next.js and PostgreSQL. Illustration with demo data.")
    return panel(W, h, "".join(b), alt, 31, (("T", .9, .02, .5), ("C", .1, .9, .5), ("V", .95, .95, .45)), None, 8, quiet=[(28, 20, 832, 492)]), alt


# ------------------------------------------------------------------ 03 mods journal
BROWN, BROWN2 = "#3a2412", "#6a4724"


def journal():
    h = 742
    b = [plate(28, 24, "03", "Mentalize game mods")]
    jx, jy, jw = 25, 92, 810
    b.append(f'<ellipse cx="{W / 2}" cy="{jy + 300}" rx="470" ry="350" fill="url(#hA)" opacity=".28"/><g filter="url(#sh)">{art("journal", jx, jy, jw)}</g>')
    jh = jw * 1180 / 1620
    b.append(f'<rect x="{jx + 11}" y="{jy + 11}" width="{jw - 22}" height="{jh - 22:.0f}" rx="15" fill="none" stroke="#e2b777" stroke-opacity=".75" stroke-width="1.6" stroke-dasharray="7 5"/>')
    mid = jx + jw / 2
    for k in range(4):
        y = jy + 92 + k * 134
        b.append(f'<circle cx="{mid - 22}" cy="{y}" r="5" fill="#2a1a0c"/><circle cx="{mid + 22}" cy="{y}" r="5" fill="#2a1a0c"/>'
                 f'<path d="M{mid - 22} {y}C{mid - 18} {y - 22} {mid + 18} {y - 22} {mid + 22} {y}" fill="none" stroke="#3b2508" stroke-width="8" stroke-linecap="round"/>'
                 f'<path d="M{mid - 22} {y}C{mid - 18} {y - 22} {mid + 18} {y - 22} {mid + 22} {y}" fill="none" stroke="url(#goldh)" stroke-width="5.4" stroke-linecap="round"/>')

    def heading(x, y, t, right, acc):
        room = 330 - tw(right, 16.5, 600) - 14
        size = min(31, 31 * room / tw(t, 31, font="i"))
        s = T(x, y, t, size, BROWN, font="i")
        s += T(x + 330, y - 2, right, 16.5, BROWN2, 600, "end")
        return s + f'<path d="M{x} {y + 11}c60 -4 120 5 180 0s100 -4 150 0" fill="none" stroke="{acc}" stroke-width="2.4" stroke-linecap="round" opacity=".75"/>'

    def entry(x, y, m, rot):
        name, file, short, _, n = m
        s = (f'<g transform="rotate({rot} {x + 33} {y + 33})"><rect x="{x}" y="{y}" width="66" height="66" rx="3" fill="#fffaf0" filter="url(#shs)"/>'
             + icon(file, x + 5, y + 5, 56, 3, "#000", .3)
             + f'<rect x="{x + 18}" y="{y - 7}" width="30" height="13" fill="#e9cf8d" fill-opacity=".85" transform="rotate({-rot * 2} {x + 33} {y})"/></g>')
        size = 21 if tw(name, 21, 700) < 250 else 20
        s += T(x + 82, y + 30, name, size, BROWN, 700) + T(x + 82, y + 54, short, 18.5, "#4f331a", font="i")
        return s

    lx, rx, top = jx + 40, mid + 34, jy + 64
    b.append(heading(lx, top, "Grain Rot", "UE4SS · Lua", "#1f8f78"))
    for k, m in enumerate(GRAIN):
        b.append(entry(lx, top + 28 + k * 78, m, (-2.2, 1.6, -1.2, 2, -1.8, 1.2)[k]))
    b.append(heading(rx, top, "R.E.P.O.", "BepInEx · C#", "#c0601d"))
    for k, m in enumerate(REPO):
        b.append(entry(rx, top + 28 + k * 78, m, (1.6, -1.8, 1.4)[k]))
    y2 = top + 28 + 3 * 78 + 44
    b.append(heading(rx, y2, "Supreme Commander", "C++ · Lua", "#3a66a8"))
    b.append(entry(rx, y2 + 28, FA, -1.6))
    nx, ny = rx + 12, y2 + 112
    b.append(f'<g transform="rotate(-2 {nx + 80} {ny + 40})"><rect x="{nx}" y="{ny}" width="188" height="74" fill="#ffe680" filter="url(#shs)"/><path d="M{nx} {ny}h188v12h-188z" fill="#f2cf52" opacity=".6"/>'
             + T(nx + 14, ny + 37, "9 mods released", 21, BROWN, font="i") + T(nx + 14, ny + 61, f"{TOTAL // 1000}K+ downloads", 21, "#a2431a", font="i") + "</g>")
    b.append(art("wing", 722, 34, 118, rot=6))
    b.append(rooted(692, 741, 138, 8))
    b.append(art("tri", 2, 618, 104, rot=-14))
    names = lambda ms: ", ".join(m[0] for m in ms)
    alt = (f"03 // Mentalize game mods, as a field journal. Grain Rot: {names(GRAIN)}. R.E.P.O.: {names(REPO)}. "
           f"Supreme Commander: FA-Remaster. A note reads: 9 mods released, {TOTAL // 1000}K+ downloads.")
    return panel(W, h, "".join(b), alt, 41, (("T", .08, .03, .5), ("A", .5, .55, .55), ("V", .95, .98, .45)), None, 14), alt


# ------------------------------------------------------------------ downloads
SHORT = {"REPOPerformanceKit": ("Performance", "Kit"), "REPOPathfinder": ("REPO", "Pathfinder"), "RotRadarMinimap": ("Rot Radar", "Minimap"), "CoinBeams": ("Coin", "Beams"),
         "RotVitals": ("Rot", "Vitals"), "REPOBlacklist": ("REPO", "Blacklist"), "RotDurability": ("Rot", "Durability"), "GripandFlip": ("Grip and", "Flip"), "RotScaling": ("Rot", "Scaling")}


def downloads():
    h = 640
    mods = sorted(GRAIN + REPO, key=lambda m: -m[4])
    b = [plate(28, 24, "THUNDERSTORE", "Downloads")]
    # the counter: glass drums with a lit digit on each
    digits = f"{TOTAL:,}"
    cw, dh, gap = 66, 96, 9
    total_w = sum(cw if c.isdigit() else 22 for c in digits) + gap * (len(digits) - 1)
    x, y = 40, 96
    b.append(f'<rect x="{x - 12}" y="{y - 12}" width="{total_w + 24}" height="{dh + 24}" rx="18" fill="#03090d" stroke="url(#goldh)" stroke-width="3" filter="url(#sh)"/>')
    for i, c in enumerate(digits):
        if not c.isdigit():
            b.append(f'<path d="M{x + 9} {y + dh - 20}h7l-5 15h-5z" fill="#8ff5ff" filter="url(#blur2)"/>')
            x += 22 + gap
            continue
        v = int(c)
        b.append(f'<clipPath id="o{i}"><rect x="{x}" y="{y}" width="{cw}" height="{dh}" rx="9"/></clipPath><g clip-path="url(#o{i})"><rect x="{x}" y="{y}" width="{cw}" height="{dh}" fill="url(#drum)"/>'
                 f'<ellipse cx="{x + cw / 2}" cy="{y + dh / 2}" rx="46" ry="42" fill="url(#hC)"/><g class="roll" style="--r:{v * dh}px;animation-duration:{1.6 + i * .28:.2f}s">')
        for k in range(-1, v + 1):
            p, pw = P(0, 0, str((v - k) % 10) if k >= 0 else str((v + 1) % 10), 78, "url(#digit)", 700, wd=90)
            b.append(f'<g transform="translate({x + cw / 2 - pw / 2:.1f} {y + dh / 2 + 28 - k * dh})">{p}</g>')
        b.append(f'</g><rect x="{x}" y="{y}" width="{cw}" height="{dh}" fill="url(#drumshade)"/><path d="M{x} {y + dh / 2}H{x + cw}" stroke="#000" stroke-opacity=".28"/></g>'
                 f'<rect x="{x + .7}" y="{y + .7}" width="{cw - 1.4}" height="{dh - 1.4}" rx="8.4" fill="none" stroke="#7fdfee" stroke-opacity=".5" stroke-width="1.3"/>')
        x += cw + gap
    ix = x + 26
    b.append(T(ix, 130, "downloads", 30, INK, 700, ls=.3) + T(ix, 157, "across 9 published mods", 18.5, SOFT, 500)
             + T(ix, 181, f"as of {AS_OF}", 16.5, MUTED, 500))
    # the road to 50K
    goal = 50000
    bx, by, bw = 40, 232, W - 80
    f = TOTAL / goal
    b.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="22" rx="11" fill="#03090d" stroke="#6fb3c2" stroke-opacity=".8" stroke-width="1.4"/>'
             f'<clipPath id="road"><rect x="{bx + 3}" y="{by + 3}" width="{bw - 6}" height="16" rx="8"/></clipPath><g clip-path="url(#road)"><rect class="fillx" x="{bx + 3}" y="{by + 3}" width="{(bw - 6) * f:.1f}" height="16" fill="url(#road_g)"/>'
             f'<path d="M{bx + 8} {by + 7}H{bx + (bw - 6) * f:.0f}" stroke="#fff" stroke-opacity=".5" stroke-width="2" stroke-linecap="round"/></g>'
             f'<g class="breathe"><circle cx="{bx + 3 + (bw - 6) * f:.1f}" cy="{by + 11}" r="24" fill="url(#hF)"/></g><circle cx="{bx + 3 + (bw - 6) * f:.1f}" cy="{by + 11}" r="6" fill="#fff4d2"/>')
    b.append(T(bx + 2, by + 46, f"{f * 100:.0f}% of the way to the next milestone", 17, SOFT, 600) + T(bx + bw - 2, by + 46, "50,000", 18, AMBER, 700, "end"))
    # spore vials, one per mod, all on the same scale
    top, full, scale = 340, 176, 24000
    pitch, vw = (W - 64) / 9, 50
    base = top + full
    for v in (10000, 20000):
        yy = base - full * v / scale
        b.append(f'<path d="M34 {yy:.1f}H{W - 26}" stroke="#9fe9f5" stroke-opacity=".2" stroke-dasharray="3 6"/>' + T(W - 28, yy - 6, f"{v // 1000}K", 15, MUTED, 600, "end"))
    rack = lambda yy: (f'<rect x="26" y="{yy}" width="{W - 52}" height="11" rx="5.5" fill="url(#gold)"/><path d="M32 {yy + 2.5}H{W - 32}" stroke="#fff6d8" stroke-opacity=".7"/>')
    b.append(f'<g opacity=".5">{rack(top + 62)}</g>')
    for i, m in enumerate(mods):
        name, file, _, _, n = m
        cx = 32 + pitch * (i + .5)
        x = cx - vw / 2
        gr = m in GRAIN
        acc, gid, hk = (AMBER, "liqA", "A") if not gr else (MINT, "liqT", "T")
        tube = f"M{x} {top}V{base - 14}Q{x} {base} {x + 14} {base}H{x + vw - 14}Q{x + vw} {base} {x + vw} {base - 14}V{top}Z"
        lh = full * n / scale
        sy = base - lh
        b.append(f'<ellipse cx="{cx:.1f}" cy="{base - lh / 2:.1f}" rx="62" ry="{lh / 2 + 34:.1f}" fill="url(#h{hk})" opacity=".85"/>'
                 f'<clipPath id="t{i}"><path d="{tube}"/></clipPath><path d="{tube}" fill="#04121a" fill-opacity=".72"/>'
                 f'<g clip-path="url(#t{i})"><g class="fill"><rect x="{x}" y="{sy:.1f}" width="{vw}" height="{lh:.1f}" fill="url(#{gid})"/>'
                 f'<ellipse cx="{cx:.1f}" cy="{sy:.1f}" rx="{vw / 2}" ry="{min(5, lh / 2):.1f}" fill="#fffbe8" opacity=".75"/></g>')
        r = random.Random(i + 5)
        for _ in range(min(6, int(lh // 14))):
            bx_, rr = r.uniform(x + 10, x + vw - 10), r.uniform(1.6, 3.6)
            yy = r.uniform(sy + lh * .55, base - 8)
            b.append(f'<circle class="bub" style="--up:{sy - yy + 6:.0f}px;animation-delay:-{r.uniform(0, 5):.1f}s;animation-duration:{r.uniform(3.6, 6):.1f}s" cx="{bx_:.1f}" cy="{yy:.1f}" r="{rr:.1f}" fill="#fff" fill-opacity=".8"/>')
            b.append(f'<circle cx="{r.uniform(x + 10, x + vw - 10):.1f}" cy="{r.uniform(sy + 8, base - 8):.1f}" r="{rr * .7:.1f}" fill="#fff" opacity=".35"/>')
        b.append(f'</g><path d="{tube}" fill="url(#tube)"/><path d="{tube}" fill="none" stroke="#c9f6ff" stroke-opacity=".75" stroke-width="1.6"/>'
                 f'<path d="M{x + 8} {top + 12}V{base - 22}" stroke="#fff" stroke-opacity=".5" stroke-width="3" stroke-linecap="round"/>'
                 f'<rect x="{x - 5}" y="{top - 8}" width="{vw + 10}" height="11" rx="5.5" fill="#12333f" stroke="#c9f6ff" stroke-opacity=".75" stroke-width="1.4"/>')
        b.append(T(cx, top - 18, f"{n:,}", 18.5, "#fff3d6" if not gr else "#dcfff4", 700, "middle"))
        b.append(icon(file, cx - 22, base + 22, 44, 9, acc, .9))
        for k, t in enumerate(SHORT[name]):
            b.append(T(cx, base + 85 + k * 17, t, 15, SOFT, 600, "middle"))
    b.append(rack(base + 4))
    ky = 44
    for t, acc in (("R.E.P.O.", AMBER), ("Grain Rot", MINT)):
        b.append(f'<circle cx="{(W - 222) if acc == AMBER else (W - 122)}" cy="{ky + 3}" r="7" fill="{acc}" filter="url(#blur2)"/>' + T((W - 208) if acc == AMBER else (W - 108), ky + 9, t, 17, SOFT, 600))
    defs = (linear("drumshade", [(0, "#000", .78), (.26, "#000", .05), (.5, "#fff", .05), (.74, "#000", .05), (1, "#000", .78)])
            + linear("liqA", [(0, "#ffe08a"), (.35, "#ffae2e"), (1, "#c2540c")]) + linear("liqT", [(0, "#b9ffe9"), (.35, "#25e6bb"), (1, "#0b7d78")])
            + linear("road_g", [(0, "#14b8a6"), (.55, "#35ffc8"), (1, "#ffd36b")], 1, 0))
    alt = (f"Thunderstore downloads: {TOTAL:,} across 9 published mods as of {AS_OF}, {f * 100:.0f}% of the way to 50,000. "
           + ", ".join(f"{m[0]} {m[4]:,}" for m in mods) + ".")
    return panel(W, h, "".join(b), alt, 51, (("T", .15, .1, .5), ("A", .12, .8, .42), ("C", .8, .7, .5)), None, 9, defs, quiet=[(28, 20, 760, 300), (28, 300, 832, 340), (28, 530, 832, 640)]), alt


# ------------------------------------------------------------------ now building
def wildborn():
    h = 540
    b = [f'<ellipse cx="585" cy="215" rx="330" ry="215" fill="url(#hT)"/><ellipse cx="585" cy="215" rx="190" ry="130" fill="url(#hC)" opacity=".7"/>',
         plate(28, 24, "NOW BUILDING", "Wildborn")]
    gy = 400
    b.append(f'<ellipse cx="560" cy="{gy}" rx="400" ry="60" fill="url(#hT)"/><ellipse cx="575" cy="{gy - 5}" rx="290" ry="24" fill="url(#ground)"/>')
    b.append(art("beast", 296, gy - 190, 536))
    b.append(art("hunter", 326, gy - 291, 134))
    uri, _ = data_uri(os.path.join(ART, "wildborn.webp"))
    b.append(f'<rect x="32" y="96" width="76" height="76" rx="16" fill="#1c3a34" stroke="url(#gold)" stroke-width="2.4"/><clipPath id="wbp"><rect x="34" y="98" width="72" height="72" rx="14"/></clipPath><image x="34" y="98" width="72" height="72" clip-path="url(#wbp)" xlink:href="{uri}"/>')
    b.append(T(122, 129, "Risk of Rain 2", 21, INK, 700) + T(122, 157, "survivor mod", 20, AMBER, 600))
    yy = 208
    for ln in wrap("Hunt beside a beast that steals attacks from the monsters it eats. Then climb on and ride it.", 20, 280, 500, balance=False):
        b.append(T(32, yy, ln, 20, SOFT, 500))
        yy += 27
    b.append(chip(32, yy - 4, "Not released yet", AMBER, 17, 36)[0])
    # the road there: a vine that has grown as far as the work has
    vy, x0, x1 = 448, 96, W - 96
    st = (x1 - x0) / 4
    b.append(f'<path d="M{x0} {vy}H{x1}" stroke="#24505c" stroke-width="5" stroke-linecap="round"/>' + bar(x0, x0 + st, vy, 5, AMBER, "fillx"))
    for i, (t, s_, lv) in enumerate(ROADMAP):
        x = x0 + i * st
        col = (MUTED, AMBER, GREEN)[lv]
        if lv:
            b.append(f'<g class="breathe"><circle cx="{x}" cy="{vy}" r="32" fill="url(#h{"A" if lv == 1 else "G"})"/></g>')
        b.append(f'<circle cx="{x}" cy="{vy}" r="15" fill="#07161e" stroke="{col}" stroke-width="2.6"/>' + T(x, vy + 6, str(i + 1), 16, col if lv else SOFT, 700, "middle"))
        b.append(T(x, vy + 42, t, 18, INK, 700, "middle") + T(x, vy + 64, s_, 16.5, col, 600, "middle"))
    b.append(art("maple", 742, 14, 96))
    alt = ("Now building: Wildborn, a Risk of Rain 2 survivor mod. Hunt beside a beast that steals attacks from the monsters it eats, then ride it. Not released yet. "
           + "Stages: " + ", ".join(f"{t} {s_}" for t, s_, _ in ROADMAP) + ". Pictured: the hunter with his spear next to his saddled, six-legged beast.")
    defs = radial("ground", "#000", (0, .75), (.6, .4), (1, 0))
    return panel(W, h, "".join(b), alt, 61, (("T", .68, .3, .5), ("A", .1, .95, .45), ("V", 1, .05, .4)), None, 12, defs, quiet=[(28, 20, 340, 320), (28, 425, 832, 540)]), alt


# ------------------------------------------------------------------ buttons and logos
def button(label, sub, acc, g):
    w, h = 280, 92
    s = (card(3, 3, w - 6, h - 12, acc, 18, "#0a1c26", 1)
         + f'<g transform="translate(44 43)" fill="none" stroke="{acc}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" filter="url(#blur2)">{g}</g>'
         + T(78, 41, label, 23, INK, 700, ls=.2) + T(78, 63, sub, 16.5, SOFT, 500)
         + f'<path d="M{w - 32} 34l9 9l-9 9" fill="none" stroke="{acc}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    return wrapsvg(w, h, s, f"{label}: {sub}"), f"{label}: {sub}"


B_IN = '<rect x="-18" y="-18" width="36" height="36" rx="7"/><path d="M-9 -3V10M-9 -9.5v.4M-1 10V-3M-1 3C-1 -5 10 -5 10 3V10"/>'
B_TS = '<path d="M0 -20L18 -10V10L0 20L-18 10V-10ZM-18 -10L0 0L18 -10M0 0V20"/>'
B_GH = '<path d="M-14 -18H14V18H-9A5 5 0 0 1 -14 13ZM-14 13A5 5 0 0 1 -9 8H14M-6 -9H6M-6 -2H3"/>'


# ------------------------------------------------------------------ README
def readme(alts):
    img = lambda n, w="100%": f'<img src="{REL}{n}.svg" width="{w}" alt="{html.escape(alts[n])}" />'
    L = ["<!-- Panels are drawn by tools/build_cavern.py into assets/cavern. Everything worth reading is real text too: text inside an image can't be selected. -->",
         f'<p align="center">{img("header")}</p>', "",
         '<p align="center">', "<b>Isaiah Anson</b> · Endpoint, Mac &amp; MDM Support, Tier 2/3<br />", "Washington, D.C. area · Federal IT since 2022 (DOE, Treasury)<br />",
         f'<b>Open to Tier 2 and endpoint roles</b> · <a href="{LINKEDIN}">LinkedIn</a>', "</p>", "",
         f'<p align="center">{img("core-stack")}</p>', "", "<table>"]
    for n, _, items in STACK:
        L.append(f'<tr><td width="200"><b>{html.escape(n)}</b></td><td width="646">{" ".join(f"<code>{i}</code>" for i in items)}</td></tr>')
    L += ["</table>", "", f'<p align="center">{img("endpoint")}</p>', "", "<table>"]
    for t, lines in (("Apple &amp; mobile", ["macOS", "iPhone and iPad in Microsoft Intune", "Apple Business Manager", "Zero-touch automated enrollment"]),
                     ("Windows fleet", ["Windows 10 and 11", "SCCM and Group Policy", "BitLocker encryption", "VDI and thin clients"]),
                     ("Identity &amp; Microsoft 365", ["Entra ID and Active Directory", "MFA and Conditional Access", "Smart-card PIV/CAC sign-in", "M365 accounts and licensing"])):
        L.append(f'<tr><td width="200"><b>{t}</b></td><td width="646">{" · ".join(lines)}</td></tr>')
    L += ["</table>", "", f'<p align="center">{img("tools")}</p>', "", "<table>"]
    for n, stack, d in TOOLS:
        L.append(f'<tr><td width="846"><a href="{GH}{n}"><img src="{REL}logo-{n.lower()}.svg" width="64" align="left" alt="{n} logo" /></a>'
                 f'<a href="{GH}{n}"><b>{n}</b></a> · {stack}<br />{d}</td></tr>')
    L += ["</table>", "", f'<p align="center">{img("mods")}</p>', "", "<table>"]
    cells = [(m, "Grain Rot") for m in GRAIN] + [(m, "R.E.P.O.") for m in REPO] + [(FA, "Supreme Commander")]
    # icons float inside the text cell: in a column of their own, GitHub's max-width rule shrinks them to nothing on a phone
    for (n, file, _, d, dl), game in sorted(cells, key=lambda c: -(c[0][4] or 0)):
        tail = f"<b>{dl:,}</b><br />downloads" if dl else "GitHub<br />only"
        L.append(f'<tr><td width="730"><a href="{GH}{n}"><img src="assets/{file}" width="48" align="left" alt="{n} icon" /></a>'
                 f'<a href="{GH}{n}"><b>{n}</b></a> · {game}<br />{d}</td><td width="116" align="right">{tail}</td></tr>')
    L += ["</table>", "", f'<p align="center"><a href="{TS_GR}">{img("downloads")}</a></p>', "",
          f'<p align="center"><b>{TOTAL:,} downloads</b> across 9 mods as of {AS_OF} · Thunderstore: <a href="{TS_GR}">Grain Rot mods</a> · <a href="{TS_REPO}">R.E.P.O. mods</a></p>', "",
          f'<p align="center">{img("wildborn")}</p>', "", "<table>", "<tr>",
          f'<td width="846"><img src="{REL}icon-wildborn.png" width="64" align="left" alt="Wildborn icon" />'
          '<b>Now building: Wildborn</b> · Risk of Rain 2 survivor mod · not released yet<br />'
          "Hunt beside a beast that steals attacks from the monsters it eats, then ride it. It remembers three stolen attacks at a time.</td>", "</tr>", "</table>", "",
          '<p align="center">',
          f'<a href="{LINKEDIN}">{img("btn-linkedin", "33%")}</a><a href="{TS_GR}">{img("btn-thunderstore", "33%")}</a><a href="https://github.com/IsaiahAnson?tab=repositories">{img("btn-github", "33%")}</a>',
          "</p>", ""]
    return "\n".join(L)


PREVIEW_CSS = """
:root{color-scheme:dark light}
*{box-sizing:border-box}
body{margin:0;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;--bg:#0d1117;--fg:#f0f6fc;--line:#3d444d;--link:#4493f8;--code:#656c7633;background:var(--bg);color:var(--fg)}
@media (prefers-color-scheme:light){body{--bg:#fff;--fg:#1f2328;--line:#d1d9e0;--link:#0969da;--code:#818b981f}}
main{max-width:896px;margin:24px auto;padding:24px;border:1px solid var(--line);border-radius:6px}
@media (max-width:700px){main{margin:8px;padding:16px}}
a{color:var(--link);text-underline-offset:.2rem}
p,table,ul{margin:0 0 16px}
img{max-width:100%;vertical-align:middle;border-style:none;box-sizing:content-box}
img[align=left]{padding-right:20px}
table{display:block;width:max-content;max-width:100%;overflow:auto;border-spacing:0;border-collapse:collapse}
td{padding:6px 13px;border:1px solid var(--line)}
td ul{margin:0;padding-left:2em}
code{padding:.2em .4em;font:85% ui-monospace,SFMono-Regular,Consolas,monospace;background:var(--code);border-radius:6px;white-space:break-spaces}
sub{font-size:75%;line-height:0;position:relative;vertical-align:baseline;bottom:-.25em}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="also write a one-file page that shows the README at GitHub's width")
    ap.add_argument("--readme", default=os.path.join(ROOT, "README.md"), help="where to write the README")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    made = {"header": header(), "core-stack": core(), "endpoint": endpoint(), "tools": tools(), "mods": journal(), "downloads": downloads(), "wildborn": wildborn(),
            "btn-linkedin": button("LinkedIn", "Connect with me", CYAN, B_IN), "btn-thunderstore": button("Thunderstore", "Get the mods", AMBER, B_TS),
            "btn-github": button("GitHub", "All repositories", VIOLET, B_GH)}
    for n, (s, _) in made.items():
        with open(os.path.join(OUT, n + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
        print(f"{n:18} {len(s) // 1024:4} KB")
    for n, _, _ in TOOLS:
        with open(os.path.join(OUT, f"logo-{n.lower()}.svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">{logo(n, 0, 0, 64)}</svg>\n')
    face = Image.open(os.path.join(ART, "wildborn.webp")).convert("RGBA")
    tile, mask = Image.new("RGBA", face.size, "#1c3a34"), Image.new("L", (face.width * 4, face.height * 4), 0)
    tile.alpha_composite(face)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), 88, fill=255)
    tile.putalpha(mask.resize(face.size, Image.LANCZOS))
    tile.save(os.path.join(OUT, "icon-wildborn.png"), optimize=True)
    md = readme({n: alt for n, (_, alt) in made.items()})
    with open(a.readme, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    if a.preview:
        def inline(m):
            p = os.path.join(ROOT, m.group(1))
            mime = {"svg": "svg+xml", "png": "png"}[p.rsplit(".", 1)[1]]
            with open(p, "rb") as f:
                return f'src="data:image/{mime};base64,{base64.b64encode(f.read()).decode()}"'
        page = re.sub(r'src="(assets/[^"]+)"', inline, md)
        with open(a.preview, "w", encoding="utf-8", newline="\n") as f:
            f.write('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Profile README draft</title>'
                    f"<style>{PREVIEW_CSS}</style><main>{page}</main></html>\n")


if __name__ == "__main__":
    main()
