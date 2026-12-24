"""Herbouwt de schouder en de elleboog van de robotarm in delen (robotarm_tripo_v1.blend -> robotarm_tripo_v2.blend).

De vingers, de hand en de zijband blijven zoals `robotarm_tripo.py` ze maakte. Nieuw zijn:
    bovenarm          kooi met haak en kettingen in één stuk, uit de geometrie van de generator, aan upperarm_r
    schouder_kogel    geribde bol die de open achterkant van de kooi vult, aan upperarm_r
    schouderkom       gegoten kraag met bouten rond die bol, aan clavicle_r
    schouderstomp     dichte leren manchet over het gat in de romp, met gewichten (hoekpuntgroepen) van het lichaam
    elleboog_*        steviger scharnier: klemmen 22 mm dichter bij elkaar, gebogen banden en tandsegmenten ertussen

Draaien (bpy als module, zonder venster):
    python robotarm_tripo_schouder.py <map arm-tripo> <map lichaam/rig> <map arm-tripo-v2> [stap ...]      zonder stap: alles

Stappen: haal (standen uit de rig), bouw, blend, standen (doorsnijdingen, cijfers.json), beelden (los: beelden:dichtbij,...).

Hoe de schouder vrij blijft: alles wordt gemeten als straal vanaf het draaipunt S (de kop van upperarm_r), per richting
theta (0 = naar de romp) en phi (0 = boven, 90 = voor, 180 = onder, 270 = achter). Voor elke stand wordt bekeken hoe ver
lichaam, kraag en manchet in elke richting van de arm weg blijven. Waar de kooi daar voorbij steekt, wordt hij tegen die
grens aan geplet: de vorm en de textuur van de generator blijven, er komen geen sneden bij. Maten in mm, tenzij anders gezegd.
"""

import json
import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "robotarm")]

import bpy  # noqa: E402  (brengt mathutils mee)
import robotarm_tripo as RT  # noqa: E402
from robotarm_tripo import MM, Mesh, boog, eenheid, houd, knip, maak_object, moer, open_randen, plaat, rek, samen, staaf, stand  # noqa: E402

# ---------------------------------------------------------------- met het oog gekozen maten
# Haak en kettingen: de top van de kooi zakt LAAG mm, het oog krijgt schaal en schuift (x: min is weg van de hals).
LAAG, OOG_SCHAAL, OOG_SCHUIF = 14.0, 0.85, (-12.0, 5.0, 0.0)
OOG_VOET = (29.0, -12.0, 66.0)
# Snede waar de generator de arm van de romp losscheurde: hoek theta per phi. De rafels erbuiten vallen weg.
KOOI_RAND = ((0, 90, 135, 180, 225, 270, 360), (37, 45, 58, 66, 58, 45, 37))
KOGEL = 75.0  # straal van de geribde bol
KOM_R = 95.0  # buitenkant van de kraag; hij is 8 mm dik
KOM_BINNEN = ((0, 60, 100, 180, 260, 300, 360), (43, 43, 44, 47, 44, 43, 43))  # theta van de rand aan de rompkant
KOM_BREED = ((0, 45, 90, 180, 270, 315, 360), (13, 14, 17, 20, 17, 14, 13))  # breedte in graden theta
KOM_OPEN = 34.0  # zoveel graden phi links en rechts van boven blijft open: daar komt de haak langs
MANCHET_DIEP = 112.0  # de manchet ligt in het midden zo ver van S: de haak draait daarin bij een geheven arm
MANCHET_DIK = 1.6
SPELING = 2.2  # tussen kooi en alles wat niet meedraait

# Elleboog: scharnierpunt gezien vanaf de bovenarm (armruimte van robotarm_tripo), en hoe ver elke klem opschuift.
ELLEBOOG = (277.7, -39.5, 12.0)
KLEM_OP = 10.0
KLEM1, KLEM2 = 232.0, 293.0  # waar de klemmen van de generator ophouden

EXTRA = {  # tussenstanden: tellen mee bij het vrijmaken van de kooi
    "tussen_zij_60": {"upperarm_r": (-1.0, 0.0, -0.5)},
    "tussen_vooruit_70": {"upperarm_r": (-0.15, -1.0, -0.4)},
    "tussen_schuin_omhoog": {"clavicle_r": ("wereld", (0, 1, 0), 12), "upperarm_r": (-0.8, -0.1, 0.5)},
    "tussen_schuin_voor": {"clavicle_r": ("wereld", (0, 1, 0), 12), "upperarm_r": (-0.4, -0.9, 0.5)},
}
KEUR = ["rust", "arm_langs_lichaam", "arm_zijwaarts", "arm_vooruit_45", "arm_vooruit", "arm_omhoog", "arm_omhoog_sleutelbeen_30",
        "ST_ontspannen", "ST_armen_omhoog", "ST_stoot_links", "ST_hurkzit", "ST_hoge_trap", "ST_voorover_draai", "ST_uitval",
        "elleboog_0", "elleboog_45", "elleboog_90", "elleboog_130"]
WEG = ("bovenarm", "elleboog_wang_1", "elleboog_wang_2", "elleboog_schot_boven", "elleboog_pen", "onderarm", "elleboog_schot_onder",
       "elleboog_naaf", "draaikrans_onderarm", "polsdeel", "grondplaat", "schouder_kogel", "haak_console", "tophaak")
SCHARNIER = {frozenset(q) for q in RT.SCHARNIERPAREN} | {frozenset(q) for q in (
    ("elleboog_onder", "elleboog_boven"), ("elleboog_onder", "elleboog_pen"), ("schouderkom", "schouderstomp"))}


class Paden:
    def __init__(self, v1, rig, uit):
        self.v1, self.rig, self.uit = v1, rig, uit
        self.werk, self.beelden = os.path.join(uit, "werk"), os.path.join(uit, "beelden")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)
        self.blend1, self.blend = os.path.join(v1, "robotarm_tripo_v1.blend"), os.path.join(uit, "robotarm_tripo_v2.blend")

    def w(self, naam):
        return os.path.join(self.werk, naam)

    def cijfers(self, **deel):
        f = os.path.join(self.uit, "cijfers.json")
        alles = json.load(open(f, encoding="utf-8")) if os.path.isfile(f) else {}
        alles.update(deel)
        json.dump(alles, open(f, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def punt4(M, q):
    return (M @ np.append(q, 1))[:3]


def kop(bot):
    import armkit

    return np.array(armkit.F(bot))[:3, 3]


# ---------------------------------------------------------------- standen en lichaam

def stap_haal(p):
    """De zeven ST_-standen als matrix per bot, rechtstreeks uit de acties van de rig."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(os.path.join(p.rig, "lichaam_rig_v1.blend")) as (van, naar):
        naar.objects, naar.actions = ["Armature"], [n for n in van.actions if n.startswith("ST_")]
    A = bpy.data.objects["Armature"]
    bpy.context.scene.collection.objects.link(A)
    A.animation_data_create()
    namen = [b.name for b in A.data.bones]
    rust = {n: np.linalg.inv(np.array(A.data.bones[n].matrix_local)) for n in namen}
    uit = {"namen": np.array(namen), "ouder": np.array([namen.index(b.parent.name) if b.parent else -1 for b in A.data.bones])}
    for act in sorted(bpy.data.actions, key=lambda a: a.name):
        A.animation_data.action = act
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()
        uit[act.name] = np.array([np.array(A.pose.bones[n].matrix) @ rust[n] for n in namen])
    np.savez(p.w("standen.npz"), **uit)
    print("standen uit de rig:", [k for k in uit if k.startswith("ST_")])


class Rig:
    """Standen als matrix per bot (rust -> stand) en het lichaam met zijn gewichten."""

    def __init__(self, p):
        self.st = np.load(p.w("standen.npz"))
        self.namen, self.ouder = self.st["namen"].tolist(), self.st["ouder"]
        self.i = {n: k for k, n in enumerate(self.namen)}
        self.pt = np.load(os.path.join(p.rig, "werk", "punten.npz"))
        self.gw = np.load(os.path.join(p.rig, "gewichten.npz"))
        assert self.gw["botnamen"].tolist() == self.namen

    def D(self, naam):
        if naam.startswith("ST_"):
            return self.st[naam]
        H = RT.houding(EXTRA[naam] if naam in EXTRA else RT.STANDEN[naam])
        M = np.tile(np.eye(4), (len(self.namen), 1, 1))
        for k, n in enumerate(self.namen):
            M[k] = H[n] if n in H else M[self.ouder[k]] if self.ouder[k] >= 0 else M[k]
        return M

    def lijf(self, k, test=None):
        """(co in m, tri, bot, gewicht) van LV01_T_lichaam (0) of LV01_T_hoofd (1), beperkt tot test(driehoeken)."""
        co, tri = self.pt[f"co{k}"], self.pt[f"tri{k}"]
        if test is not None:
            tri = tri[test(co[tri])]
        pt, ix = np.unique(tri, return_inverse=True)
        o = ("LV01_T_lichaam", "LV01_T_hoofd")[k]
        return co[pt].astype(float), ix.reshape(-1, 3), self.gw[o + "_bot"][pt], self.gw[o + "_gewicht"][pt]


def buig(co, bot, g, D):
    from lichaam_rig import vervorm

    return vervorm(co, bot, g, D)


def stralen(co, tri, o, d):
    """Afstand (m) vanaf o tot de eerste treffer in elke richting d; 9 als er niets is."""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh

    sc = rs.EmbreeScene()
    TriangleMesh(sc, co[tri].astype(np.float32))
    h = sc.run(np.tile(o, (len(d), 1)).astype(np.float32), d.astype(np.float32), query="DISTANCE")
    return np.minimum(h, 9.0)


# ---------------------------------------------------------------- velden: straal per richting

THETA, PHI = np.arange(1, 180, 2.0), np.arange(0, 360, 4.0)


def richting(theta, phi):
    t, f = np.radians(theta), np.radians(phi)
    return np.stack([np.cos(t), -np.sin(t) * np.sin(f), np.sin(t) * np.cos(f)], -1)


RICHT = richting(*np.meshgrid(THETA, PHI, indexing="ij"))


def hoeken(q):
    r = np.linalg.norm(q, axis=-1)
    return r, np.degrees(np.arccos(np.clip(q[..., 0] / np.maximum(r, 1e-9), -1, 1))), np.degrees(np.arctan2(-q[..., 1], q[..., 2])) % 360


def lees(F, theta, phi):
    from scipy.ndimage import map_coordinates

    return map_coordinates(np.concatenate([F, F[:, :1]], 1), [np.clip((theta - 1) / 2, 0, len(THETA) - 1), (phi % 360) / 4], order=1, mode="nearest")


def strijk(F, st=1.5, sf=1.5):
    from scipy.ndimage import gaussian_filter

    F = gaussian_filter(F, (st, sf), mode=("nearest", "wrap"))
    w = np.clip((9 - THETA) / 8, 0, 1)[:, None]  # rond de as liggen alle phi's op elkaar
    return F * (1 - w) + F[:4].mean() * w


def laagst(F, t=3, f=3):
    from scipy.ndimage import minimum_filter

    return minimum_filter(F, (t, f), mode=("nearest", "wrap"))


def tabel(t, phi):
    return np.interp(np.asarray(phi) % 360, *np.array(t, float))


def glad(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- delen

def herbereken(M):
    """Nieuwe normalen voor het Tripo-deel, na een vervorming."""
    from lichaam_tripo import normalen

    m = M.grp == 0
    if m.any():
        n = normalen(M.co, M.tri[m])
        los = np.linalg.norm(n, axis=1) < 0.5
        n[los] = M.nrm[los]
        M.nrm = n
    return M


class Strook:
    """De buitenkant van klem 1 van de generator, met zijn bouten, afgerold tot een strook: s langs de omtrek (0..1), u over de
    breedte (mm, 0 is het midden), h boven het vlak (mm). Daarmee worden nieuwe banden in dezelfde vormtaal gelegd."""

    def __init__(self, bron):
        q = bron.co[bron.tri]
        M = bron.kies((q[:, :, 0].min(1) > 200.5) & (q[:, :, 0].max(1) < 234.5) & (np.abs(q[:, :, 2]).max(1) < 60) & (np.abs(q[:, :, 1]).max(1) < 60))
        d = M.co[:, 1:] - [2.7, 12.0]
        a, r = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360, np.linalg.norm(d, axis=1)
        H = np.arange(0, 360, 6.0)
        ref = np.array([np.percentile(r[np.abs((a - h + 180) % 360 - 180) < 5], 82) for h in H])
        from scipy.ndimage import gaussian_filter1d, median_filter

        ref = gaussian_filter1d(median_filter(ref, 5, mode="wrap"), 1.2, mode="wrap")
        at = lambda x: np.interp(x % 360, np.append(H, 360), np.append(ref, ref[0]))
        h = r - at(a)
        M = Mesh(np.stack([a, M.co[:, 0] - 217.5, h], 1), M.tri, M.uv, M.nrm, M.grp)
        M = M.kies(M.co[M.tri][:, :, 2].min(1) > -6.5)
        t = M.co[M.tri]
        M = houd(M.kies(np.ptp(t[:, :, 0], axis=1) < 180), klein=400)  # de naad op 0 graden (een zijkant) valt weg
        fijn = np.radians(np.arange(0, 361, 1.0))
        x, y = at(np.degrees(fijn)) * np.cos(fijn), at(np.degrees(fijn)) * np.sin(fijn)
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        self.omtrek = s[-1]
        M.co[:, 0] = np.interp(M.co[:, 0], np.arange(0, 361, 1.0), s / s[-1])
        self.M = M

    def leg(self, s0, s1, plek, spits=0.07):
        """plek(t, u, h) -> (punten, buitennormalen); t loopt 0..1 over het gekozen stuk. De uiteinden lopen spits toe."""
        c = self.M.co[self.M.tri][:, :, 0]
        M = self.M.kies((c.min(1) > s0) & (c.max(1) < s1))
        t = (M.co[:, 0] - s0) / (s1 - s0)
        k = np.sqrt(np.clip(np.minimum(t, 1 - t) / spits, 0.0, 1.0)) if spits else 1.0
        P, N = plek(t, M.co[:, 1] * k, M.co[:, 2] * k - 5.0 * (1 - k))
        tri = M.tri
        f = P[tri]
        n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
        plat = np.abs(M.co[tri][:, :, 2]).max(1) < 1.0
        if (n[plat] * N[tri[plat, 0]]).sum() < 0:
            tri = tri[:, ::-1]
            uv = M.uv[:, ::-1]
        else:
            uv = M.uv
        opp = np.linalg.norm(n, axis=1)
        return herbereken(Mesh(P, tri, uv, N.copy(), np.zeros(len(tri), np.int64)).kies(opp > 1e-7))


def rooster(P, sluit=True, om=False):
    """Vlakjes over een rooster punten (rijen x kolommen x 3); kolommen sluiten rond."""
    m, n = P.shape[:2]
    i = np.arange(n if sluit else n - 1)
    j = (i + 1) % n
    tri = np.concatenate([np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1)]) + k * n for k in range(m - 1)])
    return Mesh(P.reshape(-1, 3), tri[:, ::-1] if om else tri, grp=np.full(len(tri), Mesh.nieuw_nummer()))


def sector(r0, r1, a0, a1, z0, z1, tand=0, schuin=0.8):
    """Plaat in de vorm van een ringstuk rond de scharnieras. Hoek a in graden: 0 = achterkant (+Y), plus = naar de bovenarm (-X)."""
    n = max(int(abs(a1 - a0) / 3), 6)
    h = np.radians(np.linspace(a0, a1, n * (4 if tand else 1)))
    R = np.full(len(h), float(r1))
    if tand:
        R -= np.where((np.arange(len(h)) // 3) % 2 == 0, 0.0, tand)
    om = np.stack([-np.sin(h) * R, np.cos(h) * R], 1)
    h2 = np.radians(np.linspace(a1, a0, n))
    binnen = np.stack([-np.sin(h2) * r0, np.cos(h2) * r0], 1) if r0 > 0 else np.zeros((1, 2))
    return plaat(np.concatenate([om, binnen]), z0, z1, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0, 0, 0), schuin)


def lijf_velden(rig, S):
    """Per stand de straal tot het lichaam, in het stelsel van het sleutelbeen, en de vaste gegevens van die stand."""
    romp = rig.lijf(0, lambda c: (c[:, :, 0].max(1) < 0.05) & (c[:, :, 2].min(1) > 1.12))
    hoofd = rig.lijf(1)
    uit = {}
    for naam in KEUR[:14] + list(EXTRA):
        D = rig.D(naam)
        K, U = D[rig.i["clavicle_r"]], D[rig.i["upperarm_r"]]
        o = punt4(U, S)
        lagen = [(buig(co, b, g, D), tri) for co, tri, b, g in (romp, hoofd)]
        d = RICHT.reshape(-1, 3) @ K[:3, :3].T
        B = np.minimum.reduce([stralen(c, t, o, d) for c, t in lagen]).reshape(RICHT.shape[:2]) * 1000
        uit[naam] = {"D": D, "K": K, "U": U, "o": o, "lagen": lagen, "B": B}
    return romp, uit


def stap_bouw(p):
    import armkit
    from lichaam_tripo import las, normalen
    from scipy.spatial import cKDTree

    z = np.load(os.path.join(p.v1, "werk", "arm_ruw.npz"))
    R0, s0 = RT.armruimte()
    num, eerste = las(z["co"])
    co = (z["co"][eerste].astype(float) - s0) @ R0.T * 1000.0
    tri = num[z["tri"]]
    bron = Mesh(co, tri, z["uv"].astype(float), normalen(co, tri), np.zeros(len(tri), np.int64)).kies(np.ones(len(tri), bool))
    X, Y, Z = np.eye(3)
    G = {b: np.array(armkit.G(b)) for b in armkit.BOTTEN}
    F = {b: np.array(armkit.F(b)) @ np.linalg.inv(G[b]) for b in armkit.BOTTEN}
    F["lowerarm_twist_01_r"] = F["lowerarm_r"]
    delen, extra = {}, {}

    def erbij(naam, bot, M, R=np.eye(3), t=(0, 0, 0)):
        """Van armruimte (mm) via (R, t) naar bouwruimte, en dan op het bot in de rustpose (m)."""
        M = M.zet(np.asarray(R, float) * MM, np.asarray(t, float) * MM).zet(F[bot][:3, :3], F[bot][:3, 3])
        delen[naam] = {"bot": bot, "M": M}

    # ------------ elleboog: waar het scharnier ligt
    S = R0 @ (np.array(RT.SCHOUDER) - s0) * 1000
    E, W = np.array(ELLEBOOG), np.array(RT.POLS)
    lengte = armkit.oorsprong("lowerarm_r").x * 1000
    E[0] = S[0] + math.sqrt(lengte**2 - (E[1] - S[1]) ** 2 - (E[2] - S[2]) ** 2)
    Rb, tb = stand(S, E)
    L2 = (armkit.oorsprong("hand_r").x - armkit.oorsprong("lowerarm_r").x) * 1000
    E2 = np.array([0.0, E[1], E[2]])
    E2[0] = W[0] - math.sqrt(L2**2 - (E2[1] - W[1]) ** 2 - (E2[2] - W[2]) ** 2)
    Ro, to = stand(E2, W)
    to = to + [lengte, 0, 0]
    a1, a2 = E[0] - KLEM1 - KLEM_OP, KLEM2 - KLEM_OP - E2[0]
    print(f"klemmen tot het scharnier: {a1:.1f} en {a2:.1f} mm, samen {a1 + a2:.1f}")

    # ------------ schouder, in q: rustpose, assen van de wereld, mm vanaf S
    Sw = kop("upperarm_r")
    Rq = F["upperarm_r"][:3, :3] @ Rb
    tq = F["upperarm_r"][:3, :3] @ tb
    naar_arm = eenheid(Rq @ X)
    boven = rek(bron.kies(bron.co[bron.tri][:, :, 0].min(1) < KLEM1 + 30), 95.0, 190.0, KLEM_OP)
    boven = houd(knip(boven, X, KLEM1 + KLEM_OP + 3.0), klein=400)
    q = boven.zet(Rq, tq)
    # de kabel onder de kooi en de rafels aan de rompkant eraf
    kn = eenheid((0.35, 0.0, -0.94))
    q = knip(q, kn, 80.0, relief=lambda v: 3.0 * np.maximum((v + 80.0 * kn) @ naar_arm - 62.0, 0.0))

    def kegel(v):
        phi = np.degrees(np.arctan2(-v[:, 1], v[:, 2])) % 360
        return np.hypot(v[:, 1], v[:, 2]) / np.tan(np.radians(tabel(KOOI_RAND, phi)))

    q = knip(q, X, 0.0, relief=kegel)
    q = houd(q, lambda v: np.ptp(v @ naar_arm) > 12 and (v @ naar_arm).max() > -40, 300)
    arm = (q.co - tq) @ Rq  # terug naar armruimte, voor het lampglas
    glas = {}
    for naam, (c, u, v, (ra, rb)) in RT.LAMPEN.items():
        t, u, v = arm[q.tri], np.array(u), np.array(v)
        d, n = t.mean(1) - c, np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        weg = np.cross(u, v)
        weg = weg if weg[2] < 0 else -weg
        glas[naam] = (q.grp == 0) & ((d @ u / ra) ** 2 + (d @ v / rb) ** 2 < 1) & (np.abs(d @ weg - 14) < 14) & (n @ weg > 0)
    # de top zakt, het oog wordt kleiner en schuift van de hals weg
    c = q.co
    z0 = c[:, 2].copy()
    oog = glad((z0 - 60.0) / 7.0) * (np.abs(c[:, 1] + 12) < 24) * (c[:, 0] < 72) * (c[:, 0] > -20)
    c[:, 2] -= LAAG * glad((z0 - 26.0) / 38.0)
    voet = np.array(OOG_VOET)
    ring = (np.column_stack([c[:, :2], z0]) - voet) * OOG_SCHAAL + voet + OOG_SCHUIF - [0, 0, LAAG]
    q.co = c * (1 - oog[:, None]) + ring * oog[:, None]

    rig = Rig(p)
    romp, V = lijf_velden(rig, Sw)
    Bmin = np.minimum.reduce([v["B"] for v in V.values()])

    # kraag: een schaal rond S, net binnen alles wat het lichaam in elke stand bereikt
    phi_v = np.broadcast_to(PHI, Bmin.shape)
    kom_buiten = np.minimum(strijk(np.minimum(laagst(Bmin, 3, 3) - 1.5, KOM_R), 1.2, 1.5), laagst(Bmin, 1, 1) - 1.0)
    st = Strook(bron)

    def kraag(t, u, h):
        phi = KOM_OPEN + t * (360 - 2 * KOM_OPEN)
        b = tabel(KOM_BREED, phi)
        theta = tabel(KOM_BINNEN, phi) + b / 2 + u / 32.0 * b
        r = lees(kom_buiten, theta, phi) - 6.5 - h * 0.8
        d = richting(theta, phi)
        return d * r[:, None], -d

    kom = st.leg(0.004, 0.996, kraag, 0.05)
    # achterkant van de kraag: dicht, in nieuw metaal
    fp = np.linspace(KOM_OPEN + 3, 360 - KOM_OPEN - 3, 91)
    tp = np.array([0.06, 0.06, 0.3, 0.6, 0.94, 0.94])
    dr = np.array([5.0, 0.6, 0.0, 0.0, 0.6, 5.0])
    kn_ = np.sqrt(np.clip(np.minimum(fp - fp[0], fp[-1] - fp) / 14, 0.05, 1))
    P = []
    for t, d_ in zip(tp, dr):
        b = tabel(KOM_BREED, fp)
        th = tabel(KOM_BINNEN, fp) + b * (0.5 + (t - 0.5) * kn_)
        P.append(richting(th, fp) * (lees(kom_buiten, th, fp) - 0.3 - d_)[:, None])
    kom = samen(kom, rooster(np.array(P), sluit=False))

    # manchet: één dichte lap over het gat, met zijn rand op huid en hemd, en in het midden een kom
    Brust = V["rust"]["B"]
    raak = Brust < 135
    top = np.where(raak, THETA[:, None], 0).max(0)
    from scipy.ndimage import gaussian_filter1d, median_filter

    top = gaussian_filter1d(median_filter(np.clip(top, 34, 74), 7, mode="wrap"), 1.2, mode="wrap") - 1.0
    env = np.where(raak, Brust, 999.0)
    env = laagst(env, 3, 3)
    env = np.where(env > 900, 125.0, env) - 2.0
    diep = MANCHET_DIEP + 0 * env
    manchet = np.minimum(strijk(np.minimum(env, diep), 1.0, 1.0), laagst(np.where(raak, Brust, 999.0), 1, 1) - 1.4)
    kap = strijk(np.where((THETA[:, None] > 36), np.maximum(kom_buiten + 1.0, 0), 0), 0.6, 0.6)
    nf = 144
    fp = np.arange(nf) * 360.0 / nf
    tt = np.concatenate([np.linspace(0.02, 0.62, 16), np.linspace(0.65, 1.0, 16)])
    topf = np.interp(fp, np.append(PHI, 360), np.append(top, top[0]))
    TH = tt[:, None] * topf[None]
    FP = np.broadcast_to(fp, TH.shape)
    r = lees(manchet, TH, FP)
    golf = 1.3 * np.cos(tt[:, None] * 2 * math.pi * 7) * glad((tt[:, None] - 0.25) / 0.2) * glad((0.88 - tt[:, None]) / 0.1)
    r = r - 1.3 * (golf != 0) + golf  # plooien, alleen naar S toe
    D_ = richting(TH, FP)
    buiten, binnen = D_ * (r - MANCHET_DIK)[..., None], D_ * r[..., None]
    lap = samen(rooster(buiten), rooster(binnen, om=True), rooster(np.stack([buiten[-1], binnen[-1]])))
    # het midden dicht
    mid = Mesh(np.concatenate([buiten[0], buiten[0].mean(0, keepdims=True)]), np.stack([(np.arange(nf) + 1) % nf, np.arange(nf), np.full(nf, nf)], 1),
               grp=np.full(nf, lap.grp[0]))
    # randbies en klinknagels
    bies = []
    for h in np.linspace(0, 2 * math.pi, 9)[:-1]:
        t2 = topf - 1.6 - 1.5 * math.cos(h)
        bies.append(richting(t2, fp) * (lees(manchet, t2, fp) - 2.4 + 1.5 * math.sin(h))[:, None])
    bies.append(bies[0])
    nagels = []
    for k in range(4, nf, 9):
        t2 = topf[k] - 5.5
        d = richting(t2, fp[k])
        nagels.append(moer(d * (float(lees(manchet, np.array([t2]), fp[k : k + 1])[0]) - 1.2), -d, 2.6, 1.0))
    leer = samen(lap, mid)
    metaal = samen(rooster(np.array(bies)), *nagels)
    wissel = len(leer.tri)
    stomp = samen(leer, metaal)
    f = stomp.co[stomp.tri[: 2 * nf]]
    if (np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]) * -f.mean(1)).sum() < 0:  # zichtkant wijst naar S
        stomp.tri = stomp.tri[:, ::-1]
    # gewichten: rand en omgeving van het lichaam, naar het midden toe het sleutelbeen
    rco, _, rb, rg = romp
    boom = cKDTree(rco * 1000)
    wereld = stomp.co + Sw * 1000
    af, ix = boom.query(wereld, 60)
    w = 1 / (af + 4.0) ** 2
    w /= w.sum(1, keepdims=True)
    Wm = np.zeros((len(wereld), len(rig.namen)))
    for k in range(ix.shape[1]):
        for s_ in range(rb.shape[1]):
            np.add.at(Wm, (np.arange(len(wereld)), rb[ix[:, k], s_]), w[:, k] * rg[ix[:, k], s_])
    _, th, ph = hoeken(stomp.co)
    rel = th / np.interp(ph, np.append(fp, 360), np.append(topf, topf[0]))
    m = glad((0.93 - rel) / 0.75)
    Wm = Wm * (1 - m[:, None])
    Wm[:, rig.i["clavicle_r"]] += m
    orde = np.argsort(-Wm, axis=1, kind="stable")[:, :6]
    g6 = np.take_along_axis(Wm, orde, 1)
    g6[g6 < 0.004] = 0
    g6 /= g6.sum(1, keepdims=True)
    stomp_m = Mesh(stomp.co * MM + Sw, stomp.tri, grp=stomp.grp)
    delen["schouderstomp"] = {"bot": "", "M": stomp_m, "gewicht": (orde, g6), "leer_tot": wissel}

    # ------------ kooi vrijmaken: hoe ver mag de arm reiken, per richting in zijn eigen stelsel
    kom_binnen = kom_buiten - 6.5 - 3.2
    grens = np.full(Bmin.shape, 999.0)
    for v in V.values():
        d = RICHT.reshape(-1, 3) @ v["U"][:3, :3].T
        s2 = buig(stomp_m.co, orde, g6, v["D"])
        g_ = np.minimum.reduce([stralen(c_, t_, v["o"], d) for c_, t_ in v["lagen"] + [(s2, stomp_m.tri)]]).reshape(Bmin.shape) * 1000
        _, th, ph = hoeken((d @ v["K"][:3, :3]).reshape(RICHT.shape))
        in_kom = (np.abs((ph + 180) % 360 - 180) > KOM_OPEN - 3) & (th > tabel(KOM_BINNEN, ph) - 1.5) & (th < tabel(KOM_BINNEN, ph) + tabel(KOM_BREED, ph) + 1.5)
        grens = np.minimum(grens, np.minimum(g_, np.where(in_kom, lees(kom_binnen, th.ravel(), ph.ravel()).reshape(th.shape), 999.0)))
    A = np.minimum(np.minimum(grens - SPELING, 170.0), 170.0)
    A = np.minimum(strijk(laagst(A, 3, 3), 1.0, 1.0), laagst(A, 1, 1))

    def plet(co, w, marge=9.0):
        r, th, ph = hoeken(co)
        a = lees(A, th, ph) - marge
        uit = np.where(r > a, a + marge * (1 - np.exp(-np.maximum(r - a, 0) / marge)), r)
        k = np.where((co @ naar_arm < 78) & (r < 140), 1.0, 0.0) * (1 - w)
        return co * (1 + k * (uit / np.maximum(r, 1e-6) - 1))[:, None]

    r_voor = np.linalg.norm(q.co, axis=1)
    q.co = plet(q.co, oog)
    zak = r_voor - np.linalg.norm(q.co, axis=1)
    print("kooi geplet: grootste verplaatsing", zak.max().round(1), "mm; punten boven 3 mm:", round(float((zak > 3).mean()), 3))
    q = herbereken(q)
    np.savez(p.w("lampen.npz"), **glas)
    delen["bovenarm"] = {"bot": "upperarm_r", "M": Mesh(q.co * MM + Sw, q.tri, q.uv, q.nrm, q.grp)}

    # geribde bol in de kooi
    wand = stralen(q.co, q.tri, np.zeros(3), RICHT.reshape(-1, 3)).reshape(Bmin.shape)
    wand = np.where(wand >= 9.0, KOGEL, wand)
    r_, th, ph = hoeken(q.co)
    wand = stralen(q.co * MM, q.tri, np.zeros(3), RICHT.reshape(-1, 3)).reshape(Bmin.shape) * 1000
    bol = np.minimum(np.where(wand > 200, KOGEL, wand + 1.5), np.minimum(KOGEL, A - 1.0))
    bol = np.minimum(strijk(laagst(bol, 3, 3), 1.2, 1.2), np.minimum(A - 1.0, KOGEL))
    ts = np.linspace(0.5, 118, 118)
    fp = np.arange(96) * 3.75
    TH, FP = np.meshgrid(ts, fp, indexing="ij")
    r = lees(bol, TH, FP)
    groef = np.where((ts % 13 > 9.6) & (ts > 12) & (ts < 100), 2.6, 0.0)[:, None]
    P = richting(TH, FP) * (r - groef)[..., None]
    P = np.concatenate([P, np.zeros((1, 96, 3))])
    kogel_ = rooster(P, om=True)
    f = kogel_.co[kogel_.tri[:500]]
    if (np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]) * f.mean(1)).sum() < 0:
        kogel_.tri = kogel_.tri[:, ::-1]
    # elke ring van de bol een eigen vlakgroep, zodat de groeven scherp blijven
    rij = kogel_.tri.min(1) // 96
    trap = np.concatenate([[0], np.cumsum(np.abs(np.diff(groef[:, 0])) > 0), [99]])
    zelfde = trap[rij] == trap[np.minimum(rij + 1, len(trap) - 1)]
    kogel_.grp = Mesh.nieuw_nummer() * 1000 + trap[rij] * 2 + (~zelfde)
    bouten = []
    for k in range(6):
        d = richting(30.0, 60.0 * k)
        bouten.append(moer(d * (float(lees(bol, np.array([30.0]), np.array([60.0 * k]))[0]) - 0.6), d, 4.2, 2.2))
    bouten.append(moer(X * (float(bol[0].mean()) - 1.0), X, 12.0, 5.0))
    k_ = samen(kogel_, *bouten)
    delen["schouder_kogel"] = {"bot": "upperarm_r", "M": Mesh(k_.co * MM + Sw, k_.tri, grp=k_.grp)}
    delen["schouderkom"] = {"bot": "clavicle_r", "M": Mesh(kom.co * MM + Sw, kom.tri, kom.uv, kom.nrm, kom.grp)}

    # ------------ onderarm, met dezelfde sneden als in v1 rond het nieuwe scharnier
    klemrand = lambda v: np.interp(v[:, 1], *np.array(RT.KLEM_EIND).T)
    onder = bron.kies(bron.co[bron.tri][:, :, 0].max(1) > KLEM2 - 40)
    x = onder.co[:, 0]
    onder.co[:, 0] = x - KLEM_OP * np.clip((450.0 - x) / 100.0, 0, 1)
    onder = knip(knip(onder, X, 0.0, relief=klemrand), -X, -(KLEM2 - KLEM_OP - 3.0))
    onder = houd(onder, lambda v: v[:, 0].max() > 300, 400)
    nt = eenheid(W - E2)
    dt = nt @ (E2 + nt * (RT.TWIST_SNEDE - E2[0]) / nt[0])
    erbij("onderarm", "lowerarm_r", houd(knip(onder, nt, dt - 0.6), klein=300), Ro, to)
    klem = houd(knip(onder, -nt, -(dt + 0.6)), klein=300)
    v = klem.co[klem.co @ nt < dt + 0.7]
    mid_ = (v.min(0) + v.max(0)) / 2
    yt = eenheid(Y - (Y @ nt) * nt)
    vlak = lambda a, b, x0, x1: plaat(RT.ovaal(a, b, 72), x0, x1, (yt, np.cross(nt, yt), nt), mid_ + (dt - mid_ @ nt) * nt, 0.7)
    erbij("draaikrans_onderarm", "lowerarm_r", vlak(38.5, 27, -5.0, -0.4), Ro, to)
    erbij("polsdeel", "lowerarm_twist_01_r", samen(klem, vlak(38.5, 27, 0.4, 5.0)), Ro, to)

    # ------------ elleboog, rond het scharnier: X langs de bovenarm, Y naar achteren, Z over de breedte
    elleboog_delen(erbij, st, lengte, a1, a2)

    lijst = json.load(open(os.path.join(p.v1, "robotarm_tripo.json"), encoding="utf-8"))
    for n in WEG:
        lijst.pop("LV01_TA_" + n)
    uit = {}
    for naam, d in delen.items():
        M = d["M"]
        for k in ("co", "tri", "uv", "nrm", "grp"):
            uit[f"{naam}|{k}"] = getattr(M, k)
        uit[f"{naam}|bot"] = np.array(d["bot"])
        e = {"bone": d["bot"]}
        eerst = d["bot"]
        if "gewicht" in d:
            uit[f"{naam}|gb"], uit[f"{naam}|gg"], uit[f"{naam}|leer"] = *d["gewicht"], np.array(d["leer_tot"])
            som = np.zeros(len(rig.namen))
            np.add.at(som, d["gewicht"][0].ravel(), d["gewicht"][1].ravel())
            e = {"bones": ",".join(rig.namen[k] for k in np.argsort(-som, kind="stable") if som[k] > 0), "gewichten": "hoekpuntgroepen op het object"}
            eerst = "clavicle_r"
        plek = kop("hand_r") if eerst == "lowerarm_twist_01_r" else kop(eerst)
        lijst["LV01_TA_" + naam] = {**e, "scharnierpunt_m": [round(float(v), 5) for v in plek], "driehoeken": len(M.tri),
                                    "driehoeken_tripo": int((M.grp == 0).sum()), "open_randen": open_randen(M)}
        print(f"{naam:22s} {d['bot'] or e['bones']:22s} {len(M.tri):7d} open {lijst['LV01_TA_' + naam]['open_randen']}")
    np.savez(p.w("delen.npz"), **uit)
    np.savez(p.w("velden.npz"), A=A, Bmin=Bmin, Brust=Brust, kom=kom_buiten, manchet=manchet, bol=bol, top=top)
    json.dump(lijst, open(os.path.join(p.uit, "robotarm_tripo.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    oud = json.load(open(os.path.join(p.v1, "cijfers.json"), encoding="utf-8"))
    p.cijfers(delen={"aantal": len(lijst), "driehoeken": sum(v["driehoeken"] for v in lijst.values()), "per_deel": lijst},
              scharnieren=oud["scharnieren"], elleboog={"klem1_tot_klem2_tripo_mm": KLEM2 - KLEM1, "klem1_tot_klem2_v1_mm": oud["verlenging"]["klem1_tot_klem2_nu_mm"],
              "klem1_tot_klem2_nu_mm": round(float(a1 + a2), 1), "buizen_bovenarm_verlengd_mm": KLEM_OP, "buizen_onderarm_verlengd_mm": KLEM_OP},
              kooi={"grootste_verplaatsing_mm": round(float(zak.max()), 1), "deel_punten_boven_3_mm": round(float((zak > 3).mean()), 3),
                    "top_gezakt_mm": LAAG, "oog_schaal": OOG_SCHAAL, "oog_verschoven_mm": OOG_SCHUIF})


def elleboog_delen(erbij, st, lengte, a1, a2):
    """Boven: wangen, pen en een gebogen band. Onder: naaf, band en tandsegment. Alles is rond de as gedraaid, dus het schuift
    langs elkaar; alleen de hoeken (vanaf de as gezien) bepalen of het de klem aan de overkant raakt."""
    X, Y, Z = np.eye(3)
    t = lambda M: (M, np.eye(3), (lengte, 0, 0))

    def band(kant, r, breed, hoek0):
        """Een halve klem als kap over de elleboog: een strook van de generator, rond de as gebogen; de zijkanten slaan om."""
        half, omslag = breed / 2, 13.0
        vlak = 2 * (half - 6)
        tot = vlak + 2 * (6 * math.pi / 2 + omslag)

        def plek(s, u, h):
            w = (s - 0.5) * tot
            a = np.abs(w)
            z = np.where(a < half - 6, a, half - 6 + 6 * np.sin(np.clip((a - half + 6) / 6, 0, math.pi / 2)))
            diep = np.where(a < half - 6, 0.0, 6 * (1 - np.cos(np.clip((a - half + 6) / 6, 0, math.pi / 2))) + np.maximum(a - half + 6 - 3 * math.pi, 0))
            k = np.clip((a - half + 6) / 6, 0, math.pi / 2)
            R = r - diep + h * np.cos(k)
            zz = np.sign(w) * (z + h * np.sin(k))
            hoek = np.radians(hoek0 + kant * np.degrees(u / r))
            P = np.stack([-np.sin(hoek) * R, np.cos(hoek) * R, zz], 1)
            N = np.stack([-np.sin(hoek) * np.cos(k), np.cos(hoek) * np.cos(k), np.sign(w) * np.sin(k)], 1)
            return P, N

        return st.leg(*plekken[kant], plek, 0.05)

    plekken = {1: (0.05, 0.47), -1: (0.53, 0.95)}
    R1 = 73.0
    g = lambda a, r: math.degrees(math.asin(min(a / r, 1)))
    b1 = band(1, R1, 62, g(a1, R1) - 11.5)
    b2 = band(-1, R1, 62, -(g(a2, R1) - 11.5))
    plaat1 = [sector(56, 61, -g(a2 - 5, 61), g(a1, 58) + 4, -24, 24)]
    plaat2 = [sector(48, 53, -g(a2, 50) - 4, g(a1 - 5, 53), -24, 24)]
    # tandsegmenten, om en om naast elkaar
    seg1 = [sector(0, 44, -g(a2 - 5, 44), 62, z0, z0 + 7, 3.2) for z0 in (-11.5, 4.5)]
    seg2 = [sector(0, 44, -62, g(a1 - 5, 44), z0, z0 + 7, 3.2) for z0 in (-19.5, -3.5, 12.5)]
    # wangen: dikke gegoten platen van klem 1 naar de pen, met bouten
    wang = []
    for s in (-1, 1):
        om = np.concatenate([boog(16.5, -100, 75, 22), [(-a1 + 8, 33), (-a1 - 6, 36), (-a1 - 6, -6), (-a1 + 6, -8)]])
        lo, hi = sorted((s * 21.0, s * 29.0))
        wang += [plaat(om, lo, hi, (X, Y, Z), (0, 0, 0), 1.4), moer((-a1 + 7, 24, s * 29.0), Z * s, 4.6, 2.6), moer((-a1 + 6, 2, s * 29.0), Z * s, 4.6, 2.6)]
    erbij("elleboog_boven", "upperarm_r", *t(samen(b1, *plaat1, *seg1, *wang)))
    pen = samen(staaf((0, 0, -31), (0, 0, 31), 6.2), staaf((0, 0, 29.2), (0, 0, 32), 13.0), staaf((0, 0, -32), (0, 0, -29.2), 13.0),
                moer((0, 0, 32), Z, 9.0, 4.5), moer((0, 0, -32), -Z, 9.0, 4.5))
    erbij("elleboog_pen", "upperarm_r", *t(pen))
    arm = [staaf((4, 6, z0), (a2 + 4, 16, z0), 7.0) for z0 in (-13, 13)]
    erbij("elleboog_onder", "lowerarm_r", *t(samen(b2, *plaat2, *seg2, staaf((0, 0, -20), (0, 0, 20), 17.0, 48), *arm)))


def laad(p):
    """Alle delen van v2 in de rustpose (m): de nieuwe uit werk/delen.npz, de rest uit het blendbestand van v1."""
    f = p.w("oud.npz")
    if not os.path.isfile(f):
        bpy.ops.wm.open_mainfile(filepath=p.blend1)
        uit = {}
        for o in sorted(bpy.data.collections[RT.COLLECTIE].objects, key=lambda o: o.name):
            naam = o.name[8:]
            if naam in WEG:
                continue
            me = o.data
            co, vi = np.empty(3 * len(me.vertices)), np.empty(len(me.loops), np.int32)
            me.vertices.foreach_get("co", co)
            me.loops.foreach_get("vertex_index", vi)
            uit[naam + "|co"] = co.reshape(-1, 3) + np.array(o.location)
            uit[naam + "|tri"], uit[naam + "|bot"] = vi.reshape(-1, 3), np.array(o.get("bone") or o["bones"])
        np.savez(f, **uit)
    delen = {}
    for z in (np.load(f), np.load(p.w("delen.npz"))):
        for n in dict.fromkeys(k.split("|")[0] for k in z.files):
            h = lambda k: z[f"{n}|{k}"] if f"{n}|{k}" in z.files else None
            delen[n] = {"bot": str(h("bot")), "M": Mesh(h("co"), h("tri"), h("uv"), h("nrm"), h("grp"))}
            if h("gb") is not None:
                delen[n].update(gewicht=(h("gb"), h("gg")), leer=int(h("leer")))
    return delen


def in_stand(rig, delen, D):
    uit = {}
    for n, d in delen.items():
        if "gewicht" in d:
            co = buig(d["M"].co, *d["gewicht"], D)
        else:
            m = D[rig.i[d["bot"].split(",")[0]]]
            co = d["M"].co @ m[:3, :3].T + m[:3, 3]
        uit[n] = Mesh(co, d["M"].tri)
    return uit


# ---------------------------------------------------------------- blend

def gietmetaal(naam, licht, donker, metaal, ruw, schaal):
    """Verweerd metaal of leer, procedureel (voor Unreal nog te bakken): grove vlekken, fijne korrel en een licht reliëf."""
    m = bpy.data.materials.new(naam)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(k for k in n if k.type == "BSDF_PRINCIPLED")
    b.inputs["Metallic"].default_value = metaal
    tc = n.new("ShaderNodeTexCoord")
    val = []
    for s, det in ((schaal, 5.0), (schaal * 9, 3.0)):
        r = n.new("ShaderNodeTexNoise")
        r.inputs["Scale"].default_value, r.inputs["Detail"].default_value = s, det
        l.new(tc.outputs["Object"], r.inputs["Vector"])
        val.append(next(o for o in r.outputs if o.type == "VALUE"))
    mix = n.new("ShaderNodeMath")
    mix.operation, mix.inputs[1].default_value = "MULTIPLY_ADD", 0.45
    l.new(val[1], mix.inputs[0])
    half = n.new("ShaderNodeMath")
    half.operation, half.inputs[1].default_value = "MULTIPLY", 0.62
    l.new(val[0], half.inputs[0])
    l.new(half.outputs[0], mix.inputs[2])
    v = n.new("ShaderNodeValToRGB")
    v.color_ramp.elements[0].position, v.color_ramp.elements[1].position = 0.36, 0.72
    v.color_ramp.elements[0].color, v.color_ramp.elements[1].color = (*donker, 1), (*licht, 1)
    l.new(mix.outputs[0], v.inputs["Fac"])
    l.new(v.outputs["Color"], b.inputs["Base Color"])
    g = n.new("ShaderNodeMapRange")
    g.inputs["To Min"].default_value, g.inputs["To Max"].default_value = ruw + 0.12, ruw - 0.12
    l.new(mix.outputs[0], g.inputs["Value"])
    l.new(g.outputs["Result"], b.inputs["Roughness"])
    bu = n.new("ShaderNodeBump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = 0.35, 0.0008
    l.new(mix.outputs[0], bu.inputs["Height"])
    l.new(bu.outputs["Normal"], b.inputs["Normal"])
    return m


def stap_blend(p):
    lijst = json.load(open(os.path.join(p.uit, "robotarm_tripo.json"), encoding="utf-8"))
    namen = np.load(p.w("standen.npz"))["namen"].tolist()
    z = laad(p)
    bpy.ops.wm.open_mainfile(filepath=p.blend1)
    col = bpy.data.collections[RT.COLLECTIE]
    for n in WEG:
        o = bpy.data.objects["LV01_TA_" + n]
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    M_ = bpy.data.materials
    tripo, licht = M_["LV01_T_tripo"], M_["LV01_licht_arm"]
    metaal = gietmetaal("LV01_TA_gietmetaal", (0.27, 0.155, 0.095), (0.055, 0.036, 0.026), 0.85, 0.42, 55.0)
    leer = gietmetaal("LV01_TA_leer", (0.105, 0.052, 0.030), (0.030, 0.018, 0.013), 0.0, 0.62, 45.0)
    for naam, d in z.items():
        if d["M"].grp is None or "LV01_TA_" + naam in bpy.data.objects:
            continue
        e, M = lijst["LV01_TA_" + naam], d["M"]
        plek = np.array(e["scharnierpunt_m"])
        mats = [leer, metaal] if "gewicht" in d else [tripo, metaal] if (M.grp == 0).any() else [metaal]
        ob = maak_object("LV01_TA_" + naam, M, plek, mats)
        for k in ("bone", "bones"):
            if k in e:
                ob[k] = e[k]
        if naam == "bovenarm":
            ob.data.materials.append(licht)
            slot = np.zeros(len(M.tri), np.int32)
            ob.data.polygons.foreach_get("material_index", slot)
            lampen = {}
            for lamp, m in np.load(p.w("lampen.npz")).items():
                slot[m] = 2
                uv = M.uv[m].reshape(-1, 2)
                lampen[lamp] = {"object": ob.name, "slot": "LV01_licht_arm", "driehoeken": int(m.sum()), "uv_van": uv.min(0).round(4).tolist(),
                                "uv_tot": uv.max(0).round(4).tolist(), "midden_rust_m": M.co[M.tri[m]].mean((0, 1)).round(4).tolist()}
            ob.data.polygons.foreach_set("material_index", slot)
            p.cijfers(lampen=lampen)
        if "gewicht" in d:
            from scipy.spatial import cKDTree

            ob.data.polygons.foreach_set("material_index", (np.arange(len(M.tri)) >= d["leer"]).astype(np.int32))
            co = np.empty(3 * len(ob.data.vertices))
            ob.data.vertices.foreach_get("co", co)
            _, ix = cKDTree(M.co).query(co.reshape(-1, 3) + plek)
            gb, gg = d["gewicht"]
            for b in np.unique(gb[gg > 0]):
                w = np.where(gb == b, gg, 0).sum(1)[ix]
                vg = ob.vertex_groups.new(name=namen[b])
                for k in np.where(w > 0)[0]:
                    vg.add([int(k)], float(w[k]), "REPLACE")
        col.objects.link(ob)
    bpy.ops.outliner.orphans_purge(do_recursive=True) if False else None
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=p.blend, compress=True)
    print(len(col.objects), "objecten in", COLL := col.name, p.blend)


# ---------------------------------------------------------------- standen

def diepte(a, b, plek_a, plek_b):
    """Hoe diep steken de punten van a in b (mm)? Gemeten langs de normaal van het dichtste vlak, in de buurt van de kruising."""
    from mathutils.bvhtree import BVHTree

    lo, hi = np.minimum(plek_a.min((0, 1)), plek_b.min((0, 1))) - 0.004, np.maximum(plek_a.max((0, 1)), plek_b.max((0, 1))) + 0.004
    uit = 0.0
    for x, y in ((a, b), (b, a)):
        t = y.co[y.tri]
        t = t[((t.max(1) >= lo - 0.02) & (t.min(1) <= hi + 0.02)).all(1)]
        boom = BVHTree.FromPolygons(t.reshape(-1, 3).tolist(), np.arange(len(t) * 3).reshape(-1, 3).tolist(), all_triangles=True)
        q = x.co[((x.co > lo) & (x.co < hi)).all(1)]
        for v in q[:: max(1, len(q) // 6000)]:
            c, n, _, d = boom.find_nearest(v, 0.03)
            if c is not None and (v - np.array(c)) @ np.array(n) < 0:
                uit = max(uit, d) if d < 0.03 else uit
    return round(uit * 1000, 1)


def kruis(a, b):
    """(aantal driehoekparen, driehoeken van a, driehoeken van b) die elkaar snijden, of None."""
    from mathutils.bvhtree import BVHTree

    A, B = a.co[a.tri], b.co[b.tri]
    for _ in range(2):
        lo, hi = np.maximum(A.min((0, 1)), B.min((0, 1))) - 1e-4, np.minimum(A.max((0, 1)), B.max((0, 1))) + 1e-4
        if (lo > hi).any():
            return None
        A, B = A[((A.max(1) >= lo) & (A.min(1) <= hi)).all(1)], B[((B.max(1) >= lo) & (B.min(1) <= hi)).all(1)]
        if not len(A) or not len(B):
            return None
    boom = lambda T: BVHTree.FromPolygons((T.reshape(-1, 3) * 1000).tolist(), np.arange(len(T) * 3).reshape(-1, 3).tolist(), all_triangles=True)
    paar = np.array(boom(A).overlap(boom(B)))
    return (len(paar), A[np.unique(paar[:, 0])], B[np.unique(paar[:, 1])]) if len(paar) else None


def stap_standen(p, kies=None):
    rig = Rig(p)
    delen = {n: d for n, d in laad(p).items() if "," not in d["bot"]}
    lagen = {"lichaam": rig.lijf(0), "hoofd": rig.lijf(1)}
    uit = {}
    for naam in kies or KEUR:
        D = rig.D(naam)
        nu = in_stand(rig, delen, D)
        fout, pen, lijf = {}, {}, {}
        lijst = list(nu)
        for i, a in enumerate(lijst):
            for b in lijst[i + 1 :]:
                if delen[a]["bot"] == delen[b]["bot"]:
                    continue
                k = kruis(nu[a], nu[b])
                if k:
                    (pen if frozenset((a, b)) in SCHARNIER else fout)[f"{a} x {b}"] = {"paren": k[0], "diepte_mm": diepte(nu[a], nu[b], k[1], k[2]),
                                                                                     "plek": k[1].mean((0, 1)).round(3).tolist()}
        for laag, (co, tri, b, g) in lagen.items():
            L = Mesh(buig(co, b, g, D), tri)
            for a in lijst:
                k = kruis(nu[a], L)
                if k:
                    lijf[f"{a} x {laag}"] = {"paren": k[0], "diepte_mm": diepte(nu[a], L, k[1], k[2]), "plek": k[1].mean((0, 1)).round(3).tolist()}
        uit[naam] = {"niet_scharnierend": fout, "scharnierend": pen, "tegen_lichaam_en_hoofd": lijf}
        kort = lambda d: "; ".join(f"{k} {v['paren']} / {v['diepte_mm']} mm" for k, v in d.items()) or "schoon"
        schouder = {k: v for k, v in pen.items() if "elleboog" in k or "schouder" in k}
        print(f"[stand] {naam}: delen: {kort(fout)} | lijf: {kort(lijf)} | scharnier: {kort(schouder)}", flush=True)
    f = os.path.join(p.uit, "cijfers.json")
    oud = json.load(open(f, encoding="utf-8")).get("standen", {}) if os.path.isfile(f) and kies else {}
    p.cijfers(standen={**oud, **uit})


# ---------------------------------------------------------------- beelden

def stap_beelden(p, wat=("dichtbij", "standen", "elleboog")):
    from mathutils import Matrix, Vector
    from PIL import Image, ImageDraw

    rig, delen = Rig(p), laad(p)
    bpy.ops.wm.open_mainfile(filepath=p.blend)
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.device, sc.cycles.samples = "CYCLES", "CPU", int(os.environ.get("LV01_SAMPLES", 10))
    sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.seed = True, 4, 1
    sc.render.use_persistent_data = True
    sc.render.threads_mode, sc.render.threads = "FIXED", 3
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    sc.world, w.use_nodes = w, True
    bg = next(k for k in w.node_tree.nodes if k.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.72, 0.73, 0.75, 1), 0.8
    for e, hoek in ((3.0, (50, 0, -35)), (1.2, (65, 0, 50)), (1.6, (55, 0, 190))):
        o = bpy.data.objects.new("zon", bpy.data.lights.new("zon", "SUN"))
        o.data.energy, o.data.angle, o.rotation_euler = e, 0.15, [math.radians(a) for a in hoek]
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    sc.collection.objects.link(cam)
    sc.camera = cam
    grijs = bpy.data.materials.new("grijs")
    grijs.use_nodes = True
    b = next(k for k in grijs.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.42, 0.42, 0.42, 1), 0.55
    los = {o.name[8:]: o for o in bpy.data.collections[RT.COLLECTIE].objects}
    rust = {n: o.matrix_world.copy() for n, o in los.items()}

    # lichaam, hoofd en de versmolten arm uit de rig zelf; hier wordt ook nageteld dat de meetgegevens bij die rig horen
    with bpy.data.libraries.load(os.path.join(p.rig, "lichaam_rig_v1.blend")) as (_, naar):
        naar.objects = ["LV01_T_lichaam", "LV01_T_hoofd", "LV01_T_robotarm"]
    lijf = {}
    for k, o in enumerate(naar.objects):
        o.parent = None
        o.modifiers.clear()
        sc.collection.objects.link(o)
        co = np.empty(3 * len(o.data.vertices), np.float32)
        o.data.vertices.foreach_get("co", co)
        assert np.array_equal(co.reshape(-1, 3), rig.pt[f"co{k}"]), o.name
        lijf[k] = (o, co.reshape(-1, 3).astype(float), rig.gw[o.name + "_bot"], rig.gw[o.name + "_gewicht"])
    for o in list(bpy.data.objects):
        if o.type == "ARMATURE":
            bpy.data.objects.remove(o)
    stomp = los["schouderstomp"]
    sco = np.empty(3 * len(stomp.data.vertices), np.float32)
    stomp.data.vertices.foreach_get("co", sco)
    sco = sco.reshape(-1, 3).astype(float) + np.array(stomp.location)
    from scipy.spatial import cKDTree

    _, six = cKDTree(delen["schouderstomp"]["M"].co).query(sco)
    sgb, sgg = (a[six] for a in delen["schouderstomp"]["gewicht"])
    res = int(os.environ.get("LV01_RES", 480))
    nu = {"stand": None}

    def zet(naam):
        if nu["stand"] == naam:
            return rig.D(naam)
        D = rig.D(naam)
        for n, o in los.items():
            if n == "schouderstomp":
                o.data.vertices.foreach_set("co", (buig(sco, sgb, sgg, D) - np.array(stomp.location)).astype(np.float32).ravel())
                o.data.update()
            else:
                o.matrix_world = Matrix(D[rig.i[delen[n]["bot"].split(",")[0]]].tolist()) @ rust[n]
        for o, co, b_, g_ in list(lijf.values())[:2]:
            o.data.vertices.foreach_set("co", buig(co, b_, g_, D).astype(np.float32).ravel())
            o.data.update()
        nu["stand"] = naam
        return D

    def neem(c, half, kijk, tekst="", klei=False, wie="nieuw", romp=True, hoofd=False):
        for o in los.values():
            o.hide_render = wie != "nieuw"
        lijf[0][0].hide_render, lijf[1][0].hide_render, lijf[2][0].hide_render = not romp, not hoofd, wie != "oud"
        k = Vector(kijk).normalized()
        op = Vector((0, 0, 1)) if abs(k.z) < 0.95 else Vector((0, 1, 0))
        r = k.cross(op).normalized()
        M = Matrix((r, r.cross(k), -k)).transposed().to_4x4()
        M.translation = Vector(c) - k * 3
        cam.matrix_world, cam.data.ortho_scale = M, 2 * half
        sc.render.resolution_x = sc.render.resolution_y = res
        bpy.context.view_layer.material_override = grijs if klei else None
        sc.render.filepath = p.w("_beeld.png")
        bpy.ops.render.render(write_still=True)
        im = Image.open(sc.render.filepath).convert("RGB")
        ImageDraw.Draw(im).text((8, 6), tekst, fill=(20, 20, 20))
        return np.asarray(im)

    def blad(rijen, naam):
        Image.fromarray(np.concatenate([np.concatenate(q, 1) for q in rijen], 0)).save(os.path.join(p.beelden, naam + ".jpg"), quality=90)
        print("beeld:", naam, flush=True)

    def ref(naam, vak, tekst):
        im = Image.open(os.path.join(os.path.dirname(os.path.dirname(p.rig)), "kleren", "ref", naam)).convert("RGB").crop(vak).resize((res, res), 3)
        ImageDraw.Draw(im).text((8, 6), "referentie, " + tekst, fill=(20, 20, 20))
        return np.asarray(im)

    KIJK = {"voor": (0, 1, 0), "rechtsvoor": (0.7, 0.7, 0), "opzij": (1, 0, 0), "achter": (0, -1, 0)}
    if "dichtbij" in wat:
        zet("rust")
        c = kop("upperarm_r") + [0.0, 0, 0]
        r0 = [ref("zonder-schort/Front.png", (300, 180, 540, 420), "voor"), ref("met-schort/Right-Front.png", (265, 190, 505, 430), "rechtsvoor"),
              ref("zonder-schort/Right.png", (330, 190, 570, 430), "opzij"), ref("zonder-schort/Back.png", (580, 190, 820, 430), "achter")]
        blad([r0, [neem(c, 0.135, k, "versmolten, " + n, wie="oud") for n, k in KIJK.items()], [neem(c, 0.135, k, "v2, " + n) for n, k in KIJK.items()],
              [neem(c, 0.135, k, "v2, effen grijs", klei=True) for k in KIJK.values()]], "schouder_naast_referentie")
    if "elleboog" in wat:
        zet("rust")
        c = kop("lowerarm_r")
        r0 = [ref("zonder-schort/Front.png", (190, 390, 350, 550), "voor"), ref("met-schort/Right-Front.png", (220, 420, 380, 580), "rechtsvoor"),
              ref("zonder-schort/Right.png", (290, 400, 450, 560), "opzij"), ref("zonder-schort/Back.png", (680, 390, 840, 550), "achter")]
        blad([r0, [neem(c, 0.095, k, "versmolten, " + n, wie="oud", romp=False) for n, k in KIJK.items()],
              [neem(c, 0.095, k, "v2, " + n, romp=False) for n, k in KIJK.items()],
              [neem(c, 0.095, k, "v2, effen grijs", klei=True, romp=False) for k in KIJK.values()]], "elleboog_naast_referentie")
        rij = [[], [], []]
        for n in ("elleboog_0", "elleboog_45", "elleboog_90", "elleboog_130"):
            zet(n)
            for r_, (k, kl) in zip(rij, (((1, 0, 0), False), ((1, 0, 0), True), ((0.5, -0.86, 0), False))):
                r_.append(neem(c, 0.12, k, n, klei=kl, romp=False))
        blad(rij, "stand_elleboog")

    def reeks(namen, bestand, half=0.17):
        rij = [[] for _ in range(4)]
        for n in namen:
            D = zet(n)
            c = punt4(D[rig.i["upperarm_r"]], kop("upperarm_r"))
            T = D[rig.i["spine_05"]][:3, :3]  # kijkhoeken draaien met de borst mee
            for r_, (k, kl) in zip(rij, (((0, 1, 0), False), ((0.8, 0.6, 0), False), ((0.75, 0.3, 0.6), False), ((0.6, -0.8, 0), False))):
                r_.append(neem(c, half, T @ np.array(k, float), n, klei=kl, hoofd=True))
        blad(rij, bestand)

    if "standen" in wat:
        reeks(("arm_langs_lichaam", "arm_zijwaarts", "arm_vooruit_45", "arm_vooruit"), "stand_schouder_1")
        reeks(("arm_omhoog", "arm_omhoog_sleutelbeen_30", "ST_armen_omhoog", "ST_uitval"), "stand_schouder_2")
    if "rest" in wat or "standen" in wat:
        reeks(("ST_ontspannen", "ST_stoot_links", "ST_hurkzit", "ST_hoge_trap", "ST_voorover_draai"), "stand_schouder_3")
    if "proef" in wat:  # snelle controle tijdens het bouwen
        zet("rust")
        c = kop("upperarm_r")
        blad([[neem(c, 0.135, k, "v2", klei=kl) for k in list(KIJK.values()) + [(0.3, 0.3, -0.9)]] for kl in (False, True)], "proef")


STAPPEN = {"haal": stap_haal, "bouw": stap_bouw, "blend": stap_blend, "standen": stap_standen, "beelden": stap_beelden}


def main(argv):
    p = Paden(*(os.path.abspath(a) for a in argv[:3]))
    for stap in argv[3:] or list(STAPPEN):
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))


if __name__ == "__main__":
    main(sys.argv[1:])
