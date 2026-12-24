"""Grijs silhouetmodel van v6: alleen de omtrek, geen klinknagels, geen afwerking. Bron: briefs/v6_silhouet.md.

  python3 tools/bl.py --log logs/90.log --extra tools/blockout_beelden.py -- --parts 06,10,90 --views none
  python3 tools/bl.py --log logs/90_pose.log --extra tools/pose_check.py -- --parts 10,90 --views none

Alle maten staan in MATEN. Bouwruimte zoals in parts.json: X langs de arm, -Y voor (buigkant), -Z buiten, meters.
De objecten komen in de collecties van de echte delen (20_bovenarm, 30_onderarm, 40_hand, 50_kabels), want
pose_check.py en pols_ruimte.py kijken alleen naar collecties 10 tot 79. Draai dit deel dus nooit samen met 20 tot 70.
Maten van kootjes, duim en elleboog komen uit parts.json en kaders.json.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import armkit  # noqa: E402

MATEN = {
    # ---- bovenarm ----
    "kast": {
        "raam_x": (0.088, 0.104), "raam_y": (-0.0310, 0.0400), "raam_z": (-0.0310, 0.0315), "raam_dik": 0.0045,
        "top_x": -0.010, "plaat_z": (-0.0425, -0.0380), "plaat_eind_z": (-0.0355, -0.0310), "plaat_x": (0.024, 0.096), "plaat_y": (-0.030, 0.030),
        "balk_breed": 0.014, "balk_dik": 0.0040, "top_y": 0.0405, "knik_x": 0.042,
        "binnen_z": 0.019, "binnen_x": 0.048, "dwars_x": 0.018, "top_smal": 0.009},
    "lamp": {"x": 0.062, "y": -0.004, "lens_r": 0.010, "rand_r": 0.015, "rand_hoog": 0.004, "verzonken": 0.003},
    "kogelpan": {"x": (0.032, 0.050), "r_uit": 0.022, "bol_r": 0.0345},
    "binnenplaat": {"x": (0.050, 0.060), "midden": (0.006, 0.002), "r": 0.030},
    "buizen_boven": {        # naam: (y, z, [(x, r), ...])
        "A": (-0.006, -0.009, [(0.055, 0.0110), (0.236, 0.0110)]),
        "B": (0.019, -0.007, [(0.055, 0.0105), (0.236, 0.0105)]),
        "C": (0.006, 0.0165, [(0.055, 0.0095), (0.152, 0.0095), (0.152, 0.0065), (0.236, 0.0065)])},
    "stang_boven": {"yz": (-0.018, 0.0095), "x": (0.060, 0.205), "r": 0.0030},
    "band_1": {"x": (0.202, 0.222), "dik": 0.004, "ruimte": 0.003, "oor": 0.007},
    # ---- elleboog, ongewijzigd uit parts.json v5 ----
    "vork": {"brug_x": (0.226, 0.240), "brug_y": (-0.0175, 0.030), "brug_z": (-0.0315, 0.0315),
             "plaat_z": (0.0235, 0.0315), "plaat_y": (-0.016, 0.022), "r": 0.022},
    "pen": {"z": (-0.046, 0.040), "r": 0.0065}, "naafschijf": {"z": (-0.044, -0.0315), "r": 0.026},
    "penmoer": {"z": (0.0315, 0.040), "r": 0.011},
    "tong": {"r": 0.0205, "z": (-0.0215, 0.0215), "boring_r": 0.0068},
    "tonghals": {"x": (0.2865, 0.312), "y": (-0.016, 0.016), "z": (-0.0196, 0.0196)},
    # ---- onderarm ----
    "buizen_onder": {        # naam: [(x, y, z, r), ...]; na band 3 lopen 2 en 3 als dunne stang door in polsring A
        "1": [(0.310, 0.0, 0.0, 0.0095), (0.452, -0.004, 0.0, 0.0095), (0.516, -0.0065, 0.0, 0.0095)],
        "2": [(0.333, 0.0290, -0.0100, 0.0080), (0.478, 0.0190, -0.0085, 0.0080), (0.478, 0.0190, -0.0085, 0.0050),
              (0.516, 0.0115, -0.0050, 0.0050)],
        "3": [(0.333, 0.0060, 0.0270, 0.0060), (0.478, 0.0060, 0.0190, 0.0060), (0.478, 0.0060, 0.0190, 0.0045),
              (0.516, 0.0070, 0.0110, 0.0045)]},
    "stang_onder": {"punten": [(0.333, -0.0170, -0.0060), (0.390, -0.0240, -0.0090), (0.452, -0.0190, -0.0060)], "r": 0.0030},
    "band_2": {"x": (0.333, 0.365), "dik": 0.004, "ruimte": 0.003, "oor": 0.006,
               "steun": [(0.032, -0.021, 0.011), (0.032, 0.022, 0.011), (-0.0095, -0.022, 0.009), (-0.0095, 0.023, 0.009)]},
    "band_3": {"x": (0.452, 0.478), "dik": 0.004, "ruimte": 0.003, "oor": 0.005},
    "polsring_A": {"x": (0.512, 0.532), "r": (0.018, 0.022), "plaat": 0.004},
    "polskom": {"x": (0.532, 0.5465), "r_uit": 0.0155, "bol_r": 0.0125},
    # ---- hand (handsegment: x vanaf het polsgewricht, -y rug, +z duim) ----
    "kogel": 0.012, "polssteel": {"x": (0.008, 0.026), "r": 0.006},
    "polsring_B": {"x": (0.012, 0.032), "yz": (-0.004, -0.002), "r": (0.018, 0.022), "plaat": 0.004},
    "eerste_lid": {"start_x": 0.033, "schijf_r": 0.0065, "schijf_dik": 0.0128, "schacht_r": 0.0044,
                   "start_yz": {"index": (-0.005, 0.0125), "middle": (-0.0115, 0.0005), "ring": (-0.006, -0.0135)}},
    "vinger": {"schacht_r": 0.0044, "lip_r": 0.0064, "lip_z": 0.0032, "wang_r": 0.0068, "wang_z": (0.0038, 0.0064), "top_r": 0.0050,
               "kraag_r": 0.0050, "eind": 0.0080},
    "duim": {"schacht_r": 0.0046, "lip_r": 0.0072, "lip_z": 0.0036, "wang_r": 0.0078, "wang_z": (0.0042, 0.0072), "top_r": 0.0054,
             "kraag_r": 0.0058, "eind": 0.0090, "steun_breed": 0.010, "steun_dik": 0.005},
    "pinkstomp": {"bol": (0.024, -0.0110, -0.0390), "bol_r": 0.0105, "stang_tot": (0.044, -0.0110, -0.0430), "stang_r": 0.0040},
    # ---- kabels ----
    "hoepel_A": {"r": 0.0035, "bot": "upperarm_r", "punten": [(-0.004, 0.022, -0.043), (-0.014, 0.034, -0.047), (-0.004, 0.054, -0.046), (0.038, 0.071, -0.043),
                 (0.084, 0.072, -0.043), (0.116, 0.060, -0.037), (0.140, 0.045, -0.030), (0.170, 0.037, -0.026), (0.207, 0.034, -0.020)]},
    "slang_C": {"r": 0.0045, "bot": "upperarm_r,lowerarm_r", "punten": [(0.233, 0.018, 0.030), (0.243, 0.028, 0.052), (0.285, 0.044, 0.070), (0.335, 0.054, 0.077),
                (0.385, 0.056, 0.072), (0.434, 0.048, 0.055), (0.462, 0.034, 0.034), (0.464, 0.024, 0.016)]},
    "kabel_F": {"r": 0.0035, "bot": "lowerarm_r", "punten": [(0.362, 0.034, -0.014), (0.385, 0.048, -0.022), (0.425, 0.080, -0.027), (0.465, 0.094, -0.024),
                (0.498, 0.086, -0.018), (0.514, 0.056, -0.010), (0.506, 0.016, -0.006)]},
}
SEG = 32


def kleur(naam, k):
    m = bpy.data.materials.get(naam) or bpy.data.materials.new(naam)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*k, 1), 0.7
    m.diffuse_color = (*k, 1)
    return m


def buis(kit, naam, pr, col, mat, vol=True):
    """pr = [(punt, r), ...]: een rechte of geknikte buis waarvan de straal mag veranderen; doorsnee loodrecht op X-achtige as."""
    bm = bmesh.new()
    ringen = []
    as_ = (Vector(pr[-1][0]) - Vector(pr[0][0])).normalized()
    q = as_.to_track_quat("X", "Z").to_matrix()
    for p, r in pr:
        ringen.append([bm.verts.new(Vector(p) + q @ Vector((0, math.cos(t) * r, math.sin(t) * r)))
                       for t in (math.tau * i / SEG for i in range(SEG))])
    for a, b in zip(ringen, ringen[1:]):
        for i in range(SEG):
            j = (i + 1) % SEG
            bm.faces.new((a[i], b[i], b[j], a[j]))
    if vol:
        bm.faces.new(ringen[0])
        bm.faces.new(reversed(ringen[-1]))
    return kit._finish(naam, bm, col, mat)


def balk(kit, naam, p0, p1, dwars, b, d, col, mat):
    """Platte balk van p0 naar p1; dwars = richting van de breedte b, d = dikte loodrecht op beide."""
    p0, p1 = Vector(p0), Vector(p1)
    x = (p1 - p0).normalized()
    n = x.cross(Vector(dwars)).normalized()
    w = n.cross(x).normalized()
    v = [p + w * (sw * b / 2) + n * (sn * d / 2) for p in (p0, p1) for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
    return kit.mesh(naam, v, f, col, mat)


def omhulling(cirkels, extra):
    """Bolle omhulling (y, z) van cirkels (y, z, r), alle stralen plus extra."""
    p = sorted({(round(y + (r + extra) * math.cos(t), 6), round(z + (r + extra) * math.sin(t), 6))
                for y, z, r in cirkels for t in (math.tau * i / 48 for i in range(48))})

    def half(rij):
        u = []
        for q in rij:
            while len(u) > 1 and (u[-1][0] - u[-2][0]) * (q[1] - u[-2][1]) - (u[-1][1] - u[-2][1]) * (q[0] - u[-2][0]) <= 0:
                u.pop()
            u.append(q)
        return u[:-1]
    return half(p) + half(p[::-1])


def strip(kit, naam, x, cirkels, ruimte, dik, col, mat):
    """Band die de omtrek van de bundel volgt: overal `ruimte` vrij, `dik` dik. Gelijkmatig herbemonsterd, zodat binnen en buiten passen."""
    def ring(extra):
        h = omhulling(cirkels, extra)
        m = Vector((sum(q[0] for q in h) / len(h), sum(q[1] for q in h) / len(h)))
        return h, m
    hb, mb = ring(ruimte + dik)
    hi, _ = ring(ruimte)

    def straal(h, m, t):
        d = Vector((math.cos(t), math.sin(t)))
        for a, b in zip(h, h[1:] + h[:1]):
            a, b = Vector(a) - m, Vector(b) - m
            e = b - a
            det = d.x * -e.y + e.x * d.y
            if abs(det) < 1e-12:
                continue
            s, u = (a.x * -e.y + e.x * a.y) / det, (d.x * a.y - d.y * a.x) / det
            if s > 0 and -1e-6 <= u <= 1 + 1e-6:
                return m + d * s
        raise RuntimeError(naam)
    n = 96
    buiten = [straal(hb, mb, math.tau * i / n) for i in range(n)]
    binnen = [straal(hi, mb, math.tau * i / n) for i in range(n)]
    v = [(xx, q.x, q.y) for xx in x for rij in (buiten, binnen) for q in rij]
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [(i, j, j + 2 * n, i + 2 * n), (j + n, i + n, i + 3 * n, j + 3 * n), (j, i, i + n, j + n),
              (i + 2 * n, j + 2 * n, j + 3 * n, i + 3 * n)]
    ob = kit.mesh(naam, v, f, col, mat, smooth=True)
    ob.data.set_sharp_from_angle(angle=math.radians(35))
    return ob, buiten


def oren(kit, naam, x, rand, lengte, col, mat, kanten=("achter", "buiten")):
    uit = []
    for k in kanten:
        q = max(rand, key=lambda p: p.x) if k == "achter" else min(rand, key=lambda p: p.y)
        n = Vector((0, 1, 0)) if k == "achter" else Vector((0, 0, -1))
        dw = Vector((0, 0, 1)) if k == "achter" else Vector((0, 1, 0))
        voet = Vector((0, 0.5 * (q.x if k == "achter" else sum(p.x for p in rand) / len(rand)) * 2, 0))
        voet.z = q.y if k == "buiten" else sum(p.y for p in rand) / len(rand)
        for s in (-1, 1):
            m = voet + dw * (0.0035 * s) + Vector(((x[0] + x[1]) / 2, 0, 0))
            uit.append(balk(kit, f"{naam}_oor_{k}_{s}", m - n * 0.002, m + n * lengte, (1, 0, 0), (x[1] - x[0]) * 0.8, 0.0045, col, mat))
    return uit


def schijf_z(kit, naam, r, z0, z1, col, mat, plek=(0, 0, 0), seg=SEG):
    ob = kit.cyl(naam, r, z1 - z0, col, mat, seg, axis="Z")
    ob.data.transform(Matrix.Translation(Vector(plek) + Vector((0, 0, z0))))
    return ob


def doos(kit, naam, x, y, z, col, mat):
    ob = kit.box(naam, (x[1] - x[0], y[1] - y[0], z[1] - z[0]), col, mat)
    ob.data.transform(Matrix.Translation(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2)))
    return ob


def bol(kit, naam, r, plek, col, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=plek)
    return kit._finish(naam, bm, col, mat)


def komring(kit, naam, x, r_uit, bol_r, midden, col, mat):
    """Ring om X met een bolvormig binnenvlak rond (midden, 0, 0)."""
    def ri(xx):
        return math.sqrt(max(bol_r ** 2 - (xx - midden) ** 2, 1e-8))
    xs = [x[0] + (x[1] - x[0]) * i / 10 for i in range(11)]
    binnen = [(xx, max(ri(xx), 0.003)) for xx in xs]
    return kit.lathe(naam, [(x[0], r_uit), (x[1], r_uit)] + binnen[::-1], col, mat, SEG, closed=True)


def y_op(punten, x):
    """Plaats (y, z) en straal van een buis op x."""
    for a, b in zip(punten, punten[1:]):
        if a[0] <= x <= b[0] and b[0] > a[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
    raise ValueError(x)


def bovenarm(kit, col, g, licht, lamp):
    M, o = MATEN, []
    k = M["kast"]
    (x0, x1), (y0, y1), (z0, z1), d = k["raam_x"], k["raam_y"], k["raam_z"], k["raam_dik"]
    o.append(doos(kit, "raam_buiten", (x0, x1), (y0, y1), (z0, z0 + d), col, g))
    o.append(doos(kit, "raam_binnen", (x0, x1), (y0, y1), (z1 - d, z1), col, g))
    o.append(doos(kit, "raam_voor", (x0, x1), (y0 - 0.0006, y0 + d), (z0 + 0.0006, z1 - 0.0006), col, g))
    o.append(doos(kit, "raam_achter", (x0, x1), (y1 - d, y1 + 0.0006), (z0 + 0.0006, z1 - 0.0006), col, g))
    zp, zb = sum(k["plaat_z"]) / 2, k["plaat_z"][1]
    ze = sum(k["plaat_eind_z"]) / 2          # de plaat helt: aan de kant van het gewricht moet ze over de kogel, onderaan tegen het raam
    o.append(balk(kit, "lampplaat", (k["plaat_x"][0], 0, zp), (k["plaat_x"][1], 0, ze), (0, 1, 0), k["plaat_y"][1] - k["plaat_y"][0], k["raam_dik"], col, g))
    b, t, ty, xt, xk = k["balk_breed"], k["balk_dik"], k["top_y"], k["top_x"], k["knik_x"]
    for s, naam, yr in ((-1, "voor", y0), (1, "achter", y1)):
        ym = s * (ty - t / 2)
        zz = zb + b / 2 - 0.002
        o.append(balk(kit, f"balk_{naam}_onder", (x0 + 0.004, yr - s * t / 2, zz + 0.006), (xk, ym, zz), (0, 0, 1), b, t, col, g))
        # de balk loopt aan de bovenkant smal uit: bij 60 graden zwaaien en 60 draaien komt het tandwiel van de romp er langs
        o.append(balk(kit, f"balk_{naam}_boven", (xk - 0.002, ym, zz), (k["dwars_x"], ym, zz), (0, 0, 1), b, t, col, g))
        o.append(balk(kit, f"balk_{naam}_top", (k["dwars_x"] + 0.004, ym - s * 0.0005, zp + k["top_smal"] / 2 - 0.001), (xt, ym - s * 0.0005, zp + k["top_smal"] / 2 - 0.001),
                      (0, 0, 1), k["top_smal"], t, col, g))
        o.append(balk(kit, f"balk_{naam}_schuin", (x0 + 0.004, yr - s * t / 2, z1 - 0.007), (k["binnen_x"], ym, k["binnen_z"]), (0, 0, 1), b * 0.8, t, col, g))
        o.append(balk(kit, f"balk_{naam}_dwars", (k["binnen_x"] + 0.003, ym - s * 0.0008, k["binnen_z"] + 0.004), (k["dwars_x"] + 0.006, ym - s * 0.0008, zb + 0.008), (1, 0, 0), b * 0.8, t, col, g))
        o.append(balk(kit, f"buitenrand_{naam}", (k["plaat_x"][0] + 0.004, s * 0.029, zp + 0.0005), (xt - 0.001, s * 0.033, zp + 0.0005), (0, 1, 0), b, t, col, g))
    o.append(balk(kit, "topbalk", (xt + b / 2, -ty + 0.001, zp + 0.0010), (xt + b / 2, ty - 0.001, zp + 0.0010), (1, 0, 0), b, t, col, g))
    o.append(balk(kit, "middenbalk", (0.030, 0.006, zp + 0.0020), (xt + 0.004, -0.004, zp + 0.0020), (0, 1, 0), 0.011, t, col, g))
    o.append(bol(kit, "kabelhouder", 0.0070, (xt + 0.006, 0.022, zp - 0.003), col, g))
    la = M["lamp"]
    f = (la["x"] - k["plaat_x"][0]) / (k["plaat_x"][1] - k["plaat_x"][0])
    zl = k["plaat_z"][0] + (k["plaat_eind_z"][0] - k["plaat_z"][0]) * f          # buitenvlak van de plaat onder de lamp
    helling = math.atan2(k["plaat_eind_z"][0] - k["plaat_z"][0], k["plaat_x"][1] - k["plaat_x"][0])
    L = Matrix.Translation((la["x"], la["y"], zl)) @ Matrix.Rotation(-helling, 4, "Y")          # +Z is naar binnen
    rand = kit.ring("lamprand", -0.003, la["rand_hoog"], la["lens_r"], la["rand_r"], col, g)
    rand.data.transform(L @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    o.append(rand)
    lens = bol(kit, "lamplens", 1.0, (0, 0, 0), col, lamp)
    lens.data.transform(L @ Matrix.Translation((0, 0, la["verzonken"] - la["rand_hoog"] + 0.004)) @ Matrix.Diagonal((la["lens_r"], la["lens_r"], 0.005, 1)))
    o.append(lens)
    p = M["kogelpan"]
    o.append(komring(kit, "kogelpan", p["x"], p["r_uit"], p["bol_r"], 0.0, col, g))
    p = M["binnenplaat"]
    o.append(kit.cyl("binnenplaat", p["r"], p["x"][1] - p["x"][0], col, g, SEG))
    o[-1].data.transform(Matrix.Translation((p["x"][0], *p["midden"])))
    for s in (-1, 1):          # de binnenplaat hangt met een strook aan het raam
        o.append(balk(kit, f"plaatsteun_{s}", (0.055, p["midden"][0] + s * 0.026, 0.004), (x0 + 0.004, y0 + d / 2 if s < 0 else y1 - d / 2, 0.004), (0, 0, 1), 0.014, 0.004, col, g))
    for n, (y, z, pr) in M["buizen_boven"].items():
        o.append(buis(kit, f"buis_{n}", [((x, y, z), r) for x, r in pr], col, licht))
    s = M["stang_boven"]
    o.append(buis(kit, "stang_boven", [((x, *s["yz"]), s["r"]) for x in s["x"]], col, licht))
    b1 = M["band_1"]
    cirkels = [(y, z, pr[-1][1]) for y, z, pr in M["buizen_boven"].values()] + [(*s["yz"], s["r"])]
    ob, rand = strip(kit, "band_1", b1["x"], cirkels, b1["ruimte"], b1["dik"], col, g)
    o += [ob] + oren(kit, "band_1", b1["x"], rand, b1["oor"], col, g)
    meld("band 1", rand)
    v, ex = M["vork"], armkit.oorsprong("lowerarm_r").x
    o.append(doos(kit, "brugblok", v["brug_x"], v["brug_y"], v["brug_z"], col, g))
    for s in (-1, 1):
        z = sorted((s * v["plaat_z"][0], s * v["plaat_z"][1]))
        pts = [(v["brug_x"][1] - 0.001, v["plaat_y"][0]), (ex + 0.015, v["plaat_y"][0])]
        pts += [(ex + v["r"] * math.cos(math.radians(a)), v["r"] * math.sin(math.radians(a))) for a in range(-46, 91, 8)]
        pts += [(v["brug_x"][1] - 0.001, v["plaat_y"][1])]
        n = len(pts)
        o.append(kit.mesh(f"vorkplaat_{s}", [(x, y, zz) for zz in z for x, y in pts],
                          [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], col, g))
    for n in ("pen", "naafschijf", "penmoer"):
        q = M[n]
        o.append(schijf_z(kit, n, q["r"], *q["z"], col, licht if n == "pen" else g, (ex, 0, 0), 6 if n == "penmoer" else 48))
    armkit.tag(o, "upperarm_r")
    return o


def meld(naam, rand):
    ys, zs = [p.x for p in rand], [p.y for p in rand]
    print(f"[part] {naam}: y {min(ys)*1000:.1f} tot {max(ys)*1000:.1f}, z {min(zs)*1000:.1f} tot {max(zs)*1000:.1f} mm "
          f"(breed {1000*(max(ys)-min(ys)):.0f} bij {1000*(max(zs)-min(zs)):.0f})")


def onderarm(kit, col, g, licht, donker):
    M, o = MATEN, []
    ex, px = armkit.oorsprong("lowerarm_r").x, armkit.oorsprong("hand_r").x
    t = M["tong"]
    tong = kit.lathe("tong", [(t["z"][0], t["boring_r"]), (t["z"][0], t["r"]), (t["z"][1], t["r"]), (t["z"][1], t["boring_r"])], col, g, 48, closed=True)
    tong.data.transform(Matrix.Translation((ex, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Y"))
    o.append(tong)
    h = M["tonghals"]
    o.append(doos(kit, "tonghals", h["x"], h["y"], h["z"], col, g))
    for n, pts in M["buizen_onder"].items():
        o.append(buis(kit, f"onderbuis_{n}", [((x, y, z), r) for x, y, z, r in pts], col, licht))
    s = M["stang_onder"]
    o.append(kit.pipe("kromme_stang", s["punten"], s["r"], col, licht))
    for n in ("band_2", "band_3"):
        b = M[n]
        xm = sum(b["x"]) / 2
        cirkels = [y_op(p, x) for p in M["buizen_onder"].values() for x in (b["x"][0], b["x"][1] - 1e-6)] + list(b.get("steun", []))
        ob, rand = strip(kit, n, b["x"], cirkels, b["ruimte"], b["dik"], col, g)
        o += [ob] + oren(kit, n, b["x"], rand, b["oor"], col, g, ("achter", "buiten") if n == "band_2" else ("buiten",))
        meld(n.replace("_", " "), rand)
        # twee schotten houden de buizen in de band: een plaat die net binnen de strip valt
        o.append(kit.mesh(n + "_schot", [(x, *q) for x in (xm - 0.002, xm + 0.002) for q in ((p.x * 0.97, p.y * 0.97) for p in rand)],
                          schot(len(rand)), col, donker))
    a = M["polsring_A"]
    o.append(kit.ring("polsring_A", *a["x"], *a["r"], col, g))
    o.append(kit.cyl("polsring_A_plaat", a["r"][0] + 0.001, a["plaat"], col, donker, SEG))
    o[-1].data.transform(Matrix.Translation((a["x"][0] + 0.002, 0, 0)))
    k = M["polskom"]
    o.append(komring(kit, "polskom", k["x"], k["r_uit"], k["bol_r"], px, col, donker))
    o.append(kit.cyl("polskom_steel", 0.011, k["x"][0] + 0.002 - a["x"][0] - 0.004, col, donker, SEG))
    o[-1].data.transform(Matrix.Translation((a["x"][0] + 0.004, 0, 0)))
    armkit.tag(o, "lowerarm_r")
    return o


def schot(n):
    return [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]


def scharnier(kit, naam, v, bot_vorig, bot, col, mat, licht):
    """De twee wangen en de pen om het gewricht van `bot`, gebouwd in zijn segmentruimte, gehangen aan het vorige bot."""
    o = [schijf_z(kit, f"{naam}_wang_{s}", v["wang_r"], *sorted((s * v["wang_z"][0], s * v["wang_z"][1])), col, mat, seg=24) for s in (-1, 1)]
    o.append(schijf_z(kit, f"{naam}_pen", 0.0022, -v["wang_z"][1], v["wang_z"][1], col, licht, seg=12))
    armkit.put(o, bot)
    return armkit.tag(o, bot_vorig)


def hand(kit, col, g, licht, donker):
    M, o = MATEN, []
    H = armkit.seg("hand_r")
    Hi = H.inverted()
    hs = [bol(kit, "polskogel", M["kogel"], (0, 0, 0), col, donker)]
    p = M["polssteel"]
    hs.append(buis(kit, "polssteel", [((p["x"][0], 0, 0), p["r"]), ((p["x"][1], 0, 0), p["r"])], col, donker))
    b = M["polsring_B"]
    ring = kit.ring("polsring_B", *b["x"], *b["r"], col, g)
    ring.data.transform(Matrix.Translation((0, *b["yz"])))
    plaat = kit.cyl("polsring_B_plaat", b["r"][0] + 0.001, b["plaat"], col, donker, SEG)
    plaat.data.transform(Matrix.Translation((b["x"][1] - 0.008, *b["yz"])))
    hs += [ring, plaat]
    e, v, d = M["eerste_lid"], M["vinger"], M["duim"]
    for f, yz in e["start_yz"].items():
        s = Vector((e["start_x"], *yz))
        T = Hi @ armkit.seg(f + "_01_r")
        doel, z = T.translation, T.to_3x3().col[2]
        r = (doel - s).normalized()
        q = Matrix((z.cross(r).cross(z).normalized(), z.cross(r).normalized(), z)).transposed().to_4x4()
        sch = schijf_z(kit, f"knokkel_{f}", e["schijf_r"], -e["schijf_dik"] / 2, e["schijf_dik"] / 2, col, g, seg=24)
        sch.data.transform(Matrix.Translation(s) @ q)
        eind = doel - r * v["eind"]
        hs += [sch, buis(kit, f"eerste_lid_{f}", [(s, e["schacht_r"]), (eind, e["schacht_r"])], col, licht),
               buis(kit, f"eerste_lid_kraag_{f}", [(eind - r * 0.002, v["kraag_r"]), (eind + r * 0.0010, v["kraag_r"])], col, g),
               buis(kit, f"eerste_lid_voet_{f}", [(Vector((b["x"][1] - 0.007, *yz)), 0.0050), (s, 0.0050)], col, g)]
        o += scharnier(kit, f + "_01", v, "hand_r", f + "_01_r", col, g, licht)
    p = M["pinkstomp"]
    bl, rand = Vector(p["bol"]), Vector((b["x"][1] - 0.010, b["yz"][0], b["yz"][1] - b["r"][1] + 0.002))
    hs += [bol(kit, "pinkstomp_knokkel", p["bol_r"], bl, col, g), buis(kit, "pinkstomp_stang", [(bl, p["stang_r"]), (p["stang_tot"], p["stang_r"] * 0.8)], col, licht),
           buis(kit, "pinkstomp_steun", [(rand, 0.0050), (bl, 0.0050)], col, g)]
    # duimsteun: strip van ring B naar het eerste duimgewricht
    T = Hi @ armkit.seg("thumb_01_r")
    doel, z = T.translation, T.to_3x3().col[2].normalized()
    ybz = Vector(b["yz"])
    uit = (Vector((doel.y, doel.z)) - ybz).normalized()
    voet = Vector((b["x"][1] - 0.008, *(ybz + uit * (b["r"][1] - 0.002))))
    r = (doel - voet).normalized()
    hs.append(balk(kit, "duimsteun", voet, doel - r * (d["lip_r"] + 0.0012), z, d["steun_breed"], d["steun_dik"], col, g))
    armkit.put(hs, "hand_r")
    o += hs
    o += scharnier(kit, "thumb_01", d, "hand_r", "thumb_01_r", col, g, licht)
    for f in ("thumb", "index", "middle", "ring"):
        w = d if f == "thumb" else v
        for i in (1, 2, 3):
            bot, n = f"{f}_0{i}_r", f"{f}_0{i}"
            L = armkit.lengte(bot)
            lip = kit.lathe(n + "_lip", [(-w["lip_z"], 0.0025), (-w["lip_z"], w["lip_r"]), (w["lip_z"], w["lip_r"]), (w["lip_z"], 0.0025)], col, g, 24, closed=True)
            lip.data.transform(Matrix.Rotation(-math.pi / 2, 4, "Y"))
            s = [lip]
            hals = w["lip_z"]
            if i < 3:
                e_ = L - w["eind"]
                s.append(buis(kit, n + "_schacht", [((0.0045, 0, 0), hals), ((w["lip_r"] + 0.0011, 0, 0), hals), ((w["lip_r"] + 0.0011, 0, 0), w["schacht_r"]),
                                                    ((e_, 0, 0), w["schacht_r"])], col, licht))
                s.append(buis(kit, n + "_kraag", [((e_ - 0.002, 0, 0), w["kraag_r"]), ((e_ + 0.001, 0, 0), w["kraag_r"])], col, g))
                o += scharnier(kit, f"{f}_0{i + 1}", w, bot, f"{f}_0{i + 1}_r", col, g, licht)
            else:
                m = L - w["top_r"]
                kap = [((m + w["top_r"] * math.sin(a), 0, 0), max(w["top_r"] * math.cos(a), 1e-4)) for a in (math.radians(x) for x in range(0, 91, 10))]
                s.append(buis(kit, n + "_top", [((0.0045, 0, 0), hals), ((w["lip_r"] + 0.0011, 0, 0), hals), ((w["lip_r"] + 0.0011, 0, 0), w["schacht_r"]),
                                                ((L - 0.012, 0, 0), w["schacht_r"]), ((L - 0.012, 0, 0), w["top_r"])] + kap, col, licht))
            armkit.put(s, bot)
            o += s
    return o


def kabels(kit, col, m):
    o = []
    for n in ("hoepel_A", "slang_C", "kabel_F"):
        k = MATEN[n]
        ob = kit.pipe(n, k["punten"], k["r"], col, m, seg=12)
        pts = [Vector(p) for p in k["punten"]]
        ring = 8                                                      # kit.pipe maakt van seg=12 een achthoek
        lang = sum(f.area for f in ob.data.polygons if len(f.vertices) == 4) / (2 * k["r"] * math.sin(math.pi / ring) * ring)
        print(f"[part] {n}: lengte {lang * 1000:.0f} mm, verste punt van de armas "
              f"{max(math.hypot(p.y, p.z) for p in pts) * 1000:.0f} mm")
        (armkit.flex if "," in k["bot"] else armkit.tag)(ob, k["bot"])
        o.append(ob)
    return o


def build(ctx):
    kit = ctx.kit
    g, licht, donker = kleur("blok_grijs", (0.32, 0.32, 0.32)), kleur("blok_licht", (0.45, 0.45, 0.45)), kleur("blok_donker", (0.10, 0.10, 0.10))
    kab, lamp = kleur("blok_kabel", (0.16, 0.16, 0.16)), kleur("blok_lamp", (0.85, 0.85, 0.85))
    alle = (bovenarm(kit, ctx.col("20_bovenarm"), g, licht, lamp) + onderarm(kit, ctx.col("30_onderarm"), g, licht, donker)
            + hand(kit, ctx.col("40_hand"), g, licht, donker) + kabels(kit, ctx.col("50_kabels"), kab))
    kit.adopt(alle)
    for c in ("20_bovenarm", "30_onderarm", "40_hand", "50_kabels"):
        kit.report(c)
