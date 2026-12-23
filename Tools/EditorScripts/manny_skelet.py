"""Gedeelde hulpfuncties om het skelet van de mannequin uit Unreal te lezen en twee rustposes te vergelijken.

Gebruikt door `manny_export.py` en `manny_rondreis_check.py`. Leest alleen; wijzigt en bewaart niets.

Alle transformaties zijn die van Unreal: centimeters, linkshandig, Z omhoog, quaternion als [x, y, z, w]. Het rekenwerk
gebeurt in gewone Python-floats (dubbele precisie), zodat de vergelijking niet afhangt van een afronding in de editor.
"""

import math

import unreal

MESH_PATH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
SKELETON_PATH = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
DEFAULT_DIR = r"C:\Users\Gebruiker\Claude projects\LV01-personage\manny"

# Grens van taak 0 (docs/specs/personage-lv01.md): zo ver mag een bot na de rondreis hoogstens afwijken.
MAX_TRANSLATION_CM = 0.001
MAX_ROTATION_DEG = 0.01
MAX_SCALE = 0.00001


# ---------------------------------------------------------------- quaternions, [x, y, z, w]


def q_mul(a, b):
    """Hamilton-product: eerst b draaien, dan a (zoals FQuat::operator*)."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    ]


def q_conj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def q_rotate(q, v):
    x, y, z, _ = q_mul(q_mul(q, [v[0], v[1], v[2], 0.0]), q_conj(q))
    return [x, y, z]


def q_angle_deg(a, b):
    """Hoek tussen twee rotaties in graden. Rekent met het vectordeel, dat is nauwkeurig bij heel kleine hoeken."""
    d = q_mul(q_conj(a), b)
    return math.degrees(2.0 * math.atan2(math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2), abs(d[3])))


def distance(a, b):
    return math.sqrt(sum((p - q) ** 2 for p, q in zip(a, b)))


# ---------------------------------------------------------------- lezen uit Unreal


def _transform(t):
    r, p, s = t.rotation, t.translation, t.scale3d
    return {"translatie": [p.x, p.y, p.z], "rotatie": [r.x, r.y, r.z, r.w], "schaal": [s.x, s.y, s.z]}


def compose(local, parent):
    """Componentruimte van een bot uit zijn lokale transformatie en die van zijn ouder (FTransform: schaal, draai, schuif)."""
    scaled = [l * s for l, s in zip(local["translatie"], parent["schaal"])]
    rotated = q_rotate(parent["rotatie"], scaled)
    return {
        "translatie": [p + r for p, r in zip(parent["translatie"], rotated)],
        "rotatie": q_mul(parent["rotatie"], local["rotatie"]),
        "schaal": [a * b for a, b in zip(parent["schaal"], local["schaal"])],
    }


def read_mesh_bones(mesh):
    """De botten van een skeletal mesh, in de volgorde van zijn referentieskelet.

    Per bot: index, naam, ouder (None voor de root), de lokale rusttransformatie en de transformatie in componentruimte.
    """
    component = unreal.new_object(unreal.SkeletalMeshComponent)
    component.set_skinned_asset_and_update(mesh)
    bones = []
    by_name = {}
    for index in range(component.get_num_bones()):
        name = str(component.get_bone_name(index))
        parent = str(component.get_parent_bone(name))
        parent = None if parent in ("None", "") else parent
        local = _transform(component.get_ref_pose_transform(index))
        world = compose(local, by_name[parent]["component"]) if parent else dict(local)
        bone = {"index": index, "naam": name, "ouder": parent, "lokaal": local, "component": world}
        bones.append(bone)
        by_name[name] = bone
    return bones


def _skeleton_parents(skeleton, names):
    """Ouder van elk bot in een skelet-asset, of {} als er geen animatie op dat skelet te vinden is.

    Python kan het referentieskelet van een USkeleton niet rechtstreeks lezen. `FindBonePathToRoot` kan het wel, via een
    animatie die op het skelet staat.
    """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    wanted = skeleton.get_path_name()
    sequence = None
    for data in registry.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "AnimSequence")):
        tag = data.get_tag_value("Skeleton")
        if tag and wanted in str(tag):
            sequence = data.get_asset()
            if sequence is not None:
                break
    if sequence is None:
        return {}
    parents = {}
    for name in names:
        path = [str(n) for n in unreal.AnimationLibrary.find_bone_path_to_root(sequence, name)]
        if path and path[0] == name:
            path = path[1:]
        parents[name] = path[0] if path else None
    return parents


def read_skeleton_bones(skeleton, with_parents=True):
    """De botten van een skelet-asset: naam, ouder (als die te vinden is) en de rustpose, lokaal en in componentruimte."""
    pose = unreal.AnimPoseExtensions.get_reference_pose(skeleton)
    names = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(pose)]
    parents = {}
    if with_parents:
        try:
            parents = _skeleton_parents(skeleton, names)
        except Exception as error:  # de ouders zijn een extra; de namen en de pose volstaan voor de controle
            unreal.log_warning(f"[manny] ouders van het skelet niet gevonden: {error!r}")
    bones = []
    for index, name in enumerate(names):
        local = unreal.AnimPoseExtensions.get_bone_pose(pose, name, unreal.AnimPoseSpaces.LOCAL)
        world = unreal.AnimPoseExtensions.get_bone_pose(pose, name, unreal.AnimPoseSpaces.WORLD)
        bones.append({"index": index, "naam": name, "ouder": parents.get(name, "onbekend") if parents else "onbekend",
                      "lokaal": _transform(local), "component": _transform(world)})
    return bones


# ---------------------------------------------------------------- vergelijken


def compare_bones(reference, candidate):
    """Vergelijkt twee botlijsten (van `read_mesh_bones`) op naam, ouder en lokale rusttransformatie.

    Geeft een dict met de grootste afwijkingen, het bot waar ze zitten en of alles binnen de grens van taak 0 blijft.
    """
    ref_by_name = {b["naam"]: b for b in reference}
    cand_by_name = {b["naam"]: b for b in candidate}
    missing = [b["naam"] for b in reference if b["naam"] not in cand_by_name]
    extra = [b["naam"] for b in candidate if b["naam"] not in ref_by_name]
    wrong_parent = []
    worst = {"translatie_cm": (0.0, None), "rotatie_graden": (0.0, None), "schaal": (0.0, None),
             "component_cm": (0.0, None)}
    per_bone = []
    for bone in reference:
        other = cand_by_name.get(bone["naam"])
        if other is None:
            continue
        if other["ouder"] != bone["ouder"]:
            wrong_parent.append({"bot": bone["naam"], "verwacht": bone["ouder"], "gevonden": other["ouder"]})
        delta = {
            "translatie_cm": distance(bone["lokaal"]["translatie"], other["lokaal"]["translatie"]),
            "rotatie_graden": q_angle_deg(bone["lokaal"]["rotatie"], other["lokaal"]["rotatie"]),
            "schaal": max(abs(a - b) for a, b in zip(bone["lokaal"]["schaal"], other["lokaal"]["schaal"])),
            "component_cm": distance(bone["component"]["translatie"], other["component"]["translatie"]),
        }
        per_bone.append({"bot": bone["naam"], **delta})
        for key, value in delta.items():
            if value > worst[key][0]:
                worst[key] = (value, bone["naam"])
    same_order = [b["naam"] for b in reference] == [b["naam"] for b in candidate]
    root = candidate[0] if candidate else None
    root_scale_ok = bool(root) and all(abs(s - 1.0) <= MAX_SCALE for s in root["lokaal"]["schaal"])
    passed = (not missing and not extra and not wrong_parent and root_scale_ok
              and worst["translatie_cm"][0] < MAX_TRANSLATION_CM
              and worst["rotatie_graden"][0] < MAX_ROTATION_DEG
              and worst["schaal"][0] <= MAX_SCALE)
    return {
        "geslaagd": passed,
        "aantal_botten": {"referentie": len(reference), "rondreis": len(candidate)},
        "zelfde_volgorde": same_order,
        "ontbrekende_botten": missing,
        "extra_botten": extra,
        "verkeerde_ouder": wrong_parent,
        "rootbot": {"naam": root["naam"] if root else None, "schaal": root["lokaal"]["schaal"] if root else None,
                    "schaal_is_1": root_scale_ok},
        "grootste_afwijking": {key: {"waarde": value, "bot": name} for key, (value, name) in worst.items()},
        "grens": {"translatie_cm": MAX_TRANSLATION_CM, "rotatie_graden": MAX_ROTATION_DEG, "schaal": MAX_SCALE},
        "per_bot": per_bone,
    }


def measurements(bones, bounds=None):
    """De maten van het skelet in centimeters, uit de posities in componentruimte."""
    pos = {b["naam"]: b["component"]["translatie"] for b in bones}

    def chain(*names):
        return sum(distance(pos[a], pos[b]) for a, b in zip(names, names[1:]))

    result = {
        "schouderbreedte_upperarm_l_r": distance(pos["upperarm_l"], pos["upperarm_r"]),
        "sleutelbeenbreedte_clavicle_l_r": distance(pos["clavicle_l"], pos["clavicle_r"]),
        "heupbreedte_thigh_l_r": distance(pos["thigh_l"], pos["thigh_r"]),
        "armlengte_upperarm_lowerarm_hand_l": chain("upperarm_l", "lowerarm_l", "hand_l"),
        "bovenarm_l": distance(pos["upperarm_l"], pos["lowerarm_l"]),
        "onderarm_l": distance(pos["lowerarm_l"], pos["hand_l"]),
        "armlengte_upperarm_lowerarm_hand_r": chain("upperarm_r", "lowerarm_r", "hand_r"),
        "beenlengte_thigh_calf_foot_l": chain("thigh_l", "calf_l", "foot_l"),
        "bovenbeen_l": distance(pos["thigh_l"], pos["calf_l"]),
        "onderbeen_l": distance(pos["calf_l"], pos["foot_l"]),
        "beenlengte_thigh_calf_foot_r": chain("thigh_r", "calf_r", "foot_r"),
        "bekkenhoogte_pelvis_z": pos["pelvis"][2],
        "heuphoogte_thigh_l_z": pos["thigh_l"][2],
        "schouderhoogte_upperarm_l_z": pos["upperarm_l"][2],
        "hoogte_hoofdbot_head_z": pos["head"][2],
        "enkelhoogte_foot_l_z": pos["foot_l"][2],
    }
    if bounds is not None:
        result["kruin_mesh_z"] = bounds["max"][2]
        result["laagste_punt_mesh_z"] = bounds["min"][2]
        result["breedte_mesh_x"] = bounds["max"][0] - bounds["min"][0]
        result["diepte_mesh_y"] = bounds["max"][1] - bounds["min"][1]
    return result


def mesh_bounds(mesh):
    """De begrenzing die Unreal van de mesh bijhoudt (kan iets ruimer zijn dan de vertices zelf)."""
    bounds = mesh.get_bounds()
    o, e = bounds.origin, bounds.box_extent
    return {"min": [o.x - e.x, o.y - e.y, o.z - e.z], "max": [o.x + e.x, o.y + e.y, o.z + e.z]}
