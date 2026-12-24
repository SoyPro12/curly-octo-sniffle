"""v7b: wat aan de romp vastzit (bot clavicle_r), gebouwd op de schouder van het Tripo-lichaam.

Het lichaam blijft overal minstens 84 mm van het schoudergewricht. Daarom zijn er drie schillen om hetzelfde middelpunt:
  naaf        binnen r 56,5: een stapel schijven op de as c, met tandkransen; het gewricht zelf
  kooi        r 58 tot 79: van 20_bovenarm, draait mee met de arm
  vast werk   buiten r 81: grondplaat, kraagring, dakbeugels, haak
Bollen om één punt raken elkaar bij geen enkele draaiing; alleen de nek (r 16) en het basisraam van de kooi tellen nog.

De grondplaat neemt haar vorm van refs/romp_tripo.json: stralen langs c geven een hoogteveld, het gat wordt dichtgerekend,
en de plaat ligt daar 3 mm boven. v7b: de lap volgt de rand van het gat en blijft binnen het armsgat van het hemd (LAP), zodat er niets
meer over de schoudertop naar de hals loopt. Het hoogteveld staat in ondergrond.json, zodat het deel ook zonder lichaam bouwt.
"""
import json
import math
import os

import armkit
import smeed as s
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOT = "clavicle_r"
C, OP, VOOR = armkit._basis_c()
STAP = 0.008
MU, MV = 0.0, -0.012                             # midden van het gat: voor, omhoog
# omtrek van de lap in mm (voor, omhoog), met de klok mee vanaf de top. Boven raakt hij de armsboord van het hemd, opzij en onder
# valt hij 5 mm over de rand van het gat; daarbuiten blijft de huid vrij. Afgelezen op een beeld van het lichaam langs c.
LAP = [(-20, 66), (-6, 64), (4, 60), (14, 55), (26, 47), (38, 36), (49, 26), (56, 13), (60, 0), (62, -16), (62, -34), (60, -50), (58, -64), (52, -75), (38, -82), (24, -90),
       (8, -95), (-10, -92), (-28, -87), (-44, -80), (-56, -70), (-62, -54), (-66, -38), (-64, -20), (-62, -2), (-60, 16), (-58, 34), (-54, 47), (-44, 56), (-32, 62)]
NU, NV, U0, V0 = 32, 60, -0.120, -0.350          # raster: u = voor, v = omhoog


def P(d, u, v):
    return C * d + VOOR * u + OP * v


def _zacht(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


def ondergrond():
    """d(u, v): afstand langs c waar het lichaam begint, het gat dichtgerekend."""
    pad = os.path.join(HERE, "ondergrond.json")
    bron = os.path.join(HERE, "refs", "romp_tripo.json")
    if os.path.exists(bron):
        r = json.load(open(bron))
        boom = BVHTree.FromPolygons([Vector(v) for v in r["verts"]], [tuple(t) for t in r["tris"]])
        H = [[None] * NV for _ in range(NU)]
        for i in range(NU):
            for j in range(NV):
                u, v = U0 + i * STAP, V0 + j * STAP
                hit = boom.ray_cast(P(-0.05, u, v), C, 0.30)
                if hit[0] is not None and hit[1].dot(C) < 0:           # een vlak dat van ons af kijkt, is de binnenkant van de holle romp
                    H[i][j] = hit[0].dot(C)
        vast = [[H[i][j] is not None for j in range(NV)] for i in range(NU)]
        rij = [x for r_ in H for x in r_ if x is not None]
        g = sum(rij) / len(rij)
        H = [[x if x is not None else g for x in r_] for r_ in H]
        for ronde in range(700):
            for i in range(NU):
                for j in range(NV):
                    if not vast[i][j] or ronde > 690:
                        b = [H[k][l] for k, l in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= k < NU and 0 <= l < NV]
                        m = sum(b) / len(b)
                        H[i][j] = m if not vast[i][j] else min(H[i][j], 0.5 * H[i][j] + 0.5 * m)
        json.dump({"uitleg": "hoogteveld van de rechterschouder langs c (10_schouderbasis.ondergrond)", "H": [[round(x, 4) for x in r_] for r_ in H],
                   "vast": ["".join("1" if x else "0" for x in r_) for r_ in vast]}, open(pad, "w"))
    d = json.load(open(pad))
    return d["H"], d["vast"]


def build(ctx):
    kit = ctx.kit
    H, VAST = ondergrond()

    def hoogte(u, v):
        a = min(max((u - U0) / STAP, 0), NU - 1.001)
        b = min(max((v - V0) / STAP, 0), NV - 1.001)
        i, j = int(a), int(b)
        a, b = a - i, b - j
        return (H[i][j] * (1 - a) + H[i + 1][j] * a) * (1 - b) + (H[i][j + 1] * (1 - a) + H[i + 1][j + 1] * a) * b

    HOOGST = 0.0090

    def hoogste(u, v):                             # het verst uitstekende punt binnen 6 mm: voor platen over de resten aan de rand van het gat
        return min(hoogte(u + a, v + b) for a in (-0.006, 0, 0.006) for b in (-0.006, 0, 0.006))

    def op_lijf(u, v, los=0.004, ruimte=True, veld=None):
        hoogte_ = veld or hoogte
        # v7b: onder in de oksel komt de kooi bij 60 graden zwaaien tot op 6 mm van het lichaam: daar ligt alles 2 mm lager. Aan de
        # achterrand, waar het hoogteveld onder de huid duikt, juist 2 mm hoger.
        diep = _zacht((-0.045 - v) / 0.025)
        los += -0.0022 * diep + 0.0020 * (1 - diep) * _zacht((-0.046 - u) / 0.010)
        d = hoogte_(u, v) - HOOGST                  # eerst de plek van de bovenste laag; elke laag eronder ligt daarna even ver dieper
        e = 0.006
        n = (P(hoogte_(u + e, v) - hoogte_(u - e, v), 2 * e, 0).cross(P(hoogte_(u, v + e) - hoogte_(u, v - e), 0, 2 * e))).normalized()
        if n.dot(C) > 0:
            n = -n
        p = P(d, u, v)
        for _ in range(12):
            if ruimte and v < 0.02 and p.length < 0.0930:
                p = p + C * 0.0010
        if p.length < 0.0835:                      # nooit binnen de schil van de kooi
            p = p.normalized() * 0.0835
        return p + C * (HOOGST - los), n

    b = s.Bak(ctx, "10_")

    # --- grondplaat: leren lap onder, plaatijzer erop ---
    lijn_lap = s.gladde_lijn([(u / 1000, v / 1000, 0) for u, v in LAP], 5, True)

    def vorm(k, n=None):
        q = lijn_lap if n is None else [lijn_lap[int(i * len(lijn_lap) / n)] for i in range(n)]
        return [(MU + (p.x - MU) * k + 0.0007 * math.sin(i * 1.3), MV + (p.y - MV) * k + 0.0007 * math.cos(i * 1.9)) for i, p in enumerate(q)]
    b.bij("leren_lap", BOT, s.schaal("lap", vorm(1.0), [], lambda u, v: op_lijf(u, v, 0.0052 + 0.0018 * math.exp(-((u + 0.020) / 0.012) ** 2 - ((v + 0.083) / 0.007) ** 2)), 0.0022, "leer_oud", 0.008, 0.0008, 0.0010))
    vlak = vorm(0.86)
    # het plaatijzer in drie banen die over elkaar liggen, met een kier en ongelijke randen
    for k, (h0, h1, los, mat) in enumerate(((-35, 100, 0.0074, "roest_staal"), (95, 205, 0.0086, "roest_zwaar"), (200, 330, 0.0074, "roest_staal"))):
        n = 22
        buiten = []
        for i in range(n + 1):
            h = math.radians(h0 + (h1 - h0) * i / n)
            kk = min(vlak, key=lambda q: abs((math.atan2(q[1] - MV, q[0] - MU) - h + math.pi) % math.tau - math.pi))
            buiten.append((kk[0] + 0.0014 * math.sin(i * 2.3), kk[1] + 0.0014 * math.cos(i * 1.7)))
        binnen = [(0.004 + math.cos(math.radians(h1 + (h0 - h1) * i / 12)) * 0.030, -0.004 + math.sin(math.radians(h1 + (h0 - h1) * i / 12)) * 0.030) for i in range(13)]
        rand_ = [q for i, q in enumerate(buiten) if i == 0 or (V2(q) - V2(buiten[i - 1])).length > 1e-4] + binnen
        gaten = []
        if k == 2:
            gaten = [s.rondje(-0.024, -0.066, 0.0042), s.rondje(-0.010, -0.069, 0.0042), s.rondje(0.004, -0.070, 0.0042)]
        b.bij(f"grondplaat_{k + 1}", BOT, s.schaal("gp", rand_, gaten, lambda u, v, los=los: op_lijf(u, v, los), 0.0022, mat, 0.008, 0.0007, 0.0009))
        for i in range(1, n, 3):
            u, v = buiten[i]
            u, v = MU + (u - MU) * 0.93, MV + (v - MV) * 0.93
            p, nn = op_lijf(u, v, los + 0.002)
            b.bij("grondplaat_nagels", BOT, s.bout("n", p, nn, 0.0034 if i % 2 else 0.0028, "roest_zwaar" if i % 4 else "messing_dof", "bol", i % 6 == 1))
    # rijgnagels in het leer
    for i, (u, v) in enumerate(vorm(0.955, 40)):
        if i % 11 != 7:
            p, nn = op_lijf(u, v, 0.0070)
            b.bij("leer_nagels", BOT, s.bout("l", p, nn, 0.0022, "messing_dof", "bol", False))

    # v7b: geen uitwijkruimte meer voor het basisraam: gemeten in 14 standen blijft de arm overal minstens 6 mm boven het lichaam, en wat
    # daarvoor naar binnen geduwd werd, liet de rand van het gat open. tools/lichaam_check.py en pose_check.py bewaken het.
    # wangplaten voor en achter: klemmen de lap op de rand van het armsgat, waar de kraagbeugels hun kracht kwijt moeten
    for nm, u0, v0, ru, rv in (("voor", 0.0555, 0.0025, 0.0105, 0.0180), ("achter", -0.0630, -0.0010, 0.0115, 0.0170)):
        b.bij("wangplaten", BOT, s.schaal("wp", s.rondje(u0, v0, ru, 36, rv), [], lambda u, v: op_lijf(u, v, 0.0082, True, hoogste), 0.0028, "roest_staal" if nm == "voor" else "roest_zwaar", 0.005, 0.0008, 0.0006))
        for x, y in ((0.0, 0.72), (0.0, -0.72)):
            p, nn = op_lijf(u0 + x * ru, v0 + y * rv, 0.0108, True, hoogste)
            b.bij("grondplaat_nagels", BOT, s.bout("w", p, nn, 0.0032, "roest_zwaar", "bol", False))

    # --- kraagring: brede smeedijzeren ring om c, vlak voor de grondplaat ---
    C2 = (C + Vector((-0.17, 0, 0))).normalized()           # weg van de armas, zodat het basisraam er bij 60 graden zwaaien langs kan
    OP2 = (OP - C2 * OP.dot(C2)).normalized()
    VOOR2 = OP2.cross(C2) if OP2.cross(C2).dot(VOOR) > 0 else C2.cross(OP2)

    def ring(h, r, d):
        t = math.radians(h)
        return C2 * d + (OP2 * math.cos(t) + VOOR2 * math.sin(t)) * r
    n = 40
    b.bij("kraagring", BOT, s.lat("kr", [ring(360 * i / n, 0.0682, 0.0530) for i in range(n)],
                                  [(ring(360 * i / n, 0.0682, 0.0530)).normalized() for i in range(n)], lambda t: 0.021 + 0.0015 * math.sin(t * 40),
                                  0.0050, "roest_staal", 2, 0.0006, 0.0005, 0.0012, dicht=True))
    b.bij("kraagring_binnen", BOT, s.draai("kb", [(0.0605, 0.0595), (0.0605, 0.0645), (0.0690, 0.0625), (0.0690, 0.0575)], (0, 0, 0), C2, "roest_zwaar", 64, True, 0.0004))
    for i, h in enumerate((14, 52, 83, 121, 149, 186, 222, 251, 290, 331)):
        p = ring(h, 0.0682, 0.0530)
        b.bij("kraagring_bouten", BOT, s.bout("kb", p + p.normalized() * 0.005, p, 0.0044 if i % 3 else 0.0052, "roest_zwaar", "zes" if i % 4 else "plat"))
    # beugels van de ring naar de grondplaat
    for i, (h, u, v) in enumerate(((44, 0.032, 0.026), (78, 0.0570, 0.003), (112, 0.049, -0.038), (250, -0.053, -0.030), (280, -0.0625, 0.000), (304, -0.050, 0.019))):
        wang = abs(u) > 0.055
        p2, n2 = op_lijf(u, v, 0.0122 if wang else 0.0098, True, hoogste if wang else None)
        p0 = ring(h, 0.0625, 0.0610)
        p1 = p0.lerp(p2, 0.55) + p0.normalized() * -0.003
        b.bij("kraagbeugels", BOT, s.lat("bg", [p0, p1, p2, p2 + (p2 - p1).normalized() * 0.010], [p0.normalized() * -1, n2, n2, n2], 0.011 + 0.002 * (i % 2), 0.0034, "roest_zwaar" if i % 3 else "roest_staal", 5))
        b.bij("kraagbeugel_bouten", BOT, s.bout("bb", p2 + (p2 - p1).normalized() * 0.004 + n2 * 0.0034, n2, 0.0036, "roest_staal", "zes"))
    b.bij("nek", BOT, s.draai("nk", [(0.050, 0.0150), (0.058, 0.0150), (0.0585, 0.0160), (0.062, 0.0160), (0.0625, 0.0150), (0.074, 0.0155), (0.080, 0.026), (0.086, 0.034), (0.100, 0.036)], (0, 0, 0), C, "staal_grijs", 40))

    # --- naaf: stapel schijven binnen r 56,5 ---
    def bol(d, minus=0.0):
        return math.sqrt(max(0.0560 ** 2 - d * d, 0)) - minus
    prof = [(-0.0520, 0.0)]
    for d0, d1, r_ in ((-0.0520, -0.0440, 0.0160), (-0.0440, -0.0370, 0.0270), (-0.0370, -0.0350, 0.0220), (-0.0350, -0.0260, 0.0355), (-0.0260, -0.0230, 0.0290), (-0.0230, -0.0120, 0.0430), (-0.0120, -0.0090, 0.0360),
                       (-0.0090, 0.0050, 0.0460), (0.0050, 0.0085, 0.0380), (0.0085, 0.0180, 0.0430), (0.0180, 0.0215, 0.0330), (0.0215, 0.0320, 0.0370), (0.0320, 0.0350, 0.0240), (0.0350, 0.0440, 0.0260), (0.0440, 0.0520, 0.0160)):
        prof += [(d0, r_ - 0.0012), (d0 + 0.0010, r_), (d1 - 0.0010, r_), (d1, r_ - 0.0012)]
    prof += [(0.0520, 0.0)]
    b.bij("naaf", BOT, s.draai("naaf", prof, (0, 0, 0), C, "vet_staal", 72))
    for d, tanden, mat, diep in ((0.0068, 26, "messing_dof", 0.0060), (-0.0105, 24, "roest_staal", 0.0055), (-0.0245, 20, "roest_zwaar", 0.0050), (0.0198, 22, "roest_staal", 0.0050), (0.0335, 16, "roest_zwaar", 0.0045)):
        r1 = bol(abs(d) + 0.0020) - 0.0070
        lus = []
        for i in range(tanden):
            for f, r_ in ((0.0, r1 - diep), (0.34, r1 - diep), (0.46, r1), (0.86, r1)):
                h = math.tau * (i + f) / tanden
                if i == 5 and d > 0.03:
                    r_ = min(r_, r1 - 0.0030)
                lus.append((math.cos(h) * r_, math.sin(h) * r_))
        b.bij("tandkrans_%d" % tanden, BOT, s.plaat("tk", lus, [], C * (d - 0.0018), OP, C.cross(OP), 0.0036, mat, 0.0004, 0.0002))
    # binnenkooi: gesmede banden over de trommels, in dezelfde taal als de buitenkooi, zodat de kast tot aan het lijf doorloopt
    def meridiaan(h, d, r_):
        t = math.radians(h)
        return C * d + (OP * math.cos(t) + VOOR * math.sin(t)) * math.sqrt(max(r_ * r_ - d * d, 1e-6))
    for i, (h, br, mat) in enumerate(((16, 0.0160, "roest_staal"), (47, 0.0130, "roest_zwaar"), (77, 0.0190, "roest_staal"), (106, 0.0120, "roest_zwaar"), (134, 0.0160, "roest_staal"), (180, 0.0150, "roest_zwaar"), (228, 0.0150, "roest_staal"), (258, 0.0180, "roest_staal"), (290, 0.0130, "roest_zwaar"), (322, 0.0160, "roest_staal"))):
        pts = [meridiaan(h + 4 * math.sin(k * 0.5 + i), -0.036 + 0.082 * k / 8, 0.0515) for k in range(9)]
        b.bij(f"binnenband_{i + 1}", BOT, s.lat("bi", pts, [p.normalized() for p in pts], lambda t, br=br: br * (0.80 + 0.35 * math.sin(math.pi * t)), 0.0040, mat, 3, 0.0004))
        for k, r_ in ((1, 0.0036), (4, 0.0044 if i % 2 else 0.0032), (7, 0.0036)):
            b.bij("binnenband_koppen", BOT, s.bout("bk", pts[k] + pts[k].normalized() * 0.0032, pts[k], r_, "roest_zwaar" if (i + k) % 3 else "staal_grijs", "bol", False, 0.0010))
    # gebogen platen tussen de banden, voor en achter: zo leest de naaf als het binnenwerk van de kast en niet als een bol
    def op_naaf(x, y):
        h = x / 0.0500
        d = min(max(y, -0.040), 0.047)
        p = meridiaan(math.degrees(h), d, 0.0490)
        return p, p.normalized()
    for k, (h0, h1, mat) in enumerate(((56, 121, "roest_staal"), (240, 302, "roest_zwaar"), (150, 214, "roest_staal"))):
        x0, x1 = math.radians(h0) * 0.05, math.radians(h1) * 0.05
        L = x1 - x0
        om = [(x0 + 0.004, -0.031), (x0 + L * 0.42, -0.034), (x1 - 0.007, -0.030), (x1, -0.012), (x1 - 0.002, 0.020), (x1 - 0.006, 0.041), (x0 + L * 0.5, 0.044), (x0 + 0.003, 0.040), (x0, 0.010)]
        om = [(a[0] + (b_[0] - a[0]) * f / 4, a[1] + (b_[1] - a[1]) * f / 4) for a, b_ in zip(om, om[1:] + om[:1]) for f in range(4)]
        ga = [s.rechthoek(x0 + L * 0.16, -0.021, x0 + L * 0.40, 0.008, 0.003), s.rechthoek(x0 + L * 0.58, -0.014, x0 + L * 0.82, 0.024, 0.003), s.rondje(x0 + L * 0.27, 0.026, 0.0052)]
        b.bij(f"naafplaat_{k + 1}", BOT, s.schaal("np", om, ga, op_naaf, 0.0018, "vet_staal" if k < 2 else mat, 0.006, 0.0006, 0.0005))
        for x, y in ((0.10, -0.026), (0.49, -0.026), (0.88, -0.022), (0.49, 0.030), (0.90, 0.034), (0.10, 0.034), (0.49, 0.002)):
            p, nn = op_naaf(x0 + L * x, y)
            b.bij("binnenband_koppen", BOT, s.bout("bk", p + nn * 0.0016, nn, 0.0032, "roest_zwaar" if x < 0.8 else "staal_grijs", "bol", False, 0.0012))
    for i, h in enumerate((45, 90, 135, 228, 272)):              # zuigertjes in de openingen
        a_, z_ = meridiaan(h, -0.030, 0.0480), meridiaan(h, 0.034, 0.0480)
        L = (z_ - a_).length
        b.bij("naaf_zuigers", BOT, s.buis("nz", [a_, z_], [(0, 0.0036), (0.006, 0.0036), (0.006, 0.0026), (L * 0.4, 0.0026), (L * 0.4, 0.0044), (L * 0.85, 0.0044), (L * 0.85, 0.0034)], "koper_roest" if i % 2 else "staal_grijs", 14, 0))
    for h in (0, 90, 180, 270):
        t = math.radians(h + 20)
        b.bij("binnenband_ring", BOT, s.bout("br", C * -0.0440 + (OP * math.cos(t) + VOOR * math.sin(t)) * 0.016, -C, 0.0040, "roest_zwaar"))

    # --- dak: twee beugels over de kooi, met de haak en een knoop van leidingen ---
    lat_uit = (armkit.kap_k() - OP * armkit.kap_k().dot(OP)).normalized()

    def dak(a, zij, r=0.0842):
        """a: graden vanaf 'omhoog' naar buiten; zij: meters naar voren."""
        t = math.radians(a)
        q = (OP * math.cos(t) + lat_uit * math.sin(t))
        q = (q + VOOR * (zij / r)).normalized()
        return q * r
    for k, (zij, a0, a1, br) in enumerate(((0.027, -50, 5, 0.014), (-0.024, -48, 3, 0.013))):
        n = 9
        pts = [dak(a0 + (a1 - a0) * i / n, zij * (1.25 - 0.4 * i / n)) for i in range(n + 1)]
        # v7b: de beugel loopt door tot op de grondplaat en staat daar op een voet met een bout
        fu, fv = ((0.027, 0.041), (-0.030, 0.049))[k]
        f1, fn = op_lijf(fu, fv, 0.0102)
        f0, _ = op_lijf(fu, fv - 0.011, 0.0102)
        b.bij(f"dakbeugel_{k + 1}", BOT, s.lat("db", [f0, f1] + pts, [fn, (fn + pts[0].normalized()).normalized()] + [p.normalized() for p in pts], br, 0.0048, "roest_staal", 3, 0.0005))
        b.bij("dak_bouten", BOT, s.bout("d", f0.lerp(f1, 0.35) + fn * 0.0046, fn, 0.0040, "roest_zwaar", "zes"))
        for i in (1, 5, 9):
            p = pts[i]
            b.bij("dak_bouten", BOT, s.bout("d", p + p.normalized() * 0.0046, p, 0.0042, "roest_zwaar", "zes" if i != 5 else "bol"))
    pts = [dak(-15, z) for z in (-0.034, -0.012, 0.012, 0.036)]
    b.bij("dak_dwars", BOT, s.lat("dd", [p + p.normalized() * 0.0046 for p in pts], [p.normalized() for p in pts], 0.018, 0.0042, "roest_zwaar", 4, 0.0005))
    # haak: een gebogen staaf van 9 mm op twee sokken, schuin over het dak
    ri = (VOOR * 0.55 + lat_uit * 0.83).normalized()
    m = dak(-17, 0.001, 0.0940)
    voet = [m - ri * 0.0205, m + ri * 0.0205]
    boog = [voet[0], voet[0] + OP * 0.020] + [m + OP * (0.024 + 0.0205 * math.sin(h)) - ri * 0.0205 * math.cos(h) for h in (0.5, 1.05, 1.57, 2.09, 2.64)] + [voet[1] + OP * 0.020, voet[1]]
    b.bij("haak", BOT, s.buis("hk", boog, 0.0046, "staal_grijs", 20, 6, 0.0003))
    for q in voet:
        b.bij("haak_sokken", BOT, s.draai("hs", [(-0.006, 0.0), (-0.006, 0.0085), (0.002, 0.0090), (0.0035, 0.0078), (0.010, 0.0072), (0.0115, 0.0060), (0.0115, 0)], q, OP, "roest_staal", 24, False, 0.0003))
        b.bij("haak_sokken", BOT, s.bout("hb", q + VOOR * 0.0075 + OP * 0.004, VOOR, 0.0026, "roest_zwaar", "bol", False))
    # leidingen en ellebogen rond de haak: van de grondplaat, over het dak, en terug
    r = 0.0915
    knoop = [([(-46, 0.040), (-28, 0.046), (-10, 0.034), (-2, 0.020), (0, 0.012)], 0.0050, "koper_roest"),
             ([(-46, -0.036), (-26, -0.044), (-8, -0.036), (-1, -0.022)], 0.0056, "roest_staal"),
             ([(-47, 0.012), (-34, 0.016), (-24, 0.004), (-23, -0.014), (-32, -0.024), (-46, -0.020)], 0.0048, "roest_zwaar"),
             ([(-16, -0.010), (-6, -0.018), (1, -0.008), (2, 0.006), (-4, 0.016)], 0.0042, "messing_dof")]
    VOETEN = ([(0, (0.041, 0.021))], [(0, (-0.047, 0.038))], [(0, (0.010, 0.046)), (1, (-0.011, 0.051))], [])
    for i, (w, dikte, mat) in enumerate(knoop):
        pts = [dak(a, z, r + 0.0022 * (j % 2)) for j, (a, z) in enumerate(w)]
        for kant, (fu, fv) in VOETEN[i]:                     # v7b: elke leiding die naar de romp loopt, eindigt in een flens op de grondplaat
            q, qn = op_lijf(fu, fv, 0.0095)
            pts = [q, q + qn * 0.010] + pts if kant == 0 else pts + [q + qn * 0.010, q]
            b.bij("dakleiding_flenzen", BOT, s.draai("df", [(-0.003, 0), (-0.003, dikte * 2.0), (0.0018, dikte * 2.0), (0.0026, dikte * 1.6), (0.0075, dikte * 1.45), (0.0085, dikte * 1.2), (0.0085, 0)], q, qn, mat, 24))
        lang = sum((q - p).length for p, q in zip(pts, pts[1:]))
        prof = [(0, dikte)]
        for f in (0.12, 0.45, 0.80):
            q = lang * f
            prof += [(q, dikte), (q, dikte * 1.38), (q + 0.006, dikte * 1.38), (q + 0.006, dikte)]
        b.bij(f"dakleiding_{i + 1}", BOT, s.buis("dl", pts, prof, mat, 18, 8, 0.0002))

    # --- slang naar de batterij: over de flank naar beneden (volgt de slang van het lichaam) ---
    W = armkit.WERELD_NAAR_BOUW
    baan = [Vector(q) for q in ((-0.145, 0.020, 1.350), (-0.1430, 0.012, 1.320), (-0.140, 0.005, 1.290), (-0.143, 0.001, 1.260), (-0.139, 0.0005, 1.230), (-0.133, 0.001, 1.200),
                                (-0.131, -0.001, 1.170), (-0.137, -0.004, 1.140), (-0.146, -0.002, 1.110), (-0.152, -0.002, 1.088))]
    pts = [W @ q for q in baan]
    # v7b: de slang komt voor onder de lap uit, naast de flankstrook, waar de hangende arm de meeste ruimte laat
    pts[:3] = [op_lijf(u, v, h)[0] for u, v, h in ((0.0400, -0.082, 0.0070), (0.0420, -0.098, 0.0100), (0.0450, -0.122, 0.0095), (0.0430, -0.138, 0.0095), (0.0330, -0.157, 0.0100))]
    b.bij("slangklemmen", BOT, s.draai("sm", [(-0.004, 0), (-0.004, 0.0081), (0.0050, 0.0081), (0.0060, 0.0074), (0.0060, 0)], pts[0].lerp(pts[1], 0.25), pts[1] - pts[0], "roest_zwaar", 24))
    lang = sum((q - p).length for p, q in zip(pts, pts[1:]))
    prof, q, i = [(0, 0.0072)], 0.014, 0
    while q < lang - 0.004:                                  # ribbels van 3 mm
        prof += [(q, 0.0058), (q + 0.0008, 0.0070), (q + 0.0022, 0.0070), (q + 0.0030, 0.0058)]
        q += 0.0034
    b.bij("batterijslang", BOT, s.buis("bs", pts, prof, "rubber_oud", 16, 10, 0.0, 0.004))
    lijn = s.gladde_lijn(pts, 10)
    for f in (0.27, 0.52, 0.82):
        i = int(len(lijn) * f)
        t = lijn[i + 1] - lijn[i]
        b.bij("slangklemmen", BOT, s.draai("sk", [(-0.006, 0.0066), (-0.006, 0.0082), (0.006, 0.0082), (0.006, 0.0066)], lijn[i], t, "roest_zwaar", 24, True, 0.0002))
    # herstelstrook van leer over de naad in de flank, met krammen
    lap = s.gladde_lijn([(0.010, -0.074), (0.010, -0.110), (0.006, -0.150), (0.006, -0.190), (0.004, -0.245), (0.001, -0.300), (0.002, -0.338)], 6)
    omtrek = [(p.x + (0.020 - 0.006 * i / len(lap) + 0.004 * max(0, 1 - i / 10)) + 0.0015 * math.sin(i * 1.9), p.y) for i, p in enumerate([Vector((*q, 0)) if len(q) == 2 else q for q in lap])]
    omtrek += [(p.x - (0.019 - 0.005 * i / len(lap) + 0.022 * max(0, 1 - i / 14) ** 0.7) + 0.0015 * math.sin(i * 2.7), p.y) for i, p in reversed(list(enumerate(lap)))]
    def strook(u, v):                              # achter de naad vlak op het lijf (daar scheert de hangende arm langs), ervoor hoger, over de rand van de naad
        laag = 0.0026 * _zacht((v + 0.150) / 0.020) + 0.0038 * math.exp(-((u + 0.002) / 0.010) ** 2 - ((v + 0.118) / 0.010) ** 2)
        return op_lijf(u, v, 0.0054 - laag * _zacht((0.018 - u) / 0.008), v > -0.150)
    b.bij("flankstrook", BOT, s.schaal("fs", omtrek, [], strook, 0.0014, "leer_oud", 0.008, 0.0006, 0.0008))
    # voering onder de strook: de strook duikt bij v -0.118 onder de rand van de naad, en zonder voering kijk je daar in het lichaam
    b.bij("flankstrook", BOT, s.schaal("fv", s.rechthoek(-0.020, -0.152, 0.024, -0.094, 0.006), [], lambda u, v: op_lijf(u, v, -0.0045, v > -0.150), 0.0010, "leer_oud", 0.006, 0, 0.0004))
    for i, p in enumerate(lap[1:-1:2]):
        for z in (-1, 1):
            pp, nn = op_lijf(p.x + z * 0.0125 - (0.018 * max(0, 1 - i / 9) if z < 0 else 0), p.y, 0.0044 if z < 0 else 0.0062, p.y > -0.150)
            b.bij("flank_nagels", BOT, s.bout("fn", pp, nn, 0.0022, "messing_dof", "bol", False))
    for nm, p, d, r_ in BUSSEN:
        p, d = Vector(p), Vector(d).normalized()
        b.bij("bussen", BOT, s.draai(nm, [(-0.005, 0.0), (-0.005, r_ * 1.5), (0.0015, r_ * 1.6), (0.0030, r_ * 1.35), (0.0075, r_ * 1.3), (0.0085, r_ * 1.12), (0.0085, 0)], p, d, "messing_dof", 22))
    b.klaar()
    kit.report(ctx.part)


def V2(q):
    return Vector((q[0], q[1]))


# (naam, voet, richting, straal): 50_kabels leest deze tabel. De schouderlus begint op het dak en loopt over het gewricht.
_v = (OP * 0.93 - VOOR * 0.42 - C * -0.05).normalized()
BUSSEN = [("bus_A", tuple(_v * 0.0890), tuple(OP * 0.45 - VOOR * 0.75 - C * 0.35), 0.0036)]
