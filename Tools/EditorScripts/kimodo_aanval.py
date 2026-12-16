"""Genereert de aanval AS_Attack_Kimodo_01 met Guided Animation (Kimodo, UE 5.9), meet ze en bewaart ze als ze de eisen
haalt. Taak 3 van docs/specs/kimodo-proef.md.

Er zijn twee benoemde recepten (RECIPES); SAVED_RECIPE zegt welk de bewaarde animatie maakt. Een recept bevat de
beschrijving, de seed, de duur, de kwaliteit, wat Kimodo stuurt en hoe het bereik gekozen wordt. Het recept is de bron;
de animatie is het resultaat. Pas een aanval aan in dit script, niet in de editor.

  - "sleutels" (route A): Kimodo maakt ook de verplaatsing, gestuurd met target transforms en een eindeffector op de
    hand. Alles in de animatie komt van Kimodo, maar de sleutels halen de snelheid uit de stoot.
  - "natuurlijk" (route B, bewaard): Kimodo maakt alleen de stoot, ter plaatse en zonder sleutels. De verplaatsing van
    90 cm vooruit is NIET door Kimodo gegenereerd: het script vervangt de root-track van de export door een vloeiende
    curve (apply_root_motion). De voeten glijden daardoor over de grond tijdens de uitval. Dat is aanvaard, want de
    voet-IK staat tijdens een aanval uit (curve DisableFootIK) en Motion Warping rekt de afstand in het spel toch al uit
    of in.

Draai het via de Python-tool van Unreal MCP (top-level await):

    ns = {"__name__": "kimodo_aanval"}
    exec(open(r"<repo>/Tools/EditorScripts/kimodo_aanval.py", encoding="utf-8").read(), ns)
    report = await ns["main"](dry_run=True)        # proefrun: genereert en meet, bewaart niets
    report = await ns["main"]()                    # gewone run: bewaart AS_Attack_Kimodo_01 als ze verschilt
    report = await ns["main"](search=True)         # zoeken op de search_quality van het recept, bewaart nooit
    report = await ns["main"](dry_run=True, route="natuurlijk")   # een ander recept dan SAVED_RECIPE proberen

Wat het doet:
  1. Een level sequence onder /Temp (nooit bewaard), met één personage op de mesh van BP_ThirdPersonCharacter, Kimodo
     als generator, zonder spline en zonder Control Rig, bewegingsbron GeneratedAnimation. De naam van de sequence
     bevat een vingerafdruk van het recept: een tweede run met hetzelfde recept hergebruikt de generatie (of wacht op
     een generatie die nog loopt) in plaats van opnieuw te genereren.
  2. Route A: de sleutels uit het recept, target transforms die de root vooruit sturen (een beschrijving kent geen
     afstanden; zonder die sleutels bleef de stoot ter plaatse) en één eindeffector op de slaande hand in de frame van
     de slag. Route B: geen sleutels.
  3. Genereren, en wachten tot GENERATION_WAIT_SECONDS. Loopt de generatie langer, dan stopt het script met een
     melding; een tweede aanroep met hetzelfde recept pikt ze weer op.
  4. De slag in de data zoeken (de hand met de grootste snelheid vooruit, zoals in fase 2) en het bereik kiezen: van
     net voor de aanzet tot na het terugkeren. Exporteren naar een kandidaat onder /Temp. Route B: daarna de root-track
     van de kandidaat vervangen door de verplaatsing van het script.
  5. De eisen uit de spec meten op de kandidaat, met de meetfuncties van fase2_assets.py (find_root_motion_end,
     measure_first_hit, measurements), zodat taak 4 dezelfde getallen vindt. Ook de regels die RealMovesetIsComplete
     oplegt: root motion aan, minstens MIN_WARP_TRAVEL cm in het warp-venster, en een combovenster dat pas opent als
     het warp-venster eindigt. Haalt de kandidaat een eis niet, dan stopt het script en bewaart het niets.
  6. Bewaren: alleen /Game/Combat/Animations/AS_Attack_Kimodo_01, en alleen als het verschilt van wat er staat. De
     editor liep in UE 5.9 vast bij het opnieuw bewaren van ongewijzigde pakketten (findings.md). Daarna nalezen dat
     het pakket naar niets van /Kimodo, /AnimGenOffline of /Temp verwijst. Die laatste controle kan pas na het
     bewaren (de asset registry kent de verwijzingen eerder niet): faalt ze, dan staat het bestand al op schijf en
     meldt het script dat; zet het dan terug met git.

De montage, haar vensters en DA_Moveset_Unarmed zijn taak 4 (fase2_assets.py). Dit script meldt wel een voorstel voor
het warp-venster, het raakvenster en het combovenster, berekend zoals fase2_assets.py ze zou zetten.
"""

import hashlib
import json
import math
import os

import unreal

import animgenoffline_agent

# --- De recepten ----------------------------------------------------------------------------------------------------

# Het recept dat de bewaarde AS_Attack_Kimodo_01 maakt. main() zonder recept gebruikt dit. Beide routes halen elke
# eis; "natuurlijk" won op de stoot zelf (hand 440 tegen 178 cm/s vooruit, reik 83 tegen 52 cm voor de root).
SAVED_RECIPE = "natuurlijk"

# Route A, "sleutels": Kimodo maakt ook de verplaatsing. Met alleen een beschrijving bleef de stoot ter plaatse (3 tot
# 4 cm root motion), en met "walks forward" werd de stoot slap en dreef het personage opzij. Een target transform zegt
# waar de root op een frame moet staan; de effector op de hand zegt waar de vuist is op het moment van de slag. Nadeel:
# de sleutels halen de snelheid uit de stoot (de hand gaat hoogstens 178 cm/s vooruit, tegen 1341 bij MM_Attack_02). De
# pogingen staan in het verslag van taak 3 (docs/specs/kimodo-proef.md).
RECIPE_KEYS = {
    "route": "sleutels",
    "asset_name": "AS_Attack_Kimodo_01",
    "search_quality": "Low",
    "text": "A person steps forward and throws a straight punch with the left hand.",
    "seed": 777,
    "duration_seconds": 3.0,
    "frames_per_second": 30.0,
    "quality": "High",
    # Target transforms in GeneratedAnimation, langs de beginrichting: in frame 0 in de oorsprong, in arrive_frame
    # travel_cm vooruit, en daarna hold_frames frames lang een sleutel per frame op dezelfde plek. Met RootMargin 0
    # (QUALITY_PROPERTIES) pint de nabewerking de root exact op elke sleutel. Waarom: de root van Kimodo is de
    # grondprojectie van het bekken en wiegt altijd een paar tiende millimeter per frame. Zonder die sleutels valt hij
    # nooit stil binnen de 0,1 cm van find_root_motion_end, en loopt het warp-venster tot het einde van de clip.
    "arrive_frame": 16,
    "travel_cm": 90.0,
    "hold_frames": 13,
    # De slag: eindeffector op de hand in de frame van de aankomst. De arm (bovenarm, onderarm) wordt vooruit gericht
    # en de hand daarna verschoven in de ruimte van het personage (vooruit, rechts, omhoog), naar de middellijn toe.
    # Verder vooruit kan niet: de gestrekte arm is 53 cm lang en de tool weigert een hand buiten bereik.
    # None laat de effector weg. Gemeten op zoekkwaliteit: dan stoot de hand sneller (273 tegen 136 cm/s) en dieper,
    # maar zakt het bekken aan het einde naar 80 cm, meer dan 10 cm onder MM_Idle.
    "strike": {
        "frame": 16,
        "effector": "LEFT_HAND",
        "arm_bones": ["upperarm_l", "lowerarm_l"],
        "hand_offset": (-3.0, 8.0, 0.0),
    },
    # Het bereik: lead_seconds voor de aanzet tot tail_seconds na het terugkeren van de hand (zie choose_range).
    "range": {"lead_seconds": 0.1, "tail_seconds": 0.3, "still_speed": 15.0, "return_cm": 10.0},
}

# Route B, "natuurlijk": Kimodo maakt de stoot ter plaatse, zonder sleutels, zoals het model ze wil. De verplaatsing
# vooruit maakt dit script daarna zelf (apply_root_motion): Kimodo genereert ze NIET. Het script vervangt de root-track
# van de export door een vloeiende curve van root_motion.distance_cm langs +Y (de as van MM_Attack_02), die in de eerste
# frame vertrekt, aankomt in de frame waarin de hand het snelst vooruit gaat (min arrive_frames_before_fastest) en
# daarna exact stilstaat. De schommeling van de root van Kimodo (enkele cm) verdwijnt daarmee; alle andere botten
# blijven zoals Kimodo ze gaf. Gevolg: de voeten glijden tijdens de uitval over de grond, want de benen weten niets van
# de verplaatsing. Dat is aanvaard: de voet-IK staat tijdens een aanval uit (curve DisableFootIK) en Motion Warping rekt
# de afstand in het spel toch al uit of in.
RECIPE_NATURAL = {
    "route": "natuurlijk",
    "asset_name": "AS_Attack_Kimodo_01",
    "search_quality": "LowCfg",
    # Gekozen uit vier zinnen op zoekkwaliteit, op de snelste hand en de verste reik (zie het verslag van taak 3).
    "text": "A person punches hard with the left fist.",
    "seed": 777,
    "duration_seconds": 3.0,
    "frames_per_second": 30.0,
    "quality": "High",
    "strike": None,
    "root_motion": {"distance_cm": 90.0, "arrive_frames_before_fastest": 0},
    # Een langere aanloop dan bij route A: de root vertrekt in de eerste frame, dus de aanloop is de tijd voor de
    # verplaatsing (met 0,1 s waren het 90 cm in 0,23 s; MM_Attack_02 doet 90 cm in 0,5 s).
    "range": {"lead_seconds": 0.3, "tail_seconds": 0.3, "still_speed": 15.0, "return_cm": 10.0},
}

RECIPES = {"sleutels": RECIPE_KEYS, "natuurlijk": RECIPE_NATURAL}
RECIPE = RECIPES[SAVED_RECIPE]

# De kwaliteiten als eigen waarden (QualityMode Override). Een zoekrun (main(search=True)) gebruikt de search_quality
# van het recept en bewaart nooit.
#   High: de preset High met RootMargin 0 (pint de root exact op de sleutels van route A).
#   Low: 20 stappen zonder guidance, met nabewerking. Zonder nabewerking worden sleutels maar benaderd (de preset Low
#     miste de target transforms van route A met 16 cm) en zegt een zoekrun niets over het eindresultaat.
#   LowCfg: 20 stappen met guidance, voor route B: zonder sleutels stuurt alleen de tekst, en die weegt pas met guidance.
QUALITY_PROPERTIES = {
    "High": {"DiffusionSteps": 100, "bPostProcessing": True, "RootMargin": 0.0, "bEnableCfg": True, "CfgTextWeight": 2.0, "CfgConstraintWeight": 2.0},
    "Low": {"DiffusionSteps": 20, "bPostProcessing": True, "RootMargin": 0.0, "bEnableCfg": False},
    "LowCfg": {"DiffusionSteps": 20, "bPostProcessing": True, "RootMargin": 0.0, "bEnableCfg": True, "CfgTextWeight": 2.0, "CfgConstraintWeight": 2.0},
}

SKELETAL_MESH_SOURCE = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
POSE_GENERATOR = "/Script/Kimodo.KimodoPoseGenerator"
TEMP_DIR = "/Temp/RRKimodoAanval"
OUTPUT_DIR = "/Game/Combat/Animations"
# Langer dan ongeveer 120 s per aanroep breekt de MCP-client af.
GENERATION_WAIT_SECONDS = 90.0

# --- De eisen (docs/specs/kimodo-proef.md, "Een gegenereerde animatie wordt pas een aanval als ze dit haalt") -------

MIN_WARP_FORWARD = 45.0  # cm: de helft van de 90 cm van MM_Attack_02 in zijn warp-venster
MAX_SIDE_RATIO = 0.2  # zijwaarts hoogstens een vijfde van de afstand vooruit
MIN_WARP_TRAVEL = 35.0  # cm: RealMovesetIsComplete, één capsulestraal van het personage
MIN_LENGTH = 0.8  # s
MAX_LENGTH = 1.6  # s
MAX_PELVIS_OFFSET = 10.0  # cm van de bekkenhoogte in MM_Idle, in de eerste en de laatste frame
FORBIDDEN_PREFIXES = ("/Kimodo", "/AnimGenOffline", "/Temp", "/Script/Kimodo", "/Script/AnimGenOffline")

# Voorstel voor het raakvenster: één hand, straal zoals AM_Attack_02.
HIT_RADIUS = 20.0
# Het raakvenster opent zoveel (s) voor de hand op haar snelst vooruit gaat.
HIT_WINDOW_LEAD = 0.1
# Tijden in het voorstel worden afgerond op dit raster (s).
WINDOW_GRID = 0.01

# Vergelijken met wat er al staat. Dezelfde seed en invoer geven bijna, niet exact, dezelfde animatie (de gids mat
# 0,6 cm verschil in de afstand van een wandeling). Een nieuwe generatie binnen deze speling bewaart dus niet opnieuw;
# dan meet het script het bestaande asset zelf.
POSE_TOLERANCE_CM = 1.0
POSE_TOLERANCE_DEGREES = 1.0

scripting = unreal.get_editor_subsystem(unreal.AnimGenOfflineScriptingSubsystem)
anim_library = unreal.AnimationLibrary
asset_library = unreal.EditorAssetLibrary


def load_fase2():
    """De meetfuncties en maten van fase2_assets.py, ongewijzigd."""
    path = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "EditorScripts", "fase2_assets.py")
    namespace = {"__name__": "fase2_assets"}
    with open(path, encoding="utf-8") as source:
        exec(source.read(), namespace)
    return namespace


fase2 = load_fase2()


class GenerationPending(Exception):
    """De generatie loopt nog. Roep main opnieuw aan met hetzelfde recept: ze wordt dan opgepikt."""


class RequirementsNotMet(Exception):
    """De kandidaat haalt een eis niet. Er is niets bewaard."""


# --- Generatie ------------------------------------------------------------------------------------------------------


def fingerprint(recipe, quality):
    """Vingerafdruk van alles wat de generatie bepaalt: niet het bereik, de naam van het asset, de route, de
    zoekkwaliteit of de root motion die het script achteraf toevoegt."""
    skip = ("range", "asset_name", "route", "search_quality", "root_motion")
    generation = {key: value for key, value in recipe.items() if key not in skip}
    text = json.dumps({"recipe": generation, "quality": quality, "properties": QUALITY_PROPERTIES[quality]}, sort_keys=True)
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def generator_properties(recipe, quality):
    properties = {"QualityMode": "Override", "RandomSeed": recipe["seed"], "NumVariations": 1}
    properties.update(QUALITY_PROPERTIES[quality])
    return properties


def travel_keys(recipe):
    """(frame, cm vooruit) voor elke target transform. Route B heeft er geen."""
    if "arrive_frame" not in recipe:
        return []
    arrive, cm = recipe["arrive_frame"], recipe["travel_cm"]
    return [(0, 0.0)] + [(frame, cm) for frame in range(arrive, arrive + recipe["hold_frames"] + 1)]


def same_value(current, wanted):
    if isinstance(wanted, bool) or isinstance(current, bool):
        return str(current).lower() == str(wanted).lower()
    if isinstance(wanted, (int, float)):
        try:
            return abs(float(current) - float(wanted)) < 1e-6
        except (TypeError, ValueError):
            return False
    return str(current) == str(wanted)


def character_mesh():
    blueprint = fase2["load"](SKELETAL_MESH_SOURCE)
    mesh = unreal.get_default_object(blueprint.generated_class()).get_editor_property("mesh")
    asset = mesh.get_editor_property("skeletal_mesh_asset")
    if asset is None:
        raise RuntimeError(f"{SKELETAL_MESH_SOURCE} heeft geen skeletal mesh")
    return asset


def facing(section):
    """Beginrichting van het personage (wereld-yaw in graden) en de eenheidsvector vooruit."""
    axis = json.loads(scripting.describe_section(section))["pose_generator"]["facing_axis"]
    yaw = math.degrees(math.atan2(axis["y"], axis["x"]))
    return yaw, (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))


def section_matches(section, recipe, quality):
    """Staat de sectie zoals het recept het vraagt? Dan mag haar generatie hergebruikt worden."""
    description = json.loads(scripting.describe_section(section))
    properties = json.loads(scripting.get_pose_generator_properties(section, False))["properties"]
    targets = json.loads(scripting.get_targets(section))
    wanted = generator_properties(recipe, quality)
    # get_anim_description geeft JSON met de tekst en eventuele sleutels.
    anim_description = json.loads(scripting.get_anim_description(section))
    return (
        anim_description.get("text") == recipe["text"]
        and not anim_description.get("keys")
        and all(same_value(properties.get(name), value) for name, value in wanted.items())
        and [key["frame"] for key in targets["transform_keyframes"]] == [frame for frame, _ in travel_keys(recipe)]
        and [key["frame"] for key in targets["pose_keyframes"]] == ([recipe["strike"]["frame"]] if recipe.get("strike") else [])
        and description.get("movement_source") in ("GeneratedAnimation", "GENERATED_ANIMATION", None)
    )


async def build_section(sequence_path, recipe, quality):
    """Een nieuw personage met het recept, nog niet gegenereerd."""
    report = await animgenoffline_agent.create_animation(
        sequence_path,
        skeletal_mesh=character_mesh(),
        duration_seconds=recipe["duration_seconds"],
        frames_per_second=recipe["frames_per_second"],
        pose_generator_class_path=POSE_GENERATOR,
        movement_source="GeneratedAnimation",
        generator_properties_json=json.dumps(generator_properties(recipe, quality)),
        texts=[recipe["text"]],
        setup_control_rig=False,
        generate=False,
    )
    section = report["section"]
    if report["movement_source"] not in ("GeneratedAnimation", "GENERATED_ANIMATION"):
        raise RuntimeError(f"Bewegingsbron is {report['movement_source']}, niet GeneratedAnimation")
    if report.get("path"):
        raise RuntimeError("Het personage kreeg een pad; dat hoort niet bij een aanval")

    yaw, forward = facing(section)
    keys = travel_keys(recipe)
    if keys:
        frames = [frame for frame, _ in keys]
        locations = [unreal.Vector(forward[0] * cm, forward[1] * cm, 0.0) for _, cm in keys]
        scripting.add_target_location_keys(section, frames, locations, [yaw] * len(frames))

    # De eindeffector: de sleutel bewaart de referentiepose van de mesh in de oorsprong. Zet ze op de plek van de
    # target transform in die frame (de effector stuurt ook de root van zijn frame), richt de arm vooruit en schuif de
    # hand naar de middellijn.
    strike = recipe.get("strike")
    if not strike:
        return section
    travel = dict(travel_keys(recipe)).get(strike["frame"])
    if travel is None:
        raise RuntimeError("De frame van de slag moet ook een target transform hebben")
    space = unreal.AnimGenOfflineTargetSpace.CHARACTER
    scripting.add_effector_target_keys(section, [getattr(unreal.AnimGenOfflineEffector, strike["effector"])], [strike["frame"]])
    scripting.offset_target_pose_bones(section, strike["frame"], ["root"], [], [unreal.Vector(travel, 0.0, 0.0)], [], space)
    aimed = json.loads(
        scripting.aim_target_pose_bones(
            section, strike["frame"], strike["arm_bones"], [unreal.Vector(1.0, 0.0, 0.0)] * len(strike["arm_bones"]), [], space
        )
    )
    if aimed.get("direction_warnings"):
        raise RuntimeError(f"Richten van de arm gaf waarschuwingen: {aimed['direction_warnings']}")
    hand = json.loads(scripting.get_targets(section))["effector_chains"][strike_effector_name(strike)][-1]
    scripting.offset_target_pose_bones(section, strike["frame"], [hand], [], [unreal.Vector(*strike["hand_offset"])], [], space)
    return section


def strike_effector_name(strike):
    return {"LEFT_HAND": "LeftHand", "RIGHT_HAND": "RightHand"}[strike["effector"]]


async def generated_section(recipe, quality):
    """De sectie met de generatie van dit recept: hergebruikt, opgepikt of nieuw. Geeft (sectie, verslag)."""
    sequence_path = f"{TEMP_DIR}/LS_{fingerprint(recipe, quality)}"
    sequence = scripting.open_or_create_level_sequence(sequence_path)
    sections = list(scripting.get_generated_animation_sections(sequence))
    if len(sections) == 1 and section_matches(sections[0], recipe, quality):
        section = sections[0]
        unreal.log(f"Hergebruik de sectie in {sequence_path}")
    else:
        for old in sections:
            scripting.remove_character(old)
        section = await build_section(sequence_path, recipe, quality)

    # Zonder force: een sectie die al gegenereerd is met deze invoer geeft up_to_date, een lopende generatie wordt
    # opgepikt.
    report = await animgenoffline_agent.generate([section], force=False, max_wait_seconds=GENERATION_WAIT_SECONDS)
    entry = report["sections"][0]
    if not report["completed"]:
        raise GenerationPending(
            f"De generatie loopt nog ({entry['status']}, {entry.get('stage')}). Roep main opnieuw aan met hetzelfde recept."
        )
    if entry["status"] not in ("generated", "up_to_date") or not entry["has_animation"]:
        raise RuntimeError(f"Generatie mislukt: {entry['status']}: {entry.get('error')}")
    warnings = json.loads(scripting.get_generation_status(section)).get("warnings") or []
    errors = json.loads(scripting.get_target_errors(section))
    generation = {
        "sequence": sequence_path,
        "status": entry["status"],
        "seconds": round(float(entry.get("seconds") or report.get("seconds") or 0.0), 1),
        "warnings": [warning["code"] for warning in warnings],
        "motion_warnings": [warning["code"] for warning in (entry.get("motion_warnings") or [])],
        "max_transform_error_cm": round(errors.get("max_transform_position_error") or 0.0, 1),
        "max_effector_error_cm": round(errors.get("max_effector_position_error") or 0.0, 1),
        "generator_facts": entry.get("generator_facts"),
    }
    return section, generation


# --- De slag in de data en het bereik -------------------------------------------------------------------------------


def choose_range(section, recipe):
    """Zoekt de slag en kiest het bereik in frames van de sectie.

    De slaande hand is de hand met de grootste snelheid vooruit tegenover de root (zoals in fase 2). De slag valt op
    haar verste punt vooruit na dat moment. De aanzet is de laatste frame voor de slag waarin root en hand stilstaan
    (snelheid onder still_speed); het bereik begint lead_seconds daarvoor. Het einde is de eerste frame na de slag
    waarin de hand terug is (binnen return_cm van haar plaats bij de aanzet) en de root stilstaat, plus tail_seconds,
    maar niet voorbij de laatste houdsleutel."""
    settings = recipe["range"]
    _, forward = facing(section)
    data = json.loads(scripting.get_generated_bone_transforms(section, [], ["hand_l", "hand_r", "pelvis"], True))
    frames = data["frames"]
    rate = float(data["frame_rate"])
    if abs(rate - recipe["frames_per_second"]) > 1e-3:
        raise RuntimeError(f"De animatie staat op {rate} fps, niet op {recipe['frames_per_second']}")

    def along(vector):
        return vector["x"] * forward[0] + vector["y"] * forward[1]

    roots = [along(frame["root"]["location"]) for frame in frames]
    root_speed = [frame["speed"] for frame in frames]
    reach = {
        hand: [along(frame["bones"][hand]["location"]) - root for frame, root in zip(frames, roots)] for hand in ("hand_l", "hand_r")
    }

    def speeds(values):
        return [
            (values[min(i + 1, len(values) - 1)] - values[max(i - 1, 0)]) * rate / (min(i + 1, len(values) - 1) - max(i - 1, 0))
            for i in range(len(values))
        ]

    hand_speed = {hand: speeds(values) for hand, values in reach.items()}
    hand = max(hand_speed, key=lambda name: max(hand_speed[name]))
    fastest = max(range(len(frames)), key=lambda i: hand_speed[hand][i])
    strike = fastest
    while strike + 1 < len(frames) and reach[hand][strike + 1] > reach[hand][strike]:
        strike += 1

    onset = fastest
    while onset > 0 and (root_speed[onset] >= settings["still_speed"] or abs(hand_speed[hand][onset]) >= settings["still_speed"]):
        onset -= 1
    lead = int(round(settings["lead_seconds"] * rate))
    start = max(0, onset - lead)

    back = strike
    while back + 1 < len(frames) and not (
        abs(reach[hand][back] - reach[hand][onset]) <= settings["return_cm"] and root_speed[back] < settings["still_speed"]
    ):
        back += 1
    tail = int(round(settings["tail_seconds"] * rate))
    # Niet voorbij de laatste houdsleutel (route A): daarna staat de root niet meer vast.
    keys = travel_keys(recipe)
    last_hold = keys[-1][0] if keys else len(frames) - 1
    end = min(len(frames) - 1, back + tail, last_hold)
    # Te kort: rek het einde op tot de minimale lengte.
    while (end - start) / rate < MIN_LENGTH and end + 1 < len(frames):
        end += 1

    to_frame = lambda i: int(round(frames[i]["frame"]))
    return {
        "hand": hand,
        "start_frame": to_frame(start),
        "end_frame": to_frame(end),
        "onset_frame": to_frame(onset),
        "fastest_frame": to_frame(fastest),
        "strike_frame": to_frame(strike),
        "returned_frame": to_frame(back),
        "strike_reach_cm": round(reach[hand][strike], 1),
        "peak_hand_speed": round(hand_speed[hand][fastest], 1),
        # Hoeveel de root van Kimodo zelf vooruit gaat in het bereik. Bij route B vervangt het script die beweging.
        "kimodo_root_forward_cm": round(roots[end] - roots[start], 1),
        "frame_rate": rate,
    }


# --- Meten ----------------------------------------------------------------------------------------------------------


def evaluation_options():
    options = unreal.AnimPoseEvaluationOptions()
    options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
    options.set_editor_property("extract_root_motion", False)
    return options


def bone_height(animation, bone, time):
    pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(animation, time, evaluation_options())
    return unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation.z


def idle_pelvis_height():
    idle = fase2["load"](fase2["IDLE_ANIMATION"])
    length = anim_library.get_sequence_length(idle)
    samples = [bone_height(idle, "pelvis", length * i / 20.0) for i in range(21)]
    return sum(samples) / len(samples)


def round_up(value, grid=WINDOW_GRID):
    return math.ceil(value / grid - 1e-6) * grid


def round_down(value, grid=WINDOW_GRID):
    return math.floor(value / grid + 1e-6) * grid


def first_hits(animation, window, warp_end, sizes):
    tracks = {}
    hits = {}
    for distance in fase2["MEASURE_START_DISTANCES"] + [sizes["max_warp"]]:
        hits[distance] = fase2["measure_first_hit"](animation, [window], warp_end, distance, sizes, tracks)
    return hits


def apply_root_motion(animation, recipe, picked):
    """Route B: vervangt de root-track van de export door een vloeiende verplaatsing vooruit (zie RECIPE_NATURAL).

    De curve is smoothstep (3u² - 2u³): snelheid nul in de eerste frame en bij de aankomst, daarna exact stil. De
    aankomst valt in de frame waarin de hand het snelst vooruit gaat, min arrive_frames_before_fastest. De rotatie van
    de root blijft die van de eerste frame (de root van Kimodo blijft in de wereld uitgelijnd); de schaal is 1. Alleen
    de root verandert: de andere botten staan relatief tot hun ouder en blijven wat Kimodo gaf."""
    settings = recipe["root_motion"]
    model = animation.get_editor_property("data_model_interface")
    keys = model.get_number_of_keys()
    arrive = picked["fastest_frame"] - picked["start_frame"] - settings["arrive_frames_before_fastest"]
    if not 2 <= arrive < keys:
        raise RuntimeError(f"Aankomst van de root in frame {arrive} van {keys} kan niet")
    first = unreal.AnimPoseExtensions.get_anim_pose_at_time(animation, 0.0, evaluation_options())
    rotation = unreal.AnimPoseExtensions.get_bone_pose(first, "root", unreal.AnimPoseSpaces.LOCAL).rotation
    positions = []
    for key in range(keys):
        u = min(1.0, key / arrive)
        positions.append(unreal.Vector(0.0, settings["distance_cm"] * u * u * (3.0 - 2.0 * u), 0.0))
    controller = animation.get_editor_property("controller")
    if not controller.set_bone_track_keys("root", positions, [rotation] * keys, [unreal.Vector(1.0, 1.0, 1.0)] * keys, False):
        raise RuntimeError(f"Kon de root-track van {animation.get_path_name()} niet schrijven")
    return {"arrive_frame": arrive, "arrive_s": round(arrive / picked["frame_rate"], 3), "root_rotation": str(rotation.rotator())}


def hand_stats(animation, bone):
    """De slaande hand tegenover de root, per frame van het asset: snelste beweging vooruit (cm/s, voorwaartse
    differentie) en verste reik vooruit (cm), met hun tijdstip. Vooruit is +Y, zoals bij de mannequin."""
    frames = anim_library.get_num_frames(animation)
    length = anim_library.get_sequence_length(animation)
    options = evaluation_options()
    reach = []
    for index in range(frames + 1):
        time = min(length, length * index / max(frames, 1))
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(animation, time, options)
        hand = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation.y
        root = unreal.AnimPoseExtensions.get_bone_pose(pose, "root", unreal.AnimPoseSpaces.WORLD).translation.y
        reach.append((time, hand - root))
    speeds = [((reach[i + 1][1] - reach[i][1]) / (reach[i + 1][0] - reach[i][0]), reach[i][0]) for i in range(len(reach) - 1)]
    speed, speed_time = max(speeds)
    furthest, furthest_time = max((value, time) for time, value in reach)
    return {
        "hand_peak_speed_cm_s": round(speed, 1),
        "hand_peak_speed_at_s": round(speed_time, 3),
        "hand_reach_cm": round(furthest, 1),
        "hand_reach_at_s": round(furthest_time, 3),
    }


def root_settles(animation, tolerance):
    """Ter informatie, geen eis: het tijdstip waarna de root minder dan tolerance (cm) verder gaat. fase2_assets.py
    (find_root_motion_end) rekent met 0,1 cm; dit toont hoeveel een gegenereerde root daarna nog kruipt."""
    length = anim_library.get_sequence_length(animation)
    total = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, length).translation
    step = fase2["ROOT_MOTION_SAMPLE_STEP"]
    time = length
    while time > step:
        moved = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, time - step).translation
        if (moved - total).length() > tolerance:
            break
        time -= step
    return round(time, 3)


def measure(animation, picked, sizes):
    """Meet de kandidaat tegen de eisen. Geeft (metingen, voorstel voor de vensters, lijst van gemiste eisen)."""
    failures = []
    length = anim_library.get_sequence_length(animation)
    rate = picked["frame_rate"]
    warp_end = fase2["find_root_motion_end"](animation)
    warp = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, warp_end).translation
    whole = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, length).translation
    forward, side = warp.y, warp.x  # de mesh van de mannequin kijkt langs +Y, zoals MM_Attack_02
    idle = idle_pelvis_height()
    pelvis_first = bone_height(animation, "pelvis", 0.0)
    pelvis_last = bone_height(animation, "pelvis", length)
    strike_time = (picked["strike_frame"] - picked["start_frame"]) / rate
    fastest_time = (picked["fastest_frame"] - picked["start_frame"]) / rate

    measured = {
        "length_s": round(length, 3),
        "root_motion_enabled": animation.get_editor_property("enable_root_motion"),
        "root_still_from_s": round(warp_end, 3),
        "root_within_1cm_from_s": root_settles(animation, 1.0),
        "root_within_2cm_from_s": root_settles(animation, 2.0),
        "warp_forward_cm": round(forward, 1),
        "warp_side_cm": round(side, 1),
        "whole_root_motion_cm": [round(whole.x, 1), round(whole.y, 1), round(whole.z, 1)],
        "pelvis_idle_cm": round(idle, 1),
        "pelvis_first_cm": round(pelvis_first, 1),
        "pelvis_last_cm": round(pelvis_last, 1),
        "strike_hand": picked["hand"],
        "strike_time_s": round(strike_time, 3),
        "fastest_time_s": round(fastest_time, 3),
    }
    measured.update(hand_stats(animation, picked["hand"]))

    if not measured["root_motion_enabled"]:
        failures.append("root motion staat uit")
    if forward < MIN_WARP_FORWARD:
        failures.append(f"root vooruit in het warp-venster {forward:.1f} cm, eis minstens {MIN_WARP_FORWARD:.0f}")
    if forward < MIN_WARP_TRAVEL:
        failures.append(f"warp-venster legt {forward:.1f} cm af, RealMovesetIsComplete eist {MIN_WARP_TRAVEL:.0f}")
    if forward > 0 and abs(side) > MAX_SIDE_RATIO * forward:
        failures.append(f"zijwaarts {side:.1f} cm bij {forward:.1f} vooruit, eis hoogstens een vijfde")
    if not MIN_LENGTH - 1e-6 <= length <= MAX_LENGTH + 1e-6:
        failures.append(f"lengte {length:.3f} s, eis {MIN_LENGTH} tot {MAX_LENGTH}")
    for label, height in (("eerste", pelvis_first), ("laatste", pelvis_last)):
        if abs(height - idle) > MAX_PELVIS_OFFSET:
            failures.append(f"bekken in de {label} frame op {height:.1f} cm, MM_Idle {idle:.1f}, eis binnen {MAX_PELVIS_OFFSET:.0f}")

    # Vensters zoals fase2_assets.py ze zou zetten (setup_attack_montage), met het raakvenster uit deze meting.
    blend_out = min(fase2["MAX_ATTACK_BLEND_OUT"], max(0.0, length - warp_end - fase2["BLEND_OUT_MARGIN"]))
    blend_out_start = length - blend_out
    hit_start = max(0.0, round_down(fastest_time - HIT_WINDOW_LEAD))
    probe = (picked["hand"], hit_start, blend_out_start, HIT_RADIUS)
    probe_hits = first_hits(animation, probe, warp_end, sizes)
    missing = [distance for distance, hit in probe_hits.items() if hit is None]
    proposal = {"warp": (0.0, round(warp_end, 3)), "blend_out_s": round(blend_out, 3), "blend_out_start_s": round(blend_out_start, 3)}
    if missing:
        failures.append(f"{picked['hand']} raakt de pop niet vanaf {missing} cm (straal {HIT_RADIUS:.0f})")
        return measured, proposal, failures

    latest_hit = max(hit["time"] for hit in probe_hits.values())
    hit_end = round_up(max(latest_hit + fase2["HIT_MARGIN"], warp_end))
    window = (picked["hand"], hit_start, hit_end, HIT_RADIUS)
    hits = first_hits(animation, window, warp_end, sizes)
    proposal.update({"hit": window, "combo": (round(hit_end, 3), round(blend_out_start, 3))})
    measured["hits"] = {
        f"{distance:.0f}": (round(hit["time"], 3), round(hit["closest"], 1)) if hit else None for distance, hit in hits.items()
    }

    if hit_end > blend_out_start + 1e-6:
        failures.append(
            f"raakvenster moet tot {hit_end:.2f} s open blijven (treffer of warp-einde), maar het uitfaden begint op "
            f"{blend_out_start:.2f} s: geen plaats voor een combovenster na het warp-venster ({warp_end:.2f} s)"
        )
    elif hit_end >= blend_out_start - 1e-6:
        failures.append(f"combovenster zou leeg zijn ({hit_end:.2f} tot {blend_out_start:.2f} s)")
    for distance, hit in hits.items():
        if hit is None:
            failures.append(f"geen treffer vanaf {distance:.0f} cm met {window}")
            continue
        if hit["end"] - hit["time"] < fase2["HIT_MARGIN"] - 1e-6:
            failures.append(f"treffer vanaf {distance:.0f} cm op {hit['time']:.3f} s, minder dan HIT_MARGIN voor het einde")
        if hit["closest"] > hit["radius"] - fase2["REACH_MARGIN"] + 1e-6:
            failures.append(
                f"{hit['bone']} komt vanaf {distance:.0f} cm hoogstens {hit['closest']:.1f} cm van de capsule, eis "
                f"{hit['radius'] - fase2['REACH_MARGIN']:.0f}"
            )
    return measured, proposal, failures


def plugin_references_in_memory(animation):
    """Objecten in het pakket van de animatie met een klasse uit de plugins (bijvoorbeeld asset user data)."""
    found = []
    for data in animation.get_editor_property("asset_user_data") or []:
        if data is not None and data.get_class().get_path_name().startswith(FORBIDDEN_PREFIXES):
            found.append(data.get_class().get_path_name())
    return found


def package_dependencies(package_name):
    """De pakketten waarnaar het bewaarde pakket verwijst, volgens de asset registry. De registry werkt een pas
    bewaard pakket niet meteen bij, dus eerst het bestand synchroon laten scannen. Een lege lijst is een fout: een
    Anim Sequence verwijst minstens naar haar skelet."""
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    filename = os.path.join(content_dir, package_name[len("/Game/"):] + ".uasset").replace("\\", "/")
    registry.scan_files_synchronous([filename], True)
    options = unreal.AssetRegistryDependencyOptions(
        include_soft_package_references=True,
        include_hard_package_references=True,
        include_searchable_names=False,
        include_soft_management_references=False,
        include_hard_management_references=False,
    )
    dependencies = sorted(str(name) for name in (registry.get_dependencies(package_name, options) or []))
    if not dependencies:
        raise RuntimeError(f"De asset registry kent geen afhankelijkheden van {package_name}; nalezen kan zo niet")
    return dependencies


# --- Vergelijken en bewaren -----------------------------------------------------------------------------------------


def pose_table(animation):
    """Alle botten in elke frame, in de ruimte van de mesh, met de root motion in de pose."""
    options = evaluation_options()
    frames = anim_library.get_num_frames(animation)
    length = anim_library.get_sequence_length(animation)
    table = []
    for index in range(frames + 1):
        time = min(length, length * index / max(frames, 1))
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(animation, time, options)
        names = unreal.AnimPoseExtensions.get_bone_names(pose)
        table.append([(str(name), unreal.AnimPoseExtensions.get_bone_pose(pose, name, unreal.AnimPoseSpaces.WORLD)) for name in names])
    return table


def animation_differences(current, desired):
    """Lijst van verschillen tussen twee animaties; leeg als ze gelijk zijn."""
    differences = []
    for label, getter in (
        ("lengte", lambda a: round(anim_library.get_sequence_length(a), 4)),
        ("frames", lambda a: anim_library.get_num_frames(a)),
        ("skelet", lambda a: a.get_editor_property("skeleton").get_path_name()),
        ("root motion", lambda a: a.get_editor_property("enable_root_motion")),
    ):
        if getter(current) != getter(desired):
            differences.append(f"{label}: nu {getter(current)}, moet {getter(desired)}")
    if differences:
        return differences
    for index, (now, wanted) in enumerate(zip(pose_table(current), pose_table(desired))):
        if [name for name, _ in now] != [name for name, _ in wanted]:
            return [f"botten verschillen in frame {index}"]
        for (name, a), (_, b) in zip(now, wanted):
            moved = (a.translation - b.translation).length()
            turned = math.degrees(a.rotation.angular_distance(b.rotation))
            if moved > POSE_TOLERANCE_CM or turned > POSE_TOLERANCE_DEGREES:
                return [f"{name} in frame {index}: {moved:.3f} cm, {turned:.3f} graden"]
    return []


def export_range(section, picked, path, recipe):
    """Exporteert het bereik, zet root motion aan en voegt bij route B de verplaatsing toe."""
    result = json.loads(scripting.export_animation_range(section, picked["start_frame"], picked["end_frame"], path, False))
    animation = unreal.load_asset(result["asset"])
    if animation is None:
        raise RuntimeError(f"Export naar {path} gaf geen animatie")
    animation.set_editor_property("enable_root_motion", True)
    if recipe.get("root_motion"):
        result["root_motion_added"] = apply_root_motion(animation, recipe, picked)
    return animation, result


# --- Hoofdprogramma -------------------------------------------------------------------------------------------------


async def main(dry_run=False, search=False, recipe=None, route=None):
    """Genereert, meet en (zonder dry_run of search) bewaart. Geeft een verslag als dict. Stopt met
    RequirementsNotMet als een eis niet gehaald is; dan staat het verslag in de melding en is er niets bewaard.

    route: "sleutels" of "natuurlijk" (RECIPES); zonder route of recipe het recept van SAVED_RECIPE."""
    recipe = recipe or RECIPES[route or SAVED_RECIPE]
    quality = recipe["search_quality"] if search else recipe["quality"]
    fase2["ensure_not_playing"]()

    section, generation = await generated_section(recipe, quality)
    export_settings = json.loads(scripting.set_export_settings(section, json.dumps({"start_at_origin": True})))
    if not export_settings.get("start_at_origin"):
        raise RuntimeError("Start At Origin staat niet aan op de sectie")

    picked = choose_range(section, recipe)
    candidate_path = f"{TEMP_DIR}/{recipe['asset_name']}_{fingerprint(recipe, quality)}"
    candidate, exported = export_range(section, picked, candidate_path, recipe)
    sizes = fase2["measurements"]()
    measured, proposal, failures = measure(candidate, picked, sizes)
    in_memory = plugin_references_in_memory(candidate)
    if in_memory:
        failures.append(f"de animatie draagt objecten van de plugin: {in_memory}")

    report = {
        "recipe": {key: recipe.get(key) for key in ("route", "text", "seed", "duration_seconds", "arrive_frame", "travel_cm", "hold_frames", "strike", "root_motion")},
        "quality": quality,
        "generation": generation,
        "range": picked,
        "export": {
            key: exported.get(key) for key in ("start_frame", "last_frame", "num_frames", "duration_seconds", "rounded", "root_motion_added")
        },
        "measured": measured,
        "proposal": proposal,
        "failures": failures,
        "candidate": candidate.get_path_name(),
    }
    if failures:
        raise RequirementsNotMet(json.dumps(report, default=str, indent=1))

    target_path = f"{OUTPUT_DIR}/{recipe['asset_name']}"
    if search:
        report["result"] = "zoekrun: haalt de eisen, niets bewaard (maak het resultaat op de kwaliteit van het recept)"
        return report

    if asset_library.does_asset_exist(target_path):
        differences = animation_differences(fase2["load"](target_path), candidate)
    else:
        differences = ["bestaat nog niet"]
    report["differences"] = differences
    if not differences:
        # Binnen de speling gelijk: het bestaande asset blijft. Meet het zelf, want dat is wat de game speelt.
        existing_measured, existing_proposal, existing_failures = measure(fase2["load"](target_path), picked, sizes)
        report.update({"measured_existing": existing_measured, "proposal_existing": existing_proposal})
        report["dependencies"] = package_dependencies(target_path)
        forbidden = [name for name in report["dependencies"] if name.startswith(FORBIDDEN_PREFIXES)]
        if existing_failures or forbidden:
            raise RequirementsNotMet(json.dumps({**report, "failures": existing_failures + forbidden}, default=str, indent=1))
        report["result"] = f"Klopt al: {target_path}. Niets bewaard"
        return report
    if dry_run:
        report["result"] = f"Proefrun: zou {target_path} bewaren ({differences[0]})"
        return report

    animation, _ = export_range(section, picked, target_path, recipe)
    if animation.get_path_name().split(".")[0] != target_path:
        raise RuntimeError(f"Export kwam op {animation.get_path_name()}, niet op {target_path}")
    left = animation_differences(animation, candidate)
    if left:
        raise RuntimeError(f"De export naar {target_path} verschilt van de gemeten kandidaat: {left}")
    if plugin_references_in_memory(animation):
        raise RuntimeError(f"{target_path} draagt objecten van de plugin: {plugin_references_in_memory(animation)}")
    fase2["save"](animation)

    dependencies = package_dependencies(target_path)
    forbidden = [name for name in dependencies if name.startswith(FORBIDDEN_PREFIXES)]
    report["dependencies"] = dependencies
    if forbidden:
        raise RuntimeError(f"{target_path} is bewaard maar verwijst naar {forbidden}")
    dirty = [package.get_name() for package in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    report["dirty_after"] = [name for name in dirty if not name.startswith("/Temp")]
    report["result"] = f"Bewaard: {target_path}"
    return report
