"""v7: de hand (hand_r) en de vingers, elk kootje een eigen object op zijn eigen bot.

Elk gewricht is een gaffel: het deel aan de polskant heeft twee wangen met een pen en koppen, het volgende deel een lip
ertussen. De knokkels worden naar de top kleiner (KNOKKEL). Een kootje: lip, hals, kraag, schacht met een klemringetje,
kraag, twee armen naar de wangen van het volgende gewricht. De middenhand is een blok met een handrugplaat en vier dikke
eerste leden die elk halverwege een dwarspen dragen, zodat de hand als een frame leest en niet als een hark.
"""
import math

import armkit
import smeed as s
from mathutils import Matrix, Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# straal van de knokkel, halve breedte van het geheel, halve dikte van de lip
KNOKKEL = {"01": (0.0106, 0.0096, 0.0044), "02": (0.0094, 0.0088, 0.0041), "03": (0.0083, 0.0080, 0.0037)}
DUIM = {"01": (0.0104, 0.0098, 0.0046), "02": (0.0104, 0.0094, 0.0044), "03": (0.0090, 0.0086, 0.0040)}
SCHACHT = {"01": 0.0070, "02": 0.0064, "03": 0.0060}
SPEL = 0.0004


def maat(f, i):
    return (DUIM if f == "thumb" else KNOKKEL)[i]


def gaffel(b, naam, bot, M, terug, R, B, lip, r_as, mat, tint):
    """Wangen, pen en koppen om de oorsprong van M (het volgende gewricht). terug: (punt, richting) waar de armen beginnen,
    in dezelfde ruimte als M (bouwruimte)."""
    o, z = M.translation, (M.to_3x3() @ Z).normalized()
    p0, _ = terug
    d = (o - p0)
    d = (d - z * d.dot(z))
    L = d.length
    d.normalize()
    w = z.cross(d)
    for e in (-1, 1):
        z0 = e * (lip + SPEL)
        dik = B - 0.0016 - lip - SPEL
        # een wang: ronde schijf met een arm terug naar de kraag
        n = 22
        a0 = math.acos(min(0.95, 0.0058 / R))
        om = [(math.cos(h) * R, math.sin(h) * R) for h in [-(math.pi - a0 * 0.92) + 2 * (math.pi - a0 * 0.92) * i / n for i in range(n + 1)]]
        om += [(-L - 0.0015, 0.0056), (-L - 0.0015, -0.0056)]
        op = o + z * (z0 if e > 0 else z0 - dik)
        b.bij(naam, bot, s.plaat("w", om, [], op, d, w, dik, mat, 0.0010, 0.0002))
        kop = o + z * e * (B - 0.0018)
        b.bij(naam, bot, s.draai("k", [(-0.0005, 0), (-0.0005, R * 0.74), (0.0008, R * 0.74), (0.0013, R * 0.64), (0.0013, R * 0.44), (0.0006, R * 0.40), (0.0006, R * 0.30), (0.0018, R * 0.26), (0.0018, 0)], kop, z * e, tint, 24, False))
    b.bij(naam, bot, s.buis("p", [o - z * (B - 0.001), o + z * (B - 0.001)], R * 0.30, "staal_grijs", 14, 0))


def lipstuk(b, naam, bot, M, R, lip, x_uit, r_uit, mat):
    """Lip in de oorsprong van M en een hals naar x_uit, waar de kraag begint."""
    o, z = M.translation, (M.to_3x3() @ Z).normalized()
    x = (M.to_3x3() @ X).normalized()
    b.bij(naam, bot, s.draai("l", [(-lip, R * 0.32), (-lip, R - 0.0016), (-lip + 0.0008, R - 0.0008), (lip - 0.0008, R - 0.0008), (lip, R - 0.0016), (lip, R * 0.32)], o, z, "vet_staal", 28, True))
    y = z.cross(x)
    h = min(R * 0.62, 0.0062)
    b.bij(naam, bot, s.plaat("h", [(R * 0.45, -h), (x_uit + 0.002, -h * 0.95), (x_uit + 0.002, h * 0.95), (R * 0.45, h)], [], o - z * (lip - 0.0002), x, y, 2 * (lip - 0.0002), mat, 0.0010, 0.0001))


def build(ctx):
    kit = ctx.kit
    b = s.Bak(ctx, "40_")
    H = armkit.seg("hand_r")

    def h(x, y, z):
        return H @ Vector((x, y, z))
    hx, hy, hz = (H.to_3x3() @ q for q in (X, Y, Z))
    HB = "hand_r"

    # ---------- pols: kogel, steel, polsring B ----------
    b.bij("polskogel", HB, s.draai("kg", [(-0.0120 * math.cos(q), 0.0120 * math.sin(q)) for q in [math.pi * i / 24 for i in range(25)]], h(0, 0, 0), hx, "vet_staal", 40))
    b.bij("polssteel", HB, s.buis("st", [h(0.010, 0, 0), h(0.026, -0.001, -0.001)], [(0, 0.0072), (0.006, 0.0072), (0.006, 0.0095), (0.012, 0.0095)], "staal_grijs", 26, 0))
    mb = h(0, -0.0030, -0.0025)
    b.bij("polsring_B", HB, s.draai("pb", [(0.0185, 0.0), (0.0185, 0.0160), (0.0192, 0.0184), (0.0205, 0.0192), (0.0222, 0.0192), (0.0230, 0.0180), (0.0285, 0.0178), (0.0293, 0.0190), (0.0310, 0.0190), (0.0322, 0.0180), (0.0322, 0.0)], mb, hx, "roest_staal", 48, False, 0.0005))
    for i, g in enumerate((15, 62, 118, 165, 214, 262, 318)):
        q = math.radians(g)
        e = hy * math.cos(q) + hz * math.sin(q)
        if 20 < g < 100:                                    # hier zit de duim
            continue
        b.bij("polsring_B_bouten", HB, s.bout("pq", mb + hx * 0.0258 + e * 0.0178, e, 0.0030, "roest_zwaar" if i % 3 else "messing_dof", "bol" if i % 2 else "zes", True, 0.0018))

    # ---------- middenhand ----------
    # blok achter de ring, daarna vier leden naar de eerste knokkels, met een dwarspen halverwege
    kern = [(-0.0150, -0.0190), (0.0085, -0.0175), (0.0110, 0.0), (0.0095, 0.0140), (-0.0030, 0.0185), (-0.0150, 0.0165)]
    b.bij("handblok", HB, s.plaat("hb", [(y, z) for y, z in kern], [], h(0.0310, 0, 0), hy, hz, 0.0100, "roest_staal", 0.0026, 0.0008))
    start = {"index": (0.0400, -0.0035, 0.0115), "middle": (0.0400, -0.0070, 0.0005), "ring": (0.0400, -0.0060, -0.0105), "pinky": (0.0385, -0.0010, -0.0180)}
    midden = {}
    for f, p in start.items():
        M = armkit.seg(f"{f}_01_r")
        R, B, lip = maat(f, "01") if f != "pinky" else (0.0088, 0.0084, 0.0040)
        a, o = h(*p), M.translation
        d = (o - a).normalized()
        eind = o - d * (R + 0.0008)
        L = (eind - a).length
        r = 0.0070 if f != "pinky" else 0.0058
        nm = f"eerste_lid_{f}"
        mat = {"index": "roest_staal", "middle": "staal_grijs", "ring": "roest_staal", "pinky": "roest_zwaar"}[f]
        b.bij(nm, HB, s.buis("el", [a - d * 0.005, eind], [(0, r + 0.0018), (0.0085, r + 0.0018), (0.0095, r), (L * 0.42, r), (L * 0.42 + 0.001, r + 0.0022), (L * 0.42 + 0.0065, r + 0.0022), (L * 0.42 + 0.0075, r - 0.0006), (L + 0.0002, r - 0.0006), (L + 0.0008, r + 0.0010), (L + 0.0040, r + 0.0014), (L + 0.0050, r + 0.0004)], mat, 26, 0, 0.0004))
        gaffel(b, nm, HB, M, (eind, d), R, B, lip, 0.003, "roest_staal" if f != "ring" else "roest_zwaar", "staal_grijs" if f != "middle" else "messing_dof")
        q = a + d * (L * 0.24)
        midden[f] = q
        # knokkel in de middenhand: een schijf met een bout, zoals de dubbele bollen op de referentie
        z = (M.to_3x3() @ Z).normalized()
        rug = -(M.to_3x3() @ Y).normalized()
        b.bij(nm, HB, s.draai("mk", [(-0.0085, 0), (-0.0085, 0.0058), (-0.0072, 0.0066), (-0.0060, 0.0090), (0.0060, 0.0090), (0.0072, 0.0066), (0.0085, 0.0058), (0.0085, 0)], q, z, mat, 28, False, 0.0003))
        b.bij("middenhand_bouten", HB, s.bout("mb", a + d * (L * 0.42 + 0.0035) + rug * (r + 0.0018), rug, 0.0028, "roest_zwaar", "bol", False))
    # dwarspen door de vier leden en een handrugplaat erachter
    b.bij("dwarspen", HB, s.buis("dp", [midden["index"] + hz * 0.0115, midden["middle"], midden["ring"], midden["pinky"] - hz * 0.0090], 0.0034, "staal_grijs", 16, 6))
    b.bij("handrugplaat", HB, s.schaal("hr", [(-0.0175, 0.0), (0.0165, 0.0), (0.0185, 0.012), (0.0150, 0.0255), (0.0060, 0.0290), (-0.0050, 0.0280), (-0.0150, 0.0235), (-0.0195, 0.011)],
                                       [s.rondje(-0.0065, 0.0140, 0.0034, 14, 0.0055), s.rondje(0.0055, 0.0140, 0.0034, 14, 0.0055)],
                                       lambda u, v: (h(0.0330 + v, -0.0170 - 0.0010 * math.cos(u * 90) + abs(u) * 0.16 - v * 0.03, u - 0.001), (-hy + hz * u * 9).normalized()), 0.0030, "roest_staal", 0.004, 0.0009, 0.0006))
    for u, v in ((-0.0135, 0.005), (0.0125, 0.005), (0.0115, 0.0215), (-0.0110, 0.0205), (-0.0005, 0.0050)):
        b.bij("middenhand_bouten", HB, s.bout("rb", h(0.0330 + v, -0.0170 - 0.0010 + abs(u) * 0.16 - v * 0.03 - 0.0030, u - 0.001), -hy, 0.0026, "roest_zwaar" if u else "messing_dof", "bol" if u > 0 else "zes"))

    # ---------- duimsteun ----------
    M = armkit.seg("thumb_01_r")
    R, B, lip = maat("thumb", "01")
    o = M.translation
    x1 = (M.to_3x3() @ X).normalized()
    z1 = (M.to_3x3() @ Z).normalized()
    van = h(0.0300, 0.0020, 0.0100)
    d = (o - van)
    d = (d - z1 * d.dot(z1)).normalized()
    # de wangen komen van de kant van het handblok: schuin van achter
    eind = o - x1 * (R + 0.001) * 0.2 + (van - o).normalized() * (R + 0.0005)
    b.bij("duimsteun", HB, s.buis("ds", [h(0.0330, -0.0010, 0.0050), eind + (eind - o).normalized() * 0.001, eind], [(0, 0.0078), (-0.004, 0.0072), (-0.0001, 0.0066)], "roest_staal", 24, 4, 0.0004))
    gaffel(b, "duimsteun", HB, M, (eind, d), R, B, lip, 0.003, "roest_staal", "staal_grijs")

    # ---------- kootjes ----------
    for f in ("thumb", "index", "middle", "ring"):
        for i, volg in (("01", "02"), ("02", "03"), ("03", None)):
            bot = f"{f}_{i}_r"
            M = armkit.seg(bot)
            x = (M.to_3x3() @ X).normalized()
            y = (M.to_3x3() @ Y).normalized()
            o = M.translation
            R, B, lip = maat(f, i)
            L = armkit.lengte(bot)
            r = SCHACHT[i] + (0.0010 if f == "thumb" else 0)
            mat = {"01": "roest_staal", "02": "roest_staal", "03": "roest_staal"}[i]
            if (f, i) in (("middle", "02"), ("index", "01"), ("ring", "03")):
                mat = "roest_zwaar"
            if (f, i) in (("ring", "01"), ("thumb", "02")):
                mat = "staal_grijs"
            x0 = R + 0.0009
            lipstuk(b, bot, bot, M, R, lip, x0, r, mat)
            if volg:
                M2 = armkit.seg(f"{f}_{volg}_r")
                R2, B2, lip2 = maat(f, volg)
                x1 = L - R2 - 0.0009
                a, z = o + x * x0, o + x * x1
                l = x1 - x0
                if l > 0.012:
                    prof = [(0, r + 0.0006), (0.0008, r + 0.0016), (0.0034, r + 0.0016), (0.0042, r), (l * 0.55, r - 0.0002), (l * 0.55 + 0.0006, r + 0.0010), (l * 0.55 + 0.0032, r + 0.0010), (l * 0.55 + 0.0038, r - 0.0006), (l - 0.0032, r - 0.0006), (l - 0.0024, r + 0.0010), (l, r + 0.0010)]
                else:
                    prof = [(0, r + 0.0004), (0.0008, r + 0.0014), (l * 0.55, r + 0.0012), (l * 0.6, r), (l, r)]
                b.bij(bot, bot, s.buis("s", [a, z], prof, mat, 26, 0, 0.0003))
                gaffel(b, bot, bot, M2, (z, x), R2, B2, lip2, 0.003, mat, "staal_grijs" if (f, i) != ("index", "02") else "messing_dof")
                if l > 0.012:
                    b.bij(bot, bot, s.bout("n", o + x * (x0 + l * 0.55 + 0.0019) - y * (r + 0.0006), -y, 0.0016, "roest_zwaar", "bol", False))
            else:
                top = L + 0.0010
                l = top - x0
                rt = r + 0.0008
                prof = [(0, r), (0.0008, r + 0.0014), (0.0044, r + 0.0014), (0.0050, r - 0.0002), (l * 0.40, r - 0.0002), (l * 0.40 + 0.0008, rt + 0.0004), (l * 0.40 + 0.0030, rt + 0.0004), (l * 0.40 + 0.0038, rt)]
                rest = l - (l * 0.40 + 0.0038) - rt
                prof += [(l * 0.40 + 0.0038 + max(rest, 0.001), rt)]
                s0 = prof[-1][0]
                prof += [(s0 + (l - s0) * math.sin(q), rt * math.cos(q)) for q in (0.35, 0.7, 1.0, 1.25, 1.42)]
                buig = y * 0.0022
                b.bij(bot, bot, s.buis("t", [o + x * x0, o + x * (x0 + l * 0.5) + buig * 0.1, o + x * top + buig], prof, mat, 26, 4, 0.0003, 0.002))
                b.bij(bot, bot, s.bout("n", o + x * (x0 + l * 0.62) - y * (rt - 0.0002), -y, 0.0017, "staal_grijs", "bol", False))

    # ---------- pinkstomp ----------
    M = armkit.seg("pinky_01_r")
    x, y, z = ((M.to_3x3() @ q).normalized() for q in (X, Y, Z))
    o = M.translation
    lipstuk(b, "pinkstomp", "pinky_01_r", M, 0.0088, 0.0040, 0.0096, 0.0055, "roest_zwaar")
    b.bij("pinkstomp", "pinky_01_r", s.buis("ps", [o + x * 0.0096, o + x * 0.0210], [(0, 0.0056), (0.001, 0.0066), (0.004, 0.0066), (0.005, 0.0054), (0.0095, 0.0052), (0.0100, 0.0038)], "roest_zwaar", 20, 0, 0.0009))
    for i in range(7):                                      # rafels van de breuk
        q = math.tau * i / 7
        e = y * math.cos(q) + z * math.sin(q)
        p = o + x * 0.0195 + e * 0.0044
        b.bij("pinkstomp", "pinky_01_r", s.draai("pr", [(0, 0.0014), (0.0022 + 0.0012 * (i % 3), 0.0)], p, x + e * 0.3, "roest_zwaar", 5))
    b.bij("pinkstomp", "pinky_01_r", s.buis("pd", [o + x * 0.018, o + x * 0.026 + y * 0.002, o + x * 0.030 + y * 0.007 + z * 0.002], 0.0008, "koper_roest", 8, 6))
    b.klaar()
    kit.report(ctx.part)
