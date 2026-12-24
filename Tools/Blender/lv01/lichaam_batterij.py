"""Haalt de twee batterijkastjes van de generator uit LV01_T_lichaam, maakt de stof eronder dicht en hangt onze batterij op.

Stappen, los aan te roepen (elke stap leest wat de vorige in <uit>/werk zette):
    haal        mesh, UV's, normalen, textures en labels uit de rig-blend halen
    vorm        kastjes, kabelrest en kapotte hemdstrook weghalen en de gaten vullen met de gespiegelde linkerkant
    textuur     de vulling eigen UV-eilanden geven op vrije plekken in de atlas en kleur, normaal en ORM daarheen bakken
    gewichten   gewichten voor de nieuwe punten, passend op de stof eromheen
    batterij    onze batterij op het nieuwe lichaam zetten (losse, starre objecten) en de slang opnieuw leggen
    blend       lichaam_v2.blend en kaart.npz bewaren
    meten       open randen, verschuivingen, lucht en doordringing per stand (cijfers.json)
    beelden     voor en na, met texture en in grijs, en de standen

Draaien (bpy als module, zonder venster; extra nodig: scipy, embreex, pillow):
    python lichaam_batterij.py <map lichaam/> <batterij.blend> [stap ...]      zonder stap: alles
De map bevat rig/ en delen/ (alleen lezen); de uitvoer komt in batterij/.

Hoe een gat gevuld wordt:
 1. Het weg te halen stuk is het label van het kastje, een rand eromheen en enkele met de hand gekozen zones (ZONES).
 2. De linkerkant wordt gespiegeld en met getekende puntparen (PAREN: riem, lussen, zijnaad, zakken) op de rechterkant
    gelegd; daarna trekt een gladde vervorming haar tegen de stof die rond het gat overbleef.
 3. Wat binnen het gat valt blijft over; een ritsje van driehoeken sluit het aan op de rand van het gat. Bestaande punten
    verschuiven niet.
 4. Kleur, normaal en ORM komen van de linkerkant. Het kleurverschil langs de rand loopt uit over de vulling, zodat er
    geen naad te zien is. De texture van de rest van het lichaam verandert niet.
Alles is zonder toeval: twee keer draaien geeft dezelfde punten en driehoeken.
"""

import hashlib
import json
import math
import os
import sys

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
SPIEGEL = np.array([-1.0, 1.0, 1.0])
HUID, HEMD, BORST, BRETEL, RIEM, BROEK, LAARS_L, LAARS_R, BAT_V, BAT_A, METAAL, REST = range(12)
STOF = (HEMD, BORST, BRETEL, RIEM, BROEK, METAAL, REST)

# ---------------------------------------------------------------- met het oog gekozen plekken (meter)
RAND = 0.006  # zoveel stof rond een kastje gaat mee weg: de plooi en de donkerste contactschaduw
KABELREST = (0.95, 1.125)  # hoogte waartussen label `rest` het stuk kabel op de heup is
ZONE_TOP = 1.1165  # net onder de bovenrand van de riem
# Extra zones: ((x van, tot), (y van, tot), (z van, tot))
ZONES_HEUP = [
    ((-0.20, -0.09), (-0.075, 0.026), (1.020, ZONE_TOP)),  # tussen de kastjes: restje kabel en de afdruk ervan op de riem
    ((-0.130, -0.095), (-0.16, -0.07), (1.030, ZONE_TOP)),
    ((-0.095, -0.0525), (-0.16, -0.07), (1.030, 1.107)),  # riem en riemlus vooraan met de afdruk van een ring erop
]
ZONES_HEMD = [
    ((-0.20, -0.08), (-0.0095, 0.030), (1.1310, 1.345)),  # de strook waar de kabel in het hemd zat
    ((-0.20, -0.08), (-0.0095, 0.046), (1.2850, 1.345)),
]

WAAIER = 0.008  # langste ribbe van de strook in het armsgat
RIB = 0.0012  # gemiddelde ribbe van de driehoeken
AANLOOP = 0.008  # afstand waarover een klein hoogteverschil aan de rand verdwijnt
KLEURLOOP = 0.015  # afstand waarover het kleurverschil aan de rand overgaat in het gewone verschil tussen links en rechts
VAK = 0.055  # grootste maat van een UV-eiland van de vulling
TEXELS = 2000.0  # texels per meter in de vulling (de rest van het lichaam heeft er 1900)
MARGE = 4  # lege texels rond een eiland, aan elke kant

GEWICHTLOOP = 0.025  # afstand waarover het verschil in gewichten aan de rand overgaat in dat van de andere heup

# De batterij. K = Tools/Blender/lv01/kleren/batterij.py, die de vorm bouwt.
KAST_Z = 1.0335  # hoogte van het kader van de kast: de bovenkant hangt halverwege de riem
HELLING = 12  # zoveel graden mag de kast hoogstens voor- of achterover hangen om de heup te volgen
LUCHT = 0.0025  # tussen de rugplaat en de verste plooi of de riem
SLANG = np.array([(-0.147, -0.022, 1.135), (-0.146, -0.002, 1.170), (-0.146, 0.002, 1.215), (-0.152, 0.002, 1.262), (-0.162, 0.006, 1.300), (-0.166, 0.014, 1.340)])
LICHT = "LV01_licht_batterij"

# Puntparen: beeld, [(plek op de gespiegelde linkerkant, plek op de rechterkant), ...] in beeldpunten.
# Een beeld is (midden, halve breedte, draaiing, breedte, hoogte, schaal van de genoteerde beeldpunten).
PAREN_HEUP = [
    (((-0.06, 0, 1.075), 0.06, -5, 950, 950, 1.0), [
        ((280, 165), (432, 178)), ((400, 152), (558, 167)), ((393, 395), (560, 400)), ((388, 530), (545, 545)),
        ((450, 168), (610, 173)), ((450, 393), (610, 396)), ((100, 148), (250, 181)), ((450, 700), (610, 700))]),
    (((-0.1, 0, 1.05), 0.1, -90, 1000, 1000, 0.966), [
        ((467, 200), (365, 200)), ((380, 200), (285, 200)), ((460, 283), (355, 283)), ((650, 140), (650, 152)),
        ((200, 135), (150, 123)), ((600, 288), (600, 296)), ((200, 285), (150, 278)), ((630, 320), (612, 320)),
        ((612, 600), (618, 600)), ((610, 768), (620, 868)), ((262, 900), (275, 900)), ((450, 900), (450, 900)),
        ((450, 600), (450, 610))]),
    (((-0.12, 0, 0.985), 0.05, -60, 950, 950, 1.0), [
        ((600, 350), (600, 520)), ((900, 292), (900, 492)), ((500, 360), (505, 565)), ((700, 480), (700, 625)),
        ((500, 490), (520, 640)), ((700, 700), (700, 800)), ((392, 700), (412, 850))]),
    (((-0.1, 0, 1.05), 0.1, -145, 1000, 1000, 0.966), [
        ((250, 455), (250, 441)), ((215, 712), (178, 708)), ((80, 690), (50, 692)), ((100, 455), (85, 452)),
        ((536, 834), (512, 834)), ((250, 850), (240, 850))]),
]  # fmt: skip
PAREN_HEMD = [
    (((-0.12, 0.01, 1.25), 0.1, -90, 800, 1300, 0.625), [
        ((297, 275), (281, 290)), ((290, 400), (291, 400)), ((280, 500), (293, 500)), ((278, 600), (298, 600)),
        ((283, 690), (300, 690)), ((205, 223), (205, 246)), ((290, 238), (285, 272)), ((350, 225), (345, 247)),
        ((160, 208), (160, 213)), ((200, 206), (200, 224)), ((290, 212), (275, 240)), ((200, 717), (200, 712)),
        ((370, 720), (370, 718)), ((180, 350), (180, 350)), ((180, 550), (180, 550)), ((370, 350), (370, 350)),
        ((370, 550), (370, 550)), ((190, 591), (190, 573)), ((240, 588), (240, 570))]),
]  # fmt: skip


class Paden:
    def __init__(self, map_, batterij):
        self.map = os.path.abspath(map_)
        self.batterij = os.path.abspath(batterij)
        self.rig = os.path.join(self.map, "rig", "lichaam_rig_v1.blend")
        self.gewicht = os.path.join(self.map, "rig", "gewichten.npz")
        self.rigpunten = os.path.join(self.map, "rig", "werk", "punten.npz")
        self.labels = os.path.join(self.map, "delen", "labels_driehoek.npy")
        self.uit = os.path.join(self.map, "batterij")
        self.werk, self.beelden = os.path.join(self.uit, "werk"), os.path.join(self.uit, "beelden")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)
        self.blend, self.kaart = os.path.join(self.uit, "lichaam_v2.blend"), os.path.join(self.uit, "kaart.npz")

    def w(self, naam):
        return os.path.join(self.werk, naam)

    def lees(self, naam):
        return dict(np.load(self.w(naam + ".npz")))

    def cijfers(self, **deel):
        f = os.path.join(self.uit, "cijfers.json")
        c = json.load(open(f)) if os.path.exists(f) else {}
        c.update(deel)
        json.dump(c, open(f, "w"), indent=1, ensure_ascii=False)


# ================================================================ rekenhulp


def eenheid(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-20)


def las(co):
    """Nummer per punt; punten op exact dezelfde plek (UV-naden) krijgen hetzelfde nummer. Ook de eerste van elke groep."""
    s = np.ascontiguousarray(co.astype(np.float32) + 0.0).view(np.dtype((np.void, 12))).ravel()
    _, eerste, nummer = np.unique(s, return_index=True, return_inverse=True)
    return nummer.ravel(), eerste


def randen(t):
    """Gerichte randen (van, naar) en hun driehoek."""
    return np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), np.tile(np.arange(len(t)), 3)


def open_randen(t):
    """Gerichte randen die maar bij één driehoek horen."""
    e, f = randen(t)
    ok = e[:, 0] != e[:, 1]
    e, f = e[ok], f[ok]
    s = np.sort(e, 1)
    _, inv, tel = np.unique(s[:, 0].astype(np.int64) * (1 << 32) + s[:, 1], return_inverse=True, return_counts=True)
    m = tel[inv.ravel()] == 1
    return e[m], f[m]


def buren(t):
    """Paren driehoeken die een rand delen."""
    e, f = randen(t)
    s = np.sort(e, 1)
    k = s[:, 0].astype(np.int64) * (1 << 32) + s[:, 1]
    o = np.argsort(k, kind="stable")
    g = np.flatnonzero(k[o][1:] == k[o][:-1])
    return f[o[g]], f[o[g + 1]]


def stukken(i, j, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    return connected_components(coo_matrix((np.ones(len(i), np.int8), (i, j)), shape=(n, n)), directed=False)[1]


def vlaknormaal(co, t):
    return np.cross(co[t[:, 1]] - co[t[:, 0]], co[t[:, 2]] - co[t[:, 0]])


def puntnormaal(co, t, n=None):
    f = vlaknormaal(co, t)
    n = n or len(co)
    return eenheid(np.stack([np.bincount(t.ravel(), np.repeat(f[:, k], 3), n) for k in range(3)], 1))


def laplace(t, n):
    """Gelijke gewichten: L = I - gemiddelde van de buren."""
    from scipy.sparse import coo_matrix, diags, identity

    e, _ = randen(t)
    A = coo_matrix((np.ones(len(e)), e.T), shape=(n, n)).tocsr()
    A = ((A + A.T) > 0).astype(float)
    return (identity(n) - diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A).tocsr()


def uitlopen(t, n, vast, waarde, ver_weg, lengte):
    """Waarden op de punten `vast` die over `lengte` meter overgaan in `ver_weg` (per punt of één getal)."""
    from scipy.sparse import diags, identity
    from scipy.sparse.linalg import splu

    los = np.ones(n)
    los[vast] = 0
    g = np.unique(t)
    M = (identity(n) + diags(los * 4 * (lengte / RIB) ** 2) @ laplace(t, n)).tocsr()
    b = np.broadcast_to(np.asarray(ver_weg, float), (n, waarde.shape[1])).copy()
    b[vast] = waarde
    uit = np.zeros((n, waarde.shape[1]))
    uit[g] = splu(M[g][:, g].tocsc()).solve(b[g])
    return uit


def bol(co, t):
    import bpy  # noqa: F401  (mathutils komt met bpy mee)
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    boom = BVHTree.FromPolygons([Vector(v) for v in co.tolist()], t.tolist())

    def dichtst(p):
        q, f, d = np.empty((len(p), 3)), np.empty(len(p), int), np.empty(len(p))
        for k, v in enumerate(p.tolist()):
            plek, _, f[k], d[k] = boom.find_nearest(v)
            q[k] = plek
        return q, f, d

    dichtst.boom = boom
    return dichtst


def bary(q, a, b, c):
    v0, v1, v2 = b - a, c - a, q - a
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    n = np.maximum(d00 * d11 - d01 * d01, 1e-24)
    w1, w2 = np.clip((d11 * d20 - d01 * d21) / n, 0, 1), np.clip((d00 * d21 - d01 * d20) / n, 0, 1)
    w = np.stack([np.clip(1 - w1 - w2, 0, 1), w1, w2], 1)
    return w / w.sum(1, keepdims=True)


class Straal:
    """Straaltrekker: per beeldpunt de driehoek en de plek erin."""

    def __init__(self, co, t):
        from embreex import rtcore_scene
        from embreex.mesh_construction import TriangleMesh

        self.co, self.t = co, t
        self.scene = rtcore_scene.EmbreeScene()
        self._m = TriangleMesh(self.scene, co[t].astype(np.float32))

    def zicht(self, midden, half, az, b, h, el=0.0, weg_m=3.0):
        a, e = math.radians(az), math.radians(el)
        weg = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        re = np.array([math.cos(a), math.sin(a), 0.0])
        op, s = np.cross(weg, re), 2 * half / b
        X, Y = np.meshgrid((np.arange(b) + 0.5 - b / 2) * s, (h / 2 - np.arange(h) - 0.5) * s)
        O = (np.array(midden, float) + weg * weg_m + X[..., None] * re + Y[..., None] * op).reshape(-1, 3).astype(np.float32)
        r = self.scene.run(O, np.tile(-weg.astype(np.float32), (len(O), 1)), output=1)
        w = np.stack([1 - r["u"] - r["v"], r["u"], r["v"]], 1)
        return dict(f=r["primID"].reshape(h, b), w=w.reshape(h, b, 3), diep=r["tfar"].reshape(h, b), weg=weg, re=re, op=op)

    def binnenin(self, p, nr):
        """Ligt een punt in het lichaam? In drie van de vijf richtingen moet het eerste vlak met zijn achterkant geraakt worden."""
        stem = np.zeros(len(p), int)
        for h in np.arange(5) * 2 * np.pi / 5 + 0.3:
            r = np.array([math.cos(h), math.sin(h), 0.05])
            f = self.scene.run(p.astype(np.float32), np.tile(r.astype(np.float32), (len(p), 1)), output=1)["primID"]
            stem += (f >= 0) & (nr[f] @ r > 0)
        return stem >= 3

    def plek(self, z, x, y):
        f = z["f"][y, x]
        if f < 0:
            raise ValueError(f"beeldpunt {x},{y} raakt niets")
        return z["w"][y, x] @ self.co[self.t[f]]


# ================================================================ stap haal


def _haal(verz, veld, breedte, soort):
    a = np.empty(len(verz) * breedte, soort)
    verz.foreach_get(veld, a)
    return a.reshape(-1, breedte) if breedte > 1 else a


def stap_haal(p):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.rig)
    uv = {}
    for naam in ("lichaam", "hoofd", "robotarm"):
        me = bpy.data.objects["LV01_T_" + naam].data
        uv[naam] = _haal(me.uv_layers[0].data, "uv", 2, np.float32).reshape(-1, 3, 2)
    ob = bpy.data.objects["LV01_T_lichaam"]
    me = ob.data
    np.savez(p.w("mesh.npz"), co=_haal(me.vertices, "co", 3, np.float32), tri=_haal(me.loops, "vertex_index", 1, np.int32).reshape(-1, 3),
             uv=uv["lichaam"], uv_hoofd=uv["hoofd"], uv_arm=uv["robotarm"], cn=_haal(me.corner_normals, "vector", 3, np.float32).reshape(-1, 3, 3),
             lab=np.load(p.labels))  # fmt: skip
    for im in bpy.data.images:
        soort = im.name.split("_")[0]
        if soort in ("Color", "NormalGL", "ORM"):
            px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
            im.pixels.foreach_get(px)
            np.save(p.w(f"tex_{soort}.npy"), px.reshape(im.size[1], im.size[0], 4)[:, :, :3])  # rij 0 = onder, zoals v
            print(im.name, im.size[:], im.colorspace_settings.name, im.file_format, flush=True)


# ================================================================ stap vorm


def _in(c, zone):
    m = np.ones(len(c), bool)
    for k, (a, b) in enumerate(zone):
        m &= (c[:, k] > a) & (c[:, k] < b)
    return m


def weg_te_halen(co, t, lab):
    """Masker van de driehoeken die verdwijnen; `t` met gelaste punten."""
    from scipy.spatial import cKDTree

    c = co[t].mean(1)
    kast = (lab == BAT_V) | (lab == BAT_A) | ((lab == REST) & (c[:, 2] > KABELREST[0]) & (c[:, 2] < KABELREST[1]))
    weg = kast.copy()
    i, j = buren(t)
    kant = kast[i] != kast[j]
    zaad = c[np.unique(np.concatenate([i[kant], j[kant]]))]
    streek = np.flatnonzero(_in(c, ((-0.3, 0), (-0.3, 0.3), (0.9, ZONE_TOP))) & (lab != HUID))
    d, _ = cKDTree(zaad).query(c[streek], distance_upper_bound=RAND)
    weg[streek[np.isfinite(d)]] = True
    for z in ZONES_HEUP + ZONES_HEMD:
        weg |= _in(c, z)
    # Rafels: een driehoek volgt de meerderheid van haar buren.
    dicht = _in(c, ((-0.3, 0), (-0.3, 0.3), (0.9, 1.4)))
    m = dicht[i] & dicht[j]
    i, j = i[m], j[m]
    for _ in range(12):
        tel, som = np.zeros(len(t)), np.zeros(len(t))
        for a, b in ((i, j), (j, i)):
            np.add.at(tel, a, 1)
            np.add.at(som, a, weg[b])
        weg[(som >= 2) & (tel == 3)] = True
        weg[(som <= 1) & (tel == 3) & ~kast] = False
    # Losse flarden buiten het gat blijven staan, eilandjes erbinnen gaan mee.
    deel = stukken(i[~weg[i] & ~weg[j]], j[~weg[i] & ~weg[j]], len(t))
    s = np.flatnonzero(dicht & ~weg)
    maat = np.bincount(deel[s], minlength=len(t))
    raakt = np.zeros(len(t), bool)
    k = weg[i] != weg[j]
    raakt[np.unique(np.concatenate([deel[i[k & ~weg[i]]], deel[j[k & ~weg[j]]]]))] = True
    weg[s[(maat[deel[s]] < 400) & raakt[deel[s]]]] = True
    weg = _zonder_knopen(t, weg, True)
    # Een los gaatje naast het grote gat, zonder kast erin, is niet nodig: die stof blijft.
    m = weg[i] & weg[j]
    deel = stukken(i[m], j[m], len(t))
    maat, vol = np.bincount(deel[weg], minlength=len(t)), np.bincount(deel[weg & kast], minlength=len(t))
    weg &= ~((maat[deel] < 400) & (vol[deel] == 0))
    return weg, kast


def _zonder_knopen(t, masker, groei):
    """Zorgt dat de grens van `masker` in elk punt maar één keer langskomt (anders is een rand geen gewone lus)."""
    m = masker.copy()
    for _ in range(50):
        e, _ = open_randen(t[~m] if groei else t[m])
        if not len(e):
            break
        pt, tel = np.unique(e[:, 0], return_counts=True)
        # alleen punten waar ook het masker aan raakt
        dubbel = pt[tel > 1]
        dubbel = dubbel[np.isin(dubbel, t[masker | m])]
        raak = np.isin(t, dubbel).any(1) & (~m if groei else m)
        if not raak.any():
            break
        m[raak] = groei
    return m


def lussen(e):
    """Verdeelt gerichte randen in gesloten lussen en open ketens; geeft lijsten van punten en of ze gesloten zijn."""
    volg = dict(zip(e[:, 0].tolist(), e[:, 1].tolist()))
    assert len(volg) == len(e), "een punt komt twee keer voor in de rand"
    eind = set(volg.values())
    uit, gedaan = [], set()
    for start in sorted(set(volg) - eind) + sorted(volg):
        if start in gedaan:
            continue
        rij, q = [start], start
        gedaan.add(start)
        while q in volg:
            q = volg[q]
            if q == start:
                break
            rij.append(q)
            gedaan.add(q)
        uit.append((rij, q == start))
    return uit


def leg_op(co_m, t_m, co_r, t_r, zicht_r, paren, rand_r, volgen, rondes, ver):
    """Vervormt de gespiegelde linkerkant zodat ze op de rechterkant ligt. `zicht_r` = de rechterkant zonder
    alleen de kastjes, waarop de puntparen gekozen zijn; `volgen` = punten die mogen trekken."""
    from scipy.interpolate import RBFInterpolator
    from scipy.sparse import diags
    from scipy.sparse.linalg import splu

    A, B = [], []
    van, naar = Straal(co_m, t_m), Straal(*zicht_r)
    for (midden, half, az, b, h, schaal), lijst in paren:
        zm, zr = van.zicht(midden, half, az, b, h), naar.zicht(midden, half, az, b, h)
        for a, c in lijst:
            A.append(van.plek(zm, int(a[0] / schaal), int(a[1] / schaal)))
            B.append(naar.plek(zr, int(c[0] / schaal), int(c[1] / schaal)))
    A, B = np.array(A), np.array(B)
    if np.linalg.norm(B - A, axis=1).max() > 0.045:
        raise ValueError(f"puntpaar mist: {A[np.linalg.norm(B - A, axis=1) > 0.045]} {B[np.linalg.norm(B - A, axis=1) > 0.045]}")
    print("  puntparen", len(A), "verschuiving mm", np.round(np.percentile(np.linalg.norm(B - A, axis=1), [50, 100]) * 1e3, 1), flush=True)
    x0 = co_m + RBFInterpolator(A, B - A, kernel="thin_plate_spline", smoothing=2e-4)(co_m)
    L = laplace(t_m, len(x0))
    LL = (L.T @ L).tocsc()
    zoek, nr = bol(co_r, t_r), eenheid(vlaknormaal(co_r, t_r))
    is_rand = np.zeros(len(co_r), bool)
    is_rand[rand_r] = True
    d = np.zeros_like(x0)
    for stijf in rondes:
        x = x0 + d
        n = puntnormaal(x, t_m)
        q, f, afst = zoek(x)
        w = bary(q, *(co_r[t_r[f, k]] for k in range(3)))
        op_rand = ((w * is_rand[t_r[f]]).sum(1)) > 0.999
        ok = (afst < ver) & ~op_rand & ((n * nr[f]).sum(1) > 0.4) & volgen
        # vooral langs de normaal trekken: zo glijdt de stof, en blijven naden en randen waar de paren ze legden
        r = q - x
        langs = (r * nr[f]).sum(1, keepdims=True) * nr[f]
        doel = d + langs + 0.35 * (r - langs)
        W = diags(ok.astype(float) + 1e-5)
        d = splu((W + stijf * LL).tocsc()).solve(W @ np.where(ok[:, None], doel, d))
        rest = np.linalg.norm(x0 + d - q, axis=1)[ok]
        print(f"  stijfheid {stijf}: {ok.sum()} punten trekken, afstand mm mediaan {np.median(rest)*1e3:.2f}, 95% {np.percentile(rest, 95)*1e3:.2f}", flush=True)
    return x0 + d


def rits(R, P, xR, xP, dicht):
    """Strook driehoeken tussen rand R (van het lichaam) en rand P (van de vulling), kortste som van dwarsranden."""
    P = P[::-1]  # nu lopen beide dezelfde kant op
    if dicht:
        D = np.linalg.norm(xR[R][:, None] - xP[P][None], axis=2)
        a, b = np.unravel_index(D.argmin(), D.shape)
        R, P = R[a:] + R[: a + 1], P[b:] + P[: b + 1]
    D = np.linalg.norm(xR[R][:, None] - xP[P][None], axis=2)
    D = D**2
    n, m = D.shape
    K = np.full((n, m), np.inf)
    K[0, 0] = 0
    stap = np.zeros((n, m), bool)  # True: vorige was (i-1, j)
    for i in range(n):
        for j in range(m):
            if i and K[i - 1, j] + D[i, j] < K[i, j]:
                K[i, j], stap[i, j] = K[i - 1, j] + D[i, j], True
            if j and K[i, j - 1] + D[i, j] < K[i, j]:
                K[i, j], stap[i, j] = K[i, j - 1] + D[i, j], False
    t, i, j = [], n - 1, m - 1
    while i or j:
        if stap[i, j]:
            t.append((("R", R[i]), ("R", R[i - 1]), ("P", P[j])))
            i -= 1
        else:
            t.append((("P", P[j - 1]), ("P", P[j]), ("R", R[i])))
            j -= 1
    return t[::-1]


def vul(naam, co, t, lab, weg, kast, bron, paren, zone_r, volg_r, z_hoogst, delen_r, rondes, ver, top_open=False):
    """Vult de gaten binnen `zone_r`. Punten en driehoeken gelast. Geeft nieuwe punten, driehoeken en hun afkomst links."""
    c = co[t].mean(1)
    # Linkerkant, gespiegeld: omloop omdraaien zodat de buitenkant buiten blijft.
    im = np.flatnonzero(bron)
    pm, tm = np.unique(t[im][:, ::-1], return_inverse=True)
    tm = tm.reshape(-1, 3)
    # Alleen het grootste stuk: losse flarden horen niet bij de stof.
    i, j = buren(tm)
    deel = stukken(i, j, len(tm))
    groot = deel == np.bincount(deel).argmax()
    im, tm = im[groot], tm[groot]
    pm2, tm = np.unique(tm, return_inverse=True)
    pm, tm = pm[pm2], tm.reshape(-1, 3)
    xm = co[pm] * SPIEGEL
    # Rechterkant zoals ze overblijft, rond het gat.
    ir = np.flatnonzero(_in(c, zone_r) & ~weg & np.isin(lab, delen_r))
    pr, tr = np.unique(t[ir], return_inverse=True)
    tr = tr.reshape(-1, 3)
    xr = co[pr].astype(float)
    # Rand die door het weghalen ontstond: open na, niet open voor, en binnen de zone.
    na, _ = open_randen(t[~weg])
    voor, _ = open_randen(t)
    oud = set(map(tuple, voor.tolist()))
    nieuw = np.array([e for e in na.tolist() if tuple(e) not in oud])
    nieuw = nieuw[np.isin(nieuw, pr).all(1)]
    rand_r = np.searchsorted(pr, np.unique(nieuw))
    print(naam, len(tm), "driehoeken links,", len(nieuw), "nieuwe randen rond het gat", flush=True)
    x = leg_op(xm, tm, xr, tr, (co, t[~kast & (lab != HUID)]), paren, rand_r, volg_r(xm), rondes, ver)
    # Binnen het gat: het dichtste punt van de overgebleven stof ligt op de nieuwe rand.
    is_rand = np.zeros(len(xr), bool)
    is_rand[rand_r] = True
    q, f, d = bol(xr, tr)(x)
    w = bary(q, *(xr[tr[f, k]] for k in range(3)))
    binnen = ((w * is_rand[tr[f]]).sum(1) > 0.999) & (d > 0.0007) & (x[:, 2] < z_hoogst)
    houd = binnen[tm].all(1)
    i, j = buren(tm)
    m = houd[i] & houd[j]
    deel = stukken(i[m], j[m], len(tm))
    maat = np.bincount(deel[houd], minlength=len(tm))
    houd &= maat[deel] > 1500
    # Gaatjes binnen de vulling horen erbij.
    m = ~houd[i] & ~houd[j]
    deel = stukken(i[m], j[m], len(tm))
    maat = np.bincount(deel[~houd], minlength=len(tm))
    open_m, vlak_m = open_randen(tm)
    aan_rand = np.zeros(len(tm), bool)
    aan_rand[deel[vlak_m]] = True
    houd |= (maat[deel] < 1500) & ~aan_rand[deel]
    houd = _zonder_knopen(tm, houd, False)
    # Aansluiten.
    kP, _ = open_randen(tm[houd])
    eigen = set(map(tuple, open_m.tolist()))
    if top_open:  # bovenaan ligt het armsgat: daar blijft de rand open, zoals ernaast
        kP = kP[(x[kP, 2] < z_hoogst - 0.0025).any(1)]
    ketP = lussen(np.array([e for e in kP.tolist() if tuple(e) not in eigen]))
    ketP = [k for k in ketP if len(k[0]) > 20]
    ketR = lussen(np.searchsorted(pr, nieuw))
    print("  randen lichaam", [(len(a), b) for a, b in ketR], "vulling", [(len(a), b) for a, b in ketP], "driehoeken", int(houd.sum()), flush=True)
    # Het laatste hoogteverschil met de stof ernaast loopt over een centimeter uit.
    kant = np.unique(np.concatenate([a for a, _ in ketP]))
    n_r = puntnormaal(xr, tr)
    n_q = eenheid((w[kant][:, :, None] * n_r[tr[f[kant]]]).sum(1))
    hoog = np.clip(((q[kant] - x[kant]) * n_q).sum(1), -ver, ver)
    print("  hoogteverschil aan de rand, mm: mediaan %.2f, 95%% %.2f" % tuple(np.percentile(abs(hoog), [50, 95]) * 1e3), flush=True)
    binnenin = np.unique(tm[houd])
    x = x.copy()
    x[binnenin] += uitlopen(tm[houd], len(x), kant, hoog[:, None] * n_q, 0.0, AANLOOP)[binnenin]
    strook = []
    for R, dicht in ketR:
        mid = xr[R].mean(0)
        k = min(range(len(ketP)), key=lambda k: (ketP[k][1] != dicht, np.linalg.norm(x[ketP[k][0]].mean(0) - mid)))
        rij = rits(R, ketP[k][0], xr, x, dicht)
        if top_open:  # in het armsgat houdt de huid van het lichaam op: daar geen waaier over de opening spannen
            plek = [np.array([xr[q] if w == "R" else x[q] for w, q in v]) for v in rij]
            rij = [v for v, d in zip(rij, plek) if d[:, 2].min() < 1.30 or np.linalg.norm(d - np.roll(d, 1, 0), axis=1).max() < WAAIER]
            print("  uit de waaier in het armsgat:", len(plek) - len(rij), "driehoeken", flush=True)
        strook += rij
    return dict(x=x, xm=xm, pm=pm, tm=tm, im=im, houd=houd, pr=pr, strook=strook)


def stap_vorm(p):
    z = p.lees("mesh")
    co0, tri, lab = z["co"], z["tri"], z["lab"]
    nummer, eerste = las(co0)
    co, t = co0[eerste].astype(float), nummer[tri]
    c = co[t].mean(1)
    weg, kast = weg_te_halen(co, t, lab)
    print("weg", int(weg.sum()), "waarvan kast en kabelrest", int((kast & weg).sum()), "blijft staan van kast", int((kast & ~weg).sum()), flush=True)
    heup = vul("heup", co, t, lab, weg, kast, _in(c, ((0.02, 0.30), (-0.2, 0.2), (0.93, 1.135))) & (lab != HUID), PAREN_HEUP,
               ((-0.30, -0.015), (-0.2, 0.2), (0.90, 1.1215)), lambda x: x[:, 2] < 1.128, ZONE_TOP + 0.0005, STOF, (400, 100, 30, 10), 0.006)  # fmt: skip
    hemd = vul("hemd", co, t, lab, weg, kast, _in(c, ((0.06, 0.1845), (-0.09, 0.11), (1.105, 1.362))), PAREN_HEMD,
               ((-0.30, -0.06), (-0.08, 0.10), (1.1215, 1.40)), lambda x: x[:, 2] > 1.118, 1.345, STOF + (HUID,), (400, 100, 30, 10, 4, 2), 0.010, True)  # fmt: skip
    np.save(p.w("weg.npy"), weg)
    import pickle

    pickle.dump(dict(heup=heup, hemd=hemd), open(p.w("vulling.pkl"), "wb"))


def samenvoegen(p):
    """Alle nieuwe driehoeken van heup en hemd in één lijst. Punten: 0..P-1 zijn gelaste punten van het lichaam, daarna
    de punten van de vulling. Per driehoek ook de driehoek links waar kleur en vorm vandaan komen (-1 voor de strook)."""
    import pickle

    v = pickle.load(open(p.w("vulling.pkl"), "rb"))
    z = p.lees("mesh")
    nummer, eerste = las(z["co"])
    co = z["co"][eerste].astype(float)
    n = len(co)
    punten, driehoek, bron, soort, bron_punt = [co], [], [], [], []
    links = {}
    for s, (naam, d) in enumerate(v.items()):
        driehoek.append(d["tm"][d["houd"]] + n)
        bron.append(np.flatnonzero(d["houd"]))
        st = np.array([[d["pr"][k] if w == "R" else k + n for w, k in rij] for rij in d["strook"]])
        driehoek.append(st)
        bron.append(np.full(len(st), -1))
        soort += [s] * (len(driehoek[-1]) + len(driehoek[-2]))
        punten.append(d["x"])
        bron_punt.append(d["pm"])
        n += len(d["x"])
        links[s] = d
    return np.concatenate(punten), np.concatenate(driehoek), np.concatenate(bron), np.array(soort), links, np.concatenate(bron_punt), len(co), nummer, z


# ================================================================ stap textuur


def vlek(uv, vorm, marge=0):
    """Masker van driehoeken (n x 3 x 2, in beeldpunten) op een beeld van `vorm` (hoog, breed); rij = v."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import binary_dilation

    im = Image.new("1", (vorm[1], vorm[0]))
    d = ImageDraw.Draw(im)
    for t in uv.reshape(-1, 6).tolist():
        d.polygon(t, fill=1, outline=1)
    m = np.array(im)
    return binary_dilation(m, np.ones((3, 3)), marge) if marge else m


def lscm(x, t):
    """Hoekgetrouw uitvouwen; geeft uv per punt in meter."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import splu

    a, b, c = (x[t[:, k]] for k in range(3))
    e1 = eenheid(b - a)
    n = np.cross(b - a, c - a)
    opp2 = np.linalg.norm(n, axis=1) + 1e-14
    e2 = np.cross(eenheid(n), e1)
    px = np.stack([np.zeros(len(t)), ((b - a) * e1).sum(1), ((c - a) * e1).sum(1)], 1)
    py = np.stack([np.zeros(len(t)), np.zeros(len(t)), ((c - a) * e2).sum(1)], 1)
    W = np.stack([px[:, 2] - px[:, 1] + 1j * (py[:, 2] - py[:, 1]), px[:, 0] - px[:, 2] + 1j * (py[:, 0] - py[:, 2]), px[:, 1] - px[:, 0] + 1j * (py[:, 1] - py[:, 0])], 1)
    W /= np.sqrt(opp2)[:, None]
    M = coo_matrix((W.ravel(), (np.repeat(np.arange(len(t)), 3), t.ravel())), shape=(len(t), len(x))).tocsc()
    ver = np.linalg.norm(x - x.mean(0), axis=1).argmax()
    p = [int(ver), int(np.linalg.norm(x - x[ver], axis=1).argmax())]
    vast = np.array([0, np.linalg.norm(x[p[0]] - x[p[1]])], complex)
    los = np.setdiff1d(np.arange(len(x)), p)
    A, B = M[:, los], M[:, p]
    AH = A.conj().T
    u = np.empty(len(x), complex)
    u[p] = vast
    u[los] = splu((AH @ A).tocsc()).solve(-(AH @ (B @ vast)))
    uv = np.stack([u.real, u.imag], 1)
    d1, d2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    if det.sum() < 0:
        uv[:, 1] *= -1
        det = -det
    rek = det / opp2
    schaal = np.sqrt(opp2.sum() / np.abs(det).sum())
    return uv * schaal, int((det <= 0).sum()), np.percentile(np.sqrt(np.maximum(rek, 0)) * schaal, [1, 50, 99])


def eilanden(x, t, soort, riem):
    """Verdeelt de vulling in stukken van hoogstens VAK, met de riem apart."""
    c = x[t].mean(1)
    s = np.where(soort == 0, 0.135 * np.arctan2(c[:, 0] + 0.02, -c[:, 1]), c[:, 1])
    vak = np.zeros(len(t), int)
    for k in np.unique(soort):
        m = soort == k
        for as_ in (s, c[:, 2]):
            laag, hoog = as_[m].min(), as_[m].max()
            aantal = max(1, math.ceil((hoog - laag) / VAK))
            vak[m] = vak[m] * 20 + np.minimum(((as_[m] - laag) / (hoog - laag) * aantal).astype(int), aantal - 1)
    vak = (vak * 2 + riem) * 2 + soort
    i, j = buren(t)
    while True:
        m = vak[i] == vak[j]
        deel = stukken(i[m], j[m], len(t))
        maat = np.bincount(deel)
        klein = np.flatnonzero((maat > 0) & (maat < 500))
        if not len(klein):
            break
        # het kleinste snippertje gaat op in de buur met de langste grens
        q = klein[maat[klein].argmin()]
        a, b = (deel[i] == q) & (deel[j] != q), (deel[j] == q) & (deel[i] != q)
        naast = np.concatenate([vak[j[a]], vak[i[b]]])
        if not len(naast):
            break
        vak[deel == q] = np.bincount(naast).argmax()
    return np.unique(deel, return_inverse=True)[1]


def splits(x, t, f):
    """Deelt een eiland in twee groepen naar plek en richting, en geeft de samenhangende stukken."""
    from scipy.cluster.vq import kmeans2

    d = np.c_[x[t[f]].mean(1), eenheid(vlaknormaal(x, t[f])) * 0.015]
    a = np.linalg.norm(d - d.mean(0), axis=1).argmax()
    b = np.linalg.norm(d - d[a], axis=1).argmax()
    _, g = kmeans2(d, d[[a, b]], iter=30, minit="matrix")
    i, j = buren(t[f])
    for _ in range(20):
        m = g[i] == g[j]
        deel = stukken(i[m], j[m], len(f))
        klein = np.bincount(deel)[deel] < 60  # snippers gaan naar de andere groep
        if not klein.any() or klein.all():
            break
        g = np.where(klein, 1 - g, g)
    return [f[deel == k] for k in range(deel.max() + 1)]


def halveer(x, t, f):
    """Deelt een lang, smal eiland op de helft van zijn lengte, in samenhangende stukken."""
    d = x[t[f]].mean(1)
    as_ = np.linalg.svd(d - d.mean(0), full_matrices=False)[2][0]
    g = d @ as_ > np.median(d @ as_)
    i, j = buren(t[f])
    m = g[i] == g[j]
    deel = stukken(i[m], j[m], len(f))
    return [f[deel == k] for k in range(deel.max() + 1)]


def bilineair(tex, uv):
    """Kleur uit `tex` (rij 0 = v 0) op uv."""
    N = tex.shape[0]
    q = uv * N - 0.5
    i = np.floor(q).astype(int)
    f = (q - i)[:, :, None]
    h = lambda dx, dy: tex[np.clip(i[:, 1] + dy, 0, N - 1), np.clip(i[:, 0] + dx, 0, N - 1)]
    return (h(0, 0) * (1 - f[:, 0]) + h(1, 0) * f[:, 0]) * (1 - f[:, 1]) + (h(0, 1) * (1 - f[:, 0]) + h(1, 1) * f[:, 0]) * f[:, 1]


def raakvlak(x, t, uv, hoek):
    """dP/du en dP/dv per punt van `hoek` (nummer per driehoekshoek), gemiddeld over de driehoeken eromheen."""
    e1, e2 = x[t[:, 1]] - x[t[:, 0]], x[t[:, 2]] - x[t[:, 0]]
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    det = np.where(np.abs(det) < 1e-14, 1e-14, det)[:, None]
    T, B = eenheid((e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det), eenheid((e2 * d1[:, :1] - e1 * d2[:, :1]) / det)
    g = np.linalg.norm(np.cross(e1, e2), axis=1)
    som = lambda v: np.stack([np.bincount(hoek.ravel(), np.repeat(v[:, k] * g, 3), hoek.max() + 1) for k in range(3)], 1)
    return som(T), som(B)


def stelsel(T, B, N):
    N = eenheid(N)
    T = eenheid(T - (T * N).sum(1, keepdims=True) * N)
    B = eenheid(B - (B * N).sum(1, keepdims=True) * N)
    return T, B, N


def stap_textuur(p):
    from scipy.ndimage import distance_transform_edt
    from scipy.signal import fftconvolve

    x, t, bron, soort, links, bron_punt, P, nummer, z = samenvoegen(p)
    weg = np.load(p.w("weg.npy"))
    tri, uv0, lab = z["tri"], z["uv"].astype(float), z["lab"]
    tex = {n: np.load(p.w(f"tex_{n}.npy")) for n in ("Color", "NormalGL", "ORM")}
    N = tex["Color"].shape[0]
    # Voor elke nieuwe driehoek de linkerdriehoek; de strook krijgt de dichtste.
    zoek = {s: bol(d["x"], d["tm"]) for s, d in links.items()}
    lb = np.empty(len(t), int)
    midden = x[t].mean(1)
    for s, d in links.items():
        m = (soort == s) & (bron < 0)
        q, f, _ = zoek[s](midden[m])
        lb[m] = lab[d["im"][f]]
        m = (soort == s) & (bron >= 0)
        lb[m] = lab[d["im"][bron[m]]]
    lb[(soort == 0) & ~np.isin(lb, (RIEM, BROEK))] = RIEM
    lb[(soort == 1) & (lb != HUID)] = HEMD
    deel = eilanden(x, t, soort, lb == RIEM)
    # Uitvouwen.
    uv, hoek = np.empty((len(t), 3, 2)), np.empty((len(t), 3), int)
    telpunt, afkomst, kaarten = 0, [], []

    def vouw(wacht, dwing=False):
        """Vouwt eilanden uit en deelt wat omslaat; met `dwing` deelt hij het eerste eiland altijd."""
        nonlocal telpunt
        while wacht:
            f = wacht.pop(0)
            k = len(kaarten)
            pt, tk = np.unique(t[f], return_inverse=True)
            tk = tk.reshape(-1, 3)
            q, om, rek = lscm(x[pt], tk)
            if dwing or (om > 0.004 * len(f) or rek[0] < 0.35 or rek[2] > 1.8) and len(f) > 200:  # een omgeslagen rand: in tweeën, naar de kant die ze op kijkt
                delen_ = halveer(x, t, f) if dwing else splits(x, t, f)
                if len(delen_) > 1:
                    wacht += delen_
                    dwing = False
                    continue
                if dwing:
                    raise RuntimeError("eiland past niet en laat zich niet delen")
            q = q * TEXELS
            # smalste omhullende rechthoek langs de assen
            beste = min(np.linspace(0, np.pi / 2, 46), key=lambda h: np.prod(np.ptp(q @ np.array([[np.cos(h), -np.sin(h)], [np.sin(h), np.cos(h)]]), axis=0)))
            q = q @ np.array([[np.cos(beste), -np.sin(beste)], [np.sin(beste), np.cos(beste)]])
            q -= q.min(0)
            kaarten.append((f, q, tk))
            hoek[f] = tk + telpunt
            afkomst.append(pt)
            telpunt += len(pt)
            print(f"  eiland {k}: {len(f)} driehoeken, {np.ptp(q, axis=0).round()} texels, omgeklapt {om}, schaal 1/50/99% {rek.round(2)}", flush=True)

    vouw([np.flatnonzero(deel == k) for k in range(deel.max() + 1)])
    # Vrije plek zoeken op een kwart van de resolutie.
    K = 4
    vol = np.zeros((N, N), bool)
    for u in (uv0[~weg], z["uv_hoofd"], z["uv_arm"]):
        vol |= vlek(u * N, (N, N))
    from scipy.ndimage import binary_dilation

    vol = binary_dilation(vol, np.ones((3, 3)), MARGE)
    print("  atlas gevuld", round(float(vol.mean()), 3), flush=True)
    grof = vol.reshape(N // K, K, N // K, K).any((1, 3))
    grof[[0, -1]] = grof[:, [0, -1]] = True
    grootte = lambda k: -np.prod(np.ptp(kaarten[k][1], axis=0))
    rij_ = sorted(range(len(kaarten)), key=grootte)
    while rij_:
        k = rij_.pop(0)
        f, q, tk = kaarten[k]
        beste = None
        for draai in range(0, 180, 15):
            h = np.radians(draai)
            r = q @ np.array([[np.cos(h), -np.sin(h)], [np.sin(h), np.cos(h)]])
            r = r - r.min(0) + MARGE + 1
            b, hg = (np.ceil((r.max(0) + MARGE + 1) / K).astype(int) * K).tolist()
            m = vlek(r[tk], (hg, b), MARGE).reshape(hg // K, K, b // K, K).any((1, 3))
            druk = fftconvolve(grof.astype(np.float32), m[::-1, ::-1].astype(np.float32), "valid")
            vrij = np.argwhere(druk < 0.5)
            if not len(vrij):
                continue
            # krapste plek: zoveel mogelijk gevulde texels vlak eromheen
            m2 = binary_dilation(np.pad(m, 3), np.ones((3, 3)), 3)
            grof2 = np.pad(grof, 3, constant_values=True).astype(np.float32)
            krap = fftconvolve(grof2, m2[::-1, ::-1].astype(np.float32), "valid")[vrij[:, 0], vrij[:, 1]] / m2.sum()
            i = krap.round(4).argmax()
            if beste is None or krap[i] > beste[0]:
                beste = (krap[i], vrij[i], r, m)
        if beste is None:
            print(f"  geen plek voor eiland {k}: in tweeën", flush=True)
            n = len(kaarten)
            vouw([f], True)
            rij_ = sorted(rij_ + list(range(n, len(kaarten))), key=grootte)
            continue
        _, (rij, kol), r, m = beste
        grof[rij : rij + m.shape[0], kol : kol + m.shape[1]] |= m
        r = r + np.array([kol, rij]) * K
        uv[f] = r[tk] / N
    in_gebruik, plat = np.unique(hoek, return_inverse=True)  # een eiland dat alsnog gedeeld is, laat nummers achter
    hoek, afkomst = plat.reshape(-1, 3), np.concatenate(afkomst)[in_gebruik]
    # Rasteren: per texel de driehoek en de plek erin.
    vlak, wbar = np.full((N, N), -1), np.zeros((N, N, 3), np.float32)
    for k, u in enumerate(uv * N - 0.5):
        a, b = np.floor(u.min(0)).astype(int), np.ceil(u.max(0)).astype(int) + 1
        X, Y = np.meshgrid(np.arange(a[0], b[0]), np.arange(a[1], b[1]))
        d1, d2 = u[1] - u[0], u[2] - u[0]
        det = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(det) < 1e-12:
            continue
        rx, ry = X - u[0, 0], Y - u[0, 1]
        w1, w2 = (rx * d2[1] - ry * d2[0]) / det, (ry * d1[0] - rx * d1[1]) / det
        m = (w1 >= -1e-6) & (w2 >= -1e-6) & (w1 + w2 <= 1 + 1e-6)
        vlak[Y[m], X[m]] = k
        wbar[Y[m], X[m]] = np.stack([1 - w1[m] - w2[m], w1[m], w2[m]], 1)
    rij, kol = np.nonzero(vlak >= 0)
    F, W = vlak[rij, kol], wbar[rij, kol].astype(float)
    print("  texels", len(F), flush=True)
    # Plek op de linkerkant.
    plek = (x[t[F]] * W[:, :, None]).sum(1)
    n_nieuw = _normaal_nieuw(x, t, P, z, nummer, weg)
    Nn = eenheid((n_nieuw[t[F]] * W[:, :, None]).sum(1))
    Tn, Bn = raakvlak(x, t, uv, hoek)
    Tn, Bn = ((v[hoek[F]] * W[:, :, None]).sum(1) for v in (Tn, Bn))
    nieuw = {n: np.empty((len(F), 3)) for n in tex}
    for s, d in links.items():
        uvm = uv0[d["im"]][:, ::-1]
        hoekm = tri[d["im"]][:, ::-1]
        _, hm = np.unique(hoekm, return_inverse=True)
        hm = hm.reshape(-1, 3)
        Ts, Bs = raakvlak(d["x"], d["tm"], uvm, hm)
        m = np.flatnonzero(soort[F] == s)
        fm, wm = bron[F[m]].copy(), W[m].copy()
        los = np.flatnonzero(fm < 0)
        q, f, _ = zoek[s](plek[m[los]])
        fm[los] = f
        wm[los] = bary(q, *(d["x"][d["tm"][f, k]] for k in range(3)))
        u = (uvm[fm] * wm[:, :, None]).sum(1)
        for n in ("Color", "ORM"):
            nieuw[n][m] = bilineair(tex[n], u)
        nt = bilineair(tex["NormalGL"], u) * 2 - 1
        T, B, Nr = stelsel((Ts[hm[fm]] * wm[:, :, None]).sum(1), (Bs[hm[fm]] * wm[:, :, None]).sum(1), Nn[m])
        w = eenheid(T * nt[:, :1] + B * nt[:, 1:2] + Nr * nt[:, 2:])
        T, B, Nr = stelsel(Tn[m], Bn[m], Nn[m])
        nieuw["NormalGL"][m] = eenheid(np.stack([(w * T).sum(1), (w * B).sum(1), (w * Nr).sum(1)], 1)) * 0.5 + 0.5
        # Kleurverschil langs de rand: gemiddelde over de stof net buiten het gat, rechts min links op dezelfde plek.
        from scipy.spatial import cKDTree

        rand = np.unique(t[(soort == s) & (bron < 0)])
        rand = rand[rand < P]
        tl = nummer[tri]
        dicht = np.flatnonzero(~weg & np.isin(lab, (HEMD, HUID) if s else (RIEM, BROEK)) & _in(x[tl[:, 0]], ((-0.3, 0), (-0.25, 0.2), (0.9, 1.4))))
        mid = x[tl[dicht]].mean(1)
        kd, _ = cKDTree(x[rand]).query(mid, distance_upper_bound=0.006)
        dicht, mid = dicht[np.isfinite(kd)], mid[np.isfinite(kd)]
        q, f, _ = zoek[s](mid)
        wb = bary(q, *(d["x"][d["tm"][f, k]] for k in range(3)))
        kr = {n: bilineair(tex[n], uv0[dicht].mean(1)) - bilineair(tex[n], (uvm[f] * wb[:, :, None]).sum(1)) for n in ("Color", "ORM")}
        groep = np.where(lab[d["im"][f]] == lab[dicht], lab[dicht], -1)
        lab_rand = np.full(len(x), -1)
        lab_rand[t[soort == s]] = lb[soort == s][:, None]
        paren_d, paren = cKDTree(mid).query(x[rand], 60)
        dichtbij = np.exp(-((paren_d / 0.0015) ** 2)) + 1e-6
        for n in ("Color", "ORM"):
            midden_ = {g: np.median(kr[n][groep == g], 0) if (groep == g).sum() > 50 else np.zeros(3) for g in np.unique(lb[soort == s])}
            print("  kleurverschil", n, {int(g): (v * 255).round(1).tolist() for g, v in midden_.items()}, flush=True)
            ver = np.zeros((len(x), 3))
            for g, v in midden_.items():
                ver[lab_rand == g] = v
            mee = (groep[paren] == lab_rand[rand][:, None]) * dichtbij
            som = mee.sum(1, keepdims=True)
            waarde = np.where(som > 0, (kr[n][paren] * mee[:, :, None]).sum(1) / np.maximum(som, 1e-9), ver[rand])
            o = uitlopen(t[soort == s], len(x), rand, waarde, ver, KLEURLOOP)
            nieuw[n][m] += (o[t[F[m]]] * W[m][:, :, None]).sum(1)
    # Schrijven, met een randje eromheen zodat het filteren geen vreemde texels ziet.
    eigen = vlak >= 0
    blok = binary_dilation(eigen, np.ones((3, 3)), MARGE)
    dichtst = distance_transform_edt(~eigen, return_distances=False, return_indices=True)
    for n in tex:
        beeld = tex[n].copy()
        beeld[rij, kol] = np.clip(nieuw[n], 0, 1)
        r2, k2 = np.nonzero(blok & ~eigen & ~vol)
        beeld[r2, k2] = beeld[dichtst[0][r2, k2], dichtst[1][r2, k2]]
        np.save(p.w(f"nieuw_{n}.npy"), np.round(beeld * 255).astype(np.uint8))
        buiten = (np.round(beeld * 255) != np.round(tex[n] * 255)).any(2)
        assert not (buiten & vol).any(), "een texel van het bestaande lichaam is veranderd"
    np.savez(p.w("nieuw.npz"), uv=uv.astype(np.float32), hoek=hoek, afkomst=afkomst, lab=lb.astype(np.int8), x=x, t=t, bron=bron, soort=soort, n=n_nieuw)


def _normaal_nieuw(x, t, P, z, nummer, weg):
    """Normaal per punt van de vulling; op de rand die van het lichaam, zodat het licht doorloopt."""
    n = puntnormaal(x, np.concatenate([t, nummer[z["tri"]][~weg]]), len(x))
    f = np.flatnonzero(~weg)
    h = nummer[z["tri"][f]].ravel()
    rand = np.unique(t)
    rand = rand[rand < P]
    m = np.isin(h, rand)
    cn = z["cn"][f].reshape(-1, 3)[m]
    som = np.stack([np.bincount(h[m], cn[:, k], P) for k in range(3)], 1)
    n[rand] = eenheid(som[rand])
    return n


# ================================================================ stap gewichten


def _rig():
    sys.path.insert(0, HIER)
    sys.dont_write_bytecode = True
    import lichaam_rig

    return lichaam_rig


def stap_gewichten(p):
    """De gespiegelde gewichten van de linkerkant, met het verschil langs de rand dat over GEWICHTLOOP uitloopt."""
    R = _rig()
    x, t, bron, soort, links, bron_punt, P, nummer, z = samenvoegen(p)
    g = np.load(p.gewicht)
    namen = g["botnamen"].tolist()
    eerste = las(z["co"])[1]

    def vol(pt):
        W = np.zeros((len(pt), len(namen)))
        i = eerste[pt]
        np.put_along_axis(W, g["LV01_T_lichaam_bot"][i].astype(int), 0, 1)
        for k in range(g["LV01_T_lichaam_bot"].shape[1]):
            W[np.arange(len(pt)), g["LV01_T_lichaam_bot"][i, k]] += g["LV01_T_lichaam_gewicht"][i, k]
        return W

    ander = [namen.index(n[:-2] + {"_l": "_r", "_r": "_l"}[n[-2:]]) if n[-2:] in ("_l", "_r") else k for k, n in enumerate(namen)]
    gebruikt = np.unique(t)
    W = np.zeros((len(x), len(namen)), np.float32)
    basis = P
    for s, d in links.items():
        pt = np.unique(t[soort == s])
        eigen, rand = pt[pt >= P], pt[pt < P]
        spiegel = lambda q: _naar_machine(vol(q)[:, ander], namen)
        W[eigen] = spiegel(d["pm"][eigen - basis])
        q, f, _ = bol(d["x"], d["tm"])(x[rand])
        h = d["tm"][f]
        w = bary(q, *(d["x"][h[:, k]] for k in range(3)))
        links_rand = sum(w[:, k, None] * spiegel(d["pm"][h[:, k]]) for k in range(3))
        rechts = vol(rand)
        o = uitlopen(t[soort == s], len(x), rand, rechts - links_rand, 0.0, GEWICHTLOOP)
        W[eigen] += o[eigen]
        W[rand] = rechts
        basis += len(d["x"])
    W = np.maximum(W, 0)
    W[gebruikt] /= W[gebruikt].sum(1, keepdims=True)
    i, w = R.rond_af(W[gebruikt])
    bot, gew = np.zeros((len(x), i.shape[1]), np.uint8), np.zeros((len(x), i.shape[1]), np.float32)
    bot[gebruikt], gew[gebruikt] = i, w
    np.savez(p.w("nieuw_gewicht.npz"), bot=bot, gewicht=gew)
    top = np.argsort(-W[gebruikt[gebruikt >= P]].mean(0))[:6]
    print("  gemiddeld gewicht in de vulling", {namen[k]: round(float(W[gebruikt[gebruikt >= P], k].mean()), 3) for k in top}, flush=True)


def _naar_machine(W, namen):
    """Rechts volgt de romp het sleutelbeen in plaats van de bovenarm, zoals in lichaam_rig.py."""
    boven = [namen.index(f"upperarm{v}_r") for v in ("", "_twist_01", "_twist_02")]
    W[:, namen.index("clavicle_r")] += W[:, boven].sum(1)
    W[:, boven] = 0
    return W


# ================================================================ het nieuwe lichaam als lijsten


def nieuw_lichaam(p):
    """Punten, driehoeken, UV's, normalen, labels, gewichten en de kaart naar het oude lichaam."""
    z, n, gw, g = p.lees("mesh"), p.lees("nieuw"), p.lees("nieuw_gewicht"), np.load(p.gewicht)
    weg = np.load(p.w("weg.npy"))
    tri, blijft = z["tri"], ~weg
    gebruikt = np.ones(len(z["co"]), bool)
    gebruikt[np.unique(tri[weg])] = False
    gebruikt[np.unique(tri[blijft])] = True
    plek = np.cumsum(gebruikt) - 1
    oud_punt = np.flatnonzero(gebruikt)
    a = n["afkomst"]
    m = len(oud_punt)
    co = np.concatenate([z["co"][oud_punt], n["x"][a].astype(np.float32)])
    t = np.concatenate([plek[tri[blijft]], n["hoek"] + m]).astype(np.int32)
    return dict(
        co=co, tri=t, uv=np.concatenate([z["uv"][blijft], n["uv"]]),
        cn=np.concatenate([z["cn"][blijft], n["n"][a[n["hoek"]]].astype(np.float32)]),
        lab=np.concatenate([z["lab"][blijft], n["lab"]]).astype(np.int8),
        bot=np.concatenate([g["LV01_T_lichaam_bot"][oud_punt], gw["bot"][a]]),
        gewicht=np.concatenate([g["LV01_T_lichaam_gewicht"][oud_punt], gw["gewicht"][a]]),
        punt_oud=np.concatenate([oud_punt, np.full(len(a), -1)]).astype(np.int32),
        driehoek_oud=np.concatenate([np.flatnonzero(blijft), np.full(len(n["hoek"]), -1)]).astype(np.int32),
        botnamen=g["botnamen"],
    )  # fmt: skip


# ================================================================ stap batterij


def stap_batterij(p):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    sys.dont_write_bytecode = True
    sys.path.insert(0, os.path.join(HIER, "kleren"))
    import batterij as K

    d = nieuw_lichaam(p)
    z = p.lees("mesh")
    c = d["co"][d["tri"]].mean(1)
    stof = (d["lab"] != HUID) & (c[:, 0] < 0.03) & (c[:, 2] > 0.85) & (c[:, 2] < 1.40)
    pt, ts = np.unique(d["tri"][stof], return_inverse=True)
    ts = ts.reshape(-1, 3)
    xs = d["co"][pt].astype(float)
    boom = BVHTree.FromPolygons([Vector(v) for v in xs.tolist()], ts.tolist())
    # Midden van het voorste kastje van de generator, zonder het oog erbovenop.
    kast = z["co"][np.unique(z["tri"][z["lab"] == BAT_V])]
    kast = kast[kast[:, 2] < 1.098]
    laag, hoog = np.percentile(kast, [1, 99], axis=0)
    midden = (laag + hoog) / 2
    # Draaiing en helling: de rugplaat volgt de broek en de riem erachter zo goed mogelijk.
    rx, rz = np.meshgrid(np.linspace(-0.050, 0.050, 21), np.linspace(-0.052, 0.056, 23))
    raster = np.stack([rx.ravel(), np.zeros(rx.size), rz.ravel()], 1)
    beste = None
    for draai in np.radians(np.arange(-52, -29, 1.0)):
        for hel in np.radians(np.arange(-HELLING, HELLING + 0.1, 1.0)):
            M = _draai(draai, hel)
            plek = np.array([midden[0], midden[1], KAST_Z])
            naar = M @ np.array([0, 1.0, 0])
            hoogte = np.array([boom.ray_cast(Vector(plek + M @ q - naar * 0.15), Vector(naar), 0.35)[3] or np.nan for q in raster])
            v = np.nanstd(hoogte)
            if beste is None or v < beste[0]:
                beste = (v, draai, hel, M, np.nanmin(hoogte) - 0.15, plek)
    _, draai, hel, M, diep, plek = beste
    K.DRAAI = draai
    # Naar het lichaam toe tot de rugplaat (achterkant op RUG + 2,1 mm) op LUCHT van de verste plooi hangt.
    K.MIDDEN = plek + M @ np.array([0, diep - LUCHT - (K.RUG + 0.0021), 0])
    K.naar_wereld = lambda q: np.asarray(q, float).reshape(-1, 3) @ M.T + K.MIDDEN
    K.naar_kader = lambda q: (np.asarray(q, float).reshape(-1, 3) - K.MIDDEN) @ M
    print("  draai %.0f, helling %.0f graden, midden %s" % (math.degrees(draai), math.degrees(hel), K.MIDDEN.round(4)), flush=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = K.collectie(K.COLLECTIE)
    oorsprong, zaad = K.naar_wereld([[0, K.KY, K.KZ]])[0], 0

    def zet(lijst, bot=None, botten=None, wereld=True):
        nonlocal zaad
        for naam, (punten, vlakken), mat, ruw in lijst:
            ob = K.zet("LV01_K_batterij_" + naam, K.naar_wereld(punten) if wereld else punten, vlakken, mat, col, oorsprong, ruw, zaad)
            if botten:
                ob["bones"] = botten
            else:
                ob["bone"] = bot
            if naam in K.DONKER:
                ob.data.materials.append(K.materiaal("sleuf"))
                for i in K.DONKER[naam]:
                    ob.data.polygons[i].material_index = 1
            if naam.startswith("lamp_"):
                K.gloed_attribuut(ob, "lamp")
            zaad += 7

    zet([(n, (K.vervorm(q), v), m, r) for n, (q, v), m, r in K.bouw_kast()], "pelvis")
    hoe = {"lussen": lambda q: q, "rugplaat": lambda q: K._rol(np.asarray(q)), "oornagels": lambda q: K._rol(np.asarray(q))}
    zet([(n, (hoe.get(n, K.vervorm)(q), v), m, r) for n, (q, v), m, r in K.bouw_draagstel(boom)], "pelvis")
    dak = np.array([[-0.0225, K.KY + 0.0050, K.KZ + K.HZ + K.O_DEKSEL - 0.0002]])
    voet = K.naar_wereld(K.vervorm(dak))[0]
    as_ = M @ _draai(-draai, 0.0) @ K.norm(np.array([0.0, 0.30, 1.0]))  # staat recht op het hellende deksel
    zet(K.bouw_wartel(voet, as_), "pelvis", wereld=False)
    # De slang volgt de baan van de versmolten kabel van de generator, op de stof in plaats van erin.
    top = voet + as_ * 0.0135 * K.DIK
    baan = K.kromme(np.vstack([top, top + as_ * 0.022, SLANG]), 0.002)
    lengte = np.r_[0, np.cumsum(np.linalg.norm(np.diff(baan, axis=0), axis=1))]
    kabel = np.stack([np.interp(np.linspace(0, lengte[-1], 31), lengte, baan[:, k]) for k in range(3)], 1)
    pad, kortste, lang, bolling = K.slangpad(top, as_, kabel, [boom], extra=0.012)
    print("  slang %.0f mm lang, kortste weg %.0f mm, eind %s" % (lang * 1e3, kortste * 1e3, pad[-1].round(3)), flush=True)
    zet(K.bouw_slang(pad), botten=K.BOTTEN_SLANG, wereld=False)
    np.save(p.w("slangpad.npy"), pad)
    # De lichtjes krijgen een eigen materiaal, zodat kleur, sterkte en pulseren later in te stellen zijn.
    licht = bpy.data.materials["LV01_KB_gloed"]
    licht.name = LICHT
    print("  materiaalslot", LICHT, "op", sorted(o.name for o in col.objects if any(m.name == LICHT for m in o.data.materials)), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=p.w("batterij_los.blend"), compress=True)


def _draai(draai, hel):
    c, s, a, b = math.cos(draai), math.sin(draai), math.cos(hel), math.sin(hel)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, a, -b], [0, b, a]])


# ================================================================ stap blend


def stap_blend(p):
    import bpy

    d = nieuw_lichaam(p)
    R = _rig()
    bpy.ops.wm.open_mainfile(filepath=p.rig)
    arm, ob = bpy.data.objects["Armature"], bpy.data.objects["LV01_T_lichaam"]
    oud = ob.data
    me = bpy.data.meshes.new("LV01_T_lichaam_v2")
    n, m = len(d["co"]), len(d["tri"])
    me.vertices.add(n)
    me.vertices.foreach_set("co", d["co"].ravel())
    me.loops.add(3 * m)
    me.loops.foreach_set("vertex_index", d["tri"].ravel())
    me.polygons.add(m)
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * m, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", d["uv"].astype(np.float32).ravel())
    a = me.attributes.new("lv01_deel", "INT", "FACE")
    a.data.foreach_set("value", d["lab"].astype(np.int32))
    me.materials.append(oud.materials[0])
    me.polygons.foreach_set("use_smooth", np.ones(m, bool))
    me.normals_split_custom_set(d["cn"].reshape(-1, 3))
    assert len(me.vertices) == n and len(me.polygons) == m and not me.validate(), "mesh is niet geldig"
    ob.data = me
    bpy.data.meshes.remove(oud)
    ob.vertex_groups.clear()
    namen = d["botnamen"].tolist()
    _groepen(ob, d["bot"], d["gewicht"], namen, R.STAPJES)
    # Textures: alleen texels op vrije plekken zijn nieuw.
    for im in bpy.data.images:
        soort = im.name.split("_")[0]
        if soort in ("Color", "NormalGL", "ORM"):
            nieuw = np.load(p.w(f"nieuw_{soort}.npy"))
            px = np.ones((*nieuw.shape[:2], 4), np.float32)
            px[:, :, :3] = nieuw / 255.0
            im.pixels.foreach_set(px.ravel())
            im.update()
            im.file_format = "PNG"
            im.pack()
    with bpy.data.libraries.load(p.w("batterij_los.blend"), link=False) as (van, naar):
        naar.collections = ["LV01_K_batterij"]
    col = bpy.data.collections["LV01_K_batterij"]
    bpy.context.scene.collection.children.link(col)
    from scipy.spatial import cKDTree

    pad = np.load(p.w("slangpad.npy"))
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pad, axis=0), axis=1))]
    rechts = np.flatnonzero((d["co"][:, 0] < 0) & (d["co"][:, 2] > 1.0) & (d["co"][:, 2] < 1.36))
    boom = cKDTree(d["co"][rechts])
    for o in sorted(col.objects, key=lambda o: o.name):
        o.parent = arm
        q = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        if "bone" in o:
            o.vertex_groups.new(name=o["bone"]).add(list(range(len(q))), 1.0, "REPLACE")
        else:
            bot, g = slang_gewicht(q, pad, L, boom, d["bot"][rechts], d["gewicht"][rechts], namen, R)
            _groepen(o, bot, g, namen, R.STAPJES)
        o.modifiers.new("Armature", "ARMATURE").object = arm
    arm.animation_data.action = bpy.data.actions["ST_ontspannen"]
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=p.blend, compress=True)
    np.savez_compressed(p.kaart, punt_oud=d["punt_oud"], driehoek_oud=d["driehoek_oud"], label=d["lab"],
                        gewicht_bot=d["bot"], gewicht=d["gewicht"], botnamen=d["botnamen"])  # fmt: skip


def slang_gewicht(q, pad, L, boom, bot, gew, namen, R):
    """Onderaan star aan het bekken, bovenaan aan het sleutelbeen, ertussen zoals de stof ernaast."""
    from scipy.spatial import cKDTree

    k = cKDTree(pad).query(q)[1]
    u, plek = np.unique(k, return_inverse=True)
    ver, b = boom.query(pad[u], 40)
    g = 1 / (ver + 0.01) ** 2
    g /= g.sum(1, keepdims=True)
    W = np.zeros((len(u), len(namen)))
    for j in range(b.shape[1]):
        for m in range(bot.shape[1]):
            np.add.at(W, (np.arange(len(u)), bot[b[:, j], m]), g[:, j] * gew[b[:, j], m])
    s = L[u]
    onder, boven = R.glad(1 - (s - 0.02) / 0.05), R.glad((s - L[-1] + 0.07) / 0.05)
    W *= (1 - onder - boven)[:, None]
    W[:, namen.index("pelvis")] += onder
    W[:, namen.index("clavicle_r")] += boven
    i, w = R.rond_af(W)
    return i[plek.ravel()], w[plek.ravel()]


def _groepen(ob, bot, gewicht, namen, stapjes):
    q = np.round(gewicht * stapjes).astype(np.int64)
    pt = np.repeat(np.arange(len(bot)), bot.shape[1])
    m = q.ravel() > 0
    pt, sl = pt[m], bot.ravel()[m].astype(np.int64) * (stapjes + 1) + q.ravel()[m]
    orde = np.argsort(sl, kind="stable")
    pt, sl = pt[orde], sl[orde]
    grens = np.flatnonzero(np.r_[True, np.diff(sl) > 0, True])
    groep = {}
    for a, b in zip(grens[:-1], grens[1:]):
        i, w = divmod(int(sl[a]), stapjes + 1)
        if i not in groep:
            groep[i] = ob.vertex_groups.new(name=namen[i])
        groep[i].add(pt[a:b].tolist(), w / stapjes, "REPLACE")


# ================================================================ stap meten


def stap_meten(p):
    """Leest alles terug uit lichaam_v2.blend en vergelijkt met de rig-blend."""
    import bpy

    R = _rig()
    z = p.lees("mesh")
    bpy.ops.wm.open_mainfile(filepath=p.blend)
    me = bpy.data.objects["LV01_T_lichaam"].data
    co = _haal(me.vertices, "co", 3, np.float32)
    tri = _haal(me.loops, "vertex_index", 1, np.int32).reshape(-1, 3)
    kaart = dict(np.load(p.kaart))
    delen = {o.name: np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in bpy.data.collections["LV01_K_batterij"].objects}
    botten = {o.name: ("bone" in o) for o in bpy.data.collections["LV01_K_batterij"].objects}
    licht = sorted(o.name for o in bpy.data.collections["LV01_K_batterij"].objects if any(m and m.name == LICHT for m in o.data.materials))
    tel = sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for o in bpy.data.collections["LV01_K_batterij"].objects)
    ok = kaart["punt_oud"] >= 0
    ver = np.abs(co[ok] - z["co"][kaart["punt_oud"][ok]]).max()
    kd = kaart["driehoek_oud"] >= 0
    zelfde = bool((kaart["punt_oud"][tri[kd]] == z["tri"][kaart["driehoek_oud"][kd]]).all())
    uit = {"driehoeken_voor": len(z["tri"]), "driehoeken_na": len(tri), "weggehaald": int(len(z["tri"]) - kd.sum()), "toegevoegd": int((~kd).sum()),
           "punten_voor": len(z["co"]), "punten_na": len(co), "nieuwe_punten": int((~ok).sum()), "grootste_verplaatsing_bestaande_punten_mm": float(ver * 1e3),
           "oude_driehoeken_ongewijzigd": zelfde}  # fmt: skip
    for naam, c, t in (("voor", z["co"], z["tri"]), ("na", co, tri)):
        n, e = las(c)
        o, _ = open_randen(n[t])
        q = c[e][o].mean(1)
        uit["open_randen_" + naam] = len(o)
        uit["open_randen_heup_en_hemd_onder_1_30_" + naam] = int(((q[:, 2] > 0.9) & (q[:, 2] < 1.30) & (q[:, 0] < 0)).sum())
        a, _ = randen(n[t])
        s = np.sort(a[a[:, 0] != a[:, 1]], 1)
        uit["randen_met_meer_dan_2_vlakken_" + naam] = int((np.unique(s[:, 0].astype(np.int64) * (1 << 32) + s[:, 1], return_counts=True)[1] > 2).sum())
    uit["hash_punten"], uit["hash_driehoeken"] = (hashlib.sha256(v.tobytes()).hexdigest()[:16] for v in (co, tri))
    uit["hash_batterij"] = hashlib.sha256(b"".join(delen[k].astype(np.float32).tobytes() for k in sorted(delen))).hexdigest()[:16]
    p.cijfers(mesh=uit, licht={"materiaal": LICHT, "objecten": licht}, batterij_driehoeken=int(tel))
    print(json.dumps(uit, indent=1), flush=True)

    # Standen: hoe diep zit de kast in de stof, en rekt de vulling niet anders dan de stof ernaast.
    d = np.load(p.rigpunten)
    namen = d["namen"].tolist()
    lab = kaart["label"]
    c = co[tri].mean(1)
    streek = (c[:, 2] > 0.55) & (c[:, 2] < 1.32) & (np.abs(c[:, 0]) < 0.24) & ~((lab == HUID) & (c[:, 0] > 0))
    pt, t = np.unique(tri[streek], return_inverse=True)
    t = t.reshape(-1, 3)
    rust = co[pt].astype(float)
    nieuw = kaart["driehoek_oud"][streek] < 0
    from scipy.spatial import cKDTree

    ring = ~nieuw & (cKDTree(c[streek][nieuw][::20]).query(c[streek], distance_upper_bound=0.02)[0] < 0.02)
    star = np.concatenate([v for k, v in delen.items() if botten[k] and "lussen" not in k and "wartel" not in k])
    slang = np.concatenate([v for k, v in delen.items() if not botten[k]])
    lus = delen["LV01_K_batterij_lussen"]
    arm_co, arm_t = d["co2"].astype(float), d["tri2"]
    los = ~((arm_co[:, 0] > R.ROBOT_KABEL["x"]) & (arm_co[:, 2] < R.ROBOT_KABEL["z"]))
    q, _, da = bol(arm_co, arm_t[los[arm_t].all(1)])(slang[::7])
    standen = {"slang_tot_arm_zonder_oude_kabel_mm": round(float(da.min() * 1e3), 1)}
    for stand in [None] + list(R.STANDEN):
        if stand:
            D = R.matrices(R.maak_stand(R.STANDEN[stand], namen, d["ouder"], d["kop"]))
            x = R.vervorm(rust, kaart["gewicht_bot"][pt], kaart["gewicht"][pt], D)
            B = D[namen.index("pelvis")]
        else:
            x, B = rust, np.eye(4)
        zoek, nr, straal = bol(x, t), eenheid(vlaknormaal(x, t)), Straal(x, t)
        rij = {}
        for naam, v in (("kast", star), ("lussen", lus)) + ((("slang", slang),) if not stand else ()):
            w = v @ B[:3, :3].T + B[:3, 3]
            q, f, dd = zoek(w)
            erin = straal.binnenin(w, nr)
            rij[naam] = {"kleinste_afstand_mm": round(float(np.where(erin, -dd, dd).min() * 1e3), 1), "punten_erin": int(erin.sum())}
            if naam == "kast" and erin.any():
                k = np.where(erin, dd, 0).argmax()
                rij[naam]["diepste_op_rust"] = rust[t[f[k]]].mean(0).round(3).tolist()
                rij[naam]["diepste_in_deel"] = int(lab[streek][f[k]])
        if stand:
            for naam, m in (("vulling", nieuw), ("stof_ernaast", ring)):
                _, opp, s1, _ = R.rek(rust, x, t[m])
                rij["rek_" + naam] = {"oppervlak_1_50_99": np.percentile(opp, [1, 50, 99]).round(2).tolist(), "sterkste_rek_99": round(float(np.percentile(s1, 99)), 2)}
        standen[stand or "rust"] = rij
        print(stand or "rust", rij, flush=True)
    p.cijfers(standen=standen)


# ================================================================ stap beelden


HEUP, OKSEL = (-0.09, 0.0, 1.055), (-0.12, 0.0, 1.23)
HOEKEN = {"rechtsvoor": -35, "rechts": -90, "rechtsachter": -140}


def stap_beelden(p, wat=("na", "voor")):
    """Voor (rig-blend) en na (lichaam_v2.blend), elk met texture en in grijs; en de heup in de standen."""
    import types

    import bpy

    R = _rig()
    for welk in wat:
        q = types.SimpleNamespace(blend=p.blend if welk == "na" else p.rig, werk=p.werk, beelden=p.beelden)
        sc, neem, bewaar, arm = R.opstelling(q)
        arm.animation_data.action = None
        for b in arm.pose.bones:
            b.matrix_basis.identity()
        bpy.data.objects["LV01_T_robotarm"].hide_render = True
        col = bpy.data.collections.get("LV01_K_batterij")
        rijen = {}
        for tex in (True, False):
            rijen[tex] = np.concatenate([neem(HEUP, 0.13, h, 5, tex, 640, 640) for h in HOEKEN.values()], 1)
        bewaar(np.concatenate([rijen[True], rijen[False]], 0), "heup_" + welk)
        if col:  # de vulling zelf, zonder kast ervoor
            for o in col.objects:
                o.hide_render = True
            blad = [np.concatenate([neem(HEUP, 0.13, h, 5, tex, 640, 640) for h in HOEKEN.values()], 1) for tex in (True, False)]
            bewaar(np.concatenate(blad, 0), "heup_na_zonder_kast")
        blad = [np.concatenate([neem(OKSEL, 0.13, h, 0, tex, 640, 700) for h in (-55, -90, -125)], 1) for tex in (True, False)]
        bewaar(np.concatenate(blad, 0), "hemd_" + welk)
        if col:
            for o in col.objects:
                o.hide_render = False
        d = np.load(p.rigpunten)
        namen = d["namen"].tolist()
        blad = []
        for stand in ("hurkzit", "hoge_trap"):
            P = R.maak_stand(R.STANDEN[stand], namen, d["ouder"], d["kop"])
            arm.animation_data.action = bpy.data.actions["ST_" + stand]
            sc.frame_set(1)
            m = (P.D("pelvis") @ np.array([*HEUP, 1.0]))[:3]
            blad.append(np.concatenate([neem(m, 0.17, h, 5, True, 640, 640) for h in (-35, -90, -140)], 1))
        bewaar(np.concatenate(blad, 0), "standen_" + welk)
        if welk == "na":
            bpy.data.objects["LV01_T_robotarm"].hide_render = False
            arm.animation_data.action = bpy.data.actions["ST_ontspannen"]
            sc.frame_set(1)
            bewaar(np.concatenate([neem((0, 0, 0.93), 1.0 * 0.62, h, 3, True, 620, 960) for h in (0, -45, -90, -150)], 1), "geheel_na")


STAPPEN = {"haal": stap_haal, "vorm": stap_vorm, "textuur": stap_textuur, "gewichten": stap_gewichten, "batterij": stap_batterij,
           "blend": stap_blend, "meten": stap_meten, "beelden": stap_beelden}


def main(argv):
    p = Paden(*argv[:2])
    for stap in argv[2:] or list(STAPPEN):
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))


if __name__ == "__main__":
    main(sys.argv[1:])
