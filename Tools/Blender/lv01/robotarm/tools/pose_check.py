"""Bewegende delen narekenen. Draait in Blender, direct na build.py:

  python tools/bl.py --log logs/poses.log --extra tools/pose_check.py -- --views none

Elk object hangt star aan één bot (ob["bone"]). Dit script zet de arm in de standen hieronder door elk object om
het gewricht van zijn bot te draaien, en meldt per stand welke botten door elkaar gaan:

  [pose] <stand>: <bot a> x <bot b>: N driehoekparen, o.a. <object a> x <object b> bij (x, y, z)
  [pose] <stand>: schoon
  [pose] totaal: ...

De stand "bouw" is de bouwruimte zelf: ook daar hoort niets door iets van een ander bot te gaan (de kogel heeft
speling in de pan, de pen in de boring). Kabels over een gewricht (ob["bones"]) doen niet mee. Draaiingen staan in
de segmentruimte van het bot (armkit.seg): Z is de scharnieras, X de lengteas. POSES="elleboog_125,vuist" beperkt
de run tot die standen; RENDER=map schrijft van elke stand een beeld (traag).
"""
import math
import os
import sys
from collections import defaultdict

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import armkit  # noqa: E402
import kit  # noqa: E402

VINGERS = ("index", "middle", "ring")


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def krom(k1, k2, k3, duim=(0, 0, 0)):
    p = {}
    for f in VINGERS + ("pinky",):
        for s, k in (("01", k1), ("02", k2), ("03", k3)):
            p[f"{f}_{s}_r"] = rot("Z", k)
    for s, k in zip(("01", "02", "03"), duim):
        p[f"thumb_{s}_r"] = rot("Z", k)
    return p


W = armkit.WERELD_NAAR_BOUW.to_3x3()
LATERAAL = (W @ Vector((-1, 0, 0))).normalized()       # de as waarom de arm naar voor en achter zwaait
POSES = {
    "bouw": {},
    "elleboog_39": {"lowerarm_r": rot("Z", -39)},
    "elleboog_90": {"lowerarm_r": rot("Z", -90)},
    "elleboog_125": {"lowerarm_r": rot("Z", -125)},
    "schouder_hangend": {"upperarm_r": rot("Y", -30)},
    "schouder_zijwaarts": {"upperarm_r": rot("Y", 55)},
    "schouder_voor_60": {"upperarm_r": Matrix.Rotation(math.radians(60), 4, LATERAAL)},
    "schouder_achter_40": {"upperarm_r": Matrix.Rotation(math.radians(-40), 4, LATERAAL)},
    "schouder_draai_plus": {"upperarm_r": rot("X", 60)},
    "schouder_draai_min": {"upperarm_r": rot("X", -60)},
    "pols_buigen": {"hand_r": rot("Z", 50)},
    "pols_strekken": {"hand_r": rot("Z", -50)},
    "pols_zij_plus": {"hand_r": rot("Y", 20)},
    "pols_zij_min": {"hand_r": rot("Y", -20)},
    "pols_rol_plus": {"hand_r": rot("X", 60)},
    "pols_rol_min": {"hand_r": rot("X", -60)},
    "hand_open": krom(-23, -15, -10, (-10, -15, -8)),
    "hand_greep": krom(40, 50, 30, (15, 25, 25)),
    "hand_vuist": krom(60, 80, 55, (25, 35, 35)),
}
# standen boven de schone grens: alleen ter informatie
INFO = {
    "elleboog_145 (boven de grens)": {"lowerarm_r": rot("Z", -145)},
    "schouder_zijwaarts_90 (boven de grens)": {"upperarm_r": rot("Y", 90)},
    "schouder_voor_90 (boven de grens)": {"upperarm_r": Matrix.Rotation(math.radians(90), 4, LATERAAL)},
}
ORDE = ["clavicle_r", "upperarm_r", "lowerarm_r", "hand_r"] + [b for b in armkit.BOTTEN if "metacarpal" in b] + \
       [f"{f}_{s}_r" for s in ("01", "02", "03") for f in ("thumb", "index", "middle", "ring", "pinky")]


def delta(pose):
    """Per bot de matrix (bouwruimte) die een star object van de bouwstand naar de stand brengt."""
    D = {}
    for b in ORDE:
        par = armkit.OUDER.get(b)
        Dp = D.get(par, Matrix.Identity(4))
        S = armkit.seg(b)
        D[b] = Dp @ S @ pose.get(b, Matrix.Identity(4)) @ S.inverted()
    return D


def verzamel():
    root = kit.root()
    inv = root.matrix_world.inverted()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    per = defaultdict(list)                  # bot -> [(naam, verts, tris)]
    for c in bpy.data.collections:
        if not (c.name[:2].isdigit() and 10 <= int(c.name[:2]) < 80):
            continue
        for ob in c.all_objects:
            if ob.type != "MESH" or ob.hide_render or "bone" not in ob.keys():
                continue
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            me.calc_loop_triangles()
            m = inv @ ev.matrix_world
            verts = [m @ v.co for v in me.vertices]
            tris = [tuple(t.vertices) for t in me.loop_triangles]
            ev.to_mesh_clear()
            if tris:
                per[ob["bone"]].append((f"{c.name}/{ob.name}", verts, tris))
    return per


def check(naam, pose, per):
    D = delta(pose)
    bomen = {}
    for b, objs in per.items():
        V, T, eigenaar = [], [], []
        for nm, verts, tris in objs:
            base = len(V)
            V.extend(D[b] @ v for v in verts)
            T.extend(tuple(base + i for i in t) for t in tris)
            eigenaar.extend([nm] * len(tris))
        bomen[b] = (BVHTree.FromPolygons(V, T, epsilon=0.0), V, T, eigenaar)
    fouten = 0
    namen = sorted(bomen)
    for i, a in enumerate(namen):
        for b in namen[i + 1:]:
            paren = bomen[a][0].overlap(bomen[b][0])
            if not paren:
                continue
            fouten += 1
            ia, ib = paren[0]
            Va, Ta, Ea = bomen[a][1], bomen[a][2], bomen[a][3]
            p = sum((Va[j] for j in Ta[ia]), Vector()) / 3
            wie = defaultdict(int)
            for x, y in paren:
                wie[(Ea[x], bomen[b][3][y])] += 1
            top = "; ".join(f"{k[0]} x {k[1]} ({n})" for k, n in sorted(wie.items(), key=lambda kv: -kv[1])[:4])
            print(f"[pose] {naam}: {a} x {b}: {len(paren)} driehoekparen, o.a. bij ({p.x:.3f}, {p.y:.3f}, {p.z:.3f}): {top}")
    if not fouten:
        print(f"[pose] {naam}: schoon")
    return fouten, D


def beeld(naam, D, map_):
    """Zet de objecten in de stand, rendert één beeld en zet ze terug."""
    scene = bpy.context.scene
    root = kit.root()
    oud = {}
    for ob in bpy.data.objects:
        if ob.type == "MESH" and "bone" in ob.keys() and ob["bone"] in D:
            oud[ob.name] = ob.matrix_world.copy()
            ob.matrix_world = root.matrix_world @ D[ob["bone"]] @ root.matrix_world.inverted() @ ob.matrix_world
    if scene.world is None:
        kit.setup_render(scene, "draft")
        kit.studio(scene)
    scene.render.resolution_x = scene.render.resolution_y = 768
    kit.view_camera(scene, "buiten")
    os.makedirs(map_, exist_ok=True)
    scene.render.filepath = os.path.join(map_, naam.split(" ")[0] + ".png")
    bpy.ops.render.render(write_still=True)
    for n, m in oud.items():
        bpy.data.objects[n].matrix_world = m


kies = [x.strip() for x in os.environ.get("POSES", "").split(",") if x.strip()]
per = verzamel()
print("=== standen ===")
print("[pose] botten met objecten:", ", ".join(f"{b} ({len(o)})" for b, o in sorted(per.items())))
totaal = 0
vuil = []
for naam, pose in POSES.items():
    if kies and naam not in kies:
        continue
    n, D = check(naam, pose, per)
    totaal += n
    if n:
        vuil.append(naam)
    if os.environ.get("RENDER"):
        beeld(naam, D, os.path.join(HERE, os.environ["RENDER"]))
if not kies:
    print("=== boven de schone grens (ter informatie) ===")
    for naam, pose in INFO.items():
        check(naam, pose, per)
print(f"[pose] totaal: {totaal} botparen door elkaar in {len(vuil)} standen" + (": " + ", ".join(vuil) if vuil else ""))
