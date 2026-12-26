"""Draw app_data/shops.webp, the shophouses of the app: three fronts, first open and then shut.
Run with: blender -b --factory-startup -P art/shops.py"""
import math
from pathlib import Path

import bpy

CELL = 2.1  # a house is 2 wide, the rest is the gap to the next one
LOOK = {"open": dict(wall="#f0ad35", trim="#ffe9b8", roof="#c8792a", glass="#fff3cf", louvre="#a8611f", inside="#fff0c0"),
        "shut": dict(wall="#3a525d", trim="#4d6772", roof="#2b404a", glass="#22343d", louvre="#2b404a", inside="#22343d")}


def material(hex_code, glow=0.0):
    rgb = [int(hex_code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    colour = [*(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb), 1]
    m = bpy.data.materials.new(hex_code)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = colour
    p.inputs["Roughness"].default_value = 0.8
    p.inputs["Emission Color"].default_value = colour
    p.inputs["Emission Strength"].default_value = glow
    return m


def box(x, y, z, w, d, h, m, tilt=0.0):
    """Centred on x, its front at y and its foot at z."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y + d / 2, z + h / 2), rotation=(tilt, 0, 0))
    o = bpy.context.object
    o.scale = (w, d, h)
    o.data.materials.append(m)


def gable(x, z, h, m, depth=0.5):
    mesh = bpy.data.meshes.new("gable")
    front = [(x - 1, 0, z), (x + 1, 0, z), (x, 0, z + h)]
    mesh.from_pydata(front + [(side, depth, up) for side, _, up in front], [], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("gable", mesh))


def house(at, front, state):
    m = {k: material(v, 0.35 if state == "open" and k in ("glass", "inside") else 0) for k, v in LOOK[state].items()}
    box(at, 0, 0.95, 2, 1, 1.05, m["wall"])
    for x in (-0.91, 0.91):
        box(at + x, 0, 0, 0.18, 1, 0.95, m["wall"])
    box(at, -0.06, 0.95, 2, 0.1, 0.1, m["trim"])
    for x in (-0.45, 0.45):
        box(at + x, -0.03, 1.25, 0.4, 0.05, 0.55, m["glass"])
        for side in (-0.27, 0.27):
            box(at + x + side, -0.08, 1.22, 0.13, 0.08, 0.61, m["louvre"])
    if state == "open":
        box(at, 0.5, 0, 1.64, 0.1, 0.95, m["inside"])
        box(at + 0.32, 0.38, 0, 0.42, 0.1, 0.72, m["louvre"])
        box(at - 0.42, 0.2, 0, 0.62, 0.25, 0.3, m["roof"])
        box(at, -0.36, 0.78, 1.8, 0.42, 0.05, m["trim"], tilt=0.5)
    else:
        for i in range(7):
            box(at, 0.05, i * 0.135, 1.64, 0.1, 0.105, m["trim"])
        box(at, 0.1, 0, 1.64, 0.1, 0.95, m["glass"])
    if front == 0:
        gable(at, 2, 0.55, m["wall"])
        box(at, -0.05, 1.96, 2, 0.12, 0.09, m["trim"])
    elif front == 1:
        box(at, 0, 2, 2, 0.3, 0.2, m["wall"])
        box(at, 0, 2.2, 1.1, 0.3, 0.24, m["wall"])
        box(at, -0.05, 2.42, 1.2, 0.36, 0.08, m["trim"])
        box(at, -0.05, 1.96, 2, 0.12, 0.09, m["trim"])
    else:
        box(at, -0.16, 1.98, 2, 1.0, 0.09, m["roof"], tilt=0.5)
        for i in range(8):
            box(at - 0.875 + i * 0.25, -0.19, 2.03, 0.09, 1.0, 0.09, m["roof"], tilt=0.5)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for i, state in enumerate(LOOK):
        for front in range(3):
            house(CELL * (3 * i + front - 2.5), front, state)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type, camera.data.ortho_scale = "ORTHO", 6 * CELL
    tip = math.radians(12)
    camera.location = (0, -10 * math.cos(tip), 1.3 + 10 * math.sin(tip))
    camera.rotation_euler = (math.pi / 2 - tip, 0, 0)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 2.6, 0.15, (math.radians(48), 0, math.radians(-32))
    for o in (camera, sun):
        scene.collection.objects.link(o)
    scene.camera = camera
    scene.world = bpy.data.worlds.new("sky")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (1, 1, 1, 1), 0.55
    scene.render.engine, scene.cycles.samples, scene.cycles.seed = "CYCLES", 64, 1
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = 6 * 105, 130
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "WEBP", "RGBA"
    scene.render.image_settings.quality = 88
    scene.render.filepath = str(Path(__file__).parents[1] / "app_data/shops.webp")
    bpy.ops.render.render(write_still=True)
