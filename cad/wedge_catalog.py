"""Export the printable all-wedge workshop kit and its CAD placement transforms."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from build123d import Pos, Solid, export_stl

from . import wedge_kit as k
from .check import check_mesh, overlap, require
from .model import PARTS, footprint, part_matrix, place_wall, single


WEB = k.seat.DEFAULT_DIR.parent / "wedge-kit"
PART_INFO = {
    **PARTS,
    "frame": ("收口墙框", "W04", "wall", "#d8b184"),
    "face": ("收口面板", "W05", "accessory", "#edcca6"),
    "wedge": ("通用摩擦楔", "K01", "accessory", "#ab5437"),
}


def courtyard(unit):
    footing = Solid.make_loft(
        [
            footprint(x, y, c, z)
            for x, y, c, z in ((73.4, 49.4, 3.3, 0), (74, 50, 4, 0.6), (74, 50, 4, 1.9))
        ],
        ruled=True,
    )
    cells = k.seat.P.cells()
    base = single(footing.fuse(*(Pos(c["x"], c["y"], 0) * unit for c in cells)))
    # The common bottom skin lies below the lowest V-seats and locating-eye pockets.
    for c in cells:
        p = Pos(c["x"], c["y"], 0)
        require(
            abs(overlap(base, p * unit) - unit.volume) < 0.02, "Missing cell on the common foundation"
        )
    return base


def catalogue(parts):
    p = k.seat.P
    catalog_parts = []
    for key, solid in parts.items():
        name, code, group, color = PART_INFO[key]
        catalog_parts.append(
            dict(
                id=key,
                name=name,
                code=code,
                group=group,
                color=color,
                stl=key + ".stl",
                size=[round(v, 2) for v in solid.bounding_box().size],
                volumeCm3=round(solid.volume / 1000, 3),
            )
        )
    return {
        "revision": "2-wedge-p48",
        "unit": "mm",
        "legacyDesignRevisions": ["1-p48-g0.25"],
        "fitUrl": "joint-trials/" + k.QUICK,
        "layout": {
            "pitch": p.pitch,
            "cells": p.cells(),
            "edges": p.edges(),
            "baseTop": k.seat.BASE_TOP,
            "wallRise": p.wall_rise,
            "floorRise": k.seat.DECK_TOP,
            "seatDepth": k.seat.ENGAGEMENT,
            "auxiliary": {
                "firstWall": [part_matrix("wedge", k.structure.datum(k.seat.ENGAGEMENT))],
                "cap": [
                    part_matrix("wedge", place_wall(k.structure.datum(k.seat.DECK_TOP), e, 0))
                    for e in k.EDGES
                ],
                "frame": [
                    part_matrix("face", k.FACE * k.FACE_PRINT.inverse()),
                    *(part_matrix("wedge", k.FACE * s) for s in k.FACE_LOCKS),
                ],
            },
        },
        "parts": catalog_parts,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=WEB)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    m = k.members()
    parts = {
        "base": courtyard(m["base"]),
        "wall": m["wall"],
        "window": m["window"],
        "gate": m["gate"],
        "frame": m["frame"],
        "floor": m["floor"],
        "roof": m["roof"],
        "face": k.FACE_PRINT * m["face"],
        "wedge": k.wedge(),
    }
    catalog = catalogue(parts)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.check:
        require(catalog == json.loads((args.out / "catalog.json").read_text()), "Stale wedge catalogue")
        for key, solid in parts.items():
            check_mesh(args.out / (key + ".stl"), solid)
        return
    with TemporaryDirectory(dir=args.out) as temp:
        path = Path(temp)
        for key, solid in parts.items():
            target = path / (key + ".stl")
            require(
                export_stl(solid, target, tolerance=0.035, angular_tolerance=0.16), f"STL failed: {key}"
            )
            check_mesh(target, solid)
        (path / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
        for file in sorted(path.iterdir(), key=lambda f: f.name == "catalog.json"):
            file.replace(args.out / file.name)
    print("Published nine printable parts and their assembly transforms.")


if __name__ == "__main__":
    main()
