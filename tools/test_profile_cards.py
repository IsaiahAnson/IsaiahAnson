import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

import downloads_panel
import make_mods_downloads_card as job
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


class DownloadsPanelTests(unittest.TestCase):
    def test_shows_the_given_counts_and_date(self):
        svg = downloads_panel.draw(mods(23709, 100), "January 2, 2027")
        title = ET.fromstring(svg).find("{http://www.w3.org/2000/svg}title").text
        self.assertIn("24,509 across 9 published mods as of January 2, 2027, 98% of the way to 25,000", title)
        self.assertNotIn("@@", svg)

    def test_every_reference_points_at_one_element(self):
        svg = downloads_panel.draw(mods(), "January 2, 2027")
        ids = re.findall(r'\bid="([^"]+)"', svg)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLessEqual(set(re.findall(r"url\(#([^)]+)\)", svg)) | set(re.findall(r'href="#([^"]+)"', svg)), set(ids))

    def test_milestone_moves_on_when_it_is_reached(self):
        for total, goal in ((0, 25_000), (49_999, 50_000), (50_000, 75_000), (99_999, 100_000), (100_000, 150_000), (500_000, 750_000)):
            self.assertEqual(downloads_panel.next_goal(total), goal)

    def test_never_says_100_percent_before_the_milestone(self):
        self.assertIn(", 99% of the way to 50,000", downloads_panel.draw(mods(49_999, 0), "January 2, 2027"))

    def test_liquid_stays_inside_the_tube_at_any_count(self):
        for top in (0, 7, 950, 23_709, 24_001, 38_000, 1_234_567):
            svg = downloads_panel.draw(mods(top, 0), "January 2, 2027")
            levels = [float(y) for y in re.findall(r'<rect x="[\d.]+" y="([\d.]+)" width="50" height="[\d.]+" fill="url\(#liq', svg)]
            self.assertEqual(len(levels), 9)
            self.assertTrue(all(340 <= y <= 516 for y in levels), (top, levels))

    def test_every_published_mod_has_a_label_an_icon_and_a_known_game(self):
        for name, _, _, game in job.MODS:
            self.assertIn(name, downloads_panel.LABELS)
            self.assertIn(game, downloads_panel.GAMES)
            self.assertTrue((README.parent / "assets" / f"proj-{name.lower()}.png").is_file(), name)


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
            self.assertIn("9,000 across 9 published mods as of January 2, 2027", (folder / "out" / "downloads-panel.svg").read_text(encoding="utf-8"))

    def test_a_missing_count_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            counts = {pkg: 1000 for _, _, pkg, _ in job.MODS[1:]}
            self.assertEqual(self.run_job(Path(directory), counts), 1)
            self.assertFalse((Path(directory) / "out").exists())

    def test_a_panel_that_cannot_be_drawn_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(downloads_panel, "DATA_FILE", "missing.json"):
            with self.assertRaises(OSError):
                self.run_job(Path(directory), {pkg: 1000 for _, _, pkg, _ in job.MODS})
            self.assertFalse((Path(directory) / "out").exists())

    def test_the_workflow_publishes_the_image_the_readme_loads(self):
        workflow = (README.parent / ".github" / "workflows" / "downloads-card.yml").read_text(encoding="utf-8")
        self.assertIn("IsaiahAnson/stats/downloads-panel.svg", README.read_text(encoding="utf-8"))
        self.assertIn("git add downloads-panel.svg", workflow)


if __name__ == "__main__":
    unittest.main()
