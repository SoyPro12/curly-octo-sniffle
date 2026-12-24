"""30_onderarm: tong, tonghals, draagbuis, zijstangen, drie dunne stangen, klem 2 (gehamerd) en 3 (slangklem), een spalk, polsklem A en B, polskegel, polskom.

Alles hangt aan bot lowerarm_r en is rechtstreeks in de bouwruimte gebouwd (elke mesh draagt zijn plaats zelf, alle
objectmatrices zijn de eenheid). De getallen komen uit parts.json -> 30_onderarm.

Eigen hulpjes, omdat de kit ze niet heeft:
  poolblok  massief ringstuk uit cellen (straal x hoek) met doorlopende openingen en een geprofileerde buitenwand
  veeg      buis langs een pad met een straal per punt (lasrups, ijzerdraad, kromme stang)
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


def bramen(name, x0, x1, r, plekken, col, mat, c=(0.0, 0.0)):
    """Messen voor butsen in de rand van een ring: (kant 0 of 1, hoek, straal van de buts, hoe diep)."""
    uit = []
    for i, (kant, a, rb, diep) in enumerate(plekken):
        prof = [(-0.004, 0)] + [(-0.004 * math.cos(math.pi * j / 8), rb * (0.55 + 0.45 * math.sin(math.pi * j / 8))) for j in range(9)] + [(0.004, 0)]
        p = punt((x1 if kant else x0) + (rb if kant else -rb) * 0.7, r + rb * 0.7 - diep, a, c)
        t = math.radians(a)
        uit.append(zet(kit.lathe(name, prof, col, mat, 14), kader(p, (0.25 * (-1) ** i, math.cos(t), -math.sin(t)), 20 * i)))
    return uit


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


def hameren(ob, c, x0, x1, ru, vrij=(), zaad=0):
    """Hamerslagen in de buitenwand: vlakjes van 6 tot 10 mm, elk een vlak stuk dat 0.3 tot 0.6 mm dieper ligt dan de
    ruggen ertussen. Alles gaat NAAR BINNEN: geen punt komt buiten de straal die het had. vrij: (x, hoek) waar een kop zit."""
    rng = random.Random(zaad)
    slagen = []
    for rij, kx in enumerate((x0 + 0.002, x0 + 0.0095, x0 + 0.0175, x0 + 0.0255, x1 + 0.001)):
        a = rij * 7.0
        while a < 355 + rij * 7.0:
            slagen.append((kx + rng.uniform(-0.0016, 0.0016), a, rng.uniform(0.0003, 0.0006), rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04)))
            a += rng.uniform(10.5, 15.5)                # 6.6 tot 9.7 mm op r 0.036
    for v in ob.data.vertices:
        y, z = v.co.y - c[0], v.co.z - c[1]
        r = math.hypot(y, z)
        if r < ru - 0.0015:
            continue
        a = math.degrees(math.atan2(y, z))
        (d0, q), (d1, _) = sorted((math.hypot(v.co.x - q[0], ru * math.radians((a - q[1] + 180) % 360 - 180)), q) for q in slagen)[:2]
        w = ru * math.radians((a - q[1] + 180) % 360 - 180)
        k = q[2] + q[3] * (v.co.x - q[0]) + q[4] * w - w * w / (2 * ru)       # vlak: de bolling van de ring gaat eruit
        k *= min(1.0, 0.25 + (d1 - d0) / 0.0016)       # rug tussen twee slagen
        for vx, va in vrij:
            dd = math.hypot(v.co.x - vx, ru * math.radians((a - va + 180) % 360 - 180))
            k = min(k, 0.00025 + max(0.0, dd - 0.0034) * 0.25)
        k = min(0.0007, max(0.00015, k))
        v.co.y -= y / r * k
        v.co.z -= z / r * k
    return ob


def strook(name, xs, baan, dik, col, mat):
    """Bandstaal: xs(i) geeft de twee randen in X op punt i, baan is een lijst (straal van de binnenkant, hoek)."""
    verts, faces, n = [], [], len(baan)
    for i, (r, a) in enumerate(baan):
        xa, xb = xs(i)
        verts += [punt(xa, r, a), punt(xb, r, a), punt(xb, r + dik, a), punt(xa, r + dik, a)]
    for i in range(n - 1):
        faces += [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for k in range(4)]
    faces += [(3, 2, 1, 0), tuple(4 * (n - 1) + k for k in range(4))]
    return kit.mesh(name, verts, faces, col, mat, smooth=True)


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


def poolblok(name, xs, radii, hoeken, vol, col, mat, c=(0.0, 0.0), rond=True, buiten=None):
    """vol(i, j) zegt of cel straal i..i+1, hoek j..j+1 metaal is. buiten(x) geeft de buitenstraal op x."""
    verts, idx, faces = [], {}, []
    nh, nr, nx = len(hoeken), len(radii) - 1, len(xs) - 1
    cellen = nh if rond else nh - 1

    def v(k, i, j):
        j = j % nh if rond else j
        if (k, i, j) not in idx:
            r = buiten(xs[k]) if (buiten and i == nr) else radii[i]
            idx[(k, i, j)] = len(verts)
            verts.append(punt(xs[k], r, hoeken[j], c))
        return idx[(k, i, j)]

    def is_vol(i, j):
        if not 0 <= i < nr or (not rond and not 0 <= j < cellen):
            return False
        return vol(i, j % cellen)
    for i in range(nr):
        for j in range(cellen):
            if not is_vol(i, j):
                continue
            for k in (0, nx):
                faces.append((v(k, i, j), v(k, i + 1, j), v(k, i + 1, j + 1), v(k, i, j + 1)))
            for ii, buur in ((i, i - 1), (i + 1, i + 1)):
                if not is_vol(buur, j):
                    faces += [(v(k, ii, j), v(k + 1, ii, j), v(k + 1, ii, j + 1), v(k, ii, j + 1)) for k in range(nx)]
            for jj, buur in ((j, j - 1), (j + 1, j + 1)):
                if not is_vol(i, buur):
                    faces += [(v(k, i, jj), v(k + 1, i, jj), v(k + 1, i + 1, jj), v(k, i + 1, jj)) for k in range(nx)]
    return kit.mesh(name, verts, faces, col, mat, smooth=True)


def band(x0, x1, r, rand=0.003, diep=0.0006, stap=0.0014):
    """X-niveaus en buitenwand van een klemring: twee opstaande randen, het midden iets dieper."""
    m0, m1 = x0 + rand + 0.0012, x1 - rand - 0.0012
    n = max(1, round((m1 - m0) / stap))
    xs = [x0, x0 + rand / 2, x0 + rand] + [m0 + (m1 - m0) * i / n for i in range(n + 1)] + [x1 - rand, x1 - rand / 2, x1]
    return xs, (lambda x: r - diep if m0 - 1e-6 <= x <= m1 + 1e-6 else r)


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


def lijn(hk, r0, r1, x0, x1, bol=0.0):
    """Hart van een stang op hoek hk die van straal r0 (op x0) naar r1 (op x1) loopt; bol buigt hem naar buiten."""
    def op(x):
        t = (x - x0) / (x1 - x0)
        return punt(x, r0 + (r1 - r0) * t + bol * math.sin(math.pi * min(1.0, max(0.0, t))), hk)
    return op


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

    # --- draagbuis met een omwikkelde mof ---
    b = I["hoofdbuis"]
    x0, x1, r = b["x"][0], b["x"][1], b["r"]
    ob = kit.lathe("hoofdbuis", langs([(x0, 0), (x0, r), (x1, r), (x1, 0)], 0.0014), col, grijs, 72)
    erbij(deuk(ob, 0.00035, rmin=0.008, freq=60, putjes=0.00022))
    mof = b["mof"]
    mx, mr = mof["x"], mof["r"]
    rl = mr - 0.0012                                   # het lijf ligt dieper: de wikkeling komt gelijk met de kragen
    prof = [(mx[0], r - 0.0006), (mx[0], mr - 0.0005), (mx[0] + 0.0005, mr), (mx[0] + 0.0020, mr), (mx[0] + 0.0024, rl),
            (mx[1] - 0.0024, rl), (mx[1] - 0.0020, mr), (mx[1] - 0.0005, mr), (mx[1], mr - 0.0005), (mx[1], r - 0.0006)]
    ob = kit.lathe("hoofdbuis_mof", langs(prof, 0.0010), col, roest, 72)
    erbij(deuk(ob, 0.0003, rmin=r + 0.0003, freq=110, putjes=0.0002, zaad=5))
    draad = [wikkel("mofdraad", lambda x: Vector((x, 0, 0)), mx[0] + 0.0031, mx[1] - 0.0031, rl + 0.0005, 0.00058, 9, col, f_zwaar, 1.0, 60)]
    draad += getwist("mofdraad", punt(mx[0] + 0.0085, rl + 0.0005, 238), buitenwaarts(238), (1, 0.3, 0), 0.00055, 0.0085, col, f_zwaar)
    bijeen(draad, "mof_ijzerdraad")
    tel["mof"] = 1
    # lengtenaad van de buis (uit plaat gerold) en lassen waar de mof eindigt
    naad = [punt(0.3135 + (mx[0] - 0.3145) * i / 200, r - 0.0001, 208 + 1.6 * noise.noise(Vector((i * 0.03, 0, 0)))) for i in range(201)]
    erbij(las("las_buisnaad", naad, 0.0007, col, f_grijs, zaad=7))
    erbij(las("las_mof_boven", boog(mx[0], r + 0.0003, 150, 292, n=60), 0.0009, col, f_roest, zaad=8),
          las("las_mof_onder", boog(mx[1], r + 0.0003, 200, 395, n=70), 0.0009, col, f_roest, zaad=9))

    # slangklem op de buis, vlak onder de tong: houdt een oude scheur dicht
    prof = [(0.3185, r - 0.0004), (0.3185, r + 0.0009), (0.3192, r + 0.0011), (0.3250, r + 0.0011), (0.3257, r + 0.0009), (0.3257, r - 0.0004)]
    band_ = kit.lathe("slangklem", prof, col, f_grijs, 72)
    huis = kit.bevel(zet(kit.box("huis", (0.0068, 0.0036, 0.0085), col, f_grijs), Matrix.Translation((0.3221, r + 0.0019, 0.0))), 0.0005)
    m = kader((0.3221, r + 0.0020, 0.0040), (0, 0, 1), 20)
    wurm = zet(kit.lathe("wurm", [(0, 0), (0, 0.0017), (0.0022, 0.0017), (0.0022, 0)], col, f_zwaar, 18), m)
    bijeen([band_, huis, wurm] + [prisma("sleuf", [(-0.0017, s * 0.0002), (0.0017, s * 0.0002), (0.0011, s * 0.0014), (-0.0011, s * 0.0014)][::s], 0.0029, m, col, f_zwaar, 0) for s in (1, -1)],
           "slangklem")

    # opgenageld plaatje op de buis (oude reparatie)
    hk = [162 + 5 * i for i in range(9)]
    ob = poolblok("lapje", [0.4440 + 0.0175 * i / 14 for i in range(15)], [r - 0.0005, r + 0.0009], hk, lambda i, j: True, col, f_roest, rond=False)
    for v in ob.data.vertices:                       # met de hand geknipt: schuin afgesneden
        v.co.x += 0.14 * v.co.y
    erbij(kit.bevel(deuk(ob, 0.0003, rmin=r + 0.0003, freq=160), 0.0003))
    lijst = [klinknagel(punt(x + 0.14 * yz(r, a)[0], r + 0.0008, a), buitenwaarts(a), 0.0012, 0.0010, col, f_zwaar, rng, ring=1.15, ringdik=0.0002)
             for x, a in ((0.4461, 167), (0.4593, 168), (0.4463, 197), (0.4590, 196))]
    bijeen(lijst, "lapje_nagels")

    # --- zijstangen met messing hulzen: ze lopen naar de pols toe ---
    zs = I["zijstangen"]
    x0, x1, r = zs["x"][0], zs["x"][1], zs["r"]
    mh = zs["messing_huls"]
    zij_op = {hk: lijn(hk, *zs["as_r_van_tot"], x0, x1) for hk in zs["hoeken"]}
    for hk, mt in zip(zs["hoeken"], (roest, grijs)):
        op = zij_op[hk]
        d = op(x1) - op(x0)
        L = d.length
        ob = kit.lathe(f"zijstang_{hk}", langs([(0, 0), (0, r - 0.0007), (0.0007, r), (L, r), (L, 0)], 0.0014), col, mt, 40)
        erbij(zet(deuk(ob, 0.00025, rmin=0.004, freq=120, putjes=0.0002, zaad=hk), kader(op(x0), d)))
        a, b_ = mh[f"x_op_{hk}"]
        g, n = mh["r"], b_ - a
        prof = [(0, r - 0.0004), (0, g - 0.0006), (0.0006, g), (0.0026, g), (0.0031, g - 0.0007)]
        if hk == 45:                                  # lange huls: twee groeven bij de onderkant
            for xg in (n - 0.0085, n - 0.0065):
                prof += [(xg - 0.0007, g - 0.0007), (xg - 0.0003, g - 0.0013), (xg + 0.0003, g - 0.0013), (xg + 0.0007, g - 0.0007)]
        prof += [(n - 0.0036, g - 0.0007), (n - 0.0031, g), (n - 0.0006, g), (n, g - 0.0006), (n, r - 0.0004)]
        ob = kit.lathe(f"messing_huls_{hk}", langs(prof, 0.0012), col, messing, 56)
        erbij(zet(deuk(ob, 0.00035, rmin=r + 0.0008, freq=130, putjes=0.00015, zaad=hk + 1), kader(op(a), d)))
        # stelschroefje in de huls
        xm = a + (0.010 if hk == 45 else 0.0085)
        kant = 15 if hk == 45 else 165
        cc = op(xm)
        bijeen(gleufschroef(punt(xm, g - 0.0008, kant, (cc.y, cc.z)), buitenwaarts(kant), 0.0017, 0.0011, col, f_zwaar, rng, ring=1.2), f"stelschroef_{hk}")
    tel["zijstangen"], tel["messing hulzen"] = 2, 2
    xk, xa = I["klem_2"]["x"][1], I["polsklem_A"]["x"][0]
    # borgmoeren tegen klem 2, een lasrups waar elke stang in polsklem A steekt
    moeren = [prisma("moer", zeskant(0.0078), 0.0024, kader(zij_op[45](xk - 0.0001), X1, 12), col, f_grijs, 0.0004),
              prisma("moer", zeskant(0.0082), 0.0042, kader(zij_op[135](xk - 0.0001), X1, 41), col, f_zwaar, 0.0004)]
    bijeen(moeren, "borgmoeren_zijstangen")
    for hk in zs["hoeken"]:
        cc = zij_op[hk](xa)
        erbij(las(f"las_zijstang_A_{hk}", boog(xa - 0.0002, r + 0.0002, 0, 360, (cc.y, cc.z), 60), 0.0010, col, f_roest, True, 40 + hk))
    # oude wikkeling om de roestige zijstang
    bijeen([wikkel("w", zij_op[45], 0.4415, 0.4510, r + 0.0003, 0.0005, 9, col, f_zwaar, 2.0)] +
           getwist("w", zij_op[45](0.4470) + buitenwaarts(25) * (r + 0.0003), buitenwaarts(20), (-1, 0, 0.2), 0.0005, 0.0065, col, f_zwaar), "zijstang_ijzerdraad")
    # wartel: messing moer waarmee de draagbuis in polsklem A vastzit (de boring is wijder dan de buis)
    erbij(prisma("buiswartel", zeskant(0.0130), xa + 0.0004 - 0.4712, kader((0.4712, 0, 0), X1, 11), col, f_messing, 0.0006))
    erbij(kit.ring("buiswartel_sluitring", xa - 0.0009, xa + 0.0003, 0.0092, 0.0136, col, f_grijs, 48))      # draagt de wartel op de rand van de boring
    erbij(deuk(kit.lathe("buiswartel_kraag", langs([(0.4688, 0.0092), (0.4688, 0.0104), (0.4692, 0.0109), (0.4714, 0.0109), (0.4714, 0.0092)], 0.001), col, f_messing, 48), 0.0002, rmin=0.01, freq=150))

    # --- dunne stangen: 270 gebroken en gespalkt, 215 recht, 325 licht krom ---
    ds = I["dunne_stangen"]
    x0, x1, r = ds["x"][0], ds["x"][1], ds["r"]
    dun_op = {}
    for q in ds["as_op"]:
        dun_op[q["hoek"]] = lijn(q["hoek"], *q["as_r_van_tot"], x0, x1, 0.0022 if q["hoek"] == 325 else 0.0)
    # v5: stang 325 is krom gebogen (0.0022) EN geknikt: 3 graden op X 0.405; samen onder 0.004 uit de lijn
    recht, xn = dun_op[325], 0.405
    kn_ = math.tan(math.radians(3.0)) / (1 / (xn - x0) + 1 / (x1 - xn))
    dun_op[325] = lambda x: recht(x) + buitenwaarts(325) * kn_ * max(0.0, min((x - x0) / (xn - x0), (x1 - x) / (x1 - xn)))
    ro = ds["as_op"][0]["as_r_van_tot"][0]
    mid = 0.4470                                       # de breuk: onder klem 3, want halverwege zit nu de band

    def stang(naam, a, b_, zaad, scheef=None):
        n = max(8, int((b_ - a) / 0.0018))
        pad = []
        for i in range(n):
            x = a + (b_ - a) * i / (n - 1)
            pad.append(dun_op[naam](x) + (scheef(x) if scheef else Vector((0, 0, 0))))
        return veeg(f"dunne_stang_{naam}", pad, lambda i: r * (1 - 0.05 * max(0, noise.noise(Vector((i * 0.6, zaad, 0))))), col, f_zwaar, 20)
    bijeen([stang(270, x0 - 0.0008, mid - 0.0006, 1, lambda x: Vector((0, 0, 0.0005 * (x - x0) / (mid - x0)))),
            stang(270, mid + 0.0006, x1 + 0.0008, 2, lambda x: Vector((0, -0.0002, -0.0006)) * (x1 - x) / (x1 - mid))], "dunne_stang_270")
    erbij(stang(215, x0 - 0.0008, x1 + 0.0008, 3), stang(325, x0 - 0.0008, x1 + 0.0008, 4))
    rs, rd = 0.0013, 0.0005
    spalk = veeg("spalk", [(mid - 0.0165 + 0.033 * i / 20, -ro - r - rs + 0.0003, 0.0004) for i in range(21)], rs, col, f_grijs, 14)
    kop = zet(kit.lathe("spijkerkop", [(0, 0), (0, 0.0023), (0.0010, 0.0023), (0.0010, 0)], col, f_grijs, 18),
              Matrix.Translation((mid - 0.0172, -ro - r - rs + 0.0003, 0.0004)))
    bijeen([spalk, kop], "spalk_spijker")
    cirkels = ((Vector((0.0, 0.0)), r), (Vector((-(r + rs - 0.0003), 0.0004)), rs))
    pad, slagen, per = [], 13, 40
    for i in range(slagen * per + 1):
        w = math.tau * i / per
        n = Vector((-math.cos(w), math.sin(w)))
        cc, rr = max(cirkels, key=lambda q: q[0].dot(n) + q[1])
        p = cc + n * (rr + rd * 0.9)
        s = i / per
        x = mid - 0.0105 + 0.021 * s / slagen + 0.0006 * math.sin(s * 2.3) + (0.0011 if s > 7 else 0)
        pad.append((x, -ro + p.x, p.y))
    draden = [veeg("wikkel", pad, rd, col, f_zwaar, 8)]
    # de knoop: twee draadeinden om elkaar gedraaid
    y0 = -ro - r - 2 * rs - 0.0002
    draden += getwist("eind", (mid + 0.0011, y0 + 0.0006, 0), (0, -1, 0.15), (1, 0, 0), rd, 0.0072, col, f_zwaar)
    bijeen(draden, "ijzerdraad")
    for hk in dun_op:
        for x, dx in ((x0, 0.0003), (x1, -0.0003)):
            cc = dun_op[hk](x)
            erbij(las(f"las_dunne_{hk}", boog(x + dx, r + 0.0002, 0, 360, (cc.y, cc.z), 40), 0.0008, col, f_roest, True, 12 + hk + dx, 0.0012))
    # busjes op de dunne stangen: oude slangkoppelingen, geen twee gelijk (niet in parts.json)
    erbij(koppeling("koppeling_215", dun_op[215], 0.3880, 0.3985, r, 0.0050, col, f_koper),
          koppeling("koppeling_325", dun_op[325], 0.4450, 0.4540, r, 0.0048, col, f_messing),
          koppeling("koppeling_270", dun_op[270], 0.3760, 0.3835, r, 0.0046, col, f_messing))
    tel["dunne stangen"], tel["koppelingen op dunne stangen"] = 3, 3

    # --- klem 2 ---
    k = I["klem_2"]
    c, (x0, x1), (ri, ru) = tuple(k["middelpunt_yz"]), k["x"], k["r"]
    xs, wand = band(x0, x1, ru, 0.0032, stap=0.0010)
    xs = [x0 + 0.0008 * i for i in range(4)] + xs[2:-2] + [x1 - 0.0008 * i for i in (3, 2, 1, 0)]
    hoeken = [a for a in range(0, 360) if a not in (89, 90, 91)]
    spleet = hoeken.index(88)
    ob = poolblok("klem_2_ring", xs, [ri, ri + 0.004, ru - 0.004, ru], hoeken, lambda i, j: j != spleet, col, roest, c, buiten=wand)
    xm = (x0 + x1) / 2
    hameren(ob, c, x0, x1, ru, [(xm, a) for a in k["klinknagels"]["hoeken_om_het_ringmidden"]], zaad=5)
    deuk(ob, 0.00012, c, ru - 0.002, 110, 0.0002, zaad=2)
    # omgeslagen rand aan de polskant: de wand ligt daar dieper, de teruggeslagen strook vult die diepte tot binnen r 0.036
    om = (138, 194)
    for v in ob.data.vertices:
        y, z = v.co.y - c[0], v.co.z - c[1]
        r_, a = math.hypot(y, z), math.degrees(math.atan2(y, z)) % 360
        if r_ > ru - 0.002 and v.co.x > x1 - 0.0072 and om[0] - 1 <= a <= om[1] + 1:
            v.co.y, v.co.z = c[0] + y * (ru - 0.0022) / r_, c[1] + z * (ru - 0.0022) / r_
    slag = poolblok("klem_2_omslag", [x1 - 0.0062 + 0.0061 * i / 6 for i in range(7)], [ru - 0.0024, ru - 0.0003],
                    [om[0] + (om[1] - om[0]) * i / 56 for i in range(57)], lambda i, j: True, col, roest, c, rond=False)
    for v in slag.data.vertices:
        a = math.degrees(math.atan2(v.co.y - c[0], v.co.z - c[1])) % 360
        los = (x1 - v.co.x) / 0.0062                   # 1 aan de losse kant van de strook
        eind = max(0.0, min(1.0, (a - om[0]) / 7, (om[1] - a) / 7))
        v.co.x += los * (0.0012 * noise.noise(Vector((a * 0.11, 3, 0))) + 0.0028 * (1 - eind))
    deuk(slag, 0.0003, c, ru - 0.001, 130, 0.0002, zaad=21)
    for ob_ in (ob, slag):
        indeuken(ob_, 186, 11, 0.0010, x1, 0.011, c, ru - 0.0030)
    erbij(kit.bevel(slag, 0.0005, 2))
    for v in ob.data.vertices:                         # de spleet heeft evenwijdige wanden, 2 mm uit elkaar
        if v.co.y > 0.02 and abs(v.co.z) < 0.0016:
            v.co.z = math.copysign(0.0010, v.co.z)
    kit.bevel(ob, 0.0006, 2)
    lip = k["lip"]
    xm = (x0 + x1) / 2
    # de voorkant blijft vlak; wat er zit, ligt IN het metaal: een naad tussen twee ringhelften en verzonken schroeven
    def gat(x, r_, a, r0, diep, schuin=0.0):
        prof = [(-diep, 0), (-diep, r0), (-schuin * 1.2, r0)] + ([(0.0004, r0 + schuin)] if schuin else []) + [(0.002, r0 + schuin), (0.002, 0)]
        return zet(kit.lathe("mes", prof, col, f_roest, 28), kader(punt(x, r_, a, c), buitenwaarts(a)))

    def sleuf(x, r_, a, lx, lt, diep, hart=(0.0, 0.0), draai=0.0):
        return zet(kit.box("mes", (diep, lt, lx), col, f_roest), kader(punt(x, r_ - diep / 2 + 0.001, a, hart), buitenwaarts(a)) @ Matrix.Rotation(math.radians(draai), 4, "X"))
    rv = wand(xm)
    verzonken = ((x0 + 0.0085, 252), (x1 - 0.0085, 252), (x0 + 0.0095, 287))
    messen = [gat(x, rv, a, 0.0021, 0.0030, 0.0011) for x, a in verzonken]
    messen += [gat(x, rv, a, 0.0014, 0.0050) for x, a in ((x0 + 0.0085, 180), (x1 - 0.0085, 180), (x0 + 0.009, 4), (x1 - 0.009, 4), (x1 - 0.0095, 287))]
    u = buitenwaarts(232)                              # naad op hoek 232, over de hele breedte
    messen.append(zet(kit.box("mes", (0.0035, 0.0007, x1 - x0 + 0.004), col, f_roest),
                      Matrix.Translation(punt(xm, ru - 0.0008, 232, c)) @ Matrix(((0, 0, 1, 0), (u.y, -u.z, 0, 0), (u.z, u.y, 0, 0), (0, 0, 0, 1)))))
    messen += bramen('mes', x0, x1, ru, ((1, 222, 0.004, 0.0011), (0, 196, 0.003, 0.0008), (1, 268, 0.005, 0.0010), (0, 318, 0.004, 0.0009), (1, 130, 0.0035, 0.0010), (0, 262, 0.0025, 0.0007)), col, f_roest, c)
    erbij(snij(ob, messen))
    lijst = []
    for x, a in verzonken:
        lijst += gleufschroef(punt(x, rv - 0.0024, a, c), buitenwaarts(a), 0.0019, 0.0014, col, f_grijs, rng, ring=1.05)
    bijeen(lijst, "verzonken_schroeven")
    yt = lip["tot_y"]
    for s in (1, -1):                                  # twee oren, 5 mm dik, aan weerszijden van de spleet
        sch = 0.0050 if s > 0 else 0.0035
        poly = [(x0 + 0.0002, 0.0385), (x1 - 0.0002, 0.0385), (x1 - 0.0002, yt - sch), (x1 - 0.0002 - sch, yt), (x0 + 0.0002 + sch, yt), (x0 + 0.0002, yt - sch)]
        za, zb_ = sorted((s * 0.001, s * lip["z"][1]))
        verts = [(x, y, za) for x, y in poly] + [(x, y, zb_) for x, y in poly]
        n = len(poly)
        faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        erbij(kit.bevel(kit.mesh(f"klem_2_oor_{'binnen' if s > 0 else 'buiten'}", verts, faces, col, roest), 0.0006, 2))
        yl = c[0] + math.sqrt((ru - 0.0004) ** 2 - 0.006 ** 2)
        erbij(las(f"las_oor_{'binnen' if s > 0 else 'buiten'}", [(x0 + 0.0014 + (x1 - x0 - 0.0028) * i / 70, yl, s * 0.0062) for i in range(71)], 0.0010, col, f_roest, zaad=20 + s))
    bt = lip["bout"]
    zk = lip["z"][1]
    ph = (xm, bt["op_y"], zk)
    bout = [prisma("kop", zeskant(bt["kop_r"]), bt["kop_hoog"] - 0.0004, kader((xm, bt["op_y"], -zk - 0.0004), (0, 0, -1), 14), col, f_grijs, 0.0004),
            zet(kit.lathe("ring", [(0, 0), (0, 0.0040), (0.0005, 0.0040), (0.0005, 0)], col, f_zwaar, 28), kader((xm, bt["op_y"], -zk), (0, 0, -1))),
            zet(kit.lathe("ring", [(0, 0), (0, 0.0040), (0.0005, 0.0040), (0.0005, 0)], col, f_grijs, 28), kader(ph, (0.03, 0, 1))),
            prisma("moer", zeskant(bt["kop_r"]), bt["kop_hoog"] - 0.0006, kader((xm, bt["op_y"], zk + 0.0005), (0, 0, 1), 37), col, f_zwaar, 0.0004)]
    prof = [(-zk, 0), (-zk, bt["r"])]
    for i in range(20):                                # schroefdraad: zichtbaar in de spleet en boven de moer
        z = -0.0022 + 0.0006 * i
        prof += [(z, bt["r"]), (z + 0.0003, bt["r"] - 0.0003)]
    prof += [(0.0112, bt["r"] - 0.0006), (0.0112, 0)]
    bout.append(zet(kit.lathe("steel", prof, col, f_grijs, 24), kader((xm, bt["op_y"], 0), (0, 0, 1))))
    bijeen(bout, "klembout", 1)
    kn = k["klinknagels"]
    lijst = []
    for i, a in enumerate(kn["hoeken_om_het_ringmidden"]):
        p = punt(xm + rng.uniform(-0.0012, 0.0012), wand(xm) - 0.0002, a, c)
        if i == 3:                                     # één verloren nagel is vervangen door een gleufschroef
            lijst += gleufschroef(p, buitenwaarts(a), kn["kop_r"] * 1.1, kn["kop_hoog"] + 0.0005, col, f_grijs, rng)
        else:
            lijst.append(klinknagel(p, buitenwaarts(a), kn["kop_r"], kn["kop_hoog"] + 0.0007, col, f_zwaar, rng, ring=1.5))
    bijeen(lijst, "klinknagels_klem_2", len(kn["hoeken_om_het_ringmidden"]))
    # klemblokje om elke zijstang, tot in de wand van de boring, en een las op het ondervlak
    for hk in zs["hoeken"]:
        cc = zij_op[hk](x1)
        u = Vector((0, cc.y - c[0], cc.z - c[1])).normalized()
        a0 = math.degrees(math.atan2(u.y, u.z))
        dw = Vector((0, u.z, -u.y))
        hoekp = [u * a + dw * w for a, w in ((0.0108, -0.0052), (0.0122, -0.0068), (0.0247, -0.0068), (0.0247, 0.0068), (0.0122, 0.0068), (0.0108, 0.0052))]
        erbij(prisma(f"klemblokje_{hk}", [(c[0] + p.y, c[1] + p.z) for p in hoekp], x1 - x0 - 0.0045, Matrix.Translation((x0 + 0.0035, 0, 0)), col, f_roest, 0.0006))
        erbij(las(f"las_stang_{hk}", boog(x1 + 0.0002, ri - 0.0002, a0 - 17, a0 + 17, c, 40), 0.0011, col, f_roest, zaad=hk))
    # bussen
    erbij(bus("bus_C_eind", (x0, 0.040, 0.0), (-1, 0, 0), 0.005, 0.008, 0.00462, col, f_messing, 0.0009))
    for a in (200, 340):
        erbij(bus(f"bus_D_{a}", punt(x1, 0.034, a, (0.008, 0)), (1, 0, 0), 0.003, 0.006, 0.0021, col, f_messing))
    erbij(bus("bus_F", (x1, 0.0348, -0.0155), (1, 0, 0), 0.004, 0.008, 0.0032, col, f_messing, 0.0007))
    tel["klemblokjes"], tel["bus C_eind"], tel["busjes D"], tel["bus F"] = 2, 1, 2, 1
    # de naad op 232 is ooit half dichtgelast; de rups ligt in de voeg en blijft binnen de buitenmaat
    erbij(las("las_naad_klem_2", [punt(x0 + 0.0125 + 0.0145 * i / 60, ru - 0.0011 + 0.0002 * noise.noise(Vector((i * 0.3, 0, 0))), 232 + 0.8 * noise.noise(Vector((i * 0.2, 5, 0))), c) for i in range(61)],
              0.0010, col, f_grijs, zaad=50))

    # --- klem 3: slangklem met wormschroef, scheef om de bundel ---
    k = I["klem_3"]
    (x0, x1), (ri, ru), c = k["x"], k["r"], (0.0, 0.0)
    xm, scheef, slot = (x0 + x1) / 2, math.radians(k["scheef"]["graden"]), k["slot"]["hoek"]
    hel = math.tan(scheef)
    # gedraaid om Z en in Y teruggerekt: een band die scheef om dezelfde bundel ligt, wordt een ellips
    kantel = Matrix.Translation((xm, 0, 0)) @ Matrix.Diagonal((1, 1 / math.cos(scheef), 1, 1)) @ Matrix.Rotation(-scheef, 4, "Z") @ Matrix.Translation((-xm, 0, 0))
    xs, wand = band(x0, x1, ru, 0.0009, 0.0003, 0.0011)
    ob = poolblok("klem_3_band", xs, [ri, ru], list(range(0, 360, 2)), lambda i, j: True, col, grijs, c, buiten=wand)
    indeuken(ob, 238, 8, 0.0009, x0, 0.007, c, 0.0)    # hier ligt niets onder de band
    deuk(ob, 0.0002, c, ru - 0.0006, 95, 0.00015, zaad=12)
    kit.bevel(ob, 0.0003, 2)

    def groefje(a, r_):                                # dwars sleufje waar de worm in grijpt
        e_ = buitenwaarts(a)                           # eigen assen: kader() draait een langwerpig mes per hoek anders
        m_ = Matrix(((0, 0, -1, 0), (e_.y, e_.z, 0, 0), (e_.z, -e_.y, 0, 0), (0, 0, 0, 1)))
        return zet(kit.box("mes", (0.0060, 0.0012, 0.0056), col, f_roest), Matrix.Translation(punt(xm, r_, a)) @ m_)
    steek = math.degrees(0.003 / ru)
    sleufjes = [slot + 15 + steek * i for i in range(int(90 / steek) + 1)]      # een kwart van de omtrek, vanaf het huis
    erbij(zet(snij(ob, [groefje(a, (ri + ru) / 2) for a in sleufjes]), kantel))
    # de staart: het vrije eind komt onder het huis vandaan, 14 mm lang, en staat aan het eind 3 mm van de band
    a0, a1 = slot + 1, slot + math.degrees((0.0065 + 0.014) / ru)
    baan = [(ru - 0.0003 + 0.0033 * (i / 33) ** 1.7, a0 + (a1 - a0) * i / 33) for i in range(34)]
    ob = strook("klem_3_staart", lambda i: (x0 + 0.0006 + max(0, i - 29) * 0.0008, x1 - 0.0006 - max(0, i - 29) * 0.0003), baan, 0.0009, col, grijs)
    kit.bevel(ob, 0.0002, 2)
    erbij(zet(snij(ob, [groefje(baan[i][1], baan[i][0] + 0.0004) for i in (17, 22, 27)]), kantel))
    # het huisje: zadel over de band, tunnel met de worm erin (langs de band), zeskantkop met gleuf aan de achterkant
    e, lg = buitenwaarts(slot), Vector((0, math.cos(math.radians(slot)), -math.sin(math.radians(slot))))
    basis = Matrix(((1, 0, 0, 0), (0, e.y, lg.y, 0), (0, e.z, lg.z, 0), (0, 0, 0, 1)))      # lokaal: X armas, Y buiten, Z langs de band
    hart = ru + 0.0035

    def lok(h, l):
        return Matrix.Translation(Vector((xm, 0, 0)) + e * h + lg * l) @ basis

    def om_worm(l):
        return kader(Vector((xm, 0, 0)) + e * hart + lg * l, lg, 13)
    slotje = [kit.bevel(zet(kit.box("zadel", (0.0100, 0.0030, 0.0130), col, f_grijs), lok(ru, 0)), 0.0005, 2)]
    boogje = [(0.0044, -0.0030)] + [(0.0044 * math.cos(math.pi * i / 16), 0.0035 * math.sin(math.pi * i / 16)) for i in range(17)] + [(-0.0044, -0.0030)]
    n = len(boogje)
    verts = [lok(hart, l) @ Vector((a, b, 0)) for l in (-0.0055, 0.0055) for a, b in boogje]
    slotje.append(kit.bevel(kit.mesh("tunnel", verts, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], col, f_grijs), 0.0005, 2))
    slotje.append(zet(kit.lathe("worm", [(0, 0), (0, 0.0021), (0.0005, 0.0026), (0.0010, 0.0026), (0.0014, 0.0021), (0.0040, 0.0021), (0.0040, 0)], col, f_zwaar, 28), om_worm(-0.0072)))
    slotje.append(zet(kit.lathe("kraag", [(0, 0), (0, 0.0037), (0.0016, 0.0037), (0.0016, 0)], col, f_zwaar, 32), om_worm(0.0053)))
    slotje.append(prisma("kop", zeskant(0.0035), 0.0033, om_worm(0.0068), col, f_zwaar, 0.0003))
    for s in (1, -1):                                  # het eind van de kop in twee helften: de sleuf ertussen
        helft = [(s * 0.0005, -0.0030), (s * 0.0005, 0.0030), (s * 0.0018, 0.0029), (s * 0.0033, 0.0), (s * 0.0018, -0.0029)]
        slotje.append(prisma("kop", helft[::s], 0.0015, om_worm(0.0100), col, f_zwaar, 0.0002))
    zet(bijeen(slotje, "klem_3_wormslot", 1), kantel)
    tel["sleufjes klem 3"] = len(sleufjes)
    # bruggetjes van plaat: een kraagje om elke dunne stang met een voet tegen de binnenkant van de band
    for hk, op in dun_op.items():
        e = buitenwaarts(hk)
        dw = Vector((0, e.z, -e.y))
        rs_ = Vector((0, *op(xm).yz)).length
        xb = xm + hel * e.y * (rs_ + ri) / 2
        kr = zet(kit.lathe("kraagje", [(-0.0035, 0.0027), (-0.0035, 0.0040), (-0.0031, 0.0044), (0.0031, 0.0044), (0.0035, 0.0040), (0.0035, 0.0027)], col, f_roest, 28), kader(op(xb), op(xb + 0.001) - op(xb)))
        hoekp = [e * a + dw * w for a, w in ((rs_ + 0.0022, -0.0030), (ri + 0.0011, -0.0046), (ri + 0.0011, 0.0046), (rs_ + 0.0022, 0.0030))]
        voet = prisma("voet", [(p.y, p.z) for p in hoekp], 0.0056, Matrix.Translation((xb - 0.0028, 0, 0)), col, f_roest, 0.0004)
        bijeen([kr, voet], f"bruggetje_{hk}")
        erbij(las(f"las_brug_{hk}", [Vector((xb + 0.0030, 0, 0)) + e * (ri - 0.0001) + dw * (-0.0046 + 0.0092 * i / 20) for i in range(21)], 0.0008, col, f_roest, zaad=70 + hk))
    tel["bruggetjes"] = len(dun_op)
    for hk, op in zij_op.items():                      # de zijstangen liggen tegen de band en zijn er vastgelast
        for s in (1, -1):
            x = xm + hel * buitenwaarts(hk).y * ri + s * (x1 - x0) / 2
            erbij(las(f"las_band_{hk}", boog(x, ri - 0.0003, hk - 11, hk + 11, n=24), 0.0010, col, f_roest, zaad=80 + hk + s))

    # --- de reparatie: een spalk van hoekijzer, met ijzerdraad tegen zijstang 135 gebonden (v5, niet in parts.json) ---
    # Hij rust op zijstang 135 (bij X 0.389) en op de band van klem 3, ligt 3 graden scheef, en het eind bij klem 2 is verbogen.
    e = buitenwaarts(135)
    dw = Vector((0, e.z, -e.y))                        # langs de omtrek, naar de buitenkant (-Z)
    sx0, sx1, xb = 0.3715, 0.4655, 0.3875

    def ligt(x):                                       # (dwars, straal) van de voet van het profiel
        return -0.0020 + 0.050 * (x - sx0) + 0.0004 * math.sin(x * 160), 0.02825 + 0.029 * (x - 0.421) + 0.40 * max(0.0, xb - x)
    L_poly = [(-0.0042, 0), (0.0060, 0), (0.0060, 0.0118), (0.0045, 0.0118), (0.0045, 0.0015), (-0.0042, 0.0015)]

    def hoekpunt(x, q):
        dt, h_ = ligt(x)
        kort = 1 - 0.55 * max(0.0, (x - 0.4585) / (sx1 - 0.4585))      # schuin afgezaagd aan de polskant
        return Vector((x, 0, 0)) + dw * (dt + q[0]) + e * (h_ + q[1] * (kort if q[1] > 0.002 else 1))
    verts = [hoekpunt(sx0 + (sx1 - sx0) * i / 46, q) for i in range(47) for q in L_poly]
    faces = [tuple(range(6))[::-1], tuple(46 * 6 + i for i in range(6))]
    faces += [(6 * i + j, 6 * i + (j + 1) % 6, 6 * i + 6 + (j + 1) % 6, 6 * i + 6 + j) for i in range(46) for j in range(6)]
    ob = kit.mesh("spalk_hoekijzer", verts, faces, col, oud("roest_zwaar"), smooth=True)
    kit.bevel(ob, 0.0004, 2)
    messen = []
    for x in (0.3790, 0.4060, 0.4235, 0.4510):         # oude boutgaten in het staande been
        messen.append(zet(kit.lathe("mes", [(-0.004, 0), (-0.004, 0.0021), (0.004, 0.0021), (0.004, 0)], col, f_roest, 24), kader(hoekpunt(x, (0.0052, 0.0072)), dw)))
    erbij(snij(ob, messen))

    def omspan(naam, xa, xe, slagen, rd, kant):        # draad strak om stang en hoekijzer samen
        pad, per = [], 72
        for i in range(slagen * per + 1):
            s_ = i / per
            x, w = xa + (xe - xa) * s_ / slagen + 0.0004 * math.sin(s_ * 2.1 + kant), math.tau * s_
            n_ = dw * math.cos(w) + e * math.sin(w)
            p, rr = max([(hoekpunt(x, q), 0.0) for q in L_poly] + [(zij_op[135](x), zs["r"])], key=lambda q: q[0].dot(n_) + q[1])
            pad.append(p + n_ * (rr + rd * 0.85))
        top = hoekpunt((xa + xe) / 2, (0.0060, 0.0118)) + e * rd
        bijeen([veeg(naam, pad, rd, col, f_zwaar, 8)] + getwist(naam, top, e + dw * 0.5, (kant, 0, 0), rd, 0.0075, col, f_zwaar), naam)
    omspan("spalkdraad_boven", 0.3890, 0.3975, 6, 0.00062, 1)
    omspan("spalkdraad_onder", 0.4312, 0.4380, 5, 0.00062, -1)
    tel["spalk hoekijzer"], tel["bindingen spalk"] = 1, 2

    # --- polsklem A ---
    k = I["polsklem_A"]
    (x0, x1), (ri, ru), ui = k["x"], k["r"], k["uitsparingen"]
    xs, wand = band(x0, x1, ru, 0.0030)
    hoeken = list(range(0, 360, 2))
    hb = ui["half_breed_graden"]

    def vol(i, j):
        m_ = hoeken[j] + 1
        return not (i == 2 and any(abs((m_ - h_ + 180) % 360 - 180) < hb for h_ in ui["hoeken"]))
    ob = poolblok("polsklem_A", xs, [ri, 0.018, ui["r"][0], ui["r"][1], ru], hoeken, vol, col, roest, buiten=wand)
    deuk(ob, 0.0005, (0, 0), ru - 0.002, 85, 0.00025, zaad=3)
    indeuken(ob, 226, 7, 0.0012, x0, 0.008, (0, 0), ru - 0.002)
    kit.bevel(ob, 0.0006, 2)
    xm = (x0 + x1) / 2
    # rechthoekige gaten in de rand, tot in de uitsparingen (zoals op de sheet), met de hand gevijld
    erbij(snij(ob, [sleuf(xm + dx, ru, a, lx, lt, 0.0075, draai=dr) for a, dx, lx, lt, dr in
                    ((0, 0.0003, 0.0050, 0.0062, 3), (90, -0.0004, 0.0046, 0.0055, -4), (181, 0.0, 0.0052, 0.0060, -3), (269, 0.0004, 0.0044, 0.0064, 5))] +
               bramen('mes', x0, x1, ru, ((0, 214, 0.004, 0.0010), (1, 191, 0.003, 0.0009), (1, 257, 0.005, 0.0011), (0, 292, 0.003, 0.0009), (1, 76, 0.004, 0.0010), (0, 118, 0.0045, 0.0010), (1, 330, 0.004, 0.0010)), col, f_roest)))
    lijst, n = [], k["klinknagels"]
    for i in range(n):
        a = 22.5 + 360 * i / n + rng.uniform(-2, 2)
        p = punt((x0 + x1) / 2 + rng.uniform(-0.001, 0.001), wand((x0 + x1) / 2) - 0.0003, a)
        if i == 5:
            lijst += gleufschroef(p, buitenwaarts(a), 0.0034, 0.0021, col, f_grijs, rng)
        else:
            lijst.append(klinknagel(p, buitenwaarts(a), 0.0031 * rng.uniform(0.95, 1.06), 0.0024, col, f_zwaar, rng, ring=1.5, ringdik=0.0008))
    bijeen(lijst, "klinknagels_polsklem_A", n)
    for a in (200, 340):
        erbij(bus(f"bus_D_eind_{a}", punt(x0, 0.031, a), (-1, 0, 0), 0.003, 0.006, 0.0021, col, f_messing))
    erbij(bus("bus_F_eind", (x0, 0.0260, -0.0150), (-1, 0, 0), 0.004, 0.008, 0.0032, col, f_messing, 0.0007))
    tel["busjes D_eind"], tel["bus F_eind"], tel["uitsparingen"] = 2, 1, len(ui["hoeken"])

    # --- polsas, polsstangen ---
    pa = I["polsas"]
    r = pa["r"]
    xb = I["polsklem_B"]["x"]
    prof = [(pa["x"][0], 0), (pa["x"][0], r), (0.5015, r), (0.5020, r - 0.0007), (0.5030, r - 0.0007), (0.5035, r), (pa["x"][1], r), (pa["x"][1], 0)]
    erbij(deuk(kit.lathe("polsas", langs(prof, 0.0012), col, grijs, 72), 0.0002, rmin=0.009, freq=140, putjes=0.0002))
    erbij(prisma("polsas_moer", zeskant(0.0160), 0.0044, kader((x1 - 0.0002, 0, 0), X1, 8), col, roest, 0.0007))
    erbij(las("las_polsas_B", boog(xb[0], r + 0.0003, 0, 360, n=120), 0.0010, col, f_roest, True, 32))
    ps = I["polsstangen"]
    lijst, extra = [], []
    for i in range(ps["count"]):
        a = 45 + 90 * i
        cc = yz(ps["as_op_r"], a)
        lijst.append(veeg("ps", [(ps["x"][0] - 0.0008 + (ps["x"][1] - ps["x"][0] + 0.0016) * j / 14, *cc) for j in range(15)],
                          lambda j, i=i: ps["r"] * (1 - 0.07 * max(0, noise.noise(Vector((j * 0.7, i * 5.0, 0))))), col, f_zwaar, 24))
        dik = (0.0030, 0.0026, 0.0034, 0.0028)[i]
        extra.append(prisma("m", zeskant(0.0050), dik, kader((ps["x"][0] - 0.0001, *cc), X1, 17 * i), col, f_roest if i % 2 else f_grijs, 0.0004))
        extra.append(prisma("m", zeskant(0.0048), 0.0028, kader((ps["x"][1] + 0.0001, *cc), -X1, 29 * i + 5), col, f_grijs if i == 2 else f_roest, 0.0004))
        if i in (1, 3):                                # twee stangen kregen ooit een messing vulbusje
            extra.append(zet(kit.lathe("v", [(0, 0.0028), (0, 0.0040), (0.0004, 0.0043), (0.0046, 0.0043), (0.0050, 0.0040), (0.0050, 0.0028)], col, f_messing, 28),
                             Matrix.Translation((ps["x"][0] + 0.0045 + 0.001 * i, *cc))))
    bijeen(lijst, "polsstangen", ps["count"])
    bijeen(extra, "polsstang_moeren")

    # --- polsklem B ---
    k = I["polsklem_B"]
    (x0, x1), (ri, ru) = k["x"], k["r"]
    xs, wand = band(x0, x1, ru, 0.0030)
    # eigen ring: zwaarder verroest dan de kegel, met een donkere groef ertussen. De groef haalt alleen metaal weg
    ob = poolblok("polsklem_B", xs, [ri, 0.016, 0.022, ru], hoeken, lambda i, j: True, col, oud("roest_zwaar"), buiten=wand)
    kit.bevel(deuk(ob, 0.0005, (0, 0), ru - 0.002, 95, 0.00025, zaad=6), 0.0006, 2)
    xm, c = (x0 + x1) / 2, (0.0, 0.0)
    groef = kit.lathe("mes", [(x1 - 0.0020, 0.0222), (x1 - 0.0020, 0.0300), (x1 + 0.0010, 0.0300), (x1 + 0.0010, 0.0222)], col, f_zwaar, 120, closed=True)
    erbij(snij(ob, [groef] + [gat(xm - 0.0008 + dx, wand(xm), a, r0, 0.0045) for a, dx, r0 in ((41, 0, 0.0019), (163, 0.0006, 0.0017), (222, -0.0004, 0.0021), (283, 0.0003, 0.0018))] +
               bramen('mes', x0, x1, ru, ((0, 204, 0.004, 0.0010), (1, 176, 0.0045, 0.0010), (0, 262, 0.003, 0.0008), (1, 236, 0.003, 0.0010), (0, 95, 0.004, 0.0010), (1, 60, 0.0035, 0.0009)), col, f_roest)))
    lijst, n = [], k["klinknagels"]
    for i in range(n):
        a = 52 + 360 * i / n + rng.uniform(-3, 3)      # 52: tussen de twee busjes E (134 en 270) door
        p = punt((x0 + x1) / 2 - 0.0011 + rng.uniform(-0.0004, 0.0004), wand((x0 + x1) / 2) - 0.0004, a)
        lijst.append(klinknagel(p, buitenwaarts(a), k["klinknagels_r"] * rng.uniform(0.95, 1.08), 0.0020, col, f_grijs, rng, ring=1.4, ringdik=0.0007))
    bijeen(lijst, "klinknagels_polsklem_B", n)
    for a in (270, 134):                               # liggend op de buitenwand: op het voorvlak stonden ze de duimsteun in de weg
        erbij(bus(f"bus_E_{a}", punt(x0 + 0.0015, ru + 0.0022, a), (1, 0, 0), 0.0025, 0.006, 0.0019, col, f_messing))
        erbij(las(f"las_bus_E_{a}", [punt(x0 + 0.0012 + 0.0011 * j, ru + 0.0001, a + 4.2) for j in range(6)], 0.0006, col, f_roest, False, 34 + a))
    tel["busjes E"] = 2

    # --- polskegel: van de klem naar de kom, binnen de ruimte die de duimsteun van de hand vrijlaat ---
    kg = I["polskegel"]
    (kx0, kx1) = kg["x"]
    prof = [(kx0 - 0.0004, 0), (kx0 - 0.0004, 0.0250), (kx0 + 0.0006, 0.0250), (kx0 + 0.0080, 0.0170), (kx1 - 0.0002, 0.0170), (kx1 - 0.0002, 0)]      # dicht tot op de as
    erbij(deuk(kit.lathe("polskegel", langs(prof, 0.0011), col, roest, 80), 0.00035, rmin=0.012, freq=120, putjes=0.00025, zaad=9))
    erbij(las("las_kegel_klem", boog(kx0 + 0.0002, 0.0252, 0, 360, n=170), 0.0009, col, f_roest, True, 35))
    tel["polskegel"] = 1

    # --- polskom ---
    k = I["polskom"]
    (x0, x1), ru = k["x"], k["r_uit"]
    px, rb = ctx.P["stations"]["pols"], 0.0125
    prof = [(x0 - 0.0005, 0), (x0 - 0.0005, ru), (x0 + 0.0040, ru), (x0 + 0.0045, ru - 0.0008), (x0 + 0.0057, ru - 0.0008), (x0 + 0.0062, ru),
            (x1 - 0.0040, ru), (x1 - 0.0035, ru - 0.0012), (x1 - 0.0008, ru - 0.0012), (x1, ru - 0.0020)]
    prof = langs(prof, 0.0012)
    h0 = math.acos((px - x1) / rb)
    prof += [(px - rb * math.cos(h0 * (1 - i / 14)), rb * math.sin(h0 * (1 - i / 14))) for i in range(15)]
    prof[-1] = (px - rb, 0)
    ob = kit.lathe("polskom", prof, col, roest, 80)
    for v in ob.data.vertices:                         # alleen de buitenkant deuken: het bolvlak blijft zuiver
        rr = math.hypot(v.co.y, v.co.z)
        if rr > ru - 0.0009:
            v.co.yz = v.co.yz * (1 - 0.0004 * max(0, noise.noise(v.co * 160)) / rr)
    erbij(ob)
    erbij(las("las_kom", boog(x0 - 0.0007, 0.0172, 0, 360, n=150), 0.0008, col, f_roest, True, 33))      # in de hoek tussen de hals van de kegel en de kom

    kit.adopt(objs)
    armkit.tag(objs, BOT)
    kit.report(ctx.part)
    print("[report] aantallen: " + ", ".join(f"{n} {v}" for n, v in tel.items()))
    voorste = {}
    for _, p in kit._eval_points(objs):
        vak = int(math.floor((p.x - 0.26) / 0.02 + 1e-9))
        if 0 <= vak < 6 and (vak not in voorste or p.y < voorste[vak][0]):
            voorste[vak] = (p.y, p.x)
    for vak in sorted(voorste):
        y, x = voorste[vak]
        print(f"[report] voorste punt X {0.26 + 0.02 * vak:.2f}-{0.28 + 0.02 * vak:.2f}: Y {y:.5f} op X {x:.4f}")
    slecht = [p for _, p in kit._eval_points(objs) if math.hypot(p.x - ex, p.y) > 0.0363 and p.x > ex and -p.y > 0.52 * (p.x - ex) + 1e-5]
    zij = max(abs(p.z) for _, p in kit._eval_points(objs) if math.hypot(p.x - ex, p.y) < 0.055)
    print(f"[report] buigkantregel: {len(slecht)} punten erover (buiten 0.0363 van de pen); grootste |Z| binnen 0.055 van de elleboog: {zij:.4f}")
    # lucht in de bundel: kleinste afstand tussen de draagbuis en elke stang, en de buitenste straal
    stangen = {"zij_45": "zijstang_45", "zij_135": "zijstang_135", "dun_270": "dunne_stang_270", "dun_215": "dunne_stang_215", "dun_325": "dunne_stang_325"}
    punten = [(o.name, p) for o in objs for _, p in kit._eval_points([o])]
    for xq in (0.34, 0.42, 0.47):
        plak = [(n, math.hypot(p.y, p.z)) for n, p in punten if abs(p.x - xq) < 0.0012]
        buis = max(r_ for n, r_ in plak if n == "hoofdbuis")
        lucht = {kort: min((r_ for n, r_ in plak if n.startswith(naam)), default=None) for kort, naam in stangen.items()}
        bundel = max(r_ for n, r_ in plak if n.startswith(tuple(stangen.values())))
        print(f"[report] X {xq:.2f}: lucht buis tot " + ", ".join(f"{q} {1000 * (v - buis):.1f}" for q, v in lucht.items() if v) +
              f" mm; buitenste straal stangen {1000 * bundel:.1f} mm, alles {1000 * max(r_ for _, r_ in plak):.1f} mm")
    for naam in ("tonghals", "polsklem_B"):
        e = kit.extent([o for o in objs if o.name == naam])
        print(f"[report] gebouwde maat {naam}: X {e['min'][0]:.4f} tot {e['max'][0]:.4f}, Y {e['min'][1]:.4f} tot {e['max'][1]:.4f}, Z {e['min'][2]:.4f} tot {e['max'][2]:.4f}")
