"""Afwerking (v5): één laag oud metaal over elk metaalmateriaal van de arm, na de bouw van de delen. Maakt geen objecten.

De blinde keuring van ronde 2 noemde v4 "één roest over alles", met "slijtage alleen in de verf". De laag van v4 legde op
elk metaal dezelfde drie dingen. Deze laag maakt verschil per soort, per plaats en per stuk (groep "afwerking"):

  1. grond     vijf metalen (SOORT): blank grijs staal, bronsbruin staal, oranje doorgeroest staal, geel messing, rood koper;
               elk met zijn eigen ruwheid. Staal en ijzer roesten, messing en koper lopen aan (donker, met wat groen in naden)
  2. tekening  per stuk (STUKKEN): gepoetst, zwart gebrand, met verfresten, roestiger of juist een later vervangstuk
  3. roest     in vlekken en in strepen langs +X (zo loopt het water als de arm hangt); onder bouten een eigen streep
  4. vuil      donker en dof in holtes en naden
  5. blank     smalle gladde zones waar iets schuift: rond elk gewricht (GEWRICHT) en waar een klem op een buis zit (KLEMRANDEN)
  6. sleet     blank metaal op een rand smaller dan een millimeter
  7. vet       in de spleet van elk scharnier: bijna zwart, glanzend, met stof erin

Hoe de laag weet waar ze is: elke mesh krijgt het attribuut aw_pos (de plaats in de bouwruimte, dus ook juist als de arm
in een andere stand staat) en elk object een paar eigenschappen aw_* (zijn gewrichten, de bouten boven een streep, zijn
tekening). De groep leest die met Attribute-nodes. Een object zonder zo'n eigenschap krijgt nul: dan gebeurt er niets.
De kogel van de schouder, de lamp en de rubber doppen (40_dop_oud) krijgen de laag niet.
Doel in cijfers: tools/sheet_meting.py (helderheid van de sheet) en tools/kleur_meting.py (de soorten onderling).
Alles procedureel en voor Cycles (de nodes Ambient Occlusion en Bevel). De spelversie krijgt later gebakken textures.
"""
import math
import re

import armkit
import bpy
import kit
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Kleuren lineair. donker/licht: de grond; metaal en ruw van de grond; blank: kleur van het blote metaal; sleet: hoe blank de
# randen. vlek: hoeveel van het vlak roest (staal) of aanslag (messing, koper) draagt, met drie kleuren (rand, midden, kern),
# de ruwheid en hoeveel metaal er doorheen schijnt. groen: aanslag in naden en rond bussen.
IJZER = ((0.024, 0.0105, 0.005), (0.094, 0.041, 0.015), (0.230, 0.090, 0.021))
# Ronde 3 van de keuring: "blank chroom, helgele messing, egaal oranje koper". Gemeten op het schouderbeeld lag ons koper
# op (114, 57, 20) waar de sheet alles binnen een warm bruin houdt (rood : groen : blauw ongeveer 1 : 0,76 : 0,6). Koper
# en messing zijn daarom minder verzadigd en ruwer, en staal, messing en koper hebben elk meer vlekken.
SOORT = {
    "staal_grijs": dict(donker=(0.042, 0.037, 0.031), licht=(0.160, 0.140, 0.118), metaal=1.0, ruw=0.36, blank=(0.42, 0.385, 0.335), sleet=0.75,
                        vlek=0.36, vkleur=IJZER, vruw=0.60, vmetaal=0.30, groen=0.0),
    "roest_staal": dict(donker=(0.032, 0.0225, 0.0145), licht=(0.130, 0.092, 0.060), metaal=0.92, ruw=0.47, blank=(0.40, 0.33, 0.255), sleet=0.85,
                        vlek=0.34, vkleur=IJZER, vruw=0.74, vmetaal=0.25, groen=0.0),
    "roest_zwaar": dict(donker=(0.034, 0.0160, 0.0075), licht=(0.098, 0.047, 0.0195), metaal=0.45, ruw=0.74, blank=(0.33, 0.235, 0.155), sleet=0.55,
                        vlek=0.82, vkleur=((0.030, 0.0135, 0.006), (0.104, 0.048, 0.0175), (0.215, 0.092, 0.026)), vruw=0.86, vmetaal=0.15, groen=0.0),
    "messing_dof": dict(donker=(0.053, 0.0325, 0.0105), licht=(0.160, 0.105, 0.045), metaal=1.0, ruw=0.44, blank=(0.33, 0.235, 0.115), sleet=0.80,
                        vlek=0.50, vkleur=((0.021, 0.0165, 0.006), (0.062, 0.045, 0.014), (0.052, 0.044, 0.019)), vruw=0.50, vmetaal=0.75, groen=0.45),
    "koper_roest": dict(donker=(0.050, 0.0220, 0.0120), licht=(0.150, 0.068, 0.036), metaal=1.0, ruw=0.46, blank=(0.36, 0.190, 0.115), sleet=0.70,
                        vlek=0.60, vkleur=((0.026, 0.0095, 0.005), (0.070, 0.025, 0.011), (0.036, 0.058, 0.041)), vruw=0.55, vmetaal=0.70, groen=0.70),
}
# Gemiddelde helderheid van het patroon dat de bouwers per soort maken (gemeten in ronde 1). Zet dat patroon rond 1; het telt
# maar voor een kwart mee in licht en donker, dus een bouwer die ernaast zit verschuift het beeld nauwelijks.
BOUWER = {"roest_staal": 0.045, "roest_zwaar": 0.040, "staal_grijs": 0.080, "messing_dof": 0.090, "koper_roest": 0.055, "rubber_oud": 0.008}
RUBBER = (0.011, 0.009, 0.007)
KLAAR = "kogel"               # het kogelstaal komt af uit 10_schouderbasis (donker, vettig, roest in de groeven): alleen meetellen
GEEN_METAAL = ("lamp", "glas", "gloei", "leer", "draad", "vet", "rubber", "romp", "manny", "bot_", "clay", "huid")
BELICHTING = -0.6            # alleen de gewone previews; tools/keur_beelden.py zet zijn eigen licht


def soort(m):
    """Welke soort is dit materiaal? None: geen metaal van de arm, blijft zoals het is."""
    naam = m.name.lower()
    if "kogelstaal" in naam or "kogelbasis" in naam:
        return KLAAR
    if any(w in naam for w in GEEN_METAAL) and not any(s in naam for s in SOORT):
        return None
    for s in SOORT:
        if s in naam:
            return s
    if "messing" in naam or "brons" in naam:
        return "messing_dof"
    if "koper" in naam:
        return "koper_roest"
    b = bsdf_van(m)
    if b is None:
        return None
    s = b.inputs["Metallic"]
    return "roest_staal" if s.links or s.default_value > 0.3 else None      # een eigen materiaal van een bouwer (las, plaat)


def bsdf_van(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None


# ---------- wat er per stuk anders is ----------
# naam (regex) -> extra vlekken, glans (gepoetst in de lengte), helderheid van de grond; daarna verf: kleur en hoeveel er nog zit
STUKKEN = [
    (r"bovenarm_buis_A$", (0.16, 0.36, 0.78), None, 0),
    (r"bovenarm_stang_C$", (0.0, 0.85, 1.05), None, 0),
    (r"bovenarm_buis_C$", (-0.10, 0.60, 1.20), None, 0),
    (r"bovenarm_huls_A$", (0.10, 0.10, 0.90), None, 0),
    (r"^hoofdbuis$", (0.12, 0.45, 0.88), None, 0),
    (r"^zijstang_135$", (-0.05, 0.75, 1.10), None, 0),
    (r"^zijstang_45$", (0.10, 0.20, 0.90), None, 0),
    (r"bovenarm_lampplaat$", (0.08, 0.0, 1.0), (0.026, 0.028, 0.019), 0.58),            # verfresten: ooit groenzwart
    (r"bovenarm_kraag$", (0.12, 0.10, 0.85), None, 0),
    (r"bovenarm_klem_0_voor$", (-0.22, 0.50, 1.45), None, 0),                            # later vervangen: lichter dan de achterhelft
    (r"bovenarm_klem_0_achter$", (0.18, 0.0, 0.85), None, 0),
    (r"bovenarm_klem_1$", (-0.04, 0.25, 1.05), None, 0),
    (r"bovenarm_strook_(134|268)$", (0.16, 0.0, 0.90), None, 0),
    (r"bovenarm_strook_(92|222)$", (-0.12, 0.35, 1.15), None, 0),
    (r"bovenarm_vorkplaat", (-0.04, 0.20, 0.90), None, 0),
    (r"bovenarm_naafschijf$", (-0.10, 0.40, 1.00), None, 0),
    (r"^klem_2_(ring|omslag|oor)", (-0.05, 0.25, 0.80), (0.0125, 0.0118, 0.0125), 0.52),    # in het vuur gesmeed: zwarte huid, blank op de hamerslagen
    (r"^klem_3_band$", (-0.05, 0.60, 1.15), None, 0),
    (r"^polsklem_A$", (0.10, 0.15, 1.00), None, 0),
    (r"^polsklem_B$", (-0.25, 0.10, 0.85), None, 0),
    (r"^polskegel$", (-0.15, 0.35, 0.80), None, 0),
    (r"^40_rugplaat$", (-0.10, 0.60, 1.10), None, 0),                                      # blank gewreven in het midden
    (r"^40_dwarsband_1$", (0.05, 0.40, 1.00), None, 0),
    (r"^40_duimkap$", (0.14, 0.0, 0.90), None, 0),
    (r"^40_(index_02|middle_01|ring_02|thumb_02)$", (-0.14, 0.45, 1.15), None, 0),
    (r"^40_(index_01|ring_01|middle_03)$", (0.08, 0.10, 0.90), None, 0),
]
BUIZEN = re.compile(r"bovenarm_(buis_[ABC]|stang_C|dunne_stang_\d+)$|^(hoofdbuis|zijstang_\d+|dunne_stang_\d+|polsas|polsstangen)$")
PLATEN = re.compile(r"bovenarm_(kraag|lampplaat|klem_0_\w+|klem_1|vorkplaat_\w+|naafschijf|brugblok|strook_\d+)$|^(klem_2_ring|polsklem_[AB]|40_rugplaat|40_handring|10_basisflens|10_stompkom)$")
BOUTEN = re.compile(r"nagel|bout|schroef|moer|las")
NBRON = 5                    # zoveel strepen onder een bout per plaat


def gewrichten():
    """naam (regex) -> lijst van (midden, as, vet, blank). vet = (afstand langs de as, halve breedte, tot straal); blank = (straal,
    halve breedte, tot afstand langs de as). Uit parts.json (botten, interfaces)."""
    ex, px = armkit.oorsprong("lowerarm_r"), armkit.oorsprong("hand_r")
    X, Z, O = Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 0, 0))
    vork = (ex, Z, (0.0225, 0.0018, 0.0240), (0.0202, 0.0026, 0.0238))
    naaf = (ex, Z, (0.0318, 0.0016, 0.0290), (0.0128, 0.0020, 0.0500))
    pen = (ex, Z, (0.0455, 0.0016, 0.0085), (0.0, 0.0, 0.0))
    pols = (px, X, (0.0040, 0.0013, 0.0150), (0.0092, 0.0050, 0.0125))
    tand = Vector((0.5, 0.45, -0.74)).normalized()
    c = armkit.as_c()
    # de tong zelf krijgt alleen vet: met de blanke zone erbij was haar hele vat zilver (de zone is een straal, geen strook)
    g = [(r"^tong|las_tong", [(ex, Z, vork[2], (0.0, 0.0, 0.0))]),
         (r"bovenarm_(vorkplaat|vork_verst|brugblok)", [vork]),
         (r"bovenarm_(naaf|pen$|penmoer)", [naaf, pen]),
         (r"bovenarm_kogelpan", [(O, X, (0.0325, 0.0020, 0.0240), (0.0210, 0.0030, 0.0420))]),
         (r"bovenarm_mechaniek", [(O, tand, (0.0570, 0.0040, 0.0048), (0.0114, 0.0014, 0.0620))]),
         (r"^10_tandwiel_groot", [(O, c, (0.0425, 0.0018, 0.0170), (0.0232, 0.0016, 0.0600))]),
         (r"^10_tandwiel_klein", [(O, c, (0.0435, 0.0018, 0.0140), (0.0155, 0.0014, 0.0600))]),
         (r"^10_steel", [(O, c, (0.0425, 0.0050, 0.0165), (0.0140, 0.0010, 0.0380))]),
         (r"^40_polskogel|^polskom|^las_kom", [pols])]

    def vinger(bot):
        duim = bot.startswith("thumb")
        as_ = armkit.seg(bot).to_3x3() @ Z
        return (armkit.oorsprong(bot), as_, (0.0039, 0.0013, 0.0096) if duim else (0.0035, 0.0012, 0.0088),
                (0.0077, 0.0012, 0.0074) if duim else (0.0067, 0.0011, 0.0066))
    for f in ("index", "middle", "ring", "thumb"):
        for i in (1, 2, 3):
            g.append((rf"^40_{f}_0{i}$", [vinger(f"{f}_0{k}_r") for k in (i, i + 1) if k < 4]))
    for f in ("index", "middle", "ring", "pinky"):
        g.append((rf"^40_middenhand_{f}$", [vinger(f"{f}_01_r")]))
    g += [(r"^40_pinkstomp", [vinger("pinky_01_r")]), (r"^40_(duimsteun|handring|duimkap)", [vinger("thumb_01_r")])]
    return [(re.compile(p), v) for p, v in g]


def klemranden():
    """(richting, plaats langs die richting) van elke rand waar een klem of ring op een buis zit, 1 mm ernaast."""
    B, D = ({i["id"]: i for i in kit.P["parts"][d]["items"]} for d in ("20_bovenarm", "30_onderarm"))
    uit = [((1, 0, 0), x) for x in (B["kraag"]["x"][1] + 0.002, B["klem_1"]["x"][0] - 0.0015, B["klem_1"]["x"][1] + 0.0015,
                                    D["klem_2"]["x"][1] + 0.002, D["polsklem_A"]["x"][0] - 0.002, D["polsklem_A"]["x"][1] + 0.002)]
    for k, teken in ((B["klem_0"], 1), (D["klem_3"], -1)):
        h = math.radians(k["scheef"]["graden"])
        r = (math.cos(h), teken * math.sin(h), 0)
        m, b = sum(k["x"]) / 2 * r[0], (k["x"][1] - k["x"][0]) / 2
        uit += [(r, m - b - 0.0015), (r, m + b + 0.0025)]
    return uit


# ---------- de groep ----------
def groep():
    g = bpy.data.node_groups.get("afwerking")
    if g:
        return g
    g = bpy.data.node_groups.new("afwerking", "ShaderNodeTree")
    N, L = g.nodes, g.links
    F, K_, V_ = "NodeSocketFloat", "NodeSocketColor", "NodeSocketVector"
    for naam, st in (("Patroon", F), ("Donker", K_), ("Licht", K_), ("Blank", K_), ("Metaal", F), ("Ruw", F), ("Sleet", F), ("Vlek", F),
                     ("Vlekrand", K_), ("Vlekmidden", K_), ("Vlekkern", K_), ("Vlekruw", F), ("Vlekmetaal", F), ("Groen", F), ("Normal", V_)):
        g.interface.new_socket(naam, in_out="INPUT", socket_type=st)
    for naam, st in (("Kleur", K_), ("Metaal", F), ("Ruw", F), ("Normal", V_)):
        g.interface.new_socket(naam, in_out="OUTPUT", socket_type=st)
    IN, UIT = N.new("NodeGroupInput").outputs, N.new("NodeGroupOutput").inputs

    def vul(sock, w):
        if hasattr(w, "is_output"):
            L.new(w, sock)
        else:
            sock.default_value = w

    def reken(op, a, b=0.0, klem=False):
        n = N.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, klem
        vul(n.inputs[0], a)
        vul(n.inputs[1], b)
        return n.outputs[0]

    def maal(a, b):
        return reken("MULTIPLY", a, b)

    def plus(a, b, klem=False):
        return reken("ADD", a, b, klem)

    def min_(a, b, klem=False):
        return reken("SUBTRACT", a, b, klem)

    def bereik(x, a, b, c=0.0, d=1.0, zacht=True):
        n = N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP" if zacht else "LINEAR"
        for naam, w in (("Value", x), ("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            vul(n.inputs[naam], w)
        return n.outputs["Result"]

    def meng(f, a, b, soort_="MIX"):
        n = N.new("ShaderNodeMixRGB")
        n.blend_type = soort_
        for i, w in zip(("Fac", "Color1", "Color2"), (f, a, b)):
            vul(n.inputs[i], w)
        return n.outputs["Color"]

    def naar(f, a, b):
        """a wordt b waar f 1 is (getallen)."""
        return bereik(f, 0.0, 1.0, a, b, False)

    def vec(op, a, b=None, uit=0, schaal=None):
        n = N.new("ShaderNodeVectorMath")
        n.operation = op
        vul(n.inputs[0], a)
        if b is not None:
            vul(n.inputs[1], b)
        if schaal is not None:
            vul(n.inputs["Scale"], schaal)
        return n.outputs[uit]

    def eigen(naam, uit="Vector", soort_="OBJECT"):
        n = N.new("ShaderNodeAttribute")
        n.attribute_type, n.attribute_name = soort_, naam
        return n.outputs[uit]

    def delen(v):
        n = N.new("ShaderNodeSeparateXYZ")
        L.new(v, n.inputs[0])
        return n.outputs

    def ruis(schaal, detail=5.0, ruw=0.6, vervorm=0.0, waar=None):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = schaal, detail
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = ruw, vervorm
        L.new(waar or plek, n.inputs["Vector"])
        return next(o for o in n.outputs if o.name in ("Fac", "Factor"))

    # plaats: objectcoördinaat plus een sprong per object; bouw = de plaats op de arm in de bouwruimte
    toeval = N.new("ShaderNodeObjectInfo").outputs["Random"]
    sprong = N.new("ShaderNodeVectorMath")
    sprong.operation = "MULTIPLY_ADD"
    L.new(toeval, sprong.inputs[0])
    sprong.inputs[1].default_value = (7.0, 5.0, 3.0)
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], sprong.inputs[2])
    plek = sprong.outputs[0]
    bouw = eigen("aw_pos", soort_="GEOMETRY")
    lang = vec("ADD", vec("MULTIPLY", bouw, (0.07, 1.0, 1.0)), vec("SCALE", (0.0, 3.0, 5.0), schaal=toeval))

    grof = ruis(70.0, 6.0, 0.62, 0.6)         # vlekken van ongeveer een halve tot twee centimeter
    midden = ruis(330.0, 5.0, 0.65)
    fijn = ruis(1500.0, 2.0, 0.6)             # putjes van een halve millimeter
    veeg = ruis(38.0, 3.0, 0.55, 0.8)         # grote, zachte wisseling
    streep = ruis(420.0, 3.0, 0.6, 0.0, lang)         # banen van 2 tot 4 mm breed die langs de arm lopen
    kras = ruis(2300.0, 2.0, 0.6, 0.0, lang)          # trekkrassen in de lengte
    wiebel = min_(midden, 0.5)

    tek = delen(eigen("aw_tek"))                      # extra vlekken, glans, helderheid - 1

    # insluiting op millimeters: een wijde holte (7 mm) en de naad zelf (AO kijkt dichterbij door de macht)
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 6
    ao.inputs["Distance"].default_value = 0.007
    dicht = min_(1.0, ao.outputs["AO"])
    holte = bereik(plus(dicht, maal(wiebel, 0.35)), 0.12, 0.62)

    # rand: verschil tussen de afgeronde en de echte normaal
    bev, geo = N.new("ShaderNodeBevel"), N.new("ShaderNodeNewGeometry")
    bev.samples = 6
    bev.inputs["Radius"].default_value = 0.0008
    rand = bereik(vec("DOT_PRODUCT", bev.outputs["Normal"], geo.outputs["Normal"], "Value"), 0.992, 0.925)
    rand = maal(rand, bereik(plus(midden, maal(veeg, 0.5)), 0.56, 0.78))          # onderbroken, niet als een lijn getrokken
    rand = maal(rand, min_(1.0, maal(holte, 0.9)))
    rand = reken("MULTIPLY", rand, IN["Sleet"], True)

    # blank en vet rond de gewrichten van dit object
    blank, vet = None, None
    for i in (1, 2):
        d = vec("SUBTRACT", bouw, eigen(f"aw_c{i}"))
        as_ = eigen(f"aw_a{i}")
        h = vec("DOT_PRODUCT", d, as_, "Value")
        straal = vec("LENGTH", vec("SUBTRACT", d, vec("SCALE", as_, schaal=h)), uit="Value")
        h = reken("ABSOLUTE", h)
        v, b = delen(eigen(f"aw_v{i}")), delen(eigen(f"aw_b{i}"))
        s = maal(reken("MULTIPLY", min_(v[1], reken("ABSOLUTE", min_(h, v[0]))), 2200.0, True),
                 reken("MULTIPLY", min_(v[2], plus(straal, maal(wiebel, 0.004))), 900.0, True))
        k = maal(reken("MULTIPLY", min_(b[1], reken("ABSOLUTE", min_(straal, b[0]))), 1600.0, True), reken("MULTIPLY", min_(b[2], h), 1600.0, True))
        vet, blank = (s, k) if vet is None else (reken("MAXIMUM", vet, s), reken("MAXIMUM", blank, k))
    # blank waar een klem op een buis zit: de buis is er ooit in verschoven
    schuif = None
    for r, x in klemranden():
        s = min_(0.0036, reken("ABSOLUTE", min_(vec("DOT_PRODUCT", bouw, r, "Value"), x)))
        schuif = s if schuif is None else reken("MAXIMUM", schuif, s)
    schuif = maal(reken("MULTIPLY", plus(schuif, maal(wiebel, 0.0035)), 700.0, True), eigen("aw_buis", "Fac"))
    blank = maal(reken("MAXIMUM", blank, schuif), bereik(plus(maal(kras, 0.6), maal(streep, 0.4)), 0.38, 0.54, 0.30, 1.0))

    # 1. grond: het patroon van de bouwer samen met de grote wisseling
    toon_ = plus(maal(IN["Patroon"], 0.26), bereik(veeg, 0.30, 0.72, -0.05, 0.48))
    toon_ = plus(toon_, bereik(midden, 0.35, 0.68, -0.12, 0.16))
    toon_ = plus(toon_, maal(min_(toeval, 0.5), 0.26))
    toon_ = plus(toon_, maal(tek[2], 0.8), True)
    kleur = meng(toon_, IN["Donker"], IN["Licht"])
    ruw = plus(IN["Ruw"], bereik(midden, 0.35, 0.70, 0.05, -0.04))
    # 2. tekening: gepoetst in de lengte, met trekkrassen
    poets = maal(tek[1], bereik(plus(maal(streep, 0.45), maal(veeg, 0.55)), 0.40, 0.58))
    poets = maal(poets, bereik(kras, 0.30, 0.52, 0.55, 1.0))
    kleur = meng(maal(poets, 0.55), kleur, IN["Blank"])
    ruw = min_(ruw, maal(poets, 0.09))
    metaal = IN["Metaal"]
    #    verfresten: bladdert af in schilfers, met een donkere rand eromheen
    zit = eigen("aw_verfs", "Fac")
    schil = plus(maal(grof, 0.66), maal(midden, 0.34))
    schil = plus(schil, maal(bereik(ao.outputs["AO"], 0.97, 0.80), 0.05))
    gr = min_(0.72, maal(zit, 0.40))
    verf = maal(bereik(schil, gr, plus(gr, 0.012)), reken("GREATER_THAN", zit, 0.01))
    bijna = maal(bereik(schil, min_(gr, 0.035), gr), reken("GREATER_THAN", zit, 0.01))
    kleur = meng(maal(bijna, 0.65), kleur, IN["Vlekrand"])
    kleur = meng(verf, kleur, meng(bereik(veeg, 0.35, 0.65, 0.0, 0.5), eigen("aw_verf", "Color"), (0.055, 0.050, 0.041, 1)))
    ruw = naar(verf, ruw, 0.50)
    metaal = maal(metaal, min_(1.0, maal(verf, 0.95)))

    # 3. roest of aanslag in vlekken: kruipt uit de holtes en loopt in strepen langs de arm
    grens = min_(0.70, maal(plus(IN["Vlek"], tek[0]), 0.36))
    grens = min_(grens, maal(min_(toeval, 0.5), 0.05))
    bron = plus(plus(maal(grof, 0.62), maal(midden, 0.16)), maal(streep, 0.22))
    bron = plus(bron, maal(dicht, 0.13))
    bron = min_(bron, maal(verf, 0.10))
    vlek = bereik(bron, grens, plus(grens, 0.055))
    kern = bereik(bron, plus(grens, 0.05), plus(grens, 0.19))
    #    onder een bout of een las: een streep naar +X, die smaller en lichter wordt
    loop = None
    for i in range(NBRON):
        d = vec("SUBTRACT", bouw, eigen(f"aw_s{i}"))
        dx = delen(d)[0]
        zij = vec("LENGTH", vec("MULTIPLY", d, (0.0, 1.0, 1.0)), uit="Value")
        s = maal(reken("MULTIPLY", min_(0.0031, plus(zij, maal(dx, 0.07))), 700.0, True), reken("MULTIPLY", plus(dx, 0.0004), 900.0, True))
        s = maal(s, reken("MULTIPLY", min_(0.020, dx), 75.0, True))
        loop = s if loop is None else reken("MAXIMUM", loop, s)
    loop = maal(loop, bereik(streep, 0.34, 0.56, 0.25, 1.0))
    rk = meng(bereik(midden, 0.36, 0.66), IN["Vlekrand"], IN["Vlekmidden"])
    rk = meng(maal(kern, bereik(fijn, 0.40, 0.62)), rk, IN["Vlekkern"])
    put = bereik(fijn, 0.56, 0.68)
    rk = meng(maal(put, 0.70), rk, (0.010, 0.006, 0.004, 1))
    kleur = meng(vlek, kleur, rk)
    kleur = meng(maal(loop, 0.85), kleur, meng(bereik(streep, 0.45, 0.65), IN["Vlekrand"], IN["Vlekkern"]))
    vuil = reken("MAXIMUM", vlek, maal(loop, 0.85))
    metaal = maal(metaal, naar(vuil, 1.0, IN["Vlekmetaal"]))
    ruw = naar(vuil, ruw, IN["Vlekruw"])
    #    groen op koper en messing: alleen waar het vocht blijft staan
    groen = maal(IN["Groen"], maal(bereik(dicht, 0.16, 0.42), bereik(grof, 0.46, 0.60)))
    kleur = meng(groen, kleur, meng(bereik(midden, 0.35, 0.65), (0.012, 0.020, 0.014, 1), (0.050, 0.098, 0.070, 1)))
    metaal = maal(metaal, min_(1.0, maal(groen, 0.9)))
    ruw = naar(groen, ruw, 0.75)

    # 4. vuil in de holtes: donkerder in de wijde holte, zwart in de naad zelf
    kleur = meng(holte, kleur, (0.70, 0.64, 0.57, 1), "MULTIPLY")
    naad = bereik(dicht, 0.44, 0.82)
    kleur = meng(maal(naad, 0.86), kleur, (0.0210, 0.0155, 0.0115, 1))
    metaal = maal(metaal, min_(1.0, maal(naad, 0.85)))
    ruw = plus(ruw, maal(holte, 0.10), True)

    # 5 en 6. blank waar het schuift, en sleet op de randen
    bloot = reken("MAXIMUM", rand, maal(blank, 0.92))
    kleur = meng(bloot, kleur, meng(maal(blank, bereik(kras, 0.35, 0.60)), IN["Blank"], (0.82, 0.80, 0.77, 1), "MULTIPLY"))
    metaal = plus(metaal, maal(bloot, 0.9), True)
    ruw = naar(maal(rand, 0.6), ruw, 0.24)
    ruw = naar(blank, ruw, 0.36)          # satijn, geen spiegel: op 0.25 lichtten banden en buizen wit op in de armbeelden

    # 7. vet: bijna zwart en glanzend, met stof erin
    vet = maal(vet, bereik(midden, 0.28, 0.44, 0.45, 1.0))
    stof = maal(bereik(fijn, 0.55, 0.66), bereik(grof, 0.40, 0.60))
    kleur = meng(maal(vet, 0.95), kleur, meng(maal(stof, 0.7), (0.0060, 0.0050, 0.0042, 1), (0.060, 0.047, 0.034, 1)))
    metaal = maal(metaal, min_(1.0, vet))
    ruw = naar(vet, ruw, naar(stof, 0.16, 0.65))
    ruw = reken("MAXIMUM", ruw, 0.14)

    # reliëf: de roest staat iets op en is geput; het blote metaal heeft ondiepe deukjes; verf ligt erbovenop
    ho = plus(maal(vlek, 0.35), maal(maal(put, vlek), -0.8))
    ho = plus(ho, maal(midden, naar(vlek, 0.30, 0.8)))
    ho = plus(ho, maal(verf, 0.35))
    b = N.new("ShaderNodeBump")
    vul(b.inputs["Strength"], naar(reken("MAXIMUM", blank, maal(poets, 0.7)), 0.55, 0.10))
    b.inputs["Distance"].default_value = 0.00035
    L.new(ho, b.inputs["Height"])
    #    de deukjes en korrel van de bouwer verdwijnen waar het metaal glad geschuurd is
    glad = reken("MAXIMUM", maal(blank, 0.85), maal(poets, 0.70))
    basis = vec("ADD", vec("SCALE", IN["Normal"], schaal=min_(1.0, glad)), vec("SCALE", geo.outputs["Normal"], schaal=glad))
    L.new(vec("NORMALIZE", basis), b.inputs["Normal"])

    for naam, w in (("Kleur", kleur), ("Metaal", metaal), ("Ruw", ruw), ("Normal", b.outputs["Normal"])):
        L.new(w, UIT[naam])
    return g


# ---------- per materiaal ----------
def leg(m, s):
    """Zet de groep tussen wat de bouwer op de shader aansloot en de shader zelf."""
    nt, b, d = m.node_tree, bsdf_van(m), SOORT[s]
    for n in nt.nodes:                       # de holtes en randen van de bouwer tellen nog maar voor een kwart mee
        if n.type in ("AMBIENT_OCCLUSION", "BEVEL"):
            n.samples = 2
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree, g.label = groep(), "afwerking"
    sock = b.inputs["Base Color"]
    if sock.links:
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(sock.links[0].from_socket, bw.inputs[0])
        deel = nt.nodes.new("ShaderNodeMath")
        deel.operation = "MULTIPLY"
        deel.inputs[1].default_value = 1.0 / BOUWER[s]
        nt.links.new(bw.outputs[0], deel.inputs[0])
        klem = nt.nodes.new("ShaderNodeClamp")
        klem.inputs["Max"].default_value = 2.6
        nt.links.new(deel.outputs[0], klem.inputs["Value"])
        nt.links.new(klem.outputs[0], g.inputs["Patroon"])
    else:
        g.inputs["Patroon"].default_value = 1.0
    if b.inputs["Normal"].links:
        nt.links.new(b.inputs["Normal"].links[0].from_socket, g.inputs["Normal"])
    else:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nt.links.new(geo.outputs["Normal"], g.inputs["Normal"])
    for naam, w in (("Donker", d["donker"]), ("Licht", d["licht"]), ("Blank", tuple(v * 0.78 for v in d["blank"])), *zip(("Vlekrand", "Vlekmidden", "Vlekkern"), d["vkleur"])):
        g.inputs[naam].default_value = (*w, 1.0)
    for naam, w in (("Metaal", "metaal"), ("Ruw", "ruw"), ("Sleet", "sleet"), ("Vlek", "vlek"), ("Vlekruw", "vruw"), ("Vlekmetaal", "vmetaal"), ("Groen", "groen")):
        g.inputs[naam].default_value = d[w]
    for uit, naar in (("Kleur", "Base Color"), ("Metaal", "Metallic"), ("Ruw", "Roughness"), ("Normal", "Normal")):
        nt.links.new(g.outputs[uit], b.inputs[naar])


def rubber(m):
    """Oud rubber: geen metaal, dof, en één donkere kleur met het patroon van de bouwer."""
    nt, b = m.node_tree, bsdf_van(m)
    for l in list(b.inputs["Metallic"].links):
        nt.links.remove(l)
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Specular IOR Level"].default_value = 0.18
    sock = b.inputs["Base Color"]
    if sock.links:
        bw, deel, klem, mx = (nt.nodes.new("ShaderNode" + x) for x in ("RGBToBW", "Math", "Clamp", "MixRGB"))
        nt.links.new(sock.links[0].from_socket, bw.inputs[0])
        deel.operation = "DIVIDE"
        nt.links.new(bw.outputs[0], deel.inputs[0])
        deel.inputs[1].default_value = BOUWER["rubber_oud"]
        klem.inputs["Min"].default_value, klem.inputs["Max"].default_value = 0.3, 3.5
        nt.links.new(deel.outputs[0], klem.inputs["Value"])
        mx.blend_type = "MULTIPLY"
        mx.inputs["Fac"].default_value = 1.0
        mx.inputs["Color1"].default_value = (*RUBBER, 1.0)
        nt.links.new(klem.outputs[0], mx.inputs["Color2"])
        nt.links.new(mx.outputs["Color"], sock)


# ---------- per object ----------
def eilanden(me, P):
    """Middens en maten van de losse stukken in een mesh (een samengevoegd object vol bouten is er een per bout)."""
    n = len(P)
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    a, b = e[::2], e[1::2]
    lab = np.arange(n)
    while True:
        m = np.minimum(lab[a], lab[b])
        nieuw = lab.copy()
        np.minimum.at(nieuw, a, m)
        np.minimum.at(nieuw, b, m)
        nieuw = nieuw[nieuw]
        if (nieuw == lab).all():
            break
        lab = nieuw
    _, w = np.unique(lab, return_inverse=True)
    k = w.max() + 1
    lo, hi = np.full((k, 3), 9.0), np.full((k, 3), -9.0)
    np.minimum.at(lo, w, P)
    np.maximum.at(hi, w, P)
    return (lo + hi) / 2, (hi - lo).max(1)


def kaal(naam):
    return re.sub(r"\.\d+$", "", naam)


def merk():
    """Geeft elke metalen mesh haar plaats in de bouwruimte mee en elk object wat het van zichzelf moet weten."""
    bpy.context.view_layer.update()
    inv = kit.root().matrix_world.inverted()
    gw = gewrichten()
    metaal = [o for o in bpy.data.objects if o.type == "MESH" and any(s.material and s.material.get("afgewerkt") in SOORT for s in o.material_slots)]
    plaats, tel = {}, dict(gewricht=0, stuk=0, buis=0, streep=0)
    for o in metaal:
        if o.data.users > 1:                                # kopieën van kit.radial delen een mesh, maar niet hun plaats
            o.data = o.data.copy()
        me, M = o.data, inv @ o.matrix_world
        P = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", P)
        P = P.reshape(-1, 3) @ np.array(M.to_3x3()).T + np.array(M.translation)
        plaats[o.name] = P
        at = me.attributes.get("aw_pos") or me.attributes.new("aw_pos", "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", P.astype(np.float32).ravel())
        naam = kaal(o.name)
        for p, lijst in gw:
            if p.search(naam):
                for i, (c, a, v, b) in enumerate(lijst, 1):
                    o[f"aw_c{i}"], o[f"aw_a{i}"], o[f"aw_v{i}"], o[f"aw_b{i}"] = ([float(x) for x in w] for w in (c, a, v, b))
                tel["gewricht"] += 1
                break
        for p, t, vk, vs in STUKKEN:
            if re.search(p, naam):
                o["aw_tek"] = [t[0], t[1], t[2] - 1.0]
                if vk:
                    o["aw_verf"], o["aw_verfs"] = list(vk), float(vs)
                tel["stuk"] += 1
                break
        if BUIZEN.search(naam):
            o["aw_buis"] = 1.0
            tel["buis"] += 1
    # strepen: zoek boven elke plaat de bouten waaronder nog plaat ligt, en neem er hoogstens NBRON die ver uit elkaar staan
    bouten = []
    for o in metaal:
        if BOUTEN.search(o.name) or PLATEN.search(kaal(o.name)):
            mid, maat = eilanden(o.data, plaats[o.name])
            bouten += [tuple(m) for m, g in zip(mid, maat) if 0.0015 < g < 0.011]
    for o in metaal:
        if not PLATEN.search(kaal(o.name)):
            continue
        P = plaats[o.name]
        me = o.data
        boom = BVHTree.FromPolygons([Vector(p) for p in P], [tuple(p.vertices) for p in me.polygons])
        lo, hi = P.min(0) - 0.003, P.max(0) + 0.003
        kan = [b for b in bouten if all(lo[i] < b[i] < hi[i] for i in range(3))]
        kan = [b for b in kan if boom.find_nearest(b, 0.003)[0] and boom.find_nearest((b[0] + 0.005, b[1], b[2]), 0.0028)[0]]
        kies = []
        while kan and len(kies) < NBRON:                      # eerst de buitenkant, dan telkens de verste
            b = min(kan, key=lambda q: q[2]) if not kies else max(kan, key=lambda q: min(math.dist(q, k) for k in kies))
            if kies and min(math.dist(b, k) for k in kies) < 0.004:
                break
            kies.append(b)
            kan.remove(b)
        for i, b in enumerate(kies):
            o[f"aw_s{i}"] = [float(x) for x in b]
        tel["streep"] += len(kies)
    return tel


def build(ctx):
    ctx.scene.view_settings.exposure = BELICHTING
    tel, niet = {}, []
    for m in list(bpy.data.materials):
        if not m.node_tree or not m.users or m.get("afgewerkt") or bsdf_van(m) is None:
            continue
        s = soort(m)
        if s in SOORT:
            leg(m, s)
        elif s is None and "rubber" in m.name:
            s = "rubber"
            rubber(m)
        elif s is None:
            niet.append(m.name)
            continue
        m["afgewerkt"] = s
        tel[s] = tel.get(s, 0) + 1
    print(f"[report] 70_afwerking: laag op {sum(v for k, v in tel.items() if k in SOORT)} metaalmaterialen; alles per soort: "
          f"{', '.join(f'{k} {v}' for k, v in sorted(tel.items()))}; onaangeraakt: {', '.join(niet) or 'geen'}")
    n = merk()
    print(f"[report] 70_afwerking: objecten met een gewricht {n['gewricht']}, met een eigen tekening {n['stuk']}, buizen met schuurplekken {n['buis']}, strepen onder bouten {n['streep']}")
