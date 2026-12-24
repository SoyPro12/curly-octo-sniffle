"""40_hand (v6b): polskogel, polsring B, duimsteun, vier eerste vingerleden die uit de ring komen, twaalf kootjes met
gesloten vingertoppen en de afgebroken pink. Er is geen handpalm en geen handrug.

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
# lip/h: schijf van de lip; hals/rh: ronde hals; r, r1: schacht, van de knokkel naar de volgende knokkel; terug: zo ver voor
# het gewricht stopt de schacht; ring, ring1/kraag: stralen; wang, z0, z1: schijven om de scharnieras; pen: straal van de pen;
# bol, nek, voorbij: het bolletje van de vingertop, de hals ervoor en hoe ver de top voorbij het eind van het bot komt
VINGER = dict(lip=0.0064, h=0.0032, hals=0.0075, rh=0.0032, r=0.0040, r1=0.0030, terug=0.0080, ring=0.0046, ring1=0.0037, kraag=0.0048,
              wang=0.0072, z0=0.0038, z1=0.0066, pen=0.0022, bol=0.0042, nek=0.0028, voorbij=0.0060)
DUIM = dict(lip=0.0072, h=0.0036, hals=0.0085, rh=0.0036, r=0.0042, r1=0.0032, terug=0.0090, ring=0.0050, ring1=0.0040, kraag=0.0054,
            wang=0.0080, z0=0.0042, z1=0.0074, pen=0.0025, bol=0.0046, nek=0.0030, voorbij=0.0060)
LID = dict(VINGER, r=0.0036, r1=0.0030, ring=0.0043)              # de eerste vingerleden: iets slanker
LID_WANG = 0.0070                                                 # hun knokkelschijven bij ring B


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
            s.erbij(ovalen([(-(w + 0.0004), zm - 0.0026, 0.0024, hz * 0.9), (-(w - 0.0003), zm - 0.0013, 0.0036, hz), (-(r - 0.0001), zm, 0.0046, hz),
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


def lip(s, m, d, pen=None, mat=None, M=None):
    """Lipschijf met boring en een groef over het midden, en de ronde hals."""
    r, h, b = d["lip"], d["h"], (pen or d["pen"]) + 0.0004
    prof = [(-h, b), (-h, r), (-0.0008, r), (-0.0004, r - 0.0005), (0.0004, r - 0.0005), (0.0008, r), (h, r), (h, b)]
    s.erbij(rev(rond(prof, 0.0005, True), "Z", 48, True), mat or m["staal"], M)
    s.erbij(rev([(0.0046, 0), (0.0046, d["rh"]), (d["hals"] + 0.0004, d["rh"]), (d["hals"] + 0.0004, 0)], "X", 32), mat or m["staal"], M)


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


def taps(d, x0, x1):
    """De straal van een schacht die van r bij x0 naar r1 bij x1 verjongt."""
    return lambda x: d["r"] + (d["r1"] - d["r"]) * max(0.0, min(1.0, (x - x0) / (x1 - x0)))


def kraageind(s, m, d, L, zaad, M=None, mat=None, ring_mat=None):
    """Einde van een schacht: ringetje tot L - terug, dan de kraag; die stopt 0.0007 voor de lip van het volgende deel."""
    e = L - d["terug"]
    kraag(s, ring_mat or m["staal"], e - RINGETJE, e - 0.0002, d["ring1"], 0.0004, zaad, M)
    kraag(s, mat or m["staal"], e - 0.0002, L - d["lip"] - 0.0007, d["kraag"], 0.0003, zaad + 3, M)


# ---------- kootjes ----------
def top(s, m, d, L, soort, zaad):
    """Topkootje: een schacht die verjongt, een kraagje, een dunne hals en een bolletje als vingertop, als één gesloten vorm.
    De top ligt d["voorbij"] voorbij het eind van het bot."""
    R, nek, x0, eind = d["bol"], d["nek"], d["hals"], L + d["voorbij"]
    xc = eind - R                                                 # middelpunt van het bolletje
    druppel = 0.0022                                              # het bolletje loopt naar de hals toe uit, zoals een vingerkussen
    xk = xc - R - druppel - 0.0020                                # hier eindigt de schacht en begint de hals
    d = dict(d, r=d["r"] - 0.0004, r1=nek)                       # slanker dan de andere kootjes, zodat het bolletje eruit springt
    schuin = taps(d, x0, xk)
    a_nek = math.pi - math.asin((nek + 0.0004) / R)               # waar de bol in de hals overgaat
    rek = lambda x: x if x >= xc else xc + (x - xc) * (R + druppel) / R
    xn = rek(xc + R * math.cos(a_nek))
    xs = [(x0 + (xk - x0) * i / 18, schuin(x0 + (xk - x0) * i / 18)) for i in range(19)]
    xs += [(xk + 0.0004, nek), (xk + (xn - xk) * 0.5, nek), (xn - 0.0006, nek), (xn - 0.0002, nek + 0.00015)]
    xs += [(rek(xc + R * math.cos(a_nek * (1 - i / 26))), R * math.sin(a_nek * (1 - i / 26))) for i in range(26)]
    s.erbij(rev([(x0, 0)] + xs + [(eind, 0)], "X", 48, deuk=0.00020, freq=210, zaad=zaad), m["staal"])
    kraag(s, m["staal"], x0, x0 + RINGETJE, d["ring"] - 0.0003, 0.0004, zaad)
    # het kraagje voor de hals: bij elke vinger anders
    q = d["r1"]
    if soort == "moer":
        moer(s, m["zwaar"], xk - 0.0014, xk + 0.0006, q + 0.0010, 0.35)
    elif soort == "las":
        kraag(s, m["staal"], xk - 0.0010, xk + 0.0004, q + 0.0008, 0.0004, zaad)
        s.erbij(las(cirkel(xk + 0.0005, q + 0.0001, 15, 372, 32), 0.0006, zaad), m["zwaar"])
    else:
        kraag(s, m["staal"], xk - 0.0014, xk + 0.0006, q + 0.0008, 0.0005, zaad)
    for k in (1, -1):                                             # klinknagel dwars door het bolletje
        kop(s, m["grijs"], "nagel", (Matrix.Identity(4) if k == 1 else OM) @ T((xc - 0.0006, -0.0004, R - 0.0003)), 0.0014, 0.0007)
    # rubber: een gesloten kussen op de palmkant van het bolletje, dat aan de randen in het metaal duikt
    nu, nv, half = 30, 28, math.radians(46)
    f0, f1 = math.radians(-28), math.radians(60)
    bm, buiten, binnen = bmesh.new(), [], []
    for i in range(nu + 1):
        u = i / nu
        f = f0 + (f1 - f0) * u
        x, r = rek(xc + R * math.sin(f)), R * math.cos(f)
        rij, rij2 = [], []
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            t = v * half * math.sqrt(max(0.05, 1 - abs(2 * u - 1) ** 3))
            rand = min(1.0, 5 * u, 5 * (1 - u), 4 * (1 - abs(v)))
            dik = -0.0004 + 0.0009 * rand * (2 - rand)
            if 0.25 < u < 0.72 and int(u * 22) % 3 == 0:
                dik -= 0.0002 * rand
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
    x0, x1, soort = d["hals"], L - d["terug"], spec["schacht"]
    straal = taps(d, x0, x1)
    r = straal((x0 + x1) / 2)                                     # de straal halverwege, voor wat daar omheen zit
    kraag(s, m["staal"], x0, x0 + RINGETJE, d["ring"], 0.0004, zaad)
    lang, xm = x1 - x0, (x0 + x1) / 2
    if soort == "draad":                                          # gebarsten en met ijzerdraad hersteld
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00012, fn=straal)
        s.erbij(las([(q, -straal(q) * a, straal(q) * b) for q, a, b in ((x0 + 0.004, 0.6, 0.8), (xm, 0.75, 0.66), (x1 - 0.004, 0.6, 0.8))], 0.0004, zaad), m["zwaar"])
        draadwikkel(s, m["koper"], xm - 0.0042, xm + 0.0030, r, 0.0004, zaad=zaad)
    elif soort == "las_krom":                                     # gebroken, krom weer aan elkaar gelast
        b = lang * math.tan(math.radians(1.5)) / 2
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00012, bocht=b, fn=straal)
        s.erbij(las(cirkel(xm, r, 20, 385, 36), 0.0007, zaad), m["zwaar"], T((0, -b, 0)))
        s.erbij(las(cirkel(xm + 0.0011, r - 0.0001, 100, 290, 24), 0.0005, zaad + 1), m["zwaar"], T((0, -b, 0)))
    elif soort == "klem":                                         # een slangklem over een oude scheur
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00015, fn=straal)
        slangklem(s, m, x0 + lang * 0.62, straal(x0 + lang * 0.62) + 0.0001, 0.0034)
        kraag(s, m["zwaar"], x0 + lang * 0.24, x0 + lang * 0.33, straal(x0 + lang * 0.28) + 0.0007, zaad=zaad)
    elif soort == "band":                                         # klemband met een bout
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00015, fn=straal)
        kraag(s, m["staal"], xm - 0.0018, xm + 0.0018, r + 0.0007, 0.0004, zaad)
        kop(s, m["grijs"], "zeskant", T((xm, -(r + 0.0007), 0)) @ NAAR_MIN_Y, 0.0017, 0.0011, 0.5)
    elif soort == "moer":
        schacht(s, m["staal"], x0, x1, r, zaad, 0.0001, fn=straal)
        moer(s, m["zwaar"], x0 + lang * 0.50, x0 + lang * 0.68, r + 0.0010, 0.25)
    elif soort == "tap":                                          # een stuk draadstang
        schacht(s, m["grijs"], x0, x1, r, zaad, 0.00005, fn=lambda x: straal(x) - 0.0004)
        x = x0 + RINGETJE + 0.0002
        while x < x1 - RINGETJE - 0.0008:
            s.erbij(rev([(x, straal(x) - 0.0006), (x + 0.00036, straal(x)), (x + 0.00072, straal(x) - 0.0006)], "X", 36, True), m["grijs"])
            x += 0.00078
    elif soort == "zeskant":                                      # vervangen stuk van zeskantstaal
        zes = zeskant(0.0040, x0, x1, 0.2, 0.0004)
        for v in zes.verts:                                       # ook dit stuk verjongt
            f = straal(v.co.z) / d["r"]
            v.co.x, v.co.y = v.co.x * f, v.co.y * f
        s.erbij(zes, m["grijs"], NAAR_X)
    else:
        schacht(s, m["staal"], x0, x1, r, zaad, 0.00015, fn=straal)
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
    n, r1, r2 = 64, 0.0037, 0.0028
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
    s.erbij(rev([(x0, 0), (x0, 0.0031), (0.0124, 0.0030), (0.0129, 0.0016), (0.0123, 0)], "X", 30, deuk=0.0005, freq=500, zaad=2), m["zwaar"])
    s.erbij(slang([(0.0095, 0.0008, 0.0006), (0.0140, 0.0012, 0.0008), (0.0172, 0.0000, 0.0026), (0.0182, -0.0022, 0.0030), (0.0200, -0.0032, 0.0018)], 0.0005, 8), m["koper"])
    return s.klaar("40_pinkstomp", col, "pinky_01_r")


# ---------- de hand zelf ----------
def pols(col, m):
    s = Stuk()
    s.erbij(rev([(-0.012, 0)] + [(-0.012 * math.cos(math.pi * i / 28), 0.012 * math.sin(math.pi * i / 28)) for i in range(1, 28)] + [(0.012, 0)], "X", 48), m["grijs"])
    schacht(s, m["grijs"], 0.008, 0.0245, 0.006, 1.2, 0.00012)
    s.erbij(las(cirkel(0.0224, 0.0062, n=40), 0.0008, 4.0), m["zwaar"])
    return s.klaar("40_polskogel", col, "hand_r")


RING_X, RING_YZ, R_IN, R_UIT = (0.0120, 0.0320), (-0.0040, -0.0020), 0.0180, 0.0218     # polsring B (de deuken komen er tot 0.0002 bij)
PLAAT_X = (0.0230, 0.0270)                                        # de dwarsplaat; de vingers staan op het voorvlak
NAAD, WIND = 211.0, 0.0011                                        # hoek waar de strip over zichzelf ligt, en hoe hoog die trede is


def rond_ring(hoek, r, x):
    """Punt op ring B. Hoek 0 = palm (+Y), 90 = duim (+Z), 180 = rug, 270 = pink."""
    t = math.radians(hoek)
    return Vector((x, RING_YZ[0] + r * math.cos(t), RING_YZ[1] + r * math.sin(t)))


def ring_r(hoek):
    """Buitenstraal: de ring is een strip die rondgebogen is, met het eind over het begin."""
    return R_UIT - WIND * (((hoek - NAAD) % 360.0) / 360.0)


def op_ring(hoek, x, extra=0.0):
    """Frame op de buitenkant van ring B: +Z wijst naar buiten, +X langs de hand."""
    t = math.radians(hoek)
    n = Vector((0, math.cos(t), math.sin(t)))
    M = Matrix.Identity(4)
    M.col[0].xyz, M.col[1].xyz, M.col[2].xyz = (1, 0, 0), n.cross(Vector((1, 0, 0))), n
    M.col[3].xyz = rond_ring(hoek, ring_r(hoek) + extra, x)
    return M


def dikke_nagel(s, mat, M, r, h, zaad, sluitring=True):
    """Een grote geslagen klinknagel op een ongelijke sluitring."""
    if sluitring:
        s.erbij(rev(rond([(-0.0008, 0), (-0.0008, r + 0.0008), (0.0003, r + 0.0008), (0.0003, 0)], 0.0002), "Z", 26, deuk=0.0004, freq=500, zaad=zaad), mat, M)
    s.erbij(rev([(0.0, 0), (0.0, r * 0.86), (h * 0.45, r * 0.80), (h * 0.80, r * 0.56), (h * 0.97, r * 0.28), (h, 0)], "Z", 26, deuk=0.00025, freq=420, zaad=zaad + 5), mat, M)


def polsring_b(col, m):
    """Brede dikke band van rondgebogen strip met een trede in de naad, een dwarsplaat, zes koppen en een hoekig gat."""
    s = Stuk()
    (x0, x1), n = RING_X, 96
    prof = rond([(x0, R_IN + 0.0003), (x0, R_UIT - 0.0020), (x0 + 0.0020, R_UIT), (x1, R_UIT), (x1, R_IN), (x0 + 0.0003, R_IN)], 0.0008, True, 3)
    # punten in de lengte erbij, zodat de band kan deuken
    fijn = []
    for a, b in zip(prof, prof[1:] + prof[:1]):
        k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.0025))
        fijn += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    bm = rev(fijn, "X", n, True)
    for v in bm.verts:
        r, t = math.hypot(v.co.y, v.co.z), math.degrees(math.atan2(v.co.z, v.co.y))
        f = ((t - NAAD) % 360.0) / 360.0
        if f > 1 - 1.02 / n:                                      # de laatste rij vlak tegen de naad: een scherpe trede
            t, f = NAAD - 0.35, 1.0
        buiten = max(0.0, min(1.0, (r - R_IN - 0.0008) / 0.0020))
        r += buiten * (-WIND * f + 0.0002 * noise.noise(v.co * 130) - 0.0007 * max(0.0, noise.noise(v.co * 90 + Vector((4, 1, 7))) - 0.25))
        q = rond_ring(t, r, v.co.x + 0.0003 * noise.noise(v.co * 110 + Vector((9, 2, 2))) * (1 if v.co.x > 0.02 else 0))
        v.co = q
    gaten = []

    def gat(hoek, x, lang, breed, scheef=0.0):
        b = doos(-lang / 2, lang / 2, -breed / 2, breed / 2, -0.0062, 0.0030, 0)
        bmesh.ops.transform(b, matrix=op_ring(hoek, x) @ Matrix.Rotation(math.radians(scheef), 4, "Z"), verts=b.verts)
        gaten.append(b)
    gat(138, 0.0198, 0.0080, 0.0094, 5)                           # het hoekige gat
    gat(192, 0.0283, 0.0022, 0.0046, -5)                          # een gleuf bij de voorrand
    gat(307, 0.0200, 0.0050, 0.0050, 38)                          # een oud vierkant gat op zijn punt, aan de pinkkant
    gat(93, 0.0304, 0.0092, 0.0150, 3)                            # een hap uit de voorrand: anders past de knokkel van de wijsvinger niet
    s.erbij(boor(bm, gaten, 0.0005), m["staal"])
    # twee lippen die in het gat zijn blijven staan (de H van het handdetail)
    G = op_ring(138, 0.0198) @ Matrix.Rotation(math.radians(5), 4, "Z")
    s.erbij(doos(-0.0044, 0.0044, -0.0013, 0.0009, -0.0030, -0.0006, 0.0003), m["staal"], G)
    s.erbij(doos(-0.0002, 0.0022, 0.0004, 0.0051, -0.0032, -0.0010, 0.0003), m["staal"], G)
    # zes koppen, geen twee gelijk; geen enkele op de rand naar de pols
    dikke_nagel(s, m["grijs"], op_ring(107, 0.0202), 0.0031, 0.0018, 1.0)
    dikke_nagel(s, m["staal"], op_ring(168, 0.0245), 0.0031, 0.0018, 2.0)
    kop(s, m["grijs"], "gleuf", op_ring(200, 0.0190), 0.0024, 0.0012, 0.7)
    dikke_nagel(s, m["zwaar"], op_ring(222, 0.0250), 0.0029, 0.0013, 3.0, False)
    kop(s, m["grijs"], "zeskant", op_ring(241, 0.0190), 0.0030, 0.0014, 0.4)
    dikke_nagel(s, m["staal"], op_ring(338, 0.0215), 0.0030, 0.0018, 4.0)
    # de naad is half dichtgelast
    s.erbij(las([rond_ring(NAAD - 0.8, R_UIT - 0.0006, 0.0150 + 0.0070 * i / 12) for i in range(13)], 0.0006, 7.0), m["zwaar"])
    s.erbij(las([rond_ring(NAAD - 0.8, R_UIT - 0.0006, 0.0275 + 0.0035 * i / 6) for i in range(7)], 0.0005, 8.0), m["zwaar"])
    # dwarsplaat: valt in de band, met een snijbrandergat, een boutgat en onderbroken lassen
    r = R_IN + 0.0004
    pl = rev([(PLAAT_X[0], 0), (PLAAT_X[0], r), (PLAAT_X[1], r), (PLAAT_X[1], 0)], "X", 72)
    bmesh.ops.translate(pl, verts=pl.verts, vec=(0, *RING_YZ))
    g1 = prisma([(0.0050, 0.0046), (0.0112, 0.0070), (0.0076, 0.0010)], PLAAT_X[0] - 0.002, PLAAT_X[1] + 0.002, 0)     # (-z, y)
    g2 = rev([(PLAAT_X[0] - 0.002, 0), (PLAAT_X[0] - 0.002, 0.0021), (PLAAT_X[1] + 0.002, 0.0021), (PLAAT_X[1] + 0.002, 0)], "X", 20)
    bmesh.ops.transform(g1, matrix=NAAR_X, verts=g1.verts)
    bmesh.ops.translate(g2, verts=g2.verts, vec=(0, 0.0072, 0.0034))
    s.erbij(boor(pl, [g1, g2], 0.0004), m["zwaar"])
    for van, tot, zd in ((62, 150, 1.0), (178, 236, 2.0), (300, 398, 3.0)):
        s.erbij(las([rond_ring(van + (tot - van) * i / 24, R_IN - 0.0002, PLAAT_X[1] + 0.0002) for i in range(25)], 0.0007, zd), m["zwaar"])
    # het eind van de polssteel komt door de plaat, met een moer erop
    moer(s, m["grijs"], PLAAT_X[1] - 0.0004, PLAAT_X[1] + 0.0022, 0.0040, 0.35, T((0, 0.0002, -0.0012)))
    kraag(s, m["grijs"], PLAAT_X[1] + 0.0020, PLAAT_X[1] + 0.0034, 0.0023, 0.0004, 5.0, T((0, 0.0002, -0.0012)))
    kop(s, m["grijs"], "nagel", T((PLAAT_X[1], 0.0088, -0.0108)) @ NAAR_X, 0.0018, 0.0010)
    # busjes voor de polsdraden E: op het vlak van de plaat naar de pols, binnen de band
    for y, z in BUS_E:
        M, a = T((0, y, z)), PLAAT_X[0] + 0.0004
        s.erbij(rev(rond([(a, 0.00195), (a, 0.0025), (a - 0.0064, 0.0025), (a - 0.0064, 0.00195)], 0.00015, True), "X", 28, True), m["messing"], M)
        s.erbij(rev(rond([(a, 0.0020), (a, 0.0034), (a - 0.0016, 0.0034), (a - 0.0016, 0.0020)], 0.0003, True), "X", 28, True), m["messing"], M)
    grootst = max(math.hypot(v.co.y - RING_YZ[0], v.co.z - RING_YZ[1]) for v in s.bm.verts)
    print(f"[report] 40_hand polsring B: buitenstraal {R_UIT * 1000:.1f} tot {(R_UIT - WIND) * 1000:.1f} mm (naad op {NAAD:.0f}), met koppen {grootst * 1000:.2f}, "
          f"kleinste x_seg {min(v.co.x for v in s.bm.verts) * 1000:.2f}; busjes E in het handsegment: " + ", ".join(f"({(PLAAT_X[0] - 0.006) * 1000:.1f}, {y * 1000:.1f}, {z * 1000:.1f})" for y, z in BUS_E))
    return s.klaar("40_polsring_B", col, "hand_r")


BUS_E = ((-0.0100, 0.0105), (-0.0100, -0.0145))                   # (y, z) in het handsegment


def duimsteun(col, m):
    """Wangen om de scharnieras van thumb_01_r (ongewijzigd). De onderste wang ligt op een strip die uit de rand van ring B
    komt; de bovenste hangt aan een ruggetje achter de lip langs, aan de kant waar de duim nooit komt."""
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
    # de strip: 0.010 breed, 0.005 dik, van onder de wang naar de band
    K = J @ Matrix.Rotation(math.radians(VOET), 4, "Z")           # +X van K wijst naar ring B
    z0, z1, xe = -0.0094, -0.0044, 0.0108
    s.erbij(doos(0.0005, xe, -0.0050, 0.0050, z0, z1, 0.0007), m["staal"], K)
    # las rondom waar de strip in de band gaat: loop over de omtrek van de strip en zoek het vlak van de band
    om = [(-0.0050 + 0.0100 * i / 12, z0) for i in range(13)] + [(0.0050, z0 + (z1 - z0) * i / 6) for i in range(1, 7)]
    om += [(0.0050 - 0.0100 * i / 12, z1) for i in range(1, 13)] + [(-0.0050, z1 + (z0 - z1) * i / 6) for i in range(1, 7)]
    rij = []
    for y, z in om:
        for k in range(120):
            p = K @ Vector((0.0125 * k / 119, y, z))
            q = Vector((p.y - RING_YZ[0], p.z - RING_YZ[1]))
            if q.length <= ring_r(math.degrees(math.atan2(q.y, q.x))):
                rij.append(p)
                break
    print(f"[report] 40_hand duimsteun: de strip raakt ring B op {len(rij)} van {len(om)} punten van zijn omtrek, x_seg {min(p.x for p in rij) * 1000:.1f} tot {max(p.x for p in rij) * 1000:.1f}")
    s.erbij(las(rij, 0.0008, 5.0), m["zwaar"])
    return s.klaar("40_duimsteun", col, "hand_r")


RUG, VOET = 165.0, 152.0                                         # 165 en niet 235 (v5): zo blijft het ruggetje van polsring A weg

# het begin van elk eerste vingerlid in het handsegment; bocht = hoe krom de schacht is; k = kant van de trekdraad (1 palm, -1 rug)
EERSTE = {
    "index": dict(start=(0.0330, -0.0045, 0.0155), kop=("zeskant", 1, 2), eind=("kruis", 1, 1), bocht=0.0, k=1, xm=0.0290),
    "middle": dict(start=(0.0330, -0.0130, 0.0004), kop=("gleuf", -1, 0), eind=("gleuf", 1, 0), bocht=0.0005, k=-1, xm=0.0250),
    "ring": dict(start=(0.0330, -0.0055, -0.0152), kop=("kruis", 1, 1), eind=("gleuf", 1, 1), bocht=-0.0008, k=1, xm=0.0315),
    "pinky": dict(start=(0.0265, -0.0020, -0.0305), kop=None, eind=("gleuf", -1, 2), bocht=0.0006, k=0, xm=0.0200),
}


def oogje(s, mat, S, x, y, z=0.0, r=0.0013, voet=0.0026):
    """Een ringetje om de trekdraad op een voetje dat uit de schacht of de band komt."""
    s.erbij(rev(rond([(x - 0.0009, r - 0.0001), (x - 0.0009, r + 0.0008), (x + 0.0009, r + 0.0008), (x + 0.0009, r - 0.0001)], 0.0003, True), "X", 20, True), mat, S @ T((0, y, z)))
    kant = math.copysign(1, y)
    s.erbij(slang([(x, kant * voet, z * 0.5), (x, y - kant * (r + 0.0003), z)], 0.0010, 10, False), mat, S)


def eerste_lid(vinger, col, m, zaad):
    """Het eerste lid van een vinger: een knokkel op de dwarsplaat van ring B, een schacht zoals die van een kootje, en
    het scharnier om <vinger>_01_r zoals bij de middenhandstangen van v5. Beweegt niet, hangt aan hand_r."""
    s, d, e, r = Stuk(), LID, EERSTE[vinger], 0.0033
    H = armkit.seg("hand_r").inverted()
    a, b = Vector(e["start"]), H @ armkit.oorsprong(vinger + "_01_r")
    D = (b - a).length
    x = (b - a).normalized()
    J = gewricht(x, vinger + "_01_r", "hand_r")
    z = J.to_3x3().col[2]
    z = (z - x * z.dot(x)).normalized()
    S = Matrix.Identity(4)
    S.col[0].xyz, S.col[1].xyz, S.col[2].xyz, S.col[3].xyz = x, z.cross(x), z, a
    staal = {"index": m["staal"], "middle": m["grijs"], "ring": m["staal"], "pinky": m["zwaar"]}[vinger]
    x0, eind, xm = d["hals"], D - d["terug"], e["xm"]
    # ---- de knokkel bij de ring ----
    if vinger == "pinky":                                         # de bol naast de pols: op de rand van de band gelast
        R, x0 = 0.0080, 0.0080
        prof = [(-0.0068, 0)] + [(R * math.sin(t), R * math.cos(t)) for t in (math.radians(-58 + 116 * i / 26) for i in range(27))] + [(0.0068, 0)]
        prof = [(h, q - 0.0006 if abs(h) < 0.0007 else q) for h, q in prof]
        s.erbij(rev(prof, "Z", 48, deuk=0.0003, zaad=zaad), m["staal"], S)
        kop(s, m["grijs"], "gleuf", S @ T((0, 0, 0.0066)), 0.0030, 0.0011, 0.9)
        kop(s, m["grijs"], "zeskant", S @ OM @ T((0, 0, 0.0066)), 0.0032, 0.0014, 0.2)
        rij = []
        for i in range(41):                                       # las waar de bol over de band ligt
            h = 236.0 + 68.0 * i / 40
            for k in range(60):
                p = rond_ring(h, ring_r(h), 0.0150 + 0.0170 * k / 59)
                if (p - a).length <= R + 0.0001:
                    rij.append(p)
                    break
        s.erbij(las(rij, 0.0009, zaad), m["zwaar"])
        print(f"[report] 40_hand bol van de pink: las over {len(rij)} punten van de band")
    else:                                                         # wangen, pen en lepels zoals elk ander scharnier; de lepels staan in de plaat
        soort, kant, stijl = e["kop"]
        scharnier(s, m, S, dict(d, wang=LID_WANG), soort, kant, zaad + 9, stijl)
        lip(s, m, d, mat=staal, M=S)
        v = S @ Vector((-0.0070, 0, 0))                           # voetplaatje op de dwarsplaat, met een las
        s.erbij(rev(rond([(PLAAT_X[1] - 0.0006, 0), (PLAAT_X[1] - 0.0006, 0.0056), (PLAAT_X[1] + 0.0012, 0.0052), (PLAAT_X[1] + 0.0012, 0)], 0.0004), "X", 24, deuk=0.0006, freq=300, zaad=zaad), m["zwaar"], T((0, v.y, v.z)))
    # ---- de schacht ----
    kraag(s, m["staal"], x0, x0 + RINGETJE + 0.0004, d["ring"], 0.0004, zaad, S)
    n, bocht = max(20, int((eind - x0) / 0.0009)), e["bocht"]
    buig = lambda q: bocht * math.sin(math.pi * max(0.0, min(1.0, (q - x0) / (eind - x0))))
    dikte = taps(d, x0, eind)
    r = dikte(xm)
    bm = rev([(x0 - 0.0006, 0)] + [(x0 - 0.0006 + (eind - x0 + 0.0006) * i / n, dikte(x0 + (eind - x0) * i / n)) for i in range(n + 1)] + [(eind, 0)], "X", 40, deuk=0.00028, zaad=zaad)
    for v in bm.verts:
        v.co.y += buig(v.co.x)
    s.erbij(bm, staal, S)
    B = S @ T((0, buig(xm), 0))
    if vinger == "index":                                         # verbindingsbus met twee randen en een stelschroef
        kraag(s, m["staal"], xm - 0.0028, xm + 0.0028, 0.0042, 0.0004, zaad, B)
        for q in (xm - 0.0034, xm + 0.0017):
            kraag(s, m["staal"], q, q + 0.0017, 0.0048, 0.0005, zaad + q * 900, B)
        kop(s, m["grijs"], "gleuf", B @ T((xm, -0.0041, 0)) @ NAAR_MIN_Y, 0.0017, 0.0010, 0.5)
        kraag(s, m["zwaar"], 0.0415, 0.0430, 0.0040, 0.0004, zaad + 4, S @ T((0, buig(0.042), 0)))
        kraag(s, m["staal"], 0.0150, 0.0162, 0.0043, 0.0004, zaad + 6, S)
    elif vinger == "middle":                                      # klemband uit een ander ding, met oren en een bout
        s.erbij(rev(rond([(xm - 0.0034, r - 0.0003), (xm - 0.0034, r + 0.0011), (xm + 0.0034, r + 0.0011), (xm + 0.0034, r - 0.0003)], 0.0004, True), "X", 36, True, deuk=0.0002, zaad=zaad), m["zwaar"], B)
        for q in (-0.0021, 0.0007):
            s.erbij(doos(xm - 0.0030, xm + 0.0030, r, r + 0.0042, q, q + 0.0014, 0.0004), m["zwaar"], B)
        kop(s, m["grijs"], "zeskant", B @ T((xm, r + 0.0026, 0.0021)), 0.0016, 0.0011, 0.3)
        s.erbij(zeskant(0.0016, 0.0020, 0.0032, 0.8), m["grijs"], B @ OM @ T((xm, r + 0.0026, 0)))
        s.erbij(las(cirkel(0.0390, dikte(0.039), 10, 370, 36), 0.0007, zaad), m["zwaar"], S @ T((0, buig(0.039), 0)))
        kraag(s, m["staal"], 0.0394, 0.0452, dikte(0.040) + 0.0005, 0.0003, zaad, S @ T((0, buig(0.042), 0)))
        kraag(s, m["staal"], 0.0140, 0.0154, 0.0043, 0.0004, zaad + 2, S @ T((0, buig(0.015), 0)))
    elif vinger == "ring":                                        # gebroken: een halve pijp erover, gelast en met draad gebonden
        s.erbij(las(cirkel(xm - 0.0062, r + 0.0002, 0, 360, 34), 0.0007, zaad), m["zwaar"], B)
        kraag(s, m["staal"], xm - 0.0060, xm + 0.0036, r + 0.0008, 0.0005, zaad, B)
        s.erbij(las(cirkel(xm + 0.0039, r + 0.0002, 30, 340, 34), 0.0008, zaad + 1), m["zwaar"], B)
        draadwikkel(s, m["koper"], 0.0150, 0.0206, dikte(0.018) + 0.0001, 0.00045, S @ T((0, buig(0.018), 0)), kant=2.6, zaad=zaad)
        kraag(s, m["staal"], 0.0430, 0.0444, 0.0041, 0.0004, zaad + 3, S @ T((0, buig(0.0435), 0)))
    else:                                                         # een moer van een andere leiding
        moer(s, m["grijs"], xm - 0.0028, xm + 0.0024, 0.0047, 0.3, B)
        kraag(s, m["staal"], xm + 0.0024, xm + 0.0036, 0.0043, 0.0003, zaad, B)
    # ---- de trekdraad ----
    if e["k"]:
        k, h1 = e["k"], {"index": 0.0067, "middle": 0.0061, "ring": 0.0060}[vinger]
        xe = eind - 0.0022
        pts = [(-0.0085, k * 0.0080, 0.0006), (-0.0030, k * 0.0083, 0.0004), (0.0035, k * 0.0083, 0.0), (0.0100, k * 0.0066, -0.0003)]
        pts += [(xm - 0.0060, k * h1 + 0.0003 * math.sin(zaad), 0.0003), (xm, k * h1 + buig(xm), 0.0), (xm + 0.0070, k * 0.0060, -0.0004)]
        pts += [((xm + xe) / 2 + 0.003, k * 0.0056 + buig(0.04) * 0.5, 0.0003), (xe, k * 0.0056, 0.0), (xe + 0.0024, k * 0.0056, 0.0001)]
        s.erbij(slang(pts, 0.0012, 12), m["koper"] if vinger == "middle" else m["zwaar"], S)
        oogje(s, m["staal"], S, xe, k * 0.0056)
        kraag(s, m["grijs"], xe + 0.0009, xe + 0.0022, 0.0018, 0.0003, zaad, S @ T((0, k * 0.0056, 0)))     # nippel
        oogje(s, m["staal"], B, xm + {"index": 0.0, "middle": 0.0070, "ring": -0.0010}[vinger], k * {"index": h1, "middle": 0.0060, "ring": h1}[vinger])
    else:                                                         # de pink trekt niets meer: de draad hangt los in een lus
        c = lambda q, w, u: S.inverted() @ (a + x * q + Vector((0, u, -w)))
        s.erbij(slang([c(0.0015, 0.0060, -0.002), c(0.0040, 0.0100, -0.003), c(0.0120, 0.0142, -0.0040), c(0.0220, 0.0140, -0.0035), c(0.0290, 0.0100, -0.0020), c(0.0305, 0.0058, -0.0008), c(0.0312, 0.0020, 0.0)], 0.0009, 10), m["koper"], S)
        draadwikkel(s, m["koper"], 0.0298, 0.0330, dikte(0.0315) + 0.0001, 0.00042, S @ T((0, buig(0.0315), 0)), kant=1.0, zaad=zaad)
    # ---- het eind: ongewijzigd, zodat de kootjes passen ----
    kraageind(s, m, d, D, zaad, S)
    soort, kant, stijl = e["eind"]
    scharnier(s, m, J, d, soort, kant, zaad, stijl)
    print(f"[report] 40_hand eerste lid {vinger}: {D * 1000:.1f} mm van knokkel tot knokkel")
    return s.klaar("40_eerste_lid_" + vinger, col, "hand_r")


def build(ctx):
    col = ctx.col()
    m = dict(staal=eigen("roest_staal", rough=0.40, base="#403527", wear="#ab9674", wear_amount=0.8, tint="#4b2f18", tint_amount=0.4), zwaar=eigen("roest_zwaar", base="#3f2b1b", rough=0.52, metallic=0.95, wear="#8d6c4c", wear_amount=0.5), grijs=eigen("staal_grijs"), messing=eigen("messing_dof"),
             koper=eigen("koper_roest", base="#54301b", wear="#94602f", wear_amount=0.3), rubber=eigen("rubber_oud", "40_dop_oud", base="#66523f", wear="#8a7259", wear_amount=0.3))
    obs = [pols(col, m), polsring_b(col, m), duimsteun(col, m)]
    leden = [eerste_lid(v, col, m, 1.0 + 1.3 * i) for i, v in enumerate(("index", "middle", "ring", "pinky"))]
    kootjes = [kootje(b, col, m, 0.7 + 1.9 * i) for i, b in enumerate(sorted(KOOTJES))]
    pinkstomp(col, m)
    pennen = 1 + len(leden) + sum("schacht" in k for k in KOOTJES.values())
    print(f"[report] 40_hand aantallen: kootjes {len(kootjes)}, eerste vingerleden {len(leden)}, scharnieren met pen {pennen}, stomp 1, vaste delen aan hand_r {len(obs) + len(leden)}")
    print("[report] 40_hand zichtbare schacht tussen de ringetjes (mm): " + ", ".join(
        f"{b[:-2]} {(armkit.lengte(b) - (DUIM if b[0] == 't' else VINGER)['hals'] - (DUIM if b[0] == 't' else VINGER)['terug'] - 2 * RINGETJE) * 1000:.1f}"
        for b in KOOTJES if "schacht" in KOOTJES[b]))
    for naam, d, w in (("vinger", VINGER, VINGER["wang"]), ("duim", DUIM, DUIM["wang"]), ("eerste lid", LID, LID_WANG)):
        print(f"[report] 40_hand {naam}: knokkel r {w * 1000:.1f}, schacht r {d['r'] * 1000:.1f} naar {d['r1'] * 1000:.1f}: verhouding {w / d['r']:.2f} naar {w / d['r1']:.2f}")
    for v in ("thumb", "index", "middle", "ring"):
        n = sum(armkit.lengte(f"{v}_{i}_r") for i in ("01", "02", "03")) * 1000
        print(f"[report] 40_hand {v}: eerste knokkel tot top {n:.1f} mm in v6, nu {n + (DUIM if v == 'thumb' else VINGER)['voorbij'] * 1000:.1f}")
    ctx.kit.report(ctx.part)
