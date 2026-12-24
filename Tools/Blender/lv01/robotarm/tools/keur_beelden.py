"""Beelden voor de blinde keuring (SCORE.md, controle B): de arm in de stand en uit de hoek van de karaktersheet.

  python tools/bl.py --log logs/keur.log --extra tools/keur_beelden.py -- --parts 06,10,20,30,40,50,70 --views none

Schrijft naar previews/keur/<naam>.png: schouder, hand, arm_zij en arm_voor, elk in de verhouding van de uitsnede uit
de sheet in views/. Ernaast komt masker_<naam>.png voor tools/sheet_meting.py (MASKER=0 slaat het over). De arm hangt zoals op de sheet: de elleboog licht gebogen, de vingers ontspannen gekromd. De stand,
de camera, de lampen (LAMPEN, vast aan de camera) en de achtergrond verschillen van een gewone preview; de materialen zijn
die van de bouw.
BEELDEN="hand,schouder" beperkt de run; RES=1280 zet de langste zijde; SAMPLES=64; UIT=previews/keur kiest de map;
LICHT=1.0 schaalt alle lampen samen.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import armkit  # noqa: E402
import kit  # noqa: E402

VINGERS = ("index", "middle", "ring", "pinky")
ORDE = ["clavicle_r", "upperarm_r", "lowerarm_r", "hand_r"] + [b for b in armkit.BOTTEN if "metacarpal" in b] + \
       [f"{f}_{s}_r" for s in ("01", "02", "03") for f in ("thumb",) + VINGERS]


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def stand(elleboog, pols, k, duim):
    """k = (k1, k2, k3) voor alle vingers, of {"index": (..), "middle": (..), "ring": (..)} voor een eigen kromming per vinger."""
    p = {"lowerarm_r": rot("Z", -elleboog), "hand_r": rot("Z", pols)}
    for f in VINGERS:
        kf = k.get(f, k.get("ring")) if isinstance(k, dict) else k
        for s, h in zip(("01", "02", "03"), kf):
            p[f"{f}_{s}_r"] = rot("Z", h)
    for s, h in zip(("01", "02", "03"), duim):
        p[f"thumb_{s}_r"] = rot("Z", h)
    return p


def delta(pose):
    D = {}
    for b in ORDE:
        S = armkit.seg(b)
        D[b] = D.get(armkit.OUDER.get(b), Matrix.Identity(4)) @ S @ pose.get(b, Matrix.Identity(4)) @ S.inverted()
    return D


def zet(D):
    """Zet elk star object in de stand; kabels over een gewricht volgen het eerste bot en zijn in deze beelden dus te kort
    of te lang bij een gebogen gewricht. Daarom blijven de standen hier dicht bij de bouwstand."""
    W = kit.root().matrix_world
    oud = {}
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        bot = ob.get("bone") or (str(ob.get("bones", "")).split(",")[0] or None)
        if bot in D:
            oud[ob.name] = ob.matrix_world.copy()
            ob.matrix_world = W @ D[bot] @ W.inverted() @ ob.matrix_world
    return oud


def camera(scene, naam, focus, van, op, span, bx, by, rol=0.0):
    """van = richting van het doel naar de camera, op = wat in beeld boven is (bouwruimte); span = hoogte van het beeld in meter."""
    W = kit.root().matrix_world
    f = -(W.to_3x3() @ Vector(van)).normalized()
    u = (W.to_3x3() @ Vector(op)).normalized()
    r = f.cross(u).normalized()
    u = r.cross(f).normalized()
    if rol:
        q = Matrix.Rotation(math.radians(rol), 3, f)
        r, u = q @ r, q @ u
    cam = bpy.data.cameras.new("keur_" + naam)
    cam.lens, cam.sensor_fit, cam.sensor_height = 85, "VERTICAL", 36
    ob = bpy.data.objects.new("keur_" + naam, cam)
    scene.collection.objects.link(ob)
    afstand = span / (2 * math.tan(math.atan(18 / 85)))
    ob.matrix_world = Matrix.Translation(W @ Vector(focus) - f * afstand) @ Matrix((r, u, -f)).transposed().to_4x4()
    cam.clip_start, cam.clip_end = 0.01, 50
    scene.camera = ob
    scene.render.resolution_x, scene.render.resolution_y = bx, by


HANG = stand(18, 12, {"index": (14, 24, 16), "middle": (22, 32, 20), "ring": (30, 40, 26)}, (4, 6, 6))
HANDKIJK = tuple(float(x) for x in os.environ.get("HANDKIJK", "0.12,-0.60,0.75").split(","))
HANDROL = float(os.environ.get("HANDROL", "18"))
# naam: (stand, doel, camera vanuit, boven in beeld, beeldhoogte in m, verhouding breed:hoog, rol)
BEELDEN = {
    "schouder": (stand(20, 0, (0, 0, 0), (0, 0, 0)), (0.105, -0.005, 0.0), (0.05, -0.62, -0.78), (-1, 0, 0), 0.31, 1263 / 855, -42),
    # de hand zoals op het handdetail van de sheet: schuin van boven op de handrug, de vingers hangen ongelijk en naast
    # elkaar in beeld, de duim ligt eronder. ("vinger", (x, y, z)) = kijkrichting in de ruimte van de middelvinger:
    # x naar de top, -y de handrug, z de scharnieras. In ronde 1 stond de camera recht op de scharnieras: de vingers
    # lagen achter elkaar en vinger en duim lazen samen als een gesloten haak.
    "hand": (stand(0, 18, {"index": (18, 38, 24), "middle": (28, 48, 30), "ring": (38, 56, 36)}, (-8, -6, -4)),
             (0.630, -0.024, 0.0), ("vinger", HANDKIJK), None, 0.195, 1263 / 690, HANDROL),
    "arm_zij": (HANG, (0.37, -0.02, 0.0), (0, -0.12, -1), (-1, 0, 0), 0.80, 540 / 1470, 0),
    "arm_voor": (HANG, (0.37, -0.02, 0.0), (0, -1, -0.12), (-1, 0, 0), 0.80, 480 / 1440, 0),
}
# Het licht hangt aan de camera, niet aan de wereld: zo is elk beeld even helder, vanuit welke hoek de arm ook in beeld
# komt (in ronde 1 stond het vast en waren drie van de vier beelden te donker). Maten in beeldhoogten: rechts, op, naar
# de camera toe vanaf het doel; dan breedte, hoogte, vermogen en kleur. Afgelezen van de sheet: zacht hoofdlicht van
# links boven, een smalle strook van rechts achter die de randen tekent, weinig vulling van onder.
LAMPEN = {
    "hoofd": ((-1.3, 1.5, 1.7), 1.6, 1.9, 74.0, (1.0, 0.92, 0.82)),
    "strook": ((1.7, 0.7, 0.2), 0.35, 1.8, 34.0, (1.0, 0.90, 0.78)),
    "rand": ((-1.3, 0.6, -1.2), 0.5, 1.6, 26.0, (1.0, 0.88, 0.74)),
    "vul": ((0.9, -0.9, 2.2), 1.6, 1.2, 26.0, (1.0, 0.93, 0.86)),
    "boven": ((0.0, 1.7, 0.9), 2.6, 0.35, 34.0, (1.0, 0.93, 0.85)),     # een glimlijn over liggende buizen, zoals op het handdetail
}
BELICHTING = 0.70     # de lens gloeit op een vaste sterkte: liever weinig licht en een langere belichting dan andersom
LICHT = 1.0                             # alles samen (omgeving getint zoals de muur op de sheet)
OMGEVING = (0.110, 0.092, 0.078)
ACHTERGROND = (0.113, 0.081, 0.058)     # alleen wat de camera achter de arm ziet: de muur van de sheet, (118, 98, 80) in beeld


def licht(scene, cam, focus, span):
    """Vier vlakke lampen rond het doel, in de assen van de camera. Geeft de objecten terug om ze weer op te ruimen."""
    M = cam.matrix_world.to_3x3()
    doel = kit.root().matrix_world @ Vector(focus)
    f = float(os.environ.get("LICHT", LICHT))
    uit = []
    for naam, (plek, b, h, sterk, kleur) in LAMPEN.items():
        li = bpy.data.lights.new("keur_" + naam, "AREA")
        li.shape, li.size, li.size_y = "RECTANGLE", b * span, h * span
        li.energy, li.color = sterk * span * span * f, kleur
        ob = bpy.data.objects.new("keur_" + naam, li)
        ob.location = doel + M @ Vector(plek) * span
        ob.rotation_euler = (doel - ob.location).to_track_quat("-Z", "Y").to_euler()
        ob.visible_camera = False
        scene.collection.objects.link(ob)
        uit.append(ob)
    return uit


def wereld(scene):
    """De omgeving verlicht zwak en warm; de camera ziet de muur."""
    nt = scene.world.node_tree
    nt.nodes.clear()
    mix, pad, uit = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeOutputWorld")
    for i, kleur in ((1, OMGEVING), (2, ACHTERGROND)):
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value = (*kleur, 1)
        nt.links.new(bg.outputs[0], mix.inputs[i])
    nt.links.new(pad.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(mix.outputs[0], uit.inputs["Surface"])


def romp_donker():
    """Manny's romp is omgeving. Bleek als hij is, trekt hij meer aandacht dan de arm; de sheet heeft daar een vuil hemd."""
    for m in bpy.data.materials:
        if not m.name.startswith("06_romp") or not m.node_tree:
            continue
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
        n = nt.nodes.new("ShaderNodeMixRGB")
        n.blend_type = "MULTIPLY"
        n.inputs["Fac"].default_value, n.inputs["Color2"].default_value = 1.0, (0.42, 0.42, 0.42, 1)
        if b.links:
            nt.links.new(b.links[0].from_socket, n.inputs["Color1"])
        nt.links.new(n.outputs["Color"], b)


def gloed(scene):
    """Het lampje schijnt zwak op de plaat en de strips ernaast: een klein oranje lichtje 8 mm voor de lens (0,007 W: op 0,03 W kleurde de hele lampplaat zalmroze). De lens
    zelf krijgt dat licht niet (light linking): van zo dichtbij wordt ze anders wit, en AgX maakt daar zalmroze van.
    In het spel doet de gloed van het materiaal (bloom) of een lichtje aan upperarm_r hetzelfde."""
    lamp = next(i for i in kit.P["parts"]["20_bovenarm"]["items"] if i["id"] == "lampplaat")
    d = Vector(lamp["richting"]).normalized()
    L = bpy.data.lights.new("keur_gloed", "POINT")
    L.energy, L.color, L.shadow_soft_size = float(os.environ.get("GLOED", "0.007")), (1.0, 0.36, 0.03), 0.004
    ob = bpy.data.objects.new("keur_gloed", L)
    scene.collection.objects.link(ob)
    ob.matrix_world = kit.root().matrix_world @ Matrix.Translation(d * 0.0855)
    wel = bpy.data.collections.new("keur_gloed_ontvangers")
    for o in scene.objects:
        if o.type == "MESH" and not any(sl.material and "lamp_oranje" in sl.material.name for sl in o.material_slots):
            wel.objects.link(o)
    ob.light_linking.receiver_collection = wel
    return ob


def masker(scene, naam, uit):
    """masker_<naam>.png: alfa 1 waar metaal van de arm in beeld is. De romp, de lamp, rubber en leer worden een gat.
    tools/sheet_meting.py meet daarbinnen."""
    af = bpy.data.materials
    terug = []
    for m in af:
        if not m.node_tree or not m.users:
            continue
        nt = m.node_tree
        o = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
        if o is None:
            continue
        oud = o.inputs["Surface"].links[0].from_socket if o.inputs["Surface"].links else None
        n = nt.nodes.new("ShaderNodeEmission" if m.get("afgewerkt") not in (None, "rubber") else "ShaderNodeHoldout")
        nt.links.new(n.outputs[0], o.inputs["Surface"])
        terug.append((nt, o, oud, n))
    r, c = scene.render, scene.cycles
    bewaar = (c.samples, c.use_denoising, r.film_transparent, r.image_settings.color_mode)
    c.samples, c.use_denoising, r.film_transparent, r.image_settings.color_mode = 4, False, True, "RGBA"
    r.filepath = os.path.join(uit, f"masker_{naam}.png")
    bpy.ops.render.render(write_still=True)
    c.samples, c.use_denoising, r.film_transparent, r.image_settings.color_mode = bewaar
    for nt, o, oud, n in terug:
        if oud is not None:
            nt.links.new(oud, o.inputs["Surface"])
        nt.nodes.remove(n)


def main():
    scene = bpy.context.scene
    if scene.world is None or not any(o.name.startswith("preview_key") for o in bpy.data.objects):
        kit.setup_render(scene, "draft")
        kit.studio(scene)
    scene.cycles.samples = int(os.environ.get("SAMPLES", "64"))
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = float(os.environ.get("BELICHTING", BELICHTING))
    wereld(scene)
    romp_donker()
    gloed(scene)
    for o in [o for o in bpy.data.objects if o.name.startswith("preview_") and o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    lang = int(os.environ.get("RES", "1280"))
    kies = [x for x in os.environ.get("BEELDEN", "").split(",") if x]
    uit = os.path.join(HERE, os.environ.get("UIT", "previews/keur"))
    os.makedirs(uit, exist_ok=True)
    for naam, (pose, focus, van, op, span, verh, rol) in BEELDEN.items():
        if kies and naam not in kies:
            continue
        D = delta(pose)
        oud = zet(D)
        if van[0] == "vinger":
            R = D["hand_r"].to_3x3() @ armkit.seg("middle_01_r").to_3x3()      # de as van de vinger in rust, meegedraaid met de hand
            van, op = R @ Vector(van[1]), R @ Vector((0, -1, 0))
            focus = tuple(Vector(focus) - op.normalized() * 0.022)             # het doel 22 mm naar de palm: de duim hangt onder de hand
        bx, by = (lang, round(lang / verh)) if verh >= 1 else (round(lang * verh), lang)
        camera(scene, naam, focus, van, op, span, bx, by, rol)
        lampen = licht(scene, scene.camera, focus, span)
        scene.render.filepath = os.path.join(uit, naam + ".png")
        bpy.ops.render.render(write_still=True)
        print(f"[preview] keur {naam}: {bx}x{by} -> {os.path.relpath(scene.render.filepath, HERE)}")
        if os.environ.get("MASKER", "1") != "0":
            masker(scene, naam, uit)
        for o in lampen:
            bpy.data.objects.remove(o)
        for n, m in oud.items():
            bpy.data.objects[n].matrix_world = m


main()
