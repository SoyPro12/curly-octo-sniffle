"""Maakt de assets van roadmapfase 1 en koppelt ze aan het spelerspersonage.

Draai dit in de Unreal Editor (Tools > Execute Python Script, of het Python-commando in de Output Log).
Het script is herhaalbaar: wat al bestaat, wordt bijgewerkt in plaats van opnieuw gemaakt.

Wat het doet:
  1. Input action IA_Attack, gekoppeld aan X op de controller en de linkermuisknop in IMC_Default.
  2. Montage AM_Attack_01 van MM_Attack_01, met een Motion Warping-venster voor het warp target "AttackTarget".
  3. Blueprint BP_TrainingDummy met de mannequin-mesh en een idle-animatie.
  4. Aanvalsknop en montage op BP_ThirdPersonCharacter.
  5. Een trainingspop in Lvl_ThirdPerson.
"""

import unreal

ATTACK_ANIMATION = "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01"
IDLE_ANIMATION = "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"
DUMMY_MESH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
PLAYER_BLUEPRINT = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
MAPPING_CONTEXT = "/Game/Input/IMC_Default"
LEVEL = "/Game/ThirdPerson/Lvl_ThirdPerson"

INPUT_ACTION_DIR = "/Game/Input/Actions"
INPUT_ACTION_NAME = "IA_Attack"
MONTAGE_DIR = "/Game/Combat/Animations"
MONTAGE_NAME = "AM_Attack_01"
DUMMY_BLUEPRINT_DIR = "/Game/Combat/Blueprints"
DUMMY_BLUEPRINT_NAME = "BP_TrainingDummy"

# Moet gelijk zijn aan AttackWarpTargetName op het RRCombatComponent.
WARP_TARGET_NAME = "AttackTarget"
WARP_TRACK_NAME = "MotionWarping"
# Het warp-venster loopt van het begin van de animatie tot het moment waarop haar root motion stilvalt.
# Stapgrootte (s) waarmee dat moment gezocht wordt.
ROOT_MOTION_SAMPLE_STEP = 1.0 / 60.0
# Tijd (s) tussen het einde van het warp-venster en het begin van het uitfaden van de montage.
BLEND_OUT_MARGIN = 0.1

ATTACK_KEYS = ["Gamepad_FaceButton_Left", "LeftMouseButton"]

# Plek van de pop ten opzichte van de PlayerStart, in cm.
DUMMY_FORWARD_OF_PLAYER_START = 350.0
DUMMY_RIGHT_OF_PLAYER_START = 250.0

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary


def load(path):
    asset = asset_library.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Asset ontbreekt: {path}")
    return asset


def ensure_asset(directory, name, asset_class, factory):
    path = f"{directory}/{name}"
    if asset_library.does_asset_exist(path):
        return load(path)
    asset = asset_tools.create_asset(name, directory, asset_class, factory)
    if asset is None:
        raise RuntimeError(f"Kon {path} niet maken")
    unreal.log(f"Gemaakt: {path}")
    return asset


def make_key(key_name):
    key = unreal.Key()
    key.import_text(key_name)
    return key


def setup_input():
    action = ensure_asset(INPUT_ACTION_DIR, INPUT_ACTION_NAME, unreal.InputAction, unreal.InputAction_Factory())
    context = load(MAPPING_CONTEXT)
    context.unmap_all_keys_from_action(action)
    for key_name in ATTACK_KEYS:
        context.map_key(action, make_key(key_name))
    asset_library.save_loaded_assets([action, context], only_if_is_dirty=False)
    return action


def find_root_motion_end(animation):
    """Tijdstip (s) waarna de animatie het personage niet meer verplaatst."""
    length = unreal.AnimationLibrary.get_sequence_length(animation)
    total = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, length).translation
    time = length
    while time > ROOT_MOTION_SAMPLE_STEP:
        earlier = time - ROOT_MOTION_SAMPLE_STEP
        moved = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, earlier).translation
        if not moved.is_near_equal(total, 0.1):
            break
        time = earlier
    return time


def setup_montage():
    animation = load(ATTACK_ANIMATION)
    warp_end = find_root_motion_end(animation)
    if warp_end <= ROOT_MOTION_SAMPLE_STEP:
        raise RuntimeError(f"{ATTACK_ANIMATION} heeft geen root motion om te warpen")

    factory = unreal.AnimMontageFactory()
    factory.set_editor_property("source_animation", animation)
    factory.set_editor_property("target_skeleton", animation.get_editor_property("skeleton"))
    montage = ensure_asset(MONTAGE_DIR, MONTAGE_NAME, unreal.AnimMontage, factory)

    # Begin telkens met een leeg warp-spoor, zodat het script herhaalbaar is.
    if WARP_TRACK_NAME in [str(name) for name in unreal.AnimationLibrary.get_animation_notify_track_names(montage)]:
        unreal.AnimationLibrary.remove_animation_notify_track(montage, WARP_TRACK_NAME)
    unreal.AnimationLibrary.add_animation_notify_track(montage, WARP_TRACK_NAME)

    notify = unreal.AnimationLibrary.add_animation_notify_state_event(
        montage, WARP_TRACK_NAME, 0.0, warp_end, unreal.AnimNotifyState_MotionWarping
    )
    modifier = notify.get_editor_property("root_motion_modifier")
    modifier.set_editor_property("warp_target_name", WARP_TARGET_NAME)
    # De montage mag pas uitfaden na het warp-venster. Tijdens het uitfaden telt haar root motion maar deels mee,
    # waardoor het personage te vroeg zou stoppen.
    length = unreal.AnimationLibrary.get_sequence_length(montage)
    blend_out = montage.get_editor_property("blend_out")
    blend_out_time = min(blend_out.get_editor_property("blend_time"), max(0.0, length - warp_end - BLEND_OUT_MARGIN))
    blend_out.set_editor_property("blend_time", blend_out_time)
    montage.set_editor_property("blend_out", blend_out)

    unreal.log(f"Warp-venster van 0.00 tot {warp_end:.2f} s in {MONTAGE_NAME}, uitfaden in {blend_out_time:.2f} s")

    asset_library.save_loaded_asset(montage, only_if_is_dirty=False)
    return montage


def setup_dummy_blueprint():
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.RRTrainingDummy)
    blueprint = ensure_asset(DUMMY_BLUEPRINT_DIR, DUMMY_BLUEPRINT_NAME, unreal.Blueprint, factory)

    defaults = unreal.get_default_object(blueprint.generated_class())
    mesh = defaults.get_editor_property("mesh")
    mesh.set_editor_property("skeletal_mesh_asset", load(DUMMY_MESH))
    mesh.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    animation_data = mesh.get_editor_property("animation_data")
    animation_data.set_editor_property("anim_to_play", load(IDLE_ANIMATION))
    animation_data.set_editor_property("saved_looping", True)
    animation_data.set_editor_property("saved_playing", True)
    mesh.set_editor_property("animation_data", animation_data)

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    asset_library.save_loaded_asset(blueprint, only_if_is_dirty=False)
    return blueprint


def setup_player(action, montage):
    blueprint = load(PLAYER_BLUEPRINT)
    defaults = unreal.get_default_object(blueprint.generated_class())
    defaults.set_editor_property("attack_action", action)
    defaults.get_editor_property("combat").set_editor_property("attack_montage", montage)

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    asset_library.save_loaded_asset(blueprint, only_if_is_dirty=False)


def open_level():
    """Opent het level als het nog niet open staat. Weigert als dat onbewaard werk zou weggooien."""
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

    if level_editor.is_in_play_in_editor():
        raise RuntimeError("Stop Play in Editor voor je dit script draait")

    world = editor.get_editor_world()
    if world is None or world.get_outermost().get_name() != LEVEL:
        if not level_editor.load_level(LEVEL, unreal.LevelEditorUnsavedChangesPolicy.FAIL):
            raise RuntimeError(f"Kon {LEVEL} niet openen. Bewaar of verwerp eerst de wijzigingen in het open level.")
        world = editor.get_editor_world()
    return world


def place_dummy(dummy_blueprint):
    world = open_level()
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    dummy_class = dummy_blueprint.generated_class()
    actors = actor_subsystem.get_all_level_actors()

    player_starts = [actor for actor in actors if isinstance(actor, unreal.PlayerStart)]
    if not player_starts:
        raise RuntimeError("Geen PlayerStart in het level")
    start = player_starts[0]

    # De pop staat schuin voor de PlayerStart, zodat de aanval ook moet draaien, en kijkt naar de speler.
    start_location = start.get_actor_location()
    location = (
        start_location
        + start.get_actor_forward_vector() * DUMMY_FORWARD_OF_PLAYER_START
        + start.get_actor_right_vector() * DUMMY_RIGHT_OF_PLAYER_START
    )
    rotation = unreal.MathLibrary.find_look_at_rotation(location, start_location)

    dummies = [actor for actor in actors if actor.get_class() == dummy_class]
    dummy = dummies[0] if dummies else actor_subsystem.spawn_actor_from_class(dummy_class, location, rotation)

    # De capsules van de PlayerStart en de pop zijn niet even hoog: zet de pop met haar voeten op dezelfde vloer.
    start_half_height = start.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
    dummy_half_height = dummy.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
    location.z = start_location.z - start_half_height + dummy_half_height

    dummy.modify()
    dummy.set_actor_location_and_rotation(location, rotation, False, False)
    dummy.set_actor_label("TrainingDummy")

    # Bewaar alleen wat dit script aanraakt: de pop (een apart bestand per actor) en het level zelf.
    packages = [dummy.get_outermost(), world.get_outermost()]
    if not unreal.EditorLoadingAndSavingUtils.save_packages(packages, True):
        raise RuntimeError("De trainingspop kon niet bewaard worden")
    unreal.log(f"Trainingspop staat op {location}")

def main():
    action = setup_input()
    montage = setup_montage()
    dummy_blueprint = setup_dummy_blueprint()
    setup_player(action, montage)
    place_dummy(dummy_blueprint)
    unreal.log("Assets van fase 1 staan klaar")


main()
