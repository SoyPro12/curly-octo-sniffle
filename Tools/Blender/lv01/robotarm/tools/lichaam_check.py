"""Beweegt de arm tegen de schouder van het echte lichaam en tegen het vaste werk op de romp. Draait na build.py:

  python3 tools/bl.py --log logs/lichaam.log --extra tools/lichaam_check.py -- --parts 06,10,20,30,40,50,70 --views none

[lijf] per stand: gaat iets van de arm (bovenarm en verder) door het lichaam (refs/romp_tripo.json, tools/romp_uit_tripo.py)
of door de delen aan clavicle_r? Daarna een reeks omhoog, vooruit en achteruit in stappen van 5 graden: tot welke hoek is
het schoon. De rustpose is de A-pose; omhoog 35 is de arm waterpas opzij, voor 90 is de arm recht vooruit. De clavicula
draait in het spel mee en geeft extra ruimte; hier staat ze stil. Kabels over een gewricht doen niet mee. Het stuk
lichaam reikt tot 42 cm van het gewricht: heup en been zitten er niet in.
"""
import json
import math
import os
import sys

from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.environ["POSES"], os.environ["RASTERS"] = "bouw", "0"      # alleen de functies van pose_check, niet zijn volledige reeks
sys.path.insert(0, os.path.join(HERE, "tools"))
import pose_check as pc  # noqa: E402

d = json.load(open(os.path.join(HERE, "refs", "romp_tripo.json")))
lijf = BVHTree.FromPolygons([Vector(v) for v in d["verts"]], [tuple(t) for t in d["tris"]], epsilon=0.0)
per = pc.per
vast = [(nm, BVHTree.FromPolygons(v, t, epsilon=0.0)) for nm, v, t in per["clavicle_r"]]
VOOR = pc.armkit.WERELD_NAAR_BOUW.to_3x3() @ Vector((0, -1, 0))


def zwaai(as_, g):
    return Matrix.Rotation(math.radians(g), 4, as_)


def toets(pose):
    D = pc.delta(pose)
    uit = {}
    for bot, objs in per.items():
        if bot == "clavicle_r":
            continue
        for nm, v, t in objs:
            b = BVHTree.FromPolygons([D[bot] @ p for p in v], t, epsilon=0.0)
            n = len(b.overlap(lijf))
            if n:
                uit[(nm.split("/")[1], "LICHAAM")] = n
            for vn, vb in vast:
                n = len(b.overlap(vb))
                if n:
                    uit[(nm.split("/")[1], vn.split("/")[1])] = n
    return uit


elleboog = {"lowerarm_r": pc.rot("Z", -39)}
fout = 0
print("=== arm tegen lichaam ===")
for naam, m in (("rust (A-pose)", Matrix.Identity(4)), ("omlaag 20", pc.rot("Y", -20)), ("omlaag 30 (hangend)", pc.rot("Y", -30)), ("vooruit 60", zwaai(pc.LATERAAL, 60)), ("vooruit 90 (recht vooruit)", zwaai(pc.LATERAAL, 90)),
                ("achteruit 40", zwaai(pc.LATERAAL, -40)), ("omhoog 35 (waterpas opzij)", pc.rot("Y", 35)), ("omhoog 55", pc.rot("Y", 55))):
    u = toets({**elleboog, "upperarm_r": m})
    fout += bool(u)
    print(f"[lijf] {naam}: " + ("schoon" if not u else "; ".join(f"{a} x {b} ({n})" for (a, b), n in sorted(u.items(), key=lambda q: -q[1])[:6])))
for naam, f, reeks in (("omhoog", lambda g: pc.rot("Y", g), range(40, 125, 5)), ("vooruit", lambda g: zwaai(pc.LATERAAL, g), range(60, 145, 5)), ("achteruit", lambda g: zwaai(pc.LATERAAL, -g), range(40, 95, 5))):
    tot, wie = None, ""
    for g in reeks:
        u = toets({**elleboog, "upperarm_r": f(g)})
        if u:
            wie = "; ".join(f"{a} x {b}" for (a, b), n in sorted(u.items(), key=lambda q: -q[1])[:3])
            break
        tot = g
    print(f"[lijf] {naam}: schoon tot {tot} graden uit de A-pose" + (f"; daarna {wie}" if wie else " (einde van de reeks)"))
print(f"[check] arm tegen lichaam: {fout} van de 8 standen niet schoon")
