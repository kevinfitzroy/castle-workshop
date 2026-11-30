"""Draw the castle joint assembly guides directly from their CAD solids and dimensions."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import to_rgb
from matplotlib.patches import Polygon, Rectangle
from matplotlib.collections import PolyCollection
from matplotlib import patheffects
import numpy as np
from build123d import Pos, Rot

from . import closing_wall as latch
from . import open_seat as seat
from .model import place_wall


PAPER, INK, MUTED = "#faf9f4", "#243e36", "#52685e"
FRAME, STONE, RUST, PANEL = "#81ad98", "#e6c795", "#b96145", "#eccf9f"
eye = np.array([0.84, -1.60, 0.82])
eye /= np.linalg.norm(eye)
right = np.cross([0, 0, 1], eye)
right /= np.linalg.norm(right)
basis = np.array([right, np.cross(eye, right), eye])
light = np.array([-0.45, -0.63, 0.63])


def setup_font():
    for path in ("/System/Library/Fonts/Hiragino Sans GB.ttc",
                 "/System/Library/Fonts/STHeiti Light.ttc",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if Path(path).exists():
            font_manager.fontManager.addfont(path)
            plt.rcParams["font.family"] = font_manager.FontProperties(fname=path).get_name()
            break
    plt.rcParams.update({"text.color": INK, "axes.unicode_minus": False})


def axes(fig, rect):
    ax = fig.add_axes(rect)
    ax.set_aspect("equal")
    ax.axis("off")
    return ax


def iso(ax, objects):
    faces, colors = [], []
    for shape, color in objects:
        verts, indices = shape.tessellate(0.07)
        triangles = np.asarray([tuple(v) for v in verts])[indices]
        n = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-10)
        front = (n @ eye) > 1e-7
        faces.append(triangles[front] @ basis.T)
        shade = 0.70 + 0.32 * np.maximum(n[front] @ light, 0)
        colors.append(np.clip(np.array(to_rgb(color)) * shade[:, None], 0, 1))
    faces, colors = np.concatenate(faces), np.concatenate(colors)
    # Resolve visibility per pixel. A large front face can overlap many smaller slot and key faces.
    low = faces[:, :, :2].min(axis=(0, 1))
    high = faces[:, :, :2].max(axis=(0, 1))
    scale = 1050 / np.max(high - low)
    low -= 0.045 * np.max(high - low)
    high += 0.045 * np.max(high - low)
    width, height = np.ceil((high - low) * scale).astype(int)
    buffer = np.full((height, width), -np.inf)
    rgb = np.empty((height, width, 3), dtype=np.uint8)
    rgb[:] = np.round(np.array(to_rgb(PAPER)) * 255)
    for face, color in zip(faces, np.round(colors * 255).astype(np.uint8)):
        tri = (face[:, :2] - low) * scale
        x0, y0 = np.floor(tri.min(axis=0)).astype(int)
        x1, y1 = np.ceil(tri.max(axis=0)).astype(int)
        a, b = tri[1] - tri[0], tri[2] - tri[0]
        determinant = a[0] * b[1] - a[1] * b[0]
        if abs(determinant) < 1e-8:
            continue
        yy, xx = np.ogrid[y0:y1, x0:x1]
        dx, dy = xx + 0.5 - tri[0,0], yy + 0.5 - tri[0,1]
        u = (dx * b[1] - dy * b[0]) / determinant
        v = (a[0] * dy - a[1] * dx) / determinant
        z = face[0,2] + u * (face[1,2] - face[0,2]) + v * (face[2,2] - face[0,2])
        region = buffer[y0:y1, x0:x1]
        visible = (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1 + 1e-8) & (z > region)
        region[visible] = z[visible]
        rgb[y0:y1, x0:x1][visible] = color
    ax.imshow(rgb, origin="lower", interpolation="lanczos",
              extent=[low[0], low[0] + width/scale, low[1], low[1] + height/scale])


def direction(ax, start, end):
    start, end = (np.asarray(v) @ basis.T for v in (start, end))
    note = ax.annotate("", xy=end[:2], xytext=start[:2], annotation_clip=False, arrowprops={
        "arrowstyle": "-|>", "color": "#713922", "linewidth": 2.4, "mutation_scale": 16})
    note.arrow_patch.set_path_effects([patheffects.withStroke(linewidth=4.4, foreground=PAPER)])


def text(fig, x, y, words, size, bold=False, color=INK):
    fig.text(x, y, words, fontsize=size, weight="bold" if bold else "normal",
             color=color, ha="left", va="top")


def block(ax, x, y, w, h, color, edge=None):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor=edge or color, linewidth=1.2))


def closing(out):
    frame, panel, bar = latch.frame_part(), latch.panel_part(), latch.crossbar_part()
    fig = plt.figure(figsize=(13.5, 7.5), facecolor=PAPER)
    text(fig, 0.045, 0.96, "封顶后的收口墙", 25, True)
    text(fig, 0.047, 0.89, "左右门柱和顶梁固定，墙始终竖直。横闩随后从正面装入。", 13, color=MUTED)
    steps = (("1　平推拱门墙", Pos(0, -17, 0) * panel, None),
             ("2　两枚榫头穿过宽口", panel, Pos(0, -11, latch.DROP) * bar),
             ("3　横闩下落 5.4 mm", panel, bar))
    for i, (title, gate, key) in enumerate(steps):
        x = 0.046 + i * 0.313
        text(fig, x, 0.80, title, 15, True)
        ax = axes(fig, [x, 0.374, 0.287, 0.39])
        objects = [(frame, FRAME), (gate, PANEL)]
        if key is not None:
            objects.append((key, RUST))
        iso(ax, objects)
        if i == 0:
            direction(ax, (1, -17, 27), (1, -2, 27))
        elif i == 1:
            direction(ax, (20, -15, 27), (20, -1, 27))
        else:
            direction(ax, (24, -5.5, 24.5), (24, -5.5, 17.5))

    fig.add_artist(plt.Line2D([0.045, 0.95], [0.35, 0.35], transform=fig.transFigure, color="#ccd6ca"))
    # A front section through the left post, with the hidden head outlined.
    ax = axes(fig, [0.055, 0.032, 0.15, 0.285])
    ax.set_xlim(-6, 6); ax.set_ylim(-4, 9)
    block(ax, -5.5, -4, 11, 13, FRAME)
    gap = latch.ANCHORS[0][1]
    hw = latch.HEAD / 2 + gap
    sw = latch.STEM / 2 + gap
    block(ax, -hw, latch.DROP-latch.KEY_HEIGHT/2-0.5, 2*hw, latch.KEY_HEIGHT+1, PAPER)
    block(ax, -sw, -latch.KEY_HEIGHT/2, 2*sw, latch.DROP+latch.KEY_HEIGHT/2, PAPER)
    ax.add_patch(Rectangle((-latch.HEAD/2, -latch.KEY_HEIGHT/2), latch.HEAD, latch.KEY_HEIGHT,
                           fill=False, linestyle="--", edgecolor="#8e442d", linewidth=1.8))
    block(ax, -latch.STEM/2, -latch.KEY_HEIGHT/2, latch.STEM, latch.KEY_HEIGHT, RUST)
    text(fig, 0.216, 0.263, "正面看门柱", 14, True)
    text(fig, 0.216, 0.206, "上面的宽口让榫头穿过。\n落下后，窄槽只能容下榫颈。\n虚线是挡在柱背的宽榫头。", 12, color=MUTED)

    ax = axes(fig, [0.505, 0.073, 0.205, 0.213])
    ax.set_xlim(-5, 10.2); ax.set_ylim(-5.3, 5.3)
    block(ax, 0, sw, latch.DEPTH, 5.3-sw, FRAME)
    block(ax, 0, -5.3, latch.DEPTH, 5.3-sw, FRAME)
    side = [(latch.BAR_FRONT, -4.9), (0, -4.9), (0, -latch.STEM/2), (latch.FLARE_START, -latch.STEM/2),
            (latch.FLARE_END, -latch.HEAD/2), (latch.HEAD_END, -latch.HEAD/2)]
    ax.add_patch(Polygon(side + [(y, -x) for y, x in reversed(side)], color=RUST))
    text(fig, 0.73, 0.263, "从上面剖看", 14, True)
    text(fig, 0.73, 0.206, "闩身在墙前，榫头在柱背。\n柱背给榫头留 2.8 mm 深度，\n实际搭建还要加制造余量。", 12, color=MUTED)
    fig.savefig(out / "closing-wall.png", dpi=140, facecolor=PAPER)
    plt.close(fig)


def open_seat(out):
    fig = plt.figure(figsize=(12.7, 7), facecolor=PAPER)
    text(fig, 0.045, 0.955, "敞口墙槽与搭放式楼板", 24, True)
    text(fig, 0.047, 0.875, "适合上方可达的普通墙。门墙和楼板沿实际装配方向拉开。", 13, color=MUTED)
    wall, gate = seat.wall_parts()
    base, floor = seat.landing(seat.GAPS[0]), seat.landing(seat.GAPS[0], deck=True)
    z = seat.BASE_TOP - seat.ENGAGEMENT
    objects = [(base, FRAME), (Pos(0, 0, z + seat.WALL_BEARING + 13) * floor, FRAME)]
    for part, edge in zip((gate, wall, wall, wall), seat.P.edges()):
        lift = 5 if edge["id"] == "S" else 0
        objects.append((place_wall(part, edge, z + lift), STONE))
    iso(axes(fig, [0.035, 0.065, 0.415, 0.72]), objects)

    text(fig, 0.49, 0.785, "墙脚由两条斜面承托", 15, True)
    ax = axes(fig, [0.47, 0.46, 0.262, 0.28])
    ax.set_xlim(-5.5, 6.8); ax.set_ylim(-0.15, 12.1)
    levels = seat.groove_levels(seat.BASE_TOP, seat.GAPS[0])[:-1]
    side = [(width, height) for height, width in levels]
    h = seat.BASE_TOP
    groove = [(-4.7, 0), (7, 0), (7, h)] + side[::-1] + [(-x, y) for x, y in side] + [(-4.7, h)]
    ax.add_patch(Polygon(groove, facecolor=FRAME, edgecolor=INK, linewidth=1))
    wall_side = [(seat.SOLE_HALF, z), (seat.HALF_FOOT, z+seat.HALF_FOOT-seat.SOLE_HALF),
                 (seat.HALF_FOOT, z+seat.ENGAGEMENT+0.2),
                 (seat.P.wall_thickness/2, z+seat.ENGAGEMENT+2.8), (seat.P.wall_thickness/2, 12.5)]
    ax.add_patch(Polygon(wall_side + [(-x, y) for x, y in reversed(wall_side)],
                         facecolor=STONE, edgecolor=INK, linewidth=1))
    for sign in (-1,1):
        a, b = seat.RELIEF_HALF, seat.HALF_FOOT
        ax.plot([sign*a, sign*b], [z+a-seat.SOLE_HALF, z+b-seat.SOLE_HALF], color=RUST, lw=2.6)
    text(fig, 0.732, 0.67, "红线是 45° 承托面。\n直槽段每侧留 0.35 或 0.55 mm。\n脚尖下方另留 0.6 mm。", 11.8, color=MUTED)

    text(fig, 0.49, 0.407, "楼板边缘开通口", 15, True)
    ax = axes(fig, [0.485, 0.095, 0.23, 0.24])
    half = seat.EAR_WIDTH/2 + seat.SIDE_PLAY
    outer = seat.P.edge_offset - seat.HALF_PLATE
    inner = seat.EAR_BACK + seat.RADIAL_PLAY
    ax.set_xlim(-9,9); ax.set_ylim(-6.2,4.5)
    border = [(-9,4.5),(9,4.5),(9,outer),(half,outer),(half,inner),(-half,inner),(-half,outer),(-9,outer)]
    ax.add_patch(Polygon(border, facecolor=FRAME, edgecolor=INK, linewidth=1))
    block(ax, -seat.EAR_WIDTH/2, seat.EAR_FRONT, seat.EAR_WIDTH, seat.EAR_BACK-seat.EAR_FRONT, STONE, INK)
    text(fig, 0.732, 0.294, "俯视一处缺口。\n城垛左右各有 1.6 mm 余量。\n楼板的平面搁在四壁顶上。", 11.8, color=MUTED)
    fig.savefig(out / "open-seat.png", dpi=140, facecolor=PAPER)
    plt.close(fig)


def pinned(out):
    from . import pinned_seat as lock

    fig = plt.figure(figsize=(12.8, 7.1), facecolor=PAPER)
    text(fig, 0.045, 0.955, "能提起来的敞口榫槽", 24, True)
    text(fig, 0.047, 0.876, "墙竖直就位，横销沿墙内侧推入。每面墙都可以单独扣住。", 13, color=MUTED)

    quick, _ = lock.plates()
    base, panel, cap = [p[1] for p in quick[:3]]
    edge = seat.P.edges()[0]
    turn = Rot(0, 0, 170)
    levels = (seat.BASE_TOP, lock.DECK_Z+seat.DECK_TOP)
    objects = [(base, FRAME), (place_wall(panel, edge, lock.BASE_FOOT), STONE),
               (Pos(0, 0, lock.DECK_Z)*cap, FRAME)]
    objects += [(lock.key_on(edge, z), RUST) for z in levels]
    ax = axes(fig, [0.03, 0.155, 0.345, 0.62])
    iso(ax, [(turn*s,c) for s,c in objects])
    text(fig, 0.046, 0.778, "试件从院内看", 15, True)
    text(fig, 0.046, 0.137, "上销扣住楼板，下销扣住墙脚。\n这五件就是小样打印盘的全部零件。", 11.8, color=MUTED)

    text(fig, 0.395, 0.778, "横销穿过方榫", 15, True)
    ax = axes(fig, [0.39, 0.26, 0.27, 0.47])
    ax.set_xlim(-5.5, 8.0)
    ax.set_ylim(-7.3, 10.6)
    ax.add_patch(Rectangle((-lock.POST_X,-lock.POST_Y),2*lock.POST_X,2*lock.POST_Y,
                           fill=False, linestyle="--", edgecolor=MUTED, linewidth=1.1))
    for left,right in ((-lock.POST_X,-lock.BORE),(lock.BORE,lock.POST_X)):
        block(ax,left,-lock.POST_Y,right-left,2*lock.POST_Y,FRAME)
    vertices, tri = lock.clip().tessellate(0.04)
    triangles = np.asarray([tuple(v) for v in vertices])[tri]
    top = triangles[np.all(np.abs(triangles[:,:,2]-lock.PIN_H)<1e-4,axis=1)]
    ax.add_collection(PolyCollection(top[:,:,:2],facecolors=RUST,edgecolors=RUST,linewidths=0.4))
    ax.annotate("",(7.0,-3.55),(4.0,-3.55),arrowprops={"arrowstyle":"-|>","color":INK,"lw":1.8})
    ax.annotate("",(-0.5,10.25),(-0.5,8.20),arrowprops={"arrowstyle":"-|>","color":INK,"lw":1.8})
    text(fig, 0.394, 0.218, "俯视剖面，绿色是榫柱。\n直杆穿孔，侧钩扣在柱的另一面。", 11.8, color=MUTED)

    text(fig, 0.684, 0.70, "装好", 15, True)
    text(fig, 0.684, 0.637, "把销推到肩部靠住方榫。\n侧钩回弹后，反向轻拉横销，\n钩肩应当挡住它。", 12, color=MUTED)
    text(fig, 0.684, 0.445, "解锁", 15, True)
    text(fig, 0.684, 0.382, "按箭头把侧钩拨离榫柱，\n保持拨开，再沿销杆抽出。", 12, color=MUTED)
    fig.savefig(out / "pinned-seat.png", dpi=140, facecolor=PAPER)
    plt.close(fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=seat.DEFAULT_DIR)
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    setup_font()
    closing(args.out)
    open_seat(args.out)
    pinned(args.out)
