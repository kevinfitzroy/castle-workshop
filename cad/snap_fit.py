"""Two directly mating castle coupons. Dimensions are in mm, with the sockets printed mouth-down."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from build123d import Axis, Face, Plane, Pos, Rot, Solid, Wire

from .check import overlap, require
from .model import Dimensions, box, footprint, pin_tool, single
from .open_seat import verify_plate, write_plate


OUT = Path(__file__).resolve().parents[1] / "joint-trials"
PEG_X = Dimensions().pin_x
BASE_H = 4.4

# Measurements of the 4 mm prototype. Both mating profiles use the same return ramp.
REFERENCE_R = 2.00
REFERENCE_BEAD = 0.12
RETURN = ((3.40, 0.0), (3.48, 0.012), (3.58, 0.043), (3.72, 0.092),
          (3.82, 0.114), (3.92, REFERENCE_BEAD), (4.08, REFERENCE_BEAD))
# The two cheeks move in X. Their outer arcs have radius r and centres at ±dx.
REFERENCE_STUD = ((0.0, REFERENCE_R, 0.0), *((z, REFERENCE_R, dx) for z, dx in RETURN),
        (4.24, 2.00, 0.105), (4.40, 1.99, 0.075), (4.64, 1.92, 0.035),
        (4.84, 1.78, 0.010), (5.04, 1.58, 0.0), (5.12, 1.48, 0.0))
REFERENCE_SOCKET = ((-0.10, 2.40), (0.0, 2.40), (0.40, REFERENCE_R),
                    *((z, REFERENCE_R + dx) for z, dx in RETURN),
                    (4.60, REFERENCE_R + REFERENCE_BEAD), (6.37, 0.35))


@dataclass(frozen=True)
class Fit:
    scale: float
    slot_width: float
    solid_foot: float  # height of the uncut circular root above the grip
    socket_height: float

    def profile(self, reference):
        return tuple(tuple(v * self.scale for v in level) for level in reference)

    @property
    def slot_radius(self):
        return self.slot_width / 2

    @property
    def slot_centre_z(self):
        return self.solid_foot + self.slot_radius


ORIGINAL = Fit(scale=1.0, slot_width=1.80, solid_foot=0.30, socket_height=7.8)
ENLARGED = Fit(scale=1.5, slot_width=1.50, solid_foot=0.60, socket_height=11.2)


@lru_cache
def stud(fit=ENLARGED):
    # Slipping each cheek inwards unwinds the offset without wedging the sides of a full ring.
    profile = fit.profile(REFERENCE_STUD)
    rings = [Wire.make_circle(r, Plane(origin=(dx, 0, z))) for z, r, dx in profile]
    bulged = Solid.make_loft(rings, ruled=True)
    span = (REFERENCE_R + REFERENCE_BEAD) * fit.scale + 1
    height = profile[-1][0]
    half = single(bulged.intersect(box(0, -span, -0.1, span, 2 * span, height + 1)))
    body = single(half.fuse(Rot(0, 0, 180) * half))
    # A U-shaped root joins the two cheeks. The slot stays open at the tip.
    axis = Plane(origin=(0, -span, fit.slot_centre_z), z_dir=(0, 1, 0))
    bottom = Solid.make_cylinder(fit.slot_radius, 2 * span, axis)
    slot = box(-fit.slot_radius, -span, fit.slot_centre_z, fit.slot_width, 2 * span, height)
    return single(body.cut(bottom, slot))


@lru_cache
def socket(fit=ENLARGED):
    profile = fit.profile(REFERENCE_SOCKET)
    outline = [(0, 0, profile[0][0]), *((r, 0, z) for z, r in profile), (0, 0, profile[-1][0])]
    return Solid.revolve(Face(Wire.make_polygon(outline)), 360, Axis.Z)


def grip(shift, height):
    # Opposed tabs let fingers grip both halves of the closed pair.
    sections = [(0.0, 0.32), (0.32, 0.0), (height - 0.32, 0.0), (height, 0.32)]
    return Pos(shift, 0, 0) * Solid.make_loft(
        [footprint(21 - c, 6.5 - c, 2.0, z) for z, c in sections], ruled=True
    )


def samples(fit=ENLARGED):
    lower = single(grip(-2.5, BASE_H).fuse(*(Pos(x, 0, BASE_H) * stud(fit) for x in (-PEG_X, PEG_X))))
    upper = single(grip(2.5, fit.socket_height).cut(*(Pos(x, 0, 0) * socket(fit) for x in (-PEG_X, PEG_X))))
    return lower, upper


def verify_fit(lower, upper, fit):
    head = stud(fit)
    s = fit.scale
    # Probe both cheeks and their matching bores on the straight shank and across the return ramp.
    for z, radius in fit.profile(((1.8, REFERENCE_R), *((z, REFERENCE_R + dx) for z, dx in RETURN))):
        for sign in (-1, 1):
            for dr, inside in ((-0.003, True), (0.003, False)):
                r = sign * (radius + dr)
                require(head.is_inside((r, 0, z)) == inside, "Stud width differs from nominal")
                for x in (-PEG_X, PEG_X):
                    require(upper.is_inside((x + r, 0, z)) != inside, "Wrong socket diameter")
                    require(lower.is_inside((x + r, 0, BASE_H + z)) == inside, "Wrong assembled stud")
    require(head.is_inside((0, 0, fit.solid_foot - 0.015))
            and not head.is_inside((0, 0, fit.solid_foot + 0.015)), "Slot root")
    require(abs(head.bounding_box().max.Z - REFERENCE_STUD[-1][0] * s) < 0.002, "Stud height")
    for z in (1.5 * s, 3.5 * s, 4.0 * s, 4.8 * s):
        for sign in (-1, 1):
            require(not head.is_inside((sign * (fit.slot_radius - 0.005), 0, z))
                    and head.is_inside((sign * (fit.slot_radius + 0.005), 0, z)), "Slot width")
    # Each section is a circular arc translated by dx. An inward movement of dx
    # puts the whole arc inside the throat. Ruled lofts interpolate between these rings.
    for z, radius, dx in fit.profile(REFERENCE_STUD):
        require(radius <= REFERENCE_R * s and 0 <= dx <= REFERENCE_BEAD * s, "Compressed section exceeds the throat")
        if dx:
            require(z > fit.slot_centre_z and fit.slot_width - 2 * dx > 0, "Cheeks bottom out in the slot")
    (taper_z, taper_r), (tip_z, tip_r) = fit.profile(REFERENCE_SOCKET)[-2:]
    require(fit.socket_height - tip_z > 1.4, "Thin roof over socket")
    require(abs(tip_z - taper_z - (taper_r - tip_r)) < 1e-8, "The blind end must close at 45 degrees")
    # A smooth control of the same diameter must reach the common bearing surface.
    control = pin_tool(Dimensions()).scale(s)
    smooth = single(grip(-2.5, BASE_H).fuse(*(Pos(x, 0, BASE_H) * control for x in (-PEG_X, PEG_X))))
    for lift in (0, 0.2, 0.6, 1.2, 2.5, 4.0, 5.3):
        require(overlap(smooth, Pos(0, 0, BASE_H + lift * s) * upper) < 2e-5, "Smooth control catches")
    require(overlap(lower, Pos(0, 0, BASE_H) * upper) < 2e-5, "Resting snap is prestressed")
    require(overlap(lower, Pos(0, 0, BASE_H + 5.2 * s) * upper) < 2e-5, "Tip cannot enter")
    for lift in (0.18, 0.6, 1.2, 2.5, 3.4):
        require(overlap(lower, Pos(0, 0, BASE_H + lift * s) * upper) > 0.001, "Missing detent")
    require(overlap(lower, Pos(0.65, 0, BASE_H) * upper) > 1.0, "Misalignment went undetected")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--original", action="store_true", help="Use the original 4 mm trial")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    fit = ORIGINAL if args.original else ENLARGED
    suffix = "" if args.original else "-6mm"
    lower, upper = samples(fit)
    shank = 2 * REFERENCE_R * fit.scale
    crest = 2 * (REFERENCE_R + REFERENCE_BEAD) * fit.scale
    male = f"male-D{shank:.2f}-head{crest:.2f}"
    female = f"socket-D{shank:.2f}-seat{crest:.2f}"
    jobs = {f"snap-fit{suffix}.3mf": [(male, lower, 90, 80), (female, upper, 90, 101)],
            f"snap-socket{suffix}.3mf": [(female, upper, 90, 90)]}
    args.out.mkdir(parents=True, exist_ok=True)
    verify_fit(lower, upper, fit)
    for filename, items in jobs.items():
        path = args.out / filename
        if not args.check:
            write_plate(path, items)
        verify_plate(path, items)
    print(f"Verified {shank:.2f} / {crest:.2f} mm pair, {fit.slot_width:.2f} mm slot, detent and both plates.")


if __name__ == "__main__":
    main()
