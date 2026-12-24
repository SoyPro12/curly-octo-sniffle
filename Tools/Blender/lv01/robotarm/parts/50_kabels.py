"""v7: losse kabels en leidingen. A en B aan de bovenarm, C over de elleboog, D aan de onderarm, E over de pols.
Begin- en eindpunten komen uit de tabellen BUSSEN in 20_bovenarm.py en 30_onderarm.py."""
import importlib.util
import os

import armkit
import smeed as s
from mathutils import Vector

MAP = os.path.dirname(os.path.abspath(__file__))


def bussen(deel):
    sp = importlib.util.spec_from_file_location(deel, os.path.join(MAP, deel + ".py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return {n: (Vector(p), Vector(d).normalized(), r) for n, p, d, r in m.BUSSEN}


def build(ctx):
    kit = ctx.kit
    B = {**bussen("10_schouderbasis"), **bussen("20_bovenarm"), **bussen("30_onderarm")}
    b = s.Bak(ctx, "")

    def kabel(naam, bot, van, naar, via, mat, r, prof=None, amp=0.0004, klemmen=()):
        p0, d0, _ = B[van]
        p1, d1, _ = B[naar]
        pts = [p0 + d0 * 0.0055, p0 + d0 * 0.017] + [Vector(q) for q in via] + [p1 + d1 * 0.017, p1 + d1 * 0.0055]
        ob = s.buis(naam, pts, prof or r, mat, 16, 10, amp, 0.004)
        b.bij(naam, bot, ob)
        lijn = s.gladde_lijn(pts, 10)
        for f in klemmen:
            i = int(len(lijn) * f)
            b.bij(naam, bot, s.draai("k", [(-0.004, r - 0.0004), (-0.004, r + 0.0013), (0.004, r + 0.0013), (0.004, r - 0.0004)], lijn[i], lijn[i + 1] - lijn[i], "roest_zwaar", 18, True))
    U, OA = "upperarm_r", "lowerarm_r"
    kabel("A_schouderlus", "clavicle_r," + U, "bus_A", "bus_A_eind", [(-0.058, 0.092, -0.050), (-0.010, 0.112, -0.060), (0.050, 0.118, -0.064), (0.110, 0.106, -0.058), (0.160, 0.078, -0.046)], "koper_roest", 0.0036, klemmen=(0.3, 0.62))
    kabel("B_bovenarmhoepel", U, "bus_B", "bus_B_eind", [(0.108, 0.070, -0.040), (0.140, 0.075, -0.034), (0.170, 0.066, -0.022)], "roest_zwaar", 0.0029, klemmen=(0.5,))
    # C: zwarte ribbelslang achter de elleboog om
    prof, q = [(0, 0.0048)], 0.012
    while q < 0.300:
        prof += [(q, 0.0042), (q + 0.0007, 0.0050), (q + 0.0019, 0.0050), (q + 0.0026, 0.0042)]
        q += 0.0031
    kabel("C_elleboogslang", U + "," + OA, "bus_C", "bus_C_eind", [(0.255, 0.058, 0.026), (0.295, 0.070, 0.036), (0.350, 0.068, 0.044), (0.410, 0.055, 0.042), (0.455, 0.036, 0.034)], "rubber_oud", 0.0046, prof, 0.0, (0.36, 0.72))
    kabel("D_onderarmdraad", OA, "bus_D", "bus_D_eind", [(0.395, 0.046, -0.026), (0.430, 0.050, -0.032), (0.462, 0.040, -0.026)], "koper_roest", 0.0025, klemmen=(0.4,))
    # E: twee leidingen over de pols, van polsring A naar het handblok
    H = armkit.seg("hand_r")
    for i, (a, uit, z) in enumerate((((0.5265, -0.0215, -0.0070), (0.5470, -0.0300, -0.0100), (0.0310, -0.0190, -0.0060)), ((0.5265, 0.0150, -0.0165), (0.5480, 0.0220, -0.0245), (0.0320, -0.0090, -0.0215)))):
        a, uit, z = Vector(a), Vector(uit), H @ Vector(z)
        nm = f"E_polsleiding_{i + 1}"
        L = (uit - a).length + (z - uit).length
        b.bij(nm, OA + ",hand_r", s.buis(nm, [a - Vector((0.003, 0, 0)), uit, z], [(0, 0.0036), (0.006, 0.0036), (0.006, 0.0026), (L - 0.004, 0.0026), (L - 0.004, 0.0036), (L + 0.004, 0.0036)], "koper_roest" if i else "rubber_oud", 14, 10, 0.0002, 0.003))
    uit = b.klaar()
    for ob in uit:
        if ob.name.startswith("A_"):
            ob["flex_van"], ob["flex_tot"] = -0.0600, 0.1000
        if ob.name.startswith("C_"):
            ob["flex_van"], ob["flex_tot"] = 0.2450, 0.3300
        if ob.name.startswith("E_"):
            ob["flex_van"], ob["flex_tot"] = 0.5290, 0.5780
    kit.report(ctx.part)
