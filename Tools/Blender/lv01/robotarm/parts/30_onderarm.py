"""30_onderarm (v6): tong en tonghals (v5), drie ongelijke buizen die naar de pols toelopen, een kromme stang, band 2 en band 3
(strips die de bundel volgen, met boutoren), een kleine herstelklem, twee koperen leidingen, polsring A en de polskom.

Alles hangt aan bot lowerarm_r en is rechtstreeks in de bouwruimte gebouwd (elke mesh draagt zijn plaats zelf, alle
objectmatrices zijn de eenheid). De maten komen uit parts.json -> 30_onderarm en MATEN in parts/90_blockout.py.

Eigen hulpjes, omdat de kit ze niet heeft:
  Band      strip die een bundel volgt, in stukken, met omgebogen oren, hamerslagen, scheefstand en happen
  rolbuis   buis waarvan de straal verloopt, met deuken naar binnen; vloei: gladde lijn door punten voor een leiding
  veeg      buis langs een pad met een straal per punt (lasrups, ijzerdraad, leiding)
  deuk      duwt de buitenkant plaatselijk NAAR BINNEN met ruis: een ring wordt nooit groter dan zijn maat
  snij      trekt gaten en gleuven van een ring af (boolean, meteen toegepast)
  oud       kit-materiaal met dezelfde kleuren op de maat van dit deel, met roestplekken en putjes. kit.mat zelf heeft
            een rand van 4 mm: op ringen en stangen van deze maat wordt dan bijna alles bleke 'versleten rand'
"""
import math
import random

import bpy
from mathutils import Matrix, Vector, noise

import armkit
import kit

BOT = "lowerarm_r"
X1 = Vector((1, 0, 0))
SCHEEF_2, SCHEEF_3 = 4.5, 5.0        # graden: band 2 om Z (voorkant naar de pols), band 3 om Y (binnenkant naar de pols)


# ---------- hulpjes ----------
ROEST = {   # sleutel: (hoeveel, donkere roest, lichte roest)
    "roest_staal": (0.50, "#1c120c", "#602c13"),
    "roest_zwaar": (0.75, "#24150d", "#63300f"),
    "staal_grijs": (0.36, "#2a1c13", "#6b4526"),
    "messing_dof": (0.40, "#2c2412", "#3f4a2a"),
    "koper_roest": (0.45, "#2a150b", "#7a3a17"),
}


def oud(key, klein=False):
    """Kit-materiaal `key` met dezelfde kleuren, maar op de maat van dit deel (rand 1 mm in plaats van 4), en met
    roestplekken, putjes en krasjes erover. klein=True voor details dunner dan 4 mm."""
    naam = ("30_klein_" if klein else "30_") + key
    if bpy.data.materials.get(naam):
        return bpy.data.materials[naam]
    d = dict(kit.LIBRARY[key])
    d.update(edge=0.0006 if klein else 0.0011, crevice=0.004 if klein else 0.009, scale=d.get("scale", 18.0) * (5 if klein else 3.2))
    d["wear_amount"] = d.get("wear_amount", 0.4) * 1.5
    d["tint_amount"] = d.get("tint_amount", 0.0) * 0.35    # de roestkleur komt uit de vlekken hieronder, niet egaal overal
    mat = kit.worn_metal(naam, **d)
    veel, donker, licht = ROEST[key]
    tree, bsdf, _ = kit._bsdf(mat)
    N, L = tree.nodes, tree.links

    def ruis(schaal, detail, vervorm=0.0, rek=None):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = schaal, detail
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = 0.7, vervorm
        vec = N.new("ShaderNodeTexCoord").outputs["Object"]
        if rek:
            mp = N.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = rek
            L.new(vec, mp.inputs["Vector"])
            vec = mp.outputs["Vector"]
        L.new(vec, n.inputs["Vector"])
        return n.outputs["Fac"]

    def bereik(uit, van, tot, a=0.0, b=1.0):
        m = N.new("ShaderNodeMapRange")
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = van, tot
        m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = a, b
        L.new(uit, m.inputs["Value"])
        return m.outputs["Result"]

    def reken(op, x, y, klem=True):
        m = N.new("ShaderNodeMath")
        m.operation, m.use_clamp = op, klem
        for i, w in enumerate((x, y)):
            if isinstance(w, (int, float)):
                m.inputs[i].default_value = w
            else:
                L.new(w, m.inputs[i])
        return m.outputs[0]

    def meng(fac, a, b):
        m = N.new("ShaderNodeMixRGB")
        L.new(fac, m.inputs["Fac"])
        for doel, w in ((m.inputs["Color1"], a), (m.inputs["Color2"], b)):
            if isinstance(w, str):
                doel.default_value = kit.srgb(w)
            else:
                L.new(w, doel)
        return m.outputs["Color"]
    vlek = ruis(75.0 if not klein else 220.0, 9.0, 0.6)
    korrel = ruis(620.0, 5.0)
    kras = ruis(300.0, 4.0, 0.0, (0.05, 1.0, 1.0))      # krasjes in de lengte van de arm
    grens = 0.60 - 0.18 * veel
    plek = bereik(vlek, grens, grens + 0.07)
    ao = next((n for n in N if n.type == "AMBIENT_OCCLUSION"), None)
    hoek = reken("SUBTRACT", 1.0, bereik(ao.outputs["AO"], 0.35, 0.95))
    masker = reken("MULTIPLY", reken("ADD", plek, reken("MULTIPLY", hoek, bereik(korrel, 0.35, 0.55))), min(1.0, veel + 0.3))
    roestkleur = meng(bereik(korrel, 0.38, 0.66), donker, licht)
    basis = bsdf.inputs["Base Color"].links[0].from_socket
    gekrast = N.new("ShaderNodeMixRGB")
    gekrast.blend_type = "MULTIPLY"
    gekrast.inputs["Fac"].default_value = 0.55
    L.new(basis, gekrast.inputs["Color1"])
    L.new(bereik(kras, 0.35, 0.62, 0.45, 1.25), gekrast.inputs["Color2"])
    # blank gesleten randen liggen boven op de roest: het randmasker van de kit nog eens, onderbroken door korrel
    rand = reken("MULTIPLY", basis.node.inputs["Fac"].links[0].from_socket, bereik(korrel, 0.30, 0.50, 0.25, 0.95))
    masker = reken("MULTIPLY", masker, reken("SUBTRACT", 1.0, rand))
    L.new(meng(rand, meng(masker, gekrast.outputs["Color"], roestkleur), d["wear"]), bsdf.inputs["Base Color"])
    ruw = bsdf.inputs["Roughness"].links[0].from_socket
    ruwer = reken("ADD", reken("ADD", ruw, reken("MULTIPLY", masker, 0.35)), bereik(kras, 0.3, 0.7, -0.14, 0.10), True)
    L.new(ruwer, bsdf.inputs["Roughness"])
    L.new(reken("SUBTRACT", d.get("metallic", 1.0), reken("MULTIPLY", masker, 0.8)), bsdf.inputs["Metallic"])
    # putjes: roest staat iets op, met gaatjes erin
    hoogte = reken("ADD", reken("MULTIPLY", masker, bereik(korrel, 0.3, 0.7)), reken("MULTIPLY", bereik(kras, 0.3, 0.7), 0.25), False)
    bult = N.new("ShaderNodeBump")
    bult.inputs["Strength"].default_value = 0.55
    bult.inputs["Distance"].default_value = 0.00018 if klein else 0.00035
    L.new(hoogte, bult.inputs["Height"])
    L.new(bsdf.inputs["Normal"].links[0].from_socket, bult.inputs["Normal"])
    L.new(bult.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def snij(ob, messen):
    """Trekt de messen (losse, gesloten meshes) van ob af en houdt één gewone mesh over."""
    mes = kit.join(messen, "mes")
    m = ob.modifiers.new("snij", "BOOLEAN")
    m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", mes
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    nieuw = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    if len(nieuw.polygons) < 50:
        raise RuntimeError(f"snij: van {ob.name} blijft niets over; liggen de messen door elkaar?")
    ob.modifiers.clear()
    ob.data = nieuw
    bpy.data.objects.remove(mes)
    return ob


def yz(r, deg, c=(0.0, 0.0)):
    t = math.radians(deg)
    return c[0] + r * math.sin(t), c[1] + r * math.cos(t)


def punt(x, r, deg, c=(0.0, 0.0)):
    y, z = yz(r, deg, c)
    return Vector((x, y, z))


def buitenwaarts(deg):
    t = math.radians(deg)
    return Vector((0, math.sin(t), math.cos(t)))


def kader(p, richting, draai=0.0):
    """Matrix die iets dat langs +X in de oorsprong gebouwd is, op p zet met +X langs richting."""
    q = X1.rotation_difference(Vector(richting).normalized()).to_matrix().to_4x4()
    return Matrix.Translation(Vector(p)) @ q @ Matrix.Rotation(math.radians(draai), 4, "X")


def zet(ob, m):
    ob.data.transform(m)
    return ob


def langs(profiel, stap):
    """Zet tussenpunten in een profiel, zodat deuk() iets heeft om te vervormen."""
    uit = [profiel[0]]
    for (a0, r0), (a1, r1) in zip(profiel, profiel[1:]):
        n = max(1, int(round(math.hypot(a1 - a0, r1 - r0) / stap))) if min(r0, r1) > 0 else 1
        uit += [(a0 + (a1 - a0) * i / n, r0 + (r1 - r0) * i / n) for i in range(1, n + 1)]
    return uit


def deuk(ob, amp, c=(0.0, 0.0), rmin=0.0, freq=70.0, putjes=0.0, zaad=0.0):
    for v in ob.data.vertices:
        d = Vector((0, v.co.y - c[0], v.co.z - c[1]))
        r = d.length
        if r <= rmin or r < 1e-6:
            continue
        p = v.co * freq + Vector((zaad, 3.1 * zaad, -zaad))
        n = max(0.0, noise.noise(p)) * 0.8 + 0.2 * (0.5 + 0.5 * noise.noise(p * 3.3))
        k = amp * min(1.0, n * 1.3)
        if putjes:
            q = noise.noise(v.co * freq * 7.0 + Vector((9.0, zaad, 0)))
            k += putjes * max(0.0, q - 0.28) * 2.0
        v.co -= d / r * k
    return ob


def indeuken(ob, hoek, breed, diep, x, lang, c=(0.0, 0.0), rmin=0.0):
    """Eén klap: duwt het metaal rond (x, hoek) naar binnen. breed in graden, lang in meter."""
    for v in ob.data.vertices:
        y, z = v.co.y - c[0], v.co.z - c[1]
        r = math.hypot(y, z)
        if r <= rmin:
            continue
        d = (math.degrees(math.atan2(y, z)) - hoek + 180) % 360 - 180
        k = diep * math.exp(-(d / breed) ** 2 - ((v.co.x - x) / lang) ** 2) / r
        v.co.y -= y * k
        v.co.z -= z * k
    return ob


def veeg(name, pad, straal, col, mat, seg=8, dicht=False):
    pts = [Vector(p) for p in pad]
    n = len(pts)
    rf = straal if callable(straal) else (lambda i: straal)
    verts, faces, ref = [], [], None
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if (dicht or i) else p
        b = pts[(i + 1) % n] if (dicht or i < n - 1) else p
        t = (b - a).normalized()
        if ref is None:
            ref = t.orthogonal().normalized()
        ref = (ref - t * ref.dot(t)).normalized()
        w = t.cross(ref)
        r = rf(i)
        for k in range(seg):
            h = math.tau * k / seg
            verts.append(p + (ref * math.cos(h) + w * math.sin(h)) * r)
    for i in range(n if dicht else n - 1):
        j = (i + 1) % n
        for k in range(seg):
            m = (k + 1) % seg
            faces.append((i * seg + k, i * seg + m, j * seg + m, j * seg + k))
    if not dicht:
        faces.append(tuple(range(seg))[::-1])
        faces.append(tuple((n - 1) * seg + k for k in range(seg)))
    return kit.mesh(name, verts, faces, col, mat, smooth=True)


def las(name, pad, r, col, mat, dicht=False, zaad=1.0, schub=0.0017):
    """Lasrups: schubben langs het pad, nooit even dik."""
    grof, pad = [Vector(p) for p in pad], []
    for a, b in zip(grof, grof[1:] + ([grof[0]] if dicht else [])):
        n = max(1, round((b - a).length / 0.00026))
        pad += [a.lerp(b, i / n) for i in range(n)]
    if not dicht:
        pad.append(grof[-1])
    lengte, s, vorig = [], 0.0, None
    for p in pad:
        p = Vector(p)
        s += (p - vorig).length if vorig else 0.0
        lengte.append(s)
        vorig = p

    def straal(i):
        u = (lengte[i] / schub) % 1.0
        return r * (0.80 + 0.22 * abs(math.sin(math.pi * u)) ** 0.7 + 0.30 * noise.noise(Vector((lengte[i] * 260, zaad, 0))))
    return veeg(name, pad, straal, col, mat, 9, dicht)


def boog(x, r, van, tot, c=(0.0, 0.0), n=60, zwerf=0.0002):
    uit = []
    for i in range(n):
        h = van + (tot - van) * i / (n if abs(tot - van - 360) < 1e-6 else n - 1)
        dx = zwerf * noise.noise(Vector((math.sin(math.radians(h)) * 3, math.cos(math.radians(h)) * 3, x * 50)))
        uit.append(punt(x + dx, r, h, c))
    return uit


def prisma(name, poly, h, m, col, mat, afschuin=0.0003):
    """Veelhoek in het lokale YZ-vlak, h dik langs lokaal +X."""
    n = len(poly)
    verts = [(0, a, b) for a, b in poly] + [(h, a, b) for a, b in poly]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = zet(kit.mesh(name, verts, faces, col, mat), m)
    return kit.bevel(ob, afschuin, 2) if afschuin else ob


def zeskant(r):
    return [(r * math.cos(math.radians(60 * i)), r * math.sin(math.radians(60 * i))) for i in range(6)]


def klinknagel(p, n, r, h, col, mat, rng, ring=1.45, ringdik=0.0005, diep=0.0008):
    """Geslagen bolkop op een ringetje, een beetje scheef."""
    n = (Vector(n).normalized() + Vector([rng.uniform(-0.05, 0.05) for _ in range(3)])).normalized()
    plat, f = rng.uniform(0.18, 0.42), rng.uniform(0.97, 1.0)
    prof = [(-diep, 0), (-diep, r * ring), (ringdik * 0.7, r * ring), (ringdik, r * ring * 0.94), (ringdik * 0.9, r * 1.06), (ringdik * 0.9, r * f)]
    top = h - ringdik
    for i in range(1, 7):
        t = math.radians(90 * i / 6)
        prof.append((ringdik + top * math.sin(t), r * f * (plat + (1 - plat) * math.cos(t))))
    prof.append((ringdik + top, 0))
    ob = kit.lathe("nagel", prof, col, mat, 22)
    for v in ob.data.vertices:
        if v.co.x > ringdik * 1.5:
            v.co.x -= 0.10 * h * max(0.0, noise.noise(v.co * 900 + Vector((rng.random() * 50, 0, 0))))
    return zet(ob, kader(p, n, rng.uniform(0, 360)))


def gleufschroef(p, n, r, h, col, mat, rng, ring=1.45, diep=0.0008):
    m = kader(p, n, rng.uniform(0, 180))
    uit = [zet(kit.lathe("ring", [(-diep, 0), (-diep, r * ring), (0.0005, r * ring), (0.0005, 0)], col, mat, 22), m),
           zet(kit.lathe("bodem", [(0, 0), (0, r * 0.97), (h * 0.55, r * 0.97), (h * 0.55, 0)], col, mat, 22), m)]
    g = 0.17
    for s in (1, -1):
        h0 = math.asin(g)
        poly = [(s * r * math.sin(a), r * math.cos(a)) for a in [h0 + (math.pi - 2 * h0) * i / 14 for i in range(15)]]
        uit.append(prisma("kop", poly, h, m, col, mat, 0.0002))
    return uit


def wikkel(name, op, x0, x1, r, rd, slagen, col, mat, zaad=0.0, per=36):
    """IJzerdraad strak om een stang; op(x) is het hart van de stang."""
    pad = []
    for i in range(slagen * per + 1):
        s = i / per
        w = math.tau * s + zaad
        x = x0 + (x1 - x0) * s / slagen + 0.00025 * math.sin(s * 2.3 + zaad)
        pad.append(op(x) + Vector((0, math.sin(w), math.cos(w))) * (r + 0.00015 * math.sin(s * 1.7 + zaad)))
    return veeg(name, pad, rd, col, mat, 7)


def getwist(name, p, uit, schuin, rd, lang, col, mat, slagen=2.7):
    """Twee draadeinden om elkaar gedraaid, van p weg in de richting uit, met een knik naar schuin."""
    e = Vector(uit).normalized()
    s = Vector(schuin).normalized()
    q = e.cross(s).normalized()
    obs = []
    for f in (0, math.pi):
        pad = []
        for i in range(60):
            u = i / 59
            rr = rd * 1.1 + 0.0035 * max(0, u - 0.8)
            h = f + math.tau * slagen * u
            pad.append(Vector(p) + e * lang * (u - 0.3 * u * u) + s * (lang * 0.65 * u * u + rr * math.cos(h)) + q * rr * math.sin(h))
        obs.append(veeg(name, pad, rd, col, mat, 8))
    return obs


def koppeling(name, op, x0, x1, r_in, r, col, mat):
    """Busje om een dunne stang: twee kragen met een smaller lijf."""
    n = r - 0.0008
    d = (op(x1) - op(x0))
    L = d.length
    prof = [(0, r_in - 0.0004), (0, r - 0.0003), (0.0003, r), (0.0020, r), (0.0024, n), (L - 0.0032, n), (L - 0.0028, r), (L - 0.0003, r), (L, r - 0.0003), (L, r_in - 0.0004)]
    return zet(deuk(kit.lathe(name, langs(prof, 0.0009), col, mat, 32), 0.0002, rmin=r_in + 0.0004, freq=220, putjes=0.0001, zaad=x0 * 90), kader(op(x0), d))


def bus(name, p, n, r, lang, r_in, col, mat, kraag=0.0):
    """Kabelbus: buisje met bodem, open naar n; de kabel eindigt 3 mm in de bus, de bodem ligt dieper."""
    d = lang - 0.0045
    w = min(0.0004, (r - r_in) * 0.45)
    prof = [(-0.0008, 0), (-0.0008, r), (lang * 0.30, r), (lang * 0.34, r - w), (lang * 0.44, r - w), (lang * 0.48, r),
            (lang - w, r), (lang, r - w), (lang, r_in), (d, r_in), (d, 0)]
    if kraag:
        prof[1:3] = [(-0.0008, r + kraag), (0.0008, r + kraag), (0.0012, r + kraag * 0.4), (0.0013, r), (lang * 0.30, r)]
    return zet(kit.lathe(name, prof, col, mat, 32), kader(p, n))


# ---------- hulpjes van v6: banden om een bundel, buizen met verloop, leidingen ----------
def omhulling(cirkels, extra):
    """Bolle omhulling (y, z) van cirkels (y, z, r), alle stralen plus extra (uit parts/90_blockout.py)."""
    p = sorted({(round(y + (r + extra) * math.cos(t), 6), round(z + (r + extra) * math.sin(t), 6))
                for y, z, r in cirkels for t in (math.tau * i / 60 for i in range(60))})

    def half(rij):
        u = []
        for q in rij:
            while len(u) > 1 and (u[-1][0] - u[-2][0]) * (q[1] - u[-2][1]) - (u[-1][1] - u[-2][1]) * (q[0] - u[-2][0]) <= 0:
                u.pop()
            u.append(q)
        return u[:-1]
    return [Vector(q) for q in half(p) + half(p[::-1])]


def herbemonster(pts, stap, dicht=False):
    pts = list(pts) + ([pts[0]] if dicht else [])
    s = [0.0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + (b - a).length)
    n = max(4, round(s[-1] / stap))
    uit, j = [], 0
    for i in range(n if dicht else n + 1):
        d = s[-1] * i / n
        while j < len(pts) - 2 and s[j + 1] < d:
            j += 1
        uit.append(pts[j].lerp(pts[j + 1], (d - s[j]) / max(s[j + 1] - s[j], 1e-9)))
    return uit


def glad(pts, keer, dicht=False):
    for _ in range(keer):
        n = len(pts)
        pts = [p if not dicht and i in (0, n - 1) else (pts[i - 1] + p * 2 + pts[(i + 1) % n]) / 4 for i, p in enumerate(pts)]
    return pts


class Band:
    """Een strip van dik x breed die een bundel volgt. De strip bestaat uit stukken; waar een oor zit, buigen de einden van twee
    stukken naar buiten, met een spleet ertussen. xr(y, z, hoek) geeft de twee randen in X, scheefstand en happen inbegrepen."""

    def __init__(self, cirkels, ruimte, dik, xr):
        self.dik, self.xr, self.rand, self.oren = dik, xr, [], []
        h = omhulling(cirkels, ruimte + dik / 2)
        self.lijn = herbemonster(h, 0.0005, True)
        buiten = omhulling(cirkels, ruimte + dik)
        self.y, self.z = [f(q[i] for q in buiten) for i in (0,) for f in (min, max)], [f(q[1] for q in buiten) for f in (min, max)]
        self.c = Vector(((self.y[0] + self.y[1]) / 2, (self.z[0] + self.z[1]) / 2))

    def hoek(self, p):
        return math.degrees(math.atan2(p.x - self.c.x, p.y - self.c.y)) % 360

    def pad(self, van, tot, oor_van=0.0, oor_tot=0.0, spleet=0.0024):
        """Middellijn van hoek van naar hoek tot (met de klok van kit.polar mee: 0 +Z, 90 +Y), met een oor aan elk eind."""
        op = sorted(self.lijn, key=self.hoek)
        n = len(op)
        i0 = min(range(n), key=lambda i: abs((self.hoek(op[i]) - van + 180) % 360 - 180))
        lang = (tot - van) % 360 or 360
        uit = []
        for k in range(n):
            p = op[(i0 + k) % n]
            if (self.hoek(p) - van) % 360 > lang and k > 3:
                break
            uit.append(p)

        def buig(rij, hoog):                       # rij[0] is het eind met het oor
            m = rij[0]
            nr = self.normaal(rij[1] - rij[0], m)
            self.oren.append((m, nr))
            t = Vector((nr.y, -nr.x))
            if t.dot(rij[6] - m) < 0:
                t = -t
            half = spleet / 2 + self.dik / 2
            rest = [q for j, q in enumerate(rij) if j > 40 or (q - m).dot(t) > half]
            voet = m + t * half
            return [voet + nr * (hoog + self.dik / 2) * (1 - j / 14) for j in range(14)] + [voet] + rest
        if oor_van:
            uit = buig(uit, oor_van)
        if oor_tot:
            uit = buig(uit[::-1], oor_tot)[::-1]
        return glad(herbemonster(uit, 0.0005), 44 if oor_van or oor_tot else 6)

    def normaal(self, d, p):
        nr = Vector((d.y, -d.x)).normalized()
        return nr if nr.dot(p - self.c) >= 0 else -nr

    def stuk(self, naam, pad, col, mat, stap=0.0011, nx=18, hamer=None, schuif=None, dicht=False, rafel=0.0006):
        """hamer = zaad of None; schuif(s, L) verlegt de strip langs zijn normaal (voor een overlap)."""
        pts = herbemonster(pad, stap, dicht)
        n, L = len(pts), stap * len(pts)
        rng = random.Random(hamer or 1)
        slagen = [(rng.uniform(0, 1), rng.uniform(0, L), rng.uniform(0.0003, 0.0007), rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05)) for _ in range(int(L * 0.032 / 5.5e-5))]
        verts, faces, vorig = [], [], None
        for i, p in enumerate(pts):
            a = pts[(i - 1) % n] if dicht or i else p
            b = pts[(i + 1) % n] if dicht or i < n - 1 else p
            d = (b - a).normalized()
            nr = Vector((d.y, -d.x))
            if vorig is None:                      # langs het pad kijkt de normaal steeds naar dezelfde kant
                m = pts[n // 2]
                dm = pts[n // 2 + 1] - pts[n // 2 - 1]
                teken = 1 if Vector((dm.y, -dm.x)).dot(m - self.c) >= 0 else -1
                vorig = teken
            nr *= vorig
            s = i * stap
            q = p + nr * (schuif(s, L) if schuif else 0.0)
            ha = self.hoek(q)
            xa, xb = self.xr(q.x, q.y, ha)
            xa += rafel * abs(noise.noise(Vector((s * 130, 1.7, 0))))
            xb -= rafel * abs(noise.noise(Vector((s * 130, 8.7, 0))))
            uit_ = q + nr * self.dik / 2
            self.rand.append((ha, uit_, nr.copy(), xa, xb))
            for kant in (1, -1):
                for k in range(nx + 1):
                    x = xa + (xb - xa) * k / nx
                    r = kant * self.dik / 2
                    if kant > 0 and hamer:
                        dd = sorted((math.hypot(x - (xa + (xb - xa) * f), s - t), dp, k1 * (x - (xa + (xb - xa) * f)) + k2 * (s - t)) for f, t, dp, k1, k2 in slagen if abs(s - t) < 0.013)[:2]
                        if len(dd) == 2:
                            r -= min(0.0009, max(0.0, (dd[0][1] + dd[0][2]) * min(1.0, 0.15 + (dd[1][0] - dd[0][0]) / 0.0015)))
                    elif kant > 0:
                        r -= 0.00025 * max(0.0, noise.noise(Vector((x * 160, s * 160, 4.0))))
                    y, z = q + nr * r
                    verts.append((x, y, z))
        w = nx + 1

        def v(i, kant, k):
            return (i % n) * 2 * w + kant * w + k
        for i in range(n if dicht else n - 1):
            for k in range(nx):
                faces += [(v(i, 0, k), v(i, 0, k + 1), v(i + 1, 0, k + 1), v(i + 1, 0, k)), (v(i, 1, k), v(i + 1, 1, k), v(i + 1, 1, k + 1), v(i, 1, k + 1))]
            for k in (0, nx):
                faces.append((v(i, 0, k), v(i + 1, 0, k), v(i + 1, 1, k), v(i, 1, k)))
        if not dicht:
            for i in (0, n - 1):
                faces += [(v(i, 0, k), v(i, 0, k + 1), v(i, 1, k + 1), v(i, 1, k)) for k in range(nx)]
        return kit.mesh(naam, verts, faces, col, mat, smooth=True)

    def plek(self, hoek, f=0.5, op=0.0):
        """Punt op de buitenkant op deze hoek, fractie f van de breedte, op meter boven het vlak; en de normaal."""
        _, q, nr, xa, xb = max((r for r in self.rand if abs((r[0] - hoek + 180) % 360 - 180) < 3.0), key=lambda r: (r[1] - self.c).length)
        n3 = Vector((0, nr.x, nr.y))
        return Vector((xa + (xb - xa) * f, q.x, q.y)) + n3 * op, n3

    def binnen(self, p, richting):
        """Waar een straal in (y, z) vanaf p de binnenkant van de strip raakt."""
        d = Vector(richting).normalized()
        q = min((q for q in self.lijn if (q - p).dot(d) > 0), key=lambda q: abs((q - p).x * d.y - (q - p).y * d.x))
        return p + d * ((q - p).dot(d) - self.dik / 2)


def buis_op(punten, x):
    """(y, z, r) van een buis op x."""
    for a, b in zip(punten, punten[1:]):
        if a[0] <= x <= b[0] and b[0] > a[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
    raise ValueError(x)


def rolbuis(naam, pts, col, mat, seg=48, amp=0.0003, zaad=0.0, freq=70, stap=0.0014):
    """Rechte of licht geknikte buis [(x, y, z, r), ...] waarvan de straal mag veranderen; deuken en putjes gaan naar binnen."""
    as_ = (Vector(pts[-1][:3]) - Vector(pts[0][:3])).normalized()
    q = X1.rotation_difference(as_).to_matrix()
    dicht = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b[0] - a[0]) / stap))
        dicht += [tuple(a[i] + (b[i] - a[i]) * j / n for i in range(4)) for j in range(1, n + 1)]
    verts, faces = [], []
    for x, y, z, r in dicht:
        for k in range(seg):
            t = math.tau * k / seg
            d = q @ Vector((0, math.sin(t), math.cos(t)))
            p = Vector((x, y, z)) + d * r
            w = p * freq + Vector((zaad, 2.3 * zaad, -zaad))
            verts.append(p - d * (amp * max(0.0, noise.noise(w)) * 1.3 + 0.6 * amp * max(0.0, noise.noise(w * 6) - 0.25)))
    for i in range(len(dicht) - 1):
        faces += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
    faces += [tuple(range(seg))[::-1], tuple((len(dicht) - 1) * seg + k for k in range(seg))]
    return kit.mesh(naam, verts, faces, col, mat, smooth=True)


def vloei(punten, stap=0.0012):
    """Gladde lijn door de punten (Catmull-Rom), gelijkmatig herbemonsterd."""
    p = [Vector(q) for q in punten]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    uit = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(16):
            t = i / 16
            uit.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) * 0.5)
    return herbemonster(uit + [p[-2]], stap)


def op_pad(pad):
    """Functie x -> punt op een pad dat in X steeds verder loopt."""
    def op(x):
        for a, b in zip(pad, pad[1:]):
            if a.x <= x <= b.x and b.x > a.x:
                return a.lerp(b, (x - a.x) / (b.x - a.x))
        raise ValueError(x)
    return op


def staaf(naam, p0, p1, breed, x0, x1, col, mat, afschuin=0.0006):
    """Blokje plaat tussen twee punten in (y, z), van x0 tot x1."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    w = Vector((-d.y, d.x)) * breed / 2
    return prisma(naam, [tuple(q) for q in (p0 - w, p1 - w, p1 + w, p0 + w)], x1 - x0, Matrix.Translation((x0, 0, 0)), col, mat, afschuin)


def doorbout(p, as_, half, r, kop, col, m_kop, m_moer, draai=0, uitloop=0.0022):
    """Bout dwars door twee oren: kop met ring, steel, moer en een stukje draadeind. half = halve dikte van het pakket."""
    p, a = Vector(p), Vector(as_).normalized()
    ring = [(0, 0), (0, kop * 1.18), (0.0006, kop * 1.18), (0.0006, 0)]
    prof = [(-half - 0.0004, 0), (-half - 0.0004, r)]
    x = -half
    while x < half + 0.0030 + uitloop:
        prof += [(x, r), (x + 0.0003, r - 0.00025)]
        x += 0.0006
    prof.append((x, 0))
    return [zet(kit.lathe("ring", ring, col, m_moer, 28), kader(p - a * half, -a)), zet(kit.lathe("ring", ring, col, m_kop, 28), kader(p + a * half, a)),
            prisma("kop", zeskant(kop), kop * 0.75, kader(p - a * (half + 0.0004), -a, draai), col, m_kop, 0.0004),
            prisma("moer", zeskant(kop * 1.03), kop * 0.85, kader(p + a * (half + 0.0005), a, draai + 23), col, m_moer, 0.0004),
            zet(kit.lathe("steel", prof, col, m_kop, 20), kader(p, a))]


# ---------- het deel ----------
def build(ctx):
    col = ctx.col()
    rng = random.Random(30)
    deel = ctx.P["parts"][ctx.part]
    I = {i["id"]: i for i in deel["items"]}
    objs, tel = [], {}

    roest, grijs, messing = oud("roest_staal"), oud("staal_grijs"), oud("messing_dof")
    f_roest, f_zwaar, f_grijs, f_messing, f_koper = (oud(k, True) for k in ("roest_staal", "roest_zwaar", "staal_grijs", "messing_dof", "koper_roest"))

    def erbij(*obs):
        objs.extend(obs)
        return obs[0]

    def bijeen(lijst, naam, n=None):
        ob = kit.join(lijst, naam)
        if n is not None:
            ob["aantal"] = n
            tel[naam] = n
        objs.append(ob)
        return ob

    # --- tong: schijf om de pen, met sleetringen als buitenste zijvlak ---
    t = I["tong"]
    ex, R, B, zt = t["door"][0], t["r"], t["boring_r"], t["z"][1]
    zb = zt - 0.0009                                   # de sleetringen vullen de laatste 0.9 mm tot |Z| 0.0215
    prof = [(-zb, B), (-zb, R - 0.0012), (-zb + 0.0012, R)]
    prof += [(-0.0125, R), (-0.0118, R - 0.0008), (-0.0103, R - 0.0008), (-0.0096, R)]
    prof += [(0.0096, R), (0.0103, R - 0.0008), (0.0118, R - 0.0008), (0.0125, R)]
    prof += [(zb - 0.0012, R), (zb, R - 0.0012), (zb, B)]
    naar_pen = Matrix.Translation((ex, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Y")
    ob = kit.lathe("tong_schijf", langs(prof, 0.0016), col, roest, 96, closed=True)
    erbij(zet(deuk(ob, 0.0004, rmin=0.012, freq=90, putjes=0.0002), naar_pen))
    for s in (1, -1):
        a, b = s * (zb - 0.0006), s * zt
        ob = kit.lathe("tong_sleetring_" + ("binnen" if s > 0 else "buiten"),
                       [(a, B + 0.0002), (b, B + 0.0002), (b, 0.0104), (b - s * 0.0003, 0.0107), (b - s * 0.0003, 0.0113), (b, 0.0116),
                        (b, 0.0146), (b - s * 0.0004, 0.0150), (a, 0.0150)], col, f_messing, 64, closed=True)
        erbij(zet(ob, naar_pen))
    tel["sleetringen"] = 2

    # --- tonghals: van de brede schijf naar de ronde buis ---
    h = I["tonghals"]
    hx, hy = h["x"], h["y"][1]
    snedes = [(ex + 0.0088, 0.0160, 0.0196, 5), (hx[0], 0.0150, 0.0186, 5), (hx[0] + 0.004, 0.0136, 0.0166, 5),
              (hx[0] + 0.0075, 0.0125, 0.0143, 5), (hx[0] + 0.0105, hy, 0.0127, 5), (hx[0] + 0.0135, hy, hy, 5),
              (hx[0] + 0.018, hy, hy, 4.5), (hx[1], hy, hy, 4)]
    N, verts, faces = 72, [], []
    for x, ay, az, e in snedes:
        for k in range(N):
            a = math.tau * k / N
            ca, sa = math.cos(a), math.sin(a)
            verts.append((x, ay * math.copysign(abs(ca) ** (2 / e), ca), az * math.copysign(abs(sa) ** (2 / e), sa)))
    for i in range(len(snedes) - 1):
        faces += [(i * N + k, i * N + (k + 1) % N, (i + 1) * N + (k + 1) % N, (i + 1) * N + k) for k in range(N)]
    faces += [tuple(range(N))[::-1], tuple((len(snedes) - 1) * N + k for k in range(N))]
    erbij(deuk(kit.mesh("tonghals", verts, faces, col, roest, smooth=True), 0.0003, freq=110))
    # lasrups langs de schijf (waar de hals eruit komt), boven en onder, en rond de buis
    for s in (1, -1):
        pad = []
        for i in range(44):
            z = -0.0172 + 0.0344 * i / 43
            r = R - 0.0006
            y = 0.0140 + 0.0005 * noise.noise(Vector((i * 0.25, s, 0)))
            pad.append((ex + math.sqrt(r * r - y * y), s * y, z))
        erbij(las(f"las_tong_{'achter' if s > 0 else 'voor'}", pad, 0.0018, col, f_roest, zaad=s, schub=0.0019))
    erbij(las("las_hals_buis", boog(hx[1] + 0.0004, 0.0106, 0, 360, n=150), 0.0017, col, f_roest, dicht=True, zaad=4))

    # slangklem op buis 1, vlak onder de tong: houdt een oude scheur dicht (v5)
    r = I["buis_1"]["r"]
    prof = [(0.3185, r - 0.0004), (0.3185, r + 0.0009), (0.3192, r + 0.0011), (0.3250, r + 0.0011), (0.3257, r + 0.0009), (0.3257, r - 0.0004)]
    band_ = kit.lathe("slangklem", prof, col, f_grijs, 72)
    huis = kit.bevel(zet(kit.box("huis", (0.0068, 0.0036, 0.0085), col, f_grijs), Matrix.Translation((0.3221, r + 0.0019, 0.0))), 0.0005)
    m = kader((0.3221, r + 0.0020, 0.0040), (0, 0, 1), 20)
    wurm = zet(kit.lathe("wurm", [(0, 0), (0, 0.0017), (0.0022, 0.0017), (0.0022, 0)], col, f_zwaar, 18), m)
    bijeen([band_, huis, wurm] + [prisma("sleuf", [(-0.0017, s * 0.0002), (0.0017, s * 0.0002), (0.0011, s * 0.0014), (-0.0011, s * 0.0014)][::s], 0.0029, m, col, f_zwaar, 0) for s in (1, -1)],
           "slangklem")

    # ---------- v6: drie ongelijke buizen die toelopen (MATEN["buizen_onder"] van het grijze model) ----------
    B1 = [(0.3100, 0.0, 0.0, 0.0095), (0.4520, -0.0040, 0.0, 0.0095), (0.5160, -0.0065, 0.0, 0.0095)]
    B2 = [(0.3330, 0.0290, -0.0100, 0.0080), (0.4780, 0.0190, -0.0085, 0.0080), (0.5160, 0.0115, -0.0050, 0.0050)]
    B3 = [(0.3330, 0.0060, 0.0270, 0.0060), (0.4780, 0.0060, 0.0190, 0.0060), (0.5160, 0.0070, 0.0110, 0.0045)]

    def hart(b, x):
        y, z, _ = buis_op(b, x)
        return Vector((x, y, z))

    def snee(b, x):
        return Vector(buis_op(b, x)[:2])

    def deel(b, x0, x1, r_, amp=0.0):
        """De punten van een stuk buis, met een vaste straal."""
        mid = [q[0] for q in b if x0 < q[0] < x1]
        return [(x, *snee(b, x), r_) for x in [x0] + mid + [x1]]
    erbij(rolbuis("buis_1", B1, col, grijs, 64, 0.00045, 1.0, 60))
    erbij(rolbuis("buis_2", deel(B2, 0.3365, 0.4790, 0.0080), col, roest, 56, 0.00055, 7.0, 75))
    erbij(rolbuis("buis_3", deel(B3, 0.3365, 0.4790, 0.0060), col, oud("koper_roest"), 44, 0.00045, 13.0, 85))
    tel["buizen"] = 3
    naad = [hart(B1, 0.3275 + 0.180 * i / 260) + buitenwaarts(212 + 2 * noise.noise(Vector((i * 0.03, 0, 0)))) * 0.0093 for i in range(261)]
    erbij(las("las_buisnaad", naad, 0.0007, col, f_grijs, zaad=7))

    # buis 1: messing huls met stelschroef
    op1, op2, op3 = (lambda x: hart(B1, x)), (lambda x: hart(B2, x)), (lambda x: hart(B3, x))
    prof = [(0, 0.0091), (0, 0.0108), (0.0006, 0.0115), (0.0034, 0.0115), (0.0040, 0.0107), (0.0128, 0.0107), (0.0133, 0.0101), (0.0142, 0.0101), (0.0147, 0.0107),
            (0.0168, 0.0107), (0.0173, 0.0114), (0.0193, 0.0114), (0.0199, 0.0108), (0.0199, 0.0091)]
    erbij(zet(deuk(kit.lathe("messing_huls", langs(prof, 0.0011), col, messing, 60), 0.0004, rmin=0.0098, freq=120, putjes=0.0002, zaad=3), kader(op1(0.3885), op1(0.41) - op1(0.3885))))
    bijeen(gleufschroef(op1(0.3985) + buitenwaarts(196) * 0.0104, buitenwaarts(196), 0.0021, 0.0014, col, f_zwaar, rng, ring=1.25), "stelschroef")
    # buis 2: een opgeschoven mof van dik roestig staal met een las, een gerepareerde breuk
    prof = [(0, 0.0076), (0, 0.0094), (0.0008, 0.0099), (0.0118, 0.0097), (0.0125, 0.0092), (0.0125, 0.0076)]
    erbij(zet(deuk(kit.lathe("mof_buis_2", langs(prof, 0.0011), col, oud("roest_zwaar"), 48), 0.0006, rmin=0.0082, freq=130, putjes=0.0003, zaad=8), kader(op2(0.3830), op2(0.39) - op2(0.3830))))
    cc = snee(B2, 0.3957)
    erbij(las("las_mof", boog(0.3957, 0.0084, 0, 360, tuple(cc), 90), 0.0011, col, f_roest, True, 8))
    # buis 3: wartel halverwege (kraag, zeskant, kraag), op de sheet het dikke koppelstuk aan de binnenkant
    m = kader(op3(0.3960), op3(0.41) - op3(0.396))
    bijeen([zet(kit.lathe("k", langs([(0, 0.0056), (0, 0.0072), (0.0006, 0.0078), (0.0042, 0.0078), (0.0046, 0.0070), (0.0135, 0.0070), (0.0139, 0.0082), (0.0170, 0.0082), (0.0176, 0.0074), (0.0176, 0.0056)], 0.0012), col, f_koper, 40), m),
            prisma("moer", zeskant(0.0098), 0.0066, m @ Matrix.Translation((0.0056, 0, 0)), col, f_roest, 0.0007)], "wartel_buis_3")

    # na band 3: buis 2 en 3 lopen als stang door, elk met een ander verloopstuk
    erbij(rolbuis("stang_2", [(0.4785, *snee(B2, 0.4785), 0.0050), (0.5165, 0.0114, -0.00495, 0.0050)], col, grijs, 36, 0.0002, 21.0, 110))
    erbij(rolbuis("stang_3", [(0.4785, *snee(B3, 0.4785), 0.0045), (0.5165, 0.0070, 0.0109, 0.0045)], col, roest, 32, 0.0002, 27.0, 110))
    d2, d3 = op2(0.50) - op2(0.4790), op3(0.50) - op3(0.4790)
    bijeen([prisma("moer", zeskant(0.0096), 0.0056, kader(op2(0.4790), d2, 11), col, f_zwaar, 0.0008),
            zet(kit.lathe("kegel", [(0, 0), (0, 0.0078), (0.0012, 0.0078), (0.0052, 0.0060), (0.0068, 0.0060), (0.0068, 0)], col, f_roest, 36), kader(op2(0.4846), d2))], "verloop_buis_2")
    bijeen([zet(kit.lathe("huls", [(0, 0), (0, 0.0066), (0.0005, 0.0071), (0.0022, 0.0071), (0.0026, 0.0063), (0.0062, 0.0063), (0.0085, 0.0051), (0.0085, 0)], col, f_messing, 36), kader(op3(0.4788), d3))], "verloop_buis_3")
    # een zwaar knelblok op stang 3, met een klembout (het vierkante blok aan de binnenkant op de sheet)
    m = kader(op3(0.4925), d3, 31)
    blok = kit.bevel(zet(kit.box("blok", (0.0098, 0.0148, 0.0136), col, f_roest), m), 0.0011, 3)
    kant = m.to_3x3() @ Vector((0, 0, 1))
    bijeen([blok, prisma("kop", zeskant(0.0030), 0.0021, kader(m.translation + kant * 0.0066, kant, 8), col, f_grijs, 0.0004)], "knelblok_stang_3")

    # ---------- band 2: de grootste, een gehamerde strip in drie stukken om de bundel ----------
    k = I["band_2"]
    (bx0, bx1), dik = k["x"], k["dik"]
    steun = [(0.032, -0.021, 0.011), (0.032, 0.022, 0.011), (-0.0095, -0.022, 0.009), (-0.0095, 0.023, 0.009)]
    bundel = [buis_op(b, x) for b in (B1, B2, B3) for x in (bx0, bx1)]
    sch2, yr = math.tan(math.radians(SCHEEF_2)), k["y"][1]

    def rand_2(y, z, h):
        s = sch2 * (yr - y)                            # voorkant naar de pols toe: weg van de elleboog
        b = 0.0315 + 0.0010 * math.sin(math.radians(2 * h + 40))
        hap = 0.0045 * math.exp(-(((h - 232 + 180) % 360 - 180) / 6.5) ** 2)
        hap2 = 0.0030 * math.exp(-(((h - 150 + 180) % 360 - 180) / 5.0) ** 2)
        return bx0 + s + hap, bx0 + s + b - hap2
    b2 = Band(bundel + steun, 0.003, dik, rand_2)
    ho, ha_ = b2.hoek(Vector((sum(q.x for q in b2.lijn) / len(b2.lijn), b2.z[0]))), b2.hoek(Vector((b2.y[1], sum(q.y for q in b2.lijn) / len(b2.lijn))))
    zoom, lap = 206.0, 0.0125                          # hoek waar de strip overlapt, en hoe lang

    def trede(s):                                      # 1 in de overlap, naar 0 over 5 mm
        t = min(1.0, max(0.0, (s - lap) / 0.005))
        return 1 - t * t * (3 - 2 * t)
    g = math.degrees(lap / 2 / 0.036)
    p1 = b2.pad(ho, zoom + g, oor_van=k["oren"]["steken_uit"])
    p2 = b2.pad(zoom - g, ha_, oor_tot=k["oren"]["steken_uit"])
    p3 = b2.pad(ha_, ho, oor_van=k["oren"]["steken_uit"], oor_tot=k["oren"]["steken_uit"])
    erbij(kit.bevel(b2.stuk("band_2_kort", p1, col, roest, hamer=5, schuif=lambda s, L: -0.0021 * trede(L - s)), 0.0008, 3))
    ob = b2.stuk("band_2_voor", p2, col, roest, hamer=6, schuif=lambda s, L: 0.0019 * trede(s))
    kit.bevel(ob, 0.0008, 3)

    def boor(b, h, f, r_, diep=0.012):
        p, n = b.plek(h, f)
        return zet(kit.lathe("mes", [(-diep, 0), (-diep, r_), (0.003, r_), (0.003, 0)], col, f_zwaar, 28), kader(p, n))
    b2.stuk("maat", p3, col, roest, stap=0.002)        # alleen om rand te vullen voor plek(); meteen weer weg
    bpy.data.objects.remove(bpy.data.objects["maat"])
    erbij(snij(ob, [boor(b2, 318, 0.70, 0.0026), boor(b2, 258, 0.68, 0.0029), boor(b2, 283, 0.34, 0.0020), boor(b2, 12, 0.30, 0.0021)]))
    ob = kit.bevel(b2.stuk("band_2_achter", p3, col, roest, hamer=7), 0.0008, 3)
    erbij(snij(ob, [boor(b2, 122, 0.30, 0.0024)]))
    tel["stukken band 2"] = 3

    def nagels(b, plekken, naam, mat):
        lijst = []
        for h, f, r_, soort in plekken:
            p, n = b.plek(h, f, -0.0004)
            if soort == "nagel":
                lijst.append(klinknagel(p, n, r_, r_ * 0.80, col, mat, rng, ring=1.5, ringdik=0.0007))
            elif soort == "gleuf":
                lijst += gleufschroef(p, n, r_, r_ * 0.62, col, f_grijs, rng, ring=1.45)
            else:                                      # zeskantbout op een ring
                lijst += [zet(kit.lathe("ring", [(-0.0008, 0), (-0.0008, r_ * 1.45), (0.0008, r_ * 1.4), (0.0008, 0)], col, f_zwaar, 28), kader(p, n)),
                          prisma("kop", zeskant(r_), r_ * 0.72, kader(p + n * 0.0006, n, 17 * h), col, f_grijs, 0.0004)]
        bijeen(lijst, naam, len(plekken))
    nagels(b2, [(zoom + 1, 0.24, 0.0024, "nagel"), (zoom - 1, 0.76, 0.0027, "nagel")], "nagels_overlap", f_zwaar)
    nagels(b2, [(156, 0.42, 0.0030, "nagel"), (112, 0.74, 0.0026, "nagel"), (128, 0.68, 0.0033, "bout"), (345, 0.40, 0.0031, "nagel"), (30, 0.66, 0.0028, "gleuf"), (62, 0.38, 0.0025, "nagel")],
           "klinknagels_band_2", f_zwaar)

    def oorplek(b, kant, hoog):
        """Midden van het oor: (punt, as door de oren), op `hoog` boven de buitenkant van de strip."""
        m, nr = max(b.oren, key=lambda q: q[0].x if kant == "achter" else -q[0].y)
        y, z = m + nr * (b.dik / 2 + hoog)
        xa, xb = b.xr(y, z, b.hoek(Vector((y, z))))
        as_ = Vector((0, -nr.y, nr.x))
        return (lambda f: Vector((xa + (xb - xa) * f, y, z))), (as_ if as_.z + as_.y > 0 else -as_)
    half = 0.0012 + dik
    op, as_ = oorplek(b2, "achter", 0.0030)
    bijeen(doorbout(op(0.26), as_, half, 0.0019, 0.0034, col, f_grijs, f_zwaar, 5) + doorbout(op(0.74), -as_, half, 0.0016, 0.0028, col, f_messing, f_roest, 31, 0.0034), "oorbouten_band_2_achter", 2)
    op, as_ = oorplek(b2, "buiten", 0.0029)
    bijeen(doorbout(op(0.47), as_, half, 0.0022, 0.0039, col, f_zwaar, f_grijs, 12, 0.0030), "oorbout_band_2_buiten", 1)

    # hoe de buizen erin vastzitten: een plaat om de drie buizen, vier blokjes naar de strip, lassen, en stoppen op buis 2 en 3
    xp = 0.3485
    plaat = prisma("bundelplaat", [tuple(q) for q in omhulling([buis_op(b, xp) for b in (B1, B2, B3)], 0.0024)], 0.0040, Matrix.Translation((xp, 0, 0)), col, roest, 0.0006)
    erbij(snij(plaat, [zet(kit.lathe("mes", [(-0.004, 0), (-0.004, 0.0040), (0.009, 0.0040), (0.009, 0)], col, f_zwaar, 32), Matrix.Translation((xp, 0.0128, 0.0050)))]))
    for i, (b, doel, breed, x0, x1) in enumerate(((B2, steun[0], 0.0088, 0.3400, 0.3560), (B2, steun[1], 0.0075, 0.3440, 0.3545), (B1, steun[2], 0.0100, 0.3440, 0.3590), (B1, steun[3], 0.0080, 0.3450, 0.3600))):
        p = snee(b, xp)
        d = (Vector(doel[:2]) - p).normalized()
        rb = buis_op(b, xp)[2]
        eind = b2.binnen(p, d)
        erbij(staaf(f"steunblok_{i}", p + d * (rb - 0.0010), eind + d * 0.0006, breed, x0, x1, col, (f_roest, f_grijs, f_zwaar, f_roest)[i], 0.0008))
        w = Vector((-d.y, d.x)) * breed / 2
        for q, z_ in ((p + d * (rb + 0.0004), 1), (eind - d * 0.0002, 2)):
            erbij(las(f"las_steun_{i}_{z_}", [Vector((x1 + 0.0002, *(q + w * t))) for t in (-1, -0.4, 0.3, 1)], 0.0012, col, f_roest, zaad=30 + 3 * i + z_))
    for n, b, r_ in ((1, B1, 0.0095), (2, B2, 0.0080), (3, B3, 0.0060)):
        cc = tuple(snee(b, xp + 0.0042))
        erbij(las(f"las_plaat_buis_{n}", boog(xp + 0.0044, r_ + 0.0003, 20 * n, 20 * n + 360, cc, 110), 0.0013, col, f_roest, True, 60 + n))
    bijeen([prisma("stop", zeskant(0.0066), 0.0034, kader(op2(0.3334), op2(0.34) - op2(0.3334), 9), col, f_messing, 0.0006),
            zet(kit.lathe("flens", [(0, 0), (0, 0.0089), (0.0022, 0.0089), (0.0022, 0)], col, f_zwaar, 40), kader(op2(0.3358), op2(0.34) - op2(0.3334)))], "stop_buis_2")
    bijeen([zet(kit.lathe("dop", [(0, 0), (0, 0.0052), (0.0012, 0.0068), (0.0040, 0.0068), (0.0040, 0)], col, f_roest, 32), kader(op3(0.3336), op3(0.34) - op3(0.3336)))], "dop_buis_3")

    # ---------- band 3: kleiner, een oor buiten, twee gaten, scheef om Y ----------
    k = I["band_3"]
    (cx0, cx1), dik3 = k["x"], k["dik"]
    b3c = [buis_op(b, x) for b in (B1, B2, B3) for x in (cx0, cx1)]
    sch3 = math.tan(math.radians(SCHEEF_3))

    def rand_3(y, z, h):
        s = sch3 * (z - 0.005)                         # binnen lager, buiten hoger, zoals op het vooraanzicht van de sheet
        b = 0.0225 + 0.0004 * math.sin(math.radians(2 * h))
        hap = 0.0016 * math.exp(-(((h - 262 + 180) % 360 - 180) / 5.0) ** 2)
        m_ = (cx0 + cx1) / 2 + s
        return m_ - b / 2, m_ + b / 2 - hap
    b3 = Band(b3c, 0.003, dik3, rand_3)
    ho3 = b3.hoek(Vector((sum(q.x for q in b3.lijn) / len(b3.lijn), b3.z[0])))
    p = b3.pad(ho3, ho3 - 0.01, oor_van=k["oren"]["steekt_uit"], oor_tot=k["oren"]["steekt_uit"], spleet=0.0010)
    ob = kit.bevel(b3.stuk("band_3", p, col, grijs, hamer=11, nx=14, rafel=0.0003), 0.0008, 3)
    erbij(snij(ob, [boor(b3, 254, 0.48, 0.0033), boor(b3, 292, 0.52, 0.0031), boor(b3, 146, 0.55, 0.0024)]))
    tel["gaten band 3"] = 3
    nagels(b3, [(254, 0.48, 0.0036, "bout")], "bout_band_3", f_zwaar)
    nagels(b3, [(203, 0.26, 0.0022, "nagel"), (322, 0.62, 0.0026, "nagel"), (8, 0.45, 0.0023, "gleuf"), (112, 0.34, 0.0026, "nagel"), (163, 0.24, 0.0021, "nagel")], "klinknagels_band_3", f_roest)
    op, as_ = oorplek(b3, "buiten", 0.0025)
    bijeen(doorbout(op(0.5), -as_, 0.0007 + dik3, 0.0019, 0.0033, col, f_messing, f_zwaar, 20, 0.0026), "oorbout_band_3", 1)
    xq = 0.4640
    plaat = prisma("bandschot_3", [tuple(q) for q in omhulling([buis_op(b, xq) for b in (B1, B2, B3)], 0.0036)], 0.0034, Matrix.Translation((xq, 0, 0)), col, f_zwaar, 0.0005)
    erbij(snij(plaat, [zet(kit.lathe("mes", [(-0.004, 0), (-0.004, q[2]), (0.009, q[2]), (0.009, 0)], col, f_zwaar, 28), Matrix.Translation((xq, q[0], q[1]))) for q in ((0.0075, 0.0045, 0.0034), (0.0165, 0.0090, 0.0021))]))
    for n, b, r_ in ((1, B1, 0.0095), (2, B2, 0.0080), (3, B3, 0.0060)):
        erbij(las(f"las_schot_buis_{n}", boog(xq + 0.0036, r_ + 0.0002, 0, 360, tuple(snee(b, xq + 0.0036)), 90), 0.0010, col, f_roest, True, 70 + n))

    # ---------- kromme stang aan de voorkant: gelast in band 2 en op de bovenrand van band 3 ----------
    xk = rand_3(-0.0195, -0.006, 270)[0]
    krom = vloei([(0.3440, -0.0158, -0.0085), (0.3560, -0.0178, -0.0070), (0.3720, -0.0218, -0.0085), (0.3900, -0.0240, -0.0090), (0.4250, -0.0222, -0.0080), (xk + 0.0010, -0.0196, -0.0060)])
    kop_ = op_pad(krom)
    erbij(veeg("kromme_stang", krom, lambda i: 0.0030 * (1 - 0.07 * max(0, noise.noise(Vector((i * 0.35, 2, 0))))), col, f_zwaar, 20))
    erbij(las("las_stang_band_3", boog(xk - 0.0002, 0.0032, 0, 360, tuple(kop_(xk).yz), 50), 0.0011, col, f_roest, True, 77))
    erbij(las("las_stang_steun", [(0.3455, -0.0135, -0.0100), (0.3480, -0.0140, -0.0095), (0.3520, -0.0148, -0.0085), (0.3560, -0.0152, -0.0085)], 0.0016, col, f_roest, zaad=78))
    erbij(koppeling("koppeling_kromme_stang", kop_, 0.3960, 0.4065, 0.0030, 0.0050, col, f_grijs))
    bijeen([wikkel("w", kop_, 0.4280, 0.4365, 0.0032, 0.0005, 9, col, f_zwaar, 1.0)] +
           getwist("w", kop_(0.4320) + buitenwaarts(228) * 0.0032, buitenwaarts(222), (1, 0, 0.3), 0.0005, 0.0070, col, f_zwaar), "ijzerdraad_kromme_stang")

    # ---------- herstelklem: een slangklem om buis 1 en 2 samen, op een rubberen vulblokje ----------
    hx0, hx1 = I["herstelklem"]["x"]
    xm = (hx0 + hx1) / 2
    hk = Band([buis_op(b, x) for b in (B1, B2) for x in (hx0, hx1)], 0.0, 0.0012, lambda y, z, h: (hx0 + 0.05 * (y - 0.01), hx1 + 0.05 * (y - 0.01)))
    c1, c2 = snee(B1, xm), snee(B2, xm)
    erbij(staaf("vulblokje", c1.lerp(c2, 0.30), c1.lerp(c2, 0.76), 0.0150, hx0 - 0.0022, hx1 + 0.0026, col, kit.mat("rubber_oud"), 0.0012))
    ob = hk.stuk("herstelklem_band", hk.pad(0, 0), col, grijs, stap=0.0009, nx=5, dicht=True, rafel=0.0)
    kit.bevel(ob, 0.0002, 2)
    # het vlakke stuk aan de buitenkant tussen de twee buizen: daar zit het slot
    dn = Vector((c1.y - 0.0095 - (c2.y - 0.0080), -(c1.x - c2.x))).normalized()
    if dn.y > 0:
        dn = -dn
    sl = min((q for q in hk.rand if 0.35 < (q[1].x - c1.x) / (c2.x - c1.x) < 0.65), key=lambda q: abs((q[1].x - c1.x) / (c2.x - c1.x) - 0.5))
    e, voet = Vector((0, sl[2].x, sl[2].y)), Vector((xm, sl[1].x, sl[1].y))
    lg = Vector((0, e.z, -e.y))
    if lg.y > 0:
        lg = -lg                                       # de kop van de schroef wijst naar voor
    basis = Matrix(((1, 0, 0, 0), (0, e.y, lg.y, 0), (0, e.z, lg.z, 0), (0, 0, 0, 1)))

    def lok(h, l):
        return Matrix.Translation(voet + e * h + lg * l) @ basis

    def om_worm(l):
        return kader(voet + e * 0.0035 + lg * l, lg, 13)
    slotje = [kit.bevel(zet(kit.box("zadel", (0.0100, 0.0030, 0.0130), col, f_grijs), lok(0, 0)), 0.0005, 2)]
    boogje = [(0.0044, -0.0030)] + [(0.0044 * math.cos(math.pi * i / 16), 0.0035 * math.sin(math.pi * i / 16)) for i in range(17)] + [(-0.0044, -0.0030)]
    n = len(boogje)
    verts = [lok(0.0035, l) @ Vector((a, b, 0)) for l in (-0.0055, 0.0055) for a, b in boogje]
    slotje.append(kit.bevel(kit.mesh("tunnel", verts, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], col, f_grijs), 0.0005, 2))
    slotje.append(zet(kit.lathe("worm", [(0, 0), (0, 0.0021), (0.0005, 0.0026), (0.0010, 0.0026), (0.0014, 0.0021), (0.0040, 0.0021), (0.0040, 0)], col, f_zwaar, 28), om_worm(-0.0072)))
    slotje.append(zet(kit.lathe("kraag", [(0, 0), (0, 0.0037), (0.0016, 0.0037), (0.0016, 0)], col, f_zwaar, 32), om_worm(0.0053)))
    slotje.append(prisma("kop", zeskant(0.0035), 0.0033, om_worm(0.0068), col, f_zwaar, 0.0003))
    for s in (1, -1):
        helft = [(s * 0.0005, -0.0030), (s * 0.0005, 0.0030), (s * 0.0018, 0.0029), (s * 0.0033, 0.0), (s * 0.0018, -0.0029)]
        slotje.append(prisma("kop", helft[::s], 0.0015, om_worm(0.0100), col, f_zwaar, 0.0002))
    bijeen(slotje, "herstelklem_wormslot", 1)
    # sleufjes in de band en de staart die onder het huis uit komt
    sleuf = []
    for l in (-0.0085, -0.0112, 0.0085):
        sleuf.append(zet(kit.box("mes", (0.0058, 0.0050, 0.0012), col, f_zwaar), lok(0, l)))
    erbij(snij(ob, sleuf))
    verts, faces, N_ = [], [], 26
    for i in range(N_):
        l, h_ = -0.0040 - 0.0190 * i / (N_ - 1), 0.0002 + 0.0052 * (i / (N_ - 1)) ** 1.8
        t_ = max(0, i - 21) * 0.0006
        verts += [lok(h_ + dh, l) @ Vector((dx, 0, 0)) for dx, dh in ((-0.0038 + t_, 0), (0.0038 - t_, 0), (0.0038 - t_, 0.0010), (-0.0038 + t_, 0.0010))]
    for i in range(N_ - 1):
        faces += [(4 * i + q, 4 * i + (q + 1) % 4, 4 * i + 4 + (q + 1) % 4, 4 * i + 4 + q) for q in range(4)]
    faces += [(3, 2, 1, 0), tuple(4 * (N_ - 1) + q for q in range(4))]
    erbij(kit.mesh("herstelklem_staart", verts, faces, col, grijs, smooth=True))

    # ---------- polsring A met dwarsplaat ----------
    k = I["polsring_A"]
    (x0, x1), (ri, ru) = k["x"], k["r"]
    prof = [(x0, ri), (x0, ru - 0.0010), (x0 + 0.0003, ru - 0.0003), (x0 + 0.0010, ru), (x1 - 0.0020, ru), (x1, ru - 0.0020), (x1, ri)]
    ob = kit.lathe("polsring_A", langs(prof, 0.0011), col, roest, 110, closed=True)
    deuk(ob, 0.0006, (0, 0), ru - 0.0030, 100, 0.0003, zaad=3)
    indeuken(ob, 176, 9, 0.0011, x0, 0.006, (0, 0), ru - 0.0030)
    indeuken(ob, 152, 8, 0.0008, x1, 0.005, (0, 0), ru - 0.0030)
    e_ = buitenwaarts(215)
    mes = zet(kit.box("mes", (0.0060, 0.0100, 0.0040), col, f_zwaar), Matrix.Translation(punt((x0 + x1) / 2 + 0.0006, 0.0200, 215)) @ Matrix(((1, 0, 0, 0), (0, e_.y, e_.z, 0), (0, e_.z, -e_.y, 0), (0, 0, 0, 1))) @ Matrix.Rotation(0.09, 4, "Y"))
    erbij(snij(ob, [mes]))
    lijst = []
    for i, (h, r_) in enumerate(((16, 0.0030), (71, 0.0027), (111, 0.0031), (194, 0.0032), (243, 0.0028), (309, 0.0030))):
        p, n_ = punt((x0 + x1) / 2 + rng.uniform(-0.0008, 0.0008), ru - 0.0005, h), buitenwaarts(h)
        if i == 3:                                     # een bout met een ring in plaats van de verloren nagel
            lijst += [zet(kit.lathe("ring", [(-0.0008, 0), (-0.0008, 0.0045), (0.0007, 0.0044), (0.0007, 0)], col, f_zwaar, 28), kader(p, n_)), prisma("kop", zeskant(r_), 0.0019, kader(p + n_ * 0.0005, n_, 20), col, f_grijs, 0.0004)]
        else:
            lijst.append(klinknagel(p, n_, r_, 0.0021, col, f_zwaar if i % 2 else f_roest, rng, ring=1.4, ringdik=0.0007))
    bijeen(lijst, "klinknagels_polsring_A", 6)
    xd = x0 + 0.0022
    erbij(deuk(kit.lathe("dwarsplaat", langs([(xd, 0), (xd, ri + 0.0008), (xd + 0.0040, ri + 0.0008), (xd + 0.0040, 0)], 0.0012), col, grijs, 72), 0.0002, rmin=0.004, freq=140, putjes=0.0002))
    erbij(las("las_dwarsplaat", boog(xd - 0.0002, ri - 0.0003, 0, 360, n=140), 0.0010, col, f_roest, True, 90))
    erbij(las("las_buis_1_plaat", boog(xd - 0.0003, 0.0098, 0, 360, tuple(snee(B1, xd)), 100), 0.0013, col, f_roest, True, 91))
    bijeen([prisma("m", zeskant(0.0062), 0.0030, kader(op3(xd - 0.0030), X1, 14), col, f_grijs, 0.0005)], "moer_stang_3")
    erbij(las("las_stang_2_plaat", boog(xd - 0.0003, 0.0053, 0, 360, tuple(snee(B2, xd)), 60), 0.0011, col, f_roest, True, 92))

    # ---------- koperen leidingen: achter van band 2 over band 3 naar de dwarsplaat, buiten van band 3 naar de dwarsplaat ----------
    f_leiding = oud("koper_roest", True)
    zp, zn = b3.plek(100, 0.5, 0.0036)
    l1 = vloei([(0.3560, 0.0262, -0.0275), (0.3690, 0.0285, -0.0282), (0.3900, 0.0340, -0.0280), (0.4150, 0.0385, -0.0235), (0.4400, 0.0395, -0.0135), zp - X1 * 0.006, zp + X1 * 0.006,
                (0.4860, 0.0345, 0.0005), (0.4960, 0.0285, 0.0030), (0.5060, 0.0195, 0.0036), (0.5165, 0.0144, 0.0032)])
    bp, bn = b3.plek(222, 0.70, 0.0030)
    l2 = vloei([bp - X1 * 0.0040, bp + X1 * 0.0035, (0.4860, -0.0075, -0.0248), (0.4960, -0.0020, -0.0258), (0.5055, 0.0015, -0.0200), (0.5165, 0.0024, -0.0142)])
    for naam, pad, z_ in (("leiding_achter", l1, 3.0), ("leiding_buiten", l2, 9.0)):
        ob = veeg(naam, pad, lambda i, z_=z_: 0.0030 * (1 - 0.10 * max(0, noise.noise(Vector((i * 0.22, z_, 0))))), col, f_leiding, 20)
        erbij(ob)
    o1, o2 = op_pad(l1), op_pad(l2)
    erbij(koppeling("busje_achter_1", o1, 0.3980, 0.4080, 0.0030, 0.0053, col, f_koper), koppeling("busje_achter_2", o1, 0.4875, 0.4965, 0.0030, 0.0056, col, f_koper),
          koppeling("busje_buiten", o2, 0.4865, 0.4970, 0.0030, 0.0055, col, f_roest))
    bijeen([prisma("m", zeskant(0.0058), 0.0044, kader(o1(0.3760), o1(0.3804) - o1(0.3760), 9), col, f_grijs, 0.0005)], "moer_leiding_achter")
    tel["leidingen"], tel["busjes op leidingen"] = 2, 3
    # zadel op band 3 en een beugel in band 2 houden de achterste leiding; de buitenste zit in een wartelblok op band 3
    dw = zn.cross(X1)
    z0_ = zp - zn * 0.0036
    voeten = [kit.bevel(zet(kit.box("voet", (0.0074, 0.0016, 0.0052), col, f_roest), Matrix.Translation(z0_ + zn * 0.0004 + dw * s * 0.0062) @ Matrix(((1, 0, 0, 0), (0, zn.y, dw.y, 0), (0, zn.z, dw.z, 0), (0, 0, 0, 1)))), 0.0004) for s in (1, -1)]
    bijeen([zet(kit.lathe("boog", [(-0.0037, 0.0027), (-0.0037, 0.0043), (0.0037, 0.0043), (0.0037, 0.0027)], col, f_roest, 32, closed=True), kader(zp, o1(zp.x + 0.003) - o1(zp.x - 0.003)))] + voeten +
           gleufschroef(z0_ + zn * 0.0010 + dw * 0.0066, zn, 0.0018, 0.0012, col, f_zwaar, rng, ring=1.1) + gleufschroef(z0_ + zn * 0.0010 - dw * 0.0066, zn, 0.0018, 0.0012, col, f_grijs, rng, ring=1.1), "zadel_leiding_achter")
    p = o1(0.3585).yz
    eind = b2.binnen(p, (0.15, -1))
    bijeen([zet(kit.lathe("oog", [(-0.0032, 0.0027), (-0.0032, 0.0045), (0.0032, 0.0045), (0.0032, 0.0027)], col, f_roest, 28, closed=True), Matrix.Translation((0.3585, *p))),
            staaf("voet", p + Vector((0.0006, -0.0036)), eind + Vector((0.0001, -0.0008)), 0.0060, 0.3560, 0.3612, col, f_roest, 0.0004)], "beugel_leiding_achter")
    m = Matrix.Translation(bp - bn * 0.0002) @ Matrix(((1, 0, 0, 0), (0, bn.y, bn.z, 0), (0, bn.z, -bn.y, 0), (0, 0, 0, 1)))
    bijeen([kit.bevel(zet(kit.box("blok", (0.0092, 0.0074, 0.0094), col, f_roest), m), 0.0010, 3), prisma("kop", zeskant(0.0029), 0.0020, kader(bp + bn * 0.0034, bn, 10), col, f_zwaar, 0.0004),
            prisma("moer", zeskant(0.0048), 0.0032, kader(bp + X1 * 0.0044, X1, 5), col, f_roest, 0.0004)], "wartelblok_leiding_buiten")

    # ---------- kabelbussen ----------
    p = Vector((0.464, 0.024, 0.016))
    n_ = min(b3.rand, key=lambda q: (q[1] - Vector(p.yz)).length)
    print(f"[report] bus C_eind: voet {1000 * (Vector(p.yz) - n_[1]).dot(n_[2]):.1f} mm boven de strip van band 3")
    ric = Vector((0, n_[2].x, n_[2].y))
    erbij(bus("bus_C_eind", p, ric, 0.005, 0.008, 0.00462, col, f_messing, 0.0009))
    erbij(bus("bus_F", (0.362, 0.034, -0.014), (0.82, 0.49, -0.29), 0.004, 0.008, 0.0036, col, f_messing, 0.0007))
    fr = Vector((0.0070, 0.0400, -0.0040)).normalized()
    pf = Vector((0.506, 0.016, -0.006))
    erbij(bus("bus_F_eind", pf, fr, 0.004, 0.008, 0.0036, col, f_messing, 0.0007))
    erbij(prisma("lip_bus_F", [(0.0150, -0.0095), (0.0205, -0.0088), (0.0208, -0.0035), (0.0152, -0.0025)], 0.0044, Matrix.Translation((0.5093, 0, 0)), col, f_roest, 0.0004))
    for h, naam in ((200, "200"), (340, "340")):
        p, n_ = b2.plek(h, 1.0, -(dik + 0.0024))
        p.x -= 0.0022
        erbij(bus(f"bus_D_{naam}", p, X1, 0.003, 0.006, 0.0022, col, f_messing))
        erbij(las(f"las_bus_D_{naam}", [p + X1 * 0.0012 + n_ * 0.0024 + n_.cross(X1) * t for t in (-0.0026, 0, 0.0026)], 0.0007, col, f_roest, zaad=h))
        print(f"[report] bus D_{naam}: voet ({p.x:.4f}, {p.y:.4f}, {p.z:.4f}), richting +X")
        erbij(bus(f"bus_D_eind_{naam}", punt(x0, 0.0200, h), -X1, 0.003, 0.006, 0.0022, col, f_messing))
    for h in (270, 134):
        erbij(bus(f"bus_E_{h}", punt(x0 + 0.0012, ru + 0.0021, h), X1, 0.0025, 0.006, 0.0019, col, f_messing))
        erbij(las(f"las_bus_E_{h}", [punt(x0 + 0.0012 + 0.0011 * j, ru + 0.0001, h + 5.0) for j in range(6)], 0.0006, col, f_roest, False, 34 + h))
    tel["bussen"] = 9

    # ---------- polskom: smal en donker, met een steel uit de dwarsplaat ----------
    k = I["polskom"]
    (x0, x1), ru = k["x"], k["r_uit"]
    px, rb = ctx.P["stations"]["pols"], 0.0125
    donker_ = kit.worn_metal("30_kom_roest_zwaar", base="#1d1713", rough=0.55, metallic=0.8, wear="#5a4a3c", wear_amount=0.35, grime=0.9, tint="#3a2012", tint_amount=0.5, scale=90.0, edge=0.0010, crevice=0.009)
    prof = [(xd + 0.0036, 0), (xd + 0.0036, 0.0110), (x0 - 0.0012, 0.0110), (x0, ru - 0.0008), (x0 + 0.0008, ru), (x0 + 0.0040, ru), (x0 + 0.0045, ru - 0.0009), (x0 + 0.0057, ru - 0.0009), (x0 + 0.0062, ru),
            (x1 - 0.0040, ru), (x1 - 0.0035, ru - 0.0012), (x1 - 0.0008, ru - 0.0012), (x1, ru - 0.0020)]
    prof = langs(prof, 0.0012)
    h0 = math.acos((px - x1) / rb)
    prof += [(px - rb * math.cos(h0 * (1 - i / 14)), rb * math.sin(h0 * (1 - i / 14))) for i in range(15)]
    prof[-1] = (px - rb, 0)
    ob = kit.lathe("polskom", prof, col, donker_, 80)
    for v in ob.data.vertices:                         # alleen de buitenkant deuken: het bolvlak blijft zuiver
        rr = math.hypot(v.co.y, v.co.z)
        if rr > ru - 0.0009:
            v.co.yz = v.co.yz * (1 - 0.0004 * max(0, noise.noise(v.co * 160)) / rr)
    erbij(ob)
    erbij(las("las_kom", boog(xd + 0.0042, 0.0112, 0, 360, n=110), 0.0010, col, f_roest, True, 33))

    kit.adopt(objs)
    armkit.tag(objs, BOT)
    kit.report(ctx.part)
    print("[report] aantallen: " + ", ".join(f"{n} {v}" for n, v in tel.items()))
    for n in ("band_2", "band_3"):
        e = kit.extent([o for o in objs if o.name.startswith(n)])
        print(f"[report] {n}: X {e['min'][0]:.4f} tot {e['max'][0]:.4f}, Y {e['min'][1]:.4f} tot {e['max'][1]:.4f}, Z {e['min'][2]:.4f} tot {e['max'][2]:.4f}")
    slecht = [p for _, p in kit._eval_points(objs) if math.hypot(p.x - ex, p.y) > 0.0363 and p.x > ex and -p.y > 0.52 * (p.x - ex) + 1e-5]
    vrij = min((0.52 * (p.x - ex) + p.y, tuple(p)) for _, p in kit._eval_points(objs) if p.x > bx0 - 0.001)
    zij = max(abs(p.z) for _, p in kit._eval_points(objs) if math.hypot(p.x - ex, p.y) < 0.055)
    print(f"[report] buigkantregel: {len(slecht)} punten erover; vanaf band 2 minstens {1000 * vrij[0]:.1f} mm vrij, op X {vrij[1][0]:.4f} Y {vrij[1][1]:.4f}; grootste |Z| binnen 0.055 van de elleboog: {zij:.4f}")
    for xq in (0.385, 0.420, 0.440, 0.495):            # lucht tussen de drie buizen
        q = [buis_op(b, xq) for b in (B1, B2, B3)]
        print(f"[report] X {xq:.3f}: lucht buis 1-2 {1000 * (math.dist(q[0][:2], q[1][:2]) - q[0][2] - q[1][2]):.1f}, 1-3 {1000 * (math.dist(q[0][:2], q[2][:2]) - q[0][2] - q[2][2]):.1f}, "
              f"2-3 {1000 * (math.dist(q[1][:2], q[2][:2]) - q[1][2] - q[2][2]):.1f} mm")
