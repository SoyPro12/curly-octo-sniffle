"""Versie 3 van LV01_hoofd_tripo: boetseert de middelgrote vormen die de blinde jury in ronde 7 nog zag, onderdeel per onderdeel.

Vertrekt van hoofd_tripo_v2.blend en verandert daar niets aan. De omtrek blijft die van versie 2. Elk onderdeel is een stap die de
tussenstand van de vorige leest en zijn eigen bewaart.

Drie soorten gereedschap:
- `Lap`: een stuk huid tussen twee grenzen krijgt een getekende vorm. De mesh wordt vlak gelegd met een harmonische coordinaat, en elk punt
  schuift naar dezelfde plaats op een oppervlak dat uit doorsneden is opgebouwd. Zo kunnen plooien over elkaar hangen (oogleden, lippen).
- `V.trek` en `V.kerf` uit versie 2, plaatselijk, voor neus, oren en plooien.
- `relief`: haalt het reliëf uit de schaduw van het portret, met de eigen belichting van de panelen als maat.

Gebruik (Blender 5 of de bpy-module, een uur op vier kernen):
    python hoofd_tripo_v3.py <hoofd_tripo_v2.blend> <werkmap> <uitvoermap> <map met LV01-kaal-voor.png en -zij.png> [stap ...]

Rekenruimte zoals in hoofd_tripo.py: centimeter, zijn linkerkant op +x, hij kijkt naar -Y. Beeldpunten gelden in de kale portretten.
"""

import math
import os
import shutil
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoofd_tripo as T  # noqa: E402
import hoofd_tripo_v2 as V  # noqa: E402

_zacht = T._zacht
SPIEGEL = V.SPIEGEL

# ---------------------------------------------------------------------------------------------------------------------
# Gereedschap


def voorste(naam, p, tol=0.12):
    """Welke punten in een portretcamera vooraan liggen. Geeft (masker, beeldpunten, dieptekaart met nan waar niets is)."""
    u = T.beeldpunt(naam, p)
    h, b = 1536, 1024
    i = np.floor(u[:, :2]).astype(int)
    ok = (i[:, 0] >= 0) & (i[:, 0] < b) & (i[:, 1] >= 0) & (i[:, 1] < h)
    k = i[:, 1] * b + i[:, 0]
    z = np.full(h * b, 999.0)
    np.minimum.at(z, k[ok], u[ok, 2])
    z = z.reshape(h, b)
    m = np.pad(z, 1, constant_values=999.0)
    ring = [m[1 + a:h + 1 + a, 1 + c:b + 1 + c] for a in (-1, 0, 1) for c in (-1, 0, 1)]
    laag = np.min(ring, 0)
    # een beeldpunt zonder eigen punt vooraan laat de achterkant door: kijk naar de buren
    gat = (z > laag + 0.25) & (np.sum([r < laag + 0.25 for r in ring], 0) >= 3)
    z = np.where(gat, laag + 0.1, z).ravel()
    v = ok.copy()
    v[ok] = u[ok, 2] < z[k[ok]] + tol
    n = np.bincount(k[v], minlength=h * b)
    d = np.bincount(k[v], u[v, 2], h * b)
    return v, u, np.where(n > 0, d / np.maximum(n, 1), np.nan).reshape(h, b)


def _vul(a, sig=(0.8, 2, 5, 14, 40)):
    """Vult nan in een kaart op met de omgeving."""
    m = np.isfinite(a)
    a = np.where(m, a, 0.0)
    uit, klaar = a.copy(), m.copy()
    for g in sig:
        w = T._vouw2(m.astype(float), g, False)
        v = T._vouw2(a, g, False) / np.maximum(w, 1e-6)
        nu = ~klaar & (w > 0.05)
        uit[nu] = v[nu]
        klaar |= nu
    return uit


def _tab(x, tabel):
    """Vloeiende tabel: tabel is [(x, waarde), ...]."""
    t = np.array(sorted(tabel), float)
    l = V._lijn(t, 12)
    o = np.argsort(l[:, 0], kind="stable")
    return np.interp(x, l[o, 0], l[o, 1])


def _los_op(e, n, vast, waarde, keer=600, tol=1e-6, veer=None, begin=None):
    """Harmonische aanvulling op een mesh: vaste punten houden hun waarde, de rest wordt het gemiddelde van de buren (toegevoegde gradienten)."""
    waarde = np.asarray(waarde, float)
    plat = waarde.ndim == 1
    x = (waarde[:, None] if plat else waarde).copy()
    vrij = ~vast
    x[vrij] = x[vast].mean(0) if begin is None else begin[vrij]
    a, b = e[:, 0], e[:, 1]
    c = np.ones(len(e)) if veer is None else veer
    graad = np.bincount(a, c, n) + np.bincount(b, c, n)

    def lap(v):
        return np.stack([graad * v[:, i] - np.bincount(a, c * v[b, i], n) - np.bincount(b, c * v[a, i], n) for i in range(v.shape[1])], 1) * vrij[:, None]
    r = -lap(x)
    d = np.maximum(graad, 1e-9)[:, None]
    z = r / d
    q = z.copy()
    rz = (r * z).sum(0)
    r0 = np.maximum(rz, 1e-30)
    for _ in range(keer):
        lq = lap(q)
        al = rz / np.maximum((q * lq).sum(0), 1e-30)
        x += al * q
        r -= al * lq
        z = r / d
        nieuw = (r * z).sum(0)
        if (nieuw < tol ** 2 * r0).all():
            break
        q = z + nieuw / np.maximum(rz, 1e-30) * q
        rz = nieuw
    return x[:, 0] if plat else x


def _lokaal(e, k, n):
    """Randen binnen een deelverzameling k, met plaatselijke nummers."""
    nr = np.full(n, -1)
    nr[k] = np.arange(len(k))
    er = nr[e]
    return er[(er >= 0).all(1)], nr


def _groei(e, zaad, mag, keer=2000):
    """Alles wat vanuit `zaad` over de randen te bereiken is binnen `mag`."""
    in_ = zaad & mag
    ee = e[mag[e].all(1)]
    for _ in range(keer):
        a, b = in_[ee[:, 0]], in_[ee[:, 1]]
        x = a != b
        if not x.any():
            break
        in_[ee[x].ravel()] = True
        ee = ee[~(a & b)]
    return in_


def _booglengte(q, m):
    """Herverdeelt een lijn van punten op gelijke booglengte."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(0, s[-1], m)
    return np.stack([np.interp(t, s, q[:, i]) for i in range(q.shape[1])], 1)


def _op_tafel(g, s, t):
    """Bilineair uit een tafel (stations, monsters, 3)."""
    a = np.clip(s, 0, len(g) - 1.001)
    b = np.clip(t, 0, 1) * (g.shape[1] - 1.001)
    i, j = a.astype(int), b.astype(int)
    a, b = (a - i)[:, None], (b - j)[:, None]
    return (g[i, j] * (1 - b) + g[i, j + 1] * b) * (1 - a) + (g[i + 1, j] * (1 - b) + g[i + 1, j + 1] * b) * a


def op_diepte(naam, px, rij, d):
    """Punt in de ruimte bij een beeldpunt op diepte d (afstand langs de kijkas)."""
    o, r, u, w, k = T._camera(naam)
    s = k["px_per_cm"] * k["afstand"]
    px, rij, d = (np.asarray(v, float)[..., None] for v in (px, rij, d))
    return o + (w + r * (px - k["punt"][0]) / s - u * (rij - k["punt"][1]) / s) * d


def op_y(px, rij, y):
    """Punt bij een beeldpunt van het vooraanzicht op gegeven y (de kijkas loopt langs y)."""
    return op_diepte("voor", px, rij, np.asarray(y, float) - T._camera("voor")[0][1])


# ---------------------------------------------------------------------------------------------------------------------
# Stap 0: laden


def laden(bron, werk):
    V.laden(bron, werk)
    s = T.lees(werk, "v0")
    for k in "lr":
        s["oog_" + k] = np.array(bpy.data.objects["LV01_oog_" + k].location, float) * 100
    T.bewaar(werk, "w0", **s)
    os.remove(os.path.join(werk, "v0.npz"))


# ---------------------------------------------------------------------------------------------------------------------
# Stap 1: herstellen wat versie 2 fout deed

RICHEL_ZIJ = [(462, 675), (486, 700), (490, 742), (520, 760), (560, 772), (600, 800), (650, 832), (700, 852), (745, 872), (735, 896), (690, 892), (640, 878), (590, 860), (545, 830), (500, 812), (466, 790), (448, 745), (450, 700)]
SNEE_ZIJ = [(456, 632), (478, 630), (484, 660), (482, 695), (462, 695), (456, 665)]
VOUW_L = [((655, 685), (649, 688)), ((668, 705), (657, 705)), ((678, 722), (662, 722)), ((688, 740), (667, 740)), ((698, 770), (671, 770)), ((700, 800), (674, 800)), ((692, 835), (671, 838))]
VOUW_L_VAST = [(714, 770), (716, 740), (718, 700), (707, 800), (698, 832), (690, 852), (636, 700), (636, 760), (630, 800), (640, 846), (610, 780), (618, 670), (690, 655), (640, 630)]
VOUW_R = [((432, 740), (425, 740)), ((428, 765), (421, 767)), ((427, 790), (421, 790))]
VOUW_R_VAST = [(445, 685), (400, 740), (395, 780), (460, 740), (455, 790), (425, 830), (410, 690)]
RICHEL_WANG = [(618, 640), (645, 650), (690, 670), (724, 700), (730, 790), (706, 830), (686, 800), (676, 760), (664, 722), (630, 676)]
# de plooien van het portret in de gladgestreken wang: (kolom, rij, diepte in mm, halve breedte in mm)
PLOOI_L = [[(603, 610, 0.3, 2.0), (622, 642, 1.6, 2.2), (645, 685, 2.2, 2.4), (658, 715, 2.2, 2.4), (667, 745, 1.8, 2.2), (672, 780, 1.6, 2.0), (674, 815, 1.2, 1.8), (668, 842, 0.2, 1.6)],
           [(682, 650, 0.2, 2.2), (687, 690, 1.0, 2.2), (692, 725, 1.3, 2.2), (698, 760, 1.2, 2.2), (694, 800, 0.8, 2.0), (688, 830, 0.1, 2.0)]]
KNEEP = [[(480, 610), (465, 645), (447, 682), (434, 715), (426, 745), (421, 780), (424, 820)], [(601, 612), (622, 645), (649, 688), (662, 722), (667, 740), (671, 770), (674, 800), (671, 838)]]


def herstel(werk):
    s = T.lees(werk, "w0")
    p, f = s["p"], s["f"]
    e, _ = T.randen(f, len(p))
    # de ondersneden richel onder de kaakrand en de snee voor de oorlel: uitstrijken over de volle breedte van de band
    for kant in (1, -1):
        u = T.beeldpunt("zij", p if kant == 1 else p * SPIEGEL)
        helft = kant * p[:, 0] < -2.0
        w = V.veelhoek(u, RICHEL_ZIJ, 32) * helft * _zacht((-p[:, 1] + 1.0) / 1.0)
        voor = p
        p = T.strijk(p, e, w, 1400)
        print("  kaakrand: %d punten, grootste verschuiving %.1f mm" % ((w > 0.1).sum(), 10 * np.linalg.norm(p - voor, axis=1).max()))
        w = V.veelhoek(u, SNEE_ZIJ, 8) * helft
        p = T.strijk(p, e, w, 500)
    # de wangplooi aan zijn linkerkant liep 8 mm te ver naar buiten, met een messcherpe rand erboven
    p = V.trek(p, V.Zicht("voor", p), VOUW_L + V.vast(VOUW_L_VAST), 0.75, 0.05)
    p = V.trek(p, V.Zicht("voor", p), VOUW_R + V.vast(VOUW_R_VAST), 0.6, 0.05)
    u = T.beeldpunt("voor", p)
    p = T.strijk(p, e, V.veelhoek(u, RICHEL_WANG, 14) * (p[:, 1] < -3), 1200)
    for bereik in (1.4, 1.0):  # de kaakomtrek terug op de lijn van het portret
        p = V.trek(p, V.Zicht("voor", p), V._kaakparen(p) + V.vast(V.KAAK_VOOR_VAST), bereik, 0.12, w=V._oogvrij(p))
    n = T.normalen(T.Buren(e, len(p)).glad(p, 40), f)
    for lijn in PLOOI_L:
        p = V.kerf(p, n, V.Zicht("voor", p), lijn, 0.3)
    # de rafels in de neus-lipplooien
    z = V.Zicht("voor", p)
    for lijn in KNEEP:
        q = z.leg(V._lijn(lijn, 8), 2)
        for _ in range(3):
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        k = np.nonzero(((p > q.min(0) - 1) & (p < q.max(0) + 1)).all(1))[0]
        af, _ = V._naar_lijn(p[k], q)
        w = np.zeros(len(p))
        w[k] = _zacht((0.42 - af) / 0.25)
        p = T.strijk(p, e, w, 80)
    s["p"] = p
    T.bewaar(werk, "w1", **s)
    return s


# ---------------------------------------------------------------------------------------------------------------------
# Stap: de ogen

IRIS, PUPIL = 0.53, 0.165
MAAT_V2 = V.__dict__.setdefault("MAAT_V2", (V.IRIS, V.PUPIL))
# per oog, in het vooraanzicht: plooi = onderrand van de overhangende huid, lid = rand van het bovenlid, onder = binnenrand van het onderlid,
# wimper = voorrand van het onderlid, naad = verlengde van de ooghoeken over de huid
OOG = {
    "r": dict(x=(328, 505), neus=1, hoek=(381, 463),
              plooi=[(310, 536), (330, 531), (345, 526), (356, 519), (366, 510), (373, 504), (381, 500), (390, 497.5), (400, 495.5), (410, 493.5), (420, 491), (430, 488.6), (440, 486.6), (450, 486), (460, 486), (470, 486.5), (482, 486), (492, 481), (505, 474)],
              lid=[(381, 506), (386, 500.5), (392, 497), (400, 494), (410, 492), (420, 490), (430, 489.8), (440, 492), (448, 496.5), (455, 501.5), (463, 508.5)],
              onder=[(381, 506), (385, 511), (392, 516.5), (400, 519.5), (410, 521), (420, 521), (430, 519.5), (440, 516.5), (450, 513), (458, 510.5), (463, 508.5)],
              wimper=[(381, 509), (388, 520), (395, 524), (405, 527), (415, 527.5), (425, 526.5), (435, 523.5), (445, 520), (455, 515.5), (463, 511)],
              naad=[(305, 538), (330, 533), (345, 528), (356, 522), (368, 513), (381, 506), (463, 508.5), (472, 513), (482, 519), (495, 528), (510, 540)],
              boven=[(315, 495), (338, 470), (360, 458), (380, 452), (400, 452), (420, 458), (440, 470), (455, 476), (480, 474), (500, 460)],
              eind=[(315, 575), (338, 565), (370, 556), (400, 552), (430, 552), (460, 552), (480, 556), (500, 565)]),
    "l": dict(x=(562, 738), neus=-1, hoek=(596, 690),
              plooi=[(565, 482), (575, 483.5), (585, 482), (598, 479.5), (606, 477), (614, 476.2), (630, 476.6), (640, 477.2), (650, 478.5), (660, 480), (670, 482), (680, 484.5), (690, 487), (698, 491), (706, 498), (716, 505), (735, 512), (750, 516)],
              lid=[(596, 503.5), (601, 500), (606, 497), (612, 493), (620, 485.5), (630, 480.5), (640, 478.2), (650, 477.3), (660, 478.6), (670, 480.6), (680, 483.5), (686, 487), (690, 492)],
              onder=[(596, 503.5), (601, 505.5), (608, 505), (618, 505.5), (628, 508), (640, 510.3), (650, 511), (660, 510.5), (668, 508.5), (675, 504.5), (682, 499), (690, 492)],
              wimper=[(596, 506), (602, 509), (615, 511), (630, 513.5), (640, 515.3), (650, 516), (660, 515.3), (670, 513), (680, 508.5), (687, 502.5), (690, 496)],
              naad=[(560, 525), (570, 518), (580, 512), (588, 507), (596, 503.5), (690, 492), (698, 496), (707, 502.5), (718, 509), (735, 516), (752, 519)],
              boven=[(568, 462), (590, 466), (610, 464), (630, 452), (650, 446), (670, 444), (695, 446), (715, 455), (730, 462), (748, 480)],
              eind=[(568, 555), (590, 545), (620, 540), (650, 540), (680, 540), (705, 545), (730, 555), (748, 562)]),
}
OGEN_V2 = T.__dict__.setdefault("OGEN_V2", {k: dict(v) for k, v in T.OGEN.items()})


def _spleet_van(versie):
    """Zet de spleet die V._spleet en V.oogdelen lezen op die van versie 2 of 3."""
    V.IRIS, V.PUPIL = (IRIS, PUPIL) if versie == 3 else (0.59, 0.17)
    for k, g in OOG.items():
        lid, onder = g["lid"], g["onder"]
        rond = lid[::-1] + onder[1:-1] if k == "r" else lid + onder[::-1][1:-1]
        T.OGEN[k] = dict(OGEN_V2[k], spleet=[tuple(map(float, q)) for q in rond]) if versie == 3 else dict(OGEN_V2[k])


OOG_STRIJK = [([(350, 510), (373, 514), (371, 552), (346, 552)], 400), ([(470, 509), (496, 512), (496, 531), (468, 524)], 200), ([(600, 531), (696, 529), (696, 544), (600, 544)], 160),
              ([(378, 543), (478, 543), (478, 557), (378, 557)], 160), ([(570, 552), (578, 552), (578, 562), (570, 562)], 200), ([(566, 520), (578, 520), (580, 532), (566, 532)], 100)]
RAND_UIT = 0.015  # cm: binnenrand van de leden boven de bol


def _vlies(p, c):
    """Straal van oogbol met hoornvlies in de richting van p."""
    v = p - c
    af = np.linalg.norm(v, axis=-1)
    b = -V.VLIES[0] * (-v[..., 1] / np.maximum(af, 1e-9))
    h = V.VLIES[1] ** 2 - (V.VLIES[0] ** 2 - b * b)
    vl = np.where(h > 0, b + np.sqrt(np.maximum(h, 0)), 0)
    return np.where(v[..., 1] < 0, np.maximum(V.OOG_R + 0.004, vl), V.OOG_R + 0.004), af


def op_bol(px, rij, c, uit):
    """Punt van het vooraanzicht op de oogbol, `uit` cm erbuiten; naast de bol het punt van de kijklijn dat er het dichtst bij ligt."""
    y = np.linspace(c[1] - 1.75, c[1] + 0.2, 1200)
    uitk = []
    for a, b, d in np.broadcast(px, rij, uit):
        q = op_y(np.full(len(y), a), np.full(len(y), b), y)
        r, af = _vlies(q, c)
        m = af - r - d
        k = np.nonzero(m < 0)[0]
        z = q[k[0]] if len(k) else q[m.argmin()]
        # naar de neus toe wijken de leden niet verder met de bol terug: daar ligt de traanheuvel
        vlak = c[1] - math.cos(V.NEUSKANT) * V.OOG_R - d
        if abs(z[0]) < abs(c[0]) and z[1] > vlak:
            z = op_y(a, b, vlak)
        uitk.append(z)
    return np.array(uitk)


def _rand_v2(p, e, kant, c):
    """De punten die versie 2 op de lidrand zette, en alles daarachter (de zak om de bol)."""
    _spleet_van(2)
    _, randlijn = V._spleet(kant, c)
    _spleet_van(3)
    k = np.nonzero(np.linalg.norm(p - c, axis=1) < 1.6)[0]
    af = np.concatenate([np.linalg.norm(x[:, None] - (c + randlijn)[None], axis=2).min(1) for x in np.array_split(p[k], 60)])
    rand = np.zeros(len(p), bool)
    rand[k[af < 2e-3]] = True
    r = np.linalg.norm(p - c, axis=1)
    kern = (np.abs(r - V.OOG_R - 0.06) < 0.012) & (p[:, 1] > c[1])
    zak = _groei(e, kern, ~rand & (r < 1.62))
    return rand, zak


def _hermite(a, ta, b, tb, n):
    t = np.linspace(0, 1, n)[:, None]
    return (2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * ta + (3 * t ** 2 - 2 * t ** 3) * b + (t ** 3 - t ** 2) * tb


def _tafel(lijnen, m, glad=2.0):
    """Doorsneden naar een tafel op gelijke booglengte, licht gladgestreken van doorsnede naar doorsnede."""
    g = np.stack([_booglengte(q, m) for q in lijnen])
    x = np.arange(-6, 7)
    k = np.exp(-0.5 * (x / glad) ** 2)
    k /= k.sum()
    h = np.pad(g, ((6, 6), (0, 0), (0, 0)), "edge")
    return sum(w * h[6 + i:len(h) - 6 + i] for i, w in zip(x, k))


def lap(p, e, stuk, begin, eind, zijkant, s, tafel, gewicht, aanloop=0.16):
    """Schuift de punten van `stuk` naar de tafel: t loopt harmonisch van `begin` (0) naar `eind` (1). De doorsnede s ligt vast op de hele
    rand en is daarbinnen ook harmonisch, zodat oude plooien plat gaan in plaats van zich te herhalen."""
    k = np.nonzero(stuk | begin | eind | zijkant)[0]
    el, _ = _lokaal(e, k, len(p))
    s = s.copy()
    s[k] = _los_op(el, len(k), ~stuk[k], s[k], 3000)
    gewicht = np.where(zijkant, 0, gewicht)
    t = _los_op(el, len(k), (begin | eind)[k], np.where(eind[k], 1.0, 0.0), 3000)
    q = _op_tafel(tafel, s[k], t)
    w = np.where(begin[k], 0, gewicht[k] * _zacht(t / aanloop))[:, None]
    p = p.copy()
    p[k] += (q - p[k]) * w
    return p, k, t


def _oog(p, e, kant, c, g, diep):
    """Oogleden van een oog. Geeft de nieuwe punten, en de zak om de bol."""
    rand, zak = _rand_v2(p, e, kant, c)
    u = T.beeldpunt("voor", p)
    naad = np.array(g["naad"], float)
    x0, x1 = g["x"]
    h0, h1 = g["hoek"]
    # het stuk huid rond de spleet, boven en onder de lijn door de ooghoeken
    boven, eind = _tab(u[:, 0], g["boven"]), _tab(u[:, 0], g["eind"])
    raam = (u[:, 0] > x0 - 1) & (u[:, 0] < x1 + 1) & (u[:, 2] < 126.3 + 4.0 * _zacht((np.abs(u[:, 0] - (h0 if g["neus"] == 1 else h1)) - 8) / 25) * ((u[:, 0] < h0) if g["neus"] == 1 else (u[:, 0] > h1))) & (u[:, 2] > 109)
    oud = T.beeldpunt("voor", p[rand])
    # op de oude huid begint de naad in de oude ooghoeken
    lijnrij = np.interp(u[:, 0], naad[:, 0], naad[:, 1])
    for i in (oud[:, 0].argmin(), oud[:, 0].argmax()):
        lijnrij += (oud[i, 1] - np.interp(oud[i, 0], naad[:, 0], naad[:, 1])) * np.exp(-((u[:, 0] - oud[i, 0]) / 14) ** 2)
    buiten = (u[:, 0] < oud[:, 0].min() + 1.5) | (u[:, 0] > oud[:, 0].max() - 1.5)
    # de naad is een enkele rij punten net onder de lijn, zodat er niets op een hoop komt
    onder_l = u[:, 1] > lijnrij
    ks = e[(onder_l[e[:, 0]] != onder_l[e[:, 1]]) & (raam & buiten & ~zak & ~rand)[e].all(1)]
    op_naad = np.zeros(len(p), bool)
    op_naad[np.where(onder_l[ks[:, 0]], ks[:, 0], ks[:, 1])] = True
    muur = rand | op_naad
    rm = np.zeros(len(p), bool)
    orij = np.nonzero(rand)[0]
    midden = np.interp(oud[:, 0], [oud[:, 0].min(), oud[:, 0].max()], [oud[oud[:, 0].argmin(), 1], oud[oud[:, 0].argmax(), 1]])
    bur = T.Buren(e, len(p))
    stations = np.arange(x0, x1 + 0.1, 2.5)
    s = (u[:, 0] - x0) / 2.5
    rn, ro = (18, 26) if g["neus"] == -1 else (26, 18)
    w = _zacht((u[:, 0] - x0) / rn) * _zacht((x1 - u[:, 0]) / ro)
    wo = _zacht((u[:, 0] - h0 + 34) / 28) if g["neus"] == 1 else _zacht((h1 + 34 - u[:, 0]) / 28)  # opzij blijft de huid onder de plooi staan
    H, L, A, B, WI = (_tab(stations, g[n]) for n in ("plooi", "lid", "onder", "boven", "wimper"))
    E_ = _tab(stations, g["eind"])
    N = np.interp(stations, naad[:, 0], naad[:, 1])
    diepte = lambda a, b: V._lees_kaart(diep, np.asarray(a, float) - 0.5, np.asarray(b, float) - 0.5)
    lijnen_b, lijnen_o = [], []
    for i, px in enumerate(stations):
        spl = h0 < px < h1  # hier is de spleet open
        in_ = float(np.clip(min(px - h0, h1 - px) / 14, 0, 1)) if spl else 0.0
        in_ = float(_zacht(in_))
        q0 = op_diepte("voor", px, B[i], diepte(px, B[i]))
        q00 = op_diepte("voor", px, B[i] - 10, diepte(px, B[i] - 10))
        # de rand waar boven en onder samenkomen
        if spl:
            boven_r, onder_r = op_bol(px, L[i], c, RAND_UIT)[0], op_bol(px, A[i], c, RAND_UIT)[0]
        else:
            # diepte van de naad: recht van de ooghoek naar de huid aan het eind van het stuk
            hk = h0 if px < h0 else h1
            y0 = op_bol(hk, np.interp(hk, naad[:, 0], naad[:, 1]), c, RAND_UIT)[0][1]
            y1 = diepte(px, N[i]) + T._camera("voor")[0][1]
            y = y0 + (y1 - y0) * float(_zacht(abs(px - hk) / (14 if (hk == h1) == (g["neus"] == 1) else 24)))
            boven_r = onder_r = op_y(px, N[i], y)
        # hoe ver de overhangende plooi voor de bol ligt
        ver = op_bol(px, H[i], c, 0.27)[0][1]
        huid = diepte(px, H[i] - 3) + T._camera("voor")[0][1]
        yh = min(ver, huid - 0.02, 0.45 * q0[1] + 0.55 * ver) if spl else min(huid - 0.03, 0.45 * q0[1] + 0.55 * huid)
        hf, hb = op_y(px, H[i] - 4.2, yh), op_y(px, H[i], yh + 0.12)
        ha = op_y(px, H[i] - 1.0, yh + 0.03)
        lid = max(H[i] + 1, L[i]) if spl else H[i]
        plaat = L[i] - H[i] if spl else 0
        zicht = float(_zacht(plaat / 10))  # hoeveel van het lid onder de plooi uitkomt
        kr = op_y(px, H[i] - 7.0 * (1 - zicht) + 0.05 * plaat * zicht, yh + 0.20)
        l = np.concatenate([_hermite(q0, (q0 - q00) * np.linalg.norm(hf - q0) / max(np.linalg.norm(q0 - q00), 1e-6) * 0.8, hf, np.array([0, 0.02, -1.0]) * np.linalg.norm(hf - q0) * 0.9, 24),
                            [ha, hb, kr]])
        if spl:
            top = op_bol(px, H[i] - 6.0 * (1 - zicht) + 0.15 * plaat * zicht, c, 0.10)[0]
            front = op_bol(px, L[i] - 1.6, c, 0.035 + 0.075 * in_)[0]
            staart = [top, op_bol(px, L[i] - 0.45 * max(plaat, 4), c, 0.13)[0], front, boven_r]
        else:
            neuskant = abs(px - (h1 if g["neus"] == 1 else h0)) < abs(px - (h0 if g["neus"] == 1 else h1))
            if neuskant:  # onder de wenkbrauw door naar achteren, dan recht omlaag naar de binnenhoek
                ys = boven_r[1]
                l = l[:-1]
                staart = [op_y(px, H[i] + 0.15 * (N[i] - H[i]), 0.65 * ys + 0.35 * yh), op_y(px, H[i] + 0.4 * (N[i] - H[i]), ys - 0.12), op_y(px, H[i] + 0.7 * (N[i] - H[i]), ys - 0.10), boven_r]
            else:
                staart = [(kr + boven_r) / 2 + [0, 0.03, 0], boven_r]
        l = np.concatenate([l, staart])
        lijnen_b.append(l)
        # onderlid: rand met dikte, dan bol over de oogbol, dan over in de wal
        q1 = op_diepte("voor", px, E_[i], diepte(px, E_[i]))
        q2 = op_diepte("voor", px, E_[i] + 12, diepte(px, E_[i] + 12))
        if spl:
            dik = 0.03 + 0.10 * in_
            voor_ = op_bol(px, WI[i], c, dik)[0]
            half = op_bol(px, 0.45 * A[i] + 0.55 * WI[i], c, dik * 0.80)[0]
            onderw = op_bol(px, WI[i] + 9, c, dik + 0.05)[0]
            onderw = op_y(px, WI[i] + 9, in_ * onderw[1] + (1 - in_) * (onder_r[1] - 0.12))
            kop = [onder_r, half, voor_, (voor_ + onderw) / 2 + [0, -0.02 * in_, 0]]
        else:
            onderw = op_y(px, N[i] + 12, onder_r[1] - 0.12)
            kop = [onder_r, (onder_r + onderw) / 2]
        n_ = np.linalg.norm(q1 - onderw)
        rest = _hermite(onderw, np.array([0, -0.12, -1.0]) * n_ * 0.7, q1, (q2 - q1) / max(np.linalg.norm(q2 - q1), 1e-6) * n_ * 0.7, 24)
        rest[:, 1] -= g.get("wal", 0.05) * in_ * np.sin(np.linspace(0, math.pi, 24)) ** 2
        lijnen_o.append(np.concatenate([kop, rest])[::-1])
    ingr = {"b": lijnen_b, "o": lijnen_o}
    delen = {}
    onderkant = midden_rij = None
    rij_v = np.where(buiten, lijnrij, np.interp(u[:, 0], [oud[:, 0].min(), oud[:, 0].max()], [oud[oud[:, 0].argmin(), 1], oud[oud[:, 0].argmax(), 1]]))
    # zaad: buren van de rand, boven en onder; de muur en de zak houden ze uit elkaar
    grens = e[rand[e[:, 0]] != rand[e[:, 1]]]
    bu = np.unique(grens.ravel())
    bu = bu[~rand[bu] & ~zak[bu]]
    for deel, teken in (("b", -1), ("o", 1)):
        zaad = np.zeros(len(p), bool)
        k = bu[(teken * (u[bu, 1] - rij_v[bu]) > 3) & (u[bu, 0] > h0 + 15) & (u[bu, 0] < h1 - 15)]
        zaad[k] = True
        mag = raam & ~muur & ~zak & ((u[:, 1] > boven) if deel == "b" else (u[:, 1] < eind))
        stuk = _groei(e, zaad, mag)
        # eilandjes binnen het stuk (diep in een oude plooi) horen erbij
        kan = raam & ~muur & ~zak & ~stuk
        buitenaf = _groei(e, kan & ((u[:, 0] < x0) | (u[:, 0] > x1) | (np.abs(u[:, 1] - (boven if deel == "b" else eind)) < 3) | (u[:, 1] < boven - 5) | (u[:, 1] > eind + 5)), kan)
        raakt = np.zeros(len(p), bool)
        g1 = e[stuk[e[:, 0]] != stuk[e[:, 1]]]
        raakt[g1.ravel()] = True
        stuk |= _groei(e, raakt & kan & ~buitenaf, kan & ~buitenaf)
        rond = np.zeros(len(p), bool)
        g2 = e[stuk[e[:, 0]] != stuk[e[:, 1]]]
        b2 = np.unique(g2.ravel())
        b2 = b2[~stuk[b2]]
        begin, slot = np.zeros(len(p), bool), np.zeros(len(p), bool)
        slot[b2[muur[b2]]] = True
        ver = ((u[:, 1] <= boven + 0.1) if deel == "b" else (u[:, 1] >= eind - 0.1))
        begin[b2[~muur[b2] & ver[b2]]] = True
        zijkant = np.zeros(len(p), bool)
        zijkant[b2[~muur[b2] & ~ver[b2]]] = True
        delen[deel] = (stuk, begin, slot, zijkant)
        print("  oog %s %s: %d punten, begin %d, rand %d, open %d" % (kant, deel, stuk.sum(), begin.sum(), slot.sum(), (~muur[b2] & ~ver[b2]).sum()))
    beide = delen["b"][0] & delen["o"][0]
    if beide.any():
        print("  LET OP: boven en onder lopen in elkaar over: %d punten" % beide.sum())
    # de oude plooitjes gaan eerst weg: waar oud en nieuw in elkaar overlopen, zouden ze door elkaar steken
    m = np.zeros(len(p))
    for stuk, begin, slot, zijkant in delen.values():
        m[stuk] = 1
    for _ in range(8):
        m = np.maximum(m, bur.gemiddeld(m) * 0.97)
    m[rand | zak] = 0
    p = T.strijk(p, e, m, 90)
    nieuw = p.copy()
    som, tel = np.zeros_like(p), np.zeros(len(p))
    for deel, (stuk, begin, slot, zijkant) in delen.items():
        q, k, t = lap(p, e, stuk, begin, slot, zijkant, s, _tafel(ingr[deel], 160), w if deel == "b" else w * wo)
        som[k] += q[k]
        tel[k] += 1
    k = tel > 0
    nieuw[k] = som[k] / tel[k][:, None]
    # de overgang naar de oude huid uitstrijken
    m = np.zeros(len(p))
    for stuk, begin, slot, zijkant in delen.values():
        m[begin | zijkant] = 1
    for _ in range(22):
        m = np.maximum(m, bur.gemiddeld(m) * 0.985)
    m = np.minimum(m * 1.3, 1)
    dicht_bij = np.zeros(len(p), bool)
    dicht_bij[rand | zak | op_naad] = True
    for _ in range(4):
        dicht_bij[e[dicht_bij[e].any(1)].ravel()] = True
    m[dicht_bij] = 0
    nieuw = T.strijk(nieuw, e, m, 160)
    # de zak: schuift mee met de rand en ligt net buiten de bol
    zk = np.nonzero(zak | rand)[0]
    el, _ = _lokaal(e, zk, len(p))
    diepst = (p[zk, 1] > c[1] + 0.2) & zak[zk]
    dv = _los_op(el, len(zk), rand[zk] | diepst, np.where(diepst[:, None], 0, nieuw[zk] - p[zk]))
    q = p[zk] + dv
    r, af = _vlies(q, c)
    q = np.where((zak[zk])[:, None], c + (q - c) / af[:, None] * np.maximum(af, r + 0.03)[:, None], nieuw[zk])
    nieuw[zk] = q
    return nieuw, rand, zak


def ogen(werk, stap="w1"):
    s = T.lees(werk, stap)
    p, f = s["p"], s["f"]
    e, _ = T.randen(f, len(p))
    _, _, d = voorste("voor", p)
    rij, kol = np.mgrid[0:1536, 0:1024] + 0.5
    for g in OGEN_V2.values():  # in de spleet ligt geen huid
        gat = T._in_veelhoek(kol.ravel(), rij.ravel(), np.array(g["spleet"], float)).reshape(d.shape)
        d[gat & (d > 126.0)] = np.nan
    diep = T._vouw2(_vul(d), 2.5, False)
    for kant in "rl":
        p, rand, zak = _oog(p, e, kant, s["oog_" + kant], OOG[kant], diep)
        s["rand_" + kant], s["zak_" + kant] = np.nonzero(rand)[0], np.nonzero(zak)[0]
    # naden met de oude huid en een paar oude bultjes uitstrijken
    u = T.beeldpunt("voor", p)
    mond = np.zeros(len(p), bool)
    for kant in "rl":
        mond[s["rand_" + kant]] = mond[s["zak_" + kant]] = True
    for _ in range(5):
        mond[e[mond[e].any(1)].ravel()] = True
    for v, keer in OOG_STRIJK:
        w = V.veelhoek(u, v, 7) * (u[:, 2] < 129) * ~mond
        p = T.strijk(p, e, w, keer)
    s["p"] = p
    T.bewaar(werk, "w2", **s)
    return s


# ---------------------------------------------------------------------------------------------------------------------
# Stap: mond en kin

MOND_X = (426, 670)
MOND_OUD = [(420, 782), (440, 774), (460, 765), (480, 760), (500, 757), (520, 757.5), (545, 760), (565, 757), (580, 756), (600, 757), (620, 760), (632, 763), (640, 769), (647, 779), (655, 792), (664, 800), (690, 804)]
MOND_NIEUW = [(420, 797), (430, 788), (438, 780), (446, 773), (460, 764), (475, 761), (500, 758), (520, 756.8), (545, 758.2), (565, 756), (585, 754.5), (610, 756), (625, 759), (635, 763), (645, 770), (655, 778), (665, 789), (690, 800)]
MOND_BOVEN = 712.0
MOND_ONDER = [(420, 812), (440, 830), (460, 848), (485, 862), (545, 868), (605, 862), (630, 848), (650, 830), (670, 814)]
# de middenlijn van het profielportret, van neus tot kin (kolom, rij)
PROFIEL = [(843, 680), (841, 700), (840, 715), (838, 727), (835, 735), (829, 742), (823, 745.5), (829, 752.5), (834, 762), (836, 771), (834, 780), (829, 790), (824.5, 800),
           (822, 810), (822.5, 817.5), (826, 825), (830.5, 835), (832.5, 847.5), (832, 860), (829, 875), (821, 887.5)]
KERF_K = [(428, 0.0), (440, 0.5), (455, 1.1), (480, 1.1), (520, 1.0), (560, 1.0), (610, 1.1), (638, 1.2), (655, 0.8), (668, 0.2), (676, 0.0)]  # diepte van de mondspleet, tegen het midden
HOL_K = [(428, 0.0), (450, 0.15), (470, 0.45), (500, 0.8), (545, 1.0), (590, 0.8), (620, 0.45), (645, 0.15), (676, 0.0)]  # holte onder de lip

MOND_STRIJK = [([(424, 725), (440, 730), (442, 768), (438, 784), (448, 812), (424, 812)], 250), ([(656, 725), (678, 725), (678, 806), (662, 806), (658, 770)], 250),
               ([(430, 702), (680, 696), (680, 722), (430, 722)], 160)]
KIN_ONDER = [((827, 872), (830, 875)), ((817, 884), (822, 888)), ((803, 896), (809, 900)), ((790, 903), (795, 907)), ((775, 906), (775, 911)), ((757, 903), (754, 907)), ((742, 897), (740, 899))]
KIN_ONDER_VAST = [(830, 850), (826, 835), (790, 860), (740, 860), (715, 892), (780, 830)]


def stukken(p, e, u, raam, lijn, boven, eind, zaad_x, x):
    """Verdeelt de huid in `raam` langs een lijn (rij per punt) in een stuk erboven en eronder. Geeft per stuk (stuk, begin, naad, zijkant)."""
    laag = u[:, 1] > lijn
    ks = e[(laag[e[:, 0]] != laag[e[:, 1]]) & raam[e].all(1)]
    muur = np.zeros(len(p), bool)
    muur[np.where(laag[ks[:, 0]], ks[:, 0], ks[:, 1])] = True
    uit = {}
    for deel, teken in (("b", -1), ("o", 1)):
        mag = raam & ~muur & ((u[:, 1] > boven) if deel == "b" else (u[:, 1] < eind))
        zaad = mag & (np.abs(teken * (u[:, 1] - lijn) - 12) < 4) & (np.abs(u[:, 0] - zaad_x) < 40)
        stuk = _groei(e, zaad, mag)
        kan = raam & ~muur & ~stuk
        buitenaf = _groei(e, kan & ((u[:, 0] < x[0]) | (u[:, 0] > x[1]) | (u[:, 1] < boven + 3) | (u[:, 1] > eind - 3)), kan)
        g = e[stuk[e[:, 0]] != stuk[e[:, 1]]]
        raakt = np.zeros(len(p), bool)
        raakt[g.ravel()] = True
        stuk |= _groei(e, raakt & kan & ~buitenaf, kan & ~buitenaf)
        g = np.unique(e[stuk[e[:, 0]] != stuk[e[:, 1]]].ravel())
        g = g[~stuk[g]]
        ver = ((u[:, 1] <= boven + 0.1) if deel == "b" else (u[:, 1] >= eind - 0.1))
        begin, naad, zijkant = (np.zeros(len(p), bool) for _ in range(3))
        naad[g[muur[g]]] = True
        begin[g[~muur[g] & ver[g]]] = True
        zijkant[g[~muur[g] & ~ver[g]]] = True
        uit[deel] = (stuk, begin, naad, zijkant)
        print("  stuk %s: %d punten, begin %d, naad %d, zij %d" % (deel, stuk.sum(), begin.sum(), naad.sum(), zijkant.sum()))
    return uit


def leg_stukken(p, e, delen, s, tafels, w, voorglad=90, randglad=160, breed=22, aanloop=0.16):
    """Strijkt de stukken voor, legt ze op hun tafels en strijkt de overgang naar de oude huid uit."""
    bur = T.Buren(e, len(p))
    m = np.zeros(len(p))
    for d in delen.values():
        m[d[0]] = 1
    for _ in range(8):
        m = np.maximum(m, bur.gemiddeld(m) * 0.97)
    p = T.strijk(p, e, m, voorglad)
    nieuw, som, tel = p.copy(), np.zeros_like(p), np.zeros(len(p))
    for deel, (stuk, begin, naad, zijkant) in delen.items():
        q, k, _ = lap(p, e, stuk, begin, naad, zijkant, s, tafels[deel], w, aanloop)
        som[k] += q[k]
        tel[k] += 1
    k = tel > 0
    nieuw[k] = som[k] / tel[k][:, None]
    m = np.zeros(len(p))
    vrij = np.zeros(len(p), bool)
    for stuk, begin, naad, zijkant in delen.values():
        m[begin | zijkant] = 1
        vrij |= naad
    for _ in range(breed):
        m = np.maximum(m, bur.gemiddeld(m) * 0.985)
    for _ in range(4):
        vrij[e[vrij[e].any(1)].ravel()] = True
    m = np.minimum(m * 1.3, 1)
    m[vrij] = 0
    return T.strijk(nieuw, e, m, randglad)


def mond(werk):
    s = T.lees(werk, "w2")
    p, f = s["p"], s["f"]
    e, _ = T.randen(f, len(p))
    _, u, d = voorste("voor", p)
    diep = T._vouw2(_vul(d), 3.0, False)
    oy = T._camera("voor")[0][1]
    huid = lambda a, b: V._lees_kaart(diep, np.asarray(a, float) - 0.5, np.asarray(b, float) - 0.5) + oy
    x0, x1 = MOND_X
    st = np.arange(x0, x1 + 0.1, 3.0)
    q = np.array([op_diepte("zij", a, b, 125.2) for a, b in PROFIEL])
    ql = V._lijn(q, 10)
    ql = ql[np.argsort(-ql[:, 2], kind="stable")]
    ym = lambda z: np.interp(-z, -ql[:, 2], ql[:, 1])
    N, O = _tab(st, MOND_NIEUW), _tab(st, MOND_ONDER)
    # de bolling van de tandboog komt van het bestaande oppervlak, zonder de neusgoot
    glad = lambda v, sig: np.convolve(np.pad(v, 12, "edge"), np.exp(-0.5 * (np.arange(-12, 13) / sig) ** 2) / np.exp(-0.5 * (np.arange(-12, 13) / sig) ** 2).sum(), "valid")
    Yt, Yb = glad(huid(st, np.full(len(st), MOND_BOVEN)), 3), glad(huid(st, O), 3)
    top = op_y(st, np.full(len(st), MOND_BOVEN), Yt)
    bod = op_y(st, O, Yb)
    im = np.abs(st - 545).argmin()
    zt, zb, zs = top[im, 2], bod[im, 2], q[6, 2]
    koorde = lambda z: ym(zt) + (ym(zb) - ym(zt)) * (zt - z) / (zt - zb)
    zu, zo = np.linspace(zt, zs, 40), np.linspace(zs, zb, 70)
    du, do_ = ym(zu) - koorde(zu), ym(zo) - koorde(zo)
    kc, kh = _tab(st, KERF_K), _tab(st, HOL_K)
    lb, lo = [], []
    for i, px in enumerate(st):
        r1 = np.linspace(MOND_BOVEN, N[i], 40)
        r2 = N[i] + (O[i] - N[i]) * np.linspace(0, 1, 70)
        v = lambda r: (r - MOND_BOVEN) / (O[i] - MOND_BOVEN)
        # de lippen houden overal hun maat in cm, ook waar de spleet lager ligt
        zz = np.interp(r1, [MOND_BOVEN, N[i]], [0, 1])
        a = Yt[i] + (Yb[i] - Yt[i]) * v(r1) + kc[i] * np.interp(zz, np.linspace(0, 1, 40), du)
        z2 = np.linspace(0, 1, 70)
        lip = _zacht((z2 - 0.05) / 0.35)
        b = Yt[i] + (Yb[i] - Yt[i]) * v(r2) + (kc[i] * (1 - lip) + kh[i] * lip) * do_
        lb.append(op_y(np.full(40, px), r1, a))
        lo.append(op_y(np.full(70, px), r2, b)[::-1])
    lijn = _tab(u[:, 0], MOND_OUD)
    raam = (u[:, 0] > x0 - 1) & (u[:, 0] < x1 + 1) & (u[:, 1] > MOND_BOVEN - 8) & (u[:, 1] < 876) & (p[:, 1] < -9.5)
    delen = stukken(p, e, u, raam, lijn, np.full(len(p), MOND_BOVEN), _tab(u[:, 0], MOND_ONDER), 545, MOND_X)
    w = _zacht((u[:, 0] - x0) / 20) * _zacht((x1 - u[:, 0]) / 20)
    p = leg_stukken(p, e, delen, (u[:, 0] - x0) / 3.0, {"b": _tafel(lb, 120), "o": _tafel(lo, 160)}, w, aanloop=0.4)
    # wat er van de oude mondhoeken en de naad met de neus overbleef
    u = T.beeldpunt("voor", p)
    for v, keer in MOND_STRIJK:
        p = T.strijk(p, e, V.veelhoek(u, v, 8) * (p[:, 1] < -9), keer)
    # de onderste strook van de kin: voller en lager, zoals in het profielportret
    p = V.trek(p, V.Zicht("zij", p), KIN_ONDER + V.vast(KIN_ONDER_VAST), 0.7, 0.05, w=_zacht((5.0 - np.abs(p[:, 0] - 0.2)) / 2.2))
    s["p"] = p
    T.bewaar(werk, "w3", **s)
    return s


# ---------------------------------------------------------------------------------------------------------------------
# Stap: neus en neuswortel

RUG_NEUS = [([(484, 480), (512, 480), (514, 560), (520, 612), (498, 640), (488, 610), (480, 560)], 260), ([(545, 480), (578, 480), (590, 560), (584, 610), (578, 640), (558, 612), (550, 560)], 260)]
# de punt smaller, zodat de neusgaten van voren vrijkomen: van de omtrek in versie 2 naar die van het portret
PUNT_VOOR = [((495, 661), (502, 654)), ((502, 670), (509, 661)), ((514, 677), (520, 669)), ((540, 682), (540, 677)), ((562, 675), (558, 668)), ((572, 665), (567, 658)), ((579, 656), (575, 651)),
             ((603, 640), (607, 640)), ((600, 658), (601, 657)), ((495, 630), (499, 629)), ((577, 630), (574, 629))]
PUNT_VAST = [(474, 640), (478, 660), (478, 615), (540, 625), (540, 590), (505, 590), (570, 590), (540, 705), (490, 705), (590, 705), (465, 690), (615, 690)]
PUNT_GLAD = [(480, 612), (600, 612), (604, 645), (575, 668), (505, 668), (476, 645)]
# na het uitdiepen: rand van het neusgat in profiel, en een stompe, volle punt
GAT_NA = [((835, 636), (836, 635.5)), ((850, 628), (850, 631.5)), ((866, 624), (866, 630.5)), ((880, 632), (880, 638.5))]
GAT_NA_VAST = [(805, 630), (820, 646), (850, 605), (880, 605), (900, 625), (905, 640), (875, 655), (850, 656)]
PUNT_ZIJ = [((924, 612), (928, 615)), ((921, 628), (926, 629)), ((914, 641), (920, 642)), ((899, 652), (904, 656)), ((880, 656), (882, 660)), ((862, 655.5), (862, 656.5))]
PUNT_ZIJ_VAST = [(845, 657), (920, 595), (910, 580), (870, 600), (840, 640), (842, 672)]
PUNT_ROND = [((519, 664), (514, 666)), ((560, 664), (565, 665)), ((497, 655), (497, 649)), ((582, 650), (582, 645)), ((540, 677), (540, 677.5))]
PUNT_ROND_VAST = [(486, 628), (590, 625), (480, 662), (600, 657), (540, 640), (480, 640), (600, 640), (540, 700), (510, 640), (570, 640)]
GAT_ZIJ = [((825, 646), (822, 643)), ((836, 638), (836, 634)), ((850, 635.5), (850, 630.5)), ((866, 636.5), (866, 633)), ((878, 641), (879, 640))]
GAT_VAST = [(800, 630), (815, 605), (850, 600), (885, 610), (905, 640), (925, 615), (870, 657), (890, 658), (815, 654), (850, 657)]
VLEUGEL = [(795, 612, 0.2, 1.3), (800, 598, 0.7, 1.4), (812, 583, 0.9, 1.5), (833, 577, 0.8, 1.7), (848, 588, 0.8, 2.0), (860, 602, 0.6, 2.2), (870, 618, 0.2, 2.2)]
# neuswortel: twee fronsgroeven met een kussentje ertussen, en een dwarsplooi
WORTEL_GLAD = [([(484, 412), (556, 412), (566, 470), (572, 492), (556, 516), (505, 516), (482, 495), (490, 460)], 800)]
WORTEL = [[(494, 385, 0.6, 1.3), (495, 410, 1.5, 1.4), (498, 435, 2.0, 1.5), (499, 455, 2.2, 1.6), (497, 470, 2.0, 1.7), (489, 480, 1.4, 1.7), (479, 485, 0.5, 1.6), (468, 486, 0.1, 1.5)],
          [(530, 385, 0.6, 1.3), (530, 410, 1.5, 1.4), (532, 435, 2.0, 1.5), (535, 455, 2.2, 1.6), (541, 468, 2.0, 1.7), (552, 480, 1.6, 1.7), (566, 486, 0.8, 1.6), (582, 486, 0.1, 1.5)],
          [(502, 489, 0.2, 1.0), (515, 492, 1.2, 1.1), (530, 493, 1.4, 1.1), (546, 490, 1.2, 1.1), (558, 486, 0.2, 1.0)], [(506, 511, 0.1, 0.9), (528, 514, 0.6, 1.0), (550, 511, 0.1, 0.9)]]
WORTEL_EIND = [([(502, 472), (552, 472), (556, 500), (500, 500)], 40), ([(468, 470), (500, 462), (500, 500), (468, 492)], 90), ([(560, 462), (598, 466), (596, 488), (560, 498)], 90)]
KUSSEN = [(515, 390, -0.1, 3.2), (516, 415, -0.4, 3.3), (518, 440, -0.6, 3.5), (520, 458, -0.6, 3.7), (522, 470, -0.3, 3.6), (523, 480, 0.0, 3.4)]


# neusgaten, gezien van schuin onder (camera ONDER): midden, halve breedte en hoogte in cm, kanteling, en de richting naar binnen
ONDER = dict(bestand=None, punt=(512.0, 512.0), px_per_cm=60.0, afstand=125.0, kanteling=0.0, helling=38.0, doel=(0.3, -13.0, 165.8))
GATEN = [dict(midden=(448, 467), maat=(0.40, 0.56), kantel=-14, diep=1.0, naar=(0.42, 0.42, 0.80)), dict(midden=(557, 463), maat=(0.40, 0.56), kantel=16, diep=1.0, naar=(-0.42, 0.42, 0.80))]
GAT_VORM = np.array([(1.0, 0.0), (0.96, 0.05), (0.92, 0.16), (0.90, 0.35), (0.86, 0.60), (0.74, 0.84), (0.50, 0.96), (0.0, 1.0)])


def _van_onder(p):
    """Beeldpunten en diepte in een camera die onder de neus hangt en schuin omhoog kijkt."""
    a = math.radians(ONDER["helling"])
    w, r, u = np.array([0, math.cos(a), math.sin(a)]), np.array([1.0, 0, 0]), np.array([0, -math.sin(a), math.cos(a)])
    d = p - np.array(ONDER["doel"]) + w * ONDER["afstand"]
    z = d @ w
    k = ONDER["px_per_cm"] * ONDER["afstand"] / z
    return np.stack([ONDER["punt"][0] + d @ r * k, ONDER["punt"][1] - d @ u * k, z], 1)


def neusgat(p, e, g):
    """Legt de huid binnen een ovaal op de wand van een zakje: rand met dikte, steile wanden, ronde bodem."""
    u = _van_onder(p)
    d = (u[:, :2] - g["midden"]) / ONDER["px_per_cm"]
    c, s_ = math.cos(math.radians(g["kantel"])), math.sin(math.radians(g["kantel"]))
    x, y = (d[:, 0] * c + d[:, 1] * s_) / g["maat"][0], (-d[:, 0] * s_ + d[:, 1] * c) / g["maat"][1]
    rho, th = np.hypot(x, y), np.arctan2(y, x)
    mag = (rho < 1) & (p[:, 1] < -12.3) & (p[:, 2] < 167.6)
    voor = np.nonzero(mag & (rho < 0.3))[0]
    stuk = _groei(e, np.isin(np.arange(len(p)), voor[u[voor, 2] < u[voor, 2].min() + 0.15]), mag)
    g2 = np.unique(e[stuk[e[:, 0]] != stuk[e[:, 1]]].ravel())
    ring = g2[~stuk[g2]]
    # de rand als gladde lus in de ruimte (Fourier, vier golven)
    basis = lambda t: np.stack([np.ones_like(t)] + [fn(i * t) for i in range(1, 5) for fn in (np.cos, np.sin)], 1)
    rand = np.linalg.lstsq(basis(th[ring]), p[ring], rcond=None)[0]
    hart = rand[0]
    # plaats binnen de lus, los van hoe de oude huid geplooid lag
    k = np.concatenate([np.nonzero(stuk)[0], ring])
    ek, _ = _lokaal(e, k, len(p))
    n1 = int(stuk.sum())
    bol = np.zeros(len(k), bool)
    bol[n1:] = True
    r0 = np.zeros(len(k))
    kern = np.argsort(rho[k[:n1]] + 5 * np.maximum(u[k[:n1], 2] - np.median(u[k[:n1], 2]) - 0.3, 0))[:12]
    vast = bol.copy()
    vast[kern] = True
    r0[n1:] = 1
    r0 = _los_op(ek, len(k), vast, r0)
    hoek = np.stack([_los_op(ek, len(k), bol, np.where(bol, fn(th[k]), 0.0)) for fn in (np.cos, np.sin)], 1)
    hoek = np.arctan2(hoek[:, 1], hoek[:, 0])
    rang = np.empty(len(k))
    rang[np.argsort(r0)] = np.arange(len(k)) / (len(k) - 1)
    ro = np.where(bol, 1.0, np.sqrt(rang))
    a = np.array(g["naar"]) / np.linalg.norm(g["naar"])
    boog = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(GAT_VORM * [g["maat"][0], g["diep"]], axis=0), axis=1))])
    t = (1 - ro) * boog[-1]
    r, h = np.interp(t, boog, GAT_VORM[:, 0]), np.interp(t, boog, GAT_VORM[:, 1])
    nieuw = p.copy()
    nieuw[k] = hart + (basis(hoek) @ rand - hart) * r[:, None] + a * (h * g["diep"])[:, None]
    m = np.zeros(len(p))
    m[k] = 1
    m = np.maximum(m, _zacht((1.35 - rho) / 0.3) * (np.linalg.norm(p - hart, axis=1) < 0.85) * (u[:, 2] < u[ring, 2].max() + 0.1))
    print("  neusgat: %d punten, %d op de rand, bodem %.1f mm diep" % (n1, len(ring), 10 * g["diep"]))
    return nieuw, m


def neus(werk):
    s = T.lees(werk, "w3")
    p, f = s["p"], s["f"]
    e, b = V._raam(f, len(p))
    u = T.beeldpunt("voor", p)
    for v, keer in RUG_NEUS + WORTEL_GLAD:
        p = T.strijk(p, e, V.veelhoek(u, v, 9) * (p[:, 1] < -10.5) * V._oogvrij(p), keer)
    p = V.trek(p, V.Zicht("voor", p), PUNT_VOOR + V.vast(PUNT_VAST), 0.6, 0.03)
    for kant in (1, -1):
        p = V.trek(p, V.Zicht("zij", p, kant), GAT_ZIJ + V.vast(GAT_VAST), 0.5, 0.03, w=_zacht(-kant * (p[:, 0] - 0.27) / 0.5 + 0.3))
    n = T.normalen(b.glad(p, 40), f)
    for kant in (1, -1):
        p = V.kerf(p, n, V.Zicht("zij", p, kant), VLEUGEL, 0.15)
    p = T.strijk(p, e, V.veelhoek(T.beeldpunt("voor", p), PUNT_GLAD, 10) * (p[:, 1] < -13.2), 70)
    for lijn in WORTEL + [KUSSEN]:
        p = V.kerf(p, n, V.Zicht("voor", p), lijn, 0.0 if lijn is KUSSEN else 0.1)
    u = T.beeldpunt("voor", p)
    for v, keer in WORTEL_EIND:
        p = T.strijk(p, e, V.veelhoek(u, v, 8) * (p[:, 1] < -10.5) * V._oogvrij(p), keer)
    for g in GATEN:
        p, m = neusgat(p, e, g)
        p = T.strijk(p, e, m, 14)
    for kant in (1, -1):
        p = V.trek(p, V.Zicht("zij", p, kant), GAT_NA + V.vast(GAT_NA_VAST), 0.4, 0.03, w=_zacht(-kant * (p[:, 0] - 0.27) / 0.5 + 0.2))
    p = V.trek(p, V.Zicht("zij", p), PUNT_ZIJ + V.vast(PUNT_ZIJ_VAST), 0.6, 0.03, w=_zacht((1.35 - np.abs(p[:, 0] - 0.27)) / 0.8))
    p = V.trek(p, V.Zicht("voor", p), PUNT_ROND + V.vast(PUNT_ROND_VAST), 0.5, 0.03)
    s["p"] = p
    T.bewaar(werk, "w4", **s)
    return s


# ---------------------------------------------------------------------------------------------------------------------
# Stap: de oren
#
# De schelp van versie 2 blijft de grondvorm: van voren volgt ze het portret al. Een volledig nieuw getekende schelp (hoogteveld) is geprobeerd
# en weggelaten: van opzij klopte ze, van voren was de lel afgesneden en de helixrand een dun blad. Wat hier gebeurt: een rondere, vrije lel,
# een doorlopende goot binnen de helixrand, een vollere antihelix, een diepere driehoekige kuil en schelp. Beide kanten krijgen dezelfde lijnen.

OOR_LIJN = [(376, 405), (356, 410.5), (340, 418), (329, 428), (322, 440), (316, 454), (312, 470), (311, 485), (312, 500), (314.5, 515), (318, 530), (321.5, 544), (326, 558), (332, 574), (340, 590),
            (348, 604), (358, 617), (369, 629), (380, 640), (391, 651), (402, 660), (416, 668), (430, 673), (443, 670), (453, 663), (461, 653), (466, 640), (467, 624),
            (472, 600), (474, 575), (474, 545), (470, 520), (464, 500), (462, 480), (457, 456), (444, 437), (425, 422), (402, 410)]
LEL = [((380, 649), (387, 645)), ((404, 670), (412, 671)), ((428, 680), (436, 678)), ((447, 661), (457, 662)), ((453, 645), (462, 645))]
LEL_VAST = [(345, 590), (360, 612), (380, 600), (410, 600), (440, 605), (470, 600), (400, 560), (485, 640), (480, 690)]
LEL_GLAD = [([(436, 618), (462, 622), (462, 664), (440, 668), (432, 645)], 220), ([(386, 622), (436, 616), (440, 672), (425, 684), (400, 668)], 40)]
OOR_KERF = [([(325, 470, 0.2, 1.2), (329, 512, 0.9, 1.3), (339, 550, 1.3, 1.4), (353, 583, 1.4, 1.4), (371, 608, 1.0, 1.4), (386, 624, 0.1, 1.2)], 0.35),  # goot
            ([(368, 478, -0.2, 1.8), (362, 510, -0.6, 1.9), (361, 545, -0.8, 2.0), (372, 575, -0.8, 2.0), (392, 594, -0.4, 1.8)], 0.0),  # antihelix
            ([(374, 440, 0.2, 1.8), (394, 448, 1.4, 2.2), (411, 460, 1.0, 1.8)], 0.15),  # driehoekige kuil
            ([(390, 545, 0.2, 2.5), (400, 565, 1.0, 2.8), (418, 578, 1.0, 2.6), (430, 585, 0.2, 2.2)], 0.0)]  # bodem van de schelp


def oren(werk):
    s = T.lees(werk, "w4")
    p, f = s["p"], s["f"]
    e, b = V._raam(f, len(p))
    for kant in (1, -1):
        p = V.trek(p, V.Zicht("zij", p, kant), LEL + V.vast(LEL_VAST), 0.55, 0.05, w=_zacht((-kant * p[:, 0] - 6.0) / 0.6))
        for v, keer in LEL_GLAD:
            u = T.beeldpunt("zij", p if kant == 1 else p * SPIEGEL)
            p = T.strijk(p, e, V.veelhoek(u, v, 8) * (kant * p[:, 0] < -6.3), keer)
        n = T.normalen(b.glad(p, 25), f)
        for lijn, rug in OOR_KERF:
            p = V.kerf(p, n, V.Zicht("zij", p, kant), lijn, rug)
    p = ontwar(p, f, e, {k: z for k, z in ZONES.items() if "oor" in k}, 9)
    s["p"] = p
    T.bewaar(werk, "w5", **s)
    return s


# ---------------------------------------------------------------------------------------------------------------------
# Stap: reliëf uit de schaduw van de portretten
#
# Het licht van de panelen lijkt op dat van de portretten. Voor kleine hoogten h (in beeldpunten, naar de camera toe) is de verandering van de
# log-helderheid bij benadering a * dh/drij + b * (h - omgeving). Gemeten op eigen renders. Het verschil tussen portret en model, teruggerekend
# met die formule, zegt dus waar de huid nog hoger of lager moet.

OOR_BUITENOM = [(c + (c - 392) * 0.05, 540 + (r_ - 540) * 1.06 + 6) for c, r_ in OOR_LIJN]
RONDEN = [(2.4, 16.0, 0.55), (2.0, 13.0, 0.5), (1.6, 10.0, 0.45)]
NEUS_VLAK = [(488, 500), (574, 500), (584, 600), (602, 640), (560, 672), (520, 672), (478, 640), (492, 600)]  # hier maken vlekken en glans het meest valse vorm
RUIS = 0.13  # verschillen in log-helderheid hieronder zijn vlekken en korrel, geen vorm
# geen huid, of een vorm die een hoogteveld niet kan volgen
GEEN_RELIEF = {"voor": [([(100, 0), (924, 0), (924, 260), (740, 235), (520, 228), (320, 240), (100, 280)], 40), ([(368, 506), (385, 492), (410, 486), (435, 487), (458, 498), (466, 506), (455, 514), (430, 522), (405, 520), (385, 512)], 11),
                        ([(600, 502), (618, 490), (640, 479), (668, 480), (692, 494), (694, 502), (675, 508), (645, 512), (620, 508)], 11),
                        ([(485, 646), (505, 648), (516, 664), (500, 668), (484, 660)], 4), ([(572, 646), (592, 644), (598, 660), (575, 664), (564, 662)], 4),
                        ([(200, 400), (330, 400), (330, 690), (200, 690)], 4), ([(735, 400), (860, 400), (860, 690), (735, 690)], 4),
                        ([(425, 772), (470, 756), (545, 753), (620, 753), (668, 775), (668, 781), (620, 760), (545, 761), (470, 765), (425, 782)], 9)],
               "zij": [(OOR_BUITENOM, 6), ([(200, 0), (1000, 0), (850, 262), (760, 238), (650, 275), (560, 300), (400, 330), (200, 400)], 30),
                       ([(735, 460), (790, 455), (800, 520), (740, 505)], 6), ([(815, 630), (850, 624), (892, 640), (888, 656), (815, 656)], 4),
                       ([(0, 0), (300, 0), (300, 400), (240, 560), (260, 700), (300, 900), (440, 1100), (440, 1536), (0, 1536)], 20),
                       ([(700, 770), (845, 742), (845, 756), (700, 785)], 3), ([(500, 895), (640, 885), (640, 1000), (480, 1100)], 25)]}
LICHT_MAAT = {"voor": (0.34, 0.03), "zij": (0.43, 0.04)}


def _luma(im):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return np.log(a.mean(2) + 0.012)


def _grijs(werk, p, f, naam, samples=24):
    """Het model in klei door een portretcamera, 1024 x 1536."""
    T.leeg()
    u = T.beeldpunt(naam, p)
    ok = (u[:, 0] > -40) & (u[:, 0] < 1064) & (u[:, 1] > -40) & (u[:, 1] < 1576)
    ff = f[ok[f].all(1)]
    k = np.unique(ff)
    nr = np.zeros(len(p), np.int32)
    nr[k] = np.arange(len(k))
    o = T.maak_mesh("hoofd", p[k], nr[ff])
    o.data.materials.append(T._materiaal("klei", (0.36,) * 3, 0.85))
    T._scene()
    return V.beeld(naam, (0, 0, 1024, 1536), 1, os.path.join(werk, "relief.png"), samples)


def _hoogte(verschil, a, b, laag, hoog, demp):
    """Hoogte in beeldpunten uit een verschil in log-helderheid, tussen twee schalen."""
    h, w = verschil.shape
    F = np.fft.rfft2(verschil)
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    f2 = fx ** 2 + fy ** 2
    gauss = lambda s: np.exp(-2 * (math.pi * s) ** 2 * f2)
    K = a * 2j * math.pi * fy + b * (1 - gauss(6.0))
    B = gauss(laag) - gauss(hoog)
    # strepen langs de lichtrichting geven haast geen schaduw: daar niet naar raden
    demp = demp * (1 + 10 * (fx ** 2 / np.maximum(f2, 1e-12)) ** 2)
    return np.fft.irfft2(np.conj(K) * F * B / (np.abs(K) ** 2 + demp), (h, w))


# de oude voorhoofdsgroeven (te dik, afgeknipt bij de slaap) gaan eerst weg; het reliëf tekent de nieuwe
VOORHOOFD = [([(318, 300), (400, 272), (520, 258), (640, 268), (738, 295), (742, 440), (640, 425), (572, 400), (548, 378), (488, 378), (440, 425), (318, 445)], 260),
             ([(314, 370), (362, 370), (362, 440), (350, 482), (318, 488)], 500), ([(700, 370), (748, 370), (748, 482), (716, 480), (700, 440)], 500),
             ([(598, 600), (640, 640), (670, 700), (692, 770), (692, 840), (664, 846), (661, 770), (640, 715), (612, 650)], 160),
             ([(480, 590), (452, 640), (425, 700), (408, 770), (412, 840), (436, 846), (433, 770), (448, 700), (474, 640)], 160)]
GROEVEN = [[(338, 323, 0.1, 1.4), (391, 299, 0.7, 1.5), (449, 296, 0.8, 1.5), (520, 292, 0.8, 1.5), (591, 283, 1.0, 1.6), (663, 290, 0.8, 1.5), (712, 317, 0.1, 1.4)],
           [(329, 362, 0.2, 1.5), (377, 335, 1.1, 1.6), (441, 326, 1.2, 1.7), (499, 333, 1.3, 1.7), (556, 321, 1.3, 1.7), (613, 315, 1.3, 1.7), (677, 324, 1.0, 1.6), (718, 348, 0.2, 1.4)],
           [(331, 398, 0.2, 1.5), (377, 374, 1.1, 1.6), (420, 364, 1.2, 1.7), (449, 359, 1.3, 1.7), (499, 364, 1.4, 1.7), (549, 354, 1.4, 1.7), (591, 347, 1.3, 1.7), (663, 353, 1.0, 1.6), (722, 376, 0.2, 1.4)],
           [(338, 410, 0.1, 1.3), (377, 397, 0.7, 1.4), (441, 392, 0.9, 1.5), (520, 391, 0.9, 1.5), (570, 387, 0.9, 1.5), (634, 379, 0.7, 1.4), (699, 389, 0.1, 1.3)]]
PLOOIEN = [[(599, 603, 0.6, 1.6), (622, 642, 1.5, 1.8), (645, 685, 1.9, 1.9), (658, 715, 1.9, 1.9), (667, 745, 1.7, 1.8), (672, 780, 1.4, 1.8), (674, 815, 1.2, 1.8), (668, 842, 0.3, 1.6)],
           [(480, 592, 0.5, 1.6), (470, 625, 1.3, 1.8), (460, 652, 1.8, 1.9), (445, 680, 1.9, 1.9), (432, 710, 1.8, 1.9), (424, 742, 1.6, 1.8), (421, 780, 1.4, 1.8), (424, 820, 1.1, 1.8), (430, 845, 0.2, 1.6)],
           [(488, 842, 0.2, 2.0), (505, 833, 0.9, 2.2), (545, 827, 1.2, 2.4), (578, 827, 1.0, 2.2), (604, 840, 0.2, 2.0)],
           [(505, 794, 0.1, 2.8), (525, 791, 0.9, 3.0), (555, 790, 1.1, 3.0), (582, 792, 0.8, 3.0), (605, 796, 0.1, 2.8)],
           [(480, 812, 0.0, 3.0), (470, 822, 0.7, 3.2), (480, 838, 0.2, 3.0)], [(612, 812, 0.0, 3.0), (624, 822, 0.7, 3.2), (612, 838, 0.2, 3.0)],
           [(540, 684, 0.4, 1.8), (541, 705, 0.5, 2.0), (542, 730, 0.2, 2.2)]]


def _strook(lijn, b):
    """Veelhoek van `b` beeldpunten aan weerszijden van een lijn."""
    q = np.array([x[:2] for x in lijn], float)
    d = np.gradient(q, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    m = np.stack([-d[:, 1], d[:, 0]], 1)
    return [tuple(x) for x in np.concatenate([q + b * m, (q - b * m)[::-1]])]


# op de neus, de wallen en de neus-lipplooien maakte het reliëf bobbels en een tweede geul: daar blijft de getekende vorm staan
GEEN_RELIEF["voor"] += [([(490, 480), (568, 480), (585, 560), (620, 600), (625, 650), (600, 690), (480, 690), (455, 650), (462, 600), (480, 560)], 14),
                        ([(362, 515), (475, 515), (482, 545), (455, 578), (400, 582), (365, 555)], 10), ([(592, 512), (700, 508), (706, 545), (680, 575), (625, 572), (590, 545)], 10),
                        (_strook(PLOOIEN[0], 11), 8), (_strook(PLOOIEN[1], 11), 8)]
GEEN_RELIEF["zij"] += [([(800, 480), (960, 480), (960, 680), (790, 680), (770, 620), (790, 560)], 14), ([(715, 440), (800, 440), (805, 550), (770, 560), (730, 520)], 10),
                       ([(770, 590), (815, 585), (790, 650), (775, 700), (765, 800), (715, 800), (700, 700), (735, 640)], 10)]


def plooien(werk):
    s = T.lees(werk, "w5")
    p, f = s["p"], s["f"]
    e, b = V._raam(f, len(p))
    u = T.beeldpunt("voor", p)
    for v, keer in VOORHOOFD:
        p = T.strijk(p, e, V.veelhoek(u, v, 12) * (p[:, 1] < -5) * V._oogvrij(p), keer)
    n = T.normalen(b.glad(p, 40), f)
    # verticale lijntjes in het rood van de onderlip, ongelijk van lengte en diepte
    g = np.random.default_rng(4)
    z = V.Zicht("voor", p)
    for x in np.arange(468, 630, 6.5):
        x, onder = x + g.uniform(-1.5, 1.5), g.uniform(772, 782) - 10 * abs((x - 548) / 85) ** 2
        p = V.kerf(p, n, z, [(x, 763, 0.02, 0.45), (x + 0.03 * (x - 548), 768, g.uniform(0.12, 0.32), 0.5), (x + 0.07 * (x - 548), onder, 0.02, 0.45)], 0.2, r=1)
    for lijn in GROEVEN + PLOOIEN:
        p = V.kerf(p, n, V.Zicht("voor", p), lijn, 0.35 if lijn in GROEVEN else 0.1)
    s["p"] = p
    T.bewaar(werk, "w5b", **s)
    return s


def relief(werk, portretten, stap="w5b", naar="w6", ronden=RONDEN):
    from PIL import Image
    s = T.lees(werk, stap)
    p, f = s["p"], s["f"]
    e, b = V._raam(f, len(p))
    foto = {k: _luma(Image.open(os.path.join(portretten, "LV01-kaal-%s.png" % k))) for k in ("voor", "zij")}
    for nr, (laag, hoog, sterk) in enumerate(ronden):
        n0 = T.normalen(b.glad(p, 40), f)
        for naam, kant in (("voor", 1), ("zij", 1), ("zij", -1)):
            q = p if kant == 1 else p * SPIEGEL
            ff = f if kant == 1 else f[:, ::-1]
            zicht, u, d = voorste(naam, q, 0.1)
            n = n0 * ((1, 1, 1) if kant == 1 else SPIEGEL)
            _, _, _, w_, k = T._camera(naam)
            op = -n @ w_
            wv = _zacht((-n0[:, 1] - 0.42) / 0.3)
            gew = _zacht((op - 0.30) / 0.3) * zicht * (wv if naam == "voor" else 1 - wv)
            for v, breed in GEEN_RELIEF[naam]:
                gew = gew * (1 - V.veelhoek(u, v, breed))
            if naam == "voor":
                gew = gew * (1 - 0.6 * V.veelhoek(u, NEUS_VLAK, 10))
            if naam == "zij":
                gew = gew * (q[:, 0] < 0.3)
            # maskerkaart: buiten de huid telt het verschil niet mee
            i = np.clip(np.floor(u[:, :2]).astype(int), 0, (1023, 1535))
            vol = zicht & (op > 0.15)
            g = np.bincount(i[vol, 1] * 1024 + i[vol, 0], minlength=1024 * 1536).reshape(1536, 1024) > 0
            g = T._vouw2(g.astype(float), 2.0, False) > 0.85
            for v, _ in GEEN_RELIEF[naam]:
                yy, xx = np.mgrid[0:1536, 0:1024]
                g &= ~T._in_veelhoek(xx.ravel() + 0.5, yy.ravel() + 0.5, np.array(v, float)).reshape(1536, 1024)
            model = _luma(_grijs(werk, q, ff, naam))
            v = foto[naam] - model
            m = T._vouw2(g.astype(float), 25.0, False)
            v = np.where(g, v - T._vouw2(np.where(g, v, 0), 25.0, False) / np.maximum(m, 1e-3), 0)
            v = np.clip(v, -0.9, 0.6) * T._vouw2(g.astype(float), 2.0, False)
            fijn = T._vouw2(v, laag, False)
            sterkte = np.sqrt(np.maximum(T._vouw2(fijn ** 2, 3.0, False), 0))
            v = v * sterkte ** 2 / (sterkte ** 2 + RUIS ** 2)
            a, bb = LICHT_MAAT[naam]
            h = np.clip(_hoogte(v, a, bb, laag, hoog, 0.004), -7, 7) * sterk
            maat = u[:, 2] / (k["px_per_cm"] * k["afstand"])  # cm per beeldpunt
            dh = V._lees_kaart(h, u[:, 0] - 0.5, u[:, 1] - 0.5) * maat * gew
            # punten in de plooien zelf zijn niet te zien: ze gaan mee met hun buren
            zeker = gew + 1e-3
            for _ in range(8):
                gg = b.gemiddeld(zeker)
                dh = np.where(gew > 0.02, dh, b.gemiddeld(dh * zeker) / np.maximum(gg, 1e-6))
                zeker = np.where(gew > 0.02, zeker, 0.8 * gg)
            assert np.isfinite(dh).all()
            q = q - w_ * dh[:, None]
            p = q if kant == 1 else q * SPIEGEL
            fout = T._vouw2(v, laag, False) - T._vouw2(v, hoog, False)
            print("  ronde %d %s %s: verschil rms %.3f, hoogte rms %.2f mm, hoogstens %.2f mm" % (nr + 1, naam, "links" if kant == -1 else "", fout[g].std(), 10 * dh[gew > 0.5].std(), 10 * np.abs(dh).max()))
    s["p"] = p
    T.bewaar(werk, naar, **s)
    return s


# ---------------------------------------------------------------------------------------------------------------------
# Controle en herstel van het net

ZONES = {"oor rechts": ((-9.5, -5.5), (-6, 2), (164, 173.5)), "oor links": ((5, 9.5), (-6, 2), (164, 173.5)), "neus": ((-2.6, 3.0), (-17, -11.5), (164, 172)),
         "mond en kin": ((-5, 5), (-17, -9), (158, 165.4)), "oog rechts": ((-6.5, -0.8), (-15, -8.5), (167.5, 173.5)), "oog links": ((0.8, 6.5), (-15, -8.5), (167.5, 173.5))}


DOEL_HUID = 0.0048  # cm


def huid(werk, portretten):
    """Fijne huid zoals in versie 2: uit de portretten waar ze huid tonen, elders dezelfde korrel zonder plaats, alleen waar ze ontbreekt."""
    s = T.lees(werk, "w6")
    p, f = s["p"], s["f"]
    e, b = V._raam(f, len(p))
    n = T.normalen(b.glad(p, 40), f)
    kaart = {k: V._huidkaart(portretten, k) for k in ("voor", "zij")}
    ruis = V._ruiskaart(kaart["zij"], (480, 640, 608, 768), 3)
    al = ((p - b.glad(p, 14)) * n).sum(1)
    rms = np.sqrt(np.maximum(T.Rooster(p, 0.25).glad((al * al).astype(np.float32), 0.6), 0))
    tekort = np.sqrt(np.clip(1 - (rms / DOEL_HUID) ** 2, 0.06, 1))
    uv = T.beeldpunt("voor", p)
    wv = _zacht((-n[:, 1] - 0.45) / 0.35) * _zacht((925 - uv[:, 1]) / 60)
    ws, hs = np.zeros(len(p)), np.zeros(len(p))
    for kant in (1, -1):
        k = kant * p[:, 0] <= 0
        u = T.beeldpunt("zij", p[k] if kant == 1 else p[k] * SPIEGEL)
        ws[k] = _zacht((-kant * n[k, 0] - 0.30) / 0.35) * (1 - V.veelhoek(u, V.KABEL_ZIJ, 40)) * _zacht((1090 - u[:, 1]) / 60)
        hs[k] = V._lees_kaart(kaart["zij"], u[:, 0], u[:, 1])
    ws *= 1 - wv
    hv = V._lees_kaart(kaart["voor"], uv[:, 0], uv[:, 1])
    a = np.abs(n) ** 3
    a /= a.sum(1, keepdims=True)
    q = p * 37.0
    hr = sum(a[:, i] * V._lees_kaart(ruis, q[:, j] + 0.31 * q[:, k], q[:, k] * 1.0, True) for i, j, k in ((0, 1, 2), (1, 0, 2), (2, 0, 1)))
    hr /= hr.std()
    w0 = np.clip(1 - wv - ws, 0, 1)
    h = (wv * hv + ws * hs + w0 * hr) / np.maximum(np.sqrt(wv ** 2 + ws ** 2 + w0 ** 2), 0.5)
    gat = np.maximum.reduce([V.veelhoek(_van_onder(p), [(g["midden"][0] + 30 * math.cos(t), g["midden"][1] + 38 * math.sin(t)) for t in np.arange(0, 6.28, 0.5)], 6) for g in GATEN]) * (p[:, 1] < -12.3)
    oor = np.maximum(V._oorgewicht(p, 1), V._oorgewicht(p, -1))
    vrij = V._oogvrij(p) * (1 - gat) * (1 - 0.6 * oor) * _zacht((p[:, 2] - 143.05) / 0.3)
    p = p + n * (h * DOEL_HUID * 1.15 * tekort * vrij)[:, None]
    p = ontwar(p, f, e, ronden=40)
    for _ in range(3):
        p = ontnul(p, f, e)
        p = ontwar(p, f, e, ronden=30, ringen=5, keer=12)
    p = ontnul(p, f, e)
    s["p"] = p
    T.bewaar(werk, "w7", **s)
    return s


def snijdend(p, f, zone):
    """Paren driehoeken die elkaar snijden zonder een punt te delen, binnen een doos."""
    from mathutils.bvhtree import BVHTree
    m = np.all([(p[:, i] > a) & (p[:, i] < b) for i, (a, b) in enumerate(zone)], 0)
    k = np.nonzero(m[f].all(1))[0]
    ff = f[k]
    nr, plaats = np.unique(ff, return_inverse=True)
    boom = BVHTree.FromPolygons(p[nr].tolist(), plaats.reshape(-1, 3).tolist(), epsilon=0.0)
    o = np.array(boom.overlap(boom), dtype=np.int64).reshape(-1, 2)
    o = o[o[:, 0] < o[:, 1]]
    a, b = ff[o[:, 0]], ff[o[:, 1]]
    return k[o[~(a[:, :, None] == b[:, None, :]).any((1, 2))]]


def ontwar(p, f, e, zones=ZONES, ronden=12, ringen=2, keer=8):
    """Strijkt plaatselijk tot driehoeken elkaar niet meer snijden."""
    b = T.Buren(e, len(p))
    # kleine lusjes gaan open door te strijken; blijft er iets over, dan wordt de plek ruimer genomen
    for naam, zone in zones.items():
        reeks = []
        for ronde in range(ronden):
            z = snijdend(p, f, zone)
            reeks.append(len(z))
            if not len(z):
                break
            w = np.zeros(len(p))
            w[f[np.unique(z)].ravel()] = 1
            for _ in range(ringen + ronde // 2):
                w = np.maximum(w, np.minimum(b.gemiddeld(w) * 2.5, 1))
            p = T.strijk(p, e, w, keer)
        print("  snijdende paren %s: %s" % (naam, reeks))
    return p


def ontnul(p, f, e, grens=4e-9):
    """Strijkt driehoeken zonder oppervlakte (cm2) plaatselijk open."""
    reeks = []
    for ronde in range(30):
        leeg = np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1) / 2 < grens
        reeks.append(int(leeg.sum()))
        if not leeg.any():
            break
        w = np.zeros(len(p))
        w[f[leeg].ravel()] = 1
        p = T.strijk(p, e, w, 4 + 2 * ronde)
    print("  driehoeken zonder oppervlakte: %s" % reeks)
    return p


# ---------------------------------------------------------------------------------------------------------------------
# Oogdelen, bestanden en panelen


def oogkleur(werk):
    """De oogtextuur van versie 2 met de kleinere iris, en lichter: in versie 2 was de iris bijna zwart."""
    from PIL import Image
    pad = os.path.join(werk, "tex_oog.jpg")
    if os.path.exists(pad):
        os.remove(pad)
    V.IRIS, V.PUPIL = IRIS, PUPIL
    V.oogtextuur(pad)
    a = np.asarray(Image.open(pad).convert("RGB"), np.float32) / 255
    n = len(a)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    t = np.hypot(x, y) * math.pi / 2 / math.asin(IRIS / V.OOG_R)
    a = a * (1 + 0.55 * _zacht((1.0 - t) / 0.12))[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(pad, quality=95)


def oogdelen(werk, s, kant, eenheid, col, mats):
    """Oogbol, hoornvlies en traanheuvel uit versie 2 met de nieuwe maten, en een vochtlijn die op de nieuwe rand van het onderlid ligt."""
    V.IRIS, V.PUPIL = IRIS, PUPIL
    _spleet_van(3)
    c = np.asarray(s["oog_" + kant], float)
    delen = V.oogdelen(werk, kant, c, eenheid, col, mats)
    oud = delen.pop()
    bpy.data.objects.remove(oud)
    r = s["p"][s["rand_" + kant]]
    buiten = 1 if kant == "l" else -1
    v = r - c
    az = np.arctan2(buiten * v[:, 0], -v[:, 1])
    lijn = []
    for a in np.arange(-0.42, 1.0, 0.05):
        k = np.nonzero(np.abs(az - a) < 0.06)[0]
        if len(k) > 2:
            z = v[k, 2]
            laag = k[z < z.min() + 0.06]
            lijn.append(v[laag].mean(0))
    lijn = np.array(lijn)
    for _ in range(3):
        lijn[1:-1] = (lijn[:-2] + 2 * lijn[1:-1] + lijn[2:]) / 4
    lijn = V._lijn(lijn, 5) + c
    straal, af = _vlies(lijn, c)
    as_ = c + (lijn - c) / af[:, None] * (straal + 0.004)[:, None]
    raak = np.gradient(as_, axis=0)
    raak /= np.linalg.norm(raak, axis=1, keepdims=True)
    uit_ = (as_ - c) / np.linalg.norm(as_ - c, axis=1, keepdims=True)
    zij = np.cross(raak, uit_)
    m, n = len(as_), 8
    dik = 0.014 * _zacht(np.minimum(np.arange(m), np.arange(m)[::-1]) / 12 + 0.05)
    h = np.arange(n) * 2 * math.pi / n
    q = (as_[:, None] + (np.cos(h)[None, :, None] * uit_[:, None] + 1.5 * np.sin(h)[None, :, None] * zij[:, None]) * dik[:, None, None]).reshape(-1, 3)
    i = np.arange(len(q)).reshape(-1, n)
    a, b, c2, d2 = i[:-1], np.roll(i, -1, 1)[:-1], i[1:], np.roll(i, -1, 1)[1:]
    q = np.concatenate([q, as_[:1], as_[-1:]])
    f = np.concatenate([np.stack([a, b, c2], -1).reshape(-1, 3), np.stack([b, d2, c2], -1).reshape(-1, 3),
                        np.stack([np.full(n, len(q) - 2), np.roll(i[0], -1), i[0]], 1), np.stack([np.full(n, len(q) - 1), i[-1], np.roll(i[-1], -1)], 1)])
    m_ = q.mean(0)
    if (np.cross(q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]) * (q[f].mean(1) - m_)).sum() < 0:
        f = f[:, ::-1]
    delen.append(T.maak_mesh("LV01_traanrand_" + kant, q * eenheid, f, collectie=col))
    delen[-1].data.materials.append(mats["hoornvlies"])
    return delen


def opbouw(werk, eenheid, versie=3, col=None, grijs=False, paneel=False):
    s = T.lees(werk, "w7" if versie == 3 else "w0")
    o = T.maak_mesh("LV01_hoofd_tripo", s["p"] * eenheid, s["f"], uv=s["uv"], mat=None if grijs else s["mat"], collectie=col)
    if grijs:
        o.data.materials.append(T._materiaal("klei", (0.36,) * 3, 0.85))
    else:
        o.data.materials.append(T._materiaal("LV01_huid", (1, 1, 1), 0.6, werk, "tex_basecolor.jpg", "tex_rm.jpg"))
        o.data.materials.append(T._materiaal("LV01_huid_hals", (1, 1, 1), 0.75, werk, "tex_hals.jpg"))
    delen = [o]
    if versie == 2:
        oog = os.path.join(werk, "v2")
        os.makedirs(oog, exist_ok=True)
        V.IRIS, V.PUPIL = MAAT_V2
        _spleet_van(2)
        mats = V._oogmaterialen(oog, grijs)
        for k in "lr":
            delen += V.oogdelen(werk, k, s["oog_" + k], eenheid, col, mats)
    else:
        mats = V._oogmaterialen(werk, grijs)
        for k in "lr":
            delen += oogdelen(werk, s, k, eenheid, col, mats)
    if paneel:
        next(n for n in mats["hoornvlies"].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = 0.15
    return delen


def _dicht(s, e):
    """Voor de vereenvoudigde versie: de zakken om de ogen worden een vlies over de spleet, op de bol."""
    p = s["p"].copy()
    for kant in "lr":
        c = s["oog_" + kant]
        zak = np.setdiff1d(s["zak_" + kant], s["rand_" + kant])
        k = np.concatenate([zak, s["rand_" + kant]])
        ek, _ = _lokaal(e, k, len(p))
        vast = np.arange(len(k)) >= len(zak)
        q = _los_op(ek, len(k), vast, p[k])
        r, af = _vlies(q, c)
        q = c + (q - c) / af[:, None] * np.maximum(af, r + 0.005)[:, None]
        p[zak] = q[:len(zak)]
    return p


def controle(werk):
    """Cijfers van het hoofd: gesloten, geen lege driehoeken, geen snijdende huid, omtrek tegen de portretten."""
    for stap, naam in (("w0", "versie 2"), ("w7", "versie 3")):
        s = T.lees(werk, stap)
        p, f = s["p"], s["f"]
        e, n = T.randen(f, len(p))
        opp = np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1) / 2
        print("%s: %d punten, %d driehoeken, %d open randen, %d eilanden, %d driehoeken zonder oppervlakte (< 1e-9 cm2)" % (
            naam, len(p), len(f), (n == 1).sum(), len(np.unique(T.eilanden(e, len(p))[f])), (opp < 1e-9).sum()))
        print("  snijdende paren: %s" % {z: len(snijdend(p, f, d)) for z, d in ZONES.items()})
        print("  omtrek: %s" % (T.omtrekfout(p, T.ZONES_ALLES),))


def leveren(werk, uitvoer):
    T.leeg()
    u = bpy.context.scene.unit_settings
    u.system, u.length_unit, u.scale_length = "METRIC", "METERS", 1.0
    col = bpy.data.collections.new("LV01_hoofd_tripo")
    bpy.context.scene.collection.children.link(col)
    delen = opbouw(werk, 0.01, col=col)
    t = delen[0].data.materials[0].node_tree
    n = t.nodes.new("ShaderNodeTexImage")
    n.image, n.label = bpy.data.images.load(os.path.abspath(os.path.join(werk, "tex_normal.jpg"))), "normal van Tripo (niet aangesloten)"
    n.image.colorspace_settings.name = "Non-Color"
    bpy.ops.file.pack_all()
    for o in delen:
        print(o.name, T.nazicht(o))
    naam = "hoofd_tripo_v3.blend"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(werk, naam)), compress=True)
    shutil.copyfile(os.path.join(werk, naam), os.path.join(uitvoer, naam))
    s = T.lees(werk, "w7")
    e, _ = T.randen(s["f"], len(s["p"]))
    T.leeg()
    o = T.maak_mesh("LV01_hoofd_tripo_mh", _dicht(s, e) * 0.01, s["f"], uv=s["uv"])
    o.data.materials.append(bpy.data.materials.new("LV01_huid"))
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    m = o.modifiers.new("minder", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = T.MAX_DRIEHOEKEN / len(s["f"]), True
    bpy.ops.object.modifier_apply(modifier="minder")
    print(o.name, T.nazicht(o))
    naam = "hoofd_tripo_v3_mh.fbx"
    bpy.ops.export_scene.fbx(filepath=os.path.abspath(os.path.join(werk, naam)), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, path_mode="STRIP")
    shutil.copyfile(os.path.join(werk, naam), os.path.join(uitvoer, naam))
    T.leeg()
    bpy.ops.import_scene.fbx(filepath=os.path.abspath(os.path.join(werk, naam)))
    print("teruggelezen fbx:", [(o.name, T.nazicht(o)) for o in bpy.data.objects if o.type == "MESH"])


# per onderdeel de uitsneden: versie 2, versie 3, portret
ONDERDELEN = {"ogen": [("voor", (330, 420, 730, 610)), ("zij", (650, 410, 870, 590))], "lippen": [("voor", (410, 680, 700, 920)), ("zij", (680, 650, 880, 920))],
              "neus": [("voor", (440, 480, 650, 700)), ("zij", (750, 480, 950, 690))], "oren": [("zij", (290, 385, 490, 695)), ("voor", (205, 410, 335, 690)), ("voor", (735, 410, 865, 690))],
              "plooien": [("voor", (310, 260, 750, 500)), ("voor", (330, 560, 740, 880)), ("zij", (520, 240, 900, 700))], "kaak": [("zij", (420, 600, 860, 960))], "hals": [("zij", (260, 700, 720, 1060))]}


def _schuin():
    c = math.sqrt(0.5)
    b = dict(bestand=None, punt=(512.0, 497.5), px_per_cm=36.9, kanteling=0.0, afstand=125.0, doel=(0, -8.0, 170.35))
    T.KAAL["schuin_r"] = dict(b, rechts=(c, -c, 0), vooruit=(c, c, 0))
    T.KAAL["schuin_l"] = dict(b, rechts=(c, c, 0), vooruit=(-c, c, 0))


def panelen(werk, uitvoer, portretten):
    from PIL import Image
    _schuin()
    foto = {n: Image.open(os.path.join(portretten, "LV01-kaal-%s.png" % n)).convert("RGB") for n in ("voor", "zij")}
    schuin = (100, 40, 924, 1060)
    r = {}
    for soort, versie, grijs in (("v2", 2, True), ("grijs", 3, True), ("kleur", 3, False)):
        T.leeg()
        opbouw(werk, 1.0, versie, grijs=grijs, paneel=True)
        T._scene()
        if versie == 3:
            for naam, vak in list(T.UITSNEDE.items()) + [("schuin_r", schuin), ("schuin_l", schuin)]:
                r[soort, naam] = V.beeld(naam, vak, 1, os.path.join(werk, "p_%s_%s.png" % (soort, naam)))
        if grijs:
            for d, delen in ONDERDELEN.items():
                for i, (naam, vak) in enumerate(delen):
                    r[soort, d, i] = V.beeld(naam, vak, 3, os.path.join(werk, "p_%s_%s_%d.png" % (soort, d, i)), 24)

    def leg(bestand, rij):
        maat = rij[0].size
        vel = Image.new(rij[0].mode, (maat[0] * len(rij), maat[1]))
        for i, x in enumerate(rij):
            vel.paste(x.resize(maat, Image.LANCZOS) if x.size != maat else x, (maat[0] * i, 0))
        vel.save(os.path.join(uitvoer, bestand), quality=93)
    for naam, vak in T.UITSNEDE.items():
        portret = foto[naam].crop(vak)
        leg("paneel_%s.jpg" % naam, [portret, r["grijs", naam], r["kleur", naam]])
        leg("keuring_%s.jpg" % naam, [portret.convert("L"), r["grijs", naam].convert("L")])
    leg("paneel_driekwart.jpg", [r["grijs", "schuin_r"], r["kleur", "schuin_r"], r["grijs", "schuin_l"], r["kleur", "schuin_l"]])
    for d, delen in ONDERDELEN.items():
        rijen = []
        for i, (naam, vak) in enumerate(delen):
            maat = (700, round(700 * (vak[3] - vak[1]) / (vak[2] - vak[0])))
            rijen.append([x.convert("L").resize(maat, Image.LANCZOS) for x in (r["v2", d, i], r["grijs", d, i], foto[naam].crop(vak))])
        vel = Image.new("L", (2100, sum(x[0].height for x in rijen)))
        y = 0
        for rij in rijen:
            for i, x in enumerate(rij):
                vel.paste(x, (700 * i, y))
            y += rij[0].height
        vel.save(os.path.join(uitvoer, "vergelijk_%s.jpg" % d), quality=92)


STAPPEN = ("laden", "herstel", "ogen", "mond", "neus", "oren", "plooien", "relief", "huid", "oogkleur", "controle", "leveren", "panelen")


def main(arg):
    if len(arg) < 4 or any(a not in STAPPEN for a in arg[4:]):
        sys.exit(__doc__)
    bron, werk, uitvoer, portretten = arg[:4]
    os.makedirs(werk, exist_ok=True)
    os.makedirs(uitvoer, exist_ok=True)
    extra = {"laden": lambda: laden(bron, werk), "relief": lambda: relief(werk, portretten), "huid": lambda: huid(werk, portretten),
             "leveren": lambda: leveren(werk, uitvoer), "panelen": lambda: panelen(werk, uitvoer, portretten)}
    for stap in STAPPEN:
        if not arg[4:] or stap in arg[4:]:
            t = time.time()
            print("== " + stap, flush=True)
            extra.get(stap, lambda: globals()[stap](werk))()
            print("   %.0f s" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
