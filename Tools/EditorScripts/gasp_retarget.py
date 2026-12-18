"""GASP-animaties omzetten naar het skelet van RobotRoguelite.

Draait in Epic's Game Animation Sample (UE 5.9), niet in dit project:

    UnrealEditor-Cmd.exe "<pad>/GameAnimationSample.uproject" -run=pythonscript
        -script="<repo>/Tools/EditorScripts/gasp_retarget.py" -unattended -nullrhi -nosplash -nosound

Vooraf: kopieer Content/Characters/Mannequins/{Meshes,Rigs,Materials,Textures} van dit project
naar hetzelfde pad in het sample, zodat de kopieen naar ons SK_Mannequin verwijzen.
Daarna: kopieer Content/GASP van het sample naar Content/GASP hier.
Het script haalt notifies weg (die verwijzen naar blueprints van het sample) en zet de
curve-compressie op de standaard van de engine, zodat er geen verwijzingen naar het sample blijven.
"""
import json, unreal
import os
LOG = os.path.join(os.environ.get("TEMP", "."), "gasp_retarget.json")
res = {"inputs_fields": [m for m in dir(unreal.IKRetargetBatchOperationInputs) if not m.startswith("_")]}
reg = unreal.AssetRegistryHelpers.get_asset_registry()
A = "/Game/Characters/UEFN_Mannequin/Animations"
def pick(folder, pred):
    return [a for a in reg.get_assets_by_path(A + "/" + folder, recursive=False)
            if str(a.asset_class_path.asset_name) == "AnimSequence" and pred(str(a.asset_name))]
groups = {
    "Idle": pick("Idle", lambda n: n.startswith("M_Neutral_Stand_Turn") or n in ("M_Neutral_Idle_turn_left", "M_Neutral_Idle_turn_right", "M_Neutral_Stand_Idle_Loop")),
    "Run": pick("Run", lambda n: n.startswith("M_Neutral_Run_") and any(k in n for k in ("_Pivot_", "_Turn_", "_Spin_", "_Reface_"))),
    "Walk": pick("Walk", lambda n: n.startswith("M_Neutral_Walk_") and any(k in n for k in ("_Pivot_", "_Turn_", "_Spin_", "_Reface_"))),
}
res["counts"] = {k: len(v) for k, v in groups.items()}
src = unreal.load_asset("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin")
if src is None:
    src = next(unreal.load_asset(str(a.package_name)) for a in reg.get_assets_by_path("/Game/Characters/UEFN_Mannequin/Meshes", recursive=True) if str(a.asset_class_path.asset_name) == "SkeletalMesh")
tgt = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
rtg = unreal.load_asset("/Game/Characters/UE5_Mannequins/Rigs/RTG_UEFN_to_UE5_Mannequin")
res["meshes"] = [src.get_path_name(), tgt.get_path_name(), rtg.get_path_name()]
curve = unreal.load_asset("/Engine/Animation/DefaultAnimCurveCompressionSettings")
made = []
for folder, assets in groups.items():
    inp = unreal.IKRetargetBatchOperationInputs()
    for k, v in {"assets_to_retarget": assets, "source_mesh": src, "target_mesh": tgt, "ik_retarget_asset": rtg,
                 "target_path": "/Game/GASP/" + folder, "use_source_path": False, "include_referenced_assets": False,
                 "overwrite_existing_files": True}.items():
        try: inp.set_editor_property(k, v)
        except Exception as e: res.setdefault("set_errors", []).append(f"{k}: {e}")
    out = unreal.IKRetargetBatchOperation.run_batch_retarget(inp)
    made += [str(a.package_name) for a in out]
cleaned = []
for p in made:
    seq = unreal.load_asset(p)
    if isinstance(seq, unreal.AnimSequence):
        unreal.AnimationLibrary.remove_all_animation_notify_tracks(seq)
        if curve: seq.set_editor_property("curve_compression_settings", curve)
        unreal.EditorAssetLibrary.save_loaded_asset(seq, False)
        cleaned.append(p)
opts = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True)
outside = {}
for p in made:
    for d in reg.get_dependencies(p, opts) or []:
        d = str(d)
        if d.startswith("/Game") and not d.startswith("/Game/GASP") and not d.startswith("/Game/Characters/Mannequins"):
            outside[d] = outside.get(d, 0) + 1
res.update(made=len(made), cleaned=len(cleaned), outside=outside, sample=made[:5])
json.dump(res, open(LOG, "w"), indent=1)
