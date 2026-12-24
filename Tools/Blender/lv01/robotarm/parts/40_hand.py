"""40_hand (v5): polskogel, handring, duimsteun, vier middenhandstangen met een rugplaat, twee dwarsbanden en een duimkap,
twaalf kootjes met gesloten vingertoppen en de afgebroken pink.

Alles wordt per bot gebouwd in de segmentruimte van dat bot (armkit.seg: oorsprong in het gewricht, +X langs het bot,
Z de scharnieras, +Y de palmkant) en met armkit.put op zijn plaats gezet. Eén object per kootje. Elk scharnier: de
kraag, de wangen en de pen zitten aan het vorige deel en staan om de scharnieras van het VOLGENDE bot; de lip van het
volgende deel heeft een boring die 0.0004 ruimer is dan de pen.

De klasse Stuk verzamelt losse, gesloten vormen in één mesh; de vormfuncties hieronder geven elk een bmesh terug.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector, geometry, noise

import armkit
import kit

RINGETJE = 0.0015
# lip/h: schijf van de lip; hals/rh: ronde hals; r: schacht; terug: zo ver voor het gewricht stopt de schacht;
# ring/kraag: stralen; wang, z0, z1: schijven om de scharnieras; pen: straal van de pen
VINGER = dict(lip=0.0064, h=0.0032, hals=0.0075, rh=0.0032, r=0.0044, terug=0.0080, ring=0.0048, kraag=0.0050,
              wang=0.0068, z0=0.0038, z1=0.0064, pen=0.0022, top=0.0050, hoed=0.0120)
DUIM = dict(lip=0.0072, h=0.0036, hals=0.0085, rh=0.0036, r=0.0046, terug=0.0090, ring=0.0056, kraag=0.0058,
            wang=0.0078, z0=0.0042, z1=0.0072, pen=0.0025, top=0.0054, hoed=0.0140)


# ---------- materialen: dezelfde tinten als parts.json, met randen, vuil en ruis op de maat van een vinger ----------
def eigen(key, naam=None, **anders):
    a = dict(kit.LIBRARY[key], edge=0.0005, crevice=0.0065, scale=170.0)
    a["wear_amount"] = min(1.0, a["wear_amount"] * 1.5)
    a["grime"] = 1.0
    a.update(anders)
    m = kit.worn_metal(naam or "40_" + key, **a)
    tree = m.node_tree
    if tree.nodes.get("40_verschuif"):
        return m
    tex = next(n for n in tree.nodes if n.type == "TEX_COORD")
    info = tree.nodes.new("ShaderNodeObjectInfo")
    add = tree.nodes.new("ShaderNodeVectorMath")
    add.name, add.operation = "40_verschuif", "MULTIPLY_ADD"        # random * 7 + objectcoördinaat: elk kootje zijn eigen roest
    add.inputs[1].default_value = (7.0, 5.0, 3.0)
    doelen = [ln.to_socket for ln in tex.outputs["Object"].links]
    tree.links.new(info.outputs["Random"], add.inputs[0])
    tree.links.new(tex.outputs["Object"], add.inputs[2])
    for d in doelen:
        tree.links.new(add.outputs[0], d)
    bump = next(n for n in tree.nodes if n.type == "BUMP")
    bump.inputs["Strength"].default_value = 0.5
    N, L = tree.nodes, tree.links
    bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    vlek = next(n for n in N if n.type == "TEX_NOISE" and n.inputs["Scale"].default_value < 100)
    vlek.inputs["Scale"].default_value = 75.0                       # vlekken van ruim een centimeter, niet per vinger één tint
    vlek.inputs["Detail"].default_value = 6.0
    if key == "rubber_oud":                                         # oud rubber glimt nauwelijks
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
        return m

    def ruis(schaal, van, tot, detail=5.0):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = schaal, detail
        L.new(add.outputs[0], n.inputs["Vector"])
        r = N.new("ShaderNodeMapRange")
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = van, tot
        L.new(n.outputs["Fac"], r.inputs["Value"])
        return r.outputs["Result"]

    def meng(kleur, fac, hoeveel, tint, soort="MIX"):
        f = N.new("ShaderNodeMath")
        f.operation = "MULTIPLY"
        f.inputs[1].default_value = hoeveel
        L.new(fac, f.inputs[0])
        x = N.new("ShaderNodeMixRGB")
        x.blend_type = soort
        x.inputs["Color2"].default_value = kit.srgb(tint)
        L.new(f.outputs[0], x.inputs["Fac"])
        L.new(kleur, x.inputs["Color1"])
        return x.outputs["Color"]
    sterk = {"roest_staal": 1.0, "roest_zwaar": 1.0, "koper_roest": 0.6, "messing_dof": 0.6}.get(key, 0.55)
    korst = ruis(140.0, 0.52, 0.64)                                 # roestkorst in plekken
    putjes = ruis(900.0, 0.56, 0.68, 3.0)                           # donkere putjes van een halve millimeter
    kleur = bsdf.inputs["Base Color"].links[0].from_socket
    kleur = meng(kleur, korst, 0.75 * sterk, "#43220f")
    kleur = meng(kleur, putjes, 0.80 * sterk, "#140c08")
    L.new(kleur, bsdf.inputs["Base Color"])
    ruw = N.new("ShaderNodeMath")
    ruw.operation, ruw.use_clamp = "MULTIPLY_ADD", True
    ruw.inputs[1].default_value = 0.35 * sterk
    L.new(korst, ruw.inputs[0])
    L.new(bsdf.inputs["Roughness"].links[0].from_socket, ruw.inputs[2])
    L.new(ruw.outputs[0], bsdf.inputs["Roughness"])
    met = N.new("ShaderNodeMapRange")
    met.inputs["To Min"].default_value, met.inputs["To Max"].default_value = 1.0, 1.0 - 0.65 * sterk
    L.new(korst, met.inputs["Value"])
    L.new(met.outputs["Result"], bsdf.inputs["Metallic"])
    b2 = N.new("ShaderNodeBump")                                    # korst ligt op, putjes liggen dieper
    b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = 0.6 * sterk, 0.00022
    h = N.new("ShaderNodeMath")
    h.operation = "SUBTRACT"
    L.new(korst, h.inputs[0])
    L.new(putjes, h.inputs[1])
    L.new(h.outputs[0], b2.inputs["Height"])
    L.new(bump.outputs["Normal"], b2.inputs["Normal"])
    L.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    return m


# ---------- vormen ----------
def rond(pts, c, dicht=False, n=2):
    """Rondt de hoeken van een profiel af met straal ongeveer c."""
    pts = [Vector((p[0], p[1])) for p in pts]
    uit = []
    N = len(pts)
    for i, p in enumerate(pts):
        if not dicht and i in (0, N - 1):
            uit.append(p)
            continue
        a, b = pts[i - 1] - p, pts[(i + 1) % N] - p
        if a.length < 1e-9 or b.length < 1e-9 or abs(a.normalized().dot(b.normalized())) > 0.985:
            uit.append(p)
            continue
        ca, cb = min(c, a.length * 0.45), min(c, b.length * 0.45)
        p0, p1 = p + a.normalized() * ca, p + b.normalized() * cb
        for k in range(n + 1):
            t = k / n
            uit.append(p0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + p1 * t * t)
    return [(q.x, q.y) for q in uit]


def rev(prof, as_="X", seg=40, dicht=False, deuk=0.0, freq=260.0, zaad=0.0):
    """Omwentelingslichaam: prof = [(plaats op de as, straal)]. Hoek 0 is +Y om X, en +X om Z."""
    bm = bmesh.new()
    ringen = []
    for a, r in prof:
        rij = []
        for i in range(1 if r < 1e-9 else seg):
            t = math.tau * i / seg
            c, s = math.cos(t), math.sin(t)
            q = Vector((a, r * c, r * s)) if as_ == "X" else Vector((r * c, r * s, a))
            if deuk and r > 1e-9:
                d = noise.noise(q * freq + Vector((zaad, zaad * 1.7, 3.1))) * deuk
                q += (Vector((0, c, s)) if as_ == "X" else Vector((c, s, 0))) * d
            rij.append(bm.verts.new(q))
        ringen.append(rij)
    paren = list(zip(ringen, ringen[1:])) + ([(ringen[-1], ringen[0])] if dicht else [])
    for A, B in paren:
        for i in range(seg):
            j = (i + 1) % seg
            if len(A) == 1 and len(B) == 1:
                break
            if len(A) == 1:
                bm.faces.new((A[0], B[i], B[j]))
            elif len(B) == 1:
                bm.faces.new((A[i], B[0], A[j]))
            else:
                bm.faces.new((A[i], B[i], B[j], A[j]))
    return bm


def _afschuinen(bm, b, seg=2):
    if b > 0:
        ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(30)]
        bmesh.ops.bevel(bm, geom=ed, offset=b, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
    return bm


def doos(x0, x1, y0, y1, z0, z1, b=0.0005):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    return _afschuinen(bm, b)


def prisma(pts, h0, h1, b=0.0004):
    """Veelhoek pts (in het vlak XY) uitgetrokken langs Z van h0 tot h1."""
    bm = bmesh.new()
    A = [bm.verts.new((p[0], p[1], h0)) for p in pts]
    B = [bm.verts.new((p[0], p[1], h1)) for p in pts]
    bm.faces.new(A[::-1])
    bm.faces.new(B)
    n = len(pts)
    for i in range(n):
        bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    return _afschuinen(bm, b)


def zeskant(r, h0, h1, draai=0.0, b=0.0003):
    return prisma([(r * math.cos(draai + math.tau * i / 6), r * math.sin(draai + math.tau * i / 6)) for i in range(6)], h0, h1, b)


def slang(pts, r, seg=10, vloeiend=True, r_van=None):
    """Ronde staaf door de punten; r_van(t) schaalt de straal langs de lengte (0 tot 1)."""
    P = [Vector(p) for p in pts]
    if vloeiend and len(P) > 2:
        Q = []
        for i in range(len(P) - 1):
            a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            for k in range(6):
                t = k / 6
                Q.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        P = Q + [P[-1]]
    bm = bmesh.new()
    raak = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    u = raak[0].orthogonal().normalized()
    vorig = None
    for i, (p, t) in enumerate(zip(P, raak)):
        u = (u - t * u.dot(t)).normalized()
        w = t.cross(u)
        rr = r * (r_van(i / (len(P) - 1)) if r_van else 1.0)
        rij = [bm.verts.new(p + (u * math.cos(math.tau * k / seg) + w * math.sin(math.tau * k / seg)) * rr) for k in range(seg)]
        if vorig:
            for k in range(seg):
                bm.faces.new((vorig[k], vorig[(k + 1) % seg], rij[(k + 1) % seg], rij[k]))
        else:
            bm.faces.new(rij[::-1])
        vorig = rij
    bm.faces.new(vorig)
    return bm


def las(pts, r, zaad=0.0):
    """Een lasrups langs de punten: ribbelig en ongelijk van dikte."""
    P = [Vector(p) for p in pts]
    lengte = sum((b - a).length for a, b in zip(P, P[1:]))
    n = max(6, int(lengte / (r * 0.35)))
    Q, s, i = [], 0.0, 0
    for k in range(n + 1):
        d = lengte * k / n
        while i < len(P) - 2 and d > s + (P[i + 1] - P[i]).length:
            s += (P[i + 1] - P[i]).length
            i += 1
        Q.append(P[i].lerp(P[i + 1], min(1.0, (d - s) / max((P[i + 1] - P[i]).length, 1e-9))))
    return slang(Q, r, 8, False, lambda t: 0.82 + 0.26 * abs(math.sin(t * n * 0.75)) + 0.22 * noise.noise(Vector((t * n * 0.21, zaad, 0))))


def cirkel(x, r, van=0.0, tot=360.0, n=40):
    return [(x, r * math.cos(math.radians(van + (tot - van) * k / n)), r * math.sin(math.radians(van + (tot - van) * k / n))) for k in range(n + 1)]


def boor(bm, gaten, b=0.0005):
    """Haalt de gesloten vormen in `gaten` uit bm en schuint daarna de randen af."""
    def als_object(x, naam):
        bmesh.ops.recalc_face_normals(x, faces=x.faces)
        me = bpy.data.meshes.new(naam)
        x.to_mesh(me)
        x.free()
        o = bpy.data.objects.new(naam, me)
        bpy.context.scene.collection.objects.link(o)
        return o
    ob = als_object(bm, "40_tmp")
    los = [als_object(g, "40_gat") for g in gaten]
    for g in los:
        m = ob.modifiers.new("gat", "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", g
    kit.bevel(ob, b, 2)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    uit = bmesh.new()
    uit.from_mesh(me)
    for o in [ob] + los:
        d = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(d)
    bpy.data.meshes.remove(me)
    return uit


NAAR_Y = Matrix.Rotation(-math.pi / 2, 4, "X")     # +Z wijst daarna naar +Y
NAAR_MIN_Y = Matrix.Rotation(math.pi / 2, 4, "X")
NAAR_X = Matrix.Rotation(math.pi / 2, 4, "Y")
OM = Matrix.Diagonal((1, 1, -1, 1))
T = Matrix.Translation


class Stuk:
    def __init__(self):
        self.bm, self.mats = bmesh.new(), []

    def erbij(self, bm, mat, M=None):
        if M is not None:
            bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if mat not in self.mats:
            self.mats.append(mat)
        me = bpy.data.meshes.new("40_deel")
        bm.to_mesh(me)
        bm.free()
        n = len(self.bm.faces)
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        self.bm.faces.ensure_lookup_table()
        for f in self.bm.faces[n:]:
            f.material_index = self.mats.index(mat)

    def klaar(self, naam, col, bot):
        me = bpy.data.meshes.new(naam)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(38))
        ob = bpy.data.objects.new(naam, me)
        col.objects.link(ob)
        w = ob.modifiers.new("normalen", "WEIGHTED_NORMAL")
        w.keep_sharp = True
        armkit.put(ob, bot)
        kit.adopt(ob)
        return ob


# ---------- onderdelen van een kootje ----------
def kop(s, mat, soort, M, r=0.0025, h=0.00095, draai=0.3):
    """Een kop op z = 0, naar +Z: gleuf, kruis, zeskant of klinknagel."""
    M = M @ Matrix.Rotation(draai, 4, "Z")
    if soort == "nagel":
        s.erbij(rev([(-0.0003, 0), (-0.0003, r), (h * 0.35, r * 0.97), (h * 0.75, r * 0.72), (h, r * 0.3), (h, 0)], "Z", 18), mat, M)
    elif soort == "zeskant":
        s.erbij(zeskant(r, -0.0003, h, 0, 0.00022), mat, M)
    else:
        s.erbij(rev([(-0.0003, 0), (-0.0003, r), (h * 0.45, r), (h * 0.45, 0)], "Z", 24), mat, M)
        n, spleet = (2, 0.00036) if soort == "gleuf" else (4, 0.0003)
        for k in range(n):
            half = math.pi / n
            if n == 2:
                hoek0 = math.asin(spleet / r)
                pts = [(r * math.cos(t), r * math.sin(t)) for t in [hoek0 + (math.pi - 2 * hoek0) * i / 14 for i in range(15)]]
            else:
                hoek0 = math.asin(spleet / r)
                pts = [(spleet, spleet)] + [(r * math.cos(t), r * math.sin(t)) for t in [hoek0 + (math.pi / 2 - 2 * hoek0) * i / 8 for i in range(9)]]
            s.erbij(prisma(pts, h * 0.3, h, 0.00018), mat, M @ Matrix.Rotation(2 * half * k, 4, "Z"))


def scharnier(s, m, J, d, soort="gleuf", kant=1, zaad=0.0, stijl=0, wang_mat=None, lepels=True):
    """Twee ronde wangen met pen en schroefkop. J: oorsprong = gewricht, Z = scharnieras, -X = naar het deel zelf.
    De lepels lopen uit de kraag om de lip heen naar de wangen."""
    r, z0, z1, w, pen = d["wang"], d["z0"], d["z1"], d["terug"], d["pen"]
    zm, hz, metaal = (z0 + z1) / 2, (z1 - z0) / 2, wang_mat or m["staal"]
    for k in (1, -1):
        S = J if k == 1 else J @ OM
        met_kop = k == kant
        if stijl == 0:                                            # opstaande rand, groef, naaf
            prof = [(z0, 0), (z0, r - 0.0002), (z0 + 0.0004, r), (z1 - 0.0011, r), (z1 - 0.0002, r - 0.0008), (z1, r * 0.74),
                    (z1 - 0.0007, r * 0.69), (z1 - 0.0007, r * 0.53), (z1 - 0.0001, r * 0.47), (z1, 0)]
        elif stijl == 1:                                          # twee schijven op elkaar, met een groef in de omtrek
            prof = [(z0, 0), (z0, r - 0.0002), (z0 + 0.0003, r), (z0 + 0.0010, r), (z0 + 0.0011, r - 0.0006), (z0 + 0.0014, r - 0.0006),
                    (z0 + 0.0015, r - 0.0001), (z1 - 0.0005, r - 0.0004), (z1, r - 0.0011), (z1, r * 0.50), (z1 - 0.0005, r * 0.46), (z1 - 0.0005, 0)]
        else:                                                     # bolle kap
            prof = [(z0, 0), (z0, r - 0.0002), (z0 + 0.0003, r), (z1 - 0.0014, r), (z1 - 0.0007, r - 0.0006), (z1 - 0.0003, r * 0.76),
                    (z1 - 0.0007, r * 0.71), (z1 - 0.0004, r * 0.64), (z1, r * 0.46), (z1, 0)]
        s.erbij(rev(rond(prof, 0.00035), "Z", 48, deuk=0.00010, zaad=zaad + k), metaal, S)
        if lepels:
            s.erbij(ovalen([(-(w + 0.0006), zm - 0.0024, 0.0028, hz), (-(w - 0.0003), zm - 0.0012, 0.0038, hz + 0.0001), (-(r + 0.0002), zm, 0.0046, hz),
                            (-(r - 0.0014), zm, 0.0051, hz), (-(r - 0.0032), zm, 0.0046, hz), (-0.0012, zm, 0.0030, hz * 0.9)]), metaal, S)
        if met_kop:
            kop(s, m["grijs"], soort, S @ T((0, 0, z1 - (0.0005 if stijl == 1 else 0.0))), 0.0025, 0.00095, 0.4 + zaad)
        else:                                                     # het omgeklonken eind van de pen
            zk = z1 - (0.0005 if stijl == 1 else 0.0)
            s.erbij(rev([(zk - 0.0004, 0), (zk - 0.0004, 0.0023), (zk + 0.0002, 0.0022), (zk + 0.0005, 0.0014), (zk + 0.0005, 0)], "Z", 20, deuk=0.0002, freq=700, zaad=zaad), m["grijs"], S)
    s.erbij(rev([(-z0 - 0.001, 0), (-z0 - 0.001, pen), (z0 + 0.001, pen), (z0 + 0.001, 0)], "Z", 28), m["grijs"], J)


def ovalen(stations, seg=24):
    """Ronde lepel: ovale doorsneden (x, z van het midden, halve breedte, halve dikte), vloeiend verbonden."""
    n, Q = 5, []
    for i in range(len(stations) - 1):
        for k in range(n):
            f = k / n
            Q.append([p + (q - p) * f for p, q in zip(stations[i], stations[i + 1])])
    Q.append(list(stations[-1]))
    bm, vorig = bmesh.new(), None
    for x, z, hy, hz in Q:
        rij = []
        for i in range(seg):
            c, q = math.cos(math.tau * i / seg), math.sin(math.tau * i / seg)
            rij.append(bm.verts.new((x, hy * math.copysign(abs(c) ** 0.75, c), z + hz * math.copysign(abs(q) ** 0.75, q))))
        if vorig:
            for i in range(seg):
                bm.faces.new((vorig[i], vorig[(i + 1) % seg], rij[(i + 1) % seg], rij[i]))
        else:
            bm.faces.new(rij[::-1])
        vorig = rij
    bm.faces.new(vorig)
    return bm


def lip(s, m, d, pen=None, mat=None):
    """Lipschijf met boring en een groef over het midden, en de ronde hals."""
    r, h, b = d["lip"], d["h"], (pen or d["pen"]) + 0.0004
    prof = [(-h, b), (-h, r), (-0.0008, r), (-0.0004, r - 0.0005), (0.0004, r - 0.0005), (0.0008, r), (h, r), (h, b)]
    s.erbij(rev(rond(prof, 0.0005, True), "Z", 48, True), mat or m["staal"])
    s.erbij(rev([(0.0046, 0), (0.0046, d["rh"]), (d["hals"] + 0.0004, d["rh"]), (d["hals"] + 0.0004, 0)], "X", 32), mat or m["staal"])


def schacht(s, mat, x0, x1, r, zaad, deuk=0.00030, bocht=0.0, fn=None):
    n = max(8, int((x1 - x0) / 0.0008))
    prof = [(x0, 0)] + [(x0 + (x1 - x0) * i / n, r if fn is None else fn(x0 + (x1 - x0) * i / n)) for i in range(n + 1)] + [(x1, 0)]
    bm = rev(prof, "X", 40, deuk=deuk, zaad=zaad)
    if bocht:
        for v in bm.verts:
            v.co.y -= bocht * math.sin(math.pi * max(0, min(1, (v.co.x - x0) / (x1 - x0))))
    s.erbij(bm, mat)


def kraag(s, mat, x0, x1, r, c=0.0005, zaad=0.0, M=None):
    s.erbij(rev(rond([(x0, 0), (x0, r), (x1, r), (x1, 0)], c), "X", 40, deuk=0.00018, zaad=zaad), mat, M)


def draadwikkel(s, mat, x0, x1, r, dik=0.00045, M=None, kant=math.pi, zaad=0.0):
    """IJzerdraad om een stang, met een getwijnd eindje dat uitsteekt."""
    n = int((x1 - x0) / (dik * 2.05))
    pts = []
    for i in range(n * 16 + 1):
        t = i / 16
        x = x0 + (x1 - x0) * t / n + 0.00016 * math.sin(t * 1.9 + zaad)
        rr = r + dik * 0.75 + 0.00012 * math.sin(t * 3.3 + zaad)
        pts.append((x, rr * math.cos(kant + t * math.tau), rr * math.sin(kant + t * math.tau)))
    s.erbij(slang(pts, dik, 7, False), mat, M)
    u = Vector((0, math.cos(kant), math.sin(kant)))
    w = Vector((1, 0, 0)).cross(u)
    voet = Vector(((x0 + x1) / 2, 0, 0)) + u * (r + dik)
    for f in (0, math.pi):
        tw = [voet + u * (0.0034 * k / 20) + w * (0.0012 * (k / 20) ** 2) + (Vector((1, 0, 0)) * math.cos(f + k * 0.8) + w * math.sin(f + k * 0.8)) * dik * 0.85 for k in range(21)]
        s.erbij(slang(tw, dik * 0.9, 6, False), mat, M)


def slangklem(s, m, x, r, b=0.0045, M=Matrix.Identity(4)):
    """Klemband met schroefhuisje op de rugkant (-Y)."""
    s.erbij(rev(rond([(x - b / 2, r - 0.0006), (x - b / 2, r + 0.0006), (x + b / 2, r + 0.0006), (x + b / 2, r - 0.0006)], 0.0002, True), "X", 40, True), m["grijs"], M)
    s.erbij(doos(x - b * 0.42, x + b * 0.42, -r - 0.0027, -r - 0.0002, -0.0027, 0.0025, 0.0005), m["grijs"], M)
    kop(s, m["grijs"], "gleuf", M @ T((x, -r - 0.0014, 0.0025)), 0.0014, 0.0012, 0.9)


def moer(s, mat, x0, x1, r, draai=0.2, M=Matrix.Identity(4)):
    s.erbij(zeskant(r, x0, x1, draai, 0.0004), mat, M @ NAAR_X)


def gewricht(richting, volgend, bot):
    """Het frame van het volgende scharnier in de segmentruimte van `bot`: Z = scharnieras van `volgend`, X = verder."""
    J = armkit.seg(bot).inverted() @ armkit.seg(volgend)
    z = J.to_3x3().col[2].normalized()
    x = Vector(richting)
    x = (x - z * x.dot(z)).normalized()
    M = Matrix.Identity(4)
    M.col[0].xyz, M.col[1].xyz, M.col[2].xyz, M.col[3].xyz = x, z.cross(x), z, J.translation
    return M


def kraageind(s, m, d, L, zaad, M=None, mat=None, ring_mat=None):
    """Einde van een schacht: ringetje tot L - terug, dan de kraag; die stopt 0.0007 voor de lip van het volgende deel."""
    e = L - d["terug"]
    kraag(s, ring_mat or m["staal"], e - RINGETJE, e - 0.0002, d["ring"], 0.0004, zaad, M)
    kraag(s, mat or m["staal"], e - 0.0002, L - d["lip"] - 0.0007, d["kraag"], 0.0003, zaad + 3, M)


# ---------- kootjes ----------
def top(s, m, d, L, soort, zaad):
    """Topkootje: schacht en vingerhoed als één gesloten vorm: een cilinder over de laatste d["hoed"] met een halve bol als eind."""
    R, r, x0, xc = d["top"], d["r"], d["hals"], L - d["top"]
    xh = L - d["hoed"]                                            # hier begint de hoed

    def straal(x):
        if x >= xc:
            return math.sqrt(max(0.0, R * R - (x - xc) ** 2))
        return r + (R - r) * max(0.0, min(1.0, (x - xh) / 0.0005))
    xs = [x0 + (xh - x0) * i / 12 for i in range(13)] + [xh + 0.0005 * i / 3 for i in range(1, 4)]
    xs += [xh + 0.0005 + (xc - xh - 0.0005) * i / 12 for i in range(1, 13)] + [xc + R * math.sin(math.pi / 2 * i / 18) for i in range(1, 18)]
    s.erbij(rev([(x0, 0)] + [(x, straal(x)) for x in xs] + [(L, 0)], "X", 48, deuk=0.00022, freq=210, zaad=zaad), m["staal"])
    kraag(s, m["staal"], x0, x0 + RINGETJE, d["ring"], 0.0004, zaad)
    # de ril op de overgang: bij elke vinger anders
    if soort == "moer":
        moer(s, m["zwaar"], xh - 0.0016, xh + 0.0006, R + 0.0007, 0.35)
    elif soort == "las":
        s.erbij(las(cirkel(xh - 0.0001, R - 0.0001, 15, 372, 32), 0.0006, zaad), m["zwaar"])
    else:
        kraag(s, m["staal"], xh - 0.0010, xh + 0.0006, R + 0.0006, 0.0004, zaad)
    s.erbij(rev([(xh + 0.0019, R - 0.0004), (xh + 0.0023, R + 0.0003), (xh + 0.0029, R + 0.0003), (xh + 0.0033, R - 0.0004)], "X", 40, True, deuk=0.00015, zaad=zaad), m["staal"])
    for k in (1, -1):                                             # klinknagel dwars door de hoed
        kop(s, m["grijs"], "nagel", (Matrix.Identity(4) if k == 1 else OM) @ T((xc - 0.0014, -0.0008, R - 0.0002)), 0.0015, 0.0007)
    # rubber: een gesloten kussen dat aan de randen in het metaal duikt
    nu, nv, half = 30, 28, math.radians(50)
    a0, a1 = -0.0030, R * math.radians(58)                        # booglengte vanaf het midden van de bol
    bm, buiten, binnen = bmesh.new(), [], []
    for i in range(nu + 1):
        u = i / nu
        a = a0 + (a1 - a0) * u
        f = max(0.0, a / R)
        x, r = (xc + a, straal(xc + a)) if a <= 0 else (xc + R * math.sin(f), R * math.cos(f))
        rij, rij2 = [], []
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            t = v * half * math.sqrt(max(0.05, 1 - abs(2 * u - 1) ** 3))
            rand = min(1.0, 5 * u, 5 * (1 - u), 4 * (1 - abs(v)))
            dik = -0.0004 + 0.0014 * rand * (2 - rand)
            if 0.25 < u < 0.72 and int(u * 22) % 3 == 0:
                dik -= 0.0003 * rand
            for q, lijst in ((dik, rij), (-0.0010, rij2)):
                rr = r + q * math.cos(f)
                lijst.append(bm.verts.new((x + q * math.sin(f), rr * math.cos(t), rr * math.sin(t))))
        buiten.append(rij)
        binnen.append(rij2)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((buiten[i][j], buiten[i + 1][j], buiten[i + 1][j + 1], buiten[i][j + 1]))
            bm.faces.new((binnen[i][j], binnen[i][j + 1], binnen[i + 1][j + 1], binnen[i + 1][j]))
        for j in (0, nv):
            bm.faces.new((buiten[i][j], buiten[i + 1][j], binnen[i + 1][j], binnen[i][j]))
    for i in (0, nu):
        for j in range(nv):
            bm.faces.new((buiten[i][j], buiten[i][j + 1], binnen[i][j + 1], binnen[i][j]))
    s.erbij(bm, m["rubber"])


# schacht = hoe de schacht eruitziet; kop, kant en stijl = de schroefkop en de wangen van het scharnier aan het einde
KOOTJES = {
    "thumb_01_r": dict(schacht="band", kop="gleuf", kant=1, stijl=0), "thumb_02_r": dict(schacht="las", kop="kruis", kant=1, stijl=1),
    "index_01_r": dict(schacht="draad", kop="gleuf", kant=1, stijl=0), "index_02_r": dict(schacht="moer", kop="kruis", kant=1, stijl=2),
    "middle_01_r": dict(schacht="las_krom", kop="zeskant", kant=1, stijl=1), "middle_02_r": dict(schacht="tap", kop="gleuf", kant=1, stijl=0),
    "ring_01_r": dict(schacht="klem", kop="kruis", kant=-1, stijl=2), "ring_02_r": dict(schacht="zeskant", kop="gleuf", kant=-1, stijl=0),
    "thumb_03_r": dict(top="las"), "index_03_r": dict(top="ring"), "middle_03_r": dict(top="moer"), "ring_03_r": dict(top="las"),
}


def kootje(bot, col, m, zaad):
    d = DUIM if bot.startswith("thumb") else VINGER
    L, spec, s = armkit.lengte(bot), KOOTJES[bot], Stuk()
    lip(s, m, d, 0.0022 if bot == "thumb_01_r" else None)          # de pen in de duimsteun is die van een vinger
    if "top" in spec:
        top(s, m, d, L, spec["top"], zaad)
        return s.klaar("40_" + bot, col, bot)
    x0, x1, r, soort = d["hals"], L - d["terug"], d["r"], spec["schacht"]
    kraag(s, m["staal"], x0, x0 + RINGETJE, d["ring"], 0.0004, zaad)
    lang, xm = x1 - x0, (x0 + x1) / 2
    if soort == "draad":                                          # gebarsten en met ijzerdraad hersteld
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00012)
        s.erbij(las([(x0 + 0.004, -r * 0.6, r * 0.8), (xm, -r * 0.75, r * 0.66), (x1 - 0.004, -r * 0.6, r * 0.8)], 0.0004, zaad), m["zwaar"])
        draadwikkel(s, m["koper"], xm - 0.0042, xm + 0.0030, r, 0.0004, zaad=zaad)
    elif soort == "las_krom":                                     # gebroken, krom weer aan elkaar gelast
        b = lang * math.tan(math.radians(1.5)) / 2
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00012, bocht=b)
        s.erbij(las(cirkel(xm, r, 20, 385, 36), 0.0007, zaad), m["zwaar"], T((0, -b, 0)))
        s.erbij(las(cirkel(xm + 0.0011, r - 0.0001, 100, 290, 24), 0.0005, zaad + 1), m["zwaar"], T((0, -b, 0)))
    elif soort == "klem":                                         # een slangklem over een oude scheur
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00015)
        slangklem(s, m, x0 + lang * 0.62, r + 0.0001, 0.0038)
        kraag(s, m["zwaar"], x0 + lang * 0.24, x0 + lang * 0.33, r + 0.0008, zaad=zaad)
    elif soort == "band":                                         # klemband met een bout
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00015)
        kraag(s, m["zwaar"], xm - 0.0022, xm + 0.0020, r + 0.0008, 0.0004, zaad)
        kop(s, m["grijs"], "zeskant", T((xm, -(r + 0.0007), 0)) @ NAAR_MIN_Y, 0.0017, 0.0011, 0.5)
    elif soort == "moer":
        schacht(s, m["staal"], x0, x1, r, zaad, 0.0001)
        moer(s, m["zwaar"], x0 + lang * 0.50, x0 + lang * 0.68, r + 0.0010, 0.25)
    elif soort == "tap":                                          # een stuk draadstang
        schacht(s, m["grijs"], x0, x1, r, zaad, 0.00005, fn=lambda x: r - 0.0004)
        x = x0 + RINGETJE + 0.0002
        while x < x1 - RINGETJE - 0.0008:
            s.erbij(rev([(x, r - 0.0006), (x + 0.00036, r), (x + 0.00072, r - 0.0006)], "X", 36, True), m["grijs"])
            x += 0.00078
    elif soort == "zeskant":                                      # vervangen stuk van zeskantstaal
        moer(s, m["grijs"], x0, x1, 0.0040, 0.2)
    else:
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00015)
        s.erbij(las(cirkel(xm, r - 0.0001, 20, 370, 36), 0.0006, zaad), m["zwaar"])
    n = {"01": "02", "02": "03"}[bot[-4:-2]]
    knok = m["messing"] if bot == "ring_02_r" else None
    kraageind(s, m, d, L, zaad, mat=knok)
    scharnier(s, m, gewricht((1, 0, 0), bot[:-4] + n + "_r", bot), d, spec["kop"], spec["kant"], zaad, spec["stijl"], knok)
    return s.klaar("40_" + bot, col, bot)


def pinkstomp(col, m):
    d, s, zaad = VINGER, Stuk(), 8.3
    lip(s, m, d)
    x0 = d["hals"]
    kraag(s, m["staal"], x0, x0 + RINGETJE, d["ring"], 0.0004, zaad)
    n, r1, r2 = 64, d["r"], 0.0031
    bm, ringen, rand = bmesh.new(), [], []
    for i in range(n):
        t = math.tau * i / n
        c = Vector((math.cos(t) * 1.7, math.sin(t) * 1.7, 2.2))
        rand.append(max(0.0112, min(0.0160, 0.0142 + 0.0042 * noise.noise(c) + 0.0020 * noise.noise(c * 3.1))))
    for f, r in ((0.0, r1), (0.35, r1), (0.7, r1), (1.0, r1 + 0.0003), (1.0, r2 + 0.0004), (0.6, r2 + 0.0001), (0.0, r2)):
        ringen.append([bm.verts.new((x0 + (rand[i] - x0) * f, r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n))) for i in range(n)])
    for A, B in list(zip(ringen, ringen[1:])) + [(ringen[-1], ringen[0])]:
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], B[i], B[j], A[j]))
    s.erbij(bm, m["staal"])
    s.erbij(rev([(x0, 0), (x0, 0.0034), (0.0124, 0.0033), (0.0129, 0.0016), (0.0123, 0)], "X", 30, deuk=0.0005, freq=500, zaad=2), m["zwaar"])
    s.erbij(slang([(0.0095, 0.0008, 0.0006), (0.0140, 0.0012, 0.0008), (0.0172, 0.0000, 0.0026), (0.0182, -0.0022, 0.0030), (0.0200, -0.0032, 0.0018)], 0.0005, 8), m["koper"])
    return s.klaar("40_pinkstomp", col, "pinky_01_r")


# ---------- de hand zelf ----------
def pols(col, m):
    s = Stuk()
    s.erbij(rev([(-0.012, 0)] + [(-0.012 * math.cos(math.pi * i / 28), 0.012 * math.sin(math.pi * i / 28)) for i in range(1, 28)] + [(0.012, 0)], "X", 48), m["grijs"])
    schacht(s, m["grijs"], 0.008, 0.0245, 0.006, 1.2, 0.00012)
    s.erbij(las(cirkel(0.0224, 0.0062, n=40), 0.0008, 4.0), m["zwaar"])
    return s.klaar("40_polskogel", col, "hand_r")


RY, RZ0, RUIT, RIN = -0.0035, 0.0205, 0.0087, 0.0056            # stadion van de ring: hart y, halve rechte zijde, stralen


def stadion(r, deuk=0.0, zaad=0.0):
    """Omtrek van de ring als (u, v) = (-z, y), met deuken naar binnen."""
    pts = [(-RZ0 + 2 * RZ0 * i / 16, -r) for i in range(16)]
    pts += [(RZ0 + r * math.sin(math.pi * i / 18), -r * math.cos(math.pi * i / 18)) for i in range(18)]
    pts += [(RZ0 - 2 * RZ0 * i / 16, r) for i in range(16)]
    pts += [(-RZ0 - r * math.sin(math.pi * i / 18), r * math.cos(math.pi * i / 18)) for i in range(18)]
    uit = []
    for u, v in pts:
        f = 1 - deuk * max(0.0, noise.noise(Vector((u * 110, v * 90, zaad)))) / r
        uit.append((max(-RZ0, min(RZ0, u)) + (u - max(-RZ0, min(RZ0, u))) * f, v * f + RY))
    return uit


def handring(col, m):
    """Ovale geklonken band met een dwarsplaat op het achtervlak; vierkante gaten in de plaat en vensters in de band."""
    s = Stuk()

    def uitgetrokken(pts, x0, x1):
        bm = prisma(pts, x0, x1, 0)
        bmesh.ops.transform(bm, matrix=NAAR_X, verts=bm.verts)
        return bm

    def vierkant(z, y, b, h):
        return doos(0.015, 0.0265, y - h / 2, y + h / 2, z - b / 2, z + b / 2, 0)
    gaten = [uitgetrokken(stadion(RIN), 0.0260, 0.0400)]
    gaten += [vierkant(0.0095, -0.0014, 0.0056, 0.0058), vierkant(0.0162, -0.0014, 0.0050, 0.0058),
              vierkant(-0.0149, -0.0016, 0.0044, 0.0056), vierkant(-0.0088, 0.0005, 0.0040, 0.0030)]
    for z, b in ((0.0125, 0.0060), (-0.0022, 0.0056), (-0.0148, 0.0058)):                     # rug
        gaten.append(doos(0.0268, 0.0268 + 0.0052, -0.0200, -0.0070, z - b / 2, z + b / 2, 0))
    for z, b in ((0.0060, 0.0060), (-0.0125, 0.0062)):                                        # palm
        gaten.append(doos(0.0272, 0.0272 + 0.0050, 0.0, 0.0200, z - b / 2, z + b / 2, 0))
    s.erbij(boor(uitgetrokken(stadion(RUIT, 0.0007, 3.0), 0.0220, 0.0360), gaten, 0.0005), m["staal"])
    for x, z, k in ((0.0292, 0.0198, -1), (0.0300, 0.0052, -1), (0.0288, -0.0086, -1), (0.0296, -0.0208, -1),
                    (0.0298, 0.0128, 1), (0.0290, -0.0036, 1), (0.0300, -0.0200, 1)):
        kop(s, m["grijs"], "nagel", T((x, RY + k * (RUIT - 0.0002), z)) @ (NAAR_Y if k > 0 else NAAR_MIN_Y), 0.0020, 0.00095)
    kop(s, m["grijs"], "nagel", T((0.0292, RY, -RZ0 - RUIT + 0.0002)) @ OM @ T((0, 0, 0)), 0.0020, 0.00095)
    s.erbij(las([(0.0352, RY - RUIT + 0.0002, 0.0235 - 0.0004 * i) for i in range(12)], 0.0005, 2), m["zwaar"])
    for zz in (0.018, -0.018):                                    # busjes voor de polsdraden E
        M = T((0, -0.008, zz))
        s.erbij(rev(rond([(0.0225, 0.00195), (0.0225, 0.0025), (0.0160, 0.0025), (0.0160, 0.00195)], 0.00015, True), "X", 28, True), m["messing"], M)
        s.erbij(rev(rond([(0.0225, 0.0020), (0.0225, 0.0033), (0.0212, 0.0033), (0.0212, 0.0020)], 0.0003, True), "X", 28, True), m["messing"], M)
    return s.klaar("40_handring", col, "hand_r")


def duimsteun(col, m):
    """Wangen om de scharnieras van thumb_01_r. De onderste wang zit op een voetstrip in de ring; de bovenste hangt aan
    een ruggetje achter de lip langs, aan de kant waar de duim nooit komt."""
    s, d = Stuk(), dict(DUIM, pen=0.0022)
    J = armkit.seg("hand_r").inverted() @ armkit.seg("thumb_01_r")
    R = J @ Matrix.Rotation(math.radians(RUG), 4, "Z")            # +X van R wijst naar het ruggetje
    scharnier(s, m, R @ Matrix.Rotation(math.pi, 4, "Z"), d, "gleuf", 1, 6.0, 0, lepels=False)
    zm, hz = (d["z0"] + d["z1"]) / 2, (d["z1"] - d["z0"]) / 2
    # beugel: van de ene wang achter de lip langs naar de andere, in één gebogen strip
    pad = [(0.0030, zm), (0.0062, zm), (0.0082, zm - 0.0006), (0.0093, zm - 0.0024), (0.0095, 0.0)]
    pad = pad + [(x, -z) for x, z in pad[-2::-1]]
    bm, vorig = bmesh.new(), None
    for i, (x, z) in enumerate(pad):
        a, b = pad[max(i - 1, 0)], pad[min(i + 1, len(pad) - 1)]
        t = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized()
        nr = Vector((-t.z, 0, t.x)) * (hz * 0.92)
        rij = [bm.verts.new(Vector((x, 0, z)) + nr * p + Vector((0, q * 0.0045, 0))) for p, q in ((-1, -0.8), (-0.6, -1), (0.6, -1), (1, -0.8), (1, 0.8), (0.6, 1), (-0.6, 1), (-1, 0.8))]
        if vorig:
            for k in range(8):
                bm.faces.new((vorig[k], vorig[(k + 1) % 8], rij[(k + 1) % 8], rij[k]))
        else:
            bm.faces.new(rij[::-1])
        vorig = rij
    bm.faces.new(vorig)
    s.erbij(bm, m["staal"], R)
    kop(s, m["grijs"], "nagel", R @ T((0.0106, 0.0002, 0.0)) @ NAAR_X, 0.0018, 0.0009)
    s.erbij(doos(-0.0050, 0.0050, -0.0025, 0.0025, -0.0170, -0.0070, 0.0005), m["staal"], R)       # de strip: ongewijzigd
    # lasrups waar de strip het vlak van de ring raakt
    for y in (-0.0025, 0.0025):
        rij = []
        for i in range(15):
            x = -0.0046 + 0.0092 * i / 14
            for k in range(60):
                p = R @ Vector((x, y, -0.0070 - 0.0100 * k / 59))
                if math.hypot(p.y - RY, max(abs(p.z) - RZ0, 0.0)) <= RUIT:
                    if 0.0225 < p.x < 0.0355:
                        rij.append(p)
                    break
        if len(rij) > 3:
            s.erbij(las(rij, 0.0007, 5.0 + y), m["zwaar"])
    return s.klaar("40_duimsteun", col, "hand_r")


RUG = 235.0


def middenhand(vinger, col, m, zaad):
    s, d, r = Stuk(), VINGER, 0.0036
    H = armkit.seg("hand_r").inverted()
    a = H @ armkit.oorsprong(vinger + "_metacarpal_r")
    b = H @ armkit.oorsprong(vinger + "_01_r")
    D = (b - a).length
    J = gewricht((b - a).normalized(), vinger + "_01_r", "hand_r")
    x = (b - a).normalized()
    z = J.to_3x3().col[2]
    z = (z - x * z.dot(x)).normalized()
    S = Matrix.Identity(4)
    S.col[0].xyz, S.col[1].xyz, S.col[2].xyz, S.col[3].xyz = x, z.cross(x), z, a
    begin, eind = (0.0245 - a.x) / x.x, D - d["terug"]            # van in de dwarsplaat tot voor de knokkel
    n, bocht = 44, {"ring": 0.0007, "pinky": -0.0005}.get(vinger, 0.0)
    bm = rev([(begin, 0)] + [(begin + (eind - begin) * i / n, r) for i in range(n + 1)] + [(eind, 0)], "X", 32, deuk=0.00018, zaad=zaad)
    for v in bm.verts:
        v.co.y += bocht * math.sin(math.pi * max(0, min(1, v.co.x / eind)))
    s.erbij(bm, m["zwaar"], S)
    moer(s, m["staal"], begin + 0.0014, begin + 0.0038, 0.0047, zaad, S)
    B = S @ T((0, bocht * 0.95, 0))
    if vinger == "index":                                         # verbindingsbus
        kraag(s, m["staal"], 0.0170, 0.0184, 0.0050, 0.0004, zaad, S)
        kraag(s, m["staal"], 0.0184, 0.0236, 0.0044, 0.0003, zaad, S)
        kraag(s, m["staal"], 0.0236, 0.0250, 0.0050, 0.0004, zaad + 1, S)
    elif vinger == "middle":                                      # draadeind met borgmoer
        for k in range(16):
            x0 = 0.0060 + k * 0.00080
            s.erbij(rev([(x0, r - 0.0003), (x0 + 0.0004, r + 0.0004), (x0 + 0.00078, r - 0.0003)], "X", 28, True), m["zwaar"], S)
        moer(s, m["grijs"], 0.0190, 0.0214, 0.0052, 0.7, S)
        kraag(s, m["staal"], 0.0214, 0.0222, 0.0054, 0.0002, zaad, S)
    elif vinger == "ring":
        kraag(s, m["staal"], 0.0140, 0.0156, 0.0049, 0.0004, zaad, B)
        draadwikkel(s, m["koper"], 0.0220, 0.0276, r, 0.00042, B, kant=2.6, zaad=zaad)
    else:                                                         # een stuk pijp over een breuk gelast
        s.erbij(las(cirkel(0.0136, r + 0.0001, 0, 360, 30), 0.0006, zaad), m["staal"], B)
        kraag(s, m["staal"], 0.0140, 0.0206, 0.0045, 0.0004, zaad, B)
        s.erbij(las(cirkel(0.0210, r + 0.0001, 40, 380, 30), 0.0006, zaad + 1), m["staal"], B)
    # trekdraad: van een oogje op de stang, naast de stang onder de rugplaat door, en voorbij band 2 door een oogje in de
    # plaat naar boven, naar de kraag bij de knokkel
    N, kant = S.inverted(), 1 if vinger == "pinky" else -1
    xk = (S @ Vector((eind - 0.0008, 0, 0))).x
    xg = band_x(1, b.z) + 0.0052
    zij = lambda x: as_z(vinger, x) + kant * 0.0062
    pad = [(0.0375, zij(0.0375), 0.0020)]
    for i in range(7):
        x = 0.040 + (xg - 0.0065 - 0.040) * i / 6
        pad.append((x, zij(x) + 0.0004 * math.sin(i * 1.7 + zaad), 0.0021 + 0.0004 * math.sin(i * 2.3 + zaad)))
    pad += [(xg - 0.0030, as_z(vinger, xg) + kant * 0.0036, 0.0040), (xg - 0.0008, as_z(vinger, xg) + kant * 0.0006, 0.0056)]
    for i in range(6):
        x = xg + 0.0010 + (xk + 0.0002 - xg - 0.0010) * i / 5
        pad.append((x, as_z(vinger, x), (0.0067, 0.0074, 0.0077, 0.0077, 0.0076, 0.0076)[i]))
    s.erbij(slang([N @ vlak(*q) for q in pad], 0.0008, 10), m["zwaar"], S)
    torus = lambda: rev(rond([(-0.0008, 0.0006), (-0.0008, 0.0016), (0.0008, 0.0016), (0.0008, 0.0006)], 0.0003, True), "X", 20, True)
    s.erbij(torus(), m["staal"], S @ T(N @ vlak(xk, as_z(vinger, xk), 0.0076)))
    s.erbij(torus(), m["staal"], S @ T(N @ vlak(0.0400, zij(0.0400), 0.0021)))
    s.erbij(slang([N @ vlak(0.0400, as_z(vinger, 0.0400) + kant * q, 0.0016) for q in (0.0030, 0.0050)], 0.0009, 10, False), m["staal"], S)
    s.erbij(rev(rond([(-0.0004, 0.0010), (-0.0004, 0.0023), (0.0004, 0.0022), (0.0007, 0.0016), (0.0005, 0.0010)], 0.0002, True), "Z", 24, True),
            m["messing"] if vinger == "middle" else m["grijs"], op_plaat(xg, as_z(vinger, xg), PLAAT_U))     # het oogje in de plaat
    s.erbij(slang([N @ vlak(xk, as_z(vinger, xk), o) for o in (0.0042, 0.0064)], 0.0009, 10, False), m["staal"], S)     # voetje op de kraag
    kraageind(s, m, d, D, zaad, S)
    scharnier(s, m, J, d, {"index": "kruis", "middle": "gleuf", "ring": "gleuf", "pinky": "gleuf"}[vinger],
              1 if vinger != "pinky" else -1, zaad, {"index": 1, "middle": 0, "ring": 1, "pinky": 2}[vinger])
    return s.klaar("40_middenhand_" + vinger, col, "hand_r")


# ---------- rugplaat, dwarsbanden en duimkap: de rug van de hand ----------
VIER = ("pinky", "ring", "middle", "index")                       # oplopend in z
BOCHT = {"ring": 0.0007, "pinky": -0.0005}
PLAAT_O, PLAAT_U = 0.0041, 0.0061                                 # onder- en bovenvlak, vanaf de assen van de stangen
PLAAT_X0 = 0.0360
RAND = 0.0066                                                     # de zijrand: 0.003 buiten de stang (r 0.0036)
_AS = {}


def _as(vinger):
    if vinger not in _AS:
        H = armkit.seg("hand_r").inverted()
        _AS[vinger] = (H @ armkit.oorsprong(vinger + "_metacarpal_r"), H @ armkit.oorsprong(vinger + "_01_r"))
    return _AS[vinger]


def as_z(vinger, x):
    a, b = _as(vinger)
    return a.z + (b.z - a.z) * (x - a.x) / (b.x - a.x)


def as_y(vinger, x):
    a, b = _as(vinger)
    t = (x - a.x) / (b.x - a.x)
    return a.y + (b.y - a.y) * t + BOCHT.get(vinger, 0.0) * math.sin(math.pi * max(0.0, min(1.0, t)))


def boog(x, z):
    """De lijn door de assen van de vier stangen op plaats x: (y, dy/dz) op z. Buiten index en pinky rolt ze naar de palm."""
    K = [(as_z(v, x), as_y(v, x)) for v in VIER]
    K = [(K[0][0] - 0.0085, K[0][1] + 0.0040)] + K + [(K[3][0] + 0.0085, K[3][1] + 0.0034)]
    h = [(q[1] - p[1]) / (q[0] - p[0]) for p, q in zip(K, K[1:])]
    t = [h[0]] + [(p + q) / 2 for p, q in zip(h, h[1:])] + [h[-1]]
    if z <= K[0][0]:
        return K[0][1] + t[0] * (z - K[0][0]), t[0]
    if z >= K[-1][0]:
        return K[-1][1] + t[-1] * (z - K[-1][0]), t[-1]
    i = next(i for i in range(5) if z <= K[i + 1][0])
    (z0, y0), (z1, y1) = K[i], K[i + 1]
    d = z1 - z0
    u = (z - z0) / d
    y = y0 * (1 + 2 * u) * (1 - u) ** 2 + t[i] * d * u * (1 - u) ** 2 + y1 * u * u * (3 - 2 * u) + t[i + 1] * d * u * u * (u - 1)
    dy = (6 * u * u - 6 * u) * (y0 - y1) / d + t[i] * (1 - u) * (1 - 3 * u) + t[i + 1] * u * (3 * u - 2)
    return y, dy


def vlak(x, z, o):
    """Punt in het handsegment op afstand o boven (rugkant) de lijn door de stangassen."""
    y, dy = boog(x, z)
    w = math.sqrt(1 + dy * dy)
    return Vector((x, y - o / w, z + o * dy / w))


def nrm(x, z):
    return (vlak(x, z, 0.001) - vlak(x, z, 0.0)).normalized()


def op_plaat(x, z, o, draai=0.0):
    """Frame op de plaat: +Z wijst van de handrug weg."""
    n = nrm(x, z)
    ex = Vector((1, 0, 0))
    M = Matrix.Identity(4)
    M.col[0].xyz, M.col[1].xyz, M.col[2].xyz, M.col[3].xyz = ex, n.cross(ex), n, vlak(x, z, o)
    return M


def voorrand(z):
    """x van de voorrand: 0.010 voor de lijn van de knokkels."""
    K = [(_as(v)[1].z, _as(v)[1].x - 0.0100) for v in VIER]
    if z <= K[0][0]:
        return K[0][1]
    for (z0, x0), (z1, x1) in zip(K, K[1:]):
        if z <= z1:
            return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
    return K[-1][1]


def band_x(i, z):
    """Hart van dwarsband i op z: op een en op twee derde van de plaat, dus schuin, want de plaat is bij de pink korter."""
    zi, zp = 0.0265, -0.0330
    lang = [PLAAT_X0 + (voorrand(q) - PLAAT_X0) * (i + 1) / 3 for q in (zp, zi)]
    return lang[0] + (lang[1] - lang[0]) * (z - zp) / (zi - zp) + (0.0010 if i == 0 else 0.0)


def _dicht_op(pts, stap):
    """Een gesloten lijn met punten op hoogstens `stap` van elkaar."""
    uit = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / stap + 0.5))
        uit += [a.lerp(b, k / n) for k in range(n)]
    return uit


def _opp(pts):
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))


def _krimp(pts, d):
    """Schuift een gesloten lijn (tegen de klok in) d naar binnen."""
    uit, n = [], len(pts)
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        uit.append(p + Vector((-t.y, t.x)) * d)
    return uit


def _binnen(p, pts):
    r = False
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
            r = not r
    return r


SCHEUR = -0.0088                                                  # z van de scheur in de voorrand, tussen de draden van ring en middel
VENSTERS = [  # (x, z), hoeken van de uitsparingen: elk loopt onder een band door
    [(0.0544, 0.0052), (0.0538, 0.0218), (0.0772, 0.0230), (0.0764, 0.0058)],          # tussen middel en index, onder band 2
    [(0.0395, -0.0282), (0.0402, -0.0095), (0.0580, -0.0106), (0.0572, -0.0232), (0.0540, -0.0322)],     # over ring en pinky, onder band 1
]


def rugplaat(col, m):
    s = Stuk()
    zr = [as_z("index", x) + RAND for x in (0.036, 0.048, 0.060, 0.072, voorrand(0.0289))]
    xr = [0.036, 0.048, 0.060, 0.072, voorrand(0.0289)]
    zl = [as_z("pinky", x) - RAND * 0.92 for x in (0.036, 0.048, 0.060, voorrand(-0.0395))]
    xl = [0.036, 0.048, 0.060, voorrand(-0.0395)]
    xf = voorrand(SCHEUR)
    omtrek = list(zip(xl, zl))                                    # pinkzijde, naar voren
    zv = [zl[-1] + 0.004, -0.0290, -0.0224, -0.0165, SCHEUR - 0.0016]
    omtrek += [(voorrand(z) - (0.0009 if i % 2 else 0.0), z) for i, z in enumerate(zv)]
    omtrek += [(xf - 0.0040, SCHEUR - 0.0009), (xf - 0.0092, SCHEUR + 0.0010), (xf - 0.0046, SCHEUR + 0.0004), (xf - 0.0002, SCHEUR + 0.0006)]
    omtrek += [(voorrand(z) - (0.0006 if i % 2 else 0.0), z) for i, z in enumerate((-0.0030, 0.0017, 0.0110, 0.0200, 0.0285))]
    omtrek += list(zip(xr, zr))[::-1] + [(0.036, 0.012), (0.036, -0.010)]
    buiten = rond(omtrek, 0.0024, True, 4)
    lijnen = [buiten] + [rond(v, 0.0016, True, 4) for v in VENSTERS]
    ronde, krimp, dunne = [], 0.00035, 0.0007
    for k, l in enumerate(lijnen):
        l = _dicht_op(l, dunne)
        if (_opp(l) > 0) != (k == 0):                             # buitenrand tegen de klok in, vensters andersom: binnen = materiaal
            l = l[::-1]
        # met de vijl en de snijbrander gemaakt: de rand golft, de achterrand tegen de ring niet
        l = [p if p.x < 0.0368 else p + Vector((noise.noise(Vector((p.x * 420, p.y * 420, 3.0 + k))), noise.noise(Vector((p.x * 420, p.y * 420, 9.0 + k))))) * 0.00035 for p in l]
        ronde.append(l)
    # vouwlijn van de lip naast de scheur: van het eind van de scheur naar de voorrand
    v0, v1 = Vector((xf - 0.0092, SCHEUR + 0.0010)), Vector((voorrand(-0.0002), -0.0002))
    vn = Vector((v1.y - v0.y, -(v1.x - v0.x))).normalized()
    if vn.dot(Vector((xf, SCHEUR + 0.0008)) - v0) < 0:
        vn = -vn

    def punt(p, o):
        x, z = p.x, p.y
        o += 0.00030 * noise.noise(Vector((x * 170, z * 170, 1.3))) + 0.00012 * noise.noise(Vector((x * 600, z * 600, 4.0)))
        for dx, dz, diep, wijd in ((0.0590, as_z("index", 0.059) + 0.0066, 0.0021, 0.0032), (0.0440, 0.0090, 0.0009, 0.0040), (0.0590, -0.0030, 0.0006, 0.0034)):
            o -= diep * math.exp(-((x - dx) ** 2 + (z - dz) ** 2) / (2 * wijd * wijd))
        q = Vector((x, z)) - v0
        d = q.dot(vn)
        if d > 0 and z > SCHEUR - 0.0002 + 0.0009 * max(0.0, min(1.0, (xf - x) / 0.0092)) and z < 0.0010:
            hoek = min(d / 0.0052, 1.15)                          # opkrullen met straal 5.2 mm tot 66 graden
            rest = d - hoek * 0.0052
            hoog = 0.0052 * (1 - math.cos(hoek)) + rest * math.sin(hoek)
            ver = 0.0052 * math.sin(hoek) + rest * math.cos(hoek)
            mid = (PLAAT_O + PLAAT_U) / 2
            uit = o - mid
            p2 = Vector((x, z)) + vn * (ver - d - uit * math.sin(hoek))
            return vlak(p2.x, p2.y, mid + hoog + uit * math.cos(hoek))
        return vlak(x, z, o)
    # vlak van driehoeken binnen de rand, buiten de vensters
    in_ = [_krimp(l, krimp) for l in ronde]
    P, E, plek = [], [], []
    for k, l in enumerate(in_):
        b0 = len(P)
        P += [p * 1000 for p in l]
        E += [(b0 + i, b0 + (i + 1) % len(l)) for i in range(len(l))]
    stap = 0.00115
    rand = [p for l in in_ for p in l]
    from mathutils.kdtree import KDTree
    kd = KDTree(len(rand))
    for i, p in enumerate(rand):
        kd.insert((p.x, p.y, 0), i)
    kd.balance()
    for i in range(48):
        for j in range(75):
            p = Vector((0.0355 + i * stap, -0.0480 + (j + 0.5 * (i % 2)) * stap))
            if kd.find((p.x, p.y, 0))[2] > 0.0007 and _binnen(p, in_[0]):
                P.append(p * 1000)
    V, _, F, orig, _, _ = geometry.delaunay_2d_cdt(P, E, [], 0, 1e-5)
    F = [[f[i] for i in range(3)] for f in F if _binnen(sum((V[i] for i in f), Vector((0, 0))) / 3000, in_[0])]
    open_, vol = 0.0, 0.0
    goed = []
    for f in F:
        c = sum((V[i] for i in f), Vector((0, 0))) / 3000
        a, b, d = (vlak(V[i].x / 1000, V[i].y / 1000, PLAAT_U) for i in f)
        opp = (b - a).cross(d - a).length / 2
        vol += opp
        if any(_binnen(c, l) for l in in_[1:]):
            open_ += opp
        else:
            goed.append(f)
    bm = bmesh.new()
    boven = [bm.verts.new(punt(v / 1000, PLAAT_U)) for v in V]
    onder = [bm.verts.new(punt(v / 1000, PLAAT_O)) for v in V]
    for f in goed:
        bm.faces.new([boven[i] for i in f])
        bm.faces.new([onder[i] for i in f[::-1]])
    waar = {}
    for i, o in enumerate(orig):
        for q in o:
            waar[q] = i
    b0 = 0
    for l, k in zip(ronde, in_):
        n = len(l)
        r1 = [bm.verts.new(punt(p, PLAAT_U - krimp)) for p in l]
        r2 = [bm.verts.new(punt(p, PLAAT_O + krimp)) for p in l]
        for i in range(n):
            j = (i + 1) % n
            A, B = waar[b0 + i], waar[b0 + j]
            bm.faces.new((boven[A], boven[B], r1[j], r1[i]))
            bm.faces.new((r1[i], r1[j], r2[j], r2[i]))
            bm.faces.new((r2[i], r2[j], onder[B], onder[A]))
        b0 += n
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    openranden = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    s.erbij(bm, m["staal"])
    # lassen tegen de voorkant van de handring, onderbroken
    for z0, z1, zd in ((-0.0230, -0.0120, 1.0), (-0.0060, 0.0075, 2.0), (0.0150, 0.0225, 3.0)):
        s.erbij(las([vlak(0.0367, z0 + (z1 - z0) * i / 14, 0.0062) for i in range(15)], 0.0007, zd), m["zwaar"])
    # een paar klinknagels die nog over zijn van wat de plaat eerst was, en een leeg boutgat met een opgelaste moer
    for x, z, soort in ((0.0640, -0.0290, "nagel"), (0.0440, 0.0165, "zeskant"), (0.0420, -0.0040, "nagel")):
        kop(s, m["grijs"], soort, op_plaat(x, z, PLAAT_U - 0.0002), 0.0018 if soort == "nagel" else 0.0023, 0.0010)
    ob = s.klaar("40_rugplaat", col, "hand_r")
    lengte = [voorrand(z) - PLAAT_X0 for z in (zl[-1], 0.0285)]
    hart = [vlak(0.060, zl[2] + (zr[2] - zl[2]) * i / 60, PLAAT_U) for i in range(61)]
    breed = sum((q - p).length for p, q in zip(hart, hart[1:]))
    print(f"[report] 40_hand rugplaat: lang {lengte[0] * 1000:.1f} (pinkzijde) tot {(voorrand(0.0017) - PLAAT_X0) * 1000:.1f} mm (middel), breed {breed * 1000:.1f} mm over de boog op x 0.060, "
          f"dik {(PLAAT_U - PLAAT_O) * 1000:.1f} mm, vlak {vol * 1e6:.0f} mm2, vensters {len(VENSTERS)}, open {100 * open_ / vol:.1f} procent, open randen in het net {openranden}")
    return ob


def dwarsband(i, col, m):
    """Een strip van 6 x 1.5 mm die over de plaat, om de zijranden en onder de vier stangen door loopt: één gesloten lus."""
    s, half, dik = Stuk(), 0.0030, 0.0015
    dikte = [dict(pinky=0.0046, ring=0.0050, middle=0.0042, index=0.0051), dict(pinky=0.0038, ring=0.0038, middle=0.0038, index=0.0038)][i]
    mid = PLAAT_U - 0.0002 + dik / 2
    zi, zp = as_z("index", band_x(i, 0.0265)), as_z("pinky", band_x(i, -0.0330))
    K = [(as_z(v, band_x(i, as_z(v, 0.055))), dikte[v]) for v in VIER]

    def onder(z):
        if z <= K[0][0]:
            return K[0][1]
        for (z0, r0), (z1, r1) in zip(K, K[1:]):
            if z <= z1:
                f = (z - z0) / (z1 - z0)
                return r0 + (r1 - r0) * f * f * (3 - 2 * f)
        return K[-1][1]
    z0, z1 = zp - RAND - 0.0004, zi + RAND + 0.0012
    lus = [(z0, mid - 0.0002)] + [(z0 + (z1 - z0) * k / 40, mid) for k in range(1, 40)] + [(z1, mid - 0.0002), (z1, 0.0022), (zi + dikte["index"] - 0.0002, -0.0030)]
    lus += [(z, -(onder(z) + dik / 2)) for z in [zi + 0.0016 + (zp - 0.0016 - zi - 0.0016) * k / 40 for k in range(41)]]
    lus += [(zp - dikte["pinky"] + 0.0002, -0.0030), (z0, 0.0022)]
    lus = [Vector(p) for p in _dicht_op(rond(lus, 0.0016, True, 4), 0.0011)]
    if _opp(lus) < 0:
        lus = lus[::-1]
    prof = [(-half, -0.5), (-half + 0.0003, -1), (half - 0.0003, -1), (half, -0.5), (half, 0.5), (half - 0.0003, 1), (-half + 0.0003, 1), (-half, 0.5)]
    n, bm, ringen = len(lus), bmesh.new(), []
    for k, p in enumerate(lus):
        t = (lus[(k + 1) % n] - lus[k - 1]).normalized()
        nr = Vector((t.y, -t.x))
        rij = []
        for x, q in prof:
            z, o = p + nr * q * dik / 2
            xx = band_x(i, p.x) + x + 0.00016 * noise.noise(Vector((p.x * 300, p.y * 300, x * 900 + i)))
            o += 0.00014 * noise.noise(Vector((p.x * 240, xx * 240, p.y * 100 + 7 * i)))
            rij.append(bm.verts.new(vlak(xx, z, o)))
        ringen.append(rij)
    for A, B in zip(ringen, ringen[1:] + ringen[:1]):
        for k in range(8):
            j = (k + 1) % 8
            bm.faces.new((A[k], A[j], B[j], B[k]))
    s.erbij(bm, m["grijs"] if i == 0 else m["staal"])
    for z, soort in (((0.0130, "nagel"), (-0.0330, "nagel")), ((0.0262, "nagel"), (-0.0120, "nagel")))[i]:
        kop(s, m["grijs"], soort, op_plaat(band_x(i, z), z, mid + dik / 2 - 0.0002), 0.0018, 0.0011)
    diepst = max(v.co.y for v in s.bm.verts)
    print(f"[report] 40_hand dwarsband {i + 1}: diepste punt aan de palmkant y_seg {diepst:.4f} (doos van de handring tot 0.0060)")
    return s.klaar(f"40_dwarsband_{i + 1}", col, "hand_r")


def duimkap(col, m):
    """Gebogen plaatje van 12 mm breed: op de rand van de rugplaat geklonken, om de rand heen, naar het eerste duimgewricht."""
    s, dik, breed = Stuk(), 0.0015, 0.0120
    x0, nu, nv = 0.0367, 34, 14
    eind = [Vector((0.0306, 0.0100, 0.0312)), Vector((0.0416, 0.0084, 0.0342))]                # de voorrand, van achter naar voren
    bm, B, O = bmesh.new(), [], []
    hart = []
    for i in range(nu + 1):
        u, rij = i / nu, []
        for j in range(nv + 1):
            w = j / nv
            x = x0 + breed * w
            za, ze = as_z("index", x) + 0.0027, as_z("index", x) + RAND
            o = PLAAT_U + dik / 2 - 0.0002
            if u < 0.30:
                rij.append(vlak(x, za + (ze - za) * u / 0.30, o))
                continue
            f = (u - 0.30) / 0.70
            p0 = vlak(x, ze, o)
            t0 = (p0 - vlak(x, ze - 0.0010, o)).normalized() * 0.0125
            p1 = eind[0].lerp(eind[1], w)
            t1 = Vector((-0.0050, 0.0135, -0.0045))
            p = p0 * (1 + 2 * f) * (1 - f) ** 2 + t0 * f * (1 - f) ** 2 + p1 * f * f * (3 - 2 * f) + t1 * f * f * (f - 1)
            p += Vector((0, 0, 0.0016)) * math.sin(math.pi * f) * (1 - (2 * w - 1) ** 2)         # bol gehamerd
            rij.append(p)
        hart.append(rij)
    # afgeronde hoeken aan het eind: schuif de buitenste punten van de laatste rijen terug
    for i in range(nu + 1):
        for j in range(nv + 1):
            pu = (hart[min(i + 1, nu)][j] - hart[max(i - 1, 0)][j]).normalized()
            pw = (hart[i][min(j + 1, nv)] - hart[i][max(j - 1, 0)]).normalized()
            n = pu.cross(pw).normalized()
            if n.dot(Vector((0.0, -0.6, 0.8))) < 0:
                n = -n
            hoek = max(0.0, abs(2 * j / nv - 1) - 0.62) / 0.38
            terug = 0.0024 * (hoek ** 2) * max(0.0, (i / nu - 0.80) / 0.20)
            p = hart[i][j] - pu * terug + n * 0.00012 * noise.noise(hart[i][j] * 300)
            rand = 1.0 if 0 < i < nu and 0 < j < nv else 0.62     # gebroken randen
            B.append(bm.verts.new(p + n * dik / 2 * rand))
            O.append(bm.verts.new(p - n * dik / 2 * rand))
    W = nv + 1
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = i * W + j, i * W + j + 1, (i + 1) * W + j + 1, (i + 1) * W + j
            bm.faces.new((B[a], B[b], B[c], B[d]))
            bm.faces.new((O[d], O[c], O[b], O[a]))
    om = [j for j in range(nv)] + [i * W + nv for i in range(nu)] + [nu * W + nv - j for j in range(nv)] + [(nu - i) * W for i in range(nu)]
    for a, b in zip(om, om[1:] + om[:1]):
        bm.faces.new((B[a], O[a], O[b], B[b]))
    s.erbij(bm, m["staal"])
    for w, soort in ((0.24, "nagel"), (0.78, "nagel")):
        x = x0 + breed * w
        kop(s, m["grijs"], soort, op_plaat(x, as_z("index", x) + 0.0047, PLAAT_U + dik - 0.0004), 0.0018, 0.0011)
    v = [q for q in s.bm.verts]
    print(f"[report] 40_hand duimkap: kleinste x_seg {min(q.co.x for q in v):.4f} (grens 0.030), breed {breed * 1000:.0f} mm, dik {dik * 1000:.1f} mm")
    return s.klaar("40_duimkap", col, "hand_r")


def build(ctx):
    col = ctx.col()
    m = dict(staal=eigen("roest_staal", rough=0.40, base="#403527", wear="#ab9674", wear_amount=0.8, tint="#4b2f18", tint_amount=0.4), zwaar=eigen("roest_zwaar", base="#3f2b1b", rough=0.52, metallic=0.95, wear="#8d6c4c", wear_amount=0.5), grijs=eigen("staal_grijs"), messing=eigen("messing_dof"),
             koper=eigen("koper_roest", base="#54301b", wear="#94602f", wear_amount=0.3), rubber=eigen("rubber_oud", "40_dop_oud", base="#66523f", wear="#8a7259", wear_amount=0.3))
    obs = [pols(col, m), handring(col, m), duimsteun(col, m)]
    stangen = [middenhand(v, col, m, 1.0 + 1.3 * i) for i, v in enumerate(("index", "middle", "ring", "pinky"))]
    obs += [rugplaat(col, m), dwarsband(0, col, m), dwarsband(1, col, m), duimkap(col, m)]
    kootjes = [kootje(b, col, m, 0.7 + 1.9 * i) for i, b in enumerate(sorted(KOOTJES))]
    pinkstomp(col, m)
    pennen = 1 + len(stangen) + sum("schacht" in k for k in KOOTJES.values())
    print(f"[report] 40_hand aantallen: kootjes {len(kootjes)}, middenhandstangen {len(stangen)}, scharnieren met pen {pennen}, stomp 1, vaste delen aan hand_r {len(obs) + len(stangen)}")
    print("[report] 40_hand zichtbare schacht tussen de ringetjes (mm): " + ", ".join(
        f"{b[:-2]} {(armkit.lengte(b) - (DUIM if b[0] == 't' else VINGER)['hals'] - (DUIM if b[0] == 't' else VINGER)['terug'] - 2 * RINGETJE) * 1000:.1f}"
        for b in KOOTJES if "schacht" in KOOTJES[b]))
    ctx.kit.report(ctx.part)
