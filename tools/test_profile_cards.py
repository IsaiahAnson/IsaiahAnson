import tempfile
import unittest
from pathlib import Path

from profile_cards import project_count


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

    def test_missing_project_links_is_an_error(self):
        with tempfile.TemporaryDirectory() as directory:
            readme = Path(directory) / "README.md"
            readme.write_text("# Profile\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "no project repository links"):
                project_count(readme)


if __name__ == "__main__":
    unittest.main()
