# Micro Actions card catalogs

Edit the `cards.json` in [Mobility](mobility/cards.json), [Bodyweight](bodyweight/cards.json),
[Eyes](eyes/cards.json), or [Hydration](hydration/cards.json). Each file is an array of
cards with stable IDs, instructions, category keys, and media paths relative to that
category folder. `media.width` and `media.height` are the preview dimensions.
`estimatedSeconds` is the typical activity time where known; a card's
`timer.seconds`, if present, is its actual countdown.

Mobility uses `category: "mobility"` and a `subCategory` of `Floor mobility`,
`Seated mobility`, or `Standing mobility`. The subcategory is the setup shown or
recommended in the demo; an exercise may also work in another position.

From the workspace root:

- `python3 media/build_previews.py` refreshes the Bodyweight, Eyes, and Hydration
  preview card markup. Add `--check` to detect stale markup without writing.
- `python3 media/mobility/build.py` refreshes the Mobility preview and generated
  media. See the [mobility README](mobility/README.md) for renderer dependencies.

All previews can be opened directly from disk. Edit card content in the JSON,
not the generated HTML.
