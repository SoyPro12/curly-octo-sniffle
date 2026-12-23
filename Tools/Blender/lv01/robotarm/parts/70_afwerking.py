"""Afwerking door de lead: trekt de materialen van de vijf delen naar één doel per materiaalsoort.

Elke bouwer maakte eigen varianten (10_roest_staal, 40_roest_staal, ...) omdat de slijtrand van de kit te breed is voor
deze maat. De kleuren kwamen dicht bij elkaar uit, de metaalwaarde en de ruwheid niet: zware roest was in de hand 0.90
metaal en in de onderarm 0.29, en roestig staal was in de hand veel gladder. In het licht gaf dat een roze, koperen
hand naast een doffe bruine arm. Roest is geen metaal: de doelen hieronder volgen de onderarm en de bovenarm, die het
dichtst bij de referentie liggen.

Hoe: `tools/kleur_meting.py` meet per materiaal het gemiddelde (afwerking_meting.json). Dit deel zet achter de
basiskleur, de metaalwaarde en de ruwheid van elk materiaal een vermenigvuldiging met doel/gemeten. Het patroon van de
bouwer (vlekken, randen, putjes) blijft, alleen het gemiddelde schuift. Dit deel maakt geen objecten.
"""
import json
import os

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# doel per soort: basiskleur (lineair), metaal, ruwheid
DOEL = {
    "roest_staal": ((0.070, 0.038, 0.022), 0.68, 0.71),
    "roest_zwaar": ((0.074, 0.030, 0.013), 0.32, 0.84),
    "staal_grijs": ((0.095, 0.078, 0.064), 0.85, 0.51),
    "messing_dof": ((0.160, 0.082, 0.021), 0.80, 0.57),
    "koper_roest": ((0.100, 0.042, 0.017), 0.75, 0.66),
    "rubber_oud": ((0.011, 0.008, 0.006), 0.0, 0.82),
}
# De studio van de kit is afgesteld op blank metaal en belicht een dof oppervlak ruim twee stops te fel: roest met een
# basiskleur van 0.07 kwam als lichtroze in beeld. De bouwers compenseerden dat door roest metaal te maken. Nu roest
# weer dof is, gaat de belichting van de previews omlaag. Dit raakt alleen de previews, niet de materialen.
BELICHTING = -1.3
GRENS = (0.4, 2.5)          # een vermenigvuldiging buiten deze grenzen wijst op een meetfout: dan begrensd en gemeld


def soort(naam):
    kaal = naam.split("_", 1)[1] if naam[:2].isdigit() else naam
    if kaal.startswith("klein_"):
        kaal = kaal[6:]
    return kaal if kaal in DOEL else None


def _factor(doel, gemeten):
    f = doel / max(gemeten, 1e-4)
    return min(max(f, GRENS[0]), GRENS[1]), not (GRENS[0] <= f <= GRENS[1])


def _tussen(nt, socket, maak):
    """Zet een node tussen wat er nu in `socket` gaat en de socket zelf. maak(bron of None) geeft (node, ingang, uitgang)."""
    bron = socket.links[0].from_socket if socket.links else None
    node, ingang, uitgang = maak()
    if bron is not None:
        nt.links.new(bron, ingang)
    else:
        v = socket.default_value
        ingang.default_value = tuple(v) if hasattr(v, "__len__") else v
    nt.links.new(uitgang, socket)
    return node


def build(ctx):
    pad = os.path.join(HERE, "afwerking_meting.json")
    if not os.path.exists(pad):
        print("[report] 70_afwerking: geen afwerking_meting.json, niets bijgesteld")
        return
    meting = json.load(open(pad, encoding="utf-8"))
    ctx.scene.view_settings.exposure = BELICHTING
    gedaan, begrensd = 0, []
    for m in bpy.data.materials:
        s = soort(m.name)
        if s is None or m.name not in meting or not m.use_nodes or m.get("afgewerkt"):
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        kleur, metaal, ruw = DOEL[s]
        g = meting[m.name]
        fk = []
        for d, w in zip(kleur, g["kleur"]):
            f, b = _factor(d, w)
            fk.append(f)
            if b:
                begrensd.append(m.name + " kleur")

        def maak_kleur():
            n = nt.nodes.new("ShaderNodeMixRGB")
            n.blend_type, n.label = "MULTIPLY", "afwerking kleur"
            n.inputs["Fac"].default_value = 1.0
            n.inputs["Color2"].default_value = (*fk, 1.0)
            return n, n.inputs["Color1"], n.outputs["Color"]
        _tussen(nt, bsdf.inputs["Base Color"], maak_kleur)

        for naam, doel, gemeten in (("Metallic", metaal, g["metaal"]), ("Roughness", ruw, g["ruwheid"])):
            if doel == 0.0:
                for l in list(bsdf.inputs[naam].links):
                    nt.links.remove(l)
                bsdf.inputs[naam].default_value = 0.0
                continue
            f, b = _factor(doel, gemeten)
            if b:
                begrensd.append(f"{m.name} {naam}")

            def maak_waarde(f=f, naam=naam):
                n = nt.nodes.new("ShaderNodeMath")
                n.operation, n.use_clamp, n.label = "MULTIPLY", True, "afwerking " + naam
                n.inputs[1].default_value = f
                return n, n.inputs[0], n.outputs[0]
            _tussen(nt, bsdf.inputs[naam], maak_waarde)
        m["afgewerkt"] = True
        gedaan += 1
    print(f"[report] 70_afwerking: {gedaan} materialen bijgesteld naar {len(DOEL)} doelen" +
          (f"; begrensd: {', '.join(begrensd)}" if begrensd else ""))
