"""Maakt het haar, de baard en de wenkbrauwen van LV 01: strengen voor de cutscenes en haarkaarten voor het spel.

Gebruik: python haar.py <personage_v3.blend> <uitvoermap> [--werk <map>] [stap ...]          zonder stap: alles
De tussenbestanden staan in <uitvoermap>/werk; is de uitvoermap een netwerkmap, zet ze dan met --werk op een gewone schijf.

  haal      hoofd, lichaam, kleren, skelet en standen uit de blend lezen
  groei     strengen laten groeien (strengen.npz): wortels op de huid, geleidestrengen, plukjes, losse haren
  kaarten   kaarten en atlas uit dezelfde strengen (kaarten.npz, haar_kleur.png, haar_data.png)
  bouw      personage_haar_v1.blend: curven, kaarten, plukbotten, materialen, het oude haar in de collectie `oud`
  abc       haar_strengen.abc in centimeters en met de assen van Unreal
  meten     cijfers.json, alles teruggelezen uit de blend
  beelden   panelen in <uitvoermap>/beelden; een deel kan met beelden:haar,baard,kaarten,plukken,oud,heel
  bewaar    de blend in de uitvoermap zetten en teruglezen

Maten in meters, Z omhoog, hij kijkt langs -Y, zijn linkerkant is +X. Alles is zonder toeval (vast zaad).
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

REFS = "/mnt/project-files/personage-lv01/"
ZAAD = 20261225
AS = np.array([0.0, -0.015])  # as van het hoofd in x, y
E = L.eenheid
OMLAAG, ACHTER = np.array([0, 0, -1.0]), np.array([0, 1.0, 0])

N_HAAR, N_LOS, N_BAARD, N_BROUW = 8000, 900, 6800, 330  # strengen; N_LOS = losse haren bovenop N_HAAR, N_BROUW per kant
PUNTEN = {"haar": 28, "baard": 9, "wenkbrauwen": 8}
NAMEN = {"haar": "LV01_haar", "baard": "LV01_baard", "wenkbrauwen": "LV01_wenkbrauwen"}


class Paden:
    def __init__(self, bron, uit, werk=None):
        self.bron, self.uit = os.path.abspath(bron), os.path.abspath(uit)
        self.werk, self.beelden = os.path.abspath(werk or os.path.join(self.uit, "werk")), os.path.join(self.uit, "beelden")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)
        self.blend = os.path.join(self.uit, "personage_haar_v1.blend")

    def w(self, naam):
        return os.path.join(self.werk, naam)

    def lees(self, naam):
        return dict(np.load(self.w(naam + ".npz")))

    def cijfers(self, **deel):
        f = os.path.join(self.uit, "cijfers.json")
        c = json.load(open(f)) if os.path.exists(f) else {}
        c.update(deel)
        json.dump(c, open(f, "w"), indent=1, ensure_ascii=False)


glad = R.glad  # vloeiende stap van 0 naar 1


def stap_haal(p):
    """Punten in rust, driehoeken en gewichten van alles waar haar tegenaan kan komen, en de matrices van alle standen."""
    import bpy
    from samen_arm import gewichten_van
    from samen_hoofd import HOOFDSTANDEN

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    sk = bpy.data.objects["Armature"]
    namen = [b.name for b in sk.data.bones]
    ouder = np.array([namen.index(b.parent.name) if b.parent else -1 for b in sk.data.bones])
    kop = np.array([b.head_local[:] for b in sk.data.bones], float)
    uit = {}
    for o in bpy.data.objects:
        if o.type != "MESH" or not (o.name in ("MH_huid", "LV01_T_lichaam") or o.name.startswith("LV01_arm_")):
            continue
        me = o.data
        me.calc_loop_triangles()
        M = np.array(o.matrix_world)
        co = L._haal(me.vertices, "co", 3, np.float32).astype(float) @ M[:3, :3].T + M[:3, 3]
        t = L._haal(me.loop_triangles, "vertices", 3, np.int32)
        if co[:, 2].max() < 1.35:
            continue
        hou = co[t][:, :, 2].max(1) > 1.33
        u, t = np.unique(t[hou], return_inverse=True)
        bot, g = gewichten_van(o, namen)
        uit[o.name] = (co[u], t.reshape(-1, 3), bot[u], g[u])
        if o.name == "MH_huid":
            uv = L._haal(me.uv_layers["UVMap"].data, "uv", 2, np.float32)
            lus = L._haal(me.loop_triangles, "loops", 3, np.int32)[hou]
            np.savez(p.w("huid.npz"), v=uit[o.name][0], f=uit[o.name][1], uv=uv[lus], bot=bot[u], gew=g[u])
    lijf = uit.pop("LV01_T_lichaam")
    np.savez(p.w("lijf.npz"), v=lijf[0], f=lijf[1], bot=lijf[2], gew=lijf[3])
    uit.pop("MH_huid")
    n, v, f, b, g = 0, [], [], [], []
    for naam in sorted(uit):
        q = uit[naam]
        f.append(q[1] + n)
        v.append(q[0])
        n += len(q[0])
        k = q[2][np.arange(len(q[0])), q[3].argmax(1)]  # de arm hangt star aan een bot
        b.append(k[:, None])
        g.append(np.ones((len(k), 1)))
    np.savez(p.w("arm.npz"), v=np.concatenate(v), f=np.concatenate(f), bot=np.concatenate(b), gew=np.concatenate(g))
    # standen: rust, de zes hoofdstanden en de acties ST_* zoals ze in de blend staan
    M0 = np.array([np.array(b.matrix_local) for b in sk.data.bones])
    snaam, D = ["rust"], [np.tile(np.eye(4), (len(namen), 1, 1))]
    for k, v in HOOFDSTANDEN.items():
        snaam.append("hoofd_" + k)
        D.append(R.matrices(R.maak_stand({"hoofd": v}, namen, ouder, kop)))
    for act in sorted(a.name for a in bpy.data.actions if a.name.startswith("ST_")):
        sk.animation_data.action = bpy.data.actions[act]
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()
        snaam.append(act)
        D.append(np.array([np.array(sk.pose.bones[b].matrix) for b in namen]) @ np.linalg.inv(M0))
    np.savez(p.w("skelet.npz"), namen=namen, ouder=ouder, kop=kop, standen=snaam, D=np.array(D))
    print("  standen", snaam, "arm", sorted(uit), flush=True)


# ================================================================ huid


class Huid:
    """Het hoofd (en alles waar haar niet doorheen mag): plekken kiezen, en met een wolk van proefpunten snel de hoogte erboven."""

    def __init__(self, p):
        from scipy.spatial import cKDTree

        h, b = p.lees("huid"), p.lees("lijf")
        self.v, self.f, self.uv = h["v"], h["f"], h["uv"]
        self.n = E(L.puntnormaal(self.v, self.f))
        self.kop = np.where(h["bot"] == p.lees("skelet")["namen"].tolist().index("head"), h["gew"], 0).sum(1)  # aandeel van head per punt
        r = np.random.default_rng(ZAAD)
        self.opp = np.linalg.norm(L.vlaknormaal(self.v, self.f), axis=1)
        self.opp /= self.opp.sum()
        q, n, _, _ = self.strooi(r, 900000)
        c = b["v"][b["f"]]
        m = c[:, :, 2].max(1) > 1.44
        a = np.linalg.norm(L.vlaknormaal(b["v"], b["f"][m]), axis=1)
        k = r.choice(np.flatnonzero(m), 500000, p=a / a.sum())
        w = self._bary(r, len(k))
        nb = E(L.puntnormaal(b["v"], b["f"]))
        self.q = np.concatenate([q, (c[k] * w[:, :, None]).sum(1)])
        self.qn = np.concatenate([n, E((nb[b["f"][k]] * w[:, :, None]).sum(1))])
        self.straal = L.Straal(self.v, self.f)
        self.boom, self.hoofdboom = cKDTree(self.q), cKDTree(q)

    @staticmethod
    def _bary(r, n):
        w = r.random((n, 2))
        o = w.sum(1) > 1
        w[o] = 1 - w[o]
        return np.c_[1 - w.sum(1), w]

    def strooi(self, r, n, kans=None):
        """n plekken gelijk verdeeld over het hoofd: punt, normaal, driehoek, gewichten."""
        k = r.choice(len(self.f), n, p=self.opp)
        w = self._bary(r, n)
        return (self.v[self.f[k]] * w[:, :, None]).sum(1), E((self.n[self.f[k]] * w[:, :, None]).sum(1)), k, w

    def hoogte(self, x):
        a, i = self.boom.query(x.reshape(-1, 3), workers=-1)
        n = self.qn[i]
        return ((x.reshape(-1, 3) - self.q[i]) * n).sum(1).reshape(x.shape[:-1]), n.reshape(x.shape), a.reshape(x.shape[:-1])

    def duw(self, x, marge, rondes=2):
        """Alles wat lager dan `marge` boven de huid ligt, komt erboven."""
        for _ in range(rondes):
            h, n, a = self.hoogte(x)
            tekort = np.where(a < 0.03, np.maximum(marge - h, 0), 0)
            if tekort.max() <= 0:
                break
            x = x + tekort[..., None] * n
        return x


def kies(r, H, dichtheid, n, ruim=600000):
    """n wortels volgens een dichtheid (functie van plek en normaal)."""
    q, nn, k, w = H.strooi(r, ruim)
    d = dichtheid(q, nn)
    # niet in de mond, de neus of het oor: vanaf de wortel moet er naar buiten toe vrij zicht zijn
    m = np.flatnonzero(d > 1e-4)
    vrij = np.zeros(len(m), int)
    for b in (np.zeros(3), np.array([0, 0, 0.7]), np.array([0, 0, -0.7]), np.array([0.7, 0, 0]), np.array([-0.7, 0, 0])):
        e = E(nn[m] + b)
        vrij += H.straal.scene.run((q[m] + 2e-4 * nn[m]).astype(np.float32), e.astype(np.float32), output=1)["primID"] < 0
    d[m[vrij < 4]] = 0
    m = np.flatnonzero(d > 1e-4)
    m = m[r.random(len(m)) < np.minimum(1, d[m] / d[m].max())]
    m = r.permutation(m)[:n]
    assert len(m) == n, (len(m), n)
    return q[m], nn[m], k[m], w[m]


# ================================================================ hoofdhaar


def haarlijn(z):
    """y van de voorste haargrens op hoogte z, op de zijkant van het hoofd."""
    return np.interp(z, [1.640, 1.660, 1.690, 1.715, 1.740, 1.752, 1.764], [-0.046, -0.050, -0.058, -0.067, -0.071, -0.074, -0.084])


def kaal(q):
    """0 in de kale kruin, 1 erbuiten."""
    d = np.sqrt((q[:, 0] / 0.044) ** 2 + ((q[:, 1] + 0.006) / 0.040) ** 2 + (np.minimum(q[:, 2] - 1.775, 0) / 0.060) ** 2)
    return glad((d - 0.80) / 0.40)


def oor(q):
    """1 op de oorschelp."""
    return (np.abs(q[:, 0]) > 0.0655) & (q[:, 1] > -0.045) & (q[:, 1] < 0.010) & (q[:, 2] < 1.7005) & (q[:, 2] > 1.625)


def dicht_haar(q, n):
    z, y, x = q[:, 2], q[:, 1], np.abs(q[:, 0])
    voor = glad((y - haarlijn(z) - 0.004 * np.sin(q[:, 0] * 260) * np.sin(z * 210)) / 0.016)
    onder = np.interp(y, [-0.05, -0.036, -0.030, 0.002, 0.012, 0.03, 0.05], [1.645, 1.650, 1.700, 1.700, 1.640, 1.622, 1.618])
    laag = glad((z - onder) / 0.022)
    brug = 1 + 1.5 * glad((0.055 - x) / 0.02) * glad((-0.035 - y) / 0.015)  # de smalle strook boven het voorhoofd telt zwaarder
    return voor * laag * (0.004 + 0.996 * kaal(q)) * brug * ~oor(q)


def ruis(r, n, K, golven, sterk):
    """Vloeiende ruis langs de streng, (n, K, 3); golven = (van, tot) aantal golven over de lengte."""
    s = np.linspace(0, 1, K)[None, :, None]
    uit = 0
    for a in (1.0, 0.6, 0.35):
        uit = uit + a * r.normal(size=(n, 1, 3)) * np.sin(2 * np.pi * (r.uniform(*golven, (n, 1, 3)) / a * s + r.random((n, 1, 3))))
    return uit * sterk


def loop(r, H, q, n, lang, los):
    """Laat strengen groeien vanaf de wortels q. los = 0 (deel van een plukje) tot 1 (losse haar)."""
    K, m = PUNTEN["haar"], len(q)
    x, y, z = q.T
    rad = E(np.c_[x - AS[0], y - AS[1], np.zeros(m)])
    boven = glad((z - 1.735) / 0.025) * glad((-0.015 - y) / 0.03)  # de brug boven het voorhoofd
    achter = glad((y - 0.000) / 0.030)
    zij = np.sign(x - 0.010) * glad(np.abs(x - 0.010) / 0.026)  # de scheiding ligt iets links van het midden
    # kamrichting aan de wortel, in het raakvlak
    kam = boven[:, None] * np.c_[0.70 * zij, np.full(m, 0.80), np.full(m, 0.1)]
    kam += (1 - boven)[:, None] * ((1 - achter)[:, None] * np.array([0, 0.85, -0.42]) + achter[:, None] * np.array([0, 0.10, -1.0]))
    # buren krijgen grotendeels dezelfde golf en richting: zo ontstaan lokken in plaats van een warboel
    from scipy.spatial import cKDTree

    kern = q[r.choice(m, 70, replace=False)]
    lok = cKDTree(kern).query(q + r.normal(size=q.shape) * 0.004)[1]
    kam = E(kam + r.normal(size=(70, 3))[lok] * 0.15 + r.normal(size=(m, 3)) * (0.07 + 0.25 * los[:, None]))
    kam = E(kam - (kam * n).sum(1, keepdims=True) * n)
    til = np.radians(22 + 10 * boven + 9 * achter * glad((1.70 - z) / 0.03) + r.normal(size=m) * (7 + 7 * los))[:, None]
    d = np.cos(til) * kam + np.sin(til) * n
    # waar het haar verderop heen wil
    neer = 0.74 + 0.20 * achter + 0.05 * boven + r.normal(size=m) * 0.08 - 0.12 * los
    terug = 0.62 * (1 - achter) + 0.24 + r.normal(size=m) * 0.08
    uitw = 0.29 + 0.24 * achter + r.normal(size=70)[lok] * 0.14 + r.normal(size=m) * (0.08 + 0.25 * los) + 0.15 * los
    doel = E(neer[:, None] * OMLAAG + terug[:, None] * ACHTER + uitw[:, None] * rad)
    ds = lang / (K - 1)
    krom = ruis(r, 70, K, (0.6, 1.3), 1.0)[lok] * 19 * (1 - 0.6 * los)[:, None, None] + ruis(r, m, K, (0.4, 1.1), 1.0) * (7 + 10 * los)[:, None, None]  # kromming in 1/m
    tip = r.normal(size=m) * 12 + 7 + 5 * los  # de punten krullen vaker naar buiten dan naar binnen
    X = np.empty((m, K, 3))
    X[:, 0] = q
    s = np.linspace(0, 1, K)
    # zo hoog mag het boven de huid uitwaaieren voor het terugvalt
    hoog = 0.009 + 0.008 * (1 - boven) + 0.014 * glad((1.71 - z) / 0.05) + (0.004 + 0.016 * los) * r.random(m)
    for k in range(1, K):
        h, hn, _ = H.hoogte(X[:, k - 1])
        d = E(d - (np.clip(ds / 0.012, 0, 1) * glad((h - hoog) / 0.018) * (1 - 0.6 * s[k]))[:, None] * hn)
        t = np.clip(ds / (0.046 + 0.02 * los), 0, 1)[:, None]
        d = E(d + t * (doel - d) + ds[:, None] * (krom[:, k] * (0.4 + s[k]) + (tip * glad((s[k] - 0.55) / 0.4))[:, None] * (rad + 0.35 * -OMLAAG)))
        X[:, k] = X[:, k - 1] + ds[:, None] * d
        marge = np.minimum(0.0004 + 0.05 * s[k] * lang, 0.0035)
        X[:, k] = H.duw(X[:, k], marge)
        d = E(X[:, k] - X[:, k - 1])
    return vloei(H, X)


def vloei(H, X, rondes=9):
    """Haalt knikken uit de strengen (van botsen en terugvallen); de wortel en het tweede punt blijven staan."""
    for _ in range(rondes):
        X[:, 2:-1] = 0.25 * X[:, 1:-2] + 0.5 * X[:, 2:-1] + 0.25 * X[:, 3:]
    X[:, 1:] = H.duw(X[:, 1:], 0.0006)
    return X


def lengte_haar(r, q):
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    onder = glad((1.70 - z) / 0.07)
    lang = 0.128 - 0.042 * onder + 0.012 * glad((y - 0.0) / 0.03) * glad((z - 1.70) / 0.02)
    lang -= 0.022 * glad((haarlijn(z) + 0.020 - y) / 0.02)  # korter aan de haargrens
    return lang * np.clip(1 + r.normal(size=len(q)) * 0.17, 0.55, 1.45)


def kinderen(r, H, q, n, X, g, straf, fris, lengte):
    """Strengen rond hun geleidestreng. straf = hoe ver ze naar elkaar trekken, fris = eigen kroes in meter."""
    K = X.shape[1]
    s = np.linspace(0, 1, K)
    o = q - X[g, 0]
    # verderop een stuk korter: elke streng stopt op een eigen plek langs de geleidestreng
    u = s[None] * lengte[:, None]
    i = np.minimum((u * (K - 1)).astype(int), K - 2)
    w = (u * (K - 1) - i)[..., None]
    G = X[g]
    a = np.arange(len(q))[:, None]
    P = G[a, i] * (1 - w) + G[a, i + 1] * w
    dicht = 1 - (1 - straf)[:, None] * glad(s / 0.55)[None]
    tip = 1 + 0.5 * glad((s - 0.6) / 0.4)[None]
    eigen = r.normal(size=(len(q), 3)) * 0.0005
    P = P + o[:, None] * (dicht * tip)[..., None] + eigen[:, None] * glad(s / 0.4)[None, :, None]
    k = ruis(r, len(q), K, (0.7, 2.2), 1.0)
    P = P + (k - k[:, :1]) * (fris[:, None] * s[None] ** 0.8)[..., None]
    P[:, 0] = q
    marge = np.minimum(0.0003 + 0.05 * s[None] * np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)[:, None], 0.0022)
    marge[:, 0] = -1
    return H.duw(P, marge, 3)


def groei_haar(p, H):
    from scipy.spatial import cKDTree

    r = np.random.default_rng(ZAAD + 1)
    ng = 540
    q, n, k, w = kies(r, H, dicht_haar, N_HAAR + N_LOS)
    # geleidestrengen: plekken die elkaar op afstand houden
    ver = np.full(len(q), 9.0)
    gi = [0]
    for _ in range(ng - 1):
        ver = np.minimum(ver, np.linalg.norm(q - q[gi[-1]], axis=1) * (0.75 + 0.5 * r.random()))
        gi.append(int(ver.argmax()))
    gi = np.array(gi)
    G = loop(r, H, q[gi], n[gi], lengte_haar(r, q[gi]) * 1.08, np.clip(r.normal(size=ng) * 0.18 + 0.12, 0, 0.6))
    m = N_HAAR
    af, i = cKDTree(q[gi]).query(q[:m], 3)
    keus = (af * (1 + 0.35 * r.random(af.shape))).argmin(1)
    g = i[np.arange(m), keus]
    straf = np.clip(r.normal(size=ng) * 0.12 + 0.85, 0.50, 0.97)
    X = kinderen(r, H, q[:m], n[:m], G, g, straf[g], (0.0004 + 0.0008 * r.random(ng))[g] * (0.4 + 1.2 * r.random(m) ** 2), 1 - 0.55 * r.random(m) ** 2.2)
    Y = loop(r, H, q[m:], n[m:], lengte_haar(r, q[m:]) * (0.75 + 0.55 * r.random(N_LOS)), np.clip(0.35 + 0.65 * r.random(N_LOS), 0, 1))
    X = np.concatenate([X, Y])
    plukje = np.r_[g, np.full(N_LOS, -1)]
    # losse haren die voor het gezicht hangen, vallen af
    hou = ~((X[..., 1] < haarlijn(X[..., 2]) - 0.022) & (X[..., 2] < 1.757)).any(1)
    X, plukje, q, k, w = (a[hou] for a in (X, plukje, q, k, w))
    # kleur: grijswit, met vuilgele en donkergrijze haren ertussen; per plukje een eigen toon; donkerder onderin en in de nek
    toon = r.normal(size=ng)[np.maximum(plukje, 0)] * 0.30 + r.normal(size=len(q)) * 0.28
    wit, geel, donker = np.array([0.26, 0.212, 0.158]), np.array([0.25, 0.165, 0.082]), np.array([0.042, 0.031, 0.022])
    soort = r.random(len(q)) + r.normal(size=ng)[np.maximum(plukje, 0)] * 0.10
    c = np.where((soort < 0.18)[:, None], geel, wit)
    nek = glad((1.73 - q[:, 2]) / 0.07) * glad((q[:, 1] + 0.01) / 0.03)
    c = np.where((soort > 0.70 - 0.22 * nek)[:, None], donker, c)
    c = np.clip(c * np.exp(toon)[:, None], 0.012, 0.75)
    return dict(X=X, tri=k, bary=w, kleur=c, plukje=plukje, straal=0.000064 * (0.75 + 0.5 * r.random(len(q))), wortel_donker=0.30 + 0.35 * r.random(len(q)))


# ================================================================ baard en wenkbrauwen


def zones_baard(q):
    """Vier streken: snor, sik, kaak en wang, als dichtheid 0..1."""
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    voor = y < -0.075
    lip = glad((0.030 - x) / 0.006) * glad((z - 1.5955) / 0.002) * glad((np.interp(x, [0, 0.012, 0.028], [1.6135, 1.6125, 1.606]) - z) / 0.002)
    snor = voor * glad((z - np.interp(x, [0, 0.030, 0.036, 0.044], [1.611, 1.606, 1.588, 1.580])) / 0.003) * glad((np.interp(x, [0, 0.008, 0.020, 0.034, 0.044], [1.6300, 1.6310, 1.6285, 1.615, 1.599]) - z) / 0.003)
    snor = snor * (1 - 0.72 * glad((1.603 - z) / 0.008)) * glad((0.043 - x) / 0.007) * (1 - lip) * glad((0.0 - (y + 0.080)) / 0.004)
    sik = glad((0.036 - x) / 0.010) * glad((1.5955 - z) / 0.004) * glad((-0.070 - y) / 0.012) * glad((z - 1.553) / 0.006)
    sik = sik * (0.35 + 0.65 * glad((1.588 - z) / 0.008) + 0.5 * glad((0.007 - x) / 0.004) * (z > 1.585)).clip(0, 1)
    # wanggrens: van het oorlelletje schuin naar de mondhoek
    grens = np.interp(y, [-0.115, -0.095, -0.075, -0.055, -0.035], [1.606, 1.613, 1.622, 1.638, 1.664])
    kaaklijn = np.interp(y, [-0.11, -0.08, -0.05, -0.02], [1.560, 1.566, 1.578, 1.600])
    wang = glad((grens - z) / 0.022) * glad((z - kaaklijn + 0.022) / 0.02) * glad((-0.028 - y) / 0.012) * (1 - oor(q)) * (1 - lip)
    kaak = wang * glad((np.interp(y, [-0.11, -0.05], [1.600, 1.620]) - z) / 0.018) * glad((-0.045 - y) / 0.02)
    bakkebaard = glad((-0.034 - y) / 0.008) * glad((y + 0.056) / 0.008) * glad((1.665 - z) / 0.01) * glad((z - 1.62) / 0.02) * (x > 0.045)
    return snor, sik, kaak, np.maximum(wang, bakkebaard * 0.8), lip


def groei_baard(p, H):
    r = np.random.default_rng(ZAAD + 2)

    def dicht(q, n):
        s, k, j, w, lip = zones_baard(q)
        z = q[:, 2]
        return np.maximum.reduce([1.0 * s, (0.45 + 1.0 * glad((z - 1.568) / 0.006)) * k, 0.60 * j, 0.44 * w]) * (q[:, 2] < 1.67)

    q, n, k, w = kies(r, H, dicht, N_BAARD, 900000)
    snor, sik, kaak, wang, _ = zones_baard(q)
    x, y, z = q.T
    m, K = len(q), PUNTEN["baard"]
    zij = np.sign(x) * glad(np.abs(x) / 0.006)
    is_snor = snor > np.maximum(sik, 0.3 * wang)
    is_sik = ~is_snor & (sik > 0.25)
    lang = np.where(is_snor, 0.0135 + 0.002 * glad((np.abs(x) - 0.015) / 0.02) - 0.004 * glad((1.603 - z) / 0.01), np.where(is_sik, 0.010 + 0.020 * glad((1.584 - z) / 0.016) * (0.45 + 0.55 * glad((0.028 - np.abs(x)) / 0.02)), 0.0030 + 0.0040 * wang + 0.0095 * kaak**1.2))
    lang = lang * np.exp(r.normal(size=m) * 0.36).clip(0.40, 1.9)
    vlok = r.normal(size=520)  # elk plukje van de sik een eigen lengte: geen rechte onderkant
    rad = E(np.c_[x, y + 0.05, np.zeros(m)])
    richt = np.where(is_snor[:, None], np.c_[0.50 * zij * glad((0.040 - np.abs(x)) / 0.02), np.full(m, -0.03), np.full(m, -0.85)], np.where(is_sik[:, None], np.c_[-0.16 * zij * np.minimum(np.abs(x) / 0.02, 1), np.full(m, -0.16), np.full(m, -1.0)], np.c_[0.0 * x, 0.35 + 0 * x, np.full(m, -0.85)]))
    # plukjes: buren delen een richting
    from scipy.spatial import cKDTree

    kern = q[r.choice(m, 520, replace=False)]
    _, g = cKDTree(kern).query(q + r.normal(size=q.shape) * 0.0006)
    schuin = r.normal(size=(520, 3))[g] * 0.17
    lang = lang * np.where(is_sik, np.exp(0.30 * vlok[g]).clip(0.5, 1.7), 1)
    richt = E(E(richt) + schuin + r.normal(size=(m, 3)) * np.where(is_snor | is_sik, 0.27, 0.34)[:, None])
    t = E(richt - (richt * n).sum(1, keepdims=True) * n)
    til = np.radians(np.where(is_snor, 30, np.where(is_sik, 38, 32)) + r.normal(size=m) * 9)[:, None]
    d = np.cos(til) * t + np.sin(til) * n
    ds = lang / (K - 1)
    krom = ruis(r, m, K, (0.4, 1.1), 1.0) * np.where(is_snor | is_sik, 62, 48)[:, None, None] + r.normal(size=(520, 1, 3))[g] * 22
    X = np.empty((m, K, 3))
    X[:, 0] = q
    for i in range(1, K):
        d = E(d + np.clip(ds / 0.011, 0, 1)[:, None] * (richt - d) + ds[:, None] * krom[:, i])
        X[:, i] = H.duw(X[:, i - 1] + ds[:, None] * d, np.minimum(0.0002 + 0.10 * i * ds, 0.0010))
        d = E(X[:, i] - X[:, i - 1])
    # plukjes trekken naar elkaar toe aan de punt
    s = np.linspace(0, 1, K)[None, :, None]
    lg = lang > 0.007
    tel = np.maximum(np.bincount(g[lg], minlength=520), 1)
    midden = np.stack([np.bincount(g[lg], X[lg, -1, a], 520) / tel for a in range(3)], 1)
    trek = np.where(lg, 0.45, 0)[:, None, None] * s**1.6
    X = X + trek * (midden[g] - X[:, -1])[:, None]
    X[:, 1:] = H.duw(X[:, 1:], np.minimum(0.0002 + 0.08 * (s[:, 1:, 0] * lang[:, None]), 0.0008), 3)
    wit, geel, donker = np.array([0.50, 0.375, 0.225]), np.array([0.42, 0.25, 0.10]), np.array([0.05, 0.030, 0.018])
    soort = r.random(m)
    c = np.where((soort < 0.30)[:, None], geel, wit)
    c = np.where((soort > np.where(lg, 0.84, 0.66))[:, None], donker, c) * np.exp(r.normal(size=m) * 0.13)[:, None]
    straal = np.where(lg, 0.000076, 0.000062) * (0.75 + 0.5 * r.random(m))
    return dict(X=X, tri=k, bary=w, kleur=c.clip(0.02, 0.85), plukje=np.where(lg, g, -1), straal=straal, wortel_donker=np.where(lg, 0.35, 0.7), soort=np.where(is_snor, 0, np.where(is_sik, 1, np.where(lg, 2, 3))))


BROUW = np.array([[0.010, 1.6840], [0.018, 1.6870], [0.030, 1.6910], [0.042, 1.6930], [0.052, 1.6905], [0.060, 1.6845]])  # hartlijn: |x|, z


def groei_brouwen(p, H):
    r = np.random.default_rng(ZAAD + 3)

    def dicht(kant):
        def f(q, n):
            x = q[:, 0] * kant
            half = np.interp(x, [0.010, 0.020, 0.040, 0.060], [0.0042, 0.0052, 0.0046, 0.0022])
            d = np.abs(q[:, 2] - np.interp(x, *BROUW.T)) / half
            return glad((1.15 - d) / 0.7) * glad((x - 0.009) / 0.006) * glad((0.062 - x) / 0.008) * (q[:, 1] < -0.06) * (n[:, 1] < 0.2)

        return f

    delen = [kies(r, H, dicht(k), N_BROUW, 900000) for k in (1, -1)]
    q, n, k, w = (np.concatenate(v) for v in zip(*delen))
    m, K = len(q), PUNTEN["wenkbrauwen"]
    kant, x = np.sign(q[:, 0]), np.abs(q[:, 0])
    boven = (q[:, 2] - np.interp(x, *BROUW.T)) / 0.005
    a = np.interp(x, [0.010, 0.020, 0.035, 0.050, 0.060], [62, 32, 12, -14, -32]) - 16 * boven + r.normal(size=m) * 15
    a = np.radians(a)
    richt = np.c_[kant * np.cos(a), np.zeros(m), np.sin(a)]
    t = E(richt - (richt * n).sum(1, keepdims=True) * n)
    til = np.radians(24 + r.normal(size=m) * 9)[:, None]
    d = np.cos(til) * t + np.sin(til) * n
    lang = np.interp(x, [0.010, 0.025, 0.050, 0.060], [0.0085, 0.0130, 0.0145, 0.010]) * np.exp(r.normal(size=m) * 0.24)
    ds = lang / (K - 1)
    krom = ruis(r, m, K, (0.4, 1.0), 1.0) * 46
    X = np.empty((m, K, 3))
    X[:, 0] = q
    for i in range(1, K):
        d = E(d + (ds / 0.010)[:, None] * (0.8 * t + 0.25 * OMLAAG - d * 0.8) + ds[:, None] * krom[:, i])
        X[:, i] = H.duw(X[:, i - 1] + ds[:, None] * d, np.minimum(0.0002 + 0.10 * i * ds, 0.0010))
        d = E(X[:, i] - X[:, i - 1])
    soort = r.random(m)
    c = np.where((soort < 0.25)[:, None], np.array([0.50, 0.34, 0.17]), np.array([0.58, 0.47, 0.33]))
    c = np.where((soort > 0.86)[:, None], np.array([0.05, 0.032, 0.021]), c) * np.exp(r.normal(size=m) * 0.13)[:, None]
    return dict(X=X, tri=k, bary=w, kleur=c.clip(0.02, 0.85), plukje=np.full(m, -1), straal=0.000074 * (0.75 + 0.5 * r.random(m)), wortel_donker=np.full(m, 0.4))


def diepte_toon(h, laagst):
    return laagst + (1 - laagst) * glad((h - 0.002) / 0.020)


def stap_groei(p):
    H = Huid(p)
    for naam, f in (("haar", groei_haar), ("baard", groei_baard), ("wenkbrauwen", groei_brouwen)):
        d = f(p, H)
        X = d["X"]
        K = X.shape[1]
        s = np.linspace(0, 1, K)[None]
        d["straal_punt"] = (d["straal"][:, None] * (1 - 0.72 * s**1.7)).astype(np.float32)
        donker = d["wortel_donker"][:, None]
        d["kleur_punt"] = (d["kleur"][:, None] * (donker + (1 - donker) * glad(s / 0.45))[..., None]).astype(np.float32)
        if naam == "haar":  # onderin een lok is het donkerder: dat geeft diepte tussen de lokken
            d["kleur_punt"] *= diepte_toon(H.hoogte(X)[0], 0.38)[..., None].astype(np.float32)
        d["uv"] = (H.uv[d["tri"]] * d["bary"][:, :, None]).sum(1).astype(np.float32)
        d["pluk"] = verdeel(d["X"]) if naam == "haar" else np.full(len(X), -1)
        lang = np.linalg.norm(np.diff(X, axis=1), axis=2).sum(1) * 1e3
        print("  ", naam, X.shape, "lengte mm", np.percentile(lang, [1, 50, 99]).round(1), "z", X[..., 2].min().round(3), X[..., 2].max().round(3), flush=True)
        np.savez(p.w("strengen_" + naam + ".npz"), **d)


# Plukken: middelpunt van de wortels, |x|. 1 tot 5 links (+X), 6 tot 10 rechts, 11 midden achter, 12 rand boven het voorhoofd.
PLUKKEN = [("slaap", (0.066, -0.048, 1.715)), ("zij", (0.070, -0.012, 1.722)), ("achter_zij_boven", (0.058, 0.026, 1.725)), ("achter_zij_onder", (0.056, 0.026, 1.665)), ("kruinrand", (0.044, -0.035, 1.768))]


def pluk_kernen():
    k = [(n + "_l", v) for n, v in PLUKKEN] + [(n + "_r", (-v[0], v[1], v[2])) for n, v in PLUKKEN]
    return k + [("achter_midden_boven", (0.0, 0.044, 1.725)), ("achter_midden_onder", (0.0, 0.040, 1.655))]


def verdeel(X):
    c = np.array([v for _, v in pluk_kernen()])
    return np.linalg.norm(X[:, 0, None] - c[None], axis=2).argmin(1) + 1  # zelfde nummer als het bot


# ================================================================ kaarten

ATLAS = 2048
# vakken in de atlas: x, y (van boven), breedte, hoogte
VAK = {**{("haar", i): (128 * i, 0, 128, 1024) for i in range(16)}, "stoppels": (0, 1024, 768, 640), "kapje": (768, 1024, 768, 640), **{("los", i): (1536 + 256 * i, 1024, 256, 640) for i in range(2)},
       **{("baard", i): (128 * i, 1664, 128, 384) for i in range(8)}, **{("brouw", i): (1024 + 512 * (i % 2), 1664 + 192 * (i // 2), 512, 192) for i in range(4)}}  # fmt: skip
KAARTEN = {"haar": 240, "los": 24, "baard": 68}
VAKJES = {"haar": 7, "los": 10, "baard": 4}  # stukken in de lengte
KAPJE, STOPPELS = 640, 880  # driehoeken
KLEURWINST, GRIJZER = 3.2, 0.35  # de haarshader oogt lichter en grijzer dan een gewone shader met dezelfde kleur
MIDDEN = np.array([0.0, -0.020, 1.690])


def buig(s):
    """Aandeel van het plukbot langs de lengte: 0 bij de wortel, 1 aan de punt, zonder knik."""
    return glad((s - 0.04) / 0.96) ** 0.85


class Atlas:
    """Tekent strengen in een vak, vier keer zo fijn, met de bovenste streng voorop."""

    S = 4

    def __init__(self):
        n = ATLAS
        self.kleur, self.data, self.alfa = np.zeros((n, n, 3), np.float32), np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32)
        self.data[..., 1] = 0.5

    def teken(self, vak, xy, straal, kleur, s, diep, nr):
        """xy (n, K, 2) in 0..1 van het vak (y naar beneden), straal in beeldpunten (n, K), kleur (n, K, 3), s (n, K), diep (n, K) 0..1."""
        x0, y0, b, h = VAK[vak]
        S = self.S
        P = xy * np.array([b, h]) * S
        lang = np.linalg.norm(np.diff(P, axis=1), axis=2).max(0)
        delen = [np.c_[np.full(m, i), np.arange(m) / m] for i, m in enumerate(np.maximum(1, np.ceil(lang / 0.8)).astype(int))]
        t = np.concatenate(delen)
        i, w = t[:, 0].astype(int), t[:, 1][None, :, None]
        tus = lambda a: a[:, i] * (1 - w) + a[:, i + 1] * w
        r = tus(straal[..., None])[..., 0] * S
        dekking = np.minimum(1, r / 0.5)
        q = np.c_[tus(P).reshape(-1, 2), r.ravel(), tus(kleur).reshape(-1, 3), tus(s[..., None]).ravel(), tus(diep[..., None]).ravel(), np.repeat(nr, len(t)), dekking.ravel()]
        q = q[np.argsort(q[:, 7], kind="stable")]
        kl, da, al = np.zeros((h * S, b * S, 3), np.float32), np.zeros((h * S, b * S, 3), np.float32), np.zeros((h * S, b * S), np.float32)
        m = int(np.ceil(q[:, 2].max()))
        for dx in range(-m, m + 1):
            for dy in range(-m, m + 1):
                k = q[(dx * dx + dy * dy <= np.maximum(q[:, 2], 0.5) ** 2) | ((dx == 0) & (dy == 0))]
                x, y = np.floor(k[:, 0]).astype(int) + dx, np.floor(k[:, 1]).astype(int) + dy
                g = (x >= S) & (x < (b - 1) * S) & (y >= 0) & (y < h * S)
                k, x, y = k[g], x[g], y[g]
                voor = k[:, 7] >= da[y, x, 1] - 1e-6
                k, x, y = k[voor], x[voor], y[voor]
                kl[y, x], da[y, x] = k[:, 3:6], k[:, 6:9]
                np.maximum.at(al, (y, x), k[:, 9])
        klein = lambda a: a.reshape(h, S, b, S, -1).mean((1, 3))
        A_ = klein(al[..., None])
        self.alfa[y0 : y0 + h, x0 : x0 + b] = A_[..., 0]
        self.kleur[y0 : y0 + h, x0 : x0 + b] = klein(kl * al[..., None]) / np.maximum(A_, 1e-6)
        self.data[y0 : y0 + h, x0 : x0 + b] = klein(da * al[..., None]) / np.maximum(A_, 1e-6)

    def bewaar(self, p):
        from PIL import Image
        from scipy.ndimage import distance_transform_edt

        for vak in VAK.values():  # kleur doortrekken in de lege plekken, per vak, tegen randen in de mipmaps
            x, y, b, h = vak
            z = np.s_[y : y + h, x : x + b]
            leeg = self.alfa[z] < 0.02
            i = distance_transform_edt(leeg, return_distances=False, return_indices=True)
            self.kleur[z], self.data[z] = self.kleur[z][i[0], i[1]], self.data[z][i[0], i[1]]
        srgb = np.where(self.kleur <= 0.0031308, 12.92 * self.kleur, 1.055 * np.maximum(self.kleur, 1e-6) ** (1 / 2.4) - 0.055)
        naar8 = lambda a: (np.clip(a, 0, 1) * 255).round().astype(np.uint8)
        Image.fromarray(naar8(np.dstack([srgb, self.alfa])), "RGBA").save(os.path.join(p.uit, "haar_kleur.png"))
        Image.fromarray(naar8(self.data), "RGB").save(os.path.join(p.uit, "haar_data.png"))


def groepeer(F, n, tel=None, minst=0, rondes=25):
    """Gewone k-middelen met een vast begin (steeds het punt dat het verst van de rest ligt)."""
    c = [F[int(np.linalg.norm(F - F.mean(0), axis=1).argmin())]]
    ver = np.full(len(F), np.inf)
    for _ in range(min(n, len(F)) - 1):
        ver = np.minimum(ver, ((F - c[-1]) ** 2).sum(1))
        c.append(F[ver.argmax()])
    c = np.array(c)
    for _ in range(rondes):
        i = ((F[:, None] - c[None]) ** 2).sum(2).argmin(1)
        c = np.array([F[i == k].mean(0) if (i == k).any() else c[k] for k in range(len(c))])
    if minst:  # te kleine groepen gaan op in de dichtste grotere
        groot = np.bincount(i, tel, len(c)) >= minst
        i = ((F[:, None] - c[groot][None]) ** 2).sum(2).argmin(1)
    return np.unique(i, return_inverse=True)[1]


def op_lengte(X, m, eind):
    """Strengen op gelijke afstanden langs hun lengte, tot `eind` meter; na de punt loopt de lijn rechtdoor."""
    n, K = X.shape[:2]
    ds = np.linalg.norm(np.diff(X, axis=1), axis=2)
    s = np.c_[np.zeros(n), np.cumsum(ds, 1)]
    X = np.concatenate([X, X[:, -1:] + E(X[:, -1:] - X[:, -4:-3]) * 0.5], 1)
    s = np.c_[s, s[:, -1] + 0.5]
    d = np.linspace(0, eind, m)
    return np.stack([np.stack([np.interp(d, s[i], X[i, :, a]) for a in range(3)], 1) for i in range(n)]), s[:, -2]


def lint(X, H, m, draai=0.0, breedst=0.011, soepel=6):
    """Hartlijn, dwarsrichting en breedte van een kaart om een groep strengen."""
    lang = np.linalg.norm(np.diff(X, axis=1), axis=2).sum(1)
    eind = np.percentile(lang, 92)
    Q, l_ = op_lengte(X, m, eind)
    leeft = np.clip((l_[:, None] - np.linspace(0, eind, m)[None]) / 0.01 + 1, 0.05, 1)[..., None]
    C = (Q * leeft).sum(0) / leeft.sum(0)
    for _ in range(soepel):
        C[1:-1] = 0.25 * C[:-2] + 0.5 * C[1:-1] + 0.25 * C[2:]
    T = E(np.gradient(C, axis=0))
    _, n, _ = H.hoogte(C)
    n0 = E(n[0] + n[: m // 2].mean(0))
    dw = np.empty_like(C)
    vorig = None
    for k in range(m):  # dwars op de streng en langs de huid; draait langzaam mee
        a = np.cross(T[k], n0 if vorig is None else np.cross(vorig, T[k]))
        vorig = dw[k] = E(a if vorig is None or a @ vorig > 0 else -a)
    if draai:
        dw = E(math.cos(draai) * dw + math.sin(draai) * np.cross(T, dw))
    u = ((Q - C) * dw[None]).sum(2)
    w = ((Q - C) * np.cross(dw, T)[None]).sum(2)
    half = max(np.percentile(np.abs(u[leeft[..., 0] > 0.9]), 97) * 1.08, 0.0012)
    half = min(half, breedst)
    return dict(C=C, T=T, dw=dw, half=half, eind=eind, u=u, w=w, lang=l_, n0=n0)


def bak_lint(at, vak, k, d, wie, breder=1.0, rafel=0.05):
    """Tekent de strengen van een groep in een vak: dwars = u, naar beneden = langs de lengte."""
    m = k["u"].shape[1]
    leng = np.minimum(k["lang"] / k["eind"], 1.0)
    f = np.linspace(0, 1, m)[None] * leng[:, None] * (m - 1)  # opnieuw verdeeld tot de eigen punt
    i = np.minimum(f.astype(int), m - 2)
    a = np.arange(len(wie))[:, None]
    tus = lambda v: v[a, i] * (1 - (f - i)) + v[a, i + 1] * (f - i)
    x, y = 0.5 + 0.485 * tus(k["u"]) / k["half"], f / (m - 1)
    begin = rafel * ((wie * 0.7548777) % 1.0)[:, None]  # de wortels liggen niet op een rechte lijn
    y = begin + (1 - begin) * y
    K = d["X"].shape[1]
    j = np.linspace(0, K - 1, m).round().astype(int)
    diep = tus(k["w"])
    diep = np.clip(0.5 + diep / 0.012, 0.02, 0.98)
    s = np.tile(np.linspace(0, 1, m), (len(wie), 1))
    schaduw = 0.72 + 0.28 * diep
    straal = np.maximum(d["straal_punt"][wie][:, j], 0.6 * d["straal_punt"][wie][:, :1]) * 1.3 * breder / (2 * k["half"] / 0.97 / VAK[vak][2])
    at.teken(vak, np.stack([x, y * 0.995], 2), straal, d["kleur_punt"][wie][:, j] * schaduw[..., None], s, diep, (wie * 0.6180339) % 1.0)


def lijn_punten(k, m):
    """De hartlijn op m punten; dichter bij elkaar waar de wortel buigt."""
    t = np.linspace(0, 1, m) ** 1.12 * (len(k["C"]) - 1)
    i = np.minimum(t.astype(int), len(k["C"]) - 2)
    w = (t - i)[:, None]
    return k["C"][i] * (1 - w) + k["C"][i + 1] * w, E(k["dw"][i] * (1 - w) + k["dw"][i + 1] * w), t / (len(k["C"]) - 1)


class Mesh:
    def __init__(self):
        self.v, self.f, self.uv, self.n, self.tint, self.pluk, self.g, self.nv = [], [], [], [], [], [], [], 0

    def voeg(self, v, f, uv, n, tint, pluk, g):
        """uv per hoek (nf, 3, 2) in 0..1 met v omhoog. De voorkant van elk vlak kijkt mee met de normaal n, dus van het hoofd af."""
        f = np.asarray(f)
        om = (L.vlaknormaal(v, f) * n[f].sum(1)).sum(1) < 0
        f, uv = f.copy(), uv.copy()
        f[om], uv[om] = f[om][:, ::-1], uv[om][:, ::-1]
        self.v.append(v)
        self.f.append(np.asarray(f) + self.nv)
        self.uv.append(uv)
        self.n.append(n)
        self.tint.append(np.broadcast_to(tint, (len(v), 3)))
        self.pluk.append(np.full(len(v), pluk))
        self.g.append(g)
        self.nv += len(v)

    def klaar(self):
        return dict(v=np.concatenate(self.v), f=np.concatenate(self.f), uv=np.concatenate(self.uv), n=np.concatenate(self.n), tint=np.concatenate(self.tint), pluk=np.concatenate(self.pluk), g=np.concatenate(self.g))


def uv_vak(vak, xy):
    x, y, b, h = VAK[vak]
    return np.stack([(x + xy[..., 0] * b) / ATLAS, 1 - (y + xy[..., 1] * h) / ATLAS], -1)


def voeg_lint(me, H, k, m, vak, spiegel, tint, pluk, marge, diepte=1.0):
    C, dw, s = lijn_punten(k, m + 1)
    b = k["half"] / 0.97 * np.ones(m + 1)
    rand = np.stack([C - dw * b[:, None], C + dw * b[:, None]], 1)
    # langs de huid mag de kaart er nergens in: eerst als geheel omhoog, dan per rand
    rand[1:] = H.duw(rand[1:], np.minimum(marge, 0.0004 + 0.03 * s[1:, None] * k["eind"]), 3)
    rand[0] = H.duw(rand[0], 0.0002, 2)
    v = rand.reshape(-1, 3)
    f = np.concatenate([[[2 * i, 2 * i + 2, 2 * i + 1], [2 * i + 1, 2 * i + 2, 2 * i + 3]] for i in range(m)])
    u = np.array([0.0, 1.0]) if not spiegel else np.array([1.0, 0.0])
    xy = np.stack([np.tile(u, m + 1), np.repeat(s, 2) * 0.995], 1)
    n = E(E(v - MIDDEN) + 0.8 * H.hoogte(v)[1])  # bolle normalen: het haar wordt als een geheel belicht
    me.voeg(v, f, uv_vak(vak, xy)[f], n, tint * diepte_toon(H.hoogte(v)[0], diepte)[:, None], pluk, np.repeat(buig(s), 2))


def schil(H, dichtheid, doel, marge, zoom=0.05):
    """Stuk van de hoofdhuid waar `dichtheid` boven `zoom` ligt, vereenvoudigd tot `doel` driehoeken en iets boven de huid."""
    import bpy

    d = dichtheid(H.v, H.n)
    f = H.f[(d[H.f] > zoom).sum(1) >= 2]
    # alleen wat je van buiten ziet
    c, nn = H.v[f].mean(1), E(L.vlaknormaal(H.v, f))
    f = f[H.straal.scene.run((c + 3e-4 * nn).astype(np.float32), nn.astype(np.float32), output=1)["primID"] < 0]
    u, f = np.unique(f, return_inverse=True)
    me = bpy.data.meshes.new("schil")
    me.from_pydata(H.v[u].tolist(), [], f.reshape(-1, 3).tolist())
    o = bpy.data.objects.new("schil", me)
    bpy.context.scene.collection.objects.link(o)
    mo = o.modifiers.new("d", "DECIMATE")
    mo.ratio = doel / len(me.polygons)
    mo.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles()
    v, f = L._haal(e.vertices, "co", 3, np.float32).astype(float), L._haal(e.loop_triangles, "vertices", 3, np.int32)
    o.to_mesh_clear()
    bpy.data.objects.remove(o)
    v = H.duw(v, marge, 4)
    # ook het midden van elk vlak en elke rand moet boven de huid liggen
    for _ in range(12):
        proef = np.concatenate([v[f].mean(1), v[f[:, [0, 1]]].mean(1), v[f[:, [1, 2]]].mean(1), v[f[:, [2, 0]]].mean(1)])
        h, n, a = H.hoogte(proef)
        te = np.where(a < 0.01, np.maximum(0.0003 - h, 0), 0)
        if te.max() <= 0:
            break
        hoek = [f, f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]
        tel, som = np.zeros(len(v)), np.zeros((len(v), 3))
        for i, hk in enumerate(hoek):
            z = slice(i * len(f), (i + 1) * len(f))
            for q in hk.T:
                np.add.at(som, q, (te[z, None] * n[z]) * (te[z, None] > 0))
                np.add.at(tel, q, te[z] > 0)
        v = v + np.minimum(1, 1 / np.maximum(tel, 1))[:, None] * som
    return v, f


def schijf(q, kant):
    """Halve hoofdhuid op een schijf, rond de richting van het oor; `kant` spiegelt de rechterhelft op de linker."""
    d = E((q - MIDDEN) * np.array([1, 1, 1.0]))
    x = d[..., 0] * kant
    a, h = np.arccos(np.clip(x, -1, 1)) / math.radians(108), np.arctan2(d[..., 2], d[..., 1])
    return np.stack([0.5 + 0.5 * a * np.cos(h), 0.60 - 0.5 * a * np.sin(h)], -1)


def kaakvlak(q, kant):
    """Baardstreek uitgerold rond een as in de kaak: hoek naar opzij, hoogte (onder de kin telt de diepte mee)."""
    hoek = np.arctan2(q[..., 0] * kant, -(q[..., 1] + 0.035))
    onder = np.clip((1.578 - q[..., 2]) / 0.012, 0, 1) * np.clip((q[..., 1] + 0.118) / 0.06, 0, 1) * 0.022
    return np.stack([0.06 + 0.90 * hoek / math.radians(118), (1.674 - q[..., 2] + onder) / 0.150], -1)


def stap_kaarten(p):
    H = Huid(p)
    r = np.random.default_rng(ZAAD + 9)
    at = Atlas()
    uit = {}
    tint_van = lambda wie, d, basis: np.clip(d["kleur"][wie].mean(0) / basis, 0.55, 1.6)

    # ---- hoofdhaar
    d = p.lees("strengen_haar")
    X, g, pl = d["X"], d["plukje"], d["pluk"]
    d["kleur_punt"] = 0.5 * d["kleur_punt"] + 0.45 * d["kleur"][:, None]  # kaarten krijgen in de renderer al schaduw genoeg
    lok = np.flatnonzero(g >= 0)
    ng = g.max() + 1
    gem = np.stack([X[g == i].mean(0) if (g == i).any() else np.full(X.shape[1:], 9.0) for i in range(ng)])
    echt = np.flatnonzero(gem[:, 0, 0] < 5)
    F = np.concatenate([gem[echt][:, a] * w for a, w in ((0, 0.8), (9, 0.8), (18, 1.0), (27, 1.0))], 1)
    groep = np.full(ng, -1)
    groep[echt] = groepeer(F, KAARTEN["haar"] + 60, np.bincount(g[lok], minlength=ng)[echt], 10)
    kg = np.where(g >= 0, groep[np.maximum(g, 0)], -1)
    k_, wie_ = [], []
    for i in range(kg.max() + 1):
        w = np.flatnonzero(kg == i)
        k_.append(lint(X[w], H, 25, draai=float(r.normal() * 0.25)))
        wie_.append(w)
    # veertien voorbeelden voor de atlas: gespreid over breedte, lengte en dichtheid
    eig = np.array([[k["half"] / 0.004, k["eind"] / 0.03, len(w) / (k["half"] * 2e3) / 2.0] for k, w in zip(k_, wie_)])
    soort = groepeer(eig, 16, np.ones(len(eig)), 4)
    basis = d["kleur"][lok].mean(0)
    me = Mesh()
    toon = []
    for t in range(soort.max() + 1):
        leden = np.flatnonzero(soort == t)
        v = leden[np.linalg.norm(eig[leden] - eig[leden].mean(0), axis=1).argmin()]
        toon.append(d["kleur"][wie_[v]].mean(0))
        bak_lint(at, ("haar", t), k_[v], d, wie_[v])
    for i, (k, w) in enumerate(zip(k_, wie_)):
        pk = np.bincount(pl[w]).argmax()
        voeg_lint(me, H, k, VAKJES["haar"], ("haar", soort[i]), r.random() < 0.5, np.clip(d["kleur"][w].mean(0) / toon[soort[i]], 0.6, 1.6), pk, 0.0016, 0.75)
    # losse haren: brede, dunne kaarten met een paar haren erin
    l_ = np.flatnonzero(g < 0)
    lg = groepeer(np.concatenate([X[l_][:, a] * w for a, w in ((0, 1.0), (14, 0.9), (27, 0.8))], 1), KAARTEN["los"] + 10, np.ones(len(l_)), 12)
    lk = [lint(X[l_[lg == i]], H, 25, breedst=0.022, soepel=10) for i in range(lg.max() + 1)]
    aantal = np.array([(lg == i).sum() for i in range(len(lk))])
    keus = np.argsort(np.abs(aantal - np.median(aantal)), kind="stable")[:2]
    for t, i in enumerate(keus):
        bak_lint(at, ("los", t), lk[i], d, l_[lg == i], 1.15)
    for i, k in enumerate(lk):
        w = l_[lg == i]
        voeg_lint(me, H, k, VAKJES["los"], ("los", i % 2), r.random() < 0.5, np.ones(3), np.bincount(pl[w]).argmax(), 0.0025)
    # kapje: het eerste stuk van elke haar, plat op de huid, zodat er tussen de kaarten geen kale huid blijft
    links = np.flatnonzero((X[:, 0, 0] > 0) & (g >= 0))
    m = 9
    xy = schijf(X[links][:, :m], 1)
    px = 2 * math.radians(108) * 0.080 / VAK["kapje"][2]
    s = np.tile(np.linspace(0, 1, m), (len(links), 1))
    at.teken("kapje", xy, d["straal_punt"][links][:, :m] * 1.1 / px * (1 - 0.7 * s**2), d["kleur_punt"][links][:, :m] * 1.15, s * 0.3, 0.2 + 0.5 * r.random((len(links), 1)) + 0 * s, (links * 0.618034) % 1.0)
    v, f = schil(H, lambda q, n: dicht_haar(q, n), KAPJE, 0.0006, 0.30)
    kant = np.where(v[f][:, :, 0].mean(1) >= 0, 1.0, -1.0)
    me.voeg(v, f, uv_vak("kapje", schijf(v[f], kant[:, None])), E(v - MIDDEN), np.ones(3), 0, np.zeros(len(v)))
    print("   kaarten hoofdhaar", len(k_), "losse", len(lk), "vakken", soort.max() + 1, "strengen per kaart", np.percentile([len(w) for w in wie_], [0, 50, 100]), "breedte mm", np.percentile([k["half"] * 2e3 for k in k_], [0, 50, 100]).round(1), flush=True)
    uit["haar"] = me.klaar()

    # ---- baard
    d = p.lees("strengen_baard")
    X, g, so = d["X"], d["plukje"], d["soort"]
    me = Mesh()
    # Onder de kin hangt de huid voor meer dan de helft aan de hals. Kaarten die star aan head hangen, zouden daar bij elke
    # draai van het hoofd in de hals verdwijnen of loskomen; die plek krijgt er dus geen. De strengen staan er wel.
    vast = (H.kop[H.f[d["tri"]]] * d["bary"]).sum(1) > 0.5
    g = np.where(vast, g, -1)
    lg = np.flatnonzero(g >= 0)
    gem = np.stack([X[g == i].mean(0) if (g == i).any() else np.full(X.shape[1:], 9.0) for i in range(g.max() + 1)])
    echt = np.flatnonzero(gem[:, 0, 0] < 5)
    groep = np.full(len(gem), -1)
    groep[echt] = groepeer(np.concatenate([gem[echt][:, 0], gem[echt][:, -1]], 1), KAARTEN["baard"] + 4, np.bincount(g[lg], minlength=len(gem))[echt], 14)
    k_, wie_ = [], []
    for i in range(groep.max() + 1):
        w = lg[groep[g[lg]] == i]
        k_.append(lint(X[w], H, 13, draai=float(r.normal() * 0.15)))
        wie_.append(w)
    eig = np.array([[k["half"] / 0.003, k["eind"] / 0.008, so[w].mean() * 0.7] for k, w in zip(k_, wie_)])
    soort = groepeer(eig, 8, np.ones(len(eig)), 3)
    toon = []
    for t in range(soort.max() + 1):
        leden = np.flatnonzero(soort == t)
        v = leden[np.linalg.norm(eig[leden] - eig[leden].mean(0), axis=1).argmin()]
        toon.append(d["kleur"][wie_[v]].mean(0))
        bak_lint(at, ("baard", t), k_[v], d, wie_[v], rafel=0.42)
    for i, (k, w) in enumerate(zip(k_, wie_)):
        voeg_lint(me, H, k, VAKJES["baard"], ("baard", soort[i]), r.random() < 0.5, np.clip(d["kleur"][w].mean(0) / toon[soort[i]], 0.7, 1.4), 0, 0.0010)
    # stoppels, en de wortels van de rest van de baard, op een schil over de kaak
    links = np.flatnonzero(X[:, 0, 0] > -0.0005)
    m = X.shape[1]
    kort = np.minimum(1, 0.009 / np.linalg.norm(np.diff(X[links], axis=1), axis=2).sum(1))
    Xk = np.stack([op_streng(X[links], kort * f_) for f_ in np.linspace(0, 1, m)], 1)
    xy = kaakvlak(Xk, 1)
    px = 0.150 / VAK["stoppels"][3]
    s = np.tile(np.linspace(0, 1, m), (len(links), 1))
    at.teken("stoppels", xy, d["straal_punt"][links] * 1.05 / px * (1 - 0.6 * s**2), d["kleur_punt"][links] * 0.9, s, 0.2 + 0.6 * r.random((len(links), 1)) + 0 * s, (links * 0.618034) % 1.0)

    def baardstreek(q, n):
        a, b, c, e, _ = zones_baard(q)
        return np.maximum.reduce([a, b, c, e]) * (q[:, 2] < 1.67) * glad((H.kop - 0.6) / 0.25)

    v, f = schil(H, baardstreek, STOPPELS, 0.0006, 0.04)
    kant = np.where(v[f][:, :, 0].mean(1) >= 0, 1.0, -1.0)
    me.voeg(v, f, uv_vak("stoppels", np.clip(kaakvlak(v[f], kant[:, None]), 0, 1)), H.hoogte(v)[1], np.ones(3), 0, np.zeros(len(v)))
    uit["baard"] = me.klaar()

    # ---- wenkbrauwen: per kant twee schillen, een op de huid en een erboven voor de haren die uitsteken
    d = p.lees("strengen_wenkbrauwen")
    X = d["X"]
    me = Mesh()
    hoog = H.hoogte(X)[0].mean(1)
    for kant in (1, -1):
        w = np.flatnonzero(X[:, 0, 0] * kant > 0)
        lo, hi = X[w].reshape(-1, 3).min(0) - 0.0008, X[w].reshape(-1, 3).max(0) + 0.0008
        xy = np.stack([(X[w][..., 0] - lo[0]) / (hi[0] - lo[0]), (hi[2] - X[w][..., 2]) / (hi[2] - lo[2])], 2)
        px = (hi[0] - lo[0]) / 512
        m = X.shape[1]
        s = np.tile(np.linspace(0, 1, m), (len(w), 1))
        for laag in range(2):
            i = np.flatnonzero((hoog[w] > np.median(hoog[w])) == (laag == 1))
            vak = ("brouw", (0 if kant > 0 else 2) + laag)
            at.teken(vak, xy[i], d["straal_punt"][w[i]] * 0.75 / px, d["kleur_punt"][w[i]] * (0.72 + 0.16 * laag), s[i], 0.2 + 0.6 * r.random((len(i), 1)) + 0 * s[i], (w[i] * 0.618034) % 1.0)
            nx, nz = 12, 4
            gx, gz = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1), indexing="ij")
            # smalle strook langs de wenkbrauw; per kolom de hoogte die de haren daar nodig hebben
            pt = xy[i].reshape(-1, 2)
            zmid = np.array([[np.percentile(pt[np.abs(pt[:, 0] - a) < 0.07, 1], q_) if (np.abs(pt[:, 0] - a) < 0.07).any() else 0.5 for q_ in (0, 100)] for a in np.linspace(0, 1, nx + 1)])
            gz = zmid[:, :1] - 0.02 + (zmid[:, 1:] - zmid[:, :1] + 0.04) * gz
            o = np.stack([lo[0] + gx * (hi[0] - lo[0]), np.full(gx.shape, -0.30), hi[2] - gz * (hi[2] - lo[2])], -1).reshape(-1, 3)
            z = H.straal.scene.run(o.astype(np.float32), np.tile(np.float32([0, 1, 0]), (len(o), 1)), output=1)
            v = o + np.c_[np.zeros(len(o)), np.where(z["primID"] >= 0, z["tfar"], 0.2), np.zeros(len(o))]
            v = H.duw(v, 0.0005 + 0.0022 * laag, 3)
            k = lambda a, b: a * (nz + 1) + b
            f = np.array([t for a in range(nx) for b in range(nz) for t in ((k(a, b), k(a, b + 1), k(a + 1, b)), (k(a + 1, b), k(a, b + 1), k(a + 1, b + 1)))])
            me.voeg(v, f, uv_vak(vak, np.stack([gx, gz], -1).reshape(-1, 2).clip(0, 1))[f], H.hoogte(v)[1], np.ones(3), 0, np.zeros(len(v)))
    uit["wenkbrauwen"] = me.klaar()
    at.kleur[1664:, :1024] *= 0.72  # baard: in de strengen staat een lichtere kleur, die in de haarshader donkerder oogt
    at.kleur[1024:1664, :768] *= 0.66
    at.kleur[1664:, 1024:] *= 0.44  # wenkbrauwen
    grijs = at.kleur @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mate = np.full((ATLAS, ATLAS, 1), GRIJZER, np.float32)
    mate[1664:] = mate[1024:1664, :768] = 0.22  # baard en wenkbrauwen blijven warmer
    at.kleur = np.clip((at.kleur * (1 - mate) + mate * grijs[..., None]) * KLEURWINST, 0, 0.9)
    at.bewaar(p)
    for naam, q in uit.items():
        print("  ", naam, "kaarten:", len(q["f"]), "driehoeken", len(q["v"]), "punten", flush=True)
        np.savez(p.w("kaarten_" + naam + ".npz"), **q)


def op_streng(X, t):
    """Punt op deel t (n,) van elke streng."""
    f = t * (X.shape[1] - 1)
    i = np.minimum(f.astype(int), X.shape[1] - 2)
    a = np.arange(len(X))
    return X[a, i] * (1 - (f - i))[:, None] + X[a, i + 1] * (f - i)[:, None]


# ================================================================ in Blender


def haarmateriaal(naam="LV01_haarstreng"):
    """Principled Hair met de kleur per punt uit het attribuut `kleur`."""
    import bpy

    m = bpy.data.materials.new(naam)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    uit, h, a = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfHairPrincipled"), nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "kleur"
    h.model, h.parametrization = "CHIANG", "COLOR"
    for k, v in (("Roughness", 0.34), ("Radial Roughness", 0.42), ("Coat", 0.0), ("IOR", 1.55), ("Random Roughness", 0.25)):
        h.inputs[k].default_value = v
    i = nt.nodes.new("ShaderNodeHairInfo")
    nt.links.new(i.outputs["Random"], h.inputs["Random"])
    nt.links.new(a.outputs["Color"], h.inputs["Color"])
    nt.links.new(h.outputs[0], uit.inputs["Surface"])
    return m


def maak_strengen(naam, d, mat, coll):
    """Een Curves-object met een veelhoeklijn per streng, geworteld in de UV van MH_huid."""
    import bpy

    m, K = d["X"].shape[:2]
    c = bpy.data.hair_curves.new(NAMEN[naam])
    c.add_curves([K] * m)
    c.set_types(type="POLY")
    c.attributes["position"].data.foreach_set("vector", d["X"].astype(np.float32).ravel())
    zet = lambda n, soort, domein, veld, w: c.attributes.new(n, soort, domein).data.foreach_set(veld, w)
    zet("radius", "FLOAT", "POINT", "value", d["straal_punt"].astype(np.float32).ravel())
    zet("kleur", "FLOAT_COLOR", "POINT", "color", np.concatenate([d["kleur_punt"], np.ones((m, K, 1), np.float32)], 2).ravel())
    zet("surface_uv_coordinate", "FLOAT2", "CURVE", "vector", d["uv"].astype(np.float32).ravel())
    if naam == "haar":
        zet("pluk", "INT", "CURVE", "value", d["pluk"].astype(np.int32))
    c.materials.append(mat)
    c.surface, c.surface_uv_map = bpy.data.objects["MH_huid"], "UVMap"
    o = bpy.data.objects.new(NAMEN[naam], c)
    coll.objects.link(o)
    return o


def opstelling(p, blend, donker=(0.115, 0.08, 0.058)):
    """Zelfde opstelling als samen_geheel.py, met genoeg weerkaatsingen voor licht haar."""
    import types

    import bpy

    oud, R.OBJECTEN = R.OBJECTEN, R.OBJECTEN[:1]
    try:
        sc, neem, _, sk = R.opstelling(types.SimpleNamespace(blend=blend, werk=p.werk, beelden=p.beelden))
    finally:
        R.OBJECTEN = oud
    c = sc.cycles
    c.max_bounces, c.transmission_bounces, c.transparent_max_bounces, c.glossy_bounces, c.diffuse_bounces = 12, 12, 48, 6, 3
    sc.render.threads_mode, c.samples = "AUTO", 24
    sc.cycles_curves.shape = "RIBBONS"
    if donker:  # achter het haar een bruine wand zoals in de referentie; het licht blijft hetzelfde
        nt = sc.world.node_tree
        lp, mix, bg = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value = (*donker, 1)
        for a, b in ((lp.outputs["Is Camera Ray"], mix.inputs[0]), (nt.nodes["Background"].outputs[0], mix.inputs[1]), (bg.outputs[0], mix.inputs[2]), (mix.outputs[0], nt.nodes["World Output"].inputs["Surface"])):
            nt.links.new(a, b)
    sk.animation_data.action = None
    for b in sk.pose.bones:
        b.matrix_basis.identity()
    return sc, neem, sk


def pluk_botten(d):
    """Kop en staart van elk plukbot: van het midden van de wortels langs de pluk. Geeft naam, kop, staart, streek."""
    uit = []
    for i, (streek, _) in enumerate(pluk_kernen()):
        X = d["X"][(d["pluk"] == i + 1) & (d["plukje"] >= 0)]
        kop = X[:, 0].mean(0)
        half = X[:, X.shape[1] // 2].mean(0)
        uit.append((f"LV01_haar_{i + 1:02d}", kop, kop + E(half - kop) * 0.05, streek))
    return uit


def zet_botten(sk, botten):
    """Voegt bladbotten toe onder head. Geeft het grootste verschil in de ruststand van de botten die er al waren."""
    import bpy

    voor = {b.name: (np.array(b.matrix_local), b.parent.name if b.parent else None, b.length) for b in sk.data.bones}
    orde = [b.name for b in sk.data.bones]
    bpy.context.view_layer.objects.active = sk
    bpy.ops.object.mode_set(mode="EDIT")
    for naam, kop, staart, _ in botten:
        b = sk.data.edit_bones.new(naam)
        b.head, b.tail, b.parent, b.use_connect, b.use_deform = kop.tolist(), staart.tolist(), sk.data.edit_bones["head"], False, True
    bpy.ops.object.mode_set(mode="OBJECT")
    ver = max(float(np.abs(np.array(sk.data.bones[n].matrix_local) - v[0]).max()) for n, v in voor.items())
    ouder = all((sk.data.bones[n].parent.name if sk.data.bones[n].parent else None) == v[1] for n, v in voor.items())
    return {"rust_grootste_verschil": ver, "ouders_gelijk": ouder, "volgorde_gelijk": [b.name for b in sk.data.bones if b.name in voor] == orde, "bestaand": len(orde), "toegevoegd": len(sk.data.bones) - len(orde)}


def volg_knopen(naam, sk, botten):
    """Geometry nodes voor de strengen: eerst buigt elke pluk met zijn bot (ten opzichte van head), dan volgt alles de huid."""
    import bpy

    g = bpy.data.node_groups.new(naam, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, V = g.nodes.new, g.links.new
    geo = N("NodeGroupInput").outputs[0]
    if botten:

        def bot(n):
            b = N("GeometryNodeBoneInfo")
            b.inputs["Armature"].default_value, b.inputs["Bone Name"].default_value = sk, n
            om = N("FunctionNodeInvertMatrix")
            V(b.outputs["Rest Pose"], om.inputs[0])
            m = N("FunctionNodeMatrixMultiply")
            V(b.outputs["Pose"], m.inputs[0])
            V(om.outputs[0], m.inputs[1])
            return m.outputs[0]

        weg = N("FunctionNodeInvertMatrix")
        V(bot("head"), weg.inputs[0])
        pos, pluk, w = N("GeometryNodeInputPosition"), N("GeometryNodeInputNamedAttribute"), N("GeometryNodeInputNamedAttribute")
        pluk.data_type, w.data_type = "INT", "FLOAT"
        pluk.inputs["Name"].default_value, w.inputs["Name"].default_value = "pluk", "buig"
        uit = lambda k: next(q for q in k.outputs if q.enabled and q.name == "Attribute")
        for i, (n, *_) in enumerate(botten):
            m, t, mix, ver, zet = N("FunctionNodeMatrixMultiply"), N("FunctionNodeTransformPoint"), N("ShaderNodeMix"), N("FunctionNodeCompare"), N("GeometryNodeSetPosition")
            V(weg.outputs[0], m.inputs[0])
            V(bot(n), m.inputs[1])
            V(pos.outputs[0], t.inputs[0])
            V(m.outputs[0], t.inputs[1])
            mix.data_type = "VECTOR"
            in_ = lambda k, naam: next(q for q in k.inputs if q.enabled and q.name == naam)
            V(uit(w), in_(mix, "Factor"))
            V(pos.outputs[0], in_(mix, "A"))
            V(t.outputs[0], in_(mix, "B"))
            ver.data_type, ver.operation = "INT", "EQUAL"
            V(uit(pluk), in_(ver, "A"))
            in_(ver, "B").default_value = i + 1
            V(geo, zet.inputs["Geometry"])
            V(ver.outputs[0], zet.inputs["Selection"])
            V(next(q for q in mix.outputs if q.enabled), zet.inputs["Position"])
            geo = zet.outputs[0]
    huid, eind = N("GeometryNodeDeformCurvesOnSurface"), N("NodeGroupOutput")
    V(geo, huid.inputs[0])
    V(huid.outputs[0], eind.inputs[0])
    return g


def kaartmateriaal(p):
    import bpy

    m = bpy.data.materials.new("LV01_haarkaart")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    N, V = nt.nodes.new, nt.links.new
    kl, da = N("ShaderNodeTexImage"), N("ShaderNodeTexImage")
    for n, f, ruimte in ((kl, "haar_kleur", "sRGB"), (da, "haar_data", "Non-Color")):
        im = bpy.data.images.load(os.path.join(p.uit, f + ".png"))
        im.name, im.colorspace_settings.name = "LV01_" + f, ruimte
        im.alpha_mode = "CHANNEL_PACKED"
        im.pack()
        n.image = im
    da.label = "R wortel naar punt, G diepte, B nummer van de streng"
    t, mix = N("ShaderNodeVertexColor"), N("ShaderNodeMix")
    t.layer_name = "tint"
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    in_ = lambda naam: next(q for q in mix.inputs if q.enabled and q.name == naam)
    in_("Factor").default_value = 1.0
    V(kl.outputs["Color"], in_("A"))
    V(t.outputs["Color"], in_("B"))
    V(next(q for q in mix.outputs if q.enabled), b.inputs["Base Color"])
    V(kl.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 0.55, 0.35
    # haar laat licht door: een deel van het licht komt van achteren
    uit = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tl, tr, a, b2 = N("ShaderNodeBsdfTranslucent"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeMixShader")
    kleur = next(q for q in mix.outputs if q.enabled)
    V(kleur, tl.inputs["Color"])
    V(kl.outputs["Alpha"], a.inputs[0])
    V(tr.outputs[0], a.inputs[1])
    V(tl.outputs[0], a.inputs[2])
    b2.inputs[0].default_value = 0.35
    V(b.outputs[0], b2.inputs[1])
    V(a.outputs[0], b2.inputs[2])
    V(b2.outputs[0], uit.inputs["Surface"])
    m.use_backface_culling = False
    return m


def maak_kaarten(naam, q, mat, sk, coll, botten):
    import bpy

    me = bpy.data.meshes.new(NAMEN[naam] + "_kaarten")
    me.from_pydata(q["v"].tolist(), [], q["f"].tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", q["uv"].astype(np.float32).ravel())
    c = me.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.c_[q["tint"], np.ones(len(q["v"]))].astype(np.float32).ravel())
    me.color_attributes.active_color = c
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", np.ones(len(q["f"]), bool))
    me.normals_split_custom_set_from_vertices(q["n"].tolist())
    me.validate()
    o = bpy.data.objects.new(me.name, me)
    coll.objects.link(o)
    g = np.round(q["g"] * 4096) / 4096 * (naam == "haar")  # baard en wenkbrauwen hangen star aan head
    groep = {"head": o.vertex_groups.new(name="head")}
    for i, (n, *_) in enumerate(botten if naam == "haar" else []):
        groep[i + 1] = o.vertex_groups.new(name=n)
    for i in range(len(g)):
        if g[i] < 1:
            groep["head"].add([i], 1 - g[i], "REPLACE")
        if g[i] > 0:
            groep[int(q["pluk"][i])].add([i], g[i], "REPLACE")
    o.parent = sk
    mo = o.modifiers.new("Armature", "ARMATURE")
    mo.object = sk
    return o


def stap_bouw(p):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    sc, sk, huid = bpy.context.scene, bpy.data.objects["Armature"], bpy.data.objects["MH_huid"]
    actie = sk.animation_data.action
    d = {n: p.lees("strengen_" + n) for n in NAMEN}
    botten = pluk_botten(d["haar"])
    c = zet_botten(sk, botten)
    print("  botten", c, flush=True)
    mk = lambda n: (lambda q: (sc.collection.children.link(q), q)[1])(bpy.data.collections.new(n))
    streng, kaart, oud = mk("LV01_strengen"), mk("LV01_haarkaarten"), mk("oud")
    huid.add_rest_position_attribute = True  # nodig om de strengen de huid te laten volgen; verandert geen punt
    mat = haarmateriaal()
    vaste, buigt = volg_knopen("LV01_volg_huid", sk, None), volg_knopen("LV01_volg_huid_en_plukken", sk, botten)
    for n in NAMEN:
        o = maak_strengen(n, d[n], mat, streng)
        m, K = d[n]["X"].shape[:2]
        if n == "haar":
            o.data.attributes.new("buig", "FLOAT", "POINT").data.foreach_set("value", np.tile(buig(np.linspace(0, 1, K)), m).astype(np.float32))
        o.parent = sk
        o.modifiers.new("Volg", "NODES").node_group = buigt if n == "haar" else vaste
    km = kaartmateriaal(p)
    for n in NAMEN:
        maak_kaarten(n, p.lees("kaarten_" + n), km, sk, kaart, botten).hide_render = True
    v = bpy.data.objects["LV01_T_haar_voorlopig"]
    for q in list(v.users_collection):
        q.objects.unlink(v)
    oud.objects.link(v)
    v.hide_render = v.hide_viewport = True
    oud.hide_render = oud.hide_viewport = True
    sk.animation_data.action = actie
    bpy.context.view_layer.update()
    tijdelijk = p.w("personage_haar_v1.blend")
    bpy.ops.wm.save_as_mainfile(filepath=tijdelijk, compress=True)
    p.cijfers(botten={**c, "plukbotten": {n: {"streek": s, "kop": k.round(4).tolist(), "staart": t.round(4).tolist(), "strengen": int((d["haar"]["pluk"] == i + 1).sum())} for i, (n, k, t, s) in enumerate(botten)}})


def zichtbaar(wat):
    """Toont strengen, kaarten, het oude haar of niets in de render."""
    import bpy

    for n in NAMEN.values():
        bpy.data.objects[n].hide_render = wat != "strengen"
        bpy.data.objects[n + "_kaarten"].hide_render = wat != "kaarten"
    bpy.data.collections["oud"].hide_render = bpy.data.objects["LV01_T_haar_voorlopig"].hide_render = wat != "oud"


KANTEN = (("voren", 0), ("driekwart", -42), ("opzij", -90), ("achter", 180))


def stap_kijk2(p, wat=("kaarten",)):
    """Alleen om te proberen: strengen naast kaarten uit de gemaakte blend."""
    from samen_arm import paneel

    sc, neem, sk = opstelling(p, p.w("personage_haar_v1.blend"))
    rijen = []
    for w in wat:
        zichtbaar(w)
        rijen.append([neem((0, -0.02, 1.67), 0.165, a, 0, True, 560, 560) for _, a in KANTEN])
    paneel(rijen, [[w + ", " + n for n, _ in KANTEN] for w in wat], p.w("kijk_kaarten.jpg"))


def stap_kijk(p, wat=("rondom",)):
    """Alleen om te proberen: de strengen op het bronbestand, zonder iets te bewaren."""
    import bpy
    from samen_arm import paneel

    sc, neem, sk = opstelling(p, p.bron)
    bpy.data.objects["LV01_T_haar_voorlopig"].hide_render = True
    mat = haarmateriaal()
    for naam in NAMEN:
        maak_strengen(naam, p.lees("strengen_" + naam), mat, sc.collection)
    if "rondom" in wat:
        paneel([[neem((0, -0.02, 1.67), 0.165, a, 0, True, 560, 560) for _, a in KANTEN[:2]], [neem((0, -0.02, 1.67), 0.165, a, 0, True, 560, 560) for _, a in KANTEN[2:]]], [["voren", "driekwart"], ["opzij", "achter"]], p.w("kijk_rondom.jpg"))
    if "dicht" in wat:
        sc.cycles.samples = 48
        paneel([[neem((-0.02, 0.0, 1.69), 0.125, a, 5, True, 900, 900) for a in (-75, 15)]], [["zij", "voor"]], p.w("kijk_dicht.jpg"))
    if "boven" in wat:
        paneel([[neem((0, -0.02, 1.70), 0.15, a, e, True, 700, 700) for a, e in ((0, 88), (90, 0))]], [["boven", "links"]], p.w("kijk_boven.jpg"))
    if "gezicht" in wat:
        paneel([[neem((0, -0.1, 1.635), 0.09, a, 0, True, 700, 700) for a in (0, -50)]], [["voren", "schuin"]], p.w("kijk_gezicht.jpg"))


# ================================================================ stappen


def stap_abc(p):
    """De strengen als Alembic. In het bestand staat (100 x, -100 y, 100 z): centimeters, met de assen van een skeletal mesh in
    Unreal (Z omhoog, gezicht naar +Y). Blender draait bij het schrijven zelf naar Y omhoog; dat is hier vooraf teruggedraaid."""
    import shutil

    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    alle = {}
    for n in NAMEN:
        d = p.lees("strengen_" + n)
        X = d["X"] * 100
        m, K = X.shape[:2]
        c = bpy.data.hair_curves.new(NAMEN[n])
        c.add_curves([K] * m)
        c.set_types(type="POLY")
        c.attributes["position"].data.foreach_set("vector", np.stack([X[..., 0], -X[..., 2], -X[..., 1]], -1).astype(np.float32).ravel())
        c.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", (d["straal_punt"] * 100).ravel())
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(NAMEN[n], c))
        alle[n] = (m, K, X, d["straal_punt"])
    f = p.w("haar_strengen.abc")
    bpy.ops.wm.alembic_export(filepath=f, start=1, end=1, export_hair=True, export_particles=False, global_scale=1.0, as_background_job=False)
    # nakijken: staat de lijst punten letterlijk zo in het bestand, en leest Blender hem met breedte terug?
    ruw, c = open(f, "rb").read(), {}
    for n, (m, K, X, st) in alle.items():
        c[n] = {"punten_letterlijk_in_bestand": (X * np.array([1, -1, 1])).astype(np.float32)[: min(m, 200)].tobytes() in ruw}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.alembic_import(filepath=f, as_background_job=False)
    for o in bpy.data.objects:
        n = next((k for k, v in NAMEN.items() if v in (o.name, o.parent.name if o.parent else "")), None)
        if n and o.type in ("CURVES", "CURVE"):
            r = L._haal(o.data.attributes["radius"].data, "value", 1, np.float32) if o.type == "CURVES" and "radius" in o.data.attributes else np.zeros(1)
            c[n].update(strengen_teruggelezen=len(o.data.curves), straal_teruggelezen_grootste_verschil_cm=float(np.abs(r - (alle[n][3] * 100).ravel()).max()) if len(r) > 1 else None)
    shutil.copyfile(f, os.path.join(p.uit, "haar_strengen.abc"))
    print("  abc", os.path.getsize(f) // 1000000, "MB", c, flush=True)
    p.cijfers(alembic={"assen": "x, -y, z in cm (Unreal, Z omhoog, gezicht naar +Y)", "in_unreal_getest": False, **c})


# ================================================================ meten


def afdruk():
    """Van elk bestaand object de punten, vlakken, UV's en gewichten als controlegetal, en van elk bot de ruststand."""
    import hashlib

    import bpy

    uit = {}
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith("LV01_haar") or o.name.startswith("LV01_baard") or o.name.startswith("LV01_wenkb"):
            continue
        me, h = o.data, {}
        som = lambda a: hashlib.sha1(np.ascontiguousarray(a).tobytes()).hexdigest()
        h["punten"] = som(L._haal(me.vertices, "co", 3, np.float32))
        h["vlakken"] = som(L._haal(me.loops, "vertex_index", 1, np.int32))
        h["uv"] = som(np.concatenate([L._haal(u.data, "uv", 2, np.float32) for u in me.uv_layers])) if me.uv_layers else ""
        h["plaats"] = som(np.array(o.matrix_world, np.float32))
        w = hashlib.sha1("|".join(g.name for g in o.vertex_groups).encode())
        if o.vertex_groups:
            w.update(np.array([(q.group, q.weight) for v_ in me.vertices for q in v_.groups], np.float32).tobytes())
        h["gewichten"] = w.hexdigest()
        uit[o.name] = h
    sk = bpy.data.objects["Armature"]
    return uit, {b.name: (np.array(b.matrix_local), b.parent.name if b.parent else None) for b in sk.data.bones}


class Diep:
    """Hoe diep liggen punten in het hoofd, het lichaam met kleren, of de arm? Voor elke stand opnieuw."""

    def __init__(self, p):
        r = np.random.default_rng(3)
        self.m = {}
        for naam, n in (("huid", 900000), ("lijf", 700000), ("arm", 300000)):
            d = p.lees(naam)
            f = d["f"]
            opp = np.linalg.norm(L.vlaknormaal(d["v"], f), axis=1)
            opp = opp * (d["v"][f][:, :, 2].max(1) > (1.40 if naam != "huid" else 0))
            self.m[naam] = (d["v"], f, d["bot"].astype(int), d["gew"], r.choice(len(f), n, p=opp / opp.sum()), Huid._bary(r, n))

    def stand(self, D):
        from scipy.spatial import cKDTree

        self.nu = {}
        for naam, (v, f, b, g, k, w) in self.m.items():
            x = R.vervorm(v, b, g, D) if D is not None else v
            nr = L.vlaknormaal(x, f)
            self.nu[naam] = (cKDTree((x[f[k]] * w[:, :, None]).sum(1)), E(nr[k]), L.Straal(x, f), nr)

    def meet(self, q):
        """Diepte per punt (0 = erbuiten) en waarin."""
        diep, waar = np.zeros(len(q)), np.full(len(q), "", dtype="U5")
        for naam, (kd, n, st, nr) in self.nu.items():
            a, i = kd.query(q, workers=-1)
            h = ((q - kd.data[i]) * n[i]).sum(1)
            m = np.flatnonzero((h < -0.0003) & (a < 0.06))
            m = m[st.binnenin(q[m], nr)] if len(m) else m
            d = np.zeros(len(q))
            d[m] = np.minimum(a[m], np.maximum(-h[m], 0) + 0.0005)
            waar[d > diep] = naam
            diep = np.maximum(diep, d)
        return diep, waar


def kort(diep, waar, grens):
    m = diep > grens
    return {"punten": int(m.sum()), "diepst_mm": round(float(diep.max() * 1e3), 1), **({"in": {w: int((waar[m] == w).sum()) for w in np.unique(waar[m])}} if m.any() else {})}


def pluk_draai(K, naam, as_, graden):
    """Matrix van een plukbot dat `graden` om zijn eigen as x of z draait, met het hoofd in rust."""
    M = K[naam][0]
    q = np.eye(4)
    q[:3, :3] = R.rot({"x": (1, 0, 0), "z": (0, 0, 1)}[as_], graden)
    return M @ q @ np.linalg.inv(M)


OOG, MOND = 1.677, 1.605
# referentie: bestand, oog en mond (beeldpunten van boven), beeldpunt van het midden van het vak, zie samen_geheel voor de hoeken
REFVAK = {"voren": ("referenties-23dec/LV01-voor.png", 517, 126, 1.22e-3), "driekwart": ("referenties-met-schort/Right-Front.png", 520, 117, 1.15e-3), "opzij": ("referenties-23dec/LV01-zij.png", 507, 139.6, 1.21e-3), "achter": ("referenties-23dec/LV01-achter.png", 511, 136, 1.21e-3)}  # fmt: skip


def breedtes(im, wit, mid, oog, schaal, half=0.19):
    """Breedte van alles wat afsteekt tegen de achtergrond, op drie hoogtes: buitenste haar en de dichte massa."""
    vol = np.abs(im - wit).max(2) > 0.10
    uit = {}
    for naam, z in (("voorhoofd_1.74", 1.74), ("oog_1.677", OOG), ("mond_1.605", MOND)):
        y = oog + (OOG - z) / schaal
        b = vol[int(round(y - 0.008 / schaal)) : int(round(y + 0.008 / schaal)) + 1, max(0, int(mid - half / schaal)) : int(mid + half / schaal)].mean(0)
        o, m = np.flatnonzero(b > 0), np.flatnonzero(b > 0.6)
        uit[naam] = {"buitenste_haar_mm": round(float((o[-1] - o[0] + 1) * schaal * 1e3)), "dichte_massa_mm": round(float((m[-1] - m[0] + 1) * schaal * 1e3))}
    return uit


def stap_meten(p):
    import bpy
    from PIL import Image

    uit = {}
    bpy.ops.wm.open_mainfile(filepath=p.bron)
    oud, botten0 = afdruk()
    bpy.ops.wm.open_mainfile(filepath=p.w("personage_haar_v1.blend"))
    nieuw, botten1 = afdruk()
    anders = {n: [k for k in h if nieuw.get(n, {}).get(k) != h[k]] for n, h in oud.items()}
    ver = max(float(np.abs(botten1[n][0] - m).max()) for n, (m, _) in botten0.items())
    uit["onveranderd"] = {"meshes": len(oud), "meshes_die_verschillen": {n: a for n, a in anders.items() if a}, "gecontroleerd": "punten, vlakken, UV, plaats, gewichten per punt", "botten": len(botten0), "botten_ouder_gelijk": all(botten1[n][1] == o for n, (_, o) in botten0.items()),
                          "botten_volgorde_gelijk": [n for n in botten1 if n in botten0] == list(botten0), "botten_rust_grootste_verschil": ver, "toegevoegde_botten": [n for n in botten1 if n not in botten0]}  # fmt: skip
    print("  onveranderd", {k: v for k, v in uit["onveranderd"].items() if k != "toegevoegde_botten"}, flush=True)

    Kp = p.lees("skelet")
    namen, D = Kp["namen"].tolist(), Kp["D"]
    diep = Diep(p)
    diep.stand(None)
    hv, hf = diep.m["huid"][:2]
    dichtst = L.bol(hv, hf)
    # ijking van de meting: punten die we zelf 2 mm onder (en boven) de buitenste huid zetten; hoeveel vindt ze er?
    H = Huid(p)
    r = np.random.default_rng(5)
    q, nn, _, _ = kies(r, H, lambda q, n: dicht_haar(q, n) + (zones_baard(q)[3] > 0.2), 5000)
    uit["ijking"] = {"2_mm_eronder_gevonden": round(float((diep.meet(q - 0.002 * nn)[0] > 0.001).mean()), 4), "2_mm_erboven_gevonden": round(float((diep.meet(q + 0.002 * nn)[0] > 0.0005).mean()), 4)}
    print("   ijking", uit["ijking"], flush=True)
    uit["strengen"] = {}
    for n, naam in NAMEN.items():
        c = bpy.data.objects[naam].data
        X = L._haal(c.attributes["position"].data, "vector", 3, np.float32).astype(float)
        K = len(X) // len(c.curves)
        X = X.reshape(-1, K, 3)
        lang = np.linalg.norm(np.diff(X, axis=1), axis=2).sum(1) * 1e3
        a = dichtst(X[:, 0])[2] * 1e3
        d, w = diep.meet(X.reshape(-1, 3))
        uit["strengen"][naam] = {"strengen": len(X), "punten": int(X.shape[0] * K), "lengte_mm_1_50_99": np.percentile(lang, [1, 50, 99]).round(1).tolist(), "wortel_tot_huid_grootste_mm": round(float(a.max()), 4), "dieper_dan_0.5_mm": kort(d, w, 0.0005)}
        print("  ", naam, uit["strengen"][naam], flush=True)
    c = bpy.data.objects[NAMEN["haar"]].data
    uit["strengen"][NAMEN["haar"]]["strengen_per_pluk"] = np.bincount(L._haal(c.attributes["pluk"].data, "value", 1, np.int32), minlength=13)[1:].tolist()

    # ---- kaarten
    kaart, alle = {}, namen + [n for n in botten1 if n not in botten0]
    uit["kaarten"] = {}
    from samen_arm import gewichten_van

    for n, naam in NAMEN.items():
        o = bpy.data.objects[naam + "_kaarten"]
        q = L._haal(o.data.vertices, "co", 3, np.float32).astype(float)
        b, g = gewichten_van(o, alle)
        kaart[n] = (q, b, g)
        d, w = diep.meet(q)
        f = L._haal(o.data.loops, "vertex_index", 1, np.int32).reshape(-1, 3)
        w4 = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4], [1, 1, 0], [0, 1, 1], [1, 0, 1]], float)
        vlak = ((w4 / w4.sum(1, keepdims=True))[None, :, :, None] * q[f][:, None]).sum(2).reshape(-1, 3)
        uit["kaarten"][o.name] = {"tussen_de_punten_dieper_dan_0.5_mm": {"proefplekken": len(vlak), **kort(*diep.meet(vlak), 0.0005)}, "driehoeken": len(o.data.polygons), "punten": len(q), "dieper_dan_0.5_mm": kort(d, w, 0.0005), "botten_per_punt_meest": int((g > 0).sum(1).max()), "som_gewichten_1": bool(np.abs(g.sum(1) - 1).max() < 1e-4)}
        print("  ", o.name, uit["kaarten"][o.name], flush=True)
    im = bpy.data.images["LV01_haar_kleur"]
    uit["atlas"] = {"beeldpunten": list(im.size), "bestanden": {f: os.path.getsize(os.path.join(p.uit, f)) for f in ("haar_kleur.png", "haar_data.png")}, "deel_met_alfa_boven_0.05": round(float((np.asarray(Image.open(os.path.join(p.uit, "haar_kleur.png")))[..., 3] > 13).mean()), 3)}

    # elk plukbot 15 graden om twee assen, beide kanten op
    plukbot = [n for n in alle if n not in namen]
    q, b, g = kaart["haar"]
    van = np.array([alle.index(n) for n in plukbot])
    uit["pluk_15_graden"] = {}
    rust = diep.meet(q)[0]
    for as_ in "xz":
        for graden in (15, -15):
            Dp = np.tile(np.eye(4), (len(alle), 1, 1))
            for n in plukbot:
                Dp[alle.index(n)] = pluk_draai(botten1, n, as_, graden)
            d, w = diep.meet(R.vervorm(q, b, g, Dp))
            for n, i in zip(plukbot, van):
                m = ((b == i) & (g > 0)).any(1)
                uit["pluk_15_graden"].setdefault(n, {})[f"{as_}{graden:+d}"] = kort(d[m], w[m], 0.001)
    print("   pluk 15 graden", {n: [v["punten"] for v in k.values()] for n, k in uit["pluk_15_graden"].items()}, flush=True)

    # standen: de plukbotten bewegen star mee met head
    uit["standen"] = {}
    h = namen.index("head")
    for naam, Ds in zip(Kp["standen"].tolist(), D):
        Da = np.concatenate([Ds, np.tile(Ds[h], (len(plukbot), 1, 1))])
        diep.stand(Ds)
        uit["standen"][naam] = {"van": {}}
        for n in NAMEN:
            q, b, g = kaart[n]
            d, w = diep.meet(R.vervorm(q, b, g, Da))
            uit["standen"][naam][n] = kort(d, w, 0.001)
            uit["standen"][naam]["van"][n] = len(q)
        print("   stand", naam, {n: uit["standen"][naam][n] for n in NAMEN}, flush=True)
    # volgt wat er in de blend staat die rekensom? Een stand en een gedraaide pluk door Blender zelf laten uitrekenen.
    sk = bpy.data.objects["Armature"]
    for k_ in NAMEN.values():
        bpy.data.objects[k_ + "_kaarten"].hide_render = False
    sk.animation_data.action = bpy.data.actions["ST_stoot_links"]
    bpy.context.scene.frame_set(1)
    sk.pose.bones[plukbot[1]].rotation_mode = "QUATERNION"
    sk.pose.bones[plukbot[1]].rotation_quaternion = (math.cos(math.radians(7.5)), math.sin(math.radians(7.5)), 0, 0)
    bpy.context.view_layer.update()
    Db = np.array([np.array(sk.pose.bones[n].matrix) @ np.linalg.inv(botten1[n][0]) for n in alle])
    dg = bpy.context.evaluated_depsgraph_get()
    e = bpy.data.objects["LV01_haar_kaarten"].evaluated_get(dg)
    q, b, g = kaart["haar"]
    verschil = np.linalg.norm(L._haal(e.data.vertices, "co", 3, np.float32) - R.vervorm(q, b, g, Db), axis=1).max()
    c = bpy.data.objects["LV01_haar"]
    X = L._haal(c.data.attributes["position"].data, "vector", 3, np.float32).astype(float)
    K = len(X) // len(c.data.curves)
    Y = L._haal(c.evaluated_get(dg).data.attributes["position"].data, "vector", 3, np.float32).astype(float)
    hx = R.vervorm(hv, diep.m["huid"][2], diep.m["huid"][3], Db)
    wortel = L.bol(hx, hf)(Y[::K])[2].max()
    pl = L._haal(c.data.attributes["pluk"].data, "value", 1, np.int32)
    star = lambda i: np.linalg.norm(Y.reshape(-1, K, 3)[:, -1] - (X.reshape(-1, K, 3)[:, -1] @ Db[h, :3, :3].T + Db[h, :3, 3]), axis=1)[pl == i]
    uit["volgt_in_blend"] = {"stand": "ST_stoot_links met " + plukbot[1] + " 15 graden", "kaarten_blender_tegen_rekensom_mm": round(float(verschil * 1e3), 4), "wortels_van_strengen_tot_bewogen_huid_mm": round(float(wortel * 1e3), 3),
                             "punten_van_gedraaide_pluk_mediaan_mm_verplaatst": round(float(np.median(star(2)) * 1e3), 1), "zelfde_andere_pluk": round(float(np.median(star(3)) * 1e3), 1)}  # fmt: skip
    print("  ", uit["volgt_in_blend"], flush=True)

    # ---- omtrek tegen de referentie op wit, op dezelfde schaal (mm per beeldpunt van de referentie)
    sc, neem, sk = opstelling(p, p.w("personage_haar_v1.blend"), donker=(1, 1, 1))
    uit["omtrek"] = {}
    for naam, bestand, mid, oog, az in (("voren", "Front.png", 512, 111, 0), ("opzij", "Right.png", None, 107, -90)):
        a = np.asarray(Image.open(os.path.join(REFS, "referenties-zonder-schort", bestand)).convert("RGB")) / 255.0
        y = np.flatnonzero((a.min(2) < 0.85).sum(1) > 6)
        schaal = 1.80 / (y[-1] - y[0])  # het hele figuur is even groot als het onze
        c = {"referentie": breedtes(a, a[3, 3], mid or 512, oog, schaal, 0.19 if mid else 0.25), "mm_per_beeldpunt": round(schaal * 1e3, 3)}
        for wat in ("strengen", "kaarten"):
            zichtbaar(wat)
            n = int(round(0.5 / schaal))
            im = neem((0, -0.02, OOG), 0.25, az, 0, True, 3 * n, 3 * n).reshape(n, 3, n, 3, 3).mean((1, 3))
            c[wat] = breedtes(im, im[2, 2], n / 2, n / 2, schaal, 0.19 if mid else 0.25)
        uit["omtrek"][naam] = c
        print("   omtrek", naam, json.dumps(c), flush=True)
    p.cijfers(**uit)


# ================================================================ beelden


def refhoofd(naam, n, half):
    from PIL import Image

    f, x, oog, schaal = REFVAK[naam]
    im = Image.open(REFS + f).convert("RGB")
    r = half / schaal
    y = oog + (OOG - 1.67) / schaal
    vak = Image.new("RGB", (int(2 * r), int(2 * r)), im.getpixel((3, 3)))
    vak.paste(im, (int(r - x), int(r - y)))
    return np.asarray(vak.resize((n, n), Image.LANCZOS)) / 255.0


def refgezicht(x, z, half, b, h):
    """Uitsnede uit LV01-gezicht.png, op maat van het hoofd (0,27 mm per beeldpunt)."""
    from PIL import Image

    im, s = Image.open(REFS + "referenties-23dec/LV01-gezicht.png").convert("RGB"), 0.27e-3
    px, py, r = 543 + x / s, 507 + (OOG - z) / s, half / s
    return np.asarray(im.crop((int(px - r), int(py - r * h / b), int(px + r), int(py + r * h / b))).resize((b, h), Image.LANCZOS)) / 255.0


def stap_beelden(p, wat=("haar", "baard", "kaarten", "plukken", "oud", "heel")):
    import bpy
    from samen_arm import paneel

    blend = p.w("personage_haar_v1.blend")
    bewaar = lambda rijen, titels, naam: paneel(rijen, titels, os.path.join(p.beelden, naam + ".jpg"))
    M, H_ = (0, -0.02, 1.67), 0.165
    sc, neem, sk = opstelling(p, blend)
    n = 700
    rond = lambda: [neem(M, H_, a, 0, True, n, n) for _, a in KANTEN]
    if {"haar", "kaarten"} & set(wat):
        sc.cycles.samples = int(os.environ.get("HAAR_SPP", 48))
        zichtbaar("strengen")
        st = rond()
        bewaar([st, [refhoofd(k, n, H_) for k, _ in KANTEN]], [["strengen, " + k for k, _ in KANTEN], ["referentie " + k for k, _ in KANTEN]], "haar_naast_referentie")
        if "kaarten" in wat:
            zichtbaar("kaarten")
            bewaar([st, rond()], [["strengen, " + k for k, _ in KANTEN], ["kaarten, " + k for k, _ in KANTEN]], "kaarten_naast_strengen")
    if "baard" in wat:
        sc.cycles.samples = int(os.environ.get("HAAR_SPP", 40))
        kijk = (("sik en snor", 0.0, 1.592, 0.052), ("wenkbrauwen", 0.0, 1.690, 0.070), ("stoppels op de kaak", -0.050, 1.605, 0.040))
        beeld = {}
        for w in ("strengen", "kaarten"):
            zichtbaar(w)
            for t, x, z, half in kijk:
                beeld[w, t] = neem((x, -0.1, z), half, 0, 0, True, 760, 600)
            beeld[w, "schuin"] = neem((-0.03, -0.08, 1.592), 0.058, -50, 0, True, 760, 600)
        from PIL import Image

        r3 = Image.open(REFS + REFVAK["driekwart"][0]).convert("RGB")
        _, x, oog, s = REFVAK["driekwart"]
        px, py = x + 0.045 / s, oog + (OOG - 1.592) / s
        ref3 = np.asarray(r3.crop((int(px - 0.058 / s), int(py - 0.046 / s), int(px + 0.058 / s), int(py + 0.046 / s))).resize((760, 600), Image.LANCZOS)) / 255.0
        rijen = [[beeld["strengen", t], beeld["kaarten", t], refgezicht(x, z, half, 760, 600)] for t, x, z, half in kijk] + [[beeld["strengen", "schuin"], beeld["kaarten", "schuin"], ref3]]
        bewaar(rijen, [[f"{t}, {w}" for w in ("strengen", "kaarten", "referentie")] for t in [k[0] for k in kijk] + ["schuin"]], "baard_wenkbrauwen_dichtbij")
    if "oud" in wat:
        sc.cycles.samples = int(os.environ.get("HAAR_SPP", 40))
        rij = {}
        for w in ("oud", "strengen"):
            zichtbaar(w)
            bpy.data.collections["oud"].hide_viewport = bpy.data.objects["LV01_T_haar_voorlopig"].hide_viewport = w != "oud"
            rij[w] = [neem(M, H_, a, 0, True, n, n) for a in (0, -90)]
        bewaar([[rij["oud"][0], rij["strengen"][0], rij["oud"][1], rij["strengen"][1]]], [["oud, voren", "nieuw, voren", "oud, opzij", "nieuw, opzij"]], "oud_naast_nieuw")
    if "plukken" in wat:
        import colorsys

        sc.cycles.samples = int(os.environ.get("HAAR_SPP", 32))
        bot = [b.name for b in sk.data.bones if b.name.startswith("LV01_haar_")]
        volle = [colorsys.hsv_to_rgb((i * 0.38) % 1.0, 0.85, 0.75 if i % 2 else 0.45) for i in range(len(bot))]
        zichtbaar("kaarten")
        zwaai = []
        for as_, g in ((None, 0), ("x", 15), ("x", -15), ("z", 15)):
            for b in bot:
                q = sk.pose.bones[b]
                q.rotation_mode = "XYZ"
                q.rotation_euler = [math.radians(g) if a == as_ else 0 for a in "xyz"]
            bpy.context.view_layer.update()
            zwaai.append([neem(M, H_, a, 0, True, 620, 620) for a in (-42, 180)])
        for b in bot:
            sk.pose.bones[b].rotation_euler = (0, 0, 0)
        o = bpy.data.objects["LV01_haar"]
        pl = L._haal(o.data.attributes["pluk"].data, "value", 1, np.int32)
        K = len(o.data.points) // len(pl)
        o.data.attributes["kleur"].data.foreach_set("color", np.repeat(np.c_[np.array(volle)[pl - 1], np.ones(len(pl))], K, 0).astype(np.float32).ravel())
        o.data.update_tag()
        for i, b in enumerate(bot):  # de botten als dunne staafjes, met een gat erdoorheen te zien
            B = sk.data.bones[b]
            k, t = np.array(B.head_local), np.array(B.tail_local)
            me = bpy.data.meshes.new(b)
            z = E(t - k)
            x = E(np.cross(z, [0.3, 0.5, 0.8]))
            y = np.cross(z, x)
            ring = [math.cos(a) * x + math.sin(a) * y for a in np.arange(8) * math.pi / 4]
            punten = [k] + [k + 0.010 * z + 0.0028 * r_ for r_ in ring] + [k + 0.075 * z]
            vl = [(0, 1 + (j + 1) % 8, 1 + j) for j in range(8)] + [(9, 1 + j, 1 + (j + 1) % 8) for j in range(8)]
            me.from_pydata([q.tolist() for q in punten], [], vl)
            mt = bpy.data.materials.new(b)
            mt.use_nodes = True
            nt = mt.node_tree
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs[0].default_value = (*[0.35 + 0.65 * c for c in volle[i]], 1)
            nt.links.new(em.outputs[0], next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL").inputs["Surface"])
            me.materials.append(mt)
            sc.collection.objects.link(bpy.data.objects.new("staaf_" + b, me))
        zichtbaar("strengen")
        vals = [neem(M, H_, a, e, True, 620, 620) for a, e in ((0, 0), (-90, 0), (180, 0), (180, 60))]
        bewaar([vals, [z[0] for z in zwaai], [z[1] for z in zwaai]],
               [["plukken met hun bot, voren", "opzij", "achter", "achter van boven"]] + [[f"kaarten, {k}, {w}" for w in ("rust", "alle plukken +15 om x", "-15 om x", "+15 om z")] for k in ("driekwart", "achter")], "plukken")  # fmt: skip
    if "heel" in wat:
        sc, neem, sk = opstelling(p, blend, donker=None)
        sc.cycles.samples = int(os.environ.get("HAAR_SPP", 40))
        rij = []
        for w in ("strengen", "kaarten"):
            zichtbaar(w)
            rij += [neem((0, 0, 0.92), 0.95, a, 2, True, 836, 1100) for a in (0, -42)]
        bewaar([rij], [["strengen, voren", "strengen, driekwart", "kaarten, voren", "kaarten, driekwart"]], "heel_personage")


def stap_bewaar(p):
    """Zet de blend in de uitvoermap en leest de resultaten na tien seconden terug."""
    import hashlib
    import shutil
    import time

    shutil.copyfile(p.w("personage_haar_v1.blend"), p.blend)
    time.sleep(10)
    som = lambda f: hashlib.sha1(open(f, "rb").read()).hexdigest()
    print("  blend teruggelezen, gelijk:", som(p.w("personage_haar_v1.blend")) == som(p.blend), flush=True)


STAPPEN = {"haal": stap_haal, "groei": stap_groei, "kaarten": stap_kaarten, "bouw": stap_bouw, "abc": stap_abc, "meten": stap_meten, "beelden": stap_beelden, "bewaar": stap_bewaar, "kijk": stap_kijk, "kijk2": stap_kijk2}


def main(argv):
    import time

    argv, werk = list(argv), None
    if "--werk" in argv:
        i = argv.index("--werk")
        werk = argv[i + 1]
        del argv[i : i + 2]
    p = Paden(*argv[:2], werk)
    for stap in argv[2:] or [k for k in STAPPEN if not k.startswith("kijk")]:
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        t = time.time()
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))
        if not stap.startswith("kijk"):
            f = os.path.join(p.uit, "cijfers.json")
            oud = json.load(open(f)).get("duur_s", {}) if os.path.exists(f) else {}
            p.cijfers(duur_s={**oud, stap + (":" + wat if wat else ""): round(time.time() - t)})


if __name__ == "__main__":
    main(sys.argv[1:])
