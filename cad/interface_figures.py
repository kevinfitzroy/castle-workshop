"""Render the current castle interface and assembly diagrams for the README."""

from pathlib import Path

import numpy as np
from build123d import Plane, Pos, Rot
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from matplotlib.transforms import Affine2D

from . import joint_figures as draw
from . import rect_snap as joint
from . import snap_castle as castle
from .model import box


OUT = Path(__file__).resolve().parents[1] / "previews"
KEY, LINER, LINE = "#b85f41", "#b4cdba", "#406554"


def outlines(shape, plane, columns):
    """Sample the outer wire of each actual CAD face in section."""
    for face in shape.intersect(plane).faces():
        wire = face.outer_wire()
        xyz = np.array([tuple(wire.position_at(t)) for t in np.linspace(0, 1, 641)])
        yield xyz[:, columns]


def fill(ax, coords, color, edge, transform=None):
    ax.add_patch(Polygon(coords, closed=True, fc=color, ec=edge, lw=1.0,
                         transform=ax.transData if transform is None else transform))


def dimension(ax, start, end, label, offset=(0, 0)):
    ax.annotate("", xy=end, xytext=start, arrowprops=dict(
        arrowstyle="<->", color=LINE, lw=1.1, shrinkA=0, shrinkB=0, mutation_scale=10))
    x, y = (np.asarray(start) + end) / 2 + offset
    vertical = start[0] == end[0]
    ax.text(x, y, label, fontsize=12, ha="center", va="center", color=LINE,
            rotation=90 if vertical else 0, bbox=dict(fc=draw.PAPER, ec="none", pad=1.5))


def callout(ax, text, target, label, color=draw.INK):
    ax.annotate(text, xy=target, xytext=label, ha="left", va="center", fontsize=12,
                color=color, bbox=dict(fc=draw.PAPER, ec="none", pad=1.2),
                arrowprops=dict(arrowstyle="-", color=color, lw=1.1, shrinkA=2, shrinkB=0))
    ax.plot(*target, ".", ms=4, color=color)


def section_guide():
    fig = plt.figure(figsize=(12, 5.65), facecolor=draw.PAPER)
    draw.text(fig, .044, .94, "圆角矩形单柱扣", 24, True)
    draw.text(fig, .044, .835, "沿柱根短边剖开，两图比例相同，尺寸单位为 mm。", 13, color=draw.MUTED)
    draw.text(fig, .055, .718, "凸柱", 16, True)
    draw.text(fig, .52, .718, "扣合后的盲孔", 16, True)
    stud = castle.peg()
    section, = outlines(stud, Plane.YZ, (1, 2))
    # A local block clips the socket exterior for clarity. Its void is cut
    # with the same tool used for the printed wall and guard sockets.
    host = box(-.5, -4.9, 0, 1, 9.8, 8.35).cut(joint.socket_tool())
    wall, = outlines(host, Plane.YZ, (1, 2))
    axes = [draw.axes(fig, [left, .13, .455, .515]) for left in (.035, .512)]
    for ax in axes:
        ax.set(xlim=(-7, 9.2), ylim=(-1.25, 8.8))
        ax.add_patch(Rectangle((-4.9, -.74), 9.8, .74, fc="#ddae96", ec=KEY, lw=.8))
    a, b = axes
    fill(a, section, "#d88965", KEY)
    fill(b, wall, LINER, LINE)
    fill(b, section, "#d88965", KEY)

    h = stud.bounding_box().max.Z
    a.plot([-5.35, -2.1], [h, h], color=LINE, lw=.65)
    a.plot([-5.35, -4.93], [0, 0], color=LINE, lw=.65)
    dimension(a, (-5.16, 0), (-5.16, h), f"柱高 {h:.2f}", (-.45, 0))
    slit = joint.oval.SLOT_R
    a.vlines([-slit, slit], h+.05, h+1.28, color=LINE, lw=.7)
    dimension(a, (-slit, h+.94), (slit, h+.94), f"槽宽 {2*slit:.2f}", (0, .59))
    callout(a, f"凸头 {2*joint.BELLY:.2f}", (joint.BELLY, 4.2), (4.56, 4.86))
    callout(a, "实心柱根", (0, .30), (4.56, 1.10))

    b.plot([-6.05, -.57], [joint.DEPTH, joint.DEPTH], color=LINE, lw=.65, ls=":")
    b.plot([-6.05, -4.9], [0, 0], color=LINE, lw=.65)
    dimension(b, (-5.85, 0), (-5.85, joint.DEPTH), f"孔深 {joint.DEPTH:.2f}", (-.46, 0))
    callout(b, "45° 收顶", (1.47, joint.ROOF_START + joint.BELLY - 1.47), (5.12, 7.40))
    callout(b, f"孔腹 {2*joint.BELLY:.2f}", (joint.BELLY, 4.20), (5.12, 5.34))
    callout(b, f"孔喉 {2*joint.THROAT:.2f}", (joint.THROAT, 3.46), (5.12, 2.60))
    draw.text(fig, .055, .115, "橙色为凸柱。两瓣受压时向中槽靠拢。", 12, color=draw.MUTED)
    draw.text(fig, .52, .115, "绿色为孔壁。凸肩越过孔喉后在孔腹回弹。", 12, color=draw.MUTED)
    fig.savefig(OUT / "snap-section.png", dpi=155, facecolor=draw.PAPER)
    plt.close(fig)


def assembly_guide():
    fig = plt.figure(figsize=(12, 6.05), facecolor=draw.PAPER)
    draw.text(fig, .044, .945, "一格塔楼怎样装起来", 24, True)
    draw.text(fig, .048, .82, "底板俯视", 15, True)
    draw.text(fig, .515, .82, "分解图 · 从北侧看", 15, True)
    plan = draw.axes(fig, [.035, .172, .43, .566])
    half = castle.PITCH / 2
    plan.set(xlim=(-24, 24), ylim=(-28, 24))
    plan.add_patch(Rectangle((-half, -half), castle.PITCH, castle.PITCH,
                             fc="#e3eae0", ec=LINE, lw=1.5))
    plan.axvline(0, ymin=.15, ymax=.90, color="#bacabb", lw=.8, ls="--")
    stud = castle.peg()
    root, = outlines(stud, Plane.XY.offset(.40), (0, 1))
    cheeks = list(outlines(stud, Plane.XY.offset(4.20), (0, 1)))
    for e in castle.EDGES:
        transform = Affine2D().rotate_deg(e["rz"]).translate(e["x"], e["y"]) + plan.transData
        fill(plan, root, "#e9bc9f", KEY, transform)
        for cheek in cheeks:
            fill(plan, cheek, KEY, KEY, transform)
    plan.text(0, 21.3, "北", ha="center", fontsize=11, color=LINE)
    plan.vlines([-castle.EDGE, castle.EDGE], -4.5, -.1, color=LINE, lw=.7, ls=":")
    dimension(plan, (-castle.EDGE, -4.5), (castle.EDGE, -4.5), f"中心距 {2*castle.EDGE:g} mm")
    plan.vlines([-half, half], -25.2, -20, color=LINE, lw=.7)
    dimension(plan, (-half, -24), (half, -24), f"格距 {castle.PITCH:g} mm")

    view = draw.axes(fig, [.484, .15, .48, .62])
    turn = Rot(0, 0, 180)
    wall_foot = castle.BASE + 8
    deck_foot = wall_foot + castle.WALL + 14
    objects = [(castle.base_cell(), "#87a997")]
    for e, part in zip(castle.EDGES, ("wall", "window", "gate", "window"), strict=True):
        objects.append((turn * castle.at_edge(e, wall_foot) * castle.wall(part), draw.STONE))
    objects.append((turn * Pos(0, 0, deck_foot) * castle.cap("floor"), "#cfac7c"))
    draw.iso(view, objects)
    # Project the actual thumb notch after turning the north side towards the reader.
    notch = np.array([0, -19.65, deck_foot+1.65]) @ draw.basis.T
    lo, hi = view.get_xlim()
    view.set_xlim(lo, hi + 10)
    callout(view, "北侧浅凹", notch[:2], (hi-5, notch[1]+4), color=LINE)
    draw.text(fig, .048, .116, "四个同规格凸柱各自朝上，长边沿墙。", 12, color=draw.MUTED)
    draw.text(fig, .515, .116, "楼板和塔顶均由北侧锁紧，另三侧定位。", 12, color=draw.MUTED)
    fig.savefig(OUT / "cell-assembly.png", dpi=155, facecolor=draw.PAPER)
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw.setup_font()
    section_guide()
    assembly_guide()
