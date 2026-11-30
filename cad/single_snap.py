"""A short central PLA snap with a shallow oval anti-rotation seat. Lengths are in mm."""

from __future__ import annotations

import argparse
from functools import lru_cache
from math import copysign, cos, radians, sin
from pathlib import Path

from build123d import Axis, Edge, Plane, Pos, Rot, Solid, Wire

from .check import overlap, require
from .model import box, single
from .open_seat import verify_plate, write_plate
from .snap_fit import BASE_H, ENLARGED, OUT, grip


PAIR = "snap-single-short.3mf"
PLATE_H = 8.6
THROAT_R = 3.00
BEAD = 0.10
FOOT_X, FOOT_Y = 4.40, 3.00
FOOT_H = 0.60
LAND_GAP = 0.07
SLOT_R = ENLARGED.slot_radius
SLOT_START = ENLARGED.solid_foot
CREST_Z = 3.98

# The bulge is confined to the two faces which can move towards the slot.
# (z, ellipse X radius, ellipse Y radius, outward Y offset of each cheek).
# The two retaining faces look across the narrow grip, away from the ends used to peel.
RETURN = ((3.56, 0.0), (3.68, 0.023), (3.78, 0.055),
          (3.90, 0.090), (CREST_Z, BEAD), (4.12, BEAD))
SHANK = (
    (1.50, 3.52, 2.86, 0), (1.95, 3.08, 2.88, 0), (2.20, 2.82, 2.92, 0),
    (2.80, 2.65, 2.92, 0), (3.26, 2.63, 2.97, 0), (3.46, 2.62, THROAT_R, 0),
)
POST = (
    (0, FOOT_X, FOOT_Y, 0), (FOOT_H, FOOT_X, FOOT_Y, 0), *SHANK,
    *((z, 2.62, THROAT_R, dy) for z, dy in RETURN),
    (4.36, 2.58, 2.93, 0.060), (4.70, 2.33, 2.58, 0.035),
    (5.02, 2.06, 2.26, 0.008), (5.20, 1.84, 2.00, 0),
)
# A short oval land takes torque at the joint plane. Above it, the mouth flares
# towards the exit below a single circular detent. The blind end closes at 45°.
POCKET_TO_THROAT = (
    (-0.1, 4.72, 3.32), (0, 4.72, 3.32),
    (0.25, FOOT_X + LAND_GAP, FOOT_Y + LAND_GAP),
    (0.64, FOOT_X + LAND_GAP, FOOT_Y + LAND_GAP),
    (1.42, 3.89, 3.36), (2.00, 3.53, 3.32), (2.60, 3.32, 3.24),
    (2.98, 3.17, 3.14), (3.20, 3.07, 3.07), (3.34, THROAT_R, THROAT_R),
)
POCKET = (
    *POCKET_TO_THROAT,
    *((z, THROAT_R + dx, THROAT_R + dx) for z, dx in RETURN),
    (4.32, 3.10, 3.10), (7.00, 0.42, 0.42),
)
# Give the round head space to roll past the narrow sides of the oval on its way
# out. The ends of the oval still bear torque. This relief ends below the detent.
EXIT_RELIEF = ((-0.1, 3.72), (0, 3.72), (0.25, 3.47), (1.15, 3.47), (2.60, 3.20))


def ring(z, rx, ry, y=0):
    plane = Plane(origin=(0, y, z))
    if rx == ry:
        return Wire.make_circle(rx, plane)
    # Keep the seam on +X when the long axis changes between the foot and head.
    return Wire([Edge.make_ellipse(rx, ry, plane, start_angle=0, end_angle=360)])


def spring_envelope(profile, crest_z, squeeze=0.0):
    """Fill the slit and prescribe inward travel at the crest for a geometric fit check."""
    rings = []
    for z, rx, ry, dy in profile:
        t = min(1.0, max(0.0, (z - SLOT_START) / (crest_z - SLOT_START)))
        inward = squeeze * t * t * (3 - t) / 2
        rings.append(ring(z, rx, ry, dy - inward))
    full = Solid.make_loft(rings, ruled=True)
    cheek = single(full.intersect(box(-5.0, 0, -0.1, 10.0, 5.0, 5.6)))
    return single(cheek.fuse(Rot(0, 0, 180) * cheek))


@lru_cache
def post_envelope(squeeze=0.0):
    return spring_envelope(POST, CREST_Z, squeeze)


def slit_post(envelope):
    z = SLOT_START + SLOT_R
    axis = Plane(origin=(-5, 0, z), z_dir=(1, 0, 0))
    round_end = Solid.make_cylinder(SLOT_R, 10, axis)
    slit = box(-5, -SLOT_R, z, 10, 2 * SLOT_R, envelope.bounding_box().max.Z)
    return single(envelope.cut(round_end, slit))


@lru_cache
def post():
    return slit_post(post_envelope())


def relieved_bore(profile, relief):
    cavity = Solid.make_loft([ring(*row) for row in profile], ruled=True)
    exit_clearance = Solid.make_loft([ring(z, r, r) for z, r in relief], ruled=True)
    return single(cavity.fuse(exit_clearance))


@lru_cache
def bore():
    return relieved_bore(POCKET, EXIT_RELIEF)


def samples():
    lower = single(grip(-2.5, BASE_H).fuse(Pos(0, 0, BASE_H) * post()))
    upper = single(grip(2.5, PLATE_H).cut(bore()))
    return lower, upper


def verify_dimensions(lower, upper):
    peg = post()
    for z, radius in ((3.56, THROAT_R), (4.02, THROAT_R + BEAD)):
        for sign in (-1, 1):
            for delta, inside in ((-0.004, True), (0.004, False)):
                y = sign * (radius + delta)
                require(peg.is_inside((0, y, z)) == inside, "Wrong stud width at the detent")
                require(upper.is_inside((0, y, z)) != inside, "Mismatched throat or detent pocket")
    for z in (1.6, 3.0, 4.5):
        for sign in (-1, 1):
            require(not peg.is_inside((0, sign * (SLOT_R - 0.008), z))
                    and peg.is_inside((0, sign * (SLOT_R + 0.008), z)), "Slot width changed")
    require(peg.is_inside((0, 0, SLOT_START - 0.02))
            and not peg.is_inside((0, 0, SLOT_START + 0.02)), "Slot root height")
    require(abs(peg.bounding_box().max.Z - 5.20) < 0.002, "Exposed stud height")
    require(not upper.is_inside((0, 0, 6.98)) and upper.is_inside((0, 0, 7.02)), "Blind depth")
    require(PLATE_H - POCKET[-1][0] >= 1.5, "Thin roof over the socket")
    require(abs((POCKET[-1][0] - POCKET[-2][0]) - (POCKET[-2][1] - POCKET[-1][1])) < 1e-8,
            "The socket roof must close at 45 degrees")
    # One connected root and one connected void, both centred in their grips.
    root = lower.intersect(box(-24, -8, BASE_H + 0.30, 48, 16, 0.15))
    require(len(root.solids()) == 1, "Expected one central post")
    bounds = root.bounding_box()
    require(abs(bounds.min.X + FOOT_X) < 0.002 and abs(bounds.max.X - FOOT_X) < 0.002
            and abs(bounds.min.Y + FOOT_Y) < 0.002 and abs(bounds.max.Y - FOOT_Y) < 0.002,
            "Wrong keyed footprint")
    require(len(grip(2.5, PLATE_H).cut(upper).solids()) == 1, "Expected one central socket")


def verify_release(lower, upper):
    # Express both pieces relative to their common bearing plane.
    male = Pos(0, 0, -BASE_H) * lower
    pad = Pos(0, 0, -BASE_H) * grip(-2.5, BASE_H)
    tolerance = 2e-5
    for yaw in (0, 180):
        require(overlap(male, Rot(0, 0, yaw) * upper) < tolerance, "Parts cannot seat")
    foot = post().intersect(box(-5, -5, 0.28, 10, 10, 0.30))
    for sign in (-1, 1):
        require(overlap(foot, Rot(0, 0, sign * 8) * upper) > 0.02, "Foot cannot arrest rotation")
        require(overlap(male, Pos(0, 0, 1.3) * Rot(0, 0, sign * 10) * upper) < tolerance,
                "Key still catches after the stud is unlocked")
    require(overlap(male, Pos(0, 0, 0.50) * upper) > 0.02, "No retaining shoulder")
    require(overlap(male, Pos(0, 0, 1.3) * upper) < tolerance, "Straight withdrawal catches")
    for lift in (0.1, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3):
        require(overlap(post_envelope(BEAD), Pos(0, 0, lift) * upper) < tolerance,
                "The nominal inward motion does not clear the throat")

    # Prescribed envelopes keep the root fixed and include the material on both
    # sides of the slot. They check permitted motion, not stresses or hand force.
    for skew, inward in ((0, 0.13), (25, 0.18)):
        witness = single(pad.fuse(post_envelope(inward)))
        for end in (-1, 1):
            azimuth = radians(skew)
            nx, ny = end * cos(azimuth), sin(azimuth)
            pivot = (copysign(18.5, nx), 6.5 if ny else 0, 0)
            axis = Axis(pivot, (-ny, nx, 0))
            for angle in (0.25, 0.75, 1.25, 1.75, 2.25, 2.75, 3.25, 3.75,
                          4, 5, 7, 9, 10, 11, 12, 13, 15, 18, 20):
                # Beyond the shoulder, the head must stay clear even fully relaxed.
                test_piece = witness if angle < 4 else male
                require(overlap(test_piece, upper.rotate(axis, angle)) < tolerance,
                        f"End {end}, obliquity {skew}°, lift angle {angle}°: obstructed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    lower, upper = samples()
    verify_dimensions(lower, upper)
    verify_release(lower, upper)
    pieces = [("Single-oval-foot-post", lower, 90, 80), ("Short-keyed-socket", upper, 90, 101)]
    path = args.out / PAIR
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
        write_plate(path, pieces)
    verify_plate(path, pieces)
    print("Verified one short post, keyed seat, detent, two-ended rocking paths and printable 3MF.")


if __name__ == "__main__":
    main()
