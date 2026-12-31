import base64
import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

import animate_camp
import animate_hq
import animate_lookout
import animate_runpilot
import downloads_panel
import downloads_lookout
import make_mods_downloads_card as job
import section_art
from profile_cards import project_count

README = Path(__file__).resolve().parent.parent / "README.md"


class ProjectCountTests(unittest.TestCase):
    def test_counts_unique_project_links(self):
        with tempfile.TemporaryDirectory() as directory:
            readme = Path(directory) / "README.md"
            readme.write_text(
                "[Project](https://github.com/IsaiahAnson/Project)\n"
                "[Same](https://github.com/isaiahanson/project/tree/main)\n"
                "[Other](https://github.com/IsaiahAnson/Other-Project)\n"
                "[External](https://github.com/example/External)\n",
                encoding="utf-8",
            )
            self.assertEqual(project_count(readme), 2)

    def test_counts_html_links_once_with_markdown_links(self):
        with tempfile.TemporaryDirectory() as directory:
            readme = Path(directory) / "README.md"
            readme.write_text(
                '<a href="https://github.com/IsaiahAnson/Project"><img src="icon.png" alt="Project" /></a>\n'
                '<a href="https://github.com/IsaiahAnson/Project"><b>Project</b></a>\n'
                "[Project](https://github.com/IsaiahAnson/Project)\n"
                '<a href="https://github.com/IsaiahAnson/Other/tree/main">Other</a>\n'
                '<a href="https://github.com/IsaiahAnson?tab=repositories">All repositories</a>\n'
                '<a href="https://github.com/example/External">External</a>\n',
                encoding="utf-8",
            )
            self.assertEqual(project_count(readme), 2)

    def test_missing_project_links_is_an_error(self):
        with tempfile.TemporaryDirectory() as directory:
            readme = Path(directory) / "README.md"
            readme.write_text("# Profile\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "no project repository links"):
                project_count(readme)


def mods(top=23709, others=100):
    """Every published mod, with one count for the first and one for the rest."""
    return [(name, game, top if i == 0 else others) for i, (name, _, _, game) in enumerate(job.MODS)]


def archived_mods(top=23709, others=100):
    """The nine mods on the archived cavern panel, which stays as it was drawn."""
    return [row for row in mods(top, others) if row[1] in downloads_panel.GAMES]


class DownloadsPanelTests(unittest.TestCase):
    def test_shows_the_given_counts_and_date(self):
        svg = downloads_panel.draw(archived_mods(23709, 100), "January 2, 2027")
        title = ET.fromstring(svg).find("{http://www.w3.org/2000/svg}title").text
        self.assertIn("24,509 across 9 published mods as of January 2, 2027, 98% of the way to 25,000", title)
        self.assertNotIn("@@", svg)

    def test_every_reference_points_at_one_element(self):
        svg = downloads_panel.draw(archived_mods(), "January 2, 2027")
        ids = re.findall(r'\bid="([^"]+)"', svg)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLessEqual(set(re.findall(r"url\(#([^)]+)\)", svg)) | set(re.findall(r'href="#([^"]+)"', svg)), set(ids))

    def test_milestone_moves_on_when_it_is_reached(self):
        for total, goal in ((0, 25_000), (49_999, 50_000), (50_000, 75_000), (99_999, 100_000), (100_000, 150_000), (500_000, 750_000)):
            self.assertEqual(downloads_panel.next_goal(total), goal)

    def test_never_says_100_percent_before_the_milestone(self):
        self.assertIn(", 99% of the way to 50,000", downloads_panel.draw(archived_mods(49_999, 0), "January 2, 2027"))

    def test_liquid_stays_inside_the_tube_at_any_count(self):
        for top in (0, 7, 950, 23_709, 24_001, 38_000, 1_234_567):
            svg = downloads_panel.draw(archived_mods(top, 0), "January 2, 2027")
            levels = [float(y) for y in re.findall(r'<rect x="[\d.]+" y="([\d.]+)" width="50" height="[\d.]+" fill="url\(#liq', svg)]
            self.assertEqual(len(levels), 9)
            self.assertTrue(all(340 <= y <= 516 for y in levels), (top, levels))

    def test_every_published_mod_has_an_icon_and_a_known_game(self):
        for name, _, _, game in job.MODS:
            self.assertIn(game, downloads_lookout.GAMES)
            self.assertTrue((README.parent / "assets" / f"proj-{name.lower()}.png").is_file(), name)
        for name, _, _ in archived_mods():
            self.assertIn(name, downloads_panel.LABELS)


class Links(HTMLParser):
    """Every link in the README with the name a screen reader reads out.

    GitHub links an image to its own file when it is outside both a link and a <picture>; those are kept in `loose`.
    """
    def __init__(self, text):
        super().__init__()
        self.found, self.loose, self.link, self.in_picture = [], [], None, False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.link = [attrs["href"], ""]
        elif tag == "picture":
            self.in_picture = True
        elif tag == "img" and self.link:
            self.link[1] += attrs["alt"]
        elif tag == "img" and not self.in_picture:
            self.loose.append(attrs["src"])

    def handle_data(self, data):
        if self.link:
            self.link[1] += data

    def handle_endtag(self, tag):
        if tag == "a":
            self.found.append((self.link[0], self.link[1].strip()))
            self.link = None
        elif tag == "picture":
            self.in_picture = False


def without_motion(css):
    """The rules left for a reader who asks for reduced motion. The CSS comes without spaces."""
    start = css.find("@media(prefers-reduced-motion:no-preference){")
    if start < 0:
        return css
    depth, end = 1, css.index("{", start) + 1
    while depth:
        depth += {"{": 1, "}": -1}.get(css[end], 0)
        end += 1
    return css[:start] + without_motion(css[end:])


class LookoutTests(unittest.TestCase):
    def test_animated_hero_reuses_original_art_for_both_sizes(self):
        readme = README.read_text(encoding="utf-8")
        hero = readme.split("</picture>")[0]
        self.assertEqual(hero.count("(prefers-reduced-motion: reduce)"), 2)
        self.assertLess(hero.index("lookout-mobile.jpg"), hero.index("lookout.jpg"))
        self.assertLess(hero.index("lookout.jpg"), hero.index("lookout-mobile.svg"))
        for mobile, stem in [(False, "lookout"), (True, "lookout-mobile")]:
            path = README.parent / "assets/lookout" / (stem + ".svg")
            self.assertIn("assets/lookout/" + path.name, readme)
            data = path.read_text(encoding="utf-8")
            self.assertEqual(data, animate_lookout.draw(mobile))
            svg = ET.fromstring(data)
            self.assertIn("prefers-reduced-motion:no-preference", svg.find("{*}style").text)
            style = svg.find("{*}style").text
            self.assertEqual(style.count(" 8s steps("), 2)
            self.assertEqual(len(svg.findall('.//*[@class="lamp"]')), 1)
            self.assertEqual(len(svg.findall('.//*[@class="glint"]')), 4)
            self.assertIn(svg.find("{*}title").text, hero)
            src = svg.find(".//{*}image").get("{http://www.w3.org/1999/xlink}href")
            self.assertEqual(base64.b64decode(src.split(",")[1]), path.with_suffix(".jpg").read_bytes())

    def test_plugin_catalog_fits_one_column_with_counts_under_the_description(self):
        text = README.read_text(encoding="utf-8")
        self.assertEqual(text.count("<details>"), 2)
        catalog = text.split("Game plugins</h3>")[1].split("<details>")[1].split("</details>")[0]
        table = ET.fromstring(catalog[catalog.index("<table>"):catalog.index("</table>") + len("</table>")])
        names = []
        for row in table.findall("tr"):
            self.assertEqual(len(row), 1)
            cell = row.find("td")
            if cell is None:
                continue
            name = cell.find("a/b").text
            names.append(name)
            self.assertEqual(cell.find("a").get("href"), "https://github.com/IsaiahAnson/" + name)
            self.assertTrue(cell.find("br").tail.strip(), name)
            if name == "FA-Remaster":
                self.assertIsNone(cell.find("sub"))
            else:
                self.assertEqual(cell[-2].tag, "br")
                self.assertRegex(cell[-1].text, r"^\d+(?:\.\d+)?K?\+ downloads$")
        self.assertEqual(names, [m[0] for m in job.MODS] + ["FA-Remaster"])
        self.assertIn(f"All {len(names)} plugins", catalog)
        self.assertIn("https://thunderstore.io/c/repo/p/MentalizePez/REPOPathfinder/", catalog)

    def test_profile_art_and_role(self):
        text = README.read_text(encoding="utf-8")
        self.assertNotIn("AI Engineer", text)
        generator = (README.parent / "tools/lookout.html").read_text(encoding="utf-8")
        self.assertIn("c.fillText('Isaiah Anson'", generator)
        self.assertNotIn("AI Engineer", generator)
        intro = text.split("<h3>")[0]
        self.assertNotIn("federal", text.lower())
        self.assertIn("Open to Tier 2/3 and endpoint roles near D.C.", intro.replace("&nbsp;", " "))
        self.assertIn("My game plugins have <b>50K+&nbsp;downloads</b>", intro)
        self.assertEqual(Links(intro).found, [("https://github.com/IsaiahAnson/AgenticHQ", "Agentic HQ")])
        self.assertEqual(text.count('href="RunPilot.md"'), 2)
        self.assertIn("Walk through a sample playtest", text)
        self.assertNotIn("github.com/IsaiahAnson/RunPilot", text)
        overview = (README.parent / "RunPilot.md").read_text(encoding="utf-8")
        self.assertIn("Source not public", overview)
        self.assertEqual(project_count(README), len(job.MODS) + 5)  # GitHub-only mod and four developer tools
        self.assertNotRegex(re.sub("<[^>]+>", "", text + overview), r"(?i)\bmods?\b")
        self.assertNotIn("<code>", text)
        self.assertEqual(re.findall(r"&nbsp; ([^<]+)</h3>", text),
                         ["Now building", "Endpoint support", "Game plugins", "More tools"])
        for asset in re.findall(r'(?:src|srcset)="(assets/[^"]+)"', text):
            path = README.parent / asset
            self.assertTrue(path.is_file(), asset)
            if asset.endswith(".svg"):
                ET.parse(path)

    def test_section_drawings_keep_each_heading_on_one_line(self):
        text = README.read_text(encoding="utf-8")
        assets = README.parent / "assets/lookout"
        self.assertEqual([text.index(f"/{name}.svg") for name in section_art.HEADINGS],
                         sorted(text.index(f"/{name}.svg") for name in section_art.HEADINGS))
        for title, art, icon in (("Endpoint support", "signal", "endpoint"), ("Now building", "flight", "pilot"),
                                 ("Game plugins", "loot", "mods"), ("More tools", "range", "tools")):
            heading = text.split(f" {title}</h3>")[0].rsplit("<h3>", 1)[1]
            scenes, icons = ET.fromstring("<h3>" + heading.replace("&nbsp;", " ") + "</h3>")
            # Leave space for GitHub's 20 px padding beside a right-aligned drawing at 320 px.
            self.assertEqual([node.get("width") for node in scenes], ["36", "72", "46%"] * 2)
            self.assertEqual(scenes[-1].get("align"), "right")
            self.assertEqual(icons[-1].get("width"), "22")
            for node in [*scenes, icons[-1]]:
                self.assertEqual(node.get("height"), "30")
            for i, node in enumerate(scenes):
                still, mobile = i < 3, i % 3 != 2
                file = art + ("-mobile" if mobile else "") + ("-still" if still else "") + ".svg"
                self.assertEqual(node.get("srcset", node.get("src")), "assets/lookout/" + file)
                media = node.get("media", "")
                self.assertEqual("prefers-reduced-motion: reduce" in media, still)
                if mobile:
                    self.assertIn(f"(max-width: {359 if i % 3 == 0 else 600}px)", media)
                self.assertEqual((assets / file).read_text(encoding="utf-8"), section_art.draw(art, mobile, still))
            self.assertEqual(icons[0].get("media"), "(prefers-reduced-motion: reduce)")
            self.assertEqual(icons[0].get("srcset"), f"assets/lookout/{icon}-still.svg")
            self.assertEqual(icons[-1].get("src"), f"assets/lookout/{icon}.svg")
            self.assertEqual((assets / f"{icon}-still.svg").read_text(encoding="utf-8"), section_art.still_icon(icon))

    def test_divider_art_scales_as_a_unit_with_room_for_motion(self):
        for mobile in (False, True):
            for name in section_art.HEADINGS:
                with self.subTest(name=name, mobile=mobile):
                    svg = ET.fromstring(section_art.draw(name, mobile))
                    scene = svg if mobile else svg.find("{*}svg")
                    self.assertEqual(scene.get("preserveAspectRatio"), "xMaxYMax meet")
                    left, top, width, height = map(float, scene.get("viewBox").split())
                    ground, start, *_ = section_art.DRAWINGS[name](mobile)
                    self.assertLess(left, start)
                    self.assertGreater(left + width, 140)  # rightmost tick of the compass
                    self.assertLess(top, -4)  # room above the open chest and its glow
                    self.assertGreater(top + height, ground + 7)  # pulse and lake ripples
                    self.assertIsNone(scene.find(".//{*}mask[@id='fade']"))

    def test_both_camp_sizes_are_self_contained_and_respect_reduced_motion(self):
        readme = README.read_text(encoding="utf-8")
        camp = readme.split("<picture>")[-1].split("</picture>")[0]
        self.assertEqual(camp.count("(prefers-reduced-motion: reduce)"), 2)
        self.assertLess(camp.index("camp-mobile.webp"), camp.index("camp.webp"))
        self.assertLess(camp.index("camp.webp"), camp.index("camp-mobile.svg"))
        for mobile, filename in ((False, "camp.svg"), (True, "camp-mobile.svg")):
            path = README.parent / "assets/lookout" / filename
            data = path.read_text(encoding="utf-8")
            self.assertEqual(data, animate_camp.draw(mobile))
            self.assertNotRegex(data, r"@keyframes (fall|leap|flare|burst)\b")
            svg = ET.fromstring(data)
            style = svg.find("{*}style").text
            self.assertIn("prefers-reduced-motion:no-preference", style)
            self.assertIn(".flame{opacity:.4}", style)  # without motion the fire still burns, and nothing else is added
            self.assertIn(".fx{opacity:0}", style)
            src = svg.find("{*}image").get("{http://www.w3.org/1999/xlink}href")
            self.assertTrue(src.startswith("data:image/"))
            self.assertEqual(base64.b64decode(src.split(",")[1]), path.with_suffix(".webp").read_bytes())

    def test_downloads_lookout_keeps_stars_clear_of_text_zones(self):
        for mobile in (True, False):
            svg = ET.fromstring(downloads_lookout.draw(mods(24714, 1000), "December 19, 2026", mobile=mobile))
            stars = svg.findall("{*}g/{*}circle")
            self.assertGreater(len(stars), 0)
            for star in stars:
                cx, cy = int(star.get("cx")), int(star.get("cy"))
                self.assertFalse(downloads_lookout._in_text_zone(cx, cy, mobile), (mobile, cx, cy))

    def test_downloads_lookout_uses_tspan_for_downloads_label_below_one_million(self):
        for mobile in (True, False):
            svg = ET.fromstring(downloads_lookout.draw(mods(24714, 1000), "December 19, 2026", mobile=mobile))
            tspans = svg.findall(".//{*}tspan")
            self.assertEqual([t.text for t in tspans], ["downloads"])
            big = ET.fromstring(downloads_lookout.draw(mods(1_234_567, 1000), "December 19, 2026", mobile=mobile))
            self.assertEqual(big.findall(".//{*}tspan"), [])
            self.assertIn("downloads", [t.text for t in big.findall("{*}text")])

    def bar(self, rows, mobile):
        """(x, width, colour) of each part of the bar."""
        svg = ET.fromstring(downloads_lookout.draw(rows, "January 2, 2027", mobile=mobile))
        return [(float(r.get("x")), float(r.get("width")), r.get("fill")) for r in svg.findall("{*}rect")]

    def test_both_sizes_show_the_same_split_and_total(self):
        for mobile in (True, False):
            svg = ET.fromstring(downloads_lookout.draw(mods(1000, 100), "January 2, 2027", mobile=mobile))
            title = svg.find("{*}title").text
            self.assertIn("2,100 across 12 published plugins", title)
            self.assertIn("R.E.P.O.: 1,200. Grain Rot: 600. Risk of Rain 2: 300.", title)
            texts = [t.text for t in svg.findall("{*}text")]
            self.assertIn("Thunderstore · 12 plugins · January 2, 2027", texts)
            for game, count in (("R.E.P.O.", "1,200"), ("Grain Rot", "600"), ("Risk of Rain 2", "300")):
                self.assertEqual(texts[texts.index(game) + 1], count)
            parts = self.bar(mods(1000, 100), mobile)
            self.assertEqual([p[2] for p in parts], list(downloads_lookout.GAMES.values()))
            self.assertAlmostEqual(parts[0][1] / parts[1][1], 2, places=3)
            self.assertAlmostEqual(parts[1][1] / parts[2][1], 2, places=3)

    def test_a_small_share_stays_visible_and_the_bar_keeps_its_length(self):
        def rows(*counts):
            return [(game, game, n) for game, n in zip(downloads_lookout.GAMES, counts)]
        for mobile in (True, False):
            even, small = self.bar(rows(1, 1, 1), mobile), self.bar(rows(35_000, 14_000, 1), mobile)
            self.assertGreaterEqual(small[2][1], 4)
            self.assertEqual(small[0][0], even[0][0])
            self.assertAlmostEqual(sum(small[2][:2]), sum(even[2][:2]), places=2)
            for before, after in zip(small, small[1:]):
                self.assertAlmostEqual(after[0] - sum(before[:2]), 2, places=2)  # a gap between the parts
            self.assertEqual(len(self.bar(rows(5, 5, 0), mobile)), 2)  # a game at zero draws nothing

    def test_empty_counts_do_not_draw_a_fake_share(self):
        for mobile in (True, False):
            self.assertEqual(len(self.bar(mods(0, 0), mobile)), 1)  # the empty track

    def test_unexpected_data_fails(self):
        for rows in (mods(-1), mods()[:2], mods() + [("Unknown", "Other", 1)]):
            with self.assertRaises(ValueError):
                downloads_lookout.draw(rows, "January 2, 2027")

    def test_every_drawing_stands_still_for_readers_who_ask_for_less_motion(self):
        files = set(re.findall(r'"(assets/lookout/[^"]+[.]svg)"', README.read_text(encoding="utf-8")))
        drawings = {file: (README.parent / file).read_text(encoding="utf-8") for file in files}
        for mobile in (True, False):
            drawings["downloads", mobile] = downloads_lookout.draw(mods(), "January 2, 2027", mobile=mobile)
        moving = 0
        for name, data in drawings.items():
            svg = ET.fromstring(data)
            self.assertEqual(svg.findall(".//{*}animate") + svg.findall(".//{*}animateTransform") + svg.findall(".//{*}script"), [], name)
            css = "".join("".join(style.text.split()) for style in svg.findall(".//{*}style"))
            if "-still.svg" in name:
                self.assertNotRegex(data, "animation|@keyframes")
            moving += "animation:" in css
            self.assertNotIn("animation:", without_motion(css), name)
        self.assertGreater(moving, 15)

    def test_downloads_are_static_at_both_sizes(self):
        for mobile in (True, False):
            svg = ET.fromstring(downloads_lookout.draw(mods(), "January 2, 2027", mobile=mobile))
            self.assertEqual(svg.get("viewBox"), "0 0 360 136" if mobile else "0 0 680 125")
            self.assertNotRegex(ET.tostring(svg, encoding="unicode"), r"animation|@keyframes")
            words = svg.findall(".//{*}text")
            self.assertEqual(words, svg.findall("{*}text"))  # none sits in a group that could be animated
            self.assertEqual({word.get("class") for word in words}, {None})

    def test_plugin_downloads_match_the_packages_in_the_daily_job(self):
        text = README.read_text(encoding="utf-8")
        shelf = text.split("Game plugins</h3>")[1].split("<details>")[0]
        picks = Links(shelf).found
        packages = {name: (ns, pkg, game) for name, ns, pkg, game in job.MODS}
        expected = ["REPOPerformanceKit", "REPOPathfinder", "RotRadarMinimap"]
        self.assertEqual([label for _, label in picks], [name + " ↗" for name in expected])
        for (href, _), name in zip(picks, expected):
            ns, pkg, game = packages[name]
            community = {"R.E.P.O.": "repo", "Grain Rot": "grain-rot"}[game]
            self.assertEqual(href, f"https://thunderstore.io/c/{community}/p/{ns}/{pkg}/")
            self.assertIn(f'assets/proj-{name.lower()}.png', shelf)
        self.assertIn(f"{len(job.MODS)} plugins on Thunderstore", shelf)
        self.assertIn("1 on GitHub only", shelf.replace("&nbsp;", " "))
        self.assertNotRegex(shelf, r'alt="[^"]*(\d+K\+|[\d,]{5,})')

    def test_project_banners_offer_two_stills_before_animation(self):
        text = README.read_text(encoding="utf-8")
        section = text.split("Now building</h3>")[1].split("<h3>")[0]
        banners = re.findall(r"<picture>.*?</picture>", section, re.S)
        self.assertEqual(len(banners), 3)
        self.assertIn(banners[1], (README.parent / "RunPilot.md").read_text(encoding="utf-8"))
        for stem, banner in zip(("agentic-hq", "runpilot", "faultranger"), banners):
            phone, desktop, motion, image = ET.fromstring(banner)
            reduced = "(prefers-reduced-motion: reduce)"
            self.assertEqual(phone.get("media"), reduced + " and (max-width: 960px)")
            self.assertEqual(desktop.get("media"), reduced)
            self.assertEqual(motion.get("media"), "(max-width: 960px)")
            for node, suffix in [(phone, "-mobile"), (desktop, "")]:
                file = f"assets/lookout/{stem}{suffix}.webp"
                self.assertEqual(node.get("srcset"), file)
                data = (README.parent / file).read_bytes()
                self.assertEqual(data[8:12], b"WEBP")
                self.assertNotIn(b"ANIM", data[:40])
            self.assertEqual(motion.get("srcset"), f"assets/lookout/{stem}-mobile.svg")
            self.assertEqual(image.get("src"), f"assets/lookout/{stem}.svg")

    def test_hq_leads_with_a_labeled_demo_and_stationary_wordmark(self):
        text = README.read_text(encoding="utf-8")
        first = text.split("Now building</h3>")[1].split('href="RunPilot.md"')[0]
        self.assertIn('href="https://github.com/IsaiahAnson/AgenticHQ"', first)
        self.assertIn(animate_hq.TITLE, first)
        demo = first.split("<details>")[1].split("</details>")[0]
        self.assertIn("Demo data</summary>", demo)
        self.assertIn('src="assets/lookout/agentic-hq-dashboard.webp"', demo)
        self.assertIn('/docs/screenshots/home.webp"', demo)
        for mobile, stem in ((False, "agentic-hq"), (True, "agentic-hq-mobile")):
            path = README.parent / "assets/lookout" / (stem + ".svg")
            self.assertEqual(path.read_text(encoding="utf-8"), animate_hq.draw(mobile))
            root = ET.parse(path).getroot()
            image = root.find("{*}image")
            self.assertIsNone(image.get("class"))
            uri = image.get("{http://www.w3.org/1999/xlink}href")
            self.assertEqual(base64.b64decode(uri.split(",")[1]), path.with_suffix(".webp").read_bytes())
            self.assertIn("receive 16s", root.find("{*}style").text)
            self.assertIn("animation-delay:4.5s", animate_runpilot.draw("runpilot" + ("-mobile" if mobile else "") + ".svg"))
            self.assertIn("animation:home 16s", animate_camp.draw(mobile))

    def test_every_link_has_a_name_that_leads_to_one_page(self):
        links = Links(README.read_text(encoding="utf-8"))
        self.assertEqual(links.loose, [])
        pages = {}
        for href, name in links.found:
            self.assertTrue(name, href)
            self.assertEqual(pages.setdefault(name, href), href, name)

    def test_runpilot_banner_has_both_sizes_and_respects_reduced_motion(self):
        text = README.read_text(encoding="utf-8")
        banner = text.split("Now building</h3>")[1].split("</details>")[1].split("</a>")[0]
        self.assertIn('href="RunPilot.md"', banner)
        self.assertLess(banner.index("assets/lookout/runpilot-mobile.svg"), banner.index("assets/lookout/runpilot.svg"))
        for filename in ("runpilot.svg", "runpilot-mobile.svg"):
            data = (README.parent / "assets/lookout" / filename).read_text(encoding="utf-8")
            self.assertEqual(data, animate_runpilot.draw(filename))
            self.assertNotIn("@keyframes orbit", data)
            svg = ET.fromstring(data)
            self.assertIn(f'alt="{svg.find("{*}title").text}"', banner)
            tracks = svg.findall('.//{*}g[@class="fx rain"]')
            self.assertEqual(len(tracks), 3)
            for track in tracks:
                tile, repeat = track
                self.assertEqual(repeat.get("{http://www.w3.org/1999/xlink}href"), "#" + tile.get("id"))
                self.assertEqual(int(repeat.get("y")), -animate_runpilot.PITCH)
                period = float(re.search(r"--time:([.\d]+)s", track.get("style"))[1])
                passes = animate_runpilot.RUN / period
                self.assertAlmostEqual(passes, round(passes))

    def test_faultranger_follows_runpilot_and_keeps_both_crops(self):
        section = README.read_text(encoding="utf-8").split("Now building</h3>")[1].split("Endpoint support</h3>")[0]
        banner = section[section.index("<b>RunPilot</b>"):section.index("<b>FaultRanger</b>")]
        self.assertIn("Source not public", section)
        self.assertNotIn("github.com/IsaiahAnson/FaultRanger", section)
        _, _, source, image = ET.fromstring(banner[banner.index("<picture>"):banner.index("</picture>") + len("</picture>")])
        self.assertEqual((source.tag, image.tag), ("source", "img"))
        self.assertEqual(source.get("media"), "(max-width: 960px)")
        self.assertIn("FaultRanger", image.get("alt"))
        for file, suffix in [(source.get("srcset"), "-mobile"), (image.get("src"), "")]:
            self.assertEqual(file, f"assets/lookout/faultranger{suffix}.svg")
            svg = ET.parse(README.parent / file).getroot()
            pilot = ET.parse(README.parent / f"assets/lookout/runpilot{suffix}.svg").getroot()
            for attr in ("width", "height"):
                self.assertEqual(svg.get(attr), pilot.get(attr))
            _, _, width, height = map(float, svg.get("viewBox").split())
            self.assertAlmostEqual(width / height, int(svg.get("width")) / int(svg.get("height")), places=6)
            wordmark = svg.find('.//{*}g[@id="wordmark"]')
            self.assertEqual(wordmark.get("aria-label"), "FaultRanger")
            self.assertIsNone(wordmark.find('.//*[@class]'))
            css = "".join(svg.find("{*}style").text.split())
            self.assertIn("animation-duration:16s", css)
            self.assertRegex(svg.find("{*}style").text, r"\.polar\s+\.fx\s*\{\s*animation-duration:\s*8s")
            self.assertEqual({g.get("id") for g in svg.findall('.//{*}g[@class="polar"]')},
                             {"northern-lights", "reflected-light"})
            self.assertNotIn("animation-", without_motion(css))


class DailyJobTests(unittest.TestCase):
    def run_job(self, folder, counts):
        (folder / "counts.json").write_text(json.dumps(counts), encoding="utf-8")
        argv = ["job", "--out-dir", str(folder / "out"), "--readme", str(README), "--counts", str(folder / "counts.json"), "--date", "2027-01-02"]
        with mock.patch.object(sys, "argv", argv):
            return job.main()

    def test_runs_without_installed_packages_and_writes_the_panel(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "counts.json").write_text(json.dumps({pkg: 1000 for _, _, pkg, _ in job.MODS}), encoding="utf-8")
            subprocess.run([sys.executable, "-B", "-S", "-E", job.__file__, "--out-dir", str(folder / "out"), "--readme", str(README),
                            "--counts", str(folder / "counts.json"), "--date", "2027-01-02"], check=True, capture_output=True)
            for file in ("downloads-panel.svg", "downloads-mobile.svg"):
                self.assertIn("12,000 across 12 published plugins as of January 2, 2027",
                              (folder / "out" / file).read_text(encoding="utf-8"))

    def test_a_missing_count_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            counts = {pkg: 1000 for _, _, pkg, _ in job.MODS[1:]}
            self.assertEqual(self.run_job(Path(directory), counts), 1)
            self.assertFalse((Path(directory) / "out").exists())

    def test_a_panel_that_cannot_be_drawn_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(downloads_lookout, "draw", side_effect=OSError("render failed")):
            with self.assertRaises(OSError):
                self.run_job(Path(directory), {pkg: 1000 for _, _, pkg, _ in job.MODS})
            self.assertFalse((Path(directory) / "out").exists())

    def test_the_workflow_publishes_the_image_the_readme_loads(self):
        workflow = (README.parent / ".github" / "workflows" / "downloads-card.yml").read_text(encoding="utf-8")
        self.assertIn("IsaiahAnson/stats/downloads-panel.svg", README.read_text(encoding="utf-8"))
        self.assertIn("git add downloads-panel.svg downloads-mobile.svg", workflow)
        self.assertIn("IsaiahAnson/stats/downloads-mobile.svg", README.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
