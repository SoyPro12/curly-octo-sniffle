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
import re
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
    # dezelfde reeks als parts.json 'beweging.vingers.getoetst_op' (v2, na de keuring van het maatbestand)
    "hand_greep": krom(40, 50, 30, (5, 8, 8)),
    "hand_vuist": krom(60, 80, 55, (8, 11, 11)),
    "duim_alleen": krom(0, 0, 0, (60, 60, 60)),
    # de stand van het handbeeld in tools/keur_beelden.py: ongelijk hangende vingers, de duim eronder
    "hand_hangend": {**krom(38, 56, 36, (-8, -6, -4)), "hand_r": rot("Z", 18),
                     **{f"index_{s}_r": rot("Z", k) for s, k in zip(("01", "02", "03"), (18, 38, 24))},
                     **{f"middle_{s}_r": rot("Z", k) for s, k in zip(("01", "02", "03"), (28, 48, 30))}},
}
# standen boven de schone grens: alleen ter informatie
INFO = {
    "elleboog_145 (boven de grens)": {"lowerarm_r": rot("Z", -145)},
    "schouder_zijwaarts_90 (boven de grens)": {"upperarm_r": rot("Y", 90)},
    "schouder_voor_90 (boven de grens)": {"upperarm_r": Matrix.Rotation(math.radians(90), 4, LATERAAL)},
    "vuist_met_duim (boven de grens)": krom(60, 80, 55, (25, 35, 35)),
    "vingers_80 (boven de grens)": krom(80, 80, 80),
    # samengestelde polsstanden (tweede keuring van het maatbestand, bevinding 7): ter informatie tot de grens vaststaat
    "pols_buig50_zij-20 (combinatie)": {"hand_r": rot("Z", 50) @ rot("Y", -20)},
    "pols_zij-20_buig50 (combinatie)": {"hand_r": rot("Y", -20) @ rot("Z", 50)},
    "pols_buig50_rol-60 (combinatie)": {"hand_r": rot("Z", 50) @ rot("X", -60)},
    "pols_rol-60_buig50 (combinatie)": {"hand_r": rot("X", -60) @ rot("Z", 50)},
    "pols_rol60_buig50 (combinatie)": {"hand_r": rot("X", 60) @ rot("Z", 50)},
    "pols_buig50_rol60 (combinatie)": {"hand_r": rot("Z", 50) @ rot("X", 60)},
    "pols_strek50_rol-60 (combinatie)": {"hand_r": rot("Z", -50) @ rot("X", -60)},
    "pols_strek50_rol60 (combinatie)": {"hand_r": rot("Z", -50) @ rot("X", 60)},
    "pols_buig35_rol-45 (combinatie)": {"hand_r": rot("Z", 35) @ rot("X", -45)},
    "pols_buig35_zij20_rol-30 (combinatie)": {"hand_r": rot("Z", 35) @ rot("Y", 20) @ rot("X", -30)},
    "pols_buig50_vuist (combinatie)": {**krom(60, 80, 55, (8, 11, 11)), "hand_r": rot("Z", 50)},
    "elleboog125_pols_buig50_vuist (combinatie)": {**krom(60, 80, 55, (8, 11, 11)), "hand_r": rot("Z", 50), "lowerarm_r": rot("Z", -125)},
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
    fouten += binnenin(naam, D, per)
    if not fouten:
        print(f"[pose] {naam}: schoon")
    return fouten, D


def binnenin(naam, D, per):
    """Een deel dat helemaal binnen een deel van een ander bot ligt, snijdt geen enkele driehoek. Daarom apart:
    één punt van elk object, en tellen hoe vaak een straal vanuit dat punt het andere object raakt (oneven = binnen)."""
    objs = []
    for b, lijst in per.items():
        for nm, verts, tris in lijst:
            V = [D[b] @ v for v in verts]
            lo = Vector((min(v.x for v in V), min(v.y for v in V), min(v.z for v in V)))
            hi = Vector((max(v.x for v in V), max(v.y for v in V), max(v.z for v in V)))
            objs.append((b, nm, V, BVHTree.FromPolygons(V, tris, epsilon=0.0), lo, hi))
    richtingen = [Vector((0.577, 0.577, 0.577)), Vector((-0.802, 0.267, 0.534)), Vector((0.267, -0.802, 0.534))]
    n = 0
    for b1, n1, V1, _, lo1, hi1 in objs:
        p = V1[0]
        for b2, n2, _, boom, lo, hi in objs:
            if b1 == b2 or not all(lo[i] < p[i] < hi[i] for i in range(3)):
                continue
            if all(hi1[i] - lo1[i] >= hi[i] - lo[i] for i in range(3)):
                continue                      # het grotere ding kan niet in het kleinere liggen
            stemmen = 0
            for r in richtingen:
                o, raak = p.copy(), 0
                for _ in range(64):
                    hit = boom.ray_cast(o, r)
                    if hit[0] is None:
                        break
                    raak += 1
                    o = hit[0] + r * 1e-5
                stemmen += raak % 2
            if stemmen >= 2:
                n += 1
                print(f"[pose] {naam}: {n1} ({b1}) ligt binnen {n2} ({b2}) bij ({p.x:.3f}, {p.y:.3f}, {p.z:.3f})")
    return n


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

def lijf():
    """De schouder van het Tripo-lichaam (refs/romp_tripo.json) als boom, of None. Alleen voor het schouderraster: een
    cel waarin de buizen of het basisraam van de bovenarm in de romp zelf steken, kan het personage niet innemen."""
    import json
    pad = os.path.join(HERE, "refs", "romp_tripo.json")
    if not os.path.exists(pad) or os.environ.get("LIJF", "1") == "0":
        return None
    d = json.load(open(pad))
    return BVHTree.FromPolygons([Vector(v) for v in d["verts"]], [tuple(t) for t in d["tris"]], epsilon=0.0)


def in_lijf(boom, pose, per_deel):
    D = delta(pose)["upperarm_r"]
    for nm, verts, tris in per_deel.get("upperarm_r", []):
        if re.search(r"20_(buis_[ABC]|basisraam|band_1)$", nm) and boom.overlap(BVHTree.FromPolygons([D @ v for v in verts], tris, epsilon=0.0)):
            return True
    return False


def raster(bot, per_deel, hoeken, rollen, kop, boom=None):
    """Kantelen (hoek t om een as in richting f: 0 = om Z, 90 = om Y) en daarna draaien om de lengteas van het bot.
    Zo komt elke oriëntatie één keer voor. Geeft het aantal cellen waarin botten door elkaar gaan."""
    import contextlib
    import io
    print(kop)
    fout = 0
    for r in rollen:
        for f in range(0, 360, 30):
            as_ = Vector((0.0, math.sin(math.radians(f)), math.cos(math.radians(f))))
            rij = []
            for t in hoeken:
                pose = {bot: Matrix.Rotation(math.radians(t), 4, as_) @ rot("X", r)}
                with contextlib.redirect_stdout(io.StringIO()) as buf:
                    n, _ = check("raster", pose, per_deel)
                wie = ""
                if n and boom and in_lijf(boom, pose, per_deel):
                    rij.append(f"{t}:LIJF")
                    raster.lijf += 1
                    continue
                if n:
                    fout += 1
                    m = re.search(r": ([^:]*? x [^ ]*) \(", buf.getvalue().splitlines()[0].split("o.a. bij")[-1])
                    wie = " " + (m.group(1) if m else "?")
                rij.append(f"{t}:{'schoon' if not n else 'BOTST' + wie}")
            print(f"[pose] raster {bot} draai {r:+d} richting {f:3d}: " + "  ".join(rij))
    return fout


raster.lijf = 0


def getallen(naam, standaard):
    return [int(x) for x in os.environ.get(naam, standaard).split(",")]


# Wat parts.json belooft, hoort in de standaardrun (keuring van de bouw, bevinding 4): de pols 55 graden kantelen in
# elke richting bij rol -60, 0 en +60, en de schouder 60 graden zwaaien in elke richting met draai -60, 0 en +60.
# RASTERS=0 slaat ze over; POLS_RASTER=1 draait het fijne polsraster (KANTELEN, ROLLEN).
cellen = 0
if not kies and os.environ.get("RASTERS", "1") != "0":
    pols = {b: o for b, o in per.items() if b not in ("clavicle_r", "upperarm_r")}
    cellen += raster("hand_r", pols, [55], [-60, 0, 60],
                     "=== polsraster (standaard): 55 graden kantelen in twaalf richtingen, rol -60, 0, +60 ===")
    schouder = {b: o for b, o in per.items() if b in ("clavicle_r", "upperarm_r")}
    cellen += raster("upperarm_r", schouder, [30, 60], [-60, 0, 60],
                     "=== schouderraster (standaard): 30 en 60 graden zwaaien in twaalf richtingen, draai -60, 0, +60 ===", lijf())
    print(f"[pose] rasters: {cellen} cellen met botten door elkaar" + (f"; {raster.lijf} schoudercellen vervallen: daar steekt de bovenarm in de romp zelf" if raster.lijf else ""))
if os.environ.get("POLS_RASTER"):
    pols = {b: o for b, o in per.items() if b not in ("clavicle_r", "upperarm_r")}
    raster("hand_r", pols, getallen("KANTELEN", "20,30,40,50"), getallen("ROLLEN", "-60,-30,0,30,60"),
           "=== polsraster (fijn): kantelen t in richting f, dan rol r; per cel het aantal botparen door elkaar ===")
print(f"[pose] totaal: {totaal} botparen door elkaar in {len(vuil)} standen" + (": " + ", ".join(vuil) if vuil else "") +
      (f"; {cellen} rastercellen" if cellen else ""))
