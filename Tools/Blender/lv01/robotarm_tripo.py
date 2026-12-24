"""Maakt van de versmolten robotarm uit de Tripo-generatie een arm van starre delen die op Manny's botten scharniert.

Vertrekt van de ONVERVORMDE figuur (`LV01_T_ruw`), knipt de arm met vlakke sneden in delen, sluit elke snede af (rond een
gewricht als kogel of kom), en zet elk deel met een starre verplaatsing op zijn bot. De hand en de vingers krijgen er één
schaal bij, omdat Tripo's vingers anderhalve keer zo lang zijn als die van Manny. UV's en textures blijven.

Draaien (bpy als module, zonder venster):
    python robotarm_tripo.py <map arm-tripo> <lichaam_tripo_v1.blend> <basis.blend> [stap ...]      zonder stap: alles

Stappen, elke stap leest wat de vorige in <map>/werk zette:
    haal     één keer uit het grote bestand: onvervormde arm, versmolten arm op Manny, lichaam, materiaal; telt na
    bouw     knippen, afsluiten, plaatsen, nieuw metaal; schrijft werk/delen.npz en robotarm_tripo.json
    blend    robotarm_tripo_v1.blend, collectie LV01_robotarm_tripo, textures ingepakt
    standen  zet de delen in de standen van STANDEN (kopie van het skelet) en telt doorsnijdingen; cijfers.json
    beelden  Cycles-renders in beelden/ (los: beelden:rust, beelden:dichtbij, beelden:standen)

Ruimtes. Armruimte (alle constanten hieronder, in mm): oorsprong bij de schouder van het geplaatste Tripo-lichaam, +X langs
de arm naar de pols, -Y voor, -Z buiten. Bouwruimte: die van robotarm/armkit.py, dezelfde richtingen, op Manny's maat.
"""

import json
import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "robotarm")]

# ---------------------------------------------------------------- met het oog gekozen plekken (armruimte, mm)

ARM_VAN = (-0.1793, -0.0107, 1.4667)  # schouder en pols in de geplaatste ruimte (m): zij leggen de armruimte vast
ARM_TOT = (-0.4252, -0.0633, 1.0530)

# Schouder, in de geplaatste ruimte (m). De trommel van de kooi wordt aan de rompkant met drie vlakken afgeknot, zodat
# hij om S kan draaien zonder de grondplaat te raken: afstand (m) van S tot het rechte en de twee schuine vlakken.
SCHOUDER = (-0.170, -0.006, 1.462)
TROMMEL_RECHT, TROMMEL_BOVEN, TROMMEL_ONDER = 0.050, 0.050, 0.056
TROMMEL_TOP_Z = 1.5190  # hierboven zitten de tophaak en zijn voet: die blijven bij de grondplaat
# Hoeken die bij arm vooruit en arm zijwaarts de plaat raken. VOOR dieper dan 0.070 zaagt de voorste zuiger door; de hoek
# die bij arm vooruit onder de haakplank draait, valt niet weg te snijden: daar zit de voorste lamp.
TROMMEL_VOOR, TROMMEL_ZIJ = ((0.69, -0.63, -0.35), 0.070), ((0.58, 0.02, 0.82), 0.056)
HAAK_Z, HAAK_X = 1.5205, -0.1115  # haak: boven dit vlak, en buiten Tripo's eigen snede met het lichaam
HAAK_OP = 0.009  # zoveel hoger gezet, vrij van de kooi

# De twee lampen op de kooi (armruimte): midden van het glas, twee assen in het glasvlak, halve assen van de ellips.
LAMPEN = {
    "voor": ((43.59, -44.79, -23.61), (0.5057, 0.5763, -0.6420), (0.8290, -0.1185, 0.5466), (12.6, 14.2)),
    "achter": ((44.15, 33.14, -28.31), (-0.3874, 0.7032, 0.5962), (0.8955, 0.1336, 0.4245), (12.4, 13.5)),
}

# Elleboog. De snede ligt tussen klem 1 (x 200..232) en klem 2 (x 293..340). Het scharnier ligt voor het midden van de
# arm: alleen zo kan hij 130 graden dicht zonder dat de twee klemmen elkaar raken.
ELLEBOOG_SNEDE = 258.0
ELLEBOOG_BOVEN = (277.7, -31.0, 15.0)  # het scharnierpunt gezien vanaf de bovenarm
NAAF_VRIJ = 21.5  # rond de naaf blijven de buizen zo ver weg

# Pols. De polsklem (x 462..498) draait mee met de onderarmtwist: snede erboven door de vier buizen.
TWIST_SNEDE = 457.0
KLEM_EIND = ((-45, 494.0), (-25, 498.0), (0, 499.5), (25, 495.5), (45, 489.0))  # (y, x): de klem loopt bol
POLS = (521.4, 0.5, 0.0)

# Hand: schaal langs, dwars en in de diepte, en het punt van de Tripo-hand dat op Manny's polsgewricht komt.
HAND_NUL_X = 475.0
HAND_VRIJ = 6.2  # zo ver voorbij de polsklem begint de hand; dichterbij blijven er dunne schillen van de klem aan zitten
MIDDENHAND = (528.0, 556.0)  # het gladde stuk van de middenhandbuizen: hier wordt de hand per vinger op maat gebracht
HAND_SCHAAL = (0.78, 0.76, 0.78)
DUIMSCHIJF = ((545.0, -36.0, 26.0), (0.27, -0.70, 0.66), 6.0)  # punt, richting, snede: de duim zit bij Manny lager
TWEEDE_DUIM = ((540.0, 33.0, 28.0), (0.05, 0.66, 0.75), 6.0)  # Tripo gaf de hand twee duimen: deze gaat eraf

# Kogels in de vingers: (x, y, z, straal), met een kogelpassing gevonden. knokkel, midden, top; laatste is de vingertop.
VINGERS = {
    "index": ((597.9, -35.5, 15.3, 16.3), (658.6, -38.8, 24.5, 15.5), (701.6, -31.4, 41.5, 11.5), (722, -19, 60)),
    "middle": ((601.3, -5.0, -10.6, 17.7), (663.1, -4.1, -7.5, 16.3), (707.2, 0.3, 4.7, 11.6), (731, 6, 22)),
    "ring": ((600.0, 32.1, -11.2, 18.1), (659.7, 42.1, -9.2, 15.9), (703.9, 46.0, 3.6, 11.7), (729, 45, 18)),
    "pinky": ((588.0, 54.9, 16.2, 15.7), (647.0, 69.8, 27.1, 15.4), (691.8, 69.9, 45.3, 11.1), (715, 62, 60)),
}
VINGERSCHAAL = {"index": 0.64, "middle": 0.62, "ring": 0.62, "pinky": 0.60, "thumb": 0.78}
KNOKKEL_SNEDE = 0.62  # snede tussen knokkel van hand en vinger, in kogelstralen vóór het midden van de vingerkogel
# Ondiepe deuken waar twee delen elkaar net raakten (punt in het handsegment, straal, diepte): duim in rust, ringvinger in een vuist.
DEUK_DUIM, DEUK_PINK = ((31.0, 6.8, 34.0), 7.0, 1.4), ((89.0, 18.0, -25.0), 11.0, 1.4)
PINK_STOMP = 24.0  # zo ver voorbij de knokkel wordt de pink afgezaagd
DUIM = ((545.0, -36.0, 26.0, 13.0), (558.7, -71.4, 60.3, 14.5), (575.5, -73.0, 77.0, 8.2), (604, -73, 88))

# Kabel van de schouder naar de batterij.
KABEL_TOP = 1340.0  # hoogte in de rustpose (mm)
KABEL_DIK = 0.0072
SPLEET_TOP, SPLEET_ONDER = 1350.0, 1246.0  # onder het ronde gat loopt een spleet waar de kabel zat: daar komt een band
ROMPBOT = "spine_04"  # zijband en kabel liggen op de ribben: aan het sleutelbeen zouden ze bij een geheven arm wegzwaaien
PLAAT_RAND = 9.0  # zo veel ruimer dan het gat is de grondplaat (mm)

MM = 0.001


# ---------------------------------------------------------------- mesh in numpy

class Mesh:
    """Gelaste punten, driehoeken, UV per hoek, normaal per punt; groep 0 is Tripo, elke andere groep is nieuw vlak."""

    teller = 1

    def __init__(self, co, tri, uv=None, nrm=None, grp=None):
        self.co = np.asarray(co, float)
        self.tri = np.asarray(tri, np.int64).reshape(-1, 3)
        self.uv = np.zeros((len(self.tri), 3, 2)) if uv is None else uv
        self.nrm = np.zeros_like(self.co) if nrm is None else nrm
        self.grp = np.ones(len(self.tri), np.int64) if grp is None else grp

    def kies(self, m):
        pt, idx = np.unique(self.tri[m].ravel(), return_inverse=True)
        return Mesh(self.co[pt], idx.reshape(-1, 3), self.uv[m], self.nrm[pt], self.grp[m])

    def zet(self, R, t):
        """p -> R p + t; R mag een schaal bevatten."""
        N = self.nrm @ np.linalg.inv(R)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)
        tri = self.tri if np.linalg.det(R) > 0 else self.tri[:, ::-1]
        return Mesh(self.co @ np.asarray(R).T + t, tri, self.uv, N, self.grp)

    @staticmethod
    def nieuw_nummer():
        Mesh.teller += 1
        return Mesh.teller


def samen(*ms):
    n, co, tri = 0, [], []
    for m in ms:
        co.append(m.co)
        tri.append(m.tri + n)
        n += len(m.co)
    return Mesh(np.concatenate(co), np.concatenate(tri), *(np.concatenate([getattr(m, k) for m in ms]) for k in ("uv", "nrm", "grp")))


def eenheid(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def dwars(n):
    r = eenheid(np.cross(n, [0.0, 0.0, 1.0] if abs(n[2]) < 0.8 else [0.0, 1.0, 0.0]))
    return r, np.cross(n, r)


def _binnen(p, a, b, stuk=2000):
    """Even-oneven: ligt punt p (2D) binnen de lussen met lijnstukken a-b?"""
    uit = np.empty(len(p), bool)
    for i in range(0, len(p), stuk):
        q = p[i : i + stuk, None]
        k = (a[None, :, 1] > q[:, :, 1]) != (b[None, :, 1] > q[:, :, 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            x = a[None, :, 0] + (q[:, :, 1] - a[None, :, 1]) / (b - a)[None, :, 1] * (b - a)[None, :, 0]
        uit[i : i + stuk] = (k & (q[:, :, 0] < x)).sum(1) % 2 == 1
    return uit


def _afstand(p, a, b, stuk=1500):
    uit = np.empty(len(p))
    ab = b - a
    L = np.maximum((ab * ab).sum(1), 1e-12)
    for i in range(0, len(p), stuk):
        d = p[i : i + stuk, None] - a[None]
        t = np.clip((d * ab[None]).sum(2) / L, 0, 1)
        uit[i : i + stuk] = np.sqrt(((d - t[:, :, None] * ab[None]) ** 2).sum(2).min(1))
    return uit


def knip(M, n, d, bol=None, speling=0.0, relief=None):
    """Houdt n.p <= d over en sluit de snede af. Met `relief(punten)` ligt het snijvlak per plek d + relief ver.

    bol = (midden, straal): de afsluiting volgt die bol. Bolt hij naar de weggeknipte kant, dan wordt het een kogel, anders
    een kom; bij de kom telt `speling` op bij de straal. Een lijst bollen mag ook. Zonder bol volgt de afsluiting het snijvlak.
    """
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt

    n = eenheid(n)
    diep = (lambda q: d + relief(q)) if relief else (lambda q: np.full(len(q), float(d)))
    f = diep(M.co) - M.co @ n
    f[np.abs(f) < 1e-7] = 1e-7
    in_ = f > 0
    tel = in_[M.tri].sum(1)
    heel = M.kies(tel == 3) if (tel == 3).any() else None
    snij = np.where((tel == 1) | (tel == 2))[0]
    if heel is None:
        raise ValueError("snede houdt niets over")
    if not len(snij):
        return heel
    # draai elke gesneden driehoek zo dat het punt dat alleen staat vooraan komt
    T, U = M.tri[snij], M.uv[snij]
    alleen = np.where(tel[snij] == 1, in_[T].argmax(1), (~in_[T]).argmax(1))
    vol = (alleen[:, None] + np.arange(3)) % 3
    rij = np.arange(len(T))[:, None]
    T, U = T[rij, vol], U[rij, vol]
    nv = len(M.co)

    def kruis(i, j):
        a, b = T[:, i], T[:, j]
        k, idx = np.unique(np.minimum(a, b) * nv + np.maximum(a, b), return_inverse=True)
        t = f[a] / (f[a] - f[b])
        return k, idx, U[:, i] * (1 - t)[:, None] + U[:, j] * t[:, None]

    k1, i1, u1 = kruis(0, 1)
    k2, i2, u2 = kruis(0, 2)
    alle, weer = np.unique(np.concatenate([k1, k2]), return_inverse=True)
    a, b = alle // nv, alle % nv
    t = (f[a] / (f[a] - f[b]))[:, None]
    nco = M.co[a] * (1 - t) + M.co[b] * t
    nn = M.nrm[a] * (1 - t) + M.nrm[b] * t
    p1, p2 = nv + weer[: len(k1)][i1], nv + weer[len(k1) :][i2]
    een = tel[snij] == 1
    g = M.grp[snij]
    tri = np.concatenate([np.stack([T[een, 0], p1[een], p2[een]], 1), np.stack([p1[~een], T[~een, 1], T[~een, 2]], 1), np.stack([p1[~een], T[~een, 2], p2[~een]], 1)])
    uv = np.concatenate([np.stack([U[een, 0], u1[een], u2[een]], 1), np.stack([u1[~een], U[~een, 1], U[~een, 2]], 1), np.stack([u1[~een], U[~een, 2], u2[~een]], 1)])
    grp = np.concatenate([g[een], g[~een], g[~een]])
    co = np.concatenate([M.co, nco])
    nrm = np.concatenate([M.nrm, nn])
    # afsluiting
    r, u = dwars(n)
    vlak = np.stack([nco @ r, nco @ u], 1)
    e = np.unique(np.sort(np.stack([p1 - nv, p2 - nv], 1), axis=1), axis=0)
    e = e[e[:, 0] != e[:, 1]]
    A, B = vlak[e[:, 0]], vlak[e[:, 1]]
    extra = np.empty((0, 2))
    if bol is not None or relief is not None:
        stap = 1.6 if np.ptp(vlak[:, 0]) > 0.5 else 0.0016
        lo, hi = vlak.min(0), vlak.max(0)
        X, Y = np.meshgrid(np.arange(lo[0], hi[0], stap), np.arange(lo[1], hi[1], stap * 0.866))
        X[1::2] += stap / 2
        extra = np.stack([X.ravel(), Y.ravel()], 1)
        extra = extra[_binnen(extra, A, B)]
        extra = extra[_afstand(extra, A, B) > stap * 0.45]
    schaal = 1.0 if np.ptp(vlak[:, 0]) > 0.5 else 1000.0  # de driehoeksverdeling rekent in enkele precisie: liefst in mm
    midden = vlak.mean(0)
    pts = np.concatenate([vlak, extra])
    uv2, _, ft, ov, _, _ = delaunay_2d_cdt([Vector(q) for q in ((pts - midden) * schaal).tolist()], e.tolist(), [], 0, 1e-5)
    ft = np.array(ft, np.int64)
    waar = np.array([o[0] if o else -1 for o in ov])
    P2 = np.array([list(q) for q in uv2]) / schaal + midden
    m = waar >= 0
    P2[m] = pts[waar[m]]
    zwaar = P2[ft].mean(1)
    ft = ft[_binnen(zwaar, A, B)]
    P3 = P2[:, :1] * r + P2[:, 1:] * u
    D3 = diep(P3)
    P3 = P3 + D3[:, None] * n
    m = (waar >= 0) & (waar < len(nco))
    P3[m] = nco[waar[m]]
    if bol is not None:
        hoog, kom = np.zeros(len(P3)), False
        for c, straal in [bol] if not isinstance(bol, list) else bol:
            c = np.asarray(c, float)
            h = D3 - c @ n  # het snijvlak ligt h voorbij het midden van de bol
            kom = h.mean() < 0 if not isinstance(bol, list) else True
            R = straal + (speling if kom else 0.0)
            rho2 = ((P2 - [c @ r, c @ u]) ** 2).sum(1)
            w = np.sqrt(np.maximum(R * R - rho2, 0.0)) * (-1 if kom else 1) - h
            w[rho2 >= R * R] = 0.0
            hoog = np.minimum(hoog, w) if kom else np.maximum(hoog, w)
        rand = np.where(m, 0.0, np.clip(_afstand(P2, A, B) / (stap * 0.9), 0, 1))
        P3 = P3 + (hoog * rand)[:, None] * n
    # de rand deelt zijn punten met de mesh; de binnenpunten zijn nieuw
    nieuw = np.where(m, nv + waar, -1)
    los = np.where(~m)[0]
    nieuw[los] = len(co) + np.arange(len(los))
    kap = nieuw[ft]
    kn = np.cross(P3[ft[:, 1]] - P3[ft[:, 0]], P3[ft[:, 2]] - P3[ft[:, 0]]) @ n
    kap[kn < 0] = kap[kn < 0][:, ::-1]
    kap = kap[(kap[:, 0] != kap[:, 1]) & (kap[:, 1] != kap[:, 2]) & (kap[:, 0] != kap[:, 2])]
    co = np.concatenate([co, P3[los]])
    nrm = np.concatenate([nrm, np.tile(n, (len(los), 1))])
    binnen = tel == 3
    uit = Mesh(co, np.concatenate([M.tri[binnen], tri, kap]), np.concatenate([M.uv[binnen], uv, np.zeros((len(kap), 3, 2))]), nrm,
               np.concatenate([M.grp[binnen], grp, np.full(len(kap), Mesh.nieuw_nummer())]))
    return uit.kies(np.ones(len(uit.tri), bool))


def stukken(M):
    """Nummer van het samenhangende stuk per driehoek."""
    from lichaam_tripo import eilanden

    return eilanden(M.tri, len(M.co))[M.tri[:, 0]]


def houd(M, test=None, klein=150):
    """Houdt de stukken over met genoeg driehoeken waarvoor test(punten) waar is."""
    lab = stukken(M)
    num, inv, tel = np.unique(lab, return_inverse=True, return_counts=True)
    goed = tel >= klein
    if test is not None:
        for i in np.where(goed)[0]:
            goed[i] = test(M.co[np.unique(M.tri[inv == i])])
    return M.kies(goed[inv])


def open_randen(M):
    k = np.round(M.co * (1e4 if np.ptp(M.co[:, 0]) > 5 else 1e7)).astype(np.int64)
    _, num = np.unique(k, axis=0, return_inverse=True)
    t = num.ravel()[M.tri]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    _, tel = np.unique(e, axis=0, return_counts=True)
    return int((tel % 2 == 1).sum())


# ---------------------------------------------------------------- nieuw metaal

def draaivorm(profiel, n=48, van=(0, 0, 0), langs=(1, 0, 0)):
    """Gedraaid deel: profiel [(straal, hoogte)] langs een as; elke knik blijft scherp. Begin en eind op straal 0."""
    k = eenheid(langs)
    r, u = dwars(k)
    h = np.arange(n) * 2 * math.pi / n
    ring = np.cos(h)[:, None] * r + np.sin(h)[:, None] * u
    delen = []
    for (r0, z0), (r1, z1) in zip(profiel[:-1], profiel[1:]):
        a, b = ring * r0 + k * z0, ring * r1 + k * z1
        i = np.arange(n)
        j = (i + 1) % n
        tri = []
        if r1 > 1e-9:
            tri.append(np.stack([i, j, j + n], 1))
            tri.append(np.stack([i, j + n, i + n], 1))
            if r0 <= 1e-9:
                tri = [np.stack([i, j + n, i + n], 1)]
        else:
            tri.append(np.stack([i, j, i + n], 1))
        delen.append(Mesh(np.concatenate([a, b]) + van, np.concatenate(tri), grp=np.full(sum(map(len, tri)), Mesh.nieuw_nummer())))
    return samen(*delen)


def kogel(c, r, n=40, m=20):
    """Een bol, als één gladde groep."""
    prof = [(r * math.sin(math.pi * i / m), -r * math.cos(math.pi * i / m)) for i in range(m + 1)]
    prof[0], prof[-1] = (0.0, -r), (0.0, r)
    M = draaivorm(prof, n, c, (0, 0, 1))
    M.grp[:] = Mesh.nieuw_nummer()
    return M


def staaf(a, b, r, n=32, rand=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    s = min(r * 0.18, L * 0.2) if rand is None else rand
    return draaivorm([(0, 0), (r - s, 0), (r, s), (r, L - s), (r - s, L), (0, L)], n, a, b - a)


def moer(c, langs, r, h):
    """Zeskante moer met een bolle bout erop."""
    k = eenheid(langs)
    M = draaivorm([(0, 0), (r, 0), (r, h * 0.8), (r * 0.86, h), (0, h)], 6, c, k)
    for g in np.unique(M.grp):  # zes vlakke kanten
        i = np.where(M.grp == g)[0]
        N = np.cross(M.co[M.tri[i, 1]] - M.co[M.tri[i, 0]], M.co[M.tri[i, 2]] - M.co[M.tri[i, 0]])
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)
        _, inv = np.unique(N.round(2), axis=0, return_inverse=True)
        M.grp[i] = [g * 1000 + v for v in inv.ravel()]
    q = r * 0.55
    kop = [(q, 0), (q, h * 0.25)] + [(q * math.cos(a), h * 0.25 + q * 0.6 * math.sin(a)) for a in np.linspace(0.3, math.pi / 2, 5)]
    kop[-1] = (0.0, kop[-1][1])
    return samen(M, draaivorm([(0, 0)] + kop, 20, np.asarray(c) + k * h, k))


def plaat(rand2, z0, z1, assen, van, schuin=None):
    """Vlakke plaat uit een gesloten omtrek (2D, tegen de klok in), van z0 tot z1 langs de derde as, met afschuining."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon

    p = np.asarray(rand2, float)
    opp = (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum()
    if opp < 0:
        p = p[::-1]
    s = schuin if schuin is not None else (z1 - z0) * 0.2
    d = np.roll(p, -1, 0) - p
    nrm = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
    mid = nrm + np.roll(nrm, 1, 0)
    mid /= np.maximum((mid * mid).sum(1, keepdims=True), 0.3) / 2
    q = p - mid * s
    lagen = [(q, z0), (p, z0 + s), (p, z1 - s), (q, z1)]
    n = len(p)
    E = np.stack([np.asarray(a, float) for a in assen])
    vol = lambda w, z: np.column_stack([w, np.full(n, z)]) @ E + van
    i = np.arange(n)
    j = (i + 1) % n
    delen = []
    for (a, za), (b, zb) in zip(lagen[:-1], lagen[1:]):
        t = np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1)])
        delen.append(Mesh(np.concatenate([vol(a, za), vol(b, zb)]), t, grp=np.full(len(t), Mesh.nieuw_nummer())))
    t = np.array(tessellate_polygon([[Vector((*v, 0)) for v in q.tolist()]]))
    a = q[t]
    v, w = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
    om = v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0] < 0
    t[om] = t[om][:, ::-1]
    delen.append(Mesh(vol(q, z1), t, grp=np.full(len(t), Mesh.nieuw_nummer())))
    delen.append(Mesh(vol(q, z0), t[:, ::-1], grp=np.full(len(t), Mesh.nieuw_nummer())))
    M = samen(*delen)
    return M if np.linalg.det(E) > 0 else Mesh(M.co, M.tri[:, ::-1], M.uv, M.nrm, M.grp)


def ovaal(a, b, n=64, c=(0, 0)):
    h = np.arange(n) * 2 * math.pi / n
    return np.stack([c[0] + a * np.cos(h), c[1] + b * np.sin(h)], 1)


def boog(r, van, tot, n=24):
    h = np.radians(np.linspace(van, tot, n))
    return np.stack([r * np.cos(h), r * np.sin(h)], 1)


# ---------------------------------------------------------------- bestanden

class Paden:
    def __init__(self, uit, lichaam, basis):
        self.uit, self.lichaam, self.basis = uit, lichaam, basis
        self.werk, self.beelden = os.path.join(uit, "werk"), os.path.join(uit, "beelden")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)
        self.blend = os.path.join(uit, "robotarm_tripo_v1.blend")

    def w(self, naam):
        return os.path.join(self.werk, naam)

    def cijfers(self, **deel):
        f = os.path.join(self.uit, "cijfers.json")
        alles = json.load(open(f, encoding="utf-8")) if os.path.isfile(f) else {}
        alles.update(deel)
        json.dump(alles, open(f, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        return alles


def _haal(verz, veld, breedte, soort):
    a = np.empty(len(verz) * breedte, soort)
    verz.foreach_get(veld, a)
    return a.reshape(-1, breedte) if breedte > 1 else a


def stap_haal(p):
    """Leest het grote bestand één keer. De topologie van de arm is voor en na de vervorming dezelfde: hier nageteld."""
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.lichaam)
    lees = {}
    for n in ("LV01_T_lichaam", "LV01_T_robotarm", "LV01_T_ruw"):
        me = bpy.data.objects[n].data
        lees[n] = (_haal(me.vertices, "co", 3, np.float32), _haal(me.loops, "vertex_index", 1, np.int32).reshape(-1, 3),
                   _haal(me.uv_layers[0].data, "uv", 2, np.float32).reshape(-1, 3, 2))
    deel = np.load(os.path.join(os.path.dirname(os.path.dirname(p.lichaam)), "werk", "stappen", "deel.npy")) == 2
    co, tri, uv = lees["LV01_T_ruw"]
    a = lees["LV01_T_robotarm"]
    klopt = int(deel.sum()) == len(a[1]) and np.array_equal(uv[deel], a[2])
    print("topologie voor en na gelijk:", klopt, int(deel.sum()), len(a[1]))
    if not klopt:
        raise SystemExit("de arm voor en na de vervorming heeft niet dezelfde driehoeken")
    np.savez(p.w("arm_ruw.npz"), co=co, tri=tri[deel], uv=uv[deel])
    for n in ("LV01_T_lichaam", "LV01_T_robotarm"):
        np.savez(p.w(n + ".npz"), co=lees[n][0], tri=lees[n][1], uv=lees[n][2])
    mat = bpy.data.objects["LV01_T_robotarm"].data.materials[0]
    mat.name, mat.use_fake_user = "LV01_T_tripo", True
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    bpy.ops.wm.save_as_mainfile(filepath=p.w("mat.blend"))
    bpy.ops.wm.open_mainfile(filepath=p.basis)
    A = bpy.data.objects["Armature"]
    botten = {b.name: {"ouder": b.parent.name if b.parent else None, "M": [list(r) for r in A.matrix_world @ b.matrix_local]} for b in A.data.bones}
    json.dump(botten, open(p.w("botten.json"), "w"))
    p.cijfers(topologie={"driehoeken_ruw": int(deel.sum()), "driehoeken_vervormd": len(a[1]), "uv_per_hoek_gelijk": True})


# ---------------------------------------------------------------- bouwen

def armruimte():
    s, w = np.array(ARM_VAN), np.array(ARM_TOT)
    x = eenheid(w - s)
    y = np.array([0.0, 1.0, 0.0])
    y = eenheid(y - (y @ x) * x)
    return np.stack([x, y, np.cross(x, y)]), s


def stand(van, naar, lengte=None):
    """Draaiing die de lijn van-naar op +X legt en +Y zo veel mogelijk houdt; geeft (R, t) met R van + t = 0."""
    x = eenheid(np.subtract(naar, van))
    z = eenheid(np.cross(x, [0.0, 1.0, 0.0]))
    R = np.stack([x, np.cross(z, x), z])
    return R, -R @ np.asarray(van, float)


def rek(M, a, b, extra):
    """Verlengt (of verkort) langs X alleen het stuk tussen a en b; wat erbuiten ligt, schuift star op."""
    x = M.co[:, 0]
    M.co[:, 0] = x + extra * np.clip((x - a) / (b - a), 0, 1)
    return M


def kogelsnede(M, c, r, richting, h, speling):
    """Snede tussen twee kootjes rond een kogel: (deel vóór de snede, deel erna)."""
    n = eenheid(richting)
    d = np.asarray(c) @ n + h
    return knip(M, n, d, (c, r), speling), knip(M, -n, -d, (c, r), speling)


def pen_as(V, c, r, langs):
    """As van de scharnierpen: de twee knoppen die aan weerszijden uit de kogel steken."""
    q = V - c
    d = np.linalg.norm(q, axis=1)
    q = q[(d > r + 0.9) & (d < r + 4.5) & (np.abs(q @ langs) < 0.45 * r)]
    if len(q) < 30:
        return None
    w, v = np.linalg.eigh(q.T @ q)
    a = v[:, 2] - (v[:, 2] @ langs) * langs
    return eenheid(a)


def stap_bouw(p):
    import armkit
    from lichaam_tripo import las, normalen

    z = np.load(p.w("arm_ruw.npz"))
    R0, s0 = armruimte()
    num, eerste = las(z["co"])
    co = (z["co"][eerste].astype(float) - s0) @ R0.T * 1000.0  # armruimte in mm
    tri = num[z["tri"]]
    bron = Mesh(co, tri, z["uv"].astype(float), normalen(co, tri), np.zeros(len(tri), np.int64)).kies(np.ones(len(tri), bool))
    w2a = lambda q: R0 @ (np.asarray(q, float) - s0) * 1000.0
    rv = lambda v: R0 @ np.asarray(v, float)
    X, Y, Z = np.eye(3)
    delen, scharnier, rekmaat = {}, {}, {}
    G = {b: np.array(armkit.seg(b)) for b in armkit.BOTTEN}  # segment -> bouwruimte (m)
    F = {b: np.array(armkit.F(b)) @ np.linalg.inv(np.array(armkit.G(b))) for b in armkit.BOTTEN}  # bouw -> rustpose
    F["lowerarm_twist_01_r"] = F["lowerarm_r"]

    def erbij(naam, bot, M, R, t, ruimte="bouw", ankers=None, soort="metaal"):
        """R, t: van de ruimte van M naar bouwruimte in mm (of naar het segment van het bot)."""
        M = M.zet(np.asarray(R, float) * MM, np.asarray(t, float) * MM)
        if ruimte == "segment":
            M = M.zet(G[bot][:3, :3], G[bot][:3, 3])
        if ruimte != "wereld":
            M = M.zet(F[bot][:3, :3], F[bot][:3, 3])
        delen[naam] = {"bot": bot, "M": M, "soort": soort}
        return M

    # ------------ bovenarm en schouder
    S = w2a(SCHOUDER)
    E = np.array(ELLEBOOG_BOVEN)
    lengte = armkit.oorsprong("lowerarm_r").x * 1000
    E[0] = S[0] + math.sqrt(lengte**2 - (E[1] - S[1]) ** 2 - (E[2] - S[2]) ** 2)
    Rb, tb = stand(S, E)
    halve = lambda q: np.sqrt(np.maximum(NAAF_VRIJ**2 - (q[:, 1] - E[1]) ** 2, 0.0))
    boven = houd(knip(bron, X, ELLEBOOG_SNEDE, relief=lambda q: np.minimum(0.0, E[0] - halve(q) - ELLEBOOG_SNEDE)), klein=400)
    wv = {"recht": ((1, 0, 0), TROMMEL_RECHT), "boven": ((1, 0, 1), TROMMEL_BOVEN), "onder": ((1, 0, -1), TROMMEL_ONDER),
          "voor": TROMMEL_VOOR, "zij": TROMMEL_ZIJ}
    kooi = knip(boven, rv((0, 0, 1)), rv((0, 0, 1)) @ w2a((0, 0, TROMMEL_TOP_Z)))
    for n, afst in wv.values():
        n = rv(eenheid(n))
        # voorbij de kooi (70 mm langs de arm) wijkt het vlak naar buiten: klem 1 blijft heel
        kooi = knip(kooi, n, n @ S + afst * 1000, relief=lambda q: 3.0 * np.maximum(q[:, 0] - S[0] - 70.0, 0.0))
    kooi = houd(kooi, lambda q: np.ptp(q[:, 0]) > 12 and q[:, 2].max() < 110, 300)  # zonder de kabel
    glas = {}
    for naam, (c, u, v, (ra, rb)) in LAMPEN.items():
        q, u, v = kooi.co[kooi.tri], np.array(u), np.array(v)
        d, n = q.mean(1) - c, np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        naar = np.cross(u, v)
        naar = naar if naar[2] < 0 else -naar  # -Z is buiten
        glas[naam] = (kooi.grp == 0) & ((d @ u / ra) ** 2 + (d @ v / rb) ** 2 < 1) & (np.abs(d @ naar - 14) < 14) & (n @ naar > 0)
    np.savez(p.w("lampen.npz"), **glas)
    erbij("bovenarm", "upperarm_r", kooi, Rb, tb)
    Zc = E[2]
    def schot(x0, x1, kant):
        h = np.concatenate([boog(8, a, a + 90, 7) + m for a, m in ((0, (33, 29)), (90, (18, 29)), (180, (18, -12)), (270, (33, -12)))])
        plek = X * (x1 if kant > 0 else x0)
        return samen(plaat(h, x0, x1, (Y, Z, X), (0, 0, 0), 0.7), moer(plek + [0, 26, 12], X * kant, 7.0, 4.0), moer(plek + [0, 35, 31], X * kant, 3.2, 2.0),
                     moer(plek + [0, 35, -13], X * kant, 3.2, 2.0), moer(plek + [0, 17, 31], X * kant, 3.2, 2.0))

    # vork: twee wangen langs de voorste buis, van klem 1 tot de pen
    for i, (a, b) in enumerate(((-15.6, -11.2), (11.2, 15.6)), 1):
        om = np.concatenate([boog(15, -90, 90, 20), [(-30, 15), (-50, 19), (-50, -4), (-30, -5)]])
        wang = plaat(om, a, b, (X, Y, Z), (0, 0, 0), 0.9)
        las_ = [moer((-36, 4, b if b > 0 else a), Z * np.sign(b), 4.0, 2.2)]
        erbij(f"elleboog_wang_{i}", "upperarm_r", samen(wang, *las_), np.eye(3), (lengte, 0, 0))
    erbij("elleboog_schot_boven", "upperarm_r", schot(ELLEBOOG_SNEDE - 2.5, ELLEBOOG_SNEDE + 1.5, 1), Rb, tb)
    # schotten: dichte platen waar de achterste buizen op eindigen
    pen = samen(staaf((0, 0, -19), (0, 0, 19), 6.2), staaf((0, 0, 15.8), (0, 0, 18.6), 11.5), staaf((0, 0, -18.6), (0, 0, -15.8), 11.5),
                moer((0, 0, 18.6), Z, 8.6, 5.0), moer((0, 0, -18.6), -Z, 8.6, 5.0))
    erbij("elleboog_pen", "upperarm_r", pen, np.eye(3), (lengte, 0, 0))

    # ------------ onderarm
    W = np.array(POLS)
    klemrand = lambda q: np.interp(q[:, 1], *np.array(KLEM_EIND).T)
    L2 = (armkit.oorsprong("hand_r").x - armkit.oorsprong("lowerarm_r").x) * 1000
    E2 = np.array([0.0, E[1], E[2]])
    E2[0] = W[0] - math.sqrt(L2**2 - (E2[1] - W[1]) ** 2 - (E2[2] - W[2]) ** 2)
    Ro, to = stand(E2, W)
    to = to + [lengte, 0, 0]
    onder = knip(knip(bron, X, 0.0, relief=klemrand), -X, -ELLEBOOG_SNEDE, relief=lambda q: np.minimum(0.0, ELLEBOOG_SNEDE - E2[0] - halve(q)))
    onder = houd(onder, lambda q: q[:, 0].max() > 300, 400)
    nt = eenheid(W - E2)  # haaks op de as waar de twist om draait, anders loopt de krans aan
    dt = nt @ (E2 + nt * (TWIST_SNEDE - E2[0]) / nt[0])
    arm = houd(knip(onder, nt, dt - 0.6), klein=300)
    klem = houd(knip(onder, -nt, -(dt + 0.6)), klein=300)
    erbij("onderarm", "lowerarm_r", arm, Ro, to)
    erbij("elleboog_schot_onder", "lowerarm_r", schot(ELLEBOOG_SNEDE - 1.5, ELLEBOOG_SNEDE + 2.5, -1), Ro, to)
    # naaf met een getande sector: vult de achterkant van de elleboog en blijft bij het strekken onder de bovenarm
    tand = []
    for i, h in enumerate(np.linspace(38, 126, 48)):
        tand.append((np.array([math.cos(math.radians(h)), math.sin(math.radians(h))]) * (36.5 if i % 4 < 2 else 33.0)).tolist())
    om = np.concatenate([boog(19.5, 170, 360, 30), [(19.5, 6), (24, 14)], tand, [(-13, 13)]])
    naaf = [plaat(om, -4.0, 4.0, (X, Y, Z), (0, 0, 0), 0.9), staaf((0, 0, -10.4), (0, 0, 10.4), 19.0, 48),
            staaf((6, 10, 0), (40, 12.5, 0), 7.5)]
    erbij("elleboog_naaf", "lowerarm_r", samen(*naaf), np.eye(3), (lengte, 0, 0))
    # draaikrans boven de polsklem
    q = klem.co[klem.co @ nt < dt + 0.7]
    mid = (q.min(0) + q.max(0)) / 2
    yt = eenheid(Y - (Y @ nt) * nt)
    vlakT = lambda a, b, x0, x1: plaat(ovaal(a, b, 72), x0, x1, (yt, np.cross(nt, yt), nt), mid + (dt - mid @ nt) * nt, 0.7)
    erbij("draaikrans_onderarm", "lowerarm_r", vlakT(38.5, 27, -5.0, -0.4), Ro, to)
    klemdeel = samen(klem, vlakT(38.5, 27, 0.4, 5.0))
    erbij("polsdeel", "lowerarm_twist_01_r", klemdeel, Ro, to)
    eind = KLEM_EIND[2][1] - W[0]
    hals = samen(draaivorm([(0, eind - 4), (22, eind - 4), (22, eind + 1.5), (15, eind + 4.0), (9.0, eind + 7.5), (7.5, eind + 12), (7.5, 0), (0, 0)], 48),
                 kogel((0, 0, 0), 12.0))
    erbij("pols_kogel", "lowerarm_twist_01_r", hals, np.eye(3), (lengte + L2, 0, 0))

    # ------------ hand
    kop = {v: np.array(((armkit.seg("hand_r").inverted() @ armkit.oorsprong(v + "_01_r")) * 1000)[:]) for v in ("index", "middle", "ring", "pinky")}
    sx, sy, sz = HAND_SCHAAL
    A3 = np.array([[sx, 0, 0], [0, 0, sz], [0, -sy, 0]])  # langs, palmkant, duimkant
    P = np.array([A3 @ (np.array(VINGERS[v][0][:3]) - [HAND_NUL_X, 0, 0]) for v in ("index", "middle", "ring")])
    Q = np.array([kop[v] for v in ("index", "middle", "ring")])
    a, b = P[:, 1:] - P[:, 1:].mean(0), Q[:, 1:] - Q[:, 1:].mean(0)
    rol = math.atan2((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum(), (a * b).sum())
    c_, s_ = math.cos(rol), math.sin(rol)
    Rh = np.array([[1, 0, 0], [0, c_, -s_], [0, s_, c_]]) @ A3
    th = Q.mean(0) - np.array([Rh @ np.array(VINGERS[v][0][:3]) for v in ("index", "middle", "ring")]).mean(0)
    th[0] = -sx * HAND_NUL_X
    V = bron.co
    # Eén snede door de vier knokkels: per vinger op zijn eigen hoogte, daartussen vloeiend.
    ry = np.array([VINGERS[v][0][1] for v in VINGERS])
    rx = np.array([VINGERS[v][0][0] - KNOKKEL_SNEDE * VINGERS[v][0][3] for v in VINGERS])
    trap = lambda q: np.interp(q[:, 1], np.ravel([[y - 9, y + 9] for y in ry]), np.repeat(rx, 2))
    kommen = [(np.array(VINGERS[v][0][:3]), VINGERS[v][0][3]) for v in VINGERS]
    hand = knip(houd(knip(bron, -X, 0.0, relief=lambda q: -klemrand(q) - HAND_VRIJ), klein=300), X, 0.0, kommen, 1.0, trap)
    vingers = houd(knip(bron, -X, 0.0, relief=lambda q: -trap(q)), klein=300)
    vinger = {}
    for v, ballen in VINGERS.items():
        c1, c2 = np.array(ballen[0][:3]), np.array(ballen[1][:3])
        ding = vingers
        for w, buur in VINGERS.items():  # waar twee knokkels elkaar raken: het vlak er middenin
            if abs(list(VINGERS).index(w) - list(VINGERS).index(v)) == 1:
                q = np.array(buur[0][:3])
                m1, m2 = (c1 + q) / 2, (c2 + np.array(buur[1][:3])) / 2
                as_ = eenheid(m2 - m1)
                nb = (q - c1) - ((q - c1) @ as_) * as_
                nb = eenheid(nb)
                ding = knip(ding, nb, nb @ m1)
        lab = stukken(ding)
        dicht = np.linalg.norm(ding.co[ding.tri[:, 0]] - (c1 + c2) / 2, axis=1)
        ding = ding.kies(lab == lab[dicht.argmin()])
        vinger[v] = bolkap(ding, c1, ballen[0][3])
    for punt, ri, h in (DUIMSCHIJF, TWEEDE_DUIM):
        punt, ri = np.array(punt), eenheid(ri)
        if punt[1] < 0:
            ding = houd(knip(bron, -ri, -(punt @ ri + h + 3.0), (punt, DUIM[0][3]), 0.6), lambda q: np.linalg.norm(q - np.array(DUIM[1][:3]), axis=1).min() < 16, 300)
            vinger["thumb"] = ding
        hand = knip(hand, ri, punt @ ri + h)
    hand = houd(hand, klein=400)
    kort = [float((Q[i] - Rh @ np.array(VINGERS[v][0][:3]) - th)[0]) / sx for i, v in enumerate(("index", "middle", "ring"))]
    kort.append(kort[2])
    maat = lambda q: np.interp(q[:, 1], ry, kort) * np.clip((q[:, 0] - MIDDENHAND[0]) / (MIDDENHAND[1] - MIDDENHAND[0]), 0, 1)
    for M in (hand, vinger["pinky"]):
        M.co[:, 0] += maat(M.co)
    rekmaat["middenhand"] = {v: round(k * sx, 1) for v, k in zip(VINGERS, kort)}
    hand = deuk(hand.zet(Rh, th), *DEUK_DUIM)
    erbij("handrug", "hand_r", hand, np.eye(3), (0, 0, 0), "segment")
    # kom om de polskogel, en een steun voor de duim, die bij Manny vlak bij de pols begint
    b0 = sx * (KLEM_EIND[2][1] + 1.2 - HAND_NUL_X)
    kom = draaivorm([(0, 13.5), (9, 10), (13.0, 5.0), (15.0, 5.0), (16.0, 9.0), (17.5, b0 + 1), (17.5, b0 + 9), (0, b0 + 9)], 48)
    d1 = np.array(((armkit.seg("hand_r").inverted() @ armkit.oorsprong("thumb_01_r")) * 1000)[:])
    voet = np.array([b0 + 12, 2.0, 12.0])
    steun = samen(kogel(d1, 9.0), staaf(d1, voet, 6.5), staaf(d1 + (voet - d1) * 0.42, d1 + (voet - d1) * 0.60, 9.0))
    erbij("pols_kom", "hand_r", kom, np.eye(3), (0, 0, 0), "segment")
    erbij("duim_steun", "hand_r", steun, np.eye(3), (0, 0, 0), "segment")
    # deksels op de twee schijven in de palm
    for i, (punt, ri, h) in enumerate((DUIMSCHIJF, TWEEDE_DUIM), 1):
        ri = eenheid(ri)
        q = np.array(punt) + ri * h
        q = q + [maat(q[None])[0], 0, 0]
        dek = samen(staaf(q - ri * 4, q + ri * 2.4, 14.5, 40), moer(q + ri * 2.4, ri, 6.0, 3.0))
        erbij(f"palm_deksel_{i}", "hand_r", dek, Rh, th, "segment")

    # ------------ vingers
    for v in ("index", "middle", "ring", "pinky", "thumb"):
        ballen = DUIM if v == "thumb" else VINGERS[v]
        c = [np.array(q[:3]) for q in ballen[:3]] + [np.array(ballen[3], float)]
        r = [q[3] for q in ballen[:3]]
        s = VINGERSCHAAL[v]
        assen = [pen_as(V, c[i], r[i], eenheid(c[i + 1] - c[i])) for i in ((1,) if v == "thumb" else (0, 1))]
        krul = np.cross(c[1] - c[0], c[3] - c[1])
        assen = [eenheid(krul)] + [q for q in assen if q is not None]
        zt = sum(q * np.sign(q @ assen[0]) for q in (assen[1:] or assen))
        ding = vinger[v]
        if v == "pinky":  # de stomp scharniert niet: hij zit vast op zijn eigen knokkel aan de hand
            n = eenheid(c[1] - c[0])
            c[0] = c[0] + [kort[3], 0, 0]
            stomp = houd(knip(ding, n, n @ c[0] + PINK_STOMP), lambda q: np.linalg.norm(q - c[0], axis=1).min() < r[0] + 2)
            kap = samen(staaf(c[0] + n * (PINK_STOMP - 5), c[0] + n * (PINK_STOMP + 2.5), 13.2, 40), moer(c[0] + n * (PINK_STOMP + 2.5), n, 7.0, 4.0))
            erbij("pinkstomp", "hand_r", deuk(samen(stomp, kap).zet(Rh, th), *DEUK_PINK), np.eye(3), (0, 0, 0), "segment")
            continue
        elif v == "thumb":
            een, rest = kogelsnede(ding, c[1], r[1], c[2] - c[1], 0.70 * r[1], 0.5)
            n3 = eenheid(c[3] - c[2])
            twee = samen(houd(knip(rest, n3, n3 @ c[2])), kogel(c[2], r[2]))
            drie = knip(rest, -n3, -(n3 @ c[2] + 0.5), (c[2], r[2]), 0.6)
            stukjes = [houd(een), twee, houd(drie)]
        else:
            een, rest = kogelsnede(ding, c[1], r[1], c[2] - c[1], 0.70 * r[1], 0.5)
            twee, drie = kogelsnede(rest, c[2], r[2], c[3] - c[2], 0.45 * r[2], 0.5)
            stukjes = [houd(een), houd(twee), houd(drie)]
        for i, M in enumerate(stukjes):
            bot = f"{v}_0{i + 1}_r"
            x = eenheid(c[i + 1] - c[i])
            zz = eenheid(zt - (zt @ x) * x)
            R = np.stack([x, np.cross(zz, x), zz]) * s
            M = M.zet(R, -R @ c[i])
            if i < 2 and v != "pinky":
                doel = float((armkit.oorsprong(f"{v}_0{i + 2}_r") - armkit.oorsprong(bot)).length) * 1000
                nu = s * float(np.linalg.norm(c[i + 1] - c[i]))
                if v == "thumb":
                    g = (0.45 * nu, 0.62 * nu) if i == 0 else (0.60 * nu, 0.95 * nu)
                else:
                    g = (nu * 0.36, nu * 0.60) if i == 0 else (nu * 0.46, nu * 0.76)
                M = rek(M, g[0], g[1], doel - nu)
                rekmaat[f"{v}_0{i + 1}"] = {"schaal": s, "lengte_na_schaal_mm": round(nu, 1), "manny_mm": round(doel, 1), "verlengd_mm": round(doel - nu, 1)}
            naam = f"{'duim' if v == 'thumb' else {'index': 'wijsvinger', 'middle': 'middelvinger', 'ring': 'ringvinger'}[v]}_{i + 1}"
            erbij(naam, bot, M, np.eye(3), (0, 0, 0), "segment")

    # ------------ grondplaat, haak, kabel: rechtstreeks in de rustpose
    MS = np.array(armkit.F("upperarm_r"))[:3, 3] * 1000
    romp = grondplaat(p, MS)
    for naam, M in romp.items():
        erbij(naam, ROMPBOT if naam == "zijband" else "clavicle_r", M, np.eye(3), (0, 0, 0), "wereld")
    haak = knip(knip(bron, -rv((0, 0, 1)), -rv((0, 0, 1)) @ w2a((0, 0, HAAK_Z))), rv((1, 0, 0)), rv((1, 0, 0)) @ w2a((HAAK_X, 0, 0)))
    haak = houd(haak, klein=300)
    erbij("tophaak", "clavicle_r", haak, R0.T, R0.T @ (-S) + MS + [0, 0, HAAK_OP * 1000], "wereld")
    kab = kabel(p)
    for naam, (M, soort) in kab.items():
        erbij(naam, ROMPBOT + ",pelvis", M, np.eye(3), (0, 0, 0), "wereld", soort=soort)

    # ------------ scharnierpunten: waar het midden van de draaiing in het geplaatste deel ligt, tegenover de botkop
    bw = lambda bot, q: F[bot][:3, :3] @ (np.asarray(q) * MM) + F[bot][:3, 3]
    kopw = lambda bot: np.array(armkit.F(bot))[:3, 3]
    meet = {"upperarm_r": (Rb @ S + tb, "upperarm_r"), "lowerarm_r": (Ro @ E2 + to, "lowerarm_r"), "hand_r": (Ro @ W + to, "lowerarm_r")}
    for bot, (q, via) in meet.items():
        scharnier[bot] = {"punt": bw(via, q).tolist(), "afstand_mm": round(float(np.linalg.norm(bw(via, q) - kopw(bot))) * 1000, 3)}
    q = bw("upperarm_r", Rb @ E + tb)
    scharnier["lowerarm_r"]["afstand_vanaf_bovenarm_mm"] = round(float(np.linalg.norm(q - kopw("lowerarm_r"))) * 1000, 3)
    for v in ("index", "middle", "ring"):  # hier past de knokkel van de hand (geschaald) niet exact
        q = np.array(VINGERS[v][0][:3])
        q = q + [maat(q[None])[0], 0, 0]
        q = G["hand_r"][:3, :3] @ ((Rh @ q + th) * MM) + G["hand_r"][:3, 3]
        q = F["hand_r"][:3, :3] @ q + F["hand_r"][:3, 3]
        scharnier[v + "_01_r"] = {"punt": kopw(v + "_01_r").tolist(), "afstand_mm": 0.0, "kom_in_de_hand_ernaast_mm": round(float(np.linalg.norm(q - kopw(v + "_01_r"))) * 1000, 1)}
    for b in [f"{v}_0{i}_r" for v in ("index", "middle", "ring", "thumb") for i in (1, 2, 3)]:
        scharnier.setdefault(b, {"punt": kopw(b).tolist(), "afstand_mm": 0.0})

    opslaan(p, delen)
    romp_M = json.load(open(p.w("botten.json"), encoding="utf-8"))[ROMPBOT]["M"]
    lijst = {}
    for naam, d in delen.items():
        bot = d["bot"]
        k = {"bones": bot} if "," in bot else {"bone": bot}
        eerst = bot.split(",")[0]
        punt = [q[3] for q in romp_M[:3]] if eerst == ROMPBOT else kopw(eerst).tolist() if eerst in F and eerst != "lowerarm_twist_01_r" else scharnier["hand_r"]["punt"]
        lijst["LV01_TA_" + naam] = {**k, "scharnierpunt_m": [round(v, 5) for v in punt], "driehoeken": len(d["M"].tri),
                                   "driehoeken_tripo": int((d["M"].grp == 0).sum()), "open_randen": open_randen(d["M"])}
        print(f"{naam:22s} {bot:22s} {len(d['M'].tri):7d} open {lijst['LV01_TA_' + naam]['open_randen']}")
    json.dump(lijst, open(os.path.join(p.uit, "robotarm_tripo.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    tussen = {"klem1_tot_klem2_tripo_mm": 293 - 232, "klem1_tot_klem2_nu_mm": round(float((E[0] - 232) + (293 - E2[0])), 1),
              "buizen_van_boven_en_onderarm_verlengd_mm": 0.0, "hand_schaal": HAND_SCHAAL, "hand_rol_graden": round(math.degrees(rol), 1)}
    p.cijfers(delen={"aantal": len(delen), "driehoeken": sum(len(d["M"].tri) for d in delen.values()), "per_deel": lijst},
              scharnieren=scharnier, verlenging={**tussen, "kootjes": rekmaat}, texeldichtheid=texels(delen))
    print(tussen, scharnier, rekmaat, sep="\n")


def bolkap(M, c, r):
    """De vlakke afsluiting van een knokkel wordt weer een kogel: vervangt de laatste nieuwe groep door een stuk bol."""
    kap = np.unique(M.tri[M.grp == M.grp[M.grp > 0].min()])
    rand = np.unique(M.tri[M.grp != M.grp[M.grp > 0].min()])
    los = np.setdiff1d(kap, rand)
    d = M.co[los] - c
    rho2 = (d[:, 1:] ** 2).sum(1)
    M.co[los, 0] = np.minimum(M.co[los, 0], c[0] - np.sqrt(np.maximum(r * r - rho2, 0.0)))
    return M


def deuk(M, punt, straal, diep):
    """Drukt een gladde, ondiepe deuk in het oppervlak rond een punt, tegen de normaal van die plek in."""
    d = np.linalg.norm(M.co - np.array(punt), axis=1)
    w = np.where(d < straal, 0.5 + 0.5 * np.cos(np.pi * np.minimum(d / straal, 1.0)), 0.0)
    n = eenheid((M.nrm * w[:, None]).sum(0))
    M.co = M.co - n * (diep * w * (M.nrm @ n > 0))[:, None]
    return M


def hecht(M):
    """Last punten op dezelfde plek (mm) aaneen."""
    k = np.round(M.co * 1e4).astype(np.int64)
    _, eerst, num = np.unique(k, axis=0, return_index=True, return_inverse=True)
    return Mesh(M.co[eerst], num.ravel()[M.tri], M.uv, M.nrm[eerst], M.grp)


def buis(pad, r, n=16):
    """Gladde buis langs een lijst punten, met dichte einden."""
    p = np.asarray(pad, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    u = eenheid(np.cross(t[0], [0.0, 1.0, 0.0]))
    h = np.arange(n) * 2 * math.pi / n
    ringen = []
    for q, k in zip(p, t):
        u = eenheid(u - (u @ k) * k)
        ringen.append(q + r * (np.cos(h)[:, None] * u + np.sin(h)[:, None] * np.cross(k, u)))
    m, i = len(p), np.arange(n)
    j = (i + 1) % n
    tri = [np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1)]) + k * n for k in range(m - 1)]
    co = np.concatenate(ringen + [p[:1], p[-1:]])
    grp = [np.full(2 * n * (m - 1), Mesh.nieuw_nummer()), np.full(n, Mesh.nieuw_nummer()), np.full(n, Mesh.nieuw_nummer())]
    tri += [np.stack([j, i, np.full(n, m * n)], 1), np.stack([i, j, np.full(n, m * n + 1)], 1) + [(m - 1) * n, (m - 1) * n, 0]]
    return Mesh(co, np.concatenate(tri), grp=np.concatenate(grp))


def grondplaat(p, S):
    """De plaat die het gat in het lichaam dekt. Omtrek: de bolle omhullende van het gat, PLAAT_RAND ruimer; per plek ligt
    de rand net buiten huid en hemd. S is de schouder in de rustpose. Alles in mm, wereldruimte."""
    from lichaam_tripo import las, randen_van

    z = np.load(p.w("LV01_T_lichaam.npz"))
    num, eerst = las(z["co"])
    co, tri = z["co"][eerst].astype(float) * 1000, num[z["tri"]]
    k, tel = np.unique(randen_van(tri, len(co)), return_counts=True)
    k = k[tel == 1]
    gat = co[np.unique([k // len(co), k % len(co)])]
    gat = gat[(gat[:, 0] < -100) & (gat[:, 2] > SPLEET_TOP) & (gat[:, 2] < 1522)]
    c = np.array([S[1] + 4, (gat[:, 2].min() + gat[:, 2].max()) / 2])
    q = gat[:, 1:] - c
    H = np.radians(np.arange(0, 360, 3.0))
    ri = np.stack([np.cos(H), np.sin(H)], 1)
    steun = (q @ ri.T).max(0) + PLAAT_RAND  # steunfunctie van het gat, dus vanzelf bol
    R = np.array([(steun / np.maximum(ri @ e, 1e-3))[ri @ e > 0.05].min() for e in ri])
    dichtbij = co[(co[:, 0] < -70) & (np.abs(co[:, 1] - c[0]) < 160) & (np.abs(co[:, 2] - c[1]) < 190)]
    dichtbij = dichtbij[dichtbij[:, 0] > -200]
    T = np.array([0.0, 0.25, 0.5, 0.7, 0.82, 0.92, 1.0])
    diep = np.zeros((len(T), len(H)))
    for i, t in enumerate(T):
        for j, e in enumerate(ri):
            pt = c + e * R[j] * t
            m = np.abs(dichtbij[:, 1:] - pt).max(1) < 7
            diep[i, j] = dichtbij[m, 0].min() if m.any() else np.nan
    basis = float(np.nanmedian(gat[:, 0]))
    diep = np.where(np.isnan(diep), basis, np.minimum(diep, basis)) - 2.0
    open_ = float(np.percentile(diep[-1], 5))
    diep = np.maximum(diep, open_ - 6)
    for _ in range(6):
        diep = (np.roll(diep, 1, 1) + diep * 2 + np.roll(diep, -1, 1)) / 4
    diep[1:-1] = np.minimum(diep[1:-1], (diep[:-2] + diep[1:-1] + diep[2:]) / 3)
    diep[0] = diep[1].mean()
    diep[1] = diep[1] * 0.5 + diep[0] * 0.5
    dik = np.array([4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 2.6])
    n, m = len(H), len(T)
    op = lambda d: np.stack([d.ravel(), (c[0] + np.outer(T, R * ri[:, 0])).ravel(), (c[1] + np.outer(T, R * ri[:, 1])).ravel()], 1)
    voor, na = op(diep - dik[:, None]), op(diep)
    i = np.arange(n)
    j = (i + 1) % n
    cel = np.concatenate([np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1)]) + a * n for a in range(m - 1)])
    zij = np.concatenate([np.stack([i, j, j + n * m], 1), np.stack([i, j + n * m, i + n * m], 1)]) + (m - 1) * n
    a, b, s = (Mesh.nieuw_nummer() for _ in range(3))
    M = Mesh(np.concatenate([voor, na]), np.concatenate([cel[:, ::-1], cel + n * m, zij[:, ::-1]]),
             grp=np.concatenate([np.full(len(cel), a), np.full(len(cel), b), np.full(len(zij), s)]))
    M = hecht(M.kies(np.linalg.norm(np.cross(M.co[M.tri[:, 1]] - M.co[M.tri[:, 0]], M.co[M.tri[:, 2]] - M.co[M.tri[:, 0]]), axis=1) > 1e-6))
    f = M.co[M.tri[M.grp == a]]
    if np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])[:, 0].sum() > 0:
        M.tri = M.tri[:, ::-1]
    # bouten langs de rand, en een opstaande band
    uit = [M]
    nm = eenheid((-1, 0, 0))
    for k in range(0, len(H), 12):
        x = diep[4, k] - dik[4]
        uit.append(moer((x + 0.6, c[0] + 0.87 * R[k] * ri[k, 0], c[1] + 0.87 * R[k] * ri[k, 1]), nm, 5.0, 2.8))
    # band over de spleet onder het gat, met de kabel ervoor
    band = len(uit)
    zs = np.linspace(SPLEET_ONDER, SPLEET_TOP + 8, 27)
    ys = np.array([-17.0, -16.0, -8.0, 0.0, 8.0, 16.0, 17.0])
    ym = np.interp(zs, [1246, 1290, 1325, 1352], [2.0, 4.0, 10.0, 16.0])
    bx = np.empty((len(zs), len(ys)))
    for i, zz in enumerate(zs):
        for j, yy in enumerate(ys):
            m = np.abs(dichtbij[:, 1:] - [ym[i] + yy, zz]).max(1) < 6
            bx[i, j] = dichtbij[m, 0].min() if m.any() else np.nan
    bx = np.where(np.isnan(bx), np.nanmin(bx, axis=1, keepdims=True), bx)
    bx = np.minimum(bx, bx.mean(1, keepdims=True))
    for _ in range(4):
        bx[1:-1] = (bx[:-2] + 2 * bx[1:-1] + bx[2:]) / 4
    nz, ny = bx.shape
    raster = np.stack([bx - 1.0, ym[:, None] + ys[None], np.repeat(zs[:, None], ny, 1)], 2).reshape(-1, 3)
    dikte = np.tile(np.where(np.abs(ys) > 16.5, 1.4, 2.4), nz)
    vv = raster - np.stack([dikte, 0 * dikte, 0 * dikte], 1)
    a_ = (np.arange(nz - 1)[:, None] * ny + np.arange(ny - 1)[None]).ravel()
    cel = np.concatenate([np.stack([a_, a_ + 1, a_ + ny + 1], 1), np.stack([a_, a_ + ny + 1, a_ + ny], 1)])  # normaal naar +x
    N0 = nz * ny
    om = np.concatenate([np.arange(ny - 1), np.arange(nz - 1) * ny + ny - 1, N0 - 1 - np.arange(ny - 1), (nz - 1 - np.arange(nz - 1)) * ny])
    na_ = np.roll(om, -1)
    zij = np.concatenate([np.stack([om, om + N0, na_ + N0], 1), np.stack([om, na_ + N0, na_], 1)])
    g1, g2, g3 = (Mesh.nieuw_nummer() for _ in range(3))
    f = raster[cel]
    if np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])[:, 0].sum() < 0:
        cel = cel[:, ::-1]
    uit.append(Mesh(np.concatenate([raster, vv]), np.concatenate([cel, cel[:, ::-1] + N0, zij]), grp=np.concatenate([np.full(len(cel), g1), np.full(len(cel), g2), np.full(len(zij), g3)])))
    for i in (3, 23):
        for yy in (-13, 13):
            uit.append(moer((bx[i].min() - 2.6, ym[i] + yy, zs[i]), nm, 3.0, 1.8))
    x0 = diep[0, 0] - 4.0
    # zitting van de kogel, hals en kogel in het hart van de trommel
    zit = draaivorm([(0, 3), (0, 3), (34, 3), (34, -2.5), (31, -5), (22, -5), (17, -9), (14, -14), (14, S[0] - x0), (0, S[0] - x0)][1:], 56, (x0, S[1], S[2]), (1, 0, 0))
    zit = samen(zit, kogel(S, 21))
    # console onder de tophaak
    boven_, half = S[2] + (HAAK_Z + HAAK_OP - SCHOUDER[2]) * 1000 + 0.3, 17.0
    onder = boven_ - 4.5
    con = plaat([(S[0] + 4, -half + 5), (S[0] + 9, -half), (x0 + 3, -half - 6), (x0 + 3, half + 6), (S[0] + 9, half), (S[0] + 4, half - 5)],
                onder, boven_, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0, S[1] + 2, 0), 0.8)
    rib = [plaat([(x0 + 2, onder + 1), (x0 - 9, onder + 1), (x0 + 2, onder - 13)], y - 2, y + 2, ((1, 0, 0), (0, 0, 1), (0, -1, 0)), (0, S[1] + 2, 0), 0.4) for y in (-12, 12)]
    return {"grondplaat": samen(*uit[:band]), "zijband": samen(*uit[band:]), "schouder_kogel": zit, "haak_console": samen(con, *rib)}


def kabel(p):
    """Tripo's kabel (vervormd, dus passend op het lichaam) met een gladde kern erin, want de Tripo-huid heeft gaten."""
    from lichaam_tripo import KABEL, las, normalen, vervorm

    z = np.load(p.w("LV01_T_robotarm.npz"))
    num, eerst = las(z["co"])
    co, tri = z["co"][eerst].astype(float) * 1000, num[z["tri"]]
    M = Mesh(co, tri, z["uv"].astype(float), normalen(co, tri), np.zeros(len(tri), np.int64))
    M = M.kies((co[tri][:, :, 2].max(1) < KABEL_TOP) & (co[tri][:, :, 0].min(1) > -175))
    M = houd(M, klein=60)
    c = json.load(open(os.path.join(os.path.dirname(p.lichaam), "cijfers.json"), encoding="utf-8"))
    lijn = vervorm(np.array(KABEL), c["vervorming"]) * 1000
    lijn = lijn[lijn[:, 2] < KABEL_TOP]
    top = np.array([[-150.0, 13.0, 1350.0], [-128.0, 16.0, 1366.0]])
    lijn = np.concatenate([lijn, top])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(lijn, axis=0), axis=1))])
    fijn = np.linspace(0, s[-1], 90)
    pad = np.stack([np.interp(fijn, s, lijn[:, i]) for i in range(3)], 1)
    for _ in range(12):
        pad[1:-1] = (pad[:-2] + 2 * pad[1:-1] + pad[2:]) / 4
    return {"kabel": (M, "metaal"), "kabel_kern": (buis(pad, KABEL_DIK * 1000), "rubber")}


def texels(delen):
    """Pixels per centimeter in de 4K-textures, per deel: wortel van (UV-oppervlak x 4096^2 / oppervlak)."""
    uit = {}
    tot = [0.0, 0.0]
    for naam, d in delen.items():
        M = d["M"]
        m = M.grp == 0
        if not m.any():
            continue
        a, u = M.co[M.tri[m]], M.uv[m]
        opp = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1).sum() / 2 * 1e4
        v = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        px = np.abs(v[0][:, 0] * v[1][:, 1] - v[0][:, 1] * v[1][:, 0]).sum() / 2 * 4096**2
        uit[naam] = round(math.sqrt(px / opp), 1)
        tot[0] += px
        tot[1] += opp
    uit["gemiddeld"] = round(math.sqrt(tot[0] / tot[1]), 1)
    return uit


def opslaan(p, delen):
    uit = {}
    for naam, d in delen.items():
        M = d["M"]
        for k in ("co", "tri", "uv", "nrm", "grp"):
            a = getattr(M, k)
            uit[f"{naam}|{k}"] = a.astype(np.int32 if a.dtype.kind == "i" else (np.float64 if k == "co" else np.float32))
        uit[f"{naam}|bot"] = np.array(d["bot"])
        uit[f"{naam}|soort"] = np.array(d["soort"])
    np.savez(p.w("delen.npz"), **uit)


def laad(p):
    z = np.load(p.w("delen.npz"))
    namen = list(dict.fromkeys(k.split("|")[0] for k in z.files))
    return {n: {"bot": str(z[n + "|bot"]), "soort": str(z[n + "|soort"]), "M": Mesh(z[n + "|co"], z[n + "|tri"], z[n + "|uv"], z[n + "|nrm"], z[n + "|grp"])} for n in namen}


# ---------------------------------------------------------------- standen

def krom(a, b, c, duim=(0, 0, 0)):
    p = {f"{v}_0{i}_r": ("Z", h) for v in ("index", "middle", "ring") for i, h in ((1, a), (2, b), (3, c))}
    p.update({f"thumb_0{i}_r": ("Z", h) for i, h in zip((1, 2, 3), duim)})
    return p


RUSTBUIGING = 38.98  # zo ver is Manny's elleboog in rust al gebogen
elleboog = lambda g: {"lowerarm_r": ("Z", RUSTBUIGING - g)}
STANDEN = {  # bot: (as van het segment, graden) uit de rustpose, of een richting waar de bovenarm heen wijst
    "rust": {},
    "elleboog_0": elleboog(0),
    "elleboog_45": elleboog(45),
    "elleboog_90": elleboog(90),
    "elleboog_130": elleboog(130),
    "pols_buigen_55": {"hand_r": ("Z", 55)},
    "pols_strekken_55": {"hand_r": ("Z", -55)},
    "pols_duimkant_55": {"hand_r": ("Y", -55)},
    "pols_pinkkant_55": {"hand_r": ("Y", 55)},
    "onderarm_draai_+60": {"hand_r": ("X", 60), "lowerarm_twist_01_r": ("X", 60)},
    "onderarm_draai_-60": {"hand_r": ("X", -60), "lowerarm_twist_01_r": ("X", -60)},
    "vuist": krom(60, 80, 55, (8, 11, 11)),
    "open_hand": krom(-23, -15, -10, (-10, -15, -8)),
    "arm_langs_lichaam": {"upperarm_r": (-0.20, 0.0, -1.0), **elleboog(20)},
    "arm_zijwaarts": {"upperarm_r": (-1.0, 0.0, 0.0), **elleboog(10)},
    "arm_vooruit_45": {"upperarm_r": (-0.25, -0.75, -0.75), **elleboog(30)},
    "arm_vooruit": {"upperarm_r": (-0.10, -1.0, 0.0), **elleboog(5)},
    "arm_omhoog": {"upperarm_r": (-0.20, -0.10, 1.0), **elleboog(5)},
    "arm_omhoog_sleutelbeen_30": {"clavicle_r": ("wereld", (0, 1, 0), 30), "upperarm_r": (-0.20, -0.10, 1.0), **elleboog(5)},
}
SCHARNIERPAREN = [("schouder_kogel", "bovenarm"), ("elleboog_naaf", "elleboog_pen"), ("elleboog_naaf", "elleboog_wang_1"), ("elleboog_naaf", "elleboog_wang_2"),
                  ("draaikrans_onderarm", "polsdeel"), ("pols_kogel", "pols_kom"), ("duim_steun", "duim_1"), ("duim_1", "duim_2"), ("duim_2", "duim_3")]
SCHARNIERPAREN += [q for v in ("wijsvinger", "middelvinger", "ringvinger") for q in (("handrug", v + "_1"), (v + "_1", v + "_2"), (v + "_2", v + "_3"))]


def draai4(as_, graden):
    a, h = eenheid(as_), math.radians(graden)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    M = np.eye(4)
    M[:3, :3] += math.sin(h) * K + (1 - math.cos(h)) * (K @ K)
    return M


def houding(pose):
    """Per bot de matrix (wereld) die een star deel van de rustpose naar de stand brengt."""
    import armkit
    from lichaam_tripo import draai_van_naar

    seg = {b: np.array(armkit.F(b)) @ np.linalg.inv(np.array(armkit.G(b))) @ np.array(armkit.seg(b)) for b in armkit.BOTTEN}
    ouder = dict(armkit.OUDER)
    seg["lowerarm_twist_01_r"], ouder["lowerarm_twist_01_r"] = seg["lowerarm_r"], "lowerarm_r"
    D = {}

    def geef(b):
        if b not in seg:
            return np.eye(4)
        if b not in D:
            Dp, q = geef(ouder[b]), pose.get(b)
            T = np.eye(4)
            T[:3, 3] = seg[b][:3, 3]
            Ti = np.linalg.inv(T)
            if q is None:
                D[b] = Dp
            elif q[0] == "wereld":
                D[b] = Dp @ T @ draai4(q[1], q[2]) @ Ti
            elif isinstance(q[0], str):
                D[b] = Dp @ seg[b] @ draai4(np.eye(3)["XYZ".index(q[0])], q[1]) @ np.linalg.inv(seg[b])
            else:  # richting in de wereld, langs de kortste weg vanaf de stand die de ouder al geeft
                M = np.eye(4)
                M[:3, :3] = draai_van_naar(Dp[:3, :3] @ seg[b][:3, 0], q)
                P = np.eye(4)
                P[:3, 3] = (Dp @ np.append(seg[b][:3, 3], 1))[:3]
                D[b] = P @ M @ np.linalg.inv(P) @ Dp
        return D[b]

    for b in seg:
        geef(b)
    return D


def in_stand(delen, pose):
    D = houding(pose)
    uit = {}
    for naam, d in delen.items():
        m = D.get(d["bot"].split(",")[0], np.eye(4))  # de romp staat stil
        uit[naam] = {**d, "M": d["M"].zet(m[:3, :3], m[:3, 3])}
    return uit


def overlap(a, b):
    """Aantal driehoeken van a dat een driehoek van b snijdt, en waar."""
    from mathutils.bvhtree import BVHTree

    A, B = a.co[a.tri], b.co[b.tri]
    for _ in range(2):
        lo, hi = np.maximum(A.min((0, 1)), B.min((0, 1))) - 1e-4, np.minimum(A.max((0, 1)), B.max((0, 1))) + 1e-4
        if (lo > hi).any():
            return 0, None
        A = A[((A.max(1) >= lo) & (A.min(1) <= hi)).all(1)]
        B = B[((B.max(1) >= lo) & (B.min(1) <= hi)).all(1)]
        if not len(A) or not len(B):
            return 0, None
    boom = lambda T: BVHTree.FromPolygons((T.reshape(-1, 3) * 1000).tolist(), np.arange(len(T) * 3).reshape(-1, 3).tolist(), all_triangles=True)
    paar = boom(A).overlap(boom(B))
    if not paar:
        return 0, None
    ia = np.unique([q[0] for q in paar])
    return len(ia), A[ia].mean((0, 1)).round(3).tolist()


def stap_standen(p, kies=None):
    delen = {n: d for n, d in laad(p).items() if "," not in d["bot"]}
    z = np.load(p.w("LV01_T_lichaam.npz"))
    t = z["tri"]
    t = t[(z["co"][t][:, :, 0].max(1) < 0.06) & (z["co"][t][:, :, 2].min(1) > 0.55)]
    lijf = Mesh(z["co"], t).kies(np.ones(len(t), bool))
    zelfde = lambda a, b: delen[a]["bot"] == delen[b]["bot"]
    scharnier = {frozenset(q) for q in SCHARNIERPAREN}
    uit = {}
    for naam, pose in STANDEN.items():
        if kies and naam not in kies:
            continue
        nu = in_stand(delen, pose)
        fout, pen, romp = {}, {}, {}
        lijst = list(nu)
        for i, a in enumerate(lijst):
            for b in lijst[i + 1 :]:
                if zelfde(a, b):
                    continue
                n, plek = overlap(nu[a]["M"], nu[b]["M"])
                if n:
                    (pen if frozenset((a, b)) in scharnier else fout)[f"{a} x {b}"] = [n, plek]
            n, plek = overlap(nu[a]["M"], lijf)
            if n:
                romp[a] = [n, plek]
        uit[naam] = {"niet_scharnierend": fout, "scharnierend": pen, "tegen_lichaam": romp}
        print(f"[stand] {naam}: buiten scharnieren {({k: v[0] for k, v in fout.items()} or 'schoon')}; in scharnieren {({k: v[0] for k, v in pen.items()} or 'schoon')}; lichaam {({k: v[0] for k, v in romp.items()} or 'schoon')}", flush=True)
    oud = p.cijfers().get("standen", {})
    p.cijfers(standen={**oud, **uit})


# ---------------------------------------------------------------- Blender

COLLECTIE = "LV01_robotarm_tripo"


def nieuw_materiaal(naam, kleur, roest, metaal, ruw):
    """Donker metaal (of rubber) met wat vlekken; procedureel, dus voor Unreal nog te bakken."""
    import bpy

    m = bpy.data.materials.new(naam)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(k for k in n if k.type == "BSDF_PRINCIPLED")
    b.inputs["Metallic"].default_value = metaal
    tc, ruis, verloop = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    ruis.inputs["Scale"].default_value, ruis.inputs["Detail"].default_value = 90.0, 6.0
    verloop.color_ramp.elements[0].position, verloop.color_ramp.elements[1].position = 0.42, 0.66
    verloop.color_ramp.elements[0].color, verloop.color_ramp.elements[1].color = (*kleur, 1), (*roest, 1)
    grof = n.new("ShaderNodeMapRange")
    grof.inputs["To Min"].default_value, grof.inputs["To Max"].default_value = ruw - 0.12, ruw + 0.2
    l.new(tc.outputs["Object"], ruis.inputs["Vector"])
    fac = next(o for o in ruis.outputs if o.type == "VALUE")
    l.new(fac, verloop.inputs["Fac"])
    l.new(verloop.outputs["Color"], b.inputs["Base Color"])
    l.new(fac, grof.inputs["Value"])
    l.new(grof.outputs["Result"], b.inputs["Roughness"])
    return m


def maak_object(naam, M, punt, materialen, soort="metaal"):
    """Mesh met het nulpunt in het scharnier; elke groep krijgt eigen punten, zodat randen scherp blijven."""
    import bpy

    sleutel = M.tri.ravel() * (M.grp.max() + 1) + np.repeat(M.grp, 3)
    _, eerst, idx = np.unique(sleutel, return_index=True, return_inverse=True)
    pt, g = M.tri.ravel()[eerst], np.repeat(M.grp, 3)[eerst]
    a = M.co[M.tri]
    fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    N = np.stack([np.bincount(idx, np.repeat(fn[:, k], 3), len(pt)) for k in range(3)], 1)
    N[g == 0] = M.nrm[pt[g == 0]]
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)
    me = bpy.data.meshes.new(naam)
    me.vertices.add(len(pt))
    me.vertices.foreach_set("co", (M.co[pt] - punt).astype(np.float32).ravel())
    me.loops.add(len(idx))
    me.loops.foreach_set("vertex_index", idx.astype(np.int32).ravel())
    me.polygons.add(len(M.tri))
    me.polygons.foreach_set("loop_start", np.arange(0, len(idx), 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.uv_layers.new(name="UVMap", do_init=False).data.foreach_set("uv", M.uv.astype(np.float32).ravel())
    for m in materialen:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", (M.grp > 0).astype(np.int32) if len(materialen) > 1 else np.zeros(len(M.tri), np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(M.tri), bool))
    me.normals_split_custom_set_from_vertices(N.astype(np.float32))
    ob = bpy.data.objects.new(naam, me)
    ob.location = punt
    return ob


def stap_blend(p):
    """Het eindbestand, en een proefbestand met een kopie van het skelet waar de delen aan hun bot hangen."""
    import bpy
    from mathutils import Matrix

    lijst = json.load(open(os.path.join(p.uit, "robotarm_tripo.json"), encoding="utf-8"))
    delen = laad(p)
    bpy.ops.wm.open_mainfile(filepath=p.w("mat.blend"))
    tripo = bpy.data.materials["LV01_T_tripo"]
    metaal = nieuw_materiaal("LV01_TA_donker_metaal", (0.085, 0.066, 0.052), (0.20, 0.085, 0.035), 0.9, 0.45)
    rubber = nieuw_materiaal("LV01_TA_rubber", (0.018, 0.017, 0.016), (0.035, 0.03, 0.026), 0.0, 0.6)
    col = bpy.data.collections.new(COLLECTIE)
    bpy.context.scene.collection.children.link(col)
    for naam, d in delen.items():
        e = lijst["LV01_TA_" + naam]
        mats = [rubber] if d["soort"] == "rubber" else ([tripo, metaal] if (d["M"].grp == 0).any() else [metaal])
        ob = maak_object("LV01_TA_" + naam, d["M"], np.array(e["scharnierpunt_m"]), mats)
        for k in ("bone", "bones"):
            if k in e:
                ob[k] = e[k]
        if naam == "bovenarm":  # het lampglas een eigen slot: zelfde textuur, los in te stellen
            licht = tripo.copy()
            licht.name = "LV01_licht_arm"
            ob.data.materials.append(licht)
            slot = np.zeros(len(d["M"].tri), np.int32)
            ob.data.polygons.foreach_get("material_index", slot)
            lampen = {}
            for lamp, m in np.load(p.w("lampen.npz")).items():
                slot[m] = len(mats)
                uv = d["M"].uv[m].reshape(-1, 2)
                lampen[lamp] = {"object": ob.name, "slot": "LV01_licht_arm", "driehoeken": int(m.sum()), "uv_van": uv.min(0).round(4).tolist(),
                                "uv_tot": uv.max(0).round(4).tolist(), "midden_rust_m": d["M"].co[d["M"].tri[m]].mean((0, 1)).round(4).tolist()}
            ob.data.polygons.foreach_set("material_index", slot)
            p.cijfers(lampen=lampen)
            print(lampen)
        col.objects.link(ob)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=p.blend, compress=True)
    # proef: hangen de delen aan een echte kopie van het skelet, dan moeten ze uitkomen waar `houding` ze zet
    with bpy.data.libraries.load(p.basis) as (van, naar):
        naar.objects = ["Armature"]
    A = naar.objects[0]
    bpy.context.scene.collection.objects.link(A)
    bpy.context.view_layer.update()
    for ob in col.objects:
        if "bone" in ob:
            m = ob.matrix_world.copy()
            ob.parent, ob.parent_type, ob.parent_bone = A, "BONE", ob["bone"]
            bpy.context.view_layer.update()
            b = A.pose.bones[ob["bone"]]
            ob.matrix_parent_inverse = (A.matrix_world @ b.matrix @ Matrix.Translation((0, b.length, 0))).inverted()
            ob.matrix_basis = m
    bpy.context.view_layer.update()
    rust = {b.name: b.matrix.copy() for b in A.pose.bones}
    verst = {}
    for naam in ("rust", "elleboog_90", "vuist", "arm_vooruit", "onderarm_draai_+60"):
        D = houding(STANDEN[naam])
        for b in A.data.bones:  # ouders eerst
            if b.name in D:
                A.pose.bones[b.name].matrix = Matrix(D[b.name].tolist()) @ rust[b.name]
                bpy.context.view_layer.update()
        w = 0.0
        for ob in col.objects:
            if "bone" in ob:
                q = delen[ob.name[8:]]["M"].co[::200]
                m = D.get(ob["bone"], np.eye(4))
                echt = np.array(ob.matrix_world)
                lok = q - np.array(lijst[ob.name]["scharnierpunt_m"])
                w = max(w, float(np.linalg.norm(lok @ echt[:3, :3].T + echt[:3, 3] - (q @ m[:3, :3].T + m[:3, 3]), axis=1).max()))
        verst[naam] = round(w * 1000, 3)
    for b in A.pose.bones:
        b.matrix_basis.identity()
    bpy.ops.wm.save_as_mainfile(filepath=p.w("robotarm_tripo_skelet.blend"), compress=True)
    print("aan het skelet tegenover de rekensom, grootste verschil in mm:", verst)
    p.cijfers(proef_aan_skelet_grootste_verschil_mm=verst)


# ---------------------------------------------------------------- beelden

KIJK = {"voor": (0, 1, 0), "rechtsvoor": (0.7, 0.7, 0), "rechts": (1, 0, 0), "achter": (0, -1, 0)}
REF = {"voor": ("zonder-schort/Front.png", (20, 205, 660, 845)), "rechtsvoor": ("met-schort/Right-Front.png", (180, 210, 860, 890)),
       "rechts": ("zonder-schort/Right.png", (170, 200, 810, 840)), "achter": ("zonder-schort/Back.png", (384, 200, 1024, 840))}


def stap_beelden(p, wat=("rust", "dichtbij", "standen")):
    import bpy
    from mathutils import Matrix, Vector
    from PIL import Image, ImageDraw

    import armkit

    bpy.ops.wm.open_mainfile(filepath=p.blend)
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.device, sc.cycles.samples = "CYCLES", "CPU", int(os.environ.get("LV01_SAMPLES", 14))
    sc.cycles.use_denoising, sc.cycles.max_bounces = True, 4
    sc.render.use_persistent_data = True
    sc.render.threads_mode, sc.render.threads = "FIXED", 3
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    sc.world, w.use_nodes = w, True
    bg = next(k for k in w.node_tree.nodes if k.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.72, 0.73, 0.75, 1), 0.8
    for e, hoek in ((3.0, (50, 0, -35)), (1.2, (65, 0, 50)), (1.6, (55, 0, 190))):
        li = bpy.data.lights.new("zon", "SUN")
        li.energy, li.angle = e, 0.15
        o = bpy.data.objects.new("zon", li)
        o.rotation_euler = [math.radians(a) for a in hoek]
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    sc.collection.objects.link(cam)
    sc.camera = cam
    grijs = bpy.data.materials.new("grijs")
    grijs.use_nodes = True
    b = next(k for k in grijs.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.42, 0.42, 0.42, 1), 0.55
    col = bpy.data.collections[COLLECTIE]
    tripo = bpy.data.materials["LV01_T_tripo"]
    los = [o for o in col.objects]
    rust = {o.name: o.matrix_world.copy() for o in los}

    def extra(naam, npz, test):
        z = np.load(p.w(npz))
        t = z["tri"]
        m = test(z["co"][t])
        M = Mesh(z["co"], t[m], z["uv"][m].astype(float), grp=np.zeros(int(m.sum()), np.int64)).kies(np.ones(int(m.sum()), bool))
        from lichaam_tripo import las, normalen

        num, eerst = las(M.co.astype(np.float32))
        M.nrm = normalen(M.co[eerst], num[M.tri])[num]
        o = maak_object(naam, M, np.zeros(3), [tripo])
        sc.collection.objects.link(o)
        o.hide_render = True
        return o

    oud = extra("versmolten", "LV01_T_robotarm.npz", lambda a: np.ones(len(a), bool)) if {"rust", "dichtbij"} & set(wat) else None
    lijf = extra("lijf", "LV01_T_lichaam.npz", lambda a: (a[:, :, 0].max(1) < 0.12) & (a[:, :, 2].min(1) > 0.72))
    res = int(os.environ.get("LV01_RES", 560))

    def neem(c, half, kijk, tekst="", klei=False, wie="nieuw", romp=False):
        for o in los:
            o.hide_render = wie != "nieuw"
        if oud:
            oud.hide_render = wie != "oud"
        lijf.hide_render = not romp
        k = Vector(kijk).normalized()
        op = Vector((0, 0, 1)) if abs(k.z) < 0.9 else Vector((0, 1, 0))
        r = k.cross(op).normalized()
        M = Matrix((r, r.cross(k), -k)).transposed().to_4x4()
        M.translation = Vector(c) - k * 3
        cam.matrix_world, cam.data.ortho_scale = M, 2 * half
        sc.render.resolution_x = sc.render.resolution_y = res
        bpy.context.view_layer.material_override = grijs if klei else None
        sc.render.filepath = p.w("_beeld.png")
        bpy.ops.render.render(write_still=True)
        im = Image.open(sc.render.filepath).convert("RGB")
        ImageDraw.Draw(im).text((8, 6), tekst, fill=(20, 20, 20))
        return np.asarray(im)

    def blad(rijen, naam):
        Image.fromarray(np.concatenate([np.concatenate(q, 1) for q in rijen], 0)).save(os.path.join(p.beelden, naam + ".jpg"), quality=90)
        print("beeld:", naam, flush=True)

    kop = lambda bot, D=None: (np.append(np.array(armkit.F(bot))[:3, 3], 1) if D is None else D[bot] @ np.append(np.array(armkit.F(bot))[:3, 3], 1))[:3]
    if "rust" in wat:
        refmap = os.path.join(os.path.dirname(p.basis), "ref")
        m, h = (-0.30, -0.07, 1.23), 0.37
        rij = [[], [], [], []]
        for naam, k in KIJK.items():
            f, vak = REF[naam]
            im = Image.open(os.path.join(refmap, f)).convert("RGB").crop(vak).resize((res, res))
            ImageDraw.Draw(im).text((8, 6), "referentie, " + naam, fill=(20, 20, 20))
            rij[0].append(np.asarray(im))
            rij[1].append(neem(m, h, k, "versmolten Tripo-arm (vervormd)", wie="oud", romp=True))
            rij[2].append(neem(m, h, k, "scharnierende arm, rust", romp=True))
            rij[3].append(neem(m, h, k, "zonder textuur", klei=True))
        blad(rij, "rust_naast_referentie")
    if "dichtbij" in wat:
        for naam, c, h, hoeken in (("schouder", kop("upperarm_r") + [0.02, 0, 0], 0.135, ((0, 1, 0), (0.7, 0.7, 0), (0, -1, 0), (0.45, 0.4, -0.8))),
                                   ("elleboog", kop("lowerarm_r"), 0.095, ((0, 1, 0), (0.8, 0.6, 0), (1, 0, 0), (0.5, -0.86, 0))),
                                   ("hand", (kop("hand_r") + 2 * kop("middle_01_r")) / 3 + [0, -0.01, -0.02], 0.12, ((0, 1, 0), (0.9, 0.4, 0), (0, -1, 0), (-1, 0, 0)))):
            s_ = naam == "schouder"
            blad([[neem(c, h, k, "versmolten", wie="oud", romp=s_) for k in hoeken], [neem(c, h, k, "scharnierend", romp=s_) for k in hoeken],
                  [neem(c, h, k, "zonder textuur", klei=True) for k in hoeken]], "dichtbij_" + naam)
    if "standen" in wat:
        def zet(naam):
            D = houding(STANDEN[naam])
            for o in los:
                bot = str(o.get("bone") or o["bones"].split(",")[0])
                o.matrix_world = Matrix(D.get(bot, np.eye(4)).tolist()) @ rust[o.name]
            return D

        def reeks(namen, bot, half, hoeken, bestand, romp=False, midden=None):
            rij = [[] for _ in range(len(hoeken))]
            for n in namen:
                D = zet(n)
                c = midden if midden is not None else kop(bot, D)
                for i, (k, klei) in enumerate(hoeken):
                    rij[i].append(neem(c, half, k, n, klei=klei, romp=romp))
            blad(rij, bestand)

        reeks(("elleboog_0", "elleboog_45", "elleboog_90", "elleboog_130"), "lowerarm_r", 0.12, (((1, 0, 0), False), ((1, 0, 0), True), ((0.5, -0.86, 0), False)), "stand_elleboog")
        reeks(("pols_buigen_55", "pols_strekken_55", "pols_duimkant_55", "pols_pinkkant_55"), "hand_r", 0.12, (((1, 0.3, 0), False), ((0, 1, 0), False)), "stand_pols")
        reeks(("onderarm_draai_-60", "rust", "onderarm_draai_+60"), "hand_r", 0.13, (((1, 0.2, 0), False), ((0, -1, 0), False)), "stand_onderarm_draai")
        reeks(("vuist", "rust", "open_hand"), "middle_01_r", 0.095, (((1, 0.2, 0), False), ((0, 1, 0), False), ((-0.3, 0.3, 1), False)), "stand_vingers")
        reeks(("arm_langs_lichaam", "arm_zijwaarts", "arm_vooruit_45", "arm_vooruit"), None, 0.42, (((0, 1, 0), False), ((0.8, 0.6, 0), False)), "stand_schouder", True, (-0.27, -0.12, 1.28))
        reeks(("arm_omhoog", "arm_omhoog_sleutelbeen_30"), None, 0.42, (((0, 1, 0), False), ((0.8, 0.6, 0), False)), "stand_omhoog", True, (-0.27, -0.05, 1.55))


STAPPEN = {"haal": stap_haal, "bouw": stap_bouw, "blend": stap_blend, "standen": stap_standen, "beelden": stap_beelden}


def main(argv):
    import bpy  # noqa: F401  (brengt mathutils mee)

    p = Paden(*(os.path.abspath(a) for a in argv[:3]))
    for stap in argv[3:] or list(STAPPEN):
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))


if __name__ == "__main__":
    main(sys.argv[1:])
