"""Zet robotarm B (uit code) op het lichaam met de batterij en werkt de rechterschouder eronder af.

Stappen, los aan te roepen (elke stap leest wat de vorige in <uit>/werk zette):
    haal        mesh van het lichaam uit de invoer-blend halen
    opruimen    resten van de oude Tripo-arm rond het rechterarmsgat aanwijzen
    dicht       het gat sluiten met een kap van huid onder de leren lap, met eigen texture en gewichten
    arm         één blend: lichaam, batterij, arm B, skelet en standen; de slang loopt door tot onder de lap
    standen     doorsnijdingen, zicht in het gat en ruimte rond de slang, per stand (cijfers.json)
    beelden     schouder naast de referentie, alle standen, en close-ups

Draaien (bpy als module, zonder venster; extra nodig: scipy, embreex, pillow):
    python samen_arm.py <lichaam.blend> <robotarm_manny.blend> <map lichaam/rig> <uitvoermap> [stap ...]      zonder stap: alles
Naast de lichaam-blend hoort kaart.npz te liggen (lichaam_batterij.py maakt hem).

Hoe het gat dichtgaat:
 1. Alles met label `rest` binnen REIK van het schoudergewricht gaat weg, met een rafelrand huid. De armsboord van het hemd blijft.
 2. Binnen de rand die overblijft komt een nieuw net. Zijn diepte loopt vloeiend door vanaf de huid eromheen; onder de lap van de arm
    (10_leren_lap) ligt het ONDER_LAP dieper dan het leer, zodat het leer op huid ligt en er nergens doorheen steekt.
 3. Bestaande punten verschuiven niet. De kap heeft een eigen materiaal en texture (LV01_T_schouderkap), zodat de grote atlas
    ongemoeid blijft en een wijziging daarin van iemand anders gewoon te mengen is.
 4. Onder de lap volgt de huid het sleutelbeen, net als de lap; over UITLOOP meter gaat dat over in de gewichten die er stonden.
Alles is zonder toeval: twee keer draaien geeft dezelfde punten en driehoeken.
"""

import json
import math
import os
import sys

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [HIER, os.path.join(HIER, "robotarm")]

import bpy  # noqa: E402,F401  (brengt mathutils mee)
import lichaam_batterij as L  # noqa: E402
import lichaam_rig as R  # noqa: E402

J = np.array([-0.1901, 0.0256, 1.4358])  # schoudergewricht (kop van upperarm_r)
REIK = 0.170  # verder van J dan dit gaat er niets weg
RAFEL = 0.004  # strook huid langs het gat die meegaat
HUID_WEG = (((-0.022, 0.055), (1.30, 1.368)),  # y en z: het vlakke lapje en de rafels onder in de oksel
            ((-0.045, -0.016), (1.440, 1.478)),  # een omgeslagen flapje achter de oude beugel, voor aan de armsboord
            ((0.058, 0.120), (1.335, 1.470)),  # het smalle, diep liggende reepje huid achter: de kap sluit daar beter op de armsboord zelf aan
            )
STAP = 0.0016  # maat van een driehoek in de kap
ONDER_LAP = 0.0012  # huid onder de binnenkant van het leer
UITLOOP = 0.075  # afstand waarover de gewichten rond de lap overgaan
HALS = (1.45, 0.12)  # boven deze z en binnen deze |x| werkt de andere modelleur: blijft af (None: gewichten lopen ook daar door, zie samen_geheel.py)
VLAKBIJ = 0.006  # tot zover van de lap hangt de huid helemaal aan het sleutelbeen
SCHOUDER = 0.195  # verder van J dan dit veranderen er geen gewichten
ONDER_KAP = None  # npz met v1 en f van het nieuwe hoofd: de kap blijft er KAP_BOVEN boven
KAP_BOVEN = 0.0008
STANDEN_NIEUW = ()  # standen uit lichaam_rig.STANDEN waarvan de actie in de blend opnieuw gezet wordt
KAP = "LV01_T_schouderkap"
KAPTEX = 1024
HUID, HEMD, REST = L.HUID, L.HEMD, L.REST


class Paden:
    def __init__(self, blend, arm, rig, uit):
        self.bron, self.armblend, self.rig, self.uit = (os.path.abspath(v) for v in (blend, arm, rig, uit))
        self.kaart_oud = os.path.join(os.path.dirname(self.bron), "kaart.npz")
        self.rigpunten = os.path.join(self.rig, "werk", "punten.npz")
        self.werk, self.beelden = os.path.join(self.uit, "werk"), os.path.join(self.uit, "beelden")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)
        self.blend, self.kaart = os.path.join(self.uit, "lichaam_v3.blend"), os.path.join(self.uit, "kaart.npz")

    def w(self, naam):
        return os.path.join(self.werk, naam)

    def cijfers(self, **deel):
        f = os.path.join(self.uit, "cijfers.json")
        c = json.load(open(f)) if os.path.exists(f) else {}
        c.update(deel)
        json.dump(c, open(f, "w"), indent=1, ensure_ascii=False)


def assen():
    """Assen van de schouder: C naar de romp, OP omhoog, VOOR naar voren (dezelfde als in 10_schouderbasis)."""
    import armkit

    W = np.array(armkit.WERELD_NAAR_BOUW)[:3, :3].T
    return [W @ np.array(v) for v in armkit._basis_c()]


# ================================================================ stap haal


def stap_haal(p):

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    me = bpy.data.objects["LV01_T_lichaam"].data
    h = L._haal
    np.savez(p.w("mesh.npz"), co=h(me.vertices, "co", 3, np.float32), tri=h(me.loops, "vertex_index", 1, np.int32).reshape(-1, 3),
             uv=h(me.uv_layers[0].data, "uv", 2, np.float32).reshape(-1, 3, 2), cn=h(me.corner_normals, "vector", 3, np.float32).reshape(-1, 3, 3))  # fmt: skip
    for im in bpy.data.images:
        if im.name.split("_")[0] in ("Color", "ORM"):
            px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
            im.pixels.foreach_get(px)
            np.save(p.w(f"tex_{im.name.split('_')[0]}.npy"), np.round(px.reshape(im.size[1], im.size[0], 4)[:, :, :3] * 255).astype(np.uint8))
    lap = {}
    with bpy.data.libraries.load(p.armblend, link=False) as (van, naar):
        naar.objects = ["LV01_arm_10_leren_lap"]
    for o in naar.objects:
        o.data.calc_loop_triangles()
        lap = dict(co=np.array([o.matrix_basis @ v.co for v in o.data.vertices]), tri=np.array([t.vertices for t in o.data.loop_triangles]))
    np.savez(p.w("lap.npz"), **lap)


def lees(p):
    z = dict(np.load(p.w("mesh.npz")))
    z["lab"] = np.load(p.kaart_oud)["label"]
    z["nr"], z["eerste"] = L.las(z["co"])
    return z


# ================================================================ stap opruimen


def stap_opruimen(p):
    from scipy.spatial import cKDTree

    z = lees(p)
    x = z["co"][z["eerste"]].astype(float)
    c = z["co"][z["tri"]].mean(1)
    s = np.flatnonzero((np.linalg.norm(c - J, axis=1) < 0.25) & (c[:, 0] < 0))
    t, lb, c = z["nr"][z["tri"][s]], z["lab"][s], c[s].astype(float)
    nabij = np.linalg.norm(c - J, axis=1) < REIK
    e, _ = L.open_randen(t)
    mid = x[e].mean(1)
    rand = mid[np.linalg.norm(mid - J, axis=1) < REIK]
    d, _ = cKDTree(rand).query(c)
    zone = np.any([(c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1) for (y0, y1), (z0, z1) in HUID_WEG], 0)
    weg = nabij & ((lb == REST) | ((lb == HUID) & (c[:, 0] < -0.09) & ((d < RAFEL) | zone)))
    # Rafels en flarden: wat voor meer dan de helft door weggehaald gebied omringd is, gaat mee.
    boom = cKDTree(c)
    for _ in range(3):
        grens = np.flatnonzero(~weg & nabij & (cKDTree(c[weg]).query(c, distance_upper_bound=0.004)[0] < 0.004))
        deel = np.array([weg[b].mean() for b in boom.query_ball_point(c[grens], 0.0045)])
        weg[grens[deel > 0.55]] = True
    i, j = L.buren(t)
    for _ in range(12):
        tel = np.bincount(i, minlength=len(t)) + np.bincount(j, minlength=len(t))
        som = np.bincount(i, weg[j], len(t)) + np.bincount(j, weg[i], len(t))
        weg |= (som >= 2) & (tel == 3) & nabij
        weg &= ~((som <= 1) & (tel == 3) & (lb != REST))
    weg = L._zonder_knopen(t, weg, True)
    m = ~weg[i] & ~weg[j]
    deel = L.stukken(i[m], j[m], len(t))
    weg |= ~weg & nabij & (np.bincount(deel[~weg], minlength=len(t))[deel] < 2000)
    weg = L._zonder_knopen(t, weg, True)
    e, _ = L.open_randen(t[~weg])
    e = e[np.linalg.norm(x[e].mean(1) - J, axis=1) < REIK]
    lus = [r for r, dicht in L.lussen(e) if dicht]
    lus.sort(key=len, reverse=True)
    assert len(lus[0]) > 400 and sum(map(len, lus[1:])) < 200, f"onverwachte gaten: {[len(r) for r in lus]}"
    uit = np.zeros(len(z["tri"]), bool)
    uit[s[weg]] = True
    ver = float(np.linalg.norm(c[weg] - J, axis=1).max())
    print("  weg:", {int(a): int(b) for a, b in zip(*np.unique(lb[weg], return_counts=True))}, "; randen", [len(r) for r in lus], "punten; verst van het gewricht", round(ver, 3), flush=True)
    np.savez(p.w("opruimen.npz"), weg=uit, lus=np.array(lus[0]), bij=np.concatenate([[len(r)] + r for r in lus[1:]] or [[0]]))


# ================================================================ stap dicht


def binnen(u, q):
    """Welke punten q liggen in de veelhoek u? Even of oneven aantal kruisingen."""
    uit = np.zeros(len(q), bool)
    for a, b in zip(u, np.roll(u, -1, 0)):
        if a[1] != b[1]:
            m = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
            uit[m] ^= q[m, 0] < (b[0] - a[0]) * (q[m, 1] - a[1]) / (b[1] - a[1]) + a[0]
    return uit


def net_in_lus(u, stap):
    """Driehoeksnet in de gesloten veelhoek u (n, 2). De eerste n punten zijn de veelhoek zelf."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    from scipy.spatial import cKDTree

    a, b = u.min(0), u.max(0)
    rijen = np.arange(a[1], b[1], stap * math.sqrt(3) / 2)
    q = np.concatenate([np.stack([np.arange(a[0], b[0], stap) + (k % 2) * stap / 2, np.full(len(np.arange(a[0], b[0], stap)), r)], 1) for k, r in enumerate(rijen)])
    q = q[binnen(u, q)]
    q = q[cKDTree(u).query(q)[0] > stap * 0.62]
    alle = np.concatenate([u, q])
    n = len(u)
    pt, _, vl, orig, _, _ = delaunay_2d_cdt([Vector(v) for v in alle.tolist()], [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-9)
    assert len(pt) == len(alle), f"rand snijdt zichzelf ({len(pt)} - {len(alle)})"
    nr = np.array([o[0] for o in orig])
    t = nr[np.array(vl)]
    d1, d2 = alle[t[:, 1]] - alle[t[:, 0]], alle[t[:, 2]] - alle[t[:, 0]]
    om = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0] < 0
    t[om] = t[om][:, ::-1]
    return alle, t


def stap_dicht(p):
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    from scipy.sparse import diags
    from scipy.sparse.linalg import splu
    from scipy.spatial import cKDTree

    z, o, lap = lees(p), np.load(p.w("opruimen.npz")), np.load(p.w("lap.npz"))
    x = z["co"][z["eerste"]].astype(float)
    weg, lus = o["weg"], o["lus"]
    C, OP, VOOR = assen()
    A = np.stack([VOOR, OP, C], 1)  # plaatselijk: u voor, v omhoog, d diep
    loc = lambda q: (np.asarray(q, float) - J) @ A
    n = len(lus)
    rand = loc(x[lus])
    # In vlakke plattegrond moet de rand een gewone lus zijn; kleine terugslagen worden eerst gladgestreken.
    u = rand[:, :2].copy()
    for ronde in range(400):
        try:
            alle, t = net_in_lus(u, STAP)
            break
        except AssertionError:
            u = 0.5 * u + 0.25 * (np.roll(u, 1, 0) + np.roll(u, -1, 0))
    print("  rand gladgestreken in de plattegrond:", ronde, "keer, hoogstens", round(float(np.linalg.norm(u - rand[:, :2], axis=1).max() * 1e3), 2), "mm", flush=True)
    # De echte rand houdt zijn plek; binnenin loopt het verschil met de plattegrond uit.
    N = len(alle)
    dd = np.zeros((N, 2))
    dd[:n] = rand[:, :2] - u
    af, idx = cKDTree(u).query(alle)
    dd[n:] = dd[idx[n:]] * np.exp(-af[n:, None] / 0.004)
    vlak = alle + dd
    # Diepte: dunne plaat, vast op de rand en op de huid net erbuiten (daar loopt de helling door), en zacht op de lap.
    c = x[z["nr"][z["tri"]]].mean(1)
    huid = np.flatnonzero(~weg & (z["lab"] == HUID) & (np.linalg.norm(c - J, axis=1) < 0.16) & (c[:, 0] < -0.085))
    hl = loc(c[huid])
    van, _ = cKDTree(u).query(hl[:, :2])
    ring = hl[van < 0.012][::3]
    lc = loc(lap["co"])
    straal = L.Straal(lc @ np.eye(3), lap["tri"])
    # diepste kant van het leer: stralen van binnen naar buiten
    r = straal.scene.run(np.c_[vlak, np.full(N, 0.4)].astype(np.float32), np.tile(np.float32([0, 0, -1]), (N, 1)), output=1)
    onder = r["primID"] >= 0
    leer = np.where(onder, 0.4 - r["tfar"], np.nan)
    # raster van 2 mm: biharmonisch met datatermen
    h = 0.002
    g0 = np.floor(np.minimum(vlak.min(0), ring[:, :2].min(0) if len(ring) else vlak.min(0)) / h) * h - 2 * h
    gn = np.ceil((np.maximum(vlak.max(0), ring[:, :2].max(0)) - g0) / h).astype(int) + 3
    from scipy.sparse import coo_matrix, eye, kron

    def tweede(m):
        return diags([1.0, -2.0, 1.0], [-1, 0, 1], shape=(m, m)).tolil()

    Dx, Dy = tweede(gn[0]), tweede(gn[1])
    for D in (Dx, Dy):
        D[0], D[-1] = 0, 0
    Lx, Ly = kron(Dx.tocsr(), eye(gn[1])), kron(eye(gn[0]), Dy.tocsr())
    K = Lx.T @ Lx + Ly.T @ Ly + 2 * (Lx.T @ Ly)

    def B(q):
        f = (q - g0) / h
        i = np.clip(np.floor(f).astype(int), 0, gn - 2)
        f = f - i
        w = np.stack([(1 - f[:, 0]) * (1 - f[:, 1]), f[:, 0] * (1 - f[:, 1]), (1 - f[:, 0]) * f[:, 1], f[:, 0] * f[:, 1]], 1)
        k = np.stack([(i[:, 0] + a) * gn[1] + i[:, 1] + b for a, b in ((0, 0), (1, 0), (0, 1), (1, 1))], 1)
        return coo_matrix((w.ravel(), (np.repeat(np.arange(len(q)), 4), k.ravel())), shape=(len(q), gn[0] * gn[1])).tocsr()

    Br, Bh, Bi = B(rand[:, :2]), B(ring[:, :2]), B(vlak)
    plafond = np.full(N, np.inf)  # dieper mag de kap niet: daar ligt het nieuwe hoofd
    if ONDER_KAP:
        hf = np.load(ONDER_KAP)
        r = L.Straal(loc(hf["v1"]), hf["f"]).scene.run(np.c_[vlak, np.full(N, -0.4)].astype(np.float32), np.tile(np.float32([0, 0, 1]), (N, 1)), output=1)
        plafond = np.where(r["primID"] >= 0, r["tfar"] - 0.4 - KAP_BOVEN, np.inf)
    doel, gew = np.where(onder, leer + ONDER_LAP, 0.0), np.where(onder, 0.05, 0.0)
    for _ in range(12):  # waar de huid toch boven het leer uit zou komen, telt de lap zwaarder
        M = (K + 1.0 * Br.T @ Br + 0.6 * Bh.T @ Bh + Bi.T @ diags(gew) @ Bi + 1e-9 * eye(K.shape[0])).tocsc()
        H = splu(M).solve(Br.T @ rand[:, 2] + 0.6 * Bh.T @ ring[:, 2] + Bi.T @ (gew * np.nan_to_num(doel)))
        d = Bi @ H
        fout = onder & (d < np.nan_to_num(leer, nan=-1) + 0.0004)
        gew = np.where(fout, np.minimum(gew * 2.5, 20), gew)
        diep = d > plafond
        doel, gew = np.where(diep, plafond - 0.0004, doel), np.where(diep, np.minimum(np.maximum(gew, 0.05) * 2.5, 20), gew)
    # op de rand zelf exact, net ernaast uitlopend
    ver = np.zeros(N)
    ver[:n] = rand[:, 2] - d[:n]
    ver[n:] = ver[idx[n:]] * np.exp(-((af[n:] / 0.005) ** 2))
    d = d + ver
    d[n:] = np.where(onder[n:], np.maximum(d[n:], np.nan_to_num(leer[n:], nan=-1) + 0.0004), d[n:])
    q = np.c_[vlak, d]
    LAP = L.laplace(t, N)
    for _ in range(6):
        q[n:] -= 0.5 * (LAP @ q)[n:]
        if ONDER_KAP:
            q[n:, 2] = np.minimum(q[n:, 2], plafond[n:])
            q[n:, 2] = np.where(onder[n:], np.maximum(q[n:, 2], np.nan_to_num(leer[n:], nan=-1) + 0.0002), q[n:, 2])
    P = J + q @ A.T
    P[:n] = x[lus]
    if ONDER_KAP:
        print("  kap boven het hoofd:", int((plafond < 0.2).sum()), "punten liggen erboven; ondieper dan het leer:", int((q[n:, 2] < np.nan_to_num(leer[n:], nan=-1)).sum()), flush=True)
    # Van buiten gezien (kijkrichting C) staat de plattegrond gespiegeld of niet: normalen naar buiten.
    if (L.vlaknormaal(P, t) @ C).sum() > 0:
        t = t[:, ::-1]
    gat = leer - q[:, 2]
    print("  kap:", N - n, "nieuwe punten,", len(t), "driehoeken; ruimte tussen leer en huid mm (1/50/99%)", np.nanpercentile(-gat * 1e3, [0, 1, 50, 99, 100]).round(1), flush=True)

    # ---- gewichten: onder de lap 1.0 sleutelbeen, erbuiten uitlopend
    k = np.load(p.kaart_oud)
    namen = k["botnamen"].tolist()
    cl = namen.index("clavicle_r")
    oud = z["eerste"][lus]
    W = np.zeros((N, len(namen)))
    for a in range(k["gewicht_bot"].shape[1]):
        np.add.at(W, (np.arange(n), k["gewicht_bot"][oud, a]), k["gewicht"][oud, a])
    M = diags(np.r_[np.zeros(n), np.ones(N - n)]) @ LAP + diags(np.r_[np.ones(n), np.zeros(N - n)])
    W = np.asarray(splu(M.tocsc()).solve(np.r_[W[:n], np.zeros((N - n, len(namen)))]))
    lapboom = cKDTree(lap["co"])

    def lapdeel(pt, nieuw=False):
        f = 1 - R.glad((lapboom.query(pt)[0] - VLAKBIJ) / UITLOOP)
        if HALS is None:
            return f * R.glad((-0.015 - pt[:, 0]) / 0.05)
        hals = R.glad((-HALS[1] - pt[:, 0]) / 0.03)  # 0 bij |x| = 0,12
        if nieuw:  # punten van de kap zelf zijn van dit script, ook dicht bij de hals
            return f
        return f * np.where(pt[:, 2] > HALS[0] - 0.02, np.where(pt[:, 2] > HALS[0], hals, 1 - (1 - hals) * R.glad((pt[:, 2] - HALS[0] + 0.02) / 0.02)), 1)

    def meng(W, f):
        W = W * (1 - f[:, None])
        W[:, cl] += f
        return W

    f = np.where(onder, 1.0, lapdeel(P, True))
    in_hals = lambda q: (q[:, 2] > HALS[0]) & (np.abs(q[:, 0]) < HALS[1]) if HALS else np.zeros(len(q), bool)
    bot, gew_ = R.rond_af(meng(np.maximum(W, 0) / np.maximum(W, 0).sum(1, keepdims=True), f))
    # randpunten in het gebied van de hals houden de gewichten van het lichaam daar: die punten mag dit script niet wijzigen
    h_ = np.flatnonzero(in_hals(P[:n]))
    bot[h_], gew_[h_] = k["gewicht_bot"][oud[h_]], k["gewicht"][oud[h_]]
    # bestaande punten rond de lap (binnen 20 cm van het gewricht)
    co = z["co"].astype(float)
    streek = np.flatnonzero((np.linalg.norm(co - J, axis=1) < SCHOUDER) & (co[:, 0] < -0.015) & ~in_hals(co))
    fs = lapdeel(co[streek]) * R.glad((SCHOUDER - np.linalg.norm(co[streek] - J, axis=1)) / 0.04)
    # Een klein gaatje in de voering achter de armsboord (het omgeslagen flapje) krijgt een waaier rond zijn midden.
    bij, rand_i, rand_p, i0 = o["bij"].astype(int), [np.arange(n)], [lus], 0
    while i0 < len(bij) and bij[i0]:
        r = bij[i0 + 1 : i0 + 1 + bij[i0]]
        i0 += 1 + bij[i0]
        v = len(P)
        Pn = np.r_[x[r], x[r].mean(0)[None]]
        Wn = np.zeros((len(Pn), len(namen)))
        for a in range(k["gewicht_bot"].shape[1]):
            np.add.at(Wn, (np.arange(len(r)), k["gewicht_bot"][z["eerste"][r], a]), k["gewicht"][z["eerste"][r], a])
        Wn[-1] = Wn[:-1].mean(0)
        b1, g1 = R.rond_af(meng(Wn, lapdeel(Pn)))
        h_ = np.flatnonzero(in_hals(Pn[:-1]))
        b1[h_], g1[h_] = k["gewicht_bot"][z["eerste"][r[h_]]], k["gewicht"][z["eerste"][r[h_]]]
        bot, gew_, P = np.r_[bot, b1], np.r_[gew_, g1], np.r_[P, Pn]
        e = np.arange(len(r))
        t = np.r_[t, np.stack([v + np.roll(e, -1), v + e, np.full(len(r), v + len(r))], 1)]
        alle = np.r_[alle, np.clip(loc(Pn)[:, :2], alle[:N].min(0), alle[:N].max(0))]
        rand_i.append(v + e)
        rand_p.append(r)
    rand_i, rand_p = np.concatenate(rand_i), np.concatenate(rand_p)
    # punten van de rand krijgen precies wat de kap daar heeft
    plek = {int(a): int(i) for i, a in zip(rand_i, rand_p)}
    Ws = np.zeros((len(streek), len(namen)))
    for a in range(k["gewicht_bot"].shape[1]):
        np.add.at(Ws, (np.arange(len(streek)), k["gewicht_bot"][streek, a]), k["gewicht"][streek, a])
    sb, sg = R.rond_af(meng(Ws, fs))
    nrs = z["nr"][streek]
    op = np.array([plek.get(int(v), -1) for v in nrs])
    sb[op >= 0], sg[op >= 0] = bot[op[op >= 0]], gew_[op[op >= 0]]
    m = (fs > 0) | (op >= 0)
    print("  gewichten aangepast op", int(m.sum()), "bestaande punten", flush=True)

    # ---- texture van de kap: kleur loopt door vanaf de rand, fijne huid van zijn linkerbovenarm
    kleur, orm = np.load(p.w("tex_Color.npy")) / 255.0, np.load(p.w("tex_ORM.npy")) / 255.0
    T = KAPTEX
    lo, hi = alle.min(0) - 0.004, alle.max(0) + 0.004
    maat = (hi - lo).max()
    uv = (alle - lo) / maat
    tl = z["nr"][z["tri"]]
    s = np.flatnonzero(~weg & (z["lab"] == HUID) & (np.linalg.norm(c - J, axis=1) < 0.16) & (c[:, 0] < -0.085))
    pl = loc(c[s])[:, :2]
    in_ = cKDTree(u).query(pl)[0] < 0.010
    s, pl = s[in_], pl[in_]
    kl = {nm: L.bilineair(tx, z["uv"][s].mean(1)) for nm, tx in (("Color", kleur), ("ORM", orm))}
    X, Y = np.meshgrid((np.arange(T) + 0.5) / T, (np.arange(T) + 0.5) / T)
    plek_ = np.stack([X, Y], -1) * maat + lo
    ij = np.clip(((pl - lo) / maat * T).astype(int), 0, T - 1)
    boven = z["uv"][s]
    # grove kleur: genormaliseerde vervaging van de huid langs de rand, van fijn naar grof
    uitbeeld = {}
    for nm in kl:
        som, tel = np.zeros((T, T, 3)), np.zeros((T, T))
        np.add.at(som, (ij[:, 1], ij[:, 0]), kl[nm])
        np.add.at(tel, (ij[:, 1], ij[:, 0]), 1)
        beeld = np.tile(np.median(kl[nm], 0), (T, T, 1))
        for sg_ in (320, 160, 80, 40, 20, 10):
            g = gaussian_filter(tel, sg_)
            v = np.stack([gaussian_filter(som[..., a], sg_) for a in range(3)], -1) / np.maximum(g, 1e-12)[..., None]
            zeker = np.clip(g / (0.25 * g.max()), 0, 1)[..., None]
            beeld = beeld * (1 - zeker) + v * zeker
        uitbeeld[nm] = beeld
    # detail: orthografisch beeld van de buitenkant van zijn linkerbovenarm, hoogdoorlaat, gespiegeld herhaald
    ll = np.flatnonzero((z["lab"] == HUID) & (c[:, 0] > 0.17) & (c[:, 2] > 1.15) & (c[:, 2] < 1.52))
    st = L.Straal(x, tl[ll])
    v = st.zicht((0.235, 0.02, 1.37), 0.13, 62, 1024, 1024, el=25)
    fl = ll[np.maximum(v["f"], 0)].ravel()
    uvb = (z["uv"][fl] * v["w"].reshape(-1, 3)[..., None]).sum(1)
    det = L.bilineair(kleur, uvb).reshape(1024, 1024, 3)
    goed = v["f"] >= 0
    goed &= (L.eenheid(L.vlaknormaal(x, tl[fl])) @ v["weg"]).reshape(1024, 1024) > 0.6
    dist = distance_transform_edt(goed)
    # grootste vierkant dat helemaal op huid ligt
    zij = int(min(dist.max() * math.sqrt(2), 700))
    cy, cx = np.unravel_index(dist.argmax(), dist.shape)
    vk = det[cy - zij // 2 : cy + zij // 2, cx - zij // 2 : cx + zij // 2]
    laag = np.stack([gaussian_filter(vk[..., a], 28, mode="reflect") for a in range(3)], -1)
    hoog = vk - laag
    print("  detail uit een stuk huid van", round(zij * 0.26 / 1024 * 1e3), "mm", flush=True)
    schaal = maat / T / (0.26 / 1024)
    a_, b_ = ((np.arange(T) * schaal).astype(int) + 37) % (2 * len(hoog)), ((np.arange(T) * schaal).astype(int) + 11) % (2 * len(hoog))
    a_, b_ = np.where(a_ >= len(hoog), 2 * len(hoog) - 1 - a_, a_), np.where(b_ >= len(hoog), 2 * len(hoog) - 1 - b_, b_)
    detail = hoog[np.ix_(a_, b_)]
    kl_ = uitbeeld["Color"] + detail
    # vuil en schaduw waar het leer op de huid drukt
    lapuv = loc(lap["co"])[:, :2]
    from scipy.spatial import ConvexHull

    hv = lapuv[ConvexHull(lapuv).vertices]
    in_lap = binnen(hv, plek_.reshape(-1, 2)).reshape(T, T)
    vuil = np.clip((distance_transform_edt(in_lap) * maat / T - 0.006) / 0.015, 0, 1)
    kl_ = kl_ * (1 - 0.35 * vuil[..., None])
    o_ = uitbeeld["ORM"]
    o_[..., 2] = 0
    hoogte = gaussian_filter(detail.mean(-1), 1.0)
    gy, gx = np.gradient(hoogte)
    nn = L.eenheid(np.stack([-gx * 14, -gy * 14, np.ones_like(gx)], -1))
    np.savez(p.w("kap.npz"), P=P, t=t, uv=uv, rand_i=rand_i, rand_p=rand_p, bot=bot, gewicht=gew_, streek=streek[m], sbot=sb[m], sgew=sg[m],
             Color=np.clip(kl_, 0, 1).astype(np.float32), ORM=np.clip(o_, 0, 1).astype(np.float32), NormalGL=(nn * 0.5 + 0.5).astype(np.float32))  # fmt: skip


# ================================================================ het nieuwe lichaam als lijsten


def nieuw_lichaam(p):
    z, o, kap, k = lees(p), np.load(p.w("opruimen.npz")), np.load(p.w("kap.npz")), np.load(p.kaart_oud)
    weg, tri = o["weg"], z["tri"]
    gebruikt = np.ones(len(z["co"]), bool)
    gebruikt[np.unique(tri[weg])] = False
    gebruikt[np.unique(tri[~weg])] = True
    plek, oud = np.cumsum(gebruikt) - 1, np.flatnonzero(gebruikt)
    m, ri, rp = len(oud), kap["rand_i"], kap["rand_p"]
    bot, gew = k["gewicht_bot"].copy(), k["gewicht"].copy()
    bot[kap["streek"]], gew[kap["streek"]] = kap["sbot"], kap["sgew"]
    # De randpunten van de kap komen als eigen punten op dezelfde plek (zoals bij een UV-naad).
    P, t = kap["P"].astype(np.float32), kap["t"]
    P[ri] = z["co"][z["eerste"][rp]]
    nn = L.puntnormaal(P.astype(float), t)
    # Op de rand de normaal van de huid ernaast, zodat het licht doorloopt; langs de armsboord blijft de knik.
    f = np.flatnonzero(~weg & (z["lab"] == HUID))
    hoek = z["nr"][tri[f]].ravel()
    in_ = np.isin(hoek, rp)
    som = np.zeros((z["nr"].max() + 1, 3))
    np.add.at(som, hoek[in_], z["cn"][f].reshape(-1, 3)[in_])
    s = som[rp]
    ok = np.linalg.norm(s, axis=1) > 0
    nn[ri[ok]] = L.eenheid(s[ok])
    return dict(
        co=np.concatenate([z["co"][oud], P]), tri=np.concatenate([plek[tri[~weg]], t + m]).astype(np.int32),
        uv=np.concatenate([z["uv"][~weg], kap["uv"][t].astype(np.float32)]), cn=np.concatenate([z["cn"][~weg], nn[t].astype(np.float32)]),
        lab=np.concatenate([z["lab"][~weg], np.full(len(t), HUID)]).astype(np.int8), bot=np.concatenate([bot[oud], kap["bot"]]), gewicht=np.concatenate([gew[oud], kap["gewicht"]]),
        punt_oud=np.concatenate([oud, np.full(len(P), -1)]).astype(np.int32), driehoek_oud=np.concatenate([np.flatnonzero(~weg), np.full(len(t), -1)]).astype(np.int32),
        botnamen=k["botnamen"], kap=np.r_[np.zeros(int((~weg).sum()), bool), np.ones(len(t), bool)],
    )  # fmt: skip


# ================================================================ stap arm


ARM = "LV01_arm_"
SLANG_WEG = ("10_batterijslang", "10_slangklemmen")  # de slang van de batterij neemt hun plaats in
OP_HEMD = ("10_flankstrook", "10_flank_nagels")  # ligt op de ribbenkast: volgt de huid en het hemd eronder
SLANG_BAAN = 1.250  # vanaf deze hoogte volgt de batterijslang de baan die de slang van de arm had
SLANG_TOP = 1.333  # hier eindigt de slang, net onder de rand van de lap
SLANG_LOS = 0.0088  # hart van de slang boven het hemd; hij is 8 mm dik
MOER = 0.78  # de wartelmoer bovenaan is zoveel smaller
TUIT = (0.034, -0.068)  # waar de tuit in de lap gaat (voor, omhoog), in meter vanaf het gewricht


def eilandjes(t, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    e, _ = L.randen(t)
    return connected_components(coo_matrix((np.ones(len(e), np.int8), e.T), shape=(n, n)), directed=False)[1]


def drie(ob):
    """Punten (wereld) en driehoeken van een object."""
    me = ob.data
    me.calc_loop_triangles()
    co = L._haal(me.vertices, "co", 3, np.float32).astype(float)
    t = np.empty(3 * len(me.loop_triangles), np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    M = np.array(ob.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3], t.reshape(-1, 3)


def huidgewicht(d, q, soort):
    """Gewichten van het lichaam op de dichtste plek van elk punt q (som van de drie hoeken)."""
    c = d["co"][d["tri"]].mean(1)
    s = np.flatnonzero(np.isin(d["lab"], soort) & (np.linalg.norm(c - q.mean(0), axis=1) < 0.35) & (c[:, 0] < -0.03))
    pt, t = np.unique(d["tri"][s], return_inverse=True)
    t = t.reshape(-1, 3)
    y, f, _ = L.bol(d["co"][pt].astype(float), t)(q)
    b = L.bary(y, *(d["co"][pt][t[f, k]] for k in range(3)))
    W = np.zeros((len(q), len(d["botnamen"])))
    for k in range(3):
        v = pt[t[f, k]]
        for a in range(d["bot"].shape[1]):
            np.add.at(W, (np.arange(len(q)), d["bot"][v, a]), b[:, k] * d["gewicht"][v, a])
    return W


def pas_op_hemd(p, d, q):
    """Schuift punten van de flankstrook langs C naar het lichaam van nu. De strook is gebouwd op het hoogteveld in robotarm/ondergrond.json,
    van het lichaam met de generator nog in de flank; elk punt schuift het verschil tussen dat veld en het hemd van nu. Onder de lap niets."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, minimum_filter

    H = np.array(json.load(open(os.path.join(HIER, "robotarm", "ondergrond.json")))["H"])
    u0, v0, stap = -0.120, -0.350, 0.008  # zoals in 10_schouderbasis.py
    C, OP, VOOR = assen()
    A = np.stack([VOOR, OP, C], 1)
    h = 0.002
    us, vs = np.arange(-0.050, 0.050, h), np.arange(-0.350, -0.040, h)
    U, V = np.meshgrid(us, vs, indexing="ij")
    g = np.stack([U, V, np.full_like(U, -0.05)], -1).reshape(-1, 3)
    c = d["co"][d["tri"]].mean(1)
    s = c[:, 0] < -0.03
    st = L.Straal(d["co"].astype(float), d["tri"][s])
    r = st.scene.run((J + g @ A.T).astype(np.float32), np.tile(C.astype(np.float32), (len(g), 1)), output=1)
    nu = np.where(r["primID"] >= 0, r["tfar"] - 0.05, np.nan).reshape(U.shape)
    mis = ~np.isfinite(nu)
    assert mis.mean() < 0.02, f"straal mist het lijf op {mis.mean():.1%}"
    nu = nu[tuple(distance_transform_edt(mis, return_distances=False, return_indices=True))]
    nu = gaussian_filter(minimum_filter(nu, 5), 1.5)
    veld = lambda F, a, b: map_coordinates(F, [a, b], order=1, mode="nearest")
    w = (q - J) @ A
    was = veld(H, (w[:, 0] - u0) / stap, (w[:, 1] - v0) / stap)
    ver = veld(nu, (w[:, 0] - us[0]) / h, (w[:, 1] - vs[0]) / h) - was
    ver *= R.glad((-0.088 - w[:, 1]) / 0.020)
    return q + ver[:, None] * C, ver


def stap_arm(p):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    d, kap = nieuw_lichaam(p), np.load(p.w("kap.npz"))
    namen = d["botnamen"].tolist()
    bpy.ops.wm.open_mainfile(filepath=p.bron)
    skelet, ob = bpy.data.objects["Armature"], bpy.data.objects["LV01_T_lichaam"]
    oud_arm = bpy.data.objects["LV01_T_robotarm"]
    me = oud_arm.data
    bpy.data.objects.remove(oud_arm)
    bpy.data.meshes.remove(me)
    # ---- het lichaam
    oud = ob.data
    me = bpy.data.meshes.new("LV01_T_lichaam_v3")
    n, m = len(d["co"]), len(d["tri"])
    me.vertices.add(n)
    me.vertices.foreach_set("co", d["co"].ravel())
    me.loops.add(3 * m)
    me.loops.foreach_set("vertex_index", d["tri"].ravel())
    me.polygons.add(m)
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * m, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", d["uv"].astype(np.float32).ravel())
    me.attributes.new("lv01_deel", "INT", "FACE").data.foreach_set("value", d["lab"].astype(np.int32))
    me.materials.append(oud.materials[0])
    me.materials.append(_kapmateriaal(kap))
    me.polygons.foreach_set("material_index", d["kap"].astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(m, bool))
    me.normals_split_custom_set(d["cn"].reshape(-1, 3))
    assert len(me.vertices) == n and len(me.polygons) == m and not me.validate(), "mesh is niet geldig"
    ob.data = me
    bpy.data.meshes.remove(oud)
    ob.vertex_groups.clear()
    L._groepen(ob, d["bot"], d["gewicht"], namen, R.STAPJES)
    # ---- arm B
    with bpy.data.libraries.load(p.armblend, link=False) as (van, naar):
        naar.collections = ["LV01_robotarm_hoog"]
    col = naar.collections[0]
    bpy.context.scene.collection.children.link(col)
    bpy.context.view_layer.update()
    lijn = _ringmidden(bpy.data.objects[ARM + "10_batterijslang"])
    for naam in SLANG_WEG:
        bpy.data.objects.remove(bpy.data.objects[ARM + naam])
    for o in sorted(col.objects, key=lambda o: o.name):
        M = o.matrix_world.copy()
        o.parent, o.matrix_world = skelet, M
        kort = o.name[len(ARM):]
        if kort in OP_HEMD:
            q, t = drie(o)
            q, ver = pas_op_hemd(p, d, q)
            Mi = np.linalg.inv(np.array(o.matrix_world))
            o.data.vertices.foreach_set("co", (q @ Mi[:3, :3].T + Mi[:3, 3]).astype(np.float32).ravel())
            o.data.update()
            print("  ", kort, "op het hemd gelegd, verschuiving mm", np.percentile(ver * 1e3, [0, 50, 100]).round(1), flush=True)
            W = huidgewicht(d, q, (HUID, HEMD))
            if kort == "10_flank_nagels":  # een nagel is hard: overal het gemiddelde van zijn eigen punten
                e = eilandjes(t, len(q))
                W = (np.stack([np.bincount(e, W[:, k]) for k in range(W.shape[1])], 1) / np.bincount(e)[:, None])[e]
            b, g = R.rond_af(W)
            L._groepen(o, b, g, namen, R.STAPJES)
            del o["bone"]
            top = np.argsort(-W.mean(0))[:6]
            o["bones"] = ",".join(namen[k] for k in top if W[:, k].mean() > 0.01)
            print("  ", kort, {namen[k]: round(float(W[:, k].mean()), 2) for k in top}, flush=True)
        elif "bone" in o:
            o.vertex_groups.new(name=o["bone"]).add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
        else:
            assert len(o.vertex_groups) == len(o["bones"].split(",")), o.name
        o.modifiers.new("Armature", "ARMATURE").object = skelet
    _slang(p, d, col, lijn, skelet, namen, Vector, BVHTree)
    np.savez_compressed(p.kaart, punt_oud=d["punt_oud"], driehoek_oud=d["driehoek_oud"], label=d["lab"], gewicht_bot=d["bot"], gewicht=d["gewicht"], botnamen=d["botnamen"])
    # ---- extra armstanden als acties; twee ervan zoekt het script zelf (hand tegen de dij, hand vlak voor de borst)
    bpy.context.view_layer.update()
    A_ = verzamel(p, False)[0]
    hard = [n for n in A_ if n.startswith(ARM) and A_[n][2].shape[1] == 1 and namen[A_[n][2][0, 0]] != "clavicle_r"]
    zoek = {"l_x": zoek_vrij(p, A_, namen, hard, dij_stand, -0.2, 0.6, 0.0025), "borst": zoek_vrij(p, A_, namen, hard, borst_stand, 0.0, 75.0, 0.010)}
    json.dump(zoek, open(p.w("dij.json"), "w"))
    h = np.load(p.rigpunten)
    rust = h["rust"]
    from mathutils import Matrix

    nieuw = {n: R.maak_stand(R.STANDEN[n], namen, h["ouder"], h["kop"]) for n in STANDEN_NIEUW}
    for naam in nieuw:
        bpy.data.actions.remove(bpy.data.actions["ST_" + naam])
    for naam, P in {**nieuw, **extra_standen(p, h)}.items():
        act = bpy.data.actions.new("ST_" + naam)
        act.use_fake_user = True
        skelet.animation_data.action = act
        for i, bot in enumerate(namen):
            pb = skelet.pose.bones[bot]
            pb.rotation_mode = "QUATERNION"
            kop, Rm, T = h["kop"][i], P.lok.get(bot, np.eye(3)), np.eye(4)
            T[:3, :3], T[:3, 3] = Rm, kop - Rm @ kop + (P.schuif if bot == "pelvis" else 0)
            pb.matrix_basis = Matrix(np.linalg.inv(rust[i]) @ T @ rust[i])
            pb.keyframe_insert("rotation_quaternion", frame=1)
            pb.keyframe_insert("location", frame=1)
    skelet.animation_data.action = bpy.data.actions["ST_ontspannen"]
    bpy.context.scene.frame_set(1)
    for c in list(bpy.data.collections):
        if not c.objects and not c.children:
            bpy.data.collections.remove(c)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=p.blend, compress=True)


def _kapmateriaal(kap):
    import bpy

    mat = bpy.data.materials.new(KAP)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tx = {}
    for soort in ("Color", "NormalGL", "ORM"):
        a = kap[soort]
        im = bpy.data.images.new(f"{soort}_schouderkap", a.shape[1], a.shape[0], alpha=False)
        if soort != "Color":
            im.colorspace_settings.name = "Non-Color"
        v = np.ones((*a.shape[:2], 4), np.float32)
        v[:, :, :3] = a
        im.pixels.foreach_set(v.ravel())
        im.update()
        im.file_format = "PNG"
        im.pack()
        tx[soort] = nt.nodes.new("ShaderNodeTexImage")
        tx[soort].image = im
    sep, nm = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeNormalMap")
    for a, b in ((tx["Color"].outputs["Color"], bsdf.inputs["Base Color"]), (tx["ORM"].outputs["Color"], sep.inputs["Color"]), (sep.outputs["Green"], bsdf.inputs["Roughness"]),
                 (sep.outputs["Blue"], bsdf.inputs["Metallic"]), (tx["NormalGL"].outputs["Color"], nm.inputs["Color"]), (nm.outputs["Normal"], bsdf.inputs["Normal"])):  # fmt: skip
        nt.links.new(a, b)
    return mat


def _ringmidden(ob):
    """Middellijn van een buis die uit ringen van 16 punten bestaat, van boven naar onder."""
    q, _ = drie(ob)
    n = len(q) // 16
    m = q[: n * 16].reshape(n, 16, 3)
    ok = np.ptp(np.linalg.norm(m - m.mean(1, keepdims=True), axis=2), axis=1) < 0.002
    m = m.mean(1)[ok]
    return m if m[0, 2] > m[-1, 2] else m[::-1]


METAAL_TOP = ("wartelmoer_boven", "huls_boven", "slangklem_boven")  # star aan het sleutelbeen, net als de tuit
METAAL_LAAG = ("slangklem_worm", "slangklem_tong")  # klemt halverwege: een vaste mengeling van botten voor het hele deel


def slangverloop(p, pad, lang, vast):
    """Aandeel van het sleutelbeen langs de slang, zo verdeeld dat de rek bij armen omhoog overal even groot is.
    `vast` = stukken (van, tot) in meter waar het aandeel gelijk blijft: daar zit een metalen deel omheen."""
    from scipy.ndimage import gaussian_filter1d

    h = np.load(p.rigpunten)
    namen = h["namen"].tolist()
    P = R.maak_stand(R.STANDEN["armen_omhoog"], namen, h["ouder"], h["kop"])
    v = np.c_[pad, np.ones(len(pad))]
    ver = (v @ P.D("clavicle_r").T - v @ P.D("spine_02").T)[:, :3]
    T, ds = np.gradient(pad, lang, axis=0), np.gradient(lang)
    vrij = np.ones(len(pad))
    for a, b in vast:
        vrij[(lang > a - 0.002) & (lang < b + 0.002)] = 0
    td, dd = (T * ver).sum(1), (ver**2).sum(1)
    laag, hoog = 1.0, 6.0
    for _ in range(50):
        m = (laag + hoog) / 2
        w = vrij * np.maximum((-td + np.sqrt(np.maximum(td**2 + dd * (m**2 - 1), 0))) / dd, 0)
        laag, hoog = (m, hoog) if (w * ds).sum() < 1 else (laag, m)
    print("  slang: rek bij armen omhoog over", round(float((vrij * ds).sum() * 1e3)), "mm verdeeld:", round(m, 2), flush=True)
    f = np.cumsum(gaussian_filter1d(w, 6) * ds)
    return np.clip(f / f[-1], 0, 1)


RINGEN = {"slang": 24, "tape": 56}  # punten per ring: een hele ring krijgt hetzelfde gewicht


def slanggewicht(q, pad, lang, f, kd, bot, gew, namen, ring=1):
    """Onderaan star aan het bekken, dan zoals de stof ernaast, en daarbovenop het aandeel `f` van het sleutelbeen."""
    from scipy.spatial import cKDTree

    k = cKDTree(pad).query(q)[1]
    if ring > 1:
        m = len(q) // ring
        k[: m * ring] = np.repeat(np.median(k[: m * ring].reshape(m, ring), 1).astype(int), ring)
    u, plek = np.unique(k, return_inverse=True)
    ver, b = kd.query(pad[u], 40)
    g = 1 / (ver + 0.01) ** 2
    g /= g.sum(1, keepdims=True)
    W = np.zeros((len(u), len(namen)))
    for j in range(b.shape[1]):
        for m in range(bot.shape[1]):
            np.add.at(W, (np.arange(len(u)), bot[b[:, j], m]), g[:, j] * gew[b[:, j], m])
    cl = namen.index("clavicle_r")
    W[:, cl] = 0
    W[:, [i for i, n in enumerate(namen) if not n.startswith(("spine", "pelvis"))]] = 0
    W /= W.sum(1, keepdims=True)
    onder = R.glad(1 - (lang[u] - 0.005) / 0.150)
    W = W * (1 - onder)[:, None]
    W[:, namen.index("pelvis")] += onder
    W *= (1 - f[u])[:, None]
    W[:, cl] += f[u]
    i, w = R.rond_af(W)
    return i[plek.ravel()], w[plek.ravel()]


def _slang(p, d, col_arm, lijn, skelet, namen, Vector, BVHTree):
    """Legt de slang van de batterij opnieuw: vanaf de wartel op de kast, over de flank, tot in een tuit onder de lap."""
    import bpy
    from scipy.spatial import cKDTree

    sys.path.insert(0, os.path.join(HIER, "kleren"))
    import batterij as K

    col = bpy.data.collections["LV01_K_batterij"]
    oude = {o.name: o for o in col.objects if "bones" in o}
    moer, _ = drie(bpy.data.objects["LV01_K_batterij_wartel_huls"])
    voet, _ = drie(bpy.data.objects["LV01_K_batterij_wartel_voet"])
    pad0 = np.load(os.path.join(os.path.dirname(p.bron), "werk", "slangpad.npy"))
    top, as_ = pad0[0], L.eenheid(pad0[8] - pad0[0])
    c = d["co"][d["tri"]].mean(1)
    s = (c[:, 0] < 0.03) & (c[:, 2] > 0.95) & (c[:, 2] < 1.42)
    pt, t = np.unique(d["tri"][s], return_inverse=True)
    boom = BVHTree.FromPolygons([Vector(v) for v in d["co"][pt].tolist()], t.reshape(-1, 3).tolist())
    # boven volgt hij de baan van de armslang (die is getoetst op ruimte voor de arm), iets verder van het lijf omdat hij dikker is
    lijn = lijn[np.r_[True, np.linalg.norm(np.diff(lijn, axis=0), axis=1) > 1e-5]]
    boven = lijn[(lijn[:, 2] > SLANG_BAAN) & (lijn[:, 2] < SLANG_TOP)][::-1]
    onder = pad0[pad0[:, 2] < 1.170]
    knopen = np.vstack([onder[:: max(1, len(onder) // 12)], boven[:: max(1, len(boven) // 4)], boven[-1]])
    baan = K.kromme(knopen[np.r_[True, np.linalg.norm(np.diff(knopen, axis=0), axis=1) > 0.004]], 0.002)
    from scipy.sparse import diags, identity
    from scipy.sparse.linalg import splu

    n = len(baan)
    D2 = diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(n - 2, n))
    vast = np.zeros(n)
    vast[:6], vast[-2:] = 1e6, 1e6  # onderaan de wartel, bovenaan de plek onder de lap
    for ronde in range(80):  # een stijve slang: buigen kost moeite, en hij blijft op het hemd liggen
        stijf = 4000.0 if ronde < 60 else 400.0
        baan = splu((identity(n) + diags(vast) + stijf * D2.T @ D2).tocsc()).solve(baan * (1 + vast)[:, None])
        for i in range(6, n):
            raak, nr, _, _ = boom.find_nearest(Vector(baan[i]))
            diep = float((baan[i] - np.array(raak)) @ np.array(nr))
            los = SLANG_LOS - 0.0024 * R.glad((i - n + 16) / 12)  # bovenaan zakt hij iets in de huid: daar scheert de kooi langs
            if diep < los or (diep > los + 0.003 and baan[i][2] > 1.19) or i > n - 5:
                baan[i] = baan[i] + np.array(nr) * (los - diep) * (1.0 if diep < los or i > n - 5 else 0.1)
    pad = K.kromme(baan[::4] if (n - 1) % 4 == 0 else np.vstack([baan[::4], baan[-1]]), 0.00040)
    lang = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pad, axis=0), axis=1))]
    print("  slang", round(lang[-1] * 1e3), "mm (was", round(np.linalg.norm(np.diff(pad0, axis=0), axis=1).sum() * 1e3), "), eind", pad[-1].round(3), flush=True)
    np.save(p.w("slangpad.npy"), pad)
    zaden = 400
    # de tuit: een gebogen pijpje aan het sleutelbeen, van de wartelmoer naar een flens op de lap
    eind = L.eenheid(pad[-1] - pad[-40])
    mat_ = bpy.data.materials["kit_roest_zwaar"]
    C, OP, VOOR = assen()
    lap = np.load(p.w("lap.npz"))
    lapboom = BVHTree.FromPolygons([Vector(v) for v in lap["co"].tolist()], lap["tri"].tolist())
    raak, nr, _, _ = lapboom.ray_cast(Vector(J + VOOR * TUIT[0] + OP * TUIT[1]), Vector(C), 0.2)
    raak, nr = np.array(raak), np.array(nr)
    bocht = K.kromme(np.array([pad[-1] - eind * 0.004, pad[-1] + eind * 0.005, raak + nr * 0.0075, raak + nr * 0.001, raak - nr * 0.004]), 0.0008)
    tuit = K.koppel(K.buis(bocht, 0.0052, 20), K.draaivorm(raak - nr * 0.001, nr, [(0.0, 0.0), (0.0098, 0.0), (0.0098, 0.0020), (0.0085, 0.0030), (0.0066, 0.0032), (0.0066, 0.0055), (0.0050, 0.0058)], 28))
    nieuw = slangdelen(pad, eind)
    hoogtes = np.array([d["co"][:, 0] < 0, d["co"][:, 2] > 1.0, d["co"][:, 2] < 1.40]).all(0)
    rechts = np.flatnonzero(hoogtes)
    kd = cKDTree(d["co"][rechts])
    # waar zit het metaal op de slang?
    plek_ = {n_: lang[cKDTree(pad).query(np.asarray(q))[1]] for n_, (q, _), *_ in nieuw}
    top_ = min(plek_[n_].min() for n_ in METAAL_TOP)
    worm = plek_[METAAL_LAAG[0]]
    f = slangverloop(p, pad, lang, [(top_, lang[-1]), tuple(np.percentile(worm, [10, 90])), (0.0, 0.004)])

    def gewicht(kort, q):
        return slanggewicht(q, pad, lang, f, kd, d["bot"][rechts], d["gewicht"][rechts], namen, RINGEN.get(kort, 1))

    zet_slang(nieuw, gewicht, col, skelet, oude, namen, zaden)
    assert not oude, f"overgebleven slangdelen: {list(oude)}"
    o = K.zet(ARM + "10_slangtuit", *tuit, "staal", col_arm, pad[-1], 0.0, 1)
    o.data.materials.clear()
    o.data.materials.append(mat_)
    o["bone"] = "clavicle_r"
    o.parent = skelet
    o.vertex_groups.new(name="clavicle_r").add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    o.modifiers.new("Armature", "ARMATURE").object = skelet
    ruim_materiaal(col)


def slangdelen(pad, eind):
    """De losse delen van de slang op de hartlijn pad. eind = richting waarin hij de lap in gaat."""
    import batterij as K

    nieuw = [(n_, q, mt, rw, "LV01_K_batterij_" + n_) for n_, q, mt, rw in K.bouw_slang(pad)]
    as_top = eind
    for i, (n_, (punten, v_), mt, rw, vol) in enumerate(nieuw):
        if n_ == "wartelmoer_boven":  # smaller dan op de batterij getekend: hier komt de kooi van de arm langs
            r_ = np.asarray(punten) - pad[-1]
            langs = (r_ @ as_top)[:, None] * as_top
            nieuw[i] = (n_, (pad[-1] + langs + (r_ - langs) * MOER, v_), mt, rw, vol)
    return nieuw


def zet_slang(nieuw, gewicht, col, skelet, oude, namen, zaden):
    """Maakt de objecten van de slang; gewicht(naam, punten) geeft botten en gewichten van de zachte delen."""
    import batterij as K
    import bpy

    for naam, (punten, vlakken), mt, ruw, vol in nieuw:
        o = oude.pop(vol, None)
        if o:
            bpy.data.objects.remove(o)
        o = K.zet(vol, punten, vlakken, mt, col, np.array([-0.15, 0.0, 1.2]), ruw, zaden)
        zaden += 7
        o.parent = skelet
        bpy.context.view_layer.update()
        kort = vol.replace("LV01_K_batterij_", "")
        if kort in METAAL_TOP:
            o["bone"] = "clavicle_r"
            o.vertex_groups.new(name="clavicle_r").add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
        else:
            o["bones"] = K.BOTTEN_SLANG
            q, t = drie(o)
            b, g = gewicht(kort, np.tile(np.median(q, 0), (len(q), 1)) if kort in METAAL_LAAG else q)
            L._groepen(o, b, g, namen, R.STAPJES)
        o.modifiers.new("Armature", "ARMATURE").object = skelet


def ruim_materiaal(col):
    import bpy

    # oude, naamloos geworden materialen van K.zet niet dubbel houden
    for o in col.objects:
        for sl in o.material_slots:
            basis = sl.material.name.rsplit(".", 1)[0]
            if sl.material.name != basis and basis in bpy.data.materials:
                sl.material = bpy.data.materials[basis]


def herbouw_slang(pad, W):
    """Vervangt de slang in de open blend: hartlijn pad (grof) en gewichten W per punt daarvan, over alle botten (samen_herstel.slang)."""
    import bpy
    from scipy.spatial import cKDTree

    sys.path.insert(0, os.path.join(HIER, "kleren"))
    import batterij as K

    lijn = K.kromme(pad, 0.00040)
    lang, lang0 = (np.r_[0, np.cumsum(np.linalg.norm(np.diff(v, axis=0), axis=1))] for v in (lijn, pad))
    W = np.stack([np.interp(lang / lang[-1], lang0 / lang0[-1], k) for k in W.T], 1)
    col, skelet, boom = bpy.data.collections["LV01_K_batterij"], bpy.data.objects["Armature"], cKDTree(lijn)
    namen = np.load(os.path.join(os.path.dirname(bpy.data.filepath), "kaart.npz"))["botnamen"].tolist()
    nieuw = slangdelen(lijn, L.eenheid(lijn[-1] - lijn[-40]))
    oude = {v[4]: bpy.data.objects[v[4]] for v in nieuw}

    def gewicht(kort, q):
        k, ring = boom.query(q)[1], RINGEN.get(kort, 1)
        m = len(q) // ring
        k[: m * ring] = np.repeat(np.median(k[: m * ring].reshape(m, ring), 1).astype(int), ring)
        return R.rond_af(W[k])

    zet_slang(nieuw, gewicht, col, skelet, oude, namen, 400)
    for v in nieuw:
        if "bones" in bpy.data.objects[v[4]]:
            bpy.data.objects[v[4]]["bones"] = ",".join(namen[k] for k in np.flatnonzero(W.max(0) > 1e-3))
    ruim_materiaal(col)
    return lijn


# ================================================================ standen


def extra_standen(p, h):
    """De vijf armstanden uit de opdracht, vanaf de rust. Omhoog, vooruit en achteruit zoals in robotarm/tools/lichaam_check.py."""
    import armkit
    from mathutils import Vector

    namen = h["namen"].tolist()
    y_as = np.array(armkit.WERELD_NAAR_BOUW.to_3x3().inverted() @ Vector((0, 1, 0)))
    uit = {}

    def los(R_):
        P = R.Pop(namen, h["ouder"], h["kop"])
        P.lok["upperarm_r"] = R_
        P.twist("upperarm_r", P.J["lowerarm_r"] - P.J["upperarm_r"], R.TWIST["upperarm"])
        return P

    uit["arm_omhoog_70"] = los(R.rot(y_as, 70))
    uit["arm_vooruit_140"] = los(R.rot((-1, 0, 0), 140))
    uit["arm_achteruit_90"] = los(R.rot((-1, 0, 0), -90))
    f = p.w("dij.json")
    gezocht = json.load(open(f))
    uit["arm_langs_dij"] = dij_stand(h, gezocht["l_x"])
    uit["elleboog_130_borst"] = borst_stand(h, gezocht["borst"])
    return uit


def borst_stand(h, hoek):
    """Elleboog 130 graden gebogen; `hoek` = hoe ver de onderarm van recht vooruit naar binnen wijst."""
    u, b, a = L.eenheid(np.array([-0.30, -0.25, -1.0])), math.radians(130), math.radians(hoek)
    naar = np.array([math.sin(a), -math.cos(a), 0.0])
    naar = L.eenheid(naar - (naar @ u) * u)
    return R.maak_stand({"arm_r": {"u": tuple(u), "l": tuple(u * math.cos(b) + naar * math.sin(b))}}, h["namen"].tolist(), h["ouder"], h["kop"])


def dij_stand(h, l_x):
    return R.maak_stand({"arm_r": {"u": (-0.16, 0.03, -1), "l": (l_x, -0.12, -1), "sleutel": (-4, 0)}}, h["namen"].tolist(), h["ouder"], h["kop"])


def alle_standen(p):
    h = np.load(p.rigpunten)
    namen = h["namen"].tolist()
    uit = {"rust": R.Pop(namen, h["ouder"], h["kop"])}
    uit.update({n: R.maak_stand(R.STANDEN[n], namen, h["ouder"], h["kop"]) for n in R.STANDEN})
    uit.update(extra_standen(p, h))
    return uit


def gewichten_van(ob, namen):
    """Botten en gewichten per punt, uit de hoekpuntgroepen."""
    kol = [namen.index(g.name) if g.name in namen else 0 for g in ob.vertex_groups]
    n = len(ob.data.vertices)
    if len(kol) == 1:
        return np.full((n, 1), kol[0]), np.ones((n, 1), np.float32)
    b, g = np.zeros((n, 8), int), np.zeros((n, 8), np.float32)
    for v in ob.data.vertices:
        for k, e in enumerate(v.groups):
            b[v.index, k], g[v.index, k] = kol[e.group], e.weight
    return b, g / g.sum(1, keepdims=True)


def verzamel(p, openen=True):
    """Alles uit lichaam_v3.blend als lijsten: naam -> punten in rust, driehoeken, botten, gewichten."""
    import bpy

    if openen:
        bpy.ops.wm.open_mainfile(filepath=p.blend)
    k = np.load(p.kaart)
    namen = k["botnamen"].tolist()
    uit = {}
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith("SKM_"):
            continue
        q, t = drie(o)
        if o.name == "LV01_T_lichaam":
            uit[o.name] = (q, t, k["gewicht_bot"].astype(int), k["gewicht"])
        else:
            uit[o.name] = (q, t, *gewichten_van(o, namen))
    return uit, namen, k


def _samen(lijst):
    n, co, tr, van = 0, [], [], []
    for i, (q, t) in enumerate(lijst):
        co.append(q)
        tr.append(t + n)
        van.append(np.full(len(q), i))
        n += len(q)
    return np.concatenate(co), np.concatenate(tr), np.concatenate(van)


def snijdt(q, t, straal):
    """Welke randen van (q, t) gaan door een vlak van `straal`? Geeft de punten waar dat gebeurt en het randnummer."""
    e = np.unique(np.sort(L.randen(t)[0], 1), axis=0)
    r = q[e[:, 1]] - q[e[:, 0]]
    lang = np.linalg.norm(r, axis=1)
    ok = lang > 1e-7
    e, r, lang = e[ok], r[ok], lang[ok]
    o = straal.scene.run(q[e[:, 0]].astype(np.float32), (r / lang[:, None]).astype(np.float32), output=1)
    m = (o["primID"] >= 0) & (o["tfar"] < lang)
    return e[m], q[e[m, 0]] + r[m] / lang[m, None] * o["tfar"][m, None]


def stap_standen(p, alleen=None):
    """Per stand: hoe diep harde armdelen in lichaam, batterij en vast werk zitten, of je in het gat kijkt, en de ruimte om de slang."""
    from scipy.spatial import cKDTree

    A_, namen, kaart = verzamel(p)
    lijf_n = "LV01_T_lichaam"
    lab = kaart["label"]
    lijf_q, lijf_t = A_[lijf_n][:2]
    c0 = lijf_q[lijf_t].mean(1)
    isbat = lambda n: n.startswith("LV01_K_")
    # Het metaal op de slang is hard: het telt bij de batterij, niet bij de slang.
    metaal = ["LV01_K_batterij_" + n for n in METAAL_TOP + METAAL_LAAG]
    slang = [n for n in A_ if isbat(n) and A_[n][2].shape[1] > 1 and n not in metaal]
    kast = [n for n in A_ if isbat(n) and n not in slang]
    armn = [n for n in A_ if n.startswith(ARM)]
    vast = [n for n in armn if A_[n][2].shape[1] == 1 and namen[A_[n][2][0, 0]] == "clavicle_r"]
    zacht = [n for n in armn if A_[n][2].shape[1] > 1]
    kabel = [n for n in zacht if n[len(ARM):] not in OP_HEMD]
    opl = [n for n in zacht if n not in kabel]
    hard = [n for n in armn if n not in vast and n not in zacht]
    alles = {}
    streeknaam = {0: "huid", 1: "hemd", 2: "borststuk", 3: "bretel", 4: "riem", 5: "broek", 6: "laars", 7: "laars", 10: "metaal", 11: "rest"}
    for naam, P in alle_standen(p).items():
        if alleen and naam not in alleen:
            continue
        D = R.matrices(P)
        zet = lambda n: R.vervorm(A_[n][0], A_[n][2], A_[n][3], D)
        W = {n: zet(n) for n in A_}
        y = W[lijf_n]
        nr = L.vlaknormaal(y, lijf_t)
        lijf = L.Straal(y, lijf_t)
        kd = cKDTree(y)
        rij = {}
        # 1. arm in lichaam
        diep = {}
        for groep, lijst in (("arm", hard), ("vast_werk", vast), ("opgelegd", opl), ("kabels_arm", kabel)):
            for n in lijst:
                q, t = W[n], A_[n][1]
                if kd.query(q[:: max(1, len(q) // 60)])[0].min() > 0.12:
                    continue
                af, wie = kd.query(q, distance_upper_bound=0.15)
                k = np.flatnonzero(np.isfinite(af))
                erin = k[lijf.binnenin(q[k], nr)] if len(k) else k
                if len(erin):
                    i = erin[af[erin].argmax()]
                    tri = np.linalg.norm(c0 - lijf_q[wie[i]], axis=1).argmin()
                    diep.setdefault(groep, []).append((round(float(af[i] * 1e3), 1), n.replace(ARM, ""), streeknaam.get(int(lab[tri]), "?"), lijf_q[wie[i]].round(3).tolist()))
        rij["in_lichaam"] = {g: {"diepst_mm": max(v)[0], "delen": [f"{a} ({b} in {c_})" for a, b, c_, _ in sorted(v, reverse=True)[:5]], "plek_op_rust": max(v)[3]} for g, v in diep.items()}
        # 2. arm in batterij, en arm in vast werk
        bq, bt, bv = _samen([(W[n], A_[n][1]) for n in kast])
        vq, vt, vv = _samen([(W[n], A_[n][1]) for n in vast])
        for doel, q_, t_, van, lijst in (("in_batterij", bq, bt, bv, kast), ("in_vast_werk", vq, vt, vv, vast)):
            st, kb = L.Straal(q_, t_), cKDTree(q_)
            nb = L.vlaknormaal(q_, t_)
            raak = []
            for n in hard + (kabel if doel == "in_batterij" else []):
                q = W[n]
                if kb.query(q[:: max(1, len(q) // 60)])[0].min() > 0.15:
                    continue
                e, pt = snijdt(q, A_[n][1], st)
                if len(e):
                    k = np.unique(e)
                    af, wie = kb.query(q)
                    erin = st.binnenin(q, nb) if doel == "in_batterij" else np.zeros(len(q), bool)
                    d_ = float(af[erin].max() * 1e3) if erin.any() else float(kb.query(pt)[0].max() * 1e3)
                    raak.append((len(e), round(d_, 1), n.replace(ARM, ""), lijst[van[kb.query(pt[0])[1]]].replace(ARM, "").replace("LV01_K_batterij_", "")))
            rij[doel] = [f"{a} x {b}: {k} randen, {d_} mm" for k, d_, a, b in sorted(raak, reverse=True)[:6]]
            if doel == "in_batterij":
                hq = np.concatenate([W[n] for n in hard])
                rij["arm_tot_batterij_mm"] = round(float(kb.query(hq)[0].min() * 1e3), 1)
        hq = np.concatenate([W[n] for n in hard])
        # 3. de slang
        sq = np.concatenate([W[n] for n in slang])
        kh = cKDTree(hq)
        i0 = kh.query(sq)[0]
        af = kd.query(sq)[0]
        erin = lijf.binnenin(sq, nr)
        rq = np.concatenate([A_[n][0] for n in slang])
        rek_ = R.rek(A_["LV01_K_batterij_slang"][0], W["LV01_K_batterij_slang"], A_["LV01_K_batterij_slang"][1])
        rij["slang"] = {"tot_arm_mm": round(float(i0.min() * 1e3), 1), "tot_arm_op_rust": rq[i0.argmin()].round(3).tolist(), "snijdt_arm": int(sum(len(snijdt(W[n], A_[n][1], L.Straal(*_samen([(W[m], A_[m][1]) for m in hard])[:2]))[0]) for n in slang)) if i0.min() < 0.004 else 0,
                        "tot_lichaam_mm": round(float(np.where(erin, -af, af).min() * 1e3), 1), "punten_in_lichaam": int(erin.sum()), "van": len(sq), "rek_midden": round(float(np.median(rek_[2])), 2), "sterkste_rek_99": round(float(np.percentile(rek_[2], 99)), 2)}
        rij["rek_slangmetaal_min_max"] = {}
        for n in metaal:
            r_ = R.rek(A_[n][0], W[n], A_[n][1])
            rij["rek_slangmetaal_min_max"][n.replace("LV01_K_batterij_", "")] = [round(float(r_[3].min()), 2), round(float(r_[2].max()), 2)]
        # 4. zie je ergens de binnenkant van het lijf rond de schouder?
        rij["zicht_in_lijf_mm2"], rij["waar"] = zicht(W, A_, lijf_n, lijf_q, lijf_t, c0, D[namen.index("upperarm_r")])
        # 5. ligt de strook goed: afstand tot het lijf
        sf = W[ARM + "10_flankstrook"]
        a = kd.query(sf)[0] * np.where(lijf.binnenin(sf, nr), -1, 1) * 1e3
        rij["strook_tot_lijf_mm_1_50_99"] = np.percentile(a, [1, 50, 99]).round(1).tolist()
        for kiest in ("clavicle_r", "spine_03", "spine_04"):
            B = D[namen.index(kiest)]
            st_ = A_[ARM + "10_flankstrook"][0] @ B[:3, :3].T + B[:3, 3]
            a = kd.query(st_)[0] * np.where(lijf.binnenin(st_, nr), -1, 1) * 1e3
            rij["strook_star_aan_" + kiest] = np.percentile(a, [1, 50, 99]).round(1).tolist()
        # 6. komt er huid of hemd voor de leren lap uit? Gemeten in de ruimte van het sleutelbeen, waar de lap stilstaat.
        rij["huid_voor_lap"] = voor_de_lap(y, lijf_t, A_[ARM + "10_leren_lap"], D[namen.index("clavicle_r")])
        # 7. rek van de huid rond de schouder
        s = (np.linalg.norm(c0 - J, axis=1) < 0.19) & (c0[:, 0] < -0.03)
        rk = R.rek(lijf_q, y, lijf_t[s])
        rij["rek_schouder_1_50_99"] = np.percentile(rk[2], [1, 50, 99]).round(2).tolist()
        alles[naam] = rij
        print("==", naam, json.dumps(rij, ensure_ascii=False), flush=True)
    if alleen:
        return
    p.cijfers(standen=alles)


def voor_de_lap(y, t, lap, Dc):
    M = np.linalg.inv(Dc)
    C, OP, VOOR = assen()
    u, v = np.meshgrid(np.arange(-0.07, 0.07, 0.001), np.arange(-0.11, 0.08, 0.001))
    o = (J + u.ravel()[:, None] * VOOR + v.ravel()[:, None] * OP).astype(np.float32)
    r = np.tile(C.astype(np.float32), (len(o), 1))
    a, b = (L.Straal(q, t_).scene.run(o, r, output=1) for q, t_ in ((lap[0], lap[1]), (y @ M[:3, :3].T + M[:3, 3], t)))
    m = (a["primID"] >= 0) & (b["primID"] >= 0)
    d = (a["tfar"] - b["tfar"])[m] * 1e3
    return {"mm2": int((d > 0.3).sum()), "meest_mm": round(float(max(d.max(), 0)), 1)}


def zicht(W, A_, lijf_n, lijf_q, lijf_t, c0, Dm):
    """Stralen uit 14 richtingen om de schouder; telt waar het eerste vlak de binnenkant van het lijf is, binnen 17 cm van het gewricht."""
    q, t, _ = _samen([(W[lijf_n], lijf_t)] + [(W[n], A_[n][1]) for n in A_ if n != lijf_n])
    st, nb = L.Straal(q, t), len(lijf_t)
    m = (Dm @ np.append(J, 1))[:3] + np.array([0.05, 0, -0.01])
    ergst, waar = 0, None
    for az in (0, -30, -60, -90, -120, -150, 180):
        for el in (-35, 25):
            z = st.zicht(m, 0.16, az, 400, 400, el=el, weg_m=2.0)
            f = z["f"].ravel()
            k = np.flatnonzero((f >= 0) & (f < nb))
            nn = L.eenheid(L.vlaknormaal(q, t[f[k]]))
            bi = k[(nn @ z["weg"]) < -0.05]
            bi = bi[np.linalg.norm(c0[f[bi]] - J, axis=1) < 0.17]
            opp = len(bi) * (0.32 / 400 * 1e3) ** 2
            if opp > ergst:
                ergst, waar = opp, {"richting": az, "helling": el, "plek_op_rust": np.median(c0[f[bi]], 0).round(3).tolist()}
    return round(ergst, 1), waar


def zoek_vrij(p, A_, namen, hard, maak, laag, hoog, lucht):
    """Draait de onderarm naar binnen tot hand of onderarm `lucht` van het lijf is; geeft de grootste vrije stand."""
    from scipy.spatial import cKDTree

    h = np.load(p.rigpunten)
    hand = [n for n in hard if namen[A_[n][2][0, 0]] != "upperarm_r"]
    q = A_["LV01_T_lichaam"][0]
    s = np.flatnonzero((q[:, 0] < 0.15) & (q[:, 2] > 0.45))
    lijf = {}
    for _ in range(12):
        m = (laag + hoog) / 2
        D = R.matrices(maak(h, m))
        if "kd" not in lijf:  # het lijf zelf beweegt niet tussen deze standen
            lijf["kd"] = cKDTree(R.vervorm(q[s], A_["LV01_T_lichaam"][2][s], A_["LV01_T_lichaam"][3][s], D))
        w = np.concatenate([R.vervorm(A_[n][0], A_[n][2], A_[n][3], D) for n in hand])
        laag, hoog = (m, hoog) if lijf["kd"].query(w)[0].min() > lucht else (laag, m)
    print("  stand gezocht:", maak.__name__, round(laag, 3), flush=True)
    return laag


# ================================================================ beelden


def opstelling(p):
    """De opstelling van lichaam_rig.py (Cycles op de processor), met twee draden en zonder grijsschakelaar."""
    import types

    import bpy

    namen = R.OBJECTEN
    R.OBJECTEN = namen[:1]
    try:
        sc, neem, bewaar, skelet = R.opstelling(types.SimpleNamespace(blend=p.blend, werk=p.werk, beelden=p.beelden))
    finally:
        R.OBJECTEN = namen
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    sc.cycles.samples = 8
    return sc, neem, bewaar, skelet


def zet_stand(sc, skelet, naam):
    import bpy

    if naam == "rust":
        skelet.animation_data.action = None
        for b in skelet.pose.bones:
            b.matrix_basis.identity()
    else:
        skelet.animation_data.action = bpy.data.actions["ST_" + naam]
        sc.frame_set(1)
    bpy.context.view_layer.update()


def stap_kijk(p, wat):
    """Los beeld: kijk:<naam>,<stand>,x,y,z,halve breedte,breedte,hoogte,hoek,helling[,hoek,helling...]. Plek op de rust, volgt spine_05."""
    naam, stand, *g = wat
    g = [float(v) for v in g]
    sc, neem, bewaar, skelet = opstelling(p)
    zet_stand(sc, skelet, stand)
    P = alle_standen(p)[stand]
    m = (P.D("spine_05") @ np.array([*g[:3], 1.0]))[:3]
    bewaar(np.concatenate([neem(m, g[3], h, e, True, int(g[4]), int(g[5])) for h, e in zip(g[6::2], g[7::2])], 1), naam)


REF = "/mnt/project-files/personage-lv01/referenties-zonder-schort/"
REF_UIT = (("Front.png", (375, 325), 0, "van voren"), ("Right.png", (455, 325), -90, "van opzij"), ("Back.png", (650, 325), 180, "van achteren"))
ZWAARST = ("armen_omhoog", "stoot_links", "voorover_draai")


def paneel(rijen, titels, pad, kop=22):
    """Beelden (lijst van rijen, elk een lijst arrays 0..1) met een titel boven elk vak."""
    from PIL import Image, ImageDraw, ImageFont

    h, b = rijen[0][0].shape[:2]
    blad = Image.new("RGB", (max(map(len, rijen)) * (b + 4), len(rijen) * (h + kop + 4)), (28, 28, 28))
    pen = ImageDraw.Draw(blad)
    try:
        letter = ImageFont.load_default(size=15)
    except TypeError:
        letter = ImageFont.load_default()
    for r, rij in enumerate(rijen):
        for k, im in enumerate(rij):
            blad.paste(Image.fromarray((np.clip(im, 0, 1) * 255).round().astype(np.uint8)), (k * (b + 4), r * (h + kop + 4) + kop))
            pen.text((k * (b + 4) + 5, r * (h + kop + 4) + 2), titels[r][k], fill=(240, 240, 240), font=letter)
    blad.save(pad, quality=90)
    print("beeld", os.path.basename(pad), flush=True)


def stap_beelden(p, wat=("schouder", "standen", "dichtbij", "strook")):
    from PIL import Image

    import bpy

    sc, neem, _, skelet = opstelling(p)
    alle = alle_standen(p)
    plek = lambda P, bot, q: (P.D(bot) @ np.array([*q, 1.0]))[:3]
    if "schouder" in wat:
        zet_stand(sc, skelet, "rust")
        sc.cycles.samples = 16
        n = 640
        boven, onder = [], []
        for naam, (x, y), az, _ in REF_UIT:
            boven.append(np.asarray(Image.open(REF + naam).convert("RGB").crop((x - 140, y - 140, x + 140, y + 140)).resize((n, n), Image.LANCZOS)) / 255.0)
            onder.append(neem((-0.167, 0.02, 1.42), 0.171, az, 0, True, n, n))
        paneel([boven, onder], [["referentie " + r[3] for r in REF_UIT], ["nu, " + r[3] for r in REF_UIT]], os.path.join(p.beelden, "paneel_schouder_rust.jpg"))
        sc.cycles.samples = 8
    if "standen" in wat:
        rijen, titels, rij, tt = [], [], [], []
        for naam, P in alle.items():
            zet_stand(sc, skelet, naam)
            m = plek(P, "pelvis", (0, 0, 0.98))
            top = 2.15 if naam == "armen_omhoog" else 1.95
            for az in (-40, -130):
                rij.append(neem((m[0], m[1], top / 2 - 0.05), top / 2 + 0.02, az, 4, True, 340, 440))
                tt.append(naam + (" (rechtsvoor)" if az == -40 else " (rechtsachter)"))
            if len(rij) == 6:
                rijen, titels, rij, tt = rijen + [rij], titels + [tt], [], []
        if rij:
            rijen, titels = rijen + [rij], titels + [tt]
        paneel(rijen, titels, os.path.join(p.beelden, "paneel_standen.jpg"))
    if "dichtbij" in wat:
        rijen, titels = [], []
        for naam in ZWAARST:
            zet_stand(sc, skelet, naam)
            m = plek(alle[naam], "spine_05", (-0.14, 0.01, 1.40))
            draai = math.degrees(math.atan2(alle[naam].D("spine_05")[1, 0], alle[naam].D("spine_05")[0, 0]))
            hoeken = ((-20, 5), (-75, 0), (-90, -40), (-140, 10))
            rijen.append([neem(m, 0.17, az + draai, el, True, 560, 560) for az, el in hoeken])
            titels.append([f"{naam}, {t}" for t in ("voor", "opzij", "van onder in de oksel", "achter")])
        paneel(rijen, titels, os.path.join(p.beelden, "schouder_zwaarste_standen.jpg"))
    if "strook" in wat:
        rijen, titels = [], []
        delen = [bpy.data.objects[ARM + n] for n in OP_HEMD]
        for naam in ("armen_omhoog", "voorover_draai", "uitval"):
            zet_stand(sc, skelet, naam)
            m = plek(alle[naam], "spine_04", (-0.13, 0.02, 1.25))
            draai = math.degrees(math.atan2(alle[naam].D("spine_04")[1, 0], alle[naam].D("spine_04")[0, 0]))
            rij = []
            for star in (True, False):
                for o in delen:
                    if star:
                        g = o.vertex_groups.new(name="proef")
                        g.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
                        o.modifiers["Armature"].show_render = o.modifiers["Armature"].show_viewport = False
                        o["m0"] = [v for r in o.matrix_world for v in r]
                        from mathutils import Matrix

                        o.matrix_world = Matrix(alle[naam].D("clavicle_r")) @ o.matrix_world
                    else:
                        from mathutils import Matrix

                        q = list(o["m0"])
                        o.matrix_world = Matrix([q[i : i + 4] for i in (0, 4, 8, 12)])
                        o.modifiers["Armature"].show_render = o.modifiers["Armature"].show_viewport = True
                        o.vertex_groups.remove(o.vertex_groups["proef"])
                bpy.context.view_layer.update()
                rij.append(neem(m, 0.19, -125 + draai, 0, True, 520, 640))
            rijen.append(rij)
            titels.append([f"{naam}: star aan clavicle_r (was)", f"{naam}: volgt hemd en huid (nu)"])
        plat = [rijen[0] + rijen[1] + rijen[2]]
        paneel(plat, [titels[0] + titels[1] + titels[2]], os.path.join(p.beelden, "paneel_strook.jpg"))


STAPPEN = {"haal": stap_haal, "opruimen": stap_opruimen, "dicht": stap_dicht, "arm": stap_arm, "standen": stap_standen, "beelden": stap_beelden, "kijk": stap_kijk}


def main(argv):
    p = Paden(*argv[:4])
    for stap in argv[4:] or [k for k in STAPPEN if k != "kijk"]:
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))


if __name__ == "__main__":
    main(sys.argv[1:])
