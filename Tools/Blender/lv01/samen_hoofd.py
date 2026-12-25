"""Zet het hoofd met MetaHuman-topologie op het lichaam van LV01, met een gesloten naad in de hals.

Gebruik: python samen_hoofd.py <lichaam.blend> <kaart.npz> <uitvoermap> [stap ...]
Zonder stap loopt alles. Elke stap leest de tussenbestanden van de vorige uit <uitvoermap>/werk.

  haal       meshes, kaarten, skelet en hoofd uit de blends naar npz
  lijn       snijlijn tussen kleren en huid (minimale snede langs de holle knik)
  vorm       hoofd op zijn plaats, bovenborst onder de kleren, onderrand op de huid van de borst
  rand       strook tussen onderrand en borsthuid, zoom en verborgen kraag aan de kleren
  kleur      hoofdkaart, normaalkaart, strook en hemdrand op de kleur van het lichaam
  haar       voorlopig haar en baard uit het oude hoofd van het lichaam
  gewichten  voorlopige gewichten van hoofd en hals
  blend      lichaam_hoofd_v1.blend, kaart.npz, plaatsing.json en doel_hals.txt
  meten      leest de blend terug: naad, doorsteken en onveranderde punten, in rust en 14 standen
  beelden    panelen in <uitvoermap>/beelden; een deel kan met beelden:rust,naad,hoofd,standen,geheel

Maten in meter, Z omhoog, het personage kijkt langs -Y. Het hoofd wordt niet gedraaid of geschaald.
"""

import json
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
from lichaam_batterij import _haal, _zonder_knopen, bary, bilineair, bol, eenheid, laplace, las, lussen, open_randen, puntnormaal, randen, rits, stukken, uitlopen, vlaknormaal  # noqa: E402

HUID, REST = 0, 11
VAST_VANAF = 1.545  # vanaf deze hoogte (net onder de adamsappel) blijft elk punt van het hoofd staan
PLAATS = np.array([0.0, 0.007, -0.027])  # verplaatsing van het hoofd (stelsel van de OBJ) naar het lichaam; geen draaiing, geen schaal
ARMSGAT, INKORT = -0.110, 0.012  # voorbij deze x schuift de onderrand naar binnen, tot hoogstens INKORT ervoorbij
MARGE = 0.0035  # zo diep ligt de huid van het hoofd onder de buitenkant van de kleren
PROEF = np.array([(a, b, 6 - a - b) for a in range(7) for b in range(7 - a)]) / 6  # proefplekken op een driehoek
STIJF = 3.0  # gladheid van de vervorming van de bovenborst
# Winst per kanaal (lineair) voor de kleurkaart van het hoofd, zodat gezicht tegenover borst en schouder klopt met Front.png.
TOON = [1.40, 1.62, 2.18]
RIG_GEWICHT = "/mnt/project-files/personage-lv01/lichaam/rig/gewichten.npz"  # gewichten van het oude hoofd en zijn hals
HAAR = np.array([0.0, -0.006, 0.0])  # het oude hoofd stond 6 mm verder naar achter
IRIS, PUPIL = 0.52, 0.17  # halve openingshoek van iris en pupil, in radialen
ZOOM, KRAAG = 0.004, 0.008  # hoe diep de stofrand door de huid van het hoofd steekt; breedte van de verborgen kraag
KRAAG_VRIJ, KRAAG_DIEPST = ARMSGAT, 0.012  # rechts hiervan (x) wordt de kraag niet dieper gelegd; en hoogstens zoveel dieper
STROOK = 0.0035  # breedte van de nieuwe strook tussen de onderrand van het hoofd en de huid van het lichaam
HUIDKANT, STOFKANT = 0.013, 0.008  # zover mag de lijn van de labelgrens liggen, aan de kant van de huid en van de stof
HOOFD = "/mnt/project-files/personage-lv01/hoofd"
VASTE_HALS = None  # pad van een bestaande doel_hals.txt: de hals wordt dan niet opnieuw vervormd maar daaruit gelezen (zie samen_geheel.py)
# In die lijst mag ook de rest van het hoofd anders zijn dan in doel_ogen.txt, zoals de mond in mh_v6_doel/doel_mond_hals_v2.txt.
KAARTEN = os.path.join(HOOFD, "mh_v2", "kaarten")  # kleur.png en normal.png van het hoofd; voor v6: mh_v6/kaarten (hoofd_mh_v6.py)

HERSTEL = None  # functie(p, d) die de lijsten van het nieuwe lichaam nog aanpast voor de blend gemaakt wordt (samen_herstel.py)


class Paden:
    def __init__(self, lichaam, kaart, uit):
        self.lichaam, self.kaart_in, self.uit = (os.path.abspath(v) for v in (lichaam, kaart, uit))
        self.werk, self.beelden = os.path.join(self.uit, "werk"), os.path.join(self.uit, "beelden")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)
        self.blend, self.kaart = os.path.join(self.uit, "lichaam_hoofd_v1.blend"), os.path.join(self.uit, "kaart.npz")

    def w(self, naam):
        return os.path.join(self.werk, naam)

    def lees(self, naam):
        return dict(np.load(self.w(naam + ".npz")))

    def cijfers(self, **deel):
        f = os.path.join(self.uit, "cijfers.json")
        c = json.load(open(f)) if os.path.exists(f) else {}
        c.update(deel)
        json.dump(c, open(f, "w"), indent=1, ensure_ascii=False)


def _mesh(me):
    return dict(co=_haal(me.vertices, "co", 3, np.float32), tri=_haal(me.loops, "vertex_index", 1, np.int32).reshape(-1, 3),
                uv=_haal(me.uv_layers[0].data, "uv", 2, np.float32).reshape(-1, 3, 2))  # fmt: skip


def _beeld(im, naam, p):
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(px)
    np.save(p.w(naam), (np.clip(px.reshape(im.size[1], im.size[0], 4)[:, :, :3], 0, 1) * 255 + 0.5).astype(np.uint8))  # rij 0 = onder, zoals v


def is_atlas(im):
    """De grote kaarten van het lichaam, niet die van de huidkap onder de schouder."""
    return im.name.split("_")[0] in ("Color", "NormalGL", "ORM") and "schouderkap" not in im.name


def _arm_in_delen(p):
    import bpy

    co, tri, n = [], [], 0
    for o in sorted((o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("LV01_arm_")), key=lambda o: o.name):
        o.data.calc_loop_triangles()
        q = _haal(o.data.vertices, "co", 3, np.float32).astype(float)
        M = np.array(o.matrix_world)
        co.append(q @ M[:3, :3].T + M[:3, 3])
        tri.append(np.array([d.vertices for d in o.data.loop_triangles], np.int32) + n)
        n += len(q)
    np.savez(p.w("robotarm.npz"), co=np.concatenate(co).astype(np.float32), tri=np.concatenate(tri), uv=np.zeros((0, 3, 2), np.float32))


def stap_haal(p):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.lichaam)
    for naam in ("lichaam", "hoofd", "robotarm"):
        if "LV01_T_" + naam not in bpy.data.objects:  # arm B: losse delen, met eigen materialen en dus geen plek in de atlas
            _arm_in_delen(p)
            continue
        me = bpy.data.objects["LV01_T_" + naam].data
        np.savez(p.w(f"{naam}.npz"), mat=_haal(me.polygons, "material_index", 1, np.int32), cn=_haal(me.corner_normals, "vector", 3, np.float32).reshape(-1, 3, 3), **_mesh(me))
    for im in bpy.data.images:
        if is_atlas(im):
            _beeld(im, "tex_" + im.name.split("_")[0] + ".npy", p)
    arm = bpy.data.objects["Armature"]
    b = arm.data.bones
    np.savez(p.w("skelet.npz"), namen=[v.name for v in b], ouder=[-1 if v.parent is None else b.find(v.parent.name) for v in b],
             kop=[arm.matrix_world @ v.head_local for v in b])  # fmt: skip
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HOOFD, "mh_v2", "hoofd_mh_v2.blend"))
    for naam in ("LV01_hoofd_tripo", "MH_huid", "MH_tanden", "MH_oogbol_l", "MH_oogbol_r"):
        me = bpy.data.objects[naam].data
        np.savez(p.w(naam + ".npz"), mat=_haal(me.polygons, "material_index", 1, np.int32), **_mesh(me))
        print(naam, [m.name for m in me.materials], flush=True)
    from PIL import Image

    np.save(p.w("mh_kleur.npy"), np.asarray(Image.open(os.path.join(KAARTEN, "kleur.png")).convert("RGB"))[::-1])
    for n in ("basecolor", "hals"):
        _beeld(bpy.data.images[f"tex_{n}.jpg"], f"v1_{n}.npy", p)


# ================================================================ stap lijn


def lees_lichaam(p):
    """De schil met gelaste punten: co, t (gelast), nr (nummer per punt), eerste, n (normaal), lab."""
    z = p.lees("lichaam")
    z["lab"] = np.load(p.kaart_in)["label"]
    z["nr"], z["eerste"] = las(z["co"])
    z["x"], z["t"] = z["co"][z["eerste"]].astype(float), z["nr"][z["tri"]]
    z["n"] = puntnormaal(z["x"], z["t"])
    return z


def randenrij(t):
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    return np.unique(e[e[:, 0] != e[:, 1]], axis=0)


def stap_lijn(p):
    """Scheidt de huid van hals en borst van de kleren: een minimale snede die de holle knik tussen stof en huid volgt,
    dicht bij de grens van de labels (die is zelf rafelig en ligt hier en daar een paar millimeter naast de knik)."""
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.csgraph import breadth_first_order, connected_components, maximum_flow
    from scipy.spatial import cKDTree

    z = lees_lichaam(p)
    x, t, n = z["x"], z["t"], z["n"]
    c = x[t].mean(1)
    k = np.flatnonzero((c[:, 2] > 1.40) & (np.abs(c[:, 0]) < 0.125) & (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]))
    pt, tl = np.unique(t[k], return_inverse=True)
    tl = tl.reshape(-1, 3)
    X, N, lab, c = x[pt], n[pt], z["lab"][k], c[k]
    e = randenrij(tl)
    A = coo_matrix((np.ones(len(e)), e.T), shape=(len(X), len(X))).tocsr()
    A = A + A.T
    W = diags(1 / np.asarray(A.sum(1)).ravel()) @ A
    hol = np.einsum("ij,ij->i", W @ X - X, N)  # positief = holle knik
    for _ in range(3):
        hol = 0.5 * hol + 0.5 * (W @ hol)
    i, j, ea, eb = buren_met_rand(tl)
    zaad = cKDTree(c).query([0, -0.075, 1.50])[1]

    def stuk(m, start):
        q = m[i] & m[j]
        d = connected_components(coo_matrix((np.ones(q.sum()), (i[q], j[q])), shape=(len(k),) * 2), directed=False)[1]
        return m & (d == d[start])

    huid = stuk(lab == HUID, zaad)
    grens = np.intersect1d(np.unique(tl[huid]), np.unique(tl[~huid]))
    ver = cKDTree(X[grens]).query(c)[0]
    kost = 1 / (0.02 + np.clip((hol[ea] + hol[eb]) / 2 / 1.5e-4, 0, 1) ** 1.5)
    cap = np.maximum(np.round(np.linalg.norm(X[ea] - X[eb], axis=1) * kost * 1e4), 1).astype(np.int32)
    bron, put, m, veel = len(k), len(k) + 1, len(k) + 2, np.int32(10**8)
    zb, zp = np.flatnonzero(huid & (ver > HUIDKANT)), np.flatnonzero(~huid & (ver > STOFKANT))
    G = coo_matrix((np.r_[cap, cap, np.full(len(zb) + len(zp), veel, np.int32)],
                    (np.r_[i, j, np.full(len(zb), bron), zp], np.r_[j, i, zb, np.full(len(zp), put)])), shape=(m, m)).tocsr().astype(np.int32)  # fmt: skip
    r = maximum_flow(G, bron, put)
    rest = (G - r.flow).tocsr()
    rest.data = np.maximum(rest.data, 0)
    rest.eliminate_zeros()
    binnen = np.zeros(m, bool)
    binnen[breadth_first_order(rest, bron, return_predecessors=False)] = True
    binnen = stuk(binnen[: len(k)], zaad)
    # eilandjes stof midden in de huid horen bij de huid
    buiten = ~binnen
    d = connected_components(coo_matrix((np.ones((buiten[i] & buiten[j]).sum()), (i[buiten[i] & buiten[j]], j[buiten[i] & buiten[j]])), shape=(len(k),) * 2), directed=False)[1]
    maat = np.bincount(d[buiten], minlength=d.max() + 1)
    binnen |= buiten & (maat[d] < 3000)
    snee = binnen[i] != binnen[j]
    print("  snede %.0f mm; binnen %d driehoeken; huidlabel buiten %d, stoflabel binnen %d; grootste afstand tot labelgrens %.1f mm" % (
        1e3 * np.linalg.norm(X[ea[snee]] - X[eb[snee]], axis=1).sum(), binnen.sum(), (huid & ~binnen).sum(), (binnen & (lab != HUID)).sum(), 1e3 * max(ver[i[snee]].max(), ver[j[snee]].max())), flush=True)
    np.savez(p.w("lijn.npz"), binnen=k[binnen])


def buren_met_rand(t):
    """Paren driehoeken die een rand delen, met de twee punten van die rand."""
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    f = np.tile(np.arange(len(t)), 3)
    s = e[:, 0].astype(np.int64) * (1 << 32) + e[:, 1]
    o = np.argsort(s, kind="stable")
    g = np.flatnonzero(s[o][1:] == s[o][:-1])
    return f[o[g]], f[o[g + 1]], e[o[g], 0], e[o[g], 1]


# ================================================================ stap vorm


def lees_hoofd():
    from hoofd_mh import lees_obj

    v, vt, d = lees_obj(os.path.join(HOOFD, "mh_v3_ogen", "MHC_tripo_v1_huid_v3.obj"))
    f, ft = d["MH_huid"]
    return v, vt, f, ft


def randlus(f):
    (rij, dicht), = lussen(open_randen(f)[0])
    assert dicht
    return np.array(rij)


def hals_uit_lijst(v0):
    """De punten van het hoofd op het lichaam, uit een bestaande doel_hals.txt (personage in MetaHuman, cm)."""
    st = np.load(os.path.join(HOOFD, "mh_v2_terug", "stand.npz"))
    oud, nieuw = (np.loadtxt(b)[: len(v0)] for b in (os.path.join(HOOFD, "mh_v3_ogen", "doel_ogen.txt"), VASTE_HALS))
    anders = np.abs(nieuw - oud).max(1) > 0
    v1 = v0 + PLAATS
    v1[anders] = (nieuw[anders] - st["t"]) @ st["R"] / 100 + PLAATS
    print("  hals uit %s: %d punten" % (VASTE_HALS, anders.sum()), flush=True)
    return v1, np.zeros(len(v0))


def duw_hals(p, z, v0, f, kl, hu, lijnboom, rand):
    """Verschuift hals en bovenborst van het hoofd tot ze onder de kleren liggen en op de huid van de borst aansluiten."""
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.csgraph import dijkstra
    from scipy.sparse.linalg import splu

    x, t, v = z["x"], z["t"], v0 + PLAATS
    u = np.maximum(ARMSGAT - v[:, 0], 0) * (v[:, 2] < VAST_VANAF)  # rechts stak de onderrand door het armsgat naar buiten
    v[:, 0] += u - INKORT * (1 - np.exp(-u / INKORT))
    n = puntnormaal(v, f)
    L = laplace(f, len(v))
    e = randenrij(f)
    G = coo_matrix((np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1), e.T), shape=(len(v),) * 2).tocsr()
    van_rand = dijkstra(G, directed=False, indices=rand, min_only=True)
    for _ in range(12):
        n = eenheid(n - 0.7 * (L @ n))
    alles = np.concatenate([kl, hu])
    stof = np.arange(len(alles)) < len(kl)
    from lichaam_batterij import Straal

    S = Straal(x, t[alles])
    ra = p.lees("robotarm")
    ra_t = ra["tri"][ra["co"][ra["tri"][:, 0], 2] > 1.36]
    alles_co, alles_t = np.concatenate([x, ra["co"]]), np.concatenate([t[kl], ra_t + len(x)])
    schild = Straal(alles_co, alles_t)  # wat het hoofd aan het zicht onttrekt
    kandidaat = np.flatnonzero((van_rand < 0.16) & (v[:, 2] < VAST_VANAF))
    h, dieper = np.zeros(len(v)), np.zeros(len(v))
    lab, nst = z["lab"][alles], eenheid(vlaknormaal(x, t[alles]))
    hoeken = np.arange(8) * np.pi / 4
    LL = (L.T @ L).tocsr()
    for ronde in range(30):
        q = v + h[:, None] * n
        r = S.scene.run((q[kandidaat] + n[kandidaat] * 0.03).astype(np.float32), -n[kandidaat].astype(np.float32), output=1)
        raak = r["primID"]
        s = 0.03 - r["tfar"]  # hoogte van het lichaam boven het punt
        ok = (raak >= 0) & (s < 0.026) & (s > -0.012) & (lab[np.maximum(raak, 0)] != REST)
        op_stof = ok & stof[np.maximum(raak, 0)]
        bij = lijnboom.query(q[kandidaat])[0]
        w, doel = np.zeros(len(v)), np.zeros(len(v))
        # onder stof: minstens MARGE eronder; huid: op de hoogte van de huid, sterk vlak bij de kleren en bij de onderrand
        a = kandidaat[op_stof]
        if ronde > 6:  # schuin kijken: waar het hoofd naast een bretel of door een plooi te zien is, moet het dieper
            onder = np.zeros(len(v), bool)
            onder[a] = True
            fm = np.flatnonzero(onder[f].any(1))
            pm = (q[f[fm]][:, None] * PROEF[None, :, :, None]).sum(2)
            nm = eenheid((n[f[fm]][:, None] * PROEF[None, :, :, None]).sum(2)).reshape(-1, 3)
            pm = pm.reshape(-1, 3)
            r = S.scene.run((pm + nm * 0.03).astype(np.float32), -nm.astype(np.float32), output=1)["primID"]
            proef = (r >= 0) & stof[np.maximum(r, 0)] & (lijnboom.query(pm)[0] > 0.009) & (pm[:, 0] > -0.095)
            u = eenheid(np.cross(nm, [0.3, 0.2, 1.0]))
            w2 = np.cross(nm, u)
            bloot = np.zeros(len(pm), bool)
            for hk in list(hoeken) + [None]:
                kijk = nm if hk is None else eenheid(nm + 0.8 * (np.cos(hk) * u + np.sin(hk) * w2))
                bloot |= schild.scene.run((pm + 2e-4 * nm).astype(np.float32), kijk.astype(np.float32), output=1)["primID"] < 0
            bloot &= proef
            nu = np.unique(f[fm][bloot.reshape(len(fm), -1).any(1)])
            dieper[nu] += 0.0005
        # stof vlak onder het punt (het hemd naast of onder een bretel): daar moet het hoofd ook nog onder
        r = S.scene.run((q[a] + n[a] * 1e-4).astype(np.float32), -n[a].astype(np.float32), output=1)
        m = (r["primID"] >= 0) & (r["tfar"] < 0.006)
        m &= stof[np.maximum(r["primID"], 0)] & ((nst[np.maximum(r["primID"], 0)] * n[a]).sum(1) > 0.5) & (lab[np.maximum(r["primID"], 0)] != REST)
        waar = pm[bloot] if ronde > 6 else None
        te = np.where(m, -r["tfar"], s[op_stof]) - MARGE
        actief = (te < 0) | (h[a] < -1e-5)
        w[a[actief]], doel[a[actief]] = 3.0, h[a[actief]] + np.minimum(te[actief], -h[a[actief]])
        w[a[~actief]] = np.where(h[a[~actief]] > 0, 0.5, 0.05)  # nooit omhoog onder de kleren
        b = kandidaat[ok & ~op_stof]
        kracht = np.maximum(np.exp(-((bij[ok & ~op_stof] / 0.010) ** 2)), 0.8 * np.exp(-((van_rand[b] / 0.020) ** 2)))
        w[b], doel[b] = kracht, h[b] + s[ok & ~op_stof]
        if ronde > 6:  # wat bloot lag gaat per ronde een stap dieper en blijft daar
            c = np.flatnonzero(dieper > 0)
            doel[c] = np.minimum(np.where(w[c] >= 3, doel[c], 1.0), h[c] - 0.0006 * np.isin(c, nu))
            w[c] = 3.0
        vast = np.ones(len(v))
        vast[kandidaat] = 0
        # hoe verder van de kleren en de onderrand, hoe liever het punt blijft staan
        blijf = 0.02 * np.clip((np.minimum(bij, van_rand[kandidaat]) - 0.012) / 0.02, 0, 1) ** 2
        rust = np.zeros(len(v))
        rust[kandidaat] = np.where(op_stof, 0, blijf)
        M = (diags(w + rust + vast * 1e4) + STIJF * LL).tocsc()
        h = splu(M).solve(w * doel)
    h[np.abs(h) < 2e-5] = 0
    v1 = v + h[:, None] * n
    # waar het duwen een plooi dichtkneep (sleutelbeen rechts): die plek glad trekken
    ei, ej, ea, eb = buren_met_rand(f)
    voor_ = (v[:, 2] < 1.52) & (v[:, 1] < -0.03) & (np.abs(v[:, 0]) < 0.08)
    for ronde in range(8):
        nv = eenheid(vlaknormaal(v1, f))
        scherp = np.degrees(np.arccos(np.clip((nv[ei] * nv[ej]).sum(1), -1, 1))) > 55
        plek = np.zeros(len(v))
        plek[np.unique(np.concatenate([f[ei[scherp]].ravel(), f[ej[scherp]].ravel()]))] = 1
        plek *= voor_
        print("  dichtgeknepen plooi, ronde %d: %d punten" % (ronde, plek.sum()), flush=True)
        if not plek.any():
            break
        for _ in range(3):
            plek = np.maximum(plek, 0.75 * (plek - L @ plek))
        plek[rand] = 0
        for _ in range(4):
            v1 = v1 - 0.5 * plek[:, None] * (L @ v1)
    g = np.linalg.norm(v1 - v0 - PLAATS, axis=1)
    print("  proefplekken van het hoofd die onder de kleren nog te zien zijn: %d van %d" % (bloot.sum(), proef.sum()), waar[:: max(1, len(waar) // 8)].round(3).tolist(), flush=True)
    print("  hoofd: %d punten verschoven, grootste %.1f mm, mediaan %.1f; hoogste verschoven punt z %.3f; onderrand grootste %.1f mm" % (
        (g > 1e-5).sum(), g.max() * 1e3, np.median(g[g > 1e-5]) * 1e3, v1[g > 1e-4][:, 2].max(), g[rand].max() * 1e3), flush=True)
    return v1, h


def stap_vorm(p):
    """Zet het hoofd op zijn plaats, legt hals en bovenborst onder de kleren en maakt de rand van het lichaam."""
    from scipy.spatial import cKDTree

    z = lees_lichaam(p)
    x, t = z["x"], z["t"]
    v0, _, f, _ = lees_hoofd()
    binnen = np.zeros(len(t), bool)
    binnen[p.lees("lijn")["binnen"]] = True
    streek = x[t].mean(1)[:, 2] > 1.36
    kl, hu = np.flatnonzero(streek & ~binnen), np.flatnonzero(binnen)
    # snijlijn: randen tussen stof en huid
    ek, eh = randenrij(t[kl]), randenrij(t[hu])
    lijn = np.intersect1d(ek[:, 0] * (1 << 32) + ek[:, 1], eh[:, 0] * (1 << 32) + eh[:, 1])
    lijn = np.stack([lijn >> 32, lijn & 0xFFFFFFFF], 1)
    lijnboom = cKDTree(x[lijn].mean(1))
    rand = randlus(f)
    v1, h = hals_uit_lijst(v0) if VASTE_HALS else duw_hals(p, z, v0, f, kl, hu, lijnboom, rand)
    nh = puntnormaal(v1, f)

    # ---- de huid onder de onderrand blijft; wat het hoofd bedekt gaat weg
    pt = np.unique(t[hu])
    zoek = bol(v1, f)
    q, vl, _ = zoek(x[pt])
    is_rand = np.zeros(len(v1), bool)
    is_rand[rand] = True
    wq = bary(q, *(v1[f[vl, k]] for k in range(3)))
    op_rand = (wq * is_rand[f[vl]]).sum(1) > 0.999
    r = x[pt] - q
    nq = eenheid((wq[:, :, None] * nh[f[vl]]).sum(1))
    langs = np.linalg.norm(r - (r * nq).sum(1, keepdims=True) * nq, axis=1)
    houd = np.zeros(len(x), bool)
    houd[pt[op_rand & (langs > STROOK)]] = True
    blijft = houd[t[hu]].all(1)
    i, j, _, _ = buren_met_rand(t[hu][blijft])
    deel = stukken(i, j, blijft.sum())
    grootst = np.bincount(deel).argmax()
    lap = hu[blijft][deel == grootst]
    print("  lap huid onder de rand: %d driehoeken, stukken %s" % (len(lap), np.sort(np.bincount(deel))[::-1][:5]), flush=True)
    np.savez(p.w("vorm.npz"), v0=v0, v1=v1, h=h, f=f, nh=nh, rand=rand, lap=lap, stof=kl, huid=hu, lijn=lijn)


# ================================================================ stap rand


def stap_rand(p):
    """De nieuwe rand van het lichaam: een strook huid tot op de onderrand van het hoofd, een zoom aan de kleren die door de
    huid van het hoofd steekt, en een verborgen kraag onder de kleren op de rest van de onderrand."""
    z, V = lees_lichaam(p), p.lees("vorm")
    x, t, n = z["x"], z["t"], z["n"]
    v1, f, nh, rand = V["v1"], V["f"], V["nh"], V["rand"]
    kl, lap = V["stof"], V["lap"]
    streek = np.concatenate([kl, V["huid"]])
    weg = _zonder_knopen(t[streek], ~np.isin(streek, np.concatenate([kl, lap])), True)
    houd = streek[~weg]
    buiten_streek = np.flatnonzero(~np.isin(np.arange(len(t)), streek))
    e, _ = open_randen(t[houd])
    raakt = np.isin(e, np.unique(t[streek[weg]])).all(1) & (x[e][:, :, 2] > 1.40).all(1)
    lus = max((r for r, dicht in lussen(e[raakt]) if dicht), key=len)
    print("  rand van het lichaam rond de hals: %d punten; %d driehoeken extra weg tegen knopen" % (len(lus), weg.sum() - (~np.isin(streek, np.concatenate([kl, lap]))).sum()), flush=True)
    lus = np.array(lus)

    # welk deel van die lus ligt buiten de onderrand van het hoofd, vooraan op de borst
    q, vl, _ = bol(v1, f)(x[lus])
    w = bary(q, *(v1[f[vl, k]] for k in range(3)))
    is_rand = np.zeros(len(v1), bool)
    is_rand[rand] = True
    r = x[lus] - q
    nq = eenheid((w[:, :, None] * nh[f[vl]]).sum(1))
    hoog = (r * nq).sum(1)
    langs = np.linalg.norm(r - hoog[:, None] * nq, axis=1)
    voor = ((w * is_rand[f[vl]]).sum(1) > 0.999) & (langs > 0.0008) & (x[lus][:, 1] < -0.04) & (np.abs(x[lus][:, 0]) < 0.08)
    a = np.flatnonzero(voor)
    # draai de lus zo dat het voorste stuk aaneen ligt
    gat = np.diff(np.r_[a, a[0] + len(lus)])
    start = a[(gat.argmax() + 1) % len(a)]
    lus, voor, hoog, nq = (np.roll(q_, -start, axis=0) for q_ in (lus, voor, hoog, nq))
    eind = np.flatnonzero(voor).max() + 1
    R = np.r_[lus[-2:], lus[: eind + 2]]
    knik_in = -np.r_[hoog[-2:], hoog[: eind + 2]][:, None] * np.concatenate([nq[-2:], nq[: eind + 2]])
    # onderrand van het hoofd ertegenover
    ia, ib = (int(np.linalg.norm(v1[rand] - x[k], axis=1).argmin()) for k in (R[-1], R[0]))
    P = [int(rand[k % len(rand)]) for k in range(ia, ib + 1 if ib >= ia else ib + len(rand) + 1)]
    print("  strook: %d punten van het lichaam tegen %d van de onderrand; hoogteverschil mediaan %.2f, grootste %.2f mm" % (len(R), len(P), np.median(np.abs(hoog[:eind])) * 1e3, np.abs(hoog[:eind]).max() * 1e3), flush=True)
    assert 5 < len(P) < 60

    # de lap huid schuift het laatste beetje naar het vlak van het hoofd; de punten op de kleren blijven staan
    schuif = np.zeros((len(x), 3))
    lijnpunt = np.unique(V["lijn"])
    lp = np.unique(t[lap])
    m = np.isin(R, lp) & ~np.isin(R, lijnpunt)
    vast = np.concatenate([R[m], np.intersect1d(lp, lijnpunt)])
    u, tl = np.unique(t[lap], return_inverse=True)
    i = np.searchsorted(u, vast)
    waarde = np.concatenate([knik_in[m], np.zeros((len(vast) - m.sum(), 3))])
    schuif[u] = uitlopen(tl.reshape(-1, 3), len(u), i, waarde, 0.0, 0.015)
    x2 = x + schuif
    print("  huid van het lichaam verschoven: %d punten, grootste %.2f mm" % ((np.linalg.norm(schuif, axis=1) > 1e-5).sum(), np.linalg.norm(schuif, axis=1).max() * 1e3), flush=True)

    # nieuwe punten: onderrand (92), zoom, kraag
    tr = rits(R.tolist(), P, x2, v1, False)
    M = len(x)
    plek = {int(k): M + j for j, k in enumerate(rand)}
    strook = np.array([[h if s_ == "R" else plek[h] for s_, h in d] for d in tr])
    strook = strook[(strook[:, 0] != strook[:, 1]) & (strook[:, 1] != strook[:, 2]) & (strook[:, 0] != strook[:, 2])]
    # zoom: elk punt van de stofrand dat niet aan de strook hangt
    zq = lus[eind + 1: len(lus) - 1]
    q, vl, _ = bol(v1, f)(x[zq])
    w = bary(q, *(v1[f[vl, k]] for k in range(3)))
    nz = eenheid((w[:, :, None] * nh[f[vl]]).sum(1))
    zoom_x = x[zq] - ZOOM * nz
    z0 = M + len(rand)
    zoom = []
    for j in range(len(zq) - 1):
        a_, b_ = zq[j], zq[j + 1]
        zoom += [[b_, a_, z0 + j], [b_, z0 + j, z0 + j + 1]]
    # kraag: rest van de onderrand, naar buiten en iets naar binnen toe
    k0 = z0 + len(zq)
    m = len(rand)
    los = [int(rand[k % m]) for k in range(ib % m, ib % m + m - len(P) + 2)]
    e_, vlak = open_randen(f)
    uitw = np.zeros((len(v1), 3))
    for (a_, b_), fl in zip(e_, vlak):
        c = v1[f[fl]].mean(0)
        richt = np.cross(v1[b_] - v1[a_], nh[a_] + nh[b_])
        richt *= np.sign(richt @ ((v1[a_] + v1[b_]) / 2 - c))
        uitw[a_] += richt
        uitw[b_] += richt
    uitw = eenheid(uitw)
    kraag_x = v1[los] + KRAAG * uitw[los] - 0.004 * nh[los]
    if KRAAG_VRIJ < ARMSGAT:  # met een kap in het armsgat: daar gaat de kraag recht het lijf in, want de onderrand van het hoofd is er gekreukt
        m_ = v1[los][:, 0] < ARMSGAT + 0.035
        kraag_x[m_] = v1[los][m_] + KRAAG * np.array([0.95, 0.0, -0.31])
    # nergens door de kleren heen: minstens 5 mm eronder, ook tussen de punten
    from lichaam_batterij import Straal

    S = Straal(x, t[kl])
    for _ in range(3):
        fijn = np.concatenate([(1 - a_) * kraag_x[:-1] + a_ * kraag_x[1:] for a_ in (0, 0.25, 0.5, 0.75)])
        nf = np.tile(nh[los][:-1], (4, 1))
        s_ = S.scene.run((fijn + 0.03 * nf).astype(np.float32), -nf.astype(np.float32), output=1)
        tekort = np.where(s_["primID"] >= 0, np.clip(0.005 - (0.03 - s_["tfar"]), 0, 0.03), 0).reshape(4, -1).max(0)
        omlaag = np.maximum(np.r_[tekort, 0], np.r_[0, tekort])
        omlaag[(omlaag > KRAAG_DIEPST) | (v1[los][:, 0] < (ARMSGAT + 0.035 if KRAAG_VRIJ < ARMSGAT else KRAAG_VRIJ))] = 0  # rechts raakt de straal de resten in het armsgat
        kraag_x -= omlaag[:, None] * nh[los]
    kraag = []
    for j in range(len(los) - 1):
        a_, b_ = plek[los[j]], plek[los[j + 1]]
        kraag += [[b_, a_, k0 + j], [b_, k0 + j, k0 + j + 1]]
    X = np.concatenate([x2, v1[rand], zoom_x, kraag_x])
    print("  strook %d, zoom %d, kraag %d driehoeken" % (len(strook), len(zoom), len(kraag)), flush=True)
    # de onderrand moet nu precies tegengesteld aan die van het hoofd in de rand van het lichaam zitten
    sl = {(int(a_), int(b_)) for a_, b_ in e_}
    terug = {v_: k for k, v_ in plek.items()}
    o, _ = randen(np.concatenate([strook, np.array(kraag)]))
    raak = {(terug[int(b_)], terug[int(a_)]) for a_, b_ in o if int(a_) in terug and int(b_) in terug}
    print("  randen van het hoofd met een tegenrand in het lichaam: %d van %d" % (len(sl & raak), len(sl)), flush=True)
    np.savez(p.w("rand.npz"), X=X, houd=np.sort(np.concatenate([houd, buiten_streek])), strook=strook, zoom=np.array(zoom), zoom_bron=zq, kraag=np.array(kraag), schuif=schuif,
             n_onderrand=nh[rand], punt_onderrand=np.arange(M, M + len(rand)), kraag_rand=np.array(los), strook_lichaam=R)  # fmt: skip


# ================================================================ stap kleur


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def lab_(c):
    """CIE Lab uit lineaire kleur."""
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]) / np.array([[0.9505], [1.0], [1.089]])
    q = c @ m.T
    q = np.where(q > 0.008856, np.cbrt(q), 7.787 * q + 16 / 116)
    return np.stack([116 * q[..., 1] - 16, 500 * (q[..., 0] - q[..., 1]), 200 * (q[..., 1] - q[..., 2])], -1)


def glad(a):
    a = np.clip(a, 0, 1)
    return a * a * (3 - 2 * a)


def gemiddeld(bron, waarde, doel, sigma, k=400):
    """Gemiddelde van losse waarden rond elk doelpunt, met een klok van breedte sigma."""
    from scipy.spatial import cKDTree

    d, i = cKDTree(bron).query(doel, k)
    g = np.exp(-((d - d[:, :1]) ** 2 + 2 * d[:, :1] * (d - d[:, :1])) / (2 * sigma**2))
    return (g[..., None] * waarde[i]).sum(1) / g.sum(1)[:, None]


def grauw(c):
    """Haar en baard zijn grijs, huid niet."""
    return (c.max(-1) - c.min(-1)) / np.maximum(c.max(-1), 1e-3) < 0.42


def stap_kleur(p):
    from hoofd_mh import raster

    from lichaam_batterij import Straal, lscm

    z, V, Q, H = lees_lichaam(p), p.lees("vorm"), p.lees("rand"), p.lees("hoofd")
    x, t, tri = z["x"], z["t"], z["tri"]
    _, vt, f, ft = lees_hoofd()
    v1, nh = V["v1"], V["nh"]
    tex = {s_: np.load(p.w(f"tex_{s_}.npy")) for s_ in ("Color", "NormalGL", "ORM")}
    maat = tex["Color"].shape[0]
    rng = np.random.default_rng(1)

    # ---- huid van het lichaam, met de hals van het hoofd dat het lichaam had
    hu = V["huid"]
    hc = H["co"][H["tri"]].mean(1)
    hals = np.flatnonzero((hc[:, 2] < 1.62) & (np.hypot(hc[:, 0], hc[:, 1] + 0.02) < 0.085) & ~grauw(lin(bilineair(tex["Color"], H["uv"].mean(1)) / 255)))
    huid_x = np.concatenate([x, H["co"]])
    huid_t = np.concatenate([t[hu], H["tri"][hals] + len(x)])
    huid_uv = np.concatenate([z["uv"][hu], H["uv"][hals]])
    huid_c = lin(bilineair(tex["Color"], huid_uv.mean(1)) / 255)
    huid_p = huid_x[huid_t].mean(1)

    def echt(c):
        """1 voor huid, 0 voor de vegen stof en leer die in de atlas over de rand van de huid lopen."""
        return glad(((c.max(1) - c.min(1)) / np.maximum(c.max(1), 1e-3) - 0.57) / 0.07) * glad((c[:, 0] - 0.10) / 0.06)

    goed = echt(huid_c) > 0.5
    print("  huid van het lichaam zonder vegen: %.1f %%" % (100 * goed.mean()), flush=True)

    # ---- hoofd: eerst het hele hoofd op de toon van de referentie (gezicht tegenover borst en schouder)
    oud = np.load(p.w("mh_kleur.npy"))
    nm = oud.shape[0]
    vlak, w = raster(vt, ft, nm)
    op = vlak >= 0
    F, W = vlak[op], w[op]
    P = np.einsum("ij,ijk->ik", W, v1[f[F]]).astype(np.float32)
    N = eenheid(np.einsum("ij,ijk->ik", W, nh[f[F]])).astype(np.float32)
    mh = lin(oud[op] / 255.0).astype(np.float32)
    toon = mh * np.array(TOON, np.float32)
    toon = np.where(toon > 0.7, 0.7 + 0.3 * np.tanh((toon - 0.7) / 0.3), toon)
    # hoogte tot waar de hals meedoet: vooraan tot onder de kaak, achteraan tot aan het haar
    laag = P[:, 2] - 0.045 * glad((P[:, 1] + 0.05) / 0.08)
    # nek en kruin: de korrel van de kaart werd door de winst een spikkelpatroon; daar minder contrast
    demp = 0.7 * glad((P[:, 1] + 0.02) / 0.04) * np.maximum(1 - glad((P[:, 2] - 1.60) / 0.03), glad((P[:, 2] - 1.735) / 0.02))
    md = np.flatnonzero(demp > 0)
    pd = np.unique(f[F[md]])
    gem = np.zeros((len(v1), 3), np.float32)
    gem[pd] = gemiddeld(P[md[::4]], toon[md[::4]], v1[pd], 0.006)
    q = np.maximum(np.einsum("ij,ijk->ik", W[md], gem[f[F[md]]]), 1e-4)
    toon[md] = q * (np.maximum(toon[md], 1e-4) / q) ** (1 - demp[md])[:, None]
    streek = np.flatnonzero(laag < 1.60)
    kies = rng.choice(streek, 120000, replace=False)
    pt = np.flatnonzero(v1[:, 2] < 1.66)
    M_ = gemiddeld(P[kies], toon[kies], v1[pt], 0.006)
    B_ = gemiddeld(huid_p[goed], huid_c[goed], v1[pt], 0.006)
    ratio = np.ones((len(v1), 3), np.float32)
    ratio[pt] = np.clip(B_ / np.maximum(M_, 1e-4), 0.3, 4)
    from scipy.sparse import identity

    L = laplace(f, len(v1))
    for _ in range(6):
        ratio = ((identity(len(v1)) - 0.5 * L) @ ratio).astype(np.float32)
    g = 1 - glad((laag[streek] - 1.525) / 0.055)
    r = np.einsum("ij,ijk->ik", W[streek], ratio[f[F[streek]]])
    nieuw = toon.copy()
    nieuw[streek] = toon[streek] * r ** g[:, None]
    # onderaan is de kaart van het hoofd egaal: daar de echte huidtekening van het lichaam
    wd = 1 - glad((laag[streek] - 1.495) / 0.035)
    m = streek[wd > 0]
    S = Straal(huid_x.astype(float), huid_t)
    s_ = S.scene.run((P[m] + 0.02 * N[m]).astype(np.float32), -N[m], output=1)
    ok = (s_["primID"] >= 0) & (np.abs(s_["tfar"] - 0.02) < 0.012)
    b = np.stack([1 - s_["u"] - s_["v"], s_["u"], s_["v"]], 1)
    kleur = lin(bilineair(tex["Color"], np.einsum("ij,ijk->ik", b, huid_uv[s_["primID"]])) / 255)
    # de gemiddelde kleur in de buurt telt mee, zodat de rand van een veeg zacht wegloopt
    schoon = np.tile(np.array([0.5, 0.2, 0.1], np.float32), (len(v1), 1))
    pm = np.unique(f[F[m]])
    schoon[pm] = gemiddeld(P[m][ok][::3], kleur[ok][::3], v1[pm], 0.003, 100)
    a = (wd[wd > 0] * ok * echt(kleur) * echt(np.einsum("ij,ijk->ik", W[m], schoon[f[F[m]]])))[:, None]
    m_eigen, kleur_eigen = m, kleur
    nieuw[m] = a * kleur + (1 - a) * nieuw[m]
    uit = oud.copy()
    uit[op] = (srgb(nieuw) * 255 + 0.5).astype(np.uint8)
    # buiten de eilanden: de dichtste kleur, zodat er bij verkleinen niets doorloopt
    from scipy.ndimage import distance_transform_edt

    i = distance_transform_edt(~op, return_distances=False, return_indices=True)
    uit = uit[i[0], i[1]]
    np.save(p.w("mh_kleur_nieuw.npy"), uit)
    # onderaan staat in de normaalkaart de afgesneden rand van de oude buste: die groef loopt weg naar vlak
    from PIL import Image

    nk = np.asarray(Image.open(os.path.join(KAARTEN, "normal.png")).convert("RGB"))[::-1].astype(np.float32)
    assert nk.shape[0] == nm, nk.shape
    vlakker = np.zeros((nm, nm), np.float32)
    vlakker[op] = 1 - glad((laag - 1.505) / 0.035)
    vlakker[op] = np.maximum(vlakker[op], np.where(P[:, 2] > 1.7, demp, 0))
    vlakker = vlakker[i[0], i[1]][:, :, None]
    nk = nk * (1 - vlakker) + np.array([128, 128, 255], np.float32) * vlakker
    np.save(p.w("mh_normaal.npy"), (nk + 0.5).astype(np.uint8))

    # ---- strook: eigen eilandje op een vrije plek in de atlas, kleur van de oude huid op die plek
    X = Q["X"]
    u_, tl = np.unique(Q["strook"], return_inverse=True)
    tl = tl.reshape(-1, 3)
    vlakuit, om, rek = lscm(X[u_], tl)
    c, s1 = np.linalg.eigh(np.cov(vlakuit.T))
    vlakuit = vlakuit @ s1[:, ::-1]
    if np.linalg.det(s1[:, ::-1]) < 0:
        vlakuit[:, 1] *= -1
    vlakuit = (vlakuit - vlakuit.min(0)) * 2000.0 + 5
    b_, h_ = np.ceil(vlakuit.max(0)).astype(int) + 6
    bezet = np.zeros((maat, maat), bool)
    for uv in (z["uv"], H["uv"], p.lees("robotarm")["uv"]):
        for q in (uv.reshape(-1, 2), uv.mean(1), uv[:, [0, 1]].mean(1), uv[:, [1, 2]].mean(1), uv[:, [2, 0]].mean(1)):
            q = np.floor(q * maat).astype(int) % maat
            bezet[q[:, 1], q[:, 0]] = True
    from scipy.ndimage import binary_dilation

    bezet = binary_dilation(bezet, np.ones((3, 3)), 3)
    som = np.pad(bezet, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    vol = som[h_:, b_:] - som[:-h_, b_:] - som[h_:, :-b_] + som[:-h_, :-b_]
    vrij = np.argwhere(vol == 0)
    assert len(vrij), "geen vrije plek van %d x %d" % (b_, h_)
    ry, rx = vrij[0]
    uv = (vlakuit + [rx, ry]) / maat
    vlak2, w2 = _raster_deel(uv[tl], (rx, ry, b_, h_), maat)
    i = distance_transform_edt(vlak2 < 0, return_distances=False, return_indices=True)
    vlak2, w2 = vlak2[i[0], i[1]], w2[i[0], i[1]]
    PP = np.einsum("hwk,hwkc->hwc", w2, X[u_][tl][vlak2]).reshape(-1, 3)
    q, vl, _ = bol(huid_x, huid_t)(PP)
    b = bary(q, *(huid_x[huid_t[vl, k]] for k in range(3)))
    plek = np.einsum("ij,ijk->ik", b, huid_uv[vl])
    for naam in ("Color", "ORM"):
        tex[naam][ry: ry + h_, rx: rx + b_] = bilineair(tex[naam], plek).reshape(h_, b_, 3) + 0.5
    tex["NormalGL"][ry: ry + h_, rx: rx + b_] = (128, 128, 255)
    print("  strook %d x %d texels op (%d, %d), rek %s" % (b_, h_, rx, ry, np.round(rek, 2)), flush=True)

    # ---- hemdrand: een smalle strook stof langs de hals droeg nog de kleur van huid
    from scipy.spatial import cKDTree

    kl = V["stof"]
    lijnboom = cKDTree(x[V["lijn"]].mean(1))
    c = x[t[kl]].mean(1)
    ver = lijnboom.query(c)[0]
    atlas = z["mat"][kl] == 0  # de huidkap onder de schouder heeft haar eigen kaart
    fout = kl[atlas & (((z["lab"][kl] == HUID) & (ver < 0.016)) | ((z["lab"][kl] == 1) & (ver < 0.013)))]
    hemd = kl[(z["lab"][kl] == 1) & (ver > 0.012) & (ver < 0.045)]
    kf = lin(bilineair(tex["Color"], z["uv"][fout].mean(1)) / 255)
    kh = lin(bilineair(tex["Color"], z["uv"][hemd].mean(1)) / 255)
    pf, ph = x[t[fout]].mean(1), x[t[hemd]].mean(1)
    pu, tf = np.unique(t[fout], return_inverse=True)
    tf = tf.reshape(-1, 3)
    keus = rng.choice(len(hemd), min(len(hemd), 20000), replace=False)
    doel = gemiddeld(ph[keus], kh[keus], x[pu], 0.012)
    eigen = gemiddeld(pf, kf, x[pu], 0.003, 60)
    WL = np.array([0.2126, 0.7152, 0.0722])
    rr = np.concatenate([doel, (eigen @ WL)[:, None]], 1)  # gewenste kleur en de eigen helderheid: alleen het licht en donker blijft
    zacht = np.where(z["lab"][fout] == HUID, 1.0, 1 - glad((ver[np.searchsorted(kl, fout)] - 0.0095) / 0.0035))
    assert (np.diff(kl) > 0).all()
    for k, (h3, r3) in enumerate(zip(z["uv"][fout] * maat - 0.5, rr[tf])):
        lo, hi = np.floor(h3.min(0)).astype(int) - 1, np.ceil(h3.max(0)).astype(int) + 1
        xx, yy = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        v0, v1_ = h3[1] - h3[0], h3[2] - h3[0]
        det = v0[0] * v1_[1] - v0[1] * v1_[0]
        if abs(det) < 1e-9:
            continue
        a_ = ((xx - h3[0, 0]) * v1_[1] - (yy - h3[0, 1]) * v1_[0]) / det
        b2 = (v0[0] * (yy - h3[0, 1]) - v0[1] * (xx - h3[0, 0])) / det
        marge = 0.75 / max(np.sqrt(abs(det)), 0.5)
        m = (a_ >= -marge) & (b2 >= -marge) & (a_ + b2 <= 1 + marge)
        _VERF.setdefault("plek", []).append(np.stack([yy[m] % maat, xx[m] % maat], 1))
        _VERF.setdefault("kleur", []).append(np.tile(np.append(r3.mean(0), zacht[k]), (m.sum(), 1)))
    pl, kk = np.concatenate(_VERF["plek"]), np.concatenate(_VERF["kleur"])
    uniek, inv, tel = np.unique(pl[:, 0] * maat + pl[:, 1], return_inverse=True, return_counts=True)
    kk = np.stack([np.bincount(inv, kk[:, k]) for k in range(5)], 1) / tel[:, None]
    ry2, rx2 = uniek // maat, uniek % maat
    was = lin(tex["Color"][ry2, rx2] / 255.0)
    kk[:, :3] *= np.clip((was @ WL) / np.maximum(kk[:, 3], 1e-4), 0.55, 1.4)[:, None]
    tex["Color"][ry2, rx2] = (srgb(kk[:, 4:] * kk[:, :3] + (1 - kk[:, 4:]) * was) * 255 + 0.5).astype(np.uint8)
    print("  hemdrand: %d driehoeken, %d texels bijgekleurd" % (len(fout), len(uniek)), flush=True)
    for naam, a in tex.items():
        np.save(p.w(f"nieuw_{naam}.npy"), a)
    np.savez(p.w("kleur.npz"), strook_uv=uv[tl], hemd=fout, strook_midden=uv[tl].mean((0, 1)))

    # ---- kleurverschil langs de naad, 2 tot 8 mm aan weerszijden, per stukje van de onderrand vooraan
    voor = np.unique(Q["strook"][Q["strook"] >= len(x)]) - len(x)
    rp = v1[V["rand"][voor]]
    lap = np.flatnonzero(np.isin(np.arange(len(t)), V["lap"]))
    lp = x[t[lap]].mean(1)
    lk = lin(bilineair(tex["Color"], z["uv"][lap].mean(1)) / 255)
    dichtbij = np.flatnonzero(P[:, 2] < 1.50)
    boom = cKDTree(rp)
    uitkomst = {}
    # ter vergelijking: hetzelfde verschil in de ongerepte huid van het lichaam op die plek
    eigen = np.zeros_like(nieuw)
    eigen[m_eigen] = kleur_eigen
    for naam, kaart in (("voor", mh), ("na", nieuw), ("huid_van_het_lichaam_zelf", eigen)):
        d1, i1 = boom.query(lp, distance_upper_bound=0.012)
        d2, i2 = boom.query(P[dichtbij], distance_upper_bound=0.012)
        dE, dL = [], []
        for k in range(len(rp)):
            m1, m2 = (i1 == k) & (d1 > 0.002), (i2 == k) & (d2 > 0.002)
            if m1.sum() > 5 and m2.sum() > 5:
                q1, q2 = lab_(lk[m1].mean(0)), lab_(kaart[dichtbij][m2].mean(0))
                dE.append(np.linalg.norm(q1 - q2))
                dL.append(q2[0] - q1[0])
        uitkomst[naam] = {"stukjes": len(dE), "dE_gemiddeld": round(float(np.mean(dE)), 1), "dE_grootste": round(float(np.max(dE)), 1), "dL_gemiddeld": round(float(np.mean(dL)), 1)}
    print("  kleurverschil", uitkomst, flush=True)
    p.cijfers(kleur_naad=uitkomst, toon_hoofd_lineair=TOON)


_VERF = {}


def _raster_deel(h, vak, maat):
    """Vlak en gewichten per texel binnen een vak (x, y, breed, hoog)."""
    rx, ry, b, hg = vak
    vlak, w = np.full((hg, b), -1, np.int32), np.zeros((hg, b, 3), np.float32)
    xx, yy = np.meshgrid(np.arange(b) + rx + 0.5, np.arange(hg) + ry + 0.5)
    for i, d in enumerate(h * maat):
        v0, v1 = d[1] - d[0], d[2] - d[0]
        det = v0[0] * v1[1] - v0[1] * v1[0]
        if abs(det) < 1e-9:
            continue
        a = ((xx - d[0, 0]) * v1[1] - (yy - d[0, 1]) * v1[0]) / det
        c = (v0[0] * (yy - d[0, 1]) - v0[1] * (xx - d[0, 0])) / det
        m = (a >= -1e-6) & (c >= -1e-6) & (a + c <= 1 + 1e-6)
        vlak[m] = i
        w[m] = np.stack([1 - a - c, a, c], -1)[m]
    return vlak, w


# ================================================================ stap haar


def stap_haar(p):
    """Haar en baard van het hoofd dat het lichaam had (het fijne Tripo-hoofd is kaal), passend gemaakt op de schedel."""
    from scipy.interpolate import RBFInterpolator

    H, V = p.lees("hoofd"), p.lees("vorm")
    nr, e = las(H["co"])
    x, t = H["co"][e].astype(float) + HAAR, nr[H["tri"]]
    zoek, nf = bol(V["v1"], V["f"]), eenheid(vlaknormaal(V["v1"], V["f"]))

    def hoogte(q):
        w, f, d = zoek(q)
        return d * np.sign(((q - w) * nf[f]).sum(1)), w, nf[f]

    c = lin(bilineair(np.load(p.w("tex_Color.npy"), mmap_mode="r"), H["uv"].mean(1)) / 255)
    sat = (c.max(1) - c.min(1)) / np.maximum(c.max(1), 1e-3)
    # de kale kruin van het oude hoofd komt op de schedel te liggen; gezicht en hals blijven staan
    n = puntnormaal(x, t)
    ps = np.bincount(t.ravel(), np.repeat(sat, 3), len(x)) / np.maximum(np.bincount(t.ravel(), minlength=len(x)), 1)
    kruin = np.flatnonzero((np.linalg.norm(x - [0, 0.055, 1.775], axis=1) < 0.045) & (ps > 0.45) & (n[:, 2] > 0.2))
    gezicht = np.flatnonzero((x[:, 1] < -0.02) & (x[:, 2] > 1.57) & (ps > 0.6))
    rng = np.random.default_rng(2)
    kruin, gezicht = (rng.choice(k, min(len(k), 400), replace=False) for k in (kruin, gezicht))
    h, w, nw = hoogte(x[kruin])
    print("  kale kruin lag %.1f mm (mediaan) boven de schedel" % (np.median(h) * 1e3), flush=True)
    A = np.concatenate([x[kruin], x[gezicht]])
    B = np.concatenate([w + 0.002 * nw - x[kruin], np.zeros((len(gezicht), 3))])
    x = x + RBFInterpolator(A, B, kernel="thin_plate_spline", smoothing=1e-3)(x)
    # de snor lag 6 tot 12 mm voor de lip van dit gezicht: de laag boven de huid wordt dunner
    h, _, nw = hoogte(x)
    w = 0.45 * glad((-0.045 - x[:, 1]) / 0.01) * glad((x[:, 2] - 1.572) / 0.015) * (1 - glad((x[:, 2] - 1.645) / 0.01))
    a = np.flatnonzero(w > 0)
    stap = (w * np.maximum(h, 0))[a, None] * nw[a]
    k = rng.choice(len(a), min(len(a), 12000), replace=False)
    x[a] -= gemiddeld(x[a[k]], stap[k], x[a], 0.005, 200)  # vloeiend, anders rafelen de plukken
    h = hoogte(x)[0]
    m = x[t].mean(1)
    ht = h[t].mean(1)
    # snor en baard vooraan: op vorm, want hun kleur verschilt te weinig van de huid
    ax = np.abs(m[:, 0])
    bov = m[:, 2] < np.interp(ax, [0, 0.012, 0.020, 0.033, 0.053], [1.633, 1.633, 1.630, 1.621, 1.594])
    kin = np.interp(ax, [0, 0.012, 0.022, 0.030], [1.597, 1.591, 1.583, 1.580])
    mond = (ax < 0.031) & (m[:, 2] < 1.607) & (m[:, 2] > kin)
    snor = (m[:, 1] < -0.060 - 0.25 * np.maximum(1.60 - m[:, 2], 0)) & (ax < 0.053) & (m[:, 2] > np.where(ax < 0.030, 1.560, 1.575)) & bov & ~mond & (ht > 0.0005)
    baard = (m[:, 1] < -0.045) & (m[:, 2] < 1.652) & (m[:, 2] > 1.52)
    kaak = m[:, 2] > 1.555 + (m[:, 1] + 0.10) * 0.45  # boven de lijn van kin naar oor; eronder is het hals
    masker = np.where(baard, (sat < 0.68) & (ht > 0.0012) & (kaak | (sat < 0.55)), (sat < 0.56) & (ht > 0.0008))
    masker &= ~((np.linalg.norm(m - [0, 0.05, 1.77], axis=1) < 0.05) & (ht < 0.004))
    masker &= ~((np.abs(m[:, 0]) < 0.05) & (m[:, 1] < -0.06) & (m[:, 2] > 1.64) & (m[:, 2] < 1.735))  # voorhoofd en neus
    masker |= snor
    i, j, _, _ = buren_met_rand(t[masker])
    deel = stukken(i, j, masker.sum())
    maat = np.bincount(deel)
    k = np.flatnonzero(masker)[maat[deel] > 400]
    # losse stukken die nergens tot 3 mm bij de huid komen, zijn resten en gaan weg
    i, j, _, _ = buren_met_rand(t[k])
    deel = stukken(i, j, len(k))
    laagst = np.full(deel.max() + 1, 9.0)
    np.minimum.at(laagst, deel, h[t[k]].min(1))
    print("  losse stukken: %d, zwevend en weggehaald: %d (%d driehoeken)" % (len(laagst), (laagst > 0.003).sum(), (laagst[deel] > 0.003).sum()), flush=True)
    k, laagst = k[laagst[deel] <= 0.003], laagst[laagst <= 0.003]
    pt = np.unique(t[k])
    d = h[pt]
    print("  haar: %d driehoeken; punten in de huid %.1f %% (diepste %.1f mm)" % (len(k), 100 * (d < 0).mean(), d.min() * 1e3), flush=True)
    raw = x[nr]
    u, tt = np.unique(H["tri"][k], return_inverse=True)
    np.savez(p.w("haar.npz"), co=raw[u].astype(np.float32), tri=tt.reshape(-1, 3), uv=H["uv"][k], h=h[nr][u])
    p.cijfers(haar={"losse_stukken": len(laagst), "grootste_afstand_van_een_stuk_tot_de_huid_mm": round(float(laagst.max() * 1e3), 1), "bron": "LV01_T_hoofd (eigen hoofd van het lichaam)", "driehoeken": len(k), "punten_in_huid_pct": round(100 * float((d < 0).mean()), 1), "diepste_mm": round(float(d.min() * 1e3), 1)})


# ================================================================ stap gewichten


def _vol(bot, g, m):
    W = np.zeros((len(bot), m), np.float32)
    for k in range(bot.shape[1]):
        W[np.arange(len(bot)), bot[:, k]] += g[:, k]
    return W


def stap_gewichten(p):
    """Voorlopige gewichten voor hoofd en hals: overgenomen van het lichaam en de hals die eronder zaten; boven de kaak head."""
    import lichaam_rig as R
    from scipy.sparse import identity

    z, V, H = lees_lichaam(p), p.lees("vorm"), p.lees("hoofd")
    K, g = np.load(p.kaart_in), np.load(RIG_GEWICHT)
    namen = K["botnamen"].tolist()
    assert namen == g["botnamen"].tolist()
    x, t = z["x"], z["t"]
    s_ = np.concatenate([V["stof"], V["huid"]])
    nr, e = las(H["co"])
    hx, ht = H["co"][e].astype(float), nr[H["tri"]]
    c = hx[ht].mean(1)
    ht = ht[(c[:, 2] < 1.60) & (np.hypot(c[:, 0], c[:, 1] + 0.015) < 0.068)]
    X, T = np.concatenate([x, hx]), np.concatenate([t[s_], ht + len(x)])
    W0 = np.concatenate([_vol(K["gewicht_bot"][z["eerste"]], K["gewicht"][z["eerste"]], len(namen)), _vol(g["LV01_T_hoofd_bot"][e], g["LV01_T_hoofd_gewicht"][e], len(namen))])
    v1, f = V["v1"], V["f"]
    q, vl, _ = bol(X, T)(v1)
    b = bary(q, *(X[T[vl, k]] for k in range(3)))
    W = np.einsum("ij,ijk->ik", b, W0[T[vl]])
    # Manny gebruikt de nekbotten amper (rug gaat er in 4 cm over in hoofd). Hier krijgt de hals een echte overgang:
    # onder de kaaklijn head, dan neck_02, neck_01 en daaronder het lichaam zelf.
    onder = 1.578 + (v1[:, 1] + 0.10) * 0.45 - v1[:, 2]
    t1, t2, t3 = glad(onder / 0.035), glad((onder - 0.030) / 0.040), glad((onder - 0.060) / 0.050)
    k = {n_: namen.index(n_) for n_ in ("head", "neck_01", "neck_02")}
    Wl = W.copy()  # de rest van head in de huid onderaan gaat naar neck_01
    Wl[:, k["neck_01"]] += Wl[:, k["head"]] + Wl[:, k["neck_02"]]
    Wl[:, [k["head"], k["neck_02"]]] = 0
    N_ = (t1 * t2 * t3)[:, None] * Wl
    N_[:, k["head"]] += 1 - t1
    N_[:, k["neck_02"]] += t1 * (1 - t2)
    N_[:, k["neck_01"]] += t1 * t2 * (1 - t3)
    M = identity(len(v1)) - 0.5 * laplace(f, len(v1))
    for _ in range(14):
        N_ = M @ N_
    # vlak bij de kleren, eronder en op de naad: precies zoals de stof en de huid daar, zodat ze samen bewegen
    from scipy.spatial import cKDTree

    d = cKDTree(x[V["lijn"]].mean(1)).query(v1)[0]
    boven_stof = np.isin(T[vl], np.unique(t[V["stof"]])).all(1)
    dr = cKDTree(v1[V["rand"]]).query(v1)[0]
    c = np.maximum(glad(1 - (d - 0.004) / 0.022), glad(1 - (dr - 0.004) / 0.022))
    c = np.where(boven_stof, 1, c)
    c[v1[:, 2] > 1.60] = 0
    for _ in range(4):
        c = np.maximum(M @ c, np.where(boven_stof | (dr < 0.002), c, 0))
    # naast de kleren telt het gewicht van de stof zelf: de oude halshuid hing daar tot de helft aan head en scheurde bij draaien
    ts = t[V["stof"]]
    q, vl, _ = bol(x, ts)(v1)
    b = bary(q, *(x[ts[vl, k]] for k in range(3)))
    Ws = np.einsum("ij,ijk->ik", b, _vol(K["gewicht_bot"][z["eerste"]], K["gewicht"][z["eerste"]], len(namen))[ts[vl]])
    s_ = np.where(boven_stof, 1, glad(1 - (dr - 0.004) / 0.022))[:, None]
    W = c[:, None] * (s_ * W + (1 - s_) * Ws) + (1 - c[:, None]) * N_
    # sprongen tussen buren in de zichtbare huid gladstrijken; onder de stof en op de naad blijft alles staan
    los = (~boven_stof & (dr > 0.004) & (v1[:, 2] < 1.62)) * 1.0
    for _ in range(6):
        W = W - 0.5 * los[:, None] * (laplace(f, len(v1)) @ W)
    i, w = R.rond_af(W / W.sum(1, keepdims=True))
    np.savez(p.w("gewicht.npz"), bot=i, gewicht=w)
    for a_, b_ in ((1.44, 1.48), (1.48, 1.52), (1.52, 1.55), (1.55, 1.58), (1.58, 1.61), (1.61, 1.65)):
        for kant, m in (("voor", v1[:, 1] < -0.03), ("achter", v1[:, 1] > 0.0)):
            m = m & (v1[:, 2] > a_) & (v1[:, 2] < b_) & (np.abs(v1[:, 0]) < 0.06)
            if m.any():
                q = W[m].mean(0)
                print("    z %.2f-%.2f %s" % (a_, b_, kant), {namen[k]: round(float(q[k]), 2) for k in q.argsort()[::-1][:5] if q[k] > 0.02})
    top = W.mean(0).argsort()[::-1][:8]
    print("  botten in het hoofd", {namen[k]: round(float(W[:, k].mean()), 3) for k in top}, flush=True)


# ================================================================ stap blend


def nieuw_lichaam(p):
    """De schil zonder eigen hoofd, met de nieuwe rand. Bestaande punten houden hun nummer in `punt_in`."""
    z, Q, K, G, KL = lees_lichaam(p), p.lees("rand"), np.load(p.kaart_in), p.lees("gewicht"), p.lees("kleur")
    tri, houd, nr = z["tri"], Q["houd"], z["nr"]
    gebruikt = np.unique(tri[houd])
    m = len(gebruikt)
    plek = np.full(len(z["co"]), -1)
    plek[gebruikt] = np.arange(m)
    N0 = len(z["x"])  # nummers >= N0 in de lijsten van stap rand zijn nieuwe punten
    van_las = np.full(N0, -1)
    van_las[nr[gebruikt]] = np.arange(m)
    nieuw_x = Q["X"][N0:]
    naar = lambda q: np.where(q >= N0, q - N0 + m, van_las[np.minimum(q, N0 - 1)])
    los = [naar(Q[k]) for k in ("strook", "zoom", "kraag")]
    assert min(a.min() for a in los) >= 0
    # een bestaand punt houdt zijn plaats op het bit, behalve waar de lap huid schoof
    co = np.concatenate([z["co"][gebruikt], nieuw_x.astype(np.float32)])
    sch = Q["schuif"][nr[gebruikt]]
    ver = np.linalg.norm(sch, axis=1) > 1e-6
    co[: m][ver] = (z["co"][gebruikt][ver] + sch[ver]).astype(np.float32)
    # uv en normaal per bestaand punt (elk punt van deze mesh heeft er maar een)
    pu, pn = np.zeros((m, 2), np.float32), np.zeros((m, 3), np.float32)
    pu[plek[tri[houd]].ravel()] = z["uv"][houd].reshape(-1, 2)
    np.add.at(pn, plek[tri[houd]].ravel(), z["cn"][houd].reshape(-1, 3))
    pn = eenheid(pn)
    zb = van_las[Q["zoom_bron"]]
    rand = p.lees("vorm")["rand"]
    kr = np.array([int(np.flatnonzero(rand == k)[0]) for k in Q["kraag_rand"]])
    nn = np.concatenate([pn, Q["n_onderrand"], pn[zb], Q["n_onderrand"][kr]]).astype(np.float32)
    uu = np.concatenate([pu, np.tile(KL["strook_midden"], (len(Q["n_onderrand"]), 1)), pu[zb], np.tile(KL["strook_midden"], (len(kr), 1))]).astype(np.float32)
    t = np.concatenate([plek[tri[houd]]] + los).astype(np.int32)
    uv = np.concatenate([z["uv"][houd], KL["strook_uv"], uu[los[1]], uu[los[2]]]).astype(np.float32)
    cn = np.concatenate([z["cn"][houd], nn[np.concatenate(los)]])
    lab = z["lab"].copy()
    lab[KL["hemd"]] = 1
    nl = np.concatenate([np.full(len(los[0]), HUID), np.full(len(los[1]), 1), np.full(len(los[2]), HUID)])
    bot = np.concatenate([K["gewicht_bot"][gebruikt], G["bot"][rand], K["gewicht_bot"][gebruikt][zb], G["bot"][Q["kraag_rand"]]])
    gew = np.concatenate([K["gewicht"][gebruikt], G["gewicht"][rand], K["gewicht"][gebruikt][zb], G["gewicht"][Q["kraag_rand"]]])
    leeg = lambda k: np.full(k, -1)
    return dict(co=co, tri=t, uv=uv, cn=cn, mat=np.concatenate([z["mat"][houd], np.zeros(len(nl), np.int32)]), lab=np.concatenate([lab[houd], nl]).astype(np.int8), bot=bot, gewicht=gew,
                punt_oud=np.concatenate([K["punt_oud"][gebruikt], leeg(len(nieuw_x))]).astype(np.int32),
                driehoek_oud=np.concatenate([K["driehoek_oud"][houd], leeg(len(nl))]).astype(np.int32),
                punt_in=np.concatenate([gebruikt, leeg(len(nieuw_x))]).astype(np.int32), driehoek_in=np.concatenate([houd, leeg(len(nl))]).astype(np.int32),
                onderrand=np.arange(m, m + len(rand)), botnamen=K["botnamen"])  # fmt: skip


def _maak(naam, co, t, uv=None, cn=None):
    import bpy

    me = bpy.data.meshes.new(naam)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
    me.loops.add(3 * len(t))
    me.loops.foreach_set("vertex_index", np.asarray(t, np.int32).ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(t), 3, dtype=np.int32))
    me.update(calc_edges=True)
    if uv is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(t), bool))
    if cn is not None:
        me.normals_split_custom_set(np.asarray(cn, np.float32).reshape(-1, 3))
    return me


def _beeld_nieuw(naam, a, ruimte="sRGB"):
    import bpy

    im = bpy.data.images.new(naam, a.shape[1], a.shape[0], alpha=False)
    im.colorspace_settings.name = ruimte
    px = np.ones((*a.shape[:2], 4), np.float32)
    px[:, :, :3] = a / 255.0
    im.pixels.foreach_set(px.ravel())
    im.update()
    im.file_format = "PNG"
    im.pack()
    return im


def _materiaal(naam, kleur, ruw):
    import bpy

    m = bpy.data.materials.new(naam)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if hasattr(kleur, "colorspace_settings"):
        k = m.node_tree.nodes.new("ShaderNodeTexImage")
        k.image = kleur
        m.node_tree.links.new(k.outputs[0], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*kleur, 1)
    b.inputs["Roughness"].default_value = ruw
    return m, b


def oogbeeld(uv, hoek, maat=1024):
    """Oogwit, iris en pupil op de UV's van de oogbol; `hoek` = hoek met de kijkrichting per UV-punt."""
    mid = uv[hoek.argmin()]
    r = np.linalg.norm(uv - mid, axis=1)
    k = hoek < 0.9
    pas = np.polyfit(r[k], hoek[k], 3)
    y, x = np.mgrid[0:maat, 0:maat]
    dx, dy = (x + 0.5) / maat - mid[0], (y + 0.5) / maat - mid[1]
    q = np.hypot(dx, dy)
    h = np.polyval(pas, np.minimum(q, r[k].max()))
    fi = np.arctan2(dy, dx)
    iris, pupil = IRIS, PUPIL
    rng = np.random.default_rng(3)
    vezel = sum(np.sin(fi * n + rng.uniform(0, 6)) / 6 for n in rng.integers(20, 130, 14))
    a = np.clip(h / iris, 0, 1)
    binnen = np.array([0.20, 0.13, 0.075]) * (1 - a[..., None]) + np.array([0.115, 0.105, 0.085]) * a[..., None]
    binnen = binnen * (1 + 0.35 * vezel[..., None]) * (1 - 0.75 * glad((a - 0.82) / 0.18))[..., None]
    wit = np.array([0.62, 0.54, 0.48]) * (1 - 0.35 * glad((h - iris * 1.6) / 0.9))[..., None] * np.array([1, 0.96, 0.93])
    u = glad((h - iris * 0.96) / (iris * 0.08))[..., None]
    kl = binnen * (1 - u) + wit * u
    u = glad((h - pupil * 0.9) / (pupil * 0.2))[..., None]
    kl = 0.004 * (1 - u) + kl * u
    return (srgb(kl) * 255 + 0.5).astype(np.uint8)


def stap_blend(p):
    import bpy
    from lichaam_batterij import _groepen
    from lichaam_rig import STAPJES

    d, V, G = nieuw_lichaam(p), p.lees("vorm"), p.lees("gewicht")
    if HERSTEL:
        HERSTEL(p, d)
    namen = d["botnamen"].tolist()
    bpy.ops.wm.open_mainfile(filepath=p.lichaam)
    arm, ob = bpy.data.objects["Armature"], bpy.data.objects["LV01_T_lichaam"]
    oud = ob.data
    me = _maak("LV01_T_lichaam_hoofd_v1", d["co"], d["tri"], d["uv"], d["cn"])
    me.attributes.new("lv01_deel", "INT", "FACE").data.foreach_set("value", d["lab"].astype(np.int32))
    for m in oud.materials:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", d["mat"].astype(np.int32))
    assert not me.validate(), "mesh is niet geldig"
    ob.data = me
    bpy.data.meshes.remove(oud)
    ob.vertex_groups.clear()
    _groepen(ob, d["bot"], d["gewicht"], namen, STAPJES)
    for im in list(bpy.data.images):
        soort = im.name.split("_")[0]
        if is_atlas(im):
            nieuw = np.load(p.w(f"nieuw_{soort}.npy"))
            px = np.ones((*nieuw.shape[:2], 4), np.float32)
            px[:, :, :3] = nieuw / 255.0
            im.pixels.foreach_set(px.ravel())
            im.update()
            im.file_format = "PNG"
            im.pack()
    lm = ob.data.materials[0]
    eigen = bpy.data.objects["LV01_T_hoofd"]
    em = eigen.data
    bpy.data.objects.remove(eigen)
    bpy.data.meshes.remove(em)

    col = bpy.data.collections.new("LV01_hoofd")
    bpy.context.scene.collection.children.link(col)

    def zet(naam, me, mat, bot=None):
        o = bpy.data.objects.new(naam, me)
        me.name = naam
        me.materials.append(mat)
        col.objects.link(o)
        o.parent = arm
        if bot:
            o.vertex_groups.new(name=bot).add(list(range(len(me.vertices))), 1.0, "REPLACE")
        else:
            _groepen(o, G["bot"], G["gewicht"], namen, STAPJES)
        o.modifiers.new("Armature", "ARMATURE").object = arm
        return o

    # huid
    _, vt, f, ft = lees_hoofd()
    mat, b = _materiaal("MH_huid", _beeld_nieuw("MH_kleur_lichaam", np.load(p.w("mh_kleur_nieuw.npy"))), ruwheid(p))
    n = _beeld_nieuw("MH_normaal", np.load(p.w("mh_normaal.npy")), "Non-Color")
    k, nm = mat.node_tree.nodes.new("ShaderNodeTexImage"), mat.node_tree.nodes.new("ShaderNodeNormalMap")
    k.image, nm.uv_map = n, "UVMap"
    mat.node_tree.links.new(k.outputs[0], nm.inputs["Color"])
    mat.node_tree.links.new(nm.outputs[0], b.inputs["Normal"])
    zet("MH_huid", _maak("MH_huid", V["v1"], f, vt[ft], V["nh"][f]), mat)
    # ogen
    from hoofd_ogen import bol as oogbol

    ov = lees_punten_obj(os.path.join(HOOFD, "mh_v3_ogen", "ogen_v3.obj"))
    for k, naam in enumerate(("MH_oogbol_l", "MH_oogbol_r")):
        O = p.lees(naam)
        q = ov[770 * k: 770 * (k + 1)] * 100
        assert np.linalg.norm(q / 100 - O["co"], axis=1).max() < 0.01
        mid, _, as_ = oogbol(q)
        hoek = np.arccos(np.clip(eenheid(q - mid) @ as_, -1, 1))[O["tri"]]
        m, _ = _materiaal(naam, _beeld_nieuw(naam + "_kleur", oogbeeld(O["uv"].reshape(-1, 2), hoek.ravel())), 0.12)
        zet(naam, _maak(naam, q / 100 + PLAATS, O["tri"], O["uv"]), m, "head")
    # tanden
    st, xs = np.load(os.path.join(HOOFD, "mh_v2_terug", "stand.npz")), lees_punten_obj(os.path.join(HOOFD, "mh_v2_terug", "x_star.obj"))
    T = p.lees("MH_tanden")
    q = (xs[24049: 24049 + len(T["co"])] * 100 - st["t"]) @ st["R"] / 100
    print("  tanden: verschil met die in hoofd_mh_v2.blend %.3f mm" % (np.abs(q - T["co"]).max() * 1e3), flush=True)
    m, _ = _materiaal("MH_tanden", (0.42, 0.33, 0.22), 0.35)
    zet("MH_tanden", _maak("MH_tanden", q + PLAATS, T["tri"], T["uv"]), m, "head")
    # haar en baard, voorlopig
    h = p.lees("haar")
    zet("LV01_T_haar_voorlopig", _maak("LV01_T_haar_voorlopig", h["co"], h["tri"], h["uv"]), lm, "head")

    arm.animation_data.action = bpy.data.actions["ST_ontspannen"]
    bpy.context.scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=p.blend, compress=True)
    np.savez_compressed(p.kaart, punt_oud=d["punt_oud"], driehoek_oud=d["driehoek_oud"], label=d["lab"], gewicht_bot=d["bot"], gewicht=d["gewicht"], botnamen=d["botnamen"],
                        punt_in=d["punt_in"], driehoek_in=d["driehoek_in"], onderrand=d["onderrand"], hoofd_bot=G["bot"], hoofd_gewicht=G["gewicht"], materiaal=d["mat"])  # fmt: skip
    json.dump({"draaiing_graden": [0, 0, 0], "schaal": 1.0, "verplaatsing_m": PLAATS.tolist(), "uitleg": "punt_op_lichaam = punt_in_OBJ + verplaatsing (meter, Z omhoog); daarna de verschoven halspunten, zie doel_hals.txt",
               "naar_personage_metahuman_cm": {"R": st["R"].tolist(), "t": st["t"].tolist(), "uitleg": "punt_personage_cm = 100 * punt_in_OBJ @ R.T + t"},
               "randpunten_hoofd": V["rand"].tolist(), "randpunten_lichaam": d["onderrand"].tolist(), "randpunten_plaats_m": np.round(V["v1"][V["rand"]], 6).tolist()}, open(os.path.join(p.uit, "plaatsing.json"), "w"), indent=1)
    # de volledige lijst voor MetaHuman
    doel = np.loadtxt(os.path.join(HOOFD, "mh_v3_ogen", "doel_ogen.txt"))
    obj = (V["v1"] - PLAATS) * 100
    ver = np.linalg.norm(V["v1"] - V["v0"] - PLAATS, axis=1)
    m = np.flatnonzero(ver > (1e-9 if VASTE_HALS else 1e-5))  # een gegeven lijst komt er letterlijk weer uit, ook de kleinste stapjes
    controle = np.abs(V["v0"] * 100 @ st["R"].T + st["t"] - doel[: len(obj)]).max()
    nieuw = doel.copy()
    nieuw[m] = obj[m] @ st["R"].T + st["t"]
    with open(os.path.join(p.uit, "doel_hals.txt"), "w") as fh:
        fh.writelines("%.6f %.6f %.6f\n" % tuple(r) for r in nieuw)
    ver_mm = ver[m] * 1e3
    c = {"regels": len(nieuw), "omzetting_klopt_op_cm": float(controle), "punten_verschoven": len(m), "grootste_mm": round(float(ver_mm.max()), 1), "mediaan_mm": round(float(np.median(ver_mm)), 1),
         "meer_dan_5_mm": int((ver_mm > 5).sum()), "meer_dan_10_mm": int((ver_mm > 10).sum()), "hoogste_z_op_lichaam_m": round(float(V["v1"][m][:, 2].max()), 4), "grootste_onderrand_mm": round(float(ver[V["rand"]].max() * 1e3), 1)}
    print("  doel_hals", c, flush=True)
    p.cijfers(hoofdpunten=c)


def lees_punten_obj(pad):
    return np.array([[float(q) for q in r.split()[1:4]] for r in open(pad) if r.startswith("v ")])


def ruwheid(p):
    """Gemiddelde ruwheid van de huid van borst en schouder in de ORM-kaart."""
    z = p.lees("lichaam")
    c = z["co"][z["tri"][:, 0]]
    k = (np.load(p.kaart_in)["label"] == HUID) & (c[:, 2] > 1.42)
    return float(np.median(bilineair(np.load(p.w("tex_ORM.npy"), mmap_mode="r"), z["uv"][k].mean(1))[:, 1]) / 255)


# ================================================================ stap meten

HOOFDSTANDEN = {"links_40": {"draai": 40}, "rechts_40": {"draai": -40}, "knik_25": {"voor": 25}, "achterover_20": {"voor": -20}, "kantel_links_20": {"zij": 20}, "kantel_rechts_20": {"zij": -20}}


def alle_standen():
    import lichaam_rig as R

    return {"rust": None, **{"hoofd_" + k: {"hoofd": v} for k, v in HOOFDSTANDEN.items()}, **{"ST_" + k: v for k, v in R.STANDEN.items()}}


def stap_meten(p):
    """Leest alles terug uit de blend en meet de naad en het doorsteken, in rust en in alle standen."""
    import bpy
    import lichaam_rig as R
    from lichaam_batterij import Straal

    bpy.ops.wm.open_mainfile(filepath=p.blend)
    namen = np.load(p.kaart)["botnamen"].tolist()

    def lees(naam):
        o = bpy.data.objects[naam]
        me = o.data
        co, t = _haal(me.vertices, "co", 3, np.float32).astype(float), _haal(me.loops, "vertex_index", 1, np.int32).reshape(-1, 3)
        cn = _haal(me.corner_normals, "vector", 3, np.float32).reshape(-1, 3, 3)
        groep = [namen.index(g.name) for g in o.vertex_groups]
        return o, co, t, cn, groep

    bo, bx, bt, bn, bg = lees("LV01_T_lichaam")
    ho, hx, ht, hn, hg = lees("MH_huid")
    pl = json.load(open(os.path.join(p.uit, "plaatsing.json")))
    rh, rl = np.array(pl["randpunten_hoofd"]), np.array(pl["randpunten_lichaam"])
    K = np.load(p.kaart)

    def gewicht(o, groep, wie):
        bot, g = np.zeros((len(wie), 8), int), np.zeros((len(wie), 8))
        for k, i in enumerate(wie):
            for m, q in enumerate(o.data.vertices[int(i)].groups):
                bot[k, m], g[k, m] = groep[q.group], q.weight
        return bot, g

    # wat er echt in de blend staat, voor hoofd en naad; de rest van de schil uit kaart.npz (steekproef vergeleken)
    hb, hw = gewicht(ho, hg, range(len(hx)))
    rb, rw = gewicht(bo, bg, rl)
    # steekproef: gewichten in de blend gelijk aan kaart.npz
    proef = np.arange(0, len(bx), 997)
    pb, pw = gewicht(bo, bg, proef)
    W1, W2 = _vol(pb, pw.astype(np.float32), 89), _vol(K["gewicht_bot"][proef], K["gewicht"][proef], 89)
    zin = p.lees("lichaam")
    oud = K["punt_in"] >= 0
    ver = np.linalg.norm(bx[oud] - zin["co"][K["punt_in"][oud]], axis=1)
    c0 = zin["co"][K["punt_in"][oud]]
    kd = K["driehoek_in"] >= 0
    algemeen = {
        "driehoeken_lichaam_voor": len(zin["tri"]), "driehoeken_lichaam_na": len(bt), "weggehaald": int(len(zin["tri"]) - kd.sum()), "toegevoegd": int((~kd).sum()), "nieuwe_punten": int((~oud).sum()),
        "bestaande_punten_verschoven": int((ver > 1e-6).sum()), "grootste_verschuiving_bestaand_mm": round(float(ver.max() * 1e3), 2),
        "laagste_z_verschoven": round(float(c0[ver > 1e-6][:, 2].min()), 3), "kleinste_x_verschoven": round(float(c0[ver > 1e-6][:, 0].min()), 3),
        "driehoeken_weg_onder_z_1_38_of_x_onder_min_0_12": int(((lambda c: (c[:, 2] < 1.38) | (c[:, 0] < -0.12))(zin["co"][zin["tri"][np.setdiff1d(np.arange(len(zin["tri"])), K["driehoek_in"][kd])]].mean(1))).sum()),
        "oude_driehoeken_zelfde_punten": bool((K["punt_in"][bt[kd]] == zin["tri"][K["driehoek_in"][kd]]).all()), "gewicht_blend_tegen_kaart_grootste_verschil": round(float(np.abs(W1 - W2).max()), 6),
        "naad_gewichten_gelijk": bool(np.abs(_vol(rb, rw.astype(np.float32), 89) - _vol(hb[rh], hw[rh].astype(np.float32), 89)).max() < 1e-6)}
    print(json.dumps(algemeen, indent=1), flush=True)

    # normaal per randpunt, uit de hoeken in de blend
    def puntn(cn, t, wie, n):
        a = np.zeros((n, 3))
        np.add.at(a, t.ravel(), cn.reshape(-1, 3))
        return eenheid(a[wie])

    nieuw = np.flatnonzero(~kd)
    strook = nieuw[: len(p.lees("rand")["strook"])]
    ns = np.zeros((len(bx), 3))
    np.add.at(ns, bt[strook].ravel(), bn[strook].reshape(-1, 3))
    zicht_l = np.flatnonzero(np.isin(rl, bt[strook]))
    nb, nh_ = eenheid(ns[rl[zicht_l]]), puntn(hn, ht, rh[zicht_l], len(hx))
    # paren vlakken over de zichtbare naad
    rand_h, vl_h = open_randen(ht)
    h_van = {(int(a), int(b_)): int(v) for (a, b_), v in zip(rand_h, vl_h)}
    terug = {int(l): int(h) for l, h in zip(rl, rh)}
    paar = []
    for v in strook:
        for a, b_ in ((0, 1), (1, 2), (2, 0)):
            q = (terug.get(int(bt[v, b_])), terug.get(int(bt[v, a])))
            if q in h_van:
                paar.append((int(v), h_van[q]))
    paar = np.array(paar)
    buurt = np.flatnonzero((bx[bt[:, 0], 2] > 1.30) & (np.abs(bx[bt[:, 0], 0]) < 0.2))
    u, tl = np.unique(bt[buurt], return_inverse=True)
    tl = tl.reshape(-1, 3)
    stof = K["label"][buurt] != HUID
    # proefplekken op het hoofd die in rust onder de kleren liggen
    vf = np.flatnonzero((hx[ht].max(1)[:, 2] < 1.56))
    basis = PROEF[[8, 9, 11, 12, 15, 17]] if len(PROEF) > 18 else PROEF
    S0 = Straal(bx[u], tl)
    m_, n_ = [(q[ht[vf]][:, None] * basis[None, :, :, None]).sum(2).reshape(-1, 3) for q in (hx, puntn(hn, ht, np.arange(len(hx)), len(hx)))]
    n_ = eenheid(n_)
    r = S0.scene.run((m_ + 1e-4 * n_).astype(np.float32), n_.astype(np.float32), output=1)
    bedekt = (r["primID"] >= 0) & (r["tfar"] < 0.03) & stof[np.maximum(r["primID"], 0)] & (m_[:, 0] > ARMSGAT)

    d = p.lees("skelet")
    uit = {}
    for naam, st in alle_standen().items():
        D = np.tile(np.eye(4), (len(namen), 1, 1)) if st is None else R.matrices(R.maak_stand(st, d["namen"].tolist(), d["ouder"], d["kop"].astype(float)))
        H, B = R.vervorm(hx, hb, hw, D), R.vervorm(bx[u], K["gewicht_bot"][u], K["gewicht"][u], D)
        RL = R.vervorm(bx[rl], rb, rw, D)
        spleet = np.linalg.norm(H[rh] - RL, axis=1).max()

        def draai(n, bot, w):
            Q = np.einsum("nk,nkij->nij", w, D[bot][:, :, :3, :3])
            return eenheid(np.einsum("nij,nj->ni", Q, n))

        k1, k2 = draai(nb, rb[zicht_l], rw[zicht_l]), draai(nh_, hb[rh[zicht_l]], hw[rh[zicht_l]])
        knik_n = np.degrees(np.arccos(np.clip((k1 * k2).sum(1), -1, 1))).max()
        ib = np.searchsorted(u, bt[paar[:, 0]])
        a, b_ = eenheid(vlaknormaal(B, ib)), eenheid(vlaknormaal(H, ht[paar[:, 1]]))
        opp = np.linalg.norm(vlaknormaal(B, ib), axis=1)
        hoek = np.degrees(np.arccos(np.clip((a * b_).sum(1), -1, 1)))[opp > 1e-7]
        # doorsteken: buiten de stof, met stof vlak eronder en geen stof erboven
        q = (H[ht[vf]][:, None] * basis[None, :, :, None]).sum(2).reshape(-1, 3)[bedekt]
        n = np.repeat(eenheid(vlaknormaal(H, ht[vf])), len(basis), 0)[bedekt]
        S = Straal(B, tl)
        op = S.scene.run((q + 1e-4 * n).astype(np.float32), n.astype(np.float32), output=1)
        neer = S.scene.run((q - 1e-5 * n).astype(np.float32), -n.astype(np.float32), output=1)
        nv = eenheid(vlaknormaal(B, tl))
        vrij = (op["primID"] < 0) | (op["tfar"] > 0.03)
        door = vrij & (neer["primID"] >= 0) & (neer["tfar"] < 0.015) & ((nv[np.maximum(neer["primID"], 0)] * n).sum(1) > 0.3) & stof[np.maximum(neer["primID"], 0)]
        uit[naam] = {"spleet_mm": round(float(spleet * 1e3), 5), "knik_puntnormaal_graden": round(float(knik_n), 3), "knik_tussen_vlakken_mediaan_graden": round(float(np.median(hoek)), 1), "knik_tussen_vlakken_grootste_graden": round(float(hoek.max()), 1),
                     "doorsteken_plekken": int(door.sum()), "van": int(len(q)), "doorsteken_diepste_mm": round(float(neer["tfar"][door].max() * 1e3), 1) if door.any() else 0.0,
                     "doorsteken_waar_in_rust": m_[bedekt][door][neer["tfar"][door].argmax()].round(3).tolist() if door.any() else None, "bloot_door_opening": int((vrij & ~door).sum())}
        print(naam, uit[naam], flush=True)
    p.cijfers(mesh=algemeen, naad_en_standen=uit)


# ================================================================ stap beelden


def _opstelling(p):
    import math

    import bpy
    from mathutils import Matrix, Vector

    bpy.ops.wm.open_mainfile(filepath=p.blend)
    sc, arm = bpy.context.scene, bpy.data.objects["Armature"]
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device, c.samples, c.use_denoising, c.max_bounces, c.use_adaptive_sampling = "CPU", 24, True, 4, False
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    sc.render.resolution_percentage, sc.view_settings.view_transform = 100, "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
    sc.world = bpy.data.worlds.new("SH_wereld")
    sc.world.use_nodes = True
    lucht = sc.world.node_tree.nodes["Background"].inputs
    lucht["Color"].default_value, lucht["Strength"].default_value = (0.86, 0.87, 0.9, 1), 0.75
    lampen = []
    for naam, kracht, hoek, op in (("sleutel", 2.6, -40, 0.7), ("tegen", 1.2, 150, 0.5)):
        o = bpy.data.objects.new("SH_" + naam, bpy.data.lights.new("SH_" + naam, "SUN"))
        o.data.energy, o.data.angle = kracht, 0.35
        sc.collection.objects.link(o)
        lampen.append((o, hoek, op))
    cam = bpy.data.objects.new("SH_cam", bpy.data.cameras.new("SH_cam"))
    sc.collection.objects.link(cam)
    sc.camera, cam.data.type = cam, "ORTHO"
    tijdelijk = p.w("beeld.png")
    rust = {b.name: np.array(b.bone.matrix_local)[:3, :3] for b in arm.pose.bones}

    def neem(midden, half, hoek, helling, b, h):
        a, e = math.radians(hoek), math.radians(helling)
        weg = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        cam.location = Vector([float(v) for v in midden]) + weg * 4
        cam.rotation_euler = weg.to_track_quat("Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y = b, h
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.ortho_scale = 2 * half
        for o, dh, op in lampen:
            s = a + math.radians(dh)
            o.rotation_euler = Vector((math.sin(s), -math.cos(s), op)).to_track_quat("Z", "Y").to_euler()
        sc.render.filepath = tijdelijk
        bpy.ops.render.render(write_still=True)
        from PIL import Image

        return np.asarray(Image.open(tijdelijk).convert("RGB")).copy()

    def stand(naam):
        """rust, hoofd_... of ST_..."""
        import lichaam_rig as R

        arm.animation_data.action = None
        for b in arm.pose.bones:
            b.matrix_basis.identity()
        st = alle_standen()[naam]
        d = p.lees("skelet")
        P = R.maak_stand(st or {}, d["namen"].tolist(), d["ouder"], d["kop"].astype(float))
        if naam.startswith("ST_"):
            arm.animation_data.action = bpy.data.actions[naam]
            sc.frame_set(1)
        elif st:
            for bot, L in P.lok.items():
                B = rust[bot]
                arm.pose.bones[bot].rotation_mode = "QUATERNION"
                arm.pose.bones[bot].matrix_basis = Matrix((B.T @ L @ B).tolist()).to_4x4()
        bpy.context.view_layer.update()
        return P

    return neem, stand


def _bewaar(p, x, naam, tekst=None):
    from PIL import Image, ImageDraw

    im = Image.fromarray(x)
    d = ImageDraw.Draw(im)
    for (px, py), s_ in tekst or []:
        d.text((px + 8, py + 6), s_, fill=(20, 20, 20), font_size=20)
    im.save(os.path.join(p.beelden, naam + ".jpg"), quality=90)
    print("beeld", naam, im.size, flush=True)


def stap_beelden(p, wat=("rust", "naad", "hoofd", "standen", "geheel")):
    from PIL import Image

    neem, stand = _opstelling(p)
    b, h = 560, 640
    if "rust" in wat:
        stand("rust")
        zien = [neem((0, -0.01, 1.565), 0.245, a, 2, b, h) for a in (0, 45, 90, 180)]
        ref = []
        for m, naam in (("met", "Front"), ("met", "Left-Front"), ("zonder", "Left"), ("zonder", "Back")):
            im = Image.open(f"/mnt/project-files/personage-lv01/referenties-{m}-schort/{naam}.png").convert("RGB")
            q = np.asarray(im).astype(int)
            top = np.flatnonzero((q.min(2) < 225).sum(1) > 8)[0]
            hoog = 460
            mid = np.flatnonzero((q[top + 40: top + 160].min(2) < 200).sum(0) > 20)
            mid = (mid[0] + mid[-1]) // 2
            br = hoog * b / h
            ref.append(np.asarray(im.crop((int(mid - br / 2), top - 20, int(mid + br / 2), top - 20 + hoog)).resize((b, h), Image.LANCZOS)))
        _bewaar(p, np.concatenate([np.concatenate(zien, 1), np.concatenate(ref, 1)], 0), "rust_naast_referentie")
    if "naad" in wat:
        stand("rust")
        plek = [((0, -0.10, 1.465), 0.075, 0, 10), ((-0.045, -0.09, 1.47), 0.055, -30, 20), ((0.045, -0.09, 1.47), 0.055, 30, 20), ((0.07, -0.01, 1.53), 0.075, 60, 35),
                ((-0.07, -0.01, 1.53), 0.075, -60, 35), ((0.04, 0.05, 1.54), 0.075, 140, 25), ((-0.04, 0.05, 1.54), 0.075, -140, 25), ((0, 0.06, 1.545), 0.09, 180, 15)]
        r = [neem(*q, b, 480) for q in plek]
        _bewaar(p, np.concatenate([np.concatenate(r[:4], 1), np.concatenate(r[4:], 1)], 0), "naad_rondom")
    if "hoofd" in wat:
        rijen, tekst = [], []
        for i, naam in enumerate(["rust"] + ["hoofd_" + k for k in HOOFDSTANDEN]):
            stand(naam)
            rijen.append(np.concatenate([neem((0, -0.01, 1.565), 0.21, a, 5, 330, 380) for a in (0, 70, 180)], 0))
            tekst.append(((330 * i, 0), naam))
        _bewaar(p, np.concatenate(rijen, 1), "hoofdstanden", tekst)
    if "standen" in wat:
        rijen, tekst = [], []
        for i, naam in enumerate(k for k in alle_standen() if k.startswith("ST_")):
            P = stand(naam)
            D = P.D("spine_05")
            m = (D @ np.array([0, -0.01, 1.54, 1]))[:3]
            gier = np.degrees(np.arctan2(D[1, 0], D[0, 0]))
            rijen.append(np.concatenate([neem(m, 0.21, a + gier, 8, 400, 420) for a in (10, 170)], 0))
            tekst.append(((400 * (i % 4), 840 * (i // 4)), naam))
        _bewaar(p, np.concatenate([np.concatenate(rijen[:4], 1), np.concatenate(rijen[4:], 1)], 0), "standen_hals", tekst)
    if "geheel" in wat:
        stand("ST_ontspannen")
        for naam, a in (("geheel_voor", 0), ("geheel_driekwart", 40)):
            _bewaar(p, neem((0.03, 0, 0.92), 0.55, a, 3, 900, 1600), naam)


STAPPEN = {"haal": stap_haal, "lijn": stap_lijn, "vorm": stap_vorm, "rand": stap_rand, "kleur": stap_kleur, "haar": stap_haar, "gewichten": stap_gewichten, "blend": stap_blend, "meten": stap_meten, "beelden": stap_beelden}


def main(argv):
    p = Paden(*argv[:3])
    for stap in argv[3:] or list(STAPPEN):
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))


if __name__ == "__main__":
    main(sys.argv[1:])
