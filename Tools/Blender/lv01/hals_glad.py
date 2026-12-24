"""LV01: de onderrand van het MetaHuman-hoofd opnieuw en gladder onder de kleren leggen (doel_hals_v2.txt).

De eerste versie (samen_hoofd.duw_hals) schoof de rand bij het rechterarmsgat over een strook van 12 mm naar binnen. Dat
gaf een inham, een knik en samengeknepen vlakken. Hier glijdt de huid over haar eigen oppervlak naar binnen, uitgesmeerd
over de hele rechterkant van de hals, en gaat ze daarna met een stijvere vervorming onder de kleren.

Gebruik: python hals_glad.py <werkmap hoofdketen> <schil.blend> <kaart.npz> <doel_hals.txt> <uitvoer doel_hals_v2.txt>
De werkmap is die van een eerdere run van samen_hoofd.py (haal, lijn); alleen de kleren worden eruit gebruikt.
"""

import json
import os
import sys

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HIER)

import samen_hoofd as H  # noqa: E402
from lichaam_batterij import Straal, eenheid, laplace, puntnormaal, vlaknormaal  # noqa: E402

GRENS_X, RAND_X = -0.040, -0.114  # vanaf GRENS_X glijdt de huid naar binnen; RAND_X is de uiterste x van de onderrand
STIJF = 6.0  # stijfheid van het duwen onder de kleren (was 3)
VOLG, VOLG_GAT = 0.3, 0.1  # hoe sterk het hoofd de vorige versie volgt, en rechts van GAT_X
RONDES, NGLAD = 40, 90  # NGLAD: hoe glad de duwrichting is
GAT_X = -0.090  # rechts hiervan ligt het armsgat: daar raakt een straal resten in het gat in plaats van het hemd


def _los_op(LL, w, doel):
    from scipy.sparse import diags
    from scipy.sparse.linalg import splu

    return splu((diags(w) + LL).tocsc()).solve(w[:, None] * doel if doel.ndim == 2 else w * doel)


def glijden(v, f, rand, LL):
    """Rechts naar binnen, over het eigen oppervlak: overal ongeveer even sterk samengedrukt."""
    from scipy.spatial import cKDTree

    zoek = H.bol(v, f)
    x = v[rand]
    diep = np.maximum(GRENS_X - x[:, 0], 0)
    ver = GRENS_X - RAND_X
    # zachte begrenzing: gelijk aan diep zolang dat klein is, nooit voorbij ver
    nieuw = ver * (diep / ver) / (1 + (diep / ver) ** 8) ** (1 / 8)
    doel = x.copy()
    doel[:, 0] += diep - nieuw
    for _ in range(3):  # de verschuiving langs de rand zelf ook gelijkmatig
        doel += 0.5 * ((np.roll(doel - x, 1, 0) + np.roll(doel - x, -1, 0)) / 2 - (doel - x))
    doel_x = doel[:, 0].copy()
    for _ in range(12):  # op het oppervlak, met behoud van de gevraagde x
        doel = zoek(doel)[0]
        rechts = diep > 0
        doel[rechts, 0] = doel_x[rechts]
    doel = zoek(doel)[0]
    doel[:, 2] = np.where(diep > 0, np.minimum(doel[:, 2], x[:, 2] + 0.002), doel[:, 2])  # niet hoger dan de rand was: dieper in het armsgat mag
    w = np.full(len(v), 1e-7)
    w[v[:, 2] >= H.VAST_VANAF] = 1e4
    w[rand] = 1e4
    u = np.zeros((len(v), 3))
    u[rand] = doel - x
    u = _los_op(LL, w, u)
    u[v[:, 2] >= H.VAST_VANAF] = 0
    q = v + u
    m = np.linalg.norm(u, axis=1) > 1e-6
    ver_ = cKDTree(q[rand]).query(q[m])[0]
    k = np.clip(ver_ / 0.040, 0, 1)[:, None]
    k = k * k * (3 - 2 * k)  # bij de rand telt het gevraagde punt, verderop het oppervlak
    q[m] = k * zoek(q[m])[0] + (1 - k) * q[m]
    return q


def maten(v, w, f):
    """Hoe erg de vervorming van v naar w is: omgeklapte vlakken en randlengtes, alleen waar iets verschoof."""
    d = np.linalg.norm(w - v, axis=1)
    a, b = eenheid(vlaknormaal(v, f)), eenheid(vlaknormaal(w, f))
    hoek = np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1)))
    k = (d[f] > 1e-5).any(1)
    e = H.randenrij(f)
    e = e[(d[e] > 1e-5).any(1)]
    r = np.linalg.norm(w[e[:, 0]] - w[e[:, 1]], axis=1) / np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
    return {"punten_verschoven": int((d > 1e-5).sum()), "grootste_verschuiving_mm": round(float(d.max() * 1e3), 2), "vlakken": int(k.sum()), "omgeklapt": int((hoek[k] > 90).sum()), "meer_dan_45_graden": int((hoek[k] > 45).sum()),
            "randen": len(e), "randlengte_verhouding_min_1_50_99_max": np.percentile(r, [0, 1, 50, 99, 100]).round(3).tolist()}  # fmt: skip


def bloot(q, n, f, onder, S, schild, stof, lijnboom):
    """Proefplekken onder stof die langs een van negen kijkrichtingen toch te zien zijn."""
    fm = np.flatnonzero(onder[f].any(1))
    pm = (q[f[fm]][:, None] * H.PROEF[None, :, :, None]).sum(2).reshape(-1, 3)
    nm = eenheid((n[f[fm]][:, None] * H.PROEF[None, :, :, None]).sum(2)).reshape(-1, 3)
    r = S.scene.run((pm + nm * 0.03).astype(np.float32), -nm.astype(np.float32), output=1)["primID"]
    proef = (r >= 0) & stof[np.maximum(r, 0)] & (lijnboom.query(pm)[0] > 0.009) & (pm[:, 0] > -0.095)
    u = eenheid(np.cross(nm, [0.3, 0.2, 1.0]))
    w = np.cross(nm, u)
    b = np.zeros(len(pm), bool)
    for hk in list(np.arange(8) * np.pi / 4) + [None]:
        kijk = nm if hk is None else eenheid(nm + 0.8 * (np.cos(hk) * u + np.sin(hk) * w))
        b |= schild.scene.run((pm + 2e-4 * nm).astype(np.float32), kijk.astype(np.float32), output=1)["primID"] < 0
    b &= proef
    return np.unique(f[fm][b.reshape(len(fm), -1).any(1)]), int(b.sum()), int(proef.sum())


def samen_schuiven(v, w, e, kort=0.0015):
    """Punten die bijna op elkaar liggen schuiven evenveel; anders klapt het naaldje ertussen om."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    k = e[(np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) < kort) & (np.linalg.norm(w - v, axis=1)[e] > 1e-5).any(1)]
    g = connected_components(coo_matrix((np.ones(len(k)), k.T), shape=(len(v),) * 2), directed=False)[1]
    gem = np.stack([np.bincount(g, (w - v)[:, i]) / np.bincount(g) for i in range(3)], 1)
    uit = w.copy()
    m = np.unique(k)
    uit[m] = v[m] + gem[g[m]]
    return uit


def duwen(z, lijn, begin, v, oud, f, rand, L, LL):
    """Langs de normaal onder de kleren (hindernis: hoogstens tot de stof) en op de huid van de borst bij de halslijn.
    Overal elders volgt het hoofd de vorige versie `oud`, die al onder de kleren lag, maar dan gladgestreken."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    from scipy.spatial import cKDTree

    x, t = z["x"], z["t"]
    binnen = np.zeros(len(t), bool)
    binnen[lijn] = True
    streek = x[t].mean(1)[:, 2] > 1.36
    kl, hu = np.flatnonzero(streek & ~binnen & (z["lab"] != H.REST)), np.flatnonzero(binnen)
    ek, eh = H.randenrij(t[kl]), H.randenrij(t[hu])
    s = np.intersect1d(ek[:, 0] * (1 << 32) + ek[:, 1], eh[:, 0] * (1 << 32) + eh[:, 1])
    lijnboom = cKDTree((x[s >> 32] + x[s & 0xFFFFFFFF]) / 2)
    alles = np.concatenate([kl, hu])
    stof = np.arange(len(alles)) < len(kl)
    S, schild = Straal(x, t[alles]), Straal(x, t[np.flatnonzero(streek & ~binnen)])
    So = Straal(oud, f)
    nst = eenheid(vlaknormaal(x, t[alles]))
    n = puntnormaal(v, f)
    for _ in range(NGLAD):
        n = eenheid(n - 0.7 * (L @ n))
    e = H.randenrij(f)
    G = coo_matrix((np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1), e.T), shape=(len(v),) * 2).tocsr()
    van_rand = dijkstra(G, directed=False, indices=rand, min_only=True)
    ka = np.flatnonzero((van_rand < 0.16) & (v[:, 2] < H.VAST_VANAF))
    h, extra = np.zeros(len(v)), np.zeros(len(v))
    gat = v[:, 0] < GAT_X
    vast = np.ones(len(v))
    vast[ka] = 0
    for ronde in range(RONDES):
        q = v + h[:, None] * n
        r = S.scene.run((q[ka] + n[ka] * 0.03).astype(np.float32), -n[ka].astype(np.float32), output=1)
        raak, s = r["primID"], 0.03 - r["tfar"]
        ok = (raak >= 0) & (s < 0.026) & (s > -0.020)
        ok &= ~gat[ka]
        op = ok & stof[np.maximum(raak, 0)]
        a = ka[op]
        r2 = S.scene.run((q[a] + n[a] * 1e-4).astype(np.float32), -n[a].astype(np.float32), output=1)
        i2 = np.maximum(r2["primID"], 0)
        m = (r2["primID"] >= 0) & (r2["tfar"] < 0.006) & stof[i2] & ((nst[i2] * n[a]).sum(1) > 0.5)
        plafond = h[a] + np.where(m, -r2["tfar"], s[op]) - H.MARGE
        onder = np.zeros(len(v), bool)
        onder[a] = True
        if ronde > 6:
            nu, aantal, van = bloot(q, n, f, onder, S, schild, stof, lijnboom)
            extra[nu] = np.minimum(extra[nu] + 0.0003, 0.002)
        plafond = np.minimum(plafond, 0) if ronde == 0 else plafond
        w, doel = np.zeros(len(v)), np.zeros(len(v))
        c = plafond - extra[a]
        actief = h[a] > c - 2e-4
        w[a[actief]], doel[a[actief]] = 3.0, np.minimum(c[actief], 0)
        ro = So.scene.run((q[ka] + n[ka] * 0.03).astype(np.float32), -n[ka].astype(np.float32), output=1)
        volg = np.where((ro["primID"] >= 0) & (ro["tfar"] < 0.05), 0.03 - ro["tfar"], np.nan)
        vo = (op | gat[ka]) & np.isfinite(volg) & (w[ka] == 0)
        w[ka[vo]], doel[ka[vo]] = np.where(gat[ka[vo]], VOLG_GAT, VOLG), h[ka[vo]] + volg[vo]
        b = ka[ok & ~op]
        bij = lijnboom.query(q[ka])[0]
        kracht = np.maximum(np.exp(-((bij[ok & ~op] / 0.010) ** 2)), 0.8 * np.exp(-((van_rand[b] / 0.020) ** 2)))
        w[b], doel[b] = kracht, h[b] + s[ok & ~op]
        rust = np.zeros(len(v))
        rust[ka] = np.where(op, 0, 0.02 * np.clip((np.minimum(bij, van_rand[ka]) - 0.012) / 0.02, 0, 1) ** 2)
        nieuw = _los_op(STIJF * LL, w + rust + vast * 1e4, w * doel / np.maximum(w + rust + vast * 1e4, 1e-12))
        h = 0.5 * h + 0.5 * nieuw
    h[np.abs(h) < 2e-5] = 0
    # waar vlakken te ver draaien (de kuil achter het sleutelbeen): de verschuiving zelf gladstrijken
    w = v + h[:, None] * n
    n0 = eenheid(vlaknormaal(begin, f))
    for ronde in range(60):
        mis = (eenheid(vlaknormaal(w, f)) * n0).sum(1) < np.cos(np.radians(40))
        if not mis.any():
            break
        plek = np.zeros(len(v))
        plek[f[mis]] = 1
        for _ in range(3):
            plek = np.maximum(plek, 0.75 * (plek - L @ plek))
        plek *= vast == 0
        w = w - 0.5 * plek[:, None] * (L @ (w - begin))
        w = samen_schuiven(begin, w, e)
    print("  te ver gedraaide vlakken over na %d rondes: %d" % (ronde, mis.sum()), flush=True)
    for naam, q in (("vorige", oud), ("nieuw", w)):
        _, aantal, van = bloot(q, puntnormaal(q, f), f, onder, S, schild, stof, lijnboom)
        print("  %s: proefplekken onder stof die te zien zijn: %d van %d" % (naam, aantal, van), flush=True)
    return w


def main(argv):
    werk, blend, kaart, H.VASTE_HALS, uit = argv
    p = H.Paden(blend, kaart, os.path.dirname(os.path.abspath(werk)) if os.path.basename(os.path.normpath(werk)) == "werk" else werk)
    z, lijn = H.lees_lichaam(p), p.lees("lijn")["binnen"]
    v0, _, f, _ = H.lees_hoofd()
    v, rand = v0 + H.PLAATS, H.randlus(f)
    L = H.laplace(f, len(v))
    LL = (L.T @ L).tocsr()
    g = glijden(v, f, rand, LL)
    print("  na het glijden", maten(v, g, f), flush=True)
    w = duwen(z, lijn, v, g, H.hals_uit_lijst(v0)[0], f, rand, L, LL)
    w[v[:, 2] >= H.VAST_VANAF] = v[v[:, 2] >= H.VAST_VANAF]
    d = np.linalg.norm(w - v, axis=1)
    w[d < 1e-5] = v[d < 1e-5]
    print("  eind", maten(v, w, f), flush=True)
    print("  vorige", maten(v, H.hals_uit_lijst(v0)[0], f), flush=True)
    st = np.load(os.path.join(H.HOOFD, "mh_v2_terug", "stand.npz"))
    regels = open(os.path.join(H.HOOFD, "mh_v3_ogen", "doel_ogen.txt")).read().split("\n")
    for i in np.flatnonzero(d >= 1e-5):
        regels[i] = "%.6f %.6f %.6f" % tuple((w[i] - H.PLAATS) * 100 @ st["R"].T + st["t"])
    open(uit, "w").write("\n".join(regels))
    with open(uit + ".json", "w") as fh:
        json.dump({"nieuw_tegenover_oorspronkelijk": maten(v, w, f), "vorige_tegenover_oorspronkelijk": maten(v, H.hals_uit_lijst(v0)[0], f)}, fh, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
