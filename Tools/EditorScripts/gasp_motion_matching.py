"""Zet de Motion Matching-data van de Game Animation Sample (GASP) om naar het skelet van RobotRoguelite.

Draait in Epic's Game Animation Sample (UE 5.9), niet in dit project, met de plugin RRPoseSearchTools erbij
(de lijst met animaties van een Pose Search-database is vanuit Python niet te zetten):

    1. Bouw dit project (Tools\\build-and-test.ps1 of Build.bat), zodat Plugins\\RRPoseSearchTools\\Binaries bestaat.
    2. Kopieer Plugins\\RRPoseSearchTools (met Binaries) naar <GASP>\\Plugins\\RRPoseSearchTools.
    3. UnrealEditor-Cmd.exe "<GASP>/GameAnimationSample.uproject" -run=pythonscript
           -script="<repo>/Tools/EditorScripts/gasp_motion_matching.py" -unattended -nullrhi -nosplash -nosound
    4. Kopieer de nieuwe bestanden van <GASP>/Content/GASP naar Content/GASP hier (bestaande niet overschrijven).
    5. Haal <GASP>\\Plugins\\RRPoseSearchTools weer weg.

Vooraf moet Content/Characters/Mannequins van dit project in het sample staan (zie gasp_retarget.py).

Wat het doet (zie docs/specs/gasp-motion-matching.md):
  - neemt de Dense-databases van GASP voor stilstaan, wandelen, rennen, draaien, springen en landen (DATABASES);
  - retarget hun animaties naar SK_Mannequin in /Game/GASP/<map van de bron> (wat er al staat, blijft staan),
    zonder notifies en met de curve-compressie van de engine, zoals gasp_retarget.py;
  - maakt kopieen van de schema's en de normalisatieset op SK_Mannequin, en per toestand een database met de
    animaties van al haar bronnen (met hun instellingen: spiegelen, samplingbereik, aan/uit), in /Game/GASP/MotionMatching;
  - controleert dat niets meer naar het sample verwijst en schrijft een verslag naar %TEMP%/gasp_motion_matching.json.
"""
import json
import os

import unreal

LOG = os.path.join(os.environ.get("TEMP", "."), "gasp_motion_matching.json")
SRC = "/Game/Characters/UEFN_Mannequin/Animations"
SRC_MM = SRC + "/MotionMatchingData"
DENSE = SRC_MM + "/Databases/Dense/PSD_Dense_"
OUT = "/Game/GASP"
OUT_MM = OUT + "/MotionMatching"
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
TARGET_MESH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"

# Database in dit project -> (schema van GASP, Dense-databases van GASP). Gelijk schema per database: een database
# kent maar één schema. Sprint, crouch, traversal en de verre sprongen blijven weg (spec: alleen wat nodig is).
DATABASES = {
    "PSD_RR_Idle": ("PSS_Idle", ["Stand_Idles"]),
    "PSD_RR_Moving": ("PSS_Default", [
        "Stand_Walk_Loops", "Stand_Walk_Starts", "Stand_Walk_Pivots", "Stand_Walk_SpinTransition",
        "Stand_Run_Loops", "Stand_Run_Starts", "Stand_Run_Pivots", "Stand_Run_SpinTransition",
        "Stand_TurnInPlace",
    ]),
    "PSD_RR_Stopping": ("PSS_Stop", ["Stand_Walk_Stops", "Stand_Run_Stops"]),
    "PSD_RR_InAir": ("PSS_Jump", ["Jumps"]),
    "PSD_RR_LandLight": ("PSS_Jump", ["Stand_Idle_Lands_Light", "Stand_Walk_Lands_Light", "Stand_Run_Lands_Light"]),
    "PSD_RR_LandHeavy": ("PSS_Jump", ["Stand_Idle_Lands_Heavy", "Stand_Walk_Lands_Heavy", "Stand_Run_Lands_Heavy"]),
}

assets = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()
content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
res = {"retargeted": 0, "reused": 0, "databases": {}, "missing": [], "outside": {}, "errors": []}


def load(path):
    asset = unreal.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Niet gevonden: {path}")
    return asset


def size(package):
    path = os.path.join(content_dir, package[len("/Game/"):] + ".uasset")
    return os.path.getsize(path) if os.path.exists(path) else 0


def duplicate(source_path, target_path):
    """Kopie van een asset; een bestaande kopie wordt eerst weggehaald, zodat elke run hetzelfde oplevert."""
    if assets.does_asset_exist(target_path):
        assets.delete_asset(target_path)
    copy = assets.duplicate_asset(source_path, target_path)
    if copy is None:
        raise RuntimeError(f"Kon {source_path} niet kopieren naar {target_path}")
    return copy


# --- 1. Welke animaties ---------------------------------------------------------------------------------------------
sources = {name: [load(DENSE + db) for db in dbs] for name, (_, dbs) in DATABASES.items()}
anims = {}
for dbs in sources.values():
    for db in dbs:
        for i in range(db.get_num_animation_assets()):
            anim = db.get_animation_asset(i)
            if anim is not None:
                anims[anim.get_outermost().get_name()] = anim

# --- 2. Retargeten wat er nog niet is --------------------------------------------------------------------------------
remap = unreal.Map(unreal.Object, unreal.Object)
to_retarget = {}
for package, anim in anims.items():
    folder = package[len(SRC) + 1:].split("/")[0]
    target = f"{OUT}/{folder}/{anim.get_name()}"
    if assets.does_asset_exist(target):
        remap[anim] = load(target)
        res["reused"] += 1
    else:
        to_retarget.setdefault(folder, []).append((anim, target))

src_mesh = load("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin")
tgt_mesh = load(TARGET_MESH)
retargeter = load("/Game/Characters/UE5_Mannequins/Rigs/RTG_UEFN_to_UE5_Mannequin")
curve = unreal.load_asset("/Engine/Animation/DefaultAnimCurveCompressionSettings")
for folder, items in to_retarget.items():
    batch = unreal.IKRetargetBatchOperationInputs()
    for key, value in {
        "assets_to_retarget": [assets.find_asset_data(a.get_path_name()) for a, _ in items],
        "source_mesh": src_mesh, "target_mesh": tgt_mesh, "ik_retarget_asset": retargeter,
        "target_path": f"{OUT}/{folder}", "use_source_path": False, "include_referenced_assets": False,
        "overwrite_existing_files": False,
    }.items():
        batch.set_editor_property(key, value)
    unreal.IKRetargetBatchOperation.run_batch_retarget(batch)
    for anim, target in items:
        made = unreal.load_asset(target)
        if not isinstance(made, unreal.AnimSequence):
            res["errors"].append(f"Geen retarget voor {anim.get_path_name()} -> {target}")
            continue
        unreal.AnimationLibrary.remove_all_animation_notify_tracks(made)
        if curve:
            made.set_editor_property("curve_compression_settings", curve)
        assets.save_loaded_asset(made, False)
        remap[anim] = made
        res["retargeted"] += 1

# --- 3. Schema's en normalisatieset op SK_Mannequin -------------------------------------------------------------------
skeleton = load(SKELETON)
schemas = {}
for schema_name in sorted({schema for schema, _ in DATABASES.values()}):
    schema = duplicate(f"{SRC_MM}/Schemas/{schema_name}", f"{OUT_MM}/{schema_name.replace('PSS_', 'PSS_RR_')}")
    roled = schema.get_editor_property("skeletons")
    if len(roled) != 1:
        raise RuntimeError(f"{schema_name} heeft {len(roled)} skeletten, verwacht 1")
    entry = roled[0]
    entry.set_editor_property("skeleton", skeleton)
    schema.set_editor_property("skeletons", [entry])
    assets.save_loaded_asset(schema, False)
    schemas[schema_name] = schema

normalization = duplicate(f"{SRC_MM}/Normalization_Sets/PSN_Dense_All", f"{OUT_MM}/PSN_RR_All")

# --- 4. Een database per toestand -------------------------------------------------------------------------------------
made_dbs = []
for name, (schema_name, dbs) in DATABASES.items():
    db = duplicate(sources[name][0].get_path_name(), f"{OUT_MM}/{name}")
    db.set_editor_property("schema", schemas[schema_name])
    db.set_editor_property("normalization_set", normalization)
    db.set_editor_property("preview_mesh", tgt_mesh)
    count, missing = unreal.RRPoseSearchToolsLibrary.rebuild_database(db, sources[name], remap)
    expected = sum(s.get_num_animation_assets() for s in sources[name])
    if missing or count != expected:
        res["errors"].append(f"{name}: {count} van {expected} animaties, ontbrekend {list(missing)[:5]}")
    # Zelfde instellingen per animatie als in de bron (spiegelen, samplingbereik, aan/uit), op de naam na gelijk.
    wanted = [line for s in sources[name] for line in unreal.RRPoseSearchToolsLibrary.describe_database(s)]
    got = list(unreal.RRPoseSearchToolsLibrary.describe_database(db))
    if wanted != got:
        res["errors"].append(f"{name}: instellingen wijken af van de bron")
    assets.save_loaded_asset(db, False)
    made_dbs.append(db)
    res["databases"][name] = {"animations": count, "sources": dbs, "schema": schema_name}

normalization.set_editor_property("databases", made_dbs)
assets.save_loaded_asset(normalization, False)

# --- 5. Controle: geen verwijzingen naar het sample ------------------------------------------------------------------
opts = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True)
new_packages = [str(a.package_name) for a in reg.get_assets_by_path(OUT, recursive=True)]
for package in new_packages:
    for dep in reg.get_dependencies(package, opts) or []:
        dep = str(dep)
        if dep.startswith("/Game") and not dep.startswith(OUT) and not dep.startswith("/Game/Characters/Mannequins"):
            res["outside"].setdefault(dep, []).append(package)

used = {str(remap[a].get_outermost().get_name()) for a in remap.keys()}
res["animations"] = len(used)
res["animation_megabytes"] = round(sum(size(p) for p in used) / 1e6, 1)
res["motion_matching_megabytes"] = round(sum(size(str(a.package_name)) for a in reg.get_assets_by_path(OUT_MM)) / 1e6, 1)

# Bewegingsinstellingen van GASP, om de onze op af te stemmen.
try:
    cmc = unreal.load_object(None, "/Game/Blueprints/SandboxCharacter_CMC.Default__SandboxCharacter_CMC_C").get_editor_property("character_movement")
    res["gasp_movement"] = {k: str(cmc.get_editor_property(k)) for k in (
        "max_walk_speed", "max_acceleration", "braking_deceleration_walking", "braking_friction_factor",
        "ground_friction", "use_separate_braking_friction", "braking_friction", "rotation_rate",
        "orient_rotation_to_movement", "use_controller_desired_rotation", "jump_z_velocity", "gravity_scale",
        "air_control", "braking_deceleration_falling")}
except Exception as error:  # alleen ter informatie
    res["gasp_movement"] = f"niet gelezen: {error}"

json.dump(res, open(LOG, "w"), indent=1)
if res["errors"] or res["outside"]:
    raise RuntimeError(f"Klaar met fouten, zie {LOG}")
