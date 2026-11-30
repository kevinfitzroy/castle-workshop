"""Check the delivered meshes and the interfaces of the constructed CAD solids."""

from itertools import combinations
from xml.etree import ElementTree
from zipfile import ZipFile

import numpy as np
import trimesh
from build123d import Pos

from .model import GAUGE_GAPS, place_wall


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_mesh(path, solid):
    require(solid.is_valid and len(solid.solids()) == 1, f"{path.name}: invalid CAD solid")
    mesh = trimesh.load_mesh(path, process=True)
    require(mesh.is_volume and mesh.body_count == 1, f"{path.name}: mesh not one closed volume")
    require(abs(mesh.volume / solid.volume - 1) < .002, f"{path.name}: mesh/CAD volumes differ")
    box = solid.bounding_box()
    require(np.allclose(mesh.bounds, [tuple(box.min), tuple(box.max)], atol=.002),
            f"{path.name}: mesh/CAD bounds differ")
    require(abs(mesh.bounds[0, 2]) < .002, f"{path.name}: does not start on print bed")
    return len(mesh.faces)


def check_gauge_plate(path, samples):
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    with ZipFile(path) as package:
        model = ElementTree.fromstring(package.read("3D/3dmodel.model"))
    require(model.get("unit") == "millimeter", "Gauge plate has the wrong unit")
    objects = {obj.get("id"): obj for obj in model.findall("m:resources/m:object", ns)}
    found, placements = set(), []
    for item in model.findall("m:build/m:item", ns):
        obj = objects[item.get("objectid")]
        key = obj.get("name")
        require(key in samples and key not in found and item.get("transform") is None,
                "Unexpected or transformed gauge on the plate")
        found.add(key)
        xyz = np.array([[float(v.attrib[axis]) for axis in "xyz"]
                        for v in obj.findall("m:mesh/m:vertices/m:vertex", ns)])
        low, high = xyz.min(axis=0), xyz.max(axis=0)
        require(np.allclose(high-low, tuple(samples[key].bounding_box().size), atol=.002),
                f"Gauge plate has wrong dimensions for {key}")
        require(low[2] == 0 and np.all(low[:2] >= 40) and np.all(high[:2] <= 140),
                f"Gauge {key} is outside the central print area")
        placements.append((low[:2], high[:2]))
    require(found == set(samples), "Gauge plate has missing samples")
    for (a0, a1), (b0, b1) in combinations(placements, 2):
        require(np.any(a1+3 <= b0) or np.any(b1+3 <= a0), "Gauge plate bodies are too close")


def probe_pin(part, points, z, p, label):
    r = p.peg_diameter / 2
    for x, y in points:
        require(part.is_inside((x + r - .04, y, z + 1)), f"{label}: missing full-diameter peg")
        require(not part.is_inside((x + r + .04, y, z + 1)), f"{label}: oversized peg")
        require(part.is_inside((x, y, z + p.peg_height - .04)), f"{label}: peg too short")
        require(not part.is_inside((x, y, z + p.peg_height + .04)), f"{label}: peg too long")


def probe_socket(part, points, p, label, gap):
    r = p.peg_diameter / 2 + gap
    for x, y in points:
        require(not part.is_inside((x + r - .04, y, 1)), f"{label}: socket too narrow")
        require(part.is_inside((x + r + .04, y, 1)), f"{label}: socket too wide or wall missing")
        require(not part.is_inside((x, y, p.socket_depth - .04)), f"{label}: shallow socket")
        require(part.is_inside((x, y, p.socket_depth + .04)), f"{label}: missing socket ceiling")


def check_interfaces(p, parts, gauges):
    probe_pin(parts["base"],
              [(c["x"]+x, c["y"]+y) for c in p.cells() for x, y in p.cell_pins()],
              p.base_top, p, "base")
    for kind in ("wall", "window", "gate"):
        probe_socket(parts[kind], p.edge_pins(), p, kind, p.clearance)
        probe_pin(parts[kind], p.edge_pins(), p.wall_rise, p, kind)
    for kind in ("floor", "roof"):
        probe_socket(parts[kind], p.cell_pins(), p, kind, p.clearance)
    probe_pin(parts["floor"], p.cell_pins(), p.floor_rise, p, "floor")
    probe_pin(gauges["fit-pin"], p.edge_pins(), p.floor_rise, p, "fit-pin")
    for i, gap in enumerate(GAUGE_GAPS, 1):
        probe_socket(gauges[f"fit-{i}"], p.edge_pins(), p, f"fit-{i}", gap)


def overlap(a, b):
    common = a.intersect(b)
    return sum(piece.volume for piece in common.solids()) if common is not None else 0.0


def check_assembly(p, parts):
    """B-rep intersections at the seated position and partway down the insertion stroke."""
    c = (0, -p.pitch/2)
    walls = [place_wall(parts[kind], edge, p.base_top, c)
             for kind, edge in zip(("gate", "window", "wall", "window"), p.edges())]
    deck_z = p.base_top + p.wall_rise
    deck = Pos(*c, deck_z) * parts["floor"]
    roof = Pos(*c, deck_z) * parts["roof"]
    upper_z = deck_z + p.floor_rise
    upper = [place_wall(parts[kind], edge, upper_z, c)
             for kind, edge in zip(("window", "wall", "gate", "wall"), p.edges())]
    upper_roof = Pos(*c, upper_z+p.wall_rise) * parts["roof"]
    checks = []
    for index, wall in enumerate(walls):
        checks.extend([(f"base/wall-{index}", parts["base"], wall),
                       (f"wall-{index}/floor", wall, deck),
                       (f"wall-{index}/direct-roof", wall, roof),
                       (f"floor/upper-{index}", deck, upper[index]),
                       (f"upper-{index}/roof", upper[index], upper_roof)])
    for a, b in combinations(enumerate(walls), 2):
        checks.append((f"wall-corner-{a[0]}-{b[0]}", a[1], b[1]))
    for distance in (p.peg_height*.5, p.peg_height):
        lift = Pos(0, 0, distance)
        checks.extend([(f"lowering-wall-{distance}", parts["base"], lift*walls[0]),
                       (f"lowering-floor-{distance}", walls[1], lift*deck),
                       (f"lowering-roof-{distance}", upper[2], lift*upper_roof)])
    neighbour = place_wall(parts["window"], p.edges()[3], p.base_top, (p.pitch, c[1]))
    checks.extend([("opposite neighbouring walls", walls[1], neighbour),
                   ("neighbouring caps", roof, Pos(p.pitch, 0, 0) * roof)])
    for label, a, b in checks:
        require(overlap(a, b) < 1e-4, f"Assembly interference: {label}")
    # A small sideways fault must register true positive-volume collisions at the pegs.
    require(overlap(parts["base"], Pos(1.2, 0, 0)*walls[0]) > 1, "Misalignment undetected")
    return len(checks)
