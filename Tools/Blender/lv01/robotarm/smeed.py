"""Gereedschap van v7: vormen die er gesmeed, gebogen en versleten uitzien. Naast kit.py (dat blijft zoals het is).

Alles bouwt rechtstreeks in de BOUWRUIMTE (objectmatrix is de eenheid), zodat de materialen van 70_afwerking de plaats
op de arm kennen. Elke functie geeft een object terug; `Bak` verzamelt stukken en voegt ze per naam samen tot één object
aan één bot.

  buis(...)      ronde buis langs punten, met een straal die verloopt (hulzen, wartels en ringen zitten in het profiel)
  draai(...)     omwentelingslichaam om een as (assen, naven, koppen, ringen, lens)
  lat(...)       platte strip langs punten met een normaal per punt (balken, banden, beugels)
  band(...)      gesloten strip om een bundel, met opstaande randen
  plaat(...)     vlakke plaat met gaten, uit een omtrek in 2D
  schaal(...)    gebogen plaat met gaten: omtrek in (u, v), en een functie die (u, v) naar een punt brengt
  bout, nagel    kop met ring, zeskant of bol, elk een beetje scheef
Alle ruwheid komt uit mathutils.noise op de plaats in de ruimte: elke bouw is gelijk.
"""
import math
import random

import bpy
import bmesh
import kit
from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt

R = random.Random(7)


def V(*a):
    return Vector(a[0]) if len(a) == 1 else Vector(a)


def _ob(name, verts, faces, mat, glad=True, hoek=38):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        if len(set(f)) == len(f):
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [glad] * len(me.polygons))
    if glad:
        me.set_sharp_from_angle(angle=math.radians(hoek))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(kit.mat(mat) if isinstance(mat, str) else mat)
    return ob


def ruw(p, amp, schaal=60.0):
    return noise.noise_vector(V(p) * schaal) * amp


def deuk(ob, amp=0.0004, schaal=70.0):
    """Hamerslag: verschuift elk punt een beetje, volgens zijn plaats."""
    for v in ob.data.vertices:
        v.co += ruw(v.co, amp, schaal) + ruw(v.co + V(3, 1, 2), amp * 0.4, schaal * 3.1)
    return ob


def rand(ob, breed=0.0008, seg=2):
    kit.bevel(ob, breed, seg)
    return ob


def loodrecht(n):
    n = V(n).normalized()
    h = V(0, 0, 1) if abs(n.z) < 0.8 else V(0, 1, 0)
    u = n.cross(h).normalized()
    return u, n.cross(u)


def gladde_lijn(pts, n=10, dicht=False):
    """Catmull-Rom door de punten."""
    P = [V(p) for p in pts]
    if len(P) < 3 and not dicht:
        return [P[0].lerp(P[-1], i / n) for i in range(n + 1)]
    uit = []
    m = len(P)
    for i in range(m if dicht else m - 1):
        a = P[(i - 1) % m] if dicht or i else P[0] * 2 - P[1]
        b, c = P[i], P[(i + 1) % m]
        d = P[(i + 2) % m] if dicht or i + 2 < m else P[-1] * 2 - P[-2]
        for k in range(n):
            t = k / n
            uit.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not dicht:
        uit.append(P[-1])
    return uit


def buis(name, pts, r, mat, seg=28, glad=10, amp=0.0, stap=0.004, dicht=False):
    """r: getal, of een lijst (s, r) met s in meters langs de lijn (twee keer dezelfde s = een trede). Doppen zitten eraan."""
    lijn = gladde_lijn(pts, glad, dicht) if glad else [V(p) for p in pts]
    if dicht:
        lijn.append(lijn[0].copy())
    S = [0.0]
    for a, b in zip(lijn, lijn[1:]):
        S.append(S[-1] + (b - a).length)
    L = S[-1]
    prof = [(0.0, r), (L, r)] if not isinstance(r, (list, tuple)) else [(L + s if s < 0 else s, q) for s, q in r]
    if isinstance(r, (list, tuple)):
        if prof[0][0] > 1e-6:
            prof.insert(0, (0.0, prof[0][1]))
        if prof[-1][0] < L - 1e-6:
            prof.append((L, prof[-1][1]))
    st = []                                              # (s, r)
    for (s0, r0), (s1, r1) in zip(prof, prof[1:]):
        s0, s1 = min(s0, L), min(s1, L)
        n = max(1, int(math.ceil((s1 - s0) / stap)))
        for k in range(n):
            st.append((s0 + (s1 - s0) * k / n, r0 + (r1 - r0) * k / n))
    st.append((L, prof[-1][1]))

    def op(s):
        for i in range(len(S) - 1):
            if s <= S[i + 1] + 1e-12:
                t = (s - S[i]) / max(S[i + 1] - S[i], 1e-12)
                return lijn[i].lerp(lijn[i + 1], t), (lijn[i + 1] - lijn[i]).normalized()
        return lijn[-1], (lijn[-1] - lijn[-2]).normalized()
    t0 = op(0)[1]
    u, _ = loodrecht(t0)
    verts, faces, ringen = [], [], []
    for s, q in st:
        e = 0.5 * stap if len(S) > 2 else 0
        p, _ = op(s)
        t = (op(min(L, s + e))[0] - op(max(0, s - e))[0]).normalized() if e else t0
        u = (u - t * u.dot(t)).normalized()
        w = t.cross(u)
        ringen.append(len(verts))
        for i in range(seg):
            h = math.tau * i / seg
            v = p + (u * math.cos(h) + w * math.sin(h)) * q
            verts.append(v + ruw(v, amp) if amp else v)
    for a, b in zip(ringen, ringen[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((a + i, a + j, b + j, b + i))
    if not dicht:
        faces += [tuple(range(seg)), tuple(range(ringen[-1], ringen[-1] + seg))]
    return _ob(name, verts, faces, mat)


def draai(name, prof, op, as_, mat, seg=40, gesloten=False, amp=0.0):
    """prof = [(langs de as, straal), ...]; op = nulpunt; gesloten: het profiel is een ring."""
    n = V(as_).normalized()
    u, w = loodrecht(n)
    op = V(op)
    verts, faces, ringen = [], [], []
    for a, r in prof:
        if r < 1e-7:
            ringen.append([len(verts)] * seg)
            verts.append(op + n * a)
            continue
        ringen.append(list(range(len(verts), len(verts) + seg)))
        for i in range(seg):
            h = math.tau * i / seg
            v = op + n * a + (u * math.cos(h) + w * math.sin(h)) * r
            verts.append(v + ruw(v, amp) if amp else v)
    for a, b in list(zip(ringen, ringen[1:])) + ([(ringen[-1], ringen[0])] if gesloten else []):
        for i in range(seg):
            j = (i + 1) % seg
            f = []
            for x in (a[i], a[j], b[j], b[i]):
                if x not in f:
                    f.append(x)
            if len(f) > 2:
                faces.append(tuple(f))
    if not gesloten:
        for q in (ringen[0], ringen[-1]):
            if len(set(q)) > 2:
                faces.append(tuple(q))
    return _ob(name, verts, faces, mat)


def lat(name, pts, normalen, breed, dik, mat, glad=8, amp=0.0004, rafel=0.0004, bevel=0.0009, dicht=False, rond=True, seg=2):
    """Strip langs pts; normalen: één vector of één per punt (de buitenkant). breed: getal of functie van t (0..1).
    De punten liggen op de BINNENKANT; de dikte gaat naar buiten."""
    lijn = gladde_lijn(pts, glad, dicht) if glad else [V(p) for p in pts]
    if isinstance(normalen, (Vector, tuple)) and not isinstance(normalen[0], (Vector, tuple, list)):
        N = [V(normalen)] * len(lijn)
    else:
        N = gladde_lijn(normalen, glad, dicht) if glad else [V(x) for x in normalen]
    m = len(lijn)
    verts, faces = [], []
    for i, p in enumerate(lijn):
        a, b = lijn[(i - 1) % m if dicht else max(0, i - 1)], lijn[(i + 1) % m if dicht else min(m - 1, i + 1)]
        t = (b - a).normalized()
        n = (N[i] - t * N[i].dot(t)).normalized()
        z = t.cross(n)
        tt = i / (m - 1)
        w = (breed(tt) if callable(breed) else breed) / 2
        if rond and not dicht:                          # de einden iets smaller: gevijlde hoeken
            if i in (0, m - 1):
                w *= 0.72
        w1 = w + noise.noise(p * 90.0) * rafel * 2
        w2 = w + noise.noise(p * 90.0 + V(9, 2, 4)) * rafel * 2
        for q, h in ((-w1, 0), (-w1, dik), (w2, dik), (w2, 0)):
            v = p + z * q + n * h
            verts.append(v + ruw(v, amp) if amp else v)
    for i in range(m if dicht else m - 1):
        j = (i + 1) % m
        for k in range(4):
            l = (k + 1) % 4
            faces.append((i * 4 + k, i * 4 + l, j * 4 + l, j * 4 + k))
    if not dicht:
        faces += [(0, 1, 2, 3), tuple((m - 1) * 4 + k for k in range(4))]
    ob = _ob(name, verts, faces, mat, True, 50)
    if bevel:
        rand(ob, bevel, seg)
    return ob


def omtrek(cirkels, speling, n=96, macht=None):
    """Bolle omtrek om cirkels [(y, z, r)], `speling` erbuiten: lijst van (y, z), en de normaal per punt."""
    uit = []
    for i in range(n):
        h = math.tau * i / n
        d = V(math.cos(h), math.sin(h))
        uit.append((d, max(c[0] * d.x + c[1] * d.y + c[2] for c in cirkels) + speling))
    P = []
    for i in range(n):                                  # snijpunten van opeenvolgende raaklijnen
        (a, ra), (b, rb) = uit[i], uit[(i + 1) % n]
        det = a.x * b.y - a.y * b.x
        P.append(V((ra * b.y - rb * a.y) / det, (rb * a.x - ra * b.x) / det))
    return P


def band(name, x0, x1, vorm, dik, mat, scheef=(0, 0), lip=0.0010, lipb=0.0030, amp=0.0006, n=120, groef=True):
    """Gegoten band langs X om `vorm` (lijst (y, z), binnenkant). scheef: helling dx per meter in y en z. Aan beide randen
    een opstaande lip, ertussen iets hol, zoals de klemringen op de referentie."""
    m = len(vorm)
    b = x1 - x0
    if groef:
        pr = [(0.0, 0.0), (0.0, dik + lip - 0.0008), (0.0008, dik + lip), (lipb, dik + lip), (lipb + 0.0009, dik), (b - lipb - 0.0009, dik),
              (b - lipb, dik + lip), (b - 0.0008, dik + lip), (b, dik + lip - 0.0008), (b, 0.0)]
    else:
        pr = [(0.0, 0.0), (0.0, dik - 0.0010), (0.0010, dik), (b - 0.0010, dik), (b, dik - 0.0010), (b, 0.0)]
    verts, faces = [], []
    k = len(pr)
    for i, p in enumerate(vorm):
        t = (vorm[(i + 1) % m] - vorm[i - 1]).normalized()
        nn = V(t.y, -t.x)
        if nn.dot(p) < 0:
            nn = -nn
        for a, h in pr:
            q = p + nn * h
            v = V(x0 + a + scheef[0] * q.x + scheef[1] * q.y, q.x, q.y)
            verts.append(v + (ruw(v, amp, 75.0) if h > 0 else V(0, 0, 0)))
    for i in range(m):
        j = (i + 1) % m
        for q in range(k):
            l = (q + 1) % k
            faces.append((i * k + q, i * k + l, j * k + l, j * k + q))
    return _ob(name, verts, faces, mat, True, 45)


def _vul(rand_, gaten, stap=None):
    """Driehoeken van een 2D-omtrek met gaten; stap: binnenpunten op een raster, zodat de plaat kan buigen."""
    pts, randen = [], []
    lussen = [rand_] + list(gaten)
    for lus in lussen:
        s = len(pts)
        pts += [V(p[0], p[1]) for p in lus]
        randen += [(s + i, s + (i + 1) % len(lus)) for i in range(len(lus))]

    def binnen(p, lus):
        c = False
        for i in range(len(lus)):
            (x0, y0), (x1, y1) = lus[i][:2], lus[i - 1][:2]
            if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
                c = not c
        return c

    def erin(p):
        return binnen(p, rand_) and not any(binnen(p, g) for g in gaten)
    if stap:
        xs, ys = [p[0] for p in rand_], [p[1] for p in rand_]
        y = min(ys) + stap * 0.5
        rij = 0
        while y < max(ys):
            x = min(xs) + stap * (0.25 + 0.5 * (rij % 2))
            while x < max(xs):
                if erin((x, y)) and min((V(x, y) - q).length for q in pts[:sum(len(l) for l in lussen)]) > stap * 0.45:
                    pts.append(V(x, y))
                x += stap
            y += stap * 0.87
            rij += 1
    vo, _, fo, *_ = delaunay_2d_cdt(pts, randen, [], 1, 1e-9)
    tri = [f for f in fo if erin(sum((vo[i] for i in f), V(0.0, 0.0)) / len(f))]
    return vo, tri


def _dik(name, vo, tri, boven, onder, mat, bevel):
    n = len(vo)
    verts = [boven(p) for p in vo] + [onder(p) for p in vo]
    faces = [tuple(t) for t in tri] + [tuple(n + i for i in reversed(t)) for t in tri]
    tel = {}
    for t in tri:
        for a, b in zip(t, list(t[1:]) + [t[0]]):
            tel[(a, b)] = tel.get((a, b), 0) + 1
    for (a, b) in tel:
        if (b, a) not in tel:
            faces.append((b, a, n + a, n + b))
    ob = _ob(name, verts, faces, mat, True, 40)
    if bevel:
        rand(ob, bevel)
    return ob


def plaat(name, vorm, gaten, op, u, v, dik, mat, bevel=0.0009, amp=0.0003):
    """Vlakke plaat: vorm en gaten in 2D, op = nulpunt van het vlak, u en v de richtingen; de dikte gaat langs u x v."""
    op, u, v = V(op), V(u).normalized(), V(v).normalized()
    n = u.cross(v)
    vo, tri = _vul(vorm, gaten)

    def zet(h):
        def f(p):
            q = op + u * p.x + v * p.y + n * h
            return q + ruw(q, amp)
        return f
    return _dik(name, vo, tri, zet(dik), zet(0.0), mat, bevel)


def schaal(name, vorm, gaten, f, dik, mat, stap, bevel=0.0009, amp=0.0004):
    """Gebogen plaat: f(u, v) geeft (punt, normaal). De dikte gaat langs de normaal naar buiten."""
    vo, tri = _vul(vorm, gaten, stap)

    def zet(h):
        def g(p):
            q, n = f(p.x, p.y)
            q = q + n * h
            return q + ruw(q, amp)
        return g
    return _dik(name, vo, tri, zet(dik), zet(0.0), mat, bevel)


def rondje(x, y, r, n=20, ry=None):
    return [(x + math.cos(math.tau * i / n) * r, y + math.sin(math.tau * i / n) * (ry or r)) for i in range(n)]


def rechthoek(x0, y0, x1, y1, r=0.0, n=4):
    if r <= 0:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    uit = []
    for cx, cy, h0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            h = math.radians(h0 + 90 * i / n)
            uit.append((cx + math.cos(h) * r, cy + math.sin(h) * r))
    return uit


def bout(name, p, n, r=0.0035, mat="roest_zwaar", soort="zes", ring=True, h=None):
    """Kop op het vlak in p met normaal n. soort: zes, bol, plat (gleuf)."""
    n = (V(n).normalized() + ruw(V(p) * 7, 0.09, 40)).normalized()
    p = V(p) - n * 0.0010
    h = h or r * 0.75
    st = []
    b = 0.0010
    if ring:
        st.append(draai(name + "_r", [(0, 0), (0, r * 1.45), (b + 0.0006, r * 1.45), (b + 0.0010, r * 1.3), (b + 0.0010, 0)], p, n, mat, 18))
        b += 0.0008
    if soort == "zes":
        k = draai(name + "_k", [(b, 0), (b, r), (b + h * 0.8, r), (b + h, r * 0.82), (b + h, 0)], p, n, mat, 6)
        k.data.polygons.foreach_set("use_smooth", [False] * len(k.data.polygons))
    elif soort == "bol":
        k = draai(name + "_k", [(0, 0), (0, r)] + [(b + h * math.sin(a), r * math.cos(a)) for a in (0, 0.4, 0.8, 1.15)] + [(b + h, 0)], p, n, mat, 16)
    else:
        k = draai(name + "_k", [(0, 0), (0, r), (b + h * 0.6, r), (b + h * 0.8, r * 0.85), (b + h * 0.8, r * 0.35), (b + h * 0.35, r * 0.3), (b + h * 0.35, 0)], p, n, mat, 18)
    return voeg([k] + st, name)


def veer(name, a, b, r, draad, n, mat, seg=8):
    """Een schroefveer van a naar b."""
    a, b = V(a), V(b)
    t = (b - a)
    u, w = loodrecht(t)
    m = n * 14
    pts = [a + t * (i / m) + (u * math.cos(math.tau * i / 14) + w * math.sin(math.tau * i / 14)) * r for i in range(m + 1)]
    return buis(name, pts, draad, mat, seg, 0, stap=0.01)


def voeg(obs, name):
    obs = [o for o in obs if o]
    if len(obs) == 1 and not obs[0].modifiers:
        obs[0].name = name
        return obs[0]
    return kit.join(obs, name)


class Bak:
    """Verzamelt stukken per objectnaam; `klaar` voegt samen, hangt aan het bot en legt in de verzameling van het deel."""

    def __init__(self, ctx, voorvoegsel=""):
        self.ctx, self.v, self.d = ctx, voorvoegsel, {}

    def bij(self, naam, bot, *obs):
        self.d.setdefault((naam, bot), []).extend(o for o in obs if o)

    def klaar(self):
        col = self.ctx.col()
        uit = []
        for (naam, bot), obs in self.d.items():
            ob = voeg(obs, self.v + naam)
            ob.name = self.v + naam
            for c in list(ob.users_collection):
                c.objects.unlink(ob)
            col.objects.link(ob)
            ob["bones" if "," in bot else "bone"] = bot
            uit.append(ob)
        kit.adopt(uit)
        return uit
