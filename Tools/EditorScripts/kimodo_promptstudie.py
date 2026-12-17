"""Promptstudie voor Kimodo (Guided Animation, UE 5.9): genereert een reeks beschrijvingen en meet elke generatie.

Hoort bij docs/referenties/kimodo-prompting.md. Het script bewaart niets in het project: elke generatie staat in een
level sequence onder /Temp, en de cijfers gaan naar een JSON-lines-bestand buiten de content. Een aanval maken en
bewaren doet kimodo_aanval.py; dit script zoekt alleen uit welke zin en welke instelling het best werkt.

Draai het via de Python-tool van Unreal MCP (top-level await):

    ns = {"__name__": "kimodo_promptstudie"}
    exec(open(r"<repo>/Tools/EditorScripts/kimodo_promptstudie.py", encoding="utf-8").read(), ns)
    report = await ns["run"](cases, out_path=r"<map buiten de repo>/resultaten.jsonl")

Een geval is een dict:

    {"id": "P1b", "text": "A person ...", "seed": 777, "duration": 3.0, "quality": "LowCfg",
     "overrides": {"CfgTextWeight": 3.5}, "variations": 1}

Alleen "id" en "text" zijn verplicht. "texts" met "switch_seconds" in plaats van "text" geeft twee beschrijvingen met
een sleutel ertussen. "take" geeft een tweede opname van dezelfde invoer. De gevallen van het testplan staan in
kimodo_promptstudie_gevallen.json. Een aanroep stopt na budget_seconds en zegt welke gevallen nog niet gedraaid zijn: roep run
opnieuw aan met dezelfde lijst, dan worden klare generaties hergebruikt en een lopende generatie opgepikt.

Wat er per versie gemeten wordt, in centimeter, seconde en graad:
  - per hand: de hoogste snelheid tegenover de root (3D en langs de kijkrichting), wanneer die valt, wanneer de
    beweging begint (onset), de verste reik vooruit en opzij, de laagste en hoogste stand;
  - de slaande hand: de hand met de hoogste snelheid;
  - het bekken: hoogte in de eerste en laatste frame, laagste en hoogste punt;
  - de voeten: hoogste punt en hoogste snelheid (sprong, trap);
  - de root: afstand vooruit en opzij, afgelegde weg;
  - de heupen: hoeveel ze draaien (netto en de grootste uitwijking), wanneer ze het snelst draaien en hoeveel
    eerder dat is dan de piek van de hand (hips_lead_s, positief als de heupen de slag inzetten);
  - strike_snap: de pieksnelheid van de slaande hand gedeeld door haar gemiddelde snelheid;
  - uit de samenvatting van de plugin: aantal stappen en waarschuwingen.
"""

import hashlib
import inspect
import json
import math
import time

import animgenoffline_agent
import unreal

scripting = unreal.get_editor_subsystem(unreal.AnimGenOfflineScriptingSubsystem)

SKELETAL_MESH_SOURCE = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
POSE_GENERATOR = "/Script/Kimodo.KimodoPoseGenerator"
TEMP_DIR = "/Temp/RRKimodoStudie"
BONES = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis", "head"]

DEFAULT_SEED = 777
DEFAULT_DURATION = 3.0
DEFAULT_QUALITY = "LowCfg"
FRAMES_PER_SECOND = 30.0
# Een aanroep via MCP mag niet te lang duren. Een generatie die langer loopt, wordt bij de volgende aanroep opgepikt.
GENERATION_WAIT_SECONDS = 60.0
# De beweging "begint" waar de hand voor het laatst trager ging dan dit deel van haar hoogste snelheid.
ONSET_FRACTION = 0.2

# Dezelfde kwaliteiten als kimodo_aanval.py, zodat de cijfers vergelijkbaar zijn.
QUALITY_PROPERTIES = {
    "High": {"DiffusionSteps": 100, "bPostProcessing": True, "RootMargin": 0.0, "bEnableCfg": True, "CfgTextWeight": 2.0, "CfgConstraintWeight": 2.0},
    "Medium": {"DiffusionSteps": 50, "bPostProcessing": True, "RootMargin": 0.0, "bEnableCfg": True, "CfgTextWeight": 2.0, "CfgConstraintWeight": 2.0},
    "Low": {"DiffusionSteps": 20, "bPostProcessing": True, "RootMargin": 0.0, "bEnableCfg": False},
    "LowCfg": {"DiffusionSteps": 20, "bPostProcessing": True, "RootMargin": 0.0, "bEnableCfg": True, "CfgTextWeight": 2.0, "CfgConstraintWeight": 2.0},
}


class GenerationPending(Exception):
    """De generatie loopt nog. Roep run opnieuw aan met dezelfde gevallen: ze wordt dan opgepikt."""


# --- Het geval ------------------------------------------------------------------------------------------------------


def normalized(case):
    """Het geval met alle standaardwaarden ingevuld."""
    texts = case.get("texts") or [case["text"]]
    return {
        "id": case["id"],
        "texts": texts,
        "switch_seconds": case.get("switch_seconds"),
        "seed": case.get("seed", DEFAULT_SEED),
        "duration": float(case.get("duration", DEFAULT_DURATION)),
        "quality": case.get("quality", DEFAULT_QUALITY),
        "overrides": dict(case.get("overrides") or {}),
        "variations": int(case.get("variations", 1)),
        # Een tweede opname van dezelfde invoer (herhaalbaarheid): een ander nummer geeft een eigen sectie.
        "take": int(case.get("take", 0)),
        "note": case.get("note", ""),
    }


def generator_properties(case):
    properties = {"QualityMode": "Override", "RandomSeed": case["seed"], "NumVariations": case["variations"]}
    properties.update(QUALITY_PROPERTIES[case["quality"]])
    properties.update(case["overrides"])
    return properties


def fingerprint(case):
    """Vingerafdruk van alles wat de generatie bepaalt. Het id en de notitie horen daar niet bij."""
    generation = {key: value for key, value in case.items() if key not in ("id", "note")}
    text = json.dumps({"case": generation, "properties": generator_properties(case)}, sort_keys=True)
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


# --- Generatie ------------------------------------------------------------------------------------------------------


def character_mesh():
    blueprint = unreal.load_asset(SKELETAL_MESH_SOURCE)
    if blueprint is None:
        raise RuntimeError(f"{SKELETAL_MESH_SOURCE} bestaat niet")
    mesh = unreal.get_default_object(blueprint.generated_class()).get_editor_property("mesh")
    asset = mesh.get_editor_property("skeletal_mesh_asset")
    if asset is None:
        raise RuntimeError(f"{SKELETAL_MESH_SOURCE} heeft geen skeletal mesh")
    return asset


def as_section(value):
    """create_animation geeft het pad van de sectie; de functies van de subsystem willen het object."""
    return animgenoffline_agent.find_section(value) if isinstance(value, str) else value


async def build_section(sequence_path, case):
    """Een nieuw personage met het geval, nog niet gegenereerd."""
    arguments = {
        "skeletal_mesh": character_mesh(),
        "duration_seconds": case["duration"],
        "frames_per_second": FRAMES_PER_SECOND,
        "pose_generator_class_path": POSE_GENERATOR,
        "movement_source": "GeneratedAnimation",
        "generator_properties_json": json.dumps(generator_properties(case)),
        "setup_control_rig": False,
    }
    # De naam van deze schakelaar verschilt tussen de gids en de versie van de plugin.
    parameters = inspect.signature(animgenoffline_agent.create_animation).parameters
    arguments["generate_animation" if "generate_animation" in parameters else "generate"] = False
    if len(case["texts"]) == 1:
        arguments["texts"] = case["texts"]
    report = await animgenoffline_agent.create_animation(sequence_path, **arguments)
    section = as_section(report["section"])
    if report.get("movement_source") not in ("GeneratedAnimation", "GENERATED_ANIMATION"):
        raise RuntimeError(f"Bewegingsbron is {report.get('movement_source')}, niet GeneratedAnimation")
    if len(case["texts"]) > 1:
        if len(case["texts"]) != 2 or not case["switch_seconds"]:
            raise RuntimeError(f"{case['id']}: twee beschrijvingen vragen switch_seconds")
        start = int(report["start_frame"])
        rate = (int(report["end_frame_exclusive"]) - start) / float(report["duration_seconds"])
        switch = start + int(round(case["switch_seconds"] * rate))
        scripting.set_anim_description_keys(section, [start, switch], case["texts"])
    return section


async def generated_section(case):
    """De sectie met de generatie van dit geval: hergebruikt, opgepikt of nieuw. Geeft (sectie, verslag)."""
    sequence_path = f"{TEMP_DIR}/LS_{fingerprint(case)}"
    sequence = scripting.open_or_create_level_sequence(sequence_path)
    sections = list(scripting.get_generated_animation_sections(sequence))
    if len(sections) == 1:
        section = sections[0]
    else:
        for old in sections:
            scripting.remove_character(old)
        section = await build_section(sequence_path, case)

    # Zonder force: een sectie die al gegenereerd is met deze invoer geeft up_to_date, een lopende generatie wordt
    # opgepikt.
    report = json.loads(await scripting.generate_animations_async([section], False, GENERATION_WAIT_SECONDS))
    entry = report["sections"][0]
    if not report["completed"]:
        raise GenerationPending(f"{case['id']}: de generatie loopt nog ({entry['status']}, {entry.get('stage')})")
    if entry["status"] not in ("generated", "up_to_date") or not entry["has_animation"]:
        raise RuntimeError(f"{case['id']}: generatie mislukt: {entry['status']}: {entry.get('error')}")
    facts = entry.get("generator_facts") or {}
    generation = {
        "sequence": sequence_path,
        "status": entry["status"],
        "seconds": round(float(entry.get("seconds") or 0.0), 1),
        "num_variations": int(entry.get("num_variations") or 1),
        "last_request": facts.get("last_request"),
        "loaded": facts.get("loaded"),
    }
    return section, generation


# --- Meten ----------------------------------------------------------------------------------------------------------


def facing_axis(section):
    """De eenheidsvectoren vooruit en naar rechts van het personage bij de start."""
    axis = json.loads(scripting.describe_section(section))["pose_generator"]["facing_axis"]
    length = math.hypot(axis["x"], axis["y"]) or 1.0
    forward = (axis["x"] / length, axis["y"] / length)
    return forward, (-forward[1], forward[0])


def derivative(values, rate):
    """Centrale differentie per frame, aan de randen eenzijdig."""
    last = len(values) - 1
    return [(values[min(i + 1, last)] - values[max(i - 1, 0)]) * rate / max(min(i + 1, last) - max(i - 1, 0), 1) for i in range(len(values))]


def limb_stats(frames, rate, bone, forward, right):
    """Eén hand of voet tegenover de root."""
    relative = []
    for frame in frames:
        root, location = frame["root"]["location"], frame["bones"][bone]["location"]
        dx, dy = location["x"] - root["x"], location["y"] - root["y"]
        relative.append((dx * forward[0] + dy * forward[1], dx * right[0] + dy * right[1], location["z"]))
    along, side, height = ([sample[i] for sample in relative] for i in range(3))
    forward_speed = derivative(along, rate)
    speed = [math.sqrt(a * a + b * b + c * c) for a, b, c in zip(forward_speed, derivative(side, rate), derivative(height, rate))]
    peak = max(range(len(frames)), key=lambda i: speed[i])
    onset = peak
    while onset > 0 and speed[onset] >= ONSET_FRACTION * speed[peak]:
        onset -= 1
    forward_peak = max(range(len(frames)), key=lambda i: forward_speed[i])
    furthest = max(range(len(frames)), key=lambda i: along[i])
    return {
        "peak_speed": round(speed[peak], 1),
        "peak_speed_at_s": round(frames[peak]["time"], 3),
        "onset_at_s": round(frames[onset]["time"], 3),
        "forward_peak_speed": round(forward_speed[forward_peak], 1),
        "forward_peak_speed_at_s": round(frames[forward_peak]["time"], 3),
        "reach_forward": round(along[furthest], 1),
        "reach_forward_at_s": round(frames[furthest]["time"], 3),
        "reach_start": round(along[0], 1),
        "side_min": round(min(side), 1),
        "side_max": round(max(side), 1),
        "height_start": round(height[0], 1),
        "height_min": round(min(height), 1),
        "height_max": round(max(height), 1),
        "mean_speed": round(sum(speed) / len(speed), 1),
    }


def measure(section):
    """De cijfers van de actieve versie van de sectie."""
    forward, right = facing_axis(section)
    data = json.loads(scripting.get_generated_bone_transforms(section, [], BONES, True))
    frames, rate = data["frames"], float(data["frame_rate"])
    limbs = {bone: limb_stats(frames, rate, bone, forward, right) for bone in ("hand_l", "hand_r", "foot_l", "foot_r")}
    striking = max(("hand_l", "hand_r"), key=lambda bone: limbs[bone]["peak_speed"])

    roots = [frame["root"]["location"] for frame in frames]
    dx, dy = roots[-1]["x"] - roots[0]["x"], roots[-1]["y"] - roots[0]["y"]
    path = sum(math.hypot(b["x"] - a["x"], b["y"] - a["y"]) for a, b in zip(roots, roots[1:]))
    pelvis = [frame["bones"]["pelvis"]["location"]["z"] for frame in frames]
    head = [frame["bones"]["head"]["location"]["z"] for frame in frames]

    # De draai van de heupen: de stappen tussen opeenvolgende frames opgeteld, zodat een volle toer 360 geeft.
    turned, largest, turn_speed = 0.0, 0.0, [0.0]
    for a, b in zip(frames, frames[1:]):
        step = (b["facing_yaw"] - a["facing_yaw"] + 180.0) % 360.0 - 180.0
        turned += step
        largest = max(largest, abs(turned))
        turn_speed.append(abs(step) * rate)
    # Draaien de heupen voor de hand slaat? Het moment waarop de heupen het snelst draaien, tegenover de piek van de
    # hand. Positief: de heupen gaan eerst.
    hips_peak = max(range(len(frames)), key=lambda i: turn_speed[i])
    strike = limbs[striking]

    summary = json.loads(scripting.get_generated_motion_summary(section))
    return {
        "frames": len(frames),
        "seconds": round(frames[-1]["time"], 3),
        "striking_hand": striking,
        "strike_peak_speed": limbs[striking]["peak_speed"],
        "strike_peak_at_s": limbs[striking]["peak_speed_at_s"],
        "strike_onset_at_s": limbs[striking]["onset_at_s"],
        "limbs": limbs,
        "pelvis_start": round(pelvis[0], 1),
        "pelvis_end": round(pelvis[-1], 1),
        "pelvis_min": round(min(pelvis), 1),
        "pelvis_max": round(max(pelvis), 1),
        "head_min": round(min(head), 1),
        "root_forward": round(dx * forward[0] + dy * forward[1], 1),
        "root_right": round(dx * right[0] + dy * right[1], 1),
        "root_path": round(path, 1),
        "hips_turn_net": round(turned, 1),
        "hips_turn_largest": round(largest, 1),
        "hips_peak_turn_speed": round(turn_speed[hips_peak], 1),
        "hips_peak_turn_at_s": round(frames[hips_peak]["time"], 3),
        "hips_lead_s": round(strike["peak_speed_at_s"] - frames[hips_peak]["time"], 3),
        # Hoe kort en fel de versnelling is: de pieksnelheid van de slaande hand gedeeld door haar gemiddelde.
        "strike_snap": round(strike["peak_speed"] / max(strike["mean_speed"], 1e-3), 2),
        "step_count": summary.get("step_count"),
        "motion_warnings": [warning["code"] for warning in (summary.get("motion_warnings") or [])],
    }


# --- Draaien --------------------------------------------------------------------------------------------------------


async def run_case(raw_case):
    case = normalized(raw_case)
    section, generation = await generated_section(case)
    variations = []
    for index in range(generation["num_variations"]):
        if generation["num_variations"] > 1:
            scripting.set_active_variation(section, index)
        variations.append(measure(section))
    return {"id": case["id"], "case": case, "generation": generation, "variations": variations, "measured_at": time.strftime("%Y-%m-%d %H:%M:%S")}


async def run(cases, out_path=None, budget_seconds=70.0):
    """Draait de gevallen in volgorde tot het budget op is. Geeft een korte tabel terug en schrijft elk volledig
    resultaat als één regel JSON naar out_path."""
    started = time.time()
    rows, waiting = [], []
    for raw_case in cases:
        if waiting or time.time() - started > budget_seconds:
            waiting.append(raw_case["id"])
            continue
        try:
            result = await run_case(raw_case)
        except GenerationPending as pending:
            rows.append({"id": raw_case["id"], "status": str(pending)})
            waiting.append(raw_case["id"])
            continue
        except Exception as error:  # Eén mislukt geval mag de reeks niet stoppen: het staat met zijn fout in de tabel.
            rows.append({"id": raw_case["id"], "status": f"fout: {error}"})
            continue
        if out_path:
            with open(out_path, "a", encoding="utf-8") as output:
                output.write(json.dumps(result, ensure_ascii=False) + "\n")
        for index, measured in enumerate(result["variations"]):
            rows.append(
                {
                    "id": result["id"] + (f"#{index}" if len(result["variations"]) > 1 else ""),
                    "status": result["generation"]["status"],
                    "gen_s": result["generation"]["seconds"],
                    "hand": measured["striking_hand"],
                    "peak": measured["strike_peak_speed"],
                    "peak_at": measured["strike_peak_at_s"],
                    "onset_at": measured["strike_onset_at_s"],
                    "fwd_peak": measured["limbs"][measured["striking_hand"]]["forward_peak_speed"],
                    "reach": measured["limbs"][measured["striking_hand"]]["reach_forward"],
                    "pelvis": [measured["pelvis_start"], measured["pelvis_min"], measured["pelvis_max"], measured["pelvis_end"]],
                    "root": [measured["root_forward"], measured["root_right"]],
                    "turn": [measured["hips_turn_net"], measured["hips_turn_largest"]],
                    "hips_lead": measured["hips_lead_s"],
                    "snap": measured["strike_snap"],
                    "steps": measured["step_count"],
                    "warnings": measured["motion_warnings"],
                }
            )
    return {"rows": rows, "waiting": waiting, "seconds": round(time.time() - started, 1)}
