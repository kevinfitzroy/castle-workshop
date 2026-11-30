"""A last-in facade and a front-operated T-headed crossbar. Assembly Z is up, +Y is inward."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build123d import Pos, Rot, Solid, Wire

from .check import overlap, require
from .model import arch, box, facade_prism, single
from .open_seat import DEFAULT_DIR, verify_plate, write_plate


WIDTH, HEIGHT, DEPTH = 48.0, 36.0, 6.4
OPEN_WIDTH = 26.0
SILL, LINTEL = 4.0, 32.0
REAR_STOP = 4.8
PANEL_WIDTH = OPEN_WIDTH - 1.0
PANEL_TOP, PANEL_FRONT = LINTEL - 0.8, 0.4
ANCHORS = ((-18.5, 0.45), (18.5, 0.75))  # x and transverse allowance, each side
LOCK_Z, DROP = 15.5, 5.4
STEM, HEAD, KEY_HEIGHT = 3.6, 6.8, 3.8
FLARE_START, FLARE_END, HEAD_END = 6.7, 8.4, 9.2
BAR_FRONT = -4.4
FILENAME = "closing-wall.3mf"


def outline(width, height, clip, cx, cz):
    w, h, c = width / 2, height / 2, clip
    return [(cx + x, cz + z) for x, z in
            [(-w+c, -h), (w-c, -h), (w, -h+c), (w, h-c),
             (w-c, h), (-w+c, h), (-w, h-c), (-w, -h+c)]]


def wire_at(points, y):
    return Wire.make_polygon([(x, y, z) for x, z in points])


def frame_part():
    frame = facade_prism(outline(WIDTH, HEIGHT, 1.6, 0, HEIGHT / 2), 0, DEPTH)
    ledge = facade_prism(outline(WIDTH - 0.8, SILL, 0.7, 0, SILL / 2), -4.8, 5.1)
    frame = single(frame.fuse(ledge))
    # The shallow front recess leaves four back shoulders to catch the panel.
    front = box(-OPEN_WIDTH / 2, -0.1, SILL, OPEN_WIDTH, REAR_STOP + 0.1, LINTEL - SILL)
    back = box(-OPEN_WIDTH / 2 + 1.6, -0.2, SILL + 1.6,
               OPEN_WIDTH - 3.2, DEPTH + 0.4, LINTEL - SILL - 3.2)
    frame = single(frame.cut(front, back))
    for x, gap in ANCHORS:
        mouth = box(x - HEAD / 2 - gap, -0.1, LOCK_Z + DROP - KEY_HEIGHT / 2 - 0.5,
                    HEAD + 2 * gap, DEPTH + 0.2, KEY_HEIGHT + 1.0)
        throat = box(x - STEM / 2 - gap, -0.1, LOCK_Z - KEY_HEIGHT / 2,
                     STEM + 2 * gap, DEPTH + 0.2, DROP + KEY_HEIGHT / 2)
        frame = single(frame.cut(mouth, throat))
    return frame


def panel_part():
    height = PANEL_TOP - SILL
    mid = (PANEL_TOP + SILL) / 2
    sections = [wire_at(outline(PANEL_WIDTH - inset * 2, height - inset * 2, 0.65, 0, mid), y)
                for y, inset in ((PANEL_FRONT, 0.24), (PANEL_FRONT + 0.3, 0),
                                 (REAR_STOP - 0.5, 0), (REAR_STOP, 0.4))]
    panel = Solid.make_loft(sections, ruled=True)
    opening = facade_prism(arch(0, 6.2, SILL - 1, 13.0, 22.5), 0, DEPTH)
    return single(panel.cut(opening))


def crossbar_part():
    # The centre paddle is coplanar with the bar's front print face.
    half = 22.6
    edge = [(-half, -2.2), (-half + 0.8, -3), (-8, -3), (-6.2, -4.8),
            (6.2, -4.8), (8, -3), (half - 0.8, -3), (half, -2.2)]
    perimeter = edge + [(x, -z) for x, z in reversed(edge)]
    bar = facade_prism([(x, z + LOCK_Z) for x, z in perimeter], BAR_FRONT, -BAR_FRONT)
    for x, _ in ANCHORS:
        sections = [wire_at(outline(w, KEY_HEIGHT, 0.3, x, LOCK_Z), y)
                    for y, w in ((-0.2, STEM), (FLARE_START, STEM),
                                 (FLARE_END, HEAD), (HEAD_END, HEAD))]
        bar = single(bar.fuse(Solid.make_loft(sections, ruled=True)))
    return bar


def check_assembly(frame, panel, bar):
    def clears(obstacle, envelope, operation):
        require(overlap(obstacle, envelope) < 1e-5, "Interference during " + operation)

    # Each box encloses the entire straight stroke, including all intermediate poses.
    # Testing an envelope also covers material removed for the panel's doorway and chamfers.
    panel_sweep = box(-PANEL_WIDTH / 2, -20, SILL, PANEL_WIDTH,
                      20 + REAR_STOP, PANEL_TOP - SILL)
    for dx in (-0.25, 0, 0.25):
        clears(frame, Pos(dx, 0, 0) * panel_sweep, "horizontal panel insertion")
    require(overlap(frame, Pos(0, 0, 1.2) * panel) > 1, "Lintel should block a vertical approach")
    for dx in (-1, 1):
        require(overlap(frame, Pos(dx, 0, 0) * panel) > 1, "A jamb should block the side approach")
    require(overlap(frame, Pos(0, 0.4, 0) * panel) > 1, "Rear shoulders should stop the panel")

    entry_z = LOCK_Z + DROP
    body_sweep = box(-22.6, -24, LOCK_Z - 4.8, 45.2, 24, DROP + 9.6)
    for obstacle in (frame, panel):
        clears(obstacle, body_sweep, "front bar approach and drop")
        for x, _ in ANCHORS:
            insert_head = box(x - HEAD / 2, -20, entry_z - KEY_HEIGHT / 2,
                              HEAD, 20 + HEAD_END, KEY_HEIGHT)
            drop_stem = box(x - STEM / 2, -0.2, LOCK_Z - KEY_HEIGHT / 2,
                            STEM, FLARE_START + 0.2, DROP + KEY_HEIGHT)
            drop_head = box(x - HEAD / 2, FLARE_START, LOCK_Z - KEY_HEIGHT / 2,
                            HEAD, HEAD_END - FLARE_START, DROP + KEY_HEIGHT)
            # Include an extra spacing error on the wider, floating slot.
            error = 0.55 if x > 0 else 0.25
            for dx in (-error, 0, error):
                for envelope in (insert_head, drop_stem, drop_head):
                    clears(obstacle, Pos(dx, 0, 0) * envelope, "key insertion or locking stroke")
        clears(obstacle, bar, "final bar fit")
    require(overlap(frame, Pos(0, -1.6, 0) * bar) > 1, "Locked T heads should retain the bar")
    require(overlap(bar, Pos(0, -1.2, 0) * panel) > 1, "Locked bar should retain the panel")
    rear_obstruction = box(ANCHORS[1][0] - HEAD/2, DEPTH + 0.5, LOCK_Z - KEY_HEIGHT/2,
                           HEAD, 2.0, KEY_HEIGHT)
    require(overlap(rear_obstruction, bar) > 1, "A blocked pocket behind the post must be rejected")
    print("Continuous envelopes clear the roofed frame for all three moves; blocked approaches and retention confirmed.")


def flat_for_print(shape, front_down=False):
    tilted = Rot(90 if front_down else -90, 0, 0) * shape
    bounds = tilted.bounding_box()
    centre = bounds.center()
    return Pos(-centre.X, -centre.Y, -bounds.min.Z) * tilted


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=DEFAULT_DIR)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    frame, panel, bar = frame_part(), panel_part(), crossbar_part()
    check_assembly(frame, panel, bar)
    plate = [("fixed-frame", flat_for_print(frame), 78, 81),
             ("infill-panel", flat_for_print(panel), 130, 81),
             ("T-crossbar", flat_for_print(bar, front_down=True), 99, 117)]
    if args.check:
        verify_plate(args.out / FILENAME, plate)
        return
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out) as tmp:
        path = Path(tmp) / FILENAME
        write_plate(path, plate)
        verify_plate(path, plate)
        path.replace(args.out / FILENAME)
    print(f"Verified print positions and all three closed solids in {args.out / FILENAME}")


if __name__ == "__main__":
    main()
