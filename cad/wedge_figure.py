"""Assembly and contact diagram for the single standard castle wedge."""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from build123d import Pos, Rot

from . import joint_figures as draw
from . import wedge_kit as k
from .model import place_wall


def main():
    draw.setup_font()
    fig = plt.figure(figsize=(13.5, 7.3), facecolor=draw.PAPER)
    draw.text(fig, 0.041, 0.96, "同一枚楔，锁四种接口", 24, True)
    draw.text(
        fig, 0.043, 0.885, "墙脚和楼层共用扁耳，坡顶和最后一面墙把推钮留在外面。", 13, color=draw.MUTED
    )
    m = k.members()
    z = k.structure.DECK_Z
    lift = 9.0
    front = k.EDGES[0]
    parts = [(m["base"], draw.FRAME), (Pos(0, 0, z + lift) * m["roof"], "#bf8067")]
    for n, e in zip(("frame", "window", "gate", "wall"), k.EDGES):
        parts.append((place_wall(m[n], e, k.structure.BASE_FOOT), draw.STONE))
        parts.append((k.cell_location(e, k.seat.BASE_TOP), draw.RUST))
        # A pulled-apart view keeps the cap and its exterior key positions together.
        parts.append((k.cell_location(e, z + lift + k.seat.DECK_TOP, 2.6), "#85422e"))
    panel = place_wall(k.FACE * Pos(0, 0, 11) * m["face"], front, k.structure.BASE_FOOT)
    parts.append((panel, "#efc981"))
    for st in k.FACE_LOCKS:
        parts.append(
            (
                place_wall(k.FACE * Pos(0, 0, 4.5) * st * k.wedge(), front, k.structure.BASE_FOOT),
                draw.RUST,
            )
        )
    ax = draw.axes(fig, [0.03, 0.16, 0.45, 0.62])
    draw.iso(ax, parts)
    draw.direction(ax, (-15, -18, z + lift + 4), (-15, -18, z + 4))
    draw.direction(ax, (-3, -32, 18), (-3, -23.7, 18))
    draw.text(
        fig,
        0.045,
        0.135,
        "封顶从上方落下，封面从正面平推。\n图中坡顶和面板沿各自的装入方向拉开。",
        11.8,
        color=draw.MUTED,
    )

    draw.text(fig, 0.505, 0.78, "薄端先进，反推厚端退出", 16, True)
    ax = draw.axes(fig, [0.51, 0.42, 0.24, 0.30])
    draw.iso(ax, [(Rot(0, 0, 82) * k.wedge(), draw.RUST)])
    draw.text(
        fig, 0.765, 0.663, "斜度 1∶10\n五道 0.20 mm 浅圆棱\n厚端推钮两面可触", 12.4, color=draw.MUTED
    )
    draw.text(fig, 0.505, 0.396, "沿楔块长度剖看", 14, True)
    ax = draw.axes(fig, [0.51, 0.121, 0.43, 0.236])
    ax.set_xlim(-5.7, 9.1)
    ax.set_ylim(-1.2, 8.2)
    xs = np.linspace(k.TIP, k.END, 600)
    ridges = np.zeros_like(xs)
    for center in k.RIBS:
        t = (xs - center) / k.RIDGE_HALF
        mask = np.abs(t) <= 1
        ridges[mask] = k.RIDGE * (1 + np.cos(np.pi * t[mask])) / 2
    top = k.HEIGHT - k.FLAT - k.RIDGE + k.GRADE * xs + ridges
    ax.fill_between(xs, 0, top, color=draw.RUST)
    draw.block(ax, k.THUMB, 0, k.END + 0.1 - k.THUMB, 5.85, draw.RUST)
    h = k.HEIGHT - k.FLAT
    r = k.structure.POST_Y
    ax.add_patch(
        Polygon([(-r, h - k.GRADE * r), (r, h + k.GRADE * r), (r, 6.42), (-r, 6.42)], color=draw.FRAME)
    )
    draw.block(ax, -5.4, -0.72, 13.9, 0.72, draw.STONE)
    ax.annotate(
        "",
        xy=(-4.3, 6.65),
        xytext=(-2.5, 6.65),
        arrowprops={"arrowstyle": "-|>", "lw": 1.7, "color": draw.INK},
    )
    draw.text(fig, 0.505, 0.095, "绿为榫眼，橙为楔，黄为被压住的面板。", 11.7, color=draw.MUTED)
    fig.savefig(k.seat.DEFAULT_DIR / "wedge-system.png", dpi=140, facecolor=draw.PAPER)
    plt.close(fig)


if __name__ == "__main__":
    main()
