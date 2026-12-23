"""Hoe ver kan de pols kantelen voor de hand de onderarm raakt? Draait in Blender, direct na build.py:

  python tools/bl.py --log logs/polsruimte.log --extra tools/pols_ruimte.py -- --parts 30,40 --views none

De hand draait om het polsgewricht. Een punt van de hand blijft daarbij op dezelfde afstand d van het gewricht; alleen
zijn hoek met de lengteas van de hand verandert, en bij kantelen over t graden met hoogstens t. Rollen om de handas
verandert die hoek niet. De hand kan de onderarm dus pas raken waar een punt van de hand en een punt van de onderarm
op dezelfde afstand liggen en hun hoeken minder dan t verschillen.

Per schil van 1 mm rond het gewricht:

  [pols] d 31 mm: onderarm vanaf 121.0 (polsklem_B), hand tot 76.4 (40_duimsteun), ruimte 44.6

en onderaan de kleinste ruimte: tot die hoek is de pols schoon in elke richting en bij elke rol. Het is een ondergrens,
want de twee punten moeten ook nog in hetzelfde vlak door de handas liggen. `tools/pose_check.py` met POLS_RASTER=1
meet de echte botsing in een raster van standen. Kabels over een gewricht (ob["bones"]) doen niet mee.

DOEL=54 (graden) laat de run falen met een regel `[check] pols ... FAIL` als de ruimte kleiner is.
"""
import math
import os
import sys
from collections import defaultdict

import bpy
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import armkit  # noqa: E402
import kit  # noqa: E402

STAP = 0.0004          # zo dicht liggen de meetpunten op elk vlak (m)
HAND = {"hand_r"} | {b for b in armkit.BOTTEN if b.split("_")[0] in ("thumb", "index", "middle", "ring", "pinky")}


def punten(ob, m, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", t)
    t = t.reshape(-1, 3)
    ev.to_mesh_clear()
    co = co @ np.array(m.to_3x3()).T + np.array(m.translation)
    if not len(t):
        return co
    a, b, c = co[t[:, 0]], co[t[:, 1]], co[t[:, 2]]
    rand = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)))
    uit = [co]
    for k in range(2, 40):                       # driehoeken met een lange rand krijgen punten in het vlak erbij
        kies = (rand > STAP * (k - 1)) & ((rand <= STAP * k) | (k == 39))
        if not kies.any():
            continue
        for i in range(k + 1):
            for j in range(k + 1 - i):
                u, v = i / k, j / k
                uit.append(a[kies] * (1 - u - v) + b[kies] * u + c[kies] * v)
    return np.concatenate(uit)


def main():
    root = kit.root()
    inv = root.matrix_world.inverted()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    S = armkit.seg("hand_r").inverted()          # bouwruimte -> handsegment: oorsprong in de pols, X langs de hand
    kant = {"hand": defaultdict(lambda: (-1.0, "")), "arm": defaultdict(lambda: (999.0, ""))}
    for c in bpy.data.collections:
        if not (c.name[:2].isdigit() and 10 <= int(c.name[:2]) < 80):
            continue
        for ob in c.all_objects:
            if ob.type != "MESH" or ob.hide_render or "bone" not in ob.keys():
                continue
            bot = ob["bone"]
            if bot not in HAND and bot != "lowerarm_r":
                continue
            p = punten(ob, S @ inv @ ob.matrix_world, dg)
            d = np.linalg.norm(p, axis=1)
            hoek = np.degrees(np.arccos(np.clip(p[:, 0] / np.maximum(d, 1e-9), -1, 1)))
            schil = np.floor(d * 1000).astype(int)
            for s in np.unique(schil):
                h = hoek[schil == s]
                if bot == "lowerarm_r":
                    if h.min() < kant["arm"][s][0]:
                        kant["arm"][s] = (float(h.min()), ob.name)
                elif h.max() > kant["hand"][s][0]:
                    kant["hand"][s] = (float(h.max()), ob.name)
    print("=== polsruimte: per schil van 1 mm rond het gewricht ===")
    krapst = (999.0, None)
    for s in sorted(set(kant["hand"]) & set(kant["arm"])):
        (ha, na), (hh, nh) = kant["arm"][s], kant["hand"][s]
        ruimte = ha - hh
        if s < 13:                               # binnen de kogel en de kom raken de twee elkaar met opzet
            continue
        print(f"[pols] d {s:2d} mm: onderarm vanaf {ha:5.1f} ({na}), hand tot {hh:5.1f} ({nh}), ruimte {ruimte:5.1f}")
        if ruimte < krapst[0]:
            krapst = (ruimte, s, na, nh)
    if krapst[1] is None:
        print("[check] pols: hand en onderarm delen geen schil buiten de kogel")
        return
    doel = float(os.environ.get("DOEL", "0"))
    oordeel = "" if not doel else (" PASS" if krapst[0] >= doel else " FAIL")
    print(f"[check] pols: schoon tot minstens {krapst[0]:.1f} graden kantelen in elke richting en bij elke rol; krapst op {krapst[1]} mm "
          f"tussen {krapst[2]} en {krapst[3]}" + (f"; doel {doel:.0f}{oordeel}" if doel else ""))


main()
