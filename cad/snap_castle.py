"""40 mm castle modules with the 0.20 mm rectangular snap. CAD and STL use mm, Z up."""

import argparse
import json
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from build123d import Axis, Face, Pos, Rot, Solid, Wire, export_stl

from . import guards, rect_snap as joint
from .check import check_mesh, overlap, require
from .model import PARTS, arch, box, facade_prism, footprint, part_matrix, single
from .open_seat import verify_plate, write_plate

OUT = Path(__file__).resolve().parents[1] / "snap-kit"
PITCH, BED = 40, 256
EDGE, THICK, WALL, BASE, DECK = 14.5, 9.8, 30.0, 3.2, 9.2
T = THICK / 2
EDGES = [
    dict(id=side, x=x, y=y, rz=rz)
    for side, x, y, rz in (
        ("S", 0, -EDGE, 0),
        ("E", EDGE, 0, 90),
        ("N", 0, EDGE, 180),
        ("W", -EDGE, 0, 270),
    )
]
KEY_SIDE = "N"
FACE_PLANE = -3.3
FACE_X, FACE_Z = 8.5, 15.8
# The face prints with its outside flat on the bed and its one stud pointing up.
FACE_LOC = Pos(0, FACE_PLANE - 2, 0) * Rot(-90, 0, 0)
PART_INFO = {
    **PARTS,
    "gate": ("双拱门城墙", "W03", "wall", "#d9aa77"),
    "frame": ("收口墙框", "W04", "wall", "#d8b184"),
    "face": ("收口面板", "W05", "accessory", "#b3754e"),
    **guards.PART_INFO,
}


def at_edge(edge, z=0):
    return Pos(edge["x"], edge["y"], z) * Rot(0, 0, edge["rz"])


@lru_cache
def peg():
    return joint.stud(0.20)


def paving(z):
    # Stop the joints inside the cell, leaving identical unbroken mating edges
    # on the square base tile. The browser joins those edges into one print mesh.
    parts = []
    for y in (-4.5, 0, 4.5):
        parts.append(box(-9, y - 0.30, z - 0.32, 18, 0.60, 0.5))
    for i in range(4):
        for x in (-4.5, 4.5) if i % 2 else (0,):
            parts.append(box(x - 0.30, -9 + i * 4.5, z - 0.32, 0.60, 4.5, 0.5))
    return parts


@lru_cache
def base_cell():
    pad = box(-PITCH / 2, -PITCH / 2, 0, PITCH, PITCH, BASE)
    return single(pad.cut(*paving(BASE)).fuse(*(at_edge(e, BASE) * peg() for e in EDGES)))


@lru_cache
def shell():
    # Mitered ends leave lateral clearance at both corners; neighbouring cells
    # can each carry their own wall inside a 40 mm pitch.
    a, b = EDGE + T - 0.22, EDGE - T - 0.22
    loop = Face(Wire.make_polygon([(-a, -T, 0), (a, -T, 0), (b, T, 0), (-b, T, 0)]))
    body = Solid.extrude(loop, (0, 0, WALL))
    cuts = []
    for x in (-14.8, -7.7, 7.7, 14.8):
        cuts.append(
            facade_prism(
                [
                    (x - 1.8, WALL + 1),
                    (x - 1.8, WALL - 3.0),
                    (x - 1.3, WALL - 3.5),
                    (x + 1.3, WALL - 3.5),
                    (x + 1.8, WALL - 3.0),
                    (x + 1.8, WALL + 1),
                ],
                -T - 1,
                THICK + 2,
            )
        )
    for i in range(5):
        z = i * 5.2
        cuts.append(box(-a - 1, -T - 0.1, z + 4.95, 2 * a + 2, 0.58, 0.5))
        for j in range(-2, 3):
            x = (j + (i % 2) * 0.5) * 9.5
            cuts.append(box(x - 0.27, -T - 0.1, z, 0.54, 0.58, 5.1))
    return single(body.cut(*cuts))


def opening(body, cx, half, bottom, shoulder, crown):
    surround = arch(cx, half + 0.95, max(0, bottom - 0.8), shoulder + 0.15, crown + 1.1)
    body = single(body.fuse(facade_prism(surround, -T - 0.45, 1.05)))
    return single(body.cut(facade_prism(arch(cx, half, bottom, shoulder, crown), -T - 1, THICK + 2)))


def face_outline(gap):
    left, right, low, high = -12.0 - gap, 13.8 + gap, 8.3 - gap, 24.7 + gap
    c = 1.4
    return [
        (left + c, low),
        (right - c, low),
        (right, low + c),
        (right, high - c),
        (right - c, high),
        (left + c, high),
        (left, high - c),
        (left, low + c),
    ]


def face_piece():
    # In print axes, drawing Y is the negative of the facade height.
    outline = [(x, -z, 0) for x, z in face_outline(0)]
    slab = Solid.extrude(Face(Wire.make_polygon(outline)), (0, 0, 2))
    planks = [box(x - 0.25, -25, -0.2, 0.5, 17, 0.52) for x in (-7.8, -3.6, 0.6, 4.8, 9.0)]
    return single(slab.cut(*planks).fuse(Pos(FACE_X, -FACE_Z, 2) * peg()))


def wall(style):
    body = shell()
    if style == "gate":
        # A real central pier houses the socket while both gate arches reach the ground.
        for x in (-9.8, 9.8):
            body = opening(body, x, 4.05, -0.2, 10.6, 19.8)
    elif style == "window":
        for x in (-6, 6):
            body = opening(body, x, 2.9, 10.2, 16.7, 22.7)
    elif style == "frame":
        body = single(body.cut(facade_prism(arch(-4.1, 6.6, 8.6, 18, 25.6), -T - 1, THICK + 2)))
        recess = facade_prism(face_outline(0.30), -T - 1, FACE_PLANE + T + 1)
        lateral = Pos(FACE_X, FACE_PLANE, FACE_Z) * Rot(-90, 0, 0) * joint.socket_tool()
        body = single(body.cut(recess, lateral))
    return single(body.cut(joint.socket_tool()).fuse(Pos(0, 0, WALL) * peg()))


@lru_cache
def guide():
    # Monotonically narrowing clearance pocket; no undercut on the three guide sides.
    return joint.key(
        (
            (-0.1, 5.62, 4.53, 1.8),
            (0, 5.62, 4.53, 1.8),
            (1.3, 5.48, 4.43, 1.8),
            (3.5, 4.48, 4.12, 2.1),
            (4.65, 3.93, 3.85, 2.6),
            (5.35, 3.26, 3.18, 2.4),
            (8.02, 0.59, 0.51, 0.38),
        )
    )


def cap(style):
    if style == "floor":
        tiers = [
            (0, 19.65),
            (0.4, 19.85),
            (1.6, 19.85),
            (2.15, 19.45),
            (3.05, 19.45),
            (3.6, 19.85),
            (DECK, 19.85),
        ]
    else:
        tiers = [
            (0, 19.65),
            (0.4, 19.85),
            (2.0, 19.85),
            (2.6, 19.4),
            (7.8, 19.4),
            (8.4, 19.85),
            (9.2, 19.85),
        ]
        for i in range(1, 6):
            h, a = 9.2 + i * 4.8, 19.85 - i * 3.52
            tiers.append((h, a))
            if i < 5:
                tiers.append((h + 0.5, a + 0.42))
        tiers.append((33.9, 1.8))
    solid = Solid.make_loft([footprint(a, a, min(1.0, a / 4), z) for z, a in tiers], ruled=True)
    # A shallow thumb notch identifies the active side and gives a grip for opening.
    mark = box(-2.2, 19.22, 1.1, 4.4, 1.4, 1.1)
    holes = [at_edge(e) * (joint.socket_tool() if e["id"] == KEY_SIDE else guide()) for e in EDGES]
    solid = single(solid.cut(mark, *holes))
    if style == "floor":
        solid = single(solid.cut(*paving(DECK)).fuse(*(at_edge(e, DECK) * peg() for e in EDGES)))
    return solid


def validate(parts):
    unit = parts["base"]
    for name in ("wall", "gate", "window", "frame"):
        p = parts[name]
        require(not p.is_inside((0, 0, 6.98)) and p.is_inside((0, 0, 7.04)), name + " socket ceiling")
        require(overlap(p, peg()) < 0.0001, name + " bottom snap fit")
        require(overlap(peg(), Pos(0, 0, 0.5) * p) > 0.02, name + " lacks detent")
    for kind in ("floor", "roof"):
        top = parts[kind]
        pivot = Axis((0, -19.6, 0), (1, 0, 0))
        for edge in EDGES:
            pin = at_edge(edge) * peg()
            require(overlap(pin, top) < 0.0001, kind + " seating")
            hit = overlap(pin, Pos(0, 0, 0.5) * top)
            require(
                (hit > 0.02) if edge["id"] == KEY_SIDE else (hit < 0.0001),
                kind + " invalid active/guide fit",
            )
            # Tip the marked edge, then lift at the same small angle. Only the
            # active stud needs prescribed deflection while crossing its throat.
            witness = at_edge(edge) * joint.envelope(0.20, 0.29) if edge["id"] == KEY_SIDE else pin
            for angle in (0.4, 1.2, 2, 2.8, 3.2):
                require(overlap(witness, top.rotate(pivot, angle)) < 0.0001, kind + " obstructed peel")
            tipped = top.rotate(pivot, 3.2)
            for lift in (0, 0.4, 1.2, 2.5, 4, 6):
                require(overlap(pin, Pos(0, 0, lift) * tipped) < 0.0001, kind + " catches after release")
    for i, edge in enumerate(EDGES):
        item = at_edge(edge, BASE) * parts[("frame", "window", "gate", "wall")[i]]
        require(overlap(unit, item) < 0.0001, "Wall/base interference")
        other = at_edge(EDGES[(i + 1) % 4], BASE) * parts["wall"]
        require(overlap(item, other) < 0.0001, "Miter interference")
        for kind in ("floor", "roof"):
            require(
                overlap(item, Pos(0, 0, BASE + WALL) * parts[kind]) < 0.0001, "Wall/cap interference"
            )
    f = FACE_LOC * parts["face"]
    require(
        overlap(f, parts["frame"]) < 0.0001 and overlap(Pos(0, -0.5, 0) * f, parts["frame"]) > 0.02,
        "Front snap must seat and retain",
    )
    for distance in (0, 2, 6, 14):
        panel = at_edge(EDGES[0]) * Pos(0, -distance, 0) * f
        require(
            all(overlap(panel, Pos(0, 0, WALL) * parts[k]) < 0.0001 for k in ("floor", "roof"))
            and all(overlap(panel, at_edge(e) * parts["wall"]) < 0.0001 for e in EDGES[1:]),
            "Neighbour walls obstruct the closing panel",
        )
    for edge in EDGES:
        for dz in (0, 5.3):
            upper = at_edge(edge, DECK + dz) * parts["wall"]
            require(overlap(parts["floor"], upper) < 0.0001, "Upper wall seats on deck")
    for name in ("wall", "frame", "window", "gate"):
        p = at_edge(EDGES[1]) * parts[name]
        q = Pos(PITCH, 0, 0) * at_edge(EDGES[3]) * parts[name]
        require(overlap(p, q) < 0.0001, "Adjacent cell wall interference")

    for name in guards.PART_INFO:
        figure = parts[name]
        for z, radius in ((3.46, joint.THROAT), (4.20, joint.BELLY)):
            require(not figure.is_inside((0, radius-.004, z)) and figure.is_inside((0, radius+.004, z)),
                    name + " socket throat or shoulder")
        require(not figure.is_inside((0, 0, 6.98)) and figure.is_inside((0, 0, 7.04)), name + " blind socket")
        require(overlap(peg(), Pos(0, 0, .5) * figure) > .02, name + " missing retention")
        for host, pose in ((unit, at_edge(EDGES[0], BASE)),
                           (parts["floor"], at_edge(EDGES[0], DECK)),
                           (parts["wall"], Pos(0, 0, WALL))):
            require(overlap(host, pose * figure) < .0001, name + " obstructed seating")
        # The entire figure fits within its own edge, including the horse's
        # nose. These vertical planes also hold during a straight lift.
        vertices, _ = figure.tessellate(.03, .15)
        require(all(abs(v.Y) <= 5.01 and abs(v.X) + v.Y <= EDGE - .22 for v in vertices),
                name + " crosses a neighbouring edge")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    parts = {
        "base": base_cell(),
        **{s: wall(s) for s in ("wall", "window", "gate", "frame")},
        "floor": cap("floor"),
        "roof": cap("roof"),
        "face": face_piece(),
        **{name: guards.figure(name) for name in guards.PART_INFO},
    }
    validate(parts)
    catalog = {
        "revision": "3-rect020-p40",
        "unit": "mm",
        "legacyDesignRevisions": ["2-wedge-p48", "1-p48-g0.25"],
        "fitUrl": "joint-trials/snap-rect-fit.3mf",
        "layout": {
            "pitch": PITCH,
            "bed": [BED, BED],
            "defaultBoard": {"cols": 3, "rows": 2},
            "edges": EDGES,
            "baseTop": BASE,
            "wallRise": WALL,
            "floorRise": DECK,
            "seatDepth": 0,
            "auxiliary": {"firstWall": [], "cap": [], "frame": [part_matrix("face", FACE_LOC)]},
        },
        "parts": [],
    }
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out) as tmp:
        for key, solid in parts.items():
            name, code, group, color = PART_INFO[key]
            filename = "base-cell.stl" if key == "base" else key + ".stl"
            path = (args.out if args.check else Path(tmp)) / filename
            if not args.check:
                require(export_stl(solid, path, tolerance=0.035, angular_tolerance=0.18), "STL export")
            n = check_mesh(path, solid)
            print(key, n, flush=True)
            catalog["parts"].append(
                dict(
                    id=key,
                    name=name,
                    code=code,
                    group=group,
                    color=color,
                    stl=filename,
                    size=[round(v, 2) for v in solid.bounding_box().size],
                    volumeCm3=round(solid.volume / 1000, 3),
                )
            )
        path = args.out / "catalog.json"
        positions = (
            ("base", 94, 99),
            ("roof", 151, 99),
            ("frame", 92, 140),
            ("window", 151, 140),
            ("gate", 92, 162),
            ("wall", 151, 162),
            ("face", 122, 199),
        )
        tower = [(PART_INFO[k][1] + "-" + k, parts[k], x, y) for k, x, y in positions]
        plate = (args.out if args.check else Path(tmp)) / "snap-tower-p2s.3mf"
        if not args.check:
            write_plate(plate, tower)
        verify_plate(plate, tower, area=(40, 216))
        sentries = [(PART_INFO[k][1] + "-" + k, parts[k], x, 128)
                   for k, x in zip(guards.PART_INFO, (97, 124, 154), strict=True)]
        guard_plate = plate.with_name("guards-p2s.3mf")
        if not args.check:
            write_plate(guard_plate, sentries)
        verify_plate(guard_plate, sentries, area=(40, 216))
        if args.check:
            require(json.loads(path.read_text(encoding="utf-8")) == catalog, "Outdated snap catalog")
        else:
            staged = Path(tmp) / path.name
            staged.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            for src in sorted(Path(tmp).iterdir(), key=lambda file: file == staged):
                src.replace(args.out / src.name)
    print("Verified printable castle parts, single retaining side per cap and exterior closure.")


if __name__ == "__main__":
    main()
