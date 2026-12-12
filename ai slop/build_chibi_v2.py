"""Fresh standalone Blender script for a low-poly bear-hood chibi.
Run from Blender's Text Editor. Output: models/demo_chibi.blend
"""
import bpy
import math
from mathutils import Vector

OUT = "/Users/braj/Documents/Projects/vtuber/models/demo_chibi.blend"
bpy.ops.wm.read_factory_settings(use_empty=True)

# Materials
def mat(name, color, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = .72
    p.inputs["Metallic"].default_value = metallic
    return m
skin = mat("Skin_Mat", (.98,.72,.62))
shirt = mat("Shirt_Mat", (.06,.38,.82))
hairmat = mat("Hair_Mat", (.25,.105,.075))
hatmat = mat("Hat_Mat", (.07,.08,.095))
glassmat = mat("Glasses_Mat", (.025,.035,.05), .15)
white = mat("EyeWhite_Mat", (.98,.96,.87))
black = mat("EyeDark_Mat", (.018,.02,.025))

# Add primitive into the active object, then join into a named mesh. Geometry
# remains authored in world coordinates and each result is transform-applied.
def add_uv(name, loc, scale, material, seg=16, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=loc)
    o=bpy.context.active_object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth=True
    return o

def add_cube(name, loc, scale, material, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.active_object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("SoftEdges","BEVEL"); mod.width=bevel; mod.segments=2
        bpy.context.view_layer.objects.active=o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return o

def group_mesh(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join()
    o=bpy.context.active_object; o.name=name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return o

# Five separate deformable modules. Body pieces leave visible low-poly seams.
parts=[]
parts.append(add_uv("torso",(0,0,.62),(.235,.16,.25),shirt))
for side in (-1,1):
    parts.append(add_uv("sleeve",(side*.36,0,.69),(.235,.105,.105),shirt,12,8))
    parts.append(add_uv("leg",(side*.12,0,.30),(.095,.11,.20),shirt,12,8))
    parts.append(add_uv("shoe",(side*.12,-.055,.09),(.12,.16,.08),hatmat,12,8))
body=group_mesh("Body_Mesh",parts)

# Oversized head base; face points toward -Y.
headparts=[add_uv("cranium",(0,0,1.13),(.39,.34,.34),skin,24,16),
 add_uv("chin",(0,-.25,.91),(.20,.16,.13),skin), add_uv("nose",(0,-.347,1.13),(.045,.045,.055),skin,12,8)]
for side in (-1,1): headparts.append(add_uv("ear",(side*.37,0,1.12),(.10,.10,.13),skin,12,8))
head=group_mesh("Head_Mesh",headparts)
# Required face keys; small, localized deformations.
head.shape_key_add(name="Basis")
keys={n:head.shape_key_add(name=n) for n in ("eyeBlinkLeft","eyeBlinkRight","jawOpen","mouthSmileLeft","mouthSmileRight")}
for i,v in enumerate(head.data.vertices):
    x,y,z=v.co
    for side,n in ((1,"eyeBlinkLeft"),(-1,"eyeBlinkRight")):
        if y<-.25 and abs(x-side*.14)<.09 and abs(z-1.16)<.06:
            keys[n].data[i].co.z-=.025
    if y<-.25 and .88<z<1.0:
        keys["jawOpen"].data[i].co.z-=.025
    if y<-.27 and 1.0<z<1.08 and abs(x)>.07:
        n="mouthSmileLeft" if x>0 else "mouthSmileRight"
        keys[n].data[i].co.z+=.02

# Hair cap and separated fringe chunks, one Hair_Mesh object.
hp=[add_uv("cap",(0,.035,1.34),(.405,.34,.235),hairmat)]
for x in (-.19,0,.19): hp.append(add_uv("bang",(x,-.292,1.20),(.13,.09,.17),hairmat,12,8))
hair=group_mesh("Hair_Mesh",hp)
# Hood with rounded bear ears and face-opening brow/side padding.
hp=[add_uv("hood",(0,.035,1.285),(.43,.37,.285),hatmat,16,12)]
for side in (-1,1):
    hp.append(add_uv("hood_ear",(side*.34,-.01,1.49),(.12,.10,.13),hatmat,12,8))
hat=group_mesh("Hat_Mesh",hp)

# Goggles + eyes mounted on the face, all as one separate glasses/detail mesh.
gp=[]
for side in (-1,1):
    x=side*.155
    gp.append(add_uv("eye_white",(x,-.337,1.145),(.115,.035,.13),white,16,10))
    gp.append(add_uv("pupil",(x,-.368,1.14),(.065,.025,.085),black,12,8))
    # Polygonal goggle rims as torus operators aligned with the face.
    bpy.ops.mesh.primitive_torus_add(major_radius=.14, minor_radius=.022, major_segments=16, minor_segments=6, location=(x,-.378,1.36), rotation=(math.pi/2,0,0))
    o=bpy.context.active_object; o.name="goggle_rim"; o.data.materials.append(glassmat); gp.append(o)
glasses=group_mesh("Glasses_Mesh",gp)

# Basic armature and exact hierarchy.
ad=bpy.data.armatures.new("Chibi_ArmatureData")
arm=bpy.data.objects.new("Chibi_Armature",ad); bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm; arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
t=ad.edit_bones.new("torso"); t.head=(0,0,.45); t.tail=(0,0,.85)
h=ad.edit_bones.new("head"); h.head=(0,0,.85); h.tail=(0,0,1.45); h.parent=t
for nm, a, b in (("Lhand",(.18,0,.68),(.55,0,.60)),("Rhand",(-.18,0,.68),(-.55,0,.60))):
    bone=ad.edit_bones.new(nm); bone.head=a; bone.tail=b; bone.parent=t
bpy.ops.object.mode_set(mode="OBJECT")
arm.show_in_front=True

# Automatic weights; single evaluated operator context for each modular mesh.
for obj in (body,head,hair,hat,glasses):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    bpy.ops.object.select_all(action="DESELECT")

bpy.ops.wm.save_as_mainfile(filepath=OUT)
