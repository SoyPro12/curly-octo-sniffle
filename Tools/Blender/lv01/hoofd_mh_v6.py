"""Bakt de kleurkaart en de normal map van het hoofd LV01 opnieuw voor de punten van v6 (ogen recht, mond en hals herverdeeld).

De eerste kaarten zijn gebakken op v2 (hoofd_mh.py). Daarna verschoven er punten, op twee manieren die iets anders vragen:
  - over het oppervlak gegleden (mond v4, hals v2): het vel eronder bleef liggen, dus de tekening moet per punt van een andere plek komen;
  - samen met het oppervlak verschoven (ogen v3, een vloeiend veld van 2 mm naar buiten; en het induwen van de hals onder de kleren):
    de vorm nam zijn tekening mee. Op v6 zelf bakken zou daar de tekening van v1 op de oude plek zetten, naast het ooglid.
Daarom wordt gebakken op de BAKVORM: v2 plus alleen het glijden. Regels, stralen en opmaak zijn die van hoofd_mh.bak.
Buiten de driehoeken die gleden (plus RUIM beeldpunten) blijft de oude kaart op het bit staan.

Gebruik: python hoofd_mh_v6.py <invoer hoofd_mh> <werkmap hoofd_mh> <map hoofd> <werkmap> <uitvoermap> [--doel <doellijst.txt>] [stap ...]
  <invoer hoofd_mh>, <werkmap hoofd_mh>   de mappen van de eerste bak; van de werkmap is alleen passing.npz nodig
  <map hoofd>                             met mh_v2, mh_v2_terug, mh_v3_ogen, mh_v4_mond en mh_v6_doel
  --doel      33.845 regels "x y z" in cm (stand van het personage); standaard mh_v6_doel/doel_mond_hals_v2.txt. Een latere lijst
              mag punten opnieuw over hetzelfde oppervlak verdelen: elk punt wordt dan opgezocht op de vorm van de standaardlijst, en
              krijgt de bakplek van het vel dat daar ligt. De OBJ heet MHC_tripo_v1_huid_v6.obj, of anders met --obj <naam>.
Stappen: vorm bak meng meten; zonder stap alle vier. Los erbij: proef (bakt ter vergelijking op v6 zelf) en vergelijk (cijfers daarvan).
"""

import json
import os
import shutil
import sys
import zlib

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HIER)

import hoofd_mh as hm  # noqa: E402  (brengt bpy mee)

MAAT = 4096
RUIM = 24  # beeldpunten rond de gegleden driehoeken die ook nieuw zijn: zo ver werkt het uitlopen in hoofd_mh.bak
STROOK_Z = 1.505  # hieronder (op het lichaam) legt samen_hoofd.py de huid van het lichaam over de kaart
MM = 1000.0


def lees_png(pad):
    """PNG van hoofd_mh.schrijf_png (filter 2), rij 0 bovenaan. PIL leest geen 16 bit per kleur."""
    b = open(pad, "rb").read()
    br, ho, diep, soort = (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"), b[24], b[25])
    i, d = 8, []
    while i < len(b):
        n = int.from_bytes(b[i:i + 4], "big")
        if b[i + 4:i + 8] == b"IDAT":
            d.append(b[i + 8:i + 8 + n])
        i += n + 12
    r = np.frombuffer(zlib.decompress(b"".join(d)), np.uint8).reshape(ho, -1)
    assert soort == 2 and (r[:, 0] == 2).all(), pad
    a = np.cumsum(r[:, 1:], 0, dtype=np.uint8)
    return a.copy().view(">u2").reshape(ho, br, 3).astype(np.uint16) if diep == 16 else a.reshape(ho, br, 3)


class Paden:
    def __init__(self, inv, werk1, hoofd, werk, uit, doel=None, obj="MHC_tripo_v1_huid_v6.obj"):
        self.inv, self.werk1, self.hoofd, self.werk, self.uit = (os.path.abspath(a) for a in (inv, werk1, hoofd, werk, uit))
        self.basis = os.path.join(self.hoofd, "mh_v6_doel", "doel_mond_hals_v2.txt")
        self.doel, self.obj = os.path.abspath(doel) if doel else self.basis, os.path.join(self.uit, obj)
        self.oud, self.kaarten = os.path.join(self.hoofd, "mh_v2", "kaarten"), os.path.join(self.uit, "kaarten")
        for m in (self.werk, self.kaarten, self.w("bak"), self.w("proef")):
            os.makedirs(m, exist_ok=True)

    def w(self, *naam):
        return os.path.join(self.werk, *naam)

    def cijfers(self, **deel):
        f = os.path.join(self.uit, "cijfers.json")
        c = json.load(open(f)) if os.path.exists(f) else {}
        c.update(deel)
        json.dump(c, open(f, "w"), indent=1, ensure_ascii=False)


def vorm(p):
    """v6 als OBJ, en de bakvorm met de maskers die hoofd_mh.passing voor v2 maakte."""
    import hals_glad as G
    import samen_hoofd as H

    bron = os.path.join(p.hoofd, "mh_v3_ogen", "MHC_tripo_v1_huid_v3.obj")
    v3, vt, d = hm.lees_obj(bron)
    f, ft = d["MH_huid"]
    v2 = hm.lees_obj(os.path.join(p.hoofd, "mh_v2", "MHC_tripo_v1_huid_v2.obj"))[0]
    n, st = len(v3), np.load(os.path.join(p.hoofd, "mh_v2_terug", "stand.npz"))
    lijst = {k: np.loadtxt(os.path.join(p.hoofd, *b)) for k, b in (("v3", ("mh_v3_ogen", "doel_ogen.txt")), ("v4", ("mh_v4_mond", "doel_mond.txt")), ("v6", (p.basis,)))}
    eigen = lambda a: (a[:n] - st["t"]) @ st["R"] / 100
    anders = np.abs(lijst["v6"] - lijst["v3"])[:n].max(1) > 0
    mond = np.abs(lijst["v4"] - lijst["v3"])[:n].max(1) > 0
    hals = anders & ~mond
    assert (anders | ~mond).all() and np.array_equal(lijst["v6"][:n][mond], lijst["v4"][:n][mond])
    v6 = np.where(anders[:, None], eigen(lijst["v6"]), v3)
    basis, nieuw = v6, np.loadtxt(p.doel)
    assert nieuw.shape == lijst["v3"].shape
    ook = np.abs(nieuw - lijst["v6"])[:n].max(1) > 0  # punten die in deze lijst anders staan dan in de standaardlijst
    v6 = np.where(ook[:, None], np.where((np.abs(nieuw - lijst["v3"])[:n].max(1) > 0)[:, None], eigen(nieuw), v3), basis)
    lijst["v6"] = nieuw
    doel = p.obj
    hm.schrijf_obj(bron, doel, v6)
    w, wt, d2 = hm.lees_obj(doel)
    zonder = [[r for r in open(b, newline="") if not r.startswith("v ")] for b in (bron, doel)]
    c = {"punten": len(w), "vlakken_gelijk_aan_v3": bool(np.array_equal(f, d2["MH_huid"][0])), "uv_gelijk_aan_v3": bool(np.array_equal(vt, wt) and np.array_equal(ft, d2["MH_huid"][1])),
         "alle_andere_regels_letterlijk_gelijk": zonder[0] == zonder[1], "punten_anders_dan_v3": int((w != v3).any(1).sum()),
         "grootste_afstand_tot_doellijst_mm": round(float(np.abs(w - eigen(lijst["v6"])).max() * MM), 5)}  # fmt: skip
    assert c["vlakken_gelijk_aan_v3"] and c["uv_gelijk_aan_v3"] and c["alle_andere_regels_letterlijk_gelijk"]
    # alleen het glijden: de mond heel, van de hals het deel voor het induwen (zelfde rekenwerk als in hals_glad.py)
    L = H.laplace(f, n)
    glij = np.where(mond[:, None], v6 - v3, 0)
    g = G.glijden(v3 + H.PLAATS, f, H.randlus(f), (L.T @ L).tocsr()) - H.PLAATS
    glij[hals] = (g - v3)[hals]
    if ook.any():
        from lichaam_batterij import bary, bol

        q, vl, af = bol(basis, f)(v6[ook])
        b = bary(q, *(basis[f[vl, k]] for k in range(3)))
        plek = (b[..., None] * (v3 + glij)[f[vl]]).sum(1)
        glij[ook] = plek - v3[ook]
        hals = (np.abs(nieuw - lijst["v3"])[:n].max(1) > 0) & ~(mond & ~ook)
        mond &= ~hals
        c["anders_dan_standaardlijst"] = {"punten": int(ook.sum()), "afstand_tot_dat_oppervlak_mm_mediaan_max": [round(float(a) * MM, 3) for a in (np.median(af), af.max())]}
    s = dict(np.load(os.path.join(p.werk1, "passing.npz")))
    x = s["v"] + glij
    # de maskers van toen (zicht en afstand tot lidrand, liplijn en neusgat), voor de punten bij het gegleden vel opnieuw
    v0, _, f0, _ = hm.huid(p.inv)
    assert np.array_equal(f0, f) and np.abs(s["v"] - v2).max() < 1e-6
    net, uv = hm.Net(f, n), hm.uv_punt(vt, f, ft, n)
    y = v0 + glij
    lucht = hm.openheid(y, f)
    vb = hm.verboden(p.inv, net, v0, uv, lucht)
    dicht = net.afstand(y, vb["lidrand"] | vb["liplijn"] | vb["neusgat"], 0.012)
    beweegt = np.linalg.norm(glij, axis=1) > 1e-6
    bij = net.groei(beweegt, 2)
    for m, a in (("bak", x), ("proef", s["v"] + (v6 - v2))):
        np.savez(p.w(m, "passing.npz"), v=a, lucht=np.where(bij, lucht, s["lucht"]), dicht=np.where(bij, dicht, s["dicht"]))
    np.savez(p.w("vorm.npz"), v6=v6, v3=v3, v2=v2, bak=x, f=f, ft=ft, vt=vt, mond=mond, hals=hals, oog=np.linalg.norm(v3 - v2, axis=1) > 2e-6, beweegt=beweegt, lucht=np.where(bij, lucht, s["lucht"]), dicht=np.where(bij, dicht, s["dicht"]))
    gl = np.linalg.norm(glij, axis=1) * MM
    c["gegleden"] = {k: {"punten": int((gl[m] > 0.001).sum()), "grootste_mm": round(float(gl[m].max()), 2)} for k, m in (("mond", mond), ("hals", hals))}
    # past v1 nog op het vel rond de ogen? Hoek tussen de normaal van het net en die van v1 op het dichtste punt
    v1 = hm.Vlak(*hm.laad_v1_laag(p.inv))
    k = np.flatnonzero((np.linalg.norm(v3 - v2, axis=1) > 0.0005) & (s["lucht"] > 0.5) & ~mond)
    c["oogstreek_tegenover_v1"] = {}
    for naam, q in (("v2", v2), ("v6", v6)):
        _, vl, af = v1.dichtste(q[k], None, 0.02)
        h = np.degrees(np.arccos(np.clip((hm.ht.normalen(q, f)[k] * v1.vn[vl]).sum(1), -1, 1)))
        c["oogstreek_tegenover_v1"][naam] = {"punten": len(k), "afstand_mm_mediaan_95": np.percentile(af * MM, [50, 95]).round(2).tolist(), "hoek_normaal_graden_mediaan_95": np.percentile(h, [50, 95]).round(1).tolist()}
    print(json.dumps(c, indent=1), flush=True)
    p.cijfers(vorm=c)


def bak(p, soort="bak"):
    """hoofd_mh.bak, met één verschil: rond de mond telt de verre straal niet mee. Die begint 7 mm voor het net, en raakte bij de
    herverdeelde liplijn van buiten de bovenlip: dat gaf een lichte vlek op de binnenrand van de onderlip."""
    werk, z = p.w(soort), np.load(p.w("vorm.npz"))
    x = np.load(os.path.join(werk, "passing.npz"))["v"]
    hm._bak_ruw(hm.laad_v1_vol(p.inv), x, z["f"], z["vt"], z["ft"], MAAT, werk)
    vlak, _ = hm.raster(z["vt"], z["ft"], MAAT)
    m = (vlak >= 0) & z["mond"][z["f"]].any(1)[np.maximum(vlak, 0)]
    pad = os.path.join(werk, "bak_POSITION_%d.npy" % (len(hm.UITSTEEK) - 1))
    ver = np.load(pad)
    ver[m] = 0  # 0 = geen treffer
    np.save(pad, ver)
    del ver, vlak, m
    os.environ["BAK_OVER"] = "1"  # de stralen zijn er al
    c = hm.bak(p.inv, werk, werk, MAAT)
    if soort == "bak":
        p.cijfers(bak=c)


def meng(p):
    """Nieuwe kaart waar het vel gleed, overal elders de oude op het bit."""
    from scipy.ndimage import binary_dilation

    z = np.load(p.w("vorm.npz"))
    vlak, _ = hm.raster(z["vt"], z["ft"], MAAT)
    op = vlak >= 0
    m = np.zeros(op.shape, bool)
    m[op] = z["beweegt"][z["f"]].any(1)[vlak[op]]
    m = binary_dilation(m, iterations=RUIM)
    np.save(p.w("nieuw.npy"), m)
    m = m[::-1]
    rand = binary_dilation(~m, iterations=3) & m & op[::-1]
    c = {"beeldpunten_nieuw_pct_van_het_net": round(100 * float((m & op[::-1]).sum() / op.sum()), 2)}
    for naam, schaal in (("kleur", 1), ("normal", 257)):
        oud, nieuw = lees_png(os.path.join(p.oud, naam + ".png")), lees_png(p.w("bak", "kaarten", naam + ".png"))
        ver = np.abs(oud.astype(int) - nieuw).max(2) / schaal
        buiten = ver[~m & op[::-1]]
        uit = np.where(m[..., None], nieuw, oud)
        pad = os.path.join(p.kaarten, naam + ".png")
        hm.schrijf_png(p.w(naam + ".png"), uit)
        shutil.copyfile(p.w(naam + ".png"), pad)
        c[naam] = {"eenheid": "stappen van 1/255", "herbak_tegen_oud_buiten_gebied": {"gemiddeld": round(float(buiten.mean()), 4), "grootste": round(float(buiten.max()), 1), "meer_dan_1_pct": round(100 * float((buiten > 1).mean()), 4)},
                   "geleverd_tegen_oud_buiten_gebied_grootste": float(np.abs(uit.astype(int) - oud).max(2)[~m].max()),
                   "naad_van_het_gebied": {"gemiddeld": round(float(ver[rand].mean()), 3), "p99": round(float(np.percentile(ver[rand], 99)), 2)},
                   "binnen_gebied_gemiddeld": round(float(ver[m & op[::-1]].mean()), 2), "vorm_en_type": [list(uit.shape), str(uit.dtype)]}  # fmt: skip
    print(json.dumps(c, indent=1), flush=True)
    p.cijfers(meng=c)


# ================================================================ meten


class Bron:
    """Het volle Tripo-hoofd v1: kleur en normaal op het dichtste punt dat dezelfde kant op kijkt."""

    def __init__(self, inv):
        import bpy
        from scipy.spatial import cKDTree

        me = hm.laad_v1_vol(inv).data
        me.calc_loop_triangles()

        def haal(a, naam, k, soort):
            b = np.empty(len(a) * k, soort)
            a.foreach_get(naam, b)
            return b

        co = haal(me.vertices, "co", 3, np.float32).reshape(-1, 3)
        t = haal(me.loop_triangles, "vertices", 3, np.int32).reshape(-1, 3)
        lus = haal(me.loop_triangles, "loops", 3, np.int32).reshape(-1, 3)
        uv = haal(me.uv_layers[0].data, "uv", 2, np.float32).reshape(-1, 2)[lus].mean(1)
        mat = haal(me.loop_triangles, "material_index", 1, np.int32)
        self.mid = co[t].mean(1)
        q = np.cross(co[t[:, 1]] - co[t[:, 0]], co[t[:, 2]] - co[t[:, 0]])
        self.n = q / np.maximum(np.linalg.norm(q, axis=1), 1e-20)[:, None]
        self.kleur = np.zeros((len(t), 3), np.float32)
        for i, m in enumerate(me.materials):
            b = next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED").inputs["Base Color"]
            k = mat == i
            if not b.is_linked:
                self.kleur[k] = b.default_value[:3]
                continue
            im = b.links[0].from_node.image
            px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
            im.pixels.foreach_get(px)
            px = px.reshape(im.size[1], im.size[0], 4)[..., :3]
            q = uv[k] % 1.0 * [im.size[0], im.size[1]]
            self.kleur[k] = px[np.minimum(q[:, 1].astype(int), im.size[1] - 1), np.minimum(q[:, 0].astype(int), im.size[0] - 1)]
        self.boom = cKDTree(self.mid)

    def op(self, q, n):
        d, i = self.boom.query(q, 24, workers=4)
        d = np.where((self.n[i] * n[:, None]).sum(2) > 0.4, d, np.inf)
        k = d.argmin(1)
        r = np.arange(len(q))
        return self.kleur[i[r, k]], d[r, k]


def proefpunten(z, kies, hoeveel, zaad):
    """Vaste steekproef, evenredig met de oppervlakte op v6: driehoek en gewichten."""
    r = np.random.default_rng(zaad)
    a = hm.vlaknormaal(z["v6"], z["f"])[1] * kies
    return r.choice(len(a), hoeveel, p=a / a.sum()), r.dirichlet((1, 1, 1), hoeveel)


def dE(a, b):
    from samen_hoofd import lab_, lin

    return np.linalg.norm(lab_(lin(a)) - lab_(lin(b)), axis=1)


def meten(p, proef=False):
    """Kleur van de kaarten op punten van v6 tegenover v1. Twee bronnen: het dichtste punt van v1 bij v6 zoals het nu staat, en dezelfde
    plek van het vel (de bakvorm). Bij de ogen lopen die uiteen, omdat het vel daar in zijn geheel verschoof."""
    from lichaam_batterij import bilineair

    z = {k: v for k, v in np.load(p.w("vorm.npz")).items()}
    f, bron = z["f"], Bron(p.inv)
    kaart = {"oud": lees_png(os.path.join(p.oud, "kleur.png"))[::-1], "nieuw": lees_png(os.path.join(p.kaarten, "kleur.png"))[::-1]}
    if proef:
        kaart["letterlijk_op_v6_gebakken"] = lees_png(p.w("proef", "kaarten", "kleur.png"))[::-1]
    # alleen vel dat buiten ligt en waar detail mocht komen; binnenkant van mond, neus en oogkas heeft in v1 geen tegenhanger
    buiten = ((z["lucht"] > 0.35) & (z["dicht"] > 0.0015))[f].all(1)
    schuif = {k: np.linalg.norm(z[a] - z[b], axis=1) for k, a, b in (("oog", "v3", "v2"), ("glij", "bak", "v2"))}
    zlijf = z["v6"][:, 2] - 0.027
    vlak = lambda m: m[f].all(1) & buiten
    glij, mond, hals = schuif["glij"] > 0.0003, z["mond"], z["hals"]
    gebied = {"ogen (meer dan 0,5 mm verschoven)": vlak((schuif["oog"] > 0.0005) & ~mond), "mond (meer dan 0,3 mm gegleden)": vlak(mond & glij), "mond, alle gewijzigde punten": vlak(mond & ~z["oog"]),
              "hals boven de strook (meer dan 0,3 mm gegleden)": vlak(hals & glij & (zlijf > STROOK_Z)), "hals boven de strook, alle gewijzigde punten": vlak(hals & (zlijf > STROOK_Z)), "niet gewijzigd": vlak(~z["oog"] & ~mond & ~hals)}  # fmt: skip
    n6, nb = hm.ht.normalen(z["v6"], f), hm.ht.normalen(z["bak"], f)
    uit = {}
    for i, (naam, kies) in enumerate(gebied.items()):
        t, b = proefpunten(z, kies, 20000, 11 + i)
        op = lambda a: (a[f[t]] * b[..., None]).sum(1)
        uv = (z["vt"][z["ft"][t]] * b[..., None]).sum(1)
        c = {"driehoeken": int(kies.sum()), "steekproef": len(t)}
        for bn, (q, n) in {"dichtste_punt_v1": (op(z["v6"]), op(n6)), "zelfde_plek_van_het_vel": (op(z["bak"]), op(nb))}.items():
            k1, d = bron.op(q, n / np.linalg.norm(n, axis=1)[:, None])
            goed = d < 0.008
            c[bn] = {"gevonden": int(goed.sum()), "afstand_mm_mediaan": round(float(np.median(d[goed]) * MM), 2)}
            for kn, a in kaart.items():
                e = dE(bilineair(a, uv)[goed] / 255.0, k1[goed])
                c[bn][kn] = {"dE_gemiddeld": round(float(e.mean()), 2), "dE_p95": round(float(np.percentile(e, 95)), 2), "dE_grootste": round(float(e.max()), 1)}
        uit[naam] = c
        print(naam, json.dumps(c, indent=1), flush=True)
    p.cijfers(**{"kleur_tegen_v1" + ("_met_proef" if proef else ""): uit})


STAPPEN = {"vorm": vorm, "bak": bak, "meng": meng, "meten": meten, "proef": lambda p: bak(p, "proef"), "vergelijk": lambda p: meten(p, True)}


def main(argv):
    argv, opties = list(argv), {}
    for o in ("doel", "obj"):
        if "--" + o in argv:
            i = argv.index("--" + o)
            opties[o] = argv[i + 1]
            del argv[i : i + 2]
    p = Paden(*argv[:5], **opties)
    for stap in argv[5:] or ("vorm", "bak", "meng", "meten"):
        print("==", stap, flush=True)
        STAPPEN[stap](p)


if __name__ == "__main__":
    main(sys.argv[1:])
