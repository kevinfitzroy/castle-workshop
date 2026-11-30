"""Assembly view, keyed footprint and section of the short central snap."""

import numpy as np
from build123d import Pos, Rot
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon, Rectangle

from . import joint_figures as draw
from . import single_snap as snap


def footprint_view(ax):
    angle = np.linspace(0, 2 * np.pi, 361)
    direction = np.array([np.cos(angle), np.sin(angle)])
    a, b = snap.FOOT_X + snap.LAND_GAP, snap.FOOT_Y + snap.LAND_GAP
    oval = 1 / np.hypot(direction[0] / a, direction[1] / b)
    # At z=0.40 the central round relief and the ends of the oval share the opening.
    hole = direction * np.maximum(oval, snap.EXIT_RELIEF[2][1])
    foot = direction * np.array([[snap.FOOT_X], [snap.FOOT_Y]])
    ax.add_patch(Rectangle((-5.7, -4.3), 11.4, 8.6, facecolor=draw.FRAME, linewidth=0))
    ax.fill(*hole, color=draw.PAPER, linewidth=0)
    ax.fill(*foot, color=draw.RUST, linewidth=0)
    turn = np.radians(12)
    tilted = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]]) @ foot
    ax.plot(*tilted, linestyle="--", color=draw.INK, linewidth=1.3)
    ax.set(xlim=(-6, 6), ylim=(-4.8, 4.8))


def section_view(ax):
    profile = np.array(snap.POCKET)
    relief = np.array(snap.EXIT_RELIEF)
    z = np.linspace(0, profile[-1, 0], 501)
    hole = np.maximum(np.interp(z, profile[:, 0], profile[:, 2]),
                      np.interp(z, relief[:, 0], relief[:, 1], right=0))
    outside = [(ry + dy, h) for h, _, ry, dy in snap.POST]
    arc = np.linspace(-np.pi / 2, 0, 41)
    inner = [(snap.SLOT_R * np.cos(t), snap.SLOT_START + snap.SLOT_R * (1 + np.sin(t))) for t in arc]
    inner.append((snap.SLOT_R, outside[-1][1]))
    ax.add_patch(Rectangle((-4.70, 0), 9.40, snap.PLATE_H, facecolor=draw.FRAME, linewidth=0))
    ax.fill_betweenx(z, -hole, hole, color=draw.PAPER, linewidth=0)
    for sign in (-1, 1):
        cheek = [(0, -0.55), (4.70, -0.55), (4.70, 0)] + outside + list(reversed(inner))
        ax.add_patch(Polygon([(sign * y, h) for y, h in cheek], facecolor=draw.RUST, linewidth=0))
    ax.set(xlim=(-5.2, 5.2), ylim=(-0.85, 9.1))


def main():
    draw.setup_font()
    fig = plt.figure(figsize=(13.0, 5.7), facecolor=draw.PAPER)
    draw.text(fig, 0.044, 0.94, "单柱浅扣", 25, True)
    draw.text(fig, 0.045, 0.83, "压下时椭圆底座对正，拆时从试片的一端轻轻掀起。", 13, color=draw.MUTED)
    draw.text(fig, 0.045, 0.69, "一个中央卡点", 15, True)
    male, female = snap.samples()
    turn = Rot(0, 0, -35)
    draw.iso(draw.axes(fig, [0.035, 0.24, 0.355, 0.38]), [
        (turn * male, draw.RUST), (turn * Pos(1, 16, 2.4) * Rot(-118, 0, 0) * female, draw.FRAME)
    ])
    draw.text(fig, 0.045, 0.19, "橙色为柱片，绿色孔片翻起展示孔口。\n两端错开 5 mm，方便手指捏住。", 11, color=draw.MUTED)
    draw.text(fig, 0.414, 0.69, "椭圆底座防转", 15, True)
    footprint_view(draw.axes(fig, [0.412, 0.237, 0.237, 0.365]))
    draw.text(fig, 0.414, 0.19, "底座长 8.8 mm、宽 6.0 mm。\n虚线是转过 12° 的位置，已碰到孔壁。", 11, color=draw.MUTED)
    draw.text(fig, 0.701, 0.69, "短柱与浅孔", 15, True)
    section_view(draw.axes(fig, [0.70, 0.226, 0.215, 0.398]))
    draw.text(fig, 0.701, 0.19, "柱高 5.20 mm，孔深 7.00 mm。\n每侧扣量 0.10 mm，孔底按 45° 收尖。", 11, color=draw.MUTED)
    fig.savefig(snap.OUT / "snap-single-short.png", dpi=150, facecolor=draw.PAPER)
    plt.close(fig)


if __name__ == "__main__":
    main()
