"""Render low-poly, original cartoon scenes with Blender on CPU."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


BACKGROUNDS = {
    "animals": (0.40, 0.76, 0.88, 1),
    "dinosaurs": (0.48, 0.72, 0.48, 1),
    "food": (0.98, 0.72, 0.40, 1),
    "kindness": (0.90, 0.61, 0.72, 1),
    "learning": (0.55, 0.68, 0.92, 1),
    "nature": (0.49, 0.77, 0.57, 1),
    "science": (0.52, 0.63, 0.90, 1),
    "space": (0.20, 0.25, 0.48, 1),
    "weather": (0.48, 0.68, 0.84, 1),
}


def material(name, color, roughness=0.72):
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = color
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = roughness
    return mat


def add_sphere(name, location, scale, mat, segments=20):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments,
        ring_count=max(8, segments // 2),
        location=location,
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


def add_box(name, location, scale, mat, bevel=0.12):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Soft rounded edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def add_cylinder_between(name, start, end, radius, mat, vertices=12):
    start_vec = Vector(start)
    end_vec = Vector(end)
    direction = end_vec - start_vec
    midpoint = (start_vec + end_vec) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=direction.length,
        location=midpoint,
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    obj.data.materials.append(mat)
    return obj


def add_character(x, body_mat, accent_mat, scene_index):
    add_sphere("Pip body", (x, 0, 1.65), (0.68, 0.48, 0.82), body_mat)
    add_sphere("Pip head", (x, -0.02, 2.72), (0.82, 0.62, 0.70), body_mat)
    add_sphere("Pip antenna", (x, 0, 3.48), (0.12, 0.12, 0.18), accent_mat)
    add_cylinder_between("Pip antenna stem", (x, 0, 3.22), (x, 0, 3.43), 0.07, accent_mat)

    for eye_x in (x - 0.28, x + 0.28):
        add_sphere("Pip eye", (eye_x, -0.56, 2.78), (0.15, 0.10, 0.19), material("Eye white", (1, 1, 1, 1)))
        add_sphere("Pip pupil", (eye_x, -0.65, 2.77), (0.065, 0.05, 0.09), material("Pupil", (0.05, 0.08, 0.13, 1)))

    arm_lift = 0.48 if scene_index == 2 else -0.08
    add_cylinder_between(
        "Pip left arm",
        (x - 0.54, 0, 2.05),
        (x - 1.05, -0.02, 2.20 + arm_lift),
        0.12,
        body_mat,
    )
    add_cylinder_between(
        "Pip right arm",
        (x + 0.54, 0, 2.05),
        (x + 1.05, -0.02, 2.25 + arm_lift),
        0.12,
        body_mat,
    )
    for foot_x in (x - 0.38, x + 0.38):
        add_sphere("Pip foot", (foot_x, -0.02, 0.75), (0.30, 0.36, 0.18), accent_mat)


def add_friend(x, body_mat, beak_mat):
    add_sphere("Dot body", (x, 0.1, 1.10), (0.56, 0.44, 0.55), body_mat)
    add_sphere("Dot head", (x, 0.05, 1.78), (0.47, 0.40, 0.42), body_mat)
    add_sphere("Dot eye", (x - 0.12, -0.32, 1.84), (0.08, 0.06, 0.10), material("Dot eye", (0.06, 0.08, 0.10, 1)))
    beak = add_cylinder_between(
        "Dot beak",
        (x + 0.17, -0.28, 1.73),
        (x + 0.45, -0.28, 1.70),
        0.12,
        beak_mat,
        vertices=8,
    )
    beak.name = "Dot beak"
    add_sphere("Dot wing", (x - 0.36, -0.10, 1.12), (0.25, 0.18, 0.30), beak_mat)


def add_topic_prop(topic, x, scene_index, prop_mat, accent_mat):
    z = 2.15 + (scene_index % 2) * 0.18
    if topic == "space":
        planet = add_sphere("Toy planet", (x, 0.1, z), (0.70, 0.70, 0.70), prop_mat)
        planet.rotation_euler[1] = 0.25
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.90,
            minor_radius=0.10,
            major_segments=32,
            minor_segments=8,
            location=(x, 0.1, z),
            rotation=(0.45, 0.20, 0.10),
        )
        bpy.context.object.data.materials.append(accent_mat)
    elif topic == "animals":
        add_sphere("Friendly animal shell", (x, 0.1, z), (0.78, 0.60, 0.50), prop_mat)
        add_sphere("Friendly animal head", (x + 0.62, -0.05, z + 0.18), (0.34, 0.32, 0.34), accent_mat)
        for foot_x in (x - 0.42, x + 0.34):
            add_sphere("Friendly animal foot", (foot_x, 0.1, z - 0.48), (0.18, 0.24, 0.14), accent_mat)
    elif topic == "dinosaurs":
        add_sphere("Dino body", (x, 0.1, z), (0.72, 0.42, 0.45), prop_mat)
        add_sphere("Dino head", (x + 0.58, 0, z + 0.42), (0.42, 0.34, 0.40), accent_mat)
        add_cylinder_between("Dino tail", (x - 0.52, 0.1, z + 0.05), (x - 1.05, 0.15, z - 0.20), 0.20, prop_mat)
        for plate_x in (x - 0.25, x + 0.02, x + 0.28):
            add_sphere("Dino back plate", (plate_x, 0.1, z + 0.47), (0.16, 0.12, 0.22), accent_mat)
    elif topic == "food":
        for offset, fruit_mat in ((-0.42, prop_mat), (0, accent_mat), (0.42, material("Fruit green", (0.35, 0.78, 0.42, 1)))):
            add_sphere("Fruit", (x + offset, 0, z), (0.36, 0.34, 0.40), fruit_mat)
    elif topic == "learning":
        for offset, block_mat in ((-0.45, prop_mat), (0.0, accent_mat), (0.45, material("Block yellow", (1.0, 0.76, 0.25, 1)))):
            add_box("Learning block", (x + offset, 0.1, z - 0.2), (0.60, 0.55, 0.60), block_mat)
    elif topic == "nature":
        add_cylinder_between("Flower stem", (x, 0.2, 0.7), (x, 0.2, z), 0.10, accent_mat)
        add_sphere("Flower center", (x, 0.1, z + 0.45), (0.25, 0.22, 0.25), prop_mat)
        for petal_x, petal_z in ((-0.38, 0.45), (0.38, 0.45), (0, 0.82), (0, 0.08)):
            add_sphere("Flower petal", (x + petal_x, 0.1, z + petal_z), (0.25, 0.18, 0.25), accent_mat)
    elif topic == "science":
        add_sphere("Science orb", (x, 0.1, z), (0.72, 0.72, 0.72), prop_mat)
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.95,
            minor_radius=0.09,
            major_segments=28,
            minor_segments=8,
            location=(x, 0.1, z),
            rotation=(0.5, 0.15, 0.4),
        )
        bpy.context.object.data.materials.append(accent_mat)
    elif topic == "weather":
        for offset, scale in ((-0.40, 0.50), (0, 0.68), (0.42, 0.48)):
            add_sphere("Cloud puff", (x + offset, 0.1, z + offset * 0.18), (scale, 0.42, scale), prop_mat)
        if scene_index == 2:
            for offset in (-0.30, 0.10, 0.45):
                add_sphere("Raindrop", (x + offset, 0.0, z - 0.95), (0.10, 0.10, 0.20), accent_mat, segments=12)
    else:
        add_sphere("Colorful story prop", (x, 0.1, z), (0.70, 0.70, 0.70), prop_mat)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def build_scene(topic, scene_index):
    clear_scene()
    background = BACKGROUNDS.get(topic, (0.68, 0.68, 0.76, 1))
    world = bpy.data.worlds[0] if len(bpy.data.worlds) else bpy.data.worlds.new("Soft pastel world")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = background
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8

    floor_mat = material("Pastel floor", (background[0] * 0.88, background[1] * 0.88, background[2] * 0.88, 1))
    body_mat = material("Pip teal", (0.12, 0.62, 0.72, 1))
    accent_mat = material("Pip sunny yellow", (1.0, 0.68, 0.18, 1))
    prop_mat = material("Story prop", (0.93, 0.36, 0.42, 1))

    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    bpy.context.object.name = "Pastel stage"
    bpy.context.object.data.materials.append(floor_mat)
    add_character(-0.72, body_mat, accent_mat, scene_index)
    add_friend(1.02, material("Dot coral", (0.98, 0.53, 0.39, 1)), accent_mat)
    add_topic_prop(topic, 0.62, scene_index, prop_mat, accent_mat)

    for location, energy, size in (
        ((-4, -5, 8), 900, 6),
        ((5, 1, 6), 500, 5),
    ):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        direction = Vector((0, 0, 1.8)) - light.location
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.camera_add(location=(0, -11, 5.2))
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 8.0
    direction = Vector((0, 0, 2.75)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 540
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.color_mode = "RGB"


def animate(index, topic):
    """Pose the original meshes from rest each sample to avoid drift."""
    from math import sin, cos, tau
    from mathutils import Matrix

    rest = [(obj, obj.matrix_world.copy()) for obj in bpy.context.scene.objects
            if obj.type == "MESH" and obj.name != "Pastel stage"]
    T = Matrix.Translation

    def pivot(x, z, angle):
        return T((x, 0, z)) @ Matrix.Rotation(angle, 4, 'Y') @ T((-x, 0, -z))

    for sample in range(24):
        t = tau * sample / 24
        hop = max(0, sin(t)) ** 2
        for obj, base in rest:
            name = obj.name
            if name.startswith("Pip"):
                move = T((0.08*sin(t), 0, 0.32*hop))
                if name.endswith("arm"):
                    side = 1 if "right" in name else -1
                    angle = -side * (0.55 + 0.48*sin(2*t + side)) if index != 2 else side*0.35*sin(2*t)
                    move @= pivot(-0.72 + side*0.54, 2.05, angle)
                elif name.startswith(("Pip eye", "Pip pupil")) and sample in (16, 17):
                    move @= T((0, 0, 2.78)) @ Matrix.Diagonal((1, 1, 0.18, 1)) @ T((0, 0, -2.78))
                elif name.startswith("Pip pupil"):
                    move @= T((0.04*cos(t), 0, 0.025*sin(t)))
            elif name.startswith("Dot"):
                move = T((0.14*cos(t), 0, 0.46*max(0, -sin(t))**2))
                if name.startswith("Dot wing"):
                    move @= pivot(0.83, 1.17, 0.95*sin(3*t))
            else:
                wave = sin(t + 3*base.translation.x) if topic in ("food", "learning") else sin(t)
                move = T((0.13*cos(t), 0, 2.06 + 0.22*wave)) @ pivot(0.62, 2.2, 0.28*sin(t))
                if name.startswith("Raindrop"):
                    move @= T((0, 0, -0.7*((sample/12 + base.translation.x) % 1)))
            obj.matrix_world = move @ base
        yield sample


def parse_args():
    raw_args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--content", required=True)
    parser.add_argument("--output-dir", required=True)
    return parser.parse_args(raw_args)


def main():
    args = parse_args()
    content = json.loads(Path(args.content).read_text(encoding="utf-8"))
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for index, _scene in enumerate(content["scenes"]):
        build_scene(content["topic"], index)
        bpy.context.view_layer.update()
        for sample in animate(index, content["topic"]):
            path = output_dir / f"cartoon_scene_{index}_{sample}.png"
            bpy.context.scene.render.filepath = str(path)
            try:
                bpy.ops.render.render(write_still=True)
            except RuntimeError as exc:
                if "denois" not in str(exc).lower():
                    raise
                bpy.context.scene.cycles.use_denoising = False
                bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
