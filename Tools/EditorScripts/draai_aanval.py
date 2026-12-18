"""Bouwt de draai-aanvallen: een draai op de plek uit de Game Animation Sample die overvloeit in een rechtse hoek.

Roadmapfase 3 (docs/specs/fase-3-draaien.md). Jonas' bevinding van 17 dec 2026: bij een wissel van doelwit met de stick
draait het personage als op ijs, want Skew Warp draait de capsule terwijl de animatie recht vooruit slaat. Deze aanvallen
dragen de draai zelf, met de heupen voorop, zodat de warp alleen nog een kleine rest hoeft te draaien.

Het recept, per hoekvak (45, 90 en 135 graden naar links en rechts, en 180):
  1. De draai: M_Neutral_Stand_Turn_* uit Content/GASP (omgezet met gasp_retarget.py). De root draait de volle hoek
     in 0,53 s; na 0,33 s staat hij op 80 tot 90 procent.
  2. De slag: MM_Attack_01, die shift later begint.
  3. Twee overgangen (crossfade per bot in de ruimte van de ouder), zoals in opener_aanval.py: het bovenlijf gaat al
     tijdens de draai naar de aanzet van de slag, het onderlijf volgt als de voeten van de draai staan.
  4. De root: de draaiing van de draai, daarna die van de slag erbovenop; de verplaatsing van de slag, gedraaid naar de
     nieuwe kijkrichting. Zo eindigt de aanval met het lichaam en de uitval naar het doelwit.
  5. De IK-botten volgen de voeten en handen van de nieuwe houding.

Het resultaat is één Anim Sequence met root motion per hoekvak (AS_Attack_Turn_*). De montages, de vensters en de plaats
in de moveset komen van fase2_assets.py, zoals voor elke aanval.

Draaien zonder editorvenster (de editor mag het project niet open hebben):

    UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<repo>/Tools/EditorScripts/draai_aanval.py

Omgevingsvariabelen:
  RR_TURN_DRY_RUN=1    bouwt en meet in het geheugen, bewaart niets.
  RR_TURN_REPORT=<pad> schrijft het verslag (per aanval: lengte, draaisnelheid van de root per frame) als JSON.

Het script is herhaalbaar: is een animatie al gelijk aan wat het recept geeft, dan bewaart het niets.
"""

import json
import math
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opener_aanval as opener  # noqa: E402 - de gedeelde bouwstenen (pose lezen, mengen, bakken)

# De IK-botten komen na het bakken tot 0,06 graad anders terug dan het recept ze zet (opener_aanval.py: 0,01). Voor de
# controle na het bakken is een tiende graad genoeg.
opener.POSE_TOLERANCE_DEGREES = 0.1

ANIMS = "/Game/Characters/Mannequins/Anims"
GASP = "/Game/GASP/Idle"
OUTPUT_DIR = opener.OUTPUT_DIR

BASE = {
    "strike": f"{ANIMS}/Unarmed/Attack/MM_Attack_01",
    "strike_bone": "hand_r",
    "frame_rate": 30,
    # De slag begint zoveel (s) na het begin van de draai. Haar hoek (0,33-0,43 s in de slag) valt dan op 0,53-0,63 s,
    # als de root de draai af heeft.
    "shift": 0.2,
    # Overgang van draai naar slag, (begin, einde) in s. Bovenlijf: de aanzet van de slag groeit al in de draai.
    # Onderlijf: pas als de voeten van de draai gezet zijn.
    "upper_blend": (0.10, 0.40),
    "lower_blend": (0.25, 0.50),
    "lower_roots": ["pelvis"],
    "upper_roots": ["spine_01"],
    "ik_followers": opener.RECIPE["ik_followers"],
}

# Per hoekvak van 45 graden een draai; de rest (hoogstens 22,5 graden) draait Skew Warp. Naar achter één variant: een
# doelwit op 180 graden staat aan geen van beide kanten.
RECIPES = [
    dict(BASE, name=f"AS_Attack_Turn_{angle:03d}_{side}", turn=f"{GASP}/M_Neutral_Stand_Turn_{angle:03d}_{side}")
    for angle, side in ((45, "L"), (45, "R"), (90, "L"), (90, "R"), (135, "L"), (135, "R"), (180, "L"))
]

anim_library = unreal.AnimationLibrary
asset_library = unreal.EditorAssetLibrary


def yaw_of(rotation):
    """Draaiing om Z (graden) van een quaternion (x, y, z, w)."""
    x, y, z, w = rotation
    return math.degrees(math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z)))


def turn_end(turn):
    """Tijdstip (s) waarop de root van de draai zijn eindhoek bereikt (binnen 0,5 graad)."""
    length = anim_library.get_sequence_length(turn)
    final = yaw_of(opener.local_pose(turn, length)["root"][1])
    time = length
    step = 1.0 / 60.0
    while time > step and abs(yaw_of(opener.local_pose(turn, time - step)["root"][1]) - final) < 0.5:
        time -= step
    return time


def desired_keys(recipe):
    turn = opener.load(recipe["turn"])
    strike = opener.load(recipe["strike"])
    rate = recipe["frame_rate"]
    frames = opener.recipe_frames(recipe, strike)
    names = list(opener.local_pose(strike, 0.0))
    parents = opener.bone_parents(strike, names)
    lower = {
        name
        for name in names
        if opener.below(parents, name, recipe["lower_roots"]) and not opener.below(parents, name, recipe["upper_roots"])
    }
    turn_length = anim_library.get_sequence_length(turn)
    turned = turn_end(turn)
    final_rotation = opener.local_pose(turn, turn_length)["root"][1]

    keys = []
    for frame in range(frames + 1):
        time = frame / rate
        strike_time = max(0.0, time - recipe["shift"])
        upper_alpha = opener.blend_alpha(recipe["upper_blend"], time)
        lower_alpha = opener.blend_alpha(recipe["lower_blend"], time)
        a = opener.local_pose(turn, min(time, turn_length))
        b = opener.local_pose(strike, strike_time)
        bones = {}
        for name in names:
            if name == "root":
                continue
            alpha = lower_alpha if name in lower else upper_alpha
            if alpha <= 0.0:
                bones[name] = a[name]
            elif alpha >= 1.0:
                bones[name] = b[name]
            else:
                bones[name] = (
                    opener.lerp(a[name][0], b[name][0], alpha),
                    opener.slerp(a[name][1], b[name][1], alpha),
                    opener.lerp(a[name][2], b[name][2], alpha),
                )
        # De root: de draai tot hij af is, dan de slag erbovenop, met haar verplaatsing in de nieuwe kijkrichting.
        turn_rotation = a["root"][1] if time < turned else final_rotation
        strike_root = b["root"]
        bones["root"] = (
            opener.quat_rotate(final_rotation, strike_root[0]),
            opener.quat_multiply(turn_rotation, strike_root[1]),
            strike_root[2],
        )
        for follower, target in recipe["ik_followers"]:
            opener.follow(bones, parents, follower, target)
        # Genormaliseerd zoals de engine ze bewaart; anders verschilt de controle na het bakken met een fractie van een graad.
        for name, (position, rotation, scale) in bones.items():
            norm = math.sqrt(sum(c * c for c in rotation))
            bones[name] = (position, tuple(c / norm for c in rotation), scale)
        keys.append(bones)
    return keys, frames, parents


def root_yaw_speeds(keys, rate):
    """Draaisnelheid van de root (graden per seconde) tussen opeenvolgende frames."""
    speeds = []
    for before, after in zip(keys, keys[1:]):
        delta = (yaw_of(after["root"][1]) - yaw_of(before["root"][1]) + 180.0) % 360.0 - 180.0
        speeds.append(round(delta * rate, 1))
    return speeds


def build(recipe, dry_run):
    path = f"{OUTPUT_DIR}/{recipe['name']}"
    rate = recipe["frame_rate"]
    keys, frames, parents = desired_keys(recipe)
    report = {"asset": path, "frames": frames, "length_s": round(frames / rate, 4)}

    if not asset_library.does_asset_exist(path):
        animation = asset_library.duplicate_asset(recipe["strike"], path)
        if animation is None:
            raise RuntimeError(f"Kon {path} niet maken")
        difference = "nieuw"
    else:
        animation = opener.load(path)
        model = animation.get_editor_property("data_model_interface")
        same_shape = model.get_number_of_frames() == frames and model.get_frame_rate().numerator == rate
        difference = (
            opener.key_differences(opener.current_keys(animation, frames, rate), keys) if same_shape else "andere lengte of framerate"
        )

    if difference is None and animation.get_editor_property("enable_root_motion"):
        report["changed"] = False
        unreal.log(f"Klopt al: {path}")
    else:
        report["changed"] = difference or "root motion stond uit"
        unreal.log(f"Bakken: {path} ({report['changed']})")
        opener.write_keys(animation, keys, frames, rate)
        animation.set_editor_property("enable_root_motion", True)
        check = opener.key_differences(opener.current_keys(animation, frames, rate), keys)
        if check is not None:
            raise RuntimeError(f"{path} staat na het bakken niet zoals het recept: {check}")
        if not dry_run:
            opener.make_writable(animation)
            if not asset_library.save_loaded_asset(animation, False):
                raise RuntimeError(f"Kon {path} niet bewaren")
            report["saved"] = True

    baked = opener.current_keys(animation, frames, rate)
    speeds = root_yaw_speeds(baked, rate)
    report["root_yaw_end"] = round(yaw_of(baked[-1]["root"][1]), 1)
    report["root_yaw_speed_max"] = max(abs(speed) for speed in speeds)
    report["root_yaw_speeds"] = speeds
    end = baked[-1]["root"][0]
    report["root_travel"] = [round(end[0], 1), round(end[1], 1)]
    report["ik_error_max_cm"] = round(
        max(opener.follower_error(bones, parents, follower, target) for bones in baked for follower, target in recipe["ik_followers"]), 3
    )
    return report


def main(dry_run=False):
    return [build(recipe, dry_run) for recipe in RECIPES]


if __name__ == "__main__":
    dry = os.environ.get("RR_TURN_DRY_RUN") == "1"
    out = os.environ.get("RR_TURN_REPORT")
    try:
        result = main(dry_run=dry)
    except Exception as error:  # noqa: BLE001 - het verslag moet ook een fout tonen
        result = {"error": repr(error)}
        if out:
            with open(out, "w", encoding="utf-8") as handle:
                json.dump(result, handle, indent=1)
        raise
    if out:
        with open(out, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=1)
