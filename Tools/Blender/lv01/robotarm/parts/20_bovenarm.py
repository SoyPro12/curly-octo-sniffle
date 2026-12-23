"""20_bovenarm: kogelpan, kraag, open kooi met lampje, buizen, klem 1, elleboogvork met naafschijf. Bot: upperarm_r.

Elk getal komt uit parts.json ('20_bovenarm'). De vormen worden hier als mesh in de bouwruimte gemaakt; kleine
herhaalde dingen (klinknagels, bouten, lasnaden) zijn per groep samengevoegd.
"""
import math
import random

import armkit
import bpy
from mathutils import Matrix, Vector, noise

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
}


def roestmat(kit, sleutel, roest, donker, fel, kras):
    naam = "20_" + sleutel
    m = bpy.data.materials.get(naam)
    if m:
        return m
    L0 = kit.LIBRARY[sleutel]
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
    af.inputs[1].default_value = Vector(lp["richting"]).normalized() * 0.071
    val = bereik(af.outputs["Value"], 0.040, 0.008)
    val = reken("MULTIPLY", val, val)
    K.new(meng(1.0, meng(0.35, kleur, (0.35, 0.22, 0.14, 1)), (1.0, 0.32, 0.04, 1), "MULTIPLY"), bs.inputs["Emission Color"])
    val = reken("MULTIPLY", val, bereik(ao.outputs["AO"], 0.15, 0.9, 0.35, 1.0))
    K.new(bereik(val, 0.0, 1.0, 0.0, 0.65), bs.inputs["Emission Strength"])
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
    staal, zwaar, grijs, messing = (b.mat(k) for k in ("roest_staal", "roest_zwaar", "staal_grijs", "messing_dof"))
    X = Vector((1, 0, 0))

    pan_en_kraag(b, it, polar, staal, zwaar, grijs)
    kooi(b, it, polar, staal, zwaar, grijs)
    lamp(b, it, staal, zwaar, messing)
    buizen(b, it, polar, staal, zwaar, grijs, messing)
    klem(b, it, staal, zwaar, grijs)
    vork(b, it, staal, zwaar, grijs)

    armkit.tag(b.alle, "upperarm_r")
    kit.adopt(b.alle)
    meet(b)
    kit.report(ctx.part)


# ---------------------------------------------------------------- pan en kraag
def pan_en_kraag(b, it, polar, staal, zwaar, grijs):
    p, k = it["kogelpan"], it["kraag"]
    x0, x1 = p["x"]
    rb, ru = 0.0345, p["r_uit"]
    hoek = math.acos(x0 / rb)
    prof = [(rb * math.cos(hoek * i / 14), rb * math.sin(hoek * i / 14)) for i in range(15)]
    prof += [(x0, ru - 0.0014), (x0 + 0.0010, ru - 0.0004), (x0 + 0.0045, ru - 0.0004), (x0 + 0.0051, ru - 0.0016), (x0 + 0.0065, ru - 0.0016),
             (x0 + 0.0071, ru), (x1 - 0.001, ru), (x1 + 0.0003, ru), (x1 + 0.0003, 0)]
    b.klaar(b.draai("pan", prof, grijs, seg=72), "bovenarm_kogelpan")

    a0, a1 = k["x"]
    ri, ro = k["r"]
    prof = [(a0, ri - 0.0003), (a0, 0.0352), (a0 + 0.0009, 0.0358), (a0 + 0.0009, ro - 0.0012), (a0 + 0.0018, ro), (a0 + 0.0036, ro), (a0 + 0.0041, ro - 0.0009),
            (a0 + 0.0050, ro - 0.0009), (a0 + 0.0055, ro), (a1 - 0.0012, ro), (a1, ro - 0.0012), (a1, 0.0400), (a1 - 0.0007, 0.0394), (a1 - 0.0007, 0.0308),
            (a1, 0.0302), (a1, ri - 0.0003)]
    n = 120
    rijen = []
    for i in range(n):                      # licht gedeukte buitenrand
        g = 360.0 * i / n
        rij = []
        for a, r in prof:
            if r > ro - 0.0013:
                r -= 0.0007 * max(0.0, noise.noise(Vector((math.cos(R(g)) * 2.6, math.sin(R(g)) * 2.6, a * 90))))
            rij.append(polar(a, r, g))
        rijen.append(rij)
    b.klaar(b.raster("kraag", rijen, staal, dicht=True), "bovenarm_kraag")

    bo = k["bouten"]
    o = []
    for i in range(bo["count"]):
        pos = polar(a1 - 0.0007, bo["op_r"], 22.5 + 45 * i)
        if i == 5:                          # één vervangen bout: sleufkop
            o += b.sleuf(pos, (1, 0, 0), bo["kop_r"], bo["kop_hoog"] + 0.0004, grijs)
        else:
            o += b.zeskant(pos, (1, 0.03 * b.rng.uniform(-1, 1), 0.03 * b.rng.uniform(-1, 1)), bo["kop_r"], bo["kop_hoog"] + 0.0004, zwaar, ring=0.0042, mat_ring=grijs)
    b.klaar(o, "bovenarm_kraagbouten")
    o = []
    for g, soort in ((22, 0), (68, 1), (146, 1), (180, 0), (214, 1), (262, 0), (318, 1)):       # stelschroefjes in de rand
        d = polar(0, 1, g)
        pos = polar(a0 + 0.0084, ro - 0.0003, g)
        o += b.sleuf(pos, d, 0.0020, 0.0012, grijs) if soort else [b.niet(pos, d, 0.0021, 0.0013, zwaar)]
    b.klaar(o, "bovenarm_kraagschroeven")
    e = it["bus_B_eind"]
    b.klaar(b.bus(e["op"], e["wijst_naar"], 0.004, 0.008, 0.0032, grijs, voet=0.0010), "bovenarm_bus_B_eind")


# ---------------------------------------------------------------- kooi
def kooi(b, it, polar, staal, zwaar, grijs):
    K = it["kooi"]
    st, ba, kr = K["stroken"], K["banden"], K["kroonplaat"]
    r_in, r_uit = K["r"]
    rm = (r_in + r_uit) / 2
    n = Vector(kr["richting"]).normalized()
    ex = (Vector((1, 0, 0)) - n * n.x).normalized()
    ey = n.cross(ex)
    if ey.y < 0:
        ey = -ey
    L = Vector(it["lamp"]["richting"]).normalized()

    def kroon(delta, psi):
        return n * math.cos(R(delta)) + (ex * math.cos(R(psi)) + ey * math.sin(R(psi))) * math.sin(R(delta))

    def poolhoek(u):
        return math.degrees(u.angle(n)), math.degrees(math.atan2(u.dot(ey), u.dot(ex)))

    def merid(alfa, phi):
        return polar(math.cos(R(alfa)), math.sin(R(alfa)), phi)

    d_eind = math.degrees((kr["r"] - 0.004) / rm)
    alfa0 = math.degrees(math.atan2(0.0274, 0.05))
    psi_eind = {90: 112, 126: 70, 162: 27, 198: -27, 234: -70, 270: -112}
    stijg = {90: 20, 126: 27, 162: 24, 198: 25, 234: 28, 270: 20}
    uit = {90: 32, 126: 24, 162: 16, 198: 16, 234: 24, 270: 32}
    breed = {90: 0.0118, 126: 0.0124, 162: 0.0119, 198: 0.0121, 234: 0.0116, 270: 0.0123}
    top = {90: 0.0596, 126: 0.0598, 162: 0.0594, 198: 0.0597, 234: 0.0595, 270: 0.0598}
    lijnen = {}
    stroken = []
    klinkers, lassen, bouten = [], [], []
    for phi in st["beginnen_op_de_kraag_bij_hoeken"]:
        A = merid(alfa0, phi)
        B = merid(alfa0 + stijg[phi], phi + (1.5 if phi == 126 else 0))
        D = kroon(d_eind, psi_eind[phi])
        C = kroon(d_eind + uit[phi], psi_eind[phi])
        U = [merid(12 + (alfa0 - 12) * i / 30, phi) for i in range(30)]
        for i in range(161):
            t = i / 160
            U.append((A * (1 - t) ** 3 + B * 3 * t * (1 - t) ** 2 + C * 3 * t * t * (1 - t) + D * t ** 3).normalized())
        T = [(U[min(i + 1, len(U) - 1)] - U[max(i - 1, 0)]).normalized() for i in range(len(U))]
        S = [U[i].cross(T[i]).normalized() for i in range(len(U))]
        lijnen[phi] = (U, S, T)

        def punt(i, w, r):
            a = w / rm
            return (U[i] * math.cos(a) + S[i] * math.sin(a)) * r
        hw, nr = breed[phi] / 2, 46
        W = [-hw, -hw * 0.5, 0, hw * 0.5, hw]
        kol = [(w, top[phi]) for w in W] + [(w, r_in) for w in reversed(W)]
        kolommen = []
        for w, r in kol:                    # elke kolom begint precies op het bovenvlak van de kraag
            ps = [punt(i, w, r) for i in range(len(U))]
            i0 = next(i for i in range(len(ps)) if ps[i].x < 0.0503)
            f = (ps[i0 - 1].x - 0.0503) / (ps[i0 - 1].x - ps[i0].x)
            ps = [ps[i0 - 1].lerp(ps[i0], f)] + ps[i0:]
            lens = [0.0]
            for q0, q1 in zip(ps, ps[1:]):
                lens.append(lens[-1] + (q1 - q0).length)
            uitk, j = [], 0
            for m in range(nr + 1):
                s = lens[-1] * m / nr
                while j < len(lens) - 2 and lens[j + 1] < s:
                    j += 1
                uitk.append(ps[j].lerp(ps[j + 1], (s - lens[j]) / max(lens[j + 1] - lens[j], 1e-9)))
            # gesmede randen: niet kaarsrecht
            for m in range(4, nr - 1):
                if abs(w) == hw:
                    uitk[m] = uitk[m] + S[min(len(U) - 1, 30 + int(160 * m / nr))] * 0.0007 * noise.noise(uitk[m] * 120 + Vector((phi, 0, 0)))
            kolommen.append(uitk)
        ob = b.raster(f"bovenarm_strook_{phi}", [[c[m] for c in kolommen] for m in range(nr + 1)], staal)

        def bij(delta):                     # index op de hartlijn waar de hoek tot de kroonas 'delta' is
            return min(range(30, len(U)), key=lambda i: abs(math.degrees(U[i].angle(n)) - delta))
        gaten = {126: [(43, 0, 0.0021)], 234: [(40.5, 0, 0.0017), (45, 0.0004, 0.0017)], 90: [(68, 0.0003, 0.0020)], 270: [(66, 0, 0.0015), (71.5, 0, 0.0015)],
                 162: [(43, 0, 0.0014)]}.get(phi, [])
        snij = []
        for delta, w, r in gaten:
            q = punt(bij(delta), w, 1).normalized()
            snij.append(b.draai("snij", [(0.050, 0), (0.050, r), (0.064, r), (0.064, 0)], None, (0, 0, 0), q, 20))
        if snij:
            cut = b.kit.join(snij, "snijder") if len(snij) > 1 else snij[0]
            m = ob.modifiers.new("gat", "BOOLEAN")
            m.operation, m.object, m.solver = "DIFFERENCE", cut, "EXACT"
            naam = ob.name
            ob.name = "tmp"
            ob = b.kit.join([ob], naam)
            bpy.data.objects.remove(cut)
            for pol in ob.data.polygons:
                pol.use_smooth = True
            ob.data.set_sharp_from_angle(angle=R(35))
        stroken.append(b.klaar(ob, bev=0.0008))

        # voet: las op de kraag, en een bout of klinknagel door de strook
        aa = R(phi)
        for r_as, kant in ((0.0336, 1), (0.0223, -1)):
            ha = hw / (r_as if kant > 0 else 0.024) * 0.97
            lassen.append(b.las(lambda u, r_as=r_as, ha=ha: polar(0.0499, r_as, math.degrees(aa + ha * (2 * u - 1))), 2 * hw, 0.0010, zwaar))
        iv = next(i for i in range(len(U)) if U[i].x * rm < 0.0455)
        if phi in (126, 270):
            bouten += b.zeskant(U[iv] * (top[phi] - 0.0001), U[iv], 0.0027, 0.0021, grijs, ring=0.0032, mat_ring=zwaar)
        elif phi == 162:
            for w in (-0.0031, 0.0030):
                klinkers.append(b.niet(punt(iv, w, top[phi]), U[iv], 0.0016, 0.0016, zwaar))
        elif phi == 198:
            bouten += b.sleuf(U[iv] * (top[phi] - 0.0001), U[iv], 0.0026, 0.0018, messing_of(b))
        else:
            klinkers.append(b.niet(U[iv] * top[phi], U[iv], 0.0023, 0.0021, zwaar))
        # klinknagel op de kroonplaat, behalve onder de lamp
        q = kroon(math.degrees(0.0128 / rm), psi_eind[phi])
        if (q * 0.06 - L * 0.06).length > 0.0178:
            klinkers.append(b.niet(q * 0.0602, q, 0.0017, 0.0017, zwaar))
    # reparatielas dwars over strook 198
    U, S, T = lijnen[198]
    i = min(range(30, len(U)), key=lambda i: abs(math.degrees(U[i].angle(n)) - 44))
    lassen.append(b.las(lambda u: (U[i] * math.cos((2 * u - 1) * 0.105) + S[i] * math.sin((2 * u - 1) * 0.105) + T[i] * 0.03 * (u - 0.5)).normalized() * 0.0595, 0.012, 0.0013, zwaar))

    # dwarsbanden: over de stroken gelegd, met een knik omhoog op elke kruising
    hoeken = st["beginnen_op_de_kraag_bij_hoeken"]
    for nb, delta in enumerate(ba["op_graden_van_de_kroonas"]):
        kruis = {}
        for phi in hoeken:
            U = lijnen[phi][0]
            j = min(range(30, len(U)), key=lambda i: abs(math.degrees(U[i].angle(n)) - delta))
            kruis[phi] = poolhoek(U[j])[1]
        lo, hi = min(kruis.values()), max(kruis.values())
        half = math.degrees(0.0052 / (rm * math.sin(R(delta))))
        lo, hi = lo - half, hi + half
        hb = math.degrees(ba["breed"] / 2 / rm)
        N = 130
        rijen = []
        for i in range(N + 1):
            psi = lo + (hi - lo) * i / N
            mm = min(abs(psi - v) for v in kruis.values()) * R(1) * rm * math.sin(R(delta))
            op = 0.0009 * glad((0.0088 - mm) / 0.0026)
            golf = 0.35 * noise.noise(Vector((psi * 0.05, nb * 7.0, 0)))
            W = [-hb, -hb * 0.4, hb * 0.4, hb]
            rijen.append([kroon(delta + golf + w, psi) * (ba["schil_r"][1] + op) for w in W] + [kroon(delta + golf + w, psi) * (ba["schil_r"][0] + op * 0.6) for w in reversed(W)])
        b.klaar(b.raster(f"bovenarm_band_{delta}", rijen, staal), bev=0.0007)
        for j, phi in enumerate(hoeken):
            q = kroon(delta, kruis[phi])
            if (q - L).length * 0.06 < 0.0185:      # naast de lampring blijven
                weg = (q - L * q.dot(L)).normalized()
                q = (L * math.cos(0.0186 / 0.06) + weg * math.sin(0.0186 / 0.06)).normalized()
            if (nb, phi) == (1, 234):
                bouten += b.zeskant(q * 0.0606, q, 0.0024, 0.0016, grijs)
            else:
                klinkers.append(b.niet(q * 0.0607, q, 0.0019 if nb else 0.0017, 0.0015, zwaar))

    b.klaar(kap(b, "kroon", n, kr["r"], kr["schil_r"][0], 0.0603, staal), "bovenarm_kroonplaat", bev=0.0008)
    q = kroon(4.5, 180)
    bouten += b.zeskant(q * 0.0600, q, 0.0036, 0.0021, grijs, ring=0.0046, mat_ring=zwaar)
    b.klaar(klinkers, "bovenarm_kooi_klinknagels")
    b.klaar(bouten, "bovenarm_kooi_bouten")
    b.klaar(lassen, "bovenarm_kooi_lassen")


def messing_of(b):
    return b.mat("messing_dof")


def kap(b, naam, as_, r, r0, r1, mat, seg=56):
    """Rond plaatje dat de bol volgt: schil r0..r1 om de oorsprong, straal r om as_."""
    rm = (r0 + r1) / 2
    ds = [r / rm * f for f in (0, 0.35, 0.7, 1.0)]
    prof = [(r1 * math.cos(d), r1 * math.sin(d)) for d in ds] + [(r0 * math.cos(d), r0 * math.sin(d)) for d in reversed(ds)]
    return b.draai(naam, prof, mat, (0, 0, 0), as_, seg)


# ---------------------------------------------------------------- lamp
def lamp(b, it, staal, zwaar, messing):
    La = it["lamp"]
    d = Vector(La["richting"]).normalized()
    rr, rl, top = La["ring_r"], La["lens_r"], La["lens_top_r"]
    b.klaar(kap(b, "plaatje", d, La["plaatje"]["r"] + 0.0004, La["plaatje"]["schil_r"][0], 0.0607, staal), "bovenarm_lamp_plaatje", bev=0.0005)
    voet = [(0.0562, rl - 0.0006), (0.0562, rr), (0.0600, rr), (0.0606, rr - 0.0006), (0.0606, rl + 0.0021), (0.0612, rl + 0.0016), (0.0640, rl + 0.0015),
            (0.0644, rl + 0.0021), (0.0656, rl + 0.0021), (0.0661, rl + 0.0015), (0.0672, rl + 0.0014), (0.0680, rl + 0.0008), (0.0680, rl + 0.0002), (0.0660, rl - 0.0006)]
    b.klaar(b.draai("ring", voet, messing, as_=d, seg=72, closed=True), "bovenarm_lamp_ring")
    e1 = d.orthogonal().normalized()
    e2 = d.cross(e1)
    o = []
    for i in range(8):
        t = R(45 * i + 11)
        pos = d * 0.0605 + (e1 * math.cos(t) + e2 * math.sin(t)) * (rr - 0.0017)
        o += b.sleuf(pos, d, 0.0013, 0.0010, zwaar) if i in (2, 5) else [b.niet(pos, d, 0.0012, 0.0010, zwaar, 12)]
    b.klaar(o, "bovenarm_lamp_nagels")
    h0 = 0.0668
    sag = top - h0
    Rb = (rl ** 2 + sag ** 2) / (2 * sag)
    amax = math.asin(rl / Rb)
    prof = [(top - Rb + Rb * math.cos(amax * i / 14), Rb * math.sin(amax * i / 14)) for i in range(15)] + [(h0 - 0.003, rl), (h0 - 0.003, 0)]
    m = b.kit.mat("lamp_oranje")
    gloei(m, d * top, rl)
    lens = b.klaar(b.draai("lens", prof, m, as_=d, seg=48), "bovenarm_lamp_lens", recht=False)
    lens["keep_material"] = True


def gloei(m, midden, r):
    """Zwak gloeiende lens: warm geel in het midden, dieporanje aan de rand. Op de volle sterkte van parts.json bleekt
    de lens weg tot zalmroze; het midden krijgt daarom 22 procent van die sterkte en de rand 9."""
    tree = m.node_tree
    if any(n.name == "20_gloei" for n in tree.nodes):
        return
    N, K = tree.nodes, tree.links
    bs = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    sterk = bs.inputs["Emission Strength"].default_value
    tc = next(n for n in N if n.type == "TEX_COORD")
    rek = N.new("ShaderNodeMapping")                    # lens: x is de as, y en z het vlak; de hete kern iets uit het midden
    rek.inputs["Scale"].default_value = (0.0, 1.0, 1.0)
    rek.inputs["Location"].default_value = (0.0, 0.0010, -0.0008)
    K.new(tc.outputs["Object"], rek.inputs["Vector"])
    dist = N.new("ShaderNodeVectorMath")
    dist.name, dist.operation = "20_gloei", "LENGTH"
    K.new(rek.outputs["Vector"], dist.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    for k, v in (("From Min", 0.0), ("From Max", r), ("To Min", sterk * 0.22), ("To Max", sterk * 0.09)):
        next(i for i in mr.inputs if i.name == k and i.enabled).default_value = v
    K.new(dist.outputs["Value"], mr.inputs["Value"])
    K.new(next(o for o in mr.outputs if o.enabled), bs.inputs["Emission Strength"])
    kl = N.new("ShaderNodeValToRGB")
    kl.color_ramp.elements[0].position, kl.color_ramp.elements[0].color = 0.10, (1.0, 0.44, 0.035, 1)
    kl.color_ramp.elements[1].position, kl.color_ramp.elements[1].color = 0.95, (0.95, 0.20, 0.010, 1)
    schaal = N.new("ShaderNodeMath")
    schaal.operation = "DIVIDE"
    schaal.inputs[1].default_value = r
    K.new(dist.outputs["Value"], schaal.inputs[0])
    K.new(schaal.outputs[0], kl.inputs["Fac"])
    K.new(kl.outputs["Color"], bs.inputs["Emission Color"])
    for lk in list(bs.inputs["Base Color"].links):      # het oppervlak zelf donkerder: glas voor een lampje, geen verf
        K.remove(lk)
    bs.inputs["Base Color"].default_value = (0.30, 0.075, 0.008, 1)


# ---------------------------------------------------------------- buizen en stangen
def buizen(b, it, polar, staal, zwaar, grijs, messing):
    H = it["hoofdbuis"]
    x0, x1 = H["x"]
    r = H["r"]
    deuken = [(0.121, 200, 0.0010, 0.007), (0.157, 262, 0.0011, 0.006), (0.183, 172, 0.0007, 0.005), (0.142, 305, 0.0008, 0.006), (0.113, 8, 0.0009, 0.007)]
    groef = [0.1115, 0.1605, 0.2105]
    nx, na = 230, 96
    rijen = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        rij = []
        for j in range(na):
            g = 360.0 * j / na
            rr = r - 0.00015 * abs(noise.noise(Vector((x * 90, math.cos(R(g)) * 1.5, math.sin(R(g)) * 1.5))))
            for dx, dg, diep, br in deuken:
                da = (g - dg + 180) % 360 - 180
                rr -= diep * math.exp(-(((x - dx) / br) ** 2 + (R(da) * r / br) ** 2))
            for gx in groef:
                rr -= 0.0005 * max(0.0, 1 - abs(x - gx) / 0.0009)
            rij.append(polar(x, rr, g))
        rijen.append(rij)
    b.klaar(b.raster("hoofdbuis", rijen, grijs), "bovenarm_hoofdbuis")

    # huls: twee brede randen, het midden iets dunner, met een splitlijn en twee klemschroeven
    h0, h1 = H["huls"]["x"]
    rh = H["huls"]["r"]
    prof = [(h0, r - 0.0004), (h0, rh - 0.0005), (h0 + 0.0005, rh), (h0 + 0.0050, rh), (h0 + 0.0056, rh - 0.0008), (h0 + 0.0125, rh - 0.0008), (h0 + 0.0130, rh - 0.0014), (h0 + 0.0140, rh - 0.0014),
            (h0 + 0.0145, rh - 0.0008), (h1 - 0.0111, rh - 0.0008), (h1 - 0.0105, rh), (h1 - 0.0005, rh), (h1, rh - 0.0005), (h1, r - 0.0004)]
    b.klaar(b.draai("huls", prof, messing, seg=96, closed=True), "bovenarm_huls")
    A = it["bus_A_eind"]
    b.klaar(b.bus(A["op"], A["wijst_naar"], 0.005, 0.008, 0.0037, grijs, voet=0.0009), "bovenarm_bus_A_eind")
    o = []
    for x, g in ((0.0785, 212), (0.0905, 212), (0.0785, 318), (0.0905, 318)):
        o += b.sleuf(polar(x, rh - 0.0010, g), polar(0, 1, g), 0.0018, 0.0012, zwaar)
    b.klaar(o, "bovenarm_hulsschroeven")

    lassen = [b.las(lambda u: polar(0.0625, r + 0.0004, 360 * u), math.tau * r, 0.0014, zwaar)]
    # lasnaad over de lengte van de buis, buiten-voor, met een onderbreking onder de huls en een slordig stuk
    for a, c, g in ((0.064, 0.0702, 222), (0.1048, 0.1965, 222)):
        lassen.append(b.las(lambda u, a=a, c=c, g=g: polar(a + (c - a) * u, r - 0.0003, g + 1.5 * math.sin(u * 9)), c - a, 0.0009, zwaar))
    # rond de buis op het brugblok; de voorkant (240 tot 300) blijft vrij
    lassen.append(b.las(lambda u: polar(0.2257, r + 0.0003, 306 + 288 * u), 0.8 * math.tau * r, 0.0014, zwaar))
    b.klaar(lassen, "bovenarm_buislassen")

    # opgeklonken lapje over een scheur, buiten
    x_a, x_b, g_a, g_b = 0.1165, 0.1475, 158, 208
    rijen = []
    for i in range(13):
        u = i / 12
        x = x_a + (x_b - x_a) * u
        lo, hi = g_a + 4 * math.sin(u * 5), g_b - 3 * u
        G = [lo + (hi - lo) * j / 10 for j in range(11)]
        rijen.append([polar(x + 0.0012 * (g - 183) / 25 * 0.7, r + 0.0010 + 0.0002 * noise.noise(Vector((x * 200, g * 0.1, 0))), g) for g in G] + [polar(x + 0.0012 * (g - 183) / 25 * 0.7, r - 0.0014, g) for g in reversed(G)])
    b.klaar(b.raster("lap", rijen, staal), "bovenarm_lapje", bev=0.0004)
    o = []
    for x, g in ((0.1197, 166), (0.1200, 199), (0.1320, 166.5), (0.1440, 165), (0.1443, 198)):
        o.append(b.niet(polar(x, r + 0.0008, g), polar(0, 1, g), 0.0013, 0.0010, zwaar, 12))
    o += b.sleuf(polar(0.1322, r + 0.0008, 201), polar(0, 1, 201), 0.0015, 0.0011, grijs)
    b.klaar(o, "bovenarm_lapnagels")

    # reparatie: ijzerdraad om de buis
    w = 0.00062
    N = 5 * 40 + 13
    P = [polar(0.1752 + 0.0080 * i / N + 0.0009 * math.sin(i * 0.037), r + w * 0.7 + 0.00025 * math.sin(i * 0.021), 9 * i) for i in range(N + 1)]
    draad = [b.slang("draad", P, w, zwaar, 8)]
    g_eind = 9 * N % 360
    st = polar(0.1838, r + w, 196)
    P = [st + Vector((0.00042 * math.cos(t * 2.2) + 0.0011 * t / 3, 0.00042 * math.sin(t * 2.2), -0.0009 * t)) for t in [k * 0.12 for k in range(60)]]
    draad.append(b.slang("draad", P, w * 0.8, zwaar, 8))
    b.klaar(draad, "bovenarm_ijzerdraad")

    # ---- twee zijstangen met messing hulzen
    Z = it["zijstangen"]
    sx0, sx1 = Z["x"]
    rz, rm_ = Z["r"], Z["messing_huls"]["r"]
    for as_ in Z["as_op"]:
        g, ra = as_["hoek"], as_["r"]
        o = polar(0, ra, g)
        m0, m1 = Z["messing_huls"][f"x_op_{g}"]
        prof = [(sx0 - 0.0005, 0), (sx0 - 0.0005, rz), (m0 - 0.013, rz), (m0 - 0.0125, rz - 0.0005), (m0 - 0.0115, rz - 0.0005), (m0 - 0.011, rz), (m1 + 0.007, rz), (m1 + 0.0075, rz - 0.0006),
                (m1 + 0.0088, rz - 0.0006), (m1 + 0.0093, rz), (sx1 - 0.0010, rz), (sx1, rz - 0.0010), (sx1, 0.0034), (sx1 - 0.0012, 0.0030), (sx1 - 0.0012, 0)]
        b.klaar(b.draai("stang", prof, grijs, o, seg=40), f"bovenarm_zijstang_{g}")
        dl = m1 - m0
        prof = [(m0, rz - 0.0004), (m0, rm_ - 0.0004), (m0 + 0.0004, rm_), (m0 + 0.0042, rm_), (m0 + 0.0047, rm_ - 0.0009)]
        if g == 45:
            prof += [(m0 + dl * 0.55, rm_ - 0.0009), (m0 + dl * 0.55 + 0.0004, rm_ - 0.0014), (m0 + dl * 0.55 + 0.0014, rm_ - 0.0014), (m0 + dl * 0.55 + 0.0018, rm_ - 0.0009)]
        else:
            for f in (0.40, 0.47, 0.54):
                prof += [(m0 + dl * f, rm_ - 0.0009), (m0 + dl * f + 0.0003, rm_ - 0.0004), (m0 + dl * f + 0.0011, rm_ - 0.0004), (m0 + dl * f + 0.0014, rm_ - 0.0009)]
        prof += [(m1 - 0.0065, rm_ - 0.0009), (m1 - 0.0060, rm_), (m1 - 0.0004, rm_), (m1, rm_ - 0.0004), (m1, rz - 0.0004)]
        b.klaar(b.draai("mh", prof, messing, o, seg=48, closed=True), f"bovenarm_messing_huls_{g}")
        kl = b.zeskant(o + Vector((sx0, 0, 0)), (1, 0, 0), 0.0096, 0.0052, staal, onder=0.0003)
        for gs in ((g + 62, g - 40) if g == 135 else (g + 35,)):       # borgschroeven in de huls, van de buis weg
            dd = polar(0, 1, gs)
            kl += b.sleuf(o + Vector((m1 - 0.0032, 0, 0)) + dd * (rm_ - 0.0003), dd, 0.0015, 0.0010, zwaar)
        kl.append(b.las(lambda u, o=o: o + polar(sx0 + 0.0052, rz + 0.0002, 360 * u), math.tau * rz, 0.0007, zwaar))
        b.klaar(kl, f"bovenarm_stangvoet_{g}")

    # ---- twee dunne stangen met spanner
    D = it["dunne_stangen"]
    dx0, dx1 = D["x"]
    rd, sp = D["r"], D["spanner"]
    for i, as_ in enumerate(D["as_op"]):
        g, ra = as_["hoek"], as_["r"]
        o, xm = polar(0, ra, g), sp["x_midden"][i]
        zij = polar(0, 1, g + 70)

        def baan(x, krom=(i == 1), o=o, zij=zij):
            u = (x - dx0) / (dx1 - dx0)
            uitw = 0.0017 * math.sin(math.pi * u) ** 2 * (1 if u < 0.62 else 1 - 0.35 * glad((u - 0.62) / 0.1)) if krom else 0.0
            return o + Vector((x, 0, 0)) + zij * uitw
        N = 150
        xs = [dx0 - 0.0005 + (dx1 + 0.0003 - dx0 + 0.0005) * k / N for k in range(N + 1)]

        def straal(k):
            x = xs[k]
            draadeind = abs(x - xm) < 0.021 or x < dx0 + 0.014
            return rd - (0.00035 if (draadeind and k % 2) else 0.0) - 0.0002 * abs(noise.noise(Vector((x * 260, i * 3.0, 0))))
        st = [b.slang("ds", [baan(x) for x in xs], straal, zwaar, 14)]
        c = baan(xm)
        ri = (baan(xm + 0.004) - baan(xm - 0.004)).normalized()
        hl, rs = sp["lang"] / 2, sp["r"]
        prof = [(-hl, 0), (-hl, rs * 0.74), (-hl + 0.0008, rs * 0.86), (-hl + 0.0036, rs * 0.86), (-hl + 0.0042, rs), (hl - 0.0042, rs), (hl - 0.0036, rs * 0.86), (hl - 0.0008, rs * 0.86), (hl, rs * 0.74), (hl, 0)]
        st.append(b.draai("sp", prof, staal, c, ri, 6 if i == 0 else 24, rol=0.4))
        for t in (-1, 1):
            st += b.zeskant(c + ri * (t * (hl + 0.0014)), ri * t, 0.0046, 0.0024, grijs, onder=0.0)
        st += b.zeskant(baan(dx0), (1, 0, 0), 0.0052, 0.0034, zwaar, onder=0.0003)
        st += b.zeskant(baan(dx1 - 0.0001), (-1, 0, 0), 0.0046, 0.0028, zwaar, onder=0.0)
        b.klaar(st, f"bovenarm_dunne_stang_{g}")


# ---------------------------------------------------------------- klem 1
def klem(b, it, staal, zwaar, grijs):
    K = it["klem_1"]
    x0, x1 = K["x"]
    cy, cz = K["middelpunt_yz"]
    ri, ro = K["r"]
    kan = ro - 0.0012
    prof = [(x0, ri), (x0, ro - 0.0007), (x0 + 0.0007, ro), (x0 + 0.0042, ro), (x0 + 0.0048, kan), (x1 - 0.0048, kan), (x1 - 0.0042, ro), (x1 - 0.0007, ro), (x1, ro - 0.0007), (x1, ri),
            (x1 - 0.004, ri - 0.0), (x0 + 0.004, ri - 0.0)]

    def p(x, r, g):
        return Vector((x, cy + r * math.sin(R(g)), cz + r * math.cos(R(g))))
    N = 120
    rijen = []
    for i in range(N + 1):
        rij = []
        for x, r in prof:
            s = math.degrees(math.asin(0.001 / r))
            g = 90 + s + (360 - 2 * s) * i / N
            if r > ri + 0.001:              # deuken alleen naar binnen
                r -= 0.0006 * max(0.0, noise.noise(Vector((math.cos(R(g)) * 2.2, math.sin(R(g)) * 2.2, x * 60 + 5))))
            rij.append(p(x, r, g))
        rijen.append(rij)
    b.klaar(b.raster("klem", rijen, staal), "bovenarm_klem_1")
    # de lip: twee oren
    L = K["lip"]
    zb, y1 = L["z"][1], L["tot_y"]
    for t in (1, -1):
        rijen = []
        for z in (0.00105, zb):
            hoek = 0.004
            om = [(x0 + 0.0003, 0.0385), (x1 - 0.0003, 0.0385)]
            om += [(x1 - 0.0003 - hoek + hoek * math.cos(R(a)), y1 - hoek + hoek * math.sin(R(a))) for a in range(0, 91, 15)]
            om += [(x0 + 0.0003 + hoek - hoek * math.sin(R(a)), y1 - hoek + hoek * math.cos(R(a))) for a in range(0, 91, 15)]
            rijen.append([Vector((x, y, t * z)) for x, y in om])
        b.klaar(b.raster("oor", rijen, staal), f"bovenarm_klemoor_{'binnen' if t > 0 else 'buiten'}", bev=0.0007)
    bo = L["bout"]
    xm = (x0 + x1) / 2
    o = [b.draai("bout", [(-0.0088, 0), (-0.0088, bo["r"]), (0.0065, bo["r"]), (0.0065, 0)], grijs, (xm, bo["op_y"], 0), (0, 0, 1), 20)]
    o += b.zeskant((xm, bo["op_y"], -zb), (0, 0, -1), bo["kop_r"], bo["kop_hoog"], grijs, ring=0.0046, mat_ring=zwaar)
    o += b.zeskant((xm, bo["op_y"], zb), (0, 0, 1), bo["kop_r"], bo["kop_hoog"], zwaar, ring=0.0044, mat_ring=grijs, tap=0.0022)
    b.klaar(o, "bovenarm_klembout")
    kn = K["klinknagels"]
    o = [b.niet(p(xm + 0.0008 * b.rng.uniform(-1, 1), kan - 0.0003, g), p(0, 1, g) - p(0, 0, g), kn["kop_r"], kn["kop_hoog"] + 0.0015, zwaar) for g in kn["hoeken_om_het_ringmidden"]]
    b.klaar(o, "bovenarm_klem_klinknagels")
    # lassen van de oren op de ring, en de zijstangen in de boring
    o = []
    for t in (1, -1):
        o.append(b.las(lambda u, t=t: (x0 + 0.002 + (x1 - x0 - 0.004) * u, 0.0432, t * 0.0063), 0.022, 0.0009, zwaar))
    o.append(b.las(lambda u: p(x0 + 0.0046 + (x1 - x0 - 0.0092) * u, kan + 0.0001, 188 + 5 * math.sin(u * 7)), 0.018, 0.0010, zwaar))    # herstelde scheur
    b.klaar(o, "bovenarm_klemlassen")
    B, C = (0.196, 0.044, 0.006), (0.222, 0.040, 0.0)
    b.klaar(b.bus(B, (-1, 0, 0), 0.005, 0.008, 0.0033, grijs, voet=0.0007), "bovenarm_bus_B")
    b.klaar(b.bus(C, (1, 0, 0), 0.005, 0.008, 0.0046, grijs, voet=0.0007), "bovenarm_bus_C")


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
    b.klaar(lassen, "bovenarm_vorklassen")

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
    bt = S["boutjes"]
    o = []
    for i in range(bt["count"]):
        t = R(60 * i + 14)
        pos = Vector((px + bt["op_r"] * math.cos(t), bt["op_r"] * math.sin(t), -d1))
        if i in (1, 4):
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
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    k = armkit.kap_k()
    ver, wie, rmin, rmax = 0.0, "", 9.0, 0.0
    voor = {}
    for ob in b.alle:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        cage = any(s in ob.name for s in ("strook", "band", "kroon", "kooi", "lamp"))
        for v in me.vertices:
            p = ob.matrix_basis @ v.co
            if cage:
                a = math.degrees(p.angle(k))
                rmin = min(rmin, p.length)
                if "lamp" not in ob.name:
                    rmax = max(rmax, p.length)
                if a > ver:
                    ver, wie = a, ob.name
            if 0.19 <= p.x <= 0.30:
                vak = int((p.x - 0.19) / 0.02 + 1e-6)
                if p.y < voor.get(vak, (9,))[0]:
                    voor[vak] = (p.y, p.x, p.z, ob.name)
        ev.to_mesh_clear()
    print(f"[part] 20: kooimetaal tot {ver:.1f} graden van k ({wie}); r van het gewricht {rmin:.4f} tot {rmax:.4f} (zonder lamp)")
    for vak, (y, x, z, nm) in sorted(voor.items()):
        print(f"[part] 20: X {0.19 + 0.02 * vak:.2f}-{0.21 + 0.02 * vak:.2f}: kleinste Y {y:.4f} bij X {x:.4f} Z {z:.4f} ({nm}); regel -{0.52 * abs(0.2777 - x):.4f}")
