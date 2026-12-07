"""Build the editable player scene, game export, and studio preview in Blender."""

import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)


def material(name, color, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return mat


cloth = material("Jacket | deep petrol", (0.055, 0.16, 0.18))
cloth_light = material("Jacket | panels", (0.09, 0.23, 0.24))
cloth_dark = material("Cloth | charcoal", (0.045, 0.065, 0.075))
pants = material("Trousers | slate", (0.105, 0.14, 0.15))
leather = material("Leather | warm brown", (0.22, 0.105, 0.055))
leather_light = material("Leather | edges", (0.36, 0.20, 0.10))
skin = material("Skin | warm", (0.55, 0.32, 0.21))
hair = material("Hair | dark brown", (0.075, 0.047, 0.036))
metal = material("Metal | aged brass", (0.55, 0.38, 0.17), 0.48, 0.55)
eyes = material("Eyes", (0.025, 0.03, 0.027), 0.5)
sole = material("Boot soles", (0.055, 0.045, 0.039))

model = bpy.data.collections.new("PLAYER | game export")
bpy.context.scene.collection.children.link(model)


def move_to_model(obj, mat):
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    model.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def rings(name, levels, mat, sides=10):
    vertices = []
    for x, y, z, rx, ry in levels:
        for i in range(sides):
            angle = 2 * math.pi * i / sides
            vertices.append((x + rx * math.cos(angle), y + ry * math.sin(angle), z))
    faces = [tuple(reversed(range(sides)))]
    for j in range(len(levels) - 1):
        for i in range(sides):
            a = j * sides + i
            b = j * sides + (i + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces.append(tuple((len(levels) - 1) * sides + i for i in range(sides)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    model.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def ellipsoid(name, location, scale, mat, segments=12, ring_count=6):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=ring_count, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return move_to_model(obj, mat)


def box(name, location, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        modifier = obj.modifiers.new("Cut corners", "BEVEL")
        modifier.width = bevel
        modifier.segments = 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    return move_to_model(obj, mat)


def limb(name, start, end, radii, mat, sides=8):
    direction = Vector(end) - Vector(start)
    length = direction.length
    levels = [(0, 0, length * t, rx, ry) for t, rx, ry in radii]
    obj = rings(name, levels, mat, sides)
    obj.location = start
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    return obj


def strap(name, start, end, width, depth, mat):
    direction = Vector(end) - Vector(start)
    obj = box(name, (Vector(start) + Vector(end)) / 2,
              (width, depth, direction.length), mat, 0.004)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    return obj


# The character stands on Z=0, faces +Y, and is approximately 1.85 m tall.
rings("Torso | jacket", [
    (0, 0, 1.02, .19, .115), (0, 0, 1.13, .205, .13),
    (0, 0, 1.38, .245, .145), (0, 0, 1.50, .225, .125),
    (0, 0, 1.53, .13, .105),
], cloth, 12)
rings("Hip | jacket hem", [
    (0, 0, .98, .195, .115), (0, 0, 1.075, .205, .125)
], cloth_dark, 12)
rings("Collar", [
    (0, 0, 1.49, .15, .12), (0, 0, 1.56, .12, .105)
], cloth_dark, 10)
rings("Neck", [(0, 0, 1.52, .073, .07), (0, 0, 1.62, .073, .07)], skin)

# Head and restrained facial features.
rings("Head", [
    (0, 0, 1.58, .075, .075), (0, 0, 1.61, .105, .105),
    (0, 0, 1.70, .125, .12), (0, 0, 1.79, .115, .11),
    (0, 0, 1.83, .085, .085),
], skin, 12)
rings("Hair | cap", [
    (0, -.006, 1.765, .122, .11), (0, -.005, 1.81, .112, .106),
    (0, -.005, 1.85, .075, .075), (0, -.005, 1.86, .025, .03)
], hair, 12)
for side in (-1, 1):
    ellipsoid("Ear", (side * .124, 0, 1.695), (.023, .033, .045), skin, 8, 4)
    ellipsoid("Eye", (side * .047, .112, 1.708), (.013, .008, .008), eyes, 8, 4)
    brow = box("Brow", (side * .047, .113, 1.731), (.042, .008, .008), hair, .002)
    brow.rotation_euler[1] = side * -.09
ellipsoid("Nose", (0, .12, 1.682), (.018, .028, .028), skin, 8, 4)
box("Mouth", (0, .108, 1.645), (.034, .005, .004), leather, .001)

# Limbs are separate, named pieces for straightforward editing or rigging.
for side, label in ((-1, "L"), (1, "R")):
    hip = (side * .105, 0, 1.015)
    knee = (side * .115, .005, .56)
    ankle = (side * .12, -.005, .145)
    limb(f"{label} | thigh", hip, knee,
         [(0, .108, .105), (.45, .105, .10), (1, .078, .08)], pants)
    limb(f"{label} | shin", knee, ankle,
         [(0, .08, .08), (.55, .077, .075), (1, .063, .065)], pants)
    ellipsoid(f"{label} | knee guard", (side * .115, .074, .56),
              (.074, .035, .08), cloth_dark, 8, 4)
    rings(f"{label} | boot shaft", [
        (side * .12, 0, .11, .073, .075),
        (side * .12, 0, .29, .09, .09),
        (side * .12, 0, .31, .09, .09),
    ], leather, 8)
    box(f"{label} | boot", (side * .12, .045, .082), (.16, .27, .14), leather, .025)
    box(f"{label} | sole", (side * .12, .05, .025), (.165, .275, .05), sole, .012)
    box(f"{label} | boot strap", (side * .12, .095, .22), (.15, .015, .027), leather_light, .003)
    shoulder = (side * .23, 0, 1.44)
    elbow = (side * .34, 0, 1.16)
    wrist = (side * .38, .025, .94)
    ellipsoid(f"{label} | shoulder", shoulder, (.12, .13, .12), cloth_light, 10, 5)
    limb(f"{label} | upper sleeve", shoulder, elbow,
         [(0, .105, .105), (.5, .09, .09), (1, .073, .075)], cloth)
    ellipsoid(f"{label} | elbow", elbow, (.075, .075, .075), cloth_light, 8, 4)
    limb(f"{label} | lower sleeve", elbow, wrist,
         [(0, .075, .076), (.6, .069, .067), (1, .055, .058)], cloth_light)
    limb(f"{label} | cuff", (side * .374, .021, .98), wrist,
         [(0, .061, .062), (1, .059, .06)], leather)
    ellipsoid(f"{label} | hand", (side * .39, .03, .885), (.052, .045, .079), skin, 8, 5)
    ellipsoid(f"{label} | thumb", (side * .345, .064, .901), (.025, .024, .044), skin, 8, 4)

# Layered clothing and equipment, all part of the export.
rings("Belt", [(0, 0, 1.055, .207, .128), (0, 0, 1.105, .211, .131)], leather, 12)
box("Belt buckle", (0, .132, 1.08), (.065, .018, .045), metal, .006)
strap("Chest strap", (-.17, .124, 1.47), (.13, .143, 1.10), .047, .015, leather_light)
box("Strap clasp", (-.055, .151, 1.33), (.065, .014, .038), metal, .004)
box("Utility pouch", (.17, .11, 1.025), (.105, .065, .125), leather, .012)
box("Pouch flap", (.17, .147, 1.055), (.108, .015, .04), leather_light, .005)
ellipsoid("Pouch stud", (.17, .158, 1.05), (.008, .005, .008), metal, 8, 4)
strap("Jacket seam", (0, .13, 1.12), (0, .147, 1.46), .009, .008, cloth_dark)

# A separate studio collection stays in the editable scene but not the GLB.
studio = bpy.data.collections.new("STUDIO | not exported")
bpy.context.scene.collection.children.link(studio)


def studio_object(obj):
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    studio.objects.link(obj)


ground = material("Studio backdrop", (0.115, 0.145, 0.16))
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.005))
plane = bpy.context.object
plane.name = "Studio floor"
plane.data.materials.append(ground)
studio_object(plane)


def point_at(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def light(name, location, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    studio.objects.link(obj)
    obj.location = location
    point_at(obj, (0, 0, 1))


light("Key | warm softbox", (3, 4, 5), 500, 4, (1.0, .85, .72))
light("Fill | cool softbox", (-4, 2, 3), 280, 3, (.67, .82, 1.0))
light("Rim", (-1, -3, 3.5), 550, 2.5, (1.0, .82, .60))
camera_data = bpy.data.cameras.new("Portrait camera")
camera = bpy.data.objects.new("Portrait camera", camera_data)
studio.objects.link(camera)
camera.location = (2.6, 5.2, 2.5)
point_at(camera, (0, 0, .94))
camera_data.type = "ORTHO"
camera_data.ortho_scale = 2.35
bpy.context.scene.camera = camera

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.cycles.use_denoising = False
scene.world.color = (.15, .15, .15)
scene.render.resolution_x = 900
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.render.filepath = str(ROOT / "player-preview.png")

bpy.ops.object.select_all(action="DESELECT")
for obj in model.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = model.objects[0]
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "player.blend"))
bpy.ops.export_scene.gltf(
    filepath=str(ROOT / "player.glb"), export_format="GLB",
    use_selection=True, export_yup=True
)
bpy.ops.render.render(write_still=True)
