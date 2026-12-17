"""Maakt de assets van roadmapfase 1 en koppelt ze aan het spelerspersonage.

Draai dit in de Unreal Editor (Tools > Execute Python Script, of het Python-commando in de Output Log). Draai daarna
fase2_assets.py: sinds fase 2 staan de aanvallen in een moveset, speelt de pop een Animation Blueprint met reacties,
en stelt fase 2 de vensters van AM_Attack_01 af.

Het script is herhaalbaar. Wat ontbreekt, wordt gemaakt; wat bestaat, wordt alleen bijgewerkt waar het verschilt van
wat hieronder staat, en een pakket wordt alleen bewaard als het nieuw is of gewijzigd werd. Een herhaalde run laat zo
staan wat fase 2 erbovenop bouwde.

Wat het doet:
  1. Input action IA_Attack, gekoppeld aan X op de controller en de linkermuisknop in IMC_Default.
  2. Montage AM_Attack_01 van MM_Attack_01, met een Motion Warping-venster voor het warp target "AttackTarget". Alleen
     als ze nog niet bestaat: daarna stelt fase2_assets.py haar af.
  3. Blueprint BP_TrainingDummy met de mannequin-mesh. De idle als losse animatie alleen als de Blueprint nieuw is:
     daarna speelt de pop de Animation Blueprint van fase 2.
  4. Aanvalsknop op BP_ThirdPersonCharacter.
  5. Een trainingspop in Lvl_ThirdPerson, schuin voor de PlayerStart.
"""

import os
import stat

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

# Pakketten die deze run bewaarde.
saved_packages = []


def load(path):
    asset = asset_library.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Asset ontbreekt: {path}")
    return asset


def ensure_asset(directory, name, asset_class, factory):
    """Geeft (asset, nieuw) terug. Een nieuw asset moet altijd bewaard worden."""
    path = f"{directory}/{name}"
    if asset_library.does_asset_exist(path):
        return load(path), False
    asset = asset_tools.create_asset(name, directory, asset_class, factory)
    if asset is None:
        raise RuntimeError(f"Kon {path} niet maken")
    unreal.log(f"Gemaakt: {path}")
    return asset, True


def make_writable(package_name):
    """Git LFS zet .uasset na een commit op alleen-lezen (lockable). Bewaren faalt dan."""
    if not package_name.startswith("/Game/"):
        raise RuntimeError(f"Onverwacht pakket: {package_name}")
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    for extension in (".uasset", ".umap"):
        path = os.path.join(content_dir, package_name[len("/Game/"):] + extension)
        if os.path.exists(path):
            os.chmod(path, os.stat(path).st_mode | stat.S_IWRITE)


def save(asset):
    package_name = asset.get_outermost().get_name()
    make_writable(package_name)
    if not asset_library.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError(f"Kon {asset.get_path_name()} niet bewaren")
    saved_packages.append(package_name)


def make_key(key_name):
    key = unreal.Key()
    key.import_text(key_name)
    return key


def mapped_keys(context, action):
    # In UE 5.9 staan de toetsen in DefaultKeyMappings; de oudere property Mappings is leeg.
    mappings = context.get_editor_property("default_key_mappings").get_editor_property("mappings")
    return sorted(
        str(mapping.get_editor_property("key").export_text())
        for mapping in mappings
        if mapping.get_editor_property("action") == action
    )


def setup_input():
    action, created = ensure_asset(INPUT_ACTION_DIR, INPUT_ACTION_NAME, unreal.InputAction, unreal.InputAction_Factory())
    if created:
        save(action)
    context = load(MAPPING_CONTEXT)
    desired = sorted(make_key(key_name).export_text() for key_name in ATTACK_KEYS)
    current = mapped_keys(context, action)
    if current != desired:
        unreal.log(f"Wijzigen: toetsen van {INPUT_ACTION_NAME} in {MAPPING_CONTEXT}: nu {current}, moet {desired}")
        context.unmap_all_keys_from_action(action)
        for key_name in ATTACK_KEYS:
            context.map_key(action, make_key(key_name))
        save(context)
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
    """Maakt AM_Attack_01 met een warp-venster. Bestaat ze al, dan blijft ze zoals ze is: fase2_assets.py stelt haar
    vensters af."""
    path = f"{MONTAGE_DIR}/{MONTAGE_NAME}"
    if asset_library.does_asset_exist(path):
        unreal.log(f"Bestaat al, fase2_assets.py stelt ze af: {path}")
        return load(path)

    animation = load(ATTACK_ANIMATION)
    warp_end = find_root_motion_end(animation)
    if warp_end <= ROOT_MOTION_SAMPLE_STEP:
        raise RuntimeError(f"{ATTACK_ANIMATION} heeft geen root motion om te warpen")

    factory = unreal.AnimMontageFactory()
    factory.set_editor_property("source_animation", animation)
    factory.set_editor_property("target_skeleton", animation.get_editor_property("skeleton"))
    montage, _ = ensure_asset(MONTAGE_DIR, MONTAGE_NAME, unreal.AnimMontage, factory)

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
    save(montage)
    return montage


def setup_dummy_blueprint():
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.RRTrainingDummy)
    blueprint, created = ensure_asset(DUMMY_BLUEPRINT_DIR, DUMMY_BLUEPRINT_NAME, unreal.Blueprint, factory)

    defaults = unreal.get_default_object(blueprint.generated_class())
    mesh = defaults.get_editor_property("mesh")
    dummy_mesh = load(DUMMY_MESH)
    changed = mesh.get_editor_property("skeletal_mesh_asset") != dummy_mesh
    if changed:
        unreal.log(f"Wijzigen: mesh van {DUMMY_BLUEPRINT_NAME} naar {DUMMY_MESH}")
        mesh.set_editor_property("skeletal_mesh_asset", dummy_mesh)

    if created:
        # Een idle als losse animatie, zodat de pop niet in T-pose staat tot fase2_assets.py haar Animation Blueprint
        # zet. Een bestaande pop krijgt dit niet terug: fase 2 heeft dat vervangen.
        mesh.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        animation_data = mesh.get_editor_property("animation_data")
        animation_data.set_editor_property("anim_to_play", load(IDLE_ANIMATION))
        animation_data.set_editor_property("saved_looping", True)
        animation_data.set_editor_property("saved_playing", True)
        mesh.set_editor_property("animation_data", animation_data)

    if created or changed:
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        save(blueprint)
    return blueprint


def setup_player(action):
    blueprint = load(PLAYER_BLUEPRINT)
    defaults = unreal.get_default_object(blueprint.generated_class())
    if defaults.get_editor_property("attack_action") == action:
        return
    unreal.log(f"Wijzigen: AttackAction van {PLAYER_BLUEPRINT} naar {INPUT_ACTION_NAME}")
    defaults.set_editor_property("attack_action", action)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    save(blueprint)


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
    if dummies:
        # Sinds fase 3 bepaalt fase3_assets.py waar de poppen staan. Een pop die er al staat, blijft waar ze is.
        unreal.log(f"Klopt al: {len(dummies)} trainingspop(pen) in het level (plaatsing: fase3_assets.py)")
        return
    created = not dummies
    dummy = dummies[0] if dummies else actor_subsystem.spawn_actor_from_class(dummy_class, location, rotation)

    # De capsules van de PlayerStart en de pop zijn niet even hoog: zet de pop met haar voeten op dezelfde vloer.
    start_half_height = start.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
    dummy_half_height = dummy.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
    location.z = start_location.z - start_half_height + dummy_half_height

    in_place = (
        dummy.get_actor_location().is_near_equal(location, 0.1)
        and dummy.get_actor_rotation().is_near_equal(rotation, 0.1)
        and dummy.get_actor_label() == "TrainingDummy"
    )
    if in_place and not created:
        unreal.log(f"Klopt al: trainingspop op {location}")
        return

    dummy.modify()
    dummy.set_actor_location_and_rotation(location, rotation, False, False)
    dummy.set_actor_label("TrainingDummy")

    # Bewaar alleen wat dit script aanraakt: de pop (een apart bestand per actor) en, bij een nieuwe pop, het level.
    packages = [dummy.get_outermost()] + ([world.get_outermost()] if created else [])
    for package in packages:
        make_writable(package.get_name())
    if not unreal.EditorLoadingAndSavingUtils.save_packages(packages, True):
        raise RuntimeError("De trainingspop kon niet bewaard worden")
    saved_packages.extend(package.get_name() for package in packages)
    unreal.log(f"Trainingspop staat op {location}")


def main():
    saved_packages.clear()
    action = setup_input()
    setup_montage()
    dummy_blueprint = setup_dummy_blueprint()
    setup_player(action)
    place_dummy(dummy_blueprint)
    if saved_packages:
        unreal.log(f"Assets van fase 1 staan klaar. Bewaard: {saved_packages}")
    else:
        unreal.log("Assets van fase 1 staan klaar. Alles klopte al: niets gewijzigd, niets bewaard")
    return saved_packages


if __name__ == "__main__":
    main()
