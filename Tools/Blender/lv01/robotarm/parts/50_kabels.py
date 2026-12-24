"""50_kabels (v6b): koperen hoepel A, bovenarmhoepel B, rubberen slang C over de elleboog, onderarmdraad D, twee dikke
polsleidingen E en de losse zwarte kabel F. v6b: rustiger (een draad D in plaats van twee, geen wikkels en klemmetjes op B, D en F)
en de pols gevuld: E loopt nu in twee bogen van polsring A naar polsring B, elk in een eigen wartel op de band. Op de sheet zijn het grote, slordige lussen: A, C en F hangen 84 tot 97 mm van de armas.

De loop van A, C en F komt uit MATEN in parts/90_blockout.py (hier overgenomen in LOOP). De bussen staan waar 20, 30 en 40
ze gebouwd hebben (BUS): de voet en de richting waarin de kabel eruit komt.

Elke kabel is een eigen buis (zwaai): een lijn door de punten uit parts.json, met recht begin en einde in de bus,
wat onregelmaat, een knik en deuken. kit.pipe kan maar een straal aan en geeft een gave buis, vandaar zwaai().
Een kabel loopt van `van + 0.005` tot `naar + 0.005` (langs de as van de bus): zo eindigt hij 0.003 in de bus.
Lengtes in de regels [part] zijn gemeten van bus tot bus ('van' tot 'naar'), zoals in parts.json.

Per bot: een klemmetje of wartel bij een bus hangt star aan dat bot.
"""
import math

import armkit
import bmesh
import bpy
import kit
from mathutils import Matrix, Vector

V = Vector
UIT = 0.0085          # tot hier loopt een kabel kaarsrecht uit de bus (bus is 0.008 lang)
IN_BUS = 0.005        # begin van de kabel boven de voet van een bus van 0.008: 0.003 in de monding


# ---------- materialen: de recepten uit parts.json, met slijtrand en korrel op de maat van een draad ----------
# Per materiaal: vlekken bovenop het recept (kleur, korrel per meter, van, tot, sterkte). Oud, niet egaal.
VUIL = {
    "koper_roest": [("#170d07", 95.0, 0.44, 0.62, 0.88), ("#4d6a58", 210.0, 0.60, 0.70, 0.55), ("#120b07", 620.0, 0.55, 0.68, 0.6)],
    "roest_zwaar": [("#1a0f09", 160.0, 0.48, 0.62, 0.7), ("#8a4a22", 420.0, 0.58, 0.70, 0.5)],
    "rubber_oud": [("#3d3024", 120.0, 0.52, 0.72, 0.55)],
    "messing_dof": [("#1c140b", 260.0, 0.42, 0.62, 0.8)],
    "staal_grijs": [("#4a2412", 240.0, 0.40, 0.58, 0.9)],
    "roest_staal": [("#1a100a", 260.0, 0.46, 0.64, 0.7)],
}


def _mat(sleutel, edge=0.0006, scale=300.0):
    a = dict(kit.LIBRARY[sleutel])
    a.update(edge=edge, crevice=0.007, scale=scale)
    if sleutel == "rubber_oud":
        a.update(base="#0d0c0b", wear="#2b2722")
    if "50_" + sleutel in bpy.data.materials:
        return bpy.data.materials["50_" + sleutel]
    m = kit.worn_metal("50_" + sleutel, **a)
    tree = m.node_tree
    N, L = tree.nodes, tree.links
    bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    tex = next(n for n in N if n.type == "TEX_COORD")
    kleur, ruw = bsdf.inputs["Base Color"].links[0].from_socket, bsdf.inputs["Roughness"].links[0].from_socket
    for k, (hexk, korrel, van, tot, sterk) in enumerate(VUIL[sleutel]):
        ns = N.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = korrel, 6.0, 0.62
        plek = N.new("ShaderNodeVectorMath")              # elke vlek een eigen stuk ruis
        plek.operation = "ADD"
        plek.inputs[1].default_value = (3.1 * k + 1.7, 5.3 * k, 0.9 * k)
        L.new(tex.outputs["Object"], plek.inputs[0])
        L.new(plek.outputs[0], ns.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = van, tot
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, sterk
        L.new(ns.outputs["Fac"], mr.inputs["Value"])
        mx = N.new("ShaderNodeMixRGB")
        mx.inputs["Color2"].default_value = kit.srgb(hexk)
        L.new(mr.outputs["Result"], mx.inputs["Fac"])
        L.new(kleur, mx.inputs["Color1"])
        kleur = mx.outputs["Color"]
        rx = N.new("ShaderNodeMixRGB")                    # vuil en oxide zijn dof
        rx.inputs["Color2"].default_value = (0.9, 0.9, 0.9, 1)
        L.new(mr.outputs["Result"], rx.inputs["Fac"])
        L.new(ruw, rx.inputs["Color1"])
        ruw = rx.outputs["Color"]
    L.new(kleur, bsdf.inputs["Base Color"])
    L.new(ruw, bsdf.inputs["Roughness"])
    if sleutel == "rubber_oud":
        bsdf.inputs["Specular IOR Level"].default_value = 0.18
    return m


# ---------- de lijn ----------
def _spline(P, t0, t1, stap=0.0004):
    """Kubische spline (doorlopende kromming) door P, met richting t0 aan het begin en t1 aan het einde."""
    n = len(P)
    h = [(P[i + 1] - P[i]).length for i in range(n - 1)]
    a, b, c, d = [0.0] * n, [1.0] * n, [0.0] * n, [None] * n
    d[0], d[-1] = t0.normalized(), t1.normalized()
    for i in range(1, n - 1):
        a[i], b[i], c[i] = h[i], 2 * (h[i - 1] + h[i]), h[i - 1]
        d[i] = 3 * ((P[i + 1] - P[i]) * (h[i - 1] / h[i]) + (P[i] - P[i - 1]) * (h[i] / h[i - 1]))
    for i in range(1, n):
        m = a[i] / b[i - 1]
        b[i] -= m * c[i - 1]
        d[i] = d[i] - d[i - 1] * m
    M = [None] * n
    M[-1] = d[-1] / b[-1]
    for i in range(n - 2, -1, -1):
        M[i] = (d[i] - M[i + 1] * c[i]) / b[i]
    out = []
    for i in range(n - 1):
        k = max(2, int(h[i] / stap))
        for j in range(k):
            u = j / k
            out.append(P[i] * (2 * u ** 3 - 3 * u ** 2 + 1) + M[i] * h[i] * (u ** 3 - 2 * u ** 2 + u)
                       + P[i + 1] * (3 * u ** 2 - 2 * u ** 3) + M[i + 1] * h[i] * (u ** 3 - u ** 2))
    return out + [P[-1].copy()]


def _lengtes(pts):
    s = [0.0]
    for p, q in zip(pts, pts[1:]):
        s.append(s[-1] + (q - p).length)
    return s


def _herdeel(pts, stap):
    s = _lengtes(pts)
    n = max(2, int(round(s[-1] / stap)))
    out, j = [], 0
    for i in range(n + 1):
        x = s[-1] * i / n
        while j < len(s) - 2 and s[j + 1] < x:
            j += 1
        u = (x - s[j]) / max(s[j + 1] - s[j], 1e-12)
        out.append(pts[j].lerp(pts[j + 1], min(max(u, 0.0), 1.0)))
    return out


def _raak(pts, i):
    return (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()


class Lijn:
    """De hartlijn van 'van' tot 'naar' (de voeten van de bussen), gelijk verdeeld."""

    def __init__(self, van, uit0, via, naar, uit1, stap, uit=UIT, in_bus=IN_BUS, golf=None, knikken=()):
        van, naar, uit0, uit1 = V(van), V(naar), V(uit0).normalized(), V(uit1).normalized()
        mid = _herdeel(_spline([van + uit0 * uit] + [V(v) for v in via] + [naar + uit1 * uit], uit0, -uit1), stap)
        s = _lengtes(mid)
        L = s[-1]
        self.L0 = L + 2 * uit                             # zonder golven en knikken
        nieuw = []
        for i, p in enumerate(mid):
            t = s[i] / L
            venster = min(1.0, t / 0.14, (1 - t) / 0.14)
            venster = venster * venster * (3 - 2 * venster)
            q = p.copy()
            if golf:
                q += golf(t) * venster
            for t0, richting, diep, breed in knikken:        # een spitse uitwijking: daar is de kabel geknikt
                x = (s[i] - t0 * L) / breed
                q += V(richting).normalized() * diep * math.exp(-(math.sqrt(x * x + 0.02) - 0.1414)) * venster
            nieuw.append(q)
        k = max(2, int(round(uit / stap)))
        self.vol = [van + uit0 * uit * i / k for i in range(k)] + nieuw + [naar + uit1 * uit * (1 - i / k) for i in range(1, k + 1)]
        self.vol = _herdeel(self.vol, stap)
        self.s = _lengtes(self.vol)
        self.L = self.s[-1]
        self.mid0 = uit
        self.knik_s = [uit + t0 * L for t0, *_ in knikken]
        self.in_bus = in_bus

    def i(self, s):
        return min(range(len(self.s)), key=lambda j: abs(self.s[j] - s))

    def bij_x(self, x, van_s=0.0):
        return min((j for j in range(len(self.s)) if self.s[j] >= van_s), key=lambda j: abs(self.vol[j].x - x))

    def punt(self, s):
        j = self.i(s)
        return self.vol[j], _raak(self.vol, j)

    def stuk(self, s0, s1):
        """Precies van s0 tot s1 (ook tussen twee punten in: anders begint een kabel tot een halve millimeter te laat)."""
        def op(s):
            j = min(max(next((k for k, x in enumerate(self.s) if x >= s), len(self.s) - 1), 1), len(self.s) - 1)
            return self.vol[j - 1].lerp(self.vol[j], min(max((s - self.s[j - 1]) / (self.s[j] - self.s[j - 1]), 0.0), 1.0))
        return [op(s0)] + [p for p, s in zip(self.vol, self.s) if s0 + 1e-4 < s < s1 - 1e-4] + [op(s1)]

    def kabel(self, kort=0.0):
        """kort: zoveel korter aan het eind (eind van F: daar zit een lip in de weg)."""
        return self.stuk(self.in_bus, self.L - self.in_bus - kort)


# ---------- de buis ----------
def zwaai(naam, pts, straal, col, mat, seg=20, deuken=(), knikken=(), bol=True):
    """Buis langs pts. straal(s, th) in meter. deuken: (s, richting, diepte, breedte). knikken: (s, richting, plat):
    daar is de buis platgedrukt in die richting."""
    bm = bmesh.new()
    s = _lengtes(pts)
    t = _raak(pts, 0)
    u = t.orthogonal().normalized()
    ringen = []
    for i, p in enumerate(pts):
        t2 = _raak(pts, i)
        u = (t.rotation_difference(t2) @ u)
        u = (u - t2 * u.dot(t2)).normalized()
        t = t2
        w = t.cross(u)
        rij = []
        for k in range(seg):
            th = math.tau * k / seg
            e = u * math.cos(th) + w * math.sin(th)
            o = e * straal(s[i], th)
            for s0, r, diep, breed in deuken:
                g = math.exp(-((s[i] - s0) / breed) ** 2)
                if g > 0.01:
                    o -= e * diep * g * max(0.0, e.dot(V(r).normalized())) ** 2
            for s0, r, plat in knikken:
                g = math.exp(-((s[i] - s0) / 0.0035) ** 2)
                if g > 0.01:
                    n = V(r) - t * V(r).dot(t)
                    n.normalize()
                    d = o.dot(n)
                    o = (o - n * d) * (1 + 0.10 * g) + n * d * (1 - plat * g)
            rij.append(bm.verts.new(p + o))
        ringen.append(rij)
    for a, b in zip(ringen, ringen[1:]):
        for k in range(seg):
            m = (k + 1) % seg
            bm.faces.new((a[k], a[m], b[m], b[k]))
    if bol:
        for rij in (ringen[0], ringen[-1]):
            bm.faces.new(rij)
    return kit._finish(naam, bm, col, mat)


def rond(r, ruw=0.0, fase=0.0):
    """Een straal die nergens helemaal gelijk is: lange golf, korte korrel, licht onrond."""
    def f(s, th):
        return r * (1 - ruw * (0.5 + 0.22 * math.sin(s * 310 + fase) + 0.16 * math.sin(s * 830 + 2 * fase + th)
                               + 0.12 * math.sin(2 * th + s * 95 + fase)))
    return f


def spits(f, L, r0, r1=None, over=0.0100):
    """Dunner aan de twee einden (r0, r1), waar de kabel in haar bus geknepen zit."""
    def g(s, th):
        r = f(s, th)
        for d, e in ((s, r0), (L - s, r1 or r0)):
            if d < over:
                t = min(max((d - over * 0.55) / (over * 0.45), 0.0), 1.0)
                r = min(r, e + (r - e) * t * t * (3 - 2 * t))
        return r
    return g


def ribbel(r_uit, r_in, steek, L, glad):
    """Ribbelslang: bolle ribben met smalle groeven, een glad mof-eind van lengte `glad` aan beide kanten."""
    def f(s, th):
        x = (s / steek) % 1.0
        g = max(0.0, 1 - (abs(x - 0.5) / 0.30) ** 2.6) ** 0.5 if abs(x - 0.5) < 0.30 else 0.0
        r = r_in + (r_uit - r_in) * g
        rand = min(s, L - s)
        if rand < glad:
            r = r_uit * 0.93
        return r * (1 - 0.018 * (1 + math.sin(3 * th + s * 60)) * 0.5)
    return f


# ---------- klein ijzerwerk, gebouwd langs +X in de oorsprong en dan op zijn plaats gezet ----------
def stand(p, langs, op):
    """Matrix: X langs de kabel of stang, Y zo goed mogelijk naar `op`."""
    x = V(langs).normalized()
    y = V(op) - x * V(op).dot(x)
    y.normalize()
    z = x.cross(y)
    m = Matrix.Identity(4)
    m.col[0].xyz, m.col[1].xyz, m.col[2].xyz, m.col[3].xyz = x, y, z, p
    return m


def zet(objs, m, naam):
    ob = kit.join(objs, naam)
    ob.matrix_basis = m
    return ob


def schroef(naam, col, mat, r, hoog, lang, scheef):
    """Schroef langs Z: bolle kop met gleuf boven z = 0, steel eronder."""
    delen = []
    kop = kit.lathe(naam + "_kop", [(0, 0), (0, r), (hoog * 0.45, r), (hoog * 0.85, r * 0.78), (hoog, r * 0.45), (hoog, 0)],
                    col, mat, seg=20)
    kop.matrix_basis = Matrix.Rotation(-math.pi / 2, 4, "Y")
    delen.append(kop)
    donker = _mat("rubber_oud")
    gleuf = kit.box(naam + "_gleuf", (r * 1.5, r * 0.28, hoog * 0.3), col, donker)
    gleuf.matrix_basis = Matrix.Rotation(scheef, 4, "Z") @ Matrix.Translation((0, 0, hoog * 0.9))
    delen.append(gleuf)
    if lang:
        steel = kit.cyl(naam + "_steel", r * 0.5, lang, col, mat, seg=12, axis="Z")
        steel.location = (0, 0, -lang)
        delen.append(steel)
    return delen


def knelhuls(naam, col, mat, r, lang, m):
    """Huls om de kabel tegen de monding van de bus: twee kraagjes en een geknepen midden."""
    b = kit.lathe(naam + "_b", [(0, r * 0.9), (0, r + 0.0011), (lang * 0.16, r + 0.0013), (lang * 0.26, r + 0.0008),
                                (lang * 0.42, r + 0.0007), (lang * 0.5, r + 0.0002), (lang * 0.6, r + 0.0007),
                                (lang * 0.76, r + 0.0008), (lang * 0.86, r + 0.0011), (lang, r + 0.0008), (lang, r * 0.9)],
                  col, mat, seg=28, closed=True)
    return zet([b], m, naam)


def slangklem_worm(naam, col, m, r):
    """Slangklem met schroefhuis: band met gleufjes, huisje en schroef langs de band."""
    band, sm = _mat("staal_grijs"), _mat("roest_zwaar")
    d = [kit.ring(naam + "_band", -0.0025, 0.0025, r - 0.0004, r + 0.0006, col, band, seg=48)]
    for x in (-0.0023, 0.0023):
        d.append(kit.ring(naam + "_rand", x - 0.0002, x + 0.0002, r, r + 0.0008, col, band, seg=48))
    for k in range(16):                                   # gleufjes van het schroefdraad in de band
        g = kit.box(naam + "_gl", (0.0024, 0.00045, 0.0002), col, _mat("rubber_oud"))
        g.matrix_basis = Matrix.Rotation(math.radians(62 + k * 11), 4, "X") @ Matrix.Translation((0, 0, r + 0.00062))
        d.append(g)
    huis = kit.box(naam + "_huis", (0.0056, 0.0030, 0.0062), col, band)
    huis.location = (0, r + 0.0018, 0)
    d.append(kit.bevel(huis, 0.0006, 2))
    kop = schroef(naam + "_s", col, sm, 0.0018, 0.0014, 0.0, 0.5)
    for o in kop:
        o.matrix_basis = Matrix.Translation((0, r + 0.0020, 0.0031)) @ o.matrix_basis
    d += kop
    d.append(kit.bevel(_doos(naam + "_tong", (0.0036, 0.0005, 0.0050), (0, r + 0.0008, -0.0050), col, band, 0.22), 0.0002, 1))
    return zet(d, m, naam)


def _doos(naam, maat, plek, col, mat, draai=0.0):
    b = kit.box(naam, maat, col, mat)
    b.matrix_basis = Matrix.Translation(plek) @ Matrix.Rotation(draai, 4, "X")
    return b


def slangklem_oor(naam, col, m, r):
    """Zelfgemaakte slangklem: een strook plaat, om de slang gebogen, met een boutje door de twee oren."""
    pl, sm = _mat("roest_staal"), _mat("messing_dof")
    d = [kit.bevel(kit.ring(naam + "_band", -0.0022, 0.0026, r - 0.0004, r + 0.0009, col, pl, seg=48), 0.00025, 2)]
    for z, dr in ((0.0013, -0.10), (-0.0013, 0.06)):
        d.append(kit.bevel(_doos(naam + "_oor", (0.0047, 0.0056, 0.0010), (0.0002, r + 0.0030, z), col, pl, dr), 0.0003, 2))
    sch = schroef(naam + "_s", col, sm, 0.0016, 0.0011, 0.0056, 1.1)
    for o in sch:
        o.matrix_basis = Matrix.Translation((0.0003, r + 0.0034, 0.0020)) @ o.matrix_basis
    moer = kit.cyl(naam + "_moer", 0.0019, 0.0013, col, _mat("roest_zwaar"), seg=6, axis="Z")
    moer.location = (0.0003, r + 0.0034, -0.0032)
    return zet(d + sch + [moer], m, naam)


# ---------- meten ----------
def meet(naam, lijn, r, doel):
    pts = lijn.stuk(0.008, lijn.L - 0.008)
    as_ = sorted((V((0, p.y, p.z)).length, p.x) for p in pts)
    gw = sorted((p.length, p.x) for p in pts)
    y = max(pts, key=lambda p: p.y)
    print(f"[part] 50 {naam}: lengte {lijn.L:.4f} (zonder golven {lijn.L0:.4f}, parts.json {doel}); hart tot armas {as_[0][0]:.4f} (X {as_[0][1]:.3f}) tot {as_[-1][0]:.4f} (X {as_[-1][1]:.3f}); "
          f"hart tot schoudergewricht {gw[0][0]:.4f} tot {gw[-1][0]:.4f} (X {gw[-1][1]:.3f}); wand is r {r} dichter/verder; grootste Y {y.y:.4f} bij X {y.x:.4f}")


def golf(ax1, ax2, a, fase=0.0):
    e1, e2 = V(ax1).normalized(), V(ax2).normalized()
    return lambda t: (e1 * (math.sin(math.tau * 1.7 * t + fase) + 0.35 * math.sin(math.tau * 4.1 * t + 2 * fase))
                      + e2 * (0.8 * math.sin(math.tau * 2.3 * t + 1.3 * fase) + 0.3 * math.sin(math.tau * 5.3 * t))) * a


# ---------- de bussen zoals ze gebouwd zijn: voet en richting ----------
BUS = {
    "A": ((-0.004, 0.022, -0.043), (-0.62, 0.74, -0.26)), "A_eind": ((0.2070, 0.0370, -0.0226), (-0.90, 0.30, -0.32)),
    "B": ((0.2020, 0.0424, 0.0060), (-1, 0, 0)), "B_eind": ((0.092, 0.0404, -0.0147), (0, 0.9397, -0.342)),
    "C": ((0.233, 0.018, 0.030), (0.38, 0.38, 0.84)), "C_eind": ((0.4640, 0.0271, 0.0182), (0, 0.863, 0.506)),
    "F": ((0.362, 0.034, -0.014), (0.82, 0.49, -0.29)), "F_eind": ((0.506, 0.016, -0.006), (0.0070, 0.0400, -0.0040)),
    "D_200": ((0.3685, -0.0033, -0.0335), (1, 0, 0)), "D_eind_200": ((0.512, -0.0068, -0.0188), (-1, 0, 0)),
}
BUSOBJECT = {"A": ("bovenarm_bus_A", 0.008, 0.0050), "A_eind": ("bovenarm_bus_A_eind", 0.008, 0.0050), "B": ("bovenarm_bus_B", 0.008, 0.0050),
             "B_eind": ("bovenarm_bus_B_eind", 0.008, 0.0040), "C": ("bovenarm_bus_C", 0.008, 0.0054), "C_eind": ("bus_C_eind", 0.008, 0.0050),
             "F": ("bus_F", 0.008, 0.0040), "F_eind": ("bus_F_eind", 0.008, 0.0040), "D_200": ("bus_D_200", 0.006, 0.0030), "D_eind_200": ("bus_D_eind_200", 0.006, 0.0030)}
# de punten tussen de bussen in, uit MATEN (90_blockout); de eerste en laatste punten daar zijn de bussen zelf. A gaat bij de
# kast verder naar buiten dan MATEN: de bovenbalk van de kast steekt tot Z -0.0420. C ligt
# halverwege 12 mm verder naar achter en 10 mm minder naar de romp dan MATEN, op dezelfde afstand van de armas: met de arm
# hangend en de elleboog op 39 graden raakte hij anders de heup
LOOP = {
    "A": [(-0.0165, 0.0350, -0.0535), (-0.006, 0.055, -0.0560), (0.038, 0.069, -0.0510), (0.084, 0.071, -0.0450), (0.116, 0.060, -0.037), (0.140, 0.047, -0.030), (0.170, 0.040, -0.028)],
    "C": [(0.243, 0.028, 0.052), (0.285, 0.050, 0.066), (0.335, 0.066, 0.067), (0.385, 0.069, 0.060), (0.434, 0.059, 0.047), (0.460, 0.042, 0.031)],
    "F": [(0.385, 0.048, -0.022), (0.425, 0.080, -0.027), (0.465, 0.094, -0.024), (0.498, 0.086, -0.018), (0.514, 0.056, -0.010)],
    "D_200": [(0.394, -0.0090, -0.0430), (0.432, -0.0200, -0.0600), (0.468, -0.0260, -0.0620), (0.489, -0.0260, -0.0480), (0.4965, -0.0195, -0.0290)],
}


def gebouwd():
    """Leest voet en plaats van elke bus uit het gebouwde object: het midden van de rand van haar mond, terug langs de as. Staat ze
    meer dan 0.2 mm naast BUS, dan geldt het gebouwde deel."""
    bpy.context.view_layer.update()
    inv = kit.root().matrix_world.inverted()
    for k, (naam, lang, r) in BUSOBJECT.items():
        ob = bpy.data.objects.get(naam)
        if ob is None:
            continue
        voet, n = V(BUS[k][0]), V(BUS[k][1]).normalized()
        m = inv @ ob.matrix_world
        ver = [(m @ v.co) - voet for v in ob.data.vertices]
        rand = [q for q in ver if abs(q.dot(n) - lang) < 0.0012 and (q - n * q.dot(n)).length < r + 0.0025]
        if len(rand) < 8:
            print(f"[part] 50 bus {k}: geen mond gevonden bij {naam}; BUS blijft gelden")
            continue
        lo, hi = ([f(q[i] for q in rand) for i in range(3)] for f in (min, max))
        d = V([(a + b) / 2 for a, b in zip(lo, hi)])
        d -= n * d.dot(n)
        if d.length > 0.0002:
            print(f"[part] 50 bus {k}: gebouwd {d.length * 1000:.2f} mm naast BUS; ik volg het gebouwde deel")
            BUS[k] = (tuple(voet + d), BUS[k][1])


# ---------- de polsleidingen E: van een wartel op polsring A in een boog naar een wartel op polsring B ----------
# hoek op ring A, hoek op ring B (allebei in de hoeken van kit.polar), kant waarheen de boog leunt, vrije lengte tussen de monden
POLS = {"E_polsleiding_voor": (270, 255, -1, 0.0735), "E_polsleiding_achter": (46, 28, 1, 0.0715)}       # achter op ring B niet tussen 38 en 80: daar vouwt de duimtop tegen de ring
E_R, E_TOP = 0.0035, 0.0380                      # straal; verste punt van het hart uit de armas
WARTEL = 0.0090                                  # van de band tot de mond van de wartel


def wartel_plek(kant, h):
    """(voet, richting, naar buiten) van een wartel: op ring A naar +X, op ring B naar -X, 40 graden van de band af."""
    q = math.radians(40)
    n = kit.polar(0, 1, h)
    if kant == "A":
        return kit.polar(0.5175, 0.0222, h), V((math.cos(q), 0, 0)) + n * math.sin(q), n
    S = armkit.seg("hand_r")
    x = (S.to_3x3() @ V((1, 0, 0))).normalized()
    n = (n - x * n.dot(x)).normalized()
    return S @ V((0.0208, -0.0040, -0.0020)) + n * 0.0218, x * -math.cos(q) + n * math.sin(q), n


def polslijn(ha, hb, kant, lang):
    """De boog: het hart blijft binnen E_TOP van de armas; de rest van de lengte zit in hoe ver hij opzij leunt."""
    (pa, ra, _), (pb, rb, _) = wartel_plek("A", ha), wartel_plek("B", hb)
    ma, mb = pa + ra * WARTEL, pb + rb * WARTEL
    lo, hi = 0.0, 70.0
    for _ in range(20):
        d = (lo + hi) / 2
        via = [kit.polar(ma.x + (mb.x - ma.x) * u, E_TOP - z, ha + (hb - ha) * u + kant * d * b) for u, z, b in ((0.16, 0.0032, 0.55), (0.50, 0.0, 1.0), (0.84, 0.0032, 0.55))]
        E = Lijn(pa, ra, via, pb, rb, 0.0005, uit=WARTEL, in_bus=0.0045, golf=None)
        lo, hi = (d, hi) if E.L - 2 * WARTEL < lang else (lo, d)
    return E, ma, mb, d


def wartel(naam, col, plek, zeskant, voet_m, moer_m, draai):
    """Voetplaatje met twee schroeven op de band, een zeskant en een kraag waar de leiding in verdwijnt."""
    p, ric, n = plek
    langs = (ric - n * ric.dot(n)).normalized()
    F = stand(p, langs, n)                                                      # X langs de arm, Y van de band af
    d = [kit.bevel(_doos(naam + "_voet", (0.0088, 0.0026, 0.0152), (-0.0006, -0.0002, 0), col, voet_m), 0.0006, 2)]
    for z, dr in ((0.0056, 0.4), (-0.0056, 1.3)):
        for o in schroef(naam + "_s", col, _mat("staal_grijs"), 0.0016, 0.0010, 0.0, dr):
            o.matrix_basis = Matrix.Translation((-0.0008, 0.0010, z)) @ Matrix.Rotation(-math.pi / 2, 4, "X") @ o.matrix_basis
            d.append(o)
    for o in d:
        o.matrix_basis = F @ o.matrix_basis
    K = stand(p, ric, n)
    buis = kit.lathe(naam + "_huis", [(0.0016, 0), (0.0016, 0.0048), (0.0040, 0.0048), (0.0044, 0.0043), (0.0074, 0.0043), (0.0076, 0.0048), (WARTEL, 0.0047), (WARTEL, 0.0037), (0.0036, 0.0037), (0.0036, 0)],
                     col, moer_m, seg=32)
    zes = kit.bevel(kit.cyl(naam + "_zes", zeskant, 0.0032, col, voet_m, seg=6), 0.0004, 2)
    zes.matrix_basis = Matrix.Translation((0.0012, 0, 0)) @ Matrix.Rotation(draai, 4, "X") @ zes.matrix_basis
    for o in (buis, zes):
        o.matrix_basis = K @ o.matrix_basis
    return kit.join(d + [buis, zes], naam)


def grootste_afstand(ma, mb):
    """Hoe ver de twee monden uit elkaar komen bij kantelen tot 55 graden in elke richting met rol tot 60."""
    S = armkit.seg("hand_r")
    a, b = S.inverted() @ ma, S.inverted() @ mb
    best = (0.0, 0, 0, 0)
    for t in range(0, 56, 5):
        for az in range(0, 360, 10):
            as_ = V((0, math.cos(math.radians(az)), math.sin(math.radians(az))))
            for rol in range(-60, 61, 10):
                w = (Matrix.Rotation(math.radians(t), 3, as_) @ Matrix.Rotation(math.radians(rol), 3, "X") @ b - a).length
                best = max(best, (w, t, az, rol))
    return best


def tape(naam, lijn, s0, s1, r, steek, col, mat):
    return zwaai(naam, lijn.stuk(s0, s1), lambda s, th: r + 0.00035 + 0.00028 * ((s / steek + th / math.tau) % 1.0) + 0.00008 * math.sin(3 * th + s * 900),
                 col, mat, 24)


def build(ctx):
    it = {i["id"][0]: i for i in ctx.P["parts"]["50_kabels"]["items"]}
    col = ctx.col()
    koper, rubber, zwaar = _mat("koper_roest"), _mat("rubber_oud"), _mat("roest_zwaar")
    huls, draad_m = _mat("messing_dof"), _mat("staal_grijs")
    alles = []
    gebouwd()

    def aan(ob, bot):
        alles.append(armkit.tag(ob, bot))

    # ---- A: de koperen hoepel; hangt helemaal aan de bovenarm ----
    r, boven, onder = 0.0035, "upperarm_r", "lowerarm_r"
    A = Lijn(*BUS["A"], LOOP["A"], *BUS["A_eind"], 0.0007, uit=0.0055, golf=golf((0, 1, 0.3), (1, 0, 0.4), 0.0010, 0.7),
             knikken=[(0.72, (-0.2, 0.75, -0.6), 0.0050, 0.0075)])
    ka = A.knik_s[0] - A.in_bus
    kab = A.kabel()
    aan(zwaai("A_schouderlus", kab, spits(rond(r, 0.05, 0.4), _lengtes(kab)[-1], 0.0025, 0.0035), col, koper, 24,
        deuken=[(0.050, (0, 0, -1), 0.0010, 0.0030), (0.082, (0.2, 1, -0.4), 0.0008, 0.0045), (0.150, (0, 0.4, -1), 0.0011, 0.0026), (0.228, (0.6, -0.2, -1), 0.0008, 0.0035)],
        knikken=[(ka, (-0.2, 0.75, -0.6), 0.45)]), boven)
    aan(tape("A_tape", A, 0.098, 0.124, r, 0.0046, col, rubber), boven)              # de ene herstelde plek: tape en een slangklem
    p, t = A.punt(0.103)
    aan(slangklem_worm("A_slangklem", col, stand(p, t, (0, 0.5, -0.85)), r + 0.0006), boven)
    p, t = A.punt(A.L - 0.0095)                                                    # bij bus A past geen huls: daar ligt de bovenbalk
    aan(knelhuls("A_knelhuls_eind", col, zwaar, r, 0.0055, stand(p, -t, (0, 0, 1))), boven)
    meet("A", A, r, it["A"]["lengte"])

    # ---- B: de tweede, kleinere hoepel, van band 1 terug naar het basisraam ----
    r = 0.003
    B = Lijn(*BUS["B"], [(0.172, 0.054, 0.0100), (0.140, 0.0640, 0.0085), (0.108, 0.0660, -0.0060)], *BUS["B_eind"], 0.0007,
             golf=golf((0, 0, 1), (0.3, 1, 0), 0.0006, 2.1), knikken=[(0.34, (0, 0.8, 0.5), 0.0034, 0.0065)])
    kb = B.knik_s[0] - B.in_bus
    aan(zwaai("B_bovenarmhoepel", B.kabel(), rond(r, 0.05, 2.0), col, koper, 24,
        deuken=[(0.074, (0, 1, -0.5), 0.0009, 0.0030), (0.094, (0, 0.5, -1), 0.0007, 0.0040)], knikken=[(kb, (0, 0.8, 0.5), 0.42)]), boven)
    for naam, s, op, lang in (("B_knelhuls", 0.0086, 1, 0.0055), ("B_knelhuls_eind", B.L - 0.0086, -1, 0.0045)):
        p, t = B.punt(s)
        aan(knelhuls(naam, col, huls, r, lang, stand(p, t * op, (0.3, 0, 1))), boven)
    meet("B", B, r, "geen getal in v6")

    # ---- C: zwarte ribbelslang van het brugblok over de elleboog naar band 3 ----
    r, twee = 0.0045, it["C"]["bones"]
    C = Lijn(*BUS["C"], LOOP["C"], *BUS["C_eind"], 0.0005, golf=golf((0, 0.6, 1), (0, 1, -0.5), 0.0010, 0.9))
    fijn = _herdeel(C.kabel(), 0.00022)
    alles.append(armkit.flex(zwaai("C_elleboogslang", fijn, ribbel(r, r - 0.0010, 0.0029, _lengtes(fijn)[-1], 0.0128), col, rubber, 26), twee))
    p, t = C.punt(0.0158)
    aan(slangklem_worm("C_slangklem_boven", col, stand(p, t, (0.3, 0.8, -0.3)), r), boven)
    p, t = C.punt(C.L - 0.0152)
    aan(slangklem_oor("C_slangklem_onder", col, stand(p, t, (1, 0.2, 0.3)), r), onder)
    meet("C", C, r, 0.290)

    # ---- D: een draad van band 2 naar polsring A die loshangt in een lus ----
    r = 0.0022
    D = Lijn(*BUS["D_200"], LOOP["D_200"], *BUS["D_eind_200"], 0.0005, uit=0.0068, in_bus=0.003,
             golf=golf(kit.polar(0, 1, 290), kit.polar(0, 1, 200), 0.0006, 1.0))
    kab = D.kabel()
    aan(zwaai("D_draad_200", kab, spits(rond(r, 0.07, 1.0), _lengtes(kab)[-1], 0.0020), col, zwaar, 18, deuken=[(0.030, kit.polar(0, 1, 200), 0.0005, 0.0025)]), onder)
    meet("D_200", D, r, "niet opgegeven")

    # ---- E: twee dikke leidingen over de pols ----
    for n, (naam, (ha, hb, kant, lang)) in enumerate(POLS.items()):
        E, ma, mb, leun = polslijn(ha, hb, kant, lang)
        kab = _herdeel(E.kabel(), 0.0004)
        f = rond(E_R, 0.06, 4.0) if n == 0 else ribbel(E_R, E_R - 0.0005, 0.0024, _lengtes(kab)[-1], 0.0090)
        alles.append(armkit.flex(zwaai(naam, kab, f, col, koper if n == 0 else zwaar, 24, deuken=[(0.034, (0, -1, -0.6), 0.0006, 0.0030)] if n == 0 else ()), it["E"]["bones"]))
        alles[-1]["flex_van"], alles[-1]["flex_tot"] = ma.x, mb.x               # daarbuiten zit hij star in zijn wartels
        aan(wartel(naam.replace("polsleiding", "wartel_arm"), col, wartel_plek("A", ha), 0.0060, zwaar, huls, 0.2 + n), onder)
        aan(wartel(naam.replace("polsleiding", "wartel_hand"), col, wartel_plek("B", hb), 0.0058, draad_m if n else zwaar, huls, 0.5 + n), "hand_r")
        w = grootste_afstand(ma, mb)
        vrij = E.L - 2 * WARTEL
        print(f"[check] E {naam}: vrij {vrij * 1000:.1f} mm, monden in rust {(ma - mb).length * 1000:.1f} mm uit elkaar, hoogstens {w[0] * 1000:.1f} mm (kantelen {w[1]}, richting {w[2]}, rol {w[3]}): marge {(vrij - w[0]) * 1000:.1f} mm; leunt {leun:.0f} graden")
        meet(naam, E, E_R, f"{lang} vrij")
    # het stompje van de oude dunne polsdraad steekt nog uit busje 134
    st = [kit.polar(0.5152, 0.0241, 134), kit.polar(0.5195, 0.0241, 134), kit.polar(0.5222, 0.0250, 136), kit.polar(0.5236, 0.0268, 139)]
    aan(zwaai("E_oude_stomp", _herdeel(_spline(st, V((1, 0, 0)), st[-1] - st[-2]), 0.0004), rond(0.0017, 0.08), col, zwaar, 14), onder)

    # ---- F: losse zwarte kabel, een handbreedte van de onderarm ----
    r = 0.0035
    F = Lijn(*BUS["F"], LOOP["F"], *BUS["F_eind"], 0.0006, golf=golf((0, 0.5, 1), (0, 1, -0.5), 0.0009, 1.6), knikken=[(0.40, (0.3, 0.75, 0.6), 0.0036, 0.0065)])
    kf = F.knik_s[0] - F.in_bus
    aan(zwaai("F_losse_kabel", F.kabel(0.002), rond(r, 0.05, 3.1), col, rubber, 24, deuken=[(0.030, (0, 1, -0.5), 0.0006, 0.0030)], knikken=[(kf, (0.3, 0.75, 0.6), 0.42)]), onder)
    for naam, s, op in (("F_knelhuls", 0.0086, 1), ("F_knelhuls_eind", F.L - 0.0086, -1)):
        p, t = F.punt(s)
        aan(knelhuls(naam, col, huls, r, 0.0050, stand(p, t * op, (0, 0, 1))), onder)
    meet("F", F, r, 0.235)

    kit.adopt(alles)
    ctx.kit.report(ctx.part)
