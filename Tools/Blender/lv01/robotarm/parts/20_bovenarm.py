"""v7: wat aan de bovenarm vastzit (bot upperarm_r).

De kooi ligt om de schouder in de schil r 58 tot 79 (10_schouderbasis legt uit waarom dat vrij draait). Een punt op de kooi
heeft een hoek th met de armas (+X) en een hoek a eromheen: a 0 is buiten (-Z), a 90 voor (-Y), a -90 achter. De bovenrand
volgt uit de zwaai van 60 graden met 60 graden draai: daar mag niets binnen 75 graden van c komen (TOP hieronder).
"""
import math

import armkit
import smeed as s
from mathutils import Vector

BOT = "upperarm_r"
X = Vector((1, 0, 0))
O, F = Vector((0, 0, -1)), Vector((0, -1, 0))
EL = 0.2777
# de meridiaan van de kooi, van het basisraam naar boven: (x, straal om de armas), binnenkant van de platen
MER = [(0.1040, 0.0405), (0.0900, 0.0440), (0.0720, 0.0515), (0.0520, 0.0580), (0.0300, 0.0645), (0.0080, 0.0688), (-0.0140, 0.0680), (-0.0330, 0.0612), (-0.0480, 0.0505), (-0.0590, 0.0380)]
# de zijkanten (|a| boven 45) hebben een taille: daar zwaait de kraagring van de romp langs
MERZ = [(0.1040, 0.0405), (0.0900, 0.0408), (0.0760, 0.0415), (0.0600, 0.0440), (0.0440, 0.0545), (0.0230, 0.0655), (0.0000, 0.0690), (-0.0200, 0.0660), (-0.0400, 0.0565), (-0.0540, 0.0440)]
TOP = [(0, 0.96), (15, 0.92), (30, 0.72), (45, 0.57), (60, 0.47), (75, 0.40), (90, 0.355), (180, 0.33)]
BUIZEN = {"A": (-0.0080, -0.0145, 0.0125), "B": (0.0172, -0.0030, 0.0118), "C": (-0.0070, 0.0165, 0.0112)}


_LIJN = [s.gladde_lijn(m, 8) for m in (MER, MERZ)]


def mer(t, a=0.0):
    t = min(max(t, 0), 1) * (len(MER) - 1)
    a = abs((a + 180) % 360 - 180)
    w = min(max((a - 34) / 24, 0), 1)
    w = w * w * (3 - 2 * w)
    k = min(int(t * 8), len(_LIJN[0]) - 2)
    p, q = (l[k].lerp(l[k + 1], t * 8 - k) for l in _LIJN)
    return p.lerp(q, w)


def kooi(t, a, los=0.0):
    """Punt en normaal op de kooi: t 0 = basisraam, 1 = bovenaan; a in graden."""
    p, q = mer(t - 0.01, a), mer(t + 0.01, a)
    m = mer(t, a)
    d = (q - p).normalized()
    nx, nr = d.y, -d.x                                    # loodrecht op de meridiaan, naar buiten
    if nr < 0:
        nx, nr = -nx, -nr
    h = math.radians(a)
    e = O * math.cos(h) + F * math.sin(h)
    n = (X * nx + e * nr).normalized()
    # bij het basisraam iets vierkanter
    plat = 1 + 0.05 * (1 - t) * (1 - abs(math.cos(2 * h)))
    return X * m.x + e * m.y * plat + n * los, n


def top(a):
    a = abs((a + 180) % 360 - 180)
    for (a0, t0), (a1, t1) in zip(TOP, TOP[1:]):
        if a <= a1:
            return t0 + (t1 - t0) * (a - a0) / (a1 - a0)
    return TOP[-1][1]


def rib(naam, a0, a1, t0, t1, breed, dik, mat, los=0.0, n=9, bocht=0.0, **kw):
    """Strip over de kooi, van (t0, a0) naar (t1, a1)."""
    P = [kooi(t0 + (t1 - t0) * i / n, a0 + (a1 - a0) * i / n + bocht * math.sin(math.pi * i / n), los) for i in range(n + 1)]
    return s.lat(naam, [p for p, _ in P], [q for _, q in P], breed, dik, mat, 3, **kw)


def op_kooi(t, a, los=0.0):
    return kooi(t, a, los)


def build(ctx):
    kit = ctx.kit
    b = s.Bak(ctx, "20_")

    # ---------- kogelpan en bodemplaat ----------
    pan = [(math.cos(h) * 0.0572, math.sin(h) * 0.0572) for h in (math.radians(g) for g in (18, 22, 27, 32, 37, 42))]
    b.bij("kogelpan", BOT, s.draai("pan", pan + [(0.0440, 0.0425), (0.0500, 0.0440), (0.0560, 0.0400), (0.0640, 0.0330), (0.0640, pan[0][1])], (0, 0, 0), X, "roest_staal", 56, True, 0.0003))
    gat = [s.rondje(y, z, r + 0.0006, 24) for y, z, r in BUIZEN.values()]
    b.bij("bodemplaat", BOT, s.plaat("bp", s.rondje(0, 0, 0.0400, 40), gat, (0.0940, 0, 0), (0, 1, 0), (0, 0, 1), 0.0050, "roest_zwaar"))
    for i, h in enumerate((20, 95, 150, 215, 270, 335)):
        t = math.radians(h)
        e = Vector((0, math.sin(t), math.cos(t)))
        b.bij("panstijlen", BOT, s.buis("ps", [X * 0.058 + e * 0.0355, X * 0.0955 + e * 0.0345], [(0, 0.0032), (0.010, 0.0032), (0.010, 0.0046), (0.015, 0.0046), (0.015, 0.0032), (-0.006, 0.0032), (-0.006, 0.0050), (-0.0001, 0.0050)], "staal_grijs", 12, 0))
        b.bij("panstijlen", BOT, s.bout("pb", X * 0.099 + e * 0.0345, X, 0.0034, "roest_zwaar"))

    # ---------- basisraam: gegoten band om de voet van de kooi ----------
    vorm = []
    for i in range(96):
        h = math.tau * i / 96
        k = 1 + 0.05 * (1 - abs(math.cos(2 * h)))
        vorm.append(Vector((math.sin(h) * 0.0402 * k, math.cos(h) * 0.0402 * k)))
    b.bij("basisraam", BOT, s.band("br", 0.0880, 0.1070, vorm, 0.0050, "roest_staal", (0.03, -0.05), 0.0011, 0.0032, 0.0007))
    for i, (h, r, soort) in enumerate(((168, 0.0046, "zes"), (205, 0.0040, "bol"), (238, 0.0046, "zes"), (285, 0.0040, "bol"), (330, 0.0044, "plat"), (22, 0.0040, "bol"), (70, 0.0046, "zes"), (120, 0.0040, "bol"))):
        t = math.radians(h)
        e = Vector((0, math.sin(t), math.cos(t)))
        k = 1 + 0.05 * (1 - abs(math.cos(2 * t)))
        b.bij("basisraam_bouten", BOT, s.bout("bb", X * 0.0972 + e * (0.0402 * k + 0.0052), e, r, "roest_zwaar" if i % 3 else "staal_grijs", soort))
    # klauwen die van het raam over de voet grijpen (de kartelrand onder aan de kast op de referentie)
    for i, h in enumerate((150, 186, 222, 262, 305, 45, 100)):
        t = math.radians(h)
        e = Vector((0, math.sin(t), math.cos(t)))
        b.bij("raamklauwen", BOT, s.lat("rk", [X * 0.1035 + e * 0.0475, X * 0.1105 + e * 0.0462, X * 0.1135 + e * 0.0385], [e, (e + X * 0.6).normalized(), X], 0.0125 - 0.002 * (i % 2), 0.0034, "roest_staal", 4))

    # ---------- de grote plaat met de lamp ----------
    def f(u, v):
        return kooi(v, u * 1000.0)                        # u in 'milligraden' zodat raster en omtrek dezelfde orde hebben
    pl, pr, sl = -0.031, 0.036, 0.94                      # links, rechts (achter, voor), bovenkant
    omtrek = [(pl + 0.002, 0.03), (0.0, 0.02), (pr - 0.002, 0.03), (pr, 0.20), (pr + 0.001, 0.40), (pr - 0.002, 0.52), (0.030, 0.62), (0.025, 0.76), (0.018, 0.90), (0.010, 0.925), (0.0085, 0.90), (0.0095, 0.80),
              (0.0060, 0.77), (0.0035, 0.80), (0.0030, 0.945), (-0.0050, 0.95), (-0.0060, 0.80), (-0.0090, 0.77), (-0.0120, 0.80), (-0.0110, 0.93), (-0.0170, 0.91), (-0.0230, 0.77), (-0.0280, 0.62), (pl, 0.50), (pl - 0.001, 0.36), (pl, 0.18)]
    gaten = [[(0.0245, 0.60), (0.0135, 0.62), (0.0115, 0.72), (0.0150, 0.80), (0.0200, 0.74)], [(-0.0040, 0.60), (0.0070, 0.60), (0.0065, 0.72), (-0.0045, 0.72)],
             [(-0.0110, 0.60), (-0.0215, 0.61), (-0.0195, 0.71), (-0.0125, 0.72)], s.rondje(-0.024, 0.30, 0.0022, 14, 0.026), s.rondje(-0.0245, 0.44, 0.0016, 14, 0.020)]
    # v en u hebben andere schalen: rek v op voor het raster
    K = 0.10
    b.bij("lampplaat", BOT, s.schaal("lp", [(u, v * K) for u, v in omtrek], [[(u, v * K) for u, v in g] for g in gaten], lambda u, v: f(u, v / K), 0.0044, "roest_staal", 0.0042, 0.0011, 0.0009))
    # randversterking: opgelaste strips langs de zijkanten van de plaat
    b.bij("lampplaat_strips", BOT, rib("ls", 35, 31, 0.06, 0.60, 0.0085, 0.0034, "roest_staal", 0.0040))
    b.bij("lampplaat_strips", BOT, rib("ls", -30, -27, 0.06, 0.61, 0.0085, 0.0034, "roest_zwaar", 0.0040))
    b.bij("lampplaat_strips", BOT, s.lat("ld", [kooi(0.555, a, 0.0040)[0] for a in range(-29, 36, 8)], [kooi(0.555, a)[1] for a in range(-29, 36, 8)], 0.0095, 0.0030, "roest_staal", 3))
    # één hersteld stuk met een lasrups
    b.bij("herstelplaat", BOT, s.schaal("hp", [(-0.026, 0.0085), (-0.010, 0.0075), (-0.0095, 0.0205), (-0.0255, 0.0215)], [], lambda u, v: kooi(v / K, u * 1000, 0.0040), 0.0022, "roest_zwaar", 0.004, 0.0006, 0.0006))
    for i in range(9):
        p, q = kooi(0.075 + 0.0155 * i, -9.3, 0.0046)
        b.bij("lasrups", BOT, s.draai("lr", [(0, 0), (0, 0.0021), (0.0009, 0.0018), (0.0015, 0)], p, q, "roest_zwaar", 9))
    for t, a, r, soort in ((0.09, 33, .0040, "zes"), (0.30, 34, .0036, "bol"), (0.545, 31, .0044, "zes"), (0.09, -29, .0036, "bol"), (0.33, -30, .0040, "zes"), (0.555, -26, .0044, "zes"), (0.555, 10, .0034, "bol"), (0.555, -10, .0034, "plat"),
                           (0.86, 16, .0034, "zes"), (0.89, -1, .0036, "bol"), (0.87, -14, .0034, "zes"), (0.08, 8, .0030, "bol"), (0.42, -16, .0034, "plat"), (0.10, -23, .0024, "bol"), (0.19, -23, .0024, "bol")):
        p, q = kooi(t, a, 0.0072 if abs(a) > 25 or t == 0.555 else 0.0044)
        b.bij("lampplaat_bouten", BOT, s.bout("lb", p, q, r, "roest_zwaar" if soort != "plat" else "staal_grijs", soort))

    # ---------- lamp ----------
    p, q = kooi(0.315, 9, 0.0030)
    q = (q + F * 0.10).normalized()
    b.bij("lamp_huis", BOT, s.draai("lh", [(-0.002, 0.0), (-0.002, 0.0205), (0.0020, 0.0212), (0.0040, 0.0205), (0.0046, 0.0186), (0.0090, 0.0176), (0.0112, 0.0166), (0.0116, 0.0150), (0.0100, 0.0134), (0.0060, 0.0130), (0.0060, 0)], p, q, "roest_staal", 56, False, 0.0004))
    b.bij("lamp_ring", BOT, s.draai("lr", [(0.0090, 0.0130), (0.0112, 0.0138), (0.0118, 0.0131), (0.0100, 0.0124)], p, q, "messing_dof", 56, True))
    b.bij("lamp_lens", BOT, s.draai("ll", [(0.0062, 0.0132)] + [(0.0085 + 0.0062 * math.sin(h), 0.0131 * math.cos(h)) for h in (0, .2, .4, .6, .8, 1.0, 1.2, 1.4)] + [(0.0147, 0.0)], p, q, "lamp_oranje", 48))
    u, w = s.loodrecht(q)
    for i in range(6):
        h = math.tau * i / 6 + 0.3
        if i != 4:
            b.bij("lamp_bouten", BOT, s.bout("l", p + (u * math.cos(h) + w * math.sin(h)) * 0.0196 + q * 0.0035, q, 0.0019, "roest_zwaar", "bol", False))
    lens = next(o for o in b.d[("lamp_lens", BOT)])
    lens["lens_midden"], lens["lens_as"] = list(p + q * 0.0147), list(q)

    # ---------- banden van de kooi, links en rechts van de plaat ----------
    for i, (a0, a1, br, mat) in enumerate(((56, 47, 0.0150, "roest_staal"), (84, 71, 0.0135, "roest_zwaar"), (-52, -44, 0.0150, "roest_staal"), (-80, -68, 0.0140, "roest_staal"), (118, 104, 0.0110, "roest_zwaar"), (-116, -103, 0.0110, "roest_staal"))):
        t1 = top(a1) - 0.02
        b.bij(f"kooiband_{i + 1}", BOT, rib("kb", a0, a1, 0.05, t1, lambda t, br=br: br * (1 - 0.22 * t), 0.0046, mat, 0.0002 * i, bocht=3 if i % 2 else -2))
        for t in (0.10, 0.5 * t1 + 0.04, t1 - 0.035)[:3 if i < 4 else 1]:
            a = a0 + (a1 - a0) * (t - 0.05) / (t1 - 0.05)
            p, q = kooi(t, a, 0.0046)
            b.bij("kooi_bouten", BOT, s.bout("kb", p, q, 0.0042 if t > 0.12 else 0.0036, "roest_zwaar", "zes" if t < 0.5 * t1 + 0.1 else "bol"))
    # zijplaten tussen de lampplaat en de zijbanden, met sleuven waar het mechaniek door te zien is
    for zij, u0, u1, mat in (("voor", 0.0395, 0.0660, "roest_zwaar"), ("achter", -0.0630, -0.0350, "roest_staal")):
        um = (u0 + u1) / 2
        om_ = [(u0, 0.24), (um, 0.21), (u1, 0.23), (u1, 0.40), (um + 0.004, 0.445), (u0 + 0.002, 0.50)]
        g = [[(um - 0.0060, 0.27), (um - 0.0010, 0.27), (um - 0.0010, 0.40), (um - 0.0060, 0.42)], [(um + 0.0035, 0.27), (um + 0.0080, 0.27), (um + 0.0080, 0.37), (um + 0.0035, 0.39)]]
        b.bij(f"zijplaat_{zij}", BOT, s.schaal("zp", [(u, v * K) for u, v in om_], [[(u, v * K) for u, v in q] for q in g], lambda u, v: kooi(v / K, u * 1000, -0.0022), 0.0026, mat, 0.0042, 0.0007, 0.0008))
    # bovenrand: een band die alle toppen verbindt en de zwaairuimte volgt
    for zij, reeks in (("voor", range(27, 112, 7)), ("achter", range(-24, -110, -7))):
        P = [kooi(top(a) - (0.05 if abs(a) > 34 else 0.10) - 0.05 * min(1, max(0, a - 62) / 20), a, 0.0044) for a in reeks]
        b.bij(f"bovenrand_{zij}", BOT, s.lat("bo", [p for p, _ in P], [q for _, q in P], 0.0105, 0.0036, "roest_staal" if zij == "voor" else "roest_zwaar", 3))
    # dwarsband halverwege, over de zijbanden
    for zij, reeks in (("voor", range(36, 93, 8)), ("achter", range(-32, -114, -8))):
        P = [kooi((0.215 if zij == "voor" else 0.265) - 0.02 * math.sin(math.radians(a * 2)), a, 0.0047) for a in reeks]
        b.bij(f"dwarsband_{zij}", BOT, s.lat("dw", [p for p, _ in P], [q for _, q in P], 0.0090, 0.0032, "roest_zwaar" if zij == "voor" else "roest_staal", 3))
        for a in (reeks[2], reeks[5]):
            p, q = kooi(0.265 - 0.02 * math.sin(math.radians(a * 2)), a, 0.0078)
            b.bij("kooi_bouten", BOT, s.bout("kd", p, q, 0.0032, "messing_dof" if a == reeks[5] else "roest_zwaar", "bol"))

    # ---------- mechaniek op de kooi: stangen met ogen, zoals de zuigers op de referentie ----------
    def oog(p, n, as_, r, dik, mat):
        return s.draai("og", [(-dik / 2, r * 0.42), (-dik / 2, r * 0.92), (-dik / 2 + 0.0008, r), (dik / 2 - 0.0008, r), (dik / 2, r * 0.92), (dik / 2, r * 0.42)], p, as_, mat, 24, True)
    for i, (t0, a0, t1, a1, mat) in enumerate(((0.19, 60, 0.315, 74, "staal_grijs"), (0.19, -62, 0.315, -78, "staal_grijs"))):
        p0, n0 = kooi(t0, a0, 0.0060)
        p1, n1 = kooi(t1, a1, 0.0040)
        d = (p1 - p0).normalized()
        L = (p1 - p0).length
        b.bij(f"kooistang_{i + 1}", BOT, s.buis("ks", [p0 + d * 0.004, p1 - d * 0.004], [(0, 0.0030), (L * 0.22, 0.0030), (L * 0.22, 0.0050), (L * 0.60, 0.0050), (L * 0.60, 0.0042), (L * 0.66, 0.0042), (L * 0.66, 0.0028)], mat, 18, 0),
              oog(p0, n0, n0, 0.0068, 0.0062, "roest_staal"), oog(p1, n1, n1, 0.0062, 0.0056, "roest_staal"))
        for p, n in ((p0, n0), (p1, n1)):
            b.bij("kooistang_pennen", BOT, s.buis("kp", [p - n * 0.0085, p + n * 0.0035], 0.0024, "staal_grijs", 12, 0), s.bout("kq", p + n * 0.0032, n, 0.0038, "roest_zwaar"))

    # ---------- de bundel ----------
    A, B, Cc = BUIZEN["A"], BUIZEN["B"], BUIZEN["C"]
    ra, rb, rc = A[2], B[2], Cc[2]
    x0 = 0.0610

    def pr(paren):                                       # (x, r) op de arm -> (s, r) langs de buis
        return [(x - x0, r) for x, r in paren]
    b.bij("buis_A", BOT, s.buis("bA", [(x0, A[0], A[1]), (0.232, A[0], A[1])], pr([(x0, ra), (0.1165, ra), (0.1165, ra + 0.0012), (0.1200, ra + 0.0012), (0.1200, ra), (0.2320, ra)]), "staal_grijs", 40, 0, 0.0003))
    b.bij("huls_A", BOT, s.draai("hA", [(0.1300, ra), (0.1300, ra + 0.0030), (0.1312, ra + 0.0042), (0.1345, ra + 0.0042), (0.1352, ra + 0.0030), (0.1520, ra + 0.0032), (0.1528, ra + 0.0026), (0.1536, ra + 0.0032), (0.1755, ra + 0.0030), (0.1762, ra + 0.0040), (0.1800, ra + 0.0040), (0.1808, ra + 0.0024), (0.1808, ra)],
                                   (0, A[0], A[1]), X, "koper_roest", 44, True, 0.0004))
    b.bij("buis_B", BOT, s.buis("bB", [(x0, B[0], B[1]), (0.232, B[0], B[1])], pr([(x0, rb), (0.1420, rb), (0.1420, rb + 0.0022), (0.1480, rb + 0.0022), (0.1480, rb - 0.0012), (0.2320, rb - 0.0012)]), "roest_staal", 40, 0, 0.0004))
    b.bij("huls_B", BOT, s.draai("hB", [(0.1605, rb - 0.0012), (0.1605, rb + 0.0016), (0.1640, rb + 0.0022), (0.1650, rb + 0.0010), (0.1840, rb + 0.0010), (0.1850, rb + 0.0022), (0.1885, rb + 0.0016), (0.1885, rb - 0.0012)], (0, B[0], B[1]), X, "messing_dof", 40, True, 0.0003))
    b.bij("buis_C", BOT, s.buis("bC", [(x0, Cc[0], Cc[1]), (0.232, Cc[0], Cc[1])], pr([(x0, rc), (0.1250, rc), (0.1250, rc + 0.0026), (0.1262, rc + 0.0034), (0.1330, rc + 0.0034), (0.1342, rc + 0.0026), (0.1342, rc), (0.1980, rc), (0.2320, rc)]), "staal_grijs", 40, 0, 0.0003))
    for nm, (y, z, r) in BUIZEN.items():                  # wartels waar de buizen uit de bodemplaat en in het brugblok gaan
        b.bij("buiswartels", BOT, s.draai("bw", [(0.0985, r - 0.001), (0.0985, r + 0.0030), (0.1030, r + 0.0030), (0.1040, r + 0.0020), (0.1100, r + 0.0018), (0.1108, r - 0.001)], (0, y, z), X, "roest_zwaar", 36, True, 0.0004))
    # smalle klemringen om de hele bundel, met een schroef
    alle = [(y, z, r) for y, z, r in BUIZEN.values()]
    b.bij("bundelklem", BOT, s.band("bk", 0.1185, 0.1245, s.omtrek(alle, 0.0014, 96), 0.0022, "roest_zwaar", (0.05, 0.03), 0, 0, 0.0004, groef=False))
    b.bij("bundelklem", BOT, s.lat("bko", [(0.1215, 0.0300, 0.008), (0.1215, 0.0385, 0.010)], (0, -0.2, 1), 0.0062, 0.0028, "roest_zwaar", 0), s.lat("bko", [(0.1215, 0.0296, 0.0135), (0.1215, 0.0380, 0.0155)], (0, -0.2, 1), 0.0062, 0.0028, "roest_zwaar", 0),
          s.bout("bkb", (0.1215, 0.0350, 0.0188), (0, -0.2, 1), 0.0030, "staal_grijs"))

    # koperen leidingen buiten de bundel: ze bollen uit en komen in band 1 terug
    leidingen = [("L1", [(0.1030, -0.0200, -0.0310), (0.1240, -0.0235, -0.0315), (0.1500, -0.0240, -0.0320), (0.1760, -0.0215, -0.0315), (0.2000, -0.0170, -0.0300)], "koper_roest", 0.0036, (0.34, 0.68)),
                 ("L2", [(0.1030, 0.0300, -0.0240), (0.1240, 0.0345, -0.0270), (0.1500, 0.0360, -0.0280), (0.1760, 0.0345, -0.0260), (0.2000, 0.0285, -0.0215)], "koper_roest", 0.0040, (0.22, 0.56)),
                 ("L3", [(0.1030, -0.0190, 0.0310), (0.1260, -0.0225, 0.0315), (0.1540, -0.0225, 0.0320), (0.1790, -0.0195, 0.0310), (0.2000, -0.0160, 0.0290)], "koper_roest", 0.0040, (0.30, 0.70)),
                 ("L4", [(0.1030, 0.0260, 0.0230), (0.1300, 0.0290, 0.0265), (0.1650, 0.0285, 0.0265), (0.2000, 0.0250, 0.0220)], "roest_zwaar", 0.0032, (0.55, 0.72))]
    for nm, pts, mat, r, (f0, f1) in leidingen:
        L = sum((Vector(q) - Vector(p)).length for p, q in zip(pts, pts[1:]))
        a, z = L * f0, L * f1
        prof = [(0, r), (0.006, r), (0.006, r * 1.55), (0.012, r * 1.55), (0.012, r), (a - 0.004, r), (a - 0.004, r * 1.45), (a, r * 1.85), (a + 0.004, r * 1.85), (a + 0.005, r * 1.6), (z - 0.005, r * 1.6), (z - 0.004, r * 1.9), (z, r * 1.9), (z + 0.004, r * 1.4), (z + 0.004, r * 0.85), (L, r * 0.85)]
        b.bij(f"leiding_{nm}", BOT, s.buis("lg", pts, prof, mat, 22, 10, 0.0003, 0.003))

    # ---------- band 1 ----------
    vorm = s.omtrek(alle, 0.0036, 120)
    vorm = [Vector((max(p.x, -0.0238), p.y)) for p in vorm]
    b.bij("band_1", BOT, s.band("b1", 0.1965, 0.2185, vorm, 0.0050, "roest_staal", (0.02, 0.07), 0.0012, 0.0036, 0.0008))
    n = len(vorm)
    for i, (h, r, soort) in enumerate(((0, .0044, "zes"), (28, .0038, "bol"), (75, .0044, "bol"), (108, .0050, "zes"), (250, .0050, "zes"), (285, .0040, "bol"), (322, .0044, "zes"))):
        d = Vector((math.cos(math.radians(h)), math.sin(math.radians(h))))
        k = min(range(n), key=lambda j: -(vorm[j].normalized().dot(d)))
        t = (vorm[(k + 2) % n] - vorm[k - 2]).normalized()
        e = Vector((0, t.y, -t.x))
        e = e if e.y * d.x + e.z * d.y > 0 else -e
        p = Vector((0.2075 + 0.02 * vorm[k].x + 0.07 * vorm[k].y, vorm[k].x, vorm[k].y)) + e * 0.0052
        b.bij("band_1_bouten", BOT, s.bout("b1", p, e, r, "roest_zwaar" if i % 3 else "staal_grijs", soort))
    b.bij("band_1_vulling", BOT, s.plaat("v1", [(p.x * 0.995, p.y * 0.995) for p in vorm][::2], gat, (0.2045, 0, 0), (0, 1, 0), (0, 0, 1), 0.0060, "vet_staal", 0))
    # spanoren achter
    for z in (-0.0050, 0.0030):
        b.bij("band_1_oren", BOT, s.lat("o1", [(0.2080, 0.0330, z + 0.0095), (0.2080, 0.0450, z + 0.0105)], (0, 0, 1), 0.0150, 0.0038, "roest_staal", 0))
    b.bij("band_1_oren", BOT, s.buis("ob", [(0.2080, 0.0405, 0.0010), (0.2080, 0.0405, 0.0215)], 0.0026, "staal_grijs", 12, 0), s.bout("ob", (0.2080, 0.0405, 0.0170), (0, 0, 1), 0.0044, "roest_zwaar"), s.bout("ob", (0.2080, 0.0405, 0.0048), (0, 0, -1), 0.0044, "roest_zwaar"))

    # ---------- vork ----------
    b.bij("brugblok", BOT, rk(s, "br", (0.2245, -0.0165, -0.0308), (0.2390, 0.0290, 0.0308), "roest_staal"))
    for z0, z1, zij in ((-0.0312, -0.0238, "buiten"), (0.0238, 0.0312, "binnen")):
        boog = [(EL + math.cos(math.radians(h)) * 0.0235, math.sin(math.radians(h)) * 0.0235) for h in range(-42, 96, 9)]
        om = [(0.2210, -0.0160), (EL + 0.012, -0.0160)] + [q for q in boog if q[1] > -0.0155] + [(0.2560, 0.0245), (0.2380, 0.0285), (0.2210, 0.0285)]
        g = [s.rondje(EL, 0, 0.0066, 24), s.rondje(0.2500, 0.0110, 0.0042 if zij == "buiten" else 0.0032, 18)]
        b.bij(f"vorkplaat_{zij}", BOT, s.plaat("vp", om, g, (0, 0, z0), X, (0, 1, 0), z1 - z0, "roest_staal", 0.0014, 0.0005))
        zz, e = (z0, -1) if zij == "buiten" else (z1, 1)
        for x, y, r in ((0.2290, -0.0095, .0040), (0.2300, 0.0205, .0044), (0.2480, -0.0095, .0030)):
            b.bij("vork_bouten", BOT, s.bout("vb", (x, y, zz), (0, 0, e), r, "roest_zwaar", "zes" if r > .003 else "bol"))
        # naaf met ringen en een bout
        dik = 0.0064 if e < 0 else 0.0050
        b.bij(f"naaf_{zij}", BOT, s.draai("na", [(-0.0005, 0), (-0.0005, 0.0225), (dik * 0.35, 0.0232), (dik * 0.55, 0.0220), (dik * 0.55, 0.0180), (dik * 0.40, 0.0172), (dik * 0.40, 0.0150), (dik * 0.75, 0.0142), (dik * 0.95, 0.0118), (dik * 0.95, 0.0092), (dik * 0.7, 0.0086), (dik * 0.7, 0)], (EL, 0, zz), (0, 0, e), "roest_staal" if e < 0 else "staal_grijs", 48, False, 0.0003))
        b.bij("naaf_bout", BOT, s.bout("nb", (EL, 0, zz + e * dik * 0.72), (0, 0, e), 0.0066, "roest_zwaar", "zes"))
        for i in range(7):
            h = math.tau * i / 7 + 0.4
            if i != 5 or e > 0:
                b.bij("naaf_koppen", BOT, s.bout("nk", (EL + math.cos(h) * 0.0200, math.sin(h) * 0.0200, zz + e * dik * 0.5), (0, 0, e), 0.0021, "messing_dof" if i == 2 else "roest_zwaar", "bol", False))
    b.bij("pen", BOT, s.buis("pen", [(EL, 0, -0.0308), (EL, 0, 0.0308)], 0.0064, "staal_grijs", 28, 0))
    # schakel van band 1 naar de naaf, buitenlangs en achterlangs (de schakels met boutgaten op de referentie)
    for y, z, nn, L in ((0.0335, -0.0120, (0, 1, 0), 0.034), (0.0335, 0.0150, (0, 1, 0), 0.031)):
        vormen = [(0.2140 + math.cos(math.radians(h)) * 0.0085, math.sin(math.radians(h)) * 0.0085) for h in range(90, 271, 20)] + [(0.2140 + L + math.cos(math.radians(h)) * 0.0078, math.sin(math.radians(h)) * 0.0078) for h in range(-90, 91, 20)]
        b.bij("schakels", BOT, s.plaat("sc", vormen, [s.rondje(0.2140 + L, 0, 0.0030), s.rondje(0.2140 + L * 0.5, 0, 0.0028)], (0, y - 0.0010, z), X, (0, 0, -1), 0.0045, "roest_staal", 0.0012, 0.0004))
        b.bij("schakel_bouten", BOT, s.bout("sb", (0.2140, y + 0.0035, z), nn, 0.0050, "roest_zwaar"), s.bout("sb", (0.2140 + L, y + 0.0035, z), nn, 0.0044, "staal_grijs", "bol"),
              s.buis("sp", [(0.2310, 0.0260, z), (0.2310, 0.0340, z)], 0.0042, "roest_zwaar", 14, 0))

    # ---------- kabelbussen ----------
    for nm, p, d, r in BUSSEN:
        p, d = Vector(p), Vector(d).normalized()
        b.bij("bussen", BOT, s.draai(nm, [(-0.003, 0.0), (-0.003, r * 1.5), (0.0015, r * 1.6), (0.0030, r * 1.35), (0.0075, r * 1.3), (0.0085, r * 1.12), (0.0085, 0)], p, d, "messing_dof", 22))
    b.klaar()
    kit.report(ctx.part)


# (naam, voet, richting, straal van de kabel): 50_kabels leest deze tabel
BUSSEN = [("bus_A_eind", (0.2030, 0.0360, -0.0215), (-0.35, 0.85, -0.45), 0.0036),
          ("bus_B", tuple(kooi(0.16, -62, 0.0090)[0]), tuple(kooi(0.16, -62)[1]), 0.0030), ("bus_B_eind", (0.1900, 0.0350, -0.0100), (-0.5, 0.9, -0.1), 0.0030),
          ("bus_C", (0.2320, 0.0290, 0.0110), (0, 1, 0.25), 0.0048)]


def rk(s, naam, lo, hi, mat):
    lo, hi = Vector(lo), Vector(hi)
    d = hi - lo
    return s.plaat(naam, s.rechthoek(0, 0, d.y, d.z, 0.006), [], lo, (0, 1, 0), (0, 0, 1), d.x, mat, 0.0014, 0.0005)
