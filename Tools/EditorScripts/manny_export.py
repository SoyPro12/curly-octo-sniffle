"""Haalt het skelet en de mesh van Manny uit Unreal, als vertrekpunt voor het level 1-personage in Blender.

Taak 0 van docs/specs/personage-lv01.md. Jonas koos op 23 dec 2026 voor Manny's skelet met exacte verhoudingen: het
personage wordt rond deze botten gemodelleerd, dus Blender moet ze krijgen zoals Unreal ze heeft.

Wat het script schrijft, in de uitvoermap:
- `SKM_Manny_Simple.fbx`: de mesh met zijn skelet, alleen LOD0, zonder animatie;
- `manny_skelet.json`: per bot de naam, de ouder, de lokale rusttransformatie (translatie in cm, rotatie als quaternion
  [x, y, z, w], schaal) en de transformatie in componentruimte; de maten van Manny; en de botten die het skelet-asset
  `SK_Mannequin` heeft maar `SKM_Manny_Simple` niet gebruikt.

Draaien zonder editorvenster (de editor mag het project niet open hebben). De uitvoermap is het argument na het
scriptpad, of de omgevingsvariabele RR_MANNY_DIR; standaard `C:\\Users\\Gebruiker\\Claude projects\\LV01-personage\\manny`:

    UnrealEditor-Cmd.exe <project> -run=pythonscript -script="<repo>/Tools/EditorScripts/manny_export.py [uitvoermap]"
        -unattended -nullrhi -nosplash -nosound

Het script laadt assets en schrijft twee bestanden buiten het project. Het wijzigt en bewaart geen enkel asset.
"""

import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import manny_skelet  # noqa: E402  (het pad hierboven moet eerst)

OUT_DIR = (" ".join(a for a in sys.argv[1:] if not a.startswith("-")).strip().strip('"')
           or os.environ.get("RR_MANNY_DIR", manny_skelet.DEFAULT_DIR))
FBX_NAME = "SKM_Manny_Simple.fbx"
JSON_NAME = "manny_skelet.json"

# Alleen LOD0 en geen botsvormen. De overige opties blijven op hun standaard en komen in het verslag.
EXPORT_OPTIONS = {
    "level_of_detail": False,
    "collision": False,
    "export_morph_targets": True,
    "export_preview_mesh": False,
    "map_skeletal_motion_to_root": False,
    "force_front_x_axis": False,
    "vertex_color": True,
    "ascii": False,
}


def export_fbx(mesh, path):
    options = unreal.FbxExportOption()
    options.set_editor_properties(EXPORT_OPTIONS)
    used = {}
    for name in ("level_of_detail", "collision", "export_morph_targets", "export_preview_mesh", "export_source_mesh",
                 "export_cloth_geometry", "map_skeletal_motion_to_root", "force_front_x_axis", "vertex_color", "ascii",
                 "fbx_export_compatibility"):
        try:
            used[name] = str(options.get_editor_property(name))
        except Exception:
            pass
    task = unreal.AssetExportTask()
    task.set_editor_properties({
        "object": mesh,
        "filename": path,
        "exporter": unreal.SkeletalMeshExporterFBX(),
        "options": options,
        "automated": True,
        "prompt": False,
        "replace_identical": True,
        "selected": False,
    })
    if os.path.exists(path):
        os.remove(path)
    ok = unreal.Exporter.run_asset_export_task(task)
    if not ok or not os.path.exists(path):
        raise RuntimeError(f"FBX-export mislukt: {path} ({list(task.get_editor_property('errors'))})")
    return used


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    mesh = unreal.EditorAssetLibrary.load_asset(manny_skelet.MESH_PATH)
    skeleton = unreal.EditorAssetLibrary.load_asset(manny_skelet.SKELETON_PATH)
    if mesh is None or skeleton is None:
        raise RuntimeError("SKM_Manny_Simple of SK_Mannequin ontbreekt in het project")
    mesh_skeleton = mesh.get_editor_property("skeleton")
    if mesh_skeleton != skeleton:
        raise RuntimeError(f"SKM_Manny_Simple hangt aan een ander skelet: {mesh_skeleton.get_path_name()}")

    fbx_path = os.path.join(OUT_DIR, FBX_NAME)
    used_options = export_fbx(mesh, fbx_path)

    bones = manny_skelet.read_mesh_bones(mesh)
    skeleton_bones = manny_skelet.read_skeleton_bones(skeleton)
    mesh_names = {b["naam"] for b in bones}
    skeleton_names = {b["naam"] for b in skeleton_bones}
    only_in_skeleton = [b for b in skeleton_bones if b["naam"] not in mesh_names]
    bounds = manny_skelet.mesh_bounds(mesh)
    subsystem = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)

    # Het referentieskelet van de mesh hoort hetzelfde te zeggen als het skelet-asset voor de botten die ze delen.
    shared = manny_skelet.compare_bones(
        bones, [dict(b, ouder=next(m["ouder"] for m in bones if m["naam"] == b["naam"]))
                for b in skeleton_bones if b["naam"] in mesh_names])

    result = {
        "bron": {"mesh": manny_skelet.MESH_PATH, "skelet": manny_skelet.SKELETON_PATH,
                 "engine": unreal.SystemLibrary.get_engine_version()},
        "eenheden": "Unreal: centimeters, linkshandig, Z omhoog, de mesh kijkt langs +Y. Quaternion als [x, y, z, w].",
        "fbx": {"bestand": FBX_NAME, "bytes": os.path.getsize(fbx_path), "opties": used_options},
        "mesh": {"lods": subsystem.get_lod_count(mesh), "vertices_lod0": subsystem.get_num_verts(mesh, 0),
                 "begrenzing": bounds,
                 "materialen": [str(m.get_editor_property("material_slot_name"))
                                for m in mesh.get_editor_property("materials")]},
        "aantal_botten": len(bones),
        "botnamen": [b["naam"] for b in bones],
        "maten_cm": manny_skelet.measurements(bones, bounds),
        "botten": bones,
        "skelet_asset": {
            "aantal_botten": len(skeleton_bones),
            "botnamen": [b["naam"] for b in skeleton_bones],
            "mesh_botten_die_het_skelet_mist": [b["naam"] for b in bones if b["naam"] not in skeleton_names],
            "alleen_in_skelet": only_in_skeleton,
            "gedeelde_botten_gelijk_aan_mesh": {k: v for k, v in shared.items() if k != "per_bot"},
        },
    }
    json_path = os.path.join(OUT_DIR, JSON_NAME)
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=1, ensure_ascii=False)

    dirty = [str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    with open(os.path.join(OUT_DIR, "manny_export.txt"), "w", encoding="utf-8") as handle:
        handle.write(f"PASS {fbx_path} ({os.path.getsize(fbx_path)} bytes)\n")
        handle.write(f"botten mesh {len(bones)}, skelet {len(skeleton_bones)}, alleen in skelet {len(only_in_skeleton)}\n")
        handle.write(f"gewijzigde pakketten (hoort leeg te zijn): {dirty}\n")
        handle.write(f"argumenten: {sys.argv}\n")


try:
    main()
except Exception:
    import traceback

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "manny_export.txt"), "w", encoding="utf-8") as handle:
        handle.write("FAIL\n" + traceback.format_exc())
    raise
