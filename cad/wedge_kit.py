"""One reversible, ribbed wedge for walls, storeys, roof and the last exterior face."""

import argparse
from functools import cache
from math import cos, pi
from pathlib import Path
from tempfile import TemporaryDirectory

from build123d import Face, Pos, Rot, Solid, Wire

from . import open_seat as seat
from . import pinned_seat as structure
from .model import arch, box, facade_prism, footprint, place_wall, single


GRADE, RIDGE, RIDGE_HALF = 0.10, 0.20, 0.55
RIBS = (-2.8, -1.2, 0.4, 2.0, 3.6)
HALF_BLADE, HALF_EYE, FLAT = 1.42, 1.82, 0.28
HEIGHT, TIP, END, THUMB = 4.70, -4.9, 8.0, 4.65
PARK = 8.15
EDGES = seat.P.edges()
# The removable face has its own plane. +Z in that plane is outward on the real wall.
FACE = Pos(0, 1.8, 23.0) * Rot(90, 0, 0)
PANEL_T = 1.4  # seating rim; the centre is 2.8 mm thick
FACE_PRINT = Rot(180, 0, 0)  # broad, visible face on the bed
FACE_LOCKS = (Pos(12.0, -5.3, 0) * Rot(0, 0, 90), Pos(-12.0, 2.4, 0) * Rot(0, 0, -90))
QUICK, CELL = "wedge-face-check.3mf", "wedge-castle-cell.3mf"


def horizontal_eye(y, half, bottom, summit):
    return Wire.make_polygon(
        [
            (x, y, z)
            for x, z in (
                (-half, bottom),
                (half, bottom),
                (half, summit - half),
                (FLAT, summit - FLAT),
                (-FLAT, summit - FLAT),
                (-half, summit - half),
            )
        ]
    )


@cache
def wedge():
    # The crest follows the roof of the mortise. Rounded transverse ridges share its two faces.
    stations = {TIP: (1.05, 0.0), TIP + 0.5: (HALF_BLADE, 0.0), END: (HALF_BLADE, 0.0)}
    for center in RIBS:
        for i in range(-4, 5):
            t = i / 4
            stations[center + t * RIDGE_HALF] = (HALF_BLADE, RIDGE * (1 + cos(pi * t)) / 2)
    sections = [
        horizontal_eye(y, half, 0, HEIGHT - RIDGE + GRADE * y + rib)
        for y, (half, rib) in sorted(stations.items())
    ]
    blade = Solid.make_loft(sections, ruled=True)
    shape = structure.clipped(-2.3, 3.5, THUMB, END + 0.1, 0.55)
    upper = structure.clipped(-1.95, 3.15, THUMB + 0.35, END - 0.25, 0.42)
    thumb = Solid.make_loft(
        [
            Wire.make_polygon([(x, y, z) for x, y in outline])
            for z, outline in ((0, shape), (5.6, shape), (5.95, upper))
        ],
        ruled=True,
    )
    return single(blade.fuse(thumb))


def post(z0, surface):
    top = surface + HEIGHT + 1.82
    body = Solid.make_loft(
        [
            footprint(structure.POST_X, structure.POST_Y, 0.24, z0),
            footprint(structure.POST_X, structure.POST_Y, 0.24, top - 0.4),
            footprint(structure.POST_X - 0.35, structure.POST_Y - 0.35, 0.2, top),
        ],
        ruled=True,
    )
    port = Solid.make_loft(
        [
            horizontal_eye(y, HALF_EYE, surface - 0.50, surface + HEIGHT + GRADE * y)
            for y in (-structure.POST_Y - 0.15, structure.POST_Y + 0.15)
        ],
        ruled=True,
    )
    return single(body.cut(port))


def wall_post(bottom, old_pin_bottom):
    return structure.datum() * post(bottom, old_pin_bottom - structure.PIN_GAP)


def capped_wall(raw):
    return structure.with_locks(raw, wall_post)


def face_contour(a, bottom, shoulder, top):
    # A stone arch leaves inclined surfaces above the removable cladding.
    return [
        (-a + 0.7, bottom),
        (a - 0.7, bottom),
        (a, bottom + 0.7),
        (a, shoulder),
        (1.2, top),
        (-1.2, top),
        (-a, shoulder),
        (-a, bottom + 0.7),
    ]


def face_prism(points, z0, z1):
    return structure.lamina(points, z0, z1 - z0)


@cache
def front_panel():
    rim = face_prism(face_contour(9.45, -10.7, 3.7, 11.0), -PANEL_T, 0)
    boss = face_prism(face_contour(7.0, -8.0, 2.2, 8.05), -2.8, -PANEL_T + 0.2)
    return single(rim.fuse(boss))


def yz_prism(x0, x1, outline):
    return Solid.extrude(Face(Wire.make_polygon([(x0, y, z) for y, z in outline])), (x1 - x0, 0, 0))


def front_frame(wall):
    # Face coordinates are (horizontal, vertical, outward). The back shoulder supports the panel.
    back_sections = [
        Wire.make_polygon([(x, y, z) for x, y in face_contour(14.2, bottom, 4.9, 13.3)])
        for z, bottom in ((-2.6, -10.25), (-1.2, -11.65))
    ]
    backing = Solid.make_loft(back_sections, ruled=True)
    frame = single(wall.fuse(FACE * backing))
    # At the head of the recess the masonry grows out gradually as it prints upward.
    work = yz_prism(-19.3, 19.3, [(-13.4, 0), (6.55, 0), (14.95, 8.4), (-13.4, 8.4)])
    mouth = face_prism(face_contour(9.90, -11.15, 3.95, 11.50), -PANEL_T, 12)
    aperture = face_prism(face_contour(7.6, -8.6, 2.45, 8.7), -13, 12)
    frame = single(frame.cut(FACE * work, FACE * mouth, FACE * aperture))
    for station in FACE_LOCKS:
        stud = station * post(-0.40, 0)
        # A 45-degree corbel under each external post fits entirely on its fixed jamb.
        cx, cy, _ = station.position
        corbel = yz_prism(
            cx - 1.9,
            cx + 1.9,
            [(cy - 10.2, -0.36), (cy - 3.2, -0.36), (cy - 3.2, 6.5), (cy - 10.2, -0.20)],
        )
        frame = single(frame.fuse(FACE * stud, FACE * corbel))
    return frame


def work_well():
    z = seat.DECK_TOP
    # Open directly to the sky. The widened top clears the thumb beside the roof pitch.
    return Solid.make_loft(
        [
            Wire.make_polygon(
                [
                    (x, y, height)
                    for x, y in structure.clipped(-half, half, -6.4 - extra, 17.8 + extra, 1.5)
                ]
            )
            for height, half, extra in (
                (z - 0.55, 5.1, 0),
                (z + 3.2, 5.1, 0),
                (z + 8.2, 7.6, 1.8),
                (z + 24, 7.6, 1.8),
            )
        ],
        ruled=True,
    )


def pitched_roof(deck):
    z = seat.DECK_TOP
    roof = Solid.make_loft(
        [
            footprint(a, a, 1.1, h)
            for a, h in ((23.0, z - 0.25), (23.0, z + 1.10), (3.85, z + 15.6), (3.20, z + 16.25))
        ],
        ruled=True,
    )
    pockets = [place_wall(structure.datum() * work_well(), e, 0) for e in EDGES]
    roof = roof.cut(*pockets)
    # The deck is the continuous backing of the four external wells.
    return single(deck.fuse(*roof.solids()))


@cache
def members():
    raw, raw_gate = seat.wall_parts()
    windows = [
        facade_prism(
            arch(x, 3.0, seat.ENGAGEMENT + 10.8, seat.ENGAGEMENT + 17, seat.ENGAGEMENT + 22), -5, 10
        )
        for x in (-5.35, 5.35)
    ]
    wall = capped_wall(raw)
    deck = structure.plate(True)
    return {
        "base": structure.plate(False, wall_post),
        "wall": wall,
        "window": capped_wall(single(raw.cut(*windows))),
        "gate": capped_wall(raw_gate),
        "frame": front_frame(wall),
        "face": front_panel(),
        "floor": deck,
        "roof": pitched_roof(deck),
    }


def cell_location(edge, surface, travel=0):
    return place_wall(structure.datum(surface) * Pos(0, travel, 0) * wedge(), edge, 0)


def facade_wedge(station, travel=0):
    return FACE * station * Pos(0, travel, 0) * wedge()


def print_plates():
    m = members()
    face = FACE_PRINT * m["face"]
    quick = [
        ("wall-frame", m["frame"], 96, 78),
        ("closing-face", face, 97, 116),
        ("wedge-1", wedge(), 60, 109),
        ("wedge-2", wedge(), 70, 109),
    ]
    full = [
        ("base", m["base"], 65, 68),
        ("intermediate-floor", m["floor"], 122, 68),
        ("terminal-roof", m["roof"], 178, 68),
        ("wall", m["wall"], 65, 109),
        ("window-wall", m["window"], 122, 109),
        ("gate-wall", m["gate"], 178, 109),
        ("last-wall-frame", m["frame"], 65, 136),
        ("closing-face", face, 121, 141),
    ]
    full += [(f"wedge-{i+1:02d}", wedge(), 46 + i * 15, 167) for i in range(10)]
    return {QUICK: quick, CELL: full}


def main():
    from .wedge_checks import verify

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=seat.DEFAULT_DIR)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    verify()
    plates = print_plates()
    if args.check:
        for name, items in plates.items():
            seat.verify_plate(args.out / name, items, area=(25, 225))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out) as tmp:
        for name, items in plates.items():
            path = Path(tmp) / name
            seat.write_plate(path, items)
            seat.verify_plate(path, items, area=(25, 225))
        for name in plates:
            (Path(tmp) / name).replace(args.out / name)
    print("Verified both print plates.")


if __name__ == "__main__":
    main()
