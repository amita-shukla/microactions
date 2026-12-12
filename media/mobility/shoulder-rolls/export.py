"""Export the pilot from its SVG. Requires Pillow and resvg-py."""

from bisect import bisect_right
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image
from resvg_py import svg_to_bytes

SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)
FOLDER = Path(__file__).resolve().parent
FRAME_MS = 50
LOOP_MS = 6000


def sample(animation, phase):
    times = list(map(float, animation.attrib["keyTimes"].split(";")))
    values = animation.attrib["values"].split(";")
    index = bisect_right(times, phase) - 1
    if animation.get("calcMode") == "discrete" or index == len(times) - 1:
        return values[index]
    fraction = (phase - times[index]) / (times[index + 1] - times[index])
    start = map(float, values[index].split())
    end = map(float, values[index + 1].split())
    return " ".join(f"{a + (b - a) * fraction:.3f}" for a, b in zip(start, end))


def render(source, phase=None):
    root = ET.fromstring(source)
    for parent in root.iter():
        if phase is None and parent.get("class") == "poster":
            parent.attrib.pop("display", None)
        if phase is None and parent.get("class") == "motion":
            parent.set("display", "none")
        for node in list(parent):
            if node.tag in (f"{{{SVG}}}animate", f"{{{SVG}}}animateTransform"):
                if phase is not None:
                    value = sample(node, phase)
                    if node.tag.endswith("animateTransform"):
                        value = f"{node.attrib['type']}({value})"
                    parent.set(node.attrib["attributeName"], value)
                parent.remove(node)
    png = svg_to_bytes(svg_string=ET.tostring(root, encoding="unicode"))
    return Image.open(BytesIO(bytes(png))).convert("RGBA")


def main():
    source = (FOLDER / "shoulder-rolls.svg").read_text(encoding="utf-8")
    render(source).save(FOLDER / "shoulder-rolls-poster.png")
    frames = []
    for time in range(0, LOOP_MS, FRAME_MS):
        frame = render(source, time / LOOP_MS)
        background = Image.new("RGBA", frame.size, "white")
        frames.append(Image.alpha_composite(background, frame).convert("RGB"))
    palette = frames[0].quantize(colors=256)
    frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    frames[0].save(
        FOLDER / "shoulder-rolls.gif",
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_MS,
        loop=0,
    )


if __name__ == "__main__":
    main()
