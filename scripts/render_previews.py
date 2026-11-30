"""Render the castle kit's printable meshes with Blender 4.x in background mode.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
    -P scripts/render_previews.py

The optional arguments after `--` select a site directory and parts or overview.
"""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np


def surface(name, hex_color):
    srgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb]
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*linear, 1)
    shader.inputs["Roughness"].default_value = 0.63
    return material


def load_meshes(root, catalog):
    meshes = {}
    for part in catalog["parts"]:
        bpy.ops.wm.stl_import(filepath=str(root / "snap-kit" / part["stl"]), forward_axis="Y", up_axis="Z")
        obj = bpy.context.object
        mesh = obj.data
        mesh.materials.clear()
        mesh.materials.append(surface(part["id"], part["color"]))
        meshes[part["id"]] = mesh
        bpy.data.objects.remove(obj, do_unlink=True)
    return meshes


def board_cells(layout, board):
    for j in range(board["rows"]):
        for i in range(board["cols"]):
            yield {"id": chr(65+i)+str(j+1), "x": (i-(board["cols"]-1)/2)*layout["pitch"],
                   "y": (j-(board["rows"]-1)/2)*layout["pitch"]}


def overview_placements(layout, specimen):
    def with_children(part, xyz, angle, items):
        yield part, xyz, angle
        parent = Matrix.Translation(xyz) @ Matrix.Rotation(math.radians(angle), 4, "Z")
        for item in items:
            local = Matrix(np.asarray(item["matrix"]).reshape((4,4)).T.tolist())
            world = parent @ local
            yield item["part"], world.translation, world.to_euler()

    for cell in board_cells(layout, specimen["board"]):
        yield "base", (cell["x"], cell["y"], 0), 0
        for level, storey in enumerate(specimen["cells"].get(cell["id"], [])):
            z = layout["baseTop"] + level * (layout["wallRise"] + layout["floorRise"])
            for edge in layout["edges"]:
                if edge["id"] in storey:
                    part = storey[edge["id"]]
                    children = list(layout["auxiliary"]["firstWall"]) if level == 0 else []
                    if part == "frame":
                        children.extend(layout["auxiliary"]["frame"])
                    yield from with_children(part,(cell["x"]+edge["x"],cell["y"]+edge["y"],z-layout["seatDepth"]),edge["rz"],children)
                guard = storey.get(edge["id"] + "-top")
                if guard:
                    yield guard, (cell["x"]+edge["x"],cell["y"]+edge["y"],z+layout["wallRise"]-layout["seatDepth"]), edge["rz"]
            if "cap" in storey:
                yield from with_children(storey["cap"],(cell["x"],cell["y"],z+layout["wallRise"]),0,layout["auxiliary"]["cap"])


def frame_camera(scene, points, overview):
    direction = Vector((0.74, -1.68, 0.90) if overview else (0.72, -1.50, 0.88)).normalized()
    orientation = (-direction).to_track_quat("-Z", "Y")
    basis = np.asarray([orientation @ Vector((1, 0, 0)), orientation @ Vector((0, 1, 0)), direction])
    view = points @ basis.T
    center = (view.min(axis=0) + view.max(axis=0)) / 2
    width, height, depth = view.max(axis=0) - view.min(axis=0)
    aspect = scene.render.resolution_x / scene.render.resolution_y
    camera_data = bpy.data.cameras.new("Studio camera")
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.rotation_euler = orientation.to_euler()
    if overview:
        camera_data.lens = 57
        camera_data.sensor_fit = "HORIZONTAL"
        half_fov = camera_data.sensor_width / (2 * camera_data.lens)
        for _ in range(3):
            offsets = view - center
            extent = np.maximum(abs(offsets[:, 0]), aspect * abs(offsets[:, 1]))
            distance = np.max(extent / (half_fov * 0.83) + offsets[:, 2])
            projected = offsets[:, :2] / (distance - offsets[:, 2:3])
            center[:2] += (projected.min(axis=0) + projected.max(axis=0)) * distance / 2
    else:
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = max(width, height * aspect) / 0.90
        distance = max(width, height, depth) * 4
    camera_data.clip_end = distance * 20
    camera.location = Vector(center @ basis) + direction * distance


def area_light(scene, name, center, radius, offset, power, size, color):
    light = bpy.data.lights.new(name, "AREA")
    light.shape = "DISK"
    light.energy = power * radius ** 2
    light.size = size * radius
    light.color = color
    obj = bpy.data.objects.new(name, light)
    scene.collection.objects.link(obj)
    obj.location = center + radius * Vector(offset)
    obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()


def render(scene, meshes, placements, target, overview=False):
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    instances = []
    for part, xyz, rz in placements:
        obj = bpy.data.objects.new(part, meshes[part])
        scene.collection.objects.link(obj)
        obj.location = xyz
        if isinstance(rz, (float, int)):
            obj.rotation_euler.z = math.radians(rz)
        else:
            obj.rotation_euler = rz
        instances.append(obj)
    bpy.context.view_layer.update()
    world_vertices = []
    for obj in instances:
        local = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
        obj.data.vertices.foreach_get("co", local)
        transform = np.asarray(obj.matrix_world)
        world_vertices.append(local.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3])
    points = np.vstack(world_vertices)
    low, high = points.min(axis=0), points.max(axis=0)
    center = Vector((low + high) / 2)
    radius = float(max(high - low)) / 2
    scene.render.resolution_x, scene.render.resolution_y = (1240, 820) if overview else (420, 280)
    scene.render.film_transparent = not overview
    scene.render.image_settings.color_mode = "RGB" if overview else "RGBA"
    scene.cycles.samples = 44 if overview else 28
    frame_camera(scene, points, overview)
    area_light(scene, "Softbox", center, radius, (-1.35, -1.65, 2.45), 69, 1.55, (1, 0.92, 0.84))
    area_light(scene, "Fill", center, radius, (1.80, -0.35, 1.0), 13, 1.65, (0.88, 0.95, 1))
    area_light(scene, "Rim", center, radius, (0.45, 1.45, 2.15), 26, 1.35, (1, 0.97, 0.91))
    daylight = bpy.data.lights.new("Daylight", "SUN")
    daylight.energy = 1.45
    daylight.angle = math.radians(20)
    sun = bpy.data.objects.new(daylight.name, daylight)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((0.7, 1, -1.6)).to_track_quat("-Z", "Y").to_euler()
    if overview:
        bpy.ops.mesh.primitive_plane_add(size=radius * 90, location=(center.x, center.y, low[2] - 0.015))
        bpy.context.object.data.materials.append(surface("Matte mint background", "#cedfd2"))
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--only", choices=("parts", "overview", "guards"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    root = args.site.resolve()
    catalog = json.loads((root / "snap-kit" / "catalog.json").read_text())
    target = root / "previews"
    target.mkdir(parents=True, exist_ok=True)
    meshes = load_meshes(root, catalog)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    world = scene.world
    world.use_nodes = True
    sky = world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (0.91, 0.95, 1, 1)
    sky.inputs["Strength"].default_value = 0.43
    if args.only in (None, "parts", "guards"):
        for part in catalog["parts"]:
            if part["group"] != "accessory" and (args.only != "guards" or part["group"] == "figure"):
                key = part["id"]
                # Turn the sword guard slightly towards its equipment so the
                # silhouette of the upright blade stays clear of the helmet.
                angle = 14 if key == "guard-sword" else 0
                render(scene, meshes, [(key, (0, 0, 0), angle)], target / f"{key}.png")
    if args.only != "parts":
        examples = json.loads((root / "examples.json").read_text())
    if args.only in (None, "overview"):
        placements = overview_placements(catalog["layout"], examples["gatehouse"])
        render(scene, meshes, placements, target / "gatehouse.png", overview=True)
    if args.only in (None, "guards", "overview"):
        guards = [("guard-sword", (-27, 1, 0), 16),
                  ("guard-shield", (-3.5, -3, 0), 10),
                  ("guard-rider", (21, 4, 0), -12)]
        render(scene, meshes, guards, target / "guards.png", overview=True)
        placements = overview_placements(catalog["layout"], examples["guardWatch"])
        render(scene, meshes, placements, target / "guard-watch.png", overview=True)


if __name__ == "__main__":
    main()
