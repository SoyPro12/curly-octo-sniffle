"""Hangt het Tripo-lichaam van LV 01 aan het skelet van UE5 Manny en toont hoe het beweegt.

Stappen, los aan te roepen (elke stap leest wat de vorige in de uitvoermap zette):
    gewichten   gewichten van SKM_Manny_Simple overnemen per lichaamsdeel, herstellen en bewaren (gewichten.npz)
    standen     lichaam_rig_v1.blend bouwen: de drie objecten aan het skelet, elke stand als actie ST_<naam>
    meten       rek, krimp en volume per stand en per streek (cijfers.json), met Manny's eigen mesh ernaast
    bal         de linkerlaars afrollen met drie plekken voor de knik in de zool; balbeeld toont ze naast elkaar
    beelden     renders per stand met Cycles op de processor (los: beelden:stoot_links,hurkzit)

Draaien (bpy als module, met numpy en scipy, zonder venster):
    python lichaam_rig.py <lichaam_tripo_v1.blend> <basis.blend> <uitvoermap> [stap ...]      zonder stap: alles

Hoe de gewichten ontstaan:
 1. Punten op dezelfde plek (UV-naden, de snede tussen hoofd en lichaam) tellen als één punt.
 2. De punten gaan in vakjes van CEL meter; alleen punten die over de mesh verbonden zijn delen een vakje. Dat net van
    vakjes volgt dus de stof en springt nooit van het ene been naar het andere.
 3. Samenhang bepaalt het lichaamsdeel: onder het kruis valt het net in twee benen uiteen, voorbij de oksel is de arm
    een eigen stuk. De hoogte van het kruis en de plek van de oksel zoekt het script zelf.
 4. Elk vakje neemt de gewichten over van de dichtste plek op Manny, maar alleen van driehoeken van zijn eigen deel.
 5. Gladstrijken over het net, sterker waar Manny's vorm ver van de onze ligt (kruis, oksel, broek).
 6. Starre dingen (batterijen, zolen, hand) staan daarbij vast.
 7. Terug naar de punten met een afstandsgewogen gemiddelde over het eigen vakje en zijn buren.
De mesh zelf verandert niet: zelfde punten, zelfde volgorde, zelfde rust. Alles is zonder toeval: twee keer draaien
geeft dezelfde gewichten.
"""

import json
import math
import os
import sys

import numpy as np

OBJECTEN = ("LV01_T_lichaam", "LV01_T_hoofd", "LV01_T_robotarm")
CEL = 0.005  # maat van een vakje, in meter
GEWRICHT_MIN = 0.010  # zoveel meter minder gladstrijken rond knie en elleboog
NA_RONDES = 10  # gladstrijken over de punten zelf, na het terugzetten
PLOOI = 0.012  # vakjes van hetzelfde deel die dichter bij elkaar liggen dan dit tellen als verbonden
MEEST = 8  # hoogstens zoveel botten per punt (Unreal's gewone grens)
STAPJES = 4096  # gewichten worden op 1/4096 afgerond, zodat blend en npz precies hetzelfde zeggen

# ---------------------------------------------------------------- gebieden (voorlopig, tot de labels er zijn)
# Batterijkastjes op de rechterheup: schuine doos met naar buiten wijzende normaal n (in x, y). Een punt hoort erbij als
# n.p > diepte, langs de dwarsrichting binnen `dwars` en tussen de twee hoogtes.
BATTERIJ_VOOR = {"n": (-0.7071, -0.7071), "diepte": 0.127, "t": (0.7071, -0.7071), "dwars": (-0.088, 0.042), "z": (1.003, 1.122)}
BATTERIJ_ACHTER = {"n": (-0.77, 0.64), "diepte": 0.124, "t": (0.64, 0.77), "dwars": (-0.095, 0.014), "z": (1.003, 1.122)}
KABELSTUK_HEUP = {"x": (-0.2, -0.132), "y": (-0.024, 0.026), "z": (1.03, 1.122)}  # stukje kabel dat in het lichaam bleef
ZOOL_Z = 0.040  # rubber van de zool; hieronder star aan foot of ball
# Knik van de voorvoet: (midden y, breedte) van de overgang van foot naar ball in de zool. Manny's draaipunt ligt op
# y = -0,139; de laars heeft zijn eigen bal op y = -0,107. De proef `bal` toont ze naast elkaar.
BAL_MANNY = -0.139
KNIKKEN = {"manny": (-0.139, 0.012), "laars": (-0.107, 0.012), "soepel": (-0.120, 0.050)}
KNIK = "soepel"
HAND_VANAF = 1.02  # langs de onderarm (0 elleboog, 1 pols): vanaf hier alleen nog hand_l
# Robotarm: star per bot, harde grens.
ROBOT_SLEUTELBEEN = {"x": -0.165, "z_oog": 1.480, "x_oog": -0.205}  # beugels en hijsoog bij de romp
ROBOT_KABEL = {"x": -0.172, "z": 1.385}  # rechts hiervan en eronder: de kabel naar de heup
HALS_STRAAL, HALS_Z, HOOFD_Z = 0.068, 1.535, 1.600  # wat verder van de hals ligt (haar, baard) is hoofd

# ---------------------------------------------------------------- standen
# Ruimte: kijkt langs -Y, zijn links is +X, Z omhoog. Hoeken in graden.
#   bekken   (dx, dy, dz) verschuiving en draaiingen; romp: draaiingen verdeeld over de wervels volgens ROMP_DEEL
#            voor = voorover, draai = om Z (min: linkerschouder naar voor), zij = naar zijn links
#   arm_x    u = richting bovenarm, l = richting onderarm, sleutel = (heffen, naar voor), hand = (draai om de onderarm,
#            buigen); de elleboog buigt altijd als een scharnier
#   been_x   bal = plek (x, y) van de bal van de voet op de grond, gier = voet naar buiten, hak = hoe ver de hak omhoog komt,
#            of enkel = (x, y, z) met voet = (stamp, gier) voor een been in de lucht; knie = richting van de knie
ROMP_DEEL = {"spine_01": 0.15, "spine_02": 0.2, "spine_03": 0.25, "spine_04": 0.2, "spine_05": 0.2}
STAAND = {"been_l": {"bal": (0.158, -0.139), "gier": 0}, "been_r": {"bal": (-0.158, -0.139), "gier": 0}}
HANGEND = {"arm_l": {"u": (0.13, 0.03, -1), "l": (0.05, -0.25, -1), "sleutel": (-4, 0)},
           "arm_r": {"u": (-0.16, 0.03, -1), "l": (-0.08, -0.25, -1), "sleutel": (-4, 0)}}
STANDEN = {
    "ontspannen": {**STAAND, **HANGEND},
    "armen_omhoog": {**STAAND, "romp": {"voor": -6}, "hoofd": {"voor": -5},
                     "arm_l": {"u": (0.12, 0.0, 1), "l": (-0.02, -0.12, 1), "sleutel": (28, 0)},
                     "arm_r": {"u": (-0.12, 0.0, 1), "l": (0.02, -0.12, 1), "sleutel": (28, 0)}},
    "stoot_links": {"bekken": {"schuif": (0, -0.03, -0.06), "draai": -25}, "romp": {"draai": -30, "voor": 8},
                    "hoofd": {"draai": 45},
                    "arm_l": {"u": (-0.12, -1, -0.03), "l": (-0.20, -1, 0.06), "sleutel": (4, 18), "hand": (-35, 0)},
                    "arm_r": {"u": (-0.35, -0.05, -1), "l": (0.30, -0.75, 0.75), "sleutel": (0, 0)},
                    "been_l": {"bal": (0.10, -0.40), "gier": -5}, "been_r": {"bal": (-0.17, 0.16), "gier": 25, "hak": 20}},
    "hurkzit": {"bekken": {"schuif": (0, 0.17, -0.47), "voor": 20}, "romp": {"voor": 28}, "hoofd": {"voor": -25},
                "arm_l": {"u": (0.25, -0.8, -0.5), "l": (-0.30, -0.8, 0.35), "sleutel": (0, 10)},
                "arm_r": {"u": (-0.25, -0.8, -0.5), "l": (0.30, -0.8, 0.35), "sleutel": (0, 10)},
                "been_l": {"bal": (0.23, -0.13), "gier": 20}, "been_r": {"bal": (-0.23, -0.13), "gier": 20}},
    "hoge_trap": {"bekken": {"schuif": (-0.05, 0.02, -0.02), "voor": -12, "draai": -10}, "romp": {"voor": 10, "draai": 12},
                  "arm_l": {"u": (0.5, 0.1, -0.8), "l": (0.1, -0.9, 0.2)}, "arm_r": {"u": (-0.5, 0.1, -0.8), "l": (-0.1, -0.9, 0.2)},
                  "been_l": {"enkel": (0.05, -0.80, 0.98), "voet": (-75, 0)},
                  "been_r": {"bal": (-0.10, -0.12), "gier": 20}},
    "voorover_draai": {"bekken": {"schuif": (0, 0.08, -0.03), "voor": 15}, "romp": {"voor": 30, "draai": -30},
                       "hoofd": {"voor": -15},
                       "arm_l": {"u": (0.05, -0.35, -1), "l": (0.0, -0.7, -1), "sleutel": (0, 12)},
                       "arm_r": {"u": (-0.3, 0.35, -0.9), "l": (-0.1, -0.1, -1)},
                       "been_l": {"bal": (0.17, -0.14), "gier": 8}, "been_r": {"bal": (-0.17, -0.14), "gier": 8}},
    "uitval": {"bekken": {"schuif": (0, -0.05, -0.30), "voor": 8, "draai": 12}, "romp": {"draai": 20, "voor": 5}, "hoofd": {"draai": -25},
               "arm_l": {"u": (0.45, 0.35, -0.8), "l": (0.35, -0.6, -0.5)},
               "arm_r": {"u": (0.05, -1, 0.0), "l": (0.12, -1, 0.08), "sleutel": (4, 15)},
               "been_l": {"bal": (0.13, -0.66), "gier": 3}, "been_r": {"bal": (-0.15, 0.56), "gier": 8, "hak": 50}},
    "op_de_tenen": {**HANGEND, "bekken": {"schuif": (0, -0.05, 0.068)},
                    "been_l": {"bal": (0.158, -0.139), "hak": 40}, "been_r": {"bal": (-0.158, -0.139), "hak": 40}},
}
# Deel van de draaiing om de lengteas dat elk twist-bot meekrijgt; het hoofdbot heeft 1. In Unreal doet Manny's rig dit.
TWIST = {"upperarm": (("upperarm_twist_01", 1 / 3), ("upperarm_twist_02", 2 / 3)),
         "thigh": (("thigh_twist_01", 1 / 3), ("thigh_twist_02", 2 / 3)),
         "hand": (("lowerarm_twist_02", 1 / 3), ("lowerarm_twist_01", 2 / 3)),
         "foot": (("calf_twist_02", 1 / 3), ("calf_twist_01", 2 / 3))}

# ---------------------------------------------------------------- streken om te meten: bol om een bot in rust (straal), of doos
STREKEN = {
    "schouder_oksel_l": {"bot": "upperarm_l", "straal": 0.125},
    "elleboog_l": {"bot": "lowerarm_l", "straal": 0.07},
    "pols_l": {"bot": "hand_l", "straal": 0.05},
    "schouder_r_romp": {"bot": "upperarm_r", "straal": 0.125},
    "borststuk": {"doos": ((-0.075, 0.075), (-0.25, -0.06), (1.12, 1.33))},
    "taille_riem": {"doos": ((-0.2, 0.2), (-0.2, 0.2), (1.03, 1.16))},
    "kruis": {"doos": ((-0.07, 0.07), (-0.2, 0.2), (0.76, 0.93))},
    "lies_heup_l": {"bot": "thigh_l", "straal": 0.12},
    "lies_heup_r": {"bot": "thigh_r", "straal": 0.12},
    "knie_l": {"bot": "calf_l", "straal": 0.10},
    "knie_r": {"bot": "calf_r", "straal": 0.10},
    "enkel_l": {"bot": "foot_l", "straal": 0.10},
    "enkel_r": {"bot": "foot_r", "straal": 0.10},
    "voorvoet_l": {"doos": ((0.08, 0.24), (-0.22, -0.08), (-0.01, 0.10))},
    "voorvoet_r": {"doos": ((-0.24, -0.08), (-0.22, -0.08), (-0.01, 0.10))},
}
# Dichte stukken voor het volume: van bot naar bot, deel van de lengte, en het lichaamsdeel uit de samenhang.
STUKKEN = {"bovenarm_l": ("upperarm_l", "lowerarm_l", 0.42, 0.88, "arm_l"), "elleboog_l": ("upperarm_l", "lowerarm_l", 0.75, 1.25, "arm_l"),
           "onderarm_l": ("lowerarm_l", "hand_l", 0.2, 0.9, "arm_l"),
           "dij_l": ("thigh_l", "calf_l", 0.33, 0.8, "been_l"), "knie_l": ("thigh_l", "calf_l", 0.75, 1.25, "been_l"),
           "dij_r": ("thigh_r", "calf_r", 0.33, 0.8, "been_r"), "knie_r": ("thigh_r", "calf_r", 0.75, 1.25, "been_r")}

# ---------------------------------------------------------------- beelden
# naam: (bot of tussen twee botten, halve breedte in meter, kijkhoek: 0 voor, 90 zijn links, 180 achter, -90 zijn rechts; helling)
OKSEL = (("upperarm_l",), 0.19)
DICHTBIJ = {
    "ontspannen": [("schouder_l", *OKSEL, 25, 0), ("schouder_l_achter", *OKSEL, 160, 0), ("schouder_r", ("upperarm_r",), 0.2, -25, 0)],
    "armen_omhoog": [("schouder_l", *OKSEL, 15, 0), ("schouder_l_achter", *OKSEL, 165, 0), ("schouder_r", ("upperarm_r",), 0.2, -20, 0),
                     ("taille", ("spine_02",), 0.22, 20, 0)],
    "stoot_links": [("schouder_l", *OKSEL, 75, 0), ("elleboog_l", ("lowerarm_l",), 0.15, 60, 15), ("taille", ("spine_02",), 0.24, 0, 0)],
    "hurkzit": [("kruis", ("pelvis",), 0.27, 0, -10), ("knie_l", ("calf_l",), 0.2, 80, 0), ("zit", ("pelvis",), 0.27, 150, 0),
                ("laars_l", ("foot_l",), 0.2, 60, 5), ("elleboog_l", ("lowerarm_l",), 0.15, 100, 10)],
    "hoge_trap": [("kruis", ("pelvis",), 0.27, -20, -15), ("lies_l", ("thigh_l",), 0.24, 70, 0), ("zit", ("thigh_l",), 0.27, 130, -15)],
    "voorover_draai": [("taille", ("spine_02",), 0.26, 40, 0), ("taille_achter", ("spine_02",), 0.26, 150, 10), ("schouder_r", ("upperarm_r",), 0.22, -60, 0)],
    "uitval": [("kruis", ("pelvis",), 0.28, -40, -5), ("knie_l", ("calf_l",), 0.2, 80, 0), ("laars_r", ("ball_r",), 0.2, -80, 5), ("knie_r", ("calf_r",), 0.2, -80, 0)],
    "op_de_tenen": [("laars_l", ("ball_l",), 0.17, 80, 5), ("laars_l_voor", ("ball_l",), 0.17, 35, 10)],
}
KANTEN_VOL = {"hoge_trap": (0, 60), "uitval": (0, 60)}  # anders 0 en 40


# ================================================================ rekenwerk


def eenheid(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def rot(as_, graden):
    a, h = eenheid(as_), math.radians(graden)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(h) * K + (1 - math.cos(h)) * (K @ K)


def glad(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Paden:
    def __init__(self, bron, basis, uit):
        self.bron, self.basis, self.uit = map(os.path.abspath, (bron, basis, uit))
        self.beelden, self.werk = os.path.join(self.uit, "beelden"), os.path.join(self.uit, "werk")
        for m in (self.beelden, self.werk):
            os.makedirs(m, exist_ok=True)
        self.blend = os.path.join(self.uit, "lichaam_rig_v1.blend")
        self.npz = os.path.join(self.uit, "gewichten.npz")
        self.cijfers = os.path.join(self.uit, "cijfers.json")

    def schrijf(self, **deel):
        c = json.load(open(self.cijfers)) if os.path.exists(self.cijfers) else {}
        c.update(deel)
        json.dump(c, open(self.cijfers, "w"), indent=1, ensure_ascii=False)


def lees_punten(p):
    """Punten en driehoeken van de drie objecten en alles van Manny, met een kopie in de werkmap."""
    f = os.path.join(p.werk, "punten.npz")
    if not os.path.exists(f):
        import bpy

        d = {}
        bpy.ops.wm.open_mainfile(filepath=p.basis)
        ob, arm = bpy.data.objects["SKM_Manny_Simple"], bpy.data.objects["Armature"]
        d["m_co"], d["m_tri"] = _mesh(ob.data)
        namen = [b.name for b in arm.data.bones]
        groep = [namen.index(g.name) for g in ob.vertex_groups]
        W = np.zeros((len(d["m_co"]), len(namen)), np.float32)
        for v in ob.data.vertices:
            for g in v.groups:
                W[v.index, groep[g.group]] = g.weight
        d["m_W"], d["namen"] = W, np.array(namen)
        d["ouder"] = np.array([namen.index(b.parent.name) if b.parent else -1 for b in arm.data.bones])
        d["kop"] = np.array([list(b.head_local) for b in arm.data.bones])
        d["rust"] = np.array([[list(r) for r in b.matrix_local] for b in arm.data.bones])
        bpy.ops.wm.open_mainfile(filepath=p.bron)
        for i, naam in enumerate(OBJECTEN):
            d[f"co{i}"], d[f"tri{i}"] = _mesh(bpy.data.objects[naam].data)
        np.savez(f, **d)
    return dict(np.load(f))


def _mesh(me):
    co = np.empty(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", co)
    me.calc_loop_triangles()
    tri = np.empty(3 * len(me.loop_triangles), np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    return co.reshape(-1, 3), tri.reshape(-1, 3)


def las(co):
    """Nummer per punt; punten op exact dezelfde plek krijgen hetzelfde nummer."""
    sleutel = np.ascontiguousarray(co + 0.0).view(np.dtype((np.void, 12))).ravel()
    _, eerste, nummer = np.unique(sleutel, return_index=True, return_inverse=True)
    return nummer.ravel(), eerste


def net(co, tri, cel):
    """Vakjes van punten die binnen één cel over de mesh verbonden zijn, en de verbindingen tussen de vakjes."""
    from scipy.sparse import coo_matrix, csr_matrix
    from scipy.sparse.csgraph import connected_components

    n = len(co)
    r = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    r = r[r[:, 0] != r[:, 1]]
    c = np.floor(co / cel).astype(np.int64) + 1000
    c = c[:, 0] * 4_000_000 + c[:, 1] * 2000 + c[:, 2]
    zelfde = r[c[r[:, 0]] == c[r[:, 1]]]
    _, vak = connected_components(coo_matrix((np.ones(len(zelfde), np.int8), zelfde.T), shape=(n, n)), directed=False)
    K = int(vak.max()) + 1
    e = vak[r]
    e = e[e[:, 0] != e[:, 1]]
    A = csr_matrix((np.ones(len(e), np.float32), e.T), shape=(K, K))
    A = A + A.T
    A.data[:] = 1.0
    tel = np.bincount(vak, minlength=K)
    mid = np.stack([np.bincount(vak, co[:, k], K) / tel for k in range(3)], 1)
    return vak, A.tocsr(), mid


def stuk_met(A, masker, zaad):
    """De vakjes binnen `masker` die over het net met `zaad` verbonden zijn."""
    from scipy.sparse.csgraph import connected_components

    i = np.flatnonzero(masker)
    _, lab = connected_components(A[i][:, i], directed=False)
    uit = np.zeros(len(masker), bool)
    uit[i] = lab == lab[np.searchsorted(i, zaad)]
    return uit


def delen(A, mid, J):
    """Lichaamsdeel per vakje uit de samenhang: 0 romp, 1 been_l, 2 been_r, 3 arm_l. Geeft ook de gevonden grenzen."""
    deel = np.zeros(len(mid), np.int8)
    dichtst = lambda q: int(np.argmin(((mid - q) ** 2).sum(1)))
    voet_l, voet_r = dichtst(J["foot_l"]), dichtst(J["foot_r"])
    laag, hoog = 0.60, 1.00  # onder `laag` zijn de benen zeker los, boven `hoog` zeker vast
    while hoog - laag > 0.001:
        z = (laag + hoog) / 2
        b = stuk_met(A, mid[:, 2] < z, voet_l)
        laag, hoog = (laag, z) if b[voet_r] else (z, hoog)
    kruis = laag
    deel[stuk_met(A, mid[:, 2] < kruis, voet_l)] = 1
    deel[stuk_met(A, mid[:, 2] < kruis, voet_r)] = 2
    d = eenheid(J["lowerarm_l"] - J["upperarm_l"])
    t = (mid - J["upperarm_l"]) @ d
    hand, buik = dichtst(J["hand_l"]), dichtst(np.array([0.0, -0.13, 1.2]))
    laag, hoog = -0.05, 0.20
    while hoog - laag > 0.001:
        m = (laag + hoog) / 2
        b = stuk_met(A, t > m, hand)
        laag, hoog = (m, hoog) if (b[buik] or b[voet_l] or b[voet_r] or mid[b, 0].min() < 0.10) else (laag, m)
    deel[stuk_met(A, t > hoog, hand)] = 3
    return deel, {"kruis_z": round(kruis, 4), "oksel_langs_bovenarm_m": round(hoog, 4)}


def neem_over(mid, soort, m_co, m_tri, m_W, toegelaten):
    """Gewichten van de dichtste plek op Manny; `toegelaten[s]` zegt welke driehoeken een punt van soort s mag gebruiken."""
    import bpy  # noqa: F401  (mathutils komt met bpy mee)
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    W, ver = np.zeros((len(mid), m_W.shape[1]), np.float32), np.zeros(len(mid), np.float32)
    P = [Vector(v) for v in m_co.tolist()]
    for s, mag in toegelaten.items():
        i = np.flatnonzero(soort == s)
        if not len(i):
            continue
        t = m_tri[mag]
        boom = BVHTree.FromPolygons(P, t.tolist())
        q, f = np.empty((len(i), 3)), np.empty(len(i), int)
        for k, v in enumerate(mid[i].tolist()):
            plek, _, f[k], ver[i[k]] = boom.find_nearest(v)
            q[k] = plek
        h = t[f]
        a, b, c = (m_co[h[:, k]].astype(float) for k in range(3))
        v0, v1, v2 = b - a, c - a, q - a
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        n = np.maximum(d00 * d11 - d01 * d01, 1e-18)
        w1, w2 = np.clip((d11 * d20 - d01 * d21) / n, 0, 1), np.clip((d00 * d21 - d01 * d20) / n, 0, 1)
        w0 = np.clip(1 - w1 - w2, 0, 1)
        g = w0[:, None] * m_W[h[:, 0]] + w1[:, None] * m_W[h[:, 1]] + w2[:, None] * m_W[h[:, 2]]
        W[i] = g / g.sum(1, keepdims=True)
    return W, ver


def strijk(W, A, straal, vast, W_vast):
    """Gladstrijken over het net; `straal` in meter per vakje. Vaste vakjes houden hun waarde en geven die door."""
    from scipy.sparse import diags

    graad = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    M = diags((1 / graad).astype(np.float32)) @ A
    rondes = np.round(2 * (np.minimum(straal, 0.08) / CEL) ** 2).astype(int)  # luie stap van een halve cel
    W = W.copy()
    W[vast] = W_vast[vast]
    for r in range(rondes.max() if len(rondes) else 0):
        doe = (rondes > r) & ~vast
        nieuw = 0.5 * W + 0.5 * (M @ W)
        W[doe] = nieuw[doe]
    return W / W.sum(1, keepdims=True)


def plooien(A, mid, deel, is_hoofd):
    """Verbindt ook vakjes van hetzelfde deel die in de ruimte vlak bij elkaar liggen: de bodem van een plooi, een naad of
    een zakklep krijgt zo dezelfde gewichten als de stof erboven, en scheurt er niet van los."""
    from scipy.sparse import csr_matrix
    from scipy.spatial import cKDTree

    i = np.flatnonzero(~is_hoofd)
    q = i[cKDTree(mid[i]).query_pairs(PLOOI, output_type="ndarray")]
    q = q[deel[q[:, 0]] == deel[q[:, 1]]]
    E = csr_matrix((np.ones(len(q), np.float32), q.T), shape=A.shape)
    E = A + E + E.T
    E.data[:] = 1.0
    return E.tocsr()


def batterij(co, b):
    d, t = co[:, :2] @ np.array(b["n"]), co[:, :2] @ np.array(b["t"])
    return (d > b["diepte"]) & (t > b["dwars"][0]) & (t < b["dwars"][1]) & (co[:, 2] > b["z"][0]) & (co[:, 2] < b["z"][1]) & (co[:, 0] < 0)


def starre_delen(co, namen, knik):
    """(masker, gewichten) van alles wat star hangt: batterijen aan pelvis, zolen aan foot of ball."""
    B = {n: i for i, n in enumerate(namen)}
    vast, W = np.zeros(len(co), bool), np.zeros((len(co), len(namen)), np.float32)
    k = KABELSTUK_HEUP
    m = batterij(co, BATTERIJ_VOOR) | batterij(co, BATTERIJ_ACHTER)
    m |= np.all([(co[:, i] > k[a][0]) & (co[:, i] < k[a][1]) for i, a in enumerate("xyz")], axis=0)
    W[m, B["pelvis"]], vast[m] = 1, True
    for kant, teken in (("l", 1), ("r", -1)):
        m = (co[:, 2] < ZOOL_Z) & (co[:, 0] * teken > 0)
        f = glad((knik[0] + knik[1] / 2 - co[m, 1]) / knik[1])
        W[m, B["ball_" + kant]], W[m, B["foot_" + kant]], vast[m] = f, 1 - f, True
    return vast, W


def rond_af(W):
    """Hoogstens MEEST botten, op 1/STAPJES afgerond, som precies 1. Geeft (index, gewicht) per punt."""
    i = np.argsort(-W, axis=1, kind="stable")[:, :MEEST]
    w = np.take_along_axis(W, i, 1)
    w[w < 0.004] = 0
    w /= w.sum(1, keepdims=True)
    q = np.round(w * STAPJES).astype(np.int32)
    q[:, 0] += STAPJES - q.sum(1)
    i = np.where(q > 0, i, 0)
    return i.astype(np.uint8), (q / STAPJES).astype(np.float32)


# ================================================================ stap gewichten


def bereken_gewichten(d, knik=KNIKKEN[KNIK], alleen=None):
    """Gewichten per object, in de volgorde van het bronbestand. Met `alleen` (masker over de punten van het lichaam)
    komen alleen die punten terug; dat spaart geheugen in een proef."""
    from scipy.sparse import csr_matrix, diags, identity
    from scipy.spatial import cKDTree

    namen = d["namen"].tolist()
    B = {n: i for i, n in enumerate(namen)}
    J = {n: d["kop"][i] for n, i in B.items()}
    n0 = len(d["co0"])
    alle = np.concatenate([d["co0"], d["co1"]])
    nummer, eerste = las(alle)
    co, tri = alle[eerste].astype(float), nummer[np.concatenate([d["tri0"], d["tri1"] + n0])]
    vak, A, mid = net(co, tri, CEL)
    deel, grens = delen(A, mid, J)
    print("net:", len(co), "punten,", len(mid), "vakjes; grenzen", grens, "; vakjes per deel", np.bincount(deel).tolist(), flush=True)

    # Wat elk deel van Manny mag gebruiken: driehoeken naar hun zwaarste bot en hun kant.
    m_co, m_tri, m_W = d["m_co"], d["m_tri"], d["m_W"]
    tw = m_W[m_tri].mean(1)
    som = lambda *w: tw[:, [B[n] for n in namen if any(n.startswith(v) for v in w)]].sum(1)
    been, arm = som("thigh", "calf", "foot", "ball"), som("upperarm_twist_02", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")
    boven = som("upperarm")
    x = m_co[m_tri].mean(1)[:, 0]
    mag = {
        0: (arm < 0.5) & (been < 0.95),
        1: (x > 0) & (been > 0.2),
        2: (x < 0) & (been > 0.2),
        3: (x > 0) & (boven + arm > 0.25),
        4: (arm < 0.5) & (boven < 0.45) & (been < 0.95) & (x > 0),  # flank onder de oksel, links
        5: (arm < 0.5) & (boven < 0.45) & (been < 0.95) & (x < 0),
        6: (x > 0.0) & (arm < 0.5),  # heup en bil: niet van het andere been
        7: (x < 0.0) & (arm < 0.5),
    }
    soort = deel.copy()
    romp = deel == 0
    flank = romp & (mid[:, 2] < J["upperarm_l"][2] - 0.08) & (mid[:, 2] > 1.12)
    soort[flank & (mid[:, 0] > 0.02)], soort[flank & (mid[:, 0] < -0.02)] = 4, 5
    heup = romp & (mid[:, 2] < 1.0)
    soort[heup & (mid[:, 0] > 0.01)], soort[heup & (mid[:, 0] < -0.01)] = 6, 7
    # De neus van de laars leest Manny's voet zoveel verder naar voren af als de knik naar achter ligt.
    lees = mid.copy()
    lees[:, 1] += (BAL_MANNY - knik[0]) * glad((-0.02 - mid[:, 1]) / 0.06) * (mid[:, 2] < 0.14)
    W, ver = neem_over(lees, soort, m_co, m_tri, m_W, mag)

    # Hoofd: haar, baard en schedel volgen het hoofdbot; alleen de hals neemt Manny's verdeling over.
    as_ = eenheid(J["head"] - J["neck_01"])
    r = mid - J["neck_01"]
    straal = np.linalg.norm(r - (r @ as_)[:, None] * as_, axis=1)
    is_hoofd = np.zeros(len(mid), bool)
    is_hoofd[vak[nummer[n0:]]] = True
    haar = is_hoofd & (((straal > HALS_STRAAL) & (mid[:, 2] > HALS_Z)) | (mid[:, 2] > HOOFD_Z))
    # De linkerhand hangt star aan hand_l: zijn vingers vallen niet op Manny's vingerbotten.
    ond = J["hand_l"] - J["lowerarm_l"]
    langs = (mid - J["lowerarm_l"]) @ ond / (ond @ ond)
    vingers = [B[n] for n in namen if n.endswith("_l") and any(v in n for v in ("index", "middle", "ring", "pinky", "thumb"))]
    W[:, B["hand_l"]] += W[:, vingers].sum(1)
    W[:, vingers] = 0
    # Rechts draait een machine in haar schouder: de romp volgt daar alleen het sleutelbeen, niet de bovenarm.
    boven_r = [B[f"upperarm{v}_r"] for v in ("", "_twist_01", "_twist_02")]
    W[:, B["clavicle_r"]] += W[:, boven_r].sum(1)
    W[:, boven_r] = 0

    vast, Wv = starre_delen(mid, namen, knik)
    hand = (deel == 3) & (langs > HAND_VANAF + 0.15)
    for m, bot in ((haar, "head"), (hand, "hand_l")):
        Wv[m], vast[m] = 0, True
        Wv[m, B[bot]] = 1

    # Hoe sterk gladstrijken: huid weinig, stof meer, en het meest waar twee delen elkaar raken.
    A2 = plooien(A, mid, deel, is_hoofd)
    s = np.full(len(mid), 0.015)
    s[(deel == 0) & (mid[:, 2] < 1.47)] = 0.022
    s[(deel == 1) | (deel == 2)] = 0.022
    s[mid[:, 2] < 0.22] = 0.012
    for bot in ("calf_l", "calf_r", "lowerarm_l"):  # smalle overgang in knie en elleboog houdt daar meer volume over
        s -= GEWRICHT_MIN * np.exp(-(((mid - J[bot]) / 0.13) ** 2).sum(1))
    s += 0.028 * np.exp(-(((mid - [0, -0.02, grens["kruis_z"]]) / [0.07, 0.2, 0.07]) ** 2).sum(1))
    oksel = J["upperarm_l"] + eenheid(J["lowerarm_l"] - J["upperarm_l"]) * grens["oksel_langs_bovenarm_m"] + [-0.03, 0, -0.03]
    s += 0.015 * np.exp(-(((mid - oksel) / 0.05) ** 2).sum(1))
    W = strijk(W, A2, s, vast, Wv)

    # Terug naar de punten: gewogen gemiddelde over de vakjes binnen twee stappen op het net, met een gewicht dat aan de rand
    # nul wordt (anders tekent het raster van vakjes zich af), en daarna nog enkele rondes gladstrijken over de punten zelf.
    if alleen is not None:
        houd = np.zeros(len(co), bool)
        houd[nummer[:n0][alleen]] = True
        plek = np.cumsum(houd) - 1
        tri = plek[tri[houd[tri].all(1)]]
        co, vak, nummer = co[houd], vak[houd], plek[nummer[:n0][alleen]]
    gebruikt = np.flatnonzero(W.max(0) > 0)
    W_vol, W = W, W[:, gebruikt]
    n, K = len(co), len(mid)
    BA = (A + identity(K, np.float32, format="csr")).tocsr()
    BA = (BA @ BA).tocsr()
    Wp = np.empty((n, len(gebruikt)), np.float32)
    for k0 in range(0, n, 200_000):
        v = vak[k0 : k0 + 200_000]
        aantal = np.diff(BA.indptr)[v]
        a = np.repeat(np.arange(len(v)), aantal)
        b = BA.indices[np.repeat(BA.indptr[v] - np.cumsum(aantal) + aantal, aantal) + np.arange(len(a))]
        g = np.maximum(1 - ((co[k0 + a] - mid[b]) ** 2).sum(1) / (2 * CEL) ** 2, 0) ** 2 + 1e-6
        P = csr_matrix((g.astype(np.float32), (a, b)), shape=(len(v), K))
        Wp[k0 : k0 + len(v)] = (P @ W) / np.asarray(P.sum(1))
    r = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    N = csr_matrix((np.ones(len(r), np.float32), r.T), shape=(n, n))
    N = N + N.T
    N = (diags(1 / np.maximum(np.asarray(N.sum(1)).ravel(), 1)) @ N).astype(np.float32).tocsr()
    for _ in range(NA_RONDES):
        glad_ = N @ Wp
        glad_ *= 0.6
        Wp *= 0.4
        Wp += glad_
    Wp /= np.maximum(Wp.sum(1, keepdims=True), 1e-12)  # losse punten aan een snijrand hebben geen buren
    del N, r, BA
    vast_p, Wv_p = starre_delen(co, namen, knik)
    Wp[vast_p] = Wv_p[np.ix_(vast_p, gebruikt)]
    del Wv_p
    volledig = lambda w: _alle_botten(w, gebruikt, len(namen))
    if alleen is not None:
        return volledig(Wp[nummer]), None
    W = W_vol
    Wp = Wp[nummer]
    uit = [volledig(Wp[:n0]), volledig(Wp[n0:])]
    del Wp

    # Robotarm: star per bot; alleen de kabel plooit mee met het lichaam ernaast.
    ra = d["co2"].astype(float)
    Wr = np.zeros((len(ra), len(namen)), np.float32)
    ell, pols, sch = J["lowerarm_r"], J["hand_r"], J["upperarm_r"]
    midden = eenheid(eenheid(ell - sch) + eenheid(pols - ell))
    onder, handje = (ra - ell) @ midden > 0, (ra - pols) @ eenheid(pols - ell) > 0
    q = ROBOT_SLEUTELBEEN
    sleutel = (ra[:, 0] > q["x"]) | ((ra[:, 2] > q["z_oog"]) & (ra[:, 0] > q["x_oog"]))
    kabel = (ra[:, 0] > ROBOT_KABEL["x"]) & (ra[:, 2] < ROBOT_KABEL["z"])
    bot = np.where(kabel, -1, np.where(sleutel, B["clavicle_r"], np.where(handje & onder, B["hand_r"], np.where(onder, B["lowerarm_r"], B["upperarm_r"]))))
    Wr[np.flatnonzero(~kabel), bot[~kabel]] = 1
    lijf = np.flatnonzero((deel == 0) & (mid[:, 0] < 0))
    ver_k, k = cKDTree(mid[lijf]).query(ra[kabel], 12)
    g = 1 / (ver_k + 0.01) ** 2
    Wr[kabel] = np.einsum("ij,ijk->ik", g / g.sum(1, keepdims=True), W[lijf[k]])
    uit.append(Wr)
    extra = {"grenzen": grens, "vakjes": int(K), "afstand_tot_manny_cm_mediaan_99_max": (np.percentile(ver, [50, 99, 100]) * 100).round(1).tolist()}
    np.savez(os.path.join(d["_werk"], "deel.npz"), deel=deel[vak][nummer][:n0])
    return uit, extra


def _alle_botten(w, kolommen, aantal):
    uit = np.zeros((len(w), aantal), np.float32)
    uit[:, kolommen] = w
    return uit


def stap_gewichten(p):
    d = lees_punten(p)
    d["_werk"] = p.werk
    W, extra = bereken_gewichten(d)
    namen = d["namen"]
    uit, tel = {"botnamen": namen}, {}
    for naam, w in zip(OBJECTEN, W):
        i, g = rond_af(w)
        aantal = (g > 0).sum(1)
        uit[naam + "_bot"], uit[naam + "_gewicht"] = i, g
        tel[naam] = {"punten": len(g), "meer_dan_4_botten": int((aantal > 4).sum()), "deel_meer_dan_4": round(float((aantal > 4).mean()), 3),
                     "meeste_botten": int(aantal.max()), "gemiddeld": round(float(aantal.mean()), 2)}
        print(naam, tel[naam], flush=True)
    np.savez_compressed(p.npz, **uit)
    p.schrijf(gewichten={**extra, **tel})


# ================================================================ standen: draaiingen en plekken per bot


class Pop:
    """Een stand als wereldmatrix per bot, vanaf de rust: punt_in_stand = D[bot] @ punt_in_rust."""

    def __init__(self, namen, ouder, kop):
        self.n, self.ouder, self.J = list(namen), ouder, {n: kop[i] for i, n in enumerate(namen)}
        self.i = {n: i for i, n in enumerate(self.n)}
        self.lok = {}  # eigen draaiing om het gewricht, in de rustassen die met de ouder meedraaien
        self.schuif = np.zeros(3)

    def D(self, bot):
        i = self.i[bot]
        o = self.ouder[i]
        M = self.D(self.n[o]).copy() if o >= 0 else np.eye(4)
        if bot == "pelvis":
            M[:3, 3] += self.schuif
        if bot in self.lok:
            R, h = self.lok[bot], self.J[bot]
            T = np.eye(4)
            T[:3, :3], T[:3, 3] = R, h - R @ h
            M = M @ T
        return M

    def plek(self, bot):
        return (self.D(bot) @ np.append(self.J[bot], 1))[:3]

    def ouder_R(self, bot):
        return self.D(self.n[self.ouder[self.i[bot]]])[:3, :3]

    def zet_wereld(self, bot, R):
        self.lok[bot] = self.ouder_R(bot).T @ R

    def ledemaat(self, boven, onder, eind, u, l, n, n0=None):
        """Bovenste en onderste bot naar richting u en l, met n als as van het scharnier (en n0 in rust)."""
        u0, l0 = self.J[onder] - self.J[boven], self.J[eind] - self.J[onder]
        n0 = np.cross(u0, l0) if n0 is None else np.asarray(n0, float)
        for bot, a0, a in ((boven, u0, u), (onder, l0, l)):
            self.zet_wereld(bot, _stelsel(a, n) @ _stelsel(a0, n0).T)

    def twist(self, bot, as_, hulp):
        """Geeft de hulpbotten hun deel van de draaiing van `bot` om de lengteas."""
        if bot not in self.lok:
            return
        R, a = self.lok[bot], eenheid(as_)
        k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
        hoek = math.degrees(2 * math.atan2(k @ a, 1 + np.trace(R)))
        zwaai = R @ rot(a, -hoek)
        eigen = hulp[0][0].rsplit("_twist", 1)[0] + bot[-2:] == bot
        for naam, f in hulp:
            # Bij bovenarm en dij hangt het hulpbot ónder het bot dat draait: het draait dan terug.
            self.lok[naam + bot[-2:]] = rot(a, hoek * (f - 1)) if eigen else rot(a, hoek * f)
        return hoek, zwaai


def _stelsel(a, n):
    a = eenheid(a)
    n = np.asarray(n, float)
    n = eenheid(n - (n @ a) * a)
    return np.stack([a, n, np.cross(a, n)], 1)


def maak_stand(st, namen, ouder, kop):
    P = Pop(namen, ouder, kop)
    draai = lambda q, f=1.0: rot((0, 0, 1), q.get("draai", 0) * f) @ rot((1, 0, 0), q.get("voor", 0) * f) @ rot((0, 1, 0), q.get("zij", 0) * f)
    b = st.get("bekken", {})
    P.schuif, P.lok["pelvis"] = np.array(b.get("schuif", (0, 0, 0)), float), draai(b)
    for bot, f in ROMP_DEEL.items():
        P.lok[bot] = draai(st.get("romp", {}), f)
    for bot, f in (("neck_01", 0.3), ("neck_02", 0.3), ("head", 0.4)):
        P.lok[bot] = draai(st.get("hoofd", {}), f)
    J = P.J
    for k, teken in (("l", 1), ("r", -1)):
        a = st.get("arm_" + k)
        if a:
            heffen, voor = a.get("sleutel", (0, 0))
            P.lok["clavicle_" + k] = rot((0, 0, 1), -teken * voor) @ rot((0, 1, 0), -teken * heffen)
            P.ledemaat("upperarm_" + k, "lowerarm_" + k, "hand_" + k, a["u"], a["l"], np.cross(eenheid(a["u"]), eenheid(a["l"])))
            as_ = eenheid(J["hand_" + k] - J["lowerarm_" + k])
            draai_, buig = a.get("hand", (0, 0))
            P.lok["hand_" + k] = rot(as_, teken * draai_) @ rot(np.cross(J["lowerarm_" + k] - J["upperarm_" + k], as_), buig)
        q = st.get("been_" + k)
        if q:
            gier = rot((0, 0, 1), teken * q.get("gier", 0))
            if "bal" in q:
                hak = rot((1, 0, 0), q.get("hak", 0))
                Rv = gier @ hak
                bal = np.array([*q["bal"], J["ball_" + k][2]])
                enkel = bal + Rv @ (J["foot_" + k] - J["ball_" + k])
            else:
                stamp, gier2 = q["voet"]
                enkel, Rv, gier = np.array(q["enkel"], float), rot((0, 0, 1), teken * gier2) @ rot((1, 0, 0), stamp), None
            H = P.plek("thigh_" + k)
            l1, l2 = np.linalg.norm(J["calf_" + k] - J["thigh_" + k]), np.linalg.norm(J["foot_" + k] - J["calf_" + k])
            r = enkel - H
            lengte = np.linalg.norm(r)
            if lengte > (l1 + l2) * 0.9995:
                print("  let op: been", k, "te kort,", round((lengte - l1 - l2) * 100, 1), "cm", flush=True)
                lengte = (l1 + l2) * 0.9995
            e = eenheid(r)
            knie = np.array(q["knie"], float) if "knie" in q else (gier @ np.array([0, -1.0, 0]) if gier is not None else np.array([0, -0.3, 1.0]))
            knie = eenheid(knie - (knie @ e) * e)
            c = (l1**2 + lengte**2 - l2**2) / (2 * l1 * lengte)
            K = e * l1 * c + knie * l1 * math.sqrt(max(0, 1 - c * c))
            n = -np.cross(e, knie)
            P.ledemaat("thigh_" + k, "calf_" + k, "foot_" + k, K, e * lengte - K, n, (1, 0, 0))
            P.zet_wereld("foot_" + k, Rv)
            if gier is not None:
                P.zet_wereld("ball_" + k, gier)
        for bot, van, naar in (("upperarm", "upperarm", "lowerarm"), ("hand", "lowerarm", "hand"), ("thigh", "thigh", "calf"), ("foot", "calf", "foot")):
            P.twist(f"{bot}_{k}", J[f"{naar}_{k}"] - J[f"{van}_{k}"], TWIST[bot])
    return P


def matrices(P):
    return np.array([P.D(n) for n in P.n])


def vervorm(co, bot, g, D):
    """Zelfde rekenwerk als het Armature-blok van Blender en Unreal: gewogen gemiddelde van de botmatrices."""
    uit = np.zeros((len(co), 3))
    h = np.c_[co, np.ones(len(co))]
    for k in range(bot.shape[1]):
        m = g[:, k] > 0
        if m.any():
            uit[m] += g[m, k, None] * np.einsum("nij,nj->ni", D[bot[m, k], :3].astype(np.float32), h[m])
    return uit


# ================================================================ stap standen


def stap_standen(p):
    import bpy
    from mathutils import Matrix

    d, z = lees_punten(p), np.load(p.npz)
    namen = d["namen"].tolist()
    bpy.ops.wm.open_mainfile(filepath=p.basis)
    for ob in [o for o in bpy.data.objects if o.name not in ("Armature", "SKM_Manny_Simple")]:
        bpy.data.objects.remove(ob)
    with bpy.data.libraries.load(p.bron, link=False) as (van, naar):
        naar.objects = list(OBJECTEN)
    sc = bpy.context.scene
    kol = bpy.data.collections.new("LV01_rig")
    sc.collection.children.link(kol)
    arm = bpy.data.objects["Armature"]
    for naam in OBJECTEN:
        ob = bpy.data.objects[naam]
        kol.objects.link(ob)
        bot, q = z[naam + "_bot"], np.round(z[naam + "_gewicht"] * STAPJES).astype(np.int32)
        pt = np.repeat(np.arange(len(bot)), bot.shape[1])
        m = q.ravel() > 0
        pt, sl = pt[m], bot.ravel()[m].astype(np.int64) * (STAPJES + 1) + q.ravel()[m]
        orde = np.argsort(sl, kind="stable")
        pt, sl = pt[orde], sl[orde]
        grens = np.flatnonzero(np.r_[True, np.diff(sl) > 0, True])
        groep = {}
        for a, b in zip(grens[:-1], grens[1:]):
            i, w = divmod(int(sl[a]), STAPJES + 1)
            if i not in groep:
                groep[i] = ob.vertex_groups.new(name=namen[i])
            groep[i].add(pt[a:b].tolist(), w / STAPJES, "REPLACE")
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        ob.parent = arm
        print(naam, len(groep), "groepen", flush=True)
    manny = bpy.data.objects["SKM_Manny_Simple"]
    manny.hide_render = manny.hide_viewport = True

    rust = d["rust"]
    arm.animation_data_create()
    for naam, st in STANDEN.items():
        P = maak_stand(st, namen, d["ouder"], d["kop"])
        act = bpy.data.actions.new("ST_" + naam)
        act.use_fake_user = True
        arm.animation_data.action = act
        for i, bot in enumerate(namen):
            pb = arm.pose.bones[bot]
            pb.rotation_mode = "QUATERNION"
            h, R = np.append(d["kop"][i], 1), P.lok.get(bot, np.eye(3))
            T = np.eye(4)
            T[:3, :3], T[:3, 3] = R, h[:3] - R @ h[:3] + (P.schuif if bot == "pelvis" else 0)
            pb.matrix_basis = Matrix(np.linalg.inv(rust[i]) @ T @ rust[i])
            pb.keyframe_insert("rotation_quaternion", frame=1)
            pb.keyframe_insert("location", frame=1)
        # Controle: Blender en de eigen rekenwijze moeten dezelfde botten geven.
        bpy.context.view_layer.update()
        M = matrices(P)
        fout = max(np.abs(np.array(arm.pose.bones[b].matrix) - M[i] @ rust[i]).max() for i, b in enumerate(namen))
        print("stand", naam, "grootste verschil met Blender", f"{fout:.1e}", flush=True)
    sc.frame_set(1)
    arm.animation_data.action = bpy.data.actions["ST_ontspannen"]
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=p.blend, compress=True)


# ================================================================ stap meten


def rek(a, b, tri):
    """Per driehoek: oppervlakteverhouding en de sterkste en zwakste rek in het vlak."""
    def rand(c):
        e1, e2 = c[tri[:, 1]] - c[tri[:, 0]], c[tri[:, 2]] - c[tri[:, 0]]
        return e1, e2
    e1, e2 = rand(a)
    x = np.linalg.norm(e1, axis=1)
    u = e1 / np.maximum(x, 1e-12)[:, None]
    y1 = (e2 * u).sum(1)
    y2 = np.linalg.norm(e2 - y1[:, None] * u, axis=1)
    ok = (x > 1e-5) & (y2 > 1e-5)
    x, y1, y2 = x[ok], y1[ok], y2[ok]
    f1, f2 = (v[ok] for v in rand(b))
    A = f1 / x[:, None]
    C = (f2 - A * y1[:, None]) / y2[:, None]
    aa, bb, ab = (A * A).sum(1), (C * C).sum(1), (A * C).sum(1)
    h, v = (aa + bb) / 2, np.sqrt(((aa - bb) / 2) ** 2 + ab**2)
    s1, s2 = np.sqrt(h + v), np.sqrt(np.maximum(h - v, 0))
    return ok, s1 * s2, s1, s2


def streekmasker(co, tri, s, J):
    c = co[tri].mean(1)
    if "bot" in s:
        return ((c - J[s["bot"]]) ** 2).sum(1) < s["straal"] ** 2
    return np.all([(c[:, k] > a) & (c[:, k] < b) for k, (a, b) in enumerate(s["doos"])], axis=0)


def volume(co, tri):
    """Volume van een stuk schil; de open randen worden met een waaier naar hun midden gesloten."""
    r = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    N = int(tri.max()) + 1
    heen, terug = r[:, 0].astype(np.int64) * N + r[:, 1], r[:, 1].astype(np.int64) * N + r[:, 0]
    rand = r[~np.isin(heen, terug)]
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    _, lab = connected_components(coo_matrix((np.ones(len(rand)), rand.T), shape=(N, N)), directed=False)
    o = co[tri[0, 0]]
    q = co - o
    v = np.einsum("ij,ij->i", q[tri[:, 0]], np.cross(q[tri[:, 1]], q[tri[:, 2]])).sum()
    for l in np.unique(lab[rand[:, 0]]):
        e = rand[lab[rand[:, 0]] == l]
        m = q[e[:, 0]].mean(0)
        v += np.einsum("j,ij->i", m, np.cross(q[e[:, 1]], q[e[:, 0]])).sum()
    return abs(v) / 6


def stap_meten(p):
    d, z = lees_punten(p), np.load(p.npz)
    namen = d["namen"].tolist()
    J = {n: d["kop"][i] for i, n in enumerate(namen)}
    deel = np.load(os.path.join(p.werk, "deel.npz"))["deel"]
    nummer, eerste = las(d["co0"])
    lig = [("lichaam", d["co0"][eerste].astype(float), nummer[d["tri0"]], z["LV01_T_lichaam_bot"][eerste], z["LV01_T_lichaam_gewicht"][eerste])]
    mi, mg = rond_af(d["m_W"].copy())
    mn, me = las(d["m_co"])
    lig.append(("manny", d["m_co"][me].astype(float), mn[d["m_tri"]], mi[me], mg[me]))
    dl = deel[eerste]
    stuk = {}
    for naam, (a, b, t0, t1, wat) in STUKKEN.items():
        for soort, co, tri, bot, g in lig:
            as_ = J[b] - J[a]
            t = (co - J[a]) @ as_ / (as_ @ as_)
            af = np.linalg.norm(co - J[a] - t[:, None] * as_, axis=1)
            m = (t > t0) & (t < t1)
            m &= (dl == {"been_l": 1, "been_r": 2, "arm_l": 3}[wat]) if soort == "lichaam" else (af < 0.14) & (co[:, 0] * J[a][0] > 0)
            stuk[naam, soort] = tri[m[tri].all(1)]
    mask = {(s, soort): streekmasker(co, tri, q, J) for s, q in STREKEN.items() for soort, co, tri, _, _ in lig}
    uit, vol = {}, {}
    for stand, st in STANDEN.items():
        D = matrices(maak_stand(st, namen, d["ouder"], d["kop"]))
        uit[stand], vol[stand] = {}, {}
        for soort, co, tri, bot, g in lig:
            na = vervorm(co, bot, g, D)
            for s in STREKEN:
                _, opp, s1, s2 = rek(co, na, tri[mask[s, soort]])
                r = {"opp_p1_p50_p99": np.percentile(opp, [1, 50, 99]).round(2).tolist(), "rek_p99": round(float(np.percentile(s1, 99)), 2),
                     "krimp_p1": round(float(np.percentile(s2, 1)), 2), "deel_boven_1.5x_rek": round(float((s1 > 1.5).mean()), 3),
                     "deel_onder_0.5x": round(float((s2 < 0.5).mean()), 3)}
                uit[stand].setdefault(s, {})[soort] = r
            for naam in STUKKEN:
                t = stuk[naam, soort]
                vol[stand].setdefault(naam, {})[soort] = round(float(volume(na, t) / volume(co, t)), 3)
        print("==", stand)
        for s, r in uit[stand].items():
            a, b = r["lichaam"], r["manny"]
            if a["rek_p99"] > 1.15 or a["krimp_p1"] < 0.85:
                print(f"  {s:17s} opp {a['opp_p1_p50_p99']} rek {a['rek_p99']} krimp {a['krimp_p1']} >1.5: {a['deel_boven_1.5x_rek']} <0.5: {a['deel_onder_0.5x']} | manny opp {b['opp_p1_p50_p99']} rek {b['rek_p99']}")
        print("  volume", {k: (v["lichaam"], v["manny"]) for k, v in vol[stand].items() if abs(v["lichaam"] - 1) > 0.02}, flush=True)
    p.schrijf(streken=uit, volume=vol)


def stap_bal(p):
    """Rolt de linkerlaars af (hak 40 graden omhoog, tenen plat) met elke knik uit KNIKKEN; cijfers en een beeld."""
    d = lees_punten(p)
    d["_werk"] = p.werk
    namen, co = d["namen"].tolist(), d["co0"].astype(float)
    J = d["kop"][namen.index("ball_l")]
    R = rot((1, 0, 0), 40)
    D = np.repeat(np.eye(4)[None], len(namen), 0)
    for i, n in enumerate(namen):
        if n.endswith("_l") and n.startswith(("foot", "calf")):
            D[i, :3, :3], D[i, :3, 3] = R, J - R @ J
    laars = (co[:, 2] < 0.20) & (co[:, 0] > 0.05) & (co[:, 0] < 0.25)
    nieuw = np.cumsum(laars) - 1
    tri = nieuw[d["tri0"][laars[d["tri0"]].all(1)]]
    zool, uit, mesh = co[laars, 2] < 0.012, {}, {}
    m = streekmasker(co[laars], tri, STREKEN["voorvoet_l"], None)
    for naam, knik in KNIKKEN.items():
        W, _ = bereken_gewichten(d, knik, laars)
        i, g = rond_af(W)
        na = vervorm(co[laars], i, g, D)
        _, opp, s1, s2 = rek(co[laars], na, tri[m])
        steun = zool & (na[:, 2] < 0.004)
        uit[naam] = {"steunvlak_lengte_mm": round(float(np.ptp(na[steun, 1]) * 1000)), "diepste_punt_mm": round(float(na[:, 2].min() * 1000), 1),
                     "voorvoet_opp_p1_p50_p99": np.percentile(opp, [1, 50, 99]).round(2).tolist(), "deel_onder_0.5x": round(float((s2 < 0.5).mean()), 3),
                     "deel_boven_1.5x": round(float((s1 > 1.5).mean()), 3)}
        mesh[naam] = na
        print("bal", naam, uit[naam], flush=True)
    p.schrijf(bal_van_de_voet=uit)
    np.savez(os.path.join(p.werk, "bal.npz"), masker=laars, **mesh)


def stap_balbeeld(p):
    import bpy

    z = np.load(os.path.join(p.werk, "bal.npz"))
    sc, neem, bewaar, _ = opstelling(p)
    bron = bpy.data.objects["LV01_T_lichaam"].data
    _, tri = _mesh(bron)
    uv = np.empty(2 * len(bron.loops), np.float32)
    bron.uv_layers[0].data.foreach_get("uv", uv)
    heel = z["masker"][tri].all(1)
    tri, uv = (np.cumsum(z["masker"]) - 1)[tri[heel]], uv.reshape(-1, 3, 2)[heel]
    for n in OBJECTEN:
        bpy.data.objects[n].hide_render = True
    rij = []
    for naam in KNIKKEN:
        me = bpy.data.meshes.new("LR_laars")
        me.from_pydata(z[naam], [], tri)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(tri), bool))
        me.materials.append(bron.materials[0])
        ob = bpy.data.objects.new("LR_laars", me)
        sc.collection.objects.link(ob)
        rij.append(np.concatenate([neem((0.158, -0.10, 0.075), 0.14, 85, 3, t, 640, 560) for t in (True, False)], 0))
        bpy.data.objects.remove(ob)
    bewaar(np.concatenate(rij, 1), "bal_van_de_voet_" + "_".join(KNIKKEN))


# ================================================================ stap beelden


def opstelling(p):
    import bpy
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=p.blend)
    sc, arm = bpy.context.scene, bpy.data.objects["Armature"]
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device, c.samples, c.use_denoising, c.max_bounces = "CPU", 10, True, 3
    c.use_adaptive_sampling = False
    sc.render.use_persistent_data = True
    sc.render.resolution_percentage, sc.render.film_transparent = 100, False
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
    sc.world = bpy.data.worlds.new("LR_wereld")
    sc.world.use_nodes = True
    lucht = sc.world.node_tree.nodes["Background"].inputs
    lucht["Color"].default_value = (0.7, 0.7, 0.72, 1)
    zon = bpy.data.objects.new("LR_zon", bpy.data.lights.new("LR_zon", "SUN"))
    cam = bpy.data.objects.new("LR_cam", bpy.data.cameras.new("LR_cam"))
    zon.data.angle, cam.data.type = 0.1, "ORTHO"
    vloer = bpy.data.objects.new("LR_vloer", bpy.data.meshes.new("LR_vloer"))
    vloer.data.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    vmat = bpy.data.materials.new("LR_vloer")
    vmat.use_nodes = True
    vmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.45, 0.45, 0.46, 1)
    vloer.data.materials.append(vmat)
    for o in (zon, cam, vloer):
        sc.collection.objects.link(o)
    sc.camera = cam
    # Grijs als schakelaar in het materiaal zelf: dan blijft de zware mesh staan tussen twee beelden.
    schakel = []
    for mat in {bpy.data.objects[n].data.materials[0] for n in OBJECTEN}:
        nt = mat.node_tree
        uit = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        oud = uit.inputs["Surface"].links[0].from_socket
        mix, gr, w = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeValue")
        gr.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
        for a, b in ((w.outputs[0], mix.inputs[0]), (oud, mix.inputs[1]), (gr.outputs[0], mix.inputs[2]), (mix.outputs[0], uit.inputs["Surface"])):
            nt.links.new(a, b)
        schakel.append(w)
    tijdelijk = os.path.join(p.werk, "beeld.png")

    def neem(midden, half, hoek, helling, tex, b, h):
        a, e = math.radians(hoek), math.radians(helling)
        weg = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        cam.location = Vector([float(v) for v in midden]) + weg * 4
        cam.rotation_euler = weg.to_track_quat("Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y = b, h
        cam.data.ortho_scale = 2 * half
        s = a + math.radians(-35 if tex else -60)
        zon.rotation_euler = Vector((math.sin(s), -math.cos(s), 0.8)).to_track_quat("Z", "Y").to_euler()
        zon.data.energy = 2.4 if tex else 3.0
        lucht["Strength"].default_value = 0.9 if tex else 0.45
        for w in schakel:
            w.outputs[0].default_value = 0.0 if tex else 1.0
        if vloer.hide_render != (helling < 0):
            vloer.hide_render = helling < 0
        sc.render.filepath = tijdelijk
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tijdelijk, check_existing=False)
        px = np.empty(4 * b * h, np.float32)
        im.pixels.foreach_get(px)
        bpy.data.images.remove(im)
        return px.reshape(h, b, 4)[::-1, :, :3].copy()

    def bewaar(x, naam):
        h, b = x.shape[:2]
        v = np.ones((h, b, 4), np.float32)
        v[:, :, :3] = x
        im = bpy.data.images.new("LR_uit", b, h, alpha=False)
        im.pixels.foreach_set(v[::-1].ravel())
        im.filepath_raw, im.file_format = os.path.join(p.beelden, naam + ".jpg"), "JPEG"
        im.save()
        bpy.data.images.remove(im)
        print("beeld", naam, flush=True)

    return sc, neem, bewaar, arm


def stap_beelden(p, wie=None):
    import bpy

    d = lees_punten(p)
    namen = d["namen"].tolist()
    sc, neem, bewaar, arm = opstelling(p)
    for stand in wie or STANDEN:
        P = maak_stand(STANDEN[stand], namen, d["ouder"], d["kop"])
        arm.animation_data.action = bpy.data.actions["ST_" + stand]
        sc.frame_set(1)
        punten = np.array([P.plek(n) for n in namen if not n.startswith(("ik_", "root", "inter", "center"))])
        m = (punten.min(0) + punten.max(0)) / 2
        top = max(punten[:, 2].max() + 0.22, 1.2)
        midden = (m[0], m[1], top / 2 - 0.02)
        if stand != "op_de_tenen":
            bewaar(np.concatenate([neem(midden, top / 2 + 0.05, h, 4, True, 800, 1000) for h in KANTEN_VOL.get(stand, (0, 40))], 1), stand + "_vol")
        blad = []
        for naam, botten, half, hoek, helling in DICHTBIJ[stand]:
            q = np.mean([P.plek(b) for b in botten], 0)
            blad.append(np.concatenate([neem(q, half, hoek, helling, t, 560, 560) for t in (True, False)], 0))
        bewaar(np.concatenate(blad, 1), stand + "_dichtbij")


STAPPEN = {"gewichten": stap_gewichten, "standen": stap_standen, "meten": stap_meten, "bal": stap_bal, "balbeeld": stap_balbeeld, "beelden": stap_beelden}


def main(argv):
    p = Paden(*argv[:3])
    for stap in argv[3:] or list(STAPPEN):
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))


if __name__ == "__main__":
    main(sys.argv[1:])
