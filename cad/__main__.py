"""Generate the CAD-derived print files and the matching web catalogue."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from build123d import Mesher, Pos, Unit, export_stl

from .check import check_assembly, check_gauge_plate, check_interfaces, check_mesh
from .model import Dimensions, GAUGE_GAPS, PARTS, build_parts, gauges

DEFAULT_DIR = Path(__file__).resolve().parents[1] / "kit"


def catalog(p, parts):
    items = []
    for key, solid in parts.items():
        name, code, group, color = PARTS[key]
        items.append({
            "id": key, "name": name, "code": code, "group": group,
            "color": color, "stl": f"{key}.stl", "size": [round(v, 2) for v in solid.bounding_box().size],
            "volumeCm3": round(solid.volume / 1000, 3),
        })
    coupons = [{"id": "fit-pin", "name": "双柱试片", "stl": "fit-pin.stl"}]
    for n, gap in enumerate(GAUGE_GAPS, 1):
        coupons.append({
            "id": f"fit-{n}", "name": f"{n} 刻痕 · 单边 {gap:.2f} mm",
            "stl": f"fit-{n}.stl", "radialClearance": gap, "notches": n,
        })
    return {
        "revision": f"1-p{p.pitch:g}-g{p.clearance:g}", "unit": "mm",
        "layout": {
            "pitch": p.pitch, "cells": p.cells(), "edges": p.edges(), "baseTop": p.base_top,
            "wallRise": p.wall_rise, "floorRise": p.floor_rise,
            "wallPins": p.edge_pins(), "cellPins": p.cell_pins(), "pegHeight": p.peg_height,
            "pegDiameter": p.peg_diameter, "socketDepth": p.socket_depth,
            "radialClearance": p.clearance,
        },
        "parts": items, "coupons": coupons, "fitSet": "fit-check.3mf",
    }


def write_gauge_plate(folder, samples):
    # Centre the four bodies on a 180 mm bed, clear of the X1C's front-left exclusion area.
    mesher = Mesher(unit=Unit.MM)
    for index, (key, part) in enumerate(samples.items()):
        placed = Pos(90, 90 + (index - (len(samples)-1)/2) * 14, 0) * part
        placed.label = key
        mesher.add_shape(placed, part_number=key)
    mesher.write(str(folder / "fit-check.3mf"))


def verify(folder, parts, samples, p):
    for key, solid in {**parts, **samples}.items():
        faces = check_mesh(folder / f"{key}.stl", solid)
        print(f"  {key:9s}  {solid.volume/1000:7.3f} cm³  {faces:5d} triangles", flush=True)
    check_gauge_plate(folder / "fit-check.3mf", samples)
    check_interfaces(p, parts, samples)
    pairs = check_assembly(p, parts)
    print(f"Checked peg profiles, blind sockets, a deliberate offset and {pairs} seated/insertion pairs.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--pitch", type=float, help="Cell pitch, 46–56 mm (default 48)")
    parser.add_argument("--clearance", type=float, help="Radial gap per side, 0.12–0.40 mm (default 0.25)")
    parser.add_argument("--check", action="store_true", help="Check existing outputs against freshly computed solids")
    args = parser.parse_args()
    manifest = args.out / "catalog.json"
    existing = json.loads(manifest.read_text(encoding="utf-8")) if args.check else {}
    layout = existing.get("layout", {})
    p = Dimensions(pitch=args.pitch if args.pitch is not None else layout.get("pitch", 48),
                   clearance=args.clearance if args.clearance is not None else layout.get("radialClearance", .25))
    print(f"Building castle kit: {p.pitch:g} mm pitch, {p.clearance:g} mm radial clearance.", flush=True)
    parts, samples = build_parts(p), gauges(p)
    data = catalog(p, parts)
    if args.check:
        if json.loads(json.dumps(data)) != existing:
            raise ValueError("Published catalogue differs from CAD dimensions or identifiers")
        verify(args.out, parts, samples, p)
        return
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out) as staging:
        folder = Path(staging)
        for key, solid in {**parts, **samples}.items():
            if not export_stl(solid, folder / f"{key}.stl", tolerance=.035, angular_tolerance=.16):
                raise RuntimeError(f"Failed to write {key}.stl")
        write_gauge_plate(folder, samples)
        verify(folder, parts, samples, p)
        (folder / manifest.name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                                            encoding="utf-8")
        for path in sorted(folder.iterdir(), key=lambda f: f.name == manifest.name):
            path.replace(args.out / path.name)
    print(f"Written to {args.out}")


if __name__ == "__main__":
    main()
