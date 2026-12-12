import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).parent
SVG = "{http://www.w3.org/2000/svg}"
CARDS = {
    "strength-sit-to-stand": ("35 seconds", "stable chair", "slowly"),
    "strength-wall-pushup": ("30 seconds", "shoulder height", "body straight"),
}


class BodyweightCardsTest(unittest.TestCase):
    def test_preview_has_the_two_rep_based_cards(self):
        preview = ROOT / "preview.html"
        self.assertTrue(preview.is_file(), "Missing bodyweight preview")
        page = ET.parse(preview)
        cards = page.findall(".//article")
        self.assertEqual([card.get("id") for card in cards], list(CARDS))
        self.assertIn("Move gently. Stop if it hurts.", " ".join(page.getroot().itertext()))
        for card in cards:
            with self.subTest(card=card.get("id")):
                slug = card.get("id")
                estimate, *cues = CARDS[slug]
                self.assertIn(estimate, " ".join(card.itertext()))
                instructions = " ".join(card.find("ol").itertext())
                for cue in [*cues, "5 times"]:
                    self.assertIn(cue, instructions)
                self.assertIsNone(card.find(".//button"))
                demo = card.find("img")
                self.assertEqual(demo.get("src"), slug + ".svg")
                self.assertEqual(demo.get("alt"), "")

    def test_demos_have_local_loops_and_a_reduced_motion_starting_pose(self):
        for slug in CARDS:
            with self.subTest(card=slug):
                asset = ROOT / f"{slug}.svg"
                self.assertTrue(asset.is_file(), f"Missing {slug} demo")
                svg = ET.parse(asset).getroot()
                self.assertEqual(svg.tag, SVG + "svg")
                self.assertIsNotNone(svg.find(SVG + "title"))
                self.assertIsNotNone(svg.find(SVG + "desc"))
                style = svg.findtext(SVG + "style")
                self.assertIn("prefers-reduced-motion: reduce", style)
                self.assertRegex(style, r"\.motion\s*\{\s*display:\s*none")
                self.assertRegex(style, r"\.poster\s*\{\s*display:\s*inline")
                motion = svg.find(f"{SVG}g[@class='motion']")
                poster = svg.find(f"{SVG}g[@class='poster']")
                self.assertEqual(poster.get("display"), "none")
                ids = {node.get("id") for node in svg.iter() if node.get("id")}
                for node in svg.iter():
                    for attr, value in node.attrib.items():
                        if attr.split("}")[-1] == "href":
                            self.assertTrue(value.startswith("#") and value[1:] in ids, value)
                poses = {}
                for path in motion:
                    animation = path.find(SVG + "animate")
                    if animation is None:
                        continue
                    self.assertEqual(animation.get("repeatCount"), "indefinite")
                    values = animation.get("values").split(";")
                    self.assertEqual(values[0], path.get("d"))
                    self.assertEqual(values[0], values[-1])
                    self.assertGreater(len(set(values)), 1)
                    times = list(map(float, animation.get("keyTimes").split(";")))
                    self.assertEqual(len(values), len(times))
                    self.assertEqual((times[0], times[-1]), (0, 1))
                    self.assertTrue(all(a < b for a, b in zip(times, times[1:])))
                    # SMIL can only interpolate compatible path commands.
                    commands = [re.findall(r"[A-Za-z]", value) for value in values]
                    self.assertTrue(all(command == commands[0] for command in commands))
                    poses[path.get("data-part")] = path.get("d")
                self.assertTrue(poses)
                self.assertEqual(poses, {path.get("data-part"): path.get("d") for path in poster})
                self.assertFalse(list(poster.iter(SVG + "animate")))


if __name__ == "__main__":
    unittest.main()
