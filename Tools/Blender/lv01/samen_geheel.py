"""Voegt LV01 samen tot een personage: lichaam met batterij, robotarm B en het hoofd met MetaHuman-topologie.

Gebruik: python samen_geheel.py <lichaam_v2.blend> <robotarm_manny.blend> <map lichaam/rig> <doel_hals.txt> <uitvoermap> [--kaarten <map>] [--naam <naam>] [--herstel] [stap ...]
Naast de lichaam-blend horen kaart.npz en werk/slangpad.npy te liggen (lichaam_batterij.py maakt ze). Zonder stap loopt alles.

  --kaarten   map met kleur.png en normal.png van het hoofd (standaard hoofd/mh_v2/kaarten)
  --naam      naam van de blend (standaard personage_v1)
  --herstel   de herstellingen van samen_herstel.py: kleren over het hoofd, kraag in de nek, open randen en de slang (personage_v3)
personage_v1 is gemaakt met samen/geheel/doel_hals_v2.txt en zonder opties; personage_v2 met hoofd/mh_v6_doel/doel_mond_hals_v2.txt
(ogen, mond en hals), --kaarten hoofd/mh_v6/kaarten (hoofd_mh_v6.py) en --naam personage_v2.

  arm       samen_arm.py: haal, opruimen, dicht en arm, in <uitvoermap>/werk/arm
  hoofd     samen_hoofd.py: alles tot en met de blend, in <uitvoermap>/werk/hoofd
  bewaar    <naam>.blend en kaart.npz; doel_hals.txt alleen als die afwijkt van de gegeven lijst
  meten     cijfers.json: halsnaad, doorsteken, binnenkant, rek, handen, rechterarmsgat, onveranderde punten
  beelden   panelen in <uitvoermap>/beelden; een deel kan met beelden:rust,standen,schouder,hals,armsgat
  naast     alleen op verzoek, naast:<andere blend>: hoofd van die blend naast dat van deze, zonder haar en baard, zelfde camera en licht
  naast_herstel  alleen op verzoek, naast_herstel:<andere blend>: slang, kleren en nek van die blend naast die van deze

Waarom de armketen opnieuw loopt en niet verder gaat op lichaam_v3.blend: de gewichten rond de schouder, de huidkap, de slang en
de standen veranderen, en de hoofdketen neemt daar de gewichten van de hals uit over. Zo blijft de naad vanzelf dicht.

Wat hier anders is dan in de twee losse ketens:
 1. De hals van het hoofd staat vast: hij komt uit doel_hals.txt en wordt niet opnieuw vervormd (H.VASTE_HALS).
 2. De huidkap onder de schouder blijft boven het hoofd liggen, en de verborgen kraag van het hoofd ligt overal onder de kap.
 3. De gewichten van het sleutelbeen lopen zonder grens door tot in de hals. Eerst stopten ze op |x| = 0,12 en z = 1,45: dat gaf
    een knik in hemd en bretel en trok de kap open.
 4. Wartelmoer, huls en bovenste slangklem hangen star aan het sleutelbeen; de rek van de slang is gelijk verdeeld (samen_arm.py).
 5. De rechterarm staat in vijf standen anders (STANDEN_R).
Alles is zonder toeval: twee keer draaien geeft dezelfde punten, gewichten en standen.
"""

import json
import math
import os
import shutil
import sys

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [HIER, os.path.join(HIER, "robotarm")]

import samen_arm as A  # noqa: E402  (brengt bpy mee)
import samen_hoofd as H  # noqa: E402
import lichaam_batterij as L  # noqa: E402
import lichaam_rig as R  # noqa: E402

HERSTEL = False  # zie --herstel

# De rechterarm per stand. De standen waren gemaakt voor de dunnere arm van Tripo. u = bovenarm, l = onderarm (richting).
STANDEN_R = {
    "ontspannen": {"u": (-0.18, 0.03, -1), "l": (-0.16, -0.25, -1)},  # duim zat 18 mm in de broek
    "op_de_tenen": {"u": (-0.18, 0.03, -1), "l": (-0.16, -0.25, -1)},  # 22 mm
    "voorover_draai": {"l": (-0.14, -0.10, -1)},  # duim 1,6 mm
    "stoot_links": {"u": (-0.42, -0.05, -1), "l": (0.12, -0.75, 0.75)},  # hand zat 41 mm in de borst; nog steeds een dekking
    "armen_omhoog": {"u": (-0.30, -0.20, 1), "l": (-0.10, 0.10, 1)},  # kooi raakte dak en haak; elleboog nu naar voren
}


def stel_in(p):
    for naam, a in STANDEN_R.items():
        R.STANDEN[naam] = {**R.STANDEN[naam], "arm_r": {**R.STANDEN[naam]["arm_r"], **a}}
    A.HALS, A.VLAKBIJ, A.UITLOOP, A.SCHOUDER = None, 0.012, 0.095, 0.230
    A.ONDER_KAP, A.STANDEN_NIEUW = p.w("hals.npz"), tuple(STANDEN_R)
    H.VASTE_HALS, H.KRAAG_VRIJ, H.KRAAG_DIEPST = p.doel, -9.0, 0.030


class Paden:
    def __init__(self, lichaam, arm, rig, doel, uit, naam="personage_v1"):
        self.lichaam, self.armblend, self.rig, self.doel, self.uit = (os.path.abspath(v) for v in (lichaam, arm, rig, doel, uit))
        self.werk, self.beelden = os.path.join(self.uit, "werk"), os.path.join(self.uit, "beelden")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)
        self.arm = A.Paden(self.lichaam, self.armblend, self.rig, os.path.join(self.werk, "arm"))
        self.hoofd = H.Paden(self.arm.blend, self.arm.kaart, os.path.join(self.werk, "hoofd"))
        self.blend, self.kaart = os.path.join(self.uit, naam + ".blend"), os.path.join(self.uit, "kaart.npz")
        self.rigpunten = self.arm.rigpunten
        stel_in(self)

    def w(self, naam):
        """Tussenbestanden; dij.json (gezochte armstanden) staat bij de armketen."""
        return self.arm.w(naam) if naam == "dij.json" else os.path.join(self.werk, naam)

    def cijfers(self, **deel):
        A.Paden.cijfers(self, **deel)


def stap_arm(p):
    v0, _, f, _ = H.lees_hoofd()
    np.savez(p.w("hals.npz"), v1=H.hals_uit_lijst(v0)[0], f=f)
    for stap in ("haal", "opruimen", "dicht", "arm"):
        print("== arm:", stap, flush=True)
        A.STAPPEN[stap](p.arm)


def stap_hoofd(p):
    for stap in ("haal", "lijn", "vorm", "rand", "kleur", "haar", "gewichten", "blend"):
        print("== hoofd:", stap, flush=True)
        if stap == "blend" and HERSTEL:
            stap_herstel(p)
        else:
            H.STAPPEN[stap](p.hoofd)


def stap_herstel(p):
    """De blend van de hoofdketen, met de herstellingen van samen_herstel.py erin."""
    import bpy
    import samen_herstel as X
    from scipy.spatial import cKDTree

    A_, namen, _ = A.verzamel(p.arm)
    standen = {n: R.matrices(P) for n, P in A.alle_standen(p).items()}
    d_ = p.hoofd.lees("skelet")
    hoofd = {"hoofd_" + n: R.matrices(R.maak_stand({"hoofd": v}, d_["namen"].tolist(), d_["ouder"], d_["kop"].astype(float))) for n, v in H.HOOFDSTANDEN.items()}
    star = {n: v for n, v in A_.items() if n.startswith(A.ARM) and v[2].shape[1] == 1}
    cl = namen.index("clavicle_r")
    werk = {n[len(A.ARM):]: v[:2] for n, v in star.items() if v[2][0, 0] == cl}
    arm = [(v[0], v[2], v[3]) for v in star.values() if v[2][0, 0] != cl]
    pad = np.load(p.arm.w("slangpad.npy"))
    q, _, b, g = A_["LV01_K_batterij_slang"]
    W = X.vol(b, g, len(namen))[cKDTree(q).query(pad, 24)[1]].mean(1)
    uit = {}

    def pas_aan(ph, d):
        uit["kleren"] = X.kleren(ph, d, {**standen, **hoofd}, werk, cl)
        uit["pad"], uit["gewicht"], uit["slang"] = X.slang(d, pad, W, arm, standen)

    H.HERSTEL = pas_aan
    try:
        H.stap_blend(p.hoofd)
    finally:
        H.HERSTEL = None
    bpy.ops.wm.open_mainfile(filepath=p.hoofd.blend)
    np.save(p.hoofd.w("slangpad.npy"), A.herbouw_slang(uit["pad"], uit["gewicht"]))
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=p.hoofd.blend, compress=True)
    p.cijfers(herstel={k: uit[k] for k in ("kleren", "slang")})


def stap_bewaar(p):
    shutil.copyfile(p.hoofd.blend, p.blend)
    shutil.copyfile(p.hoofd.kaart, p.kaart)
    oud, nieuw = np.loadtxt(p.doel), np.loadtxt(os.path.join(p.hoofd.uit, "doel_hals.txt"))
    ver = np.linalg.norm(oud - nieuw, axis=1) * 10
    uit = os.path.join(p.uit, "doel_hals.txt")
    if os.path.exists(uit):
        os.remove(uit)
    if ver.max() > 0:
        shutil.copyfile(os.path.join(p.hoofd.uit, "doel_hals.txt"), uit)
    c = {"regels": len(nieuw), "grootste_verschil_per_punt_mm": float(ver.max()), "bestand_gelijk": open(p.doel, "rb").read() == open(os.path.join(p.hoofd.uit, "doel_hals.txt"), "rb").read()}
    print("  doel_hals", c, flush=True)
    p.cijfers(doel_hals=c)
    if os.path.exists(p.doel + ".json"):  # de vervorming van de gladde hals (hals_glad.py)
        p.cijfers(hals_vervorming=json.load(open(p.doel + ".json")))
    else:
        from hals_glad import maten

        V = p.hoofd.lees("vorm")
        p.cijfers(vervorming_tegenover_doel_ogen=maten(V["v0"] + H.PLAATS, V["v1"], V["f"]))


# ================================================================ stap meten


def stap_meten(p, alleen=None):
    import bpy

    uit = {}
    H.stap_meten(p.hoofd)
    c = json.load(open(os.path.join(p.hoofd.uit, "cijfers.json")))
    uit["halsnaad"] = {"grootste_spleet_mm": max(v["spleet_mm"] for v in c["naad_en_standen"].values()), "per_stand": c["naad_en_standen"], "mesh": c["mesh"], "kleur": c["kleur_naad"]}
    A.stap_standen(p)  # schrijft `standen`
    A_, namen, kaart = A.verzamel(p, False)
    lijf, kop = "LV01_T_lichaam", "MH_huid"
    q, t = A_[lijf][:2]
    nieuw, kap = kaart["driehoek_in"] < 0, kaart["materiaal"] == 1
    c0 = q[t].mean(1)
    kraag = np.zeros(len(t), bool)  # de verborgen kraag is het laatste stuk dat de hoofdketen toevoegt
    kraag[np.flatnonzero(nieuw)[-len(p.hoofd.lees("rand")["kraag"]):]] = True
    if HERSTEL:  # met de omslag erbij
        kraag[:] = False
        kraag[np.load(p.hoofd.w("herstel_randen.npz"))["kraag_driehoeken"]] = True
    kraag &= c0[:, 0] < -0.06
    skelet, sc = bpy.data.objects["Armature"], bpy.context.scene
    per = {}
    for naam, P in A.alle_standen(p).items():
        D = R.matrices(P)
        W = {n: R.vervorm(A_[n][0], A_[n][2], A_[n][3], D) for n in A_}
        r = armsgat(W, A_, namen, D, t, kap, kraag, c0)
        if naam != "rust":  # staat dezelfde stand ook echt in de blend?
            skelet.animation_data.action = bpy.data.actions["ST_" + naam]
            sc.frame_set(1)
            bpy.context.view_layer.update()
            M = np.array([np.array(skelet.pose.bones[b].matrix) @ np.linalg.inv(np.array(skelet.data.bones[b].matrix_local)) for b in namen])
            r["actie_in_blend_verschil"] = float(f"{np.abs(M - D).max():.1e}")
        r["arm_in_hoofd"] = in_hoofd(W, A_, namen)
        per[naam] = r
        print("  armsgat", naam, r, flush=True)
    uit["rechterarmsgat"] = {"telling": telling(p, q, t, kap, kraag, kaart), "per_stand": per}
    # wat er van het lichaam van voor de twee ketens over is
    z = dict(np.load(p.arm.w("mesh.npz")))
    oud = kaart["punt_oud"] >= 0
    v = np.linalg.norm(q[oud] - z["co"][kaart["punt_oud"][oud]], axis=1) * 1e3
    m = v > 1e-3
    uit["bestaande_punten"] = {"over": int(oud.sum()), "verschoven": int(m.sum()), "grootste_mm": round(float(v.max()), 2), "waar_verschoven": [q[oud][m].min(0).round(3).tolist(), q[oud][m].max(0).round(3).tolist()] if m.any() else None}
    nr, _ = L.las(q)
    e, _ = L.open_randen(nr[t])
    x = np.zeros((nr.max() + 1, 3))
    x[nr] = q
    e = e[np.linalg.norm(x[e].mean(1) - A.J, axis=1) < A.REIK]
    uit["open_randen_bij_de_schouder"] = sorted((len(r) for r, _ in L.lussen(e)), reverse=True)
    if HERSTEL:
        import samen_herstel as X

        uit["zicht_op_losse_randen"] = X.zicht_op_randen(p.hoofd, A_, kaart, {n: R.matrices(P) for n, P in A.alle_standen(p).items()})
    p.cijfers(**uit)
    samenvatting(p)


def telling(p, q, t, kap, kraag, kaart):
    z, o = np.load(p.arm.w("mesh.npz")), np.load(p.arm.w("opruimen.npz"))
    vak = lambda v: (v[:, 2] > 1.45) & (np.abs(v[:, 0]) < 0.12)
    weg = o["weg"]
    blijft = np.zeros(len(z["co"]), bool)
    blijft[np.unique(z["tri"][~weg])] = True
    pw = np.setdiff1d(np.unique(z["tri"][weg]), np.flatnonzero(blijft))
    pw = pw[vak(z["co"][pw])]
    pk = np.unique(t[kap])
    pk = pk[vak(q[pk])]
    return {"vak": "z > 1,45 m en |x| < 0,12 m", "punten_weg_armketen": len(pw), "weg_van_tot": [z["co"][pw].min(0).round(3).tolist(), z["co"][pw].max(0).round(3).tolist()], "punten_van_de_kap": len(pk),
            "kap_van_tot": [q[pk].min(0).round(3).tolist(), q[pk].max(0).round(3).tolist()], "driehoeken_van_de_kraag_rechts": int(kraag.sum())}  # fmt: skip


def in_hoofd(W, A_, namen):
    """Harde delen van de arm in de huid van het hoofd (mm) en de kleinste afstand tot het hoofd."""
    from scipy.spatial import cKDTree

    kd, st = cKDTree(W["MH_huid"]), L.Straal(W["MH_huid"], A_["MH_huid"][1])
    nr = L.vlaknormaal(W["MH_huid"], A_["MH_huid"][1])
    diep, dicht = (0.0, None), (9.0, None)
    for n in A_:
        if not n.startswith(A.ARM) or namen[A_[n][2][0, 0]] == "clavicle_r":
            continue
        a = kd.query(W[n])[0]
        e = st.binnenin(W[n], nr) & (a < 0.05) if a.min() < 0.05 else np.zeros(len(a), bool)
        dicht = min(dicht, (float(a.min()), n))
        if e.any():
            diep = max(diep, (float(a[e].max()), n))
    return {"diepst_mm": round(diep[0] * 1e3, 1), "deel": diep[1], "dichtste_mm": round(dicht[0] * 1e3, 1)}


def armsgat(W, A_, namen, D, t, kap, kraag, c0):
    """Liggen hoofd en kraag onder de kap en het leer (gemeten langs de as van de schouder, in de ruimte van het sleutelbeen),
    en hoeveel mm2 kraag of binnenkant van het hoofd is er te zien uit 14 richtingen?"""
    M = np.linalg.inv(D[namen.index("clavicle_r")])
    C, OP, VOOR = A.assen()
    u, v = np.meshgrid(np.arange(-0.10, 0.10, 0.001), np.arange(-0.11, 0.10, 0.001))
    o = (A.J + u.ravel()[:, None] * VOOR + v.ravel()[:, None] * OP).astype(np.float32)
    r = np.tile(C.astype(np.float32), (len(o), 1))

    def diep(q, tt):
        z = L.Straal(q @ M[:3, :3].T + M[:3, 3], tt).scene.run(o, r, output=1)
        return np.where((z["primID"] >= 0) & (z["tfar"] < 0.2), z["tfar"], np.nan) * 1e3

    y = W["LV01_T_lichaam"]
    d = {"kap": diep(y, t[kap]), "kraag": diep(y, t[kraag]), "hoofd": diep(W["MH_huid"], A_["MH_huid"][1]), "leer": diep(W[A.ARM + "10_leren_lap"], A_[A.ARM + "10_leren_lap"][1])}
    uit = {}
    for a, b in (("hoofd", "kap"), ("hoofd", "leer"), ("kraag", "kap"), ("kraag", "leer"), ("kap", "leer")):
        ver = (d[b] - d[a])[np.isfinite(d[a]) & np.isfinite(d[b])]
        ver = ver[ver > 0.05]
        uit[f"{a}_boven_{b}"] = {"mm2": len(ver), "meest_mm": round(float(ver.max()), 1) if len(ver) else 0.0}
    # zicht, met alles erbij
    los = [n for n in A_ if n != "LV01_T_lichaam"]
    q, tt, _ = A._samen([(y, t)] + [(W[n], A_[n][1]) for n in los])
    st, nb = L.Straal(q, tt), len(t)
    start = np.cumsum([nb] + [len(A_[n][1]) for n in los])
    k = los.index("MH_huid")
    m = (D[namen.index("spine_05")] @ np.array([-0.11, 0.01, 1.46, 1]))[:3]
    draai = math.degrees(math.atan2(D[namen.index("spine_05")][1, 0], D[namen.index("spine_05")][0, 0]))
    ergst = {"kraag_te_zien_mm2": 0.0, "binnenkant_hoofd_te_zien_mm2": 0.0}
    for az in (0, -30, -60, -90, -120, -150, 180):
        for el in (-20, 35):
            z = st.zicht(m, 0.10, az + draai, 400, 400, el=el, weg_m=2.0)
            f, mm2 = z["f"].ravel(), (0.2 / 400 * 1e3) ** 2
            f = f[f >= 0]
            g = f[f < nb]
            ergst["kraag_te_zien_mm2"] = max(ergst["kraag_te_zien_mm2"], round(float(kraag[g].sum() * mm2), 1))
            g = f[(f >= start[k]) & (f < start[k + 1])]
            ergst["binnenkant_hoofd_te_zien_mm2"] = max(ergst["binnenkant_hoofd_te_zien_mm2"], round(float(((L.vlaknormaal(q, tt[g]) @ z["weg"]) < 0).sum() * mm2), 1))
    return {**uit, **ergst}


def samenvatting(p):
    c = json.load(open(os.path.join(p.uit, "cijfers.json")))
    kort = {}
    for naam, s in c["standen"].items():
        a = c["rechterarmsgat"]["per_stand"][naam]
        d = s["in_lichaam"]
        kort[naam] = {"arm_in_lichaam_mm": d.get("arm", {}).get("diepst_mm", 0), "arm_in_lichaam_delen": d.get("arm", {}).get("delen", []), "kabels_in_lichaam_mm": d.get("kabels_arm", {}).get("diepst_mm", 0),
                      "arm_in_batterij": s["in_batterij"], "arm_in_vast_werk": s["in_vast_werk"], "arm_in_hoofd_mm": a["arm_in_hoofd"]["diepst_mm"],
                      "binnenkant_te_zien_mm2": s["zicht_in_lijf_mm2"], "huid_voor_lap_mm2": s["huid_voor_lap"]["mm2"], "kraag_te_zien_mm2": a["kraag_te_zien_mm2"],
                      "slang_rek_midden": s["slang"]["rek_midden"], "slang_rek_99": s["slang"]["sterkste_rek_99"], "metaal_rek_min_max": [min(v[0] for v in s["rek_slangmetaal_min_max"].values()), max(v[1] for v in s["rek_slangmetaal_min_max"].values())],
                      "slang_in_arm_randen": s["slang"]["snijdt_arm"]}  # fmt: skip
        print("  ", naam, json.dumps(kort[naam], ensure_ascii=False), flush=True)
    json.dump({"samenvatting": kort, **{k: v for k, v in c.items() if k != "samenvatting"}}, open(os.path.join(p.uit, "cijfers.json"), "w"), indent=1, ensure_ascii=False)


# ================================================================ stap beelden

REF = "/mnt/project-files/personage-lv01/referenties-zonder-schort/"
REF_SCHORT = "/mnt/project-files/personage-lv01/referenties-met-schort/"  # driekwart bestaat alleen hier


def _ref(naam, b, h):
    """Referentie in een vak: de figuur vult het vak zoals in de opnames (1,86 m hoog)."""
    from PIL import Image

    im = Image.open((REF if os.path.exists(REF + naam + ".png") else REF_SCHORT) + naam + ".png").convert("RGB")
    groot = Image.new("RGB", (im.width * 3, im.height * 3), im.getpixel((3, 3)))  # ruimte rondom, tegen zwarte randen
    groot.paste(im, (im.width, im.height))
    im = groot
    a = np.asarray(im).astype(int)
    m = a.min(2) < 215
    y = np.flatnonzero(m.sum(1) > 6)
    x = np.flatnonzero(m[y[0] : y[0] + (y[-1] - y[0]) // 3].sum(0) > 20)
    top, onder, mid = y[0], y[-1], (x[0] + x[-1]) / 2
    hoog = (onder - top) * 1.90 / 1.80
    br, y0 = hoog * b / h, top - (onder - top) * 0.05
    return np.asarray(im.crop((int(mid - br / 2), int(y0), int(mid + br / 2), int(y0 + hoog))).resize((b, h), Image.LANCZOS)) / 255.0


def stap_beelden(p, wat=("rust", "standen", "schouder", "hals", "armsgat")):
    import bpy

    sc, neem, _, skelet = A.opstelling(p)
    alle = A.alle_standen(p)
    bewaar = lambda rijen, titels, naam: A.paneel(rijen, titels, os.path.join(p.beelden, naam + ".jpg"))
    plek = lambda P, bot, q: (P.D(bot) @ np.array([*q, 1.0]))[:3]
    draai = lambda P, bot="spine_05": math.degrees(math.atan2(P.D(bot)[1, 0], P.D(bot)[0, 0]))
    if "rust" in wat:
        A.zet_stand(sc, skelet, "rust")
        sc.cycles.samples = 24
        b, h = 760, 1000
        kant = (("Front", 0, "voren"), ("Right-Front", -45, "driekwart"), ("Right", -90, "opzij"), ("Back", 180, "achter"))
        bewaar([[neem((0, 0, 0.92), 0.95, az, 2, True, b, h) for _, az, _ in kant], [_ref(n, b, h) for n, _, _ in kant]],
               [["nu, " + k for _, _, k in kant], ["referentie " + k + ("" if os.path.exists(REF + n + ".png") else " (met schort)") for n, _, k in kant]], "rust_naast_referentie")  # fmt: skip
        sc.cycles.samples = 8
    if "standen" in wat:
        for deel, namen in enumerate((list(alle)[:7], list(alle)[7:])):
            rijen, titels = [[], []], [[], []]
            for naam in namen:
                A.zet_stand(sc, skelet, naam)
                m = plek(alle[naam], "pelvis", (0, 0, 0.98))
                top = 2.25 if naam in ("armen_omhoog", "arm_vooruit_140") else 1.95
                for r, az in enumerate((-35, -145)):
                    rijen[r].append(neem((m[0], m[1], top / 2 - 0.05), top / 2 + 0.02, az, 4, True, 440, 560))
                    titels[r].append(naam)
            bewaar(rijen, titels, f"standen_{deel + 1}")
    if "schouder" in wat:
        rijen, titels = [], []
        for naam in ("rust", "armen_omhoog", "voorover_draai", "uitval", "stoot_links"):
            A.zet_stand(sc, skelet, naam)
            m, w = plek(alle[naam], "spine_05", (-0.14, 0.01, 1.42)), draai(alle[naam])
            rijen.append([neem(m, 0.19, az + w, el, True, 560, 560) for az, el in ((-20, 5), (-75, 0), (-90, -40), (-150, 10))])
            titels.append([f"{naam}, {t}" for t in ("voor", "opzij", "van onder in de oksel", "achter")])
        bewaar(rijen, titels, "schouder_dichtbij")
    if "hals" in wat:
        A.zet_stand(sc, skelet, "rust")
        haar = bpy.data.objects["LV01_T_haar_voorlopig"]
        haar.hide_render = True
        rijen = [[neem((0, -0.02, 1.52), 0.13, az, 18, True, 560, 460) for az in r] for r in ((0, 45, 90, 135), (180, -135, -90, -45))]
        haar.hide_render = False
        titels = [[f"rust zonder haar, {az} graden" for az in r] for r in ((0, 45, 90, 135), (180, -135, -90, -45))]
        for namen in (("armen_omhoog", "stoot_links", "voorover_draai", "uitval"),):
            rij = []
            for naam in namen:
                A.zet_stand(sc, skelet, naam)
                rij.append(neem(plek(alle[naam], "spine_05", (0, -0.05, 1.50)), 0.17, draai(alle[naam]) - 10, 12, True, 560, 460))
            rijen.append(rij)
            titels.append(list(namen))
        bewaar(rijen, titels, "hals_rondom")
    if "armsgat" in wat:
        rijen, titels = [], []
        for naam in ("rust", "armen_omhoog", "uitval"):
            A.zet_stand(sc, skelet, naam)
            m, w = plek(alle[naam], "spine_05", (-0.105, 0.0, 1.475)), draai(alle[naam])
            rijen.append([neem(m, 0.075, az + w, el, True, 560, 560) for az, el in ((-20, 25), (-60, 65), (-140, 35), (175, 15))])
            titels.append([f"{naam}, {t}" for t in ("voor", "van boven", "schuin achter", "achter")])
        A.zet_stand(sc, skelet, "rust")
        dicht = [o for o in bpy.data.objects if o.name.startswith(A.ARM)]
        for o in dicht:
            o.hide_render = True
        rijen.append([neem((-0.105, 0.0, 1.46), 0.10, az, el, True, 560, 560) for az, el in ((-45, 20), (-90, 15), (-90, 60), (-140, 25))])
        titels.append(["rust zonder arm, " + t for t in ("schuin voor", "opzij", "van boven", "schuin achter")])
        for o in dicht:
            o.hide_render = False
        bewaar(rijen, titels, "armsgat_dichtbij")


def stap_naast(p, wat):
    """beelden/hoofd_v1_naast_v2.jpg: links de andere blend, rechts deze. De tweede helft is alleen vorm en normal map, in grijs."""
    import types

    import bpy

    kijk = (("gezicht voor", (0, -0.03, 1.635), 0.135, 0, 2, 700, 860), ("driekwart", (0, -0.03, 1.635), 0.135, 40, 2, 700, 860), ("mond dichtbij", (0.0, -0.10, 1.607), 0.042, 0, 0, 700, 520),
            ("linkeroog dichtbij", (0.034, -0.09, 1.677), 0.030, 10, 0, 700, 520), ("hals schuin", (0.01, -0.03, 1.525), 0.090, 35, 8, 700, 620))  # fmt: skip
    beeld = {}
    for k, blend in enumerate((os.path.abspath(wat[0]), p.blend)):
        sc, neem, _, skelet = A.opstelling(types.SimpleNamespace(blend=blend, werk=p.werk, beelden=p.beelden))
        A.zet_stand(sc, skelet, "rust")
        bpy.data.objects["LV01_T_haar_voorlopig"].hide_render = True
        sc.cycles.samples, sc.render.threads = 32, 4
        for grijs in (False, True):
            if grijs:
                for n in ("MH_huid", "LV01_T_lichaam"):
                    for m in bpy.data.objects[n].data.materials:
                        b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"]
                        for lk in list(b.links):
                            m.node_tree.links.remove(lk)
                        b.default_value = (0.36, 0.36, 0.36, 1)
            for naam, m, half, az, el, b, h in kijk:
                beeld[k, grijs, naam] = neem(m, half, az, el, True, b, h)
    from PIL import Image

    rijen, titels = [], []
    namen = [os.path.splitext(os.path.basename(q))[0] for q in (wat[0], p.blend)]
    for v in kijk:
        rijen.append([beeld[k, g, v[0]] for g in (False, True) for k in (0, 1)])
        titels.append([f"{v[0]}, {namen[k]}" + (", grijs met normal map" if g else "") for g in (False, True) for k in (0, 1)])
    # rijen met een verschillende hoogte: per rij een paneel, dan onder elkaar
    delen = []
    for i, (rij, t) in enumerate(zip(rijen, titels)):
        pad = os.path.join(p.werk, f"naast_{i}.png")
        A.paneel([rij], [t], pad)
        delen.append(Image.open(pad))
    blad = Image.new("RGB", (max(d.width for d in delen), sum(d.height for d in delen)), (28, 28, 28))
    y = 0
    for d in delen:
        blad.paste(d, (0, y))
        y += d.height
    kort = [n.replace("personage_", "") for n in namen]
    blad.save(os.path.join(p.beelden, "hoofd_%s_naast_%s.jpg" % tuple(kort)), quality=92)


def stap_naast_herstel(p, wat):
    """slang_, kleren_ en nek_achter_<oud>_naast_<nieuw>.jpg: elke rij oud naast nieuw, zelfde camera en licht."""
    import types

    import bpy

    alle = A.alle_standen(p)
    # stand, plek in rust, bot dat die plek volgt, halve breedte, hoek, helling, zonder haar
    blad = {
        "slang": [(n, (-0.150, -0.02, 1.225), "spine_03", 0.115, az, el, False) for n in ("ontspannen", "op_de_tenen", "arm_langs_dij", "rust", "armen_omhoog") for az, el in ((-25, 4), (-80, 4))],
        "kleren": [("uitval", (-0.047, -0.053, 1.467), "spine_05", 0.045, -15, 15, True), ("stoot_links", (-0.058, -0.018, 1.501), "spine_05", 0.045, -40, 30, True), ("armen_omhoog", (-0.051, -0.045, 1.478), "spine_05", 0.045, -15, 20, True),
                   ("armen_omhoog", (-0.052, 0.062, 1.533), "spine_05", 0.045, -170, 25, True), ("hurkzit", (0.084, 0.021, 1.540), "spine_05", 0.045, 60, 35, True), ("rust", (-0.050, -0.040, 1.478), "spine_05", 0.045, -15, 20, True)],
        "nek_achter": [("rust", (0.0, 0.07, 1.52), "spine_05", h, 180, el, True) for h, el in ((0.10, 12), (0.045, 10), (0.045, 50))] + [(n, (0.0, 0.07, 1.52), "spine_05", 0.10, 180, 12, True) for n in ("hurkzit", "stoot_links")],
    }  # fmt: skip
    beeld = {}
    for k, blend in enumerate((os.path.abspath(wat[0]), p.blend)):
        sc, neem, _, skelet = A.opstelling(types.SimpleNamespace(blend=blend, werk=p.werk, beelden=p.beelden))
        sc.cycles.samples, sc.render.threads = 24, 4
        for naam, rijen in blad.items():
            for i, (stand, q, bot, half, az, el, kaal) in enumerate(rijen):
                A.zet_stand(sc, skelet, stand)
                bpy.data.objects["LV01_T_haar_voorlopig"].hide_render = kaal
                D = alle[stand].D(bot)
                beeld[naam, i, k] = neem((D @ np.array([*q, 1.0]))[:3], half, az + math.degrees(math.atan2(D[1, 0], D[0, 0])), el, True, 620, 620)
    kort = [os.path.splitext(os.path.basename(q))[0].replace("personage_", "") for q in (wat[0], p.blend)]
    for naam, rijen in blad.items():
        cellen = [(beeld[naam, i, k], f"{kort[k]}: {v[0]}, hoek {v[4]}, helling {v[5]}") for i, v in enumerate(rijen) for k in (0, 1)]
        rij = [cellen[i : i + 4] for i in range(0, len(cellen), 4)]
        A.paneel([[c[0] for c in r_] for r_ in rij], [[c[1] for c in r_] for r_ in rij], os.path.join(p.beelden, "%s_%s_naast_%s.jpg" % (naam, *kort)))


STAPPEN = {"arm": stap_arm, "hoofd": stap_hoofd, "bewaar": stap_bewaar, "meten": stap_meten, "beelden": stap_beelden, "naast": stap_naast, "naast_herstel": stap_naast_herstel}


def main(argv):
    global HERSTEL
    argv, naam = list(argv), "personage_v1"
    if "--herstel" in argv:
        argv.remove("--herstel")
        HERSTEL = True
    for optie in ("--kaarten", "--naam"):
        if optie in argv:
            i = argv.index(optie)
            waarde = argv[i + 1]
            del argv[i : i + 2]
            if optie == "--naam":
                naam = waarde
            else:
                H.KAARTEN = os.path.abspath(waarde)
                assert all(os.path.exists(os.path.join(H.KAARTEN, k + ".png")) for k in ("kleur", "normal")), H.KAARTEN
    p = Paden(*argv[:5], naam)
    for stap in argv[5:] or [k for k in STAPPEN if not k.startswith("naast")]:
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))


if __name__ == "__main__":
    main(sys.argv[1:])
