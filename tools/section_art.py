"""Draw the four heading drawings in assets/lookout, desktop and phone, with their motion.

A light runs down the page once per CYCLE. It crosses the constellation, the paper plane flies in, it collects the coins,
then the sun comes up. Readers who ask for reduced motion see the finished drawings, standing still.
Run: python tools/section_art.py
"""
from math import atan2, cos, degrees, hypot, pi, sin
from pathlib import Path
import re

ASSETS = Path(__file__).resolve().parent.parent / "assets/lookout"
HEADINGS = ("signal", "flight", "loot", "range")  # in page order
CYCLE = 16  # seconds. A browser starts the clock of every image when the page loads, so the four stay in step.
TICK = .1  # seconds. Any change makes the browser redraw the whole picture, so slow motion changes ten times a second, not sixty.
HEIGHT, LINE = 45, 33.8  # px: the height of a heading, and the middle of its text
SCALE, WIDTH = 1.3, 182  # the desktop art: 140 units wide
PHONE_SCALE, PHONE_WIDTH = .9, 72  # what fits beside "Endpoint support" on a 360 px phone

GOLD, CREAM, COPPER, BRONZE, BROWN = "#efba73", "#fbe0aa", "#db934c", "#cc9150", "#775a48"
TEAL, SEA, DEEP, SLATE = "#83c3c3", "#457783", "#275065", "#608b96"
SPARK = "M0-5Q.5-.65 4 0Q.5.65 0 5Q-.5.65-4 0Q-.5-.65 0-5"
TREE = "M-1 0V-3H-6L-3-8H-5L-2-13H-3L0-20L3-13H2L5-8H3L6-3H1V0Z"
DUST = [(75, 16, .68), (18, 18, .68), (69, 27, .59), (121, 8, .69), (38, 7, .49), (42, 12, .5), (70, 19, .46),
        (40, 17, .53), (16, 26, .6), (99, 26, .47), (43, 26, .66)]


def num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".").replace("-0.", "-.").removeprefix("0") or "0"


def spark(x, y, scale, color, css="", delay=None):
    """A four-point star. With a class it sits in its own group, so CSS can scale it around its centre."""
    if not css:
        return f'<path transform="translate({x} {y})scale({num(scale)})" d="{SPARK}" fill="{color}"/>'
    wait = f' style="animation-delay:{delay:.2f}s"' if delay is not None else ""
    return f'<g transform="translate({x} {y})scale({num(scale)})"><path class="{css}"{wait} d="{SPARK}" fill="{color}"/></g>'


def frames(name, *steps, cycle=CYCLE, tick=None):
    """Keyframes given in seconds of the cycle. With a tick, whatever changes between two of them does so in steps of that length."""
    steps = [(when if isinstance(when, tuple) else (when,), css) for when, css in steps]
    text = ""
    for i, (when, css) in enumerate(steps):
        ticks = round((steps[i+1][0][0] - when[-1]) / tick) if tick and i + 1 < len(steps) else 0
        if ticks and "timing" not in css:
            css += f";animation-timing-function:steps({ticks})"
        text += ",".join(f"{num(100 * t / cycle)}%" for t in when) + f"{{{css}}}"
    return f"@keyframes {name}{{{text}}}"


class Track:
    """A path of absolute M, H, L and C commands, measured so that things can follow it."""

    def __init__(self, d):
        self.d, points, here = d, [], (0, 0)
        for command, body in re.findall(r"([MHLC])([^MHLC]*)", d):
            n = [float(v) for v in re.findall(r"-?\d*\.?\d+", body)]
            if command == "H":
                ends = [(n[0], here[1])]
            elif command == "C":
                corners = [here, n[0:2], n[2:4], n[4:6]]
                ends = [tuple((1-t)**3*p + 3*(1-t)**2*t*q + 3*(1-t)*t*t*r + t**3*s for p, q, r, s in zip(*corners))
                        for t in (i / 60 for i in range(1, 61))]
            else:
                ends = list(zip(n[::2], n[1::2]))
            points += ends
            here = ends[-1]
        self.points, self.far = points, [0]
        for p, q in zip(points, points[1:]):
            self.far.append(self.far[-1] + hypot(q[0] - p[0], q[1] - p[1]))
        self.length = self.far[-1]

    def at(self, share):
        """x, y and heading in degrees after this share of the way."""
        goal = min(max(share, 0), 1) * self.length
        i = max(1, next(i for i, far in enumerate(self.far) if far >= goal - 1e-9))
        (x, y), (u, v), step = self.points[i-1], self.points[i], self.far[i] - self.far[i-1]
        t = (goal - self.far[i-1]) / step
        return x + (u-x)*t, y + (v-y)*t, degrees(atan2(v-y, u-x))

    def share(self, x, y):
        """How far along the way the track comes closest to a point."""
        i = min(range(len(self.points)), key=lambda i: hypot(self.points[i][0] - x, self.points[i][1] - y))
        return self.far[i] / self.length


def comet(track, begin, seconds):
    """A light with a tail that runs along a track. All its strokes share one head, so the tail fades out behind it."""
    tails = [(20, .8, TEAL, .4), (13, 1, GOLD, .4), (8, 1.2, GOLD, .5), (4, 1.4, "#ffd894", .8), (.1, 6.5, GOLD, .22), (.1, 2.8, "#fff0c9", 1)]
    paths = "".join(f'<path class="fx run" style="--tail:{num(tail)}px" d="{track.d}" pathLength="100" stroke="{color}" stroke-width="{width}" '
                    f'stroke-opacity="{num(opacity)}" stroke-dasharray="{num(tail)} 400"/>' for tail, width, color, opacity in tails)
    ends = begin + seconds * 1.15
    css = (".run{animation:run 16s linear infinite}"
           + frames("run", ((0, begin), "stroke-dashoffset:var(--tail);opacity:0"), (begin + .3, "opacity:1"),
                    (ends, "stroke-dashoffset:calc(var(--tail) - 115px);opacity:1"),
                    ((ends + .02, CYCLE), "stroke-dashoffset:calc(var(--tail) - 115px);opacity:0")))
    return paths, css


FLASH = (".flash{animation:flash 16s linear infinite backwards}"
         + frames("flash", (0, "opacity:0;transform:scale(.4)"), (.18, "opacity:1;transform:scale(1.25)"),
                  ((1.1, CYCLE), "opacity:0;transform:scale(.7)")))
TWINKLE = (".tw{animation:tw 5s steps(10) infinite}.tw2{animation:tw 7s steps(14) -3s infinite}"
           "@keyframes tw{0%,60%,100%{opacity:1;transform:none}80%{opacity:.25;transform:scale(.55)}}")


def signal():
    begin, seconds, ground = 1, 2.4, 21.4
    stars = [(28, 11), (45, 20), (68, 7), (79, 10), (90, 24), (102, 19)]
    line = "".join(f"L{x} {y}" for x, y in stars) + "L124 13"
    track = Track(f"M-70 {ground}H9{line}")
    light, run = comet(track, begin, seconds)
    lands = begin + seconds
    art = [f'<path d="M9 {ground}{line}" stroke="{SLATE}" stroke-width="1.05"/>',
           '<path d="M68 7L64 20L90 24M64 20L45 20" stroke="#568692" opacity=".6"/>']
    art += [f'<circle cx="{x}" cy="{y}" r="1.75" fill="#83b4b9"/>' for x, y in [*stars, (64, 20)]]
    art += [spark(68, 7, 1.18, GOLD), spark(45, 20, .84, GOLD), spark(16, 5, .5, TEAL, "tw"), spark(105, 5, .52, GOLD, "tw2"),
            *(f'<circle class="ring{late}" cx="124" cy="13" r="10" stroke="{COPPER}" stroke-width=".82"/>' for late in ("", " late")),
            '<circle cx="124" cy="13" r="10" stroke="#bf8845" stroke-width=".82"/>'
            '<path d="M135 13H139.5M108.5 13H113M124 24V28M124-2V2" stroke="#be8b4a"/>',
            light]
    art += [spark(x, y, 1.15 if (x, y) == (68, 7) else .8, "#ffe0a3", "fx flash", begin + seconds * track.share(x, y)) for x, y in stars]
    art += [spark(64, 20, .7, "#ffe0a3", "fx flash", begin + seconds * track.share(68, 7) + .3),
            spark(124, 13, 1.6, GOLD, "beacon")]
    css = run + FLASH + TWINKLE + (
        ".ring{animation:ring 16s ease-out infinite}.late{animation-delay:.55s}.beacon{animation:beacon 16s ease-in-out infinite}"
        + frames("ring", ((0, lands), "opacity:0;transform:scale(.5)"), (lands + .1, "opacity:1;transform:scale(.75)"),
                 ((lands + 1.7, CYCLE), "opacity:0;transform:scale(1.65)"))
        + frames("beacon", ((0, lands - .1), "transform:none"), (lands + .25, "transform:scale(1.45)"), ((lands + 1.3, CYCLE), "transform:none")))
    return ground, 9, art, css, ".ring{transform-origin:124px 13px;opacity:0}"


def flight():
    begin, seconds, ground = 4.4, 3.4, 22.2
    trail = "C28 22 44 28 65 20C87 12 79 .5 68 5C53 11 74 33 108 12"
    track = Track(f"M-84 {ground}H11{trail}")
    lands, share = begin + seconds, track.share(11, ground)
    # The plane as drawn at rest, turned so that its nose points right. It flies small and lands at full size.
    x0, y0, rest = track.at(1)
    turn = -rest * pi / 180

    def local(match):
        x, y = float(match[1]) - x0, float(match[2]) - y0
        return f"{num(x*cos(turn) - y*sin(turn))} {num(x*sin(turn) + y*cos(turn))}"

    plane = (f'<path d="M107 12L137 1L125 26L120 17L114 21L114 15Z" fill="{COPPER}" stroke="{BRONZE}"/>'
             f'<path d="M107 12L137 1L115 15Z" fill="{CREAM}"/><path d="M115 15L137 1L119 17L115 21Z" fill="{BROWN}"/>'
             '<path d="M119 17L137 1L125 26Z" fill="#eeb96f"/>')
    flying = re.sub(r"(\d+) (\d+)", local, plane)
    steps, last = [], 0
    for i in range(41):
        x, y, angle = track.at(i / 40)
        angle += 360 * round((last - angle) / 360)  # turn the short way round
        last = angle
        size = .5 + .5 * max(0, (i - 28) / 12) ** 1.6
        steps.append((begin + seconds * i / 40, f"opacity:1;transform:translate({num(x)}px,{num(y)}px)rotate({num(angle)}deg)scale({num(size)})"))
    starts, stops = (steps[i][1].replace("opacity:1", "opacity:0") for i in (0, -1))
    css = TWINKLE + (
        ".fly{animation:fly 16s linear infinite}.rest{animation:rest 16s infinite}.trail{animation:trail 16s linear infinite}"
        ".wind{animation:wind 16s ease-in-out infinite}"
        + frames("fly", ((0, begin - .02), starts), *steps, ((lands + .02, CYCLE), stops))
        # At rest it floats. Then it leaves to the top right, and a moment later it comes back along the line.
        + frames("rest", (0, "opacity:1;transform:none"), (1.3, "transform:translate(-1.2px,1.4px)"),
                 (2.6, "transform:none;animation-timing-function:ease-in-out"),
                 (3.1, "opacity:1;transform:translate(-3px,1.8px);animation-timing-function:ease-in"),
                 (3.8, "opacity:0;transform:translate(34px,-20px)"), (3.82, "opacity:0;transform:none"),
                 (lands, "opacity:0;transform:none;animation-timing-function:step-end"),
                 (lands + .02, "opacity:1;transform:none;animation-timing-function:ease-out"),
                 (lands + .35, "transform:translate(2.6px,-1.7px);animation-timing-function:ease-in-out"), (lands + 1.3, "transform:none"),
                 *[(lands + 1.3 + 1.2 * i, f"transform:translate({'-1.2px,1.4px' if i % 2 else '0,0'})") for i in range(1, 6)],
                 (CYCLE, "opacity:1;transform:none"), tick=TICK)
        + frames("trail", ((0, 3.3), "stroke-dashoffset:0"), (4.2, "stroke-dashoffset:-101px"),
                 ((4.22, begin + seconds * share), "stroke-dashoffset:101px"), ((lands, CYCLE), "stroke-dashoffset:0"))
        + frames("wind", ((0, 3), "opacity:1;transform:none"), (3.7, "opacity:0;transform:translate(-9px,0)"),
                 (lands - .5, "opacity:0;transform:translate(7px,0)"), ((lands + .6, CYCLE), "opacity:1;transform:none")))
    art = [f'<defs><mask id="drawn" maskUnits="userSpaceOnUse" x="0" y="-4" width="140" height="40"><path class="trail" d="M11 {ground}{trail}" '
           'pathLength="100" stroke="#fff" stroke-width="5" stroke-dasharray="100.5 300"/></mask></defs>'
           f'<g mask="url(#drawn)"><path d="M11 {ground}{trail}" stroke="#ad8754" stroke-width="1.25" stroke-dasharray="3 4"/></g>',
           '<path class="wind" d="M31 9H41M46 9H49M91 3H101" stroke="#52828c"/>',
           spark(22, 12, .75, TEAL, "tw"), spark(90, 9, .85, GOLD, "tw2"), spark(104, 25, .6, TEAL, "tw"),
           f'<g class="rest">{plane}</g><g class="fx fly">{flying}</g>']
    return ground, 11, art, css, ""


def loot():
    begin, seconds, ground = 8, 3, 25.2
    # A light hops over two ledges into the chest and collects the coins on its way.
    hops = [((4, 25.2), (38.5, 20), 5.6), ((38.5, 20), (66.5, 20), 4.6), ((66.5, 20), (120, 9), 1)]
    path, coins, arrive = [], [], begin + .8  # the first .8 s are for the line
    leg = (seconds - .8) / 3
    for n, ((x, y), (u, v), top) in enumerate(hops):
        peak = (y - top) ** .5 / ((y - top) ** .5 + (v - top) ** .5)

        def thrown(t):
            """A throw from the start of the hop, over its top, down to its end."""
            end, part = (y, (peak - t) / peak) if t < peak else (v, (t - peak) / (1 - peak))
            return x + (u - x) * t, top + (end - top) * part ** 2

        path += [(arrive + leg * (n + i / 12), *thrown(i / 12)) for i in range(13)]
        coins += [(*thrown(t), arrive + leg * (n + t)) for t in ((.3, .42, .54, .66, .78) if n < 2 else (.12, .24, .36, .48, .60))]
    lands = arrive + leg * 3
    steps = [(begin, f"opacity:1;transform:translate(-70px,{ground}px)")]
    steps += [(t, f"opacity:1;transform:translate({num(x)}px,{num(y)}px)") for t, x, y in path]
    starts, stops = (steps[i][1].replace("opacity:1", "opacity:0") for i in (0, -1))
    css = TWINKLE + (
        ".hop{animation:hop 16s linear infinite}.coin{animation:coin 16s linear infinite backwards}.pop{animation:pop 16s ease-out infinite backwards}"
        ".lid{animation:lid 16s ease-in-out infinite}.shine{animation:shine 16s ease-in-out infinite}"
        + frames("hop", ((0, begin - .02), starts), *steps, ((lands + .02, CYCLE), stops))
        # Each coin leaves when the light reaches it. They come back a few seconds later, in the same order.
        + frames("coin", (0, "opacity:1;transform:none"), (.12, "opacity:1;transform:translate(0,-1.6px)scale(1.25)"),
                 ((.3, 3.4), "opacity:0;transform:translate(0,-3.4px)scale(.5)"), ((3.9, CYCLE), "opacity:1;transform:none"))
        + frames("pop", (0, "opacity:.9;transform:scale(.4)"), ((.5, CYCLE), "opacity:0;transform:scale(1.7)"))
        + frames("lid", ((0, lands - .75), "transform:none"), ((lands - .35, lands + .5), "transform:translate(0,-4.4px)"), ((lands + .95, CYCLE), "transform:none"))
        + frames("shine", ((0, lands - .7), "opacity:0;transform:scale(.6)"), (lands + .1, "opacity:1;transform:none"),
                 ((lands + 1.5, CYCLE), "opacity:0;transform:scale(1.15)")))
    art = ['<defs><radialGradient id="glow"><stop stop-color="#ffd98f" stop-opacity=".9"/><stop offset=".45" stop-color="#efa953" stop-opacity=".35"/>'
           '<stop offset="1" stop-color="#efa953" stop-opacity="0"/></radialGradient></defs>'
           f'<path d="M34 21.5H43M61 21.5H72" stroke="{SEA}" stroke-width="2"/><path d="M36.5 24H41M64 24H69.5" stroke="{DEEP}" stroke-width="1.6"/>']
    for x, y, when in coins:
        art.append(f'<g transform="translate({num(x)} {num(y)})"><g class="coin" style="animation-delay:{when:.2f}s"><circle r="1.55" fill="{GOLD}"/>'
                   f'<path d="M-.45-.6V.6" stroke="{CREAM}" stroke-width=".55"/></g>'
                   f'<circle class="fx pop" style="animation-delay:{when:.2f}s" r="3" stroke="{GOLD}" stroke-width=".6"/></g>')
    art += [f'<path d="M4 25.2H138M101 27.8H112M118 27.8H133" stroke="{SEA}" stroke-width=".96"/>',
            '<g transform="translate(120 9)"><ellipse class="fx shine" rx="23" ry="15" fill="url(#glow)"/></g>',
            f'<path d="M107 6.6H133V14H107Z" fill="{CREAM}"/>',
            f'<g class="lid"><path d="M106.5 11.4Q106.5 3.6 114 3.6H126Q133.5 3.6 133.5 11.4Z" fill="{DEEP}"/>'
            f'<path d="M110.4 11.4V4.6Q111.6 3.9 113.2 3.7V11.4ZM126.8 11.4V3.7Q128.4 3.9 129.6 4.6V11.4Z" fill="{COPPER}"/>'
            f'<path d="M106.5 11.4Q106.5 3.6 114 3.6H126Q133.5 3.6 133.5 11.4Z" stroke="{BRONZE}" stroke-width=".9"/></g>',
            f'<path d="M106.5 14H133.5V24.4H106.5Z" fill="{SEA}"/><path d="M106.5 20.6H133.5V24.4H106.5Z" fill="{DEEP}" opacity=".55"/>'
            f'<path d="M110.4 14H113.2V24.4H110.4ZM126.8 14H129.6V24.4H126.8Z" fill="{COPPER}"/>'
            f'<path d="M106.5 14H133.5V24.4H106.5Z" stroke="{BRONZE}" stroke-width=".9"/>'
            f'<path d="M117.8 12.6H122.2V17.6H117.8Z" fill="#eeb96f" stroke="{BRONZE}" stroke-width=".5"/><path d="M120 14.4V15.8" stroke="{BROWN}" stroke-width="1.1"/>',
            f'<g class="fx hop"><circle r="4.2" fill="url(#glow)"/><path transform="scale(.62)" d="{SPARK}" fill="#ffd894"/></g>',
            spark(98, 20, .5, TEAL, "tw"), spark(52, 14, .58, TEAL, "tw2"), spark(86, 14, .66, GOLD, "tw"), spark(137, 5, .5, GOLD, "tw2")]
    return ground, 4, art, css, ""


def range_():
    begin, seconds, ground = 11.6, 1.5, 24
    light, run = comet(Track("M-100 24H12L33 16L47 18L64 5.3"), begin, seconds)
    lands = begin + seconds
    css = run + TWINKLE + (
        ".sun{animation:sun 16s ease-in-out infinite}.halo{animation:halo 16s ease-in-out infinite}.warm{animation:warm 16s ease-in-out infinite}"
        ".lake{animation:lake 4.8s steps(24) infinite}.lake2{animation:lake 4.8s steps(24) -2.4s infinite}"
        + frames("sun", ((0, 9.4), "transform:none"), ((11.6, lands - .3), "transform:translate(0,17px)"), ((15.6, CYCLE), "transform:none"))
        + frames("halo", ((0, 9), "opacity:1"), ((10.8, lands), "opacity:0"), ((15.7, CYCLE), "opacity:1"))
        + frames("warm", ((0, 9), "opacity:.55"), ((11, lands), "opacity:0"), (15, "opacity:1"), (CYCLE, "opacity:.55"))
        + "@keyframes lake{0%,100%{transform:none;opacity:1}50%{transform:translate(4px,0);opacity:.5}}")
    trees = [(82, .5), (89, .4), (105, .4), (110, .7), (116, .55), (123, 1), (130, .6), (135, .4), (27, .55), (32, .6), (38, .4)]
    art = [f'<defs><clipPath id="sky"><path d="M0-9H140V{ground}H0Z"/></clipPath><radialGradient id="glow"><stop offset=".3" stop-color="#f3bd74" stop-opacity=".55"/>'
           '<stop offset="1" stop-color="#eab46c" stop-opacity="0"/></radialGradient></defs>'
           '<g clip-path="url(#sky)"><g class="sun"><g transform="translate(88 12)"><circle class="halo" r="14" fill="url(#glow)"/><circle r="8" fill="#eab46c"/></g></g></g>',
           '<path d="M11 15H26L39 10L55 16L71 8L78 15L88 11L104 22H136L136 24H5L25 19Z" fill="#4f868e" opacity=".33"/>'
           f'<path d="M8 24L33 16L47 18L67 3L86 21L99 14L120 24Z" fill="{DEEP}"/>'
           '<path d="M67 3L57 16L64 12L67 15L70 12L79 15Z" fill="#9fc9c4"/><path class="warm" d="M67 3L67 15L70 12L79 15Z" fill="#ffdca4" opacity=".55"/>'
           f'<path d="M37 24L68 8L56 21L76 15L84 21L93 18L101 14L118 24Z" fill="{SEA}"/>',
           f'<path d="M8 24H136" stroke="{SEA}" stroke-width=".96"/><path class="lake" d="M21 27H44M90 27H115" stroke="{SEA}" stroke-width=".96"/>'
           f'<path class="lake2" d="M51 27H66M74 29.6H98" stroke="{SEA}" stroke-width=".96"/>',
           spark(29, 8, .8, GOLD, "tw"), spark(48, 4, .5, TEAL, "tw2"), spark(108, 8, .62, GOLD, "tw2")]
    art += [f'<path transform="translate({x} 24)scale({num(s)})" fill="#366270" d="{TREE}"/>' for x, s in trees]
    return ground, 8, [*art, light], css, ""


DRAWINGS = {"signal": signal, "flight": flight, "loot": loot, "range": range_}


def draw(name, mobile=False):
    ground, start, art, css, always = DRAWINGS[name]()
    scale = PHONE_SCALE if mobile else SCALE
    top = (LINE + 5.6 if mobile else LINE) - ground * scale  # a phone has no line, so the art stands lower, near the baseline
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{PHONE_WIDTH if mobile else "100%"}" height="{HEIGHT}" fill="none" '
           'stroke-linecap="round" stroke-linejoin="round">',
           f"<style>.fx{{opacity:0}}{always}@media (prefers-reduced-motion:no-preference){{{css}}}</style>"]
    dust = "".join(f'<circle cx="{x}" cy="{y}" r="{num(r)}"/>' for x, y, r in DUST)
    body = f'<g fill="#789ba1" opacity=".66">{dust}</g>' + "\n".join(art)
    if mobile:
        left = 140 - PHONE_WIDTH / scale
        out.append(f'<defs><linearGradient id="edge" gradientUnits="userSpaceOnUse" x1="{num(left)}" x2="{num(left + 8)}"><stop stop-color="#fff" stop-opacity="0"/>'
                   f'<stop offset="1" stop-color="#fff"/></linearGradient><mask id="fade" maskUnits="userSpaceOnUse" x="{num(left)}" y="-50" width="90" height="100">'
                   f'<path fill="url(#edge)" d="M{num(left)}-50H140V50H{num(left)}Z"/></mask></defs>'
                   f'<g transform="translate({num(PHONE_WIDTH - 140 * scale)} {num(top)})scale({num(scale)})"><g mask="url(#fade)">{body}</g></g>')
    else:
        end = WIDTH - start * scale  # from the right edge to where the line meets the art
        # The right edge is the anchor: a narrower column gets a shorter line, never a smaller drawing.
        out.append('<defs><linearGradient id="line"><stop stop-color="#54848c" stop-opacity="0"/><stop offset=".78" stop-color="#54848c" stop-opacity=".8"/>'
                   '<stop offset="1" stop-color="#54848c"/></linearGradient></defs>'
                   f'<rect y="{num(LINE - .65)}" width="55%" height="1.3" fill="url(#line)" style="width:calc(100% - {num(end)}px)"/>')
        beads = [spark(-128, 0, .72, "#53858d"), spark(-55, 0, .86, TEAL, "tw2")]
        out.append(f'<svg x="100%" overflow="visible"><g transform="translate({num(-end)} {LINE})">{"".join(beads)}'
                   '<circle cx="-72" r="2" fill="#55858d"/><circle cx="-44" r="1.5" fill="#6c9ca1"/></g>'
                   f'<g transform="translate({-WIDTH} {num(top)})scale({num(scale)})">{body}</g></svg>')
    return "\n".join(out + ["</svg>\n"])


if __name__ == "__main__":
    for heading in HEADINGS:
        for phone in (False, True):
            (ASSETS / f"{heading}{'-mobile' if phone else ''}.svg").write_text(draw(heading, phone), encoding="utf-8", newline="\n")
