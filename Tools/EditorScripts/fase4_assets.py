"""Maakt de assets van roadmapfase 4 (vijanden, de waarschuwing, de counter) en koppelt ze.

Spec: docs/specs/fase-4-vijanden.md, taak 5. Draai dit na opener_aanval.py, fase2_assets.py en fase3_assets.py: het
gebruikt hun montages, de moveset-klasse en de poppen in het level. Het script is herhaalbaar: het vergelijkt per asset
wat er staat met wat er moet staan, en wijzigt en bewaart een pakket alleen als er iets verschilt. Een tweede run op een
stand die klopt, bewaart niets.

Draaien zonder editorvenster (de editor mag het project niet open hebben, en er mag geen build of testrun lopen):

    UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<repo>/Tools/EditorScripts/fase4_assets.py -unattended -nullrhi -nosplash -nosound

of in de editor met Tools > Execute Python Script. Met de omgevingsvariabele RR_FASE4_DRY_RUN=1 meldt het alleen wat het
zou wijzigen. Staat RR_FASE4_REPORT op een pad, dan schrijft het daar als JSON wat het mat en bewaarde (unreal.log komt
zonder venster alleen in Saved/Logs).

Let op: de waarden hieronder zijn de bron. Wie ze in de editor anders afstelt, ziet ze bij de volgende run overschreven
worden; pas ze hier aan.

Wat het doet:
  1. Input action IA_Counter, in IMC_Default op Y van de controller en de rechtermuisknop.
  2. AM_Counter_01 uit MM_Attack_02: warp-venster, een gemeten raakvenster en de curve DisableFootIK, zonder combovenster.
  3. BP_ThirdPersonCharacter: CounterAction, en op het combat-component CounterMontage, de reactiemontages en de
     nederlaagmontages.
  4. DA_Moveset_Enemy_Basic: één stap met AM_Attack_01.
  5. Materiaalinstanties met een rode tint voor de vijand.
  6. WBP_AttackWarning: een rood vlak met een uitroepteken, gebouwd met de widget-API voor scripts van UE 5.9
     (WidgetBlueprintEditorSubsystem, experimenteel).
  7. BP_Enemy_Basic: kind van ARREnemyCharacter met de mannequin, ABP_Unarmed, de moveset, de montages, de materialen
     en de widget.
  8. Drie vijanden in Lvl_ThirdPerson, op de begane grond, ver van de start en van de poppen.
"""

import json
import math
import os
import sys

import unreal

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "EditorScripts")
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import fase2_assets as fase2  # noqa: E402  (hulpfuncties: vergelijken, bewaren, montages meten)
import fase3_assets as fase3  # noqa: E402  (de vloer en de obstakels van het level)

ANIMS = fase2.ANIMS
PLAYER_BLUEPRINT = fase2.PLAYER_BLUEPRINT
PLAYER_CHILD_BLUEPRINTS = fase2.PLAYER_CHILD_BLUEPRINTS
MAPPING_CONTEXT = "/Game/Input/IMC_Default"
LEVEL = fase2.LEVEL
ENEMY_MESH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"

# --- Input ----------------------------------------------------------------------------------------------------------
INPUT_ACTION_DIR = "/Game/Input/Actions"
COUNTER_ACTION_NAME = "IA_Counter"
# Y op de controller (de counterknop uit de projectomschrijving) en de rechtermuisknop.
COUNTER_KEYS = ["Gamepad_FaceButton_Top", "RightMouseButton"]

# --- De counter -----------------------------------------------------------------------------------------------------
# MM_Attack_02 is vrij sinds de Kimodo-stoot de tweede slag van de combo werd: een linkse stoot (hand_l, snelst op
# 0,37-0,47 s) die tot in de as van het doelwit reikt. Het raakvenster is dat van AM_Attack_02.
COUNTER = {
    "montage": "AM_Counter_01",
    "animation": f"{ANIMS}/Unarmed/Attack/MM_Attack_02",
    "hit_windows": [("hand_l", 0.30, 0.55, 20.0)],
}
# De counter wordt gemeten van dichtbij tot MaxCounterDistance van het combat-component.
COUNTER_MEASURE_DISTANCES = [90.0, 150.0, 250.0, 350.0]

# --- De basisvijand -------------------------------------------------------------------------------------------------
DATA_DIR = fase2.DATA_DIR
ENEMY_MOVESET_NAME = "DA_Moveset_Enemy_Basic"
ENEMY_ATTACK_MONTAGE = "AM_Attack_01"
ENEMY_ATTACK_DAMAGE = 10.0
ENEMY_BLUEPRINT_DIR = "/Game/Combat/Blueprints"
ENEMY_BLUEPRINT_NAME = "BP_Enemy_Basic"
ENEMY_ANIM_BLUEPRINT = fase2.PLAYER_ANIM_BLUEPRINT

MATERIAL_DIR = "/Game/Combat/Materials"
# Naam van de materiaalinstantie per slot van de mesh. De tint komt in de eerste vectorparameter uit TINT_PARAMETERS
# die het basismateriaal kent; kent het er geen, dan krijgt de vijand de gewone materialen (met een waarschuwing).
ENEMY_MATERIAL_PREFIX = "MI_Enemy_Basic_"
TINT_PARAMETERS = ["Tint", "Paint Tint", "BodyColor", "Base Color Tint", "Color"]
ENEMY_TINT = (0.55, 0.05, 0.04, 1.0)

# --- De waarschuwing ------------------------------------------------------------------------------------------------
UI_DIR = "/Game/Combat/UI"
WARNING_WIDGET_NAME = "WBP_AttackWarning"
WARNING_BORDER_NAME = "WarningBorder"
WARNING_TEXT_NAME = "WarningText"
WARNING_COLOR = (1.0, 0.22, 0.05, 0.95)
WARNING_TEXT = "!"
WARNING_FONT_SIZE = 40
WARNING_PADDING = (16.0, 0.0, 16.0, 2.0)

# --- Het level ------------------------------------------------------------------------------------------------------
# De vijanden: (label, cm vooruit van de PlayerStart, cm naar rechts). Negatief vooruit is achter de speler.
# Minstens MIN_DISTANCE van de start en van elke pop, zodat de hoek met de poppen rustig blijft tot de speler naar de
# vijanden loopt: een vijand komt pas in actie binnen EngageDistance (1200 cm).
# De PlayerStart staat op een verhoog van 2 m in het midden van het level (4000 x 4000 cm, muren op 1800 cm). De
# vijanden staan achter de speler op de begane grond, tegen de achtermuur, tussen de zuilen en de hellingen daar. De
# middelste staat in het verlengde van de helling achter de start. Vijanden lopen in rechte lijn (geen navmesh): wie op
# het verhoog blijft staan, ziet ze tegen de wand lopen. Het gevecht hoort beneden.
ENEMIES = [
    ("Enemy_Basic_1", -1550.0, 0.0),
    ("Enemy_Basic_2", -1500.0, 500.0),
    ("Enemy_Basic_3", -1500.0, -500.0),
]
MIN_DISTANCE = 1500.0
# Vrije ruimte (cm) rond het midden van een vijand, tot de doos van het dichtste obstakel.
ENEMY_CLEARANCE = 60.0
# Wat meer dan dit (cm) boven de grond uitsteekt, is een obstakel en geen trede.
ENEMY_STEP = 30.0

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
anim_library = unreal.AnimationLibrary
material_library = unreal.MaterialEditingLibrary

# Wat deze run mat, om terug te lezen (RR_FASE4_REPORT).
report = {}


def r(value):
    return fase2.r(value)


# --- 1. Input -------------------------------------------------------------------------------------------------------


def make_key(key_name):
    key = unreal.Key()
    key.import_text(key_name)
    return key


def key_mappings(context):
    """(toets, pad van de actie) voor elke mapping. In UE 5.9 staan ze in DefaultKeyMappings."""
    mappings = context.get_editor_property("default_key_mappings").get_editor_property("mappings")
    return [
        (str(mapping.get_editor_property("key").export_text()), fase2.path_of(mapping.get_editor_property("action")))
        for mapping in mappings
    ]


def setup_input():
    action, created = fase2.ensure_asset(INPUT_ACTION_DIR, COUNTER_ACTION_NAME, unreal.InputAction, unreal.InputAction_Factory())
    if created:
        # Digitaal (bool) is de standaard van een nieuwe input action.
        fase2.save(action)
    context = fase2.load(MAPPING_CONTEXT)
    desired = sorted(make_key(key_name).export_text() for key_name in COUNTER_KEYS)
    mappings = key_mappings(context)
    # Een toets die al bij een andere actie hoort, nemen we niet stil over.
    taken = [(key, other) for key, other in mappings if key in desired and other != action.get_path_name()]
    if taken:
        raise RuntimeError(f"Toetsen voor {COUNTER_ACTION_NAME} zijn al in gebruik in {MAPPING_CONTEXT}: {taken}")
    current = sorted(key for key, other in mappings if other == action.get_path_name())
    if fase2.report_difference(f"toetsen van {COUNTER_ACTION_NAME} in {MAPPING_CONTEXT}", current, desired):
        context.unmap_all_keys_from_action(action)
        for key_name in COUNTER_KEYS:
            context.map_key(action, make_key(key_name))
        fase2.verify(
            f"toetsen van {COUNTER_ACTION_NAME}",
            sorted(key for key, other in key_mappings(context) if other == action.get_path_name()),
            desired,
        )
        fase2.save(context)
    return action


# --- 2. De countermontage -------------------------------------------------------------------------------------------


def player_combat_defaults():
    return unreal.get_default_object(fase2.load(PLAYER_BLUEPRINT).generated_class()).get_editor_property("combat")


def setup_counter_montage():
    """Zoals een aanvalsmontage (fase2.setup_attack_montage), zonder combovenster: na een counter start een aanval uit
    de buffer als de montage uitfaadt. Gemeten met de eindafstand en het bereik van de counter op het combat-component."""
    combat = player_combat_defaults()
    sizes = fase2.measurements()
    sizes["stand_off"] = float(combat.get_editor_property("counter_stand_off_distance")) or sizes["stand_off"]
    # De counter raakt een vijand, niet de pop: meet tegen de capsule van ARREnemyCharacter.
    enemy_capsule = unreal.get_default_object(unreal.RREnemyCharacter).get_editor_property("capsule_component")
    sizes["radius"] = float(enemy_capsule.get_scaled_capsule_radius())
    sizes["half_height"] = float(enemy_capsule.get_scaled_capsule_half_height())
    max_distance = float(combat.get_editor_property("max_counter_distance"))

    animation = fase2.load(COUNTER["animation"])
    length = anim_library.get_sequence_length(animation)
    if not animation.get_editor_property("enable_root_motion"):
        raise RuntimeError(f"{COUNTER['animation']} heeft root motion uit: zet ze aan op de animatie")
    warp_end = fase2.find_root_motion_end(animation)
    travel = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, warp_end).translation
    travel = math.hypot(travel.x, travel.y)
    if travel < sizes["player_radius"]:
        raise RuntimeError(f"{COUNTER['animation']} legt in het warp-venster maar {travel:.1f} cm af: ze blijft ter plaatse")
    blend_out = min(fase2.MAX_ATTACK_BLEND_OUT, max(0.0, length - warp_end - fase2.BLEND_OUT_MARGIN))
    blend_out_start = length - blend_out
    for bone, start, end, _ in COUNTER["hit_windows"]:
        if not 0.0 <= start < end <= blend_out_start:
            raise RuntimeError(f"Raakvenster {bone} {start:.2f}-{end:.2f} s in {COUNTER['montage']} moet sluiten voor het uitfaden ({blend_out_start:.2f} s)")

    # Raakt de slag een doelwit op elke afstand waarop een counter kan starten?
    hits = []
    tracks = {}
    distances = sorted({distance for distance in COUNTER_MEASURE_DISTANCES if distance <= max_distance} | {max_distance})
    for start_distance in distances:
        hit = fase2.measure_first_hit(animation, COUNTER["hit_windows"], warp_end, start_distance, sizes, tracks)
        if hit is None:
            raise RuntimeError(f"{COUNTER['montage']} raakt het doelwit niet vanaf {start_distance:.0f} cm: pas het raakvenster aan")
        if hit["end"] - hit["time"] < fase2.HIT_MARGIN - 1e-6:
            raise RuntimeError(f"{COUNTER['montage']} raakt vanaf {start_distance:.0f} cm pas op {hit['time']:.3f} s, te dicht bij het einde van het raakvenster ({hit['end']:.2f} s)")
        if hit["closest"] > hit["radius"] - fase2.REACH_MARGIN + 1e-6:
            raise RuntimeError(f"{COUNTER['montage']}: {hit['bone']} komt vanaf {start_distance:.0f} cm hoogstens {hit['closest']:.1f} cm van de capsule, bij straal {hit['radius']:.0f}")
        hits.append(f"{start_distance:.0f} cm: {hit['bone']} op {hit['time']:.3f} s, dichtst {hit['closest']:.1f} cm bij straal {hit['radius']:.0f}")
    report["AM_Counter_01"] = {
        "length": r(length),
        "warp": (0.0, r(warp_end)),
        "warp_travel_cm": round(travel, 1),
        "hit_windows": COUNTER["hit_windows"],
        "blend_out_start": r(blend_out_start),
        "stand_off": r(sizes["stand_off"]),
        "max_counter_distance": r(max_distance),
        "first_hits": hits,
    }
    unreal.log(f"{COUNTER['montage']}: lengte {length:.2f} s, warp 0.00-{warp_end:.2f} s ({travel:.1f} cm), uitfaden vanaf {blend_out_start:.2f} s. {'; '.join(hits)}")

    # Vroeg draaien, zoals de aanvallen: de speler staat naar de aanvaller gedraaid voor de counterslag vertrekt.
    rotation = fase2.warp_rotation(COUNTER, warp_end)
    report["AM_Counter_01"]["warp_rotation"] = rotation
    report["AM_Counter_01"]["predicted_remaining_degrees"] = fase2.early_turn_prediction(COUNTER, warp_end, rotation)
    montage, created = fase2.make_montage(COUNTER["montage"], animation)
    fase2.check_montage_source(montage, animation)
    desired = {
        "warp": fase2.desired_warp_state(warp_end, rotation),
        "hit": [(r(start), r(end - start), bone, r(radius)) for bone, start, end, radius in COUNTER["hit_windows"]],
        # Geen combovenster.
        "combo": None,
        "blend_out": r(blend_out),
        "auto_blend_out": True,
        "blend_out_trigger_time": -1.0,
        "curve": ((0.0, r(length)), (1.0, 1.0)),
    }
    if fase2.report_difference(COUNTER["montage"], fase2.attack_montage_state(montage), desired) or created:
        fase2.add_warp_window(montage, warp_end, rotation)
        fase2.set_blend_time(montage, "blend_out", blend_out)
        montage.set_editor_property("enable_auto_blend_out", True)
        montage.set_editor_property("blend_out_trigger_time", -1.0)
        fase2.reset_notify_track(montage, fase2.HIT_TRACK_NAME)
        for bone, start, end, radius in COUNTER["hit_windows"]:
            window = anim_library.add_animation_notify_state_event(montage, fase2.HIT_TRACK_NAME, start, end - start, unreal.RRAnimNotifyState_HitWindow)
            window.set_editor_property("socket_name", bone)
            window.set_editor_property("radius", radius)
        if fase2.COMBO_TRACK_NAME in [str(name) for name in anim_library.get_animation_notify_track_names(montage)]:
            anim_library.remove_animation_notify_track(montage, fase2.COMBO_TRACK_NAME)
        fase2.set_foot_ik_curve(montage, length)
        fase2.verify(COUNTER["montage"], fase2.attack_montage_state(montage), desired)
        fase2.save(montage)
    return montage


# --- 3. De speler ---------------------------------------------------------------------------------------------------


def reaction_montages():
    """De reactie- en nederlaagmontages van fase 2, per kant, als (hit_reactions, defeats) met RRHitDirection als sleutel."""
    direction = unreal.RRHitDirection
    hit_reactions = {getattr(direction, key): fase2.load(f"{fase2.MONTAGE_DIR}/{name}") for key, (name, _) in fase2.HIT_REACTIONS.items()}
    defeats = {getattr(direction, key): fase2.load(f"{fase2.MONTAGE_DIR}/{name}") for key, (name, _) in fase2.DEFEATS.items()}
    # Een nederlaagmontage die vanzelf uitfaadt, zet een verslagen personage weer recht in idle.
    for montage in defeats.values():
        if montage.get_editor_property("enable_auto_blend_out"):
            raise RuntimeError(f"{montage.get_path_name()} faadt vanzelf uit: draai fase2_assets.py")
    return hit_reactions, defeats


def combat_reaction_state(combat):
    return {
        "hit_reaction_montages": fase2.montage_map_state(combat.get_editor_property("hit_reaction_montages")),
        "defeat_montages": fase2.montage_map_state(combat.get_editor_property("defeat_montages")),
    }


def player_state(blueprint):
    defaults = unreal.get_default_object(blueprint.generated_class())
    combat = defaults.get_editor_property("combat")
    state = combat_reaction_state(combat)
    state["counter_action"] = fase2.path_of(defaults.get_editor_property("counter_action"))
    state["counter_montage"] = fase2.path_of(combat.get_editor_property("counter_montage"))
    return state


def setup_player(counter_action, counter_montage, hit_reactions, defeats):
    blueprint = fase2.load(PLAYER_BLUEPRINT)
    desired = {
        "hit_reaction_montages": fase2.montage_map_state(hit_reactions),
        "defeat_montages": fase2.montage_map_state(defeats),
        "counter_action": counter_action.get_path_name(),
        "counter_montage": counter_montage.get_path_name(),
    }
    if fase2.report_difference(PLAYER_BLUEPRINT, player_state(blueprint), desired):
        defaults = unreal.get_default_object(blueprint.generated_class())
        defaults.set_editor_property("counter_action", counter_action)
        combat = defaults.get_editor_property("combat")
        combat.set_editor_property("counter_montage", counter_montage)
        combat.set_editor_property("hit_reaction_montages", hit_reactions)
        combat.set_editor_property("defeat_montages", defeats)
        fase2.compile_blueprint(blueprint)
        fase2.verify(PLAYER_BLUEPRINT, player_state(blueprint), desired)
        fase2.save(blueprint)
    else:
        fase2.ensure_compiled(blueprint)

    # De proefpersonages erven alles; een eigen waarde daar zou de tests op de twee personages uit elkaar trekken.
    for child_path in PLAYER_CHILD_BLUEPRINTS:
        if player_state(fase2.load(child_path)) != desired:
            raise RuntimeError(f"{child_path} overschrijft de counter of de reacties van {PLAYER_BLUEPRINT}")


# --- 4. De moveset van de vijand ------------------------------------------------------------------------------------


def setup_enemy_moveset():
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.RRMoveset)
    moveset, created = fase2.ensure_asset(DATA_DIR, ENEMY_MOVESET_NAME, unreal.RRMoveset, factory)

    definition = unreal.RRAttackDefinition()
    definition.set_editor_property("montage", fase2.load(f"{fase2.MONTAGE_DIR}/{ENEMY_ATTACK_MONTAGE}"))
    definition.set_editor_property("damage", ENEMY_ATTACK_DAMAGE)
    definition.set_editor_property("conditions", unreal.RRAttackConditions())
    definition.set_editor_property("stand_off_distance", 0.0)
    step = unreal.RRComboStep()
    step.set_editor_property("attacks", [definition])
    steps = [step]

    desired = fase2.moveset_state(steps)
    if fase2.report_difference(ENEMY_MOVESET_NAME, fase2.moveset_state(moveset.get_editor_property("combo_steps")), desired) or created:
        moveset.set_editor_property("combo_steps", steps)
        fase2.verify(ENEMY_MOVESET_NAME, fase2.moveset_state(moveset.get_editor_property("combo_steps")), desired)
        fase2.save(moveset)
    return moveset


# --- 5. De materialen van de vijand ---------------------------------------------------------------------------------


def setup_enemy_materials():
    """Per slot van de mesh een materiaalinstantie met een rode tint. Geeft de lijst voor OverrideMaterials terug, of
    een lege lijst als het basismateriaal geen tintparameter kent."""
    mesh = fase2.load(ENEMY_MESH)
    tint = unreal.LinearColor(*ENEMY_TINT)
    overrides = []
    for index, slot in enumerate(mesh.get_editor_property("materials")):
        parent = slot.get_editor_property("material_interface")
        if parent is None:
            overrides.append(None)
            continue
        known = [str(name) for name in material_library.get_vector_parameter_names(parent.get_base_material())]
        parameter = next((name for name in TINT_PARAMETERS if name in known), None)
        if parameter is None:
            unreal.log_warning(f"{parent.get_path_name()} kent geen tintparameter ({known}): de vijand houdt de gewone materialen")
            report["enemy_materials"] = f"geen tint: {parent.get_path_name()} kent alleen {known}"
            return []
        name = f"{ENEMY_MATERIAL_PREFIX}{index + 1:02d}"
        instance, created = fase2.ensure_asset(MATERIAL_DIR, name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())

        def material_state():
            return {
                "parent": fase2.path_of(instance.get_editor_property("parent")),
                "tint": tuple(r(channel) for channel in material_library.get_material_instance_vector_parameter_value(instance, parameter).to_tuple()),
            }

        desired = {"parent": parent.get_path_name(), "tint": tuple(r(channel) for channel in ENEMY_TINT)}
        if fase2.report_difference(f"{name} ({parameter})", material_state(), desired) or created:
            material_library.set_material_instance_parent(instance, parent)
            material_library.set_material_instance_vector_parameter_value(instance, parameter, tint)
            material_library.update_material_instance(instance)
            fase2.verify(name, material_state(), desired)
            fase2.save(instance)
        overrides.append(instance)
    report["enemy_materials"] = [fase2.path_of(material) for material in overrides]
    return overrides


# --- 6. De waarschuwing ---------------------------------------------------------------------------------------------


def widget_subsystem():
    """De widget-API voor scripts van UE 5.9 (experimenteel): een Widget Blueprint maken en zijn boom opbouwen."""
    return unreal.get_editor_subsystem(unreal.WidgetBlueprintEditorSubsystem)


def warning_widgets(blueprint):
    """(rootwidget, border, tekst) uit de boom van de Widget Blueprint; None waar er een ontbreekt."""
    tree = widget_subsystem().get_widgets(blueprint)
    infos = list(tree.get_editor_property("widgets"))
    root = next((info.get_editor_property("widget") for info in infos if info.get_editor_property("parent") is None), None)
    border = next((info.get_editor_property("widget") for info in infos if str(info.get_editor_property("widget_name")) == WARNING_BORDER_NAME), None)
    text = next((info.get_editor_property("widget") for info in infos if str(info.get_editor_property("widget_name")) == WARNING_TEXT_NAME), None)
    return root, border, text


def warning_state(blueprint):
    root, border, text = warning_widgets(blueprint)
    state = {"root": root.get_class().get_name() if root else None, "border": None, "text": None}
    if isinstance(border, unreal.Border):
        content = border.get_content()
        state["border"] = {
            "is_root": border == root,
            "color": tuple(r(channel) for channel in border.get_editor_property("brush_color").to_tuple()),
            "padding": tuple(r(getattr(border.get_editor_property("padding"), side)) for side in ("left", "top", "right", "bottom")),
            "content": str(content.get_name()) if content else None,
        }
    if isinstance(text, unreal.TextBlock):
        state["text"] = {
            "text": str(text.get_editor_property("text")),
            "font_size": r(text.get_editor_property("font").get_editor_property("size")),
        }
    return state


def setup_warning_widget():
    """Een rood vlak met een uitroepteken: een Border als rootwidget met een TextBlock erin."""
    path = f"{UI_DIR}/{WARNING_WIDGET_NAME}"
    subsystem = widget_subsystem()
    created = False
    if asset_library.does_asset_exist(path):
        blueprint = fase2.load(path)
    else:
        if fase2.dry_run_state["enabled"]:
            fase2.report_change(path, "ontbreekt en zou gemaakt worden")
            raise fase2.DryRunStop(path)
        blueprint = subsystem.create_widget_blueprint(UI_DIR, WARNING_WIDGET_NAME, unreal.UserWidget)
        if blueprint is None:
            raise RuntimeError(f"Kon {path} niet maken")
        unreal.log(f"Gemaakt: {path}")
        created = True

    desired = {
        "root": "Border",
        "border": {
            "is_root": True,
            "color": tuple(r(channel) for channel in WARNING_COLOR),
            "padding": tuple(r(side) for side in WARNING_PADDING),
            "content": WARNING_TEXT_NAME,
        },
        "text": {"text": WARNING_TEXT, "font_size": r(WARNING_FONT_SIZE)},
    }
    if fase2.report_difference(WARNING_WIDGET_NAME, warning_state(blueprint), desired) or created:
        root, border, text = warning_widgets(blueprint)
        if root is not None and border is None:
            raise RuntimeError(f"{path} heeft een ander rootwidget ({root.get_name()}): verwijder het asset, dan maakt het script het opnieuw")
        if border is None:
            border = subsystem.create_and_add_widget(blueprint, unreal.Border, WARNING_BORDER_NAME, None, -1).get_editor_property("widget")
            if border is None:
                raise RuntimeError(f"Kon geen Border toevoegen aan {path}")
        if text is None:
            text = subsystem.create_and_add_widget(blueprint, unreal.TextBlock, WARNING_TEXT_NAME, border, -1).get_editor_property("widget")
            if text is None:
                raise RuntimeError(f"Kon geen TextBlock toevoegen aan {path}")
        border.modify()
        border.set_editor_property("brush_color", unreal.LinearColor(*WARNING_COLOR))
        border.set_editor_property("padding", unreal.Margin(*WARNING_PADDING))
        text.modify()
        text.set_editor_property("text", WARNING_TEXT)
        font = text.get_editor_property("font")
        font.set_editor_property("size", WARNING_FONT_SIZE)
        text.set_editor_property("font", font)
        fase2.compile_blueprint(blueprint)
        fase2.verify(WARNING_WIDGET_NAME, warning_state(blueprint), desired)
        fase2.save(blueprint)
    else:
        fase2.ensure_compiled(blueprint)
    report["warning_widget"] = warning_state(blueprint)
    return blueprint


# --- 7. De Blueprint van de vijand ----------------------------------------------------------------------------------


def enemy_state(blueprint):
    defaults = unreal.get_default_object(blueprint.generated_class())
    mesh = defaults.get_editor_property("mesh")
    combat = defaults.get_editor_property("combat")
    warning = defaults.get_editor_property("attack_warning")
    state = combat_reaction_state(combat)
    state.update(
        {
            "mesh": fase2.path_of(mesh.get_editor_property("skeletal_mesh_asset")),
            "animation_mode": str(mesh.get_editor_property("animation_mode")),
            "anim_class": fase2.path_of(mesh.get_editor_property("anim_class")),
            "mesh_location": tuple(r(getattr(mesh.get_editor_property("relative_location"), axis)) for axis in ("x", "y", "z")),
            "mesh_rotation": tuple(r(getattr(mesh.get_editor_property("relative_rotation"), axis)) for axis in ("pitch", "yaw", "roll")),
            "materials": [fase2.path_of(material) for material in mesh.get_editor_property("override_materials")],
            "moveset": fase2.path_of(combat.get_editor_property("moveset")),
            "widget_class": fase2.path_of(warning.get_editor_property("widget_class")),
        }
    )
    return state


def setup_enemy_blueprint(moveset, hit_reactions, defeats, materials, warning_widget):
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.RREnemyCharacter)
    blueprint, created = fase2.ensure_asset(ENEMY_BLUEPRINT_DIR, ENEMY_BLUEPRINT_NAME, unreal.Blueprint, factory)
    parent = asset_library.find_asset_data(blueprint.get_path_name()).get_tag_value("ParentClass")
    if not created and "RREnemyCharacter" not in str(parent):
        raise RuntimeError(f"{blueprint.get_path_name()} erft van {parent}, niet van RREnemyCharacter")

    # De mesh staat zoals bij de speler: de voeten op de onderkant van de capsule, kijkend langs +X.
    player_mesh = unreal.get_default_object(fase2.load(PLAYER_BLUEPRINT).generated_class()).get_editor_property("mesh")
    location = player_mesh.get_editor_property("relative_location")
    rotation = player_mesh.get_editor_property("relative_rotation")
    anim_class = fase2.load(ENEMY_ANIM_BLUEPRINT).generated_class()
    desired = {
        "hit_reaction_montages": fase2.montage_map_state(hit_reactions),
        "defeat_montages": fase2.montage_map_state(defeats),
        "mesh": fase2.load(ENEMY_MESH).get_path_name(),
        "animation_mode": str(unreal.AnimationMode.ANIMATION_BLUEPRINT),
        "anim_class": anim_class.get_path_name(),
        "mesh_location": tuple(r(getattr(location, axis)) for axis in ("x", "y", "z")),
        "mesh_rotation": tuple(r(getattr(rotation, axis)) for axis in ("pitch", "yaw", "roll")),
        "materials": [fase2.path_of(material) for material in materials],
        "moveset": moveset.get_path_name(),
        "widget_class": warning_widget.generated_class().get_path_name(),
    }
    if fase2.report_difference(ENEMY_BLUEPRINT_NAME, enemy_state(blueprint), desired) or created:
        defaults = unreal.get_default_object(blueprint.generated_class())
        mesh = defaults.get_editor_property("mesh")
        mesh.set_editor_property("skeletal_mesh_asset", fase2.load(ENEMY_MESH))
        mesh.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
        mesh.set_editor_property("anim_class", anim_class)
        mesh.set_editor_property("relative_location", location)
        mesh.set_editor_property("relative_rotation", rotation)
        mesh.set_editor_property("override_materials", materials)
        combat = defaults.get_editor_property("combat")
        combat.set_editor_property("moveset", moveset)
        combat.set_editor_property("hit_reaction_montages", hit_reactions)
        combat.set_editor_property("defeat_montages", defeats)
        defaults.get_editor_property("attack_warning").set_editor_property("widget_class", warning_widget.generated_class())
        fase2.compile_blueprint(blueprint)
        fase2.verify(ENEMY_BLUEPRINT_NAME, enemy_state(blueprint), desired)
        fase2.save(blueprint)
    else:
        fase2.ensure_compiled(blueprint)
    return blueprint


# --- 8. Het level ---------------------------------------------------------------------------------------------------


def ground_under(label, location, boxes):
    """Hoogte van de grond onder een plek: de hoogste bovenkant daar. Stopt als er geen grond ligt of als er iets in de
    weg staat. Anders dan fase3.local_floor hoeft de grond niet op de hoogte van de PlayerStart te liggen: de vijanden
    staan beneden."""
    tops = [
        origin.z + extent.z
        for _, origin, extent in boxes
        if abs(location.x - origin.x) <= extent.x and abs(location.y - origin.y) <= extent.y
    ]
    if not tops:
        raise RuntimeError(f"Onder {label} ligt geen grond: pas ENEMIES aan")
    ground = max(tops)
    for name, origin, extent in boxes:
        near = abs(location.x - origin.x) <= extent.x + ENEMY_CLEARANCE and abs(location.y - origin.y) <= extent.y + ENEMY_CLEARANCE
        sticks_out = origin.z + extent.z > ground + ENEMY_STEP and origin.z - extent.z < ground + 180.0
        if near and sticks_out:
            raise RuntimeError(f"{name} staat in de weg van {label}: pas ENEMIES aan")
    return ground


def place_enemies(enemy_blueprint):
    world = fase3.open_level()
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    enemy_class = enemy_blueprint.generated_class()
    dummy_class = fase2.load(fase2.DUMMY_BLUEPRINT).generated_class()

    actors = actor_subsystem.get_all_level_actors()
    player_starts = [actor for actor in actors if isinstance(actor, unreal.PlayerStart)]
    if not player_starts:
        raise RuntimeError("Geen PlayerStart in het level")
    start = player_starts[0]
    dummies = [actor for actor in actors if actor.get_class() == dummy_class]
    existing = [actor for actor in actors if actor.get_class() == enemy_class]
    by_label = {actor.get_actor_label(): actor for actor in existing}
    unknown = sorted(set(by_label) - {label for label, _, _ in ENEMIES})
    if unknown:
        raise RuntimeError(f"Vijanden in {LEVEL} die dit script niet kent: {unknown}. Verwijder ze of zet ze in ENEMIES.")

    start_location = start.get_actor_location()
    half_height = unreal.get_default_object(enemy_class).get_editor_property("capsule_component").get_scaled_capsule_half_height()
    forward = start.get_actor_forward_vector()
    right = start.get_actor_right_vector()
    boxes = fase3.surroundings(actors, existing + dummies + player_starts, start_location)

    packages = []
    created_any = False
    placed = []
    for label, ahead, aside in ENEMIES:
        offset = forward * ahead + right * aside
        location = unreal.Vector(start_location.x + offset.x, start_location.y + offset.y, 0.0)
        location.z = ground_under(label, location, boxes) + half_height
        # Ver genoeg van de start en van elke pop.
        for other_label, other in [("de PlayerStart", start_location)] + [(dummy.get_actor_label(), dummy.get_actor_location()) for dummy in dummies]:
            gap = math.hypot(location.x - other.x, location.y - other.y)
            if gap < MIN_DISTANCE:
                raise RuntimeError(f"{label} staat op {gap:.0f} cm van {other_label}, dichter dan {MIN_DISTANCE:.0f} cm: pas ENEMIES aan")
        # De vijand kijkt naar de start, zonder omhoog te kijken naar het verhoog.
        rotation = unreal.MathLibrary.find_look_at_rotation(location, unreal.Vector(start_location.x, start_location.y, location.z))
        placed.append((label, [round(location.x, 1), round(location.y, 1), round(location.z, 1)]))

        enemy = by_label.get(label)
        if enemy is not None and enemy.get_actor_location().is_near_equal(location, 0.1) and enemy.get_actor_rotation().is_near_equal(rotation, 0.1):
            unreal.log(f"Klopt al: {label} op {location}")
            continue
        if not fase2.report_change(label, f"{'verplaatsen' if enemy else 'plaatsen'} naar {location}"):
            continue
        if enemy is None:
            enemy = actor_subsystem.spawn_actor_from_class(enemy_class, location, rotation)
            if enemy is None:
                raise RuntimeError(f"Kon {label} niet plaatsen")
            enemy.set_actor_label(label)
            created_any = True
        else:
            enemy.modify()
        enemy.set_actor_location_and_rotation(location, rotation, False, False)
        if not enemy.get_actor_location().is_near_equal(location, 0.1):
            raise RuntimeError(f"{label} staat na het plaatsen niet op {location}")
        packages.append(enemy.get_outermost())
    report["enemies"] = placed

    if not packages:
        return
    # Alleen wat dit script aanraakt: de vijanden (een bestand per actor) en, als een nieuwe vijand het vuil maakte, het
    # level zelf. Het level bewaart elke actor in een eigen bestand, dus meestal blijft het levelpakket ongewijzigd.
    dirty_maps = [package.get_name() for package in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    if created_any and world.get_outermost().get_name() in dirty_maps:
        packages.append(world.get_outermost())
    fase2.ensure_not_playing()
    for package in packages:
        fase3.make_writable(package.get_name())
    if not unreal.EditorLoadingAndSavingUtils.save_packages(packages, True):
        raise RuntimeError("De vijanden konden niet bewaard worden")
    fase2.saved_packages.extend(package.get_name() for package in packages)


# --- Alles ----------------------------------------------------------------------------------------------------------


def main(dry_run=False):
    fase2.ensure_not_playing()
    fase2.saved_packages.clear()
    fase2.dry_run_state["enabled"] = dry_run
    fase2.dry_run_state["differences"] = []
    report.clear()

    try:
        counter_action = setup_input()
        counter_montage = setup_counter_montage()
        hit_reactions, defeats = reaction_montages()
        setup_player(counter_action, counter_montage, hit_reactions, defeats)
        moveset = setup_enemy_moveset()
        materials = setup_enemy_materials()
        warning_widget = setup_warning_widget()
        enemy_blueprint = setup_enemy_blueprint(moveset, hit_reactions, defeats, materials, warning_widget)
        place_enemies(enemy_blueprint)
    except fase2.DryRunStop as missing:
        unreal.log_warning(f"Proefrun gestopt: {missing} ontbreekt, en wat volgt hangt ervan af")

    dirty = [package.get_name() for package in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    dirty += [package.get_name() for package in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    if dirty:
        unreal.log_warning(f"Nog vuil na de run (niet bewaard): {dirty}")
    report["dry_run"] = dry_run
    report["differences"] = list(fase2.dry_run_state["differences"])
    report["saved"] = list(fase2.saved_packages)
    report["dirty"] = dirty
    if dry_run:
        unreal.log(f"Proefrun: {len(report['differences'])} verschil(len), niets gewijzigd")
    elif fase2.saved_packages:
        unreal.log(f"Assets van fase 4 staan klaar. Bewaard: {fase2.saved_packages}")
    else:
        unreal.log("Assets van fase 4 staan klaar. Alles klopte al: niets gewijzigd, niets bewaard")
    return report


def write_report(path, content):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(content, handle, ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    _report_path = os.environ.get("RR_FASE4_REPORT")
    try:
        _result = main(dry_run=os.environ.get("RR_FASE4_DRY_RUN") == "1")
    except Exception as error:
        if _report_path:
            import traceback

            write_report(_report_path, {"fout": str(error), "traceback": traceback.format_exc(), "report": report, "saved": list(fase2.saved_packages)})
        raise
    if _report_path:
        write_report(_report_path, _result)
