# Mobility card previews

Open [preview.html](preview.html) to review the demos alongside their instructions.
Each exercise directory has an animated SVG, a GIF, and a static PNG for reduced motion.
The short loops show the movement sequence; the instructions in
`cards.json` are the source of truth for holds, repetitions, and progressions.

- `cards.json`: card copy, setup-based subcategory, media paths, and typical activity time, including both sides where applicable.
- `poses.py`: editable key poses; the first and last pose match so the loop resets cleanly.
- `build.py`: generates the media and local preview with Pillow and resvg-py.

Run `python media/mobility/build.py` from the workspace root with those two Python
packages installed. This is a standalone media preview, not the app's card player.

Shoulder rolls uses its original hand-authored SVG. To refresh its GIF and poster,
run `python media/mobility/shoulder-rolls/export.py`.
