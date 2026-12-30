"""Drop-in high-bezel frame for the Wooting Two HE (ISO), in CadQuery.

Run measure.py once, then this file. It writes STEP and STL files to exports/.
Units are mm, in the coordinates of Wooting's files: X left to right, Y front to back.
"""
import json
import math
from pathlib import Path

import cadquery as cq

# ---- Change these -----------------------------------------------------------
WALL_HEIGHT = 8.0       # height above the top of the plate
FRONT_BEZEL = 10.0      # front bezel, from the key opening to the outer face
OUTER_WALL = 2.5        # wall that goes down around the case
KEY_CLEARANCE = 0.55    # gap between keycaps and frame. Openings print about 0.1 mm smaller on each side
# The first left part came out 0.3% short along the X axis of the printer and exact along Y. These print files
# are made longer to match. The middle plate lies along the Y axis of the printer, so it needs no correction.
GROW_X = {"part1_left": 0.003, "part4_right": 0.003}
CAP_GAP = 0.95          # gap between two neighbouring keycaps (1u cap = 19.05 - CAP_GAP)
CASE_CLEARANCE_X = 0.6  # left and right, each side
CASE_CLEARANCE_Y = 0.25 # rear
SKIRT_DEPTH = 7.5       # how far the outer wall goes down the case
CLIP_REACH = 1.5        # how far each clip goes into the groove in the side of the case (2.0 deep)
LIP_CLEARANCE = 0.25    # above the sloped front of the plate
SEAMS = (-170.0, -28.0)
# -----------------------------------------------------------------------------

U = 19.05
HERE = Path(__file__).resolve().parent
OUT = HERE / "exports"
M = json.loads((HERE / "reference" / "measured.json").read_text())
PLATE_Z = 75.0
TOP_Z = PLATE_Z + WALL_HEIGHT
SKIRT_Z = PLATE_Z - SKIRT_DEPTH
(CASE_X0, _, _), (CASE_X1, CASE_Y1, _) = M["case"]
GROOVE = (-50.17, 68.83)  # front and rear end of the groove along each side of the case
CORNER = 5.0  # outer corners, concentric with the 2 mm corners of the case
LOGO = (-97.39, -78.02, -58.06)  # logo recess on the sloped front: x0, x1, rear edge

# Joint key: a flat dog bone pressed into the underside across each seam. No screws.
KEY_NECK, KEY_NECK_L, KEY_HEAD, KEY_HEAD_L, KEY_T = 3.0, 28.0, 5.6, 12.0, 4.4
KEY_FIT = 0.12          # gap on each side of the key
PIN_HOLE, PIN_DEPTH = 2.0, 8.0


def key_rows():
    rows = {}
    for k in M["keys"]:
        rows.setdefault(round(k["y"] / 6), []).append((k["x"], k["y"]))
    return [sorted(rows[r]) for r in sorted(rows, reverse=True)]


def keycaps():
    """Every keycap footprint, by group: (x0, x1, y0, y1)."""
    f, num, tab, tall1, caps, shift, tall2, ctrl = key_rows()
    g = {n: [] for n in ("esc", "f1_f4", "f5_f8", "f9_f12", "three_function", "a_keys",
                         "main", "six_key", "arrows", "numpad")}

    def add(group, keys, widths=None, h=1.0):
        for i, (x, y) in enumerate(keys):
            w = (widths or [1.0] * len(keys))[i]
            dx, dy = (w * U - CAP_GAP) / 2, (h * U - CAP_GAP) / 2
            g[group].append((x - dx, x + dx, y - dy, y + dy))

    add("esc", f[:1]); add("f1_f4", f[1:5]); add("f5_f8", f[5:9]); add("f9_f12", f[9:13])
    add("three_function", f[13:16]); add("a_keys", f[16:20])
    add("main", num[:14], [1] * 13 + [2]); add("six_key", num[14:17]); add("numpad", num[17:])
    add("main", tab[:13], [1.5] + [1] * 12); add("six_key", tab[13:16]); add("numpad", tab[16:])
    add("main", caps[:13], [1.75] + [1] * 12); add("numpad", caps[13:])
    add("main", shift[:13], [1.25] + [1] * 11 + [2.75]); add("arrows", shift[13:14]); add("numpad", shift[14:])
    add("main", ctrl[:8], [1.25] * 3 + [6.25] + [1.25] * 4); add("arrows", ctrl[8:11])
    add("numpad", ctrl[11:], [2, 1])
    add("numpad", tall1[1:], h=2); add("numpad", tall2, h=2)
    # ISO Enter: 1.25u wide over two rows, with a 1.5u wide upper half
    ex, ey = tall1[0]
    right = ex + (1.25 * U - CAP_GAP) / 2
    y1 = ey + (2 * U - CAP_GAP) / 2
    g["main"] += [(right - (1.25 * U - CAP_GAP), right, ey - (2 * U - CAP_GAP) / 2, y1),
                  (right - (1.5 * U - CAP_GAP), right, y1 - (U - CAP_GAP), y1)]
    return g


def bounds(rects):
    return min(r[0] for r in rects), max(r[1] for r in rects), min(r[2] for r in rects), max(r[3] for r in rects)


def grow(b, d):
    return b[0] - d, b[1] + d, b[2] - d, b[3] + d


def block(b, z0, z1):
    return cq.Workplane("XY").box(b[1] - b[0], b[3] - b[2], z1 - z0, centered=False).translate((b[0], b[2], z0))


def openings():
    """One opening per key group. The arrow keys get an inverted T."""
    out = {}
    for name, rects in keycaps().items():
        parts = [rects] if name != "arrows" else [rects[:1], rects[1:]]
        solid = None
        for p in parts:
            x0, x1, y0, y1 = grow(bounds(p), KEY_CLEARANCE)
            if name == "arrows" and p is parts[0]:
                y0 -= U / 2  # let Up run into the row below, whatever the clearance
            b = block((x0, x1, y0, y1), SKIRT_Z - 5, TOP_Z + 1)
            solid = b if solid is None else solid.union(b)
        out[name] = solid.edges("|Z").fillet(min(0.75, KEY_CLEARANCE))
    return out


def limits():
    main = grow(bounds(keycaps()["main"]), KEY_CLEARANCE)
    return (CASE_X0 - CASE_CLEARANCE_X - OUTER_WALL, CASE_X1 + CASE_CLEARANCE_X + OUTER_WALL,
            main[2] - FRONT_BEZEL, CASE_Y1 + CASE_CLEARANCE_Y + OUTER_WALL)


def body():
    """The whole frame in one piece, before it is split."""
    b = limits()
    solid = block(b, SKIRT_Z, TOP_Z).edges("|Z").fillet(CORNER)
    # Leave the logo on the front lip visible
    notch = (cq.Workplane("XY").workplane(offset=SKIRT_Z - 1)
             .polyline([(LOGO[0] - 6.5, b[2] - 1), (LOGO[0] - 2, LOGO[2] + 0.8), (LOGO[1] + 2, LOGO[2] + 0.8),
                        (LOGO[1] + 6.5, b[2] - 1)]).close().extrude(WALL_HEIGHT + SKIRT_DEPTH + 2)
             .edges("|Z and >Y").fillet(2.0))
    solid = solid.cut(notch)
    tips = cq.selectors.BoxSelector((LOGO[0] - 7, b[2] - 0.5, 0), (LOGO[1] + 7, b[2] + 0.5, 200))
    solid = solid.edges("|Z").edges(tips).fillet(2.0).faces(">Z").edges().chamfer(1.2)
    # Space taken by the keyboard: flat plate, sloped front lip, case sides
    # The lip starts at Y -53.41 with a 10 mm bend, then slopes down at 20 degrees.
    bend_y, bend_r, lip = -53.411, 10.0, math.radians(20)
    arc = lambda t: (bend_y - (bend_r + LIP_CLEARANCE) * math.sin(t),
                     PLATE_Z - bend_r + (bend_r + LIP_CLEARANCE) * math.cos(t))
    y_end = b[2] - 5
    z_end = arc(lip)[1] - math.tan(lip) * (arc(lip)[0] - y_end)
    rear_y = CASE_Y1 + CASE_CLEARANCE_Y
    profile = (cq.Workplane("YZ").moveTo(rear_y, SKIRT_Z - 10).lineTo(rear_y, PLATE_Z).lineTo(bend_y + 0.6, PLATE_Z)
               .lineTo(*arc(0)).threePointArc(arc(lip / 2), arc(lip)).lineTo(y_end, z_end)
               .lineTo(y_end, SKIRT_Z - 10).close())
    x0, x1 = CASE_X0 - CASE_CLEARANCE_X, CASE_X1 + CASE_CLEARANCE_X
    keyboard = (profile.extrude(x1 - x0).translate((x0, 0, 0))
                .edges("|Z and >Y").fillet(2.4))
    solid = solid.cut(keyboard)
    for o in openings().values():
        solid = solid.cut(o)
    rims = [e for w in solid.faces(">Z").val().innerWires() for e in w.Edges()]
    return add_clips(cq.Workplane(obj=solid.val().chamfer(min(0.6, 0.8 * KEY_CLEARANCE), None, rims)))


def rim_z(y):
    """Underside of the case rim, which is the top of the groove."""
    return 71.83 - 0.0047 * y


def clips():
    """(side, y of the free end, direction from the free end to the root)"""
    return [(s, y, d) for s in (-1, 1) for y, d in ((GROOVE[0] + 0.13, 1), (GROOVE[1] - 0.13, -1))]


def add_clips(solid):
    """Cut four springy arms into the side walls, each with a hook for the groove in the case.

    The arm bends sideways along the printed layers, so it does not split. Two thin posts
    hold it while it prints. Cut them afterwards.
    """
    length, hook, slit = 26.0, 8.0, 0.8
    for side, y, d in clips():
        face = CASE_X0 if side < 0 else CASE_X1
        at = lambda u: face - side * u           # u: distance into the case, from its side face
        span = lambda a, b: (min(a, b), max(a, b))
        inner, outer = at(-CASE_CLEARANCE_X), at(-CASE_CLEARANCE_X - OUTER_WALL - 1)
        wall = span(inner, outer)
        root, gap_end = y + d * length, y - d * slit
        solid = solid.cut(block((*wall, *span(root, gap_end)), PLATE_Z - slit, PLATE_Z))
        solid = solid.cut(block((*wall, *span(y, gap_end)), SKIRT_Z - 1, PLATE_Z))
        post = span(inner, at(-CASE_CLEARANCE_X - OUTER_WALL))
        for p in (y, y + d * 12.5):
            solid = solid.union(block((*post, *span(p, p + d * 0.5)), PLATE_Z - slit - 0.1, PLATE_Z + 0.1))
        z0 = rim_z(y + d * hook / 2) + 0.15      # 45 degree face, 0.1 mm below the rounded rim
        u0, u1 = -CASE_CLEARANCE_X, CLIP_REACH
        pts = [(at(u0 - 0.5), z0 - u0), (at(u0), z0 - u0), (at(u1), z0 - u1), (at(u1), z0 - u1 - 0.5),
               (at(u0), z0 - 2 * u1 + u0 - 0.5), (at(u0 - 0.5), z0 - 2 * u1 + u0 - 0.5)]
        lo, hi = span(y, y + d * hook)
        tooth = cq.Workplane("XZ").polyline(pts).close().extrude(-(hi - lo)).translate((0, lo, 0))
        # The groove has rounded ends, so slope the end of the tooth the same way
        zc = rim_z(y) - 2.0
        wedge = (cq.Workplane("YZ").polyline([(y, zc), (y + d * 4, zc + 4), (y - d, zc + 4), (y - d, zc)]).close()
                 .extrude(4).translate((min(at(u0), at(u0 + 4)), 0, 0)))
        solid = solid.union(tooth.cut(wedge))
    return solid


def joints():
    """Centre lines of the joint keys, and of the wall that gets pins."""
    k = keycaps()
    main = grow(bounds(k["main"]), KEY_CLEARANCE)
    f = grow(bounds(k["f5_f8"]), KEY_CLEARANCE)
    rear = CASE_Y1 + CASE_CLEARANCE_Y - 0.3 - KEY_FIT - KEY_HEAD / 2
    front = main[2] - FRONT_BEZEL / 2
    return (front, rear), (main[3] + f[2]) / 2


def dog_bone(fit, shoulder, height):
    """The key, or its pocket when fit is above zero. Its shoulders hold the two parts together."""
    n, w = KEY_NECK / 2 + fit, KEY_HEAD / 2 + fit
    a, b = KEY_NECK_L / 2 - shoulder, KEY_NECK_L / 2 + KEY_HEAD_L + 2 * fit
    p = [(-b, -w), (-a, -w), (-a, -n), (a, -n), (a, -w), (b, -w), (b, w), (a, w), (a, n), (-a, n), (-a, w), (-b, w)]
    return cq.Workplane("XY").polyline(p).close().extrude(height)


def joint_key():
    return dog_bone(0, 0, KEY_T).faces("<Z or >Z").edges().chamfer(0.3)


def split(solid):
    ys, pin_y = joints()
    for sx in SEAMS:
        for y in ys:
            solid = solid.cut(dog_bone(KEY_FIT, 0.04, KEY_T + 0.2 + PLATE_Z - SKIRT_Z + 1).translate((sx, y, SKIRT_Z - 1)))
        for z in (PLATE_Z + 2.3, PLATE_Z + 5.4):
            solid = solid.cut(cq.Workplane("YZ").center(pin_y, z).circle(PIN_HOLE / 2)
                              .extrude(2 * PIN_DEPTH).translate((sx - PIN_DEPTH, 0, 0)))
    b = limits()
    xs, pieces = (b[0] - 1, *SEAMS, b[1] + 1), []
    for a, c in zip(xs, xs[1:]):
        gap = 0.05
        cell = solid.intersect(block((a + gap, c - gap, b[2] - 1, b[3] + 1), SKIRT_Z - 1, TOP_Z + 1))
        pieces += cell.solids().vals()
    pieces.sort(key=lambda s: (round(s.Center().x / 60), -s.Center().y))
    return dict(zip(("1_left", "2_middle_rear", "3_middle_front", "4_right"), pieces)), len(pieces)


def tests(solid, parts):
    """Small prints cut from the real frame, to check the fit first."""
    b = limits()
    crop = lambda s, r: s.intersect(block(r, SKIRT_Z - 1, TOP_Z + 1))
    rear = joints()[0][1]
    j = {}
    for n, part in (("a", "1_left"), ("b", "2_middle_rear")):
        j[n] = cq.Workplane(obj=parts[part]).intersect(block((SEAMS[0] - 30, SEAMS[0] + 30, rear - 5.2, b[3] + 1), PLATE_Z, TOP_Z + 1))
    piece = crop(solid, (-26.0, 1.0, b[2] - 1, -24.0))
    return {"test1_corner_esc": crop(solid, (b[0] - 1, -276.0, 36.0, b[3] + 1)),
            "test2_arrows": piece,
            "test3_joint_a": j["a"], "test3_joint_b": j["b"]}


def flip(shape):
    """Turn a part over so its visible top lies on the print bed."""
    s = shape.rotate((0, 0, 0), (1, 0, 0), 180)
    b = s.BoundingBox()
    return s.translate((-b.xmin, -b.ymin, -b.zmin))


def grow_print(shape, amount):
    """Make a print file longer in X, so that the printed part has the right length."""
    if not amount:
        return shape
    return shape.transformGeometry(cq.Matrix([[1 + amount, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]))


def main():
    OUT.mkdir(exist_ok=True)
    solid = body()
    parts, n = split(solid)
    assert n == 4, f"expected 4 pieces, got {n}"
    cq.exporters.export(solid, str(OUT / "frame_one_piece.step"))
    asm = cq.Assembly()
    for name, s in parts.items():
        asm.add(cq.Workplane(obj=s), name=name)
    asm.export(str(OUT / "frame_split.step"))
    prints = {**{f"part{n}": s for n, s in parts.items()},
              **{n: w.val() for n, w in tests(solid, parts).items()}}
    for name, s in prints.items():
        assert s.isValid(), name
        p = grow_print(flip(s), GROW_X.get(name, 0.0))
        b = p.BoundingBox()
        print(f"{name:24s} {b.xlen:6.1f} x {b.ylen:6.1f} x {b.zlen:5.1f} mm  {p.Volume() / 1000:6.1f} cm3  solids {len(p.Solids())}")
        cq.exporters.export(cq.Workplane(obj=p), str(OUT / f"{name}.stl"), tolerance=0.02, angularTolerance=0.2)
        cq.exporters.export(cq.Workplane(obj=s), str(OUT / f"assembled_{name}.stl"), tolerance=0.02, angularTolerance=0.2)
        cq.exporters.export(cq.Workplane(obj=p), str(OUT / f"{name}.step"))
    cq.exporters.export(joint_key(), str(OUT / "joint_key_print_4.stl"), tolerance=0.02, angularTolerance=0.2)
    cq.exporters.export(joint_key(), str(OUT / "joint_key_print_4.step"))
    (OUT / "keycaps.json").write_text(json.dumps(keycaps()))


if __name__ == "__main__":
    main()
