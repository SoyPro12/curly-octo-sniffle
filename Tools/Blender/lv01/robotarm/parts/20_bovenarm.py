"""20_bovenarm (v6): kogelpan, binnenplaat, schouderkast van zware balken met basisraam, lampplaat, lamp en mechaniek,
bundel van drie buizen met een dunne en een koperen stang, band 1, elleboogvork met naafschijf. Bot: upperarm_r.

Elk getal komt uit parts.json ('20_bovenarm') en uit MATEN in parts/90_blockout.py. De vormen worden hier als mesh in de
bouwruimte gemaakt; kleine herhaalde dingen (klinknagels, bouten, lasnaden) zijn per groep samengevoegd.
"""
import math
import os
import random

import armkit
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

NAAM = "20_bovenarm"
R = math.radians


def glad(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# sleutel: (hoeveel roest 0..1, donkere roest, felle roest, krassen langs het onderdeel 0..1)
ROEST = {
    "roest_staal": (0.57, "#22140b", "#65391a", 0.35),
    "roest_zwaar": (0.84, "#1e1108", "#663815", 0.1),
    "staal_grijs": (0.34, "#27170c", "#5e3a1c", 0.8),
    "messing_dof": (0.56, "#24160a", "#573413", 0.6),
    "staal_grijs_kast": (0.52, "#23150b", "#5a3419", 0.7),          # het grijze staal van de kast: ouder dan buis A
    "koper_roest": (0.42, "#24140b", "#6a3a1b", 0.5),
}


def roestmat(kit, sleutel, roest, donker, fel, kras):
    naam = "20_" + sleutel
    m = bpy.data.materials.get(naam)
    if m:
        return m
    L0 = kit.LIBRARY["staal_grijs" if sleutel == "staal_grijs_kast" else sleutel]
    m = bpy.data.materials.new(naam)
    tree, bs, _ = kit._bsdf(m)
    N, K = tree.nodes, tree.links

    def nd(soort, **w):
        n = N.new(soort)
        for k, v in w.items():
            if k.startswith("i_"):
                n.inputs[k[2:].replace("_", " ")].default_value = v
            else:
                setattr(n, k, v)
        return n

    def ruis(schaal, detail=6.0, ruw=0.6, vec=None):
        n = nd("ShaderNodeTexNoise", i_Scale=schaal, i_Detail=detail, i_Roughness=ruw)
        K.new(vec or co, n.inputs["Vector"])
        return n.outputs["Fac"]

    def bereik(f, a, b, c=0.0, d=1.0):
        n = nd("ShaderNodeMapRange")
        for i, v in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
            n.inputs[i].default_value = v
        K.new(f, n.inputs["Value"])
        return n.outputs["Result"]

    def reken(op, a, b):
        n = nd("ShaderNodeMath", operation=op, use_clamp=op != "SUBTRACT")
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                K.new(v, n.inputs[i])
        return n.outputs[0]

    def meng(f, a, b, soort="MIX"):
        n = nd("ShaderNodeMixRGB", blend_type=soort)
        for i, v in zip(("Fac", "Color1", "Color2"), (f, a, b)):
            if isinstance(v, (tuple, int, float)):
                n.inputs[i].default_value = v
            else:
                K.new(v, n.inputs[i])
        return n.outputs["Color"]

    def donkerder(c, f):
        return (c[0] * f, c[1] * f, c[2] * f, 1)
    co = nd("ShaderNodeTexCoord").outputs["Object"]
    basis, slijt = kit.srgb(L0["base"]), kit.srgb(L0["wear"])
    if sleutel == "messing_dof":            # dof en bruin aangelopen: het metaal weerkaatst anders citroengeel
        basis, slijt = (basis[0] * 0.95, basis[1] * 0.80, basis[2] * 1.25, 1), (slijt[0] * 0.8, slijt[1] * 0.72, slijt[2] * 0.9, 1)
    fijn = ruis(420.0, 6.0, 0.65)
    grof = ruis(75.0, 9.0, 0.68)
    korrel = ruis(1700.0, 3.0, 0.6)
    kleur = meng(bereik(fijn, 0.3, 0.72), donkerder(basis, 0.55), donkerder(basis, 1.5))
    # krassen en vegen in de lengte (X)
    rek = nd("ShaderNodeMapping")
    rek.inputs["Scale"].default_value = (0.05, 1.0, 1.0)
    K.new(co, rek.inputs["Vector"])
    veeg = ruis(1500.0, 3.0, 0.6, rek.outputs["Vector"])
    kleur = meng(reken("MULTIPLY", bereik(veeg, 0.60, 0.72), kras * 0.6), kleur, donkerder(slijt, 0.9))
    kleur = meng(reken("MULTIPLY", bereik(veeg, 0.42, 0.30), kras * 0.7), kleur, donkerder(basis, 0.35))
    # roest: plekken met een rafelige rand, meer in de holtes
    ao = nd("ShaderNodeAmbientOcclusion", samples=4)
    ao.inputs["Distance"].default_value = 0.010
    hol = bereik(ao.outputs["AO"], 0.9, 0.35)
    drempel = 0.66 - 0.32 * roest
    bron = reken("ADD", reken("ADD", reken("MULTIPLY", grof, 0.8), reken("MULTIPLY", fijn, 0.2)), reken("MULTIPLY", hol, 0.12))
    masker = bereik(bron, drempel, drempel + 0.07)
    rk = meng(bereik(ruis(190.0, 8.0, 0.7), 0.36, 0.66), kit.srgb(donker), kit.srgb(fel))
    rk = meng(bereik(korrel, 0.56, 0.75, 0.0, 0.40), rk, donkerder(kit.srgb(fel), 1.35))
    kleur = meng(masker, kleur, rk)
    kleur = meng(reken("MULTIPLY", hol, 0.85), kleur, donkerder(kit.srgb(donker), 0.35))
    # gesleten randen
    geo = nd("ShaderNodeNewGeometry")
    rand = nd("ShaderNodeBevel", samples=4)
    rand.inputs["Radius"].default_value = 0.0009
    dot = nd("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    K.new(rand.outputs["Normal"], dot.inputs[0])
    K.new(geo.outputs["Normal"], dot.inputs[1])
    r = reken("MULTIPLY", bereik(dot.outputs["Value"], 0.99, 0.90), bereik(fijn, 0.36, 0.54))
    r = reken("MULTIPLY", r, min(1.0, L0["wear_amount"] * 2.1))
    kleur = meng(r, kleur, slijt)
    K.new(kleur, bs.inputs["Base Color"])
    # het schijnsel van het lampje op het metaal eromheen (elk object ligt in de bouwruimte, zie Bouw.klaar)
    lp = kit.P["parts"][NAAM]["items"]
    lp = next(i for i in lp if i["id"] == "lamp")
    af = nd("ShaderNodeVectorMath", operation="DISTANCE")
    K.new(co, af.inputs[0])
    af.inputs[1].default_value = Vector(lp["middelpunt"]) + Vector(lp["richting"]).normalized() * 0.005
    val = bereik(af.outputs["Value"], 0.032, 0.009)
    val = reken("MULTIPLY", val, val)
    K.new(meng(1.0, meng(0.35, kleur, (0.35, 0.22, 0.14, 1)), (1.0, 0.32, 0.04, 1), "MULTIPLY"), bs.inputs["Emission Color"])
    val = reken("MULTIPLY", val, bereik(ao.outputs["AO"], 0.15, 0.9, 0.35, 1.0))
    K.new(bereik(val, 0.0, 1.0, 0.0, 0.40), bs.inputs["Emission Strength"])
    dof = reken("SUBTRACT", masker, r)
    K.new(bereik(dof, 0.0, 1.0, L0.get("metallic", 1.0), 0.25), bs.inputs["Metallic"])
    ruw = L0["rough"]
    K.new(reken("ADD", bereik(dof, 0.0, 1.0, ruw - 0.08, 0.80), bereik(fijn, 0.3, 0.7, 0.0, 0.14)), bs.inputs["Roughness"])
    # reliëf: korst op de roest, putjes erin, fijne korrel overal
    putten = nd("ShaderNodeTexVoronoi")
    putten.inputs["Scale"].default_value = 520.0
    K.new(co, putten.inputs["Vector"])
    put = bereik(putten.outputs["Distance"], 0.05, 0.30)
    hoogte = reken("ADD", reken("MULTIPLY", masker, 0.35), reken("MULTIPLY", fijn, 0.30))
    hoogte = reken("ADD", hoogte, reken("MULTIPLY", reken("MULTIPLY", korrel, masker), 0.30))
    hoogte = reken("SUBTRACT", hoogte, reken("MULTIPLY", reken("SUBTRACT", 1.0, put), 0.18))
    bump = nd("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.0006
    K.new(hoogte, bump.inputs["Height"])
    K.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return m


class Bouw:
    def __init__(self, ctx):
        self.kit, self.c = ctx.kit, ctx.col()
        self.rng = random.Random(20)
        self.alle = []
        self.it = {i["id"]: i for i in ctx.P["parts"][NAAM]["items"]}

    # ---------- materialen ----------
    def mat(self, sleutel):
        """De kleuren van parts.json, met een eigen opbouw: roestplekken, putjes en vuil op de schaal van een arm.
        De standaard van de kit (rand 4 mm, ruis van 30 cm) maakt een strook van 12 mm egaal."""
        return roestmat(self.kit, sleutel, *ROEST[sleutel])

    # ---------- bewaren ----------
    def klaar(self, obs, naam=None, bev=None, recht=True):
        obs = obs if isinstance(obs, list) else [obs]
        ob = self.kit.join(obs, naam) if naam and len(obs) > 1 else obs[0]
        if naam:
            ob.name = naam
        if recht:                           # alles in de bouwruimte zelf, zodat de materialen over delen doorlopen
            ob.data.transform(ob.matrix_basis)
            ob.matrix_basis = Matrix.Identity(4)
        if bev:
            self.kit.bevel(ob, bev, 2)
        self.alle.append(ob)
        return ob

    # ---------- vormen ----------
    def raster(self, naam, rijen, mat, rond=True, kappen=True, dicht=False):
        """Rijen van evenveel punten (rond: elke rij is een gesloten lus). dicht: de laatste rij sluit op de eerste."""
        n = len(rijen[0])
        V = [p for r in rijen for p in r]
        F = []
        m = len(rijen)
        for i in range(m if dicht else m - 1):
            a, b = i * n, ((i + 1) % m) * n
            for j in range(n if rond else n - 1):
                k = (j + 1) % n
                F.append((a + j, a + k, b + k, b + j))
        if kappen and not dicht:
            F.append(tuple(range(n)))
            F.append(tuple((m - 1) * n + j for j in range(n)))
        return self.kit.mesh(naam, V, F, self.c, mat, smooth=True)

    def draai(self, naam, profiel, mat, pos=(0, 0, 0), as_=(1, 0, 0), seg=48, closed=False, rol=0.0):
        """Draailichaam; a loopt langs as_ vanaf pos."""
        ob = self.kit.lathe(naam, profiel, self.c, mat, seg=seg, closed=closed)
        return self.zet(ob, pos, as_, rol)

    def zet(self, ob, pos, as_, rol=0.0):
        q = Vector(as_).normalized().to_track_quat("X", "Z")
        ob.matrix_basis = Matrix.Translation(Vector(pos)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(rol, 4, "X") @ ob.matrix_basis
        return ob

    def niet(self, pos, as_, r, h, mat, seg=14):
        """Klinknagel: bolle kop, een tikje scheef en geplet."""
        g = self.rng
        a = (Vector(as_).normalized() + Vector((g.uniform(-1, 1), g.uniform(-1, 1), g.uniform(-1, 1))) * 0.06)
        q = g.uniform(0.75, 0.95)
        return self.draai("n", [(-0.0008, 0), (-0.0008, r), (h * 0.18, r), (h * 0.5, r * 0.9), (h * 0.8, r * 0.62 * q + r * 0.05), (h, r * 0.25), (h, 0)],
                          mat, pos, a, seg)

    def zeskant(self, pos, as_, r, h, mat, ring=None, mat_ring=None, onder=0.0008, tap=0.0):
        """Zeskantkop met afgeschuinde hoeken; ring = straal van een onderlegring."""
        o = []
        b = 0.0
        if ring:
            b = min(0.0007, h * 0.25)
            o.append(self.draai("w", [(-0.0005, 0), (-0.0005, ring), (b * 0.7, ring), (b, ring * 0.94), (b, 0)], mat_ring or mat, pos, as_, 24))
        prof = [(-onder, 0), (-onder, r), (b + (h - b) * 0.78, r), (h, r * 0.86)]
        prof += [(h, tap), (h + tap * 0.35, tap * 0.9), (h + tap * 0.35, 0)] if tap else [(h, 0)]
        o.append(self.draai("z", prof, mat, pos, as_, 6, rol=self.rng.uniform(0, 1.05)))
        return o

    def sleuf(self, pos, as_, r, h, mat):
        """Schroefkop met een echte sleuf."""
        s, n, hb = r * 0.2, 10, h * 0.45
        o = [self.draai("s", [(-0.0008, 0), (-0.0008, r), (hb, r), (hb, 0)], mat, pos, as_, 24)]
        rol = self.rng.uniform(0, 3.1)
        for teken in (1, -1):
            a0 = math.asin(s / r)
            boog = [(math.cos(a0 + (math.pi - 2 * a0) * i / n) * r, teken * math.sin(a0 + (math.pi - 2 * a0) * i / n) * r) for i in range(n + 1)]
            rijen = [[(z, x * k, y * k if abs(y) > s * 1.01 else y) for x, y in boog] for z, k in ((hb - 0.0001, 1.0), (h * 0.85, 1.0), (h, 0.88))]
            o.append(self.zet(self.raster("s", rijen, mat), pos, as_, rol))
        return o

    def slang(self, naam, punten, r, mat, seg=10):
        """Buis door de punten met een straal per punt (r mag een functie van de index zijn)."""
        P = [Vector(p) for p in punten]
        T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
        u = T[0].orthogonal().normalized()
        rijen = []
        for i, p in enumerate(P):
            u = (u - T[i] * u.dot(T[i])).normalized()
            v = T[i].cross(u)
            rr = r(i) if callable(r) else r
            rijen.append([p + (u * math.cos(math.tau * j / seg) + v * math.sin(math.tau * j / seg)) * rr for j in range(seg)])
        return self.raster(naam, rijen, mat)

    def las(self, baan, lengte, r, mat):
        """Lasrups: baan(u) voor u 0..1, met hobbels om de 1.5 keer de straal."""
        n = max(8, int(lengte / (r * 0.32)))
        f = [self.rng.uniform(0.85, 1.12) for _ in range(n // 5 + 3)]
        ruis = [Vector([self.rng.uniform(-1, 1) for _ in range(3)]) * r * 0.10 for _ in range(n + 1)]
        P = [Vector(baan(i / n)) + ruis[i] for i in range(n + 1)]
        return self.slang("las", P, lambda i: r * f[i // 5] * (0.80 + 0.22 * abs(math.sin(math.pi * i / 5))) * (0.55 if i in (0, n) else 1), mat, 8)

    def bus(self, item_op, wijst, r, l, boring, mat, voet=0.0012):
        """Kabelbus: buisje met een boring, een voetring en een kraagje bij de mond."""
        prof = [(-0.0008, 0), (-0.0008, r + voet), (0.0006, r + voet), (0.0012, r + 0.0003), (0.0012, r * 0.96), (l - 0.0022, r * 0.96),
                (l - 0.0019, r), (l - 0.0004, r), (l, r - 0.0002), (l, boring + 0.0001), (0.0016, boring), (0.0016, 0)]
        return self.draai("bus", prof, mat, item_op, wijst, 32)


def build(ctx):
    kit = ctx.kit
    b = Bouw(ctx)
    it, polar = b.it, kit.polar
    staal, zwaar, grijs, messing, koper = (b.mat(k) for k in ("roest_staal", "roest_zwaar", "staal_grijs", "messing_dof", "koper_roest"))

    pan_en_plaat(b, it, polar, staal, zwaar, grijs)
    basisraam(b, it, polar, staal, zwaar, grijs, messing)
    kast(b, it, polar, staal, zwaar, b.mat("staal_grijs_kast"), messing)
    lampplaat(b, it, staal, zwaar, grijs)
    lamp(b, it, staal, zwaar, grijs, messing)
    kastmechaniek(b, it, polar, staal, zwaar, grijs, messing)
    buizen(b, it, polar, staal, zwaar, grijs, messing)
    stangen(b, it, polar, zwaar, grijs, koper, messing)
    band_1(b, it, polar, staal, zwaar, grijs)
    vork(b, it, staal, zwaar, grijs)

    armkit.tag(b.alle, "upperarm_r")
    kit.adopt(b.alle)
    meet(b)
    kit.report(ctx.part)


# ---------------------------------------------------------------- hulp voor plaatwerk
X_AS = Vector((1, 0, 0))


def gaten(b, ob, snijders):
    """Boort de snijders uit ob en zet de zachte schaduw terug. De snijders krijgen het materiaal van ob: zonder
    materiaal laat de boolean een leeg materiaalslot achter."""
    mat = ob.data.materials[0]
    for sn in snijders:
        sn.data.materials.clear()
        sn.data.materials.append(mat)
    cut = b.kit.join(snijders, "snijder") if len(snijders) > 1 else snijders[0]
    m = ob.modifiers.new("gat", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", cut, "EXACT"
    naam = ob.name
    ob.name = "tmp"
    ob = b.kit.join([ob], naam)
    bpy.data.objects.remove(cut)
    if len(ob.data.polygons) < 50:          # de exacte solver kan op een knik een leeg object teruggeven
        raise RuntimeError(f"20: gaten in {naam} mislukt, het object is leeg")
    for pol in ob.data.polygons:
        pol.use_smooth = True
    ob.data.set_sharp_from_angle(angle=R(35))
    return ob


def tandkrans(b, naam, n, r_tand, r_voet, r_in, a0, a1, mat, pos, as_, slijt=0.0):
    """Ring met n tanden, a0..a1 langs as_. slijt: hoeveel een tand korter kan zijn; dan is er ook één afgebroken."""
    H, stap = [], math.tau / n
    for i in range(n):
        kort = slijt * b.rng.random() if slijt else 0.0
        if slijt and i == 4:
            kort = (r_tand - r_voet) * 0.75
        for f, r in ((0.00, r_voet), (0.14, r_voet), (0.27, r_voet), (0.38, r_tand - kort), (0.50, r_tand - kort), (0.64, r_tand - kort), (0.75, r_voet), (0.88, r_voet)):
            H.append(((i + f) * stap, r))
    rijen = []
    for a, buiten in ((a0, False), (a0, True), (a1, True), (a1, False)):
        rijen.append([(a, (r if buiten else r_in) * math.sin(t), (r if buiten else r_in) * math.cos(t)) for t, r in H])
    return b.zet(b.raster(naam, rijen, mat, dicht=True), pos, as_)


# ---------------------------------------------------------------- balken
class Balk:
    """Platte, gehamerde balk langs een (geknikte) hartlijn. pts: de hartlijn halverwege de dikte; N: de buitenkant (één
    richting, of één per recht stuk). S = T x N is de breedterichting (w > 0 aan die kant).
    einde: 'rond' (lob om een bout), 'hoek' (afgeronde hoeken), 'schuin' (één hoek afgezaagd) of 'recht', begin en eind.
    happen: (s, kant, diep, breed): een stuk uit de rand. deuken: (s, w, diep, breed). smal(s): factor op de breedte.
    krul(s, w): hoeveel het blad van zijn vlak af buigt. Alle onregelmaat gaat naar binnen: de omtrek wordt nooit groter."""

    def __init__(self, pts, N, breed, dik, einde=("hoek", "hoek"), happen=(), deuken=(), smal=None, krul=None, zaad=0.0, ruw=0.0005, r_hoek=0.003,
                 kol=(-1, -0.78, -0.4, 0, 0.4, 0.78, 1), stap=0.0018):
        P = [Vector(p) for p in pts]
        NN = [Vector(n) for n in N] if isinstance(N, list) else [Vector(N)] * (len(P) - 1)
        self.seg, self.lang = [], 0.0
        for p, q, n in zip(P, P[1:], NN):
            T = (q - p).normalized()
            self.seg.append((self.lang, (q - p).length, p, T, (n - T * n.dot(T)).normalized()))
            self.lang += (q - p).length
        self.breed, self.dik, self.einde, self.happen, self.deuken = breed, dik, einde, happen, deuken
        self.smal, self.krul, self.zaad, self.ruw, self.rh, self.kol, self.stap = smal, krul, zaad, ruw, r_hoek, kol, stap

    def frame(self, s):
        s = min(max(s, 0.0), self.lang)
        i = max(j for j in range(len(self.seg)) if self.seg[j][0] <= s + 1e-9)
        s0, l, p, T, N = self.seg[i]
        for j, u in ((i - 1, s - s0), (i + 1, s0 + l - s)):       # krappe buiging rond een knik
            if 0 <= j < len(self.seg) and u < 0.0015:
                f = 0.5 - u / 0.003
                N2, T2 = self.seg[j][4], self.seg[j][3]
                return p + T * (s - s0), T.lerp(T2, f).normalized(), N.lerp(N2, f).normalized()
        return p + T * (s - s0), T, N

    def half(self, s, kant):
        hw = self.breed / 2 * (self.smal(s) if self.smal else 1.0)
        w = hw
        for e, soort in ((s, self.einde[0]), (self.lang - s, self.einde[1])):
            if soort == "rond" and e < hw:
                w = min(w, hw * max(0.30, math.sqrt(max(0.0, 1 - (1 - e / hw) ** 2))))
            elif soort == "hoek" and e < self.rh:
                w = min(w, hw - self.rh + math.sqrt(max(0.0, self.rh ** 2 - (self.rh - e) ** 2)))
            elif soort == "schuin" and kant > 0 and e < hw:
                w = min(w, hw * (0.15 + 0.85 * e / hw))
        w -= self.ruw * max(0.0, noise.noise(Vector((s * 105, self.zaad + 3.1 * kant, 1.0))) + 0.35) * min(1.0, w / 0.003)
        for hs, hk, diep, br in self.happen:
            if hk == kant and abs(s - hs) < br:
                w -= diep * (1 - ((s - hs) / br) ** 4)
        return w

    def op(self, s, w=0.0, h=None):
        """Punt op lengte s (negatief: vanaf het eind) en w opzij, op het buitenvlak (h: afstand tot de hartlijn), en N."""
        s = s if s >= 0 else self.lang + s
        p, T, N = self.frame(s)
        S = T.cross(N).normalized()
        d = sum(diep * math.exp(-((s - ds) ** 2 + (w - dw) ** 2) / br ** 2) for ds, dw, diep, br in self.deuken)
        k = self.krul(s, w) if self.krul else 0.0
        return p + S * w + N * ((self.dik / 2 if h is None else h) + k - d), N

    def mesh(self, b, naam, mat, gat=(), bev=0.0009, gatmat=None):
        ss = {0.0, self.lang}
        for e in (0.0004, 0.0010, 0.0018, 0.0030, 0.0045):
            if e < self.lang / 2:
                ss |= {e, self.lang - e}
        n = max(2, int(self.lang / self.stap))
        ss |= {self.lang * i / n for i in range(1, n) if 0.0052 < self.lang * i / n < self.lang - 0.0052}
        rijen = []
        for s in sorted(ss):
            k = {1: self.half(s, 1), -1: self.half(s, -1)}
            W = [f * k[1 if f > 0 else -1] for f in self.kol]
            rijen.append([self.op(s, w)[0] for w in W] + [self.op(s, w, -self.dik / 2)[0] for w in reversed(W)])
        ob = b.raster(naam, rijen, mat)
        if gat:
            sn = []
            for s, w, r in gat:
                p, N = self.op(s, w)
                sn.append(b.draai("snij", [(-self.dik - 0.004, 0), (-self.dik - 0.004, r), (0.003, r), (0.003, 0)], mat, p, N, 20))
            ob = gaten(b, ob, sn)
        return b.klaar(ob, bev=bev)


def wikkel(b, bk, s0, n, mat, r=0.0007, staart=0.0):
    """IJzerdraad, n slagen om een balk, met een getwist eind."""
    P, hh = [], bk.dik / 2 + r * 0.8
    for i in range(int(n * 24) + 1):
        t = math.tau * i / 24
        s = s0 + (i / 24) * r * 2.3 + 0.0006 * math.sin(i * 0.13)
        hw = max(bk.half(s, 1), bk.half(s, -1)) + r * 0.8
        c, z = math.cos(t), math.sin(t)
        m = (abs(c) ** 5 + abs(z) ** 5) ** 0.2
        P.append(bk.op(s, hw * c / m, hh * z / m)[0])
    o = [b.slang("draad", P, r, mat, 8)]
    p, N = bk.op(s0 + n * r * 1.2, bk.breed * 0.22)
    T = bk.frame(s0)[1]
    S = T.cross(N)
    for f in (0.0, math.pi):
        o.append(b.slang("draad", [p + N * (r + 0.0003 * t) + T * (0.0011 * t + staart) + (S * math.cos(t * 2.4 + f) + T * math.sin(t * 2.4 + f)) * r * 0.9 for t in [k * 0.15 for k in range(34)]], r * 0.85, mat, 8))
    return o


# ---------------------------------------------------------------- pan en binnenplaat
def pan_en_plaat(b, it, polar, staal, zwaar, grijs):
    p, k = it["kogelpan"], it["binnenplaat"]
    x0, x1 = p["x"]
    rb, ru = 0.0345, p["r_uit"]
    hoek = math.acos(x0 / rb)
    prof = [(rb * math.cos(hoek * i / 14), rb * math.sin(hoek * i / 14)) for i in range(15)]
    prof += [(x0, ru - 0.0014), (x0 + 0.0010, ru - 0.0004), (x0 + 0.0045, ru - 0.0004), (x0 + 0.0051, ru - 0.0016), (x0 + 0.0065, ru - 0.0016),
             (x0 + 0.0071, ru), (x1 - 0.001, ru), (x1 + 0.0003, ru), (x1 + 0.0003, 0)]
    b.klaar(b.draai("pan", prof, grijs, seg=72), "bovenarm_kogelpan")
    a0, a1 = k["x"]
    m, r, n = Vector((0, *k["middelpunt_yz"])), k["r"], 96
    # met de brander gesneden: de rand is geen zuivere cirkel
    rijen = []
    for a, dr in ((a0, 0.0200), (a0, 0.0008), (a0 + 0.0008, 0), (a0 + 0.0050, 0), (a1 - 0.0010, 0), (a1, 0.0010), (a1, 0.0100), (a1, 0.0220)):
        rij = []
        for i in range(n):
            g = 360 * i / n
            f = 0.0012 * max(0.0, noise.noise(Vector((math.cos(R(g)) * 3, math.sin(R(g)) * 3, a * 60)))) if dr < 0.005 else 0.0
            rij.append(m + polar(a, r - dr - f, g))
        rijen.append(rij)
    b.klaar(b.raster("bovenarm_binnenplaat", rijen, staal))
    o = []
    for i, g in enumerate((52, 110, 170, 232, 318)):
        o += b.zeskant(m + polar(a1 - 0.0002, 0.0255, g), X_AS, 0.0028, 0.0022, grijs if i % 2 else zwaar, ring=0.0037, mat_ring=staal)
    b.klaar(o, "bovenarm_binnenplaat_bouten")


# ---------------------------------------------------------------- basisraam
def basisraam(b, it, polar, staal, zwaar, grijs, messing):
    F = it["basisraam"]
    (x0, x1), (y0, y1), (z0, z1), d = F["x"], F["y"], F["z"], F["dik"]
    xm, br = (x0 + x1) / 2, x1 - x0
    # buiten en binnen over de volle breedte; voor en achter ertegenaan, voor steekt 4 mm voorbij de buitenhoek
    B = {"buiten": Balk([(xm, y0 + 0.0004, z0 + d / 2), (xm, y1 - 0.0004, z0 + d / 2)], (0, 0, -1), br, d, ("hoek", "hoek"), happen=[(0.041, 1, 0.0016, 0.004)], deuken=[(0.036, 0.004, 0.0010, 0.006)], zaad=1.3),
         "binnen": Balk([(xm, y0 + 0.0004, z1 - d / 2), (xm, y1 - 0.0004, z1 - d / 2)], (0, 0, 1), br, d, zaad=2.7, deuken=[(0.030, -0.003, 0.0012, 0.008)]),
         "voor": Balk([(xm + 0.0006, y0 - 0.0006 + d / 2, z0 - 0.0040), (xm - 0.0004, y0 - 0.0006 + d / 2, z1 - 0.0006)], (0, -1, 0), br, d, ("schuin", "hoek"), happen=[(0.044, -1, 0.0018, 0.0035)], zaad=4.1),
         "achter": Balk([(xm, y1 + 0.0006 - d / 2, z0 + 0.0006), (xm, y1 + 0.0006 - d / 2, z1 - 0.0006)], (0, 1, 0), br, d, zaad=5.9)}
    for nm, mat in (("buiten", staal), ("binnen", zwaar), ("voor", staal), ("achter", b.mat("staal_grijs_kast"))):
        B[nm].mesh(b, "bovenarm_basisraam_" + nm, mat, bev=0.0012)
    o = []
    # op elke hoek een bout met ring; waar een staander over het raam ligt, gaat de bout door beide (zie kast)
    for nm, s, w, r, h, m1, m2 in (("buiten", 0.0345, 0.0010, 0.0036, 0.0028, zwaar, grijs), ("binnen", 0.0075, 0, 0.0036, 0.0028, grijs, zwaar), ("binnen", -0.0075, 0.001, 0.0032, 0.0026, zwaar, grijs)):
        p, N = B[nm].op(s, w)
        o += b.zeskant(p, N, r, h, m1, ring=r + 0.0011, mat_ring=m2)
    p, N = B["achter"].op(0.0320, 0.0035)
    o.append(b.niet(p, N, 0.0030, 0.0022, zwaar))
    # hoekplaatje op de hoek voor-binnen: een lap over de voorkant met twee nagels
    lap = Balk([(xm + 0.0010, y0 - 0.0010, 0.0150), (xm - 0.0008, y0 - 0.0010, 0.0312)], (0, -1, 0), 0.0125, 0.0024, ("schuin", "hoek"), zaad=8.8, ruw=0.0012, happen=[(0.006, -1, 0.0015, 0.003)])
    lap.mesh(b, "bovenarm_raam_hoekplaatje", zwaar, bev=0.0005)
    for s, w in ((0.0050, -0.0025), (0.0115, 0.0028)):
        p, N = lap.op(s, w)
        o.append(b.niet(p, N, 0.0022, 0.0017, grijs))
    b.klaar(o, "bovenarm_raam_bouten")
    # zadels: blokken van de buiswand tot in de balk
    o = []

    def zadel(nm, n, tot, breed, mat, dx=0.0012):
        as_, r = Vector((0, *it[nm]["as_yz"])), it[nm]["r"]
        n = Vector(n)
        t = X_AS.cross(n)
        bn = r - 0.0010
        rij = [[as_ + X_AS * x + n * h + t * w for h, w in ((bn, -breed / 2), (tot, -breed / 2 - 0.0008), (tot, breed / 2 + 0.0005), (bn, breed / 2))] for x in (x0 - dx, x1 + dx)]
        o.append(b.kit.bevel(b.raster("zadel", rij, mat), 0.0007, 2))
    ay, az = it["buis_A"]["as_yz"]
    by, bz = it["buis_B"]["as_yz"]
    cy, cz = it["buis_C"]["as_yz"]
    zadel("buis_A", (0, 0, -1), az - z0 - d + 0.0008, 0.0120, zwaar)
    zadel("buis_A", (0, -1, 0), ay - y0 - d + 0.0008, 0.0090, grijs, 0.0004)
    zadel("buis_B", (0, 1, 0), y1 - d - by + 0.0008, 0.0110, zwaar)
    zadel("buis_B", (0, 0, -1), bz - z0 - d + 0.0008, 0.0095, staal, 0.0020)
    zadel("buis_C", (0, 0, 1), z1 - d - cz + 0.0008, 0.0110, messing)
    b.klaar(o, "bovenarm_raam_zadels")
    e = it["bus_B_eind"]
    b.klaar(b.bus(e["op"], e["wijst_naar"], 0.004, 0.008, 0.0032, grijs, voet=0.0012), "bovenarm_bus_B_eind")
    # een las in de hoek tussen de balken
    b.klaar([b.las(lambda u: (x1 - 0.0010, y1 - d - 0.0004 + 0.0002 * math.sin(u * 9), z0 + d + 0.0012 + 0.016 * u), 0.016, 0.0010, zwaar),
             b.las(lambda u: (x0 + 0.002 + 0.012 * u, y0 - 0.0002, z0 - 0.0006), 0.012, 0.0011, zwaar)], "bovenarm_raam_lassen")


# ---------------------------------------------------------------- kast
def plaatassen(it):
    """Oorsprong en assen van de lampplaat (buitenvlak): L naar buiten, ex langs de arm, ey naar achter."""
    P = it["lampplaat"]
    L = Vector(P["richting"]).normalized()
    return Vector(P["middelpunt_buitenvlak"]), L, (X_AS - L * L.x).normalized(), Vector((0, 1, 0))


def kast(b, it, polar, staal, zwaar, grijs, messing):
    """Maten: MATEN['kast'] in parts/90_blockout.py. Aan de kant van de kogel staan geen koppen: alle bouten wijzen naar buiten."""
    t = it["kast"]["balk"]["dik"]
    bouten, nagels, lassen = [], [], []
    ty = it["kast"]["zijvlakken_y"][1]

    def bout(bk, s, w=0.0, r=0.0038, h=0.0028, m=zwaar, m2=grijs):
        p, N = bk.op(s, w)
        bouten.extend(b.zeskant(p, N, r, h, m, ring=r + 0.0013, mat_ring=m2))

    def nagel(bk, s, w=0.0, r=0.0032, h=0.0023, m=zwaar):
        p, N = bk.op(s, w)
        nagels.append(b.niet(p, N, r, h, m, 18))

    def schroef(bk, s, w=0.0, r=0.0034, h=0.0022, m=grijs):
        p, N = bk.op(s, w)
        bouten.append(b.draai("w", [(-0.0005, 0), (-0.0005, r + 0.0011), (0.0005, r + 0.0011), (0.0008, r + 0.0006), (0.0008, 0)], zwaar, p, N, 24))
        bouten.extend(b.sleuf(p + N * 0.0006, N, r, h, m))

    # ---- buitenrand voor: één lange zware balk van het raam over de rand van de plaat tot de bovenbalk
    rv = Balk([(0.0985, -0.0247, -0.0349), (0.0250, -0.0328, -0.04215), (-0.0095, -0.0332, -0.0420)], [(0.0968, 0, -0.9953), (0, 0, -1)], 0.0140, t + 0.0003, ("rond", "rond"),
              happen=[(0.036, 1, 0.0018, 0.005), (0.081, -1, 0.0014, 0.004)], deuken=[(0.058, 0.002, 0.0011, 0.007), (0.024, -0.004, 0.0008, 0.005)], zaad=11.0)
    rv.mesh(b, "bovenarm_kast_rand_voor", grijs, bev=0.0012)
    bout(rv, 0.0072, 0, 0.0048, 0.0032, zwaar, staal)
    nagel(rv, 0.0400, 0.0005, 0.0038, 0.0026)
    schroef(rv, 0.0700, 0, 0.0036)
    bout(rv, -0.0070, 0, 0.0046, 0.0030, grijs, zwaar)
    # ---- staander voor: geknikt op X 0.042, onderaan over het raam
    sv = Balk([(0.1000, -0.0301, -0.0262), (0.0420, -0.0385, -0.0330), (0.0165, -0.0385, -0.0330)], (0, -1, 0), 0.0140, t, ("hoek", "schuin"), happen=[(0.040, -1, 0.0016, 0.005)],
              deuken=[(0.030, 0.0, 0.0010, 0.008)], zaad=13.0)
    sv.mesh(b, "bovenarm_kast_staander_voor", staal, gat=[(0.0225, 0.0010, 0.0021), (0.0480, 0.0, 0.0024)], bev=0.0011)
    bout(sv, 0.0064, 0.0005, 0.0046, 0.0026, grijs, zwaar)
    nagel(sv, 0.0360, 0.0008, 0.0036, 0.0021)
    tv = Balk([(0.0240, -0.0383, -0.0368), (-0.0098, -0.0383, -0.0368)], (0, -1, 0), 0.0090, t, ("hoek", "rond"), zaad=14.5, ruw=0.0004)
    tv.mesh(b, "bovenarm_kast_top_voor", zwaar, bev=0.0009)
    # ---- achter: hoekijzer met gaten, van het raam tot boven, uit een stelling gezaagd
    hoekijzer(b, it, grijs, bouten, nagels, staal, zwaar)
    # ---- schuine binnenbalken, met een lob om de bout op de knik
    kn = (0.0480, 0.0190)
    for s, nm, y_raam, mat in ((-1, "voor", -0.0301, zwaar), (1, "achter", 0.0391, staal)):
        ym = s * (ty - t / 2)
        N = (0, s, 0)
        dw = Balk([(kn[0] + 0.0050, ym - s * 0.0010, kn[1] + 0.0048), (0.0235, ym - s * 0.0010, -0.0315)], N, 0.0118, t, ("rond", "hoek"), zaad=15.0 + s, happen=[(0.030, -s, 0.0014, 0.004)])
        dw.mesh(b, f"bovenarm_kast_dwars_{nm}", staal if s < 0 else zwaar, gat=[(0.0300, 0.0, 0.0022)] if s > 0 else [(0.0260, -0.0008, 0.0019), (0.0330, 0.0010, 0.0019)], bev=0.0010)
        sc = Balk([(0.1000, y_raam + s * 0.0006, 0.0250), (kn[0] - 0.0045, ym + s * 0.0004, kn[1] - 0.0006)], N, 0.0126, t, ("hoek", "rond"), zaad=18.0 + s, deuken=[(0.030, 0.002, 0.0009, 0.006)],
                  smal=lambda q: 0.86 + 0.14 * min(1.0, abs(q - 0.028) / 0.022))
        sc.mesh(b, f"bovenarm_kast_schuin_{nm}", mat, bev=0.0010)
        if s < 0:
            bout(sc, 0.0075, 0, 0.0036, 0.0026, grijs, staal)
            # grote lob met een dikke ring en een sleufbout, zoals de schakel op de sheet
            p, Nn = sc.op(-0.0064)
            b.klaar(b.draai("oogring", [(-0.0006, 0.0040), (-0.0006, 0.0072), (0.0010, 0.0070), (0.0014, 0.0062), (0.0012, 0.0046), (0.0004, 0.0040)], grijs, p, Nn, 40, closed=True), "bovenarm_kast_oogring")
            bouten.extend(b.sleuf(p, Nn, 0.0038, 0.0024, zwaar))
            b.klaar(wikkel(b, sc, 0.0215, 5, zwaar, 0.0008), "bovenarm_kast_draad_voor")
            nagel(dw, -0.0170, 0.0, 0.0026, 0.0019)
        else:
            schroef(sc, 0.0075, 0, 0.0034)
            # deze kruising is met ijzerdraad vastgezet: de bout is weg
            b.klaar(wikkel(b, sc, sc.lang - 0.0125, 6, zwaar, 0.0009), "bovenarm_kast_draad_achter")
            bout(dw, -0.0140, 0.0, 0.0034, 0.0020, grijs, zwaar)
    # ---- bovenbalk, over de kogel, onder de twee randen door
    tb = Balk([(-0.0030, -0.0395, -0.0403), (-0.0028, 0.0393, -0.0403)], (0, 0, -1), 0.0140, t, ("hoek", "hoek"), happen=[(0.030, 1, 0.0020, 0.0045)], deuken=[(0.022, 0.002, 0.0007, 0.006)], zaad=21.0)
    tb.mesh(b, "bovenarm_kast_bovenbalk", zwaar, gat=[(0.0235, -0.0008, 0.0022)], bev=0.0010)
    # ---- middenbalk en een tweede strook ernaast: allebei van de plaat naar de bovenbalk
    mb = Balk([(0.0345, 0.0085, -0.0402), (-0.0060, -0.0030, -0.0402)], (0, 0, -1), 0.0125, t + 0.0036 - 0.0036, ("rond", "rond"), zaad=23.0, happen=[(0.016, 1, 0.0012, 0.003)])
    mb.mesh(b, "bovenarm_kast_middenbalk", staal, bev=0.0010)
    p, N = mb.op(-0.0062)
    bouten.extend(b.zeskant(p + N * 0.0001, N, 0.0036, 0.0027, grijs, ring=0.0048, mat_ring=zwaar))
    ls = Balk([(0.0300, -0.0165, -0.0424), (-0.0030, -0.0200, -0.0420)], (0, 0, -1), 0.0085, 0.0028, ("hoek", "schuin"), zaad=25.0, ruw=0.0010)
    ls.mesh(b, "bovenarm_kast_herstelstrook", grijs, bev=0.0006)
    nagel(ls, 0.0042, 0, 0.0025, 0.0018)
    nagel(ls, -0.0060, 0, 0.0025, 0.0018)
    # ---- kabelhouder met bus A: een dik oog boven op de bovenbalk
    e = it["bus_A"]
    op, n = Vector(e["op"]), Vector((-0.62, 0.74, -0.26)).normalized()
    o = [b.draai("houder", [(-0.0078, 0), (-0.0078, 0.0050), (-0.0064, 0.0066), (-0.0012, 0.0068), (0.0002, 0.0058), (0.0002, 0)], zwaar, op, n, 40),
         b.draai("oog", [(-0.0036 + 0.0021 * math.cos(math.tau * i / 12), 0.0066 + 0.0017 * math.sin(math.tau * i / 12)) for i in range(12)], staal, op, n, 40, closed=True),
         b.bus(op, n, 0.005, 0.008, 0.0037, grijs, voet=0.0008)]
    b.klaar(o, "bovenarm_bus_A")
    lassen.append(b.las(lambda u: (-0.0010 + 0.0085 * math.cos(math.tau * u), 0.0185 + 0.0072 * math.sin(math.tau * u), -0.0424), 0.045, 0.0011, zwaar))
    lassen.append(b.las(lambda u: rv.op(0.0125 + 0.022 * u, 0.0071 if rv.op(0.02, 0.007)[0].y > rv.op(0.02, -0.007)[0].y else -0.0071, 0.0004)[0], 0.022, 0.0011, zwaar))
    b.klaar(bouten, "bovenarm_kast_bouten")
    b.klaar(nagels, "bovenarm_kast_klinknagels")
    b.klaar(lassen, "bovenarm_kast_lassen")


def hoekijzer(b, it, mat, bouten, nagels, staal, zwaar):
    """L-profiel op de hoek achter-buiten: een flens op de zijkant (Y 0.0405) en een over de rand van de lampplaat."""
    y1, dik = 0.0405, 0.0036
    xs = [0.1000, 0.0996, 0.0985] + [0.0985 - 0.0018 * i for i in range(1, 60)]
    xs = [x for x in xs if x > -0.0085] + [-0.0090, -0.0098, -0.0102]

    def z_uit(x):                           # 1.8 mm boven de plaat; boven X 0.024 vlak
        return -0.0443 + 0.0968 / 0.9953 * max(0.0, x - 0.0245)
    rijen = []
    for x in xs:
        z, eind = z_uit(x), min(1.0, (min(0.1000 - x, x + 0.0102) + 0.0004) / 0.003)
        ph = (0.0170 if x > 0.024 else 0.0170 - 0.0050 * glad((0.024 - x) / 0.006)) - 0.0020 * (1 - eind)
        pb = 0.0135 - 0.0020 * (1 - eind)
        ph -= 0.0008 * max(0.0, noise.noise(Vector((x * 140, 5.0, 0))) + 0.3)
        pb -= 0.0010 * max(0.0, noise.noise(Vector((x * 120, 9.0, 0))) + 0.3) + (0.0024 * (1 - ((x - 0.048) / 0.004) ** 4) if abs(x - 0.048) < 0.004 else 0)
        c = 0.0012
        om = [(y1 - pb, z), (y1 - pb * 0.5, z), (y1 - c, z), (y1 - 0.0003, z + 0.0003), (y1, z + c), (y1, z + ph * 0.5), (y1, z + ph), (y1 - dik, z + ph), (y1 - dik, z + ph * 0.5),
              (y1 - dik, z + dik + 0.0008), (y1 - dik - 0.0008, z + dik), (y1 - pb * 0.5, z + dik), (y1 - pb, z + dik)]
        rijen.append([(x, y, zz) for y, zz in om])
    ob = b.raster("bovenarm_kast_hoekijzer", rijen, mat)
    sn = []
    for i, x in enumerate((0.0805, 0.0690, 0.0575, 0.0345, 0.0130)):        # sleufgaten op een vaste steek, zoals bij stellingijzer
        z = z_uit(x)
        if x > 0.03:
            sn.append(b.draai("snij", [(-0.008, 0), (-0.008, 0.0025), (0.004, 0.0025), (0.004, 0)], mat, (x, y1, z + 0.0105), (0, 1, 0), 20))
        if i != 3:
            sn.append(b.draai("snij", [(-0.008, 0), (-0.008, 0.0023), (0.004, 0.0023), (0.004, 0)], mat, (x + 0.004, y1 - 0.0078, z), (0, 0, -1), 20))
    b.klaar(gaten(b, ob, sn), bev=0.0007)
    Lh = Vector((0.0968, 0, -0.9953))
    bouten += b.zeskant((0.0945, y1 - 0.0068, z_uit(0.0945)), Lh, 0.0046, 0.0032, zwaar, ring=0.0060, mat_ring=staal)
    bouten += b.zeskant((-0.0035, y1 - 0.0066, z_uit(0)), (0, 0, -1), 0.0036, 0.0026, staal, ring=0.0048, mat_ring=zwaar)
    bouten += b.zeskant((0.0955, y1, z_uit(0.0955) + 0.0110), (0, 1, 0), 0.0038, 0.0021, zwaar, ring=0.0051, mat_ring=staal)
    nagels.append(b.niet((0.0480, y1, z_uit(0.048) + 0.0105), (0, 1, 0), 0.0032, 0.0020, zwaar, 18))
    nagels.append(b.niet((0.0250, y1 - 0.0070, z_uit(0.025)), (0, 0, -1), 0.0034, 0.0024, zwaar, 18))


def lampplaat(b, it, staal, zwaar, grijs):
    PL, La = it["lampplaat"], it["lamp"]
    M, L, ex, ey = plaatassen(it)
    hu, hy, dik = (PL["x"][1] - PL["x"][0]) / 2 / ex.x, PL["y"][1], PL["dik"]

    def op(u, y, h=0.0):
        return M + ex * u + ey * y + L * h

    def krul(s, w):                         # de hoek boven-achter krult 2 mm op
        y = w * (1 if tegen > 0 else -1)
        return 0.0020 * max(0.0, ((0.016 - s) + (y - 0.004)) / 0.030) ** 2 * 1.6 if s < 0.016 + y - 0.004 else 0.0
    T, tegen = ex, ex.cross(L).dot(ey)
    kol = [i / 14 - 1 for i in range(29)]
    bk = Balk([op(-hu, 0, -dik / 2), op(hu, 0, -dik / 2)], L, 2 * hy, dik, ("hoek", "hoek"), krul=krul, zaad=31.0, r_hoek=0.005, kol=kol, ruw=0.0009,
              deuken=[(0.018, tegen * 0.016, 0.0010, 0.007), (0.060, tegen * 0.014, 0.0012, 0.008), (0.050, tegen * -0.018, 0.0008, 0.006), (0.030, tegen * 0.020, 0.0008, 0.005)])
    lu, ly = (La["middelpunt"][0] - M.x) / ex.x, La["middelpunt"][1]
    blind = (-0.0225, -0.0015)
    bk.mesh(b, "bovenarm_lampplaat", staal, gat=[(hu + blind[0], tegen * blind[1], 0.0054), (hu + 0.0265, tegen * 0.0125, 0.0019), (hu - 0.0235, tegen * 0.0185, 0.0022)], bev=0.0009)
    o = [b.draai("dop", [(-0.0040, 0), (-0.0040, 0.0050), (0.0002, 0.0049), (0.0018, 0.0040), (0.0027, 0.0022), (0.0029, 0)], zwaar, op(*blind), L, 32),
         b.draai("dopring", [(-0.0003, 0.0052), (-0.0003, 0.0076), (0.0010, 0.0075), (0.0015, 0.0068), (0.0009, 0.0053)], grijs, op(*blind), L, 40, closed=True)]
    b.klaar(o, "bovenarm_blind_dopje")
    # zware strip dwars over de onderrand: klemt de plaat op het basisraam
    sp = Balk([op(0.0366, -0.0172, -0.0013), op(0.0360, 0.0262, -0.0013)], L, 0.0145, 0.0064, ("hoek", "hoek"), zaad=33.0, ruw=0.0011, happen=[(0.016, 1, 0.0016, 0.004)])
    sp.mesh(b, "bovenarm_plaatstrip", zwaar, bev=0.0006)
    lassen = [b.las(lambda u: op(0.0291 - 0.0006 * u, -0.0165 + 0.026 * u, 0.0003), 0.024, 0.0011, zwaar)]
    b.klaar(lassen, "bovenarm_plaatlassen")
    n = []
    for i, (u, y, r) in enumerate(((-0.0310, -0.0120, 0.0030), (-0.0305, 0.0085, 0.0033), (-0.0120, 0.0190, 0.0030), (0.0075, 0.0195, 0.0032), (0.0085, -0.0175, 0.0026), (-0.0085, -0.0205, 0.0028))):
        q = op(u, y)
        if i in (1, 3):
            n.append(b.draai("w", [(-0.0006, 0), (-0.0006, 0.0050), (0.0005, 0.0050), (0.0008, 0.0046), (0.0008, 0)], grijs, q, L, 28))
            q = q + L * 0.0006
        n.append(b.niet(q, L, r, 0.0024, zwaar, 18))
    for s, rn, m in ((0.0085, 0.0040, zwaar), (0.0225, 0.0028, grijs), (0.0355, 0.0042, grijs)):
        p, N = sp.op(s)
        if rn > 0.003:
            n.append(b.draai("w", [(-0.0006, 0), (-0.0006, rn + 0.0016), (0.0005, rn + 0.0016), (0.0009, rn + 0.0011), (0.0009, 0)], staal, p, N, 28))
        n.append(b.niet(p + N * (0.0007 if rn > 0.003 else 0), N, rn, 0.0028, m, 20))
    b.klaar(n, "bovenarm_plaat_klinknagels")


def lamp(b, it, staal, zwaar, grijs, messing):
    La = it["lamp"]
    m, d = Vector(La["middelpunt"]), Vector(La["richting"]).normalized()
    rr, rl, hr = La["rand_r"], La["lens_r"], La["rand_hoog"]
    prof = [(-0.0015, rl - 0.0006), (-0.0015, rr - 0.0002), (0.0010, rr), (hr * 0.72, rr), (hr - 0.0002, rr - 0.0010), (hr, rr - 0.0018), (hr, rl + 0.0012), (hr - 0.0004, rl + 0.0004), (hr - 0.0014, rl), (0.0010, rl - 0.0006)]
    n, rijen = 72, []
    for i in range(n):                      # zware, met de hand gevijlde rand: een tikje onrond, twee deuken
        t = math.tau * i / n
        f = 1 - 0.018 * max(0.0, noise.noise(Vector((math.cos(t) * 1.6, math.sin(t) * 1.6, 4.0))))
        dk = sum(dp * math.exp(-(((t - a) * rr) / br) ** 2) for a, dp, br in ((1.9, 0.0010, 0.0022), (4.4, 0.0007, 0.0030)))
        rijen.append([(a, (r * f - dk if r > rl + 0.002 else r) * math.sin(t), (r * f - dk if r > rl + 0.002 else r) * math.cos(t)) for a, r in prof])
    ring = b.zet(b.raster("bovenarm_lamp_ring", rijen, grijs, dicht=True), m, d)
    e1 = d.orthogonal().normalized()
    e2 = d.cross(e1)
    hoeken = (12, 80, 155, 222, 300)

    def plek(g, h):
        return m + d * h + (e1 * math.cos(R(g)) + e2 * math.sin(R(g))) * (rl + rr + 0.0004) / 2
    ring = gaten(b, ring, [b.draai("snij", [(-0.0018, 0), (-0.0018, 0.0012), (0.002, 0.0012), (0.002, 0)], grijs, plek(222, hr), d, 14)])
    b.klaar(ring, bev=0.0004)
    o = []
    for i, g in enumerate(hoeken):
        if g == 222:                        # deze bout ontbreekt
            continue
        o += b.sleuf(plek(g, hr - 0.0002), d, 0.0021, 0.0013, zwaar) if i == 1 else b.zeskant(plek(g, hr - 0.0001), d, 0.0022, 0.0016, zwaar, onder=0.0004)
    b.klaar(o, "bovenarm_lamp_bouten")
    # bol glas: de rand ligt 3 mm onder de rand van de ring, het midden 2 mm hoger
    h0, sag = hr - La["lens_verzonken"], 0.0020
    Rb = (rl ** 2 + sag ** 2) / (2 * sag)
    amax = math.asin(min(1.0, rl / Rb))
    prof = [(h0 + sag - Rb + Rb * math.cos(amax * i / 16), Rb * math.sin(amax * i / 16)) for i in range(17)] + [(h0 - 0.002, rl), (h0 - 0.002, 0)]
    mt = b.kit.mat("lamp_oranje")
    gloei(mt, m, rl)
    lens = b.klaar(b.draai("lens", prof, mt, m, d, seg=64), "bovenarm_lamp_lens", recht=False)
    lens["keep_material"] = True


# ---------------------------------------------------------------- kastmechaniek
def oog(b, p, n, r_uit, r_in, h, mat, seg=32):
    return b.draai("oog", [(-h / 2, r_in), (-h / 2, r_uit - 0.0004), (-h / 2 + 0.0004, r_uit), (h / 2 - 0.0004, r_uit), (h / 2, r_uit - 0.0004), (h / 2, r_in)], mat, p, n, seg, closed=True)


def kastmechaniek(b, it, polar, staal, zwaar, grijs, messing):
    """Voor: strook van de binnenplaat naar het raam, met twee tandwielen en een drijfstang naar de staander.
    Achter: de tweede strook, met een schijf en een hefboom naar het hoekijzer."""
    o = []
    V, A = Vector((0, -1, 0)), Vector((0, 1, 0))
    # strook voor
    s1 = Balk([(0.0515, -0.0252, -0.0010), (0.0935, -0.0285, -0.0010)], V, 0.0100, 0.0040, ("hoek", "recht"), zaad=41.0)
    s1.mesh(b, "bovenarm_plaatstrook_voor", staal, bev=0.0008)
    o += b.zeskant(*s1.op(0.0040), 0.0024, 0.0016, grijs)
    arm = Balk([(0.0665, -0.0285, 0.0), (0.0508, -0.0272, -0.0165)], V, 0.0080, 0.0024, ("rond", "rond"), zaad=42.0)
    arm.mesh(b, "bovenarm_mechaniek_beugel", zwaar, bev=0.0005)
    c1, c2 = Vector((0.0670, -0.0335, -0.0005)), Vector((0.0530, -0.0325, -0.0137))
    w1 = tandkrans(b, "bovenarm_mechaniek_tandwiel", 14, 0.0120, 0.0095, 0.0018, -0.0020, 0.0020, messing, c1, V, slijt=0.0006)
    w1 = gaten(b, w1, [b.draai("snij", [(-0.004, 0), (-0.004, 0.0016), (0.004, 0.0016), (0.004, 0)], messing, c1 + Vector((math.cos(R(a)), 0, math.sin(R(a)))) * 0.0063, V, 16) for a in (20, 110, 200, 290)])
    b.klaar(w1, bev=0.0003)
    w2 = tandkrans(b, "bovenarm_mechaniek_tandwiel_klein", 9, 0.0080, 0.0056, 0.0015, -0.0020, 0.0020, grijs, c2, V, slijt=0.0004)
    b.klaar(w2, bev=0.0003)
    for c, r, m in ((c1, 0.0026, zwaar), (c2, 0.0022, zwaar)):
        o.append(b.draai("as", [(-0.0070, 0), (-0.0070, 0.0020), (0.0026, 0.0020), (0.0026, 0)], grijs, c, V, 16))
        o += b.zeskant(c + V * 0.0020, V, r, 0.0018, m, ring=r + 0.0011, mat_ring=staal)
    # drijfstang van het grote wiel naar de staander
    p0, p1 = Vector((0.0735, -0.0372, 0.0030)), Vector((0.0400, -0.0376, -0.0215))
    dr = Balk([p0, p1], V, 0.0070, 0.0026, ("rond", "rond"), zaad=44.0, smal=lambda s: 0.78 + 0.30 * abs(2 * s / 0.0415 - 1) ** 3)
    dr.mesh(b, "bovenarm_mechaniek_hefboom_voor", staal, bev=0.0006)
    o += [oog(b, p0 + V * 0.0002, V, 0.0052, 0.0018, 0.0034, staal), oog(b, p1 + V * 0.0002, V, 0.0052, 0.0018, 0.0034, staal)]
    o.append(b.draai("kruk", [(-0.0045, 0), (-0.0045, 0.0019), (0.0020, 0.0019), (0.0020, 0)], grijs, p0, V, 16))
    o += b.zeskant(p0 + V * 0.0018, V, 0.0024, 0.0016, grijs) + b.sleuf(p1 + V * 0.0018, V, 0.0024, 0.0014, grijs)
    # strook achter, met een schijf erop en de tweede hefboom
    s2 = Balk([(0.0515, 0.0360, 0.0060), (0.0935, 0.0372, 0.0060)], A, 0.0100, 0.0040, ("hoek", "recht"), zaad=46.0)
    s2.mesh(b, "bovenarm_plaatstrook_achter", staal, bev=0.0008)
    o += b.zeskant(*s2.op(0.0040, -0.0010), 0.0024, 0.0016, zwaar)
    q0, q1 = Vector((0.0720, 0.0394, 0.0050)), Vector((0.0385, 0.0404, -0.0325))
    o.append(b.draai("schijf", [(-0.0026, 0), (-0.0026, 0.0098), (-0.0018, 0.0105), (-0.0010, 0.0098), (-0.0004, 0.0098), (0.0004, 0.0105), (0.0012, 0.0098), (0.0012, 0)], messing, q0 - A * 0.0010, A, 40))
    hb = Balk([q0 + A * 0.0008, q1], A, 0.0070, 0.0026, ("rond", "rond"), zaad=47.0, deuken=[(0.020, 0, 0.0006, 0.004)])
    hb.mesh(b, "bovenarm_mechaniek_hefboom_achter", zwaar, bev=0.0006)
    o += b.zeskant(q0 + A * 0.0020, A, 0.0026, 0.0018, grijs, ring=0.0036, mat_ring=staal)
    o += b.zeskant(q1 + A * 0.0012, A, 0.0026, 0.0014, zwaar, ring=0.0035, mat_ring=grijs)
    b.klaar(o, "bovenarm_mechaniek_as")


# ---------------------------------------------------------------- band 1
def omhulling(cirkels, extra):
    """Bolle omhulling (y, z) van cirkels (y, z, r), alle stralen plus extra. Overgenomen uit 90_blockout.py."""
    p = sorted({(round(y + (r + extra) * math.cos(t), 6), round(z + (r + extra) * math.sin(t), 6)) for y, z, r in cirkels for t in (math.tau * i / 72 for i in range(72))})

    def half(rij):
        u = []
        for q in rij:
            while len(u) > 1 and (u[-1][0] - u[-2][0]) * (q[1] - u[-2][1]) - (u[-1][1] - u[-2][1]) * (q[0] - u[-2][0]) <= 0:
                u.pop()
            u.append(q)
        return u[:-1]
    return half(p) + half(p[::-1])


def band_1(b, it, polar, staal, zwaar, grijs):
    K = it["band_1"]
    x0, x1 = K["x"]
    xm, dik, vrij = (x0 + x1) / 2, K["dik"], K["vrij_van_de_bundel"]
    D = it["dunne_stang"]
    cirkels = [(*it["buis_A"]["as_yz"], it["buis_A"]["r"]), (*it["buis_B"]["as_yz"], it["buis_B"]["r"]), (*it["buis_C"]["as_yz"], it["buis_C"]["r_na_de_stap"]), (*D["as_yz"], D["r"])]
    H = [Vector((0, *q)) for q in omhulling(cirkels, vrij + dik)]
    cum = [0.0]
    for p, q in zip(H, H[1:] + H[:1]):
        cum.append(cum[-1] + (q - p).length)
    om = cum[-1]

    def op(s):
        """Punt op de buitenkant van de band en de normaal, s langs de omtrek (achter, binnen, voor, buiten)."""
        def punt(v):
            v %= om
            i = max(j for j in range(len(H)) if cum[j] <= v)
            return H[i].lerp(H[(i + 1) % len(H)], (v - cum[i]) / max(cum[i + 1] - cum[i], 1e-9))
        t = (punt(s + 0.0012) - punt(s - 0.0012)).normalized()
        return punt(s), Vector((0, t.z, -t.y))
    raster = [i * om / 2000 for i in range(2000)]
    sa = min((s for s in raster if op(s)[0].y > 0.02), key=lambda s: abs(op(s)[0].z - 0.0010))
    sb = min((s for s in raster if op(s)[0].z < -0.015), key=lambda s: abs(op(s)[0].y - 0.0040))
    # scheef om Z: de voorkant gaat naar de schouder, de achterkant naar de elleboog (de buigkant krijgt zo meer ruimte)
    M = Matrix.Translation((xm, 0.004, 0)) @ Matrix.Rotation(-R(float(str(K["scheef"]).split()[0])), 4, "Z") @ Matrix.Translation((-xm, -0.004, 0))

    def scheef(obs):
        for ob in obs if isinstance(obs, list) else [obs]:
            ob.matrix_basis = M @ ob.matrix_basis
        return obs
    gap = 0.0015
    lang1, lang2 = (sb - sa) % om, (sa - sb) % om
    for nm, s0, l, mat in (("lang", sa, lang1, staal), ("kort", sb, lang2, zwaar)):
        n, rijen = int(l / 0.0016), []
        for i in range(n + 1):
            s = s0 + gap + (l - 2 * gap) * i / n
            p, N = op(s)
            ry = [0.0007 * max(0.0, noise.noise(Vector((s * 160, k * 5.0, 2.0))) + 0.3) for k in (0, 1)]
            hap = 0.0016 * max(0.0, 1 - ((s - sa - 0.030) / 0.004) ** 4) if nm == "lang" else 0.0
            rij = []
            for x, h in ((x0 + ry[0] + hap, -0.0009), (x0 + ry[0] + hap + 0.0009, 0.0), (x0 + 0.005, 0.0), (xm, 0.0), (x1 - 0.005, 0.0), (x1 - ry[1] - 0.0009, 0.0), (x1 - ry[1], -0.0009),
                         (x1 - ry[1], -dik), (xm, -dik), (x0 + ry[0] + hap, -dik)):
                if h > -0.002:              # de scheefstand duwt de voorkant naar voren: daar iets dunner
                    h -= 0.0008 * glad((-p.y - 0.014) / 0.010)
                if x0 + 0.002 < x < x1 - 0.002 and h > -0.002:    # hamerslagen, alleen naar binnen
                    h -= 0.0008 * max(0.0, noise.noise(Vector((s * 75, x * 90, 7.0))))
                rij.append(p + N * h + X_AS * x)
            rijen.append(rij)
        b.klaar(scheef(b.raster("band", rijen, mat)), f"bovenarm_band_1_{nm}")
    o, lassen = [], []
    for k, (s, w) in enumerate(((sa, 1.0), (sb, 0.84))):
        p, N = op(s)
        t = X_AS.cross(N)
        for kant in (1, -1):
            hg = 0.0070 - (0.0010 if kant < 0 else 0)
            oor = Balk([p + X_AS * (xm + (0.0006 if kant > 0 else 0)) + t * (kant * (gap + 0.0019)) - N * 0.0030, p + X_AS * xm + t * (kant * (gap + 0.0019)) + N * hg], t * kant, (x1 - x0) * w, 0.0038,
                       ("recht", "hoek"), zaad=51.0 + k * 3 + kant, r_hoek=0.0045 if kant > 0 else 0.0025, stap=0.0012)
            ob = oor.mesh(b, "oor", staal if (kant > 0) != (k == 1) else zwaar, bev=0.0008)
            ob.name = f"bovenarm_band_1_oor_{'achter' if k == 0 else 'buiten'}_{'a' if kant > 0 else 'b'}"
            scheef(ob)
            ob.data.transform(ob.matrix_basis)
            ob.matrix_basis = Matrix.Identity(4)
        q, half = p + X_AS * (xm + 0.0006) + N * 0.0028, gap + 0.0038
        o.append(b.draai("bout", [(-half - 0.001, 0), (-half - 0.001, 0.0021), (half + 0.001, 0.0021), (half + 0.001, 0)], grijs, q, t, 16))
        o += b.zeskant(q + t * half, t, 0.0038 if k == 0 else 0.0035, 0.0030, grijs if k else zwaar, ring=0.0046, mat_ring=grijs)
        o += b.zeskant(q - t * half, -t, 0.0036, 0.0028, zwaar if k else grijs, tap=0.0020)
    b.klaar(scheef(o), "bovenarm_band_1_bouten")
    o = []
    # klinknagels: binnen, binnen-achter, buiten-voor (nog niet op de buigkant) en buiten-achter
    for ds, r in ((0.026, 0.0030), (0.0445, 0.0026), (lang1 - 0.0125, 0.0032), (lang1 + 0.0140, 0.0030)):
        p, N = op(sa + ds)
        o.append(b.niet(p + X_AS * (xm + 0.0012 * b.rng.uniform(-1, 1)) - N * 0.0006, N, r, 0.0027, zwaar if r < 0.003 else grijs, 18))
        print(f"[part] 20: klinknagel band 1 op Y {p.y:.4f} Z {p.z:.4f}")
    b.klaar(scheef(o), "bovenarm_band_1_klinknagels")
    # zadels tussen buis en band
    o = []
    for (cy, cz, r), g, br, mat in ((cirkels[0], 200, 0.009, zwaar), (cirkels[0], 262, 0.008, staal), (cirkels[1], 78, 0.010, grijs), (cirkels[1], 165, 0.008, zwaar), (cirkels[2], 20, 0.009, zwaar), (cirkels[2], 330, 0.007, grijs)):
        c, n = Vector((0, cy, cz)), polar(0, 1, g)
        t = X_AS.cross(n)
        rij = [[c + X_AS * x + n * h + t * w for h, w in ((r - 0.0009, -br / 2), (r + vrij + 0.0008, -br / 2), (r + vrij + 0.0008, br / 2), (r - 0.0009, br / 2))] for x in (x0 - 0.0014, x1 + 0.0010)]
        o.append(b.kit.bevel(b.raster("zadel", rij, mat), 0.0005, 2))
    b.klaar(scheef(o), "bovenarm_band_1_zadels")
    # bus A_eind op een stompje op de hoek buiten-achter
    e = it["bus_A_eind"]
    q, w = Vector(e["op"]), Vector((-0.90, 0.30, -0.32)).normalized()
    n = (q - Vector((q.x, *it["buis_B"]["as_yz"]))).normalized()
    o = [b.draai("stomp", [(-0.0045, 0), (-0.0045, 0.0062), (-0.0022, 0.0050), (0.0012, 0.0046), (0.0012, 0)], grijs, q, n, 28), b.bus(q - w * 0.0010, w, 0.005, 0.009, 0.0037, grijs, voet=0.0008)]
    t = X_AS.cross(n)
    v = q - n * 0.0022
    o.append(b.las(lambda u: v + X_AS * (0.0060 * math.cos(math.tau * u)) + t * (0.0058 * math.sin(math.tau * u)) - n * 0.0006 * math.sin(math.tau * u) ** 2, 0.037, 0.0010, zwaar))
    b.klaar(o, "bovenarm_bus_A_eind")
    # bus B: op de kop van het achterste oor, met een stompje tot in het oor
    B = Vector((0.202, 0.040, 0.006))
    b.klaar([b.bus(B, (-1, 0, 0), 0.005, 0.008, 0.0033, grijs, voet=0.0007), b.draai("stomp", [(-0.0070, 0), (-0.0070, 0.0040), (-0.0004, 0.0052), (0, 0.0052), (0, 0)], zwaar, B, (-1, 0, 0), 28)], "bovenarm_bus_B")
    v = K["y"][0]
    print(f"[part] 20: band 1 omtrek {om * 1000:.0f} mm, parts.json voorkant Y {v}")


def stangen(b, it, polar, zwaar, grijs, koper, messing):
    # ---- dunne stang, van de binnenplaat tot in band 1, knik van 3 graden op X 0.150
    D = it["dunne_stang"]
    x0, x1 = D["x"]
    o, rd = Vector((0, *D["as_yz"])), D["r"]
    naar = Vector((0, -0.35, 0.937))

    def baan(x):
        return o + Vector((x, 0, 0)) + naar * knik_uit(x, 0.150)
    N = 150
    xs = [x0 - 0.0012 + (x1 - x0 + 0.0012) * k / N for k in range(N + 1)]
    st = [b.slang("ds", [baan(x) for x in xs], lambda k: rd - (0.00035 if xs[k] < x0 + 0.014 and k % 2 else 0) - 0.0002 * abs(noise.noise(Vector((xs[k] * 260, 3.0, 0)))), zwaar, 14)]
    st += b.zeskant(baan(x0) - X_AS * 0.0002, (1, 0, 0), 0.0050, 0.0040, grijs)
    # koppelbus halverwege: ooit gebroken en weer aan elkaar gezet
    st.append(b.draai("mof", [(0, 0.0028), (0, 0.0043), (0.0006, 0.0048), (0.0052, 0.0048), (0.0058, 0.0042), (0.0072, 0.0042), (0.0078, 0.0048), (0.0124, 0.0048), (0.0130, 0.0043), (0.0130, 0.0028)], grijs, baan(0.128), X_AS, 28, closed=True))
    st += b.sleuf(baan(0.131) + polar(0, 0.0046, 250), polar(0, 1, 250), 0.0014, 0.0009, zwaar)
    b.klaar(st, "bovenarm_dunne_stang")
    # blokje dat het eind in band 1 vasthoudt
    p = baan(0.2030)
    c = Vector((0, -math.sqrt(0.5), math.sqrt(0.5)))
    b.klaar(b.kit.box("blok", (0.008, 0.0070, 0.0060), b.c, zwaar, loc=(0.2065, p.y + c.y * 0.0002, p.z)), "bovenarm_stangblok", bev=0.0006)
    # ---- koperen stang met een flauwe bocht, wartel aan elk eind
    K = it["koperen_stang"]
    x0, x1 = K["x"]
    o, r = Vector((0, *K["as_yz"])), K["r"]

    def kb(x):
        u = min(1.0, max(0.0, (x - x0) / (x1 - x0)))
        f = math.sin(math.pi * u) ** 2
        return o + Vector((x, 0, 0)) + Vector((0, -0.0023 * f + 0.0005 * math.sin(u * 14) * f, -0.0014 * f))
    xs = [x0 - 0.003 + (x1 + 0.0015 - x0 + 0.003) * k / 90 for k in range(91)]
    st = [b.slang("koper", [kb(x) for x in xs], lambda k: r - 0.00025 * abs(noise.noise(Vector((xs[k] * 180, 8.0, 0)))) - (0.0005 * math.exp(-((xs[k] - 0.161) / 0.003) ** 2)), koper, 18)]
    b.klaar(st, "bovenarm_koperen_stang")
    st = []
    for xe, ri in ((x0 - 0.0002, 1), (x1 - 0.0024, -1)):
        prof = [(-0.0010, r - 0.0004), (-0.0010, 0.0056), (0.0042, 0.0056), (0.0048, 0.0050), (0.0048, 0.0043), (0.0082, 0.0043), (0.0086, 0.0039), (0.0086, r - 0.0004)]
        st.append(b.draai("wartel", prof, messing, kb(xe), (ri, 0, 0), 6 if ri > 0 else 24, closed=True, rol=0.35))
    b.klaar(st, "bovenarm_koper_wartels")
    # beugeltje dat de koperen stang op buis A houdt
    x = 0.168
    p, a = kb(x), Vector((x, *it["buis_A"]["as_yz"]))
    d = (a - p).normalized()
    t = X_AS.cross(d)
    o = [b.draai("klem", [(-0.0026, r - 0.0003), (-0.0026, r + 0.0011), (0.0026, r + 0.0011), (0.0026, r - 0.0003)], zwaar, p, X_AS, 24, closed=True)]
    af = (a - p).length - it["buis_A"]["r"]
    o.append(b.raster("lip", [[p + X_AS * u + d * h + t * w for u, w in ((-0.0026, -0.0013), (0.0026, -0.0013), (0.0026, 0.0013), (-0.0026, 0.0013))] for h in (r, af + 0.0008)], zwaar))
    b.klaar(o, "bovenarm_koper_beugel", bev=0.0003)


KERN = float(os.environ.get("LAMPKERN", "1.6"))        # sterkte van de kern tegenover parts.json; geel bleekt onder AgX naar lichtgeel, niet naar roze


def gloei(m, midden, r):
    """Gloeiende lens: een amberkleurige kern iets uit het midden, dieporanje aan de vuile rand. De kern krijgt 45 procent
    van de sterkte van parts.json en de rand 20. Alles samen (gloed plus wat de lens van de lampen terugkaatst) moet
    onder ongeveer 0.6 blijven: daarboven maakt AgX oranje bleek, bij 1.0 al zalmroze en bij 2.7 bijna wit (gemeten
    met een proefvlak, 24 dec). Daarom is het glas zelf bijna zwart."""
    tree = m.node_tree
    if any(n.name == "20_gloei" for n in tree.nodes):
        return
    N, K = tree.nodes, tree.links
    bs = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    sterk = bs.inputs["Emission Strength"].default_value
    tc = next(n for n in N if n.type == "TEX_COORD")
    rek = N.new("ShaderNodeMapping")                    # lens: x is de as, y en z het vlak; de hete kern iets uit het midden
    rek.inputs["Scale"].default_value = (0.0, 1.0, 1.0)
    rek.inputs["Location"].default_value = (0.0, 0.0007, -0.0005)
    K.new(tc.outputs["Object"], rek.inputs["Vector"])
    dist = N.new("ShaderNodeVectorMath")
    dist.name, dist.operation = "20_gloei", "LENGTH"
    K.new(rek.outputs["Vector"], dist.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    for k, v in (("From Min", r * 0.08), ("From Max", r * 0.62), ("To Min", sterk * KERN), ("To Max", sterk * 0.13)):
        next(i for i in mr.inputs if i.name == k and i.enabled).default_value = v
    K.new(dist.outputs["Value"], mr.inputs["Value"])
    K.new(next(o for o in mr.outputs if o.enabled), bs.inputs["Emission Strength"])
    kl = N.new("ShaderNodeValToRGB")
    kl.color_ramp.elements[0].position, kl.color_ramp.elements[0].color = 0.08, (1.0, 0.60, 0.12, 1)     # lead, v6: een hete, gele kern zoals op de sheet
    kl.color_ramp.elements[1].position, kl.color_ramp.elements[1].color = 0.60, (1.0, 0.27, 0.0, 1)
    schaal = N.new("ShaderNodeMath")
    schaal.operation = "DIVIDE"
    schaal.inputs[1].default_value = r
    K.new(dist.outputs["Value"], schaal.inputs[0])
    K.new(schaal.outputs[0], kl.inputs["Fac"])
    K.new(kl.outputs["Color"], bs.inputs["Emission Color"])
    for lk in list(bs.inputs["Base Color"].links):      # het oppervlak zelf donkerder: glas voor een lampje, geen verf
        K.remove(lk)
    bs.inputs["Base Color"].default_value = (0.06, 0.015, 0.002, 1)
    # dof, vuil glas: een glanzende lens spiegelde de lampen van de studio en las daardoor als een bleke roze knop
    for naam, waarde in (("Roughness", 0.62), ("Specular IOR Level", 0.15)):
        for lk in list(bs.inputs[naam].links):
            K.remove(lk)
        bs.inputs[naam].default_value = waarde


# ---------------------------------------------------------------- de bundel: buis A, B en C
def staaf(b, naam, x0, x1, r, as_yz, mat, deuken=(), groeven=(), na=64, ruw=0.00016, zaad=0.0, stap=0.0010, plat=()):
    """Buis langs X met een oneffen wand. deuken: (x, hoek, diepte, breedte). Kopse kanten dicht.
    plat: (x, hoek, diepte, lengte): een klap die de wand platslaat, zodat de omtrek van opzij inzakt."""
    o = Vector((0, as_yz[0], as_yz[1]))
    nx = int((x1 - x0) / stap)
    rijen = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        rij = []
        for j in range(na):
            g = 360.0 * j / na
            rr = r - ruw * abs(noise.noise(Vector((x * 95 + zaad, math.cos(R(g)) * 1.6, math.sin(R(g)) * 1.6))))
            for dx, dg, diep, br in deuken:
                da = (g - dg + 180) % 360 - 180
                rr -= diep * math.exp(-(((x - dx) / br) ** 2 + (R(da) * r / br) ** 2))
            for dx, dg, diep, lang in plat:
                u, da = abs(x - dx + 0.0015) / (lang / 2), R((g - dg + 180) % 360 - 180)
                grens = r - diep * max(0.0, 1 - u ** 3)
                if u < 1 and math.cos(da) * rr > grens:
                    rr = grens / math.cos(da)
            for gx in groeven:
                rr -= 0.0005 * max(0.0, 1 - abs(x - gx) / 0.0009)
            rij.append(o + b.kit.polar(x, rr, g))
        rijen.append(rij)
    return b.raster(naam, rijen, mat)


def knik_uit(x, x0=0.150, zacht=0.0008):
    u = (x - x0) / zacht
    return math.tan(R(3)) * zacht * (u if u > 30 else math.log1p(math.exp(u)))


def opgelaste_lap(b, B, oB, staal, lassen, zwaar):
    """Gebogen lap op buis B, buiten-achter."""
    P, r = B["lap"], B["r"]
    x0, x1 = P["x"]
    hh, dik, hart = math.degrees(P["breed_langs_de_omtrek"] / 2 / r), P["dik"], 135.0
    scheef = 5.0                            # graden verloop over de lengte: met het oog uitgelijnd

    def op(u, w, rr):                       # u 0..1 langs X, w -1..1 om de buis; een hoek is afgeknipt
        kort = 1 - 0.45 * max(0.0, (u - 0.80) / 0.20) if w > 0 else 1 - 0.18 * max(0.0, (0.12 - u) / 0.12)
        ruw = 1 + 0.05 * noise.noise(Vector((u * 6, w * 2, 3.0)))
        return oB + b.kit.polar(x0 + (x1 - x0) * u, rr, hart + scheef * (u - 0.5) + w * hh * kort * ruw)
    W = [i / 8 - 1 for i in range(17)]
    rijen = []
    for i in range(25):
        u = i / 24
        bol = 0.0003 * noise.noise(Vector((u * 4, 1.0, 8.0)))
        rijen.append([op(u, w, r + dik + bol) for w in W] + [op(u, w, r - 0.0004) for w in reversed(W)])
    b.klaar(b.raster("lap", rijen, staal), "bovenarm_buis_B_lap", bev=0.0004)
    rand = [(i / 20, 1.0) for i in range(21)] + [(1.0, 1 - i / 10) for i in range(1, 21)] + [(1 - i / 20, -1.0) for i in range(1, 21)] + [(0.0, -1 + i / 10) for i in range(1, 21)]
    punten = [op(u, w * 1.03, r + 0.0003) for u, w in rand]
    lang = sum((q - p).length for p, q in zip(punten, punten[1:]))

    def baan(u):
        f = u * (len(punten) - 1)
        i = min(int(f), len(punten) - 2)
        return punten[i].lerp(punten[i + 1], f - i)
    lassen.append(b.las(baan, lang, 0.00065, zwaar))


def buizen(b, it, polar, staal, zwaar, grijs, messing):
    A, B, C = it["buis_A"], it["buis_B"], it["buis_C"]
    oA, oB, oC = (Vector((0, *t["as_yz"])) for t in (A, B, C))
    xk, xb = it["binnenplaat"]["x"][1], 0.226     # ondervlak van de binnenplaat, bovenvlak van het brugblok
    x0, x1 = A["x"]
    lassen, schroeven = [], []

    def huls(o, prof, mat, seg=64):
        return b.draai("huls", prof, mat, o, seg=seg, closed=True)

    # ---- A: de dikste, grijs staal met lasnaad
    r = A["r"]
    b.klaar(staaf(b, "A", x0, x1, r, A["as_yz"], grijs, [(0.121, 195, 0.0007, 0.005), (0.1365, 262, 0.0006, 0.0035), (0.214, 205, 0.0008, 0.005)],
                  na=96, zaad=1.0, plat=[(A["deuk"]["x"], 180, A["deuk"]["diep"], A["deuk"]["lang"])]), "bovenarm_buis_A")
    h0, h1 = A["huls"]["x"]
    rh = A["huls"]["r"]
    prof = [(h0, r - 0.0004), (h0, rh - 0.0004), (h0 + 0.0004, rh), (h0 + 0.0042, rh), (h0 + 0.0047, rh - 0.0008), (h1 - 0.0061, rh - 0.0008), (h1 - 0.0056, rh), (h1 - 0.0004, rh), (h1, rh - 0.0004), (h1, r - 0.0004)]
    b.klaar(huls(oA, prof, staal), "bovenarm_huls_A")
    for x, g in ((h0 + 0.0022, 198), (h1 - 0.0030, 206)):
        schroeven += b.sleuf(oA + polar(x, rh - 0.0002, g), polar(0, 1, g), 0.0016, 0.0009, zwaar)
    lassen.append(b.las(lambda u: oA + polar(xk + 0.0002, r + 0.0001, 360 * u), math.tau * r, 0.0013, zwaar))
    for a, c in ((h1 + 0.0010, 0.1420), (0.1475, 0.1945)):          # de lasnaad, met een onderbreking
        lassen.append(b.las(lambda u, a=a, c=c: oA + polar(a + (c - a) * u, r - 0.0004, 222 + 3 * math.sin(u * 8)), c - a, 0.0008, zwaar))
    lassen.append(b.las(lambda u: oA + polar(xb - 0.0003, r + 0.0002, 312 + 276 * u), 0.76 * math.tau * r, 0.0012, zwaar))
    # reparatie: ijzerdraad om buis A
    w = 0.00062
    N = 5 * 40 + 13
    P = [oA + polar(0.1838 + 0.0070 * i / N + 0.0009 * math.sin(i * 0.037), r + w * 0.7 + 0.00025 * math.sin(i * 0.021), 9 * i) for i in range(N + 1)]
    draad = [b.slang("draad", P, w, zwaar, 8)]
    s0 = oA + polar(0.1914, r + w, 176)
    P = [s0 + Vector((0.00042 * math.cos(t * 2.2) + 0.0011 * t / 3, 0.00042 * math.sin(t * 2.2), -0.0007 * t)) for t in [k * 0.12 for k in range(56)]]
    draad.append(b.slang("draad", P, w * 0.8, zwaar, 8))
    b.klaar(draad, "bovenarm_ijzerdraad")

    # ---- B: roestig, met een messing huls
    r = B["r"]
    b.klaar(staaf(b, "B", x0, x1, r, B["as_yz"], zwaar, [(0.112, 60, 0.0009, 0.005), (0.176, 100, 0.0010, 0.006), (0.121, 215, 0.0007, 0.004)], na=56, ruw=0.00038, zaad=7.0), "bovenarm_buis_B")
    h0, h1 = B["messing_huls"]["x"]
    rh = B["messing_huls"]["r"]
    prof = [(h0, r - 0.0006), (h0, rh - 0.0004), (h0 + 0.0004, rh), (h0 + 0.0050, rh), (h0 + 0.0055, rh - 0.0008)]
    for x in (0.0115, 0.0135, 0.0155):
        prof += [(h0 + x, rh - 0.0008), (h0 + x + 0.0003, rh - 0.0013), (h0 + x + 0.0009, rh - 0.0013), (h0 + x + 0.0012, rh - 0.0008)]
    prof += [(h1 - 0.0075, rh - 0.0008), (h1 - 0.0070, rh), (h1 - 0.0004, rh), (h1, rh - 0.0004), (h1, r - 0.0006)]
    b.klaar(huls(oB, prof, messing), "bovenarm_messing_huls")
    for x, g in ((h0 + 0.0027, 95), (h1 - 0.0036, 118), (h1 - 0.0036, 20)):
        schroeven += b.sleuf(oB + polar(x, rh - 0.0002, g), polar(0, 1, g), 0.0015, 0.0009, zwaar)
    o = []
    lassen.append(b.las(lambda u: oB + polar(xk + 0.0001, r, 360 * u), math.tau * r, 0.0012, zwaar))
    opgelaste_lap(b, B, oB, staal, lassen, zwaar)
    # slangklem met schroef, bij band 1
    xs = 0.1815
    o.append(huls(oB, [(xs - 0.0028, r - 0.0004), (xs - 0.0028, r + 0.0005), (xs - 0.0022, r + 0.0008), (xs + 0.0022, r + 0.0008), (xs + 0.0028, r + 0.0005), (xs + 0.0028, r - 0.0004)], grijs, 48))
    d = polar(0, 1, 82)
    dw = d.cross(X_AS)
    m = oB + Vector((xs, 0, 0)) + d * (r + 0.0018)
    o.append(b.draai("huisje", [(-0.0036, 0), (-0.0036, 0.0021), (0.0036, 0.0021), (0.0036, 0)], grijs, m, dw, 16))
    o += b.sleuf(m + dw * 0.0036, dw, 0.0024, 0.0014, zwaar)
    b.klaar(o, "bovenarm_buis_B_klemmen")
    lassen.append(b.las(lambda u: oB + polar(xb - 0.0003, r + 0.0002, 360 * u), math.tau * r, 0.0012, zwaar))

    # ---- C: cilinder, wartel, dunnere stang
    r, r2, xs = C["r"], C["r_na_de_stap"], C["stap_op_x"]
    b.klaar(staaf(b, "C", x0, xs, r, C["as_yz"], staal, [(0.093, 330, 0.0008, 0.005), (0.127, 270, 0.0007, 0.004)], groeven=(0.0755, 0.0775, 0.1385), na=48, zaad=11.0), "bovenarm_buis_C")
    b.klaar(staaf(b, "C2", xs - 0.004, x1, r2, C["as_yz"], grijs, [(0.186, 300, 0.0004, 0.004)], na=36, ruw=0.00010, zaad=13.0), "bovenarm_stang_C")
    w0, w1 = C["messing_wartel"]["x"]
    rw = C["messing_wartel"]["r"]
    o = [b.draai("wartel", [(w0, r - 0.0004), (w0, rw * 0.93), (w0 + 0.0008, rw), (w0 + 0.0066, rw), (w0 + 0.0072, rw * 0.92), (w0 + 0.0072, r2)], messing, oC, seg=6, closed=True, rol=0.3),
         b.draai("wartel", [(w0 + 0.0068, r2 - 0.0002), (w0 + 0.0068, 0.0092), (w1 - 0.0008, 0.0090), (w1, 0.0080), (w1, r2 - 0.0002)], messing, oC, seg=40, closed=True)]
    b.klaar(o, "bovenarm_wartel")
    lassen.append(b.las(lambda u: oC + polar(xk + 0.0001, r + 0.0001, 360 * u), math.tau * r, 0.0012, zwaar))
    lassen.append(b.las(lambda u: oC + polar(xb - 0.0002, r2 + 0.0004, 360 * u), math.tau * r2, 0.0010, zwaar))
    b.klaar(lassen, "bovenarm_buislassen")
    b.klaar(schroeven, "bovenarm_hulsschroeven")


# ---------------------------------------------------------------- vork, pen, naafschijf
def vork(b, it, staal, zwaar, grijs):
    V, P, S, M = it["vork"], it["pen"], it["naafschijf"], it["penmoer"]
    px = P["door"][0]
    br = V["brug"]
    kit = b.kit
    # het blok zit tussen de platen: de platen lopen door tot het bovenvlak en zijn erop gebout
    z_blok = 0.0238
    blok = kit.box("blok", (br["x"][1] - br["x"][0], br["y"][1] - br["y"][0], 2 * z_blok), b.c, staal,
                   loc=(sum(br["x"]) / 2, sum(br["y"]) / 2, 0))
    b.klaar(blok, "bovenarm_brugblok", bev=0.0011)
    y0, y1 = V["platen"]["y"]
    r = 0.022
    a_v = math.degrees(math.asin(-y0 / r))
    om = [(br["x"][0] + 0.0002, y0)] + [(br["x"][0] + 0.0002 + (px + r * math.cos(R(a_v)) - br["x"][0]) * f, y0) for f in (0.33, 0.66)]
    om += [(px + r * math.cos(R(a)), r * math.sin(R(a))) for a in [-a_v + (90 + a_v) * i / 28 for i in range(29)]]
    om += [(br["x"][0] + 0.0050, y1), (br["x"][0] + 0.0002, y1 - 0.0048)]
    for (z0, z1), nm in zip(V["platen"]["z"], ("binnen", "buiten")):
        rijen = [[Vector((x, y, z)) for x, y in om] for z in (z0, z1)]
        b.klaar(b.raster("plaat", rijen, staal), f"bovenarm_vorkplaat_{nm}", bev=0.0010)
    o, lassen = [], []
    for t in (1, -1):
        for y, s in ((-0.0080, 0), (0.0040, 1), (0.0150, 0)):
            if t > 0 and y > 0.01:          # hier staat bus C
                continue
            pos = Vector((0.2325 + (0.0004 if s else 0), y, t * 0.0315))
            if s and t < 0:
                o += b.sleuf(pos, (0, 0, t), 0.0026, 0.0018, grijs)
            elif s:
                o.append(b.niet(pos, (0, 0, t), 0.0024, 0.0018, zwaar))
            else:
                o += b.zeskant(pos, (0, 0, t), 0.0034, 0.0026, zwaar if y > 0 else grijs, ring=0.0040, mat_ring=staal)
        lassen.append(b.las(lambda u, t=t: (0.2257, -0.010 + 0.028 * u, t * 0.0237), 0.028, 0.0011, zwaar))
        lassen.append(b.las(lambda u, t=t: (0.2275 + 0.011 * u, 0.0221, t * 0.0237), 0.011, 0.0010, zwaar))
    b.klaar(o, "bovenarm_vorkbouten")
    c = Vector((0.233, 0.018, 0.030))       # bus C voor de slang, op de binnenkant van het brugblok
    n = Vector((0.010, 0.010, 0.022)).normalized()
    b.klaar([b.bus(c, n, 0.0054, 0.008, 0.0046, grijs, voet=0.0010), b.draai("voet", [(-0.003, 0), (-0.003, 0.0066), (0.0010, 0.0066), (0.0022, 0.0056), (0.0022, 0.0047), (0.0010, 0)], staal, c, n, 32)], "bovenarm_bus_C")
    b.klaar(lassen, "bovenarm_vorklassen")

    # herstelplaat op het achtervlak van het brugblok, scheef opgelast
    H = V["herstelplaat"]
    hx, hz, sh = 0.005, 0.015, R(H["scheef"])
    c, uX, uZ = Vector((0.2330, br["y"][1] - 0.0002, -0.002)), Vector((math.cos(sh), 0, math.sin(sh))), Vector((-math.sin(sh), 0, math.cos(sh)))
    om = [(-hx, -hz), (0.3 * hx, -hz), (hx, -0.86 * hz), (hx, 0.1 * hz), (0.96 * hx, 0.55 * hz), (hx, hz), (-0.6 * hx, hz), (-hx, 0.9 * hz), (-0.95 * hx, -0.3 * hz)]
    plaat = b.raster("herstel", [[c + uX * u + uZ * w + Vector((0, y, 0)) for u, w in om] for y in (0, H["dik"] + 0.0002)], zwaar)
    b.klaar(plaat, "bovenarm_herstelplaat", bev=0.0004)
    P_ = [Vector((u, w)) for u, w in om] + [Vector(om[0])]
    cum = [0.0]
    for p0, p1 in zip(P_, P_[1:]):
        cum.append(cum[-1] + (p1 - p0).length)

    def omtrek(u):
        s = u * cum[-1]
        i = next(i for i in range(len(cum) - 1) if s <= cum[i + 1] + 1e-6)
        q = P_[i].lerp(P_[i + 1], (s - cum[i]) / (cum[i + 1] - cum[i]))
        return c + uX * q.x + uZ * q.y + Vector((0, 0.0004, 0))
    b.klaar([b.las(omtrek, cum[-1], 0.0010, zwaar)], "bovenarm_herstelplaatlas")

    # verstevigingsplaat onder de moer, met vier nagels, en een smeernippel op de achterkant van de buitenplaat
    o = [b.draai("vp", [(-0.0003, 0.006), (-0.0003, 0.0205), (0.0008, 0.0205), (0.0012, 0.0201), (0.0012, 0.006)], staal, (px, 0, 0.0315), (0, 0, 1), 64, closed=True)]
    for g in (38, 128, 222, 311):
        o.append(b.niet((px + 0.0172 * math.cos(R(g)), 0.0172 * math.sin(R(g)), 0.0326), (0, 0, 1), 0.0017, 0.0013, zwaar))
    o += b.zeskant((0.262, y1 - 0.0002, -0.0275), (0, 1, 0), 0.0028, 0.0022, grijs)
    o.append(b.draai("nip", [(0, 0), (0, 0.0012), (0.0032, 0.0012), (0.0036, 0.0016), (0.0046, 0.0016), (0.0052, 0.0009), (0.0052, 0)], b.mat("messing_dof"), (0.262, y1 + 0.0010, -0.0275), (0, 1, 0), 16))
    b.klaar(o, "bovenarm_vork_versteviging")

    # pen: van binnen (Z +) naar buiten (Z -)
    zb, zi = P["z"]
    rp = P["r"]
    prof = [(-zi, 0), (-zi, rp - 0.0010), (-zi + 0.0010, rp), (-zb - 0.0008, rp), (-zb, rp - 0.0010), (-zb, 0.0026), (-zb - 0.0014, 0.0020), (-zb - 0.0014, 0)]
    b.klaar(b.draai("pen", prof, grijs, (px, 0, 0), (0, 0, -1), 64), "bovenarm_pen")

    d1, d0 = -S["z"][0], -S["z"][1]         # 0.044 en 0.0315
    rs = S["r"]
    rg = S["ringen"]
    hb, hh = rg["breed"] / 2, rg["hoog"]

    def richel(rr):
        return [(d1, rr + hb + 0.0002), (d1 + hh * 0.7, rr + hb), (d1 + hh, rr + hb - 0.0003), (d1 + hh, rr - hb + 0.0003), (d1 + hh * 0.7, rr - hb), (d1, rr - hb - 0.0002)]
    prof = [(d0 - 0.0002, 0.006), (d0 - 0.0002, rs - 0.0008), (d0 + 0.0008, rs), (d0 + 0.0046, rs), (d0 + 0.0051, rs - 0.0010), (d0 + 0.0063, rs - 0.0010), (d0 + 0.0068, rs), (d1 - 0.0024, rs), (d1 - 0.0006, rs - 0.0018),
            (d1, rs - 0.0026)]
    prof += richel(rg["op_r"][2]) + richel(rg["op_r"][1])
    prof += [(d1 - 0.0008, rg["op_r"][1] - hb - 0.0007), (d1 - 0.0008, rg["op_r"][0] + hb + 0.0007)]
    prof += richel(rg["op_r"][0]) + [(d1, 0.0078), (d1 + 0.0006, 0.0074), (d1 + 0.0006, 0.006)]
    b.klaar(b.draai("naaf", prof, staal, (px, 0, 0), (0, 0, -1), 96, closed=True), "bovenarm_naafschijf")
    td = S["tanden"]
    krans = tandkrans(b, "krans", td["count"], td["r_tand"], td["r_voet"] - 0.0002, 0.0225, -td["z"][1], -td["z"][0] - 0.0003, staal, (px, 0, 0), (0, 0, -1), slijt=0.0005)
    b.klaar(krans, "bovenarm_naaftanden", bev=0.0003)
    bt = S["boutjes"]
    o = []
    for i in range(bt["count"]):
        t = R(60 * i + 14)
        pos = Vector((px + bt["op_r"] * math.cos(t), bt["op_r"] * math.sin(t), -d1))
        if i == 2:                          # vervangen door een te grote zeskantbout
            o += b.zeskant(pos, (0, 0, -1), 0.0035, 0.003, grijs)
        elif i in (1, 4):
            o += b.sleuf(pos, (0, 0, -1), bt["kop_r"], bt["kop_hoog"] + 0.0002, grijs)
        else:
            o += b.zeskant(pos, (0, 0, -1), bt["kop_r"], bt["kop_hoog"], zwaar)
    b.klaar(o, "bovenarm_naafboutjes")
    m0, m1 = M["z"]
    o = [b.draai("ring", [(m0 + 0.0008, 0.006), (m0 + 0.0008, 0.0140), (m0 + 0.0021, 0.0140), (m0 + 0.0025, 0.0136), (m0 + 0.0025, 0.006)], grijs, (px, 0, 0), (0, 0, 1), 48, closed=True)]
    h = m1 - m0
    o.append(b.draai("moer", [(0.0022, 0.006), (0.0022, M["r"] * 0.9), (0.0032, M["r"]), (h - 0.0016, M["r"]), (h - 0.0004, M["r"] * 0.88), (h - 0.0004, 0.006)], staal, (px, 0, m0), (0, 0, 1), 6, closed=True, rol=0.2))
    b.klaar(o, "bovenarm_penmoer")


# ---------------------------------------------------------------- nameten
def meet(b):
    """Omtrek, buigkant en lucht. MEET=1 (met deel 10 erbij) meet ook de kast tegen de kogel en de romp over het schouderraster."""
    import os
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    leeg, V = [], {}
    F = {}
    for ob in b.alle:
        me = ob.evaluated_get(dg).to_mesh()
        nm = ob.name.replace("bovenarm_", "")
        if any(m is None for m in ob.data.materials) or {p.material_index for p in me.polygons} != set(range(len(ob.data.materials))):
            leeg.append(nm)
        V[nm] = [ob.matrix_basis @ v.co for v in me.vertices]
        F[nm] = [tuple(p.vertices) for p in me.polygons]
        ob.evaluated_get(dg).to_mesh_clear()
    print(f"[part] 20: materiaalslots leeg of ongebruikt: {', '.join(leeg) or 'geen'}")
    kast = [n for n in V if n.startswith(("kast_", "lampplaat", "plaatstrip", "plaat_", "plaatlassen", "blind", "lamp_", "mechaniek", "plaatstrook", "bus_A"))and n != "bus_A_eind"]
    for groep, namen in (("kast", [n for n in kast if n.startswith("kast_")]), ("mechaniek", [n for n in kast if n.startswith("mechaniek")]), ("basisraam", [n for n in V if n.startswith("basisraam")]),
                         ("band 1 (strip)", ["band_1_lang", "band_1_kort"])):
        P = [p for n in namen for p in V[n]]
        r = min((p.length, n) for n in namen for p in V[n])
        print(f"[part] 20: {groep}: X {min(p.x for p in P):.4f} {max(p.x for p in P):.4f}, Y {min(p.y for p in P):.4f} {max(p.y for p in P):.4f}, Z {min(p.z for p in P):.4f} {max(p.z for p in P):.4f}; dichtst bij het gewricht {r[0]:.4f} ({r[1]})")
    lucht = min((min((p.length - 0.034) for p in V[n]), n) for n in kast)
    print(f"[part] 20: kast tot kogel (bol r 0.034): {lucht[0] * 1000:.2f} mm ({lucht[1]})")
    for nm in V:
        m = min((p.y + 0.52 * abs(0.2777 - p.x), p.x, p.y) for p in V[nm])
        if m[0] < 0.006 and "naaf" not in nm and nm not in ("pen", "penmoer"):
            print(f"[part] 20: {nm}: marge tot de buigkantregel {m[0] * 1000:.1f} mm bij X {m[1]:.4f} Y {m[2]:.4f}")
    for nm in V:
        if "band_1" in nm or "koper" in nm:
            q = min(V[nm], key=lambda p: p.y)
            print(f"[part] 20: {nm}: voorste punt Y {q.y:.4f} bij X {q.x:.4f} Z {q.z:.4f}")
    P = [p for n in V for p in V[n] if abs(p.x - 0.150) < 0.002]
    print(f"[part] 20: bundel op X 0.150: Y {min(p.y for p in P):.4f} tot {max(p.y for p in P):.4f} (zij {1000 * (max(p.y for p in P) - min(p.y for p in P)):.1f} mm), Z {min(p.z for p in P):.4f} tot {max(p.z for p in P):.4f} (voor {1000 * (max(p.z for p in P) - min(p.z for p in P)):.1f} mm)")
    c10 = bpy.data.collections.get("10_schouderbasis")
    if not os.environ.get("MEET") or not c10:
        return
    VV, FF, wie = [], [], []
    for ob in c10.all_objects:
        if ob.type != "MESH":
            continue
        me = ob.evaluated_get(dg).to_mesh()
        n0 = len(VV)
        VV += [ob.matrix_basis @ v.co for v in me.vertices]
        for p in me.polygons:
            FF.append(tuple(n0 + i for i in p.vertices))
            wie.append(ob.name)
        ob.evaluated_get(dg).to_mesh_clear()
    boom = {"kogel": None, "romp": None}
    for g in boom:
        ids = [i for i, w in enumerate(wie) if ("kogel" in w) == (g == "kogel")]
        boom[g] = (BVHTree.FromPolygons(VV, [FF[i] for i in ids]), [wie[i] for i in ids])
    best = {g: [] for g in boom}
    pts = [(p, n) for n in V for p in V[n] if p.x < 0.105 and n != "kogelpan"]
    for zw in (0, 30, 60):
        for f in range(0, 360, 30) if zw else (0,):
            as_ = Vector((0, math.sin(R(f)), math.cos(R(f))))
            for rol in (-60, 0, 60):
                M = Matrix.Rotation(R(zw), 3, as_) @ Matrix.Rotation(R(rol), 3, "X")
                for g, (t, w) in boom.items():
                    m = (0.03, "", "")
                    for p, n in pts:
                        h = t.find_nearest(M @ p, m[0])
                        if h[0] is not None and h[3] < m[0]:
                            m = (h[3], n, w[h[2]])
                    best[g].append((*m, zw, f, rol))
    for g in best:
        for d, n, w, zw, f, rol in sorted(best[g])[:3]:
            print(f"[part] 20: schouderraster, bovenarm tot {g}: {d * 1000:.2f} mm, {n} x {w} (zwaai {zw}, richting {f}, draai {rol})")
