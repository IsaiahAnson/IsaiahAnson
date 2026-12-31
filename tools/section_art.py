"""Draw desktop and phone ornaments and supply still versions of the ornaments and icons.

A light runs down the page once per CYCLE. The paper plane flies in, the light crosses the constellation, it collects the coins,
then the sun comes up. Readers who ask for reduced motion see the finished drawings, standing still.
Run: python tools/section_art.py
"""
from math import atan2, cos, degrees, hypot, pi, sin
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ASSETS = Path(__file__).resolve().parent.parent / "assets/lookout"
HEADINGS = ("flight", "signal", "loot", "range")  # in page order
ICONS = ("pilot", "endpoint", "mods", "tools")
CYCLE = 16  # seconds. A browser starts the clock of every image when the page loads, so the four stay in step.
TICK = .1  # seconds. Any change makes the browser redraw the whole picture, so slow motion changes ten times a second, not sixty.
HEIGHT = 30
RIGHT = 148  # the drawings finish at x=140, leaving room for the beacon pulse and the chest glow
PHONE_WIDTH = 72
TOP, BOTTOM = -5, 32.5  # room for the outer pulse, the open lid and the last ripple

GOLD, CREAM, COPPER, BRONZE, BROWN = "#efba73", "#fbe0aa", "#db934c", "#cc9150", "#775a48"
TEAL, SEA, DEEP, SLATE = "#83c3c3", "#457783", "#275065", "#608b96"
SPARK = "M0-5Q.5-.65 4 0Q.5.65 0 5Q-.5.65-4 0Q-.5-.65 0-5"
TREE = "M-1 0V-3H-6L-3-8H-5L-2-13H-3L0-20L3-13H2L5-8H3L6-3H1V0Z"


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


def signal(mobile):
    begin, seconds, ground = 5.2, 2.4, 21.4
    if mobile:
        start, stars = 64, [(73, 9), (90, 24), (102, 19)]
    else:
        start, stars = 9, [(28, 11), (45, 20), (68, 7), (79, 10), (90, 24), (102, 19)]
    line = "".join(f"L{x} {y}" for x, y in stars) + "L124 13"
    track = Track(f"M{start} {ground}{line}")
    light, run = comet(track, begin, seconds)
    lands = begin + seconds
    art = [f'<path d="{track.d}" stroke="{SLATE}" stroke-width="1.05"/>']
    if not mobile:
        art += ['<path d="M68 7L64 20L90 24M64 20L45 20" stroke="#568692" opacity=".6"/>',
                '<circle cx="64" cy="20" r="1.75" fill="#83b4b9"/>', spark(45, 20, .84, GOLD)]
    art += [f'<circle cx="{x}" cy="{y}" r="1.75" fill="#83b4b9"/>' for x, y in stars]
    north = stars[0] if mobile else stars[2]
    art += [spark(*north, 1.18, GOLD), spark(105, 5, .52, GOLD, "tw"),
            f'<circle class="ring" cx="124" cy="13" r="10" stroke="{COPPER}" stroke-width=".82"/>',
            '<circle cx="124" cy="13" r="10" stroke="#bf8845" stroke-width=".82"/>'
            '<path d="M135 13H139.5M108.5 13H113M124 24V28M124-2V2" stroke="#be8b4a"/>',
            light]
    art += [spark(x, y, 1.15 if (x, y) == north else .8, "#ffe0a3", "fx flash", begin + seconds * track.share(x, y)) for x, y in stars]
    art.append(spark(124, 13, 1.6, GOLD, "beacon"))
    css = run + FLASH + TWINKLE + (
        ".ring{animation:ring 16s ease-out infinite}.beacon{animation:beacon 16s ease-in-out infinite}"
        + frames("ring", ((0, lands), "opacity:0;transform:scale(.5)"), (lands + .1, "opacity:1;transform:scale(.75)"),
                 ((lands + 1.7, CYCLE), "opacity:0;transform:scale(1.65)"))
        + frames("beacon", ((0, lands - .1), "transform:none"), (lands + .25, "transform:scale(1.45)"), ((lands + 1.3, CYCLE), "transform:none")))
    return ground, start, art, css, ".ring{transform-origin:124px 13px;opacity:0}"


def flight(mobile):
    begin, seconds, ground = 4.4, 3.4, 22.2
    start = 64 if mobile else 11
    trail = ("C84 24 93 7 82 6C69 5 77 33 108 12" if mobile else
             "C28 22 44 28 65 20C87 12 79 .5 68 5C53 11 74 33 108 12")
    track = Track(f"M{start} {ground}{trail}")
    lands = begin + seconds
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
        size = .32 + .68 * max(0, (i - 28) / 12) ** 1.6
        steps.append((begin + seconds * i / 40, f"opacity:1;transform:translate({num(x)}px,{num(y)}px)rotate({num(angle)}deg)scale({num(size)})"))
    starts, stops = (steps[i][1].replace("opacity:1", "opacity:0") for i in (0, -1))
    css = TWINKLE + (
        ".fly{animation:fly 16s linear infinite}.rest{animation:rest 16s infinite}.trail{animation:trail 16s linear infinite}"
        ".wind{animation:wind 16s ease-in-out infinite}"
        # Start the existing sequence just before takeoff. The plane flies from 1.6 to 5 s.
        ".fly,.rest,.trail,.wind{animation-delay:-2.8s}"
        + frames("fly", ((0, begin - .02), starts), *steps, ((lands + .02, CYCLE), stops))
        # Fade the plane in place before it retraces its route. Keep the nose inside the drawing.
        + frames("rest", (0, "opacity:1;transform:none"), (1.3, "transform:translate(-1.2px,1.4px)"),
                 (2.6, "transform:none;animation-timing-function:ease-in-out"),
                 (3.1, "opacity:1;transform:translate(-3px,1.8px);animation-timing-function:ease-in"),
                 (3.8, "opacity:0;transform:translate(4px,-3px)"), (3.82, "opacity:0;transform:none"),
                 (lands, "opacity:0;transform:none;animation-timing-function:step-end"),
                 (lands + .02, "opacity:1;transform:none;animation-timing-function:ease-out"),
                 (lands + .35, "transform:translate(2.6px,-1.7px);animation-timing-function:ease-in-out"), (lands + 1.3, "transform:none"),
                 *[(lands + 1.3 + 1.2 * i, f"transform:translate({'-1.2px,1.4px' if i % 2 else '0,0'})") for i in range(1, 6)],
                 (CYCLE, "opacity:1;transform:none"), tick=TICK)
        + frames("trail", ((0, 3.3), "stroke-dashoffset:0"), (4.2, "stroke-dashoffset:-101px"),
                 ((4.22, begin), "stroke-dashoffset:101px"), ((lands, CYCLE), "stroke-dashoffset:0"))
        + frames("wind", ((0, 3), "opacity:1;transform:none"), (3.7, "opacity:0;transform:translate(-9px,0)"),
                 (lands - .5, "opacity:0;transform:translate(7px,0)"), ((lands + .6, CYCLE), "opacity:1;transform:none")))
    art = [f'<defs><mask id="drawn" maskUnits="userSpaceOnUse" x="0" y="-4" width="140" height="40"><path class="trail" d="{track.d}" '
           'pathLength="100" stroke="#fff" stroke-width="5" stroke-dasharray="100.5 300"/></mask></defs>'
           f'<g mask="url(#drawn)"><path d="{track.d}" stroke="#ad8754" stroke-width="1.25" stroke-dasharray="3 4"/></g>',
           '<path class="wind" d="M91 3H101" stroke="#52828c"/>',
           spark(104, 25, .6, TEAL, "tw"),
           f'<g class="rest">{plane}</g><g class="fx fly">{flying}</g>']
    if not mobile:
        art += ['<path class="wind" d="M31 9H41M46 9H49" stroke="#52828c"/>', spark(22, 12, .75, TEAL, "tw2")]
    return ground, start, art, css, ""


def loot(mobile):
    begin, seconds, ground = 8, 3, 25.2
    # The phone shows a single complete jump and the chest.
    hops = [((66.5, 20), (120, 9), 3)]
    if not mobile:
        hops = [((4, ground), (38.5, 20), 6.6), ((38.5, 20), (66.5, 20), 5.6)] + hops
    leg = seconds / 3
    arrive = begin + seconds - len(hops) * leg
    path, coins = [], []
    for n, ((x, y), (u, v), top) in enumerate(hops):
        peak = (y - top) ** .5 / ((y - top) ** .5 + (v - top) ** .5)

        def thrown(t):
            """A throw from the start of the hop, over its top, down to its end."""
            end, part = (y, (peak - t) / peak) if t < peak else (v, (t - peak) / (1 - peak))
            return x + (u - x) * t, top + (end - top) * part ** 2

        path += [(arrive + leg * (n + i / 12), *thrown(i / 12)) for i in range(13)]
        coins += [(*thrown(t), arrive + leg * (n + t)) for t in ((.3, .42, .54, .66, .78) if n < len(hops) - 1 else (.12, .24, .36, .48, .60))]
    lands = begin + seconds
    steps = [(t, f"opacity:1;transform:translate({num(x)}px,{num(y)}px)") for t, x, y in path]
    starts, stops = (steps[i][1].replace("opacity:1", "opacity:0") for i in (0, -1))
    css = TWINKLE + (
        ".hop{animation:hop 16s linear infinite}.coin{animation:coin 16s linear infinite backwards}.pop{animation:pop 16s ease-out infinite backwards}"
        ".lid{animation:lid 16s ease-in-out infinite}.shine{animation:shine 16s ease-in-out infinite}"
        + frames("hop", ((0, arrive - .02), starts), *steps, ((lands + .02, CYCLE), stops))
        # Each coin leaves when the light reaches it. They come back a few seconds later, in the same order.
        + frames("coin", (0, "opacity:1;transform:none"), (.12, "opacity:1;transform:translate(0,-1.6px)scale(1.25)"),
                 ((.3, 3.4), "opacity:0;transform:translate(0,-3.4px)scale(.5)"), ((3.9, CYCLE), "opacity:1;transform:none"))
        + frames("pop", (0, "opacity:.9;transform:scale(.4)"), ((.5, CYCLE), "opacity:0;transform:scale(1.7)"))
        + frames("lid", ((0, lands - .75), "transform:none"), ((lands - .35, lands + .5), "transform:translate(0,-4.4px)"), ((lands + .95, CYCLE), "transform:none"))
        + frames("shine", ((0, lands - .7), "opacity:0;transform:scale(.6)"), (lands + .1, "opacity:1;transform:none"),
                 ((lands + 1.5, CYCLE), "opacity:0;transform:scale(1.15)")))
    art = ['<defs><radialGradient id="glow"><stop stop-color="#ffd98f" stop-opacity=".9"/><stop offset=".45" stop-color="#efa953" stop-opacity=".35"/>'
           '<stop offset="1" stop-color="#efa953" stop-opacity="0"/></radialGradient></defs>'
           f'<path d="M61 21.5H72" stroke="{SEA}" stroke-width="2"/><path d="M64 24H69.5" stroke="{DEEP}" stroke-width="1.6"/>']
    if not mobile:
        art += [f'<path d="M34 21.5H43" stroke="{SEA}" stroke-width="2"/><path d="M36.5 24H41" stroke="{DEEP}" stroke-width="1.6"/>',
                spark(52, 14, .58, TEAL, "tw2")]
    for x, y, when in coins:
        art.append(f'<g transform="translate({num(x)} {num(y)})"><g class="coin" style="animation-delay:{when:.2f}s"><circle r="1.55" fill="{GOLD}"/>'
                   f'<path d="M-.45-.6V.6" stroke="{CREAM}" stroke-width=".55"/></g>'
                   f'<circle class="fx pop" style="animation-delay:{when:.2f}s" r="2.4" stroke="{GOLD}" stroke-width=".6"/></g>')
    start = 62 if mobile else 4
    art += [f'<path d="M{start} {ground}H138M101 27.8H112M118 27.8H133" stroke="{SEA}" stroke-width=".96"/>',
            '<g transform="translate(120 9)"><ellipse class="fx shine" rx="20" ry="11" fill="url(#glow)"/></g>',
            f'<path d="M107 6.6H133V14H107Z" fill="{CREAM}"/>',
            f'<g class="lid"><path d="M106.5 11.4Q106.5 3.6 114 3.6H126Q133.5 3.6 133.5 11.4Z" fill="{DEEP}"/>'
            f'<path d="M110.4 11.4V4.6Q111.6 3.9 113.2 3.7V11.4ZM126.8 11.4V3.7Q128.4 3.9 129.6 4.6V11.4Z" fill="{COPPER}"/>'
            f'<path d="M106.5 11.4Q106.5 3.6 114 3.6H126Q133.5 3.6 133.5 11.4Z" stroke="{BRONZE}" stroke-width=".9"/></g>',
            f'<path d="M106.5 14H133.5V24.4H106.5Z" fill="{SEA}"/><path d="M106.5 20.6H133.5V24.4H106.5Z" fill="{DEEP}" opacity=".55"/>'
            f'<path d="M110.4 14H113.2V24.4H110.4ZM126.8 14H129.6V24.4H126.8Z" fill="{COPPER}"/>'
            f'<path d="M106.5 14H133.5V24.4H106.5Z" stroke="{BRONZE}" stroke-width=".9"/>'
            f'<path d="M117.8 12.6H122.2V17.6H117.8Z" fill="#eeb96f" stroke="{BRONZE}" stroke-width=".5"/><path d="M120 14.4V15.8" stroke="{BROWN}" stroke-width="1.1"/>',
            f'<g class="fx hop"><circle r="4.2" fill="url(#glow)"/><path transform="scale(.62)" d="{SPARK}" fill="#ffd894"/></g>',
            spark(86, 16, .66, GOLD, "tw")]
    return ground, start, art, css, ""


def range_(mobile):
    begin, seconds, ground = 11.6, 1.5, 24
    track = "M64 24L78 17L88 5.3" if mobile else "M8 24L33 16L47 18L64 5.3"
    light, run = comet(Track(track), begin, seconds)
    lands = begin + seconds
    css = run + TWINKLE + (
        ".sun{animation:sun 16s ease-in-out infinite}.halo{animation:halo 16s ease-in-out infinite}.warm{animation:warm 16s ease-in-out infinite}"
        ".lake{animation:lake 4.8s steps(24) infinite}.lake2{animation:lake 4.8s steps(24) -2.4s infinite}"
        + frames("sun", ((0, 9.4), "transform:none"), ((11.6, lands - .3), "transform:translate(0,17px)"), ((15.6, CYCLE), "transform:none"))
        + frames("halo", ((0, 9), "opacity:1"), ((10.8, lands), "opacity:0"), ((15.7, CYCLE), "opacity:1"))
        + frames("warm", ((0, 9), "opacity:.55"), ((11, lands), "opacity:0"), (15, "opacity:1"), (CYCLE, "opacity:.55"))
        + "@keyframes lake{0%,100%{transform:none;opacity:1}50%{transform:translate(4px,0);opacity:.5}}")
    if mobile:
        start, peak = 64, 91
        trees = [(65, .5), (71, .65), (76, .4), (119, .5), (126, 1), (133, .6), (138, .4)]
        hills = "M64 24L77 13L94 22L104 14L118 21L124 15L138 24Z"
        ridge = "M64 24L78 17L91 3L109 22L118 16L133 24Z"
        front = "M73 24L92 8L83 21L94 15L104 22L116 16L130 24Z"
        water = "M73 27H89M108 27H126"
        ripple = "M96 30H109"
    else:
        start, peak = 8, 67
        trees = [(82, .5), (89, .4), (105, .4), (110, .7), (116, .55), (123, 1), (130, .6), (135, .4), (27, .55), (32, .6), (38, .4)]
        hills = "M11 15H26L39 10L55 16L71 8L78 15L88 11L104 22H136L136 24H5L25 19Z"
        ridge = "M8 24L33 16L47 18L67 3L86 21L99 14L120 24Z"
        front = "M37 24L68 8L56 21L76 15L84 21L93 18L101 14L118 24Z"
        water = "M21 27H44M90 27H115"
        ripple = "M51 27H66M74 29.6H98"
    art = [f'<defs><clipPath id="sky"><path d="M0-9H140V{ground}H0Z"/></clipPath><radialGradient id="glow"><stop offset=".3" stop-color="#f3bd74" stop-opacity=".55"/>'
           '<stop offset="1" stop-color="#eab46c" stop-opacity="0"/></radialGradient></defs>'
           f'<g clip-path="url(#sky)"><g class="sun"><g transform="translate({peak + 21} 12)"><circle class="halo" r="14" fill="url(#glow)"/><circle r="8" fill="#eab46c"/></g></g></g>',
           f'<path d="{hills}" fill="#4f868e" opacity=".33"/><path d="{ridge}" fill="{DEEP}"/>'
           f'<g transform="translate({peak} 0)"><path d="M0 3L-10 16L-3 12L0 15L3 12L12 15Z" fill="#9fc9c4"/>'
           '<path class="warm" d="M0 3L0 15L3 12L12 15Z" fill="#ffdca4" opacity=".55"/></g>'
           f'<path d="{front}" fill="{SEA}"/>',
           f'<path d="M{start} 24H138" stroke="{SEA}" stroke-width=".96"/><path class="lake" d="{water}" stroke="{SEA}" stroke-width=".96"/>'
           f'<path class="lake2" d="{ripple}" stroke="{SEA}" stroke-width=".96"/>',
           spark(peak - 19, 7, .72, GOLD, "tw")]
    art += [f'<path transform="translate({x} 24)scale({num(s)})" fill="#366270" d="{TREE}"/>' for x, s in trees]
    return ground, start, [*art, light], css, ""


DRAWINGS = {"signal": signal, "flight": flight, "loot": loot, "range": range_}


def still_svg(svg):
    """Keep the resting artwork and discard all motion-only elements, including the second plane."""
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.fromstring(svg)
    for parent in reversed(list(root.iter())):
        for child in list(parent):
            tag = child.tag.split("}")[-1]
            classes = child.attrib.pop("class", "").split()
            if tag == "style" or {"fx", "ring"}.intersection(classes) or (tag == "g" and not len(child)):
                parent.remove(child)
            elif "animation-delay" in child.get("style", ""):
                del child.attrib["style"]
    return ET.tostring(root, encoding="unicode") + "\n"


def still_icon(name):
    return still_svg((ASSETS / f"{name}.svg").read_text(encoding="utf-8"))


def draw(name, mobile=False, still=False):
    ground, start, art, css, always = DRAWINGS[name](mobile)
    style = f"<style>.fx{{opacity:0}}{always}@media (prefers-reduced-motion:no-preference){{{css}}}</style>"
    body = "\n".join(art)
    # The picture scales down as one piece when space runs out. Only the leading line stretches.
    left = 58 if mobile else -4
    box = f'viewBox="{left} {TOP} {RIGHT - left} {BOTTOM - TOP}" preserveAspectRatio="xMaxYMax meet"'
    if mobile:
        size = f'width="{PHONE_WIDTH}" height="{HEIGHT}" {box}'
    else:
        size = f'width="100%" height="{HEIGHT}"'
        # Join the leading rule to the scaled scene in screen pixels.
        scale = HEIGHT / (BOTTOM - TOP)
        end = (RIGHT - start) * scale
        line = (ground - TOP) * scale
        body = ('<defs><linearGradient id="line"><stop stop-color="#54848c" stop-opacity="0"/>'
                '<stop offset="1" stop-color="#54848c" stop-opacity=".85"/></linearGradient></defs>\n'
                f'<rect y="{num(line - .5)}" height="1" fill="url(#line)" style="width:max(0px, 100% - {num(end)}px)"/>\n'
                f'<svg width="100%" height="{HEIGHT}" {box}>\n{body}\n</svg>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" {size} fill="none" stroke-linecap="round" stroke-linejoin="round">\n'
           f'{style}\n{body}\n</svg>\n')
    return still_svg(svg) if still else svg


if __name__ == "__main__":
    for heading in HEADINGS:
        for phone in (False, True):
            stem = heading + ("-mobile" if phone else "")
            for still in (False, True):
                path = ASSETS / f"{stem}{'-still' if still else ''}.svg"
                path.write_text(draw(heading, phone, still), encoding="utf-8", newline="\n")
    for icon in ICONS:
        (ASSETS / f"{icon}-still.svg").write_text(still_icon(icon), encoding="utf-8", newline="\n")
