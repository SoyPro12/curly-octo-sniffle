"""Meet per materiaal de gemiddelde basiskleur, metaalwaarde en ruwheid, zoals de camera ze ziet. Hulpmiddel: sinds v4
rekent deel 70 er niet meer mee. Met deel 70 erbij meet je het resultaat, zonder deel 70 wat de bouwers maakten:

  python tools/bl.py --log logs/kleur.log --extra tools/kleur_meting.py -- --parts 10,20,30,40,50,70 --views none

Elke bouwer maakte eigen varianten van de materialen (10_roest_staal, 40_roest_staal, ...). Dit script zet elk materiaal
tijdelijk op "alleen deze ene waarde, zonder licht" en daarna op een egale herkenningskleur, rendert beide vanuit vier
kanten en telt per materiaal het gemiddelde. Uitvoer: regels `[check] meting <materiaal>: ...` en out/kleur_meting.json.
Met deel 70 erbij (het merk m["afgewerkt"]) volgt per metaalsoort: gemiddelde kleur, metaal en ruwheid, de spreiding
binnen de soort over de pixels en over de materialen, en per paar soorten het verschil in kleur (Lab, D65) en ruwheid
naast die spreiding. METING=<pad> kiest een ander json-bestand.
Het doel van de afwerking (de sheet) meet tools/sheet_meting.py.
"""
import json
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import kit  # noqa: E402

SOCKETS = ("Base Color", "Metallic", "Roughness")
VIEWS = ("buiten", "binnen", "voor", "achter")
scene = bpy.context.scene
mats = [m for m in bpy.data.materials if m.use_nodes and m.users and any(n.type == "BSDF_PRINCIPLED" for n in m.node_tree.nodes)]
scene.view_settings.view_transform = "Raw"
scene.view_settings.look, scene.view_settings.exposure, scene.view_settings.gamma = "None", 0.0, 1.0      # deel 70 zet een belichting: die mag de meting niet kleuren
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = False
scene.render.resolution_x = scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "16"      # donker metaal ligt rond 0.02: in 8 bits zijn dat vijf stappen
if scene.world is None:
    kit.studio(scene)
tmp = os.path.join(HERE, "out", "kleur")
os.makedirs(tmp, exist_ok=True)


def lees(pad):
    im = bpy.data.images.load(pad)
    im.colorspace_settings.name = "Non-Color"
    a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
    bpy.data.images.remove(im)
    return a


def render(naam, samples):
    scene.cycles.samples = samples
    scene.render.filepath = os.path.join(tmp, naam + ".png")
    bpy.ops.render.render(write_still=True)
    return lees(scene.render.filepath)


# elk materiaal krijgt een lichtgevende uitgang; wat erin gaat, wisselt per meting
knopen = {}
for i, m in enumerate(mats):
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    uit = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    oud = uit.inputs["Surface"].links[0].from_socket if uit.inputs["Surface"].links else None
    e = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(e.outputs["Emission"], uit.inputs["Surface"])
    knopen[m.name] = (nt, bsdf, uit, oud, e, i)


def zet(socket):
    for naam, (nt, bsdf, uit, oud, e, i) in knopen.items():
        s = e.inputs["Color"]
        for l in list(s.links):
            nt.links.remove(l)
        if socket is None:                      # herkenningskleur: het volgnummer in rood en groen
            s.default_value = ((i % 16 + 0.5) / 16, (i // 16 + 0.5) / 16, 1.0, 1.0)
            continue
        bron = bsdf.inputs[socket]
        if bron.links:
            nt.links.new(bron.links[0].from_socket, s)
        elif socket == "Base Color":
            s.default_value = bron.default_value
        else:
            s.default_value = (bron.default_value,) * 3 + (1.0,)


som = {sk: {m.name: np.zeros(3) for m in mats} for sk in SOCKETS}
tel = {m.name: 0 for m in mats}
per_soort = {}                       # soort -> socket -> lijst met pixels
for view in VIEWS:
    kit.view_camera(scene, view)
    zet(None)
    ident = render(f"id_{view}", 1)
    vol = (ident[..., 3] > 0.999) & (ident[..., 2] > 0.99)
    nr = np.round(ident[..., 0] * 16 - 0.5).astype(int) + 16 * np.round(ident[..., 1] * 16 - 0.5).astype(int)
    maskers = {naam: vol & (nr == k[5]) for naam, k in knopen.items()}
    for naam, mk in maskers.items():
        tel[naam] += int(mk.sum())
    for sk in SOCKETS:
        zet(sk)
        beeld = render(f"{sk.replace(' ', '')}_{view}", 6)
        for naam, mk in maskers.items():
            if mk.any():
                som[sk][naam] += beeld[..., :3][mk].sum(axis=0)
                s = bpy.data.materials[naam].get("afgewerkt")
                if s and s not in ("rubber", "kogel"):
                    per_soort.setdefault(s, {k: [] for k in SOCKETS})[sk].append(beeld[..., :3][mk])

for naam, (nt, bsdf, uit, oud, e, i) in knopen.items():
    if oud is not None:
        nt.links.new(oud, uit.inputs["Surface"])
    nt.nodes.remove(e)

meting = {}
for naam in sorted(tel):
    if tel[naam] < 40:
        print(f"[check] meting {naam}: te weinig pixels ({tel[naam]}), overgeslagen")
        continue
    c = som["Base Color"][naam] / tel[naam]
    me = float(som["Metallic"][naam][0] / tel[naam])
    ru = float(som["Roughness"][naam][0] / tel[naam])
    meting[naam] = {"kleur": [round(float(x), 4) for x in c], "metaal": round(me, 3), "ruwheid": round(ru, 3), "pixels": tel[naam]}
    print(f"[check] meting {naam}: kleur {c[0]:.3f} {c[1]:.3f} {c[2]:.3f} (lineair), metaal {me:.2f}, ruwheid {ru:.2f}, {tel[naam]} pixels")


# ---------- per metaalsoort ----------
def lab(c):
    xyz = np.asarray(c, dtype=np.float64) @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / (0.9505, 1.0, 1.089)
    f = np.where(xyz > 0.008856, np.cbrt(np.maximum(xyz, 1e-9)), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


soorten = {}
for s, d in sorted(per_soort.items()):
    k, me, ru = (np.concatenate(d[sk]) for sk in SOCKETS)
    L = lab(k)
    mid = L.mean(0)
    leden = [v for n, v in meting.items() if bpy.data.materials[n].get("afgewerkt") == s]
    lm = lab(np.array([v["kleur"] for v in leden]))
    rm = np.array([v["ruwheid"] for v in leden])
    c = k.mean(0)
    hexk = "#" + "".join(f"{round(255 * (12.92 * x if x < 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)):02x}" for x in c)
    soorten[s] = {"kleur": [round(float(x), 4) for x in c], "srgb": hexk, "lab": [round(float(x), 1) for x in mid],
                  "metaal": round(float(me[:, 0].mean()), 3), "ruwheid": round(float(ru[:, 0].mean()), 3),
                  "kleur_spreiding_pixels": round(float(np.sqrt(((L - mid) ** 2).sum(1).mean())), 1),
                  "tint_spreiding_pixels": round(float(np.sqrt(((L - mid)[:, 1:] ** 2).sum(1).mean())), 1),
                  "kleur_spreiding_materialen": round(float(np.sqrt(((lm - lm.mean(0)) ** 2).sum(1).mean())), 1),
                  "ruwheid_spreiding_pixels": round(float(ru[:, 0].std()), 3), "ruwheid_spreiding_materialen": round(float(rm.std()), 3),
                  "pixels": len(k)}
    q = soorten[s]
    print(f"[check] soort {s}: kleur {c[0]:.3f} {c[1]:.3f} {c[2]:.3f} {hexk}, Lab {mid[0]:.0f}/{mid[1]:.0f}/{mid[2]:.0f}, metaal {q['metaal']:.2f}, ruwheid {q['ruwheid']:.2f}; "
          f"spreiding binnen de soort: kleur {q['kleur_spreiding_pixels']} (alleen tint {q['tint_spreiding_pixels']}; tussen materialen {q['kleur_spreiding_materialen']}), "
          f"ruwheid {q['ruwheid_spreiding_pixels']} (tussen materialen {q['ruwheid_spreiding_materialen']}); {len(k)} px")
namen = list(soorten)
for i, a in enumerate(namen):
    for b in namen[i + 1:]:
        A, B = soorten[a], soorten[b]
        dk = float(np.linalg.norm(np.array(A["lab"]) - B["lab"]))
        dt = float(np.linalg.norm(np.array(A["lab"])[1:] - B["lab"][1:]))
        print(f"[check] paar {a} / {b}: kleur {dk:.1f} (tint {dt:.1f}), ruwheid {abs(A['ruwheid'] - B['ruwheid']):.3f}; "
              f"grootste spreiding binnen de twee: pixels {max(A['kleur_spreiding_pixels'], B['kleur_spreiding_pixels'])} en {max(A['ruwheid_spreiding_pixels'], B['ruwheid_spreiding_pixels'])}, "
              f"materialen {max(A['kleur_spreiding_materialen'], B['kleur_spreiding_materialen'])} en {max(A['ruwheid_spreiding_materialen'], B['ruwheid_spreiding_materialen'])}")
pad = os.path.join(HERE, os.environ.get("METING", "out/kleur_meting.json"))
with open(pad, "w", encoding="utf-8") as f:
    json.dump({"materialen": meting, "soorten": soorten}, f, indent=1)
print(f"[check] meting: {len(meting)} materialen en {len(soorten)} soorten naar {os.path.relpath(pad, HERE)}")
