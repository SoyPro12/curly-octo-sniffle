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
VOXEL = 0.068  # cm
GRENZEN = ((0.0, 10.2), (-17.4, 9.6), (142.6, 182.4))  # de helft met x >= 0; de andere helft is het spiegelbeeld

# ---------------------------------------------------------------------------------------------------------------------
# Maten (cm, referentieruimte). Hoogten en breedten uit Front.png, diepten uit het gemiddelde van Right.png en Left.png,
# verhoudingen in het gezicht uit de close-up LV01-gezicht.png.

OOG = np.array([3.15, -10.95, 170.45])
OOG_R = 1.20
HOORNVLIES = (-0.49, 0.80)  # y van het midden tegenover de oogbol, en de straal
IRIS, PUPIL = 0.57, 0.22  # stralen
# de lidranden tegenover het midden van de oogbol: x, boven, onder; buiten de pupil dekt de huidplooi de bovenrand af
LID = np.array([(-1.42, -1.06, -0.75, -0.47, -0.20, 0.15, 0.55, 0.90, 1.24), (-0.36, -0.16, 0.08, 0.24, 0.29, 0.28, 0.22, 0.10, -0.12),
                (-0.46, -0.50, -0.54, -0.57, -0.57, -0.57, -0.55, -0.50, -0.38)])
# de onderkant van de huidplooi: x, hoogte en diepte tegenover de oogbol, en de dikte (straal)
PLOOI = ((-2.10, 0.20, -2.15, 0.30), (-1.60, 0.30, -2.10, 0.32), (-1.15, 0.34, -2.00, 0.34), (-0.60, 0.27, -1.95, 0.36), (-0.20, 0.23, -1.88, 0.38), (0.20, 0.18, -1.80, 0.40), (0.60, 0.10, -1.60, 0.41),
         (0.95, 0.00, -1.30, 0.38), (1.30, -0.16, -0.88, 0.34), (1.70, -0.38, -0.32, 0.30), (2.20, -0.56, 0.30, 0.22))
MIDDEN = np.array([0.0, -4.5, 169.5])  # het schedeloppervlak is van hieruit in elke richting één keer te raken

SCHEDEL = [
    # middellijn, van de kruin over het gezicht naar onder de kin
    (0, -4.0, 180.95), (0, -7.4, 180.55), (0, -9.75, 179.5), (0, -11.6, 178.0), (0, -12.8, 176.0), (0, -13.1, 174.4), (0, -13.9, 173.1),
    (0, -14.2, 172.1), (0, -12.9, 170.2), (0, -12.4, 167.8), (0, -13.35, 165.5), (0, -13.4, 164.3), (0, -12.9, 163.1), (0, -12.85, 162.1),
    (0, -12.6, 161.3), (0, -12.3, 160.4), (0, -11.6, 159.6), (0, -9.2, 159.5), (0, -6.0, 159.5),
    # middellijn achter
    (0, -1.0, 180.05), (0, 0.8, 179.0), (0, 2.5, 177.0), (0, 3.5, 175.0), (0, 4.0, 172.7), (0, 3.4, 170.0), (0, 2.3, 168.0), (0, 1.6, 166.0),
    (0, 0.2, 162.5),
    # voorhoofd en kruin
    (2.4, -12.3, 175.8), (4.2, -10.9, 175.6), (2.4, -10.9, 178.0), (4.2, -8.9, 177.9), (5.5, -8.9, 175.2), (3.0, -13.0, 173.3), (4.9, -11.1, 173.3),
    (2.7, -3.2, 180.35), (4.4, -3.0, 179.2), (5.4, -2.7, 178.4), (6.15, -2.4, 177.3),
    # slaap: de ingevallen kuil achter de rand van het voorhoofd
    (5.8, -8.4, 172.9), (6.05, -6.4, 172.4), (6.6, -5.0, 174.4), (6.4, -3.4, 171.0),
    # zijkant en achterkant van de schedel
    (6.6, -2.0, 176.3), (6.9, -1.8, 175.2), (7.0, -1.5, 173.8), (6.9, -1.0, 172.0), (6.0, 1.8, 173.0), (3.7, 3.4, 173.0), (6.1, -0.2, 169.0),
    (4.2, 2.2, 168.8), (3.4, 1.3, 166.0), (5.4, 0.4, 177.0), (3.2, 2.2, 176.8),
    # oogkas en wenkbrauwrand
    (2.9, -13.0, 172.0), (5.0, -11.4, 171.8), (5.75, -9.7, 170.3), (3.2, -11.6, 170.3), (1.6, -12.3, 170.0),
    # jukbeen en jukboog
    (4.4, -10.7, 168.2), (5.55, -9.2, 168.5), (6.1, -7.2, 168.8), (6.35, -4.6, 169.2),
    # bovenkaak en wang
    (2.5, -11.5, 167.6), (2.6, -11.75, 165.5), (1.3, -12.95, 165.0), (2.0, -12.4, 164.8), (4.1, -10.6, 165.5), (4.8, -8.5, 165.4), (5.5, -5.8, 165.6),
    # mond en kin
    (1.6, -12.8, 163.0), (2.9, -11.6, 163.0), (3.6, -10.2, 162.8), (4.5, -7.8, 162.9), (1.5, -12.2, 160.7), (2.9, -10.9, 160.7),
    # kaakhoek en kaaklijn
    (5.8, -3.8, 165.4), (5.45, -4.3, 163.7), (4.9, -5.6, 162.6), (4.1, -8.0, 161.1), (2.2, -10.9, 159.5),
    (2.8, -7.0, 160.4), (1.6, -9.2, 159.5), (3.6, -4.0, 161.8),
]

# hoogte: (halve breedte, voorkant y, achterkant y)
HALS = [
    (146, 6.6, -4.4, 7.4), (149, 6.3, -4.6, 7.9), (151, 6.0, -5.0, 8.3), (154, 5.6, -5.4, 7.6), (157, 5.2, -5.3, 5.2),
    (160, 4.9, -4.7, 0.9), (163, 4.4, -4.2, -0.4), (167, 4.2, -4.2, -0.4), (170, 3.4, -5.0, -0.4),
]

# groeven en ruggen, punt voor punt uit de kale beelden op de huid gelegd: scherpte, en per punt x, y, z, bereik en hoogte
GROEVEN = [
    # jukboog: een brede, zachte welving, met een ondiepe holte eronder
    (0, [(4.50, -10.60, 167.92, 1.2, 0), (5.42, -9.71, 168.47, 1.6, 0.04), (5.86, -8.62, 169.01, 1.7, 0.04), (6.15, -7.17, 169.50, 1.7, 0.08),
           (6.17, -5.70, 169.85, 1.5, 0.08), (6.23, -4.66, 170.01, 1.2, 0)]),
    (0, [(6.20, -5.72, 168.08, 1.3, -0.10), (5.83, -7.10, 167.36, 1.6, -0.22), (5.46, -8.50, 166.88, 1.7, -0.26), (4.99, -9.73, 166.56, 1.6, -0.16)]),
    (0, [(4.84, -10.3, 167.0, 1.4, -0.46), (4.80, -9.6, 166.03, 1.7, -0.64), (4.63, -8.6, 164.92, 1.7, -0.36), (4.70, -7.41, 163.91, 1.5, -0.16),
           (5.12, -6.46, 163.15, 1.2, 0)]),
    # wal: de rand naar de wang
    (0.5, [(1.52, -12.12, 169.76, 0.6, -0.10), (1.81, -11.97, 169.24, 0.6, -0.20), (2.38, -12.25, 168.76, 0.6, -0.26),
           (3.12, -12.14, 168.46, 0.6, -0.28), (3.83, -11.87, 168.46, 0.6, -0.26), (4.32, -11.72, 168.76, 0.6, -0.18),
           (4.67, -11.49, 169.13, 0.6, -0.08), (4.88, -11.17, 169.56, 0.6, 0)]),
    # neus-lippenplooi: één zachte vouw van de vleugel tot net buiten de mondhoek
    (0, [(2.70, -11.60, 167.40, 0.9, 0), (3.23, -11.35, 165.98, 1.0, 0.14), (3.76, -10.80, 164.56, 1.0, 0.20), (3.95, -9.80, 163.25, 0.9, 0.16),
           (3.95, -9.65, 161.99, 0.8, 0)]),
    (0.7, [(1.85, -12.0, 167.6, 0.6, -0.26), (2.10, -12.15, 166.85, 0.8, -0.54), (2.42, -11.84, 165.72, 0.85, -0.56),
           (2.90, -11.55, 164.72, 0.85, -0.50), (3.20, -11.23, 163.79, 0.8, -0.32), (3.34, -10.76, 162.66, 0.7, -0.20),
           (3.34, -10.52, 161.60, 0.6, -0.10), (3.20, -10.67, 160.69, 0.6, 0)]),
    # zachte hangwang boven de kaaklijn
    (0, [(3.7, -9.6, 162.6, 1.1, 0), (4.0, -9.0, 161.5, 1.2, 0.14), (4.3, -7.8, 161.6, 1.2, 0.14), (4.8, -6.4, 162.6, 1.1, 0)]),
    # onder en achter de kaakhoek valt de hals terug
    (0.1, [(5.90, -3.3, 166.2, 1.0, -0.20), (5.9, -3.3, 164.6, 1.2, -0.34), (5.6, -3.8, 162.8, 1.4, -0.32), (5.0, -5.2, 161.9, 1.4, -0.22),
           (4.2, -6.8, 161.0, 1.3, -0.12), (3.05, -7.8, 160.2, 0.9, 0)]),
    # hals: twee strengen losse huid van de kin naar het halskuiltje, met de kuil ertussen
    (0.1, [(1.15, -7.4, 159.2, 0.6, 0.12), (1.25, -6.6, 157.8, 0.6, 0.30), (1.35, -5.9, 156.2, 0.6, 0.34), (1.40, -5.6, 154.6, 0.6, 0.32),
           (1.35, -5.9, 153.0, 0.65, 0.28), (1.15, -6.5, 151.6, 0.65, 0.18), (0.9, -7.0, 150.6, 0.6, 0)]),
    (0, [(0.0, -6.9, 158.2, 0.8, -0.05), (0.00, -6.2, 156.2, 0.8, -0.12), (0.00, -5.4, 154.2, 0.9, -0.22), (0.00, -6.0, 151.9, 0.9, -0.30),
           (0.00, -7.2, 150.2, 0.8, 0)]),
    (0, [(2.45, -5.0, 158.4, 0.9, -0.10), (2.55, -5.0, 156.4, 1.0, -0.24), (2.4, -5.3, 154.6, 1.0, -0.24), (1.95, -6.0, 153.0, 0.8, 0)]),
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
    return uit + [(159, 4.3, -4.4, 4.0), (162, 3.0, -3.0, 1.9), (174, 1.5, -2.5, -0.5)]


# ---------------------------------------------------------------------------------------------------------------------
# De onderdelen

# hoogte: (halve breedte op de wang, y van de neusrug, y van de voet)
NEUSRUG = [(165.9, 1.05, -14.9, -12.0), (166.6, 1.40, -15.45, -12.0), (167.3, 1.45, -15.45, -12.0), (168.2, 1.22, -15.12, -12.0),
           (169.0, 1.05, -14.86, -12.0), (169.7, 0.92, -14.48, -12.0), (170.4, 0.85, -13.95, -12.1), (171.0, 0.90, -13.95, -12.3),
           (171.9, 0.95, -14.15, -12.6), (172.8, 0.8, -13.4, -12.6)]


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
    v.bol((0, -14.75, 166.62), (1.12, 1.12, 1.0), 0.9)
    v.bol((0, -14.75, 166.10), (0.66, 0.80, 0.60), 0.6)
    v.bol((0.45, -15.05, 166.50), (0.60, 0.60, 0.56), 0.6)
    v.bol((0, -13.7, 166.15), (0.70, 1.3, 0.52), 0.5)
    v.bol((0, -12.9, 166.0), (0.45, 0.8, 0.42), 0.6)
    v.bol((1.02, -13.7, 166.65), (0.66, 1.0, 0.52), 0.6, _draai((0, 0, 1), -18))
    v.bol((1.30, -13.35, 166.62), (0.50, 1.15, 0.92), 0.7, _draai((0, 0, 1), -14))
    # neusgaten, van voren net te zien
    v.bol((1.02, -13.92, 165.74), (0.38, 0.74, 0.42), 0.16, _draai((0, 0, 1), -16), af=True)
    v.bol((0.85, -13.5, 166.25), (0.26, 0.42, 0.45), 0.12, af=True)
    # groef tussen punt en vleugel, en boven en achter de vleugel
    v.streek([(0.98, -14.95, 165.9, 0.5, -0.06), (1.05, -14.85, 166.5, 0.6, -0.07), (1.30, -14.4, 167.15, 0.6, -0.08)])
    v.streek([(1.25, -14.6, 167.2, 0.40, -0.08), (1.65, -13.9, 167.75, 0.40, -0.20), (2.0, -13.1, 167.65, 0.40, -0.26), (2.2, -12.4, 166.9, 0.40, -0.28),
              (2.1, -12.2, 166.0, 0.40, -0.24), (1.8, -12.4, 165.4, 0.4, -0.10)], 0.5)


def _lidrand(x):
    """Hoogte van de bovenste en onderste ooglidrand bij een x, punt voor punt afgelezen uit de close-up."""
    boven = np.interp(x, OOG[0] + LID[0], OOG[2] + LID[1])
    onder = np.interp(x, OOG[0] + LID[0], OOG[2] + LID[2])
    return boven.astype(np.float32), onder.astype(np.float32)


def _oogbol_afstand(x, y, z):
    """Afstand tot de oogbol met de bolling van het hoornvlies, met het midden in de oorsprong."""
    bol = np.sqrt(x * x + y * y + z * z) - OOG_R
    return np.minimum(bol, np.sqrt(x * x + (y - HOORNVLIES[0]) ** 2 + z * z) - HOORNVLIES[1])


def _oog(v):
    c = OOG
    # het weefsel in de oogkas en de leden als een schil om de bol
    v.bol(c + (0, 0.05, 0), OOG_R + 0.24, 0.45)
    # traanheuvel en buitenhoek vullen
    v.bol(c + (-1.30, -0.30, -0.35), (0.50, 0.45, 0.45), 0.4)
    v.bol(c + (1.40, 0.15, -0.2), (0.45, 0.55, 0.5), 0.4)
    # de zak onder het oog: één losse kwab, onderaan het dikst
    v.bol(c + (0.05, -0.12, -1.15), (1.55, 0.80, 0.95), 0.7, _draai((0, 0, 1), 22))
    v.bol(c + (0.20, -0.12, -1.55), (1.25, 0.72, 0.60), 0.7, _draai((0, 0, 1), 22))
    v.bol(c + (0.80, 0.0, -1.25), (0.90, 0.80, 0.85), 0.6)
    # de kas aan de neuskant is gevuld
    v.bol((1.75, -11.75, 170.15), (0.75, 0.75, 0.95), 0.8)
    # buiten de ooghoek loopt de huid van de wenkbrauw zonder kuil over in het jukbeen
    v.bol((4.95, -9.85, 169.25), (0.80, 0.95, 0.75), 0.9)
    # de huid van de wenkbrauw hangt over het bovenlid, aan de buitenkant tot over de ooghoek
    v.buis([(0.80, -13.35, 171.00, 0.55), (1.7, -13.35, 171.15, 0.62), (2.7, -12.65, 171.40, 0.66), (3.7, -12.10, 171.12, 0.70),
            (4.6, -11.20, 170.72, 0.72), (5.25, -10.20, 170.12, 0.62), (5.75, -9.10, 169.45, 0.36)], 0.5, n=16)


def _oog_open(v):
    """Snijdt de oogspleet open en haalt de ruimte voor de oogbol uit de kop."""
    c = OOG
    i, x, y, z = v.blok(c - (1.9, 2.6, 1.6), c + (1.9, 1.5, 1.6))
    boven, onder = _lidrand(x)
    bol = _oogbol_afstand(x - c[0], y - c[1], z - c[2])
    # Voor de bol wijkt de spleet: onder als het platte, schuin aflopende randje van het lid, boven als ruimte voor de plooi.
    voor = np.where(y < c[1], np.clip(bol, 0, 0.9), 0) * np.interp(x - c[0], (-1.42, -0.75), (0, 1)).astype(np.float32)
    onder = onder - 0.45 * np.minimum(voor, 0.3)
    boven = boven + 0.5 * voor
    spleet = np.maximum(np.maximum(z - boven, onder - z), np.abs(x - c[0] - (LID[0, 0] + LID[0, -1]) / 2) - (LID[0, -1] - LID[0, 0]) / 2)
    # in de hoeken naast de bol is de spleet ondiep: daar ligt de traanheuvel
    bodem = np.interp(x - c[0], (-1.5, -1.0, -0.8, 0.8, 1.0, 1.3), (-0.80, -0.60, 0.1, 0.1, -0.30, -0.42)).astype(np.float32)
    spleet = np.maximum(spleet, y - c[1] - bodem)
    v.d[i] = -_vloei(-v.d[i], spleet, 0.07)
    # dikke lidranden: onder een richel met een vouw erachter, boven een rol aan de neuskant
    def langs(rij, punten):
        return [(c[0] + a, c[1] - 0.25 - math.sqrt(max(1.45 - a * a, 0.05)), c[2] + float(np.interp(a, LID[0], LID[rij])) + h, r, d) for a, h, r, d in punten]
    v.streek(langs(2, [(a, -0.13, 0.17, 0.06) for a in (-1.35, -0.8, -0.2, 0.4, 0.9, 1.3)]))
    v.streek(langs(2, [(a, -0.36, 0.20, -0.07) for a in (-1.35, -0.8, -0.2, 0.4, 0.9, 1.3)]), 0.6)
    v.buis([(c[0] + a, c[1] - math.sqrt(max(1.40 ** 2 - a * a - h * h, 0.62)), c[2] + h, r)
            for a, h, r in ((-1.75, -0.42, 0.08), (-1.42, -0.20, 0.13), (-1.06, 0.01, 0.16), (-0.75, 0.25, 0.17), (-0.40, 0.44, 0.17), (0, 0.50, 0.17))], 0.07)
    v.bol(c + (-1.20, -0.66, -0.36), (0.19, 0.17, 0.12), 0.05)
    # de plooi hangt los voor het lid: een dikke, ronde rand die in de wenkbrauw overgaat
    v.buis([(c[0] + a, c[1] + d - 0.20, c[2] + h + r + 0.42, r + 0.16) for a, h, d, r in PLOOI], 0.9, n=10)
    v.buis([(c[0] + a, c[1] + d, c[2] + h + r, r) for a, h, d, r in PLOOI], 0.10, n=10)
    # het onderlid hangt een fractie van de bol af
    ruimte = 0.012 + 0.03 * np.clip((c[2] - 0.2 - z) / 0.2, 0, 1)
    v.d[i] = np.maximum(v.d[i], ruimte - bol)


def _kaak(v):
    """De onderkaak als bot onder de huid: een rechte rand van de kaakhoek tot een vierkante kin met een punt."""
    v.buis([(5.25, -4.2, 166.4, 0.60), (5.15, -4.45, 164.6, 0.70), (4.95, -5.0, 163.55, 0.74), (4.55, -6.3, 162.75, 0.70), (3.8, -8.0, 161.8, 0.64), (2.8, -9.8, 160.75, 0.60),
            (2.1, -11.2, 160.1, 0.62), (1.0, -11.9, 159.65, 0.60), (0, -12.05, 159.58, 0.60)], 0.55)
    # kinknobbel: breed van voren, met een punt in het midden
    v.bol((0, -11.95, 160.4), (1.40, 0.96, 0.92), 0.7)
    v.bol((1.35, -11.6, 160.45), (0.95, 0.85, 0.85), 0.9)
    v.bult((0, -12.9, 160.3), (1.25, 1.3, 1.15), 0.06)


def _mond(v):
    y0 = -13.3
    # een lange, vlakke bovenlip en dunne lippen, strak dicht
    v.buis([(0, y0 + 0.24, 163.42, 0.20), (0.45, y0 + 0.26, 163.46, 0.20), (1.2, y0 + 0.52, 163.36, 0.17), (2.2, y0 + 1.25, 163.05, 0.10)], 0.5)
    v.buis([(0, y0 + 0.30, 162.78, 0.25), (0.8, y0 + 0.40, 162.78, 0.23), (1.4, y0 + 0.76, 162.74, 0.16), (1.9, y0 + 1.25, 162.66, 0.06)], 0.6)
    # lippenlijn: een echte vouw, met de hoeken omlaag
    v.streek([(0, y0 + 0.05, 163.10, 0.40, -0.34), (0.5, y0 + 0.07, 163.16, 0.40, -0.34), (1.3, y0 + 0.42, 163.08, 0.42, -0.36),
              (2.1, y0 + 1.05, 162.92, 0.45, -0.38), (2.55, y0 + 1.5, 162.72, 0.48, -0.36), (2.85, y0 + 1.85, 162.42, 0.50, -0.26), (3.1, y0 + 2.2, 162.0, 0.5, 0)], 1.0)
    v.streek([(0.5, y0 + 0.25, 163.16, 0.34, 0), (1.2, y0 + 0.5, 163.08, 0.36, -0.20), (2.0, y0 + 1.15, 162.94, 0.38, -0.24),
              (2.5, y0 + 1.6, 162.74, 0.38, -0.20), (2.95, y0 + 2.1, 162.3, 0.36, 0)], 1.0)
    # filtrum, de groef onder de onderlip en de kinknobbel
    v.streek([(0, -13.4, 165.3, 0.42, -0.13), (0, -13.4, 163.9, 0.42, -0.10)])
    v.streek([(0, -12.75, 161.50, 0.6, -0.16), (0.7, -12.65, 161.45, 0.6, -0.18), (1.35, -12.2, 161.2, 0.7, -0.20), (2.0, -11.7, 161.35, 0.8, -0.24),
              (2.6, -11.2, 161.7, 0.8, -0.12), (3.0, -10.9, 162.0, 0.7, 0)], 0.35)


def _gezicht(v):
    c = OOG

    def rond_oog(*punten):
        return [tuple(c + p[:3]) + tuple(p[3:]) for p in punten]
    # wenkbrauw: het kussen boven de overhangende rand, naar de neuswortel omlaag getrokken
    v.streek([(0.9, -13.6, 171.3, 0.9, 0.12), (1.9, -13.4, 171.4, 0.95, 0.34), (3.2, -12.9, 171.5, 1.0, 0.38), (4.5, -11.8, 171.3, 1.0, 0.28),
              (5.5, -10.3, 170.6, 0.9, 0.12), (6.0, -9.2, 169.9, 0.8, 0)])
    # frons: twee groeven tussen de wenkbrauwkussens, onderaan naar buiten gebogen
    v.bult((1.35, -13.7, 171.8), (1.05, 1.3, 1.5), 0.40)
    v.streek([(0.40, -13.6, 174.2, 0.30, 0), (0.42, -13.7, 173.3, 0.38, -0.22), (0.44, -13.8, 172.2, 0.42, -0.33), (0.50, -13.7, 171.4, 0.42, -0.33),
              (0.78, -13.4, 170.95, 0.42, -0.24), (1.3, -12.9, 170.7, 0.40, 0)], 1.0)
    # een tweede keer, smaller en dieper: van voren een donkere naad
    v.streek([(0.41, -13.6, 173.7, 0.30, 0), (0.42, -13.6, 173.2, 0.32, -0.16), (0.44, -13.7, 172.2, 0.36, -0.26), (0.49, -13.6, 171.4, 0.36, -0.26),
              (0.72, -13.4, 170.95, 0.34, -0.16), (1.1, -13.0, 170.75, 0.32, 0)], 1.0)
    v.streek([(0, -13.6, 170.55, 0.45, -0.14), (0.7, -13.3, 170.5, 0.45, -0.08), (1.2, -12.9, 170.5, 0.4, 0)], 0.5)
    # slaap: ingevallen achter de rand van voorhoofd, oogkas en jukboog
    v.streek([(5.6, -10.1, 171.4, 0.8, 0.12), (5.65, -9.5, 173.4, 1.3, 0.15), (5.4, -8.8, 175.6, 1.4, 0.09), (5.0, -8.6, 177.2, 1.2, 0)])
    v.streek([(6.1, -8.0, 171.3, 1.4, -0.06), (6.3, -7.3, 172.6, 2.1, -0.20), (6.4, -6.2, 174.4, 2.4, -0.12), (6.4, -5.2, 176.4, 2.0, 0)])
    for scherp, punten in GROEVEN:
        v.streek(punten, scherp)
    # kauwspier
    v.bult((5.7, -4.6, 164.4), (1.2, 1.6, 2.4), 0.12)


def _oor(v):
    """Oorschelp in eigen vlak: u naar achter, w omhoog, n van het hoofd af."""
    o = np.array([7.0, -3.05, 169.25])
    u = np.array([0.60, 0.80, 0.10])
    w = np.array([0.10, 0.12, 1.0])
    u /= np.linalg.norm(u)
    w -= u * (w @ u)
    w /= np.linalg.norm(w)
    n = np.cross(u, w)

    def p(a, b, h, *rest):
        return tuple(o + u * a * 1.40 + w * b + n * h) + rest
    # schijf: van de aanhechting tot de rand
    vlak = np.array([u, w, n])
    v.bol(p(0.35, 0.60, 0.0), (2.02, 2.85, 0.34), 0.25, vlak)
    v.bol(p(-0.05, -2.2, 0.02), (1.05, 1.10, 0.32), 0.4, vlak)  # oorlel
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
    v.buis([(4.2, -0.4, 169.8, 0.5), (4.75, 0.1, 167.2, 0.7), (4.05, -1.0, 161.5, 0.85), (3.6, -2.6, 157.0, 0.88), (2.7, -4.3, 153.6, 0.75),
            (1.55, -5.7, 151.0, 0.50), (1.15, -6.4, 149.6, 0.42)], 0.9)
    # tweede kop naar het sleutelbeen
    v.buis([(4.4, -1.6, 157.5, 0.6), (4.3, -3.0, 153.6, 0.5), (4.2, -4.6, 151.0, 0.38)], 0.9)
    # monnikskapspier
    v.buis([(2.0, -0.6, 167.0, 1.0), (2.4, -0.4, 161.5, 1.2), (3.2, 2.4, 156.6, 1.4), (5.2, 4.0, 153.0, 1.4), (10.5, 2.8, 150.4, 1.3)], 1.6)
    # strottenhoofd en adamsappel
    v.buis([(0, -7.0, 160.8, 1.0), (0, -5.55, 157.6, 0.95), (0, -4.6, 154.8, 0.75), (0, -4.9, 151.0, 0.70)], 1.2)
    v.bol((0, -5.85, 156.7), (0.75, 0.62, 1.10), 2.0)
    # slappe huid onder de kin
    v.streek([(0, -11.2, 159.4, 1.2, 0.02), (0, -9.4, 159.2, 1.3, 0.10), (0, -7.9, 158.8, 1.2, 0.08)])
    # sleutelbeenderen: van het kuiltje met een S-bocht naar buiten
    v.buis([(1.35, -6.95, 149.75, 0.66), (2.4, -7.1, 150.15, 0.56), (4.6, -6.85, 150.6, 0.47), (7.0, -5.4, 151.1, 0.44),
            (9.4, -3.5, 151.7, 0.50), (11, -2.4, 151.9, 0.5)], 0.55)
    v.bult((1.9, -7.6, 149.7), (1.3, 1.3, 1.0), 0.28)
    # halskuiltje, de holte boven het sleutelbeen, en de groef op het borstbeen
    v.bult((0, -6.4, 152.0), (1.35, 1.8, 3.0), -0.42)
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
    v.d = _vloei(v.d, kop, 0.9)
    _hals(v)
    _neus(v)
    _oog(v)
    _kaak(v)
    _mond(v)
    _gezicht(v)
    _oor(v)
    _oog_open(v)
    _rand(v)
    return v


# ---------------------------------------------------------------------------------------------------------------------
# Huidreliëf uit de kale beelden

# paspunten: plaats op het model (cm) en het beeldpunt in het kale beeld; daartussen buigt het beeld vloeiend mee
PASPUNTEN = {
    "voor": [
        ((-3.15, -12.2, 170.45), (417, 498)), ((3.15, -12.2, 170.45), (649, 487)), ((-1.75, -11.8, 170.05), (469, 509)), ((1.75, -11.8, 170.05), (601, 503)),
        ((-4.45, -11.2, 170.2), (379, 503)), ((4.45, -11.2, 170.2), (699, 494)), ((-3.1, -12.0, 168.35), (412, 579)), ((3.1, -12.0, 168.35), (657, 571)),
        ((-0.46, -13.9, 172.0), (504, 440)), ((0.46, -13.9, 172.0), (536, 440)), ((-1.8, -13.0, 166.6), (475, 640)), ((1.8, -13.0, 166.6), (606, 638)),
        ((0, -15.6, 165.75), (541, 676)), ((-2.9, -11.3, 163.0), (440, 772)), ((2.9, -11.3, 163.0), (664, 770)), ((0, -13.3, 163.3), (546, 757)),
        ((0, -12.8, 161.55), (550, 828)), ((0, -12.0, 159.5), (550, 911)), ((-3.34, -10.6, 162.0), (421, 790)), ((3.34, -10.6, 162.0), (671, 795)),
        ((-2.42, -11.9, 165.72), (449, 672)), ((2.42, -11.9, 165.72), (636, 672)), ((0, -12.6, 176.5), (521, 260)), ((-5.0, -10.0, 176.0), (340, 280)),
        ((5.0, -10.0, 176.0), (706, 275)), ((-5.7, -9.5, 171.6), (330, 455)), ((5.7, -9.5, 171.6), (742, 440)), ((-5.3, -7.0, 164.0), (338, 720)),
        ((5.3, -7.0, 164.0), (735, 715)), ((-1.35, -5.9, 154.0), (512, 1085)), ((1.35, -5.9, 154.0), (606, 1075)), ((0, -5.4, 156.5), (556, 1000))],
    "zij": [
        ((-5.0, -10.4, 169.9), (692, 492)), ((-4.0, -12.2, 168.35), (742, 559)), ((-1.8, -12.6, 166.6), (797, 625)), ((-1.0, -16.2, 166.6), (922, 620)),
        ((-2.9, -11.3, 163.0), (738, 770)), ((-2.42, -11.9, 165.72), (767, 672)), ((-3.34, -10.6, 162.0), (716, 805)), ((-1.0, -13.0, 160.3), (825, 850)),
        ((-1.0, -12.6, 161.6), (820, 805)), ((-5.2, -4.45, 163.4), (488, 772)), ((-4.0, -8.0, 161.3), (640, 845)), ((-5.6, -9.9, 174.0), (700, 340)),
        ((-6.6, -4.0, 176.0), (470, 270)), ((-6.4, -3.6, 170.0), (470, 500)), ((-3.0, -12.8, 171.4), (775, 440)), ((-6.2, -7.0, 169.6), (585, 510))],
}
# banden van het reliëf: breedte van de vouw in pixels en de diepte in cm bij één eenheid contrast
BANDEN = ((2.0, 0.08), (4.5, 0.20), (10.0, 0.30), (20.0, 0.18))


def _wazig(a, s):
    """Gaussisch vervagen met een standaardafwijking van s pixels, met de rand doorgetrokken."""
    n = int(3 * s + 1)
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
    k = (k / k.sum()).astype(np.float32)
    for as_ in (0, 1):
        a = np.moveaxis(a, as_, 0)
        q = np.pad(a, ((n, n), (0, 0)), mode="edge")
        uit = np.zeros_like(a)
        for i, w in enumerate(k):
            uit += w * q[i:i + len(a)]
        a = np.moveaxis(uit, 0, as_)
    return a


def _reliefkaart(foto):
    """Donker is diep: hoogte in cm uit de helderheid, per vouwbreedte los van de verlichting en de huidskleur eromheen."""
    licht = np.log(np.maximum(foto[:, :, :3] @ np.array([0.3, 0.55, 0.15]), 0.02)).astype(np.float32)
    kaart = np.zeros_like(licht)
    for s, diep in BANDEN:
        d = _wazig(licht, s * 0.6) - _wazig(licht, s * 2.2)
        # een vouw is dieper dan een richel hoog is
        # een vouw loopt door in één richting, een vlek of porie niet: alleen wat gericht is, telt mee
        g = _wazig(licht, s * 0.7)
        gy, gx = np.gradient(g)
        xx, yy, xy = (_wazig(a, s * 2.2 + 2) for a in (gx * gx, gy * gy, gx * gy))
        gericht = _zacht((np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) / (xx + yy + 1e-7) - 0.30) / 0.40)
        kaart += (0.2 + 0.8 * gericht) * diep * np.where(d < 0, 0.45 * np.tanh(d / 0.45), 0.22 * np.tanh(d / 0.35))
    return kaart


def _beeldpunt(naam, p):
    """Punten in cm van de referentieruimte naar pixels van een kaal beeld."""
    k = KAAL[naam]
    r, w, q = np.array(k["rechts"], np.float32), np.array(k["vooruit"], np.float32), p - np.array(k["doel"], np.float32)
    s = k["afstand"] / (k["afstand"] + q @ w)
    u, v, a = q @ r * s, q[:, 2] * s, -math.radians(k["kanteling"])
    return np.stack([k["punt"][0] + (u * math.cos(a) - v * math.sin(a)) * k["px_per_cm"],
                     k["punt"][1] - (u * math.sin(a) + v * math.cos(a)) * k["px_per_cm"]], 1)


def _gebogen(naam, q):
    """Verschuift beeldpunten van het model naar de overeenkomstige plek in de foto: een thin-plate spline door PASPUNTEN."""
    van = _beeldpunt(naam, np.array([a for a, _ in PASPUNTEN[naam]], np.float32)) / 100
    naar = np.array([b for _, b in PASPUNTEN[naam]], float) / 100

    def kern(a, b):
        r2 = ((a[:, None] - b[None]) ** 2).sum(-1)
        return r2 * np.log(r2 + 1e-9)
    n = len(van)
    m = np.zeros((n + 3, n + 3))
    m[:n, :n] = kern(van, van) + np.eye(n) * 0.02
    m[:n, n], m[:n, n + 1:] = 1, van
    m[n:, :n] = m[:n, n:].T
    w = np.linalg.solve(m, np.vstack([naar - van, np.zeros((3, 2))]))
    # de verschuiving is glad: een grof rooster volstaat
    x, y = np.arange(0, 1025, 16), np.arange(0, 1537, 16)
    g = np.stack(np.meshgrid(x, y, indexing="ij"), -1).reshape(-1, 2) / 100
    veld = (kern(g, van) @ w[:n] + w[n] + g @ w[n + 1:]).reshape(len(x), len(y), 2) * 100
    return q + np.stack([_bilineair(veld[:, :, i], q[:, 0] / 16, q[:, 1] / 16) for i in (0, 1)], 1)


def _bilineair(a, i, j):
    i, j = np.clip(i, 0, a.shape[0] - 1.001), np.clip(j, 0, a.shape[1] - 1.001)
    m, n = i.astype(int), j.astype(int)
    f, g = i - m, j - n
    return (a[m, n] * (1 - g) + a[m, n + 1] * g) * (1 - f) + (a[m + 1, n] * (1 - g) + a[m + 1, n + 1] * g) * f


def _relief(vol, laag, stap, map_ref, sterkte=1.0):
    """Drukt de vouwen uit de twee kale beelden in het hele veld (beide helften), voor zover de huid naar die camera kijkt."""
    foto = {n: _reliefkaart(_lees(_zoek(map_ref, k["bestand"]))) for n, k in KAAL.items()}
    band = np.abs(vol) < 0.5
    band[:1] = band[-1:] = False
    band[:, :1] = band[:, -1:] = False
    band[:, :, :1] = band[:, :, -1:] = False
    i = np.nonzero(band)
    n = np.stack([vol[tuple(b + (a == j) for a, b in enumerate(i))] - vol[tuple(b - (a == j) for a, b in enumerate(i))] for j in range(3)], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-6
    p = np.stack([laag[j] + stap * i[j] for j in range(3)], 1).astype(np.float32) - n * vol[i][:, None]
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    hoek = np.degrees(np.arctan2(np.abs(n[:, 0]), -n[:, 1]))
    recht = _zacht((0.85 - np.abs(n[:, 2])) / 0.35)
    neus = _zacht((2.1 - x) / 0.4) * _zacht((-y - 12.2) / 0.5) * _zacht((z - 166.0) / 0.4) * _zacht((171.5 - z) / 0.8)
    deel = _zacht((62 - 12 * neus - hoek) / (22 - 6 * neus))
    voor, zij = deel * recht, (1 - deel) * _zacht((125 - hoek) / 25) * recht * 1.35
    oog = np.hypot(np.hypot(x - OOG[0], y - OOG[1]), z - OOG[2])
    gelijk = _zacht((oog - 1.35) / 0.35)  # de lidranden en de oogbol blijven zoals ze zijn
    gelijk *= 1 - 0.8 * _zacht((z - 175.8) / 1.5)  # vlekken op de kruin zijn geen vouwen
    # schaduw is geen vouw: de binnenste ooghoek, de neusgaten en de lippenlijn, die al gevormd zijn, krijgen weinig reliëf
    gelijk *= 1 - 0.75 * np.exp(-((x - 1.65) / 0.55) ** 2 - ((z - 170.2) / 0.9) ** 2)
    gelijk *= 1 - np.exp(-((x - 1.05) / 1.0) ** 4 - ((z - 165.8) / 1.0) ** 4) * _zacht((-y - 12.6) / 0.6)
    gelijk *= 1 - 0.55 * np.exp(-((z - 163.0 + 0.05 * x * x) / 0.5) ** 2) * _zacht((2.7 - x) / 0.7)
    gelijk *= 1 - 0.8 * _zacht((1.1 - x) / 0.3) * _zacht((z - 170.6) / 0.4) * _zacht((173.8 - z) / 0.5)  # de fronsgroeven
    gelijk *= 1 - np.exp(-((x - 1.75) / 0.6) ** 4 - ((z - 167.2) / 1.3) ** 4) * _zacht((-y - 12.1) / 0.5)  # de rand van de neusvleugel
    hals = _zacht((y + 9.0) / 1.0) * _zacht((160.5 - z) / 0.8)
    voor *= hals * _zacht((3.8 - x) / 1.2) * _zacht((158.6 - z) / 0.8) * _zacht((z - 150.5) / 1.5) + (1 - hals)
    oorplek = _zacht((y + 5.1) / 0.6) * _zacht((z - 165.6) / 0.8)  # oor en hals: daar passen de beelden niet op het model
    zij *= (1 - oorplek) * _zacht((z - 161.2 + np.clip(-y - 5, 0, 6) * 0.3) / 2.0) * _zacht((-y - 3.6) / 2.6)
    voor *= 1 - _zacht((x - 6.3) / 0.4)
    zij *= _zacht((x - 0.7) / 0.5)  # langs de omtrek van het profiel telt de achtergrond mee
    voor *= np.where(z > 159, 0.2 + 0.8 * _zacht((z - 159.7) / 0.8), 1)  # de schaduw onder de kin
    h = np.zeros(len(p), np.float32)
    for naam, w in (("voor", voor), ("zij", zij)):
        aan = w > 0.01
        q = p[aan].copy()
        if naam == "zij":
            q[:, 0] = -np.abs(q[:, 0])
        q = _gebogen(naam, _beeldpunt(naam, q))
        h[aan] += w[aan] * _bilineair(foto[naam], q[:, 1] - 0.5, q[:, 0] - 0.5)
    h = 0.30 * np.tanh(h * gelijk * sterkte / 0.30)
    vol[i] -= h.astype(np.float32) * _zacht((0.5 - np.abs(vol[i])) / 0.2)


# ---------------------------------------------------------------------------------------------------------------------
# Naar Blender

def _scheef(p):
    """De kleine asymmetrie uit de close-up, in cm: neuspunt 2 mm naar zijn rechterkant, rechterooglid iets zwaarder."""
    def gewicht(c, r):
        q = np.minimum((((p - np.array(c)) / np.array(r)) ** 2).sum(1), 1)
        return (1 - q) ** 2
    p = p.copy()
    p[:, 0] -= 0.20 * gewicht((0, -14.6, 166.6), (3.2, 3.6, 4.2))
    p[:, 0] -= 0.22 * gewicht((0, -13.8, 172.0), (1.8, 2.2, 2.6))
    p[:, 2] += 0.13 * np.sin(1.3 * p[:, 0] + 0.8) * gewicht((0, -12.5, 175.0), (5.6, 6.0, 2.6))
    p[:, 2] -= 0.09 * gewicht((-3.4, -12.6, 171.6), (2.6, 2.4, 1.15))
    p[:, 2] -= 0.08 * gewicht((2.3, -12.2, 162.8), (1.6, 2.0, 1.3))
    return p


def _vrij_van_oog(p):
    """Duwt huid die door de asymmetrie in een oogbol zakte, terug tot net buiten de bol."""
    for s in (1, -1):
        c = OOG * (s, 1, 1)
        for m, straal in ((c, OOG_R + 0.012), (c + (0, HOORNVLIES[0], 0), HOORNVLIES[1] + 0.012)):
            r = np.linalg.norm(p - m, axis=1)
            diep = r < straal
            p[diep] = m + (p[diep] - m) * (straal / r[diep])[:, None]
    return p


def _raster_naar_mesh(v, map_ref=None):
    """Eén gesloten huid uit het veld, met het huidreliëf als er een map met beelden is. Geeft (punten in cm, vierhoeken) van het grootste eiland."""
    import openvdb
    vol = np.concatenate([v.d[:0:-1], v.d], 0)
    if map_ref:
        _relief(vol, np.array([-v.as_[0][-1], v.as_[1][0], v.as_[2][0]]), v.stap, map_ref)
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
    """Ruimt de collectie op en bouwt de huid en de ogen opnieuw. Geeft de cijfers van de mesh terug.

    Het huidreliëf komt uit de kale beelden in ../referenties en hoort bij de asymmetrie: links en rechts verschillen op de foto."""
    import os
    import bpy
    import blockout
    p, f, eilanden = _raster_naar_mesh(rooster(stap), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "referenties") if asymmetrie else None)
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
    """Bol met de oorsprong in het midden, een bol hoornvlies voorop, en eigen materialen voor iris en pupil."""
    import bmesh
    import bpy
    import blockout
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=96, radius=1)
    mesh = bpy.data.meshes.new(naam)
    for w in bm.verts:  # de pool naar voren (-Y)
        opzij = math.hypot(w.co.x, w.co.y)
        vlies = max(HOORNVLIES[1] ** 2 - (HOORNVLIES[0] * opzij) ** 2, 0) ** 0.5 - HOORNVLIES[0] * w.co.z
        w.co = type(w.co)((w.co.x, -w.co.z, w.co.y)) * max(OOG_R, vlies) / 100
    for vlak in bm.faces:
        m = vlak.calc_center_median() * 100
        r = math.hypot(m.x, m.z) if m.y < 0 else 9
        vlak.smooth = True
        vlak.material_index = 2 if r < PUPIL else 1 if r < IRIS else 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(blockout._materiaal("oog"))
    for stof, kleur in (("iris", (0.10, 0.055, 0.025, 1)), ("pupil", (0.005, 0.005, 0.005, 1))):
        mat = bpy.data.materials.get("LV01_" + stof) or bpy.data.materials.new("LV01_" + stof)
        mat.diffuse_color, mat.roughness = kleur, 0.1
        mesh.materials.append(mat)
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
        d = _oogbol_afstand(*((p - c) * 100).T)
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
# De camera's van de kale beelden: het beeldpunt van het doel, pixels per cm op die diepte, de kanteling in graden, de afstand in cm,
# het doel in cm van de referentieruimte, en de richtingen naar rechts in beeld en van de camera af.
KAAL = {
    "voor": {"bestand": "LV01-kaal-voor.png", "punt": (530.0, 497.5), "px_per_cm": 36.9, "kanteling": -1.0, "afstand": 125.0,
             "doel": (0, -12.0, 170.35), "rechts": (1, 0, 0), "vooruit": (0, 1, 0)},
    "zij": {"bestand": "LV01-kaal-zij.png", "punt": (780.0, 478.0), "px_per_cm": 37.8, "kanteling": -3.5, "afstand": 125.0,
            "doel": (0, -12.24, 170.35), "rechts": (0, -1, 0), "vooruit": (1, 0, 0)},
}
# de omtrek van het hoofd in de kale beelden, in pixels en per zone; kaakrand en kin van voren liggen voor de hals en zijn met het oog gelegd
OMTREK = {
    "voor": {
        "kruin": [[(360, 190), (374, 179), (388, 168), (402, 158), (416, 149), (430, 142), (444, 137), (458, 132), (472, 128), (486, 125),
            (500, 122), (514, 121), (528, 121), (542, 122), (556, 125), (570, 128), (584, 132), (598, 137), (612, 142), (626, 150), (640, 158),
            (654, 167), (668, 179), (682, 192), (696, 207)]],
        "slaap": [[(316, 240), (311, 249), (306, 258), (301, 267), (297, 276), (293, 285), (290, 294), (287, 303), (285, 312), (282, 321),
            (280, 330), (279, 339), (278, 348), (277, 357), (277, 366), (276, 375), (277, 384), (277, 393), (278, 402), (279, 411), (279, 420)], [
            (720, 240), (724, 249), (729, 258), (733, 267), (737, 276), (741, 285), (744, 294), (747, 303), (750, 312), (752, 321), (755, 330),
            (757, 339), (758, 348), (759, 357), (761, 366), (762, 375), (763, 384), (764, 393), (764, 402), (763, 411), (763, 420)]],
        "oor": [[(232, 440), (228, 449), (226, 458), (224, 467), (223, 476), (223, 485), (225, 494), (228, 503), (231, 512), (234, 521),
            (237, 530), (240, 539), (242, 548), (244, 557), (246, 566), (249, 575), (252, 584), (255, 593), (258, 602), (262, 611), (266, 620),
            (269, 629), (272, 638), (276, 647)], [(813, 435), (818, 444), (820, 453), (821, 462), (822, 471), (823, 480), (824, 489), (824, 498),
            (822, 507), (820, 516), (818, 525), (817, 534), (816, 543), (814, 552), (812, 561), (811, 570), (809, 579), (806, 588), (802, 597),
            (797, 606), (794, 615), (791, 624), (788, 633), (782, 642)]],
        "kaakhoek": [[(330, 675), (331, 684), (333, 693), (334, 702), (336, 711), (338, 720), (341, 729), (344, 738), (348, 747), (354, 756)], [
            (742, 665), (741, 674), (741, 683), (739, 692), (738, 701), (737, 710), (735, 719), (732, 728), (729, 737), (724, 746), (722, 755)]],
        "kaakrand": [[(372, 790), (384, 812), (400, 835), (420, 860), (445, 880)], [(675, 858), (692, 832), (705, 805), (716, 772)]],
        "kin": [[(470, 894), (495, 904), (530, 911), (560, 912), (595, 908), (625, 897), (652, 879)]],
        "hals": [[(361, 790), (362, 799), (364, 808), (365, 817), (366, 826), (368, 835), (369, 844), (371, 853), (373, 862)], [(722, 775),
            (722, 784), (721, 793), (721, 802), (720, 811), (719, 820), (719, 829)]],
    },
    "zij": {
        "voorhoofd": [[(711, 170), (723, 179), (733, 188), (743, 197), (752, 206), (760, 215), (768, 224), (774, 233), (779, 242), (785, 251),
            (790, 260), (794, 269), (800, 278), (803, 287), (804, 296), (810, 305), (812, 314), (813, 323), (818, 332)]],
        "wenkbrauwboog": [[(826, 350), (834, 359), (840, 368), (846, 377), (850, 386), (853, 395), (855, 404), (856, 413), (856, 422), (855, 431),
            (852, 440), (848, 449), (847, 458)]],
        "neusrug": [[(849, 482), (857, 491), (867, 500), (874, 509), (879, 518), (883, 527), (888, 536), (892, 545), (897, 554), (902, 563),
            (907, 572)]],
        "neuspunt": [[(916, 588), (920, 597), (924, 606), (926, 615), (925, 624), (923, 633), (918, 642)]],
        "bovenlip": [[(843, 668), (841, 677), (841, 686), (842, 695), (841, 704), (839, 713), (838, 722), (836, 731)]],
        "lippen": [[(831, 740), (828, 749), (829, 758), (833, 767), (831, 776), (828, 785)]],
        "kin": [[(823, 795), (820, 804), (820, 813), (823, 822), (827, 831), (829, 840), (830, 849), (829, 858), (827, 867), (823, 876),
            (818, 885), (811, 894)]],
        "onderkin": [[(640, 900), (650, 896), (660, 894), (670, 894), (680, 894), (690, 894), (700, 894), (710, 894), (720, 895), (730, 897),
            (740, 900), (750, 904), (760, 908), (770, 910), (780, 909), (790, 906)]],
        "hals": [[(608, 930), (605, 939), (603, 948), (601, 957), (599, 966), (597, 975), (595, 984), (592, 993), (589, 1002)]],
        "kruin": [[(330, 130), (344, 123), (358, 118), (372, 113), (386, 109), (400, 106), (414, 103), (428, 101), (442, 99), (456, 98), (470, 97),
            (484, 96), (498, 97), (512, 99), (526, 101), (540, 103), (554, 105), (568, 108), (582, 111), (596, 115), (610, 119), (624, 123),
            (638, 128), (652, 134), (666, 141), (680, 149), (694, 157)]],
        "achterhoofd": [[(250, 190), (240, 202), (230, 214), (222, 226), (215, 238), (208, 250), (203, 262), (198, 274), (193, 286), (188, 298),
            (183, 310), (179, 322), (174, 334), (171, 346), (167, 358), (164, 370), (162, 382), (160, 394), (159, 406), (159, 418), (160, 430),
            (161, 442), (171, 454), (173, 466), (174, 478), (175, 490)]],
        "nek": [[(184, 515), (189, 527), (195, 539), (202, 551), (212, 563), (219, 575), (225, 587), (231, 599), (236, 611), (241, 623),
            (247, 635), (251, 647), (254, 659), (257, 671), (259, 683), (261, 695), (263, 707), (264, 719), (263, 731), (263, 743), (265, 755),
            (265, 767), (263, 779), (260, 791)]],
    },
}
# De camera van LV01-gezicht.png, geschat uit pupillen, oren, neusbasis en mond: pixels per cm op ooghoogte, het beeldpunt
# midden tussen de ogen, de kanteling van het hoofd in graden en de afstand in cm.
CLOSE = {"bestand": "LV01-gezicht.png", "px_per_cm": 35.6, "midden": (540.0, 501.0), "kanteling": 3.7, "afstand": 125.0}


def _zoek(map_ref, naam):
    import os
    for pad, _, namen in os.walk(map_ref):
        if naam in namen and (naam.startswith("LV01") or "-Front" in naam or "zonder" in pad):
            return os.path.join(pad, naam)
    raise FileNotFoundError(naam)


def _lees(pad, kanalen=3):
    import bpy
    beeld = bpy.data.images.load(pad)
    beeld.colorspace_settings.name = "Non-Color"
    b, h = beeld.size
    a = np.empty(b * h * beeld.channels, np.float32)
    beeld.pixels.foreach_get(a)
    a = a.reshape(h, b, -1)[::-1, :, :kanalen].copy()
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

    def __init__(self, namen, kleuren, lampen, omgeving=0.25, azimut=0):
        import bmesh
        import bpy
        from mathutils import Matrix, Vector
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
            if stof in ("iris", "pupil"):  # anders wordt het zwart grijs van de witte omgeving
                b.inputs["Specular IOR Level"].default_value = 0.15
            self.weg.append((bpy.data.materials, m))
        knipsel = None
        for naam in namen:
            bron = bpy.data.objects[naam]
            data = bron.data
            if naam == "LV01_baard":  # de ruwe wenkbrauwen en bakkebaarden steken door de nieuwe huid
                data = data.copy()
                hoog = _naar_doel(np.array([[0, 0, 168.0]]))[0][2]
                bm = bmesh.new()
                bm.from_mesh(data)
                bmesh.ops.delete(bm, geom=[w for w in bm.verts if (bron.matrix_world @ w.co).z > hoog
                                                or any(bron.material_slots[q.material_index].name != "LV01_baard" for q in w.link_faces)], context="VERTS")
                bm.to_mesh(data)
                bm.free()
                knipsel = data
            o = bpy.data.objects.new("_studio_" + naam, data)
            o.matrix_world = bron.matrix_world.copy()
            for slot in o.material_slots:
                stof = slot.material.name.replace("LV01_", "") if slot.material else "huid"
                slot.link = "OBJECT"
                slot.material = mats.get(stof, mats["huid"])
            sc.collection.objects.link(o)
            self.weg.append((bpy.data.objects, o))
        if knipsel:
            self.weg.append((bpy.data.meshes, knipsel))
        a = math.radians(azimut)  # de lampen draaien mee met de camera
        for richting, sterkte, hoek in lampen:
            licht = bpy.data.lights.new("_studio", "SUN")
            licht.energy, licht.angle = sterkte, math.radians(hoek)
            o = bpy.data.objects.new("_studio_licht", licht)
            o.rotation_euler = (-(Matrix.Rotation(a, 3, "Z") @ Vector(richting))).to_track_quat("-Z", "Y").to_euler()
            sc.collection.objects.link(o)
            self.weg += [(bpy.data.objects, o), (bpy.data.lights, licht)]
        self.cam_data = bpy.data.cameras.new("_studio")
        self.cam = bpy.data.objects.new("_studio_cam", self.cam_data)
        sc.collection.objects.link(self.cam)
        sc.camera = self.cam
        self.weg += [(bpy.data.objects, self.cam), (bpy.data.cameras, self.cam_data)]

    def _schiet(self, b, h, kanalen=3):
        import os
        import bpy
        r = self.scene.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = b, h, 100
        pad = os.path.join(self.map, "_studio.png")
        r.filepath = pad
        bpy.ops.render.render(write_still=True, scene=self.scene.name)
        a = _lees(pad, kanalen)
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

    def close(self, schaal=1.0, vak=None):
        """De camera van LV01-gezicht.png; `vak` (links, boven, rechts, onder) in pixels van dat beeld rendert alleen een uitsnede."""
        from mathutils import Matrix
        b, h = 1024, 1536
        c = self.cam_data
        c.type, c.sensor_fit, c.sensor_height, c.sensor_width = "PERSP", "VERTICAL", 24, 24
        c.lens = 24 * CLOSE["px_per_cm"] * CLOSE["afstand"] / h
        c.shift_x, c.shift_y = (b / 2 - CLOSE["midden"][0]) / h, (CLOSE["midden"][1] - h / 2) / h
        m = _naar_doel(np.array([[0, -12.0, OOG[2]]], float))[0]
        self.cam.matrix_world = (Matrix.Translation((m[0], m[1] - CLOSE["afstand"] / 100, m[2]))
                                 @ Matrix.Rotation(math.radians(CLOSE["kanteling"]), 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "X"))
        if vak:
            r = self.scene.render
            r.use_border = r.use_crop_to_border = True
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = vak[0] / b, vak[2] / b, 1 - vak[3] / h, 1 - vak[1] / h
        a = self._schiet(round(b * schaal), round(h * schaal))
        c.shift_x = c.shift_y = 0
        return a

    def kaal(self, naam, schaal=1.0, vak=None):
        """De camera van een kaal beeld, met doorzichtige achtergrond: geeft rood, groen, blauw en alfa."""
        from mathutils import Matrix, Vector
        k, c, r = KAAL[naam], self.cam_data, self.scene.render
        b, h = 1024, 1536
        r.film_transparent, r.image_settings.color_mode = True, "RGBA"
        c.type, c.sensor_fit, c.sensor_height, c.sensor_width = "PERSP", "VERTICAL", 24, 24
        c.lens = 24 * k["px_per_cm"] * k["afstand"] / h
        c.shift_x, c.shift_y = (b / 2 - k["punt"][0]) / h, (k["punt"][1] - h / 2) / h
        a = math.radians(k["kanteling"])
        opzij, weg, op = Vector(k["rechts"]), Vector(k["vooruit"]), Vector((0, 0, 1))
        assen = Matrix((opzij * math.cos(a) + op * math.sin(a), op * math.cos(a) - opzij * math.sin(a), -weg)).transposed().to_4x4()
        m = Vector(_naar_doel(np.array([k["doel"]], float))[0]) - weg * k["afstand"] / 100
        self.cam.matrix_world = Matrix.Translation(m) @ assen
        r.use_border = r.use_crop_to_border = bool(vak)
        if vak:
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = vak[0] / b, vak[2] / b, 1 - vak[3] / h, 1 - vak[1] / h
        beeld = self._schiet(round(b * schaal), round(h * schaal), 4)
        c.shift_x = c.shift_y = 0
        return beeld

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


GRIJS = {"huid": ((0.42, 0.42, 0.42), 0.6), "oog": ((0.42, 0.42, 0.42), 0.4), "iris": ((0.12, 0.12, 0.12), 0.2),
         "pupil": ((0.01, 0.01, 0.01), 0.1)}
KLEUR = {"huid": ((0.36, 0.19, 0.115), 0.5), "oog": ((0.27, 0.21, 0.165), 0.2), "iris": ((0.055, 0.028, 0.012), 0.08),
         "pupil": ((0.002, 0.002, 0.002), 0.05),
         "haar": ((0.42, 0.38, 0.32), 0.7), "baard": ((0.42, 0.38, 0.32), 0.7)}
KLEI = {"huid": ((0.36, 0.36, 0.36), 0.85), "oog": ((0.62, 0.62, 0.62), 0.35), "iris": ((0.13, 0.13, 0.13), 0.25),
        "pupil": ((0.008, 0.008, 0.008), 0.2)}
# zacht licht van voor en boven, zoals in de kale beelden: (richting, sterkte, zachtheid in graden)
PORTRETLICHT = [((-0.25, -0.75, 1.15), 3.3, 22), ((0.6, -0.9, 0.3), 0.45, 50)]
PORTRETOMGEVING = 0.10
RUWKLEUR = dict(KLEUR, hemd=((0.36, 0.32, 0.24), 0.9), leer=((0.10, 0.055, 0.035), 0.7))
KOP = ("LV01_hoofd_hoog", "LV01_oog_l", "LV01_oog_r")
RUW = ("LV01_haar", "LV01_baard", "LV01_hemd", "LV01_schort_borst")  # van het ruwe model, alleen in de renders
OOGSTREEK = (320, 390, 760, 670)  # uitsnede van het kale vooraanzicht in pixels
GROND = np.array([0.40, 0.35, 0.29])  # achtergrond van de kale beelden
# bestand, azimut (geschat uit de pupillen), kolom van de as van het hoofd en rij van de ogen
DRIEKWART = (("Left-Front.png", 38, 525.0, 121.3), ("Right-Front.png", -38, 501.0, 121.3))


def panelen(map_uit, map_ref, welke=("kaal", "strijklicht", "ogen")):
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
        for extra in ((), RUW):
            st = _Studio(KOP + extra, RUWKLEUR, zacht, 0.35)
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
    if "kaal" in welke:
        for naam in KAAL:
            st = _Studio(KOP, KLEI, PORTRETLICHT, PORTRETOMGEVING, 0 if naam == "voor" else -60)
            st.map = map_uit
            try:
                beeld = st.kaal(naam)
            finally:
                st.ruim_op()
            foto, masker = _lees(_zoek(map_ref, KAAL[naam]["bestand"])), beeld[:, :, 3] > 0.5
            beeld = beeld[:, :, :3] * beeld[:, :, 3:] + GROND * (1 - beeld[:, :, 3:])
            getekend = beeld.copy()
            for lijnen in OMTREK[naam].values():
                for lijn in lijnen:
                    q = _verdicht(lijn).round().astype(int)
                    for i in (-1, 0, 1):
                        for j in (-1, 0, 1):
                            getekend[q[:, 1] + i, q[:, 0] + j] = (1, 0.1, 0.05)
            uit[naam] = _omtrek_afwijking(naam, masker)
            _bewaar(np.hstack([foto, beeld, getekend])[:1240], os.path.join(map_uit, "hoofd_kaal_%s.jpg" % naam))
    if "ogen" in welke:
        x0, y0, x1, y1 = OOGSTREEK
        st = _Studio(KOP, KLEI, PORTRETLICHT, PORTRETOMGEVING)
        st.map = map_uit
        try:
            beeld = st.kaal("voor", 4, OOGSTREEK)
        finally:
            st.ruim_op()
        foto = _uitsnede(_lees(_zoek(map_ref, KAAL["voor"]["bestand"])), x0 + (np.arange((x1 - x0) * 4) + 0.5) / 4, y0 + (np.arange((y1 - y0) * 4) + 0.5) / 4)
        _bewaar(np.hstack([foto, beeld[:, :, :3] * beeld[:, :, 3:] + GROND * (1 - beeld[:, :, 3:])]), os.path.join(map_uit, "hoofd_ogen.jpg"))
    if "driekwart" in welke:
        rijen, k = [], 26
        for bestand, azimut, kolom, rij in DRIEKWART:
            u, z = (np.arange(34 * k) + 0.5) / k - 17, 13.5 - (np.arange(38 * k) + 0.5) / k
            delen = [_uitsnede(_lees(_zoek(map_ref, bestand)), kolom + u * 1500 / 183, rij - z * 1500 / 183)]
            for extra in ((), RUW):
                st = _Studio(KOP + extra, RUWKLEUR, [((-0.25, -1.0, 0.9), 2.3, 25), ((0.7, -0.5, 0.3), 0.7, 40)], 0.3, azimut)
                st.map = map_uit
                try:
                    delen.append(st.ortho(azimut, (0, 0, OOG[2] - 5.5), 34, 38, k))
                finally:
                    st.ruim_op()
            rijen.append(np.hstack(delen))
        _bewaar(np.vstack(rijen), os.path.join(map_uit, "hoofd_driekwart.jpg"))
    return uit


def _verdicht(lijn):
    """Een gebroken lijn in pixels als punten van hoogstens een halve pixel uit elkaar."""
    p = np.array(lijn, float)
    return np.concatenate([a + (b - a) * np.linspace(0, 1, int(2 * np.linalg.norm(b - a)) + 2)[:, None] for a, b in zip(p[:-1], p[1:])])


def _omtrek_afwijking(naam, masker):
    """Afstand van de omtrek in het kale beeld tot die van de render, in cm per zone: (gemiddeld, grootste); + is model te groot."""
    rand = masker & ~(np.roll(masker, 1, 0) & np.roll(masker, -1, 0) & np.roll(masker, 1, 1) & np.roll(masker, -1, 1))
    ry, rx = np.nonzero(rand)
    k, uit = KAAL[naam], {}
    for zone, lijnen in OMTREK[naam].items():
        d = []
        for lijn in lijnen:
            q = _verdicht(lijn)[::4]
            if naam == "voor" and zone in ("kaakrand", "kin"):
                d += _dieptesprong(naam, q)
                continue
            for x, y in q:
                a = np.hypot(rx - x, ry - y).min() / k["px_per_cm"]
                d.append(a if masker[int(y), int(x)] else -a)
        d = np.array(d)
        uit[zone] = (round(float(d.mean()), 2), round(float(d[np.abs(d).argmax()]), 2)) if len(d) else None
    return uit


def _dieptesprong(naam, punten):
    """Zoekt bij punten op de kaakrand waar het model van kaak naar hals springt; afstand langs de normaal van de lijn, in cm."""
    import bpy
    from mathutils import Vector
    k, uit = KAAL[naam], []
    obj = bpy.data.objects["LV01_hoofd_hoog"]
    obj_boom = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = math.radians(k["kanteling"])
    doel = _naar_doel(np.array([k["doel"]], float))[0]
    r, w = np.array(k["rechts"], float), np.array(k["vooruit"], float)
    oog = doel - w * k["afstand"] / 100

    def diepte(q):
        u, v = (q[0] - k["punt"][0]) / k["px_per_cm"], -(q[1] - k["punt"][1]) / k["px_per_cm"]
        p = doel + (r * (u * math.cos(a) - v * math.sin(a)) + np.array([0, 0, 1.0]) * (u * math.sin(a) + v * math.cos(a))) / 100
        raak, plek, _, _ = obj_boom.ray_cast(Vector(oog), Vector(p - oog).normalized())
        return (plek - Vector(oog)).length * 100 if raak else 1e3
    for i, q in enumerate(punten):
        t = punten[min(i + 1, len(punten) - 1)] - punten[max(i - 1, 0)]
        n = np.array([-t[1], t[0]]) / np.linalg.norm(t)
        n *= 1 if n[1] > 0 else -1  # naar de hals toe
        s = np.arange(-45, 46)
        d = np.array([diepte(q + n * e) for e in s])
        sprong = np.diff(d)
        kans = np.nonzero(sprong > 0.8)[0]
        if len(kans):
            uit.append(float(s[kans[np.abs(s[kans]).argmin()]] + 0.5) / k["px_per_cm"])
    return uit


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
