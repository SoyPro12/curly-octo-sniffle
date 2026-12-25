"""Herstellingen aan het samengevoegde personage: kleren over het hoofd, kraag in de nek, open randen, en de loop van de slang.

Wordt aangeroepen door samen_geheel.py met de optie --herstel; zonder die optie verandert er niets. Werkt op de lijsten die
samen_hoofd.nieuw_lichaam teruggeeft (H.HERSTEL), vlak voor de blend gemaakt wordt. Het hoofd zelf (punten en gewichten) en de
starre delen van de arm blijven staan zoals ze zijn; alleen het lichaam, de kleren en de slang van de batterij wijzigen.

  kleren()  1. de halsrand van het hemd in de nek wordt een vloeiende lijn (er zat een trap van 5 mm in)
            2. de stof bij de halslijn krijgt de gewichten van de huid eronder, zodat ze in elke stand op dezelfde hoogte blijft;
               het verschil met de oude gewichten is gladgestreken, anders rimpelt de rand
            3. waar het hoofd dan nog door de stof komt, gaat de stof naar buiten, tot er in geen enkele stand iets doorheen steekt
            4. de zoom loopt overal tot onder de huid, en de verborgen kraag krijgt een smalle omslag waar zijn rand te
               zien was: geen losse rand in zicht
            5. de huidkap wijkt voor de nek van de arm, alleen onder het leer en waar je het nergens ziet
  slang()   zoekt voor de slang een loop en gewichten waarmee hij in alle standen boven het hemd blijft, niet meer rekt dan MAXREK
            en vrij blijft van de arm. De twee einden blijven op hun plaats. Waar hij aan het eind in de huid lag, wijkt de huid.
Alles is zonder toeval.
"""

import math
import os
import sys

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import lichaam_batterij as L  # noqa: E402
import lichaam_rig as R  # noqa: E402

HUID = L.HUID
NEK = (0.215, 0.345, 0.020)  # stuk van de halsrand (meter langs de rand, van zijn rechterborst af) dat glad wordt, en de overgang
NEK_HOOGTE = 0.0022  # zo hoog ligt de rand daar hoogstens boven de huid
MEE = (0.004, 0.016)  # stof tot zo dicht bij het hoofd beweegt helemaal mee; daarna loopt dat uit over zoveel meter
MEE_GLAD = 0.005  # het verschil met de oude gewichten wordt over zoveel meter gladgestreken, anders rimpelt de bretelrand
ZOOM_DIEP = 0.0075  # de zoom eindigt zoveel onder de huid van het hoofd
MAXREK, LOS, BUIS = 1.60, 0.0085, 0.0084  # rek van de hartlijn, hart boven de stof, halve dikte van de slang
DIKKER = ((1.279, 0.006, 0.0030), (1.222, 0.020, 0.0026), (1.182, 0.006, 0.0020), (1.320, 0.008, 0.0020))  # hoogte, halve lengte en extra dikte van klem, tape, klem en wartelmoer
DEUK_REST = 0.0003  # zoveel mag de slang aan zijn vaste einden nog in de stof zitten
STAR_TOP = 0.040  # dit stuk van de slang bovenaan hangt aan het sleutelbeen
SLANGBOTTEN = ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "clavicle_r")


def vol(bot, g, m):
    W = np.zeros((len(bot), m))
    for k in range(bot.shape[1]):
        np.add.at(W, (np.arange(len(bot)), bot[:, k]), g[:, k])
    return W


def op_hoofd(q, v1, f, nh):
    """Dichtste plek op het hoofd: plek, driehoek, gewicht van de hoeken, normaal en hoogte erboven."""
    y, fl, af = L.bol(v1, f)(q)
    w = L.bary(y, *(v1[f[fl, k]] for k in range(3)))
    n = L.eenheid((w[:, :, None] * nh[f[fl]]).sum(1))
    return y, fl, w, n, ((q - y) * n).sum(1)


# ================================================================ kleren


def proef(v1, f, nh, x, t, stof, basis):
    """Plekken op het hoofd die in rust onder de stof liggen: driehoek en plek erin."""
    vf = np.flatnonzero(v1[f].max(1)[:, 2] < 1.56)
    m = (v1[f[vf]][:, None] * basis[None, :, :, None]).sum(2).reshape(-1, 3)
    n = L.eenheid((nh[f[vf]][:, None] * basis[None, :, :, None]).sum(2).reshape(-1, 3))
    r = L.Straal(x, t).scene.run((m + 1e-4 * n).astype(np.float32), n.astype(np.float32), output=1)
    ok = (r["primID"] >= 0) & (r["tfar"] < 0.03) & stof[np.maximum(r["primID"], 0)] & (m[:, 0] > -0.110)
    return np.repeat(vf, len(basis))[ok], np.tile(basis, (len(vf), 1))[ok], m[ok], n[ok]


def doorsteken(P, hoofd, lijf, stof):
    """Zelfde toets als samen_hoofd.stap_meten: buiten de stof, met stof vlak eronder en geen stof erboven."""
    fl, w, *_ = P
    (hq, hf), (bq, bt) = hoofd, lijf
    q = (hq[hf[fl]] * w[:, :, None]).sum(1)
    n = L.eenheid(L.vlaknormaal(hq, hf[fl]))
    S, nv = L.Straal(bq, bt), L.eenheid(L.vlaknormaal(bq, bt))
    op = S.scene.run((q + 1e-4 * n).astype(np.float32), n.astype(np.float32), output=1)
    neer = S.scene.run((q - 1e-5 * n).astype(np.float32), -n.astype(np.float32), output=1)
    k = np.maximum(neer["primID"], 0)
    m = ((op["primID"] < 0) | (op["tfar"] > 0.03)) & (neer["primID"] >= 0) & (neer["tfar"] < 0.015) & ((nv[k] * n).sum(1) > 0.3) & stof[k]
    return m, neer["tfar"]


def bijwerken(x, vast, t, stof, bot, gew, hoofd, standen, basis):
    """Verschuift de stof (x, op zijn plaats) bij elke plek waar het hoofd in een stand doorheen komt. Per plek worden kleine
    verschuivingen geprobeerd, in alle richtingen, en de kleinste die alles daar bedekt houdt wordt genomen."""
    v1, f, nh, hb, hg = hoofd
    H = {n: R.vervorm(v1, hb, hg, D) for n, D in standen.items()}
    alle = {n: D[:, :3] for n, D in standen.items()}
    nr, _ = L.las(x.astype(np.float32))
    mid = x[t].mean(1)
    mf = v1[f].mean(1)

    def toets(q, u, tl, st, fl, M, meer=False):
        """q = punten u in rust. Geeft (aantal, som van de dieptes) over alle standen, en met `meer` ook de plekken."""
        P = proef(v1, f[fl], nh, q, tl, st, basis)
        tel, som, plek = 0, 0.0, []
        h = np.c_[q, np.ones(len(q))]
        for n in M:
            mis, hoe = doorsteken(P, (H[n], f[fl]), (np.einsum("nij,nj->ni", M[n], h), tl), st)
            tel, som = tel + int(mis.sum()), som + float(hoe[mis].sum())
            if meer:
                plek += [(P[2][i], P[3][i], float(hoe[i]), n) for i in np.flatnonzero(mis)]
        return ((tel, round(som, 6)), len(P[0]), plek) if meer else (tel, round(som, 6))

    def stuk(m, straal):
        s_ = np.flatnonzero(np.linalg.norm(mid - m, axis=1) < straal)
        u, tl = np.unique(t[s_], return_inverse=True)
        W = {n: np.einsum("nk,nkij->nij", gew[u], D[bot[u]]) for n, D in alle.items()}
        return u, tl.reshape(-1, 3), stof[s_], W

    voor, n_proef, plek = toets(x[u_ := np.unique(t)], u_, np.searchsorted(u_, t), stof, np.arange(len(f)), {n: np.einsum("nk,nkij->nij", gew[u_], D[bot[u_]]) for n, D in alle.items()}, True)
    print("  doorsteken voor het bijwerken:", voor, "op", n_proef, "plekken in", len(standen), "standen", flush=True)
    over, stappen = [], []
    for ronde in range(60):
        if not plek:
            break
        m, n, _, _ = max(plek, key=lambda v: (v[2], v[0][0]))
        u, tl, st, W = stuk(m, 0.050)
        fl = np.flatnonzero(np.linalg.norm(mf - m, axis=1) < 0.024)
        nul = toets(x[u], u, tl, st, fl, W)
        a = L.eenheid(np.cross(n, [0.3, 0.2, 1.0]))
        b = np.cross(n, a)
        beste = (nul, 0.0, None)
        af = np.linalg.norm(x[u] - m, axis=1)
        for straal in (0.008, 0.014):
            kern = (R.glad(1 - (af - 0.002) / straal) * ~vast[u])[:, None]
            for maat in (0.0004, 0.0008, 0.0014, 0.0022):
                for r in [n, -n] + [L.eenheid(math.cos(h) * a + math.sin(h) * b + o * n) for h in np.arange(8) * math.pi / 4 for o in (0.0, 0.6)]:
                    q = x[u] + kern * maat * r
                    k = (toets(q, u, tl, st, fl, W), maat * (1 + straal), q)
                    if k[:2] < beste[:2]:
                        beste = k
                if beste[0][0] == 0:
                    break
            if beste[0][0] == 0:
                break
        if beste[2] is None:
            over.append(m)
        else:
            stappen.append((m.round(3).tolist(), nul[0], beste[0][0], round(beste[1] * 1e3, 1)))
            q = np.zeros((nr.max() + 1, 3))  # punten op dezelfde plek blijven op dezelfde plek
            q[nr] = x
            q[nr[u]] = beste[2]
            x[:] = np.where(vast[:, None], x, q[nr])
        plek = [v for v in plek if np.linalg.norm(v[0] - m) > 0.010]
        if not plek:  # alles gehad: opnieuw over het geheel meten
            na, n_proef, plek = toets(x[u_], u_, np.searchsorted(u_, t), stof, np.arange(len(f)), {n: np.einsum("nk,nkij->nij", gew[u_], D[bot[u_]]) for n, D in alle.items()}, True)
            print("  doorsteken na", len(stappen), "stappen:", na, flush=True)
            plek = [v for v in plek if not over or min(np.linalg.norm(v[0] - o) for o in over) > 0.006]
    na, n_proef, plek = toets(x[u_], u_, np.searchsorted(u_, t), stof, np.arange(len(f)), {n: np.einsum("nk,nkij->nij", gew[u_], D[bot[u_]]) for n, D in alle.items()}, True)
    print("  doorsteken eind:", na, [(v[0].round(3).tolist(), round(v[2] * 1e3, 1), v[3]) for v in plek], flush=True)
    return {"proefplekken": n_proef, "standen": len(standen), "voor_het_bijwerken_plekken_en_som_m": voor, "na": na, "stappen_plek_voor_na_mm": stappen}


def kleren(p, d, standen, vast_werk, arm_bot):
    """Past de lijsten d van samen_hoofd.nieuw_lichaam aan. standen: naam -> matrices per bot; vast_werk: naam -> (punten, driehoeken)
    van alles wat star aan het sleutelbeen zit."""
    from scipy.spatial import cKDTree
    from samen_hoofd import PROEF

    V, G, Q = p.lees("vorm"), p.lees("gewicht"), p.lees("rand")
    v1, f, nh, m = V["v1"], V["f"], V["nh"], len(d["botnamen"])
    x, tri = d["co"].astype(float), d["tri"]
    x0 = x.copy()
    ns, nz, nk = len(Q["strook"]), len(Q["zoom"]), len(Q["kraag"])
    eerste = np.flatnonzero(d["driehoek_in"] < 0)
    eerste = eerste[-(ns + nz + nk):]  # de driehoeken van de hoofdketen; de kap van de armketen heeft al een nummer
    zoom, kraag = tri[eerste[ns : ns + nz]], tri[eerste[ns + nz :]]
    rand = np.r_[zoom[0::2][:, 1], zoom[-2][0]]  # halsrand van de stof, van zijn rechterborst over de nek naar links
    diep = np.r_[zoom[0::2][:, 2], zoom[-1][2]]  # het punt van de zoom onder elk punt van de rand
    k_rand, k_los = np.r_[kraag[0::2][:, 1], kraag[-2][0]], np.r_[kraag[0::2][:, 2], kraag[-1][2]]
    nieuw = d["punt_in"] < 0
    assert nieuw[diep].all() and nieuw[k_los].all() and not nieuw[rand].any()
    vast = np.zeros(len(x), bool)  # de naad met het hoofd en de strook ervoor: daar mag niets schuiven
    vast[np.unique(tri[eerste[:ns]])] = True
    vast[k_rand] = True
    c = {}

    # ---- 1. halsrand in de nek
    from scipy.ndimage import gaussian_filter1d

    E = x[rand]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]
    y, _, _, n, h = op_hoofd(E, v1, f, nh)
    fijn = np.arange(0, s[-1], 0.0005)
    zacht = lambda a, sg: np.stack([np.interp(s, fijn, gaussian_filter1d(np.interp(fijn, s, k), sg / 0.0005)) for k in a.T], 1)
    doel = zacht(E, 0.009)
    yd, _, _, nd, hd = op_hoofd(doel, v1, f, nh)
    hd = np.clip(zacht(h[:, None], 0.012)[:, 0], 0.0010, NEK_HOOGTE)
    deel = R.glad((s - NEK[0]) / NEK[2]) * R.glad((NEK[1] - s) / NEK[2])
    schuif = deel[:, None] * (yd + hd[:, None] * nd - E)
    kd = cKDTree(E)
    dicht = np.flatnonzero((np.abs(x[:, 0]) < 0.09) & (x[:, 1] > 0.03) & (x[:, 2] > 1.46) & ~vast)
    af, i = kd.query(x[dicht], 12)
    g = np.exp(-((af - af[:, :1]) / 0.003) ** 2) + 1e-9
    x[dicht] += R.glad(1 - af[:, 0] / 0.022)[:, None] * (g[:, :, None] * schuif[i]).sum(1) / g.sum(1)[:, None]
    knik = lambda e: float(np.degrees(np.arccos(np.clip((L.eenheid(e[8:-8] - e[:-16]) * L.eenheid(e[16:] - e[8:-8])).sum(1), -1, 1)))[deel[8:-8] > 0.5].max())
    c["kraag_nek"] = {"grootste_verschuiving_mm": round(float(np.linalg.norm(schuif, axis=1).max() * 1e3), 1), "grootste_knik_over_8_punten_graden": [round(knik(E), 1), round(knik(x[rand]), 1)],
                      "hoogte_boven_huid_mm": [round(float(h[deel > 0.5].max() * 1e3), 1), round(float(op_hoofd(x[rand], v1, f, nh)[4][deel > 0.5].max() * 1e3), 1)]}
    print("  kraag in de nek", c["kraag_nek"], flush=True)

    # ---- 2. de stof beweegt mee met de huid eronder
    W = vol(d["bot"], d["gewicht"], m)
    Wh = vol(G["bot"], G["gewicht"], m)
    lab = np.zeros(len(x), int)
    lab[tri.ravel()] = np.repeat(d["lab"], 3)
    buurt = np.flatnonzero((x[:, 2] > 1.40) & (np.abs(x[:, 0]) < 0.16) & ~vast)
    af = cKDTree(v1).query(x[buurt])[0]
    buurt = buurt[(af < sum(MEE) + 0.012) & ((lab[buurt] != HUID) | nieuw[buurt])]
    y, fl, w, _, _ = op_hoofd(x[buurt], v1, f, nh)
    af = np.linalg.norm(x[buurt] - y, axis=1)
    mee = R.glad(1 - (af - MEE[0]) / MEE[1]) * R.glad((x[buurt][:, 2] - 1.405) / 0.02)
    ver = mee[:, None] * (np.einsum("ij,ijk->ik", w, Wh[f[fl]]) - W[buurt])
    om_ = np.flatnonzero((x[:, 2] > 1.38) & (np.abs(x[:, 0]) < 0.19) & ~vast & (lab != HUID) & ~nieuw)
    om_ = om_[cKDTree(x[buurt]).query(x[om_], distance_upper_bound=3 * MEE_GLAD)[0] < np.inf]
    D_ = np.zeros((len(x), m))
    D_[buurt] = ver
    _, eerste_ = L.las(x[om_].astype(np.float32))  # elke plek telt een keer mee
    bron = om_[eerste_]
    af, i = cKDTree(x[bron]).query(x[om_], 160, distance_upper_bound=2.5 * MEE_GLAD)
    g = np.where(np.isfinite(af), np.exp(-0.5 * (np.where(np.isfinite(af), af, 0) / MEE_GLAD) ** 2), 0)
    glad = np.zeros((len(om_), m))
    for a in np.flatnonzero(np.abs(ver).max(0) > 0):
        glad[:, a] = (g * np.r_[D_[bron, a], 0][i]).sum(1) / g.sum(1)
    W[om_] += glad
    W = np.maximum(W, 0)
    W /= W.sum(1, keepdims=True)
    W[diep] = W[rand]
    buurt = om_
    bot, gew = d["bot"].copy(), d["gewicht"].copy()
    b_ = np.unique(np.r_[buurt, diep])
    bot[b_], gew[b_] = R.rond_af(W[b_])

    # ---- 3. zoom tot onder de huid
    y, _, _, n, h = op_hoofd(x[rand], v1, f, nh)
    # langs de normaal van de huid naar binnen; gladgestreken zodat de zoom niet kreukt
    weg = np.maximum(h + ZOOM_DIEP, ZOOM_DIEP)
    x[diep] = x[rand] - zacht(weg[:, None], 0.002).clip(weg[:, None] * 0.95) * L.eenheid(zacht(n, 0.004))

    # ---- 4. wat er dan nog doorheen steekt
    streek = np.flatnonzero((x0[tri[:, 0], 2] > 1.30) & (np.abs(x0[tri[:, 0], 0]) < 0.2))
    c["doorsteken_dicht"] = bijwerken(x, vast, tri[streek], d["lab"][streek] != HUID, bot, gew, (v1, f, nh, G["bot"], G["gewicht"]), standen, PROEF)

    # ---- 5. de verborgen kraag slaat om naar binnen
    basis = {int(a): i for i, a in enumerate(d["onderrand"])}
    kr = np.array([V["rand"][basis[int(a)]] for a in k_rand])
    e_, vlak = L.open_randen(f)
    binnen = np.zeros_like(v1)
    for (a, b), v in zip(e_, vlak):
        r = v1[f[v]].mean(0) - (v1[a] + v1[b]) / 2
        binnen[a] += r
        binnen[b] += r
    binnen = L.eenheid(binnen[kr] - (binnen[kr] * nh[kr]).sum(1, keepdims=True) * nh[kr])

    om = x[k_los] + 0.0003 * binnen  # vrijwel niets; langer alleen waar de rand anders te zien is (stap 7)
    n0 = len(x)
    nr = n0 + np.arange(len(k_los))
    extra = np.concatenate([[[k_los[j + 1], k_los[j], nr[j]], [k_los[j + 1], nr[j], nr[j + 1]]] for j in range(len(nr) - 1)])
    t0 = len(tri)
    plak = lambda a, b: np.concatenate([a, np.asarray(b, a.dtype)])
    uvp = np.zeros((n0, 2), np.float32)
    uvp[tri[eerste].ravel()] = d["uv"][eerste].reshape(-1, 2)
    leeg = lambda k: np.full(k, -1)
    x = np.concatenate([x, om])
    tri = plak(tri, extra)
    d["uv"] = plak(d["uv"], np.tile(uvp[k_los[0]], (len(extra), 3, 1)))
    for a, w in (("mat", np.zeros(len(extra))), ("lab", np.full(len(extra), HUID)), ("driehoek_oud", leeg(len(extra))), ("driehoek_in", leeg(len(extra)))):
        d[a] = plak(d[a], w)
    for a in ("punt_oud", "punt_in"):
        d[a] = plak(d[a], leeg(len(om)))
    d["bot"], d["gewicht"] = plak(bot, bot[k_rand]), plak(gew, gew[k_rand])

    # ---- 6. de huidkap wijkt voor de nek van de arm, alleen waar er leer overheen ligt
    c["nek_in_huid"] = kap_deuk(x, tri, d["mat"] == 1, vast_werk, v1, f, np.concatenate([kraag, extra]))

    # ---- normalen: het verschil dat de verschuiving geeft komt op de normaal die er stond
    d["cn"] = plak(d["cn"], np.zeros((len(extra), 3, 3)))
    x_was = np.concatenate([x0, om])
    zet_normaal(d, x_was, x, tri)
    s_ = np.arange(t0, len(tri))
    d["cn"][s_] = L.eenheid(L.vlaknormaal(x, tri[s_]))[:, None]
    # ---- 7. is de omgeslagen kraag nog ergens te zien? Dan slaat hij daar anders om.
    los = {"werk_" + n: (*w, np.full((len(w[0]), 1), arm_bot), np.ones((len(w[0]), 1))) for n, w in vast_werk.items()}
    los["MH_huid"] = (v1, f, G["bot"].astype(int), G["gewicht"])
    lijf = lambda: {"LV01_T_lichaam": (x, tri, d["bot"].astype(int), d["gewicht"]), **los}
    was_open, wie = [], np.zeros(len(nr), bool)
    for ronde in range(4):
        te = set()
        zicht = zicht_op_randen(p, lijf(), None, standen, groep={"kraag": np.c_[nr[:-1], nr[1:]]}, stukjes=te)
        was_open.append(sum(v["kraag"]["plekken_te_zien"] for v in zicht.values()))
        if not te or ronde == 3:
            break
        for a in te:
            wie[max(a - 1, 0) : a + 3] = True
        i = np.flatnonzero(wie)
        was = x[nr[i]]
        x[nr[i]] = zoek_omslag(lijf(), standen, k_los[i], nr[i], binnen[i], nh[kr[i]])
        if np.allclose(was, x[nr[i]]):
            break
    c["omslag_plekken_te_zien_per_ronde"] = was_open
    d["cn"][s_] = L.eenheid(L.vlaknormaal(x, tri[s_]))[:, None]
    d["co"], d["tri"] = x.astype(np.float32), tri.astype(np.int32)
    v = np.linalg.norm(x[:n0] - x0, axis=1)
    v[diep] = 0
    c["punten"] = {"verschoven": int((v > 1e-6).sum()), "grootste_mm": round(float(v.max() * 1e3), 2), "andere_gewichten": len(b_), "nieuwe_punten_omslag": len(om)}
    print("  kleren", c["punten"], flush=True)
    np.savez(p.w("herstel_randen.npz"), zoom=np.c_[diep[:-1], diep[1:]], omslag=np.c_[nr[:-1], nr[1:]], kraag_driehoeken=np.r_[eerste[ns + nz :], s_], rand=rand)
    return c


def zoek_omslag(A_, standen, los, nr, binnen, n):
    """Per punt van de kraagrand de kortste omslag die in geen stand te zien is: de rand zelf, en het vlak ernaartoe."""
    from samen_arm import _samen

    x, _, bot, gew = A_["LV01_T_lichaam"]
    maten = np.array(sorted(((a, b) for a in (0, 3, 6, 10) for b in (-4, -2, 0, 3, 7, 12)), key=lambda v: v[0] ** 2 + v[1] ** 2)) * 1e-3
    maten[(maten == 0).all(1)] = (0.0003, 0)
    kand = x[los][:, None] + maten[None, :, :1] * binnen[:, None] - maten[None, :, 1:] * n[:, None]  # punt, maat, 3
    i = np.arange(1500) + 0.5  # dezelfde richtingen als in zicht_op_randen
    a, b = np.arccos(1 - i / 750), np.pi * (1 + 5**0.5) * i
    straal = np.stack([np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)], 1)
    open_ = np.zeros(kand.shape[:2])
    for D in standen.values():
        W = {m: R.vervorm(v[0], v[2], v[3], D) for m, v in A_.items()}
        S = L.Straal(*_samen([(W[m], A_[m][1]) for m in W])[:2]).scene
        for deel, naast in ((0.35, 0), (0.7, 0), (1.0, 0), (1.0, 0.25), (1.0, 0.5), (1.0, -0.25), (1.0, -0.5)):  # ook halverwege de buren
            j = np.clip(np.arange(len(los)) + int(np.sign(naast)), 0, len(los) - 1)
            q = (1 - deel) * x[los][:, None] + deel * kand
            q = ((1 - abs(naast)) * q + abs(naast) * kand[j]).reshape(-1, 3)
            j = np.repeat(np.arange(len(los)), len(maten))
            q = R.vervorm(q, bot[nr][j], gew[nr][j], D)
            o, r = np.repeat(q, len(straal), 0), np.tile(straal, (len(q), 1))
            open_ += (S.run((o + 1e-5 * r).astype(np.float32), r.astype(np.float32), output=1)["primID"] < 0).reshape(*open_.shape, -1).sum(2)
    beste = open_.argmin(1)  # de maten staan van kort naar lang
    print("  omslag", [(j, (maten[b] * 1e3).round(1).tolist(), int(open_[j, b])) for j, b in enumerate(beste)], flush=True)
    return kand[np.arange(len(los)), beste]


def kap_deuk(x, tri, kap, werk, v1, f, kraag):
    """Drukt de kap in achter de nek (10_nek). Niet waar geen leer ligt, niet op de rand van de kap en niet door hoofd of kraag heen."""
    from samen_arm import J, KAP_BOVEN, assen
    from scipy.spatial import cKDTree

    C, OP, VOOR = assen()
    M = np.stack([VOOR, OP, C], 1)
    loc = lambda q: (np.asarray(q, float) - J) @ M
    pk = np.unique(tri[kap])
    q = loc(x[pk])
    rand = np.unique(L.open_randen(tri[kap])[0])

    def schiet(q_, t, van, naar):
        r = L.Straal(q_, t).scene.run(np.c_[q[:, :2], np.full(len(q), van)].astype(np.float32), np.tile(np.float32([0, 0, naar]), (len(q), 1)), output=1)
        return np.where(r["primID"] >= 0, van + naar * r["tfar"], np.nan)

    nek = schiet(loc(werk["10_nek"][0]), werk["10_nek"][1], 0.4, -1)  # diepste kant
    leer = np.isfinite(schiet(loc(werk["10_leren_lap"][0]), werk["10_leren_lap"][1], -0.4, 1))
    nodig = np.where(np.isfinite(nek) & leer, np.maximum(nek + 0.0006 - q[:, 2], 0), 0)
    kern = np.flatnonzero(nodig)
    af, i = cKDTree(q[kern, :2]).query(q[:, :2])
    duw = np.maximum(nodig, nodig[kern][i] * R.glad(1 - af / 0.012)) * leer
    los = R.glad(cKDTree(loc(x[rand])[:, :2]).query(q[:, :2])[0] / 0.006)
    hoofd = np.fmin(schiet(loc(v1), f, -0.4, 1), schiet(loc(x), kraag, -0.4, 1))
    dicht = cKDTree(loc(x[np.unique(kraag)])[:, :2]).query(q[:, :2])[0]  # rond de kraag blijft hij helemaal staan
    los = los * R.glad((dicht - 0.002) / 0.005)
    duw = np.minimum(duw * los, np.maximum(np.where(np.isfinite(hoofd), hoofd - KAP_BOVEN, np.inf) - q[:, 2], 0))
    # Wat van de ingedrukte huid ergens te zien zou zijn (schuin onder het leer door), blijft staan. Zonder de bewegende arm gemeten.
    from samen_arm import _samen

    vast = _samen([werk[n] for n in sorted(werk)] + [(v1, f)])
    nr_kap = np.full(len(x), -1)
    nr_kap[pk] = np.arange(len(pk))
    for ronde in range(12):
        y = x.copy()
        y[pk] += duw[:, None] * C
        S, gezien = L.Straal(*_samen([(y, tri), vast[:2]])[:2]), np.zeros(len(pk), bool)
        for az in range(-180, 180, 20):
            for el in (-75, -45, -20, 0, 20, 45, 75):
                vl = np.unique(S.zicht(J, 0.11, az, 440, 440, el=el)["f"])
                w = nr_kap[tri[vl[(vl >= 0) & (vl < len(tri))]]].ravel()
                gezien[w[w >= 0]] = True
        gezien &= duw > 2e-4
        if not gezien.any():
            break
        duw *= R.glad((cKDTree(q[gezien, :2]).query(q[:, :2])[0] - 0.003) / 0.009)
    x[pk] += duw[:, None] * C
    m = np.isfinite(nek)
    uit = {"nek_voorbij_de_kap_mm": [round(float(np.nanmax((nek - q[:, 2])[m]) * 1e3), 1), round(float(np.nanmax((nek - q[:, 2] - duw)[m]) * 1e3), 1)], "punten": int((duw > 1e-6).sum()), "grootste_mm": round(float(duw.max() * 1e3), 1)}
    print("  kap achter de nek", uit, flush=True)
    return uit


def zet_normaal(d, was, nu, tri):
    """Hoeknormalen rond verschoven punten: wat er stond, plus het verschil tussen de puntnormaal na en voor."""
    anders = np.linalg.norm(nu - was, axis=1) > 1e-7
    for _ in range(2):
        s = np.flatnonzero(anders[tri].any(1))
        anders[np.unique(tri[s])] = True
    u, t = np.unique(tri[s], return_inverse=True)
    nr, eerste = L.las(np.asarray(was[u], np.float32))
    t = nr[t.reshape(-1, 3)]
    ver = L.puntnormaal(nu[u][eerste], t) - L.puntnormaal(was[u][eerste], t)
    m = np.linalg.norm(ver, axis=1) > 1e-6
    q = m[t]
    cn = d["cn"][s]
    cn[q] = L.eenheid(cn[q] + ver[t[q]])
    d["cn"][s] = cn


# ================================================================ slang


def slang(d, pad, W_oud, arm, standen):
    """Zoekt loop en gewichten van de slang. pad = hartlijn in rust, W_oud = gewichten per punt van pad (alle botten), arm = de
    bewegende delen als [(punten, botten, gewichten)]. Geeft de nieuwe hartlijn en de gewichten erop; past d aan waar de huid wijkt."""
    from scipy.optimize import minimize
    from scipy.spatial import cKDTree

    namen, x, tri = d["botnamen"].tolist(), d["co"].astype(float), d["tri"]
    bi = [namen.index(b) for b in SLANGBOTTEN]
    lang = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pad, axis=0), axis=1))]
    m = int(round(lang[-1] / 0.004)) + 1
    s = np.linspace(0, lang[-1], m)
    op = lambda a: np.stack([np.interp(s, lang, k) for k in a.T], 1)
    X0, W0 = op(pad), op(W_oud[:, bi])
    W0 /= W0.sum(1, keepdims=True)
    st = list(standen)
    near = np.flatnonzero(cKDTree(X0).query(x[tri].mean(1))[0] < 0.09)
    u, t = np.unique(tri[near], return_inverse=True)
    t = t.reshape(-1, 3)
    Y = [R.vervorm(x[u], d["bot"][u].astype(int), d["gewicht"][u], standen[n]) for n in st]
    A = [cKDTree(np.concatenate([R.vervorm(q, b, g, standen[n]) for q, b, g in arm])) for n in st]
    bollen, normaal = [L.bol(y, t) for y in Y], [L.puntnormaal(y, t) for y in Y]
    M = np.stack([standen[n][bi][:, :3] for n in st])
    vast_x = (s < 0.012) | (s > lang[-1] - 0.012)
    top = s > lang[-1] - STAR_TOP
    vast_w = (s < 0.006) | top
    W0[top] = np.eye(len(bi))[-1]
    worm = np.abs(X0[:, 2] - 1.182) < 0.009  # hier zit de slangklem: die is hard en heeft overal hetzelfde gewicht
    los = ~vast_x
    ruim = LOS + np.max([extra * R.glad(1 - (np.abs(X0[:, 2] - z) - half) / 0.010) for z, half, extra in DIKKER], 0)

    def lees(th):
        X = X0 + th[: 3 * m].reshape(m, 3) * 1e-3 * los[:, None]
        v = th[3 * m :].reshape(m, -1)
        e = np.exp(v - v.max(1, keepdims=True))
        return X, e / e.sum(1, keepdims=True)

    def zet(X, W):
        Q = np.einsum("pbij,nj->pnbi", M, np.c_[X, np.ones(m)])
        return Q, np.einsum("nb,pnbi->pni", W, Q)

    def om(P):
        C, N, AC = np.zeros_like(P), np.zeros_like(P), np.zeros_like(P)
        for i in range(len(st)):
            C[i], f, _ = bollen[i](P[i])
            w = L.bary(C[i], *(Y[i][t[f, a]] for a in range(3)))
            N[i] = L.eenheid((w[:, :, None] * normaal[i][t[f]]).sum(1))
            AC[i] = A[i].data[A[i].query(P[i])[1]]
        return C, N, AC

    def kosten(th, C, N, AC):
        X, W = lees(th)
        Q, P = zet(X, W)
        gP, gX, gW = np.zeros_like(P), np.zeros_like(X), np.zeros_like(W)
        k = np.maximum(ruim - ((P - C) * N).sum(-1), 0) * 1e3 * los  # boven de stof
        E = 3 * (k**2).sum()
        gP -= 6e3 * k[..., None] * N
        a = P - AC  # vrij van de arm
        al = np.maximum(np.linalg.norm(a, axis=-1), 1e-9)
        k = np.maximum(BUIS + 0.004 - al, 0) * 1e3 * los
        E += 3 * (k**2).sum()
        gP -= 6e3 * k[..., None] * a / al[..., None]
        e, e0 = P[:, 1:] - P[:, :-1], X[1:] - X[:-1]  # rek en stuik
        l, l0 = np.linalg.norm(e, axis=-1), np.linalg.norm(e0, axis=-1)
        r = l / l0
        k = np.maximum(r - MAXREK, 0) + np.minimum(r - 0.80, 0)
        E += 4000 * (k**2).sum()
        g = (8000 * k / l0 / l)[..., None] * e
        gP[:, 1:] += g
        gP[:, :-1] -= g
        g = -((8000 * k * r).sum(0) / l0**2)[:, None] * e0
        gX[1:] += g
        gX[:-1] -= g
        dx = (X - X0) * 1e3  # een stijve slang, zo dicht mogelijk bij waar hij lag
        dd = dx[2:] - 2 * dx[1:-1] + dx[:-2]
        E += 60 * (dd**2).sum() + 0.02 * (dx**2).sum()
        for a_, b_ in ((slice(2, None), 1), (slice(1, -1), -2), (slice(None, -2), 1)):
            gX[a_] += 120e3 * b_ * dd
        gX += 40 * dx
        dw = W[2:] - 2 * W[1:-1] + W[:-2]
        E += 3000 * (dw**2).sum()
        for a_, b_ in ((slice(2, None), 1), (slice(1, -1), -2), (slice(None, -2), 1)):
            gW[a_] += 6000 * b_ * dw
        w, kw = W - W0, np.where(vast_w, 1e5, 0.02)[:, None]
        E += (kw * w**2).sum()
        gW += 2 * kw * w
        w = W[worm] - W[worm].mean(0)
        E += 2e4 * (w**2).sum()
        gW[worm] += 4e4 * w
        gX += np.einsum("pni,nb,pbij->nj", gP, W, M[..., :3])
        gW += np.einsum("pni,pnbi->nb", gP, Q)
        return E, np.r_[(gX * 1e-3 * los[:, None]).ravel(), (W * (gW - (W * gW).sum(1, keepdims=True))).ravel()]

    th = np.r_[np.zeros(3 * m), np.log(np.maximum(W0, 2e-3)).ravel()]
    for _ in range(14):
        th = minimize(kosten, th, om(zet(*lees(th))[1]), jac=True, method="L-BFGS-B", options=dict(maxiter=400, maxfun=600)).x
    X, W = lees(th)
    W[top] = np.eye(len(bi))[-1]
    P = zet(X, W)[1]
    rek_ = np.linalg.norm(np.diff(P, axis=1), axis=-1) / np.linalg.norm(np.diff(X, axis=0), axis=-1)

    # ---- een buis om de hartlijn; waar die de huid raakt (de einden liggen vast) wijkt de huid
    fijn = np.linspace(0, lang[-1], 4 * m)
    op2 = lambda a: np.stack([np.interp(fijn, s, k) for k in a.T], 1)
    Xf, Wf = op2(X), op2(W)
    T = L.eenheid(np.gradient(Xf, axis=0))
    n1 = L.eenheid(np.cross(T, [0.3, 1.0, 0.2]))
    n2 = np.cross(T, n1)
    hoek = np.arange(16) * math.pi / 8
    dik = BUIS + np.interp(fijn, s, ruim - LOS)[:, None, None]
    buis = (Xf[:, None] + dik * (np.cos(hoek)[None, :, None] * n1[:, None] + np.sin(hoek)[None, :, None] * n2[:, None])).reshape(-1, 3)
    Wb = np.repeat(Wf, len(hoek), 0)
    B = {n: np.einsum("nb,bij,nj->ni", Wb, standen[n][bi][:, :3], np.c_[buis, np.ones(len(buis))]) for n in st}
    nr, eerste = L.las(d["co"][u])
    y, tl = x[u][eerste], nr[t]
    y0 = y.copy()
    n_ = L.puntnormaal(y, tl)
    kd = cKDTree(y)  # gladde richting: met de normalen van de plooien zelf vouwt de stof dubbel
    n_ = L.eenheid(np.stack([n_[k].sum(0) for k in kd.query_ball_point(y, 0.012)]))
    gw = (d["bot"][u][eerste].astype(int), d["gewicht"][u][eerste])
    for ronde in range(12):
        duw, diepst = np.zeros(len(y)), 0.0
        for n in st:
            Yn = R.vervorm(y, *gw, standen[n])
            S, vn = L.Straal(Yn, tl), L.vlaknormaal(Yn, tl)
            af, i = cKDTree(Yn).query(B[n])
            k = np.flatnonzero(af < 0.02)
            k = k[S.binnenin(B[n][k], vn)]
            if len(k):
                np.maximum.at(duw, i[k], np.maximum(af[k] - DEUK_REST, 0))
                diepst = max(diepst, float(af[k].max()))
        print("  slang in de huid, ronde", ronde, round(diepst * 1e3, 1), "mm", flush=True)
        if diepst < DEUK_REST + 0.0002:
            break
        k = np.flatnonzero(duw > 0.0002)
        af, i = cKDTree(y0[k]).query(y0, 24, distance_upper_bound=0.016)
        g = np.where(np.isfinite(af), R.glad(1 - (af - 0.002) / 0.014) * np.r_[duw[k], 0][np.minimum(i, len(k))], 0).max(1)
        y -= (0.7 * g)[:, None] * n_
    x2 = x.copy()
    x2[u] = y[nr]
    zet_normaal(d, x, x2, tri)
    d["co"] = np.where(np.linalg.norm(x2 - x, axis=1)[:, None] > 1e-7, x2, d["co"]).astype(np.float32)
    ver = np.linalg.norm(y - y0, axis=1)
    c = {"verschoven_in_rust_mm": round(float(np.linalg.norm(X - X0, axis=1).max() * 1e3), 1), "rek_hartlijn_grootste": round(float(rek_.max()), 2), "huid_ingedrukt_punten": int((ver > 1e-6).sum()), "huid_ingedrukt_grootste_mm": round(float(ver.max() * 1e3), 1)}
    print("  slang", c, flush=True)
    vol_ = np.zeros((m, len(namen)))
    vol_[:, bi] = W
    return X, vol_, c


def zicht_op_randen(p, A_, k, standen, zonder=("LV01_T_haar_voorlopig",), groep=None, stukjes=None):
    """Is de losse rand van zoom of kraag ergens te zien? Vanaf twee plekken op elk stukje rand gaan 1500 stralen naar alle kanten.
    Een vrije straal telt als ook minstens 3 van 20 stralen die er 0,3 graad naast liggen vrij zijn (anders glipt hij door een naad)."""
    from samen_arm import _samen

    f = p.w("herstel_randen.npz")
    q, t = A_["LV01_T_lichaam"][:2]
    if groep:
        pass
    elif os.path.exists(f):
        z = np.load(f)
        groep = {"zoom": z["zoom"], "kraag": z["omslag"]}
    else:
        Q, n0 = p.lees("rand"), np.flatnonzero(k["driehoek_in"] < 0)
        nz, nk = len(Q["zoom"]), len(Q["kraag"])
        groep = {n: t[s][1::2][:, 1:] for n, s in (("zoom", n0[-nz - nk : -nk]), ("kraag", n0[-nk:]))}
    i = np.arange(1500) + 0.5
    a, b = np.arccos(1 - i / 750), np.pi * (1 + 5**0.5) * i
    straal = np.stack([np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)], 1)
    rng = np.random.default_rng(1)
    uit = {}
    for naam, D in standen.items():
        W = {n: R.vervorm(v[0], v[2], v[3], D) for n, v in A_.items() if n not in zonder}
        S, y, rij = L.Straal(*_samen([(W[n], A_[n][1]) for n in W])[:2]).scene, W["LV01_T_lichaam"], {}
        vrij = lambda o, r: S.run((o + 1e-5 * r).astype(np.float32), r.astype(np.float32), output=1)["primID"] < 0
        for n, e in groep.items():
            o = np.concatenate([(1 - c) * y[e[:, 0]] + c * y[e[:, 1]] for c in (0.25, 0.75)])
            j, m = np.divmod(np.flatnonzero(vrij(np.repeat(o, len(straal), 0), np.tile(straal, (len(o), 1)))), len(straal))
            if len(j):
                r = L.eenheid(np.repeat(straal[m], 20, 0) + rng.normal(0, 0.005, (20 * len(m), 3)))
                echt = vrij(np.repeat(o[j], 20, 0), r).reshape(-1, 20).sum(1) >= 3
                j = j[echt]
            if stukjes is not None:
                stukjes.update(np.unique(j % len(e)).tolist())
            rij[n] = {"plekken_te_zien": len(np.unique(j)), "van": len(o), "deel_van_alle_richtingen": round(float(np.bincount(j, minlength=1).max() / len(straal)), 4)}
        uit[naam] = rij
        print("  zicht op losse randen", naam, rij, flush=True)
    return uit
