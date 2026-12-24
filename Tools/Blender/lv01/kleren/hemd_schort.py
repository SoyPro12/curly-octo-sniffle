"""LV 01: het onderhemd, het borststuk van de schort en de bretellen, in hoge resolutie voor de cutsceneversie.

    LV01_ENGINE=CYCLES python hemd_schort.py <basis.blend> <uit/hemd_schort.blend>

Het script opent de basisscène (maak_basis.py), bouwt alles in de collectie LV01_K_hemd_schort en bewaart de scène onder
de tweede naam. Twee keer draaien geeft hetzelfde: elke ruis heeft een vaste zaadwaarde. Zet LV01_CACHE op een map om de
doeksimulatie (ongeveer twee minuten) tussen twee runs te bewaren; verander je iets aan het hemd, maak die map dan leeg.

Gemeten in ref/zonder-schort (voor en achter, 0,122 cm per pixel), in cm. Het ruwe model staat op Manny's skelet, en
daardoor liggen borst en riem er 1,8 tot 2 cm lager dan in het beeld. De bouwmaten hieronder hebben die schuif al.

    onderdeel                          beeld                 bouw
    halslijn voor, laagste punt        z 144,9               z 143
    halslijn achter, laagste punt      z 155,5               z 151
    onderkant armsgat                  z 134 tot 136         z 133 (links), 134 (rechts)
    bies                               breed 1,0             breed 0,95
    plooien                            8 rollen van 2 tot 3,5 hoog tussen riem en ribben, sterkst in de onderste 10
    borststuk, bovenrand               z 140,9, breed 18,4   z 139,4, breed 18,4
    zakje                              12,7 bij 10,4         z 133,0 tot 122,8, 0,8 naar zijn linkerkant
    gesp voor                          z 144, breed 3,3      z 142
    gesp achter                        z 132,4               z 130,6
    bretel                             breed 2,7             breed 2,7; achter x 7,9 boven tot 6,2 aan de riem
    lip achter, met twee klinknagels   z 117,6 tot riem      z 115,8 tot 108,0, over de riem heen

Opbouw: het hemd is het lichaam 7 mm naar buiten, uitgeknipt langs hals, armsgaten en zoom. Een eigen doeksolver
(position based dynamics in numpy) geeft de stof meer lengte en omtrek dan het lichaam vraagt; het teveel zakt en rolt
op boven de riem. Het leer drukt de stof plat waar het ligt. Borststuk, zakje, lippen en bretellen zijn platen die
over het hemd gespannen worden: ze raken de hoge punten en overbruggen de holtes.
"""

import json
import math
import os
import sys
import time

import bpy  # eerst: zonder venster bestaan bmesh en mathutils pas na bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

COLLECTIE = "LV01_K_hemd_schort"
STOF = 0.00075  # halve dikte van het hemd
VRIJ = 0.0012  # ruimte tussen twee lagen
LEER = 0.0030  # dikte van borststuk en bretels
AS_Y = -0.015  # de romp draait om deze lijn
STAPPEN = 500
KLEUREN = {"katoen": (0.56, 0.50, 0.39, 1), "leer": (0.25, 0.125, 0.07, 1), "leer_bretel": (0.17, 0.10, 0.065, 1),
           "messing": (0.50, 0.36, 0.17, 1)}


# ---------------------------------------------------------------------------------------------------------------------
# Klein gereedschap.

def zacht(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ruis(x, y, z=0.0):
    return noise.noise(Vector((x, y, z)))


def eenheid(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def boom_van(namen):
    punten, vlakken = [], []
    for naam in namen:
        ob = bpy.data.objects[naam]
        basis = len(punten)
        punten += [ob.matrix_world @ v.co for v in ob.data.vertices]
        vlakken += [tuple(basis + i for i in p.vertices) for p in ob.data.polygons]
    return BVHTree.FromPolygons(punten, vlakken)


def boom(punten, vlakken):
    return BVHTree.FromPolygons([Vector(p) for p in punten], [tuple(int(i) for i in f) for f in vlakken])


def getekend(bvh, p, ver=0.05):
    """Afstand tot het oppervlak, negatief aan de binnenkant, en de richting naar buiten."""
    p = Vector(p)
    plek, normaal, _, d = bvh.find_nearest(p, ver)
    if plek is None:
        return ver, None
    if d < 1e-7:
        return 0.0, normaal
    uit = (p - plek) / d
    if uit.dot(normaal) < 0:
        return -d, -uit
    return d, uit


# ---------------------------------------------------------------------------------------------------------------------
# Het hemd: patroon.

def _kern():
    """De romp met een glad onderstuk tot onder de broeksband, als één gesloten vorm."""
    ringen = []
    n = 48
    for hw, yf, yb, z in ((.150, -.112, .075, .980), (.150, -.113, .074, 1.0), (.146, -.114, .071, 1.03),
                          (.139, -.114, .068, 1.055), (.132, -.110, .064, 1.075)):
        for h in np.linspace(0, 2 * math.pi, n, endpoint=False):
            c, s = math.cos(h), math.sin(h)
            ringen.append((hw * math.copysign(abs(c) ** (2 / 2.3), c),
                           (yf + yb) / 2 + (yb - yf) / 2 * math.copysign(abs(s) ** (2 / 2.3), s), z))
    vlakken = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
               for i in range(4) for k in range(n)] + [tuple(reversed(range(n))), tuple(range(4 * n, 5 * n))]
    onder = bpy.data.meshes.new("tmp_onder")
    onder.from_pydata(ringen, [], vlakken)
    romp = bpy.data.objects["LV01_romp"]
    boven = romp.data.copy()
    boven.transform(romp.matrix_world)
    bm = bmesh.new()
    bm.from_mesh(boven)
    bm.from_mesh(onder)
    net = bpy.data.meshes.new("tmp_kern")
    bm.to_mesh(net)
    bm.free()
    ob = bpy.data.objects.new("tmp_kern", net)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("voxel", "REMESH")
    md.mode, md.voxel_size = "VOXEL", 0.0047
    md = ob.modifiers.new("glad", "SMOOTH")
    md.iterations, md.factor = 25, 0.5
    klaar = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    for m in (net, onder, boven):
        bpy.data.meshes.remove(m)
    return klaar


def _knip(robot):
    """Afstand tot de rand van het hemd, positief binnen de stof. Links en rechts verschillen."""
    def smax(a, b, k):
        h = max(k - abs(a - b), 0) / k
        return max(a, b) + h * h * k / 4

    def veld(p):
        x, y, z = p
        if y < 0.012:
            # Een ronde, uitgezakte kom met bijna rechte zijkanten.
            u = abs(x - 0.003)
            hals = (math.hypot(u / 0.067, (z - 1.473) / 0.043) - 1) * 0.055 if z < 1.473 else u - 0.067
        else:
            hals = 1.507 + 0.045 * (abs(x + 0.002) / 0.070) ** 2.6 - z
        arm = 0.05
        if abs(x) > 0.055:
            links = x > 0
            arm = (math.hypot((y - 0.004) / 0.080, (z - 1.457) / (0.124 if links else 0.118)) - 1) * 0.085
            t = min(max((y + 0.05) / 0.10, 0), 1)
            arm = smax(arm, ((0.124 - 0.012 * t) if links else (0.112 - 0.006 * t)) - abs(x), 0.02)
            if not links and z > 1.33:
                for b in robot:  # het hemd blijft weg van de voet van de robotarm
                    arm = -smax(-arm, 0.009 - b.find_nearest(p)[3], 0.006)
        return min(hals, arm, z - 1.005)
    return veld


def _patroon(kern, veld):
    bm = bmesh.new()
    bm.from_mesh(kern)
    bm.normal_update()
    for v in bm.verts:
        # Ruim om het lijf, strak achter de riem, weer wat ruimer in de broek.
        v.co += v.normal * float(np.interp(v.co.z, [1.04, 1.07, 1.112, 1.135], [0.006, 0.0022, 0.0022, 0.007]))
    w = {v: veld(v.co) for v in bm.verts}
    nieuw = set()
    for e in list(bm.edges):
        a, b = e.verts
        fa, fb = w[a], w[b]
        if (fa > 0) != (fb > 0):
            _, v = bmesh.utils.edge_split(e, a, min(max(fa / (fa - fb), .02), .98))
            w[v] = 0.0
            nieuw.add(v)
    for f in list(bm.faces):
        op_rand = [v for v in f.verts if v in nieuw]
        if len(op_rand) == 2:
            try:
                bmesh.utils.face_split(f, op_rand[0], op_rand[1])
            except ValueError:
                pass
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if sum(w[v] for v in f.verts) <= 0], context="FACES")
    # Alleen het grootste eiland blijft.
    bm.faces.ensure_lookup_table()
    gezien, eilanden = set(), []
    for start in bm.faces:
        if start in gezien:
            continue
        gezien.add(start)
        rij, eiland = [start], []
        while rij:
            f = rij.pop()
            eiland.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in gezien:
                        gezien.add(g)
                        rij.append(g)
        eilanden.append(eiland)
    eilanden.sort(key=len)
    for eiland in eilanden[:-1]:
        bmesh.ops.delete(bm, geom=eiland, context="FACES")

    def strijk(aantal, sterk):
        rand = [v for v in bm.verts if v.is_boundary]
        for _ in range(aantal):
            doel = [sum((e.other_vert(v).co for e in v.link_edges if e.is_boundary), Vector()) / 2 for v in rand]
            for v, d in zip(rand, doel):
                v.co = v.co.lerp(d, sterk)

    strijk(15, 0.5)
    bmesh.ops.dissolve_degenerate(bm, dist=0.0008, edges=bm.edges[:])
    for _ in range(4):  # korte randjes langs de snit samenvoegen
        bm.edges.index_update()
        kort = [e for e in bm.edges if e.calc_length() < 0.0024 and (e.verts[0].is_boundary or e.verts[1].is_boundary)]
        doel, bezet = {}, set()
        for e in sorted(kort, key=lambda e: (e.calc_length(), e.index)):
            a, b = e.verts
            if a in bezet or b in bezet or (a.is_boundary and b.is_boundary and not e.is_boundary):
                continue
            if b.is_boundary and not a.is_boundary:
                a, b = b, a
            if a.is_boundary and b.is_boundary:
                a.co = (a.co + b.co) / 2
            doel[b] = a
            bezet |= {a, b} | {x.other_vert(b) for x in b.link_edges} | {x.other_vert(a) for x in a.link_edges}
        if not doel:
            break
        bmesh.ops.weld_verts(bm, targetmap=doel)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for _ in range(6):  # de punten langs het oppervlak gelijkmatiger verdelen
        bm.normal_update()
        binnen = [v for v in bm.verts if not v.is_boundary]
        stap = [sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) - v.co for v in binnen]
        for v, d in zip(binnen, stap):
            v.co += (d - v.normal * d.dot(v.normal)) * 0.5
        strijk(1, 0.5)
    net = bpy.data.meshes.new("tmp_hemd")
    bm.to_mesh(net)
    bm.free()
    return net


# ---------------------------------------------------------------------------------------------------------------------
# Het hemd: doeksolver.

def bretel_x(z, s):
    """Hart van de bretel op de rug, per hoogte."""
    return s * np.interp(z, [1.08, 1.50], [0.063, 0.079]) + (0.001 if s > 0 else 0.002)


class Afstandsveld:
    """Getekende afstand tot het lichaam op een raster, zodat de solver ze voor alle punten tegelijk leest."""

    def __init__(self, bomen, laag, hoog, stap):
        self.laag, self.stap = np.array(laag), stap
        n = [int((b - a) / stap) + 1 for a, b in zip(laag, hoog)]
        g = np.full(n, 0.03)
        for t in bomen:
            for i in range(n[0]):
                for j in range(n[1]):
                    for k in range(n[2]):
                        d, _ = getekend(t, self.laag + stap * np.array((i, j, k)), 0.028)
                        if d < g[i, j, k]:
                            g[i, j, k] = d
        self.lagen = [g] + [np.gradient(g, stap, axis=k) for k in range(3)]

    def __call__(self, x):
        u = np.clip((x - self.laag) / self.stap, 0, np.array(self.lagen[0].shape) - 1.001)
        i = u.astype(int)
        f = u - i
        uit = [0, 0, 0, 0]
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = np.abs(1 - a - f[:, 0]) * np.abs(1 - b - f[:, 1]) * np.abs(1 - c - f[:, 2])
                    for k, g in enumerate(self.lagen):
                        uit[k] = uit[k] + w * g[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]
        return uit[0], eenheid(np.stack(uit[1:], 1))


def _hangen(net, veld, afstand):
    p0 = np.array([v.co for v in net.vertices])
    normaal = np.array([v.normal for v in net.vertices])
    n = len(p0)
    x0, y0, z0 = p0.T
    # Hoeveel de stof langer en wijder is dan het lichaam. Het teveel zit onderaan, waar het hemd boven de riem opbolt.
    hoogten = np.linspace(.95, 1.65, 1401)
    langer = np.interp(hoogten, [1.112, 1.135, 1.19, 1.25, 1.31, 1.38], [1.0, 1.22, 1.24, 1.15, 1.05, 1.015])
    som_z = np.concatenate([[0], np.cumsum((langer[1:] + langer[:-1]) / 2 * np.diff(hoogten))]) + hoogten[0]
    extra = np.interp(z0, hoogten, som_z) - z0
    hoek = np.arctan2(x0, -(y0 - AS_Y))
    vlek = np.array([ruis(math.sin(a) * 1.4 + 2, math.cos(a) * 1.4, z * 6) for a, z in zip(hoek, z0)])
    onder_bib = (1 - zacht((np.abs(x0) - 0.07) / 0.05)) * (y0 < 0)
    wijder = np.interp(z0, [1.09, 1.13, 1.30, 1.42, 1.5], [1.0, 1.05, 1.055, 1.035, 1.01])
    rust = p0.copy()
    rust[:, 2] += extra * (1 + 0.40 * vlek) * (1 - 0.35 * onder_bib)
    rust[:, :2] = (0, AS_Y) + (p0[:, :2] - (0, AS_Y)) * wijder[:, None]

    rand_e = np.array([e.vertices[:] for e in net.edges])
    diag = np.array([[p.vertices[a], p.vertices[a + 2]] for p in net.polygons if len(p.vertices) == 4 for a in (0, 1)])
    telling = {}
    for p in net.polygons:
        for k in p.edge_keys:
            telling[k] = telling.get(k, 0) + 1
    zoom = np.array([k for k, c in telling.items() if c == 1])
    op_rand = np.zeros(n, bool)
    op_rand[zoom.ravel()] = True
    bij_bies = np.array([veld(p) for p in p0]) < 0.013
    bij_bies &= z0 > 1.2
    vast = z0 < 1.112  # wat achter de riem en in de broek zit
    los = np.where(vast, 0.0, 1.0)

    def som(i, w):
        return np.stack([np.bincount(i, w[:, k], n) for k in range(3)], 1)

    def lengte(paren):
        return np.linalg.norm(rust[paren[:, 0]] - rust[paren[:, 1]], axis=1)

    def houd(x, paren, lang, rek, druk):
        a, b = paren.T
        d = x[b] - x[a]
        l = np.linalg.norm(d, axis=1) + 1e-9
        e = (l - lang) / l
        e *= np.where(e > 0, rek, druk) / (los[a] + los[b] + 1e-9)
        v = d * e[:, None]
        return som(a, v * los[a][:, None]) - som(b, v * los[b][:, None])

    def tel(paren):
        return np.maximum(np.bincount(paren.ravel(), minlength=n), 1)[:, None].astype(float)

    tel_e, tel_d, tel_z = tel(rand_e), tel(diag), tel(zoom)
    lang_e, lang_d = lengte(rand_e), lengte(diag)

    def laplace(x):
        binnen = (som(rand_e[:, 0], x[rand_e[:, 1]]) + som(rand_e[:, 1], x[rand_e[:, 0]])) / tel_e - x
        langs = (som(zoom[:, 0], x[zoom[:, 1]]) + som(zoom[:, 1], x[zoom[:, 0]])) / tel_z - x
        return np.where(op_rand[:, None], langs, binnen)

    def plafond(x):
        """Hoe ver de stof van het lichaam mag komen: plat onder het leer, vrij ernaast."""
        px, py, pz = x.T
        vrij = np.interp(pz, [1.112, 1.128, 1.16, 1.32, 1.42, 1.5], [.0055, .012, .0145, .012, .011, .009])
        riem = 0
        for s in (-1, 1):
            hart = np.where(py > 0.012, bretel_x(pz, s), s * 0.078)
            riem = np.maximum(riem, 1 - zacht((np.abs(px - hart) - 0.013) / 0.008))
        riem = np.where((py < 0.012) & (pz < 1.40), 0, riem)
        bib = (1 - zacht((np.abs(px) - 0.088) / 0.012)) * (1 - zacht((pz - 1.392) / 0.012)) * (py < 0)
        plat = np.maximum(riem, bib)
        return vrij * (1 - plat) + 0.0048 * plat

    korrel = np.array([ruis(*(p * 40)) for p in p0])
    # Een zwakke aanzet van liggende rollen, 2 tot 3 cm hoog en overal anders; de solver maakt er plooien van.
    fase = np.array([ruis(math.sin(a) * 1.7, math.cos(a) * 1.7, z * 7 + 4) for a, z in zip(hoek, z0)])
    kracht = np.array([ruis(math.sin(a) * 2.6 + 5, math.cos(a) * 2.6, z * 11) for a, z in zip(hoek, z0)])
    aanzet = 0.0040 * np.sin(2 * math.pi * (z0 - 1.112) / 0.025 + 7 * fase) * np.clip(0.75 + 1.2 * kracht, 0.1, 1.2)
    aanzet *= zacht((z0 - 1.112) / 0.012) * (1 - zacht((z0 - 1.23) / 0.12))
    x = p0 + normaal * ((korrel * 0.0012 + aanzet) * los)[:, None]
    v = np.zeros_like(x)
    vlak_v = np.array([list(p.vertices[:]) + ([p.vertices[2]] if len(p.vertices) == 3 else []) for p in net.polygons])
    for stap in range(STAPPEN):
        oud = x.copy()
        v[:, 2] -= 2.0e-6
        x = x + v * los[:, None]
        # Waar een rol zou omklappen, wint de stijfheid.
        fn = np.cross(x[vlak_v[:, 2]] - x[vlak_v[:, 0]], x[vlak_v[:, 3]] - x[vlak_v[:, 1]])
        pn = eenheid(sum(som(vlak_v[:, k], fn) for k in range(4)))
        for ronde in range(3):
            x = x + houd(x, rand_e, lang_e, 1.0, 0.9) / tel_e * 1.7 + houd(x, diag, lang_d, 0.25, 0.15) / tel_d
            d, uit = afstand(x)
            if ronde == 0:
                steil = zacht((0.42 - (pn * uit).sum(1)) / 0.3)
            krom = laplace(x)
            x = x - laplace(krom) * (0.036 * los)[:, None] + krom * ((0.003 + 0.12 * steil) * los)[:, None]
            laag = np.where(bij_bies, 0.0032, np.where(x[:, 2] < 1.12, 0.0021, 0.0024))
            hoog = np.maximum(plafond(x), laag)
            x = x + uit * (np.where(d < laag, laag - d, np.where(d > hoog, (hoog - d) * 0.25, 0)) * los)[:, None]
        v = (x - oud) * (0.96 if stap < STAPPEN * 0.8 else 0.85)
        v *= np.minimum(1, 0.0015 / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-12))
        v[d < laag + 0.0003] *= 0.75
    return x


# ---------------------------------------------------------------------------------------------------------------------
# Het hemd: dikte, zijnaad en bies.

def _fijn(net, x):
    """Eén keer onderverdelen (Catmull-Clark); geeft punten, vlakken en de patroonplek van elk punt."""
    uit = []
    for co in (x, None):
        m = net.copy()
        if co is not None:
            m.vertices.foreach_set("co", co.astype(np.float32).ravel())
            m.update()
        ob = bpy.data.objects.new("tmp_fijn", m)
        bpy.context.scene.collection.objects.link(ob)
        md = ob.modifiers.new("s", "SUBSURF")
        md.levels = md.render_levels = 1
        k = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        uit.append(np.array([v.co for v in k.vertices]))
        vlakken = np.array([p.vertices[:] for p in k.polygons])
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(k)
        bpy.data.meshes.remove(m)
    return uit[0], vlakken, uit[1]


def puntnormalen(x, vlakken):
    fn = np.cross(x[vlakken[:, 2]] - x[vlakken[:, 0]], x[vlakken[:, 3]] - x[vlakken[:, 1]])
    return eenheid(np.stack([sum(np.bincount(vlakken[:, k], fn[:, a], len(x)) for k in range(4)) for a in range(3)], 1))


def _lussen(vlakken):
    """De open randen als geordende lijsten punten, in de richting van de vlakken."""
    kanten = {}
    for f in vlakken:
        for a, b in zip(f, np.roll(f, -1)):
            kanten[(int(a), int(b))] = True
    volgende = {a: b for a, b in kanten if (b, a) not in kanten}
    lussen = []
    while volgende:
        start = min(volgende)
        rij, p = [], start
        while p in volgende:
            rij.append(p)
            p = volgende.pop(p)
        lussen.append(rij)
    return lussen


def _duw_vrij(x, lichaam, ruimte, masker=None):
    """Schuift punten die te dicht bij het lichaam komen naar buiten en strijkt de sprong uit."""
    for _ in range(4):
        klaar = True
        for i in range(len(x)):
            r = ruimte if np.isscalar(ruimte) else ruimte[i]
            for t in lichaam:
                d, uit = getekend(t, x[i], 0.02)
                if d < r and uit is not None:
                    x[i] += np.array(uit) * (r - d + 0.00005)
                    klaar = False
        if klaar:
            break
    return x


def _hemd_vol(x, vlakken, patroon, lichaam, riem):
    lussen = _lussen(vlakken)
    ruimte = np.full(len(x), STOF + 0.0013)
    van_rand = np.full(len(x), 1.0)
    for lus in lussen:
        if patroon[lus, 2].mean() < 1.1:
            continue
        lijn = patroon[lus]
        for i in range(0, len(x), 4000):
            d = np.linalg.norm(patroon[i:i + 4000, None] - lijn[None], axis=2).min(1)
            van_rand[i:i + 4000] = np.minimum(van_rand[i:i + 4000], d)
    ruimte = np.where(van_rand < 0.0125, 0.0026, ruimte)
    # Achter de riem past het hemd net: eerst weg van de binnenkant van de riem, dan weg van het lijf.
    def achter_riem():
        for i in np.where((x[:, 2] > 1.074) & (x[:, 2] < 1.119))[0]:
            d = eenheid(np.array((x[i, 0], x[i, 1] - AS_Y, 0)))
            raak = riem.ray_cast(Vector((0, AS_Y, min(x[i, 2], 1.1125))), Vector(d))
            if raak[0] is not None:
                teveel = np.linalg.norm(x[i, :2] - (0, AS_Y)) - (raak[3] - STOF - 0.0008)
                x[i] -= d * max(teveel, 0) * float(1 - zacht((x[i, 2] - 1.1125) / 0.0065))

    achter_riem()
    strook = np.where((x[:, 2] > 1.106) & (x[:, 2] < 1.121))[0]  # de overgang achter de bovenrand van de riem glad
    paren = np.concatenate([vlakken[:, [k, (k + 1) % 4]] for k in range(4)])
    tel = np.bincount(paren.ravel(), minlength=len(x))[:, None]
    for _ in range(10):
        gem = np.stack([np.bincount(paren[:, 0], x[paren[:, 1], k], len(x)) + np.bincount(paren[:, 1], x[paren[:, 0], k], len(x))
                        for k in range(3)], 1) / tel
        x[strook] += 0.5 * (gem[strook] - x[strook])
    achter_riem()
    x = _duw_vrij(x, lichaam, ruimte)
    nn = puntnormalen(x, vlakken)
    # Zijnaad: een platte richel van de oksel naar beneden, links iets naar voren gedraaid.
    naad_y = np.where(patroon[:, 0] > 0, 0.003 + 0.05 * (patroon[:, 2] - 1.2), 0.012 - 0.03 * (patroon[:, 2] - 1.2))
    aan_zij = (np.abs(patroon[:, 0]) > 0.10) & (patroon[:, 2] < 1.36)
    t = np.abs(patroon[:, 1] - naad_y)
    naad = np.where(aan_zij, 0.0006 * np.exp(-(t / 0.0020) ** 2) - 0.00035 * np.exp(-((t - 0.0055) / 0.0016) ** 2), 0)
    zoom = np.where((patroon[:, 2] < 1.022), 0.0005, 0) - np.where(np.abs(patroon[:, 2] - 1.0235) < 0.0015, 0.0003, 0)
    buiten = x + nn * (STOF + naad + zoom)[:, None]
    binnen = x - nn * STOF
    n = len(x)
    alles = np.concatenate([vlakken, vlakken[:, ::-1] + n])
    rand = []
    for lus in lussen:
        for a, b in zip(lus, lus[1:] + lus[:1]):
            rand.append((b, a, a + n, b + n))
    delen = [(np.concatenate([buiten, binnen]), np.concatenate([alles, np.array(rand)]))]
    vlak = boom(x, vlakken)
    for lus in lussen:
        if patroon[lus, 2].mean() > 1.1:
            delen.append(_bies(x[lus], nn[lus], vlak, lichaam))
    return delen, vlak


# Dwarsdoorsnede van de bies: afstand vanaf de rand naar binnen en hoogte op het hart van de stof, in mm.
BIES = [(9.6, 0.30), (9.3, 1.15), (8.6, 1.50), (7.7, 1.45), (7.1, 1.05), (6.5, 1.45), (5.0, 1.72), (3.0, 1.80), (1.3, 1.68),
        (0.2, 1.32), (-0.45, 0.65), (-0.55, 0.0), (-0.4, -0.6), (0.2, -1.05), (1.5, -1.25), (4.5, -1.25), (7.5, -1.2),
        (8.6, -0.95), (8.9, -0.3)]


def _bies(punten, normalen, vlak, lichaam):
    """Een omgevouwen strook langs de rand: hij volgt de stof en heeft een stiklijn vlak voor zijn binnenrand."""
    lengte = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(punten, -1, 0) - punten, axis=1))])
    aantal = int(lengte[-1] / 0.0021)
    s = np.arange(aantal) / aantal * lengte[-1]

    def herneem(w):
        dicht = np.concatenate([w, w[:1]])
        return np.stack([np.interp(s, lengte, dicht[:, k]) for k in range(3)], 1)

    p, nn = herneem(punten), herneem(normalen)
    for _ in range(3):
        p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
    for _ in range(12):
        nn = eenheid(np.roll(nn, 1, 0) + 2 * nn + np.roll(nn, -1, 0))
    raak = eenheid(np.roll(p, -1, 0) - np.roll(p, 1, 0))
    naar = eenheid(np.cross(nn, raak))
    ringen = np.zeros((aantal, len(BIES), 3))
    for i in range(aantal):
        breed = 1 + 0.07 * ruis(s[i] * 14, 7.7)
        bol = 1 + 0.18 * ruis(s[i] * 60, 3.3)
        for k, (d, h) in enumerate(BIES):
            q = Vector(p[i] + naar[i] * d * breed * 0.001)
            hart = vlak.find_nearest(q)[0] if d > 0.5 else q
            ringen[i, k] = np.array(hart) + nn[i] * h * (bol if h > 0 else 1) * 0.001
    for ronde in range(3):  # de binnenkant blijft een millimeter van de huid
        for i in range(aantal):
            tekort, weg = 0.0, None
            for k in range(11, len(BIES)):
                for t in lichaam:
                    d, uit = getekend(t, ringen[i, k], 0.01)
                    if uit is not None and 0.0013 - d > tekort:
                        tekort, weg = 0.0013 - d, np.array(uit)
            if weg is not None:
                ringen[i] += weg * tekort
        for _ in range(2):
            ringen = (np.roll(ringen, 1, 0) + 4 * ringen + np.roll(ringen, -1, 0)) / 6
    m = len(BIES)
    v = [(i * m + k, i * m + (k + 1) % m, ((i + 1) % aantal) * m + (k + 1) % m, ((i + 1) % aantal) * m + k)
         for i in range(aantal) for k in range(m)]
    return ringen.reshape(-1, 3), np.array(v)


# ---------------------------------------------------------------------------------------------------------------------
# Leer: platen over een ondergrond.

def randstappen(lang, stap, fijn=(0.0, 0.00015, 0.0005, 0.0011, 0.0018)):
    """Verdeling van 0 tot `lang` met extra punten aan beide kanten, zodat de rand rond kan zijn."""
    midden = np.linspace(fijn[-1], lang - fijn[-1], max(int((lang - 2 * fijn[-1]) / stap), 1) + 1)
    return np.concatenate([fijn[:-1], midden, [lang - f for f in reversed(fijn[:-1])]])


def rond(e, dik, r=0.0011):
    """Dikte van het leer op afstand `e` van de rand, met een afgeronde kant."""
    u = np.clip(e / r, 0, 1)
    return dik - r * (1 - np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1)))


def groef(e, plek, breed, diep):
    return -diep * np.exp(-((e - plek) / breed) ** 2)


def rasternormalen(s, naar_buiten):
    du = np.gradient(s, axis=0)
    dv = np.gradient(s, axis=1)
    nn = eenheid(np.cross(du, dv))
    return np.where((nn * naar_buiten).sum(-1, keepdims=True) < 0, -nn, nn)


def plaat(onder, boven):
    """Gesloten huid om een onder- en bovenraster (rijen, kolommen, 3)."""
    r, k = onder.shape[:2]
    n = r * k
    i = np.arange(n).reshape(r, k)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    vlakken = [np.stack([a, b, c, d], 1), np.stack([d, c, b, a], 1) + n]
    om = np.concatenate([i[0, :-1], i[:-1, -1], i[-1, :0:-1], i[:0:-1, 0]])
    na = np.roll(om, -1)
    vlakken.append(np.stack([na, om, om + n, na + n], 1))
    return np.concatenate([boven.reshape(-1, 3), onder.reshape(-1, 3)]), np.concatenate(vlakken)


def bol_omhulsel(h, as_):
    """Kleinste holle omhulling boven de hoogten `h` langs één as: wat een gespannen plaat doet boven holtes."""
    h = np.moveaxis(h, as_, 0).copy()
    n = h.shape[0]
    for j in range(h.shape[1]):
        kolom = h[:, j]
        top = []
        for i in range(n):
            while len(top) > 1 and (kolom[top[-1]] - kolom[top[-2]]) * (i - top[-1]) <= (kolom[i] - kolom[top[-1]]) * (top[-1] - top[-2]):
                top.pop()
            top.append(i)
        h[:, j] = np.interp(np.arange(n), top, kolom[top])
    return np.moveaxis(h, 0, as_)


def verbreed(h, as_, n):
    """Trekt elk punt op naar het hoogste van zijn buren, zodat een plaat ook tussen twee metingen vrij blijft."""
    h = np.moveaxis(h, as_, 0)
    for _ in range(n):
        g = np.concatenate([h[:1], h, h[-1:]])
        h = np.maximum(np.maximum(g[:-2], g[1:-1]), g[2:])
    return np.moveaxis(h, 0, as_)


def vervaag(h, as_, n):
    h = np.moveaxis(h, as_, 0)
    for _ in range(n):
        g = np.concatenate([h[:1] * 2 - h[1:2], h, h[-1:] * 2 - h[-2:-1]])
        h = (g[:-2] + 2 * g[1:-1] + g[2:]) / 4
    return np.moveaxis(h, 0, as_)


def _borststuk(steun):
    """Het borststuk: een stugge plaat die op buik en ribben rust en bovenaan van de borst af staat."""
    boven, onder, half = 1.394, 1.087, 0.092
    u = randstappen(2 * half, 0.00125) - half
    v = randstappen(boven - onder, 0.00125)
    x0, z0 = np.meshgrid(u, boven - v)
    # Omtrek: ronde hoeken bovenaan, onregelmatig gesneden randen, iets breder naar onder en een graad scheef.
    af = np.clip(0.005 - (boven - z0), 0, 0.005)
    hoek = 0.005 - np.sqrt(np.clip(0.005 ** 2 - af ** 2, 0, None))
    golf = np.array([[0.0009 * ruis(z * 22, 1.5 if k else 9.1) + 0.0005 * ruis(z * 90, 4.5 if k else 2.1) for k in (0, 1)]
                     for z in z0[:, 0]])
    kant = np.where(x0 < 0, golf[:, :1], golf[:, 1:])
    breed = 1 + 0.025 * (boven - z0) / 0.3
    x = (x0 * (half - hoek + kant) / half) * breed + 0.0015
    rij_golf = np.array([0.0011 * ruis(a * 26, 5.5) for a in u])
    z = z0 + x0 * 0.012 + rij_golf[None, :] * zacht((z0 - 1.30) / 0.09)
    # Steun op een grof raster: hoe ver naar voren (-y) moet het leer minstens liggen.
    gx, gz = np.linspace(-0.100, 0.100, 81), np.linspace(1.084, 1.402, 128)
    h = np.full((len(gz), len(gx)), np.nan)
    for i, zz in enumerate(gz):
        for j, xx in enumerate(gx):
            for t in steun:
                p = t.ray_cast(Vector((xx, -0.5, zz)), Vector((0, 1, 0)))[0]
                if p is not None and p.y < 0 and not h[i, j] > -p.y:
                    h[i, j] = -p.y
    for j in range(len(gx)):
        ok = ~np.isnan(h[:, j])
        h[:, j] = np.interp(gz, gz[ok], h[ok, j])
    h = verbreed(verbreed(h, 0, 1), 1, 1)
    gxx, gzz = np.meshgrid(gx, gz)
    volg = h.copy()
    for _ in range(5):  # rond de ribben buigt het leer mee, zonder in de plooien te zakken
        volg = np.maximum(vervaag(vervaag(volg, 0, 60), 1, 12), h)
    strak = 0.2 * bol_omhulsel(h, 1) + 0.8 * volg
    # Stug leer: glad over de plooien heen. Waar het hemd er nog door zou komen, tilt het een breed stuk op.
    strak = vervaag(vervaag(np.maximum(0.6 * bol_omhulsel(strak, 0) + 0.4 * strak, h), 0, 90), 1, 14)
    for _ in range(120):
        tekort = np.maximum(h + VRIJ + 0.0004 - strak, 0)
        if tekort.max() < 0.00005:
            break
        strak += 1.2 * vervaag(vervaag(verbreed(verbreed(tekort, 0, 12), 1, 5), 0, 300), 1, 14)
    band = zacht((1.150 - gzz) / 0.034)  # onderaan trekt de riem het leer tegen de broek
    strak = strak * (1 - band) + np.maximum(vervaag(h, 1, 3), h) * band
    # Knikken: scherpe vouwen waar hij bukt en waar het leer ooit dubbel lag. Alleen naar voren, nooit in het hemd.

    def knik(px, pz, graden, hoog, wijd, lang):
        """Scherpe vouw: een steile en een flauwe kant, naar de uiteinden toe weg."""
        def f(xx, zz):
            c, s = math.cos(math.radians(graden)), math.sin(math.radians(graden))
            langs, dwars = (xx - px) * c + (zz - pz) * s, -(xx - px) * s + (zz - pz) * c
            dwars = dwars + 0.003 * np.sin(langs * 38) + 0.001 * np.sin(langs * 130)
            dak = np.where(dwars > 0, np.clip(1 - dwars / wijd, 0, 1), np.clip(1 + dwars / (wijd * 0.45), 0, 1))
            return hoog * dak ** 1.25 * (1 - zacht((np.abs(langs) - lang * 0.4) / (lang * 1.3)))
        return f

    vouwen = [knik(0.034, 1.184, 9, 0.0050, 0.030, 0.050), knik(-0.056, 1.212, -24, 0.0046, 0.024, 0.036),
              knik(-0.030, 1.150, -5, 0.0032, 0.018, 0.040), knik(0.074, 1.262, 58, 0.0040, 0.018, 0.030),
              knik(-0.066, 1.345, 38, 0.0038, 0.020, 0.026)]
    strak += 0.0030 * zacht((gxx - 0.066) / 0.03) * zacht((1.30 - gzz) / 0.06) * zacht((gzz - 1.14) / 0.05)  # rand krult
    strak += 0.0020 * zacht((-gxx - 0.070) / 0.03) * zacht((1.24 - gzz) / 0.04) * zacht((gzz - 1.14) / 0.04)
    strak = vervaag(vervaag(strak, 0, 1), 1, 1)
    tekort = np.maximum(h + VRIJ + 0.0004 * (1 - 1.2 * band) - strak, 0)
    strak += tekort

    def lees(xx, zz):
        a = np.clip((xx - gx[0]) / (gx[1] - gx[0]), 0, len(gx) - 1.001)
        b = np.clip((zz - gz[0]) / (gz[1] - gz[0]), 0, len(gz) - 1.001)
        i, j = b.astype(int), a.astype(int)
        fa, fb = a - j, b - i
        glad = ((strak[i, j] * (1 - fa) + strak[i, j + 1] * fa) * (1 - fb)
                + (strak[i + 1, j] * (1 - fa) + strak[i + 1, j + 1] * fa) * fb)
        return glad + sum(f(xx, zz) for f in vouwen)

    huid = np.array([[ruis(a * 45, b * 45, 1.0) * 0.00035 + ruis(a * 130, b * 130, 5.0) * 0.00012 for a, b in zip(ra, rb)]
                     for ra, rb in zip(x, z)])
    achter = np.stack([x, -lees(x, z), z], -1)
    nn = rasternormalen(achter, np.array((0, -1.0, 0)))
    rand_x, rand_b = half - np.abs(x0), boven - z0
    rand = np.minimum(rand_x, rand_b)
    dik = rond(np.minimum(rand, z0 - onder), np.interp(z0, [1.112, 1.135], [0.0020, LEER])) + huid * zacht(rand / 0.004)
    dik += 0.0011 * (1 - zacht((rand_b - 0.0105) / 0.0012)) * zacht(rand_b / 0.0012 + 0.2)  # omgeslagen bovenrand
    dik += groef(rand_b, 0.0088, 0.0006, 0.0006) + groef(np.where(rand_b > 0.011, rand_x, 1), 0.0042, 0.0006, 0.0006)
    voor = achter + nn * dik[..., None]
    return plaat(achter, voor), (lambda xx, zz: lees(np.asarray(xx), np.asarray(zz)))


def _zakje(bib):
    """Het zakje: opgestikt aan drie kanten, bovenaan uitgezakt zodat de opening gaapt."""
    breed, hoog, straal = 0.127, 0.102, 0.013
    u, v = randstappen(breed, 0.0012) - breed / 2, randstappen(hoog, 0.0012)
    uu, vv = np.meshgrid(u, v)
    van_onder = hoog - vv
    af = np.clip(straal - van_onder, 0, straal)
    smal = straal - np.sqrt(np.clip(straal ** 2 - af ** 2, 0, None))
    half = breed / 2
    pu = uu * (half - smal) / half
    draai = math.radians(-1.6)
    zak = 0.0022 * (1 - (uu / half) ** 2) * (1 - zacht(vv / 0.03))  # de bovenrand hangt in het midden door
    pv = vv + zak
    x = 0.008 + pu * math.cos(draai) - pv * math.sin(draai) * -1
    z = 1.331 + pu * math.sin(draai) - pv * math.cos(draai)
    y = np.empty_like(x)
    for i in range(x.shape[0]):
        for j in range(x.shape[1]):
            y[i, j] = bib.ray_cast(Vector((x[i, j], -0.4, z[i, j])), Vector((0, 1, 0)))[0].y
    # Dubbel leer vlakt de kleine bulten eronder uit.
    vlak = np.minimum(vervaag(vervaag(y, 0, 14), 1, 14), y) - 0.0004
    rand = np.minimum(half - np.abs(uu), van_onder)
    buik = zacht(rand / 0.020)
    gaap = 0.0052 * buik * (1 - zacht((vv - 0.004) / 0.050)) * (1 - 0.35 * uu / half) + 0.0022 * buik
    gaap = gaap + 0.0012 * buik * np.array([[ruis(a * 38, b * 30, 8.0) for a, b in zip(ra, rb)] for ra, rb in zip(uu, vv)])
    achter = np.stack([x, vlak - np.maximum(gaap, 0), z], -1)
    nn = rasternormalen(achter, np.array((0, -1.0, 0)))
    dik = rond(np.minimum(rand, vv), 0.0024) + groef(np.where(vv > 0.017, rand, 1), 0.0034, 0.0006, 0.0005)
    dik += 0.0009 * (1 - zacht((vv - 0.0160) / 0.0012)) + groef(vv, 0.0142, 0.0006, 0.0005)
    return plaat(achter, achter + nn * dik[..., None])


class Baan:
    """Een riem van leer langs een pad om de schouder. Plek op het pad: x, z en de hoek van voor (0) naar achter (pi)."""

    def __init__(self, pad, breed, steun, dik=LEER, bulten=(), rol=(), spanning=40, gaten=(), stap=0.0009, einden=(0.004, 0.004),
                 stiksel=True, vrij=VRIJ, wijd=0.0022):
        pad = np.array(pad, float)
        draai = Vector((0, 0.017, 1.437))

        def straal(p):
            d = np.array((0, -math.cos(p[2]), math.sin(p[2])))
            z = p[1]
            return np.array((p[0], draai.y, z)) + d * 0.4, d

        # Plekken op gelijke afstand langs de echte lengte.
        grof = np.array([np.interp(np.linspace(0, len(pad) - 1, 400), np.arange(len(pad)), pad[:, k]) for k in range(3)]).T
        op = []
        for p in grof:
            o, d = straal(p)
            t = [q[3] for q in (b.ray_cast(Vector(o), Vector(-d)) for b in steun) if q[0] is not None]
            op.append(o - d * (min(t) if t else 0.3))
        op = np.array(op)
        for _ in range(10):
            op[1:-1] = (op[:-2] + 2 * op[1:-1] + op[2:]) / 4
        ver = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(op, axis=0), axis=1))])
        self.lang = ver[-1]
        self.s = randstappen(self.lang, stap)
        self.pad = np.stack([np.interp(self.s, ver, grof[:, k]) for k in range(3)], 1)
        b = randstappen(breed, 0.0008) - breed / 2
        self.b = b
        r, k = len(self.s), len(b)
        stralen = [straal(p) for p in self.pad]
        self.uit = np.array([d for _, d in stralen])
        oor = np.array([o for o, _ in stralen]) - self.uit * 0.4
        proef = np.linspace(-breed / 2 - 0.001, breed / 2 + 0.001, 11)
        hoog = np.full((r, len(proef)), np.nan)
        for i in range(r):
            for j, w in enumerate(proef):
                o = Vector(oor[i] + self.uit[i] * 0.4 + np.array((w, 0, 0)))
                t = [q[3] for q in (x.ray_cast(o, Vector(-self.uit[i])) for x in steun) if q[0] is not None]
                if t:
                    hoog[i, j] = 0.4 - min(t)
        for j in range(len(proef)):
            ok = ~np.isnan(hoog[:, j])
            hoog[:, j] = np.interp(self.s, self.s[ok], hoog[ok, j])
        # Een straal die langs de halslijn naar binnen schiet, raakt de overkant: die telt niet mee.
        hoog = np.maximum(hoog, np.median(hoog, axis=1, keepdims=True) - 0.006)
        hoog = verbreed(hoog, 0, max(int(round(wijd / stap)), 1))
        # Dwars is de riem recht: een helling per plek, plus de rol die ik wil.
        helling = (hoog * proef).sum(1) / (proef ** 2).sum()
        helling = np.clip(vervaag(helling, 0, 16 * int(12 * (0.0013 / stap) ** 2)), -0.35, 0.35)
        for plek, wijd, graden in rol:
            helling = helling + math.tan(math.radians(graden)) * np.exp(-((self.s - plek) / wijd) ** 2)
        nodig = (hoog - helling[:, None] * proef).max(1)
        h = nodig.copy()
        veel = int(12 * (0.0013 / stap) ** 2)
        for _ in range(spanning):
            h = np.maximum(vervaag(h, 0, veel), nodig)
        h = np.maximum(vervaag(h, 0, 2 * veel), nodig)
        h = np.maximum(vervaag(h, 0, veel), nodig) + vrij
        bult = np.zeros(r)
        for plek, hoogte, wijd in bulten:
            bult = np.maximum(bult, hoogte * (1 - zacht((np.abs(self.s - plek) - 0.0015) / wijd)))
        # Einden: afgerond over `einden` meter.
        smal = np.ones(r)
        for e, van in ((einden[0], self.s), (einden[1], self.lang - self.s)):
            q = np.clip(1 - van / e, 0, 1)
            ronding = min(e / (breed / 2), 1)
            smal = np.minimum(smal, 1 - ronding * (1 - np.sqrt(np.clip(1 - q ** 2, 0, 1))) * 0.97)
        kort = np.cos(np.arctan(helling))
        golf = np.array([0.0005 * ruis(q * 45, breed * 900, pad[0, 0] * 50) for q in self.s])
        bb = b[None, :] * (smal * kort)[:, None] + golf[:, None]
        vals = helling[:, None] * bb + h[:, None] + bult[:, None]
        self.onder = oor[:, None] + np.stack([bb, np.zeros_like(bb), np.zeros_like(bb)], -1) + self.uit[:, None] * vals[..., None]
        self.nn = rasternormalen(self.onder, self.uit[:, None])
        rand_b = breed / 2 * smal[:, None] - np.abs(b[None, :] * smal[:, None])
        rand = np.minimum(rand_b, np.minimum(self.s, self.lang - self.s)[:, None])
        d = rond(rand, dik)
        if stiksel:
            d = d + groef(rand, 0.0030, 0.0005, 0.00045)
        d = d + np.array([[ruis(q * 60, w * 60, breed * 77) * 0.0002 for w in b] for q in self.s])
        for gs, gb, gr in gaten:
            straal_ = np.hypot(self.s[:, None] - gs, b[None, :] - gb)
            d = d - (dik - 0.0006) * (1 - zacht((straal_ - gr * 0.55) / (gr * 0.8)))
            d = d + 0.0003 * np.exp(-((straal_ - gr * 1.8) / (gr * 0.5)) ** 2)
        self.dik = dik
        self.boven = self.onder + self.nn * d[..., None]
        self.net = plaat(self.onder, self.boven)
        self.boom = boom(*self.net)

    def plek(self, s):
        """Assenstelsel op afstand `s`: hart van de onderkant zonder bult, langs, dwars en naar buiten."""
        i = int(np.argmin(np.abs(self.s - s)))
        j = len(self.b) // 2
        a, b = max(i - 6, 0), min(i + 6, len(self.s) - 1)
        langs = eenheid(self.boven[b, j] - self.boven[a, j])
        dwars = eenheid(self.onder[i, -1] - self.onder[i, 0])
        dwars = eenheid(dwars - langs * (dwars @ langs))
        nn = np.cross(langs, dwars)
        if nn @ self.uit[i] < 0:
            nn = -nn
        return self.boven[i, j], langs, dwars, nn

    def s_bij(self, z, achter):
        """Afstand langs het pad waar de riem hoogte `z` kruist, voor of achter."""
        j = len(self.b) // 2
        keus = (self.pad[:, 2] > 1.6) if achter else (self.pad[:, 2] < 1.5)
        i = np.where(keus)[0]
        return self.s[i[np.argmin(np.abs(self.onder[i, j, 2] - z))]]


# ---------------------------------------------------------------------------------------------------------------------
# Metaal.

def buis(pad, straal, n=10, dicht=False):
    pad = np.array(pad, float)
    m = len(pad)
    if dicht:
        raak = eenheid(np.roll(pad, -1, 0) - np.roll(pad, 1, 0))
    else:
        raak = eenheid(np.gradient(pad, axis=0))
    straal = np.full(m, straal) if np.isscalar(straal) else np.array(straal)
    u = np.cross(raak[0], (0.3, 0.9, 0.2))
    punten = []
    for i in range(m):
        u = eenheid(u - raak[i] * (u @ raak[i]))
        w = np.cross(raak[i], u)
        for h in np.linspace(0, 2 * math.pi, n, endpoint=False):
            punten.append(pad[i] + (u * math.cos(h) + w * math.sin(h)) * straal[i])
    v = [(i * n + k, i * n + (k + 1) % n, ((i + 1) % m) * n + (k + 1) % n, ((i + 1) % m) * n + k)
         for i in range(m if dicht else m - 1) for k in range(n)]
    if not dicht:
        for i, tegen in ((0, -1), (m - 1, 1)):
            c = len(punten)
            punten.append(pad[i] + raak[i] * tegen * straal[i] * 0.5)
            v += [(i * n + k, i * n + (k + 1) % n, c)[::tegen] for k in range(n)]
    return np.array(punten), v


def samen(delen):
    punten, vlakken, n = [], [], 0
    for p, v in delen:
        punten.append(np.asarray(p))
        vlakken += [tuple(int(i) + n for i in f) for f in v]
        n += len(p)
    return np.concatenate(punten), vlakken


def rechthoek(b, h, r, n=7):
    """Omtrek van een rechthoek met ronde hoeken, als (dwars, langs)."""
    uit = []
    for cx, cy, a0 in ((b - r, h - r, 0), (-b + r, h - r, 90), (-b + r, -h + r, 180), (b - r, -h + r, 270)):
        for a in np.linspace(a0, a0 + 90, n):
            uit.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
    dicht = []
    for (a, b_), (c, d) in zip(uit, uit[1:] + uit[:1]):
        m = max(int(math.hypot(c - a, d - b_) / 0.002), 1)
        dicht += [(a + (c - a) * t / m, b_ + (d - b_) * t / m) for t in range(m)]
    return dicht


def _gesp(baan, s, bult, half, lang, draad, scheef, tong=True):
    """Schuifgesp: boven- en onderkant liggen op het leer, de middenstang zit eronder. Geeft het net en zijn hart."""
    top, langs, dwars, nn = baan.plek(s)
    basis = top - nn * (bult + baan.dik)
    c, q = math.cos(math.radians(scheef)), math.sin(math.radians(scheef))
    l2, d2 = langs * c + dwars * q, dwars * c - langs * q
    delen, hoogte = [], baan.dik + draad + 0.0003

    def punt(a, b, h):
        return basis + d2 * a + l2 * b + nn * h

    ring = rechthoek(half, lang, 0.0042)
    for _ in range(60):  # optillen tot hij het leer niet meer raakt
        raam = buis([punt(a, b, hoogte + 0.0006 * math.cos(b / lang * 1.5)) for a, b in ring], draad, 12, True)
        d = min(getekend(baan.boom, p, 0.02)[0] for p, (a, b) in zip(raam[0], [ring[i // 12] for i in range(len(raam[0]))])
                if abs(b) > lang * 0.6)
        if d > 0.0002:
            break
        hoogte += 0.00015
    delen.append(raam)
    laag = bult - draad - 0.0003
    stang = [(-half, hoogte), (-half + 0.0012, hoogte * 0.7 + laag * 0.3), (-half + 0.0022, laag), (0, laag),
             (half - 0.0022, laag), (half - 0.0012, hoogte * 0.7 + laag * 0.3), (half, hoogte)]
    delen.append(buis([punt(a, 0, h) for a, h in stang], draad * 0.85, 10))
    if tong:
        over = bult + baan.dik + draad * 0.8 + 0.0003
        eind = hoogte + draad * 1.75
        teken = 1.0
        pen = [(0.0, over), (0.35 * lang, over + 0.0004), (0.75 * lang, (over + eind) / 2 + 0.0005), (1.0 * lang, eind), (1.16 * lang, eind - 0.0006)]
        delen.append(buis([punt(0.0006, teken * b, h) for b, h in pen], [draad * .8, draad * .8, draad * .75, draad * .7, draad * .5], 10))
        oog = [punt(0.0006 + 0.0022 * math.cos(a), 0.0018 * math.sin(a), over + 0.0001) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
        delen.append(buis(oog, draad * 0.5, 8, True))
    return samen(delen), basis


def _nagel(plek, nn, straal, kans):
    """Klinknagel: een platte ring met een bolle, licht ingeslagen kop."""
    nn = eenheid(np.asarray(nn))
    u = eenheid(np.cross(nn, (0.2, 0.3, 0.9)))
    w = np.cross(nn, u)
    r = straal
    lijn = [(r * 0.9, -0.0009), (r * 1.18, -0.0002), (r * 1.22, 0.0003), (r * 1.16, 0.0008), (r * 1.02, 0.00095), (r * 0.96, 0.0008),
            (r * 0.95, 0.0012), (r * 0.86, 0.0019), (r * 0.68, 0.0025), (r * 0.45, 0.00285), (r * 0.2, 0.0030)]
    n, punten = 28, []
    kantel = kans.uniform(-0.05, 0.05, 2)
    deuk = kans.uniform(0, 6.28)
    for a, h in lijn:
        for k in range(n):
            t = 2 * math.pi * k / n
            x, y = a * math.cos(t), a * math.sin(t)
            hh = h + kantel[0] * x + kantel[1] * y
            if h > 0.0011:
                hh -= 0.0005 * math.exp(-((x - r * .4 * math.cos(deuk)) ** 2 + (y - r * .4 * math.sin(deuk)) ** 2) / (r * .35) ** 2)
            punten.append(plek + u * x + w * y + nn * hh)
    v = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(lijn) - 1) for k in range(n)]
    v += [tuple(reversed(range(n))), tuple((len(lijn) - 1) * n + k for k in range(n))]
    return np.array(punten), v


# ---------------------------------------------------------------------------------------------------------------------
# Samenstellen.

def _materiaal(stof):
    naam = "LV01_K_" + stof
    mat = bpy.data.materials.get(naam) or bpy.data.materials.new(naam)
    mat.diffuse_color = KLEUREN[stof]
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = KLEUREN[stof]
    bsdf.inputs["Roughness"].default_value = {"katoen": 0.95, "messing": 0.42}.get(stof, 0.62)
    bsdf.inputs["Metallic"].default_value = 1.0 if stof == "messing" else 0.0
    return mat


def _maak(naam, net, stof, col, bot=None, hart=None):
    punten, vlakken = net
    hart = np.zeros(3) if hart is None else np.asarray(hart)
    m = bpy.data.meshes.new(naam)
    m.from_pydata((np.asarray(punten) - hart).tolist(), [], [tuple(int(i) for i in f) for f in vlakken])
    m.validate()
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(m)
    bm.free()
    m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    m.materials.append(_materiaal(stof))
    ob = bpy.data.objects.new(naam, m)
    ob.location = hart
    if bot:
        ob["bone"] = bot
    col.objects.link(ob)
    return ob


def bouw(cache=None):
    oud = bpy.data.collections.get(COLLECTIE)
    if oud:
        for ob in list(oud.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(oud)
    col = bpy.data.collections.new(COLLECTIE)
    bpy.context.scene.collection.children.link(col)
    kans = np.random.RandomState(14)

    # Hemd.
    robot = [boom_van(["LV01_robot_schouder"]), boom_van(["LV01_robot_bovenarm"])]
    lichaam = [boom_van(["LV01_romp"]), boom_van(["LV01_arm_l"])] + robot
    broek, riem = boom_van(["LV01_broek"]), boom_van(["LV01_riem"])
    veld = _knip(robot)
    kern = _kern()
    net = _patroon(kern, veld)
    klad = os.path.join(cache, "hemd.npy") if cache else None
    if klad and os.path.exists(klad):
        x = np.load(klad)
    else:
        kern_boom = BVHTree.FromPolygons([v.co for v in kern.vertices], [p.vertices[:] for p in kern.polygons])
        t = time.time()
        afstand = Afstandsveld([kern_boom] + lichaam[1:], (-.20, -.16, .97), (.20, .15, 1.60), 0.005)
        x = _hangen(net, veld, afstand)
        print("doek gehangen in", round(time.time() - t), "s,", len(x), "punten")
        if klad:
            np.save(klad, x)
    fijn, vlakken, patroon = _fijn(net, x)
    delen, _ = _hemd_vol(fijn, vlakken, patroon, lichaam, riem)
    hemd = samen(delen)
    _maak("LV01_K_onderhemd", hemd, "katoen", col)["schil"] = len(delen[0][1])
    hemd_boom = boom(*hemd)

    # Borststuk met zakje.
    bib_net, _ = _borststuk([hemd_boom, broek])
    bib = boom(*bib_net)
    zak_net = _zakje(bib)
    zak = boom(*zak_net)
    print("zakje door het borststuk:", len(bib.overlap(zak)), "vlakken")
    _maak("LV01_K_schort_borst", samen([bib_net, zak_net]), "leer", col)

    def nagel(naam, plek, nn, straal, bot):
        _maak("LV01_K_nagel_" + naam, _nagel(np.asarray(plek), nn, straal, kans), "messing", col, bot, plek)

    for naam, x0, z0 in (("zak_r", -0.0475, 1.3245), ("zak_l", 0.0630, 1.3215)):
        raak = zak.ray_cast(Vector((x0, -0.4, z0)), Vector((0, 1, 0)))
        nagel(naam, raak[0], raak[1], 0.0043, "spine_04")

    # Bretels: lip op het borststuk, gesp, riem over de schouder, gesp op de rug, lip over de broekriem.
    pi = math.pi
    for s, kant in ((1, "l"), (-1, "r")):
        links = s > 0
        voor_x = 0.0785 if links else -0.0765
        gesp_v = 1.420 if links else 1.4235
        gesp_a = 1.3045 if links else 1.3085
        lip = Baan([(voor_x - s * 0.001, 1.366 if links else 1.369, 0), (voor_x - s * 0.0005, 1.395, 0), (voor_x, gesp_v + 0.007, 0)],
                   0.0215, [hemd_boom, bib], dik=0.0026, spanning=3, vrij=0.0027, einden=(0.0100, 0.002), gaten=((0.036, 0.0, 0.0016),))
        # Links ligt de riem bij het sleutelbeen half op zijn kant; rechts zwerft hij op de rug.
        pad = [(voor_x, gesp_v - 0.0205, 0), (voor_x, gesp_v, 0), (voor_x + s * 0.001, 1.437, 0)]
        for h in np.linspace(0.15, pi - 0.12, 16):
            t = h / pi
            pad.append((s * (0.0780 + 0.0030 * math.sin(h)) + (0.0045 * math.sin(h * 2) if links else 0.0015 * math.sin(h)), 1.437, h))
        for z in np.linspace(1.425, 1.132, 12):
            zwerf = -0.0025 * math.sin((z - 1.13) * 16) if links else 0.0050 * math.sin((z - 1.13) * 11) - 0.001
            pad.append((float(bretel_x(z, s)) + zwerf, z, pi))
        # Eerst meten waar de gespen vallen, dan bouwen met de bulten erin.
        proef = Baan(pad, 0.027, [hemd_boom, bib, lip.boom], spanning=30, stap=0.004)
        s_v, s_a = proef.s_bij(gesp_v, False), proef.s_bij(gesp_a, True)
        s_top = proef.s_bij(1.47, False)
        bult = 0.0040
        gaten = [(s_v + 0.030, 0.0, 0.0017)] + [(s_a + d, 0.0, 0.0017) for d in (-0.055, -0.030, 0.030, 0.052)]
        rol = [(s_v + 0.062, 0.032, 17)] if links else [(s_a - 0.085, 0.040, -13), (s_v + 0.055, 0.03, -5)]
        riem_b = Baan(pad, 0.027, [hemd_boom, bib, lip.boom], vrij=0.0016, bulten=((s_v, bult, 0.0085), (s_a, bult, 0.0085)), rol=rol, gaten=gaten,
                      spanning=30, einden=(0.005, 0.003))
        x_o = float(bretel_x(1.12, s)) + (0.0005 if links else -0.0008)
        dwaal = 0.0012 if links else -0.0018
        lip_a = Baan([(x_o + dwaal, 1.158 if links else 1.155, pi), (x_o, 1.115, pi), (x_o - dwaal * 0.5, 1.0800, pi)], 0.0262,
                     [hemd_boom, broek, riem, riem_b.boom], dik=0.0028, vrij=0.0019, wijd=0.0045, spanning=4, einden=(0.004, 0.006),
                     bulten=((0.0125, 0.0032, 0.007),))
        _maak("LV01_K_bretel_" + kant, samen([lip.net, riem_b.net, lip_a.net]), "leer_bretel", col)
        ob, hart = _gesp(riem_b, s_v, bult, 0.0172, 0.0118, 0.0016, 4 if links else -6)
        _maak("LV01_K_gesp_voor_" + kant, ob, "messing", col, "spine_05", hart)
        ob, hart = _gesp(riem_b, s_a, bult, 0.0172, 0.0122, 0.0016, -3 if links else 5)
        _maak("LV01_K_gesp_achter_" + kant, ob, "messing", col, "spine_04", hart)
        # Smalle ring onder de lip op de rug.
        top, langs, dwars, nn = lip_a.plek(0.0125)
        hart = top - nn * (lip_a.dik + 0.0014 + 0.0002)
        ring = buis([hart + dwars * a + langs * (b + 0.0055) + nn * (0.0 if b < 0 else -0.0002) for a, b in rechthoek(0.0160, 0.0065, 0.003)],
                    0.0013, 10, True)
        _maak("LV01_K_ring_achter_" + kant, ring, "messing", col, "spine_03", hart)
        plek, _, _, nn = lip.plek(0.0105)
        nagel("borst_" + kant, plek, nn, 0.0048, "spine_05")
        for naam, z, bot in (("rug", 1.1255, "spine_03"), ("riem", 1.0945, "spine_02")):
            i = lip_a.s_bij(z, True)
            plek, _, _, nn = lip_a.plek(i)
            nagel(naam + "_" + kant, plek, nn, 0.0046, bot)
    for m in (net, kern):
        bpy.data.meshes.remove(m)
    return col


# ---------------------------------------------------------------------------------------------------------------------
# Metingen.

def meet(col):
    """Driehoeken, open randen, losse punten, overlap tussen de stukken en de kleinste afstand tot elke laag eronder."""
    uit, bomen, punten = {}, {}, {}
    for ob in sorted(col.objects, key=lambda o: o.name):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        uit[ob.name] = {"driehoeken": sum(len(f.verts) - 2 for f in bm.faces), "open_randen": sum(e.is_boundary for e in bm.edges),
                        "niet_dicht": sum(not e.is_manifold and not e.is_boundary for e in bm.edges),
                        "losse_punten": sum(not v.link_faces for v in bm.verts), "bone": ob.get("bone")}
        bm.free()
        bomen[ob.name] = boom_van([ob.name])
        punten[ob.name] = [ob.matrix_world @ v.co for v in ob.data.vertices]
    onder = {"onderhemd": ["LV01_romp", "LV01_arm_l", "LV01_robot_schouder", "LV01_robot_bovenarm", "LV01_riem", "LV01_broek"],
             "schort_borst": ["LV01_K_onderhemd", "LV01_broek", "LV01_riem"],
             "bretel_l": ["LV01_K_onderhemd", "LV01_K_schort_borst", "LV01_riem", "LV01_arm_l", "LV01_hoofd"],
             "bretel_r": ["LV01_K_onderhemd", "LV01_K_schort_borst", "LV01_riem", "LV01_robot_schouder", "LV01_hoofd"]}
    for naam, lagen in onder.items():
        naam = "LV01_K_" + naam
        for laag in lagen:
            if laag not in bomen:
                bomen[laag] = boom_van([laag])
            kleinst, waar = 1.0, None
            for p in punten[naam]:
                d = bomen[laag].find_nearest(p, 0.1)
                if d[0] is not None and d[3] < kleinst:
                    kleinst, waar = d[3], p
            uit[naam]["tot_" + laag] = {"mm": round(kleinst * 1000, 2), "bij": [round(c, 3) for c in waar] if waar else None,
                                        "kruisingen": len(bomen[naam].overlap(bomen[laag]))}
    for ob in col.objects:  # metaal: raakt het de lagen eronder?
        if "gesp" in ob.name or "ring" in ob.name:
            uit[ob.name]["kruisingen"] = {n[7:]: len(bomen[ob.name].overlap(bomen["LV01_K_" + n[7:]])) for n in
                                          ("LV01_K_bretel_" + ob.name[-1], "LV01_K_onderhemd", "LV01_K_schort_borst")}
    hemd = bpy.data.objects["LV01_K_onderhemd"].data
    speling = []  # hoe diep het ingestopte deel onder het oppervlak van de broek zit, gemeten naar de as
    for p in punten["LV01_K_onderhemd"]:
        if p.z < 1.095:
            v = Vector((p.x, p.y - AS_Y, 0))
            raak = bomen["LV01_broek"].ray_cast(Vector((0, AS_Y, p.z)) + v.normalized() * 0.5, -v.normalized())
            if raak[0] is not None:
                speling.append(0.5 - raak[3] - v.length)
    uit["LV01_K_onderhemd"]["in_de_broek"] = {
        "laagste_z": round(min(p.z for p in punten["LV01_K_onderhemd"]), 3), "kleinste_mm_onder_de_stof": round(min(speling) * 1000, 2)}
    hemd_schil = bpy.data.objects["LV01_K_onderhemd"]["schil"]  # de biezen zitten met opzet in de stof
    vl = [set(p.vertices) for p in hemd.polygons]
    zelf = [(a, b) for a, b in bomen["LV01_K_onderhemd"].overlap(bomen["LV01_K_onderhemd"]) if a < b < hemd_schil and not vl[a] & vl[b]]
    uit["LV01_K_onderhemd"]["zelfkruisingen"] = len(zelf)
    for a, b in zelf[:: max(len(zelf) // 6, 1)][:6]:
        uit["LV01_K_onderhemd"].setdefault("zelf_bij", []).append([round(c, 3) for c in hemd.polygons[a].center])
    uit["totaal"] = sum(v.get("driehoeken", 0) for v in uit.values())
    return uit


if __name__ == "__main__":
    basis, doel = sys.argv[1:3]
    bpy.ops.wm.open_mainfile(filepath=basis)
    collectie = bouw(os.environ.get("LV01_CACHE"))
    for naam, w in meet(collectie).items():
        print("METING", naam, json.dumps(w))
    bpy.ops.wm.save_as_mainfile(filepath=doel)
