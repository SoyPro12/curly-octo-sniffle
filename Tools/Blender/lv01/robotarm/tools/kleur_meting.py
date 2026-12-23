"""Meet per materiaal de gemiddelde basiskleur, metaalwaarde en ruwheid, zoals de camera ze ziet. Draait na build.py,
ZONDER deel 70 (anders meet je de al bijgestelde waarden):

  python tools/bl.py --log logs/kleur.log --extra tools/kleur_meting.py -- --parts 10,20,30,40,50 --views none

Elke bouwer maakte eigen varianten van de materialen (10_roest_staal, 40_roest_staal, ...). Dit script zet elk materiaal
tijdelijk op "alleen deze ene waarde, zonder licht" en daarna op een egale herkenningskleur, rendert beide vanuit vier
kanten en telt per materiaal het gemiddelde. Uitvoer: regels `[check] meting <materiaal>: ...` en het bestand
`afwerking_meting.json` in de projectmap. `parts/70_afwerking.py` leest dat bestand en trekt de delen naar één doel per
materiaalsoort. Draai dit opnieuw als een bouwer zijn materialen wijzigt.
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
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = False
scene.render.resolution_x = scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.color_mode = "RGBA"
if scene.world is None:
    kit.studio(scene)
tmp = os.path.join(HERE, "out", "kleur")
os.makedirs(tmp, exist_ok=True)


def lees(pad):
    im = bpy.data.images.load(pad)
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
with open(os.path.join(HERE, "afwerking_meting.json"), "w", encoding="utf-8") as f:
    json.dump(meting, f, indent=1)
print(f"[check] meting: {len(meting)} materialen naar afwerking_meting.json")
