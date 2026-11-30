"""Millimetre, Z-up solids. A wall's outside face points towards local -Y."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import isfinite

from build123d import Axis, BuildPart, BuildSketch, Circle, Face, Pos, Rot, Shape, Solid, Wire, chamfer, extrude


@dataclass(frozen=True)
class Dimensions:
    pitch: float = 48.0
    clearance: float = 0.25     # radial, on each side of the pin
    base_top: float = 4.8
    wall_rise: float = 32.0
    floor_rise: float = 5.4
    peg_diameter: float = 4.0
    peg_height: float = 3.0
    socket_extra_depth: float = 0.4
    wall_thickness: float = 7.6

    def __post_init__(self):
        if not isfinite(self.pitch) or not 46 <= self.pitch <= 56:
            raise ValueError("模块节距应为 46～56 mm")
        if not isfinite(self.clearance) or not 0.12 <= self.clearance <= 0.40:
            raise ValueError("单边配合间隙应为 0.12～0.40 mm")

    @property
    def edge_offset(self):
        return self.pitch / 2 - 5.0

    @property
    def pin_x(self):
        return self.edge_offset - 5.5

    @property
    def socket_depth(self):
        return self.peg_height + self.socket_extra_depth

    def cells(self):
        return [
            {"id": f"{letter}{row + 1}", "x": (column - 1) * self.pitch,
             "y": (row - .5) * self.pitch}
            for row in range(2) for column, letter in enumerate("ABC")
        ]

    def edges(self):
        e = self.edge_offset
        return [
            {"id": label, "x": x, "y": y, "rz": angle}
            for label, x, y, angle in
            (("S", 0, -e, 0), ("E", e, 0, 90), ("N", 0, e, 180), ("W", -e, 0, 270))
        ]

    def edge_pins(self):
        return [(-self.pin_x, 0), (self.pin_x, 0)]

    def cell_pins(self):
        # Same quarter turns as the placement transforms published to the web app.
        points = []
        for index, edge in enumerate(self.edges()):
            for x, _ in self.edge_pins():
                dx, dy = ((x, 0), (0, x), (-x, 0), (0, -x))[index]
                points.append((edge["x"] + dx, edge["y"] + dy))
        return points


PARTS = {
    "base":   ("庭院底板", "B01", "base", "#7f9e8f"),
    "wall":   ("垛口城墙", "W01", "wall", "#ebcfa3"),
    "window": ("双窗城墙", "W02", "wall", "#f0ddba"),
    "gate":   ("拱门城墙", "W03", "wall", "#d9aa77"),
    "floor":  ("塔楼层板", "F01", "cap",  "#cca471"),
    "roof":   ("四坡塔顶", "R01", "cap",  "#c2664c"),
}
GAUGE_GAPS = (0.15, 0.25, 0.35)


def box(x, y, z, width, depth, height):
    return Pos(x, y, z) * Solid.make_box(width, depth, height)


def footprint(half_x, half_y, clip, z):
    """Horizontal rectangle with four cut corners, consistently wound for lofts."""
    x, y, c = half_x, half_y, clip
    return Wire.make_polygon([
        (a, b, z) for a, b in (
            (-x+c, -y), (x-c, -y), (x, -y+c), (x, y-c),
            (x-c, y), (-x+c, y), (-x, y-c), (-x, -y+c))
    ])


def single(shape):
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"Expected one connected solid, got {len(solids)}")
    return solids[0]


@lru_cache
def pin_tool(p: Dimensions):
    with BuildPart() as pin:
        with BuildSketch():
            Circle(radius=p.peg_diameter / 2)
        extrude(amount=p.peg_height)
        chamfer(pin.faces().sort_by(Axis.Z)[-1].edges(), length=0.6)
    return pin.part


@lru_cache
def hole_tool(p: Dimensions, gap: float):
    r = p.peg_diameter / 2 + gap
    bore = Solid.make_cylinder(r, p.socket_depth)
    lead = Solid.make_cone(r + 0.4, r, 0.4)
    return single(bore.fuse(lead))


def pins(host, points, z, p):
    return single(host.fuse(*(Pos(x, y, z) * pin_tool(p) for x, y in points)))


def holes(host, points, p, gap=None):
    tool = hole_tool(p, p.clearance if gap is None else gap)
    return single(host.cut(*(Pos(x, y, 0) * tool for x, y in points)))


def pave(x, y, z, p):
    """Shallow joints inside the bearing ring, visible in an open courtyard."""
    side = p.edge_offset - p.wall_thickness / 2 - 1.8
    span, seam, depth = 2 * side, 0.7, 0.44
    cuts = []
    for row in range(4):
        y0 = y - side + span * row / 4
        if row:
            cuts.append(box(x - side, y0 - seam / 2, z - depth, span, seam, depth + 0.2))
        for frac in ((0.25, .75) if row % 2 else (.5,)):
            cuts.append(box(x - side + span * frac - seam / 2, y0, z - depth,
                            seam, span / 4, depth + 0.2))
    return cuts


def base(p):
    hx, hy = p.pitch * 1.5 + 2, p.pitch + 2
    part = Solid.make_loft([
        footprint(hx - 1, hy - 1, 4, 0), footprint(hx, hy, 5, 1),
        footprint(hx, hy, 5, p.base_top - 1.4),
        footprint(hx - 1.0, hy - 1.0, 4.4, p.base_top - .6),
        footprint(hx - 1.0, hy - 1.0, 4.4, p.base_top),
    ], ruled=True)
    cuts, locations = [], []
    for cell in p.cells():
        cuts.extend(pave(cell["x"], cell["y"], p.base_top, p))
        locations.extend((cell["x"] + x, cell["y"] + y) for x, y in p.cell_pins())
    for x in (-p.pitch/2, p.pitch/2):
        cuts.append(box(x - 0.4, -hy + 2.2, p.base_top - .48, .8, 2*hy - 4.4, .7))
    cuts.append(box(-hx + 2.2, -.4, p.base_top - .48, 2*hx - 4.4, .8, .7))
    return pins(single(part.cut(*cuts)), locations, p.base_top, p)


def facade_prism(points, y, depth):
    wire = Wire.make_polygon([(x, y, z) for x, z in points])
    return Solid.extrude(Face(wire), (0, depth, 0))


def arch(cx, half_width, bottom, shoulder, crown):
    """Pointed crown with steep side slopes and a sub-millimetre bridge at its tip."""
    w, h = half_width, crown - shoulder
    right = [(w, bottom), (w, shoulder), (.86*w, shoulder + .32*h),
             (.53*w, shoulder + .66*h), (.17*w, shoulder + .93*h), (.04*w, crown)]
    return [(cx + x, z) for x, z in right] + [(cx - x, z) for x, z in reversed(right)]


def masonry(p):
    """Chamfered miter ends and mortar coursing behind the moulded openings."""
    t, e = p.wall_thickness / 2, p.edge_offset
    # Adjacent panels have a small clearance along their diagonal mating faces.
    out, inside = e + t - .22, e - t - .22
    face = Face(Wire.make_polygon([(-out, -t, 0), (out, -t, 0),
                                   (inside, t, 0), (-inside, t, 0)]))
    body = Solid.extrude(face, (0, 0, p.wall_rise))
    cutters = []
    notch_centres = (-p.pin_x - 4.9, -p.pin_x/2, p.pin_x/2, p.pin_x + 4.9)
    for index, x in enumerate(notch_centres):
        width = 2.7 if index in (0, 3) else 5.6
        a, b, top = x - width/2, x + width/2, p.wall_rise
        profile = [(a, top+1), (a, top-4.1), (a+.5, top-4.6),
                   (b-.5, top-4.6), (b, top-4.1), (b, top+1)]
        cutters.append(facade_prism(profile, -t-1, 2*t+2))
    levels = (0, 5.6, 11.0, 16.4, 21.8, 26.6)
    for row, (low, high) in enumerate(zip(levels, levels[1:])):
        cutters.append(box(-out-1, -t-.1, high-.38, 2*out+2, .78, .76))
        step = 11.0
        for index in range(-2, 3):
            x = (index + (0.5 if row % 2 else 0)) * step
            if abs(x) > out - 2.0:
                continue
            cutters.append(box(x-.36, -t-.1, low, .72, .78, high-low))
    return single(body.cut(*cutters))


def panel(p, style, shell):
    t = p.wall_thickness / 2
    body = shell
    if style == "gate":
        opening = p.pin_x - 4.8
        apertures = [(0, opening, -0.3, 12., 23.8)]
    elif style == "window":
        apertures = [(x, 3.2, 11.0, 17.5, 22.4) for x in (-5.35, 5.35)]
    else:
        apertures = []
    for cx, width, low, shoulder, high in apertures:
        # A recessed wall can cast a shadow behind a raised, one-piece stone arch.
        surround = arch(cx, width + 1.6, max(0., low - 1.5), shoulder+.35, high+2.0)
        frame = facade_prism(surround, -t-.8, 1.7)
        body = single(body.fuse(frame))
        opening = facade_prism(arch(cx, width, low, shoulder, high), -t-1.2, 2*t+2)
        body = single(body.cut(opening))
    body = holes(body, p.edge_pins(), p)
    return pins(body, p.edge_pins(), p.wall_rise, p)


def floor(p):
    a, z = p.pitch/2 - 1.05, p.floor_rise
    slab = Solid.make_loft([
        footprint(a-.20, a-.20, 1.2, 0), footprint(a, a, 1.35, .30),
        footprint(a, a, 1.35, 1.50), footprint(a-.55, a-.55, 1.0, 2.05),
        footprint(a-.55, a-.55, 1.0, 3.0), footprint(a, a, 1.35, 3.55),
        footprint(a, a, 1.35, z),
    ], ruled=True)
    slab = single(slab.cut(*pave(0, 0, z, p)))
    return pins(holes(slab, p.cell_pins(), p), p.cell_pins(), z, p)


def roof(p):
    a = p.pitch / 2 - .8
    tiers = [(0, a-.45), (.6, a), (2.2, a), (2.9, a-.65), (4.0, a-.65)]
    lower, upper, z, courses = a - .65, 2.15, 4.0, 5
    for row in range(1, courses+1):
        width = lower + (upper-lower) * row/courses
        z += 5.4
        tiers.append((z, width))
        if row < courses:
            tiers.extend([(z+.65, width+.65), (z+1.0, width+.65)])
            z += 1.0
    tiers.append((z+.65, upper-.35))
    roof_body = Solid.make_loft([
        footprint(w, w, min(1.30, w*.19), height) for height, w in tiers
    ], ruled=True)
    return holes(roof_body, p.cell_pins(), p)


def build_parts(p):
    shell = masonry(p)
    return {"base": base(p), **{k: panel(p, k, shell) for k in ("wall", "window", "gate")},
            "floor": floor(p), "roof": roof(p)}


def gauges(p):
    width = 2*p.pin_x + 10.0
    def blank():
        return Solid.extrude(Face(footprint(width/2, 5.0, 1.0, 0)), (0, 0, p.floor_rise))
    pieces = {"fit-pin": pins(blank(), p.edge_pins(), p.floor_rise, p)}
    for count, gap in enumerate(GAUGE_GAPS, start=1):
        # Count the through-notches along the long side even after removing the part from the bed.
        notches = [box((i-(count-1)/2)*3.8-.7, -5.1, -.15, 1.4, 1.65, p.floor_rise+.3)
                   for i in range(count)]
        pieces[f"fit-{count}"] = holes(single(blank().cut(*notches)), p.edge_pins(), p, gap)
    return pieces


def place_wall(solid: Shape, edge, height, cell=(0, 0)):
    return Pos(cell[0]+edge["x"], cell[1]+edge["y"], height) * Rot(0, 0, edge["rz"]) * solid


def part_matrix(part, loc):
    """Column-major local placement for a printed accessory in the Three.js assembly."""
    transform = loc.wrapped.Transformation()
    matrix = [round(transform.Value(row, col), 9) if row < 4 else int(col == 4)
              for col in range(1, 5) for row in range(1, 5)]
    return {"part": part, "matrix": matrix}
