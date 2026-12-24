"""Haalt de rechterschouder uit het Tripo-lichaam en schrijft refs/romp_tripo.json in de bouwruimte (voor 06_romp.py
en voor de toets arm tegen lichaam in tools/lichaam_check.py). Draait met bpy als module:

  python3 tools/romp_uit_tripo.py <lichaam.blend> [straal_m]

Het lichaam staat op Manny's rustpose, dus kaders.json (wereld_naar_bouw) brengt het naar de bouwruimte. Alleen wat
binnen `straal` van het schoudergewricht ligt telt; losse eilandjes kleiner dan 200 driehoeken gaan weg.
"""
import json
import os
import sys

import bpy  # eerst bpy: dat maakt bmesh vindbaar
import bmesh

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import armkit  # noqa: E402

pad, straal = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.42
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(pad))
ob = bpy.data.objects["LV01_T_lichaam"]
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.transform(armkit.WERELD_NAAR_BOUW @ ob.matrix_world)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.length > straal], context="VERTS")
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
gezien, weg = set(), []
for f in bm.faces:
    if f.index in gezien:
        continue
    eiland, rij = [f], [f]
    gezien.add(f.index)
    while rij:
        g = rij.pop()
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in gezien:
                    gezien.add(h.index); eiland.append(h); rij.append(h)
    if len(eiland) < 200:
        weg += eiland
bmesh.ops.delete(bm, geom=weg, context="FACES")
me = bpy.data.meshes.new("romp_tripo")
bm.to_mesh(me)
tmp = bpy.data.objects.new("romp_tripo", me)
bpy.context.scene.collection.objects.link(tmp)
m = tmp.modifiers.new("d", "DECIMATE")
m.ratio = min(1.0, 24000 / max(len(me.polygons), 1))
uit = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
uit.calc_loop_triangles()
d = {"bron": os.path.basename(pad), "straal": straal, "verts": [[round(x, 5) for x in v.co] for v in uit.vertices],
     "tris": [list(t.vertices) for t in uit.loop_triangles]}
json.dump(d, open(os.path.join(HERE, "refs", "romp_tripo.json"), "w"))
print(f"[check] romp_tripo.json: {len(d['verts'])} punten, {len(d['tris'])} driehoeken")
