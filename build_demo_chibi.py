"""Build and save a modular, low-poly chibi character in Blender 5.2.

Run this file from Blender's Scripting workspace or with Blender's Python runner.
The character faces -Y, stands on Z=0, and is approximately 1.5 m tall.
"""
import bpy
import math
from mathutils import Vector

OUTPUT_PATH = "/Users/braj/Documents/Projects/vtuber/models/demo_chibi.blend"

# Start with a truly empty scene.
bpy.ops.wm.read_factory_settings(use_empty=True)

# Mesh assembly helpers. Every mesh is authored directly in character space,
# avoiding temporary objects and leaving object transforms clean for rigging.
def add_uv_sphere(verts, faces, center, scale, segments=16, rings=12):
    cx, cy, cz = center
    sx, sy, sz = scale
    base = len(verts)
    for j in range(rings + 1):
        phi = math.pi * j / rings
        for i in whatrange(segments):
            theta = 2.0 * math.pi * i / segments
            verts.append((cx + sx * math.sin(phi) * math.cos(theta),
                          cy + sy * math.sin(phi) * math.sin(theta),
                          cz + sz * math.cos(phi)))
    for j in range(rings):
        for i in range(segments):
            a = base + j * segments + i
            b = base + j * segments + (i + 1) % segments
            c = base + (j + 1) * segments + (i + 1) % segments
            d = base + (j + 1) * segments + i
            if j != 0:
                faces.append((a, b, d))
            if j != rings - 1:
                faces.append((b, c, d))


def add_rings(verts, faces, rings, segments=12, axis="Z", cap=True):
    """Append a ring-swept solid. Each ring is (center, radius_x, radius_y)."""
    base = len(verts)
    for center, rx, ry in rings:
        cx, cy, cz = center
        for i in range(segments):
            ang = 2.0 * math.pi * i / segments
            u, v = rx * math.cos(ang), ry * math.sin(ang)
            if axis == "X":
                verts.append((cx, cy + u, cz + v))
            else:
                verts.append((cx + u, cy + v, cz))
    for j in range(len(rings) - 1):
        for i in range(segments):
            a = base + j * segments + i
            b = base + j * segments + (i + 1) % segments
            c = base + (j + 1) * segments + (i + 1) % segments
            d = base + (j + 1) * segments + i
            faces.append((a, b, c, d))
    if cap:
        faces.append(tuple(base + i for i in reversed(range(segments))))
        end = base + (len(rings) - 1) * segments
        faces.append(tuple(end + i for i in range(segments)))


def make_mesh_object(name, verts, faces, material):
    mesh = bpy.data.meshes.new(name + "_Geometry")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    # Flat low-poly surfaces everywhere except the intentionally smooth head.
    for poly in mesh.polygons:
        poly.use_smooth = name == "Head_Mesh"
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.select_set(False)
    return obj


def material(name, color, roughness=0.78, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

Skin_Mat = material("Skin_Mat", (0.98, 0.76, 0.68))
Shirt_Mat = material("Shirt_Mat", (0.08, 0.40, 0.82))
Hair_Mat = material("Hair_Mat", (0.28, 0.13, 0.10))
Hat_Mat = material("Hat_Mat", (0.075, 0.085, 0.105))
Glasses_Mat = material("Glasses_Mat", (0.035, 0.045, 0.06), metallic=0.15)

# Body: torso, two ring-built arms along X, and short legs, all one object.
v, f = [], []
add_rings(v, f, [((0, 0, .43), .18, .13), ((0, 0, .47), .23, .16),
                  ((0, 0, .70), .27, .17), ((0, 0, .77), .21, .14)], 16)
for sign in (-1, 1):
    # Stubby arms have a shoulder ring and a narrower wrist end.
    rings = [((sign * .17, -.005, .68), .115, .115),
             ((sign * .23, -.005, .68), .12, .12),
             ((sign * .40, -.005, .63), .105, .105),
             ((sign * .54, -.005, .60), .085, .085)]
    # Reverse ring order on the negative-X side so face normals remain consistent.
    if sign < 0:
        rings.reverse()
    add_rings(v, f, rings, 12, axis="X")
    # Stubby legs, feet at ground level.
    add_rings(v, f, [((sign * .115, .0, .13), .09, .11),
                     ((sign * .115, .0, .29), .10, .10),
                     ((sign * .115, .0, .43), .105, .10)], 12)
    add_uv_sphere(v, f, (sign * .115, -.035, .075), (.115, .16, .075), 12, 8)
body = make_mesh_object("Body_Mesh", v, f, Shirt_Mat)

# Head: large smooth cranium centered above the neck, plus integrated nose,
# ears and chin silhouette. The face points toward -Y.
v, f = [], []
add_uv_sphere(v, f, (0, 0, 1.14), (.39, .34, .34), 20, 16)
add_uv_sphere(v, f, (0, -.315, 1.015), (.19, .12, .145), 16, 10)  # chin
add_uv_sphere(v, f, (0, -.355, 1.145), (.055, .075, .075), 12, 8)  # nose
for sign in (-1, 1):
    add_uv_sphere(v, f, (sign * .385, 0, 1.13), (.10, .095, .135), 12, 8)
head = make_mesh_object("Head_Mesh", v, f, Skin_Mat)
sub = head.modifiers.new("Head_Soften", "SUBSURF")
sub.subdivision_type = "CATMULL_CLARK"
sub.levels = 1
sub.render_levels = 1
# Apply the head subdivision with an explicit object context. This avoids the
# incorrect-context poll error when the script is run from the Text Editor.
bpy.ops.object.select_all(action="DESELECT")
head.select_set(True)
bpy.context.view_layer.objects.active = head
with bpy.context.temp_override(object=head, active_object=head, selected_objects=[head], selected_editable_objects=[head]):
    bpy.ops.object.modifier_apply(modifier=sub.name)
head.select_set(False)

# Facial shape keys use small, localized vertex displacements on the front of
# the head. Coordinates are evaluated in the undeformed mesh's local space.
head.shape_key_add(name="Basis")
keys = {name: head.shape_key_add(name=name) for name in
        ("eyeBlinkLeft", "eyeBlinkRight", "jawOpen", "mouthSmileLeft", "mouthSmileRight")}
for i, vert in enumerate(head.data.vertices):
    x, y, z = vert.co
    # Character-left is +X. Blink keys close the eye area by compressing it
    # vertically and nudging the surface inward in a localized oval.
    for side, key_name in ((1, "eyeBlinkLeft"), (-1, "eyeBlinkRight")):
        dx = (x - side * .145) / .095
        dz = (z - 1.16) / .060
        if y < -.285 and dx * dx + dz * dz < 1.0:
            w = (1.0 - dx * dx - dz * dz) ** 0.5
            keys[key_name].data[i].co.z -= .035 * w
            keys[key_name].data[i].co.y += .010 * w
    # Lower chin/lower-face vertices for jaw opening.
    if y < -.25 and .90 < z < 1.045:
        w = max(0.0, 1.0 - abs(x) / .20) * max(0.0, 1.0 - abs(z - .99) / .07)
        keys["jawOpen"].data[i].co.z -= .045 * w
        keys["jawOpen"].data[i].co.y -= .035 * w
    # Lift the mouth corners into a subtle smile.
    if y < -.30 and 1.00 < z < 1.09:
        for side, key_name in ((1, "mouthSmileLeft"), (-1, "mouthSmileRight")):
            dx = abs(x - side * .11)
            w = max(0.0, 1.0 - dx / .085) * max(0.0, 1.0 - abs(z - 1.045) / .045)
            keys[key_name].data[i].co.z += .035 * w

# Hair: low-poly skull cap plus three swept fringe locks at the forehead.
v, f = [], []
add_uv_sphere(v, f, (0, .035, 1.30), (.405, .355, .27), 16, 10)
# Fringe locks as tapered ring-swept pieces oriented along Z.
for x, lean in ((-.19, -.035), (0, .0), (.19, .035)):
    add_rings(v, f, [((x, -.300, 1.235), .105, .075),
                     ((x + lean * .4, -.325, 1.17), .092, .070),
                     ((x + lean, -.315, 1.105), .012, .015)], 10)
hair = make_mesh_object("Hair_Mesh", v, f, Hair_Mat)

# Beanie crown and a broad ring brim.
v, f = [], []
# Soft oversized hood/cap and round bear ears.
add_uv_sphere(v, f, (0, .02, 1.285), (.425, .365, .285), 16, 12)
for sign in (-1, 1):
    add_uv_sphere(v, f, (sign * .34, -.015, 1.485), (.115, .10, .13), 12, 8)
# Hood edge framing the face.
add_rings(v, f, [((0, -.015, 1.30), .405, .35), ((0, -.02, 1.34), .415, .36)], 16)
hat = make_mesh_object("Hat_Mesh", v, f, Hat_Mat)

# Glasses: two polygonal rims, bridge and temples, a single separate mesh.
v, f = [], []
def add_torus_y(cx, cy, cz, major, minor, seg_major=16, seg_minor=6):
    base = len(v)
    for i in range(seg_major):
        a = 2 * math.pi * i / seg_major
        for j in range(seg_minor):
            b = 2 * math.pi * j / seg_minor
            radius = major + minor * math.cos(b)
            v.append((cx + radius * math.cos(a), cy + minor * math.sin(b), cz + radius * math.sin(a)))
    for i in range(seg_major):
        for j in range(seg_minor):
            a0 = base + i * seg_minor + j
            b0 = base + i * seg_minor + (j + 1) % seg_minor
            c0 = base + ((i + 1) % seg_major) * seg_minor + (j + 1) % seg_minor
            d0 = base + ((i + 1) % seg_major) * seg_minor + j
            f.append((a0, b0, c0, d0))
for x in (-.17, .17):
    add_torus_y(x, -.385, 1.355, .145, .025)
# bridge and temples as slender ring-built rods
add_rings(v, f, [((-.04, -.40, 1.355), .018, .018), ((0, -.41, 1.36), .018, .018), ((.04, -.40, 1.355), .018, .018)], 8, axis="X")
for sign in (-1, 1):
    add_rings(v, f, [((sign * .30, -.38, 1.355), .014, .014),
                     ((sign * .38, -.25, 1.34), .014, .014),
                     ((sign * .40, -.04, 1.30), .014, .014)], 8, axis="X")
glasses = make_mesh_object("Glasses_Mesh", v, f, Glasses_Mat)

# One deforming armature with the requested exact bone names and hierarchy.
arm_data = bpy.data.armatures.new("Chibi_ArmatureData")
arm = bpy.data.objects.new("Chibi_Armature", arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
edit = arm_data.edit_bones
root = edit.new("torso")
root.head = (0, 0, .45)
root.tail = (0, 0, .85)
head_bone = edit.new("head")
head_bone.head = (0, 0, .85)
head_bone.tail = (0, 0, 1.45)
head_bone.parent = root
head_bone.use_connect = False
left = edit.new("Lhand")
left.head = (.18, 0, .68)
left.tail = (.55, 0, .60)
left.parent = root
left.use_connect = False
right = edit.new("Rhand")
right.head = (-.18, 0, .68)
right.tail = (-.55, 0, .60)
right.parent = root
right.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
arm.show_in_front = True
arm.data.display_type = "OCTAHEDRAL"

# Bind every modular mesh using Blender's automatic heat weights. A deterministic
# bone-group fallback keeps the file usable if a Blender build cannot solve a
# tiny isolated component during automatic weighting.
def bind_mesh(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except (RuntimeError, ValueError):
        obj.parent = arm
        mod = obj.modifiers.new("Chibi_Armature", "ARMATURE")
        mod.object = arm
        for bone_name in ("torso", "head", "Lhand", "Rhand"):
            if obj.vertex_groups.get(bone_name) is None:
                obj.vertex_groups.new(name=bone_name)
        # Keep weights predictable on disconnected ornaments when auto weights fail.
        for vert in obj.data.vertices:
            if obj.name == "Body_Mesh":
                name = "Lhand" if vert.co.x > .28 else "Rhand" if vert.co.x < -.28 else "torso"
            else:
                name = "head" if obj.name != "Hat_Mesh" else "head"
            obj.vertex_groups[name].add([vert.index], 1.0, "REPLACE")
    finally:
        bpy.ops.object.select_all(action="DESELECT")

for obj in (body, head, hair, hat, glasses):
    bind_mesh(obj)

# Make the rig convenient to inspect on opening the file.
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
for obj in bpy.context.scene.objects:
    obj.select_set(False)
arm.select_set(True)

# Save to the requested project location.
bpy.ops.wm.save_as_mainfile(filepath=OUTPUT_PATH)
