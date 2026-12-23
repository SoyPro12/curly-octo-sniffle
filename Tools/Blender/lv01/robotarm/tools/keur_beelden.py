"""Beelden voor de blinde keuring (SCORE.md, controle B): de arm in de stand en uit de hoek van de karaktersheet.

  python tools/bl.py --log logs/keur.log --extra tools/keur_beelden.py -- --parts 06,10,20,30,40,50,70 --views none

Schrijft naar previews/keur/<naam>.png: schouder, hand, arm_zij en arm_voor, elk in de verhouding van de uitsnede uit
de sheet in views/. De arm hangt zoals op de sheet: de elleboog licht gebogen, de vingers ontspannen gekromd. De stand,
de camera, de belichting en de kleur van de achtergrond verschillen van een gewone preview; de lampen en de
materialen zijn die van de bouw.
BEELDEN="hand,schouder" beperkt de run; RES=1280 zet de langste zijde.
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
    p = {"lowerarm_r": rot("Z", -elleboog), "hand_r": rot("Z", pols)}
    for f in VINGERS:
        for s, h in zip(("01", "02", "03"), k):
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


HANG = stand(12, 12, (22, 30, 20), (4, 6, 6))
# naam: (stand, doel, camera vanuit, boven in beeld, beeldhoogte in m, verhouding breed:hoog, rol)
BEELDEN = {
    "schouder": (stand(20, 0, (0, 0, 0), (0, 0, 0)), (0.105, -0.005, 0.0), (0.05, -0.80, -0.60), (-1, 0, 0), 0.31, 1263 / 855, -42),
    # de hand in profiel: de camera kijkt langs de scharnieras van de middelvinger, de handrug boven ("vinger" hieronder)
    "hand": (stand(0, 10, (25, 40, 30), (5, 8, 8)), (0.605, -0.012, 0.02), "vinger", None, 0.24, 1263 / 690, 50),
    "arm_zij": (HANG, (0.37, -0.02, 0.0), (0, -0.12, -1), (-1, 0, 0), 0.80, 540 / 1470, 0),
    "arm_voor": (HANG, (0.37, -0.02, 0.0), (0, -1, -0.12), (-1, 0, 0), 0.80, 480 / 1440, 0),
}
BELICHTING = -0.9      # deel 70 zet -1.3 voor de gewone previews; naast de sheet is dat te donker
ACHTERGROND = (0.30, 0.235, 0.17)      # het warme bruin van de sheet in plaats van het koele grijs van de kit


def main():
    scene = bpy.context.scene
    if scene.world is None or not any(o.name.startswith("preview_key") for o in bpy.data.objects):
        kit.setup_render(scene, "draft")
        kit.studio(scene)
    scene.cycles.samples = int(os.environ.get("SAMPLES", "64"))
    scene.render.resolution_percentage = 100
    scene.view_settings.exposure = float(os.environ.get("BELICHTING", BELICHTING))
    bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (*ACHTERGROND, 1)
    lang = int(os.environ.get("RES", "1280"))
    kies = [x for x in os.environ.get("BEELDEN", "").split(",") if x]
    uit = os.path.join(HERE, "previews", "keur")
    os.makedirs(uit, exist_ok=True)
    for naam, (pose, focus, van, op, span, verh, rol) in BEELDEN.items():
        if kies and naam not in kies:
            continue
        D = delta(pose)
        oud = zet(D)
        if van == "vinger":
            R = D["hand_r"].to_3x3() @ armkit.seg("middle_01_r").to_3x3()      # de as van de vinger in rust, meegedraaid met de hand
            van, op = R @ Vector((0, 0, 1)), R @ Vector((0, -1, 0))
        bx, by = (lang, round(lang / verh)) if verh >= 1 else (round(lang * verh), lang)
        camera(scene, naam, focus, van, op, span, bx, by, rol)
        scene.render.filepath = os.path.join(uit, naam + ".png")
        bpy.ops.render.render(write_still=True)
        print(f"[preview] keur {naam}: {bx}x{by} -> previews/keur/{naam}.png")
        for n, m in oud.items():
            bpy.data.objects[n].matrix_world = m


main()
