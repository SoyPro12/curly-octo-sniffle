"""Bouwt het hoge model van het hoofd van het level 1-personage: huid met hals tot onder de sleutelbeenderen, en twee ogen.

De vorm is een afstandsveld op een raster. Eerst de schedel met het gezicht als één oppervlak door gemeten punten, dan de
hals en de borst, dan neus, ogen, lippen en oren, en daarna de spieren, vetkussens, pezen en plooien als streken op het
veld (zoals een penseel in een sculptprogramma, maar herhaalbaar). Blender maakt er met OpenVDB één gesloten mesh van.

Alles staat in centimeter in de ruimte van de referentiebeelden (x opzij, y naar achter, z boven de vloer; hij kijkt naar
-Y). Pas bij het maken van de mesh gaat het naar meter en naar Manny's gewrichten. Het rekenwerk vraagt alleen numpy.

Gebruik in Blender:
    import hoofd
    hoofd.bouw()                      # collectie LV01_hoofd_hoog
    hoofd.bouw(asymmetrie=False)      # de zuiver symmetrische basis
"""

import math

import numpy as np

COLLECTIE = "LV01_hoofd_hoog"
VOXEL = 0.077  # cm
GRENZEN = ((0.0, 10.2), (-17.4, 9.6), (142.6, 182.4))  # de helft met x >= 0; de andere helft is het spiegelbeeld

# ---------------------------------------------------------------------------------------------------------------------
# Maten (cm, referentieruimte). Hoogten en breedten uit Front.png, diepten uit het gemiddelde van Right.png en Left.png,
# verhoudingen in het gezicht uit de close-up LV01-gezicht.png.

OOG = np.array([3.15, -11.15, 170.35])
OOG_R = 1.20
MIDDEN = np.array([0.0, -3.5, 169.5])  # het schedeloppervlak is van hieruit in elke richting één keer te raken

SCHEDEL = [
    # middellijn, van de kruin over het gezicht naar onder de kin
    (0, -2.0, 181.0), (0, -7.0, 180.3), (0, -10.6, 178.4), (0, -12.5, 175.9), (0, -13.3, 173.9), (0, -13.7, 172.2),
    (0, -12.9, 170.2), (0, -12.4, 167.8), (0, -12.5, 165.6), (0, -13.1, 164.2), (0, -13.1, 163.0), (0, -12.9, 161.9),
    (0, -13.3, 160.6), (0, -12.2, 159.5), (0, -8.8, 159.3), (0, -4.5, 159.0),
    # middellijn achter
    (0, 2.4, 179.9), (0, 4.8, 177.0), (0, 5.9, 173.0), (0, 5.3, 169.0), (0, 3.4, 165.8), (0, 0.5, 162.5),
    # voorhoofd en kruin
    (2.4, -12.2, 175.9), (4.2, -10.9, 176.0), (2.4, -10.1, 178.3), (4.4, -8.3, 178.0), (3.4, -2.5, 180.2), (5.6, -2.5, 178.2),
    (5.5, -8.9, 175.2), (3.0, -12.9, 173.4), (4.9, -11.0, 173.4),
    # slaap: de ingevallen kuil achter de rand van het voorhoofd
    (5.9, -8.4, 172.9), (6.2, -6.4, 172.4), (6.6, -5.0, 174.4), (6.5, -3.4, 171.0),
    # zijkant en achterkant van de schedel
    (7.0, -1.0, 175.2), (7.0, 1.0, 172.0), (6.2, 3.4, 173.0), (3.9, 5.1, 173.0), (6.3, 0.8, 168.6), (4.4, 3.6, 168.4),
    (3.6, 2.6, 165.4), (5.9, 1.4, 177.0), (3.4, 3.8, 177.2),
    # oogkas en wenkbrauwrand
    (2.9, -13.0, 172.0), (5.0, -11.4, 171.8), (5.75, -9.7, 170.3), (3.2, -11.6, 170.3), (1.6, -12.3, 170.0),
    # jukbeen en jukboog
    (4.5, -11.2, 168.2), (5.8, -9.5, 168.4), (6.5, -7.2, 168.8), (6.75, -4.6, 169.2),
    # bovenkaak en wang
    (2.5, -12.0, 167.6), (2.6, -12.1, 165.5), (4.3, -10.5, 165.5), (5.0, -8.5, 165.4), (5.45, -5.8, 165.6),
    # mond en kin
    (1.6, -12.95, 163.0), (2.9, -11.7, 163.0), (3.9, -10.1, 162.9), (4.6, -7.8, 162.9), (1.5, -12.9, 160.8),
    # kaakhoek en kaaklijn
    (5.3, -3.6, 163.2), (5.85, -3.0, 165.8), (4.5, -5.6, 161.5), (3.2, -8.6, 160.4), (2.1, -11.0, 159.8),
    (3.2, -7.0, 159.4), (1.6, -9.4, 159.2), (4.2, -4.0, 160.4),
]

# hoogte: (halve breedte, voorkant y, achterkant y)
HALS = [
    (146, 6.6, -4.4, 7.4), (149, 6.3, -4.6, 7.4), (151, 6.0, -5.0, 7.0), (154, 5.1, -5.4, 6.4), (157, 4.6, -6.0, 5.6),
    (160, 4.35, -6.7, 4.8), (163, 4.4, -7.0, 4.4), (167, 4.8, -6.6, 4.6), (170, 4.0, -5.0, 3.5),
]


# ---------------------------------------------------------------------------------------------------------------------
# Gereedschap

def _zacht(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _vloei(a, b, k):
    """Vereniging van twee velden met een afgeronde overgang van ongeveer k centimeter."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * h * k / 6


def _kromme(punten, n=8):
    """Catmull-Rom door de punten; elk punt mag extra waarden (straal, sterkte) meedragen."""
    p = np.asarray(punten, dtype=np.float32)
    if len(p) < 3:
        return p
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    uit = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            uit.append(0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t * t
                              + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    uit.append(p[-1])
    return np.asarray(uit, dtype=np.float32)


class Veld:
    """Een afstandsveld op een regelmatig raster (negatief is binnen), met penselen die alleen hun omgeving rekenen."""

    def __init__(self, stap, grenzen=GRENZEN):
        self.stap = stap
        self.as_ = [np.arange(a, b + stap, stap, dtype=np.float32) for a, b in grenzen]
        self.d = np.full([len(a) for a in self.as_], 9.0, dtype=np.float32)

    def blok(self, laag=None, hoog=None):
        """Uitsnede van het raster rond een doos: (index, x, y, z), of None als er niets in valt."""
        if laag is None:
            laag, hoog = [-1e9] * 3, [1e9] * 3
        idx, co = [], []
        for i, a in enumerate(self.as_):
            s, e = np.searchsorted(a, laag[i]), np.searchsorted(a, hoog[i])
            if e <= s:
                return None
            idx.append(slice(s, e))
            co.append(a[s:e].reshape([-1 if j == i else 1 for j in range(3)]))
        return tuple(idx), co[0], co[1], co[2]

    def genormeerd(self, d):
        """Deelt door de helling, zodat de waarden dicht bij het oppervlak echte afstanden zijn."""
        g = np.gradient(d, self.stap)
        return d / np.clip(np.sqrt(sum(a * a for a in g)), 0.5, 6.0)

    # -- vormen toevoegen of weghalen ---------------------------------------------------------------------------------

    def _meng(self, i, w, k, af):
        if af:
            self.d[i] = -_vloei(-self.d[i], w, k)
        else:
            self.d[i] = _vloei(self.d[i], w, k)

    def bol(self, c, r, k=0.3, draai=None, af=False):
        """Ellipsoïde met stralen r; `draai` is een 3x3-matrix met de assen als rijen."""
        c, r = np.asarray(c, np.float32), np.broadcast_to(np.asarray(r, np.float32), 3)
        m = float(r.max()) + k + 0.3
        blok = self.blok(c - m, c + m)
        if blok is None:
            return
        i, x, y, z = blok
        self._meng(i, _ellipsoide(x - c[0], y - c[1], z - c[2], r, draai), k, af)

    def buis(self, punten, k=0.3, af=False, n=6):
        """Buis langs een kromme door punten (x, y, z, straal)."""
        p = _kromme(punten, n)
        m = float(p[:, 3].max()) + k + 0.3
        blok = self.blok(p[:, :3].min(0) - m, p[:, :3].max(0) + m)
        if blok is None:
            return
        i, x, y, z = blok
        beste = np.full(self.d[i].shape, 9.0, np.float32)
        for a, b in zip(p[:-1], p[1:]):
            r2, t = _segment(x, y, z, a, b)
            np.minimum(beste, np.sqrt(r2) - (a[3] + (b[3] - a[3]) * t), out=beste)
        self._meng(i, beste, k, af)

    # -- penselen: verschuiven het oppervlak langs zijn normaal --------------------------------------------------------

    def bult(self, c, r, hoogte, draai=None):
        """Zachte bult (of kuil bij een negatieve hoogte) met bereik r, een getal of drie."""
        c, r = np.asarray(c, np.float32), np.broadcast_to(np.asarray(r, np.float32), 3)
        blok = self.blok(c - r.max(), c + r.max())
        if blok is None:
            return
        i, x, y, z = blok
        v = [x - c[0], y - c[1], z - c[2]]
        if draai is not None:
            v = [a[0] * v[0] + a[1] * v[1] + a[2] * v[2] for a in np.asarray(draai, np.float32)]
        q = np.minimum(sum((a / b) ** 2 for a, b in zip(v, r)), 1)
        self.d[i] -= hoogte * (1 - q) ** 2

    def _waarde(self, p):
        """Het veld op losse punten, trilineair."""
        q = [np.clip((p[:, i] - self.as_[i][0]) / self.stap, 0, len(self.as_[i]) - 1.001) for i in range(3)]
        i = [a.astype(int) for a in q]
        f = [a - b for a, b in zip(q, i)]
        uit = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
                    uit = uit + w * self.d[i[0] + a, i[1] + b, i[2] + c]
        return uit

    def _op_huid(self, p):
        """Legt punten op het oppervlak (hoogstens 1,2 cm ver), zodat een streek overal even diep werkt."""
        q, h = p.astype(float).copy(), self.stap
        for _ in range(4):
            d = self._waarde(q)
            g = np.stack([self._waarde(np.abs(q + e * h) if i == 0 else q + e * h) - self._waarde(np.abs(q - e * h) if i == 0 else q - e * h)
                          for i, e in enumerate(np.eye(3))], 1)
            g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-6
            q -= g * np.clip(d, -0.4, 0.4)[:, None] * 0.9
        v = q - p
        q = p + v * np.minimum(1, 1.2 / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-6))
        q[p[:, 0] < 0.02, 0] = 0
        return q

    def streek(self, punten, scherp=0.0, n=8, leg=True):
        """Rug (positief) of groef (negatief) langs een kromme door punten (x, y, z, bereik, hoogte).

        `scherp` 0 geeft een ronde doorsnede, 1 een vouw met een knik in het midden."""
        p = _kromme(punten, n)
        # De uiteinden lopen uit, behalve op de middellijn: daar gaat de streek in zijn spiegelbeeld over.
        s = np.linspace(0, 1, len(p))
        for eind, buur, afstand in ((p[0], p[1], s), (p[-1], p[-2], 1 - s)):
            if abs(eind[0]) > 0.02 or abs(eind[0] - buur[0]) < abs(eind[2] - buur[2]) + abs(eind[1] - buur[1]):
                p[:, 4] *= _zacht(afstand / 0.22)
        if leg:
            p[:, :3] = self._op_huid(p[:, :3])
        m = float(p[:, 3].max())
        blok = self.blok(p[:, :3].min(0) - m, p[:, :3].max(0) + m)
        if blok is None:
            return
        i, x, y, z = blok
        beste = np.full(self.d[i].shape, 1.0, np.float32)
        som, gewicht = np.zeros_like(beste), np.zeros_like(beste)
        for a, b in zip(p[:-1], p[1:]):
            r2, t = _segment(x, y, z, a, b)
            q = np.sqrt(r2) / np.maximum(a[3] + (b[3] - a[3]) * t, 0.02)
            np.minimum(beste, q, out=beste)
            w = (q * q + 0.12) ** -3  # gewogen over de stukken, zodat de hoogte nergens verspringt
            som += w * (a[4] + (b[4] - a[4]) * t)
            gewicht += w
        rond = (1 - beste ** 2) ** 2
        self.d[i] -= som / gewicht * (rond if not scherp else rond * (1 - scherp) + (1 - beste) ** 2 * scherp)


def _segment(x, y, z, a, b):
    d = b[:3] - a[:3]
    t = ((x - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / max(float(d @ d), 1e-9)
    t = np.clip(t, 0, 1)
    return (x - a[0] - d[0] * t) ** 2 + (y - a[1] - d[1] * t) ** 2 + (z - a[2] - d[2] * t) ** 2, t


def _ellipsoide(dx, dy, dz, r, draai=None):
    if draai is not None:
        m = np.asarray(draai, np.float32)
        dx, dy, dz = (a[0] * dx + a[1] * dy + a[2] * dz for a in m)
    k0 = np.sqrt((dx / r[0]) ** 2 + (dy / r[1]) ** 2 + (dz / r[2]) ** 2)
    k1 = np.sqrt((dx / r[0] ** 2) ** 2 + (dy / r[1] ** 2) ** 2 + (dz / r[2] ** 2) ** 2)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def _draai(as_, graden):
    a, (x, y, z) = math.radians(graden), np.asarray(as_, float) / np.linalg.norm(as_)
    c, s, t = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y], [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
                     [t * x * z - s * y, t * y * z + s * x, t * z * z + c]]).T


# ---------------------------------------------------------------------------------------------------------------------
# De grote vormen

def _schedel(v):
    """Een glad oppervlak door de punten van SCHEDEL: de straal vanuit MIDDEN als functie van de richting."""
    p = np.array(SCHEDEL, float)
    p = np.vstack([p, p[p[:, 0] > 0] * (-1, 1, 1)]) - MIDDEN
    r = np.linalg.norm(p, axis=1)
    u = p / r[:, None]

    def kern(a, b):
        return np.sqrt(np.maximum(((a[:, None] - b[None]) ** 2).sum(-1), 0)) ** 3
    n = len(u)
    m = np.zeros((n + 4, n + 4))
    m[:n, :n] = kern(u, u) + np.eye(n) * 2e-4
    m[:n, n:n + 3], m[:n, n + 3] = u, 1
    m[n:, :n] = m[:n, n:].T
    w = np.linalg.solve(m, np.r_[r, np.zeros(4)])
    # Tabel over azimut (0 naar achter tot pi naar voren) en elevatie.
    az, el = np.linspace(0, math.pi, 361), np.linspace(-math.pi / 2, math.pi / 2, 361)
    a, e = np.meshgrid(az, el, indexing="ij")
    q = np.stack([np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), np.sin(e)], -1).reshape(-1, 3)
    t = np.concatenate([kern(s, u) @ w[:n] + s @ w[n:n + 3] + w[n + 3] for s in np.array_split(q, 40)]).reshape(361, 361)
    t = t.astype(np.float32)
    _, x, y, z = v.blok()
    dx, dy, dz = x - MIDDEN[0], y - MIDDEN[1], z - MIDDEN[2]
    vlak = np.sqrt(dx * dx + dy * dy)
    fa = np.arctan2(dx, dy) / math.pi * 360
    fe = (np.arctan2(dz, vlak) / math.pi + 0.5) * 360
    ia, ie = np.clip(fa.astype(np.int32), 0, 359), np.clip(fe.astype(np.int32), 0, 359)
    ta, te = fa - ia, fe - ie
    straal = ((t[ia, ie] * (1 - te) + t[ia, ie + 1] * te) * (1 - ta) + (t[ia + 1, ie] * (1 - te) + t[ia + 1, ie + 1] * te) * ta)
    return v.genormeerd(np.sqrt(vlak * vlak + dz * dz) - straal)


def _doorsneden(v, tabel, macht):
    """Veld van een stapel horizontale superellipsen (halve breedte, voorkant, achterkant per hoogte)."""
    _, x, y, z = v.blok()
    k = list(zip(*tabel))
    zz = z.ravel()
    fijn = np.arange(zz[0] - 3, zz[-1] + 3, 0.1)
    w = np.exp(-0.5 * (np.arange(-20, 21) * 0.1 / 0.7) ** 2)
    glad = [np.convolve(np.pad(np.interp(fijn, k[0], c), 20, mode="edge"), w / w.sum(), "valid") for c in k[1:]]
    hw, yf, yb = (np.interp(zz, fijn, c).astype(np.float32).reshape(1, 1, -1) for c in glad)
    c, b = (yf + yb) / 2, (yb - yf) / 2
    px, py = np.abs(x) / hw, np.abs(y - c) / b
    q = np.maximum((px ** macht + py ** macht) ** (1 / macht), 1e-3)
    g = q ** (1 - macht) * np.sqrt((px ** (macht - 1) / hw) ** 2 + (py ** (macht - 1) / b) ** 2)
    d = (q - 1) / np.maximum(g, 1e-2)
    return v.genormeerd(np.maximum(d, z - k[0][-1]))


def _romptabel():
    """De romp van het ruwe model, zodat hals en borst er zonder sprong op aansluiten."""
    import blockout
    uit = []
    for z, hw, yf, yb in blockout.ROMP:
        krimp = 0.6 * (1 - float(_zacht(np.float64((z - 150.0) / 4.0))))
        uit.append((z, hw - krimp, yf + krimp, yb - krimp))
    return uit + [(159, 4.3, -4.4, 5.0), (162, 3.0, -3.0, 3.5), (174, 1.5, -2.5, 1.0)]


# ---------------------------------------------------------------------------------------------------------------------
# De onderdelen

# hoogte: (halve breedte op de wang, y van de neusrug, y van de voet)
NEUSRUG = [(165.9, 1.05, -14.6, -12.0), (166.6, 1.32, -15.15, -12.0), (167.3, 1.36, -15.08, -12.0), (168.2, 1.34, -14.72, -12.0),
           (169.2, 1.16, -14.28, -12.0), (170.2, 0.84, -13.62, -12.1), (170.9, 0.80, -13.45, -12.3), (171.8, 0.9, -13.6, -12.6),
           (172.8, 0.8, -13.0, -12.6)]


def _neus(v):
    # rug: een smalle, benige wig met een lichte bult, tot in de neuswortel
    i, x, y, z = v.blok((-1, -17.4, 165.3), (3.2, -10.5, 173.2))
    k = np.array(NEUSRUG).T
    hw, yf, yb = (np.interp(z, k[0], a).astype(np.float32) for a in k[1:])
    px, py = np.abs(x) / hw, np.maximum(yb - y, 0) / (yb - yf)
    q = np.maximum((px ** 2.1 + py ** 2.1) ** (1 / 2.1), 1e-3)
    d = (q - 1) * np.sqrt(x * x + (yb - y) ** 2 + 0.05) / q * 0.9
    d = np.maximum(d, np.maximum(166.05 - z, z - 172.6))
    v._meng(i, d, 0.7, False)
    # punt, tussenschot en neusvleugels
    v.bol((0, -14.62, 166.60), (1.05, 0.98, 0.95), 0.9)
    v.bol((0.42, -14.85, 166.38), (0.56, 0.56, 0.52), 0.6)
    v.bol((0, -13.7, 166.15), (0.70, 1.3, 0.52), 0.5)
    v.bol((0, -12.9, 166.0), (0.45, 0.8, 0.42), 0.6)
    v.bol((1.02, -13.7, 166.65), (0.66, 1.0, 0.52), 0.6, _draai((0, 0, 1), -18))
    v.bol((1.30, -13.35, 166.52), (0.38, 1.10, 0.74), 0.95, _draai((0, 0, 1), -14))
    # neusgaten, van voren net te zien
    v.bol((0.98, -13.95, 165.86), (0.30, 0.62, 0.40), 0.14, _draai((0, 0, 1), -16), af=True)
    v.bol((0.85, -13.5, 166.25), (0.26, 0.42, 0.45), 0.12, af=True)
    # groef tussen punt en vleugel, en boven en achter de vleugel
    v.streek([(0.98, -14.75, 165.9, 0.40, -0.08), (1.05, -14.65, 166.5, 0.45, -0.07), (1.30, -14.2, 167.05, 0.5, -0.06),
              (1.75, -13.3, 167.15, 0.5, -0.08), (1.98, -12.7, 166.6, 0.5, -0.12), (1.8, -12.6, 165.7, 0.4, -0.08)], 0.4)


def _lidrand(x):
    """Hoogte van de bovenste en onderste ooglidrand bij een x, tegenover de oogbol."""
    t = np.clip((x - (OOG[0] - 1.34)) / 2.72, 0, 1)
    # binnenhoek laag, bovenrand afgeplat door de huidplooi, buitenhoek iets hoger dan de binnenhoek
    hoek = OOG[2] - 0.22 + 0.16 * t
    boven = hoek + 0.29 * (np.maximum(np.sin(math.pi * t ** 0.85), 0) ** 0.6)
    onder = hoek - 0.33 * (np.maximum(np.sin(math.pi * t ** 1.10), 0) ** 0.8)
    return boven, onder


def _oog(v):
    c = OOG
    # Het weefsel in de oogkas en de leden als een schil om de bol.
    v.bol(c + (0, 0.05, 0), OOG_R + 0.25, 0.45)
    # traanheuvel en buitenhoek vullen
    v.bol(c + (-1.35, -0.25, -0.2), (0.45, 0.4, 0.4), 0.4)
    v.bol(c + (1.40, 0.25, -0.1), (0.45, 0.5, 0.45), 0.4)
    # bovenste plooi: de huid onder de wenkbrauw hangt over het bovenlid, het zwaarst aan de buitenkant
    v.buis([(*(c + p), r) for p, r in (((-0.6, -1.20, 1.25), 0.35), ((0.5, -1.15, 1.38), 0.48), ((1.5, -0.55, 1.18), 0.52),
                                           ((2.3, 0.55, 0.85), 0.40))], 0.7)
    v.buis([(*(c + p), r) for p, r in (((-1.55, -1.00, 0.52), 0.20), ((-0.6, -1.30, 0.74), 0.33), ((0.5, -1.28, 0.78), 0.40),
                                           ((1.4, -0.76, 0.54), 0.41), ((2.05, 0.10, 0.24), 0.30), ((2.6, 1.45, -0.30), 0.06))], 0.5)
    # de zak onder het oog
    v.bol(c + (0.0, -0.58, -1.15), (1.45, 0.74, 0.88), 0.9, _draai((0, 0, 1), 20))


def _oog_open(v):
    """Snijdt de oogspleet open en haalt de ruimte voor de oogbol uit de kop."""
    c = OOG
    i, x, y, z = v.blok(c - (1.9, 1.9, 1.6), c + (1.9, 1.5, 1.6))
    boven, onder = _lidrand(x)
    spleet = np.maximum(z - boven, onder - z)
    spleet = np.maximum(spleet, np.abs(x - c[0]) - 1.45)
    spleet = np.maximum(spleet, y - c[1] - 0.1)
    bol = np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - (OOG_R + 0.012)
    d = v.d[i]
    d = -_vloei(-d, spleet, 0.09)
    v.d[i] = np.maximum(d, -bol)


def _mond(v):
    y0 = -13.3
    # vlezige ring rond de mond, dunne lippen
    v.streek([(0, y0, 164.6, 1.6, 0.18), (1.6, -12.7, 164.3, 1.4, 0.14), (2.7, -11.8, 163.4, 1.1, 0.05)])
    v.buis([(0, y0 + 0.08, 163.36, 0.24), (0.4, y0 + 0.06, 163.42, 0.25), (1.0, y0 + 0.22, 163.33, 0.21), (1.65, y0 + 0.62, 163.12, 0.12)], 0.6)
    v.buis([(0, y0 + 0.10, 162.46, 0.47), (0.7, y0 + 0.15, 162.47, 0.44), (1.25, y0 + 0.42, 162.58, 0.32), (1.7, y0 + 0.75, 162.75, 0.14)], 0.55)
    # lippenlijn: een echte vouw, met de hoeken omlaag
    v.streek([(0, y0 - 0.36, 162.96, 0.32, -0.32), (0.45, y0 - 0.33, 163.03, 0.32, -0.32), (1.1, y0 - 0.10, 163.00, 0.32, -0.32),
              (1.7, y0 + 0.32, 162.90, 0.36, -0.32), (2.1, y0 + 0.64, 162.74, 0.42, -0.26), (2.35, -12.1, 162.45, 0.4, 0)], 0.85)
    # filtrum, de groef onder de onderlip en de kinknobbel
    v.streek([(0, -13.3, 165.2, 0.42, -0.08), (0, -13.4, 163.9, 0.42, -0.07)])
    v.streek([(0, -12.95, 161.7, 0.85, -0.20), (1.2, -12.6, 161.7, 0.8, -0.14), (2.0, -12.0, 161.6, 0.6, -0.03)])
    v.bult((0, -13.0, 160.5), (1.7, 1.6, 1.2), 0.30)
    v.bult((0.7, -13.0, 160.4), 0.9, 0.06)


def _gezicht(v):
    c = OOG
    # wenkbrauwboog: zwaar, naar de neuswortel omlaag getrokken
    v.streek([(0.0, -13.7, 171.8, 1.0, 0.04), (0.95, -13.6, 171.15, 0.95, 0.28), (1.9, -13.4, 171.35, 0.95, 0.46),
              (3.3, -12.9, 171.75, 1.0, 0.48), (4.7, -11.7, 171.9, 1.0, 0.44), (5.7, -10.2, 171.4, 0.9, 0.24), (6.1, -9.2, 171.0, 0.8, 0)])
    # oogkas naast de neuswortel en onder de boog
    v.streek([(1.25, -12.7, 170.1, 0.6, -0.12), (1.5, -12.6, 170.85, 0.7, -0.34), (2.2, -12.6, 171.1, 0.55, -0.22), (3.2, -12.5, 171.25, 0.45, 0)])
    # frons: twee verticale vouwen met een kussen ertussen en ernaast
    v.streek([(0.95, -13.4, 170.5, 0.5, -0.15), (0.72, -13.9, 171.4, 0.55, -0.48), (0.58, -13.8, 172.6, 0.52, -0.46),
              (0.66, -13.3, 174.2, 0.45, 0)], 0.5)
    v.bult((0, -13.9, 172.0), (0.75, 1.2, 1.5), 0.16)
    v.bult((1.55, -13.6, 172.1), (1.0, 1.1, 1.4), 0.30)
    v.streek([(0, -13.6, 170.85, 0.42, -0.12), (0.7, -13.3, 170.75, 0.4, -0.12)], 0.5)
    # voorhoofdsrimpels: de grote golven, met een kussen onder elke vouw
    for z, d, uit, golf in ((174.1, 0.15, 4.4, 0.65), (174.95, 0.24, 5.1, 0.45), (176.05, 0.20, 5.2, 0.25), (176.75, 0.09, 3.0, 0.10), (177.6, 0.12, 4.4, 0.05)):
        lijn, kussen = [], []
        for x in np.linspace(0, uit, 9):
            y = -13.05 + (z - 173.9) * 0.55 + (z - 173.9) ** 2 * 0.05 + 0.085 * x * x
            zz = z + golf * math.sin(x / uit * math.pi) ** 2 - 0.45 * (x / uit) ** 3 + 0.08 * math.sin(2.3 * x + 2.7 * z)
            lijn.append((x, y, zz, 0.42, -d))
            kussen.append((x, y, zz - 0.5, 0.5, d * 0.5))
        v.streek(lijn, 0.6)
        v.streek(kussen)
    # rand van het voorhoofdsbeen met de slaap erachter
    v.streek([(5.5, -10.2, 172.0, 0.9, 0.12), (5.6, -9.4, 174.0, 1.2, 0.14), (5.2, -8.4, 176.4, 1.3, 0.08)])
    v.streek([(6.2, -8.2, 171.2, 1.6, -0.12), (6.3, -7.3, 172.8, 2.1, -0.28), (6.3, -6.2, 175.0, 2.3, -0.14)])
    # jukbeen en jukboog
    v.streek([(3.4, -12.0, 167.7, 1.2, 0.05), (4.9, -10.8, 168.3, 1.4, 0.40), (6.0, -9.0, 168.7, 1.4, 0.42),
              (6.5, -6.8, 169.0, 1.3, 0.18), (6.8, -4.0, 169.2, 1.2, 0.05)])
    # wallen: de zak onder het oog, met plooien erin en de traangoot eronder
    v.streek([tuple(c + (-1.35, -1.25, -0.75)) + (0.32, -0.05), tuple(c + (-0.5, -1.45, -1.10)) + (0.34, -0.07),
              tuple(c + (0.5, -1.25, -1.12)) + (0.34, -0.07), tuple(c + (1.7, -0.2, -0.75)) + (0.34, -0.07)], 0.6)
    v.streek([tuple(c + (-1.55, -1.2, -0.45)) + (0.45, -0.14), tuple(c + (-1.45, -1.25, -1.2)) + (0.5, -0.26),
              tuple(c + (-0.75, -1.2, -2.05)) + (0.6, -0.42), tuple(c + (0.25, -1.0, -2.25)) + (0.6, -0.40),
              tuple(c + (1.15, -0.5, -1.90)) + (0.55, -0.28), tuple(c + (1.9, 0.3, -1.1)) + (0.4, 0)], 0.55)
    v.streek([tuple(c + (-1.0, -1.0, -0.55)) + (0.24, -0.05), tuple(c + (0.0, -1.32, -0.68)) + (0.26, -0.10),
              tuple(c + (1.0, -0.88, -0.58)) + (0.24, -0.07)], 0.5)
    # kraaienpoten
    for dz, l in ((0.25, 0.09), (-0.30, 0.11), (-0.85, 0.09), (-1.5, 0.06)):
        v.streek([tuple(c + (1.75, 0.30, dz * 0.6 - 0.1)) + (0.30, -l), tuple(c + (2.3, 1.0, dz)) + (0.32, -l),
                  tuple(c + (2.8, 2.2, dz * 1.6)) + (0.32, -l), tuple(c + (3.1, 3.3, dz * 2.0)) + (0.3, 0)], 0.6)
    # neus-lippenplooi, met de wang als kussen erbuiten
    v.streek([(1.90, -12.8, 167.6, 0.5, -0.24), (2.25, -12.6, 166.7, 0.5, -0.30), (2.8, -12.1, 165.7, 0.6, -0.55),
              (3.3, -11.5, 164.6, 0.65, -0.52), (3.65, -11.0, 163.4, 0.65, -0.36), (3.7, -10.7, 161.9, 0.55, 0)], 0.8)
    v.streek([(2.3, -12.4, 168.0, 0.9, 0.05), (2.9, -12.2, 167.1, 1.0, 0.22), (3.5, -11.6, 165.7, 1.0, 0.22), (4.0, -10.9, 164.2, 0.9, 0.15),
              (4.0, -10.6, 162.8, 0.7, 0.0)])
    # ingevallen wang onder het jukbeen, met de lange plooi naar de kaak
    v.streek([(4.1, -11.2, 167.0, 1.4, -0.08), (4.8, -9.9, 165.9, 2.0, -0.55), (5.3, -7.8, 165.5, 2.3, -0.52), (5.6, -5.4, 165.6, 2.0, -0.12)])
    v.streek([(4.2, -11.0, 167.3, 0.5, -0.06), (4.4, -10.5, 165.9, 0.6, -0.16), (4.4, -10.0, 164.2, 0.6, -0.14), (4.2, -9.8, 162.4, 0.5, 0)], 0.6)
    # mondhoek naar kaak, het hangwangetje en de kaakrand
    v.bult((2.7, -11.8, 161.8), (0.9, 1.0, 1.2), -0.10)
    v.bult((3.4, -10.3, 161.2), (1.3, 1.6, 1.2), 0.15)
    v.streek([(5.7, -3.0, 164.0, 1.2, 0.12), (5.0, -4.8, 162.0, 1.2, 0.16), (4.0, -7.8, 160.8, 1.1, 0.12), (2.4, -11.0, 160.0, 0.9, 0.05)])
    # kauwspier
    v.bult((5.7, -4.6, 164.4), (1.2, 1.6, 2.4), 0.12)


def _oor(v):
    """Oorschelp in eigen vlak: u naar achter, w omhoog, n van het hoofd af."""
    o = np.array([7.0, -2.0, 169.0])
    u = np.array([0.60, 0.80, 0.10])
    w = np.array([0.10, -0.16, 1.0])
    u /= np.linalg.norm(u)
    w -= u * (w @ u)
    w /= np.linalg.norm(w)
    n = np.cross(u, w)

    def p(a, b, h, *rest):
        return tuple(o + u * a * 1.12 + w * b + n * h) + rest
    # schijf: van de aanhechting tot de rand
    vlak = np.array([u, w, n])
    v.bol(p(0.35, 0.60, 0.0), (1.72, 2.85, 0.34), 0.25, vlak)
    v.bol(p(-0.05, -2.2, 0.02), (0.88, 1.10, 0.32), 0.4, vlak)  # oorlel
    # aanhechting aan de schedel
    v.buis([p(-0.65, 2.55, -0.55, 0.45), p(-0.9, 1.6, -0.50, 0.50), p(-0.75, 0, -0.75, 0.55), p(-0.75, -1.5, -0.55, 0.42)], 0.5)
    v.bol(p(-0.1, 0.0, -0.55), (1.05, 1.7, 0.62), 0.4, vlak)  # achterwand van de schelp
    v.bol(p(-0.35, 1.15, -0.50), (1.0, 1.25, 0.60), 0.4, vlak)
    # schelpholte
    v.bol(p(-0.15, -0.35, 0.42), (0.78, 1.0, 0.62), 0.18, vlak, af=True)
    v.bol(p(-0.10, 0.72, 0.42), (0.66, 0.42, 0.42), 0.18, vlak, af=True)
    # buitenrand
    v.buis([p(-0.55, 0.05, 0.12, 0.13), p(-0.85, 0.75, 0.16, 0.19), p(-0.80, 1.9, 0.16, 0.22), p(-0.20, 2.95, 0.16, 0.25),
            p(0.75, 3.12, 0.18, 0.25), p(1.55, 2.4, 0.20, 0.25), p(1.85, 1.2, 0.20, 0.22), p(1.65, -0.1, 0.18, 0.19),
            p(1.15, -1.15, 0.14, 0.18), p(0.70, -1.95, 0.10, 0.20), p(0.35, -2.6, 0.02, 0.22)], 0.2)
    # binnenplooi met zijn twee benen
    v.buis([p(0.10, -1.55, 0.14, 0.16), p(0.72, -0.85, 0.20, 0.20), p(1.05, 0.2, 0.24, 0.22), p(0.92, 1.2, 0.22, 0.21),
            p(0.45, 2.05, 0.14, 0.17), p(0.05, 2.5, 0.08, 0.12)], 0.16)
    v.buis([p(0.92, 1.2, 0.20, 0.18), p(0.35, 1.35, 0.12, 0.15), p(-0.35, 1.45, 0.05, 0.12)], 0.14)
    # goot tussen rand en binnenplooi
    v.streek([p(0.35, 2.75, 0.32, 0.34, -0.05), p(1.2, 2.0, 0.32, 0.34, -0.09), p(1.45, 0.9, 0.32, 0.32, -0.09), p(1.25, -0.4, 0.3, 0.3, -0.08)], leg=False)
    # voorste en achterste klepje
    v.bol(p(-0.86, -0.45, 0.12), (0.36, 0.55, 0.30), 0.4, vlak)
    v.bol(p(0.22, -1.32, 0.20), (0.36, 0.26, 0.24), 0.2, vlak)
    v.bol(p(-0.42, -1.12, 0.38), (0.18, 0.34, 0.34), 0.15, vlak, af=True)
    # groef achter de kaak, voor de oorlel
    v.streek([p(-1.15, -1.3, 0.0, 0.45, -0.10), p(-1.0, -2.4, 0.1, 0.45, -0.12)], 0.4, leg=False)


def _hals(v):
    # schuine halsspier: van achter het oor naar het borstbeen, een streng die onderaan een pees wordt
    v.buis([(4.9, 0.4, 166.5, 0.8), (4.05, -1.0, 161.5, 0.85), (3.6, -2.6, 157.0, 0.88), (2.7, -4.3, 153.6, 0.75),
            (1.55, -5.7, 151.0, 0.50), (1.15, -6.4, 149.6, 0.42)], 0.9)
    v.streek([(4.3, -2.6, 158.5, 0.9, 0.04), (3.5, -4.0, 156.0, 0.9, 0.08), (2.4, -5.3, 153.2, 0.85, 0.18), (1.45, -6.4, 151.0, 0.7, 0.18), (1.1, -7, 149, 0.5, 0)])
    # tweede kop naar het sleutelbeen
    v.buis([(4.4, -1.6, 157.5, 0.6), (4.3, -3.0, 153.6, 0.5), (4.2, -4.6, 151.0, 0.38)], 0.9)
    # monnikskapspier
    v.buis([(2.0, 2.3, 167.0, 1.2), (2.6, 3.2, 160.0, 1.7), (5.4, 3.4, 154.4, 1.6), (10.5, 2.8, 151.0, 1.5)], 2.0)
    # strottenhoofd en adamsappel
    v.buis([(0, -7.2, 160.5, 0.8), (0, -5.9, 157.6, 0.95), (0, -5.45, 154.4, 0.85), (0, -5.5, 151.0, 0.75)], 1.2)
    v.bol((0, -6.4, 156.5), (0.75, 0.65, 1.10), 1.1)
    v.streek([(0, -6.7, 155.1, 0.7, -0.06), (0.9, -6.2, 155.0, 0.6, -0.04)])
    # huidplooien van de kin naar het halskuiltje, met de holte ernaast
    v.streek([(1.2, -10.6, 159.8, 0.9, 0.0), (1.3, -8.4, 158.9, 0.9, 0.05), (1.35, -6.7, 157.0, 0.8, 0.20), (1.3, -6.1, 155.4, 0.65, 0.32),
              (1.05, -6.2, 153.8, 0.6, 0.34), (0.72, -6.4, 151.8, 0.55, 0.34), (0.50, -7.0, 150.4, 0.55, 0.30), (0.35, -7.4, 149.2, 0.5, 0)])
    v.streek([(2.3, -7.2, 158.6, 0.9, -0.14), (2.3, -5.8, 156.6, 0.9, -0.25), (1.95, -5.4, 154.6, 0.8, -0.25), (1.5, -5.8, 152.6, 0.6, -0.05)])
    # slappe huid onder de kin
    v.streek([(0, -11.2, 159.2, 1.2, 0.08), (0, -9.4, 158.9, 1.3, 0.25), (0, -7.9, 158.6, 1.2, 0.18)])
    # sleutelbeenderen: van het kuiltje met een S-bocht naar buiten
    v.buis([(1.35, -6.95, 149.75, 0.66), (2.4, -7.1, 150.15, 0.56), (4.6, -6.85, 150.6, 0.47), (7.0, -5.4, 151.1, 0.44),
            (9.4, -3.5, 151.7, 0.50), (11, -2.4, 151.9, 0.5)], 0.8)
    v.bult((1.5, -7.6, 149.8), 1.0, 0.12)
    # halskuiltje, de holte boven het sleutelbeen, en de groef op het borstbeen
    v.bult((0, -6.3, 152.6), (0.95, 1.8, 3.0), -0.50)
    v.bult((5.2, -4.4, 152.9), (3.9, 3.6, 2.4), -0.40)
    v.streek([(0, -8.6, 148.4, 0.8, -0.10), (0, -9.6, 146.4, 0.9, -0.14), (0, -10.6, 144.0, 0.8, -0.10)])
    v.streek([(1.6, -9.0, 147.6, 1.4, 0.10), (4.0, -9.4, 146.6, 1.6, 0.12), (6.5, -8.5, 146.4, 1.5, 0.05)])


def _rand(v):
    """Snijdt de hals en de borst af tot een kraag onder het hemd."""
    _, x, y, z = v.blok()
    d = np.maximum(144.0 - z + np.maximum(y + 2.0, 0) * 0.85, np.sqrt(x * x + 0.05) - 9.4)
    v.d = -_vloei(-v.d, -d, 0.25)


def rooster(stap=VOXEL):
    """Rekent het hele veld voor de helft met x >= 0. Geeft een Veld terug."""
    v = Veld(stap)
    v.d = _vloei(_doorsneden(v, HALS, 2.1), _doorsneden(v, _romptabel(), 2.3), 3.0)
    kop = _schedel(v)
    v.d = _vloei(v.d, kop, 1.3)
    _hals(v)
    _neus(v)
    _oog(v)
    _mond(v)
    _gezicht(v)
    _oor(v)
    _oog_open(v)
    _rand(v)
    return v


# ---------------------------------------------------------------------------------------------------------------------
# Naar Blender

def _scheef(p):
    """De kleine asymmetrie uit de close-up, in cm: neuspunt 2 mm naar zijn rechterkant, rechterooglid iets zwaarder."""
    def gewicht(c, r):
        q = np.minimum((((p - np.array(c)) / np.array(r)) ** 2).sum(1), 1)
        return (1 - q) ** 2
    p = p.copy()
    p[:, 0] -= 0.20 * gewicht((0, -14.6, 166.6), (3.2, 3.6, 4.2))
    p[:, 2] -= 0.09 * gewicht((-3.4, -12.6, 171.6), (2.6, 2.4, 1.15))
    p[:, 2] -= 0.08 * gewicht((2.3, -12.2, 162.8), (1.6, 2.0, 1.3))
    return p


def _vrij_van_oog(p):
    """Duwt huid die door de asymmetrie in een oogbol zakte, terug tot net buiten de bol."""
    for s in (1, -1):
        c = OOG * (s, 1, 1)
        r = np.linalg.norm(p - c, axis=1)
        diep = r < OOG_R + 0.012
        p[diep] = c + (p[diep] - c) * ((OOG_R + 0.012) / r[diep])[:, None]
    return p


def _raster_naar_mesh(v):
    """Eén gesloten huid uit het veld. Geeft (punten in cm, vierhoeken) van het grootste eiland."""
    import openvdb
    vol = np.concatenate([v.d[:0:-1], v.d], 0)
    # Een rand van lucht, zodat de huid ook aan de zijkant van het raster dicht is.
    vol = np.pad(np.clip(vol, -3 * v.stap, 3 * v.stap), 1, constant_values=3 * v.stap).astype(np.float32)
    grid = openvdb.FloatGrid(3 * v.stap)
    grid.copyFromArray(vol)
    punten, vlakken = grid.convertToQuads(isovalue=0.0)
    laag = np.array([-v.as_[0][-1], v.as_[1][0], v.as_[2][0]])
    punten = np.asarray(punten, np.float64) * v.stap + laag - v.stap
    return _grootste_eiland(punten, np.asarray(vlakken, np.int64))


def _grootste_eiland(p, f):
    label = np.arange(len(p))
    while True:  # het kleinste nummer verspreidt zich over elk samenhangend deel
        laagste = label[f].min(1)
        nieuw = label.copy()
        np.minimum.at(nieuw, f.ravel(), np.repeat(laagste, 4))
        nieuw = nieuw[nieuw]
        if (nieuw == label).all():
            break
        label = nieuw
    nummers, aantal = np.unique(label[f[:, 0]], return_counts=True)
    hou = label[f[:, 0]] == nummers[aantal.argmax()]
    f = f[hou]
    gebruikt, omgekeerd = np.unique(f, return_inverse=True)
    return p[gebruikt], omgekeerd.reshape(-1, 4), len(nummers)


def _naar_doel(p):
    """Van centimeter in de referentieruimte naar meter op Manny's gewrichten: alleen de hoogte schuift."""
    import blockout
    from mathutils import Vector
    pas = blockout.Pasvorm({k: Vector(v) for k, v in blockout.gewrichten_uit_armature().items()
                            if k in blockout.GEWRICHTEN_REFERENTIE})
    p = p / 100
    p[:, 2] += np.interp(p[:, 2], pas.hz, pas.hd)
    return p


def bouw(stap=VOXEL, asymmetrie=True, collectie=COLLECTIE):
    """Ruimt de collectie op en bouwt de huid en de ogen opnieuw. Geeft de cijfers van de mesh terug."""
    import bpy
    import blockout
    p, f, eilanden = _raster_naar_mesh(rooster(stap))
    if asymmetrie:
        p = _vrij_van_oog(_scheef(p))
    p = _naar_doel(p)
    # naar buiten gerichte normalen: het volume moet positief zijn
    a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
    if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0:
        f = f[:, ::-1]

    col = bpy.data.collections.get(collectie)
    if col is None:
        col = bpy.data.collections.new(collectie)
        bpy.context.scene.collection.children.link(col)
    for obj in list(col.objects):
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)

    mesh = bpy.data.meshes.new("LV01_hoofd_hoog")
    mesh.from_pydata(p, [], f)
    mesh.materials.append(blockout._materiaal("huid"))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    mesh.update()
    col.objects.link(bpy.data.objects.new("LV01_hoofd_hoog", mesh))
    for s, naam in ((1, "LV01_oog_l"), (-1, "LV01_oog_r")):
        _oogbol(naam, _naar_doel((OOG * (s, 1, 1))[None])[0], col)
    uit = keuring(collectie)
    uit["eilanden_voor_opruimen"] = eilanden
    return uit


def _oogbol(naam, plek, col):
    """Bol met de oorsprong in het midden; de iris is een eigen materiaal, het hoornvlies een lichte welving."""
    import bmesh
    import bpy
    import blockout
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=48, radius=OOG_R / 100)
    mesh = bpy.data.meshes.new(naam)
    for w in bm.verts:  # de pool naar voren (-Y)
        w.co = (w.co.x, -w.co.z, w.co.y)
    iris = math.cos(math.asin(0.56 / OOG_R)) * OOG_R / 100
    for vlak in bm.faces:
        vlak.smooth = True
        vlak.material_index = 1 if -vlak.calc_center_median().y > iris else 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(blockout._materiaal("oog"))
    mesh.materials.append(blockout._materiaal("rubber"))
    obj = bpy.data.objects.new(naam, mesh)
    obj.location = plek
    col.objects.link(obj)


def keuring(collectie=COLLECTIE):
    """Telt vlakken, open en gedeelde randen, eilanden, zelfdoorsnijdingen, en meet of de oogbol achter de leden ligt."""
    import bpy
    from mathutils.bvhtree import BVHTree
    obj = bpy.data.collections[collectie].objects["LV01_hoofd_hoog"]
    mesh = obj.data
    n = len(mesh.polygons)
    p = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    f = np.empty(n * 4, np.int64)
    mesh.loops.foreach_get("vertex_index", f)
    f = f.reshape(n, 4)
    r = np.sort(np.stack([f, np.roll(f, -1, 1)], -1).reshape(-1, 2), 1)
    _, aantal = np.unique(r[:, 0] * len(p) + r[:, 1], return_counts=True)
    randen = len(aantal)
    boom = BVHTree.FromPolygons(p.tolist(), f.tolist())
    snijdt = 0
    for a, b in boom.overlap(boom):
        if a < b and not set(f[a]) & set(f[b]):
            snijdt += 1
    uit = {"vlakken": n, "punten": len(p), "open_randen": int((aantal == 1).sum()), "randen_met_meer_dan_2_vlakken": int((aantal > 2).sum()),
           "euler": len(p) - randen + n, "eilanden": _grootste_eiland(p, f)[2], "zelfdoorsnijdingen": snijdt}
    for naam in ("LV01_oog_l", "LV01_oog_r"):
        c = np.array(bpy.data.objects[naam].location)
        d = np.linalg.norm(p - c, axis=1) * 100 - OOG_R
        uit[naam] = {"kleinste_afstand_huid_tot_oogbol_mm": round(float(d.min()) * 10, 3), "punten_in_de_oogbol": int((d < 0).sum())}
    return uit


# ---------------------------------------------------------------------------------------------------------------------
# Kijken en meten

# beeld: (bestand onder de map met referenties, cm per pixel, onderste rij, middellijn, richting, schuif opzij, schuif omhoog)
# De schuif legt het hoofd van dat beeld op het model: de zijbeelden zetten hetzelfde hoofd 3 cm uit elkaar.
KIJKBEELDEN = {
    "voor": ("Front.png", 183 / 1500, 1508, 505.5, 1, -0.7, 0.0),
    "rechts": ("Right.png", 183 / 1495, 1506, 513.5, -1, 1.2, 0.0),
    "links": ("Left.png", 183 / 1496, 1505, 453.0, 1, -1.6, 0.0),
    "zij": ("LV01-zij.png", 183 / 1461, 1482, 520.0, -1, 2.5, 2.3),
}
# De camera van LV01-gezicht.png, geschat uit pupillen, oren, neusbasis en mond: pixels per cm op ooghoogte, het beeldpunt
# midden tussen de ogen, de kanteling van het hoofd in graden en de afstand in cm.
CLOSE = {"bestand": "LV01-gezicht.png", "px_per_cm": 35.6, "midden": (540.0, 501.0), "kanteling": 3.7, "afstand": 125.0}


def _zoek(map_ref, naam):
    import os
    for pad, _, namen in os.walk(map_ref):
        if naam in namen and (naam.startswith("LV01") or "zonder" in pad):
            return os.path.join(pad, naam)
    raise FileNotFoundError(naam)


def _lees(pad):
    import bpy
    beeld = bpy.data.images.load(pad)
    beeld.colorspace_settings.name = "Non-Color"
    b, h = beeld.size
    a = np.empty(b * h * beeld.channels, np.float32)
    beeld.pixels.foreach_get(a)
    a = a.reshape(h, b, -1)[::-1, :, :3].copy()
    bpy.data.images.remove(beeld)
    return a


def _uitsnede(a, kol, rij):
    """Leest beeld a op de kolommen en rijen (reële getallen), bilineair."""
    k, r = np.clip(kol, 0, a.shape[1] - 1.01), np.clip(rij, 0, a.shape[0] - 1.01)
    k0, r0 = k.astype(int), r.astype(int)
    fk, fr = (k - k0)[None, :, None], (r - r0)[:, None, None]
    return ((a[r0][:, k0] * (1 - fk) + a[r0][:, k0 + 1] * fk) * (1 - fr) + (a[r0 + 1][:, k0] * (1 - fk) + a[r0 + 1][:, k0 + 1] * fk) * fr)


def _referentie(map_ref, naam, u0, u1, z0, z1, k):
    """Uitsnede van een referentiebeeld in cm van de referentieruimte (u is x van voren, y van opzij), k pixels per cm."""
    bestand, mp, onder, midden, richting, du, dz = KIJKBEELDEN[naam]
    u = u0 + (np.arange(round((u1 - u0) * k)) + 0.5) / k
    if naam in ("rechts", "zij"):
        u = u[::-1]
    z = z1 - (np.arange(round((z1 - z0) * k)) + 0.5) / k
    opzij = u - du + (0 if naam == "voor" else 6.0)
    return _uitsnede(_lees(_zoek(map_ref, bestand)), midden + richting * opzij / mp, onder - (z - dz) / mp)


class _Studio:
    """Een tijdelijke scène met kopieën van de objecten, eigen materialen en lampen. Laat de rest van het bestand met rust."""

    def __init__(self, namen, kleuren, lampen, omgeving=0.25):
        import bpy
        from mathutils import Vector
        self.weg = []
        self.scene = sc = bpy.data.scenes.new("_hoofd_studio")
        sc.render.engine = "CYCLES"
        sc.cycles.samples, sc.cycles.use_denoising = 40, True
        sc.view_settings.view_transform = "Standard"
        sc.render.image_settings.file_format = "PNG"
        wereld = bpy.data.worlds.new("_hoofd_studio")
        wereld.use_nodes = True
        wereld.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
        wereld.node_tree.nodes["Background"].inputs[1].default_value = omgeving
        sc.world = wereld
        self.weg += [(bpy.data.worlds, wereld)]
        mats = {}
        for stof, (kleur, ruw) in kleuren.items():
            m = mats[stof] = bpy.data.materials.new("_studio_" + stof)
            m.use_nodes = True
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            b.inputs["Base Color"].default_value = (*kleur, 1)
            b.inputs["Roughness"].default_value = ruw
            self.weg.append((bpy.data.materials, m))
        for naam in namen:
            bron = bpy.data.objects[naam]
            o = bpy.data.objects.new("_studio_" + naam, bron.data)
            o.matrix_world = bron.matrix_world.copy()
            for slot in o.material_slots:
                stof = slot.material.name.replace("LV01_", "") if slot.material else "huid"
                slot.link = "OBJECT"
                slot.material = mats.get(stof, mats["huid"])
            sc.collection.objects.link(o)
            self.weg.append((bpy.data.objects, o))
        for richting, sterkte, hoek in lampen:
            licht = bpy.data.lights.new("_studio", "SUN")
            licht.energy, licht.angle = sterkte, math.radians(hoek)
            o = bpy.data.objects.new("_studio_licht", licht)
            o.rotation_euler = (-Vector(richting)).to_track_quat("-Z", "Y").to_euler()
            sc.collection.objects.link(o)
            self.weg += [(bpy.data.objects, o), (bpy.data.lights, licht)]
        self.cam_data = bpy.data.cameras.new("_studio")
        self.cam = bpy.data.objects.new("_studio_cam", self.cam_data)
        sc.collection.objects.link(self.cam)
        sc.camera = self.cam
        self.weg += [(bpy.data.objects, self.cam), (bpy.data.cameras, self.cam_data)]

    def _schiet(self, b, h):
        import os
        import bpy
        r = self.scene.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = b, h, 100
        pad = os.path.join(self.map, "_studio.png")
        r.filepath = pad
        bpy.ops.render.render(write_still=True, scene=self.scene.name)
        a = _lees(pad)
        os.remove(pad)
        return a

    def ortho(self, azimut, midden, breed, hoog, k):
        """Orthografisch: azimut 0 van voren, 90 vanaf zijn linkerkant. Midden in cm van de referentieruimte."""
        a = math.radians(azimut)
        m = _naar_doel(np.array([midden], float))[0]
        self.cam_data.type, self.cam_data.sensor_fit = "ORTHO", "VERTICAL"
        self.cam_data.ortho_scale = hoog / 100
        self.cam.location = (m[0] + 3 * math.sin(a), m[1] - 3 * math.cos(a), m[2])
        self.cam.rotation_euler = (math.pi / 2, 0, a)
        return self._schiet(round(breed * k), round(hoog * k))

    def close(self, schaal=1.0):
        """De camera van LV01-gezicht.png."""
        from mathutils import Matrix
        b, h = 1024, 1536
        c = self.cam_data
        c.type, c.sensor_fit, c.sensor_height, c.sensor_width = "PERSP", "VERTICAL", 24, 24
        c.lens = 24 * CLOSE["px_per_cm"] * CLOSE["afstand"] / h
        c.shift_x, c.shift_y = (b / 2 - CLOSE["midden"][0]) / h, (CLOSE["midden"][1] - h / 2) / h
        m = _naar_doel(np.array([[0, -12.0, OOG[2]]], float))[0]
        self.cam.matrix_world = (Matrix.Translation((m[0], m[1] - CLOSE["afstand"] / 100, m[2]))
                                 @ Matrix.Rotation(math.radians(CLOSE["kanteling"]), 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "X"))
        a = self._schiet(round(b * schaal), round(h * schaal))
        c.shift_x = c.shift_y = 0
        return a

    def ruim_op(self):
        import bpy
        bpy.data.scenes.remove(self.scene)
        for soort, ding in self.weg:
            soort.remove(ding)


def _bewaar(a, pad):
    import bpy
    a = np.clip(a, 0, 1)
    h, b = a.shape[:2]
    beeld = bpy.data.images.new("_paneel", b, h)
    beeld.colorspace_settings.name = "Non-Color"
    beeld.pixels.foreach_set(np.dstack([a, np.ones((h, b))])[::-1].astype(np.float32).ravel())
    beeld.filepath_raw, beeld.file_format = pad, "JPEG"
    beeld.save(quality=92)
    bpy.data.images.remove(beeld)


def _contour(a):
    """Per rij de eerste kolom van de figuur tegen een lichte achtergrond, gezien vanaf de kant van het gezicht (rechts)."""
    anders = np.abs(a - a[:4, -4:].reshape(-1, 3).mean(0)).sum(-1) > 0.22
    # haren los van het hoofd tellen niet: er moeten 6 pixels op rij gevuld zijn
    vol = np.stack([np.roll(anders, i, 1) for i in range(6)]).all(0)
    vol[:, :6] = False
    return np.where(vol.any(1), a.shape[1] - 1 - vol[:, ::-1].argmax(1), -1)


GRIJS = {"huid": ((0.42, 0.42, 0.42), 0.6), "oog": ((0.42, 0.42, 0.42), 0.4), "rubber": ((0.10, 0.10, 0.10), 0.3)}
KLEUR = {"huid": ((0.36, 0.19, 0.115), 0.5), "oog": ((0.42, 0.36, 0.30), 0.25), "rubber": ((0.045, 0.028, 0.018), 0.15),
         "haar": ((0.42, 0.38, 0.32), 0.7), "baard": ((0.42, 0.38, 0.32), 0.7)}
KOP = ("LV01_hoofd_hoog", "LV01_oog_l", "LV01_oog_r")


def panelen(map_uit, map_ref, welke=("voor", "profiel", "close", "strijklicht", "naad")):
    """Bewaart de vergelijkingspanelen en geeft de afwijking van de profielen terug (cm, model min referentie, + is verder naar voren)."""
    import os
    uit = {}
    zacht = [((-0.7, -0.8, 0.7), 1.9, 12), ((0.8, -0.7, 0.4), 1.0, 20)]
    if "voor" in welke or "profiel" in welke:
        st = _Studio(KOP, KLEUR, zacht, 0.45)
        st.map = map_uit
        try:
            if "voor" in welke:
                k, vak = 36, (-11.5, 11.5, 155.0, 183.0)
                close = _lees(_zoek(map_ref, CLOSE["bestand"]))
                s = CLOSE["px_per_cm"] / k
                kol = CLOSE["midden"][0] + (np.arange(23 * k) + 0.5 - 11.5 * k) * s
                rij = CLOSE["midden"][1] + (np.arange(28 * k) + 0.5 - (183 - OOG[2]) * k) * s
                _bewaar(np.hstack([_referentie(map_ref, "voor", *vak, k), st.ortho(0, (0, 0, 169), 23, 28, k), _uitsnede(close, kol, rij)]),
                        os.path.join(map_uit, "hoofd_voor.jpg"))
            if "profiel" in welke:
                k, (y0, y1, z0, z1) = 32, (-19.0, 9.0, 150.0, 183.0)
                for kant, azimut in (("rechts", -90), ("links", 90)):
                    ref = _referentie(map_ref, kant, y0, y1, z0, z1, k)
                    beeld = st.ortho(azimut, (0, (y0 + y1) / 2, (z0 + z1) / 2), y1 - y0, z1 - z0, k)
                    spiegel = kant == "links"
                    lijn = _contour(ref[:, ::-1] if spiegel else ref)
                    getekend = beeld.copy()
                    for r, c in enumerate(lijn):
                        if c > 0 and 155 < z1 - r / k < 179.5:
                            c = beeld.shape[1] - 1 - c if spiegel else c
                            getekend[r, max(c - 1, 0):c + 2] = (1, 0.1, 0.05)
                    uit[kant] = _afwijking(lijn, y1, z1, k)
                    delen = [ref, getekend, beeld] + ([_referentie(map_ref, "zij", y0, y1, z0, z1, k)] if kant == "rechts" else [])
                    _bewaar(np.hstack(delen), os.path.join(map_uit, "hoofd_profiel_%s.jpg" % kant))
        finally:
            st.ruim_op()
    if "close" in welke:
        foto, rijen = _lees(_zoek(map_ref, CLOSE["bestand"])), []
        for extra in ((), ("LV01_haar", "LV01_baard", "LV01_hemd", "LV01_schort_borst")):
            st = _Studio(KOP + extra, dict(KLEUR, hemd=((0.36, 0.32, 0.24), 0.9), leer=((0.10, 0.055, 0.035), 0.7)), zacht, 0.35)
            st.map = map_uit
            try:
                rijen.append(st.close())
            finally:
                st.ruim_op()
        _bewaar(np.hstack([foto] + rijen), os.path.join(map_uit, "hoofd_close.jpg"))
    if "strijklicht" in welke:
        delen = []
        for azimut in (0, 40, -40, 90):
            a = math.radians(azimut)
            # licht van opzij en van boven, vast ten opzichte van de camera
            x, y, z = -0.95, -0.12, 0.75
            if azimut == 90:
                x = -0.6
            licht = [((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z), 4.2, 3)]
            st = _Studio(KOP, GRIJS, licht, 0.06)
            st.map = map_uit
            try:
                delen.append(st.ortho(azimut, (0, -3.5, 165.5), 29, 36, 28))
            finally:
                st.ruim_op()
        _bewaar(np.hstack(delen), os.path.join(map_uit, "hoofd_strijklicht.jpg"))
    if "naad" in welke:
        _bewaar(np.vstack([_naad(map_uit, False), _naad(map_uit, True)]), os.path.join(map_uit, "hoofd_naad.jpg"))
    return uit


def _naad(map_uit, zonder_stomp):
    """Het hoofd op het ruwe lijf. De ruwe romp heeft een eigen halsstomp; die kan in deze render (niet in het bestand) weg."""
    import bpy
    kleur = dict(KLEUR, hemd=((0.36, 0.32, 0.24), 0.9), leer=((0.10, 0.055, 0.035), 0.7))
    lijf = [o.name for o in bpy.data.collections["LV01_blockout"].all_objects
            if o.type == "MESH" and o.name not in ("LV01_hoofd", "LV01_haar", "LV01_baard", "LV01_ogen")]
    st = _Studio(KOP + tuple(lijf), kleur, [((-0.7, -0.8, 0.7), 1.9, 12), ((0.8, -0.7, 0.4), 1.0, 20)], 0.4)
    st.map, mesh = map_uit, None
    try:
        if zonder_stomp:
            import bmesh
            romp = st.scene.objects["_studio_LV01_romp"]
            mesh = romp.data = romp.data.copy()
            bm = bmesh.new()
            bm.from_mesh(mesh)
            hoog = _naar_doel(np.array([[0, 0, 153.0]]))[0][2]
            stomp = [w for w in bm.verts if (romp.matrix_world @ w.co).z > hoog and abs((romp.matrix_world @ w.co).x) < 0.075]
            bmesh.ops.delete(bm, geom=stomp, context="VERTS")
            bm.to_mesh(mesh)
            bm.free()
        return np.hstack([st.ortho(a, (0, -1, 159), 40, 46, 20) for a in (0, 45, 90, 180)])
    finally:
        st.ruim_op()
        if mesh:
            bpy.data.meshes.remove(mesh)


def _huidpunten():
    """De huid terug in cm van de referentieruimte."""
    import blockout
    import bpy
    from mathutils import Vector
    pas = blockout.Pasvorm({k: Vector(v) for k, v in blockout.gewrichten_uit_armature().items() if k in blockout.GEWRICHTEN_REFERENTIE})
    mesh = bpy.data.objects["LV01_hoofd_hoog"].data
    p = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    doel = np.array(pas.hz) + np.array(pas.hd)
    p[:, 2] -= np.interp(p[:, 2], doel, pas.hd)
    return p * 100


def _afwijking(lijn, y1, z1, k):
    """Verschil van de voorste rand per halve cm hoogte; de rijen met snor en baard staan apart."""
    p, uit = _huidpunten(), {}
    for z in np.arange(155.5, 179.6, 0.5):
        r = int((z1 - z) * k)
        if lijn[r] < 0:
            continue
        ref = y1 - (lijn[r] + 0.5) / k
        band = p[np.abs(p[:, 2] - z) < 0.06]
        uit[float(z)] = round(float(ref - band[:, 1].min()), 2)
    return uit


def meet():
    """Maten van het model in cm; hoogten in de referentieruimte (op Manny ligt alles daar ongeveer 1,9 cm onder)."""
    p = _huidpunten()

    def breed(z, y):
        band = p[(np.abs(p[:, 2] - z) < 0.06) & (p[:, 1] > y[0]) & (p[:, 1] < y[1])]
        return round(float(np.ptp(band[:, 0])), 2)

    def voor(z):
        return round(float(p[(np.abs(p[:, 2] - z) < 0.06) & (np.abs(p[:, 0]) < 0.6)][:, 1].min()), 2)
    neus = p[(np.abs(p[:, 0]) < 2.3) & (p[:, 1] < -12.9) & (np.abs(p[:, 2] - 166.45) < 0.3)]
    tip = p[(p[:, 2] > 165.5) & (p[:, 2] < 168)]
    tip = tip[tip[:, 1].argmin()]
    return {"kruin": round(float(p[:, 2].max()), 2), "breed_jukbeen_168.6": breed(168.6, (-12, -4.6)), "breed_slaap_173": breed(173, (-12, -5)),
            "breed_kaakhoek_162.8": breed(162.8, (-8, -3)), "breed_oren": round(float(np.ptp(p[(p[:, 2] > 165) & (p[:, 2] < 173)][:, 0])), 2),
            "pupilafstand": 2 * float(OOG[0]), "ooglijn": float(OOG[2]), "neuspunt": [round(float(a), 2) for a in tip],
            "neusbreedte": round(float(np.ptp(neus[:, 0])), 2), "lippen_y": [voor(163.4), voor(162.5)], "kin_y": voor(160.5),
            "voorrand_y": {str(z): voor(z) for z in (175, 172, 170.7, 165, 163, 161.7, 160, 159.5)}}
