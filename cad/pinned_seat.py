"""A top-assembled, positively retained wall seat on the 48 mm castle grid."""

import argparse
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

from build123d import Face, Plane, Pos, Rot, Solid, Vector, Wire

from . import open_seat as seat
from .check import overlap, require
from .model import box, facade_prism, footprint, place_wall, single


# Coordinates for one wall: +Y faces the courtyard. Clip geometry is relative to its post.
X, Y = 9.2, 7.0
KEY_ANGLE = 84.0  # six degrees towards the courtyard from the wall
POST_X, POST_Y = 3.5, 2.15  # half-widths in the pin's local frame
EYE_GAP, POCKET_GAP = 0.5, 0.45
EAR_X, EAR_IN = 5.2, Y + 6.2
PIN_H, PIN_GAP = 2.8, 0.40
SHAFT, BORE = 1.4, 1.80  # half-widths
HOOK_X, ARM_IN, ARM_T = -2.70, -3.92, 1.30
HOOK_Y, ROOT_Y = -2.51, 7.35
SPREAD, STROKE = 1.25, 7.8
GAP = seat.GAPS[0]
BASE_FOOT = seat.BASE_TOP - seat.ENGAGEMENT
DECK_Z = seat.BASE_TOP + seat.P.wall_rise
PITCH_Z = seat.DECK_TOP + seat.P.wall_rise


def lamina(points, z, height):
    return Solid.extrude(Face(Wire.make_polygon([(x, y, z) for x, y in points])), (0, 0, height))


def clipped(x0, x1, y0, y1, c):
    return [
        (x0 + c, y0),
        (x1 - c, y0),
        (x1, y0 + c),
        (x1, y1 - c),
        (x1 - c, y1),
        (x0 + c, y1),
        (x0, y1 - c),
        (x0, y0 + c),
    ]


def datum(z=0):
    return Pos(X, Y, z) * Rot(0, 0, KEY_ANGLE)


def post_blank(z0, stop):
    # Both faces of the transverse window are open. A pitched crown rises to a 0.50 mm flat.
    spring_z = stop + PIN_H + 0.30
    peak = spring_z + BORE - 0.25
    body = Solid.make_loft(
        [
            footprint(POST_X, POST_Y, 0.24, z0),
            footprint(POST_X, POST_Y, 0.24, peak + 1.45),
            footprint(POST_X - 0.38, POST_Y - 0.38, 0.2, peak + 1.95),
        ],
        ruled=True,
    )
    profile = [
        (-BORE, stop - 0.30),
        (BORE, stop - 0.30),
        (BORE, spring_z),
        (0.25, peak),
        (-0.25, peak),
        (-BORE, spring_z),
    ]
    bore = facade_prism(profile, -POST_Y - 0.1, 2 * POST_Y + 0.2)
    return datum() * single(body.cut(bore))


def eye_hole(z, height):
    hx, hy = POST_X + EYE_GAP, POST_Y + EYE_GAP
    return datum() * lamina(clipped(-hx, hx, -hy, hy, 0.26), z, height)


def foot_pad(gap, z, height):
    return lamina(clipped(X - EAR_X - gap, X + EAR_X + gap, -0.8 - gap, EAR_IN + gap, 0.8), z, height)


def with_locks(panel, make_post=post_blank):
    ear = foot_pad(0, 0, seat.ENGAGEMENT)
    # The upper post grows on a 45-degree masonry corbel inside the courtyard.
    top = seat.WALL_BEARING
    y0, end = 1.6, Y + POST_X + 0.8
    sections = [
        Wire.make_polygon(
            [
                (X - EAR_X + 1.0, y0, z),
                (X + POST_X + 0.25, y0, z),
                (X + POST_X + 0.25, y, z),
                (X - EAR_X + 1.0, y, z),
            ]
        )
        for y, z in ((3.55, top - (end - 3.55)), (end, top))
    ]
    corbel = Solid.make_loft(sections, ruled=True)
    tenon = make_post(top - 0.25, top + seat.DECK_TOP + PIN_GAP)
    return single(panel.fuse(ear, corbel, tenon).cut(eye_hole(-0.1, seat.ENGAGEMENT + 8.0)))


@cache
def plate(deck, make_post=post_blank):
    slab = seat.landing(GAP, deck=deck)
    top = seat.DECK_TOP if deck else seat.BASE_TOP
    # The pocket leaves the upper foot flush with the walking surface.
    pocket_bottom = top - seat.ENGAGEMENT - 0.35
    negative = foot_pad(POCKET_GAP, pocket_bottom, top - pocket_bottom + 0.2)
    if deck:
        negative = single(negative.fuse(eye_hole(-0.1, top + 0.2)))
    for edge in seat.P.edges():
        slab = single(slab.cut(place_wall(negative, edge, 0)))
    if not deck:
        mast = make_post(pocket_bottom - 0.35, top + PIN_GAP)
        slab = single(slab.fuse(*(place_wall(mast, edge, 0) for edge in seat.P.edges())))
    return slab


def spring_shift(y, spread):
    # Prescribe the open position for a clearance test, not a force calculation.
    t = min(1.0, max(0.0, (ROOT_Y - y) / (ROOT_Y - HOOK_Y)))
    return -spread * t * t * (3 - t) / 2


@cache
def clip(spread=0.0):
    # A square hook shoulder at HOOK_Y bears on the far face of the post.
    # The rectangular spine stays rigid and overlaps both faces of the closed foot eye.
    shaft = [
        (-SHAFT, -4.55),
        (-1.05, -4.90),
        (1.05, -4.90),
        (SHAFT, -4.55),
        (SHAFT, 2.50),
        (2.5, 2.50),
        (2.5, 7.65),
        (2.05, 8.10),
        (-4.74, 8.10),
        (ARM_IN - ARM_T, 7.65),
        (ARM_IN - ARM_T, ROOT_Y),
        (ARM_IN, ROOT_Y),
        (ARM_IN, 6.75),
        (-3.7, 6.99),
        (-3.35, 7.08),
        (-2.85, 7.08),
        (-2.55, 6.96),
        (-2.4, 6.72),
        (-2.4, 2.50),
        (-SHAFT, 2.50),
    ]
    yvals = [-4.60, -4.22, -3.23, HOOK_Y, -1.5, 0, 1.5, 3, 4.5, 6, 6.9, ROOT_Y, 7.50]
    outer = [(ARM_IN - ARM_T + spring_shift(y, spread), y) for y in yvals]
    inner = [(ARM_IN + spring_shift(y, spread), y) for y in reversed(yvals) if y >= HOOK_Y]
    inner += [
        (HOOK_X + spring_shift(HOOK_Y, spread), HOOK_Y),
        (HOOK_X + spring_shift(-3.23, spread), -3.23),
        (ARM_IN + spring_shift(-4.60, spread), -4.60),
    ]
    return single(lamina(shaft, 0, PIN_H).fuse(lamina(outer + inner, 0, PIN_H))).mirror(Plane.YZ)


@cache
def walls():
    return tuple(with_locks(w) for w in seat.wall_parts())


def key_on(edge, surface, spread=0.0, travel=0.0):
    return place_wall(datum(surface + PIN_GAP) * Pos(0, travel, 0) * clip(spread), edge, 0)


def plates():
    wall, gate = walls()
    base, deck = plate(False), plate(True)
    # Cut real front-edge sections for a small sample. The same two joint interfaces remain.
    # Cropping the outside of the cell also removes the unused neighbouring base posts.
    crop = box(X - 10.0, -seat.HALF_PLATE - 0.1, -0.1, 19.2, 26, 72)
    gate_crop = box(X - 10.0, -5, -0.1, 19.2, 26, 72)
    foot, cap = (single(part.intersect(crop)) for part in (base, deck))
    sample_wall = single(gate.intersect(gate_crop))
    quick = [
        ("base-section", foot, 76, 91),
        ("wall-section", sample_wall, 101, 72),
        ("deck-section", cap, 112, 123),
        ("base-clip", clip(), 69, 118),
        ("deck-clip", clip(), 100, 111),
    ]
    full = seat.cell_plate(base, deck, wall, gate)
    # Full-height walls now include an interior corbel and a foot eye; space their rows.
    full = [(n, s, x, y) for (n, s, x, _), y in zip(full, (65, 65, 96, 96, 119, 119))]
    for i in range(8):
        full.append((f"cross-pin-{i+1}", clip(), 52 + i * 13, 144.5))
    return quick, full


def no_hit(a, b, context):
    aa, bb = a.bounding_box(), b.bounding_box()
    if any(hi <= lo + 1e-7 for hi, lo in zip(aa.max, bb.min)) or any(
        hi <= lo + 1e-7 for hi, lo in zip(bb.max, aa.min)
    ):
        return
    volume = overlap(a, b)
    require(volume < 0.00001, f"{context} ({volume:.5f} mm³)")


def key_route():
    # Four boxes bound the full release motion and the complete horizontal insertion stroke.
    # Only the small hook beside the far face can extend to the right of the open arm.
    boxes = [
        box(-SHAFT, -4.90, 0, 2 * SHAFT, 13 + STROKE, PIN_H),
        box(ARM_IN - ARM_T, 2.50, 0, 2.5 - ARM_IN + ARM_T, 5.60 + STROKE, PIN_H),
        box(ARM_IN - ARM_T - SPREAD, -4.60, 0, ARM_T + SPREAD, 12.10 + STROKE, PIN_H),
        box(ARM_IN - ARM_T - SPREAD, -4.60, 0, HOOK_X - ARM_IN + ARM_T + SPREAD, 4.60 + HOOK_Y, PIN_H),
    ]
    return [s.mirror(Plane.YZ) for s in boxes]


def check_key(edge, lower, slab, upper, neighbours, surface):
    def loc(shape):
        return place_wall(datum(surface + PIN_GAP) * shape, edge, 0)

    key = loc(clip())
    # The same flat spine carries the upper wall via its closed eye and the floor via its solid rim.
    main_rod = key.intersect(loc(box(-SHAFT, -5, -0.1, 2 * SHAFT, 14, 3.0)))
    require(overlap(main_rod, Pos(0, 0, 1.1) * upper) > 3, "Wall foot misses rigid cross-pin")
    if lower is not slab:
        require(overlap(main_rod, Pos(0, 0, 1.1) * slab) > 3, "Deck rim misses rigid cross-pin")
    rz = Rot(0, 0, edge["rz"] + KEY_ANGLE)
    for travel in (-1.1, 1.1):
        shifted = key_on(edge, surface, travel=travel)
        require(overlap(lower, shifted) > 0.2, "A clip stop fails to prevent axial withdrawal")
    for dz in (-0.9, 1.5):
        require(overlap(lower, Pos(0, 0, dz) * main_rod) > 0.15, "Pin escapes its closed post window")
    # The envelopes are in the current cell; work can approach from the open courtyard.
    for env in key_route():
        moved = loc(env)
        for part in [slab, lower, upper, *neighbours]:
            no_hit(moved, part, "Blocked cross-pin insertion or release")
    for flex in (0, SPREAD / 2, SPREAD):
        moving = loc(clip(flex))
        for part in (slab, lower, upper):
            no_hit(moving, part, "Obstructed hook opening")
    for dx in (-0.22, 0.22):
        shift = rz * Pos(dx, 0, 0) * rz.inverse()
        for travel in (0, STROKE / 2):
            no_hit(
                lower,
                shift * key_on(edge, surface, SPREAD, travel),
                "Pin lacks transverse allowance",
            )


def check_wall_path(panel, edge, neighbours):
    # Enclose the wall's entire vertical descent, including the outer miter and the foot eye,
    # corbel and tall post. The current edge's own post passes through the eye.
    h = 2.8 * PITCH_Z
    body = Solid.extrude(Face(seat.wall_outline(seat.P.wall_thickness / 2, 0.22, 0)), (0, 0, h))
    interior = foot_pad(0, 0, h)
    for shape in (body, interior):
        env = place_wall(shape, edge, BASE_FOOT)
        for fixed in neighbours:
            no_hit(env, fixed, "Last wall cannot descend between its locked neighbours")
    for lift in (0, 0.75, 2, 4.4, 8, 14):
        no_hit(plate(False), Pos(0, 0, lift) * panel, "Wall does not fit over its own base post")


def straight_sweep(part, delta):
    """A translated polyhedron sweeps its start plus prisms from all forward-facing faces."""
    yield part
    for face in part.faces():
        if face.normal_at().dot(Vector(*delta)) > 1e-6:
            yield Solid.extrude(face, delta)


@cache
def parking_route():
    parked = datum(PIN_GAP) * Pos(0, STROKE, 0) * clip()
    above = Pos(0, 0, 8) * parked
    inside = Pos(0, 6, 0) * above
    return [
        *straight_sweep(parked, (0, 0, 8)),
        *straight_sweep(above, (0, 6, 0)),
        *straight_sweep(inside, (0, 0, 60)),
    ]


def check():
    wall, gate = walls()
    base, deck = plate(False), plate(True)
    edges = seat.P.edges()
    panels = [place_wall(w, e, BASE_FOOT) for w, e in zip((gate, wall, wall, wall), edges)]
    cap = Pos(0, 0, DECK_Z) * deck
    for i, p in enumerate(panels):
        no_hit(base, p, "Wall collides with base")
        no_hit(cap, p, "Deck collides with lower wall")
        for other in panels[i + 1 :]:
            no_hit(p, other, "Two installed walls overlap")
    second = [Pos(0, 0, PITCH_Z) * p for p in panels]
    for z, host, panels_here in ((seat.BASE_TOP, base, panels), (DECK_Z + seat.DECK_TOP, cap, second)):
        for i, e in enumerate(edges):
            key = key_on(e, z)
            no_hit(key, host, "Cross-pin intersects plate")
            for p in panels_here:
                no_hit(key, p, "Cross-pin intersects wall foot")
            for j, f in enumerate(edges):
                if j != i:
                    no_hit(key, key_on(f, z), "Installed cross-pins overlap")
            require(overlap(key, Pos(0, 0, 1) * panels_here[i]) > 1, "Foot pulls through pin")
            no_hit(host, panels_here[i], "Upper foot collides with its deck")
    for i, e in enumerate(edges):
        others = [j for j in range(4) if j != i]
        previous = [panels[j] for j in others]
        pins = [key_on(edges[j], seat.BASE_TOP) for j in others]
        check_wall_path(panels[i], e, previous + pins)
        check_key(e, base, base, panels[i], previous + pins, seat.BASE_TOP)
        for piece in parking_route():
            moved = place_wall(piece, e, seat.BASE_TOP)
            for fixed in [base, *panels, *pins]:
                no_hit(moved, fixed, "Cannot bring the last pin into the enclosed courtyard")
        at = DECK_Z + seat.DECK_TOP
        upper_others = [second[j] for j in others] + [key_on(edges[j], at) for j in others]
        check_key(e, panels[i], cap, second[i], upper_others, at)
        no_hit(panels[i], second[i], "Upper foot and lower post intersect")
        for lift in (0, 2, 5, 9, 15):
            no_hit(panels[i], Pos(0, 0, lift) * cap, "Deck cannot descend over the lower tenons")
            no_hit(
                panels[i], Pos(0, 0, lift) * second[i], "Upper wall cannot descend over the lower tenon"
            )
    print(
        "Four individual walls, a removable deck and the next storey pass. The two pin stops and both rigid lift paths engage.",
        flush=True,
    )


def check_sample(quick):
    base, wall, slab = [row[1] for row in quick[:3]]
    edge = seat.P.edges()[0]
    wall = place_wall(wall, edge, BASE_FOOT)
    slab = Pos(0, 0, DECK_Z) * slab
    low = key_on(edge, seat.BASE_TOP)
    high = key_on(edge, DECK_Z + seat.DECK_TOP)
    for part, post, key in ((wall, base, low), (slab, wall, high)):
        no_hit(part, post, "Sample does not seat")
        no_hit(part, key, "Sample clip does not seat")
        require(overlap(Pos(0, 0, 1.1) * part, key) > 3, "Crop removed the pin bearing surface")
        for dx, dy in ((1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4)):
            require(overlap(Pos(dx, dy, 0) * part, post) > 0.5, "Sample misses its lateral stop")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=seat.DEFAULT_DIR)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    check()
    quick, full = plates()
    check_sample(quick)
    files = {"pinned-seat-quick.3mf": quick, "pinned-seat-cell.3mf": full}
    if args.check:
        for name, parts in files.items():
            seat.verify_plate(args.out / name, parts)
        return
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out) as tmp:
        for name, parts in files.items():
            path = Path(tmp) / name
            seat.write_plate(path, parts)
            seat.verify_plate(path, parts)
        for name in files:
            (Path(tmp) / name).replace(args.out / name)
    print("Wrote and re-read both print plates.")


if __name__ == "__main__":
    main()
