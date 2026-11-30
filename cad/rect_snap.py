"""Short split-stud coupons with a rounded rectangular key and two retention shoulders (mm)."""

from __future__ import annotations

import argparse
from functools import lru_cache
from math import copysign, cos, radians, sin
from pathlib import Path
from tempfile import TemporaryDirectory

from build123d import Axis, Face, Pos, RectangleRounded, Rot, Solid, Wire

from . import single_snap as oval
from .check import overlap, require
from .model import box, single
from .open_seat import verify_plate, write_plate
from .snap_fit import BASE_H, OUT, grip


PLATE = "snap-rect-fit.3mf"
BEADS = (0.16, 0.20)
THROAT = oval.THROAT_R
FOOT_X, FOOT_Y, CORNER_R, SIDE_GAP = 4.40, 3.00, 1.00, 0.10
LAND = (FOOT_X, FOOT_Y, CORNER_R)
SOCKET_LAND = tuple(v + SIDE_GAP for v in LAND)
# (z, half length, half width, corner radius). Both keys fade into the round
# spring and cavity above the mating plane, so the straight sides release early.
POST_KEY = ((0, *LAND), (0.60, *LAND), (2.30, 2.62, 2.22, 1.55), (2.55, 2.30, 1.85, 1.50))
SOCKET_KEY = ((-0.10, 4.76, 3.36, 1.36), (0, 4.76, 3.36, 1.36),
              (0.26, *SOCKET_LAND), (0.64, *SOCKET_LAND),
              (2.48, 2.95, 2.55, 1.75), (2.72, 2.74, 2.35, 1.72))
EXIT_RELIEF = ((-0.10, 3.86), (0, 3.86), (0.26, 3.60), (1.15, 3.60),
               (2.00, 3.46), (2.65, 3.33), (2.90, 3.22), (3.20, 3.06))
CREST_Z = 4.01
ROOF_START = 4.42
DEPTH = 7.00


def shoulder(bead):
    # Both posts share the initial contact flank; only the last part of the shoulder differs.
    return ((3.56, 0), (3.62, 0.012), (3.70, 0.050), (3.78, 0.102), (3.86, 0.148),
            (3.90, min(bead, 0.170)), (3.96, min(bead, 0.193)), (CREST_Z, bead), (4.30, bead))


def stud_profile(bead):
    return ((0, 4.30, 2.90, 0), (0.60, 4.30, 2.90, 0), *oval.SHANK,
            *((z, 2.62, THROAT, offset) for z, offset in shoulder(bead)),
            (4.42, 2.58, 2.995, 0.80 * bead), (4.60, 2.45, 2.86, 0.55 * bead),
            (4.88, 2.22, 2.63, 0.25 * bead), (5.08, 1.98, 2.34, 0.10 * bead), (5.20, 1.84, 2, 0))


BELLY = THROAT + max(BEADS)
ROOF_TIP = BELLY - (DEPTH - ROOF_START)
BORE = (*oval.POCKET_TO_THROAT, *((z, THROAT + d, THROAT + d) for z, d in shoulder(max(BEADS))),
        (ROOF_START, BELLY, BELLY), (DEPTH, ROOF_TIP, ROOF_TIP))


@lru_cache
def key(stations):
    wires = [Pos(0, 0, z) * RectangleRounded(2 * x, 2 * y, r).wire() for z, x, y, r in stations]
    return Solid.make_loft(wires, ruled=True)


@lru_cache
def envelope(bead, squeeze=0.0):
    first_crest = next(z for z, d in shoulder(bead) if d == bead)
    spring = oval.spring_envelope(stud_profile(bead), first_crest, squeeze)
    return single(spring.fuse(key(POST_KEY)))


@lru_cache
def stud(bead):
    return oval.slit_post(envelope(bead))


def marked_grip(bead):
    # V notches in the exposed finger tab remain readable when the pieces are seated.
    pad = grip(-2.5, BASE_H)
    for y in ((0,) if bead == BEADS[0] else (-2.0, 2.0)):
        face = Face(Wire.make_polygon([(-24.1, y - 1.5, 0), (-21.9, y, 0), (-24.1, y + 1.5, 0)]))
        pad = single(pad.cut(Solid.extrude(face, (0, 0, BASE_H))))
    return pad


@lru_cache
def lower(bead):
    return single(marked_grip(bead).fuse(Pos(0, 0, BASE_H) * stud(bead)))


@lru_cache
def socket_tool():
    return single(oval.relieved_bore(BORE, EXIT_RELIEF).fuse(key(SOCKET_KEY)))


@lru_cache
def socket():
    return single(grip(2.5, oval.PLATE_H).cut(socket_tool()))


def verify_fit():
    female = socket()
    require(not female.is_inside((0, 0, DEPTH - 0.01)) and female.is_inside((0, 0, DEPTH + 0.01)),
            "Incorrect blind depth")
    require(len(grip(2.5, oval.PLATE_H).cut(female).solids()) == 1, "Expected one connected pocket")
    for z, radius in ((3.46, THROAT), (4.20, BELLY)):
        require(not female.is_inside((0, radius - 0.004, z)) and female.is_inside((0, radius + 0.004, z)),
                "Incorrect bore width")
    for bead in BEADS:
        peg = stud(bead)
        grip_z = BASE_H / 2
        require(lower(bead).is_inside((-22.65, 0, grip_z)) == (bead == BEADS[1])
                and lower(bead).is_inside((-22.65, 2, grip_z)) == (bead == BEADS[0]),
                "Notch count does not identify the printed post")
        root = peg.intersect(box(-5, -4, 0.28, 10, 8, 0.30))
        require(len(root.solids()) == 1 and peg.is_inside((3.4, 2.98, 0.4))
                and not peg.is_inside((4.35, 2.95, 0.4)), "Expected a solid, corner-rounded key")
        require(peg.is_inside((0, 0, oval.SLOT_START - 0.015))
                and not peg.is_inside((0, 0, oval.SLOT_START + 0.015)), "Incorrect U-slot root")
        for z, radius in ((3.46, THROAT), (4.20, THROAT + bead)):
            for sign in (-1, 1):
                require(peg.is_inside((0, sign * (radius - 0.004), z))
                        and not peg.is_inside((0, sign * (radius + 0.004), z)), "Incorrect shoulder width")
                require(not peg.is_inside((0, sign * (oval.SLOT_R - 0.004), z))
                        and peg.is_inside((0, sign * (oval.SLOT_R + 0.004), z)), "Incorrect slit width")
        require(abs(peg.bounding_box().max.Z - 5.20) < 0.002, "Incorrect stud height")
        male = Pos(0, 0, -BASE_H) * lower(bead)
        tol = 2e-5
        for yaw in (0, 180, -1.7, 1.7):
            require(overlap(male, Rot(0, 0, yaw) * female) < tol, f"Seated yaw {yaw} obstructed")
        for sign in (-1, 1):
            require(overlap(root, Rot(0, 0, sign * 1.8) * female) > tol, "Key does not stop yaw")
            require(overlap(male, Pos(0, 0, 1.6) * Rot(0, 0, sign * 10) * female) < tol,
                    "Key stays engaged after release")
        require(overlap(male, Pos(0, 0, 0.50) * female) > 0.02, "No axial detent")
        bent = envelope(bead, bead)
        for lift in (0.15, 0.30, 0.50, 0.70, 0.90, 1.10, 1.30, 1.60):
            require(overlap(bent, Pos(0, 0, lift) * female) < tol, f"Axial withdrawal blocked at {lift}")
        for skew, allowance in ((0, 0.055), (25, 0.11)):
            witness = single((Pos(0, 0, -BASE_H) * marked_grip(bead)).fuse(envelope(bead, bead + allowance)))
            for end in (-1, 1):
                nx, ny = end * cos(radians(skew)), sin(radians(skew))
                axis = Axis((copysign(18.5, nx), 6.5 if ny else 0, 0), (-ny, nx, 0))
                for angle in (0.5, 1.5, 2.5, 3.5, 4.5, 5, 5.5, 6, 6.5, 7, 8, 9, 11, 13, 15, 18, 20):
                    moving = witness if angle < 5.5 else male
                    require(overlap(moving, female.rotate(axis, angle)) < tol,
                            f"{bead} shoulder, end {end}, skew {skew}, lift {angle}: obstructed")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=OUT)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    verify_fit()
    parts = [("1-notch-rect-post-016", lower(BEADS[0]), 90, 70),
             ("2-notch-rect-post-020", lower(BEADS[1]), 90, 91), ("Common-rect-socket", socket(), 90, 112)]
    if args.check:
        verify_plate(args.out / PLATE, parts)
    else:
        args.out.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.out) as scratch:
            plate = Path(scratch) / PLATE
            write_plate(plate, parts)
            verify_plate(plate, parts)
            plate.replace(args.out / PLATE)
    print("Verified both shoulders, rectangular stop, axial and two-ended peel paths, and all three closed meshes.")


if __name__ == "__main__":
    main()
