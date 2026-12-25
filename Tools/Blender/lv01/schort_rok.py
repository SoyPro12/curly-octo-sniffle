"""Maakt het rokdeel van de leren schort van LV 01 en toont aan dat het beweegt: rendernet, simulatienet, botketens, proef in acht standen.

Gebruik: python schort_rok.py <personage_haar_v2.blend> <uitvoermap> [--werk <map>] [--naam <bestandsnaam>] [--kopie <netwerkmap>] [stap ...]    zonder stap: alles
De tussenbestanden staan in <uitvoermap>/werk; is de uitvoermap een netwerkmap, zet ze dan met --werk op een gewone schijf.

  haal      lichaam, batterij, arm, skelet, standen en de kleur van het borststuk uit de blend lezen
  vorm      het vlak waarop het leer hangt, de vier panden, de zoom, het rendernet, de sleutels en het simulatienet
  textuur   kleur, ruwheid en normal van het leer (4096)
  bouw      <naam>.blend: collectie LV01_schort, botketens, gewichten, materialen
  sim       doeksimulatie van rust naar acht standen (doek.npz)
  rokdoek   het rendernet op het einde van elke simulatie (Surface Deform)
  botten    botketens op het gesimuleerde doek passen, acties SCHORT_* in de blend
  meten     cijfers.json, alles teruggelezen uit de blend
  beelden   panelen in <uitvoermap>/beelden; een deel kan met beelden:naast,dichtbij,standen,botten,zonder,simnet
  bewaar    de blend in de uitvoermap zetten en teruglezen

Maten in meters, Z omhoog, hij kijkt langs -Y, zijn linkerkant is +X. Het vlak wordt beschreven met s (lengte langs de heup,
0 midden vooraan, naar zijn linkerkant positief) en z. Alles is zonder toeval (vast zaad).
"""

import json
import math
import os
import sys

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HIER)
import lichaam_batterij as L  # noqa: E402
import lichaam_rig as R  # noqa: E402

REFS = "/mnt/project-files/personage-lv01/referenties-met-schort/"
ZAAD = 20261226
E, glad = L.eenheid, R.glad
STANDEN = ("hoge_trap", "uitval", "hurkzit", "voorover_draai", "stoot_links", "op_de_tenen", "ontspannen", "armen_omhoog")
PANDEN = ("voor_r", "voor_l", "achter_l", "achter_r")
HALF = 0.0014  # halve dikte van het leer
Z_REF = 0.93  # hoogte waarop s gemeten wordt
MAAS = 0.0155  # ribbe van het simulatienet
BOTS = 0.004  # afstand die de simulatie tussen net en lichaam houdt
BEELD_UIT, BEELD_NEER = 20, 20  # beelden van rust naar de stand, en uithangen


class Paden:
    def __init__(self, bron, uit, werk=None, naam="personage_schort_v1"):
        self.bron, self.uit = os.path.abspath(bron), os.path.abspath(uit)
        self.werk, self.beelden = os.path.abspath(werk or os.path.join(self.uit, "werk")), os.path.join(self.uit, "beelden")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)
        self.blend, self.werkblend = os.path.join(self.uit, naam + ".blend"), os.path.join(self.werk, naam + ".blend")

    def w(self, naam):
        return os.path.join(self.werk, naam)

    def lees(self, naam):
        return dict(np.load(self.w(naam + ".npz")))

    def cijfers(self, **deel):
        f = os.path.join(self.uit, "cijfers.json")
        c = json.load(open(f)) if os.path.exists(f) else {}
        c.update(deel)
        json.dump(c, open(f, "w"), indent=1, ensure_ascii=False)


# ================================================================ haal


def _neem(o, namen):
    from samen_arm import gewichten_van

    me = o.data
    me.calc_loop_triangles()
    M = np.array(o.matrix_world)
    v = L._haal(me.vertices, "co", 3, np.float32).astype(float) @ M[:3, :3].T + M[:3, 3]
    b, g = gewichten_van(o, namen)
    bb, gg = np.zeros((len(v), 8), int), np.zeros((len(v), 8), np.float32)
    bb[:, : b.shape[1]], gg[:, : g.shape[1]] = b, g
    return v, L._haal(me.loop_triangles, "vertices", 3, np.int32), bb, gg


def stap_haal(p):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    sk = bpy.data.objects["Armature"]
    namen = [b.name for b in sk.data.bones]
    o = bpy.data.objects["LV01_T_lichaam"]
    v, f, b, g = _neem(o, namen)
    np.savez(p.w("lijf.npz"), v=v, f=f, bot=b, gew=g)
    for pre, naam in (("LV01_arm_", "arm"), ("LV01_K_batterij", "batterij")):
        n, V, F, B, G = 0, [], [], [], []
        for q in sorted((q for q in bpy.data.objects if q.type == "MESH" and q.name.startswith(pre)), key=lambda q: q.name):
            a = _neem(q, namen)
            V.append(a[0]), F.append(a[1] + n), B.append(a[2]), G.append(a[3])
            n += len(a[0])
        np.savez(p.w(naam + ".npz"), v=np.concatenate(V), f=np.concatenate(F), bot=np.concatenate(B), gew=np.concatenate(G))
    M0 = np.array([np.array(q.matrix_local) for q in sk.data.bones])
    D = []
    for s in STANDEN:
        sk.animation_data.action = bpy.data.actions["ST_" + s]
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()
        D.append(np.array([np.array(sk.pose.bones[n].matrix) for n in namen]) @ np.linalg.inv(M0))
    np.savez(p.w("skelet.npz"), namen=namen, M0=M0, standen=STANDEN, D=np.array(D))
    # het borststuk recht van voren: kleur en ruwheid, het vertrekpunt voor het nieuwe leer
    uv = L._haal(o.data.uv_layers[0].data, "uv", 2, np.float32).reshape(-1, 3, 2)
    z = L.Straal(v, f).zicht((0, 0, 1.24), 0.125, 0, 1000, 1300)
    u = (uv[np.maximum(z["f"], 0)] * z["w"][..., None]).sum(2)
    uit = {}
    for soort in ("Color", "ORM"):
        im = next(i for i in bpy.data.images if i.name.startswith(soort + "_01"))
        px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(im.size[1], im.size[0], 4)
        H = im.size[1]
        uit[soort] = px[np.clip((u[..., 1] * H).astype(int), 0, H - 1), np.clip((u[..., 0] * H).astype(int), 0, H - 1), :3]
    np.savez(p.w("borststuk.npz"), kleur=uit["Color"], orm=uit["ORM"])
    # buitenkant rond de as, zonder de armen: straal per hoek en hoogte
    los = np.array([any(k in n for k in ("arm", "hand", "thumb", "index", "middle", "ring", "pinky", "clav")) for n in namen])
    t = f[(los[b] * g).sum(1)[f].max(1) < 0.05]
    th, zz = np.radians(np.arange(-180, 180, 0.5)), np.arange(0.12, 1.1251, 0.0005)
    S = L.Straal(v, t)
    r = np.empty((len(zz), len(th)), np.float32)
    ri = np.c_[np.sin(th), -np.cos(th), 0 * th]
    for i, h in enumerate(zz):
        q = S.scene.run((ri * 0.6 + [0, 0, h]).astype(np.float32), (-ri).astype(np.float32), output=1)
        r[i] = np.where(q["primID"] >= 0, 0.6 - q["tfar"], 0)
    np.savez(p.w("buitenkant.npz"), r=r, th=th, z=zz)


# ================================================================ het vlak waarop het leer hangt


def _z(x, pt):
    """Veelhoekslijn over de hoogte: pt = [(z, waarde), ...] van hoog naar laag."""
    a = np.array(pt)[::-1]
    return np.interp(x, a[:, 0], a[:, 1])


# randen van elk pand in s (vooraan: s = x); bij de achterpanden ten opzichte van het midden achteraan, naar zijn linkerkant negatief
RAND = {
    "voor_r": ([(1.08, -0.086), (0.95, -0.082), (0.50, -0.066), (0.07, -0.050)], [(1.08, 0.0325), (0.94, 0.0310), (0.70, 0.020), (0.45, 0.010), (0.07, -0.002)]),
    "voor_l": ([(1.08, 0.0350), (0.94, 0.0350), (0.70, 0.046), (0.45, 0.062), (0.20, 0.076)], [(1.08, 0.226), (0.90, 0.232), (0.20, 0.236)]),
    "achter_l": ([(1.08, 0.262), (0.90, 0.270), (0.20, 0.284)], [(1.08, -0.006), (0.85, -0.038), (0.45, -0.066), (0.20, -0.080)]),
    "achter_r": ([(1.08, 0.006), (0.85, 0.030), (0.45, 0.050), (0.20, 0.058)], [(1.08, 0.112), (0.85, 0.124), (0.20, 0.124)]),
}
ZOOM = {"voor_r": 0.190, "voor_l": 0.265, "achter_l": 0.262, "achter_r": 0.268}  # gemiddelde hoogte van de zoom
LAAGST = {"voor_r": 0.072, "voor_l": 0.195, "achter_l": 0.200, "achter_r": 0.215}
OP_DE_RIEM = ((-155.5, -136.5), (-111, -99.5), (-36.5, -26), (4, 22), (34, 45.5), (91.5, 102), (134.5, 151.5))  # hoeken (graden, 0 = voor) met een bretel, riemlus of gesp
ZAK = dict(s0=0.068, s1=0.176, boven=0.974, onder=0.802)  # de opgenaaide zak op zijn linkerdij


class Vlak:
    """Hangend leer: per hoogte de bolle omtrek van alles wat erboven zit, zodat het nergens naar binnen valt."""

    def __init__(self, p):
        from scipy.ndimage import gaussian_filter1d, maximum_filter1d, minimum_filter1d, percentile_filter
        from scipy.interpolate import RectBivariateSpline

        d = p.lees("buitenkant")
        self.r0, self.th, self.zz = d["r"].astype(float), d["th"], d["z"]
        n = len(self.th)
        # riemlussen, gesp en bretellen weg: de broek eronder telt
        F = np.fft.rfft(self.r0, axis=1)
        F[:, 8:] = 0
        rond = np.fft.irfft(F, n, axis=1)  # de grote vorm; wat er smal op ligt gaat eraf met een opening over 17 graden
        kaal = rond + maximum_filter1d(minimum_filter1d(self.r0 - rond, 35, axis=1, mode="wrap"), 35, axis=1, mode="wrap")
        graden = np.degrees(self.th)
        kaal = np.where(np.any([(graden > a) & (graden < b) for a, b in OP_DE_RIEM], 0), kaal, self.r0)
        boven = glad((self.zz - 1.045) / 0.008)[:, None]
        r = np.minimum(self.r0, self.r0 * (1 - boven) + np.minimum(kaal, self.r0) * boven)
        # onderkant van de riem per hoek: de eerste sprong naar buiten vanaf de broek
        i0, i1 = np.searchsorted(self.zz, (1.066, 1.108))
        stap = np.maximum(kaal[i0 + 4 : i1] - kaal[i0 : i1 - 4], 0)
        riem = self.zz[i0 + 2 + stap.argmax(0)]
        self.riem = gaussian_filter1d(percentile_filter(riem, 50, 41, mode="wrap"), 6, mode="wrap")
        # boven de onderkant van de riem telt de broek er vlak onder
        j = np.searchsorted(self.zz, self.riem - 0.003)
        r = np.where(self.zz[:, None] < self.riem - 0.003, r, r[j, np.arange(n)])
        k = np.arange(0, len(self.zz), 5)
        zc = self.zz[k]
        fi = self.th
        c = np.cos(fi[:, None] - self.th[None])
        h = np.empty((len(k), n))
        for j, i in enumerate(k):
            h[j] = (r[i][None] * c).max(1)
        h = np.maximum.accumulate(h[::-1], 0)[::-1]  # leer hangt recht naar beneden vanaf het breedste punt
        # vloeiend maken: eerst verbreden in de hoogte, dan uitsmeren; dicht bij de riem niet
        dz = zc[1] - zc[0]
        breed = gaussian_filter1d(maximum_filter1d(h, int(0.045 / dz) | 1, axis=0, mode="nearest"), 0.013 / dz, axis=0, mode="nearest")
        m = glad((zc - 0.99) / 0.05)[:, None]
        h = breed * (1 - m) + gaussian_filter1d(h, 0.004 / dz, axis=0, mode="nearest") * m
        vrij = 0.0016 + 0.0030 * glad((1.06 - zc) / 0.09)
        h = h + vrij[:, None] + HALF
        dh = np.gradient(np.c_[h[:, -1], h, h[:, 0]], fi[1] - fi[0], axis=1)[:, 1:-1]
        X = h * np.sin(fi) + dh * np.cos(fi)
        Y = -h * np.cos(fi) + dh * np.sin(fi)
        rad = np.empty_like(h)
        for j in range(len(k)):
            a = np.unwrap(np.arctan2(X[j], -Y[j]))
            o = np.argsort(a)
            a, q = a[o], np.hypot(X[j], Y[j])[o]
            rad[j] = np.interp(self.th, np.r_[a - 2 * np.pi, a, a + 2 * np.pi], np.r_[q, q, q])
        rad = gaussian_filter1d(rad, 1.5, axis=1, mode="wrap")
        for _ in range(6):  # plaatselijk iets naar buiten waar de broek er toch nog doorheen komt
            tekort = np.maximum(r[k] + HALF + 0.0007 - rad, 0)
            rad = rad + 1.3 * gaussian_filter1d(gaussian_filter1d(maximum_filter1d(maximum_filter1d(tekort, 3, axis=0), 5, axis=1, mode="wrap"), 1.0, axis=0), 1.6, axis=1, mode="wrap")
        tt = np.r_[self.th - 2 * np.pi, self.th, self.th + 2 * np.pi]
        s_ = slice(n - 200, 2 * n + 200)
        self.sp = RectBivariateSpline(zc, tt[s_], np.tile(rad, 3)[:, s_], kx=3, ky=3)
        t = np.linspace(-np.pi, np.pi, 7201)
        q = self.sp(Z_REF, t)[0]
        x, y = q * np.sin(t), -q * np.cos(t)
        ds = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        self.rond = ds[-1]
        ds = ds - np.interp(0, t, ds)
        self.s_van, self.t_van = ds, t
        self.s_achter = ds[-1]  # midden achteraan
        self.golf = np.random.default_rng(ZAAD).random((6, 2)) * 2 * np.pi

    def hoek(self, s):
        s = (np.asarray(s, float) - self.s_van[0]) % self.rond + self.s_van[0]
        return np.interp(s, self.s_van, self.t_van)

    def rand(self, pand, z):
        """Linker- en rechterrand in s op hoogte z (links = kleinste s; de achterpanden lopen door voorbij het midden achteraan)."""
        a, b = (_z(z, q) for q in RAND[pand])
        if pand == "achter_l":
            b = b + self.s_achter
        if pand == "achter_r":
            a, b = a + self.s_achter, b + self.s_achter
        return a, b

    def deining(self, s, z):
        """Lichte plooien die naar de zoom toe groter worden; alleen naar buiten."""
        w = 0
        for (f, g), lang, a in zip(self.golf, (0.115, 0.071, 0.21), (0.5, 0.25, 0.4)):
            w = w + a * (1 + np.sin(2 * np.pi * s / lang + f + 1.4 * np.sin(z * 5 + g)))
        return 0.0065 * w * glad((0.98 - z) / 0.65)

    def punt(self, s, z):
        s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float))
        t = self.hoek(s)
        r = self.sp(z.ravel(), t.ravel(), grid=False).reshape(z.shape) + self.deining(s, z)
        return np.stack([r * np.sin(t), -r * np.cos(t), z], -1)

    def met_normaal(self, s, z, d=0.0015):
        x = self.punt(s, z)
        a = self.punt(s + d, z) - self.punt(s - d, z)
        b = self.punt(s, z + d) - self.punt(s, z - d)
        return x, E(np.cross(a, b)), E(a), E(b)

    def top(self, s):
        """Bovenrand van het leer: net onder de riem, met uitsparingen rond de riemlussen en de gesp."""
        from scipy.ndimage import minimum_filter1d

        if not hasattr(self, "_top"):
            m = (self.zz > 1.0555) & (self.zz < 1.115)
            z = self.zz[m]
            mid = self.sp(z, self.th)
            raakt = self.r0[m] > mid - HALF + 0.0002
            raakt[-1] = True
            t = z[raakt.argmax(0)]
            self._top = minimum_filter1d(np.minimum(t, self.riem + 0.001), 5, mode="wrap") - 0.0010
        t = np.degrees(self.hoek(s))
        return np.interp(t, np.degrees(self.th), self._top, period=360)


# ================================================================ ruis, maskers, driehoeken


_ROOSTER = {}


def ruis(s, z, golf, nr, lagen=1):
    """Vloeiende ruis (ongeveer -1..1) in s en z, met golflengte `golf` in meter; overal opnieuw op te vragen."""
    from scipy.ndimage import map_coordinates

    uit, som = 0, 0
    for k in range(lagen):
        q = nr * 17 + k
        if q not in _ROOSTER:
            _ROOSTER[q] = np.random.default_rng(ZAAD + 7919 * q).normal(size=(256, 256)).astype(np.float32)
        g, a = golf / 2**k, 0.55**k
        c = np.stack([np.asarray(z, np.float32) / g + 31.7, np.asarray(s, np.float32) / g + 77.3])
        uit = uit + a * map_coordinates(_ROOSTER[q], c, order=3, mode="grid-wrap", prefilter=False)
        som += a * a
    return uit / math.sqrt(som) * 1.9


CEL = 0.0004  # rooster van de maskers


def _stuk(S, Z, a, b, r0, r1):
    """Afstand tot een spits toelopend staafje van a (halve breedte r0) naar b (r1), negatief binnenin."""
    a, b = np.array(a), np.array(b)
    d = b - a
    t = np.clip(((S - a[0]) * d[0] + (Z - a[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(S - a[0] - t * d[0], Z - a[1] - t * d[1]) - (r0 + (r1 - r0) * t)


def rafelzone(pand, s, z, V):
    """0 waar de rand recht gesneden is, 1 waar hij kapot is."""
    a, b = V.rand(pand, z)
    u = np.clip((s - a) / (b - a), 0, 1)
    links = {"voor_r": 0.27, "voor_l": 0.30, "achter_l": 0.42, "achter_r": 0.36}[pand]
    rechts = {"voor_r": 0.30, "voor_l": 0.52, "achter_l": 0.36, "achter_r": 0.42}[pand]
    return glad((links + (rechts - links) * u - z) / 0.05)


def masker(V, pand):
    """Rooster met de afstand tot de rand van het pand (positief binnenin), in meter. Ook de plek van de linkeronderhoek."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter, label

    r = np.random.default_rng(ZAAD + PANDEN.index(pand) * 101)
    zv = np.array([1.10, LAAGST[pand] - 0.012])
    a, b = V.rand(pand, np.linspace(zv[1], zv[0], 50))
    s0, s1, z0, z1 = a.min() - 0.012, b.max() + 0.012, zv[1], zv[0]
    S, Z = np.meshgrid(np.arange(s0, s1, CEL), np.arange(z0, z1, CEL))
    a, b = V.rand(pand, Z)
    kapot = rafelzone(pand, S, Z, V)
    # alles vervormen met fijne ruis, zodat scheuren en punten grillig lopen
    nr = 40 + PANDEN.index(pand)
    Sw = S + kapot * (0.0014 * ruis(S, Z, 0.013, nr) + 0.0008 * ruis(S, Z, 0.0036, nr + 5))
    Zw = Z + kapot * (0.0030 * ruis(S, Z, 0.012, nr + 10) + 0.0008 * ruis(S, Z, 0.0036, nr + 15))
    zoom, laag = ZOOM[pand], LAAGST[pand]
    u = (Sw - a) / (b - a)
    lijn = zoom + 0.013 * ruis(Sw, 0 * Zw, 0.045, nr + 20, 3) + {"voor_r": 0.02, "voor_l": -0.012, "achter_l": 0.014, "achter_r": -0.006}[pand] * (2 * u - 1)
    if pand == "voor_r":  # het rechterpand loopt in het midden spits door
        lijn = lijn + 0.055 * (np.abs(2 * u - 0.95) ** 1.4) - 0.010
    m = Zw > lijn
    breed = float((b - a)[Z.shape[0] // 3].mean())
    a1, b1 = V.rand(pand, zoom)
    # punten en slierten onder de zoom
    n = int(breed / 0.0078)
    for i in range(n):
        q = a1 + (b1 - a1) * (i + 0.15 + 0.7 * r.random()) / n
        uq = (q - a1) / (b1 - a1)
        top = zoom + 0.030
        diep = zoom - laag
        lang = diep * (0.12 + 0.88 * r.random() ** 2.4)
        if pand == "voor_r":
            lang = diep * (0.25 + 0.75 * r.random() ** 1.3) * max(0.25, 1 - 1.15 * abs(2 * uq - 0.95) ** 1.3)
        w = 0.0034 + 0.0062 * r.random()
        eind = (q + r.normal() * 0.006, zoom - lang)
        m |= _stuk(Sw, Zw, (q, top), eind, w, 0.0004) < 0
    # de zijkanten: recht waar het leer heel is, met happen eruit waar het kapot is
    hap = lambda k: kapot * np.maximum(0.004 * ruis(0 * S, Z, 0.030, nr + k, 3) + 0.0045 * ruis(S, Z, 0.010, nr + k + 3) + 0.0015, 0) * (0.6 if pand == "voor_r" else 1)
    m &= (S > a + hap(25)) & (S < b - hap(30))
    # scheuren van de zoom naar boven en vanaf de zijkant naar binnen
    for i in range(int(breed / 0.030) + 1):
        q = a1 + (b1 - a1) * r.random()
        h = 0.030 + 0.080 * r.random() ** 1.5
        m &= _stuk(Sw, Zw, (q, zoom - 0.02), (q + r.normal() * 0.012, zoom + h), 0.0022 + 0.0030 * r.random(), 0.0003) > 0
    for kant in (0, 1):
        for i in range(5):
            z_ = zoom + 0.015 + 0.17 * r.random() ** 1.3
            q = V.rand(pand, z_)[kant]
            if rafelzone(pand, q, z_, V) < 0.3:
                continue
            d = (0.008 + 0.016 * r.random()) * (1 - 2 * kant) * (0.5 if pand == "voor_r" else 1)
            m &= _stuk(Sw, Zw, (q - 0.2 * d, z_), (q + d, z_ + 0.004 + 0.020 * r.random()), 0.0022 + 0.0018 * r.random(), 0.0003) > 0
    # gaten: grote bij de zoom, kleine verspreid
    for i in range(int(breed / 0.011)):
        q, z_ = a1 + (b1 - a1) * (0.06 + 0.88 * r.random()), zoom + 0.010 + 0.085 * r.random() ** 1.5
        g, h, sch = 0.0016 + 0.0050 * r.random() ** 2.2, 1.1 + 1.2 * r.random(), r.normal() * 0.5
        m &= np.hypot((Sw - q + sch * (Zw - z_)), (Zw - z_) / h) > g
    klein = []
    for i in range(int(26 * breed / 0.2)):
        z_ = zoom + 0.08 + (1.01 - zoom - 0.08) * r.random() ** 1.25
        aa, bb = V.rand(pand, z_)
        q = aa + 0.016 + (bb - aa - 0.032) * r.random()
        if pand == "voor_l" and ZAK["s0"] - 0.012 < q < ZAK["s1"] + 0.012 and ZAK["onder"] - 0.012 < z_ < 1.04:
            continue
        g, h, sch = 0.0011 + 0.0016 * r.random() ** 2, 1.0 + 1.1 * r.random(), r.normal() * 0.5
        w = np.hypot(S - q + sch * (Z - z_) + 0.0005 * ruis(S, Z, 0.003, nr + 33), (Z - z_) / h)
        m &= w > g
        klein.append((q, z_, g * h))
    m &= Z < V.top(S)
    lab, k = label(m)  # losse snippers weg
    if k > 1:
        m = lab == 1 + np.bincount(lab.ravel())[1:].argmax()
    d = (distance_transform_edt(m) - distance_transform_edt(~m)) * CEL
    # langs een rechte snijrand telt de echte afstand: het rooster geeft op een schuine lijn een trapje, en dat worden tandjes
    recht = np.minimum(S - a, b - S)
    d = np.where((kapot < 0.01) & (np.abs(recht) < 0.0016) & (np.abs(recht - d) < 0.0008), recht, d)
    g = gaussian_filter(d, 1.1)
    return dict(g=g.astype(np.float32), s0=s0, z0=z0, gaten=np.array(klein))


def bemonster(M, s, z, orde=1):
    from scipy.ndimage import map_coordinates

    return map_coordinates(M["g"], np.stack([(np.asarray(z) - M["z0"]) / CEL, (np.asarray(s) - M["s0"]) / CEL]), order=orde, mode="nearest")


def omtrekken(g):
    """Gesloten lijnen waar het rooster 0 is, in beeldpunten (kolom, rij)."""
    H, B = g.shape
    p = g > 0
    q = np.pad(p[:-1, :-1].astype(int) + p[:-1, 1:] + p[1:, 1:] + p[1:, :-1], ((0, 1), (0, 1)))
    ij = np.argwhere((q > 0) & (q < 4))
    buur = {}
    hor = lambda i, j: (i * B + j) * 2
    ver = lambda i, j: (i * B + j) * 2 + 1
    for i, j in ij.tolist():
        a, b, c, d = p[i, j], p[i, j + 1], p[i + 1, j + 1], p[i + 1, j]
        k = []
        if a != b:
            k.append(hor(i, j))
        if b != c:
            k.append(ver(i, j + 1))
        if c != d:
            k.append(hor(i + 1, j))
        if d != a:
            k.append(ver(i, j))
        if len(k) == 2:
            paren = [(k[0], k[1])]
        else:
            mid = g[i, j] + g[i, j + 1] + g[i + 1, j + 1] + g[i + 1, j] > 0
            paren = [(k[0], k[1]), (k[2], k[3])] if mid == a else [(k[0], k[3]), (k[1], k[2])]
        for x, y in paren:
            buur.setdefault(x, []).append(y)
            buur.setdefault(y, []).append(x)
    uit = []
    while buur:
        begin = next(iter(buur))
        rij, nu = [begin], begin
        while True:
            v = buur[nu]
            nx = v.pop()
            buur[nx].remove(nu)
            if not v:
                del buur[nu]
            if not buur.get(nx, [1]):
                del buur[nx]
            if nx == begin:
                break
            rij.append(nx)
            nu = nx
        k = np.array(rij)
        i, j, v = k // 2 // B, k // 2 % B, k % 2
        g0, g1 = g[i, j], g[i + v, j + 1 - v]
        t = g0 / (g0 - g1)
        uit.append(np.c_[j + (1 - v) * t, i + v * t])
    return uit


def zeshoek(s0, s1, z0, z1, h, r):
    ry = np.arange(z0, z1, h * 0.866)
    q = [np.c_[np.arange(s0 + (i % 2) * h / 2, s1, h), np.full(len(np.arange(s0 + (i % 2) * h / 2, s1, h)), y)] for i, y in enumerate(ry)]
    q = np.concatenate(q)
    return q + r.normal(size=q.shape) * h * 0.04


def driehoeken(M, rand_h, zones, r):
    """Punten en driehoeken binnen het masker. rand_h(s, z) = afstand tussen randpunten; zones = [(functie d, s, z -> masker, ribbe)]."""
    from scipy.spatial import Delaunay, cKDTree

    g = M["g"]
    pt = []
    for lijn in omtrekken(g):
        q = lijn * CEL + [M["s0"], M["z0"]]
        lang = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1)
        if lang.sum() < 0.004:
            continue
        h = rand_h(q[:, 0], q[:, 1])
        w = np.r_[0, np.cumsum(lang / h)]
        n = max(9, int(round(w[-1])))
        q = np.r_[q, q[:1]]
        x = np.linspace(0, w[-1], n, endpoint=False)
        pt.append(np.c_[np.interp(x, w, q[:, 0]), np.interp(x, w, q[:, 1])])
    rand = np.concatenate(pt)
    s1, z1 = M["s0"] + g.shape[1] * CEL, M["z0"] + g.shape[0] * CEL
    binnen = []
    for waar, h in zones:
        q = zeshoek(M["s0"], s1, M["z0"], z1, h, r)
        d = bemonster(M, q[:, 0], q[:, 1])
        q = q[(d > 0.0006) & waar(d, q[:, 0], q[:, 1])]
        d = bemonster(M, q[:, 0], q[:, 1])
        a = cKDTree(rand).query(q)[0]
        q = q[(a > np.minimum(0.55 * h, 0.0024)) & (d > 0.62 * rand_h(q[:, 0], q[:, 1]))]  # niet binnen de cirkel om een randstuk, anders valt dat stuk uit de driehoeken
        if binnen:
            q = q[cKDTree(np.concatenate(binnen)).query(q)[0] > 0.7 * h]
        binnen.append(q)
    x = np.concatenate([rand] + binnen)
    t = Delaunay(x).simplices
    a, b, c = x[t[:, 0]], x[t[:, 1]], x[t[:, 2]]
    kr = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]
    t[kr < 0] = t[kr < 0][:, ::-1]
    m = (a + b + c) / 3
    lang = np.maximum.reduce([np.linalg.norm(a - b, axis=1), np.linalg.norm(b - c, axis=1), np.linalg.norm(c - a, axis=1)])
    hou = np.abs(kr) > 1e-9
    for w in (m, (a + b) / 2, (b + c) / 2, (c + a) / 2):  # ook het midden van elke ribbe moet in het leer liggen
        hou &= bemonster(M, w[:, 0], w[:, 1]) > -0.0002
    hou &= lang < 0.012
    t = t[hou]
    i, j = L.buren(t)  # losse stukjes weg
    st = L.stukken(i, j, len(t))
    t = t[st == np.bincount(st).argmax()]
    u, t = np.unique(t, return_inverse=True)
    return x[u], t.reshape(-1, 3)


class Bouwsel:
    """Verzamelt lagen: punten met s, z, deelnummer, en per hoek een UV."""

    def __init__(self):
        self.v, self.f, self.uv, self.s, self.z, self.deel, self.mat, self.n = [], [], [], [], [], [], [], 0

    def voeg(self, v, f, uv, s, z, deel, mat):
        self.v.append(v), self.f.append(f + self.n), self.uv.append(uv), self.s.append(np.broadcast_to(s, len(v))), self.z.append(np.broadcast_to(z, len(v)))
        self.deel.append(np.full(len(v), deel)), self.mat.append(np.broadcast_to(mat, len(f)))
        self.n += len(v)

    def klaar(self):
        return dict(v=np.concatenate(self.v), f=np.concatenate(self.f), uv=np.concatenate(self.uv), s=np.concatenate(self.s), z=np.concatenate(self.z), deel=np.concatenate(self.deel), mat=np.concatenate(self.mat))


def schil(B, x, t, plek, buiten, binnen, uv_buiten, uv_binnen, deel, mat=0):
    """Twee lagen met een afgeronde rand ertussen. plek(s, z) -> punt en normaal; buiten, binnen = afstand langs de normaal per punt."""
    P, N = plek(x[:, 0], x[:, 1])
    e, _ = L.open_randen(t)
    rb = np.unique(e)
    # richting naar buiten in het vlak van het leer, uit de randen zelf
    d = x[e[:, 1]] - x[e[:, 0]]
    nr = np.c_[d[:, 1], -d[:, 0]] / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-12)
    u = np.zeros_like(x)
    np.add.at(u, e[:, 0], nr)
    np.add.at(u, e[:, 1], nr)
    u = u / (np.linalg.norm(u, axis=1, keepdims=True) + 1e-12)
    mid = (buiten + binnen) / 2
    half = (buiten - binnen) / 2
    rond = np.ones(len(x))
    rond[rb] = 0.55
    xm = x[rb] + u[rb] * np.minimum(half[rb], 0.0009)[:, None] * 0.6
    Pm, Nm = plek(xm[:, 0], xm[:, 1])
    n, k = len(x), np.full(len(x), -1)
    k[rb] = np.arange(len(rb))
    v = np.concatenate([P + N * (mid + half * rond)[:, None], P + N * (mid - half * rond)[:, None], Pm + Nm * mid[rb, None]])
    a, b = e[:, 0], e[:, 1]
    ma, mb = 2 * n + k[a], 2 * n + k[b]
    f = np.concatenate([t, t[:, ::-1] + n, np.c_[b, a, ma], np.c_[b, ma, mb], np.c_[ma, a + n, b + n], np.c_[ma, b + n, mb]])
    q = np.concatenate([x, x, xm])
    m = len(t)
    uv = np.concatenate([uv_buiten(q[f[:m]]), uv_binnen(q[f[m : 2 * m]]), uv_buiten(q[f[2 * m : 2 * m + 2 * len(e)]]), uv_binnen(q[f[2 * m + 2 * len(e) :]])])
    B.voeg(v, f, uv, q[:, 0], q[:, 1], deel, mat)
    return rb


# ================================================================ atlas


PXM = 3700.0  # beeldpunten per meter aan de buitenkant
PXB = 0.34 * PXM  # aan de binnenkant
TEX = 4096


def indeling(V):
    """Plek van elk eiland in de atlas: (linkerkant, onderkant, beeldpunten per meter, s0, z0, breedte, hoogte)."""
    uit, x = {}, 14
    for soort, k in (("buiten", PXM), ("binnen", PXB)):
        for pand in ("voor_r", "voor_l", "achter_l", "achter_r"):
            zz = np.linspace(LAAGST[pand] - 0.004, 1.095, 60)
            a, b = V.rand(pand, zz)
            s0, s1 = a.min() - 0.003, b.max() + 0.003
            w, h = (s1 - s0) * k, (zz[-1] - zz[0]) * k
            uit[soort, pand] = (x, 14, k, s0, zz[0], w, h)
            x += w + 16
    assert x < TEX, x
    x0 = uit["binnen", "voor_r"][0]
    y = 14 + max(uit["binnen", q][6] for q in PANDEN) + 24
    for naam, k, b, h in (("zak", PXM, ZAK["s1"] - ZAK["s0"] + 0.004, ZAK["boven"] - ZAK["onder"] + 0.020), ("zakbinnen", PXB, ZAK["s1"] - ZAK["s0"] + 0.004, ZAK["boven"] - ZAK["onder"] + 0.020)):
        uit[naam] = (x0, y, k, ZAK["s0"] - 0.002, ZAK["onder"] - 0.004, b * k, h * k)
        x0 += b * k + 20
    uit["metaal"] = (uit["binnen", "voor_r"][0], y + uit["zak"][6] + 24, PXM * 1.25, 0, 0, 0.25 * PXM * 1.25, 0.10 * PXM * 1.25)
    return uit


def naar_uv(vak):
    x, y, k, s0, z0, _, _ = vak
    return lambda q: np.stack([(x + (q[..., 0] - s0) * k) / TEX, (y + (q[..., 1] - z0) * k) / TEX], -1)


# ================================================================ vorm


def zoomlaag(M):
    """Laagste punt van het leer per kolom van het masker."""
    m = M["g"] > 0
    laag = np.where(m.any(0), M["z0"] + m.argmax(0) * CEL, np.nan)
    return M["s0"] + np.arange(m.shape[1]) * CEL, laag


def simnet(V, maskers):
    """Enkellaags net van vierhoeken per pand; de onderrand volgt de zoom, de bovenrand de riem."""
    v, f, s_, z_, deel, rij, kol, n = [], [], [], [], [], [], [], 0
    for i, pand in enumerate(PANDEN):
        sm, laag = zoomlaag(maskers[pand])
        a, b = V.rand(pand, 0.6)
        breed = np.linalg.norm(np.diff(V.punt(np.linspace(a, b, 40), 0.6), axis=0), axis=1).sum()
        nk = 5 if pand == "voor_r" else int(round(breed / MAAS))  # het smalle pand loopt spits toe: met meer kolommen worden de vierhoeken onderaan te smal en gaat het trillen
        u = np.linspace(0, 1, nk + 1)
        onder = np.empty(nk + 1)
        for k in range(nk + 1):
            a, b = V.rand(pand, ZOOM[pand])
            q = a + (b - a) * u[k]
            w = np.abs(sm - q) < 0.75 * (b - a) / nk + 0.002
            onder[k] = np.nanmin(np.where(np.isnan(laag[w]), 9, laag[w])) if w.any() and not np.isnan(laag[w]).all() else np.nan
        onder[onder > 1] = np.nan
        ok = ~np.isnan(onder)
        onder = np.interp(u, u[ok], onder[ok])
        for _ in range(2):
            q = np.r_[onder[0], onder, onder[-1]]
            onder = np.minimum(onder, (q[:-2] + q[2:]) / 2 * 0.5 + onder * 0.5 + 0.004)
        sb = [V.rand(pand, 1.08)[0] + (V.rand(pand, 1.08)[1] - V.rand(pand, 1.08)[0]) * w for w in u]
        boven = np.interp(np.degrees(V.hoek(np.array(sb))), np.degrees(V.th), V.riem, period=360) - 0.002
        nr = int(round((boven.mean() - onder.mean()) / MAAS))
        t = np.linspace(0, 1, nr + 1)[:, None]
        Z = boven[None] + (onder - boven)[None] * t
        a, b = V.rand(pand, Z)
        S = a + (b - a) * u[None]
        v.append(V.punt(S, Z).reshape(-1, 3))
        s_.append(S.ravel()), z_.append(Z.ravel()), deel.append(np.full(S.size, i))
        rij.append(np.repeat(np.arange(nr + 1), nk + 1)), kol.append(np.tile(np.arange(nk + 1), nr + 1))
        I = np.arange(S.size).reshape(S.shape) + n
        f.append(np.stack([I[1:, :-1], I[1:, 1:], I[:-1, 1:], I[:-1, :-1]], -1).reshape(-1, 4))
        n += S.size
    return dict(v=np.concatenate(v), f=np.concatenate(f), s=np.concatenate(s_), z=np.concatenate(z_), deel=np.concatenate(deel), rij=np.concatenate(rij), kol=np.concatenate(kol))


def omslag(V, pand, s, z):
    """1 op de omgeslagen en gestikte zijranden, 0 elders; ook de afstand tot de snijlijn (zonder rafels)."""
    a, b = V.rand(pand, z)
    d = np.minimum(s - a, b - s)
    return glad((0.0105 - d) / 0.0016) * (1 - rafelzone(pand, s, z, V)), d


def oneffen(s, z):
    """Het leer is nergens vlak: kleine bulten, bij de riem niet."""
    return (0.0007 * ruis(s, z, 0.045, 60, 2)) * glad((1.03 - z) / 0.05)


def zakrand(s):
    """Bovenrand van de zak: vooraan iets hoger, in het midden wat doorgezakt."""
    u = np.clip((s - ZAK["s0"]) / (ZAK["s1"] - ZAK["s0"]), 0, 1)
    return ZAK["boven"] - 0.013 * u - 0.006 * np.sin(np.pi * u)


def zakmasker():
    from scipy.ndimage import distance_transform_edt, gaussian_filter

    s0, z0 = ZAK["s0"] - 0.006, ZAK["onder"] - 0.006
    S, Z = np.meshgrid(np.arange(s0, ZAK["s1"] + 0.006, CEL), np.arange(z0, ZAK["boven"] + 0.006, CEL))
    m = (S > ZAK["s0"] + 0.0006 * ruis(0 * S, Z, 0.03, 71)) & (S < ZAK["s1"] + 0.0006 * ruis(0 * S, Z, 0.03, 72)) & (Z > ZAK["onder"] + 0.0006 * ruis(S, 0 * Z, 0.03, 73)) & (Z < zakrand(S))
    hoek = np.minimum(S - ZAK["s0"], ZAK["s1"] - S) + (Z - ZAK["onder"])
    m &= hoek > 0.013  # afgeschuinde onderhoeken
    d = (distance_transform_edt(m) - distance_transform_edt(~m)) * CEL
    return dict(g=gaussian_filter(d, 1.5).astype(np.float32), s0=s0, z0=z0)


def sleutelmasker(lang, kop, steel, bek):
    """Steeksleutel plat, langs x: de bek bij x = lang, het andere eind bij 0."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter

    x0, y0 = -0.020, -0.025
    X, Y = np.meshgrid(np.arange(x0, lang + 0.025, CEL), np.arange(y0, 0.025, CEL))
    m = _stuk(X, Y, (0, 0), (lang, 0), steel * 1.05, steel * 0.92) < 0
    m |= np.hypot(X - lang, (Y - 0) * 1.03) < kop
    a = math.radians(15)
    u, w = (X - lang) * math.cos(a) + Y * math.sin(a), -(X - lang) * math.sin(a) + Y * math.cos(a)
    m &= ~((u > 0.06 * kop) & (np.abs(w) < bek)) & ~(np.hypot(u - 0.06 * kop, w) < bek)
    m |= (np.hypot(X, Y) < steel * 1.7) & (np.hypot(X, Y) > steel * 0.85)
    d = (distance_transform_edt(m) - distance_transform_edt(~m)) * CEL
    return dict(g=gaussian_filter(d, 1.2).astype(np.float32), s0=x0, z0=y0)


SLEUTELS = (dict(lang=0.178, kop=0.0180, steel=0.0062, bek=0.0080, dik=0.0033, s=0.097, z=1.028, scheef=-1.5), dict(lang=0.150, kop=0.0112, steel=0.0046, bek=0.0050, dik=0.0025, s=0.1355, z=1.000, scheef=-4.0))


def terug(V, q):
    """Van een punt in de ruimte naar s, z en de afstand tot het vlak van het leer (positief = naar buiten)."""
    s = np.interp(np.arctan2(q[:, 0], -q[:, 1]), V.t_van, V.s_van)
    x, n, _, _ = V.met_normaal(s, q[:, 2])
    return s, q[:, 2], ((q - x) * n).sum(1)


def klinknagel(B, o, n, a, r, vak, deel, mat, segm=14):
    """Bolle kop met een randje, op punt o met normaal n."""
    b = np.cross(n, a)
    prof = [(1.0, -0.4), (1.0, 0.12), (0.86, 0.34), (0.55, 0.52), (0.0, 0.60)]
    v, f, h = [], [], np.arange(segm) * 2 * np.pi / segm
    for k, (ra, ho) in enumerate(prof[:-1]):
        v.append(o + r * ra * (np.cos(h)[:, None] * a + np.sin(h)[:, None] * b) + n * r * ho)
        if k:
            i, j = np.arange(segm) + (k - 1) * segm, (np.arange(segm) + 1) % segm + (k - 1) * segm
            f += [np.c_[i, j, j + segm], np.c_[i, j + segm, i + segm]]
    v.append((o + n * r * prof[-1][1])[None])
    i = np.arange(segm) + (len(prof) - 2) * segm
    f.append(np.c_[i, (np.arange(segm) + 1) % segm + (len(prof) - 2) * segm, np.full(segm, (len(prof) - 1) * segm)])
    v, f = np.concatenate(v), np.concatenate(f)
    x, y, k = vak[0], vak[1], vak[2]
    q = v - o
    uv = np.stack([(x + (0.236 + q @ a) * k) / TEX, (y + (0.012 + q @ b) * k) / TEX], -1)
    B.voeg(v, f, uv[f], 0, 0, deel, mat)


def stap_vorm(p):
    from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter

    r = np.random.default_rng(ZAAD)
    V = Vlak(p)
    A = indeling(V)
    B, W = Bouwsel(), Bouwsel()
    maskers = {}
    for i, pand in enumerate(PANDEN):
        M = maskers[pand] = masker(V, pand)
        np.savez(p.w(f"masker_{pand}.npz"), **M)
        kapot = lambda s, z: rafelzone(pand, s, z, V)
        fijn = lambda s, z: np.maximum(kapot(s, z), glad((z - 1.035) / 0.01))
        rand_h = lambda s, z: 0.0030 - 0.0017 * fijn(s, z) - 0.0012 * (1 - fijn(s, z)) * (np.minimum(s - V.rand(pand, z)[0], V.rand(pand, z)[1] - s) > 0.004)
        x, t = driehoeken(M, rand_h, [(lambda d, s, z: d < 0.0048 + 0.001 * kapot(s, z), 0.0021), (lambda d, s, z: d < 0.0125, 0.0029), (lambda d, s, z: d >= 0.0, 0.0044)], r)
        o, _ = omslag(V, pand, x[:, 0], x[:, 1])
        dun = 1 - 0.30 * kapot(x[:, 0], x[:, 1])
        w = oneffen(x[:, 0], x[:, 1])
        schil(B, x, t, lambda s, z: V.met_normaal(s, z)[:2], w + HALF * dun + 0.0007 * o * glad((1.06 - x[:, 1]) / 0.01), w - HALF * dun, naar_uv(A["buiten", pand]), naar_uv(A["binnen", pand]), i)
        print("  ", pand, len(x), "punten", len(t), "driehoeken per laag", flush=True)

    # ---- sleutels: plat, star, net los van het leer
    top_h = []
    for k, q in enumerate(SLEUTELS):
        M = sleutelmasker(q["lang"], q["kop"], q["steel"], q["bek"])
        x, t = driehoeken(M, lambda s, z: 0.0013 + 0 * s, [(lambda d, s, z: d < 0.0022, 0.0011), (lambda d, s, z: d >= 0, 0.0022)], r)
        d = bemonster(M, x[:, 0], x[:, 1])
        half = q["dik"] * np.sqrt(np.clip(1 - (1 - np.clip(d / 0.0011, 0, 1)) ** 2, 0.05, 1))
        steel = glad((x[:, 0] - 0.018) / 0.004) * glad((q["lang"] - q["kop"] * 1.1 - x[:, 0]) / 0.004)
        half = half * (1 - 0.10 * steel) - 0.0009 * steel * glad((d - 0.0017) / 0.0009)
        zm = q["z"] - q["lang"] / 2
        o, n, a, b = V.met_normaal(np.array([q["s"]]), np.array([zm]))
        # langs de sleutel de koorde van het vlak volgen
        P2 = V.punt(q["s"], np.array([q["z"], q["z"] - q["lang"]]))
        b = E(P2[0] - P2[1])
        a = E(a[0] - (a[0] @ b) * b)
        n = np.cross(a, b)
        c, s_ = math.cos(math.radians(q["scheef"])), math.sin(math.radians(q["scheef"]))
        b, a = c * b + s_ * a, c * a - s_ * b
        o = P2.mean(0)
        plek = lambda y, z: (o + (y - q["lang"] / 2)[:, None] * b - z[:, None] * a, np.tile(n, (len(y), 1)))
        Q = plek(x[:, 0], x[:, 1])[0]
        h = terug(V, Q - half[:, None] * n)[2]
        o = o + n * (HALF + 0.0016 - h.min())  # 1,6 mm: ruimte voor de bultjes in het leer
        vak = A["metaal"]
        uv = lambda y: np.stack([(vak[0] + (y[..., 0] + 0.021) * vak[2]) / TEX, (vak[1] + (y[..., 1] + 0.024 + 0.045 * k) * vak[2]) / TEX], -1)
        schil(W, x, t, plek, half, -half, uv, uv, k)
        s, z, h = terug(V, plek(x[:, 0], x[:, 1])[0] + half[:, None] * n)
        top_h.append(np.c_[s, z, h])
    top_h = np.concatenate(top_h)

    # ---- zak: ligt op het leer, bolt over de sleutels
    M = zakmasker()
    H = np.zeros((M["g"].shape[0] + 200, M["g"].shape[1]), np.float32)
    ij = np.round(np.c_[(top_h[:, 1] - M["z0"]) / CEL, (top_h[:, 0] - M["s0"]) / CEL]).astype(int)
    ok = (ij[:, 0] >= 0) & (ij[:, 0] < H.shape[0]) & (ij[:, 1] >= 0) & (ij[:, 1] < H.shape[1])
    np.maximum.at(H, (ij[ok, 0], ij[ok, 1]), top_h[ok, 2])
    H = maximum_filter(H, 11)
    ruim = np.maximum(gaussian_filter(maximum_filter(H, 41), 11), H)
    ruim = gaussian_filter(maximum_filter(ruim, 5), 3)
    np.savez(p.w("zak.npz"), g=M["g"], s0=M["s0"], z0=M["z0"], ruim=ruim)
    x, t = driehoeken(M, lambda s, z: 0.0022 + 0 * s, [(lambda d, s, z: d < 0.012, 0.0022), (lambda d, s, z: d >= 0, 0.0034)], r)

    def hoogte(s, z):
        """Afstand van het vlak tot de binnenkant van de zak."""
        d = bemonster(M, s, z)
        open_ = zakrand(s) - z
        zij = np.minimum(np.minimum(s - ZAK["s0"], ZAK["s1"] - s), z - ZAK["onder"])
        h = map_coordinates(ruim, np.stack([(z - M["z0"]) / CEL, (s - M["s0"]) / CEL]), order=1, mode="nearest")
        lucht = 0.0035 * np.exp(-open_ / 0.05) * glad(zij / 0.03)
        laag = HALF + 0.0003 + oneffen(s, z)
        return laag + np.maximum(h + 0.0005 - laag, lucht) * glad((zij - 0.003) / 0.013), d

    h, d = hoogte(x[:, 0], x[:, 1])
    dik = 0.0021 + 0.0008 * glad((0.0150 - (zakrand(x[:, 0]) - x[:, 1])) / 0.0015)
    schil(B, x, t, lambda s, z: V.met_normaal(s, z)[:2], h + dik, h, naar_uv(A["zak"]), naar_uv(A["zakbinnen"]), 4)
    print("   zak", len(x), len(t), "grootste afstand binnenkant mm", round(h.max() * 1e3, 1), flush=True)
    for s in (ZAK["s0"] + 0.0075, ZAK["s1"] - 0.0075):
        for dz, ra in ((0.0075, 0.0046),):
            z = zakrand(s) - dz
            o, n, a, _ = V.met_normaal(np.array([s]), np.array([z]))
            h1 = hoogte(np.array([s]), np.array([z]))[0][0] + 0.0029
            klinknagel(B, o[0] + n[0] * h1, n[0], a[0], ra, A["metaal"], 5, 1)
            B.s[-1], B.z[-1] = np.full(len(B.v[-1]), s), np.full(len(B.v[-1]), z)
    rok, sl = B.klaar(), W.klaar()
    net = simnet(V, maskers)
    np.savez(p.w("rok.npz"), **rok)
    np.savez(p.w("sleutels.npz"), **sl)
    np.savez(p.w("net.npz"), **net)
    print("   rok", len(rok["v"]), "punten", len(rok["f"]), "driehoeken; sleutels", len(sl["f"]), "; simnet", len(net["v"]), len(net["f"]) * 2, flush=True)


# ================================================================ textuur


def palet(p):
    """De kleuren van het borststuk, van koel donker naar warm roest, op volgorde van warmte (256 stappen), en zijn ruwheid."""
    from scipy.ndimage import gaussian_filter, gaussian_filter1d

    d = p.lees("borststuk")
    k = d["kleur"][330:1110, 200:880].astype(float)
    k = np.stack([gaussian_filter(k[..., i], 5) for i in range(3)], -1).reshape(-1, 3)
    warm = k @ [0.75, 0.25, -0.75]
    k = k[np.argsort(warm)]
    n = len(k) // 256
    lut = k[: n * 256].reshape(256, n, 3).mean(1)
    return gaussian_filter1d(lut, 5, axis=0, mode="nearest"), float(d["orm"][330:1110, 200:880, 1].mean()), k.mean(0)


def gelijk(x):
    """Ruis naar een gelijke verdeling 0..1."""
    from scipy.special import ndtr

    return ndtr(x / 1.05)


def krassen(vorm, k, r, dichtheid, lang, dik, krom=1.0):
    """Gebogen krasjes als masker 0..1; dichtheid per cm2, lengte en dikte in meter."""
    from PIL import Image, ImageDraw

    H, B = vorm
    im = Image.new("L", (B * 2, H * 2), 0)
    pen = ImageDraw.Draw(im)
    for _ in range(int(H * B / k**2 * 1e4 * dichtheid)):
        x, y, a = r.random() * B, r.random() * H, r.random() * 2 * np.pi
        l_ = lang * np.exp(r.normal() * 0.6) * k
        n = 9
        da = r.normal() * 0.28 * krom + r.normal(size=n) * 0.16 * krom
        q = [(x, y)]
        for j in range(n):
            a += da[j]
            q.append((q[-1][0] + math.cos(a) * l_ / n, q[-1][1] + math.sin(a) * l_ / n))
        w = max(1, dik * np.exp(r.normal() * 0.35) * k * 2)
        t = int(90 + 165 * r.random())
        for j in range(n):
            pen.line([(q[j][0] * 2, q[j][1] * 2), (q[j + 1][0] * 2, q[j + 1][1] * 2)], fill=t, width=int(round(w * (0.5 + 0.5 * math.sin(math.pi * (j + 0.7) / n)) + 0.3)))
    return np.asarray(im.resize((B, H), Image.LANCZOS), np.float32)[::-1] / 255.0


def putjes(vorm, k, r, dichtheid, straal):
    """Prikgaatjes: masker van het gat en van het lichte randje eromheen."""
    H, B = vorm
    gat, rand = np.zeros(vorm, np.float32), np.zeros(vorm, np.float32)
    for _ in range(int(H * B / k**2 * 1e4 * dichtheid)):
        x, y, s = r.random() * B, r.random() * H, straal * np.exp(r.normal() * 0.4) * k
        m = int(s * 3 + 3)
        i0, i1, j0, j1 = max(0, int(y) - m), min(H, int(y) + m), max(0, int(x) - m), min(B, int(x) + m)
        if i1 <= i0 or j1 <= j0:
            continue
        Y, X = np.mgrid[i0:i1, j0:j1]
        c = r.normal() * 0.6
        d = np.hypot(X - x + c * (Y - y), (Y - y) / (1 + r.random())) / s
        gat[i0:i1, j0:j1] = np.maximum(gat[i0:i1, j0:j1], 1 - glad((d - 0.7) / 0.5))
        kant = np.clip(0.5 + 0.8 * ((X - x) * r.normal() + (Y - y) * r.normal()) / (s + 1e-6), 0, 1)
        rand[i0:i1, j0:j1] = np.maximum(rand[i0:i1, j0:j1], np.exp(-(((d - 1.45) / 0.38) ** 2)) * kant)
    return gat, rand


def stap_textuur(p):
    from PIL import Image
    from scipy.ndimage import gaussian_filter

    V = Vlak(p)
    A = indeling(V)
    lut, ruw0, gem = palet(p)
    print("   borststuk: gemiddelde kleur", gem.round(3), "ruwheid", round(ruw0, 3), flush=True)
    kleur, ruw, hoog, schaal = np.tile(gem.astype(np.float32), (TEX, TEX, 1)), np.full((TEX, TEX), 0.8, np.float32), np.zeros((TEX, TEX), np.float32), np.ones((TEX, TEX), np.float32) * PXM
    licht = np.array([0.66, 0.41, 0.235])  # afgesleten randen en krassen
    taan = np.array([0.47, 0.325, 0.215])  # uitgedroogd leer bij de zoom
    Z_ = p.lees("zak")
    zak = {"g": Z_["g"], "s0": float(Z_["s0"]), "z0": float(Z_["z0"])}
    meng = lambda c, naar, a: c + (naar - c) * np.asarray(a)[..., None]
    for nr, (sleutel, vak) in enumerate(A.items()):
        x, y, k, s0, z0, b, h = vak
        x, y, b, h = int(x) - 6, int(y) - 6, int(b) + 12, int(h) + 12
        if sleutel == "metaal":
            continue
        S, Z = np.meshgrid(s0 + (np.arange(b) + 0.5 - 6 + (int(vak[0]) - vak[0])) / k, z0 + (np.arange(h) + 0.5 - 6 + (int(vak[1]) - vak[1])) / k)
        r = np.random.default_rng(ZAAD + 900 + nr)
        soort, pand = sleutel if isinstance(sleutel, tuple) else (sleutel, None)
        binnen = soort in ("binnen", "zakbinnen")
        verz = 0.31 if soort == "zak" else 0.0  # de zak is uit een ander stuk leer gesneden
        # vlekken: koel donker tegen warm roest, met de kleuren van het borststuk
        v = 0.80 * ruis(S + verz, Z, 0.048, 90, 3) + 0.62 * ruis(S + verz, Z, 0.012, 91, 3)
        toon = np.clip(gelijk(v - 0.10), 0, 0.999)
        c = lut[(toon * 255).astype(int)]
        c = c * (1 + 0.11 * ruis(S + verz, Z, 0.070, 92, 2) + 0.10 * ruis(S, Z, 0.0065, 93, 2))[..., None]
        korrel = ruis(S, Z, 0.0016, 94, 2)
        nerf = np.abs(ruis(S, Z, 0.0042, 95, 2))  # fijne plooitjes in het leer
        c = c * (1 + 0.10 * korrel - 0.20 * np.exp(-nerf / 0.10))[..., None]
        hg = 0.000035 * korrel - 0.00007 * np.exp(-nerf / 0.12) + 0.00025 * ruis(S, Z, 0.020, 96, 2)
        rw = ruw0 + 0.07 + 0.05 * korrel + 0.08 * (0.5 - toon)
        # vuil: grote donkere en stoffige plekken
        vuil = glad((ruis(S, Z, 0.16, 97, 3) - 0.25) / 1.1)
        c = c * (1.06 - 0.32 * vuil)[..., None]
        if soort == "buiten":
            M = dict(np.load(p.w(f"masker_{pand}.npz")))
            M["s0"], M["z0"] = float(M["s0"]), float(M["z0"])
            d = bemonster(M, S, Z).astype(np.float32)
            kapot = rafelzone(pand, S, Z, V)
            o, dz = omslag(V, pand, S, Z)
        elif soort == "zak":
            d, kapot, dz = bemonster(zak, S, Z).astype(np.float32), 0 * S, None
        else:
            d, kapot, dz = None, 0 * S, None
        if not binnen:
            dun, dik = krassen(S.shape, k, r, 3.2, 0.0075, 0.00034, 0.7), krassen(S.shape, k, r, 1.3, 0.0110, 0.00065, 0.6)
            waar = 0.55 + 0.45 * glad((ruis(S, Z, 0.05, 98) + 0.6) / 1.2)
            kr = np.clip(0.55 * dun + 0.75 * dik, 0, 1) * waar
            c = meng(c, licht * (0.86 + 0.18 * ruis(S, Z, 0.03, 99))[..., None], 0.85 * kr)
            hg = hg + 0.00010 * gaussian_filter(kr, 0.7) - 0.00013 * np.roll(gaussian_filter(kr, 0.9), 2, 0)
            gat, rand = putjes(S.shape, k, r, 0.32, 0.0008)
            c = meng(c * (1 - 0.70 * gat)[..., None], licht, 0.85 * rand)
            hg = hg - 0.0005 * gat + 0.00012 * rand
            rw = rw - 0.10 * kr
            # kapot leer bij de zoom: droog, licht, met rafelige vezels
            droog = np.clip(kapot * (0.55 * np.exp(-np.maximum(d, 0) / 0.022) + 0.30 * glad((0.5 + ruis(S, Z, 0.03, 100, 2)) / 1.4)), 0, 0.85)
            c = meng(c, taan * (1 + 0.16 * ruis(S, Z, 0.012, 101, 2) + 0.10 * korrel)[..., None], droog)
            rw = rw + 0.08 * droog
            # snijrand: afgesleten, licht; vlak daarbinnen een donkere lijn
            ruwrand = 0.7 + 0.5 * ruis(S, Z, 0.008, 102, 2)
            c = c * (1 - 0.22 * np.exp(-(((d - 0.0026) / 0.0011) ** 2)))[..., None]
            c = meng(c, licht, np.clip(0.80 * (1 - glad((d - 0.0003) / 0.0011)) * ruwrand, 0, 0.9))
        else:
            c = meng(c, np.array([0.30, 0.225, 0.165]) * (1 + 0.12 * ruis(S, Z, 0.03, 103, 2) + 0.10 * korrel)[..., None], 0.72)
            rw = rw + 0.12
            hg = hg * 0.6

        def stiksel(q, langs, plek, stukjes=0.0046):
            """Rij steken op afstand `plek` van de rand: een groefje met draad erin."""
            nonlocal c, hg
            groef = np.exp(-(((q - plek) / 0.0011) ** 2))
            f = (langs / stukjes) % 1.0
            steek = np.exp(-(((q - plek) / 0.00050) ** 2)) * glad(f / 0.12) * glad((0.74 - f) / 0.12)
            sleet = glad((ruis(S, Z, 0.022, 104) + 1.1) / 0.6)  # hier en daar is de draad weg
            c = c * (1 - 0.34 * groef)[..., None]
            c = meng(c, np.array([0.60, 0.42, 0.27]), 0.62 * steek * sleet)
            hg = hg - 0.00022 * groef + 0.00040 * steek * sleet

        if soort == "buiten":
            heel = 1 - kapot
            cc, hh = c, hg
            stiksel(dz, Z, 0.0072)
            c, hg = cc + (c - cc) * heel[..., None], hh + (hg - hh) * heel
            c = c * (1 - 0.30 * np.exp(-(((dz - 0.0112) / 0.0012) ** 2)) * heel)[..., None]  # de rand van de omslag
            c = c * (1 - 0.45 * (1 - glad((V.top(S[0])[None] - Z) / 0.016)))[..., None]  # onder de riem
            if pand == "voor_l":  # schaduw en vuil rond en achter de zak
                dzak = bemonster(zak, S, Z)
                in_ = (S > ZAK["s0"] - 0.01) & (S < ZAK["s1"] + 0.01) & (Z > ZAK["onder"] - 0.01) & (Z < ZAK["boven"] + 0.01)
                c = c * (1 - 0.42 * np.where(in_, glad((dzak + 0.0045) / 0.0045), 0))[..., None]
        if soort == "zak":
            boven = zakrand(S) - Z
            zij = np.minimum(np.minimum(S - ZAK["s0"], ZAK["s1"] - S), np.minimum(Z - ZAK["onder"], (S - ZAK["s0"] + Z - ZAK["onder"] - 0.013) * 0.707))
            zij = np.minimum(zij, (ZAK["s1"] - S + Z - ZAK["onder"] - 0.013) * 0.707)
            stiksel(zij, S + Z, 0.0050)
            stiksel(boven, S, 0.0130)
            c = c * (1 - 0.25 * np.exp(-(((boven - 0.0165) / 0.0014) ** 2)))[..., None]
        vakje = np.s_[y : y + h, x : x + b]
        kleur[vakje], ruw[vakje], hoog[vakje], schaal[vakje] = np.clip(c, 0.02, 0.92), np.clip(rw, 0.35, 0.97), hg, k
        print("   vak", sleutel, S.shape, flush=True)
    # metaal: gebruikt staal met roest in de laagtes, en messing voor de klinknagels
    x, y, k, _, _, b, h = A["metaal"]
    x, y, b, h = int(x) - 6, int(y) - 6, int(b) + 12, int(h) + 12
    r = np.random.default_rng(ZAAD + 990)
    S, Z = np.meshgrid(np.arange(b) / k, np.arange(h) / k)
    roest = glad((ruis(S, Z, 0.014, 110, 3) + 0.15) / 1.0)
    c = np.array([0.46, 0.425, 0.385]) * (1 + 0.10 * ruis(S, Z, 0.006, 111, 2) + 0.05 * ruis(S, Z, 0.0012, 112))[..., None]
    c = meng(c, np.array([0.36, 0.235, 0.15]) * (1 + 0.2 * ruis(S, Z, 0.004, 113, 2))[..., None], 0.62 * roest)
    kr = krassen(S.shape, k, r, 3.0, 0.006, 0.00012, 0.3)
    c = meng(c, np.array([0.68, 0.64, 0.58]), 0.5 * kr)
    messing = glad((S - 0.222 - 6 / k) / 0.001)
    c = meng(c, np.array([0.50, 0.36, 0.22]) * (1 + 0.15 * ruis(S, Z, 0.002, 114))[..., None], messing)
    vakje = np.s_[y : y + h, x : x + b]
    kleur[vakje], ruw[vakje] = np.clip(c, 0, 1), np.clip(0.42 + 0.30 * roest - 0.08 * kr, 0.2, 0.9)
    hoog[vakje], schaal[vakje] = 0.00005 * ruis(S, Z, 0.0025, 115, 2) - 0.00004 * roest - 0.00003 * kr, k
    gx, gy = (np.roll(hoog, -1, 1) - np.roll(hoog, 1, 1)) / 2 * schaal, (np.roll(hoog, -1, 0) - np.roll(hoog, 1, 0)) / 2 * schaal
    n = E(np.stack([-gx, -gy, np.ones_like(gx)], -1))
    acht = lambda q: (np.clip(q[::-1], 0, 1) * 255).round().astype(np.uint8)
    Image.fromarray(acht(kleur)).save(p.w("schort_kleur.png"))
    Image.fromarray(acht(ruw)).save(p.w("schort_ruwheid.png"))
    Image.fromarray(acht(n * 0.5 + 0.5)).save(p.w("schort_normal.png"))


# ================================================================ botten en gewichten


SMEER = 0.045  # straal waarover de gewichten van de broek langs de riem worden uitgesmeerd
KETENS = {"voor_r": (2, 5), "voor_l": (3, 5), "achter_l": (3, 4), "achter_r": (2, 4)}


def ketens(V, net):
    """Per keten: pand, kolom, de plaats binnen de breedte (0..1) en de gewrichten van boven naar beneden (hoogtes)."""
    uit = []
    for pand, (nk, nr) in KETENS.items():
        i = PANDEN.index(pand)
        m = net["deel"] == i
        for k in range(nk):
            u = (k + 0.5) / nk
            onder = np.interp(u, net["kol"][m][net["rij"][m] == net["rij"][m].max()] / net["kol"][m].max(), net["z"][m][net["rij"][m] == net["rij"][m].max()])
            zb = 1.038 if pand.startswith("voor") else 1.030  # midden in de overgang van de riem naar de ketens: zo rekt die overgang het minst als het been omhoog gaat
            z = zb + (onder + 0.012 - zb) * np.linspace(0, 1, nr + 1) ** 1.0
            a, b = V.rand(pand, z)
            uit.append(dict(pand=pand, kolom=k + 1, u=u, z=z, x=V.punt(a + (b - a) * u, z)))
    return uit


def ketengewicht(K, pand, u, z):
    """Gewicht op de ketens van een pand: over de breedte en langs de keten vloeiend. Geeft (n, 4) botnummers en gewichten; nummer = volgorde in de lijst van alle schortbotten."""
    begin, q = 0, []
    for k in K:
        if k["pand"] == pand:
            q.append((begin, k))
        begin += len(k["z"]) - 1
    n = len(u)
    uk = np.array([k["u"] for _, k in q])
    t = np.interp(u, uk, np.arange(len(q)))
    i0 = np.minimum(t.astype(int), len(q) - 2)
    f = t - i0
    f = f * f * (3 - 2 * f)
    bot, gew = np.zeros((n, 4), int), np.zeros((n, 4))
    for j, (i, w) in enumerate(((i0, 1 - f), (i0 + 1, f))):
        for c, (b0, k) in enumerate(q):
            m = i == c
            if not m.any():
                continue
            zz = k["z"]
            nr = len(zz) - 1
            mid = (zz[:-1] + zz[1:]) / 2
            h = np.interp(-z[m], -mid, np.arange(nr))
            a = np.minimum(h.astype(int), nr - 2)
            g = h - a
            g = glad((g - 0.12) / 0.76)
            bot[m, 2 * j], bot[m, 2 * j + 1] = b0 + a, b0 + a + 1
            gew[m, 2 * j], gew[m, 2 * j + 1] = w[m] * (1 - g), w[m] * g
    return bot, gew


def vast(z):
    """1 langs de riem, vloeiend naar 0."""
    return glad((z - 1.054) / 0.020)


def riemdeel(z, voor):
    """Deel van het gewicht dat de broek onder de riem volgt; begint lager dan `vast`, zodat het vaste stuk nergens aan de schortbotten hangt. Vooraan kort (daar gaat het been omhoog), achteraan lang (daar verschuift de riem tegenover de heup)."""
    return np.where(voor, glad((z - 1.020) / 0.034), glad((z - 0.992) / 0.062))


def beperk(bot, gew, n=4):
    """Hoogstens n botten per punt, som 1; dubbele nummers samen."""
    uit_b, uit_g = np.zeros((len(bot), n), int), np.zeros((len(bot), n))
    o = np.argsort(bot, 1, kind="stable")
    b, g = np.take_along_axis(bot, o, 1), np.take_along_axis(gew, o, 1).copy()
    for k in range(b.shape[1] - 1, 0, -1):
        m = b[:, k] == b[:, k - 1]
        g[m, k - 1] += g[m, k]
        g[m, k] = 0
    o = np.argsort(-g, 1, kind="stable")[:, :n]
    uit_b, uit_g = np.take_along_axis(b, o, 1), np.take_along_axis(g, o, 1)
    uit_g[uit_g < 0.004] = 0
    return uit_b, uit_g / uit_g.sum(1, keepdims=True)


def riemgewicht(p, V, x):
    """Gewichten van de onderkant van de riem recht boven elk punt, uitgemiddeld: daar zit het leer aan vast. Met de hoogte veranderen ze niet, anders rekt het vaste stuk."""
    from scipy.spatial import cKDTree

    d = p.lees("lijf")
    rand = lambda q: np.interp(np.degrees(np.arctan2(q[:, 0], -q[:, 1])), np.degrees(V.th), V.riem, period=360)
    s = np.interp(np.arctan2(x[:, 0], -x[:, 1]), V.t_van, V.s_van)
    x = V.punt(s, rand(x) - 0.004)
    m = (np.abs(d["v"][:, 2] - rand(d["v"]) + 0.004) < 0.010) & (np.abs(d["v"][:, 0]) < 0.2) & (d["v"][:, 1] < 0.13) & (d["v"][:, 1] > -0.135)
    namen = p.lees("skelet")["namen"].tolist()
    hand = np.array([any(k in n for k in ("arm", "hand", "thumb", "index", "middle", "ring", "pinky")) for n in namen])
    m &= (hand[d["bot"]] * d["gew"]).sum(1) < 0.01
    i = np.flatnonzero(m)
    i = i[:: max(1, len(i) // 24000)]
    G = np.zeros((len(i), len(namen)))
    for c in range(d["bot"].shape[1]):
        np.add.at(G, (np.arange(len(i)), d["bot"][i, c]), d["gew"][i, c])
    # grofweg uitsmeren: de riem zelf rekt in sommige standen tientallen procenten, het leer mag dat niet overnemen
    a, j = cKDTree(d["v"][i]).query(x, 2500)
    w = np.exp(-((a / SMEER) ** 2))
    w /= w.sum(1, keepdims=True)
    W = np.einsum("nk,nkb->nb", w, G[j]) if len(x) < 4000 else np.concatenate([np.einsum("nk,nkb->nb", w[k : k + 2000], G[j[k : k + 2000]]) for k in range(0, len(x), 2000)])
    return W


def alle_gewichten(p, V, K, x, s, z, deel, nbot):
    """Rendernet of simulatienet: ketens, met langs de riem de gewichten van de broek. Nummers: eerst Manny en haar, dan de schortbotten."""
    bot, gew = np.zeros((len(x), 12), int), np.zeros((len(x), 12))
    for i, pand in enumerate(PANDEN):
        m = np.flatnonzero((deel == i) | ((deel >= 4) & (pand == "voor_l")))
        a, b = V.rand(pand, z[m])
        bb, gg = ketengewicht(K, pand, np.clip((s[m] - a) / (b - a), 0, 1), z[m])
        bot[m, :4], gew[m, :4] = bb + nbot, gg
    f = riemdeel(z, (deel <= 1) | (deel >= 4))
    W = np.zeros((len(x), nbot))
    m = f > 0
    if m.any():
        W[m] = riemgewicht(p, V, x[m])
    o = np.argsort(-W, 1)[:, :4]
    g = np.take_along_axis(W, o, 1)
    g = g / np.maximum(g.sum(1, keepdims=True), 1e-9)
    bot[:, 4:8], gew[:, 4:8] = o, g * f[:, None]
    gew[:, :4] *= (1 - f)[:, None]
    return beperk(bot[:, :8], gew[:, :8])


# ================================================================ bouw


def materiaal(p):
    import bpy

    uit = []
    beeld = {}
    for soort in ("kleur", "ruwheid", "normal"):
        im = bpy.data.images.load(p.w(f"schort_{soort}.png"), check_existing=False)
        im.name = "LV01_schort_" + soort
        if soort != "kleur":
            im.colorspace_settings.name = "Non-Color"
        im.pack()
        beeld[soort] = im
    for naam, metaal in (("LV01_schort_leer", 0.0), ("LV01_schort_metaal", 0.85)):
        m = bpy.data.materials.new(naam)
        m.use_nodes = True
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        T = {}
        for soort, im in beeld.items():
            T[soort] = nt.nodes.new("ShaderNodeTexImage")
            T[soort].image = im
        nm = nt.nodes.new("ShaderNodeNormalMap")
        for a, c in ((T["kleur"].outputs[0], b.inputs["Base Color"]), (T["ruwheid"].outputs[0], b.inputs["Roughness"]), (T["normal"].outputs[0], nm.inputs["Color"]), (nm.outputs[0], b.inputs["Normal"])):
            nt.links.new(a, c)
        b.inputs["Metallic"].default_value = metaal
        b.inputs["Specular IOR Level"].default_value = 0.5 if metaal else 0.35
        uit.append(m)
    return uit


def maak_object(naam, v, f, coll, sk, uv=None, mats=(), mat=None):
    import bpy

    me = bpy.data.meshes.new(naam)
    me.from_pydata([], [], [])
    n = f.shape[1]
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, n, dtype=np.int32))
    if uv is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
    for m in mats:
        me.materials.append(m)
    if mat is not None:
        me.polygons.foreach_set("material_index", mat.astype(np.int32))
    me.update(calc_edges=True)
    me.shade_smooth()
    assert not me.validate(), naam
    o = bpy.data.objects.new(naam, me)
    coll.objects.link(o)
    o.parent = sk
    return o


def zet_groepen(o, namen, bot, gew):
    for k in np.unique(bot[gew > 0]):
        g = o.vertex_groups.new(name=namen[k])
        m = ((bot == k) & (gew > 0)).any(1)
        i = np.flatnonzero(m)
        w = np.where(bot[i] == k, gew[i], 0).sum(1)
        q = np.round(w, 6)
        for waarde in np.unique(q):
            g.add(i[q == waarde].tolist(), float(waarde), "REPLACE")


def zet_ketens(sk, K):
    """Bladketens onder pelvis; geeft de namen en de controle op de botten die er al waren."""
    import bpy

    voor = {b.name: (np.array(b.matrix_local), b.parent.name if b.parent else None, b.length) for b in sk.data.bones}
    orde, namen = list(voor), []
    bpy.context.view_layer.objects.active = sk
    bpy.ops.object.mode_set(mode="EDIT")
    for k in K:
        ouder = "pelvis"
        for i in range(len(k["z"]) - 1):
            naam = f"LV01_schort_{k['pand']}_{k['kolom']}_{i + 1}"
            b = sk.data.edit_bones.new(naam)
            b.head, b.tail, b.use_connect, b.use_deform = k["x"][i].tolist(), k["x"][i + 1].tolist(), False, True
            b.parent = sk.data.edit_bones[ouder]
            mid = (k["x"][i] + k["x"][i + 1]) / 2
            b.align_roll((float(mid[0]), float(mid[1]), 0.0))  # de z-as van het bot wijst van het lichaam weg
            ouder = naam
            namen.append(naam)
    bpy.ops.object.mode_set(mode="OBJECT")
    ver = max(float(np.abs(np.array(sk.data.bones[n].matrix_local) - v[0]).max()) for n, v in voor.items())
    return namen, {"rust_grootste_verschil": ver, "volgorde_gelijk": [b.name for b in sk.data.bones if b.name in voor] == orde, "bestaand": len(orde), "toegevoegd": len(namen)}


def stap_bouw(p):
    import bpy

    V = Vlak(p)
    rok, sl, net = p.lees("rok"), p.lees("sleutels"), p.lees("net")
    K = ketens(V, net)
    bpy.ops.wm.open_mainfile(filepath=p.bron)
    sc, sk = bpy.context.scene, bpy.data.objects["Armature"]
    actie = sk.animation_data.action
    sk.animation_data.action = None
    for b in sk.pose.bones:
        b.matrix_basis.identity()
    bestaand = [b.name for b in sk.data.bones]
    nieuw, c = zet_ketens(sk, K)
    print("   botten", c, flush=True)
    alle = bestaand + nieuw
    coll = bpy.data.collections.new("LV01_schort")
    sc.collection.children.link(coll)
    mats = materiaal(p)
    o = maak_object("LV01_schort_rok", rok["v"], rok["f"], coll, sk, rok["uv"], mats, rok["mat"])
    bot, gew = alle_gewichten(p, V, K, rok["v"], rok["s"], rok["z"], rok["deel"], len(bestaand))
    # een klinknagel is star: alle punten krijgen het gewicht van hun midden (s en z zijn per nagel gelijk)
    zet_groepen(o, alle, bot, gew)
    n = maak_object("LV01_schort_rok_sim", net["v"], net["f"], coll, sk)
    nb, ng = alle_gewichten(p, V, K, net["v"], net["s"], net["z"], net["deel"], len(bestaand))
    zet_groepen(n, alle, nb, ng)
    v = vast(net["z"])
    g = n.vertex_groups.new(name="vast")
    for i in np.flatnonzero(v > 0.002):
        g.add([int(i)], float(v[i]), "REPLACE")
    # hoe dik het rendernet hier is, van het net tot de verste punt naar binnen, als deel van 10 mm; onder de zak en de sleutels meer naar buiten
    g = n.vertex_groups.new(name="dikte_botsing")
    zak = (net["deel"] == 1) & (net["s"] > ZAK["s0"]) & (net["s"] < ZAK["s1"]) & (net["z"] > ZAK["onder"]) & (net["z"] < 1.02)
    dik = np.where(zak, 0.60, 0.40)
    for w in np.unique(dik):
        g.add(np.flatnonzero(dik == w).tolist(), float(w), "REPLACE")
    # de sleutels hangen star aan het bot van de zak
    zb = next(k for k in K if k["pand"] == "voor_l" and k["kolom"] == 2)
    i = int(np.argmin(np.abs((zb["z"][:-1] + zb["z"][1:]) / 2 - 0.89)))
    zakbot = f"LV01_schort_voor_l_2_{i + 1}"
    s_ = maak_object("LV01_schort_sleutels", sl["v"], sl["f"], coll, sk, sl["uv"], mats[1:])
    s_.vertex_groups.new(name=zakbot).add(list(range(len(sl["v"]))), 1.0, "REPLACE")
    for q in (o, n, s_):
        m = q.modifiers.new("Botten", "ARMATURE")
        m.object, m.use_vertex_groups = sk, True
    # doek: het rendernet volgt het simulatienet (uit; de botten staan aan)
    m = o.modifiers.new("Doek", "SURFACE_DEFORM")
    m.target = n
    bpy.context.view_layer.update()
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.surfacedeform_bind(modifier="Doek")
    print("   gebonden", m.is_bound, flush=True)
    assert m.is_bound
    m.show_viewport = m.show_render = False
    c_ = n.modifiers.new("Doeksim", "CLOTH")
    doekregels(c_)
    c_.show_viewport = c_.show_render = False
    n.hide_render = True
    n.display_type = "WIRE"
    sk.animation_data.action = actie
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=p.werkblend, compress=True)
    np.savez(p.w("ketens.npz"), namen=nieuw, bestaand=bestaand, zakbot=zakbot, rok_bot=bot, rok_gew=gew, net_bot=nb, net_gew=ng, M0=np.array([np.array(sk.data.bones[q].matrix_local) for q in alle]), lengte=[sk.data.bones[q].length for q in nieuw], ouder=[sk.data.bones[q].parent.name for q in nieuw])


# ================================================================ simulatie


def doekregels(m):
    """Stug leer: weinig rek, veel weerstand tegen buigen."""
    s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.air_damping = 60, 0.3, 8
    s.bending_model = "LINEAR"
    s.tension_stiffness = s.compression_stiffness = 500
    s.shear_stiffness, s.bending_stiffness = 200, 40
    s.tension_damping = s.compression_damping = 12
    s.shear_damping, s.bending_damping = 12, 5
    s.vertex_group_mass, s.pin_stiffness = "vast", 40
    c.collision_quality, c.use_collision, c.distance_min = 3, True, BOTS - 0.001
    c.impulse_clamp = c.self_impulse_clamp = 0.02  # zonder rem op de stoten schiet het doek weg zodra het klem zit; met 0,005 zakt het in de hurkzit onderweg door de vloer
    c.friction, c.damping = 0.5, 0.6
    c.use_self_collision, c.self_distance_min, c.self_friction = True, 0.002, 0.5


def convex(q):
    from scipy.spatial import ConvexHull

    h = ConvexHull(q)
    t = h.simplices.copy()
    n = L.vlaknormaal(q, t)
    k = (n * h.equations[:, :3]).sum(1) < 0
    t[k] = t[k][:, ::-1]
    u, t = np.unique(t, return_inverse=True)
    return q[u], t.reshape(-1, 3), u


def botsvorm(p, V, aantal=30000):
    """Vereenvoudigd lichaam (romp, benen, laarzen, onderarmen), batterij en robotarm, met gewichten."""
    import bpy
    from scipy.spatial import cKDTree

    d = p.lees("lijf")
    q, f = d["v"], d["f"]
    m = q[:, 2] < 1.32
    t = f[m[f].all(1)]
    u, t = np.unique(t, return_inverse=True)
    v = q[u].copy()
    t = t.reshape(-1, 3)
    # riemlussen en gesp plat: het leer heeft daar een uitsparing
    r, th = np.hypot(v[:, 0], v[:, 1]), np.arctan2(v[:, 0], -v[:, 1])
    k = np.flatnonzero((v[:, 2] > 0.96) & (v[:, 2] < 1.12) & (r < 0.21))
    rm = V.sp(v[k, 2], th[k], grid=False) - BOTS - 0.0004  # en in rust nergens binnen de botsafstand, anders duwt de riem het doek weg
    s = np.minimum(1, rm / r[k])
    v[k, :2] *= s[:, None]
    me = bpy.data.meshes.new("tijdelijk")
    me.vertices.add(len(v)), me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(t.size), me.loops.foreach_set("vertex_index", t.astype(np.int32).ravel())
    me.polygons.add(len(t)), me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    o = bpy.data.objects.new("tijdelijk", me)
    bpy.context.scene.collection.objects.link(o)
    w = o.modifiers.new("las", "WELD")
    w.merge_threshold = 1e-6
    w = o.modifiers.new("dun", "DECIMATE")
    w.ratio = aantal / len(t)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles()
    x, tt = L._haal(e.vertices, "co", 3, np.float32).astype(float), L._haal(e.loop_triangles, "vertices", 3, np.int32)
    bpy.data.objects.remove(o)
    j = cKDTree(v).query(x)[1]
    lagen = [(x, tt, d["bot"][u[j]], d["gew"][u[j]])]
    b = p.lees("batterij")
    m = np.flatnonzero((b["v"][:, 2] < 1.112) & (b["v"][:, 1] < -0.045))
    a, t, k = convex(b["v"][m])
    lagen.append((a, t, b["bot"][m[k]], b["gew"][m[k]]))
    # de robotarm, en de linkerhand nog eens: bolle stukken per bot, bij de hand 4 mm dikker voor de zak en de sleutels
    namen = p.lees("skelet")["namen"].tolist()
    hand = [i for i, n in enumerate(namen) if n.endswith("_l") and any(k in n for k in ("hand", "thumb", "index", "middle", "ring", "pinky"))]
    for b, extra in ((p.lees("arm"), 0.0), (d, 0.004)):
        kb = b["bot"][np.arange(len(b["v"])), b["gew"].argmax(1)]
        for bot in np.unique(kb) if extra == 0 else hand:
            m = np.flatnonzero((kb == bot) & ((b["v"][:, 2] < 1.30) | (extra > 0)))
            if len(m) > 50:
                a, t, k = convex(b["v"][m])
                a = a + extra * E(a - a.mean(0))
                lagen.append((a, t, b["bot"][m[k]], b["gew"][m[k]]))
    n, uit = 0, [[], [], [], []]
    for a, t, bb, gg in lagen:
        uit[0].append(a), uit[1].append(t + n), uit[2].append(bb), uit[3].append(gg)
        n += len(a)
    return [np.concatenate(q) for q in uit]


def stap_sim(p, wat=STANDEN):
    import time

    import bpy

    V = Vlak(p)
    bpy.ops.wm.open_mainfile(filepath=p.werkblend)
    sc, sk, n = bpy.context.scene, bpy.data.objects["Armature"], bpy.data.objects["LV01_schort_rok_sim"]
    namen = [b.name for b in sk.data.bones]
    x, t, b, g = botsvorm(p, V)
    print("   botsvorm", len(x), len(t), flush=True)
    for o in list(bpy.data.objects):  # alles wat zwaar is weg; dit bestand wordt niet bewaard
        if o not in (sk, n):
            bpy.data.objects.remove(o)
    coll = sc.collection
    bots = maak_object("botsvorm", x, t, coll, sk)
    zet_groepen(bots, namen, *beperk(b, g, 8))
    bots.modifiers.new("Botten", "ARMATURE").object = sk
    bots.modifiers.new("Botsing", "COLLISION")
    vl = maak_object("vloer", np.array([[x_, y_, z_] for z_ in (-0.5, 0.0) for x_, y_ in ((-2, -2), (2, -2), (2, 2), (-2, 2))], float), np.array([[4, 5, 6, 7], [3, 2, 1, 0], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]), coll, None)
    vl.modifiers.new("Botsing", "COLLISION")
    for o in (bots, vl):
        c = o.collision
        c.thickness_outer, c.thickness_inner, c.damping, c.cloth_friction, c.use_culling, c.use_normal = 0.001, 0.02, 0.5, 0.5, True, False
    m = n.modifiers["Doeksim"]
    m.show_viewport = m.show_render = True
    doekregels(m)
    sc.render.fps = 24
    eind = 1 + BEELD_UIT + BEELD_NEER
    sc.frame_start, sc.frame_end = 1, eind
    m.point_cache.frame_start, m.point_cache.frame_end = 1, eind
    f = p.w("doek.npz")
    uit = dict(np.load(f)) if os.path.exists(f) else {}
    rust = {b_.name: b_.matrix_basis.copy() for b_ in sk.pose.bones}
    for s in wat:
        t0 = time.time()
        bron = bpy.data.actions["ST_" + s]
        sk.animation_data.action = bron
        sc.frame_set(1)
        bpy.context.view_layer.update()
        doel = {b_.name: b_.matrix_basis.copy() for b_ in sk.pose.bones}
        act = bpy.data.actions.new("proef_" + s)
        sk.animation_data.action = act
        for b_ in sk.pose.bones:
            if (np.abs(np.array(doel[b_.name]) - np.eye(4)) < 1e-6).all():
                b_.matrix_basis.identity()
                continue
            b_.rotation_mode = "QUATERNION"
            b_.matrix_basis.identity()
            b_.keyframe_insert("rotation_quaternion", frame=1), b_.keyframe_insert("location", frame=1)
            l_, q, _ = doel[b_.name].decompose()
            if q.w < 0:
                q.negate()
            b_.location, b_.rotation_quaternion = l_, q
            b_.keyframe_insert("rotation_quaternion", frame=1 + BEELD_UIT), b_.keyframe_insert("location", frame=1 + BEELD_UIT)
        X, D = [], []
        bpy.ops.ptcache.free_bake_all()
        m.settings.quality = m.settings.quality  # maakt de voorraad leeg
        for beeld in range(1, eind + 1):
            sc.frame_set(beeld)
            e = n.evaluated_get(bpy.context.evaluated_depsgraph_get())
            X.append(L._haal(e.data.vertices, "co", 3, np.float32))
            D.append(np.array([np.array(b_.matrix) @ np.linalg.inv(np.array(b_.bone.matrix_local)) for b_ in sk.pose.bones], np.float32))
        uit["x_" + s], uit["D_" + s] = np.array(X), np.array(D)
        print("   ", s, round(time.time() - t0, 1), "s", json.dumps(kijk_doek(p, uit, s)), flush=True)
        np.savez(f, **uit)


def net_randen(f):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]])
    return np.unique(np.sort(e, 1), axis=0)


def rekking(x0, x1, e):
    a, b = np.linalg.norm(x0[e[:, 0]] - x0[e[:, 1]], axis=1), np.linalg.norm(x1[e[:, 0]] - x1[e[:, 1]], axis=1)
    return b / a - 1


def kijk_doek(p, uit, s):
    net = p.lees("net")
    x = uit["x_" + s]
    r = rekking(net["v"], x[-1], net_randen(net["f"]))
    return {"rek_%": [round(float(r.max() * 100), 1), round(float(np.percentile(r, 99) * 100), 1)], "krimp_%": round(float(r.min() * 100), 1), "laatste_beweging_mm": round(float(np.linalg.norm(x[-1] - x[-2], axis=1).max() * 1e3), 1), "laagste": round(float(x[-1][:, 2].min()), 3)}

# ================================================================ botten volgen het doek


def schuin(w):
    """Draaimatrices uit draaivectoren (n, 3)."""
    a = np.linalg.norm(w, axis=1)[:, None, None]
    k = w / np.maximum(a[:, :, 0], 1e-12)
    K = np.zeros((len(w), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -k[:, 2], k[:, 1], k[:, 2], -k[:, 0], -k[:, 1], k[:, 0]
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


RIBBE = 2.5  # hoe zwaar een ribbe van het simulatienet telt tegenover een punt


class Pas:
    """Zoekt de draaiing van elk schortbot (geen verschuiving, geen rek) waarmee het simulatienet het doek zo dicht mogelijk volgt."""

    def __init__(self, p):
        k, net = p.lees("ketens"), p.lees("net")
        self.nb, self.n = len(k["bestaand"]), len(k["namen"])
        self.kop = k["M0"][self.nb :, :3, 3]
        alle = k["bestaand"].tolist() + k["namen"].tolist()
        self.ouder = np.array([alle.index(o) for o in k["ouder"]])
        self.x0 = net["v"]
        self.bot, self.gew = k["net_bot"].astype(int), k["net_gew"]
        # per punt de som over zijn schortbotten; de rest (riem) ligt vast
        self.los = np.where(self.bot >= self.nb, self.gew, 0).sum(1)
        self.k = k
        self.e = net_randen(net["f"])  # ribben: ook hun richting en lengte moeten kloppen, anders scheren twee ketens uit elkaar
        onder = [np.zeros(self.n, bool) for _ in range(self.n)]
        for i in range(self.n):
            j = i
            while True:
                onder[j][i] = True
                if self.ouder[j] < self.nb:
                    break
                j = self.ouder[j] - self.nb
        self.onder = np.array(onder)  # onder[a, b]: bot b hangt (ook) aan bot a

    def matrices(self, Q, D):
        """Alle vervormmatrices: de bestaande botten D, en de schortbotten met draaiing Q ten opzichte van hun ouder."""
        uit = np.empty((self.nb + self.n, 4, 4))
        uit[: self.nb] = D
        for i in range(self.n):
            A = np.eye(4)
            A[:3, :3] = Q[i]
            A[:3, 3] = self.kop[i] - Q[i] @ self.kop[i]
            uit[self.nb + i] = uit[self.ouder[i]] @ A
        return uit

    def zoek(self, doel, D, Q, rondes=4, stijf=0.02, gewicht=None):
        """Gauss-Newton: een kleine draaiing van bot a (om zijn kop, in de ruimte) verplaatst alles wat eronder hangt."""
        h = np.c_[self.x0, np.ones(len(self.x0))]
        w = np.sqrt(np.ones(len(doel)) if gewicht is None else gewicht) * (self.los > 0.02)
        for _ in range(rondes):
            M = self.matrices(Q, D)
            X = np.einsum("nkij,nj->nki", M[self.bot][:, :, :3], h)  # elk punt volgens elk van zijn botten
            fout = doel - (self.gew[:, :, None] * X).sum(1)
            kop = np.einsum("nij,nj->ni", M[self.nb :, :3, :3], self.kop) + M[self.nb :, :3, 3]
            J = np.zeros((len(doel), 3, self.n, 3))
            for k in range(self.bot.shape[1]):
                b = self.bot[:, k] - self.nb
                m = np.flatnonzero((b >= 0) & (self.gew[:, k] > 0))
                for a in range(self.n):
                    q = m[self.onder[a][b[m]]]
                    if len(q) == 0:
                        continue
                    r = (X[q, k] - kop[a]) * self.gew[q, k, None]
                    J[q, 0, a, 1] += r[:, 2]
                    J[q, 0, a, 2] -= r[:, 1]
                    J[q, 1, a, 0] -= r[:, 2]
                    J[q, 1, a, 2] += r[:, 0]
                    J[q, 2, a, 0] += r[:, 1]
                    J[q, 2, a, 1] -= r[:, 0]
            a, b = self.e.T
            Je, fe = (RIBBE * (J[b] - J[a])).reshape(-1, 3 * self.n), (RIBBE * (fout[b] - fout[a])).ravel()
            J = (J * w[:, None, None, None]).reshape(-1, 3 * self.n)
            H = J.T @ J + Je.T @ Je + np.eye(3 * self.n) * stijf
            d = np.linalg.solve(H, J.T @ (fout * w[:, None]).ravel() + Je.T @ fe).reshape(-1, 3)
            d *= np.minimum(1, 0.5 / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9))
            G = schuin(d)
            # draaiing in de ruimte naar draaiing ten opzichte van de ouder; van boven naar beneden
            Q2 = Q.copy()
            for a in range(self.n):
                o = M[self.ouder[a]][:3, :3]
                o = np.linalg.svd(o)
                o = o[0] @ o[2]
                Q2[a] = o.T @ G[a] @ o @ Q[a]
            Q = Q2
        M = self.matrices(Q, D)
        x = R.vervorm(self.x0, self.bot, self.gew, M)
        return Q, M, x


def stap_botten(p):
    import bpy
    from mathutils import Matrix
    from scipy.spatial import cKDTree

    P, doek, rok, net, diep = Pas(p), p.lees("doek"), p.lees("rok"), p.lees("net"), Diep(p)
    k = P.k
    # punten van het rendernet waarmee gekeken wordt of de botten het leer in het lichaam duwen, met de netpunten waar elk punt bij hoort
    los = np.arange(0, len(rok["v"]), 5)
    pand = np.where(rok["deel"] >= 4, 1, rok["deel"])[los]
    bij = np.empty((len(los), 4), int)
    for i in range(4):
        m = np.flatnonzero(net["deel"] == i)
        bij[pand == i] = m[cKDTree(net["v"][m]).query(rok["v"][los][pand == i], 4)[1]]
    nb, uit = P.nb, {}
    Qs = {}
    for s in STANDEN:
        Q = np.tile(np.eye(3), (P.n, 1, 1))
        rij = []
        x, D = doek["x_" + s].astype(float), doek["D_" + s].astype(float)
        # eerst de eindstand: het doel naar buiten schuiven waar het leer met de botten door het lichaam zou gaan
        diep.stand(D[-1][:nb])
        duw = np.zeros_like(P.x0)
        beste, beste_n = duw.copy(), None
        Qe = np.tile(np.eye(3), (P.n, 1, 1))
        for ronde in range(9):
            Qe, M, _ = P.zoek(x[-1] + duw, D[-1][:nb], Qe, 12 if ronde == 0 else 5, gewicht=1 + 4 * (np.linalg.norm(duw, axis=1) > 0.001))
            u = diep.uitweg(R.vervorm(rok["v"][los], k["rok_bot"][los].astype(int), k["rok_gew"][los], M))
            d = np.linalg.norm(u, axis=1)
            n = int((d > 0.001).sum()) + 3 * int((d > 0.003).sum())
            if beste_n is None or n < beste_n:
                beste, beste_n = duw.copy(), n
            som, tel = np.zeros_like(duw), np.zeros(len(duw))
            m = d > 0.0003
            for c in range(4):
                np.add.at(som, bij[m, c], u[m] * (1 + 0.0015 / d[m])[:, None])
                np.add.at(tel, bij[m, c], 1)
            som = som / np.maximum(tel, 1)[:, None]
            glad_ = som.copy()
            for _ in range(4):  # de buren schuiven mee
                a, b = P.e.T
                buur, tel = glad_.copy(), np.ones(len(som))
                np.add.at(buur, a, glad_[b]), np.add.at(buur, b, glad_[a]), np.add.at(tel, a, 1), np.add.at(tel, b, 1)
                glad_ = buur / tel[:, None]
            g = np.linalg.norm(som, axis=1, keepdims=True), np.linalg.norm(glad_, axis=1, keepdims=True)
            duw = duw + 1.3 * np.where(g[0] > g[1], som, glad_)
        for t in range(len(x)):
            f = float(glad(t / BEELD_UIT))
            Q, M, y = P.zoek(x[t] + f * beste, D[t][:nb], Q, 1 if t < len(x) - 1 else 20, gewicht=1 + 4 * f * (np.linalg.norm(beste, axis=1) > 0.001))
            rij.append(Q)
        Qs[s] = np.array(rij)
        a = np.linalg.norm(y - x[-1], axis=1)[P.los > 0.5] * 1e3
        uit["M_" + s] = M
        print("   botten volgen", s, "afstand tot het doek mm: mediaan", round(float(np.median(a)), 1), "95 %", round(float(np.percentile(a, 95)), 1), "grootste", round(float(a.max()), 1), flush=True)
    np.savez(p.w("botten.npz"), **uit, **{"Q_" + s: q for s, q in Qs.items()})
    # als acties in de blend: beeld 1 rust, beeld 21 de stand, daarna uithangen; het lichaam met dezelfde sleutels als in de simulatie
    bpy.ops.wm.open_mainfile(filepath=p.werkblend)
    sk = bpy.data.objects["Armature"]
    for a in [a for a in bpy.data.actions if a.name.startswith("SCHORT_")]:
        bpy.data.actions.remove(a)
    actie = sk.animation_data.action
    stand0 = {b.name: (b.rotation_mode, b.matrix_basis.copy()) for b in sk.pose.bones}
    M0 = k["M0"][nb:]
    for s in STANDEN:
        act, _ = lichaamssleutels(sk, s, "SCHORT_" + s)
        act.use_fake_user = True
        for i, n in enumerate(k["namen"].tolist()):
            b = sk.pose.bones[n]
            b.rotation_mode = "QUATERNION"
            oud = None
            for t in range(len(Qs[s])):
                q = Matrix((M0[i][:3, :3].T @ Qs[s][t][i] @ M0[i][:3, :3]).tolist()).to_quaternion()
                if oud is not None and q.dot(oud) < 0:
                    q.negate()
                b.rotation_quaternion = oud = q
                b.keyframe_insert("rotation_quaternion", frame=1 + t)
    sk.animation_data.action = actie
    for b in sk.pose.bones:
        b.matrix_basis = stand0[b.name][1]
    for n in k["namen"].tolist():
        sk.pose.bones[n].matrix_basis.identity()
    bpy.ops.wm.save_as_mainfile(filepath=p.werkblend, compress=True)


def lichaamssleutels(sk, s, naam):
    """Actie met beeld 1 = rust en beeld 1 + BEELD_UIT = de stand ST_<s>."""
    import bpy

    sc = bpy.context.scene
    sk.animation_data.action = bpy.data.actions["ST_" + s]
    sc.frame_set(1)
    bpy.context.view_layer.update()
    doel = {b.name: b.matrix_basis.copy() for b in sk.pose.bones}
    act = bpy.data.actions.new(naam)
    sk.animation_data.action = act
    for b in sk.pose.bones:
        b.matrix_basis.identity()
        if b.name.startswith("LV01_schort_") or (np.abs(np.array(doel[b.name]) - np.eye(4)) < 1e-6).all():
            continue
        if b.rotation_mode != "QUATERNION":
            b.rotation_mode = "QUATERNION"
        b.keyframe_insert("rotation_quaternion", frame=1), b.keyframe_insert("location", frame=1)
        l_, q, _ = doel[b.name].decompose()
        if q.w < 0:
            q.negate()
        b.location, b.rotation_quaternion = l_, q
        b.keyframe_insert("rotation_quaternion", frame=1 + BEELD_UIT), b.keyframe_insert("location", frame=1 + BEELD_UIT)
    return act, doel


# ================================================================ meten


class Diep:
    """Hoe diep ligt een punt in het lichaam met kleren, de batterij, de robotarm of de vloer? Tegen de volle meshes, per stand."""

    DELEN = (("lijf", 1100000), ("batterij", 250000), ("arm", 200000))

    def __init__(self, p):
        r = np.random.default_rng(3)
        self.m = {}
        for naam, n in self.DELEN:
            d = p.lees(naam)
            v, f = d["v"], d["f"]
            opp = np.linalg.norm(L.vlaknormaal(v, f), axis=1) * (v[f][:, :, 2].max(1) < 1.36)
            w = r.random((n, 2))
            o = w.sum(1) > 1
            w[o] = 1 - w[o]
            self.m[naam] = (v, f, d["bot"].astype(int), d["gew"], r.choice(len(f), n, p=opp / opp.sum()), np.c_[1 - w.sum(1), w])

    def stand(self, D):
        from scipy.spatial import cKDTree

        self.nu = {}
        for naam, (v, f, b, g, k, w) in self.m.items():
            x = R.vervorm(v, b, g, D) if D is not None else v
            nr = L.vlaknormaal(x, f)
            self.nu[naam] = (cKDTree((x[f[k]] * w[:, :, None]).sum(1)), E(nr[k]), L.Straal(x, f), nr)

    def uitweg(self, q):
        """De kortste weg naar buiten voor elk punt dat in iets zit (0 = erbuiten)."""
        uit, lang = np.zeros_like(q), np.zeros(len(q))
        for kd, n, st, nr in self.nu.values():
            a, i = kd.query(q, workers=-1)
            m = np.flatnonzero((((q - kd.data[i]) * n[i]).sum(1) < -0.0002) & (a < 0.12))
            m = m[st.binnenin(q[m], nr)] if len(m) else m
            m = m[a[m] > lang[m]]
            uit[m], lang[m] = kd.data[i[m]] - q[m], a[m]
        m = -q[:, 2] > lang
        uit[m] = np.c_[0 * q[m, :2], -q[m, 2]]
        return uit

    def meet(self, q):
        """Diepte per punt (0 = erbuiten), waarin, en de vrije afstand per deel (buiten de vloer)."""
        diep, waar, vrij = np.zeros(len(q)), np.full(len(q), "", dtype="U8"), {}
        for naam, (kd, n, st, nr) in self.nu.items():
            a, i = kd.query(q, workers=-1)
            h = ((q - kd.data[i]) * n[i]).sum(1)
            m = np.flatnonzero((h < -0.0002) & (a < 0.12))
            m = m[st.binnenin(q[m], nr)] if len(m) else m
            d = np.zeros(len(q))
            # vlak bij het oppervlak telt de afstand langs de normaal, dieper de afstand tot het dichtste punt
            d[m] = np.where(a[m] < 0.004, -h[m], a[m])
            vrij[naam] = np.where(d > 0, 0, np.where(np.abs(h) > 0.5 * a, np.abs(h), a))
            waar[d > diep] = naam
            diep = np.maximum(diep, d)
        d = np.maximum(-q[:, 2], 0)
        waar[d > diep] = "vloer"
        return np.maximum(diep, d), waar, vrij


def kort(diep, waar):
    uit = {"punten": len(diep), "dieper_dan_1_mm": int((diep > 0.001).sum()), "dieper_dan_3_mm": int((diep > 0.003).sum()), "diepst_mm": round(float(diep.max() * 1e3), 1)}
    m = diep > 0.001
    if m.any():
        uit["in"] = {str(w): int((waar[m] == w).sum()) for w in np.unique(waar[m])}
    return uit


def snijdt_zichzelf(x, f):
    """Ribben van het net die door een vlak van het net gaan (vlakken die een punt delen tellen niet mee)."""
    from scipy.spatial import cKDTree

    t = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
    e = net_randen(f)
    a, b = x[e[:, 0]], x[e[:, 1]]
    c = x[t].mean(1)
    paren = cKDTree((a + b) / 2).query_ball_tree(cKDTree(c), 0.024)
    i = np.repeat(np.arange(len(e)), [len(q) for q in paren])
    j = np.concatenate([np.array(q, int) for q in paren])
    m = ~((e[i][:, :, None] == t[j][:, None, :]).any((1, 2)))
    i, j = i[m], j[m]
    o, d = a[i], b[i] - a[i]
    v0, e1, e2 = x[t[j, 0]], x[t[j, 1]] - x[t[j, 0]], x[t[j, 2]] - x[t[j, 0]]
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    det = np.where(np.abs(det) < 1e-16, 1e-16, det)
    s = o - v0
    u = (s * h).sum(1) / det
    q = np.cross(s, e1)
    v = (d * q).sum(1) / det
    w = (e2 * q).sum(1) / det
    raak = (u >= 0) & (v >= 0) & (u + v <= 1) & (w >= 0) & (w <= 1)
    return len(np.unique(i[raak])), len(e)


def rek_kort(net, x):
    e = net_randen(net["f"])
    r = rekking(net["v"], x, e)
    v = vast(net["z"])[e].max(1) > 0.5
    return {"grootste_%": round(float(r.max() * 100), 1), "grootste_in_het_vaste_stuk_%": round(float(r[v].max() * 100), 1), "grootste_erbuiten_%": round(float(r[~v].max() * 100), 1), "ribben_boven_10_%": int((r > 0.10).sum()), "ribben": len(e), "99_%": round(float(np.percentile(r, 99) * 100), 1), "grootste_krimp_%": round(float(-r.min() * 100), 1)}


def rok_op_doek(o, n, x):
    """Laat Blender het rendernet het simulatienet volgen (Surface Deform); x = punten van het net."""
    import bpy

    n.modifiers["Botten"].show_viewport = n.modifiers["Botten"].show_render = False
    o.modifiers["Botten"].show_viewport = o.modifiers["Botten"].show_render = False
    o.modifiers["Doek"].show_viewport = o.modifiers["Doek"].show_render = True
    n.data.vertices.foreach_set("co", np.asarray(x, np.float32).ravel())
    n.data.update()
    bpy.context.view_layer.update()
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return L._haal(e.data.vertices, "co", 3, np.float32).astype(float)


def stap_rokdoek(p):
    """Het rendernet op het einde van elke simulatie, door Blender uitgerekend."""
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.werkblend)
    o, n = bpy.data.objects["LV01_schort_rok"], bpy.data.objects["LV01_schort_rok_sim"]
    sk = bpy.data.objects["Armature"]
    sk.animation_data.action = None
    for b in sk.pose.bones:
        b.matrix_basis.identity()
    net, rok, doek = p.lees("net"), p.lees("rok"), p.lees("doek")
    uit = {"rust": rok_op_doek(o, n, net["v"])}
    print("   rust: grootste verschil met het rendernet mm", np.abs(uit["rust"] - rok["v"]).max() * 1e3)
    # hangt elk punt aan zijn eigen pand? Een pand verschuiven mag de andere niet meenemen
    los = []
    for i in range(4):
        x = net["v"].copy()
        x[net["deel"] == i] += [0, 0, 0.1]
        d = np.linalg.norm(rok_op_doek(o, n, x) - uit["rust"], axis=1)
        eigen = (rok["deel"] == i) | ((rok["deel"] >= 4) & (i == 1))
        los.append((int((d[~eigen] > 0.001).sum()), int((d[eigen] < 0.099).sum())))
    print("   punten die aan een ander pand hangen", los, flush=True)
    for s in STANDEN:
        uit[s] = rok_op_doek(o, n, doek["x_" + s][-1])
    np.savez(p.w("rokdoek.npz"), los=los, **uit)


def varianten(p, s):
    """Rendernet, simulatienet en sleutels in stand s voor de drie varianten."""
    k, net, rok, sl, doek, bo, rd = (p.lees(q) for q in ("ketens", "net", "rok", "sleutels", "doek", "botten", "rokdoek"))
    nb = len(k["bestaand"])
    alle = k["bestaand"].tolist() + k["namen"].tolist()
    D = doek["D_" + s][-1].astype(float)[:nb]
    volg = bo["M_" + s]
    stil = np.concatenate([D, np.tile(D[alle.index("pelvis")], (len(k["namen"]), 1, 1))])
    zb = alle.index(str(k["zakbot"]))
    star = lambda M: sl["v"] @ M[zb][:3, :3].T + M[zb][:3, 3]
    lbs = lambda M: (R.vervorm(rok["v"], k["rok_bot"].astype(int), k["rok_gew"], M), R.vervorm(net["v"], k["net_bot"].astype(int), k["net_gew"], M), star(M))
    return D, {"doek": (rd[s], doek["x_" + s][-1].astype(float), star(volg)), "botten_volgen": lbs(volg), "botten_in_rust": lbs(stil)}


def stap_standen(p, wat=STANDEN):
    """Alleen het rekenwerk: diepte, rek en doorsnijding per stand en variant."""
    diep, net, rok, sl = Diep(p), p.lees("net"), p.lees("rok"), p.lees("sleutels")
    uit = {}
    diep.stand(None)
    # ijking: punten 2 mm onder en boven het oppervlak van broek en riem
    v, f, *_ , kk, w = diep.m["lijf"]
    r = np.random.default_rng(5)
    i = r.choice(len(kk), 6000)
    q, n = (v[f[kk[i]]] * w[i][:, :, None]).sum(1), E(L.vlaknormaal(v, f[kk[i]]))
    m = (q[:, 2] > 0.2) & (q[:, 2] < 1.05) & (np.abs(q[:, 0]) < 0.24)
    uit["ijking"] = {"proefpunten": int(m.sum()), "2_mm_eronder_gevonden": round(float((diep.meet(q[m] - 0.002 * n[m])[0] > 0.001).mean()), 4), "2_mm_erboven_ten_onrechte": round(float((diep.meet(q[m] + 0.002 * n[m])[0] > 0.001).mean()), 4)}
    d, waar, vrij = diep.meet(rok["v"])
    ds, ws, _ = diep.meet(sl["v"])
    onder = rok["z"] < 1.0
    uit["rust"] = {"rok": kort(d, waar), "sleutels": kort(ds, ws), "vrije_ruimte_mm": {k: {"kleinste": round(float(a.min() * 1e3), 2), "kleinste_onder_z_1.00": round(float(a[onder].min() * 1e3), 2), "mediaan": round(float(np.median(a) * 1e3), 1)} for k, a in vrij.items()}, "doorsnijdt_zichzelf_ribben": snijdt_zichzelf(net["v"], net["f"])[0]}
    print("  ", json.dumps(uit), flush=True)
    uit["standen"] = {}
    for s in wat:
        D, V_ = varianten(p, s)
        diep.stand(D)
        uit["standen"][s] = {}
        for naam, (x, xn, xs) in V_.items():
            d, waar, _ = diep.meet(x)
            np.save(p.w(f"diep_{s}_{naam}.npy"), d)
            ds, ws, _ = diep.meet(xs)
            uit["standen"][s][naam] = {"rok": kort(d, waar), "sleutels": kort(ds, ws), "rek_simulatienet": rek_kort(net, xn), "doorsnijdt_zichzelf_ribben": snijdt_zichzelf(xn, net["f"])[0]}
        a = uit["standen"][s]
        a["beweging_laatste_beeld_mm"] = [round(float(q), 1) for q in np.percentile(np.linalg.norm(np.diff(p.lees("doek")["x_" + s][-2:], axis=0)[0], axis=1) * 1e3, [50, 95, 100])]
        # ook onderweg: het simulatienet tegen de volle meshes, op vier beelden van de beweging
        dk, a["doek_onderweg_simulatienet"] = p.lees("doek"), {}
        for beeld in (8, 14, 1 + BEELD_UIT, 28):
            diep.stand(dk["D_" + s][beeld - 1].astype(float)[: len(D)])
            d, waar, _ = diep.meet(dk["x_" + s][beeld - 1].astype(float))
            a["doek_onderweg_simulatienet"][f"beeld_{beeld}"] = kort(d, waar)
        print("   onderweg", s, json.dumps(a["doek_onderweg_simulatienet"]), flush=True)
        t = np.linalg.norm(V_["botten_volgen"][0] - V_["doek"][0], axis=1) * 1e3
        a["botten_tot_doek_mm"] = {"mediaan": round(float(np.median(t)), 1), "95_%": round(float(np.percentile(t, 95)), 1), "grootste": round(float(t.max()), 1)}
        print("  ", s, {k: (v["rok"]["dieper_dan_1_mm"], v["rok"]["dieper_dan_3_mm"], v["rok"]["diepst_mm"], v["rok"].get("in"), "sleutels", v["sleutels"]["dieper_dan_3_mm"], "rek", v["rek_simulatienet"]["grootste_%"], v["rek_simulatienet"]["grootste_erbuiten_%"], "zelf", v["doorsnijdt_zichzelf_ribben"]) for k, v in a.items() if "rok" in v}, a["botten_tot_doek_mm"], flush=True)
    json.dump(uit, open(p.w("standen.json"), "w"), indent=1)


# ---------------------------------------------------------------- cijfers.json


def vingerafdruk():
    """Van elk object dat niet van de schort is de punten, vlakken, UV's, gewichten, materialen en modifiers als controlesom, en van elk bot de ruststand."""
    import hashlib

    import bpy

    uit, som = {}, lambda a: hashlib.sha1(np.ascontiguousarray(a).tobytes()).hexdigest()
    for o in bpy.data.objects:
        if o.name.startswith("LV01_schort"):
            continue
        h = {"soort": o.type, "plaats": som(np.array(o.matrix_world, np.float32)), "modifiers": [(m.name, m.type, m.show_viewport, m.show_render) for m in o.modifiers], "verborgen": (o.hide_render, o.hide_viewport), "collecties": sorted(c.name for c in o.users_collection)}
        if o.type == "MESH":
            me = o.data
            h["punten"], h["vlakken"] = som(L._haal(me.vertices, "co", 3, np.float32)), som(L._haal(me.loops, "vertex_index", 1, np.int32))
            h["uv"] = som(np.concatenate([L._haal(u.data, "uv", 2, np.float32) for u in me.uv_layers])) if me.uv_layers else ""
            h["materialen"] = [m.name if m else "" for m in me.materials]
            w = hashlib.sha1("|".join(g.name for g in o.vertex_groups).encode())
            for i in range(0, len(me.vertices), 200000) if o.vertex_groups else ():
                w.update(np.array([(q.group, q.weight) for v_ in me.vertices[i : i + 200000] for q in v_.groups], np.float32).tobytes())
            h["gewichten"] = w.hexdigest()
        elif o.type == "CURVES":
            h["punten"] = som(L._haal(o.data.points, "position", 3, np.float32))
        uit[o.name] = h
    sk = bpy.data.objects["Armature"]
    return uit, [(b.name, b.parent.name if b.parent else None, np.array(b.matrix_local), b.length) for b in sk.data.bones]


# Afgelezen in Front.png en Left.png (beeldpunten); de schaal komt uit de lichaamslengte van 1,804 m.
REF_MAAT = {
    "Front.png": {"figuur": (11, 1510), "breedte": {"0.90": (451, 671), "0.70": (452, 678.5), "0.40": (459, 690)}, "voor_r": {"0.90": (451, 542), "0.70": (452, 531), "0.40": (459, 516)}, "voor_l": {"0.90": (547, 671), "0.70": (564, 678.5), "0.40": (595.5, 690)}, "laagst": {"voor_r": 0.073, "voor_l": 0.200}, "zoom_hoogste_inkeping": {"voor_r": 0.175, "voor_l": 0.300}, "bovenrand": (1.085, 1.105)},
    "Left.png": {"figuur": (18, 1499), "breedte": {"0.90": (392, 495), "0.70": (379, 495), "0.40": (371, 491)}, "laagst": {"voor_r": 0.100, "voor_l": 0.175}},
}


def maten(rok):
    """Dezelfde maten op het model als in de referentie: in het aanzicht van voren en van links, voorpanden."""
    v, deel = rok["v"], rok["deel"]
    voor = (deel == 0) | (deel == 1) | (deel == 4)
    uit = {}
    for beeld, as_ in (("Front.png", 0), ("Left.png", 1)):
        R_, u = REF_MAAT[beeld], {}
        k = 1804.0 / (R_["figuur"][1] - R_["figuur"][0])
        for soort in ("breedte", "voor_r", "voor_l"):
            if soort not in R_:
                continue
            for h, (a, b) in R_[soort].items():
                m = (np.abs(v[:, 2] - float(h)) < 0.004) & (voor if soort == "breedte" else deel == PANDEN.index(soort))
                x = v[m, as_]
                u[f"{soort} op z {h}"] = {"model_mm": round(float(np.ptp(x) * 1e3)), "referentie_mm": round((b - a) * k)}
        for pand, z in R_["laagst"].items():
            u["laagste punt " + pand] = {"model_mm": round(float(v[deel == PANDEN.index(pand), 2].min() * 1e3)), "referentie_mm": round(z * 1e3)}
        uit[beeld] = {"mm_per_beeldpunt": round(k, 4), "maten": u}
    zoom = {}
    for i, pand in enumerate(PANDEN):
        m = np.flatnonzero(deel == i)
        s = np.floor(rok["s"][m] / 0.004).astype(int)
        laag = np.array([v[m[s == q], 2].min() for q in np.unique(s)[1:-1]])
        zoom[pand] = {"zoom_laagste_mm": round(float(laag.min() * 1e3)), "zoom_hoogste_mm": round(float(laag.max() * 1e3)), "zoom_gemiddeld_mm": round(float(laag.mean() * 1e3))}
        w = m[rok["z"][m] > 1.05]
        q = [v[w[np.abs(rok["s"][w] - a) < 0.003], 2].max() for a in np.linspace(rok["s"][w].min() + 0.004, rok["s"][w].max() - 0.004, 24)]
        zoom[pand]["bovenrand_z_mm"] = [round(float(min(q) * 1e3)), round(float(max(q) * 1e3))]
    uit["panden"] = zoom
    r = REF_MAAT["Front.png"]
    uit["referentie_afgelezen"] = {"bovenrand_z_mm": [round(q * 1e3) for q in r["bovenrand"]], "zoom_hoogste_inkeping_mm": {k: round(q * 1e3) for k, q in r["zoom_hoogste_inkeping"].items()}, "nauwkeurigheid": "met het oog afgelezen, ongeveer 3 beeldpunten (4 mm); in de kapotte zoom 10 mm"}
    return uit


def stap_meten(p):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    oud, oudb = vingerafdruk()
    stand_oud = {a.name: len(a.layers) for a in bpy.data.actions}
    bpy.ops.wm.open_mainfile(filepath=p.werkblend)
    nieuw, nieuwb = vingerafdruk()
    nb = [b for b in nieuwb if not b[0].startswith("LV01_schort_")]
    sk = bpy.data.objects["Armature"]
    ongewijzigd = {
        "objecten_vergeleken": len(oud),
        "objecten_anders": [n for n in oud if oud[n] != nieuw.get(n)],
        "objecten_erbij_buiten_de_schort": [n for n in nieuw if n not in oud],
        "vergeleken_op": "punten, vlakken, UV, gewichten, materialen, modifiers, plaats, zichtbaarheid, collectie",
        "botten_vergeleken": len(oudb),
        "botten_naam_volgorde_ouder_gelijk": [b[:2] for b in oudb] == [b[:2] for b in nb],
        "botten_rustmatrix_grootste_verschil": max(float(np.abs(a[2] - b[2]).max()) for a, b in zip(oudb, nb)),
        "botten_lengte_grootste_verschil": max(abs(a[3] - b[3]) for a, b in zip(oudb, nb)),
        "manny_botten": sum(not b[0].startswith("LV01_") for b in oudb),
        "haarbotten": sum(b[0].startswith("LV01_") for b in oudb),
        "acties_van_vroeger_weg": [a for a in stand_oud if a not in bpy.data.actions],
    }
    print("   onveranderd", json.dumps(ongewijzigd), flush=True)
    obj = {}
    namen = [b.name for b in sk.data.bones]
    for o in bpy.data.collections["LV01_schort"].objects:
        me = o.data
        me.calc_loop_triangles()
        tel, som = np.zeros(len(me.vertices), int), np.zeros(len(me.vertices))
        idx = {g.index for g in o.vertex_groups if g.name in namen}
        for i, v_ in enumerate(me.vertices):
            for q in v_.groups:
                if q.group in idx and q.weight > 0:
                    tel[i] += 1
                    som[i] += q.weight
        obj[o.name] = {"punten": len(me.vertices), "vlakken": len(me.polygons), "driehoeken": len(me.loop_triangles), "materialen": [m.name for m in me.materials], "uv": [u.name for u in me.uv_layers], "puntgroepen_zonder_bot": [g.name for g in o.vertex_groups if g.name not in namen], "botten_per_punt_hoogstens": int(tel.max()), "punten_zonder_bot": int((tel == 0).sum()), "som_gewichten": [round(float(som.min()), 5), round(float(som.max()), 5)], "modifiers": {m.name: [m.type, m.show_viewport] for m in o.modifiers}}
    rok, net, k = p.lees("rok"), p.lees("net"), p.lees("ketens")
    e = net_randen(net["f"])
    r = np.linalg.norm(net["v"][e[:, 0]] - net["v"][e[:, 1]], axis=1) * 1e3
    obj["LV01_schort_rok_sim"]["ribbe_mm"] = {"kleinste": round(float(r.min()), 1), "mediaan": round(float(np.median(r)), 1), "grootste": round(float(r.max()), 1)}
    obj["LV01_schort_rok_sim"]["punten_vast_boven_0.5"] = int((vast(net["z"]) > 0.5).sum())
    botten = [{"naam": n, "ouder": sk.data.bones[n].parent.name, "lengte_mm": round(sk.data.bones[n].length * 1e3, 1), "kop": [round(float(q), 4) for q in sk.data.bones[n].head_local]} for n in k["namen"].tolist()]
    # de actie in de blend, door Blender zelf uitgerekend, tegenover het rekenwerk hieronder
    o, eigen = bpy.data.objects["LV01_schort_rok"], {}
    for s in ("hoge_trap", "hurkzit"):
        sk.animation_data.action = bpy.data.actions["SCHORT_" + s]
        bpy.context.scene.frame_set(1 + BEELD_UIT + BEELD_NEER)
        bpy.context.view_layer.update()
        x = L._haal(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices, "co", 3, np.float32).astype(float)
        eigen["SCHORT_" + s] = round(float(np.linalg.norm(x - varianten(p, s)[1]["botten_volgen"][0], axis=1).max() * 1e3), 4)
    los = p.lees("rokdoek")["los"].tolist()
    stap_standen(p)
    proef = json.load(open(p.w("standen.json")))
    # hoeveel ruimte laat de stand zelf tussen zijn linkerhand en zijn broek?
    from scipy.spatial import cKDTree

    d, alle = p.lees("lijf"), k["bestaand"].tolist()
    kb = d["bot"][np.arange(len(d["v"])), d["gew"].argmax(1)]
    groep = lambda w: np.isin(kb, [i for i, n in enumerate(alle) if n.endswith("_l") and any(q in n for q in w)])
    hand, been = groep(("hand", "thumb", "index", "middle", "ring", "pinky")), groep(("thigh",))
    for s in STANDEN:
        x = R.vervorm(d["v"], d["bot"].astype(int), d["gew"], p.lees("doek")["D_" + s][-1].astype(float)[: len(alle)])
        proef["standen"][s]["linkerhand_tot_broek_mm"] = round(float(cKDTree(x[been]).query(x[hand])[0].min() * 1e3), 1)
    p.cijfers(
        objecten=obj,
        dikte_mm={"heel": round(2 * HALF * 1e3, 2), "omslag": round(2 * HALF * 1e3 + 0.7, 2), "kapotte_zoom": round(2 * HALF * 1e3 * 0.7, 2)},
        maten=maten(rok),
        onveranderd=ongewijzigd,
        botten={"aantal": len(botten), "lijst": botten, "bot_van_de_zak_en_de_sleutels": str(k["zakbot"])},
        actie_in_de_blend_tegenover_rekenwerk_mm=eigen,
        rendernet_aan_ander_pand=[{"pand": q, "punten_aan_ander_pand": a, "eigen_punten_niet_mee": b} for q, (a, b) in zip(PANDEN, los)],
        simulatie={"beelden_naar_de_stand": BEELD_UIT, "beelden_uithangen": BEELD_NEER, "beelden_per_s": 24, "botsafstand_mm": BOTS * 1e3},
        **proef,
    )


# ================================================================ beelden


def ref(naam, mx, mz, half, b, h):
    """Uitsnede uit een referentie, op dezelfde schaal en plek als neem(): mx, mz = midden in meter in het beeld (0 = midden van het hoofd)."""
    from PIL import Image

    im = Image.open(REFS + naam + ".png").convert("RGB")
    a = np.asarray(im).astype(int)
    m = a.min(2) < 215
    y = np.flatnonzero(m.sum(1) > 6)
    k = (y[-1] - y[0]) / 1.804
    x = REF_MID[naam] + mx * k
    y = y[-1] - mz * k
    g = 2 * half / max(b, h) * k
    groot = Image.new("RGB", (im.width + 1200, im.height + 1200), im.getpixel((3, 3)))
    groot.paste(im, (600, 600))
    vak = tuple(int(round(q)) + 600 for q in (x - b * g / 2, y - h * g / 2, x + b * g / 2, y + h * g / 2))
    return np.asarray(groot.crop(vak).resize((b, h), Image.LANCZOS)) / 255.0


REF_MID = {"Front": 512, "Left-Front": 512, "Left": 512, "Back": 512, "Right": 512}  # beeldpunt recht boven de oorsprong van het model
LICHT = (0.86, 0.86, 0.86)


def beeldopstelling(p):
    import haar

    sc, neem, sk = haar.opstelling(p, p.werkblend, donker=LICHT)
    sc.cycles.samples = 16
    haar.zichtbaar("kaarten")
    return sc, neem, sk


class Toneel:
    """Zet lichaam en schort in een stand, in een van de drie varianten."""

    def __init__(self, p, sc, sk):
        import bpy

        self.p, self.sc, self.sk = p, sc, sk
        self.o, self.n = bpy.data.objects["LV01_schort_rok"], bpy.data.objects["LV01_schort_rok_sim"]
        self.ketens = p.lees("ketens")["namen"].tolist()
        self.pelvis = p.lees("skelet")["namen"].tolist().index("pelvis")
        self.rust = p.lees("net")["v"]

    def zet(self, s, variant):
        import bpy

        for b in self.sk.pose.bones:
            b.matrix_basis.identity()
        self.sk.animation_data.action = bpy.data.actions["SCHORT_" + s]
        self.sc.frame_set(1 + BEELD_UIT + BEELD_NEER)
        if variant == "botten_in_rust":
            self.sk.animation_data.action = None
            for n in self.ketens:
                self.sk.pose.bones[n].matrix_basis.identity()
        bpy.context.view_layer.update()
        doek = self.p.lees("doek")
        if variant == "doek":
            rok_op_doek(self.o, self.n, doek["x_" + s][-1])
        else:
            self.o.modifiers["Doek"].show_viewport = self.o.modifiers["Doek"].show_render = False
            self.o.modifiers["Botten"].show_viewport = self.o.modifiers["Botten"].show_render = True
        bpy.context.view_layer.update()
        D = doek["D_" + s][-1][self.pelvis].astype(float)
        q = D[:3, :3] @ [0, -0.02, 0.96] + D[:3, 3]
        return q[0], q[1] - 0.08, 0.60


def stap_beelden(p, wat=("naast", "dichtbij", "standen", "botten", "zonder", "simnet")):
    import bpy
    from samen_arm import paneel

    os.makedirs(p.beelden, exist_ok=True)
    pad = lambda naam: os.path.join(p.beelden, naam + ".jpg")
    if set(wat) - {"simnet"}:
        sc, neem, sk = beeldopstelling(p)
        schort = list(bpy.data.collections["LV01_schort"].objects)
    if "naast" in wat:
        kant = (("voor", 0, "Front"), ("schuin links voor", 25, "Left-Front"), ("links", 90, "Left"), ("achter", 180, "Back"), ("rechts", -90, "Right"))
        paneel([[ref(r, 0, 0.60, 0.62, 600, 1040) for _, _, r in kant], [neem((0, 0, 0.60), 0.62, a, 0, True, 600, 1040) for _, a, _ in kant]], [["referentie, " + k[0] for k in kant], ["model, " + k[0] for k in kant]], pad("rok_naast_referentie"))
    if "dichtbij" in wat:
        vak = (("zak met sleutels", 0, 0.125, 0.93, 0.125, "Front"), ("aansluiting riem, voor", 0, 0.03, 1.06, 0.115, "Front"), ("split voor", 0, 0.02, 0.80, 0.17, "Front"), ("zoom voor", 0, 0.07, 0.22, 0.17, "Front"), ("aansluiting riem, achter", 180, -0.03, 1.06, 0.14, "Back"), ("zoom achter", 180, -0.07, 0.30, 0.17, "Back"))
        paneel([[ref(r, x, z, h, 620, 620) for _, _, x, z, h, r in vak], [neem((x * math.cos(math.radians(a)), 0, z), h, a, 0, True, 620, 620) for _, a, x, z, h, r in vak]], [["referentie, " + v[0] for v in vak], ["model, " + v[0] for v in vak]], pad("rok_dichtbij"))
    if "zonder" in wat:
        rij = []
        for aan in (True, False):
            for q in schort:
                q.hide_render = not aan or q.name.endswith("_sim")
            rij += [neem((0, 0, 0.92), 0.96, a, 0, True, 620, 1100) for a in (0, 42)]
        for q in schort:
            q.hide_render = q.name.endswith("_sim")
        paneel([rij], [["met schort, voor", "met schort, schuin", "schort verborgen, voor", "schort verborgen, schuin"]], pad("met_en_zonder"))
    if "standen" in wat:
        T, rijen, titels = Toneel(p, sc, sk), [], []
        c = json.load(open(p.w("standen.json")))["standen"]
        for i in range(0, 8, 2):
            r, t = [], []
            for s in STANDEN[i : i + 2]:
                m = T.zet(s, "doek")
                q = c[s]["doek"]
                r += [neem(m, 0.78, a, 4, True, 600, 640) for a in (-35, 60)]
                t += [f"{s}, doek: {q['rok']['dieper_dan_3_mm']} punten > 3 mm, rek {q['rek_simulatienet']['grootste_%']} %", f"{s}, schuin links"]
            rijen.append(r), titels.append(t)
        paneel(rijen, titels, pad("rok_standen"))
    if "botten" in wat:
        T, rijen, titels = Toneel(p, sc, sk), [], []
        c = json.load(open(p.w("standen.json")))["standen"]
        for s in ("hoge_trap", "uitval", "hurkzit"):
            r, t = [[], []], [[], []]
            for v, naam in (("doek", "doek"), ("botten_volgen", "botten volgen"), ("botten_in_rust", "botten in rust")):
                m = T.zet(s, v)
                for j, a in enumerate((-35, 60)):
                    r[j].append(neem(m, 0.78, a, 4, True, 520, 560))
                    t[j].append(f"{s}, {naam}" + (f": {c[s][v]['rok']['dieper_dan_3_mm']} punten > 3 mm" if j == 0 else ""))
            rijen.append(r[0] + r[1]), titels.append(t[0] + t[1])
        paneel(rijen, titels, pad("rok_botten_naast_doek"))
    if "simnet" in wat:
        sc, neem, sk = beeldopstelling(p)
        o, n = bpy.data.objects["LV01_schort_rok"], bpy.data.objects["LV01_schort_rok_sim"]
        bpy.data.objects["LV01_schort_sleutels"].hide_render = o.hide_render = True
        net, k = p.lees("net"), p.lees("ketens")

        def licht(naam, kleur=None, attr=None):
            m = bpy.data.materials.new(naam)
            m.use_nodes = True
            nt = m.node_tree
            b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED")
            b.inputs["Roughness"].default_value = 0.8
            if attr:
                a = nt.nodes.new("ShaderNodeAttribute")
                a.attribute_name = attr
                nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
            else:
                b.inputs["Base Color"].default_value = (*kleur, 1)
                b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*kleur, 1), 0.5
            return m

        vlak = maak_object("beeld_net", net["v"], net["f"], sc.collection, None, mats=[licht("net", attr="vast_kleur")])
        for q in vlak.data.polygons:
            q.use_smooth = False
        a = vlak.data.color_attributes.new("vast_kleur", "FLOAT_COLOR", "POINT")
        f = vast(net["z"])[:, None]
        a.data.foreach_set("color", np.c_[np.array([0.10, 0.28, 0.55]) * (1 - f) + np.array([0.85, 0.10, 0.05]) * f, np.ones(len(f))].astype(np.float32).ravel())
        draad = maak_object("beeld_draad", net["v"], net["f"], sc.collection, None, mats=[licht("draad", (0.75, 0.80, 0.88))])
        m = draad.modifiers.new("draad", "WIREFRAME")
        m.thickness, m.offset = 0.0016, 0
        kleuren = ((1.0, 0.45, 0.05), (1.0, 0.80, 0.10), (0.15, 0.75, 1.0), (0.35, 0.95, 0.30))
        bots = []
        nb = len(k["bestaand"])
        for i, naam in enumerate(k["namen"].tolist()):
            M, l_ = k["M0"][nb + i], float(k["lengte"][i])
            y, x, z, kop = M[:3, 1], M[:3, 0], M[:3, 2], M[:3, 3]
            d = 0.007
            q = kop + z * 0.012 + np.array([0 * y, y * 0.18 * l_ + x * d, y * 0.18 * l_ + z * d, y * 0.18 * l_ - x * d, y * 0.18 * l_ - z * d, y * l_ * 0.98])
            pand = next(j for j, w in enumerate(PANDEN) if w in naam)
            bots.append((pand, q))
        t = np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)])
        staaf = []
        for j in range(4):
            q = [b for i, b in bots if i == j]
            staaf.append(maak_object("beeld_bot_" + PANDEN[j], np.concatenate(q), np.concatenate([t + 6 * i for i in range(len(q))]), sc.collection, None, mats=[licht("bot" + PANDEN[j], kleuren[j])]))
            staaf[-1].data.shade_flat()
        kant = (("voor", 0), ("links", 75), ("achter", 180))
        rij = []
        for wat_ in ("net", "botten"):
            vlak.hide_render = draad.hide_render = wat_ != "net"
            for q in staaf:
                q.hide_render = wat_ != "botten"
            rij += [neem((0, 0, 0.62), 0.60, a, 0, True, 560, 1000) for _, a in kant]
        paneel([rij], [[f"simulatienet, {q} (rood = vast)" for q, _ in kant] + [f"45 botten in 10 ketens, {q}" for q, _ in kant]], pad("simnet_en_botten"))


# ================================================================ bewaar en begin


def stap_bewaar(p):
    """De blend en de textures in de uitvoermap; met --kopie gaat alles ook naar die (netwerk)map. Na tien seconden teruggelezen op controlesom."""
    import hashlib
    import shutil
    import time

    som = lambda f: hashlib.sha1(open(f, "rb").read()).hexdigest()
    paren = [(p.werkblend, p.blend)] + [(p.w(f"schort_{s}.png"), os.path.join(p.uit, f"schort_{s}.png")) for s in ("kleur", "ruwheid", "normal")]
    for a, b in paren:
        shutil.copyfile(a, b)
    if p.kopie:
        os.makedirs(os.path.join(p.kopie, "beelden"), exist_ok=True)
        namen = [os.path.basename(b) for _, b in paren] + ["cijfers.json"] + ["beelden/" + f for f in sorted(os.listdir(p.beelden))]
        for f in namen:
            shutil.copyfile(os.path.join(p.uit, f), os.path.join(p.kopie, f))
            paren.append((os.path.join(p.uit, f), os.path.join(p.kopie, f)))
    time.sleep(12)
    for a, b in paren:
        print("  teruggelezen", b, "gelijk:", som(a) == som(b), som(b), flush=True)  # beelden kunnen op de netwerkmap metadata bij krijgen


STAPPEN = {"haal": stap_haal, "vorm": stap_vorm, "textuur": stap_textuur, "bouw": stap_bouw, "sim": stap_sim, "rokdoek": stap_rokdoek, "botten": stap_botten, "meten": stap_meten, "beelden": stap_beelden, "bewaar": stap_bewaar}


def main(argv):
    import time

    argv, optie = list(argv), {"--werk": None, "--naam": "personage_schort_v1", "--kopie": None}
    for k in optie:
        if k in argv:
            i = argv.index(k)
            optie[k] = argv[i + 1]
            del argv[i : i + 2]
    p = Paden(*argv[:2], optie["--werk"], optie["--naam"])
    p.kopie = optie["--kopie"]
    for stap in argv[2:] or list(STAPPEN):
        print("==", stap, flush=True)
        naam, _, wat = stap.partition(":")
        t = time.time()
        STAPPEN[naam](p, *([wat.split(",")] if wat else []))
        print("   klaar in", round(time.time() - t), "s", flush=True)
        if naam != "bewaar":  # na bewaar verandert cijfers.json niet meer
            f = os.path.join(p.uit, "cijfers.json")
            oud = json.load(open(f)).get("duur_s", {}) if os.path.exists(f) else {}
            p.cijfers(duur_s={**oud, stap: round(time.time() - t)})


if __name__ == "__main__":
    main(sys.argv[1:])
