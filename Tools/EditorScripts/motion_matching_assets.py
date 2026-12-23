"""Maakt de assets van de speler met Motion Matching (docs/specs/gasp-motion-matching.md), in dit project.

Draai eerst gasp_motion_matching.py in het GASP-project (de databases in /Game/GASP/MotionMatching). Dan in dit
project, met de editor dicht, als commandlet:
  UnrealEditor-Cmd.exe RobotRoguelite.uproject -run=pythonscript -script="<pad naar dit script>" -unattended -NullRHI
  1. DA_RR_LocomotionSet (URRLocomotionSet) met de zes databases per toestand.
  2. ABP_PlayerMotionMatching op SK_Mannequin, met URRLocomotionAnimInstance als ouder en de set erin.
     Het AnimGraph zelf schrijft dit script niet: Python kan geen AnimGraph maken. Dat doet de AnimGraph-DSL van
     Unreal MCP met de tekst in ANIM_GRAPH (zie onderaan), die dit script naar %TEMP% schrijft.
  3. BP_ThirdPersonCharacter speelt ABP_PlayerMotionMatching; de UAF-proefpersonages houden ABP_Unarmed als
     vergelijking (hun tests meten de voet-IK van ABP_Unarmed).
De beweging van de speler (versnelling, remmen, wrijving zoals GASP) staat in C++, in ARRPlayerCharacter.
Herhaalbaar: wat al klopt, blijft staan.
"""
import json
import os

import unreal

MM = "/Game/GASP/MotionMatching"
SET = f"{MM}/DA_RR_LocomotionSet"
ABP = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_PlayerMotionMatching"
OLD_ABP = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
PLAYER = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
UAF_CHILDREN = ["/Game/UAFProef/BP_UAFProefCharacter", "/Game/UAFProef/BP_UAFProefVergelijk"]
DATABASES = {
    "Idle": "PSD_RR_Idle", "Moving": "PSD_RR_Moving", "Stopping": "PSD_RR_Stopping",
    "InAir": "PSD_RR_InAir", "LandLight": "PSD_RR_LandLight", "LandHeavy": "PSD_RR_LandHeavy",
}

# Het AnimGraph volgt de keten van GASP (SandboxCharacter_CMC_ABP), zonder zijn lean, aim offset en state machine:
# Motion Matching in de database van de toestand, de aanvallen in de DefaultSlot, Offset Root Bone, de contactcurves
# omgezet naar voetsnelheid (RemapCurves, plugin CurveExpression), de voeten naar de IK-voetbotten gekopieerd (de
# retarget vult die niet), Foot Placement en Leg IK (uit met de curve DisableFootIK, zoals de aanvallen die zetten),
# en als laatste de Pose History, met een trajectory uit de Character Movement Component. Alle waarden die de graph
# leest, rekent URRLocomotionAnimInstance uit met de instellingen in DA_RR_LocomotionSet.
ANIM_GRAPH = """(animgraph `AnimGraph`
  (bind MotionMatching_0 (`MotionMatching` :`Database` (`PropertyAccess|CurrentDatabase`) :`BlendTime` (`PropertyAccess|MotionMatchingBlendTime`) :`BlendOption` HermiteCubic :`PlayRate` (struct :`Min` 0.85 :`Max` 1.15) :`bShouldFilterNotifies` true :`NotifyRecencyTimeOut` 0.2 :`MaxBlendInTimeToOverrideAnimation` 0.03 :`PlayerDepthBlendInTimeMultiplier` 1.1))
  (bind Slot_0 (`Slot` :`Source` MotionMatching_0))
  (bind OffsetRootBone_0 (`OffsetRootBone` :`Source` Slot_0 :`TranslationMode` (`PropertyAccess|RootTranslationMode`) :`RotationMode` (`PropertyAccess|RootRotationMode`) :`TranslationHalflife` (`PropertyAccess|RootTranslationHalfLife`) :`MaxTranslationError` 0.0 :`bClampToTranslationVelocity` (`PropertyAccess|bIsMoving`) :`RotationHalfLife` 0.1))
  (bind RemapCurves_0 (`RemapCurves` :`SourcePose` OffsetRootBone_0 :`ExpressionList` (struct :`AssignmentExpressions` "contact_l=(1-contact_l)*100
contact_r=(1-contact_r)*100")))
  (bind LocalToComponentSpace_0 (`LocalToComponentSpace` :`LocalPose` RemapCurves_0))
  (bind CopyBone_L (`CopyBone` :`ComponentPose` LocalToComponentSpace_0 :`SourceBone` (struct :`BoneName` foot_l) :`TargetBone` (struct :`BoneName` ik_foot_l) :`bCopyTranslation` true :`bCopyRotation` true :`ControlSpace` BCS_ComponentSpace))
  (bind CopyBone_R (`CopyBone` :`ComponentPose` CopyBone_L :`SourceBone` (struct :`BoneName` foot_r) :`TargetBone` (struct :`BoneName` ik_foot_r) :`bCopyTranslation` true :`bCopyRotation` true :`ControlSpace` BCS_ComponentSpace))
  (bind FootPlacement_0 (`FootPlacement` :`ComponentPose` CopyBone_R :`PlantSettings` (`PropertyAccess|CurrentPlantSettings`) :`InterpolationSettings` (`PropertyAccess|CurrentInterpolationSettings`) :`IKFootRootBone` (struct :`BoneName` ik_foot_root) :`PelvisBone` (struct :`BoneName` pelvis) :`PelvisSettings` (struct :`MaxOffset` 250.0 :`LinearStiffness` 100.0) :`LegDefinitions` [(struct :`FKFootBone` (struct :`BoneName` foot_r) :`IKFootBone` (struct :`BoneName` ik_foot_r) :`BallBone` (struct :`BoneName` ball_r) :`SpeedCurveName` contact_r) (struct :`FKFootBone` (struct :`BoneName` foot_l) :`IKFootBone` (struct :`BoneName` ik_foot_l) :`BallBone` (struct :`BoneName` ball_l) :`SpeedCurveName` contact_l)] :`TraceSettings` (struct :`MaxGroundPenetration` 20.0) :`AlphaInputType` Curve :`AlphaBoolBlend` (struct :`BlendOption` Linear) :`AlphaCurveName` DisableFootIK :`AlphaScaleBiasClamp` (struct :`Scale` -1.0 :`Bias` 1.0)))
  (bind LegIK_1 (`LegIK` :`ComponentPose` FootPlacement_0 :`SoftPercentLength` 0.99 :`LegsDefinition` [(struct :`IKFootBone` (struct :`BoneName` ik_foot_l) :`FKFootBone` (struct :`BoneName` foot_l) :`HingeRotationAxis` Z :`bEnableRotationLimit` true) (struct :`IKFootBone` (struct :`BoneName` ik_foot_r) :`FKFootBone` (struct :`BoneName` foot_r) :`HingeRotationAxis` Z :`bEnableRotationLimit` true)] :`AlphaInputType` Curve :`AlphaBoolBlend` (struct :`BlendOption` Linear) :`AlphaCurveName` DisableFootIK :`AlphaScaleBiasClamp` (struct :`Scale` -1.0 :`Bias` 1.0)))
  (bind ComponentToLocalSpace_2 (`ComponentToLocalSpace` :`ComponentPose` LegIK_1))
  (bind PoseSearchHistoryCollector_0 (`PoseSearchHistoryCollector` :`Source` ComponentToLocalSpace_2 :`bGenerateTrajectory` true :`SamplingInterval` 0.0 :`CollectedBones` [(struct :`BoneName` foot_r) (struct :`BoneName` foot_l) (struct :`BoneName` thigh_r) (struct :`BoneName` thigh_l) (struct :`BoneName` spine_05) (struct :`BoneName` pelvis)] :`CollectedCurves` [Phase] :`RootBoneRecoveryTime` 0.3))
  (bind Root_0 (`Root` :`Result` PoseSearchHistoryCollector_0)))
"""

assets = unreal.EditorAssetLibrary
report = {"changed": []}


def load(path):
    asset = unreal.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Niet gevonden: {path}")
    return asset


# 1. De set met databases.
if assets.does_asset_exist(SET):
    locomotion_set = load(SET)
else:
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.RRLocomotionSet)
    locomotion_set = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_RR_LocomotionSet", MM, unreal.RRLocomotionSet, factory)
    report["changed"].append(SET)
for prop, name in DATABASES.items():
    db = load(f"{MM}/{name}")
    if locomotion_set.get_editor_property(prop) != db:
        locomotion_set.set_editor_property(prop, db)
        report["changed"].append(f"{SET}.{prop}")
assets.save_loaded_asset(locomotion_set, True)

# 2. De Animation Blueprint.
if assets.does_asset_exist(ABP):
    abp = load(ABP)
else:
    factory = unreal.AnimBlueprintFactory()
    factory.set_editor_property("target_skeleton", load(SKELETON))
    factory.set_editor_property("parent_class", unreal.RRLocomotionAnimInstance)
    abp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("ABP_PlayerMotionMatching", ABP.rsplit("/", 1)[0], unreal.AnimBlueprint, factory)
    report["changed"].append(ABP)
cdo = unreal.get_default_object(abp.generated_class())
if cdo.get_editor_property("LocomotionSet") != locomotion_set:
    cdo.set_editor_property("LocomotionSet", locomotion_set)
    report["changed"].append(f"{ABP}.locomotion_set")
assets.save_loaded_asset(abp, False)

# 3. Wie welke Animation Blueprint speelt.
def set_anim_class(bp_path, anim_bp):
    bp = load(bp_path)
    cdo = unreal.get_default_object(bp.generated_class())
    mesh = cdo.get_editor_property("mesh")
    if mesh.get_editor_property("anim_class") != anim_bp.generated_class():
        mesh.set_editor_property("anim_class", anim_bp.generated_class())
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        assets.save_loaded_asset(bp, False)
        report["changed"].append(f"{bp_path}.anim_class")


set_anim_class(PLAYER, abp)
old_abp = load(OLD_ABP)
for child in UAF_CHILDREN:
    if assets.does_asset_exist(child):
        set_anim_class(child, old_abp)

json.dump(report, open(os.path.join(os.environ.get("TEMP", "."), "motion_matching_assets.json"), "w"), indent=1)
open(os.path.join(os.environ.get("TEMP", "."), "motion_matching_animgraph.dsl"), "w").write(ANIM_GRAPH)
unreal.log(f"motion_matching_assets: {report}")
