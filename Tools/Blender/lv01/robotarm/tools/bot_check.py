"""Controle na de bouw: hangt elk object aan een bot? Draait in Blender, direct na build.py:

  python tools/bl.py --log logs/botten.log --extra tools/bot_check.py -- --views none

  [bot]   per bot: hoeveel objecten en driehoeken
  [bot]   FOUT: elk object in een deel 10-79 zonder ob["bone"] of ob["bones"], of met een onbekend bot
  [bot]   FOUT: een bot dat volgens parts.json iets moet dragen en niets heeft
"""
import json
import os
import sys
from collections import defaultdict

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import armkit  # noqa: E402

MOET = ["clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "pinky_01_r"] + [f"{f}_{s}_r" for f in ("thumb", "index", "middle", "ring") for s in ("01", "02", "03")]
MAG_NIET = ["pinky_02_r", "pinky_03_r", "index_metacarpal_r", "middle_metacarpal_r", "ring_metacarpal_r", "pinky_metacarpal_r"]
per = defaultdict(lambda: [0, 0])
fout = 0
dg = bpy.context.evaluated_depsgraph_get()
for c in bpy.data.collections:
    if not (c.name[:2].isdigit() and 10 <= int(c.name[:2]) < 80):
        continue
    for ob in c.all_objects:
        if ob.type != "MESH":
            continue
        me = ob.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        if "bone" in ob.keys():
            b = ob["bone"]
            if b not in armkit.BOTTEN:
                print(f"[bot] FOUT: {c.name}/{ob.name} hangt aan onbekend bot '{b}'"); fout += 1
            per[b][0] += 1; per[b][1] += n
        elif "bones" in ob.keys():
            bs = [x.strip() for x in ob["bones"].split(",")]
            if any(x not in armkit.BOTTEN for x in bs) or len(bs) < 2:
                print(f"[bot] FOUT: {c.name}/{ob.name} heeft ongeldige 'bones' = {ob['bones']}"); fout += 1
            per["kabel " + ",".join(bs)][0] += 1; per["kabel " + ",".join(bs)][1] += n
        else:
            print(f"[bot] FOUT: {c.name}/{ob.name} hangt aan geen bot"); fout += 1
for b in sorted(per):
    print(f"[bot] {b}: {per[b][0]} objecten, {per[b][1]} driehoeken")
have = {s.name for s in bpy.data.collections if s.name[:2].isdigit() and 10 <= int(s.name[:2]) < 80 and len(s.all_objects)}
if {"10_schouderbasis", "20_bovenarm", "30_onderarm", "40_hand"} <= have:
    for b in MOET:
        if b not in per:
            print(f"[bot] FOUT: bot {b} draagt niets"); fout += 1
for b in MAG_NIET:
    if b in per:
        print(f"[bot] FOUT: bot {b} hoort niets te dragen ({per[b][0]} objecten)"); fout += 1
print(f"[bot] {sum(v[0] for v in per.values())} objecten, {fout} fouten")
