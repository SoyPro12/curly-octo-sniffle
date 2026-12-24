"""Versie 2 van LV01_hoofd_tripo: werkt de punten van de blinde jury (ronde 6) weg in hoofd_tripo_v1.blend.

Punten worden verplaatst; topologie en UV's van het hoofd blijven die van v1. Nieuw oppervlak zijn alleen de losse delen van het oog:
oogbol, hoornvlies, traanheuvel en traanrand.

Rekenruimte zoals in hoofd_tripo.py: centimeter, zijn linkerkant op +x, hij kijkt naar -Y. Beeldpunten gelden in de kale portretten.
"zij" is zijn rechterprofiel. Wat daar gemeten is, geldt gespiegeld voor links, behalve waar het vooraanzicht iets anders zegt.

Gebruik (Python met bpy, of Blender met --background --python):
    python hoofd_tripo_v2.py <hoofd_tripo_v1.blend> <werkmap> <uitvoermap> <map met de kale portretten> [stap ...]
Stappen: laden vorm plooien oor oppervlak ogen leveren panelen. Zonder stap draait alles in die volgorde.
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
import hoofd_tripo as T  # noqa: E402  (camera's, gereedschap en maten; wordt niet aangepast)

KAAL, _zacht = T.KAAL, T._zacht
SPIEGEL = np.array([-1.0, 1.0, 1.0])

# ---------------------------------------------------------------------------------------------------------------------
# Gereedschap


def _lijn(punten, n=10):
    """Vloeiende open lijn (Catmull-Rom); elk punt mag extra waarden meedragen."""
    p = np.asarray(punten, float)
    if len(p) < 3:
        return np.stack([p[0] + (p[-1] - p[0]) * t for t in np.linspace(0, 1, n)])
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    uit = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
           for a, b, c, d in zip(q[:-3], q[1:-2], q[2:-1], q[3:])]
    return np.vstack(uit + [p[-1:]])


def _langs(van, naar, n):
    """Paart twee lijnen op gelijke booglengte: n paren (beeldpunt model, beeldpunt portret)."""
    uit = []
    for l in (van, naar):
        l = _lijn(l)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))])
        t = np.linspace(0, s[-1], n)
        uit.append(np.stack([np.interp(t, s, l[:, i]) for i in range(2)], 1))
    return list(zip(*uit))


class Zicht:
    """Voorste oppervlak in een portretcamera, om beeldpunten op de huid te leggen. `kant` -1 kijkt in het gespiegelde profiel."""

    def __init__(self, naam, p, kant=1):
        self.naam, self.kant, self.p = naam, kant, p
        self.u = T.beeldpunt(naam, p if kant == 1 else p * SPIEGEL)
        i = np.round(self.u[:, :2]).astype(int)
        ok = (i[:, 0] >= 0) & (i[:, 0] < 1024) & (i[:, 1] >= 0) & (i[:, 1] < 1536)
        orde = np.nonzero(ok)[0]
        orde = orde[np.argsort(-self.u[orde, 2])]
        self.k = np.full((1536, 1024), -1)
        self.k[i[orde, 1], i[orde, 0]] = orde

    def raak(self, xy, r=2):
        x, y = np.round(xy).astype(int)
        b = self.k[y - r:y + r + 1, x - r:x + r + 1].ravel()
        b = b[b >= 0]
        return self.p[b[self.u[b, 2].argmin()]]

    def leg(self, lijn, r=2):
        return np.array([self.raak(q[:2], r) for q in lijn])

    def stoot(self, plek, van, naar):
        """Verplaatsing in cm, evenwijdig aan het beeld, van beeldpunt naar beeldpunt op de diepte van `plek`."""
        _, r, u, _, k = T._camera(self.naam)
        q = plek if self.kant == 1 else plek * SPIEGEL
        s = T.beeldpunt(self.naam, q[None])[0, 2] / (k["px_per_cm"] * k["afstand"])
        d = (r * (naar[0] - van[0]) - u * (naar[1] - van[1])) * s
        return d if self.kant == 1 else d * SPIEGEL


def trek(p, zicht, paren, bereik, demping=0.05, w=None, zkeer=1.0):
    """Trekt beeldpunten van het model naar die van het portret, met een vloeiend veld ertussen."""
    plek = np.array([zicht.raak(a) for a, _ in paren])
    stoot = np.array([zicht.stoot(q, a, b) for q, (a, b) in zip(plek, paren)])
    stoot[:, 2] *= zkeer
    nieuw = T.buig(p, plek, stoot, bereik, demping)
    d = np.linalg.norm(nieuw - p, axis=1)
    print("  getrokken: %d paren, grootste stoot %.1f mm, grootste verplaatsing %.1f mm" % (len(paren), 10 * np.linalg.norm(stoot, axis=1).max(), 10 * d.max()))
    return nieuw if w is None else p + (nieuw - p) * w[:, None]


def vast(punten):
    return [(q, q) for q in punten]


def _naar_lijn(p, lijn):
    """Afstand van punten tot een lijn in de ruimte, en de plaats langs die lijn (als index)."""
    af, plek = np.full(len(p), np.inf), np.zeros(len(p))
    for i in range(len(lijn) - 1):
        a, b = lijn[i, :3], lijn[i + 1, :3]
        t = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-12), 0, 1)
        d = np.linalg.norm(p - a - t[:, None] * (b - a), axis=1)
        k = d < af
        af[k], plek[k] = d[k], i + t[k]
    return af, plek


def kerf(p, n, zicht, lijn, rug=0.25, r=2):
    """Groef (diepte in mm > 0) of rug (< 0) langs een lijn van beeldpunten (kolom, rij, diepte, halve breedte in mm)."""
    lijn = _lijn(lijn, 6)
    q = zicht.leg(lijn, r)
    for _ in range(2):  # de diepte van de geraakte punten springt in de plooien zelf: vlak de lijn in de ruimte af
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    bereik = 4 * lijn[:, 3].max() / 10
    k = np.nonzero(((p > q.min(0) - bereik) & (p < q.max(0) + bereik)).all(1))[0]
    af, t = _naar_lijn(p[k], q)
    i = np.arange(len(lijn))
    diep, breed = np.interp(t, i, lijn[:, 2]) / 10, np.interp(t, i, lijn[:, 3]) / 10
    s = af / breed
    h = -diep * np.exp(-s ** 2) + rug * diep * np.exp(-((s - 2.1) / 0.9) ** 2)
    p = p.copy()
    p[k] += n[k] * h[:, None]
    return p


def veelhoek(u, v, zacht_px):
    """Gewicht 1 binnen een veelhoek in beeldpunten, naar 0 over `zacht_px` buiten de rand."""
    v = np.array(v, float)
    w = T._in_veelhoek(u[:, 0], u[:, 1], v).astype(float)
    bij = np.nonzero((w == 0) & (u[:, 0] > v[:, 0].min() - zacht_px) & (u[:, 0] < v[:, 0].max() + zacht_px)
                     & (u[:, 1] > v[:, 1].min() - zacht_px) & (u[:, 1] < v[:, 1].max() + zacht_px))[0]
    af = np.full(len(bij), np.inf)
    for a, b in zip(v, np.roll(v, -1, 0)):
        t = np.clip((u[bij, :2] - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        af = np.minimum(af, np.linalg.norm(u[bij, :2] - a - t[:, None] * (b - a), axis=1))
    w[bij] = _zacht(1 - af / zacht_px)
    return w


def band(p, n, fijn, sigma):
    """Hoogte van het reliëf tussen `fijn` (al gladgestreken) en een vlak met straal sigma, zonder de kromming van het hoofd."""
    q = T.Rooster(fijn, sigma / 2.5)
    h = ((fijn - q.glad(fijn.astype(np.float32), sigma)) * n).sum(1)
    return h - T.Rooster(fijn, sigma / 1.2).glad(h.astype(np.float32), 2.6 * sigma)


def _raam(f, n):
    e, _ = T.randen(f, n)
    return e, T.Buren(e, n)


# ---------------------------------------------------------------------------------------------------------------------
# Stap 0: laden


def laden(bron, werk):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(bron))
    m = bpy.data.objects["LV01_hoofd_tripo"].data
    p, f = np.empty(len(m.vertices) * 3, np.float32), np.empty(len(m.loops), np.int32)
    uv, mat = np.empty(len(m.loops) * 2, np.float32), np.empty(len(m.polygons), np.int32)
    m.vertices.foreach_get("co", p)
    m.loops.foreach_get("vertex_index", f)
    m.uv_layers[0].data.foreach_get("uv", uv)
    m.polygons.foreach_get("material_index", mat)
    for b in bpy.data.images:
        if b.packed_file:
            with open(os.path.join(werk, os.path.basename(b.name)), "wb") as uit:
                uit.write(b.packed_file.data)
    T.bewaar(werk, "v0", p=p.reshape(-1, 3).astype(float) * 100, f=f.reshape(-1, 3), uv=uv.reshape(-1, 3, 2), mat=mat)
    print("geladen: %d punten, %d driehoeken" % (len(p) // 3, len(f) // 3))


# ---------------------------------------------------------------------------------------------------------------------
# Stap 1: de vorm. Alles hieronder is afgelezen op 3 tot 5 keer vergroting: eerst het model (v1), dan het portret.

OOR_BUITEN = ([(430, 434), (410, 423), (390, 420), (365, 421), (340, 428), (324, 437), (315, 446), (306, 461), (299, 480), (295, 500), (295, 520), (297, 540),
               (302, 560), (307, 580), (316, 599), (328, 618), (344, 638), (371, 657), (400, 672), (435, 682)],
              [(430, 432), (410, 416), (395, 410), (376, 408), (357, 413), (342, 422), (331, 432), (323, 441), (316, 461), (312, 480), (313, 500), (316, 520),
               (321, 540), (328, 559), (339, 578), (352, 598), (368, 618), (386, 638), (405, 657), (430, 670)])
OOR_LEL = ([(435, 682), (460, 677), (472, 664), (476, 645), (477, 630)], [(430, 670), (445, 666), (455, 658), (461, 645), (462, 630)])
OOR_RAND = ([(425, 455), (415, 445), (390, 442), (365, 445), (345, 454), (339, 460), (324, 480), (319, 500), (318, 520), (321, 540), (326, 560), (333, 580), (346, 600)],
            [(418, 447), (405, 430), (380, 423), (360, 428), (345, 437), (332, 455), (326, 480), (326, 500), (329, 520), (335, 540), (341, 560), (350, 580), (363, 600)])
OOR_SCHELP = ([(405, 500), (381, 510), (366, 520), (358, 540), (355, 560), (360, 580), (380, 588), (415, 600), (444, 606)],
              [(392, 500), (378, 510), (370, 520), (367, 540), (371, 560), (383, 578), (403, 586), (425, 595), (441, 595)])
OOR_TRAGUS = ([(437, 505), (432, 525), (430, 550), (431, 575), (441, 592)], [(439, 505), (437, 522), (438, 545), (442, 565), (449, 580)])
OOR_VAST = [(500, 450), (502, 500), (505, 560), (508, 620), (505, 680), (470, 715), (420, 730), (370, 715), (320, 690), (285, 640), (265, 590), (255, 530), (258, 470),
            (280, 420), (320, 390), (380, 378), (440, 395), (480, 420)]

KAAK_ZIJ = [((462, 738), (463, 722)), ((470, 763), (472, 750)), ((481, 780), (484, 766)), ((500, 794), (501, 776)), ((520, 800), (520, 779)), ((540, 803), (540, 782)),
            ((560, 807), (560, 793)), ((575, 819), (575, 810)), ((590, 835), (592, 826)), ((605, 847), (608, 835)), ((630, 859), (630, 846)), ((660, 869), (660, 860)),
            ((690, 875), (690, 874))]
KAAK_ZIJ_VAST = [(480, 640), (500, 690), (540, 720), (580, 740), (620, 770), (660, 800), (440, 830), (480, 860), (520, 880), (560, 900), (420, 760)]
KAAK_VOOR_VAST = [(440, 800), (640, 800), (480, 850), (600, 850), (520, 880), (570, 880)]

PLOOI_ZIJ = [((766, 690), (757, 690)), ((752, 717), (743, 717)), ((742, 745), (730, 745)), ((737, 775), (726, 775)), ((737, 800), (725, 798)), ((708, 715), (701, 715)),
             ((702, 750), (695, 750)), ((701, 790), (691, 790)), ((702, 825), (690, 825)),
             ((762, 770), (747, 768)), ((750, 785), (734, 782))]
PLOOI_ZIJ_VAST = [(790, 660), (800, 700), (790, 730), (670, 700), (660, 760), (655, 820), (700, 660), (750, 640), (790, 800), (760, 840), (720, 860)]

KIN_ZIJ = [((831, 759), (831, 759)), ((828, 770), (834, 770)), ((824, 783), (830, 783)), ((819, 797), (823, 797)), ((818, 811), (821, 811)), ((824, 828), (828, 828)),
           ((827, 848), (832, 848)), ((824, 866), (831, 866)), ((816, 881), (824, 881)), ((802, 896), (810, 895)), ((784, 904), (787, 907)), ((764, 904), (764, 908))]
KIN_ZIJ_VAST = [(840, 690), (836, 725), (820, 745), (720, 890), (700, 800), (740, 830)]

MOND_VOOR = [((460, 763), (460, 762)), ((500, 759), (500, 756)), ((545, 763), (545, 760)), ((580, 758), (580, 755)), ((605, 760), (605, 757)),
             ((625, 763), (622, 760)), ((645, 765), (639, 765)), ((660, 765), (650, 773))]
MOND_VOOR_VAST = [(480, 735), (545, 735), (610, 735), (650, 735), (672, 725), (690, 760), (678, 745), (679, 768), (682, 790), (480, 800), (545, 800), (600, 795), (640, 805), (680, 800), (430, 770)]

VOORHOOFD_ZIJ = [((740, 275), (740, 263)), ((700, 292), (700, 273)), ((665, 315), (665, 298)), ((760, 303), (760, 294)), ((720, 316), (720, 300)), ((685, 338), (685, 315)),
                 ((780, 336), (780, 323)), ((740, 350), (740, 329)), ((705, 370), (705, 338)), ((780, 367), (780, 352)), ((740, 380), (740, 354)), ((712, 398), (710, 364))]
VOORHOOFD_ZIJ_VAST = [(790, 262), (800, 298), (812, 332), (815, 362), (780, 420), (740, 435), (700, 440), (670, 430), (650, 400), (600, 360), (580, 320), (600, 260), (660, 230),
                      (720, 210), (560, 400), (640, 460)]


LEL_VOOR = [((795, 424), (798, 430)), ((775, 430), (775, 435)), ((812, 440), (814, 443)), ((765, 643), (761, 655)), ((783, 636), (778, 646)), ((753, 632), (751, 640)), ((795, 612), (793, 616))]
LEL_VOOR_VAST = [(818, 500), (775, 500), (750, 440), (785, 580), (800, 580), (770, 590), (735, 640), (735, 600), (738, 680)]


def _oordoel(q):
    """Het portret van opzij zet het oor 3,4 mm hoger dan v1, dat van voren niet. Het doel ligt ertussen."""
    x, y = q
    return (x, y + 6 + 4 * (y - 405) / 268)


def _oogvrij(p):
    """0 rond de ogen, zodat de trekvelden de nagemeten oogspleet laten staan."""
    w = np.ones(len(p))
    for x, z in ((3.1, 170.4), (-3.0, 170.2)):
        w *= _zacht((np.linalg.norm((p - (x, -11.8, z)) / (1.5, 1.5, 1.0), axis=1) - 1.0) / 0.9)
    return w


def _oorgewicht(p, kant):
    u = T.beeldpunt("zij", p if kant == -1 else p * SPIEGEL)
    v = np.array(OOR_BUITEN[1] + OOR_LEL[1][1:] + [(470, 560), (462, 470)], float)
    return veelhoek(u, v, 14) * (p[:, 0] * kant > 0) * _zacht((np.abs(p[:, 0]) - 6.0) / 0.8)


def vorm(werk):
    s = T.lees(werk, "v0")
    p = s["p"]
    print("omtrek voor:", T.omtrekfout(p, T.ZONES_ALLES))
    vrij = _oogvrij(p)
    # 1. oren: achterrand, rand, schelp en tragus. Links krijgt dezelfde schuif naar voren; zijn hoogte komt uit het vooraanzicht.
    paren = (_langs(*OOR_BUITEN, 22) + _langs(*OOR_LEL, 5)[1:] + _langs(*OOR_RAND, 14) + _langs(*OOR_SCHELP, 9) + _langs(*OOR_TRAGUS, 4))
    paren = [(tuple(a), _oordoel(b)) for a, b in paren] + vast(OOR_VAST)
    for kant, zkeer in ((1, 1.0), (-1, 0.0)):
        p = trek(p, Zicht("zij", p, kant), paren, 0.62, 0.10, zkeer=zkeer)
    # zijn linkeroor van voren: de lel op de rij van het portret
    p = trek(p, Zicht("voor", p), LEL_VOOR + vast(LEL_VOOR_VAST), 0.8, 0.05)
    # 2. voorhoofdslijnen van opzij, op beide slapen
    for kant in (1, -1):
        p = trek(p, Zicht("zij", p, kant), VOORHOOFD_ZIJ + vast(VOORHOOFD_ZIJ_VAST), 0.95, 0.05, w=vrij * _zacht((-kant * p[:, 0] - 0.5) / 2.5))
    # 3. wangplooien en mondhoek van opzij, kaakrand van opzij
    for kant in (1, -1):
        w = vrij * _zacht((-kant * p[:, 0] - 0.8) / 1.2)
        if kant == 1:  # links volgen de plooien het vooraanzicht
            p = trek(p, Zicht("zij", p), PLOOI_ZIJ + vast(PLOOI_ZIJ_VAST), 0.75, 0.06, w=w)
        p = trek(p, Zicht("zij", p, kant), KAAK_ZIJ + vast(KAAK_ZIJ_VAST), 0.95, 0.05, w=w)
    # 4. mond, onderlip en kin
    p = trek(p, Zicht("voor", p), MOND_VOOR + vast(MOND_VOOR_VAST), 0.55, 0.05)
    p = trek(p, Zicht("zij", p), KIN_ZIJ + vast(KIN_ZIJ_VAST), 0.75, 0.05, w=_zacht((4.2 - np.abs(p[:, 0])) / 2.0))
    # 5. kaakrand van voren, als laatste: hier vroeg Jonas om
    for bereik in (1.9, 1.4, 1.0):
        p = trek(p, Zicht("voor", p), _kaakparen(p) + vast(KAAK_VOOR_VAST), bereik, 0.12, w=vrij)
    print("omtrek na:", T.omtrekfout(p, T.ZONES_ALLES))
    s["p"] = p
    T.bewaar(werk, "v1", **s)
    kaakmaat(p, "na vorm")


KAAKRAND_L = np.array([(770, 362), (780, 370), (790, 377), (800, 382), (820, 391), (840, 401), (850, 407), (860, 416), (870, 430), (880, 448), (890, 462)], float)
KAAKRAND_R = np.array([(770, 716), (780, 714), (800, 705), (820, 698), (835, 690), (850, 680), (860, 665), (870, 655), (880, 640), (890, 628)], float)


def _kaakrand(p):
    """De sprong van gezicht naar hals in het vooraanzicht: rij, kolom links en rechts in beeld."""
    u = T.beeldpunt("voor", p)
    i = np.floor(u[:, :2] / 2).astype(int)
    ok = (i[:, 0] >= 0) & (i[:, 0] < 512) & (i[:, 1] >= 0) & (i[:, 1] < 768)
    z = np.full((768, 512), 999.0)
    np.minimum.at(z, (i[ok, 1], i[ok, 0]), u[ok, 2])
    uit = []
    for rij in range(770, 891, 10):
        r = z[rij // 2]
        l = [c for c in range(178, 240) if r[c - 1] - r[c + 1] > 1.2 and r[c - 1] > r[c]]
        m = [c for c in range(305, 368) if r[c + 1] - r[c - 1] > 1.2 and r[c + 1] < 900]
        uit.append((rij, 2 * l[-1] + 1 if l else np.nan, 2 * m[0] + 1 if m else np.nan))
    return np.array(uit, float)


def _kaakparen(p):
    uit = []
    # de buitenlijn van de wang boven de kaakhoek en van de hals eronder
    u = T.beeldpunt("voor", p)
    links, rechts = (np.array(a + b, float)[:, ::-1] for a, b in zip(T.hoofd.OMTREK["voor"]["kaakhoek"], T.hoofd.OMTREK["voor"]["hals"]))
    for rij in [*range(690, 760, 10), *range(790, 860, 10)]:
        x = u[np.abs(u[:, 1] - rij) < 1.0, 0]
        for x, doel, kant in ((x.min(), np.interp(rij, *links.T), 1), (x.max(), np.interp(rij, *rechts.T), -1)):
            uit.append(((x + 3 * kant, rij), (doel + 3 * kant, rij)))
    for rij, l, r in _kaakrand(p):
        for x, doel, kant in ((l, np.interp(rij, *KAAKRAND_L.T), 1), (r, np.interp(rij, *KAAKRAND_R.T), -1)):
            if np.isfinite(x) and abs(x - doel) < 32:
                uit.append(((x + 3 * kant, rij), (doel + 3 * kant, rij)))
    return uit


def kaakmaat(p, wat):
    k = _kaakrand(p)
    l, r = np.interp(k[:, 0], *KAAKRAND_L.T) - k[:, 1], k[:, 2] - np.interp(k[:, 0], *KAAKRAND_R.T)
    print("kaakrand van voren, %s: mm te breed (+) of te smal (-), per rij 770..890" % wat)
    print("   zijn rechterkant", (l / 3.69).round(1).tolist())
    print("   zijn linkerkant ", (r / 3.69).round(1).tolist())


# ---------------------------------------------------------------------------------------------------------------------
# Stap 2: wangplooien, kaakrand, lip

# de twee plooien naast de mond blijven van v1 (alleen verplaatst); wat erachter ligt, gaat weg
WANG = [(480, 690), (520, 640), (600, 610), (650, 590), (672, 610), (684, 660), (690, 690), (680, 740), (674, 800), (678, 840), (672, 862), (620, 846), (575, 810), (520, 782), (485, 752)]
WANG_VOUW = [(652, 625), (676, 625), (676, 690), (664, 750), (640, 752), (638, 690)]  # restje van een diepe vouw
G_ONDIEP = [(662, 720, 0.1, 2.0), (655, 750, 0.45, 2.2), (651, 785, 0.45, 2.2), (653, 815, 0.4, 1.6), (656, 842, 0.1, 1.4)]
HOLTE = [(715, 618, 0.6, 5.5), (690, 636, 2.0, 6.5), (655, 658, 2.0, 7.0), (625, 688, 1.6, 7.0), (606, 725, 1.0, 6.5), (592, 765, 0.3, 6.0)]
RAND_KAAK = [(466, 735, -0.1, 4), (476, 748, -0.4, 4), (492, 762, -0.5, 4), (520, 768, -0.5, 4), (548, 775, -0.5, 4), (572, 797, -0.5, 4), (600, 820, -0.5, 4), (635, 838, -0.4, 4),
             (670, 853, -0.3, 4), (700, 866, -0.1, 4)]
ONDER_KAAK = [(460, 725, 0.3, 3.4), (470, 760, 1.0, 3.6), (486, 782, 1.5, 3.8), (510, 793, 1.7, 4.0), (540, 797, 1.6, 4.0), (563, 811, 1.4, 3.8), (585, 833, 1.2, 3.6), (615, 853, 0.9, 3.4),
              (650, 868, 0.5, 3.4), (680, 880, 0.1, 3.4)]
# mond, van voren
LIPRAND_ONDER = [(462, 771, -0.05, 1.0), (480, 776, -0.12, 1.0), (505, 780, -0.18, 1.0), (540, 782, -0.18, 1.0), (575, 780, -0.18, 1.0), (600, 774, -0.12, 1.0), (622, 767, -0.05, 1.0)]
LIPRAND_KUIL = [(502, 786, 0.05, 1.5), (520, 789, 0.35, 1.7), (545, 790, 0.5, 1.8), (572, 788, 0.35, 1.7), (598, 783, 0.05, 1.5)]
LIPRAND_BOVEN = [(480, 753, -0.05, 0.9), (500, 747, -0.12, 0.9), (524, 742, -0.15, 0.9), (545, 748, -0.1, 0.9), (566, 742, -0.15, 0.9), (595, 746, -0.12, 0.9), (620, 753, -0.05, 0.9)]
MONDHOEK_L = [(630, 762, 0.1, 0.8), (642, 768, 0.6, 0.9), (652, 777, 0.6, 1.0), (660, 787, 0.1, 1.0)]
KINVOUW = [(500, 831, 0.1, 1.3), (530, 827, 0.35, 1.3), (560, 826, 0.35, 1.3), (590, 830, 0.1, 1.3)]
SPLEETEIND = [(655, 757), (669, 757), (670, 769), (660, 770)]
BOLLING = [(445, 790, -0.2, 3.4), (465, 791, -0.6, 3.6), (485, 793, -0.9, 3.4), (502, 798, -0.7, 2.8), (512, 806, -0.1, 2.6)]  # naast de kuil onder de onderlip
# de strengen van de hals van opzij, en de schuine krassen die v1 daar had
NEK = [(290, 660), (330, 660), (370, 760), (400, 850), (440, 940), (440, 1010), (370, 1000), (330, 880), (310, 760)]
G_NEK = [[(312, 720, 0.1, 4), (320, 770, 1.0, 4), (324, 830, 1.3, 4.5), (330, 880, 0.9, 4.5), (338, 930, 0.1, 4.5)],
         [(368, 740, 0.1, 4), (376, 790, 1.2, 4), (387, 850, 2.0, 4.5), (393, 920, 2.0, 5), (398, 980, 1.6, 5), (406, 1040, 0.2, 5)]]
DEUK = [(476, 778), (505, 785), (520, 797), (512, 815), (485, 812), (464, 792)]
PUNTJES = [("voor", (478, 843), 0.16), ("voor", (484, 838), 0.12), ("zij", (788, 886), 0.20), ("zij", (790, 692), 0.10), ("voor", (481, 892), 0.18), ("voor", (545, 797), 0.08)]
KOMMEN = [[(424, 790), (465, 794), (488, 806), (494, 836), (450, 845), (424, 835)], [(600, 786), (640, 782), (672, 785), (674, 835), (640, 840), (600, 836)]]


def plooien(werk):
    s = T.lees(werk, "v1")
    p, f = s["p"], s["f"]
    e, b = _raam(f, len(p))
    zij = {k: T.beeldpunt("zij", p if k == 1 else p * SPIEGEL) for k in (1, -1)}
    voor = T.beeldpunt("voor", p)
    n = T.normalen(b.glad(p, 40), f)
    # 1. de evenwijdige plooien weg, de huid erop blijft
    fijn = b.glad(p, 16)
    h = band(p, n, fijn, 0.42)
    w = np.zeros(len(p))
    for kant, sterk in ((1, 0.92), (-1, 0.75)):
        w = np.maximum(w, sterk * veelhoek(zij[kant], WANG, 18) * (kant * p[:, 0] < -2.5))
    print("plooien wang: reliëf rms %.2f mm voor" % (10 * h[w > 0.6].std()))
    p = p - n * (h * w)[:, None]
    p = T.strijk(p, e, veelhoek(zij[1], WANG_VOUW, 12) * (p[:, 0] < -2.5), 160)
    p = p - n * (0.85 * h * veelhoek(zij[1], NEK, 25) * (p[:, 0] < -2))[:, None]
    # de lensvormige kommen naast de kin
    w = sum(veelhoek(voor, v, 30) for v in KOMMEN) * (p[:, 1] < -7)
    p = p - n * (0.75 * band(p, n, b.glad(p, 16), 0.85) * w)[:, None]
    # het verlengde van de mondspleet links dichtstrijken
    p = T.strijk(p, e, veelhoek(voor, SPLEETEIND, 5) * (p[:, 1] < -7), 200)
    weg = np.zeros(len(p))
    for naam, xy, r in PUNTJES:
        weg = np.maximum(weg, _zacht((r + 0.05 - np.linalg.norm(p - T.raak(naam, p, xy), axis=1)) / 0.05))
    p = T.strijk(p, e, weg, 300)
    n = T.normalen(b.glad(p, 40), f)
    # 2. wat het portret wel heeft: een holte onder het jukbeen, een ondiepe vouw, en een kaakrand met een inham eronder
    for kant, sterk in ((1, 1.0), (-1, 0.8)):
        z = Zicht("zij", p, kant)
        for lijn in (HOLTE, ONDER_KAAK, RAND_KAAK, G_ONDIEP):
            p = kerf(p, n, z, [(a, c, d * sterk, m) for a, c, d, m in lijn], 0.1)
    for lijn in G_NEK:
        p = kerf(p, n, Zicht("zij", p), lijn, 0.15)
    # 3. mond: hoek, grens tussen rood en huid, een ondiepe groef onder de onderlip
    z = Zicht("voor", p)
    for lijn in (BOLLING, MONDHOEK_L, LIPRAND_KUIL, LIPRAND_ONDER, LIPRAND_BOVEN, KINVOUW):
        p = kerf(p, n, z, lijn, 0.0)
    # de donkere deuk rechts onder de onderlip, en de kaakrand terug op zijn lijn
    u = T.beeldpunt("voor", p)
    p = T.strijk(p, e, veelhoek(u, DEUK, 12) * (p[:, 1] < -7), 700)
    p = trek(p, Zicht("voor", p), _kaakparen(p) + vast(KAAK_VOOR_VAST), 1.0, 0.12, w=_oogvrij(p))
    print("omtrek na plooien:", T.omtrekfout(p, T.ZONES_ALLES))
    kaakmaat(p, "na plooien")
    s["p"] = p
    T.bewaar(werk, "v2", **s)


# ---------------------------------------------------------------------------------------------------------------------
# Stap 3: het oor van binnen en erachter. Beeldpunten van het portret; _oordoel zet ze op de plaats van het model.

O_GOOT = [(395, 434, 0.4, 1.8), (370, 438, 0.7, 2.0), (350, 450, 0.9, 2.0), (339, 472, 1.0, 2.0), (337, 500, 1.1, 1.9), (341, 530, 1.1, 1.8), (349, 558, 1.0, 1.7), (361, 583, 0.8, 1.5), (376, 604, 0.4, 1.4)]
O_TEGENHELIX = [(372, 470, -0.5, 2.2), (364, 495, -1.0, 2.0), (356, 520, -1.2, 1.9), (354, 545, -1.2, 1.8), (362, 567, -1.2, 1.7), (378, 585, -1.1, 1.6), (400, 594, -1.1, 1.6), (420, 600, -1.2, 1.7),
                (433, 603, -0.8, 1.6)]
O_BEEN = [(368, 490, -0.4, 1.8), (385, 487, -0.8, 1.8), (403, 480, -0.8, 1.7), (416, 474, -0.3, 1.5)]
O_DRIEHOEK = [(380, 455, 0.4, 2.4), (394, 455, 1.2, 2.4), (404, 459, 1.0, 2.0)]
O_CYMBA = [(384, 520, 0.6, 1.8), (395, 511, 1.4, 2.0), (403, 506, 0.8, 1.8)]
O_WORTEL = [(395, 540, -0.4, 1.6), (412, 528, -0.8, 1.6), (428, 516, -0.8, 1.6)]
O_KOM = [(385, 548, 0.8, 2.8), (405, 562, 1.8, 3.2), (425, 562, 2.4, 3.0), (436, 572, 2.0, 2.6)]
O_LEL = [(392, 634, -0.3, 2.6), (410, 640, -0.5, 3.0), (435, 638, -0.6, 3.4)]
O_KERF = [(414, 612, 0.7, 1.8), (435, 616, 0.9, 1.8), (455, 612, 0.7, 1.6)]
GEHOORGANG = (437, 566)


def oor(werk):
    s = T.lees(werk, "v2")
    p, f = s["p"], s["f"]
    e, b = _raam(f, len(p))
    for kant in (1, -1):
        w = _oorgewicht(p, -kant)
        # de zachte schelp eerst wat strakker: dan pas snijden
        n = T.normalen(b.glad(p, 14), f)
        z = Zicht("zij", p, kant)
        q = p
        for lijn in (O_KOM, O_CYMBA, O_DRIEHOEK, O_GOOT, O_KERF, O_TEGENHELIX, O_BEEN, O_WORTEL, O_LEL):
            # links is de schelp van Tripo anders gebouwd en ontbreekt een profielportret: daar half zo sterk
            q = kerf(q, n, z, [(*_oordoel((x, y)), d * (1.0 if kant == 1 else 0.5), m) for x, y, d, m in lijn], 0.0, r=3)
        # de verplaatsing zelf gladstrijken: geen scheuren waar een lijn over een rand van de schelp springt
        k = np.nonzero(w > 0.02)[0]
        d = (q - p) * w[:, None]
        p = p + _gladveld(d, e, k, 25)
        # het oor is glad kraakbeen onder dunne huid: de ribbels die het vervormen samendrukte, gaan weg
        p = T.strijk(p, e, 0.8 * w, 12)
        # gehoorgang: een koker schuin naar binnen, achter de tragus
        c = Zicht("zij", p, kant).raak(_oordoel(GEHOORGANG), 2)
        richting = np.array([kant * 1.0, -0.35, 0.05])
        richting /= np.linalg.norm(richting)
        v = p - c
        langs = v @ richting
        af = np.linalg.norm(v - langs[:, None] * richting * [1, 1, 1], axis=1)
        gat = (np.abs(langs) < 0.7) & (n @ richting < 0.2)
        p = p + richting * (1.15 * _zacht(1 - af / 0.52) ** 0.8 * gat)[:, None]
        p = T.strijk(p, e, 0.6 * _zacht((1.6 - np.linalg.norm(p - c, axis=1)) / 0.5), 6)
        # achter het oor: de trede tussen oor en schedel uitvloeien
        u = T.beeldpunt("zij", p if kant == 1 else p * SPIEGEL)
        ring = _achteroor(p, u, kant)
        p = T.strijk(p, e, ring, 260)
        print("oor %s: gehoorgang op %s, overgang achter het oor op %d punten" % ("rechts" if kant == 1 else "links", c.round(2), (ring > 0.1).sum()))
    s["p"] = p
    T.bewaar(werk, "v3", **s)


def _gladveld(d, e, k, keer):
    """Strijkt een verplaatsingsveld glad over de mesh, alleen op de punten k."""
    nr = np.full(len(d), -1)
    nr[k] = np.arange(len(k))
    er = nr[e]
    b = T.Buren(er[(er >= 0).all(1)], len(k))
    uit = np.zeros_like(d)
    uit[k] = b.glad(d[k], keer)
    return uit


def _achteroor(p, u, kant):
    """De plooi achter het oor: huid van de schedel binnen de omtrek van het oor, en een strook erbuiten."""
    v = [_oordoel(q) for q in OOR_BUITEN[1]] + [(432, 640), (425, 560), (400, 500), (420, 450)]
    laag = np.abs(p[:, 0])
    binnen = veelhoek(u, v, 16)
    # de achterkant van de schelp en de schedel eronder; de voorkant van de schelp kijkt naar buiten en blijft staan
    z = Zicht("zij", p, kant)
    zicht = np.zeros(len(p), bool)
    i = np.round(u[:, :2]).astype(int)
    ok = (i[:, 0] > 1) & (i[:, 0] < 1022) & (i[:, 1] > 1) & (i[:, 1] < 1534)
    voorste = np.full((1536, 1024), 999.0)
    np.minimum.at(voorste, (i[ok, 1], i[ok, 0]), u[ok, 2])
    for a, c in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        voorste = np.minimum(voorste, np.roll(voorste, (a, c), (0, 1)))
    zicht[ok] = u[ok, 2] < voorste[i[ok, 1], i[ok, 0]] + 0.25
    return 0.8 * binnen * ~zicht * (p[:, 0] * kant < 0) * _zacht((laag - 5.2) / 0.6) * _zacht((8.4 - laag) / 0.6) * (z.kant == kant)


# ---------------------------------------------------------------------------------------------------------------------
# Stap 4: het oppervlak

SCHEDEL = [(812, 250), (740, 238), (690, 240), (640, 250), (600, 275), (560, 290), (505, 300), (475, 340), (455, 385), (400, 385), (330, 392), (300, 440), (290, 520), (300, 620), (280, 700), (150, 700),
           (100, 400), (150, 150), (450, 40), (760, 90)]
SLAAP = [(655, 250), (668, 300), (668, 380), (650, 400), (610, 350), (570, 305), (590, 262)]
# waar de portretten geen huid tonen
KABEL_ZIJ = [(180, 790), (262, 800), (330, 930), (400, 1060), (420, 1536), (0, 1536), (0, 900)]
DOEL_FIJN = 0.0042  # cm: rms van het fijne reliëf waar alles naartoe werkt


def _huidkaart(portretten, naam):
    """Fijn reliëf uit de helderheid van een portret, overal even sterk (rms 1), en waar het huid toont."""
    from PIL import Image
    a = np.asarray(Image.open(os.path.join(portretten, "LV01-kaal-%s.png" % naam)).convert("RGB"), np.float32) / 255
    l = np.log(a.mean(2) + 0.04)
    d = T._vouw2(l, 0.8, False) - T._vouw2(l, 4.0, False)
    sterk = np.sqrt(T._vouw2(d * d, 25, False))
    return np.clip(d / np.maximum(sterk, 0.02), -2.4, 1.8)


def _ruiskaart(kaart, vak, zaad):
    """Naadloze huid met de korrel van een stuk portret: het spectrum van dat stuk met een willekeurige fase."""
    x0, y0, x1, y1 = vak
    a = kaart[y0:y1, x0:x1]
    a = (a - a.mean()) * np.hanning(a.shape[0])[:, None] * np.hanning(a.shape[1])
    g = np.random.default_rng(zaad).normal(size=(256, 256))
    s = np.fft.ifft2(np.abs(np.fft.fft2(a, (256, 256))) * np.exp(1j * np.angle(np.fft.fft2(g)))).real
    return np.clip(s / s.std(), -2.2, 1.6)


def _lees_kaart(k, x, y, rond=False):
    h, b = k.shape
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    tx, ty = x - x0, y - y0

    def op(i, j):
        return k[i % h, j % b] if rond else k[np.clip(i, 0, h - 1), np.clip(j, 0, b - 1)]
    return (op(y0, x0) * (1 - tx) + op(y0, x0 + 1) * tx) * (1 - ty) + (op(y0 + 1, x0) * (1 - tx) + op(y0 + 1, x0 + 1) * tx) * ty


def oppervlak(werk, portretten):
    s = T.lees(werk, "v3")
    p, f = s["p"], s["f"]
    e, b = _raam(f, len(p))
    # losse stipjes en scherpe rafels: punten die ver uit hun directe buren steken
    ruw = np.linalg.norm(p - b.glad(p, 3), axis=1)
    piek = (ruw > 0.018) & (_oogvrij(p) > 0.5) & (p[:, 2] > 143.3)
    w = piek.astype(float)
    for _ in range(3):
        w = np.maximum(w, np.minimum(b.gemiddeld(w) * 2.5, 1))
    p = T.strijk(p, e, w, 14)
    print("rafels: %d punten gladgestreken" % piek.sum())
    n = T.normalen(b.glad(p, 40), f)
    zij = {k: T.beeldpunt("zij", p if k == 1 else p * SPIEGEL) for k in (1, -1)}
    # 1. schedel: bobbels waar het portret vlakke vlekken heeft
    fijn = b.glad(p, 8)
    h = band(p, n, fijn, 0.45)
    w = np.maximum(veelhoek(zij[1], SCHEDEL, 22) * (p[:, 0] <= 0), veelhoek(zij[-1], SCHEDEL, 22) * (p[:, 0] > 0))
    oren = np.maximum(_oorgewicht(p, 1), _oorgewicht(p, -1))
    for kant in (1, -1):  # ruim om het oor heen, anders ontstaat er een richel boven de schelp
        w *= 1 - veelhoek(zij[kant], np.array(OOR_BUITEN[1] + OOR_LEL[1][1:] + [(470, 560), (462, 470)], float), 60) * (kant * p[:, 0] < 0)
    print("schedel: bobbels rms %.2f mm, grootste %.2f mm, weggehaald" % (10 * h[w > 0.9].std(), 10 * np.abs(h[w > 0.9]).max()))
    # 2. slaap: de lijnen van het voorhoofd lopen uit in plaats van samengeperst door te lopen
    for kant in (1, -1):
        w = np.maximum(w, 0.8 * veelhoek(zij[kant], SLAAP, 25) * (kant * p[:, 0] < 0))
    p = p - n * (h * w)[:, None]
    # 3. fijne huid: uit de portretten waar ze huid tonen, anders dezelfde korrel zonder plaats; alleen waar het model ze mist
    kaart = {k: _huidkaart(portretten, k) for k in ("voor", "zij")}
    ruis = _ruiskaart(kaart["zij"], (480, 640, 608, 768), 3)
    fijn = b.glad(p, 14)
    al = ((p - fijn) * n).sum(1)
    rms = np.sqrt(T.Rooster(p, 0.25).glad((al * al).astype(np.float32), 0.6))
    print("fijn reliëf rms in mm: gezicht %.3f, kruin %.3f, nek %.3f, schouders %.3f" % tuple(10 * np.median(rms[k]) for k in _vlakken(p)))
    tekort = np.sqrt(np.clip(1 - (rms / DOEL_FIJN) ** 2, 0.06, 1))
    uv = T.beeldpunt("voor", p)
    wv = _zacht((-n[:, 1] - 0.45) / 0.35) * (uv[:, 1] < 900) * _zacht((925 - uv[:, 1]) / 60)
    ws, hs = np.zeros(len(p)), np.zeros(len(p))
    for kant in (1, -1):
        k = kant * p[:, 0] <= 0
        u = zij[kant][k]
        ws[k] = _zacht((-kant * n[k, 0] - 0.30) / 0.35) * (1 - veelhoek(u, KABEL_ZIJ, 40)) * _zacht((1090 - u[:, 1]) / 60)
        hs[k] = _lees_kaart(kaart["zij"], u[:, 0], u[:, 1])
    ws *= 1 - wv
    hv = _lees_kaart(kaart["voor"], uv[:, 0], uv[:, 1])
    # driezijdige projectie voor de rest: 37 beeldpunten per cm, zoals de portretten
    a = np.abs(n) ** 3
    a /= a.sum(1, keepdims=True)
    q = p * 37.0
    hr = sum(a[:, i] * _lees_kaart(ruis, q[:, j] + 0.31 * q[:, k], q[:, k] * 1.0, True) for i, j, k in ((0, 1, 2), (1, 0, 2), (2, 0, 1)))
    hr /= hr.std()
    w0 = np.clip(1 - wv - ws, 0, 1)
    laag = np.sqrt(wv ** 2 + ws ** 2 + w0 ** 2)
    huid = (wv * hv + ws * hs + w0 * hr) / np.maximum(laag, 0.5)
    vrij = _oogvrij(p) * (1 - 0.75 * oren) * _zacht((p[:, 2] - 143.05) / 0.3)
    p = p + n * (huid * DOEL_FIJN * 1.15 * tekort * vrij)[:, None]
    fijn = b.glad(p, 14)
    al = ((p - fijn) * n).sum(1)
    print("na:            gezicht %.3f, kruin %.3f, nek %.3f, schouders %.3f" % tuple(10 * al[k].std() for k in _vlakken(p)))
    s["p"] = p
    T.bewaar(werk, "v4", **s)


def _vlakken(p):
    x, y, z = p.T
    return ((z > 162) & (z < 168) & (y < -6) & (np.abs(x) > 2.5), z > 178, (y > 1) & (z > 158) & (z < 166), (z < 151) & (np.abs(x) > 7))


# ---------------------------------------------------------------------------------------------------------------------
# Stap 5: de ogen

OOG_R, VLIES, IRIS, PUPIL = T.OOG_R, T.VLIES, 0.59, 0.17
HOORN_Y = -12.17  # voorste punt van het hoornvlies, uit het profielportret (kolom 778)
LID_DIK = 0.17  # cm


def _oogmidden(kant):
    a, d = T.straal("voor", T.OGEN[kant]["pupil"])
    top = a + d * (HOORN_Y - a[1]) / d[1]
    return top + np.array([0, VLIES[1] - VLIES[0], 0])


CANTHUS = math.radians(80)  # de buitenhoek ligt in het profielportret (kolom 730) naast het midden van de bol
NEUSKANT = math.radians(48)  # verder naar de neus wijkt de rand niet meer met de bol terug: daar ligt de traanheuvel


def _spleet(kant, c):
    """De nagemeten spleet van v1 in het beeld, en dezelfde lijn als richting met afstand vanuit het midden van de bol."""
    lijn = T._rond(T.OGEN[kant]["spleet"], 40)
    oog_o = T._camera("voor")[0]
    d = np.array([T.straal("voor", q)[1] for q in lijn])
    v = T._opbol(oog_o, d, c, OOG_R + 0.02) - c
    buiten = 1 if kant == "l" else -1
    az = np.arctan2(buiten * v[:, 0], -v[:, 1])
    # buitenhoek: van voren scheert de kijklijn daar langs de bol; het profiel bepaalt hoe ver de spleet doorloopt
    top = az.max()
    az2 = az + (CANTHUS - top) * _zacht((az - math.radians(30)) / (top - math.radians(30)))
    el = np.hypot(v[:, 0], v[:, 1])
    w = np.stack([buiten * np.sin(az2) * el, -np.cos(az2) * el, v[:, 2]], 1)
    # neuskant: het vlak van de traanheuvel
    k = az < -NEUSKANT
    y = c[1] - math.cos(NEUSKANT) * (OOG_R + 0.02)
    w[k] = oog_o + d[k] * ((y - oog_o[1]) / d[k, 1])[:, None] - c
    return lijn, w


def ogen(werk):
    """Rechte oogbollen, een oogkas rond elke bol en leden met dikte. De punten in de spleet (in v1 een vlies vlak onder de bol)
    worden de binnenkant van het lid en de wand van de kas; de topologie blijft."""
    s = T.lees(werk, "v4")
    p, f = s["p"], s["f"]
    e, b = _raam(f, len(p))
    dicht, open_, bol = p.copy(), p.copy(), {}
    oog_o = T._camera("voor")[0]
    for kant, g in T.OGEN.items():
        c = _oogmidden(kant)
        bol[kant] = c
        u = T.beeldpunt("voor", p)
        lijn, randlijn = _spleet(kant, c)
        k = np.nonzero(np.linalg.norm(p - c, axis=1) < 3.4)[0]
        # wat in v1 vlak onder de oude bol lag of binnen de spleet valt
        binnen = k[T._in_veelhoek(u[k, 0], u[k, 1], lijn) & (u[k, 2] < 127)]
        buiten = np.setdiff1d(k, binnen)
        q = p[buiten]
        uq = u[buiten]
        # afstand in cm tot de spleet, in het beeld
        af = np.full(len(q), 9.0)
        bij = np.nonzero((np.abs(uq[:, 0] - lijn[:, 0].mean()) < 90) & (np.abs(uq[:, 1] - lijn[:, 1].mean()) < 60))[0]
        for deel in np.array_split(bij, max(1, len(bij) // 4000)):
            af[deel] = np.linalg.norm(uq[deel, None, :2] - lijn[None], axis=2).min(1) / KAAL["voor"]["px_per_cm"]
        onder = uq[:, 1] > np.interp(uq[:, 0], [lijn[:, 0].min(), lijn[:, 0].max()], [lijn[lijn[:, 0].argmin(), 1], lijn[lijn[:, 0].argmax(), 1]])
        # de rand van het onderlid is een smal, naar boven gekeerd vlak; het bovenlid valt er recht overheen
        hoog = 0.02 + LID_DIK * np.where(onder, _zacht(af / 0.13), _zacht(af / 0.05))
        _, ra, ua, wa, ka = T._camera("voor")
        sch = ka["px_per_cm"] * ka["afstand"]
        q0 = q.copy()
        # de eerste rij punten naast de spleet hoort op de nieuwe rand; de huid eromheen gaat vloeiend mee
        in_ = np.zeros(len(p), bool)
        in_[binnen] = True
        grens = e[in_[e[:, 0]] != in_[e[:, 1]]]
        rij = np.unique(np.where(in_[grens[:, 0]], grens[:, 1], grens[:, 0]))
        rij = rij[np.isin(rij, buiten)]
        naast = np.searchsorted(buiten, rij)  # `buiten` is gesorteerd
        nr = np.concatenate([np.linalg.norm(x[:, None] - lijn[None], axis=2).argmin(1) for x in np.array_split(uq[naast, :2], 4)])
        rijdoel = c + randlijn[nr]
        plek = [(q[naast[np.abs(nr - i) <= 3]].mean(0), c + randlijn[i]) for i in range(0, len(lijn), 10) if (np.abs(nr - i) <= 3).any()]
        plek, doel = (np.array(a) for a in zip(*plek))
        q = T.buig(q, plek, doel - plek, 0.32, 0.08)
        for sig in (0.35, 0.22, 0.12, 0.08, 0.08):
            v = q - c
            r = np.linalg.norm(v, axis=1)
            tekort = np.where(v[:, 1] < 0.35, np.maximum(OOG_R + hoog - r, 0), 0)
            q = q + 1.25 * T.Rooster(q, 0.05).glad((v / r[:, None] * tekort[:, None]).astype(np.float32), sig)
        v = q - c
        r = np.linalg.norm(v, axis=1)
        diep = (r < OOG_R + hoog) & (v[:, 1] < 0.45)
        q[diep] = c + v[diep] / r[diep, None] * (OOG_R + hoog[diep])[:, None]
        print("oog %s: midden %s (v1: %.2f %.2f), blik recht vooruit, huid verschoof hoogstens %.1f mm" % (kant, c.round(2), *g["midden"], 10 * np.linalg.norm(q - q0, axis=1).max()))
        open_[buiten] = dicht[buiten] = q
        # de spleet: per punt de richting vanuit het midden en hoe ver van de rand (0 op de rand, 1 in het midden)
        m = np.array([lijn[:, 0].mean(), lijn[:, 1].mean()])
        hoek = np.arctan2(lijn[:, 1] - m[1], lijn[:, 0] - m[0])
        orde = np.argsort(hoek)
        straal_ = np.linalg.norm(lijn - m, axis=1)
        d = u[binnen, :2] - m
        ha = np.arctan2(d[:, 1], d[:, 0])
        rr = np.interp(ha, hoek[orde], straal_[orde], period=2 * math.pi)
        ver = np.clip(1 - np.linalg.norm(d, axis=1) / rr, 0, 1)
        randpunt = m + d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None] * rr[:, None]

        def richting(xy):
            v = wa + ra * ((xy[:, 0] - ka["punt"][0]) / sch)[:, None] - ua * ((xy[:, 1] - ka["punt"][1]) / sch)[:, None]
            return v / np.linalg.norm(v, axis=1, keepdims=True)
        rand = randlijn[np.concatenate([np.linalg.norm(x[:, None] - lijn[None], axis=2).argmin(1) for x in np.array_split(randpunt, 8)])]
        randver = np.linalg.norm(rand, axis=1)
        rand = rand / randver[:, None]
        rand /= np.linalg.norm(rand, axis=1, keepdims=True)
        # langs de bol naar achteren, van de rand naar de achterpool
        t = _zacht(ver * 0.5) * 2 * 0.5 + 0.5 * ver
        pool = np.array([0, 1.0, 0])
        om = np.arccos(np.clip(rand @ pool, -1, 1))
        dir_ = (np.sin((1 - t) * om)[:, None] * rand + np.sin(t * om)[:, None] * pool) / np.sin(om)[:, None]
        open_[binnen] = c + dir_ * (randver + (OOG_R + 0.06 - randver) * _zacht(t / 0.15))[:, None]
        open_[rij] = rijdoel
        # de rand zelf kort uitstrijken; de bol blijft vrij
        w = np.zeros(len(p))
        w[rij] = 1
        w[binnen[t < 0.12]] = 1
        for _ in range(5):
            w = np.maximum(w, np.minimum(b.gemiddeld(w) * 1.6, 1) * 0.97)
        w[np.linalg.norm(open_ - c, axis=1) > 2.2] = 0
        open_ = T.strijk(open_, e, w, 14)
        open_[rij] = rijdoel  # het strijken trekt de spleet open: terug op de lijn, en alleen de buren nog kort mee
        w[rij] = 0
        open_ = T.strijk(open_, e, w, 5)
        k = np.nonzero(w > 0.004)[0]
        v = open_[k] - c
        r = np.linalg.norm(v, axis=1)
        open_[k] = c + v * (np.maximum(r, OOG_R + 0.02) / r)[:, None]
        # voor de dichte versie ligt de huid op de bol
        dicht[binnen] = T._opbol(oog_o, richting(u[binnen, :2]), c, OOG_R)
    print("oogkas: diepste punt %.1f mm achter het hoornvlies" % (10 * (max(bol[k][1] for k in bol) + OOG_R + 0.06 - HOORN_Y)))
    s["p"] = open_
    T.bewaar(werk, "v5", dicht=dicht, oog_l=bol["l"], oog_r=bol["r"], **s)


def oogtextuur(pad, n=1024):
    """Kleur van de oogbol, gezien langs de blikrichting: straal 1 in het beeld is 90 graden van de pupil."""
    g = np.random.default_rng(11)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r, a = np.hypot(x, y) * math.pi / 2, np.arctan2(y, x)
    ri = math.asin(IRIS / OOG_R)
    t = np.clip(r / ri, 0, 1.4)
    # vezels: ruis langs de hoek, langzaam verschuivend met de straal
    vezel = np.zeros((n, n))
    for k in (17, 31, 47, 71, 103, 151):
        vezel += np.sin(k * a + g.uniform(0, 6.28) + 1.7 * np.sin(5 * t + g.uniform(0, 6.28)) * g.uniform(0.4, 1)) * g.uniform(0.6, 1)
    vezel /= np.abs(vezel).max()
    tp = PUPIL / IRIS
    kraag = np.exp(-((t - tp - 0.20 - 0.03 * np.sin(9 * a + 1)) / 0.09) ** 2)
    bruin = np.stack([0.25 + 0.10 * vezel + 0.09 * kraag, 0.16 + 0.065 * vezel + 0.065 * kraag, 0.075 + 0.03 * vezel + 0.025 * kraag], -1)
    bruin *= (1 - 0.72 * _zacht((t - 0.74) / 0.24))[..., None]
    bruin *= (0.35 + 0.65 * _zacht((t - tp) / 0.10))[..., None]
    # oogwit: warm, oud, roder naar de hoeken, met fijne aders
    wit = np.stack([0.69 - 0.05 * (r - ri), 0.59 - 0.10 * (r - ri), 0.50 - 0.11 * (r - ri)], -1)
    ader = np.zeros((n, n))
    for _ in range(46):
        hoek, fase, k = g.uniform(-math.pi, math.pi), g.uniform(0, 6.28), g.uniform(5, 14)
        dw = np.angle(np.exp(1j * (a - hoek - 0.07 * np.sin(k * r + fase) - 0.03 * np.sin(2.7 * k * r)))) * np.maximum(r, 0.1)
        ader = np.maximum(ader, g.uniform(0.25, 0.8) * np.exp(-(dw / g.uniform(0.006, 0.013)) ** 2) * _zacht((r - ri - g.uniform(0.05, 0.4)) / 0.5))
    wit = wit * (1 - ader[..., None] * np.array([0.04, 0.17, 0.18]))
    rand = _zacht((t - 0.95) / 0.13)[..., None]
    kleur = bruin * (1 - rand) + wit * rand
    T._bewaar_beeld("oog", kleur, pad)


def _bolnet(straal_van, nu=128, nv=96, tot=math.pi, macht=1.3, vast=()):
    """Omwentelingsnet rond -Y; straal_van(th) geeft (breedte, y) per ring. Geeft punten, driehoeken en de ringhoek per punt."""
    th = (np.arange(1, nv) / nv) ** macht * tot
    for x in vast:
        th[np.abs(th - x).argmin()] = x
    ph = np.arange(nu) * 2 * math.pi / nu
    breed, y = straal_van(th)
    q = np.stack([np.outer(breed, np.cos(ph)), np.repeat(np.asarray(y)[:, None], nu, 1), np.outer(breed, np.sin(ph))], -1).reshape(-1, 3)
    b0, y0 = straal_van(np.array([0.0, tot]))
    q = np.concatenate([q, [[0, y0[0], 0], [0, y0[1], 0]]])
    i = np.arange((nv - 1) * nu).reshape(nv - 1, nu)
    a, b, c, d = i[:-1], np.roll(i, -1, 1)[:-1], i[1:], np.roll(i, -1, 1)[1:]
    top, onder = len(q) - 2, len(q) - 1
    f = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([b, d, c], -1).reshape(-1, 3),
                        np.stack([np.full(nu, top), np.roll(i[0], -1), i[0]], 1), np.stack([np.full(nu, onder), i[-1], np.roll(i[-1], -1)], 1)])
    m = q.mean(0)
    if (np.cross(q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]) * (q[f].mean(1) - m)).sum() < 0:
        f = f[:, ::-1]
    return q, f, np.concatenate([np.repeat(th, nu), [0, tot]]), np.concatenate([np.tile(ph, nv - 1), [0, 0]])


def oogdelen(werk, kant, c, eenheid, col, mats):
    """Oogbol met verzonken iris, hoornvlies als aparte doorzichtige laag, traanheuvel en traanrand."""
    ti, tp = math.asin(IRIS / OOG_R), math.asin(PUPIL / OOG_R)
    yi = -OOG_R * math.cos(ti)

    def binnen(th):
        breed = OOG_R * np.sin(th)
        y = -OOG_R * np.cos(th)
        iris = yi + 0.010 + 0.025 * (1 - np.clip(breed / IRIS, 0, 1))  # licht kegelvormig, 0,1 tot 0,35 mm achter de limbus
        w = _zacht((ti - th) / 0.05)
        pupil = _zacht((tp - th) / 0.02) * 0.25
        return breed, np.where(th < math.pi / 2, y * (1 - w) + (iris + pupil) * w, y)
    q, f, th, ph = _bolnet(binnen, vast=(tp, ti))
    # vezels in de iris
    d = np.where((th > tp) & (th < ti * 0.95), 0.0022 * np.sin(37 * ph + 2 * np.sin(9 * th * 5)) + 0.0015 * np.sin(61 * ph), 0)
    q[:, 1] += d
    r = np.minimum(th / (math.pi / 2), 1.0)[:, None]
    uvp = 0.5 + 0.5 * r * np.stack([np.cos(ph), np.sin(ph)], 1)
    mat = (th[f].max(1) <= tp + 1e-6).astype(np.int32)
    delen = [T.maak_mesh("LV01_oog_" + kant, q * eenheid, f, uv=uvp[f], mat=mat, collectie=col)]
    delen[0].data.materials.append(mats["oog"])
    delen[0].data.materials.append(mats["pupil"])

    def buiten(th):
        b = -VLIES[0] * np.cos(th)
        vlies = b + np.sqrt(np.maximum(VLIES[1] ** 2 - (VLIES[0] ** 2 - b * b), 0))
        bol = np.full_like(th, OOG_R + 0.004)
        k = 0.03  # vloeiende overgang van hoornvlies naar oogwit
        r = np.where(th < 1.2, 0.5 * (bol + vlies + np.sqrt((bol - vlies) ** 2 + k * k * 0.1)), bol)
        return r * np.sin(th), -r * np.cos(th)
    q, f, *_ = _bolnet(buiten, nu=96, nv=64)
    delen.append(T.maak_mesh("LV01_hoornvlies_" + kant, q * eenheid, f, collectie=col))
    delen[1].data.materials.append(mats["hoornvlies"])
    for o in delen:
        o.location = Vector(np.asarray(c) * eenheid)
    # traanheuvel: een klein rond heuveltje in de binnenhoek, met een plooi ernaast; traanrand: een dun vochtlijntje op het onderlid
    g = T.OGEN[kant]
    lijn, randlijn = _spleet(kant, np.asarray(c))
    buitenwaarts = 1 if kant == "l" else -1
    hoekpunt = np.array(g["spleet"][0], float)
    a, d = T.straal("voor", hoekpunt + [buitenwaarts * 4.0, 0.8])
    m = a + d * ((c[1] - 0.66 - a[1]) / d[1])
    q, f, th, ph = _bolnet(lambda t: (np.sin(t), -np.cos(t)), nu=48, nv=32, macht=1.0)
    ruw = 1 + 0.07 * np.sin(5 * q[:, 0] + 2) * np.sin(6 * q[:, 2] + 1)
    q = q * ruw[:, None] * (0.24, 0.07, 0.13)
    delen.append(T.maak_mesh("LV01_traanheuvel_" + kant, (q + m) * eenheid, f, collectie=col))
    delen[2].data.materials.append(mats["traanheuvel"])
    # het vochtlijntje volgt de onderrand van buitenhoek naar traanheuvel
    az = np.arctan2(buitenwaarts * randlijn[:, 0], -randlijn[:, 1])
    boven = np.interp(lijn[:, 0], *zip(*sorted(((*hoekpunt,), tuple(lijn[np.abs(lijn[:, 0] - hoekpunt[0]).argmax()])))))
    k = np.nonzero((lijn[:, 1] > boven + 0.5) & (az > -NEUSKANT) & (az < math.radians(72)))[0]
    k = k[np.argsort(az[k])][::4]
    as_ = c + randlijn[k] / np.linalg.norm(randlijn[k], axis=1, keepdims=True) * (OOG_R + 0.012)
    n = 8
    raak = np.gradient(as_, axis=0)
    raak /= np.linalg.norm(raak, axis=1, keepdims=True)
    uit_ = (as_ - c) / np.linalg.norm(as_ - c, axis=1, keepdims=True)
    zij = np.cross(raak, uit_)
    dik = 0.022 * _zacht(np.minimum(np.arange(len(as_)), np.arange(len(as_))[::-1]) / 5 + 0.05)
    h = np.arange(n) * 2 * math.pi / n
    q = (as_[:, None] + (np.cos(h)[None, :, None] * uit_[:, None] + 1.3 * np.sin(h)[None, :, None] * zij[:, None]) * dik[:, None, None]).reshape(-1, 3)
    i = np.arange(len(q)).reshape(-1, n)
    a, b, c2, d2 = i[:-1], np.roll(i, -1, 1)[:-1], i[1:], np.roll(i, -1, 1)[1:]
    q = np.concatenate([q, as_[:1], as_[-1:]])
    f = np.concatenate([np.stack([a, b, c2], -1).reshape(-1, 3), np.stack([b, d2, c2], -1).reshape(-1, 3),
                        np.stack([np.full(n, len(q) - 2), np.roll(i[0], -1), i[0]], 1), np.stack([np.full(n, len(q) - 1), i[-1], np.roll(i[-1], -1)], 1)])
    if (np.cross(q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]) * q[f].mean(1)).sum() < 0:
        f = f[:, ::-1]
    delen.append(T.maak_mesh("LV01_traanrand_" + kant, q * eenheid, f, collectie=col))
    delen[3].data.materials.append(mats["hoornvlies"])
    return delen


def _glas(naam):
    """Hoornvlies en traanvocht: helder, en doorzichtig voor schaduwstralen, zodat de iris licht krijgt."""
    m = bpy.data.materials.new(naam)
    m.use_nodes = True
    t = m.node_tree
    uit = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value, b.inputs["IOR"].default_value, b.inputs["Transmission Weight"].default_value = 0.03, 1.376, 1.0
    d, x, l = (t.nodes.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath"))
    t.links.new(l.outputs["Is Shadow Ray"], x.inputs[0])
    t.links.new(b.outputs[0], x.inputs[1])
    t.links.new(d.outputs[0], x.inputs[2])
    t.links.new(x.outputs[0], uit.inputs[0])
    return m


# ---------------------------------------------------------------------------------------------------------------------
# Leveren en panelen


def _oogmaterialen(werk, grijs=False):
    if not os.path.exists(os.path.join(werk, "tex_oog.jpg")):
        oogtextuur(os.path.join(werk, "tex_oog.jpg"))
    mats = {"oog": T._materiaal("LV01_oogbol", (1, 1, 1), 0.35, werk, "tex_oog.jpg"), "pupil": T._materiaal("LV01_pupil", (0.003,) * 3, 0.5),
            "hoornvlies": _glas("LV01_hoornvlies"), "traanheuvel": T._materiaal("LV01_traanheuvel", (0.36,) * 3 if grijs else (0.36, 0.13, 0.09), 0.25)}
    for k in ("oog", "pupil"):
        # iris en oogwit liggen onder vocht: de glans komt van het hoornvlies, niet van de bol zelf
        next(n for n in mats[k].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = 0.0
    if grijs:
        t = mats["oog"].node_tree
        b, i = (next(n for n in t.nodes if n.type == k) for k in ("BSDF_PRINCIPLED", "TEX_IMAGE"))
        g = t.nodes.new("ShaderNodeRGBToBW")
        t.links.new(i.outputs[0], g.inputs[0])
        t.links.new(g.outputs[0], b.inputs["Base Color"])
    return mats


def opbouw(werk, eenheid, col=None, grijs=False, stap="v5", paneel=False):
    s = T.lees(werk, stap)
    o = T.maak_mesh("LV01_hoofd_tripo", s["p"] * eenheid, s["f"], uv=s["uv"], mat=None if grijs else s["mat"], collectie=col)
    if grijs:
        o.data.materials.append(T._materiaal("klei", (0.36,) * 3, 0.85))
    else:
        o.data.materials.append(T._materiaal("LV01_huid", (1, 1, 1), 0.6, werk, "tex_basecolor.jpg", "tex_rm.jpg"))
        o.data.materials.append(T._materiaal("LV01_huid_hals", (1, 1, 1), 0.75, werk, "tex_hals.jpg"))
    delen = [o]
    if stap == "v5":
        mats = _oogmaterialen(werk, grijs)
        if paneel:
            # de grote zachte zon van de panelen spiegelt als een melkwit vlak in het hoornvlies: daar, en alleen daar, minder spiegeling
            next(n for n in mats["hoornvlies"].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = 0.15
        for k in "lr":
            delen += oogdelen(werk, k, s["oog_" + k], eenheid, col, mats)
    return delen


def leveren(werk, uitvoer):
    T.leeg()
    u = bpy.context.scene.unit_settings
    u.system, u.length_unit, u.scale_length = "METRIC", "METERS", 1.0
    col = bpy.data.collections.new("LV01_hoofd_tripo")
    bpy.context.scene.collection.children.link(col)
    delen = opbouw(werk, 0.01, col)
    t = delen[0].data.materials[0].node_tree
    n = t.nodes.new("ShaderNodeTexImage")
    n.image, n.label = bpy.data.images.load(os.path.abspath(os.path.join(werk, "tex_normal.jpg"))), "normal van Tripo (niet aangesloten)"
    n.image.colorspace_settings.name = "Non-Color"
    bpy.ops.file.pack_all()
    for o in delen:
        print(o.name, T.nazicht(o))
    naam = "hoofd_tripo_v2.blend"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(werk, naam)), compress=True)
    shutil.copyfile(os.path.join(werk, naam), os.path.join(uitvoer, naam))
    s = T.lees(werk, "v5")
    T.leeg()
    o = T.maak_mesh("LV01_hoofd_tripo_mh", s["dicht"] * 0.01, s["f"], uv=s["uv"])
    o.data.materials.append(bpy.data.materials.new("LV01_huid"))
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    m = o.modifiers.new("minder", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = T.MAX_DRIEHOEKEN / len(s["f"]), True
    bpy.ops.object.modifier_apply(modifier="minder")
    print(o.name, T.nazicht(o))
    naam = "hoofd_tripo_v2_mh.fbx"
    bpy.ops.export_scene.fbx(filepath=os.path.abspath(os.path.join(werk, naam)), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, path_mode="STRIP")
    shutil.copyfile(os.path.join(werk, naam), os.path.join(uitvoer, naam))
    T.leeg()
    bpy.ops.import_scene.fbx(filepath=os.path.abspath(os.path.join(werk, naam)))
    print("teruggelezen fbx:", [(o.name, T.nazicht(o)) for o in bpy.data.objects if o.type == "MESH"])


DETAIL = {"oor": ("zij", (290, 380, 490, 700)), "mond": ("voor", (420, 700, 700, 930)), "mond_zij": ("zij", (680, 640, 880, 930)), "oog": ("voor", (360, 430, 720, 560)),
          "oog_zij": ("zij", (660, 420, 860, 580)), "kaak_zij": ("zij", (420, 560, 860, 930))}


def beeld(naam, vak, schaal, uit, samples=32):
    """Uitsnede van een portretcamera op `schaal` keer de grootte van het portret, met het licht van v1."""
    from PIL import Image
    x = bpy.context.scene.render
    echt, x_ = bpy.ops.render.render, []
    del echt, x_
    o_, r, u, w, k = T._camera(naam)
    sc = bpy.context.scene
    sc.cycles.samples = samples
    x.use_persistent_data = True
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    for ri, sterk, zacht in T.LICHT:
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
    x.resolution_x, x.resolution_y, x.resolution_percentage, x.film_transparent = b, h, int(100 * schaal), True
    x.use_border = x.use_crop_to_border = True
    x.border_min_x, x.border_max_x, x.border_min_y, x.border_max_y = vak[0] / b, vak[2] / b, 1 - vak[3] / h, 1 - vak[1] / h
    x.image_settings.file_format, x.image_settings.color_mode, x.filepath = "PNG", "RGBA", os.path.abspath(uit)
    bpy.ops.render.render(write_still=True)
    a = Image.open(uit).convert("RGBA")
    onder = Image.new("RGBA", a.size, tuple(int(255 * v) for v in T.ACHTERGROND) + (255,))
    onder.alpha_composite(a)
    return onder.convert("RGB")


def _v1_grijs(bron):
    T.leeg()
    with bpy.data.libraries.load(os.path.abspath(bron)) as (van, naar):
        naar.objects = van.objects
    for o in naar.objects:
        bpy.context.scene.collection.objects.link(o)
        o.scale, o.location = (100,) * 3, o.location * 100
        if "hoofd" in o.name:
            o.data.materials.clear()
            o.data.materials.append(T._materiaal("klei", (0.36,) * 3, 0.85))
            o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
        else:
            for m, g in zip(o.data.materials, (0.40, 0.045, 0.008)):
                next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (g, g, g, 1)


def panelen(bron, werk, uitvoer, portretten):
    from PIL import Image
    r = {}
    for soort in ("v1", "grijs", "kleur"):
        if soort == "v1":
            _v1_grijs(bron)
        else:
            T.leeg()
            opbouw(werk, 1.0, grijs=soort == "grijs", paneel=True)
        T._scene()
        if soort != "v1":
            for naam, vak in T.UITSNEDE.items():
                r[soort, naam] = beeld(naam, vak, 1, os.path.join(werk, "p_%s_%s.png" % (soort, naam)))
        for d, (naam, vak) in DETAIL.items():
            r[soort, d] = beeld(naam, vak, 3, os.path.join(werk, "p_%s_%s.png" % (soort, d)))
    def leg(bestand, rij, maat):
        vel = Image.new(rij[0].mode, (maat[0] * len(rij), maat[1]))
        for i, x in enumerate(rij):
            vel.paste(x.resize(maat, Image.LANCZOS) if x.size != maat else x, (maat[0] * i, 0))
        vel.save(os.path.join(uitvoer, bestand), quality=93)
    foto = {n: Image.open(os.path.join(portretten, "LV01-kaal-%s.png" % n)).convert("RGB") for n in KAAL}
    for naam, vak in T.UITSNEDE.items():
        portret = foto[naam].crop(vak)
        leg("paneel_%s.jpg" % naam, [portret, r["grijs", naam], r["kleur", naam]], portret.size)
        leg("keuring_%s.jpg" % naam, [portret.convert("L"), r["grijs", naam].convert("L")], portret.size)
    for d, (naam, vak) in DETAIL.items():
        portret = foto[naam].crop(vak)
        maat = (portret.width * 3, portret.height * 3)
        leg("vergelijk_%s.jpg" % d, [r["v1", d], r["grijs", d], portret, r["kleur", d]], maat)


STAPPEN = ("laden", "vorm", "plooien", "oor", "oppervlak", "ogen", "leveren", "panelen")


def main(arg):
    if len(arg) < 4 or any(a not in STAPPEN for a in arg[4:]):
        sys.exit(__doc__)
    bron, werk, uitvoer, portretten = arg[:4]
    os.makedirs(werk, exist_ok=True)
    os.makedirs(uitvoer, exist_ok=True)
    extra = {"laden": lambda: laden(bron, werk), "oppervlak": lambda: oppervlak(werk, portretten), "leveren": lambda: leveren(werk, uitvoer),
             "panelen": lambda: panelen(bron, werk, uitvoer, portretten)}
    for stap in STAPPEN:
        if not arg[4:] or stap in arg[4:]:
            t = time.time()
            print("== " + stap, flush=True)
            extra.get(stap, lambda: globals()[stap](werk))()
            print("   %.0f s" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
