"""Illustrate the comparison plate, shallow rectangular key and two stud shoulders."""

import numpy as np
from build123d import Plane, Pos, Rot
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle

from . import joint_figures as draw
from . import rect_snap as snap


def outline(wire):
    return np.array([tuple(wire.position_at(t))[:2] for t in np.linspace(0, 1, 361)]).T


def land_view(ax):
    plane = Plane.XY.offset(0.40)
    foot = snap.stud(snap.BEADS[1]).intersect(plane).outer_wire()
    opening, = snap.socket().intersect(plane).inner_wires()
    ax.add_patch(Rectangle((-5.45, -4.2), 10.9, 8.4, facecolor=draw.FRAME, linewidth=0))
    ax.fill(*outline(opening), color=draw.PAPER, linewidth=0)
    ax.fill(*outline(foot), color=draw.RUST, linewidth=0)
    ax.set(xlim=(-5.7, 5.7), ylim=(-4.4, 4.4))


def shoulders(ax):
    bore = np.array(snap.BORE)
    ax.fill_betweenx(bore[:, 0], bore[:, 2] - snap.THROAT, 0.26, color=draw.FRAME, alpha=0.8)
    ax.plot([0, 0], [3.44, 4.60], lw=1, color=draw.MUTED, ls=":")
    for profile, color, style, label in (
        (snap.oval.POST, "#79847f", "--", "上一版"),
        (snap.stud_profile(snap.BEADS[0]), "#a35e1d", "-", "一道缺口"),
        (snap.stud_profile(snap.BEADS[1]), draw.INK, "-", "两道缺口"),
    ):
        data = np.array(profile)
        ax.plot(data[:, 2] + data[:, 3] - snap.THROAT, data[:, 0], color=color, linestyle=style,
                linewidth=2.1, label=label)
    ax.set(xlim=(-0.025, 0.245), ylim=(3.44, 4.60), xticks=[0, 0.10, 0.16, 0.20],
           xticklabels=["0", "0.10", "0.16", "0.20"], yticks=[3.6, 4.0, 4.4], ylabel="距柱根高度 (mm)")
    ax.tick_params(labelsize=9, length=3, colors=draw.MUTED)
    ax.spines[["right", "top"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(draw.MUTED)
    ax.legend(loc="lower right", frameon=False, fontsize=8.4, handlelength=1.8)


def main():
    draw.setup_font()
    fig = plt.figure(figsize=(13.2, 5.8), facecolor=draw.PAPER)
    draw.text(fig, 0.045, 0.945, "圆角矩形单柱扣", 26, True)
    draw.text(fig, 0.045, 0.835, "两块柱片轮流扣进同一块孔片，捏住外露的一端轻轻掀起，比较哪一档更趁手。", 13, color=draw.MUTED)
    draw.text(fig, 0.045, 0.70, "按缺口辨认两档", 15, True)
    turn = Rot(0, 0, 150)
    draw.iso(draw.axes(fig, [0.028, 0.237, 0.35, 0.39]), [
        (turn * Pos(0, 15.5, 0) * snap.lower(0.16), "#cd8c4b"),
        (turn * snap.lower(0.20), draw.RUST),
        (turn * Pos(1, -16, 2.4) * Rot(120, 0, 0) * snap.socket(), draw.FRAME),
    ])
    draw.text(fig, 0.045, 0.18, "一道缺口的凸肩较小，两道缺口的较大。\n绿色孔片翻起，露出配合孔。", 11, color=draw.MUTED)
    draw.text(fig, 0.398, 0.70, "底座与孔口俯视", 15, True)
    land_view(draw.axes(fig, [0.396, 0.250, 0.249, 0.36]))
    draw.text(fig, 0.398, 0.18, "橙色底座为 8.80 × 6.00 mm，圆角 R1。\n四角附近的直边限位，中部留出掀拆空间。", 11, color=draw.MUTED)
    draw.text(fig, 0.714, 0.70, "凸肩局部剖面", 15, True)
    shoulders(fig.add_axes([0.754, 0.295, 0.194, 0.31], facecolor=draw.PAPER))
    draw.text(fig, 0.714, 0.18, "横轴是单侧凸出孔喉的尺寸 (mm)。\n绿色是孔壁，两档共用 6.00 mm 孔喉。", 11, color=draw.MUTED)
    fig.savefig(snap.OUT / "snap-rect-fit.png", dpi=150, facecolor=draw.PAPER)
    plt.close(fig)


if __name__ == "__main__":
    main()
