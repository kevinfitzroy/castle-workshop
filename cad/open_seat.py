"""Printable A/B trials for an open-top wall seat on the existing 48 mm grid."""

import argparse
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
import trimesh
from build123d import Face, Mesher, Pos, Rot, Solid, Unit, Wire

from .check import overlap, require
from .model import Dimensions, arch, box, facade_prism, footprint, masonry, place_wall, single


P = Dimensions()
HALF_FOOT = 2.4
SOLE_HALF = 1.3
RELIEF_HALF = 1.65
TIP_GAP = 0.6
GAPS = (0.35, 0.55)  # per side
DEPTH = 5.0
MOUTH = 0.55
BASE_TOP = 7.2
DECK_TOP = 8.4
HALF_PLATE = 23.7
ENGAGEMENT = DEPTH - TIP_GAP
WALL_BEARING = ENGAGEMENT + P.wall_rise
EAR_WIDTH = 7.2
EAR_FRONT, EAR_BACK = -3.5, -0.3
EAR_HEIGHT = 2.4
SIDE_PLAY = 1.6
RADIAL_PLAY = 0.9
LANES = (-5.8, 5.8)
DEFAULT_DIR = Path(__file__).resolve().parents[1] / "joint-trials"


def loft(sections):
    return Solid.make_loft(sections, ruled=True)


def wall_outline(half, end_relief, z):
    outer = P.edge_offset + half - end_relief
    inner = P.edge_offset - half - end_relief
    return Wire.make_polygon([(-outer, -half, z), (outer, -half, z),
                              (inner, half, z), (-inner, half, z)])


def wall_parts():
    # A broad, flat first layer. The change to the thicker masonry climbs gradually.
    foot = loft([wall_outline(SOLE_HALF, 0.60, 0),
                 wall_outline(HALF_FOOT, 0.60, HALF_FOOT - SOLE_HALF),
                 wall_outline(HALF_FOOT, 0.60, ENGAGEMENT + 0.2),
                 wall_outline(P.wall_thickness / 2, 0.22, ENGAGEMENT + 2.8)])
    stone = Pos(0, 0, ENGAGEMENT) * masonry(P)
    upper = stone.intersect(box(-30, -7, ENGAGEMENT + 2.75, 60, 14, P.wall_rise))
    ear_mid = (EAR_FRONT + EAR_BACK) / 2
    ear_half = (EAR_BACK - EAR_FRONT) / 2
    ear = Pos(0, ear_mid, 0) * loft([
        footprint(EAR_WIDTH / 2, ear_half, 0.3, WALL_BEARING - 0.25),
        footprint(EAR_WIDTH / 2, ear_half, 0.3, WALL_BEARING + EAR_HEIGHT - 0.8),
        footprint(EAR_WIDTH / 2 - 0.6, ear_half - 0.55, 0.25, WALL_BEARING + EAR_HEIGHT)])
    panel = single(foot.fuse(upper, ear))
    doorway = arch(0, P.pin_x - 4.8, -0.3, ENGAGEMENT + 12, ENGAGEMENT + 23.8)
    gate = single(panel.cut(facade_prism(doorway, -5, 10)))
    return panel, gate


def groove_levels(top, gap):
    # At the bearing faces, a millimetre of height corresponds to a millimetre of width per side.
    # The relief below the faces clears both first-layer flare and the tip of the wall.
    bottom = top - DEPTH
    sole_z = bottom + TIP_GAP
    guide = HALF_FOOT + gap
    return [(bottom, RELIEF_HALF),
            (sole_z + RELIEF_HALF - SOLE_HALF, RELIEF_HALF),
            (sole_z + guide - SOLE_HALF, guide),
            (top - 0.6, guide), (top, guide + MOUTH), (top + 0.3, guide + MOUTH)]


def cut_marks(part, count, x, y, direction, height):
    """One or two edge notches identify the clearance on a monochrome print."""
    for i in range(count):
        cx = x + (i - (count - 1) / 2) * 3.6
        y0 = y - 1.3 if direction > 0 else y - 0.1
        part = single(part.cut(box(cx - 0.7, y0, -0.1, 1.4, 1.4, height + 0.2)))
    return part


def trial_tray():
    hx, hy = 24.5, 12.1
    tray = loft([footprint(hx, hy, 1.6, z) for z in (0, BASE_TOP)])
    for n, (gap, center) in enumerate(zip(GAPS, LANES), 1):
        channel = loft([footprint(P.edge_offset + half, half, 0.55, z)
                        for z, half in groove_levels(BASE_TOP, gap)])
        tray = single(tray.cut(Pos(0, center, 0) * channel))
        sign = -1 if center < 0 else 1
        tray = cut_marks(tray, n, 0, sign * hy, sign, BASE_TOP)
    return tray


def landing(gap, deck=False):
    top = DECK_TOP if deck else BASE_TOP
    plate = loft([footprint(HALF_PLATE, HALF_PLATE, 1.6, z) for z in (0, top)])
    outer, inner = [], []
    for z, half in groove_levels(top, gap):
        outer_side, inner_side = P.edge_offset + half, P.edge_offset - half
        # Relieve the outer turn beyond the miter tips, including at the sloping seat.
        outer.append(footprint(outer_side, outer_side, 0.35, z))
        inner.append(footprint(inner_side, inner_side, 0.6, z))
    channel = single(loft(outer).cut(loft(inner)))
    plate = single(plate.cut(channel))
    if deck:
        # These four cuts open right through both faces AND the outer edge.
        end = -HALF_PLATE - 1
        reach = -P.edge_offset + EAR_BACK + RADIAL_PLAY
        width = EAR_WIDTH + 2 * SIDE_PLAY
        notch = box(-width / 2, end, -0.1, width, reach - end, top + 0.2)
        plate = single(plate.cut(*(Rot(0, 0, e["rz"]) * notch for e in P.edges())))
    else:
        plate = cut_marks(plate, GAPS.index(gap) + 1, 0, -HALF_PLATE, -1, top)
    return plate


def verify_fit(tray, wall, gate, base, deck, gap):
    def fits(a, b, context):
        require(overlap(a, b) < 1e-5, f"Positive-volume intersection at {context}")

    foot_z = BASE_TOP - ENGAGEMENT
    z_deck = foot_z + WALL_BEARING
    floor = Pos(0, 0, z_deck) * deck
    upper_z = z_deck + DECK_TOP - ENGAGEMENT
    edges = P.edges()
    walls = [place_wall(part, edge, foot_z) for part, edge in zip((gate, wall, wall, wall), edges)]
    upper = place_wall(wall, edges[0], upper_z)
    # Every horizontal section of either wall fits this mitered outline. The tall prism
    # encloses the entire descent of the last wall between its three seated neighbours.
    stroke = Solid.extrude(Face(wall_outline(P.wall_thickness / 2, 0.22, 0)),
                           (0, 0, 2 * (WALL_BEARING + EAR_HEIGHT)))
    for i, edge in enumerate(edges):
        envelope = place_wall(stroke, edge, foot_z)
        for j, fixed in enumerate(walls):
            if j != i:
                fits(envelope, fixed, "whole descent between three installed walls")
    for a, b in combinations(walls, 2):
        fits(a, b, "mitered corners")
    for panel in walls:
        for lift in (0, 0.6, 2.5, 5.0):
            fits(base, Pos(0, 0, lift) * panel, "wall insertion")
            fits(panel, Pos(0, 0, lift) * floor, "floor insertion")
            fits(panel, Pos(0, 0, lift) * upper, "upper foot vs lower guide ear")
        # A modest in-plane placement error must still allow the cap to seat.
        for dx, dy in ((0.4, 0.35), (-0.4, -0.35)):
            fits(panel, Pos(dx, dy, 0) * floor, "off-centre cap")
    lane = LANES[GAPS.index(gap)]
    for lift in (0, 0.6, 2.5, 5.0):
        fits(floor, Pos(0, 0, lift) * upper, "upper wall insertion")
        fits(tray, Pos(0, lane, foot_z + lift) * wall, "trial lane")
    for y in (-0.25, 0.25):
        fits(tray, Pos(0, lane + y, foot_z + abs(y) + 0.02) * wall, "offset insertion at 45 degrees")
        require(overlap(tray, Pos(0, lane + y, foot_z) * wall) > 0.3, "Bearing fails to centre the wall")
    # A short section of foot models transverse extrusion-size error independently of end tolerances.
    for bias in (-0.2, 0.2):
        shoe = loft([footprint(5, half + bias, 0.3, z) for half, z in
                     ((SOLE_HALF, 0), (HALF_FOOT, HALF_FOOT - SOLE_HALF), (HALF_FOOT, ENGAGEMENT))])
        fits(tray, Pos(0, lane, foot_z + bias) * shoe, "width tolerance changes seating height")
        require(overlap(tray, Pos(0, lane, foot_z + bias - 0.12) * shoe) > 0.1,
                "Altered foot missed its sloping bearing faces")
    require(overlap(tray, Pos(0, lane + gap + 0.5, foot_z) * wall) > 1,
            "Excess wall displacement escaped the tray")
    require(overlap(walls[0], Pos(0, -RADIAL_PLAY - 0.8, 0) * floor) > 1,
            "An engaged ear should stop excess cap movement")
    # Verify the actual load path, not just absence of collisions.
    for edge, panel in zip(edges, walls):
        rotation = Rot(0, 0, edge["rz"])
        h = 0.7  # point on the 45-degree bearing, above the relieved toe
        for sign in (-1, 1):
            for part, offset in ((base, 0.03), (panel, -0.03)):
                local_y = -P.edge_offset + sign * (SOLE_HALF + h + offset)
                contact = rotation * Pos(12.0, local_y, foot_z + h)
                require(part.is_inside(tuple(contact.position)), "Missing sloped bearing surface")
        point = rotation * Pos(12.0, -P.edge_offset, 0)
        x, y, _ = tuple(point.position)
        require(not base.is_inside((x, y, foot_z - 0.1)), "Toe bottoms out before the bearing seats")
        require(panel.is_inside((x, y, z_deck - 0.03)) and floor.is_inside((x, y, z_deck + 0.03)),
                "Deck has no bearing at this wall")
    require(upper_z - (z_deck + EAR_HEIGHT) >= 0.99, "Upper foot contacts lower ear")
    print(f"{gap:.2f} mm/side: both interfaces, last wall, upper storey and interference controls pass")


def cell_plate(base, deck, wall, gate):
    return [("base", base, 74, 83), ("floor", deck, 128, 83), ("gate", gate, 74, 119),
            ("wall-1", wall, 128, 119), ("wall-2", wall, 74, 137), ("wall-3", wall, 128, 137)]


def write_plate(path, placements):
    mesher = Mesher(unit=Unit.MM)
    for name, shape, x, y in placements:
        item = Pos(x, y, 0) * shape
        item.label = name
        mesher.add_shape(item, part_number=name)
    mesher.write(str(path))


def verify_plate(path, placements, area=(40, 155)):
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    with ZipFile(path) as package:
        root = ET.fromstring(package.read("3D/3dmodel.model"))
    require(root.get("unit") == "millimeter", "Unexpected 3MF units")
    resources = {o.get("id"): o for o in root.findall("m:resources/m:object", ns)}
    expected = {name: (shape, x, y) for name, shape, x, y in placements}
    beds = []
    for item in root.findall("m:build/m:item", ns):
        obj = resources[item.get("objectid")]
        name = obj.get("name")
        require(name in expected and item.get("transform") is None, "Unexpected plate instance")
        shape, x, y = expected.pop(name)
        vertices = [[float(v.get(dim)) for dim in "xyz"] for v in obj.findall("m:mesh/m:vertices/m:vertex", ns)]
        faces = [[int(t.get(key)) for key in ("v1", "v2", "v3")] for t in obj.findall("m:mesh/m:triangles/m:triangle", ns)]
        mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
        require(shape.is_valid and len(shape.solids()) == 1 and mesh.is_volume and mesh.body_count == 1,
                f"{name}: expected one closed solid")
        bounds = shape.bounding_box()
        target = np.array([tuple(bounds.min), tuple(bounds.max)]) + [x, y, 0]
        require(np.allclose(mesh.bounds, target, atol=0.002)
                and abs(mesh.volume / shape.volume - 1) < 0.002, f"{name}: 3MF differs from CAD")
        low, high = mesh.bounds
        require(abs(low[2]) < 0.002 and np.all(low[:2] >= area[0]) and np.all(high[:2] <= area[1]),
                f"{name}: outside the central print area")
        beds.append((low[:2], high[:2]))
    require(not expected, "Missing objects on plate")
    for (a0, a1), (b0, b1) in combinations(beds, 2):
        require(np.any(a1 + 3 < b0) or np.any(b1 + 3 < a0), "Print objects too close")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=DEFAULT_DIR)
    cli.add_argument("--check", action="store_true", help="Recheck the delivered plates")
    args = cli.parse_args()
    wall, gate = wall_parts()
    tray = trial_tray()
    plates = {"open-seat-quick.3mf": [("two-slots", tray, 92, 82), ("trial-wall", wall, 92, 106)]}
    for gap, filename in zip(GAPS, ("open-seat-cell.3mf", "open-seat-cell-loose.3mf")):
        base, deck = landing(gap), landing(gap, deck=True)
        verify_fit(tray, wall, gate, base, deck, gap)
        plates[filename] = cell_plate(base, deck, wall, gate)
    if args.check:
        for filename, objects in plates.items():
            verify_plate(args.out / filename, objects)
        return
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out) as tmp:
        for filename, objects in plates.items():
            path = Path(tmp) / filename
            write_plate(path, objects)
            verify_plate(path, objects)
        for filename in plates:
            (Path(tmp) / filename).replace(args.out / filename)
    print(f"Verified {len(plates)} print plates in {args.out}")


if __name__ == "__main__":
    main()
