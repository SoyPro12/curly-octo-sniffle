"""v7: wat aan de onderarm vastzit (bot lowerarm_r): tong en juk in de vork, band 2 (de grootste van de arm), drie dikke
buizen die naar de pols toelopen, koperen leidingen ernaast, een herstelklem, polsring A en de kom van de pols.

Grenzen: binnen 55 mm van de elleboog blijft alles tussen Z -21,5 en +21,5; de voorkant (-Y) steekt nergens verder uit dan
0,52 keer de afstand tot de elleboog; polsring A eindigt op X 0,5280 zodat de hand 55 graden kan kantelen.
"""
import math

import smeed as s
from mathutils import Vector

BOT = "lowerarm_r"
X = Vector((1, 0, 0))
EL, POLS = 0.2777, 0.5502
# (y, z) bij band 2 en bij de polsring, straal
B1 = ((-0.0040, -0.0145), (-0.0030, -0.0085), 0.0118)
B2 = ((0.0205, -0.0010), (0.0110, 0.0030), 0.0106)
B3 = ((-0.0010, 0.0165), (-0.0065, 0.0125), 0.0098)
X0, X1 = 0.3230, 0.5120


def as_op(b, x):
    t = (x - X0) / (X1 - X0)
    return Vector((x, b[0][0] + (b[1][0] - b[0][0]) * t, b[0][1] + (b[1][1] - b[0][1]) * t))


def build(ctx):
    kit = ctx.kit
    b = s.Bak(ctx, "30_")

    # ---------- tong en juk ----------
    b.bij("tong", BOT, s.draai("t", [(-0.0213, 0.0068), (-0.0213, 0.0150), (-0.0195, 0.0205), (-0.0085, 0.0208), (-0.0080, 0.0190), (0.0080, 0.0190), (0.0085, 0.0208), (0.0195, 0.0205), (0.0213, 0.0150), (0.0213, 0.0068)], (EL, 0, 0), (0, 0, 1), "roest_staal", 56, True, 0.0002))
    hals = [(EL + 0.0120, -0.0130), (EL + 0.0230, -0.0150), (0.3130, -0.0165), (0.3130, 0.0230), (EL + 0.0230, 0.0190), (EL + 0.0120, 0.0150)]
    for z0, z1, mat in ((-0.0205, -0.0090, "roest_staal"), (0.0090, 0.0205, "roest_staal")):
        b.bij("hals", BOT, s.plaat("h", hals, [s.rondje(0.3045, 0.0120, 0.0034)], (0, 0, z0), X, (0, 1, 0), z1 - z0, mat, 0.0016, 0.0004))
    b.bij("hals_kern", BOT, s.plaat("hk", [(EL + 0.0165, -0.0085), (0.3130, -0.0120), (0.3130, 0.0170), (EL + 0.0165, 0.0110)], [], (0, 0, -0.0100), X, (0, 1, 0), 0.0200, "vet_staal", 0.0008))
    for z, e in ((-0.0205, -1), (0.0205, 1)):
        b.bij("hals_bouten", BOT, s.bout("hb", (0.3040, -0.0060, z), (0, 0, e), 0.0034, "roest_zwaar", "bol", False, 0.0009))
    # elleboogkap: een gesmede strip achter de pen langs, op twee schijfsegmenten; hij draait bij het buigen van de bovenarm weg
    def om_pen(h, r):
        return (EL + math.cos(math.radians(h)) * r, math.sin(math.radians(h)) * r)
    kap = [om_pen(h, 0.0308) for h in (14, 34, 55, 76, 97, 116)]
    b.bij("elleboogkap", BOT, s.lat("ek", [(*q, 0.0) for q in kap], [((q[0] - EL), q[1], 0) for q in kap], lambda t: 0.036 + 0.004 * math.sin(math.pi * t), 0.0062, "roest_staal", 5, 0.0006))
    for z0 in (-0.0165, 0.0115):
        b.bij("elleboogkap_wang", BOT, s.plaat("ew", [om_pen(h, 0.0318) for h in range(14, 117, 6)] + [om_pen(h, 0.0170) for h in range(114, 10, -12)], [], (0, 0, z0), X, (0, 1, 0), 0.0050, "roest_zwaar", 0.0008))
    for h, z, r in ((30, -0.0110, 0.0042), (30, 0.0110, 0.0036), (66, 0.0, 0.0056), (104, -0.0110, 0.0038), (104, 0.0110, 0.0044)):
        q = om_pen(h, 0.0368)
        b.bij("elleboogkap_bouten", BOT, s.bout("eb", (*q, z), (q[0] - EL, q[1], 0), r, "staal_grijs" if h == 66 else "roest_zwaar", "zes" if r > 0.004 else "bol"))
    # voetplaat waar de drie buizen op staan
    drie = [(*b_[0], b_[2]) for b_ in (B1, B2, B3)]
    vp = s.omtrek(drie, 0.0004, 60)
    b.bij("voetplaat", BOT, s.plaat("vp", [(max(p.x, -0.0160), max(min(p.y, 0.0210), -0.0210)) for p in vp], [], (0.3120, 0, 0), (0, 1, 0), (0, 0, 1), 0.0100, "roest_zwaar", 0.0012, 0.0004))
    for i, (y, z) in enumerate(((0.0275, 0.0130), (0.0290, -0.0110))):
        b.bij("voet_bouten", BOT, s.bout("vb", (0.3170, y - 0.002, z * 0.9), (0, 1, 0.1 - 0.3 * i), 0.0034, "roest_zwaar"))

    # ---------- buizen ----------
    def buis(naam, bb, prof, mat, amp=0.0003):
        a, z = as_op(bb, X0 - 0.003), as_op(bb, 0.5180)
        b.bij(naam, BOT, s.buis(naam, [a, z], [(x - (X0 - 0.003), r) for x, r in prof], mat, 40, 0, amp))
    r = B1[2]
    buis("buis_1", B1, [(0.32, r), (0.3850, r), (0.3850, r + 0.0012), (0.3890, r + 0.0012), (0.3890, r), (0.4560, r), (0.4560, r + 0.0010), (0.4585, r + 0.0010), (0.4585, r - 0.0008), (0.518, r - 0.0008)], "staal_grijs")
    r = B2[2]
    buis("buis_2", B2, [(0.32, r), (0.4310, r), (0.4330, r + 0.0014), (0.4400, r + 0.0014), (0.4420, r - 0.0010), (0.4460, r - 0.0040), (0.518, r - 0.0040)], "roest_staal", 0.0004)
    r = B3[2]
    buis("buis_3", B3, [(0.32, r), (0.4050, r), (0.4050, r + 0.0022), (0.4110, r + 0.0022), (0.4110, r - 0.0016), (0.4500, r - 0.0016), (0.4505, r - 0.0034), (0.518, r - 0.0034)], "staal_grijs")

    def huls(naam, bb, x0, x1, dr, mat):
        a, z = as_op(bb, x0), as_op(bb, x1)
        L, r = (z - a).length, bb[2]
        b.bij(naam, BOT, s.draai(naam, [(0, r - 0.002), (0, r + dr), (0.0010, r + dr + 0.0012), (0.0040, r + dr + 0.0012), (0.0048, r + dr), (L * 0.5 - 0.0008, r + dr), (L * 0.5, r + dr - 0.0006), (L * 0.5 + 0.0008, r + dr),
                                         (L - 0.0048, r + dr), (L - 0.0040, r + dr + 0.0012), (L - 0.0010, r + dr + 0.0012), (L, r + dr), (L, r - 0.002)], a, z - a, mat, 40, True, 0.0004))
    huls("huls_2", B2, 0.3760, 0.4200, 0.0018, "koper_roest")
    huls("huls_3", B3, 0.3680, 0.3920, 0.0016, "messing_dof")

    # koperen leidingen naast de bundel, met hulzen en wartels
    for nm, pts, mat, r, (f0, f1) in (
            ("L1", [(0.3560, 0.0150, -0.0260), (0.3850, 0.0165, -0.0275), (0.4300, 0.0130, -0.0240), (0.4750, 0.0090, -0.0205), (0.5080, 0.0070, -0.0180)], "koper_roest", 0.0036, (0.20, 0.50)),
            ("L2", [(0.3560, 0.0235, 0.0210), (0.3850, 0.0245, 0.0235), (0.4300, 0.0205, 0.0225), (0.4750, 0.0150, 0.0195), (0.5080, 0.0100, 0.0165)], "koper_roest", 0.0034, (0.45, 0.72)),
            ("L3", [(0.3560, -0.0180, 0.0060), (0.3850, -0.0205, 0.0055), (0.4300, -0.0190, 0.0040), (0.4750, -0.0170, 0.0030), (0.5080, -0.0165, 0.0020)], "roest_zwaar", 0.0032, (0.25, 0.42))):
        L = sum((Vector(q) - Vector(p)).length for p, q in zip(pts, pts[1:]))
        a, z = L * f0, L * f1
        prof = [(0, r), (0.010, r), (0.010, r * 1.6), (0.016, r * 1.6), (0.016, r), (a - 0.004, r), (a - 0.004, r * 1.45), (a, r * 1.85), (a + 0.004, r * 1.85), (a + 0.005, r * 1.6), (z - 0.005, r * 1.6), (z - 0.004, r * 1.9), (z, r * 1.9), (z + 0.004, r * 1.35), (z + 0.004, r * 0.85), (L, r * 0.85)]
        b.bij(f"leiding_{nm}", BOT, s.buis("lg", pts, prof, mat, 22, 10, 0.0003, 0.003))

    # ---------- band 2 ----------
    leid = [(0.0165, -0.0262, 0.0040), (0.0245, 0.0215, 0.0040)]
    vorm = s.omtrek(drie + leid, 0.0068, 130)
    vorm = [Vector((max(p.x, -0.0205), p.y)) for p in vorm]
    b.bij("band_2", BOT, s.band("b2", 0.3320, 0.3620, vorm, 0.0056, "roest_staal", (-0.05, 0.05), 0.0014, 0.0046, 0.0010, 130))
    n = len(vorm)
    for i, (h, r, soort) in enumerate(((10, .0048, "zes"), (48, .0042, "bol"), (82, .0050, "zes"), (112, .0042, "bol"), (242, .0050, "zes"), (268, .0042, "bol"), (300, .0054, "zes"), (335, .0042, "bol"))):
        d = Vector((math.cos(math.radians(h)), math.sin(math.radians(h))))
        k = min(range(n), key=lambda j: -(vorm[j].normalized().dot(d)))
        t = (vorm[(k + 2) % n] - vorm[k - 2]).normalized()
        e = Vector((0, t.y, -t.x))
        e = e if e.y * d.x + e.z * d.y > 0 else -e
        p = Vector((0.3470 - 0.05 * vorm[k].x + 0.05 * vorm[k].y, vorm[k].x, vorm[k].y)) + e * 0.0056
        b.bij("band_2_bouten", BOT, s.bout("b2", p, e, r, "roest_zwaar" if i % 3 else "staal_grijs", soort))
    b.bij("band_2_vulling", BOT, s.plaat("v2", [(p.x * 0.99, p.y * 0.99) for p in vorm][::2], [], (0.3400, 0, 0), (0, 1, 0), (0, 0, 1), 0.0080, "vet_staal", 0))
    # overlapnaad en spanoor, achter-buiten
    b.bij("band_2_oren", BOT, s.lat("o2", [(0.3470, 0.0360, -0.0130), (0.3470, 0.0490, -0.0150)], (0, 0.2, -1), 0.0210, 0.0042, "roest_staal", 0), s.lat("o2", [(0.3470, 0.0360, -0.0060), (0.3470, 0.0490, -0.0075)], (0, -0.2, 1), 0.0210, 0.0042, "roest_staal", 0))
    for dx in (-0.006, 0.0055):
        b.bij("band_2_oren", BOT, s.buis("ob", [(0.3470 + dx, 0.0430, -0.0230), (0.3470 + dx, 0.0430, 0.0010)], 0.0026, "staal_grijs", 12, 0), s.bout("ob", (0.3470 + dx, 0.0430, -0.0182), (0, 0, -1), 0.0042, "roest_zwaar"), s.bout("ob", (0.3470 + dx, 0.0430, -0.0025), (0, 0, 1), 0.0042, "roest_zwaar"))

    # ---------- klein werk op de bundel ----------
    p = [as_op(B1, 0.4180), as_op(B2, 0.4180)]
    om = s.omtrek([(p[0].y, p[0].z, B1[2]), (p[1].y, p[1].z, B2[2])], 0.0012, 90)
    b.bij("herstelklem", BOT, s.band("hk", 0.4240, 0.4300, om, 0.0018, "staal_grijs", (0.10, -0.05), 0, 0, 0.0003, groef=False))
    b.bij("herstelklem", BOT, s.buis("hw", [(0.4270, 0.0050, -0.0225), (0.4270, 0.0180, -0.0165)], [(0, 0.0034), (0.003, 0.0034), (0.003, 0.0026), (-0.002, 0.0026)], "roest_zwaar", 14, 0))
    # ijzerdraad om buis 1: een snelle reparatie
    a = as_op(B1, 0.4000)
    pts = []
    for i in range(6 * 14 + 1):
        h = math.tau * i / 14
        q = as_op(B1, 0.4000 + 0.0016 * i / 14)
        pts.append(q + Vector((0, math.cos(h), math.sin(h))) * (B1[2] + 0.0006))
    pts.append(pts[-1] + Vector((0.004, -0.004, -0.005)))
    b.bij("ijzerdraad", BOT, s.buis("ij", pts, 0.0008, "roest_zwaar", 6, 0, stap=0.02))

    # ---------- polsring A en de kom ----------
    rond = [Vector((math.cos(math.tau * i / 90) * 0.0222 * (1 + 0.03 * math.cos(math.tau * i / 45)), math.sin(math.tau * i / 90) * 0.0222)) for i in range(90)]
    b.bij("polsring_A", BOT, s.band("pa", 0.4985, 0.5225, rond, 0.0042, "roest_staal", (0.03, 0.02), 0.0011, 0.0042, 0.0008))
    b.bij("polsring_A_plaat", BOT, s.plaat("pp", s.rondje(0, 0, 0.0224, 48), [], (0.5060, 0, 0), (0, 1, 0), (0, 0, 1), 0.0060, "vet_staal", 0))
    for i, h in enumerate((12, 66, 128, 176, 236, 300)):
        t = math.radians(h)
        e = Vector((0, math.cos(t), math.sin(t)))
        b.bij("polsring_A_bouten", BOT, s.bout("pb", X * 0.5112 + e * 0.0272, e, 0.0036 if i % 2 else 0.0042, "roest_zwaar" if i != 2 else "messing_dof", "bol" if i % 2 else "zes", True, 0.0022))
    r = 0.0125
    kom = [(POLS + 0.0 - math.cos(h) * r, math.sin(h) * r) for h in (math.radians(g) for g in (12, 25, 38, 50, 62, 74))]
    b.bij("polskom", BOT, s.draai("km", [(0.5130, kom[0][1]), (0.5130, 0.0200), (0.5200, 0.0205), (0.5215, 0.0185), (0.5250, 0.0190), (0.5265, 0.0178), (0.5310, 0.0186), (0.5325, 0.0176), (0.5380, 0.0184), (0.5400, 0.0178), (0.5455, 0.0176)] + kom[::-1], (0, 0, 0), X, "vet_staal", 48, True, 0.0002))

    for nm, p, d, r in BUSSEN:
        p, d = Vector(p), Vector(d).normalized()
        b.bij("bussen", BOT, s.draai(nm, [(-0.003, 0.0), (-0.003, r * 1.5), (0.0015, r * 1.6), (0.0030, r * 1.35), (0.0075, r * 1.3), (0.0085, r * 1.12), (0.0085, 0)], p, d, "messing_dof", 22))
    b.klaar()
    kit.report(ctx.part)


# (naam, voet, richting, straal): 50_kabels leest deze tabel
BUSSEN = [("bus_C_eind", (0.4970, 0.0125, 0.0185), (-0.75, 0.5, 0.45), 0.0048), ("bus_D", (0.3600, 0.0335, -0.0150), (0.9, 0.4, -0.2), 0.0026), ("bus_D_eind", (0.4920, 0.0165, -0.0120), (-0.8, 0.55, -0.3), 0.0026)]
