"""Build editable SVG loops, GIF previews, and reduced-motion PNG posters.

Run with Python 3 and Pillow/resvg-py installed. Edit cards.json for copy and
poses.py for movement. Generated images are demonstrations, not timers.
"""

import json
from bisect import bisect_right
from html import escape
from io import BytesIO
from math import hypot
from pathlib import Path

from PIL import Image, ImageChops, ImageSequence
from resvg_py import svg_to_bytes

from poses import DEMOS

HERE = Path(__file__).resolve().parent
SIZE = (480, 340)
LOOP_MS = 6400
FRAME_MS = 80
SKIN, SHADE = "#efb9a2", "#e5aa92"
RED, LIGHT_RED, DARK_RED = "#ad3d39", "#bb4741", "#92312e"
BLACK, FAR_BLACK = "#171719", "#383639"
PROFILE_VIEWS = ("side", "towel", "neck-profile", "chair-side", "desk-side", "twist-side")
STYLE = """
@media (prefers-reduced-motion: reduce) {
    .motion { display: none; }
    .poster { display: inline; }
}
"""


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def scale(point, ratio):
    return point[0] * ratio, point[1] * ratio


def lerp(a, b, ratio):
    # Linear interpolation: 0 returns a, 1 returns b, and 0.5 is halfway.
    return add(a, scale(sub(b, a), ratio))


def norm(point):
    # Normalize a direction without dividing by zero when two points coincide.
    return scale(point, 1 / max(0.01, hypot(*point)))


def perp(point):
    return -point[1], point[0]


def xy(point):
    return f"{point[0]:.2f} {point[1]:.2f}"


def fmt_path(data):
    return f'<path fill="{data[0]}" d="{data[1]}"/>'


def ellipse(center, rx, ry):
    x, y = center
    return (f"M{x-rx:.2f} {y:.2f} "
            f"a{rx:.2f} {ry:.2f} 0 1 0 {2*rx:.2f} 0 "
            f"a{rx:.2f} {ry:.2f} 0 1 0 {-2*rx:.2f} 0Z")


def segment(a, b, r1, r2):
    """A tapered limb segment with rounded ends and a fixed SVG path shape."""
    # Step sideways from the joint-to-joint line to find both edges of the limb.
    # The Q commands curve around the ends so overlapping segments join smoothly.
    direction = norm(sub(b, a))
    across = perp(direction)
    a1, a2 = add(a, scale(across, r1)), add(a, scale(across, -r1))
    b1, b2 = add(b, scale(across, r2)), add(b, scale(across, -r2))
    a_tip, b_tip = add(a, scale(direction, -r1 * 1.65)), add(b, scale(direction, r2 * 1.65))
    return f"M{xy(a1)} L{xy(b1)} Q{xy(b_tip)} {xy(b2)} L{xy(a2)} Q{xy(a_tip)} {xy(a1)}Z"


def draw_arm(limb, near):
    shoulder, elbow, hand = limb
    skin = SKIN if near else SHADE
    # The sleeve ends partway down the upper arm and follows the shoulder.
    sleeve = lerp(shoulder, elbow, 0.43)
    return [
        (skin, segment(shoulder, elbow, 8.3, 7)),
        (skin, segment(elbow, hand, 7, 4.7)),
        (skin, ellipse(hand, 5.3, 5.9)),
        (LIGHT_RED if near else DARK_RED, segment(shoulder, sleeve, 10.1, 8.4)),
    ]


def draw_leg(limb, near, facing):
    hip, knee, ankle = limb
    shorts = lerp(hip, knee, 0.53)
    foot_direction = (-1 if facing == "towel" else 1) if facing in PROFILE_VIEWS else 0
    # Prone leg segments point behind the avatar, not toward the head.
    if facing == "side" and hip[0] > ankle[0]:
        foot_direction = -1
    toe = add(ankle, (foot_direction * 13, 3))
    skin = SKIN if near else SHADE
    return [
        (skin, segment(hip, knee, 12, 8.2)),
        (skin, segment(knee, ankle, 8.2, 5.6)),
        (BLACK if near else FAR_BLACK, segment(hip, shorts, 13.2, 11)),
        (DARK_RED if near else "#803431", segment(ankle, toe, 5.8, 5.4)),
    ]


def draw_shirt(pose, facing):
    # Build a local coordinate system along and across the torso, so the shirt
    # follows the body as it tilts rather than staying upright on the canvas.
    shoulder = lerp(*pose.shoulders, 0.5)
    hip = lerp(*pose.hips, 0.5)
    along = norm(sub(hip, shoulder))
    across = perp(along)
    side = facing in PROFILE_VIEWS
    if side:
        start = [add(shoulder, scale(across, w)) for w in (-17, 17)]
        end = [add(hip, scale(across, w)) for w in (-14, 14)]
        waist = [add(pose.middle, scale(across, w)) for w in (-13, 13)]
    else:
        start = list(pose.shoulders)
        end = list(pose.hips)
        waist = [add(pose.middle, (w, 0)) for w in (-25, 25)]
    start = [add(p, scale(along, -7)) for p in start]
    end = [add(p, scale(along, -2)) for p in end]
    # A Q control point pulls the curve toward itself. Choose one that makes
    # the curve pass through the desired waist point at t=0.5.
    controls = [sub(scale(w, 2), lerp(a, b, 0.5)) for a, b, w in zip(start, end, waist)]
    cap = add(shoulder, scale(along, -13))
    return (RED, f"M{xy(start[0])} Q{xy(cap)} {xy(start[1])} "
                 f"Q{xy(controls[1])} {xy(end[1])} "
                 f"Q{xy(add(hip, scale(along, 7)))} {xy(end[0])} "
                 f"Q{xy(controls[0])} {xy(start[0])}Z")


def draw_head(facing):
    # Draw around the local origin; placement and rotation happen separately.
    if facing in ("back", "wall"):
        return [
            (SHADE, ellipse((0, 9), 14, 17)),
            (BLACK, "M-15 10C-19-4-14-19 0-19S19-4 15 10L10 15H-10Z"),
        ]
    if facing in ("front", "floor-front", "neck-front"):
        return [
            (SKIN, ellipse((0, 3), 15, 19)),
            (BLACK, "M-15 4C-20-10-12-19 0-19C13-19 20-10 15 4L11-4Q3 0-5-7Q-8 0-15 4Z"),
        ]
    return [
        (SKIN, "M-16-3C-15-16-1-20 10-13Q15-9 15-2L21 5Q22 8 15 8Q15 19 5 20C-6 21-16 10-16-3Z"),
        (BLACK, "M-13 9C-24 0-20-16-8-19C-2-24 13-21 16-14Q19-5 10-6L2-11Q-2-2-8-1L-10 9Z"),
    ]


def movement_arrow(path, tip):
    return (f'<g class="movement-arrow" fill="none" stroke="#526d6a" stroke-width="3.5" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/><path d="{tip}"/></g>')


def curved_arrow(start, control, end):
    # A quadratic curve arrives at its endpoint along the control-to-end vector.
    direction = norm(sub(end, control))
    base = sub(end, scale(direction, 12))
    wing = scale(perp(direction), 6)
    return movement_arrow(f"M{xy(start)} Q{xy(control)} {xy(end)}",
                          f"M{xy(add(base, wing))} L{xy(end)} L{xy(sub(base, wing))}")


def wrist_art(poses, timing=""):
    # Local origin is the joint. The hand rotates as a rigid outline while
    # the short, cropped forearm stays still in both views.
    panels = (
        ("side_angle", "wrist-profile", "translate(203 96)",
         "M-3-9 Q20-15 46-9 Q66-6 101-6 Q113-5 112 2 Q112 8 103 8 "
         "L57 9 Q45 10 34 17 Q27 21 24 16 Q21 12 30 9 Q10 13-3 10Z",
         "M72 1L105 2 M30 9Q38 6 46 4",
         "M111-40Q141 0 111 40", "M111-29V-40L122-37 M111 29V40L122 37"),
        ("top_angle", "wrist-overhead", "translate(240 251) rotate(-90) scale(.67)",
         "M-3-11 Q16-14 30-22 L65-24 L78-25 Q86-25 86-20 Q87-16 80-14 L70-12 "
         "L93-13 Q102-14 103-8 Q103-2 96-1 L76 0 "
         "L104 0 Q112 0 112 6 Q112 12 104 12 L76 12 "
         "L96 13 Q104 13 103 19 Q102 24 96 24 L64 24 Q50 23 43 27 "
         "L30 37 Q23 42 17 36 Q13 31 21 24 L26 18 Q12 14-3 11Z",
         "M72-22L80-23 M89-10L97-10 M98 3H106 M89 17L97 17 M23 29L27 25 "
         "M63-12H73 M64 0H76 M65 12H76",
         "M96-54Q89-74 70-83 M96 60Q89 78 70 87",
         "M79-71L70-83L84-85 M79 75L70 87L84 89"),
    )
    views = []
    outline = 'stroke="#855856" stroke-width="2.3" stroke-linejoin="round"'
    for angle, view, transform, silhouette, details, arrow, tip in panels:
        degrees = [f"{getattr(pose, angle):.2f}" for pose in poses]
        animation = (f'<animateTransform attributeName="transform" type="rotate" {timing} '
                     f'values="{";".join(degrees)}"/>' if timing else "")
        views.append(
            f'<g data-view="{view}" transform="{transform}">'
            f'<path fill="{SKIN}" d="M-50-14Q-23-14 0-9V10Q-23 14-50 14Z"/>'
            f'<path d="M-50-14Q-23-14 0-9 M-50 14Q-23 14 0 10" fill="none" {outline}/>'
            f'<g transform="rotate({degrees[0]})">{animation}'
            f'<path d="{silhouette}" fill="{SKIN}" {outline}/>'
            f'<path d="{details}" fill="none" stroke="#855856" stroke-width="1.5" '
            f'stroke-linecap="round"/></g>{movement_arrow(arrow, tip)}</g>')
    return "".join(views)


def twist_head(pose):
    """Project the head from near-front through profile to facing away."""
    x, y = pose.head
    front = max(0, -pose.face_offset)
    away = max(0, pose.face_offset)
    nose = x + 17 - 13 * front - 10 * away
    # The nose joins the edge of the head only in profile. The second eye
    # appears when turning toward the camera, and both disappear turning away.
    return [
        (SKIN, ellipse((x, y + 3), 15, 17)),
        (SKIN, f"M{xy((nose - 5, y - 2))} Q{xy((nose + 7 * (1 - front - away), y + 6))} "
               f"{xy((nose - 4, y + 7))}Z"),
        (BLACK, f"M{xy((x - 15, y + 7 + 4 * away))} "
                f"C{xy((x - 20, y - 10))} {xy((x - 13, y - 19))} {xy((x, y - 19))} "
                f"S{xy((x + 19, y - 11))} {xy((x + 15, y + 2 + 11 * away))} "
                f"Q{xy((x + 3, y - 3 + 16 * away))} {xy((x - 2 - 7 * front, y - 8 + 14 * away))} "
                f"Q{xy((x - 8, y + 1 + 8 * away))} {xy((x - 15, y + 7 + 4 * away))}Z"),
        ("#5c3a34", ellipse((x + 11 - 6 * front, y + 1), 1.3 * (1 - away), 1.3 * (1 - away))),
        ("#5c3a34", ellipse((x - 4, y + 1), 1.3 * front, 1.3 * front)),
    ]


def body(pose, facing):
    """Return the paths behind the head, then the near arm painted over it."""
    # SVG paints later paths on top. The far arm goes behind the shirt in
    # side views, but in front in the cross-body view so it can cover the chest.
    # The near arm follows the head so an overhead reach stays visible in profile.
    paths = draw_leg(pose.legs[0], False, facing) + draw_leg(pose.legs[1], True, facing)
    if facing in PROFILE_VIEWS and facing != "twist-side":
        paths += draw_arm(pose.arms[0], False)
    paths += [draw_shirt(pose, facing)]
    neck_end = lerp(*pose.shoulders, 0.5)
    paths += [(SHADE, segment(lerp(pose.head, neck_end, 0.30), neck_end, 7, 7))]
    if facing not in PROFILE_VIEWS or facing == "twist-side":
        paths += draw_arm(pose.arms[0], False)
    near_arm = draw_arm(pose.arms[1], True)
    if facing == "twist-side":
        return paths + near_arm + twist_head(pose), []
    return paths, near_arm


def marks(facing, label):
    if facing == "back" and label.startswith("Draw"):
        # Back view: arrows clarify the small inward movement.
        return ('<path d="M216 159h14m-5-5 5 5-5 5m39-5h-14m5-5-5 5 5 5" '
                'fill="none" stroke="#fff4ef" stroke-width="2.5" '
                'stroke-linecap="round" stroke-linejoin="round"/>')
    if facing == "floor-front" and label.startswith("Roll"):
        arrow = "M222 205h-23m6-5-6 5 6 5" if label == "Roll to one side" else "M258 205h23m-6-5 6 5-6 5"
        return (f'<path d="{arrow}" fill="none" stroke="#777078" stroke-width="2.5" '
                'stroke-linecap="round" stroke-linejoin="round"/>')
    if facing == "desk-side" and label.startswith("Extend"):
        return movement_arrow("M284 255Q310 251 329 232", "M317 235L329 232L326 244")
    if facing == "twist-side" and label.startswith("Twist"):
        near, far = (235, 122), (290, 122)
        start, end = (near, far) if label.endswith("left") else (far, near)
        return curved_arrow(start, (262, 94), end)
    return ""


def scene(facing):
    background = '<rect width="480" height="340" rx="26" fill="#ffffff"/>'
    parts = []
    if facing == "floor-front":
        parts += ['<rect x="139" y="82" width="202" height="193" rx="35" '
                  'fill="#f4f2f1" stroke="#ebe7e5"/>'
                  '<rect x="211" y="94" width="58" height="37" rx="12" fill="#e9e3df"/>']
    if facing == "wall":
        parts += ['<rect x="137" y="40" width="206" height="235" rx="14" '
                  'fill="#f7f5f4" stroke="#efebea"/>']
    if facing == "wrist":
        for y, height, label in ((20, 126, "Side view · up and down"), (152, 136, "Top view · side to side")):
            parts += [f'<rect x="104" y="{y}" width="272" height="{height}" rx="17" fill="#f7f5f4"/>'
                      f'<text x="240" y="{y + 22}" text-anchor="middle" font-family="sans-serif" '
                      f'font-size="15" font-weight="600" fill="#60585b">{label}</text>']
        parts += ['<path d="M240 179V252" stroke="#afa5a3" stroke-width="1.5" stroke-dasharray="3 4"/>']
    if not facing.startswith("neck-") and facing != "wrist":
        parts += ['<path d="M76 271H404" fill="none" stroke="#ecebed" stroke-width="2"/>']
    if facing == "towel":
        parts += ['<rect x="313" y="257" width="55" height="12" rx="4" fill="#d6ceca"/>']
    if facing in ("chair-side", "desk-side", "twist-side"):
        parts += ['<path d="M181 137v66h61m-54 0v65m47-65v65" fill="none" '
                  'stroke="#aaa0a0" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
                  '<rect x="172" y="127" width="18" height="56" rx="7" fill="#c8bfbc"/>'
                  '<rect x="179" y="197" width="70" height="12" rx="5" fill="#c8bfbc"/>']
    if facing == "desk-side":
        parts += ['<path d="M366 161v108m-15 0h30" fill="none" stroke="#aaa0a0" '
                  'stroke-width="6" stroke-linecap="round"/>'
                  '<rect x="279" y="155" width="103" height="9" rx="4" fill="#c8bfbc"/>'
                  '<path d="M282 151h44l12-38" fill="none" stroke="#aaa0a0" stroke-width="5" '
                  'stroke-linecap="round" stroke-linejoin="round"/>']
    props = "".join(parts)
    if facing in ("desk-side", "twist-side"):
        props = frame_avatar(props, facing)
    return background + props


def caption(label):
    return ('<text x="240" y="307" text-anchor="middle" font-family="sans-serif" '
            f'font-size="17" font-weight="600" fill="#29282b">{escape(label)}</text>')


def head_transform(pose):
    return f"translate({xy(pose.head)}) rotate({pose.angle:.2f})"


def face(offset, animation=""):
    return (f'<g transform="translate({offset:.2f} 0)">{animation}'
            '<path d="M-5 2h.1M5 2h.1M0 5l1 3h-1M-2 12h4" fill="none" '
            'stroke="#5c3a34" stroke-width="1.5" stroke-linecap="round"/></g>')


def frame_avatar(avatar, facing):
    if facing.startswith("neck-"):
        # Crop to the upper body so small head movements stay visible at card size.
        return ('<svg y="12" width="480" height="250" viewBox="120 65 240 125" overflow="hidden">'
                f'{avatar}</svg>')
    if facing == "twist-side":
        # Mirror the side camera so the exerciser's left is nearest the viewer.
        return f'<g transform="translate(516 -40.65) scale(-1.15 1.15)">{avatar}</g>'
    if facing == "desk-side":
        # Scale the avatar, furniture, and arrows around the floor centre.
        return f'<g transform="translate(-36 -40.65) scale(1.15)">{avatar}</g>'
    return avatar


def head_art(facing, offset, animation=""):
    head = "".join(map(fmt_path, draw_head(facing)))
    if facing == "neck-front":
        head += face(offset, animation)
    return head


def static_body(pose, facing, label):
    if facing == "wrist":
        paths = wrist_art([pose])
    else:
        behind_head, near_arm = body(pose, facing)
        paths = "".join(map(fmt_path, behind_head))
        if facing != "twist-side":
            paths += f'<g transform="{head_transform(pose)}">{head_art(facing, pose.face_offset)}</g>'
        paths += "".join(map(fmt_path, near_arm))
    return f"{frame_avatar(paths, facing)}{framed_marks(facing, label)}{caption(label)}"


def framed_marks(facing, label):
    cues = marks(facing, label)
    if cues and facing in ("desk-side", "twist-side"):
        return frame_avatar(cues, facing)
    return cues


def interpolate(a, b, t):
    # Walk the Pose and its nested tuples until we reach numbers: coordinates
    # and angles can all be blended with the same formula.
    if isinstance(a, (int, float)):
        return a + (b - a) * t
    if isinstance(a, tuple):
        return tuple(interpolate(x, y, t) for x, y in zip(a, b))
    return type(a)(**{key: interpolate(value, getattr(b, key), t)
                      for key, value in vars(a).items()})


def phase_at(keyframes, phase):
    # Find the most recent keyframe. The pose blends toward the next one,
    # but the caption stays put until that next keyframe starts.
    idx = bisect_right([t for t, _, _ in keyframes], phase) - 1
    t, pose, label = keyframes[idx]
    if idx == len(keyframes) - 1:
        return pose, label
    next_t, next_pose, _ = keyframes[idx + 1]
    weight = (phase - t) / (next_t - t)
    return interpolate(pose, next_pose, weight), label


def poster_frame(card, keyframes):
    phase = card.get("posterPhase", 0)
    assert 0 <= phase <= 1
    return phase_at(keyframes, phase) if phase else keyframes[0][1:]


def document(title, description, contents):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="340" '
            f'viewBox="0 0 480 340" role="img" aria-labelledby="title description">\n'
            f'<title id="title">{escape(title)}</title>\n'
            f'<desc id="description">{escape(description)}</desc>\n{contents}\n</svg>\n')


def animated_head(poses, facing, timing):
    offsets = ";".join(f"{pose.face_offset:.2f} 0" for pose in poses)
    head = head_art(facing, poses[0].face_offset,
                    f'<animateTransform attributeName="transform" type="translate" {timing} values="{offsets}"/>')
    positions = ";".join(xy(pose.head) for pose in poses)
    rotations = ";".join(f"{pose.angle:.2f}" for pose in poses)
    # Nest rotation inside translation so the head rotates about its own origin.
    return (f'<g transform="translate({xy(poses[0].head)})">'
            f'<animateTransform attributeName="transform" type="translate" {timing} values="{positions}"/>'
            f'<g transform="rotate({poses[0].angle})">'
            f'<animateTransform attributeName="transform" type="rotate" {timing} values="{rotations}"/>'
            f'{head}</g></g>')


def animated_paths(layers, timing):
    # Group the same shape across all poses (e.g. the near sleeve). The browser
    # animates its `d` coordinates, so path order and commands must stay consistent.
    groups = []
    for shapes in zip(*layers):
        first_color, start = shapes[0]
        all_paths = ";".join(path for _, path in shapes)
        groups.append(f'<path fill="{first_color}" d="{start}">'
                      f'<animate attributeName="d" {timing} values="{all_paths}"/></path>')
    return groups


def motion_svg(card, facing, keyframes):
    times = ";".join(f"{time:g}" for time, _, _ in keyframes)
    timing = f'dur="{LOOP_MS}ms" repeatCount="indefinite" keyTimes="{times}"'
    poses = [pose for _, pose, _ in keyframes]
    groups = []
    if facing == "wrist":
        groups.append(wrist_art(poses, timing))
    else:
        behind_head, near_arm = zip(*(body(pose, facing) for pose in poses))
        groups += animated_paths(behind_head, timing)
        if facing != "twist-side":
            groups.append(animated_head(poses, facing, timing))
        groups += animated_paths(near_arm, timing)
    groups = [frame_avatar("\n".join(groups), facing)]
    # Discrete opacity switches captions and cue arrows without fading them.
    for label in dict.fromkeys(label for _, _, label in keyframes):
        values = ["1" if current == label else "0" for _, _, current in keyframes]
        groups.append(f'<g opacity="{values[0]}"><animate attributeName="opacity" {timing} '
                      f'calcMode="discrete" values="{";".join(values)}"/>'
                      f'{caption(label)}{framed_marks(facing, label)}</g>')
    poster_pose, poster_label = poster_frame(card, keyframes)
    poster = static_body(poster_pose, facing, poster_label)
    return document(card["title"], " ".join(card["instructions"]),
                    f"<style>{STYLE}</style>{scene(facing)}\n"
                    f'<g class="motion">\n' + "\n".join(groups) + "\n</g>\n"
                    f'<g class="poster" display="none">{poster}</g>')


def render(card, facing, pose, label):
    # The PNG renderer gets a complete still pose, not SVG animation commands.
    # GIFs sample those poses in Python; the SVG uses browser animation instead.
    contents = scene(facing) + static_body(pose, facing, label)
    svg = document(card["title"], "", contents)
    return Image.open(BytesIO(bytes(svg_to_bytes(svg_string=svg)))).convert("RGBA")


def build(card, target):
    facing, keyframes = DEMOS[card["id"]]
    assert keyframes[0][0] == 0 and keyframes[-1][0] == 1
    assert keyframes[0][1] == keyframes[-1][1]
    assert all(a[0] < b[0] for a, b in zip(keyframes, keyframes[1:]))
    # Estimates describe a typical session, not the length of the demo loop.
    # For exact hold/repetition counts, the estimate must cover every hold.
    estimate = card["estimatedSeconds"]
    assert 0 < estimate <= 300
    if "holdSeconds" in card:
        hold_budget = card["holdSeconds"] * card["repetitions"] * card.get("holdsPerRepetition", 1)
        assert 0 < hold_budget <= estimate

    media = card["media"]
    assert (media["width"], media["height"]) == SIZE
    svg, poster_path, gif_path = (target / media[kind] for kind in ("svg", "poster", "gif"))
    for path in (svg, poster_path, gif_path):
        path.parent.mkdir(parents=True, exist_ok=True)
    svg.write_text(motion_svg(card, facing, keyframes), encoding="utf-8")
    poster, label = poster_frame(card, keyframes)
    render(card, facing, poster, label).save(poster_path)

    frames = []
    matte = Image.new("RGBA", SIZE, "white")
    for time in range(0, LOOP_MS, FRAME_MS):
        # Include the neutral pose at the final raster frame, matching the SVG seam.
        phase = time / (LOOP_MS - FRAME_MS)
        pose, label = phase_at(keyframes, phase)
        frames.append(Image.alpha_composite(matte, render(card, facing, pose, label)).convert("RGB"))
    assert any(ImageChops.difference(frames[0], frame).getbbox() for frame in frames[1:-1])
    # Reuse one GIF palette so stationary colors don't flicker between frames.
    palette = frames[0].quantize(colors=256)
    frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    frames[0].save(gif_path, save_all=True, append_images=frames[1:],
                   duration=FRAME_MS, loop=0)
    with Image.open(gif_path) as gif:
        assert gif.is_animated and gif.info["loop"] == 0 and gif.size == SIZE
        assert sum(frame.info["duration"] for frame in ImageSequence.Iterator(gif)) == LOOP_MS
    print(f"{card['id']}: SVG, {LOOP_MS / 1000:g}s GIF and static PNG", flush=True)


def gallery(cards):
    # The local preview switches to the PNG when the browser requests reduced motion.
    entries = []
    for card in cards:
        media = card["media"]
        items = "".join(f"<li>{escape(text)}</li>" for text in card["instructions"])
        notes = "".join(f"<p>{escape(card[key])}</p>" for key in ("repetitionCue", "optionalCue")
                        if key in card)
        if "progression" in card:
            notes += f"<details><summary>Progression</summary><p>{escape(card['progression'])}</p></details>"
        dosage = ""
        if "holdSeconds" in card:
            dosage = f'<p>{card["holdSeconds"]} sec holds · {card["repetitions"]} repetitions</p>'
        entries.append(
            f'<article><p class="category">{escape(card["subCategory"])}</p>'
            f'<h2>{escape(card["title"])}</h2>{dosage}'
            f'<picture><source media="(prefers-reduced-motion: reduce)" srcset="{escape(media["poster"])}">'
            f'<img src="{escape(media["gif"])}" width="{media["width"]}" height="{media["height"]}" '
            f'loading="lazy" alt=""></picture>'
            f'<ol>{items}</ol>{notes}'
            f'<a href="{escape(media["svg"])}">Editable SVG</a></article>')
    return """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Micro Actions · Mobility cards</title>
<style>
body { margin: 0; background: #f7f5f4; color: #29282b; font: 16px/1.5 system-ui, sans-serif; }
main { max-width: 1060px; margin: auto; padding: 20px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 16px; }
article { background: white; border: 1px solid #e6e2e1; border-radius: 22px; padding: 18px; }
.category { color: #92312e; font-weight: 600; }
article h2 { margin: 0; line-height: 1.2; }
article img { width: 100%; height: auto; display: block; }
article ol { padding-left: 1.3em; }
article li + li { margin-top: .5em; }
article a { color: #92312e; display: inline-block; margin-top: 12px; }
</style>
<main><h1>Mobility card previews</h1>
<p>Each animation is a short demo, not a timer. Follow the hold times in the instructions.
Move gently and stop if it hurts.</p>
<div class="grid">
""" + "\n".join(entries) + "\n</div></main></html>\n"


def main():
    cards = json.loads((HERE / "cards.json").read_text(encoding="utf-8"))
    ids = {card["id"] for card in cards}
    generated = [card for card in cards if not card.get("prebuiltMedia")]
    assert len(ids) == len(cards) and {card["id"] for card in generated} == DEMOS.keys()
    for card in cards:
        if card.get("prebuiltMedia"):
            for kind in ("svg", "gif", "poster"):
                asset = HERE / card["media"][kind]
                if not asset.is_file():
                    raise FileNotFoundError(asset)
    for card in generated:
        build(card, HERE)
    (HERE / "preview.html").write_text(gallery(cards), encoding="utf-8")


if __name__ == "__main__":
    main()
