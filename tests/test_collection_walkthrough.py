import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "collection_walkthrough", ROOT / "examples" / "collection_walkthrough.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CollectionWalkthroughTests(unittest.TestCase):
    def test_seed_walkthrough_is_deterministic(self):
        summary = MODULE.main()
        self.assertEqual(summary["artifacts"], 12)
        self.assertEqual(summary["on_display"], 9)
        self.assertEqual(summary["river_matches"], ["art-0001", "art-0011"])
        self.assertEqual(summary["health_status"], 200)


if __name__ == "__main__":
    unittest.main()
