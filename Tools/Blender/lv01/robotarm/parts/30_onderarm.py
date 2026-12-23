"""30_onderarm: tong, tonghals, hoofdbuis, zijstangen, dunne stang, klem 2, polsklem A en B, polsstangen, polsas, polskom.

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
    L.new(meng(masker, gekrast.outputs["Color"], roestkleur), bsdf.inputs["Base Color"])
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
    f_roest, f_zwaar, f_grijs, f_messing = (oud(k, True) for k in ("roest_staal", "roest_zwaar", "staal_grijs", "messing_dof"))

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
    erbij(las("las_hals_buis", boog(hx[1] + 0.0002, 0.0141, 0, 360, n=150), 0.0012, col, f_roest, dicht=True, zaad=4))

    # --- hoofdbuis met huls ---
    b = I["hoofdbuis"]
    x0, x1, r = b["x"][0], b["x"][1], b["r"]
    ob = kit.lathe("hoofdbuis", langs([(x0, 0), (x0, r), (x1, r), (x1, 0)], 0.0014), col, grijs, 96)
    erbij(deuk(ob, 0.00035, rmin=0.012, freq=60, putjes=0.00022))
    hu, hr = b["huls"]["x"], b["huls"]["r"]
    prof = [(hu[0], r - 0.0006), (hu[0], hr - 0.0005), (hu[0] + 0.0005, hr), (hu[0] + 0.0035, hr), (hu[0] + 0.0041, hr - 0.0007),
            (hu[1] - 0.0041, hr - 0.0007), (hu[1] - 0.0035, hr), (hu[1] - 0.0005, hr), (hu[1], hr - 0.0005), (hu[1], r - 0.0006)]
    ob = kit.lathe("hoofdbuis_huls", langs(prof, 0.0014), col, roest, 96)
    erbij(deuk(ob, 0.0004, rmin=r + 0.0008, freq=80, putjes=0.0002, zaad=5))
    lijst = [klinknagel(punt(x, hr - 0.0007, a), buitenwaarts(a), 0.0013, 0.0012, col, f_zwaar, rng, ring=1.2, ringdik=0.0002)
             for a in (196, 344) for x in (0.408, 0.4185, 0.4305, 0.4415)]
    bijeen(lijst, "huls_nagels")
    # lengtenaad van de buis (uit plaat gerold) en lassen waar de huls eindigt
    naad = [punt(0.3135 + 0.0865 * i / 230, r - 0.0001, 208 + 1.6 * noise.noise(Vector((i * 0.03, 0, 0)))) for i in range(231)]
    erbij(las("las_buisnaad", naad, 0.0008, col, f_grijs, zaad=7))
    erbij(las("las_huls_boven", boog(hu[0], r + 0.0003, 150, 292, n=70), 0.0010, col, f_roest, zaad=8),
          las("las_huls_onder", boog(hu[1], r + 0.0003, 236, 395, n=80), 0.0010, col, f_roest, zaad=9))

    # slangklem op de buis, vlak onder de tong: houdt een oude scheur dicht
    prof = [(0.3185, r - 0.0004), (0.3185, r + 0.0009), (0.3192, r + 0.0011), (0.3250, r + 0.0011), (0.3257, r + 0.0009), (0.3257, r - 0.0004)]
    band_ = kit.lathe("slangklem", prof, col, f_grijs, 72)
    huis = kit.bevel(zet(kit.box("huis", (0.0068, 0.0036, 0.0085), col, f_grijs), Matrix.Translation((0.3221, r + 0.0019, 0.0))), 0.0005)
    m = kader((0.3221, r + 0.0020, 0.0040), (0, 0, 1), 20)
    wurm = zet(kit.lathe("wurm", [(0, 0), (0, 0.0017), (0.0022, 0.0017), (0.0022, 0)], col, f_zwaar, 18), m)
    bijeen([band_, huis, wurm] + [prisma("sleuf", [(-0.0017, s * 0.0002), (0.0017, s * 0.0002), (0.0011, s * 0.0014), (-0.0011, s * 0.0014)][::s], 0.0029, m, col, f_zwaar, 0) for s in (1, -1)],
           "slangklem")

    # opgenageld plaatje op de buis (oude reparatie)
    hk = [218 + 4 * i for i in range(9)]
    ob = poolblok("lapje", [0.3725 + 0.0215 * i / 14 for i in range(15)], [r - 0.0005, r + 0.0009], hk, lambda i, j: True, col, f_roest, rond=False)
    for v in ob.data.vertices:                       # met de hand geknipt: schuin afgesneden
        v.co.x += 0.10 * (v.co.z + 0.008)
    erbij(kit.bevel(deuk(ob, 0.0003, rmin=r + 0.0003, freq=160), 0.0003))
    lijst = [klinknagel(punt(x + 0.10 * (yz(r, a)[1] + 0.008), r + 0.0008, a), buitenwaarts(a), 0.0012, 0.0010, col, f_zwaar, rng, ring=1.15, ringdik=0.0002)
             for x, a in ((0.3750, 222), (0.3915, 222.5), (0.3752, 246), (0.3913, 245))]
    bijeen(lijst, "lapje_nagels")

    # --- zijstangen met messing hulzen ---
    zs = I["zijstangen"]
    x0, x1, r = zs["x"][0], zs["x"][1], zs["r"]
    mh = zs["messing_huls"]
    for as_op, mt in zip(zs["as_op"], (roest, grijs)):
        hk = as_op["hoek"]
        c = yz(as_op["r"], hk)
        ob = kit.lathe(f"zijstang_{hk}", langs([(x0, 0), (x0, r - 0.0007), (x0 + 0.0007, r), (x1, r), (x1, 0)], 0.0014), col, mt, 48)
        zet(ob, Matrix.Translation((0, *c)))
        erbij(deuk(ob, 0.00025, c, 0.004, 120, 0.0002, zaad=hk))
        a, b_ = mh[f"x_op_{hk}"]
        g = mh["r"]
        prof = [(a, r - 0.0004), (a, g - 0.0006), (a + 0.0006, g), (a + 0.0026, g), (a + 0.0031, g - 0.0007)]
        if hk == 45:                                  # lange huls: twee groeven bij de onderkant
            for xg in (b_ - 0.0085, b_ - 0.0065):
                prof += [(xg - 0.0007, g - 0.0007), (xg - 0.0003, g - 0.0013), (xg + 0.0003, g - 0.0013), (xg + 0.0007, g - 0.0007)]
        prof += [(b_ - 0.0036, g - 0.0007), (b_ - 0.0031, g), (b_ - 0.0006, g), (b_, g - 0.0006), (b_, r - 0.0004)]
        ob = zet(kit.lathe(f"messing_huls_{hk}", langs(prof, 0.0012), col, messing, 64), Matrix.Translation((0, *c)))
        erbij(deuk(ob, 0.00035, c, r + 0.0008, 130, 0.00015, zaad=hk + 1))
        # stelschroefje in de huls
        xm = a + (0.010 if hk == 45 else 0.0085)
        kant = 15 if hk == 45 else 165
        bijeen(gleufschroef(punt(xm, g - 0.0008, kant, c), buitenwaarts(kant), 0.0017, 0.0011, col, f_zwaar, rng, ring=1.2), f"stelschroef_{hk}")
    tel["zijstangen"], tel["messing hulzen"] = 2, 2
    c45, c135 = yz(zs["as_op"][0]["r"], 45), yz(zs["as_op"][1]["r"], 135)
    xk, xa = I["klem_2"]["x"][1], I["polsklem_A"]["x"][0]
    # borgmoeren tegen klem 2 en polsklem A
    moeren = [prisma("moer", zeskant(0.0080), 0.0024, kader((xk - 0.0001, *c45), X1, 12), col, f_grijs, 0.0004),
              prisma("moer", zeskant(0.0084), 0.0042, kader((xk - 0.0001, *c135), X1, 41), col, f_zwaar, 0.0004),
              prisma("moer", zeskant(0.0082), 0.0046, kader((xa - 0.0045, *c45), X1, 23), col, f_zwaar, 0.0004)]
    bijeen(moeren, "borgmoeren_zijstangen")
    # beugeltje dat de kale stang (135) halverwege aan de buis houdt
    beugel = [zet(kit.lathe("kraagje", [(0.3800, r - 0.0003), (0.3800, 0.0076), (0.3805, 0.0080), (0.3875, 0.0080), (0.3880, 0.0076), (0.3880, r - 0.0003)], col, f_roest, 40),
                  Matrix.Translation((0, *c135)))]
    m = kader((0, 0, 0), X1, 0)
    e = buitenwaarts(135)
    dw = Vector((0, e.z, -e.y))
    hoekp = [e * a + dw * w for a, w in ((0.0132, -0.0042), (0.0185, -0.0028), (0.0185, 0.0028), (0.0132, 0.0042))]
    beugel.append(prisma("voet", [(p.y, p.z) for p in hoekp], 0.0064, Matrix.Translation((0.3808, 0, 0)) @ m, col, f_roest, 0.0004))
    bijeen(beugel, "stangbeugel")
    erbij(las("las_beugel", [Vector((0.3804 + 0.0072 * i / 20, 0, 0)) + e * 0.0137 + dw * 0.0042 for i in range(21)], 0.0009, col, f_roest, zaad=11))

    # --- dunne stang: gebroken, gespalkt met een spijker en omwikkeld met ijzerdraad ---
    ds = I["dunne_stang"]
    x0, x1, r = ds["x"][0], ds["x"][1], ds["r"]
    ro = ds["as_op"][0]["r"]
    mid = (x0 + x1) / 2

    def stang(a, b_, dy, dz, naam, zaad):
        n = 60
        pad = []
        for i in range(n):
            x = a + (b_ - a) * i / (n - 1)
            u = 1 - abs(x - mid) / (mid - x0)          # 0 aan de voet, 1 bij de breuk
            pad.append((x, -ro + dy * u, dz * u))
        return veeg(naam, pad, lambda i: r * (1 - 0.05 * max(0, noise.noise(Vector((i * 0.6, zaad, 0))))), col, f_zwaar, 24)
    bijeen([stang(x0 - 0.0008, mid - 0.0006, 0.0, 0.0005, "a", 1), stang(mid + 0.0006, x1 + 0.0008, -0.0002, -0.0006, "b", 2)], "dunne_stang", 1)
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
        pad.append((x, min(-ro + p.x, -0.0171), p.y))
    draden = [veeg("wikkel", pad, rd, col, f_zwaar, 8)]
    # de knoop: twee draadeinden om elkaar gedraaid
    y0 = -ro - r - 2 * rs - 0.0002
    for f in (0, math.pi):
        pad = []
        for i in range(60):
            u = i / 59
            rr = 0.00055 + (0.0007 * max(0, u - 0.8) * 5)
            pad.append((mid + 0.0011 + 0.0045 * u * u + rr * math.cos(f + 17 * u), y0 + 0.0006 - 0.0072 * u + 0.0022 * u * u, 0.0012 * u + rr * math.sin(f + 17 * u)))
        draden.append(veeg("eind", pad, rd, col, f_zwaar, 8))
    bijeen(draden, "ijzerdraad")
    erbij(las("las_dunne_boven", boog(x0 + 0.0003, r + 0.0002, 0, 360, (-ro, 0), 40), 0.0008, col, f_roest, True, 12, 0.0012),
          las("las_dunne_onder", boog(x1 - 0.0003, r + 0.0002, 0, 360, (-ro, 0), 40), 0.0008, col, f_roest, True, 13, 0.0012))
    tel["dunne stang"] = 1

    # --- klem 2 ---
    k = I["klem_2"]
    c, (x0, x1), (ri, ru) = tuple(k["middelpunt_yz"]), k["x"], k["r"]
    xs, wand = band(x0, x1, ru, 0.0032)
    hoeken = [a for a in range(0, 360, 2) if a != 90]
    spleet = hoeken.index(88)
    ob = poolblok("klem_2_ring", xs, [ri, ri + 0.004, ru - 0.004, ru], hoeken, lambda i, j: j != spleet, col, roest, c, buiten=wand)
    deuk(ob, 0.00045, c, ru - 0.002, 75, 0.0002, zaad=2)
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
    # las tussen elke zijstang en de boring, op het ondervlak
    for hk, cc in ((45, c45), (135, c135)):
        u = Vector((0, cc[0] - c[0], cc[1] - c[1])).normalized()
        a0 = math.degrees(math.atan2(u.y, u.z))
        erbij(las(f"las_stang_{hk}", boog(x1 + 0.0002, ri - 0.0002, a0 - 17, a0 + 17, c, 40), 0.0011, col, f_roest, zaad=hk))
    # bussen
    erbij(bus("bus_C_eind", (x0, 0.040, 0.0), (-1, 0, 0), 0.005, 0.008, 0.00462, col, f_messing, 0.0009))
    for a in (200, 340):
        erbij(bus(f"bus_D_{a}", punt(x1, 0.034, a, (0.008, 0)), (1, 0, 0), 0.003, 0.006, 0.0021, col, f_messing))
    tel["bus C_eind"], tel["busjes D"] = 1, 2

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
    kit.bevel(deuk(ob, 0.0005, (0, 0), ru - 0.002, 85, 0.00025, zaad=3), 0.0006, 2)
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
    tel["busjes D_eind"], tel["uitsparingen"] = 2, len(ui["hoeken"])
    erbij(las("las_buis_polsklem", boog(x0 - 0.0002, I["hoofdbuis"]["r"] + 0.0002, 0, 360, n=150), 0.0011, col, f_roest, True, 31))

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
    ob = poolblok("polsklem_B", xs, [ri, 0.016, 0.022, ru], hoeken, lambda i, j: True, col, roest, buiten=wand)
    kit.bevel(deuk(ob, 0.0005, (0, 0), ru - 0.002, 95, 0.00025, zaad=6), 0.0006, 2)
    xm, c = (x0 + x1) / 2, (0.0, 0.0)
    erbij(snij(ob, [gat(xm + dx, wand(xm), a, r0, 0.0045) for a, dx, r0 in ((41, 0, 0.0019), (163, 0.0006, 0.0017), (222, -0.0004, 0.0021), (283, 0.0003, 0.0018))] +
               bramen('mes', x0, x1, ru, ((0, 204, 0.004, 0.0010), (1, 176, 0.0045, 0.0010), (0, 262, 0.003, 0.0008), (1, 236, 0.003, 0.0010), (0, 95, 0.004, 0.0010), (1, 60, 0.0035, 0.0009)), col, f_roest)))
    lijst, n = [], k["klinknagels"]
    for i in range(n):
        a = 52 + 360 * i / n + rng.uniform(-3, 3)      # 52: tussen de twee busjes E (134 en 270) door
        p = punt((x0 + x1) / 2 + rng.uniform(-0.0005, 0.0005), wand((x0 + x1) / 2) - 0.0004, a)
        lijst.append(klinknagel(p, buitenwaarts(a), k["klinknagels_r"] * rng.uniform(0.95, 1.08), 0.0020, col, f_zwaar, rng, ring=1.4, ringdik=0.0007))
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
        print(f"[report] voorste punt X {0.26 + 0.02 * vak:.2f}-{0.28 + 0.02 * vak:.2f}: Y {y:.4f} op X {x:.4f}")
    slecht = [p for _, p in kit._eval_points(objs) if math.hypot(p.x - ex, p.y) > 0.0363 and p.x > ex and -p.y > 0.52 * (p.x - ex) + 1e-5]
    zij = max(abs(p.z) for _, p in kit._eval_points(objs) if math.hypot(p.x - ex, p.y) < 0.055)
    print(f"[report] buigkantregel: {len(slecht)} punten erover (buiten 0.0363 van de pen); grootste |Z| binnen 0.055 van de elleboog: {zij:.4f}")
