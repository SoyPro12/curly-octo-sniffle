"""Zet de vier trainingspoppen van roadmapfase 3 (doelselectie) in Lvl_ThirdPerson.

Spec: docs/specs/fase-3-doelselectie.md. De poppen staan in een boog voor de PlayerStart, op verschillende afstanden,
zodat de speler met de stick tussen ze kiest en zowel de gewone slag (dichtbij) als de openingsaanval (vanaf 300 cm)
kan proberen. Elke pop kijkt naar de PlayerStart.

Het script is herhaalbaar: staat een pop al goed, dan wijzigt en bewaart het niets. De pop die fase1_assets.py
plaatste, wordt verplaatst; de andere drie komen erbij. De openingsaanval en de moveset komen van opener_aanval.py en
fase2_assets.py, in die volgorde.

Draaien zonder editorvenster (de editor mag het project niet open hebben):

    UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<repo>/Tools/EditorScripts/fase3_assets.py

of in de editor met Tools > Execute Python Script. Met de omgevingsvariabele RR_FASE3_DRY_RUN=1 meldt het alleen wat het
zou wijzigen.
"""

import math
import os
import stat

import unreal

LEVEL = "/Game/ThirdPerson/Lvl_ThirdPerson"
DUMMY_BLUEPRINT = "/Game/Combat/Blueprints/BP_TrainingDummy"

# De poppen: (label, hoek in graden tegenover de kijkrichting van de PlayerStart (positief is rechts), afstand in cm).
# Geen twee poppen staan dichter dan 270 cm bij elkaar: na een slag op de ene staat de volgende op 270 tot 330 cm.
# Van de start: pop 1 dichtbij (gewone slag), de andere drie op 330 cm of verder (openingsaanval).
DUMMIES = [
    ("TrainingDummy", -40.0, 260.0),
    ("TrainingDummy_2", -8.0, 480.0),
    ("TrainingDummy_3", 25.0, 330.0),
    ("TrainingDummy_4", 55.0, 520.0),
]
# Zoveel (cm) mag de vloer onder een pop hoger of lager liggen dan onder de PlayerStart.
FLOOR_TOLERANCE = 5.0

saved_packages = []


def load(path):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Asset ontbreekt: {path}")
    return asset


def make_writable(package_name):
    """Git LFS zet .uasset na een commit op alleen-lezen (lockable). Bewaren faalt dan."""
    if not package_name.startswith("/Game/"):
        raise RuntimeError(f"Onverwacht pakket: {package_name}")
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    for extension in (".uasset", ".umap"):
        path = os.path.join(content_dir, package_name[len("/Game/"):] + extension)
        if os.path.exists(path):
            os.chmod(path, os.stat(path).st_mode | stat.S_IWRITE)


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
    if world is None or world.get_outermost().get_name() != LEVEL:
        raise RuntimeError(f"{LEVEL} staat niet open na het laden")
    return world


def floor_height(world, location, ignore):
    """Hoogte (z) van de vloer onder een punt, of None als er geen vloer is."""
    hit = unreal.SystemLibrary.line_trace_single(
        world,
        unreal.Vector(location.x, location.y, location.z + 100.0),
        unreal.Vector(location.x, location.y, location.z - 400.0),
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
        False,
        ignore,
        unreal.DrawDebugTrace.NONE,
        True,
    )
    if hit is None:
        return None
    values = hit.to_tuple()
    # to_tuple: blocking_hit, initial_overlap, time, distance, location, impact_point, ...
    return values[4].z if values[0] else None


def desired_placements(world, start, dummy_class, existing):
    """Per pop: (label, plaats, draaiing). De voeten van elke pop staan op de vloer van de PlayerStart."""
    start_location = start.get_actor_location()
    start_half_height = start.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
    dummy_half_height = (
        unreal.get_default_object(dummy_class).get_editor_property("capsule").get_scaled_capsule_half_height()
    )
    floor = start_location.z - start_half_height
    forward = start.get_actor_forward_vector()
    right = start.get_actor_right_vector()

    placements = []
    for label, angle, distance in DUMMIES:
        radians = math.radians(angle)
        offset = forward * (math.cos(radians) * distance) + right * (math.sin(radians) * distance)
        location = unreal.Vector(start_location.x + offset.x, start_location.y + offset.y, floor + dummy_half_height)
        found = floor_height(world, unreal.Vector(location.x, location.y, floor), [start] + existing)
        if found is None or abs(found - floor) > FLOOR_TOLERANCE:
            raise RuntimeError(
                f"Onder {label} ({angle:.0f} graden, {distance:.0f} cm) ligt de vloer niet op de hoogte van de "
                f"PlayerStart (gevonden: {found}, verwacht: {floor:.1f}): pas DUMMIES aan"
            )
        rotation = unreal.MathLibrary.find_look_at_rotation(location, unreal.Vector(start_location.x, start_location.y, location.z))
        placements.append((label, location, rotation))
    return placements


def main(dry_run=False):
    saved_packages.clear()
    world = open_level()
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    dummy_class = load(DUMMY_BLUEPRINT).generated_class()

    actors = actor_subsystem.get_all_level_actors()
    player_starts = [actor for actor in actors if isinstance(actor, unreal.PlayerStart)]
    if not player_starts:
        raise RuntimeError("Geen PlayerStart in het level")
    existing = [actor for actor in actors if actor.get_class() == dummy_class]
    by_label = {actor.get_actor_label(): actor for actor in existing}
    unknown = sorted(set(by_label) - {label for label, _, _ in DUMMIES})
    if unknown:
        raise RuntimeError(f"Poppen in {LEVEL} die dit script niet kent: {unknown}. Verwijder ze of zet ze in DUMMIES.")

    changes = []
    packages = []
    created_any = False
    for label, location, rotation in desired_placements(world, player_starts[0], dummy_class, existing):
        dummy = by_label.get(label)
        if dummy is not None and dummy.get_actor_location().is_near_equal(location, 0.1) and dummy.get_actor_rotation().is_near_equal(rotation, 0.1):
            unreal.log(f"Klopt al: {label} op {location}")
            continue
        changes.append(f"{label}: {'verplaatsen' if dummy else 'plaatsen'} naar {location}")
        if dry_run:
            unreal.log(f"Zou wijzigen: {changes[-1]}")
            continue
        unreal.log(f"Wijzigen: {changes[-1]}")
        if dummy is None:
            dummy = actor_subsystem.spawn_actor_from_class(dummy_class, location, rotation)
            if dummy is None:
                raise RuntimeError(f"Kon {label} niet plaatsen")
            dummy.set_actor_label(label)
            created_any = True
        else:
            dummy.modify()
        dummy.set_actor_location_and_rotation(location, rotation, False, False)
        if not dummy.get_actor_location().is_near_equal(location, 0.1):
            raise RuntimeError(f"{label} staat na het plaatsen niet op {location}")
        packages.append(dummy.get_outermost())

    if dry_run:
        unreal.log(f"Proefrun: {len(changes)} verschil(len), niets gewijzigd")
        return changes
    if not packages:
        unreal.log("De poppen van fase 3 staan klaar. Alles klopte al: niets gewijzigd, niets bewaard")
        return changes

    # Bewaar alleen wat dit script aanraakt: de poppen (een apart bestand per actor) en, bij een nieuwe pop, het level.
    if created_any:
        packages.append(world.get_outermost())
    for package in packages:
        make_writable(package.get_name())
    if not unreal.EditorLoadingAndSavingUtils.save_packages(packages, True):
        raise RuntimeError("De poppen konden niet bewaard worden")
    saved_packages.extend(package.get_name() for package in packages)
    unreal.log(f"De poppen van fase 3 staan klaar. Bewaard: {saved_packages}")
    return changes


if __name__ == "__main__":
    main(dry_run=os.environ.get("RR_FASE3_DRY_RUN") == "1")
