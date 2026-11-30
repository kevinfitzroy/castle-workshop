"""Assembly and preload checks for the common tapered tenon key."""

from itertools import combinations

from build123d import Pos, Solid

from . import wedge_kit as k
from . import pinned_seat as prev
from .check import overlap, require
from .model import box, footprint, place_wall


def clear(first, second, label):
    prev.no_hit(first, second, label)


def key_envelopes(loading=False):
    # Above a parked key the entire exterior-normal approach is clear. When sliding, the
    # smooth summit bounds every transverse rib at every position up to first contact.
    if loading:
        return (
            box(-k.HALF_BLADE, k.TIP + k.PARK, 0, 2 * k.HALF_BLADE, k.END - k.TIP, 54),
            box(-2.3, k.THUMB + k.PARK, 0, 5.8, k.END + 0.1 - k.THUMB, 54),
        )
    blade = Solid.make_loft(
        [k.horizontal_eye(y, k.HALF_BLADE, 0, k.HEIGHT + k.GRADE * y) for y in (k.TIP, k.END + k.PARK)],
        ruled=True,
    )
    handle = box(-2.3, k.THUMB, 0, 5.8, k.END + 0.1 + k.PARK - k.THUMB, 5.95)
    return blade, handle


def fit_range():
    fixed = k.post(-3.2, 0)
    key = k.wedge()
    for offset in (-0.16, 0, 0.16):
        seat_at = offset / k.GRADE
        clear(fixed, Pos(0, seat_at + 0.20, offset) * key, "Before the crests touch")
        clear(fixed, Pos(0, seat_at, offset) * key, "First crest contact")
        require(
            overlap(fixed, Pos(0, seat_at - 0.60, offset) * key) > 0.002,
            "Further insertion fails to take up thickness",
        )
    require(overlap(fixed, Pos(0, 0, 0.7) * key) > 0.35, "Engaged blade escapes through the eye")
    require(k.THUMB - prev.POST_Y > 0.16 / k.GRADE, "Thumb stop prevents tolerance take-up")
    for u in k.RIBS:
        high = k.HEIGHT + k.GRADE * u - k.FLAT
        require(key.is_inside((0, u, high - 0.025)), "Crest missing on the contact surface")
        require(
            not key.is_inside((0, u + k.RIDGE_HALF, high + k.GRADE * k.RIDGE_HALF - 0.08)),
            "Rib valley is absent",
        )


def verify():
    fit_range()
    m = k.members()
    deck_z = prev.DECK_Z
    contact = deck_z + k.seat.DECK_TOP
    names = ("frame", "window", "gate", "wall")
    walls = [place_wall(m[n], edge, prev.BASE_FOOT) for n, edge in zip(names, k.EDGES)]
    base = m["base"]
    floor, roof = (Pos(0, 0, deck_z) * m[n] for n in ("floor", "roof"))
    bottom_keys = [k.cell_location(e, k.seat.BASE_TOP) for e in k.EDGES]
    top_keys = [k.cell_location(e, contact) for e in k.EDGES]
    upper = [Pos(0, 0, prev.PITCH_Z) * w for w in walls]
    for a, b in combinations(walls, 2):
        clear(a, b, "Wall-to-wall fit")
    all_maps = [place_wall(prev.datum(), e, 0) for e in k.EDGES]
    for i, (edge, wall, xf) in enumerate(zip(k.EDGES, walls, all_maps)):
        clear(base, wall, "Wall to base")
        clear(wall, floor, "Wall to floor")
        clear(wall, roof, "Wall to terminal roof")
        clear(upper[i], floor, "Next wall to intermediate floor")
        clear(wall, upper[i], "Shared post between storeys")
        other_walls = [w for j, w in enumerate(walls) if j != i]
        other_keys = [q for j, q in enumerate(bottom_keys) if j != i]
        prev.check_wall_path(wall, edge, other_walls + other_keys)
        # In addition to the original miter and foot eye, a closing frame has a back rim and jambs.
        if i == 0:
            for lift in (0, 3, 10, 20, 32, 44):
                for neighbour in other_walls + other_keys:
                    clear(Pos(0, 0, lift) * wall, neighbour, "Closing frame descent")
        for lift in (0.5, 2, 6, 15):
            clear(base, Pos(0, 0, lift) * wall, "Foot passing over its wedge post")
        # The full prism of the tall post (including its window) and of the decorative ear
        # bounds everything above the bearing plane during the entire straight roof descent.
        stud = Solid.make_loft(
            [
                footprint(prev.POST_X, prev.POST_Y, 0.24, z)
                for z in (0, k.seat.DECK_TOP + k.HEIGHT + 1.82)
            ],
            ruled=True,
        )
        ear = box(
            -k.seat.EAR_WIDTH / 2,
            k.seat.EAR_FRONT,
            0,
            k.seat.EAR_WIDTH,
            k.seat.EAR_BACK - k.seat.EAR_FRONT,
            k.seat.EAR_HEIGHT,
        )
        for cap in (m["floor"], m["roof"]):
            clear(cap, xf * stud, "Straight entry of terminal cap")
            clear(cap, place_wall(ear, edge, 0), "Decorative ear blocks cap")
        for level, owner, fixed, own_key in (
            (k.seat.BASE_TOP, wall, [base, *walls, *other_keys], bottom_keys[i]),
            (contact, roof, [roof, *walls, *[q for j, q in enumerate(top_keys) if j != i]], top_keys[i]),
            (
                contact,
                upper[i],
                [floor, *walls, *upper, *[q for j, q in enumerate(top_keys) if j != i]],
                top_keys[i],
            ),
        ):
            mount = Pos(0, 0, level) * xf
            require(overlap(Pos(0, 0, 0.75) * owner, own_key) > 0.7, "Joint lacking anti-lift bearing")
            for env in key_envelopes():
                for part in fixed:
                    clear(mount * env, part, "Complete wedge stroke")
            if owner is roof:
                for env in key_envelopes(loading=True):
                    for part in fixed:
                        clear(mount * env, part, "Outside loading of last roof wedge")
        require(overlap(Pos(0, 0, 0.75) * floor, top_keys[i]) > 0.7, "Bare intermediate floor can lift")

    front_edge = k.EDGES[0]
    to_cell = lambda s: place_wall(k.FACE * s, front_edge, prev.BASE_FOOT)
    panel = to_cell(m["face"])
    frame = walls[0]
    face_keys = [to_cell(st * k.wedge()) for st in k.FACE_LOCKS]
    panel_stroke = k.face_prism(k.face_contour(9.45, -10.7, 3.7, 11.0), -k.PANEL_T, 50)
    boss_stroke = k.face_prism(k.face_contour(7.0, -8.0, 2.2, 8.05), -2.8, 50)
    fixed = [base, *walls, roof, *bottom_keys, *top_keys]
    for obstacle in fixed:
        clear(
            to_cell(panel_stroke), obstacle, "Last face approach after the roof and neighbouring walls"
        )
        clear(to_cell(boss_stroke), obstacle, "Rear locating boss on the final face")
    require(overlap(to_cell(Pos(0, 0, -0.7) * m["face"]), frame) > 5, "Panel has no rear stop")
    for i, st in enumerate(k.FACE_LOCKS):
        require(
            overlap(to_cell(Pos(0, 0, 0.75) * m["face"]), face_keys[i]) > 1, "Key misses front panel"
        )
        for env in (*key_envelopes(), *key_envelopes(loading=True)):
            moved = to_cell(st * env)
            for obstacle in [*fixed, panel, face_keys[1 - i]]:
                clear(moved, obstacle, "Exterior face wedge blocked")
    print(
        "Common ridge contact, wall feet, upper storey, exposed roof wells and closed-front approach pass.",
        flush=True,
    )
