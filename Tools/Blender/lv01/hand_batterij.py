"""LV01: de linkerhand op Manny's vingerbotten, en een hulpbot voor de batterij aan de riem.

Eén run vanuit een lege werkmap maakt alles (bpy 5.x, alleen Cycles op de CPU):

    python hand_batterij.py <personage_schort_v3.blend> <uitmap> [--werk <map>] [--naam personage_hand_v1] [--kopie <map>] [stappen]

De bron wordt alleen gelezen. Zonder stappen draaien ze allemaal, in deze volgorde:

    haal     leest wat nodig is uit de blend naar de werkmap, met een afdruk van alle objecten, botten en acties
    hand     vervormt de linkerhand en maakt haar gewichten
    bouw     zet punten, gewichten, het bot, de regel en de vier nieuwe acties in een nieuwe blend
    meten    leest die blend terug: wat is er veranderd, liggen de gewrichten op de botten, hoe vervormt de hand
    kast     de batterij, de slang en de rok van de schort in elke stand, zonder en met het hulpbot
    beelden  de bladen; één blad kan met beelden:naast, botten, standen, stoot of batterij
    bewaar   de blend in de uitmap, en met --kopie alles naar die map, teruggelezen op controlesom (beelden op hun beeldpunten)

DE HAND. In MODEL staat waar de gewrichten van het model liggen, afgelezen uit de plooien. Per vinger legt een rij matrices elk
kootje op het bot van Manny: de lengte volgt het bot, de dikte krijgt een vaste factor (DIKTE). De vervorming loopt uit over
OVERGANG onderarm. Punten, vlakken, UV en materialen houden hun volgorde. De gewichten zijn voor de hele hand nieuw, hoogstens
MEEST botten per punt.
Nieuwe acties: ST_vuist_l, ST_hand_open_l, ST_greep_l (steel van 3 cm) en ST_stoot_links_vuist.

DE BATTERIJ. Nieuw bladbot LV01_batterij onder pelvis, kop op (-0.121, -0.087, 1.096) m. Het bot heeft in de blend een driver,
geen keyframes. De regel:

    buiging = 2 * atan2(q.z, q.w) in graden, q = lokale draaiing van thigh_r tegenover zijn ruststand, met w >= 0
    f       = clamp((buiging - 50) / 40, 0, 1)
    hoek    = f * 35,98 graden om as (0.0881, 0.6137, -0.7846) door de kop van het bot
    schuif  = f * (-33.3, 54.4, 12.1) mm

As en schuif staan in de assen van het personage in rust (x = zijn links, y = naar achteren, z = omhoog) en draaien mee met pelvis.
In de assen van het bot zelf is het een draaiing om zijn x-as en een schuif van f * (20.96, -46.04, 40.69) mm. De kast schuift dus
langs de riem naar achteren, kantelt en zwaait van de dij weg. Onder 50 graden buiging beweegt er niets, vanaf 90 graden staat hij stil.

In Unreal hoort de driver niet bij de export: maak de regel daar na (Control Rig of een Transform Bone in de AnimGraph na de rest van de
houding). q is de lokale draaiing van thigh_r maal de omgekeerde van die in de referentiehouding, met de referentie links:
inverse(referentie) * nu. Blender en Unreal hebben een andere draairichting; controleer het teken van buiging en hoek met een hurkzit.
De getallen staan ook in cijfers.json onder "batterijbot".
"""
import json
import math
import os
import sys

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HIER)
import lichaam_batterij as L  # noqa: E402
import lichaam_rig as R  # noqa: E402

E, glad = L.eenheid, R.glad
REFS = "/mnt/project-files/personage-lv01/"
LIJF = "LV01_T_lichaam"


class Paden:
    def __init__(self, bron, uit, werk=None, naam="personage_hand_v1"):
        self.bron, self.uit = os.path.abspath(bron), os.path.abspath(uit)
        self.werk, self.beelden = os.path.abspath(werk or os.path.join(self.uit, "werk")), os.path.join(self.uit, "beelden")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)
        self.blend, self.werkblend = os.path.join(self.uit, naam + ".blend"), os.path.join(self.werk, naam + ".blend")

    def w(self, naam):
        return os.path.join(self.werk, naam)

    def lees(self, naam):
        return dict(np.load(self.w(naam + ".npz")))

    def cijfers(self, **deel):
        f = os.path.join(self.uit, "cijfers.json")
        c = json.load(open(f)) if os.path.exists(f) else {}
        c.update(deel)
        json.dump(c, open(f, "w"), indent=1, ensure_ascii=False)


# ================================================================ de hand: afgelezen plekken

VINGERS = ("thumb", "index", "middle", "ring", "pinky")
# Het kader van de hand van het model: rijen = naar de pink, naar de handpalm, naar de arm; oorsprong in de kop van hand_l.
KADER = np.array([[0.57314018, 0.62917584, -0.52502199], [-0.72888362, 0.09862384, -0.67749687], [-0.37448498, 0.77098061, 0.51512125]])
# Per vinger, in dat kader: een punt op de hartlijn, de richting naar de top, en hoe ver van de top (m) de twee buitenste gewrichten
# en de knokkel liggen. Afgelezen uit de rimpels boven op de vinger en de plooien eronder; rol = zoveel graden is de nagel naar de duimkant gedraaid.
MODEL = {
    "thumb": dict(c=(-0.0655, 0.0405, -0.0854), as_=(-0.499, 0.346, -0.795), s=(0.076, 0.040), rol=-20, dors=(-1, 0, 0.35)),
    "index": dict(c=(-0.0278, 0.0103, -0.1548), as_=(-0.030, 0.260, -0.965), s=(0.114, 0.067, 0.036), rol=12, dors=(0, -1, 0)),
    "middle": dict(c=(0.0089, 0.0038, -0.1618), as_=(0.051, 0.185, -0.981), s=(0.128, 0.074, 0.039), rol=8, dors=(0, -1, 0)),
    "ring": dict(c=(0.0424, 0.0022, -0.1538), as_=(0.147, 0.209, -0.967), s=(0.121, 0.070, 0.036), rol=5, dors=(0, -1, 0)),
    "pinky": dict(c=(0.0711, 0.0023, -0.1231), as_=(0.382, 0.098, -0.919), s=(0.093, 0.056, 0.030), rol=0, dors=(0, -1, 0)),
}
KNOKKEL_DIEP = 0.013  # zoveel onder de huid boven op de hand ligt het draaipunt van een knokkel (bij Manny 9 tot 12 mm, op zijn kleinere hand)
OVERGANG = 0.058  # over zoveel onderarm loopt de vervorming uit; de grens is 6 cm
DIKTE = 0.82  # dikte van de vingers tegenover het model: gelijk aan hoeveel de vingers gemiddeld korter worden


def ketens(namen):
    """Per vinger de botten van de middenhand (bij de duim zijn eerste kootje) naar buiten."""
    return {v: [namen.index(n + "_l") for n in ([v + "_metacarpal"] if v != "thumb" else []) + [f"{v}_0{i}" for i in (1, 2, 3)]] for v in VINGERS}


def draai(as_, hoek):
    return R.rot(as_, math.degrees(hoek))


def manny_hand(p):
    """Plek van elk gewricht en de vingertop, en per bot de buigas; de top komt van Manny's eigen mesh, want een bot in Unreal heeft geen einde."""
    s, m = p.lees("skelet"), p.lees("manny")
    namen, M0 = s["namen"].tolist(), s["M0"]
    zwaar = m["bot"][np.arange(len(m["v"])), m["gew"].argmax(1)]
    uit = {}
    for v, k in ketens(namen).items():
        J = M0[k, :3, 3]
        q, a = m["v"][zwaar == k[-1]], E(J[-1] - J[-2])
        for _ in range(5):
            t = (q - J[-1]) @ a
            top = q[t > t.max() - 0.0015].mean(0)
            a = E(top - J[-1])
        uit[v] = dict(bot=k, J=np.vstack([J, top]), buig=M0[k, :3, 2])
    return uit, namen, M0


def stap_haal(p):
    """Lichaam, Manny, batterij, robotarm, schort, skelet en alle standen uit de blend, en een vingerafdruk van alles zoals het was."""
    import bpy
    from samen_arm import gewichten_van

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    sk = bpy.data.objects["Armature"]
    namen = [b.name for b in sk.data.bones]

    def neem(o):
        me = o.data
        me.calc_loop_triangles()
        M = np.array(o.matrix_world)
        v = L._haal(me.vertices, "co", 3, np.float32).astype(float) @ M[:3, :3].T + M[:3, 3]
        b, g = gewichten_van(o, namen)
        bb, gg = np.zeros((len(v), 8), np.uint8), np.zeros((len(v), 8), np.float32)
        bb[:, : b.shape[1]], gg[:, : g.shape[1]] = b, g
        return v, L._haal(me.loop_triangles, "vertices", 3, np.int32), bb, gg

    o = bpy.data.objects[LIJF]
    v, f, b, g = neem(o)
    uv = L._haal(o.data.uv_layers[0].data, "uv", 2, np.float32)[L._haal(o.data.loop_triangles, "loops", 3, np.int32)]
    np.savez(p.w("lijf.npz"), v=v, f=f, bot=b, gew=g, uv=uv, deel=L._haal(o.data.attributes["lv01_deel"].data, "value", 1, np.int32))
    for naam, kies in (("manny", lambda n: n == "SKM_Manny_Simple"), ("batterij", lambda n: n.startswith("LV01_K_batterij")), ("arm", lambda n: n.startswith("LV01_arm_")), ("rok", lambda n: n == "LV01_schort_rok")):
        n, V, F, B, G, W, wie = 0, [], [], [], [], [], []
        for q in sorted((q for q in bpy.data.objects if q.type == "MESH" and kies(q.name)), key=lambda q: q.name):
            a = neem(q)
            V.append(a[0]), F.append(a[1] + n), B.append(a[2]), G.append(a[3]), W.append(np.full(len(a[0]), len(wie))), wie.append(q.name)
            n += len(a[0])
        np.savez(p.w(naam + ".npz"), v=np.concatenate(V), f=np.concatenate(F), bot=np.concatenate(B), gew=np.concatenate(G), wie=np.concatenate(W), namen=wie)
    M0 = np.array([np.array(q.matrix_local) for q in sk.data.bones])
    acties = sorted(a.name for a in bpy.data.actions if a.name.startswith("ST_"))
    D, basis = [], []
    for a in acties:
        D_, b_ = lees_stand(sk, a, namen, M0)
        D.append(D_), basis.append(b_)
    rokstand, rokD = [], []
    for a in sorted(a.name for a in bpy.data.actions if a.name.startswith("SCHORT_")):
        rokstand.append("ST_" + a[7:])
        rokD.append(lees_stand(sk, a, namen, M0, laatste=True)[0])
    np.savez(p.w("skelet.npz"), namen=namen, M0=M0, standen=acties, D=np.array(D), basis=np.array(basis), rokstanden=rokstand, rokD=np.array(rokD))
    json.dump(afdruk(), open(p.w("voor.json"), "w"))
    print("  ", len(v), "punten; standen", acties, flush=True)


def lees_stand(sk, actie, namen, M0, laatste=False):
    """Vervormingsmatrix per bot en de stand van elk bot ten opzichte van rust."""
    import bpy

    sc = bpy.context.scene
    for b in sk.pose.bones:
        b.matrix_basis.identity()
    act = bpy.data.actions[actie]
    sk.animation_data.action = act
    sc.frame_set(int(act.frame_range[1]) if laatste else 1)
    bpy.context.view_layer.update()
    M = np.array([np.array(sk.pose.bones[n].matrix) for n in namen])
    return M @ np.linalg.inv(M0), np.array([np.array(sk.pose.bones[n].matrix_basis) for n in namen])


def afdruk():
    """Controlesom van elk object, elk bot en elke actie."""
    import bpy
    import schort_rok

    a, bot = schort_rok.vingerafdruk()
    rok = {}
    for o in bpy.data.objects:  # die van de schort slaat vingerafdruk() over
        if o.name.startswith("LV01_schort"):
            import hashlib

            som = lambda q: hashlib.sha1(np.ascontiguousarray(q).tobytes()).hexdigest()
            h = {"punten": som(L._haal(o.data.vertices, "co", 3, np.float32)), "vlakken": som(L._haal(o.data.loops, "vertex_index", 1, np.int32)), "materialen": [m.name for m in o.data.materials], "modifiers": [(m.name, m.type, m.show_viewport, m.show_render) for m in o.modifiers]}
            h["uv"] = som(np.concatenate([L._haal(u.data, "uv", 2, np.float32) for u in o.data.uv_layers])) if o.data.uv_layers else ""
            h["gewichten"] = som(np.array([(g.group, g.weight) for v in o.data.vertices for g in v.groups], np.float32))
            rok[o.name] = h
    bot = [(n, ou, np.asarray(M).tolist(), le) for n, ou, M, le in bot]
    acties = {x.name: schort_rok.actiesom(x) for x in bpy.data.actions}
    return json.loads(json.dumps({"objecten": {**a, **rok}, "botten": bot, "acties": acties}, default=str))


# ================================================================ de hand: gewrichten van het model


class Hand:
    """De punten rond de linkerhand, aan elkaar gelast over de UV-naden."""

    def __init__(self, p):
        d, s = p.lees("lijf"), p.lees("skelet")
        self.namen, self.M0 = s["namen"].tolist(), s["M0"]
        B = self.namen.index
        self.pols, elle = self.M0[B("hand_l"), :3, 3], self.M0[B("lowerarm_l"), :3, 3]
        self.arm = E(self.pols - elle)
        w = np.isin(d["bot"], [i for i, n in enumerate(self.namen) if n in ("hand_l", "lowerarm_l", "lowerarm_twist_01_l", "lowerarm_twist_02_l")]) * d["gew"]
        m = (w.sum(1) > 0.5) & ((d["v"] - self.pols) @ self.arm > -0.10)
        m = m[d["f"]].all(1)
        self.pt, f = np.unique(d["f"][m], return_inverse=True)  # punten in het lichaam
        self.vol, self.fvol, self.uv = d["v"][self.pt], f.reshape(-1, 3), d["uv"][m]
        self.nr, eerste = L.las(self.vol)  # nummer van het gelaste punt per punt
        self.v = self.vol[eerste]
        self.f = self.nr[self.fvol]
        self.f = self.f[(self.f[:, 0] != self.f[:, 1]) & (self.f[:, 1] != self.f[:, 2]) & (self.f[:, 0] != self.f[:, 2])]
        self.t = (self.v - self.pols) @ self.arm  # langs de onderarm, 0 in de pols
        self.hand_gew = np.where(d["bot"][self.pt] == B("hand_l"), d["gew"][self.pt], 0).sum(1)[eerste]
        self.bot, self.gew = d["bot"][self.pt][eerste].astype(int), d["gew"][self.pt][eerste]

    def strijk(self, W, lengte, vast=None):
        """Lost (I + lengte^2 Laplace) op: vloeiend over het oppervlak, `vast` blijft staan."""
        from scipy.sparse import coo_matrix, diags, identity
        from scipy.sparse.linalg import splu

        n = len(self.v)
        if not hasattr(self, "A"):
            e, _ = L.randen(self.f)
            A = coo_matrix((np.ones(len(e)), e.T), shape=(n, n)).tocsr()
            self.A = ((A + A.T) > 0).astype(float)
            c = self.A.tocoo()
            r2 = ((self.v[c.row] - self.v[c.col]) ** 2).sum(1)
            self.r2 = np.bincount(c.row, r2, n) / np.maximum(np.bincount(c.row, minlength=n), 1)
        Lp = identity(n) - diags(1 / np.maximum(np.asarray(self.A.sum(1)).ravel(), 1)) @ self.A
        k = np.broadcast_to(np.asarray(lengte, float) ** 2, n) * 4 / np.maximum(self.r2, 1e-8)
        if vast is not None:
            k = np.where(vast, 0, k)
        return splu((identity(n) + diags(k) @ Lp).tocsc()).solve(W)


def model_gewrichten(h, manny):
    """Gewrichten en vingertoppen van het model in rust, in wereldmaat, elk op de hartlijn van de vinger; plus de rugkant per vinger."""
    q = (h.v - h.pols) @ KADER.T
    straal = L.Straal(q, h.f)
    uit = {}
    for v, m in MODEL.items():
        c, a = np.array(m["c"]), E(np.array(m["as_"]))
        dors = E(np.array(m["dors"], float) - (np.array(m["dors"]) @ a) * a)
        zij = np.cross(a, dors)
        r = q - c
        t, x, y = r @ a, r @ zij, r @ dors
        bij = (np.abs(x) < 0.017) & (np.abs(y) < 0.018) & (np.linalg.norm(r, axis=1) < 0.09)
        top = t[bij].max()

        def midden(s):
            """Midden van de doorsnede op s van de top; twee keer, de tweede keer rond de eerste uitkomst."""
            o = np.zeros(2)
            for _ in range(3):
                k = (np.abs(top - t - s) < 0.0015) & (np.hypot(x - o[0], y - o[1]) < 0.0165)
                o = np.array([(np.percentile(w[k], 1) + np.percentile(w[k], 99)) / 2 for w in (x, y)])
            return c + a * (top - s) + zij * o[0] + dors * o[1]

        s = m["s"]
        pip, dip = midden(s[-2]) if v != "thumb" else None, midden(s[-1])
        eind = c + a * top
        k = bij & (t > top - 0.0015)
        eind = q[k].mean(0)
        voet = pip if v != "thumb" else dip
        buiten = voet + E(midden(s[-2] + 0.012) - midden(s[-2] + 0.002) if v != "thumb" else midden(s[-1] + 0.018) - midden(s[-1] + 0.002)) * 0.001
        lijn = E(0.5 * E(buiten - voet) - 0.5 * a)
        kn = voet + lijn * (s[0] - (s[1])) if v != "thumb" else voet + lijn * (s[0] - s[1])
        # diepte van de knokkel: vanaf de rug van de hand gemeten
        o = straal.scene.run((kn + dors * 0.05).astype(np.float32)[None], (-dors).astype(np.float32)[None], output=1)
        huid = kn + dors * (0.05 - float(o["tfar"][0]))
        kn = huid - dors * KNOKKEL_DIEP
        J = [kn, *([pip] if v != "thumb" else []), dip, eind]
        rol = R.rot(a, m["rol"])
        uit[v] = dict(J=np.array(J) @ KADER + h.pols, dors=(rol @ dors) @ KADER)
    return uit


def gelijkvormig(a, b, w, hoogst=1.0):
    """Beste draaiing, schaal (niet groter dan `hoogst`) en verschuiving van a naar b (Umeyama)."""
    w = w / w.sum()
    ma, mb = w @ a, w @ b
    U, S, Vt = np.linalg.svd(((b - mb) * w[:, None]).T @ (a - ma))
    s = np.ones(3)
    s[2] = np.sign(np.linalg.det(U @ Vt))
    Rm = U @ np.diag(s) @ Vt
    k = min((S * s).sum() / (w @ ((a - ma) ** 2).sum(1)), hoogst)
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = k * Rm, mb - k * Rm @ ma
    return M, k


def stelsel(richting, dors):
    a = E(richting)
    d = E(dors - (dors @ a) * a)
    return np.stack([a, d, np.cross(a, d)], 1)


def stukmatrix(a0, a1, da, b0, b1, db, dikte):
    """Legt het lijnstuk a0-a1 op b0-b1: draaien, in de lengte schalen wat nodig is, in de breedte met `dikte`."""
    A, B = stelsel(a1 - a0, da), stelsel(b1 - b0, db)
    S = np.diag([np.linalg.norm(b1 - b0) / np.linalg.norm(a1 - a0), dikte, dikte])
    M = np.eye(4)
    M[:3, :3] = B @ S @ A.T
    M[:3, 3] = b0 - M[:3, :3] @ a0
    return M


def lidmaatschap(h, P):
    """Bij welke vinger hoort elk punt: 0 tot 1 per vinger, vloeiend over de handrug en de palm, hard voorbij de vliezen."""
    d = np.empty((len(h.v), 5))
    kern = np.zeros(len(h.v), bool)
    for i, v in enumerate(VINGERS):
        J = P[v]
        beste = np.full(len(h.v), 9.0)
        for a, b in zip(J[:-1], J[1:]):
            r = b - a
            u = np.clip((h.v - a) @ r / (r @ r), 0, 1)
            beste = np.minimum(beste, np.linalg.norm(h.v - a - u[:, None] * r, axis=1))
        d[:, i] = beste - (0.002 if v == "thumb" else 0)
        a = E(J[2] - J[1])
        ver = 0.60 if v != "thumb" else 0.72
        kern |= (d.argmin(1) == i if i == 4 else False) & ((h.v - J[1]) @ a > ver * np.linalg.norm(J[2] - J[1]))
    wie = d.argmin(1)
    for i, v in enumerate(VINGERS):
        J = P[v]
        r = J[2] - J[1]
        ver = 0.60 if v != "thumb" else 0.72
        kern |= (wie == i) & ((h.v - J[1]) @ r / (r @ r) > ver)
    W = np.eye(5)[wie]
    W = h.strijk(W, 0.0045, kern)
    W = np.maximum(W, 0)
    return W / W.sum(1, keepdims=True), wie


def langs_keten(q, J, halve_band, palm=None, dors=None):
    """Aandeel van elk stuk van een vinger (carpaal, middenhand, kootje 1, 2, 3): een vloeiende stap dwars op elk gewricht.
    J = voet, knokkel, gewricht, gewricht, top. halve_band per gewricht, boven op de vinger; aan de palmkant `palm` keer zo breed."""
    n = len(J) - 1
    stap = []
    for i in range(n):
        voor = E(J[i + 1] - J[i])
        achter = E(J[i] - J[i - 1]) if i else voor
        bis = E(voor + achter)
        r = q - J[i]
        hb = np.full(len(q), halve_band[i])
        if palm is not None:
            y = r @ E(dors - (dors @ bis) * bis)
            hb = hb * (1 + (palm[i] - 1) * glad((0.004 - y) / 0.012))
        stap.append(glad((r @ bis + hb) / (2 * hb)))
    stap = np.minimum.accumulate(np.stack(stap, 1), axis=1)
    return np.concatenate([1 - stap[:, :1], stap[:, :-1] - stap[:, 1:], stap[:, -1:]], 1)


# Halve breedte (m) van de zone waarin het gewicht van het ene kootje op het andere overgaat, boven op de vinger, en hoeveel keer breder in de plooi.
BAND_RIG = {"thumb": (0.014, 0.008, 0.0055), "rest": (0.012, 0.0075, 0.0055, 0.005)}
PALM_RIG = {"thumb": (1.0, 1.8, 1.4), "rest": (1.0, 2.2, 1.6, 1.3)}
MEEST = 4  # botten per punt in de hand
BAND_VORM = {"thumb": (0.012, 0.010, 0.007), "rest": (0.012, 0.012, 0.007, 0.006)}


def stap_hand(p):
    """Vormt de linkerhand om tot haar gewrichten op Manny's vingerbotten vallen, en verdeelt het gewicht van hand_l over de vingers."""
    h = Hand(p)
    manny, namen, M0 = manny_hand(p)
    mod = model_gewrichten(h, manny)
    # het geheel: palm op palm
    a = np.array([mod[v]["J"][0] for v in VINGERS[1:]] + [h.pols])
    b = np.array([manny[v]["J"][1] for v in VINGERS[1:]] + [h.pols])
    C, k = gelijkvormig(a, b, np.array([1, 1, 1, 1, 2.0]))
    print("   palm op palm: schaal", round(k, 3), "rest mm", np.round(np.linalg.norm(a @ C[:3, :3].T + C[:3, 3] - b, axis=1) * 1e3, 1), flush=True)
    Ci = np.linalg.inv(C)
    P, Q, A = {}, {}, {}
    for v in VINGERS:
        J, G = mod[v]["J"], manny[v]["J"]
        voet = Ci[:3, :3] @ G[0] + Ci[:3, 3]
        P[v], Q[v] = np.vstack([voet, J]), G
        print("  ", v, "lengtes model mm", np.round(np.linalg.norm(np.diff(P[v], axis=0), axis=1) * 1e3, 1), "bot", np.round(np.linalg.norm(np.diff(G, axis=0), axis=1) * 1e3, 1), flush=True)
        A[v] = [C]
        for i in range(len(G) - 1):
            d = G[i + 1] - G[i]
            dors = np.cross(d, manny[v]["buig"][i])
            if i == 0 and v != "thumb":  # de middenhand draait mee met de palm
                dors = C[:3, :3] @ mod[v]["dors"]
            dk = DIKTE if i else (k + DIKTE) / 2
            A[v].append(stukmatrix(P[v][i], P[v][i + 1], mod[v]["dors"], G[i], G[i + 1], dors, dk))
    lid, wie = lidmaatschap(h, P)
    X = np.zeros_like(h.v)
    u = np.c_[h.v, np.ones(len(h.v))]
    for i, v in enumerate(VINGERS):
        W = langs_keten(h.v, P[v], BAND_VORM["thumb" if v == "thumb" else "rest"])
        for j, M in enumerate(A[v]):
            X += (lid[:, i] * W[:, j])[:, None] * (u @ M[:3].T)
    f = glad((h.t + OVERGANG) / OVERGANG)
    f[h.t <= -OVERGANG] = 0
    v1 = h.v + f[:, None] * (X - h.v)
    # gewichten: wat hand_l droeg, gaat over op de botten van de middenhand en de vingers; de andere gewichten blijven staan
    W = np.zeros((len(h.v), len(namen)))
    np.add.at(W, (np.repeat(np.arange(len(h.v)), 8), h.bot.ravel()), h.gew.ravel())
    hl = namen.index("hand_l")
    deel, stuk = W[:, hl].copy(), np.zeros((len(h.v), 5, 5))
    W[:, hl] = 0
    for i, v in enumerate(VINGERS):
        s = "thumb" if v == "thumb" else "rest"
        dors = E(np.cross(Q[v][2] - Q[v][1], manny[v]["buig"][1]))
        w = langs_keten(v1, Q[v], BAND_RIG[s], PALM_RIG[s], dors) * lid[:, [i]]
        stuk[:, i, : w.shape[1]] = w
        W[:, hl] += deel * w[:, 0]
        for j, b in enumerate(manny[v]["bot"]):
            W[:, b] += deel * w[:, j + 1]
    anders = np.abs(W[:, hl] - deel) > 1e-4
    orde = np.argsort(-W, axis=1, kind="stable")[:, :8]
    w8 = np.take_along_axis(W, orde, 1)
    # hoogstens vier: trek de vijfde er vloeiend af, zodat er geen sprong ontstaat waar een bot wegvalt
    w4 = np.maximum(w8[:, :MEEST] - w8[:, [MEEST]], 0)
    w4 /= w4.sum(1, keepdims=True)
    q = np.round(w4 * R.STAPJES).astype(int)
    q[:, 0] += R.STAPJES - q.sum(1)
    bot, gew = h.bot.copy(), h.gew.astype(np.float64).copy()
    bot[anders], gew[anders] = 0, 0
    bot[anders, :MEEST], gew[anders, :MEEST] = np.where(q > 0, orde[:, :MEEST], 0)[anders], (q / R.STAPJES)[anders]
    print("   gelaste punten met nieuwe gewichten", int(anders.sum()), "van", len(h.v), "; punten dichterbij de elleboog dan de grens verschoven:", int((np.abs(v1 - h.v).max(1) > 0)[h.t < -0.06].sum()), flush=True)
    # bij welke vinger en welk kootje hoort elk punt: om te meten
    los = stuk.reshape(len(h.v), 25).argmax(1)
    vinger, kootje = np.where(lid.max(1) > 0.5, los // 5, -1), los % 5
    np.savez(p.w("hand_vorm.npz"), bot=bot, gew=gew, anders=anders, vinger=vinger, kootje=kootje, v0=h.v, v1=v1, f=h.f, lid=lid, wie=wie, C=C, **{"P_" + v: P[v] for v in VINGERS}, **{"Q_" + v: Q[v] for v in VINGERS}, **{"dors_" + v: np.array([E(np.cross(Q[v][i + 1] - Q[v][i], manny[v]["buig"][i])) for i in range(len(Q[v]) - 1)]) for v in VINGERS})


# ================================================================ standen van de hand

# Graden per bot, bovenop de ruststand van Manny: (buigen, spreiden naar de duimkant, rollen). De eerste rij van een vinger is de middenhand.
HANDSTANDEN = {
    "vuist_l": {
        "thumb": ((17.0, 30.7, 20.0), (14.5, 0, 0), (43.5, 0, 0)),
        "index": ((0, 0, 0), (57.5, 4.8, 0), (68.5, 0, 0), (71.5, 0, 0)),
        "middle": ((0, 0, 0), (61.2, 0.0, 0), (84.0, 0, 0), (58.0, 0, 0)),
        "ring": ((0, 0, 0), (65.0, 1.6, 0), (81.5, 0, 0), (48.0, 0, 0)),
        "pinky": ((0, 0, 0), (60.2, -1.5, 0), (93.5, 0, 0), (63.0, 0, 0)),
    },
    "hand_open_l": {
        "thumb": ((-10, -4, 0), (-9, 0, 0), (-6, 0, 0)),
        "index": ((0, 0, 0), (-22, 9, 0), (-13, 0, 0), (-9, 0, 0)),
        "middle": ((0, 0, 0), (-26, 1, 0), (-16, 0, 0), (-7, 0, 0)),
        "ring": ((0, 0, 0), (-25, -7, 0), (-15, 0, 0), (-10, 0, 0)),
        "pinky": ((0, 0, 0), (-16, -14, 0), (-17, 0, 0), (-6, 0, 0)),
    },
    "greep_l": {
        "thumb": ((-15.7, 18.4, 42.5), (24.8, 0, 0), (33.0, 0, 0)),
        "index": ((0, 0, 0), (53.0, 0, 0), (58.4, 0, 0), (22.6, 0, 0)),
        "middle": ((0, 0, 0), (54.2, 0, 0), (44.1, 0, 0), (38.6, 0, 0)),
        "ring": ((0, 0, 0), (48.5, 0, 0), (43.6, 0, 0), (28.9, 0, 0)),
        "pinky": ((0, 0, 0), (25.5, 0, 0), (61.6, 0, 0), (20.9, 0, 0)),
    },
}


def handbasis(stand, namen):
    """Naam van het bot -> draaiing in zijn eigen assen (x langs het bot, z = buigen)."""
    uit = {}
    for v, k in ketens(namen).items():
        for b, (buig, spreid, rol) in zip(k, stand.get(v, ())):
            uit[b] = R.rot((1, 0, 0), rol) @ R.rot((0, 1, 0), spreid) @ R.rot((0, 0, 1), buig)
    if "hand" in stand:
        uit[namen.index("hand_l")] = stand["hand"]
    return uit


def handmatrices(basis, namen, M0, ouder, D=None):
    """Vervormingsmatrices met de vingers in `basis`; de rest zoals in D (rust als D leeg is)."""
    uit = np.tile(np.eye(4), (len(namen), 1, 1)) if D is None else D.copy()
    for i in sorted(ketens(namen).values(), key=str) and [b for k in ketens(namen).values() for b in k]:
        T = np.eye(4)
        T[:3, :3] = basis.get(i, np.eye(3))
        uit[i] = uit[ouder[i]] @ M0[i] @ T @ np.linalg.inv(M0[i])
    return uit


def diepte(q, x, f, ver=0.04, st=None):
    """Hoe diep zit elk punt q in het lichaam (x, f)? 0 = erbuiten. st = de straaltrekker voor (x, f), als die er al is."""
    from scipy.spatial import cKDTree

    st, nr = st or L.Straal(x, f), L.vlaknormaal(x, f)
    n, mid = E(nr), x[f].mean(1)
    bij = np.flatnonzero(((mid > q.min(0) - ver - 0.01) & (mid < q.max(0) + ver + 0.01)).all(1))  # alleen vlakken in de buurt
    if not len(bij):
        return np.zeros(len(q))
    hoek, een = np.unique(f[bij], return_index=True)
    c, wie = np.concatenate([mid[bij], x[hoek]]), np.concatenate([bij, bij[een // 3]])
    a, i = cKDTree(c).query(q, workers=-1, distance_upper_bound=ver)
    i = np.where(np.isfinite(a), i, 0)
    k = wie[i]
    h = ((q - c[i]) * n[k]).sum(1)
    d = np.zeros(len(q))
    m = np.flatnonzero((h < 0) & (a < ver))
    m = m[st.binnenin(q[m], nr)] if len(m) else m
    d[m] = np.where(a[m] < 0.004, -h[m], a[m])
    return d


def dicht(x, f):
    """Sluit de open randen met een waaier naar hun midden: anders lijkt de huid rond een weggelaten vinger in de palm te zitten."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    r, _ = L.open_randen(f)
    if not len(r):
        return x, f
    _, lab = connected_components(coo_matrix((np.ones(len(r)), r.T), shape=(len(x), len(x))), directed=False)
    u, k = np.unique(lab[r[:, 0]], return_inverse=True)
    m = np.stack([np.bincount(k, x[r[:, 0], i]) for i in range(3)], 1) / np.bincount(k)[:, None]
    return np.vstack([x, m]), np.vstack([f, np.c_[r[:, 1], r[:, 0], len(x) + k]])


def handdiepte(x, f, vinger, kootje):
    """Per vinger de diepte van haar punten in de palm en in de andere vingers, en van haar laatste twee kootjes in haar eerste."""
    uit = {}
    for i, v in enumerate(VINGERS):
        eigen = (vinger == i) & (kootje >= 2)
        k = np.flatnonzero(eigen)
        d = np.zeros(len(x))
        d[k] = diepte(x[k], *dicht(x, f[~eigen[f].any(1)]))
        eerste, laatst = 2 if v != "thumb" else 1, 4 if v != "thumb" else 3
        k = np.flatnonzero((vinger == i) & (kootje == laatst))
        g = f[((vinger == i) & (kootje == eerste))[f].all(1)]
        if len(k) and len(g):
            d[k] = np.maximum(d[k], diepte(x[k], *dicht(x, g)))
        uit[v] = d
    return uit


# ================================================================ de batterij

BOT = "LV01_batterij"
# Plek van het bot: midden tussen de twee lussen, op de riem. In de eindstand draait het om AS en schuift het mee langs de riem.
KOP = np.array([-0.121, -0.087, 1.096])
EIND_DRAAI = np.array([3.17, 22.08, -28.23])  # draaivector in graden, in de ruimte van het bekken
EIND_SCHUIF = np.array([-0.0333, 0.0544, 0.0121])  # meter
DREMPEL, VOL = 50.0, 90.0  # graden buiging van de dij waar de beweging begint en klaar is
SLANG_MEE = (0.010, 0.150)  # m langs de slang: tot hier volgt hij het bot helemaal, en zoveel verder niet meer
RIEMLABEL = L.RIEM


def buiging(basis):
    """Buiging van de dij in graden: de draaiing van thigh_r ten opzichte van zijn rust, alleen het deel om zijn eigen z-as."""
    from mathutils import Matrix

    q = Matrix(basis).to_quaternion()
    if q.w < 0:
        q.negate()
    return math.degrees(2 * math.atan2(q.z, q.w))


def regel(graden):
    return min(max((graden - DREMPEL) / (VOL - DREMPEL), 0.0), 1.0)


def botstand(f):
    """Vervorming van het bot bij aandeel f, in de ruimte van het bekken in rust."""
    hoek = np.linalg.norm(EIND_DRAAI)
    T = np.eye(4)
    if hoek > 0:
        T[:3, :3] = R.rot(EIND_DRAAI / hoek, hoek * f)
    T[:3, 3] = KOP - T[:3, :3] @ KOP + EIND_SCHUIF * f
    return T


def maak_bot(sk):
    """Het bladbot onder pelvis: zijn x-as is de draaias. Alleen dit bot komt erbij."""
    import bpy
    from mathutils import Matrix, Vector

    as_ = E(EIND_DRAAI)
    langs = E(np.array([0, 0, -1.0]) - (np.array([0, 0, -1.0]) @ as_) * as_)  # het bot wijst zoveel mogelijk omlaag
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    sk.hide_set(False)
    bpy.context.view_layer.objects.active = sk
    bpy.ops.object.mode_set(mode="EDIT")
    e = sk.data.edit_bones.new(BOT)
    e.head, e.tail = Vector(KOP), Vector(KOP + langs * 0.08)
    e.parent, e.use_connect = sk.data.edit_bones["pelvis"], False
    z = np.cross(as_, langs)
    e.align_roll(Vector(z))
    bpy.ops.object.mode_set(mode="OBJECT")
    b = sk.data.bones[BOT]
    b.use_deform = True
    M = np.array(b.matrix_local)[:3, :3]
    assert abs(M[:, 0] @ as_ - 1) < 1e-5, M[:, 0] @ as_
    pb = sk.pose.bones[BOT]
    pb.rotation_mode = "XYZ"
    schuif = M.T @ EIND_SCHUIF  # in de assen van het bot
    hoek = float(np.linalg.norm(EIND_DRAAI))
    aandeel = f"min(max((degrees(2*atan2(z,w))-{DREMPEL:g})/{VOL - DREMPEL:g},0),1)"
    for pad, i, maal in (("rotation_euler", 0, math.radians(hoek)), *(("location", k, float(schuif[k])) for k in range(3))):
        d = pb.driver_add(pad, i).driver
        d.type = "SCRIPTED"
        for naam, kanaal in (("w", "ROT_W"), ("z", "ROT_Z")):
            v = d.variables.new()
            v.name, v.type = naam, "TRANSFORMS"
            t = v.targets[0]
            t.id, t.bone_target, t.transform_type, t.transform_space, t.rotation_mode = sk, "thigh_r", kanaal, "LOCAL_SPACE", "QUATERNION"
        d.expression = f"{maal:.6f}*{aandeel}"
    return {"bot": BOT, "ouder": "pelvis", "plek_m": KOP.tolist(), "draaias_in_het_bekken": np.round(as_, 5).tolist(), "draaias_in_het_bot": "x",
            "hoek_eindstand_graden": round(hoek, 2), "schuif_eindstand_in_het_bekken_mm": np.round(EIND_SCHUIF * 1e3, 2).tolist(), "schuif_eindstand_in_het_bot_mm": np.round(schuif * 1e3, 2).tolist(), "schuif_mm": round(float(np.linalg.norm(EIND_SCHUIF)) * 1e3, 1),
            "regel": "f = clamp((buiging - %g) / %g, 0, 1); hoek = f * hoek_eindstand; schuif = f * schuif_eindstand" % (DREMPEL, VOL - DREMPEL),
            "buiging": "2 * atan2(q.z, q.w) in graden, met q = de lokale draaiing van thigh_r ten opzichte van zijn ruststand (w niet negatief)", "drijver": sk.animation_data.drivers[-1].driver.expression}


def slanglijn(v):
    """Hartlijn van de slang uit haar ringen van 24 punten."""
    n = len(v) // 24
    return v[: n * 24].reshape(n, 24, 3).mean(1)


def batterijgewichten(p, namen):
    """Aandeel van het nieuwe bot per punt van elk deel; de rest van het gewicht van pelvis blijft bij pelvis."""
    from scipy.spatial import cKDTree

    d = p.lees("batterij")
    wie, dn = d["wie"], d["namen"].tolist()
    bekken = np.where(d["bot"] == namen.index("pelvis"), d["gew"], 0).sum(1)
    lijn = slanglijn(d["v"][wie == dn.index("LV01_K_batterij_slang")])
    lang = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lijn, axis=0), axis=1))]
    boom, uit = cKDTree(lijn), {}
    for i, n in enumerate(dn):
        m = wie == i
        if bekken[m].min() > 0.999 and not any(k in n for k in ("_slang", "_tape")):
            uit[n] = np.ones(m.sum())
            continue
        if bekken[m].max() == 0:
            continue
        s = lang[boom.query(d["v"][m])[1]]
        if "slangklem" in n:
            s[:] = np.median(s)  # metaal blijft star
        uit[n] = bekken[m] * glad(1 - (s - SLANG_MEE[0]) / SLANG_MEE[1])
    return uit


# ================================================================ stap bouw


def stap_bouw(p):
    import bpy
    from mathutils import Matrix

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    sc, sk, o = bpy.context.scene, bpy.data.objects["Armature"], bpy.data.objects[LIJF]
    actie0, namen = sk.animation_data.action, [b.name for b in sk.data.bones]
    h, z = Hand(p), p.lees("hand_vorm")
    # punten
    me = o.data
    co = L._haal(me.vertices, "co", 3, np.float32)
    co[h.pt] = z["v1"][h.nr].astype(np.float32)
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    # gewichten: alleen punten waar hand_l iets afstaat
    anders = z["anders"][h.nr]
    pt, bot, gew = h.pt[anders], z["bot"][h.nr][anders].astype(int), z["gew"][h.nr][anders]
    q = np.round(gew * R.STAPJES).astype(int)
    oud = {int(b) for b in np.unique(h.bot[z["anders"]][h.gew[z["anders"]] > 0])}
    groep = {g.name: g for g in o.vertex_groups}
    for b in sorted(oud):
        groep[namen[b]].remove(pt.tolist())
    for b in np.unique(bot[q > 0]):
        g = groep.get(namen[b]) or o.vertex_groups.new(name=namen[b])
        w = np.where(bot == b, q, 0).sum(1)
        for k in np.unique(w[w > 0]):
            g.add(pt[w == k].tolist(), k / R.STAPJES, "REPLACE")
    # nieuwe acties
    sk.animation_data.action = None
    for naam, stand in HANDSTANDEN.items():
        basis = handbasis(stand, namen)
        for doel, van in [("ST_" + naam, None)] + ([("ST_stoot_links_vuist", "ST_stoot_links")] if naam == "vuist_l" else []):
            act = bpy.data.actions[van or "ST_ontspannen"].copy()
            act.name, act.use_fake_user = doel, True
            sk.animation_data.action = act
            sc.frame_set(1)
            for b in sk.pose.bones:
                i = namen.index(b.name)
                if b.name.startswith("LV01_"):
                    continue
                if van is None:
                    b.matrix_basis = Matrix(np.block([[basis.get(i, np.eye(3)), np.zeros((3, 1))], [np.zeros((1, 3)), 1]]))
                elif i in basis:
                    b.matrix_basis = Matrix(np.block([[basis[i], np.zeros((3, 1))], [np.zeros((1, 3)), 1]]))
                else:
                    continue
                b.keyframe_insert("rotation_quaternion", frame=1), b.keyframe_insert("location", frame=1)
    # batterij
    maat = maak_bot(sk)
    deel = batterijgewichten(p, namen)
    for n, w in deel.items():
        ob = bpy.data.objects[n]
        gb, gp = ob.vertex_groups.new(name=BOT), ob.vertex_groups["pelvis"]
        if w.min() == 1:
            alle = list(range(len(w)))
            gb.add(alle, 1.0, "REPLACE")
            ob.vertex_groups.remove(gp)
            ob["bone"] = BOT
            continue
        bek = np.array([next((g.weight for g in v.groups if g.group == gp.index), 0.0) for v in ob.data.vertices])
        k = np.round(np.minimum(w, bek) * R.STAPJES).astype(int)
        b0 = np.round(bek * R.STAPJES).astype(int)
        for a in np.unique(k[k > 0]):
            gb.add(np.flatnonzero(k == a).tolist(), a / R.STAPJES, "REPLACE")
        for a in np.unique((b0 - k)[k > 0]):
            m = np.flatnonzero((k > 0) & (b0 - k == a)).tolist()
            gp.add(m, a / R.STAPJES, "REPLACE") if a else gp.remove(m)
    for b in sk.pose.bones:
        b.matrix_basis.identity()
    sk.animation_data.action = actie0
    sc.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=p.werkblend, compress=True)
    p.cijfers(batterijbot=maat)


# ================================================================ stap meten


def netjes(x):
    if isinstance(x, dict):
        return {str(k): netjes(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [netjes(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return round(float(x), 4)
    return int(x) if isinstance(x, np.integer) else x


def vervormd(o):
    """Punten van een object zoals Blender het nu toont."""
    import bpy

    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return L._haal(e.data.vertices, "co", 3, np.float32)


def alle_standen(sk):
    import bpy

    return sorted(a.name for a in bpy.data.actions if a.name.startswith("ST_"))


def zet_actie(sk, naam):
    import bpy

    for b in sk.pose.bones:
        b.matrix_basis.identity()
    sk.animation_data.action = bpy.data.actions[naam] if naam else None
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()


def ringmidden(q, J, richting, straal):
    """Midden van de doorsnede van een vinger ter hoogte van J, dwars op `richting`."""
    a = E(richting)
    r = q - J
    t = r @ a
    dw = r - t[:, None] * a
    k = (np.abs(t) < 0.0015) & (np.linalg.norm(dw, axis=1) < straal)
    e1 = E(np.cross(a, [0.3, 0.5, 0.8]))
    e2 = np.cross(a, e1)
    return J + sum((np.percentile(dw[k] @ e, 1) + np.percentile(dw[k] @ e, 99)) / 2 * e for e in (e1, e2))


def lijnafstand(q, a, b):
    r = b - a
    return float(np.linalg.norm(q - a - np.clip((q - a) @ r / (r @ r), 0, 1) * r))


def stap_meten(p):
    import bpy
    from scipy.spatial import cKDTree

    h, z, s = Hand(p), p.lees("hand_vorm"), p.lees("skelet")
    manny, namen0, _ = manny_hand(p)
    c = {}
    # ---- de oude blend: hoe elke stand het lichaam vervormde
    bpy.ops.wm.open_mainfile(filepath=p.bron)
    sk = bpy.data.objects["Armature"]
    voor = {}
    for a in [None] + s["standen"].tolist():
        zet_actie(sk, a)
        voor[a] = vervormd(bpy.data.objects[LIJF])
    # ---- de nieuwe blend, alles teruggelezen
    bpy.ops.wm.open_mainfile(filepath=p.werkblend)
    sk, o = bpy.data.objects["Armature"], bpy.data.objects[LIJF]
    na_afdruk, oud = afdruk(), json.load(open(p.w("voor.json")))
    anders = {}
    for n, q in oud["objecten"].items():
        w = na_afdruk["objecten"].get(n)
        ver = ["weg"] if w is None else [k for k in q if q[k] != w[k]]
        if ver:
            anders[n] = ver
    bn = {b[0]: b for b in na_afdruk["botten"]}
    c["onveranderd"] = {
        "objecten_vergeleken": len(oud["objecten"]), "vergeleken_op": "punten, vlakken, UV, gewichten, materialen, modifiers; plaats, zichtbaarheid en collectie waar vingerafdruk() ze geeft",
        "objecten_anders": anders, "objecten_anders_buiten_lichaam_en_batterij": [n for n in anders if n != LIJF and not n.startswith("LV01_K_batterij")], "objecten_erbij": sorted(set(na_afdruk["objecten"]) - set(oud["objecten"])),
        "botten_vergeleken": len(oud["botten"]), "botten_ouder_gelijk": all(bn[b[0]][1] == b[1] for b in oud["botten"]),
        "botten_volgorde_gelijk": [b[0] for b in na_afdruk["botten"] if b[0] != BOT] == [b[0] for b in oud["botten"]], "nieuw_bot_op_plaats": [b[0] for b in na_afdruk["botten"]].index(BOT),
        "botten_rustmatrix_grootste_verschil": max(float(np.abs(np.array(bn[b[0]][2]) - np.array(b[2])).max()) for b in oud["botten"]),
        "botten_erbij": sorted(set(bn) - {b[0] for b in oud["botten"]}), "acties_vergeleken": len(oud["acties"]),
        "acties_van_vroeger_weg_of_anders": [n for n, q in oud["acties"].items() if na_afdruk["acties"].get(n) != q], "acties_erbij": sorted(set(na_afdruk["acties"]) - set(oud["acties"])),
    }
    # ---- lichaam: verschuiving en gewichten buiten de hand
    from samen_arm import gewichten_van

    namen = [b.name for b in sk.data.bones]
    d = p.lees("lijf")
    rust = L._haal(o.data.vertices, "co", 3, np.float32)
    ver = np.linalg.norm(rust.astype(float) - d["v"], axis=1)
    t = (d["v"] - h.pols) @ h.arm
    inhand = np.zeros(len(rust), bool)
    inhand[h.pt] = True
    handzone = inhand & (t > -0.06)
    bot, gew = gewichten_van(o, namen)
    W0, W1 = (np.zeros((len(rust), len(namen)), np.float32) for _ in range(2))
    nr = np.arange(len(rust))[:, None]
    naar = np.array([namen.index(n) for n in namen0])
    np.add.at(W0, (nr, naar[d["bot"].astype(int)]), d["gew"]), np.add.at(W1, (nr, bot), gew)
    wv = np.abs(W1 - W0).max(1)
    c["lichaam"] = {
        "punten": len(rust), "punten_verschoven": int((ver > 0).sum()), "grootste_verschuiving_mm": ver.max() * 1e3, "verschuiving_mediaan_in_de_hand_mm": np.median(ver[inhand & (t > 0)]) * 1e3,
        "grootste_verschuiving_buiten_hand_en_6cm_onderarm_mm": ver[~handzone].max() * 1e3, "verste_verschoven_punt_van_de_pols_mm": -t[ver > 0].min() * 1e3,
        "punten_met_andere_gewichten": int((wv > 1e-6).sum()), "waarvan_buiten_de_hand": int((wv[~handzone] > 1e-6).sum()), "laagste_plek_met_andere_gewichten_mm_van_de_pols": t[wv > 1e-6].min() * 1e3,
        "botten_per_punt_in_de_hand_hoogstens": int((gew > 0).sum(1)[inhand & (t > 0)].max()), "som_gewichten": [float(W1.sum(1).min()), float(W1.sum(1).max())], "punten_op_vingerbotten": int((wv > 1e-6).sum()),
        "vingerbotten_in_gebruik": sorted(namen[i] for i in np.flatnonzero(W1[inhand].max(0) > 0) if any(v in namen[i] for v in VINGERS)),
    }
    del W0, W1
    # ---- gewrichten: het midden van de doorsnede van de vinger bij de plooien, voor en na
    x1 = rust[h.pt].astype(np.float64)[np.unique(h.nr, return_index=True)[1]]
    gewricht = {}
    for v in VINGERS:
        P, Q = z["P_" + v], z["Q_" + v]
        for j in range(1, len(P)):
            naam = f"{v}_0{j if v != 'thumb' else j + 1}_l" if j < len(P) - 1 else v + "_top"
            # de ring van huidpunten rond het gewricht van het model; hoe ligt haar midden na de vervorming ten opzichte van het bot
            as0 = E(E(P[j] - P[j - 1]) + (E(P[j + 1] - P[j]) if j < len(P) - 1 else 0))
            i = VINGERS.index(v)
            if j < len(P) - 1:
                r = h.v - P[j]
                k = (np.abs(r @ as0) < 0.0012) & (z["vinger"] == i) & (np.linalg.norm(r, axis=1) < (0.018 if j > 1 else 0.030))
                as1 = E(E(Q[j] - Q[j - 1]) + E(Q[j + 1] - Q[j]))
                if j == 1:  # knokkel: geen gesloten ring, dus de huid recht boven het draaipunt
                    k = (np.abs(r @ as0) < 0.002) & (z["vinger"] == i)
                    langs = float(np.median((x1[k] - Q[j]) @ as1))
                    m1, m0 = Q[j] + as1 * langs, P[j]
                else:
                    midden = lambda q: (np.percentile(q, 2, axis=0) + np.percentile(q, 98, axis=0)) / 2
                    m1, m0 = midden(x1[k]) , midden(h.v[k])
                gewricht[naam] = {"voor_mm": np.linalg.norm(m0 - Q[j]) * 1e3, "na_mm": np.linalg.norm(m1 - Q[j]) * 1e3, "na_langs_de_vinger_mm": abs((m1 - Q[j]) @ as1) * 1e3}
            else:
                k = np.argsort(-((h.v - P[j]) @ E(P[j] - P[j - 1])) - 9 * (z["vinger"] == i))[:40]
                gewricht[naam] = {"voor_mm": np.linalg.norm(h.v[k].mean(0) - Q[j]) * 1e3, "na_mm": np.linalg.norm(x1[k].mean(0) - Q[j]) * 1e3}
    c["gewrichten"] = {"per_gewricht": gewricht, "grootste_voor_mm": max(q["voor_mm"] for q in gewricht.values()), "grootste_na_mm": max(q["na_mm"] for q in gewricht.values()), "doel_mm": 3,
                       "hoe": "midden van de ring huidpunten op de plooien van het model tegenover het hoofd van het bot; bij de knokkels alleen langs de vinger, want daar is de ring niet gesloten; top = einde van Manny's vingertop"}
    # vorm van de vingers: lengte en dikte tegenover vroeger
    c["vorm"] = {"lengte_van_pols_tot_middelvingertop_mm": {"voor": float(((h.v - h.pols) @ -KADER[2]).max() * 1e3), "na": float(np.linalg.norm(np.diff(np.vstack([h.pols, z["Q_middle"][1:]]), axis=0), axis=1).sum() * 1e3)},
                 "kootje_lengte_factor": {v: np.linalg.norm(np.diff(z["Q_" + v], axis=0), axis=1) / np.linalg.norm(np.diff(z["P_" + v], axis=0), axis=1) for v in VINGERS}, "vingerdikte_factor": DIKTE}
    e = np.unique(np.sort(L.randen(h.f)[0], 1), axis=0)
    rib = lambda q: np.linalg.norm(q[e[:, 1]] - q[e[:, 0]], axis=1)
    l0, l1 = rib(h.v), rib(x1)
    goed = l0 > 1e-5
    vf = (l1 / np.maximum(l0, 1e-9))[goed]
    c["vorm"]["ribben_rust_na_tegenover_voor"] = {"kleinste": vf.min(), "1_%": np.percentile(vf, 1), "mediaan": np.median(vf), "99_%": np.percentile(vf, 99), "grootste": vf.max()}
    # ---- de standen
    lijf = {}
    kern = z["vinger"], z["kootje"]
    hs = {}
    zet_actie(sk, None)
    lijf["rust"] = float(np.abs(vervormd(o)[~handzone] - voor[None][~handzone]).max() * 1e3)
    for a in alle_standen(sk):
        zet_actie(sk, a)
        x = vervormd(o)
        if a in voor:
            lijf[a[3:]] = float(np.abs(x[~handzone] - voor[a][~handzone]).max() * 1e3)
            continue
        q = x[h.pt].astype(np.float64)[np.unique(h.nr, return_index=True)[1]]
        diep = handdiepte(q, h.f, *kern)
        r = {"dieper_dan_2_mm": {v: int((w > 0.002).sum()) for v, w in diep.items()}, "diepst_mm": {v: w.max() * 1e3 for v, w in diep.items()}}
        r["volume"] = {}
        for i, v in enumerate(VINGERS):
            for j in range(1 if v == "thumb" else 2, 4 if v == "thumb" else 5):
                if v == "thumb" and j == 1:
                    continue
                m = ((kern[0] == i) & (kern[1] == j))[h.f].all(1)
                r["volume"][f"{v}_{j if v == 'thumb' else j - 1}"] = kootjevolume(q, h.f[m]) / kootjevolume(x1, h.f[m]) - 1
        r["volume_grootste_afwijking_%"] = max(abs(w) for w in r["volume"].values()) * 100
        r["volume_hele_hand_%"] = (handvolume(q, h, z) / handvolume(x1, h, z) - 1) * 100
        f_ = rib(q)[goed] / np.maximum(l1[goed], 1e-9)
        lang = l1[goed] > 2e-4
        r["rek_van_een_ribbe"] = {"grootste": f_[lang].max(), "99.9_%": np.percentile(f_[lang], 99.9), "99_%": np.percentile(f_[lang], 99), "1_%": np.percentile(f_[lang], 1), "kleinste": f_[lang].min(), "ribben_boven_2": int((f_[lang] > 2).sum()), "ribben": int(lang.sum())}
        hs[a] = r
        if a == "ST_stoot_links_vuist":
            hs[a]["lichaam_buiten_de_hand_tegenover_ST_stoot_links_mm"] = float(np.abs(x[~handzone] - voor["ST_stoot_links"][~handzone]).max() * 1e3)
    c["handstanden"] = hs
    c["lichaam"]["bestaande_standen_verschil_buiten_de_hand_mm"] = lijf
    c["lichaam"]["bestaande_standen_grootste_verschil_mm"] = max(lijf.values())
    # Blender en de eigen rekenwijze
    c["handhoeken_graden"] = {k: {v: q for v, q in w.items()} for k, w in HANDSTANDEN.items()}
    p.cijfers(**netjes(c))


def kootjevolume(q, f):
    """Volume van een stuk vinger, de open randen met een waaier gesloten (als in lichaam_rig.volume, maar zonder verschuiving van de oorsprong)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    r, _ = L.open_randen(f)
    n = int(f.max()) + 1
    _, lab = connected_components(coo_matrix((np.ones(len(r)), r.T), shape=(n, n)), directed=False)
    o = q[f[0, 0]]
    x = q - o
    v = np.einsum("ij,ij->i", x[f[:, 0]], np.cross(x[f[:, 1]], x[f[:, 2]])).sum()
    for l_ in np.unique(lab[r[:, 0]]):
        e = r[lab[r[:, 0]] == l_]
        m = x[e[:, 0]].mean(0)
        v += np.einsum("j,ij->i", m, np.cross(x[e[:, 1]], x[e[:, 0]])).sum()
    return abs(v) / 6


def handvolume(q, h, z):
    return kootjevolume(q, h.f[(h.t > 0.02)[h.f].all(1)])


def stap_kast(p):
    """Batterij in elke stand: zoals ze was (star aan het bekken) en met het nieuwe bot. Alles teruggelezen uit de blend."""
    import bpy
    from samen_arm import gewichten_van
    from scipy.spatial import cKDTree

    bpy.ops.wm.open_mainfile(filepath=p.werkblend)
    sk = bpy.data.objects["Armature"]
    namen = [b.name for b in sk.data.bones]
    M0 = np.array([np.array(b.matrix_local) for b in sk.data.bones])
    rust = L._haal(bpy.data.objects[LIJF].data.vertices, "co", 3, np.float32)
    lbot, lgew = gewichten_van(bpy.data.objects[LIJF], namen)
    D, buig = {"rust": np.tile(np.eye(4), (len(namen), 1, 1))}, {"rust": 0.0}
    for a in alle_standen(sk):
        D[a[3:]], basis = lees_stand(sk, a, namen, M0)
        buig[a[3:]] = buiging(basis[namen.index("thigh_r")])

    d, bat, arm, rok, s = p.lees("lijf"), p.lees("batterij"), p.lees("arm"), p.lees("rok"), p.lees("skelet")
    namen0 = s["namen"].tolist()
    naar = np.array([namen.index(n) for n in namen0])
    pel, bb = namen.index("pelvis"), namen.index(BOT)
    dn = bat["namen"].tolist()
    nb, ng = np.zeros((len(bat["v"]), 8), int), np.zeros((len(bat["v"]), 8), np.float32)
    for i, n in enumerate(dn):
        b, g = gewichten_van(bpy.data.objects[n], namen)
        nb[np.ix_(bat["wie"] == i, range(b.shape[1]))], ng[np.ix_(bat["wie"] == i, range(b.shape[1]))] = b, g
    star = np.where(nb == bb, ng, 0).sum(1) > 0.9999
    kast = star & ~np.isin(bat["wie"], [i for i, n in enumerate(dn) if "_lussen" in n])
    lus = bat["wie"] == dn.index("LV01_K_batterij_lussen")
    fk = bat["f"][star[bat["f"]].all(1)]
    # lichaam rechts, zonder armen en hoofd
    m = (rust[:, 0] < 0.12) & (rust[:, 2] > 0.40) & (rust[:, 2] < 1.36)
    ff = d["f"][m[d["f"]].all(1)]
    lab = d["deel"][m[d["f"]].all(1)]
    u, i = np.unique(ff, return_inverse=True)
    ff = i.reshape(-1, 3)
    been = np.array(["thigh_r" in n or "calf_r" in n for n in namen])
    x0, xb, xg = rust[u].astype(float), lbot[u], lgew[u]
    dijpunt = (been[xb] * xg).sum(1) > 0.5
    slang = np.flatnonzero(bat["wie"] == dn.index("LV01_K_batterij_slang"))
    L0 = None
    uit, extra = {}, {}
    # proefstanden: alleen de dij, recht vooruit. Niet in de blend; ze tonen wat de regel doet buiten de bekende standen
    for g in (60, 75, 90, 105, 120):
        i = namen.index("thigh_r")
        T = np.eye(4)
        T[:3, :3] = R.rot((0, 0, 1), g)
        X = M0[i] @ T @ np.linalg.inv(M0[i])
        E_ = np.tile(np.eye(4), (len(namen), 1, 1))
        for j, b in enumerate(sk.data.bones):
            if b.name == "thigh_r" or any(q.name == "thigh_r" for q in b.parent_recursive):
                E_[j] = X
        E_[bb] = botstand(regel(g))
        extra[f"proef_dij_{g}"] = E_
        buig[f"proef_dij_{g}"] = float(g)
    # en de weg naar de hurkzit
    ouder = [namen.index(b.parent.name) if b.parent else -1 for b in sk.data.bones]
    from mathutils import Matrix, Quaternion

    hb = s["basis"][s["standen"].tolist().index("ST_hurkzit")]
    for g in (0.5, 0.6, 0.7, 0.8, 0.9):
        E_ = np.zeros((len(namen), 4, 4))
        for j, n in enumerate(namen):
            T = np.eye(4)
            if n in namen0:
                l_, q, _ = Matrix(hb[namen0.index(n)]).decompose()
                T = np.array(Matrix.Translation(l_ * g) @ Quaternion().slerp(q, g).to_matrix().to_4x4())
                if n == "thigh_r":
                    bu = buiging(T)
            E_[j] = (E_[ouder[j]] if ouder[j] >= 0 else np.eye(4)) @ M0[j] @ T @ np.linalg.inv(M0[j])
        E_[bb] = E_[pel] @ botstand(regel(bu))
        extra[f"onderweg_hurkzit_{int(g * 100)}%"], buig[f"onderweg_hurkzit_{int(g * 100)}%"] = E_, bu
    lijnrust = slanglijn(bat["v"][slang])
    onder = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lijnrust, axis=0), axis=1))] < 0.17  # het stuk dat het nieuwe bot (deels) volgt

    def bochtstraal(q):
        q = q[::12]
        a, b, c_ = q[:-2], q[1:-1], q[2:]
        opp = np.linalg.norm(np.cross(b - a, c_ - a), axis=1) / 2
        return float((np.linalg.norm(b - a, axis=1) * np.linalg.norm(c_ - b, axis=1) * np.linalg.norm(c_ - a, axis=1) / np.maximum(4 * opp, 1e-12)).min())

    r0 = None
    for naam, Dn in {**D, **extra}.items():
        P = np.linalg.inv(Dn[pel])
        if naam in D and naam != "rust":  # het bot in de blend tegenover de regel in dit script
            fout = float(np.abs(P @ Dn[bb] - botstand(regel(buig[naam]))).max())
        else:
            fout = 0.0
        x = R.vervorm(x0, xb, xg, P @ Dn)
        st_lijf = L.Straal(x, ff)
        ar = R.vervorm(arm["v"][::4], naar[arm["bot"][::4].astype(int)], arm["gew"][::4], P @ Dn)
        ar = ar[((ar > [-0.75, -0.65, 0.65]) & (ar < [0.35, 0.55, 1.65])).all(1)]  # alleen wat in de buurt van de heup en de slang komt
        ka = cKDTree(ar) if len(ar) else cKDTree(np.full((1, 3), 9.0))
        r = {"buiging_dij_graden": buig[naam], "aandeel_f": regel(buig[naam]), "hoek_bot_graden": regel(buig[naam]) * float(np.linalg.norm(EIND_DRAAI))}
        if naam in D and naam != "rust":
            r["verschil_blend_met_regel"] = fout
        for wanneer, T in (("zonder_bot", np.eye(4)), ("met_bot", botstand(regel(buig[naam])))):
            if wanneer == "met_bot" and regel(buig[naam]) == 0:  # het bot staat stil
                r[wanneer] = r["zonder_bot"]
                continue
            q = bat["v"] @ T[:3, :3].T + T[:3, 3]
            w = diepte(q[star], x, ff, 0.13, st_lijf)
            dk = x[ff].mean(1)
            _, wie = cKDTree(dk).query(q[star][w > 0.0002]) if (w > 0.0002).any() else (0, np.zeros(0, int))
            in_dij = dijpunt[ff[wie, 0]] if len(wie) else np.zeros(0, bool)
            w_ = w[w > 0.0002]
            r[wanneer] = {"diepst_mm": w.max() * 1e3, "diepst_in_dij_mm": w_[in_dij].max() * 1e3 if in_dij.any() else 0.0, "diepst_in_lijf_en_riem_mm": w_[~in_dij].max() * 1e3 if (~in_dij).any() else 0.0, "punten_dieper_dan_2_mm": int((w > 0.002).sum()), "ruimte_tot_robotarm_mm": ka.query(q[kast][::5])[0].min() * 1e3}
            riem = x[np.unique(ff[lab == RIEMLABEL])]
            a, _ = cKDTree(riem).query(q[lus][::3])
            r[wanneer]["lussen_tot_riem_mm"] = {"kleinste": a.min() * 1e3, "mediaan": np.median(a) * 1e3, "grootste": a.max() * 1e3}
        T = botstand(regel(buig[naam]))
        r["lussen_verplaatst_mm"] = float(np.linalg.norm(bat["v"][lus] @ T[:3, :3].T + T[:3, 3] - bat["v"][lus], axis=1).mean() * 1e3)
        # slang
        def slangmaat(b, g):
            q = R.vervorm(bat["v"][slang], b[slang], g[slang], P @ Dn)
            li = slanglijn(q)
            st = np.linalg.norm(np.diff(li, axis=0), axis=1)
            kern_ = li[(np.r_[0, np.cumsum(st)] > 0.02) & (np.r_[0, np.cumsum(st)] < st.sum() - 0.02)]
            w = diepte(q, x, ff, st=st_lijf)
            return li, st, {"lengte_mm": st.sum() * 1e3, "kleinste_bochtstraal_mm": bochtstraal(li) * 1e3, "kleinste_bochtstraal_onderste_17_cm_mm": bochtstraal(li[onder]) * 1e3, "diepst_in_het_lijf_mm": w.max() * 1e3, "ruimte_tot_robotarm_mm": ka.query(kern_)[0].min() * 1e3 - 4.5}

        for wanneer, b, g in (("slang_zonder_bot", naar[bat["bot"].astype(int)], bat["gew"]), ("slang_met_bot", nb, ng)):
            li, st, w = slangmaat(b, g)
            if naam == "rust":
                r0 = st
            k = st.reshape(-1)[: len(st) // 6 * 6].reshape(-1, 6).sum(1) / r0[: len(r0) // 6 * 6].reshape(-1, 6).sum(1) - 1
            w |= {"rek_lengte_%": (st.sum() / r0.sum() - 1) * 100, "grootste_rek_plaatselijk_%": k.max() * 100, "grootste_krimp_plaatselijk_%": -k.min() * 100}
            r[wanneer] = w
        uit[naam] = netjes(r)
        print("   batterij", naam, uit[naam]["aandeel_f"], "diep", uit[naam]["zonder_bot"]["diepst_mm"], "->", uit[naam]["met_bot"]["diepst_mm"], "slang", uit[naam]["slang_met_bot"], flush=True)
    # de schort: hoe diep zit het rokdeel in de kast, alleen gemeld
    rk = {}
    for a, Dr in zip(s["rokstanden"].tolist(), s["rokD"]):
        Dv = np.tile(np.eye(4), (len(namen), 1, 1))
        Dv[naar] = Dr
        P = np.linalg.inv(Dv[pel])
        x = R.vervorm(rok["v"], naar[rok["bot"].astype(int)], rok["gew"], P @ Dv)
        f = regel(buig.get(a[3:], 0.0))
        r = {}
        for wanneer, T in (("zonder_bot", np.eye(4)), ("met_bot", botstand(f))):
            q = bat["v"] @ T[:3, :3].T + T[:3, 3]
            b_, i_ = np.unique(fk, return_inverse=True)
            w = diepte(x, q[b_], i_.reshape(-1, 3), 0.13)
            r[wanneer] = {"diepst_mm": w.max() * 1e3, "punten_dieper_dan_2_mm": int((w > 0.002).sum()), "kleinste_afstand_mm": cKDTree(q[kast]).query(x)[0].min() * 1e3}
        rk[a] = r
    p.cijfers(batterij_per_stand=uit, rok_in_de_kast=netjes(rk))


# ================================================================ stap beelden

REFVAK = {"voren": ("Front", 0, 725, 788), "links_voor": ("Left-Front", 25, 709, 778), "links": ("Left", 90, 520, 778), "achter": ("Back", 180, 293, 809)}  # beeld, kijkhoek, midden van de linkerhand in beeldpunten


def refhand(naam, x, y, half, b, h):
    from PIL import Image

    im = Image.open(REFS + "referenties-met-schort/" + naam + ".png").convert("RGB")
    a = np.asarray(im).astype(int).min(2) < 215
    r = np.flatnonzero(a.sum(1) > 6)
    k = (r[-1] - r[0]) / 1.804  # beeldpunten per meter, uit de lichaamslengte
    g = 2 * half * k / max(b, h)
    vak = tuple(int(round(q)) for q in (x - b * g / 2, y - h * g / 2, x + b * g / 2, y + h * g / 2))
    return np.asarray(im.crop(vak).resize((b, h), Image.LANCZOS)) / 255.0


def schets(v, f, uv, tex, midden, half, richting, op, b, h, lijnen):
    """De hand doorschijnend, met de botten erin: eigen straaltrekker, want Cycles tekent geen botten."""
    from PIL import Image, ImageDraw

    zicht = E(np.asarray(richting, float))
    op = E(op - (op @ zicht) * zicht)
    re = np.cross(op, zicht)
    B = np.stack([re, -zicht, op])  # draai de scene zo dat we langs +y kijken
    q = (v - midden) @ B.T
    z = L.Straal(q, f).zicht((0, 0, 0), half, 0, b, h)
    k = np.maximum(z["f"], 0)
    n = L.puntnormaal(q, f)
    N = E((n[f[k]] * z["w"][..., None]).sum(2))
    li = np.clip(N @ E(np.array([-0.5, -1.0, 0.7])), 0, 1)[..., None] * 0.8 + 0.25
    u = (uv[k] * z["w"][..., None]).sum(2)
    kl = tex[np.clip((u[..., 1] * len(tex)).astype(int), 0, len(tex) - 1), np.clip((u[..., 0] * tex.shape[1]).astype(int), 0, tex.shape[1] - 1)]
    achter = np.array([0.16, 0.17, 0.20])
    im = np.where(z["f"][..., None] >= 0, np.clip(kl * li * 1.3, 0, 1) * 0.55 + achter * 0.45, achter)
    im = Image.fromarray((im * 255).astype(np.uint8)).resize((b, h))
    pen, s = ImageDraw.Draw(im), b / (2 * half)
    pl = lambda x: tuple(((np.asarray(x) - midden) @ B.T)[[0, 2]] * [s, -s] + [b / 2, h / 2])
    for a, e, kleur in lijnen:
        pen.line([pl(a), pl(e)], fill=kleur, width=3)
        x, y = pl(a)
        pen.ellipse([x - 5, y - 5, x + 5, y + 5], outline=kleur, width=3)
    return np.asarray(im) / 255.0


KLEUR = {"thumb": "#ff5050", "index": "#ffd83a", "middle": "#5cf25c", "ring": "#40d8ff", "pinky": "#ff6cf5"}


def stap_beelden(p, wat=("naast", "botten", "standen", "stoot", "batterij")):
    import bpy
    import haar
    from samen_arm import paneel

    s = p.lees("skelet")
    namen0 = s["namen"].tolist()
    pols = s["M0"][namen0.index("hand_l"), :3, 3]
    uitpad = lambda n: os.path.join(p.beelden, n + ".jpg")
    if "botten" in wat:
        h, z = Hand(p), p.lees("hand_vorm")
        bpy.ops.wm.open_mainfile(filepath=p.bron)
        im = next(i for i in bpy.data.images if i.name.startswith("Color_01"))
        px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(px)
        tex = px.reshape(im.size[1], im.size[0], 4)[..., :3]
        rug, arm = -KADER[1], KADER[2]
        rijen, titels = [], []
        for v, wie in ((z["v0"], "voor"), (z["v1"], "na")):
            li = [(a, b, KLEUR[w]) for w in VINGERS for a, b in zip(z["Q_" + w][:-1], z["Q_" + w][1:])] + [(z["Q_" + w][-1], z["Q_" + w][-1], KLEUR[w]) for w in VINGERS]
            rijen.append([schets(v[h.nr], h.fvol, h.uv, tex, pols - arm * 0.085, 0.125, r, arm, 620, 620, li) for r in (rug, -rug, KADER[0], -KADER[0])])
            titels.append([f"{wie}: {k}" for k in ("handrug", "handpalm", "pinkkant", "duimkant")])
        paneel(rijen, titels, uitpad("hand_botten"))
    if not set(wat) - {"botten"}:
        return
    if "naast" in wat:
        delen = {}
        for wie, blend in (("v3", p.bron), ("nu", p.werkblend)):
            sc, neem, sk = haar.opstelling(p, blend, donker=(0.86, 0.86, 0.86))
            sc.cycles.samples = 32
            haar.zichtbaar("kaarten")
            for stand in ("rust", "ontspannen_schort") if wie == "nu" else ("rust",):
                if stand != "rust":
                    sk.animation_data.action = bpy.data.actions["ST_" + stand]
                    sc.frame_set(1)
                M = np.array(sk.pose.bones["middle_01_l"].head)
                bpy.context.view_layer.update()
                M = np.array(sk.pose.bones["middle_01_l"].head)
                delen[wie, stand] = [neem(M, 0.17, hoek, 0, True, 520, 520) for _, hoek, _, _ in REFVAK.values()]
        ref_ = [refhand(n, x, y, 0.17, 520, 520) for n, _, x, y in REFVAK.values()]
        k = list(REFVAK)
        paneel([ref_, delen["v3", "rust"], delen["nu", "rust"], delen["nu", "ontspannen_schort"]], [[f"{w}, {q}" for q in k] for w in ("referentie", "v3 (voor), rust", "nu, rust", "nu, ontspannen_schort")], uitpad("hand_naast_referentie"))
    sc, neem, sk = haar.opstelling(p, p.werkblend, donker=(0.86, 0.86, 0.86))
    sc.cycles.samples = 24
    haar.zichtbaar("kaarten")
    cam = sc.camera.data

    def stand(a):
        zet_actie(sk, a)

    if "standen" in wat:
        verberg = [o for o in bpy.data.objects if o.type in ("MESH", "CURVES") and o.name != LIJF and not o.hide_render]
        for o in verberg:
            o.hide_render = True
        cam.clip_start, cam.clip_end = 4 - 0.16, 4.25  # alleen de hand: snij de rest van het lichaam weg
        sc.cycles.samples = 40
        kijk = (("handrug", 82, 43), ("handpalm", -98, -43), ("duimkant", -42, 0), ("knokkels", 38, -48))
        rijen, titels = [], []
        for a in ("ST_vuist_l", "ST_hand_open_l", "ST_greep_l"):
            stand(a)
            M = np.mean([np.array(sk.pose.bones[b].head) for b in ("middle_01_l", "ring_01_l", "index_02_l", "thumb_02_l")], 0)
            rijen.append([neem(M, 0.115 if "open" in a else 0.085, h_, e, True, 560, 560) for _, h_, e in kijk])
            titels.append([f"{a}, {n}" for n, _, _ in kijk])
        paneel(rijen, titels, uitpad("hand_standen"))
        for o in verberg:
            o.hide_render = False
        cam.clip_start, cam.clip_end = 0.1, 100
        sc.cycles.samples = 24
    if "stoot" in wat:
        rijen, titels = [], []
        verberg = [o for o in bpy.data.objects if o.name.startswith("LV01_schort_") and not o.hide_render]
        for o in verberg:  # de schort volgt alleen de acties SCHORT_*
            o.hide_render = True
        rij, tit, dicht, td = [], [], [], []
        for a in ("ST_stoot_links", "ST_stoot_links_vuist"):
            stand(a)
            for hoek in (0, 60):
                rij.append(neem((0, -0.15, 0.93), 0.98, hoek, 3, True, 620, 760)), tit.append(f"{a}, {'van voren' if not hoek else 'van opzij'}")
            M = np.array(sk.pose.bones["middle_01_l"].head)
            for hoek in (0, 60):
                dicht.append(neem(M, 0.13, hoek, 5, True, 620, 760)), td.append(a + ", dichtbij")
        paneel([rij, dicht], [tit, td], uitpad("stoot_met_vuist"))
        for o in verberg:
            o.hide_render = False
    if "batterij" in wat:
        for o in bpy.data.objects:
            if o.name.startswith("LV01_schort_"):
                o.hide_render = True
        rijen, titels = [], []
        cam.clip_start = 0.1
        for a in (None, "ST_hurkzit", "ST_hoge_trap", "ST_uitval"):
            rij, tit = [], []
            stand(a)
            P = np.array(sk.pose.bones["pelvis"].matrix) @ np.linalg.inv(np.array(sk.data.bones["pelvis"].matrix_local))
            M = (P @ np.r_[-0.13, -0.07, 1.06, 1])[:3]
            for met in (False, True):
                for f in sk.animation_data.drivers:
                    f.mute = not met
                if not met:
                    sk.pose.bones[BOT].matrix_basis.identity()
                bpy.context.view_layer.update()
                for hoek, n in ((-20, "voren"), (-90, "rechts")):
                    arm_ = [o for o in bpy.data.objects if o.name.startswith("LV01_arm_") and not o.hide_render]
                    if hoek == -90:  # de robotarm hangt ervoor
                        for o in arm_:
                            o.hide_render = True
                    rij.append(neem(M, 0.24, hoek, 12, True, 520, 520))
                    for o in arm_:
                        o.hide_render = False
                    tit.append(f"{(a or 'rust').replace('ST_', '')}, {n}, {'met' if met else 'zonder'} hulpbot{', robotarm verborgen' if hoek == -90 else ''}")
            rijen.append(rij), titels.append(tit)
        paneel(rijen, titels, uitpad("batterij_standen"))


def stap_bewaar(p):
    """De blend in de uitvoermap; met --kopie gaat alles ook naar die netwerkmap. Na twaalf seconden teruggelezen op controlesom."""
    import hashlib
    import shutil
    import time

    from PIL import Image

    def som(f):  # beelden op hun beeldpunten: de netwerkmap zet zelf een herkomstlabel (C2PA) in elke jpg
        return hashlib.sha1(np.asarray(Image.open(f)).tobytes() if f.endswith(".jpg") else open(f, "rb").read()).hexdigest()

    if os.path.exists(p.blend):
        os.remove(p.blend)
    try:
        os.link(p.werkblend, p.blend)
    except OSError:
        shutil.copyfile(p.werkblend, p.blend)
    paren = [(p.werkblend, p.blend)]
    if p.kopie:
        os.makedirs(os.path.join(p.kopie, "beelden"), exist_ok=True)
        for f in [os.path.basename(p.blend), "cijfers.json"] + ["beelden/" + f for f in sorted(os.listdir(p.beelden))]:
            shutil.copyfile(os.path.join(p.uit, f), os.path.join(p.kopie, f))
            paren.append((os.path.join(p.uit, f), os.path.join(p.kopie, f)))
    time.sleep(12)
    for a, b in paren:
        print("  teruggelezen", b, "gelijk:", som(a) == som(b), flush=True)


STAPPEN = {"haal": stap_haal, "hand": stap_hand, "bouw": stap_bouw, "meten": stap_meten, "kast": stap_kast, "beelden": stap_beelden, "bewaar": stap_bewaar}


def main(argv):
    import time

    argv, optie = list(argv), {"--werk": None, "--naam": "personage_hand_v1", "--kopie": None}
    for k in optie:
        if k in argv:
            i = argv.index(k)
            optie[k] = argv[i + 1]
            del argv[i : i + 2]
    import bpy

    bpy.context.preferences.filepaths.save_version = 0
    p = Paden(*argv[:2], optie["--werk"], optie["--naam"])
    p.kopie = optie["--kopie"]
    for stap in argv[2:] or list(STAPPEN):
        print("==", stap, flush=True)
        naam, _, wat = stap.partition(":")
        t = time.time()
        STAPPEN[naam](p, *([wat.split(",")] if wat else []))
        print("   klaar in", round(time.time() - t), "s", flush=True)
        if naam != "bewaar":
            f = os.path.join(p.uit, "cijfers.json")
            oud = json.load(open(f)).get("duur_s", {}) if os.path.exists(f) else {}
            p.cijfers(duur_s={**oud, stap: round(time.time() - t)})


if __name__ == "__main__":
    main(sys.argv[1:])
