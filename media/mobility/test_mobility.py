import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

from poses import DEMOS


HERE = Path(__file__).resolve().parent


class MediaLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        self.links.extend(value for key, value in attrs if key in {"href", "src", "srcset"})


class MobilityTests(unittest.TestCase):
    def setUp(self):
        cards = json.loads((HERE / "cards.json").read_text(encoding="utf-8"))
        self.cards = {card["id"]: card for card in cards}
        self.assertEqual(len(cards), len(self.cards), "Duplicate card IDs")

    def test_neck_cards_keep_requested_dosage(self):
        for slug, holds in {
            "neck-tilt": 1,
            "neck-tilt-side-to-side": 2,
            "neck-turn": 2,
            "neck-stretch": 2,
        }.items():
            with self.subTest(slug=slug):
                self.assertIn(slug, self.cards.keys())
                card = self.cards[slug]
                self.assertEqual(card["category"], "mobility")
                self.assertEqual(card["holdSeconds"], 5)
                self.assertEqual(card["repetitions"], 5)
                self.assertEqual(card.get("holdsPerRepetition", 1), holds)
                self.assertGreaterEqual(card["estimatedSeconds"], 25 * holds)
        self.assertFalse(self.cards.keys() & {"side-press", "chin-press", "side-press-and-chin-press"})

    def test_shoulder_rolls_keeps_standalone_artwork(self):
        self.assertFalse((HERE.parent / "shoulder-rolls").exists())
        self.assertIn("shoulder-rolls", self.cards.keys())
        self.assertNotIn("holdSeconds", self.cards["shoulder-rolls"])
        self.assertTrue((HERE / "shoulder-rolls" / "export.py").is_file())
        self.assertTrue((HERE / "shoulder-rolls" / "options" / "a-original.svg").is_file())

    def test_desk_break_cards_keep_the_requested_movements_and_ranges(self):
        for slug, (title, cues) in {
            "wrist-exercises": ("Wrist Exercises", ("palms facing down", "up and down",
                                                   "side to side", "a few times during the day")),
            "seated-leg-lifts": ("Seated Leg Lifts", ("5–10 seconds", "10–15 repetitions for each leg")),
            "seated-spinal-twists": ("Seated Spinal Twists", ("outside of your left knee", "15–30 seconds",
                                                            "other side")),
            "get-up-and-move": ("Get Up and Move!", ("stand up", "walk")),
        }.items():
            with self.subTest(slug=slug):
                self.assertIn(slug, self.cards.keys())
                card = self.cards[slug]
                self.assertEqual(card["title"], title)
                self.assertEqual(card["category"], "mobility")
                instructions = " ".join(card["instructions"]).lower()
                for cue in cues:
                    self.assertIn(cue, instructions)
                if slug == "wrist-exercises":
                    self.assertEqual(instructions.count("15–20 seconds"), 2)

    def test_desk_break_demos_move_and_return_to_the_start(self):
        for slug, expected_captions in {
            "wrist-exercises": {"Bend up and down", "Bend side to side"},
            "seated-leg-lifts": {"Extend one leg", "Extend the other leg"},
            "seated-spinal-twists": {"Twist to your left", "Twist to your right"},
            "get-up-and-move": {"Stand tall", "March in place"},
        }.items():
            with self.subTest(slug=slug):
                self.assertIn(slug, DEMOS.keys())
                _, frames = DEMOS[slug]
                self.assertEqual(frames[0][0], 0)
                self.assertEqual(frames[0][1:], frames[-1][1:])
                self.assertEqual(frames[-1][0], 1)
                for caption in expected_captions:
                    self.assertTrue(any(label == caption and pose != frames[0][1]
                                        for _, pose, label in frames))

    def test_wrist_illustration_labels_each_view_with_its_motion(self):
        slug = "wrist-exercises"
        svg = ElementTree.parse(HERE / slug / f"{slug}.svg")
        poster = svg.find("./{*}g[@class='poster']")
        labels = {element.text for element in svg.findall("./{*}text") + poster.findall(".//{*}text")}
        self.assertIn("Side view · up and down", labels)
        self.assertIn("Top view · side to side", labels)
        overhead = poster.find(".//{*}g[@data-view='wrist-overhead']")
        self.assertIsNotNone(overhead)
        _, frames = DEMOS[slug]
        for caption, moving, stable in (
            ("Bend up and down", "side_angle", "top_angle"),
            ("Bend side to side", "top_angle", "side_angle"),
        ):
            with self.subTest(caption=caption):
                poses = [pose for _, pose, label in frames if label == caption]
                angles = [getattr(pose, moving) for pose in poses]
                self.assertLess(min(angles), 0)
                self.assertGreater(max(angles), 0)
                self.assertTrue(all(getattr(pose, stable) == 0 for pose in poses))

    def test_spinal_twist_uses_a_side_view_with_planted_feet(self):
        view, frames = DEMOS["seated-spinal-twists"]
        self.assertEqual(view, "twist-side")
        seated = frames[0][1]
        for _, pose, _ in frames:
            self.assertEqual(pose.legs, seated.legs)
            self.assertEqual(pose.hips, seated.hips)

    def test_spinal_twist_arrowheads_follow_the_curve_in_both_directions(self):
        slug = "seated-spinal-twists"
        svg = ElementTree.parse(HERE / slug / f"{slug}.svg")
        motion = svg.find("./{*}g[@class='motion']")
        ends = []
        for side in ("left", "right"):
            with self.subTest(side=side):
                group = next(group for group in motion.findall("./{*}g")
                             if any(text.text == f"Twist to your {side}" for text in group.findall("./{*}text")))
                shaft, head = group.findall(".//{*}g[@class='movement-arrow']/{*}path")
                _, _, cx, cy, ex, ey = map(float, re.findall(r"-?\d+(?:\.\d+)?", shaft.get("d")))
                ax, ay, tx, ty, bx, by = map(float, re.findall(r"-?\d+(?:\.\d+)?", head.get("d")))
                ends.append(ex)
                self.assertEqual((tx, ty), (ex, ey))
                dx, dy = ex - cx, ey - cy
                hx, hy = tx - (ax + bx) / 2, ty - (ay + by) / 2
                self.assertGreater(dx * hx + dy * hy, 0)
                self.assertAlmostEqual(dx * hy, dy * hx, delta=0.5)
        self.assertGreater(ends[0], ends[1])  # The side-camera transform mirrors x.

    def test_seated_posters_show_the_movement_with_an_arrow(self):
        for slug, cue in {
            "seated-leg-lifts": "Extend one leg",
            "seated-spinal-twists": "Twist to your left",
        }.items():
            with self.subTest(slug=slug):
                svg = ElementTree.parse(HERE / slug / f"{slug}.svg")
                poster = svg.find("./{*}g[@class='poster']")
                self.assertIn(cue, {element.text for element in poster.findall(".//{*}text")})
                self.assertIsNotNone(poster.find(".//{*}g[@class='movement-arrow']"))

    def test_preview_links_all_three_formats_for_every_card(self):
        parser = MediaLinks()
        parser.feed((HERE / "preview.html").read_text(encoding="utf-8"))
        expected = {
            card["media"][kind]
            for card in self.cards.values()
            for kind in ("gif", "poster", "svg")
        }
        self.assertCountEqual(parser.links, expected)
        for link in expected:
            with self.subTest(link=link):
                self.assertTrue((HERE / link).is_file())

    def test_preview_shows_each_cards_subcategory(self):
        preview = (HERE / "preview.html").read_text(encoding="utf-8")
        for card in self.cards.values():
            with self.subTest(card=card["id"]):
                self.assertIn(f'<p class="category">{card["subCategory"]}</p><h2>{card["title"]}</h2>', preview)


if __name__ == "__main__":
    unittest.main()
