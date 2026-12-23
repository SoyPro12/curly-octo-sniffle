"""De botten van Manny's rechterarm voor dit project. Gedeeld, net als kit.py: bouwers lezen dit en wijzigen het niet.

Elk object van de arm hangt star aan precies één bot. Dit bestand geeft de plaats van elk bot in de bouwruimte
(kaders.json, uitgerekend uit Manny's skelet) en zet het bot op het object.

  armkit.BOTTEN                  de namen: clavicle_r, upperarm_r, lowerarm_r, hand_r, de vier middenhandbotten
                                 en per vinger <vinger>_01_r, _02_r, _03_r (thumb, index, middle, ring, pinky)
  armkit.oorsprong(bot)          Vector: het gewricht van het bot in de bouwruimte
  armkit.lengte(bot)             afstand tot het volgende gewricht; voor <vinger>_03_r de lengte tot de vingertop
  armkit.seg(bot)                Matrix van SEGMENTRUIMTE naar bouwruimte. Segmentruimte: oorsprong in het gewricht,
                                 +X langs het bot naar het volgende gewricht, Z de scharnieras, +Y de palmkant voor
                                 hand en vingers (daarheen kromt de vinger). Voor upperarm_r is de segmentruimte de
                                 bouwruimte zelf; voor lowerarm_r is ze alleen verschoven naar X 0.2777.
  armkit.put(objs, bot)          voor objecten die je in de segmentruimte van `bot` gebouwd hebt: zet ze op hun
                                 plaats in de bouwruimte en hang ze aan het bot. Roep daarna kit.adopt(objs) aan.
  armkit.tag(objs, bot)          voor objecten die je rechtstreeks in de bouwruimte gebouwd hebt (bovenarm,
                                 onderarm, schouderbasis): hang ze aan het bot, zonder ze te verplaatsen.
  armkit.flex(objs, "a,b")       alleen voor een kabel die over een gewricht loopt: ze volgt later beide botten.
  armkit.as_c(), armkit.kap_k()  de richting van het schoudergewricht naar de romp (c) en de as van de kooikap (k)
  armkit.langs_c(d, r, deg)      punt op afstand d langs c, straal r van die as, hoek deg (0 = 'omhoog', 90 = voor)

Een object zonder ob["bone"] of ob["bones"] is een fout: tools/bot_check.py meldt het.
"""
import json
import math
import os

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
_K = json.load(open(os.path.join(HERE, "kaders.json"), encoding="utf-8"))
_P = json.load(open(os.path.join(HERE, "parts.json"), encoding="utf-8")) if os.path.exists(os.path.join(HERE, "parts.json")) else {}
_RZ = Matrix.Diagonal((-1.0, -1.0, 1.0, 1.0))
BOTTEN = list(_K["botten"])
OUDER = {n: b["ouder"] for n, b in _K["botten"].items()}
_G = {n: Matrix(b["G"]) for n, b in _K["botten"].items()}
_F = {n: Matrix(b["F"]) for n, b in _K["botten"].items()}
WERELD_NAAR_BOUW = Matrix(_K["wereld_naar_bouw"])


def G(bot):
    """Het bot in de bouwruimte, in Manny's eigen botassen (het bot wijst langs -X). Meestal wil je seg(bot)."""
    return _G[bot].copy()


def F(bot):
    """Het bot in Manny's rustpose, Blender-ruimte."""
    return _F[bot].copy()


def seg(bot):
    return _G[bot] @ _RZ


def oorsprong(bot):
    return _G[bot].translation.copy()


def lengte(bot):
    b = (_P.get("botten") or {}).get(bot, {})
    return b.get("lengte", b.get("lengte_tot_de_top"))


def _lijst(objs):
    return [objs] if hasattr(objs, "matrix_basis") else list(objs)


def tag(objs, bot):
    assert bot in _G, bot
    for ob in _lijst(objs):
        ob["bone"] = bot
    return objs


def put(objs, bot):
    m = seg(bot)
    for ob in _lijst(objs):
        ob.matrix_basis = m @ ob.matrix_basis
        ob["bone"] = bot
    return objs


def flex(objs, botten):
    for b in botten.split(","):
        assert b.strip() in _G, b
    for ob in _lijst(objs):
        ob["bones"] = botten
    return objs


def as_c():
    return _G["clavicle_r"].translation.normalized()


def kap_k():
    return -as_c()


def _basis_c():
    c = as_c()
    up = (WERELD_NAAR_BOUW.to_3x3() @ Vector((0, 0, 1)))
    e_up = (up - up.dot(c) * c).normalized()
    voor = WERELD_NAAR_BOUW.to_3x3() @ Vector((0, -1, 0))
    e_voor = e_up.cross(c)
    if e_voor.dot(voor) < 0:
        e_voor = -e_voor
    return c, e_up, e_voor


def langs_c(d, r=0.0, deg=0.0):
    c, e_up, e_voor = _basis_c()
    t = math.radians(deg)
    return c * d + (e_up * math.cos(t) + e_voor * math.sin(t)) * r


def naar_c():
    """Matrix die een object dat om +Z gebouwd is (een schijf, een cilinder langs Z) langs c zet, in de oorsprong."""
    c, e_up, e_voor = _basis_c()
    m = Matrix.Identity(4)
    m.col[0].xyz, m.col[1].xyz, m.col[2].xyz = e_up, c.cross(e_up), c
    return m
