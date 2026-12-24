"""50_kabels: schouderlus A, bovenarmhoepel B, elleboogslang C, onderarmdraden D, polsdraden E en losse kabel F.

Elke kabel is een eigen buis (zwaai): een lijn door de punten uit parts.json, met recht begin en einde in de bus,
wat onregelmaat, een knik en deuken. kit.pipe kan maar een straal aan en geeft een gave buis, vandaar zwaai().
Een kabel loopt van `van + 0.005` tot `naar + 0.005` (langs de as van de bus): zo eindigt hij 0.003 in de bus.
Lengtes in de regels [part] zijn gemeten van bus tot bus ('van' tot 'naar'), zoals in parts.json.

Per bot: een klemmetje dat bij een bus of om een stang zit hangt star aan dat bot. Wat om het midden van een
kabel over een gewricht zit (ijzerdraad, tape) krijgt dezelfde twee botten als de kabel en vervormt mee.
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

    def kabel(self):
        return self.stuk(self.in_bus, self.L - self.in_bus)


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


def wikkel(naam, lijn, s0, s1, r, draad, col, mat, slag=2.15, fase=0.0, staart=0.004):
    """IJzerdraad in slagen om een kabel, met een opstaand eindje."""
    pts, n = [], int((s1 - s0) / (draad * slag) * 14)
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n
        p, t = lijn.punt(s)
        q = t.cross(V((0.3, 0.2, 1))).normalized()
        w = t.cross(q)
        a = fase + math.tau * i / 14
        los = 0.00012 * math.sin(i * 0.9 + fase)
        pts.append(p + (q * math.cos(a) + w * math.sin(a)) * (r + draad * 0.8 + los))
    if staart:
        n1 = (pts[-1] - lijn.punt(s1)[0]).normalized()
        t1 = (pts[-1] - pts[-2]).normalized()
        pts += [pts[-1] + t1 * staart * 0.4 + n1 * staart * 0.15, pts[-1] + t1 * staart * 0.6 + n1 * staart * 0.6]
    return zwaai(naam, _herdeel(pts, draad * 0.9), rond(draad, 0.1), col, mat, seg=8)


def spoel(m, r, draad, slagen, stijg):
    """Punten van een draad die `slagen` keer om de X-as van m gaat."""
    n = int(slagen * 18)
    return [m @ V((stijg * (i / 18 - slagen / 2), math.cos(math.tau * i / 18) * r, math.sin(math.tau * i / 18) * r))
            for i in range(n + 1)]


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


def beugel(naam, col, stang_p, r_stang, kabel_p, r_kabel, breed, fase, dik=0.0008):
    """Klemmetje van plaat: een band om de stang, een strook van twee lagen met een schroefje, een lus om de draad."""
    pl, sm = _mat("roest_staal"), _mat("staal_grijs")
    v = kabel_p - stang_p
    afst = v.length
    d = [kit.bevel(kit.ring(naam + "_b1", -breed / 2, breed / 2, r_stang - 0.0002, r_stang + dik, col, pl, seg=48), 0.0002, 1)]
    lus = kit.bevel(kit.ring(naam + "_b2", -breed / 2, breed / 2, r_kabel - 0.0002, r_kabel + dik, col, pl, seg=32), 0.0002, 1)
    lus.location = (0, afst, 0)
    d.append(lus)
    y0, y1 = r_stang + dik * 0.4, afst - r_kabel - dik * 0.4
    for z in (-dik * 0.56, dik * 0.56):
        d.append(kit.bevel(_doos(naam + "_strook", (breed * (1.0 if z < 0 else 0.88), y1 - y0, dik), (0, (y0 + y1) / 2, z), col, pl), 0.0002, 2))
    plekken = [y0 + 0.0030] + ([y1 - 0.0030] if y1 - y0 > 0.010 else [])
    for k, y in enumerate(plekken):
        sch = schroef(f"{naam}_s{k}", col, sm if k == 0 else _mat("messing_dof"), 0.0016 - 0.0002 * k, 0.0011, 0.0028, fase + k)
        for o in sch:
            o.matrix_basis = Matrix.Translation((0, y, dik * 1.05)) @ o.matrix_basis
        moer = kit.cyl(f"{naam}_m{k}", 0.0017, 0.0010, col, _mat("roest_zwaar"), seg=6, axis="Z")
        moer.location = (0, y, -dik * 1.05 - 0.0010)
        d += sch + [moer]
    return zet(d, stand(stang_p, (1, 0, 0), v), naam)


def zadel(naam, col, p, as_, r_band, kabel_p, r_kabel, breed, dik=0.0008):
    """Klemmetje op een klemband: een voetje plaat met een schroef op de band, een strook omhoog en een lus om de draad.
    p en as_: midden en as van de band. De slangklem staat scheef, het voetje staat in haar vlak."""
    pl = _mat("roest_staal")
    as_ = V(as_).normalized()
    v = kabel_p - p
    v -= as_ * v.dot(as_)
    afst = v.length
    d = [kit.bevel(_doos(naam + "_voet", (breed, dik, 0.0066), (0, r_band + dik * 0.52, 0.0026), col, pl, -0.09), 0.0002, 2),
         kit.bevel(_doos(naam + "_strook", (breed * 0.92, afst - r_kabel - r_band - dik * 0.1, dik), (0, (r_band + afst - r_kabel) / 2 + dik * 0.05, 0), col, pl), 0.0002, 2)]
    lus = kit.bevel(kit.ring(naam + "_lus", -breed / 2, breed / 2, r_kabel + 0.0001, r_kabel + dik + 0.0002, col, pl, seg=32), 0.0002, 1)
    lus.location = (0, afst, 0)
    d.append(lus)
    # de steel blijft in de band (1.8 mm dik): eronder zit het bruggetje van stang 325
    for o in schroef(naam + "_s", col, _mat("staal_grijs"), 0.0016, 0.0011, 0.0009, 0.8):
        o.matrix_basis = Matrix.Translation((0, r_band + dik * 0.85, 0.0036)) @ Matrix.Rotation(-math.pi / 2, 4, "X") @ o.matrix_basis
        d.append(o)
    return zet(d, stand(p, as_, v), naam)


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


def build(ctx):
    P = ctx.P["parts"]["50_kabels"]["items"]
    it = {i["id"][0]: i for i in P}
    bus = {i["id"]: i for i in ctx.P["parts"]["10_schouderbasis"]["items"] + ctx.P["parts"]["20_bovenarm"]["items"]}
    col = ctx.col()
    koper, rubber, zwaar = _mat("koper_roest"), _mat("rubber_oud"), _mat("roest_zwaar")
    huls, draad_m = _mat("messing_dof"), _mat("staal_grijs")
    alles = []

    # ---- A: schouderlus ----
    a = it["A"]
    flexA = a["bones"]
    A = Lijn(a["van"], bus["bus_SA"]["wijst_naar"], a["via"], bus["bus_A_eind"]["op"],      # het eindpunt komt van de bus zelf (v5: op de grotere klem 0)
             bus["bus_A_eind"]["wijst_naar"], 0.0007,
             golf=golf((0, 1, 0.3), (1, 0, 0), 0.0008, 0.7), knikken=[(0.70, (-0.3, 0.75, 0.6), 0.0046, 0.0075)])
    ka = A.knik_s[0] - A.in_bus
    alles.append(armkit.flex(zwaai("A_schouderlus", A.kabel(), rond(a["r"], 0.05, 0.4), col, koper, 24,
        deuken=[(0.060, (0, 0, -1), 0.0009, 0.0030), (0.098, (0.2, 1, -0.4), 0.0007, 0.0045), (0.172, (0, 0.4, -1), 0.0010, 0.0026), (0.246, (0.6, -0.2, -1), 0.0007, 0.0035)],
        knikken=[(ka, (-0.3, 0.75, 0.6), 0.45)]), flexA))
    alles.append(armkit.flex(wikkel("A_ijzerdraad", A, 0.118, 0.137, a["r"], 0.00055, col, draad_m, fase=1.0), flexA))
    alles.append(armkit.flex(zwaai("A_tape", A.stuk(0.150, 0.166),
        lambda s, th: 0.00385 + 0.00028 * ((s / 0.0042 + th / math.tau) % 1.0) + 0.00008 * math.sin(3 * th + s * 900), col, rubber, 24), flexA))
    p, t = A.punt(0.0086)
    alles.append(armkit.tag(knelhuls("A_knelhuls_SA", col, huls, a["r"], 0.0062, stand(p, t, (0, 0, 1))), "clavicle_r"))
    p, t = A.punt(A.L - 0.0086)
    alles.append(armkit.tag(knelhuls("A_knelhuls_eind", col, huls, a["r"], 0.0055, stand(p, -t, (0, 1, 0))), "upperarm_r"))
    meet("A", A, a["r"], a["lengte"])

    # ---- B: bovenarmhoepel ----
    b = it["B"]
    B = Lijn(b["van"], (-1, 0, 0), b["via"], b["naar"], bus["bus_B_eind"]["wijst_naar"], 0.0007,
             golf=golf((0, 0, 1), (0.3, 1, 0), 0.0006, 2.1), knikken=[(0.30, (0, -0.8, 0.5), 0.0036, 0.0065)])
    kb = B.knik_s[0] - B.in_bus
    alles.append(armkit.tag(zwaai("B_bovenarmhoepel", B.kabel(), rond(b["r"], 0.05, 2.0), col, koper, 24,
        deuken=[(0.074, (0, 1, -0.5), 0.0009, 0.0030), (0.104, (0, 0.5, -1), 0.0007, 0.0040)], knikken=[(kb, (0, -0.8, 0.5), 0.42)]), "upperarm_r"))
    p, t = B.punt(0.0086)
    alles.append(armkit.tag(knelhuls("B_knelhuls", col, huls, b["r"], 0.0055, stand(p, t, (0, 1, 0))), "upperarm_r"))
    p, t = B.punt(B.L - 0.0086)
    alles.append(armkit.tag(knelhuls("B_knelhuls_eind", col, huls, b["r"], 0.0045, stand(p, -t, (1, 0, 0))), "upperarm_r"))
    # ijzerdraad van buis B van de bundel naar de hoepel: hij houdt hem in de boog (v3: vanaf de zijstang, die is weg)
    zs = next(i for i in ctx.P["parts"]["20_bovenarm"]["items"] if i["id"] == "buis_B")
    st = V((0.1728, *zs["as_yz"]))                        # v5: boven het slangklemmetje van buis B (vanaf X 0.1787)
    j = B.bij_x(0.1705)
    kp, kt = B.vol[j], _raak(B.vol, j)
    dw = 0.0006
    v = (kp - st).normalized()
    delen = [zwaai("bd1", spoel(stand(st, (1, 0, 0), v), zs["r"] + dw * 1.35, dw, 3.0, 0.0014), rond(dw, 0.1), col, draad_m, 8),
             zwaai("bd2", spoel(stand(kp, kt, -v), b["r"] + dw * 1.0, dw, 2.5, 0.0014), rond(dw, 0.1), col, draad_m, 8)]
    q0, q1 = st + v * (zs["r"] + dw * 0.5), kp - v * (b["r"] + dw * 0.5)
    e1 = v.orthogonal().normalized()
    e2 = v.cross(e1)
    LL = (q1 - q0).length
    for f in (0.0, math.pi):                              # twee draden in elkaar gedraaid, iets doorgezakt
        pts = []
        for i in range(90):
            u = i / 89
            w = math.tau * 5.5 * u + f
            pts.append(q0.lerp(q1, u) + (e1 * math.cos(w) + e2 * math.sin(w)) * (0.00058 + 0.0009 * (2 * u - 1) ** 8)
                       + V((-0.0012, 0, 0)) * math.sin(math.pi * u))
        delen.append(zwaai("bd3", pts, rond(dw, 0.1), col, draad_m, 8))
    m0 = q0.lerp(q1, 0.72)
    delen.append(zwaai("bd4", _herdeel([m0, m0 + e1 * 0.0018 + v * 0.0004, m0 + e1 * 0.0036 + v * 0.0020, m0 + e1 * 0.0042 + v * 0.0042], 0.0004), rond(dw, 0.1), col, draad_m, 8))
    alles.append(armkit.tag(kit.join(delen, "B_ijzerdraad"), "upperarm_r"))
    print(f"[part] 50 B ijzerdraad: buis B naar hoepel, {LL:.4f} tussen de wanden")
    meet("B", B, b["r"], b["lengte"])

    # ---- C: elleboogslang ----
    c = it["C"]
    ex = armkit.oorsprong("lowerarm_r").x
    lo, hi = 0.015, 0.060
    for _ in range(18):                                   # breedte van de boog zo dat de lengte klopt
        w = (lo + hi) / 2
        C = Lijn(c["van"], (1, 0, 0), [(ex - w * 1.05, 0.0705, -0.0030), (ex, 0.0970, -0.0065), (ex + w * 0.95, 0.0720, -0.0045)],
                 c["naar"], (-1, 0, 0), 0.0005)
        lo, hi = (w, hi) if C.L < c["lengte"] else (lo, w)
    fijn = _herdeel(C.kabel(), 0.00022)
    Lk = _lengtes(fijn)[-1]
    alles.append(armkit.flex(zwaai("C_elleboogslang", fijn, ribbel(c["r"], c["r"] - 0.0010, 0.0029, Lk, 0.0128), col, rubber, 26), c["bones"]))
    p, t = C.punt(0.0158)                                # v5: vrij van de monding van de bus
    alles.append(armkit.tag(slangklem_worm("C_slangklem_boven", col, stand(p, t, (0, 0.55, -0.83)), c["r"]), "upperarm_r"))
    p, t = C.punt(C.L - 0.0152)
    alles.append(armkit.tag(slangklem_oor("C_slangklem_onder", col, stand(p, t, (0, 0.75, -0.66)), c["r"]), "lowerarm_r"))
    print(f"[part] 50 C: halve breedte van de boog {w:.4f}")
    meet("C", C, c["r"], c["lengte"])

    # ---- D: twee onderarmdraden; D200 hangt los, D340 zit met een klemmetje op klem 3 ----
    d = it["D"]
    k3 = next(i for i in ctx.P["parts"]["30_onderarm"]["items"] if i["id"] == "klem_3")
    k3x = sum(k3["x"]) / 2
    for n, (h, via) in enumerate((
            (200, [(0.3830, 0.0440, 1.0), (0.4200, 0.0580, -5.0), (0.4560, 0.0460, -3.0)]),
            (340, [(0.4035, 0.0360, -4.0), (0.4200, 0.0380, 0), (0.4460, 0.0355, 5.5)]))):
        t0 = math.radians(h)
        van = V((0.363, 0.008 + 0.034 * math.sin(t0), 0.034 * math.cos(t0)))
        naar = kit.polar(0.476, 0.031, h)
        D = Lijn(van, (1, 0, 0), [kit.polar(x, r, h + dh) for x, r, dh in via], naar, (-1, 0, 0), 0.0005, uit=0.0068, in_bus=0.003,
                 golf=golf(kit.polar(0, 1, h + 90), kit.polar(0, 1, h), 0.0005, 1.0 + n))
        alles.append(armkit.tag(zwaai(f"D_draad_{h}", D.kabel(), rond(d["r"], 0.07, n + 1.0), col, zwaar, 18,
            deuken=[(0.030 + 0.02 * n, kit.polar(0, 1, h), 0.0005, 0.0025)]), d["bone"]))
        if n == 0:
            alles.append(armkit.tag(wikkel("D_ijzerdraad_200", D, 0.040, 0.050, d["r"], 0.00045, col, draad_m, fase=0.4, staart=0.003), d["bone"]))
        else:
            sch = math.radians(k3["scheef"]["graden"])        # de voorkant (-Y) staat dichter bij de elleboog
            k3m, k3a = V((k3x, *k3["middelpunt_yz"])), V((math.cos(sch), -math.sin(sch), 0))
            dp = min(D.vol, key=lambda q: abs((q - k3m).dot(k3a)))
            alles.append(armkit.tag(zadel("D_klemmetje_340", col, k3m, k3a, k3["r"][1], dp, d["r"], 0.0052), d["bone"]))
        meet(f"D{h}", D, d["r"], d["lengte"])

    # ---- E: twee polsdraden, met een lus: bij 55 graden kantelen en rol 60 liggen de busmonden 0.066 uit elkaar ----
    e = it["E"]
    achter = -(armkit.seg("hand_r").to_3x3() @ V((1, 0, 0)))
    for n, (h, naar) in enumerate(((270, (0.5728, -0.0190, 0.0)), (134, (0.5721, 0.0143, -0.0136)))):
        lo, hi = 0.034, 0.070
        for _ in range(18):                               # hoogte van de lus zo dat er 0.0715 vrij tussen de monden hangt
            w = (lo + hi) / 2
            E = Lijn(kit.polar(0.5135, 0.0292, h), (1, 0, 0), [kit.polar(0.5270, 0.029 + (w - 0.029) * 0.62, h + 3), kit.polar(0.5440, w, h + 6), kit.polar(0.5620, 0.022 + (w - 0.022) * 0.60, h + 4)],
                     naar, achter, 0.0004, uit=0.0066, in_bus=0.003, golf=golf(kit.polar(0, 1, h + 90), kit.polar(0, 1, h), 0.0005, 0.5 + 2 * n))
            lo, hi = (w, hi) if E.L < 0.0835 else (lo, w)
        alles.append(armkit.flex(zwaai(f"E_polsdraad_{h}", E.kabel(), rond(e["r"], 0.07, n + 4.0), col, zwaar, 18), e["bones"]))
        print(f"[part] 50 E{h}: vrij tussen de busmonden {E.L - 0.012:.4f}, top van de lus op r {w:.4f}")
        meet(f"E{h}", E, e["r"], "0.068 + 0.0155 (inspectie)")

    # ---- F: losse zwarte kabel, een handbreedte van de onderarm ----
    f = it["F"]
    F = Lijn(f["van"], (1, 0, 0), f["via"], f["naar"], (-1, 0, 0), 0.0006,
             golf=golf((0, 0.5, 1), (0, 1, -0.5), 0.0007, 1.6), knikken=[(0.66, (0.1, -0.75, 0.6), 0.0040, 0.0065)])
    kf = F.knik_s[0] - F.in_bus
    alles.append(armkit.tag(zwaai("F_losse_kabel", F.kabel(), rond(f["r"], 0.05, 3.1), col, rubber, 24,
        deuken=[(0.030, (0, 1, -0.5), 0.0006, 0.0030)], knikken=[(kf, (0.1, -0.75, 0.6), 0.42)]), f["bone"]))
    alles.append(armkit.tag(zwaai("F_tape", F.stuk(0.050, 0.063),
        lambda s, th: 0.00330 + 0.00028 * ((s / 0.0040 + th / math.tau) % 1.0) + 0.00008 * math.sin(3 * th + s * 900), col, rubber, 24), f["bone"]))
    for naam, (p, t), op in (("F_knelhuls", F.punt(0.0086), 1), ("F_knelhuls_eind", F.punt(F.L - 0.0086), -1)):
        alles.append(armkit.tag(knelhuls(naam, col, huls, f["r"], 0.0050, stand(p, t * op, (0, 0, 1))), f["bone"]))
    meet("F", F, f["r"], f["lengte"])

    kit.adopt(alles)
    ctx.kit.report(ctx.part)
