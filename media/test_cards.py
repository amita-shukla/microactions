import json
import unittest
from pathlib import Path

from build_previews import refresh_preview


HERE = Path(__file__).resolve().parent


class CardCatalogTests(unittest.TestCase):
    def read_catalog(self, category):
        path = HERE / category / "cards.json"
        self.assertTrue(path.is_file(), f"Missing {path.relative_to(HERE)}")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_all_categories_have_card_metadata_with_real_media(self):
        expected = {"mobility": 23, "eyes": 2, "bodyweight": 2, "hydration": 1}
        ids = set()
        for category, count in expected.items():
            with self.subTest(category=category):
                cards = self.read_catalog(category)
                self.assertEqual(len(cards), count)
                for card in cards:
                    self.assertNotIn(card["id"], ids)
                    ids.add(card["id"])
                    self.assertEqual(card["category"], category)
                    self.assertTrue(card["title"])
                    self.assertTrue(card["instructions"])
                    if card["id"] != "shoulder-rolls":
                        self.assertGreater(card["estimatedSeconds"], 0)
                    media = card["media"]
                    self.assertGreater(media["width"], 0)
                    self.assertGreater(media["height"], 0)
                    formats = ("svg", "gif", "poster") if category == "mobility" else ("svg",)
                    for kind in formats:
                        asset = HERE / category / media[kind]
                        self.assertTrue(asset.is_file(), asset)

    def test_mobility_cards_use_approved_setup_groups(self):
        groups = {}
        for card in self.read_catalog("mobility"):
            self.assertIn("subCategory", card, card["id"])
            groups.setdefault(card["subCategory"], set()).add(card["id"])
        self.assertEqual(groups, {
            "Floor mobility": {"knees-to-chest", "leg-stretches", "half-push-ups", "knee-rolls",
                               "arching-and-hollowing", "shoulder-lift"},
            "Seated mobility": {"squaring-shoulders", "cross-body-stretch", "neck-tilt",
                                "neck-tilt-side-to-side", "neck-turn", "neck-stretch",
                                "shoulder-rolls", "wrist-exercises", "seated-leg-lifts",
                                "seated-spinal-twists", "interlaced-arm-reach", "overhead-side-stretch",
                                "namaste-stretch", "shake-out-hands"},
            "Standing mobility": {"wall-shoulder-shrug", "get-up-and-move", "standing-back-bend"},
        })

    def test_eye_timer_is_in_catalog_and_distinct_from_estimated_card_time(self):
        distance, blink = self.read_catalog("eyes")
        self.assertEqual(distance["id"], "eye-distance")
        self.assertEqual(distance["estimatedSeconds"], 25)
        self.assertEqual(distance["timer"]["seconds"], 20)
        self.assertIn("chime", distance["timer"]["hint"])
        self.assertNotIn("timer", blink)

    def test_static_previews_match_their_catalogs(self):
        for category in ("eyes", "bodyweight", "hydration"):
            with self.subTest(category=category):
                preview = (HERE / category / "preview.html").read_text(encoding="utf-8")
                self.assertEqual(preview, refresh_preview(preview, self.read_catalog(category)))


if __name__ == "__main__":
    unittest.main()
