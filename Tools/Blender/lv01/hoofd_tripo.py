"""Maakt van het ruwe hoofd uit Tripo het hoofd LV01_hoofd_tripo: op ware grootte, zonder kleren, met herstelde vorm en losse ogen.

Het ruwe model is een buste van 2,5 miljoen punten met UV's en textuur. De topologie en de UV's van gezicht, schedel en oren
blijven: alles wat aan de vorm verandert, is een verplaatsing van punten. Alleen de hals onder de snijlijn (waar kabels, hemd en
bretels zaten) wordt een nieuw oppervlak met een eigen textuur.

Rekenruimte: centimeter in de referentieruimte van hoofd.py (x opzij met zijn linkerkant op +x, hij kijkt naar -Y, vloer op z = 0).
Opgeleverd wordt in meter. Elke stap leest de tussenstand van de vorige uit de werkmap en bewaart zijn eigen, zodat een stap
apart opnieuw kan.

Gebruik (Python met bpy, of Blender met --background --python):
    python hoofd_tripo.py <tripo1.blend of .glb> <werkmap> <uitvoermap> <map met de kale portretten> [stap ...]
Stappen: laden plaatsen kleren vorm oppervlak ogen leveren panelen. Zonder stap draait alles in die volgorde.
"""

import math
import os
import shutil
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoofd  # noqa: E402  (camera's, omtrek en maten; wordt niet aangepast)

KAAL = hoofd.KAAL
SCHAAL0 = 28.5  # cm per eenheid van het Tripo-model, startwaarde voor de passing
AS_Y = -1.0  # y van de verticale as door de hals

# ---------------------------------------------------------------------------------------------------------------------
# Gereedschap


def _zacht(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _camera(naam):
    """Oogpunt en assen (rechts, op, vooruit) van een kaal portret."""
    k = KAAL[naam]
    a = math.radians(k["kanteling"])
    r, w, u = np.array(k["rechts"], float), np.array(k["vooruit"], float), np.array([0, 0, 1.0])
    return np.array(k["doel"], float) - w * k["afstand"], r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a), w, k


def beeldpunt(naam, p):
    """Punten in cm naar (kolom, rij, diepte) in het portret."""
    o, r, u, w, k = _camera(naam)
    q = np.asarray(p, float) - o
    d = q @ w
    s = k["px_per_cm"] * k["afstand"] / d
    return np.stack([k["punt"][0] + q @ r * s, k["punt"][1] - q @ u * s, d], -1)


def straal(naam, xy):
    """Oogpunt en richting van de lijn door een beeldpunt."""
    o, r, u, w, k = _camera(naam)
    s = k["px_per_cm"] * k["afstand"]
    d = w + r * (xy[0] - k["punt"][0]) / s - u * (xy[1] - k["punt"][1]) / s
    return o, d / np.linalg.norm(d)


def _draai(v):
    t = np.linalg.norm(v)
    if t < 1e-12:
        return np.eye(3)
    k = v / t
    m = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(t) * m + (1 - math.cos(t)) * m @ m


def maak_mesh(naam, p, f, uv=None, mat=None, collectie=None):
    """Mesh uit numpy; `uv` per hoek van elke driehoek."""
    m = bpy.data.meshes.new(naam)
    m.vertices.add(len(p))
    m.vertices.foreach_set("co", np.asarray(p, np.float32).ravel())
    m.loops.add(len(f) * 3)
    m.loops.foreach_set("vertex_index", np.asarray(f, np.int32).ravel())
    m.polygons.add(len(f))
    m.polygons.foreach_set("loop_start", np.arange(0, len(f) * 3, 3, dtype=np.int32))
    m.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    if mat is not None:
        m.polygons.foreach_set("material_index", np.asarray(mat, np.int32))
    if uv is not None:
        m.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    m.update(calc_edges=True)
    o = bpy.data.objects.new(naam, m)
    (collectie or bpy.context.scene.collection).objects.link(o)
    return o


def leeg():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def randen(f, n):
    """Unieke randen (a < b) en hoe vaak elke rand gebruikt wordt."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    k, aantal = np.unique(e.min(1).astype(np.int64) * n + e.max(1), return_counts=True)
    return np.stack([k // n, k % n], 1), aantal


def eilanden(e, n):
    """Per punt het laagste puntnummer van zijn samenhangende deel."""
    lab = np.arange(n)
    while True:
        a, b = lab[e[:, 0]], lab[e[:, 1]]
        anders = a != b
        if not anders.any():
            return lab
        np.minimum.at(lab, np.maximum(a, b)[anders], np.minimum(a, b)[anders])
        while True:
            hoger = lab[lab]
            if (hoger == lab).all():
                break
            lab = hoger


def normalen(p, f):
    a = p[f[:, 0]]
    v = np.cross(p[f[:, 1]] - a, p[f[:, 2]] - a)
    n = np.stack([sum(np.bincount(f[:, j], v[:, i], len(p)) for j in range(3)) for i in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


class Buren:
    """Gemiddelde over de buren langs de randen, voor gladstrijken op de mesh zelf."""

    def __init__(self, e, n):
        self.a, self.b, self.n = e[:, 0], e[:, 1], n
        self.graad = np.maximum(np.bincount(self.a, minlength=n) + np.bincount(self.b, minlength=n), 1)

    def gemiddeld(self, v):
        if v.ndim == 1:
            return (np.bincount(self.a, v[self.b], self.n) + np.bincount(self.b, v[self.a], self.n)) / self.graad
        return np.stack([self.gemiddeld(v[:, i]) for i in range(v.shape[1])], 1)

    def glad(self, v, keer, vast=None, kracht=0.6):
        for _ in range(keer):
            nieuw = v + (self.gemiddeld(v) - v) * kracht
            v = nieuw if vast is None else np.where(vast if v.ndim == 1 else vast[:, None], v, nieuw)
        return v


def strijk(p, e, w, keer, kracht=0.6):
    """Strijkt punten met gewicht w glad langs de mesh; de rest blijft staan."""
    w = np.asarray(w, float)
    doe = w > 0.004
    raakt = doe[e].any(1)
    lokaal, inv = np.unique(e[raakt], return_inverse=True)
    b = Buren(inv.reshape(-1, 2), len(lokaal))
    q = b.glad(p[lokaal], keer, vast=~doe[lokaal], kracht=kracht)
    p = p.copy()
    p[lokaal] += (q - p[lokaal]) * w[lokaal, None]
    return p


class Rooster:
    """Gladgestreken versies van een grootheid op het oppervlak, via een grof raster in de ruimte (snel, ook voor grote stralen)."""

    def __init__(self, p, cel):
        self.cel, self.laag = cel, p.min(0) - 6 * cel
        self.vorm = np.ceil((p.max(0) - self.laag) / cel).astype(int) + 7
        q = (p - self.laag) / cel
        self.i = np.floor(q).astype(np.int32)
        self.t = (q - self.i).astype(np.float32)

    def _hoeken(self):
        for a in range(8):
            d = np.array([a & 1, a >> 1 & 1, a >> 2])
            w = np.prod(np.where(d, self.t, 1 - self.t), 1)
            j = self.i + d
            yield (j[:, 0] * self.vorm[1] + j[:, 1]) * self.vorm[2] + j[:, 2], w

    def glad(self, v, sigma, gewicht=None):
        v = v[:, None] if v.ndim == 1 else v
        g = np.ones(len(v), np.float32) if gewicht is None else gewicht
        n = int(np.prod(self.vorm))
        som = np.zeros((v.shape[1] + 1, n))
        for k, w in self._hoeken():
            som[-1] += np.bincount(k, w * g, n)
            for c in range(v.shape[1]):
                som[c] += np.bincount(k, w * g * v[:, c], n)
        s = sigma / self.cel
        x = np.arange(-int(3 * s + 1), int(3 * s + 1) + 1)
        kern = np.exp(-0.5 * (x / s) ** 2)
        velden = [_vouw3(a.reshape(self.vorm).astype(np.float32), kern) for a in som]
        uit = np.zeros((len(v), v.shape[1] + 1), np.float32)
        for k, w in self._hoeken():
            for c, a in enumerate(velden):
                uit[:, c] += w * a.ravel()[k]
        uit = uit[:, :-1] / np.maximum(uit[:, -1:], 1e-9)
        return uit[:, 0] if uit.shape[1] == 1 else uit


def _vouw3(a, kern):
    for as_ in range(3):
        uit = np.zeros_like(a)
        r = len(kern) // 2
        for i, k in enumerate(kern):
            d = i - r
            if abs(d) >= a.shape[as_]:
                continue
            van = [slice(None)] * 3
            naar = [slice(None)] * 3
            van[as_] = slice(max(0, -d), a.shape[as_] - max(0, d))
            naar[as_] = slice(max(0, d), a.shape[as_] - max(0, -d))
            uit[tuple(naar)] += a[tuple(van)] * np.float32(k)
        a = uit
    return a


def _vouw2(a, sigma, rond=True):
    """Gaussische vervaging van een beeld (rij, kolom, ...); `rond` laat de kolommen in elkaar overlopen."""
    r = int(3 * sigma + 1)
    x = np.arange(-r, r + 1)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()
    vorm = a.shape
    a = a.reshape(vorm[0], vorm[1], -1)
    b = np.concatenate([a[:, -r:], a, a[:, :r]], 1) if rond else np.pad(a, ((0, 0), (r, r), (0, 0)), "edge")
    n = b.shape[1] + 2 * r
    f = np.fft.rfft(k, n)[None, :, None]
    b = np.fft.irfft(np.fft.rfft(b, n, 1) * f, n, 1)[:, 2 * r:2 * r + vorm[1]]
    b = np.pad(b, ((r, r), (0, 0), (0, 0)), "edge")
    n = b.shape[0] + 2 * r
    b = np.fft.irfft(np.fft.rfft(b, n, 0) * np.fft.rfft(k, n)[:, None, None], n, 0)[2 * r:2 * r + vorm[0]]
    return b.reshape(vorm)


def _azimut(p):
    """0 graden is recht naar voren, positief naar zijn linkerkant."""
    return np.degrees(np.arctan2(p[:, 0], -(p[:, 1] - AS_Y)))


def bewaar(werk, stap, **data):
    np.savez(os.path.join(werk, stap + ".npz"), **data)


def lees(werk, stap):
    return dict(np.load(os.path.join(werk, stap + ".npz")))


# ---------------------------------------------------------------------------------------------------------------------
# Stap 0 en 1: laden en plaatsen

# Herkenningspunten: beeldpunt in het portret, hetzelfde punt op het model in de startstand (hoofd.py's camera's), gewicht.
PUNTEN = {
    "voor": {"pupil r": ((418, 498), (398.8, 470.6), 1), "pupil l": ((648, 488), (630.6, 458), 1), "neusbasis": ((543, 672), (512, 641), 1),
             "neusvleugel r": ((476, 645.6), (449.5, 608), 0.6), "neusvleugel l": ((605, 639), (584, 604), 0.6),
             "mondlijn": ((548, 758), (524, 717.5), 1), "mondhoek r": ((455, 762.5), (436, 730), 0.4), "neuswortel": ((526, 491), (505, 460), 1),
             "oorlel r": ((303, 665), (319, 634), 1), "oorlel l": ((764, 657), (750.6, 620), 1), "oortop r": ((245, 437), (267, 422), 1),
             "oortop l": ((801, 430), (791, 414), 1), "kin": ((550, 905), (518, 862), 1)},
    "zij": {"hoornvlies": ((776.7, 480), (738.7, 458.7), 1), "neuspunt": ((924, 616.7), (902, 580), 0.7), "neusbasis": ((845, 656), (821, 619), 1),
            "neusvleugel": ((792, 616.7), (768, 590), 0.6), "oortop": ((380, 408), (353, 406), 1), "oorlel": ((433, 671), (423, 655), 1),
            "tragus": ((446.7, 526.7), (426.7, 503), 1), "oor achter": ((321, 487), (306, 473), 0.7), "kin voor": ((829, 853), (812, 803), 1), "kin onder": ((776.7, 907), (761, 862), 1)}}
# Hoe zwaar elke zone van de omtrek telt bij het passen. Achterhoofd en neuspunt tellen licht: daar zit een echte vormfout.
ZONES = {"voor": {"kruin": 1, "slaap": 1, "oor": 0.5, "kaakhoek": 0.5},
         "zij": {"voorhoofd": 1, "wenkbrauwboog": 1, "neusrug": 0.7, "neuspunt": 0.3, "bovenlip": 0.7, "lippen": 0.5, "kin": 0.7, "onderkin": 0.3,
                 "kruin": 1, "achterhoofd": 0.25, "nek": 0.5}}
DRAAIPUNT = np.array([0, -4.5, 169.5])


def _toestand(x, p):
    """Draaien (3 hoeken in rad), schalen (log) en schuiven (3) rond DRAAIPUNT."""
    return (p - DRAAIPUNT) @ _draai(x[:3]).T * math.exp(x[3]) + DRAAIPUNT + x[4:7]


def laden(bron, werk):
    if bron.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=bron)
    else:
        leeg()
        bpy.ops.import_scene.gltf(filepath=bron)
    o = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    m = o.data
    p = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", p)
    w = np.array(o.matrix_world)
    p = p.reshape(-1, 3).astype(float) @ w[:3, :3].T + w[:3, 3]
    f = np.empty(len(m.loops), np.int32)
    m.loops.foreach_get("vertex_index", f)
    uv = np.empty(len(m.loops) * 2, np.float32)
    m.uv_layers[0].data.foreach_get("uv", uv)
    # punten die alleen door een UV-naad dubbel zijn, weer samen
    p, inv = np.unique(p.astype(np.float32), axis=0, return_inverse=True)
    f = inv.reshape(-1)[f].reshape(-1, 3).astype(np.int32)
    for b in bpy.data.images:
        soort = next((s for s in ("basecolor", "normal", "rm") if b.name.endswith(s)), None)
        if soort:
            with open(os.path.join(werk, "tex_%s.jpg" % soort), "wb") as uit:
                uit.write(b.packed_file.data)
    # van "kijkt langs +X" naar "kijkt langs -Y", met een startschaal
    p = np.stack([p[:, 1], -p[:, 0], p[:, 2]], 1).astype(float) * SCHAAL0
    p[:, 2] += 180.95 - p[:, 2].max()
    p[:, 1] += -15.4 - p[np.abs(p[:, 0]) < 2][:, 1].min()
    bewaar(werk, "s0", p=p, f=f, uv=uv.reshape(-1, 3, 2))
    print("geladen: %d punten, %d driehoeken" % (len(p), len(f)))


def omtrek(naam, p):
    """De omtrek van een dichte puntenwolk in een portretcamera: kolommen, rijen en per beeldpunt een puntnummer."""
    u = beeldpunt(naam, p)
    i = np.round(u[:, :2]).astype(int)
    ok = (i[:, 0] > 3) & (i[:, 0] < 1020) & (i[:, 1] > 3) & (i[:, 1] < 1532)
    m = np.full((1536, 1024), -1)
    m[i[ok, 1], i[ok, 0]] = np.nonzero(ok)[0]
    v = m >= 0

    def dik(a, n):
        for _ in range(n):
            a = a | np.roll(a, 1, 0) | np.roll(a, -1, 0) | np.roll(a, 1, 1) | np.roll(a, -1, 1)
        return a

    def rand(a):
        return a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))
    y, x = np.nonzero(rand(v) & dik(rand(dik(v, 2)), 3))
    return x, y, m[y, x]


def _zonepunten(naam, zones):
    """Punten op de omtrek van het portret met hun normaal naar buiten."""
    hart = np.array([600, 480.0] if naam == "zij" else [520, 480.0])
    for zone in zones:
        for lijn in hoofd.OMTREK[naam][zone]:
            s = hoofd._verdicht(lijn)
            t = np.gradient(s, axis=0)[::8]
            s = s[::8]
            n = np.stack([-t[:, 1], t[:, 0]], 1)
            n /= np.linalg.norm(n, axis=1, keepdims=True)
            n *= np.sign(((s - hart) * n).sum(1))[:, None]
            yield zone, s, n


def omtrekfout(p, zones=ZONES):
    """Afwijking van de omtrek per zone in mm: (gemiddeld, grootste); + is model te groot. Kaakrand en kin van voren liggen vóór de
    hals en staan dus niet in de omtrek; daarvoor dient landmarkfout."""
    uit = {}
    for naam in zones:
        rx, ry, ix = omtrek(naam, p)
        per = {}
        for zone, s, n in _zonepunten(naam, zones[naam]):
            for a, b in zip(s, n):
                q = np.stack([rx - a[0], ry - a[1]], 1)
                j = (q ** 2).sum(1).argmin()
                per.setdefault(zone, []).append(float(q[j] @ b) / KAAL[naam]["px_per_cm"] * 10)
        for zone, d in per.items():
            d = np.array(d)
            uit[naam + " " + zone] = (round(float(d.mean()), 1), round(float(d[np.abs(d).argmax()]), 1))
    return uit


def plaatsen(werk):
    s = lees(werk, "s0")
    p, f = s["p"], s["f"]
    leeg()
    o = maak_mesh("ruw", p, f)
    namen, plek, doel, gew, label = [], [], [], [], []
    for naam, punten in PUNTEN.items():
        for wat, (d, m, g) in punten.items():
            a, r = straal(naam, m)
            raak, waar, _, _ = o.ray_cast(Vector(a), Vector(r))
            if raak:
                namen.append(naam), plek.append(waar[:]), doel.append(d), gew.append(g), label.append(naam + " " + wat)
    namen, plek, doel, gew = np.array(namen), np.array(plek), np.array(doel, float), np.array(gew)
    deel = p[np.random.default_rng(1).permutation(len(p))[:900000]]

    def puntfout(x):
        e = np.zeros((len(plek), 2))
        for n in KAAL:
            k = namen == n
            e[k] = (beeldpunt(n, _toestand(x, plek[k]))[:, :2] - doel[k]) / KAAL[n]["px_per_cm"]
        return e
    x, eps = np.zeros(7), 1e-5
    for ronde in range(14):
        paren = []
        if ronde >= 3:
            nu = _toestand(x, deel)
            for n in ZONES:
                rx, ry, ix = omtrek(n, nu)
                for zone, a, b in _zonepunten(n, ZONES[n]):
                    j = [np.hypot(rx - q[0], ry - q[1]).argmin() for q in a]
                    paren.append((n, deel[ix[j]], a, b, ZONES[n][zone]))

        def fout(x):
            l = (puntfout(x) * gew[:, None]).ravel() * (1.6 if paren else 1)
            return np.concatenate([l] + [((beeldpunt(n, _toestand(x, q))[:, :2] - a) * b).sum(1) / KAAL[n]["px_per_cm"] * g * 0.45
                                         for n, q, a, b, g in paren])
        r = fout(x)
        jac = np.stack([(fout(x + eps * np.eye(7)[i]) - r) / eps for i in range(7)], 1)
        h = 1 / np.maximum(1, np.abs(r) / 0.25)  # uitschieters tellen minder: daar zit een vormfout, geen plaatsingsfout
        x = x - np.linalg.solve(jac.T @ (jac * h[:, None]) + 1e-9 * np.eye(7), jac.T @ (h * r))
    print("stand: draaiing om x, y, z %s graden, schaal %.3f cm per eenheid, schuif %s" %
          (np.degrees(x[:3]).round(2), SCHAAL0 * math.exp(x[3]), x[4:].round(3)))
    p = _toestand(x, p)
    for wat, e in zip(label, puntfout(x) * 10):
        print("  %-20s %5.1f %5.1f mm (kolom, rij)" % (wat, *e))
    for wat, e in omtrekfout(p).items():
        print("  %-20s gemiddeld %5.1f grootste %5.1f mm" % (wat, *e))
    bewaar(werk, "s1", p=p, f=f, uv=s["uv"], stand=x, landmark=_toestand(x, plek))


# ---------------------------------------------------------------------------------------------------------------------
# Stap 2: kleren en kabels weg

# Snijlijn boven de kabels: azimut (graden) en hoogte. Alles daarboven blijft de mesh van Tripo.
SNEDE = np.array([(-180, 163.5), (-150, 162.7), (-130, 162.5), (-115, 161.7), (-100, 159.9), (-85, 157.6), (-70, 156.2), (-30, 156.0), (0, 156.0),
                  (40, 156.2), (50, 157.2), (60, 158.7), (70, 160.1), (80, 161.9), (95, 162.9), (120, 163.4), (150, 163.7), (180, 163.5)])
# Waar onder de snijlijn geen huid te zien is, als veelhoeken in (azimut, hoogte)
BEDEKT = [
    # kabel aan zijn rechterkant, en in de nek
    [(-181, 162.5), (-135, 162.4), (-117, 161.6), (-104, 159.8), (-90, 157.6), (-80, 155.6), (-66, 152), (-100, 152), (-103, 155.6), (-113, 157.8),
     (-121, 158.8), (-135, 159.8), (-160, 160.8), (-181, 161.0)],
    # hemd en bretel rechts
    [(-172, 152), (-163, 156.6), (-145, 158.6), (-130, 159.0), (-116, 158.3), (-107, 156.8), (-97, 155.2), (-88, 152)],
    # kabels links, met de lus en de ring achteraan
    [(50, 152), (56, 156.6), (66, 159.0), (76, 161.6), (84, 162.4), (100, 163.0), (125, 163.4), (160, 163.6), (181, 163.4), (181, 159.2), (163, 159.2),
     (158, 160.2), (130, 159.3), (106, 158.4), (98, 156.6), (92, 154.0), (88, 152)],
    # de diepe kuil onder het losse ei tussen de pezen: daar klopt Tripo niet met het portret
    [(-12, 152), (-7, 155.0), (-3, 156.9), (10, 157.1), (22, 156.9), (32, 155.0), (41, 152)],
    [(88, 152), (98, 156.6), (111, 158.9), (125, 159.4), (139, 158.9), (153, 157.2), (162, 155.0), (167, 152)],
]
BODEM = 143.0  # hoogte van het platte snijvlak
HART = np.array([0.0, AS_Y, 149.0])  # van hieruit is de hals met de schouders in elke richting één keer te raken
KOLOMMEN, RIJEN = 1536, 720


def _halsschuif(p):
    """Hoeveel de hals naar voren schuift; het gezicht zelf niet."""
    y, z = p[..., 1], p[..., 2]
    return 0.55 * (1 - _zacht((z - 157.0) / 9.0)) * (1 - _zacht((z - 158.0) / 1.6) * _zacht((-y - 5.5) / 3.0))


def _in_veelhoek(x, y, v):
    v = np.array(v, float)
    binnen = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(v, np.roll(v, -1, 0)):
        kruist = (ay > y) != (by > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            binnen ^= kruist & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return binnen


def _grondvorm(richting, hart=HART):
    """Afstand vanuit HART tot de huid van hals, borst en schouders uit hoofd.py, langs elke richting."""
    v = hoofd.Veld(0.14, ((0.0, 17.5), (-17.0, 13.0), (141.0, 172.0)))
    # de keel ligt onderaan dieper dan in hoofd.py: gemeten op het profiel van het portret en op de buste van Tripo
    def keel(tabel, diepte):
        z, y = zip(*diepte)
        return [(a, b, float(np.interp(a, z, y)) if z[0] <= a <= z[-1] else c, d) for a, b, c, d in tabel]
    hals = keel(hoofd.HALS, [(149, -4.4), (151, -4.4), (154, -4.1), (157, -4.0), (160, -4.1)])
    romp = keel(hoofd._romptabel(), [(149, -7.9), (151, -6.5), (153, -5.0), (155, -4.0), (157, -3.6), (159, -3.4)])
    v.d = hoofd._vloei(hoofd._doorsneden(v, hals, 2.1), hoofd._doorsneden(v, romp, 2.3), 2.2)
    hoofd._hals(v)
    # de deltaspier: het ruwe model van de romp stopt smaller dan de schouders van Tripo
    v.bol((11.0, 0.6, 147.0), (4.2, 5.0, 8.5), 5.0)
    # de pezen van de schuine halsspier als strakke koorden naar het kuiltje, zoals in het portret
    v.streek([(3.3, -4.4, 156.0, 0.9, 0.05), (2.5, -5.2, 153.6, 0.8, 0.22), (1.7, -6.2, 151.8, 0.7, 0.42), (1.0, -7.0, 150.2, 0.7, 0.22)], 0.2)
    v.bult((0, -6.6, 151.0), (1.3, 1.6, 1.7), -0.30)
    # de sleutelbeenderen als brede ronde ruggen, met de holte erboven en een zachte terugval eronder
    v.streek([(1.3, -7.4, 149.9, 1.3, 0.24), (2.6, -7.6, 150.3, 1.5, 0.30), (4.6, -7.2, 150.7, 1.4, 0.26), (6.8, -6.0, 151.1, 1.4, 0.28),
              (9.0, -4.4, 151.8, 1.4, 0.30), (11.0, -2.8, 152.6, 1.4, 0.0)])
    v.bult((4.6, -4.6, 153.2), (3.4, 2.8, 2.0), -0.45)
    v.streek([(2.2, -8.6, 148.4, 1.5, 0), (4.6, -8.4, 148.6, 1.7, -0.14), (7.4, -6.8, 149.0, 1.8, -0.16), (10, -4.5, 149.6, 1.6, 0)])

    def helft(q):
        # hals en kuiltje staan bij hem 12 mm naar zijn linkerkant tegenover de schouders
        q[:, 0] = np.abs(q[:, 0] - 1.25 * np.exp(-(q[:, 0] / 5.5) ** 2))
        return q
    rho = np.full(len(richting), 0.2, np.float32)
    for deel in np.array_split(np.arange(len(richting)), 12):
        r = richting[deel]
        lo, hi = np.full(len(r), 1.0), np.full(len(r), 26.0)
        # van buiten naar binnen stappen tot het veld negatief wordt, daarna halveren
        t, vrij = hi.copy(), np.ones(len(r), bool)
        while vrij.any() and t.min() > 1:
            q = helft(hart + r[vrij] * t[vrij, None])
            binnen = v._waarde(q) < 0
            k = np.nonzero(vrij)[0]
            lo[k[binnen]] = t[k[binnen]]
            vrij[k[binnen]] = False
            t[k[~binnen]] -= 0.25
        hi = lo + 0.25
        for _ in range(9):
            m = (lo + hi) / 2
            q = helft(hart + r * m[:, None])
            b = v._waarde(q) < 0
            lo, hi = np.where(b, m, lo), np.where(b, hi, m)
        rho[deel] = lo
    return rho


def _vul(d, bekend, sigma=6.0, veer=7.0):
    """Vult de onbekende plekken van d vloeiend aan vanuit de bekende, van grof naar fijn. De kolommen lopen rond.

    Alleen de vloeiende vorm (sigma) loopt door; rimpels aan de rand van het bekende deel doven uit in plaats van uit te smeren."""
    # boven rij 0 gaat het hoofd van Tripo door: daar is alles bekend
    n = 60
    d = np.concatenate([np.repeat(d[:1], n, 0), d])
    bekend = np.concatenate([np.ones((n, d.shape[1]), bool), bekend])
    w = bekend.astype(float)
    laag = _vouw2(d * w, sigma) / np.maximum(_vouw2(w, sigma), 1e-6)
    uit, klaar = np.zeros_like(d), np.zeros_like(d)
    for s in (6, 12, 24, 48, 96, 160):
        a, b = _vouw2(laag * w, s), _vouw2(w, s)
        v = np.clip(b / 0.3, 0, 1) * (1 - klaar)
        uit += v * a / np.maximum(b, 1e-6)
        klaar += v
    uit += (1 - klaar) * a / np.maximum(b, 1e-6)
    uit = np.where(bekend, laag, uit)
    for s in (24, 12, 6):
        for _ in range(16):
            uit = np.where(bekend, laag, _vouw2(uit, s))
    dekking = _zacht((_vouw2(w, veer) - 0.5) / 0.45)
    uit = _vouw2(uit, 3)
    return (uit * (1 - dekking) + np.where(bekend, d, uit) * dekking)[n:], dekking[n:]


def _textuur(pad):
    b = bpy.data.images.load(os.path.abspath(pad))
    b.colorspace_settings.name = "Non-Color"  # de getallen zoals ze in het bestand staan
    a = np.empty(b.size[0] * b.size[1] * 4, np.float32)
    b.pixels.foreach_get(a)
    a = a.reshape(b.size[1], b.size[0], 4)[..., :3].copy()  # rij 0 is onderaan, zoals v
    bpy.data.images.remove(b)
    return a


def _lees_uv(a, uv):
    """Bilineair uit een textuur met rij 0 onderaan."""
    x, y = np.clip(uv[..., 0] % 1 * a.shape[1] - 0.5, 0, a.shape[1] - 1.01), np.clip(uv[..., 1] % 1 * a.shape[0] - 0.5, 0, a.shape[0] - 1.01)
    i, j = x.astype(int), y.astype(int)
    fx, fy = (x - i)[..., None], (y - j)[..., None]
    return (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy


def _uv_op(p, f, uv, vlak, punt):
    """UV van punten die op driehoek `vlak` liggen."""
    t = p[f[vlak]]
    a, b, c = t[..., 1, :] - t[..., 0, :], t[..., 2, :] - t[..., 0, :], punt - t[..., 0, :]
    aa, ab, bb, ac, bc = ((x * y).sum(-1) for x, y in ((a, a), (a, b), (b, b), (a, c), (b, c)))
    n = np.maximum(aa * bb - ab * ab, 1e-12)
    u, v = np.clip((bb * ac - ab * bc) / n, 0, 1)[..., None], np.clip((aa * bc - ab * ac) / n, 0, 1)[..., None]
    q = uv[vlak]
    return q[..., 0, :] * (1 - u - v) + q[..., 1, :] * u + q[..., 2, :] * v


TEGEL = (-172.0, -132.0, 164.2, 168.6, 0.02)  # huid van de nek als voorbeeld: azimut van en tot, hoogte van en tot, stap in cm


def _tegel(o, p, f, uv, kleur):
    """Fijn reliëf (cm) en kleur (afwijking van het gemiddelde) van een stuk nek, naadloos gemaakt."""
    a0, a1, z0, z1, stap = TEGEL
    z = np.arange(z0, z1, stap)
    hoek = np.radians(np.arange(a0, a1, math.degrees(stap / 5.0)))
    vlak, plek, diep = np.zeros((len(z), len(hoek)), int), np.zeros((len(z), len(hoek), 3)), np.zeros((len(z), len(hoek)))
    for i, h in enumerate(z):
        for j, a in enumerate(hoek):
            d = Vector((math.sin(a), -math.cos(a), 0))
            _, waar, _, vlak[i, j] = o.ray_cast(Vector((0, AS_Y, h)) + d * 12, -d)
            plek[i, j], diep[i, j] = waar, (waar - Vector((0, AS_Y, h))).length
    k = _lees_uv(kleur, _uv_op(p, f, uv, vlak, plek))
    v = np.dstack([diep, k])
    v = v - _vouw2(v, 0.30 / stap, rond=False)
    n, m = v.shape[0] // 2, v.shape[1] // 2
    w = np.minimum(1 - np.abs(np.linspace(-1, 1, v.shape[0]))[:, None], 1 - np.abs(np.linspace(-1, 1, v.shape[1]))[None])
    w = _zacht(w / 0.35)[..., None]
    v = v - v.mean((0, 1))
    return (v * w + np.roll(v, (n, m), (0, 1)) * (1 - w)) / np.sqrt(w ** 2 + (1 - w) ** 2)


def kleren(werk):
    """Snijdt de buste boven de kabels door en bouwt hals, sleutelbeenderen en schouders eronder opnieuw op."""
    s = lees(werk, "s1")
    p, f, uv = s["p"].copy(), s["f"], s["uv"]
    # de hals staat bij Tripo 4 tot 8 mm te ver naar achter: onder de kaak schuift hij naar voren
    p[:, 1] -= _halsschuif(p)
    hoog = p[:, 2] > np.interp(_azimut(p), SNEDE[:, 0], SNEDE[:, 1])
    leeg()
    o = maak_mesh("ruw", p, f)
    fh = hoog[f].all(1)
    # alleen het grootste deel boven de snede
    e, _ = randen(f[fh], len(p))
    lab = eilanden(e, len(p))[f[:, 0]]
    nummers, aantal = np.unique(lab[fh], return_counts=True)
    fh &= lab == nummers[aantal.argmax()]
    fk = f[fh]
    # driehoeken die met maar één rand vastzitten aan de snijrand weg, anders wordt de rand een zigzag met uitsteeksels
    for _ in range(4):
        k = np.sort(np.stack([fk, np.roll(fk, -1, 1)], -1), -1)
        k = k[..., 0].astype(np.int64) * len(p) + k[..., 1]
        u, inv, n = np.unique(k, return_inverse=True, return_counts=True)
        open_ = (n[inv.reshape(k.shape)] == 1).sum(1)
        if not (open_ >= 2).any():
            break
        idx = np.nonzero(fh)[0]
        fh[idx[open_ >= 2]] = False
        fk = f[fh]
    # de snijrand als ringen, in de richting van de driehoeken
    k = np.stack([fk, np.roll(fk, -1, 1)], -1).reshape(-1, 2)
    sleutel = np.minimum(k[:, 0], k[:, 1]).astype(np.int64) * len(p) + np.maximum(k[:, 0], k[:, 1])
    _, inv, n = np.unique(sleutel, return_inverse=True, return_counts=True)
    rand = k[n[inv.reshape(-1)] == 1]
    volgende = {}
    for a, b in rand.tolist():
        volgende.setdefault(a, []).append(b)
    print("snijrand: %d randen, %d punten met meer dan één vervolg" % (len(rand), sum(len(v) > 1 for v in volgende.values())))
    ringen = []
    while volgende:
        a = begin = next(iter(volgende))
        ring = []
        while a in volgende:
            ring.append(a)
            b = volgende[a].pop()
            if not volgende[a]:
                del volgende[a]
            a = b
            if a == begin:
                break
        ringen.append(ring)
    ringen.sort(key=len, reverse=True)
    print("ringen:", [len(r) for r in ringen])
    ring = np.array(ringen[0])
    assert len(ringen) == 1, "de snijrand is niet één ring"
    # de ring met oplopend azimut
    az = np.radians(_azimut(p[ring]))
    if np.unwrap(az)[-1] < np.unwrap(az)[0]:
        ring = ring[::-1]
        omgekeerd = True
    else:
        omgekeerd = False
    az = np.radians(_azimut(p[ring]))
    begin = int(np.argmin(az))
    ring, az = np.roll(ring, -begin), np.roll(az, -begin)

    # het rooster: per kolom een azimut, per rij een hoogtehoek van de snede (rij 0) naar het snijvlak (laatste rij)
    kol = -math.pi + (np.arange(KOLOMMEN) + 0.5) * 2 * math.pi / KOLOMMEN
    rel = p[ring] - HART
    hoek = np.arctan2(rel[:, 2], np.hypot(rel[:, 0], rel[:, 1]))
    orde = np.argsort(az)
    boven = np.interp(kol, az[orde], hoek[orde], period=2 * math.pi)
    boven = _vouw2(boven[None].repeat(3, 0), 2.0)[1] - 0.0035
    t = (np.arange(RIJEN) / (RIJEN - 1))[:, None]
    plat = np.stack([np.sin(kol), -np.cos(kol), 0 * kol], 1)
    onder = np.arctan2(BODEM - HART[2], _grondvorm(plat, np.array([0, AS_Y, BODEM])))
    phi = boven * (1 - t) + onder * t
    r = np.stack([np.sin(kol) * np.cos(phi), -np.cos(kol) * np.cos(phi), np.sin(phi)], -1)
    grond = _vouw2(_grondvorm(r.reshape(-1, 3)).reshape(phi.shape).astype(float), 3)

    # waar de buste van Tripo huid laat zien, telt die
    rho = np.zeros(phi.shape)
    norm = np.zeros(phi.shape)
    plafond = np.interp(np.degrees(kol), SNEDE[:, 0], SNEDE[:, 1]) + 0.25
    punt = np.zeros(phi.shape + (3,))
    vlak = np.full(phi.shape, -1)
    for i in range(RIJEN):
        for j in range(KOLOMMEN):
            d = r[i, j]
            ver = min(24.0, (plafond[j] - HART[2]) / max(d[2], 0.05))
            if ver * d[2] + HART[2] < 153.0:
                continue
            raak, waar, n, nr = o.ray_cast(Vector(HART + d * ver), Vector(-d))
            if raak:
                rho[i, j], norm[i, j], vlak[i, j] = (waar - Vector(HART)).length, n @ Vector(d), nr
    punt = HART + r * rho[..., None]
    # hoogte boven het platte snijvlak van Tripo zelf, dat met de plaatsing meedraaide
    x = s["stand"]
    recht = punt + np.stack([0 * rho, _halsschuif(punt), 0 * rho], -1)
    onder = ((recht - DRAAIPUNT - x[4:7]) @ _draai(x[:3]) / math.exp(x[3]) + DRAAIPUNT)[..., 2] - 154.06
    a = _azimut(recht.reshape(-1, 3)).reshape(rho.shape)
    raakt = (vlak >= 0) & (norm > 0.10) & (onder > 0.22)
    kabel = _in_veelhoek(a, punt[..., 2], BEDEKT[0]) | _in_veelhoek(a, punt[..., 2], BEDEKT[2]) | _in_veelhoek(a, punt[..., 2], BEDEKT[3])
    stof = (_in_veelhoek(a, punt[..., 2], BEDEKT[1]) | _in_veelhoek(a, punt[..., 2], BEDEKT[4])) & raakt & ~kabel
    zicht = raakt & ~kabel & ~stof
    sprong = np.maximum(np.abs(np.gradient(rho, axis=0)), np.abs(np.gradient(rho, axis=1)))
    zicht &= _vouw2((sprong > 0.6).astype(float), 1.5) < 0.1
    zicht &= _vouw2(zicht.astype(float), 3) > 0.7
    zicht[:3] |= vlak[:3] >= 0
    kleur = _textuur(os.path.join(werk, "tex_basecolor.jpg"))
    huid = _lees_uv(kleur, _uv_op(p, f, uv, np.maximum(vlak, 0), punt)) * (vlak >= 0)[..., None]
    tegel = _tegel(o, p, f, uv, kleur)
    bewaar(werk, "s2ruw", huid=huid, tegel=tegel, kol=kol, rho=rho, grond=grond, zicht=zicht, stof=stof, r=r, vlak=vlak, punt=punt, ring=ring, fk=fk, fh=fh, az=az, norm=norm)
    kleren_afmaken(werk)


def kleren_afmaken(werk):
    s, q = lees(werk, "s1"), lees(werk, "s2ruw")
    p, uv = s["p"].copy(), s["uv"][q["fh"]]
    p[:, 1] -= _halsschuif(p)
    rho, grond, zicht, r, ring, az, fk = (q[k] for k in ("rho", "grond", "zicht", "r", "ring", "az", "fk"))
    verschil = np.where(zicht, rho - grond, 0)
    # onder hemd en bretels ligt de schouder: hun vloeiende vorm, 3 mm dieper
    stof = q["stof"] & ~(_vouw2(zicht.astype(float), 14) > 0.03)
    w = stof.astype(float)
    glad = _vouw2(np.where(stof, rho - grond, 0), 16) / np.maximum(_vouw2(w, 16), 1e-6) - 0.32
    verschil = np.where(stof, glad, verschil)
    # in de hals lopen de pezen onder de rand van de buste door, en ze komen samen in het kuiltje
    graden = np.degrees(q["kol"])
    grondpunt = HART + r * grond[..., None]
    voor = np.abs(graden - 5) < 78
    laatste = np.where(zicht.any(0), RIJEN - 1 - zicht[::-1].argmax(0), 0)
    laatste = np.minimum(laatste, 330)
    rand = _vouw2(verschil * zicht, 2.0) / np.maximum(_vouw2(zicht.astype(float), 2.0), 1e-3)
    rand = rand[np.maximum(laatste - 4, 0), np.arange(KOLOMMEN)]
    geldig = voor & (laatste > 8)
    pees = np.zeros_like(verschil)
    for i in range(RIJEN):
        zak = np.maximum(153.3 - grondpunt[i, :, 2], 0)
        if zak.min() > 6:
            break
        bron = 10 + (graden - 10) * (1 + 0.42 * zak)
        rauw = np.interp(bron, graden[geldig], rand[geldig])
        glad = np.interp(bron, graden[geldig], _vouw2(np.interp(graden, graden[geldig], rand[geldig])[None].repeat(2, 0), 45)[0][geldig])
        pees[i] = (rauw - glad) * (1 - _zacht(zak / 4.0)) * _zacht((np.abs(bron - 5) < 78) * 1.0)
    pees = _vouw2(0.16 * np.tanh(pees / 0.3), 5)
    verschil, dekking = _vul(verschil, zicht | stof)
    verschil += pees * (1 - dekking) * _zacht((78 - np.abs(graden - 5)) / 15)
    # ver onder de buste geldt de grondvorm
    verschil *= _zacht(((HART + r * grond[..., None])[..., 2] - 144.0) / 9.0)
    nieuw = grond + verschil
    # de schouders als één ronde vorm, zonder de stap waar de buste van Tripo ophoudt
    graden = np.abs(graden)[None]
    hoogte = (HART + r * nieuw[..., None])[..., 2]
    w = _zacht((graden - 62) / 25) * _zacht((158.5 - hoogte) / 3) * _zacht((hoogte - 143.0) / 2) * (1 - _zacht(_vouw2(zicht.astype(float), 8) / 0.6))
    for sig in (40, 25, 25, 15):
        nieuw = nieuw * (1 - w) + _vouw2(nieuw, sig) * w
    # het fijne reliëf van de nek op het aangevulde deel
    plek = HART + r * nieuw[..., None]
    v = np.cumsum(np.r_[np.zeros((1, KOLOMMEN)), np.linalg.norm(np.diff(plek, axis=0), axis=2)], 0)
    u = np.degrees(q["kol"])[None] * math.pi / 180 * 7.5 * np.ones((RIJEN, 1))
    ij = np.stack([v / TEGEL[4], u / TEGEL[4]]).astype(int)
    tegel = q["tegel"]
    fijn = tegel[ij[0] % tegel.shape[0], ij[1] % tegel.shape[1]]
    aan = 1 - dekking * (1 - _vouw2(stof.astype(float), 4))
    schuin = 1 / np.maximum(0.35, 1 - 0.6 * np.sin(np.arctan2(r[..., 2], 1)))
    nieuw = nieuw + 0.7 * 0.009 * np.tanh(fijn[..., 0] / 0.009) * aan * schuin
    print("huid van Tripo in het nieuwe halsdeel: %.0f%%" % (100 * zicht.mean()))
    halsrooster = HART + r * nieuw[..., None]
    halsrooster[-1, :, 2] = BODEM
    rooster_p = halsrooster.reshape(-1, 3)
    n0 = len(p)
    p2 = np.concatenate([p, rooster_p, [[0, AS_Y, BODEM]]])
    # het rooster in driehoeken, normaal naar buiten
    idx = n0 + np.arange(RIJEN * KOLOMMEN).reshape(RIJEN, KOLOMMEN)
    a, b = idx[:-1], np.roll(idx, -1, 1)[:-1]
    c, d = idx[1:], np.roll(idx, -1, 1)[1:]
    fr = np.concatenate([np.stack([a, c, b], -1).reshape(-1, 3), np.stack([b, c, d], -1).reshape(-1, 3)])
    # rits tussen de snijrand van Tripo en de bovenste rij
    kol = (np.arange(KOLOMMEN) + 0.5) / KOLOMMEN
    ta = np.maximum.accumulate((az + math.pi) / (2 * math.pi))
    rits, i, j = [], 0, 0
    na, nb = len(ring), KOLOMMEN
    while i < na or j < nb:
        va = ta[i + 1] if i + 1 < na else 1 + ta[0] if i < na else 9
        vb = kol[j + 1] if j + 1 < nb else 1 + kol[0] if j < nb else 9
        if va <= vb:
            rits.append((ring[i % na], idx[0, j % nb], ring[(i + 1) % na]))
            i += 1
        else:
            rits.append((ring[i % na], idx[0, j % nb], idx[0, (j + 1) % nb]))
            j += 1
    rits = np.array(rits)
    dop = np.stack([np.roll(idx[-1], -1), idx[-1], np.full(KOLOMMEN, len(p2) - 1)], 1)
    # richting nagaan: het rooster kijkt naar buiten
    def naar_buiten(g):
        w = np.cross(p2[g[:, 1]] - p2[g[:, 0]], p2[g[:, 2]] - p2[g[:, 0]])
        return (w * (p2[g].mean(1) - HART)).sum()
    if naar_buiten(fr) < 0:
        fr = fr[:, ::-1]
    if naar_buiten(rits) < 0:
        rits = rits[:, ::-1]
    w = np.cross(p2[dop[:, 1]] - p2[dop[:, 0]], p2[dop[:, 2]] - p2[dop[:, 0]])
    if w[:, 2].sum() > 0:
        dop = dop[:, ::-1]
    # UV van het nieuwe deel: kolom en rij; de naad ligt achteraan. De rits krijgt de textuur van de bovenste rij.
    def rooster_uv(g):
        g = g - n0
        rij = np.where(g < 0, 0, np.where(g >= RIJEN * KOLOMMEN, RIJEN - 1, g // KOLOMMEN))
        k = np.where(g < 0, 0, (g % KOLOMMEN + 0.5) / KOLOMMEN)
        if (g < 0).any():
            los = g < 0
            hoek = (_azimut(p2[g[los] + n0]) + 180) / 360
            k[los] = hoek
        k = np.where((k.max(1, keepdims=True) - k > 0.5), k + 1, k)
        return np.stack([k, 1 - (rij + 0.5) / RIJEN], -1).astype(np.float32)
    f2 = np.concatenate([fk, fr, rits, dop])
    uv2 = np.concatenate([uv, rooster_uv(np.concatenate([fr, rits, dop]))])
    mat = np.r_[np.zeros(len(fk), int), np.ones(len(fr) + len(rits) + len(dop), int)]
    gebruikt, inv = np.unique(f2, return_inverse=True)
    f2 = inv.reshape(-1, 3).astype(np.int32)
    p2 = p2[gebruikt]
    e, n = randen(f2, len(p2))
    lab = eilanden(e, len(p2))
    print("na kleren: %d punten, %d driehoeken, open randen %d, randen met meer dan 2 vlakken %d, eilanden %d, euler %d" % (
        len(p2), len(f2), (n == 1).sum(), (n > 2).sum(), len(np.unique(lab)), len(p2) - len(e) + len(f2)))
    herkomst = np.where(gebruikt < n0, 0, 1)
    # de overgang tussen de pezen en langs de onderrand van de buste uitstrijken
    a, z = _azimut(p2), p2[:, 2]
    midden = _zacht((a + 20) / 14) * _zacht((46 - a) / 14) * _zacht((z - 150.5) / 1.5) * _zacht((158.4 - z) / 1.6)
    band = _zacht((88 - np.abs(a)) / 14) * _zacht((z - 151.6) / 1.2) * _zacht((155.0 - z) / 1.2)
    bij_hals = np.hypot(p2[:, 0], p2[:, 1] - AS_Y) < 7.5
    p2 = strijk(p2, e, midden * bij_hals, 700)
    p2 = strijk(p2, e, 0.9 * band * bij_hals, 120)
    nek = _zacht((np.abs(a) - 72) / 12) * _zacht((z - 155.5) / 2) * _zacht((164.2 - z) / 1.2) * herkomst
    p2 = strijk(p2, e, nek, 500)
    bewaar(werk, "s2", p=p2, f=f2, uv=uv2, mat=mat, nieuw=herkomst, rasterpunt=halsrooster, zicht=zicht, fijn=fijn, huid=q["huid"], aan=aan)


# ---------------------------------------------------------------------------------------------------------------------
# Stap 3: de vorm

# Aanvulling op OMTREK: de onderkant van de neuspunt en de keel onder de baard van het profiel, afgelezen uit het kale portret
EXTRA = {"zij": {"neus onder": [[(921, 636), (913, 648), (901, 656), (890, 659), (875, 659), (860, 656)]],
                 "keel": [[(589, 1002), (582, 1025), (575, 1050), (567, 1075), (562, 1100), (560, 1130)]]}}
RONDES = [  # (bereik van een stuurpunt in cm, zones voor, zones opzij, demping)
    (6.0, ("kruin", "slaap", "oor"), ("voorhoofd", "wenkbrauwboog", "kruin", "achterhoofd", "nek", "onderkin", "kin"), 0.15),
    (6.0, ("kruin", "slaap", "oor", "kaakhoek"), ("voorhoofd", "wenkbrauwboog", "kruin", "achterhoofd", "nek", "onderkin", "kin", "hals", "keel"), 0.15),
    (3.5, ("kruin", "slaap", "oor", "kaakhoek", "hals"), ("voorhoofd", "wenkbrauwboog", "neusrug", "bovenlip", "kruin", "achterhoofd", "nek", "onderkin",
                                                          "kin", "hals", "keel"), 0.15),
    (1.7, ("oor",), ("wenkbrauwboog", "neusrug", "neuspunt", "neus onder", "bovenlip", "lippen", "kin", "onderkin", "hals"), 0.10),
    (1.2, (), ("wenkbrauwboog", "neusrug", "neuspunt", "neus onder", "bovenlip", "lippen", "kin"), 0.10)]
ZONES_ALLES = {"voor": {z: 1 for z in ("kruin", "slaap", "oor", "kaakhoek", "hals")},
               "zij": {z: 1 for z in ("voorhoofd", "wenkbrauwboog", "neusrug", "neuspunt", "neus onder", "bovenlip", "lippen", "kin", "onderkin", "hals",
                                      "keel", "kruin", "achterhoofd", "nek")}}
for _n, _z in EXTRA.items():
    for _k, _l in _z.items():
        hoofd.OMTREK[_n].setdefault(_k, _l)  # alleen in het geheugen: hoofd.py zelf blijft zoals het is
# Punten die in beide portretten een eigen plaats hebben en die de omtrek niet vangt: bereik in cm
PUNTBEREIK = {"voor pupil r": 1.6, "voor pupil l": 1.6, "voor mondhoek r": 1.3, "voor mondhoek l": 1.3, "voor oorlel r": 2.6, "voor oorlel l": 2.6,
              "voor oortop r": 2.6, "voor oortop l": 2.6, "voor neusvleugel r": 1.2, "voor neusvleugel l": 1.2, "zij oortop": 3.2, "zij oorlel": 3.2,
              "zij tragus": 3.2, "zij oor achter": 3.2}


# Kleine stoten in het vooraanzicht: van beeldpunt (model) naar beeldpunt (portret), bereik in cm, en hoeveel naar achter (cm)
BEELDSTOTEN = [((600, 752), (600, 757), 0.8, 0), ((622, 751), (622, 760), 0.8, 0), ((642, 753), (643, 766), 0.8, 0), ((452, 763), (455, 765), 0.8, 0),
               # de onderlip dunner: de vouw eronder omhoog, de volle lip zelf iets terug
               ((550, 792), (550, 786), 0.7, 0), ((510, 787), (511, 781), 0.7, 0), ((592, 787), (591, 780), 0.7, 0),
               ((520, 772), (520, 771), 0.7, 0.07), ((580, 772), (580, 771), 0.7, 0.07), ((550, 772), (550, 771), 0.7, 0.05),
               # de huidplooi buiten de ooghoek stak zo ver naar voren dat het oog van opzij onzichtbaar was
               ((700, 490), (700, 489), 0.9, 0.55), ((714, 474), (714, 473), 0.9, 0.45), ((690, 466), (690, 465), 0.9, 0.25),
               ((362, 503), (362, 502), 0.9, 0.55), ((348, 487), (348, 486), 0.9, 0.45), ((372, 479), (372, 478), 0.9, 0.25)]


def raak(naam, p, xy, straal_=1.6):
    """Het voorste punt van het oppervlak onder een beeldpunt."""
    u = beeldpunt(naam, p)
    k = np.nonzero(((u[:, :2] - xy) ** 2).sum(1) < straal_ ** 2)[0]
    return p[k[u[k, 2].argmin()]]


def buig(p, plek, stoot, bereik, demping):
    """Vloeiend veld van verplaatsingen dat op de stuurpunten `plek` de stoot benadert (gaussische kernen)."""
    bereik = np.broadcast_to(np.asarray(bereik, float), len(plek))
    k = np.exp(-0.5 * ((plek[:, None] - plek[None]) ** 2).sum(-1) / bereik[None] ** 2)
    a = np.linalg.solve(k + demping * np.eye(len(plek)), stoot).astype(np.float32)
    plek32, b = plek.astype(np.float32), (0.5 / bereik ** 2).astype(np.float32)
    uit = np.empty(p.shape, np.float32)
    for deel in np.array_split(np.arange(len(p)), max(1, len(p) // 60000)):
        q = p[deel].astype(np.float32)
        d = (q ** 2).sum(1)[:, None] + (plek32 ** 2).sum(1)[None] - 2 * q @ plek32.T
        uit[deel] = np.exp(-d * b[None]) @ a
    return p + uit


def vorm(werk):
    s1, s = lees(werk, "s1"), lees(werk, "s2")
    p = s["p"]
    print("voor:", omtrekfout(p, ZONES_ALLES))
    voet = 1 - _zacht((p[:, 2] - 146.0) / 6.0)  # onderaan blijft alles staan: daar sluit de romp aan
    # 1. herkenningspunten
    plek, stoot, bereik = [], [], []
    alle = [(n + " " + w, d, g) for n in PUNTEN for w, (d, m, g) in PUNTEN[n].items()]
    for (wat, doel, _), q in zip(alle, s1["landmark"]):
        if wat not in PUNTBEREIK:
            continue
        n = wat.split()[0]
        e = (beeldpunt(n, q[None])[0, :2] - doel) / KAAL[n]["px_per_cm"]
        if n == "voor":
            v = [-e[0], 0, e[1] * (0.7 if "oor" in wat and wat.endswith("l") else 0.2 if "oor" in wat else 1)]
            plek.append(q), stoot.append(v), bereik.append(PUNTBEREIK[wat])
        else:  # het profiel toont zijn rechterkant; het linkeroor schuift evenveel mee
            for kant in (1, -1):
                plek.append(q * (kant, 1, 1)), stoot.append([0, e[0], 0]), bereik.append(PUNTBEREIK[wat])
    plek, stoot, bereik = np.array(plek), np.array(stoot), np.array(bereik)
    p = buig(p, plek, stoot, bereik, 0.05)
    _, r0, u0, w0, k0 = _camera("voor")
    plek = np.array([raak("voor", p, a) for a, _, _, _ in BEELDSTOTEN])
    stoot = np.array([(r0 * (b[0] - a[0]) - u0 * (b[1] - a[1])) / k0["px_per_cm"] + w0 * t for a, b, _, t in BEELDSTOTEN])
    p = buig(p, plek, stoot, [b for _, _, b, _ in BEELDSTOTEN], 0.05)
    # 2. de omtrek, van grof naar fijn
    for straal_, voor, zij, demping in RONDES:
        q, d = [], []
        for naam, zones in (("voor", voor), ("zij", zij)):
            if not zones:
                continue
            _, r, u, _, k = _camera(naam)
            rx, ry, ix = omtrek(naam, p)
            for zone, a, b in _zonepunten(naam, {z: 1 for z in zones}):
                stap = max(1, int(straal_ * 0.35 * KAAL[naam]["px_per_cm"] / 4))
                for a1, b1 in zip(a[::stap], b[::stap]):
                    e = np.stack([rx - a1[0], ry - a1[1]], 1)
                    j = (e ** 2).sum(1).argmin()
                    m = float(e[j] @ b1) / k["px_per_cm"]
                    q.append(p[ix[j]]), d.append(-m * (r * b1[0] - u * b1[1]))
        q, d = np.array(q), np.array(d)
        nieuw = buig(p, q, d, straal_, demping)
        p = nieuw * (1 - voet[:, None]) + p * voet[:, None]
        print("bereik %.1f cm, %d stuurpunten, grootste stoot %.1f mm" % (straal_, len(q), 10 * np.linalg.norm(d, axis=1).max()))
    print("na:")
    for wat, e in omtrekfout(p, ZONES_ALLES).items():
        print("  %-20s gemiddeld %5.1f grootste %5.1f mm" % (wat, *e))
    s["p"] = p
    bewaar(werk, "s3a", **s)


# ---------------------------------------------------------------------------------------------------------------------
# Stap 4: het oppervlak

def _vlak_masker(p, dozen):
    """Som van zachte dozen (midden, halve maat) als gewicht van 0 tot 1."""
    w = np.zeros(len(p))
    for c, h in dozen:
        w = np.maximum(w, np.prod(_zacht((1.0 - np.abs((p - np.array(c)) / np.array(h))) / 0.35), 1))
    return w


def _golf(p, schaal, zaad):
    """Vloeiende ruis van 0 tot 1 over de ruimte."""
    g = np.random.default_rng(zaad)
    richting = g.normal(size=(9, 3))
    richting /= np.linalg.norm(richting, axis=1, keepdims=True)
    v = np.sin(p @ (richting * (2 * math.pi / schaal * g.uniform(0.7, 1.4, 9))[:, None]).T + g.uniform(0, 6.28, 9)).mean(1)
    return np.clip(0.5 + 1.1 * v, 0, 1)


# Bolletjes die de zoektocht laat staan: aanzicht, beeldpunt en straal in cm
RESTBOLLEN = [("voor", (312, 534), 0.14), ("voor", (358, 676), 0.14), ("voor", (476, 888), 0.12), ("voor", (573, 343), 0.12), ("voor", (574, 553), 0.12),
              ("voor", (571, 526), 0.12), ("voor", (521, 534), 0.12), ("voor", (450, 178), 0.22), ("voor", (585, 538), 0.14), ("voor", (575, 552), 0.14), ("voor", (312, 341), 0.14),
              ("zij", (625, 213), 0.20), ("zij", (592, 311), 0.12), ("zij", (503, 485), 0.15), ("zij", (533, 530), 0.17), ("zij", (594, 688), 0.17),
              ("zij", (672, 805), 0.13), ("zij", (785, 885), 0.12), ("zij", (663, 143), 0.24), ("zij", (199, 345), 0.18), ("zij", (337, 375), 0.16)]


def _bultweg(p, e, b, weg):
    """Vult de huid op de gewogen plekken vloeiend vanuit de rand en zet het fijne reliëf erop terug."""
    fijn = b.glad(p, 6)
    return p + strijk(fijn, e, weg, 500) - fijn


def oppervlak(werk):
    s = lees(werk, "s3a")
    p, f = s["p"], s["f"]
    e, _ = randen(f, len(p))
    b = Buren(e, len(p))
    x, y, z = p.T
    oud = s["nieuw"] == 0
    oor = (np.abs(x) > 7.0) & (y > -5.0) & (z > 163.5) & (z < 174.5)
    ooggebied = _vlak_masker(p, [((3.15, -11.5, 170.3), (2.3, 2.5, 1.5)), ((-3.15, -11.5, 170.1), (2.3, 2.5, 1.5))]) > 0.05
    neusgat = (np.abs(x) < 2.6) & (z > 164.6) & (z < 166.8) & (y < -11.5)
    lijf = oud & ~oor
    # 1. bolletjes: kleine, ronde bulten; de tweede keer ook de lage
    for drempel, rond, groot in ((0.018, 0.40, 0.25), (0.011, 0.55, 0.15)):
        fijn = b.glad(p, 10)
        n = normalen(b.glad(p, 40), f)
        grof = Rooster(fijn, 0.14).glad(fijn.astype(np.float32), 0.30)
        h = ((fijn - grof) * n).sum(1)
        h -= Rooster(fijn, 0.3).glad(h.astype(np.float32), 0.9)
        kern = (h > drempel) & lijf & ~ooggebied & ~neusgat & ~((np.abs(x) < 4) & (z > 161.8) & (z < 164.2) & (y < -10))
        er = e[kern[e].all(1)]
        lab = eilanden(er, len(p))
        idx = np.nonzero(kern)[0]
        u, inv = np.unique(lab[idx], return_inverse=True)
        aantal = np.bincount(inv)
        c = np.stack([np.bincount(inv, p[idx, i]) for i in range(3)], 1) / aantal[:, None]
        q = p[idx] - c[inv]
        cov = np.stack([np.bincount(inv, q[:, i] * q[:, j]) for i in range(3) for j in range(3)], 1).reshape(-1, 3, 3) / aantal[:, None, None]
        lengte = 2 * np.sqrt(np.maximum(np.linalg.eigvalsh(cov), 0))  # halve lengte langs elke as
        top = np.zeros(len(u))
        np.maximum.at(top, inv, h[idx])
        bol = (aantal > 12) & (lengte[:, 2] < groot) & (lengte[:, 1] > rond * lengte[:, 2]) & (top > 1.4 * drempel)
        print("bolletjes: %d van %d bulten" % (bol.sum(), len(u)))
        # het hele bolletje met zijn voet, daarna vult de huid eromheen het gat
        straal_ = np.maximum(lengte[bol][:, 2] * 1.5, 0.10)
        weg = np.zeros(len(p))
        for i, k in enumerate(np.nonzero(bol)[0]):
            dicht = np.nonzero((np.abs(p - c[k]) < straal_[i] + 0.05).all(1))[0]
            d = np.linalg.norm(p[dicht] - c[k], axis=1)
            weg[dicht] = np.maximum(weg[dicht], _zacht((straal_[i] + 0.04 - d) / 0.05))
        p = _bultweg(p, e, b, weg)
    # wat de zoektocht mist, met de hand aangewezen in de twee aanzichten
    weg = np.zeros(len(p))
    for naam, xy, r in RESTBOLLEN:
        c = raak(naam, p, xy)
        weg = np.maximum(weg, _zacht((r + 0.04 - np.linalg.norm(p - c, axis=1)) / 0.05))
    p = _bultweg(p, e, b, weg)
    # 2. plooien: de ronde ruggen platter, ongelijk van plek tot plek; de groeven blijven
    fijn = b.glad(p, 14)
    grof = Rooster(fijn, 0.16).glad(fijn.astype(np.float32), 0.42)
    n = normalen(b.glad(p, 40), f)
    h = ((fijn - grof) * n).sum(1)
    h -= Rooster(fijn, 0.35).glad(h.astype(np.float32), 1.2)
    plooi = _vlak_masker(p, [((0, -11.5, 175.4), (6.2, 5.0, 3.6)), ((4.0, -10, 163.4), (3.0, 4.5, 5.2)), ((-4.0, -10, 163.4), (3.0, 4.5, 5.2)),
                             ((0, -12, 160.8), (3.0, 3.0, 2.2))])
    plooi *= oud * (1 - _vlak_masker(p, [((0.3, -13, 163.0), (2.9, 2.5, 1.2))]))
    sterk = plooi * (0.30 + 0.45 * _golf(p, 3.2, 4))
    rug = np.maximum(h - 0.004, 0)
    # in het portret zijn de plooien vlakke banen met smalle, diepe groeven ertussen
    groef = np.minimum(h + 0.004, 0) * oud * (0.15 * plooi + 0.55 * _vlak_masker(p, [((0, -11.5, 175.4), (6.2, 5.0, 3.6))]))
    p = p - n * (sterk * rug - np.maximum(groef, -0.06))[:, None]
    print("groeven: hoogstens %.2f mm dieper" % (-10 * np.maximum(groef, -0.06).min()))
    print("plooien: ruggen gemiddeld %.2f mm lager, hoogstens %.2f mm" % (10 * (sterk * rug)[plooi > 0.5].mean(), 10 * (sterk * rug).max()))
    s["p"] = p
    bewaar(werk, "s4", **s)
    print("omtrek na stap 4:", omtrekfout(p, ZONES_ALLES))


# ---------------------------------------------------------------------------------------------------------------------
# Stap 5: de ogen

OOG_R, VLIES = hoofd.OOG_R, hoofd.HOORNVLIES
IRIS, PUPIL = 0.57, 0.20
# Per oog: de zichtbare oogspleet in het vooraanzicht, het midden van de pupil, en de kolommen waartussen de bol bloot ligt.
# Aan de neuskant gaat de huid van de traanheuvel over in de bol, aan de buitenkant de ooghoek.
OGEN = {
    "l": dict(spleet=[(603, 501), (612, 488.6), (628, 482.3), (646.4, 480.9), (664.5, 482.3), (680.5, 487.3), (690, 494.5), (688, 501), (673.6, 507.3),
                      (655.5, 510.5), (632.7, 509), (614.5, 505.5)], pupil=(649.2, 487), neus=(607, 621), buiten=(690, 679), midden=(2.98, -10.88)),
    "r": dict(spleet=[(461, 506.8), (451, 497.7), (435, 488), (421.4, 487.3), (405.5, 490.9), (389.5, 499), (380.5, 505.5), (387, 512.7), (401, 517),
                      (419, 519.5), (437, 517), (451, 512)], pupil=(417, 499.2), neus=(457, 443), buiten=(380.5, 391), midden=(-2.82, -10.84))}


def _rond(v, n=12):
    """Gesloten vloeiende lijn (Catmull-Rom) door de hoekpunten."""
    v = np.array(v, float)
    t = np.arange(n)[:, None] / n
    a, b, c, d = np.roll(v, 1, 0), v, np.roll(v, -1, 0), np.roll(v, -2, 0)
    return np.concatenate([0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t ** 2
                                  + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in range(len(v))])


def _opbol(o, d, c, r):
    """Voorste snijpunt van de kijklijnen met de bol; naast de bol het punt op de rand dat het dichtst bij de lijn ligt."""
    q = o - c
    b = d @ q
    h = b * b - (q @ q - r * r)
    w = o + d * (-b - np.sqrt(np.maximum(h, 0)))[:, None]
    v = w - c
    return c + v * np.minimum(1, r / np.maximum(np.linalg.norm(v, axis=1), 1e-9))[:, None]


def ogen(werk):
    """Losse oogbollen in de spleten van Tripo. Onder elke bol ligt het oogvlak van het hoofd 1,5 mm dieper,
    zodat de mesh gesloten blijft; voor de MetaHuman-versie ligt het op de bol zelf."""
    s = lees(werk, "s4")
    p, f = s["p"], s["f"]
    e, _ = randen(f, len(p))
    dicht, open_, bol = p.copy(), p.copy(), {}
    oog_o = _camera("voor")[0]
    for kant, g in OGEN.items():
        a, d = straal("voor", g["pupil"])
        cx, cy = g["midden"]
        # hoogte van het midden: de kijklijn van het portret loopt door het midden, de iris draait alleen opzij
        cz = (a + d * (cy - a[1]) / d[1])[2] - 0.12
        c = np.array([cx, cy, cz])
        iris = _opbol(a, d[None], c, OOG_R)[0]
        as_ = (iris - c) / np.linalg.norm(iris - c)
        bol[kant] = np.concatenate([c, as_])
        u = beeldpunt("voor", p)
        lijn = _rond(g["spleet"], 40)
        buurt = np.linalg.norm(p - c, axis=1) < 3.2
        k = np.nonzero(buurt)[0]
        binnen = k[_in_veelhoek(u[k, 0], u[k, 1], lijn) & (u[k, 2] < 127)]
        # 1. huid naast de spleet die in de bol zit, schuift naar buiten en neemt de omgeving mee
        buiten = np.setdiff1d(k, binnen)
        q = p[buiten]
        for sig in (0.30, 0.18, 0.10, 0.10):
            v = q - c
            straal_ = np.linalg.norm(v, axis=1)
            tekort = np.where(v @ np.array([0, -1.0, 0]) > -0.5, np.maximum(OOG_R + 0.06 - straal_, 0), 0)
            veld = Rooster(q, 0.06).glad((v / straal_[:, None] * tekort[:, None]).astype(np.float32), sig)
            q = q + 1.3 * veld
        v = q - c
        straal_ = np.linalg.norm(v, axis=1)
        diep = (straal_ < OOG_R + 0.045) & (v[:, 1] < 0.5)
        q[diep] = c + v[diep] / straal_[diep, None] * (OOG_R + 0.045)
        print("oog %s: midden %s, blik %.0f graden naar buiten, huid naar voren gemiddeld %.1f grootste %.1f mm" % (
            kant, c.round(2), abs(math.degrees(math.atan2(as_[0], -as_[1]))), 10 * np.linalg.norm(q - p[buiten], axis=1)[tekort > 0].mean() if (tekort > 0).any() else 0,
            10 * np.linalg.norm(q - p[buiten], axis=1).max()))
        dicht[buiten] = q
        # de lidrand netjes op de lijn van de spleet: de eerste rij punten ernaast schuift erop
        _, rr, uu, ww, k0 = _camera("voor")
        sch = k0["px_per_cm"] * k0["afstand"]
        uq = beeldpunt("voor", q)
        bij = np.nonzero((uq[:, 2] < 127) & (np.linalg.norm(q - c, axis=1) < 2.2) & (uq[:, 1] > lijn[:, 1].mean()) & (uq[:, 1] < lijn[:, 1].max() + 5))[0]
        for deel in np.array_split(bij, max(1, len(bij) // 4000)):
            af = np.linalg.norm(uq[deel, None, :2] - lijn[None], axis=2)
            j = af.argmin(1)
            n = af[np.arange(len(deel)), j] < 1.1
            st = (lijn[j[n]] - uq[deel[n], :2]) * uq[deel[n], 2:] / sch
            q[deel[n]] += st[:, :1] * rr - st[:, 1:] * uu
        open_[buiten] = q
        # 2. in de spleet: de huid van de hoeken loopt vloeiend naar de bol
        r = p[binnen] - oog_o
        ver = np.linalg.norm(r, axis=1)
        r /= ver[:, None]
        kol = u[binnen, 0]
        (n0, n1), (b0, b1) = g["neus"], g["buiten"]
        w = _zacht((kol - n0) / (n1 - n0)) * _zacht((kol - b0) / (b1 - b0))
        doel = _opbol(oog_o, r, c, OOG_R)
        dicht[binnen] = p[binnen] * (1 - w[:, None]) + doel * w[:, None]
        # met een losse bol duikt de huid eronder weg, zodat de zichtbare grens een vloeiende snijlijn is
        onder = c + (doel - c) * (1 - 0.15 / OOG_R)
        open_[binnen] = p[binnen] * (1 - w[:, None]) + onder * w[:, None]
        # de lidrand is de grens van twee verplaatsingen: heel kort uitstrijken
        in_ = np.zeros(len(p), bool)
        in_[binnen] = True
        grens = np.zeros(len(p))
        g2 = in_[e[:, 0]] != in_[e[:, 1]]
        grens[e[g2].ravel()] = 1
        for _ in range(2):
            grens = np.maximum(grens, Buren(e, len(p)).gemiddeld(grens) * 1.2).clip(0, 1)
        dicht = strijk(dicht, e, grens, 6)
        open_ = strijk(open_, e, 0.5 * grens * ~in_, 3)
    s["p"] = open_
    bewaar(werk, "s5", dicht=dicht, oog_l=bol["l"], oog_r=bol["r"], **s)


def oogbol(naam, c, as_, eenheid=1.0, collectie=None, mats=None):
    """Bol met de oorsprong in het midden en een bol hoornvlies voorop, zoals _oogbol in hoofd.py; `as_` is de blikrichting."""
    nu, nv = 96, 64
    th = (np.arange(1, nv) / nv) ** 1.25 * math.pi  # dichter bij de pupil fijner
    # een ring precies op de rand van pupil en iris
    b = -VLIES[0] * np.cos(th)
    breed = np.sin(th) * np.maximum(OOG_R, b + np.sqrt(np.maximum(VLIES[1] ** 2 - (VLIES[0] ** 2 - b * b), 0)))
    ringen = []
    for maat in (PUPIL, IRIS):
        ringen.append(int(np.abs(breed[:nv // 2] - maat).argmin()))
        th[ringen[-1]] = np.interp(maat, breed[:nv // 2], th[:nv // 2])
    ph = np.arange(nu) * 2 * math.pi / nu
    r = np.stack([np.outer(np.sin(th), np.cos(ph)), np.repeat(-np.cos(th)[:, None], nu, 1), np.outer(np.sin(th), np.sin(ph))], -1).reshape(-1, 3)
    r = np.concatenate([r, [[0, -1, 0], [0, 1, 0]]])
    b = VLIES[0] * r[:, 1]
    vlies = b + np.sqrt(np.maximum(VLIES[1] ** 2 - (VLIES[0] ** 2 - b * b), 0))
    straal_ = np.maximum(OOG_R, np.where(r[:, 1] < 0, vlies, 0))
    q = r * straal_[:, None]
    i = np.arange((nv - 1) * nu).reshape(nv - 1, nu)
    a, b2, c2, d = i[:-1], np.roll(i, -1, 1)[:-1], i[1:], np.roll(i, -1, 1)[1:]
    top, onder = len(q) - 2, len(q) - 1
    f = np.concatenate([np.stack([a, b2, c2], -1).reshape(-1, 3), np.stack([b2, d, c2], -1).reshape(-1, 3),
                        np.stack([np.full(nu, top), np.roll(i[0], -1), i[0]], 1), np.stack([np.full(nu, onder), i[-1], np.roll(i[-1], -1)], 1)])
    if (np.cross(q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]) * q[f].mean(1)).sum() < 0:
        f = f[:, ::-1]
    ring = np.where(f < top, f // nu, np.where(f == top, 0, nv)).max(1)  # de buitenste ring van elke driehoek
    mat = np.where(ring <= ringen[0], 2, np.where(ring <= ringen[1], 1, 0))
    o = maak_mesh(naam, q * eenheid, f, mat=mat, collectie=collectie)
    for x in mats or []:
        o.data.materials.append(x)
    o.location = Vector(np.asarray(c) * eenheid)
    o.rotation_euler = Vector((0, -1, 0)).rotation_difference(Vector(as_)).to_euler()
    return o


# ---------------------------------------------------------------------------------------------------------------------
# Leveren: textuur van de hals, materialen, blend en fbx

MAX_DRIEHOEKEN = 345000


def _bewaar_beeld(naam, a, pad):
    """Schrijft (rij, kolom, 3) met rij 0 onderaan, getallen zoals ze in het bestand moeten staan."""
    b = bpy.data.images.new(naam, a.shape[1], a.shape[0])
    b.colorspace_settings.name = "Non-Color"
    b.pixels.foreach_set(np.concatenate([np.clip(a, 0, 1), np.ones(a.shape[:2] + (1,))], -1).astype(np.float32).ravel())
    b.filepath_raw, b.file_format = pad, "JPEG"
    b.save(quality=94)
    bpy.data.images.remove(b)


def halstextuur(werk):
    """Kleur van het nieuwe halsdeel: huid van Tripo waar die te zien is, daartussen vloeiend aangevuld met huid van de nek."""
    s = lees(werk, "s2")
    huid = s["huid"]
    # huid is warm van kleur; leer, touw en hemd zijn dat veel minder
    verschil = huid[..., 0] - huid[..., 2]
    warm = (verschil > 0.27) & (huid[..., 0] > 0.38) & (np.arange(RIJEN)[:, None] < 230)
    # de bovenste rijen tellen altijd: die sluiten op de textuur van Tripo aan
    zicht = (_vouw2(warm.astype(float), 6) > 0.97) | (s["zicht"] & (_vouw2((verschil > 0.15).astype(float), 3) > 0.9))
    zicht[230:] = False
    zicht[:3] |= huid[:3, :, 0] > 0
    vol, dekking = zip(*(_vul(np.where(zicht, huid[..., i], 0), zicht, sigma=9.0, veer=12.0) for i in range(3)))
    a = np.stack(vol, -1) + 0.5 * s["fijn"][..., 1:] * (1 - dekking[0])[..., None]
    a = np.repeat(np.repeat(a, 2, 0), 2, 1)
    a = np.stack([_vouw2(a[..., i], 0.8) for i in range(3)], -1)[::-1]
    _bewaar_beeld("hals", a, os.path.join(werk, "tex_hals.jpg"))


def _materiaal(naam, kleur, ruw, werk=None, beeld=None, ruwbeeld=None):
    m = bpy.data.materials.new(naam)
    m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*kleur, 1)
    b.inputs["Roughness"].default_value = ruw
    if beeld:
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.abspath(os.path.join(werk, beeld)), check_existing=True)
        t.links.new(n.outputs[0], b.inputs["Base Color"])
    if ruwbeeld:  # glTF: ruwheid zit in groen
        n, d = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeSeparateColor")
        n.image = bpy.data.images.load(os.path.abspath(os.path.join(werk, ruwbeeld)), check_existing=True)
        n.image.colorspace_settings.name = "Non-Color"
        t.links.new(n.outputs[0], d.inputs[0])
        t.links.new(d.outputs[1], b.inputs["Roughness"])
    return m


OOGKLEUR = (("LV01_oogwit", (0.30, 0.21, 0.155), 0.30), ("LV01_iris", (0.055, 0.022, 0.008), 0.25), ("LV01_pupil", (0.004, 0.003, 0.003), 0.20))


def _opbouw(werk, eenheid, collectie=None):
    s = lees(werk, "s5")
    o = maak_mesh("LV01_hoofd_tripo", s["p"] * eenheid, s["f"], uv=s["uv"], mat=s["mat"], collectie=collectie)
    o.data.materials.append(_materiaal("LV01_huid", (1, 1, 1), 0.6, werk, "tex_basecolor.jpg", "tex_rm.jpg"))
    o.data.materials.append(_materiaal("LV01_huid_hals", (1, 1, 1), 0.75, werk, "tex_hals.jpg"))
    mats = [_materiaal(*x) for x in OOGKLEUR]
    return [o] + [oogbol("LV01_oog_" + k, s["oog_" + k][:3], s["oog_" + k][3:], eenheid, collectie, mats) for k in "lr"]


def nazicht(o):
    """Cijfers van een mesh zoals hij in de scene staat."""
    m = o.data
    m.calc_loop_triangles()
    f = np.empty(len(m.loop_triangles) * 3, np.int32)
    m.loop_triangles.foreach_get("vertices", f)
    p = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", p)
    w = np.array(o.matrix_world)
    f, p = f.reshape(-1, 3), p.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
    e, n = randen(f, len(p))
    v = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    return dict(punten=len(p), driehoeken=len(f), open_randen=int((n == 1).sum()), randen_meer_dan_2=int((n > 2).sum()),
                eilanden=len(np.unique(eilanden(e, len(p))[f])), losse_punten=len(p) - len(np.unique(f)), euler=len(np.unique(f)) - len(e) + len(f),
                nulvlakken=int((np.linalg.norm(v, axis=1) == 0).sum()), inhoud_liter=round(float((p[f[:, 0]] * v).sum() / 6 * 1000), 2),
                laag=p.min(0).round(4).tolist(), hoog=p.max(0).round(4).tolist())


def leveren(werk, uitvoer):
    leeg()
    halstextuur(werk)
    u = bpy.context.scene.unit_settings
    u.system, u.length_unit, u.scale_length = "METRIC", "METERS", 1.0
    col = bpy.data.collections.new("LV01_hoofd_tripo")
    bpy.context.scene.collection.children.link(col)
    delen = _opbouw(werk, 0.01, col)
    # de normal map van Tripo gaat mee, maar staat los: de mesh heeft het reliëf zelf, en de map kent de weggehaalde bolletjes nog
    t = delen[0].data.materials[0].node_tree
    n = t.nodes.new("ShaderNodeTexImage")
    n.image, n.label = bpy.data.images.load(os.path.abspath(os.path.join(werk, "tex_normal.jpg"))), "normal van Tripo (niet aangesloten)"
    n.image.colorspace_settings.name = "Non-Color"
    bpy.ops.file.pack_all()
    for o in delen:
        print(o.name, nazicht(o))
    blend = os.path.join(uitvoer, "hoofd_tripo_v1.blend")
    tijdelijk = os.path.join(werk, "hoofd_tripo_v1.blend")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(tijdelijk), compress=True)
    shutil.copyfile(tijdelijk, blend)
    # de versie voor MetaHuman: één dichte huid, de oogspleet op bolhoogte
    s = lees(werk, "s5")
    leeg()
    o = maak_mesh("LV01_hoofd_tripo_mh", s["dicht"] * 0.01, s["f"], uv=s["uv"])
    o.data.materials.append(bpy.data.materials.new("LV01_huid"))
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    m = o.modifiers.new("minder", "DECIMATE")
    m.ratio = MAX_DRIEHOEKEN / len(s["f"])
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="minder")
    print(o.name, nazicht(o))
    fbx = os.path.join(werk, "hoofd_tripo_mh.fbx")
    bpy.ops.export_scene.fbx(filepath=os.path.abspath(fbx), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, path_mode="STRIP")
    shutil.copyfile(fbx, os.path.join(uitvoer, "hoofd_tripo_mh.fbx"))
    # teruglezen wat er geschreven is
    leeg()
    bpy.ops.import_scene.fbx(filepath=os.path.abspath(fbx))
    print("teruggelezen fbx:", [(o.name, nazicht(o)) for o in bpy.data.objects if o.type == "MESH"])


# ---------------------------------------------------------------------------------------------------------------------
# Panelen: portret naast model, met de camera's van de kale portretten

UITSNEDE = {"voor": (170, 60, 890, 1060), "zij": (150, 40, 970, 1060)}
LICHT = [((0, -1, 0.75), 2.6, 25), ((0.5, -0.9, 0.2), 0.4, 50)]  # richting tegenover de camera, sterkte, zachtheid in graden
ACHTERGROND = (0.33, 0.33, 0.33)


def _scene(samples=32):
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", samples, True
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("licht")
    w.use_nodes = True
    sc.world = w
    knoop = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    knoop.inputs[0].default_value, knoop.inputs[1].default_value = (1, 1, 1, 1), 0.12
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam


def _render(naam, uit, vak):
    """Rendert de uitsnede op de schaal van het portret, in een scene in cm."""
    sc = bpy.context.scene
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    o_, r, u, w, k = _camera(naam)
    for ri, sterk, zacht in LICHT:
        l = bpy.data.lights.new("zon", "SUN")
        l.energy, l.angle = sterk, math.radians(zacht)
        o = bpy.data.objects.new("zon", l)
        ri = ri[0] * r + ri[1] * w + np.array([0, 0, ri[2]])
        o.rotation_euler = Vector(-ri).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
    b, h = 1024, 1536
    c = sc.camera.data
    c.sensor_fit, c.sensor_height, c.clip_start, c.clip_end = "VERTICAL", 24, 1, 1000
    c.lens = 24 * k["px_per_cm"] * k["afstand"] / h
    c.shift_x, c.shift_y = (b / 2 - k["punt"][0]) / h, (k["punt"][1] - h / 2) / h
    sc.camera.matrix_world = Matrix.Translation(o_) @ Matrix((r, u, -w)).transposed().to_4x4()
    x = sc.render
    x.resolution_x, x.resolution_y, x.resolution_percentage, x.film_transparent = b, h, 100, True
    x.use_border = x.use_crop_to_border = True
    x.border_min_x, x.border_max_x, x.border_min_y, x.border_max_y = vak[0] / b, vak[2] / b, 1 - vak[3] / h, 1 - vak[1] / h
    x.image_settings.file_format, x.image_settings.color_mode, x.filepath = "PNG", "RGBA", os.path.abspath(uit)
    bpy.ops.render.render(write_still=True)


def panelen(werk, uitvoer, portretten):
    from PIL import Image
    klei = {}
    for soort in ("grijs", "kleur"):
        leeg()
        delen = _opbouw(werk, 1.0)
        if soort == "grijs":
            delen[0].data.materials.clear()
            delen[0].data.materials.append(_materiaal("klei", (0.36,) * 3, 0.85))
            delen[0].data.polygons.foreach_set("material_index", np.zeros(len(delen[0].data.polygons), np.int32))
            for m, g in zip(delen[1].data.materials, (0.40, 0.045, 0.008)):
                next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (g, g, g, 1)
        _scene()
        for naam, vak in UITSNEDE.items():
            pad = os.path.join(werk, "beeld_%s_%s.png" % (soort, naam))
            _render(naam, pad, vak)
            a = Image.open(pad).convert("RGBA")
            onder = Image.new("RGBA", a.size, tuple(int(255 * x) for x in ACHTERGROND) + (255,))
            onder.alpha_composite(a)
            klei[soort, naam] = onder.convert("RGB")
    for naam, vak in UITSNEDE.items():
        portret = Image.open(os.path.join(portretten, "LV01-kaal-%s.png" % naam)).convert("RGB").crop(vak)
        for bestand, rij in (("paneel_%s.jpg" % naam, [portret, klei["grijs", naam], klei["kleur", naam]]),
                             ("keuring_%s.jpg" % naam, [portret.convert("L"), klei["grijs", naam].convert("L")])):
            b, h = portret.size
            vel = Image.new(rij[0].mode, (b * len(rij), h))
            for i, x in enumerate(rij):
                vel.paste(x.resize((b, h)), (b * i, 0))
            vel.save(os.path.join(uitvoer, bestand), quality=93)


STAPPEN = ("laden", "plaatsen", "kleren", "vorm", "oppervlak", "ogen", "leveren", "panelen")


def main(arg):
    if len(arg) < 4 or any(a not in STAPPEN for a in arg[4:]):
        sys.exit(__doc__)
    bron, werk, uitvoer, portretten = arg[:4]
    os.makedirs(werk, exist_ok=True)
    os.makedirs(uitvoer, exist_ok=True)
    extra = {"laden": lambda: laden(bron, werk), "leveren": lambda: leveren(werk, uitvoer), "panelen": lambda: panelen(werk, uitvoer, portretten)}
    for stap in STAPPEN:
        if not arg[4:] or stap in arg[4:]:
            t = time.time()
            print("== " + stap, flush=True)
            extra.get(stap, lambda: globals()[stap](werk))()
            print("   %.0f s" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
