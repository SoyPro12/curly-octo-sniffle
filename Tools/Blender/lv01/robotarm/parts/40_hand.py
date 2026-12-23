"""40_hand (v4): polskogel, handring, duimsteun, vier middenhandstangen, twaalf kootjes en de afgebroken pink.

Alles wordt per bot gebouwd in de segmentruimte van dat bot (armkit.seg: oorsprong in het gewricht, +X langs het bot,
Z de scharnieras, +Y de palmkant) en met armkit.put op zijn plaats gezet. Eén object per kootje. Elk scharnier: de
kraag, de wangen en de pen zitten aan het vorige deel en staan om de scharnieras van het VOLGENDE bot; de lip van het
volgende deel heeft een boring die 0.0004 ruimer is dan de pen.

De klasse Stuk verzamelt losse, gesloten vormen in één mesh; de vormfuncties hieronder geven elk een bmesh terug.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import armkit
import kit

RINGETJE = 0.0015
# lip/h: schijf van de lip; hals/rh: ronde hals; r: schacht; terug: zo ver voor het gewricht stopt de schacht;
# ring/kraag: stralen; wang, z0, z1: schijven om de scharnieras; pen: straal van de pen
VINGER = dict(lip=0.0064, h=0.0032, hals=0.0075, rh=0.0032, r=0.0038, terug=0.0080, ring=0.0048, kraag=0.0050,
              wang=0.0068, z0=0.0038, z1=0.0064, pen=0.0022, top=0.0046, dun=0.0032)
DUIM = dict(lip=0.0072, h=0.0036, hals=0.0085, rh=0.0036, r=0.0046, terug=0.0090, ring=0.0056, kraag=0.0058,
            wang=0.0078, z0=0.0042, z1=0.0072, pen=0.0025, top=0.0054, dun=0.0040)


# ---------- materialen: dezelfde tinten als parts.json, met randen, vuil en ruis op de maat van een vinger ----------
def eigen(key, **anders):
    a = dict(kit.LIBRARY[key], edge=0.0005, crevice=0.0065, scale=170.0)
    a["wear_amount"] = min(1.0, a["wear_amount"] * 1.5)
    a["grime"] = 1.0
    a.update(anders)
    m = kit.worn_metal("40_" + key, **a)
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
    """Topkootje: één gesloten vorm van schacht tot bolle top, met een versleten rubber dop op de palmkant."""
    R, x0, xc = d["top"], d["hals"], L - d["top"]
    xn = xc - 2.05 * R                                            # hier is de schacht op zijn dunst

    def straal(x):
        if x >= xc:
            return math.sqrt(max(0.0, R * R - (x - xc) ** 2))
        if x <= xn:
            return d["r"] + (d["dun"] - d["r"]) * (x - x0) / (xn - x0)
        f = (x - xn) / (xc - xn)
        return d["dun"] + (R - d["dun"]) * math.sin(f * math.pi / 2) ** 1.15
    xs = [x0 + (xc - x0) * i / 26 for i in range(27)] + [xc + R * math.sin(math.pi / 2 * i / 16) for i in range(1, 16)]
    s.erbij(rev([(x0, 0)] + [(x, straal(x)) for x in xs] + [(L, 0)], "X", 48, deuk=0.00016, freq=170, zaad=zaad), m["staal"])
    kraag(s, m["staal"], x0, x0 + RINGETJE, d["ring"], 0.0004, zaad)
    if soort == "moer":
        moer(s, m["zwaar"], xn - 0.0014, xn + 0.0008, d["dun"] + 0.0013, 0.35)
    elif soort == "las":
        s.erbij(las(cirkel(xn - 0.0002, d["dun"] + 0.0001, 15, 372, 32), 0.0006, zaad), m["zwaar"])
    else:
        kraag(s, m["staal"], xn - 0.0010, xn + 0.0004, d["dun"] + 0.0010, 0.0004, zaad)
    for k in (1, -1):                                             # klinknagel dwars door de bol
        kop(s, m["grijs"], "nagel", (Matrix.Identity(4) if k == 1 else OM) @ T((xc - 0.0004, -0.0006, R - 0.0002)), 0.0015, 0.0007)
    # rubber: een gesloten kussen dat aan de randen in het metaal duikt
    nu, nv, half = 30, 28, math.radians(66)
    a0, a1 = -0.0046, R * math.radians(62)                        # booglengte vanaf het midden van de bol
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
            dik = -0.0004 + 0.0012 * rand * (2 - rand)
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
    n, r1, r2 = 64, d["r"], 0.0026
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
    s.erbij(rev([(x0, 0), (x0, 0.0028), (0.0100, 0.0027), (0.0104, 0.0012), (0.0102, 0)], "X", 30, deuk=0.0005, freq=500, zaad=2), m["zwaar"])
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
    # trekdraad op de handrug: van een oogje op de voorrand van de ring naar een oogje op de kraag
    oog = S.inverted() @ Vector((0.0368, RY - (RUIT + RIN) / 2 - (0.0010 if vinger == "middle" else 0.0), max(-RZ0 - 0.0010, a.z)))
    y0, y1, xe = oog.y, -(d["kraag"] + 0.0012), eind - 0.0008
    lijn = [(oog.x - 0.0016, oog.y + 0.0004, oog.z)]
    for i in range(9):
        f = i / 8
        lijn.append((oog.x + (xe - oog.x) * f, y0 + (y1 - y0) * f + 0.0007 * math.sin(math.pi * f), oog.z * (1 - f) + 0.0003 * math.sin(f * 7 + zaad)))
    s.erbij(slang(lijn, 0.0008, 10), m["zwaar"], S)
    for px, py, pz, voet in ((oog.x, oog.y, oog.z, None), (xe, y1, 0.0, d["kraag"])):
        s.erbij(rev(rond([(px - 0.0008, 0.0006), (px - 0.0008, 0.0016), (px + 0.0008, 0.0016), (px + 0.0008, 0.0006)], 0.0003, True), "X", 20, True), m["staal"], S @ T((0, py, pz)))
    kraageind(s, m, d, D, zaad, S)
    scharnier(s, m, J, d, {"index": "kruis", "middle": "gleuf", "ring": "gleuf", "pinky": "gleuf"}[vinger],
              1 if vinger != "pinky" else -1, zaad, {"index": 1, "middle": 0, "ring": 1, "pinky": 2}[vinger])
    return s.klaar("40_middenhand_" + vinger, col, "hand_r")


def build(ctx):
    col = ctx.col()
    m = dict(staal=eigen("roest_staal", rough=0.40, base="#403527", wear="#ab9674", wear_amount=0.8, tint="#4b2f18", tint_amount=0.4), zwaar=eigen("roest_zwaar", base="#3f2b1b", rough=0.52, metallic=0.95, wear="#8d6c4c", wear_amount=0.5), grijs=eigen("staal_grijs"), messing=eigen("messing_dof"),
             koper=eigen("koper_roest", base="#54301b", wear="#94602f", wear_amount=0.3), rubber=eigen("rubber_oud", base="#1a1613", wear="#3a3027", wear_amount=0.2))
    obs = [pols(col, m), handring(col, m), duimsteun(col, m)]
    stangen = [middenhand(v, col, m, 1.0 + 1.3 * i) for i, v in enumerate(("index", "middle", "ring", "pinky"))]
    kootjes = [kootje(b, col, m, 0.7 + 1.9 * i) for i, b in enumerate(sorted(KOOTJES))]
    pinkstomp(col, m)
    pennen = 1 + len(stangen) + sum("schacht" in k for k in KOOTJES.values())
    print(f"[report] 40_hand aantallen: kootjes {len(kootjes)}, middenhandstangen {len(stangen)}, scharnieren met pen {pennen}, stomp 1, vaste delen aan hand_r {len(obs) + len(stangen)}")
    print("[report] 40_hand zichtbare schacht tussen de ringetjes (mm): " + ", ".join(
        f"{b[:-2]} {(armkit.lengte(b) - (DUIM if b[0] == 't' else VINGER)['hals'] - (DUIM if b[0] == 't' else VINGER)['terug'] - 2 * RINGETJE) * 1000:.1f}"
        for b in KOOTJES if "schacht" in KOOTJES[b]))
    ctx.kit.report(ctx.part)
