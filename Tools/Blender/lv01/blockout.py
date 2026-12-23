"""Bouwt het ruwe model (blockout) van het level 1-personage in de collectie `LV01_blockout`.

Gebruik, in Blender met `scripts` op het pad:
    import blockout
    blockout.bouw()                                         # op Manny's gewrichten, uit de armature `Armature`
    blockout.bouw(blockout.GEWRICHTEN_REFERENTIE, "LV01_blockout_ref")   # op de gewrichten uit de beelden
    blockout.rok(False)             # het rokdeel van de schort verbergen
    blockout.controle(map)          # overlays en cijfers tegen de referentiebeelden
    blockout.afstanden()            # hoe diep elk gewricht van romp, hoofd, benen en linkerarm in het lichaam ligt

Ruimte: meters, Z omhoog, vloer op z = 0, het personage kijkt langs -Y, zijn linkerkant is +X.

Hoe het model aan de gewrichten hangt:
- Romp, hoofd, haar, broek en schort worden gebouwd op GEWRICHTEN_REFERENTIE, met doorsneden die in de A-pose-beelden
  gemeten zijn, en schuiven daarna alleen in de hoogte mee (klasse Pasvorm). Breedte en diepte blijven die van de
  referentie: de wervels hoeven alleen binnen het volume te liggen. Alleen de schoudertop gaat naar het schoudergewricht.
- De laarzen zijn stijf: ze schuiven en draaien plat over de vloer mee met enkel en bal van de voet.
- De linkerarm, de linkerhand en de hele robotarm worden rechtstreeks langs de doelgewrichten gebouwd, dus elke hoek
  en elke lengte kan. Elk deel van de robotarm is een los object met zijn oorsprong op het gewricht waar het om draait
  en zijn lokale Z-as langs de bot.
"""

import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

COLLECTIE = "LV01_blockout"

# Alle achteraanzichten en het overzichtsblad tonen evenwijdige bretels; True laat ze op de rug kruisen.
BRETELS_KRUISEN = False
# Hoeveel graden de hand om zijn lengteas naar voren draait (0: handrug recht naar voren, zoals in het vooraanzicht).
HANDROL_L = 15.0
HANDROL_R = 50.0


def _spiegel(helft):
    uit = dict(helft)
    for naam, (x, y, z) in helft.items():
        if naam.endswith("_l"):
            uit[naam[:-2] + "_r"] = (-x, y, z)
    return uit


# Gemeten in A_voor, A_achter, A_links en A_rechts (gemiddeld; de beelden verschillen onderling 1 tot 3 cm).
GEWRICHTEN_REFERENTIE = _spiegel({
    "pelvis": (0.0, 0.0, 0.980),
    "spine_01": (0.0, 0.0, 1.020),
    "spine_02": (0.0, 0.0, 1.080),
    "spine_03": (0.0, 0.005, 1.160),
    "spine_04": (0.0, 0.015, 1.250),
    "spine_05": (0.0, 0.025, 1.380),
    "neck_01": (0.0, 0.020, 1.545),
    "neck_02": (0.0, 0.000, 1.595),
    "head": (0.0, -0.015, 1.645),
    "clavicle_l": (0.020, 0.0, 1.495),
    "upperarm_l": (0.157, 0.025, 1.470),
    "lowerarm_l": (0.293, 0.045, 1.244),
    "hand_l": (0.420, 0.022, 1.055),
    "thigh_l": (0.090, 0.0, 0.940),
    "calf_l": (0.129, 0.0, 0.510),
    "foot_l": (0.1465, 0.010, 0.140),
    "ball_l": (0.1515, -0.120, 0.035),
})

KLEUREN = {
    "huid": (0.62, 0.38, 0.26, 1), "hemd": (0.60, 0.54, 0.42, 1), "broek": (0.17, 0.17, 0.18, 1),
    "leer": (0.27, 0.14, 0.08, 1), "laars": (0.20, 0.13, 0.09, 1), "zool": (0.10, 0.07, 0.05, 1),
    "haar": (0.62, 0.60, 0.56, 1), "baard": (0.66, 0.60, 0.52, 1), "stoppel": (0.60, 0.46, 0.36, 1), "roest": (0.33, 0.20, 0.13, 1),
    "staal": (0.42, 0.40, 0.38, 1), "koper": (0.62, 0.30, 0.12, 1), "messing": (0.62, 0.45, 0.20, 1),
    "rubber": (0.05, 0.05, 0.05, 1), "lamp": (1.0, 0.50, 0.05, 1), "oog": (0.75, 0.72, 0.66, 1),
}

# ---------------------------------------------------------------------------------------------------------------------
# Gemeten doorsneden, in centimeter.

# hoogte: (halve breedte, voorkant y, achterkant y) van romp met hemd, zonder de dikte van de schort
ROMP = [
    (106, 13.6, -11.6, 7.2), (110, 14.3, -12.4, 7.4), (113, 14.7, -12.5, 7.8), (116, 14.2, -12.3, 8.3),
    (119, 13.8, -12.4, 8.4), (122, 13.8, -12.5, 8.3), (125, 13.9, -12.4, 8.7), (128, 14.1, -12.3, 9.0),
    (131, 14.4, -12.2, 9.4), (134, 14.8, -12.1, 10.2), (137, 15.1, -12.0, 11.0), (140, 15.4, -11.8, 11.6),
    (143, 15.6, -11.3, 11.8), (146, 15.4, -10.1, 11.5), (149, 14.8, -8.5, 10.7), (151, 13.9, -7.4, 9.7),
    (153, 12.3, -6.4, 8.6), (155, 9.6, -5.4, 7.3), (157, 6.4, -5.0, 6.0),
]
# hoogte: (halve breedte, voorkant y, achterkant y)
NEK = [
    (151, 6.0, -5.0, 7.0), (154, 5.7, -5.6, 6.4), (157, 5.2, -6.4, 5.4), (160, 4.9, -7.0, 4.6), (163, 4.9, -7.4, 4.2),
    (167, 5.2, -7.0, 4.4),
]
HOOFD = [
    (160.0, 2.6, -11.6, -5.0), (161.0, 3.8, -12.3, -3.0), (162.5, 4.8, -12.5, -0.5), (164.0, 5.4, -12.3, 1.8),
    (165.5, 5.7, -12.2, 3.4), (167.0, 6.0, -12.0, 4.6), (168.5, 6.3, -11.8, 5.4), (170.0, 6.5, -11.8, 5.9),
    (172.0, 6.7, -12.3, 6.3), (174.5, 6.8, -12.2, 6.3), (177.0, 6.5, -11.2, 5.7), (179.0, 5.6, -9.5, 4.5),
    (180.5, 4.2, -7.4, 2.7), (181.5, 2.0, -4.8, 0.3),
]
# hoogte: (buitenkant x, binnenkant x, voorkant y, achterkant y) van een broekspijp, zonder de zakken
PIJP = [
    (26, 19.7, 9.0, -4.9, 6.9), (28, 21.6, 7.0, -5.8, 8.2), (30, 22.5, 6.5, -6.8, 8.8), (32, 21.6, 5.9, -6.4, 8.5),
    (34, 21.6, 6.2, -6.2, 9.0), (36, 22.2, 6.6, -6.9, 8.1), (38, 22.4, 6.3, -7.0, 8.3), (40, 22.0, 6.0, -6.9, 8.4),
    (42, 21.2, 5.9, -6.5, 8.8), (44, 20.9, 5.9, -6.4, 8.6), (46, 21.0, 5.7, -7.2, 8.4), (48, 20.7, 5.5, -7.8, 8.5),
    (50, 20.3, 5.5, -8.2, 8.3), (52, 20.3, 5.6, -8.4, 7.9), (54, 20.1, 5.5, -8.8, 8.0), (58, 19.3, 4.8, -9.2, 7.9),
    (62, 19.6, 4.2, -9.8, 7.6), (66, 19.6, 3.4, -10.3, 7.4), (70, 19.6, 2.9, -10.8, 7.7), (74, 19.7, 2.5, -11.0, 7.9),
    (78, 19.6, 1.9, -11.3, 7.9), (82, 19.3, 1.3, -11.4, 8.2), (86, 19.0, 0.8, -11.6, 8.4), (90, 18.7, 0.2, -11.8, 8.6),
    (94, 18.0, 0.2, -11.6, 8.6),
]
# hoogte: (halve breedte, voorkant y, achterkant y) van het heupdeel van de broek
HEUP = [
    (89.5, 18.0, -11.0, 8.2), (92, 18.3, -12.0, 8.7), (96, 17.8, -12.4, 9.3), (100, 17.3, -12.8, 9.5),
    (104, 16.7, -13.1, 9.3), (108, 16.0, -13.1, 8.3), (112, 15.2, -13.1, 7.9),
]
# hoogte: (buitenkant x, binnenkant x, voorkant y, achterkant y) van de laarsschacht
SCHACHT = [
    (9, 20.2, 9.8, -6.8, 7.0), (12, 19.7, 9.9, -7.2, 6.6), (14, 19.2, 9.7, -5.8, 6.4), (16, 19.6, 9.8, -5.0, 6.3),
    (18, 19.3, 10.0, -4.7, 6.1), (20, 19.2, 10.1, -4.6, 6.2), (24, 19.6, 9.7, -4.8, 6.7), (28, 19.4, 9.8, -4.6, 6.4),
]
# y: (halve breedte, bovenkant z) van de voet van de laars; de onderkant ligt op de zool
VOET = [
    (7.2, 2.6, 7.0), (6.2, 4.3, 10.5), (3.0, 5.0, 12.0), (0.0, 5.1, 13.2), (-4.0, 5.3, 13.4), (-7.0, 5.6, 11.8),
    (-10.0, 6.0, 10.0), (-13.0, 6.1, 9.2), (-16.0, 5.5, 8.6), (-18.2, 4.0, 7.4), (-19.2, 1.8, 5.8),
]
ZOOL = [(7.9, 3.2), (7.0, 5.0), (4.0, 5.9), (0.0, 5.9), (-4.0, 6.1), (-8.0, 6.7), (-12.0, 7.0), (-15.5, 6.3),
        (-18.2, 4.6), (-19.6, 2.2)]


# ---------------------------------------------------------------------------------------------------------------------
# Meshgereedschap: alles is een lijst punten en vlakken, met per vlak een materiaal.

class Net:
    def __init__(self):
        self.punten, self.vlakken, self.stof = [], [], []

    def voeg(self, punten, vlakken, stof):
        basis = len(self.punten)
        self.punten += [Vector(p) for p in punten]
        self.vlakken += [tuple(basis + i for i in v) for v in vlakken]
        self.stof += [stof] * len(vlakken)
        return self

    def net(self, ander):
        basis = len(self.punten)
        self.punten += [p.copy() for p in ander.punten]
        self.vlakken += [tuple(basis + i for i in v) for v in ander.vlakken]
        self.stof += ander.stof
        return self

    def loft(self, ringen, stof, sluit=False):
        """Verbindt ringen met evenveel punten; dekt de uiteinden af, of sluit de laatste ring op de eerste."""
        n, r = len(ringen[0]), len(ringen)
        punten = [p for ring in ringen for p in ring]
        vlakken = []
        for i in range(r if sluit else r - 1):
            j = (i + 1) % r
            vlakken += [(i * n + k, i * n + (k + 1) % n, j * n + (k + 1) % n, j * n + k) for k in range(n)]
        if not sluit:
            vlakken += [tuple(reversed(range(n))), tuple((r - 1) * n + k for k in range(n))]
        return self.voeg(punten, vlakken, stof)

    def buis(self, pad, stralen, stof, n=10):
        """Buis langs een pad; `stralen` is een getal of een lijst per punt. Het assenstelsel draait niet om het pad."""
        pad = [Vector(p) for p in pad]
        if not isinstance(stralen, (list, tuple)):
            stralen = [stralen] * len(pad)
        ringen, u = [], None
        for i, p in enumerate(pad):
            raak = (pad[min(i + 1, len(pad) - 1)] - pad[max(i - 1, 0)]).normalized()
            if u is None:
                u = raak.orthogonal().normalized()
            u = (u - raak * u.dot(raak)).normalized()
            v = raak.cross(u)
            ringen.append([p + (u * math.cos(h) + v * math.sin(h)) * stralen[i] for h in _hoeken(n)])
        return self.loft(ringen, stof)

    def bol(self, midden, stralen, stof, n=14, r=8):
        if not isinstance(stralen, (list, tuple)):
            stralen = (stralen,) * 3
        midden = Vector(midden)
        ringen = []
        for i in range(r + 1):
            b = math.pi * (0.03 + 0.94 * i / r)
            ringen.append([midden + Vector((stralen[0] * math.sin(b) * math.cos(h), stralen[1] * math.sin(b) * math.sin(h),
                                            -stralen[2] * math.cos(b))) for h in _hoeken(n)])
        return self.loft(ringen, stof)

    def doos(self, midden, half, stof, assen=None):
        assen = assen or Matrix.Identity(3)
        punten = [Vector(midden) + assen @ Vector((x * half[0], y * half[1], z * half[2]))
                  for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        vlakken = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return self.voeg(punten, vlakken, stof)

    def torus(self, midden, as_, straal, dikte, stof, n=20, m=8, boog=(0.0, 360.0), eerste=None):
        midden, as_ = Vector(midden), Vector(as_).normalized()
        u = (Vector(eerste) if eerste else as_.orthogonal()).normalized()
        v = as_.cross(u)
        rond = abs(boog[1] - boog[0]) >= 360
        stappen = n if rond else n + 1
        ringen = []
        for i in range(stappen):
            h = math.radians(boog[0] + (boog[1] - boog[0]) * i / n)
            uit = u * math.cos(h) + v * math.sin(h)
            ringen.append([midden + uit * (straal + dikte * math.cos(g)) + as_ * dikte * math.sin(g) for g in _hoeken(m)])
        return self.loft(ringen, stof, sluit=rond)

    def lap(self, bvh, stralen, dikte, stof, inzink=0.004, brug=0):
        """Plaat die een oppervlak volgt: `stralen` is een raster van (oorsprong, richting) dat op `bvh` geschoten wordt.

        `brug` is het aantal keren dat elk punt naar zijn hoogste buur optrekt, zodat stijf leer over holtes ligt."""
        rijen, kolommen = len(stralen), len(stralen[0])
        t = np.full((rijen, kolommen), np.nan)
        for i, rij in enumerate(stralen):
            for j, (o, d) in enumerate(rij):
                raak = bvh.ray_cast(Vector(o), Vector(d).normalized())
                if raak[0] is not None:
                    t[i, j] = raak[3]
        while np.isnan(t).any():
            gevuld = np.pad(t, 1, constant_values=np.nan)
            buren = np.stack([gevuld[:-2, 1:-1], gevuld[2:, 1:-1], gevuld[1:-1, :-2], gevuld[1:-1, 2:]])
            geldig = (~np.isnan(buren)).sum(0)
            if not geldig.any():
                raise ValueError("lap: geen enkele straal raakt het oppervlak")
            som = np.nansum(buren, axis=0)
            vul = np.isnan(t) & (geldig > 0)
            t[vul] = som[vul] / geldig[vul]
        for _ in range(brug):
            rand = np.pad(t, 1, mode="edge")
            gem = (rand[:-2, 1:-1] + rand[2:, 1:-1] + rand[1:-1, :-2] + rand[1:-1, 2:]) / 4
            t = np.minimum(t, gem)
        boven, onder = [], []
        for i, rij in enumerate(stralen):
            for j, (o, d) in enumerate(rij):
                o, d = Vector(o), Vector(d).normalized()
                boven.append(o + d * (t[i, j] - dikte))
                onder.append(o + d * (t[i, j] + inzink))
        return self.plaat(boven, onder, rijen, kolommen, stof)

    def plaat(self, boven, onder, rijen, kolommen, stof):
        n = rijen * kolommen
        vlakken = []
        for i in range(rijen - 1):
            for j in range(kolommen - 1):
                a, b, c, d = i * kolommen + j, i * kolommen + j + 1, (i + 1) * kolommen + j + 1, (i + 1) * kolommen + j
                vlakken += [(a, b, c, d), (n + d, n + c, n + b, n + a)]
        rand = [j for j in range(kolommen)] + [i * kolommen + kolommen - 1 for i in range(1, rijen)]
        rand += [(rijen - 1) * kolommen + j for j in range(kolommen - 2, -1, -1)]
        rand += [i * kolommen for i in range(rijen - 2, 0, -1)]
        for a, b in zip(rand, rand[1:] + rand[:1]):
            vlakken.append((b, a, n + a, n + b))
        return self.voeg(list(boven) + list(onder), vlakken, stof)

    def bvh(self):
        return BVHTree.FromPolygons(self.punten, self.vlakken)

    def pas(self, functie):
        self.punten = [Vector(functie(p)) for p in self.punten]
        return self


def _hoeken(n):
    return [2 * math.pi * i / n for i in range(n)]


def _ellips(hw, yf, yb, z, macht=2.3, n=32, x0=0.0):
    """Horizontale superelliptische doorsnede; invoer in meter."""
    cy, hd, uit = (yf + yb) / 2, (yb - yf) / 2, []
    for h in _hoeken(n):
        c, s = math.cos(h), math.sin(h)
        uit.append(Vector((x0 + hw * math.copysign(abs(c) ** (2 / macht), c),
                           cy + hd * math.copysign(abs(s) ** (2 / macht), s), z)))
    return uit


def _tabel(tabel, z):
    kol = list(zip(*tabel))
    return [float(np.interp(z, kol[0], k)) for k in kol[1:]]


def _naar_mesh(net, naam):
    mesh = bpy.data.meshes.new(naam)
    mesh.from_pydata([tuple(p) for p in net.punten], [], net.vlakken)
    stoffen = sorted(set(net.stof))
    for stof in stoffen:
        mesh.materials.append(_materiaal(stof))
    mesh.polygons.foreach_set("material_index", [stoffen.index(s) for s in net.stof])
    mesh.update()
    return mesh


def _materiaal(stof):
    naam = "LV01_" + stof
    mat = bpy.data.materials.get(naam) or bpy.data.materials.new(naam)
    mat.diffuse_color = KLEUREN[stof]
    mat.metallic = 0.6 if stof in ("roest", "staal", "koper", "messing") else 0.0
    mat.roughness = 0.55
    return mat


def versmelt(net, voxel, stof, glad=3):
    """Voegt overlappende volumes samen tot één gesloten net met vierkante vlakken (voxel-remesh plus gladstrijken)."""
    mesh = _naar_mesh(net, "LV01_tijdelijk")
    obj = bpy.data.objects.new("LV01_tijdelijk", mesh)
    bpy.context.scene.collection.objects.link(obj)
    try:
        mod = obj.modifiers.new("voxel", "REMESH")
        mod.mode = "VOXEL"
        mod.voxel_size = voxel
        if glad:
            zacht = obj.modifiers.new("glad", "SMOOTH")
            zacht.factor = 0.5
            zacht.iterations = glad
        diep = bpy.context.evaluated_depsgraph_get()
        diep.update()
        klaar = obj.evaluated_get(diep)
        res = klaar.to_mesh()
        uit = Net().voeg([v.co.copy() for v in res.vertices], [tuple(p.vertices) for p in res.polygons], stof)
        klaar.to_mesh_clear()
    finally:
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    return uit


def duw(net, midden, straal, vector):
    """Zachte penseelstreek: verschuift punten rond `midden` met een gaussische afname."""
    midden, vector = Vector(midden), Vector(vector)
    for p in net.punten:
        d2 = (p - midden).length_squared / (straal * straal)
        if d2 < 9:
            p += vector * math.exp(-d2)


# ---------------------------------------------------------------------------------------------------------------------
# Van de referentiegewrichten naar de doelgewrichten.

def _zacht(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


class Pasvorm:
    """Schuift wat in de referentieruimte gebouwd is naar de doelgewrichten, zonder de verhoudingen te veranderen."""

    def __init__(self, doel):
        self.ref = {k: Vector(v) for k, v in GEWRICHTEN_REFERENTIE.items()}
        self.doel = {k: Vector(doel[k]) for k in GEWRICHTEN_REFERENTIE}
        anker = ("pelvis", "neck_01", "neck_02", "head")
        self.hz = [self.ref[a].z for a in anker]
        self.hd = [self.doel[a].z - self.ref[a].z for a in anker]
        self.vast = all((self.ref[k] - self.doel[k]).length < 1e-6 for k in self.ref)

    def _hoogte(self, z):
        return float(np.interp(z, self.hz, self.hd))

    def romp(self, p):
        """Alleen de hoogte schuift. De schoudertop buiten de ribbenkast gaat naar het schoudergewricht."""
        if self.vast:
            return p
        kant = "_l" if p.x >= 0 else "_r"
        ds = self.doel["upperarm" + kant] - self.ref["upperarm" + kant]
        w = _zacht((abs(p.x) - 0.095) / 0.055) * _zacht((p.z - 1.450) / 0.050)
        return p + Vector((0, 0, self._hoogte(p.z))).lerp(ds, w)

    def hoofd(self, p):
        return p if self.vast else p + Vector((0, 0, self.hd[-1]))

    def been(self, p):
        """Broek: opzij langs knie en enkel, in de hoogte langs knie, heup en bekken; de zoom blijft op de laars."""
        if self.vast:
            return p
        kant = "_l" if p.x >= 0 else "_r"
        heup, knie, enkel = (self.doel[b + kant] - self.ref[b + kant] for b in ("thigh", "calf", "foot"))
        zk, zh = self.ref["calf" + kant].z, self.ref["thigh" + kant].z
        dx = float(np.interp(p.z, [0.30, zk, 0.84], [enkel.x, knie.x, 0.0]))
        dz = float(np.interp(p.z, [0.30, zk, zh, 1.02], [0.0, knie.z, heup.z, self._hoogte(1.02)]))
        return p + Vector((dx, 0, dz if p.z < 1.02 else self._hoogte(p.z)))

    def laars(self, p, kant):
        """Stijf: draait om de enkel in de richting van de bal van de voet en blijft op de vloer staan."""
        if self.vast:
            return p
        re, de = self.ref["foot" + kant], self.doel["foot" + kant]
        r, d = self.ref["ball" + kant] - re, self.doel["ball" + kant] - de
        hoek = math.atan2(d.y, d.x) - math.atan2(r.y, r.x)
        v = Vector((p.x - re.x, p.y - re.y, 0))
        c, s = math.cos(hoek), math.sin(hoek)
        return Vector((de.x + c * v.x - s * v.y, de.y + s * v.x + c * v.y, p.z))

    def riem(self, p):
        return p if self.vast else p + Vector((0, 0, self._hoogte(1.11)))


def _kader(van, naar, kant):
    """Assen van een armdeel: Z langs de bot, X naar buiten (van het lichaam af), Y naar achter."""
    s = 1 if kant == "_l" else -1
    z = (naar - van).normalized()
    x = Vector((s, 0, 0.6))
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    if s > 0:
        y = -y  # links zou Y anders naar voren wijzen; dit kader is gespiegeld en dient alleen om punten te plaatsen
    return x, y, z


# ---------------------------------------------------------------------------------------------------------------------
# De onderdelen. Alles in deze eerste reeks staat in de ruimte van de referentiegewrichten.

def _romp():
    ringen = []
    for z in np.linspace(1.06, 1.57, 35):
        hw, yf, yb = _tabel(ROMP, z * 100)
        krimp = 0.6 * (1 - _zacht((z - 1.50) / 0.04))
        ringen.append(_ellips((hw - krimp) / 100, (yf + krimp) / 100, (yb - krimp) / 100, z))
    net = Net().loft(ringen, "huid")
    net.loft([_ellips(hw / 100, yf / 100, yb / 100, z / 100, 2.1) for z, hw, yf, yb in NEK], "huid")
    for s in (-1, 1):
        # Sleutelbeen, halsspier en het schouderstuk van de monnikskapspier.
        net.buis([(s * 0.012, -0.066, 1.496), (s * 0.07, -0.062, 1.508), (s * 0.135, -0.020, 1.512)], 0.010, "huid", 8)
        net.buis([(s * 0.012, -0.070, 1.500), (s * 0.034, -0.058, 1.560), (s * 0.048, -0.020, 1.630)], 0.0115, "huid", 8)
        net.buis([(s * 0.03, 0.035, 1.555), (s * 0.09, 0.030, 1.512), (s * 0.14, 0.028, 1.490)], [0.03, 0.036, 0.036], "huid", 10)
    return versmelt(net, 0.0115, "huid", 2)


def _hemd(romp):
    """Het onderhemd: de romp 5 mm naar buiten, uitgeknipt langs de halslijn, de armsgaten en de onderrand."""
    def veld(p):
        x = abs(p.x)
        if p.y < 0.012:
            hals = 1.440 + 0.115 * (x / 0.066) ** 2.6
        else:
            hals = 1.530 + 0.030 * (x / 0.066) ** 2.6
        arm = 1.0
        if x > 0.06:
            arm = (math.hypot((p.y - 0.004) / 0.078, (p.z - 1.475) / 0.112) - 1) * 0.08
            arm = max(arm, 0.118 - x)
        return min(hals - p.z, arm, p.z - 1.085)

    bm = bmesh.new()
    punten = [bm.verts.new(p) for p in romp.punten]
    for v in romp.vlakken:
        bm.faces.new([punten[i] for i in v])
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * 0.0055
    waarde = {v: veld(v.co) for v in bm.verts}
    nieuw = set()
    for e in list(bm.edges):
        a, b = e.verts
        fa, fb = waarde[a], waarde[b]
        if (fa > 0) != (fb > 0):
            _, v = bmesh.utils.edge_split(e, a, min(max(fa / (fa - fb), 0.02), 0.98))
            waarde[v] = 0.0
            nieuw.add(v)
    for f in list(bm.faces):
        op_rand = [v for v in f.verts if v in nieuw]
        if len(op_rand) == 2:
            try:
                bmesh.utils.face_split(f, op_rand[0], op_rand[1])
            except ValueError:
                pass
    weg = [f for f in bm.faces if sum(waarde[v] for v in f.verts) <= 0]
    bmesh.ops.delete(bm, geom=weg, context="FACES")
    # Losse snippers weg: hou alleen het grootste eiland.
    rest, eilanden = set(bm.faces), []
    while rest:
        rij, eiland = [rest.pop()], []
        while rij:
            f = rij.pop()
            eiland.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in rest:
                        rest.remove(g)
                        rij.append(g)
        eilanden.append(eiland)
    eilanden.sort(key=len)
    for eiland in eilanden[:-1]:
        bmesh.ops.delete(bm, geom=eiland, context="FACES")
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0035)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.verts.index_update()
    uit = Net().voeg([v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces], "hemd")
    bm.free()
    return uit


def _hoofd():
    net = Net()
    net.loft([_ellips(hw / 100, yf / 100, yb / 100, z / 100, 2.25) for z, hw, yf, yb in HOOFD], "huid")
    # Neus, wenkbrauwboog, jukbeenderen, kaak, lippen, oren.
    net.buis([(0, -0.116, 1.722), (0, -0.131, 1.702), (0, -0.146, 1.680), (0, -0.140, 1.664)],
             [0.0075, 0.0095, 0.0125, 0.0085], "huid", 10)
    net.buis([(0, -0.108, 1.712), (0, -0.121, 1.692), (0, -0.124, 1.668)], [0.010, 0.0125, 0.0150], "huid", 10)
    net.buis([(-0.048, -0.106, 1.714), (-0.024, -0.121, 1.720), (0, -0.121, 1.717), (0.024, -0.121, 1.720),
              (0.048, -0.106, 1.714)], [0.006, 0.0095, 0.008, 0.0095, 0.006], "huid", 10)
    net.buis([(-0.024, -0.121, 1.634), (0, -0.129, 1.636), (0.024, -0.121, 1.634)], [0.004, 0.0075, 0.004], "huid", 8)
    net.bol((0, -0.116, 1.612), (0.020, 0.012, 0.014), "huid")
    for s in (-1, 1):
        net.bol((s * 0.0125, -0.130, 1.668), (0.0085, 0.010, 0.0085), "huid")
        net.bol((s * 0.042, -0.080, 1.678), (0.023, 0.029, 0.020), "huid")
        net.buis([(s * 0.056, -0.020, 1.655), (s * 0.048, -0.060, 1.628), (s * 0.022, -0.104, 1.609)], 0.011, "huid", 8)
        oor = Matrix.Rotation(math.radians(-10), 3, "X") @ Matrix.Rotation(math.radians(-s * 30), 3, "Z")
        schelp = Net().bol((0, 0, 0), (0.008, 0.019, 0.034), "huid").pas(
            lambda p: oor @ p + Vector((s * 0.0755, -0.012, 1.690)))
        net.net(schelp)
    uit = versmelt(net, 0.0052, "huid", 2)
    for s in (-1, 1):
        duw(uit, (s * 0.031, -0.120, 1.702), 0.0165, (0, 0.014, 0))  # oogkas
        duw(uit, (s * 0.050, -0.088, 1.655), 0.018, (-s * 0.0045, 0.003, 0))  # holle wang
        duw(uit, (s * 0.066, -0.070, 1.735), 0.026, (-s * 0.005, 0, 0))  # slaap
        duw(uit, (s * 0.086, -0.018, 1.692), 0.012, (-s * 0.003, 0, 0))  # oorschelp
    return uit


def _ogen():
    net = Net()
    for s in (-1, 1):
        m = Vector((s * 0.031, -0.0965, 1.7025))
        net.bol(m, 0.0125, "oog", 14, 10)
        net.bol(m + Vector((0, -0.0103, 0)), (0.0055, 0.0030, 0.0055), "rubber", 12, 6)
        # Oogleden: bolschillen boven en onder een smalle spleet.
        for hoeken in (np.linspace(12, 85, 6), np.linspace(-85, -16, 6)):
            buiten, binnen = [], []
            for v in hoeken:
                for h in np.linspace(-85, 85, 13):
                    a, b = math.radians(v * (1 - 0.35 * (h / 85) ** 2) if abs(v) < 20 else v), math.radians(h)
                    d = Vector((math.cos(a) * math.sin(b), -math.cos(a) * math.cos(b), math.sin(a)))
                    buiten.append(m + d * 0.0150)
                    binnen.append(m + d * 0.0127)
            net.plaat(buiten, binnen, 6, 13, "huid")
    return net


def _haar(schedel):
    """Schil rond de zijkanten en de achterkant, met een kale kruin, en plukken die naar buiten en omlaag vallen."""
    net, midden = Net(), Vector((0, -0.028, 0))

    def straal(hoek, z):
        d = Vector((math.sin(math.radians(hoek)), -math.cos(math.radians(hoek)), 0))
        return (midden + d * 0.4 + Vector((0, 0, z)), -d)

    raster = []
    for z in np.linspace(1.790, 1.625, 11):
        # De haarlijn wijkt boven de slapen en loopt achter het oor omlaag.
        begin = 78 if z > 1.735 else 78 + (1.735 - z) / 0.03 * 11
        begin = min(begin, 112)
        raster.append([straal(h, z) for h in np.linspace(begin, 360 - begin, 25)])
    net.lap(schedel, raster, 0.013, "haar", inzink=0.006)
    schil = versmelt(net, 0.006, "haar", 3)
    kans = random.Random(65)
    plukken = Net()
    for rij, (z0, aantal, lengte) in enumerate(((1.790, 30, 0.120), (1.765, 38, 0.130), (1.730, 38, 0.120), (1.690, 32, 0.095), (1.655, 24, 0.070))):
        for i in range(aantal):
            begin = 72 if z0 > 1.73 else 100
            hoek = begin + (360 - 2 * begin) * (i + 0.5 + kans.uniform(-0.35, 0.35)) / aantal
            z = z0 + kans.uniform(-0.012, 0.012)
            o, d = straal(hoek, z)
            raak = schedel.ray_cast(o, d)
            if raak[0] is None:
                continue
            uit = (-d + Vector((0, 0.35, 0))).normalized()
            opzij = abs(math.sin(math.radians(hoek)))  # 1 naast het oor, 0 achteraan; opzij is het haar korter
            ver = lengte * kans.uniform(0.70, 1.15) * (1 - 0.30 * opzij)
            wijd = kans.uniform(0.012, 0.050)
            krul = kans.uniform(-0.010, 0.010)
            p0 = raak[0] - uit * 0.004
            zij = Vector((-uit.y, uit.x, 0)) * kans.uniform(-0.02, 0.02)
            pad = [p0, p0 + uit * wijd * 0.75 + Vector((0, 0, -ver * 0.06)),
                   p0 + uit * wijd + zij * 0.5 + Vector((0, 0, -ver * 0.42)),
                   p0 + uit * (wijd * 0.90 + krul) + zij + Vector((0, 0, -ver * 0.75)),
                   p0 + uit * (wijd * 0.85 - krul) + zij * 1.5 + Vector((0, 0, -ver))]
            dik = kans.uniform(0.0045, 0.0085)
            plukken.buis(pad, [dik * 0.8, dik, dik * 0.85, dik * 0.5, 0.0008], "haar", 5)
    # Dunne plukken van de haarlijn naar achter over de schedel; de kruin blijft vrij.
    for i in range(20):
        x = -0.054 + 0.108 * (i + kans.uniform(0.1, 0.9)) / 20
        pad, zwaai, terug = [], kans.uniform(-0.012, 0.012), kans.uniform(0.0, 0.016)
        for k, y in enumerate((-0.088 + terug, -0.062 + terug, -0.035, -0.008 + terug)):
            xk = x * (1 + 0.10 * k) + zwaai * k / 3
            raak = schedel.ray_cast(Vector((xk, y, 2.0)), Vector((0, 0, -1)))
            if raak[0] is not None:
                pad.append(raak[0] + Vector((0, 0, (-0.001, 0.003, 0.005, 0.003)[k])))
        if len(pad) == 4:
            plukken.buis(pad, [0.0015, 0.0042, 0.0042, 0.0010], "haar", 5)
    return schil.net(plukken)


def _baard(schedel):
    net = Net()
    ringen = [(1.630, 0.026, -0.129, -0.100), (1.617, 0.032, -0.135, -0.090), (1.604, 0.030, -0.137, -0.088),
              (1.592, 0.022, -0.137, -0.095), (1.580, 0.012, -0.134, -0.105), (1.570, 0.003, -0.129, -0.120)]
    net.loft([_ellips(hw, yf, yb, z, 2.0, 16) for z, hw, yf, yb in ringen], "baard")
    for s in (-1, 1):
        net.buis([(s * 0.001, -0.129, 1.652), (s * 0.016, -0.128, 1.648), (s * 0.030, -0.119, 1.634),
                  (s * 0.036, -0.115, 1.612), (s * 0.034, -0.112, 1.598)], [0.0065, 0.0085, 0.0085, 0.0065, 0.003], "baard", 10)
    uit = versmelt(net, 0.0042, "baard", 1)
    midden = Vector((0, -0.030, 0))
    for s in (-1, 1):
        # Stoppelbaard op de kaak: een dun vlak dat naar het oor toe oploopt.
        raster = []
        for t in np.linspace(0, 1, 5):
            rij = []
            for u in np.linspace(0, 1, 9):
                h = math.radians(24 + 56 * u)
                d = Vector((s * math.sin(h), -math.cos(h), 0))
                z = (1.632 + 0.040 * u ** 1.5) * (1 - t) + (1.606 + 0.030 * u ** 1.5) * t
                rij.append((midden + d * 0.4 + Vector((0, 0, z)), -d))
            raster.append(rij)
        uit.lap(schedel, raster, 0.0022, "stoppel")
        # Wenkbrauwen.
        uit.buis([(s * 0.012, -0.129, 1.718), (s * 0.028, -0.129, 1.7245), (s * 0.044, -0.116, 1.721), (s * 0.052, -0.104, 1.713)],
                 [0.0035, 0.0048, 0.0042, 0.0015], "baard", 8)
    return uit


def _broek():
    """Pijpen en heupdeel tot één gesloten volume, daarna de zakken erop."""
    net = Net()
    for s in (-1, 1):
        ringen = []
        for z in np.arange(26, 94.1, 1.0):
            bu, bi, yf, yb = _tabel(PIJP, z)
            ring = _ellips((bu - bi) / 200, yf / 100, yb / 100, z / 100, 2.35, 28, s * (bu + bi) / 200)
            if z < 58:
                # Scheve plooien onderaan, die met de hoek verschuiven.
                kracht = 0.0035 * _zacht((58 - z) / 20)
                as_ = Vector((s * (bu + bi) / 200, (yf + yb) / 200, z / 100))
                for p in ring:
                    v = p - as_
                    p += v.normalized() * kracht * math.sin(z * 0.75 + 2.2 * math.atan2(v.y, s * v.x))
            ringen.append(ring)
        net.loft(ringen, "broek")
    net.loft([_ellips(hw / 100, yf / 100, yb / 100, z / 100, 2.4) for z, hw, yf, yb in HEUP], "broek")
    broek = versmelt(net, 0.0125, "broek", 1)
    vlak = broek.bvh()

    def om_been(s, a0, a1, z0, z1, rijen, kolommen):
        raster = []
        for z in np.linspace(z1, z0, rijen):
            bu, bi, yf, yb = _tabel(PIJP, z * 100)
            as_ = Vector((s * (bu + bi) / 200, (yf + yb) / 200, z))
            rij = []
            for a in np.linspace(math.radians(a0), math.radians(a1), kolommen):
                d = Vector((s * math.cos(a), -math.sin(a), 0))
                rij.append((as_ + d * 0.4, -d))
            raster.append(rij)
        return raster

    for s in (-1, 1):
        broek.lap(vlak, om_been(s, -28, 62, 0.688, 0.872, 7, 9), 0.013, "broek", brug=3)
        broek.lap(vlak, om_been(s, -31, 65, 0.818, 0.884, 4, 9), 0.018, "broek", brug=3)
        for x0, x1, z0, z1, dik in ((0.026, 0.145, 0.945, 1.050, 0.005), (0.023, 0.148, 1.026, 1.068, 0.008)):
            raster = [[((s * x, 0.6, z), (0, -1, 0)) for x in np.linspace(x0, x1, 7)] for z in np.linspace(z1, z0, 5)]
            broek.lap(vlak, raster, dik, "broek", brug=2)
    # Gulp.
    broek.lap(vlak, [[((x, -0.6, z), (0, 1, 0)) for x in (-0.018, 0.0, 0.018)] for z in np.linspace(1.09, 0.93, 6)],
              0.004, "broek", brug=2)
    return broek


def _laars(s):
    net = Net()
    net.loft([_ellips((bu - bi) / 200, yf / 100, yb / 100, z / 100, 2.2, 24, s * (bu + bi) / 200)
              for z, bu, bi, yf, yb in SCHACHT], "laars")
    x0, ringen = s * 0.153, []
    for y, hw, top in VOET:
        hoog, laag, ring = top / 100, 0.028, []
        for h in _hoeken(20):
            c, sn = math.cos(h), math.sin(h)
            ring.append(Vector((x0 + hw / 100 * math.copysign(abs(c) ** 0.75, c), y / 100,
                                (hoog + laag) / 2 + (hoog - laag) / 2 * math.copysign(abs(sn) ** 0.85, sn))))
        ringen.append(ring)
    net.loft(ringen, "laars")
    laars = versmelt(net, 0.0075, "laars", 2)
    vlak = laars.bvh()

    def zool(y0, y1, z0, z1, rand):
        ys = np.linspace(y1, y0, 14)
        tab = sorted((y, b) for y, b in ZOOL)
        b = [float(np.interp(y * 100, [t[0] for t in tab], [t[1] for t in tab])) / 100 + rand for y in ys]
        omtrek = [(x0 + bi, y) for y, bi in zip(ys, b)] + [(x0 - bi, y) for y, bi in reversed(list(zip(ys, b)))]
        laars.loft([[Vector((x, y, z)) for x, y in omtrek] for z in (z0, z1)], "zool")

    zool(-0.196, 0.079, 0.018, 0.038, 0.0)
    zool(-0.192, -0.052, 0.0, 0.020, 0.0)
    zool(-0.020, 0.080, 0.0, 0.020, 0.001)
    # Riempje rond de schacht, met gesp aan de buitenkant.
    raster = []
    for z in (0.232, 0.222, 0.211):
        bu, bi, yf, yb = _tabel(SCHACHT, z * 100)
        as_ = Vector((s * (bu + bi) / 200, (yf + yb) / 200, z))
        raster.append([(as_ + Vector((math.cos(h), math.sin(h), 0)) * 0.3, Vector((-math.cos(h), -math.sin(h), 0)))
                       for h in np.linspace(0, 2 * math.pi * 0.999, 25)])
    laars.lap(vlak, raster, 0.007, "leer")
    laars.doos((s * 0.205, -0.002, 0.2215), (0.004, 0.015, 0.014), "messing")
    # Veters: kruisjes over de wreef.
    for i in range(6):
        z = 0.108 + i * 0.019
        for r in (-1, 1):
            pad = []
            for t in (-1, -0.4, 0.4, 1):
                raak = vlak.ray_cast(Vector((x0 - s * 0.006 + t * 0.026, -0.5, z + r * t * 0.009)), Vector((0, 1, 0)))
                if raak[0] is not None:
                    pad.append(raak[0] + Vector((0, -0.001, 0)))
            if len(pad) == 4:
                laars.buis(pad, 0.0022, "rubber", 6)
    return laars


def _riem(broek_romp):
    net, raster = Net(), []
    for z in (1.133, 1.115, 1.097):
        raster.append([(Vector((0.6 * math.cos(h), -0.024 + 0.6 * math.sin(h), z)), Vector((-math.cos(h), -math.sin(h), 0)))
                       for h in np.linspace(0, 2 * math.pi * 0.9995, 49)])
    net.lap(broek_romp, raster, 0.006, "leer", brug=6)
    y = min(p.y for p in net.punten if abs(p.x) < 0.02)
    for x, z, hx, hz in ((-0.013, 1.115, 0.003, 0.018), (0.013, 1.115, 0.003, 0.018), (0, 1.131, 0.016, 0.003),
                         (0, 1.099, 0.016, 0.003)):
        net.doos((x, y - 0.003, z), (hx, 0.004, hz), "messing")
    return net


def _schort_borst(lijf):
    """Borststuk en bretels. De bretels lopen over de schouders en aan de achterkant naar de riem."""
    net = Net()
    raster = [[((x * (1.0 + 0.04 * (1.41 - z) / 0.3), -0.6, z), (0, 1, 0)) for x in np.linspace(-0.090, 0.090, 13)]
              for z in np.linspace(1.412, 1.105, 15)]
    net.lap(lijf, raster, 0.007, "leer", brug=12)
    zak = [[((x, -0.6, z), (0, 1, 0)) for x in np.linspace(-0.058, 0.058, 7)] for z in np.linspace(1.348, 1.225, 6)]
    net.lap(lijf, zak, 0.011, "leer", brug=12)

    def straal(x, y, z, hoek):
        d = Vector((0, -math.cos(hoek), math.sin(hoek)))
        return (Vector((x, y, z)) + d * 0.4, -d)

    for s in (-1, 1):
        baan = [(0.078, 1.395, 0.0), (0.078, 1.43, 0.0), (0.077, 1.455, 0.0)]
        baan += [(0.077 - 0.007 * math.sin(h), 1.455, h) for h in np.linspace(0.2, math.pi - 0.15, 14)]
        onder = -0.055 if BRETELS_KRUISEN else 0.060
        baan += [(0.076 + (onder - 0.076) * t, 1.455 - 0.335 * t, math.pi) for t in np.linspace(0.0, 1.0, 14)]
        raster = [[straal(s * x + b, 0.015, z, h) for b in (-0.0165, 0.0, 0.0165)] for x, z, h in baan]
        net.lap(lijf, raster, 0.0075 if s > 0 else 0.0065, "leer", inzink=0.006, brug=2)
        for x, z, h, hx, hz in ((0.078, 1.437, 0.0, 0.020, 0.012), (0.078, 1.396, 0.0, 0.012, 0.012),
                                (0.076 + (onder - 0.076) * 0.40, 1.321, math.pi, 0.020, 0.012)):
            raster = [[straal(s * x + b, 0.015, z + c, h) for b in (-hx, 0, hx)] for c in (hz, 0, -hz)]
            net.lap(lijf, raster, 0.0125, "messing", brug=2)
    return net


def _schort_rok():
    """Twee banen vooraan en twee achteraan, met een gerafelde onderrand; hangt los van de broek aan de riem."""
    net, kans = Net(), random.Random(7)
    # naam: (kant vooraan of achteraan, x links/rechts bovenaan, x links/rechts onderaan, onderkant z)
    banen = (
        (-1, (-0.066, 0.040), (-0.040, 0.010), 0.150, (1.112, 0.0)),
        (-1, (0.030, 0.160), (0.122, 0.222), 0.275, (1.112, 0.0)),
        (1, (-0.158, -0.006), (-0.150, -0.078), 0.300, (1.112, 0.0)),
        (1, (0.006, 0.158), (0.085, 0.215), 0.285, (1.112, 0.0)),
    )
    diepte_voor = ([0.10, 0.30, 0.45, 0.70, 0.95, 1.115], [-0.185, -0.172, -0.165, -0.158, -0.152, -0.146])
    diepte_achter = ([0.10, 0.45, 0.70, 0.95, 1.04, 1.115], [0.128, 0.120, 0.112, 0.112, 0.108, 0.092])
    for kant, boven, beneden, eind, (top, _) in banen:
        rijen, kolommen = 22, 13
        rafel = [kans.uniform(-0.035, 0.030) for _ in range(kolommen)]
        voor, achter = [], []
        for i in range(rijen):
            t = i / (rijen - 1)
            for j in range(kolommen):
                u = j / (kolommen - 1)
                onder = eind + rafel[j]
                z = top + (onder - top) * t
                x = (boven[0] + (boven[1] - boven[0]) * u) * (1 - t) + (beneden[0] + (beneden[1] - beneden[0]) * u) * t
                hw = float(np.interp(z * 100, [30, 60, 90, 112], [24.0, 21.5, 20.0, 16.6])) / 100
                rond = (1 - min(abs(x) / hw, 0.985) ** 2.5) ** (1 / 2.5)  # rond de heup naar achter gebogen
                y = float(np.interp(z, *(diepte_voor if kant < 0 else diepte_achter)))
                y = -0.02 + (y + 0.02) * (0.35 + 0.65 * rond if t > 0.15 else rond * (1 - t / 0.15) + (0.35 + 0.65 * rond) * t / 0.15)
                y += 0.004 * math.sin(u * 9 + t * 3) * t
                voor.append(Vector((x, y + kant * 0.0022, z)))
                achter.append(Vector((x, y - kant * 0.0022, z)))
        net.plaat(voor, achter, rijen, kolommen, "leer")
    baan = Net()
    baan.voeg(net.punten, net.vlakken, "leer")
    vlak = baan.bvh()
    zak = [[((x, -0.6, z), (0, 1, 0)) for x in np.linspace(0.078, 0.178, 6)] for z in np.linspace(0.985, 0.825, 6)]
    net.lap(vlak, zak, 0.010, "leer", brug=3)
    return net


def _batterij():
    net = Net()
    draai = Matrix.Rotation(math.radians(-38), 3, "Z")
    mid = Vector((-0.125, -0.089, 1.055))

    def p(x, y, z):
        return mid + draai @ Vector((x, y, z))

    def ring(h, b, d, z):
        c = 0.012
        hoeken = [(b - c, -d), (b, -d + c), (b, d - c), (b - c, d), (-b + c, d), (-b, d - c), (-b, -d + c), (-b + c, -d)]
        return [p(x, y, z) for x, y in hoeken]
    net.loft([ring(0, 0.050, 0.027, -0.058), ring(0, 0.054, 0.031, -0.053), ring(0, 0.054, 0.031, 0.047),
              ring(0, 0.050, 0.027, 0.053)], "staal")
    net.loft([ring(0, 0.057, 0.034, 0.022), ring(0, 0.057, 0.034, 0.030)], "roest")
    for x in (-0.034, 0.034):
        net.doos(p(x, 0, -0.002), (0.005, 0.034, 0.057), "roest", draai)
    for z in (-0.004, -0.017, -0.030):
        net.doos(p(0.012, -0.0315, z), (0.013, 0.003, 0.0035), "lamp", draai)
    for x in (-0.018, 0.014):
        net.torus(p(x, 0, 0.052), draai @ Vector((0, 1, 0)), 0.011, 0.003, "staal", 10, 6, (180, 360), draai @ Vector((1, 0, 0)))
    return net


# ---------------------------------------------------------------------------------------------------------------------
# De armen: rechtstreeks op de doelgewrichten.

def _arm(g):
    """Linkerarm: doorsneden langs schouder, elleboog en pols, met de schouderkop en de aanzet van de borstspier."""
    s, e, h = g["upperarm_l"], g["lowerarm_l"], g["hand_l"]
    bx, by, _ = _kader(s, e, "_l")
    ox, oy, oz = _kader(e, h, "_l")
    # plaats langs het bot: (straal naar buiten, straal naar voor en achter, zijwaartse verschuiving)
    boven = [(-0.05, 0.040, 0.042, 0), (0.08, 0.048, 0.053, 0.002), (0.25, 0.048, 0.053, 0.003), (0.42, 0.042, 0.049, 0.001),
             (0.60, 0.036, 0.045, 0), (0.80, 0.035, 0.041, 0), (0.95, 0.039, 0.041, 0)]
    onder = [(0.06, 0.042, 0.043, 0), (0.18, 0.043, 0.042, 0.003), (0.32, 0.041, 0.041, 0.003), (0.50, 0.036, 0.037, 0.002),
             (0.70, 0.032, 0.034, 0), (0.88, 0.028, 0.030, 0), (1.00, 0.0255, 0.0255, 0), (1.05, 0.019, 0.020, 0)]
    ringen = []
    for (van, naar, x, y), tabel in (((s, e, bx, by), boven), ((e, h, ox, oy), onder)):
        for t, rx, ry, dx in tabel:
            m = van.lerp(naar, t) + x * dx
            ringen.append([m + x * rx * math.cos(k) + y * ry * math.sin(k) for k in _hoeken(20)])
    net = Net().loft(ringen, "huid")
    net.bol(s + Vector((0.002, 0, 0.0)), (0.055, 0.057, 0.056), "huid")
    # Van het schouderdak naar het sleutelbeen, en de randen van borst- en rugspier voor en achter de oksel.
    net.buis([Vector((s.x * 0.50, s.y, s.z + 0.042)), Vector((s.x * 0.78, s.y, s.z + 0.034)), s + Vector((0.012, 0, 0.026))],
             [0.024, 0.030, 0.030], "huid", 12)
    net.buis([Vector((s.x * 0.48, s.y - 0.066, s.z - 0.020)), s + Vector((-0.004, -0.022, -0.014))], [0.028, 0.034], "huid", 12)
    net.buis([Vector((s.x * 0.48, s.y + 0.022, s.z - 0.026)), s + Vector((-0.004, 0.015, -0.016))], [0.028, 0.036], "huid", 12)
    punt = (e - s).normalized() - (h - e).normalized()  # de elleboogpunt wijst van de buiging weg
    punt = punt.normalized() if punt.length > 0.3 else by
    net.bol(e + punt * 0.034 - ox * 0.004, (0.017, 0.015, 0.018), "huid")
    # Pezige spieren: biceps, triceps, de strekkers op de onderarm en de knobbel van de ellepijp.
    net.buis([s.lerp(e, 0.30) - by * 0.024, s.lerp(e, 0.55) - by * 0.030, s.lerp(e, 0.82) - by * 0.020], [0.016, 0.022, 0.010], "huid")
    net.buis([s.lerp(e, 0.20) + by * 0.030, s.lerp(e, 0.48) + by * 0.030, s.lerp(e, 0.85) + by * 0.024], [0.016, 0.022, 0.010], "huid")
    net.buis([s.lerp(e, 0.80) + bx * 0.020 - by * 0.012, e.lerp(h, 0.18) + ox * 0.026 - oy * 0.014, e.lerp(h, 0.60) + ox * 0.014 - oy * 0.012],
             [0.011, 0.021, 0.010], "huid")
    net.bol(e.lerp(h, 0.95) + ox * 0.018 + oy * 0.012, 0.0115, "huid")
    binnen = Vector((s.x * 0.50, s.y - 0.005, s.z - 0.018))
    net.buis([binnen, s + Vector((0, 0, -0.012))], [0.062, 0.050], "huid", 14)
    return versmelt(net, 0.0085, "huid", 3)


# Plaatsen (d, b, n) in cm vanaf de pols, gemeten in A_voor: handrichting, duimkant, handrug. Per vinger de wortel in de
# handpalm, de drie gewrichten en de top. Alleen gebruikt als de vingerbotten niet in de gewrichten staan.
VINGERS_L = {
    "index": ((7.0, 1.6, 0.1), (9.2, 1.9, 0.2), (14.4, 3.0, 0.3), (18.2, 3.6, -0.3), (21.0, 4.0, -1.0)),
    "middle": ((7.0, -0.7, 0.1), (9.8, -0.9, 0.3), (15.4, -0.5, 0.4), (19.4, -0.2, -0.3), (22.4, 0.0, -1.1)),
    "ring": ((7.0, -2.8, 0.1), (9.4, -3.2, 0.2), (14.6, -3.3, 0.2), (18.4, -3.4, -0.5), (21.2, -3.4, -1.3)),
    "pinky": ((6.0, -4.4, 0.0), (8.1, -5.1, 0.0), (12.4, -5.9, -0.1), (15.6, -6.4, -0.7), (18.1, -6.7, -1.4)),
    "thumb": ((1.2, 1.4, -0.4), (3.4, 4.0, -0.7), (6.2, 6.1, -0.7), (9.2, 7.8, -0.8), (11.8, 9.2, -1.0)),
}
VINGERS_R = {
    "index": ((1.8, 0.3, 0), (8.6, 0.9, 0), (13.2, 1.0, -0.2), (17.6, 1.1, -0.9), (22.2, 1.3, -2.2)),
    "middle": ((1.8, -0.3, 0), (9.6, -1.2, 0), (14.6, -1.6, -0.2), (19.2, -1.6, -1.0), (24.0, -1.3, -2.4)),
    "ring": ((1.8, -1.0, 0), (9.0, -3.8, 0), (13.6, -4.7, -0.2), (18.0, -5.0, -1.0), (22.6, -4.8, -2.4)),
    "pinky": ((1.8, -1.5, 0), (7.6, -5.4, 0), (11.0, -6.2, -0.2), (14.0, -6.6, -0.8), (16.5, -6.8, -1.5)),
    "thumb": ((1.8, 0.9, 0), (4.2, 3.0, 0.2), (6.8, 4.9, 0.2), (9.4, 5.6, -0.2), (12.9, 5.9, -1.0)),
}


def _handassen(g, kant):
    """Handrichting d, duimkant b en handrug n: uit de vingerbotten, of anders uit de onderarm (A-pose-beelden)."""
    if "index_01" + kant in g:
        d = (g["middle_01" + kant] - g["hand" + kant]).normalized()
        b = g["index_01" + kant] - g["pinky_01" + kant]
        b = (b - d * b.dot(d)).normalized()
        n = d.cross(b)
        krom = g["middle_03" + kant] - g["middle_01" + kant]  # vingers krommen naar de handpalm
        return d, b, n if n.dot(krom) < 0 else -n
    uit, achter, f = _kader(g["lowerarm" + kant], g["hand" + kant], kant)
    knik, rol = math.radians(16), math.radians(HANDROL_L if kant == "_l" else HANDROL_R)
    d = f * math.cos(knik) - uit * math.sin(knik)
    b = (-uit - d * (-uit).dot(d)).normalized()
    n = (-achter - d * (-achter).dot(d) - b * (-achter).dot(b)).normalized()
    return d, b * math.cos(rol) + n * math.sin(rol), n * math.cos(rol) - b * math.sin(rol)


def _vingerpunten(g, kant, top):
    """Per vinger vijf wereldpunten: wortel, drie gewrichten, vingertop. `top` is de lengte van het laatste kootje
    tegenover het voorlaatste, want de botten hebben geen punt op de vingertop."""
    pols, uit = g["hand" + kant], {}
    if "index_01" + kant in g:
        for naam in VINGERS_L:
            p = [g["%s_0%d%s" % (naam, i, kant)] for i in (1, 2, 3)]
            wortel = g.get("%s_metacarpal%s" % (naam, kant)) or pols.lerp(p[0], 0.35)
            uit[naam] = [wortel] + p + [p[2] + (p[2] - p[1]) * top]
        return uit
    d, b, n = _handassen(g, kant)
    for naam, punten in (VINGERS_L if kant == "_l" else VINGERS_R).items():
        uit[naam] = [pols + (d * v[0] + b * v[1] + n * v[2]) / 100 for v in punten]
    return uit


def _hand(g):
    """Linkerhand: handpalm tussen pols en knokkels, met de vingers en de duim langs hun gewrichten."""
    d, b, n = _handassen(g, "_l")
    pols, vingers = g["hand_l"], _vingerpunten(g, "_l", 0.95)
    knokkels = [vingers[k][1] for k in ("index", "middle", "ring", "pinky")]
    midden = sum(knokkels, Vector()) / 4
    half = (knokkels[0] - knokkels[3]).length / 2
    net, ringen = Net(), []
    for t, hb, hn in ((-0.24, 0.021, 0.021), (-0.11, 0.0265, 0.025), (0.08, 0.0295, 0.023), (0.35, 0.033, 0.019),
                      (0.65, 0.039, 0.017), (0.88, half + 0.007, 0.0135), (1.0, half + 0.001, 0.010)):
        m = pols.lerp(midden, t)
        ringen.append([m + b * hb * math.cos(h) + n * hn * math.sin(h) for h in _hoeken(18)])
    net.loft(ringen, "huid")
    for naam, k in (("index", 1.0), ("middle", 1.02), ("ring", 0.97), ("pinky", 0.84)):
        pad = vingers[naam]
        net.buis(pad, [r * k / 100 for r in (1.05, 1.10, 0.98, 0.88, 0.72)], "huid", 10)
        net.bol(pad[1] + n * 0.002, 0.0112 * k, "huid", 10, 6)
        net.bol(pad[2], 0.0106 * k, "huid", 10, 6)
        net.bol(pad[4], 0.0076 * k, "huid", 10, 6)
    net.buis(vingers["thumb"], [0.0175, 0.0160, 0.0120, 0.0108, 0.0082], "huid", 10)
    net.bol(vingers["thumb"][4], 0.0087, "huid", 10, 6)
    return versmelt(net, 0.0046, "huid", 1)


def _robotarm(g):
    """Geeft per star deel (naam, net in lokale maten, wereldmatrix). Lokaal: X naar buiten, Y naar achter, Z langs de bot."""
    s, e, h = g["upperarm_r"], g["lowerarm_r"], g["hand_r"]
    delen = []

    def matrix(assen, plek):
        m = Matrix((assen[0], assen[1], assen[2])).transposed().to_4x4()
        m.translation = plek
        return m

    # 1. Schouderplaat: hangt aan het sleutelbeen, blijft staan als de arm draait.
    c = g["clavicle_r"]
    net, o = Net(), s - c
    net.torus(o + Vector((0.026, 0, -0.004)), (1, 0, 0), 0.054, 0.011, "roest", 20, 8)
    net.buis([o + Vector((0.050, 0, -0.004)), o + Vector((0.012, 0, -0.004))], 0.047, "staal", 20)
    for y in (-0.034, 0.0, 0.034):
        net.buis([o + Vector((0.074, y * 0.8, 0.058)), o + Vector((0.046, y, 0.066)), o + Vector((0.018, y, 0.064)),
                  o + Vector((-0.006, y, 0.060))], [0.006, 0.008, 0.008, 0.007], "roest", 6)
    net.doos(o + Vector((0.024, 0.0, 0.066)), (0.030, 0.030, 0.006), "roest")
    net.torus(o + Vector((0.018, -0.004, 0.072)), (0, 1, 0), 0.0195, 0.0050, "koper", 12, 8, (180, 360), (1, 0, 0))
    delen.append(("LV01_robot_schouder", net, Matrix.Translation(c)))

    # 2. Bovenarm: gewelfd huis met lamp, een dikke stang, twee zuigers en een klemring boven de elleboog.
    assen, lang = _kader(s, e, "_r"), (e - s).length
    # De scharnieras van de elleboog staat haaks op het vlak waarin de arm buigt.
    schar = (e - s).normalized().cross((h - e).normalized())
    schar = schar.normalized() if schar.length > 0.3 else assen[1]

    def scharnier(kader):
        """De scharnieras in lokale maten, met de assen van een vorkplaat (dwars, scharnier, langs)."""
        q = Vector((schar.dot(kader[0]), schar.dot(kader[1]), 0)).normalized()
        return q, Matrix((q.cross(Vector((0, 0, 1))), q, Vector((0, 0, 1)))).transposed()
    net = Net()

    def achthoek(z, rx, ry, x=0.0):
        return [Vector((x + rx * math.cos(k + math.pi / 8), ry * math.sin(k + math.pi / 8), z)) for k in _hoeken(8)]
    net.loft([achthoek(-0.046, 0.022, 0.026, 0.008), achthoek(-0.034, 0.042, 0.044, 0.008), achthoek(-0.008, 0.054, 0.054, 0.004),
              achthoek(0.045, 0.055, 0.054, 0.002), achthoek(0.082, 0.044, 0.046), achthoek(0.092, 0.034, 0.036)], "roest")
    net.loft([achthoek(0.080, 0.049, 0.050), achthoek(0.098, 0.045, 0.047)], "roest")
    for hoek in (35, 80, 125, 235, 280, 325):
        a = math.radians(hoek)
        net.buis([(0.050 * math.cos(a) + 0.004, 0.052 * math.sin(a), -0.012), (0.053 * math.cos(a), 0.054 * math.sin(a), 0.045),
                  (0.045 * math.cos(a), 0.047 * math.sin(a), 0.084)], 0.0065, "staal", 6)
    lamp, uit = Vector((0.050, -0.018, 0.040)), Vector((1, -0.36, 0)).normalized()
    net.buis([lamp - uit * 0.018, lamp + uit * 0.003], [0.025, 0.022], "messing", 16)
    net.bol(lamp - uit * 0.004, 0.0175, "lamp", 14, 8)
    net.buis([(0, 0, 0.09), (0, 0, lang - 0.030)], 0.0175, "staal", 14)
    net.buis([(0, 0, 0.125), (0, 0, 0.170)], 0.0200, "koper", 14)
    for x, y in ((0.031, 0.004), (-0.031, -0.004), (0.004, -0.031), (-0.004, 0.031)):
        onder = lang - 0.050
        net.buis([(x * 1.05, y * 1.05, 0.092), (x * 0.95, y * 0.95, onder)], 0.0042, "staal", 8)
        net.buis([(x * 1.03, y * 1.03, 0.115), (x * 0.98, y * 0.98, 0.115 + 0.38 * (onder - 0.092))], 0.0080, "koper", 10)
    net.buis([(0, 0, lang - 0.060), (0, 0, lang - 0.040)], [0.034, 0.034], "roest", 16)
    q, vork = scharnier(assen)
    for t in (-0.020, 0.020):
        net.doos(q * t + Vector((0, 0, lang - 0.020)), (0.012, 0.0045, 0.026), "roest", vork)  # vork rond de elleboogas
    delen.append(("LV01_robot_bovenarm", net, matrix(assen, s)))

    # 3. Onderarm: scharnierschijf op de elleboog, brede klemring, stang met zuigers, polsmanchet.
    assen, lang = _kader(e, h, "_r"), (h - e).length
    net = Net()
    q, _ = scharnier(assen)
    net.buis([q * -0.028, q * 0.028], 0.0155, "staal", 16)
    for t in (-0.031, 0.031):
        net.buis([q * (t - 0.004), q * (t + 0.004)], 0.0205, "roest", 16)
    net.buis([(0.022, 0.008, 0.012), (0.024, 0.008, 0.050)], [0.010, 0.008], "roest", 10)
    net.buis([(0, 0, 0.0), (0, 0, lang - 0.012)], [0.0150, 0.0130], "staal", 14)
    net.buis([(0, 0, 0.044), (0, 0, 0.066)], 0.0385, "roest", 18)
    for k in _hoeken(8):
        net.bol((0.0385 * math.cos(k), 0.0385 * math.sin(k), 0.055), 0.0035, "staal", 6, 4)
    for x, y in ((0.027, 0.004), (-0.025, -0.004), (0.004, -0.026), (-0.004, 0.026)):
        net.buis([(x, y, 0.060), (x * 0.68, y * 0.68, lang - 0.015)], 0.0036, "staal", 8)
        net.buis([(x, y, 0.066), (x * 0.86, y * 0.86, 0.060 + 0.42 * (lang - 0.075))], 0.0070, "koper", 10)
    net.buis([(0, 0, lang - 0.022), (0, 0, lang - 0.002)], 0.0250, "roest", 16)
    delen.append(("LV01_robot_onderarm", net, matrix(assen, e)))

    # 4. Hand: een naaf op de pols met een spaak naar elke vingerwortel.
    d, b, n = _handassen(g, "_r")
    vingers = _vingerpunten(g, "_r", 1.25)
    hand = (-b, -n, d)  # lokaal X naar de pinkkant, Y naar de handpalm, Z naar de vingers
    if hand[0].cross(hand[1]).dot(hand[2]) < 0:
        raise ValueError("de assen van de robothand zijn gespiegeld")
    mat = matrix(hand, h)
    naar_hand = mat.inverted()
    net = Net()
    net.bol((0, 0, 0.004), 0.0165, "staal", 14, 8)
    net.buis([(0, 0, 0.006), (0, 0, 0.026)], [0.015, 0.018], "roest", 12)
    wortels = {naam: naar_hand @ punten[1] for naam, punten in vingers.items()}
    for w in wortels.values():
        net.buis([(w.x * 0.28, w.y * 0.28, 0.016), w], [0.0075, 0.0062], "roest", 10)
        net.buis([(w.x * 0.34, w.y * 0.34 - 0.010, 0.026), w + Vector((0, -0.009, -0.006))], 0.0026, "staal", 6)
    dwars = [Vector((w.x, w.y, 0)) * 0.68 + Vector((0, 0, w.z * 0.68)) for w in (wortels["index"], wortels["middle"], wortels["ring"])]
    net.buis(dwars, 0.0070, "roest", 10)
    delen.append(("LV01_robot_hand", net, mat))

    # 5. Vingers: oorsprong op het eerste vingerkootje, Z langs dat kootje, X langs de scharnieras.
    for bot, naam in (("index", "wijsvinger"), ("middle", "middelvinger"), ("ring", "ringvinger"), ("thumb", "duim"),
                      ("pinky", "pinkstomp")):
        punten = vingers[bot][1:]
        z = (punten[1] - punten[0]).normalized()
        x = z.cross((punten[2] - punten[1]).normalized())
        if x.length < 0.1 or bot == "pinky":
            x = -b
        x = (x - z * x.dot(z)).normalized()
        mat = matrix((x, z.cross(x), z), punten[0])
        pad = [mat.inverted() @ p for p in punten]
        net = Net()
        if bot == "pinky":
            net.bol((0, 0, 0), 0.0090, "staal", 10, 6)
            net.buis([(0, 0, 0), (0, 0, 0.012), (0, 0, 0.017)], [0.0060, 0.0070, 0.0045], "roest", 10)
        else:
            r = 0.0088 if bot == "thumb" else 0.0085
            for i in range(3):
                net.buis([pad[i] + Vector((-r, 0, 0)), pad[i] + Vector((r, 0, 0))], r * 1.05, "roest", 12)
                net.bol(pad[i], r * 1.08, "staal", 10, 6)
                stuk = pad[i + 1] - pad[i]
                if i < 2:
                    net.buis([pad[i], pad[i + 1]], 0.0056, "staal", 10)
                    net.buis([pad[i] + stuk * 0.52, pad[i] + stuk * 0.66], 0.0076, "roest", 10)
                else:
                    net.buis([pad[i], pad[i] + stuk * 0.25, pad[i] + stuk * 0.8, pad[i + 1]],
                             [0.0065, 0.0085, 0.0078, 0.0035], "koper", 10)
        delen.append(("LV01_robot_" + naam, net, mat))
    return delen


def _kabel(begin, eind, pas):
    """Kabel van de batterij langs de flank naar de achterkant van het schouderhuis."""
    knopen = [begin, begin + Vector((0, 0, 0.03))]
    knopen += [Vector(pas(Vector(p))) for p in ((-0.138, -0.052, 1.185), (-0.147, -0.022, 1.250), (-0.156, -0.004, 1.320))]
    knopen += [eind + Vector((0, 0, -0.035)), eind]
    pad = []
    for i in range(len(knopen) - 1):  # Catmull-Rom
        p0, p1, p2, p3 = knopen[max(i - 1, 0)], knopen[i], knopen[i + 1], knopen[min(i + 2, len(knopen) - 1)]
        for t in np.linspace(0, 1, 5, endpoint=False):
            pad.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    pad.append(knopen[-1])
    net = Net().buis(pad, 0.0048, "rubber", 8)
    net.buis(pad[13:15], 0.0085, "staal", 10)
    net.buis(pad[:2], 0.0080, "staal", 10)
    return net


# ---------------------------------------------------------------------------------------------------------------------
# Samenstellen.

def _collectie(naam, ouder):
    col = bpy.data.collections.get(naam)
    if col is None:
        col = bpy.data.collections.new(naam)
        ouder.children.link(col)
    for obj in list(col.objects):
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            bpy.data.meshes.remove(data)
    return col


def _maak(naam, net, col, matrix=None, glad=True, scherp=35):
    mesh = _naar_mesh(net, naam)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [glad] * len(mesh.polygons))
    if glad and scherp:
        mesh.set_sharp_from_angle(angle=math.radians(scherp))
    obj = bpy.data.objects.new(naam, mesh)
    if matrix is not None:
        obj.matrix_world = matrix
    col.objects.link(obj)
    return obj


def gewrichten_uit_armature(naam="Armature"):
    """De koppen van alle botten in wereldruimte. De richting van de botten (de assen van Unreal) telt niet mee."""
    arm = bpy.data.objects.get(naam)
    if arm is None or arm.type != "ARMATURE":
        raise ValueError("geen armature met de naam %s; geef gewrichten mee, bijvoorbeeld GEWRICHTEN_REFERENTIE" % naam)
    return {bot.name: tuple(arm.matrix_world @ bot.head_local) for bot in arm.data.bones}


def bouw(gewrichten=None, collectie=COLLECTIE):
    """Ruimt `collectie` op en bouwt het hele ruwe model opnieuw. Geeft de telling per object terug.

    Zonder gewrichten staat het model op Manny (`gewrichten_uit_armature`). In een andere collectie dan LV01_blockout
    krijgen de objecten het achtervoegsel van die collectie, zodat de namen van het vaste model vrij blijven."""
    if gewrichten is None:
        gewrichten = gewrichten_uit_armature()
    doel = dict(GEWRICHTEN_REFERENTIE)
    ontbreekt = [k for k in GEWRICHTEN_REFERENTIE if k not in gewrichten]
    if ontbreekt:
        raise ValueError("gewrichten ontbreken: " + ", ".join(ontbreekt))
    doel.update(gewrichten)
    achter = "" if collectie == COLLECTIE else "_" + collectie.replace(COLLECTIE, "").strip("_")
    g = {k: Vector(v) for k, v in doel.items()}
    pas = Pasvorm(g)
    col = _collectie(collectie, bpy.context.scene.collection)
    col_rok = _collectie(collectie + "_rok", col)

    romp = _romp()
    hemd = _hemd(romp)
    lijf = Net().net(romp).net(hemd).bvh()
    hoofd = _hoofd()
    schedel = hoofd.bvh()
    broek = _broek()
    om_middel = Net().net(romp).net(hemd).net(broek).bvh()
    vast = {
        "LV01_haar": (_haar(schedel), pas.hoofd), "LV01_baard": (_baard(schedel), pas.hoofd), "LV01_ogen": (_ogen(), pas.hoofd),
        "LV01_hoofd": (hoofd, pas.hoofd), "LV01_schort_borst": (_schort_borst(lijf), pas.romp),
        "LV01_riem": (_riem(om_middel), pas.riem), "LV01_batterij": (_batterij(), pas.riem),
        "LV01_laars_l": (_laars(1), lambda p: pas.laars(p, "_l")), "LV01_laars_r": (_laars(-1), lambda p: pas.laars(p, "_r")),
        "LV01_romp": (romp, pas.romp), "LV01_hemd": (hemd, pas.romp), "LV01_broek": (broek, pas.been),
    }
    for naam, (net, functie) in vast.items():
        organisch = naam in ("LV01_romp", "LV01_hoofd", "LV01_haar", "LV01_baard")
        _maak(naam + achter, net.pas(functie), col, scherp=None if organisch else 40)
    _maak("LV01_schort_rok" + achter, _schort_rok().pas(pas.riem), col_rok, scherp=40)
    _maak("LV01_arm_l" + achter, _arm(g), col, scherp=None)
    _maak("LV01_hand_l" + achter, _hand(g), col, scherp=None)
    for naam, net, matrix in _robotarm(g):
        _maak(naam + achter, net, col, matrix)
    begin = pas.riem(Vector((-0.142, -0.080, 1.105)))
    eind = g["upperarm_r"] + Vector((0.018, 0.012, -0.062))
    _maak("LV01_kabel" + achter, _kabel(begin, eind, pas.romp), col)
    return telling(collectie)


def telling(collectie=COLLECTIE):
    """Per object het aantal vlakken en het aantal open of dubbel gebruikte randen (0 is gesloten)."""
    uit, som = {}, 0
    for obj in bpy.data.collections[collectie].all_objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        uit[obj.name] = [len(bm.faces), sum(1 for e in bm.edges if len(e.link_faces) != 2)]
        som += len(bm.faces)
        bm.free()
    uit["totaal"] = som
    return uit


def afstanden(collectie=COLLECTIE, armature="Armature"):
    """Afstand in cm van gewrichten tot het oppervlak van het lichaam (positief: erbinnen).

    De onderdelen worden eerst tot één volume versmolten (raster 5 mm), zodat binnenwanden niet meetellen."""
    g = gewrichten_uit_armature(armature)
    achter = "" if collectie == COLLECTIE else "_" + collectie.replace(COLLECTIE, "").strip("_")
    net = Net()
    for naam in ("romp", "hoofd", "broek", "laars_l", "laars_r", "arm_l", "hand_l"):
        mesh = bpy.data.objects["LV01_" + naam + achter].data
        net.voeg([v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons], "huid")
    boom = versmelt(net, 0.005, "huid", 0).bvh()
    uit = {}
    for bot in ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head",
                "clavicle_l", "clavicle_r", "thigh_l", "calf_l", "foot_l", "ball_l", "upperarm_l", "lowerarm_l", "hand_l"):
        p = Vector(g[bot])
        plek, normaal, _, ver = boom.find_nearest(p)
        uit[bot] = round(math.copysign(ver, (plek - p).dot(normaal)) * 100, 1)
    return uit


def rok(zichtbaar, collectie=COLLECTIE):
    """Toont of verbergt het rokdeel van de schort, in het venster en in de render."""
    col = bpy.data.collections[collectie + "_rok"]
    col.hide_render = not zichtbaar
    col.hide_viewport = not zichtbaar


def controle(map_uit, beelden=("A_voor", "A_achter", "A_rechts", "A_links", "S_voor", "S_rechts"), collectie=COLLECTIE):
    """Vergelijkt het model met de referentiebeelden; het rokdeel telt alleen mee in de S-reeks."""
    import silhouet
    uit = {}
    for naam in beelden:
        rok(naam.startswith("S"), collectie)
        uit[naam] = silhouet.vergelijk(naam, collectie, os.path.join(map_uit, "blockout_%s.png" % naam))
    rok(True, collectie)
    return uit
