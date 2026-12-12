import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).parent
SVG = "{http://www.w3.org/2000/svg}"


class EyeCardsTest(unittest.TestCase):
    def test_preview_has_both_cards_with_local_demos_and_complete_cues(self):
        page = ET.parse(ROOT / "preview.html")
        cards = page.findall(".//article")
        self.assertEqual([card.get("id") for card in cards], ["eye-distance", "eye-blink"])

        for card, cue in zip(cards, ("20 seconds", "5 times")):
            with self.subTest(card=card.get("id")):
                self.assertIn(cue, " ".join(card.find("ol").itertext()))
                demo = card.find("img")
                self.assertEqual(demo.get("src"), card.get("id") + ".svg")
                self.assertEqual(demo.get("alt"), "")
                svg = ET.parse(ROOT / demo.get("src")).getroot()
                self.assertEqual(svg.tag, SVG + "svg")
                self.assertIsNotNone(svg.find(SVG + "title"))
                self.assertIn("prefers-reduced-motion: no-preference", svg.findtext(SVG + "style"))
                self.assertFalse(any("href" in key for node in svg.iter() for key in node.attrib))

    def test_eye_cards_use_mobility_theme(self):
        page = ET.parse(ROOT / "preview.html")
        style = page.findtext("./head/style")
        self.assertIn(".category { color: #92312e", style)
        self.assertIn("button { background: #92312e", style)
        for name in ("eye-distance.svg", "eye-blink.svg"):
            with self.subTest(demo=name):
                svg = ET.parse(ROOT / name).getroot()
                background = svg.find(SVG + "rect")
                self.assertEqual(background.get("fill"), "#ffffff")
                fills = {node.get("fill") for node in svg.iter()}
                self.assertTrue({"#ad3d39", "#efb9a2", "#171719"} <= fills)

    def test_only_distance_has_a_timer_and_it_does_not_autostart(self):
        page = ET.parse(ROOT / "preview.html")
        button = page.find(".//article[@id='eye-distance']/button")
        self.assertIn("Start", button.text)
        self.assertEqual(button.get("data-seconds"), "20")
        self.assertIsNone(page.find(".//article[@id='eye-blink']/button"))


if __name__ == "__main__":
    unittest.main()
