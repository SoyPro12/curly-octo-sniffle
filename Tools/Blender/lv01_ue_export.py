"""Exporteert het level 1-personage opnieuw naar FBX, in centimeters en zonder schaal op het rootbot.

Waarom: de FBX uit het pakket (SK_LV01_lo.fbx) is geschreven vanuit een genormaliseerd model (1 m hoog) met
global_scale 1.8. In Unreal krijgt het rootbot daardoor schaal 180 en staan de botten in fracties van een meter. De mesh
ziet er goed uit, maar de IK Retargeter rekent zonder die schaal en zet het personage 100 keer te groot neer.

Wat dit script doet, in Blender zonder venster (het bronbestand wordt niet bewaard):
    blender -b <Level1>/<lo|hi>/LV01.blend --factory-startup --python Tools/Blender/lv01_ue_export.py -- <uitvoer.fbx>
of, vanuit een FBX die Tripo al op het UE5-mannequinskelet zette (zoals LV01-Tripo-Base-Rig.fbx, ook 1 m hoog en
kijkend langs +X). De ingebedde textures komen dan als losse bestanden naast de uitvoer:
    blender -b --factory-startup --python Tools/Blender/lv01_ue_export.py -- <uitvoer.fbx> <bron.fbx>

1. de scène op centimeters zetten (unit scale 0.01), de armature en de mesh 180 keer groter maken (1 m genormaliseerd
   wordt 180 cm) en die schaal toepassen, ook op de shape keys;
2. het personage laten kijken langs -Y van Blender (+Y in Unreal, zoals de mannequin) en die draai toepassen;
3. exporteren zonder extra schaal (FBX_SCALE_NONE), zonder leaf bones en zonder animatie.
In Unreal heeft het rootbot dan schaal 1 en staan de botten in centimeters. De drivers van de armschuiven reizen niet
mee via FBX (zie de README van het pakket).
"""

import math
import os
import sys

import bpy

SCALE = 180.0  # genormaliseerd (1 eenheid hoog) naar 180 eenheden van 1 cm

arguments = sys.argv[sys.argv.index("--") + 1:]
out = arguments[0]
if len(arguments) > 1:
    # Een lege scène met alleen de FBX.
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=arguments[1], use_image_search=False)
    bpy.context.view_layer.update()
    # De textures zitten ingepakt in de FBX: schrijf ze ongewijzigd weg, met hun eigen naam, naast de uitvoer.
    for image in bpy.data.images:
        if image.packed_file is None:
            continue
        name = os.path.basename(image.filepath.replace("\\", "/")) or image.name + ".jpg"
        with open(os.path.join(os.path.dirname(os.path.abspath(out)), name), "wb") as handle:
            handle.write(image.packed_file.data)
        print("texture", name, image.size[0], "x", image.size[1])

armature = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.context.scene.objects if o.type == "MESH")
print("voor:", "armature schaal", tuple(armature.scale), "mesh hoogte", round(mesh.dimensions.z, 4))

units = bpy.context.scene.unit_settings
units.system = "METRIC"
units.scale_length = 0.01
units.length_unit = "CENTIMETERS"

bpy.ops.object.select_all(action="DESELECT")
armature.scale = [s * SCALE for s in armature.scale]
armature.location = [v * SCALE for v in armature.location]
bpy.context.view_layer.update()
for obj in (armature, mesh):
    obj.select_set(True)
bpy.context.view_layer.objects.active = armature
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.context.view_layer.update()


def facing():
    """Kijkrichting in Blender: van de enkel naar de bal van de voet, gemiddeld over beide voeten, plat op de vloer."""
    bones = armature.data.bones
    total = None
    for side in ("l", "r"):
        step = (armature.matrix_world @ bones["ball_" + side].head_local) - (armature.matrix_world @ bones["foot_" + side].head_local)
        total = step if total is None else total + step
    total.z = 0.0
    return total.normalized()


# Unreal verwacht een personage dat langs -Y van Blender kijkt (in Unreal +Y, zoals de mannequin). Het IK-retargeten
# rekent met rotaties in de ruimte van de mesh, dus een personage dat een andere kant op kijkt, krijgt elke draai van de
# mannequin rond de verkeerde as.
forward = facing()
angle = math.atan2(forward.x, -forward.y)  # hoek van -Y naar de huidige richting, tegen de klok in
print("kijkrichting voor:", tuple(round(v, 3) for v in forward), "draai:", round(math.degrees(angle), 1))
if abs(angle) > math.radians(1.0):
    armature.rotation_euler.z -= angle
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    bpy.context.view_layer.update()
forward = facing()
print("kijkrichting na:", tuple(round(v, 3) for v in forward))
assert forward.y < -0.99, forward


def skin_gap(bone_name):
    """Afstand (cm) van een bot tot de dichtste vertex: blijft klein als mesh en skelet samen gedraaid zijn."""
    point = armature.matrix_world @ armature.data.bones[bone_name].head_local
    return min((mesh.matrix_world @ v.co - point).length for v in mesh.data.vertices)


for bone_name in ("hand_r", "hand_l", "ball_r", "head"):
    gap = skin_gap(bone_name)
    print("afstand bot-mesh", bone_name, round(gap, 2))
    assert gap < 15.0, (bone_name, gap)
print("na:", "armature schaal", tuple(armature.scale), "mesh schaal", tuple(mesh.scale),
      "mesh hoogte", round(mesh.dimensions.z, 2),
      "shape keys", len(mesh.data.shape_keys.key_blocks) - 1 if mesh.data.shape_keys else 0)
assert 179.0 < mesh.dimensions.z < 181.0, mesh.dimensions.z

bpy.ops.export_scene.fbx(
    filepath=out,
    use_selection=True,
    object_types={"ARMATURE", "MESH"},
    apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_NONE",
    global_scale=1.0,
    add_leaf_bones=False,
    bake_anim=False,
    use_mesh_modifiers=False,
    mesh_smooth_type="FACE",
    path_mode="AUTO",
)
print("PASS", out)
