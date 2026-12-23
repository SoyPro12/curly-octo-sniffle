"""40_hand: polskogel, handblok, duimsteun, vier middenhandstangen, twaalf kootjes en de afgebroken pink.

Alles wordt per bot gebouwd in de segmentruimte van dat bot (armkit.seg: oorsprong in het gewricht, +X langs het bot,
Z de scharnieras, +Y de palmkant) en met armkit.put op zijn plaats gezet. Eén object per kootje. Elk scharnier: de
wangen met de pen zitten aan het vorige deel en staan om de scharnieras van het VOLGENDE bot; de lip van het volgende
deel heeft een boring van r 0.0029, zodat de pen (r 0.0025) speling heeft.

De klasse Stuk verzamelt losse, gesloten vormen in één mesh; de vormfuncties hieronder geven elk een bmesh terug.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import armkit
import kit

PEN, BORING = 0.0025, 0.0029
VINGER = dict(lip=0.0080, h=0.0038, hals=0.0095, r=0.0060, wang=0.0085, z0=0.0045, z1=0.0070, hy=0.0056)
DUIM = dict(lip=0.0090, h=0.0043, hals=0.0110, r=0.0070, wang=0.0095, z0=0.0050, z1=0.0090, hy=0.0066)


# ---------- materialen: dezelfde tinten als parts.json, met randen, vuil en ruis op de maat van een vinger ----------
def eigen(key, **anders):
    a = dict(kit.LIBRARY[key], edge=0.0008, crevice=0.0055, scale=170.0)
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


# ---------- vaste onderdelen ----------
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


def scharnier(s, m, J, d, arm, over, soort="gleuf", kant=1, zaad=0.0, arm_mat=None):
    """Twee wangen op platte armen, met pen en schroefkop. J: oorsprong = gewricht, Z = scharnieras, -X = naar het deel."""
    r, z0, z1 = d["wang"], d["z0"], d["z1"]
    for k in (1, -1):
        S = J if k == 1 else J @ OM
        met_kop = k == kant
        g = 0.0006
        prof = [(z0, 0), (z0, r), (z1, r), (z1, r * 0.79), (z1 - g, r * 0.75), (z1 - g, r * 0.53)]
        prof += [(z1, r * 0.49), (z1, 0)] if met_kop else [(z1 - g, 0)]
        s.erbij(rev(rond(prof, 0.0005), "Z", 48, deuk=0.00016, zaad=zaad + k), m["staal"], S)
        zt = min(z1, z0 + 0.0028) - 0.0002
        s.erbij(doos(-(arm + over), 0.0, -0.005, 0.005, z0 + 0.0001, zt, 0.0005), arm_mat or m["staal"], S)
        if over >= 0.0025:
            kop(s, m["grijs"], "nagel", S @ T((-(arm + over) + 0.0017, 0.0018 if k > 0 else -0.0014, zt)), 0.0011, 0.0006)
        if met_kop:
            kop(s, m["grijs"], soort, S @ T((0, 0, z1)), PEN, 0.00095, 0.4 + zaad)
        else:
            s.erbij(rev([(z1 - g - 0.0004, 0), (z1 - g - 0.0004, 0.0027), (z1 - 0.0003, 0.0025), (z1 - 0.0001, 0.0014), (z1 - 0.0002, 0)], "Z", 20, deuk=0.0003, freq=700, zaad=zaad), m["grijs"], S)
    s.erbij(rev([(-z0 - 0.001, 0), (-z0 - 0.001, PEN), (z0 + 0.001, PEN), (z0 + 0.001, 0)], "Z", 28), m["grijs"], J)


def lip(s, m, d, zaad=0.0):
    r, h = d["lip"], d["h"]
    prof = [(-h, BORING), (-h, r), (-0.0009, r), (-0.0005, r - 0.0005), (0.0005, r - 0.0005), (0.0009, r), (h, r), (h, BORING)]
    s.erbij(rev(rond(prof, 0.0006, True), "Z", 48, True), m["staal"])
    s.erbij(doos(0.0044, d["hals"] + 0.0012, -d["hy"], d["hy"], -h, h, 0.0007), m["staal"])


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


# ---------- kootjes ----------
def top(s, m, d, L, R, soort, zaad):
    """Schacht en afgeronde top van een topkootje, met een versleten rubber dop op de palmkant."""
    x0 = d["hals"]
    xb = x0 + (L - x0) * 0.36                     # hier begint de vingertop
    a = R * 1.25
    xc = L - a

    def straal(x):
        if x >= xc:
            return R * math.sqrt(max(0.0, 1 - ((x - xc) / a) ** 2.0))
        t = max(0.0, min(1.0, (x - xb) / 0.0022))
        return R * (0.86 + 0.14 * t * t * (3 - 2 * t))
    schacht(s, m["staal"], x0, xb + 0.001, R * 0.86, zaad)
    kr = min(R + 0.0008, d["r"] + 0.0004)
    if soort == "moer":
        moer(s, m["staal"], xb - 0.0022, xb + 0.0012, kr + 0.0004, 0.35)
    else:
        kraag(s, m["zwaar"] if soort == "las" else m["staal"], xb - 0.0014, xb + 0.0010, kr, zaad=zaad)
    kraag(s, m["staal"], x0, x0 + 0.0016, R + 0.0005, zaad=zaad + 2)
    n = 26
    xs = [xb + (xc - xb) * i / 10 for i in range(10)] + [xc + a * math.sin(math.pi / 2 * i / (n - 10)) for i in range(n - 10)]
    prof = [(xb, 0)] + [(x, straal(x)) for x in xs] + [(L, 0)]
    s.erbij(rev(prof, "X", 44, deuk=0.00042, freq=190, zaad=zaad), m["staal"])
    if soort == "las":
        s.erbij(las(cirkel(xb + 0.0012, R * 0.98, n=30), 0.0006, zaad), m["zwaar"])
    if soort == "groef":
        for k in range(3):
            s.erbij(rev(rond([(xb + 0.0021 + k * 0.0015, R * 0.9), (xb + 0.0021 + k * 0.0015, R + 0.0003), (xb + 0.0029 + k * 0.0015, R + 0.0003), (xb + 0.0029 + k * 0.0015, R * 0.9)], 0.0002, True), "X", 40, True), m["staal"])
    kop(s, m["grijs"], "gleuf" if soort != "moer" else "zeskant", T((xc - 0.0006, -R + 0.0003, 0)) @ NAAR_MIN_Y, 0.0017, 0.0008, zaad)
    # rubber: een gesloten lapje dat aan de randen onder het metaal duikt
    xa, xz = L - (L - 0) / 3, L - 0.0012
    nu, nv, half = 22, 26, math.radians(78)
    bm = bmesh.new()
    buiten, binnen = [], []
    for i in range(nu + 1):
        u = i / nu
        x = xa + (xz - xa) * math.sin(u * math.pi / 2)
        rij, rij2 = [], []
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            t = v * half * (1.0 - 0.10 * u)
            rand = min(1.0, min(u, 1 - u * 0.985) * 7, (1 - abs(v)) * 6)
            slijt = noise.noise(Vector((x * 330, v * 1.6, zaad * 3.7)))
            dik = -0.0003 + rand * (0.0013 + 0.0006 * min(0.0, slijt))
            if 0.12 < u < 0.8 and int(u * 15) % 2 == 0:
                dik -= 0.00038 * rand
            rr = straal(x) + dik
            nx = dik * 0.6 * max(0.0, (x - xc) / a)
            rij.append(bm.verts.new((x + nx, rr * math.cos(t), rr * math.sin(t))))
            r2 = max(straal(x) - 0.0009, 0.0002)
            rij2.append(bm.verts.new((x - 0.0003, r2 * math.cos(t), r2 * math.sin(t))))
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


# schacht = hoe de schacht eruitziet, kop en kant = de schroefkop van het scharnier aan het einde
KOOTJES = {
    "thumb_01_r": dict(schacht="band", kop="zeskant", kant=1), "thumb_02_r": dict(schacht="las", kop="gleuf", kant=1),
    "index_01_r": dict(schacht="stang", kop="gleuf", kant=1), "index_02_r": dict(schacht="moer", kop="kruis", kant=1),
    "middle_01_r": dict(schacht="draad", kop="zeskant", kant=-1), "middle_02_r": dict(schacht="tap", kop="gleuf", kant=1),
    "ring_01_r": dict(schacht="klem", kop="kruis", kant=1), "ring_02_r": dict(schacht="las", kop="zeskant", kant=-1),
    "thumb_03_r": dict(top="las"), "index_03_r": dict(top="groef"), "middle_03_r": dict(top="moer"), "ring_03_r": dict(top="las"),
}


def kootje(bot, col, m, zaad):
    d = DUIM if bot.startswith("thumb") else VINGER
    L, spec, s = armkit.lengte(bot), KOOTJES[bot], Stuk()
    lip(s, m, d, zaad)
    if "top" in spec:
        top(s, m, d, L, 0.0065 if d is DUIM else 0.0055, spec["top"], zaad)
        return s.klaar("40_" + bot, col, bot)
    x0, x1, r, soort = d["hals"], L - d["hals"], d["r"], spec["schacht"]
    kr = r + 0.0008
    wissel = 0.0016 + 0.0006 * math.sin(zaad * 2.1)
    kraag(s, m["staal"], x0, x0 + wissel, kr, zaad=zaad)
    kraag(s, m["staal"], x1 - 0.0018, x1, kr, zaad=zaad + 5)
    lang = x1 - x0
    if soort == "stang":                                          # dun trekstangetje op de rug
        schacht(s, m["staal"], x0, x1, r - 0.0004, zaad)
        y = -(r + 0.0026)
        s.erbij(slang([(x0 + 0.0015, y, 0.0004), (x1 - 0.0012, y - 0.0002, -0.0003)], 0.0011, 12, False), m["grijs"])
        for x, b in ((x0 + 0.0034, 0.0024), (x1 - 0.0036, 0.0028)):
            s.erbij(doos(x - b / 2, x + b / 2, y - 0.0016, -r + 0.001, -0.0018, 0.0018, 0.0004), m["zwaar"])
            kraag(s, m["zwaar"], x - b / 2, x + b / 2, r + 0.0004, 0.0003, zaad)
    elif soort == "draad":                                        # gebarsten en met ijzerdraad hersteld
        schacht(s, m["staal"], x0, x1, r - 0.0003, zaad)
        xm = x0 + lang * 0.50
        draadwikkel(s, m["koper"], xm - 0.0040, xm + 0.0034, r - 0.0003, zaad=zaad)
        s.erbij(las([(x0 + 0.002, -(r - 0.0004) * 0.6, (r - 0.0004) * 0.8), (xm + 0.001, -(r - 0.0004) * 0.75, (r - 0.0004) * 0.66), (x1 - 0.002, -(r - 0.0004) * 0.6, (r - 0.0004) * 0.8)], 0.0006, zaad), m["zwaar"])
    elif soort == "klem":                                         # licht gebogen, met een slangklem
        schacht(s, m["staal"], x0, x1, r - 0.0004, zaad, bocht=0.0009)
        slangklem(s, m, x0 + lang * 0.60, r + 0.0001, M=T((0, -0.0008, 0)))
        kraag(s, m["zwaar"], x0 + lang * 0.18, x0 + lang * 0.34, r + 0.0003, zaad=zaad, M=T((0, -0.0006, 0)))
    elif soort == "band":                                         # zware klemband met twee bouten
        schacht(s, m["staal"], x0, x1, r - 0.0002, zaad)
        xm = (x0 + x1) / 2
        kraag(s, m["zwaar"], xm - 0.0034, xm + 0.0030, r + 0.0010, 0.0005, zaad)
        for dx, dz, k in ((-0.0002, 0.0, "zeskant"), (0.0, 0.0052, "nagel")):
            t = math.pi + dz / r
            M = T((xm + dx, (r + 0.0009) * math.cos(t), (r + 0.0009) * math.sin(t))) @ NAAR_MIN_Y
            if dz:
                M = Matrix.Rotation(dz / r, 4, "X") @ T((xm + dx, -(r + 0.0009), 0)) @ NAAR_MIN_Y
            kop(s, m["grijs"], k, M, 0.0021, 0.0013, 0.5)
    elif soort == "moer":
        schacht(s, m["staal"], x0, x1, r - 0.0008, zaad)
        moer(s, m["zwaar"], x0 + lang * 0.30, x0 + lang * 0.72, r + 0.0007, 0.25)
    elif soort == "tap":                                          # een stuk draadstang
        schacht(s, m["grijs"], x0, x1, r, zaad, 0.00008, fn=lambda x: r - 0.0004)
        for k in range(int(lang / 0.0009) - 2):
            x = x0 + 0.0019 + k * 0.0009
            if x < x1 - 0.0022:
                s.erbij(rev([(x, r - 0.0006), (x + 0.00042, r + 0.0001), (x + 0.00084, r - 0.0006)], "X", 36, True), m["grijs"])
    else:
        schacht(s, m["staal"], x0, x1, r - 0.0002, zaad, 0.0004)
        s.erbij(las(cirkel((x0 + x1) / 2 - 0.0004, r - 0.0001, 20, 370, 36), 0.0007, zaad), m["zwaar"])
    n = {"01": "02", "02": "03"}[bot[-4:-2]]
    J = gewricht((1, 0, 0), bot[:-4] + n + "_r", bot)
    scharnier(s, m, J, d, d["hals"], min(0.0042, lang * 0.36), spec["kop"], spec["kant"], zaad)
    return s.klaar("40_" + bot, col, bot)


def pinkstomp(col, m):
    d, s, zaad = VINGER, Stuk(), 8.3
    lip(s, m, d, zaad)
    kraag(s, m["staal"], 0.0095, 0.0111, 0.0067, zaad=zaad)
    n, r1, r2 = 64, 0.0060, 0.0044
    bm = bmesh.new()
    ringen = []
    rand = []
    for i in range(n):
        t = math.tau * i / n
        c = Vector((math.cos(t) * 1.7, math.sin(t) * 1.7, 2.2))
        grof, fijn = noise.noise(c), noise.noise(c * 4.3)
        rand.append(max(0.0117, min(0.0160, 0.0139 + 0.0036 * grof + 0.0024 * fijn + (0.0007 if i % 2 else -0.0005))))
    for f, r in ((0.0, r1), (0.35, r1), (0.7, r1 + 0.0002), (1.0, r1 + 0.0006), (1.0, r2 + 0.0009), (0.6, r2 + 0.0002), (0.0, r2)):
        ringen.append([bm.verts.new((0.0098 + (rand[i] - 0.0098) * f, (r + (0.0005 * noise.noise(Vector((i * 0.4, f * 3, 1))) if f > 0.5 else 0)) * math.cos(math.tau * i / n),
                                     r * math.sin(math.tau * i / n))) for i in range(n)])
    for A, B in list(zip(ringen, ringen[1:])) + [(ringen[-1], ringen[0])]:
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], B[i], B[j], A[j]))
    s.erbij(bm, m["staal"])
    s.erbij(rev([(0.0098, 0), (0.0098, 0.0048), (0.0112, 0.0046), (0.0116, 0.002), (0.0113, 0)], "X", 30, deuk=0.0008, freq=500, zaad=2), m["zwaar"])
    s.erbij(slang([(0.0108, 0.0012, 0.001), (0.0150, 0.0018, 0.0012), (0.0178, 0.0002, 0.0032), (0.0186, -0.0026, 0.0036), (0.0206, -0.0036, 0.0020)], 0.0006, 8), m["koper"])
    s.erbij(slang([(0.0108, -0.0018, -0.001), (0.0138, -0.0022, -0.0014), (0.0158, -0.0012, -0.0026)], 0.0005, 8), m["rubber"])
    return s.klaar("40_pinkstomp", col, "pinky_01_r")


# ---------- de hand zelf ----------
def pols(col, m):
    s = Stuk()
    s.erbij(rev([(-0.012, 0)] + [(-0.012 * math.cos(math.pi * i / 28), 0.012 * math.sin(math.pi * i / 28)) for i in range(1, 28)] + [(0.012, 0)], "X", 48), m["grijs"])
    schacht(s, m["grijs"], 0.008, 0.0245, 0.006, 1.2, 0.00012)
    s.erbij(las(cirkel(0.0224, 0.0062, n=40), 0.0008, 4.0), m["zwaar"])
    return s.klaar("40_polskogel", col, "hand_r")


def handblok(col, m):
    s = Stuk()
    def plaat(hoeken):                                            # omtrek in (x, z); wordt langs Y uitgetrokken
        return [(x, -z) for x, z in hoeken]                       # NAAR_Y draait -y van het vlak naar +z
    a, b, z = 0.022, 0.036, 0.030
    rug = plaat([(a, -z + .003), (a + .003, -z), (b - .004, -z), (b, -z + .004), (b, z - .002), (b - .002, z), (a + .005, z), (a, z - .005)])
    palm = plaat([(a, -z + .005), (a + .005, -z), (b - .002, -z), (b, -z + .002), (b, z - .004), (b - .004, z), (a + .002, z), (a, z - .002)])

    def gat(x, zz, r, y0=-0.02, y1=0.02):
        bm = rev([(y0, 0), (y0, r), (y1, r), (y1, 0)], "Z", 28)
        bmesh.ops.transform(bm, matrix=T((x, 0, zz)) @ NAAR_Y, verts=bm.verts)
        return bm
    for pts, y0, y1, gaten in ((rug, -0.0130, -0.0098, ((0.0295, 0.0122, 0.0036), (0.0290, -0.0178, 0.0026), (0.0250, 0.0245, 0.0013))),
                               (palm, 0.0028, 0.0060, ((0.0295, 0.0122, 0.0036), (0.0290, -0.0178, 0.0026), (0.0312, -0.0060, 0.0016)))):
        bm = prisma(pts, y0, y1, 0)
        bmesh.ops.transform(bm, matrix=NAAR_Y, verts=bm.verts)
        s.erbij(boor(bm, [gat(*g) for g in gaten]), m["staal"])
    kern = doos(0.0224, 0.0348, -0.0100, 0.0030, -0.0290, 0.0290, 0)
    s.erbij(boor(kern, [doos(0.0255, 0.05, -0.02, 0.02, 0.0082, 0.0162, 0), doos(0.0255, 0.05, -0.02, 0.02, -0.0204, -0.0152, 0)], 0.0004), m["zwaar"])
    for x, zz, k, r in ((0.0290, 0.0020, "zeskant", 0.0026), (0.0325, 0.0235, "gleuf", 0.0022), (0.0285, -0.0095, "zeskant", 0.0024), (0.0275, -0.0255, "kruis", 0.0024)):
        kop(s, m["grijs"], k, T((x, -0.0130, zz)) @ NAAR_MIN_Y, r, 0.0013, x * 900)
    for x, zz, k, r in ((0.0275, 0.0, "nagel", 0.0024), (0.0280, -0.0252, "gleuf", 0.0023)):
        kop(s, m["grijs"], k, T((x, 0.0060, zz)) @ NAAR_Y, r, 0.0010, x * 700)
    s.erbij(las([(0.0224, -0.0098, -0.0285), (0.0222, -0.0098, -0.0225)], 0.0007, 1), m["zwaar"])
    s.erbij(las([(0.0350, -0.0098, 0.0285), (0.0350, -0.0098, 0.0175)], 0.0008, 2), m["zwaar"])
    s.erbij(las([(0.0245, 0.0030, -0.0292), (0.0335, 0.0030, -0.0292)], 0.0008, 3), m["zwaar"])
    for zz in (0.018, -0.018):                                    # busjes voor de polsdraden E
        M = T((0, -0.008, zz))
        s.erbij(rev(rond([(0.0225, 0.00195), (0.0225, 0.0025), (0.0160, 0.0025), (0.0160, 0.00195)], 0.00015, True), "X", 28, True), m["messing"], M)
        s.erbij(rev(rond([(0.0225, 0.0020), (0.0225, 0.0033), (0.0212, 0.0033), (0.0212, 0.0020)], 0.0003, True), "X", 28, True), m["messing"], M)
    return s.klaar("40_handblok", col, "hand_r")


def duimsteun(col, m):
    """Wangen om de scharnieras van thumb_01_r. De onderste wang zit op een voetstrip in het blok; de bovenste hangt aan
    een ruggetje achter de lip langs, aan de kant waar de duim nooit komt."""
    s, d = Stuk(), DUIM
    J = armkit.seg("hand_r").inverted() @ armkit.seg("thumb_01_r")
    scharnier_J = J @ Matrix.Rotation(math.radians(RUG), 4, "Z") @ Matrix.Rotation(math.pi, 4, "Z")
    scharnier(s, m, scharnier_J, d, 0.0110, 0.0, "gleuf", 1, 6.0)
    R = J @ Matrix.Rotation(math.radians(RUG), 4, "Z")            # +X van R wijst naar het ruggetje
    s.erbij(doos(0.0100, 0.0128, -0.005, 0.005, -0.0078, 0.0078, 0.0007), m["staal"], R)
    kop(s, m["grijs"], "nagel", R @ T((0.0128, 0.0016, 0.0035)) @ NAAR_X, 0.0014, 0.0008)
    kop(s, m["grijs"], "nagel", R @ T((0.0128, -0.0012, -0.0036)) @ NAAR_X, 0.0014, 0.0008)
    s.erbij(doos(-0.0050, 0.0050, -0.0025, 0.0025, -0.0170, -0.0070, 0.0005), m["staal"], R)
    # las rond de wang waar hij het blok raakt
    seg_pts = []
    for k in range(73):
        t = math.tau * k / 72
        seg_pts.append(J @ Vector((0.0096 * math.cos(t), 0.0096 * math.sin(t), -0.0082)))
    deel = [p for p in seg_pts if -0.0005 < p.y < 0.0075 and p.x > 0.0205]
    if len(deel) > 4:
        s.erbij(las(deel, 0.0009, 5.0), m["zwaar"])
    return s.klaar("40_duimsteun", col, "hand_r")


RUG = 235.0


def middenhand(vinger, col, m, zaad):
    s, d, r = Stuk(), VINGER, 0.0045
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
    eind = D - 0.0095
    n = 40
    bocht = {"ring": 0.0010, "pinky": -0.0007}.get(vinger, 0.0)
    bm = rev([(-0.002, 0)] + [(-0.002 + (eind + 0.002) * i / n, r) for i in range(n + 1)] + [(eind, 0)], "X", 32, deuk=0.00030, zaad=zaad)
    for v in bm.verts:
        v.co.y += bocht * math.sin(math.pi * max(0, min(1, v.co.x / eind)))
    s.erbij(bm, m["zwaar"], S)
    moer(s, m["staal"], 0.0012, 0.0048, 0.0060, zaad, S)
    B = S @ T((0, bocht * 0.95, 0))
    if vinger == "index":
        kraag(s, m["staal"], 0.0215, 0.0270, 0.0060, 0.0006, zaad, S)
        kop(s, m["grijs"], "zeskant", S @ T((0.0242, -0.0058, 0)) @ NAAR_MIN_Y, 0.0019, 0.0014)
        kraag(s, m["zwaar"], 0.0205, 0.0280, 0.0053, 0.0004, zaad, S)
    elif vinger == "middle":
        for k in range(16):
            x0 = 0.0050 + k * 0.00085
            s.erbij(rev([(x0, r - 0.0003), (x0 + 0.0004, r + 0.0004), (x0 + 0.0008, r - 0.0003)], "X", 28, True), m["zwaar"], S)
        moer(s, m["grijs"], 0.0165, 0.0196, 0.0060, 0.7, S)
        kraag(s, m["staal"], 0.0196, 0.0205, 0.0064, 0.0002, zaad, S)
    elif vinger == "ring":
        draadwikkel(s, m["koper"], 0.0190, 0.0262, r, 0.0005, B, kant=2.6, zaad=zaad)
    else:
        s.erbij(las(cirkel(0.0170, r + 0.0001, 0, 360, 30), 0.0008, zaad), m["staal"], B)
        kraag(s, m["staal"], 0.0176, 0.0240, 0.0054, 0.0005, zaad, B)
        s.erbij(las(cirkel(0.0246, r + 0.0001, 40, 380, 30), 0.0007, zaad + 1), m["staal"], B)
    # vork aan het stangeinde: bus om de stang, dwarsblok, dan alleen de twee wangen
    kraag(s, m["staal"], eind - 0.0085, eind - 0.0040, 0.0060, 0.0006, zaad, S)
    s.erbij(doos(-0.0145, -0.0097, -0.0050, 0.0050, -0.0069, 0.0069, 0.0009), m["staal"], J)
    scharnier(s, m, J, d, 0.0097, 0.0030, {"index": "kruis", "middle": "gleuf", "ring": "zeskant", "pinky": "gleuf"}[vinger],
              1 if vinger != "pinky" else -1, zaad)
    return s.klaar("40_middenhand_" + vinger, col, "hand_r")


def build(ctx):
    col = ctx.col()
    m = dict(staal=eigen("roest_staal", rough=0.42, base="#45372a", wear="#9c8668", tint="#5c3218", tint_amount=0.4), zwaar=eigen("roest_zwaar", base="#4a2c1a", rough=0.65, metallic=0.9, wear="#7d5c40"), grijs=eigen("staal_grijs"), messing=eigen("messing_dof"),
             koper=eigen("koper_roest", base="#54301b", wear="#94602f", wear_amount=0.3), rubber=eigen("rubber_oud", base="#100f0e", wear="#2e2a26", wear_amount=0.12))
    obs = [pols(col, m), handblok(col, m), duimsteun(col, m)]
    stangen = [middenhand(v, col, m, 1.0 + 1.3 * i) for i, v in enumerate(("index", "middle", "ring", "pinky"))]
    kootjes = [kootje(b, col, m, 0.7 + 1.9 * i) for i, b in enumerate(sorted(KOOTJES))]
    pinkstomp(col, m)
    pennen = 1 + len(stangen) + sum("schacht" in k for k in KOOTJES.values())
    print(f"[report] 40_hand aantallen: kootjes {len(kootjes)}, middenhandstangen {len(stangen)}, scharnieren met pen {pennen}, stomp 1, vaste delen aan hand_r {len(obs) + len(stangen)}")
    ctx.kit.report(ctx.part)
