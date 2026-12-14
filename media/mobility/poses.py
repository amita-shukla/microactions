"""Editable key poses in a 480 × 340 view box. Far limbs are listed first."""

from dataclasses import dataclass, replace
from typing import Tuple

# These are SVG (x, y) coordinates: x increases to the right, y increases down.
# A lower y lifts a joint. When there are two limbs, the far one comes first.
Point = Tuple[float, float]
# Three joints: shoulder → elbow → hand, or hip → knee → ankle.
Limb = Tuple[Point, Point, Point]


@dataclass(frozen=True)
class Pose:
    shoulders: Tuple[Point, Point]
    # Where the torso outline bends between the shoulders and hips.
    middle: Point
    hips: Tuple[Point, Point]
    head: Point
    # Head rotation in degrees, relative to the drawing for the selected view.
    angle: float
    arms: Tuple[Limb, Limb]
    legs: Tuple[Limb, Limb]
    # Horizontal offset of facial features for a turn, distinct from a tilt.
    face_offset: float = 0


@dataclass(frozen=True)
class WristPose:
    # Degrees around the wrist, independently for the two viewing angles.
    side_angle: float
    top_angle: float


def pose(shoulders, middle, hips, head, angle, elbows, hands, knees, feet):
    # Zip matches the joints from the same side, e.g. far shoulder to far elbow.
    return Pose(shoulders, middle, hips, head, angle,
                tuple(zip(shoulders, elbows, hands)), tuple(zip(hips, knees, feet)))


# Pose is frozen. These helpers return a new pose with only the named limbs
# changed, so several exercises can safely share a starting pose.
def legs(p, knees, feet):
    return replace(p, legs=tuple(zip(p.hips, knees, feet)))


def arms(p, elbows, hands):
    return replace(p, arms=tuple(zip(p.shoulders, elbows, hands)))


SUPINE = pose(((189, 226), (185, 241)), (226, 242), ((271, 234), (271, 249)),
              (153, 241), -90, ((218, 223), (215, 251)), ((245, 224), (248, 254)),
              ((303, 185), (311, 197)), ((351, 243), (363, 256)))

# Keep the torso still. Move the hands and knees together so the grip follows.
hug_one = arms(legs(SUPINE, ((276, 163), (311, 197)), ((325, 210), (363, 256))),
               ((219, 194), (215, 251)), ((274, 168), (248, 254)))
hug_two = arms(legs(SUPINE, ((276, 163), (288, 180)), ((326, 210), (335, 224))),
               ((219, 194), (226, 214)), ((274, 168), (286, 183)))
hug_close = arms(legs(SUPINE, ((251, 157), (262, 174)), ((309, 192), (321, 207))),
                 ((209, 195), (214, 209)), ((250, 161), (261, 178)))
hug_release = arms(legs(SUPINE, ((269, 166), (281, 181)), ((321, 207), (332, 222))),
                   ((215, 199), (223, 215)), ((267, 171), (279, 185)))

# The bent and straight poses share the same knees and hands. Changing only
# the lifted ankle straightens the lower leg without shifting the grip.
leg_far_bent = arms(legs(SUPINE, ((278, 156), (311, 197)), ((330, 204), (363, 256))),
                    ((220, 198), (227, 213)), ((271, 166), (275, 172)))
leg_far_long = legs(leg_far_bent, ((278, 156), (311, 197)), ((287, 85), (363, 256)))
leg_near_bent = arms(legs(SUPINE, ((303, 185), (270, 162)), ((351, 243), (325, 220))),
                     ((223, 197), (221, 217)), ((266, 166), (268, 177)))
leg_near_long = legs(leg_near_bent, ((303, 185), (270, 162)), ((351, 243), (272, 87)))

PRONE = pose(((289, 222), (300, 235)), (252, 239), ((218, 235), (220, 249)),
             (335, 244), 92, ((254, 226), (260, 247)), ((284, 245), (295, 261)),
             ((171, 235), (174, 251)), ((119, 239), (122, 257)))
# The first pair of points controls lift height (near shoulder y: 235 → 185).
# Keep the hips, palms, and legs in their starting positions while the chest lifts.
press_up = pose(((291, 175), (304, 185)), (252, 227), PRONE.hips,
                (334, 167), 23, ((267, 210), (280, 224)), tuple(arm[2] for arm in PRONE.arms),
                ((171, 235), (174, 251)), ((119, 239), (122, 257)))

ROLL = pose(((213, 135), (267, 135)), (240, 178), ((223, 195), (257, 195)),
            (240, 112), -90, ((183, 162), (297, 162)), ((163, 191), (317, 191)),
            ((231, 210), (249, 210)), ((231, 254), (249, 254)))
# Knees sweep sideways while the feet pivot in small steps and the torso stays put.
roll_left = legs(ROLL, ((178, 215), (194, 224)), ((224, 252), (240, 259)))
roll_right = legs(ROLL, ((286, 224), (302, 215)), ((240, 259), (256, 252)))

QUAD = pose(((287, 159), (305, 165)), (250, 160), ((208, 164), (218, 172)),
            (337, 150), 10, ((290, 208), (309, 214)), ((291, 249), (314, 260)),
            ((207, 240), (222, 259)), ((159, 241), (166, 260)))
# Curve the middle of the torso up or down while keeping hands and knees planted.
round_back = pose(((287, 153), (305, 158)), (252, 130), ((209, 155), (219, 166)),
                  (330, 175), 75, ((290, 205), (308, 215)), ((291, 249), (314, 260)),
                  ((207, 240), (222, 259)), ((159, 241), (166, 260)))
reverse_curve = pose(((288, 165), (306, 171)), (252, 181), ((205, 157), (218, 165)),
                     (338, 154), -12, ((289, 209), (310, 215)), ((291, 249), (314, 260)),
                     ((207, 240), (222, 259)), ((159, 241), (166, 260)))

STAND = pose(((204, 139), (276, 139)), (240, 173), ((220, 198), (260, 198)),
             (240, 103), 0, ((196, 176), (284, 176)), ((198, 208), (282, 208)),
             ((220, 231), (260, 231)), ((215, 263), (265, 263)))
square = pose(((208, 139), (272, 139)), STAND.middle, STAND.hips, STAND.head, 0,
              ((204, 174), (276, 174)), ((201, 207), (279, 207)),
              ((220, 231), (260, 231)), ((215, 263), (265, 263)))

lift_start = arms(PRONE, ((256, 234), (263, 247)), ((223, 241), (230, 256)))
# The torso and the arm each store a shoulder point. Update both for the near
# side so the sleeve stays attached when that shoulder lifts.
lift_up = replace(lift_start, shoulders=((289, 222), (300, 213)),
                  arms=(lift_start.arms[0], ((300, 213), (264, 237), (230, 252))))

wall_low = arms(STAND, ((186, 114), (294, 114)), ((168, 72), (312, 72)))
wall_high = pose(((205, 127), (275, 127)), STAND.middle, STAND.hips, STAND.head, 0,
                 ((185, 98), (295, 98)), ((167, 57), (313, 57)),
                 ((220, 231), (260, 231)), ((215, 263), (265, 263)))

cross_left = arms(STAND, ((243, 145), (294, 178)), ((276, 145), (247, 148)))
cross_right = arms(STAND, ((186, 178), (237, 145)), ((233, 148), (204, 145)))

# Overhead side stretch: one elbow bent behind the head, other hand holds it, torso leans.
side_arms_up = pose(((206, 131), (274, 131)), STAND.middle, STAND.hips, STAND.head, 0,
                    ((196, 94), (284, 94)), ((206, 58), (274, 58)),
                    ((220, 231), (260, 231)), ((215, 263), (265, 263)))
side_hold_left = pose(((206, 131), (274, 131)), STAND.middle, STAND.hips, STAND.head, 0,
                      ((222, 82), (282, 96)), ((242, 98), (232, 82)),
                      ((220, 231), (260, 231)), ((215, 263), (265, 263)))
side_lean_right = pose(((224, 124), (290, 146)), (251, 171), STAND.hips, (268, 108), 16,
                       ((250, 79), (298, 109)), ((266, 97), (258, 80)),
                       ((220, 231), (260, 231)), ((215, 263), (265, 263)))
side_hold_right = pose(((206, 131), (274, 131)), STAND.middle, STAND.hips, STAND.head, 0,
                       ((198, 96), (258, 82)), ((248, 82), (238, 98)),
                       ((220, 231), (260, 231)), ((215, 263), (265, 263)))
side_lean_left = pose(((190, 146), (256, 124)), (229, 171), STAND.hips, (212, 108), -16,
                      ((182, 109), (230, 79)), ((222, 80), (214, 97)),
                      ((220, 231), (260, 231)), ((215, 263), (265, 263)))

# Namaste stretch: palms pressed together at chest, overhead, then pushed down toward waist.
namaste_chest = arms(STAND, ((182, 166), (298, 166)), ((237, 146), (243, 146)))
namaste_up = pose(((206, 131), (274, 131)), STAND.middle, STAND.hips, STAND.head, 0,
                  ((210, 92), (270, 92)), ((237, 54), (243, 54)),
                  ((220, 231), (260, 231)), ((215, 263), (265, 263)))
namaste_down = arms(STAND, ((182, 162), (298, 162)), ((237, 194), (243, 194)))

# Shake out hands: arms relaxed slightly forward, hands oscillate rapidly.
shake_rest = arms(STAND, ((192, 174), (288, 174)), ((186, 202), (294, 202)))
shake_in = arms(STAND, ((192, 174), (288, 174)), ((198, 196), (282, 196)))
shake_out = arms(STAND, ((192, 174), (288, 174)), ((174, 207), (306, 207)))

NECK_PROFILE = pose(((234, 138), (246, 139)), (240, 173), ((235, 198), (245, 198)),
                    (240, 106), 0, ((233, 176), (247, 176)), ((234, 208), (248, 208)),
                    ((234, 231), (245, 231)), ((231, 263), (245, 263)))
chin_down = replace(NECK_PROFILE, head=(247, 115), angle=34)
chin_forward = replace(NECK_PROFILE, head=(252, 107))
head_back = replace(NECK_PROFILE, head=(230, 105), angle=-10)
tilt_left = replace(STAND, head=(229, 107), angle=-24)
tilt_right = replace(STAND, head=(251, 107), angle=24)
turn_left = replace(STAND, face_offset=-8)
turn_right = replace(STAND, face_offset=8)

WRISTS = WristPose(0, 0)
wrist_up = replace(WRISTS, side_angle=-23)
wrist_down = replace(WRISTS, side_angle=23)
wrist_in = replace(WRISTS, top_angle=-19)
wrist_out = replace(WRISTS, top_angle=19)

CHAIR_SIDE = pose(((194, 129), (207, 133)), (201, 168), ((201, 188), (212, 194)),
                  (206, 99), 0, ((195, 160), (213, 164)), ((224, 185), (242, 188)),
                  ((241, 195), (260, 200)), ((237, 262), (264, 262)))
DESK_SEAT = arms(CHAIR_SIDE, ((226, 151), (236, 155)), ((277, 153), (285, 155)))
# The thigh stays supported. Intermediate points keep the ankle on a knee-centred
# arc instead of cutting along a straight line and making the shin shrink.
lift_far = legs(DESK_SEAT, ((241, 195), (260, 200)), ((277, 251), (264, 262)))
extend_far = legs(DESK_SEAT, ((241, 195), (260, 200)), ((305, 214), (264, 262)))
lift_near = legs(DESK_SEAT, ((241, 195), (260, 200)), ((237, 262), (300, 248)))
extend_near = legs(DESK_SEAT, ((241, 195), (260, 200)), ((237, 262), (320, 217)))

TWIST_SEAT = arms(CHAIR_SIDE, ((200, 161), (218, 164)), ((238, 193), (258, 198)))
# The renderer mirrors the profile to look at the exerciser's left side.
# The hips and feet stay put while the shoulders swap depth around the spine.
# The first arm is the right arm, which crosses to the near (left) knee.
twist_left = replace(
    pose(((223, 130), (184, 133)), (202, 166), TWIST_SEAT.hips, (205, 99), 0,
         ((220, 167), (178, 165)), ((260, 199), (193, 195)),
         ((241, 195), (260, 200)), ((237, 262), (264, 262))),
    face_offset=-1,
)
twist_right = replace(
    pose(((185, 130), (225, 133)), (204, 166), TWIST_SEAT.hips, (207, 99), 0,
         ((180, 161), (224, 172)), ((196, 194), (242, 191)),
         ((241, 195), (260, 200)), ((237, 262), (264, 262))),
    face_offset=1,
)

# Both hands share one point so the interlaced grip reads as a single clasp.
# The diagonal keeps the hands on a shoulder-centred arc between forward and overhead.
clasp_chest = arms(CHAIR_SIDE, ((198, 158), (209, 162)), ((234, 144), (234, 144)))
reach_forward = arms(CHAIR_SIDE, ((231, 131), (237, 133)), ((268, 134), (268, 134)))
reach_diagonal = arms(CHAIR_SIDE, ((220, 105), (226, 108)), ((246, 82), (246, 82)))
reach_up = arms(CHAIR_SIDE, ((195, 96), (202, 97)), ((200, 61), (200, 61)))

rise_forward = pose(((218, 123), (232, 127)), (216, 152), ((209, 173), (223, 179)),
                    (235, 97), 15, ((229, 151), (247, 158)), ((241, 174), (260, 183)),
                    ((240, 205), (262, 207)), ((237, 262), (264, 262)))
desk_stand = pose(((235, 86), (252, 91)), (244, 120), ((240, 147), (253, 153)),
                  (250, 56), 0, ((229, 119), (256, 126)), ((233, 149), (258, 153)),
                  ((238, 204), (259, 209)), ((237, 262), (264, 262)))
march_far = arms(legs(desk_stand, ((279, 181), (259, 209)), ((259, 233), (264, 262))),
                 ((226, 119), (264, 116)), ((224, 147), (286, 127)))
march_near = arms(legs(desk_stand, ((238, 204), (294, 188)), ((237, 262), (274, 240))),
                  ((243, 116), (246, 121)), ((267, 126), (241, 149)))

# Standing back bend: hands on lower back, hips forward, chest and head lift gently.
bend_start = pose(((235, 86), (252, 91)), (244, 120), ((240, 147), (253, 153)),
                  (250, 56), 0, ((214, 118), (228, 123)), ((228, 142), (242, 147)),
                  ((238, 204), (259, 209)), ((237, 262), (264, 262)))
bend_arch = pose(((218, 92), (235, 97)), (248, 120), ((250, 147), (263, 153)),
                 (225, 60), -24, ((203, 120), (217, 126)), ((229, 143), (243, 148)),
                 ((242, 204), (263, 209)), ((237, 262), (264, 262)))

# Each entry is (view, keyframes). A keyframe is (fraction, pose, caption).
# Fractions run from 0 to 1 and control the demo, not the exercise timer.
# Repeating a pose creates a pause. The last pose matches the first to avoid a snap.
DEMOS = {
    "knees-to-chest": ("side", (
        (0, SUPINE, "Start with knees bent"), (.14, hug_one, "Lift one leg"),
        (.27, hug_two, "Lift the other leg"), (.43, hug_close, "Gently hug both knees"),
        (.61, hug_close, "Gently hug both knees"), (.74, hug_release, "Soften your arms"),
        (.85, hug_release, "Soften your arms"), (1, SUPINE, "Start with knees bent"),
    )),
    "leg-stretches": ("side", (
        (0, SUPINE, "Start with knees bent"), (.11, leg_far_bent, "Support the thigh"),
        (.23, leg_far_long, "Gently straighten"), (.36, leg_far_long, "Gently straighten"),
        (.46, leg_far_bent, "Bend and lower"), (.53, SUPINE, "Switch legs"),
        (.63, leg_near_bent, "Support the thigh"), (.74, leg_near_long, "Gently straighten"),
        (.85, leg_near_long, "Gently straighten"), (.92, leg_near_bent, "Bend and lower"),
        (1, SUPINE, "Start with knees bent"),
    )),
    "half-push-ups": ("side", (
        (0, PRONE, "Palms beneath shoulders"), (.24, press_up, "Lift chest · hips stay down"),
        (.62, press_up, "Lift chest · hips stay down"), (.84, PRONE, "Lower gently"),
        (1, PRONE, "Palms beneath shoulders"),
    )),
    "knee-rolls": ("floor-front", (
        (0, ROLL, "Lie on your back · knees together"), (.23, roll_left, "Roll to one side"),
        (.37, roll_left, "Roll to one side"), (.50, ROLL, "Return through centre"),
        (.70, roll_right, "Roll to the other side"), (.84, roll_right, "Roll to the other side"),
        (1, ROLL, "Lie on your back · knees together"),
    )),
    "arching-and-hollowing": ("side", (
        (0, QUAD, "Hands under shoulders · knees under hips"), (.24, round_back, "Round the back"),
        (.40, round_back, "Round the back"), (.51, QUAD, "Pass through neutral"),
        (.69, reverse_curve, "Gently reverse the curve"), (.85, reverse_curve, "Gently reverse the curve"),
        (1, QUAD, "Hands under shoulders · knees under hips"),
    )),
    "squaring-shoulders": ("back", (
        (0, STAND, "Start with arms relaxed"), (.24, square, "Draw shoulder blades back"),
        (.64, square, "Draw shoulder blades back"), (.84, STAND, "Release fully"),
        (1, STAND, "Start with arms relaxed"),
    )),
    "shoulder-lift": ("towel", (
        (0, lift_start, "Arm relaxed · forehead supported"), (.24, lift_up, "Lift the shoulder a little"),
        (.62, lift_up, "Lift the shoulder a little"), (.84, lift_start, "Lower gently"),
        (1, lift_start, "Arm relaxed · forehead supported"),
    )),
    "wall-shoulder-shrug": ("wall", (
        (0, wall_low, "Rest hands on the wall"), (.24, wall_high, "Shrug up · let hands slide"),
        (.64, wall_high, "Shrug up · let hands slide"), (.84, wall_low, "Lower gently"),
        (1, wall_low, "Rest hands on the wall"),
    )),
    "cross-body-stretch": ("front", (
        (0, STAND, "Start with shoulders relaxed"), (.18, cross_left, "Support the arm near the elbow"),
        (.39, cross_left, "Support the arm near the elbow"), (.50, STAND, "Release and switch"),
        (.68, cross_right, "Support the arm near the elbow"), (.86, cross_right, "Support the arm near the elbow"),
        (1, STAND, "Start with shoulders relaxed"),
    )),
    "neck-tilt": ("neck-profile", (
        (0, NECK_PROFILE, "Start in neutral"), (.24, chin_down, "Chin toward chest"),
        (.64, chin_down, "Chin toward chest"), (.87, NECK_PROFILE, "Return to neutral"),
        (1, NECK_PROFILE, "Start in neutral"),
    )),
    "neck-tilt-side-to-side": ("neck-front", (
        (0, STAND, "Start in neutral"), (.21, tilt_left, "Ear toward one shoulder"),
        (.37, tilt_left, "Ear toward one shoulder"), (.50, STAND, "Return to centre"),
        (.71, tilt_right, "Ear toward the other shoulder"),
        (.86, tilt_right, "Ear toward the other shoulder"), (1, STAND, "Start in neutral"),
    )),
    "neck-turn": ("neck-front", (
        (0, STAND, "Start with chin level"), (.21, turn_left, "Look to one side"),
        (.37, turn_left, "Look to one side"), (.50, STAND, "Return to centre"),
        (.71, turn_right, "Look to the other side"),
        (.86, turn_right, "Look to the other side"), (1, STAND, "Start with chin level"),
    )),
    "neck-stretch": ("neck-profile", (
        (0, NECK_PROFILE, "Start in neutral"), (.21, chin_forward, "Glide your chin forward"),
        (.37, chin_forward, "Glide your chin forward"), (.50, NECK_PROFILE, "Return to centre"),
        (.71, head_back, "Glide back · chin up"), (.86, head_back, "Glide back · chin up"),
        (1, NECK_PROFILE, "Start in neutral"),
    )),
    "wrist-exercises": ("wrist", (
        (0, WRISTS, "Start with palms down"), (.10, WRISTS, "Bend up and down"),
        (.24, wrist_up, "Bend up and down"), (.38, wrist_down, "Bend up and down"),
        (.49, WRISTS, "Bend up and down"),
        (.50, WRISTS, "Bend side to side"), (.64, wrist_in, "Bend side to side"),
        (.78, wrist_out, "Bend side to side"), (.93, WRISTS, "Bend side to side"),
        (1, WRISTS, "Start with palms down"),
    )),
    "seated-leg-lifts": ("desk-side", (
        (0, DESK_SEAT, "Sit tall · feet flat"), (.12, DESK_SEAT, "Extend one leg"),
        (.20, lift_near, "Extend one leg"), (.29, extend_near, "Extend one leg"),
        (.42, extend_near, "Extend one leg"), (.48, lift_near, "Lower and switch legs"),
        (.55, DESK_SEAT, "Lower and switch legs"), (.60, DESK_SEAT, "Extend the other leg"),
        (.67, lift_far, "Extend the other leg"), (.74, extend_far, "Extend the other leg"),
        (.86, extend_far, "Extend the other leg"), (.92, lift_far, "Lower gently"),
        (1, DESK_SEAT, "Sit tall · feet flat"),
    )),
    "seated-spinal-twists": ("twist-side", (
        (0, TWIST_SEAT, "Sit tall · feet flat"), (.12, TWIST_SEAT, "Twist to your left"),
        (.28, twist_left, "Twist to your left"), (.43, twist_left, "Twist to your left"),
        (.54, TWIST_SEAT, "Return to centre"), (.61, TWIST_SEAT, "Twist to your right"),
        (.76, twist_right, "Twist to your right"), (.89, twist_right, "Twist to your right"),
        (1, TWIST_SEAT, "Sit tall · feet flat"),
    )),
    "interlaced-arm-reach": ("chair-side", (
        (0, clasp_chest, "Interlace fingers at chest"), (.16, reach_forward, "Push forward · palms out"),
        (.38, reach_forward, "Push forward · palms out"), (.46, reach_diagonal, "Reach overhead"),
        (.56, reach_up, "Reach overhead"), (.80, reach_up, "Reach overhead"),
        (.87, reach_diagonal, "Lower and relax"), (.94, clasp_chest, "Lower and relax"),
        (1, clasp_chest, "Interlace fingers at chest"),
    )),
    "overhead-side-stretch": ("front", (
        (0, STAND, "Start tall · raise arms"), (.08, side_arms_up, "Raise both arms overhead"),
        (.16, side_hold_left, "Hold one elbow behind head"), (.26, side_lean_right, "Lean gently to the side"),
        (.42, side_lean_right, "Lean gently to the side"), (.50, side_arms_up, "Return to centre"),
        (.58, side_hold_right, "Switch arms"), (.68, side_lean_left, "Lean to the other side"),
        (.84, side_lean_left, "Lean to the other side"), (.92, side_arms_up, "Return to centre"),
        (1, STAND, "Start tall · raise arms"),
    )),
    "namaste-stretch": ("front", (
        (0, namaste_chest, "Press palms together at chest"), (.12, namaste_chest, "Press palms together at chest"),
        (.24, namaste_up, "Raise hands overhead"), (.44, namaste_up, "Raise hands overhead"),
        (.54, namaste_chest, "Return to chest · fingers down"), (.66, namaste_down, "Push hands toward waist"),
        (.86, namaste_down, "Push hands toward waist"), (1, namaste_chest, "Press palms together at chest"),
    )),
    "standing-back-bend": ("side", (
        (0, desk_stand, "Stand tall · feet hip-width"), (.14, bend_start, "Hands on lower back"),
        (.32, bend_arch, "Look up · arch gently"), (.68, bend_arch, "Look up · arch gently"),
        (.86, bend_start, "Return to upright"), (1, desk_stand, "Stand tall · feet hip-width"),
    )),
    "shake-out-hands": ("front", (
        (0, STAND, "Relax arms in front"), (.10, shake_rest, "Let wrists go loose"),
        (.15, shake_in, "Shake hands quickly"), (.20, shake_out, "Shake hands quickly"),
        (.25, shake_in, "Shake hands quickly"), (.30, shake_out, "Shake hands quickly"),
        (.35, shake_in, "Shake hands quickly"), (.40, shake_out, "Shake hands quickly"),
        (.45, shake_in, "Shake hands quickly"), (.50, shake_out, "Shake hands quickly"),
        (.55, shake_in, "Shake hands quickly"), (.60, shake_out, "Shake hands quickly"),
        (.65, shake_in, "Shake hands quickly"), (.70, shake_out, "Shake hands quickly"),
        (.75, shake_in, "Shake hands quickly"), (.80, shake_out, "Shake hands quickly"),
        (.85, shake_rest, "Let arms rest"), (1, STAND, "Relax arms in front"),
    )),
    "get-up-and-move": ("chair-side", (
        (0, CHAIR_SIDE, "Take a break from sitting"), (.11, rise_forward, "Stand up"),
        (.25, desk_stand, "Stand tall"), (.35, desk_stand, "March in place"),
        (.46, march_far, "March in place"), (.55, desk_stand, "March in place"),
        (.66, march_near, "March in place"), (.75, desk_stand, "March in place"),
        (.87, rise_forward, "Sit when ready"), (1, CHAIR_SIDE, "Take a break from sitting"),
    )),
}
