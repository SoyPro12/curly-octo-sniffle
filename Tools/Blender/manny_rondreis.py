"""Brengt Manny van Unreal naar Blender en ongewijzigd terug, en bewaart het vertrekpunt voor de modelleur.

Taak 0 van docs/specs/personage-lv01.md. Het level 1-personage komt op het skelet van Manny met exacte verhoudingen.
Dat werkt alleen als de weg Blender naar Unreal de rustpose van elk bot bewaart. Dit script bewijst de helft in Blender;
`Tools/EditorScripts/manny_rondreis_check.py` bewijst de andere helft in Unreal.

Invoer (uit `Tools/EditorScripts/manny_export.py`): `SKM_Manny_Simple.fbx` en `manny_skelet.json` in de werkmap.

Per variant schrijft het script in de submap `varianten` van de werkmap:
- `manny_basis_<variant>.blend`: de armature en de mesh van Manny, zonder schaal of draai op de objecten;
- `SKM_Manny_rondreis_<variant>.fbx`: dezelfde inhoud, opnieuw geëxporteerd;
- `manny_blender_<variant>.json`: wat Blender inlas, vergeleken met `manny_skelet.json`.
Met `--kies <variant>` komen `manny_basis.blend`, `SKM_Manny_rondreis.fbx` en `manny_blender.json` in de werkmap zelf,
als kopie van die variant. Gekozen is variant a (23 dec 2026): hij haalt de controle in Unreal.

Varianten:
- a: een scène in meters. Manny is ongeveer 1,8 eenheden hoog, wat doeksimulatie en beeldhouwen verwachten. De export
  maakt een tijdelijke kopie in centimeters, want Unreal wil botten in centimeters en een rootbot zonder schaal.
- b: een scène met unit scale 0.01 waarin Manny 180 eenheden hoog is, zoals `lv01_ue_export.py` het doet.

Draaien, zonder venster:

    blender -b --factory-startup --python Tools/Blender/manny_rondreis.py -- [--map <werkmap>] [--variant a|b|beide]
        [--kies a|b]

Het latere exportscript van het personage hergebruikt `IMPORT_SETTINGS`, `EXPORT_SETTINGS` en `export_for_unreal`:

    import sys; sys.path.insert(0, r"<repo>/Tools/Blender"); import manny_rondreis
    manny_rondreis.export_for_unreal(pad, armature, meshes)

Drie regels die de rondreis heel houden:
1. Het armature-object heet `Armature`. Unreal slaat een leeg bovenliggend object met die naam over; met een andere naam
   wordt het een extra rootbot.
2. De botten wijzen in Blender niet langs het lichaamsdeel. Dat hoort zo: ze houden de assen die ze in Unreal hebben
   (`automatic_bone_orientation=False`, hoofdas Y, tweede as X). Wie ze "rechtzet", verandert de rustpose.
3. Objecten die mee geëxporteerd worden, hebben geen eigen verplaatsing, draai of schaal.
"""

import json
import math
import os
import shutil
import sys

import bpy
from mathutils import Matrix

DEFAULT_DIR = r"C:\Users\Gebruiker\Claude projects\LV01-personage\manny"
SOURCE_FBX = "SKM_Manny_Simple.fbx"
SOURCE_JSON = "manny_skelet.json"
VARIANT_DIR = "varianten"
ARMATURE_NAME = "Armature"

# Grens van taak 0: zo ver mag een bot hoogstens afwijken van wat Unreal heeft.
MAX_TRANSLATION_CM = 0.001
MAX_ROTATION_DEG = 0.01
# Lengte van het teruggezette rootbot. De lengte van een bot gaat niet mee naar Unreal.
ROOT_BONE_LENGTH_CM = 10.0

VARIANTS = {
    "a": {"scale_length": 1.0, "length_unit": "METERS", "uitleg": "scène in meters, Manny 1,8 eenheden hoog"},
    "b": {"scale_length": 0.01, "length_unit": "CENTIMETERS", "uitleg": "unit scale 0.01, Manny 180 eenheden hoog"},
}

# Import: de botmatrices van de FBX blijven staan. Geen automatische botoriëntatie, en hoofdas Y met tweede as X is
# de combinatie waarbij de importer geen correctie toepast.
IMPORT_SETTINGS = {
    "use_anim": False,
    "automatic_bone_orientation": False,
    "primary_bone_axis": "Y",
    "secondary_bone_axis": "X",
    "ignore_leaf_bones": False,
    "force_connect_children": False,
    "use_prepost_rot": True,
    "use_manual_orientation": False,
    "bake_space_transform": False,
    "global_scale": 1.0,
    "use_custom_normals": True,
    "use_image_search": False,
}

# Export: Z omhoog en vooruit langs Y is wat Unreal zelf in zijn FBX schrijft, dus er komt geen draai op de objecten.
# FBX_SCALE_NONE met een scène op 0.01 geeft UnitScaleFactor 1 (centimeters) en schaal 1 op elk object.
EXPORT_SETTINGS = {
    "use_selection": True,
    "object_types": {"ARMATURE", "MESH"},
    "apply_unit_scale": True,
    "apply_scale_options": "FBX_SCALE_NONE",
    "global_scale": 1.0,
    "axis_forward": "Y",
    "axis_up": "Z",
    "bake_space_transform": False,
    "primary_bone_axis": "Y",
    "secondary_bone_axis": "X",
    "armature_nodetype": "NULL",
    "use_armature_deform_only": False,
    "add_leaf_bones": False,
    "bake_anim": False,
    "use_mesh_modifiers": False,
    "mesh_smooth_type": "FACE",
    "use_tspace": False,
    "use_custom_props": False,
    "path_mode": "AUTO",
    "embed_textures": False,
}


# ---------------------------------------------------------------- rekenen in dubbele precisie
# mathutils rekent met enkele precisie. Een hoek uit een inproduct is dan maar tot 0,02 graden nauwkeurig, meer dan de
# grens. Daarom gaat de vergelijking via gewone Python-floats.


def _rot(matrix):
    return [[float(matrix[i][j]) for j in range(3)] for i in range(3)]


def _pos(matrix):
    return [float(matrix[i][3]) for i in range(3)]


def _transpose(a):
    return [[a[j][i] for j in range(3)] for i in range(3)]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _mulv(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def _quat_to_rot(x, y, z, w):
    n = math.sqrt(x * x + y * y + z * z + w * w)
    x, y, z, w = x / n, y / n, z / n, w / n
    return [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]


def _angle_deg(a, b):
    """Hoek tussen twee rotatiematrices, nauwkeurig bij heel kleine hoeken."""
    e = _mul(_transpose(a), b)
    s = 0.5 * math.sqrt((e[2][1] - e[1][2]) ** 2 + (e[0][2] - e[2][0]) ** 2 + (e[1][0] - e[0][1]) ** 2)
    c = 0.5 * (e[0][0] + e[1][1] + e[2][2] - 1.0)
    return math.degrees(math.atan2(s, c))


# ---------------------------------------------------------------- scène


def to_cm(scene=None):
    """Hoeveel centimeter één Blender-eenheid is in deze scène."""
    scene = scene or bpy.context.scene
    # scale_length is een float van 32 bits: 0.01 komt terug als 0.00999999977. Afronden houdt de factor zuiver.
    return round(scene.unit_settings.scale_length * 100.0, 6)


def new_scene(variant):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    units = bpy.context.scene.unit_settings
    units.system = "METRIC"
    units.scale_length = VARIANTS[variant]["scale_length"]
    units.length_unit = VARIANTS[variant]["length_unit"]


def import_manny(fbx_path):
    """Importeert de FBX uit Unreal en geeft (armature, meshes, overige objecten, wat de importer op de objecten zette).

    Unreal schrijft een leeg object met de naam van de mesh, daaronder het rootbot en daaronder de mesh. De importer
    van Blender maakt van dat rootbot het armature-object zelf, zodat het als bot verdwijnt. `restore_root_bone` zet het
    terug.
    """
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path, **IMPORT_SETTINGS)
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before]
    armatures = [o for o in new if o.type == "ARMATURE"]
    meshes = [o for o in new if o.type == "MESH"]
    others = [o for o in new if o.type not in ("ARMATURE", "MESH")]
    if len(armatures) != 1 or not meshes:
        raise RuntimeError(f"Verwacht één armature en minstens één mesh, kreeg {[(o.name, o.type) for o in new]}")
    raw = {o.name: {"type": o.type, "schaal": [round(v, 6) for v in o.scale],
                    "draai_graden": [round(math.degrees(v), 4) for v in o.rotation_euler],
                    "plaats": [round(v, 6) for v in o.location],
                    "ouder": o.parent.name if o.parent else None} for o in new}
    # De FBX verwijst naar textures op de schijf van Epic. Die bestaan hier niet en geven alleen waarschuwingen.
    for image in list(bpy.data.images):
        bpy.data.images.remove(image)
    return armatures[0], meshes, others, raw


def normalize(armature, meshes, others=()):
    """Zet de schaal en draai van de objecten in hun data, zodat elk object op de oorsprong staat met schaal 1.

    Een FBX in centimeters komt in een scène in meters binnen met schaal 0.01 op het bovenste object. Doeksimulatie en
    beeldhouwen werken daar slecht mee, dus de schaal gaat in de botten en de vertices. De lege objecten van de import
    verdwijnen, en de meshes krijgen de naam die ze in de FBX hadden.
    """
    bpy.context.view_layer.update()
    identity = Matrix.Identity(4)
    mesh_worlds = [m.matrix_world.copy() for m in meshes]
    armature_world = armature.matrix_world.copy()
    for mesh, world in zip(meshes, mesh_worlds):
        mesh.parent = None
        mesh.matrix_parent_inverse = identity
        mesh.data.transform(world, shape_keys=True)
        mesh.matrix_world = identity
    armature.parent = None
    armature.matrix_parent_inverse = identity
    armature.data.transform(armature_world)
    armature.matrix_world = identity
    for obj in others:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.view_layer.update()
    for mesh in meshes:
        mesh.parent = armature
        mesh.matrix_parent_inverse = identity
        mesh.matrix_basis = identity
        mesh.name = mesh.name.rsplit(".", 1)[0] if mesh.name[-4:-3] == "." and mesh.name[-3:].isdigit() else mesh.name
        for modifier in mesh.modifiers:
            if modifier.type == "ARMATURE":
                modifier.object = armature
    armature.name = ARMATURE_NAME
    armature.data.name = ARMATURE_NAME
    bpy.context.view_layer.update()


def _unreal_matrix(transform):
    """Een transformatie uit `manny_skelet.json` (componentruimte) als matrix in Blender-eenheden en FBX-assen.

    Unreal is linkshandig en de FBX rechtshandig: de Y-as keert om. Een translatie (x, y, z) wordt (x, -y, z) en een
    quaternion (x, y, z, w) wordt (-x, y, -z, w).
    """
    factor = to_cm()
    x, y, z = transform["translatie"]
    qx, qy, qz, qw = transform["rotatie"]
    r = _quat_to_rot(-qx, qy, -qz, qw)
    return Matrix(((r[0][0], r[0][1], r[0][2], x / factor), (r[1][0], r[1][1], r[1][2], -y / factor),
                   (r[2][0], r[2][1], r[2][2], z / factor), (0.0, 0.0, 0.0, 1.0)))


def restore_root_bone(armature, unreal_data):
    """Zet het rootbot terug dat de importer van Blender tot armature-object maakte. Geeft de naam, of None."""
    root = unreal_data["botten"][0]
    if root["ouder"] is not None:
        raise RuntimeError("Het eerste bot in manny_skelet.json is niet de root")
    if root["naam"] in armature.data.bones:
        return None
    children = [b["naam"] for b in unreal_data["botten"] if b["ouder"] == root["naam"]]
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    edit_bones = armature.data.edit_bones
    bone = edit_bones.new(root["naam"])
    bone.head = (0.0, 0.0, 0.0)
    bone.tail = (0.0, ROOT_BONE_LENGTH_CM / to_cm(), 0.0)
    bone.matrix = _unreal_matrix(root["component"])
    for name in children:
        edit_bones[name].parent = bone
        edit_bones[name].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    return root["naam"]


def snap_bones_to_unreal(armature, unreal_data):
    """Zet elk bot van Manny op de rustpose uit `manny_skelet.json`.

    Zo hangt de rustpose in Blender niet af van wat de importer van de FBX maakte (in een scène in meters schaalt hij
    alles met 0.01), maar van de waarden van Unreal zelf. Wat overblijft is de afronding van Blender, dat een bot als
    kop, staart en rol in floats van 32 bits bewaart: tot ongeveer 0,0003 cm en 0,0009 graden, ver onder de grens. Een
    langer bot verandert daar niets aan (gemeten met 10 en 40 cm), dus de lengtes blijven zoals de importer ze koos.
    """
    by_name = {b["naam"]: b for b in unreal_data["botten"]}
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    for bone in armature.data.edit_bones:
        source = by_name.get(bone.name)
        if source is None:
            continue
        bone.use_connect = False
        bone.matrix = _unreal_matrix(source["component"])
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def _is_identity(matrix, tolerance=1e-6):
    identity = Matrix.Identity(4)
    return all(abs(matrix[i][j] - identity[i][j]) <= tolerance for i in range(4) for j in range(4))


# ---------------------------------------------------------------- vergelijken met Unreal


def blender_bones(armature):
    """De botten zoals de FBX ze krijgt: naam, ouder en lokale rusttransformatie in centimeters (FBX-assen)."""
    factor = to_cm()
    bones = []
    for bone in armature.data.bones:
        rot, pos = _rot(bone.matrix_local), _pos(bone.matrix_local)
        if bone.parent:
            parent_rot, parent_pos = _rot(bone.parent.matrix_local), _pos(bone.parent.matrix_local)
            inverse = _transpose(parent_rot)
            local_rot = _mul(inverse, rot)
            local_pos = _mulv(inverse, [c - p for c, p in zip(pos, parent_pos)])
        else:
            local_rot, local_pos = rot, pos
        bones.append({"naam": bone.name, "ouder": bone.parent.name if bone.parent else None,
                      "lokaal_cm": [v * factor for v in local_pos], "lokaal_rot": local_rot,
                      "kop_cm": [v * factor for v in pos]})
    return bones


def compare_with_unreal(armature, unreal_data):
    """Vergelijkt de rustpose in Blender met `manny_skelet.json`.

    Unreal is linkshandig en de FBX rechtshandig: de Y-as keert om. Een translatie (x, y, z) wordt (x, -y, z) en een
    quaternion (x, y, z, w) wordt (-x, y, -z, w).
    """
    mine = {b["naam"]: b for b in blender_bones(armature)}
    theirs = unreal_data["botten"]
    missing = [b["naam"] for b in theirs if b["naam"] not in mine]
    extra = [n for n in mine if n not in {b["naam"] for b in theirs}]
    wrong_parent = []
    worst_t, worst_r = (0.0, None), (0.0, None)
    for bone in theirs:
        other = mine.get(bone["naam"])
        if other is None:
            continue
        if other["ouder"] != bone["ouder"]:
            wrong_parent.append({"bot": bone["naam"], "verwacht": bone["ouder"], "gevonden": other["ouder"]})
        x, y, z = bone["lokaal"]["translatie"]
        qx, qy, qz, qw = bone["lokaal"]["rotatie"]
        delta_t = math.dist(other["lokaal_cm"], [x, -y, z])
        delta_r = _angle_deg(_quat_to_rot(-qx, qy, -qz, qw), other["lokaal_rot"])
        if delta_t > worst_t[0]:
            worst_t = (delta_t, bone["naam"])
        if delta_r > worst_r[0]:
            worst_r = (delta_r, bone["naam"])
    passed = (not missing and not extra and not wrong_parent
              and worst_t[0] < MAX_TRANSLATION_CM and worst_r[0] < MAX_ROTATION_DEG)
    return {
        "geslaagd": passed,
        "aantal_botten": {"unreal": len(theirs), "blender": len(mine)},
        "zelfde_volgorde": [b["naam"] for b in theirs] == list(mine),
        "ontbrekende_botten": missing,
        "extra_botten": extra,
        "verkeerde_ouder": wrong_parent,
        "grootste_afwijking": {"translatie_cm": {"waarde": worst_t[0], "bot": worst_t[1]},
                               "rotatie_graden": {"waarde": worst_r[0], "bot": worst_r[1]}},
        "grens": {"translatie_cm": MAX_TRANSLATION_CM, "rotatie_graden": MAX_ROTATION_DEG},
    }


def mesh_extent_cm(meshes):
    """Laagste en hoogste punt van de vertices in centimeters (FBX-assen: het personage kijkt langs -Y)."""
    factor = to_cm()
    low, high = [math.inf] * 3, [-math.inf] * 3
    for mesh in meshes:
        for vertex in mesh.data.vertices:
            co = mesh.matrix_world @ vertex.co
            for i in range(3):
                low[i] = min(low[i], co[i] * factor)
                high[i] = max(high[i], co[i] * factor)
    return {"min": low, "max": high}


# ---------------------------------------------------------------- export


def export_for_unreal(path, armature, meshes):
    """Schrijft de armature en de meshes als FBX die Unreal inleest met botten in centimeters en een rootbot op schaal 1.

    Staat de scène niet op unit scale 0.01, dan gaat de export via tijdelijke kopieën die naar centimeters geschaald
    zijn. De eigen objecten blijven onaangeroerd. De kopie van de armature krijgt voor de duur van de export de naam
    `Armature` (zie regel 1 bovenaan).
    """
    scene = bpy.context.scene
    view_layer = bpy.context.view_layer
    for obj in [armature] + list(meshes):
        if not _is_identity(obj.matrix_world):
            raise RuntimeError(f"{obj.name} heeft een eigen verplaatsing, draai of schaal: pas die eerst toe")
    factor = to_cm(scene)
    old_scale_length = scene.unit_settings.scale_length
    old_pose_position = armature.data.pose_position
    renamed, copies = [], []
    export_armature, export_meshes = armature, list(meshes)
    try:
        if abs(factor - 1.0) > 1e-6:
            scale = Matrix.Scale(factor, 4)

            def duplicate(obj):
                name = obj.name
                copy = obj.copy()
                copy.data = obj.data.copy()
                obj.name = name + "__bron"
                copy.name = name
                renamed.append((obj, name))
                copies.append(copy)
                scene.collection.objects.link(copy)
                return copy

            export_armature = duplicate(armature)
            export_armature.data.transform(scale)
            export_meshes = []
            for mesh in meshes:
                copy = duplicate(mesh)
                copy.data.transform(scale, shape_keys=True)
                copy.parent = export_armature
                copy.matrix_parent_inverse = Matrix.Identity(4)
                for modifier in copy.modifiers:
                    if modifier.type == "ARMATURE" and modifier.object == armature:
                        modifier.object = export_armature
                export_meshes.append(copy)
            scene.unit_settings.scale_length = 0.01
        export_armature.name = ARMATURE_NAME
        export_armature.data.pose_position = "REST"
        view_layer.update()
        for obj in view_layer.objects:
            obj.select_set(False)
        for obj in [export_armature] + export_meshes:
            obj.select_set(True)
        view_layer.objects.active = export_armature
        bpy.ops.export_scene.fbx(filepath=path, **EXPORT_SETTINGS)
    finally:
        for copy in copies:
            data = copy.data
            bpy.data.objects.remove(copy, do_unlink=True)
            if data.users == 0:
                (bpy.data.armatures if isinstance(data, bpy.types.Armature) else bpy.data.meshes).remove(data)
        for obj, name in renamed:
            obj.name = name
        scene.unit_settings.scale_length = old_scale_length
        armature.data.pose_position = old_pose_position
        view_layer.update()
    return {"instellingen": {k: (sorted(v) if isinstance(v, set) else v) for k, v in EXPORT_SETTINGS.items()},
            "via_kopie_in_centimeters": bool(copies), "schaalfactor": factor}


# ---------------------------------------------------------------- de rondreis


NOTE = """Vertrekpunt voor het level 1-personage: de armature en de mesh van Manny (SKM_Manny_Simple, UE 5.9).
Gemaakt door Tools/Blender/manny_rondreis.py. Variant {variant}: {uitleg}.

Regels, anders klopt de rustpose in Unreal niet meer:
1. Het armature-object blijft 'Armature' heten.
2. Verplaats, draai, hernoem of verwijder geen bot van Manny. Een extra bot hangt onder een bot van Manny of
   onder een ander extra bot, nooit tussen twee botten van Manny in. Met extra botten is de rondreis nog niet getest.
   De botten wijzen niet langs het lichaamsdeel: ze hebben de assen van Unreal. Zet ze niet recht.
3. Objecten die naar Unreal gaan, hebben geen eigen verplaatsing, draai of schaal.
4. Exporteer met manny_rondreis.export_for_unreal(pad, armature, meshes), niet met de hand.
De mesh van Manny is maatvoering. Hij is van Epic en gaat niet mee in het personage.
"""


def round_trip(variant, work_dir, unreal_data):
    new_scene(variant)
    armature, meshes, others, raw = import_manny(os.path.join(work_dir, SOURCE_FBX))
    normalize(armature, meshes, others)
    restored = restore_root_bone(armature, unreal_data)
    as_imported = compare_with_unreal(armature, unreal_data)
    snap_bones_to_unreal(armature, unreal_data)

    collection = bpy.data.collections.new("Manny")
    bpy.context.scene.collection.children.link(collection)
    for obj in [armature] + meshes:
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        collection.objects.link(obj)
    armature.show_in_front = True
    text = bpy.data.texts.new("LEESMIJ_manny_basis")
    text.write(NOTE.format(variant=variant, uitleg=VARIANTS[variant]["uitleg"]))
    text.use_fake_user = True
    bpy.context.view_layer.update()

    comparison = compare_with_unreal(armature, unreal_data)
    extent = mesh_extent_cm(meshes)
    out_dir = os.path.join(work_dir, VARIANT_DIR)
    os.makedirs(out_dir, exist_ok=True)
    fbx_out = os.path.join(out_dir, f"SKM_Manny_rondreis_{variant}.fbx")
    export = export_for_unreal(fbx_out, armature, meshes)
    after = compare_with_unreal(armature, unreal_data)

    blend_out = os.path.join(out_dir, f"manny_basis_{variant}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out, compress=True)

    report = {
        "variant": variant,
        "uitleg": VARIANTS[variant]["uitleg"],
        "blender": bpy.app.version_string,
        "scene": {"scale_length": bpy.context.scene.unit_settings.scale_length,
                  "length_unit": bpy.context.scene.unit_settings.length_unit, "cm_per_eenheid": to_cm()},
        "import": {"instellingen": IMPORT_SETTINGS, "objecten_zoals_ingelezen": raw,
                   "rootbot_teruggezet": restored,
                   "afwijking_voor_het_bijstellen": as_imported["grootste_afwijking"]},
        "objecten": {"armature": armature.name, "meshes": [m.name for m in meshes],
                     "vertices": sum(len(m.data.vertices) for m in meshes),
                     "vlakken": sum(len(m.data.polygons) for m in meshes),
                     "vertexgroepen": sum(len(m.vertex_groups) for m in meshes),
                     "materialen": sorted({s.material.name for m in meshes for s in m.material_slots if s.material}),
                     "hoogte_in_eenheden": (extent["max"][2] - extent["min"][2]) / to_cm()},
        "mesh_cm": extent,
        "rustpose_tegen_unreal": comparison,
        "rustpose_ongewijzigd_na_export": after["grootste_afwijking"] == comparison["grootste_afwijking"],
        "export": dict(export, bestand=os.path.basename(fbx_out), bytes=os.path.getsize(fbx_out)),
        "blend": os.path.basename(blend_out),
    }
    with open(os.path.join(out_dir, f"manny_blender_{variant}.json"), "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False)
    worst = comparison["grootste_afwijking"]
    print(f"[manny] variant {variant}: {'PASS' if comparison['geslaagd'] else 'FAIL'}, "
          f"{comparison['aantal_botten']['blender']} botten, grootste afwijking "
          f"{worst['translatie_cm']['waarde']:.3e} cm ({worst['translatie_cm']['bot']}), "
          f"{worst['rotatie_graden']['waarde']:.3e} graden ({worst['rotatie_graden']['bot']}), "
          f"hoogte {report['objecten']['hoogte_in_eenheden']:.4f} eenheden")
    return comparison["geslaagd"]


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def option(name, default):
        return arguments[arguments.index(name) + 1] if name in arguments else default

    work_dir = option("--map", DEFAULT_DIR)
    wanted = option("--variant", "beide")
    choice = option("--kies", None)
    with open(os.path.join(work_dir, SOURCE_JSON), encoding="utf-8") as handle:
        unreal_data = json.load(handle)
    results = {v: round_trip(v, work_dir, unreal_data) for v in (["a", "b"] if wanted == "beide" else [wanted])}
    if choice:
        for name in ("SKM_Manny_rondreis{}.fbx", "manny_basis{}.blend", "manny_blender{}.json"):
            shutil.copyfile(os.path.join(work_dir, VARIANT_DIR, name.format("_" + choice)),
                            os.path.join(work_dir, name.format("")))
        print(f"[manny] gekozen: variant {choice}")
    print("[manny]", "PASS" if all(results.values()) else "FAIL", results)
    if not all(results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
