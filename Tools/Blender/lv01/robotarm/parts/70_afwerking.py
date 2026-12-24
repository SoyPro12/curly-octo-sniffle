"""Afwerking v7: herbouwt de materialen van de arm als één familie oud metaal. Maakt geen objecten, draait als laatste.

Waarom opnieuw: v6b was afgestemd op een donkere studio met AgX en werd naast het lichaam bijna zwart. De kleuren hieronder
zijn afgeleid van de referentie zoals ze in `Standard` naast het lichaam moet staan (sRGB: staalbuis 140,121,106; koperen
huls 161,117,84; klemring 157,116,82; kast 148,111,80). Lineair, dus een grond van ongeveer 0,1 tot 0,45.

Elke soort heeft: een donkere en een lichte grond (vlekken van 1 tot 3 cm), roest of aanslag in wolken, strepen langs de arm,
putjes (kleur en reliëf), vuil in de holtes (AO), blanke randen (Bevel), en een eigen tint per object. De plaats is die in de
bouwruimte (alle delen van v7 hebben de eenheidsmatrix), dus het patroon loopt door over naden heen.
"""
import bpy
import kit

#            donker                 licht                  roest                  roest  metaal ruw   rand                   rand  vuil
SOORT = {
    "staal_grijs": ((0.170, 0.122, 0.085), (0.700, 0.530, 0.370), (0.344, 0.155, 0.066), 0.30, 0.76, 0.36, (0.82, 0.69, 0.54), 0.70, 0.62),
    "roest_staal": ((0.150, 0.084, 0.048), (0.700, 0.410, 0.215), (0.360, 0.158, 0.068), 0.36, 0.60, 0.42, (0.92, 0.63, 0.38), 0.85, 0.68),
    "roest_zwaar": ((0.110, 0.063, 0.038), (0.480, 0.276, 0.146), (0.426, 0.170, 0.058), 0.44, 0.42, 0.56, (0.62, 0.41, 0.25), 0.70, 0.70),
    "messing_dof": ((0.218, 0.122, 0.044), (0.667, 0.414, 0.161), (0.196, 0.113, 0.050), 0.36, 0.74, 0.36, (0.92, 0.66, 0.34), 0.70, 0.62),
    "koper_roest": ((0.275, 0.115, 0.049), (0.800, 0.410, 0.215), (0.199, 0.089, 0.044), 0.36, 0.72, 0.38, (0.95, 0.56, 0.30), 0.70, 0.62),
    "vet_staal": ((0.056, 0.036, 0.022), (0.237, 0.155, 0.098), (0.184, 0.081, 0.034), 0.38, 0.62, 0.44, (0.52, 0.38, 0.26), 0.60, 0.55),
    "rubber_oud": ((0.022, 0.019, 0.017), (0.062, 0.054, 0.046), (0.085, 0.060, 0.042), 0.25, 0.0, 0.70, (0.12, 0.10, 0.085), 0.30, 0.55),
    "leer_oud": ((0.048, 0.029, 0.018), (0.165, 0.099, 0.061), (0.101, 0.049, 0.025), 0.30, 0.0, 0.72, (0.25, 0.16, 0.10), 0.55, 0.62),
}


def lens():
    for ob in bpy.data.objects:
        if "lens_midden" in ob.keys():
            return tuple(ob["lens_midden"])
    return None


def bouw(m, waarden, licht):
    donker, licht_, roest, rmaat, metaal, ruw, rand, rmate, vuil = waarden
    t = m.node_tree
    t.nodes.clear()
    N, L = t.nodes, t.links

    def vul(sok, w):
        if hasattr(w, "is_output"):
            L.new(w, sok)
        else:
            sok.default_value = (*w, 1.0) if isinstance(w, tuple) and len(w) == 3 and len(sok.default_value) == 4 else w

    def reken(op, a, b=0.0, klem=False):
        n = N.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, klem
        vul(n.inputs[0], a), vul(n.inputs[1], b)
        return n.outputs[0]

    def bereik(x, a, b, c=0.0, d=1.0):
        n = N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        for k, w in (("Value", x), ("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            vul(n.inputs[k], w)
        return n.outputs["Result"]

    def meng(f, a, b, soort="MIX"):
        n = N.new("ShaderNodeMixRGB")
        n.blend_type = soort
        for k, w in (("Fac", f), ("Color1", a), ("Color2", b)):
            vul(n.inputs[k], w)
        return n.outputs["Color"]
    tc = N.new("ShaderNodeTexCoord").outputs["Object"]
    toeval = N.new("ShaderNodeObjectInfo").outputs["Random"]
    rek = N.new("ShaderNodeVectorMath")
    rek.operation = "MULTIPLY"
    L.new(tc, rek.inputs[0])
    rek.inputs[1].default_value = (0.10, 1.0, 1.0)

    def ruis(schaal, detail=4.0, r=0.6, waar=None, verv=0.0):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = schaal, detail
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = r, verv
        L.new(waar or tc, n.inputs["Vector"])
        return n.outputs[0]
    grof, wolk, fijn, put, streep = ruis(75, 5, 0.65, None, 0.5), ruis(38, 6, 0.70, None, 1.2), ruis(420, 4, 0.7), ruis(950, 2, 0.5), ruis(300, 3, 0.6, rek.outputs[0])
    # grond
    mix = reken("ADD", reken("MULTIPLY", grof, 0.55), reken("ADD", reken("MULTIPLY", fijn, 0.25), reken("MULTIPLY", streep, 0.20)))
    kleur = meng(bereik(mix, 0.36, 0.64), donker, licht_)
    # roest in wolken, met een rafelige rand
    rw = reken("ADD", wolk, reken("MULTIPLY", reken("SUBTRACT", fijn, 0.5), 0.45))
    rm = bereik(rw, 0.60 - 0.22 * rmaat, 0.70 - 0.16 * rmaat)
    kleur = meng(reken("MULTIPLY", rm, 0.85), kleur, meng(fijn, tuple(x * 0.55 for x in roest), tuple(min(1, x * 1.5) for x in roest)))
    # putjes: donker
    pm = bereik(put, 0.36, 0.30)
    kleur = meng(reken("MULTIPLY", pm, 0.55), kleur, tuple(x * 0.35 for x in donker))
    # vuil in de holtes
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 6
    ao.inputs["Distance"].default_value = 0.012
    vm = reken("MULTIPLY", bereik(reken("ADD", ao.outputs["AO"], reken("MULTIPLY", reken("SUBTRACT", grof, 0.5), 0.35)), 0.72, 0.28), vuil)
    kleur = meng(vm, kleur, tuple(x * 0.28 for x in donker))
    # blanke randen
    bev = N.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.0011
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L.new(bev.outputs["Normal"], dot.inputs[0]), L.new(geo.outputs["Normal"], dot.inputs[1])
    em = reken("MULTIPLY", bereik(dot.outputs["Value"], 0.985, 0.90), bereik(reken("ADD", grof, reken("MULTIPLY", fijn, 0.4)), 0.52, 0.82))
    em = reken("MULTIPLY", em, rmate, True)
    kleur = meng(em, kleur, rand)
    # tint per object
    hsv = N.new("ShaderNodeHueSaturation")
    L.new(kleur, hsv.inputs["Color"])
    L.new(bereik(toeval, 0, 1, 0.80, 1.18), hsv.inputs["Value"])
    s2 = reken("FRACT", reken("MULTIPLY", toeval, 7.3))
    L.new(bereik(s2, 0, 1, 0.86, 1.10), hsv.inputs["Saturation"])
    b = N.new("ShaderNodeBsdfPrincipled")
    L.new(hsv.outputs["Color"], b.inputs["Base Color"])
    # roest en vuil zijn dof en geen metaal
    dof = reken("ADD", reken("MULTIPLY", rm, 0.75), vm, True)
    L.new(reken("MULTIPLY", reken("SUBTRACT", 1.0, dof), metaal), b.inputs["Metallic"])
    rr = reken("ADD", reken("ADD", ruw - 0.10, reken("MULTIPLY", fijn, 0.22)), reken("MULTIPLY", dof, 0.30), True)
    L.new(reken("SUBTRACT", rr, reken("MULTIPLY", em, 0.12)), b.inputs["Roughness"])
    # reliëf: putten, hamerslag, roestkorst
    h = reken("ADD", reken("MULTIPLY", put, 0.5), reken("ADD", reken("MULTIPLY", rm, reken("MULTIPLY", fijn, 0.9)), reken("MULTIPLY", grof, 0.9)))
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.42, 0.0011
    L.new(h, bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    if licht:                                            # schijnsel van de lamp op het metaal eromheen
        af = N.new("ShaderNodeVectorMath")
        af.operation = "DISTANCE"
        L.new(tc, af.inputs[0])
        af.inputs[1].default_value = licht
        b.inputs["Emission Color"].default_value = (1.0, 0.36, 0.06, 1)
        L.new(reken("MULTIPLY", bereik(af.outputs["Value"], 0.034, 0.014), 0.16), b.inputs["Emission Strength"])
    uit = N.new("ShaderNodeOutputMaterial")
    L.new(b.outputs[0], uit.inputs[0])


def gloei(m):
    """De lens: gele kern, oranje rand, een glans van het glas. Het helderste punt van de arm."""
    t = m.node_tree
    t.nodes.clear()
    N, L = t.nodes, t.links
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    r = N.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (1.0, 0.82, 0.40, 1)
    e[1].position, e[1].color = 0.85, (0.62, 0.17, 0.015, 1)
    k = e.new(0.12)
    k.color = (1.0, 0.52, 0.085, 1)
    k = e.new(0.42)
    k.color = (0.92, 0.31, 0.030, 1)
    L.new(lw.outputs["Facing"], r.inputs["Fac"])
    b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.10, 0.03, 0.005, 1)
    b.inputs["Roughness"].default_value = 0.16
    L.new(r.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    uit = N.new("ShaderNodeOutputMaterial")
    L.new(b.outputs[0], uit.inputs[0])


def build(ctx):
    licht, n = lens(), 0
    for sleutel, w in SOORT.items():
        m = bpy.data.materials.get("kit_" + sleutel)
        if m:
            bouw(m, w, licht if sleutel in ("roest_staal", "roest_zwaar", "messing_dof") else None)
            n += 1
    m = bpy.data.materials.get("kit_lamp_oranje")
    if m:
        gloei(m)
    ctx.col()
    print(f"[report] {ctx.part}: {n} metalen en de lamp opnieuw opgebouwd")
