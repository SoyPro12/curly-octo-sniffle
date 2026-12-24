"""Bouwt de twee veterlaarzen van LV 01 in hoge resolutie (collectie `LV01_K_laarzen`).

    LV01_ENGINE=CYCLES python laarzen.py <map met basis.blend> [--beelden]

Bewaart `uit/laarzen.blend` naast de basisscène en, met `--beelden`, de panelen en de close-ups in `uit/laarzen/`.
Het script is herhaalbaar: het opent telkens de basisscène en alle ruis heeft een vaste sleutel.

Maten, gemeten in `ref/zonder-schort` (cm; y is negatief naar de neus, x vanaf het midden van het lichaam):
- zool: y -19,5 tot +7,5; voorvoet x 10,0 tot 22,6; hak x 9,0 tot 19,6; bovenkant van de zool z 4,9 (hak), 2,7 (bal),
  4,4 (neus); hak van y 0,6 tot 7,5; holte tussen y -4,3 en 0,6; de neus wipt 1,6 cm op; noppen om de 1,8 tot 2,2 cm
- neuskap: top z 8,0, naad van y -11,7 (boven) tot -9,4 (onder); hielstuk: top z 11,6, komt aan de zool op y 0,7
- kwartier over het voorblad: hoek op y -7,5 z 6,2; naad van de oogjesstrook van y -0,8 (boven) tot -6,1 (onder)
- oogjes op z 8,8 / 10,0 / 11,3 / 13,0 / 14,9, haken op z 16,6 / 18,5 / 24,8; opening 3,8 cm breed rond x 15,7
- riempje z 20,7 tot 23,3; gesp 3,6 x 3,5 cm aan de buitenkant op y 0,8; D-ring aan de binnenkant
- strook op de achternaad 2,6 cm breed, het riempje loopt eronderdoor; bovenrand z 27 tot 28 (onder de broekspijp)

Opbouw: alles wordt gemaakt als linkerlaars (+x is de buitenkant); de rechter krijgt eigen plooien, veters, stand en
slijtage en wordt daarna gespiegeld. Het bovenleer is een buis van ringen die rond de enkel draait en op de neus
sluit, zodat er lussen rond de enkel en de bal van de voet liggen.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))

COLLECTIE = "LV01_K_laarzen"
DIKTE = 0.0026  # leer van schacht en kwartier
VETER = 0.00165  # straal van de veter
KLEUR = {
    "leer": ((0.115, 0.066, 0.040), 0.62, 0.0), "leer_rand": ((0.150, 0.088, 0.052), 0.60, 0.0),
    "zool": ((0.085, 0.058, 0.040), 0.80, 0.0), "metaal": ((0.42, 0.28, 0.13), 0.42, 1.0),
    "veter": ((0.135, 0.082, 0.050), 0.75, 0.0),
}

# z: (midden x, halve breedte, voorkant y, achterkant y) van de schacht
SCHACHT = np.array([
    (0.020, 0.1440, 0.0440, -0.045, 0.0640), (0.040, 0.1440, 0.0465, -0.050, 0.0675),
    (0.060, 0.1440, 0.0475, -0.052, 0.0685), (0.090, 0.1445, 0.0472, -0.058, 0.0665),
    (0.120, 0.1458, 0.0470, -0.058, 0.0610), (0.148, 0.1460, 0.0472, -0.053, 0.0575),
    (0.170, 0.1458, 0.0466, -0.050, 0.0590), (0.205, 0.1445, 0.0462, -0.049, 0.0598),
    (0.235, 0.1450, 0.0490, -0.0495, 0.0630), (0.268, 0.1455, 0.0510, -0.0505, 0.0665),
    (0.290, 0.1455, 0.0520, -0.0508, 0.0690)])
# y: (midden x, halve breedte, bovenkant z) van de voet
VOET = np.array([
    (-0.1845, 0.1630, 0.0000, 0.0470), (-0.1810, 0.1630, 0.0225, 0.0575), (-0.1750, 0.1630, 0.0345, 0.0655),
    (-0.1650, 0.1630, 0.0455, 0.0730), (-0.1500, 0.1630, 0.0535, 0.0785), (-0.1350, 0.1630, 0.0565, 0.0795),
    (-0.1190, 0.1625, 0.0568, 0.0800), (-0.0980, 0.1605, 0.0545, 0.0890), (-0.0840, 0.1580, 0.0515, 0.1025),
    (-0.0680, 0.1555, 0.0485, 0.1205), (-0.0560, 0.1540, 0.0470, 0.1360), (-0.0300, 0.1500, 0.0460, 0.1420),
    (0.0000, 0.1455, 0.0455, 0.1300), (0.0400, 0.1440, 0.0440, 0.1100), (0.0800, 0.1440, 0.0440, 0.0900)])
# y: bovenkant van de zool
ZOOL_BOVEN = np.array([(-0.196, 0.0440), (-0.165, 0.0350), (-0.130, 0.0285), (-0.092, 0.0265), (-0.060, 0.0290),
                       (-0.030, 0.0360), (0.000, 0.0445), (0.030, 0.0480), (0.080, 0.0490)])
ZOOL_OMTREK = np.array([
    (.144, .0755), (.172, .070), (.190, .054), (.196, .030), (.196, .0), (.199, -.03), (.208, -.06), (.219, -.09),
    (.2255, -.12), (.222, -.15), (.208, -.176), (.187, -.191), (.163, -.1955), (.138, -.191), (.116, -.176),
    (.104, -.152), (.0995, -.12), (.100, -.09), (.102, -.06), (.101, -.03), (.0935, 0), (.0893, .03), (.0935, .054),
    (.114, .070)])
RIEM_Z = (0.2075, 0.2330)
OOG_Z = (0.0905, 0.1005, 0.1135, 0.130, 0.149)
HAAK_Z = (0.1665, 0.1865, 0.247)

# Naden in zijaanzicht (y, z). Links van de looprichting ligt het hoge leer.
N_KAP = [(-.1165, .110), (-.1165, .082), (-.1120, .066), (-.1030, .046), (-.0920, .015)]
N_HIEL = [(.004, .015), (.0075, .045), (.0125, .071), (.0260, .0945), (.0440, .1105), (.0620, .1165), (.0900, .1180)]
N_KWARTIER = [(-.004, .012), (-.010, .046), (-.022, .0580), (-.040, .0645), (-.060, .0640), (-.0745, .0615),
              (-.0790, .0700), (-.0900, .0830), (-.1070, .1040)]
N_STROOK = [(-.0600, .050), (-.0605, .066), (-.0495, .088), (-.0310, .1130), (-.0170, .1480), (-.0110, .187),
            (-.0080, .230), (-.0075, .300)]

# Per laars wat verschilt. Plooi: (diepte mm, halve breedte mm, [(hoek in graden, z in cm), ...]); 0 = voor, 90 = buiten.
LAARZEN = {
    "l": dict(
        sleutel=11, kant=1, draai=0.0, riem_helling=0.0012, riem_schuin=0.0010, rand_zak=(140, 0.004),
        plooien=[(5.2, 6.5, [(62, 12.7), (95, 13.3), (135, 14.4), (180, 14.7), (225, 14.0), (262, 13.4)]),
                 (3.6, 6.0, [(75, 16.4), (110, 15.9), (150, 16.9), (190, 17.4)]),
                 (3.2, 5.0, [(98, 12.4), (130, 12.7), (160, 13.0)]),
                 (4.0, 6.0, [(-40, 15.8), (-70, 15.2), (-105, 16.2), (-140, 16.9)]),
                 (3.0, 5.0, [(-55, 12.0), (-85, 12.0), (-120, 12.8)]),
                 (2.0, 5.5, [(60, 19.0), (100, 18.4), (140, 19.1)]),
                 (2.2, 6.0, [(-60, 18.8), (-100, 19.3), (-150, 18.6)]),
                 (1.8, 4.0, [(48, 10.6), (75, 11.3), (96, 11.2)])],
        loop=[(1.7, 2.4, [(-.104, .10), (-.100, .075), (-.086, .045)], 1.0),
              (2.1, 2.8, [(-.094, .11), (-.0915, .083), (-.079, .056), (-.070, .03)], 0.0),
              (1.2, 1.9, [(-.110, .10), (-.106, .073), (-.096, .050)], -1.0),
              (1.4, 2.2, [(-.087, .11), (-.083, .083), (-.066, .053)], 1.0),
              (1.0, 1.8, [(-.099, .10), (-.093, .070), (-.074, .046)], -1.0)],
        opening=[(.172, .0065, .0050), (.147, .006, -.0022), (.196, .009, -.0015)],
        strik=dict(z=.2455, s=.001, lussen=[(1, .043, .036), (-1, .034, .030)], einden=[(1, .070, .010), (-1, .052, .016)]),
        hakslijt=(1.0, .0035), los=.0012),
    "r": dict(
        sleutel=47, kant=-1, draai=1.6, riem_helling=-0.0016, riem_schuin=-0.0022, rand_zak=(-120, 0.006),
        plooien=[(4.4, 6.0, [(55, 13.8), (90, 14.5), (130, 13.6), (170, 13.6), (205, 14.6)]),
                 (4.6, 7.0, [(70, 17.3), (105, 16.7), (145, 15.8), (185, 16.4), (220, 17.2), (250, 17.0)]),
                 (3.0, 4.6, [(85, 12.2), (115, 12.4), (150, 12.5)]),
                 (4.6, 6.0, [(-45, 14.2), (-80, 13.7), (-120, 14.6), (-150, 15.2)]),
                 (2.4, 5.0, [(-60, 11.6), (-95, 12.2), (-125, 12.4)]),
                 (2.6, 6.0, [(48, 19.6), (85, 19.9), (125, 18.9)]),
                 (1.6, 5.0, [(-50, 17.6), (-85, 18.6), (-120, 18.9)]),
                 (2.0, 4.0, [(45, 11.3), (70, 11.9), (92, 13.0)])],
        loop=[(2.3, 2.9, [(-.099, .10), (-.0955, .078), (-.085, .048), (-.077, .03)], 0.0),
              (1.5, 2.1, [(-.107, .10), (-.105, .074), (-.091, .046)], -1.0),
              (1.6, 2.4, [(-.090, .11), (-.085, .083), (-.070, .056)], -1.0),
              (1.2, 1.9, [(-.103, .10), (-.098, .070), (-.090, .047)], 1.0),
              (1.1, 1.8, [(-.086, .11), (-.079, .080), (-.060, .054)], 1.0)],
        opening=[(.164, .0070, .0042), (.182, .006, -.0026), (.128, .006, .0016)],
        strik=dict(z=.2430, s=-.002, lussen=[(1, .058, .040), (-1, .027, .024)], einden=[(1, .100, .024), (-1, .040, .008)]),
        hakslijt=(1.0, .0050), los=.0022),
}


# ---------------------------------------------------------------------------------------------------------------------
# Rekengereedschap

def stap(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def kruis(a, b):
    return a[0] * b[1] - a[1] * b[0]


def bult(x, breedte):
    return np.exp(-((x / breedte) ** 2))


def vloei(x, xs, ys):
    """Monotone kubische interpolatie (Fritsch-Carlson); buiten het bereik blijft de randwaarde."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h, d = np.diff(xs), np.diff(ys) / np.diff(xs)
    m = np.zeros(len(xs))
    zelfde = d[1:] * d[:-1] > 0
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        m[1:-1] = np.where(zelfde, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0.0)
    m[0], m[-1] = d[0], d[-1]
    x = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    t = (x - xs[i]) / h[i]
    return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
            + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])


def kromme(punten, n, dicht=False):
    """Catmull-Rom door de punten, op gelijke afstand herverdeeld in n punten."""
    p = np.asarray(punten, float)
    q = np.vstack([p[-1:], p, p[:2]]) if dicht else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, 24, endpoint=False)[:, None]
    stuk = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
            for a, b, c, d in zip(q[:-3], q[1:-2], q[2:-1], q[3:])]
    return herverdeel(np.vstack(stuk + [p[:1] if dicht else p[-1:]]), n + 1 if dicht else n)[:n]


def herverdeel(lijn, n):
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lijn, axis=0), axis=1))]
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, lijn[:, k]) for k in range(lijn.shape[1])], axis=1)


def ruis(p, schaal, sleutel):
    """Gradiëntruis in 3D, ongeveer -1 tot 1; `schaal` is de afstand tussen twee roosterpunten in meter."""
    q = p / schaal + np.array([17.3, 5.1, 31.7]) + sleutel * 0.731
    i = np.floor(q).astype(np.int64)
    f = q - i
    w = f * f * f * (f * (f * 6 - 15) + 10)
    uit = np.zeros(p.shape[:-1])
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                a, b, c = i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz
                h = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791) ^ (sleutel * 2654435)
                h = ((h ^ (h >> 13)) * 1274126177) & 0x7FFFFFFF
                g = np.stack([(h & 1023) / 511.5 - 1, ((h >> 10) & 1023) / 511.5 - 1, ((h >> 20) & 1023) / 511.5 - 1], -1)
                weeg = (np.where(dx, w[..., 0], 1 - w[..., 0]) * np.where(dy, w[..., 1], 1 - w[..., 1])
                        * np.where(dz, w[..., 2], 1 - w[..., 2]))
                uit += weeg * (g * (f - np.array([dx, dy, dz]))).sum(-1)
    return uit * 1.3


def lijnafstand(px, py, lijn):
    """Afstand met teken tot een lijn in 2D (links van de looprichting positief) en de plaats langs de lijn (0-1)."""
    vorm = px.shape
    px, py = px.ravel(), py.ravel()
    best, teken, plek = np.full(px.size, 1e9), np.ones(px.size), np.zeros(px.size)
    n = len(lijn) - 1
    for k in range(n):
        (ax, ay), (bx, by) = lijn[k], lijn[k + 1]
        ex, ey = bx - ax, by - ay
        ruw = ((px - ax) * ex + (py - ay) * ey) / (ex * ex + ey * ey)
        t = np.clip(ruw, 0, 1)
        d = np.hypot(px - ax - t * ex, py - ay - t * ey)
        beter = d < best
        best = np.where(beter, d, best)
        teken = np.where(beter, np.sign(ex * (py - ay) - ey * (px - ax)), teken)
        plek = np.where(beter, (k + t) / n, plek)
    return (best * teken).reshape(vorm), plek.reshape(vorm)


def rooster_normaal(P):
    du = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    dv = np.gradient(P, axis=0)
    N = np.cross(dv, du)
    return N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)


def eenheid(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---------------------------------------------------------------------------------------------------------------------
# Meshgereedschap

class Net:
    def __init__(self):
        self.p, self.f, self.n = [], [], 0

    def punten(self, P):
        P = np.asarray(P, float).reshape(-1, 3)
        self.p.append(P)
        self.n += len(P)
        return np.arange(self.n - len(P), self.n)

    def rooster(self, ids, rond=False, om=False):
        a = np.asarray(ids)
        b = np.roll(a, -1, 1) if rond else a[:, 1:]
        a = a if rond else a[:, :-1]
        q = np.stack([a[:-1], b[:-1], b[1:], a[1:]], -1).reshape(-1, 4)
        self.f += (q[:, ::-1] if om else q).tolist()

    def waaier(self, ring, punt, om=False):
        c = int(self.punten([punt])[0])
        r = list(map(int, ring))
        for a, b in zip(r, r[1:] + r[:1]):
            self.f.append([b, a, c] if om else [a, b, c])

    def buis(self, lijn, r, zijden=10, r2=None, tors=0.0, dop=True):
        """Buis langs een open lijn; r en r2 zijn de halve assen, tors draait de doorsnede (radialen over de lengte)."""
        P = np.asarray(lijn, float)
        n = len(P)
        T = eenheid(np.gradient(P, axis=0))
        r = np.broadcast_to(np.asarray(r, float), (n,))
        r2 = r if r2 is None else np.broadcast_to(np.asarray(r2, float), (n,))
        k = np.array([0.0, 0.0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0])
        U = np.zeros_like(P)
        u = eenheid(np.cross(T[0], k))
        for i in range(n):
            u = eenheid(u - T[i] * (u @ T[i]))
            U[i] = u
        V = np.cross(T, U)
        # de as van de platte doorsnede draait met `tors` mee
        b = np.linspace(0, 2 * np.pi, zijden, endpoint=False)[None]
        ca, sa = np.cos(np.linspace(0, tors, n))[:, None], np.sin(np.linspace(0, tors, n))[:, None]
        x, y = r[:, None] * np.cos(b), r2[:, None] * np.sin(b)
        ring = P[:, None] + (x * ca - y * sa)[..., None] * U[:, None] + (x * sa + y * ca)[..., None] * V[:, None]
        ids = self.punten(ring).reshape(n, zijden)
        self.rooster(ids, True)
        if dop:
            self.waaier(ids[0], P[0] - T[0] * r[0] * 0.5, True)
            self.waaier(ids[-1], P[-1] + T[-1] * r[-1] * 0.5)

    def ring(self, lijn, r, zijden=10):
        """Gesloten buis langs een gesloten vlakke lijn."""
        P = np.asarray(lijn, float)
        T = eenheid(np.roll(P, -1, 0) - np.roll(P, 1, 0))
        vlak = eenheid(np.cross(P[0] - P.mean(0), P[len(P) // 4] - P.mean(0)))
        U = eenheid(np.cross(T, np.broadcast_to(vlak, T.shape)))
        V = np.cross(T, U)
        b = np.linspace(0, 2 * np.pi, zijden, endpoint=False)
        r = np.broadcast_to(np.asarray(r, float), (len(P),))[:, None, None]
        ring = P[:, None] + r * (np.cos(b)[None, :, None] * U[:, None] + np.sin(b)[None, :, None] * V[:, None])
        ids = self.punten(ring).reshape(len(P), zijden)
        self.rooster(np.vstack([ids, ids[:1]]), True)

    def draaivorm(self, midden, as_, profiel, n=28, rek=None, gesloten=False):
        """Draait (straal, hoogte)-profiel rond `as_`; `rek` = (richting, factor) maakt de vorm ovaal."""
        as_ = eenheid(np.asarray(as_, float))
        k = np.array([0, 0, 1.0]) if abs(as_[2]) < 0.8 else np.array([0, 1.0, 0])
        u = eenheid(np.cross(as_, k) if rek is None else rek[0] - as_ * (rek[0] @ as_))
        v = np.cross(as_, u)
        h = np.linspace(0, 2 * np.pi, n, endpoint=False)
        f = 1.0 if rek is None else rek[1]
        prof = np.asarray(profiel, float)
        ring = (midden + prof[:, 1, None, None] * as_ + prof[:, 0, None, None]
                * (f * np.cos(h)[None, :, None] * u + np.sin(h)[None, :, None] * v))
        ids = self.punten(ring).reshape(len(prof), n)
        if gesloten:
            self.rooster(np.vstack([ids, ids[:1]]), True)
        else:
            self.rooster(ids, True)
            self.waaier(ids[0], midden + as_ * prof[0, 1], True)
            self.waaier(ids[-1], midden + as_ * prof[-1, 1])

    def lint(self, C, N, W, half, dik, over=14, hoogte=None, dicht=False):
        """Band leer: hartlijn C (onderkant), normaal N, breedterichting W; afgeronde randen, dichte uiteinden."""
        n = len(C)
        half = np.broadcast_to(np.asarray(half, float), (n,))
        t = np.linspace(-1, 1, over)
        r = dik / 2
        boog = np.linspace(-np.pi / 2, np.pi / 2, 7)[1:-1]
        ring = []
        for i in range(n):
            h = max(half[i] - r * 0.6, 1e-5)
            top = np.stack([t * h, np.full(over, dik)], 1)
            if hoogte is not None:
                top[:, 1] += hoogte(i, t * h, half[i])
            rechts = np.stack([h + r * 0.6 * np.cos(boog), r + r * np.sin(boog)], 1)[::-1]
            onder = np.stack([np.linspace(h, -h, 8), np.zeros(8)], 1)
            links = np.stack([-h - r * 0.6 * np.cos(boog), r + r * np.sin(boog)], 1)
            sectie = np.vstack([top, rechts, onder, links])
            ring.append(C[i] + sectie[:, :1] * W[i] + sectie[:, 1:] * N[i])
        ids = self.punten(np.array(ring)).reshape(n, -1)
        om = np.cross(C[1] - C[0], W[0]) @ N[0] > 0
        if dicht:
            self.rooster(np.vstack([ids, ids[:1]]), True, om)
        else:
            self.rooster(ids, True, om)
            self.f.append(list(map(int, ids[0] if om else ids[0][::-1])))
            self.f.append(list(map(int, ids[-1][::-1] if om else ids[-1])))

    def data(self):
        """Punten en vlakken, zonder de punten die geen vlak gebruikt."""
        P = np.vstack(self.p)
        gebruikt = np.zeros(len(P), bool)
        gebruikt[np.fromiter((i for f in self.f for i in f), np.int64)] = True
        nieuw = np.cumsum(gebruikt) - 1
        return P[gebruikt], [[int(nieuw[i]) for i in f] for f in self.f]

    def bvh(self):
        P, F = self.data()
        return BVHTree.FromPolygons(P.tolist(), F)


# ---------------------------------------------------------------------------------------------------------------------
# De leest: grondvorm van het bovenleer als impliciet veld (negatief is binnen)

def zoolboven(y):
    return vloei(y, ZOOL_BOVEN[:, 0], ZOOL_BOVEN[:, 1])


def veld(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    xc, hw, yf, yb = (vloei(z, SCHACHT[:, 0], SCHACHT[:, k]) for k in (1, 2, 3, 4))
    cy, b = (yf + yb) / 2, (yb - yf) / 2
    dx = x - xc - 0.17 * (cy - y)  # de voet staat iets naar buiten, dus de voorkant van de schacht ook
    f_s = ((np.abs(dx / hw) ** 2.25 + np.abs((y - cy) / b) ** 2.25) ** (1 / 2.25) - 1) * hw * 0.95
    zs = zoolboven(y)
    zc = zs + vloei(y, [-0.1845, -0.165, -0.12], [0.003, 0.009, 0.013])
    xv = vloei(y, VOET[:, 0], VOET[:, 1])
    hv = np.sqrt(np.maximum(vloei(y, VOET[:, 0], VOET[:, 2] ** 2), 1e-10))
    zc_tab = zoolboven(VOET[:, 0]) + vloei(VOET[:, 0], [-0.1845, -0.165, -0.12], [0.003, 0.009, 0.013])
    ht = np.sqrt(np.maximum(vloei(y, VOET[:, 0], np.maximum(VOET[:, 3] - zc_tab, 0) ** 2), 1e-10))
    e = vloei(y, [-0.17, -0.13, -0.09, -0.06], [2.35, 2.5, 2.2, 2.0])
    boven = (np.abs((x - xv) / hv) ** e + np.abs((z - zc) / ht) ** e) ** (1 / e)
    onder = (np.abs((x - xv) / hv) ** 3.5 + np.abs((zc - z) / 0.030) ** 3.5) ** (1 / 3.5)
    f_v = (np.where(z > zc, boven, onder) - 1) * np.minimum(hv, ht)
    f_v = np.where(y < VOET[0, 0], VOET[0, 0] - y + 1e-4, f_v)
    f_v = f_v + 0.075 * stap(y, 0.0, 0.040)  # achteraan is alleen de schacht er nog
    k = 0.016
    h = np.clip(0.5 + 0.5 * (f_v - f_s) / k, 0, 1)
    f = f_v * (1 - h) + f_s * h - k * h * (1 - h)
    return np.maximum(f, zs - 0.0015 - z)


NG, NS = 18, 184  # kolommen van het midden tot de rand van de opening, en vandaar tot de hiel (per kant)
STAP = 4  # de voering is zoveel keer grover
Z_DRAAI, Y_DRAAI, Z_TOP = 0.190, -0.160, 0.2885


def leest(opening):
    """Rooster van het bovenleer (rijen van de bovenrand naar de neus, kolommen rond) en het nummer van de keelrij."""
    def ring(oor, e2, xl, n=640):
        r = np.linspace(0, 0.34, 1200)
        f = veld(np.stack([np.full_like(r, xl), oor[1] + r * e2[1], oor[2] + r * e2[2]], -1))
        binnen = np.where(f < 0)[0]
        if len(binnen) < 3:
            return None
        eind = np.where(np.diff(binnen) > 1)[0]
        r0, r1 = r[binnen[0]], r[binnen[eind[0] if len(eind) else -1]]
        mid = np.array([xl, *(oor + (r0 + r1) / 2 * e2)[1:]])
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        D = np.sin(a)[:, None] * np.array([1.0, 0, 0]) - np.cos(a)[:, None] * e2
        lo, hi = np.zeros(n), np.full(n, np.nan)
        for t in np.linspace(0.004, 0.24, 60):
            uit = veld(mid + D * t) > 0
            hi = np.where(np.isnan(hi) & uit, t, hi)
            lo = np.where(np.isnan(hi), t, lo)
        for _ in range(15):
            m = (lo + hi) / 2
            uit = veld(mid + D * m[:, None]) > 0
            hi, lo = np.where(uit, m, hi), np.where(uit, lo, m)
        return mid + D * lo[:, None]

    # Rijen: eerst vlak voor de schacht, dan draaiend rond een as voor de wreef.
    vlakken = [(np.array([0, Y_DRAAI, z]), np.array([0, 1.0, 0])) for z in np.linspace(Z_TOP, Z_DRAAI, 124)[:-1]]
    hoeken, h = [], 0.0
    oor = np.array([0, Y_DRAAI, Z_DRAAI])
    while h < math.radians(101):
        hoeken.append(h)
        e2 = np.array([0, math.cos(h), -math.sin(h)])
        r = np.linspace(0.02, 0.34, 700)
        f = veld(np.stack([np.full_like(r, 0.156), *(oor[1:, None] + r * e2[1:, None])], -1))
        binnen = r[f < 0]
        if len(binnen) < 2:
            break
        # Rond de hiel is de straal groot, op de neus loopt het oppervlak bijna evenwijdig aan het vlak.
        h += min(0.00095 / binnen[-1], 0.00095 / 0.19) * (1.0 if h < math.radians(88) else 0.45)
    vlakken += [(oor, np.array([0, math.cos(h), -math.sin(h)])) for h in hoeken]
    rijen = []
    for o, e2 in vlakken:
        # het midden van de vetersluiting: 15,7 op de schacht, 16,3 op de neus
        h = math.atan2(-e2[2], e2[1])
        xl = 0.157 + 0.006 * float(stap(np.array(h), 0.6, 1.4))
        P = ring(o, e2, xl)
        if P is None:
            break
        rijen.append(P)
    R = np.array(rijen)
    uit = []
    for P in R:
        n = len(P)
        halve = []
        for idx in (np.arange(0, n // 2 + 1), np.r_[0, np.arange(n - 1, n // 2 - 1, -1)]):
            Q = P[idx]
            L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
            zichtbaar = 0.4 + 0.6 * stap(Q[:, 2] - zoolboven(Q[:, 1]), -0.002, 0.014)
            W = np.r_[0, np.cumsum(np.diff(L) * (zichtbaar[1:] + zichtbaar[:-1]) / 2)]
            z0 = Q[0, 2]
            g = 0.0185 + sum(a * math.exp(-((z0 - zz) / br) ** 2) for zz, br, a in opening) * -1.0
            g *= float(stap(np.array(L[-1]), 0.005, 0.10))
            wg = np.interp(g, L, W)
            doel = np.r_[np.linspace(0, wg, NG + 1), np.linspace(wg, W[-1], NS + 1)[1:]]
            s = np.interp(doel, W, L)
            halve.append(np.stack([np.interp(s, L, Q[:, k]) for k in range(3)], 1))
        uit.append(np.vstack([halve[0], halve[1][-2:0:-1]]))
    G = np.array(uit)
    # verticaal wat gladstrijken: de kolommen mogen langs het oppervlak schuiven, niet de vorm
    keel = int(np.argmin(np.abs(G[:, 0, 2] - 0.0890) + (G[:, 0, 1] < -0.13)))
    keel -= keel % STAP
    return G, keel


# ---------------------------------------------------------------------------------------------------------------------
# Reliëf van het bovenleer

def schachthoek(P):
    z = P[..., 2]
    xc, yf, yb = (vloei(z, SCHACHT[:, 0], SCHACHT[:, k]) for k in (1, 3, 4))
    cy = (yf + yb) / 2
    dx = P[..., 0] - xc - 0.17 * (cy - P[..., 1])
    return np.degrees(np.arctan2(dx, -(P[..., 1] - cy)))


def vouw(d, diep, breed):
    """Doorsnede van een plooi in dik leer: een smalle vouw tussen twee ronde ruggen."""
    return diep * (-0.75 * bult(d, breed) - 0.35 * np.exp(-np.sqrt((d / (0.32 * breed)) ** 2 + 0.15))
                   + 0.52 * bult(d - 1.9 * breed, 1.25 * breed) + 0.52 * bult(d + 1.9 * breed, 1.25 * breed))


def plooien(P, spec):
    s = spec["sleutel"]
    h = schachthoek(P)
    warp = np.stack([ruis(P, 0.030, s), ruis(P, 0.024, s + 1)], -1)
    z = P[..., 2] + 0.0045 * warp[..., 1]
    uit = np.zeros(h.shape)
    stijf = 1 - 0.80 * stap(lijnafstand(P[..., 1], P[..., 2], kromme(N_HIEL, 40))[0] * -1, -0.004, 0.004)
    stijf *= 1 - 0.35 * bult(np.abs((h + 180) % 360 - 180) - 180, 14)  # de strook op de achternaad
    schacht = stap(P[..., 1], -0.095, -0.060) * stap(P[..., 2], 0.088, 0.112) * stap(-P[..., 2], -0.218, -0.190)
    for diep, breed, pad in spec["plooien"]:
        lijn = kromme([(a * math.radians(1) * 0.052, b / 100) for a, b in pad], 30)
        best = None
        for schuif in (-360, 0, 360):
            d, t = lijnafstand((h + schuif) * math.radians(1) * 0.052 + 0.006 * warp[..., 0], z, lijn)
            if best is None:
                best, plek = d, t
            else:
                beter = np.abs(d) < np.abs(best)
                best, plek = np.where(beter, d, best), np.where(beter, t, plek)
        taper = np.sin(np.pi * np.clip(plek, 0.0, 1.0)) ** 0.6
        uit += vouw(best, 1.3 * diep / 1000, breed / 1000 * (0.85 + 0.3 * taper)) * taper
    uit = 0.0068 * np.tanh(uit * stijf * schacht / 0.0068)
    # Tussen de grote plooien blijft het leer onrustig.
    uit += 0.0011 * ruis(P * np.array([1, 1, 1.8]), 0.028, s + 2) * stijf * schacht
    # Loopplooien over de bal van de voet; `kant` zegt aan welke zijde ze dieper lopen.
    zij = np.tanh((P[..., 0] - 0.160) / 0.018)
    kap = stap(lijnafstand(P[..., 1], P[..., 2], kromme(N_KAP, 40))[0], -0.002, 0.004)
    voet = stap(-P[..., 1], 0.052, 0.068) * kap * stap(P[..., 2] - zoolboven(P[..., 1]), 0.002, 0.014)
    op_kwartier = stap(-lijnafstand(P[..., 1], P[..., 2], kromme(N_KWARTIER, 40))[0], -0.002, 0.004)
    y = P[..., 1] + 0.0032 * ruis(P, 0.018, s + 4)
    for diep, breed, pad, kant in spec["loop"]:
        d, t = lijnafstand(y, P[..., 2], kromme(pad, 24))
        uit += vouw(d, diep / 1000, breed / 1000) * voet * (1 - 0.6 * op_kwartier) * (1 + 0.55 * kant * zij) * (1 - 0.6 * t ** 2)
    # Het riempje knijpt de schacht in.
    riem = stap(P[..., 2], RIEM_Z[0] - 0.006, RIEM_Z[0] + 0.004) * stap(-P[..., 2], -RIEM_Z[1] - 0.006, -RIEM_Z[1] + 0.004)
    uit -= 0.0012 * riem
    uit += 0.0009 * ruis(P, 0.045, s + 7) * stap(P[..., 2], 0.18, 0.24)
    # De neuskap is ingedeukt en scheef gelopen.
    voor = stap(-P[..., 1], 0.118, 0.140)
    uit += voor * (0.0014 * ruis(P, 0.030, s + 9) - 0.0016 * bult(np.linalg.norm(
        P - np.array([0.160 + 0.018 * spec["kant"], -0.150, 0.079]), axis=-1), 0.013))
    return uit


def paneel(d, dik, rond=0.0017, groef=0.0010):
    """Rand van een stuk leer dat op een ander ligt: afgerond, met een persgroef ernaast en een stiknaad erop."""
    t = np.clip(d / rond, 0, 1)
    h = dik * np.sqrt(np.maximum(1 - (1 - t) ** 2, 0))
    h -= groef * bult(d + 0.0007, 0.0008)
    return h - 0.0006 * bult(d - 0.0036, 0.0009)


def relief(P, N, spec):
    """Naden en klein gebruik; N zijn de normalen van de gladde leest."""
    s = spec["sleutel"]
    y, z = P[..., 1] + 0.0007 * ruis(P, 0.022, s + 20), P[..., 2] + 0.0007 * ruis(P, 0.022, s + 21)

    def zijnaad(naad, rek=1.0):
        d, _ = lijnafstand(y, z, kromme(naad, 60))
        # Afstand over het oppervlak in plaats van in het zijaanzicht.
        e = 2e-4
        dy = (lijnafstand(y + e, z, kromme(naad, 60))[0] - d) / e
        dz = (lijnafstand(y, z + e, kromme(naad, 60))[0] - d) / e
        langs = dy * N[..., 1] + dz * N[..., 2]
        return d / np.sqrt(np.clip(1 - langs ** 2, 0.05, 1)) * rek

    kap, hiel, kwartier, strook = -zijnaad(N_KAP), -zijnaad(N_HIEL), -zijnaad(N_KWARTIER), zijnaad(N_STROOK)
    h = np.zeros(y.shape)
    h += paneel(kap, 0.0021) - 0.0006 * bult(kap - 0.0062, 0.0009)
    op_kwartier = paneel(kwartier, 0.0021)
    h += np.where(kap > -0.002, 0, op_kwartier)
    h += paneel(hiel, 0.0021) - 0.0006 * bult(hiel - 0.0062, 0.0009)
    h += np.where(kwartier > 0.0005, paneel(strook, 0.0014), 0) * stap(-hiel, 0, 0.002)
    for as_ in (0, 1):  # geen trapjes waar een naad schuin over het rooster loopt
        h = (np.roll(h, 1, as_) + 2 * h + np.roll(h, -1, as_)) / 4
    # Klein gebruik: fijne kreukjes in de buigzones, schaafplekken en krassen op de neus en de hiel.
    h += 0.00016 * ruis(P, 0.0065, s + 30) + 0.00008 * ruis(P, 0.0032, s + 31)
    hoek = np.radians(schachthoek(P)) * 0.050
    vlak = (kap < 0) * (hiel < 0)
    boven = np.stack([hoek * 0.26, 0 * hoek, P[..., 2] + 0.15 * hoek * np.sign(hoek)], -1)
    onder = np.stack([(P[..., 0] - 0.16) * 0.22, P[..., 1] * 1.15 + P[..., 2] * 0.45, 0 * hoek], -1)
    voet = stap(-P[..., 1], 0.045, 0.075)
    for schaal, diep, k in ((0.0070, 0.00040, 0), (0.0042, 0.00024, 5)):
        for veld_, weeg in ((boven, 1 - voet), (onder, voet)):
            kreuk = 1 - np.abs(ruis(veld_, schaal, s + 32 + k))
            h -= diep * stap(kreuk, 0.80, 1.0) * weeg * vlak * stap(ruis(P, 0.026, s + 36 + k), -0.25, 0.35)
    kras = 1 - np.abs(ruis(np.stack([P[..., 0] * 0.9, P[..., 1] * 0.12 + P[..., 0] * 0.5, P[..., 2] * 1.1], -1), 0.0075, s + 44))
    h -= 0.00028 * stap(kras, 0.93, 1.0) * ((kap > 0.004) | (hiel > 0.004)) * stap(ruis(P, 0.018, s + 45), 0.12, 0.40)
    # Onder de rand van de zool geen reliëf: daar ligt het leer vlak tegen de zool.
    h *= stap(P[..., 2] - zoolboven(P[..., 1]), -0.0005, 0.0035)
    return h


def bovenrand(spec, hoek, langs):
    """Hoogte van de bovenrand: achter hoger, voor ronde hoeken, met één doorgezakte plek."""
    a, diep = spec["rand_zak"]
    d = (hoek - a + 180) % 360 - 180
    z = 0.2745 + 0.0045 * stap(np.abs(hoek), 60, 170) - diep * bult(d, 34) + 0.0009 * np.sin(np.radians(hoek * 3 + 40))
    r = 0.011
    k = np.clip(1 - langs / r, 0, 1)
    return z - r * (1 - np.sqrt(1 - k ** 2))


def bouw_boven(spec, delen):
    G, keel = leest(spec["opening"])
    nr, nk = G.shape[:2]
    nr -= (nr - 1) % STAP
    G = G[:nr]
    N = rooster_normaal(G)
    ruw = G + N * plooien(G, spec)[..., None]  # grondvorm met grote plooien, nog zonder rand en naden
    # Losse schacht: elke laars staat een tikje anders op de voet.
    # Bovenrand: schuif de rijen langs hun kolom tot de rand op de gewenste hoogte ligt.
    r_onder = 100
    kol = np.arange(nk)
    afstand = np.where(kol <= nk // 2, kol - NG, nk - NG - kol)
    boog = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G[20], axis=0), axis=1))]
    langs = np.where(kol <= nk // 2, boog - boog[NG], boog[nk - NG] - boog)
    rand = bovenrand(spec, schachthoek(G[4]), np.where(afstand >= 0, np.maximum(langs, 0), 0.0))
    S = ruw.copy()
    for k in range(nk):
        z = G[: r_onder + 1, k, 2]
        t = (z - z[-1]) / (z[0] - z[-1])
        doel = z[-1] + t * (rand[k] - z[-1])
        for c in range(3):
            S[: r_onder + 1, k, c] = np.interp(-doel, -z, ruw[: r_onder + 1, k, c])
    N2 = rooster_normaal(S)
    S = S + N2 * relief(S, N, spec)[..., None]
    # Omgezette bovenrand: een richel op 6 mm van de rand.
    N2 = rooster_normaal(S)
    onder_rand = rand[None] - S[..., 2]
    S += N2 * (0.0008 * (1 - stap(onder_rand, 0.0052, 0.0066)) * (S[..., 2] > 0.2))[..., None]

    # Oogjes en haken: plaatsen op het leer, met een kuiltje onder elk oog.
    plaatsen, randen = {}, {}
    Ng = rooster_normaal(ruw)
    rng = np.random.default_rng(spec["sleutel"])
    for kant in (1, -1):
        kolommen = (NG + np.arange(0, 40)) if kant > 0 else (nk - NG - np.arange(0, 40))
        lijst = []
        for i, z in enumerate(OOG_Z + HAAK_Z):
            z = z + rng.uniform(-0.0013, 0.0013)
            strip = S[:keel + 1, kolommen]
            L = np.cumsum(np.r_[np.zeros((1, strip.shape[0])), np.linalg.norm(np.diff(strip, axis=1), axis=2).T], 0).T
            in_strook = np.argmin(np.abs(L - (0.0082 + rng.uniform(-0.0006, 0.0006))), 1)
            pos = strip[np.arange(len(strip)), in_strook]
            r = int(np.argmin(np.abs(pos[:, 2] - z)))
            lijst.append((r, int(kolommen[in_strook[r]])))
        randen[kant] = [(S[r, NG if kant > 0 else nk - NG].copy(), eenheid(Ng[max(r - 6, 0): r + 7, NG if kant > 0 else nk - NG].mean(0)),
                         eenheid(ruw[max(r - 6, 0), NG if kant > 0 else nk - NG] - ruw[r + 6, NG if kant > 0 else nk - NG]))
                        for r, _ in lijst]
        plaatsen[kant] = lijst
    N3 = rooster_normaal(S)
    pos = {k: [(S[r, c].copy(), eenheid(Ng[max(r - 8, 0): r + 9, c - 5: c + 6].mean((0, 1)))) for r, c in v] for k, v in plaatsen.items()}
    for kant in pos:
        for p, n in pos[kant][: len(OOG_Z)]:
            S -= N3 * (0.0022 * (1 - stap(np.linalg.norm(S - p, axis=-1), 0.0019, 0.0030)))[..., None]

    # Buitenkant met de opening eruit, een ronde lip langs de rand en een grove voering.
    net = Net()
    ids = net.punten(S).reshape(nr, nk)
    open_kol = np.r_[np.arange(nk - NG, nk), np.arange(0, NG)]  # vakken in de opening
    a, b = ids, np.roll(ids, -1, 1)
    vakken = np.stack([a[:-1], a[1:], b[1:], b[:-1]], -1)
    houd = np.ones(vakken.shape[:2], bool)
    houd[:keel][:, open_kol] = False
    net.f += vakken[houd].tolist()
    # De rand als één gesloten lus: bovenrand (buiten, achter, binnen), opening omlaag, keel, opening omhoog.
    lus = ([(0, k) for k in range(NG, nk - NG)] + [(r, nk - NG) for r in range(0, keel)]
           + [(keel, k % nk) for k in range(nk - NG, nk + NG)] + [(r, NG) for r in range(keel, 0, -1)])
    lr, lk = np.array(lus).T
    P, n = S[lr, lk], N3[lr, lk]
    gladN = eenheid(sum(np.roll(n, i, 0) for i in range(-4, 5)))
    T = eenheid(np.roll(P, -2, 0) - np.roll(P, 2, 0))
    uitwaarts = np.cross(T, gladN)
    uitwaarts *= np.sign((uitwaarts[len(range(NG, nk - NG)) // 2] @ np.array([0, 0, 1.0])))
    vorige = ids[lr, lk]
    for h in np.linspace(0, np.pi, 7)[1:]:
        Q = P - gladN * (DIKTE / 2 * (1 - math.cos(h))) + uitwaarts * (DIKTE / 2 * math.sin(h))
        nieuw = net.punten(Q)
        for i in range(len(nieuw)):
            j = (i + 1) % len(nieuw)
            net.f.append([int(vorige[j]), int(vorige[i]), int(nieuw[i]), int(nieuw[j])])
        vorige = nieuw
    # Voering: zelfde lus, één grove stap naar binnen.
    glad = ruw.copy()
    glad[: r_onder + 1] = S[: r_onder + 1]
    B = glad - rooster_normaal(glad) * (DIKTE + 0.0003)
    rr = np.arange(0, nr, STAP)
    kk = np.arange(NG % STAP, nk, STAP)
    vid = net.punten(B[np.ix_(rr, kk)]).reshape(len(rr), len(kk))
    vrij = np.ones((len(rr), len(kk)), bool)  # punten die in de voering meedoen
    k1, k2, kr = NG, nk - NG, keel
    in_open = (kk < k1 + 1) | (kk > k2 - 1)
    for i, r in enumerate(rr):
        vrij[i] = ~((r == 0) | ((r <= kr) & in_open))
    gebruikt = set()
    for i in range(len(rr) - 1):
        for j in range(len(kk)):
            j2 = (j + 1) % len(kk)
            vier = [(i, j), (i, j2), (i + 1, j2), (i + 1, j)]
            if all(vrij[v] for v in vier):
                net.f.append([int(vid[v]) for v in vier])
                gebruikt.update(vier)
    # Overgang van de fijne lip naar de grove voering: per grof vak één veelhoek.
    nummer = {(int(r), int(k)): int(v) for r, k, v in zip(lr, lk, vorige)}
    ri, ki = {int(r): i for i, r in enumerate(rr)}, {int(k): j for j, k in enumerate(kk)}

    def grof(r, k):
        return int(vid[ri[r], ki[k % nk]])

    for k in range(k1 + STAP, k2 - STAP, STAP):  # bovenrand
        net.f.append([nummer[(0, q)] for q in range(k, k + STAP + 1)] + [grof(STAP, k + STAP), grof(STAP, k)])
    for r in range(STAP, kr, STAP):  # opening, twee kanten
        net.f.append([nummer[(q, k1)] for q in range(r + STAP, r - 1, -1)] + [grof(r, k1 + STAP), grof(r + STAP, k1 + STAP)])
        net.f.append([nummer[(q, k2)] for q in range(r, r + STAP + 1)] + [grof(r + STAP, k2 - STAP), grof(r, k2 - STAP)])
    for k in range(k2, k1 + nk, STAP):  # keel
        net.f.append([nummer[(kr, q % nk)] for q in range(k, k + STAP + 1)] + [grof(kr + STAP, k + STAP), grof(kr + STAP, k)])
    # vier hoeken
    net.f.append([nummer[(0, q)] for q in range(k1, k1 + STAP + 1)] + [grof(STAP, k1 + STAP)]
                 + [nummer[(q, k1)] for q in range(STAP, 0, -1)])
    net.f.append([nummer[(0, q)] for q in range(k2 - STAP, k2 + 1)] + [nummer[(q, k2)] for q in range(1, STAP + 1)]
                 + [grof(STAP, k2 - STAP)])
    net.f.append([nummer[(kr, k1)], grof(kr, k1 + STAP), grof(kr + STAP, k1 + STAP), grof(kr + STAP, k1)])
    net.f.append([nummer[(kr, k2)], grof(kr + STAP, k2), grof(kr + STAP, k2 - STAP), grof(kr, k2 - STAP)])
    # Neus: buiten- en binnenkant sluiten met een waaier.
    net.waaier(ids[-1], S[-1].mean(0) + eenheid(S[-1].mean(0) - S[-12].mean(0)) * 0.0002, True)
    net.waaier(vid[-1], B[rr[-1]].mean(0))
    delen["bovenleer"] = (net, "leer", None)

    # Tong: ligt 6 mm onder het leer en bolt op tussen de twee oogjesstroken.
    kt = np.arange(-(NG + 26), NG + 27)
    onderaan = keel + 26  # even, zodat elke tweede rij volstaat
    ruggen = np.zeros(onderaan + 1)
    zmid = ruw[: onderaan + 1, 0, 2]
    s = spec["sleutel"]
    for zz, br, am in ((spec["opening"][0][0], .0075, .0026), (.200, .006, .0010), (.137, .005, .0012), (.255, .008, .0012), (.157, .004, .0014), (.119, .005, .0016), (.188, .004, .0011)):
        ruggen += am * bult(zmid - zz, br) - 0.7 * am * bult(zmid - zz + 1.7 * br, 0.8 * br)
    # De tong volgt de grote vorm, niet elke plooi van het leer erboven.
    glad = ruw[: onderaan + 40].copy()
    for _ in range(160):
        glad[1:-1] = (glad[:-2] + 2 * glad[1:-1] + glad[2:]) / 4
        glad = (np.roll(glad, 1, 1) + 2 * glad + np.roll(glad, -1, 1)) / 4 if _ % 8 == 0 else glad
    basis = glad[: onderaan + 1][:, kt % nk]
    Nt = rooster_normaal(glad)[: onderaan + 1][:, kt % nk]
    dwars = np.clip(np.abs(kt) / NG, 0, 2)
    vrij_ = stap(np.arange(keel, keel - onderaan - 1, -1).astype(float), 0, 26)[:, None]
    diep = 0.0076 - (0.0038 + ruggen[:, None] + 0.0009 * ruis(basis, 0.016, s + 60)) * (1 - stap(dwars, 0.25, 1.05))[None] * vrij_
    Tb = basis - Nt * diep[..., None]
    # de tong staat bovenaan iets los en scheef
    top = stap(Tb[..., 2], 0.245, 0.285)
    Tb[..., 1] -= 0.0012 * top
    hoekrond = np.clip((np.abs(kt) - 27) / 17.0, 0, 1)
    Tb[..., 2] += (0.0015 * np.sin(kt / 14 + spec["kant"]) - 0.013 * (1 - np.sqrt(1 - hoekrond ** 2))) * stap(Tb[..., 2], 0.225, 0.288)
    Tb = Tb[::2]
    Nt = rooster_normaal_open(Tb)
    # stiklijn op 4 mm van de rand
    rand_ = np.minimum((len(kt) // 2 - np.abs(kt))[None] * 0.00095, np.arange(len(Tb))[:, None] * 0.00125)
    Tb = Tb - Nt * (0.0005 * bult(rand_ - 0.0040, 0.0008) + 0.0007 * bult(rand_, 0.0009))[..., None]
    To = Tb - Nt * 0.0028
    nt = Net()
    i1, i2 = nt.punten(Tb).reshape(Tb.shape[:2]), nt.punten(To).reshape(Tb.shape[:2])
    nt.rooster(i1, om=True)
    nt.rooster(i2)
    omloop = lambda q: np.r_[q[0, :-1], q[:-1, -1], q[-1, :0:-1], q[:0:-1, 0]]
    o1, o2 = omloop(i1), omloop(i2)
    for i in range(len(o1)):
        j = (i + 1) % len(o1)
        nt.f.append([int(o1[i]), int(o1[j]), int(o2[j]), int(o2[i])])
    delen["tong"] = (nt, "leer", None)
    return dict(S=S, N=N3, keel=keel, pos=pos, ruw=ruw, rand=rand, nk=nk, randen=randen)


def rooster_normaal_open(P):
    N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
    return eenheid(N)


# ---------------------------------------------------------------------------------------------------------------------
# Zool

def bouw_zool(spec, delen):
    s = spec["sleutel"]

    def ondervlak(P, hak):
        y = P[..., 1]
        if hak:
            zij, diep = spec["hakslijt"]
            return diep * stap(y, 0.040, 0.075) * stap(P[..., 0], 0.135, 0.190) * zij
        z = 0.0165 * np.clip((-0.112 - y) / 0.0835, 0, 1) ** 1.9
        return z + 0.0180 * stap(y, -0.047, -0.030) + 0.0035 * stap(y, -0.02, 0.0065)

    def blok(omtrek, hak):
        n = int(np.linalg.norm(np.diff(np.vstack([omtrek, omtrek[:1]]), axis=0), axis=1).sum() / 0.00085)
        O = herverdeel(np.vstack([omtrek, omtrek[:1]]), n * 6 + 1)[:-1]
        L = np.arange(len(O)) * np.linalg.norm(O[1] - O[0])
        totaal = len(O) * np.linalg.norm(O[1] - O[0])
        # Inkepingen: op ongelijke afstand langs de rand; de kolommen liggen precies op hun randen.
        rng = np.random.default_rng(s + (5 if hak else 6))
        u, noppen = 0.006, []
        while u < totaal - 0.012:
            p = O[int(u / totaal * len(O)) % len(O)]
            if (hak and p[1] > 0.014) or (not hak and p[1] < -0.050):
                noppen.append((u, rng.uniform(0.0015, 0.0022), rng.uniform(0.0065, 0.0105), rng.uniform(-0.12, 0.12)))
            u += (0.0175 if hak else 0.0205) * rng.uniform(0.86, 1.14)
        plekken = np.linspace(0, totaal, n, endpoint=False)
        for u, w, *_ in noppen:
            for v in (u - w - 0.0004, u - w, u + w, u + w + 0.0004):
                plekken[np.argmin(np.abs(plekken - v))] = v
        plekken = np.sort(plekken)
        Oc = np.stack([np.interp(plekken, np.r_[L, totaal], np.r_[O[:, k], O[:1, k]]) for k in (0, 1)], 1)
        Tn = eenheid(np.roll(Oc, -3, 0) - np.roll(Oc, 3, 0))
        buiten = np.stack([Tn[:, 1], -Tn[:, 0]], 1)
        if ((Oc - Oc.mean(0)) * buiten).sum() < 0:
            buiten = -buiten
        midden = np.array([0.144, 0.040]) if hak else np.array([0.155, -0.050])
        P3 = np.c_[Oc, np.zeros(n)]
        zt = np.full(n, 0.0222) if hak else zoolboven(Oc[:, 1])
        zo = ondervlak(P3, hak)
        rijen = []  # elke rij: (xy, z)
        dik = zt - zo
        if hak:
            for f in (0.0, 0.5, 0.9):
                rijen.append((midden + (Oc - midden) * f, zt))
            prof = [(0.0010, 0.0), (0.0003, 0.0003), (0.0, 0.0010)]
        else:
            for f in (0.25, 0.6, 0.80):
                q = midden + (Oc - midden) * f
                rijen.append((q, zoolboven(q[:, 1]) - 0.0004))
            # Rand: strook met een stikgroef, dan de zijkant met de naad tussen rand en loopzool.
            prof = [(0.0085, 0.0), (0.0056, 0.0), (0.0048, 0.0011), (0.0040, 0.0012), (0.0032, 0.0), (0.0022, -0.0002),
                    (0.0012, 0.0), (0.0005, 0.0005), (0.0001, 0.0012), (0.0, 0.0020), (0.0001, 0.0032), (0.0005, 0.0038),
                    (0.0017, 0.0044), (0.0021, 0.0051), (0.0017, 0.0057), (0.0004, 0.0062), (0.0, 0.0068)]
        for inzet, zak in prof:
            q = Oc - buiten * inzet
            rijen.append((q, (zt if hak else zoolboven(q[:, 1])) - zak))
        start = prof[-1][1]
        wand = 34
        for i in range(1, wand + 1):
            t = i / wand
            z = zt - start - (dik - start - 0.0012) * t
            rijen.append((Oc + buiten * 0.0006 * math.sin(math.pi * t), z))
        rijen.append((Oc - buiten * 0.0004, zo + 0.0005))
        rijen.append((Oc - buiten * 0.0012, zo))
        eerste_onder = len(rijen) - 1
        for f in np.linspace(0.97, 0.03, 44):
            q = midden + (Oc - midden) * f
            rijen.append((q, ondervlak(np.c_[q, np.zeros(n)], hak)))
        R = np.array([np.c_[q, z] for q, z in rijen])
        # Inkepingen in wand en loopvlak, dwarsgroeven in het midden.
        inzet = np.linalg.norm(R[..., :2] - Oc[None], axis=-1)
        hoog = R[..., 2] - zo[None]
        in_onder = np.arange(len(R)) >= eerste_onder - 1
        diepte = np.zeros(R.shape[:2])
        for u, w, h, schuin in noppen:
            du = np.abs((plekken[None] - u - schuin * np.minimum(inzet, 0.02) + totaal / 2) % totaal - totaal / 2)
            sleuf = (du <= w + 1e-6).astype(float)
            sleuf = sleuf * (1 - stap(inzet, 0.017, 0.021))
            diepte = np.maximum(diepte, sleuf * np.maximum(h - np.maximum(hoog, 0), 0))
        if not hak:
            golf = np.abs(((R[..., 1] + 0.004 * np.sin(R[..., 0] * 90)) / 0.0190) % 1 - 0.5)
            midden_ = in_onder[:, None] * stap(inzet, 0.024, 0.029) * stap(-R[..., 1], 0.052, 0.058)
            diepte = np.maximum(diepte, 0.0036 * stap(golf, 0.22, 0.42) * midden_)
        R[..., 2] += diepte
        # Slijtage: happen uit de randen en een ruwe wand.
        ruw = ruis(R, 0.011, s + 40) * 0.0006 + ruis(R, 0.0040, s + 41) * 0.00016
        hap = stap(ruis(R, 0.016, s + 42 + hak), 0.22, 0.60) * 0.0024
        zij = (np.arange(len(R)) >= 3) & ~(np.arange(len(R)) > eerste_onder + 1)
        bodem = 1 - stap(hoog, 0.004, 0.010)
        R[..., :2] -= buiten[None] * ((ruw + hap * (0.35 + 0.65 * bodem)) * zij[:, None])[..., None]
        R[..., 2] += (hap * 0.8 * bodem * zij[:, None])
        R[..., 2] = np.maximum(R[..., 2], 0.0)
        return R

    def naar_net(net, R):
        if np.ptp(R[0][:, :2]) < 1e-6:
            R = R[1:]
        ids = net.punten(R).reshape(R.shape[:2])
        linksom = kruis(R[8, 1] - R[8, 0], R[8, 0] - R[8].mean(0)) < 0
        net.rooster(ids, True, om=bool(linksom))
        net.waaier(ids[0], R[0].mean(0), not linksom)
        net.waaier(ids[-1], R[-1].mean(0), bool(linksom))

    omtrek = kromme(ZOOL_OMTREK, 1200, True)
    net = Net()
    naar_net(net, blok(omtrek, False))
    delen["zool"] = (net, "zool", None)
    y0 = 0.0062
    achter = omtrek[omtrek[:, 1] > y0]
    sprong = np.argmax(np.linalg.norm(np.diff(achter, axis=0), axis=1))
    achter = np.roll(achter, -(sprong + 1), 0)
    a, b = achter[-1], achter[0]
    t = np.linspace(0, 1, 60)[1:-1, None]
    borst = a + (b - a) * t + np.array([0, 1.0]) * 0.0045 * np.sin(np.pi * t)
    net = Net()
    naar_net(net, blok(np.vstack([achter, borst]), True))
    delen["hak"] = (net, "zool", "foot")


# ---------------------------------------------------------------------------------------------------------------------
# Riempje, gesp, D-ring, achterstrook

def omhulling(Q):
    """Convexe omhulling van 2D-punten."""
    Q = Q[np.lexsort((Q[:, 1], Q[:, 0]))]

    def half(pts):
        h = []
        for p in pts:
            while len(h) > 1 and kruis(h[-1] - h[-2], p - h[-2]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return np.array(half(list(Q)) + half(list(Q[::-1])))


def straal_op(H, midden, hoek):
    """Afstand van `midden` tot de omhulling H in de richting(en) `hoek` (0 = voor, 90 = buiten)."""
    D = np.stack([np.sin(hoek), -np.cos(hoek)], -1)
    A, B = H - midden, np.roll(H, -1, 0) - midden
    E = B - A
    r = np.zeros(len(D))
    for i, d in enumerate(D):
        det = d[0] * -E[:, 1] + d[1] * E[:, 0]
        det = np.where(np.abs(det) < 1e-14, 1e-14, det)
        t = (A[:, 0] * -E[:, 1] + A[:, 1] * E[:, 0]) / det
        w = (d[0] * A[:, 1] - d[1] * A[:, 0]) / det
        ok = (t > 0) & (w >= -1e-6) & (w <= 1 + 1e-6)
        r[i] = t[ok].max()
    return r


def bouw_riem(spec, delen, boven):
    S, s = boven["S"], spec["sleutel"]
    M = np.array([0.1455, 0.006])
    vlak = S[:boven["keel"]].reshape(-1, 3)
    tz = 0.5 * (RIEM_Z[0] + RIEM_Z[1])
    half = (RIEM_Z[1] - RIEM_Z[0]) / 2
    n = 560
    hoek = np.linspace(0, 2 * np.pi, n, endpoint=False)

    def zmid(h):
        return tz + spec["riem_helling"] * np.cos(h) + spec["riem_schuin"] * np.sin(h)

    def rand(dz):
        h = np.arctan2(vlak[:, 0] - M[0], -(vlak[:, 1] - M[1]))
        sel = np.abs(vlak[:, 2] - zmid(h) - dz) < 0.0042
        return omhulling(vlak[sel][:, :2])

    Ho, Hb = rand(-half), rand(half)
    Hm = rand(0.0)

    def frame(h, uit=0.0):
        """Punt op het leer onder de riem, normaal, en breedterichting, bij hoek h (radialen)."""
        h = np.atleast_1d(h)
        ro, rb = straal_op(Ho, M, h), straal_op(Hb, M, h)
        rm = np.maximum(straal_op(Hm, M, h), (ro + rb) / 2)
        ro, rb = ro + (rm - (ro + rb) / 2), rb + (rm - (ro + rb) / 2)
        D = np.stack([np.sin(h), -np.cos(h), 0 * h], -1)
        z = zmid(h)
        lo = np.r_[M, 0] + D * ro[:, None] + np.array([0, 0, 1.0]) * (z - half)[:, None]
        hi = np.r_[M, 0] + D * rb[:, None] + np.array([0, 0, 1.0]) * (z + half)[:, None]
        return lo, hi

    def baan(h):
        lo, hi = frame(h)
        C = (lo + hi) / 2
        W = eenheid(hi - lo)
        T = eenheid(np.roll(C, -1, 0) - np.roll(C, 1, 0)) if len(C) == n else eenheid(np.gradient(C, axis=0))
        N = eenheid(np.cross(W, T))
        N *= np.sign((N * (C - np.r_[M, tz])).sum(-1, keepdims=True))
        return C, N, W

    def oppervlak(sleutel, gaten=()):
        def f(i, w, h):
            uit = -0.0004 * bult(np.abs(w) - (h - 0.0028), 0.0006) + 0.00025 * np.sin(i * 0.21 + sleutel) * np.cos(w * 300)
            for gi, gw in gaten:
                uit = uit - 0.0016 * (1 - stap(np.hypot((i - gi) * 0.0006, w - gw), 0.0013, 0.0021))
            return uit
        return f

    net = Net()
    C, N, W = baan(hoek)
    # langs de riem blijft een klein beetje golf; hij zit niet overal strak
    speling = 0.0004 + 0.0005 * (1 + ruis(C, 0.03, s + 70))
    net.lint(C + N * speling[:, None], N, W, half * (1 + 0.025 * ruis(C, 0.02, s + 71)), 0.0024, 26, oppervlak(1), True)
    basis = 0.0024 + 0.0012

    # Tweede laag: van voor de gesp tot de punt achter de gesp.
    def hoek_bij(y, kant=1):
        h = np.linspace(0.3, 2.9, 400)
        c = baan(h * kant)[0]
        return kant * float(h[np.argmin(np.abs(c[:, 1] - y))])

    h0, h1 = hoek_bij(-0.0215), hoek_bij(0.0500)
    aantal = 160
    hs = np.linspace(h0, h1, aantal)
    C2, N2, W2 = baan(hs)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C2, axis=0), axis=1))]
    van_eind = L[-1] - L
    punt = np.clip(van_eind / 0.0125, 0, 1)
    breed = half * 0.94 * np.maximum(np.sqrt(1 - (1 - punt) ** 2.2), 0.04)
    lift = basis + 0.0004 + 0.0016 * stap(van_eind, 0.016, 0.0) + 0.0006 * bult(L - 0.03, 0.01)
    stapje = L[-1] / aantal
    gaten = [(int((L[-1] - d) / stapje), 0.0) for d in (0.0175, 0.029, 0.052)]

    def met_gaten(i, w, h):
        uit = oppervlak(3)(i, w, h)
        for gi, gw in gaten:
            uit = uit - 0.0018 * (1 - stap(np.hypot((i - gi) * stapje, w - gw), 0.0012, 0.0019))
        return uit

    net.lint(C2 + N2 * lift[:, None], N2, W2, breed, 0.0022, 34, met_gaten)
    delen["riem"] = (net, "leer_rand", None)

    # Klinknagels, lussen en lapjes bij de oogjesstroken.
    metaal, lapjes = Net(), Net()
    dof = [(0.0030, 0.0), (0.0032, 0.0005), (0.0029, 0.0011), (0.0020, 0.0016), (0.0009, 0.0018)]
    for kant, y, extra in ((1, -0.0165, 0.0026), (-1, -0.0165, 0.0026), (-1, 0.0290, 0.0002)):
        h = hoek_bij(y, kant)
        c, nn, w = (q[0] for q in baan(np.array([h, h + 0.001])))
        if kant < 0 and extra > 0.001:
            hs = np.linspace(hoek_bij(-0.027, -1), hoek_bij(-0.004, -1), 50)
            c3, n3, w3 = baan(hs)
            lapjes.lint(c3 + n3 * (basis + 0.0002), n3, w3, half * 0.97, 0.0022, 20, oppervlak(5))
        metaal.draaivorm(c + nn * (basis + extra - 0.0002), nn, dof, 24)
    # Leren lus voor de gesp, rond de riem.
    for y, kant, hoog, dikte in ((0.0085, 1, 0.0080, 0.0016),):
        h = hoek_bij(y + 0.024, kant)
        lus_om(lapjes, baan, h, half, hoog, dikte, 0.0034)

    # Gesp: rechthoekig frame, doorn in het gat. De gesp hangt een paar graden scheef.
    hg = hoek_bij(0.0080)
    c, nn, w = (q[0] for q in baan(np.array([hg, hg + 0.001])))
    t = eenheid(np.cross(nn, w))
    t *= np.sign(t[1])  # naar achter
    a = math.radians(3.0 if spec["kant"] > 0 else -4.5)
    t, w = t * math.cos(a) + w * math.sin(a), w * math.cos(a) - t * math.sin(a)
    bx, bz, br = 0.0168, 0.0162, 0.0045
    hoeken = [(bx - br, bz - br, 0), (-(bx - br), bz - br, 90), (-(bx - br), -(bz - br), 180), (bx - br, -(bz - br), 270)]
    frame_ = np.vstack([[(px + br * math.cos(math.radians(g + q)), pz + br * math.sin(math.radians(g + q)))
                         for q in range(0, 91, 10)] for px, pz, g in hoeken])
    frame_ = herverdeel(np.vstack([frame_, frame_[:1]]), 141)[:-1]
    buig = 0.0088 - 6.0 * frame_[:, 0] ** 2
    F = c + frame_[:, :1] * t + frame_[:, 1:] * w + nn * buig[:, None]
    metaal.ring(F, 0.00175, 12)
    # middenstang achter de tweede laag langs is niet zichtbaar; de doorn komt uit het gat en rust op de voorstang
    st = np.linspace(0, 1, 26)
    doorn = (c + t * (0.0040 - 0.0225 * st)[:, None] + w * 0.0006
             + nn * (0.0048 + 0.0056 * np.sin(np.clip(st * 1.25, 0, 1) * np.pi * 0.62))[:, None])
    metaal.buis(doorn, np.linspace(0.0014, 0.0010, 26), 10)

    # D-ring aan de binnenkant, in een leren lus.
    hd = hoek_bij(0.0100, -1)
    c, nn, w = (q[0] for q in baan(np.array([hd, hd - 0.001])))
    lus_om(lapjes, baan, hd, half * 0.80, 0.0068, 0.0017, 0.0060)
    g = np.linspace(-np.pi / 2, np.pi / 2, 40)
    vorm = np.vstack([np.c_[0.0068 * np.cos(g), 0.0118 * np.sin(g)],
                      np.c_[np.full(14, -0.0004), np.linspace(0.0112, -0.0112, 14)]])
    zak = eenheid(nn + (0.25 if spec["kant"] > 0 else -0.35) * eenheid(np.cross(nn, w)))
    ringpunten = c + nn * 0.0052 + vorm[:, :1] * zak + vorm[:, 1:] * w
    metaal.ring(herverdeel(np.vstack([ringpunten, ringpunten[:1]]), 91)[:-1], 0.0014, 10)
    delen["riembeslag"] = (metaal, "metaal", "calf")
    delen["riemlussen"] = (lapjes, "leer_rand", "calf")

    # Strook op de achternaad, over de riem heen, van het hielstuk tot over de bovenrand.
    nk = boven["nk"]
    z = np.r_[np.linspace(0.1095, 0.2745, 210)]
    bv = BVHTree.FromPolygons(*[lijst for lijst in (boven_bvh(boven))])
    xm = 0.1440
    strook = Net()
    kol = 24
    half_s = np.interp(z, [0.113, 0.16, 0.20, 0.28], [0.0156, 0.0138, 0.0128, 0.0130])
    schuif = 0.0008 * np.sin(z * 38 + s) + (0.0008 if spec["kant"] > 0 else -0.0014)
    P = np.zeros((len(z), kol, 3))
    for i, zz in enumerate(z):
        for j, q in enumerate(np.linspace(-1, 1, kol)):
            x = xm + schuif[i] + q * half_s[i]
            raak = bv.ray_cast(Vector((x, 0.2, zz)), Vector((0, -1, 0)))[0]
            P[i, j] = raak if raak is not None else (x, 0.06, zz)
    onder_riem = stap(z, RIEM_Z[0] - 0.013, RIEM_Z[0] - 0.001) * stap(-z, -RIEM_Z[1] - 0.012, -RIEM_Z[1] - 0.001)
    # riemdikte bijtellen waar hij eronder loopt; daar volgt de strook de gladde riem
    lo, hi = frame(np.linspace(np.pi - 0.42, np.pi + 0.42, 120))
    mid = (lo + hi) / 2
    volg = np.argsort(mid[:, 0])
    riem_y = np.interp(P[..., 0], mid[volg, 0], mid[volg, 1]) + basis + 0.0006
    P[..., 1] = np.maximum(P[..., 1] + 0.0003, P[..., 1] * (1 - onder_riem[:, None]) + np.maximum(riem_y, P[..., 1]) * onder_riem[:, None] + 0.0003)
    for _ in range(40):
        glad = P[..., 1].copy()
        glad[1:-1] = (P[:-2, :, 1] + 2 * P[1:-1, :, 1] + P[2:, :, 1]) / 4
        P[..., 1] = np.maximum(glad, P[..., 1])
    Ns = -rooster_normaal_open(P)
    Ns *= np.sign(Ns[..., 1:2])
    q = np.linspace(-1, 1, kol)
    af = (1 - np.abs(q)) * 0.0135
    top = 0.0017 * np.sqrt(np.clip(1 - (1 - np.clip(af / 0.0011, 0, 1)) ** 2, 0, 1)) + 0.0003 - 0.0004 * bult(af - 0.0028, 0.0006)
    duik = stap(z, 0.1100, 0.1185)[:, None]  # onderaan loopt de strook onder het hielstuk
    Pb = P + Ns * (top[None] * (0.35 + 0.65 * duik) - 0.0009 * (1 - duik))[..., None]
    P = P - Ns * (0.0016 * (1 - duik))[..., None]
    # Over de rand geslagen: het bovenste stuk krult naar binnen.
    i1, i2 = strook.punten(Pb).reshape(P.shape[:2]), strook.punten(P).reshape(P.shape[:2])
    strook.rooster(i1, om=False)
    strook.rooster(i2, om=True)
    o1 = np.r_[i1[0, :-1], i1[:-1, -1], i1[-1, :0:-1], i1[:0:-1, 0]]
    o2 = np.r_[i2[0, :-1], i2[:-1, -1], i2[-1, :0:-1], i2[:0:-1, 0]]
    for i in range(len(o1)):
        j = (i + 1) % len(o1)
        strook.f.append([int(o1[j]), int(o1[i]), int(o2[i]), int(o2[j])])
    delen["achterstrook"] = (strook, "leer_rand", None)


def lus_om(net, baan, h, half, hoog, dikte, breed):
    """Leren lus die om de riem zit: een smalle band van onder naar boven, over de riem heen."""
    c, nn, w = (q[0] for q in baan(np.array([h, h + 0.001])))
    t = eenheid(np.cross(nn, w))
    g = np.linspace(-1, 1, 41)
    zz = g * (half + 0.0022)
    uit = (hoog - dikte) * np.clip(1 - np.abs(g) ** 7, 0, 1) + 0.0002
    C = c + zz[:, None] * w + uit[:, None] * nn
    T = eenheid(np.gradient(C, axis=0))
    N = eenheid(np.cross(np.broadcast_to(t, T.shape), T))
    N *= np.sign((N @ nn)[len(g) // 2])
    net.lint(C, N, np.broadcast_to(t, T.shape), breed, dikte, 10)


def boven_bvh(boven):
    S = boven["S"]
    nr, nk = S.shape[:2]
    a = np.arange(nr * nk).reshape(nr, nk)
    b = np.roll(a, -1, 1)
    return S.reshape(-1, 3).tolist(), np.stack([a[:-1], a[1:], b[1:], b[:-1]], -1).reshape(-1, 4).tolist()


# ---------------------------------------------------------------------------------------------------------------------
# Veters

class Koorden:
    def __init__(self, hindernissen):
        self.bvh = hindernissen
        self.klaar = []

    def leg(self, punten, vast0=0, vast1=0, rondes=70, strak=0.5, marge=0.00015, zwaar=0.0, stapje=0.0011):
        """Trekt een koord door de punten strak en duwt het buiten het leer en de eerdere koorden."""
        P = np.asarray(punten, float)
        lengte = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        P = kromme(P, max(int(lengte / stapje), 12))
        n = len(P)
        los = np.arange(vast0, n - vast1)
        los = los[(los > 0) & (los < n - 1)]
        eerder = np.vstack(self.klaar) if self.klaar else None
        for ronde in range(rondes):
            Q = P.copy()
            Q[1:-1] += strak * ((P[:-2] + P[2:]) / 2 - P[1:-1])
            P[los] = Q[los]
            P[los, 2] -= zwaar
            for i in los:
                for b in self.bvh:
                    plek, normaal, _, d = b.find_nearest(Vector(P[i]), 0.012)
                    if plek is None:
                        continue
                    normaal, v = np.array(normaal), P[i] - np.array(plek)
                    kant = v @ normaal
                    if kant < 0:
                        P[i] = np.array(plek) + normaal * (VETER + marge)
                    elif d < VETER + marge:
                        P[i] = np.array(plek) + (v / d if d > 1e-6 else normaal) * (VETER + marge)
            if eerder is not None:
                # Waar het koord een ander kruist, buigt het er in een vloeiende boog overheen.
                duw = np.zeros(n)
                for i in los:
                    d = np.sqrt(((P[i] - eerder) ** 2).sum(1).min())
                    duw[i] = max(2 * VETER - d, 0)
                if duw.any():
                    boog = np.zeros(n)
                    for q in range(-5, 6):
                        boog = np.maximum(boog, np.roll(duw, q) * math.cos(q / 6 * math.pi / 2) ** 2)
                    for i in los:
                        P[i] += self.uit(P[i]) * boog[i] * 0.8
        self.klaar.append(P)
        return P

    @staticmethod
    def uit(p):
        """Richting naar buiten, weg van het been en de voet."""
        return eenheid(np.array([(p[0] - 0.152) * 0.8, p[1] - (0.006 if p[2] > 0.15 else -0.02), (0.6 if p[2] < 0.15 else 0.0) * 0.06]))


def bouw_veters(spec, delen, boven):
    s = spec["sleutel"]
    rng = np.random.default_rng(s + 100)
    pos, randen = boven["pos"], boven["randen"]
    n_oog = len(OOG_Z)
    ogen_v, ogen_k, haken = Net(), Net(), Net()
    oog = [(0.0020, -0.0024), (0.0019, 0.0002), (0.0021, 0.0008), (0.0027, 0.0012), (0.0035, 0.0011), (0.0042, 0.0006),
           (0.0044, -0.0002), (0.0042, -0.0008)]
    S, keel, nk = boven["S"], boven["keel"], boven["nk"]

    def naar_midden(p, n):
        r = np.array([0.157 - p[0], 0.0, 0.0])
        return eenheid(r - n * (r @ n))

    for kant in (1, -1):
        for i, (p, n) in enumerate(pos[kant]):
            if i < n_oog:
                kantel = eenheid(n + rng.uniform(-0.06, 0.06, 3))
                (ogen_v if p[2] < 0.125 else ogen_k).draaivorm(p + kantel * 0.0001, kantel, oog, 30, gesloten=True)
            else:
                # Haak: voet met klinknagel, hals, en een lip die naar buiten wijst.
                buiten = -naar_midden(p, n)
                haken.draaivorm(p + n * 0.0001, n, [(0.0040, -0.0004), (0.0041, 0.0003), (0.0036, 0.0008), (0.0016, 0.0010),
                                                  (0.0014, 0.0022), (0.0014, 0.0043)], 24)
                haken.draaivorm(p + n * 0.0043 + buiten * 0.0016, eenheid(n + 0.10 * buiten),
                                [(0.0024, 0.0), (0.0035, 0.0001), (0.0038, 0.0006), (0.0034, 0.0011), (0.0020, 0.0014)], 28,
                                rek=(buiten, 1.38))
    delen["ogen_voet"] = (ogen_v, "metaal", "foot")
    delen["ogen_schacht"] = (ogen_k, "metaal", "calf")
    delen["haken"] = (haken, "metaal", "calf")

    bv = {d: delen[d][0].bvh() for d in ("bovenleer", "tong", "riem", "riemlussen", "riembeslag")}
    k = Koorden([bv["tong"], bv["riem"]])
    net = Net()

    def teken(P, dun=1.0):
        # platte leren veter die een beetje tordeert
        n = len(P)
        golf = 1 + 0.05 * np.sin(np.arange(n) * 0.9)
        net.buis(P, VETER * 1.0 * dun * golf, 12, VETER * 0.86 * dun * golf, tors=n * 0.045)

    def gat(p, n, van):
        """Laatste stuk: over de rand van het oog het gat in."""
        r = eenheid((van - p) - n * ((van - p) @ n))
        return [p + r * 0.0052 + n * 0.0029, p + r * 0.0022 + n * 0.0030, p + r * 0.0003 + n * 0.0012, p - n * 0.0020]

    X = np.array([1.0, 0, 0])

    def onderdoor(kant, i):
        """Het koord komt onder de strook vandaan: tussen leer en tong, dan langs de rand omhoog."""
        e, m, op = randen[kant][i]
        e = e + op * 0.0024
        langs = eenheid(kant * X - m * (kant * X @ m))
        return [e + langs * 0.0080 - m * 0.0056, e - langs * 0.0008 - m * 0.0050, e - kant * X * 0.0042 - m * 0.0028]

    def overheen(kant, i):
        """Het koord gaat over de rand van de strook."""
        e, m, op = randen[kant][i]
        e = e - op * 0.0012
        return [e - kant * X * 0.0022 + m * 0.0012, e + kant * X * 0.0010 + m * (VETER + 0.0007)]

    def kruising(van, naar, hoger, slap):
        midden = (np.asarray(van) + np.asarray(naar)) / 2
        return midden + eenheid(np.array([0, midden[1] - 0.02, 0.35 * (midden[2] < 0.15) * 0.08])) * (hoger - 0.0006) - np.array([0, 0, slap])

    # Onderste rij: een rechte staaf over de tong, beide einden van boven in het gat.
    (p1, n1), (p2, n2) = pos[1][0], pos[-1][0]
    o1, o2 = overheen(1, 0), overheen(-1, 0)
    P = k.leg(gat(p1, n1, o1[1])[::-1] + o1[::-1] + [kruising(o1[0], o2[0], 0.0012, 0)] + o2 + gat(p2, n2, o2[1]), 9, 9, rondes=14, strak=0.2)
    teken(P)
    for i in range(n_oog - 1):
        eerst = 1 if (i + (s % 2)) % 2 else -1
        for beurt, kant in enumerate((eerst, -eerst)):
            q, m = pos[-kant][i + 1]
            slap = spec["los"] * rng.uniform(0.2, 1.5)
            a, b = onderdoor(kant, i), overheen(-kant, i + 1)
            P = k.leg(a + [kruising(a[-1], b[0], (2 * beurt - 1) * VETER * 1.05 + slap, slap * 0.8)] + b + gat(q, m, b[1]), 7, 9,
                      rondes=14, strak=0.2)
            teken(P)

    M = np.array([0.1455, 0.006])
    alles = [bv[d] for d in ("bovenleer", "tong", "riem", "riemlussen", "riembeslag")]

    def straal(a, z):
        """Grootste straal van het leer rond hoogte z in richting a: een koord overbrugt een stap, het volgt hem niet."""
        d, r = np.array([math.sin(a), -math.cos(a), 0]), 0.045
        for dz in (-0.008, -0.004, 0.0, 0.004, 0.008):
            c = np.array([M[0], M[1], z + dz])
            for b in alles:
                raak = b.ray_cast(Vector(c + d * 0.12), Vector(-d), 0.09)[0]
                if raak is not None:
                    r = max(r, float((np.array(raak) - c) @ d) - 4.0 * dz * dz / 0.008)
        return r

    def langs_schacht(boog, z, uit):
        """Punt op `boog` meter langs de omtrek vanaf de knoop (plus is naar buiten), `uit` meter van het leer."""
        a = boog / 0.055 + 0.20
        return np.array([M[0], M[1], z]) + np.array([math.sin(a), -math.cos(a), 0]) * (straal(a, z) + VETER + 0.6 * uit)

    def over_riem(van, naar, extra):
        uit = []
        for f in np.linspace(0.08, 0.92, 13):
            p = np.asarray(van) * (1 - f) + np.asarray(naar) * f
            a = math.atan2(p[0] - M[0], -(p[1] - M[1]))
            r = max(math.hypot(p[0] - M[0], p[1] - M[1]), straal(a, p[2]) + VETER + 0.0003 + extra * bult(f - 0.5, 0.12))
            uit.append(np.array([M[0] + r * math.sin(a), M[1] - r * math.cos(a), p[2]]))
        return uit

    def hangend(vorm, begin, eind, rondes):
        """Koord dat langs de schacht hangt; `vorm` staat in (boog, hoogte, uit) en wordt punt voor punt opgemeten."""
        fijn = kromme(np.array(vorm), 60)
        pts = np.array([langs_schacht(*f) for f in fijn])
        for _ in range(4):
            pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
        pts = list(pts[3: len(pts) - (3 if eind is not None else 0)])
        pts = [begin] + pts + ([eind] if eind is not None else [])
        return k.leg(pts, 3, 3 if eind is not None else 0, rondes=rondes, strak=0.3)

    # Van het bovenste oog langs de haken naar de knoop, twee koorden die elkaar kruisen.
    st = spec["strik"]
    front = lambda z, sx, uit: np.array([0.157 + sx, -0.056 - uit, z])
    knoop = front(st["z"], st["s"], 0.0010)

    def om_haak(p, n, van, naar):
        buiten = -naar_midden(p, n)
        op = eenheid(np.array([0, 0, 1.0]) - n * n[2])
        h = n * (VETER + 0.0007)
        r = 0.0014 + VETER + 0.0002
        return [p + h - op * r + -buiten * 0.0005, p + h + eenheid(buiten - op) * r, p + h + buiten * r,
                p + h + eenheid(buiten + op) * r, p + h + op * r - buiten * 0.0005]

    for beurt, kant in enumerate((1, -1)):
        punten = onderdoor(kant, n_oog - 1)
        tegen = -kant
        for j in range(n_oog, len(pos[1])):
            q, m = pos[tegen][j]
            langs = overheen(tegen, j)
            if j == len(pos[1]) - 1:
                punten += over_riem(punten[-1], langs[0], 2 * VETER * beurt)
            else:
                punten.append(kruising(punten[-1], langs[0], (2 * ((beurt + j) % 2) - 1) * VETER * 1.05, 0.0006))
            punten += langs[:1] + om_haak(q, m, None, None)
            if j < len(pos[1]) - 1:
                e, mm, _ = randen[tegen][j]
                punten.append(e - tegen * X * 0.0015 + mm * (VETER + 0.0006) + np.array([0, 0, 0.0050]))
            tegen = -tegen
        punten.append(knoop + np.array([0.0035 * -tegen, 0.0005, 0.0010 * kant]))
        k.bvh = [bv["tong"]]
        P = k.leg(punten, 7, 2, rondes=6, strak=0.12)
        teken(P)

    # Knoop: een stukje veter dat rond het midden draait.
    h = np.linspace(-0.6, 2 * np.pi + 0.6, 40)
    wikkel = knoop + np.stack([0.0014 * np.sin(h * 0.5) + 0.0004 * h - 0.0012, 0.0034 * np.cos(h) - 0.0006, 0.0040 * np.sin(h)], 1)
    k.klaar.append(wikkel)
    teken(wikkel)

    # Lussen en losse einden vallen door hun gewicht langs de schacht.
    k.bvh = []
    for kant, lang, wijd in st["lussen"]:
        z = st["z"]
        vorm = [(0.004, 0.0005, .004), (0.35 * wijd + .004, 0.004, .008), (0.80 * wijd, -0.08 * lang, .010),
                (1.05 * wijd, -0.42 * lang, .008), (0.98 * wijd, -0.82 * lang, .006), (0.80 * wijd, -1.0 * lang, .005),
                (0.62 * wijd, -0.86 * lang, .005), (0.50 * wijd, -0.50 * lang, .006), (0.30 * wijd, -0.17 * lang, .007),
                (0.004, -0.0015, .005)]
        teken(hangend([(kant * a, z + b, u) for a, b, u in vorm], knoop + np.array([kant * 0.003, -0.002, 0.001]),
                      knoop + np.array([kant * 0.003, -0.002, -0.0022]), 10))
    punten_net = Net()
    for kant, lang, wijd in st["einden"]:
        z = st["z"]
        vorm = [(0.002, -0.003, .005), (0.35 * wijd + 0.003, -0.10 * lang, .009), (0.75 * wijd, -0.32 * lang, .008),
                (0.90 * wijd + 0.002, -0.55 * lang, .004), (0.80 * wijd + 0.004, -0.78 * lang, .006), (wijd + 0.004, -lang, .004)]
        P = hangend([(kant * a, z + b, u) for a, b, u in vorm], knoop + np.array([kant * 0.0015, -0.0035, -0.003]), None, 10)
        teken(P)
        punten_net.buis(P[-10:] + eenheid(P[-1] - P[-2]) * 0.0006, np.r_[VETER * 1.12 * np.ones(9), VETER * 0.9], 12)
    delen["veters"] = (net, "veter", None)
    delen["veterpunten"] = (punten_net, "metaal", "calf")


# ---------------------------------------------------------------------------------------------------------------------
# Samenstellen

def materiaal(naam):
    vol = "LV01_K_laars_" + naam
    mat = bpy.data.materials.get(vol) or bpy.data.materials.new(vol)
    kleur, ruw, metaal = KLEUR[naam]
    mat.use_nodes = True
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*kleur, 1)
    b.inputs["Roughness"].default_value = ruw
    b.inputs["Metallic"].default_value = metaal
    mat.diffuse_color = (*kleur, 1)
    return mat


def naar_object(naam, net, mat, collectie, spec):
    P, F = net.data()
    P = P.copy()
    # Eigen stand: een kleine draai om de hiel, daarna spiegelen voor de rechterlaars.
    a = math.radians(spec["draai"])
    x, y = P[:, 0] - 0.144, P[:, 1] - 0.03
    P[:, 0], P[:, 1] = 0.144 + x * math.cos(a) - y * math.sin(a), 0.03 + x * math.sin(a) + y * math.cos(a)
    if spec["kant"] < 0:
        P[:, 0] *= -1
        F = [f[::-1] for f in F]
    me = bpy.data.meshes.new(naam)
    me.from_pydata(P.tolist(), [], F)
    me.validate()
    me.materials.append(materiaal(mat))
    me.shade_smooth()
    ob = bpy.data.objects.new(naam, me)
    collectie.objects.link(ob)
    return ob


def richt_buitenwaarts(ob):
    """Zet de normalen van elk los stuk naar buiten."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def bouw():
    oud = bpy.data.collections.get(COLLECTIE)
    if oud is not None:
        for ob in list(oud.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(oud)
    collectie = bpy.data.collections.new(COLLECTIE)
    bpy.context.scene.collection.children.link(collectie)
    for zij, spec in LAARZEN.items():
        delen = {}
        boven = bouw_boven(spec, delen)
        bouw_zool(spec, delen)
        bouw_riem(spec, delen, boven)
        bouw_veters(spec, delen, boven)
        for deel, (net, mat, bot) in delen.items():
            ob = naar_object("LV01_K_laars_%s_%s" % (zij, deel), net, mat, collectie, spec)
            richt_buitenwaarts(ob)
            ob["laars"] = zij
            if bot is not None:
                ob["bone"] = "%s_%s" % (bot, zij)
        print("gebouwd:", zij, len(delen), "delen", flush=True)
    return collectie


def telling(collectie):
    """Driehoeken, open randen en losse punten per object."""
    uit = {}
    for ob in collectie.objects:
        me = ob.data
        lus = np.zeros(len(me.loops), np.int32)
        me.loops.foreach_get("edge_index", lus)
        per_rand = np.bincount(lus, minlength=len(me.edges))
        per_punt = np.zeros(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", per_punt)
        los = len(me.vertices) - len(np.unique(per_punt))
        uit[ob.name] = dict(driehoeken=sum(len(p.vertices) - 2 for p in me.polygons), open=int((per_rand == 1).sum()),
                            dubbel=int((per_rand > 2).sum()), los=int(los), bone=ob.get("bone"))
    return uit


if __name__ == "__main__":
    os.environ.setdefault("LV01_ENGINE", "CYCLES")
    werk = os.path.abspath(sys.argv[1])
    bpy.ops.wm.open_mainfile(filepath=os.path.join(werk, "basis.blend"))
    col = bouw()
    cijfers = telling(col)
    for naam, regel in cijfers.items():
        print(naam, json.dumps(regel))
    print("driehoeken samen:", sum(r["driehoeken"] for r in cijfers.values()))
    os.makedirs(os.path.join(werk, "uit", "laarzen"), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(werk, "uit", "laarzen.blend"), compress=True)
    if "--beelden" in sys.argv:
        import toon
        for aanzicht in ("A_voor", "A_achter", "A_links", "A_rechts"):
            toon.paneel(aanzicht, COLLECTIE, os.path.join(werk, "uit", "laarzen", aanzicht + ".jpg"), armature="Armature")
