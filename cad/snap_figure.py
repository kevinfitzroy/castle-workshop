"""Compare the two stud sections at the same scale beside the assembled 6 mm interface."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

from . import joint_figures as draw
from . import snap_fit as snap


def cross_sections(ax):
    # Above the U-shaped root the shank is round with a straight, through-going slot.
    for x, label, fit in ((-3.9, "初版", snap.ORIGINAL), (3.7, "新版", snap.ENLARGED)):
        radius = snap.REFERENCE_R * fit.scale
        half_angle = np.arccos(fit.slot_radius / radius)
        angles = np.linspace(-half_angle, half_angle, 100)
        for sign in (-1, 1):
            points = np.column_stack((x + sign * radius * np.cos(angles), radius * np.sin(angles)))
            ax.add_patch(Polygon(points, facecolor=draw.RUST, linewidth=0))
        ax.text(x, 3.55, f"{label}   {2 * radius:g} mm", ha="center", color=draw.INK, fontsize=13)
        ax.plot([x - fit.slot_radius, x + fit.slot_radius], [0, 0], color=draw.INK, lw=1)
        for end in (x - fit.slot_radius, x + fit.slot_radius):
            ax.plot([end, end], [-0.17, 0.17], color=draw.INK, lw=1)
        ratio = fit.slot_width / (2 * radius)
        ax.text(x, -4.0, f"槽宽 {fit.slot_width:.2f} mm\n占柱径 {ratio:.0%}", ha="center",
                va="top", color=draw.MUTED, fontsize=11.5, linespacing=1.5)
    ax.set(xlim=(-7.1, 7.2), ylim=(-6.1, 4.7))


def section(ax, fit):
    cavity = [(r, z) for z, r in fit.profile(snap.REFERENCE_SOCKET) if z >= 0]
    peg = [(r + dx, z) for z, r, dx in fit.profile(snap.REFERENCE_STUD)]
    arc = np.linspace(-np.pi / 2, 0, 48)
    inner = [(fit.slot_radius * np.cos(t), fit.slot_centre_z + fit.slot_radius * np.sin(t))
             for t in arc]
    inner.append((fit.slot_radius, peg[-1][1]))
    # Crop the solid grips away from the contact surfaces to show the joint at a readable scale.
    side = 4.65
    for sign in (-1, 1):
        wall = [(side, 0), (side, fit.socket_height), (0, fit.socket_height), (0, cavity[-1][1])]
        wall += list(reversed(cavity))
        cheek = [(0, -0.6), (side, -0.6), (side, 0)] + peg + list(reversed(inner))
        for points, color in ((wall, draw.FRAME), (cheek, draw.RUST)):
            ax.add_patch(Polygon([(sign * x, z) for x, z in points], facecolor=color, linewidth=0))
    for ref_z, ref_r, label in ((4.0, snap.REFERENCE_R + snap.REFERENCE_BEAD, "凸头与孔腹"),
                                (1.8, snap.REFERENCE_R, "柱身与窄口")):
        z, r = ref_z * fit.scale, ref_r * fit.scale
        ax.plot([r, side + 0.5], [z, z], lw=1, color=draw.INK)
        ax.plot(r, z, marker="o", markersize=3, color=draw.INK)
        ax.text(side + 0.7, z, f"{label}  {2 * r:.2f} mm", va="center", fontsize=11, color=draw.INK)
    ax.set(xlim=(-4.9, 15.5), ylim=(-1.0, fit.socket_height + 0.65))


def main():
    draw.setup_font()
    fig = plt.figure(figsize=(11.8, 5.8), facecolor=draw.PAPER)
    draw.text(fig, 0.045, 0.946, "6 mm 圆头卡扣", 24, True)
    draw.text(fig, 0.046, 0.844, "凸柱外形和配合孔放大到 1.5 倍，两柱中心距 27 mm。", 13, color=draw.MUTED)
    draw.text(fig, 0.046, 0.70, "柱身横截面（同一比例）", 15, True)
    cross_sections(draw.axes(fig, [0.046, 0.18, 0.40, 0.465]))
    draw.text(fig, 0.046, 0.14, "沿横截面中线，每瓣从 1.10 mm 加厚到 2.25 mm。", 10.9, color=draw.MUTED)
    draw.text(fig, 0.49, 0.70, "新版扣合剖面", 15, True)
    section(draw.axes(fig, [0.48, 0.18, 0.49, 0.47]), snap.ENLARGED)
    draw.text(fig, 0.49, 0.14, "槽底为圆弧，底下留有 0.60 mm 完整柱根。", 10.9, color=draw.MUTED)
    fig.savefig(snap.OUT / "snap-fit-6mm.png", dpi=150, facecolor=draw.PAPER)
    plt.close(fig)


if __name__ == "__main__":
    main()
