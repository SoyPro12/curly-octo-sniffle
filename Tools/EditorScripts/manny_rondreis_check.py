"""Controleert in Unreal of Manny na een rondreis door Blender nog dezelfde rustpose heeft.

Taak 0 van docs/specs/personage-lv01.md. `Tools/Blender/manny_rondreis.py` las de FBX van `manny_export.py` in en
schreef hem opnieuw weg. Dit script importeert die FBX als tijdelijke skeletal mesh op het bestaande skelet
`SK_Mannequin` en vergelijkt per bot de naam, de ouder en de lokale rusttransformatie met `SKM_Manny_Simple`.

Geslaagd als:
- de mesh aan `SK_Mannequin` hangt en geen eigen skelet kreeg;
- elk bot van `SKM_Manny_Simple` er is, met dezelfde ouder, en er geen bot bij kwam;
- de grootste afwijking onder 0,001 cm en 0,01 graden blijft, en het rootbot schaal 1 heeft;
- het skelet-asset dezelfde botten en dezelfde rustpose heeft als voor de import.

Het verslag komt in `rondreis_rapport.json` in de werkmap. De tijdelijke assets worden verwijderd zonder dat er iets
bewaard wordt; het script bewaart geen enkel asset.

Draaien zonder editorvenster (de editor mag het project niet open hebben). De werkmap komt uit RR_MANNY_DIR, de te
controleren bestanden uit RR_MANNY_FBX (gescheiden door puntkomma's); standaard `SKM_Manny_rondreis.fbx` in de werkmap:

    UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<repo>/Tools/EditorScripts/manny_rondreis_check.py
        -unattended -nullrhi -nosplash -nosound

Het importscript van het personage hergebruikt `IMPORT_OPTIONS`, `MESH_IMPORT_OPTIONS` en `import_on_mannequin`.
"""

import hashlib
import json
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import manny_skelet  # noqa: E402  (het pad hierboven moet eerst)

WORK_DIR = os.environ.get("RR_MANNY_DIR", manny_skelet.DEFAULT_DIR)
FBX_FILES = [f.strip().strip('"') for f in os.environ.get("RR_MANNY_FBX", "").split(";") if f.strip()] or [
    os.path.join(WORK_DIR, "SKM_Manny_rondreis.fbx")]
REPORT_PATH = os.path.join(WORK_DIR, "rondreis_rapport.json")
TEMP_FOLDER = "/Game/__MannyRondreisTijdelijk"

# De instellingen waarmee een FBX uit Blender op het skelet van Manny komt zonder dat het skelet verandert.
IMPORT_OPTIONS = {
    "import_mesh": True,
    "import_as_skeletal": True,
    "mesh_type_to_import": unreal.FBXImportType.FBXIT_SKELETAL_MESH,
    "automated_import_should_detect_type": False,
    "import_animations": False,
    "import_materials": False,
    "import_textures": False,
    "create_physics_asset": False,
}
MESH_IMPORT_OPTIONS = {
    # Het bestaande skelet houdt zijn eigen rustpose; de mesh brengt de zijne mee.
    "update_skeleton_reference_pose": False,
    # De rustpose komt uit de transformaties van de botten zelf, niet uit de bind pose van de FBX. De FBX SDK keurt de
    # bind pose die Blender schrijft af, waarna Interchange met een waarschuwing toch op tijdstip nul terugvalt. Zo is
    # het een keuze. `export_for_unreal` in Tools/Blender/manny_rondreis.py exporteert daarom altijd in rustpose.
    "use_t0_as_ref_pose": True,
    "import_meshes_in_bone_hierarchy": True,
    "import_morph_targets": True,
    "preserve_smoothing_groups": True,
    "convert_scene": True,
    "convert_scene_unit": False,
    "force_front_x_axis": False,
    "import_uniform_scale": 1.0,
    "normal_import_method": unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
}


def set_properties(target, values):
    """Zet eigenschappen één voor één (niet elke optie is in elke versie zichtbaar voor Python). Geeft wat lukte."""
    applied, skipped = {}, {}
    for name, value in values.items():
        try:
            target.set_editor_property(name, value)
            applied[name] = str(value)
        except Exception as error:
            skipped[name] = repr(error)
    return applied, skipped


def import_on_mannequin(fbx_path, folder, name, skeleton, save=False):
    """Importeert een FBX als skeletal mesh op een bestaand skelet. Geeft (mesh, importverslag)."""
    options = unreal.FbxImportUI()
    applied, skipped = set_properties(options, dict(IMPORT_OPTIONS, skeleton=skeleton))
    data = options.get_editor_property("skeletal_mesh_import_data")
    mesh_applied, mesh_skipped = set_properties(data, MESH_IMPORT_OPTIONS)
    options.set_editor_property("skeletal_mesh_import_data", data)
    task = unreal.AssetImportTask()
    task.set_editor_properties({
        "filename": fbx_path,
        "destination_path": folder,
        "destination_name": name,
        "automated": True,
        "replace_existing": True,
        "save": save,
        "options": options,
    })
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    paths = [str(p) for p in task.imported_object_paths]
    mesh = None
    for path in paths:
        asset = unreal.load_asset(path)
        if isinstance(asset, unreal.SkeletalMesh):
            mesh = asset
    report = {"geimporteerd": paths, "opties": applied, "opties_overgeslagen": skipped,
              "mesh_opties": mesh_applied, "mesh_opties_overgeslagen": mesh_skipped}
    return mesh, report


def dirty_packages():
    return sorted(str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages())


def file_hash(package_name):
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    path = os.path.join(content_dir, package_name[len("/Game/"):] + ".uasset")
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def skeleton_state(skeleton):
    return [(b["naam"], b["lokaal"]) for b in manny_skelet.read_skeleton_bones(skeleton, with_parents=False)]


def check_file(fbx_path, index, reference, skeleton):
    """Importeert één FBX, vergelijkt hem met de referentie en geeft het verslag."""
    result = {"bestand": fbx_path, "bytes": os.path.getsize(fbx_path)}
    before = skeleton_state(skeleton)
    dirty_before = dirty_packages()
    mesh, import_report = import_on_mannequin(fbx_path, TEMP_FOLDER, f"SKM_MannyRondreis_{index}", skeleton)
    result["import"] = import_report
    if mesh is None:
        result["geslaagd"] = False
        result["fout"] = "De import leverde geen skeletal mesh op"
        return result
    mesh_skeleton = mesh.get_editor_property("skeleton")
    import_data = mesh.get_editor_property("asset_import_data")
    subsystem = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    after = skeleton_state(skeleton)
    dirty_after = dirty_packages()
    skeleton_package = skeleton.get_outermost().get_name()
    result["mesh"] = {
        "asset": mesh.get_path_name(),
        "skelet": mesh_skeleton.get_path_name() if mesh_skeleton else None,
        "importer": import_data.get_class().get_name() if import_data else None,
        "vertices_lod0": subsystem.get_num_verts(mesh, 0),
        "lods": subsystem.get_lod_count(mesh),
        "begrenzing": manny_skelet.mesh_bounds(mesh),
        "materialen": [str(m.get_editor_property("material_slot_name"))
                       for m in mesh.get_editor_property("materials")],
    }
    result["skelet_asset"] = {
        "mesh_gebruikt_sk_mannequin": mesh_skeleton == skeleton,
        "aantal_botten_voor": len(before),
        "aantal_botten_na": len(after),
        "botten_en_rustpose_ongewijzigd": before == after,
        "pakket_gemarkeerd_als_gewijzigd": skeleton_package in dirty_after and skeleton_package not in dirty_before,
    }
    result["gewijzigde_pakketten_door_import"] = [p for p in dirty_after if p not in dirty_before]
    comparison = manny_skelet.compare_bones(reference, manny_skelet.read_mesh_bones(mesh))
    result["vergelijking"] = comparison
    result["geslaagd"] = bool(comparison["geslaagd"] and result["skelet_asset"]["mesh_gebruikt_sk_mannequin"]
                              and result["skelet_asset"]["botten_en_rustpose_ongewijzigd"])
    return result


def clean_up():
    """Verwijdert de tijdelijke assets zonder iets te bewaren. Geeft wat er nog over is (hoort leeg te zijn)."""
    library = unreal.EditorAssetLibrary
    removed = []
    if library.does_directory_exist(TEMP_FOLDER):
        for path in list(library.list_assets(TEMP_FOLDER, recursive=True, include_folder=False)):
            if library.delete_asset(str(path)):
                removed.append(str(path))
        library.delete_directory(TEMP_FOLDER)
    left = ([str(p) for p in library.list_assets(TEMP_FOLDER, recursive=True, include_folder=False)]
            if library.does_directory_exist(TEMP_FOLDER) else [])
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    on_disk = os.path.join(content_dir, TEMP_FOLDER[len("/Game/"):])
    files_on_disk = []
    if os.path.isdir(on_disk):
        files_on_disk = [os.path.join(root, f) for root, _, files in os.walk(on_disk) for f in files]
        if not files_on_disk:
            for root, dirs, _ in os.walk(on_disk, topdown=False):
                os.rmdir(root)
    return {"verwijderd": removed, "nog_in_de_editor": left, "bestanden_op_schijf": files_on_disk}


def main():
    report = {"engine": unreal.SystemLibrary.get_engine_version(), "referentie": manny_skelet.MESH_PATH,
              "skelet": manny_skelet.SKELETON_PATH, "bestanden": []}
    try:
        reference_mesh = unreal.EditorAssetLibrary.load_asset(manny_skelet.MESH_PATH)
        skeleton = unreal.EditorAssetLibrary.load_asset(manny_skelet.SKELETON_PATH)
        reference = manny_skelet.read_mesh_bones(reference_mesh)
        skeleton_hash = file_hash(manny_skelet.SKELETON_PATH)
        mesh_hash = file_hash(manny_skelet.MESH_PATH)
        report["gewijzigde_pakketten_bij_start"] = dirty_packages()
        for index, fbx_path in enumerate(FBX_FILES):
            try:
                report["bestanden"].append(check_file(fbx_path, index, reference, skeleton))
            except Exception:
                report["bestanden"].append({"bestand": fbx_path, "geslaagd": False, "fout": traceback.format_exc()})
        report["opruimen"] = clean_up()
        report["gewijzigde_pakketten_na_opruimen"] = dirty_packages()
        report["bestanden_op_schijf_ongewijzigd"] = {
            "SK_Mannequin.uasset": file_hash(manny_skelet.SKELETON_PATH) == skeleton_hash,
            "SKM_Manny_Simple.uasset": file_hash(manny_skelet.MESH_PATH) == mesh_hash,
        }
        report["geslaagd"] = bool(report["bestanden"]) and all(f.get("geslaagd") for f in report["bestanden"])
        report["samenvatting"] = [
            {"bestand": os.path.basename(f["bestand"]), "geslaagd": f.get("geslaagd", False),
             **({k: v["waarde"] for k, v in f["vergelijking"]["grootste_afwijking"].items()}
                if "vergelijking" in f else {"fout": f.get("fout")})}
            for f in report["bestanden"]]
    except Exception:
        report["geslaagd"] = False
        report["fout"] = traceback.format_exc()
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False)
    unreal.log(f"[manny] rondreis {'PASS' if report['geslaagd'] else 'FAIL'}: {report.get('samenvatting')}")
    if not report["geslaagd"]:
        raise RuntimeError(f"Rondreis niet geslaagd, zie {REPORT_PATH}")


main()
