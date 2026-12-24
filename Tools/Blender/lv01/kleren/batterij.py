"""De batterij aan de riem van LV 01, met haar leren draagstel en slang, en de sigaret (taak 5, hoge resolutie).

Draaien, met bpy als Python-module of met `blender -b -P`:
    LV01_ENGINE=CYCLES python batterij.py -- <map met basis.blend en ref/> [alles|bouw|beelden|<beeld>,<beeld>]
Schrijft `uit/batterij.blend` (collectie LV01_K_batterij), `uit/sigaret.blend` (collectie LV01_K_sigaret) en, bij
`alles` of `beelden`, de controlebeelden in `uit/batterij/`. Herhaalbaar: alle ruis komt uit vaste zaden.

Gemeten in ref/zonder-schort (0,122 cm per pixel) en ref/met-schort:
- De kast is in vooraanzicht 12,3 cm breed over twee zijden en 12,3 cm hoog met het deksel, ze draait ongeveer 38 graden
  naar zijn rechterkant. De bovenkant zit halverwege de riem, de onderkant 10,6 cm onder de onderrand van de riem.
- Op de lampzijde (0 = links, 1 = rechts): twee korte sleufjes op 0,25 en 0,37, net onder het deksel; een sluiting met
  een klep van 0,08 tot 0,44; een riempje op 0,53 over de volle hoogte; drie sleuven van 0,63 tot 0,86, het glas verzonken.
- Zwaar geperste vorm: deksel een kwart van de hoogte, dikke ronde randen, grote hoekkappen, diepte 60% van de breedte.
- Rechts twee staande buizen met klemmen, bovenop een beugel, een klein oog en links daarvan de wartel van de slang.
- De slang wordt 1,6 cm dik gebouwd, met geribbeld rubber en klemmen op z = 1,20 en z = 1,30.

De kast staat in een eigen kader: x naar rechts als je naar de lampjes kijkt, y het lichaam in, z omhoog, in meter.
Punten op de kast gaan via `S(s, t, o)`: s langs de omtrek (0 = midden vooraan), t langs de hoogte (0 = midden, voorbij
de rand loopt t door over de boven- of onderkant), o de afstand tot het oppervlak. Alles op de kast gaat daarna door
`vervorm`, zodat een deuk door het deksel, het riempje en de plaat heen loopt.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))

MM = 0.001
COLLECTIE = "LV01_K_batterij"
COLLECTIE_SIGARET = "LV01_K_sigaret"
BOTTEN_SLANG = "pelvis,spine_01,spine_02,spine_03,clavicle_r"

# --- plaats en maat van de kast -------------------------------------------------------------------------------------
MIDDEN = np.array([-0.125, -0.089, 1.0324])  # midden van LV01_batterij in de blockout
DRAAI = math.radians(-38)
HX, HY, HZ = 0.0525, 0.0296, 0.0530  # halve maten van de kern; deksel, bodem en wulsten komen er buiten op
RUG = -0.0181  # voorkant van de rugplaat: ligt net voor de riem en blijft daar, de kast groeit naar buiten
KY, KZ = RUG - 0.0028 - HY, -0.0010  # midden van de kast; de blockout stak 4 cm in de broek, deze hangt ervoor
R, r = 0.0145, 0.0105  # straal van de staande hoeken en van de boven- en onderrand
ROL = math.radians(3.2)  # ze hangt scheef aan de riem
A, B = HX - R, HY - R
BOOG = R * math.pi / 2
OMTREK = 4 * A + 4 * B + 4 * BOOG
RECHT = HZ - r  # tot hier is de wand recht
KANT = RECHT + r * math.pi / 2  # vanaf hier loopt t over het vlakke dak
S_RECHTS = A + BOOG + B  # midden van de rechterzijkant
T_DEKSEL, T_BAK = 0.0265, -0.0355  # onderrand van het deksel (een kwart van de hoogte), bovenrand van de onderbak
O_DEKSEL, O_BAK = 0.0023, 0.0017  # hoe ver deksel en onderbak buiten de kern steken
WULST = 0.0080  # hoogte van de ronde rand langs deksel en onderbak
W_DEKSEL, W_BAK = 0.0023, 0.0021  # hoe ver die rand nog eens uitsteekt
SLEUVEN = [  # sleuven in de wand met een verzonken lampje: naam, s, t, breedte, hoogte, scheefstand
    ("streep_1", 0.0236, 0.0092, 0.0212, 0.0044, 0.030), ("streep_2", 0.0230, -0.0060, 0.0216, 0.0046, 0.008),
    ("streep_3", 0.0222, -0.0212, 0.0208, 0.0043, 0.050),
    ("klein_1", -0.0262, 0.0188, 0.0064, 0.0029, 0.030), ("klein_2", -0.0166, 0.0180, 0.0060, 0.0028, -0.040),
]
SLEUF_DIEP = 0.0030


# --- rekenhulp ------------------------------------------------------------------------------------------------------

def glad(x, a, b):
    k = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def _hash(i, j, k, zaad):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + zaad * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 13)) & 0xFFFFFF) / 0x7FFFFF - 1.0


def ruis(p, schaal, zaad=0):
    """Gladde ruis van -1 tot 1; `schaal` is de grootte van een vlek in meter."""
    q = np.atleast_2d(np.asarray(p, float)) / schaal + 1000.0
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    uit = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = np.where(dx, f[:, 0], 1 - f[:, 0]) * np.where(dy, f[:, 1], 1 - f[:, 1]) * np.where(dz, f[:, 2], 1 - f[:, 2])
                uit = uit + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, zaad)
    return uit


def ruis1(x, schaal, zaad=0):
    x = np.asarray(x, float)
    return ruis(np.stack([x.ravel(), np.full(x.size, 0.37), np.full(x.size, 0.71)], 1), schaal, zaad).reshape(x.shape)


def norm(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# --- het oppervlak van de kast --------------------------------------------------------------------------------------

def _omtrek(s):
    s = np.mod(np.asarray(s, float) + OMTREK / 2, OMTREK) - OMTREK / 2
    teken = np.where(s < 0, -1.0, 1.0)
    a = np.abs(s)
    cx, cy = np.array(np.minimum(a, A)), np.full(a.shape, -B)
    hoek = np.zeros(a.shape)  # 0 = naar voren, 90 = opzij, 180 = naar achter
    e1, e2, e3, e4 = A, A + BOOG, A + BOOG + 2 * B, A + 2 * BOOG + 2 * B
    m = (a > e1) & (a <= e2)
    hoek[m] = (a[m] - e1) / R
    m = (a > e2) & (a <= e3)
    hoek[m] = math.pi / 2
    cy[m] = -B + a[m] - e2
    m = (a > e3) & (a <= e4)
    hoek[m] = math.pi / 2 + (a[m] - e3) / R
    cy[m] = B
    m = a > e4
    hoek[m] = math.pi
    cy[m] = B
    cx[m] = A - (a[m] - e4)
    return np.stack([cx * teken, cy], -1), np.stack([np.sin(hoek) * teken, -np.cos(hoek)], -1)


def S(s, t, o=0.0):
    """Punt op `o` van het oppervlak van de kast, in het kader van de kast, voor de vervorming."""
    s, t, o = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float), np.asarray(o, float))
    c, n = _omtrek(s)
    teken = np.where(t < 0, -1.0, 1.0)
    a = np.abs(t)
    fi = np.clip((a - RECHT) / r, 0, math.pi / 2)
    dak = np.maximum(a - KANT, 0)
    q = R - r + (r + o) * np.cos(fi) - dak
    z = np.where(a < RECHT, t, teken * (RECHT + (r + o) * np.sin(fi)))
    xy = c + n * q[..., None]
    return np.stack([xy[..., 0], xy[..., 1] + KY, z + KZ], -1)


def N(s, t):
    return norm(S(s, t, 1e-3) - S(s, t, 0.0))


DEUKEN = [  # plek, richting, straal, diepte
    ((0.036, -0.058, 0.055), (-0.1, 0.55, -0.8), 0.018, 0.0052),
    ((-0.053, -0.056, 0.050), (0.6, 0.5, -0.5), 0.019, 0.0042),
    ((-0.024, -0.058, -0.030), (0, 1, 0), 0.021, 0.0026),
    ((0.045, -0.058, -0.026), (-0.2, 1, 0), 0.016, 0.0022),
    ((0.054, -0.056, -0.055), (-0.6, 0.6, 0.6), 0.021, 0.0048),
    ((-0.054, -0.040, 0.006), (1, 0.1, 0), 0.020, 0.0020),
    ((0.054, -0.030, 0.045), (-1, 0, -0.4), 0.016, 0.0024),
    ((-0.010, -0.030, 0.056), (0, 0, -1), 0.028, 0.0016),
    ((-0.045, -0.050, -0.056), (0.3, 0.2, 1), 0.017, 0.0026),
    ((0.012, -0.057, 0.043), (0, 1, 0), 0.010, 0.0014),
    ((-0.036, -0.058, 0.029), (0.1, 0.9, 0.5), 0.011, 0.0022),  # de zoom van het deksel is hier ingeslagen
    ((0.030, -0.057, -0.038), (0, 0.9, -0.5), 0.011, 0.0020),
]
KRASSEN = [  # deuk langs een lijn: van, naar, richting, straal, diepte
    ((0.012, -0.057, -0.047), (0.040, -0.057, -0.036), (0, 1, 0), 0.0036, 0.0012),
    ((-0.048, -0.058, 0.047), (-0.018, -0.058, 0.036), (0, 1, 0), 0.0034, 0.0011),
    ((-0.040, -0.058, -0.0345), (-0.016, -0.058, -0.0255), (0, 1, 0), 0.0026, 0.0010),
    ((0.030, -0.058, 0.032), (0.020, -0.058, 0.047), (0, 1, 0), 0.0028, 0.0011),
    ((-0.030, -0.052, 0.055), (-0.008, -0.030, 0.056), (0, 0, -1), 0.0030, 0.0009),
    ((0.004, -0.045, 0.056), (0.040, -0.026, 0.056), (0, 0, -1), 0.0028, 0.0008),
    ((-0.030, -0.057, -0.043), (-0.020, -0.057, -0.054), (0, 1, 0.3), 0.0030, 0.0012),
]


KNIKKEN = [  # plek, richting, straal, diepte, dwars op de vouw
    ((-0.030, -0.058, -0.012), (0, 1, 0), 0.016, 0.0018, (0.8, 0, 0.6)),
    ((0.022, -0.055, 0.050), (0, 0.7, -0.7), 0.015, 0.0024, (0.7, 0, 0.7)),
    ((-0.012, -0.058, -0.048), (0, 1, 0.2), 0.014, 0.0020, (0.5, 0, -0.85)),
    ((0.050, -0.052, -0.012), (-0.7, 0.7, 0), 0.015, 0.0022, (0, 0.2, 1)),
    ((-0.052, -0.050, -0.040), (0.7, 0.7, 0), 0.015, 0.0026, (0, 0.3, 1)),
]


def _hamerslagen():
    """Kleine vlakke butsen over de wanden, elk met een scherpere rand dan de grote deuken."""
    rng = np.random.default_rng(12)
    uit = []
    for _ in range(60):
        s, t = rng.uniform(-0.080, 0.080), rng.uniform(-0.062, 0.062)
        uit.append((S(s, t), -N(s, t), rng.uniform(0.0028, 0.0075), rng.uniform(0.00012, 0.00040)))
    return uit


_BUTSEN = []


def _oud(plek):
    """De deuken zijn geplaatst op de kast van ronde 1; dit zet hun plek om naar de huidige maten."""
    x, y, z = plek
    return np.array([x * HX / 0.0535 * 1.03, KY + (y + 0.0372) * HY / 0.0195 * 1.02, KZ + (z + 0.001) * HZ / 0.054])


def vervorm(p):
    """Zwelling, scheve stand en deuken. Werkt op elke laag van de kast tegelijk."""
    p = np.array(p, float).reshape(-1, 3)
    # Eerst de hoekige klappen: een knik met een harde bodem in plaats van een zachte kuil.
    q = p.copy()
    for plek, richting, straal, diep, kant in KNIKKEN:
        w = p - _oud(plek)
        ver = np.abs(w @ norm(kant)) * 1.8 + np.linalg.norm(w, axis=1) * 0.55
        q += norm(richting) * (0.7 * diep * np.sqrt(np.clip(1 - ver / straal, 0, 1) ** 2 + 0.01) - 0.07 * diep)[:, None]
    x, y, z = p[:, 0], p[:, 1] - KY, p[:, 2] - KZ
    q[:, 0] = x * (1 - 0.030 * z / HZ)  # onderaan iets breder
    voor = np.clip(-y / HY, 0, 1.2)
    q[:, 1] -= 0.0012 * voor * np.exp(-((x / 0.034) ** 2 + (z / 0.036) ** 2))  # gezwollen cellen
    draai = 0.030 * z / HZ
    q[:, 0], q[:, 1] = q[:, 0] - draai * (q[:, 1] - KY), q[:, 1] + draai * q[:, 0] * voor
    for plek, richting, straal, diep in DEUKEN:
        d = np.linalg.norm(p - _oud(plek), axis=1) / straal
        q += norm(richting) * (diep * np.clip(1 - d * d, 0, 1) ** 2)[:, None]
    for van, naar, richting, straal, diep in KRASSEN:
        van, naar = _oud(van), _oud(naar)
        k = np.clip(((p - van) @ (naar - van)) / ((naar - van) @ (naar - van)), 0, 1)
        d = np.linalg.norm(p - van - k[:, None] * (naar - van), axis=1) / straal
        q += norm(richting) * (diep * np.sin(np.pi * np.clip(k * 0.9 + 0.05, 0, 1)) * np.clip(1 - d * d, 0, 1) ** 2)[:, None]
    if not _BUTSEN:
        _BUTSEN.extend(_hamerslagen())
    for plek, richting, straal, diep in _BUTSEN:
        d = np.linalg.norm(p - plek, axis=1) / straal
        q += richting * (diep * (1 - glad(d, 0.45, 1.0)))[:, None]
    for as_, zaad in ((0, 1), (1, 2), (2, 3)):
        q[:, as_] += 0.00055 * ruis(p, 0.024, zaad) * (0.35 if as_ == 1 else 1)
    return _rol(q)


def _rol(p):
    c, s = math.cos(ROL), math.sin(ROL)
    z = p[:, 2] - KZ
    return np.stack([p[:, 0] * c + z * s, p[:, 1], -p[:, 0] * s + z * c + KZ], 1)


def naar_wereld(p):
    p = np.asarray(p, float).reshape(-1, 3)
    c, s = math.cos(DRAAI), math.sin(DRAAI)
    return np.stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c, p[:, 2]], 1) + MIDDEN


def naar_kader(p):
    p = np.asarray(p, float).reshape(-1, 3) - MIDDEN
    c, s = math.cos(DRAAI), math.sin(DRAAI)
    return np.stack([p[:, 0] * c + p[:, 1] * s, -p[:, 0] * s + p[:, 1] * c, p[:, 2]], 1)


# --- vormen: elk geeft (punten, vlakken) van een gesloten net ---------------------------------------------------------

def _rooster(nu, nv, start=0, rond_u=False):
    i, j = np.meshgrid(np.arange(nu if rond_u else nu - 1), np.arange(nv - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    i2 = (i + 1) % nu
    return (np.stack([i * nv + j, i2 * nv + j, i2 * nv + j + 1, i * nv + j + 1], 1) + start).tolist()


def ringen(rijen, dicht=True, rond=False):
    """Een reeks gesloten ringen (k, n, 3). `rond` sluit de laatste ring aan op de eerste, anders komen er doppen."""
    rijen = np.asarray(rijen, float)
    k, n = rijen.shape[:2]
    punten = rijen.reshape(-1, 3)
    i, j = np.meshgrid(np.arange(k if rond else k - 1), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    i2, j2 = (i + 1) % k, (j + 1) % n
    vlakken = np.stack([i * n + j, i * n + j2, i2 * n + j2, i2 * n + j], 1).tolist()
    if dicht and not rond:
        punten = np.vstack([punten, rijen[0].mean(0), rijen[-1].mean(0)])
        e = (k - 1) * n
        vlakken += [[k * n, (j + 1) % n, j] for j in range(n)] + [[k * n + 1, e + j, e + (j + 1) % n] for j in range(n)]
    return punten, vlakken


def _stappen(lengte, stap, rand):
    """Plaatsen over een lengte, met extra rijen vlak bij beide randen (afstand tot de rand in meter)."""
    begin = [e for e in rand if e < lengte / 2.2]
    n = max(int(round((lengte - 2 * begin[-1]) / stap)), 1)
    midden = np.linspace(begin[-1], lengte - begin[-1], n + 1)[1:-1]
    return np.concatenate([begin, midden, lengte - np.array(begin)[::-1]]) / lengte * 2 - 1


def plaat(kaart, breed, hoog, dik, onder, rond=0.0005, stap=0.0009, groef=None, rib=None, bol=0.0, ruw=0.0, zaad=0):
    """Een plaat op de kast. `kaart(a, b)` geeft (s, t) voor a en b van -1 tot 1; `onder` is de hoogte van de onderkant,
    een getal of een functie van (s, t). `groef` legt een ingedrukte lijn op die afstand van de rand (stiksellijn), `rib` een opstaande rand van
    die breedte."""
    rond = min(rond, dik * 0.95)
    rand = [0, rond * 0.13, rond * 0.5, rond]
    if groef:
        rand += [groef - 0.0007, groef - 0.0003, groef, groef + 0.0003, groef + 0.0007]
    if rib:
        rand += [rib - 0.0004, rib, rib + 0.0004, rib + 0.0008]
    a, b = _stappen(breed, stap, rand), _stappen(hoog, stap, rand)
    aa, bb = np.meshgrid(a, b, indexing="ij")
    s, t = kaart(aa, bb)
    e = np.minimum((1 - np.abs(aa)) * breed / 2, (1 - np.abs(bb)) * hoog / 2)
    h = dik - rond + np.sqrt(np.maximum(rond ** 2 - np.maximum(rond - e, 0) ** 2, 0))
    if groef:
        h = h - 0.00028 * np.exp(-(((e - groef) / 0.00035) ** 2))
    if rib:
        h = h + 0.00045 * (1 - glad(e, rib, rib + 0.0008))
    h = h + bol * (1 - aa ** 2) * (1 - bb ** 2)
    o = onder(s, t) if callable(onder) else onder
    if ruw:
        o = o + ruw * (0.5 + 0.5 * ruis1(s * 1.0 + t * 0.31, 0.011, zaad + 7))
    boven, onderkant = S(s, t, o + h), S(s, t, o)
    return _dichte_plaat(boven, onderkant)


def _dichte_plaat(boven, onderkant):
    nu, nv = boven.shape[:2]
    n = nu * nv
    punten = np.vstack([boven.reshape(-1, 3), onderkant.reshape(-1, 3)])
    vlakken = _rooster(nu, nv) + [v[::-1] for v in _rooster(nu, nv, n)]
    rand = [i * nv for i in range(nu)] + [(nu - 1) * nv + j for j in range(1, nv)]
    rand += [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [j for j in range(nv - 2, 0, -1)]
    for p, q in zip(rand, rand[1:] + rand[:1]):
        vlakken.append([q, p, p + n, q + n])
    return punten, vlakken


def assen(pad, start=(0.31, 0.12, 0.94)):
    """Meelopend kader langs een pad: raaklijn, normaal en binormaal, zonder draaiing om de as."""
    pad = np.asarray(pad, float)
    t = norm(np.gradient(pad, axis=0))
    n = np.zeros_like(t)
    v = np.array(start, float)
    for i in range(len(pad)):
        v = v - t[i] * (v @ t[i])
        v = v / np.linalg.norm(v)
        n[i] = v
    return t, n, np.cross(t, n)


def buis(pad, straal, seg=14, rond=False, bolle_punt=True, start=(0.31, 0.12, 0.94)):
    """Draad of slang langs een pad. `straal`: een getal, een rij per punt, of een tabel (punt, hoek)."""
    pad = np.asarray(pad, float)
    st = np.broadcast_to(np.asarray(straal, float).reshape(-1, 1) if np.ndim(straal) == 1 else straal, (len(pad), seg))
    if rond:
        dubbel = np.vstack([pad[-3:], pad, pad[:3]])
        t, n, b = (k[3:-3] for k in assen(dubbel, start))
    else:
        t, n, b = assen(pad, start)
    hoek = np.arange(seg) / seg * 2 * math.pi
    rijen = pad[:, None] + st[..., None] * (n[:, None] * np.cos(hoek)[None, :, None] + b[:, None] * np.sin(hoek)[None, :, None])
    if bolle_punt and not rond:
        r0, r1 = st[0].mean(), st[-1].mean()
        kop = [pad[0] - t[0] * r0 * h + (rijen[0] - pad[0]) * k for h, k in ((0.55, 0.45), (0.35, 0.8))]
        staart = [pad[-1] + t[-1] * r1 * h + (rijen[-1] - pad[-1]) * k for h, k in ((0.35, 0.8), (0.55, 0.45))]
        rijen = np.concatenate([np.array(kop), rijen, np.array(staart)])
    return ringen(rijen, rond=rond)


def kromme(knopen, stap=0.0010, rond=False):
    """Catmull-Rom door de knopen, met punten op gelijke afstand."""
    k = np.asarray(knopen, float)
    k = np.vstack([k[-1], k, k[:2]]) if rond else np.vstack([2 * k[0] - k[1], k, 2 * k[-1] - k[-2]])
    pad = []
    for i in range(1, len(k) - 2):
        p0, p1, p2, p3 = k[i - 1 : i + 3]
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        pad.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    pad = np.vstack(pad + [k[-2][None]])
    lengte = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pad, axis=0), axis=1))])
    n = max(int(round(lengte[-1] / stap)), 4)
    doel = np.linspace(0, lengte[-1], n + 1)
    if rond:
        doel = doel[:-1]
    return np.stack([np.interp(doel, lengte, pad[:, i]) for i in range(3)], 1)


def draaivorm(plek, as_, profiel, seg=24, hoekig=None, rond=False, zaad=0, start=(0.31, 0.12, 0.94)):
    """Omwentelingsvorm: profiel is een rij (straal, hoogte langs de as). `hoekig` = 6 maakt er een zeskant van."""
    as_ = norm(as_)
    v = np.array(start, float)
    v = norm(v - as_ * (v @ as_))
    w = np.cross(as_, v)
    hoek = np.arange(seg) / seg * 2 * math.pi
    rijen = []
    for rij in profiel:
        st, h = rij[:2]
        zes = rij[2] if len(rij) > 2 else (1 if hoekig else 0)
        k = np.ones(seg)
        if hoekig and zes:
            d = math.pi / hoekig
            k = 1 + zes * (math.cos(d) * 1.0 / np.cos(np.mod(hoek, 2 * d) - d) / math.cos(d) * 0.90 - 1)
            k = np.minimum(k, 1.03)
        rijen.append(np.asarray(plek) + as_ * h + (st * k)[:, None] * (v * np.cos(hoek)[:, None] + w * np.sin(hoek)[:, None]))
    return ringen(np.array(rijen), rond=rond)


def koppel(*delen):
    punten, vlakken, n = [], [], 0
    for p, v in delen:
        punten.append(np.asarray(p))
        vlakken += [[i + n for i in vlak] for vlak in v]
        n += len(p)
    return np.vstack(punten), vlakken


# --- kleine onderdelen op de kast --------------------------------------------------------------------------------------

def nagel(s, t, o, straal=0.0024, hoog=0.0014, scheef=0.0, zaad=0):
    rng = np.random.default_rng(zaad + 11)
    as_ = norm(N(s, t) + rng.normal(0, 0.07 + scheef, 3))
    p = [(straal * 0.98, -0.0004), (straal, 0.0002)]
    p += [(straal * math.cos(k), 0.0002 + hoog * math.sin(k)) for k in np.linspace(0.12, 1.45, 7)]
    punten, vlakken = draaivorm(S(s, t, o), as_, p, 20)
    m = punten.mean(0)
    plat = 1 + 0.10 * ruis((punten - m) + zaad * 0.01, straal * 1.2, zaad)  # met de hand geklonken
    return m + (punten - m) * plat[:, None], vlakken


def ring_plat(s, t, o, straal=0.0036, dik=0.0008, gat=0.0):
    e = 0.00025
    if gat:
        p = [(gat, 0), (straal - e, 0), (straal, e), (straal, dik - e), (straal - e, dik), (gat + e, dik), (gat, dik - e)]
        return draaivorm(S(s, t, o), N(s, t), p, 28, rond=True)
    return draaivorm(S(s, t, o), N(s, t), [(straal * 0.98, 0), (straal, e), (straal, dik - e), (straal - e, dik)], 28)


def terug(s):
    """1 op de voor- en zijkanten, klein achteraan: daar zijn de randen plat, want de kast ligt tegen het leer."""
    d = np.abs(np.mod(np.asarray(s, float) + OMTREK / 2, OMTREK) - OMTREK / 2)
    e = A + BOOG + 2 * B
    return 1 - 0.64 * glad(d, e + 0.25 * BOOG, e + BOOG)


def hoogte_onder(s, t):
    """Buitenkant van deksel, onderbak en hun ronde randen, een fractie ruimer: hierop liggen banden, kappen en nagels."""
    s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
    h = O_DEKSEL * glad(t, T_DEKSEL - 0.0012, T_DEKSEL + 0.0010) + O_BAK * (1 - glad(t, T_BAK - 0.0010, T_BAK + 0.0012))
    for mid, uit in ((T_DEKSEL + WULST / 2, W_DEKSEL), (T_BAK - WULST / 2, W_BAK)):
        h = h + uit * np.maximum(1 - (np.abs(t - mid) / (WULST / 2 * 1.30)) ** 3.2, 0)
    return 0.00030 + h * terug(s)


def over_buizen(s, extra=0.0):
    """Extra hoogte waar een band over de buizen rechts of over de staande band links loopt."""
    d = np.mod(np.asarray(s, float) + OMTREK / 2, OMTREK) - OMTREK / 2
    rechts = (0.0052 + extra) * (1 - glad(np.abs(d - S_RECHTS), 0.0090, 0.0145))
    return np.maximum(rechts, 0.0021 * (1 - glad(np.abs(d + S_RECHTS), 0.0052, 0.0075)))


def rechthoek(s0, t0, b, h, scheef=0.0, hap=0.0, zaad=0, hoek=0.12):
    """Kaart voor een gesneden plaat: licht scheef, met afgeronde hoeken en een rafelige snede."""
    def kaart(aa, bb):
        rond_a = 1 - hoek * np.maximum(np.abs(bb) - 0.80, 0) ** 2 / 0.04
        rond_b = 1 - hoek * np.maximum(np.abs(aa) - 0.80, 0) ** 2 / 0.04
        x = aa * b / 2 * rond_a
        y = bb * h / 2 * rond_b
        x = x + hap * ruis1(bb * h, 0.006, zaad) * np.abs(aa) ** 3
        y = y + hap * ruis1(aa * b, 0.006, zaad + 1) * np.abs(bb) ** 3
        return s0 + x + scheef * y, t0 + y - scheef * x
    return kaart


# --- de kast -------------------------------------------------------------------------------------------------------------

def _wand(profiel, n=300, golf=None):
    """Omwenteling rond de kast: profiel is een rij (t, o, golf). Boven en onder krimpt het dak naar het midden."""
    s = np.arange(n) / n * OMTREK
    rijen = []
    for rij in profiel:
        t, o = rij[0], rij[1]
        dt = golf(s) * rij[2] if golf is not None and len(rij) > 2 else 0.0
        rijen.append(S(s, t + dt, o * terug(s) if o > 0.0003 else o))
    return rijen


def _sleuf(s, t):
    """0 op de wand, 1 op de bodem van een sleuf."""
    uit = np.zeros(np.broadcast(s, t).shape)
    for _, s0, t0, b, h, k in SLEUVEN:
        x, y = s - s0 - k * (t - t0), t - t0 + k * (s - s0)
        rond = min(h * 0.42, 0.0015)
        dx, dy = np.abs(x) - b / 2 + rond, np.abs(y) - h / 2 + rond
        d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - rond
        uit = np.maximum(uit, 1 - glad(d, -0.00030, 0.00025))
    return uit


def _verdicht(basis, stukken, stap):
    """Voegt punten toe binnen de gegeven stukken, zodat de randen van de sleuven scherp blijven."""
    alles = [np.array([k for k in basis if not any(a < k < b for a, b in stukken)])]
    alles += [np.linspace(a, b, int(round((b - a) / stap)) + 1) for a, b in stukken]
    return np.unique(np.round(np.concatenate(alles), 7))


def _dak(rij, aantal=22):
    mid = np.array([0, KY, rij[:, 2].mean()])
    return [mid + (rij - mid) * np.array([k, k, 1]) for k in np.linspace(1, 0.03, aantal)[1:]]


def kast():
    """De kern, met de sleuven voor de lampjes erin gedrukt. Geeft ook de vlakken in de sleuven, voor een donker materiaal."""
    s = np.arange(300) / 300 * OMTREK
    s = _verdicht(np.where(s > OMTREK / 2, s - OMTREK, s), [(-0.0305, -0.0125), (0.0106, 0.0357)], 0.00034)
    t = np.concatenate([np.linspace(-KANT, -RECHT, 13), np.linspace(-RECHT, RECHT, 70)[1:-1], np.linspace(RECHT, KANT, 13)])
    t = _verdicht(t, [(-0.0245, -0.0180), (-0.0092, -0.0028), (0.0060, 0.0124), (0.0158, 0.0210)], 0.00034)
    diep = [_sleuf(s, k) for k in t]
    rijen = [S(s, k, -SLEUF_DIEP * d) for k, d in zip(t, diep)]
    onder = _dak(rijen[0])[::-1]
    punten, vlakken = ringen(np.array(onder + rijen + _dak(rijen[-1])))
    n = len(s)
    diep = np.array(diep)
    donker = [(len(onder) + i) * n + j for i, j in np.argwhere(np.maximum(diep[:-1], diep[1:]) > 0.30)]
    return punten, vlakken, donker


def _kap(teken, lip, zaad):
    """Deksel (teken 1) of onderbak (teken -1): een kap met een omgerolde rand en een binnenwand."""
    basis, uit = (O_DEKSEL, W_DEKSEL) if teken > 0 else (O_BAK, W_BAK)
    rand = abs(lip)

    def golf(s):
        scheef = 0.0007 * np.sin(s / OMTREK * 2 * math.pi + zaad)
        return teken * (scheef + 0.00035 * ruis1(s, 0.016, zaad) * np.minimum(1, np.minimum(s, OMTREK - s) / 0.01))
    # Een dikke ronde rand: de zijkant is een halve ellips van WULST hoog, met een naad waar hij in de wand overgaat.
    prof = [(rand + 0.0008, 0.00022, 1.0), (rand + 0.0002, 0.0008, 1.0), (rand, basis * 0.6, 1.0)]
    prof += [(rand + WULST / 2 * (1 - math.cos(k)), basis + uit * math.sin(k) ** 0.8, 1.0) for k in np.linspace(0.12, math.pi - 0.12, 17)]
    prof += [(rand + WULST + 0.0003, basis - 0.0003, 0.9), (rand + WULST + 0.0009, basis, 0.8)]
    prof += [(k, basis, 0.0) for k in np.linspace(rand + WULST + 0.0022, RECHT, 6)] if rand + WULST + 0.003 < RECHT else []
    prof += [(k, basis, 0.0) for k in np.linspace(max(RECHT, rand + WULST + 0.0020), KANT, 20)[1:]]
    buiten = _wand([(teken * q[0], q[1], q[2]) for q in prof], golf=golf)
    binnen = _wand([(teken * k, 0.00022, 0.0) for k in np.concatenate([[rand + 0.002], np.linspace(rand + 0.003, RECHT, 5), np.linspace(RECHT, KANT, 6)[1:]])])
    rijen = _dak(binnen[-1], 6)[::-1] + binnen[::-1] + buiten + _dak(buiten[-1])
    return ringen(np.array(rijen))


def hoekstuk(s0, teken, breed, dik=0.0017, opgebogen=0.0, zaad=0):
    """Grote ronde hoekkap: grijpt over de wulst heen en loopt door tot op het dak of de bodem."""
    van = (T_DEKSEL if teken > 0 else -T_BAK) - 0.0022
    tot = KANT + 0.0026

    def kaart(aa, bb):
        v = (bb + 1) / 2  # 0 = onderrand op de wand, 1 = op het dak of de bodem
        w = breed * (0.80 + 0.20 * glad(v, 0.0, 0.35)) * (1 - 0.10 * glad(v, 0.75, 1.0))
        w = w * (1 + 0.035 * ruis1(v * 0.03, 0.009, zaad))
        rond = 0.0062 * np.abs(aa) ** 2.6 * (1 - glad(v, 0.0, 0.55))
        return s0 + aa * w, teken * (van + v * (tot - van) + rond)

    def hoogte(s, t):
        v = glad(np.abs(t), van + 0.010, van)
        return hoogte_onder(s, t) + opgebogen * v * glad(s0 - s, -0.004, 0.012)
    return plaat(kaart, 2 * breed, tot - van, dik, hoogte, rond=0.0008, stap=0.0010, rib=0.0014)


def metaalband(s0, t0, t1, breed, dik=0.0013, zaad=0):
    """Staande band over deksel, wand of bodem, met een omgezette lip langs beide zijden."""
    def kaart(aa, bb):
        t = (t0 + t1) / 2 + bb * (t1 - t0) / 2
        return s0 + 0.0006 * ruis1(t, 0.022, zaad) + aa * breed / 2 * (1 + 0.04 * ruis1(t, 0.009, zaad + 1)), t
    return plaat(kaart, breed, abs(t1 - t0), dik, hoogte_onder, rond=0.0005, stap=0.0010, rib=0.0011)


DONKER = {}  # per onderdeel de vlakken die het donkere materiaal van een sleuf krijgen


def bouw_kast():
    delen = []

    def deel(naam, vorm, materiaal, ruw=0.00007):
        delen.append((naam, vorm, materiaal, ruw))

    punten, vlakken, donker = kast()
    deel("kast", (punten, vlakken), "staal", 0.00012)
    DONKER["kast"] = donker
    deel("deksel", _kap(1, T_DEKSEL, 1), "staal", 0.00012)
    deel("onderbak", _kap(-1, T_BAK, 4), "staal", 0.00012)

    # Hoekkappen. De linkse vooraan bovenaan is losgekomen, die rechtsonder zit in de grootste deuk.
    voor, achter = A + BOOG / 2, A + 1.18 * BOOG + 2 * B
    for i, (s0, breed, los) in enumerate(((voor, 0.0165, 0.0), (-voor, 0.0160, 0.0014), (achter, 0.0105, 0), (-achter, 0.0105, 0))):
        deel("hoek_boven_%d" % i, hoekstuk(s0, 1, breed, 0.0017, los, i), "ijzer")
        deel("hoek_onder_%d" % i, hoekstuk(s0, -1, breed * 1.03, 0.0018, 0, i + 9), "ijzer")
    op = lambda s, t, extra=0.0: float(hoogte_onder(s, t)) + extra
    nagels = [nagel(s, t, op(s, t, 0.0016), 0.0026, 0.0016, zaad=k) for k, (s, t) in enumerate((
        (voor - 0.0095, 0.0395), (voor + 0.0100, 0.0388), (-voor + 0.0088, 0.0402),
        (voor - 0.0092, -0.0480), (voor + 0.0098, -0.0474), (-voor + 0.0090, -0.0486), (-voor - 0.0092, -0.0480)))]

    # Metalen banden met een omgezette lip: twee over het deksel, twee onder de bodem door, een over de linkerzijkant.
    # De linkse over het deksel stopt voor de wartel.
    deel("band_deksel_1", metaalband(-0.0215, T_DEKSEL - 0.0016, KANT + 0.0010, 0.0078, zaad=61), "ijzer")
    deel("band_deksel_2", metaalband(0.0235, T_DEKSEL - 0.0020, KANT + 0.0290, 0.0074, zaad=63), "ijzer")
    deel("band_bodem_1", metaalband(-0.0205, -(KANT + 0.0280), T_BAK + 0.0018, 0.0076, zaad=65), "ijzer")
    deel("band_bodem_2", metaalband(0.0220, -(KANT + 0.0280), T_BAK + 0.0016, 0.0074, zaad=67), "ijzer")
    deel("band_zij", metaalband(-S_RECHTS, -(KANT + 0.0060), KANT + 0.0080, 0.0086, zaad=69), "ijzer")
    nagels += [nagel(s, t, op(s, t, 0.0012), 0.0019, 0.0011, zaad=k + 20) for k, (s, t) in enumerate((
        (-0.0215, 0.0400), (0.0235, 0.0396), (-0.0205, -0.0478), (0.0220, -0.0474), (-S_RECHTS, 0.0395), (-S_RECHTS, -0.0478)))]
    deel("klinknagels", koppel(*nagels), "ijzer", 0.00003)

    # Glas in de sleuven: ligt ruim een millimeter onder de wand, de wand van de sleuf is donker.
    for naam, s0, t0, b, h, k in SLEUVEN:
        def kaart(aa, bb, s0=s0, t0=t0, b=b, h=h, k=k):
            y = bb * (h / 2 - 0.0002)
            q = min(h * 0.42, 0.0015)
            x = aa * (b / 2 - 0.0002 - q + np.sqrt(np.maximum(q ** 2 - np.maximum(np.abs(y) - h / 2 + q, 0) ** 2, 0)))
            return s0 + x + k * y, t0 + y - k * x
        deel("lamp_" + naam, plaat(kaart, b, h, 0.0011, -SLEUF_DIEP + 0.0003, rond=0.0007, stap=0.0004), "gloed", 0.0)

    # Sluiting: scharnierstrip, half-ronde klep, tuimelaar eronder.
    deel("sluiting_strip", plaat(rechthoek(-0.0318, 0.0098, 0.0400, 0.0062, -0.035, 0.0003, 8), 0.040, 0.0062, 0.0014, 0.0026,
                                 rond=0.0005), "ijzer")

    def klep(aa, bb):  # uit een blikken bus geknipt: rechte zijden, twee afgesneden hoeken, een stompe punt
        v = (1 - bb) / 2
        w = np.interp(v, [0, 0.42, 0.88, 1.0], [0.0138, 0.0142, 0.0062, 0.0034])
        scheef = 0.0022 * v
        return -0.0322 + aa * w + scheef, 0.0085 - v * 0.0205 + 0.0012 * aa * v
    deel("sluiting_klep", plaat(klep, 0.026, 0.0205, 0.0011, lambda s, t: 0.0021 + 0.0008 * glad(-t, 0.002, 0.010), rond=0.0004,
                                stap=0.0008, bol=0.0006, rib=0.0010), "blik")

    def tong(aa, bb):
        v = (1 - bb) / 2
        w = 0.0017 + 0.0008 * np.sin(v * math.pi)
        return -0.0290 + 0.0034 * v + aa * w * np.sqrt(np.maximum(1 - (2 * v - 1) ** 8, 0.1)), -0.0085 - v * 0.0125
    deel("sluiting_tong", plaat(tong, 0.0045, 0.0125, 0.0014, 0.0042, rond=0.0005, stap=0.0006), "ijzer")
    deel("sluiting_nagels", koppel(nagel(-0.0145, 0.0100, 0.0040, 0.0019, zaad=41), nagel(-0.0405, 0.0112, 0.0040, 0.0019, zaad=42),
                                   nagel(-0.0500, 0.0106, 0.0040, 0.0017, zaad=43), nagel(-0.0284, -0.0105, 0.0055, 0.0012, 0.0007, zaad=44)),
         "ijzer", 0.00003)

    # Twee staande buizen op de rechterzijkant, met klemmen erover.
    buizen = []
    for i, ds in enumerate((-0.0052, 0.0050)):
        tt = np.linspace(T_BAK - 0.0012, T_DEKSEL + 0.0012, 60)
        ss = S_RECHTS + ds * 1.12 + 0.0006 * np.sin(tt * 70 + i * 2)
        buizen.append(buis(S(ss, tt, 0.0028 + 0.0002 * np.sin(tt * 110 + i)), 0.0024 if i else 0.0022, 16))
    deel("buizen", koppel(*buizen), "staal_licht", 0.00004)
    klemmen = []
    for t0, b in ((0.0165, 0.0040), (-0.0235, 0.0044)):
        kaart = rechthoek(S_RECHTS, t0, 0.0360, b, 0.02, 0.0002, int(t0 * 1e4) + 300)
        klemmen.append(plaat(kaart, 0.035, b, 0.0010, lambda s, t: 0.0004 + over_buizen(s, 0.0004), rond=0.0003, stap=0.0007))
        klemmen.append(nagel(S_RECHTS - 0.0150, t0, 0.0014, 0.0015, 0.0009, zaad=60))
        klemmen.append(nagel(S_RECHTS + 0.0150, t0, 0.0014, 0.0015, 0.0009, zaad=61))
    deel("klemmen", koppel(*klemmen), "ijzer")

    # Bovenop: draagbeugel (verbogen), een klein oog, en het draadje waarmee de beugel hersteld is.
    dak = KZ + HZ + O_DEKSEL
    y = KY + 0.0060
    beugel = kromme([(0.0140, y, dak - 0.0008), (0.0142, y, dak + 0.0070), (0.0160, y - 0.0008, dak + 0.0130), (0.0215, y - 0.0016, dak + 0.0154),
                     (0.0300, y - 0.0010, dak + 0.0142), (0.0350, y, dak + 0.0105), (0.0362, y, dak + 0.0050), (0.0360, y, dak - 0.0008)], 0.0008)
    deel("beugel", buis(beugel, 0.0022, 16), "staal_licht", 0.00004)
    voetjes = [draaivorm((x, y, dak - 0.0002), (0.05 * k, 0, 1), [(0.0047, 0, 1), (0.0047, 0.0030, 1), (0.0042, 0.0037, 0.5), (0.0030, 0.0039, 0)], 30, hoekig=6)
               for k, x in enumerate((0.0140, 0.0360))]
    deel("beugel_moeren", koppel(*voetjes), "ijzer", 0.00003)
    hoek_ = np.linspace(0, 2 * math.pi * 4.6, 120)
    draad = np.stack([0.0235 + 0.0052 * hoek_ / hoek_[-1] + 0.0004 * np.sin(hoek_ * 0.7), y - 0.0014 + 0.0029 * np.cos(hoek_),
                      dak + 0.0153 - 0.0006 * hoek_ / hoek_[-1] + 0.0029 * np.sin(hoek_)], 1)
    draad = np.vstack([draad, draad[-1] + [0.0016, -0.0012, -0.0022], draad[-1] + [0.0020, -0.0030, -0.0050]])
    deel("beugel_draad", buis(kromme(draad[::4], 0.0006), 0.00060, 8), "koper", 0.0)

    # Eronder: het uiteinde van het riempje door een beugeltje van draad.
    bodem = KZ - HZ - O_BAK
    lus = kromme([(-0.0065, KY - 0.004, bodem + 0.0010), (-0.0068, KY - 0.0045, bodem - 0.0036), (-0.0045, KY - 0.005, bodem - 0.0056),
                  (0.0050, KY - 0.005, bodem - 0.0052), (0.0082, KY - 0.0045, bodem - 0.0032), (0.0082, KY - 0.004, bodem + 0.0010)], 0.0008)
    deel("lus_onder", buis(lus, 0.0012, 12), "ijzer", 0.00003)
    return delen


def bouw_draagstel(bvh_riem):
    """Het leer: rugplaat, riempje over de lampzijde, band rondom, en twee lussen over de riem."""
    delen = []
    # Riempje van het dak over de voorkant tot onder de bodem.
    t0, t1 = -(KANT + 0.0300), KANT + 0.0305
    lengte = t1 - t0

    def kaart(aa, bb):
        t = (t0 + t1) / 2 + bb * lengte / 2
        w = 0.0064 * (1 + 0.07 * ruis1(t, 0.017, 21))
        return 0.0005 + 0.0016 * np.sin(t * 31 + 0.6) + aa * w, t
    delen.append(("riempje", plaat(kaart, 0.0128, lengte, 0.0017, hoogte_onder, rond=0.0006, stap=0.0010, groef=0.0017, bol=0.0002, ruw=0.0004, zaad=2),
                  "leer", 0.00010))
    # Beslag waar het riempje over de rand van het deksel gaat, en de knopen.
    besl = rechthoek(0.0014, 0.0312, 0.0178, 0.0165, -0.03, 0.0004, 14, hoek=0.18)

    def bes_onder(s, t):
        return hoogte_onder(s, t) + 0.0022 * (1 - glad(np.abs(s - 0.0016), 0.0066, 0.0084)) + 0.0002
    delen.append(("beslag", plaat(besl, 0.0178, 0.0165, 0.0012, bes_onder, rond=0.0004, stap=0.0008), "ijzer", 0.00007))
    op = lambda s, t, extra=0.0: float(hoogte_onder(s, t)) + extra
    knopen = [ring_plat(0.0018, 0.0020, 0.0021, 0.0043, 0.0011, 0.0016), nagel(0.0018, 0.0020, 0.0021, 0.0026, 0.0018, zaad=71),
              ring_plat(-0.0004, -0.0395, op(0, -0.0395, 0.0017), 0.0050, 0.0010), nagel(-0.0004, -0.0395, op(0, -0.0395, 0.0026), 0.0030, 0.0019, zaad=72)]
    delen.append(("knopen", koppel(*knopen), "ijzer", 0.00003))
    # Band rondom: vertrekt rechts vooraan, loopt over de buizen en achter de kast door tot onder de sluiting.
    s0, s1 = 0.0425, OMTREK - 0.0330

    def band(aa, bb):
        s = (s0 + s1) / 2 + aa * (s1 - s0) / 2
        w = 0.0041 * (1 + 0.06 * ruis1(s, 0.020, 31))
        t = -0.0030 + 0.0010 * np.sin(s * 28) + 0.0045 * glad(s, s1 - 0.045, s1) + bb * w
        return s, t

    def band_onder(s, t):
        plat = glad(s, A + 2 * BOOG + 2 * B - 0.004, A + 2 * BOOG + 2 * B + 0.004) * (1 - glad(s, OMTREK - A - 0.004, OMTREK - A + 0.004))
        los = 0.0007 * np.maximum(ruis1(s, 0.012, 33), 0) * (1 - plat)
        return 0.00025 + over_buizen(s, 0.0004) + los
    delen.append(("band", plaat(band, s1 - s0, 0.0082, 0.0011, band_onder, rond=0.0005, stap=0.0010, rib=0.0011), "ijzer", 0.00008))
    haak = rechthoek(0.0432, -0.0022, 0.0110, 0.0112, 0.06, 0.0003, 17, hoek=0.25)
    delen.append(("bandhaak", koppel(plaat(haak, 0.011, 0.0112, 0.0011, 0.0019, rond=0.0004, stap=0.0008), nagel(0.0422, -0.0020, 0.0030, 0.0020, zaad=81)),
                  "ijzer", 0.00004))

    # Rugplaat: een lap dik leer achter de kast, 3 mm groter, met twee oren die boven het deksel uitsteken.
    y0 = RUG  # achter het deksel en de band
    nu, nv = 118, 128
    a, b = np.linspace(-1, 1, nu), np.linspace(-1, 1, nv)
    a, b = np.sign(a) * np.abs(a) ** 0.82, np.sign(b) * np.abs(b) ** 0.82  # dichter bij de randen
    aa, bb = np.meshgrid(a, b, indexing="ij")
    x = aa * (HX + 0.0072 + 0.0010 * ruis1(bb * 0.05, 0.014, 41)) * (1 - 0.10 * np.maximum(np.abs(bb) - 0.8, 0) ** 2 / 0.04)
    boven = 0.0585 + 0.0115 * (glad(x, -0.0455, -0.0405) * (1 - glad(x, -0.0205, -0.0155)) + glad(x, 0.0130, 0.0180) * (1 - glad(x, 0.0370, 0.0420)))
    onder = 0.0585 + 0.0012 * ruis1(aa * 0.05, 0.016, 42)
    hoekje = 1 - 0.09 * np.maximum(np.abs(aa) - 0.8, 0) ** 2 / 0.04
    z = np.where(bb > 0, bb * boven, bb * onder) * hoekje + KZ
    rand = np.minimum((1 - np.abs(aa)) * HX, (1 - np.abs(bb)) * 0.058)
    dik = 0.0015 + 0.0006 * np.sqrt(np.clip(rand / 0.0008, 0, 1)) - 0.00025 * np.exp(-(((rand - 0.0021) / 0.0004) ** 2))
    voor = np.stack([x, y0 + 0.0021 - dik, z], -1)
    acht = np.stack([x, np.full(x.shape, y0 + 0.0021), z], -1)
    p, v = _dichte_plaat(voor, acht)
    delen.append(("rugplaat", (p, v), "leer", 0.00006))

    # Lussen over de riem, met een nagel door elk oor. Ze volgen de riem van de blockout op 1,3 mm.
    lussen, nagels = [], []
    for i, (x0, breed) in enumerate(((-0.0305, 0.0175), (0.0275, 0.0185))):
        rijen_v, rijen_b = [], []
        ylus = y0 + 0.0021 + 0.0003
        zz = np.concatenate([np.linspace(0.0405, 0.0790, 44)])
        dwars = np.linspace(-1, 1, 25)
        dwars = np.sign(dwars) * np.abs(dwars) ** 0.8
        diep = np.zeros((len(dwars), len(zz)))
        for k, d in enumerate(dwars):
            for m, zk in enumerate(zz):
                van = naar_wereld([[x0 + d * breed / 2, -0.09, zk]])[0]
                richting = naar_wereld([[0, 1, 0]])[0] - naar_wereld([[0, 0, 0]])[0]
                raak = bvh_riem.ray_cast(Vector(van), Vector(richting), 0.2)
                diep[k, m] = (raak[3] - 0.09) if raak[0] is not None else 0.05
        # Eén diepte per rij over de breedte (leer is stug), en geleidelijk van de rugplaat naar de riem.
        lijn = np.maximum.accumulate(np.zeros(len(zz)) + ylus)
        kant = diep.min(0) - 0.0021
        kant[zz < 0.046] = ylus + 0.0022
        kant = np.minimum(kant, ylus + 0.0022 + 0.0035 * glad(zz, 0.052, 0.079))
        kant = np.maximum(np.convolve(np.pad(kant, 4, "edge"), np.ones(9) / 9, "valid"), lijn + 0.0022)
        kant = np.minimum(kant, diep.min(0) - 0.0020)
        # Over de bovenrand (z = 1,114 is 0,0816 in dit kader) en erachter 3 mm; de lus sluit pas in de spelversie.
        top = 0.0846
        baan = [(kant[m], zz[m]) for m in range(len(zz))]
        ye = baan[-1][0]
        baan += [(ye - 0.0002, 0.0816), (ye + 0.0004, 0.0833), (ye + 0.0022, top), (ye + 0.0052, top + 0.0002), (ye + 0.0072, top + 0.0001)]
        baan = np.array(baan)
        raaklijn = norm(np.gradient(baan, axis=0))
        naarbuiten = np.stack([-raaklijn[:, 1], raaklijn[:, 0]], 1)  # van de riem weg
        e = (1 - np.abs(dwars)) * breed / 2
        d_leer = 0.0014 + 0.0005 * np.sqrt(np.clip(e / 0.0007, 0, 1)) - 0.00022 * np.exp(-(((e - 0.0021) / 0.0006) ** 2))
        lang = np.linspace(0, 1, len(baan))
        breedte = breed / 2 * (1 + 0.06 * ruis1(lang * 0.05, 0.012, 50 + i))
        xx = x0 + dwars[:, None] * breedte[None] + 0.0009 * np.sin(lang * 4 + i)[None]
        for laag, lijst in ((d_leer, rijen_v), (np.zeros(len(e)), rijen_b)):
            yy = baan[None, :, 0] + naarbuiten[None, :, 0] * laag[:, None]
            zk = baan[None, :, 1] + naarbuiten[None, :, 1] * laag[:, None]
            lijst.append(np.stack([xx, yy, zk], -1))
        lussen.append(_dichte_plaat(rijen_v[0], rijen_b[0]))
        nagels.append((x0, 0.0655, y0))
    delen.append(("lussen", koppel(*lussen), "leer", 0.00005))
    koppen = []
    for i, (x0, zk, y) in enumerate(nagels):
        prof = [(0.0042, -0.0001), (0.0043, 0.0006), (0.0038, 0.0009), (0.0030, 0.0010)]
        prof += [(0.0029 * math.cos(k), 0.0010 + 0.0015 * math.sin(k)) for k in np.linspace(0.1, 1.45, 6)]
        koppen.append(draaivorm((x0 + 0.0006, y - 0.0001, zk - 0.0008 * i), (0.05, -1, 0.06 * i), prof, 26))
    delen.append(("oornagels", koppel(*koppen), "messing", 0.00003))
    return delen


# --- de slang --------------------------------------------------------------------------------------------------------------

DIK = 0.0080 / 0.0056  # de slang en haar fittingen zijn op 11 mm getekend en worden op 16 mm gebouwd


def slangpad(wartel_top, wartel_as, kabel, bvhs, extra=0.020):
    """De baan van LV01_kabel, vanaf de wartel op de kast tot 2 cm voor het eindpunt van de kabel en
    ernaar gericht; 2 cm langer dan de kortste weg."""
    eind_as = norm(kabel[-1] - kabel[-4])
    eind = kabel[-1] - eind_as * 0.020  # de aansluiting komt er als de echte arm op Manny staat

    def vrij(p, marge):
        """Schuift punten van de as van de romp weg tot ze `marge` buiten het hemd en de riem liggen."""
        for i in range(2, len(p) - 8):
            weg = np.array([p[i][0], p[i][1] + 0.010, 0.0])
            straal = np.linalg.norm(weg)
            weg /= straal
            for bvh in bvhs:
                van = np.array([0, -0.010, p[i][2]]) + weg * 0.40
                raak = bvh.ray_cast(Vector(van), Vector(-weg), 0.39)
                if raak[0] is not None:
                    schuin = max(-float(np.dot(raak[1], -weg)), 0.45)  # een schuin vlak vraagt radiaal meer ruimte
                    straal = max(straal, 0.40 - raak[3] + marge / schuin)
            p[i] = np.array([0, -0.010, p[i][2]]) + weg * straal
        return p
    # De kortste weg: een elastiek van wartel tot eindpunt dat strak om hemd en riem spant.
    strak = kromme([wartel_top] + [k for k in kabel[8:-10:3]] + [eind], 0.004)
    for _ in range(3000):
        strak[1:-1] = 0.5 * strak[1:-1] + 0.25 * (strak[:-2] + strak[2:])
        if _ % 12 == 11:
            strak = vrij(strak, 0.0092)
    kortste = np.linalg.norm(np.diff(strak, axis=0), axis=1).sum()

    def baan(bol):
        w = np.asarray(wartel_as)
        knopen = [wartel_top, wartel_top + w * 0.022]
        for z, uit, voor in ((1.190, 0.05, -0.55), (1.262, 0.10, 0.95)):
            i = np.argmin(np.abs(kabel[:, 2] - z))
            knopen.append(kabel[i] + np.array([-uit * bol, voor * bol, 0]))
        knopen += [eind - eind_as * 0.018, eind]
        p = kromme(knopen, 0.002)
        p = vrij(p, 0.0122)
        for _ in range(6000):
            p[2:-2] -= 0.06 * (p[:-4] - 4 * p[1:-3] + 6 * p[2:-2] - 4 * p[3:-1] + p[4:])  # buigstijf: de einden houden hun richting
        p = vrij(p, 0.0120)
        for _ in range(400):
            p[2:-2] -= 0.06 * (p[:-4] - 4 * p[1:-3] + 6 * p[2:-2] - 4 * p[3:-1] + p[4:])  # buigstijf: de einden houden hun richting
        return kromme(p[::4] if (len(p) - 1) % 4 == 0 else np.vstack([p[::4], p[-1]]), 0.00040)
    laag, hoog = -0.012, 0.060
    for _ in range(11):
        bol = (laag + hoog) / 2
        p = baan(bol)
        lengte = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
        laag, hoog = (bol, hoog) if lengte < kortste + extra else (laag, bol)
    return p, kortste, lengte, bol


def bouw_slang(pad):
    """Rubber van 16 mm (zie DIK), getekend op 11 mm: het pad krimpt eerst, alles groeit daarna weer mee."""
    return [(naam, (np.asarray(punten) * DIK, vlakken), mat, ruw) for naam, (punten, vlakken), mat, ruw in _slang(np.asarray(pad) / DIK)]


def _slang(pad):
    """Geribbeld rubber met twee klemmen, een afgeplakte scheur en een open wartelmoer aan het eind."""
    delen = []
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pad, axis=0), axis=1))])
    tot = l[-1]
    t, n, b = assen(pad)
    seg = 24
    hoek = np.arange(seg) / seg * 2 * math.pi
    spoed = 0.00255 * (1 + 0.05 * ruis1(l, 0.03, 61))
    fase = np.cumsum(np.concatenate([[0], np.diff(l) / spoed[1:]]))
    rib = np.clip(0.5 + 0.75 * np.cos(fase * 2 * math.pi), 0, 1)
    dal = 0.0010 * (1 + 0.25 * ruis1(l, 0.012, 62))
    st = 0.0056 - dal * (1 - rib)
    st = st[:, None] * np.ones(seg)
    punten3 = np.stack([np.repeat(l[:, None], seg, 1), 0.006 * np.cos(hoek)[None] * np.ones((len(l), 1)), 0.006 * np.sin(hoek)[None] * np.ones((len(l), 1))], -1)
    slijt = ruis(punten3.reshape(-1, 3), 0.007, 63).reshape(st.shape)
    st = st - 0.00040 * np.clip(slijt - 0.30, 0, 1) * rib[:, None]  # ribben die platgesleten zijn
    st = st * (1 + 0.035 * np.cos(2 * hoek + 5 * l[:, None] / tot) * (0.4 + 0.6 * np.exp(-(((l - 0.30 * tot) / 0.03) ** 2)))[:, None])
    # De slang stopt 5 mm onder de rand van de wartelmoer en is daar hol, zodat de aansluiting van de arm erin past.
    m = np.searchsorted(l, tot - 0.0050)
    boring = np.concatenate([st[:m], np.full((3, seg), 0.0036)])
    lijn = np.vstack([pad[:m], pad[m - 1], pad[m - 8], pad[m - 18]])
    kring = n[:, None] * np.cos(hoek)[None, :, None] + b[:, None] * np.sin(hoek)[None, :, None]
    kring = np.concatenate([kring[:m], np.repeat(kring[m - 1][None], 3, 0)])
    delen.append(("slang", ringen(lijn[:, None] + boring[..., None] * kring), "rubber", 0.00004))

    def huls(midden, lengte, profiel, seg=36, vorm=None):
        """Ring om de slang; profiel geeft (plaats 0..1, straal) aan de buitenkant."""
        i0, i1 = np.searchsorted(l, midden - lengte / 2), np.searchsorted(l, midden + lengte / 2)
        h = np.arange(seg) / seg * 2 * math.pi
        rijen = []
        for f, s_ in profiel:
            i = int(round(i0 + f * (i1 - i0)))
            k = vorm(h, f) if vorm else 1.0
            rijen.append(pad[i] + (s_ * np.ones(seg) * k)[:, None] * (n[i] * np.cos(h)[:, None] + b[i] * np.sin(h)[:, None]))
        return ringen(np.array(rijen), rond=True)
    binnen = 0.0057

    def klem(midden, lengte, dik):
        e = 0.05
        p = [(0, binnen), (0, dik - 0.0004), (e, dik), (0.22, dik), (0.26, dik - 0.0005), (0.74, dik - 0.0005), (0.78, dik), (1 - e, dik), (1, dik - 0.0004), (1, binnen)]
        return huls(midden, lengte, p)
    i_z = lambda z: l[np.argmin(np.abs(pad[:, 2] - z / DIK))]
    delen.append(("slangklem_boven", klem(i_z(1.286), 0.0130, 0.0077), "staal", 0.00006))

    # Slangklem met wormschroef op de onderste las.
    m = i_z(1.182)
    band = huls(m, 0.0085, [(0, binnen), (0, 0.0066), (0.06, 0.0069), (0.2, 0.0069), (0.24, 0.0066), (0.76, 0.0066), (0.8, 0.0069), (0.94, 0.0069), (1, 0.0066), (1, binnen)],
                vorm=lambda h, f: 1 + 0.02 * np.cos(h - 1))
    i = np.searchsorted(l, m)
    # De schroef zit aan de buitenkant, van het lichaam weg en iets naar voren.
    buiten = np.array([-0.90, -0.42, 0.0])
    buiten = norm(buiten - t[i] * (buiten @ t[i]))
    dwars = np.cross(t[i], buiten)
    huis = [pad[i] + buiten * (0.0068 + dy) + dwars * dx for dx, dy in ((-0.0052, 0.0014), (0.0044, 0.0016))]
    worm = draaivorm(huis[0], huis[1] - huis[0], [(0.0024, 0), (0.0029, 0.0004), (0.0029, 0.0076), (0.0024, 0.0080)], 24)
    kop = draaivorm(huis[1], huis[1] - huis[0], [(0.0018, -0.0002, 0), (0.0018, 0.0010, 0), (0.0031, 0.0011, 1), (0.0031, 0.0032, 1), (0.0026, 0.0036, 0.4), (0.0012, 0.0036, 0),
                                                  (0.0011, 0.0024, 0)], 36, hoekig=6)
    delen.append(("slangklem_worm", koppel(band, worm, kop), "staal_licht", 0.00003))
    staart = np.linspace(-0.2, 1.25, 26)  # de losse tong van de klem staat af
    basis = math.atan2(buiten @ b[i], buiten @ n[i])
    tong = np.array([pad[i] + (0.0073 + 0.0030 * max(k, 0) ** 1.6) * (n[i] * math.cos(basis - 0.75 - k) + b[i] * math.sin(basis - 0.75 - k)) for k in staart])
    naar = norm(tong - pad[i])
    dw = np.linspace(-1, 1, 7)
    boven = np.stack([tong + naar * 0.0003 + t[i] * d * 0.0033 for d in dw])
    onder = np.stack([tong - naar * 0.0002 + t[i] * d * 0.0033 for d in dw])
    delen.append(("slangklem_tong", _dichte_plaat(boven, onder), "staal_licht", 0.0))

    # Tape: schuin gewikkeld over een scheur, met ribbels, plooitjes en een los eindje.
    m0, m1 = i_z(1.206), i_z(1.250)
    kies = np.where((l >= m0) & (l <= m1))[0]
    sg = 56
    h = np.arange(sg) / sg * 2 * math.pi
    f = (l[kies] - m0) / (m1 - m0)
    wikkel = np.mod(f[:, None] * 5.3 - h[None] / (2 * math.pi) + 0.10 * np.sin(h[None] * 2 + f[:, None] * 9), 1)
    p3 = np.stack([np.repeat(l[kies][:, None], sg, 1), 0.006 * np.cos(h)[None].repeat(len(kies), 0), 0.006 * np.sin(h)[None].repeat(len(kies), 0)], -1).reshape(-1, 3)
    kreuk = np.abs(ruis(p3 * np.array([1.0, 1, 1]), 0.0030, 71)).reshape(wikkel.shape)
    s_t = 0.00625 + 0.00062 * (1 - wikkel) + 0.00045 * (1 - kreuk * 2).clip(0, 1) ** 2 + 0.0004 * ruis(p3, 0.009, 72).reshape(wikkel.shape)
    s_t = np.maximum(s_t, 0.0060)
    rijen = pad[kies][:, None] + s_t[..., None] * (n[kies][:, None] * np.cos(h)[None, :, None] + b[kies][:, None] * np.sin(h)[None, :, None])
    kopje = [pad[k][None] + 0.0057 * (n[k][None] * np.cos(h)[:, None] + b[k][None] * np.sin(h)[:, None]) for k in (kies[-1], kies[0])]
    delen.append(("tape", ringen(np.concatenate([rijen, np.array(kopje)]), rond=True), "tape", 0.00005))
    i = kies[int(len(kies) * 0.30)]
    lap = np.linspace(0, 1, 18)
    basis = math.atan2(buiten @ b[i], buiten @ n[i]) + 0.4
    lijn = np.array([pad[i] + t[i] * 0.004 * k + (0.0069 + 0.0030 * k ** 1.8) * (n[i] * math.cos(basis + 0.95 * k) + b[i] * math.sin(basis + 0.95 * k)) for k in lap])
    dw = np.linspace(-1, 1, 9)
    uit = norm(lijn - pad[i])
    krul = 0.0007 * np.sin(lap * 6)
    boven = np.stack([lijn + t[i] * d * 0.0034 * (1 - 0.18 * lap[:, None] * (d + 1)) + uit * (0.0002 + krul * d)[:, None] for d in dw])
    onder = np.stack([lijn + t[i] * d * 0.0034 * (1 - 0.18 * lap[:, None] * (d + 1)) + uit * (-0.0002 + krul * d)[:, None] for d in dw])
    delen.append(("tape_eind", _dichte_plaat(boven, onder), "tape", 0.0))

    # Bovenaan: een gladde huls en een open wartelmoer, waar de aansluiting van de arm in schroeft.
    as_ = t[-1]
    eind = pad[-1]
    delen.append(("huls_boven", klem(tot - 0.0165, 0.0110, 0.0072), "staal", 0.00005))
    moer = [(0.0060, -0.0085, 0), (0.0074, -0.0085, 0), (0.0088, -0.0078, 0.6), (0.0091, -0.0070, 1), (0.0091, -0.0010, 1), (0.0087, -0.0002, 0.5), (0.0078, 0.0, 0)]
    moer += [(0.0072 if k % 2 else 0.0066, -0.0003 - 0.0005 * k, 0) for k in range(9)]  # schroefdraad binnenin
    moer += [(0.0060, -0.0052, 0)]
    delen.append(("wartelmoer_boven", draaivorm(eind, as_, moer, 48, hoekig=6, rond=True), "messing", 0.00004))
    return delen


def bouw_wartel(plek, as_):
    """Wartel op het deksel: voet, zeskant, kraag en een huls waar de slang uit komt."""
    p = np.zeros(3)
    voet = draaivorm(p, as_, [(0.0098, -0.0012), (0.0100, 0.0002), (0.0096, 0.0010), (0.0080, 0.0013), (0.0040, 0.0013)], 40)
    zes = draaivorm(p + as_ * 0.0012, as_, [(0.0088, 0, 1), (0.0092, 0.0006, 1), (0.0092, 0.0046, 1), (0.0088, 0.0054, 0.6), (0.0074, 0.0057, 0), (0.0040, 0.0057, 0)], 48, hoekig=6)
    kraag = [(0.0066, 0.0066, 0), (0.0066, 0.0112), (0.0076, 0.0116), (0.0079, 0.0122), (0.0079, 0.0190), (0.0076, 0.0196), (0.0068, 0.0198), (0.0058, 0.0196), (0.0058, 0.0120), (0.0036, 0.0110), (0.0036, 0.0066)]
    huls = draaivorm(p, as_, [k[:2] for k in kraag], 40, rond=True)
    delen = (("wartel_voet", voet, "roest", 0.00006), ("wartel_moer", zes, "messing", 0.00006), ("wartel_huls", huls, "staal", 0.00005))
    return [(naam, (np.asarray(plek) + punten * DIK, vlakken), mat, ruw) for naam, (punten, vlakken), mat, ruw in delen]


# --- de sigaret --------------------------------------------------------------------------------------------------------------

def bouw_sigaret():
    """Rechte fabriekssigaret van 7 cm en 8 mm: 2 cm filter met kurkkleurig papier, dan wit papier, as en kool.

    De lengteas loopt langs +X, de oorsprong ligt halverwege het filter, op de rand van de lippen."""
    x0, xf, x1 = -0.0100, 0.0100, 0.0520
    seg = 60
    h = np.arange(seg) / seg * 2 * math.pi

    def as_punt(x):
        x = np.asarray(x, float)
        knik = np.log1p(np.exp((x - 0.0215) / 0.0011)) * 0.0011  # een flauwe knik van het zakje, voorbij het filter
        return np.stack([x, 0.012 * knik, -0.045 * knik], -1)

    def straal(x, h):
        deuk = 0.00022 * math.exp(-(((x - 0.0215) / 0.0016) ** 2)) * np.clip(np.sin(h - 0.4), 0, 1) ** 2  # de vouw zelf
        naad = 0.00005 * (np.mod(h - 2.3, 2 * math.pi) < 0.9)
        p = np.stack([np.full(h.shape, x), 0.004 * np.cos(h), 0.004 * np.sin(h)], 1)
        return 0.00398 - deuk + naad + 0.00003 * ruis(p, 0.0050, 81)

    def vorm(x, h, st, plat=True):
        lip = math.exp(-(((x + 0.0030) / 0.0034) ** 2)) if plat else 0.0  # waar de lippen haar vasthouden
        y, z = st * np.cos(h) * (1 + 0.045 * lip), st * np.sin(h) * (1 - 0.10 * lip)
        return as_punt(x) + np.stack([0 * y, y, z], 1)

    def huls(xs, extra, golf=None):
        rijen = []
        for x in xs:
            rij = vorm(x, h, straal(x, h) + extra)
            if golf is not None:
                rij[:, 0] += golf(x)
            rijen.append(rij)
        return rijen
    brand = 0.0008 * ruis1(h, 0.9, 83) + 0.0004 * np.cos(h - 2.0)
    rijen = huls(np.concatenate([np.linspace(xf - 0.0040, 0.0180, 12), np.linspace(0.0190, 0.0245, 14), np.linspace(0.0260, x1, 26)]), 0.0,
                 lambda x: brand * float(glad(x, 0.0470, x1)))
    eind, c = rijen[-1], as_punt(x1)
    rijen += [c + (eind - c) * np.array([1, k, k]) - np.array([d, 0, 0]) for k, d in ((0.955, 0.0001), (0.92, 0.0012), (0.90, 0.0030))]
    delen = [("papier", ringen(np.array(rijen)), "papier")]
    # Kurkkleurig papier over het filter en 4 mm over het witte papier heen, met een scherpe rand.
    buiten = huls(np.concatenate([[x0], np.linspace(x0 + 0.0004, xf - 0.0003, 34), [xf - 0.00005, xf]]), 0.00009)
    buiten[-1] = vorm(xf, h, straal(xf, h) + 0.00003)
    begin, c = buiten[0], as_punt(x0)
    mond = [c + (begin - c) * np.array([1, k, k]) + np.array([d, 0, 0]) for k, d in ((0.90, 0.0012), (0.95, 0.0003), (0.975, 0.0))]
    delen.append(("kurk", ringen(np.array(mond + buiten)), "kurk"))
    # Het filter zelf: vezels, een halve millimeter in de huls.
    rijen = []
    for k in np.linspace(0.05, 1, 9):
        rij = vorm(x0 + 0.0005, h, 0.00368 * k * np.ones(seg))
        rij[:, 0] += 0.00012 * ruis(rij, 0.0006, 86) + 0.0004 * k ** 6
        rijen.append(rij)
    rijen.append(rijen[-1] + np.array([0.0020, 0, 0]))
    delen.append(("filter", ringen(np.array(rijen)), "filter"))
    # As: een ruwe kraag die uit de papierrand komt, met schilfers en een hap eruit.
    seg2 = 56
    h2 = np.arange(seg2) / seg2 * 2 * math.pi
    rijen = []
    for k in np.linspace(0, 1, 20):
        x = x1 - 0.0016 + 0.0064 * k
        p = np.stack([np.full(seg2, x), 0.004 * np.cos(h2), 0.004 * np.sin(h2)], 1)
        ruw = 0.00042 * ruis(p, 0.0019, 91) + 0.00030 * ruis(p, 0.0008, 92)
        hap = 0.0011 * np.clip(ruis(p, 0.0034, 93) - 0.15, 0, 1)
        st = 0.00382 - 0.00035 * k + (ruw - hap) * glad(k, 0.18, 0.45)
        rij = vorm(x, h2, st, False)
        rij[:, 0] += np.interp(h2, h, brand) * 0.9 + 0.0009 * ruis1(h2, 0.45, 94) * glad(k, 0.4, 1)
        rijen.append(rij)
    c = as_punt(x1 + 0.0048)
    rijen += [c + (rijen[-1] - c) * np.array([1, k, k]) - np.array([d, 0, 0]) for k, d in ((0.80, 0.0), (0.70, 0.0008))]
    delen.append(("as", ringen(np.array(rijen)), "as"))
    # Kool: een klonterige punt die in de askraag zit. Het attribuut `gloed` is hoog in de spleten.
    rijen = []
    for k in np.linspace(0.0, 1.0, 26):
        x = x1 + 0.0024 + 0.0050 * math.sin(k * math.pi / 2)
        st = 0.00290 * math.sqrt(max(1 - math.sin(k * math.pi / 2) ** 2.6, 0.004))
        p = np.stack([np.full(48, x), 0.003 * np.cos(np.arange(48) / 48 * 2 * math.pi), 0.003 * np.sin(np.arange(48) / 48 * 2 * math.pi)], 1)
        klont = 0.00048 * np.abs(ruis(p, 0.0016, 95)) + 0.00022 * ruis(p, 0.0007, 96)
        rijen.append(vorm(x, np.arange(48) / 48 * 2 * math.pi, st * (0.88 + klont / 0.0016), False))
    delen.append(("kool", ringen(np.array(rijen)), "kool"))
    return delen


# --- materialen -------------------------------------------------------------------------------------------------------------

METAAL = {  # kleur, kleur van de roest of het vuil, ruwheid, metaal, hoeveel vuil
    "staal": ((0.092, 0.081, 0.067), (0.056, 0.039, 0.026), 0.56, 0.62, 0.50),
    "staal_licht": ((0.080, 0.069, 0.056), (0.042, 0.026, 0.015), 0.46, 0.75, 0.46),
    "ijzer": ((0.108, 0.094, 0.077), (0.060, 0.042, 0.028), 0.54, 0.65, 0.48),
    "blik": ((0.082, 0.071, 0.057), (0.052, 0.036, 0.023), 0.58, 0.60, 0.50),
    "roest": ((0.075, 0.036, 0.018), (0.034, 0.015, 0.008), 0.80, 0.30, 0.55),
    "koper": ((0.300, 0.150, 0.075), (0.070, 0.045, 0.030), 0.42, 0.90, 0.48),
    "sleuf": ((0.006, 0.004, 0.003), (0.003, 0.002, 0.002), 0.75, 0.0, 0.50),
    "messing": ((0.150, 0.098, 0.042), (0.045, 0.028, 0.014), 0.46, 0.85, 0.50),
    "leer": ((0.022, 0.0130, 0.0085), (0.011, 0.0070, 0.0050), 0.62, 0.0, 0.50),
    "rubber": ((0.026, 0.025, 0.024), (0.060, 0.052, 0.043), 0.78, 0.0, 0.40),
    "tape": ((0.090, 0.086, 0.078), (0.040, 0.034, 0.028), 0.62, 0.0, 0.45),
    "papier": ((0.740, 0.720, 0.670), (0.690, 0.660, 0.600), 0.80, 0.0, 0.46),
    "kurk": ((0.520, 0.235, 0.060), (0.400, 0.165, 0.038), 0.62, 0.0, 0.42),
    "filter": ((0.640, 0.560, 0.430), (0.500, 0.400, 0.270), 0.95, 0.0, 0.46),
    "as": ((0.420, 0.405, 0.385), (0.110, 0.102, 0.096), 0.95, 0.0, 0.45),
}


def materiaal(naam):
    vol = "LV01_KB_" + naam
    mat = bpy.data.materials.get(vol)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(vol)
    mat.use_nodes = True
    k, lk = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in k if n.type == "BSDF_PRINCIPLED")
    if naam in ("gloed", "kool"):
        # Kern geelachtig, rand diep oranje, sterkte rond 1: feller verbleekt het onder AgX naar roze.
        attr = k.new("ShaderNodeAttribute")
        attr.attribute_name = "gloed"
        ramp = k.new("ShaderNodeValToRGB")
        e = ramp.color_ramp.elements
        if naam == "gloed":
            e[0].position, e[0].color = 0.0, (0.42, 0.045, 0.0, 1)
            e[1].position, e[1].color = 1.0, (1.0, 0.44, 0.004, 1)
            tussen = e.new(0.45)
            tussen.color = (0.95, 0.17, 0.002, 1)
            sterkte = 0.95
        else:
            e[0].position, e[0].color = 0.25, (0.0, 0.0, 0.0, 1)
            e[1].position, e[1].color = 1.0, (1.0, 0.30, 0.008, 1)
            tussen = e.new(0.60)
            tussen.color = (0.55, 0.045, 0.0, 1)
            sterkte = 0.9
        lk.new(attr.outputs["Fac"], ramp.inputs["Fac"])
        lk.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = sterkte
        bsdf.inputs["Base Color"].default_value = (0.030, 0.008, 0.001, 1) if naam == "gloed" else (0.035, 0.028, 0.025, 1)
        bsdf.inputs["Roughness"].default_value = 0.55 if naam == "gloed" else 0.95
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
        mat.diffuse_color = (1.0, 0.45, 0.05, 1)
        return mat
    kleur, vuil, ruw, metaal, deel = METAAL[naam]
    klein = naam in ("papier", "kurk", "filter", "as")
    coord = k.new("ShaderNodeTexCoord")
    noise = k.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 420.0 if klein else 95.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    ramp = k.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = deel - 0.10
    ramp.color_ramp.elements[1].position = deel + 0.12
    ramp.color_ramp.elements[0].color = (*vuil, 1)
    ramp.color_ramp.elements[1].color = (*kleur, 1)
    lk.new(coord.outputs["Object"], noise.inputs["Vector"])
    lk.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    uit = ramp.outputs["Color"]
    if not klein and naam not in ("rubber", "tape"):  # afgesleten randen
        geo = k.new("ShaderNodeNewGeometry")
        rand = k.new("ShaderNodeMapRange")
        rand.inputs["From Min"].default_value, rand.inputs["From Max"].default_value = 0.520, 0.600
        mix = k.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        blank = {"leer": (0.060, 0.036, 0.022), "sleuf": kleur, "roest": (0.13, 0.065, 0.035), "messing": (0.36, 0.25, 0.11), "koper": (0.42, 0.22, 0.12)}
        mix.inputs["B"].default_value = (*blank.get(naam, (0.270, 0.232, 0.185)), 1)
        lk.new(geo.outputs["Pointiness"], rand.inputs["Value"])
        lk.new(rand.outputs["Result"], mix.inputs["Factor"])
        lk.new(uit, mix.inputs["A"])
        uit = mix.outputs["Result"]
        holte = k.new("ShaderNodeMapRange")
        holte.inputs["From Min"].default_value, holte.inputs["From Max"].default_value = 0.485, 0.40
        laag = k.new("ShaderNodeMix")
        laag.data_type = "RGBA"
        laag.inputs["B"].default_value = (0.020, 0.0110, 0.0055, 1) if naam != "sleuf" else (*vuil, 1)
        lk.new(geo.outputs["Pointiness"], holte.inputs["Value"])
        lk.new(holte.outputs["Result"], laag.inputs["Factor"])
        lk.new(uit, laag.inputs["A"])
        uit = laag.outputs["Result"]
    if naam == "papier":  # nat en bruin bij de mond, geblakerd bij de brandrand
        for grens_a, grens_b, tint in ((0.0488, 0.0515, (0.030, 0.020, 0.014, 1)),):
            sep = k.new("ShaderNodeSeparateXYZ")
            rand = k.new("ShaderNodeMapRange")
            rand.inputs["From Min"].default_value, rand.inputs["From Max"].default_value = grens_a, grens_b
            mix = k.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.inputs["B"].default_value = tint
            lk.new(coord.outputs["Object"], sep.inputs["Vector"])
            lk.new(sep.outputs["X"], rand.inputs["Value"])
            lk.new(rand.outputs["Result"], mix.inputs["Factor"])
            lk.new(uit, mix.inputs["A"])
            uit = mix.outputs["Result"]
    lk.new(uit, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = ruw
    bsdf.inputs["Metallic"].default_value = metaal
    mat.diffuse_color = (*kleur, 1)
    return mat


# --- naar Blender -----------------------------------------------------------------------------------------------------------

def collectie(naam):
    col = bpy.data.collections.get(naam)
    if col is None:
        col = bpy.data.collections.new(naam)
        bpy.context.scene.collection.children.link(col)
    for ob in list(col.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    return col


def zet(naam, punten, vlakken, mat, col, oorsprong=(0, 0, 0), ruw=0.0, zaad=0, scherp=42):
    """Maakt het object, wijst de normalen naar buiten en legt klopwerk en putjes in het oppervlak."""
    import bmesh
    oorsprong = np.asarray(oorsprong, float)
    mesh = bpy.data.meshes.new(naam)
    mesh.from_pydata((np.asarray(punten) - oorsprong).tolist(), [], vlakken)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    if ruw:
        n = len(mesh.vertices)
        p, q = np.empty(n * 3), np.empty(n * 3)
        mesh.vertices.foreach_get("co", p)
        mesh.vertex_normals.foreach_get("vector", q)
        p, q = p.reshape(-1, 3), q.reshape(-1, 3)
        w = p + oorsprong
        putjes = np.clip(ruis(w, 0.0022, zaad + 101) - 0.35, 0, 1) * 1.6
        d = ruw * (1.1 * ruis(w, 0.0065, zaad + 100) + 0.45 * ruis(w, 0.0014, zaad + 102) - putjes)
        mesh.vertices.foreach_set("co", (p + q * d[:, None]).ravel())
        mesh.update()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(scherp))
    mesh.materials.append(materiaal(mat))
    ob = bpy.data.objects.new(naam, mesh)
    ob.location = oorsprong
    col.objects.link(ob)
    return ob


def gloed_attribuut(ob, soort):
    mesh = ob.data
    n = len(mesh.vertices)
    p = np.empty(n * 3)
    mesh.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    if soort == "lamp":  # afstand tot de rand, gemeten in het vlak van het lampje
        q = p - p.mean(0)
        _, _, assen_ = np.linalg.svd(q, full_matrices=False)
        u, v = np.abs(q @ assen_[0]), np.abs(q @ assen_[1])
        hu, hv = u.max(), v.max()
        rand = hv - np.hypot(np.maximum(u - (hu - hv), 0), v)
        w = glad(rand / hv, 0.02, 0.85)
    else:  # kool: gloed in de spleten, meer naar de punt en aan de onderkant
        k = glad(p[:, 0], p[:, 0].min(), p[:, 0].max())
        spleet = 1 - np.clip(np.abs(ruis(p, 0.0016, 95)) * 2.6, 0, 1)
        w = np.clip(spleet * 0.95 + 0.10 * k + 0.34 * ruis(p, 0.0017, 98) - 0.10, 0, 1)
    attr = mesh.attributes.new("gloed", "FLOAT", "POINT")
    attr.data.foreach_set("value", np.asarray(w, np.float32))


def bvh_van(naam):
    ob = bpy.data.objects[naam]
    return BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [p.vertices[:] for p in ob.data.polygons])


def kabel_baan():
    ob = bpy.data.objects["LV01_kabel"]
    p = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])[: 31 * 8]
    return p.reshape(31, 8, 3).mean(1)


def bouw():
    col = collectie(COLLECTIE)
    oorsprong = naar_wereld([[0, KY, KZ]])[0]
    zaad = 0
    for naam, (punten, vlakken), mat, ruw in bouw_kast():
        ob = zet("LV01_K_batterij_" + naam, naar_wereld(vervorm(punten)), vlakken, mat, col, oorsprong, ruw, zaad)
        ob["bone"] = "pelvis"
        if naam in DONKER:
            ob.data.materials.append(materiaal("sleuf"))
            for i in DONKER[naam]:
                ob.data.polygons[i].material_index = 1
        if naam.startswith("lamp_"):
            gloed_attribuut(ob, "lamp")
        zaad += 7
    riem = bvh_van("LV01_riem")
    for naam, (punten, vlakken), mat, ruw in bouw_draagstel(riem):
        punten = punten if naam in ("lussen",) else _rol(np.asarray(punten)) if naam in ("rugplaat", "oornagels") else vervorm(punten)
        ob = zet("LV01_K_batterij_" + naam, naar_wereld(punten), vlakken, mat, col, oorsprong, ruw, zaad)
        ob["bone"] = "pelvis"
        zaad += 7
    # Wartel: staat scheef op het deksel, op de plek waar de kabel in de blockout vertrekt (x = -0,019).
    dak = np.array([[-0.0225, KY + 0.0050, KZ + HZ + O_DEKSEL - 0.0002]])
    plek = naar_wereld(vervorm(dak))[0]
    as_ = norm([0.0, 0.30, 1.0])  # helt mee naar achteren, waar de slang heen gaat
    for naam, (punten, vlakken), mat, ruw in bouw_wartel(plek, as_):
        ob = zet("LV01_K_batterij_" + naam, punten, vlakken, mat, col, oorsprong, ruw, zaad)
        ob["bone"] = "pelvis"
        zaad += 7
    pad, kortste, lengte, bol = slangpad(plek + as_ * 0.0135 * DIK, as_, kabel_baan(), [bvh_van("LV01_hemd"), riem])
    print("slang: kortste weg %.1f mm, lengte %.1f mm, bolling %.1f mm" % (kortste * 1e3, lengte * 1e3, bol * 1e3))
    for naam, (punten, vlakken), mat, ruw in bouw_slang(pad):
        ob = zet("LV01_K_batterij_" + naam, punten, vlakken, mat, col, oorsprong, ruw, zaad)
        ob["bones"] = BOTTEN_SLANG
        zaad += 7
    return col


def bouw_sigaret_object():
    col = collectie(COLLECTIE_SIGARET)
    delen = []
    for naam, (punten, vlakken), mat in bouw_sigaret():
        ob = zet("LV01_K_sigaret_" + naam, punten, vlakken, mat, col, scherp=60)
        gloed_attribuut(ob, "kool") if naam == "kool" else None
        delen.append(ob)
    with bpy.context.temp_override(active_object=delen[0], object=delen[0], selected_objects=delen, selected_editable_objects=delen):
        bpy.ops.object.join()
    ob = delen[0]
    ob.name = ob.data.name = "LV01_K_sigaret"
    ob["bone"] = "head"
    return ob


def meet(col):
    """Driehoeken, open randen, losse punten en de kleinste afstand tot elke blockout-vorm ernaast."""
    import bmesh
    bpy.context.view_layer.update()
    dg = [ob for ob in col.objects if ob.type == "MESH"]
    totaal = 0
    for ob in dg:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        tri = sum(len(f.verts) - 2 for f in bm.faces)
        open_ = sum(1 for e in bm.edges if not e.is_manifold)
        los = sum(1 for v in bm.verts if not v.link_faces)
        bm.free()
        totaal += tri
        print("  %-42s %7d driehoeken, %d open randen, %d losse punten" % (ob.name, tri, open_, los))
    print("  totaal %d driehoeken in %d objecten" % (totaal, len(dg)))
    for buur in ("LV01_romp", "LV01_hemd", "LV01_broek", "LV01_riem", "LV01_schort_borst", "LV01_robot_schouder", "LV01_robot_bovenarm"):
        if buur not in bpy.data.objects:
            continue
        bvh = bvh_van(buur)
        kleinst = []
        for ob in dg:
            d = min(bvh.find_nearest(ob.matrix_world @ v.co)[3] for v in ob.data.vertices)
            kruist = len(bvh.overlap(bvh_van(ob.name))) if d < 0.02 else 0
            kleinst.append((-kruist, d, ob.name[len(col.name) + 1:]))
        kleinst.sort()
        print("  tot %-20s" % buur, "; ".join("%s %.1f mm%s" % (n, d * 1e3, " KRUIST %d vlakken" % -k if k else "") for k, d, n in kleinst[:4]))
    return totaal


# --- controlebeelden ----------------------------------------------------------------------------------------------------------

def foto(pad, zichtbaar, doel, richting, breed, grijs=False, licht="strijk", maat=(900, 900), samples=24):
    """Eén render met een orthografische camera. `richting` wijst van het doel naar de camera, `breed` is in meter."""
    sc = bpy.context.scene
    for ob in bpy.data.objects:
        ob.hide_render = ob.name not in zichtbaar
    tijdelijk = []
    doel, richting = Vector(doel), Vector(richting).normalized()
    cam = bpy.data.objects.new("K_cam", bpy.data.cameras.new("K_cam"))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_start = "ORTHO", breed, 0.001
    cam.location = doel + richting * 1.5
    cam.rotation_euler = (-richting).to_track_quat("-Z", "Y").to_euler()
    tijdelijk.append(cam)
    kijk = cam.rotation_euler.to_matrix()
    # Strijklicht: een harde lamp van opzij, een zwakke vulling. Werkplaats: een warm hoofdlicht en een koele rand.
    if licht == "strijk":
        lampen = [((-1.0, 0.75, 0.35), 3.6, 0.10, (1, 1, 1)), ((0.9, 0.2, 0.6), 0.5, 1.0, (1, 1, 1))]
        wereld_kleur, sterkte = (0.5, 0.5, 0.5), 0.22
    else:
        lampen = [((-0.7, 0.9, 0.8), 4.2, 0.35, (1, 0.90, 0.78)), ((1.0, 0.5, -0.2), 2.6, 0.2, (0.80, 0.90, 1)), ((0.4, -0.3, 1.0), 0.9, 1.2, (1, 0.95, 0.9))]
        wereld_kleur, sterkte = (0.55, 0.50, 0.45), 0.55
    for plek, kracht, hoek, kleur in lampen:
        zon = bpy.data.lights.new("K_zon", "SUN")
        zon.energy, zon.angle, zon.color = kracht, hoek, kleur
        ob = bpy.data.objects.new("K_zon", zon)
        ob.rotation_euler = (-(kijk @ Vector(plek))).to_track_quat("-Z", "Y").to_euler()
        tijdelijk.append(ob)
    for ob in tijdelijk:
        sc.collection.objects.link(ob)
    wereld = bpy.data.worlds.new("K_wereld")
    wereld.use_nodes = True
    achter = next(n for n in wereld.node_tree.nodes if n.type == "BACKGROUND")
    achter.inputs["Color"].default_value = (*wereld_kleur, 1)
    achter.inputs["Strength"].default_value = sterkte
    sc.world = wereld
    laag = bpy.context.view_layer
    if grijs:
        klei = bpy.data.materials.get("K_klei") or bpy.data.materials.new("K_klei")
        klei.use_nodes = True
        b = next(n for n in klei.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
        b.inputs["Roughness"].default_value = 0.55
        laag.material_override = klei
    sc.render.engine, sc.cycles.device = "CYCLES", "CPU"
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold, sc.cycles.max_bounces = True, 0.05, 4
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard" if grijs else "AgX"
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *maat, 100
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
    sc.render.filepath = pad
    bpy.ops.render.render(write_still=True)
    laag.material_override = None
    for ob in tijdelijk:
        bpy.data.objects.remove(ob, do_unlink=True)


def _lees(pad, uitsnede=None, hoogte=900):
    beeld = bpy.data.images.load(pad, check_existing=False)
    b, h = beeld.size
    p = np.empty(b * h * 4, np.float32)
    beeld.pixels.foreach_get(p)
    bpy.data.images.remove(beeld)
    p = p.reshape(h, b, 4)[::-1, :, :3]
    if uitsnede:
        x0, y0, x1, y1 = uitsnede
        p = p[y0:y1, x0:x1]
    h, b = p.shape[:2]
    breed = int(b * hoogte / h)
    y, x = np.linspace(0, h - 1, hoogte), np.linspace(0, b - 1, breed)
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    y1, x1 = np.minimum(y0 + 1, h - 1), np.minimum(x0 + 1, b - 1)
    fy, fx = (y - y0)[:, None, None], (x - x0)[None, :, None]
    return (p[y0][:, x0] * (1 - fx) + p[y0][:, x1] * fx) * (1 - fy) + (p[y1][:, x0] * (1 - fx) + p[y1][:, x1] * fx) * fy


def naast(pad, *panelen):
    p = np.concatenate(panelen, 1)
    h, b = p.shape[:2]
    vol = np.ones((h, b, 4), np.float32)
    vol[..., :3] = p
    beeld = bpy.data.images.new("K_naast", b, h, alpha=False)
    beeld.pixels.foreach_set(vol[::-1].ravel())
    beeld.filepath_raw, beeld.file_format = pad, "PNG"
    beeld.save()
    bpy.data.images.remove(beeld)


def beelden(werk, keuze=None):
    uit, ref = os.path.join(werk, "uit", "batterij"), os.path.join(werk, "ref")
    os.makedirs(uit, exist_ok=True)
    doe = lambda naam: keuze is None or naam in keuze
    bpy.ops.wm.open_mainfile(filepath=os.path.join(werk, "uit", "batterij.blend"))
    eigen = {ob.name for ob in bpy.data.collections[COLLECTIE].objects}
    kleren = eigen | {"LV01_broek", "LV01_riem", "LV01_hemd", "LV01_schort_borst"}
    mid = naar_wereld([[0, KY, 0.006]])[0]
    kast_as = lambda x, y, z: naar_wereld([[x, y, z]])[0] - naar_wereld([[0, 0, 0]])[0]
    voor, opzij, drie = kast_as(0, -1, 0.03), kast_as(1, -0.12, 0.05), kast_as(0.62, -1, 0.42)
    links = kast_as(-0.75, -1, 0.12)
    tmp = os.path.join(uit, "_tmp.png")
    r_voor, r_drie = os.path.join(ref, "met-schort", "Right-Front.png"), os.path.join(ref, "zonder-schort", "Front.png")
    r_opzij = os.path.join(ref, "zonder-schort", "Right.png")
    for naam, richting, breed, bron, vak in (("voor", voor, 0.180, r_voor, (365, 580, 500, 715)), ("opzij", opzij, 0.180, r_drie, (345, 565, 480, 700)),
                                             ("driekwart", drie, 0.190, r_drie, (345, 565, 480, 700)), ("links", links, 0.180, r_opzij, (485, 565, 620, 700))):
        if doe("grijs_" + naam):
            foto(tmp, eigen, mid, richting, breed, grijs=True)
            naast(os.path.join(uit, "grijs_%s.png" % naam), _lees(tmp), _lees(bron, vak))
        if doe("kleur_" + naam):
            foto(tmp, eigen, mid, richting, breed, licht="werkplaats")
            naast(os.path.join(uit, "kleur_%s.png" % naam), _lees(tmp), _lees(bron, vak))
    if doe("omgeving"):  # met broek, riem en hemd van de blockout, zoals in de referentie van voren en van rechts
        panelen = []
        for richting, doel, vak in (((0, -1, 0), (-0.115, 0, 1.19), (305, 330, 505, 730)), ((-1, 0, 0), (0, -0.045, 1.19), (400, 330, 600, 730))):
            foto(tmp, kleren, doel, richting, 0.488, licht="werkplaats", maat=(500, 1000))
            panelen += [_lees(tmp, hoogte=1000), _lees(r_drie if richting[1] else r_opzij, vak, 1000)]
        naast(os.path.join(uit, "omgeving.png"), *panelen)
    if doe("slang"):
        panelen = []
        for grijs, doel in ((True, (-0.150, -0.030, 1.225)), (False, (-0.150, -0.030, 1.225)), (True, (-0.170, 0.030, 1.335))):
            foto(tmp, eigen, doel, (-0.8, -0.6, 0.35), 0.13, grijs=grijs, licht="strijk" if grijs else "werkplaats", maat=(600, 900))
            panelen.append(_lees(tmp))
        naast(os.path.join(uit, "slang.png"), *panelen)
    if doe("paneel"):
        import toon
        import silhouet
        import json
        cijfers = {}
        for beeld in ("A_voor", "A_rechts"):
            for col in ("LV01_blockout", "samen"):
                if col == "samen":  # het ruwe model met deze batterij en slang in de plaats van de oude
                    s = bpy.data.collections.new("samen")
                    bpy.context.scene.collection.children.link(s)
                    oud = {"LV01_batterij", "LV01_kabel", "LV01_schort_rok"}  # het rokdeel staat in LV01_blockout uitgevinkt
                    for ob in list(bpy.data.collections["LV01_blockout"].all_objects) + list(bpy.data.collections[COLLECTIE].objects):
                        if ob.name not in oud:
                            s.objects.link(ob)
                    c = toon.paneel(beeld, "samen", os.path.join(uit, "paneel_%s.jpg" % beeld), armature="Armature")
                else:
                    c = silhouet.vergelijk(beeld, col, tmp)
                m = silhouet.masker_model(beeld, col, silhouet.bord.HOOGTE, tmp)
                mref = silhouet.masker_referentie(beeld)
                schaal, _, _, midden, onder, *_ = silhouet._vlak(beeld, silhouet.bord.HOOGTE)
                rij = lambda z: int(round(onder - z / schaal))
                kol = lambda u: int(round(midden + u / schaal))
                kant = (kol(-0.21), kol(0.0)) if beeld == "A_voor" else (0, m.shape[1])
                band = lambda x, z0, z1: x[rij(z1):rij(z0), kant[0]:kant[1]]
                cijfers["%s %s" % (beeld, col)] = {"alles": c["iou_alles"], "kast 0,96-1,13": round(silhouet._iou(band(mref, 0.96, 1.13), band(m, 0.96, 1.13)), 3),
                                                   "slang 1,13-1,37": round(silhouet._iou(band(mref, 1.13, 1.37), band(m, 1.13, 1.37)), 3)}
            bpy.data.collections.remove(bpy.data.collections["samen"])
            for rest in ("_overlay_masker.png",):
                os.remove(os.path.join(uit, "paneel_%s%s" % (beeld, rest)))
        with open(os.path.join(uit, "cijfers.json"), "w") as f:
            json.dump(cijfers, f, indent=1)
        for k, v in cijfers.items():
            print("  IoU", k, v)
    if doe("sigaret"):
        bpy.ops.wm.open_mainfile(filepath=os.path.join(werk, "uit", "sigaret.blend"))
        panelen = []
        for grijs in (True, False):
            for richting in ((0.05, -1, 0.1), (0.75, -0.8, 0.45)):
                foto(tmp, {"LV01_K_sigaret"}, (0.0255, 0, -0.001), richting, 0.080, grijs=grijs, licht="strijk" if grijs else "werkplaats", maat=(1000, 420))
                panelen.append(_lees(tmp, hoogte=420))
        boven = np.concatenate(panelen[:2], 1), np.concatenate(panelen[2:], 1)
        naast(os.path.join(uit, "sigaret.png"), np.concatenate(boven, 0))
        foto(tmp, {"LV01_K_sigaret"}, (0.053, 0, -0.002), (0.75, -0.8, 0.45), 0.022, licht="werkplaats", maat=(700, 700))
        a = _lees(tmp, hoogte=700)
        foto(tmp, {"LV01_K_sigaret"}, (-0.004, 0, 0), (-0.8, -0.8, 0.45), 0.022, licht="werkplaats", maat=(700, 700))
        naast(os.path.join(uit, "sigaret_punten.png"), a, _lees(tmp, hoogte=700), _lees(os.path.join(ref, "met-schort", "Front.png"), (460, 166, 512, 206), 700))
    for rest in ("_tmp.png", "_tmp_masker.png"):
        if os.path.isfile(os.path.join(uit, rest)):
            os.remove(os.path.join(uit, rest))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    werk = os.path.abspath(args[0]) if args else os.getcwd()
    wat = args[1] if len(args) > 1 else "alles"
    uit = os.path.join(werk, "uit")
    os.makedirs(uit, exist_ok=True)
    pad = os.path.join(uit, "batterij.blend")
    pad_sigaret = os.path.join(uit, "sigaret.blend")
    if wat in ("alles", "bouw"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        ob = bouw_sigaret_object()
        print("sigaret: maten", tuple(round(d * 1e3, 1) for d in ob.dimensions), "mm")
        meet(bpy.data.collections[COLLECTIE_SIGARET])
        bpy.ops.wm.save_as_mainfile(filepath=pad_sigaret, compress=True)
        bpy.ops.wm.open_mainfile(filepath=os.path.join(werk, "basis.blend"))
        col = bouw()
        meet(col)
        bpy.ops.wm.save_as_mainfile(filepath=pad, compress=True)
    if wat not in ("bouw",):
        beelden(werk, None if wat in ("alles", "beelden") else wat.split(","))


if __name__ == "__main__":
    main()
