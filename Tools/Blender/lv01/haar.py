"""Maakt het haar, de baard en de wenkbrauwen van LV 01: strengen voor de cutscenes en haarkaarten voor het spel.

Gebruik: python haar.py <personage_v3.blend> <uitvoermap> [--werk <map>] [--naam <bestandsnaam>] [--kopie <netwerkmap>] [stap ...]    zonder stap: alles
De tussenbestanden staan in <uitvoermap>/werk; is de uitvoermap een netwerkmap, zet ze dan met --werk op een gewone schijf.

  haal      hoofd, lichaam, kleren, skelet en standen uit de blend lezen
  groei     strengen laten groeien (strengen.npz): wortels op de huid, geleidestrengen, plukjes, losse haren
  kaarten   kaarten en atlas uit dezelfde strengen (kaarten.npz, haar_kleur.png, haar_data.png)
  gewicht   botgewichten van de kaarten, zo dat ze in geen stand in de huid, de kleren of de arm zakken
  bouw      <naam>.blend: curven, kaarten, plukbotten, materialen, het oude haar in de collectie `oud`
  abc       haar_strengen.abc in centimeters en met de assen van Unreal
  meten     cijfers.json, alles teruggelezen uit de blend
  kleur     gemiddelde kleur van strengen tegenover kaarten, in cijfers.json
  vergelijk knikken, hoogte boven de schedel, maat en kleur van de baard, bedekking van de nek, steile lokken: ronde 2 tot 4 en de referentie
  beelden   panelen in <uitvoermap>/beelden; een deel kan met beelden:haar,baard,kaarten,plukken,oud,heel,vorige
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
VORIGE = {"v2": REFS + "haar/v2/", "v3": REFS + "haar/v3/"}  # ronde 2 en 3, alleen om naast te leggen en te meten
ZAAD = 20261225
AS = np.array([0.0, -0.015])  # as van het hoofd in x, y
E = L.eenheid
OMLAAG, ACHTER = np.array([0, 0, -1.0]), np.array([0, 1.0, 0])

N_HAAR, N_ONDER, N_LOS, N_BAARD, N_BROUW = 9400, 3400, 380, 4600, 430  # lokken, korte haren dicht op het hoofd, losse haren, baard, wenkbrauw per kant
LOKKEN = 320  # elke lok is een groep strengen met een gedeelde golf, en krijgt een kaart
PUNTEN = {"haar": 28, "baard": 9, "wenkbrauwen": 8}
NAMEN = {"haar": "LV01_haar", "baard": "LV01_baard", "wenkbrauwen": "LV01_wenkbrauwen"}


class Paden:
    def __init__(self, bron, uit, werk=None, naam="personage_haar_v4"):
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
    """0 midden op de dunne kruin, 1 erbuiten; het verloop is breed, zodat er geen rand te zien is."""
    d = np.sqrt((q[:, 0] / 0.046) ** 2 + ((q[:, 1] - 0.004) / 0.046) ** 2 + (np.minimum(q[:, 2] - 1.770, 0) / 0.060) ** 2)
    return glad((d - 0.45) / 0.75)


def oor(q):
    """1 op de oorschelp."""
    return (np.abs(q[:, 0]) > 0.0655) & (q[:, 1] > -0.045) & (q[:, 1] < 0.010) & (q[:, 2] < 1.7005) & (q[:, 2] > 1.625)


def dicht_haar(q, n):
    z, y, x = q[:, 2], q[:, 1], np.abs(q[:, 0])
    voor = glad((y - haarlijn(z) - 0.004 * np.sin(q[:, 0] * 260) * np.sin(z * 210)) / 0.016)
    onder = np.interp(y, [-0.05, -0.036, -0.030, 0.002, 0.012, 0.03, 0.05], [1.645, 1.650, 1.700, 1.700, 1.640, 1.622, 1.618])
    laag = glad((z - onder) / 0.022)
    brug = 1 + 2.4 * glad((0.055 - x) / 0.02) * glad((-0.035 - y) / 0.015)  # de smalle strook boven het voorhoofd telt zwaarder
    slaap = 1 + 0.9 * glad((x - 0.050) / 0.012) * glad((-0.022 - y) / 0.015)
    nek = 1 + 0.6 * glad((y - 0.010) / 0.02) * glad((1.72 - z) / 0.03)  # achter, onder de kruin: daar schemerde de huid door
    return voor * laag * (0.05 + 0.95 * kaal(q)) * brug * slaap * nek * ~oor(q)


def ruis(r, n, K, golven, sterk):
    """Vloeiende ruis langs de streng, (n, K, 3); golven = (van, tot) aantal golven over de lengte."""
    s = np.linspace(0, 1, K)[None, :, None]
    uit = 0
    for a in (1.0, 0.6, 0.35):
        uit = uit + a * r.normal(size=(n, 1, 3)) * np.sin(2 * np.pi * (r.uniform(*golven, (n, 1, 3)) / a * s + r.random((n, 1, 3))))
    return uit * sterk


def loop(r, H, q, n, lang, los, buiten, wild=0.0):
    """Laat strengen groeien vanaf de wortels q. los = 0 (lok) tot 1 (losse haar); buiten = 0 (onderlaag, dicht op het hoofd) tot 1;
    wild = 0 tot 1, hoe eigenzinnig een lok is: eigen richting, verder van het hoofd, punt die omkrult."""
    from scipy.spatial import cKDTree

    K, m = PUNTEN["haar"], len(q)
    x, y, z = q.T
    wild = np.broadcast_to(np.asarray(wild, float), m)
    rad = E(np.c_[x - AS[0], y - AS[1], np.zeros(m)])
    boven = glad((z - 1.735) / 0.025) * glad((0.010 - y) / 0.03)  # boven het voorhoofd en op de kruin
    achter = glad((y - 0.000) / 0.030)
    zij = np.sign(x - 0.008) * glad(np.abs(x - 0.008) / 0.030)  # de scheiding ligt iets links van het midden
    # kamrichting aan de wortel, in het raakvlak: bovenop naar achteren, opzij schuin naar achteren, achter naar beneden
    kam = boven[:, None] * np.c_[0.62 * zij, np.full(m, 0.80), np.full(m, 0.25)]
    kam += (1 - boven)[:, None] * ((1 - achter)[:, None] * np.array([0, 0.90, -0.38]) + achter[:, None] * np.array([0, 0.10, -1.0]))
    # buren delen een deel van hun richting; de rest is per lok anders, zodat lokken elkaar kruisen en kieren laten
    kern = q[r.choice(m, min(m, 60), replace=False)]
    b = cKDTree(kern).query(q + r.normal(size=q.shape) * 0.004)[1]
    kam = E(kam + r.normal(size=(60, 3))[b] * 0.14 + r.normal(size=(m, 3)) * (0.17 + 0.15 * los + 0.16 * wild)[:, None])
    kam = E(kam - (kam * n).sum(1, keepdims=True) * n)
    til = np.radians(14 + 22 * buiten + boven * (22 + 6 * buiten) + 6 * achter + 14 * wild + r.normal(size=m) * 8)[:, None]
    d = np.cos(til) * kam + np.sin(til) * n
    # waar het haar verderop heen wil
    neer = 0.72 + 0.22 * achter + r.normal(size=m) * 0.14 - 0.10 * los - 0.34 * wild
    terug = 0.56 * (1 - achter) + 0.20 + r.normal(size=m) * (0.10 + 0.12 * buiten) + 0.16 * achter * glad((1.71 - z) / 0.04)
    uitw = 0.14 + 0.30 * buiten + 0.14 * achter + r.normal(size=60)[b] * 0.08 + r.normal(size=m) * (0.15 + 0.08 * buiten + 0.15 * los) + 0.34 * wild
    doel = E(neer[:, None] * OMLAAG + terug[:, None] * ACHTER + uitw[:, None] * rad)
    ds = lang / (K - 1)
    krom = ruis(r, m, K, (0.3, 0.9), 1.0) * (8 + 9 * los)[:, None, None]  # kromming in 1/m
    tip = (r.normal(size=m) * 15 + 11 * buiten + 6 * los + 16 * wild) * (1 - 0.8 * boven)  # de punten krullen vaker naar buiten dan naar binnen
    X = np.empty((m, K, 3))
    X[:, 0] = q
    s = np.linspace(0, 1, K)
    # zo hoog mag het boven de huid uitwaaieren voor het terugvalt
    hoog = 0.004 + buiten * (0.018 + 0.004 * (1 - boven) + 0.014 * r.random(m)) + 0.010 * glad((1.70 - z) / 0.05) + 0.016 * los * r.random(m) + boven * (0.006 + 0.005 * buiten) + 0.020 * wild
    for k in range(1, K):
        h, hn, _ = H.hoogte(X[:, k - 1])
        d = E(d - (np.clip(ds / 0.012, 0, 1) * glad((h - hoog) / 0.016) * (1 - 0.6 * s[k]))[:, None] * hn)
        t = np.clip(ds / (0.050 + 0.02 * los + 0.018 * boven), 0, 1)[:, None]  # vooraan buigt het haar later om: het staat eerst op
        d = E(d + t * (doel - d) + ds[:, None] * (krom[:, k] * (0.4 + s[k]) + (tip * glad((s[k] - 0.5) / 0.4))[:, None] * (rad + 0.35 * -OMLAAG)))
        X[:, k] = X[:, k - 1] + ds[:, None] * d
        X[:, k] = H.duw(X[:, k], np.minimum(0.0004 + 0.05 * s[k] * lang, 0.0035))
        d = E(X[:, k] - X[:, k - 1])
    return vloei(H, X)


def plat(H, X, hoogst, zacht=0.35, breed=1.0):
    """Drukt bovenop het hoofd alles wat hoger dan `hoogst` boven de huid komt terug: daar liggen de slierten naar achteren."""
    h, n, _ = H.hoogte(X)
    te = np.maximum(h - hoogst, 0) * glad((X[..., 2] - 1.750) / 0.025)
    X = X - 0.85 * te[..., None] * n
    x = X[..., 0]  # en opzij steekt geen lok verder uit dan in de referentie: het breedst bij het oog, smaller bij de mond
    ruim = np.interp(X[..., 2], [1.560, 1.600, 1.640, 1.680, 1.720], [0.084, 0.096, 0.106, 0.114, 0.112]) * np.broadcast_to(breed, len(X))[:, None]  # breed: per lok een eigen grens, anders wordt de omtrek een kom
    X[..., 0] = np.where(np.abs(x) > ruim, np.sign(x) * (ruim + zacht * (np.abs(x) - ruim)), x)
    y = X[..., 1]  # naar achteren net zo
    X[..., 1] = np.where(y > 0.094, 0.094 + (zacht + 0.05) * (y - 0.094), y)
    for _ in range(14):
        X[:, 2:-1] = 0.25 * X[:, 1:-2] + 0.5 * X[:, 2:-1] + 0.25 * X[:, 3:]
    return X


def kort_af(X, laagst):
    """Knipt elke streng af waar hij onder `laagst` (per streng) komt, en verdeelt de punten opnieuw."""
    K = X.shape[1]
    onder = X[..., 2] < np.broadcast_to(laagst, len(X))[:, None]
    eind = np.where(onder.any(1), np.maximum(onder.argmax(1), K // 3), K - 1) / (K - 1)
    return np.stack([op_streng(X, eind * t) for t in np.linspace(0, 1, K)], 1)


def kruin(X):
    """Afstand tot het midden van de kale kruin: 1 op de rand, kleiner erbinnen; ver weg voor alles onder het hoofddeksel."""
    return np.where(X[..., 2] > 1.750, np.hypot(X[..., 0] / 0.040, (X[..., 1] - 0.012) / 0.044), 9.0)


def voor_de_kruin(X, grens):
    """Een lok van boven het voorhoofd stopt boven de rand van de kale kruin, in plaats van er een streep over te trekken."""
    K = X.shape[1]
    raak = kruin(X) < np.broadcast_to(grens, len(X))[:, None]
    raak[:, : K // 4] = False
    eind = np.where(raak.any(1), np.maximum(raak.argmax(1), K // 3), K - 1) / (K - 1)
    return np.stack([op_streng(X, eind * t) for t in np.linspace(0, 1, K)], 1)


def strijk(H, X, rem=0.0):
    """Bovenop het hoofd: aan de wortel komt een lok even op, daarna stroomt hij in een boog naar achteren en opzij. Per plek langs de
    lok geldt een hoogste hoek boven de horizontale, na een derde van de lengte nog 26 graden. rem = 0 streng tot 1 los (losse haren)."""
    m, K = X.shape[:2]
    stuk = np.diff(X, axis=1)
    lang = np.linalg.norm(stuk, axis=2, keepdims=True)
    T, s = stuk / np.maximum(lang, 1e-9), (np.arange(K - 1) + 0.5) / (K - 1)
    q = X[:, 0]
    w = (glad((q[:, 2] - 1.738) / 0.014) * (1 - rem))[:, None]
    hoogst = np.interp(s, [0.0, 0.10, 0.20, 0.30, 0.45, 0.70, 1.0], [78, 66, 46, 28, 21, 13, 2])[None]
    hoogst = np.radians(90 - (90 - hoogst) * w)
    x = (q[:, 0] / 0.040 + 0.7 * ((np.arange(m) * 0.618034) % 1.0 - 0.5)).clip(-1, 1)  # in het midden door elkaar: geen scheiding
    stroom = E(np.c_[0.95 * x, 0.62 + 0.38 * (1 - np.abs(x)), np.zeros(m)])  # naar achteren en van het midden af, langs de kale kruin
    midden = 1 - 0.8 * w * (1 - glad(np.abs(q[:, 0]) / 0.040))[:, None]
    vlak = T * np.stack([midden * np.ones_like(s), np.ones((m, K - 1)), np.zeros((m, K - 1))], 2) + (0.75 * glad((s - 0.05) / 0.35)[None, :, None]) * w[..., None] * stroom[:, None]
    vlak = E(vlak + 1e-9)
    op = np.minimum(np.arcsin(np.clip(T[..., 2], -1, 1)), hoogst)
    voor = w * glad((haarlijn(np.minimum(q[:, 2], 1.764)) + 0.030 - q[:, 1]) / 0.014)[:, None]  # aan de haargrens eerst omhoog, een tikje naar voren
    vlak = E(vlak + (3.0 * voor * glad((0.17 - s) / 0.08)[None])[..., None] * np.array([0, -1.0, 0]))
    op = np.maximum(op, np.radians(-90 + voor * (90 + np.interp(s, [0, 0.11, 0.21, 0.32], [72, 64, 40, -90])[None])))
    N = np.cos(op)[..., None] * vlak + np.sin(op)[..., None] * np.array([0, 0, 1.0])
    N = np.where(w[..., None] > 0, N, T)
    for _ in range(3):
        N[:, 1:-1] = 0.25 * N[:, :-2] + 0.5 * N[:, 1:-1] + 0.25 * N[:, 2:]
    Y = np.concatenate([X[:, :1], X[:, :1] + np.cumsum(E(N) * lang, 1)], 1)
    h, n, _ = H.hoogte(Y)
    te = np.maximum(h - HOOGST - 0.002 - 0.024 * glad((Y[..., 1] + 0.005) / 0.040) - 0.008 * np.broadcast_to(rem, m)[:, None], 0) * glad((Y[..., 2] - 1.750) / 0.025)
    Y = Y - 0.8 * te[..., None] * n
    for _ in range(4):
        Y[:, 2:-1] = 0.25 * Y[:, 1:-2] + 0.5 * Y[:, 2:-1] + 0.25 * Y[:, 3:]
    Y[:, 1:] = H.duw(Y[:, 1:], 0.0010, 3)
    return np.where(w[..., None] > 0, Y, X)


HOOGST = 0.029  # zo ver staat het haar bovenop hoogstens van de schedel


def golf(r, H, X, uitslag):
    """Een golf van lage frequentie over de hele lok: dwars op de streng, langs het hoofd en (half zo sterk) ervan af."""
    m, K = X.shape[:2]
    lang = np.linalg.norm(np.diff(X, axis=1), axis=2).sum(1)[:, None]
    s = np.linspace(0, 1, K)[None]
    T = E(np.gradient(X, axis=1))
    nn = E(E(X - np.array([0, -0.02, 1.68])) + 0.5 * H.hoogte(X)[1])
    dw = E(np.cross(T, nn))
    op = np.cross(dw, T)
    fase, golven = r.random((2, m, 1)) * 2 * np.pi, lang / r.uniform(0.042, 0.085, (2, m, 1))
    v = np.sin(2 * np.pi * golven * s[None] + fase)
    v = v - v[..., :1]
    sterk = uitslag[:, None] * glad(s / 0.45)
    return X + (sterk * v[0])[..., None] * dw + (0.55 * sterk * v[1])[..., None] * op


def vloei(H, X, rondes=9):
    """Haalt knikken uit de strengen (van botsen en terugvallen); de wortel en het tweede punt blijven staan."""
    for _ in range(rondes):
        X[:, 2:-1] = 0.25 * X[:, 1:-2] + 0.5 * X[:, 2:-1] + 0.25 * X[:, 3:]
    X[:, 1:] = H.duw(X[:, 1:], 0.0006)
    return X


PALET = ((0.68, 0.470, 0.315), (0.66, 0.490, 0.365), (0.50, 0.275, 0.140), (0.085, 0.048, 0.030))  # blond, grijs, geelbruin, donker


def lengte_haar(r, q):
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    lang = 0.128 - 0.036 * glad((1.70 - z) / 0.07) + 0.014 * glad((y - 0.0) / 0.03) * glad((z - 1.70) / 0.02)
    lang += 0.026 * glad((x - 0.040) / 0.015) * glad((0.035 - y) / 0.02) * glad((z - 1.68) / 0.02)  # opzij langer: tot onder de mond
    lang -= 0.016 * glad((haarlijn(z) + 0.020 - y) / 0.02)  # korter aan de haargrens
    return lang * np.clip(1 + r.normal(size=len(q)) * 0.20, 0.50, 1.45)


def kinderen(r, H, q, G, g, eind, lengte, pluis):
    """Strengen van een lok: aan de wortel op hun eigen plek, naar de punt toe samen in een paar sprieten. eind = wat er van de
    afstand tot de hartlijn overblijft, lengte = deel van de lok, pluis = eigen kroes in meter."""
    K, m = G.shape[1], len(q)
    s = np.linspace(0, 1, K)
    o = q - G[g, 0]
    u = s[None] * lengte[:, None]  # elke streng stopt op een eigen plek langs de lok: zo loopt de lok spits toe
    i = np.minimum((u * (K - 1)).astype(int), K - 2)
    w = (u * (K - 1) - i)[..., None]
    a = np.arange(m)[:, None]
    P = G[g][a, i] * (1 - w) + G[g][a, i + 1] * w
    spriet = r.integers(0, 4, m)
    vork = r.normal(size=(len(G), 4, 3)) * np.array([0.001, 0.0034, 0.0046, 0.0060])[None, :, None]  # een lok splitst naar de punt toe in sprieten
    samen = 1 - (1 - eind)[:, None] * glad(u / 0.50)
    P = P + o[:, None] * samen[..., None] + vork[g, spriet][:, None] * glad((u - 0.25) / 0.75)[..., None]
    P = P + r.normal(size=(m, 1, 3)) * 0.00028 * glad(s / 0.4)[None, :, None]
    k = ruis(r, m, K, (0.7, 1.8), 1.0)
    P = P + (k - k[:, :1]) * (pluis[:, None] * s[None] ** 0.9)[..., None]
    P[:, 0] = q
    marge = np.minimum(0.0003 + 0.05 * s[None] * np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)[:, None], 0.0020)
    marge[:, 0] = -1
    return H.duw(P, marge, 3)


def groei_haar(p, H):
    from scipy.spatial import cKDTree

    r = np.random.default_rng(ZAAD + 1)
    ng, m = LOKKEN, N_HAAR
    q, n, k, w = kies(r, H, dicht_haar, m + N_ONDER + N_LOS)
    onder, losse = np.s_[m : m + N_ONDER], np.s_[m + N_ONDER :]
    # plaats van de lokken: wortels die elkaar op afstand houden, maar niet overal even ver
    ver = np.full(m, 9.0)
    gi = [0]
    for _ in range(ng - 1):
        ver = np.minimum(ver, np.linalg.norm(q[:m] - q[gi[-1]], axis=1) * (0.6 + 0.8 * r.random()))
        gi.append(int(ver.argmax()))
    gi = np.array(gi)
    buiten = np.where(r.random(ng) < 0.36, 0.10 + 0.15 * r.random(ng), 0.45 + 0.55 * r.random(ng))
    # geen twee lokken gelijk: lengte, golf en krul lopen ver uiteen, en ongeveer een op de zeven steekt eigenwijs uit
    wild = np.where((r.random(ng) < 0.30) & (buiten > 0.4), 0.45 + 0.55 * r.random(ng), 0.0) * (1 - 0.9 * glad((q[gi, 2] - 1.745) / 0.02) * glad((0.0 - q[gi, 1]) / 0.03))  # niet boven het voorhoofd
    eigen = np.exp(r.normal(size=ng) * 0.24).clip(0.55, 1.30)
    G = loop(r, H, q[gi], n[gi], lengte_haar(r, q[gi]) * (0.84 + 0.20 * buiten) * eigen, np.zeros(ng), buiten, wild)
    G = golf(r, H, plat(H, kort_af(G, 1.560 + 0.048 * r.random(ng) ** 1.8), HOOGST, 0.35, np.where(wild > 0, 1.10, 0.74 + 0.28 * r.random(ng))), (0.0012 + 0.0062 * r.random(ng) ** 1.8) * (0.6 + 0.5 * buiten))
    G = voor_de_kruin(strijk(H, G), 0.48 + 0.40 * (np.arange(ng) * 0.618034 % 1.0))
    G[:, 1:] = H.duw(G[:, 1:], 0.0008, 3)
    af, i = cKDTree(q[gi]).query(q[:m], 3)
    keus = (af * (1 + 0.5 * r.random(af.shape)) * (1 + 0.9 * (wild[i] > 0))).argmin(1)  # een eigenwijze lok is dun
    g = i[np.arange(m), keus]
    los = r.random(m) < 0.07  # enkele haren per lok laten los
    eind = np.where(los, 0.55 + 0.5 * r.random(m), (0.06 + 0.16 * r.random(ng))[g])
    X = kinderen(r, H, q[:m], G, g, eind, 1 - 0.42 * r.random(m) ** 2.0, np.where(los, 0.0022, 0.00022 + 0.00035 * r.random(m)))
    # onderlaag: korte haren die dicht op het hoofd de loop van de lokken volgen; ze maken het donker tussen de lokken
    Z = loop(r, H, q[onder], n[onder], 0.030 + 0.030 * r.random(N_ONDER), 0.3 * r.random(N_ONDER), np.zeros(N_ONDER))
    los1 = 0.4 + 0.6 * r.random(N_LOS)
    Y = loop(r, H, q[losse], n[losse], lengte_haar(r, q[losse]) * (0.9 + 0.55 * r.random(N_LOS)), los1, 0.4 + 0.6 * r.random(N_LOS))
    Y = golf(r, H, plat(H, kort_af(Y, 1.555 + 0.050 * r.random(N_LOS)), HOOGST + 0.007, 0.5, 0.95 + 0.17 * r.random(N_LOS)), 0.002 + 0.004 * r.random(N_LOS))
    Y = strijk(H, Y, 0.20 + 0.45 * los1)
    Y[:, 1:] = H.duw(Y[:, 1:], 0.0008, 3)
    X = np.concatenate([X, Z, Y])
    plukje = np.r_[g, np.full(N_ONDER, -2), np.full(N_LOS, -1)]
    # haren die voor het gezicht hangen, vallen af, en ook haren met een knik van botsen
    t = E(np.diff(X, axis=1))
    knik = np.degrees(np.arccos(np.clip((t[:, 1:] * t[:, :-1]).sum(2), -1, 1))).max(1)
    eigenwijs = np.r_[wild[g] > 0, np.zeros(N_ONDER + N_LOS, bool)]
    vlag = (np.abs(X[..., 0]).max(1) > 0.118) & (X[:, -1, 2] > X[:, 0, 2] - 0.045) & ~eigenwijs
    vlag |= (q[:, 1] > 0) & (np.abs(X[:, -1, 0] - X[:, 0, 0]) > 0.045) & (np.abs(X[:, -1, 0]) < np.abs(X[:, 0, 0]) + 0.03)  # recht opzij, of dwars over het achterhoofd
    vlag |= (q[:, 2] > 1.750) & (X[..., 1].min(1) < q[:, 1] - 0.013)  # niets hangt over het voorhoofd
    hou = (knik < 30) & ~vlag & ~((X[..., 1] < haarlijn(X[..., 2]) - 0.010) & (X[..., 2] < 1.752)).any(1)
    X, plukje, q, k, w = (a[hou] for a in (X, plukje, q, k, w))
    # kleur: vuil grijsblond; elke lok een eigen toon tussen grijs, blond en geelbruin, de onderlaag en de nek donker
    z = np.maximum(plukje, 0)
    palet = np.array(PALET)
    nek = glad((1.72 - q[:, 2]) / 0.07) * glad((q[:, 1] + 0.01) / 0.03)
    laag = np.where(plukje >= 0, buiten[z], np.where(plukje == -2, 0.0, 0.8))
    soort = r.random(ng)[z] * 0.8 + r.random(len(q)) * 0.2
    slaap = glad((-0.025 - q[:, 1]) / 0.02)  # aan de slapen en het voorhoofd is het haar lichter, anders verdwijnt het tegen de huid
    c = palet[np.searchsorted([0.42, 0.74, 0.90], np.where(r.random(len(q)) < 0.7 * slaap, 0.6, soort))]
    donker = r.random(len(q)) < (0.10 + 0.40 * (laag < 0.3) + 0.22 * nek) * (1 - 0.6 * slaap)
    c = np.where(donker[:, None], palet[3], c)
    toon = r.normal(size=ng)[z] * 0.34 + r.normal(size=len(q)) * 0.16 - 0.45 * (laag < 0.3) * (1 - slaap) - 0.25 * nek + 0.32 * slaap
    c = top(np.maximum(c * np.exp(toon.clip(-1.2, 0.35))[:, None], 0.010), 0.78)
    return dict(X=X, tri=k, bary=w, kleur=c, plukje=plukje, straal=0.000068 * (0.75 + 0.5 * r.random(len(q))), wortel_donker=0.22 + 0.25 * r.random(len(q)) + 0.55 * glad((-0.022 - q[:, 1]) / 0.02), buiten=laag)


# ================================================================ baard en wenkbrauwen


def zones_baard(q):
    """Vier streken: snor, sik, kaak en wang, als dichtheid 0..1."""
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    voor = y < -0.075
    lip = glad((0.030 - x) / 0.006) * glad((z - 1.5955) / 0.002) * glad((np.interp(x, [0, 0.012, 0.028], [1.6135, 1.6125, 1.606]) - z) / 0.002)
    snor = voor * glad((z - np.interp(x, [0, 0.030, 0.036, 0.044], [1.611, 1.606, 1.588, 1.580])) / 0.003) * glad((np.interp(x, [0, 0.008, 0.020, 0.034, 0.044], [1.6300, 1.6310, 1.6285, 1.615, 1.599]) - z) / 0.003)
    snor = snor * (1 - 0.72 * glad((1.603 - z) / 0.008)) * glad((0.043 - x) / 0.007) * (1 - lip) * glad((0.0 - (y + 0.080)) / 0.004)
    sik = glad((np.interp(z, [1.554, 1.562, 1.570, 1.577, 1.584, 1.594], [0.026, 0.034, 0.037, 0.042, 0.043, 0.040]) - x) / 0.007) * glad((1.5955 - z) / 0.004) * glad((-0.070 - y) / 0.012) * glad((z - 1.553) / 0.006)
    sik = sik * (0.30 + 0.70 * glad((1.592 - z) / 0.006)) * (1 - 0.93 * glad((y + 0.097) / 0.012) * glad((1.575 - z) / 0.006))  # onder de kaak dun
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
        pluk = glad((0.010 - np.abs(q[:, 0])) / 0.004) * glad((z - 1.584) / 0.003) * glad((1.5975 - z) / 0.002) * (q[:, 1] < -0.09)
        return np.maximum.reduce([0.95 * s, 1.0 * pluk, (0.38 + 0.62 * glad((z - 1.574) / 0.008)) * (1 - 0.70 * glad((np.abs(q[:, 0]) - 0.029) / 0.007) * glad((1.592 - z) / 0.008)) * k, 0.50 * j, 0.34 * w]) * (q[:, 2] < 1.67)

    q, n, k, w = kies(r, H, dicht, N_BAARD, 900000)
    snor, sik, kaak, wang, _ = zones_baard(q)
    x, y, z = q.T
    m, K = len(q), PUNTEN["baard"]
    ax, zij = np.abs(x), np.sign(x) * glad(np.abs(x) / 0.005)
    is_snor = snor > np.maximum(sik, 0.3 * wang)
    is_pluk = ~is_snor & (ax < 0.011) & (z > 1.583) & (z < 1.598) & (y < -0.09)  # het plukje onder de onderlip
    is_sik = ~is_snor & ~is_pluk & (sik > 0.25)
    lg = is_snor | is_pluk | is_sik
    punt = glad((0.030 - ax) / 0.028) * glad((-0.078 - y) / 0.018)  # 1 midden onder de kin: daar is de sik het langst
    lang = np.where(is_snor, 0.0125 + 0.0095 * glad((ax - 0.014) / 0.018), np.where(is_pluk, 0.0145, np.where(is_sik, 0.0084 + (0.0088 * punt**1.2 + 0.0040 * glad((0.034 - ax) / 0.016)) * glad((1.584 - z) / 0.014), 0.0022 + 0.0022 * wang + 0.0028 * kaak**1.5)))
    lang = lang * np.exp(r.normal(size=m) * np.where(lg, 0.24, 0.34)).clip(0.45, 1.8)
    onderlaag = r.random(m) < np.where(lg, 0.22, 0.40)  # donkere haren; in de baard zijn dat korte haren onder de lange
    lang = np.where(onderlaag & lg, 0.55 * lang.clip(0, 0.014), lang)
    lang = np.where(is_sik & (punt > 0.35) & (r.random(m) < 0.07), lang * 1.12, lang)  # een paar lange haren hangen onder de sik uit
    # plukjes: buren delen een richting, een krul en (in de sik) een lengte
    from scipy.spatial import cKDTree

    ng = 420
    kern = q[r.choice(m, ng, replace=False)]
    _, g = cKDTree(kern).query(q + r.normal(size=q.shape) * 0.0008)
    lang = lang * np.where(is_sik, np.exp(0.24 * r.normal(size=ng)[g]).clip(0.6, 1.5), 1)
    # de sik wijst naar een punt recht onder de kin; de snor hangt naar buiten over de mondhoeken; de stoppels liggen naar beneden
    doel_sik = np.c_[(0.76 + 0.66 * glad((z - 1.568) / 0.012)) * x, np.full(m, SIK_PUNT[1]) + 0.25 * (y - SIK_PUNT[1]), np.full(m, SIK_PUNT[2])] - q
    r_snor = np.c_[(0.25 + 0.32 * glad((ax - 0.004) / 0.016) * glad((0.036 - ax) / 0.010)) * zij, np.full(m, -0.10), np.full(m, -0.85)]
    r_pluk = np.c_[1.0 * x / 0.011, np.full(m, -0.20), np.full(m, -1.0)]
    r_rest = np.c_[0.10 * zij, np.full(m, 0.22), np.full(m, -0.90)]
    richt = np.where(is_snor[:, None], E(r_snor), np.where(is_pluk[:, None], E(r_pluk), np.where(is_sik[:, None], E(doel_sik), E(r_rest))))
    richt = E(richt + r.normal(size=(ng, 3))[g] * np.where(lg, 0.26, 0.25)[:, None] + r.normal(size=(m, 3)) * np.where(lg, 0.28, 0.40)[:, None])
    t = E(richt - (richt * n).sum(1, keepdims=True) * n)
    til = np.radians(np.where(is_snor, 20, np.where(is_pluk, 24, np.where(is_sik, 24, 28))) + r.normal(size=m) * 8)[:, None]
    d = np.cos(til) * t + np.sin(til) * n
    ds = lang / (K - 1)
    krom = ruis(r, m, K, (0.5, 1.4), 1.0) * np.where(lg, 150 * (0.013 / np.maximum(lang, 0.013)) ** 1.1, 60)[:, None, None] + r.normal(size=(ng, 1, 3))[g] * 28
    X = np.empty((m, K, 3))
    X[:, 0] = q
    lange_sik, wijk = is_sik & (lang > 0.018), r.normal(size=(ng, 3))[g] * 0.0045 + r.normal(size=(m, 3)) * 0.0025
    for i in range(1, K):  # de lange haren van de sik blijven onderweg naar de punt wijzen
        naar = E(np.array(SIK_PUNT) + np.c_[0.45 * x, 0 * x, 0 * x] + wijk - X[:, i - 1] + 0.012 * OMLAAG)
        richt = np.where((lange_sik & (X[:, i - 1, 2] > SIK_PUNT[2] + 0.004))[:, None], naar, richt)
        d = E(d + np.clip(ds / 0.009, 0, 1)[:, None] * (richt - d) + ds[:, None] * krom[:, i])
        X[:, i] = H.duw(X[:, i - 1] + ds[:, None] * d, np.minimum(0.0002 + 0.10 * i * ds, 0.0010))
        d = E(X[:, i] - X[:, i - 1])
    # plukjes trekken naar elkaar toe aan de punt
    s = np.linspace(0, 1, K)[None, :, None]
    tel = np.maximum(np.bincount(g[lg], minlength=ng), 1)
    midden = np.stack([np.bincount(g[lg], X[lg, -1, a], ng) / tel for a in range(3)], 1)
    trek = np.where(lg, 0.42, 0)[:, None, None] * s**1.4
    X = X + trek * (midden[g] - X[:, -1])[:, None]
    X[:, 1:] = H.duw(X[:, 1:], np.minimum(0.0002 + 0.08 * (s[:, 1:, 0] * lang[:, None]), 0.0008), 3)
    # kleur: vuil grijsblond, geelbruin rond de mond, met donkere haren ertussen (meer in de stoppels en onder in de sik)
    mond = np.exp(-((ax / 0.026) ** 2) - ((z - 1.606) / 0.013) ** 2)
    soort = r.random(m) * 0.75 + r.random(ng)[g] * 0.25
    palet = np.array(PALET_BAARD)
    c = np.where((soort < 0.18 + 0.42 * mond)[:, None], palet[1], palet[0])
    c = np.where(onderlaag[:, None], palet[2], c)
    c = c * np.exp(r.normal(size=m) * 0.20 + r.normal(size=ng)[g] * 0.14)[:, None]
    straal = np.where(lg, 0.000094, 0.000070) * (0.75 + 0.5 * r.random(m))
    return dict(X=X, tri=k, bary=w, kleur=top(np.maximum(c, 0.012), 0.95), plukje=np.where(lg, g, -1), straal=straal, wortel_donker=np.where(lg, 0.40, 0.7), soort=np.where(is_snor, 0, np.where(is_sik | is_pluk, 1, 2)))


SIK_PUNT = (0.0, -0.113, 1.532)  # hier wijzen de haren van de sik naartoe
PALET_BAARD = ((0.94, 0.705, 0.500), (0.82, 0.560, 0.340), (0.055, 0.034, 0.023))  # grijs, geel van de rook, donker
BROUW = np.array([[0.010, 1.6840], [0.018, 1.6870], [0.030, 1.6910], [0.042, 1.6930], [0.052, 1.6905], [0.060, 1.6845]])  # hartlijn: |x|, z


def groei_brouwen(p, H):
    r = np.random.default_rng(ZAAD + 3)

    def dicht(kant):
        def f(q, n):
            x = q[:, 0] * kant
            half = np.interp(x, [0.010, 0.020, 0.040, 0.060], [0.0040, 0.0047, 0.0042, 0.0022])
            d = np.abs(q[:, 2] - np.interp(x, *BROUW.T)) / half
            return glad((1.15 - d) / 0.7) * glad((x - 0.009) / 0.006) * glad((0.057 - x) / 0.008) * (q[:, 1] < -0.06) * (n[:, 1] < 0.2)

        return f

    delen = [kies(r, H, dicht(k), N_BROUW, 900000) for k in (1, -1)]
    q, n, k, w = (np.concatenate(v) for v in zip(*delen))
    m, K = len(q), PUNTEN["wenkbrauwen"]
    kant, x = np.sign(q[:, 0]), np.abs(q[:, 0])
    boven = (q[:, 2] - np.interp(x, *BROUW.T)) / 0.005
    a = np.interp(x, [0.010, 0.020, 0.035, 0.050, 0.060], [60, 36, 18, 0, -20]) + 5 * boven + r.normal(size=m) * 17
    a = np.radians(a)
    richt = np.c_[kant * np.cos(a), np.zeros(m), np.sin(a)]
    t = E(richt - (richt * n).sum(1, keepdims=True) * n)
    til = np.radians(26 + r.normal(size=m) * 11)[:, None]
    d = np.cos(til) * t + np.sin(til) * n
    lang = np.interp(x, [0.010, 0.025, 0.050, 0.060], [0.0095, 0.0125, 0.0125, 0.0085]) * np.exp(r.normal(size=m) * 0.24)
    ds = lang / (K - 1)
    krom = ruis(r, m, K, (0.4, 1.2), 1.0) * 62
    X = np.empty((m, K, 3))
    X[:, 0] = q
    for i in range(1, K):
        d = E(d + (ds / 0.010)[:, None] * (0.7 * t + 0.12 * OMLAAG - d * 0.7) + ds[:, None] * krom[:, i])
        X[:, i] = H.duw(X[:, i - 1] + ds[:, None] * d, np.minimum(0.0002 + 0.10 * i * ds, 0.0010))
        d = E(X[:, i] - X[:, i - 1])
    soort = r.random(m)
    c = np.where((soort < 0.25)[:, None], np.array([0.42, 0.24, 0.11]), np.array([0.70, 0.510, 0.335]))
    c = np.where((soort > 0.72)[:, None], np.array([0.030, 0.012, 0.007]), c) * np.exp(r.normal(size=m) * 0.13)[:, None]
    return dict(X=X, tri=k, bary=w, kleur=top(np.maximum(c, 0.012), 0.80), plukje=np.full(m, -1), straal=0.000105 * (0.75 + 0.5 * r.random(m)), wortel_donker=np.full(m, 0.55))


def diepte_toon(h, laagst):
    return laagst + (1 - laagst) * glad((h - 0.002) / 0.020)


def stap_groei(p):
    H = Huid(p)
    rust = Diep(p)
    rust.stand(None)
    for naam, f in (("haar", groei_haar), ("baard", groei_baard), ("wenkbrauwen", groei_brouwen)):
        d = f(p, H)
        X = d["X"]
        diep = rust.meet(X.reshape(-1, 3))[0].reshape(X.shape[:2]).max(1)
        vrij = diep < 0.0005  # een haar die in de huid, de kleren of de arm prikt, valt af
        d = {k: v[vrij] for k, v in d.items()}
        X = d["X"]
        print("   afgevallen in huid, kleren of arm:", int((~vrij).sum()), flush=True)
        K = X.shape[1]
        s = np.linspace(0, 1, K)[None]
        d["straal_punt"] = (d["straal"][:, None] * (1 - 0.72 * s**1.7)).astype(np.float32)
        donker = d["wortel_donker"][:, None]
        d["kleur_punt"] = (d["kleur"][:, None] * (donker + (1 - donker) * glad(s / 0.45))[..., None]).astype(np.float32)
        if naam == "haar":  # onderin een lok is het donkerder: dat geeft diepte tussen de lokken
            laagst = 0.38 + 0.45 * glad((-0.022 - X[:, :1, 1]) / 0.02)  # aan de haargrens voor en aan de slapen blijft het licht
            d["kleur_punt"] *= diepte_toon(H.hoogte(X)[0], laagst)[..., None].astype(np.float32)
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
VAK = {**{("haar", i): (128 * i, 0, 128, 1024) for i in range(14)}, **{("onder", i): (1792 + 128 * i, 0, 128, 1024) for i in range(2)}, "stoppels": (0, 1024, 768, 640), "kapje": (768, 1024, 768, 640), **{("los", i): (1536 + 256 * i, 1024, 256, 640) for i in range(2)},
       **{("baard", i): (128 * i, 1664, 128, 384) for i in range(10)}, **{("brouw", i): (1280 + 128 * i, 1664, 128, 384) for i in range(6)}}  # fmt: skip
KAARTEN = {"los": 18, "onder": 54, "baard": 118, "brouw": 32}  # hoofdhaar: een kaart per lok; brouw: per kant
VAKJES = {"haar": (5, 9), "los": 10, "onder": 3, "baard": 4, "brouw": 3}  # stukken in de lengte
KAPJE, STOPPELS = 560, 500  # driehoeken
# De haarshader van de strengen en de gewone shader van de kaarten geven met dezelfde kleur een ander beeld. Per deel een
# factor op rood, groen en blauw, bepaald met de meting `kleur` (gemiddelde kleur in de render, strengen tegenover kaarten).
IJK = {"haar": (1.68, 1.825, 1.995), "baard": (2.55, 2.70, 2.86), "wenkbrauwen": (1.05, 1.11, 1.18)}
MIDDEN = np.array([0.0, -0.020, 1.690])


def buig(s):
    """Aandeel van het plukbot langs de lengte: 0 bij de wortel, 1 aan de punt, zonder knik."""
    return glad((s - 0.04) / 0.96) ** 0.85


def hoeken(C):
    """Hoek in graden tussen opeenvolgende stukken van een lijn (n, 3)."""
    t = E(np.diff(C, axis=0))
    return np.degrees(np.arccos(np.clip((t[1:] * t[:-1]).sum(1), -1, 1)))


KNIK = 22.0  # hoogste hoek in een kaart; de eis is 25


def ontknik(R, H, grens=KNIK, marge=0.0006, rondes=240):
    """Haalt de knikken uit een kaart, R (n, 2, 3) met links en rechts naast elkaar. Rond elke te scherpe hoek wordt de hartlijn
    gladgestreken; wat daardoor te dicht op de huid komt, gaat er als hele rij weer boven. De wortel blijft op zijn plek."""
    C, half = R.mean(1), (R[:, 1] - R[:, 0]) / 2
    rand = lambda: max(hoeken(C - half).max(), hoeken(C + half).max())
    if hoeken(C).max() <= grens and rand() <= 25:
        return R
    for i in range(rondes):
        h = hoeken(C)
        if h.max() <= grens and i % 6 == 0:
            break
        w = np.zeros(len(C))
        w[1:-1] = np.clip((h - 0.6 * grens) / (0.4 * grens), 0, 1)
        w[2:-1], w[1:-2] = np.maximum(w[2:-1], 0.5 * w[1:-2]), np.maximum(w[1:-2], 0.5 * w[2:-1])  # de buren doen half mee
        C[1:-1] += 0.5 * w[1:-1, None] * ((C[:-2] + C[2:]) / 2 - C[1:-1])
        if i % 6 == 5:
            Q = np.stack([C - half, C, C + half], 1)
            hg, n, a = H.hoogte(Q)
            te = np.where(a < 0.03, np.maximum(marge * (1 + i / 24) - hg, 0), 0)  # lukt het niet, dan komt de hele bocht verder van de huid
            j = te.argmax(1)
            k = np.arange(len(C))
            C[1:] += (te[k, j][:, None] * n[k, j])[1:]
    for _ in range(90):  # de dwarsrichting vloeiend, en smaller in een te krappe bocht: anders knikken de randen
        if rand() <= 25:
            break
        half[1:-1] = 0.25 * half[:-2] + 0.5 * half[1:-1] + 0.25 * half[2:]
        half[0], half[-1] = 0.8 * half[0] + 0.2 * half[1], 0.8 * half[-1] + 0.2 * half[-2]
        krap = np.r_[0, np.maximum(hoeken(C - half), hoeken(C + half)), 0] > 24
        krap[:-1] |= krap[1:]
        krap[1:] |= krap[:-1]
        half[krap] *= 0.90
    return np.stack([C - half, C + half], 1)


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


def top(c, hoogst):
    """Begrenst de helderheid zonder de tint te veranderen: gewoon afkappen maakt warme lichte haren blauwig."""
    return c * np.minimum(1, hoogst / np.maximum(c.max(-1, keepdims=True), 1e-6))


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
    straal = np.maximum(d["straal_punt"][wie][:, j], 0.6 * d["straal_punt"][wie][:, :1]) * 1.15 * breder / (2 * k["half"] / 0.97 / VAK[vak][2])
    at.teken(vak, np.stack([x, y * 0.995], 2), straal, d["kleur_punt"][wie][:, j] * schaduw[..., None], s, diep, (wie * 0.6180339) % 1.0)


def bochten(k):
    """Opgetelde hoek langs de hartlijn, in graden, op elk punt."""
    return np.r_[0, np.cumsum(hoeken(k["C"])), 0][: len(k["C"])] + np.r_[np.zeros(len(k["C"]) - 1), hoeken(k["C"]).sum()]


def lijn_punten(k, m):
    """De hartlijn op m punten; dichter bij elkaar waar hij buigt."""
    n = len(k["C"])
    b = bochten(k)
    dicht = np.linspace(0, 1, n) + 1.3 * b / max(b[-1], 60.0)
    t = np.interp(np.linspace(0, dicht[-1], m), dicht, np.arange(n))
    i = np.minimum(t.astype(int), len(k["C"]) - 2)
    w = (t - i)[:, None]
    return k["C"][i] * (1 - w) + k["C"][i + 1] * w, E(k["dw"][i] * (1 - w) + k["dw"][i + 1] * w), t / (len(k["C"]) - 1)


class Mesh:
    def __init__(self):
        self.v, self.f, self.uv, self.n, self.tint, self.pluk, self.g, self.k, self.huid, self.nv, self.nk = [], [], [], [], [], [], [], [], [], 0, 0

    def voeg(self, v, f, uv, n, tint, pluk, g, huid=False):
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
        self.k.append(np.full(len(v), self.nk))  # nummer van de kaart; huid = een schil die plat op de huid ligt
        self.huid.append(np.full(len(v), huid))
        self.nv += len(v)
        self.nk += 1

    def klaar(self):
        return dict(v=np.concatenate(self.v), f=np.concatenate(self.f), uv=np.concatenate(self.uv), n=np.concatenate(self.n), tint=np.concatenate(self.tint), pluk=np.concatenate(self.pluk), g=np.concatenate(self.g), kaart=np.concatenate(self.k), huid=np.concatenate(self.huid))


def uv_vak(vak, xy):
    x, y, b, h = VAK[vak]
    return np.stack([(x + xy[..., 0] * b) / ATLAS, 1 - (y + xy[..., 1] * h) / ATLAS], -1)


def voeg_lint(me, H, k, m, vak, spiegel, tint, pluk, marge, diepte=1.0):
    if not np.isscalar(m):  # (minst, meest): een lok met meer bochten krijgt meer stukken
        m = int(np.clip(math.ceil(bochten(k)[-1] / 17), *m))
    C, dw, s = lijn_punten(k, m + 1)
    b = k["half"] / 0.97 * np.ones(m + 1)
    rand = np.stack([C - dw * b[:, None], C + dw * b[:, None]], 1)
    # langs de huid mag de kaart er nergens in: eerst als geheel omhoog, dan per rand
    rand[1:] = H.duw(rand[1:], np.minimum(marge, 0.0004 + 0.03 * s[1:, None] * k["eind"]), 3)
    rand[0] = H.duw(rand[0], 0.0002, 2)
    rand = ontknik(rand, H)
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


def over_kruin(C):
    """Ligt deze hartlijn over de kale kruin? Een brede kaart trekt daar een streep over de blote huid."""
    return bool((kruin(C) < 0.48).mean() > 0.10)


def stap_kaarten(p):
    H = Huid(p)
    r = np.random.default_rng(ZAAD + 9)
    at = Atlas()
    uit = {}

    def lokkaarten(me, d, wie_, vak, aantal, m, stukken, maat, marge, draai, pluk=None, diepte=1.0, ruimer=1.0, helder=1.0, **bak):
        """Een kaart per groep strengen in wie_, met `aantal` voorbeelden in de atlas en de kleur van elke groep als tint."""
        k_ = [lint(d["X"][w], H, m, draai=float(r.normal() * draai)) for w in wie_]
        eig = np.array([[k["half"] / maat[0], k["eind"] / maat[1], len(w) / (k["half"] * 2e3) / maat[2]] for k, w in zip(k_, wie_)])
        soort = groepeer(eig, aantal, np.ones(len(eig)), 3)
        gemiddeld = lambda w: d["kleur_punt"][w].mean((0, 1))  # over de hele lengte: het ene voorbeeld heeft langere donkere wortels dan het andere
        licht = np.log([gemiddeld(w).mean() for w in wie_])
        af = np.abs(licht - np.percentile(licht, 65)) * (0.8 if vak == "haar" else 0.0)  # een donkere lok als voorbeeld maakt alle kaarten van zijn soort donker
        toon = []
        for t in range(soort.max() + 1):
            leden = np.flatnonzero(soort == t)
            v = leden[(np.linalg.norm(eig[leden] - eig[leden].mean(0), axis=1) + af[leden]).argmin()]
            toon.append(gemiddeld(wie_[v]))
            bak_lint(at, (vak, t), k_[v], d, wie_[v], **bak)
        for i, (k, w) in enumerate(zip(k_, wie_)):
            k["half"] *= np.broadcast_to(ruimer, len(k_))[i]
            tint = helder * np.clip(gemiddeld(w) / toon[soort[i]], 0.4, 2.2)
            voeg_lint(me, H, k, stukken, (vak, soort[i]), r.random() < 0.5, tint, 0 if pluk is None else np.bincount(pluk[w]).argmax(), marge, diepte)
        print("   kaarten", vak, len(k_), "vakken", soort.max() + 1, "strengen per kaart", np.percentile([len(w) for w in wie_], [0, 50, 100]), "breedte mm", np.percentile([k["half"] * 2e3 for k in k_], [0, 50, 100]).round(1), flush=True)

    # ---- hoofdhaar: een kaart per lok
    d = p.lees("strengen_haar")
    X, g, pl = d["X"], d["plukje"], d["pluk"]
    d["kleur_punt"] = 0.54 * d["kleur_punt"] + 0.39 * d["kleur"][:, None]  # kaarten krijgen in de renderer al schaduw
    me = Mesh()
    wie_ = [w for w in (np.flatnonzero(g == i) for i in range(LOKKEN)) if len(w) >= 3 and not over_kruin(X[w].mean(0))]
    # midden boven het voorhoofd kijk je langs de lokken: daar krijgt een lok twee kaarten naast elkaar, allebei wat breder
    vooraan, gesplitst = [], []
    for w in wie_:
        q = X[w, 0].mean(0)
        dubbel = len(w) >= 10 and abs(q[0]) < 0.036 and q[1] < -0.035 and q[2] > 1.755
        rechts = X[w, 11, 0] > np.median(X[w, 11, 0])
        gesplitst += [w[rechts], w[~rechts]] if dubbel else [w]
        vooraan += [dubbel, dubbel] if dubbel else [False]
    lokkaarten(me, d, gesplitst, "haar", 14, 25, VAKJES["haar"], (0.004, 0.03, 2.0), 0.0016, 0.55, pl, 0.75, np.where(vooraan, 1.6, 1.0))
    print("   dubbele kaarten vooraan", sum(vooraan) // 2)
    # onderlaag in de nek en achter de oren: korte, brede, dichte kaarten dicht op het hoofd, onder de lokken
    nek = np.flatnonzero((g == -2) & (X[:, 0, 1] > 0.004) & (X[:, 0, 2] < 1.732 + 0.006 * r.random(len(X))))
    nk = groepeer(X[nek][:, 0] * np.array([1, 0.6, 0.8]), KAARTEN["onder"], np.ones(len(nek)), 4)
    ok_ = [lint(X[nek[nk == i]], H, 13, breedst=0.010, soepel=8) for i in range(nk.max() + 1)]
    volgorde = np.argsort([-(nk == i).sum() for i in range(len(ok_))], kind="stable")
    for t in range(2):  # een vak krijgt de haren van veel groepen over elkaar, dwars verdeeld: zo is de kaart dicht
        samen = volgorde[t::2][: (16, 8)[t]]  # het tweede vak is dun, voor de rand onder de kruin
        w = np.concatenate([nek[nk == i] for i in samen])
        k = {**ok_[samen[0]], "lang": np.concatenate([ok_[i]["lang"] * ok_[samen[0]]["eind"] / ok_[i]["eind"] for i in samen]), "w": np.concatenate([ok_[i]["w"] for i in samen])}
        eigen = np.concatenate([ok_[i]["u"] / ok_[i]["half"] for i in samen])
        k["u"] = (0.35 * eigen + r.uniform(-0.80, 0.80, len(w))[:, None]).clip(-0.97, 0.97) * k["half"]
        bak_lint(at, ("onder", t), k, d, w, (1.25, 1.0)[t], (0.35, 0.50)[t])
    for i, k in enumerate(ok_):
        w = nek[nk == i]
        boven = X[w, 0, 2].mean() > 1.694  # daar het dunne vak
        k["half"] = max(k["half"], 0.0075)
        voeg_lint(me, H, k, VAKJES["onder"], ("onder", int(boven)), r.random() < 0.5, (1.15 + 1.05 * glad((X[w, 0, 2].mean() - 1.668) / 0.05)) * np.ones(3), np.bincount(pl[w]).argmax(), 0.0012, 0.8)  # naar de kruin toe lichter
    print("   onderlaag nek", len(ok_), "kaarten", len(nek), "strengen", flush=True)
    # losse haren: brede, dunne kaarten met een paar haren erin
    l_ = np.flatnonzero(g == -1)
    lg = groepeer(np.concatenate([X[l_][:, a] * w for a, w in ((0, 1.0), (14, 0.9), (27, 0.8))], 1), KAARTEN["los"] + 8, np.ones(len(l_)), 4)
    lk = [lint(X[l_[lg == i]], H, 25, breedst=0.022, soepel=10) for i in range(lg.max() + 1)]
    aantal = np.array([(lg == i).sum() for i in range(len(lk))])
    tint = np.array([d["kleur"][l_[lg == i]].mean(0) for i in range(len(lk))])  # het voorbeeld in de atlas heeft de gewone haarkleur, niet die van een gele lok
    keus = np.argsort(np.abs(aantal / np.median(aantal) - 1) + 6 * np.abs(tint / tint.sum(1, keepdims=True) - np.median(tint / tint.sum(1, keepdims=True), 0)).sum(1), kind="stable")[:2]
    for t, i in enumerate(keus):
        bak_lint(at, ("los", t), lk[i], d, l_[lg == i], 1.15)
    for i, k in enumerate(lk):
        if over_kruin(k["C"]):
            continue
        w = l_[lg == i]
        voeg_lint(me, H, k, VAKJES["los"], ("los", i % 2), r.random() < 0.5, np.ones(3), np.bincount(pl[w]).argmax(), 0.0025)
    # kapje: de onderlaag en het eerste stuk van elke haar, plat op de huid, zodat er tussen de kaarten geen kale huid blijft
    links = np.flatnonzero(X[:, 0, 0] > 0)
    m = 9
    xy = schijf(X[links][:, :m], 1)
    px = 2 * math.radians(108) * 0.080 / VAK["kapje"][2]
    s = np.tile(np.linspace(0, 1, m), (len(links), 1))
    dikker = 1.1 + 0.9 * glad((X[links, :1, 1] - 0.0) / 0.02) * glad((1.735 - X[links, :1, 2]) / 0.07)  # in de nek dekt het kapje zelf ook
    at.teken("kapje", xy, d["straal_punt"][links][:, :m] * dikker / px * (1 - 0.7 * s**2), d["kleur_punt"][links][:, :m], s * 0.3, 0.2 + 0.5 * r.random((len(links), 1)) + 0 * s, (links * 0.618034) % 1.0)
    v, f = schil(H, lambda q, n: dicht_haar(q, n), KAPJE, 0.0006, 0.03)
    kant = np.where(v[f][:, :, 0].mean(1) >= 0, 1.0, -1.0)
    me.voeg(v, f, uv_vak("kapje", schijf(v[f], kant[:, None])), E(v - MIDDEN), np.ones(3), 0, np.zeros(len(v)), huid=True)
    uit["haar"] = me.klaar()

    # ---- baard: kaarten voor snor, plukje en sik (ook onder de kin; de stap `gewicht` hangt ze daar aan de hals)
    d = p.lees("strengen_baard")
    X, g, so = d["X"], d["plukje"], d["soort"]
    d["kleur_punt"] = 0.75 * d["kleur_punt"] + 0.25 * d["kleur"][:, None]
    me = Mesh()
    lg = np.flatnonzero(g >= 0)
    i_, n_ = np.unique(g[lg], return_inverse=True)
    gem = np.stack([X[lg[n_ == i]].mean(0) for i in range(len(i_))])
    groep = groepeer(np.concatenate([gem[:, 0], 0.7 * gem[:, -1]], 1), KAARTEN["baard"] + 14, np.bincount(n_), 8)
    lokkaarten(me, d, [lg[groep[n_] == i] for i in range(groep.max() + 1)], "baard", 10, 13, VAKJES["baard"], (0.003, 0.008, 3.0), 0.0010, 0.15, ruimer=1.39, helder=1.12, breder=0.85, rafel=0.30)
    # stoppels, en de wortels van de rest van de baard, op een schil over de kaak
    links = np.flatnonzero(X[:, 0, 0] > -0.0005)
    m = X.shape[1]
    kort_ = np.minimum(1, 0.008 / np.linalg.norm(np.diff(X[links], axis=1), axis=2).sum(1))
    xy = kaakvlak(np.stack([op_streng(X[links], kort_ * f_) for f_ in np.linspace(0, 1, m)], 1), 1)
    px = 0.150 / VAK["stoppels"][3]
    s = np.tile(np.linspace(0, 1, m), (len(links), 1))
    at.teken("stoppels", xy, d["straal_punt"][links] * 0.9 / px * (1 - 0.6 * s**2), d["kleur_punt"][links] * 0.9, s, 0.2 + 0.6 * r.random((len(links), 1)) + 0 * s, (links * 0.618034) % 1.0)

    def baardstreek(q, n):
        a, b, c, e, _ = zones_baard(q)
        return np.maximum.reduce([a, b, c, e]) * (q[:, 2] < 1.67)

    v, f = schil(H, baardstreek, STOPPELS, 0.0006, 0.04)
    kant = np.where(v[f][:, :, 0].mean(1) >= 0, 1.0, -1.0)
    me.voeg(v, f, uv_vak("stoppels", np.clip(kaakvlak(v[f], kant[:, None]), 0, 1)), H.hoogte(v)[1], np.ones(3), 0, np.zeros(len(v)), huid=True)
    uit["baard"] = me.klaar()

    # ---- wenkbrauwen: korte, smalle kaarten die met de haren mee uitsteken
    d = p.lees("strengen_wenkbrauwen")
    X = d["X"]
    me = Mesh()
    wie_ = []
    for kant in (1, -1):
        w = np.flatnonzero(X[:, 0, 0] * kant > 0)
        gr = groepeer(np.concatenate([X[w][:, 0], 0.8 * X[w][:, -1]], 1), KAARTEN["brouw"] + 3, np.ones(len(w)), 4)
        wie_ += [w[gr == i] for i in range(gr.max() + 1)]
    lokkaarten(me, d, wie_, "brouw", 6, 9, VAKJES["brouw"], (0.002, 0.004, 3.0), 0.0008, 0.35, rafel=0.25)
    uit["wenkbrauwen"] = me.klaar()

    for naam, z in (("haar", np.s_[:1024]), ("haar", np.s_[1024:1664, 768:]), ("baard", np.s_[1024:1664, :768]), ("baard", np.s_[1664:, :1280]), ("wenkbrauwen", np.s_[1664:, 1280:])):
        at.kleur[z] = top(at.kleur[z] * np.array(IJK[naam], np.float32), 1.0)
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


# ================================================================ gewichten van de kaarten


def buig_rem(H, X, pluk, koppen):
    """Aandeel van het plukbot langs elke streng of kaart, (n, K). Een punt dat dicht op de huid ligt en ver van zijn bot, krijgt
    minder: bij VEER graden naar het hoofd toe zakt het dan nergens verder dan zijn eigen hoogte plus een marge."""
    n, K = X.shape[:2]
    b = np.tile(buig(np.linspace(0, 1, K)), (n, 1))
    arm = np.linalg.norm(X - np.array(koppen)[np.maximum(pluk, 1) - 1][:, None], axis=2)
    b = np.minimum(b, (np.maximum(H.hoogte(X)[0], 0) + 0.0010) / (math.sin(math.radians(VEER)) * np.maximum(arm, 0.005)))
    for _ in range(2):  # zonder sprongen langs de streng
        b[:, 1:-1] = np.minimum(b[:, 1:-1], 0.25 * b[:, :-2] + 0.5 * b[:, 1:-1] + 0.25 * b[:, 2:])
    b[:, 0] = 0
    return b


VEER = 18


def zonder_knik(H, v, kaart, vlak):
    """Na het verschuiven van losse punten elke kaart weer zonder knik."""
    v = v.copy()
    for k in np.unique(kaart[~vlak]):
        i = np.flatnonzero(kaart == k).reshape(-1, 2)
        v[i] = ontknik(v[i], H)
    return v


def stap_gewicht(p):
    """Hangt de kaarten aan botten zodat ze in geen enkele stand in de huid, de kleren of de arm zakken.

    Een punt hangt aan head en zijn plukbot, en voor een deel `a` aan de botten van de huid of de kleren eronder. Per punt wordt de
    kleinste `a` gezocht die in alle standen genoeg is, vloeiend verdeeld over de kaart; wat dan nog raakt, komt iets verder van de huid."""
    from scipy.spatial import cKDTree

    Kp = p.lees("skelet")
    namen, D = Kp["namen"].tolist(), Kp["D"]
    h_ = namen.index("head")
    H = Huid(p)
    pb = pluk_botten(p.lees("strengen_haar"))
    koppen = [k for _, k, _, _ in pb]
    standen = []
    for Ds in D:
        z = Diep(p)
        z.stand(Ds)
        standen.append(z)
    print("   standen klaar", len(standen), flush=True)
    huid, lijf = p.lees("huid"), p.lees("lijf")
    onder = cKDTree(np.concatenate([huid["v"], lijf["v"]]))
    W = np.zeros((len(huid["v"]) + len(lijf["v"]), len(namen)), np.float32)
    for q, van in ((huid, 0), (lijf, len(huid["v"]))):
        i = np.arange(len(q["v"])) + van
        for k in range(q["bot"].shape[1]):
            np.add.at(W, (i, q["bot"][:, k].astype(int)), q["gew"][:, k])
    niveaus = np.linspace(0, 1, 9)
    for naam in NAMEN:
        q = p.lees("kaarten_" + naam)
        v, kaart, vlak = q["v"], q["kaart"], q["huid"]
        n, marge = len(v), {"haar": 0.0009, "baard": 0.0005, "wenkbrauwen": 0.0005}[naam]
        b = np.zeros(n)
        lint_ = np.flatnonzero(~vlak)
        if naam == "haar":
            for k in np.unique(kaart[lint_]):
                i = np.flatnonzero(kaart == k).reshape(-1, 2)  # links en rechts naast elkaar
                b[i] = buig_rem(H, v[i].mean(1)[None], q["pluk"][i[:1, 0]], koppen)[0][:, None]
        f, w3 = q["f"][~vlak[q["f"][:, 0]]], np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4], [1, 1, 0], [0, 1, 1], [1, 0, 1], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
        w3 /= w3.sum(1, keepdims=True)
        for _ in range(14):  # ook tussen de punten moet een kaart in rust vrij liggen (over het oor bijvoorbeeld)
            proef = (w3[None, :, :, None] * v[f][:, None]).sum(2)
            dp = standen[0].meet(proef.reshape(-1, 3))[0].reshape(proef.shape[:2])
            if dp.max() < 0.0004:
                break
            j = dp.argmax(1)
            m = np.flatnonzero(dp.max(1) >= 0.0004)
            nn = H.hoogte(proef[m, j[m]])[1] * (0.6 * dp[m, j[m]] + 0.0003)[:, None]
            som, tel = np.zeros((n, 3)), np.zeros(n)
            for k in range(3):
                np.add.at(som, f[m, k], nn)
                np.add.at(tel, f[m, k], 1)
            v = v + som / np.maximum(tel, 1)[:, None]
            v = zonder_knik(H, v, kaart, vlak)
        print("   ", naam, "tussen de punten in rust, diepst mm", (dp.max() * 1e3).round(1), "plekken", int((dp > 0.0005).sum()), flush=True)
        volg = np.where(vlak, 1.0, 0.0)
        aantal = 4 if naam != "haar" else 2
        for ronde in range(7):
            # huidgewichten onder elk punt: gemiddelde van de acht dichtste punten, de grootste houden
            af, i = onder.query(v, 8)
            w = 1 / (af + 0.002)
            S = (W[i] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
            top = np.argsort(-S, 1)[:, : 3 if naam != "haar" else 2]
            top = np.where(vlak[:, None], np.argsort(-S, 1)[:, : top.shape[1]], top)
            gt = np.take_along_axis(S, top, 1)
            gt /= gt.sum(1, keepdims=True)

            def plaats(i, a, Ds):
                """Punten i in een stand, met deel a aan de huid eronder (het plukbot staat stil ten opzichte van head)."""
                aan = R.vervorm(v[i], top[i], gt[i], Ds)
                return a[:, None] * aan + (1 - a)[:, None] * (v[i] @ Ds[h_, :3, :3].T + Ds[h_, :3, 3])

            alle = np.arange(n)
            diepst = np.max([z.meet(plaats(alle, volg, Ds))[0] for z, Ds in zip(standen, D)], 0)
            waar = [str(z.meet(plaats(alle, volg, Ds)[[diepst.argmax()]])[1][0]) for z, Ds in zip(standen, D)]
            print("   ", sorted(set(waar)), naam, "ronde", ronde, "punten dieper dan de marge", int((diepst > marge).sum()), "diepst mm", (diepst.max() * 1e3).round(1), "deel aan de hals", (volg > 0)[~vlak].mean().round(3), flush=True)
            fout = np.flatnonzero((diepst > marge) & ~vlak)
            if ronde == 6 or not (diepst > marge).any():
                break
            if len(fout):
                per = np.stack([np.max([z.meet(plaats(fout, np.full(len(fout), a), Ds))[0] for z, Ds in zip(standen, D)], 0) for a in niveaus])
                goed = per < 0.7 * marge
                beste = np.where(goed.any(0), goed.argmax(0), per.argmin(0))
                volg[fout] = niveaus[beste]
                # vloeiend langs de kaart: elk stuk verder mag het hoogstens een vijfde schelen; links en rechts gelijk
                for k in np.unique(kaart[fout]):
                    i = np.flatnonzero(kaart == k).reshape(-1, 2)
                    a = volg[i].max(1)
                    stap = np.abs(np.arange(len(a))[:, None] - np.arange(len(a))[None]) * (0.22 if naam == "haar" else 0.34)
                    volg[i] = np.maximum((a[None] - stap).max(1), 0)[:, None]
            # wat ook dan nog raakt, iets verder van de huid af in rust
            rest = np.max([z.meet(plaats(alle, volg, Ds))[0] for z, Ds in zip(standen, D)], 0)
            raak = np.flatnonzero(rest > 0.6 * marge)
            if len(raak) and ronde > 0:
                nn = H.hoogte(v[raak])[1]
                stap = np.zeros((n, 3))
                stap[raak] = np.minimum(rest[raak] + 0.0003, 0.004)[:, None] * nn
                v = v + stap
                if naam == "haar":  # de rijen ervoor en erna gaan half mee, zodat er geen bult komt
                    for k in np.unique(kaart[raak[~vlak[raak]]]):
                        i = np.flatnonzero(kaart == k).reshape(-1, 2)
                        v[i[1:]] += 0.5 * stap[i[:-1]]
                        v[i[:-1]] += 0.5 * stap[i[1:]]
                v = zonder_knik(H, v, kaart, vlak)
        if naam == "haar":  # elk plukbot 16 graden om x en z: wat dan in de huid zakt, krijgt een kleiner deel van het bot
            import bpy

            for ronde in range(12):
                diepst = np.zeros(n)
                for as_ in "xz":
                    for graden in (16, -16):
                        x = v.copy()
                        for nr, (_, kop, staart, _) in enumerate(pb):
                            M = np.eye(4)
                            M[:3, :3], M[:3, 3] = np.array(bpy.types.Bone.MatrixFromAxisRoll((staart - kop).tolist(), 0.0)), kop
                            Q = pluk_draai({"b": (M,)}, "b", as_, graden)
                            i = np.flatnonzero(np.maximum(q["pluk"], 1) == nr + 1)
                            x[i] += ((1 - volg[i]) * b[i])[:, None] * (v[i] @ Q[:3, :3].T + Q[:3, 3] - v[i])
                        diepst = np.maximum(diepst, standen[0].meet(x)[0])
                fout = np.flatnonzero((diepst > 0.0014) & (b > 0) & ~vlak)
                print("    zwaai ronde", ronde, "punten dieper dan 1,4 mm:", len(fout), "diepst mm", (diepst.max() * 1e3).round(1), flush=True)
                if not len(fout):
                    break
                for k in np.unique(kaart[fout]):
                    i = np.flatnonzero(kaart == k).reshape(-1, 2)
                    rem = np.where((diepst[i] > 0.0014).any(1), 0.72, 1.0)
                    rem = np.minimum.reduce([rem, np.r_[1, 0.5 + 0.5 * rem[:-1]], np.r_[0.5 + 0.5 * rem[1:], 1]])
                    b[i] *= rem[:, None]
        # samenvoegen tot hoogstens vier botten
        kol = [np.full(n, h_)] + ([len(namen) + np.maximum(q["pluk"], 1) - 1] if naam == "haar" else []) + list(top.T)
        g = [(1 - volg) * (1 - b)] + ([(1 - volg) * b] if naam == "haar" else []) + list((volg[:, None] * gt).T)
        G = np.zeros((n, len(namen) + len(koppen)), np.float32)
        for k, w in zip(kol, g):
            np.add.at(G, (np.arange(n), k), w)
        bot = np.argsort(-G, 1)[:, :4]
        g = np.take_along_axis(G, bot, 1)
        q.update(v=v, bot4=bot, gew4=g / g.sum(1, keepdims=True), volg=volg, buig=b)
        np.savez(p.w("kaarten_" + naam + ".npz"), **q)


# ================================================================ in Blender


DEKKEND = 0.6


def haarmateriaal(naam="LV01_haarstreng"):
    """Principled Hair met de kleur per punt uit het attribuut `kleur`, voor DEKKEND deel gemengd met een gewone shader: vuil, vettig
    haar laat minder licht door, en licht haar op een lichte huid zou anders de kleur van de huid overnemen."""
    import bpy

    m = bpy.data.materials.new(naam)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    uit, h, a = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfHairPrincipled"), nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "kleur"
    h.model, h.parametrization = "CHIANG", "COLOR"
    for k, v in (("Roughness", 0.34), ("Radial Roughness", 0.42), ("Coat", 0.0), ("IOR", 1.38), ("Random Roughness", 0.25)):
        h.inputs[k].default_value = v
    i = nt.nodes.new("ShaderNodeHairInfo")
    nt.links.new(i.outputs["Random"], h.inputs["Random"])
    nt.links.new(a.outputs["Color"], h.inputs["Color"])
    b, mix = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeMixShader")
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value, mix.inputs[0].default_value = 0.5, 0.35, DEKKEND
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    for x, y in ((h.outputs[0], mix.inputs[1]), (b.outputs[0], mix.inputs[2]), (mix.outputs[0], uit.inputs["Surface"])):
        nt.links.new(x, y)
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
    alle = [b.name for b in sk.data.bones if b.name.split("LV01_haar_")[0]] + [n for n, *_ in botten]
    g = np.round(q["gew4"].astype(float) * 4096) / 4096
    g[np.arange(len(g)), g.argmax(1)] += 1 - g.sum(1)  # samen precies 1
    for k in np.unique(q["bot4"][g > 0]):
        o.vertex_groups.new(name=alle[k])
    for i in range(len(g)):
        for k, w in zip(q["bot4"][i], g[i]):
            if w > 0:
                o.vertex_groups[alle[k]].add([i], w, "REPLACE")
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
            o.data.attributes.new("buig", "FLOAT", "POINT").data.foreach_set("value", buig_rem(Huid(p), d[n]["X"], d[n]["pluk"], [k for _, k, _, _ in botten]).astype(np.float32).ravel())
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
    tijdelijk = p.werkblend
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


def stap_kijk2(p, wat=("strengen", "kaarten")):
    """Alleen om te proberen: strengen naast kaarten uit de gemaakte blend, met de referentie eronder."""
    from samen_arm import paneel

    n = int(os.environ.get("HAAR_N", 480))
    sc, neem, sk = opstelling(p, p.werkblend)
    sc.cycles.samples = int(os.environ.get("HAAR_SPP", 16))
    if "gezicht" in wat:
        rijen = []
        for w in ("strengen", "kaarten"):
            zichtbaar(w)
            rijen.append([neem((0, -0.1, z), h, 0, 0, True, int(n * 1.27), n) for z, h in ((1.592, 0.052), (1.690, 0.070))] + [neem((0, -0.07, 1.63), 0.095, -90, 0, True, int(n * 1.27), n)])
        paneel(rijen, [[w] * 3 for w in ("strengen", "kaarten")], p.w("kijk2_gezicht.jpg"))
        return
    rijen = []
    for w in wat:
        zichtbaar(w)
        rijen.append([neem((0, -0.02, 1.67), 0.165, a, 0, True, n, n) for _, a in KANTEN])
    rijen.append([refhoofd(k, n, 0.165) for k, _ in KANTEN])
    paneel(rijen, [[w + ", " + n for n, _ in KANTEN] for w in (*wat, "referentie")], p.w("kijk2.jpg"))


def stap_kijk(p, wat=("rondom",)):
    """Alleen om te proberen: de strengen op het bronbestand, zonder iets te bewaren."""
    import bpy
    from samen_arm import paneel

    n = int(os.environ.get("HAAR_N", 480))
    sc, neem, sk = opstelling(p, p.bron)
    sc.cycles.samples = int(os.environ.get("HAAR_SPP", 16))
    bpy.data.objects["LV01_T_haar_voorlopig"].hide_render = True
    mat = haarmateriaal()
    for naam in NAMEN:
        maak_strengen(naam, p.lees("strengen_" + naam), mat, sc.collection)
    if "rondom" in wat:
        st = [neem((0, -0.02, 1.67), 0.165, a, 0, True, n, n) for _, a in KANTEN]
        paneel([st, [refhoofd(k, n, 0.165) for k, _ in KANTEN]], [[k for k, _ in KANTEN]] * 2, p.w("kijk_rondom.jpg"))
    if "gezicht" in wat:
        vakken = ((0.0, 1.592, 0.052), (0.0, 1.690, 0.070))
        zij = [neem((0, -0.09, z), h, -90, 0, True, int(n * 1.27), n) for z, h in ((1.585, 0.060), (1.690, 0.045))]
        paneel([[neem((x, -0.1, z), h, 0, 0, True, int(n * 1.27), n) for x, z, h in vakken] + zij[:1], [refgezicht(x, z, h, int(n * 1.27), n) for x, z, h in vakken] + zij[1:]], [["voren", "brouw", "opzij"], ["ref", "ref", "brouw opzij"]], p.w("kijk_gezicht.jpg"))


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

    def meet(self, q, alleen=("huid", "lijf", "arm")):
        """Diepte per punt (0 = erbuiten) en waarin; lijf = lichaam met kleren."""
        diep, waar = np.zeros(len(q)), np.full(len(q), "", dtype="U5")
        for naam in alleen:
            kd, n, st, nr = self.nu[naam]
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
    return {"punten": int(m.sum()), "diepst_mm": round(float(diep.max() * 1e3), 1), **({"in": {str(w): int((waar[m] == w).sum()) for w in np.unique(waar[m])}} if m.any() else {})}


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


def stap_kleur(p):
    """Gemiddelde kleur van haar, baard en wenkbrauwen in de render: strengen tegenover kaarten, zelfde camera en licht.

    Elk deel wordt apart getoond. Wat verschilt van het kale hoofd is het masker; de kleur wordt gemiddeld over de beeldpunten waar
    zowel de strengen als de kaarten te zien zijn, en ook over het eigen masker van elk. Kleur in sRGB, 0 tot 255."""
    import bpy

    sc, neem, sk = opstelling(p, p.werkblend)
    sc.cycles.samples = 24
    lin = lambda a: np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    uit = {"uitleg": "gemiddelde sRGB (0-255) voren en opzij; samen = waar strengen en kaarten allebei te zien zijn; factor = lineair strengen / kaarten"}
    kijk = {"haar": ((0, -0.02, 1.67), 0.165, 300, 300), "baard": ((0, -0.06, 1.59), 0.075, 300, 300), "wenkbrauwen": ((0, -0.08, 1.69), 0.070, 420, 200)}
    for n, (mid, half, b_, h_) in kijk.items():
        som = {k: [] for k in ("strengen", "kaarten", "strengen_eigen", "kaarten_eigen")}
        dek = []
        for az in (0, -90):
            im = {}
            for wat in ("kaal", "strengen", "kaarten"):
                zichtbaar("niets")
                if wat != "kaal":
                    bpy.data.objects[NAMEN[n] + ("_kaarten" if wat == "kaarten" else "")].hide_render = False
                im[wat] = neem(mid, half, az, 0, True, b_, h_)
            m = {w: np.abs(im[w] - im["kaal"]).max(2) > 0.07 for w in ("strengen", "kaarten")}
            samen = m["strengen"] & m["kaarten"]
            for w in m:
                som[w].append(im[w][samen])
                som[w + "_eigen"].append(im[w][m[w]])
            dek.append([int(m["strengen"].sum()), int(m["kaarten"].sum()), int(samen.sum())])
        g = {k: np.concatenate(v).mean(0) for k, v in som.items()}
        f = np.concatenate([lin(v) for v in som["strengen"]]).mean(0) / np.concatenate([lin(v) for v in som["kaarten"]]).mean(0)
        uit[n] = {**{k: (v * 255).round(1).tolist() for k, v in g.items()}, "verschil": ((g["kaarten"] - g["strengen"]) * 255).round(1).tolist(), "verschil_eigen_masker": ((g["kaarten_eigen"] - g["strengen_eigen"]) * 255).round(1).tolist(),
                  "factor": f.round(3).tolist(), "beeldpunten_strengen_kaarten_samen_voren_opzij": dek}  # fmt: skip
        print("  ", n, uit[n], flush=True)
    p.cijfers(kleur_strengen_tegen_kaarten=uit)


def stap_meten(p):
    import bpy
    from PIL import Image

    uit = {}
    bpy.ops.wm.open_mainfile(filepath=p.bron)
    oud, botten0 = afdruk()
    bpy.ops.wm.open_mainfile(filepath=p.werkblend)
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
        uit["strengen"][naam] = {"strengen": len(X), "punten": int(X.shape[0] * K), "lengte_mm_1_50_99": np.percentile(lang, [1, 50, 99]).round(1).tolist(), "wortel_tot_huid_grootste_mm": round(float(a.max()), 4), "dieper_dan_0.5_mm": kort(d, w, 0.0005),
                                 "per_deel_dieper_dan_0.5_mm": {k: kort(*diep.meet(X.reshape(-1, 3), (k,)), 0.0005) for k in ("huid", "lijf", "arm")}}  # fmt: skip
        print("  ", naam, uit["strengen"][naam], flush=True)
    c = bpy.data.objects[NAMEN["haar"]].data
    uit["strengen"][NAMEN["haar"]]["strengen_per_pluk"] = np.bincount(L._haal(c.attributes["pluk"].data, "value", 1, np.int32), minlength=13)[1:].tolist()

    # ---- kaarten
    kaart, tussen, alle = {}, {}, namen + [n for n in botten1 if n not in botten0]
    uit["kaarten"] = {}
    from samen_arm import gewichten_van

    for n, naam in NAMEN.items():
        o = bpy.data.objects[naam + "_kaarten"]
        q = L._haal(o.data.vertices, "co", 3, np.float32).astype(float)
        b, g = gewichten_van(o, alle)
        kaart[n] = (q, b, g)
        tussen[n] = L._haal(o.data.loops, "vertex_index", 1, np.int32).reshape(-1, 3)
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

    # hoe ver mag elk plukbot draaien voor een kaartpunt meer dan 2 mm in de huid, het lijf of de arm zakt? In stappen van 1 graad.
    uit["grenzen_graden"] = {"uitleg": "grootste hoek (0-25) om de eigen x- of z-as van het bot, hoofd in rust, waarbij geen kaartpunt van die pluk meer dan 2 mm in huid, lijf of arm zakt; 25 = grens van de meting", **{n: {} for n in plukbot}}
    hoort = {n: ((b == i) & (g > 0)).any(1) for n, i in zip(plukbot, van)}
    for as_ in "xz":
        for teken in (1, -1):
            vrij = {n: 25 for n in plukbot}
            for graden in range(1, 26):
                Dp = np.tile(np.eye(4), (len(alle), 1, 1))
                for n in plukbot:
                    Dp[alle.index(n)] = pluk_draai(botten1, n, as_, teken * graden)
                d = diep.meet(R.vervorm(q, b, g, Dp))[0]
                for n in plukbot:
                    if vrij[n] == 25 and d[hoort[n]].max() > 0.002:
                        vrij[n] = graden - 1
            for n in plukbot:
                uit["grenzen_graden"][n][as_ + ("+" if teken > 0 else "-")] = vrij[n]
    print("   grenzen", {n: list(k.values()) for n, k in uit["grenzen_graden"].items() if n != "uitleg"}, flush=True)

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
            dv = diep.meet(R.vervorm(q, b, g, Da)[tussen[n]].mean(1))[0]  # en het midden van elke driehoek
            uit["standen"][naam][n]["midden_van_vlakken"] = {"dieper_dan_3_mm": int((dv > 0.003).sum()), "diepst_mm": round(float(dv.max() * 1e3), 1)}
            uit["standen"][naam]["van"][n] = len(q)
        print("   stand", naam, {n: uit["standen"][naam][n] for n in NAMEN}, flush=True)
    doel = {"haar": 1.0, "baard": 0.6}  # wat ronde 2 haalde
    uit["doel_standen"] = {n: {"grens_mm": m, "standen_niet_gehaald": {s: k[n]["diepst_mm"] for s, k in uit["standen"].items() if k[n]["diepst_mm"] > m}} for n, m in doel.items()}
    print("   doel", uit["doel_standen"], flush=True)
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
    sc, neem, sk = opstelling(p, p.werkblend, donker=(1, 1, 1))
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


# ================================================================ vergelijken met de referentie en met ronde 2


def lineair(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def naar_srgb(a):
    return np.where(a <= 0.0031308, 12.92 * a, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)


def linten(o):
    """De lintkaarten van een object, elk (n, 2, 3); de schillen niet."""
    f = L._haal(o.data.loops, "vertex_index", 1, np.int32).reshape(-1, 3)
    v = L._haal(o.data.vertices, "co", 3, np.float32).astype(float)
    nr = np.arange(len(v))
    while True:  # punten die via driehoeken aan elkaar zitten, vormen een kaart
        laagst = nr[f].min(1)
        nieuw = nr.copy()
        for k in range(3):
            np.minimum.at(nieuw, f[:, k], laagst)
        if (nieuw == nr).all():
            break
        nr = nieuw
    punten, vlakken = np.bincount(nr, minlength=len(v)), np.bincount(nr[f[:, 0]], minlength=len(v))
    uit = []
    for k in np.flatnonzero((punten >= 6) & (punten % 2 == 0) & (vlakken == punten - 2)):  # een lint; de schillen hebben meer vlakken dan punten
        Q = v[nr == k].reshape(-1, 2, 3)
        if len(Q) <= 12:
            uit.append(Q)
    return uit


def kaart_knikken(o):
    """Per lintkaart de grootste hoek (graden) tussen twee opeenvolgende stukken van de hartlijn, en van de randen."""
    Q = linten(o)
    hart, rand = [hoeken(q.mean(1)).max() for q in Q], [max(hoeken(q[:, 0]).max(), hoeken(q[:, 1]).max()) for q in Q]
    h, r = np.array(hart), np.array(rand)
    return {"kaarten": len(h), "grootste_graden": round(float(h.max()), 1), "mediaan_van_grootste": round(float(np.median(h)), 1), "kaarten_boven_25": int((h > 25).sum()), "langs_de_randen_grootste": round(float(r.max()), 1), "langs_de_randen_kaarten_boven_25": int((r > 25).sum())}


def voor_de_wand(im, schaal, mid, oog):
    """Masker van alles wat afsteekt tegen de achtergrond."""
    h, b = im.shape[:2]
    y, x = np.mgrid[:h, :b]
    X, Z = (x - mid) * schaal, OOG + (oog - y) * schaal
    # achtergrond: een vlak van de tweede graad door de lege delen van het beeld, want de wand van de referentie verloopt
    A = np.stack([X * 0 + 1, X, Z - 1.7, X * X, X * (Z - 1.7), (Z - 1.7) ** 2], -1)
    leeg = ((np.abs(X) > 0.150) & (np.abs(X) < 0.26) & (Z > 1.66)) | ((Z > 1.832) & (np.abs(X) < 0.26))
    wand = A @ np.linalg.lstsq(A[leeg], im[leeg], rcond=None)[0]
    return np.abs(im - wand).max(2) > max(0.07, 4 * float(np.abs(im - wand).max(2)[leeg].std()))


def sik_opzij(im, schaal, mid, oog):
    """De sik van opzij, tegen de wand: hoe ver hij onder de lip (z 1,599) hangt en hoe diep hij is op drie hoogtes."""
    vol = voor_de_wand(im, schaal, mid, oog)
    d = {}
    for z in np.arange(1.595, 1.500, -schaal):
        d[z] = vol[int(round(oog + (OOG - z) / schaal)), int(mid + 0.070 / schaal) : int(mid + 0.118 / schaal)].sum() * schaal * 1e3
    laag = lambda mm: next((z for z in d if z < 1.575 and d[z] < mm), 1.5)
    return {"lengte_onder_de_lip_mm": round((1.599 - laag(4.0)) * 1e3, 1), "diep_mm": {f"{z:.3f}": round(float(min(d.items(), key=lambda q: abs(q[0] - z))[1]), 1) for z in (1.570, 1.560, 1.550)}}


def steil(o, boven=1.745):
    """Deel van de haarpunten bovenop (wortel boven `boven`) dat voorbij een derde van de lengte steiler dan 35 graden omhoog wijst."""
    if o.type == "CURVES":
        X = L._haal(o.data.attributes["position"].data, "vector", 3, np.float32).astype(float).reshape(len(o.data.curves), -1, 3)
        X = [x for x in X if x[0, 2] > boven and np.linalg.norm(np.diff(x, axis=0), axis=1).sum() > 0.062]  # zonder de korte onderlaag
    else:
        X = [Q.mean(1) for Q in linten(o) if Q[0, 0, 2] > boven]
    deel, max_ = [], []
    for x in X:
        x = op_lengte(x[None], 31, np.linalg.norm(np.diff(x, axis=0), axis=1).sum())[0][0]
        h = np.degrees(np.arcsin(np.clip(E(np.diff(x, axis=0))[10:, 2], -1, 1)))
        deel.append((h > 35).mean())
        max_.append((h > 35).mean() > 0.1)
    return {"lokken_of_haren": len(X), "deel_punten_steiler_dan_35": round(float(np.mean(deel)), 4), "lokken_of_haren_met_meer_dan_10_procent_steil": int(sum(max_))}


def boven_schedel(im, schaal, mid, oog, schedel, plekken):
    """Hoogte (mm) van het haar boven de kale schedel op een rij plaatsen dwars in beeld: de dichte massa en de buitenste haren."""
    vol = voor_de_wand(im, schaal, mid, oog)
    uit = {}
    for t, s in zip(plekken, schedel):
        k = vol[:, int(round(mid + (t - 0.005) / schaal)) : int(round(mid + (t + 0.005) / schaal)) + 1].mean(1)
        k = k[: int(oog - (s - OOG) / schaal) + 3]
        dik = np.convolve(k, np.ones(3) / 3, "same")
        los, dicht = np.flatnonzero(k > 0.10), np.flatnonzero(dik > 0.65)
        z = lambda i: round(float((OOG + (oog - i) * schaal - s) * 1e3), 1)
        uit[f"{t * 1e3:+.0f}"] = {"dicht": z(dicht[0]) if len(dicht) else 0.0, "buitenste": z(los[0]) if len(los) else 0.0}
    return uit


BAARDHOOGTES = (1.584, 1.578, 1.571, 1.564, 1.557)


def baardmaat(im, schaal, mid, oog):
    """Breedte en onderkant van de baard uit een beeld van voren op 0,27 mm per beeldpunt. Baardhaar geeft veel fijne lijntjes, de hals
    en de wang niet: een plek telt mee als de fijne structuur er sterk genoeg is. Voor referentie en render dezelfde rekensom."""
    from scipy.ndimage import gaussian_filter as vaag

    g = im.mean(2)
    e = vaag(np.abs(g - vaag(g, 2.5)), 6)
    rij = lambda z: int(round(oog + (OOG - z) / schaal))
    kol = lambda x: int(round(mid + x / schaal))
    kaal = np.median(np.concatenate([e[rij(1.545) : rij(1.530), kol(-0.040) : kol(-0.024)].ravel(), e[rij(1.545) : rij(1.530), kol(0.024) : kol(0.040)].ravel()]))  # de hals
    sterk = np.percentile(e[rij(1.588) : rij(1.566), kol(-0.018) : kol(0.018)], 60)
    grens = kaal + 0.42 * (sterk - kaal)
    uit = {}
    for z in BAARDHOOGTES:
        r = e[rij(z) - 4 : rij(z) + 5, kol(-0.046) : kol(0.046)].mean(0) > grens
        i = np.flatnonzero(r)
        delen = np.split(i, np.flatnonzero(np.diff(i) * schaal > 0.005) + 1)  # een gat van meer dan 5 mm: daarna is het geen baard meer (koorden, losse lokken)
        i = max(delen, key=len)
        uit[f"breed_{z:.3f}_mm"] = round(float((i[-1] - i[0] + 1) * schaal * 1e3), 1) if len(i) else 0.0
    k = (e[rij(1.600) : rij(1.500), kol(-0.016) : kol(0.016)] > grens).mean(1)
    uit["onderkant_dicht_z"] = round(1.600 - np.flatnonzero(k > 0.5)[-1] * schaal, 4)
    uit["lengte_onder_de_lip_mm"] = round((1.599 - uit["onderkant_dicht_z"]) * 1e3, 1)
    r5 = [(e[rij(z) - 1 : rij(z) + 2, kol(-0.020) : kol(0.020)].mean(0) > grens).sum() * schaal > 0.005 for z in np.arange(1.575, 1.520, -schaal)]
    uit["punt_onder_de_lip_mm"] = round((1.599 - (1.575 - (r5.index(False) if False in r5 else len(r5)) * schaal)) * 1e3, 1)
    return uit


# vakken voor de kleur: midden (x of -y - 0.02, z) en halve maat, in meters, van voren en van opzij
KLEURVAK = {"baard": (("voren", (-0.020, 0.020), (1.565, 1.585)),), "snor": (("voren", (-0.022, 0.022), (1.612, 1.622)),), "haar_boven": (("voren", (-0.045, 0.045), (1.786, 1.800)),), "haar_opzij": (("opzij", (-0.070, 0.0), (1.72, 1.78)),), "voorhoofd": (("voren", (-0.030, 0.030), (1.73, 1.75)),)}


def vakkleur(beelden):
    """Gemiddelde kleur van de lichtste 30 % beeldpunten in elk vak (dat zijn de haren, niet de huid of de schaduw ertussen)."""
    uit = {}
    for naam, lijst in KLEURVAK.items():
        v = []
        for kant, xs, zs in lijst:
            im, schaal, mid, oog = beelden[kant]
            v.append(im[int(oog + (OOG - zs[1]) / schaal) : int(oog + (OOG - zs[0]) / schaal), int(mid + xs[0] / schaal) : int(mid + xs[1] / schaal)].reshape(-1, 3))
        v = np.concatenate(v)
        licht = v[v.mean(1) >= np.percentile(v.mean(1), 70)]
        a, c = lineair(v).mean(0), lineair(licht).mean(0)
        uit[naam] = {"gemiddeld": (naar_srgb(a) * 255).round().tolist(), "haren": (naar_srgb(c) * 255).round().tolist(), "lin": a if naam == "voorhoofd" else c}
    return uit


def kleurmaat(uit, ref):
    """Verzadiging van baard en haar, en de kleur van de referentie omgerekend naar het licht van de render (de huid van het voorhoofd is de ijkplek)."""
    for d in (uit, ref):
        for v in d.values():
            v["verzadiging"] = round(float(1 - naar_srgb(v["lin"][2]) / naar_srgb(v["lin"][0])), 3)
    f = uit["voorhoofd"]["lin"] / ref["voorhoofd"]["lin"]
    for n, v in ref.items():
        uit[n]["referentie_in_ons_licht"] = (naar_srgb(np.clip(v["lin"] * f, 0, 1)) * 255).round().tolist()
        uit[n]["verschil"] = (np.array(uit[n]["haren"]) - uit[n]["referentie_in_ons_licht"]).tolist()
        uit[n]["verschil_ruw"] = (np.array(uit[n]["haren"]) - v["haren"]).tolist()


NEKVAK = ((-0.045, 0.045), (1.645, 1.745))  # x en z van achteren: van onder de kale kruin tot de haargrens in de nek


def stap_vergelijk(p, wie=("v2", "v3", "v4")):
    """De punten van ronde 3 en 4: de vorige rondes en deze ronde met dezelfde rekensom naast de referentie; alles in cijfers.json."""
    import bpy
    from PIL import Image

    open_ = lambda f: np.asarray(Image.open(REFS + "referenties-23dec/" + f).convert("RGB")) / 255.0
    ref = {"voren": (open_("LV01-voor.png"), 1.22e-3, 517, 126), "opzij": (open_("LV01-zij.png"), 1.21e-3, 507, 139.6), "gezicht": (open_("LV01-gezicht.png"), 0.27e-3, 543, 507)}
    hv = p.lees("huid")["v"]
    plek = {"voren": np.arange(-0.060, 0.061, 0.020), "opzij": np.arange(-0.060, 0.061, 0.020)}  # x, en van opzij -y - 0.02 (voorkant rechts)
    dwars = {"voren": hv[:, 0], "opzij": -(hv[:, 1] + 0.02)}
    schedel = {k: [hv[np.abs(dwars[k] - t) < 0.004, 2].max() for t in v] for k, v in plek.items()}
    uit = {"uitleg": {"knik": "grootste hoek tussen twee opeenvolgende stukken van een kaart", "hoogte": "mm boven de schedel van ons model, per plaats dwars in beeld (mm); opzij is + het gezicht", "baard": "van voren, 0,27 mm per beeldpunt; lengte = tot waar de massa minstens 16 mm breed is, punt = tot waar ze minstens 5 mm breed is", "steil_bovenop": "haar met de wortel boven z 1,745, voorbij een derde van de lengte", "kleur": "sRGB 0-255; haren = lichtste 30 % van het vak; referentie_in_ons_licht = referentie maal de factor die de huid van het voorhoofd gelijk maakt",
                      "nek": "deel van de beeldpunten in de nek (x +-45 mm, z 1,645 tot 1,745, van achteren) waar haar voor de huid zit"},
           "referentie": {"hoogte": {k: boven_schedel(*ref[k][:2], *ref[k][2:], schedel[k], plek[k]) for k in plek}, "baard": baardmaat(*ref["gezicht"]), "sik_opzij": sik_opzij(*ref["opzij"])}}  # fmt: skip
    oude = {}
    f = os.path.join(p.uit, "cijfers.json")
    if os.path.exists(f):
        oude = json.load(open(f)).get("vergelijking", {})
    for naam in ("v2", "v3", "v4"):
        if naam not in wie:
            if naam in oude:
                uit[naam] = oude[naam]
            continue
        blend = VORIGE[naam] + f"personage_haar_{naam}.blend" if naam in VORIGE else p.werkblend
        sc, neem, sk = opstelling(p, blend)
        sc.cycles.samples = 20
        d = uit[naam] = {"knik": {o.name: kaart_knikken(o) for o in (bpy.data.objects[n + "_kaarten"] for n in NAMEN.values())}}
        d["steil_bovenop"] = {"strengen": steil(bpy.data.objects[NAMEN["haar"]]), "kaarten": steil(bpy.data.objects[NAMEN["haar"] + "_kaarten"])}
        for wat in ("strengen", "kaarten"):
            zichtbaar(wat)
            q = d[wat] = {"hoogte": {}}
            be = {}
            for kant, az in (("voren", 0), ("opzij", -90)):
                n, fijn = 440, 2
                schaal = ref[kant][1]
                im = neem((0, -0.02, OOG), n * schaal / 2, az, 0, True, n * fijn, n * fijn).reshape(n, fijn, n, fijn, 3).mean((1, 3))
                be[kant] = (im, schaal, n / 2, n / 2)
                q["hoogte"][kant] = boven_schedel(*be[kant], schedel[kant], plek[kant])
            q["sik_opzij"] = sik_opzij(*be["opzij"])
            im = neem((0, -0.1, 1.590), 0.27e-3 * 260, 0, 0, True, 1040, 1040).reshape(520, 2, 520, 2, 3).mean((1, 3))
            q["baard"] = baardmaat(im, 0.27e-3, 260, 260 + (1.590 - OOG) / 0.27e-3)
            kl, rk = vakkleur(be), vakkleur(ref)
            kleurmaat(kl, rk)
            q["kleur"] = {n: {k: v for k, v in w.items() if k != "lin"} for n, w in kl.items()}
            uit["referentie"]["kleur"] = {n: {k: v for k, v in w.items() if k != "lin"} for n, w in rk.items()}
        # nek: alles behalve het haar wordt een gat in het beeld; wat dekkend blijft, is haar
        sc.render.film_transparent, sc.render.image_settings.color_mode = True, "RGBA"
        for o in bpy.data.objects:
            if o.type in ("MESH", "CURVES", "CURVE") and not any(o.name.startswith(n) for n in NAMEN.values()):
                o.is_holdout = True
        for wat in ("strengen", "kaarten"):
            zichtbaar(wat)
            (x0, x1), (z0, z1) = NEKVAK
            neem((0, 0, (z0 + z1) / 2), (z1 - z0) / 2, 180, 0, True, 360, 400)
            a = np.asarray(Image.open(p.w("beeld.png")))[..., 3] / 255.0
            d[wat]["nek_bedekt"] = {"gemiddeld": round(float(a.mean()), 3), "onderste_helft": round(float(a[200:].mean()), 3), "beeldpunten_meer_huid_dan_haar": round(float((a < 0.5).mean()), 3)}
        print("  ", naam, json.dumps(d), flush=True)
    print("   referentie", json.dumps(uit["referentie"]), flush=True)
    p.cijfers(vergelijking=uit)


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


def zet_stand(p, sk, naam):
    """Zet het skelet in een van de gemeten standen; geeft de matrix van head ten opzichte van rust."""
    import bpy
    from mathutils import Matrix

    Kp = p.lees("skelet")
    namen, D = Kp["namen"].tolist(), Kp["D"][Kp["standen"].tolist().index(naam)]
    for i, n in enumerate(namen):
        M0 = np.array(sk.data.bones[n].matrix_local)
        o = Kp["ouder"][i]
        sk.pose.bones[n].matrix_basis = Matrix(np.linalg.inv((D[o] if o >= 0 else np.eye(4)) @ M0) @ D[i] @ M0)
    bpy.context.view_layer.update()
    return D[namen.index("head")]


def stap_beelden(p, wat=("haar", "baard", "kaarten", "plukken", "oud", "heel", "vorige")):
    import bpy
    from samen_arm import paneel

    blend = p.werkblend
    bewaar = lambda rijen, titels, naam: paneel(rijen, titels, os.path.join(p.beelden, naam + ".jpg"))
    M, H_ = (0, -0.02, 1.67), 0.165
    sc, neem, sk = opstelling(p, blend)
    n = 700
    rond = lambda: [neem(M, H_, a, 0, True, n, n) for _, a in KANTEN]
    if {"haar", "kaarten", "vorige"} & set(wat):
        sc.cycles.samples = int(os.environ.get("HAAR_SPP", 48))
        zichtbaar("strengen")
        st = rond()
        refs = [refhoofd(k, n, H_) for k, _ in KANTEN]
        if "haar" in wat:
            bewaar([st, refs], [["strengen, " + k for k, _ in KANTEN], ["referentie " + k for k, _ in KANTEN]], "haar_naast_referentie")
        if {"kaarten", "vorige"} & set(wat):
            zichtbaar("kaarten")
            ka = rond()
            bewaar([st, ka], [["strengen, " + k for k, _ in KANTEN], ["kaarten, " + k for k, _ in KANTEN]], "kaarten_naast_strengen")
        if "vorige" in wat:  # de vorige rondes uit hun eigen blad: zelfde camera, zelfde licht, zelfde grootte
            from PIL import Image

            for r_, (w, nu) in enumerate((("strengen", st), ("kaarten", ka))):
                rijen, titels = [refs], [["referentie, " + k for k, _ in KANTEN]]
                for v, map_ in VORIGE.items():
                    blad = np.asarray(Image.open(map_ + "beelden/kaarten_naast_strengen.jpg").convert("RGB")) / 255.0
                    assert blad.shape[:2] == (2 * (n + 26), 4 * (n + 4)), blad.shape
                    rijen.append([blad[r_ * (n + 26) + 22 :][:n, k * (n + 4) :][:, :n] for k in range(4)])
                    titels.append([f"{w}, ronde {v[1:]}, {k}" for k, _ in KANTEN])
                bewaar(rijen + [nu], titels + [[f"{w}, ronde 4, {k}" for k, _ in KANTEN]], w + "_v2_v3_v4_referentie")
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
        stand_rij = []
        for s_ in ("ST_hurkzit", "hoofd_achterover_20"):
            mid = zet_stand(p, sk, s_) @ np.array([*M, 1.0])
            stand_rij += [neem(mid[:3], H_, a, 0, True, 620, 620) for a in (180, 90)]
        zet_stand(p, sk, "rust")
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
        bewaar([vals, [z[0] for z in zwaai], [z[1] for z in zwaai], stand_rij],
               [["plukken met hun bot, voren", "opzij", "achter", "achter van boven"]] + [[f"kaarten, {k}, {w}" for w in ("rust", "alle plukken +15 om x", "-15 om x", "+15 om z")] for k in ("driekwart", "achter")] + [[f"kaarten, {s_}, {k}" for s_ in ("ST_hurkzit", "hoofd_achterover_20") for k in ("achter", "opzij (links)")]], "plukken")  # fmt: skip
    if "heel" in wat:
        sc, neem, sk = opstelling(p, blend, donker=None)
        sc.cycles.samples = int(os.environ.get("HAAR_SPP", 40))
        rij = []
        for w in ("strengen", "kaarten"):
            zichtbaar(w)
            rij += [neem((0, 0, 0.92), 0.95, a, 2, True, 836, 1100) for a in (0, -42)]
        bewaar([rij], [["strengen, voren", "strengen, driekwart", "kaarten, voren", "kaarten, driekwart"]], "heel_personage")


def stap_bewaar(p):
    """Zet de blend in de uitvoermap; met --kopie gaat alles ook naar die (netwerk)map. Na tien seconden teruggelezen op controlesom."""
    import hashlib
    import shutil
    import time

    som = lambda f: hashlib.sha1(open(f, "rb").read()).hexdigest()
    if os.path.exists(p.blend):
        os.remove(p.blend)
    try:  # zelfde schijf: een harde koppeling spaart 250 MB
        os.link(p.werkblend, p.blend)
    except OSError:
        shutil.copyfile(p.werkblend, p.blend)
    paren = [(p.werkblend, p.blend)]
    if p.kopie:
        os.makedirs(os.path.join(p.kopie, "beelden"), exist_ok=True)
        namen = [os.path.basename(p.blend), "cijfers.json", "haar_kleur.png", "haar_data.png", "haar_strengen.abc"] + ["beelden/" + f for f in sorted(os.listdir(p.beelden))]
        for f in namen:
            shutil.copyfile(os.path.join(p.uit, f), os.path.join(p.kopie, f))
            if not f.endswith((".png", ".jpg")):  # beelden krijgen op de netwerkmap metadata bij
                paren.append((os.path.join(p.uit, f), os.path.join(p.kopie, f)))
    time.sleep(10)
    for a, b in paren:
        print("  teruggelezen", b, "gelijk:", som(a) == som(b), som(b), flush=True)


STAPPEN = {"haal": stap_haal, "groei": stap_groei, "kaarten": stap_kaarten, "gewicht": stap_gewicht, "bouw": stap_bouw, "abc": stap_abc, "meten": stap_meten, "kleur": stap_kleur, "vergelijk": stap_vergelijk, "beelden": stap_beelden, "bewaar": stap_bewaar, "kijk": stap_kijk, "kijk2": stap_kijk2}


def main(argv):
    import time

    argv, werk = list(argv), None
    if "--werk" in argv:
        i = argv.index("--werk")
        werk = argv[i + 1]
        del argv[i : i + 2]
    naam = "personage_haar_v4"
    if "--naam" in argv:
        i = argv.index("--naam")
        naam = argv[i + 1]
        del argv[i : i + 2]
    kopie = None
    if "--kopie" in argv:
        i = argv.index("--kopie")
        kopie = argv[i + 1]
        del argv[i : i + 2]
    p = Paden(*argv[:2], werk, naam)
    p.kopie = kopie
    for stap in argv[2:] or [k for k in STAPPEN if not k.startswith("kijk")]:
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        t = time.time()
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))
        if not stap.startswith(("kijk", "bewaar")):  # na bewaar verandert cijfers.json niet meer
            f = os.path.join(p.uit, "cijfers.json")
            oud = json.load(open(f)).get("duur_s", {}) if os.path.exists(f) else {}
            p.cijfers(duur_s={**oud, stap + (":" + wat if wat else ""): round(time.time() - t)})


if __name__ == "__main__":
    main(sys.argv[1:])
