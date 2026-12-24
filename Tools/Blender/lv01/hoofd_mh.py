"""Legt het MetaHuman-hoofd (uit "From Custom Mesh") weer op het Tripo-hoofd v1, zonder zijn topologie aan te raken.

MetaHuman nam de grote vorm goed over, maar maakte het rechteroor te klein en gooide rimpels, plooien en pezen weg. Dit script
verplaatst alleen bestaande punten (zelfde aantal, volgorde, vlakken en UV's: de rig hangt aan de puntvolgorde) en bakt daarna
wat het net van 24.049 punten niet kan dragen in een normal map, een hoogtekaart en een kleurkaart.

Gebruik (Python met bpy, of Blender met --background --python):
    python hoofd_mh.py <map met de invoer> <werkmap> <uitvoermap> <map met de kale portretten> [stap ...]
Stappen: oor passing bak beelden, of alles (ook zonder stap). Elke stap leest de tussenstand van de vorige uit de werkmap.
Omgeving: BAK_MAAT (standaard 4096) voor een snelle proefbak.

Rekenruimte: meter, z omhoog, hij kijkt naar -Y, zijn linkerkant op +x. Net als in de invoer.
"""

import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoofd_tripo as ht  # noqa: E402  (camera's, licht en netgereedschap; wordt niet aangepast)

MM = 1000.0
PLOOIDIEPTE = 0.33  # wat er van de diepte van de plooi achter het oor overblijft
DELEN = ("MH_oogbol_l", "MH_oogbol_r", "MH_tanden", "MH_oogschil", "MH_wimpers", "MH_oogrand", "MH_traanheuvel", "MH_speeksel")

# ---------------------------------------------------------------------------------------------------------------------
# Lezen en schrijven


def lees_obj(pad):
    """Punten en UV's in de volgorde van het bestand, en per object de driehoeken (puntnummers, UV-nummers)."""
    v, vt, delen, nu = [], [], {}, None
    with open(pad) as b:
        for regel in b:
            t = regel.split()
            if not t:
                continue
            if t[0] == "v":
                v.append([float(x) for x in t[1:4]])
            elif t[0] == "vt":
                vt.append([float(x) for x in t[1:3]])
            elif t[0] == "o":
                nu = delen.setdefault(t[1], ([], []))
            elif t[0] == "f":
                h = [x.split("/") for x in t[1:]]
                nu[0].append([int(x[0]) - 1 for x in h])
                nu[1].append([int(x[1]) - 1 for x in h])
    return np.array(v), np.array(vt), {k: (np.array(a), np.array(b)) for k, (a, b) in delen.items()}


def schrijf_obj(bron, doel, p):
    """Schrijft de bron opnieuw en vervangt alleen de getallen op de v-regels."""
    i = 0
    with open(bron, newline="") as b, open(doel, "w", newline="") as d:
        for regel in b:
            if regel.startswith("v "):
                regel = "v %.6f %.6f %.6f" % tuple(p[i]) + regel[len(regel.rstrip()):]
                i += 1
            d.write(regel)
    assert i == len(p)


def huid(inv):
    v, vt, d = lees_obj(os.path.join(inv, "MHC_tripo_v1_huid.obj"))
    f, ft = d["MH_huid"]
    return v, vt, f, ft


def laad_v1_laag(inv):
    """v1 met 345.000 driehoeken uit de fbx, in meter."""
    ht.leeg()
    bpy.ops.import_scene.fbx(filepath=os.path.join(os.path.abspath(inv), "hoofd_tripo_mh.fbx"))
    o = next(o for o in bpy.data.objects if o.type == "MESH")
    p = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", p)
    m = np.array(o.matrix_world)
    p = p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    o.data.calc_loop_triangles()
    f = np.empty(len(o.data.loop_triangles) * 3, np.int32)
    o.data.loop_triangles.foreach_get("vertices", f)
    return p, f.reshape(-1, 3)


# ---------------------------------------------------------------------------------------------------------------------
# Netgereedschap


class Net:
    """Burenlijst van een driehoeksnet, met gladstrijken van een veld."""

    def __init__(self, f, n):
        self.f, self.n = f, n
        self.e, self.gebruik = ht.randen(f, n)
        self.graad = np.bincount(self.e.ravel(), minlength=n).astype(float)

    def gemiddelde(self, x):
        x = np.asarray(x, float)
        uit = np.zeros_like(x)
        a, b = self.e.T
        for k in np.ndindex(x.shape[1:]):
            s = (slice(None),) + k
            uit[s] = np.bincount(a, x[b][s], self.n) + np.bincount(b, x[a][s], self.n)
        return uit / self.graad.reshape((-1,) + (1,) * (x.ndim - 1))

    def strijk(self, x, keer, kracht=0.5):
        for _ in range(keer):
            x = x + kracht * (self.gemiddelde(x) - x)
        return x

    def afstand(self, p, bron, grens):
        """Afstand over de randen van het net tot de bronpunten (masker), tot aan de grens."""
        d = np.where(bron, 0.0, np.inf)
        a, b = self.e.T
        w = np.linalg.norm(p[a] - p[b], axis=1)
        while True:
            oud = d.copy()
            np.minimum.at(d, b, oud[a] + w)
            np.minimum.at(d, a, oud[b] + w)
            d[d > grens] = np.inf
            d[bron] = 0
            if np.array_equal(d, oud):
                return d

    def groei(self, m, keer):
        for _ in range(keer):
            m = m.copy()
            r = m[self.e[:, 0]] | m[self.e[:, 1]]
            m[self.e[r].ravel()] = True
        return m


def spiegelbeeld(vt, f, ft, n):
    """Per punt het punt aan de andere kant van het gezicht. Het net en de UV's van MetaHuman zijn spiegelgelijk om u = 0,5."""
    s, mid = np.full(n, -1), vt[ft].mean(1)
    kd = KDTree(len(ft))
    for i, m in enumerate(mid):
        kd.insert((m[0], m[1], 0), i)
    kd.balance()
    for i in range(len(ft)):
        _, j, d = kd.find((1 - mid[i][0], mid[i][1], 0))
        assert d < 1e-4, "het net is niet spiegelgelijk"
        a, b = vt[ft[i]], vt[ft[j]]
        for k in range(3):
            s[f[i][k]] = f[j][np.abs(b - [1 - a[k][0], a[k][1]]).sum(1).argmin()]
    assert (s >= 0).all() and (s[s] == np.arange(n)).all()
    return s


class Vlak:
    """Een oppervlak om op te zoeken: het dichtste punt met een normaal die dezelfde kant op wijst."""

    def __init__(self, p, f):
        self.p, self.f = p, f
        self.n = ht.normalen(p, f)
        a, b, c = (p[f[:, i]] for i in range(3))
        q = np.cross(b - a, c - a)
        self.vn = q / np.maximum(np.linalg.norm(q, axis=1), 1e-20)[:, None]
        self.boom = BVHTree.FromPolygons(p.tolist(), f.tolist())

    def dichtste(self, q, n=None, straal=0.01, minste=0.4):
        """Dichtste punt, vlaknummer en afstand. Met `n` telt alleen een vlak dat dezelfde kant op kijkt."""
        punt, vlak, d = np.full((len(q), 3), np.nan), np.full(len(q), -1), np.full(len(q), np.inf)
        for i, x in enumerate(q):
            x = Vector(x)
            r = self.boom.find_nearest(x, straal)
            if r[0] is None:
                continue
            if n is not None and self.vn[r[2]] @ n[i] < minste:
                goed = [t for t in self.boom.find_nearest_range(x, min(straal, r[3] * 2.5 + 0.0015)) if self.vn[t[2]] @ n[i] >= minste]
                if not goed:
                    continue
                r = min(goed, key=lambda t: t[3])
            punt[i], vlak[i], d[i] = r[0], r[2], r[3]
        return punt, vlak, d

    def langs(self, q, n, ver):
        """Afstand met teken langs de normaal naar het eerste vlak dat dezelfde kant op kijkt; de kortste van buiten en binnen."""
        uit = np.full(len(q), np.nan)
        for i, x in enumerate(q):
            x, r = Vector(x), Vector(n[i])
            beste = None
            for teken in (1, -1):
                start, rest = 0.0, ver
                for _ in range(4):
                    t = self.boom.ray_cast(x + r * (teken * start), r * teken, rest)
                    if t[0] is None:
                        break
                    if self.vn[t[2]] @ n[i] > 0.25:
                        s = teken * (start + t[3])
                        if beste is None or abs(s) < abs(beste):
                            beste = s
                        break
                    start += t[3] + 1e-5
                    rest = ver - start
                    if rest <= 0:
                        break
            if beste is not None:
                uit[i] = beste
        return uit


def monsters(f, kies, per):
    """Vaste punten op de gekozen driehoeken: driehoeknummers en gewichten van de drie hoeken."""
    b = {1: [(1 / 3,) * 3], 3: [(2 / 3, 1 / 6, 1 / 6), (1 / 6, 2 / 3, 1 / 6), (1 / 6, 1 / 6, 2 / 3)]}.get(per)
    if b is None:
        k = int(round(math.sqrt(per)))
        b = []
        for i in range(k):
            for j in range(k - i):
                b.append(((i + 1 / 3) / k, (j + 1 / 3) / k))
                if i + j < k - 1:
                    b.append(((i + 2 / 3) / k, (j + 2 / 3) / k))
        b = [(x, y, 1 - x - y) for x, y in b]
    t = np.flatnonzero(kies)
    return np.repeat(t, len(b)), np.tile(np.array(b), (len(t), 1))


def los_op(net, x0, d, vrij, tri, bary, doel, richting, gewicht, stijf, glij=0.05, trek=0.0, keer=150):
    """Zoekt een verplaatsing d van x0 waarbij punten op het net naar hun doel gaan en d zelf glad blijft.

    De fout langs `richting` telt vol, de fout langs het oppervlak voor `glij`. `stijf` (per punt) weegt de gladheid.
    Kleinste kwadraten met geconjugeerde gradiënten; punten die niet vrij zijn, houden hun d."""
    h, n = net.f[tri], net.n
    m = vrij[:, None].astype(float)
    stijf = np.broadcast_to(np.asarray(stijf, float), (n,))[:, None]

    def terug(g):
        return np.stack([np.bincount(h.ravel(), (g[:, k:k + 1] * bary).ravel(), n) for k in range(3)], 1)

    def meng(r):
        return gewicht[:, None] * (richting * (r * richting).sum(1)[:, None] * (1 - glij) + glij * r)

    def maal(y):
        a = terug(meng((y[h] * bary[..., None]).sum(1)))
        q = stijf * (net.gemiddelde(y) - y)
        q0 = q / net.graad[:, None]
        adj = np.zeros_like(y)
        for k in range(3):
            adj[:, k] = np.bincount(net.e[:, 0], q0[net.e[:, 1], k], n) + np.bincount(net.e[:, 1], q0[net.e[:, 0], k], n)
        return a + adj - q + trek * y

    rest = (terug(meng(doel - (x0[h] * bary[..., None]).sum(1))) - maal(d)) * m
    y, z = d.copy(), rest.copy()
    rr = (rest ** 2).sum()
    begin = rr
    for _ in range(keer):
        if rr <= begin * 1e-9 or rr == 0:
            break
        az = maal(z) * m
        a = rr / (z * az).sum()
        y, rest = y + a * z, rest - a * az
        nieuw = (rest ** 2).sum()
        z, rr = rest + z * nieuw / rr, nieuw
    return y


# ---------------------------------------------------------------------------------------------------------------------
# Zones van het net, in de UV-ruimte van MetaHuman (spiegelgelijk, dus links en rechts met dezelfde maten)


def uv_punt(vt, f, ft, n):
    u = np.zeros((n, 2))
    u[f.ravel()] = vt[ft.ravel()]
    return u


def openheid(p, f, richtingen=48):
    """Deel van de buitenlucht dat elk punt ziet: laag in de mondzak, de oogkas, de neusgaten en de plooi achter het oor."""
    n, boom = ht.normalen(p, f), BVHTree.FromPolygons(p.tolist(), f.tolist())
    r = np.random.default_rng(1).normal(size=(richtingen, 3))
    r /= np.linalg.norm(r, axis=1)[:, None]
    uit = np.zeros(len(p))
    for i in range(len(p)):
        c = r @ n[i]
        start, k = Vector(p[i] + n[i] * 3e-4), np.flatnonzero(c > 0.1)
        uit[i] = sum(c[j] for j in k if boom.ray_cast(start, Vector(r[j]), 0.4)[0] is None) / c[k].sum()
    return uit


def oorstraal(uv):
    """0 in het midden van het oor, 1 op de rand van het ovaal (UV-ruimte), voor zijn rechter- en linkeroor."""
    return tuple(np.sqrt(((u - 0.135) / 0.049) ** 2 + ((uv[:, 1] - 0.537) / 0.116) ** 2) for u in (uv[:, 0], 1 - uv[:, 0]))


def oormasker(uv):
    """Oorschelp, met de achterkant en de plooi erachter: een ovaal in de UV-ruimte. Geeft (zijn rechteroor, zijn linkeroor)."""
    def ovaal(u):
        x, y = (u - 0.135) / 0.049, (uv[:, 1] - 0.537) / 0.116
        c, s = math.cos(0.12), math.sin(0.12)
        x, y = x * c - y * s * 1.0, y * c + x * s * 0.4
        return x ** 2 + y ** 2 < 1
    return ovaal(uv[:, 0]), ovaal(1 - uv[:, 0])


# ---------------------------------------------------------------------------------------------------------------------
# Stap oor


def _affien(bron, doel, w):
    a = np.c_[bron, np.ones(len(bron))]
    return np.linalg.lstsq(a * w[:, None], doel * w[:, None], rcond=None)[0]


def _oor_op_v1(net, x, zone, v1, v1_oor, plooi):
    """Legt het oor soepel op dat van v1, in ronden met steeds minder stijfheid.

    De diepe plooi achter het oor heeft v1 niet (daar is de ruimte dicht): `plooi` zoekt dus geen doel en beweegt mee."""
    n = len(x)
    alle = zone[net.f].all(1) & ~plooi[net.f].any(1)
    tri, bary = monsters(net.f, alle, 3)
    d = np.zeros_like(x)
    for stijf, straal in ((30, 0.012), (10, 0.008), (5, 0.006), (3, 0.005), (2, 0.004), (1.5, 0.003)):
        for _ in range(3):
            y = x + d
            nn = ht.normalen(y, net.f)
            q, qn = (y[net.f[tri]] * bary[..., None]).sum(1), (nn[net.f[tri]] * bary[..., None]).sum(1)
            qn /= np.linalg.norm(qn, axis=1)[:, None]
            p, vl, _ = v1.dichtste(q, qn, straal)
            g = vl >= 0
            # en andersom: elk stuk van het oor van v1 trekt aan het dichtste stuk van dit net
            hier = BVHTree.FromPolygons(y.tolist(), net.f[alle].tolist())
            nr = np.flatnonzero(alle)
            t2, b2, p2 = [], [], []
            fn = np.cross(y[net.f[:, 1]] - y[net.f[:, 0]], y[net.f[:, 2]] - y[net.f[:, 0]])
            fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-20)[:, None]
            for i in v1_oor:
                r = hier.find_nearest(Vector(v1.p[i]), straal)
                if r[0] is None or fn[nr[r[2]]] @ v1.n[i] < 0.4:
                    continue
                t = nr[r[2]]
                a, b, c = y[net.f[t]]
                m = np.linalg.lstsq((np.stack([a, b, c], 1) * 1e3).tolist() + [[1e2] * 3], np.r_[np.array(r[0]) * 1e3, 1e2], rcond=None)[0]
                t2.append(t), b2.append(m), p2.append(v1.p[i])
            tt = np.r_[tri[g], np.array(t2, int)]
            bb = np.r_[bary[g], np.array(b2).reshape(-1, 3)]
            pp = np.r_[p[g], np.array(p2).reshape(-1, 3)]
            ri = v1.vn[vl[g]]
            ri = np.r_[ri, (nn[net.f[np.array(t2, int)]] * np.array(b2).reshape(-1, 3)[..., None]).sum(1)]
            ri /= np.linalg.norm(ri, axis=1)[:, None]
            w = np.r_[np.ones(g.sum()), np.full(len(t2), 0.5 * g.sum() / max(len(t2), 1))]
            d = los_op(net, x, d, zone, tt, bb, pp, ri, w, np.where(plooi, max(stijf, 5), stijf), glij=0.15 if stijf > 1 else 0.05, trek=1e-4)
        print("   stijf %4.1f: %4.0f%% gevonden, afstand mediaan %.2f mm" % (stijf, 100 * g.mean(), MM * np.median(np.linalg.norm(p - q, axis=1)[g])), flush=True)
    assert n == len(d)
    return x + d


def ontkreuk(net, x, v1, zone, plooi, keer=25):
    """Haalt kreuken weg waar het net van MetaHuman dieper vouwt dan v1: daar de punten gelijk verdelen en ze terug op v1 leggen."""
    alle = np.flatnonzero(zone[net.f].any(1) & ~plooi[net.f].any(1))
    for ronde in range(keer):
        nf, _ = vlaknormaal(x, net.f)
        mid = x[net.f[alle]].mean(1)
        _, vl, _ = v1.dichtste(mid, None, 0.01)
        scheef = (nf[alle] * v1.vn[vl]).sum(1) < 0.35
        # een vouw is ook een rand waar twee buurvlakken bijna op elkaar liggen
        m = np.zeros(net.n, bool)
        m[net.f[alle[scheef]].ravel()] = True
        if ronde == 0:
            print("   kreuken: %d vlakken staan scheef op v1" % scheef.sum(), flush=True)
        if not scheef.any():
            break
        m = net.groei(m, 2) & zone & ~plooi
        for _ in range(4):
            x = np.where(m[:, None], 0.4 * x + 0.6 * net.gemiddelde(x), x)
        k = np.flatnonzero(m)
        p, vl, _ = v1.dichtste(x[k], None, 0.01)
        g = vl >= 0
        x = x.copy()
        x[k[g]] = p[g]
    print("   na ronde %d: %d" % (ronde + 1, scheef.sum()), flush=True)
    return x


def v1_oorpunten(v1, kant, vak, hoeveel=6000):
    """Punten van v1 die tot het oor horen: binnen het vak, en verder naar buiten dan de schedel eronder."""
    p = v1.p * [kant, 1, 1]
    m = np.flatnonzero((p > vak[0]).all(1) & (p < vak[1]).all(1))
    return m[np.random.default_rng(3).permutation(len(m))[:hoeveel]]


def oor(inv, werk):
    v, vt, f, ft = huid(inv)
    net, uv = Net(f, len(v)), uv_punt(vt, f, ft, len(v))
    s = spiegelbeeld(vt, f, ft, len(v))
    v1 = Vlak(*laad_v1_laag(inv))
    r, l = oormasker(uv)
    x = v.copy()
    lucht, straal = openheid(v, f), oorstraal(uv)
    plooi_l = (straal[1] > 0.72) & (straal[1] < 1.3) & (lucht < 0.4) & (1 - uv[:, 1] < 0.52)  # achter de lel heeft v1 de plooi wel
    for naam, zone in (("links", l), ("rechts", r)):
        print("  oor", naam, zone.sum(), "punten", flush=True)
        ruim = net.groei(zone, 5)
        y = v.copy()
        if naam == "rechts":
            # start: het goede linkeroor, gespiegeld en met een affiene passing op het rechteroor van v1
            start = v[s] * [-1, 1, 1]
            m = net.groei(zone, 2)
            nn0 = ht.normalen(start, f)
            t = np.eye(4)[:, :3]
            for i in range(60):
                q = np.c_[start, np.ones(len(v))] @ t
                nn = nn0 @ np.linalg.pinv(t[:3]).T
                nn /= np.linalg.norm(nn, axis=1)[:, None]
                k = np.flatnonzero(m)
                p, vl, d = v1.dichtste(q[k], nn[k], 0.02 if i < 20 else 0.008)
                g = vl >= 0
                t = _affien(start[k[g]], p[g], 1 / (0.002 + d[g]))
            print("   affien: schaal", np.linalg.svd(t[:3])[1].round(3), "mediaan %.2f mm" % (MM * np.median(d[g])))
            y[ruim] = (np.c_[start, np.ones(len(v))] @ t)[ruim]
        kern = y[zone] * [(-1 if naam == "rechts" else 1), 1, 1]
        pt = v1_oorpunten(v1, -1 if naam == "rechts" else 1, (kern.min(0) - 0.002, kern.max(0) + 0.002))
        z = _oor_op_v1(net, y, ruim, v1, pt, plooi_l if naam == "links" else plooi_l[s])
        z = ontkreuk(net, z, v1, ruim, plooi_l if naam == "links" else plooi_l[s])
        # de plooi achter het oor is bij MetaHuman 8 mm diep en prikt door de voorkant: tot een derde ondieper, als een vlies over de opening
        pl = net.groei(plooi_l if naam == "links" else plooi_l[s], 1) & ruim
        vlies = z.copy()
        for _ in range(800):
            vlies = np.where(pl[:, None], net.gemiddelde(vlies), vlies)
        z = z + (1 - PLOOIDIEPTE) * (vlies - z)
        # zachte overgang: buiten het oor loopt de verplaatsing over een kraag uit tot nul
        kern = net.groei(zone, 1)
        kraag = (net.afstand(v, kern, 0.035) < 0.03) & ~kern
        h = np.where(kern[:, None], z - v, 0)
        for _ in range(600):
            h = np.where(kraag[:, None], net.gemiddelde(h), h)
        x += h
    np.savez(os.path.join(werk, "oor.npz"), v=x)
    print("  verplaatst: %d punten, grootste %.1f mm" % ((np.abs(x - v).max(1) > 1e-6).sum(), MM * np.linalg.norm(x - v, axis=1).max()))


# ---------------------------------------------------------------------------------------------------------------------
# Stap passing

ZONES = ("oor rechts", "oor links", "oogleden", "neus", "lippen", "wallen", "wenkbrauwboog", "voorhoofd", "kin", "wangen", "kaaklijn", "hals", "schedel")


def zones(uv):
    """Zone per UV-punt (nummer in ZONES), met vaste vakken in de UV-ruimte; x is de afstand tot het midden, y loopt omlaag."""
    x, y = np.abs(uv[:, 0] - 0.5), 1 - uv[:, 1]
    r, l = oormasker(uv)
    tests = [r, l,
             (((x - 0.125) / 0.085) ** 2 + ((y - 0.374) / 0.033) ** 2 < 1),
             (y > 0.32) & (y < 0.525) & (x < 0.03 + 0.065 * np.clip((y - 0.32) / 0.13, 0, 1)),
             (x < 0.088) & (y > 0.558) & (y < 0.618),
             (x > 0.045) & (x < 0.215) & (y > 0.38) & (y < 0.45),
             (x < 0.215) & (y > 0.29) & (y < 0.38),
             (x < 0.255) & (y > 0.15) & (y <= 0.29),
             (x < 0.1) & (y >= 0.618) & (y < 0.70),
             (x < 0.33) & (y > 0.38) & (y < 0.645),
             (x < 0.33) & (y >= 0.6) & (y < 0.735),
             (y >= 0.60)]
    return np.select(tests, range(len(tests)), len(tests))


def verboden(inv, net, v, uv, lucht):
    """Punten op de lidranden, de liplijn, de mondhoeken en de neusgaten, met alles wat erachter ligt. Die blijven staan."""
    w, _, d = lees_obj(os.path.join(inv, "MHC_tripo_v1_hoofd.obj"))
    x, y = np.abs(uv[:, 0] - 0.5), 1 - uv[:, 1]
    rand = BVHTree.FromPolygons(w.tolist(), d["MH_oogrand"][0].tolist())
    bij = np.array([rand.find_nearest(Vector(p), 0.0012)[0] is not None for p in v])
    lid = (bij & (np.abs(y - 0.38) < 0.03)) | ((np.abs(y - 0.3805) < 0.004) & (x > 0.068) & (x < 0.17)) | ((x > 0.45) & (y > 0.075) & (y < 0.135))
    mond = ((x > 0.385) & (y < 0.0725)) | ((x < 0.09) & (np.abs(y - 0.586) < 0.03) & (lucht < 0.15)) | ((np.abs(y - 0.586) < 0.003) & (x < 0.085))
    neus = (np.hypot((x - 0.041) / 0.02, (y - 0.501) / 0.018) < 1) & (lucht < 0.3)
    return {"lidrand": lid, "liplijn": mond, "neusgat": neus}


def verplaatsing_grens(net, v, uv, dicht, rand_af):
    """Grootste verplaatsing per punt, in meter."""
    z = zones(uv)
    g = np.full(len(v), 0.003)
    g[z == ZONES.index("wangen")] = 0.005  # de plooien naast de mond zijn bij MetaHuman tot 5 mm opgevuld
    g[z == ZONES.index("hals")] = 0.010
    g[z == ZONES.index("kaaklijn")] = 0.005
    g = net.strijk(g, 20)
    # de open rand onderaan moet op de romp van MetaHuman blijven passen
    return g * ht._zacht((dicht - 0.002) / 0.004) * ht._zacht((rand_af - 0.003) / 0.045)


def passing(inv, werk):
    v, vt, f, ft = huid(inv)
    n = len(v)
    net, uv = Net(f, n), uv_punt(vt, f, ft, n)
    x0 = np.load(os.path.join(werk, "oor.npz"))["v"]
    v1 = Vlak(*laad_v1_laag(inv))
    # MetaHuman zelf heeft een scherpe vouw bij het borstbeen, die v1 niet heeft: eerst de punten daar gelijk verdelen
    nf, _ = vlaknormaal(x0, f)
    buur = buurvlakken(f, n)
    scherp = ((nf[buur[:, 0]] * nf[buur[:, 1]]).sum(1) < 0.5) & (uv[f[buur[:, 0]]].mean(1)[:, 1] < 0.1)
    vouw = np.zeros(n, bool)
    vouw[f[buur[scherp]].ravel()] = True
    vouw = net.groei(vouw, 2)
    vouw[net.e[net.gebruik == 1].ravel()] = False
    for _ in range(60):
        x0 = np.where(vouw[:, None], net.gemiddelde(x0), x0)
    print("  vouw bij het borstbeen: %d punten gladgelegd" % vouw.sum(), flush=True)
    lucht = openheid(v, f)
    vb = verboden(inv, net, v, uv, lucht)
    dicht = net.afstand(v, vb["lidrand"] | vb["liplijn"] | vb["neusgat"], 0.012)
    open_rand = np.zeros(n, bool)
    open_rand[net.e[net.gebruik == 1].ravel()] = True
    grens = verplaatsing_grens(net, v, uv, np.minimum(dicht, 1), np.minimum(net.afstand(v, open_rand, 0.06), 1))
    r, l = oormasker(uv)
    vrij = (grens > 1e-5) & ~r & ~l
    kan = vrij | r | l
    # grote driehoeken krijgen meer meetpunten, zodat een plooi tussen twee punten ook meetelt en het net niet op toeval valt
    k = np.linalg.norm(x0[net.e[:, 0]] - x0[net.e[:, 1]], axis=1)
    zijde = np.zeros(n)
    np.maximum.at(zijde, net.e.ravel(), np.repeat(k, 2))
    zijde = zijde[f].mean(1)
    actief = kan[f].any(1) & vrij[f].any(1)
    stukken = [monsters(f, actief & (zijde >= a) & (zijde < b), per) for a, b, per in ((0, 0.002, 3), (0.002, 0.005, 9), (0.005, 1, 25))]
    tri, bary = np.concatenate([s[0] for s in stukken]), np.concatenate([s[1] for s in stukken])
    gewicht0 = 1 / np.bincount(tri, minlength=len(f))[tri]
    print("  %d vrije punten, %d meetpunten" % (vrij.sum(), len(tri)), flush=True)
    # de lijnen van voorhoofd en slapen zijn smaller dan twee punten van het net: daar maakt een slappe passing vlekken, dus liever de kaarten.
    # Onder de sleutelbeenderen is het net grof en springt v1 scherp in: daar klapten vlakken om
    zv = zones(uv)
    taai = np.exp(net.strijk(np.log(np.where(zv == ZONES.index("voorhoofd"), 12.0, np.where((zv == ZONES.index("schedel")) | (uv[:, 1] < 0.09), 6.0, 1.0))), 6))
    d = np.zeros_like(v)
    for ronde, stijf in enumerate((3, 1.5, 1, 0.7, 0.5, 0.5)):
        x = x0 + d
        nn = ht.normalen(x, f)
        q, qn = (x[f[tri]] * bary[..., None]).sum(1), (nn[f[tri]] * bary[..., None]).sum(1)
        qn /= np.linalg.norm(qn, axis=1)[:, None]
        mg = (grens[f[tri]] * bary).sum(1)
        s = v1.langs(q, qn, 0.012)
        # sla over wat te ver ligt, of waar de buren het oneens zijn (een andere plooi geraakt)
        goed = np.isfinite(s) & (np.abs(s) < np.maximum(mg * 1.5, 0.002))
        print("   ronde %d: %4.1f%% raak, mediaan %.2f, 95%% %.2f mm" % (ronde, 100 * goed.mean(), *(MM * np.percentile(np.abs(s[goed]), [50, 95]))), flush=True)
        doel = q + qn * np.where(goed, s, 0)[:, None]
        nieuw = los_op(net, x0, d, vrij, tri, bary, doel, qn, gewicht0 * goed, stijf * taai, glij=0.03, trek=0.01, keer=200)
        lengte = np.linalg.norm(nieuw, axis=1)
        # nooit verder dan de grens van het punt, met een zachte knik ervoor
        g = np.maximum(grens, 1e-9)
        kort = np.where(lengte > 0.6 * g, (0.6 + 0.4 * np.tanh((lengte / g - 0.6) / 0.4)) * g / np.maximum(lengte, 1e-12), 1)
        d = np.where(vrij[:, None], nieuw * kort[:, None], 0)
        d, over = ontvouw(net, x0, d, vrij)
        print("            omgeklapt na herstel: %d" % over, flush=True)
    x = x0 + d
    np.savez(os.path.join(werk, "passing.npz"), v=x, lucht=lucht, dicht=dicht, grens=grens, **vb)
    print("  verplaatst: %d punten, grootste %.1f mm" % ((np.linalg.norm(x - x0, axis=1) > 1e-5).sum(), MM * np.linalg.norm(d, axis=1).max()))
    return v, x


def vlaknormaal(p, f):
    q = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    a = np.linalg.norm(q, axis=1)
    return q / np.maximum(a, 1e-20)[:, None], a / 2


def ontvouw(net, x0, d, vrij, keer=40):
    """Strijkt de verplaatsing glad rond vlakken die meer dan 75 graden draaiden of een scherpe vouw met een buurvlak maken."""
    n0, a0 = vlaknormaal(x0, net.f)
    for ronde in range(keer):
        n1, a1 = vlaknormaal(x0 + d, net.f)
        fout = ((n0 * n1).sum(1) < 0.25) | (a1 < 0.15 * a0)
        fout &= vrij[net.f].any(1)
        if not fout.any():
            return d, 0
        m = np.zeros(net.n, bool)
        m[net.f[fout].ravel()] = True
        m = net.groei(m, 1 + ronde // 10) & vrij
        d = np.where(m[:, None], 0.5 * d + 0.5 * net.gemiddelde(d), d)
    return d, int(fout.sum())


# ---------------------------------------------------------------------------------------------------------------------
# Meten


def doorsnijdingen(p, f):
    """Paren vlakken die elkaar snijden zonder een punt te delen."""
    boom = BVHTree.FromPolygons(p.tolist(), f.tolist())
    paar = np.array([(a, b) for a, b in boom.overlap(boom) if a < b])
    if not len(paar):
        return np.zeros((0, 2), int)
    deelt = (f[paar[:, 0]][:, :, None] == f[paar[:, 1]][:, None, :]).any((1, 2))
    return paar[~deelt]


def buurvlakken(f, n):
    """Paren vlakken met een gedeelde rand."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    s = e.min(1).astype(np.int64) * n + e.max(1)
    o = np.argsort(s, kind="stable")
    g = s[o][1:] == s[o][:-1]
    return np.stack([o[:-1][g], o[1:][g]], 1) % len(f)


def zone_van_vlak(uv, f):
    return zones(uv[f].mean(1))


def meet_afstand(v, uv, f, v1, hoeveel=60000):
    """Vaste punten op v1 met hun zone; de zone komt van het dichtste vlak van het onaangeraakte MetaHuman-hoofd."""
    r = np.random.default_rng(7)
    q, a = vlaknormaal(v1.p, v1.f)
    t = r.choice(len(v1.f), hoeveel, p=a / a.sum())
    b = r.dirichlet((1, 1, 1), hoeveel)
    p = (v1.p[v1.f[t]] * b[..., None]).sum(1)
    boom = BVHTree.FromPolygons(v.tolist(), f.tolist())
    zv = zone_van_vlak(uv, f)
    open_rand = v[np.unique(ht.randen(f, len(v))[0][ht.randen(f, len(v))[1] == 1])]
    z = np.full(hoeveel, -1)
    for i, x in enumerate(p):
        k = boom.find_nearest(Vector(x), 0.03)
        # wat voorbij de open rand van het MetaHuman-hoofd ligt, telt niet mee
        if k[0] is not None and np.linalg.norm(open_rand - np.array(k[0]), axis=1).min() > 0.006:
            z[i] = zv[k[2]]
    return p[z >= 0], z[z >= 0], q[t][z >= 0]


def meten(inv, werk):
    """Alle cijfers van de vorm, voor en na, in cijfers.json."""
    v, vt, f, ft = huid(inv)
    s = np.load(os.path.join(werk, "passing.npz"))
    x, o = s["v"], np.load(os.path.join(werk, "oor.npz"))["v"]
    net, uv = Net(f, len(v)), uv_punt(vt, f, ft, len(v))
    v1 = Vlak(*laad_v1_laag(inv))
    w, _, d = lees_obj(os.path.join(inv, "MHC_tripo_v1_hoofd.obj"))
    zv, zf = zones(uv), zone_van_vlak(uv, f)
    c = {"verplaatst": {}, "afstand_v1_naar_MH_mm": {}, "oorhoogte_mm": {}, "net": {}, "speling_oogbol": {}}
    af = MM * np.linalg.norm(x - v, axis=1)
    for i, z in list(enumerate(ZONES)) + [(None, "alles")]:
        m = (zv == i) if i is not None else np.ones(len(v), bool)
        k = m & (af > 0.01)
        c["verplaatst"][z] = {"punten": int(m.sum()), "verplaatst": int(k.sum()), "grootste_mm": round(float(af[m].max()), 2),
                              "gemiddeld_mm": round(float(af[k].mean()), 2) if k.any() else 0}
    p, z, pn = meet_afstand(v, uv, f, v1)
    for naam, q in (("voor", v), ("na", x)):
        a = MM * Vlak(q, f).dichtste(p, None, 0.05)[2]
        for i, zn in enumerate(ZONES):
            c["afstand_v1_naar_MH_mm"].setdefault(zn, {})[naam] = [round(float(t), 2) for t in np.percentile(a[z == i], [50, 95])]
    # de hoogte van een oor: van zijn hoogste tot zijn laagste punt (dezelfde twee punten van het net voor en na); op v1 daar gezocht
    for naam, m in zip(("rechts", "links"), oormasker(uv)):
        k = np.flatnonzero(m & (np.abs(x[:, 0]) > np.abs(x[m][:, 0]).min() + 0.012))
        top, lel = k[x[k][:, 2].argmax()], k[x[k][:, 2].argmin()]
        h1 = []
        for i, teken in ((top, 1), (lel, -1)):
            q = v1.p[np.linalg.norm(v1.p - x[i], axis=1) < 0.004]
            h1.append((q[:, 2] * teken).max() * teken)
        c["oorhoogte_mm"][naam] = {"v1": round(float(MM * (h1[0] - h1[1])), 1), "voor": round(float(MM * (v[top] - v[lel])[2]), 1),
                                   "na": round(float(MM * (x[top] - x[lel])[2]), 1)}
    # de twee losse eilandjes in de UV's zitten in de oogkas, achter de leden: die tellen niet als zichtbaar
    zicht = (s["lucht"] > 0.15) & ~((np.abs(uv[:, 0] - 0.5) > 0.45) & (1 - uv[:, 1] > 0.07) & (1 - uv[:, 1] < 0.14))
    buur = buurvlakken(f, len(v))
    for naam, q in (("voor", v), ("na oor", o), ("na", x)):
        snij = doorsnijdingen(q, f)
        n0, a0 = vlaknormaal(v, f)
        n1, a1 = vlaknormaal(q, f)
        rek = a1 / a0
        om = (n0 * n1).sum(1) < 0
        hoek = (n1[buur[:, 0]] * n1[buur[:, 1]]).sum(1) < -0.5
        c["net"][naam] = {"vouwen_scherper_dan_60_graden": {ZONES[i]: int((zf[buur[hoek][:, 0]] == i).sum()) for i in np.unique(zf[buur[hoek][:, 0]])}, "doorsnijdende_paren": len(snij), "per_zone": {ZONES[i]: int((zf[snij] == i).any(1).sum()) for i in np.unique(zf[snij])},
                          "vlakken_meer_dan_90_graden_gedraaid": {ZONES[i]: int((om & (zf == i)).sum()) for i in np.unique(zf[om])},
                          "vlakken_groter_dan_1.5x": {ZONES[i]: int(((rek > 1.5) & (zf == i)).sum()) for i in np.unique(zf[rek > 1.5])},
                          "vlakken_kleiner_dan_0.67x": {ZONES[i]: int(((rek < 1 / 1.5) & (zf == i)).sum()) for i in np.unique(zf[rek < 1 / 1.5])}}
        c["speling_oogbol"][naam] = oogspeling(q, zicht, net.afstand(v, s["lidrand"], 0.013), w, d)
    return c


def oogspeling(p, zicht, dicht_lid, w, d):
    """Kortste afstand van de zichtbare punten rond de lidrand tot de oogbol; negatief = in de bol."""
    uit = {}
    for kant, naam in ((1, "MH_oogbol_l"), (-1, "MH_oogbol_r")):
        q = w[np.unique(d[naam][0])]
        a = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q ** 2).sum(1), rcond=None)[0]
        c = a[:3]
        boom = BVHTree.FromPolygons(w.tolist(), d[naam][0].tolist())
        k = np.flatnonzero((dicht_lid < 0.012) & (p[:, 0] * kant > 0.005) & zicht)
        s = []
        for i in k:
            t = boom.find_nearest(Vector(p[i]))
            s.append(math.copysign(t[3], np.linalg.norm(p[i] - c) - np.linalg.norm(np.array(t[0]) - c)))
        s = MM * np.array(s)
        uit[naam] = {"kleinste_mm": round(float(s.min()), 3), "p5_mm": round(float(np.percentile(s, 5)), 3), "in_de_bol": int((s < -0.02).sum()), "punten": len(s)}
    return uit


# ---------------------------------------------------------------------------------------------------------------------
# Stap bak

UITSTEEK = (0.0008, 0.0025, 0.007)  # hoe ver de stralen buiten het net beginnen; per beeldpunt wint het dichtste vlak dat goed staat
HOOGTE_MAX = 0.007


def laad_v1_vol(inv):
    """De volle v1 (5,7 miljoen driehoeken) uit zijn blend, zonder ogen."""
    ht.leeg()
    pad = os.path.join(os.path.abspath(inv), "hoofd_tripo_v1.blend")
    with bpy.data.libraries.load(pad) as (van, naar):
        naar.objects = [n for n in van.objects if n == "LV01_hoofd_tripo"]
    o = naar.objects[0]
    bpy.context.scene.collection.objects.link(o)
    return o


def raster(vt, ft, maat):
    """Per beeldpunt het vlak en de gewichten van de hoeken. Rij 0 is de onderkant van de UV-tegel, zoals in Blender."""
    vlak = np.full((maat, maat), -1, np.int32)
    bary = np.zeros((maat, maat, 3), np.float32)
    for i, h in enumerate(vt[ft] * maat - 0.5):
        lo, hi = np.ceil(h.min(0)).astype(int), np.floor(h.max(0)).astype(int)
        lo, hi = np.maximum(lo, 0), np.minimum(hi, maat - 1)
        if (hi < lo).any():
            continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        (ax, ay), (bx, by), (cx, cy) = h
        opp = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(opp) < 1e-12:
            continue
        u = ((bx - x) * (cy - y) - (cx - x) * (by - y)) / opp
        v = ((cx - x) * (ay - y) - (ax - x) * (cy - y)) / opp
        m = (u >= -1e-6) & (v >= -1e-6) & (1 - u - v >= -1e-6)
        vlak[y[m], x[m]] = i
        bary[y[m], x[m]] = np.stack([u, v, 1 - u - v], -1)[m]
    return vlak, bary


def raaklijnen(x, f, vt, ft):
    """Normaal per punt en raaklijn met teken per hoek, volgens MikkTSpace (zoals Unreal en Blender ze gebruiken)."""
    o = ht.maak_mesh("raak", x, f, uv=vt[ft].reshape(-1, 2))
    m = o.data
    n = np.empty(len(f) * 9, np.float32)
    m.corner_normals.foreach_get("vector", n)
    m.calc_tangents(uvmap="UVMap")
    t, b = np.empty(len(f) * 9, np.float32), np.empty(len(f) * 3, np.float32)
    m.loops.foreach_get("tangent", t)
    m.loops.foreach_get("bitangent_sign", b)
    bpy.data.objects.remove(o)
    return n.reshape(-1, 3, 3), t.reshape(-1, 3, 3), b.reshape(-1, 3)


def vervaag(a, keer):
    """Eenvoudige vervaging (1-2-1) in beide richtingen."""
    for _ in range(keer):
        for as_ in (0, 1):
            a = 0.5 * a + 0.25 * (np.roll(a, 1, as_) + np.roll(a, -1, as_))
    return a


def vul_op(a, m):
    """Vult de beeldpunten buiten het masker met de kleur van hun omgeving, van grof naar fijn."""
    a, m = a.astype(np.float32), m.astype(np.float32)
    lagen = [(a * m[..., None], m)]
    while lagen[-1][0].shape[0] > 2:
        p, w = lagen[-1]
        k = p.shape[0] // 2
        lagen.append((p[:2 * k, :2 * k].reshape(k, 2, k, 2, -1).sum((1, 3)), w[:2 * k, :2 * k].reshape(k, 2, k, 2).sum((1, 3))))
        s = np.maximum(lagen[-1][1], 1)
        lagen[-1] = (lagen[-1][0] / s[..., None], lagen[-1][1] / s)
    grof = lagen[-1][0] / np.maximum(lagen[-1][1], 1e-6)[..., None]
    for p, w in lagen[-2::-1]:
        g = np.repeat(np.repeat(grof, 2, 0), 2, 1)[:p.shape[0], :p.shape[1]]
        g = vervaag(g, 1)
        grof = np.where(w[..., None] > 0, p / np.maximum(w, 1e-6)[..., None] * np.minimum(w, 1)[..., None] + g * (1 - np.minimum(w, 1))[..., None], g)
    return np.where(m[..., None] > 0, a, grof)


def schrijf_png(pad, a):
    """PNG uit een array met rij 0 bovenaan; uint8 of uint16."""
    import struct
    import zlib
    diep = 16 if a.dtype == np.uint16 else 8
    k = a.shape[2]
    rij = a.astype(">u2" if diep == 16 else np.uint8).tobytes()
    stap = len(rij) // a.shape[0]
    b = np.frombuffer(rij, np.uint8).reshape(a.shape[0], stap)
    # filter 2 (verschil met de rij erboven) pakt beter in
    v = b.copy()
    v[1:] -= b[:-1]
    ruw = np.concatenate([np.full((a.shape[0], 1), 2, np.uint8), v], 1).tobytes()

    def blok(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(pad, "wb") as s:
        s.write(b"\x89PNG\r\n\x1a\n" + blok(b"IHDR", struct.pack(">IIBBBBB", a.shape[1], a.shape[0], diep, {1: 0, 3: 2, 4: 6}[k], 0, 0, 0)))
        s.write(blok(b"IDAT", zlib.compress(ruw, 6)) + blok(b"IEND", b""))


def _bak_ruw(hoog, x, f, vt, ft, maat, werk):
    """Plaats, normaal en kleur van v1 per beeldpunt, voor elke straalafstand."""
    laag = ht.maak_mesh("laag", x, f, uv=vt[ft].reshape(-1, 2))
    mat = bpy.data.materials.new("doel")
    mat.use_nodes = True
    t = mat.node_tree
    knoop = t.nodes.new("ShaderNodeTexImage")
    beeld = bpy.data.images.new("bak", maat, maat, float_buffer=True, alpha=True)
    beeld.colorspace_settings.name = "Non-Color"
    knoop.image = beeld
    t.nodes.active = knoop
    laag.data.materials.append(mat)
    # v1 geeft zijn kleur als licht af, zodat de kleurbak geen belichting meeneemt
    for m in hoog.data.materials:
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        uit = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
        e = m.node_tree.nodes.new("ShaderNodeEmission")
        if b.inputs["Base Color"].is_linked:
            m.node_tree.links.new(b.inputs["Base Color"].links[0].from_socket, e.inputs[0])
        else:
            e.inputs[0].default_value = b.inputs["Base Color"].default_value
        m.node_tree.links.new(e.outputs[0], uit.inputs["Surface"])
        # de andere kaarten van v1 zijn hier niet nodig en kosten geheugen
        houd = {e, uit, *(k.from_node for k in e.inputs[0].links)}
        for k in [k for k in m.node_tree.nodes if k not in houd]:
            m.node_tree.nodes.remove(k)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.samples, sc.cycles.device = "CYCLES", 1, "CPU"
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        o.hide_render, o.hide_viewport = False, False
        o.hide_set(False)
        o.select_set(o in (hoog, laag))
    bpy.context.view_layer.objects.active = laag
    buf = np.empty(maat * maat * 4, np.float32)
    for i, e in enumerate(UITSTEEK):
        for soort in ("POSITION", "NORMAL", "EMIT"):
            t0, pad = time.time(), os.path.join(werk, "bak_%s_%d.npy" % (soort, i))
            if os.path.exists(pad) and os.path.getsize(pad) > 12 * maat ** 2 and os.path.getmtime(pad) > os.path.getmtime(os.path.join(werk, "passing.npz")):
                continue  # deze stap is al klaar voor de huidige vorm: zo kan een afgebroken bak verder
            bpy.ops.object.bake(type=soort, use_selected_to_active=True, cage_extrusion=e, max_ray_distance=2 * e, margin=0, use_clear=True,
                                normal_space="OBJECT", target="IMAGE_TEXTURES")
            beeld.pixels.foreach_get(buf)
            np.save(pad, buf.reshape(maat, maat, 4)[..., :3])
            print("   %s %.1f mm: %.0f s" % (soort, e * MM, time.time() - t0), flush=True)
    bpy.data.objects.remove(laag)


def _hoeken(a, t, b):
    """Waarde per beeldpunt uit waarden per vlakhoek."""
    a = a.astype(np.float32)
    return sum(a[t, i] * b[:, i:i + 1] for i in range(3))


def _bereik(h):
    return {"hoogte_bereik_mm": [round(float(h.min()), 3), round(float(h.max()), 3)], "hoogte_mm_p1_p99": [round(float(a), 3) for a in np.percentile(h, [1, 99])]}


def _hoogtemasker(uv, nauw, net, f, vlak, bary):
    """Waar verschuiven langs de normaal het net door zichzelf duwt, blijft de hoogtekaart nul; de normal map houdt daar zijn detail.

    Dat zijn de neusgaten, de nauwe kieren in het oor (achter de tragus) en de sleutelbeenderen, waar het net grof is."""
    x, y = np.abs(uv[:, 0] - 0.5), 1 - uv[:, 1]
    w = ht._zacht((np.hypot((x - 0.041) / 0.02, (y - 0.501) / 0.018) - 1.4) / 0.6)
    w = np.where(np.minimum(*oorstraal(uv)) < 1.25, ht._zacht((nauw - 0.35) / 0.25), w)
    w = net.strijk(w * ht._zacht((0.93 - y) / 0.05), 3)
    uit = np.ones(vlak.shape, np.float32)
    m = vlak >= 0
    uit[m] = _hoeken(w[f][..., None], vlak[m], bary[m])[:, 0]
    return uit


def bak(inv, werk, uitvoer, maat):
    v, vt, f, ft = huid(inv)
    s = np.load(os.path.join(werk, "passing.npz"))
    x, lucht, dicht = s["v"], s["lucht"], s["dicht"]
    n = len(x)
    net, uv = Net(f, n), uv_punt(vt, f, ft, n)
    if not os.environ.get("BAK_OVER"):
        _bak_ruw(laad_v1_vol(inv), x, f, vt, ft, maat, werk)
    ht.leeg()
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    vlak, bary = raster(vt, ft, maat)
    m = vlak >= 0
    t, b = vlak[m], bary[m]
    nh, th, sh = raaklijnen(x, f, vt, ft)
    # in halve precisie en in stukken: op 4096 x 4096 zijn dit 16 miljoen beeldpunten
    midden = x.mean(0)
    plaats = _hoeken((x - midden)[f], t, b)
    nl = _hoeken(nh, t, b)
    nl_ = nl / np.linalg.norm(nl, axis=1)[:, None]
    # waar geen detail mag komen: binnenin (mond, oogkas, neus, plooi achter het oor), vlak op de lidranden, en voorbij v1
    x2 = np.abs(uv[:, 0] - 0.5)
    r, l = oorstraal(uv)
    nauw = openheid(x, f)
    achter = (np.minimum(r, l) > 0.72) & (np.minimum(r, l) < 1.25) & (nauw < 0.4)
    mag = ht._zacht((np.minimum(dicht, 1) - 0.0003) / 0.0012)
    mag[(lucht < 0.12) & (x2 < 0.3) & ~((1 - uv[:, 1] > 0.33) & (1 - uv[:, 1] < 0.373))] = 0
    mag[net.groei(achter, 1)] = 0
    # in een nauwe kier (achter de tragus, neusgaten) raken straal en hoogte de overkant: daar loopt het detail uit naar vlak
    oor_neus = (np.minimum(r, l) < 1.1) | (np.hypot((x2 - 0.041) / 0.035, (1 - uv[:, 1] - 0.501) / 0.03) < 1)
    mag = np.where(oor_neus, mag * ht._zacht((net.strijk(nauw, 1) - 0.12) / 0.2), mag)
    mag_t = _hoeken(mag[f][..., None], t, b)[:, 0]
    hoogte, richt, kleur = np.full(len(t), np.inf, np.float32), nl_.copy(), np.zeros((len(t), 3), np.float32)
    wint = np.full(len(t), -1, np.int8)
    for i, e in enumerate(UITSTEEK):
        p = np.load(os.path.join(werk, "bak_POSITION_%d.npy" % i))[m]
        q = np.load(os.path.join(werk, "bak_NORMAL_%d.npy" % i))[m]
        k = np.load(os.path.join(werk, "bak_EMIT_%d.npy" % i))[m]
        raak = (np.abs(p) > 1e-6).any(1)
        p = p - midden.astype(np.float32)
        q = q * 2 - 1 if q[raak].min() > -0.01 else q
        lengte = np.linalg.norm(q, axis=1)
        q = q / np.maximum(lengte, 1e-6)[:, None]
        h = ((p - plaats) * nl_).sum(1)
        zij = np.linalg.norm(p - plaats - h[:, None] * nl_, axis=1)
        goed = raak & (lengte > 0.5) & ((q * nl_).sum(1) > 0.15) & (np.abs(h) < HOOGTE_MAX) & (zij < 0.0003) & (np.abs(h) < np.abs(hoogte) - 1e-5)
        hoogte[goed], richt[goed], kleur[goed], wint[goed] = h[goed], q[goed], k[goed], i
        print("   straal %.1f mm: %.1f%% raakt, %.1f%% wint" % (e * MM, 100 * raak.mean(), 100 * goed.mean()), flush=True)
        if i == 0:
            print("   zijdelingse fout van de straal: %.4f mm" % (MM * np.median(zij[raak])))
    gevonden = np.isfinite(hoogte)
    # eenlingen: een punt dat ver van zijn omgeving ligt, zit op een andere plooi
    veld = np.zeros((maat, maat), np.float32)
    gm = np.zeros((maat, maat), np.float32)
    veld[m], gm[m] = np.where(gevonden, hoogte, 0), gevonden
    schaal = maat / 4096
    omg = vervaag(veld, max(1, int(40 * schaal ** 2))) / np.maximum(vervaag(gm, max(1, int(40 * schaal ** 2))), 1e-3)
    sprong = np.abs(np.where(gevonden, hoogte, 0) - omg[m]) > 0.0012
    goed = gevonden & ~sprong & (mag_t > 0)
    # zacht uitlopen naar vlak rond elke foute plek
    g = np.zeros((maat, maat), np.float32)
    g[m] = goed
    g[~m] = 1
    rand = vervaag(g, max(2, int(60 * schaal ** 2)))
    w = ht._zacht((rand[m] - 0.5) / 0.5) * goed * mag_t
    hoogte = np.where(goed, hoogte, 0) * w
    richt = nl_ + w[:, None] * (np.where(goed[:, None], richt, nl_) - nl_)
    richt /= np.linalg.norm(richt, axis=1)[:, None]
    # naar de raakruimte: de omkering van wat de shader doet (T en N geïnterpoleerd en niet genormaliseerd, B = teken * N x T)
    raakn = np.empty_like(richt)
    for i in range(0, len(t), 1000000):
        k = slice(i, i + 1000000)
        tl = _hoeken(th, t[k], b[k])
        bl = sh[t[k]][:, :1] * np.cross(nl[k], tl)
        raakn[k] = np.linalg.solve(np.stack([tl, bl, nl[k]], -1).astype(np.float64), richt[k][..., None].astype(np.float64))[..., 0]
    raakn /= np.linalg.norm(raakn, axis=1)[:, None]
    nm = np.zeros((maat, maat, 3), np.float32)
    nm[m] = raakn
    nm = vul_op(nm, m)
    nm /= np.maximum(np.linalg.norm(nm, axis=2), 1e-6)[..., None]
    hk = np.zeros((maat, maat, 1), np.float32)
    hk[m, 0] = hoogte * MM
    hk = vul_op(hk, m)[..., 0] * _hoogtemasker(uv, nauw, net, f, vlak, bary)
    kl = np.zeros((maat, maat, 3), np.float32)
    kleur_goed = gevonden & ~(sprong & (np.abs(hoogte) > 0.003)) & (mag_t > 0.3)
    kl[m] = kleur
    kg = np.zeros((maat, maat), bool)
    kg[m] = kleur_goed
    kl = np.clip(vul_op(kl, kg), 0, 1)
    srgb = np.where(kl <= 0.0031308, kl * 12.92, 1.055 * np.maximum(kl, 1e-6) ** (1 / 2.4) - 0.055)
    d = os.path.join(uitvoer, "kaarten")
    os.makedirs(d, exist_ok=True)
    schrijf_png(os.path.join(d, "normal.png"), np.round((nm[::-1] * 0.5 + 0.5) * 65535).astype(np.uint16))
    schrijf_png(os.path.join(d, "kleur.png"), np.round(srgb[::-1] * 255).astype(np.uint8))
    schrijf_exr(os.path.join(d, "hoogte.exr"), hk)
    np.savez(os.path.join(werk, "bak.npz"), hoogte=hk, gewicht=np.where(m, 0, -1).astype(np.float32))
    mask = np.zeros((maat, maat, 3), np.uint8)
    mask[m] = np.stack([(~gevonden) * 255, sprong * 255, w * 255], -1).astype(np.uint8)
    schrijf_png(os.path.join(werk, "masker.png"), mask[::-1])
    zt = zones(uv[f].mean(1))[t]
    c = {"maat": maat, **_bereik(hk[m]),
         "zones": {zn: {"zonder_treffer_pct": round(100 * float((~gevonden)[zt == i].mean()), 1), "sprong_pct": round(100 * float(sprong[zt == i].mean()), 1),
                        "detail_pct": round(100 * float((w > 0.5)[zt == i].mean()), 1)} for i, zn in enumerate(ZONES)}}
    print(json.dumps(c, ensure_ascii=False))
    return c


def schrijf_exr(pad, a):
    """Eén kanaal, 32 bit, via Blender; rij 0 onderaan."""
    im = bpy.data.images.new("hoogte", a.shape[1], a.shape[0], float_buffer=True, alpha=False, is_data=True)
    im.pixels.foreach_set(np.repeat(a[..., None], 4, 2).astype(np.float32).ravel())
    s = bpy.context.scene.render.image_settings
    s.file_format, s.color_mode, s.color_depth, s.exr_codec = "OPEN_EXR", "BW", "32", "ZIP"
    bpy.context.scene.view_settings.view_transform = "Raw"
    im.save_render(os.path.abspath(pad))
    terug = bpy.data.images.load(os.path.abspath(pad))
    terug.colorspace_settings.name = "Non-Color"
    b = np.empty(a.size * terug.channels, np.float32)
    terug.pixels.foreach_get(b)
    print("   hoogte teruggelezen, grootste verschil %.6f mm" % np.abs(b.reshape(*a.shape, -1)[..., 0] - a).max(), flush=True)


# ---------------------------------------------------------------------------------------------------------------------
# Opbouw van het hoofd voor beelden en blend


def _kaart(t, pad, kleurruimte="Non-Color"):
    n = t.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(os.path.abspath(pad), check_existing=True)
    n.image.colorspace_settings.name = kleurruimte
    return n


def klei(normal=None):
    m = ht._materiaal("klei", (0.36,) * 3, 0.85)
    if normal:
        _normal(m, normal)
    return m


def _normal(m, pad):
    t = m.node_tree
    k, n = _kaart(t, pad), t.nodes.new("ShaderNodeNormalMap")
    n.uv_map = "UVMap"
    t.links.new(k.outputs[0], n.inputs["Color"])
    t.links.new(n.outputs[0], next(b for b in t.nodes if b.type == "BSDF_PRINCIPLED").inputs["Normal"])


def fijner(p, f, hoek, keer):
    """Deelt elke driehoek `keer` keer in vier. `p` (per punt) en `hoek` (per hoek) lopen recht door."""
    for _ in range(keer):
        n, k = len(p), len(f)
        e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        s, wie = np.unique(e.min(1).astype(np.int64) * n + e.max(1), return_inverse=True)
        p = np.concatenate([p, 0.5 * (p[s // n] + p[s % n])])
        a, b, c = (n + wie[i * k:(i + 1) * k] for i in range(3))
        ha, hb, hc = (0.5 * (hoek[:, i] + hoek[:, (i + 1) % 3]) for i in range(3))
        f = np.concatenate([np.stack(t, 1) for t in ((f[:, 0], a, c), (a, f[:, 1], b), (c, b, f[:, 2]), (a, b, c))])
        hoek = np.concatenate([np.stack(t, 1) for t in ((hoek[:, 0], ha, hc), (ha, hoek[:, 1], hb), (hc, hb, hoek[:, 2]), (ha, hb, hc))])
    return p, f, hoek


def met_hoogte(x, f, vt, ft, hk, keer=3):
    """Onderverdeelde kopie, elk punt langs de normaal van het grove net verplaatst met de hoogtekaart (mm)."""
    p, f2, uv = fijner(np.c_[x, ht.normalen(x, f)], f, vt[ft], keer)
    maat = hk.shape[0]
    q = np.clip(uv.reshape(-1, 2) * maat - 0.5, 0, maat - 1.001)
    i, r = q.astype(int), (q - q.astype(int))
    a = sum(hk[i[:, 1] + dy, i[:, 0] + dx] * (r[:, 0] if dx else 1 - r[:, 0]) * (r[:, 1] if dy else 1 - r[:, 1]) for dx in (0, 1) for dy in (0, 1))
    h = np.bincount(f2.ravel(), a, len(p)) / np.bincount(f2.ravel(), minlength=len(p))
    n = p[:, 3:] / np.linalg.norm(p[:, 3:], axis=1)[:, None]
    return p[:, :3] + n * h[:, None] / MM, n, f2, uv


def _oogmateriaal(grijs, bol):
    """Oogwit, iris en pupil volgens de hoek met de kijkrichting; alleen voor de beelden."""
    c, r = bol[:3], bol[3]
    m = ht._materiaal("oog", (0.4,) * 3, 0.3)
    t = m.node_tree
    g, af, pr, kl = (t.nodes.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeValToRGB"))
    af.operation, pr.operation = "SUBTRACT", "DOT_PRODUCT"
    af.inputs[1].default_value, pr.inputs[1].default_value = c, np.array([0, -1, 0]) / r
    t.links.new(g.outputs["Position"], af.inputs[0])
    t.links.new(af.outputs[0], pr.inputs[0])
    t.links.new(pr.outputs["Value"], kl.inputs[0])
    wit, iris, pupil = grijs
    e = kl.color_ramp.elements
    kl.color_ramp.interpolation = "CONSTANT"
    e[0].position, e[0].color = 0.0, (*wit, 1)
    e[1].position, e[1].color = math.cos(math.radians(29)), (*iris, 1)
    e = e.new(math.cos(math.radians(11)))
    e.color = (*pupil, 1)
    t.links.new(kl.outputs[0], next(b for b in t.nodes if b.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return m


def bol_van(q):
    a = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q ** 2).sum(1), rcond=None)[0]
    return np.r_[a[:3], math.sqrt(a[3] + a[:3] @ a[:3])]


def zet_delen(inv, schaal, namen, mat, collectie=None):
    w, wt, d = lees_obj(os.path.join(inv, "MHC_tripo_v1_hoofd.obj"))
    uit = []
    for naam in namen:
        f, ft = d[naam]
        nr, g = np.unique(f, return_inverse=True)
        o = ht.maak_mesh(naam, w[nr] * schaal, g.reshape(-1, 3), uv=wt[ft].reshape(-1, 2), collectie=collectie)
        o.data.materials.append(_oogmateriaal(mat, bol_van(w[nr] * schaal)) if naam.startswith("MH_oogbol") else ht._materiaal(naam, (0.36,) * 3, 0.6))
        uit.append(o)
    return uit


SOORTEN = {"v1": "v1", "mh": "MetaHuman uit Unreal", "na": "aangepast, zonder kaarten", "normal": "aangepast + normal map", "hoogte": "aangepast + displacement + normal map"}


def zet_soort(soort, inv, werk, uitvoer):
    """Bouwt een van de vijf hoofden in cm, in grijs."""
    grijs = [(g,) * 3 for g in (0.40, 0.045, 0.008)]
    if soort == "v1":
        ht.leeg()
        with bpy.data.libraries.load(os.path.join(os.path.abspath(inv), "hoofd_tripo_v1.blend")) as (van, naar):
            naar.objects = [n for n in van.objects if n.startswith("LV01_")]
        for o in naar.objects:
            bpy.context.scene.collection.objects.link(o)
            o.hide_render = False
            o.scale, o.location = (100,) * 3, o.location * 100
            if o.name.startswith("LV01_hoofd"):
                o.data.materials.clear()
                o.data.materials.append(klei())
                o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
            else:
                for m, g in zip(o.data.materials, grijs):
                    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*g, 1)
        return
    ht.leeg()
    v, vt, f, ft = huid(inv)
    x = v if soort == "mh" else np.load(os.path.join(werk, "passing.npz"))["v"]
    nmap = os.path.join(uitvoer, "kaarten", "normal.png")
    if soort == "hoogte":
        p, n, f2, uv = met_hoogte(x, f, vt, ft, np.load(os.path.join(werk, "bak.npz"))["hoogte"])
        o = ht.maak_mesh("huid", p * 100, f2, uv=uv.reshape(-1, 2))
        # zoals Unreal: de vorm uit de hoogtekaart, de belichting uit de normal map op het raakvlak van het grove net
        o.data.normals_split_custom_set_from_vertices(n)
    else:
        o = ht.maak_mesh("huid", x * 100, f, uv=vt[ft].reshape(-1, 2))
    o.data.materials.append(klei(nmap if soort in ("normal", "hoogte") else None))
    zet_delen(inv, 100, ("MH_oogbol_l", "MH_oogbol_r", "MH_traanheuvel"), grijs)


# ---------------------------------------------------------------------------------------------------------------------
# Stap beelden

# doel (cm), richting (graden naar zijn rechterkant), helling (graden, positief = van bovenaf), breedte en hoogte in cm, afstand in cm
DICHTBIJ = {"oor_rechts": ((-7.5, -1.8, 169.3), 80, 0, 8.4, 9.6, 60), "oor_links": ((7.5, -1.8, 169.3), -80, 0, 8.4, 9.6, 60),
            "oor_rechts_voor": ((-7.5, -1.8, 169.3), 25, 0, 7, 9.6, 60), "oor_achter": ((-7.3, -1.0, 169.3), 140, 0, 8.4, 9.6, 60),
            "oog": ((-3.2, -11.5, 171.3), 0, 0, 9, 6.5, 60), "oog_schuin": ((-3.4, -11, 171.3), 40, 0, 7, 6.5, 60),
            "mond": ((0, -12, 163), 0, 0, 10, 7.5, 60), "hals": ((0, -5, 153), 0, 0, 17, 15, 90), "hals_schuin": ((0, -5, 153), 50, 0, 17, 15, 90)}
DRIEKWART = ((0.0, -3.5, 166.5), 30, 0, 25, 31, 150)


def _opname(uit, stand):
    """Vrije camera met hetzelfde licht als de keuringsbladen. ht._render werkt met een beeld van 1024 x 1536."""
    doel, azi, helling, bcm, hcm, afstand = stand
    a, e = math.radians(azi), math.radians(helling)
    w = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
    r = np.cross(w, [0, 0, 1])
    r /= np.linalg.norm(r)
    schaal = min(1024 / bcm, 1400 / hcm)
    b, h = bcm * schaal / 2, hcm * schaal / 2
    oud = ht._camera
    ht._camera = lambda naam: (np.array(doel) - w * afstand, r, np.cross(r, w), w, {"px_per_cm": schaal, "afstand": afstand, "punt": (512, 768)})
    try:
        ht._render("vrij", uit, (512 - b, 768 - h, 512 + b, 768 + h))
    finally:
        ht._camera = oud


def _afwijking(p, f, v1, uit, inv):
    """v1 gekleurd naar de afstand tot het MetaHuman-hoofd: rood = MetaHuman steekt uit, blauw = ligt dieper."""
    vl = Vlak(p, f)
    q, t, d = vl.dichtste(v1.p, None, 0.02)
    s = np.where(t >= 0, ((q - v1.p) * v1.n).sum(1), 0)
    s = np.sign(s) * np.minimum(np.where(t >= 0, d, 0.003), 0.003) / 0.003
    wit, rood, blauw = np.array([0.8, 0.8, 0.8]), np.array([0.65, 0.01, 0.01]), np.array([0.01, 0.04, 0.55])
    c = np.where(s[:, None] > 0, wit + (rood - wit) * s[:, None], wit + (blauw - wit) * -s[:, None])
    # voorbij het MetaHuman-hoofd is er niets te vergelijken
    c[t < 0] = 0.12
    for naam in ("voor", "zij"):
        ht.leeg()
        o = ht.maak_mesh("v1", v1.p * 100, v1.f)
        a = o.data.color_attributes.new("afwijking", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[c, np.ones(len(c))].astype(np.float32).ravel())
        m = ht._materiaal("kaart", (1, 1, 1), 0.9)
        n = m.node_tree.nodes.new("ShaderNodeVertexColor")
        n.layer_name = "afwijking"
        m.node_tree.links.new(n.outputs[0], next(b for b in m.node_tree.nodes if b.type == "BSDF_PRINCIPLED").inputs["Base Color"])
        o.data.materials.append(m)
        ht._scene(16)
        ht._render(naam, uit % naam, ht.UITSNEDE[naam])


def _plat(pad):
    from PIL import Image
    a = Image.open(pad).convert("RGBA")
    onder = Image.new("RGBA", a.size, tuple(int(255 * x) for x in ht.ACHTERGROND) + (255,))
    onder.alpha_composite(a)
    return onder.convert("RGB")


def _vel(rijen, titels=None, breed=None):
    from PIL import Image, ImageDraw, ImageFont
    rijen = [[i if breed is None else i.resize((breed, round(i.height * breed / i.width))) for i in r] for r in rijen]
    kop = 26 if titels else 0
    b, h = max(sum(i.width for i in r) for r in rijen), sum(r[0].height for r in rijen) + kop
    vel = Image.new("RGB", (b, h), (84, 84, 84))
    y = kop
    for r in rijen:
        x = 0
        for i in r:
            vel.paste(i, (x, y))
            x += i.width
        y += r[0].height
    if titels:
        d, x = ImageDraw.Draw(vel), 0
        for t, i in zip(titels, rijen[0]):
            d.text((x + 8, 4), t, fill=(255, 255, 255), font=ImageFont.load_default(15))
            x += i.width
    return vel


def beelden(inv, werk, uitvoer, portretten):
    from PIL import Image
    los = os.path.join(werk, "los")
    d = os.path.join(uitvoer, "beelden")
    for m in (los, d):
        os.makedirs(m, exist_ok=True)
    keuze = os.environ.get("SOORTEN", ",".join(SOORTEN)).split(",")
    for soort in keuze:
        if soort in ("v1", "mh") and os.path.exists(os.path.join(los, soort + "_hals_schuin.png")) and not os.environ.get("ALLES_OPNIEUW"):
            continue  # de invoer verandert niet
        t0 = time.time()
        zet_soort(soort, inv, werk, uitvoer)
        ht._scene(32)
        bpy.context.scene.render.use_persistent_data = True
        for naam, vak in ht.UITSNEDE.items():
            ht._render(naam, os.path.join(los, "%s_%s.png" % (soort, naam)), vak)
        # het hoofd zonder kaarten staat alleen in vier.jpg, dus zonder beelden van dichtbij
        for naam, stand in {"driekwart": DRIEKWART, **({} if soort == "na" else DICHTBIJ)}.items():
            _opname(os.path.join(los, "%s_%s.png" % (soort, naam)), stand)
        print("   %s: %.0f s" % (soort, time.time() - t0), flush=True)
    if os.environ.get("AFWIJKING", "1") == "1":
        v1 = Vlak(*laad_v1_laag(inv))
        v, vt, f, ft = huid(inv)
        for naam, p in (("voor", v), ("na", np.load(os.path.join(werk, "passing.npz"))["v"])):
            _afwijking(p, f, v1, os.path.join(los, "afwijking_" + naam + "_%s.png"), inv)

    def b(soort, naam, grijs=True):
        i = _plat(os.path.join(los, "%s_%s.png" % (soort, naam)))
        return i.convert("L").convert("RGB") if grijs else i
    for naam, vak in ht.UITSNEDE.items():
        portret = Image.open(os.path.join(portretten, "LV01-kaal-%s.png" % naam)).convert("L").convert("RGB").crop(vak)
        _vel([[portret, b("normal", naam)]]).save(os.path.join(d, "keuring_%s.jpg" % naam), quality=93)
        _vel([[portret, b("hoogte", naam)]]).save(os.path.join(d, "keuring_%s_displacement.jpg" % naam), quality=93)
    _vel([[b("v1", "driekwart"), b("normal", "driekwart")]]).save(os.path.join(d, "keuring_driekwart.jpg"), quality=93)
    _vel([[b("v1", "driekwart"), b("hoogte", "driekwart")]]).save(os.path.join(d, "keuring_driekwart_displacement.jpg"), quality=93)
    rij = ("v1", "mh", "na", "normal")
    _vel([[b(s, n) for s in rij] for n in ("voor", "zij", "driekwart")], [SOORTEN[s] for s in rij], 620).save(os.path.join(d, "vier.jpg"), quality=92)
    for n in DICHTBIJ:
        _vel([[b(s, n) for s in ("v1", "mh", "normal", "hoogte")]], [SOORTEN[s] for s in ("v1", "mh", "normal", "hoogte")], 640).save(
            os.path.join(d, "dichtbij_%s.jpg" % n), quality=92)
    _vel([[b("afwijking_" + a, n, False) for a in ("voor", "na")] for n in ("voor", "zij")], ["voor: rood = MetaHuman steekt uit, blauw = ligt dieper (vol vanaf 3 mm)", "na"]).save(
        os.path.join(d, "afwijking.jpg"), quality=92)


# ---------------------------------------------------------------------------------------------------------------------
# Opleveren


def lever_obj(inv, werk, uitvoer):
    """Schrijft de aangepaste huid en bewijst dat alleen de plaatsen van punten verschillen."""
    bron, doel = os.path.join(inv, "MHC_tripo_v1_huid.obj"), os.path.join(uitvoer, "MHC_tripo_v1_huid_v2.obj")
    x = np.load(os.path.join(werk, "passing.npz"))["v"]
    schrijf_obj(bron, doel, x)
    v, vt, f, ft = huid(inv)
    w, wt, d = lees_obj(doel)
    g, gt = d["MH_huid"]
    met = [[r for r in open(p, newline="") if not r.startswith("v ")] for p in (bron, doel)]
    c = {"punten": [len(v), len(w)], "driehoeken": [len(f), len(g)], "uv_punten": [len(vt), len(wt)], "vlakken_gelijk": bool(np.array_equal(f, g)),
         "uv_gelijk": bool(np.array_equal(vt, wt) and np.array_equal(ft, gt)), "alle_andere_regels_letterlijk_gelijk": met[0] == met[1],
         "punten_op_hun_oude_plaats": int((v == w).all(1).sum()), "punten_verplaatst": int((v != w).any(1).sum()),
         "grootste_afronding_mm": round(float(MM * np.abs(w - x).max()), 5)}
    assert c["vlakken_gelijk"] and c["uv_gelijk"] and c["alle_andere_regels_letterlijk_gelijk"] and len(v) == len(w)
    return c


def lever_blend(inv, werk, uitvoer):
    o = laad_v1_vol(inv)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    sc = bpy.context.scene
    u = sc.unit_settings
    u.system, u.length_unit, u.scale_length = "METRIC", "METERS", 1.0
    col, oud = bpy.data.collections.new("LV01_hoofd_mh"), bpy.data.collections.new("LV01_v1_vergelijking")
    sc.collection.children.link(col)
    sc.collection.children.link(oud)
    oud.objects.link(o)
    oud.hide_viewport = oud.hide_render = True
    v, vt, f, ft = huid(inv)
    x = np.load(os.path.join(werk, "passing.npz"))["v"]
    h = ht.maak_mesh("MH_huid", x, f, uv=vt[ft].reshape(-1, 2), collectie=col)
    k = os.path.join(uitvoer, "kaarten")
    m = ht._materiaal("MH_huid", (1, 1, 1), 0.6)
    _normal(m, os.path.join(k, "normal.png"))
    t = m.node_tree
    t.links.new(_kaart(t, os.path.join(k, "kleur.png"), "sRGB").outputs[0], next(b for b in t.nodes if b.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    ho, dp = _kaart(t, os.path.join(k, "hoogte.exr")), t.nodes.new("ShaderNodeDisplacement")
    dp.inputs["Midlevel"].default_value, dp.inputs["Scale"].default_value = 0.0, 0.001  # de kaart staat in mm, de scene in meter
    t.links.new(ho.outputs[0], dp.inputs["Height"])
    dp.label = "hoogte in mm: verbind met Displacement voor cutscenes (net eerst onderverdelen)"
    h.data.materials.append(m)
    grijs = [q[1] for q in ht.OOGKLEUR]
    zet_delen(inv, 1.0, DELEN, grijs, col)
    for n in ("MH_oogschil", "MH_wimpers", "MH_oogrand", "MH_speeksel"):
        bpy.data.objects[n].hide_render = True  # zonder hun doorzichtige materiaal zijn dit grijze blokjes
    bpy.ops.file.pack_all()
    pad = os.path.abspath(os.path.join(uitvoer, "hoofd_mh_v2.blend"))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=pad, compress=True)
    ht.leeg()
    bpy.ops.wm.open_mainfile(filepath=pad)
    n = bpy.data.objects["MH_huid"].data
    p = np.empty(len(n.vertices) * 3, np.float32)
    n.vertices.foreach_get("co", p)
    return {"MB": round(os.path.getsize(pad) / 1e6), "punten": len(n.vertices), "grootste_verschil_met_obj_mm": round(float(MM * np.abs(p.reshape(-1, 3) - x).max()), 5),
            "objecten": {c.name: [o.name for o in c.objects] for c in bpy.data.collections}}


STAPPEN = ("oor", "passing", "bak", "beelden")


def main(arg):
    if len(arg) < 4 or any(a not in STAPPEN + ("alles",) for a in arg[4:]):
        sys.exit(__doc__)
    inv, werk, uitvoer, portretten = arg[:4]
    for m in (werk, uitvoer):
        os.makedirs(m, exist_ok=True)
    pad = os.path.join(uitvoer, "cijfers.json")
    c = json.load(open(pad)) if os.path.exists(pad) else {}
    for stap in STAPPEN:
        if arg[4:] and stap not in arg[4:] and "alles" not in arg[4:]:
            continue
        t = time.time()
        print("== " + stap, flush=True)
        if stap == "oor":
            oor(inv, werk)
        elif stap == "passing":
            passing(inv, werk)
            c["obj"] = lever_obj(inv, werk, uitvoer)
            c.update(meten(inv, werk))
        elif stap == "bak":
            c["bak"] = bak(inv, werk, uitvoer, int(os.environ.get("BAK_MAAT", 4096)))
            c["blend"] = lever_blend(inv, werk, uitvoer)
        else:
            beelden(inv, werk, uitvoer, portretten)
        json.dump(c, open(pad, "w"), indent=1, ensure_ascii=False)
        print("   %.0f s" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
