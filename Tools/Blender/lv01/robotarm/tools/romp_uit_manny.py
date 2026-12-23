"""Haalt de romp (alles behalve de rechterarm) uit manny_basis.blend en zet hem in de bouwruimte van de arm.

  <python met bpy> tools/romp_uit_manny.py <manny_basis.blend> <manny_skelet.json>

Schrijft refs/romp.json (punten en driehoeken, bouwruimte, meters). Dat bestand is een hulpvorm voor previews en
voor de vrije ruimte bij de schouder; het hoort niet bij het model en gaat niet de repo in.
"""
import json, os, sys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
blend, skel = sys.argv[-2], sys.argv[-1]
import kaders_uit_manny as K
F_, G_, W_, _o, _l = K.reken(skel)
bpy.ops.wm.open_mainfile(filepath=blend)
ob = bpy.data.objects["SKM_Manny_Simple"]
me = ob.data
names = {g.index: g.name for g in ob.vertex_groups}
ARM = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
def is_arm(n):
    return n.endswith("_r") and any(a in n for a in ARM)
keep = np.zeros(len(me.vertices), bool)
for v in me.vertices:
    w_arm = sum(g.weight for g in v.groups if is_arm(names[g.group]))
    keep[v.index] = w_arm < 0.5
mw = np.array(ob.matrix_world)
co = np.array([v.co[:] for v in me.vertices])
co = (mw[:3, :3] @ co.T).T + mw[:3, 3]
W = W_
cr = (W[:3, :3] @ co.T).T + W[:3, 3]
me.calc_loop_triangles()
tri = np.array([lt.vertices[:] for lt in me.loop_triangles])
tk = keep[tri].all(axis=1)
tri = tri[tk]
used = np.unique(tri)
remap = -np.ones(len(co), int); remap[used] = np.arange(len(used))
out = {"verts": cr[used].round(5).tolist(), "tris": remap[tri].tolist()}
os.makedirs(os.path.join(HERE, "refs"), exist_ok=True)
json.dump(out, open(os.path.join(HERE, "refs", "romp.json"), "w"))
v = cr[used]
d = np.linalg.norm(v, axis=1)
print("romp: punten", len(v), "driehoeken", len(tri))
for r in (0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10):
    print(f"  punten binnen {r:.2f} m van het schoudergewricht: {(d < r).sum()}")
near = v[d < 0.12]
print("  dichtste punt:", v[d.argmin()].round(4), "afstand", d.min().round(4))
print("  uitersten van de romp binnen 12 cm (bouwruimte): min", near.min(0).round(3), "max", near.max(0).round(3))
# hoe ver steekt de romp uit langs de arm (X) per hoek rond de as, binnen 9 cm van de as
ang = np.degrees(np.arctan2(v[:, 1], v[:, 2])) % 360
rad = np.hypot(v[:, 1], v[:, 2])
for a0 in range(0, 360, 30):
    m = np.abs((ang - a0 + 180) % 360 - 180) < 15
    row = []
    for r1 in (0.03, 0.05, 0.07, 0.09, 0.12):
        mm = m & (rad < r1)
        row.append(f"r<{r1:.2f}: {v[mm, 0].max():+.3f}" if mm.any() else f"r<{r1:.2f}:   --  ")
    print(f"  hoek {a0:3d}: romp reikt langs de arm tot X  " + "  ".join(row))
# afstand van de romp tot het gewricht per richting (bol): poolhoek vanaf +X, en hoek rond de as
u = v / d[:, None]
pol = np.degrees(np.arccos(np.clip(u[:, 0], -1, 1)))
print("  kleinste afstand romp-gewricht per poolhoek (vanaf de armas) en hoek rond de as:")
for p0 in range(0, 181, 30):
    row = []
    for a0 in range(0, 360, 45):
        m = (np.abs(pol - p0) < 15) & (np.abs((ang - a0 + 180) % 360 - 180) < 22.5)
        row.append(f"{d[m].min():.3f}" if m.any() else " --  ")
    print(f"   pool {p0:3d}: " + " ".join(row) + "   (hoek 0,45,...,315)")

# vingertoppen: hoe ver steekt Manny's vinger voorbij het laatste gewricht (langs het laatste kootje)?
for f in K.VINGERS:
    n = f + "_03_r"
    gi = ob.vertex_groups[n].index
    Fi = np.linalg.inv(F_[n])
    best = 0.0; dik = 0.0
    for vtx in me.vertices:
        w = {g.group: g.weight for g in vtx.groups}
        if w.get(gi, 0) > 0.5:
            p = Fi[:3, :3] @ co[vtx.index] + Fi[:3, 3]
            best = max(best, -p[0]); dik = max(dik, float(np.hypot(p[1], p[2])))
    print(f"  {f}: top {best:.4f} m voorbij {n}, grootste straal van het topkootje {dik:.4f}")
