"""10_schouderbasis: wat op de schouderstomp vastzit en niet meebeweegt met de arm (bot clavicle_r).

Alles wordt rechtstreeks in de bouwruimte gemaakt (objecten staan op de identiteit), rond de as c van het gewricht
naar de romp. Hoeken zijn die van armkit.langs_c: 0 = omhoog, 90 = voor. De maten komen uit parts.json; wat hier als
getal staat is detail dat parts.json niet noemt. Onderaan meet `zones` elk item na tegen beweging.schouder.
"""
import math
import random

import armkit
import bmesh
import bpy
from mathutils import Vector, noise

rad = math.radians


class As:
    """Een as met een nulrichting: pt(z, r, graden) geeft een punt in de bouwruimte."""

    def __init__(self, o, z, x):
        self.o, self.z = Vector(o), Vector(z).normalized()
        x = Vector(x)
        self.x = (x - x.dot(self.z) * self.z).normalized()
        self.y = self.z.cross(self.x)

    def pt(self, z, r=0.0, deg=0.0):
        t = rad(deg)
        return self.o + self.z * z + (self.x * math.cos(t) + self.y * math.sin(t)) * r


C = As((0, 0, 0), armkit.as_c(), armkit.langs_c(0, 1, 0))
C.y = armkit.langs_c(0, 1, 90).normalized()          # zelfde draaizin als armkit.langs_c


def ruis(p, schaal, zaad=0.0):
    return noise.noise(Vector(p) * schaal + Vector((zaad, zaad * 1.7, -zaad)))


def build(ctx):
    kit, col = ctx.kit, ctx.col()
    spec = ctx.P["parts"][ctx.part]
    IT = {i["id"]: i for i in spec["items"]}
    rnd = random.Random(10)
    items = {}                                       # item-id -> objecten

    # ---------- materialen: de projectkleuren, met slijtage en vuil op de schaal van dit deel ----------
    def mat(key, schaal=5.0, naam=None, rand=0.0007, hoek=0.007, roest=0.55, kleur="#7c3b12", put=0.3, bloot=0.0, **extra):
        naam = naam or f"10_{key}"
        if bpy.data.materials.get(naam):
            return bpy.data.materials[naam]
        a = dict(kit.LIBRARY[key])
        a.update(scale=a.get("scale", 18.0) * schaal, edge=rand, crevice=hoek)
        a.update(extra)
        m = kit.worn_metal(naam, **a)
        tree, bsdf, _ = kit._bsdf(m)
        N, L = tree.nodes, tree.links

        def oud(poort):
            return bsdf.inputs[poort].links[0].from_socket if bsdf.inputs[poort].links else None

        def wis(op, x, y=None, klem=False):
            n = N.new("ShaderNodeMath")
            n.operation, n.use_clamp = op, klem
            for i, v in enumerate((x, y)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    L.new(v, n.inputs[i])
            return n.outputs[0]

        def korrel(s, detail=5.0):
            n = N.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = s, detail
            L.new(tc.outputs["Object"], n.inputs["Vector"])
            return next(o for o in n.outputs if o.name in ("Fac", "Factor"))
        tc = N.new("ShaderNodeTexCoord")
        if roest > 0:                                # roest kruipt uit de hoeken en ligt in vlekken op het vlak
            ao = N.new("ShaderNodeAmbientOcclusion")
            ao.inputs["Distance"].default_value, ao.samples = hoek * 1.4, 4
            dicht = wis("SUBTRACT", 1.0, ao.outputs["AO"])
            vlek = wis("MULTIPLY", wis("SUBTRACT", korrel(95.0), 0.53, True), 6.0)
            f = wis("ADD", wis("MULTIPLY", dicht, wis("MULTIPLY", korrel(420.0), 3.2)), vlek, True)
            f = wis("MULTIPLY", f, roest, True)
            r2 = N.new("ShaderNodeMixRGB")
            r2.inputs["Color1"].default_value, r2.inputs["Color2"].default_value = kit.srgb("#1f0f08"), kit.srgb(kleur)
            L.new(wis("MULTIPLY", wis("SUBTRACT", korrel(330.0, 8.0), 0.40, True), 4.0, True), r2.inputs["Fac"])
            mx = N.new("ShaderNodeMixRGB")
            L.new(f, mx.inputs["Fac"])
            L.new(oud("Base Color"), mx.inputs["Color1"])
            L.new(r2.outputs["Color"], mx.inputs["Color2"])
            L.new(mx.outputs["Color"], bsdf.inputs["Base Color"])
            L.new(wis("ADD", oud("Roughness"), wis("MULTIPLY", f, 0.35), True), bsdf.inputs["Roughness"])
            L.new(wis("SUBTRACT", a.get("metallic", 1.0), wis("MULTIPLY", f, 0.7), True), bsdf.inputs["Metallic"])
        if bloot > 0:                                # plekken waar de roest eraf gesleten is: donker blank staal
            f = wis("MULTIPLY", wis("MULTIPLY", wis("SUBTRACT", korrel(210.0, 10.0), 0.58, True), 14.0, True), bloot)
            mx = N.new("ShaderNodeMixRGB")
            L.new(f, mx.inputs["Fac"])
            L.new(oud("Base Color"), mx.inputs["Color1"])
            mx.inputs["Color2"].default_value = kit.srgb("#544e47")
            L.new(mx.outputs["Color"], bsdf.inputs["Base Color"])
            L.new(wis("SUBTRACT", oud("Roughness"), wis("MULTIPLY", f, 0.45), True), bsdf.inputs["Roughness"])
            L.new(wis("ADD", oud("Metallic"), f, True), bsdf.inputs["Metallic"])
        if put > 0:                                  # putjes en schilfers
            b = N.new("ShaderNodeBump")
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = put, 0.0004
            L.new(korrel(1100.0, 6.0), b.inputs["Height"])
            L.new(oud("Normal"), b.inputs["Normal"])
            L.new(b.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    M_ROEST, M_ZWAAR = mat("roest_staal", bloot=0.6), mat("roest_zwaar", 6.0, roest=0.45, bloot=0.45, metallic=0.85, rough=0.62, wear="#a08a72", wear_amount=0.6)
    M_LAS = mat("roest_staal", 7.0, naam="10_las", roest=0.75, hoek=0.0025, rand=0.0004)
    M_STAAL, M_MESS = mat("staal_grijs", 6.0, roest=0.4, put=0.15), mat("messing_dof", 6.0, roest=0.85, kleur="#4a3718", put=0.25, rough=0.5, base="#6f5122", wear="#b08c4c")
    M_RUB = kit.mat("rubber_oud")
    kit.LIBRARY.setdefault("10_leer_basis", dict(base="#4a2b17", rough=0.8, metallic=0.0, wear="#9a6c44", wear_amount=0.6,
                                                 grime=0.85, tint="#1a0f09", tint_amount=0.75, scale=60.0))
    M_LEER = mat("10_leer_basis", 5.0, naam="10_leer", hoek=0.005, rand=0.0006, roest=0.5, kleur="#5f3a20", put=0.8)
    M_VET = kit.worn_metal("10_vet", base="#120e0a", rough=0.28, metallic=0.0, wear="#2a2118", wear_amount=0.1,
                           grime=0.4, scale=200.0, edge=0.0005, crevice=0.004)
    M_KRAS = krasstaal(kit, mat)

    # ---------- vormen ----------
    def klaar(naam, bm, m, glad=True):
        return kit._finish("10_" + naam, bm, col, m, glad)

    def lat(naam, prof, m, ax=C, seg=48, dicht=False, fn=None, fase=0.0):
        """Omwentelingslichaam om ax: prof = [(z, r)]; fn(z, r, graden) -> (z, r) vervormt het."""
        bm, ringen = bmesh.new(), []
        for z, r in prof:
            if r < 1e-9:
                ringen.append([bm.verts.new(ax.pt(z))])
                continue
            rij = []
            for i in range(seg):
                g = fase + 360.0 * i / seg
                zz, rr = fn(z, r, g) if fn else (z, r)
                rij.append(bm.verts.new(ax.pt(zz, rr, g)))
            ringen.append(rij)
        for a, b in list(zip(ringen, ringen[1:])) + ([(ringen[-1], ringen[0])] if dicht else []):
            for i in range(seg):
                j = (i + 1) % seg
                if len(a) == 1 and len(b) == 1:
                    continue
                if len(a) == 1:
                    bm.faces.new((a[0], b[i], b[j]))
                elif len(b) == 1:
                    bm.faces.new((a[i], b[0], a[j]))
                else:
                    bm.faces.new((a[i], b[i], b[j], a[j]))
        return klaar(naam, bm, m)

    def buis(naam, pts, r, m, seg=8, rond=False):
        """Buis met wisselende straal: r is een getal of een lijst."""
        pts = [Vector(p) for p in pts]
        n = len(pts)
        rs = r if isinstance(r, list) else [r] * n
        bm, ringen, nrm = bmesh.new(), [], None
        for i, p in enumerate(pts):
            t = (pts[(i + 1) % n] - pts[i - 1]) if rond else (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
            t.normalize()
            if nrm is None:
                nrm = t.orthogonal()
            nrm = (nrm - nrm.dot(t) * t).normalized()
            bi = t.cross(nrm)
            ringen.append([bm.verts.new(p + (nrm * math.cos(k * math.tau / seg) + bi * math.sin(k * math.tau / seg)) * rs[i])
                           for k in range(seg)])
        paren = list(zip(ringen, ringen[1:]))
        for a, b in paren:
            for k in range(seg):
                bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        if rond:                                     # laatste ring op de eerste aansluiten met de kleinste draai
            a, b = ringen[-1], ringen[0]
            s = min(range(seg), key=lambda q: (a[0].co - b[q].co).length)
            for k in range(seg):
                bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1 + s) % seg], b[(k + s) % seg]))
        else:
            bm.faces.new(ringen[0])
            bm.faces.new(ringen[-1])
        return klaar(naam, bm, m)

    def las(naam, pad, r, m=None, rond=False, steek=0.0016):
        """Lasrups: een buis met schubben, langs een fijn verdeeld pad."""
        rs, s = [], 0.0
        for i, p in enumerate(pad):
            if i:
                s += (Vector(p) - Vector(pad[i - 1])).length
            f = (s / steek) % 1.0
            rs.append(r * (0.72 + 0.34 * math.sin(math.pi * f) ** 0.6 + 0.16 * ruis(p, 600)))
        if not rond:
            rs[0] *= 0.4
            rs[-1] *= 0.4
        return buis(naam, pad, rs, m or M_LAS, 8, rond)

    def boog(z, r, g0, g1, stap=0.0004, ax=C):
        n = max(4, int(abs(rad(g1 - g0)) * r / stap))
        return [ax.pt(z, r, g0 + (g1 - g0) * i / n) for i in range(n + 1)]

    def cirkel(z, r, stap=0.0004, ax=C):
        return boog(z, r, 0, 360, stap, ax)[:-1]

    def blok(naam, ax, x, y, z, m, bev=0.0004):
        """Balk in de assen van ax: x, y, z zijn (van, tot)."""
        bm = bmesh.new()
        vs = [bm.verts.new(ax.o + ax.x * a + ax.y * b + ax.z * c) for a in x for b in y for c in z]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([vs[i] for i in f])
        ob = klaar(naam, bm, m, False)
        if bev:
            kit.bevel(ob, bev, 2)
        return ob

    def zet(item, *obs):
        items.setdefault(item, []).extend(obs)

    VOOR = 1.0                                       # hoeken met + liggen aan de voorkant

    # ---------- kogel ----------
    R = IT["kogel"]["r"]
    groeven = {52: 0.0004, 55: 0.0004, 90: 0.0005, 126: 0.00035, 128.5: 0.00035}      # graden van c -> diepte
    hoeken = [180.0 * i / 88 for i in range(89)]
    for g in groeven:
        hoeken = [h for h in hoeken if abs(h - g) > 1.0] + [g - 0.7, g - 0.35, g, g + 0.35, g + 0.7]
    prof = []
    for h in sorted(hoeken):
        d = max([dp for g, dp in groeven.items() if abs(h - g) < 0.4] or [0.0])
        prof.append(((R - d) * math.cos(rad(h)), (R - d) * math.sin(rad(h)) if 0 < h < 180 else 0.0))
    kogel = lat("kogel", prof, M_KRAS, seg=128)
    nip_as = As((0, 0, 0), (-0.30, -0.72, -0.62), (0, 0, 1))         # smeernippel, verzonken: de pan loopt erover
    pot = lat("pot", [(R - 0.0055, 0), (R - 0.0055, 0.0042), (R - 0.0010, 0.0046), (R + 0.002, 0.0068), (R + 0.002, 0)],
              M_STAAL, nip_as, 32)
    m = kogel.modifiers.new("nippelput", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", pot, "EXACT"
    kogel = kit.join([kogel], "10_kogel_bol")
    bpy.data.objects.remove(pot)
    z0 = R - 0.0060
    zet("kogel", kogel,
        lat("nippel_moer", [(z0, 0), (z0, 0.0032), (z0 + 0.0018, 0.0032), (z0 + 0.0021, 0.0027), (z0 + 0.0021, 0)], M_ZWAAR, nip_as, 6),
        lat("nippel", [(z0, 0.0017), (z0 + 0.0030, 0.0017), (z0 + 0.0034, 0.0011), (z0 + 0.0041, 0.0011), (z0 + 0.0046, 0.0016),
                       (z0 + 0.0052, 0.0014), (z0 + 0.0055, 0.0007), (z0 + 0.0051, 0.0005), (z0 + 0.0050, 0)], M_MESS, nip_as, 20),
        las("las_kogelhals", cirkel(0.0312, 0.0145), 0.0011, M_LAS, True),
        buis("vet_hals", cirkel(0.0322, 0.0146), [0.0009 + 0.0011 * abs(ruis(p, 130, 3)) for p in cirkel(0.0322, 0.0146)], M_VET, 8, True))

    # ---------- steel met spiebaan ----------
    s0, s1 = IT["steel"]["van_tot_langs_c"]
    rs = IT["steel"]["r"]
    SPIE = 38.0 * VOOR
    st = [(s0, 0), (0.0425, 0), (0.0426, 1), (0.0592, 1), (0.0593, 0)]
    for g in (0.0530, 0.0545, 0.0640):               # draaigroefjes en het randje van een oude ring
        st += [(g - 0.0004, None), (g - 0.0003, -1), (g + 0.0003, -1), (g + 0.0004, None)]
    st += [(s1 + 0.0010, 0)]
    st = sorted(st)
    seg, bm, ringen, baan = 96, bmesh.new(), [], 0
    for d, k in st:
        if k in (0, 1):
            baan = k
        rij = []
        for i in range(seg):
            g = 360.0 * i / seg
            af = abs((g - SPIE + 180) % 360 - 180)
            r = rs - (0.0004 if k == -1 else 0.0)
            if baan and af < 7.6:
                r = 0.0118
            rij.append(bm.verts.new(C.pt(d, r, g)))
        ringen.append(rij)
    for a, b in zip(ringen, ringen[1:]):
        for i in range(seg):
            bm.faces.new((a[i], b[i], b[(i + 1) % seg], a[(i + 1) % seg]))
    bm.faces.new(ringen[0])
    bm.faces.new(ringen[-1])
    steel = klaar("steel", bm, M_STAAL)
    kraag = lat("steelkraag", [(0.0700, 0.0138), (0.0700, 0.0178), (0.0705, 0.0184), (0.0722, 0.0184), (0.0722, 0.0138)], M_ROEST, seg=48, dicht=True)
    zet("steel", steel, kraag, las("las_kraag", cirkel(0.0719, 0.0188), 0.0009, rond=True))
    for g in (15, 135, 255):                         # verzonken stelschroeven in de kraag, als donkere zeskantgaten
        a = As(C.pt(0.0708, 0.0176, g + 20), C.pt(0, 1, g + 20), C.z)
        zet("steel", lat("kraagschroef", [(0.0, 0.0008), (0.0010, 0.0008), (0.0010, 0.0005), (0.0004, 0.0005), (0.0004, 0)], M_ZWAAR, a, 6))
    ks = As((0, 0, 0), C.z, C.pt(0, 1, SPIE))
    zet("steel", blok("spie", ks, (0.0114, 0.0138), (-0.00165, 0.00165), (0.0428, 0.0555), M_MESS, 0.0003))

    # ---------- tandwielen ----------
    def tandwiel(naam, it, n, m, stuk, zaad):
        a, b = it["van_tot_langs_c"]
        rt, rv = it["r_tand"], it["r_voet"]
        rr = random.Random(zaad)
        bm, punten, p = bmesh.new(), [], 360.0 / n
        for i in range(n):
            c0 = i * p
            slijt = rr.uniform(0, 0.00030) if i != 1 else 0.0        # één tand haalt de volle maat
            scheef = rr.uniform(-0.03, 0.03)
            vorm = [(-0.50, 0), (-0.40, 0), (-0.315, 0.02), (-0.275, 0.30), (-0.225, 0.68), (-0.165, 1), (0, 1),
                    (0.165, 1), (0.225, 0.68), (0.275, 0.30), (0.315, 0.02), (0.40, 0)]
            for f, h in vorm:
                if i == stuk:                        # afgebroken: een schuine, gekartelde stomp
                    h = min(h, {-0.275: 0.28, -0.225: 0.40, -0.165: 0.12, 0: 0.20, 0.165: 0.02, 0.225: 0.08, 0.275: 0.05}.get(f, h))
                rad_ = rv + (rt - rv) * h - (slijt if h > 0.9 else 0)
                punten.append((c0 + (f + (scheef if h > 0.5 else 0)) * p, rad_))
        ringen = [[bm.verts.new(C.pt(z, r if buiten else rs - 0.0003, g)) for g, r in punten]
                  for z, buiten in ((a, 1), (b, 1), (b, 0), (a, 0))]
        k = len(punten)
        for q in range(4):
            u, v = ringen[q], ringen[(q + 1) % 4]
            for i in range(k):
                bm.faces.new((u[i], v[i], v[(i + 1) % k], u[(i + 1) % k]))
        return kit.bevel(klaar(naam, bm, m, False), 0.00028, 2)

    g1, g2 = IT["tandwiel_groot"], IT["tandwiel_klein"]
    zet("tandwiel_groot", tandwiel("tandwiel_groot_18", g1, 18, M_ROEST, 3, 5),
        lat("naaf_groot", [(0.0332, 0.0138), (0.0332, 0.0172), (0.0338, 0.0180), (0.0352, 0.0180), (0.0354, 0.0174), (0.0360, 0.0174),
                           (0.0362, 0.0180), (0.0381, 0.0180), (0.0381, 0.0138)], M_ROEST, seg=64, dicht=True),
        las("las_naaf", boog(0.0381, 0.0183, 100, 250) , 0.0006))
    for g, r_top in ((62, 0.0205), (182, 0.0200), (300, 0.0190)):    # stelschroeven op de naaf, eentje half ingedraaid
        a = As(C.pt(0.0357, 0, 0), C.pt(0, 1, g), C.z)
        zet("tandwiel_groot", lat("stelschroef", [(0.0165, 0), (0.0165, 0.0016), (r_top - 0.0003, 0.0016), (r_top, 0.0012), (r_top, 0)],
                                  M_ZWAAR, a, 4 if g == 62 else 6, fase=20))
    zet("tandwiel_klein", tandwiel("tandwiel_klein_12", g2, 12, M_MESS, -1, 9),
        lat("vulring", [(0.0419, 0.0138), (0.0419, 0.0172), (0.0427, 0.0172), (0.0430, 0.0164), (0.0441, 0.0164), (0.0441, 0.0138)],
            M_STAAL, seg=48, dicht=True),
        lat("borgring", [(0.0469, 0.0138), (0.0469, 0.0151), (0.0473, 0.0151), (0.0473, 0.0138)], M_ZWAAR, seg=48, dicht=True))

    # ---------- basisflens ----------
    F = IT["basisflens"]
    f0, f1 = F["van_tot_langs_c"]
    fr = F["r"]
    flens = lat("flens", [(f0, 0.012), (f0, 0.0262), (f0 + 0.0003, 0.0266), (f0 + 0.0003, 0.0272), (f0, 0.0276), (f0, fr - 0.0009),
                          (f0 + 0.0003, fr - 0.0003), (f0 + 0.0009, fr), (0.0757, fr), (0.0759, fr - 0.0006), (0.0763, fr - 0.0006),
                          (0.0765, fr), (f1 - 0.0010, fr), (f1, fr - 0.0010), (f1, 0.012)], M_ROEST, seg=128, dicht=True,
                fn=lambda z, r, g: (z, r - (0.00035 * max(0, ruis(C.pt(z, r, g), 140, 7)) if r > 0.038 else 0)))
    zet("basisflens", flens)
    B = F["bouten"]
    kr, kh, br = B["kop_r"], B["kop_hoog"], B["op_r"]
    rh = 0.0008                                      # dikte van de ring onder de kop
    bouthoek = [22.5 + 45 * k for k in range(8)]
    for k, g in enumerate(bouthoek):
        scheef = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * (0.10 if k == 1 else 0.025)
        a = As(C.pt(f0, br, g), -C.z + scheef, C.pt(0, 1, g))
        fase = rnd.uniform(0, 60)
        ring = lat(f"bout{k}_ring", [(-0.0002, 0.0012), (-0.0002, 0.0047), (rh - 0.0002, 0.0047), (rh, 0.0044), (rh, 0.0012)], M_STAAL if k % 3 else M_ZWAAR, a, 28, True)
        t = rh + kh
        if k == 0:                                   # cilinderkop met zaagsnede, van een andere machine
            obs = [lat("bout0_kop", [(rh - 0.0002, 0), (rh - 0.0002, kr), (t - 0.0012, kr), (t - 0.0012, 0)], M_STAAL, a, 32)]
            for s in (1, -1):
                bm, halve = bmesh.new(), []
                g_ = [math.acos(0.00055 / kr) * (1 - 2 * i / 14) for i in range(15)]
                rand = [(kr * math.cos(x) * s, kr * math.sin(x)) for x in g_]
                for z, f in ((t - 0.0013, 1), (t - 0.0004, 1), (t, 0.88)):
                    halve.append([bm.verts.new(a.o + a.x * (x * f if abs(x) > 0.0006 else x) + a.y * y * f + a.z * z) for x, y in rand])
                for u, v in zip(halve, halve[1:]):
                    for i in range(15):
                        bm.faces.new((u[i], v[i], v[(i + 1) % 15], u[(i + 1) % 15]))
                bm.faces.new(halve[0])
                bm.faces.new(halve[-1])
                obs.append(klaar(f"bout0_helft{s}", bm, M_STAAL))
        elif k == 6:                                 # vierkante kop, te klein voor zijn ring
            obs = [lat("bout6_kop", [(rh - 0.0002, 0), (rh - 0.0002, kr), (t - 0.0005, kr), (t, kr * 0.8), (t, 0)], M_MESS, a, 4, fase=fase)]
        else:
            obs = [lat(f"bout{k}_kop", [(rh - 0.0002, 0), (rh - 0.0002, kr), (t - 0.0006, kr), (t - 0.0001, kr * 0.8), (t - 0.0001, kr * 0.45),
                                        (t, kr * 0.4), (t, 0)], M_ZWAAR, a, 6, fase=fase)]
        n = As(C.pt(f1, br - 0.0006, g), C.z, C.pt(0, 1, g))         # draadeind en moer aan de binnenkant van de kom
        obs += [lat(f"bout{k}_moer", [(-0.0002, 0), (-0.0002, 0.0032), (0.0020, 0.0032), (0.0024, 0.0027), (0.0024, 0.0014), (0.0036, 0.0014),
                                      (0.0040, 0.0010), (0.0040, 0)], M_ZWAAR, n, 6, fase=fase)]
        ob = kit.join([ring] + obs, f"10_flensbout_{k + 1}")
        zet("basisflens", ob)
    for k, g in enumerate((0, 45, 135, 180, 270, 315)):              # schoren tussen kraag en flens; de zevende is eraf
        a = As(C.pt(f0, 0, 0), -C.z, C.pt(0, 1, g + (4 if k == 2 else 0)))
        bm = bmesh.new()
        om = [(0.0180, -0.0004), (0.0262, -0.0004), (0.0262, 0.0006), (0.0215, 0.0022), (0.0180, 0.0022)]
        v = [[bm.verts.new(a.o + a.x * x + a.y * w + a.z * z) for x, z in om] for w in (-0.0011, 0.0011)]
        bm.faces.new(v[0])
        bm.faces.new(v[1])
        for i in range(5):
            bm.faces.new((v[0][i], v[0][(i + 1) % 5], v[1][(i + 1) % 5], v[1][i]))
        zet("basisflens", kit.bevel(klaar(f"schoor{k}", bm, M_ROEST, False), 0.0003, 2))
        for w in (-0.0013, 0.0013):
            pad = [a.o + a.x * (0.0188 + 0.0072 * i / 18) + a.y * w for i in range(19)]
            zet("basisflens", las(f"schoorlas{k}", pad, 0.0006))
    zet("basisflens", las("litteken", [C.pt(f0, 0.0192 + 0.007 * i / 18, 90 + 5 * ruis((i * 0.3, 0, 0), 1)) for i in range(19)], 0.0008))
    zet("steel", lat("asmoer", [(f1 - 0.0003, 0), (f1 - 0.0003, 0.0185), (f1 + 0.0010, 0.0185), (f1 + 0.0010, 0.0165), (f1 + 0.0068, 0.0165), (f1 + 0.0076, 0.0150),
                               (f1 + 0.0076, 0.0100), (f1 + 0.0100, 0.0100), (f1 + 0.0106, 0.0092), (f1 + 0.0106, 0)], M_ZWAAR, seg=6, fase=8),
        las("asmoerlas", boog(f1 + 0.0010, 0.0170, 40, 150), 0.0009))       # houdt de steel in de flens, aan de rompkant
    # borgdraad om twee bouten (hoek 22.5 en 67.5): twee getwiste draadjes
    p, q = C.pt(0.0697, br, bouthoek[0]), C.pt(0.0697, br, bouthoek[1])
    lijn = (q - p).normalized()
    dwars = lijn.cross(C.z).normalized()
    a0, b0, n = p + lijn * 0.0042, q - lijn * 0.0042, 90
    for s in (0, math.pi):
        pad = [a0.lerp(b0, i / n) - C.z * 0.0006 * math.sin(math.pi * i / n)
               + (dwars * math.cos(s + i * 0.55) + C.z * math.sin(s + i * 0.55)) * 0.00042 for i in range(n + 1)]
        zet("basisflens", buis("borgdraad", pad, 0.00036, M_STAAL, 6))
    for o in (p, q):
        a = As(o, C.z, C.x)
        zet("basisflens", buis("borglus", [a.pt(0.0002 * math.sin(3 * rad(g)), 0.0038, g) for g in range(0, 360, 10)], 0.00036, M_STAAL, 6, True))

    # ---------- stompkom ----------
    K = IT["stompkom"]
    k0, k1 = K["van_tot_langs_c"]
    r0, r1 = K["r_van_tot"]
    helling = (r1 - r0) / (k1 - k0)
    ca, sa = 1 / math.hypot(1, helling), helling / math.hypot(1, helling)

    def deuk(d, g):                                  # alleen naar binnen, nul aan de flens
        v = min(1.0, max(0.0, (d - k0) / 0.006))
        p = C.pt(d, r0 + (d - k0) * helling, g)
        t = 0.0009 * max(0.0, ruis(p, 45, 2) + 0.10)
        for dg, dd, w, diep in ((25, 0.094, 0.0085, 0.0017), (112, 0.099, 0.007, 0.0013), (-100, 0.092, 0.010, 0.0016)):
            af = math.hypot(((g - dg + 180) % 360 - 180) * rad(1) * 0.048, d - dd) / w
            t += diep * max(0.0, 1 - af * af) ** 2
        return -v * t

    def kp(d, g, h):
        """Punt op hoogte h boven de buitenwand van de kom."""
        h += deuk(min(d, k1), g)
        return C.pt(d - sa * h, r0 + (d - k0) * helling + ca * h, g)

    def schaal(naam, rij, m, g0=0.0, g1=360.0, seg=160, glad=True):
        """Gesloten doorsnede rij(graden) -> [(d, h)] langs de kom; rond of een stuk met dichte einden."""
        rond = abs(g1 - g0 - 360) < 1e-6
        bm, R_ = bmesh.new(), []
        for i in range(seg if rond else seg + 1):
            g = g0 + (g1 - g0) * i / seg
            R_.append([bm.verts.new(kp(d, g, h)) for d, h in rij(g)])
        for a, b in list(zip(R_, R_[1:])) + ([(R_[-1], R_[0])] if rond else []):
            for i in range(len(a)):
                j = (i + 1) % len(a)
                bm.faces.new((a[i], b[i], b[j], a[j]))
        if not rond:
            bm.faces.new(R_[0])
            bm.faces.new(R_[-1])
        return klaar(naam, bm, m, glad)

    w = K["wand"]
    ds = [k0 + (k1 - k0) * i / 16 for i in range(17)]
    wand = [(d, 0.0) for d in ds] + [(d - (0.0024 if i == 0 else 0), -w) for i, d in enumerate(reversed(ds))]
    wand[17:] = [(d - w * sa, -w) for d in reversed(ds)]
    zet("stompkom", schaal("kom", lambda g: wand, M_ROEST, seg=192))

    def klink(naam, d, g, h, r=0.0019, hoog=0.0011, m=None):
        o = kp(d, g, h)
        a = As(o, C.pt(-sa, ca, g) - C.pt(0, 0, 0), C.z)
        return lat(naam, [(-0.0005, r), (0.0002, r), (hoog * 0.55, r * 0.82), (hoog * 0.9, r * 0.45), (hoog, 0)], m or M_ZWAAR, a, 16)

    stroken = (58, -52, 172)                         # drie klinknagelstroken over de naden van de kom
    for i, g in enumerate(stroken):
        br_ = 6.2
        scheef = (0.0, 2.5, -1.5)[i]

        def rij(x, sch=scheef, g_=g):
            return [(0.0818, -0.0003), (0.0818, 0.0013), (0.0822, 0.0016), (0.0880, 0.0016), (0.0940, 0.0016), (0.0962, 0.0016),
                    (0.0966, 0.0013), (0.0966, -0.0003), (0.0940, -0.0003), (0.0880, -0.0003)]
        zet("stompkom", kit.bevel(schaal(f"strook{i}", rij, M_ROEST, g - br_, g + br_, 8, False), 0.0003, 2))
        for d in (0.0840, 0.0890, 0.0942):
            for s in (-1, 1):
                if (i, d, s) == (1, 0.0890, 1):      # hier is de klinknagel weg: een schroef met ring
                    zet("stompkom", klink("schroefring", d, g + s * 3.4, 0.0016, 0.0026, 0.0006, M_STAAL),
                        lat("schroef", [(-0.0003, 0.0016), (0.0012, 0.0016), (0.0014, 0.0012), (0.0014, 0)], M_MESS,
                            As(kp(d, g + s * 3.4, 0.0018), C.pt(-sa, ca, g) - C.pt(0, 0, 0), C.z), 6))
                    continue
                zet("stompkom", klink(f"klink{i}", d, g + s * 3.4 + rnd.uniform(-0.3, 0.3), 0.0016, 0.0017 + rnd.uniform(0, 0.0002)))
    # herstelplaat over een gat, vier ongelijke schroeven, rondom slordig gelast
    zet("stompkom", kit.bevel(schaal("lapje", lambda g: [(0.0848 + (g - 100) * 0.00005, -0.0003), (0.0848 + (g - 100) * 0.00005, 0.0011),
                                                        (0.0900, 0.0011), (0.0952, 0.0011), (0.0952, -0.0003), (0.0900, -0.0003)],
                                     M_ZWAAR, 92, 111, 12, False), 0.0003, 2))
    for d, g, r in ((0.0868, 94.5, 0.0013), (0.0932, 94.2, 0.0016), (0.0866, 108.5, 0.0015), (0.0933, 108.8, 0.0012)):
        zet("stompkom", klink("lapnagel", d, g, 0.0011, r, 0.0009, M_STAAL if r == 0.0015 else M_ZWAAR))
    zet("stompkom", las("laplas", [kp(0.0953, 92 + 19 * i / 40, 0.0003) for i in range(41)], 0.0007),
        las("laplas2", [kp(0.0848 + 0.0104 * i / 24, 111.5, 0.0003) for i in range(25)], 0.0007))
    # een gescheurde naad, dichtgelast
    zet("stompkom", las("scheurlas", [kp(0.0815 + 0.0155 * i / 44, -88 + 0.16 * i + 3.2 * ruis((i * 0.07, 1, 0), 1), 0.0) for i in range(45)], 0.0008))
    for i in (8, 17, 25, 36):                        # nietjes van draad dwars over de scheur
        g, d = -88 + 0.16 * i + 3.2 * ruis((i * 0.07, 1, 0), 1), 0.0815 + 0.0155 * i / 44
        zet("stompkom", buis("nietje", [kp(d + 0.0001 * j, g + x, h) for j, (x, h) in enumerate(((-3.6, -0.0008), (-3.5, 0.0004), (-3.0, 0.0011), (0, 0.0015), (3.0, 0.0011), (3.5, 0.0004), (3.6, -0.0008)))], 0.0005, M_STAAL, 6))
    # hechtlassen op de naad tussen kom en flens, met open naad ertussen
    for a_, b_ in ((-28, -14), (12, 13), (62, 92), (104, 128), (166, 200), (222, 250), (268, 290), (302, 312)):
        if b_ - a_ > 4:
            zet("stompkom", las("naadlas", boog(k0, r0 + 0.0001, a_, b_), 0.0011))

    # rafelige leren rand, om de komrand gevouwen
    def zoom(g, onder, amp, z):
        p = C.pt(0, 1, g)
        n = ruis(p, 3.2, z) * 1.0 + ruis(p, 11, z) * 0.7 + ruis(p, 34, z) * 0.5
        s = max(0.0, ruis(p, 7.5, z + 4) - 0.42) * 0.016              # scheuren
        return min(0.1036, onder + amp * n + s)

    def leer(g):
        a, b = zoom(g, 0.0984, 0.0022, 1.0), zoom(g, 0.0965, 0.0025, 6.0)
        dik = 0.0013 + 0.0006 * ruis(C.pt(0, 1, g), 9, 8) + 0.0003 * ruis(C.pt(0, 1, g), 40, 3)
        return [(a, -0.0002), (a, 0.0007), (a + 0.0005, dik), (0.1040, dik), (0.1056, 0.0010), (0.1062, -0.0010), (0.1050, -0.0032),
                (0.1036, -0.0052), (0.1020, -0.0056), (b, -0.0055), (b, -0.0038), (0.1022, -0.0038), (0.1040, -0.0020), (0.1046, -0.0002)]
    zet("stompkom", schaal("leer", leer, M_LEER, seg=360))
    for i in range(44):                              # zadelsteken; een paar zijn eruit
        g = 360.0 * i / 44 + rnd.uniform(-0.6, 0.6)
        if i in (5, 6, 19, 31) or zoom(g, 0.0984, 0.0022, 1.0) > 0.1008:
            continue
        tand = rnd.uniform(-0.0006, 0.0009)
        pad = [kp(0.1022 + tand * (j / 6 - 0.5), g - 2.1 + 4.2 * j / 6, 0.0014 + 0.0002 * math.sin(math.pi * j / 6)) for j in range(6)]
        zet("stompkom", buis("steek", pad, [0.0002] + [0.00038] * 5 + [0.0002], M_ZWAAR if i == 12 else M_LEER_DRAAD(kit), 6))

    # ---------- tophaak ----------
    T = IT["tophaak"]
    voet, mid = Vector(T["voet"]), Vector(T["ringmidden"])
    H = As(mid, C.z, C.x)                            # x = omhoog, z = langs c, y = dwars
    rr_, br_ = T["ring_r"], T["buis_r"]
    pad, hk = [], 0.012                              # D-vorm: ronde boog boven, platte stang onder
    for i in range(41):
        t = math.pi * i / 40
        pad.append((rr_ * math.sin(t), rr_ * math.cos(t)))
    def hoekboog(z, t0):
        return [((-rr_ + hk) - hk * math.sin(t0 + (math.pi / 2) * j / 14), z + hk * math.cos(t0 + (math.pi / 2) * j / 14)) for j in range(15)]
    pad += [(-0.002, -rr_)]
    pad += [(x, -z) for x, z in hoekboog(rr_ - hk, 0)]
    pad += [(x, z) for x, z in reversed(hoekboog(rr_ - hk, 0))]
    pad += [(-0.002, rr_)]
    schoon = []
    for x in pad:
        if not schoon or math.dist(x, schoon[-1]) > 1e-5:
            schoon.append(x)
    if math.dist(schoon[0], schoon[-1]) < 1e-5:
        schoon.pop()
    pts = [H.o + H.x * x + H.z * z for x, z in schoon]
    dik = [br_ - 0.00015 * max(0.0, ruis(p, 60, 5)) * (0 if x > 0.0150 else 1) for p, (x, z) in zip(pts, schoon)]
    zet("tophaak", buis("d_ring", pts, dik, M_ROEST, 24, True))
    V = As(voet, C.z, C.x)
    hoog = (mid - voet).length - rr_ - br_
    lb, ld = T["lip"]["breed"] / 2, T["lip"]["dik"] / 2
    zet("tophaak", blok("lip", V, (-0.0016, hoog + 0.0012), (-lb, lb), (-ld, ld), M_ROEST, 0.0005))
    for s in (-1, 1):
        zet("tophaak",
            las("lasvoet", [V.o + V.x * (-0.0002 - 0.0004 * (i / 14 - 1) ** 2) + V.y * (-lb + 2 * lb * i / 28) + V.z * s * (ld + 0.0002) for i in range(29)], 0.0011),
            las("lasring", [V.o + V.x * (hoog + 0.0008) + V.y * (-0.0040 + 0.008 * i / 20) + V.z * s * ld for i in range(21)], 0.0011),
            las("laszij", [V.o + V.x * (hoog + 0.0012) + V.y * s * 0.0032 + V.z * (-ld + 2 * ld * i / 10) for i in range(11)], 0.0011))

    # ---------- bussen op de rand van de flens ----------
    def bus(naam):
        i = IT[naam]
        return As(i["op"], i["wijst_naar"], C.z)

    def kabelbus(naam, m):
        a = bus(naam)
        zet(naam, lat(naam, [(-0.0014, 0), (-0.0014, 0.0050), (0.0026, 0.0050), (0.0030, 0.0046), (0.0030, 0.0041), (0.0036, 0.0041), (0.0040, 0.0044),
                             (0.0066, 0.0044), (0.0068, 0.0050), (0.0078, 0.0050), (0.0080, 0.0047), (0.0080, 0.0038), (0.0014, 0.0037), (0.0014, 0)], m, a, 36,
                      fn=lambda z, r, g: (z, r * (0.93 + 0.07 * abs(math.cos(rad(g * 3)))) if z < 0.0028 and r > 0.0045 else r)),
            las(naam + "_las", [a.pt(0.0003 + 0.0002 * math.cos(rad(2 * g)), 0.0050, g) for g in range(-60, 200, 5)], 0.0008))
        return a

    kabelbus("bus_SA", M_MESS)
    a = kabelbus("bus_N1", M_ROEST)                  # dopje van oud rubber met een ijzerdraadje eromheen
    zet("bus_N1", lat("dop_N1", [(0.0050, 0), (0.0050, 0.0036), (0.0080, 0.0037), (0.0080, 0.0049), (0.0092, 0.0050), (0.0098, 0.0044), (0.0100, 0.0020), (0.0096, 0.0015), (0.0096, 0)],
                      M_RUB, a, 32),
        buis("draad_N1", [a.pt(0.0033 + 0.0004 * math.sin(rad(g / 2)), 0.0045, g) for g in range(0, 700, 12)]
             + [a.pt(0.0036, 0.0051, 705), a.pt(0.0046, 0.0060, 712), a.pt(0.0060, 0.0062, 716)], 0.0004, M_ZWAAR, 6))
    a = kabelbus("bus_N2", M_ROEST)                  # dopje van messing met een zeskantkopje
    zet("bus_N2", lat("dop_N2", [(0.0050, 0), (0.0050, 0.0036), (0.0080, 0.0037), (0.0080, 0.0047), (0.0087, 0.0047), (0.0089, 0.0044), (0.0089, 0)], M_MESS, a, 32),
        lat("dopkop_N2", [(0.0086, 0), (0.0086, 0.0030), (0.0102, 0.0030), (0.0106, 0.0025), (0.0106, 0)], M_MESS, a, 6, fase=11))
    a = bus("bus_H")                                 # slangtule met weerhaken, open
    zet("bus_H", lat("bus_H", [(-0.0022, 0), (-0.0022, 0.0080), (0.0022, 0.0080), (0.0027, 0.0075), (0.0027, 0.0066), (0.0040, 0.0066), (0.0040, 0.0077), (0.0062, 0.0067),
                               (0.0062, 0.0077), (0.0084, 0.0067), (0.0084, 0.0077), (0.0108, 0.0066), (0.0117, 0.0064), (0.0120, 0.0060), (0.0117, 0.0054), (0.0014, 0.0053), (0.0014, 0)],
                     M_STAAL, a, 48, fn=lambda z, r, g: (z, r * (0.94 + 0.06 * abs(math.cos(rad(g * 3)))) if z < 0.0024 and r > 0.007 else r)),
        las("bus_H_las", [a.pt(0.0006 - 0.0008 * abs(math.sin(rad(g))), 0.0079, g) for g in range(0, 300, 4)], 0.0010))

    # ---------- samenvoegen per item (bouten en tandwielen blijven te tellen), bot en maatcontrole ----------
    made = []
    for it, obs in items.items():
        los = [o for o in obs if o.name.startswith("10_flensbout") or o.name.startswith("10_tandwiel")
               or o.name.startswith("10_kogel_bol") or o.name.startswith("10_leer")]
        rest = [o for o in obs if o not in los]
        if rest:
            los.append(kit.join(rest, f"10_{it}" + ("_naaf" if "tandwiel" in it else "_delen" if it in ("kogel",) else "")))
        for o in los:
            for m_ in list(o.modifiers):
                m_.show_viewport = m_.show_render = True
            o["item"] = it
        armkit.tag(los, "clavicle_r")
        items[it] = los
        made += los
    kit.adopt(made)
    zones(kit, items)
    print(f"[part] {ctx.part}: bouten {sum(o.name.startswith('10_flensbout') for o in made)}, tanden 18 en 12 (1 afgebroken), "
          f"bussen {sum(k.startswith('bus_') for k in items)}, klinknagelstroken {len(stroken)}")
    kit.report(ctx.part)


def M_LEER_DRAAD(kit):
    return kit.worn_metal("10_draad", base="#8a7654", rough=0.85, metallic=0.0, wear="#b7a27a", wear_amount=0.3, grime=0.7,
                          scale=300.0, edge=0.0003, crevice=0.003)


def krasstaal(kit, mat):
    """Kogelstaal (v4): donker, vettig en dof, met roest in en langs de groeven, een grijs sleetspoor waar de pan loopt en
    wat krassen. De ruwheid komt nergens onder 0.5. Deel 70 laat dit materiaal zoals het hier is."""
    m0 = mat("staal_grijs", 6.0, naam="10_kogelbasis", hoek=0.004, roest=0.30, kleur="#5a2c10", put=0.25, base="#3b352e", rough=0.62, metallic=0.85,
             wear="#6e655a", wear_amount=0.3, tint="#1a120c", tint_amount=0.7)
    m = m0.copy()
    m.name = "10_kogelstaal"
    tree, bsdf, _ = kit._bsdf(m)
    N, L = tree.nodes, tree.links
    tc = N.new("ShaderNodeTexCoord")

    def w(op, *xs, klem=False):
        n = N.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, klem
        for i, x in enumerate(xs):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]

    def dot(v):
        n = N.new("ShaderNodeVectorMath")
        n.operation = "DOT_PRODUCT"
        n.inputs[1].default_value = v
        L.new(tc.outputs["Object"], n.inputs[0])
        return n.outputs["Value"]
    kras = None
    rnd = random.Random(23)
    for i in range(7):
        naar = Vector((rnd.uniform(-0.7, 0.2), rnd.uniform(-1, 0.3), rnd.uniform(-1, 0.0))).normalized()     # midden van de kras
        vlak = naar.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized()
        breed, lang = rnd.uniform(0.00006, 0.00016), rnd.uniform(0.88, 0.97)
        lijn = w("SUBTRACT", 1.0, w("DIVIDE", w("ABSOLUTE", dot(vlak)), breed), klem=True)
        bereik = w("MULTIPLY", w("SUBTRACT", dot(naar), 0.034 * lang, klem=True), 1.6 / (0.034 * (1 - lang)), klem=True)
        k = w("MULTIPLY", lijn, bereik)
        kras = k if kras is None else w("MAXIMUM", kras, k)
    haar = None
    for rot, s in (((0.3, 0.9, 0.2), (1500, 14, 1500)), ((1.2, 0.1, 0.8), (12, 1900, 1900))):
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value, mp.inputs["Scale"].default_value = rot, s
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, 2.0
        L.new(mp.outputs["Vector"], n.inputs["Vector"])
        h = w("MULTIPLY", w("SUBTRACT", next(o for o in n.outputs if o.name in ("Fac", "Factor")), 0.64, klem=True), 5.0, klem=True)
        haar = h if haar is None else w("MAXIMUM", haar, h)
    def korrel(s, detail=6.0):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = s, detail
        L.new(tc.outputs["Object"], n.inputs["Vector"])
        return next(o for o in n.outputs if o.name in ("Fac", "Factor"))

    def tint(fac, kleur):
        n = N.new("ShaderNodeMixRGB")
        L.new(fac, n.inputs["Fac"])
        L.new(bsdf.inputs["Base Color"].links[0].from_socket, n.inputs["Color1"])
        n.inputs["Color2"].default_value = kit.srgb(kleur)
        L.new(n.outputs["Color"], bsdf.inputs["Base Color"])
    # sleetspoor: de rand van de kogelpan (39 graden van +X) schuurt bij het bewegen over een brede band
    spoor = w("SUBTRACT", 1.0, w("DIVIDE", w("ABSOLUTE", w("SUBTRACT", dot((1, 0, 0)), 0.0235)), 0.0085), klem=True)
    spoor = w("MULTIPLY", w("MULTIPLY", spoor, 1.4, klem=True), w("MULTIPLY", w("SUBTRACT", korrel(160.0), 0.38, klem=True), 3.2, klem=True), klem=True)
    tint(w("MULTIPLY", spoor, 0.55), "#5d564d")
    # roest in en langs de vijf groeven (graden van c, zie `groeven` in build), uitgelopen en onderbroken
    naad = None
    for g in (52, 55, 90, 126, 128.5):
        d = w("DIVIDE", w("ABSOLUTE", w("SUBTRACT", dot(armkit.as_c()), 0.034 * math.cos(rad(g)))), 0.034 * math.sin(rad(g)) * rad(4.5))
        k = w("SUBTRACT", 1.0, d, klem=True)
        naad = k if naad is None else w("MAXIMUM", naad, k)
    vlek = w("MULTIPLY", w("SUBTRACT", korrel(190.0, 9.0), 0.44, klem=True), 4.5, klem=True)
    roest = w("MULTIPLY", w("MULTIPLY", naad, 2.2, klem=True), vlek, klem=True)
    tint(w("MULTIPLY", roest, 0.85), "#4a2410")
    tint(w("MULTIPLY", w("SUBTRACT", naad, 0.87, klem=True), 9.0, klem=True), "#0e0a07")
    # vet: donkere vegen
    tint(w("MULTIPLY", w("MULTIPLY", w("SUBTRACT", korrel(48.0, 3.0), 0.50, klem=True), 7.0, klem=True), 0.6), "#120e0a")
    f = w("MAXIMUM", w("MULTIPLY", haar, 0.05), w("MULTIPLY", kras, 0.28))
    ruw = w("SUBTRACT", w("ADD", bsdf.inputs["Roughness"].links[0].from_socket, w("MULTIPLY", roest, 0.2)), w("MULTIPLY", spoor, 0.12))
    L.new(w("MINIMUM", w("MAXIMUM", ruw, 0.50), 0.92), bsdf.inputs["Roughness"])
    L.new(w("MULTIPLY", bsdf.inputs["Metallic"].links[0].from_socket, w("SUBTRACT", 1.0, w("MULTIPLY", roest, 0.8))), bsdf.inputs["Metallic"])
    mx = N.new("ShaderNodeMixRGB")
    L.new(f, mx.inputs["Fac"])
    L.new(bsdf.inputs["Base Color"].links[0].from_socket, mx.inputs["Color1"])
    mx.inputs["Color2"].default_value = kit.srgb("#7d756a")
    L.new(mx.outputs["Color"], bsdf.inputs["Base Color"])
    b = N.new("ShaderNodeBump")
    b.invert = True
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.6, 0.0004
    L.new(f, b.inputs["Height"])
    L.new(bsdf.inputs["Normal"].links[0].from_socket, b.inputs["Normal"])
    L.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def zones(kit, items):
    """Per item: afstand tot het gewricht, hoek met c, en hoeveel punten de schouderregel breken."""
    c, inv = armkit.as_c(), kit.root().matrix_world.inverted()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    for it, obs in items.items():
        lo, hi, fout, erg, hk = 1e9, 0.0, 0, None, 0.0
        for ob in obs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            mw = inv @ ev.matrix_world
            for v in me.vertices:
                p = mw @ v.co
                R = p.length
                lo, hi = min(lo, R), max(hi, R)
                d = p.dot(c)
                g = math.degrees(math.acos(max(-1, min(1, d / max(R, 1e-9)))))
                as_r = math.sqrt(max(0.0, R * R - d * d))
                if R < 0.050:
                    hk = max(hk, g if R > 0.0342 else 0)
                ok = R <= 0.03401 or (R <= 0.050 and g <= 36) or R >= 0.072 or (it == "steel" and as_r <= 0.01401)
                if not ok:
                    fout += 1
                    erg = (round(R, 4), round(g, 1), round(as_r, 4))
            ev.to_mesh_clear()
        print(f"[part] {it}: afstand tot het gewricht {lo:.4f} tot {hi:.4f}, grootste hoek met c binnen r 0.050 {hk:.1f}, "
              f"punten buiten de zone {fout}" + (f", o.a. (R, hoek, asstraal) {erg}" if fout else ""))
