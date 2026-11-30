"""Upright, one-piece toy guards for the castle's rectangular single snap (mm)."""

from functools import lru_cache
from math import cos, pi, sin

from build123d import Pos, Rot, Solid, Wire

from . import rect_snap
from .model import facade_prism, footprint, single


PART_INFO = {
    "guard-sword": ("持剑守卫", "G01", "figure", "#6489a0"),
    "guard-shield": ("持盾守卫", "G02", "figure", "#729181"),
    "guard-rider": ("骑马守卫", "G03", "figure", "#ba805e"),
}


def sculpt(*stations, sides=14):
    """Faceted horizontal sections (height, center X/Y, radii X/Y)."""
    rings = []
    for z, x, y, rx, ry in stations:
        rings.append(
            Wire.make_polygon(
                [
                    (x + rx * cos(2 * pi * i / sides), y + ry * sin(2 * pi * i / sides), z)
                    for i in range(sides)
                ]
            )
        )
    return Solid.make_loft(rings, ruled=True)


def oval(x, y, *sections):
    return sculpt(*[(z, x, y, rx, ry) for z, rx, ry in sections])


def plinth(half_length):
    # The same uninterrupted 8.35 mm boss protects the blind socket under all three toys.
    wires = [
        footprint(half_length - inset, 4.95 - inset, clip, z)
        for z, inset, clip in (
            (0, 0.28, 2.9),
            (0.38, 0, 3.15),
            (1.20, 0, 3.15),
            (1.70, 0.52, 2.95),
            (6.95, 0.52, 2.95),
            (7.48, 0, 3.15),
            (8.02, 0, 3.15),
            (8.35, 0.34, 2.95),
        )
    ]
    return single(Solid.make_loft(wires, ruled=True).cut(rect_snap.socket_tool()))


@lru_cache
def helm():
    # Local front is -Y. The cut visor slits have a solid backing and a central nasal.
    bowl = oval(
        0,
        0,
        (0, 1.60, 1.55),
        (0.70, 2.70, 2.35),
        (2.15, 3.42, 2.82),
        (5.35, 3.54, 2.94),
        (6.12, 3.90, 3.18),
        (6.72, 3.82, 3.12),
        (8.05, 2.75, 2.35),
        (9.23, 0.62, 0.72),
        (9.36, 0.40, 0.48),
    )
    visor = sculpt(
        (0.62, 0, -0.92, 0.92, 1.04),
        (1.42, 0, -1.30, 2.38, 1.52),
        (3.35, 0, -1.55, 3.32, 1.84),
        (5.22, 0, -1.52, 3.45, 1.90),
        (5.70, 0, -1.30, 3.20, 1.55),
    )
    metal = single(bowl.fuse(visor))
    slits = []
    for side in (-1, 1):
        slit = [(side * x, z) for x, z in ((0.46, 3.80), (2.78, 4.23), (2.78, 5.18), (0.46, 4.91))]
        slits.append(facade_prism(slit, -4.0, 2.18))
    return single(metal.cut(*slits))


def gauntlet(x, y, z):
    inward = -1 if x > 0 else 1
    return Pos(x, y, z) * sculpt(
        (-1.38, inward * 0.94, 0.46, 0.53, 0.56),
        (-0.52, inward * 0.35, 0.20, 0.73, 0.71),
        (0, 0, 0, 0.88, 0.83),
        (0.60, 0, 0, 1.48, 1.28),
        (2.0, 0, 0, 1.48, 1.33),
        (2.64, 0, 0, 0.99, 0.93),
    )


def infantry(shield):
    cx = 1.05 if shield else -0.95
    body = []
    for side in (-1, 1):
        x = 2.0 * side
        body.append(
            sculpt(
                (8.14, x, -0.42, 1.72, 2.14),
                (9.18, x, -0.64, 1.87, 2.43),
                (10.38, x, -0.10, 1.61, 1.77),
                (12.38, x, 0.14, 1.30, 1.36),
                (14.02, x, -0.08, 1.73, 1.67),
                (15.85, x * 0.89, 0.10, 1.65, 1.61),
            )
        )
    body.append(
        sculpt(
            (11.72, -1.71, 0.12, 1.00, 1.05),
            (12.45, -1.14, 0.08, 1.52, 1.33),
            (13.10, -0.55, 0.05, 2.16, 1.56),
            (13.83, -0.09, 0.09, 3.15, 1.93),
            (15.40, 0, 0.13, 3.52, 2.11),
        )
    )
    body.append(
        oval(
            0,
            0.18,
            (13.48, 3.66, 1.84),
            (14.55, 4.10, 2.48),
            (15.24, 4.12, 2.54),
            (17.74, 3.24, 2.11),
            (19.55, 3.27, 2.15),
            (22.24, 4.15, 2.64),
            (23.46, 4.12, 2.64),
            (24.82, 2.47, 1.89),
            (26.02, 1.67, 1.53),
        )
    )
    # The front tabard, belt and collar read as separate layers even in one filament.
    body.append(
        sculpt(
            (13.12, -0.23, -0.96, 0.70, 0.49),
            (13.95, 0, -1.38, 1.44, 0.81),
            (16.04, 0, -1.49, 1.57, 0.98),
            (18.54, 0, -1.52, 1.30, 0.93),
        )
    )
    body.append(
        oval(0, 0.10, (17.35, 3.26, 2.18), (17.77, 3.62, 2.44), (18.62, 3.60, 2.45), (18.83, 3.33, 2.20))
    )
    body.append(
        oval(0, 0.02, (23.82, 2.54, 1.95), (24.50, 3.07, 2.36), (24.96, 3.02, 2.35), (25.49, 2.20, 1.81))
    )
    for side in (-1, 1):
        active = side == (-1 if shield else 1)
        # A bent forearm is supported up from the hip. The shoulder and gauntlet
        # then provide a second connection to the raised equipment.
        hand_z = 19.20 if active else 16.74
        hand_x = (5.20 if active else 4.06) * side
        body.append(
            sculpt(
                (16.98, side * 3.06, 0.06, 0.85, 0.92),
                (18.40, side * 4.0, -0.14, 1.38, 1.47),
                (20.16, side * 4.48, -0.32, 1.42, 1.50),
                (22.62, side * 4.00, 0.06, 1.58, 1.61),
            )
        )
        body.append(gauntlet(hand_x, -1.15 if active else -0.47, hand_z))
        body.append(
            sculpt(
                (20.96, side * 3.68, 0.20, 1.70, 1.61),
                (21.80, side * 3.83, 0.17, 2.20, 2.02),
                (22.61, side * 3.91, 0.16, 2.15, 2.07),
                (23.86, side * 3.62, 0.18, 1.72, 1.66),
                (24.47, side * 3.32, 0.17, 0.92, 0.97),
            )
        )
    body.append(Pos(0, -0.05, 24.55) * helm())
    features = shield_gear() if shield else sword_gear()
    body.extend(features)
    return single(plinth(8.18).fuse(*[Pos(cx, 0, 0) * item for item in body]))


def sword_gear():
    # A flattened, ridged blade with a blunt tip, upswept crossguard and a
    # round grip. The inner quillon also meets the pauldron.
    x, y = 5.30, -1.16
    grip = oval(x, y, (19.30, 0.76, 0.79), (19.92, 1.08, 1.00), (20.39, 0.83, 0.83), (22.90, 0.83, 0.83))
    guard = facade_prism(
        [
            (x + dx, z)
            for dx, z in (
                (-3.13, 23.58),
                (-2.79, 23.22),
                (-1.16, 22.14),
                (-0.72, 21.99),
                (0.72, 21.99),
                (1.16, 22.14),
                (2.79, 23.22),
                (3.13, 23.58),
                (3.00, 24.16),
                (2.58, 24.22),
                (1.10, 23.54),
                (-1.10, 23.54),
                (-2.58, 24.22),
                (-3.00, 24.16),
            )
        ],
        y - 0.88,
        1.76,
    )
    wires = []
    for z, dx, w, d in (
        (22.96, 0, 1.04, 0.86),
        (24.22, 0.17, 1.79, 0.96),
        (29.55, 0.84, 1.62, 0.90),
        (32.08, 1.13, 1.28, 0.80),
        (34.60, 1.36, 0.43, 0.50),
        (34.74, 1.36, 0.34, 0.44),
    ):
        wires.append(
            Wire.make_polygon(
                [
                    (x + dx + a * w, y + b * d, z)
                    for a, b in (
                        (-1, -0.25),
                        (-0.12, -1),
                        (0.12, -1),
                        (1, -0.25),
                        (1, 0.25),
                        (0.12, 1),
                        (-0.12, 1),
                        (-1, 0.25),
                    )
                ]
            )
        )
    blade = Solid.make_loft(wires, ruled=True)
    return [grip, guard, blade]


def shield_gear():
    # A heater shield with a raised border and a chevron; the pointed end
    # rests on the plinth and grows upward into the gauntlet.
    x = -4.37
    border = sculpt(
        (8.20, x + 0.58, -1.77, 0.48, 0.51),
        (10.06, x + 0.22, -2.15, 1.82, 0.84),
        (13.45, x, -2.55, 4.12, 1.13),
        (18.96, x, -2.58, 4.28, 1.28),
        (21.30, x, -2.38, 4.24, 1.22),
        (22.04, x, -2.27, 3.53, 1.04),
    )
    field = sculpt(
        (9.96, x + 0.20, -2.66, 0.50, 0.53),
        (11.55, x, -2.95, 1.64, 0.80),
        (14.12, x, -3.06, 3.43, 1.02),
        (19.95, x, -3.05, 3.52, 1.04),
        (21.02, x, -2.90, 3.20, 0.95),
    )
    chevron = facade_prism(
        [
            (x - 2.32, 14.84),
            (x, 16.63),
            (x + 2.32, 14.84),
            (x + 2.32, 16.13),
            (x, 17.94),
            (x - 2.32, 16.13),
        ],
        -4.27,
        1.10,
    )
    return [border, field, chevron]


def cavalry():
    parts = [plinth(12.35)]
    # Four individually grounded hooves and a sloping belly avoid a flat bridge
    # between the horse's legs. Local +X is the horse's nose.
    for x in (-5.25, 5.0):
        for side in (-1, 1):
            y = side * 1.73
            dx = -0.77 if (x < 0) == (side < 0) else 0.74
            parts.append(
                sculpt(
                    (8.12, x + dx, y, 1.49, 1.17),
                    (9.15, x + dx, y, 1.58, 1.22),
                    (10.28, x + dx + 0.10, y, 1.13, 0.98),
                    (12.52, x - 0.14, y, 1.10, 0.99),
                    (14.49, x - 0.42, y, 1.45, 1.25),
                    (16.05, x, y * 0.94, 1.70, 1.38),
                    (18.95, x * 0.92, y * 0.80, 2.12, 1.59),
                )
            )
    for side in (-1, 1):
        parts.append(
            sculpt(
                (13.95, -5.50, side * 1.70, 1.19, 0.96),
                (15.48, -4.94, side * 1.32, 1.94, 1.21),
                (16.78, -4.40, side * 1.07, 2.59, 1.44),
                (18.10, -3.82, side * 0.88, 3.20, 1.62),
                (19.25, -3.28, side * 0.83, 3.77, 1.83),
                (20.28, -3.23, side * 0.78, 3.55, 1.74),
            )
        )
        parts.append(
            sculpt(
                (13.95, 4.58, side * 1.70, 1.18, 0.98),
                (15.48, 4.32, side * 1.35, 1.74, 1.20),
                (16.78, 3.87, side * 1.10, 2.36, 1.44),
                (18.10, 3.42, side * 0.90, 3.12, 1.63),
                (19.25, 2.94, side * 0.80, 3.66, 1.81),
                (20.28, 2.86, side * 0.76, 3.56, 1.71),
            )
        )
    parts.append(
        sculpt(
            (18.40, -0.28, 0, 5.20, 1.05),
            (19.35, -0.25, 0, 6.68, 2.12),
            (20.62, -0.28, 0, 7.03, 3.16),
            (20.93, -0.36, 0, 7.08, 3.20),
            (22.47, -0.85, 0, 5.88, 2.87),
            (23.16, -0.93, 0, 4.32, 2.12),
        )
    )
    # The tail curls back into the plinth so it can be lifted with the horse.
    parts.append(
        sculpt(
            (8.22, -9.81, 0.38, 0.59, 0.53),
            (9.63, -10.18, 0.30, 1.22, 0.97),
            (12.81, -10.18, 0.34, 1.53, 1.01),
            (16.32, -9.33, 0.36, 1.72, 1.28),
            (19.66, -7.83, 0.26, 1.95, 1.47),
            (21.12, -6.60, 0.20, 1.52, 1.42),
        )
    )
    parts.append(
        sculpt(
            (17.61, 3.84, 0, 2.34, 2.04),
            (20.14, 4.71, 0, 2.91, 2.55),
            (22.90, 5.44, 0, 2.51, 2.05),
            (25.96, 6.73, 0, 2.15, 1.64),
            (27.31, 7.57, 0, 1.79, 1.44),
        )
    )
    muzzle = sculpt(
        (23.99, 7.50, 0, 1.02, 0.91),
        (24.93, 8.80, 0, 2.12, 1.42),
        (26.14, 9.57, 0, 2.95, 1.64),
        (27.03, 9.66, 0, 3.03, 1.57),
        (28.64, 8.31, 0, 2.47, 1.58),
        (29.52, 7.77, 0, 1.44, 1.18),
    )
    eye_cuts = [Pos(8.64, y, 27.71) * Solid.make_sphere(0.55) for y in (-1.56, 1.56)]
    parts.append(single(muzzle.cut(*eye_cuts)))
    for side in (-1, 1):
        parts.append(
            sculpt(
                (28.47, 7.44, side * 0.67, 0.95, 0.65),
                (29.60, 7.45, side * 0.85, 0.94, 0.61),
                (31.12, 7.56, side * 1.09, 0.61, 0.44),
                (31.62, 7.68, side * 1.12, 0.33, 0.34),
            )
        )
    parts.append(
        sculpt(
            (21.01, 3.28, 0, 1.28, 1.55),
            (23.92, 4.15, 0, 1.29, 1.56),
            (27.55, 5.67, 0, 1.32, 1.25),
            (29.24, 7.12, 0, 1.05, 0.87),
        )
    )
    # The blanket and the rider's boots wrap the flanks. Their lower ends
    # touch the barrel rather than starting in midair.
    for side in (-1, 1):
        parts.append(
            sculpt(
                (18.0, -3.15, side * 1.73, 1.38, 0.48),
                (19.1, -2.55, side * 2.20, 2.54, 0.72),
                (21.38, -1.16, side * 2.46, 3.86, 0.93),
                (23.30, -1.31, side * 1.55, 3.00, 1.20),
            )
        )
        parts.append(
            sculpt(
                (19.32, -0.46, side * 1.65, 0.98, 0.57),
                (20.15, -0.03, side * 2.45, 1.50, 0.87),
                (20.93, 0.18, side * 3.25, 1.60, 1.0),
                (21.60, -0.20, side * 3.31, 1.16, 0.96),
                (22.45, -0.16, side * 2.83, 1.31, 1.05),
                (24.23, -1.18, side * 1.65, 1.80, 1.20),
            )
        )
        # The reins run up from the neck to the gloves with a second contact
        # at the hand. The cheek strap continues up the side of the bridle.
        parts.append(
            sculpt(
                (22.30, 4.87, side * 1.73, 0.62, 0.48),
                (23.58, 4.43, side * 1.84, 0.67, 0.50),
                (24.63, 3.79, side * 2.07, 0.72, 0.54),
                (25.75, 3.16, side * 2.20, 0.88, 0.55),
                (26.48, 2.65, side * 2.14, 0.90, 0.55),
            )
        )
        parts.append(
            sculpt(
                (22.15, 5.60, side * 1.57, 0.60, 0.52),
                (24.60, 6.57, side * 1.42, 0.75, 0.50),
                (26.26, 7.68, side * 1.38, 0.72, 0.48),
                (27.00, 8.47, side * 1.35, 0.72, 0.48),
            )
        )
    parts.append(
        oval(
            -1.47,
            0,
            (22.17, 2.37, 2.37),
            (23.28, 2.89, 2.72),
            (24.09, 2.66, 2.55),
            (25.46, 2.00, 2.35),
            (28.56, 2.24, 3.06),
            (29.44, 1.97, 2.71),
            (30.57, 1.54, 1.78),
        )
    )
    parts.append(
        oval(
            -1.45, 0, (24.29, 2.39, 2.45), (24.72, 2.58, 2.61), (25.38, 2.44, 2.59), (25.63, 2.11, 2.37)
        )
    )
    for side in (-1, 1):
        parts.append(
            sculpt(
                (24.24, 0.33, side * 1.81, 1.05, 0.79),
                (25.63, 1.35, side * 2.05, 1.40, 0.96),
                (26.55, 1.08, side * 2.12, 2.10, 1.10),
                (27.89, -0.12, side * 2.35, 1.61, 1.17),
                (29.00, -1.09, side * 2.15, 1.29, 1.09),
                (29.47, -1.40, side * 1.99, 0.84, 0.77),
            )
        )
    parts.append(Pos(-1.70, 0, 29.50) * Rot(0, 0, 73) * helm())
    return single(parts[0].fuse(*parts[1:]))


@lru_cache
def figure(part_id):
    if part_id == "guard-rider":
        return cavalry()
    if part_id in ("guard-shield", "guard-sword"):
        return infantry(part_id == "guard-shield")
    raise KeyError(part_id)
