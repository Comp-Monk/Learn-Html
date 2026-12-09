import math
import os

import bpy
from mathutils import Vector


OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(OUTPUT_DIR, "Basic_House.blend")
GLB_PATH = os.path.join(OUTPUT_DIR, "Basic_House.glb")


def make_material(name, color, roughness=0.7, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = (*color, 1.0)
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = metallic
    return material


def create_mesh(name, vertices, faces, material, collection):
    mesh = bpy.data.meshes.new(name + " Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def create_box(name, center, size, material, collection, bevel=0.0):
    x, y, z = (dimension / 2 for dimension in size)
    vertices = [
        (-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
        (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
        (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    obj = create_mesh(name, vertices, faces, material, collection)
    obj.location = center
    if bevel:
        modifier = obj.modifiers.new("Soft edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def build_house():
    # Start with a clean scene so the script is safe to run on its own.
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    scene = bpy.context.scene
    collection = bpy.data.collections.new("Basic House")
    scene.collection.children.link(collection)

    walls = make_material("House | warm ivory", (0.82, 0.68, 0.48))
    roof_material = make_material("House | terracotta roof", (0.34, 0.075, 0.045))
    wood = make_material("House | oak door", (0.25, 0.095, 0.035))
    trim = make_material("House | painted trim", (0.94, 0.84, 0.66))
    glass = make_material("House | blue glass", (0.12, 0.48, 0.72), 0.22, 0.05)
    grass = make_material("Yard | soft green", (0.18, 0.32, 0.12))
    brass = make_material("House | brass hardware", (0.72, 0.42, 0.08), 0.28, 0.65)

    # Main walls and the two triangular gable ends.
    body_vertices = [
        (-2, -1.6, 0), (2, -1.6, 0), (2, 1.6, 0), (-2, 1.6, 0),
        (-2, -1.6, 3), (2, -1.6, 3), (2, 1.6, 3), (-2, 1.6, 3),
        (0, -1.6, 4.2), (0, 1.6, 4.2),
    ]
    body_faces = [
        (0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
        (3, 0, 4, 7), (4, 5, 8), (7, 9, 6), (4, 8, 9, 7),
    ]
    create_mesh("House | gabled walls", body_vertices, body_faces, walls, collection)

    roof_vertices = [
        (-2.3, -1.82, 3.0), (0, -1.82, 4.62), (2.3, -1.82, 3.0),
        (-2.3, 1.82, 3.0), (0, 1.82, 4.62), (2.3, 1.82, 3.0),
    ]
    roof = create_mesh(
        "House | pitched roof", roof_vertices, [(0, 1, 4, 3), (1, 2, 5, 4)],
        roof_material, collection,
    )
    roof.modifiers.new("Roof thickness", "SOLIDIFY").thickness = 0.14

    # The front of the house faces toward negative Y.
    create_box("Door | casing", (0, -1.68, 1.05), (1.08, 0.12, 2.18), trim, collection, 0.025)
    create_box("Door | oak panel", (0, -1.755, 1.04), (0.86, 0.08, 2.02), wood, collection, 0.025)
    create_box("Door | step", (0, -1.86, 0.08), (1.25, 0.42, 0.16), trim, collection, 0.025)

    for side, x in (("Left", -1.2), ("Right", 1.2)):
        create_box(
            "Window " + side + " | surround", (x, -1.69, 2.08),
            (1.02, 0.12, 1.02), trim, collection, 0.025,
        )
        create_box(
            "Window " + side + " | glass", (x, -1.765, 2.08),
            (0.82, 0.045, 0.82), glass, collection, 0.01,
        )
        create_box(
            "Window " + side + " | vertical muntin", (x, -1.80, 2.08),
            (0.045, 0.035, 0.82), trim, collection, 0.006,
        )
        create_box(
            "Window " + side + " | horizontal muntin", (x, -1.80, 2.08),
            (0.82, 0.035, 0.045), trim, collection, 0.006,
        )

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=16, ring_count=8, radius=0.075, location=(0.30, -1.82, 1.02)
    )
    knob = bpy.context.object
    knob.name = "Door | brass knob"
    for linked_collection in list(knob.users_collection):
        linked_collection.objects.unlink(knob)
    collection.objects.link(knob)
    knob.data.materials.append(brass)

    create_box("House | chimney", (-1.25, 0.55, 4.03), (0.48, 0.5, 1.15), walls, collection, 0.025)
    create_box("Yard | ground", (0, 0, -0.16), (16, 16, 0.2), grass, collection)

    # Camera, lights and render settings are kept outside the exported house collection.
    camera_data = bpy.data.cameras.new("House Camera")
    camera = bpy.data.objects.new("House Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (8.5, -12.5, 7.6)
    point_at(camera, (0, 0, 2.05))
    camera_data.lens = 42
    scene.camera = camera

    light_data = bpy.data.lights.new("Large softbox", "AREA")
    light = bpy.data.objects.new("Large softbox", light_data)
    scene.collection.objects.link(light)
    light.location = (1.5, -6.0, 9.0)
    light_data.energy = 1500
    light_data.shape = "DISK"
    light_data.size = 7
    point_at(light, (0, 0, 1.7))

    world = scene.world or bpy.data.worlds.new("House World")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background:
        background.inputs["Color"].default_value = (0.16, 0.20, 0.28, 1.0)
        background.inputs["Strength"].default_value = 0.6

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100

    bpy.ops.object.select_all(action="DESELECT")
    for obj in collection.objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = collection.objects.get("House | gabled walls")

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    result = bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format="GLB",
        use_selection=True,
    )
    if "FINISHED" not in result:
        raise RuntimeError("Blender did not finish exporting the GLB.")

    print("Saved Blender project:", BLEND_PATH)
    print("Exported glTF binary:", GLB_PATH)


if __name__ == "__main__":
    build_house()
