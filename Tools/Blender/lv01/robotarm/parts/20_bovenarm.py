"""20_bovenarm: kogelpan, kraag, open kooi van geknikte stroken met lampplaat, bundel van drie buizen, klem 0 en 1,
elleboogvork met naafschijf. Bot: upperarm_r.

Elk getal komt uit parts.json ('20_bovenarm'). De vormen worden hier als mesh in de bouwruimte gemaakt; kleine
herhaalde dingen (klinknagels, bouten, lasnaden) zijn per groep samengevoegd.
"""
import math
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
    # blank geschuurd naast klem 0: de klem is ooit verschoven (een vlak evenwijdig aan de scheve klem)
    k0 = next(i for i in kit.P["parts"][NAAM]["items"] if i["id"] == "klem_0")
    c8, s8 = math.cos(R(k0["scheef"]["graden"])), math.sin(R(k0["scheef"]["graden"]))
    vlak = nd("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    K.new(co, vlak.inputs[0])
    vlak.inputs[1].default_value = (c8, s8, 0)
    x8 = sum(k0["x"]) / 2 * c8 + (k0["x"][1] - k0["x"][0]) / 2
    blank = reken("MULTIPLY", bereik(vlak.outputs["Value"], x8 + 0.0008, x8 + 0.0016), bereik(vlak.outputs["Value"], x8 + 0.0080, x8 + 0.0045))
    blank = reken("MULTIPLY", blank, bereik(fijn, 0.32, 0.55, 0.35, 1.0))
    kleur = meng(blank, kleur, donkerder(slijt, 1.2))
    K.new(kleur, bs.inputs["Base Color"])
    # het schijnsel van het lampje op het metaal eromheen (elk object ligt in de bouwruimte, zie Bouw.klaar)
    lp = kit.P["parts"][NAAM]["items"]
    lp = next(i for i in lp if i["id"] == "lamp")
    af = nd("ShaderNodeVectorMath", operation="DISTANCE")
    K.new(co, af.inputs[0])
    af.inputs[1].default_value = Vector(lp["richting"]).normalized() * 0.071
    val = bereik(af.outputs["Value"], 0.024, 0.006)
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


def veegmat(kit):
    """Uitgelopen roest: dof en zonder metaal. 'vet' in de naam: 70_afwerking laat het dan zoals het is."""
    m = bpy.data.materials.get("20_vet_roestveeg")
    if not m:
        m = bpy.data.materials.new("20_vet_roestveeg")
        _, bs, _ = kit._bsdf(m)
        bs.inputs["Base Color"].default_value = (0.050, 0.0195, 0.0070, 1)
        bs.inputs["Roughness"].default_value = 0.92
        bs.inputs["Metallic"].default_value = 0.0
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

    pan_en_kraag(b, it, polar, staal, zwaar, grijs)
    S = kooi(b, it, polar, staal, zwaar, grijs, messing)
    lamp(b, it, staal, zwaar)
    buizen(b, it, polar, staal, zwaar, grijs, messing)
    klem_0(b, it, polar, staal, zwaar, grijs)
    klem(b, it, staal, zwaar, grijs)
    zadelplaat(b, it, polar, staal, zwaar)
    vork(b, it, staal, zwaar, grijs)

    armkit.tag(b.alle, "upperarm_r")
    kit.adopt(b.alle)
    meet(b, S)
    kit.report(ctx.part)


# ---------------------------------------------------------------- hulp voor plaatwerk
X_AS = Vector((1, 0, 0))


class Strook:
    """Vlakke strip langs een geknikte lijn. pts: het binnenvlak; de dikte gaat naar buiten (N). Tussen twee knikken
    is de strip echt recht, met een krappe buigstraal in de knik: geplooide platte strook, geen bolschil."""

    def __init__(self, pts, breed, dik, N0=None, N1=None, deuken=(), zaad=0.0, stap=0.0016, ruw=0.0005, voet=1.0):
        P = [Vector(p) for p in pts]
        n = len(P) - 1
        TN = []
        for i in range(n):
            T = (P[i + 1] - P[i]).normalized()
            N = Vector(N0 if (i == 0 and N0) else N1 if (i == n - 1 and N1) else (P[i] + P[i + 1]) / 2)
            TN.append((T, (N - T * N.dot(T)).normalized()))
        rij = []                            # (punt, T, N)
        kn = 0.0009
        for i in range(n):
            T, N = TN[i]
            a = P[i] + (T * kn if i else Vector())
            z = P[i + 1] - (T * kn if i < n - 1 else Vector())
            m = max(2, int((z - a).length / stap))
            rij += [(a.lerp(z, j / m), T, N) for j in range(m + 1)]
            if i < n - 1:
                T2, N2 = TN[i + 1]
                rij.append((P[i + 1] - (N + N2).normalized() * 0.0001, (T + T2).normalized(), (N + N2).normalized()))
        self.rij, self.dik, self.breed = rij, dik, breed
        self.s = [0.0]
        for a, c in zip(rij, rij[1:]):
            self.s.append(self.s[-1] + (c[0] - a[0]).length)
        # de lengtemaat van elk knikpunt
        self.knik = [self.s[min(range(len(rij)), key=lambda i: (rij[i][0] - p).length)] for p in P]
        self.deuken, self.zaad, self.ruw, self.voet = deuken, zaad, ruw, voet
        self.lang = self.s[-1]

    def op(self, s, w=0.0, h=None):
        """Punt op lengte s, w opzij, h boven het binnenvlak (standaard op het buitenvlak); geeft (punt, N, T, S)."""
        i = 0
        while i < len(self.s) - 2 and self.s[i + 1] < s:
            i += 1
        f = min(1.0, max(0.0, (s - self.s[i]) / max(self.s[i + 1] - self.s[i], 1e-9)))
        a, c = self.rij[i], self.rij[i + 1]
        T, N = a[1].lerp(c[1], f).normalized(), a[2].lerp(c[2], f).normalized()
        S = T.cross(N).normalized()
        return a[0].lerp(c[0], f) + S * w + N * (self.dik if h is None else h), N, T, S

    def mesh(self, b, naam, mat):
        hw, t = self.breed / 2, self.dik
        W = [-1, -0.92, -0.45, 0, 0.45, 0.92, 1]
        rijen = []
        for i, (p, T, N) in enumerate(self.rij):
            S = T.cross(N).normalized()
            s = self.s[i]
            in_ = max(0.0, min(1.0, s / 0.004, (self.lang - s) / 0.004))

            def pt(f, h):
                w = f * hw * (self.voet + (1 - self.voet) * glad((s - self.knik[1]) / 0.012))
                if abs(f) > 0.9:            # de zijkanten zijn geknipt en gesmeed, niet gefreesd
                    w += self.ruw * in_ * noise.noise(Vector((s * 110, self.zaad + (3 if f > 0 else 0), 0)))
                d = sum(diep * math.exp(-((s - ds) ** 2 + (w - dw) ** 2) / br ** 2) for ds, dw, diep, br in self.deuken)
                return p + S * w + N * (h - d)
            rijen.append([pt(f, t) for f in W] + [pt(f, 0.0) for f in reversed(W)])
        return b.raster(naam, rijen, mat)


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
    ro = k["r"][1]
    # een dichte schijf, gehamerd en niet gedraaid
    prof = [(a0, 0.024), (a0, 0.0400), (a0 + 0.0004, 0.0404), (a0 + 0.0004, ro - 0.0008), (a0 + 0.0012, ro), (a0 + 0.0045, ro), (a0 + 0.0080, ro), (a0 + 0.0115, ro),
            (a1 - 0.0010, ro), (a1, ro - 0.0009), (a1, 0.0402), (a1 - 0.0009, 0.0396), (a1 - 0.0009, 0.030), (a1 - 0.0009, 0.012)]
    n = 144
    # (hoek, plaats langs X, diepte, breedte): echte deuken, waarvan één tot op de onderrand
    deuk = [(203, a1 - 0.001, 0.0021, 0.0065), (293, a0 + 0.003, 0.0013, 0.0060), (340, a1 - 0.004, 0.0012, 0.0080)]
    rijen = []
    for a, r0 in prof:
        rij = []
        for i in range(n):
            g, r = 360.0 * i / n, r0
            if r0 > ro - 0.0035:
                vlak = 0.0009 * max(0.0, noise.noise(Vector((math.cos(R(g)) * 3.1, math.sin(R(g)) * 3.1, a * 70))))
                if abs(g - 110) < 14:       # onder de bus blijft de rand op maat
                    vlak = 0.0
                for dg, da, diep, br in deuk:
                    boog = R((g - dg + 180) % 360 - 180) * ro
                    vlak += diep * math.exp(-(boog ** 2 + (a - da) ** 2) / br ** 2)
                r -= vlak
            rij.append(polar(a, r, g))
        rijen.append(rij)
    ob = b.raster("bovenarm_kraag", rijen, staal)
    leeg = polar(a1 - 0.0009, k["bouten"]["op_r"], 247.5)       # hier ontbreekt een bout: een leeg, blind gat
    ob = gaten(b, ob, [b.draai("snij", [(-0.009, 0), (-0.009, 0.0022), (-0.0006, 0.0022), (0.002, 0.0031), (0.002, 0)], staal, leeg, X_AS, 24)])
    b.klaar(ob)
    # de roeststreep onder het lege gat, naar beneden (lichaamsrichting, in het vlak van de schijf)
    rijen = []
    for i in range(17):
        u = i / 16
        hw = 0.0019 * (1 - 0.75 * u) * (1 + 0.35 * noise.noise(Vector((u * 7, 2.0, 0)))) * (0.4 if i == 16 else 1)
        m = leeg + Vector((0, 0.0007 * math.sin(u * 5), 0.0019 + 0.0125 * u))
        rijen.append([m + Vector((h, w * hw, 0)) for w, h in ((-1, -0.0001), (-0.6, 0.00010), (0, 0.00016), (0.6, 0.00010), (1, -0.0001))])
    b.klaar(b.raster("veeg", rijen, veegmat(b.kit)), "bovenarm_roeststreep")

    bo = k["bouten"]
    o = []
    for i in range(8):
        pos = polar(a1 - 0.0009, bo["op_r"], 22.5 + 45 * i)
        if i == 5:                          # hoek 247.5: de bout is weg, zie het lege gat in de kraag
            continue
        if i == 2:                          # naast buis B: geen onderlegring, er blijft 0.8 mm
            o += b.zeskant(pos, (1, 0, 0), bo["kop_r"], bo["kop_hoog"], grijs)
        elif i == 3:                        # één vervangen bout: sleufkop
            o += b.sleuf(pos, (1, 0, 0), bo["kop_r"], bo["kop_hoog"] + 0.0006, grijs)
        else:
            o += b.zeskant(pos, (1, 0.05 * b.rng.uniform(-1, 1), 0.05 * b.rng.uniform(-1, 1)), bo["kop_r"], bo["kop_hoog"] + 0.0006, zwaar, ring=0.0042, mat_ring=grijs)
    b.klaar(o, "bovenarm_kraagbouten")
    o = []
    for g, x, r in ((14, 0.0585, 0.0024), (39, 0.0575, 0.0024), (71, 0.0590, 0.0024), (141, 0.0580, 0.0024), (166, 0.0592, 0.0027), (188, 0.0560, 0.0024),
                    (221, 0.0588, 0.0024), (246, 0.0580, 0.0024), (268, 0.0585, 0.0027), (312, 0.0590, 0.0024)):
        o.append(b.niet(polar(x, ro - 0.0004, g), polar(0, 1, g), r, 0.0017, zwaar))
    b.klaar(o, "bovenarm_kraagklinknagels")
    # de rand is gesloten met een las, en een scheur in het ondervlak is dichtgelast
    o = [b.las(lambda u: polar(a0 + 0.0012 + 0.0138 * u, ro - 0.0001, 329 + 2.5 * math.sin(u * 5)), 0.0145, 0.0012, zwaar),
         b.las(lambda u: polar(a1 - 0.0006, 0.0265 + 0.0125 * u, 134 + 5 * math.sin(u * 4)), 0.0135, 0.0010, zwaar)]
    b.klaar(o, "bovenarm_kraaglassen")
    e = it["bus_B_eind"]
    b.klaar(b.bus(e["op"], e["wijst_naar"], 0.004, 0.008, 0.0032, grijs, voet=0.0010), "bovenarm_bus_B_eind")


# ---------------------------------------------------------------- kooi met lampplaat
def plaatassen(it):
    """Assen van de lampplaat: L wijst naar buiten, ex langs de arm (naar de hand), ey naar achter."""
    L = Vector(it["lampplaat"]["richting"]).normalized()
    ex = (X_AS - L * L.x).normalized()
    return L, ex, Vector((0, 1, 0))


def kooi(b, it, polar, staal, zwaar, grijs, messing):
    K, PL = it["kooi"], it["lampplaat"]
    st, ba = K["stroken"], K["banden"]
    L, ex, ey = plaatassen(it)
    d_uit = 0.071
    d_in = d_uit - PL["dik"]
    dik = st["dik"]

    def rand(u, y):                         # binnenvlak van een strook die tegen de onderkant van de plaat ligt
        return L * (d_in - dik + 0.0001) + ex * u + ey * y

    def r_(v, r):
        return Vector(v).normalized() * r
    # knikpunten tussen de voet en de rand van de plaat, met de rand zelf. Elke strook loopt anders.
    weg = {92: ([r_((.36, .92, -.28), .0650), r_((-.02, .74, -.66), .0650)], (-.018, .0165)),
           134: ([r_((.42, .50, -.76), .0640)], (.004, .0165)),
           180: ([], (.021, .0005)),
           222: ([r_((.44, -.50, -.75), .0645)], (.004, -.0165)),
           268: ([r_((.36, -.90, -.27), .0650), r_((-.01, -.71, -.67), .0650)], (-.0165, -.0165))}
    deuken = {92: [(0.040, 0.004, 0.0009, 0.006)], 134: [(0.045, -0.002, 0.0008, 0.005)], 180: [(0.026, 0.005, 0.0007, 0.004)], 222: [], 268: [(0.060, -0.003, 0.0010, 0.007)]}
    S = {}
    klinkers, bouten, lassen = [], [], []
    for phi, breed in zip(st["beginnen_op_de_kraag_bij_hoeken"], st["breed"]):
        tussen, (u, y) = weg[phi]
        smal, vh = (0.76, 90.2) if phi == 92 else (1.0, phi)       # voet 92 blijft vrij van bus_B_eind (vanaf hoek 104.7)
        voet = [polar(0.0451, 0.0310, vh), polar(0.0451, 0.0413, vh)]
        E = rand(u, y)
        ri = E - (tussen[-1] if tussen else voet[1])
        ri = (ri - L * ri.dot(L)).normalized()
        if phi in (92, 268):                # onder de plaat naar het midden toe, anders steekt het einde er weer uit
            ri = (ri + ex * 0.35).normalized()
        s = Strook(voet + tussen + [E, E + ri * 0.0095], breed, dik, N0=(1, 0, 0), N1=L, deuken=deuken[phi], zaad=phi * 0.37, voet=smal)
        S[phi] = s
        ob = s.mesh(b, f"bovenarm_strook_{phi}", staal)
        snij = []
        for f, w, r in {134: [(0.60, 0.0, 0.0021)], 268: [(0.72, -0.0024, 0.0019), (0.79, 0.0022, 0.0019)], 92: [(0.67, 0.0030, 0.0026)]}.get(phi, []):
            p, N, _, _ = s.op(s.lang * f, w)
            snij.append(b.draai("snij", [(-0.009, 0), (-0.009, r), (0.003, r), (0.003, 0)], staal, p, N, 20))
        if snij:
            ob = gaten(b, ob, snij)
        b.klaar(ob, bev=0.0007)
        # voet: bout door de omgezette lip, las langs de buitenrand van de kraag
        p = polar(0.0452, 0.0352, phi)
        if phi == 222:
            bouten += b.sleuf(p, (-1, 0, 0), 0.0028, 0.0018, grijs)
        else:
            bouten += b.zeskant(p, (-1, 0, 0), 0.0030, 0.0021, zwaar if phi in (92, 180) else grijs, ring=0.0036, mat_ring=zwaar)
        hw = breed / 2 * smal - 0.0008
        s0 = s.knik[1]
        lassen.append(b.las(lambda q, s=s, hw=hw, s0=s0: s.op(s0 + 0.0002, hw * (2 * q - 1))[0], 2 * hw, 0.0009, zwaar))
        # klinknagel door plaat en strook
        q = E + ri * 0.0048
        q = q + L * (d_uit - q.dot(L))
        klinkers.append(b.niet(q, L, PL["klinknagels"]["kop_r"], PL["klinknagels"]["kop_hoog"] + 0.0002, zwaar))
    # een bout of nagel halverwege de lange stroken
    p, N, _, _ = S[92].op(S[92].lang * 0.53)
    bouten += b.zeskant(p - N * 0.0002, N, 0.0030, 0.0020, grijs, ring=0.0040, mat_ring=zwaar)
    p, N, _, _ = S[268].op(S[268].lang * 0.50, 0.001)
    klinkers.append(b.niet(p, N, 0.0024, 0.0017, zwaar))

    # strook 222 is een vervangen stuk: dwars gelast, met een opgeklonken lap over de naad
    s = S[222]
    sl = s.knik[2] + 0.0075
    lap = Strook([s.op(sl - 0.0055, 0.0003)[0], s.op(sl + 0.0060, -0.0004)[0]], 0.0092, 0.0013, N0=s.op(sl)[1], zaad=9.0, ruw=0.0012)
    b.klaar(lap.mesh(b, "bovenarm_strooklap", zwaar), bev=0.0004)
    for ss, w in ((0.0020, 0.0026), (0.0022, -0.0028), (0.0092, 0.0001)):
        p, N, _, _ = lap.op(ss, w)
        klinkers.append(b.niet(p, N, 0.0013, 0.0010, zwaar, 12))
    lassen.append(b.las(lambda q: s.op(s.knik[2] - 0.0035 + 0.002 * (q - 0.5), 0.0062 * (2 * q - 1))[0], 0.0125, 0.0011, zwaar))

    # de dwarsband: rechte stukken van strook tot strook, plat over elke strook heen
    fasen = {92: 46, 134: 50, 180: 37, 222: 47, 268: 45}       # graden van de plaatas op elke kruising
    kr = []
    for phi, s in S.items():
        cand = [s.knik[1] + 0.001 + i * 0.0005 for i in range(int((s.knik[-2] - s.knik[1]) / 0.0005))]
        ss = min(cand, key=lambda v: abs(math.degrees(s.op(v)[0].angle(L)) - fasen[phi]))
        kr.append((phi, *s.op(ss)[:2]))
    pts = []
    for i, (phi, p, N) in enumerate(kr):
        D = kr[min(i + 1, 4)][1] - kr[max(i - 1, 0)][1]
        D = (D - N * D.dot(N)).normalized()
        h = S[phi].breed / 2 + 0.0012
        pts += [p - N * 0.0002 - D * h, p - N * 0.0002 + D * h]
    band = Strook(pts, ba["breed"], 0.0026, N0=kr[0][2], N1=kr[4][2], zaad=5.0, ruw=0.0008, deuken=[(0.045, 0.002, 0.0008, 0.006), (0.105, -0.002, 0.0009, 0.006)])
    b.klaar(band.mesh(b, "bovenarm_dwarsband", staal), bev=0.0006)
    for phi, p, N in kr:
        q = p + N * 0.0024
        if phi == 134:
            bouten += b.zeskant(q, N, 0.0032, 0.0016, grijs, ring=0.0040, mat_ring=zwaar)
        else:
            klinkers.append(b.niet(q, N, 0.0026 if phi == 180 else 0.0022, 0.0016, zwaar))

    # ---- lampplaat: vlak, met een afgeknipte hoek en een blind gat
    hu, hy, rh = PL["lang_langs_de_arm"] / 2, PL["breed_langs_y"] / 2, PL["hoek_r"]
    om = []
    for su, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        if (su, sy) == (-1, -1):            # afgeknipte hoek
            om += [(-hu, -hy + 0.0115), (-hu + 0.0004, -hy + 0.0105), (-hu + 0.0090, -hy + 0.0004), (-hu + 0.0100, -hy)]
            continue
        om += [(su * (hu - rh) + rh * math.cos(R(a0 + 15 * i)), sy * (hy - rh) + rh * math.sin(R(a0 + 15 * i))) for i in range(7)]
    dicht = []                              # tussenpunten op de rechte randen, licht verlopen
    for i, (u, y) in enumerate(om):
        u2, y2 = om[(i + 1) % len(om)]
        m = max(1, int(math.hypot(u2 - u, y2 - y) / 0.003))
        for j in range(m):
            uu, yy = u + (u2 - u) * j / m, y + (y2 - y) * j / m
            f = 1 - 0.016 * abs(noise.noise(Vector((uu * 130, yy * 130, 2.0)))) - (0.03 * math.exp(-((uu - 0.004) ** 2 + (yy - hy) ** 2) / 0.0035 ** 2))
            dicht.append((uu * f, yy * f))

    def op(u, y, d=d_uit):
        return L * d + ex * u + ey * y
    plaat = b.raster("bovenarm_lampplaat", [[op(u, y, d) for u, y in dicht] for d in (d_in, d_uit)], staal)
    bu, by = -0.0150, -0.0035
    plaat = gaten(b, plaat, [b.draai("snij", [(-0.003, 0), (-0.003, 0.0048), (0.003, 0.0048), (0.003, 0)], staal, op(bu, by), L, 32),
                             b.draai("snij", [(-0.009, 0), (-0.009, 0.0016), (0.003, 0.0016), (0.003, 0)], staal, op(0.0195, -0.0135), L, 16)])
    b.klaar(plaat, bev=0.0008)
    dop = [b.draai("dop", [(-0.0034, 0), (-0.0034, 0.0044), (-0.0008, 0.0043), (0.0004, 0.0036), (0.0010, 0.0020), (0.0011, 0)], zwaar, op(bu, by), L, 32),
           b.draai("dopring", [(-0.0002, 0.0046), (-0.0002, 0.0062), (0.0006, 0.0061), (0.0009, 0.0056), (0.0006, 0.0047)], staal, op(bu, by), L, 40, closed=True)]
    b.klaar(dop, "bovenarm_blind_dopje")
    # opgelaste strip, scheef over de achterrand
    c_, s_ = math.cos(R(5)), math.sin(R(5))

    def strip(a, w):
        return op(-0.0045 + a * c_ - w * s_, 0.0152 + a * s_ + w * c_, d_uit - 0.0001)
    lang = 0.0165
    sp = Strook([strip(-lang, 0), strip(lang, 0)], 0.0068, 0.0017, N0=L, zaad=2.0, ruw=0.0009)
    b.klaar(sp.mesh(b, "bovenarm_plaatstrip", zwaar), bev=0.0004)
    lassen.append(b.las(lambda q: strip(-lang + 0.002 + 0.021 * q, -0.0036), 0.021, 0.0009, zwaar))
    lassen.append(b.las(lambda q: strip(lang + 0.0001, -0.0030 + 0.006 * q), 0.006, 0.0009, zwaar))
    for a in (-0.0125, 0.0085):             # over de nagels van strook 92 en 134 heen
        klinkers.append(b.niet(strip(a, 0.0002) + L * 0.0016, L, 0.0021, 0.0012, zwaar))
    klinkers.append(b.niet(op(0.0200, 0.0140), L, 0.0025, 0.0016, zwaar))
    b.klaar(klinkers, "bovenarm_kooi_klinknagels")
    b.klaar(bouten, "bovenarm_kooi_bouten")
    b.klaar(lassen, "bovenarm_kooi_lassen")
    kooimechaniek(b, it, polar, staal, zwaar, grijs, messing)
    return S


def kooimechaniek(b, it, polar, staal, zwaar, grijs, messing):
    T = it["kooimechaniek"]["tandwiel"]
    g = Vector(T["richting"]).normalized()
    d0, d1 = T["schijf_op_r_van_het_gewricht"]
    wiel = tandkrans(b, "bovenarm_mechaniek_tandwiel", T["tanden"], T["r_tand"], T["r_voet"], 0.0018, d0, d1 - 0.0004, messing, (0, 0, 0), g, slijt=0.0005)
    e1 = g.orthogonal().normalized()
    e2 = g.cross(e1)
    wiel = gaten(b, wiel, [b.draai("snij", [(0.050, 0), (0.050, 0.0017), (0.064, 0.0017), (0.064, 0)], messing, (e1 * math.cos(R(a)) + e2 * math.sin(R(a))) * 0.0062, g, 16) for a in (20, 92, 164, 236, 308)])
    b.klaar(wiel, bev=0.0003)
    o = [b.draai("krans", [(d1 - 0.0006, 0.0082), (d1 - 0.0006, 0.0096), (d1, 0.0094), (d1, 0.0084)], messing, as_=g, seg=40, closed=True),
         b.draai("naaf", [(d1 - 0.0006, 0.0018), (d1 - 0.0006, 0.0040), (d1 + 0.0002, 0.0038), (d1 + 0.0002, 0.0018)], messing, as_=g, seg=32, closed=True),
         b.draai("asje", [(d0 - 0.0014, 0), (d0 - 0.0014, 0.002), (0.0606, 0.002), (0.0609, 0.0016), (0.0609, 0)], grijs, as_=g, seg=20)]
    o += b.zeskant(g * (d1 + 0.0001), g, 0.0032, 0.0012, zwaar, onder=0.0)
    # beugel van het bovenvlak van de kraag naar de naaf. Hoek 156 in plaats van 150: de lip van strook 134 zit op 150.
    hoek = 156
    az = math.degrees(math.atan2(g.y, g.z))
    al = math.acos(g.x)
    tt = X_AS * -math.sin(al) + polar(0, 1, az) * math.cos(al)
    hub = g * (d0 - 0.0002 - 0.003)
    s = Strook([polar(0.0471, 0.0240, hoek), polar(0.0471, 0.0340, hoek), hub - tt * 0.0060, hub + tt * 0.0055], 0.008, 0.003, N0=(1, 0, 0), N1=g, zaad=1.0)
    b.klaar(s.mesh(b, "bovenarm_mechaniek_beugel", staal), bev=0.0005)
    o += b.zeskant(polar(0.0472, 0.0285, hoek), (-1, 0, 0), 0.0026, 0.0018, zwaar)
    b.klaar(o, "bovenarm_mechaniek_as")


# ---------------------------------------------------------------- lamp
def lamp(b, it, staal, zwaar):
    La = it["lamp"]
    d = Vector(La["richting"]).normalized()
    rr, rl, hr = La["ring_r"], La["lens_r"], La["ring_hoog"]
    v = 0.071
    prof = [(v - 0.001, rl - 0.0004), (v - 0.001, rr), (v + hr * 0.55, rr), (v + hr * 0.80, rr - 0.0004), (v + hr * 0.80, rl + 0.0011), (v + hr, rl + 0.0008), (v + hr, rl + 0.0002), (v + hr - 0.0005, rl - 0.0004)]
    n, rijen = 64, []
    for i in range(n):                      # met de hand gebogen ring: een tikje onrond, één deuk
        t = math.tau * i / n
        f = 1 + 0.012 * noise.noise(Vector((math.cos(t) * 1.4, math.sin(t) * 1.4, 4.0)))
        dk = 0.0005 * math.exp(-(((t - 1.9) * rr) / 0.0018) ** 2)
        rijen.append([(a, (r * f - (dk if r > rl + 0.002 else 0)) * math.sin(t), (r * f - (dk if r > rl + 0.002 else 0)) * math.cos(t)) for a, r in prof])
    b.klaar(b.zet(b.raster("ring", rijen, staal, dicht=True), (0, 0, 0), d), "bovenarm_lamp_ring")
    e1 = d.orthogonal().normalized()
    e2 = d.cross(e1)
    o = []
    for g in (8, 66, 131, 183, 251, 305):
        o.append(b.niet(d * (v + hr * 0.78) + (e1 * math.cos(R(g)) + e2 * math.sin(R(g))) * (rl + 0.0021), d, 0.0008, 0.0006, zwaar, 10))
    b.klaar(o, "bovenarm_lamp_nagels")
    top = v + La["lens_top_boven_de_plaat"]
    h0 = v + 0.0012
    sag = top - h0
    Rb = (rl ** 2 + sag ** 2) / (2 * sag)
    amax = math.asin(min(1.0, rl / Rb))
    prof = [(top - Rb + Rb * math.cos(amax * i / 14), Rb * math.sin(amax * i / 14)) for i in range(15)] + [(h0 - 0.0025, rl), (h0 - 0.0025, 0)]
    m = b.kit.mat("lamp_oranje")
    gloei(m, d * top, rl)
    lens = b.klaar(b.draai("lens", prof, m, as_=d, seg=48), "bovenarm_lamp_lens", recht=False)
    lens["keep_material"] = True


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
    for k, v in (("From Min", 0.0), ("From Max", r * 0.9), ("To Min", sterk * 0.45), ("To Max", sterk * 0.2)):
        next(i for i in mr.inputs if i.name == k and i.enabled).default_value = v
    K.new(dist.outputs["Value"], mr.inputs["Value"])
    K.new(next(o for o in mr.outputs if o.enabled), bs.inputs["Emission Strength"])
    kl = N.new("ShaderNodeValToRGB")
    kl.color_ramp.elements[0].position, kl.color_ramp.elements[0].color = 0.10, (1.0, 0.40, 0.0, 1)
    kl.color_ramp.elements[1].position, kl.color_ramp.elements[1].color = 0.95, (1.0, 0.30, 0.0, 1)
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


# ---------------------------------------------------------------- de bundel: buis A, B en C en twee dunne stangen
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


# stang 250: recht tot X 0.120, dan een knik van 3 graden. Schuin naar voren en naar binnen (45 graden) en niet zuiver
# naar -Y: 4 mm zuiver naar voren landt het eind naast de wand van klem 1 (r 0.0368 om haar midden, de wand eindigt op 0.036).
KNIK_NAAR = Vector((0, -math.sqrt(0.5), math.sqrt(0.5)))


def knik_uit(x, x0=0.120, zacht=0.0008):
    u = (x - x0) / zacht
    return math.tan(R(3)) * zacht * (u if u > 30 else math.log1p(math.exp(u)))


def opgelaste_lap(b, B, oB, staal, lassen, zwaar):
    """Gebogen lap op buis B, buiten-achter. parts.json legt hem op X 0.092 tot 0.110, onder klem 0 (die daar van
    X 0.095 tot 0.111 loopt): hij ligt daarom 18.5 mm dichter bij de kraag."""
    P, r = B["lap"], B["r"]
    x0, x1 = (x - 0.0185 for x in P["x"])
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
    xk, xb = 0.066, 0.226                   # ondervlak van de kraag, bovenvlak van het brugblok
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
    lassen.append(b.las(lambda u: oB + polar(xk - 0.0004, r, 360 * u), math.tau * r, 0.0007, zwaar))     # krap: 0.8 mm tot de boutkop
    opgelaste_lap(b, B, oB, staal, lassen, zwaar)
    # slangklem met schroef, bij klem 1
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

    # ---- twee dunne stangen met spanner
    D = it["dunne_stangen"]
    dx0, dx1 = D["x"]
    rd, sp = D["r"], D["spanner"]
    for i, as_ in enumerate(D["as_op"]):
        g, ra = as_["hoek"], as_["r"]
        o, xm = polar(0, ra, g), sp["x_midden"][i]

        def baan(x, krom=(g == 250), o=o):
            return o + Vector((x, 0, 0)) + (KNIK_NAAR * knik_uit(x) if krom else Vector())
        N = 150
        xs_ = [dx0 - 0.0012 + (dx1 + 0.0003 - dx0 + 0.0012) * k / N for k in range(N + 1)]

        def straal(k):
            x = xs_[k]
            draadeind = abs(x - xm) < 0.019 or x < dx0 + 0.012
            return rd - (0.00035 if (draadeind and k % 2) else 0.0) - 0.0002 * abs(noise.noise(Vector((x * 260, i * 3.0, 0))))
        st = [b.slang("ds", [baan(x) for x in xs_], straal, zwaar, 14)]
        c = baan(xm)
        ri = (baan(xm + 0.004) - baan(xm - 0.004)).normalized()
        hl, rs = sp["lang"] / 2, sp["r"]
        prof = [(-hl, 0), (-hl, rs * 0.74), (-hl + 0.0008, rs * 0.86), (-hl + 0.0036, rs * 0.86), (-hl + 0.0042, rs), (hl - 0.0042, rs), (hl - 0.0036, rs * 0.86), (hl - 0.0008, rs * 0.86), (hl, rs * 0.74), (hl, 0)]
        st.append(b.draai("sp", prof, staal, c, ri, 6 if i == 0 else 24, rol=0.4))
        for t in (-1, 1):
            st += b.zeskant(c + ri * (t * (hl + 0.0014)), ri * t, 0.0046, 0.0024, grijs, onder=0.0)
        st += b.zeskant(baan(dx0) - X_AS * 0.0009, (1, 0, 0), 0.0042, 0.0040, zwaar, onder=0.0)
        st += b.zeskant(baan(dx1 - 0.0001), (-1, 0, 0), 0.0044, 0.0028, zwaar, onder=0.0)
        b.klaar(st, f"bovenarm_dunne_stang_{g}")


# ---------------------------------------------------------------- klem 0: tweedelige klem met flenzen, scheef
NADEN = ((80.0, 0.004), (215.0, 0.002))     # (hoek, spleet). parts.json zegt 200 voor de tweede: daar staat bus_A_eind


def klem_0(b, it, polar, staal, zwaar, grijs):
    K = it["klem_0"]
    x0, x1 = K["x"]
    ri, ro = K["r"]
    xm, hart = (x0 + x1) / 2, Vector((0, *K["middelpunt_yz"]))
    sch = R(K["scheef"]["graden"])          # om Z: een punt op Y -0.030 schuift naar +X (de elleboog)
    M = Matrix.Translation((xm, 0, 0)) @ Matrix.Rotation(sch, 4, "Z") @ Matrix.Translation((-xm, 0, 0))

    def scheef(obs):
        for ob in obs if isinstance(obs, list) else [obs]:
            ob.matrix_basis = M @ ob.matrix_basis
        return obs

    def pk(x, r, g):
        return hart + polar(x, r, g)
    # de dunne stangen, gezien vanuit het klemmidden: daar is de band eromheen geklopt
    bult = []
    for a in it["dunne_stangen"]["as_op"]:
        q = polar(0, a["r"], a["hoek"])
        q.y /= math.cos(sch)
        q -= hart
        bult.append((math.degrees(math.atan2(q.y, q.z)) % 360, q.length))

    def wand(g):
        """(binnenstraal, buitenstraal) op hoek g."""
        a, c = ri, ro
        for gb, rb in bult:
            d = abs((g - gb + 180) % 360 - 180)
            if d < 17:
                w = 0.5 + 0.5 * math.cos(math.pi * d / 17)
                a, c = a + (rb + 0.0042 - ri) * w, c + (rb + 0.0056 - ro) * w
        return a, c
    prof = [(x0, 0, 0.0004), (x0 + 0.0002, 1, -0.0003), (x0 + 0.0011, 1, 0.0), (x0 + 0.0028, 1, -0.0007), (xm - 0.002, 1, -0.0009), (xm + 0.002, 1, -0.0009), (x1 - 0.0028, 1, -0.0007),
            (x1 - 0.0011, 1, 0.0), (x1 - 0.0002, 1, -0.0003), (x1, 0, 0.0004), (x1 - 0.0008, 0, 0.0), (xm, 0, 0.0), (x0 + 0.0008, 0, 0.0)]
    (g0, s0), (g1, s1) = NADEN
    for nm, van, tot, sa, sc in (("achter", g0, g1, s0, s1), ("voor", g1, g0 + 360, s1, s0)):
        N, rijen = int((tot - van) / 2.0), []
        for i in range(N + 1):
            rij = []
            for x, uit, dr in prof:
                ha, hc = (math.degrees(math.asin(sp / 2 / ri)) for sp in (sa, sc))
                g = van + ha + (tot - van - ha - hc) * i / N
                r = wand(g)[uit] + dr
                if uit:                     # deuken en hamerslagen, alleen naar binnen
                    r -= 0.0008 * max(0.0, noise.noise(Vector((math.cos(R(g)) * 2.4, math.sin(R(g)) * 2.4, x * 50 + 9))))
                    for dg, dx, diep, br in ((172, x1 - 0.002, 0.0014, 0.005), (128, x0 + 0.003, 0.0012, 0.006)):
                        r -= diep * math.exp(-((R((g - dg + 180) % 360 - 180) * ro) ** 2 + (x - dx) ** 2) / br ** 2)
                if x < x0 + 0.0004 or x > x1 - 0.0004:  # de rand is geknipt: niet kaarsrecht
                    x += 0.0005 * noise.noise(Vector((g * 0.06, 3.0, 0)))
                rij.append(pk(x, r, g))
            rijen.append(rij)
        b.klaar(scheef(b.raster("schaal", rijen, staal)), f"bovenarm_klem_0_{nm}")
    # flenzen: aan elke naad twee omgezette lippen met een bout en een moer; de lengte en de hoeken verschillen
    rt, o, lassen = 0.041, [], []
    for n, (g, sp) in enumerate(NADEN):
        e_r, e_t = polar(0, 1, g), polar(0, 1, g + 90)
        for t, kort, h1, h2 in ((1, 0.0, 0.0045, 0.0016), (-1, 0.0013, 0.0022, 0.0040)):
            z0, z1, top = sp / 2, sp / 2 + 0.004, rt - kort
            om = [(x0 + 0.0002, ri + 0.0012), (x1 - 0.0002, ri + 0.0012), (x1 - 0.0002, top - h1), (x1 - 0.0002 - h1, top), (x0 + 0.0002 + h2, top), (x0 + 0.0002, top - h2)]
            rijen = [[hart + X_AS * x + e_r * r + e_t * (t * z) for x, r in om] for z in (z0, z1)]
            b.klaar(scheef(b.raster("flens", rijen, staal)), f"bovenarm_klem0_flens_{int(g)}_{'a' if t > 0 else 'b'}", bev=0.0006)
            # de lip is niet omgezet maar aangelast: een rups in de binnenhoek
            if (n, t) in ((0, -1), (1, 1)):
                lassen.append(b.las(lambda u, z=z1, t=t, e_r=e_r, e_t=e_t: hart + X_AS * (x0 + 0.0012 + 0.0112 * u) + e_r * (ro - 0.0007) + e_t * (t * (z + 0.0002)), 0.0112, 0.0009, zwaar))
        p, half = hart + X_AS * (xm + (0.0008 if n else -0.0006)) + e_r * 0.0371, sp / 2 + 0.004
        o.append(b.draai("bout", [(-half - 0.001, 0), (-half - 0.001, 0.002), (half + 0.001, 0.002), (half + 0.001, 0)], grijs, p, e_t, 16))
        if n:                               # buiten: sleufkop aan de kant die je ziet, een platte moer naar de kabelbus
            o += b.sleuf(p + e_t * half, e_t, 0.0034, 0.0024, grijs)
            o += b.zeskant(p - e_t * half, -e_t, 0.0033, 0.0020, zwaar)
        else:                               # achter: zeskantbout, het draadeind steekt uit de moer
            o += b.zeskant(p - e_t * half, -e_t, 0.0035, 0.0030, zwaar, ring=0.0040, mat_ring=grijs)
            o += b.zeskant(p + e_t * half, e_t, 0.0035, 0.0028, grijs)
            o.append(b.draai("eind", [(0, 0), (0, 0.0019), (0.0032, 0.0019), (0.0036, 0.0014), (0.0036, 0)], grijs, p + e_t * (half + 0.0026), e_t, 16))
    b.klaar(scheef(o), "bovenarm_klem0_bouten")
    kn = K["klinknagels"]
    o = [b.niet(pk(xm + 0.0012 * b.rng.uniform(-1, 1), ro - 0.0012, g), polar(0, 1, g), kn["kop_r"], kn["kop_hoog"] + 0.0011, zwaar) for g in kn["hoeken"]]
    b.klaar(scheef(o), "bovenarm_klem0_klinknagels")
    # zadels: van net in de buiswand tot in de band
    o = []
    for nm, br in (("buis_A", 0.0085), ("buis_B", 0.0095), ("buis_C", 0.0085)):
        as_ = Vector((0, *it[nm]["as_yz"])) - hart
        d = as_.normalized()
        dz = X_AS.cross(d)
        binnen = as_.length + it[nm]["r"] - 0.0010
        rijen = [[hart + X_AS * x + d * r + dz * w for r, w in ((binnen, -br / 2), (ri + 0.0008, -br / 2), (ri + 0.0008, br / 2), (binnen, br / 2))] for x in (x0 - 0.0014, x1 + 0.0014)]
        o.append(b.kit.bevel(b.raster("zadel", rijen, zwaar), 0.0005, 2))
    b.klaar(scheef(o), "bovenarm_klem0_zadels")
    # kabelbus: de band loopt eronder 12 graden schuin weg, dus op een stompje met een las
    e = it["bus_A_eind"]
    op, n = Vector(e["op"]), Vector(e["wijst_naar"])
    b.klaar([b.bus(op, n, 0.005, 0.008, 0.0037, grijs, voet=0.0009), b.draai("stomp", [(-0.0030, 0), (-0.0030, 0.0054), (0.0002, 0.0054), (0.0002, 0)], grijs, op, n, 32)], "bovenarm_bus_A_eind")
    lassen.append(b.las(lambda u: Vector((op.x + 0.0056 * math.cos(math.tau * u), 0.0056 * math.sin(math.tau * u),
                                          hart.z - math.sqrt((ro - 0.0004) ** 2 - (0.0056 * math.sin(math.tau * u) - hart.y) ** 2))), 0.035, 0.0008, zwaar))
    b.klaar(lassen, "bovenarm_klem0_lassen")


def zadelplaat(b, it, polar, staal, zwaar):
    """Plaat in de boring van klem 1: draagt de drie buizen, die daar vrij staan. Drie extra gaten houden haar open."""
    K = it["klem_1"]
    x0, x1 = K["zadelplaat"]["x"]
    cy, r = K["middelpunt_yz"][0], K["r"][0] + 0.0004
    ob = b.draai("bovenarm_zadelplaat", [(x0, 0), (x0, r), (x1, r), (x1, 0)], staal, (0, cy, 0), seg=72)
    ob = gaten(b, ob, [b.draai("snij", [(x0 - 0.002, 0), (x0 - 0.002, rg), (x1 + 0.002, rg), (x1 + 0.002, 0)], staal, (0, y, z), seg=24) for y, z, rg in ((0.0235, 0.0125, 0.0068), (-0.0095, 0.0095, 0.0060), (0.0070, -0.0205, 0.0048))])
    b.klaar(ob, bev=0.0004)
    o = []
    for nm, rb in (("buis_A", it["buis_A"]["r"]), ("buis_B", it["buis_B"]["r"]), ("buis_C", it["buis_C"]["r_na_de_stap"])):
        m = Vector((0, *it[nm]["as_yz"]))
        o.append(b.las(lambda u, m=m, rb=rb: m + polar(x0 - 0.0002, rb + 0.0002, 360 * u), math.tau * rb, 0.0009, zwaar))
    b.klaar(o, "bovenarm_zadelplaatlas")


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
    # lassen van de oren op de ring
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
def meet(b, S):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    k = armkit.kap_k()
    voor, boom, leeg = {}, {}, []
    groepen = {"kooistroken": ("strook_",), "dwarsband": ("dwarsband",), "kooi met lippen, bouten, nagels en lassen": ("strook", "dwarsband", "kooi_"),
               "lampplaat (alleen de plaat)": ("lampplaat",), "lampplaat met strip en dopje": ("lampplaat", "plaatstrip", "blind_dopje"),
               "lamp (ring en lens)": ("lamp_",), "kooimechaniek": ("mechaniek_",)}
    maat = {g: [9.0, 0.0, 0.0] for g in groepen}
    buis = {"A": ("buis_A",), "B": ("buis_B",), "C": ("buis_C", "stang_C"), "A+huls": ("buis_A", "huls_A"), "B+huls": ("buis_B", "messing_huls"), "C+wartel": ("buis_C", "stang_C", "wartel"),
            "strook 92": ("strook_92",), "bus_B_eind": ("bus_B_eind",), "bus_A_eind": ("bus_A_eind",),
            "voetlippen en beugel": ("strook_92", "strook_134", "strook_180", "strook_222", "strook_268", "mechaniek_beugel", "mechaniek_as", "kooi_bouten"),
            "stang 250": ("dunne_stang_250",), "stang 290": ("dunne_stang_290",), "boring van klem 1": ("klem_1",), "bouten van de kraag": ("kraagbouten",),
            "flenzen en bouten van klem 0": ("klem0_flens_80_a", "klem0_flens_80_b", "klem0_flens_215_a", "klem0_flens_215_b", "klem0_bouten"),
            "band van klem 0": ("klem_0_voor", "klem_0_achter")}
    regel = {}
    nieuw = ("buis_", "huls_A", "messing_huls", "wartel", "stang_C", "ijzerdraad", "dunne_stang_250", "dunne_stang_290", "klem_0", "klem0_", "bus_A_eind", "kraag", "brugblok", "herstelplaat", "zadelplaat", "klem_1", "vorkplaat")
    for ob in b.alle:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        nm = ob.name.replace("bovenarm_", "")
        gebruikt = {p.material_index for p in me.polygons}
        if any(m is None for m in ob.data.materials) or gebruikt != set(range(len(ob.data.materials))):
            leeg.append(nm)
        V = [ob.matrix_basis @ v.co for v in me.vertices]
        if nm == "strook_92":
            h = [math.degrees(math.atan2(p.y, p.z)) for p in V if p.x > 0.0490]
            print(f"[part] 20: voet van strook 92 op de kraag (X boven 0.049): hoek {min(h):.1f} tot {max(h):.1f}")
        for g, namen in buis.items():
            if nm in namen:
                vv, ff = boom.setdefault(g, ([], []))
                n0 = len(vv)
                vv += V
                ff += [tuple(n0 + i for i in p.vertices) for p in me.polygons]
        for g, namen in groepen.items():
            if nm.startswith(namen):
                m = maat[g]
                m[0], m[1], m[2] = min(m[0], min(p.length for p in V)), max(m[1], max(p.length for p in V)), max(m[2], math.degrees(max(p.angle(k) for p in V)))
        if nm.startswith(nieuw):
            y, m = min((p.y, p.x) for p in V), min((p.y + 0.52 * abs(0.2777 - p.x), p.x, p.y) for p in V)
            regel[nm] = (y, m)
        for p in V:
            if 0.19 <= p.x <= 0.30:
                vak = int((p.x - 0.19) / 0.02 + 1e-6)
                if p.y < voor.get(vak, (9,))[0]:
                    voor[vak] = (p.y, p.x, p.z, nm)
        ev.to_mesh_clear()
    print(f"[part] 20: materiaalslots leeg of ongebruikt: {', '.join(leeg) or 'geen'}")
    for g, (lo, hi, a) in maat.items():
        print(f"[part] 20: {g}: r van het gewricht {lo:.4f} tot {hi:.4f}, tot {a:.1f} graden van k")
    for p, q in (("A", "B"), ("A", "C"), ("B", "C"), ("A+huls", "B+huls"), ("A+huls", "C+wartel"), ("B+huls", "C+wartel"), ("A", "boring van klem 1"), ("B", "boring van klem 1"), ("C", "boring van klem 1"), ("B", "bouten van de kraag"),
                 ("flenzen en bouten van klem 0", "bus_A_eind"), ("A", "band van klem 0"), ("B", "band van klem 0"), ("C", "band van klem 0"), ("stang 250", "band van klem 0"), ("stang 290", "band van klem 0"), ("strook 92", "bus_B_eind"),
                 ("A+huls", "bus_A_eind"), ("A", "voetlippen en beugel"), ("B", "voetlippen en beugel"), ("C", "voetlippen en beugel"),
                 ("A+huls", "stang 250"), ("C+wartel", "stang 290")):
        t = BVHTree.FromPolygons(*boom[q])
        print(f"[part] 20: kleinste lucht {p} tot {q}: {min(t.find_nearest(v)[3] for v in boom[p][0]) * 1000:.2f} mm")
    t = BVHTree.FromPolygons(*boom["A+huls"])
    for nm, a, c in (("bij de huls van A", 0.0725, 0.0935), ("stang tussen huls en spanner", 0.0955, 0.1240), ("spanner met moeren", 0.1250, 0.1510), ("stang onder de spanner", 0.1530, 0.1920)):
        print(f"[part] 20: lucht stang 250 tot buis A, {nm}: {min(t.find_nearest(v)[3] for v in boom['stang 250'][0] if a <= v.x <= c) * 1000:.2f} mm")
    for nm, (y, m) in sorted(regel.items()):
        print(f"[part] 20: {nm}: voorste punt Y {y[0]:.4f} bij X {y[1]:.4f}; kleinste marge tot de buigkantregel {m[0] * 1000:.1f} mm bij X {m[1]:.4f} Y {m[2]:.4f}")
    hoeken = sorted(S)
    for a, c in zip(hoeken, hoeken[1:]):    # opening halverwege de vrije lengte, tussen de zijkanten
        sa, sc = S[a], S[c]
        pa = sa.op((sa.knik[1] + sa.knik[-2]) / 2, h=0)[0]
        d = min((pa - sc.op(sc.knik[1] + (sc.knik[-2] - sc.knik[1]) * i / 120, h=0)[0]).length for i in range(121))
        print(f"[part] 20: opening halverwege tussen strook {a} en {c}: {(d - (sa.breed + sc.breed) / 2) * 1000:.1f} mm")
    for vak, (y, x, z, nm) in sorted(voor.items()):
        print(f"[part] 20: X {0.19 + 0.02 * vak:.2f}-{0.21 + 0.02 * vak:.2f}: kleinste Y {y:.4f} bij X {x:.4f} Z {z:.4f} ({nm}); regel -{0.52 * abs(0.2777 - x):.4f}")
