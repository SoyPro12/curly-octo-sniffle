"""Bouwt de openingsaanval voor lange afstand: een sprong naar het doelwit die landt in een rechtse hoek.

Roadmapfase 3 (docs/specs/fase-3-doelselectie.md). Jonas' bevinding van 16 dec 2026: de eerste slag raakt van ver zonder
dat je de hand ziet raken. Bij MM_Attack_01 valt de hoek (0,33-0,43 s) vroeg in de uitval; van ver is het lichaam dan
nog onderweg en raakt de bol pas als de vuist al terugkomt. Deze animatie keert dat om: eerst de afstand, dan de slag.

Het recept, uit twee animaties van de template:
  1. De sprong: MM_Dash (een duik van 886 cm in 0,7 s, het bekken tot 131 cm hoog).
  2. De slag: MM_Attack_01, zo verschoven in de tijd dat de hoek valt op het moment dat het personage aankomt.
  3. Twee overgangen (crossfade per bot, in de ruimte van de ouder). Het bovenlijf gaat al in de lucht naar de aanzet van
     de slag: de vuist gaat naar achteren terwijl het personage nog vliegt. Het onderlijf volgt later: dat is de landing.
  4. Een eigen root-curve: alle verplaatsing gebeurt voor de vuist op haar verst is, daarna staat de root stil. Skew
     Warp schaalt die verplaatsing naar de echte afstand.
  5. De slag van de template stapt na de hoek nog 118 cm door (linkervoet naar voren). Dat kan hier niet: het personage
     staat dan al voor het doelwit. Daarom blijft het onderlijf staan in de uitvalshouding zodra de rechtervoet neerkomt,
     en maakt alleen het bovenlijf de slag af.
  6. De IK-botten (ik_foot_*, ik_hand_*) volgen de voeten en handen van de nieuwe houding. In MM_Dash doen ze dat al;
     in MM_Attack_01 staan ze stil in de referentiehouding, en een menging van die twee klopt met geen van beide.

Het resultaat is één Anim Sequence met root motion, AS_Attack_Opener_01. De montage, de vensters en de plaats in de
moveset komen van fase2_assets.py, zoals voor elke aanval.

Draaien zonder editorvenster (de editor mag het project niet open hebben):

    UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<repo>/Tools/EditorScripts/opener_aanval.py

Omgevingsvariabelen:
  RR_OPENER_DRY_RUN=1   bouwt en meet in het geheugen, bewaart niets.
  RR_OPENER_REPORT=<pad> schrijft het verslag (metingen en de botten per frame, voor een tekening) als JSON.

Het script is herhaalbaar: bestaat de animatie al en is ze gelijk aan wat het recept geeft, dan bewaart het niets.
"""

import json
import math
import os
import stat

import unreal

ANIMS = "/Game/Characters/Mannequins/Anims"
OUTPUT_DIR = "/Game/Combat/Animations"

RECIPE = {
    "name": "AS_Attack_Opener_01",
    "approach": f"{ANIMS}/Unarmed/Jump/MM_Dash",
    "strike": f"{ANIMS}/Unarmed/Attack/MM_Attack_01",
    # Bot dat raakt, voor de meting.
    "strike_bone": "hand_r",
    # Zoals de bronnen. De lengte (shift + de slag) moet een geheel aantal frames zijn.
    "frame_rate": 30,
    # De slag speelt deze tijd (s) later dan de sprong: tijd in de slag = tijd - shift. De vuist reikt het verst op
    # 0,40 s in de slag, dus op shift + 0,40 = 0,733 s.
    "shift": 1.0 / 3.0,
    # Overgang van sprong naar slag, (begin, einde) in s. Bovenlijf: klaar als de aanzet van de slag op haar verst is
    # (0,25 s in de slag). Onderlijf: begint voorbij het hoogste punt (bekken 126 cm), klaar net voor de hoek.
    "upper_blend": (0.33, 0.58),
    "lower_blend": (0.50, 0.70),
    # Tijd (s) in de slag waarop het onderlijf blijft staan: de rechtervoet staat neer (0,50 s), de linker is nog achter.
    "legs_hold": 0.50,
    # Botten van het onderlijf: deze en alles eronder.
    "lower_roots": ["pelvis"],
    "upper_roots": ["spine_01"],
    # De root: verplaatsing (cm) langs +Y van root_start tot root_arrive (s), smoothstep. root_arrive is het moment dat
    # de vuist het verst reikt. De afstand is de grootste die de warp vraagt (MaxWarpDistance 600 min de eindafstand).
    "root_distance": 500.0,
    "root_start": 0.0,
    "root_arrive": 1.0 / 3.0 + 0.40,
    # IK-bot: het bot dat het volgt (zelfde plaats en draaiing in de ruimte van de mesh), ouders eerst.
    "ik_followers": [("ik_foot_l", "foot_l"), ("ik_foot_r", "foot_r"), ("ik_hand_gun", "hand_r"), ("ik_hand_l", "hand_l"), ("ik_hand_r", "hand_r")],
}

# Maten van de pop (capsule) voor de meting; fase2_assets.py leest ze uit de Blueprint, dit zijn dezelfde waarden.
DUMMY_RADIUS = 42.0
DUMMY_HALF_HEIGHT = 96.0
# Botten voor de tekening in het verslag.
FIGURE_BONES = [
    "root", "pelvis", "spine_03", "spine_05", "neck_01", "head",
    "upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r",
    "thigh_l", "calf_l", "foot_l", "ball_l", "thigh_r", "calf_r", "foot_r", "ball_r",
]
POSE_TOLERANCE_CM = 0.01
POSE_TOLERANCE_DEGREES = 0.01

anim_library = unreal.AnimationLibrary
asset_library = unreal.EditorAssetLibrary


def load(path):
    asset = asset_library.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Asset ontbreekt: {path}")
    return asset


def evaluation_options():
    options = unreal.AnimPoseEvaluationOptions()
    options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
    options.set_editor_property("extract_root_motion", False)
    return options


def local_pose(animation, time):
    """Alle botten op een tijdstip, elk in de ruimte van zijn ouder: {naam: (positie, rotatie, schaal)}."""
    length = anim_library.get_sequence_length(animation)
    pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(animation, min(max(time, 0.0), length), evaluation_options())
    bones = {}
    for name in unreal.AnimPoseExtensions.get_bone_names(pose):
        transform = unreal.AnimPoseExtensions.get_bone_pose(pose, name, unreal.AnimPoseSpaces.LOCAL)
        rotation = transform.rotation
        bones[str(name)] = (
            (transform.translation.x, transform.translation.y, transform.translation.z),
            (rotation.x, rotation.y, rotation.z, rotation.w),
            (transform.scale3d.x, transform.scale3d.y, transform.scale3d.z),
        )
    return bones


def lerp(a, b, alpha):
    return tuple(x + (y - x) * alpha for x, y in zip(a, b))


def slerp(a, b, alpha):
    """Kortste boog tussen twee quaternions (x, y, z, w)."""
    dot = sum(x * y for x, y in zip(a, b))
    if dot < 0.0:
        b = tuple(-y for y in b)
        dot = -dot
    if dot > 0.9995:
        blended = lerp(a, b, alpha)
    else:
        angle = math.acos(min(1.0, dot))
        sin_angle = math.sin(angle)
        wa = math.sin((1.0 - alpha) * angle) / sin_angle
        wb = math.sin(alpha * angle) / sin_angle
        blended = tuple(wa * x + wb * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in blended))
    return tuple(x / norm for x in blended)


def smoothstep(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def quat_multiply(a, b):
    """Eerst b, dan a (zoals FQuat: a * b)."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def quat_inverse(q):
    return (-q[0], -q[1], -q[2], q[3])


def quat_rotate(q, v):
    x, y, z, _ = quat_multiply(quat_multiply(q, (v[0], v[1], v[2], 0.0)), quat_inverse(q))
    return (x, y, z)


def bone_parents(animation, names):
    """{bot: ouder} voor elk bot behalve de root."""
    parents = {}
    for name in names:
        path = [str(bone) for bone in anim_library.find_bone_path_to_root(animation, name)]
        if len(path) > 1:
            parents[name] = path[1]
    return parents


def below(parents, name, roots):
    """True als name een van roots is of eronder hangt."""
    while name is not None:
        if name in roots:
            return True
        name = parents.get(name)
    return False


def in_root_space(bones, parents, name):
    """(positie, rotatie) van een bot in de ruimte van de root. Schaal telt niet mee: de mannequin schaalt niet."""
    position, rotation, _ = bones[name]
    parent = parents.get(name)
    while parent is not None and parent != "root":
        parent_position, parent_rotation, _ = bones[parent]
        position = tuple(p + r for p, r in zip(parent_position, quat_rotate(parent_rotation, position)))
        rotation = quat_multiply(parent_rotation, rotation)
        parent = parents.get(parent)
    return position, rotation


def follow(bones, parents, follower, target):
    """Zet een IK-bot op de plaats en de draaiing van het bot dat het volgt."""
    target_position, target_rotation = in_root_space(bones, parents, target)
    parent = parents[follower]
    if parent == "root":
        local_position, local_rotation = target_position, target_rotation
    else:
        parent_position, parent_rotation = in_root_space(bones, parents, parent)
        inverse = quat_inverse(parent_rotation)
        local_position = quat_rotate(inverse, tuple(t - p for t, p in zip(target_position, parent_position)))
        local_rotation = quat_multiply(inverse, target_rotation)
    bones[follower] = (local_position, local_rotation, bones[follower][2])


def follower_error(bones, parents, follower, target):
    """Afstand (cm) tussen een IK-bot en het bot dat het hoort te volgen."""
    return math.dist(in_root_space(bones, parents, follower)[0], in_root_space(bones, parents, target)[0])


def recipe_frames(recipe, strike):
    frames = (recipe["shift"] + anim_library.get_sequence_length(strike)) * recipe["frame_rate"]
    if abs(frames - round(frames)) > 1e-3:
        raise RuntimeError(f"De lengte van {recipe['name']} is geen geheel aantal frames ({frames:.3f}): pas shift aan")
    return round(frames)


def blend_alpha(window, time):
    return smoothstep((time - window[0]) / (window[1] - window[0]))


def desired_keys(recipe):
    """De botten per frame zoals het recept ze geeft: [{naam: (positie, rotatie, schaal)}], het aantal frames, en de
    ouder van elk bot."""
    approach = load(recipe["approach"])
    strike = load(recipe["strike"])
    rate = recipe["frame_rate"]
    frames = recipe_frames(recipe, strike)
    names = list(local_pose(strike, 0.0))
    parents = bone_parents(strike, names)
    lower = {name for name in names if below(parents, name, recipe["lower_roots"]) and not below(parents, name, recipe["upper_roots"])}
    strike_root = local_pose(strike, 0.0)["root"]

    keys = []
    for frame in range(frames + 1):
        time = frame / rate
        strike_time = max(0.0, time - recipe["shift"])
        upper_alpha = blend_alpha(recipe["upper_blend"], time)
        lower_alpha = blend_alpha(recipe["lower_blend"], time)
        a = local_pose(approach, time)
        b_upper = local_pose(strike, strike_time)
        b_lower = local_pose(strike, min(strike_time, recipe["legs_hold"]))
        bones = {}
        for name in names:
            alpha = lower_alpha if name in lower else upper_alpha
            b = (b_lower if name in lower else b_upper)[name]
            if alpha <= 0.0:
                bones[name] = a[name]
            elif alpha >= 1.0:
                bones[name] = b
            else:
                bones[name] = (lerp(a[name][0], b[0], alpha), slerp(a[name][1], b[1], alpha), lerp(a[name][2], b[2], alpha))
        for follower, target in recipe["ik_followers"]:
            follow(bones, parents, follower, target)
        # De root: eigen curve langs +Y (de mannequin kijkt langs +Y), rotatie en schaal van de slag.
        u = (time - recipe["root_start"]) / (recipe["root_arrive"] - recipe["root_start"])
        bones["root"] = ((0.0, recipe["root_distance"] * smoothstep(u), 0.0), strike_root[1], strike_root[2])
        keys.append(bones)
    return keys, frames, parents


def current_keys(animation, frames, rate):
    return [local_pose(animation, frame / rate) for frame in range(frames + 1)]


def key_differences(current, desired):
    """Eerste verschil tussen twee reeksen botten, of None."""
    if len(current) != len(desired):
        return f"{len(current)} frames in plaats van {len(desired)}"
    for frame, (now, wanted) in enumerate(zip(current, desired)):
        if set(now) != set(wanted):
            return f"andere botten in frame {frame}"
        for name, (position, rotation, _) in wanted.items():
            moved = math.dist(now[name][0], position)
            dot = abs(sum(x * y for x, y in zip(now[name][1], rotation)))
            turned = math.degrees(2.0 * math.acos(min(1.0, dot)))
            if moved > POSE_TOLERANCE_CM or turned > POSE_TOLERANCE_DEGREES:
                return f"{name} in frame {frame}: {moved:.3f} cm, {turned:.3f} graden"
    return None


def write_keys(animation, keys, frames, rate):
    controller = animation.get_editor_property("controller")
    model = animation.get_editor_property("data_model_interface")
    controller.open_bracket("Openingsaanval bakken", False)
    try:
        controller.set_frame_rate(unreal.FrameRate(rate, 1), False)
        controller.set_number_of_frames(unreal.FrameNumber(frames), False)
        for name in keys[0]:
            if not model.is_valid_bone_track_name(name):
                controller.add_bone_curve(name, False)
            positions = [unreal.Vector(*key[name][0]) for key in keys]
            rotations = [unreal.Quat(*key[name][1]) for key in keys]
            scales = [unreal.Vector(*key[name][2]) for key in keys]
            if not controller.set_bone_track_keys(name, positions, rotations, scales, False):
                raise RuntimeError(f"Kon de track van {name} niet schrijven")
    finally:
        controller.close_bracket(False)


# --- Meten ----------------------------------------------------------------------------------------------------------


def world_track(animation, bones, frames, rate):
    """Per frame: {bot: (opzij, vooruit, hoogte)} in de ruimte van de mesh, met de root motion erin."""
    track = []
    options = evaluation_options()
    for frame in range(frames + 1):
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(animation, frame / rate, options)
        row = {}
        for bone in bones:
            point = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation
            row[bone] = (point.x, point.y, point.z)
        track.append(row)
    return track


def capsule_distance(forward, side, height, dummy_forward):
    """Afstand (cm) tot het oppervlak van de capsule van de pop; negatief is erin."""
    bottom = DUMMY_RADIUS
    top = 2.0 * DUMMY_HALF_HEIGHT - DUMMY_RADIUS
    nearest = min(max(height, bottom), top)
    return math.sqrt((forward - dummy_forward) ** 2 + side**2 + (height - nearest) ** 2) - DUMMY_RADIUS


def measure(recipe, track, rate, stand_off, radius, start_distances):
    """Per startafstand: wanneer de bol van het raakvenster de capsule van de pop raakt, hoe snel de vuist dan tegenover
    het lichaam vooruit gaat, en hoe dicht ze bij de as van de pop komt. De warp schaalt de root motion zo dat het
    personage op stand_off van de pop eindigt."""
    bone = recipe["strike_bone"]
    total = track[-1]["root"][1]
    results = {}
    for start in start_distances:
        scale = (start - stand_off) / total
        first_hit = None
        closest_axis = None
        rows = []
        for frame, row in enumerate(track):
            root = row["root"]
            point = row[bone]
            forward = root[1] * scale + (point[1] - root[1])
            surface = capsule_distance(forward, point[0], point[2], start)
            axis = math.hypot(forward - start, point[0])
            rows.append((frame, surface, axis))
            if first_hit is None and surface < radius:
                first_hit = frame
            if closest_axis is None or axis < closest_axis[1]:
                closest_axis = (frame, axis)
        speed = None
        if first_hit is not None and 0 < first_hit < len(track) - 1:
            before, after = track[first_hit - 1], track[first_hit + 1]
            # Snelheid van de vuist vooruit tegenover de root: de slag zelf, zonder de verplaatsing van het lichaam.
            speed = ((after[bone][1] - after["root"][1]) - (before[bone][1] - before["root"][1])) * rate / 2.0
        results[start] = {
            "warp_scale": round(scale, 3),
            "first_hit_s": None if first_hit is None else round(first_hit / rate, 3),
            "strike_speed_at_hit_cm_s": None if speed is None else round(speed),
            "closest_to_axis_cm": round(closest_axis[1], 1),
            "closest_to_axis_s": round(closest_axis[0] / rate, 3),
            "root_to_dummy_at_hit_cm": None if first_hit is None else round(start - track[first_hit]["root"][1] * scale, 1),
        }
    return results


def strike_profile(recipe, track, rate):
    """De slaande vuist tegenover de root per frame: vooruit, opzij, hoogte en snelheid vooruit."""
    bone = recipe["strike_bone"]
    profile = []
    for frame, row in enumerate(track):
        before = track[max(0, frame - 1)]
        after = track[min(len(track) - 1, frame + 1)]
        span = (min(len(track) - 1, frame + 1) - max(0, frame - 1)) / rate
        forward = row[bone][1] - row["root"][1]
        speed = ((after[bone][1] - after["root"][1]) - (before[bone][1] - before["root"][1])) / span
        profile.append(
            {
                "t": round(frame / rate, 3),
                "root": round(row["root"][1], 1),
                "forward": round(forward, 1),
                "side": round(row[bone][0], 1),
                "height": round(row[bone][2], 1),
                "speed": round(speed),
                "pelvis_height": round(row["pelvis"][2], 1),
            }
        )
    return profile


def make_writable(asset):
    package = asset.get_outermost().get_name()
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    path = os.path.join(content_dir, package[len("/Game/"):] + ".uasset")
    if os.path.exists(path):
        os.chmod(path, os.stat(path).st_mode | stat.S_IWRITE)


def main(recipe=RECIPE, dry_run=False):
    path = f"{OUTPUT_DIR}/{recipe['name']}"
    rate = recipe["frame_rate"]
    keys, frames, parents = desired_keys(recipe)
    report = {"asset": path, "recipe": recipe, "frames": frames, "length_s": round(frames / rate, 4)}

    created = not asset_library.does_asset_exist(path)
    if created:
        # Een kopie van de slag: zelfde skelet, zelfde instellingen. De tracks worden daarna vervangen.
        animation = asset_library.duplicate_asset(recipe["strike"], path)
        if animation is None:
            raise RuntimeError(f"Kon {path} niet maken")
        difference = "nieuw"
    else:
        animation = load(path)
        model = animation.get_editor_property("data_model_interface")
        same_shape = model.get_number_of_frames() == frames and model.get_frame_rate().numerator == rate
        difference = key_differences(current_keys(animation, frames, rate), keys) if same_shape else "andere lengte of framerate"

    if difference is None and animation.get_editor_property("enable_root_motion"):
        report["changed"] = False
        unreal.log(f"Klopt al: {path}")
    else:
        report["changed"] = difference or "root motion stond uit"
        unreal.log(f"Bakken: {path} ({report['changed']})")
        write_keys(animation, keys, frames, rate)
        animation.set_editor_property("enable_root_motion", True)
        check = key_differences(current_keys(animation, frames, rate), keys)
        if check is not None:
            raise RuntimeError(f"{path} staat na het bakken niet zoals het recept: {check}")
        if not dry_run:
            make_writable(animation)
            if not asset_library.save_loaded_asset(animation, False):
                raise RuntimeError(f"Kon {path} niet bewaren")
            report["saved"] = True

    baked = current_keys(animation, frames, rate)
    report["ik_error_max_cm"] = round(
        max(follower_error(bones, parents, follower, target) for bones in baked for follower, target in recipe["ik_followers"]), 3
    )
    track = world_track(animation, FIGURE_BONES, frames, rate)
    report["profile"] = strike_profile(recipe, track, rate)
    report["measure"] = {
        f"stand_off_{stand_off:.0f}_radius_{radius:.0f}": measure(recipe, track, rate, stand_off, radius, [250.0, 300.0, 400.0, 500.0, 600.0])
        for stand_off, radius in ((90.0, 20.0), (100.0, 20.0), (110.0, 20.0), (120.0, 20.0))
    }
    report["figure"] = [{bone: [round(v, 1) for v in row[bone]] for bone in FIGURE_BONES} for row in track]
    return report


if __name__ == "__main__":
    dry = os.environ.get("RR_OPENER_DRY_RUN") == "1"
    out = os.environ.get("RR_OPENER_REPORT")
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
