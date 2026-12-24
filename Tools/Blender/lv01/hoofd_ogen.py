"""Zet de ogen van het MetaHuman-hoofd LV01 goed: oogbollen recht vooruit en op de irisafstand van het portret, met de oogleden mee.

Alleen punten in het ooggebied verschuiven. Aantal, volgorde, vlakken en UV's blijven gelijk, dus de rig en de weg terug naar
MetaHuman (u2_terugzetten.py van de proef op de desktop) blijven werken.

Gebruik (Python met bpy, numpy, scipy en PIL):
    python hoofd_ogen.py <map van de proef> <map met het Tripo-hoofd v1> <portret> <werkmap> [stap ...]
De map van de proef bevat MHC_tripo_v1_v2_teruggelezen.obj, tussenstappen/{x_star.obj, stand.npz, proefrig.dna} en scripts/{dna.py, rig.py}.
De map met het Tripo-hoofd bevat hoofd_tripo_mh.fbx. Stappen: meten zetten rig beelden. Zonder stap draait alles.

Rekenruimte: cm in ons eigen stelsel, z omhoog, hij kijkt langs -Y, zijn linkerkant op +x. "l" en "r" zijn zijn links en rechts.
"""

import json
import os
import pickle
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoofd_mh as hm  # noqa: E402  (lezen, schrijven, spiegelbeeld van het net)
import hoofd_tripo as ht  # noqa: E402  (mesh, materiaal)

# de onderdelen van MetaHuman in de volgorde van x_star.obj
DEEL = ("huid", "tanden", "speeksel", "oog_l", "oog_r", "oogschil", "wimpers", "oogrand", "traanheuvel")
OFF = np.cumsum([0, 24049, 4246, 660, 770, 770, 552, 2144, 268, 386])
N = OFF[1]
KANT = {"l": 1, "r": -1}
VOORUIT = np.array([0.0, -1.0, 0.0])
IRISSTRAAL, PUPILSTRAAL = 0.54, 0.175  # cm, gemeten op het portret; alleen voor de beelden

# Instellingen van de verplaatsing, in cm. Het portret geeft 62,7 mm irisafstand (95%: 61,5 tot 64,2). 62,0 is wat past terwijl geen
# zichtbaar huidpunt meer dan 3 mm beweegt en de ogen in de proefrig beter sluiten dan eerst. Minder SCHUIF laat de buitenhoek openstaan.
IRIS_HALF = 0.5 * 6.20  # halve irisafstand
SCHUIF = 0.20  # zijwaartse verschuiving van het gebied rond elk oog
IRIS_Z = 170.38  # gezamenlijke hoogte van beide irissen
OOG_Y = {"l": 0.10, "r": 0.05}  # verschuiving van de oogbol naar achteren
SPELING = (0.022, 0.042)  # afstand van lidrand tot oogbol
BEREIK, DEMPING = 1.3, 0.02  # hoe ver de passing uitloopt, en hoe soepel ze de steunpunten volgt


def deel(x, naam):
    k = DEEL.index(naam)
    return x[OFF[k]:OFF[k + 1]]


def punten(pad):
    with open(pad) as b:
        return np.array([r.split()[1:4] for r in b if r[:2] == "v "], float) * 100


class Invoer:
    def __init__(self, proef, werk):
        self.proef, self.werk = proef, werk
        sys.path.insert(0, os.path.join(proef, "scripts"))
        import dna
        import rig
        self.dna, self.rigmod = dna, rig
        s = np.load(os.path.join(proef, "tussenstappen", "stand.npz"))
        self.R, self.t = s["R"], s["t"]
        self.x = self.eigen(punten(os.path.join(proef, "tussenstappen", "x_star.obj")))
        self.obj = os.path.join(proef, "MHC_tripo_v1_v2_teruggelezen.obj")
        v, vt, d = hm.lees_obj(self.obj)
        self.f, self.ft = d["MH_huid"]
        assert np.abs(self.x[:N] - v * 100).max() < 1e-3, "x_star en de huid vallen niet samen"
        self.x[:N] = v * 100
        self.net = hm.Net(self.f, N)
        self.spiegel = hm.spiegelbeeld(vt, self.f, self.ft, N)
        pad = os.path.join(werk, "dna.pkl")
        if not os.path.exists(pad):
            with open(pad, "wb") as b:
                pickle.dump(dna.lees(os.path.join(proef, "tussenstappen", "proefrig.dna")), b)
        with open(pad, "rb") as b:
            self.d = pickle.load(b)
        self.tri = [self._driehoeken(k) for k in range(9)]
        self.tri[0] = self.f

    def _driehoeken(self, k):
        m = self.d["M"][k]
        return np.array([[m["lay"][g[0], 0], m["lay"][g[a], 0], m["lay"][g[a + 1], 0]] for g in m["vl"] for a in range(1, len(g) - 1)])

    def eigen(self, q):
        """Van de stand van het personage naar ons eigen stelsel."""
        return (q - self.t) @ self.R

    def personage(self, x):
        return x @ self.R.T + self.t


# ---------------------------------------------------------------------------------------------------------------------
# Meten op het net


def bol(q):
    """Middelpunt van de oogbol (passing op alles achter het hoornvlies), irismidden (punt 0 van de mesh) en kijkrichting."""
    m = np.linalg.norm(q - q[0], axis=1) > 1.0
    a = np.linalg.lstsq(np.c_[2 * q[m], np.ones(m.sum())], (q[m] ** 2).sum(1), rcond=None)[0]
    r = q[0] - a[:3]
    return a[:3], q[0], r / np.linalg.norm(r)


class Schil:
    """De oogbol als afstand langs de straal uit zijn middelpunt. `speling` in cm, negatief is in de bol."""

    def __init__(self, q, f):
        self.c = bol(q)[0]
        self.b = BVHTree.FromPolygons(q.tolist(), f.tolist())

    def straal(self, u):
        c = Vector(self.c)
        return np.array([self.b.ray_cast(c, Vector(w))[3] for w in u])

    def speling(self, p):
        w = p - self.c
        r = np.linalg.norm(w, axis=1)
        return r - self.straal(w / r[:, None])


def zicht(huid, f, oog, fo, richting=0.0, stap=0.01):
    """Recht van voren (of `richting` graden opzij) kijken naar een oog, zonder perspectief.

    Geeft het masker van de zichtbare oogbol, de coördinaten van kolommen en rijen, en de diepte van huid en oogbol."""
    a = np.radians(richting)
    kijk, rechts = np.array([np.sin(a), np.cos(a), 0]), np.array([np.cos(a), -np.sin(a), 0])
    c = bol(oog)[0]
    xs, zs = np.arange(-1.6, 1.6, stap), np.arange(0.9, -0.9, -stap)
    k = np.linalg.norm(huid - c, axis=1) < 4.5
    bh, bo = BVHTree.FromPolygons(huid.tolist(), f[k[f].all(1)].tolist()), BVHTree.FromPolygons(oog.tolist(), fo.tolist())
    w, start = Vector(kijk), c - kijk * 6
    dh, do = np.full((len(zs), len(xs)), np.inf), np.full((len(zs), len(xs)), np.inf)
    for i, z in enumerate(zs):
        for j, x in enumerate(xs):
            o = Vector(start + rechts * x + np.array([0, 0, z]))
            t = bo.ray_cast(o, w)
            if t[0] is not None:
                do[i, j] = t[3]
                t = bh.ray_cast(o, w)
                if t[0] is not None:
                    dh[i, j] = t[3]
    return do < dh, xs + c @ rechts, zs + c[2], dh, do


def lidrand_speling(m, dh, do):
    """Hoe ver de huid net naast de zichtbare oogbol ervoor ligt (mm), boven en onder, zoals `rand` in r2b.py."""
    uit = []
    for as_, d in ((0, -1), (0, 1)):
        r = np.roll(m, d, as_) & ~m & np.isfinite(do) & np.isfinite(dh)
        uit.append((do[r] - dh[r]) * 10)
    return np.concatenate(uit)


def meet_oog(inv, x, kant):
    q, fo = deel(x, "oog_" + kant), inv.tri[DEEL.index("oog_" + kant)]
    c, iris, as_ = bol(q)
    m, xs, zs, dh, do = zicht(x[:N], inv.f, q, fo)
    kol, rij = np.flatnonzero(m.any(0)), np.flatnonzero(m.any(1))
    s = lidrand_speling(m, dh, do)
    midden = np.array([(xs[kol[0]] + xs[kol[-1]]) / 2, (zs[rij[0]] + zs[rij[-1]]) / 2])
    return {"midden_oogbol_cm": c.round(3).tolist(), "iris_cm": iris.round(3).tolist(),
            "kijkrichting_graden": {"naar_buiten": round(float(np.degrees(np.arctan2(as_[0] * KANT[kant], -as_[1]))), 2), "omhoog": round(float(np.degrees(np.arcsin(as_[2]))), 2)},
            "opening_x_cm": [round(float(xs[kol[0]]), 3), round(float(xs[kol[-1]]), 3)], "opening_z_cm": [round(float(zs[rij[-1]]), 3), round(float(zs[rij[0]]), 3)],
            "opening_midden_cm": midden.round(3).tolist(), "iris_naast_midden_opening_mm": {"naar_buiten": round(float((iris[0] - midden[0]) * KANT[kant] * 10), 2), "omhoog": round(float((iris[2] - midden[1]) * 10), 2)},
            "opening_hoogte_mm": round(float((m[:, np.abs(xs - iris[0]) < 0.03].sum(0).mean()) * 0.1), 2), "zichtbaar_mm2": round(float(m.sum() * 0.01), 1),
            "lidrand_voor_oogbol_mm": {"mediaan": round(float(np.median(s)), 2), "p5": round(float(np.percentile(s, 5)), 2), "p95": round(float(np.percentile(s, 95)), 2), "kleinste": round(float(s.min()), 2),
                                       "deel_onder_0.1_pct": round(100 * float((s < 0.1).mean())), "deel_0.2_tot_0.5_pct": round(100 * float(((s >= 0.2) & (s <= 0.5)).mean()))}}


def meet(inv, x):
    c = {k: meet_oog(inv, x, k) for k in "lr"}
    a, b = c["l"], c["r"]
    c["irisafstand_mm"] = round(10 * float(np.linalg.norm(np.subtract(a["iris_cm"], b["iris_cm"]))), 2)
    c["afstand_oogbolmiddelpunten_mm"] = round(10 * float(np.linalg.norm(np.subtract(a["midden_oogbol_cm"], b["midden_oogbol_cm"]))), 2)
    c["afstand_openingen_mm"] = round(10 * (a["opening_midden_cm"][0] - b["opening_midden_cm"][0]), 2)
    return c


def gezichtsmidden(inv):
    """x van het spiegelvlak: mediaan over puntenparen links en rechts, hele hoofd boven de kin."""
    h = inv.x[:N]
    m = h[:, 2] > 165
    return float(np.median((h[m, 0] + h[inv.spiegel[m], 0]) / 2))


# ---------------------------------------------------------------------------------------------------------------------
# Stap meten: het portret

# Beeldpunt in LV01-gezicht.png, dezelfde plek op het hoofd (x, z in cm; de diepte komt van het Tripo-hoofd) en de onzekerheid in beeldpunten.
# Geen enkel punt ligt op de ogen zelf. Alles met het oog aangewezen op uitvergrotingen met raster.
PORTRET = {"neusvleugel r": ((476.8, 643), (-1.59, 166.4), 1), "neusvleugel l": ((609.7, 638), (1.91, 166.45), 1), "neus onder": ((542, 678), (0.10, 165.43), 1.5),
           "neusgat r": ((497, 651), (-1.06, 166.12), 2), "neusgat l": ((588, 647), (1.38, 166.2), 2), "neuswortelplooi": ((530, 489), (-0.05, 170.42), 2),
           "frons r": ((505.5, 455), (-0.80, 171.4), 2.5), "frons l": ((539, 460), (0.1, 171.3), 2.5), "frons r boven": ((503, 393), (-0.95, 173.1), 3),
           "frons l boven": ((533, 395), (-0.05, 173.05), 3), "mondlijn": ((552, 760), (0.35, 163.25), 3), "oorlel r": ((307, 683), (-6.75, 165.8), 3),
           "oorlel l": ((798, 651), (6.7, 165.95), 3), "wal r": ((405, 585), (-3.2, 168.15), 4), "wal l": ((650, 573), (3.35, 168.4), 4)}
# in dezelfde diepte als de ogen: iris, grens tussen traanheuvel en oogwit, binnenste ooghoek, buitenste zichtbare oogwit
OOGPUNT = {"iris": ((419.9, 502.5), (651.7, 487.0)), "traanheuvel": ((460, 513), (611.5, 501)), "binnenhoek": ((477, 516), (591, 508)), "buitenhoek": ((383, 513), (690, 495))}
IRIS_PX = 40.3  # middellijn van de iris
DRAAI = np.array([0, -12.0, 169.0])


class Camera:
    """Vrije camera voor het portret: draaien (3), schaal op 12 cm voor de as (beeldpunten per cm) en beeldmidden (2), bij een vaste afstand."""

    def __init__(self, k, afstand):
        self.k, self.d, self.m = k, afstand, Rotation.from_rotvec(k[:3]).as_matrix()

    def beeld(self, p):
        r = (p - DRAAI) @ self.m.T
        s = self.k[3] * self.d / (self.d + r[:, 1])
        return np.stack([self.k[4] + r[:, 0] * s, self.k[5] - r[:, 2] * s], 1)

    def op_diepte(self, px, y):
        r = np.array([(px[0] - self.k[4]) / (self.k[3] * self.d), 1, -(px[1] - self.k[5]) / (self.k[3] * self.d)]) @ self.m
        o = np.array([0, -self.d, 0]) @ self.m + DRAAI
        return o + r * (y - o[1]) / r[1]


def _pas_camera(p3, px, sigma, w, afstand):
    k = least_squares(lambda k: ((Camera(k, afstand).beeld(p3) - px) * (w / sigma)[:, None]).ravel(), [0, 0, 0, 37, 540, 540], loss="soft_l1").x
    return Camera(k, afstand)


def meten(inv, tripo, werk):
    ht.leeg()
    p, f = hm.laad_v1_laag(tripo)
    p = p * 100
    np.savez(os.path.join(werk, "tripo.npz"), p=p, f=f)
    boom = BVHTree.FromPolygons(p.tolist(), f.tolist())
    p3 = np.array([[x, boom.ray_cast(Vector((x, -30, z)), Vector((0, 1, 0)))[0].y, z] for _, (x, z), _ in PORTRET.values()])
    px, sigma = np.array([a[0] for a in PORTRET.values()], float), np.array([a[2] for a in PORTRET.values()], float)
    iris_y = [bol(deel(inv.x, "oog_" + k))[1][1] for k in "rl"]
    c = {"irisafstand_mm_per_camera_afstand_cm": {}}

    def afstand(cam, paar, y):
        return 10 * float(np.linalg.norm(cam.op_diepte(paar[0], y[0]) - cam.op_diepte(paar[1], y[1])))
    for d in (50, 70, 100, 125, 200, 1000):
        cam = _pas_camera(p3, px, sigma, np.ones(len(px)), d)
        c["irisafstand_mm_per_camera_afstand_cm"][d] = round(afstand(cam, OOGPUNT["iris"], iris_y), 1)
        if d == 125:
            np.savez(os.path.join(werk, "camera.npz"), k=cam.k, d=d)
            c["portret_in_ons_stelsel_x_cm"] = {n: [round(float(cam.op_diepte(q, y - (0 if n == "iris" else -0.3))[0]), 2) for q, y in zip(paar, iris_y)] for n, paar in OOGPUNT.items()}
            c["iris_middellijn_mm"] = round(IRIS_PX / cam.k[3] * 10, 1)
    rng, u = np.random.default_rng(0), []
    for _ in range(300):
        w = rng.choice([0, 1.0], len(px), p=[0.25, 0.75])
        cam = _pas_camera(p3, px + rng.normal(size=px.shape) * sigma[:, None], sigma, w, rng.uniform(60, 200))
        u.append(afstand(cam, np.array(OOGPUNT["iris"]) + rng.normal(size=(2, 2)) * 0.7, iris_y))
    c["irisafstand_mm"] = {"mediaan": round(float(np.median(u)), 1), "95pct": np.percentile(u, [2.5, 97.5]).round(1).tolist()}
    # hetzelfde als kale verhoudingen, zonder camera
    lang = {n: float(np.linalg.norm(np.subtract(*a))) for n, a in OOGPUNT.items()}
    lang["neusvleugels"] = float(np.linalg.norm(px[0] - px[1]))
    c["portret_px"] = {n: round(a, 1) for n, a in lang.items()}
    # op ons hoofd en op Tripo v1, met het oog aangewezen op beelden zonder perspectief met raster van 2 mm
    ons = {"neusvleugels": 35.2, "traanheuvel": 40.0, "binnenhoek": 30.8, "buitenhoek": 80.3}
    trip = {"neusvleugels": 35.2, "traanheuvel": 40.1, "binnenhoek": 30.5, "buitenhoek": 80.6}
    c["ons_hoofd_mm"], c["tripo_v1_mm"] = ons, trip
    c["irisafstand_uit_verhouding_mm"] = {n: round(lang["iris"] / lang[n] * a, 1) for n, a in ons.items()}
    # Tripo v1 heeft de lidrand op dezelfde plek? afstand van onze lidrandpunten tot het Tripo-oppervlak
    boven = {}
    for k in "lr":
        s = Schil(deel(inv.x, "oog_" + k), inv.tri[DEEL.index("oog_" + k)])
        i = np.flatnonzero(np.linalg.norm(inv.x[:N] - s.c, axis=1) < 1.6)
        rand = i[np.abs(s.speling(inv.x[i])) < 0.03]
        boven[k] = round(10 * float(np.median([boom.find_nearest(Vector(q))[3] for q in inv.x[rand]])), 2)
    c["lidrand_MetaHuman_tot_Tripo_v1_mediaan_mm"] = boven
    return c


# ---------------------------------------------------------------------------------------------------------------------
# Stap zetten


def gebied(q, c, mid, kant):
    """Gewicht van de zijwaartse verschuiving: 1 rond het oog met de wal en de plooi, 0 vanaf 33 mm en op de neusrug."""
    buiten = ht._zacht((3.3 - np.linalg.norm(q - c, axis=1)) / (3.3 - 1.7))
    return buiten * ht._zacht(((q[:, 0] - mid) * KANT[kant] - 0.5) / 1.4)


def oogzak(inv, kant):
    """Punten van de zak achter de lidrand (die lopen door de oogbol heen) en de lidrand zelf: de ring er vlak voor."""
    h = inv.x[:N]
    s = Schil(deel(inv.x, "oog_" + kant), inv.tri[DEEL.index("oog_" + kant)])
    i = np.flatnonzero((np.linalg.norm(h - s.c, axis=1) < 1.75) & (h[:, 1] < s.c[1] + 0.3))
    diep = np.zeros(N, bool)
    diep[i[s.speling(h[i]) < -0.02]] = True
    # alleen het stuk dat samenhangt met het diepste punt
    zak = np.zeros(N, bool)
    zak[i[s.speling(h[i]).argmin()]] = True
    for _ in range(200):
        n = inv.net.groei(zak, 1) & diep
        if n.sum() == zak.sum():
            break
        zak = n | zak
    ring = inv.net.groei(zak, 1) & ~zak
    return zak, ring


class Veld:
    """Verplaatsing in de ruimte uit losse steunpunten (Wendland, eindig bereik): dikte en vorm van de leden gaan als geheel mee."""

    def __init__(self, bereik):
        self.bereik, self.punt, self.w = bereik, np.zeros((0, 3)), np.zeros((0, 3))

    def _kern(self, q, p):
        r = np.minimum(np.linalg.norm(q[:, None] - p[None], axis=2) / self.bereik, 1)
        return (1 - r) ** 4 * (4 * r + 1)

    def pas(self, punt, d, demping):
        self.punt = punt
        self.w = np.linalg.solve(self._kern(punt, punt) + demping * np.eye(len(punt)), d)

    def __call__(self, q):
        uit = np.zeros((len(q), 3))
        if len(self.punt):
            i = np.flatnonzero(cKDTree(self.punt).query(q, distance_upper_bound=self.bereik)[0] < self.bereik)
            uit[i] = self._kern(q[i], self.punt) @ self.w
        return uit


def _zet_bol(q, midden):
    """Draait de oogbol als star geheel recht vooruit en zet zijn middelpunt op `midden`. Geeft punten, draaiing, oud en nieuw middelpunt."""
    c, _, as_ = bol(q)
    d = Rotation.align_vectors([VOORUIT], [as_])[0].as_matrix()
    c2 = np.array(midden)
    return (q - c) @ d.T + c2, d, c, c2


def _pas_oog(inv, x, kant, zak, ring):
    """Legt de lidrand vlak voor de verplaatste oogbol. Geeft het veld waarmee huid, wimpers en gewrichten meegaan."""
    s = Schil(deel(x, "oog_" + kant), inv.tri[DEEL.index("oog_" + kant)])
    h = x[:N]
    k = np.flatnonzero((np.linalg.norm(h - s.c, axis=1) < 1.9) & (h[:, 1] < s.c[1] + 0.5) & ~zak)
    rand = ring[k]
    p, doel, actief = h[k], np.zeros((len(k), 3)), rand.copy()
    veld = Veld(BEREIK)
    lo, hi = SPELING
    for _ in range(25):
        y = p + veld(p)
        sp = s.speling(y)
        nodig = np.maximum(lo - sp, 0) + np.where(rand, np.minimum(hi - sp, 0), 0)
        if np.abs(nodig).max() < 1e-3:
            break
        actief |= nodig > 1e-3
        u = (y - s.c) / np.linalg.norm(y - s.c, axis=1)[:, None]
        doel = veld(p) + u * nodig[:, None]
        veld.pas(p[actief], doel[actief], DEMPING)
    return veld


def zetten(inv, werk):
    x0 = inv.x
    x = x0.copy()
    mid = gezichtsmidden(inv)
    stand = {"mid": mid}
    huid_stap = np.zeros((N, 3))
    for kant, teken in KANT.items():
        naam = "oog_" + kant
        k = DEEL.index(naam)
        c0 = bol(deel(x0, naam))[0]
        zak, ring = oogzak(inv, kant)
        schuif = np.array([teken * SCHUIF, 0, 0])
        w = gebied(x0, c0, mid, kant)
        for n in ("huid", "oogschil", "wimpers", "oogrand", "traanheuvel"):
            i = DEEL.index(n)
            j = np.arange(OFF[i], OFF[i + 1])
            x[j] += w[j, None] * schuif
        q, d, c, c2 = _zet_bol(deel(x0, naam), (mid + teken * IRIS_HALF, c0[1] + OOG_Y[kant], IRIS_Z))
        x[OFF[k]:OFF[k + 1]] = q
        veld = _pas_oog(inv, x, kant, zak, ring)
        pas = veld(x[:N])
        huid_stap += pas
        oud, nieuw = Schil(deel(x0, naam), inv.tri[k]), Schil(q, inv.tri[k])
        for n in ("oogschil", "wimpers", "oogrand", "traanheuvel"):
            i = DEEL.index(n)
            j = np.arange(OFF[i], OFF[i + 1])
            j = j[x0[j, 0] * teken > 0]
            x[j] += veld(x[j])
            if n in ("oogschil", "oogrand"):  # deze liggen op de oogbol: even ver ervoor als eerst
                s0 = oud.speling(x0[j])
                u = (x[j] - nieuw.c) / np.linalg.norm(x[j] - nieuw.c, axis=1)[:, None]
                x[j] += u * np.maximum(s0 - nieuw.speling(x[j]), 0)[:, None]
        stand[kant] = {"c0": c, "c1": c2, "draai": d, "zak": zak, "ring": ring, "veld": veld}
        print("  oog %s: bol %s mm verplaatst, passing grootste %.2f mm op %d punten" % (kant, ((c2 - c) * 10).round(2), 10 * np.linalg.norm(pas, axis=1).max(), (np.linalg.norm(pas, axis=1) > 0.005).sum()))
    x[:N] += huid_stap
    with open(os.path.join(werk, "stand_ogen.pkl"), "wb") as b:
        pickle.dump({**stand, "x": x, "pas": huid_stap}, b)
    return toets(inv, x, stand, huid_stap)


def toets(inv, x, stand, pas):
    x0 = inv.x
    af = 10 * np.linalg.norm(x - x0, axis=1)
    c = {k: stand[k]["c0"] for k in "lr"}
    buiten = np.min([np.linalg.norm(x0[:N] - c[k], axis=1) for k in "lr"], axis=0) > 3.5
    n0, a0 = hm.vlaknormaal(x0[:N], inv.f)
    n1, a1 = hm.vlaknormaal(x[:N], inv.f)
    zak = stand["l"]["zak"] | stand["r"]["zak"]
    zv = ~zak[inv.f].any(1)
    om = (n0 * n1).sum(1) < 0
    door = {}
    for k in "lr":
        s = Schil(deel(x, "oog_" + k), inv.tri[DEEL.index("oog_" + k)])
        i = np.flatnonzero(~stand[k]["zak"] & (np.linalg.norm(x[:N] - s.c, axis=1) < 1.9) & (x[:N, 1] < s.c[1] + 0.5))
        sp = 10 * s.speling(x[i])
        r = 10 * s.speling(x[np.flatnonzero(stand[k]["ring"])])
        door[k] = {"huidpunten_in_de_oogbol": int((sp < 0).sum()), "kleinste_speling_mm": round(float(sp.min()), 3), "lidrandpunten_mm": [round(float(a), 2) for a in np.percentile(r, [0, 5, 50, 95, 100])]}
    oor = inv.x[:N, 0] < -6.2
    return {"grootste_verplaatsing_buiten_35mm_mm": round(float(af[:N][buiten].max()), 4), "grootste_verplaatsing_huid_mm": round(float(af[:N][~zak].max()), 2),
            "grootste_verplaatsing_passing_mm": round(float(10 * np.linalg.norm(pas[~zak], axis=1).max()), 2), "verplaatste_huidpunten": int((af[:N] > 0.01).sum()),
            "tanden_mm": float(af[OFF[1]:OFF[2]].max()), "rechteroor_mm": round(float(af[:N][oor].max()), 4),
            "omgeklapte_vlakken_buiten_de_zak": int((om & zv).sum()), "vlakoppervlak_min_max": [round(float(t), 2) for t in ((a1 / a0)[zv].min(), (a1 / a0)[zv].max())], "speling": door}


def lever(inv, x, werk):
    p = inv.personage(x)
    with open(os.path.join(werk, "doel_ogen.txt"), "w") as b:
        b.writelines("%.6f %.6f %.6f\n" % tuple(q) for q in p)
    doel = os.path.join(werk, "MHC_tripo_v1_huid_v3.obj")
    hm.schrijf_obj(inv.obj, doel, x[:N] / 100)
    with open(os.path.join(werk, "ogen_v3.obj"), "w") as b:
        b.write("# Oogbollen, meter, z omhoog, kijkt langs -Y\n")
        start, ustart = 1, 1
        for kant in "lr":
            k = DEEL.index("oog_" + kant)
            m = inv.d["M"][k]
            b.write("o MH_oogbol_%s\n" % kant)
            b.writelines("v %.6f %.6f %.6f\n" % tuple(q) for q in deel(x, "oog_" + kant) / 100)
            b.writelines("vt %.6f %.6f\n" % tuple(q) for q in m["uv"])
            for g in m["vl"]:
                b.write("f " + " ".join("%d/%d" % (m["lay"][h, 0] + start, m["lay"][h, 1] + ustart) for h in g) + "\n")
            start, ustart = start + len(m["V"]), ustart + len(m["uv"])
    # teruglezen
    terug = np.loadtxt(os.path.join(werk, "doel_ogen.txt"))
    a, b = hm.lees_obj(inv.obj), hm.lees_obj(doel)
    return {"doel_regels": len(terug), "doel_afronding_mm": round(float(10 * np.abs(terug - p).max()), 5), "uv_gelijk": bool(np.array_equal(a[1], b[1])),
            "vlakken_gelijk": all(np.array_equal(a[2]["MH_huid"][i], b[2]["MH_huid"][i]) for i in (0, 1)), "huid_afronding_mm": round(float(10 * np.abs(b[0] * 100 - x[:N]).max()), 5),
            "ogen_punten": len(punten(os.path.join(werk, "ogen_v3.obj")))}


# ---------------------------------------------------------------------------------------------------------------------
# Stap rig

NAARDNA = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # onze assen (x, y, z) naar die van de DNA (x, z, -y)
STANDEN = {"neutraal": {}, "eyeBlink 1": {"eyeBlink": 1}, "eyeBlink 1 + eyeLowerLidUp 1": {"eyeBlink": 1, "eyeLowerLidUp": 1}, "rust": {"eyeBlink": 0.38, "browDown": 0.3}}


def rig(inv, st):
    uit, vormen = {}, {}
    for naam, x in (("voor", inv.x), ("na", st["x"])):
        r = inv.rigmod.Rig(inv.d)
        if naam == "na":
            j = inv.eigen(r.Wt @ NAARDNA)  # gewrichten in ons stelsel
            j2 = j.copy()
            for kant, teken in KANT.items():
                c0, c1, d = st[kant]["c0"], st[kant]["c1"], st[kant]["draai"]
                oog = j[r.d["gewricht"].index("FACIAL_%s_Eye" % kant.upper())]
                om = np.linalg.norm(j - oog, axis=1) < 0.05
                rest = ~om
                # dezelfde verschuiving en passing als de huid
                q = j + gebied(j, c0, st["mid"], kant)[:, None] * [teken * SCHUIF, 0, 0]
                j2[rest] += (q - j + st[kant]["veld"](q))[rest]
                j2[om] = (j[om] - c0) @ d.T + c1
                print("  oog %s: %d gewrichten op het middelpunt, %d andere mee verschoven" % (kant, om.sum(), ((np.linalg.norm(j2 - j, axis=1) > 1e-3) & ~om & (j[:, 0] * teken > 0)).sum()))
            r.zet_gewrichten(inv.personage(j2) @ NAARDNA.T)
        ms = [(inv.personage(deel(x, DEEL[k])) @ NAARDNA.T, k) for k in (0, 3, 4)]
        uit[naam] = {}
        for stand, bes in STANDEN.items():
            v = [inv.eigen(a @ NAARDNA) for a in r.pose({k + z: w for k, w in bes.items() for z in "LR"}, ms)]
            vormen[naam, stand] = v
            c = {}
            if stand == "neutraal":
                c["rust_blijft_rust_mm"] = round(10 * float(max(np.abs(a - deel(x, DEEL[k])).max() for a, k in zip(v, (0, 3, 4)))), 5)
            for i, kant in ((1, "l"), (2, "r")):
                fo = inv.tri[2 + i]
                m, xs, zs, dh, do = zicht(v[0], inv.f, v[i], fo, stap=0.005)
                iris = bol(v[i])[1]
                buiten = (xs - iris[0]) * KANT[kant] > 0.5
                s = Schil(v[i], fo)
                k = np.flatnonzero(~st[kant]["zak"] & (np.linalg.norm(v[0] - s.c, axis=1) < 1.9) & (v[0][:, 1] < s.c[1] + 0.3))
                sp = 10 * s.speling(v[0][k])
                c[kant] = {"spleet_bij_iris_mm": round(float(m[:, np.abs(xs - iris[0]) < 0.03].sum(0).mean() * 0.05), 2), "grootste_spleet_mm": round(float(m.sum(0).max() * 0.05), 2), "zichtbaar_mm2": round(float(m.sum() * 0.0025), 2),
                           "waarvan_buitenhoek_mm2": round(float(m[:, buiten].sum() * 0.0025), 2),
                           "schuin_30_mm2": [round(float(zicht(v[0], inv.f, v[i], fo, g)[0].sum() * 0.01), 1) for g in (30, -30)],
                           "huidpunten_in_oogbol": int((sp < -0.05).sum()), "diepste_mm": round(float(sp.min()), 2)}
            uit[naam][stand] = c
            print(" ", naam, stand, json.dumps(c))
    with open(os.path.join(inv.werk, "standen.pkl"), "wb") as b:
        pickle.dump(vormen, b)
    return uit


# ---------------------------------------------------------------------------------------------------------------------
# Stap beelden


def _oogstof(naam, c, as_):
    """Oogwit, donkere iris en pupil naar de hoek met de kijkrichting."""
    m = ht._materiaal(naam, (0.4,) * 3, 0.3)
    t = m.node_tree
    g, af, pr, kl = (t.nodes.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeValToRGB"))
    n = t.nodes.new("ShaderNodeVectorMath")
    af.operation, n.operation, pr.operation = "SUBTRACT", "NORMALIZE", "DOT_PRODUCT"
    af.inputs[1].default_value, pr.inputs[1].default_value = c, as_
    t.links.new(g.outputs["Position"], af.inputs[0])
    t.links.new(af.outputs[0], n.inputs[0])
    t.links.new(n.outputs[0], pr.inputs[0])
    t.links.new(pr.outputs["Value"], kl.inputs[0])
    e = kl.color_ramp.elements
    kl.color_ramp.interpolation = "CONSTANT"
    e[0].position, e[0].color = 0.0, (0.42, 0.42, 0.42, 1)
    e[1].position, e[1].color = np.cos(np.arcsin(IRISSTRAAL / 1.17)), (0.05, 0.05, 0.05, 1)
    e = e.new(np.cos(np.arcsin(PUPILSTRAAL / 1.17)))
    e.color = (0.006, 0.006, 0.006, 1)
    t.links.new(kl.outputs[0], next(b for b in t.nodes if b.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return m


def _scene(inv, huid, ogen, traan=None):
    ht.leeg()
    o = ht.maak_mesh("huid", huid, inv.f)
    o.data.materials.append(hm.klei())
    for q, k in zip(ogen, (3, 4)):
        c, _, as_ = bol(q)
        b = ht.maak_mesh("oog%d" % k, q, inv.tri[k])
        b.data.materials.append(_oogstof("oog%d" % k, c, as_))
    if traan is not None:
        ht.maak_mesh("traan", traan, inv.tri[8]).data.materials.append(hm.klei())
    ht._scene(12)
    bpy.context.scene.render.threads_mode, bpy.context.scene.render.threads = "FIXED", 2


def _camera_portret(werk):
    """De camera van het portret (125 cm) in de vorm die ht._render verwacht."""
    s = np.load(os.path.join(werk, "camera.npz"))
    k, d = s["k"], float(s["d"])
    m = Rotation.from_rotvec(k[:3]).as_matrix()
    r, w, u = m
    return DRAAI - w * d, r, u, w, {"px_per_cm": k[3], "afstand": d, "punt": (k[4], k[5])}


def _opname_portret(werk, uit, vak):
    from unittest import mock
    with mock.patch.object(ht, "_camera", lambda naam: _camera_portret(werk)):
        ht._render("vrij", uit, vak)


def beelden(inv, st, werk, portret):
    from PIL import Image, ImageDraw, ImageFont
    los = os.path.join(werk, "los")
    os.makedirs(los, exist_ok=True)
    vrij = {"voor": ((0, -4, 169), 0, 0, 20, 24, 125), "driekwart": ((0, -4, 169), 30, 0, 21, 24, 125), "profiel": ((0, -4.8, 169), 90, 0, 24, 24, 125),
            "ogen": ((0.05, -11, 170.2), 0, 0, 12, 5.5, 125), "oog_r_schuin": ((-3.2, -11, 170.2), 40, 0, 6.5, 5, 125), "oog_l_schuin": ((3.2, -11, 170.2), -40, 0, 6.5, 5, 125)}
    vak = (250, 380, 850, 720)
    grens = os.path.getmtime(os.path.join(werk, "stand_ogen.pkl"))

    def nodig(namen):
        """Beelden die ontbreken of ouder zijn dan de huidige vorm: zo kan een afgebroken reeks verder."""
        return [n for n in namen if not os.path.exists(os.path.join(los, n + ".png")) or os.path.getmtime(os.path.join(los, n + ".png")) < grens]
    for naam, x in (("voor", inv.x), ("na", st["x"])):
        doe = nodig([naam + "_" + v for v in (*vrij, "portret", "portret_ogen")])
        if doe:
            _scene(inv, x[:N], (deel(x, "oog_l"), deel(x, "oog_r")), deel(x, "traanheuvel"))
        for n in doe:
            v, uit = n[len(naam) + 1:], os.path.join(los, n + ".png")
            if v in vrij:
                hm._opname(uit, vrij[v])
            else:
                _opname_portret(werk, uit, vak if v == "portret_ogen" else (170, 60, 890, 960))
    pad = os.path.join(werk, "standen.pkl")
    if os.path.exists(pad):
        with open(pad, "rb") as b:
            vormen = pickle.load(b)
        for (naam, stand), v in vormen.items():
            n = "stand_%s_%s" % (naam, stand.replace(" ", "_"))
            if stand != "neutraal" and nodig([n]):
                _scene(inv, v[0], v[1:])
                hm._opname(os.path.join(los, n + ".png"), vrij["ogen"])
    letter = ImageFont.load_default(18)

    def laad(n):
        return hm._plat(os.path.join(los, n + ".png"))

    def rij(paren, breed):
        """Beelden naast elkaar met een titel erboven, samen `breed` breed."""
        h = breed / sum(i.width / i.height for i, _ in paren)
        i2 = [(i.resize((max(1, round(i.width / i.height * h)), round(h)), 3), t) for i, t in paren]
        vel = Image.new("RGB", (breed, round(h) + 26), (40, 40, 40))
        d, a = ImageDraw.Draw(vel), 0
        for i, t in i2:
            vel.paste(i, (a, 26))
            d.text((a + 8, 3), t, fill=(255, 255, 255), font=letter)
            a += i.width
        return vel

    def stapel(rijen):
        vel = Image.new("RGB", (rijen[0].width, sum(r.height for r in rijen)))
        y = 0
        for r in rijen:
            vel.paste(r, (0, y))
            y += r.height
        return vel
    p = Image.open(portret).convert("L").convert("RGB")
    groot = p.crop((170, 60, 890, 960))
    for v in ("voor", "driekwart", "profiel"):
        rij([(laad("voor_" + v), v + ": voor"), (laad("na_" + v), "na")], 1200).save(os.path.join(werk, v + "-voor-na.jpg"), quality=92)
    rij([(groot, "portret"), (laad("na_portret"), "na, zelfde camera en schaal")], 1200).save(os.path.join(werk, "portret-naast-na.jpg"), quality=92)
    ogen = rij([(p.crop(vak), "portret"), (laad("voor_portret_ogen"), "voor"), (laad("na_portret_ogen"), "na")], 1200)
    ogen.save(os.path.join(werk, "ogen-naast-portret.jpg"), quality=92)
    rijen = [ogen, rij([(laad("voor_ogen"), "recht van voren: voor"), (laad("na_ogen"), "na")], 1200),
             rij([(laad("voor_oog_r_schuin"), "rechteroog schuin: voor"), (laad("na_oog_r_schuin"), "na"), (laad("voor_oog_l_schuin"), "linkeroog schuin: voor"), (laad("na_oog_l_schuin"), "na")], 1200)]
    if os.path.exists(pad):
        s = [n for n in STANDEN if n != "neutraal"]
        rigrijen = [rij([(laad("stand_%s_%s" % (naam, n.replace(" ", "_"))), "%s: %s" % (naam, n)) for n in s], 1200) for naam in ("voor", "na")]
        stapel(rigrijen).save(os.path.join(werk, "standen-voor-na.jpg"), quality=92)
        rijen += rigrijen
    hoofden = rij([(laad("%s_%s" % (a, v)), "%s: %s" % (v, a)) for v in ("voor", "driekwart", "profiel") for a in ("voor", "na")], 1200)
    stapel(rijen[:1] + [hoofden] + rijen[1:]).save(os.path.join(werk, "ogen-voor-na.jpg"), quality=92)


STAPPEN = ("meten", "zetten", "rig", "beelden")


def main(arg):
    if len(arg) < 4 or any(a not in STAPPEN for a in arg[4:]):
        sys.exit(__doc__)
    proef, tripo, portret, werk = map(os.path.abspath, arg[:4])
    os.makedirs(werk, exist_ok=True)
    doe = arg[4:] or STAPPEN
    pad = os.path.join(werk, "cijfers.json")
    c = {}
    if os.path.exists(pad):
        with open(pad) as b:
            c = json.load(b)
    inv = Invoer(proef, werk)
    for stap in STAPPEN:
        if stap not in doe:
            continue
        print("== " + stap, flush=True)
        if stap == "meten":
            c["portret"] = meten(inv, tripo, werk)
            c["voor"] = meet(inv, inv.x)
            c["midden_gezicht_x_cm"] = round(gezichtsmidden(inv), 3)
            print(json.dumps(c["portret"], indent=1), json.dumps(c["voor"], indent=1))
        elif stap == "zetten":
            c["toets"] = zetten(inv, werk)
            st = pickle.load(open(os.path.join(werk, "stand_ogen.pkl"), "rb"))
            c["na"], c["bestanden"] = meet(inv, st["x"]), lever(inv, st["x"], werk)
            print(json.dumps({k: c[k] for k in ("toets", "na", "bestanden")}, indent=1))
        else:
            st = pickle.load(open(os.path.join(werk, "stand_ogen.pkl"), "rb"))
            if stap == "rig":
                c["standen"] = rig(inv, st)
            else:
                beelden(inv, st, werk, portret)
        with open(pad, "w") as b:
            json.dump(c, b, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
