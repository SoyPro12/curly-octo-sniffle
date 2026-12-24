"""Zet de gebouwde arm op Manny's rustpose en bewaart het resultaat. Draait in Blender, direct na build.py:

  python tools/bl.py --log logs/naar_manny.log --extra tools/naar_manny.py -- --views none

Elk object met ob["bone"] gaat naar  F[bot] @ inverse(G[bot]) @ matrix_in_bouwruimte  (kaders.json): Manny's
rustpose in Blender-ruimte, meters, het personage kijkt langs -Y. Een kabel met ob["bones"] is hier al
gebogen en draagt zijn gewichten als vertexgroepen; het script telt ze. Schrijft out/robotarm_manny.blend met één collectie
LV01_robotarm_hoog, en out/robotarm_manny.json met per object zijn bot. UIT=pad kiest een andere uitvoermap.
"""
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import armkit  # noqa: E402
import kit  # noqa: E402

uit = os.environ.get("UIT") or os.path.join(HERE, "out")
os.makedirs(uit, exist_ok=True)
root = kit.root()
inv = root.matrix_world.inverted()
doel = bpy.data.collections.new("LV01_robotarm_hoog")
bpy.context.scene.collection.children.link(doel)
lijst, kabels, zonder = {}, 0, 0


def buig(ob, botten, m0):
    """Een kabel over een gewricht staat in Manny's rustpose gebogen (de bouwruimte heeft een gestrekte elleboog). Elk punt
    volgt beide botten met een zachte overgang tussen flex_van en flex_tot; dezelfde gewichten staan als vertexgroepen op
    het object, zodat de rig ze kan overnemen."""
    a, b = botten
    Ma, Mb = (armkit.F(x) @ armkit.G(x).inverted() for x in (a, b))
    x0 = armkit.oorsprong(b).x
    v0, v1 = float(ob.get("flex_van", x0 - 0.06)), float(ob.get("flex_tot", x0 + 0.06))
    ga, gb = ob.vertex_groups.new(name=a), ob.vertex_groups.new(name=b)
    for v in ob.data.vertices:
        q = m0 @ v.co
        t = min(max((q.x - v0) / (v1 - v0), 0), 1)
        t = t * t * (3 - 2 * t)
        v.co = Ma.inverted() @ (Ma @ q).lerp(Mb @ q, t)
        ga.add([v.index], 1 - t, "REPLACE")
        gb.add([v.index], t, "REPLACE")
    ob.data.update()
    return Ma


for c in list(bpy.data.collections):
    if not (c.name[:2].isdigit() and 10 <= int(c.name[:2]) < 80):
        continue
    for ob in list(c.all_objects):
        if ob.type != "MESH":
            continue
        if "bone" in ob.keys():
            bot = ob["bone"]
        elif "bones" in ob.keys():
            bot = ob["bones"].split(",")[0].strip()
            kabels += 1
        else:
            zonder += 1
            continue
        m = armkit.F(bot) @ armkit.G(bot).inverted() @ (inv @ ob.matrix_world)
        if "bones" in ob.keys():
            m = buig(ob, [x.strip() for x in ob["bones"].split(",")][:2], inv @ ob.matrix_world)
        ob.parent = None
        ob.matrix_world = m
        ob.name = "LV01_arm_" + ob.name
        for cc in list(ob.users_collection):
            cc.objects.unlink(ob)
        doel.objects.link(ob)
        lijst[ob.name] = {"bone": ob.get("bone"), "bones": ob.get("bones"), "deel": c.name}
json.dump(lijst, open(os.path.join(uit, "robotarm_manny.json"), "w", encoding="utf-8"), indent=1)
for ob in list(bpy.data.objects):
    if ob.name not in doel.objects:
        bpy.data.objects.remove(ob)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(uit, "robotarm_manny.blend"), compress=True)
print(f"[check] naar Manny: {len(lijst)} objecten, waarvan {kabels} kabels over een gewricht; {zonder} zonder bot overgeslagen")
