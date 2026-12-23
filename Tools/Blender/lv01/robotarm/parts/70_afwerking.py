"""Afwerking (v4): één laag oud metaal over elk metaalmateriaal van de arm, na de bouw van de delen. Maakt geen objecten.

De blinde keuring noemde de arm "één vlakke zalmroze poederlaag" met schone zilveren en gele stukken. De sheet toont
donker bronsbruin metaal met vuil in de naden, blanke randen en koppen, en oranje roest in vlekken. Die vier dingen
legt dit deel over wat de bouwers maakten, in deze volgorde (groep "afwerking", in elk materiaal hetzelfde patroon,
per soort andere getallen in SOORT):

  1. grond     het patroon van de bouwer (krassen, korrel) blijft als licht en donker; de kleur komt uit SOORT
  2. vlekken   roest van donkerbruin tot bruinoranje in plekken van een halve tot twee centimeter, met putjes in het reliëf
  3. vuil      donker en dof waar het oppervlak binnen enkele millimeters ingesloten ligt
  4. sleet     blank en gladder metaal op een rand smaller dan een millimeter, en gepoetste plekken op de vlakken

De plekken verschillen per object (Object Info Random), zodat twee gelijke bouten of kootjes nooit gelijk zijn.
De kogel van de schouder krijgt de laag niet: zijn materiaal komt af uit 10_schouderbasis.
Er is geen meting per materiaalnaam meer nodig: de kleur komt uit SOORT, ook voor een materiaal dat een bouwer net
bijmaakte. Het doel in cijfers komt van de sheet: `tools/sheet_meting.py` schrijft dat, met onze beelden, naar
afwerking_meting.json.
Alles procedureel en voor Cycles (de nodes Ambient Occlusion en Bevel). De spelversie krijgt later gebakken textures.
"""
import bpy

# Kleuren lineair. donker/licht: de grond; roest: hoeveel van het vlak (0 tot 1); metaal en ruw van de grond; sleet: hoe
# blank de randen; blank: kleur van het blote metaal.
SOORT = {
    "roest_staal": dict(donker=(0.029, 0.0205, 0.0135), licht=(0.140, 0.099, 0.066), roest=0.46, metaal=0.90, ruw=0.43, sleet=0.85, blank=(0.36, 0.285, 0.21)),
    "roest_zwaar": dict(donker=(0.034, 0.018, 0.010), licht=(0.140, 0.078, 0.040), roest=0.66, metaal=0.75, ruw=0.50, sleet=0.65, blank=(0.33, 0.25, 0.17)),
    "staal_grijs": dict(donker=(0.040, 0.031, 0.023), licht=(0.150, 0.114, 0.083), roest=0.44, metaal=0.95, ruw=0.39, sleet=0.85, blank=(0.40, 0.33, 0.255)),
    "messing_dof": dict(donker=(0.044, 0.026, 0.011), licht=(0.175, 0.108, 0.050), roest=0.36, metaal=0.90, ruw=0.44, sleet=0.80, blank=(0.38, 0.27, 0.145)),
    "koper_roest": dict(donker=(0.060, 0.026, 0.011), licht=(0.170, 0.074, 0.029), roest=0.62, metaal=0.80, ruw=0.46, sleet=0.60, blank=(0.50, 0.28, 0.15)),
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


# ---------- de groep ----------
def groep():
    g = bpy.data.node_groups.get("afwerking")
    if g:
        return g
    g = bpy.data.node_groups.new("afwerking", "ShaderNodeTree")
    N, L = g.nodes, g.links
    for naam, st in (("Patroon", "NodeSocketFloat"), ("Donker", "NodeSocketColor"), ("Licht", "NodeSocketColor"), ("Blank", "NodeSocketColor"),
                     ("Roest", "NodeSocketFloat"), ("Metaal", "NodeSocketFloat"), ("Ruw", "NodeSocketFloat"), ("Sleet", "NodeSocketFloat"),
                     ("Normal", "NodeSocketVector")):
        g.interface.new_socket(naam, in_out="INPUT", socket_type=st)
    for naam, st in (("Kleur", "NodeSocketColor"), ("Metaal", "NodeSocketFloat"), ("Ruw", "NodeSocketFloat"), ("Normal", "NodeSocketVector")):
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

    def ruis(schaal, detail=5.0, ruw=0.6, vervorm=0.0):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = schaal, detail
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = ruw, vervorm
        L.new(plek, n.inputs["Vector"])
        return next(o for o in n.outputs if o.name in ("Fac", "Factor"))

    # plaats: objectcoördinaat plus een sprong per object
    info, tc, sprong = N.new("ShaderNodeObjectInfo"), N.new("ShaderNodeTexCoord"), N.new("ShaderNodeVectorMath")
    sprong.operation = "MULTIPLY_ADD"
    L.new(info.outputs["Random"], sprong.inputs[0])
    sprong.inputs[1].default_value = (7.0, 5.0, 3.0)
    L.new(tc.outputs["Object"], sprong.inputs[2])
    plek = sprong.outputs[0]
    toeval = info.outputs["Random"]

    grof = ruis(70.0, 7.0, 0.62, 0.6)         # vlekken van ongeveer een halve tot twee centimeter
    midden = ruis(330.0, 6.0, 0.65)
    fijn = ruis(1500.0, 3.0, 0.6)             # putjes van een halve millimeter
    veeg = ruis(38.0, 4.0, 0.55, 0.8)         # grote, zachte wisseling

    # insluiting op millimeters: een wijde holte (7 mm) en de naad zelf (AO kijkt dichterbij door de macht)
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 6
    ao.inputs["Distance"].default_value = 0.007
    dicht = reken("SUBTRACT", 1.0, ao.outputs["AO"])
    holte = bereik(reken("ADD", dicht, reken("MULTIPLY", reken("SUBTRACT", midden, 0.5), 0.35)), 0.12, 0.62)

    # rand: verschil tussen de afgeronde en de echte normaal
    bev, geo, dot = N.new("ShaderNodeBevel"), N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVectorMath")
    bev.samples = 6
    bev.inputs["Radius"].default_value = 0.0008
    dot.operation = "DOT_PRODUCT"
    L.new(bev.outputs["Normal"], dot.inputs[0])
    L.new(geo.outputs["Normal"], dot.inputs[1])
    rand = bereik(dot.outputs["Value"], 0.992, 0.925)
    rand = reken("MULTIPLY", rand, bereik(reken("ADD", midden, reken("MULTIPLY", veeg, 0.5)), 0.56, 0.78))     # onderbroken, niet als een lijn getrokken
    rand = reken("MULTIPLY", rand, reken("SUBTRACT", 1.0, reken("MULTIPLY", holte, 0.9)))
    rand = reken("MULTIPLY", rand, IN["Sleet"], True)

    # 1. grond: het patroon van de bouwer samen met de grote wisseling
    toon_ = reken("ADD", reken("MULTIPLY", IN["Patroon"], 0.30), bereik(veeg, 0.30, 0.72, -0.05, 0.50))
    toon_ = reken("ADD", toon_, bereik(midden, 0.35, 0.68, -0.14, 0.18))
    toon_ = reken("ADD", toon_, reken("MULTIPLY", reken("SUBTRACT", toeval, 0.5), 0.26), True)
    kleur = meng(toon_, IN["Donker"], IN["Licht"])
    poets = bereik(veeg, 0.52, 0.68)
    ruw = reken("ADD", IN["Ruw"], bereik(midden, 0.35, 0.70, 0.12, -0.06))
    ruw = reken("SUBTRACT", ruw, reken("MULTIPLY", poets, 0.07))

    # 2. roest in vlekken: kruipt uit de holtes, verschilt per object
    grens = reken("SUBTRACT", 0.70, reken("MULTIPLY", IN["Roest"], 0.36))
    grens = reken("SUBTRACT", grens, reken("MULTIPLY", reken("SUBTRACT", toeval, 0.5), 0.07))
    bron = reken("ADD", reken("ADD", reken("MULTIPLY", grof, 0.78), reken("MULTIPLY", midden, 0.22)), reken("MULTIPLY", dicht, 0.13))
    vlek = bereik(bron, grens, reken("ADD", grens, 0.085))
    kern = bereik(bron, reken("ADD", grens, 0.05), reken("ADD", grens, 0.20))
    rk = meng(bereik(midden, 0.36, 0.66), (0.030, 0.0125, 0.0055, 1), (0.105, 0.047, 0.017, 1))
    rk = meng(reken("MULTIPLY", kern, bereik(fijn, 0.40, 0.62)), rk, (0.240, 0.098, 0.024, 1))
    put = bereik(fijn, 0.56, 0.68)
    rk = meng(reken("MULTIPLY", put, 0.75), rk, (0.010, 0.006, 0.004, 1))
    kleur = meng(vlek, kleur, rk)
    metaal = reken("MULTIPLY", IN["Metaal"], bereik(vlek, 0.0, 1.0, 1.0, 0.22, False))
    ruw = bereik(vlek, 0.0, 1.0, ruw, 0.80, False)

    # 3. vuil in de holtes: 35 procent donkerder in de wijde holte, bijna zwart vet in de naad zelf
    kleur = meng(holte, kleur, (0.60, 0.54, 0.48, 1), "MULTIPLY")
    naad = bereik(dicht, 0.42, 0.80)
    kleur = meng(reken("MULTIPLY", naad, 0.88), kleur, (0.0125, 0.0092, 0.0068, 1))
    metaal = reken("MULTIPLY", metaal, reken("SUBTRACT", 1.0, reken("MULTIPLY", naad, 0.85)))
    ruw = reken("ADD", ruw, reken("MULTIPLY", holte, 0.18), True)

    # 4. sleet
    kleur = meng(rand, kleur, IN["Blank"])
    metaal = reken("ADD", metaal, reken("MULTIPLY", rand, 0.9), True)
    ruw = reken("SUBTRACT", ruw, reken("MULTIPLY", rand, 0.22))
    ruw = reken("MAXIMUM", ruw, 0.22)

    # reliëf: de roest staat iets op en is geput; het blote metaal heeft ondiepe deukjes
    h = reken("ADD", reken("MULTIPLY", vlek, 0.35), reken("MULTIPLY", reken("MULTIPLY", put, vlek), -0.8))
    h = reken("ADD", h, reken("MULTIPLY", reken("MULTIPLY", midden, bereik(vlek, 0, 1, 0.35, 0.8)), 1.0))
    b = N.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.55, 0.00035
    L.new(h, b.inputs["Height"])
    L.new(IN["Normal"], b.inputs["Normal"])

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
    for naam, sleutel in (("Donker", "donker"), ("Licht", "licht"), ("Blank", "blank")):
        g.inputs[naam].default_value = (*d[sleutel], 1.0)
    for naam in ("Roest", "Metaal", "Ruw", "Sleet"):
        g.inputs[naam].default_value = d[naam.lower()]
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
