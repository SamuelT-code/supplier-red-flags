"""Draw app_data/night.webp, the street at the top of the app: ten shophouses at night, four of them shut.
Run with: blender -b --factory-startup -P art/night.py"""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from shops import CELL, box, house, material  # noqa: E402

SHUT = (1, 4, 5, 8)  # 41 in 100 companies closed, so four of ten
FRONTS = (0, 2, 1, 0, 2, 1, 0, 1, 2, 0)
TEST = "--draft" in sys.argv


def glossy(hex_code, rough):
    m = material(hex_code)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rough
    return m


def lamp(x, y, z, power, colour, size=0.1):
    o = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
    o.data.energy, o.data.color, o.data.shadow_soft_size, o.location = power, colour, size, (x, y, z)
    bpy.context.collection.objects.link(o)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
warm = (1.0, 0.62, 0.28)
for i, front in enumerate(FRONTS):
    x = CELL * (i - 4.5)
    house(x, front, "shut" if i in SHUT else "open")
    if i not in SHUT:
        lamp(x, -0.12, 0.72, 9, warm)       # under the awning
        lamp(x, -0.9, 1.75, 5, warm, 0.2)   # on the upper floor
box(0, -1.0, -0.4, 60, 3, 0.4, glossy("#55636e", 0.5))      # pavement and kerb
box(0, -12, -0.4, 60, 11.05, 0.26, glossy("#1c2731", 0.17))  # wet road
iron, bulb = material("#1a242d"), material("#ffd79a", 14)
for x in (CELL * -3, CELL * 1, CELL * 4):
    box(x, -0.7, 0, 0.07, 0.07, 2.35, iron)
    box(x, -0.86, 2.33, 0.09, 0.42, 0.05, iron)
    box(x, -0.9, 2.2, 0.16, 0.16, 0.13, bulb)
    lamp(x, -0.9, 2.1, 26, (1.0, 0.74, 0.42), 0.12)

camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
camera.data.lens, camera.location = 48, (0, -30, 2.3)
camera.data.shift_y = -0.016
camera.rotation_euler = (math.pi / 2 - math.radians(2.6), 0, 0)
moon = bpy.data.objects.new("moon", bpy.data.lights.new("moon", "SUN"))
moon.data.energy, moon.data.color, moon.data.angle = 1.5, (0.62, 0.78, 1.0), 0.1
moon.rotation_euler = (math.radians(52), 0, math.radians(38))
for o in (camera, moon):
    scene.collection.objects.link(o)
scene.camera = camera
scene.world = bpy.data.worlds.new("sky")
scene.world.use_nodes = True
sky = scene.world.node_tree.nodes["Background"]
sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.07, 0.13, 0.21, 1), 1.0
scene.render.engine, scene.cycles.samples, scene.cycles.seed = "CYCLES", 48 if TEST else 160, 1
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = 2432, 560
scene.render.resolution_percentage = 50 if TEST else 100
scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "WEBP", "RGBA"
scene.render.image_settings.quality = 84
scene.render.filepath = sys.argv[-1] if TEST else str(Path(__file__).parents[1] / "app_data/night.webp")
bpy.ops.render.render(write_still=True)
