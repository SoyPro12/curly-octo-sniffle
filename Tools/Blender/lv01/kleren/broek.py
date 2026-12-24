"""Broek en riem van LV 01 in hoge resolutie (cutsceneversie).

    LV01_ENGINE=CYCLES python broek.py <basis.blend> <uit.blend>

Hoe het werkt: de broek is een patroon van twee kaarten (links en rechts). Kolom c loopt van de middennaad vooraan (0)
over de zijnaad (M/2) naar de middennaad achteraan (M) en onder het kruis langs de binnennaad terug (tot N); rij r
loopt van de tailleband naar de zoom. Een doeksimulatie laat die stof, die onderaan langer is dan het been, opstropen
tussen de tailleband en de schacht van de laars. Alles wat erop zit (naden, zakken, kleppen, lussen) wordt in
patroonmaten getekend en via dezelfde kaart op de stof gelegd, zodat het elke plooi volgt.

Maten uit de A-pose-beelden (hoogte 1,83 m, zool op 0), in cm:
  tailleband 107 tot 111, riem 4 breed, kruis 88,5, dwarsnaad 65, zoom op de laars 26 tot 28
  dijzak: klep 89 tot 82, zak tot 68, 17 breed (klep) en 15 (zak), midden op de zijnaad; de rechtse hangt lager
  achterzak: 107 tot 93, 11 breed, van 3,8 tot 14,9 naast het midden, klep met punt, twee drukknopen
  steekzak: van de tailleband op 10,5 naast het midden in een boog naar de zijnaad op 101
  gulp: 4 breed, J-stiksel tot 96; lussen: naast de gesp, op de zijden en middenachter
Ruimte: meters, Z omhoog, het personage kijkt langs -Y, zijn linkerkant is +X.
"""

import json
import math
import os
import sys
import time

import bpy  # eerst: de losse bpy-module maakt bmesh en mathutils pas daarna vindbaar
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
import blockout as ruw  # noqa: E402

COLLECTIE = "LV01_K_broek"
M, K = 60, 24  # kolommen: buitenkant per kant, en de binnenkant van de pijp
N = M + K
RT = 27  # rij van het kruis
MAAS = 0.008  # maaswijdte van de simulatie, in rust
STOF = 0.0020  # dikte van het canvas
KANTEN = (1, -1)  # +1 is links (+X)
RUIM = {1: 1.00, -1: 1.06}  # hoeveel extra stof onderaan opstropt, per kant


def zacht(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------------------------------
# Het patroon: rustvorm en beginvorm

def _tabel(tab, z):
    t = np.array(tab, float)
    t = t[t[:, 0].argsort()]
    return [float(np.interp(z * 100, t[:, 0], t[:, i])) / 100 for i in range(1, t.shape[1])]


def _ovaal(cx, hx, y0, y1, n=2.4, m=1440):
    """Superellips die op de buitenkant (+x) begint en over achter (+y) loopt."""
    a = np.linspace(0, 2 * np.pi, m + 1)
    c, s = np.cos(a), np.sin(a)
    return np.stack([cx + hx * np.sign(c) * np.abs(c) ** (2 / n),
                     (y0 + y1) / 2 + (y1 - y0) / 2 * np.sign(s) * np.abs(s) ** (2 / n)], 1)


def _op_lengte(p, t):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return np.stack([np.interp(np.mod(t, 1.0) * d[-1], d, p[:, i]) for i in range(2)], 1), d[-1]


def rek(z, s):
    """Hoeveel langer de stof is dan de weg die ze aflegt (de stof die opstropt)."""
    f = np.interp(z, [0.26, 0.31, 0.38, 0.47, 0.58, 0.68], [1.36, 1.34, 1.26, 1.17, 1.07, 1.01])
    return 1 + (f - 1) * RUIM[s]


def patroon():
    """Per kant de rijen: hoogte in de referentieruimte en de lengte in rust. Beide kanten krijgen evenveel rijen."""
    rijen = {}
    for s in KANTEN:
        z, uit = 0.886, [0.886]
        fijn = [z]
        while z > 0.2690:
            z -= 0.0005 / rek(z, s)
            fijn.append(z)
        rijen[s] = np.array(fijn)
    aantal = int(round(max(len(f) for f in rijen.values()) * 0.0005 / MAAS))
    uit = {s: np.interp(np.linspace(0, len(f) - 1, aantal + 1), np.arange(len(f)), f) for s, f in rijen.items()}
    for s in KANTEN:  # onder de laatste plooi trekt de zoom samen om de laars
        uit[s] = np.r_[uit[s], [0.2655, 0.2660, 0.2655, 0.2605]]
    return uit, aantal + 4



def beginvorm(pas):
    """Kaart G[s] (rijen, N kolommen) met puntnummers, de beginpunten en de rustpunten."""
    zpijp, rl = patroon()
    punten, rust = [], []
    G = {s: np.full((RT + rl + 1, N), -1, int) for s in KANTEN}

    def zet(p, q):
        punten.append(p)
        rust.append(q)
        return len(punten) - 1

    zt = np.linspace(1.128, 0.886, RT + 1)
    zkruis = pas(Vector((0.1, 0, 0.886))).z
    for s in KANTEN:
        t = np.empty(N)
        t[: M + 1] = (np.arange(M + 1) - M / 2) / M * 0.70
        t[M:] = 0.35 + np.arange(K) / K * 0.30
        lap = 0.012 * np.r_[np.cos(np.pi * np.arange(M + 1) / M) ** 8, np.cos(np.pi * np.arange(1, K) / K) * 0 - 0.6 *
                            np.sin(np.pi * np.arange(1, K) / K) + np.abs(np.cos(np.pi * np.arange(1, K) / K)) ** 3]
        zrust = 0.0
        for r in range(RT + rl + 1):
            z = zt[r] if r <= RT else zpijp[s][r - RT]
            if r > RT:
                zrust -= MAAS if r <= RT + rl - 4 else 0.0058
            hw, yf, yb = _tabel(ruw.HEUP, max(z, 0.895))
            romp, omtrek = _op_lengte(_ovaal(0, hw, yf, yb), np.linspace(-0.25, 0.25, M + 1))
            romp[0, 0] = romp[M, 0] = 0.0
            if r <= RT:
                xy = np.empty((N, 2))
                xy[: M + 1] = romp
                xy[M:, 0] = 0
                xy[M:, 1] = np.interp(np.arange(K), [0, K], [yb, yf])
            if r > RT:
                bu, bi, yf, yb = _tabel(ruw.PIJP, z)
                n = 2.35
                w = float(zacht(RT + rl - 5.0, RT + rl - 1.0, r))
                if w > 0:  # de zoom sluit om de schacht van de laars
                    doel = (0.203, 0.090, -0.054, 0.072)
                    bu, bi, yf, yb = [a * (1 - w) + b * w for a, b in zip((bu, bi, yf, yb), doel)]
                pijp, omtrek = _op_lengte(_ovaal((bu + bi) / 2, (bu - bi) / 2, yf, yb, n), t)
                w = float(zacht(0, 5, r - RT))
                top = np.empty((N, 2))
                top[: M + 1] = romp
                top[M:, 0] = 0
                top[M:, 1] = np.interp(np.arange(K), [0, K], [yb, yf])
                xy = top * (1 - w) + pijp * w
                xy[:, 0] = np.maximum(xy[:, 0], 0.004 * min(r - RT, 2))
            # het kruis: voor en achter hoger dan in het midden
            zoom_golf = 0.0028 * np.sin(2 * np.pi * np.arange(N) / N + 1.9 * s) + 0.0012 * np.sin(6 * np.pi * np.arange(N) / N + s)
            hoog = zoom_golf * float(zacht(rl + RT - 9, rl + RT - 2, r)) + lap * math.exp(-max(RT - r, 0) / 4.0 if r <= RT else -(r - RT) / 7.0)
            for c in range(N):
                if r < RT and c > M:
                    continue
                if s == -1 and r <= RT and (c == 0 or c >= M):  # gedeelde naad
                    G[s][r, c] = G[1][r, c]
                    continue
                p = pas(Vector((s * xy[c, 0], xy[c, 1], z + hoog[c])))
                laag = p.z if r <= RT else zkruis + zrust + hoog[c]
                q = Vector((s * xy[c, 0], xy[c, 1], laag))
                G[s][r, c] = zet(tuple(p), tuple(q))
    p0 = np.array(punten)
    for ronde in range(40):  # de gemeten doorsneden zijn hoekig: gladstrijken langs de rijen, zonder kruis, taille en zoom
        nieuw = p0.copy()
        for s in KANTEN:
            c = np.arange(3, M - 2)
            r = np.arange(3, G[s].shape[0] - 4)
            i, boven, onder = G[s][r][:, c], G[s][r - 1][:, c], G[s][r + 1][:, c]
            sterk = np.where(p0[i][..., 2] > 0.60, 0.5, 0.06)[..., None] * np.minimum(1, (np.minimum(c, M - c) - 2) / 6)[None, :, None]
            nieuw[i, :2] = p0[i, :2] + sterk * ((p0[boven, :2] + p0[onder, :2]) / 2 - p0[i, :2])
        p0 = nieuw
    punten = p0
    vlakken, kaart = [], []
    for s in KANTEN:
        for r in range(RT + rl):
            for c in range(M if r < RT else N):
                c1 = c + 1
                v = [G[s][r, c], G[s][r + 1, c], G[s][r + 1, c1 % N], G[s][r, c1 % N]]
                uv = [(c, r), (c, r + 1), (c1, r + 1), (c1, r)]
                if s == -1:
                    v, uv = v[::-1], uv[::-1]
                vlakken.append(v)
                kaart.append([(u + (0 if s == 1 else 1000), w) for u, w in uv])
    return np.array(punten), np.array(rust), G, vlakken, kaart


# ---------------------------------------------------------------------------------------------------------------------
# De botsvormen

def boom(*namen):
    punten, vlakken = [], []
    for naam in namen:
        o = bpy.data.objects[naam]
        k = len(punten)
        punten += [o.matrix_world @ v.co for v in o.data.vertices]
        vlakken += [[i + k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(punten, vlakken)


def mager_lichaam(begin, vlakken, speling=0.012):
    """Manny van middel tot enkel, teruggeduwd tot `speling` binnen de broekvorm.

    Manny is een gespierde pop: zijn dijen steken tot 2,5 cm door het goedgekeurde silhouet van deze magere man. Het
    lichaam in de broek is dus Manny, vermagerd waar het silhouet dat vraagt."""
    o = bpy.data.objects["SKM_Manny_Simple"]
    v = np.array([o.matrix_world @ p.co for p in o.data.vertices])
    in_ = (v[:, 2] > 0.20) & (v[:, 2] < 1.075) & (np.abs(v[:, 0]) < 0.24)
    f = [list(p.vertices) for p in o.data.polygons if all(in_[i] for i in p.vertices)]
    gebruikt = sorted({i for p in f for i in p})
    nr = {i: k for k, i in enumerate(gebruikt)}
    v = v[gebruikt]
    f = [[nr[i] for i in p] for p in f]
    broek = BVHTree.FromPolygons([Vector(p) for p in begin], vlakken)
    diepst = 0.0
    # Manny's kruis ligt 5 cm lager dan dat van de broek: eerst optillen, dan pas de benen vermageren
    tussen = zacht(0.040, 0.014, np.abs(v[:, 0])) * (v[:, 2] < 0.935) * (v[:, 2] > 0.80)
    v[:, 2] += tussen * np.maximum(0, 0.910 + 0.35 * (v[:, 2] - 0.838) - v[:, 2])
    for ronde in range(3):
        for i, p in enumerate(v):
            if p[2] < 0.285:
                continue
            q, n, _, d = broek.find_nearest(Vector(p))
            binnen = -(Vector(p) - q).dot(n)
            ruim = speling + 0.007 * float(zacht(0.055, 0.040, abs(p[0])) * zacht(0.78, 0.82, p[2]))
            if binnen < ruim:
                diepst = max(diepst, -binnen)
                v[i] = q - n * ruim
    return v, f, diepst


# ---------------------------------------------------------------------------------------------------------------------
# De doeksimulatie

def plooizaad(begin, G, vlakken):
    """Scheve, in elkaar grijpende golven die zeggen waar de stof opstropt; de simulatie maakt er plooien van."""
    rng = np.random.default_rng(24)
    d = np.zeros(len(begin))
    zf = np.linspace(0.25, 0.70, 200)
    ff = np.cumsum(2 * np.pi / np.interp(zf, [0.27, 0.36, 0.55], [0.050, 0.066, 0.110])) * (zf[1] - zf[0])
    for s in KANTEN:
        rijen = G[s].shape[0]
        for r in range(RT + 1, rijen - 2):
            z = begin[G[s][r, M // 2], 2]
            kracht = 0.0105 * float(zacht(0.60, 0.40, z)) * (1.0 if r < rijen - 5 else 0.3)
            # de golflengte wordt naar onder toe korter: 11 cm onder de knie, 5 cm op de laars
            fase = float(np.interp(z, zf, ff))
            f = 0.4 if s == 1 else 3.3
            for c in range(N):
                h = 2 * np.pi * c / N
                psi = fase + f + 1.25 * np.sin(h * 2 + f) + 0.9 * np.sin(h - 1.7 * f) + 0.35 * np.sin(3 * h + 2 * f)
                golf = np.sin(psi + 0.45 * np.sin(psi)) * (0.62 + 0.38 * np.sin(h + 0.55 * fase + 2.3 * f))
                golf += 0.35 * np.sin(1.63 * fase - 2 * h + 1.1 * f) * np.sin(h + f)
                d[G[s][r, c]] = kracht * golf
    d += rng.normal(0, 0.0004, len(begin))
    n = normalen(begin, vlakken)
    vrij = np.ones(len(begin))
    for s in KANTEN:
        vrij[G[s][:3].ravel()[G[s][:3].ravel() >= 0]] = 0
        vrij[G[s][-2:].ravel()] = 0
    return begin + n * (d * vrij)[:, None]


def normalen(p, vlakken):
    f = np.asarray(vlakken)
    fn = np.cross(p[f[:, 2]] - p[f[:, 0]], p[f[:, 3]] - p[f[:, 1]])
    n = np.zeros_like(p)
    for k in range(4):
        np.add.at(n, f[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def _net(naam, punten, vlakken):
    mesh = bpy.data.meshes.new(naam)
    mesh.from_pydata([tuple(map(float, p)) for p in punten], [], [tuple(map(int, f)) for f in vlakken])
    mesh.update()
    return mesh


class Botsing:
    """Hoogtekaart van een botsvorm rond een as: voor elke hoogte en hoek de straal van het oppervlak."""

    DZ, HOEKEN = 0.006, 90

    def __init__(self, bvh, as_x, as_y, z0, z1, ver, midden=None):
        self.z0, self.ax, self.ay = z0, as_x, as_y
        self.nz = int(math.ceil((z1 - z0) / self.DZ)) + 1
        self.r = np.zeros((self.nz, self.HOEKEN))
        for i in range(self.nz):
            z = z0 + i * self.DZ
            as_ = Vector((as_x(z), as_y(z), z))
            for j in range(self.HOEKEN):
                h = 2 * math.pi * j / self.HOEKEN
                d = Vector((math.cos(h), math.sin(h), 0))
                start = ver
                if midden and d.x * as_.x < 0:  # niet verder dan het midden: daar begint het andere been
                    start = min(ver, abs(as_.x / d.x) if abs(d.x) > 1e-6 else ver)
                raak = bvh.ray_cast(as_ + d * start, -d, start)
                self.r[i, j] = start - raak[3] if raak[0] is not None else 0.0

    def houd(self, p, ruimte):
        """Trekt punten die meer dan `ruimte` buiten het oppervlak liggen half terug."""
        dx, dy, r, doel = self._straal(p)
        f = np.where((doel > 0) & (r > doel + ruimte), 0.5 + 0.5 * (doel + ruimte) / r, 1.0)
        p[:, 0] += dx * (f - 1)
        p[:, 1] += dy * (f - 1)

    def duw(self, p, los):
        """Zet punten die dichter dan `los` op het oppervlak liggen terug naar buiten."""
        dx, dy, r, doel = self._straal(p)
        f = np.where((doel > 0) & (r < doel + los), (doel + los) / r, 1.0)
        p[:, 0] += dx * (f - 1)
        p[:, 1] += dy * (f - 1)

    def _straal(self, p):
        ax, ay = self.ax(p[:, 2]), self.ay(p[:, 2])
        dx, dy = p[:, 0] - ax, p[:, 1] - ay
        r = np.hypot(dx, dy) + 1e-9
        fz = np.clip((p[:, 2] - self.z0) / self.DZ, 0, self.nz - 1.001)
        fh = np.mod(np.arctan2(dy, dx) / (2 * np.pi), 1) * self.HOEKEN
        iz, ih = fz.astype(int), fh.astype(int) % self.HOEKEN
        tz, th = fz - iz, fh - np.floor(fh)
        jh = (ih + 1) % self.HOEKEN
        doel = ((self.r[iz, ih] * (1 - th) + self.r[iz, jh] * th) * (1 - tz)
                + (self.r[iz + 1, ih] * (1 - th) + self.r[iz + 1, jh] * th) * tz)
        return dx, dy, r, doel


def _lijn(a, b):
    """Rechte tussen twee gewrichten als functie van z."""
    return (lambda z: a.x + (b.x - a.x) * (z - a.z) / (b.z - a.z)), (lambda z: a.y + (b.y - a.y) * (z - a.z) / (b.z - a.z))


def botsvormen(lichaam, begin, G):
    """Per been: het vermagerde lichaam en de laars samen. De as volgt het midden van de broekspijp."""
    uit = {}
    for s in KANTEN:
        laars = bpy.data.objects["LV01_laars_" + ("l" if s == 1 else "r")]
        punten = [Vector(p) for p in lichaam[0]]
        vlakken = [list(f) for f in lichaam[1]]
        k = len(punten)
        punten += [laars.matrix_world @ v.co for v in laars.data.vertices]
        vlakken += [[i + k for i in p.vertices] for p in laars.data.polygons]
        bvh = BVHTree.FromPolygons(punten, vlakken)
        ringen = begin[G[s][RT + 1: -5]]
        z = ringen[:, :, 2].mean(1)[::-1]
        mx = ((ringen[:, :, 0].max(1) + ringen[:, :, 0].min(1)) / 2)[::-1]
        my = ((ringen[:, :, 1].max(1) + ringen[:, :, 1].min(1)) / 2)[::-1]
        b = Botsing(bvh, lambda q, z=z, m=mx: np.interp(q, z, m), lambda q, z=z, m=my: np.interp(q, z, m),
               0.235, 0.86, 0.16, midden=True)
        r = np.pad(b.r, ((1, 1), (0, 0)), mode="edge")
        r = np.maximum(np.maximum(r[:-2], r[2:]), r[1:-1])  # de rand van de schacht telt een cel ruimer
        b.r = np.maximum(np.maximum(np.roll(r, 1, 1), np.roll(r, -1, 1)), r)
        # de kraag van de uitgewerkte laars staat aan de buitenkant tot 1,5 cm wijder dan die van het ruwe model
        hoek = 2 * np.pi * np.arange(b.HOEKEN) / b.HOEKEN
        laag = zacht(0.292, 0.284, b.z0 + np.arange(b.nz) * b.DZ)
        b.r += 0.014 * laag[:, None] * (np.clip(s * np.cos(hoek), 0, 1) ** 0.7)[None]
        uit[s] = b
    return uit


def _paren(G):
    """Verbindingen van het doek, per groep zonder gedeelde punten: rek (langs en rond), schering en buiging."""
    groepen = []

    def voeg(a, b, soort):
        a, b = a.ravel(), b.ravel()
        goed = (a >= 0) & (b >= 0)
        if goed.any():
            groepen.append((a[goed], b[goed], soort))

    for s in KANTEN:
        g = G[s]
        romp, been = g[: RT + 1, : M + 1], g[RT:]
        for blok, rond in ((romp, False), (been, True)):
            for stap, soort in ((1, "rek"), (2, "buig2"), (4, "buig4"), (8, "buig8")):
                for p in range(2 * stap):
                    if p % (2 * stap) < stap:
                        for q in (0, stap):
                            r = np.arange(p + q, blok.shape[0] - stap, 2 * stap)
                            if q == 0 or stap > 0:
                                voeg(blok[r], blok[r + stap], soort + "_langs")
                for p in range(2 * stap):
                    c = np.arange(p, blok.shape[1] if rond else blok.shape[1] - stap, 2 * stap)
                    voeg(blok[:, c], blok[:, (c + stap) % blok.shape[1]], soort + "_rond")
            for p in range(2):
                r = np.arange(p, blok.shape[0] - 1, 2)[:, None]
                for q in range(2):
                    c = np.arange(q, blok.shape[1] if rond else blok.shape[1] - 1, 2)[None]
                    c1 = (c + 1) % blok.shape[1]
                    voeg(blok[r, c], blok[r + 1, c1], "scheer")
                    voeg(blok[r, c1], blok[r + 1, c], "scheer")
    for r in range(RT):
        for c in (1, M - 1):
            voeg(G[1][r: r + 1, c], G[-1][r: r + 1, c], "buig2_rond")
    return groepen


def _zelfbotsing(p, buur, dik, w):
    """Duwt stoflagen die elkaar raken uit elkaar. `buur` is (rij, kolom, kant) om naaste buren over te slaan."""
    cel = np.floor(p / dik).astype(np.int64)
    cel -= cel.min(0) - 1
    maten = cel.max(0) + 2
    sleutel = (cel[:, 0] * maten[1] + cel[:, 1]) * maten[2] + cel[:, 2]
    orde = np.argsort(sleutel, kind="stable")
    ss = sleutel[orde]
    ii, jj = [], []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                sprong = (dx * maten[1] + dy) * maten[2] + dz
                if sprong < 0:
                    continue
                lo = np.searchsorted(ss, sleutel + sprong, "left")
                aantal = np.searchsorted(ss, sleutel + sprong, "right") - lo
                i = np.repeat(np.arange(len(p)), aantal)
                if not len(i):
                    continue
                begin = np.repeat(lo - np.r_[0, np.cumsum(aantal)[:-1]], aantal)
                j = orde[begin + np.arange(len(i))]
                if sprong == 0:
                    houd = i < j
                    i, j = i[houd], j[houd]
                ii.append(i)
                jj.append(j)
    i, j = np.concatenate(ii), np.concatenate(jj)
    dr = np.abs(buur[i, 0] - buur[j, 0])
    dc = np.abs(buur[i, 1] - buur[j, 1])
    dc = np.minimum(dc, N - dc)
    ver = (buur[i, 2] != buur[j, 2]) | (dr + dc > 3)
    i, j = i[ver], j[ver]
    d = p[i] - p[j]
    lang = np.linalg.norm(d, axis=1)
    raak = lang < dik
    i, j, d, lang = i[raak], j[raak], d[raak], lang[raak]
    if not len(i):
        return 0
    duw = d / np.maximum(lang, 1e-6)[:, None] * ((dik - lang) * 0.5)[:, None]
    som, tel = np.zeros_like(p), np.zeros(len(p))
    np.add.at(som, i, duw)
    np.add.at(som, j, -duw)
    np.add.at(tel, i, 1)
    np.add.at(tel, j, 1)
    p += som / np.maximum(tel, 1)[:, None] * w[:, None]
    return len(i)


def simuleer(begin, rust, G, vlakken, bots, stappen=1000):
    """Doek met vaste afstanden (position based dynamics) op het patroonrooster, gedempt tot het hangt.

    Zonder Blenders eigen doeksimulatie: die deed over dit net met zelfbotsing meer dan tien minuten zonder een
    uitkomst, en ze geeft met meer rekenkernen niet altijd hetzelfde antwoord."""
    p = plooizaad(begin, G, vlakken)
    w = np.ones(len(p))
    trek = np.zeros(len(p))
    buur = np.zeros((len(p), 3), int)
    for s in KANTEN:
        g = G[s]
        for r in range(g.shape[0]):
            i = g[r][g[r] >= 0]
            z = begin[g[r, M // 2], 2]
            if r <= 4 or r >= g.shape[0] - 2:
                w[i] = 0
            trek[i] = 0.02 if r <= RT + 1 else 0.004 + 0.008 * float(zacht(0.62, 0.84, z))
            for c in np.flatnonzero(g[r] >= 0):
                buur[g[r, c]] = (r, c, s if r > RT and 0 < c else 0)
    stijf = {"rek": 0.9, "scheer": 0.30, "buig2": 0.35, "buig4": 0.12, "buig8": 0.05}
    groepen = []
    for a, b, soort in _paren(G):
        lengte = np.linalg.norm(rust[a] - rust[b], axis=1)
        if soort.endswith("rond"):
            lengte = lengte * (1.0 + 0.02 * zacht(0.62, 0.45, begin[a][:, 2]))
        som = np.maximum(w[a] + w[b], 1e-9)
        k = stijf[soort.split("_")[0]]
        if soort[:5] in ("buig4", "buig8"):
            k = k * (0.45 + 0.55 * zacht(0.50, 0.66, begin[a][:, 2]))
        groepen.append((a, b, lengte, (k * w[a] / som)[:, None], (k * w[b] / som)[:, None], soort.startswith("buig")))
    kant = {s: np.unique(G[s][RT + 1:]) for s in KANTEN}
    # Het goedgekeurde silhouet: geen plooi komt meer dan 10 mm buiten de vorm van het ruwe model.
    vorm = BVHTree.FromPolygons([Vector(q) for q in begin], vlakken)
    grens = {s: Botsing(vorm, bots[s].ax, bots[s].ay, 0.250, 0.86, 0.20, midden=True) for s in KANTEN}
    v = np.zeros_like(p)
    klok = time.time()
    for s in KANTEN:  # ook de vastgezette zoom ligt vrij om de laars
        q = p[kant[s]]
        bots[s].duw(q, 0.0058)
        p[kant[s]] = q
    doel = p.copy()
    for stap in range(stappen):
        oud = p.copy()
        demping = 0.94 if stap < stappen * 0.7 else 0.85
        v[:, 2] -= 0.000008
        p += np.clip(v * demping, -0.002, 0.002) * w[:, None]
        for a, b, lengte, wa, wb, buig in groepen:
            d = p[b] - p[a]
            nu = np.sqrt(np.einsum("ij,ij->i", d, d)) + 1e-9
            f = (nu - lengte) / nu
            if buig:
                f = np.minimum(f, 0)  # buigstijfheid duwt alleen open
            d *= f[:, None]
            p[a] += d * wa
            p[b] -= d * wb
        p += (doel - p) * trek[:, None]
        for s in KANTEN:
            q = p[kant[s]]
            grens[s].houd(q, 0.010)
            bots[s].duw(q, 0.0056)
            q[:, 0] = s * np.maximum(s * q[:, 0], 0.0025)
            p[kant[s]] = np.where(w[kant[s], None] > 0, q, p[kant[s]])
        if stap % 4 == 0:
            raak = _zelfbotsing(p, buur, 0.0065, w)
        v = p - oud
        if stap % 200 == 199:
            print("  doek: stap %d, %.0f s, beweging %.4f mm, %d contacten" % (
                stap + 1, time.time() - klok, 1000 * np.abs(v).mean(), raak), flush=True)
    return p


# ---------------------------------------------------------------------------------------------------------------------
# De stof als vloeiend oppervlak: een kubische B-spline over het patroon, gelijk aan het Catmull-Clark-oppervlak

RAND = 8


class Doek:
    """Rekent patroonmaten (kant, kolom, rij) om naar plek en normaal op de stof."""

    def __init__(self, punten, G):
        self.vlak = {}
        for s in KANTEN:
            g, ander = G[s], G[-s]
            rijen = g.shape[0]
            nr = np.zeros((rijen, N + 2 * RAND), int)
            for r in range(rijen):
                for k in range(-RAND, N + RAND):
                    if r > RT:
                        i = g[r, k % N]
                    elif k < 0:
                        i = ander[r, -k]
                    elif k <= M:
                        i = g[r, k]
                    else:
                        i = ander[r, max(2 * M - k, 0)]
                    nr[r, k + RAND] = i
            q = punten[nr]
            boven = [2 * q[0] - q[2], 2 * q[0] - q[1]]
            onder = [2 * q[-1] - q[-2], 2 * q[-1] - q[-3]]
            self.vlak[s] = np.concatenate([np.array(boven), q, np.array(onder)])
        self.rijen = rijen

    def glad(self, sigma):
        """Hetzelfde doek zonder plooien: de vorm waar een stijve zak op ligt."""
        kern = np.exp(-0.5 * (np.arange(-3 * sigma, 3 * sigma + 1) / sigma) ** 2)
        kern /= kern.sum()
        uit = Doek.__new__(Doek)
        uit.rijen, uit.vlak = self.rijen, {}
        for s, q in self.vlak.items():
            for as_ in (0, 1):
                breed = np.concatenate([np.take(q, [0] * (3 * sigma), as_), q, np.take(q, [-1] * (3 * sigma), as_)], as_)
                q = np.apply_along_axis(lambda x: np.convolve(x, kern, "valid"), as_, breed)
            uit.vlak[s] = q
        return uit

    def __call__(self, s, c, r):
        c, r = np.broadcast_arrays(np.asarray(c, float), np.asarray(r, float))
        c = np.where(r > RT + 2, np.mod(c, N), c)  # een pijp loopt rond
        q = self.vlak[s]
        u = np.clip(c + RAND, 1.0, q.shape[1] - 2.001)
        w = np.clip(r + 2, 1.0, q.shape[0] - 2.001)
        iu, iw = np.floor(u).astype(int), np.floor(w).astype(int)
        u, w = u - iu, w - iw

        def basis(x):
            return (np.stack([(1 - x) ** 3, 3 * x ** 3 - 6 * x ** 2 + 4, -3 * x ** 3 + 3 * x ** 2 + 3 * x + 1, x ** 3]) / 6,
                    np.stack([-(1 - x) ** 2, 3 * x ** 2 - 4 * x, -3 * x ** 2 + 2 * x + 1, x ** 2]) / 2)

        (bu, du), (bw, dw) = basis(u), basis(w)
        p, pu, pw = (np.zeros(c.shape + (3,)) for _ in range(3))
        for a in range(4):
            for b in range(4):
                x = q[iw + a - 1, iu + b - 1]
                p += (bw[a] * bu[b])[..., None] * x
                pu += (bw[a] * du[b])[..., None] * x
                pw += (dw[a] * bu[b])[..., None] * x
        n = np.cross(pw, pu) * s
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        return p, n, pu, pw

    def zoek(self, s, x=None, z=None, achter=False, c=None):
        """Kolom en rij waar de stof op hoogte z ligt, bij kolom c of bij afstand x van het midden."""
        c0, c1 = (M / 2, M) if achter else (0, M / 2)
        r = 0.4 * self.rijen
        kol = c if c is not None else (c0 + c1) / 2
        for _ in range(25):
            rr = np.linspace(0, self.rijen - 1, 1200)
            zz = self(s, np.full(1200, kol), rr)[0][:, 2]
            r = float(rr[np.argmin(np.abs(zz - z))])
            if c is not None:
                break
            cc = np.linspace(c0, c1, 600)
            xx = np.abs(self(s, cc, np.full(600, r))[0][:, 0])
            nieuw = float(cc[np.argmin(np.abs(xx - x))])
            if abs(nieuw - kol) < 0.02:
                break
            kol = nieuw
        return kol, r


def ruis(x, y, zaad=0):
    """Gladde ruis tussen -1 en 1: een som van golven in willekeurige richtingen."""
    rng = np.random.default_rng(zaad)
    uit = np.zeros(np.broadcast(x, y).shape)
    for _ in range(9):
        h, k, f = rng.uniform(0, 2 * np.pi), rng.uniform(0.6, 1.7), rng.uniform(0, 2 * np.pi)
        uit += np.sin(k * (x * np.cos(h) + y * np.sin(h)) + f)
    return uit / 4.0


# ---------------------------------------------------------------------------------------------------------------------
# Patroondelen op de stof

STEEK = {1: (13.5, 13.0), -1: (14.2, 13.4)}  # steekzak: kolom bij de tailleband, rij bij de zijnaad


def steekzak(s, c, r):
    """1 op de rand van de steekzak, kleiner in de opening (de hoek tegen zijnaad en tailleband)."""
    c0, r1 = STEEK[s]
    a = np.clip((M / 2 - c) / (M / 2 - c0), 0, None)
    b = np.clip((r - 3.0) / (r1 - 3.0), 0, None)
    return (a ** 2.3 + b ** 2.3) ** (1 / 2.3)


class Broek:
    def __init__(self, doek, naad_r):
        self.doek, self.vlak = doek, doek.glad(4)
        self.naad_r = naad_r
        self.punten, self.vlakken = [], []
        self.klinken = []  # (plek, normaal, straal, bot)
        self.tel = 0

    def reliëf(self, s, c, r):
        """Verschuiving van de stof langs haar normaal: plooitjes langs de naden, de steekzak, slijtage."""
        c, r = np.broadcast_arrays(np.asarray(c, float), np.asarray(r, float))
        c = np.where(r > RT + 2, np.mod(c, N), c)
        d = 0.00035 * ruis(c * 0.55, r * 0.55, 3 + s) + 0.00012 * ruis(c * 2.1, r * 2.1, 9 + s)
        # kreukels: korte scherpe vouwtjes dwars op het been, waar de stof vaak buigt (kuil van de knie, kruis, boven de laars)
        waar = zacht(self.naad_r(s, c) + 1, self.naad_r(s, c) + 9, r) * zacht(self.doek.rijen - 2, self.doek.rijen - 7, r)
        kruis = np.exp(-(np.hypot(np.minimum(c, np.abs(M - c)), r - RT) / 7.0) ** 2) * 0.8
        k = ruis(c * 0.36, r * 1.05, 31 + s) + 0.35 * ruis(c * 0.9, r * 2.0, 33 + s)
        d = d + np.maximum(waar * (0.5 + 0.5 * ruis(c * 0.13, r * 0.16, 35 + s)), kruis) * (0.0004 - 0.0012 * np.exp(-np.abs(k) / 0.30) * zacht(-0.4, 0.5, ruis(c * 0.2, r * 0.3, 39 + s)))
        golf = np.sin(r * 5.2 + 1.4 * np.sin(r * 0.9 + s)) * (0.6 + 0.4 * np.sin(r * 0.47 + 2 * s))
        for naad, vanaf in ((M / 2, 13), (M + K / 2, RT + 1)):
            ver = np.abs(c - naad)
            d = d + 0.00055 * golf * np.exp(-(ver / 1.7) ** 2) * zacht(vanaf - 1, vanaf + 2, r)
        dwars = np.sin(c * 3.1 + 2.0 * np.sin(c * 0.83 - s)) * (0.55 + 0.45 * np.sin(c * 0.37 + 2 * s))
        d = d + 0.00050 * dwars * np.exp(-((r - self.naad_r(s, c)) / 1.6) ** 2)
        d = d + 0.0009 * np.sin(c * 2.6 + 1.5 * np.sin(c * 0.7 + s)) * (0.6 + 0.4 * np.sin(c * 0.33 + s)) * np.exp(-((r - (self.doek.rijen - 4)) / 1.8) ** 2)
        f = steekzak(s, c, r)
        binnen = zacht(1.02, 0.97, f) * zacht(0.35, 0.8, f) * zacht(M / 2 - 0.65, M / 2 - 1.7, c) * zacht(1.5, 3.5, r)
        return d - 0.0024 * binnen

    def leg(self, s, c, r, h, onder=None, plat=0.0, dicht=False):
        """Legt een rooster als gesloten lap op de stof. h en onder zijn hoogten boven de stof in meter; plat (0 tot 1)
        mengt van de geplooide stof naar het gladde vlak eronder."""
        c, r = np.asarray(c, float), np.asarray(r, float)
        h = np.broadcast_to(h, c.shape)
        onder = np.full(c.shape, -0.0008) if onder is None else np.broadcast_to(onder, c.shape)
        p, n, _, _ = self.doek(s, c, r)
        kaal = p
        p = p + n * self.reliëf(s, c, r)[..., None]
        if np.any(np.asarray(plat) > 0):
            w = np.broadcast_to(plat, c.shape)[..., None]
            q, m, _, _ = self.vlak(s, c, r)
            hoger = np.maximum(0, ((kaal - q) * m).sum(-1, keepdims=True))  # de zak ligt op de plooien, niet erin
            p = p * (1 - w) + (q + m * hoger * 0.7) * w
            n = n * (1 - w) + m * w
            n /= np.linalg.norm(n, axis=-1, keepdims=True)
        self.schil(p + n * h[..., None], p + n * onder[..., None])
        return p + n * h[..., None], n

    def schil(self, boven, onder):
        """Gesloten schil tussen twee roosters."""
        H, B = boven.shape[:2]
        k = self.tel
        self.punten += [boven.reshape(-1, 3), onder.reshape(-1, 3)]
        self.tel += 2 * H * B
        i = np.arange(H * B).reshape(H, B) + k
        j = i + H * B
        f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        g = np.stack([j[:-1, :-1], j[:-1, 1:], j[1:, 1:], j[1:, :-1]], -1).reshape(-1, 4)
        om = np.r_[i[0, :], i[1:, -1], i[-1, -2::-1], i[-2:0:-1, 0]]
        od = om + H * B
        zij = np.stack([om, np.roll(om, -1), np.roll(od, -1), od], -1)
        alles = np.concatenate([f, g, zij])
        # de buitenkant wijst van onder naar boven, hoe het rooster ook loopt
        n = np.cross(boven[1:, :-1] - boven[:-1, :-1], boven[:-1, 1:] - boven[:-1, :-1])
        goed = float((n * (boven - onder)[:-1, :-1]).sum()) > 0
        self.vlakken.append(alles if goed else alles[:, ::-1])

    def stap(self, s, c, r):
        """Meter per kolom en per rij rond een plek, op het gladde vlak."""
        _, _, pu, pw = self.vlak(s, np.array([c]), np.array([r]))
        return float(np.linalg.norm(pu)), float(np.linalg.norm(pw))


def as_met_rand(lengte, stap, rand=0.0006):
    """Verdeling van 0 tot `lengte` met extra lijnen aan de rand, voor een afgeronde kant."""
    binnen = np.linspace(rand * 2.4, lengte - rand * 2.4, max(int(round(lengte / stap)), 2))
    return np.r_[0, rand * 0.35, rand, binnen, lengte - rand, lengte - rand * 0.35, lengte]


def rond_af(e, dik, rand=0.0013):
    """Hoogte van een lap van dikte `dik` op afstand e van zijn rand: een kwartronde kant."""
    t = np.clip(e / rand, 0, 1)
    return dik * (0.55 + 0.45 * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)))


def naadband(b, s, cr, breed, dik=0.0016, stap=0.004, deel=None):
    """Platte dubbelgestikte naad langs een lijn cr(t) -> (c, r), t van 0 tot 1. Twee stikgroeven langs de randen."""
    t = np.linspace(0, 1, 400)
    c, r = cr(t)
    p = b.doek(s, c, r)[0]
    lang = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.interp(as_met_rand(lang[-1], stap), lang, t)
    e_langs = as_met_rand(lang[-1], stap)
    c, r = cr(u)
    dc, dr = np.gradient(c, u), np.gradient(r, u)
    _, _, pu, pw = b.doek(s, c, r)
    lu, lw = np.linalg.norm(pu, axis=1), np.linalg.norm(pw, axis=1)
    x, y = dc * lu, dr * lw
    l = np.hypot(x, y)
    nc, nr = -y / l / lu, x / l / lw  # dwars op de naad, in kolommen en rijen per meter
    v = as_met_rand(breed, 0.0011) - breed / 2
    e = np.minimum(breed / 2 - np.abs(v)[None], np.minimum(e_langs, e_langs[-1] - e_langs)[:, None])
    slinger = 0.0007 * np.sin(e_langs * 21 + s) + 0.0004 * np.sin(e_langs * 67)
    w = v[None] + slinger[:, None]
    h = rond_af(e, dik) - 0.00045 * np.exp(-((np.abs(v)[None] - breed / 2 + 0.0026) / 0.0008) ** 2)
    h = h + 0.00025 * np.sin(e_langs * 900)[:, None] * np.exp(-((np.abs(v)[None] - breed / 2) / 0.003) ** 2)
    b.leg(s, c[:, None] + nc[:, None] * w, r[:, None] + nr[:, None] * w, h)


def zak(b, s, c0, r0, breed, hoog, diep, hoek=0.0, schuin=0.022, plooi=True, zaad=0, boven=1.0, trap=1.0):
    """Opgestikte zak. (c0, r0) is het midden van de bovenrand. Geeft een functie die (x, y) in meter omzet naar
    patroonmaten en de hoogte van de zak daar."""
    sc, sr = b.stap(s, c0, r0 + 4)
    ch, sh = math.cos(math.radians(hoek)), math.sin(math.radians(hoek))

    def plek(x, y):
        return c0 + (x * ch - y * sh) / sc, r0 + (x * sh + y * ch) / sr

    def halve(y):
        return breed / 2 - np.clip(schuin - (hoog - y), 0, None) + 0.0012 * np.sin(y * 40 + zaad)

    def hoogte(x, y, glad=False):
        hw = halve(y)
        e = np.minimum(hw - np.abs(x), (hoog - y) * 1.0)
        bol = np.clip(e / 0.012, 0, 1)
        h = 0.0022 + diep * np.sqrt(np.clip(1 - (1 - bol) ** 2, 0, 1)) * (0.62 + 0.38 * zacht(0, hoog * 0.75, y)) * boven
        h = h + 0.10 * diep * np.cos(np.clip(x / hw, -1, 1) * np.pi / 2) * zacht(0, hoog * 0.6, y)
        if plooi and not glad:
            pl = breed * 0.17
            sterk = zacht(hoog - 0.012, hoog - 0.055, y)
            h = h + 0.0016 * zacht(pl + 0.001, pl - 0.001, np.abs(x)) * sterk
            for kant in (-1, 1):
                x0 = kant * pl + 0.002 * np.sin(y * 30 + zaad + kant)
                h = h - 0.0042 * np.exp(-((x - x0) / 0.0016) ** 2) * sterk * trap
                h = h - 0.0016 * np.exp(-((x - x0) / 0.007) ** 2) * sterk
        h = h + 0.13 * diep * ruis(x * 62, y * 48, 40 + zaad) * np.clip(e / 0.02, 0, 1)
        h = h + 0.05 * diep * np.sin((y * 0.9 + x * 0.55 + 0.004 * np.sin(x * 70 + zaad)) * 150 + zaad) * zacht(hoog * 0.6, hoog * 0.95, y) * np.clip(e / 0.015, 0, 1)
        # omgestikte rand
        h = h + 0.0009 * zacht(0.0075, 0.0062, e) * zacht(0.0, 0.0015, e) - 0.0006 * np.exp(-((e - 0.0068) / 0.0008) ** 2)
        return h, e

    y = as_met_rand(hoog, 0.0016)
    a = as_met_rand(breed, 0.0014) / breed * 2 - 1
    Y = np.repeat(y[:, None], len(a), 1)
    X = a[None] * halve(Y)
    h, e = hoogte(X, Y)
    h = np.where(e < 0.0012, h * (0.35 + 0.65 * np.sqrt(np.clip(e / 0.0012, 0, 1))), h)
    C, R_ = plek(X, Y)
    b.leg(s, C, R_, h, plat=zacht(0.0, 0.016, e) * 0.85)
    return plek, hoogte


def klep(b, s, zakdeel, breed, hoog, punt=0.0, schuin=0.012, lucht=0.0035, zaad=0, knopen=(-0.055, 0.055), bot="thigh_l",
         scheef=0.0, straal=0.0068, tops=0.0):
    """Klep over een zak, los aan de onderkant, met drukknopen."""
    plek, hoogte = zakdeel
    dik = 0.0030

    def onderrand(x):
        t = np.abs(x) / (breed / 2)
        return hoog + punt * (1 - t) - np.clip(np.abs(x) - (breed / 2 - schuin), 0, None) + scheef * x / breed

    x = as_met_rand(breed, 0.0014) - breed / 2
    y = as_met_rand(1.0, 0.0016 / hoog, 0.0006 / hoog)
    X = np.repeat(x[None], len(y), 0) * (1 + 0.012 * np.sin(y * 3 + zaad))[:, None]
    Y = y[:, None] * onderrand(X) - 0.004
    onderkant, e_zak = hoogte(np.clip(X, -breed / 2 + 0.010, breed / 2 - 0.010) * 0.94, np.maximum(Y, 0.0), glad=True)
    e = np.minimum(breed / 2 - np.abs(X) / 1.02, np.minimum(Y + 0.004, onderrand(X) - 0.004 - Y))
    zij = np.clip((breed / 2 - np.abs(X)) / 0.014, 0, 1)
    rust = onderkant * (0.38 + 0.62 * np.sqrt(np.clip(1 - (1 - zij) ** 2, 0, 1)))
    los = zacht(0.0, 0.8, Y / hoog)
    krul = 0.0022 * (1 + np.sin(X * 48 + zaad)) * zacht(0.55, 1.05, Y / hoog)
    knoop = np.zeros_like(X)
    for k in knopen:
        knoop = np.maximum(knoop, np.exp(-(((X - k) / 0.014) ** 2 + ((Y - hoog * 0.74) / 0.014) ** 2)))
    top = zacht(0.010, 0.0, Y + 0.004)
    onder = (tops * top + rust * (1 - top * 0.75) + lucht * (0.25 + 0.75 * los) * (1 - 0.8 * knoop) + krul * (1 - knoop)
             + 0.0006 * ruis(X * 90, Y * 90, 70 + zaad))
    rand = 0.0006 * zacht(0.0075, 0.0062, e) - 0.0007 * np.exp(-((e - 0.0070) / 0.0008) ** 2)
    boven = onder + rond_af(e, dik) + rand
    onder = onder + dik * 0.35 * (1 - np.clip(e / 0.0013, 0, 1))
    onder = np.where(Y < 0.001, -0.0008, onder)
    C, R_ = plek(X, Y)
    p, n = b.leg(s, C, R_, boven, onder, plat=0.85 * zacht(-0.004, 0.012, Y))
    for k in knopen:
        i = np.unravel_index(np.argmin((X - k) ** 2 + (Y - hoog * 0.74) ** 2), X.shape)
        nn = n[max(i[0] - 5, 0): i[0] + 6, max(i[1] - 5, 0): i[1] + 6].reshape(-1, 3).mean(0)
        b.klinken.append((p[i] + nn / np.linalg.norm(nn) * 0.0002, nn, straal, bot))
    for kant in (-1, 1):  # trens: een dicht gestikt blokje in de bovenhoek
        cx = kant * (breed / 2 - 0.013)
        xx = as_met_rand(0.011, 0.0012) - 0.0055 + cx
        yy = as_met_rand(0.0032, 0.0010) + 0.0005
        XX, YY = np.meshgrid(xx, yy)
        j = [int(np.argmin(np.abs(x - q))) for q in xx]
        i = [int(np.argmin(np.abs(Y[:, j[0]] - q))) for q in yy]
        hh = boven[np.ix_(i, j)]
        ee = np.minimum(0.0055 - np.abs(XX - cx), np.minimum(YY - 0.0005, 0.0037 - YY))
        C, R_ = plek(XX, YY)
        b.leg(s, C, R_, hh + rond_af(ee, 0.0011) + 0.0002 * np.sin(XX * 5200), hh - 0.0006, plat=0.85 * zacht(-0.004, 0.012, YY))
    return p, n


def trekplooien(p, G, vlakken):
    """Ondiepe trekplooien uit het kruis naar de heupen en over de dijen; daar houdt het doek zelf te weinig over."""
    p = p.copy()
    for ronde in range(60):  # de overgang van heup naar pijp en de fijne rimpels van het rekenrooster gladstrijken
        nieuw = p.copy()
        for s in KANTEN:
            g = G[s]
            c = np.arange(1, M)
            r = np.arange(4, g.shape[0] - 3)
            i = g[r][:, c]
            z = p[i, 2]
            sterk = 0.5 * zacht(0.76, 0.84, z) * zacht(0.98, 0.93, z) * np.minimum(1, np.minimum(c, M - c) / 10.0)
            if ronde < 12:
                sterk = np.maximum(sterk, 0.35 * zacht(0.52, 0.62, z))
            mid = (p[g[r - 1][:, c]] + p[g[r + 1][:, c]] + p[g[r][:, c - 1]] + p[g[r][:, c + 1]]) / 4
            nieuw[i] = p[i] + sterk[..., None] * (mid - p[i])
        p = nieuw
    n = normalen(p, vlakken)
    d = np.zeros(len(p))
    for s in KANTEN:
        g = G[s]
        r, c = np.nonzero(g >= 0)
        i = g[r, c]
        uit = np.zeros(len(i))
        for hart, sterk, f in ((0, 0.0024, 0.3), (M, 0.0030, 1.9)):
            x, y = np.abs(c - hart), (r - RT + 1.0)
            ver, hoek = np.hypot(x, y), np.arctan2(y, x + 1e-9)
            uit += sterk * np.cos(hoek * 7.5 + f + 0.9 * s + 0.05 * ver) * np.exp(-((ver - 12) / 9.0) ** 2) * (x < 34)
        z = p[i, 2]
        breed = zacht(0.52, 0.66, z) * zacht(0.98, 0.84, z)
        uit += 0.0020 * breed * np.sin(r * 0.42 + c * 0.17 * s + 0.8 * np.sin(c * 0.21 + s) + s)
        uit += 0.0016 * zacht(0.90, 0.97, z) * zacht(1.075, 1.03, z) * ruis(c * 0.30, r * 0.36, 17 + s)
        rand = np.where(r <= RT, np.minimum(1, np.minimum(c, M - c) / 3.0), 1)
        d[i] = uit * rand
    return p + n * d[:, None]


def vrij_van_hemd(p, G, ruimte=0.0068):
    """Het hemd zit in de broek: waar het de taille raakt, wijkt de broek."""
    p = p.copy()
    lijf = boom("LV01_hemd", "LV01_romp")
    for i in np.unique(np.concatenate([G[s][:10].ravel() for s in KANTEN])):
        if i < 0 or p[i, 2] < 1.02:
            continue
        d = Vector((p[i, 0], p[i, 1] + 0.024, 0)).normalized()
        o = Vector((0, -0.024, min(max(p[i, 2], 1.0665), 1.12)))
        raak = lijf.ray_cast(o + d * 0.4, -d, 0.4)
        if raak[0] is None:
            continue
        r, nu = 0.4 - raak[3] + ruimte, math.hypot(p[i, 0], p[i, 1] + 0.024)
        if nu < r:
            p[i, 0], p[i, 1] = d.x * r, d.y * r - 0.024
    return p


def stofnet(b, punten, vlakken, kaart):
    """Buitenlaag (net 2 keer onderverdeeld) en binnenlaag (1 keer), met dikte, dichtgemaakt aan taille en zomen."""
    lagen = []
    for niveau in (2, 1):
        mesh = _net("T_stof", punten, vlakken)
        uv = mesh.uv_layers.new(name="patroon")
        uv.data.foreach_set("uv", np.asarray(kaart, np.float32).ravel())
        o = bpy.data.objects.new("T_stof", mesh)
        bpy.context.scene.collection.objects.link(o)
        mod = o.modifiers.new("fijn", "SUBSURF")
        mod.levels = mod.render_levels = niveau
        mod.uv_smooth = "NONE"
        klaar = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        nv = len(klaar.vertices)
        co = np.empty(nv * 3, np.float32)
        klaar.vertices.foreach_get("co", co)
        hoek = np.empty(len(klaar.loops), np.int32)
        klaar.loops.foreach_get("vertex_index", hoek)
        waar = np.empty(len(klaar.loops) * 2, np.float32)
        klaar.uv_layers["patroon"].data.foreach_get("uv", waar)
        waar = waar.reshape(-1, 2)
        cr = np.empty((nv, 2))
        cr[hoek] = waar
        f = hoek.reshape(-1, 4).astype(int)
        co = co.reshape(-1, 3).astype(float)
        n = normalen(co, f)
        s = np.where(cr[:, 0] >= 500, -1, 1)
        c, r = np.where(s < 0, cr[:, 0] - 1000, cr[:, 0]), cr[:, 1]
        d = np.empty(nv)
        for kant in KANTEN:
            d[s == kant] = b.reliëf(kant, c[s == kant], r[s == kant])
        if niveau == 1:
            d = np.minimum(d, 0.0) - STOF
        lagen.append((co + n * d[:, None], f, co))
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    (pb, fb, rb), (pi, fi, ri) = lagen

    def randen(f):
        e = np.concatenate([f[:, [k, (k + 1) % 4]] for k in range(4)])
        code = np.sort(e, 1) @ np.array([10 ** 7, 1])
        _, plek, aantal = np.unique(code, return_index=True, return_counts=True)
        volg = {}
        for a, z in e[plek[aantal == 1]]:
            volg[int(a)] = int(z)
        lussen = []
        while volg:
            a = next(iter(volg))
            lus = [a]
            while True:
                z = volg.pop(lus[-1])
                if z == lus[0]:
                    break
                lus.append(z)
            lussen.append(lus)
        return lussen

    k = len(pb)
    zijkant = []
    binnen = randen(fi)
    for lus in randen(fb):
        q = rb[lus]
        beste = min(binnen, key=lambda l: np.linalg.norm(ri[l].mean(0) - q.mean(0)))
        bijna = [int(np.argmin(((q - x) ** 2).sum(1))) for x in ri[beste]]
        m = len(lus)
        for a in range(len(beste)):
            i0, i1 = bijna[a], bijna[(a + 1) % len(beste)]
            stap = (i1 - i0) % m
            assert 0 < stap < 6, "taille of zoom sluit niet"
            keten = [lus[(i0 + t) % m] for t in range(stap + 1)]
            u, w = beste[a] + k, beste[(a + 1) % len(beste)] + k
            half = stap // 2
            for t in range(stap):
                zijkant.append([keten[t + 1], keten[t], u if t < half else w])
            zijkant.append([keten[half], u, w])
    return np.concatenate([pb, pi]), fb, fi[:, ::-1] + k, zijkant, len(pb), pb


# ---------------------------------------------------------------------------------------------------------------------
# Objecten

KLEUREN = {"broek": (0.085, 0.080, 0.078, 1), "leer": (0.105, 0.055, 0.032, 1), "messing": (0.42, 0.27, 0.10, 1),
           "staal": (0.30, 0.27, 0.24, 1)}


def materiaal(stof):
    naam = "LV01_K_" + stof
    mat = bpy.data.materials.get(naam) or bpy.data.materials.new(naam)
    mat.diffuse_color = KLEUREN[stof]
    mat.use_nodes = True
    knoop = mat.node_tree.nodes["Principled BSDF"]
    knoop.inputs["Base Color"].default_value = KLEUREN[stof]
    knoop.inputs["Roughness"].default_value = {"broek": 0.9, "leer": 0.6, "messing": 0.4, "staal": 0.45}[stof]
    knoop.inputs["Metallic"].default_value = 1.0 if stof in ("messing", "staal") else 0.0
    return mat


def maak(naam, punten, vlakken, stof, col, bot=None, scherp=None):
    mesh = _net(naam, punten, vlakken)
    if bot:  # losse starre delen: normalen naar buiten
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
    mesh.materials.append(materiaal(stof))
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if scherp:
        mesh.set_sharp_from_angle(angle=math.radians(scherp))
    o = bpy.data.objects.new(naam, mesh)
    col.objects.link(o)
    if bot:
        o["bone"] = bot
    return o


class Delen:
    """Verzamelt kleine starre vormen tot één net."""

    def __init__(self):
        self.p, self.f = [], []

    def rooster(self, q, dicht_u=False, dicht_v=False, doppen=False):
        H, B = q.shape[:2]
        k = len(self.p)
        self.p += [tuple(x) for x in q.reshape(-1, 3)]
        for a in range(H if dicht_v else H - 1):
            for c in range(B if dicht_u else B - 1):
                a1, c1 = (a + 1) % H, (c + 1) % B
                self.f.append([k + a * B + c, k + a * B + c1, k + a1 * B + c1, k + a1 * B + c])
        if doppen:
            self.f.append([k + c for c in range(B)][::-1])
            self.f.append([k + (H - 1) * B + c for c in range(B)])

    def draai(self, plek, as_, profiel, hoeken=32):
        """Draailichaam: profiel is een lijst (straal, hoogte), van onder naar boven."""
        plek, z = np.asarray(plek, float), np.asarray(as_, float) / np.linalg.norm(as_)
        x = np.cross(z, (0.0, 0.0, 1.0) if abs(z[2]) < 0.9 else (1.0, 0.0, 0.0))
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        h = np.linspace(0, 2 * np.pi, hoeken, endpoint=False)
        ring = np.cos(h)[:, None] * x + np.sin(h)[:, None] * y
        self.rooster(np.array([plek + ring * r + z * t for r, t in profiel]), dicht_u=True, doppen=True)

    def buis(self, pad, stralen, gesloten=False, hoeken=12, plat=1.0, omhoog=(0, -1, 0)):
        """Buis langs een pad; `plat` drukt ze samen in de richting `omhoog`."""
        pad = np.asarray(pad, float)
        t = np.roll(pad, -1, 0) - np.roll(pad, 1, 0) if gesloten else np.gradient(pad, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        u = np.asarray(omhoog, float)
        a = u - (t @ u)[:, None] * t
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        q = np.cross(t, a)
        h = np.linspace(0, 2 * np.pi, hoeken, endpoint=False)
        stralen = np.broadcast_to(stralen, len(pad))[:, None, None]
        self.rooster(pad[:, None] + stralen * (np.cos(h)[None, :, None] * a[:, None] * plat + np.sin(h)[None, :, None] * q[:, None]),
                     dicht_u=True, dicht_v=gesloten, doppen=not gesloten)


def klinknagel(delen, plek, normaal, straal):
    """Drukknoop of klinknagel: voetring, groef en bolle dop met een deuk in het midden."""
    s = straal
    delen.draai(plek, normaal, [(s * 0.5, -0.0012), (s, -0.0008), (s * 1.02, 0.0004), (s * 0.95, 0.0011), (s * 0.80, 0.0012),
                                (s * 0.76, 0.0009), (s * 0.72, 0.0015), (s * 0.60, 0.0021), (s * 0.38, 0.0025),
                                (s * 0.24, 0.0025), (s * 0.18, 0.0021), (s * 0.06, 0.0020)])


# ---------------------------------------------------------------------------------------------------------------------
# De riem

RIEM_Z, RIEM_HALF, RIEM_DIK = 1.0930, 0.0195, 0.0036
GESP_X = 0.028  # de gesp staat in alle beelden links van het midden


class Riem:
    """De riem als baan rond de taille: hoek h vanaf de gesp, tegen de klok in van boven gezien (eerst naar links)."""

    def __init__(self, bvh):
        self.mid = np.array([0.0, -0.024])
        self.n = 720
        h = np.linspace(0, 2 * np.pi, self.n, endpoint=False)
        self.h = h
        steun = []
        for dz in np.linspace(-1, 1, 7) * (RIEM_HALF - 0.001):
            rij = []
            for a in h:
                d = Vector((math.cos(a), math.sin(a), 0))
                o = Vector((self.mid[0], self.mid[1], self.midden(a) + dz))
                raak = bvh.ray_cast(o + d * 0.4, -d, 0.4)
                rij.append(0.4 - raak[3] if raak[0] is not None else 0.0)
            steun.append(rij)
        steun = np.array(steun)
        x = np.linspace(-1, 1, 7)
        steun = np.where(steun == 0, steun.max(0), steun)
        helling = np.clip(np.polyfit(x, steun, 1)[0], -0.006, 0.0)
        basis = (steun - x[:, None] * helling).max(0)

        def strak(v, breed):
            kern = np.exp(-0.5 * (np.arange(-4 * breed, 4 * breed + 1) / breed) ** 2)
            kern /= kern.sum()
            return np.convolve(np.r_[v[-4 * breed:], v, v[: 4 * breed]], kern, "valid")

        glad = basis
        for _ in range(12):  # leer spant over de bobbels: glad, maar nergens onder de stof
            glad = np.maximum(strak(glad, 7), basis)
        self.straal = strak(np.maximum(strak(glad, 5), basis), 2)
        self.straal += np.max(np.maximum(basis - self.straal, 0)) + 0.0012
        self.helling = strak(helling, 14)

    def midden(self, a):
        """Hoogte van het hart van de riem: vooraan iets lager, links een zakje, nergens waterpas."""
        return RIEM_Z + 0.0022 * np.sin(a) + 0.0014 * np.sin(2 * a + 0.7) + 0.0009 * np.sin(5 * a + 1.1)

    def plek(self, a, t, uit):
        """a: hoek, t: -1 (onderrand) tot 1 (bovenrand), uit: afstand boven de broek."""
        a, t, uit = np.broadcast_arrays(np.asarray(a, float), t, uit)
        p, q = self._ring(a - 0.004, t), self._ring(a + 0.004, t)
        n = np.stack([q[..., 1] - p[..., 1], p[..., 0] - q[..., 0], np.zeros(a.shape)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        return self._ring(a, t) + n * uit[..., None]

    def _ring(self, a, t):
        om = np.mod(a, 2 * np.pi)
        r = np.interp(om, self.h, self.straal, period=2 * np.pi) + t * np.interp(om, self.h, self.helling, period=2 * np.pi)
        return np.stack([self.mid[0] + r * np.cos(a), self.mid[1] + r * np.sin(a), self.midden(a) + t * RIEM_HALF], -1)

    def hoek(self, x, voor=True):
        """Hoek waar de riem op afstand x van het midden loopt."""
        a = np.linspace(-np.pi, 0, 4000) if voor else np.linspace(0, np.pi, 4000)
        p = self.plek(a, 0.0, 0.0)
        return float(a[np.argmin(np.abs(p[:, 0] - x))])


def bouw_riem(b, bvh_broek, col):
    riem = Riem(bvh_broek)
    a0 = riem.hoek(GESP_X)
    a_punt = riem.hoek(0.137)  # de punt steekt voorbij de lus naast de gesp
    a_fijn = np.linspace(a0, a0 + 2 * np.pi + (a_punt - a0), 6000)
    lang = np.r_[0, np.cumsum(np.linalg.norm(np.diff(riem.plek(a_fijn, 0, 0.002), axis=0), axis=1))]
    s_rond = float(np.interp(a0 + 2 * np.pi, a_fijn, lang))
    totaal = lang[-1]
    gaten = [s_rond + 0.026 * k for k in (-3, -2, -1, 0, 1, 2)]
    gaten += list(np.arange(0.17, s_rond - 0.10, 0.0262))
    fijn = np.concatenate([g + np.arange(-0.0055, 0.0056, 0.0006) for g in gaten])  # rond elk gat een fijner rooster
    s = as_met_rand(totaal, 0.0016)
    s = np.sort(np.r_[s[np.abs(s[:, None] - np.array(gaten)[None]).min(1) > 0.0058], fijn])
    a = np.interp(s, lang, a_fijn)
    v = as_met_rand(2 * RIEM_HALF, 0.0012) - RIEM_HALF
    v = np.sort(np.r_[v[np.abs(v) > 0.0052], np.arange(-0.0050, 0.0051, 0.0006)]) / RIEM_HALF
    over = RIEM_DIK + 0.0010
    laag = over * zacht(s_rond - 0.040, s_rond - 0.012, s) + 0.0045 * zacht(totaal - 0.030, totaal, s)
    S, V = np.meshgrid(s, v, indexing="ij")
    # de punt loopt spits toe, met afgeronde top; de gaten liggen op de hartlijn
    breedte = np.where(totaal - S < 0.022, np.clip((totaal - S) / 0.022, 0.0, 1) ** 0.55 * 0.9 + 0.1, 1.0)
    breedte = breedte * (1 + 0.010 * np.sin(S * 31) + 0.006 * np.sin(S * 83 + 2))
    e = np.minimum((1 - np.abs(V)) * RIEM_HALF * breedte, np.minimum(S, totaal - S))
    dik = RIEM_DIK * (0.40 + 0.60 * np.sqrt(np.clip(1 - (1 - np.clip(e / 0.0016, 0, 1)) ** 2, 0, 1)))
    slijt = 0.00022 * ruis(S * 60, V * 2.2, 5) + 0.00012 * ruis(S * 260, V * 7, 6)
    slijt = slijt - 0.00035 * np.exp(-((e - 0.0036) / 0.0007) ** 2)  # stiklijn langs de rand
    slijt = slijt + 0.0005 * np.exp(-((s_rond + 0.020 - S) / 0.004) ** 2)  # knik waar de gesp vroeger zat
    rng = np.random.default_rng(8)
    for g in gaten:
        gv, gs = rng.normal(0, 0.0006), g + rng.normal(0, 0.0007)
        d = np.hypot(S - gs, V * RIEM_HALF - gv) / (1 + 0.12 * rng.normal())
        slijt = slijt + 0.0004 * np.exp(-((d - 0.0036) / 0.0010) ** 2) - 0.0030 * zacht(0.0027, 0.0020, d)
    bol = -0.0006 * V ** 2
    p_uit = riem.plek(a[:, None], V * breedte, laag[:, None] + dik + slijt + bol)
    p_in = riem.plek(a[:, None], V * breedte, laag[:, None] + 0.45 * (RIEM_DIK - dik) * (e < 0.0016))
    d = Broek.__new__(Broek)
    d.punten, d.vlakken, d.tel = [], [], 0
    d.schil(p_uit, p_in)

    # lusjes van de broek over de riem: (hoek, laag van de riem daar)
    lussen = [(riem.hoek(0.089), 1), (riem.hoek(-0.052), 0), (0.10, 0), (math.pi - 0.02, 0),
              (riem.hoek(0.002, False), 0), (riem.hoek(0.118, False), 0), (riem.hoek(-0.124, False), 0)]
    for k, (h, dubbel) in enumerate(lussen):
        rng = np.random.default_rng(60 + k)
        r = float(np.interp(h % (2 * np.pi), riem.h, riem.straal))
        over_h = (0.0016 + RIEM_DIK + dubbel * (over + 0.0006))
        z_on = -1.75 + rng.uniform(-0.08, 0.05)
        t_as = np.r_[np.linspace(z_on, -1.30, 12), np.linspace(-1.25, 1.10, 46), np.linspace(1.12, 1.20, 6), np.full(5, 1.16),
                     np.linspace(1.05, 0.55, 8)]
        uit = np.r_[np.full(8, 0.0), np.linspace(0.0002, over_h * 0.55, 4), np.full(46, over_h), np.linspace(over_h * 0.98, over_h * 0.6, 6),
                    np.linspace(over_h * 0.45, -0.0002, 5), np.full(8, -0.0010)]
        for _ in range(3):
            uit[1:-1] = (uit[:-2] + 2 * uit[1:-1] + uit[2:]) / 4
        # onder de riem ligt de lus op de stof zelf
        u = as_met_rand(0.0135, 0.0011) - 0.00675
        hoek = h + (u[None] + 0.0011 * (rng.normal() * t_as[:, None])) / r
        T = np.repeat(t_as[:, None], len(u), 1)
        U = np.repeat(uit[:, None], len(u), 1)
        ew = np.minimum(0.00675 - np.abs(u)[None], np.minimum(np.arange(len(t_as)), np.arange(len(t_as))[::-1])[:, None] * 0.001)
        q0 = riem.plek(hoek, T, U)
        buiten_ = riem.plek(hoek, T, U + 0.03) - q0
        for i in range(12):  # de onderste zoom: op de broek zelf leggen
            for j in range(len(u)):
                ri = Vector(buiten_[i, j]).normalized()
                raak = bvh_broek.ray_cast(Vector(q0[i, j]) + ri * 0.03, -ri, 0.07)
                if raak[0] is not None:
                    w = min(1.0, (11 - i) / 4)
                    q0[i, j] = np.array(raak[0] - ri * 0.0002) * w + q0[i, j] * (1 - w)
        for ronde in range(8):
            q0[1:14] = (q0[:13] + 2 * q0[1:14] + q0[2:15]) / 4
            q0[:14, 1:-1] = (q0[:14, :-2] + 2 * q0[:14, 1:-1] + q0[:14, 2:]) / 4
        t = np.gradient(q0, axis=0)
        b_ = np.gradient(q0, axis=1)
        nn = np.cross(b_, t)
        nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
        dikte = rond_af(ew, 0.0021) - 0.0004 * np.exp(-((0.00675 - np.abs(u)[None] - 0.0024) / 0.0007) ** 2)
        b.schil(q0 + nn * dikte[..., None], q0)
        # trens onderaan
        i0, i1 = 3, 6
        grond = q0[i0:i1 + 1, 1:-1] + nn[i0:i1 + 1, 1:-1] * dikte[i0:i1 + 1, 1:-1, None]
        b.schil(grond + nn[i0:i1 + 1, 1:-1] * 0.0009, grond - nn[i0:i1 + 1, 1:-1] * 0.0005)

    leer = maak("LV01_K_riem", np.concatenate(d.punten), np.concatenate(d.vlakken), "leer", col, scherp=60)

    # gesp: rechthoekige messing beugel om de riem, met middenstijlen en een pin
    g = Delen()
    midden = riem.plek(a0, 0.0, 0.0)
    naar = np.array([math.cos(a0), math.sin(a0), 0.0])
    # de normaal van de riem ter plaatse, niet de richting vanuit het midden
    ra = riem.plek(a0 + 0.12, 0, 0) - riem.plek(a0 - 0.12, 0, 0)
    ra /= np.linalg.norm(ra)
    nor = np.cross(ra, (0, 0, 1.0))
    nor = nor if nor @ naar > 0 else -nor
    nor /= np.linalg.norm(nor)
    op = np.cross(nor, ra)
    op = op if op[2] > 0 else -op
    kantel = math.radians(2.2)
    ra, op = ra * math.cos(kantel) + op * math.sin(kantel), op * math.cos(kantel) - ra * math.sin(kantel)
    hoog0 = over + RIEM_DIK
    hx, hz, hr = 0.0162, 0.0240, 0.0055
    pad = []
    for hoek0, cx, cz in ((0, hx - hr, hz - hr), (90, -hx + hr, hz - hr), (180, -hx + hr, -hz + hr), (270, hx - hr, -hz + hr)):
        for q in np.radians(np.linspace(hoek0, hoek0 + 90, 7)):
            pad.append((cx + hr * math.cos(q), cz + hr * math.sin(q)))
    vol = []
    for k in range(len(pad)):
        p0, p1 = np.array(pad[k]), np.array(pad[(k + 1) % len(pad)])
        m = max(1, int(np.linalg.norm(p1 - p0) / 0.003))
        vol += [p0 + (p1 - p0) * j / m for j in range(m)]
    vol = np.array(vol)
    buiging = 0.35 * vol[:, 0] ** 2 / 0.13
    beugel = midden + nor * (hoog0 + 0.0030 - buiging[:, None]) + ra * vol[:, :1] + op * vol[:, 1:]
    dikte = 0.00255 * (1 + 0.05 * np.sin(np.arange(len(vol)) * 0.9))
    g.buis(beugel, dikte, gesloten=True, hoeken=14, plat=0.72, omhoog=nor)
    pin = np.linspace(-hx - 0.001, hx + 0.002, 26)
    boog = 0.0018 + 0.0024 * np.cos(pin / hx * 1.35) + 0.0024 * zacht(hx * 0.55, hx, np.abs(pin))
    g.buis(midden + nor * (hoog0 + boog)[:, None] + ra * pin[:, None] + op * (0.0006 + pin * 0.02)[:, None],
           np.linspace(0.0021, 0.0014, 26), hoeken=10, plat=0.8, omhoog=nor)
    oog = np.linspace(0, 2 * np.pi, 16, endpoint=False)  # de pin draait om de stijl
    g.buis(midden + nor * (hoog0 + 0.0032 + 0.0030 * np.sin(oog))[:, None] + ra * (-hx + 0.0032 * np.cos(oog))[:, None],
           0.0012, gesloten=True, hoeken=8, omhoog=op)
    gesp = maak("LV01_K_riem_gesp", g.p, g.f, "messing", col, bot="pelvis", scherp=50)
    p = riem.plek(a_punt, 0.0, 0.0)
    return riem, leer, gesp, p


def gereedschap(b, s, plek, col):
    """Een plat insteekzakje achter de rechtse dijzak met twee steeksleutels en een schroevendraaier."""
    breed, boven, onder = 0.088, -0.030, 0.030
    x0 = -0.010
    y = as_met_rand(onder - boven, 0.0022) + boven
    x = as_met_rand(breed, 0.0014) - breed / 2
    X, Y = np.meshgrid(x, y)
    e = np.minimum(breed / 2 - np.abs(X), 1.0)
    bol = np.sqrt(np.clip(1 - (1 - np.clip(e / 0.014, 0, 1)) ** 2, 0, 1))
    gat = 0.0008 + 0.0085 * bol * zacht(0.030, -0.030, Y) ** 0.5 + 0.0012 * np.sin(X * 95) * bol
    zoom = 0.0007 * zacht(0.0085, 0.0075, Y - boven) - 0.0005 * np.exp(-((Y - boven - 0.0088) / 0.0008) ** 2)
    C, R_ = plek(X + x0, Y + 0.004 * X / breed)
    b.leg(s, C, R_, gat + rond_af(np.minimum(e, Y - boven), 0.0022) + zoom, np.where(e < 0.0008, -0.0008, gat), plat=0.8)
    staal = Delen()
    bot = "thigh_r"

    def kader(xm):
        c, r = plek(np.array([xm, xm]), np.array([0.02, -0.02]))
        p, n, _, _ = b.vlak(s, c, r)
        op = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0])
        nn = n.mean(0) - op * (n.mean(0) @ op)
        nn /= np.linalg.norm(nn)
        return p.mean(0), op, nn, np.cross(op, nn)

    def plaat(xm, uit, scheef, omtrek, dik):
        """Vlak stuk gereedschap: omtrek (x, y) in meter, y langs de steel omhoog, met afgeschuinde kanten."""
        o, op, nn, zij = kader(xm)
        ch, sh = math.cos(scheef), math.sin(scheef)
        ring = np.array(omtrek)
        mid = ring.mean(0)
        t = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        naar_in = np.stack([-t[:, 1], t[:, 0]], 1) * 0.0006
        if np.sum(ring[:, 0] * np.roll(ring[:, 1], -1) - np.roll(ring[:, 0], -1) * ring[:, 1]) < 0:
            naar_in = -naar_in
        lagen = []
        for krimp, h in ((1, -dik / 2), (0, -dik / 2 + 0.0006), (0, dik / 2 - 0.0006), (1, dik / 2)):
            q = ring + naar_in * krimp
            x_, y_ = q[:, 0] * ch - q[:, 1] * sh, q[:, 0] * sh + q[:, 1] * ch
            lagen.append(o + nn * (uit + h) + zij * x_[:, None] + op * y_[:, None])
        k = len(staal.p)
        staal.rooster(np.array(lagen), dicht_u=True)
        for laag, om in ((0, True), (3, False)):  # de bek is hol: de kop zelf in driehoeken verdelen
            q = ring + naar_in
            for d in tessellate_polygon([[Vector((x_, y_, 0)) for x_, y_ in q]]):
                d = [k + laag * len(ring) + i for i in d]
                staal.f.append(d[::-1] if om else d)

    def steeksleutel(lengte, kop, steel, bek):
        """Omtrek van een open steeksleutel, bek bovenaan 15 graden gedraaid."""
        y1 = lengte
        r = kop
        punten = [(-steel / 2, -0.052), (steel / 2, -0.052)]
        cirkel = []
        for a in np.radians(np.linspace(-68, 50, 16)):
            cirkel.append((r * math.cos(a), y1 + r * math.sin(a)))
        cirkel += [(bek / 2, y1 + r * 0.72), (bek / 2, y1 - r * 0.02), (bek * 0.25, y1 - r * 0.22),
                   (-bek * 0.25, y1 - r * 0.22), (-bek / 2, y1 - r * 0.02), (-bek / 2, y1 + r * 0.72)]
        for a in np.radians(np.linspace(130, 226, 14)):
            cirkel.append((r * math.cos(a), y1 + r * math.sin(a)))
        k, sk = math.cos(math.radians(13)), math.sin(math.radians(13))
        cirkel = [(x * k - (y - y1) * sk, y1 + x * sk + (y - y1) * k) for x, y in cirkel]
        n = 14
        rechts = [(steel / 2 * (1 - 0.12 * math.sin(math.pi * j / n)), -0.052 + (y1 - r * 0.95 + 0.052) * j / n) for j in range(1, n)]
        links = [(-x, y) for x, y in rechts[::-1]]
        return punten[1:] + rechts + cirkel + links + punten[:1]

    plaat(x0 - 0.022, 0.0058, 0.07, steeksleutel(0.074, 0.0125, 0.0100, 0.0118), 0.0046)
    plaat(x0 + 0.006, 0.0058, -0.10, steeksleutel(0.060, 0.0098, 0.0082, 0.0090), 0.0040)
    sleutels = maak("LV01_K_broek_sleutels", staal.p, staal.f, "staal", col, bot=bot, scherp=35)
    hout = Delen()
    o, op, nn, zij = kader(x0 + 0.029)
    op2 = op * math.cos(0.05) + zij * math.sin(0.05)
    hout.draai(o + nn * 0.0062 - op2 * 0.040, op2, [(0.0020, 0), (0.0024, 0.045), (0.0030, 0.058), (0.0050, 0.060), (0.0054, 0.066),
                                                    (0.0050, 0.072), (0.0058, 0.080), (0.0060, 0.090), (0.0052, 0.097), (0.0030, 0.1005)], 16)
    draaier = maak("LV01_K_broek_schroevendraaier", hout.p, hout.f, "messing", col, bot=bot, scherp=40)
    return sleutels, draaier


# ---------------------------------------------------------------------------------------------------------------------
# Alles samen

def bouw(simulatie=None):
    klok = time.time()
    scene = bpy.context.scene
    oud = bpy.data.collections.get(COLLECTIE)
    if oud:
        for o in list(oud.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(oud)
    col = bpy.data.collections.new(COLLECTIE)
    scene.collection.children.link(col)
    doel = dict(ruw.GEWRICHTEN_REFERENTIE)
    doel.update(ruw.gewrichten_uit_armature())
    pas = ruw.Pasvorm(doel)
    begin, rust, G, vlakken, kaart = beginvorm(pas.been)
    lichaam = mager_lichaam(begin, vlakken)
    if simulatie is None:
        simulatie = simuleer(begin, rust, G, vlakken, botsvormen(lichaam, begin, G))
    p = vrij_van_hemd(trekplooien(simulatie, G, vlakken), G)
    # Boven de knie zakt geen trekplooi dieper dan 5,5 mm onder de gladde vorm: het lichaam ligt daar 12 mm onder.
    vorm = BVHTree.FromPolygons([Vector(x) for x in begin], vlakken)
    for i in np.flatnonzero((p[:, 2] < 1.05) & (p[:, 2] > 0.66)):
        q, n, _, d = vorm.find_nearest(Vector(p[i]))
        if (q - Vector(p[i])).dot(n) > 0.0055:
            p[i] = q - n * 0.0055
    doek = Doek(p, G)
    rij_naad = {s: doek.zoek(s, z=0.644 if s == 1 else 0.638, c=M / 4)[1] for s in KANTEN}

    def naad_r(s, c):
        return rij_naad[s] + 0.8 * np.sin(np.pi * np.clip(np.asarray(c, float) - M / 2, 0, M / 2) / (M / 2)) + 0.12 * np.sin(np.asarray(c) * 0.21 + s)

    b = Broek(doek, naad_r)
    punten, fb, fi, zijkant, n_buiten, buiten = stofnet(b, p, vlakken, kaart)

    laatste = doek.rijen - 1
    for s in KANTEN:
        kant = "l" if s == 1 else "r"
        lijn = lambda c0, r0, c1, r1: (lambda t: (c0 + (c1 - c0) * t, r0 + (r1 - r0) * t))
        naadband(b, s, lijn(M / 2, 0.3, M / 2, laatste - 0.1), 0.0100)
        naadband(b, s, lijn(M + K / 2, RT + 0.6, M + K / 2, laatste - 0.1), 0.0090)
        naadband(b, s, lambda t, s=s: (M + K / 2 - 0.4 + (N + 0.8) * t, naad_r(s, np.mod(M + K / 2 - 0.4 + (N + 0.8) * t, N))
                                       * np.where(np.mod(M + K / 2 - 0.4 + (N + 0.8) * t, N) <= M, 1, 0)
                                       + rij_naad[s] * np.where(np.mod(M + K / 2 - 0.4 + (N + 0.8) * t, N) > M, 1, 0)), 0.0085)
        naadband(b, s, lambda t: (M + K / 2 - 0.5 + (N + 1.0) * t, np.full_like(t, laatste - 0.85)), 0.011, dik=0.0022)
        # tailleband
        naadband(b, s, lambda t: (-0.3 + (M + 0.6) * t, np.full_like(t, 2.25)), 0.036, dik=0.0014)
        # steekzak: omgezoomde opening die een beetje gaapt
        c0, r1 = STEEK[s]
        h = np.linspace(0, np.pi / 2, 200)

        def boog(t, c0=c0, r1=r1, f=1.035):
            a = np.pi / 2 * t
            x, y = np.cos(a) ** (2 / 2.3), np.sin(a) ** (2 / 2.3)
            return M / 2 - (M / 2 - c0) * f * np.clip(x, 0, 1), 3.0 + (r1 - 3.0) * f * np.clip(y, 0, 1)
        naadband(b, s, lambda t: boog(0.03 + 0.95 * t), 0.0100, dik=0.0021, stap=0.003)
        for t in (0.17, 0.955):
            c, r = boog(np.array([t]), f=1.05)
            q, n, _, _ = doek(s, c, r)
            b.klinken.append((q[0] + n[0] * 0.0019, n[0], 0.0046, "pelvis"))
        # achterzak
        z_top = 1.049 if s == 1 else 1.046
        ca, ra = doek.zoek(s, x=0.093 if s == 1 else 0.091, z=z_top, achter=True)
        deel = zak(b, s, ca, ra, 0.106, 0.128 if s == 1 else 0.131, 0.0030, hoek=-2.0 * s, schuin=0.020, plooi=False, zaad=3 + s)
        klep(b, s, deel, 0.112, 0.034, punt=0.011, schuin=0.006, lucht=0.0022, zaad=5 + s, knopen=(-0.043, 0.043), bot="pelvis")
        # dijzak op de zijnaad
        z_top = 0.866 if s == 1 else 0.853
        cd, rd = M / 2 - 1.4, doek.zoek(s, z=z_top, c=M / 2 - 1.4)[1]
        diep = 0.0135 if s == 1 else 0.0155
        deel = zak(b, s, cd, rd, 0.152, 0.186, diep, hoek=1.2 if s == 1 else -2.4, zaad=11 + s)
        klep(b, s, deel, 0.170, 0.066, schuin=0.013, zaad=21 + s, knopen=(-0.056, 0.056) if s == 1 else (-0.055, 0.059),
             bot="thigh_" + kant, scheef=0.004 * s, tops=0.0 if s == 1 else 0.012)
        if s == -1:
            gereedschap(b, s, deel[0], col)
    # middennaden, gulp en knoop
    for c, achter in ((0, False), (M, True)):
        naadband(b, 1, lambda t, c=c: (np.full_like(t, c), 0.3 + (RT - 0.9) * t), 0.0085 if achter else 0.0070)
    r_eind = doek.zoek(1, z=0.948, c=2)[1]
    t = as_met_rand(1.0, 0.008, 0.002)
    u = as_met_rand(1.0, 0.026, 0.012)
    T, U = np.meshgrid(t, u, indexing="ij")
    sc, sr = b.stap(1, 3, 10)
    rr = 3.4 + (r_eind - 3.4) * T
    knik = 0.72
    cc = 0.040 / sc * np.where(T < knik, 1.0, np.sqrt(np.clip(1 - ((T - knik) / (1 - knik)) ** 2, 0.004, 1)))
    e = np.minimum(np.minimum(U, 1 - U) * cc * sc, np.minimum(T, 1 - T) * (r_eind - 3.4) * sr)
    hoog = rond_af(e, 0.0015) - 0.0005 * np.exp(-((e - 0.0062) / 0.0009) ** 2) + 0.0005 * ruis(T * 9, U * 2.5, 77) * zacht(0.0, 0.01, e)
    b.leg(1, 0.52 + U * (cc - 0.52), rr, hoog)
    c_k, r_k = doek.zoek(1, z=1.0565, c=0.9)
    q, n, _, _ = doek(1, np.array([1.75]), np.array([r_k]))
    b.klinken.append((q[0] + n[0] * 0.0016, n[0], 0.0085, "pelvis"))

    # voorlopig net van de broek, als ondergrond voor de riem
    f_buiten = fb
    los_p, los_f = np.concatenate(b.punten), np.concatenate(b.vlakken)
    onderlaag = BVHTree.FromPolygons([Vector(x) for x in np.concatenate([buiten, los_p])],
                                     [list(map(int, f)) for f in f_buiten] + [[int(i) + len(buiten) for i in f] for f in los_f])
    riem, leer, gesp, _ = bouw_riem(b, onderlaag, col)
    los_p, los_f = np.concatenate(b.punten), np.concatenate(b.vlakken)
    k = len(punten)
    alle = [list(map(int, f)) for f in fb] + [list(map(int, f)) for f in fi] + zijkant + [[int(i) + k for i in f] for f in los_f]
    broek = maak("LV01_K_broek", np.concatenate([punten, los_p]), alle, "broek", col, scherp=70)

    per_bot = {}
    for plek, normaal, straal, bot in b.klinken:
        klinknagel(per_bot.setdefault(bot, Delen()), plek, normaal, straal)
    for bot, d in per_bot.items():
        maak("LV01_K_broek_knopen_" + bot, d.p, d.f, "messing", col, bot=bot, scherp=40)
    print("gebouwd in %.0f s" % (time.time() - klok), flush=True)
    return {"lichaam": lichaam, "n_buiten": n_buiten, "stof": (punten, fb, fi, zijkant), "sim": simulatie}


# ---------------------------------------------------------------------------------------------------------------------
# Meten

def _boom_van(o):
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])


def meet(info):
    """Driehoeken, open randen, losse punten en de afstanden tot lichaam, laars, hemd en batterij."""
    uit = {}
    for o in bpy.data.collections[COLLECTIE].objects:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        uit[o.name] = {"driehoeken": sum(len(f.verts) - 2 for f in bm.faces),
                       "open randen": sum(1 for e in bm.edges if len(e.link_faces) != 2),
                       "losse punten": sum(1 for v in bm.verts if not v.link_faces), "bone": o.get("bone")}
        bm.free()
    punten, _, fi, _ = info["stof"]
    binnen = punten[info["n_buiten"]:]

    def kleinst(boom_, wie, teken=False):
        beste = (9.0, None)
        for p in wie:
            q, n, _, d = boom_.find_nearest(Vector(p))
            if q is None:
                continue
            if teken and (Vector(p) - q).dot(n) < 0:
                d = -d
            if d < beste[0]:
                beste = (d, [round(float(x), 3) for x in p])
        return round(beste[0] * 1000, 2), beste[1]

    lv, lf, diepst = info["lichaam"]
    uit["Manny stak buiten de ruwe broek (mm)"] = round(diepst * 1000, 1)
    been = binnen[binnen[:, 2] < 1.05]
    binnenlaag = BVHTree.FromPolygons([Vector(p) for p in punten], [list(map(int, f)) for f in fi])
    lijf = BVHTree.FromPolygons([Vector(p) for p in lv], lf)
    paren = lijf.overlap(binnenlaag)
    uit["vermagerd lichaam door de broek (paren)"] = [len(paren)] + [
        np.round(np.mean([lv[i] for i in lf[a]], 0), 3).tolist() for a, _ in paren[:: max(1, len(paren) // 6)]]
    uit["binnenkant tot vermagerd lichaam (mm)"] = kleinst(BVHTree.FromPolygons([Vector(p) for p in lv], lf), been[been[:, 2] > 0.285])
    vrij = been[(been[:, 2] > 0.285) & ~((np.abs(been[:, 0]) < 0.04) & (been[:, 2] > 0.80) & (been[:, 2] < 0.93))]
    uit["idem, zonder het kruis (mm)"] = kleinst(BVHTree.FromPolygons([Vector(p) for p in lv], lf), vrij)
    manny = _boom_van(bpy.data.objects["SKM_Manny_Simple"])
    uit["binnenkant in Manny zelf (mm)"] = kleinst(manny, been[been[:, 2] > 0.285], teken=True)
    for naam, wie in (("LV01_laars_l", binnen[(binnen[:, 2] < 0.32) & (binnen[:, 0] > 0)]),
                      ("LV01_laars_r", binnen[(binnen[:, 2] < 0.32) & (binnen[:, 0] < 0)]),
                      ("LV01_hemd", binnen[binnen[:, 2] > 1.06]), ("LV01_romp", binnen[binnen[:, 2] > 1.03])):
        uit["binnenkant tot %s (mm)" % naam] = kleinst(_boom_van(bpy.data.objects[naam]), wie)
    stof = _boom_van(bpy.data.objects["LV01_K_broek"])
    r = bpy.data.objects["LV01_K_riem"]
    riem = _boom_van(r)
    uit["riem door broek (paren)"] = len(riem.overlap(stof))
    uit["riem tot broek (mm)"] = kleinst(stof, [v.co for v in r.data.vertices], teken=False)
    uit["gesp door riem (paren)"] = len(_boom_van(bpy.data.objects["LV01_K_riem_gesp"]).overlap(riem))
    bat = _boom_van(bpy.data.objects["LV01_batterij"])
    uit["batterij door broek / riem (paren)"] = [len(bat.overlap(stof)), len(bat.overlap(riem))]
    for naam in ("LV01_laars_l", "LV01_laars_r", "LV01_hemd", "LV01_romp"):
        uit["snijdt %s (paren)" % naam] = len(_boom_van(bpy.data.objects[naam]).overlap(stof))
    return uit


def hoofd(basis, uit):
    bpy.ops.wm.open_mainfile(filepath=basis)
    bewaard = os.environ.get("BROEK_SIM")  # alleen om sneller te proberen: een bewaarde simulatie hergebruiken
    sim = np.load(bewaard) if bewaard and os.path.isfile(bewaard) else None
    info = bouw(sim)
    if bewaard and sim is None:
        np.save(bewaard, info["sim"])
    cijfers = meet(info)
    print(json.dumps(cijfers, indent=1, ensure_ascii=False))
    os.makedirs(os.path.dirname(uit), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=uit, compress=True)


if __name__ == "__main__":
    hoofd(*sys.argv[1:3])
