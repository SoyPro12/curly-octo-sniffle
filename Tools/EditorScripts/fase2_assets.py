"""Maakt de assets van roadmapfase 2 (combo, hitdetectie, de pop die reageert) en koppelt ze. Sinds fase 3 ook de
openingsaanval van ver en een moveset met meer dan één aanval per stap (docs/specs/fase-3-doelselectie.md).

Draai dit in de Unreal Editor nadat fase1_assets.py en opener_aanval.py gedraaid hebben. Het script is herhaalbaar: wat al bestaat, wordt
bijgewerkt in plaats van opnieuw gemaakt. Een fout stopt het script met een melding.

Het script vergelijkt per asset eerst wat er staat met wat er moet staan, en wijzigt en bewaart een pakket alleen als
er iets verschilt. Een run op een stand die al klopt, maakt niets vuil en bewaart niets. Waarom: in UE 5.9 liep de
editor drie keer vast (geen CPU, geen foutmelding) toen het script alles onvoorwaardelijk opnieuw bewaarde. Het
gebeurde in drie editorsessies, telkens bij AM_HitReact_Back, het pakket na AM_HitReact_Front. Front werd in dezelfde
runs wel opnieuw bewaard, al was het even ongewijzigd. Het hing in de stap van uitchecken en schrijfbaar maken
(na "InternalPromptForCheckoutAndSave started"), voor "Saving Package". De oorzaak is niet gevonden.

Let op: de waarden hieronder (ATTACKS, de blend-tijden van de reacties, de vensters) zijn de bron. Wie ze in de
editor anders afstelt, ziet ze bij de volgende run overschreven worden; pas ze hier aan. Elke nieuwe aanvalsmontage
heeft de curve DisableFootIK nodig (1 over de hele montage), anders trekt de voet-IK van ABP_Unarmed haar voeten
naar de vloer. Voor de montages in ATTACKS zet het script die curve zelf.

De Animation Blueprints worden aangepast met toolsets van Unreal MCP, want Python kan geen AnimGraph maken:
ABP_TrainingDummy met AnimBlueprintToolset.AnimBlueprintDslToolset (Write), de voet-IK-node in ABP_Unarmed met
EditorToolset.ObjectToolset en BlueprintToolset (zonder de DSL-Edit, die het hele graph herbouwt). Draai het script
daarom via de Python-tool van Unreal MCP:

    ns = {"__name__": "fase2_assets"}
    exec(open(r"<repo>/Tools/EditorScripts/fase2_assets.py", encoding="utf-8").read(), ns)
    await ns["main"](call_tool)

Met main(call_tool, dry_run=True) meldt het alleen wat het zou wijzigen, zonder iets te maken, te wijzigen of te
bewaren. Ontbreekt een asset, dan meldt de proefrun dat en stopt ze daar: wat volgt, hangt van dat asset af. Wel opent
ze Lvl_ThirdPerson als dat level niet open staat, om de geplaatste poppen te lezen.

Zonder MCP (Tools > Execute Python Script) werkt alles behalve de AnimGraphs: bestaat ABP_TrainingDummy al, dan
blijft hij zoals hij is, anders stopt het script. De voet-IK in ABP_Unarmed blijft dan ook zoals ze is.

Wat het doet:
  1. Root motion aan op de nederlaaganimaties, zodat de pop op haar plek valt (de pop past geen root motion toe).
  2. De aanvalsmontages uit ATTACKS (elke aanval uit COMBO: AM_Attack_Opener_01, AM_Attack_01, de slag in
     SECOND_STRIKE, AM_Attack_03) en SPARE_ATTACKS (de andere kandidaat voor slag 2, klaar om terug te zetten):
     warp-venster voor "AttackTarget" (met vroeg draaien, zie EARLY_TURN_REMAINING), raakvenster (bot, straal),
     combovenster en de curve DisableFootIK. Het script
     meet per raakvenster of de bol de capsule van de pop raakt, voor startafstanden van dichtbij tot MaxWarpDistance
     (binnen het bereik van de aanval, met haar eigen eindafstand), en stopt als een afstand geen treffer geeft, een
     treffer die minder dan HIT_MARGIN voor het einde van zijn raakvenster valt, of een bot dat niet minstens
     REACH_MARGIN binnen de straal van zijn raakvenster komt. Het stopt ook bij de drie regels die RealMovesetIsComplete
     oplegt: root motion uit op de animatie, minder dan één capsulestraal van de speler eigen afstand in het
     warp-venster, of een combovenster dat opent voor het warp-venster eindigt. De maten (AttackStandOffDistance,
     MaxWarpDistance, de capsules van de speler en de pop) leest het uit de standaardobjecten van
     BP_ThirdPersonCharacter en BP_TrainingDummy.
  3. De voet-IK in ABP_Unarmed volgt de curve DisableFootIK, zodat een trap niet naar de vloer getrokken wordt.
  4. Reactiemontages AM_HitReact_Front/_Back en nederlaagmontages AM_Death_Front/_Back/_Left/_Right.
  5. DA_Moveset_Unarmed: de stappen uit COMBO. Per stap de aanvallen van specifiek naar algemeen, elk met haar
     afstandsbereik (voorwaarden) en haar eindafstand.
  6. BP_ThirdPersonCharacter: Moveset naar DA_Moveset_Unarmed.
  7. ABP_TrainingDummy: idle door de DefaultSlot naar de uitvoer.
  8. BP_TrainingDummy: ABP_TrainingDummy op de mesh, de reactie- en nederlaagmontages.
  9. De pop in Lvl_ThirdPerson: haar mesh volgt de Blueprint weer (fase 1 liet daar eigen animatiewaarden achter).
"""

import asyncio
import json
import math
import os
import re
import stat

import unreal

ANIMS = "/Game/Characters/Mannequins/Anims"
IDLE_ANIMATION = f"{ANIMS}/Unarmed/MM_Idle"
PLAYER_BLUEPRINT = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
PLAYER_CHILD_BLUEPRINTS = ["/Game/UAFProef/BP_UAFProefCharacter", "/Game/UAFProef/BP_UAFProefVergelijk"]
PLAYER_ANIM_BLUEPRINT = f"{ANIMS}/Unarmed/ABP_Unarmed"
DUMMY_BLUEPRINT = "/Game/Combat/Blueprints/BP_TrainingDummy"
LEVEL = "/Game/ThirdPerson/Lvl_ThirdPerson"

MONTAGE_DIR = "/Game/Combat/Animations"
DATA_DIR = "/Game/Combat/Data"
MOVESET_NAME = "DA_Moveset_Unarmed"
DUMMY_ANIM_BLUEPRINT_NAME = "ABP_TrainingDummy"
MONTAGE_SLOT = "DefaultSlot"

# Moet gelijk zijn aan AttackWarpTargetName op het RRCombatComponent.
WARP_TARGET_NAME = "AttackTarget"
WARP_MODIFIER_CLASS = "RootMotionModifier_SkewWarp"
WARP_TRACK_NAME = "MotionWarping"
HIT_TRACK_NAME = "HitWindow"
COMBO_TRACK_NAME = "ComboWindow"
# Curve in elke aanvalsmontage: 1 zolang de aanval loopt. De voet-IK van ABP_Unarmed leest ze als alpha, omgekeerd
# (schaal -1, bias 1): zonder aanval volledig aan, tijdens een aanval uit. De montage weegt haar curves met haar
# blend-gewicht, dus de IK gaat geleidelijk uit en weer aan met het in- en uitfaden.
DISABLE_FOOT_IK_CURVE = "DisableFootIK"
# Stapgrootte (s) waarmee het einde van de root motion gezocht wordt.
ROOT_MOTION_SAMPLE_STEP = 1.0 / 60.0
# Tijd (s) tussen het einde van het warp-venster en het begin van het uitfaden van de montage.
BLEND_OUT_MARGIN = 0.1
# Langste blend-out (s) van een aanvalsmontage: de standaard van een nieuwe montage.
MAX_ATTACK_BLEND_OUT = 0.25
# Tijden en maten worden op zoveel decimalen vergeleken.
DECIMALS = 3

# Vroeg draaien (fase 4, taak 7; docs/referenties/doelwissel-in-de-combo.md, stap 1). Skew Warp verdeelt de draai naar
# het doelwit standaard over het hele warp-venster: bij een doelwissel draait de capsule dan nog terwijl de slag al
# recht vooruit gaat. Met deze instellingen is de draai klaar aan het einde van de aanloop, het moment waarop het eerste
# raakvenster opent.
#   - WarpRotationTimeMultiplier: de engine draait elke frame het deel dt / (resterende venstertijd x multiplier) van
#     wat nog te draaien is. Zonder grens rest na de aanloop nog ((T - aanloop) / T) ^ (1 / multiplier) van de hoek; de
#     multiplier volgt uit EARLY_TURN_REMAINING.
#   - WarpMaxRotationRate (alleen met de methode SlerpWithClampedRate): het vangnet. Zonder grens zou een draai van
#     180 graden in de eerste frame al tientallen graden doen. De grens laat 180 graden passen in een deel van de aanloop.
# De twee werken op elkaar in: een grote draai loopt eerst een tijd op de grens en begint pas daarna uit te lopen, dus
# er rest meer dan EARLY_TURN_REMAINING. De waarden hieronder zijn gemeten met RealEarlyTurnOnTargetSwitch. Met 0,03
# en 0,85 stond slag 3 (aanloop 0,25 s) op een doelwit op 180 graden nog 12,6 graden naast het doelwit als de slag
# vertrok; met 0,01 en 0,75 is dat 5 graden, en bij 90 graden minder dan 1. De gemeten rest ligt daarmee op 0,7 tot
# 2,8 procent van de hoek, niet op 1 procent: EARLY_TURN_REMAINING is een mikpunt, de test en de narekening hieronder
# zijn de bewaking.
# Draai-aanvallen (met een hoek- of kantvoorwaarde) houden de standaard: hun draai zit in de animatie, Skew Warp draait
# hoogstens 22,5 graden bij, en RealTurnAttackPerSector bewaakt hun draaisnelheid.
EARLY_TURN_REMAINING = 0.01
# De aanloop is hoogstens dit deel van het warp-venster: daarna moet er venster overblijven om de multiplier uit te rekenen.
EARLY_TURN_MAX_WINDOW_FRACTION = 0.8
# De grens op de draaisnelheid laat 180 graden passen in dit deel van de aanloop.
EARLY_TURN_RATE_FRACTION = 0.75
# Bovengrens (graden per seconde) voor die draaisnelheid. Een aanval met een korte aanloop zou anders ongemerkt een heel
# hoge grens krijgen (0,15 s aanloop geeft 1600 graden per seconde). De hoogste waarde nu is 960 (slag 3).
EARLY_TURN_MAX_RATE = 1000.0
# Het script speelt de draai van de engine na (predicted_remaining) en weigert een aanval die na de aanloop nog meer
# dan dit (graden) naast een doelwit op 180 graden staat. Dezelfde grens als RealEarlyTurnOnTargetSwitch.
EARLY_TURN_MAX_REMAINING_DEGREES = 7.0
# De formule hierboven geldt alleen als de engine de draai lineair toevoegt (AddRotationEasingFunc, experimenteel in
# UE 5.9). Het script zet en controleert die waarde.
WARP_ROTATION_EASING = "LINEAR"
DEFAULT_WARP_ROTATION = ("SLERP", 1.0, 0.0)

# De drie slagen. Bot en tijden komen uit een meting van de animaties (per 1/60 s: positie en snelheid van handen en
# voeten, en hun afstand tot de capsule van de pop, voor verschillende startafstanden):
#   MM_Attack_01: een rechtse hoek (hand_r, snelst op 0,33-0,43 s) midden in de uitval. Van dichtbij raakt de hoek
#     zelf (vanaf 0,38 s); van verder komt de vuist pas binnen bereik als de uitval uitloopt (0,67-0,79 s).
#   MM_Attack_02: een linkse stoot (hand_l, snelst op 0,37-0,47 s) die tot in de as van de pop reikt.
#   MM_Attack_03: een hoge trap met foot_r (0,30-0,43 s, valt neer tot 0,73 s) op de plek, daarna een uitval van
#     216 cm met een linkse stoot (hand_l, 0,60-0,83 s). Van dichtbij raakt de trap, van verder de stoot of de vuist
#     aan het einde van de uitval. Daarom twee raakvensters, na elkaar, op twee botten.
#     In Play in Editor trok de voet-IK van ABP_Unarmed (Control Rig na de DefaultSlot) de voet omlaag: foot_r kwam
#     niet hoger dan 39 cm en raakte niet. Daarom de curve DISABLE_FOOT_IK_CURVE in elke aanvalsmontage (zie
#     setup_player_foot_ik).
# Raakvensters sluiten voor het uitfaden; het combovenster begint na het laatste raakvenster en loopt tot het uitfaden.
# Dichtste nadering van het bot dat raakt tot de capsule van de pop (meting van dit script, 90/150/250/300/400/600 cm):
#   AM_Attack_01 hand_r: -38,2 / 0,5 / 15,7 / 15,7 / 15,7 / 15,7 cm (straal 30, eis hoogstens 22).
#   AM_Attack_02 hand_l: -39,8 / -39,9 / -39,4 / -39,4 / -39,4 / -39,4 cm (straal 20, eis hoogstens 12).
#   AM_Attack_Kimodo_01 hand_l: -7,5 cm op elke afstand (straal 20, eis hoogstens 12).
#   AM_Attack_03 foot_r van dichtbij: -22,4 / -21,8 cm (straal 20); hand_l van ver: 16,1 / 16,3 / 16,4 / 16,4 cm
#     (straal 25, eis hoogstens 17: de krapste). Negatief: binnen de capsule.
# De tests op de echte assets melden de afstand in de frame van de eerste treffer; die ligt altijd net onder de straal.
ATTACK_01 = {
    "montage": "AM_Attack_01",
    "animation": f"{ANIMS}/Unarmed/Attack/MM_Attack_01",
    "damage": 10.0,
    # Van ver komt de vuist pas laat binnen bereik (met straal 25: 0,77-0,80 s). Straal 30 laat ze vroeger raken,
    # zodat er marge blijft tot het venster sluit op 0,85 s. Later sluiten kan niet: het combovenster (0,85-0,90
    # s) moet lang genoeg blijven om ook bij een trage frame niet weg te vallen.
    "hit_windows": [("hand_r", 0.30, 0.85, 30.0)],
}
ATTACK_02 = {
    "montage": "AM_Attack_02",
    "animation": f"{ANIMS}/Unarmed/Attack/MM_Attack_02",
    "damage": 10.0,
    "hit_windows": [("hand_l", 0.30, 0.55, 20.0)],
}
# De stoot die Kimodo genereerde (Tools/EditorScripts/kimodo_aanval.py, recept "natuurlijk", docs/specs/kimodo-proef.md).
# 1,3 s lang; de root legt 90 cm af van 0 tot 0,5 s, de hand gaat het snelst vooruit op 0,47 s en reikt het verst op
# 0,6 s. hand_l raakt op 0,433 s van 90 cm en op 0,467 s van 600 cm. Het venster opent 0,1 s voor de frame waarin de
# hand het snelst is en sluit 0,053 s na de laatste treffer: de krapste marge van de combo (eis HIT_MARGIN, 0,05 s).
# Blijft deze slag, laat het venster dan sluiten op 0,55 s zoals bij AM_Attack_02 (docs/specs/kimodo-proef.md).
ATTACK_KIMODO_01 = {
    "montage": "AM_Attack_Kimodo_01",
    "animation": "/Game/Combat/Animations/AS_Attack_Kimodo_01",
    "damage": 10.0,
    "hit_windows": [("hand_l", 0.40, 0.52, 20.0)],
}
ATTACK_03 = {
    "montage": "AM_Attack_03",
    "animation": f"{ANIMS}/Unarmed/Attack/MM_Attack_03",
    "damage": 20.0,
    "hit_windows": [("foot_r", 0.25, 0.70, 20.0), ("hand_l", 0.70, 1.38, 25.0)],
}

# De openingsaanval van ver (fase 3): een sprong die landt in een rechtse hoek. opener_aanval.py bakt de animatie uit
# MM_Dash en MM_Attack_01; het recept en de meting staan daar. 1,333 s lang; de root legt 500 cm af van 0 tot 0,733 s
# en staat daarna stil, en op 0,733 s reikt de vuist het verst (92 cm voor de root). Skew Warp schaalt de sprong naar
# de echte afstand, dus de vuist raakt op elke afstand op hetzelfde moment: als het personage aankomt.
#   stand_off: eigen eindafstand (cm). Op 110 cm komt de vuist 23 cm van de as van de pop, op de borst; op de 90 cm
#     van de andere slagen zou ze door de pop gaan.
#   min_distance: de aanval speelt alleen voor een doelwit vanaf deze afstand (cm). Dichterbij wordt de sprong een
#     hupje met dezelfde hoogte.
ATTACK_OPENER_01 = {
    "montage": "AM_Attack_Opener_01",
    "animation": "/Game/Combat/Animations/AS_Attack_Opener_01",
    "damage": 10.0,
    "hit_windows": [("hand_r", 0.60, 0.85, 20.0)],
    "stand_off": 110.0,
    "min_distance": 300.0,
}

# De draai-aanvallen (fase 3, docs/specs/fase-3-draaien.md): een draai op de plek uit de Game Animation Sample die
# overvloeit in MM_Attack_01. draai_aanval.py bakt de animaties; de slag begint 0,2 s later, dus het raakvenster van
# ATTACK_01 schuift 0,2 s op. Per hoekvak van 45 graden een variant, zodat Skew Warp hoogstens 22,5 graden bijdraait.
# Van ver (vanaf de min_distance van de opener) speelt de opener; de draai-aanvallen zijn voor dichtbij.
#   min_angle, max_angle: hoek (graden) tussen de kijkrichting en het doelwit. side: LEFT, RIGHT of ontbreekt.
TURN_ATTACKS = [
    {
        "montage": f"AM_Attack_Turn_{angle:03d}_{side}",
        "animation": f"/Game/Combat/Animations/AS_Attack_Turn_{angle:03d}_{side}",
        "damage": 10.0,
        "hit_windows": [("hand_r", 0.50, 1.05, 30.0)],
        "min_angle": low,
        "max_angle": high,
        "max_distance": 300.0,
        **({"side": "LEFT" if side == "L" else "RIGHT"} if angle < 180 else {}),
    }
    for angle, side, low, high in (
        (180, "L", 157.5, 180.0),
        (135, "L", 112.5, 157.5),
        (135, "R", 112.5, 157.5),
        (90, "L", 67.5, 112.5),
        (90, "R", 67.5, 112.5),
        (45, "L", 22.5, 67.5),
        (45, "R", 22.5, 67.5),
    )
]

# Slag 2 van de combo. Terug naar de templateslag: zet hier ATTACK_02 in plaats van ATTACK_KIMODO_01. Meer hoeft niet:
# SPARE_ATTACKS volgt vanzelf, en de montage die niet gekozen is, blijft bestaan en bijgehouden.
SECOND_STRIKE = ATTACK_KIMODO_01

# De combo: dit komt in DA_Moveset_Unarmed. Per stap de aanvallen van specifiek naar algemeen: de eerste waarvan de
# voorwaarden (min_distance, max_distance) kloppen, speelt; de algemeenste staat onderaan en heeft geen voorwaarden.
# Stap 2 houdt van ver zijn eigen trap: AM_Attack_03 heeft zelf een uitval van 216 cm.
COMBO = [
    [*TURN_ATTACKS, ATTACK_OPENER_01, ATTACK_01],
    [ATTACK_OPENER_01, SECOND_STRIKE],
    [ATTACK_03],
]
# Elke aanval uit de combo, één keer.
ATTACKS = []
for _step in COMBO:
    for _attack in _step:
        if not any(_attack is known for known in ATTACKS):
            ATTACKS.append(_attack)
# Aanvalsmontages die het script bijhoudt (vensters, curve, meting) maar die niet in de moveset staan: de tweede slag
# die niet gekozen is. Zo blijft AM_Attack_02 klaar om terug te zetten.
SPARE_ATTACKS = [attack for attack in (ATTACK_02, ATTACK_KIMODO_01) if attack is not SECOND_STRIKE]

# Reacties van de pop. De reacties uit de template staan in de map Rifle en hebben een geweerhouding (beide handen op
# borsthoogte voor het lichaam). Front_Hvy_01 en Back_Med_01 bewegen het bovenlijf het duidelijkst.
HIT_REACTIONS = {
    "FRONT": ("AM_HitReact_Front", f"{ANIMS}/Rifle/HitReact/MM_HitReact_Front_Hvy_01"),
    "BACK": ("AM_HitReact_Back", f"{ANIMS}/Rifle/HitReact/MM_HitReact_Back_Med_01"),
}
DEFEATS = {
    "FRONT": ("AM_Death_Front", f"{ANIMS}/Death/MM_Death_Front_01"),
    "BACK": ("AM_Death_Back", f"{ANIMS}/Death/MM_Death_Back_01"),
    "LEFT": ("AM_Death_Left", f"{ANIMS}/Death/MM_Death_Left_01"),
    "RIGHT": ("AM_Death_Right", f"{ANIMS}/Death/MM_Death_Right_01"),
}
HIT_REACTION_BLEND_IN = 0.1
DEFEAT_BLEND_IN = 0.15
# Bij het rechtstaan stopt de code de nederlaagmontage met deze blend-out-tijd: de overgang naar rechtstaan.
DEFEAT_BLEND_OUT = 0.5

# Meting van de raakvensters. De maten zelf leest measurements() uit de standaardobjecten.
MEASURE_START_DISTANCES = [90.0, 150.0, 250.0, 300.0, 400.0]  # plus MaxWarpDistance
MEASURE_STEP = 1.0 / 120.0
# De eerste treffer moet zoveel (s) voor het einde van zijn raakvenster vallen; anders is het venster te krap.
HIT_MARGIN = 0.05
# Het bot dat raakt, moet zoveel (cm) binnen de straal van zijn raakvenster komen: zijn dichtste afstand tot de capsule
# van de pop is hoogstens straal min dit. Anders laat een kleine afwijking (warp, framestap, voet-IK) de slag missen.
REACH_MARGIN = 8.0

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
anim_library = unreal.AnimationLibrary

# Pakketten die deze run bewaarde.
saved_packages = []
# Per aanvalsmontage: de vensters en de meting van deze run (ook in een proefrun), om terug te lezen.
measured_report = {}
# Proefrun (main(..., dry_run=True)): alleen melden wat zou veranderen, niets wijzigen of bewaren.
dry_run_state = {"enabled": False, "differences": []}


def r(value):
    return round(float(value), DECIMALS)


def load(path):
    asset = asset_library.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Asset ontbreekt: {path}")
    return asset


def path_of(asset):
    return asset.get_path_name() if asset else None


class DryRunStop(Exception):
    """Een proefrun stopt bij een ontbrekend asset: ze maakt het niet, en wat volgt hangt ervan af."""


def ensure_asset(directory, name, asset_class, factory):
    """Geeft (asset, nieuw) terug. Een nieuw asset moet altijd bewaard worden."""
    path = f"{directory}/{name}"
    if asset_library.does_asset_exist(path):
        return load(path), False
    if dry_run_state["enabled"]:
        report_change(path, "ontbreekt en zou gemaakt worden")
        raise DryRunStop(path)
    asset = asset_tools.create_asset(name, directory, asset_class, factory)
    if asset is None:
        raise RuntimeError(f"Kon {path} niet maken")
    unreal.log(f"Gemaakt: {path}")
    return asset, True


def measurements():
    """De maten voor de meting van de raakvensters, uit de standaardobjecten: AttackStandOffDistance en
    MaxWarpDistance van het RRCombatComponent op de speler, de capsule van de pop (radius, half_height) en de
    capsulestraal van de speler (player_radius)."""
    player = unreal.get_default_object(load(PLAYER_BLUEPRINT).generated_class())
    combat = player.get_editor_property("combat")
    player_capsule = player.get_editor_property("capsule_component")
    capsule = unreal.get_default_object(load(DUMMY_BLUEPRINT).generated_class()).get_editor_property("capsule")
    if combat is None or capsule is None or player_capsule is None:
        raise RuntimeError(f"Geen combat-component of capsule op {PLAYER_BLUEPRINT}, of geen capsule op {DUMMY_BLUEPRINT}")
    return {
        "stand_off": float(combat.get_editor_property("attack_stand_off_distance")),
        "max_warp": float(combat.get_editor_property("max_warp_distance")),
        "radius": float(capsule.get_scaled_capsule_radius()),
        "half_height": float(capsule.get_scaled_capsule_half_height()),
        "player_radius": float(player_capsule.get_scaled_capsule_radius()),
    }


def make_writable(asset):
    """Git LFS zet .uasset na een commit op alleen-lezen (lockable). Bewaren faalt dan."""
    package = asset.get_outermost().get_name()
    if not package.startswith("/Game/"):
        raise RuntimeError(f"Onverwacht pakket: {package}")
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    for extension in (".uasset", ".umap"):
        path = os.path.join(content_dir, package[len("/Game/"):] + extension)
        if os.path.exists(path):
            os.chmod(path, os.stat(path).st_mode | stat.S_IWRITE)


def ensure_not_playing():
    """Bewaren tijdens (of vlak na) Play in Editor kan de editor laten wachten op een venster dat niemand ziet."""
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Play in Editor loopt: stop het voor je dit script draait")
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError("Er bestaat nog een spelwereld (Play in Editor stopt nog): probeer het zo opnieuw")


def save(asset):
    ensure_not_playing()
    make_writable(asset)
    if not asset_library.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError(f"Kon {asset.get_path_name()} niet bewaren")
    saved_packages.append(asset.get_outermost().get_name())


def report_difference(label, current, desired):
    """True als er iets verschilt; dan staat in het log wat."""
    if current == desired:
        unreal.log(f"Klopt al: {label}")
        return False
    if isinstance(current, dict) and isinstance(desired, dict):
        keys = sorted(set(current) | set(desired))
        details = "; ".join(
            f"{key}: nu {current.get(key)}, moet {desired.get(key)}" for key in keys if current.get(key) != desired.get(key)
        )
    else:
        details = f"nu {current}, moet {desired}"
    return report_change(label, details)


def report_change(label, details):
    """Meldt een wijziging. In een proefrun wordt ze alleen onthouden en geeft dit False: niets wijzigen."""
    if dry_run_state["enabled"]:
        unreal.log(f"Zou wijzigen: {label}: {details}")
        dry_run_state["differences"].append(f"{label}: {details}")
        return False
    unreal.log(f"Wijzigen: {label}: {details}")
    return True


def verify(label, current, desired):
    if current != desired:
        raise RuntimeError(f"{label} staat na het wijzigen niet zoals het moet: {current} in plaats van {desired}")


def compile_blueprint(blueprint):
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    status = blueprint.get_editor_property("status")
    if status not in (unreal.BlueprintStatus.BS_UP_TO_DATE, unreal.BlueprintStatus.BS_UP_TO_DATE_WITH_WARNINGS):
        raise RuntimeError(f"{blueprint.get_path_name()} compileert niet: {status}")
    if status == unreal.BlueprintStatus.BS_UP_TO_DATE_WITH_WARNINGS:
        unreal.log_warning(f"{blueprint.get_path_name()} compileert met waarschuwingen")


def is_compiled(blueprint):
    return blueprint.get_editor_property("status") in (
        unreal.BlueprintStatus.BS_UP_TO_DATE,
        unreal.BlueprintStatus.BS_UP_TO_DATE_WITH_WARNINGS,
    )


def ensure_compiled(blueprint):
    """Compileert een ongewijzigde Blueprint als dat nodig is, zonder te bewaren: compileren verandert het asset niet.
    Blijft het pakket daarna vuil, dan meldt main dat."""
    if not is_compiled(blueprint):
        if dry_run_state["enabled"]:
            report_change(blueprint.get_path_name(), "niet gecompileerd")
            return
        unreal.log(f"Compileren (niet gewijzigd): {blueprint.get_path_name()}")
        compile_blueprint(blueprint)


def reset_notify_track(montage, track_name):
    """Begin met een leeg spoor, zodat er na een wijziging geen oude vensters blijven staan."""
    if track_name in [str(name) for name in anim_library.get_animation_notify_track_names(montage)]:
        anim_library.remove_animation_notify_track(montage, track_name)
    anim_library.add_animation_notify_track(montage, track_name)


def notify_states(montage, track_name):
    """De vensters op een spoor als (begin, duur, venster), of None als het spoor ontbreekt."""
    if track_name not in [str(name) for name in anim_library.get_animation_notify_track_names(montage)]:
        return None
    states = []
    for event in anim_library.get_animation_notify_events_for_track(montage, track_name):
        state = event.get_editor_property("notify_state_class")
        states.append(
            (
                r(anim_library.get_anim_notify_event_trigger_time(event)),
                r(anim_library.get_anim_notify_event_duration(event)),
                state,
            )
        )
    return sorted(states, key=lambda item: item[0])


def make_montage(name, animation):
    factory = unreal.AnimMontageFactory()
    factory.set_editor_property("source_animation", animation)
    factory.set_editor_property("target_skeleton", animation.get_editor_property("skeleton"))
    return ensure_asset(MONTAGE_DIR, name, unreal.AnimMontage, factory)


def montage_source(montage):
    """Slotnaam en bronanimaties van een montage met één slot."""
    tracks = montage.get_editor_property("slot_anim_tracks")
    return [
        (
            str(track.get_editor_property("slot_name")),
            [
                path_of(segment.get_editor_property("anim_reference"))
                for segment in track.get_editor_property("anim_track").get_editor_property("anim_segments")
            ],
        )
        for track in tracks
    ]


def check_montage_source(montage, animation):
    source = montage_source(montage)
    if source != [(MONTAGE_SLOT, [animation.get_path_name()])]:
        raise RuntimeError(
            f"{montage.get_path_name()} speelt {source}, niet {animation.get_path_name()} in {MONTAGE_SLOT}. "
            "Verwijder de montage, dan maakt het script ze opnieuw."
        )


def blend_time(montage, property_name):
    return r(montage.get_editor_property(property_name).get_editor_property("blend_time"))


def set_blend_time(montage, property_name, value):
    blend = montage.get_editor_property(property_name)
    blend.set_editor_property("blend_time", value)
    montage.set_editor_property(property_name, blend)


def foot_ik_curve(montage):
    curve_type = unreal.RawCurveTrackTypes.RCT_FLOAT
    if not anim_library.does_curve_exist(montage, DISABLE_FOOT_IK_CURVE, curve_type):
        return None
    times, values = anim_library.get_float_keys(montage, DISABLE_FOOT_IK_CURVE)
    return (tuple(r(time) for time in times), tuple(r(value) for value in values))


def set_foot_ik_curve(montage, length):
    curve_type = unreal.RawCurveTrackTypes.RCT_FLOAT
    if anim_library.does_curve_exist(montage, DISABLE_FOOT_IK_CURVE, curve_type):
        anim_library.remove_curve(montage, DISABLE_FOOT_IK_CURVE, False)
    anim_library.add_curve(montage, DISABLE_FOOT_IK_CURVE, curve_type, False)
    anim_library.add_float_curve_keys(montage, DISABLE_FOOT_IK_CURVE, [0.0, length], [1.0, 1.0])


# --- Nederlaaganimaties ---------------------------------------------------------------------------------------------


def enable_defeat_root_motion():
    """De MM_Death_* uit de template verplaatsen hun root 1,3 tot 2,2 m, maar hebben root motion uit. Dan blijft die
    verplaatsing in de pose en schuift de pop weg van haar capsule. Met root motion aan haalt de montage de verplaatsing
    uit de pose (Root Motion from Montages Only), en omdat de pop geen Character is, past niets ze toe."""
    for _, animation_path in DEFEATS.values():
        animation = load(animation_path)
        if not report_difference(f"root motion op {animation_path}", animation.get_editor_property("enable_root_motion"), True):
            continue
        animation.set_editor_property("enable_root_motion", True)
        save(animation)


# --- Aanvalsmontages ------------------------------------------------------------------------------------------------


def warp_rotation(attack, warp_end):
    """(methode, WarpRotationTimeMultiplier, WarpMaxRotationRate) voor het warp-venster van een aanval: vroeg draaien,
    behalve voor een draai-aanval. De aanloop eindigt waar het eerste raakvenster opent."""
    if any(key in attack for key in ("min_angle", "max_angle", "side")):
        return DEFAULT_WARP_ROTATION
    run_up = min(min(start for _, start, _, _ in attack["hit_windows"]), EARLY_TURN_MAX_WINDOW_FRACTION * warp_end)
    if run_up <= 0.0:
        return DEFAULT_WARP_ROTATION
    multiplier = r(math.log(1.0 - run_up / warp_end) / math.log(EARLY_TURN_REMAINING))
    rate = round(min(180.0 / (EARLY_TURN_RATE_FRACTION * run_up), EARLY_TURN_MAX_RATE), 0)
    remaining = predicted_remaining(180.0, warp_end, run_up, multiplier, rate)
    if remaining > EARLY_TURN_MAX_REMAINING_DEGREES:
        raise RuntimeError(
            f"{attack['montage']}: na een aanloop van {run_up:.2f} s staat de aanvaller volgens de narekening nog "
            f"{remaining:.1f} graden naast een doelwit op 180 graden (grens {EARLY_TURN_MAX_REMAINING_DEGREES:.0f}), met "
            f"{rate:.0f} graden per seconde. Laat het eerste raakvenster later openen, of verhoog EARLY_TURN_MAX_RATE"
        )
    return ("SLERP_WITH_CLAMPED_RATE", multiplier, rate)


def predicted_remaining(angle, warp_end, run_up, multiplier, rate, step=ROOT_MOTION_SAMPLE_STEP):
    """Hoek (graden) die na de aanloop nog te draaien is, voor een doelwit dat bij de start op `angle` graden staat.
    Speelt URootMotionModifier_Warp na (RootMotionModifier.cpp, SlerpWithClampedRate met lineaire easing): elke frame
    het deel step / (resterende venstertijd x multiplier) van de resterende hoek, begrensd op rate x step. Bij 60
    beelden per seconde; bij minder beelden rest er minder. Een schatting: de test meet 1 tot 2 graden meer."""
    time = 0.0
    while time < run_up - 1e-9:
        alpha = min(1.0, step / ((warp_end - time) * multiplier))
        angle -= min(angle * alpha, rate * step)
        time += step
    return angle


def early_turn_prediction(attack, warp_end, rotation):
    """Voor het rapport: de voorspelde resthoek (graden) na de aanloop, voor een doelwit op 90 en op 180 graden. None
    voor een draai-aanval."""
    method, multiplier, rate = rotation
    if method != "SLERP_WITH_CLAMPED_RATE":
        return None
    run_up = min(min(start for _, start, _, _ in attack["hit_windows"]), EARLY_TURN_MAX_WINDOW_FRACTION * warp_end)
    return {angle: round(predicted_remaining(float(angle), warp_end, run_up, multiplier, rate), 1) for angle in (90, 180)}


def desired_warp_state(warp_end, rotation):
    """Het warp-venster zoals attack_montage_state het beschrijft."""
    method, multiplier, rate = rotation
    return [(0.0, r(warp_end), "AnimNotifyState_MotionWarping", WARP_MODIFIER_CLASS, WARP_TARGET_NAME, method, r(multiplier), r(rate), WARP_ROTATION_EASING)]


def add_warp_window(montage, warp_end, rotation):
    """Zet het warp-venster van 0 tot warp_end op een leeg spoor, met de draai-instellingen uit warp_rotation."""
    method, multiplier, rate = rotation
    reset_notify_track(montage, WARP_TRACK_NAME)
    warp = anim_library.add_animation_notify_state_event(
        montage, WARP_TRACK_NAME, 0.0, warp_end, unreal.AnimNotifyState_MotionWarping
    )
    modifier = warp.get_editor_property("root_motion_modifier")
    modifier.set_editor_property("warp_target_name", WARP_TARGET_NAME)
    modifier.set_editor_property("rotation_method", getattr(unreal.MotionWarpRotationMethod, method))
    modifier.set_editor_property("warp_rotation_time_multiplier", multiplier)
    modifier.set_editor_property("warp_max_rotation_rate", rate)
    modifier.set_editor_property("add_rotation_easing_func", getattr(unreal.AlphaBlendOption, WARP_ROTATION_EASING))
    return warp


def find_root_motion_end(animation):
    """Tijdstip (s) waarna de animatie het personage niet meer verplaatst."""
    length = anim_library.get_sequence_length(animation)
    total = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, length).translation
    time = length
    while time > ROOT_MOTION_SAMPLE_STEP:
        earlier = time - ROOT_MOTION_SAMPLE_STEP
        moved = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, earlier).translation
        if not moved.is_near_equal(total, 0.1):
            break
        time = earlier
    return time


def distance_to_dummy_capsule(forward, side, height, dummy_forward, sizes):
    """Afstand (cm) van een punt tot het oppervlak van de capsule van de pop. Negatief: binnen de capsule.
    Coördinaten in de ruimte van de mesh van de aanvaller: vooruit, opzij, hoogte boven de vloer."""
    radius = sizes["radius"]
    bottom = radius
    top = 2.0 * sizes["half_height"] - radius
    nearest_height = min(max(height, bottom), top)
    return math.sqrt((forward - dummy_forward) ** 2 + side**2 + (height - nearest_height) ** 2) - radius


def bone_track(animation, bone, start, end):
    """Per stap in [start, end]: (tijdstip, root, bot), in de ruimte van de mesh, zonder warp."""
    evaluation = unreal.AnimPoseEvaluationOptions()
    evaluation.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
    evaluation.set_editor_property("extract_root_motion", False)
    space = unreal.AnimPoseSpaces.WORLD
    track = []
    time = start
    while time <= end + 1e-6:
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(animation, time, evaluation)
        root = unreal.AnimPoseExtensions.get_bone_pose(pose, "root", space).translation
        point = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, space).translation
        track.append((time, root, point))
        time += MEASURE_STEP
    return track


def window_distances(track, warp_scale, start_distance, sizes, direction=(0.0, 1.0)):
    """Per stap: (tijdstip, afstand van het bot tot de capsule van de pop).

    direction: horizontale eenheidsvector (x, y) in de ruimte van de mesh waarlangs de pop staat. De mesh van de
    mannequin kijkt langs +Y; een draai-aanval verplaatst zich in de nieuwe kijkrichting."""
    dx, dy = direction
    distances = []
    for time, root, point in track:
        # De root draagt de root motion van de animatie; de warp schaalt die langs direction.
        root_forward = root.x * dx + root.y * dy
        root_side = root.x * dy - root.y * dx
        forward = root_forward * warp_scale + (point.x * dx + point.y * dy - root_forward)
        side = root_side * warp_scale + (point.x * dy - point.y * dx - root_side)
        distances.append((time, distance_to_dummy_capsule(forward, side, point.z, start_distance, sizes)))
    return distances


def measure_first_hit(animation, hit_windows, warp_end, start_distance, sizes, tracks=None):
    """De eerste treffer als dict (time, bone, end, radius, closest), of None. closest is de dichtste afstand (cm) van
    het bot dat raakt tot de capsule, over zijn hele raakvenster.

    De pop staat in de richting waarin de aanval zich verplaatst, start_distance van hem. Het warp-venster schaalt de root motion zo dat de
    aanvaller op AttackStandOffDistance van de pop eindigt (Skew Warp, benaderd als een rechte lijn). tracks: een
    cache van bone_track per raakvenster, want de pose hangt niet af van de startafstand."""
    # De pop staat in de richting waarin de animatie zich verplaatst (recht vooruit, of na de draai van een draai-aanval).
    moved = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, warp_end).translation
    total = math.hypot(moved.x, moved.y)
    direction = (moved.x / total, moved.y / total) if total > 1.0 else (0.0, 1.0)
    warp_scale = (start_distance - sizes["stand_off"]) / total if total > 1.0 else 0.0
    tracks = {} if tracks is None else tracks
    # De raakvensters overlappen niet: het eerste dat raakt, in volgorde van tijd, geeft de eerste treffer.
    for bone, start, end, radius in sorted(hit_windows, key=lambda window: window[1]):
        key = (bone, start, end)
        if key not in tracks:
            tracks[key] = bone_track(animation, bone, start, end)
        distances = window_distances(tracks[key], warp_scale, start_distance, sizes, direction)
        hit = next((time for time, distance in distances if distance < radius), None)
        if hit is not None:
            closest = min(distance for _, distance in distances)
            return {"time": hit, "bone": bone, "end": end, "radius": radius, "closest": closest}
    return None


def measure_distances(attack, sizes):
    """De startafstanden (cm) waarop een aanval gemeten wordt: de vaste reeks en MaxWarpDistance, binnen het bereik van
    de aanval, plus de grenzen van dat bereik zelf."""
    low = attack.get("min_distance", 0.0)
    high = attack.get("max_distance", 0.0) or sizes["max_warp"]
    distances = [distance for distance in MEASURE_START_DISTANCES + [sizes["max_warp"]] if low <= distance <= high]
    for edge in (low, high):
        if edge > 0.0 and edge not in distances:
            distances.append(edge)
    return sorted(distances)


def attack_montage_state(montage):
    """Wat er nu in een aanvalsmontage staat, in dezelfde vorm als desired_attack_state."""

    def describe(track_name, describe_state):
        states = notify_states(montage, track_name)
        return None if states is None else [(start, duration, *describe_state(state)) for start, duration, state in states]

    def warp(state):
        modifier = state.get_editor_property("root_motion_modifier") if state else None
        return (
            state.get_class().get_name() if state else None,
            modifier.get_class().get_name() if modifier else None,
            str(modifier.get_editor_property("warp_target_name")) if modifier else None,
            modifier.get_editor_property("rotation_method").name if modifier else None,
            r(modifier.get_editor_property("warp_rotation_time_multiplier")) if modifier else None,
            r(modifier.get_editor_property("warp_max_rotation_rate")) if modifier else None,
            modifier.get_editor_property("add_rotation_easing_func").name if modifier else None,
        )

    def hit(state):
        if not isinstance(state, unreal.RRAnimNotifyState_HitWindow):
            return (state.get_class().get_name() if state else None,)
        return (str(state.get_editor_property("socket_name")), r(state.get_editor_property("radius")))

    def combo(state):
        return (state.get_class().get_name() if state else None,)

    return {
        "warp": describe(WARP_TRACK_NAME, warp),
        "hit": describe(HIT_TRACK_NAME, hit),
        "combo": describe(COMBO_TRACK_NAME, combo),
        "blend_out": blend_time(montage, "blend_out"),
        "auto_blend_out": montage.get_editor_property("enable_auto_blend_out"),
        "blend_out_trigger_time": r(montage.get_editor_property("blend_out_trigger_time")),
        "curve": foot_ik_curve(montage),
    }


def setup_attack_montage(attack, sizes):
    # Eerst alles wat alleen van de animatie en van ATTACKS afhangt (regels, vensters, meting), dan pas de montage: zo
    # meet ook een proefrun een aanval waarvan de montage nog niet bestaat.
    animation = load(attack["animation"])
    length = anim_library.get_sequence_length(animation)

    # Dezelfde regels als RealMovesetIsComplete: root motion aan, en in het warp-venster legt de animatie zelf minstens
    # één capsulestraal van de speler af. Anders schuift Skew Warp het personage zelf naar het doelwit en stappen de
    # voeten niet mee.
    if not animation.get_editor_property("enable_root_motion"):
        raise RuntimeError(f"{attack['animation']} heeft root motion uit: zet ze aan op de animatie")
    warp_end = find_root_motion_end(animation)
    if warp_end <= ROOT_MOTION_SAMPLE_STEP:
        raise RuntimeError(f"{attack['animation']} heeft geen root motion om te warpen")
    warp_travel = unreal.MotionWarpingUtilities.extract_root_motion_from_animation(animation, 0.0, warp_end).translation
    warp_travel = math.hypot(warp_travel.x, warp_travel.y)
    if warp_travel < sizes["player_radius"]:
        raise RuntimeError(
            f"{attack['animation']} legt in het warp-venster (0.00-{warp_end:.2f} s) zelf {warp_travel:.1f} cm af, minder "
            f"dan de capsulestraal van de speler ({sizes['player_radius']:.0f} cm): ze blijft ter plaatse"
        )

    # De montage faadt pas uit na het warp-venster: tijdens het uitfaden telt haar root motion maar deels mee. Hangt
    # alleen af van de animatie, niet van wat er al staat: een foute waarde wordt hersteld.
    blend_out = min(MAX_ATTACK_BLEND_OUT, max(0.0, length - warp_end - BLEND_OUT_MARGIN))
    blend_out_start = length - blend_out

    # Raakvensters: één per bot tegelijk, en dicht voor het uitfaden, want daar eindigt de aanval.
    last_hit_end = 0.0
    for bone, start, end, _ in attack["hit_windows"]:
        if not 0.0 <= start < end <= blend_out_start:
            raise RuntimeError(
                f"Raakvenster {bone} {start:.2f}-{end:.2f} s in {attack['montage']} moet sluiten voor het uitfaden "
                f"({blend_out_start:.2f} s)"
            )
        if start < last_hit_end:
            raise RuntimeError(f"Raakvensters in {attack['montage']} mogen elkaar niet overlappen")
        last_hit_end = end

    # Combovenster: opent als de slag aangekomen is (na het laatste raakvenster), loopt tot het uitfaden.
    combo_start = last_hit_end
    if combo_start >= blend_out_start:
        raise RuntimeError(f"Geen ruimte voor een combovenster in {attack['montage']}")
    # Een druk uit de buffer start de volgende slag zodra het combovenster opent; loopt de warp dan nog, dan komt het
    # personage niet aan (regel van RealMovesetIsComplete). Vergeleken op DECIMALS, zoals de vensters gezet worden.
    if r(combo_start) < r(warp_end):
        raise RuntimeError(
            f"Het combovenster van {attack['montage']} zou openen op {combo_start:.3f} s, voor het warp-venster eindigt "
            f"op {warp_end:.3f} s: laat het laatste raakvenster later sluiten"
        )

    # Raakt elk raakvenster de pop, van dichtbij (vervolgslag) tot de grootste warp-afstand, met marge tot het einde
    # van het venster? Alleen lezen, en voor er iets gewijzigd wordt: de meting hangt alleen af van de animatie en
    # van ATTACKS. Een aanval met een eigen eindafstand of een eigen bereik wordt daarmee gemeten.
    sizes = dict(sizes, stand_off=attack.get("stand_off", sizes["stand_off"]))
    report = []
    tracks = {}
    for start_distance in measure_distances(attack, sizes):
        hit = measure_first_hit(animation, attack["hit_windows"], warp_end, start_distance, sizes, tracks)
        if hit is None:
            raise RuntimeError(
                f"{attack['montage']} raakt de pop niet vanaf {start_distance:.0f} cm: pas de raakvensters aan"
            )
        if hit["end"] - hit["time"] < HIT_MARGIN - 1e-6:
            raise RuntimeError(
                f"{attack['montage']} raakt de pop vanaf {start_distance:.0f} cm pas op {hit['time']:.3f} s met "
                f"{hit['bone']}, minder dan {HIT_MARGIN:.2f} s voor het raakvenster sluit ({hit['end']:.2f} s): pas "
                "de raakvensters aan"
            )
        if hit["closest"] > hit["radius"] - REACH_MARGIN + 1e-6:
            raise RuntimeError(
                f"{attack['montage']}: {hit['bone']} komt vanaf {start_distance:.0f} cm hoogstens {hit['closest']:.1f} "
                f"cm van de capsule van de pop, bij straal {hit['radius']:.0f}. Dat is minder dan {REACH_MARGIN:.0f} cm "
                "binnen de straal: pas de raakvensters aan"
            )
        report.append(
            f"{start_distance:.0f} cm: {hit['bone']} op {hit['time']:.3f} s (venster tot {hit['end']:.2f} s), "
            f"dichtst {hit['closest']:.1f} cm bij straal {hit['radius']:.0f}"
        )

    rotation = warp_rotation(attack, warp_end)
    predicted = early_turn_prediction(attack, warp_end, rotation)
    measured_report[attack["montage"]] = {
        "stand_off": r(sizes["stand_off"]),
        "length": r(length),
        "warp": (0.0, r(warp_end)),
        "warp_rotation": rotation,
        "predicted_remaining_degrees": predicted,
        "warp_travel_cm": round(warp_travel, 1),
        "hit_windows": attack["hit_windows"],
        "combo": (r(combo_start), r(blend_out_start)),
        "blend_out": r(blend_out),
        "first_hits": report,
    }
    unreal.log(
        f"{attack['montage']}: lengte {length:.2f} s, warp 0.00-{warp_end:.2f} s ({warp_travel:.1f} cm), "
        f"uitfaden vanaf {blend_out_start:.2f} s, "
        f"raakvensters {[(b, s, e, rad) for b, s, e, rad in attack['hit_windows']]}, "
        f"combovenster {combo_start:.2f}-{blend_out_start:.2f} s, draai {rotation}, voorspelde rest {predicted}. "
        f"Eerste treffer per startafstand: {'; '.join(report)}"
    )

    montage, created = make_montage(attack["montage"], animation)
    check_montage_source(montage, animation)
    if r(anim_library.get_sequence_length(montage)) != r(length):
        raise RuntimeError(
            f"{montage.get_path_name()} duurt {anim_library.get_sequence_length(montage):.3f} s, de animatie {length:.3f} "
            "s. Verwijder de montage, dan maakt het script ze opnieuw."
        )

    desired = {
        "warp": desired_warp_state(warp_end, rotation),
        "hit": [(r(start), r(end - start), bone, r(radius)) for bone, start, end, radius in attack["hit_windows"]],
        "combo": [(r(combo_start), r(blend_out_start - combo_start), "RRAnimNotifyState_ComboWindow")],
        "blend_out": r(blend_out),
        "auto_blend_out": True,
        "blend_out_trigger_time": -1.0,
        "curve": ((0.0, r(length)), (1.0, 1.0)),
    }

    if report_difference(attack["montage"], attack_montage_state(montage), desired) or created:
        add_warp_window(montage, warp_end, rotation)

        set_blend_time(montage, "blend_out", blend_out)
        montage.set_editor_property("enable_auto_blend_out", True)
        montage.set_editor_property("blend_out_trigger_time", -1.0)

        reset_notify_track(montage, HIT_TRACK_NAME)
        for bone, start, end, radius in attack["hit_windows"]:
            window = anim_library.add_animation_notify_state_event(
                montage, HIT_TRACK_NAME, start, end - start, unreal.RRAnimNotifyState_HitWindow
            )
            window.set_editor_property("socket_name", bone)
            window.set_editor_property("radius", radius)

        reset_notify_track(montage, COMBO_TRACK_NAME)
        anim_library.add_animation_notify_state_event(
            montage, COMBO_TRACK_NAME, combo_start, blend_out_start - combo_start, unreal.RRAnimNotifyState_ComboWindow
        )

        # Voet-IK uit tijdens de aanval: curve op 1 over de hele montage.
        set_foot_ik_curve(montage, length)

        verify(attack["montage"], attack_montage_state(montage), desired)
        save(montage)
    return montage


# --- Voet-IK van de speler ------------------------------------------------------------------------------------------


# De Control Rig-node van de voet-IK in de template. Het script zet zijn eigenschappen met EditorToolset.ObjectToolset
# en de pin met BlueprintToolset, niet met de DSL-Edit: die herbouwt het hele AnimGraph.
FOOT_IK_NODE = f"{PLAYER_ANIM_BLUEPRINT}.ABP_Unarmed:AnimGraph.AnimGraphNode_ControlRig_0"
# In deze volgorde: eerst Curve-modus, want pas dan toont de node de pin AlphaCurveName.
FOOT_IK_PROPERTIES = {
    "Node.AlphaInputType": "Curve",
    "Node.AlphaScaleBiasClamp.Scale": -1.0,
    "Node.AlphaScaleBiasClamp.Bias": 1.0,
    "Node.AlphaCurveName": DISABLE_FOOT_IK_CURVE,
}


def foot_ik_configured(node):
    return (
        "`AlphaInputType` Curve" in node
        and f"`AlphaCurveName` {DISABLE_FOOT_IK_CURVE}" in node
        and "`AlphaScaleBiasClamp` (struct :`Scale` -1.0 :`Bias` 1.0)" in node
    )


async def foot_ik_pins(call_tool):
    """De invoerpinnen van de voet-IK-node, op naam. Stopt met een melding als de node niet bestaat."""
    node = unreal.find_object(None, FOOT_IK_NODE)
    if node is None or node.get_class().get_name() != "AnimGraphNode_ControlRig":
        raise RuntimeError(
            f"Geen Control Rig-node {FOOT_IK_NODE}. Heeft iemand de node in {PLAYER_ANIM_BLUEPRINT} vervangen of "
            "hernoemd? Zoek de naam met BlueprintToolset.FindNodes en pas FOOT_IK_NODE aan."
        )
    infos = await call_tool("BlueprintToolsets.BlueprintToolset.GetNodeInfos", nodes=[{"refPath": FOOT_IK_NODE}])
    if not infos:
        raise RuntimeError(f"GetNodeInfos gaf niets terug voor {FOOT_IK_NODE}")
    return {pin["name"]: pin for pin in infos[0]["inputPins"]}


async def read_foot_ik_node(call_tool):
    """De regel van de voet-IK-node in de DSL en de waarde in de pin AlphaCurveName."""
    current = await call_tool(
        "AnimBlueprintToolset.AnimBlueprintDslToolset.Read", assetPath=PLAYER_ANIM_BLUEPRINT, scope="AnimGraph"
    )
    control_rigs = [line for line in current["dsl"].splitlines() if "(`ControlRig`" in line]
    if len(control_rigs) != 1 or "CR_Mannequin_FootIK" not in control_rigs[0]:
        raise RuntimeError(f"Verwachtte één Control Rig-node met CR_Mannequin_FootIK in {PLAYER_ANIM_BLUEPRINT}")
    pin = (await foot_ik_pins(call_tool)).get("AlphaCurveName")
    return control_rigs[0], pin["value"] if pin else None


async def setup_player_foot_ik(call_tool):
    """De voet-IK (Control Rig CR_Mannequin_FootIK na de DefaultSlot in ABP_Unarmed) leest zijn alpha uit de curve
    DISABLE_FOOT_IK_CURVE. In Curve-modus gebruikt de node AlphaScaleBiasClamp (AlphaScaleBias geldt alleen voor de
    Float-modus, zie FAnimNode_ControlRig::Update_AnyThread): schaal -1 en bias 1 geven alpha 1 zonder curve en 0
    tijdens een aanval. Geen logica in het graph."""
    if call_tool is None:
        unreal.log_warning(f"Zonder Unreal MCP blijft de voet-IK van {PLAYER_ANIM_BLUEPRINT} zoals hij is")
        return
    abp = load(PLAYER_ANIM_BLUEPRINT)
    node, pin_value = await read_foot_ik_node(call_tool)
    if foot_ik_configured(node) and pin_value == DISABLE_FOOT_IK_CURVE:
        unreal.log(f"Klopt al: voet-IK van {PLAYER_ANIM_BLUEPRINT} volgt de curve {DISABLE_FOOT_IK_CURVE}")
        ensure_compiled(abp)
        return

    if not report_change(
        f"voet-IK van {PLAYER_ANIM_BLUEPRINT}",
        f"alpha uit de curve {DISABLE_FOOT_IK_CURVE} (nu: {node.strip()}; pin AlphaCurveName {pin_value})",
    ):
        return
    # Eén eigenschap per aanroep, in volgorde: de Curve-modus bouwt de pinnen van de node opnieuw op.
    for name, value in FOOT_IK_PROPERTIES.items():
        done = await call_tool(
            "EditorToolset.ObjectToolset.SetProperties",
            instance={"refPath": FOOT_IK_NODE},
            values=json.dumps({name: value}),
        )
        if not done:
            raise RuntimeError(f"Kon {name} niet zetten op {FOOT_IK_NODE}")
    # AlphaCurveName is een pin (PinShownByDefault): bij het compileren wint de waarde in de pin.
    pin = (await foot_ik_pins(call_tool)).get("AlphaCurveName")
    if pin is None:
        raise RuntimeError(f"{FOOT_IK_NODE} toont geen pin AlphaCurveName, ook niet in Curve-modus")
    await call_tool("BlueprintToolsets.BlueprintToolset.SetPinValue", pin=pin["pinId"], value=DISABLE_FOOT_IK_CURVE)
    node, pin_value = await read_foot_ik_node(call_tool)
    if not foot_ik_configured(node) or pin_value != DISABLE_FOOT_IK_CURVE:
        raise RuntimeError(
            f"De voet-IK-node in {PLAYER_ANIM_BLUEPRINT} staat niet goed: {node.strip()}; pin AlphaCurveName {pin_value}"
        )
    compile_blueprint(abp)
    # Meteen bewaren, zodat de wijziging niet verloren gaat als later iets misloopt.
    save(abp)


# --- Reactie- en nederlaagmontages ----------------------------------------------------------------------------------


def reaction_state(montage, with_blend_out):
    state = {
        "blend_in": blend_time(montage, "blend_in"),
        "auto_blend_out": montage.get_editor_property("enable_auto_blend_out"),
    }
    if with_blend_out:
        state["blend_out"] = blend_time(montage, "blend_out")
    return state


def setup_reaction_montage(name, animation_path, blend_in, auto_blend_out, blend_out=None):
    animation = load(animation_path)
    montage, created = make_montage(name, animation)
    check_montage_source(montage, animation)
    desired = {"blend_in": r(blend_in), "auto_blend_out": auto_blend_out}
    if blend_out is not None:
        desired["blend_out"] = r(blend_out)
    if report_difference(name, reaction_state(montage, blend_out is not None), desired) or created:
        set_blend_time(montage, "blend_in", blend_in)
        if blend_out is not None:
            set_blend_time(montage, "blend_out", blend_out)
        montage.set_editor_property("enable_auto_blend_out", auto_blend_out)
        verify(name, reaction_state(montage, blend_out is not None), desired)
        save(montage)
    return montage


def setup_reaction_montages():
    hit_reactions = {
        direction: setup_reaction_montage(name, path, HIT_REACTION_BLEND_IN, True)
        for direction, (name, path) in HIT_REACTIONS.items()
    }
    # Een nederlaagmontage houdt de laatste houding vast tot de pop rechtstaat (geen auto blend out).
    defeats = {
        direction: setup_reaction_montage(name, path, DEFEAT_BLEND_IN, False, DEFEAT_BLEND_OUT)
        for direction, (name, path) in DEFEATS.items()
    }
    return hit_reactions, defeats


# --- Moveset en speler ----------------------------------------------------------------------------------------------


# Sleutels van een aanval die een voorwaarde zetten; de laatste aanval van een stap heeft er geen.
CONDITION_KEYS = ("min_distance", "max_distance", "min_angle", "max_angle", "side")


def moveset_state(steps):
    return [
        [
            (
                path_of(attack.get_editor_property("montage")),
                r(attack.get_editor_property("damage")),
                attack.get_editor_property("conditions").export_text(),
                r(attack.get_editor_property("stand_off_distance")),
            )
            for attack in step.get_editor_property("attacks")
        ]
        for step in steps
    ]


def setup_moveset(montages):
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.RRMoveset)
    moveset, created = ensure_asset(DATA_DIR, MOVESET_NAME, unreal.RRMoveset, factory)

    steps = []
    for attacks in COMBO:
        if any(key in attacks[-1] for key in CONDITION_KEYS):
            raise RuntimeError(f"De laatste aanval van een stap ({attacks[-1]['montage']}) mag geen voorwaarden hebben")
        definitions = []
        for attack in attacks:
            conditions = unreal.RRAttackConditions()
            conditions.set_editor_property("min_target_distance", attack.get("min_distance", 0.0))
            conditions.set_editor_property("max_target_distance", attack.get("max_distance", 0.0))
            conditions.set_editor_property("min_target_angle", attack.get("min_angle", 0.0))
            conditions.set_editor_property("max_target_angle", attack.get("max_angle", 0.0))
            conditions.set_editor_property("target_side", getattr(unreal.RRTargetSide, attack.get("side", "ANY")))
            definition = unreal.RRAttackDefinition()
            definition.set_editor_property("montage", montages[attack["montage"]])
            definition.set_editor_property("damage", attack["damage"])
            definition.set_editor_property("conditions", conditions)
            # 0: de eindafstand van het component (AttackStandOffDistance).
            definition.set_editor_property("stand_off_distance", attack.get("stand_off", 0.0))
            definitions.append(definition)
        step = unreal.RRComboStep()
        step.set_editor_property("attacks", definitions)
        steps.append(step)

    desired = moveset_state(steps)
    if report_difference(MOVESET_NAME, moveset_state(moveset.get_editor_property("combo_steps")), desired) or created:
        # Vullen voor het bewaren: een lege moveset geeft een validatiefout.
        moveset.set_editor_property("combo_steps", steps)
        verify(MOVESET_NAME, moveset_state(moveset.get_editor_property("combo_steps")), desired)
        save(moveset)
    return moveset


def player_combat_state(blueprint):
    combat = unreal.get_default_object(blueprint.generated_class()).get_editor_property("combat")
    return {"moveset": path_of(combat.get_editor_property("moveset"))}


def setup_player(moveset):
    blueprint = load(PLAYER_BLUEPRINT)
    desired = {"moveset": moveset.get_path_name()}
    if report_difference(PLAYER_BLUEPRINT, player_combat_state(blueprint), desired):
        combat = unreal.get_default_object(blueprint.generated_class()).get_editor_property("combat")
        combat.set_editor_property("moveset", moveset)
        compile_blueprint(blueprint)
        verify(PLAYER_BLUEPRINT, player_combat_state(blueprint), desired)
        save(blueprint)

    for child_path in PLAYER_CHILD_BLUEPRINTS:
        if player_combat_state(load(child_path)) != desired:
            raise RuntimeError(f"{child_path} overschrijft Moveset van {PLAYER_BLUEPRINT}")


# --- De pop ---------------------------------------------------------------------------------------------------------


def dummy_anim_graph_dsl():
    """Idle, dan de slot waarin de montages van de pop spelen, dan de uitvoer.

    In de canonieke vorm van de DSL: de Slot staat standaard op DefaultSlot en de SequencePlayer loopt standaard,
    dus die waarden staan er niet."""
    idle = load(IDLE_ANIMATION).get_path_name()
    return (
        "(animgraph `AnimGraph`\n"
        f"  (bind Idle (`SequencePlayer` :`Sequence` {idle}))\n"
        "  (bind Montages (`Slot` :`Source` Idle))\n"
        "  (bind Output (`Root` :`Result` Montages)))\n"
    )


def dummy_anim_graph_ok(dsl):
    """Idle-animatie, door één Slot op DefaultSlot, naar de uitvoer; de namen van de binds tellen niet."""
    idle = re.escape(load(IDLE_ANIMATION).get_path_name())
    player = re.search(r"\(bind (\S+) \(`SequencePlayer` :`Sequence` " + idle + r"\)\)", dsl)
    if not player:
        return False
    slot = re.search(r"\(bind (\S+) \(`Slot` :`Source` " + re.escape(player.group(1)) + r"\)\)", dsl)
    if not slot:
        return False
    root = re.search(r"\(bind \S+ \(`Root` :`Result` " + re.escape(slot.group(1)) + r"\)\)", dsl)
    return root is not None and len(re.findall(r"\(bind ", dsl)) == 3


async def setup_dummy_anim_blueprint(call_tool):
    path = f"{MONTAGE_DIR}/{DUMMY_ANIM_BLUEPRINT_NAME}"
    factory = unreal.AnimBlueprintFactory()
    factory.set_editor_property("target_skeleton", load(IDLE_ANIMATION).get_editor_property("skeleton"))
    factory.set_editor_property("parent_class", unreal.AnimInstance)
    anim_blueprint, created = ensure_asset(MONTAGE_DIR, DUMMY_ANIM_BLUEPRINT_NAME, unreal.AnimBlueprint, factory)

    if call_tool is None:
        if created:
            raise RuntimeError(f"{path} bouwen kan alleen via Unreal MCP: draai het script met call_tool")
        unreal.log_warning(f"Zonder Unreal MCP blijft het AnimGraph van {path} zoals het is")
        return anim_blueprint

    tool = "AnimBlueprintToolset.AnimBlueprintDslToolset"
    current = await call_tool(f"{tool}.Read", assetPath=anim_blueprint.get_path_name(), scope="AnimGraph")
    if dummy_anim_graph_ok(current["dsl"]) and not created:
        unreal.log(f"Klopt al: AnimGraph van {path}")
        ensure_compiled(anim_blueprint)
        return anim_blueprint

    if not report_change(f"AnimGraph van {path}", f"nu {current['dsl']!r}"):
        return anim_blueprint
    result = await call_tool(
        f"{tool}.Write", assetPath=anim_blueprint.get_path_name(), dsl=dummy_anim_graph_dsl(), scope="AnimGraph"
    )
    for warning in result.get("warnings", []):
        unreal.log_warning(f"{path}: {warning}")
    compile_blueprint(anim_blueprint)
    save(anim_blueprint)
    return anim_blueprint


def montage_map_state(montages):
    return {str(direction): path_of(montage) for direction, montage in montages.items()}


def dummy_mesh_state(mesh):
    return {
        "animation_mode": str(mesh.get_editor_property("animation_mode")),
        "anim_class": path_of(mesh.get_editor_property("anim_class")),
        "animation_data": mesh.get_editor_property("animation_data").export_text(),
    }


def dummy_state(defaults):
    mesh = defaults.get_editor_property("mesh")
    return {
        "animation_mode": str(mesh.get_editor_property("animation_mode")),
        "anim_class": path_of(mesh.get_editor_property("anim_class")),
        "anim_to_play": path_of(mesh.get_editor_property("animation_data").get_editor_property("anim_to_play")),
        "hit_reaction_montages": montage_map_state(defaults.get_editor_property("hit_reaction_montages")),
        "defeat_montages": montage_map_state(defaults.get_editor_property("defeat_montages")),
    }


def setup_dummy_blueprint(anim_blueprint, hit_reactions, defeats):
    blueprint = load(DUMMY_BLUEPRINT)
    defaults = unreal.get_default_object(blueprint.generated_class())
    direction = unreal.RRHitDirection
    hit_map = {getattr(direction, key): montage for key, montage in hit_reactions.items()}
    defeat_map = {getattr(direction, key): montage for key, montage in defeats.items()}
    desired = {
        "animation_mode": str(unreal.AnimationMode.ANIMATION_BLUEPRINT),
        "anim_class": anim_blueprint.generated_class().get_path_name(),
        # De idle zit in de Animation Blueprint; de losse animatie van fase 1 is niet meer nodig.
        "anim_to_play": None,
        "hit_reaction_montages": montage_map_state(hit_map),
        "defeat_montages": montage_map_state(defeat_map),
    }

    if not report_difference(DUMMY_BLUEPRINT, dummy_state(defaults), desired):
        ensure_compiled(blueprint)
    else:
        mesh = defaults.get_editor_property("mesh")
        mesh.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
        mesh.set_editor_property("anim_class", anim_blueprint.generated_class())
        animation_data = mesh.get_editor_property("animation_data")
        animation_data.set_editor_property("anim_to_play", None)
        mesh.set_editor_property("animation_data", animation_data)
        defaults.set_editor_property("hit_reaction_montages", hit_map)
        defaults.set_editor_property("defeat_montages", defeat_map)
        compile_blueprint(blueprint)
        defaults = unreal.get_default_object(blueprint.generated_class())
        verify(DUMMY_BLUEPRINT, dummy_state(defaults), desired)
        save(blueprint)
    return blueprint


def update_placed_dummies(dummy_blueprint):
    """De pop die fase 1 in het level zette, bewaarde de animatie-instellingen van haar mesh als eigen waarden. Na het
    omschakelen van de Blueprint bleef ze daardoor één losse animatie spelen, zonder montages. Zet de mesh van elke
    geplaatste pop terug op de instellingen van de Blueprint."""
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None or world.get_outermost().get_name() != LEVEL:
        if not level_editor.load_level(LEVEL, unreal.LevelEditorUnsavedChangesPolicy.FAIL):
            raise RuntimeError(f"Kon {LEVEL} niet openen. Bewaar of verwerp eerst de wijzigingen in het open level.")

    dummy_class = dummy_blueprint.generated_class()
    defaults = unreal.get_default_object(dummy_class).get_editor_property("mesh")
    desired = dummy_mesh_state(defaults)
    dummies = [
        actor
        for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        if actor.get_class() == dummy_class
    ]
    if not dummies:
        raise RuntimeError(f"Geen {DUMMY_BLUEPRINT} in {LEVEL}: draai eerst fase1_assets.py")

    for dummy in dummies:
        mesh = dummy.get_editor_property("mesh")
        label = f"{dummy.get_actor_label()} in {LEVEL}"
        if not report_difference(label, dummy_mesh_state(mesh), desired):
            continue
        mesh.modify()
        for name in ("animation_mode", "anim_class", "animation_data"):
            mesh.set_editor_property(name, defaults.get_editor_property(name))
        verify(label, dummy_mesh_state(mesh), desired)
        ensure_not_playing()
        make_writable(dummy)
        if not unreal.EditorLoadingAndSavingUtils.save_packages([dummy.get_outermost()], True):
            raise RuntimeError(f"{label} kon niet bewaard worden")
        saved_packages.append(dummy.get_outermost().get_name())


async def main(call_tool=None, dry_run=False):
    ensure_not_playing()
    saved_packages.clear()
    measured_report.clear()
    dry_run_state["enabled"] = dry_run
    dry_run_state["differences"] = []

    try:
        enable_defeat_root_motion()
        sizes = measurements()
        # Ook een proefrun meet elke aanval; ontbreekt een montage, dan stopt ze pas nadat alle aanvallen gemeten zijn.
        montages, missing = {}, []
        for attack in ATTACKS + SPARE_ATTACKS:
            try:
                montages[attack["montage"]] = setup_attack_montage(attack, sizes)
            except DryRunStop as absent:
                missing.append(str(absent))
        if missing:
            raise DryRunStop(", ".join(missing))
        await setup_player_foot_ik(call_tool)
        hit_reactions, defeats = setup_reaction_montages()
        moveset = setup_moveset(montages)
        setup_player(moveset)
        anim_blueprint = await setup_dummy_anim_blueprint(call_tool)
        dummy_blueprint = setup_dummy_blueprint(anim_blueprint, hit_reactions, defeats)
        update_placed_dummies(dummy_blueprint)
    except DryRunStop as missing:
        unreal.log_warning(f"Proefrun gestopt: {missing} ontbreekt, en wat volgt hangt ervan af")

    dirty = [package.get_name() for package in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    dirty += [package.get_name() for package in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    if dirty:
        unreal.log_warning(f"Nog vuil na de run (niet bewaard): {dirty}")
    if dry_run:
        unreal.log(f"Proefrun: {len(dry_run_state['differences'])} verschil(len), niets gewijzigd")
        return dry_run_state["differences"], dirty
    if saved_packages:
        unreal.log(f"Assets van fase 2 staan klaar. Bewaard: {saved_packages}")
    else:
        unreal.log("Assets van fase 2 staan klaar. Alles klopte al: niets gewijzigd, niets bewaard")
    return saved_packages, dirty


if __name__ == "__main__":
    asyncio.run(main())
