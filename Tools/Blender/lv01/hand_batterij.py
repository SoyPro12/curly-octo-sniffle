"""LV01: de linkerhand op Manny's vingerbotten, een vorm die de vuist sluit, en twee hulpbotten voor de batterij aan de riem.

Eén run vanuit een lege werkmap maakt alles (bpy 5.x, alleen Cycles op de CPU):

    python hand_batterij.py <personage_schort_v3.blend> <uitmap> [--werk <map>] [--naam personage_hand_v3] [--kopie <map>] [--vorige <map>] [stappen]

De bron wordt alleen gelezen. Zonder stappen draaien ze allemaal, in deze volgorde:

    haal       leest wat nodig is uit de blend naar de werkmap, met een afdruk van alle objecten, botten en acties
    hand       vervormt de linkerhand en maakt haar gewichten
    vorm       rekent de correctievorm uit die de vuist dichtmaakt
    kleur      haalt de ingebakken schaduw tussen de vingers uit een kopie van de kleurkaart
    bouw       zet punten, gewichten, correctievorm, kleurkaart, de twee botten, de regels en de vier nieuwe acties in een nieuwe blend
    meten      leest die blend terug: wat is er veranderd, liggen de gewrichten op de botten, hoe vervormt de hand
    kast       de batterij, haar lussen, de slang en de rok van de schort in elke stand, zonder en met het hulpbot
    vergelijk  dikte, sluiting van de vuist, vliezen en lussen; met --vorige (map met blend en cijfers.json van een eerdere ronde) naast die ronde
    beelden    de bladen; één blad kan met beelden:vuist, stoot, slang, standen, naast of botten (de laatste twee draaien alleen op verzoek)
    bewaar     de blend in de uitmap, en met --kopie alles naar die map, teruggelezen op controlesom (beelden op hun beeldpunten)

DE HAND. In MODEL staat waar de gewrichten van het model liggen, afgelezen uit de plooien. Per vinger legt een rij matrices elk
kootje op het bot van Manny: de lengte volgt het bot, de dikte blijft die van het model (DIKTE). De vervorming loopt uit over
OVERGANG onderarm. Punten, vlakken, UV en materialen houden hun volgorde. De gewichten zijn voor de hele hand nieuw, hoogstens
MEEST botten per punt. In het vlies loopt de ene vinger over STRIJK_VLIES in de andere over, zodat er bij spreiden geen plooi trekt.
Nieuwe acties: ST_vuist_l, ST_hand_open_l, ST_greep_l (steel van 3 cm, zie STEEL) en ST_stoot_links_vuist. Bij een gebogen knokkel
doet spreiden bijna niets; de vingers liggen in de vuist naast elkaar door het eerste kootje te rollen.

DE VUIST DICHT. ST_vuist_l buigt verder dan de huid toelaat; de vorm (shape key) LV01_K_vuist_l op LV01_T_lichaam lost dat op: huid die in
ander weefsel steekt wijkt, kieren vullen zich, en het volume per kootje blijft op peil. Ze raakt alleen punten van de linkerhand en
hoort bij de acties met deze vuist. De driver, volledig:

    buiging(bot) = 2 * atan2(q.z, q.w) in graden, q = lokale draaiing van het bot tegenover zijn ruststand, met w >= 0
    gemiddelde   = (buiging(index_01_l) + buiging(middle_01_l) + buiging(ring_01_l) + buiging(pinky_01_l)) / 4
    waarde       = clamp((gemiddelde - 45) / 19, 0, 1)

De vuist staat op 64,5 graden (waarde 1), de greep op 36,4 (waarde 0), de open hand op -22 en alle oudere acties op 0. In Unreal wordt de vorm
een morph target: zet de waarde op een curve met dezelfde naam. Zonder die waarde steken de vingers in ST_vuist_l tot 13 mm in de palm.

DE KLEURKAART. In de kaart van het model zit schaduw tussen de vingers gebakken. De stap kleur haalt ze op naar de huidkleur eromheen,
alleen in de UV-eilanden van de linkerhand (plus een rand van twee beeldpunten), in een nieuwe kaart Color_hand_l in hetzelfde materiaal.
De oude kaart blijft in de blend.

DE BATTERIJ. Nieuw bladbot LV01_batterij onder pelvis, kop op (-0.1170, -0.0825, 1.1160) m: midden tussen de twee lussen, waar ze over de
riem vouwen. De kast scharniert daar en schuift niet. De lussen dragen boven de gewichten van de riem eronder en onder die van het bot, en
buigen in de 34 mm ertussen.
Een tweede bladbot onder pelvis, LV01_batterij_slang, kop op (-0.1837, -0.0086, 1.0603) m, draagt de slang boven de aansluiting. Het gebruikt
dezelfde f. De slang loopt vanaf de kast van het eerste bot over op het tweede en daarna in haar oude gewichten. De regels, volledig:

    buiging = 2 * atan2(q.z, q.w) in graden, q = lokale draaiing van thigh_r tegenover zijn ruststand, met w >= 0
    f       = clamp((buiging - 50) / 70, 0, 1)
    LV01_batterij:        hoek = f * 78 graden om de x-as van het bot
    LV01_batterij_slang:  hoek = f * 32 graden om de x-as van het bot (0,410 keer die van LV01_batterij)

Geen verschuiving en geen andere assen. Tot 50 graden buiging beweegt er niets, vanaf 120 graden staat alles stil. In rust is de x-as van
LV01_batterij (-0.6571, 0.5916, -0.4672) en die van LV01_batterij_slang (-0.9317, 0.3567, 0.0692), in de assen van het personage (x = zijn
links, y = naar achteren, z = omhoog); beide draaien mee met pelvis.

In Unreal hoort de driver niet bij de export: maak de regel daar na (Control Rig of een Transform Bone in de AnimGraph na de rest van de
houding). q is de lokale draaiing van thigh_r maal de omgekeerde van die in de referentiehouding, met de referentie links:
inverse(referentie) * nu. Blender en Unreal hebben een andere draairichting; controleer het teken van buiging en hoek met een hurkzit.
De getallen staan ook in cijfers.json onder "batterijbot", "slangbot" en "vuistvorm".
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
    def __init__(self, bron, uit, werk=None, naam="personage_hand_v3"):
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
DIKTE = 0.985  # dikte van de vingers tegenover het model; de lengte volgt Manny, de dikte blijft die van de oude man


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
    np.savez(p.w("skelet.npz"), ouder=[namen.index(q.parent.name) if q.parent else -1 for q in sk.data.bones], namen=namen, M0=M0, standen=acties, D=np.array(D), basis=np.array(basis), rokstanden=rokstand, rokD=np.array(rokD))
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


STRIJK_VLIES = 0.012  # m waarover de ene vinger in de andere overloopt; korter geeft een scherpe plooi in het vlies en in de palm
KERN = 0.90  # vanaf dit deel van het eerste kootje hoort de huid helemaal bij haar eigen vinger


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
        ver = KERN if v != "thumb" else 0.72
        kern |= (d.argmin(1) == i if i == 4 else False) & ((h.v - J[1]) @ a > ver * np.linalg.norm(J[2] - J[1]))
    wie = d.argmin(1)
    for i, v in enumerate(VINGERS):
        J = P[v]
        r = J[2] - J[1]
        ver = KERN if v != "thumb" else 0.72
        kern |= (wie == i) & ((h.v - J[1]) @ r / (r @ r) > ver)
    W = np.eye(5)[wie]
    W = h.strijk(W, STRIJK_VLIES, kern)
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
BAND_RIG = {"thumb": (0.014, 0.008, 0.0055), "rest": (0.012, 0.011, 0.0055, 0.005)}
PALM_RIG = {"thumb": (1.0, 1.8, 1.4), "rest": (1.0, 2.0, 1.6, 1.3)}
MEEST = 4  # botten per punt in de hand
BAND_VORM = {"thumb": (0.012, 0.010, 0.007), "rest": (0.012, 0.016, 0.007, 0.006)}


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
    np.savez(p.w("hand_vorm.npz"), bot=bot, gew=gew, anders=anders, vinger=vinger, kootje=kootje, **{"rug_" + v: mod[v]["dors"] for v in VINGERS}, v0=h.v, v1=v1, f=h.f, lid=lid, wie=wie, C=C, **{"P_" + v: P[v] for v in VINGERS}, **{"Q_" + v: Q[v] for v in VINGERS}, **{"dors_" + v: np.array([E(np.cross(Q[v][i + 1] - Q[v][i], manny[v]["buig"][i])) for i in range(len(Q[v]) - 1)]) for v in VINGERS})


# ================================================================ stap kleur

KLEUR_LANG = 0.012  # m: uit zoveel omliggende, onbeschaduwde huid komt de verwachte huidkleur
KLEUR_KORT = 0.0009  # m: fijner dan dit blijft de tekening van de huid staan
KLEUR_ZONE = (0.16, 0.38)  # bedekking (0 tot 1) waar het ophalen begint en helemaal telt
KLEUR_NAAM = "Color_hand_l"


def bedekking(x, f, lengte=0.045, stralen=96):
    """Welk deel van de halve bol boven elk punt door de hand zelf bedekt is, tot op `lengte`: waar de oude kleurkaart schaduw meekreeg."""
    st, n = L.Straal(x, f), L.puntnormaal(x, f)
    i = np.arange(stralen) + 0.5
    r, a = np.sqrt(i / stralen), i * math.pi * (3 - math.sqrt(5))
    t1 = E(np.cross(n, np.where(np.abs(n[:, :1]) < 0.8, [[1.0, 0, 0]], [[0, 1.0, 0]])))
    t2 = np.cross(n, t1)
    som = np.zeros(len(x))
    for u, w, h in zip(r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / stralen)):
        d = u * t1 + w * t2 + h * n
        o = st.scene.run((x + n * 2e-4).astype(np.float32), d.astype(np.float32), output=1)
        som += np.where(o["primID"] >= 0, np.clip(1 - o["tfar"] / lengte, 0, 1) ** 0.5, 0)
    return som / stralen


def maximum_buur(h, w):
    """Elk punt krijgt het grootste van zichzelf en zijn buren."""
    c = h.A.tocoo()
    uit = w.copy()
    np.maximum.at(uit, c.row, w[c.col])
    return uit


def vlak_straal(uv):
    """Straaltrekker op de uitgevouwen kaart: welk vlak ligt onder een beeldpunt."""
    q = np.c_[uv.reshape(-1, 2), np.zeros(len(uv) * 3)]
    return L.Straal(q, np.arange(len(q)).reshape(-1, 3))


def onder(st, u):
    o = st.scene.run(np.c_[u, np.full(len(u), 1.0)].astype(np.float32), np.tile(np.array([0, 0, -1], np.float32), (len(u), 1)), output=1)
    return o["primID"].astype(int), np.c_[1 - o["u"] - o["v"], o["u"], o["v"]]


def beeldpunten(beeld):
    """De beeldpunten van een ingepakt beeld, zoals ze in het bestand staan."""
    import io

    from PIL import Image

    return np.asarray(Image.open(io.BytesIO(beeld.packed_file.data)).convert("RGB"))


def stap_kleur(p):
    """Haalt de schaduw die tussen de vingers in de kleurkaart gebakken zit weg, in een nieuwe kaart. De oude kaart blijft ongemoeid."""
    import bpy
    from PIL import Image

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    mat = bpy.data.objects[LIJF].data.materials[0]
    beeld = mat.node_tree.nodes["Image Texture"].image
    oud = beeldpunten(beeld)[::-1]  # rij 0 = v 0
    H_, B_ = oud.shape[:2]
    h, z, d = Hand(p), p.lees("hand_vorm"), p.lees("lijf")
    # kleur per punt: gemiddelde van de hoeken van zijn vlakken, elk een stukje naar binnen gelezen
    c, n = np.zeros((len(h.v), 3)), np.zeros(len(h.v))
    for k in range(3):
        u = h.uv[:, k] * 0.7 + h.uv.mean(1) * 0.3
        w = oud[np.clip((u[:, 1] * H_).astype(int), 0, H_ - 1), np.clip((u[:, 0] * B_).astype(int), 0, B_ - 1)] / 255.0
        i = h.nr[h.fvol[:, k]]
        n += np.bincount(i, minlength=len(n))
        for q in range(3):
            c[:, q] += np.bincount(i, w[:, q], len(n))
    c /= np.maximum(n, 1)[:, None]
    dicht_ = bedekking(h.v, h.f)
    zone = glad((dicht_ - KLEUR_ZONE[0]) / (KLEUR_ZONE[1] - KLEUR_ZONE[0]))
    # alleen vingers, vliezen en de rand van de palm onder de vingers
    ver = np.min([(h.v - z["P_" + v][1]) @ E(z["P_" + v][2] - z["P_" + v][1]) * -1 for v in VINGERS], 0)
    zone = np.clip(h.strijk(zone * glad((0.022 - ver) / 0.012), 0.0015), 0, 1)

    def omgeving(zone):
        w = 0.002 + (1 - zone) ** 2
        return h.strijk(c * w[:, None], KLEUR_LANG) / np.maximum(h.strijk(w[:, None], KLEUR_LANG), 1e-6)

    lang = omgeving(zone)
    kort = h.strijk(c, KLEUR_KORT)
    # losse donkere vlekken en naadlijnen op de zijkanten van de vingers en onder het eerste kootje
    koel = np.array([0.1, 0.5, 0.4])  # roest en schaduw vallen vooral op in groen en blauw
    no, plek = L.puntnormaal(h.v, h.f), np.zeros(len(h.v))
    for i, v in enumerate(VINGERS):
        P = z["P_" + v]
        a = E(P[-1] - P[2])
        # boven op de vinger: middelloodrecht op de as, aan de kant van de rug
        rug = E(z["rug_" + v] - (z["rug_" + v] @ a) * a)
        op, s = no @ rug, (h.v - P[1]) @ E(P[2] - P[1]) / np.linalg.norm(P[2] - P[1])
        zij = glad((1.02 - op) / 0.12) * glad((op + 0.80) / 0.15) * glad((s + 0.45) / 0.15)
        voet = glad((0.62 - s) / 0.12) * glad((0.3 - op) / 0.3)
        plek = np.where((z["vinger"] == i) & (z["kootje"] >= 1), np.maximum(zij, voet), plek)
    vlek = plek * glad(((lang - kort) @ koel / np.maximum(lang @ koel, 0.05) - 0.05) / 0.09)
    zone = np.clip(np.maximum(zone, h.strijk(maximum_buur(h, vlek), 0.0007)), 0, 1)
    lang = omgeving(zone)
    maal = np.clip(np.maximum(lang, 0.02) / np.maximum(kort, 0.02), 0.6, 5) ** (0.92 * zone[:, None])
    # naar beeldpunten: alleen in de eilanden van de hand, met een rand van twee beeldpunten waar geen ander vlak ligt
    m = (np.abs(maal - 1).max(1) > 0.004)[h.nr[h.fvol]].any(1)
    lo = np.floor(h.uv[m].min((0, 1)) * [B_, H_]).astype(int) - 3
    hi = np.ceil(h.uv[m].max((0, 1)) * [B_, H_]).astype(int) + 3
    gx, gy = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], B_)), np.arange(max(lo[1], 0), min(hi[1], H_)))
    gx, gy = gx.ravel(), gy.ravel()
    kies = np.zeros((H_, B_), bool)
    q = (h.uv[m].mean(1) * [B_, H_]).astype(int)
    kies[np.clip(q[:, 1], 0, H_ - 1), np.clip(q[:, 0], 0, B_ - 1)] = True
    from scipy.ndimage import maximum_filter

    kies = maximum_filter(kies, 25)
    k = kies[gy, gx]
    gx, gy = gx[k], gy[k]
    u = np.c_[(gx + 0.5) / B_, (gy + 0.5) / H_]
    sh = vlak_straal(h.uv)
    f, b = onder(sh, u)
    handvlak = np.zeros(len(d["f"]), bool)
    inhand = np.zeros(len(d["v"]), bool)
    inhand[h.pt] = True
    handvlak = inhand[d["f"]].all(1)
    # andere vlakken die deze kaart gebruiken: de rest van het lichaam (niet de schouderkap, die heeft een eigen kaart) en andere objecten
    uv2 = []
    for o in bpy.data.objects:
        if o.type != "MESH" or mat.name not in [q.name for q in o.data.materials if q]:
            continue
        me = o.data
        me.calc_loop_triangles()
        eigen = L._haal(me.loop_triangles, "material_index", 1, np.int32) == [q.name if q else "" for q in me.materials].index(mat.name)
        if o.name == LIJF:
            eigen &= ~handvlak
        uv2.append(L._haal(me.uv_layers[0].data, "uv", 2, np.float32)[L._haal(me.loop_triangles, "loops", 3, np.int32)[eigen]])
    ander, _ = onder(vlak_straal(np.concatenate(uv2)), u)
    rand = np.zeros(len(u), bool)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
        leeg = np.flatnonzero((f < 0) & (ander < 0))
        f2, b2 = onder(sh, u[leeg] + [dx / B_, dy / H_])
        r = f2 >= 0
        f[leeg[r]], b[leeg[r]], rand[leeg[r]] = f2[r], b2[r], True
    goed = (f >= 0) & (ander < 0)
    g = (maal[h.nr[h.fvol[f[goed]]]] * b[goed][..., None]).sum(1)
    nieuw = oud.copy()
    y, x = gy[goed], gx[goed]
    nieuw[y, x] = np.clip(np.round(oud[y, x] * g), 0, 255).astype(np.uint8)
    anders = (nieuw != oud).any(2)
    Image.fromarray(nieuw[::-1]).save(p.w("kleur_hand.png"), compress_level=6)
    np.savez(p.w("hand_kleur.npz"), zone=zone, maal=maal, bedekt=dicht_)
    binnen = np.zeros_like(anders)
    binnen[y[~rand[goed]], x[~rand[goed]]] = True
    mag = np.zeros((H_, B_), np.uint8)
    mag[y, x] = 255
    Image.fromarray(mag[::-1]).save(p.w("kleur_mag.png"))  # hier mocht de kaart veranderen
    helder = lambda q: float(np.median((q @ [0.299, 0.587, 0.114])))
    open_ = (zone < 0.02) & (h.t > 0.04)
    kern = zone > 0.6
    c2 = c * maal
    p.cijfers(kleurkaart=netjes({"oude_kaart": beeld.name, "nieuwe_kaart": KLEUR_NAAM, "beeldpunten_totaal": H_ * B_, "beeldpunten_gewijzigd": int(anders.sum()), "waarvan_in_de_eilanden_van_de_linkerhand": int((anders & binnen).sum()), "waarvan_in_de_rand_van_2_beeldpunten_eromheen": int((anders & ~binnen).sum()),
              "beeldpunten_overgeslagen_omdat_er_ook_een_ander_vlak_ligt": int(((f >= 0) & (ander >= 0)).sum()), "helderheid_mediaan": {"open_huid_van_de_hand": helder(c[open_]), "tussen_de_vingers_voor": helder(c[kern]), "tussen_de_vingers_na": helder(c2[kern])}, "donkerste_5_%_tussen_de_vingers": {"voor": float(np.percentile(c[kern] @ [0.299, 0.587, 0.114], 5)), "na": float(np.percentile(c2[kern] @ [0.299, 0.587, 0.114], 5))}}))


# ================================================================ standen van de hand

# Graden per bot, bovenop de ruststand van Manny: (buigen, spreiden naar de duimkant, rollen). De eerste rij van een vinger is de middenhand.
HANDSTANDEN = {
    "vuist_l": {  # bij een gebogen knokkel zet rollen de vingers naast elkaar, niet spreiden; de correctievorm (stap vorm) maakt hem dicht
        "thumb": ((11.9, 34, 36), (6.3, 0, 0), (35.2, 0, 0)),
        "index": ((0, 0, 0), (58, 0, -9), (90, 0, 0), (60, 0, 0)),
        "middle": ((0, 0, 0), (64, 0, -3), (95, 0, 0), (62, 0, 0)),
        "ring": ((0, 0, 0), (66, 0, 2), (96, 0, 0), (62, 0, 0)),
        "pinky": ((0, 0, 0), (70, 0, 10), (95, 0, 0), (68, 0, 0)),
    },
    "hand_open_l": {
        "thumb": ((-10, -4, 0), (-9, 0, 0), (-6, 0, 0)),
        "index": ((0, 0, 0), (-22, 9, 0), (-13, 0, 0), (-9, 0, 0)),
        "middle": ((0, 0, 0), (-26, 1, 0), (-16, 0, 0), (-7, 0, 0)),
        "ring": ((0, 0, 0), (-25, -7, 0), (-15, 0, 0), (-10, 0, 0)),
        "pinky": ((0, 0, 0), (-16, -14, 0), (-17, 0, 0), (-6, 0, 0)),
    },
    "greep_l": {
        "thumb": ((2.8, 33.8, 9.6), (49.8, 0, 0), (49.9, 0, 0)),
        "index": ((0, 0, 0), (26.4, 0, -5.9), (42.8, 0, 0), (27.1, 0, 0)),
        "middle": ((0, 0, 0), (37.7, 0, -3), (43.0, 0, 0), (19.1, 0, 0)),
        "ring": ((0, 0, 0), (45.7, 0, 1.5), (43.8, 0, 0), (14.4, 0, 0)),
        "pinky": ((0, 0, 0), (35.9, 0, 9.8), (54.3, 0, 0), (15.2, 0, 0)),
    },
}


# De steel van 3 cm in ST_greep_l, in het kader van de hand in rust (naar de pink, naar de handpalm, naar de arm; mm
# vanaf de pols): een punt op zijn hartlijn en zijn richting.
STEEL = {"punt_mm": [0, 33.8, -80.8], "richting": [1, -0.1, 0.35], "straal_mm": 15}


def steelas(z):
    """Punt (tegenover de pols) en richting van de steel in de ruimte van het personage, met de hand in rust."""
    K = E((z["C"][:3, :3] @ KADER.T).T)
    return np.array(STEEL["punt_mm"]) @ K * 1e-3, E(np.array(STEEL["richting"], float)) @ K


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


# ================================================================ stap vorm: de vuist dichtmaken

VORM = "LV01_K_vuist_l"
VORM_VAN, VORM_OVER = 45.0, 19.0  # graden: gemiddelde buiging van de vier eerste kootjes waar de vorm begint, en over hoeveel ze vol wordt


def vormwaarde(stand):
    """Waarde van de correctievorm bij een handstand (graden per bot zoals in HANDSTANDEN)."""
    return min(max((sum(stand[v][1][0] for v in VINGERS[1:]) / 4 - VORM_VAN) / VORM_OVER, 0.0), 1.0)


class Sluiter:
    """Maakt een gebogen hand dicht: huid die in ander weefsel steekt wijkt, kieren tussen vingers en palm vullen zich."""

    def __init__(self, h, z, ref):
        from scipy.sparse import diags, identity
        from scipy.sparse.linalg import splu

        self.h, self.f, vi, ko = h, h.f, z["vinger"], z["kootje"]
        h.strijk(np.zeros((len(h.v), 1)), 0.001)  # maakt h.A en h.r2
        n = len(h.v)
        Lp = identity(n) - diags(1 / np.maximum(np.asarray(h.A.sum(1)).ravel(), 1)) @ h.A
        self.zacht = splu((identity(n) + diags(0.004**2 * 4 / np.maximum(h.r2, 1e-8)) @ Lp).tocsc()).solve
        deel = [(vi == i) & (ko >= 2) for i in range(5)]
        stuk = lambda m: self.f[m[self.f].all(1)]
        # wie wordt tegen wat gemeten: vinger tegen de rest, de rest tegen de vinger, en vingertop tegen het eigen eerste kootje
        self.paren = [(np.flatnonzero(m), self.f[~m[self.f].any(1)], None) for m in deel] + [(np.flatnonzero((h.t > 0) & ~m), stuk(m), np.flatnonzero(m)) for m in deel]
        for i in range(1, 5):
            a, b = (vi == i) & (ko == 2), (vi == i) & (ko == 4)
            self.paren += [(np.flatnonzero(b), stuk(a), None), (np.flatnonzero(a), stuk(b), None)]
        self.nr = np.zeros(n, int)  # 0 = palm en handrug, anders tiental = vinger, eenheid = kootje
        for i, m in enumerate(deel):
            self.nr[m] = 10 * (i + 1) + ko[m]
        self.kootjes = [((vi == i) & (ko == j), stuk((vi == i) & (ko == j))) for i in range(5) for j in range(2, 4 if i == 0 else 5)]
        self.inhoud = [kootjevolume(ref, g) for _, g in self.kootjes]

    def diepten(self, x):
        d = np.zeros(len(x))
        for k, g, bij in self.paren:
            if bij is not None:
                k = k[np.linalg.norm(x[k] - x[bij].mean(0), axis=1) < 0.05]
            d[k] = np.maximum(d[k], diepte(x[k], *dicht(x, g), 0.03))
        return d

    def normaal(self, x):
        return E(self.zacht(L.puntnormaal(x, self.f)))

    def kieren(self, x, tot):
        """Afstand langs de huidnormaal tot een vlak van een ander deel dat ertegenover ligt; oneindig waar er geen is."""
        st, n, nf = L.Straal(x, self.f), L.puntnormaal(x, self.f), L.vlaknormaal(x, self.f)
        k = np.flatnonzero(self.h.t > 0.03)
        o = st.scene.run((x[k] + n[k] * 3e-4).astype(np.float32), n[k].astype(np.float32), output=1)
        F, t = o["primID"].astype(int), o["tfar"]
        r = (F >= 0) & (t < tot) & ((E(nf[F]) * n[k]).sum(1) < -0.3) & (self.nr[k] != self.nr[self.f[F, 0]])
        uit = np.full(len(x), np.inf)
        uit[k[r]] = t[r] + 3e-4
        return uit

    def begrensd(self, u):
        return u * np.minimum(1, 0.0012 / np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9))

    def duw(self, x):
        """Eén stap uit elkaar: de palm wijkt het meest, en een kootje dat volume verliest zet uit waar het vrij ligt."""
        d = self.diepten(x)
        a = np.maximum(d - 0.0003, 0) * 2.2 * np.where(self.nr == 0, 0.8, np.where(self.nr < 20, 0.4, 0.2))
        vrij = 1 - np.clip(self.zacht((d > 0).astype(float)[:, None])[:, 0] * 1.5, 0, 1)
        F = x[self.f]
        op = np.linalg.norm(np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]), axis=1) / 2
        op = sum(np.bincount(self.f[:, k], op, len(x)) for k in range(3)) / 3
        for (m, g), v0 in zip(self.kootjes, self.inhoud):
            t = (0.95 * v0 - kootjevolume(x, g)) / max((op * vrij * m).sum(), 1e-9)
            a = a - min(max(t, 0), 0.0004) * 0.7 * m * vrij
        return x + self.begrensd(self.zacht(-a[:, None] * self.normaal(x))), d

    def sluit(self, x):
        for it in range(24):
            x, d = self.duw(x)
            if it % 6 == 0:
                print("   uit elkaar", it, "diepst", round(d.max() * 1e3, 2), "mm", flush=True)
        los = x.copy()
        for it in range(6):
            k = self.kieren(x, 0.008)
            w = np.where(self.nr > 0, 0.3, 0.7) * (1 - np.clip(self.zacht((self.diepten(x) > 0.0009).astype(float)[:, None])[:, 0] * 4, 0, 1))
            x = x + self.begrensd(self.zacht(np.where(np.isfinite(k), w * np.where(np.isfinite(k), k, 0), 0)[:, None] * self.normaal(x)))
            x = self.duw(self.duw(x)[0])[0]
        for _ in range(8):  # waar het dichtmaken te diep ging: terug naar de stand ervoor
            d = self.diepten(x)
            if d.max() < 0.0013:
                break
            x = x + np.clip(self.zacht((d > 0.0011).astype(float)[:, None]) * 6, 0, 1) * (los - x)
        print("   dicht, diepst", round(self.diepten(x).max() * 1e3, 2), "mm", flush=True)
        return x


def stap_vorm(p):
    """De correctievorm voor ST_vuist_l: rekent haar uit in de gebogen stand en legt haar terug in de ruststand."""
    h, z, s = Hand(p), p.lees("hand_vorm"), p.lees("skelet")
    namen = s["namen"].tolist()
    D = handmatrices(handbasis(HANDSTANDEN["vuist_l"], namen), namen, s["M0"], s["ouder"])
    x = R.vervorm(z["v1"], z["bot"], z["gew"], D)
    y = Sluiter(h, z, z["v1"]).sluit(x)
    M = np.einsum("ij,ijab->iab", z["gew"], D[z["bot"].astype(int)][:, :, :3, :3])
    u = np.linalg.solve(M, (y - x)[..., None])[..., 0] * glad(h.t / 0.01)[:, None]
    u[np.linalg.norm(u, axis=1) < 1e-6] = 0
    np.savez(p.w("vuist_vorm.npz"), u=u)


# ================================================================ de batterij

BOT = "LV01_batterij"
# Plek van het bot: midden tussen de twee lussen, waar ze boven over de riem vouwen. Daar scharniert de kast; schuiven doet ze niet.
KOP = np.array([-0.1170, -0.0825, 1.116])
EIND_DRAAI = 78.0 * E(np.array([-0.6568, 0.5914, -0.4670]))  # draaivector in graden, in de ruimte van het bekken: van het been weg en wat naar achteren
DREMPEL, VOL = 50.0, 120.0  # graden buiging van de dij waar de beweging begint en klaar is
LUS = (1.080, 1.114)  # hoogte (m) in rust waartussen het gewicht van een lus van dit bot (onder) naar dat van de riem (boven) overgaat
LUSTOP = 1.113  # vanaf deze hoogte is het de bovenkant van de lus, die op de riem ligt
# Het tweede bot draagt het stuk slang boven de aansluiting: zelfde f, eigen as door een eigen punt, kleinere hoek. Kop en as zijn gezocht op een
# ruime, ronde bocht zonder doordringing (hurkzit, de weg ernaartoe en dijbuiging tot 120 graden).
BOT2 = "LV01_batterij_slang"
KOP2 = np.array([-0.1837, -0.0086, 1.0603])
EIND_DRAAI2 = 32.0 * E(np.array([-0.9317, 0.3567, 0.0691]))  # draaivector in graden, in de ruimte van het bekken
# m langs de slang vanaf de kast: het aandeel van een bot is glad(1 - (s - eerste) / tweede), dus het loopt vanaf het eerste getal over het tweede uit
SLANG_MEE = (0.0040, 0.0480)  # het bot van de kast; de slang komt rond 12 mm uit de aansluiting, waar het tweede bot vrijwel gelijk meebeweegt
SLANG_MEE2 = (0.0660, 0.0558)  # het tweede bot, over wat het eerste laat; daarna houdt de slang haar oude gewichten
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


def botstand(f, kop=KOP, eind=EIND_DRAAI):
    """Vervorming van een van de twee botten bij aandeel f, in de ruimte van het bekken in rust."""
    hoek = np.linalg.norm(eind)
    T = np.eye(4)
    T[:3, :3] = R.rot(eind / hoek, hoek * f)
    T[:3, 3] = kop - T[:3, :3] @ kop
    return T


def botstand2(f):
    return botstand(f, KOP2, EIND_DRAAI2)


def maak_bot(sk, naam, kop, eind):
    """Een bladbot onder pelvis: zijn x-as is de draaias."""
    import bpy
    from mathutils import Matrix, Vector

    as_ = E(eind)
    langs = E(np.array([0, 0, -1.0]) - (np.array([0, 0, -1.0]) @ as_) * as_)  # het bot wijst zoveel mogelijk omlaag
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    sk.hide_set(False)
    bpy.context.view_layer.objects.active = sk
    bpy.ops.object.mode_set(mode="EDIT")
    e = sk.data.edit_bones.new(naam)
    e.head, e.tail = Vector(kop), Vector(kop + langs * 0.08)
    e.parent, e.use_connect = sk.data.edit_bones["pelvis"], False
    z = np.cross(as_, langs)
    e.align_roll(Vector(z))
    bpy.ops.object.mode_set(mode="OBJECT")
    b = sk.data.bones[naam]
    b.use_deform = True
    M = np.array(b.matrix_local)[:3, :3]
    assert abs(M[:, 0] @ as_ - 1) < 1e-5, M[:, 0] @ as_
    pb = sk.pose.bones[naam]
    pb.rotation_mode = "XYZ"
    hoek = float(np.linalg.norm(eind))
    aandeel = f"min(max((degrees(2*atan2(z,w))-{DREMPEL:g})/{VOL - DREMPEL:g},0),1)"
    d = pb.driver_add("rotation_euler", 0).driver
    d.type = "SCRIPTED"
    for var, kanaal in (("w", "ROT_W"), ("z", "ROT_Z")):
        v = d.variables.new()
        v.name, v.type = var, "TRANSFORMS"
        t = v.targets[0]
        t.id, t.bone_target, t.transform_type, t.transform_space, t.rotation_mode = sk, "thigh_r", kanaal, "LOCAL_SPACE", "QUATERNION"
    d.expression = f"{math.radians(hoek):.6f}*{aandeel}"
    return {"bot": naam, "ouder": "pelvis", "plek_m": np.round(kop, 5).tolist(), "draaias_in_het_bekken": np.round(as_, 5).tolist(), "draaias_in_het_bot": "x", "hoek_eindstand_graden": round(hoek, 2), "schuif_mm": 0,
            "regel": "f = clamp((buiging - %g) / %g, 0, 1); hoek = f * %g graden om de x-as van het bot; geen verschuiving" % (DREMPEL, VOL - DREMPEL, round(hoek, 2)),
            "buiging": "2 * atan2(q.z, q.w) in graden, met q = de lokale draaiing van thigh_r ten opzichte van zijn ruststand (w niet negatief)",
            "drijver": d.expression}


def slanglijn(v):
    """Hartlijn van de slang uit haar ringen van 24 punten."""
    n = len(v) // 24
    return v[: n * 24].reshape(n, 24, 3).mean(1)


def batterijgewichten(p, namen):
    """Aandeel van de twee nieuwe botten per punt van elk deel; de rest van het gewicht van pelvis blijft bij pelvis."""
    from scipy.spatial import cKDTree

    d = p.lees("batterij")
    wie, dn = d["wie"], d["namen"].tolist()
    bekken = np.where(d["bot"] == namen.index("pelvis"), d["gew"], 0).sum(1)
    lijn = slanglijn(d["v"][wie == dn.index("LV01_K_batterij_slang")])
    lang = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lijn, axis=0), axis=1))]
    boom, uit = cKDTree(lijn), {}
    for i, n in enumerate(dn):
        m = wie == i
        if "_lussen" in n:  # boven vast op de riem (zie riemgewichten), onder mee met de kast
            uit[n] = np.c_[bekken[m] * glad((LUS[1] - d["v"][m, 2]) / (LUS[1] - LUS[0])), np.zeros(m.sum())]
            continue
        if bekken[m].min() > 0.999 and not any(k in n for k in ("_slang", "_tape")):
            uit[n] = np.c_[np.ones(m.sum()), np.zeros(m.sum())]
            continue
        if bekken[m].max() == 0:
            continue
        s = lang[boom.query(d["v"][m])[1]]
        if "slangklem" in n:
            s[:] = np.median(s)  # metaal blijft star
        w1, w2 = (glad(1 - (s - q[0]) / q[1]) for q in (SLANG_MEE, SLANG_MEE2))
        uit[n] = bekken[m][:, None] * np.c_[w1, (1 - w1) * w2]
    return uit


def riemgewichten(p, q):
    """Botten en gewichten van de riem onder elk punt q, hoogstens drie: samen met het nieuwe bot blijft dat bij vier per punt."""
    from scipy.spatial import cKDTree

    d = p.lees("lijf")
    riem = np.unique(d["f"][d["deel"] == RIEMLABEL])
    i = riem[cKDTree(d["v"][riem]).query(q)[1]]
    orde = np.argsort(-d["gew"][i], axis=1, kind="stable")[:, :3]
    b, g = np.take_along_axis(d["bot"][i].astype(int), orde, 1), np.take_along_axis(d["gew"][i].astype(float), orde, 1)
    return b, g / g.sum(1, keepdims=True)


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
    # kleurkaart: een nieuwe kaart in hetzelfde materiaal, de oude blijft in de blend
    knoop = me.materials[0].node_tree.nodes["Image Texture"]
    oud_beeld = knoop.image
    beeld = bpy.data.images.load(p.w("kleur_hand.png"))
    beeld.name, beeld.colorspace_settings.name, beeld.alpha_mode = KLEUR_NAAM, oud_beeld.colorspace_settings.name, oud_beeld.alpha_mode
    beeld.pack()
    beeld.filepath_raw = "//" + KLEUR_NAAM + ".png"
    knoop.image, oud_beeld.use_fake_user = beeld, True
    # correctievorm voor de vuist, met een driver op de eerste kootjes
    al = [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else []
    if not al:
        o.shape_key_add(name="Basis", from_mix=False)
    vorm = o.shape_key_add(name=VORM, from_mix=False)
    u = p.lees("vuist_vorm")["u"][h.nr]
    cv = co.copy()
    cv[h.pt] = (z["v1"][h.nr] + u).astype(np.float32)
    cv[h.pt[(u == 0).all(1)]] = co[h.pt[(u == 0).all(1)]]
    vorm.data.foreach_set("co", cv.ravel())
    vorm.slider_min, vorm.slider_max, vorm.value = 0, 1, 0
    d = vorm.driver_add("value").driver
    d.type = "SCRIPTED"
    for i, vinger in enumerate(VINGERS[1:]):
        for var, kanaal in (("w", "ROT_W"), ("z", "ROT_Z")):
            q = d.variables.new()
            q.name, q.type = f"{var}{i}", "TRANSFORMS"
            t = q.targets[0]
            t.id, t.bone_target, t.transform_type, t.transform_space, t.rotation_mode = sk, vinger + "_01_l", kanaal, "LOCAL_SPACE", "QUATERNION"
    d.expression = "min(max((degrees(2*(" + "+".join(f"atan2(z{i},w{i})" for i in range(4)) + f"))/4-{VORM_VAN:g})/{VORM_OVER:g},0),1)"
    lengte = np.linalg.norm(cv - co, axis=1)
    vuist = {"naam": VORM, "vormen_die_er_al_waren": al, "punten": int((lengte > 0).sum()), "punten_buiten_de_hand": int((lengte > 0).sum() - (lengte[h.pt] > 0).sum()), "grootste_verschuiving_mm": lengte.max() * 1e3,
             "regel": "waarde = clamp((gemiddelde - %g) / %g, 0, 1); gemiddelde = gemiddelde buiging in graden van index_01_l, middle_01_l, ring_01_l en pinky_01_l" % (VORM_VAN, VORM_OVER),
             "buiging": "2 * atan2(q.z, q.w) in graden, met q = de lokale draaiing van het bot ten opzichte van zijn ruststand (w niet negatief)", "drijver": d.expression}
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
    maat, maat2 = maak_bot(sk, BOT, KOP, EIND_DRAAI), maak_bot(sk, BOT2, KOP2, EIND_DRAAI2)
    maat["lussen"] = "boven %.0f mm hoogte de gewichten van de riem eronder, onder %.0f mm op %s, ertussen vloeiend" % (LUS[1] * 1e3, LUS[0] * 1e3, BOT)
    maat2 |= {"hoek_tegenover_die_van_" + BOT: float(np.linalg.norm(EIND_DRAAI2) / np.linalg.norm(EIND_DRAAI)), "f": "dezelfde f als " + BOT,
              "slang": "s = afstand langs de slang vanaf de kast in m; g(t) = vloeiend van 0 naar 1; w1 = g(1 - (s - %g) / %g) op %s, w2 = (1 - w1) * g(1 - (s - %g) / %g) op %s, elk maal het oude gewicht van pelvis; de rest blijft zoals het was" % (*SLANG_MEE, BOT, *SLANG_MEE2, BOT2)}
    deel = batterijgewichten(p, namen)
    for n, w in deel.items():
        ob = bpy.data.objects[n]
        if "_lussen" in n:
            d = p.lees("batterij")
            b_, g_ = riemgewichten(p, d["v"][d["wie"] == d["namen"].tolist().index(n)])
            w = w[:, 0]
            k = np.round(np.c_[w, g_ * (1 - w[:, None])] * R.STAPJES).astype(int)
            k[np.arange(len(k)), k.argmax(1)] += R.STAPJES - k.sum(1)
            ob.vertex_groups.clear()
            for b in sorted({BOT} | {namen[a] for a in np.unique(b_[k[:, 1:] > 0])}):
                som = k[:, 0] if b == BOT else np.where(b_ == namen.index(b), k[:, 1:], 0).sum(1)
                gr = ob.vertex_groups.new(name=b)
                for a in np.unique(som[som > 0]):
                    gr.add(np.flatnonzero(som == a).tolist(), a / R.STAPJES, "REPLACE")
            continue
        gb, gp = ob.vertex_groups.new(name=BOT), ob.vertex_groups["pelvis"]
        if w[:, 0].min() == 1:
            alle = list(range(len(w)))
            gb.add(alle, 1.0, "REPLACE")
            ob.vertex_groups.remove(gp)
            ob["bone"] = BOT
            continue
        bek = np.array([next((g.weight for g in v.groups if g.group == gp.index), 0.0) for v in ob.data.vertices])
        b0 = np.round(bek * R.STAPJES).astype(int)
        k1 = np.minimum(np.round(w[:, 0] * R.STAPJES).astype(int), b0)
        k2 = np.minimum(np.round(w[:, 1] * R.STAPJES).astype(int), b0 - k1)
        for g_, k in ((gb, k1), (ob.vertex_groups.new(name=BOT2), k2)):
            for a in np.unique(k[k > 0]):
                g_.add(np.flatnonzero(k == a).tolist(), a / R.STAPJES, "REPLACE")
        k = k1 + k2
        for a in np.unique((b0 - k)[k > 0]):
            m = np.flatnonzero((k > 0) & (b0 - k == a)).tolist()
            gp.add(m, a / R.STAPJES, "REPLACE") if a else gp.remove(m)
    for b in sk.pose.bones:
        b.matrix_basis.identity()
    sk.animation_data.action = actie0
    sc.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=p.werkblend, compress=True)
    p.cijfers(batterijbot=netjes(maat), slangbot=netjes(maat2), vuistvorm=netjes(vuist))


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


def doorsnede(x, f, plek, richting, straal):
    """Middellijn van een cirkel met dezelfde oppervlakte als de doorsnede van de vinger (x, f) in `plek`, dwars op `richting`."""
    a = E(richting)
    e1 = E(np.cross(a, [0.3, 0.5, 0.8]))
    e2 = np.cross(a, e1)
    r = x - plek
    t = r @ a
    g = f[((t[f] > 0).any(1) & (t[f] <= 0).any(1)) & (np.linalg.norm(r[f].mean(1), axis=1) < straal)]
    op = 0.0
    for d, q in zip(t[g], np.stack([r @ e1, r @ e2], 1)[g]):
        s = [q[i] + (q[(i + 1) % 3] - q[i]) * d[i] / (d[i] - d[(i + 1) % 3]) for i in range(3) if (d[i] > 0) != (d[(i + 1) % 3] > 0)]
        if d[[i for i in range(3) if (d[i] > 0) != (d[(i + 1) % 3] > 0)][0]] > 0:
            s = s[::-1]
        op += s[0][0] * s[1][1] - s[0][1] * s[1][0]
    return 2 * math.sqrt(abs(op) / 2 / math.pi)


def kootjedikte(h, z, x1):
    """Per kootje de dikte in het midden tegenover de invoer."""
    uit = {}
    for i, v in enumerate(VINGERS):
        P, Q = z["P_" + v], z["Q_" + v]
        m = h.f[(z["wie"] == i)[h.f].any(1)]
        for j in range(1, len(P) - 1):
            a, b = (doorsnede(x, m, (J[j] + J[j + 1]) / 2, J[j + 1] - J[j], 0.022) for x, J in ((h.v, P), (x1, Q)))
            uit[f"{v}_0{j + (v == 'thumb')}"] = {"voor_mm": a * 1e3, "na_mm": b * 1e3, "factor": b / a}
    return uit


def lijnafstand(q, a, b):
    r = b - a
    return float(np.linalg.norm(q - a - np.clip((q - a) @ r / (r @ r), 0, 1) * r))


def stap_meten(p):
    import bpy
    from PIL import Image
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
    oud_kaart = beeldpunten(bpy.data.objects[LIJF].data.materials[0].node_tree.nodes["Image Texture"].image)
    # ---- de nieuwe blend, alles teruggelezen
    bpy.ops.wm.open_mainfile(filepath=p.werkblend)
    sk, o = bpy.data.objects["Armature"], bpy.data.objects[LIJF]
    mat = o.data.materials[0]
    kaart = mat.node_tree.nodes["Image Texture"].image
    k1, mag = beeldpunten(kaart), np.asarray(Image.open(p.w("kleur_mag.png"))) > 0
    ander = (k1 != oud_kaart).any(2)
    c["kleurkaart_teruggelezen"] = {"materiaal": mat.name, "kaart_in_het_materiaal": kaart.name, "beeldpunten_gewijzigd": int(ander.sum()), "gewijzigd_buiten_de_eilanden_van_de_linkerhand_en_hun_rand": int((ander & ~mag).sum()),
                                    "oude_kaart_in_de_blend_gelijk_aan_de_bron": bool(any(i.name != KLEUR_NAAM and i.packed_file and tuple(i.size) == tuple(kaart.size) and np.array_equal(beeldpunten(i), oud_kaart) for i in bpy.data.images if i.name.startswith("Color")))}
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
        "botten_volgorde_gelijk": [b[0] for b in na_afdruk["botten"] if b[0] not in (BOT, BOT2)] == [b[0] for b in oud["botten"]], "nieuwe_botten_op_plaats": {n: [b[0] for b in na_afdruk["botten"]].index(n) for n in (BOT, BOT2)},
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
                 "kootje_lengte_factor": {v: np.linalg.norm(np.diff(z["Q_" + v], axis=0), axis=1) / np.linalg.norm(np.diff(z["P_" + v], axis=0), axis=1) for v in VINGERS}, "vingerdikte_factor": DIKTE, "kootje_dikte": kootjedikte(h, z, x1)}
    dk = [q["factor"] for q in c["vorm"]["kootje_dikte"].values()]
    c["vorm"]["kootje_dikte_kleinste_en_grootste_factor"] = [min(dk), max(dk)]
    e = np.unique(np.sort(L.randen(h.f)[0], 1), axis=0)
    rib = lambda q: np.linalg.norm(q[e[:, 1]] - q[e[:, 0]], axis=1)
    l0, l1 = rib(h.v), rib(x1)
    goed = l0 > 1e-5
    vf = (l1 / np.maximum(l0, 1e-9))[goed]
    c["vorm"]["ribben_rust_na_tegenover_voor"] = {"kleinste": vf.min(), "1_%": np.percentile(vf, 1), "mediaan": np.median(vf), "99_%": np.percentile(vf, 99), "grootste": vf.max()}
    # ---- de correctievorm
    blok = o.data.shape_keys.key_blocks
    co = {k: np.empty(len(rust) * 3, np.float32) for k in ("Basis", VORM)}
    for k in co:
        blok[k].data.foreach_get("co", co[k])
    anders_ = (co["Basis"] != co[VORM]).reshape(-1, 3).any(1)
    waarde = lambda: float(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys.key_blocks[VORM].value) if o.data.shape_keys else 0.0
    c["vorm_teruggelezen"] = {"vormen": [k.name for k in blok], "basis_gelijk_aan_het_lichaam": bool((co["Basis"].reshape(-1, 3) == rust).all()), "punten": int(anders_.sum()), "punten_buiten_de_linkerhand": int((anders_ & ~(inhand & (t > 0))).sum()), "waarde_per_stand": {}}
    # ---- de standen
    lijf = {}
    kern = z["vinger"], z["kootje"]
    hs = {}
    zet_actie(sk, None)
    lijf["rust"] = float(np.abs(vervormd(o)[~handzone] - voor[None][~handzone]).max() * 1e3)
    for a in alle_standen(sk):
        zet_actie(sk, a)
        x = vervormd(o)
        c["vorm_teruggelezen"]["waarde_per_stand"][a] = waarde()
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
    c["handstanden"], c["greep_steel"] = hs, STEEL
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
    pel, bb, bb2 = (namen.index(n) for n in ("pelvis", BOT, BOT2))
    dn = bat["namen"].tolist()
    nb, ng = np.zeros((len(bat["v"]), 8), int), np.zeros((len(bat["v"]), 8), np.float32)
    for i, n in enumerate(dn):
        b, g = gewichten_van(bpy.data.objects[n], namen)
        nb[np.ix_(bat["wie"] == i, range(b.shape[1]))], ng[np.ix_(bat["wie"] == i, range(b.shape[1]))] = b, g
    lus = bat["wie"] == dn.index("LV01_K_batterij_lussen")
    mee = np.where(nb == bb, ng, 0).sum(1)  # aandeel van het nieuwe bot
    kast = (mee > 0.9999) & ~lus
    star = kast | lus  # de kast met haar lussen; de slang wordt apart gemeten
    lustop = lus & (bat["v"][:, 2] > LUSTOP)
    le = np.unique(np.sort(L.randen(bat["f"][lus[bat["f"]].all(1)])[0], 1), axis=0)  # ribben van de lussen
    ll = np.linalg.norm(bat["v"][le[:, 1]] - bat["v"][le[:, 0]], axis=1)
    le, ll = le[ll > 2e-4], ll[ll > 2e-4]

    def beweeg(T, Dp):
        """Kast en lussen met het bot in stand T; Dp = de andere botten in de ruimte van het bekken (de lussen volgen boven de riem)."""
        q = bat["v"] + mee[:, None] * (bat["v"] @ T[:3, :3].T + T[:3, 3] - bat["v"])
        Dp = Dp.copy()
        Dp[bb] = T
        q[lus] = R.vervorm(bat["v"][lus], nb[lus], ng[lus], Dp)
        return q

    fk = bat["f"][star[bat["f"]].all(1)]
    # lichaam rechts, zonder armen en hoofd
    m = (rust[:, 0] < 0.12) & (rust[:, 2] > 0.40) & (rust[:, 2] < 1.36)
    ff = d["f"][m[d["f"]].all(1)]
    lab = d["deel"][m[d["f"]].all(1)]
    u, i = np.unique(ff, return_inverse=True)
    ff = i.reshape(-1, 3)
    riempt = np.unique(ff[lab == RIEMLABEL])
    riembij = riempt[cKDTree(rust[u][riempt]).query(bat["v"][lustop])[1]]  # het punt van de riem onder elk punt van de lusbovenkant
    been = np.array(["thigh_r" in n or "calf_r" in n for n in namen])
    x0, xb, xg = rust[u].astype(float), lbot[u], lgew[u]
    dijpunt = (been[xb] * xg).sum(1) > 0.5
    slang = np.flatnonzero(bat["wie"] == dn.index("LV01_K_batterij_slang"))
    L0 = None
    uit, extra = {}, {}
    # proefstanden: alleen de dij, recht vooruit. Niet in de blend; ze tonen wat de regel doet buiten de bekende standen
    for g in (55, 60, 70, 75, 80, 90, 100, 105, 110, 120):
        i = namen.index("thigh_r")
        T = np.eye(4)
        T[:3, :3] = R.rot((0, 0, 1), g)
        X = M0[i] @ T @ np.linalg.inv(M0[i])
        E_ = np.tile(np.eye(4), (len(namen), 1, 1))
        for j, b in enumerate(sk.data.bones):
            if b.name == "thigh_r" or any(q.name == "thigh_r" for q in b.parent_recursive):
                E_[j] = X
        E_[bb], E_[bb2] = botstand(regel(g)), botstand2(regel(g))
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
        E_[bb], E_[bb2] = E_[pel] @ botstand(regel(bu)), E_[pel] @ botstand2(regel(bu))
        extra[f"onderweg_hurkzit_{int(g * 100)}%"], buig[f"onderweg_hurkzit_{int(g * 100)}%"] = E_, bu
    slangdeel = np.flatnonzero(np.isin(bat["wie"], [i for i, n in enumerate(dn) if "_slang" in n or "_tape" in n]))
    lijnrust = slanglijn(bat["v"][slang])
    langs = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lijnrust, axis=0), axis=1))]
    s_ = langs[cKDTree(lijnrust).query(bat["v"][slangdeel])[1]]
    slangrust = diepte(bat["v"][slangdeel], bat["v"], bat["f"][kast[bat["f"]].all(1)], 0.02)
    aansluiting = s_ < 0.0115
    onder = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lijnrust, axis=0), axis=1))] < 0.17  # het stuk dat het nieuwe bot (deels) volgt

    def dikte(q):
        """Kleinste middellijn van elke ring dwars op de hartlijn, tegenover rust: 1 = rond, klein = platgeknepen."""
        def maat(x):
            r = x[: len(x) // 24 * 24].reshape(-1, 24, 3)
            li = r.mean(1)
            t = E(np.gradient(li, axis=0))
            d = r - li[:, None]
            return np.linalg.svd(d - (d @ t[..., None]) * t[:, None], compute_uv=False)[:, 1]

        return (maat(q) / maat(bat["v"][slang]))[6:-6]

    def bochtstraal(q):
        q = q[::12]
        a, b, c_ = q[:-2], q[1:-1], q[2:]
        opp = np.linalg.norm(np.cross(b - a, c_ - a), axis=1) / 2
        return float((np.linalg.norm(b - a, axis=1) * np.linalg.norm(c_ - b, axis=1) * np.linalg.norm(c_ - a, axis=1) / np.maximum(4 * opp, 1e-12)).min())

    r0 = None
    for naam, Dn in {**D, **extra}.items():
        P = np.linalg.inv(Dn[pel])
        if naam in D and naam != "rust":  # het bot in de blend tegenover de regel in dit script
            fout = max(float(np.abs(P @ Dn[i] - T(regel(buig[naam]))).max()) for i, T in ((bb, botstand), (bb2, botstand2)))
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
            q = beweeg(T, P @ Dn)
            w = diepte(q[star], x, ff, 0.13, st_lijf)
            dk = x[ff].mean(1)
            _, wie = cKDTree(dk).query(q[star][w > 0.0002]) if (w > 0.0002).any() else (0, np.zeros(0, int))
            in_dij = dijpunt[ff[wie, 0]] if len(wie) else np.zeros(0, bool)
            w_ = w[w > 0.0002]
            r[wanneer] = {"diepst_mm": w.max() * 1e3, "diepst_in_dij_mm": w_[in_dij].max() * 1e3 if in_dij.any() else 0.0, "diepst_in_lijf_en_riem_mm": w_[~in_dij].max() * 1e3 if (~in_dij).any() else 0.0, "punten_dieper_dan_2_mm": int((w > 0.002).sum()), "ruimte_tot_robotarm_mm": ka.query(q[kast][::5])[0].min() * 1e3}
            a, _ = cKDTree(x[riempt]).query(q[lus][::3])
            r[wanneer]["lussen_tot_riem_mm"] = {"kleinste": a.min() * 1e3, "mediaan": np.median(a) * 1e3, "grootste": a.max() * 1e3}
        q = beweeg(botstand(regel(buig[naam])), P @ Dn)
        weg = q[lustop] - bat["v"][lustop]
        rek = np.linalg.norm(q[le[:, 1]] - q[le[:, 0]], axis=1) / ll
        r["lussen"] = {"bovenkant_verplaatst_tegenover_de_riem_mm": np.linalg.norm(weg - (x[riembij] - x0[riembij]), axis=1).max() * 1e3, "bovenkant_verplaatst_tegenover_het_bekken_mm": np.linalg.norm(weg, axis=1).max() * 1e3,
                       "rek_van_een_ribbe_99_%": np.percentile(rek, 99), "rek_van_een_ribbe_grootste": rek.max(), "rek_van_een_ribbe_kleinste": rek.min()}
        # slang
        def slangmaat(b, g):
            q = R.vervorm(bat["v"][slang], b[slang], g[slang], P @ Dn)
            li = slanglijn(q)
            st = np.linalg.norm(np.diff(li, axis=0), axis=1)
            kern_ = li[(np.r_[0, np.cumsum(st)] > 0.02) & (np.r_[0, np.cumsum(st)] < st.sum() - 0.02)]
            w = diepte(q, x, ff, st=st_lijf)
            return li, st, {"lengte_mm": st.sum() * 1e3, "kleinste_bochtstraal_mm": bochtstraal(li) * 1e3, "kleinste_bochtstraal_onderste_17_cm_mm": bochtstraal(li[onder]) * 1e3, "diepst_in_het_lijf_mm": w.max() * 1e3, "ruimte_tot_robotarm_mm": ka.query(kern_)[0].min() * 1e3 - 4.5, "smalste_doorsnede": dikte(q).min()}

        for wanneer, b, g in (("slang_zonder_bot", naar[bat["bot"].astype(int)], bat["gew"]), ("slang_met_bot", nb, ng)):
            li, st, w = slangmaat(b, g)
            if naam == "rust":
                r0 = st
            if wanneer == "slang_met_bot":  # tegenover de kast: alles terug in de stand van de kast in rust
                Ti = np.linalg.inv(botstand(regel(buig[naam])))
                q = R.vervorm(bat["v"][slangdeel], nb[slangdeel], ng[slangdeel], P @ Dn)
                w["alles_van_de_slang_diepst_in_het_lijf_mm"] = diepte(q, x, ff, st=st_lijf).max() * 1e3
                q = q @ Ti[:3, :3].T + Ti[:3, 3]
                dk = diepte(q, bat["v"], bat["f"][kast[bat["f"]].all(1)], 0.02)
                w |= {"diepst_in_de_kast_voorbij_de_aansluiting_mm": dk[slangrust == 0].max() * 1e3, "aansluiting_verschoven_tegenover_de_kast_mm": np.linalg.norm(q - bat["v"][slangdeel], axis=1)[aansluiting].max() * 1e3,
                      "aansluiting_dieper_in_de_kast_dan_in_rust_mm": (dk - slangrust)[slangrust > 0].max() * 1e3}
            k = st.reshape(-1)[: len(st) // 6 * 6].reshape(-1, 6).sum(1) / r0[: len(r0) // 6 * 6].reshape(-1, 6).sum(1) - 1
            w |= {"rek_lengte_%": (st.sum() / r0.sum() - 1) * 100, "grootste_rek_plaatselijk_%": k.max() * 100, "grootste_krimp_plaatselijk_%": -k.min() * 100}
            r[wanneer] = w
        uit[naam] = netjes(r)
        print("   batterij", naam, uit[naam]["aandeel_f"], "diep", uit[naam]["zonder_bot"]["diepst_mm"], "->", uit[naam]["met_bot"]["diepst_mm"], "lussen", uit[naam]["lussen"], "slang", uit[naam]["slang_met_bot"], flush=True)
    kort = lambda ks, w, a, q=max: q(uit[k][w][a] for k in ks)
    st = [k for k in uit if k in D]
    ow, dij = [k for k in uit if k.startswith("onderweg")], [k for k in uit if k.startswith("proef_dij")]
    p.cijfers(batterij_samengevat=netjes({
        "kast_diepst_mm": {n: {w: kort(ks, w, "diepst_mm") for w in ("zonder_bot", "met_bot")} for n, ks in (("alle_standen", st), ("onderweg_naar_de_hurkzit", ow), ("dijbuiging_55_tot_120", dij))},
        "lusbovenkant_grootste_verplaatsing_tegenover_de_riem_mm": kort(uit, "lussen", "bovenkant_verplaatst_tegenover_de_riem_mm"), "robotarm_kleinste_ruimte_mm": {w: kort(uit, w, "ruimte_tot_robotarm_mm", min) for w in ("zonder_bot", "met_bot")},
        "slang_kleinste_bochtstraal_onderste_17_cm_mm": {w: kort(uit, w, "kleinste_bochtstraal_onderste_17_cm_mm", min) for w in ("slang_zonder_bot", "slang_met_bot")}, "slang_met_bot_grootste_mm": {n: kort(uit, "slang_met_bot", n) for n in ("alles_van_de_slang_diepst_in_het_lijf_mm", "diepst_in_de_kast_voorbij_de_aansluiting_mm", "aansluiting_verschoven_tegenover_de_kast_mm", "aansluiting_dieper_in_de_kast_dan_in_rust_mm")},
        "slang_kleinste_bochtstraal_onderste_17_cm_waar_de_botten_draaien_mm": min(q["slang_met_bot"]["kleinste_bochtstraal_onderste_17_cm_mm"] for q in uit.values() if q["aandeel_f"] > 0), "slang_smalste_doorsnede_tegenover_rust": min(q["slang_met_bot"]["smalste_doorsnede"] for q in uit.values() if q["aandeel_f"] > 0), "slang_grootste_krimp_%": kort(uit, "slang_met_bot", "grootste_krimp_plaatselijk_%"), "slang_grootste_rek_%": {w: kort(uit, w, "grootste_rek_plaatselijk_%") for w in ("slang_zonder_bot", "slang_met_bot")}}))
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
            q = beweeg(T, P @ Dv)
            b_, i_ = np.unique(fk, return_inverse=True)
            w = diepte(x, q[b_], i_.reshape(-1, 3), 0.13)
            r[wanneer] = {"diepst_mm": w.max() * 1e3, "punten_dieper_dan_2_mm": int((w > 0.002).sum()), "kleinste_afstand_mm": cKDTree(q[kast]).query(x)[0].min() * 1e3}
        rk[a] = r
    p.cijfers(batterij_per_stand=uit, rok_in_de_kast=netjes(rk))


# ================================================================ stap vergelijk


def sluitmaten(h, z, rust, x):
    """Hoe dicht een vuist sluit (mm): vingertop tot palm, en duimkussen tot het middelste kootje van wijs- en middelvinger."""
    from scipy.spatial import cKDTree

    vi, ko = z["vinger"], z["kootje"]
    palm = (ko <= 1) & (h.t > 0.01) & ((rust - h.pols) @ (z["C"][:3, :3] @ KADER[1]) > 0)
    boom, top = cKDTree(x[palm]), {}
    for i, v in enumerate(VINGERS[1:], 1):
        Q = z["Q_" + v]
        top[v] = boom.query(x[(vi == i) & (ko == 4) & ((rust - Q[-1]) @ E(Q[-1] - Q[-2]) > -0.012)])[0].min() * 1e3
    Q = z["Q_thumb"]
    a = E(Q[3] - Q[2])
    t = (rust - Q[3]) @ a
    kussen = (vi == 0) & (ko == 3) & (t > -0.024) & (t < -0.003) & ((rust - Q[3] - t[:, None] * a) @ z["dors_thumb"][2] < -0.003)
    boom = cKDTree(x[kussen])
    return {"vingertop_tot_palm_mm": top, "duimkussen_tot_middelste_kootje_mm": {v: boom.query(x[(vi == i) & (ko == 3)])[0].min() * 1e3 for i, v in ((1, "index"), (2, "middle"))}}


def vliesrek(h, z, rust, x):
    """Rek van de ribben in de vliezen, per paar vingers: tegenover de hand in rust en tegenover de invoer."""
    lid = z["lid"]
    e = np.unique(np.sort(L.randen(h.f)[0], 1), axis=0)
    rib = lambda q: np.linalg.norm(q[e[:, 1]] - q[e[:, 0]], axis=1)
    vlies, eerste = (np.sort(lid, 1)[:, -2] > 0.03) & (h.t > 0.05), np.argsort(-lid, 1)[:, :2].min(1)
    l0, l1, l2 = rib(h.v), rib(rust), rib(x)
    uit = {}
    for i, n in enumerate(("duim-wijs", "wijs-middel", "middel-ring", "ring-pink")):
        k = vlies[e].all(1) & (eerste[e] == i).all(1) & (l0 > 2e-4) & (l1 > 1e-4)
        a, b = l2[k] / l1[k], l2[k] / l0[k]
        uit[n] = {"ribben": int(k.sum()), "tegenover_rust_grootste": a.max(), "tegenover_rust_99_%": np.percentile(a, 99), "tegenover_de_invoer_grootste": b.max(), "tegenover_de_invoer_99_%": np.percentile(b, 99)}
    return {"per_paar": uit, "grootste_tegenover_rust": max(q["tegenover_rust_grootste"] for q in uit.values()), "grootste_tegenover_de_invoer": max(q["tegenover_de_invoer_grootste"] for q in uit.values())}


def steelmaten(h, z, x):
    """Huid tegenover de steel van ST_greep_l (mm): kleinste afstand per vinger en van de palm; onder nul zit de huid in de steel."""
    c, a = steelas(z)
    y = x - h.pols - c
    s = (np.linalg.norm(y - (y @ a)[:, None] * a, axis=1) * 1e3 - STEEL["straal_mm"])
    hand = h.t > 0.03
    return {**{v: s[hand & (z["vinger"] == i) & (z["kootje"] >= 2)].min() for i, v in enumerate(VINGERS)}, "palm": s[hand & (z["kootje"] <= 1)].min()}


def extra_maten(p, blend):
    """Maten die ook over een vorige ronde te nemen zijn, alles zoals Blender de blend toont."""
    import bpy
    from scipy.spatial import cKDTree

    h, z = Hand(p), p.lees("hand_vorm")
    eerste = np.unique(h.nr, return_index=True)[1]
    bpy.ops.wm.open_mainfile(filepath=blend)
    sk, o, lus = (bpy.data.objects[n] for n in ("Armature", LIJF, "LV01_K_batterij_lussen"))
    deel = L._haal(o.data.attributes["lv01_deel"].data, "value", 1, np.int32)
    riem = np.unique(p.lees("lijf")["f"][deel == RIEMLABEL])

    def toon(a):
        zet_actie(sk, a)
        x = vervormd(o).astype(float)
        P = np.linalg.inv(np.array(sk.pose.bones["pelvis"].matrix) @ np.linalg.inv(np.array(sk.data.bones["pelvis"].matrix_local)))
        W = np.array(lus.matrix_world)
        return x[h.pt][eerste], (x[riem] @ P[:3, :3].T + P[:3, 3], vervormd(lus).astype(float) @ (P @ W)[:3, :3].T + (P @ W)[:3, 3])

    rust, (r0, l0) = toon(None)
    sluiter = Sluiter(h, z, rust)
    top = l0[:, 2] > LUSTOP
    bij = cKDTree(r0).query(l0[top])[1]
    uit = {"kootje_dikte": kootjedikte(h, z, rust), "lusbovenkant_verplaatst_tegenover_de_riem_mm": {}}
    for a in alle_standen(sk):
        x, (r, l_) = toon(a)
        uit["lusbovenkant_verplaatst_tegenover_de_riem_mm"][a] = np.linalg.norm(l_[top] - l0[top] - (r[bij] - r0[bij]), axis=1).max() * 1e3
        if a in ("ST_vuist_l", "ST_stoot_links_vuist"):
            uit[a] = sluitmaten(h, z, rust, x)
            k = sluiter.kieren(x, 0.02)
            k = k[np.isfinite(k)] * 1e3
            uit[a]["kier_tot_het_deel_ertegenover_mm"] = {"mediaan": np.median(k), "90_%": np.percentile(k, 90), "aandeel_binnen_1_mm": (k < 1).mean(), "punten": len(k)}
        if a == "ST_hand_open_l":
            uit["vliesrek_ST_hand_open_l"] = vliesrek(h, z, rust, x)
        if a == "ST_greep_l" and blend == p.werkblend:
            uit["ST_greep_l_huid_tot_steel_mm"] = steelmaten(h, z, x)
    return netjes(uit)


def stap_vergelijk(p):
    """De nieuwe maten over deze blend en, met --vorige, over die van de vorige ronde; plus een blok met beide naast elkaar."""
    import glob

    c = json.load(open(os.path.join(p.uit, "cijfers.json")))
    nu = extra_maten(p, p.werkblend)
    p.cijfers(extra_maten=nu)
    if not p.vorige:
        return
    v = extra_maten(p, glob.glob(os.path.join(p.vorige, "personage_hand_*.blend"))[0])
    oud = json.load(open(os.path.join(p.vorige, "cijfers.json")))
    blok = {}

    def zet(naam, doel, neem, *a):
        blok[naam] = {"doel": doel, "vorige": neem(oud, v), "nu": neem(c, nu)}

    st = lambda c_: {k: q for k, q in c_["batterij_per_stand"].items()}
    diep = lambda c_, deel, w="met_bot": max(q[w]["diepst_mm"] for k, q in st(c_).items() if deel(k))
    proef = lambda k: k.startswith(("proef", "onderweg"))
    hand = lambda a, sleutel: lambda c_, e: max(c_["handstanden"][a][sleutel].values())
    zet("dikte_kootjes_kleinste_factor", "0,95 tot 1,05", lambda c_, e: min(q["factor"] for q in e["kootje_dikte"].values()))
    zet("dikte_kootjes_grootste_factor", "0,95 tot 1,05", lambda c_, e: max(q["factor"] for q in e["kootje_dikte"].values()))
    zet("gewricht_verst_van_het_bot_mm", "hoogstens 3", lambda c_, e: c_["gewrichten"]["grootste_na_mm"])
    for a in ("ST_vuist_l", "ST_stoot_links_vuist"):
        zet(a + "_vingertop_tot_palm_grootste_mm", "hoogstens 3", lambda c_, e: max(e[a]["vingertop_tot_palm_mm"].values()))
        zet(a + "_kier_mediaan_mm", "zo klein mogelijk", lambda c_, e: e[a]["kier_tot_het_deel_ertegenover_mm"]["mediaan"])
        zet(a + "_kier_90_%_mm", "zo klein mogelijk", lambda c_, e: e[a]["kier_tot_het_deel_ertegenover_mm"]["90_%"])
        zet(a + "_duimkussen_tot_kootjes_grootste_mm", "hoogstens 3", lambda c_, e: max(e[a]["duimkussen_tot_middelste_kootje_mm"].values()))
    for a in ("ST_vuist_l", "ST_hand_open_l", "ST_greep_l"):
        zet(a + "_diepste_punt_mm", "hoogstens 2", hand(a, "diepst_mm"))
        zet(a + "_volume_grootste_afwijking_%", "hoogstens 15", lambda c_, e: c_["handstanden"][a]["volume_grootste_afwijking_%"])
    zet("vlies_grootste_rek_tegenover_rust_ST_hand_open_l", "zo laag mogelijk", lambda c_, e: e["vliesrek_ST_hand_open_l"]["grootste_tegenover_rust"])
    zet("vlies_grootste_rek_tegenover_de_invoer_ST_hand_open_l", "zo laag mogelijk", lambda c_, e: e["vliesrek_ST_hand_open_l"]["grootste_tegenover_de_invoer"])
    zet("lusbovenkant_grootste_verplaatsing_tegenover_de_riem_mm", "hoogstens 5", lambda c_, e: max(e["lusbovenkant_verplaatst_tegenover_de_riem_mm"].values()))
    zet("kast_diepst_alle_standen_mm", "hoogstens 2", lambda c_, e: diep(c_, lambda k: not proef(k)))
    zet("kast_diepst_onderweg_naar_de_hurkzit_mm", "hoogstens 2", lambda c_, e: diep(c_, lambda k: k.startswith("onderweg")))
    zet("kast_diepst_dijbuiging_tot_120_graden_mm", "hoogstens 2", lambda c_, e: diep(c_, lambda k: k.startswith("proef")))
    zet("robotarm_kleinste_ruimte_tot_de_kast_mm", "melden", lambda c_, e: min(q["met_bot"]["ruimte_tot_robotarm_mm"] for q in st(c_).values()))
    zet("slang_kleinste_bochtstraal_hurkzit_mm", "minstens 10", lambda c_, e: st(c_)["hurkzit"]["slang_met_bot"]["kleinste_bochtstraal_onderste_17_cm_mm"])
    zet("slang_kleinste_bochtstraal_dijbuiging_mm", "minstens 10", lambda c_, e: min(q["slang_met_bot"]["kleinste_bochtstraal_onderste_17_cm_mm"] for k, q in st(c_).items() if k.startswith("proef")))
    zet("slang_kleinste_bochtstraal_onderste_17_cm_mm", "minstens 10", lambda c_, e: min(q["slang_met_bot"]["kleinste_bochtstraal_onderste_17_cm_mm"] for q in st(c_).values()))
    zet("slang_grootste_plaatselijke_rek_%", "hoogstens 95", lambda c_, e: max(q["slang_met_bot"]["grootste_rek_plaatselijk_%"] for q in st(c_).values()))
    zet("rok_kleinste_afstand_tot_de_kast_mm", "melden", lambda c_, e: min(q["met_bot"]["kleinste_afstand_mm"] for q in c_["rok_in_de_kast"].values()))
    p.cijfers(vergelijking=netjes(blok))
    print(json.dumps(netjes(blok), indent=1, ensure_ascii=False), flush=True)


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


def stap_beelden(p, wat=("vuist", "stoot", "slang", "standen")):
    import bpy
    import haar
    from PIL import Image
    from samen_arm import paneel

    s = p.lees("skelet")
    namen0 = s["namen"].tolist()
    pols = s["M0"][namen0.index("hand_l"), :3, 3]
    uitpad = lambda n: os.path.join(p.beelden, n + ".jpg")
    if "botten" in wat:
        h, z = Hand(p), p.lees("hand_vorm")
        bpy.ops.wm.open_mainfile(filepath=p.bron)
        kaart = {"voor": beeldpunten(bpy.data.objects[LIJF].data.materials[0].node_tree.nodes["Image Texture"].image)[::-1] / 255.0, "na": np.asarray(Image.open(p.w("kleur_hand.png")))[::-1] / 255.0}
        rug, arm = -KADER[1], KADER[2]
        rijen, titels = [], []
        for v, wie in ((z["v0"], "voor"), (z["v1"], "na")):
            li = [(a, b, KLEUR[w]) for w in VINGERS for a, b in zip(z["Q_" + w][:-1], z["Q_" + w][1:])] + [(z["Q_" + w][-1], z["Q_" + w][-1], KLEUR[w]) for w in VINGERS]
            rijen.append([schets(v[h.nr], h.fvol, h.uv, kaart[wie], pols - arm * 0.085, 0.125, r, arm, 620, 620, li) for r in (rug, -rug, KADER[0], -KADER[0])])
            titels.append([f"{wie}: {k}" for k in ("handrug", "handpalm", "pinkkant", "duimkant")])
        paneel(rijen, titels, uitpad("hand_botten"))
    if not set(wat) - {"botten"}:
        return
    KIJK = (("handrug", 82, 43), ("handpalm", -98, -43), ("duimkant", -42, 0), ("knokkels", 38, -48), ("pinkkant", 138, 0))

    def alleen_hand(sc, aan):
        """Verbergt alles behalve het lichaam en snijdt de rest van het lichaam weg."""
        cam = sc.camera.data
        if aan:
            alleen_hand.weg = [o for o in bpy.data.objects if o.type in ("MESH", "CURVES") and o.name != LIJF and not o.hide_render]
            cam.clip_start, cam.clip_end = 4 - 0.16, 4.25
        else:
            cam.clip_start, cam.clip_end = 0.1, 100
        for o in alleen_hand.weg:
            o.hide_render = aan

    def handmidden(sk):
        return np.mean([np.array(sk.pose.bones[b].head) for b in ("middle_01_l", "ring_01_l", "index_02_l", "thumb_02_l")], 0)

    if set(wat) & {"naast", "slang", "vuist"}:
        import glob

        delen, blends = {}, [("nu", p.werkblend)]
        if p.vorige:
            blends.insert(0, ("vorige", glob.glob(os.path.join(p.vorige, "personage_hand_*.blend"))[0]))
        kant = (("voren", -20), ("rechts", -90))
        BAT = (None, "ST_hurkzit", "ST_hoge_trap", "ST_uitval", 120)
        for wie, blend in blends:
            sc, neem, sk = haar.opstelling(p, blend, donker=(0.86, 0.86, 0.86))
            haar.zichtbaar("kaarten")
            if "naast" in wat:
                sc.cycles.samples = 32
                zet_actie(sk, None)
                M = np.array(sk.pose.bones["middle_01_l"].head)
                for k, (_, hoek, _, _) in REFVAK.items():
                    delen[wie, k] = neem(M, 0.14, hoek, 0, True, 440, 440)
                alleen_hand(sc, True)
                for a in (None, "ST_hand_open_l", "ST_vuist_l", "ST_greep_l"):
                    zet_actie(sk, a)
                    M = handmidden(sk)
                    for n, h_, e in KIJK[:3]:
                        delen[wie, a, n] = neem(M, 0.115 if a in (None, "ST_hand_open_l") else 0.085, h_, e, True, 440, 440)
                alleen_hand(sc, False)
            if "vuist" in wat:
                alleen_hand(sc, True)
                sc.cycles.samples = 64
                zet_actie(sk, "ST_vuist_l")
                M = handmidden(sk)
                for n, h_, e in KIJK:
                    if n != "knokkels":
                        delen[wie, "vuist", n] = neem(M, 0.072, h_, e, True, 640, 640)
                alleen_hand(sc, False)
            if "slang" in wat:
                sc.cycles.samples = 24
                for o in bpy.data.objects:
                    if o.name.startswith("LV01_schort_"):
                        o.hide_render = True
                arm_ = [o for o in bpy.data.objects if o.name.startswith("LV01_arm_") and not o.hide_render]
                for a in BAT:
                    zet_actie(sk, a if isinstance(a, str) else None)
                    if a == 120:  # alleen de dij, recht vooruit
                        b = sk.pose.bones["thigh_r"]
                        b.rotation_mode = "QUATERNION"
                        b.rotation_quaternion = (math.cos(math.radians(60)), 0, 0, math.sin(math.radians(60)))
                        bpy.context.view_layer.update()
                    P = np.array(sk.pose.bones["pelvis"].matrix) @ np.linalg.inv(np.array(sk.data.bones["pelvis"].matrix_local))
                    M = (P @ np.r_[-0.14, -0.06, 1.13, 1])[:3]
                    for n, hoek in kant:
                        for o in arm_:  # de robotarm hangt van rechts voor de kast
                            o.hide_render = n == "rechts"
                        delen[wie, "bat", a, n] = neem(M, 0.13, hoek, 12, True, 560, 560)
                    for o in arm_:
                        o.hide_render = False
        wies = [w for w, _ in blends]
        naam = {w: os.path.splitext(b)[0].rsplit("_", 1)[-1] for w, b in blends}  # het einde van de bestandsnaam: v2, v3
        samen = "_".join(naam[w] for w in wies)
        if "naast" in wat:
            rijen, titels = [], []
            for paar in (("voren", "links"), ("links_voor", "achter")):
                rijen.append([q for k in paar for q in [delen[w, k] for w in wies] + [refhand(REFVAK[k][0], *REFVAK[k][2:], 0.14, 440, 440)]])
                titels.append([f"{n}, rust, {k}" for k in paar for n in [naam[w] for w in wies] + ["referentie"]])
            for a in (None, "ST_hand_open_l", "ST_vuist_l", "ST_greep_l"):
                rijen.append([delen[w, a, n] for n, _, _ in KIJK[:3] for w in wies])
                titels.append([f"{naam[w]}, {a or 'rust'}, {n}" for n, _, _ in KIJK[:3] for w in wies])
            paneel(rijen, titels, uitpad(f"hand_{samen}_referentie"))
        if "vuist" in wat:
            kanten = [n for n, _, _ in KIJK if n != "knokkels"]
            paneel([[delen[w, "vuist", n] for n in kanten] for w in wies], [[f"{naam[w]}, ST_vuist_l, {n}" for n in kanten] for w in wies], uitpad("vuist_" + samen))
        if "slang" in wat:
            heet = lambda a: "dijbuiging 120 graden" if a == 120 else (a or "rust").replace("ST_", "")
            paneel([[delen[w, "bat", a, n] for n, _ in kant for w in wies] for a in BAT], [[f"{naam[w]}, {heet(a)}, {n}{' (robotarm verborgen)' if n == 'rechts' else ''}" for n, _ in kant for w in wies] for a in BAT], uitpad("slang_" + samen))
    if not set(wat) & {"standen", "stoot"}:
        return
    sc, neem, sk = haar.opstelling(p, p.werkblend, donker=(0.86, 0.86, 0.86))
    sc.cycles.samples = 24
    haar.zichtbaar("kaarten")
    cam = sc.camera.data

    def stand(a):
        zet_actie(sk, a)

    if "standen" in wat:
        alleen_hand(sc, True)
        sc.cycles.samples = 40
        z = p.lees("hand_vorm")
        rijen, titels = [], []
        for a in ("ST_vuist_l", "ST_hand_open_l", "ST_greep_l"):
            stand(a)
            steel = None
            if a == "ST_greep_l":  # met de steel erin, alleen in het beeld
                from mathutils import Matrix, Vector

                c, r = steelas(z)
                bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=STEEL["straal_mm"] * 1e-3, depth=0.24)
                steel = bpy.context.object
                steel.matrix_world = Matrix.Translation(Vector(pols + c)) @ Vector(r).to_track_quat("Z", "Y").to_matrix().to_4x4()
                bpy.context.view_layer.update()
            M = handmidden(sk)
            rijen.append([neem(M, 0.115 if "open" in a else 0.085, h_, e, True, 560, 560) for _, h_, e in KIJK])
            titels.append([f"{a}{' met steel van 3 cm' if steel else ''}, {n}" for n, _, _ in KIJK])
            if steel:
                bpy.data.objects.remove(steel)
        paneel(rijen, titels, uitpad("hand_standen"))
        alleen_hand(sc, False)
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


STAPPEN = {"haal": stap_haal, "hand": stap_hand, "vorm": stap_vorm, "kleur": stap_kleur, "bouw": stap_bouw, "meten": stap_meten, "kast": stap_kast, "vergelijk": stap_vergelijk, "beelden": stap_beelden, "bewaar": stap_bewaar}


def main(argv):
    import time

    argv, optie = list(argv), {"--werk": None, "--naam": "personage_hand_v3", "--kopie": None, "--vorige": None}
    for k in optie:
        if k in argv:
            i = argv.index(k)
            optie[k] = argv[i + 1]
            del argv[i : i + 2]
    import bpy

    bpy.context.preferences.filepaths.save_version = 0
    p = Paden(*argv[:2], optie["--werk"], optie["--naam"])
    p.kopie, p.vorige = optie["--kopie"], optie["--vorige"]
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
