"""LV01: correctievormen voor de knieën en de heupplooien. Diep buigen drukt de broek niet meer plat en steekt het been niet meer door zichzelf.

Eén run vanuit een lege werkmap maakt alles (bpy 5.x, alleen Cycles op de CPU, ongeveer twee uur op vier kernen):

    python correctie.py <personage_hand_v3.blend> <uitmap> [--werk <map>] [--naam personage_correctie_v1] [--kopie <map>] [stappen]

De bron wordt alleen gelezen. Zonder stappen draaien ze allemaal, in deze volgorde:

    haal       leest wat nodig is uit de blend naar de werkmap, met een afdruk van alles wat gelijk moet blijven
    nulmeting  meet knieën, heupen en linkerschouder in elke ST_-stand en onderweg, zonder vormen, met Manny ernaast
    vlees      buigt per vorm een veerkrachtig blok mee van rust naar de diepe standen (vlees:NAAM,NAAM voor een deel)
    vorm       maakt daar één verschuiving in rust van die al die standen dient (vorm:NAAM,NAAM voor een deel)
    bouw       zet de vormen en hun drivers in een nieuwe blend
    meten      leest die blend terug: wat is er veranderd, volgen de drivers de regel, en de maten van de nulmeting met de vormen aan
    raakt      de schort, de batterij en de zakken op de dij, zonder en met de vormen; alleen gemeld
    beelden    de bladen; één blad kan met beelden:knie, heup of standen
    bewaar     de blend in de uitmap, en met --kopie alles naar die map, teruggelezen op controlesom (beelden op hun beeldpunten)

DE VORMEN. Vier shape keys op LV01_T_lichaam: LV01_K_knie_l, LV01_K_knie_r, LV01_K_heup_l en LV01_K_heup_r. De linkerschouder krijgt er
geen: daar was de nulmeting goed (zie "geen_vorm" in cijfers.json).

DE REGELS, volledig. Elke vorm hangt aan één bot:

    buiging = 2 * atan2(s * q.z, q.w) in graden, q = lokale draaiing van het bot tegenover zijn ruststand, met w >= 0
    waarde  = clamp((buiging - a) / b, 0, 1)

    vorm              bot       s     a     b    waarde in ST_hurkzit
    LV01_K_knie_l     calf_l    -1    30    86   1
    LV01_K_knie_r     calf_r    -1    30    86   1
    LV01_K_heup_l     thigh_l   +1    30    72   1 (101,8 graden)
    LV01_K_heup_r     thigh_r   +1    30    72   1 (101,8 graden)

De as is nagekeken op de standen zelf: bij een knie draait buigen om de min z-as van calf, bij een heup om de plus z-as van thigh. Dijen die
naar achteren gaan, geven een negatieve buiging en dus waarde 0. In rust staat alles op 0.

IN UNREAL worden het vier morph targets met dezelfde namen. De drivers gaan niet mee met de export: reken de waarde in Control Rig of in de
AnimGraph uit de lokale draaiing van dat ene bot, met de referentiehouding links: inverse(referentie) * nu. Zet ze op een curve met de naam
van de vorm. Blender en Unreal hebben een andere draairichting; kijk het teken s na met een hurkzit, daar horen alle vier de waarden op of
vlak bij 1 te staan.

HOE. Het lichaam vervormt lineair (gewogen botmatrices). Een vorm is een verschuiving u in rust, dus in een stand komt er w * M * u bij, met
M het gewogen gemiddelde van de botdraaiingen. De stap vlees vult het been met viervlakken van 10 mm (Vlees), laat de uiteinden en de botten
het skelet volgen en zoekt ertussen de stand met de minste vervorming die nergens door zichzelf gaat. Aan de voorkant en opzij van de knie
komt er inhoud bij (zwel), zodat de streek haar volume houdt als de knieholte dichtgaat. De huid beweegt glad mee met het blok, dus naden,
zakken en plooien van de stof blijven zoals ze waren. De stap vorm zoekt de ene u die in alle standen het dichtst bij het vlees komt, en
duwt daarna op een fijnere huid weg wat nog in ander weefsel steekt. Aan de rand loopt de vorm uit naar nul.

DE MATEN. Volume: van de vlakken in de streek, tegenover rust. Twee stukken die in elkaar steken tellen dubbel, dus een vorm die ze uit elkaar
haalt kan het getal laten zakken zonder dat het been dunner wordt. Doordringing: een punt telt als bedekt als de plek vlak buiten zijn huid nog
in het lichaam ligt (windingsgetal); de diepte is de kleinste van de dikte van de overlap en de afstand tot de open huid. Wat in rust al
onder een andere laag ligt, telt niet mee.
"""
import json
import math
import os
import sys

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HIER)
import hand_batterij as H  # noqa: E402
import lichaam_batterij as L  # noqa: E402
import lichaam_rig as R  # noqa: E402

E, glad, LIJF = L.eenheid, R.glad, H.LIJF
VUIST = H.VORM  # de vorm die er al was


class Paden(H.Paden):
    def __init__(self, bron, uit, werk=None, naam="personage_correctie_v1"):
        super().__init__(bron, uit, werk, naam)
        self.kopie = None


# ================================================================ standen en streken

ONDERWEG = ("ST_hurkzit", "ST_hoge_trap", "ST_uitval", "ST_armen_omhoog")
DEELS = (0.25, 0.50, 0.75)
ARM = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
# Streek = een stuk van het lichaam in rust. been: deel van de lengte langs dij (0..1) en scheen (1..2); doos: grenzen in m; bol: om een bot.
STREKEN = {
    "knie_l": {"been": "l", "van": 0.75, "tot": 1.25},
    "knie_r": {"been": "r", "van": 0.75, "tot": 1.25},
    "heup_l": {"doos": ((0.0, 0.30), (-0.30, 0.30), (0.76, 1.04))},
    "heup_r": {"doos": ((-0.30, 0.0), (-0.30, 0.30), (0.76, 1.04))},
    "schouder_l": {"bol": "upperarm_l", "straal": 0.125},
}


def draaibuiging(basis, as_="z"):
    """Draaiing om één as van het bot in graden tegenover rust: 2 * atan2(q.as, q.w), met w niet negatief."""
    from mathutils import Matrix

    q = Matrix(basis).to_quaternion()
    if q.w < 0:
        q.negate()
    return math.degrees(2 * math.atan2(getattr(q, as_), q.w))


class Skelet:
    def __init__(self, p):
        s = p.lees("skelet")
        self.namen, self.M0, self.ouder, self.basis = s["namen"].tolist(), s["M0"], s["ouder"], s["basis"]
        self.standen = s["standen"].tolist()
        self.B = self.namen.index

    def kop(self, bot, D=None):
        i = self.B(bot)
        return self.M0[i, :3, 3] if D is None else (D[i] @ self.M0[i])[:3, 3]

    def houding(self, stand, deel=1.0, spiegel=False):
        """Lokale draaiing en verschuiving per bot, een deel van de weg van rust naar de stand (elk bot zijn eigen slerp)."""
        from mathutils import Matrix, Quaternion

        uit = np.tile(np.eye(4), (len(self.namen), 1, 1))
        if stand is not None:
            for j, B in enumerate(self.basis[self.standen.index(stand)]):
                l_, q, _ = Matrix(B).decompose()
                uit[j] = np.array(Matrix.Translation(l_ * deel) @ Quaternion().slerp(q, deel).to_matrix().to_4x4())
        return uit

    def matrices(self, basis):
        """Vervormingsmatrix per bot. De twee batterijbotten doen hier niet mee: niets in de streken hangt eraan."""
        D = np.zeros((len(self.namen), 4, 4))
        for j in range(len(self.namen)):
            D[j] = (D[self.ouder[j]] if self.ouder[j] >= 0 else np.eye(4)) @ self.M0[j] @ basis[j] @ np.linalg.inv(self.M0[j])
        return D


class Net:
    """Het lichaam (of een deel ervan) met gewichten, en de maten waarmee deze ronde meet."""

    def __init__(self, v, f, bot, gew, sk, zonder_armen=True):
        namen = sk.namen
        arm = (np.array([any(q in n for q in ARM) for n in namen])[bot] * gew).sum(1)
        # punten op dezelfde plek (UV-naden) worden één punt; orig = hun eerste nummer in het lichaam
        nummer, self.orig = R.las(v.astype(np.float32))
        f = nummer[f]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        v, bot, gew, arm, self.sk = v[self.orig], bot[self.orig], gew[self.orig], arm[self.orig], sk
        if zonder_armen:
            ff = f[(arm < 0.3)[f].all(1)]
            u, i = np.unique(ff, return_inverse=True)
            v, bot, gew, f, self.orig = v[u], bot[u], gew[u], i.reshape(-1, 3), self.orig[u]
        self.v, self.f, self.bot, self.gew = v.astype(float), f, bot.astype(int), gew
        som = lambda w: (np.array([any(q in n for q in w) for n in namen])[self.bot] * self.gew).sum(1)
        self.zijde = {k: som((f"thigh_{k}", f"thigh_twist_01_{k}", f"thigh_twist_02_{k}", f"calf_{k}", f"calf_twist_01_{k}", f"calf_twist_02_{k}", f"foot_{k}", f"ball_{k}")) for k in "lr"}

    def langs_been(self, k):
        """0 = heup, 1 = knie, 2 = enkel, gemeten langs de botten in rust."""
        a, b, c = (self.sk.kop(n + "_" + k) for n in ("thigh", "calf", "foot"))
        t1, t2 = ((self.v - q) @ (r - q) / ((r - q) @ (r - q)) for q, r in ((a, b), (b, c)))
        return np.where(t1 < 1, t1, 1 + np.maximum(t2, 0))

    def streek(self, naam, ruimer=0.0):
        s = STREKEN[naam]
        if "been" in s:
            k = s["been"]
            t = self.langs_been(k)
            extra = ruimer / 0.42
            return (self.zijde[k] > 0.5) & (t > s["van"] - extra) & (t < s["tot"] + extra) & (self.v[:, 0] * (1 if k == "l" else -1) > 0)
        if "doos" in s:
            return np.all([(self.v[:, i] >= a - ruimer) & (self.v[:, i] <= b + ruimer) for i, (a, b) in enumerate(s["doos"])], 0)
        return np.linalg.norm(self.v - self.sk.kop(s["bol"]), axis=1) < s["straal"] + ruimer

    def pose(self, D, u=None):
        return R.vervorm(self.v if u is None else self.v + u, self.bot, self.gew, D)


def windingen(st, nr, q, richtingen=3):
    """Hoe vaak ligt een punt in het lichaam? Telt langs een straal elk vlak dat hij verlaat (+1) of ingaat (-1). 0 = buiten."""
    RICHT = [(0.37, -0.35), (2.77, 0.10), (5.17, -0.15), (7.57, 0.30), (9.97, -0.05)]

    def tel(q, wie):
        uit = np.zeros((len(wie), len(q)), np.int16)
        for r, i in enumerate(wie):
            a, z = RICHT[i]
            c = E(np.array([math.cos(a), math.sin(a), z]))
            o, leef = q.astype(np.float64).copy(), np.arange(len(q))
            for _ in range(60):
                k = st.scene.run(o[leef].astype(np.float32), np.tile(c.astype(np.float32), (len(leef), 1)), output=1)
                F = k["primID"].astype(int)
                m = F >= 0
                leef, F, t = leef[m], F[m], k["tfar"][m]
                if not len(leef):
                    break
                uit[r, leef] += np.where(nr[F] @ c > 0, 1, -1).astype(np.int16)
                o[leef] += c * (t + 2e-5)[:, None]
        return uit

    a = tel(q, (0, 1, 2))
    w = np.median(a, 0)
    twijfel = np.flatnonzero((a != a[0]).any(0))
    if len(twijfel):
        w[twijfel] = np.median(np.vstack([a[:, twijfel], tel(q[twijfel], (3, 4))]), 0)
    return w


def uitgang(st, nr, q, n, w, ver=0.3):
    """Afstand van een bedekt punt, vanaf zijn huid naar binnen, tot de huid van het andere stuk waar het in steekt: de dikte van de overlap."""
    n = -n
    o, t, stand, leef = q + n * 2e-4, np.full(len(q), 2e-4), w.astype(int).copy(), np.arange(len(q))
    uit = np.full(len(q), np.inf)
    for _ in range(12):
        k = st.scene.run(o[leef].astype(np.float32), n[leef].astype(np.float32), output=1)
        F, d = k["primID"].astype(int), k["tfar"]
        m = F >= 0
        leef, F, d = leef[m], F[m], d[m]
        if not len(leef):
            break
        stand[leef] -= np.where((nr[F] * n[leef]).sum(1) > 0, 1, -1)
        t[leef] += d + 2e-5
        o[leef] += n[leef] * (d + 2e-5)[:, None]
        klaar = stand[leef] == 0
        uit[leef[klaar]] = t[leef[klaar]]
        leef = leef[~klaar & (t[leef] < ver)]
        if not len(leef):
            break
    return uit


def doordringing(x, f, k, bij, st=None):
    """Per punt k: hoe diep steekt het in een ander stuk lichaam? Een punt is bedekt als de plek vlak buiten zijn eigen huid nog in het
    lichaam ligt. De diepte is dan de kleinste van twee: de dikte van de overlap langs zijn eigen normaal, en de afstand tot het dichtste
    punt dat wel aan de buitenkant ligt (gezocht in k en `bij`)."""
    from scipy.spatial import cKDTree

    st, nr, n = st or L.Straal(x, f), L.vlaknormaal(x, f), L.puntnormaal(x, f)
    alle = np.unique(np.concatenate([k, bij]))
    w = windingen(st, nr, x[alle] + n[alle] * 2e-4)
    vrij, dicht = alle[w == 0], np.isin(k, alle[w != 0])
    d = np.zeros(len(k))
    if dicht.any() and len(vrij):
        q = k[dicht]
        a, i = cKDTree(x[vrij]).query(x[q], workers=-1)
        vlak = np.abs(((x[q] - x[vrij[i]]) * n[vrij[i]]).sum(1))
        a = np.where(a < 0.004, np.minimum(vlak, a), a)
        d[dicht] = np.minimum(a, uitgang(st, nr, x[q], n[q], w[np.searchsorted(alle, q)]))
    return d


def beenmaat(net, x, D, k):
    """Van opzij, langs de as van de knie: de kleinste dikte door het kniegewricht (waaier van 60 graden rond de deellijn) en hoever de
    knieschijf voor het gewricht staat, in mm."""
    t = net.langs_been(k)
    m = (net.zijde[k] > 0.5) & (t > 0.55) & (t < 1.45)
    ff = net.f[m[net.f].all(1)]
    sk = net.sk
    H_, K, A = (sk.kop(n + "_" + k, D) for n in ("thigh", "calf", "foot"))
    i = sk.B("calf_" + k)
    as_ = E((D[i] @ sk.M0[i])[:3, 2])  # draaias van de knie
    a, b = (E(q - (q @ as_) * as_) for q in (E(K - H_), E(A - K)))
    voor = E(np.cross(as_, a) + np.cross(as_, b))
    neus = E(D[i][:3, :3] @ np.array([0, -1.0, 0]))
    voor = voor if voor @ neus > 0 else -voor
    langs = np.cross(as_, voor)
    st = L.Straal(x, ff)
    r = np.arange(0, 0.26, 0.0005)
    lengte = []
    for h in np.radians(np.arange(-30, 31, 5)):
        rij = []
        for teken in (1, -1):
            c = teken * (math.cos(h) * voor + math.sin(h) * langs)
            o = K + r[:, None] * c - as_ * 0.6
            raak = st.scene.run(o.astype(np.float32), np.tile(as_.astype(np.float32), (len(r), 1)), output=1)["primID"] >= 0
            rij.append(r[np.argmin(np.r_[raak, False])] if not raak.all() else r[-1])
        lengte.append(rij)
    lengte = np.array(lengte) * 1e3
    return {"dikte_mm": float(lengte.sum(1).min()), "voor_het_gewricht_mm": float(lengte[:, 0].min()), "achter_het_gewricht_mm": float(lengte[:, 1].min())}


class Meter:
    """Meet per stand volume, doordringing en beendikte van de streken, met of zonder vormen."""

    def __init__(self, p, sk, fijn=2):
        d = p.lees("lijf")
        self.sk = sk
        self.netten = {"benen": Net(d["v"], d["f"], d["bot"], d["gew"], sk), "alles": Net(d["v"], d["f"], d["bot"], d["gew"], sk, False)}
        self.pt = {}
        for s in STREKEN:
            n = self.net(s)
            m = n.streek(s)
            k, om = np.flatnonzero(m), np.flatnonzero(n.streek(s, 0.08) & ~m)
            k, om = k[:: max(1, len(k) // 45000)], om[:: max(1, len(om) // 25000)]
            k = k[doordringing(n.v, n.f, k, om) < 5e-4]  # wat in rust al onder een andere laag ligt, telt niet mee
            self.pt[s] = k, om, n.f[m[n.f].all(1)]
        self.rust = {}

    def net(self, s):
        return self.netten["alles" if s.startswith("schouder") else "benen"]

    def meet(self, D, streken=STREKEN, u=None):
        """u = verschuiving in rust per punt van het hele lichaam."""
        uit, x, st = {}, {}, {}
        for s in streken:
            n = self.net(s)
            if id(n) not in x:
                x[id(n)] = n.pose(D, None if u is None else u[n.orig])
                st[id(n)] = L.Straal(x[id(n)], n.f)
            q = x[id(n)]
            k, om, g = self.pt[s]
            if s not in self.rust:
                self.rust[s] = R.volume(n.v, g)
            w = doordringing(q, n.f, k, om, st[id(n)])
            uit[s] = {"volume": R.volume(q, g) / self.rust[s], "diepst_mm": w.max() * 1e3, "deel_dieper_dan_2_mm_%": (w > 0.002).mean() * 100}
            if s.startswith("knie"):
                uit[s] |= beenmaat(n, q, D, s[-1])
        return uit


def stap_haal(p):
    """Alles wat nodig is uit de blend, met een afdruk van alle objecten, botten, acties, vormen en drivers."""
    H.stap_haal(p)
    json.dump(vormafdruk(), open(p.w("voor_vormen.json"), "w"))


def vormafdruk():
    """Controlesom van elke shape key en de tekst van elke driver."""
    import hashlib

    import bpy

    uit = {"vormen": {}, "drivers": {}}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks:
                a = np.empty(len(k.data) * 3, np.float32)
                k.data.foreach_get("co", a)
                uit["vormen"][o.name + "/" + k.name] = [hashlib.sha1(a.tobytes()).hexdigest(), k.slider_min, k.slider_max, k.mute, k.relative_key.name, k.vertex_group]
    for soort in ("objects", "shape_keys", "armatures", "meshes", "materials"):
        for q in getattr(bpy.data, soort):
            for c in q.animation_data.drivers if q.animation_data else ():
                v = [(w.name, w.type, [(t.id.name if t.id else "", t.bone_target, t.transform_type, t.transform_space, t.rotation_mode) for t in w.targets]) for w in c.driver.variables]
                uit["drivers"][f"{soort}/{q.name}/{c.data_path}/{c.array_index}"] = [c.driver.type, c.driver.expression, v]
    return json.loads(json.dumps(uit))


def manny(p, sk):
    """Dezelfde maten op Manny's eigen mesh, voor zover die ze kan geven: volume en beendikte."""
    m = p.lees("manny")
    n = Net(m["v"], m["f"], m["bot"], m["gew"], sk, False)
    stuk = {s: n.f[n.streek(s)[n.f].all(1)] for s in STREKEN}
    rust = {s: R.volume(n.v, g) for s, g in stuk.items()}

    def meet(D):
        x = n.pose(D)
        return {s: {"volume": R.volume(x, g) / rust[s]} | (beenmaat(n, x, D, s[-1]) if s.startswith("knie") else {}) for s, g in stuk.items()}

    return meet


def wijk(y, f, kant=None, vlak=None, speling=5e-4):
    """Waar een huid (y, f) door zichzelf steekt: per punt de weg naar buiten, en welke punten bedekt zijn.
    kant = +1/-1 voor huid aan weerskanten van de grote plooi (0 = hoort er niet bij), vlak = (punt, normaal) van het vlak waarin de twee
    kanten elkaar horen te raken. In de plooi wijkt huid tot dat vlak; elders naar het dichtste punt dat aan de buitenkant ligt."""
    from scipy.spatial import cKDTree

    yd, fd = H.dicht(y, f)
    n = L.puntnormaal(yd, fd)[: len(y)]
    st, nr = L.Straal(yd, fd), L.vlaknormaal(yd, fd)
    w = windingen(st, nr, y + n * speling)
    vrij, k = np.flatnonzero(w == 0), np.flatnonzero(w != 0)
    u = np.zeros_like(y)
    if len(k):
        a, i = cKDTree(y[vrij]).query(y[k], workers=-1)
        u[k] = y[vrij[i]] - y[k]
        uitw = uitgang(st, nr, y[k], n[k], w[k])
        m = uitw < a  # dwars op de huid is de kortste weg: beide kanten wijken de helft
        u[k[m]] = -0.5 * uitw[m, None] * n[k[m]]
        a = np.minimum(a, uitw)
        if vlak is not None:
            s = ((y[k] - vlak[0]) @ vlak[1]) * kant[k]  # negatief: aan de verkeerde kant van het vlak
            fout, goed = (kant[k] != 0) & (s < 0), (kant[k] != 0) & (s >= 0)
            u[k[fout & (a > 0.003)]] = ((-s * kant[k])[:, None] * vlak[1])[fout & (a > 0.003)]
            if fout.any() and goed.any():  # huid aan de goede kant blijft liggen zolang de overkant er nog doorheen steekt
                b, _ = cKDTree(y[k[fout & (s < -0.001)]] if (s < -0.001).any() else np.full((1, 3), 9.0)).query(y[k[goed]], workers=-1)
                u[k[goed][b < 0.015]] = 0
    return u, w != 0


def meetstanden(sk):
    """Naam, stand en deel van alles wat gemeten wordt."""
    uit = [("rust", None, 1.0)] + [(a, a, 1.0) for a in sk.standen]
    return uit + [(f"{a} {int(g * 100)} %", a, g) for a in ONDERWEG for g in DEELS]


def stap_nulmeting(p):
    sk = Skelet(p)
    m, my, uit = Meter(p, sk), manny(p, sk), {}
    for naam, a, g in meetstanden(sk):
        b = sk.houding(a, g)
        D = sk.matrices(b)
        r, my_ = m.meet(D), my(D)
        for s in r:
            r[s]["manny"] = my_[s]
        uit[naam] = H.netjes(r)
        print("  ", naam, {s: (q["volume"], q["manny"]["volume"], q["diepst_mm"], q["deel_dieper_dan_2_mm_%"], q.get("dikte_mm"), q["manny"].get("dikte_mm"), q.get("voor_het_gewricht_mm"), q["manny"].get("voor_het_gewricht_mm")) for s, q in uit[naam].items()}, flush=True)
    p.cijfers(nulmeting=uit)


# ================================================================ het vlees: een veerkrachtig blok onder de huid


class Vlees:
    """Een stuk lichaam als veerkrachtig blok van viervlakken in rust. In een stand volgen de uiteinden en de botten het skelet; ertussen
    zoekt het blok de vorm die het minst vervormt, zijn inhoud houdt en nergens door zichzelf gaat. De huid ligt erin ingebed: ze beweegt
    glad mee, dus plooien en naden blijven zoals ze waren. (Projective Dynamics met vaste matrix.)"""

    CEL = 0.010

    def __init__(self, net, huid, anker, kern=(), plooi=None, inhoud=3.0, proxy=0.006):
        """huid = punten van het net die meedoen; anker(X) = hoe vast elke knoop aan zijn gewone (gewogen) stand zit, 0 tot 1;
        kern = [(masker(X), matrix(D))]: knopen die star met een bot meegaan."""
        from scipy.sparse import coo_matrix, csr_matrix, diags
        from scipy.sparse.linalg import splu
        from scipy.spatial import cKDTree

        self.net, self.huid, h = net, huid, self.CEL
        v = net.v
        q = v[huid]
        g = net.f[np.isin(net.f, huid).all(1)]
        nr = np.full(len(v), -1)
        nr[huid] = np.arange(len(huid))
        self.f = nr[g]  # vlakken in de nummering van huid
        o = np.floor(q.min(0) / h).astype(int) - 1
        maat = np.ceil(q.max(0) / h).astype(int) + 2 - o
        vol = np.zeros(maat, bool)
        c = np.floor(q / h).astype(int) - o
        vol[tuple(c.T)] = True
        rij = np.argwhere(~vol)
        mid = (rij + o + 0.5) * h
        qd, fd = H.dicht(q, self.f)
        st = L.Straal(qd, fd)
        binnen = windingen(st, L.vlaknormaal(qd, fd), mid) > 0
        vol[tuple(rij[binnen].T)] = True
        cel = np.argwhere(vol)
        hoek = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
        alle = (cel[:, None] + hoek).reshape(-1, 3)
        s = alle @ np.array([1_000_000, 1000, 1])
        _, een, inv = np.unique(s, return_index=True, return_inverse=True)
        self.X = (alle[een] + o) * h
        inv = inv.reshape(-1, 8)
        zes = np.array([[0, 4, 6, 7], [0, 6, 2, 7], [0, 2, 3, 7], [0, 3, 1, 7], [0, 1, 5, 7], [0, 5, 4, 7]])
        T = inv[:, zes].reshape(-1, 4)
        N, X = len(self.X), self.X
        Dm = np.stack([X[T[:, i]] - X[T[:, 0]] for i in (1, 2, 3)], 2)
        neg = np.linalg.det(Dm) < 0
        T[neg] = T[neg][:, [0, 2, 1, 3]]
        Dm = np.stack([X[T[:, i]] - X[T[:, 0]] for i in (1, 2, 3)], 2)
        I = np.linalg.inv(Dm)
        G = np.concatenate([-I.sum(1)[:, None], I], 1)  # per viervlak: 4 punten x 3 richtingen
        t = np.arange(len(T))
        self.G = csr_matrix((G.reshape(-1), ((t[:, None, None] * 3 + np.arange(3)).repeat(4, 1).ravel(), T[:, :, None].repeat(3, 2).ravel())), shape=(3 * len(T), N))
        self.T, self.inhoud = T, inhoud
        # gewone stand van een knoop: de gewichten van de huid eromheen
        a, i = cKDTree(q).query(X, k=6)
        w = 1 / (a + 0.004)
        self.kb = net.bot[huid][i].reshape(N, -1)
        self.kg = (net.gew[huid][i] * (w / w.sum(1, keepdims=True))[..., None]).reshape(N, -1)
        self.a = np.clip(anker(X), 0, 1) ** 2 * 100.0
        self.kern = [(np.flatnonzero(m(X)), M) for m, M in kern]
        for k, _ in self.kern:
            self.a[k] = 100.0
        # huid en een grove huid (voor het botsen), vast in de knopen met een gladde inbedding
        self.S = self.inbed(q)
        vak, _, _ = R.net(q, self.f, proxy)
        K = vak.max() + 1
        P = coo_matrix((np.ones(len(q)), (vak, np.arange(len(q)))), shape=(K, len(q))).tocsr()
        P = diags(1 / np.asarray(P.sum(1)).ravel()) @ P
        fp = vak[self.f]
        fp = fp[(fp[:, 0] != fp[:, 1]) & (fp[:, 1] != fp[:, 2]) & (fp[:, 0] != fp[:, 2])]
        self.P, self.Pq, self.fp = (P @ self.S).tocsr(), P, fp
        self.wb = 0.4  # gewicht van een huidvak bij het botsen; remt ook, want de matrix blijft vast
        W = diags(np.full(3 * len(T), (1 + inhoud) * h * h))
        A = self.G.T @ W @ self.G + diags(self.a + 1e-6) + self.wb * self.P.T @ self.P
        self.los = splu(A.tocsc()).solve
        self.h, self.altijd = h, np.zeros(K, bool)
        self.kant = plooi[0](self.P @ X) if plooi else None
        self.plooi = plooi
        self.altijd = (self.duw(self.P @ X) != 0).any(1)  # vakken die door het vergroven al in rust bedekt zijn, botsen niet
        print("   blok:", N, "knopen,", len(T), "viervlakken,", len(q), "huidpunten,", K, "huidvakken", flush=True)

    def inbed(self, q, k=48):
        """Gladde inbedding (kleinste kwadraten met een affiene afbeelding per punt): rij = gewichten van de knopen."""
        from scipy.sparse import csr_matrix
        from scipy.spatial import cKDTree

        uit = []
        boom = cKDTree(self.X)
        for q_ in np.array_split(q, max(1, len(q) // 40000)):
            a, i = boom.query(q_, k=k, workers=-1)
            w = np.exp(-((a / (1.25 * self.CEL)) ** 2))
            B = np.concatenate([np.ones((*a.shape, 1)), (self.X[i] - q_[:, None]) / self.CEL], 2)
            M = np.einsum("nk,nki,nkj->nij", w, B, B) + np.diag([0, 1e-4, 1e-4, 1e-4])
            c = np.linalg.solve(M, np.tile(np.eye(4)[:, :1], (len(q_), 1, 1)))[..., 0]
            uit.append((np.einsum("nk,nki,ni->nk", w, B, c), i))
        w, i = np.concatenate([a for a, _ in uit]), np.concatenate([b for _, b in uit])
        return csr_matrix((w.ravel(), i.ravel(), np.arange(len(q) + 1) * k), shape=(len(q), len(self.X)))

    def doel(self, D):
        x = R.vervorm(self.X, self.kb, self.kg, D)
        for k, M in self.kern:
            m = M(D)
            x[k] = self.X[k] @ m[:3, :3].T + m[:3, 3]
        return x

    def stap(self, x, doel, vlak=None, trek=None):
        """Eén ronde. trek = (plek per huidvak, sterkte 0..1): trekt de huid daarheen, om standen met elkaar in overeenstemming te brengen."""
        h = self.h
        F = (self.G @ x).reshape(-1, 3, 3)  # rijen: afgeleide naar X_j
        U, s, Vt = np.linalg.svd(F)
        d = np.sign(np.linalg.det(U @ Vt))
        U[:, :, 2] *= d[:, None]
        s[:, 2] *= d
        # dichtste s met inhoud binnen de grenzen
        z = np.maximum(s, 0.05)
        J = z.prod(1)
        doelJ = np.clip(J, 0.97 * self.wil, 1.03 * self.wil)
        for _ in range(4):
            g = np.stack([z[:, 1] * z[:, 2], z[:, 0] * z[:, 2], z[:, 0] * z[:, 1]], 1)
            z = np.clip(z - ((z.prod(1) - doelJ) / (g * g).sum(1))[:, None] * g, 0.05, 4)
        m = (1 + self.inhoud * z) / (1 + self.inhoud)
        T = (U * m[:, None]) @ Vt
        b = self.G.T @ (T.reshape(-1, 3) * (1 + self.inhoud) * h * h) + self.a[:, None] * doel + 1e-6 * x
        y = self.P @ x
        if trek is not None:
            y = y + trek[1] * (np.linalg.norm(self.druk, axis=1) < 5e-4)[:, None] * (trek[0] - y)  # niet waar huid op huid ligt
        self.beurt += 1
        if self.beurt % 2:
            u = self.duw(y, vlak)
            los = (u == 0).all(1)
            self.druk = np.where(los[:, None], 0.92 * self.druk, self.druk + 0.35 * u)  # tegendruk die blijft staan zolang huid op huid ligt
            y = y + 0.5 * u
        y = y + self.druk
        b += self.wb * (self.P.T @ y)
        return self.los(b)

    def duw(self, y, vlak=None):
        u, _ = wijk(y, self.fp, self.kant, vlak)
        u[self.altijd] = 0
        lang = np.linalg.norm(u, axis=1, keepdims=True)
        self.diep = float(lang.max())
        return u * (1 + 5e-4 / np.maximum(lang, 1e-6)) * (lang > 0)

    def loop(self, weg, bewaar, zwel=0.0, stappen=12, rust=30, na=140, praat=""):
        """weg = lijst van D van rust naar de stand; geeft de knopen na elk nummer in `bewaar`. zwel = zoveel inhoud komt er
        onderweg bij per viervlak: dat vangt op wat een diepe plooi wegdrukt."""
        x, uit, self.beurt = self.X.copy(), [], 0
        self.druk = np.zeros((self.P.shape[0], 3))
        for i, D in enumerate(weg):
            doel, vlak, self.wil = self.doel(D), self.plooi[1](D) if self.plooi else None, 1 + zwel * glad((i + 1) / len(weg))
            n = (8 if i < 8 else stappen) + (0 if i not in bewaar else na if i == len(weg) - 1 else rust)
            for _ in range(n):
                x = self.stap(x, doel, vlak)
            if i in bewaar:
                uit.append((x, self.druk.copy()))
                print("    ", praat, i + 1, "van", len(weg), "huidvakken bedekt tot", round(self.diep * 1e3, 1), "mm, inhoud", round(float(self.volume(x)), 3), flush=True)
        return uit

    def nog(self, x, D, zwel, plek, sterkte, druk=None, rondes=30):
        """Laat een bewaarde stand verder zoeken terwijl de huid naar `plek` (huidpunten) getrokken wordt."""
        doel, vlak, self.wil, self.beurt = self.doel(D), self.plooi[1](D) if self.plooi else None, 1 + zwel, 0
        self.druk, trek = np.zeros((self.P.shape[0], 3)) if druk is None else druk, (self.Pq @ plek, sterkte)
        for _ in range(rondes):
            x = self.stap(x, doel, vlak, trek)
        return x

    def volume(self, x):
        return np.linalg.det((self.G @ x).reshape(-1, 3, 3)).mean()


# ================================================================ de vormen

# bot, as en teken = waar de buiging uit komt; vol = graden waar de waarde 1 is; begin van de helling staat in BEGIN; PROEF = graden waarvan de stap vorm meldt hoe goed ze zouden passen
# wegen = (stand, gespiegeld van zijn linkerkant, delen van de weg waar de vorm op gepast wordt)
VORMEN = {
    "LV01_K_knie_l": dict(streek="knie_l", soort="knie", kant="l", bot="calf_l", as_="z", teken=-1, vol=116.0, wegen=[("ST_hurkzit", False, (0.375, 0.5, 0.625, 0.75, 0.875, 1.0))], zwel=0.55),
    "LV01_K_knie_r": dict(streek="knie_r", soort="knie", kant="r", bot="calf_r", as_="z", teken=-1, vol=116.0, wegen=[("ST_hurkzit", False, (0.375, 0.5, 0.625, 0.75, 0.875, 1.0))], zwel=0.40),
    "LV01_K_heup_l": dict(streek="heup_l", soort="heup", kant="l", bot="thigh_l", as_="z", teken=1, vol=102.0, wegen=[("ST_hurkzit", False, (0.5, 0.75, 1.0)), ("ST_hoge_trap", False, (0.75, 1.0)), ("ST_uitval", False, (1.0,))], zwel=0.0),
    "LV01_K_heup_r": dict(streek="heup_r", soort="heup", kant="r", bot="thigh_r", as_="z", teken=1, vol=102.0, wegen=[("ST_hurkzit", False, (0.5, 0.75, 1.0)), ("ST_hoge_trap", True, (0.75, 1.0)), ("ST_uitval", True, (1.0,))], zwel=0.0),
}
PROEF = {"knie": (15, 20, 25, 30, 35, 40), "heup": (30, 35, 40, 45, 50, 55, 60)}
BEGIN = {"knie": 30, "heup": 30}  # links en rechts hetzelfde. Een knie past bij 15 graden bijna 1 mm beter, maar dan staat er in ST_hoge_trap en ST_uitval een lob in de knieholte
ONDIEP = 3.0  # zoveel telt een half gebogen knie mee: anders duwt de vorm daar een lob uit de knieholte
SAMEN = 4  # rondes waarin de standen het over één vorm eens worden
STUKKEN = 24  # stappen van rust naar de stand


def gespiegeld(sk, basis):
    """Zijn linkerbeen overgezet op het rechterbeen (de botten van Manny zijn gespiegeld opgebouwd, dus de lokale draaiing is dezelfde)."""
    uit = basis.copy()
    for j, n in enumerate(sk.namen):
        if n.endswith("_l") and n.startswith(("thigh", "calf", "foot", "ball")):
            uit[sk.B(n[:-1] + "r")], uit[j] = basis[j], basis[sk.B(n[:-1] + "r")]
    return uit


def houding_van(sk, stand, spiegel, deel):
    b = sk.houding(stand, deel)
    return gespiegeld(sk, b) if spiegel else b


def plooi_van(sk, v):
    """De grote plooi van een knie of een heup: aan welke kant een punt in rust ligt, en het vlak waarin de twee kanten elkaar raken. Dat vlak
    gaat door het gewricht en draait de helft van de buiging mee."""
    from mathutils import Matrix, Quaternion

    k, teken, I = v["kant"], 1 if v["kant"] == "l" else -1, sk.B
    a, b, c = (sk.kop(q + "_" + k) for q in ("thigh", "calf", "foot"))
    if v["soort"] == "knie":  # knieholte: tussen de achterkant van dij en scheen
        boven, onder, draaipunt, C, n, achter = "thigh_twist_02_" + k, "calf_" + k, b, b, E(E(b - a) + E(c - b)) * -1.0, 1
    else:  # lies: de lijn van het kruis schuin omhoog naar de heup
        boven, onder, draaipunt, C, n, achter = "pelvis", "thigh_twist_02_" + k, a, np.array([0.1 * teken, a[1], 0.905]), E(np.array([-0.7 * teken, 0, 1.0])), -1

    def kant(X):
        s = np.where((X - C) @ n > 0, 1.0, -1.0)
        return np.where((X[:, 1] - C[1]) * achter > 0.01, s, 0.0)

    def vlak(D):
        A, S = D[I(boven)], D[I(onder)]
        q = Matrix((A[:3, :3].T @ S[:3, :3]).tolist()).to_quaternion()
        half = A[:3, :3] @ np.array(Quaternion().slerp(q, 0.5).to_matrix())
        return (S @ np.r_[draaipunt, 1])[:3] + half @ (C - draaipunt), half @ n

    return kant, vlak


def maak_blok(net, v):
    """Het stuk lichaam om een knie of een heup, met wat er vastzit en de botten erin."""
    from mathutils import Matrix, Quaternion

    sk, k, teken = net.sk, v["kant"], 1 if v["kant"] == "l" else -1
    I, (a, b, c) = sk.B, (sk.kop(q + "_" + v["kant"]) for q in ("thigh", "calf", "foot"))
    proj = lambda X, q, r: (X - q) @ (r - q) / ((r - q) @ (r - q))
    af = lambda X, q, r: np.linalg.norm(X - q - proj(X, q, r)[:, None] * (r - q), axis=1)

    def langs(X):
        t = proj(X, a, b)
        return np.where(t < 1, t, 1 + np.maximum(proj(X, b, c), 0))

    t, x = net.langs_been(k), net.v[:, 0] * teken
    if v["soort"] == "knie":

        def schijf(D):
            """De knieschijf: tussen dij en scheen in, op vaste afstand voor het gewricht."""
            A, S = D[I("thigh_twist_02_" + k)], D[I("calf_" + k)]
            q = Matrix((A[:3, :3].T @ S[:3, :3]).tolist()).to_quaternion()
            T = np.eye(4)
            T[:3, :3] = A[:3, :3] @ np.array(Quaternion().slerp(q, 0.5).to_matrix())
            T[:3, 3] = (S @ np.r_[b, 1])[:3] - T[:3, :3] @ b
            return T

        huid = np.flatnonzero((net.zijde[k] > 0.5) & (t > 0.20) & (t < 1.80) & (x > 0))
        rand = lambda X: glad((np.abs(langs(X) - 1) - 0.58) / 0.18)
        kern = [(lambda X: (langs(X) < 0.93) & (langs(X) > 0.3) & (af(X, a, b) < 0.022), lambda D: D[I("thigh_twist_02_" + k)]), (lambda X: (langs(X) > 1.07) & (af(X, b, c) < 0.022), lambda D: D[I("calf_" + k)]),
                (lambda X: np.linalg.norm(X - b - [0, -0.033, 0.004], axis=1) < 0.0185, schijf)]
        zwel = lambda X: glad((0.42 - np.abs(langs(X) - 1)) / 0.2) * (0.15 + 0.85 * glad((b[1] + 0.035 - X[:, 1]) / 0.05))  # vooral voor en opzij, niet in de knieholte
    else:
        huid = np.flatnonzero((x > 0) & (net.v[:, 2] < 1.10) & (proj(net.v, a, b) < 0.80))

        def rand(X):
            midden = glad((0.034 - X[:, 0] * teken) / 0.024) * glad((X[:, 2] - 0.815) / 0.03)
            return np.maximum(np.maximum(midden, glad((X[:, 2] - 1.015) / 0.045)), glad((proj(X, a, b) - 0.50) / 0.2))

        kern = [(lambda X: (proj(X, a, b) > 0.10) & (af(X, a, b) < 0.024), lambda D: D[I("thigh_twist_02_" + k)]), (lambda X: (X[:, 2] > 0.90) & (X[:, 0] * teken < 0.075) & (np.abs(X[:, 1] + 0.005) < 0.045), lambda D: D[I("pelvis")])]
        zwel = lambda X: np.zeros(len(X))
    return Vlees(net, huid, rand, kern, plooi_van(sk, v)), rand, zwel


def stap_vlees(p, wie=None):
    """Per vorm: het veerkrachtige blok van rust naar de standen buigen en bewaren waar de huid dan ligt."""
    sk, d = Skelet(p), p.lees("lijf")
    net = Net(d["v"], d["f"], d["bot"], d["gew"], sk)
    for naam in wie or VORMEN:
        v = VORMEN[naam]
        V, rand, zwel = maak_blok(net, v)
        q = net.v[V.huid]
        uit = {"huid": V.huid, "f": V.f, "rand": rand(q)}
        z = zwel(V.X[V.T].mean(1)) * v["zwel"]
        for w, (stand, spiegel, delen) in enumerate(v["wegen"]):
            weg = [sk.matrices(houding_van(sk, stand, spiegel, (i + 1) / STUKKEN)) for i in range(STUKKEN)]
            X = V.loop(weg, [round(g * STUKKEN) - 1 for g in delen], z, praat=f"{naam} {stand}")
            for g, (x, druk) in zip(delen, X):
                uit[f"x{w}_{int(g * 1000)}"], uit[f"d{w}_{int(g * 1000)}"] = x, druk
        np.savez(p.w("vlees_" + naam + ".npz"), **uit)


def lineair(bot, gew, D):
    """Het gewogen gemiddelde van de draaiingen per punt: hoe een verschuiving in rust in de stand uitkomt."""
    return sum(gew[:, k, None, None] * D[bot[:, k], :3, :3] for k in range(bot.shape[1]) if gew[:, k].any())


def waarde(graden, begin, vol):
    return min(max((graden - begin) / (vol - begin), 0.0), 1.0)


class Vormer:
    """Past één vorm op alle standen tegelijk, en werkt ze bij tot nergens nog huid in huid steekt."""

    def __init__(self, p, sk, net, naam):
        self.naam, self.v, self.net, z = naam, VORMEN[naam], net, p.lees("vlees_" + naam)
        v, k = self.v, z["huid"]
        self.huid, self.f, self.q, self.bot, self.gew = k, z["f"], net.v[k], net.bot[k], net.gew[k]
        self.mee = 1 - glad((z["rand"] - 0.02) / 0.75)  # loopt vloeiend naar nul waar het blok vastzit
        self.plooi, self.S = plooi_van(sk, v), []
        for w, (stand, spiegel, delen) in enumerate(v["wegen"]):
            for g in delen:
                b = houding_van(sk, stand, spiegel, g)
                D = sk.matrices(b)
                h = v["teken"] * draaibuiging(b[sk.B(v["bot"])], v["as_"])
                x = R.vervorm(self.q, self.bot, self.gew, D)
                self.S.append(dict(vlak=self.plooi[1](D), naam=f"{stand}{' gespiegeld' if spiegel else ''} {round(g * 100)} %", graden=h, M=lineair(self.bot, self.gew, D), x=x, D=D, X=z[f"x{w}_{int(g * 1000)}"], druk=z[f"d{w}_{int(g * 1000)}"], deel=g, telt=1.0 if g == 1 else ONDIEP if g < 0.6 and v["soort"] == "knie" else 0.5))

    def samenspel(self, rondes=SAMEN):
        """Eén vorm moet alle standen dienen. Om beurten: de vorm op alle standen passen, en elke stand vanaf die vorm verder laten zoeken."""
        V, _, zwel = maak_blok(self.net, self.v)
        z = zwel(V.X[V.T].mean(1)) * self.v["zwel"]
        for s in self.S:
            s["y"] = V.S @ s["X"]
        self.tel_contact(V)
        u, rest = self.kies()
        for i in range(rondes):
            print("     samenspel", i, "begin", self.begin, "rest mm", np.round(np.array(rest) * 1e3, 1).tolist(), flush=True)
            for s in self.S:
                plek = s["x"] + waarde(s["graden"], self.begin, self.v["vol"]) * np.einsum("nij,nj->ni", s["M"], u)
                s["X"] = V.nog(s["X"], s["D"], z * glad(s["deel"]), plek + (1 - self.mee)[:, None] * (s["y"] - plek), 0.15 + 0.35 * i / max(rondes - 1, 1), s["druk"])
                s["druk"] = V.druk.copy()
                s["y"] = V.S @ s["X"]
            self.tel_contact(V)
            u, rest = self.pas(self.begin)
        return u, rest

    def tel_contact(self, V):
        """Waar in een stand huid op huid drukt, weegt die stand zwaarder: daar is de plek een grens en geen voorkeur. Vloeiend uitgesmeerd."""
        if not hasattr(self, "smeer"):
            self.smeer = self.spreiding(V.Pq @ self.q, self.q, 0.020)
        for s in self.S:
            raak = (np.linalg.norm(s["druk"], axis=1) > 1e-3).astype(float)
            s["tel"] = s["telt"] * (1 + 4 * glad(1.5 * (self.smeer @ raak)))

    @staticmethod
    def spreiding(c, doel, sig, n=100):
        """Matrix die waarden op de punten c vloeiend over de punten `doel` verdeelt. De punten c gaan eerst per vakje samen, en het
        gewicht loopt naar nul bij de verste buur: anders springt de uitkomst van punt tot punt."""
        from scipy.sparse import csr_matrix, diags
        from scipy.spatial import cKDTree

        cel = np.floor(c / (sig / 2.2)).astype(np.int64)
        _, nr = np.unique(cel, axis=0, return_inverse=True)
        nr = nr.ravel()
        V = csr_matrix((np.ones(len(c)), (nr, np.arange(len(c)))), shape=(nr.max() + 1, len(c)))
        V = diags(1 / np.asarray(V.sum(1)).ravel()) @ V
        a, i = cKDTree(V @ c).query(doel, k=min(n, V.shape[0]), workers=-1)
        w = np.exp(-((a / sig) ** 2))
        w = w - np.minimum(w[:, -1:], 0.999 * w[:, :1])
        w /= w.sum(1, keepdims=True)
        return csr_matrix((w.ravel(), i.ravel(), np.arange(len(doel) + 1) * a.shape[1]), shape=(len(doel), V.shape[0])) @ V

    def pas(self, begin):
        """Kleinste kwadraten per punt: één verschuiving in rust die in alle standen, maal haar waarde, zo dicht mogelijk bij het vlees komt."""
        A, b = np.tile(np.eye(3) * 2e-3, (len(self.q), 1, 1)), np.zeros((len(self.q), 3))
        for s in self.S:
            w = waarde(s["graden"], begin, self.v["vol"])
            if w:
                A += (s["tel"] * w * w)[:, None, None] * np.einsum("nji,njk->nik", s["M"], s["M"])
                b += (s["tel"] * w)[:, None] * np.einsum("nji,nj->ni", s["M"], s["y"] - s["x"])
        u = np.linalg.solve(A, b[..., None])[..., 0] * self.mee[:, None]
        rest = [np.sqrt((((s["x"] + waarde(s["graden"], begin, self.v["vol"]) * np.einsum("nij,nj->ni", s["M"], u) - s["y"]) ** 2).sum(1) * self.mee).mean()) for s in self.S]
        return u, rest

    def kies(self):
        keus = {}
        for begin in PROEF[self.v["soort"]]:
            u, rest = self.pas(begin)
            keus[begin] = float(np.sqrt(np.mean(np.array(rest) ** 2 * [s["telt"] for s in self.S])) * 1e3)
        self.begin = BEGIN[self.v["soort"]]
        self.keus = keus
        return self.pas(self.begin)

    def grof(self, cel, smeer):
        from scipy.sparse import coo_matrix, diags

        vak, _, _ = R.net(self.q, self.f, cel)
        K = vak.max() + 1
        P = coo_matrix((np.ones(len(vak)), (vak, np.arange(len(vak)))), shape=(K, len(vak))).tocsr()
        self.P = diags(1 / np.asarray(P.sum(1)).ravel()) @ P
        g = vak[self.f]
        self.fp = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]
        c = self.P @ self.q

        self.glad_grof, self.naar_fijn = self.spreiding(c, c, smeer), self.spreiding(c, self.q, 2 * cel)
        self.altijd, self.kant = wijk(c, self.fp, speling=3e-4)[1], self.plooi[0](c)

    def werk_bij(self, u, rondes=30, cel=0.004, smeer=0.010, vlak=False):
        """Laatste stap op een fijnere huid: wat in een van de standen nog in ander weefsel steekt, wijkt een klein beetje, breed uitgesmeerd.
        vlak: huid in de grote plooi wijkt naar het plooivlak. Dat haalt lagen uit elkaar die elkaar helemaal voorbij zijn gegaan."""
        self.grof(cel, smeer)
        S = [dict(s, w=waarde(s["graden"], self.begin, self.v["vol"]), Mc=np.stack([self.P @ s["M"][:, i] for i in range(3)], 1)) for s in self.S]
        S = [s for s in S if s["w"] > 0.12]
        beste, diepst = (9e9, u), max((s for s in S if s["deel"] == 1), key=lambda s: s["w"])
        MtM = np.einsum("nji,njk->nik", diepst["M"], diepst["M"]) + 1e-3 * np.eye(3)
        for it in range(rondes):
            teller, noemer, diep = np.zeros((self.P.shape[0], 3)), np.zeros(self.P.shape[0]), []
            for s in S:
                r, _ = wijk(self.P @ (s["x"] + s["w"] * np.einsum("nij,nj->ni", s["M"], u)), self.fp, *((self.kant, s["vlak"]) if vlak else (None, None)), 3e-4)
                r[self.altijd] = 0
                d = np.linalg.norm(r, axis=1)
                du = np.linalg.solve(np.einsum("nji,njk->nik", s["Mc"], s["Mc"]) + 0.02 * np.eye(3), np.einsum("nji,nj->ni", s["Mc"], r)[..., None])[..., 0] / max(s["w"], 0.3)
                teller += du * d[:, None]
                noemer += d
                diep.append(np.percentile(d, 99.5) * 1e3)
            du = teller / np.maximum(noemer, 1e-9)[:, None]
            du = du * np.minimum(1, 0.002 / np.maximum(np.linalg.norm(du, axis=1, keepdims=True), 1e-9))
            som = float(np.sum(np.array(diep) ** 2))
            if som < beste[0]:
                beste = (som, u.copy())
            if it % 5 == 0 or it == rondes - 1:
                print("     bijwerken", it, "99,5 % minder diep dan, mm per stand", np.round(diep, 1).tolist(), flush=True)
            # uitsmeren in de diepste stand, niet in rust: de gewichten zijn van punt tot punt wat ruw, en u vangt die ruwheid op
            dy = self.naar_fijn @ (self.glad_grof @ np.einsum("nij,nj->ni", diepst["Mc"], du))
            u = u + np.linalg.solve(MtM, np.einsum("nji,nj->ni", diepst["M"], dy)[..., None])[..., 0] * self.mee[:, None]
        return beste[1]


def stap_vorm(p, wie=None):
    sk, d = Skelet(p), p.lees("lijf")
    net = Net(d["v"], d["f"], d["bot"], d["gew"], sk)
    c = json.load(open(p.w("regels.json"))) if os.path.exists(p.w("regels.json")) else {}
    for naam in wie or VORMEN:
        F = Vormer(p, sk, net, naam)
        u, rest = F.samenspel()
        print("  ", naam, "begin", F.begin, "keus", F.keus, "\n     rest mm per stand", {s["naam"]: round(float(r * 1e3), 1) for s, r in zip(F.S, rest)}, flush=True)
        np.savez(p.w("pas_" + naam + ".npz"), u=u)
        u = F.werk_bij(u, vlak=True)  # eerst grof langs het plooivlak, dan breed, dan fijner
        u = F.werk_bij(F.werk_bij(u), 24, 0.003, 0.006)
        u[np.linalg.norm(u, axis=1) < 2e-5] = 0
        np.savez(p.w("vorm_" + naam + ".npz"), punten=net.orig[F.huid], u=u)
        c[naam] = {"begin": F.begin, "vol": F.v["vol"], "keus": F.keus}
        json.dump(c, open(p.w("regels.json"), "w"))


def hele_verschuiving(p, sk, basis, namen=None):
    """Som van alle vormen maal hun waarde in deze houding, per punt van het hele lichaam in rust; en de waarden."""
    d, c, w = p.lees("lijf")["v"], json.load(open(p.w("regels.json"))), {}
    if not hasattr(hele_verschuiving, "vorm"):
        nummer, eerste = R.las(d.astype(np.float32))
        hele_verschuiving.vorm = {}
        for naam in c:
            z, u = p.lees("vorm_" + naam), np.zeros_like(d)
            u[z["punten"]] = z["u"]
            hele_verschuiving.vorm[naam] = u[eerste][nummer]
    uit = np.zeros_like(d)
    for naam, u in hele_verschuiving.vorm.items():
        v = VORMEN[naam]
        w[naam] = waarde(v["teken"] * draaibuiging(basis[sk.B(v["bot"])], v["as_"]), c[naam]["begin"], c[naam]["vol"])
        if w[naam] and (namen is None or naam in namen):
            uit += w[naam] * u
    return uit, w


# ================================================================ stap bouw


def stap_bouw(p):
    """Zet de vormen met hun drivers in een kopie van de bron. Verder raakt deze stap niets aan."""
    import bpy

    sk, regels = Skelet(p), json.load(open(p.w("regels.json")))
    hele_verschuiving(p, sk, sk.houding(None))
    bpy.ops.wm.open_mainfile(filepath=p.bron)
    o, arm = bpy.data.objects[LIJF], bpy.data.objects["Armature"]
    assert np.abs(np.array(o.matrix_world) - np.eye(4)).max() < 1e-6, "het lichaam staat niet op de oorsprong"
    actief, basis = o.active_shape_key_index, o.data.shape_keys.key_blocks[0]
    co = L._haal(basis.data, "co", 3, np.float32)
    uit = {}
    for naam, u in hele_verschuiving.vorm.items():
        v, r, m = VORMEN[naam], regels[naam], (u != 0).any(1)
        nieuw = co.copy()
        nieuw[m] = (co[m].astype(float) + u[m]).astype(np.float32)
        k = o.shape_key_add(name=naam, from_mix=False)
        assert k.name == naam
        k.data.foreach_set("co", nieuw.ravel())
        k.relative_key, k.slider_min, k.slider_max, k.value = basis, 0.0, 1.0, 0.0
        d = k.driver_add("value").driver
        d.type = "SCRIPTED"
        for n, soort in (("w", "ROT_W"), (v["as_"], "ROT_" + v["as_"].upper())):
            q = d.variables.new()
            q.name, q.type = n, "TRANSFORMS"
            t = q.targets[0]
            t.id, t.bone_target, t.transform_type, t.transform_space, t.rotation_mode = arm, v["bot"], soort, "LOCAL_SPACE", "QUATERNION"
        d.expression = f"min(max((degrees(2*atan2({'-' if v['teken'] < 0 else ''}{v['as_']},w))-{r['begin']:g})/{v['vol'] - r['begin']:g},0),1)"
        lang, X = np.linalg.norm(u, axis=1), co[m]
        uit[naam] = {
            "bot": v["bot"], "buiging": f"2 * atan2({'-' if v['teken'] < 0 else ''}q.{v['as_']}, q.w) in graden, q = lokale draaiing van {v['bot']} tegenover zijn ruststand, met w >= 0",
            "a": r["begin"], "b": v["vol"] - r["begin"], "waarde": f"clamp((buiging - {r['begin']:g}) / {v['vol'] - r['begin']:g}, 0, 1)", "driver_in_blender": d.expression, "waarde_1_vanaf_graden": v["vol"],
            "punten": int(m.sum()), "grootste_verschuiving_mm": lang.max() * 1e3, "gemiddelde_verschuiving_mm": lang[m].mean() * 1e3, "verschuiving_99_%_mm": np.percentile(lang[m], 99) * 1e3,
            "gebied_in_rust_m": {"van": X.min(0), "tot": X.max(0)}, "grootste_verschuiving_op_de_rand_mm": randstap(p, u) * 1e3, "begin_geprobeerd_rest_mm": r["keus"],
        }
        print("  ", naam, uit[naam]["punten"], "punten, tot", round(uit[naam]["grootste_verschuiving_mm"], 1), "mm;", d.expression, flush=True)
    o.active_shape_key_index = actief
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=p.werkblend, compress=True)
    p.cijfers(regels=H.netjes(uit), geen_vorm={"LV01_K_schouder_l": schouder(p)})


def randstap(p, u):
    """Grootste verschuiving van een punt dat aan een punt zonder verschuiving grenst: 0 = de vorm loopt zonder stap uit."""
    f = p.lees("lijf")["f"]
    m = (u != 0).any(1)
    rand = f[m[f].any(1) & ~m[f].all(1)]
    return float(np.linalg.norm(u[np.unique(rand)], axis=1).max()) if len(rand) else 0.0


def schouder(p):
    """Waarom de schoudertop geen vorm krijgt, met de cijfers uit de nulmeting."""
    n = json.load(open(os.path.join(p.uit, "cijfers.json")))["nulmeting"]
    q = {a: n[a]["schouder_l"] for a in ("ST_armen_omhoog", "ST_hurkzit")}
    return {"reden": "naar ST_armen_omhoog, de stand waar de vorm voor bedoeld was, houdt de schoudertop zijn volume en steekt er bijna niets in ander weefsel",
            "volume": {a: {"lv01": r["volume"], "manny": r["manny"]["volume"]} for a, r in q.items()}, "diepst_mm": {a: r["diepst_mm"] for a, r in q.items()}, "deel_dieper_dan_2_mm_%": {a: r["deel_dieper_dan_2_mm_%"] for a, r in q.items()},
            "wat_blijft": "in ST_hurkzit (arm naar voren en omhoog) verliest de schoudertop meer volume dan in ST_armen_omhoog; dat is een andere draaiing van hetzelfde bot en vraagt een eigen regel"}


# ================================================================ stap meten


def stap_meten(p):
    """Leest de nieuwe blend terug: wat is er veranderd, rekenen de drivers zoals de regel, en wat doen de vormen in elke stand."""
    import bpy
    from mathutils import Matrix

    sk, nul = Skelet(p), json.load(open(os.path.join(p.uit, "cijfers.json")))["nulmeting"]
    standen = [None] + sk.standen
    bpy.ops.wm.open_mainfile(filepath=p.bron)
    voor = {}
    for a in standen:
        H.zet_actie(bpy.data.objects["Armature"], a)
        voor[a] = vervormd_hash(H.vervormd(bpy.data.objects[LIJF]))
    bpy.ops.wm.open_mainfile(filepath=p.werkblend)
    arm, o = bpy.data.objects["Armature"], bpy.data.objects[LIJF]
    # ---- onveranderd
    na, oud, nv, ov = H.afdruk(), json.load(open(p.w("voor.json"))), vormafdruk(), json.load(open(p.w("voor_vormen.json")))
    anders = {n: ["weg"] if n not in na["objecten"] else [k for k in q if q[k] != na["objecten"][n][k]] for n, q in oud["objecten"].items() if na["objecten"].get(n) != q}
    keys = o.data.shape_keys.key_blocks
    vorm = [k for k in keys if k.name in VORMEN]
    for k in vorm:
        k.mute = True
    gelijk = {}
    for a in standen:
        H.zet_actie(arm, a)
        gelijk[a or "rust"] = vervormd_hash(H.vervormd(o)) == voor[a]
    for k in vorm:
        k.mute = False
    H.zet_actie(arm, None)
    c = {"onveranderd": {
        "objecten_vergeleken": len(oud["objecten"]), "vergeleken_op": "punten, vlakken, UV, gewichten, materialen en modifiers", "objecten_anders": anders, "objecten_erbij": sorted(set(na["objecten"]) - set(oud["objecten"])),
        "botten_vergeleken": len(oud["botten"]), "botten_gelijk_met_ouder_rustmatrix_en_lengte": na["botten"] == oud["botten"], "acties_vergeleken": len(oud["acties"]), "acties_gelijk": na["acties"] == oud["acties"],
        "bestaande_vormen_en_hun_punten_gelijk": all(nv["vormen"].get(k) == q for k, q in ov["vormen"].items()), "bestaande_vormen": sorted(ov["vormen"]), "vormen_erbij": sorted(set(nv["vormen"]) - set(ov["vormen"])),
        "bestaande_drivers_vergeleken": len(ov["drivers"]), "bestaande_drivers_gelijk": all(nv["drivers"].get(k) == q for k, q in ov["drivers"].items()), "drivers_erbij": len(set(nv["drivers"]) - set(ov["drivers"])),
        "lichaam_met_nieuwe_vormen_op_0_bit_voor_bit_gelijk_aan_de_bron": gelijk, "lichaam_in_rust_met_drivers_aan_gelijk": vervormd_hash(H.vervormd(o)) == voor[None],
    }}
    print("  ", json.dumps(c["onveranderd"], ensure_ascii=False), flush=True)
    # ---- drivers en metingen per stand
    m, d, met, w_, fout = Meter(p, sk), p.lees("lijf"), {}, {}, {"waarde": 0.0, "punt_mm": 0.0}
    ls = d["bot"].astype(int)
    for naam, a, g in meetstanden(sk):
        b = sk.houding(a, g)
        D = sk.matrices(b)
        u, w = hele_verschuiving(p, sk, b)
        if g == 1:
            H.zet_actie(arm, a)
        else:
            H.zet_actie(arm, None)
            for j, n in enumerate(sk.namen):
                if not n.startswith("LV01_"):
                    arm.pose.bones[n].rotation_mode = "QUATERNION"
                    arm.pose.bones[n].matrix_basis = Matrix(b[j])
            bpy.context.view_layer.update()
        fout["waarde"] = max([fout["waarde"]] + [abs(keys[n].value - w[n]) for n in w])
        k = np.flatnonzero((u != 0).any(1))[::7]
        if len(k):
            fout["punt_mm"] = max(fout["punt_mm"], float(np.abs(H.vervormd(o)[k] - R.vervorm(d["v"][k] + u[k], ls[k], d["gew"][k], D)).max() * 1e3))
        w_[naam] = w
        met[naam] = H.netjes(m.meet(D, u=u)) if any(w.values()) else {s: {k: v for k, v in q.items() if k != "manny"} for s, q in nul[naam].items()}
        print("  ", naam, {n[7:]: round(v, 2) for n, v in w.items() if v}, {s: (nul[naam][s]["volume"], q["volume"], nul[naam][s]["diepst_mm"], q["diepst_mm"], nul[naam][s]["deel_dieper_dan_2_mm_%"], q["deel_dieper_dan_2_mm_%"]) for s, q in met[naam].items()}, flush=True)
    nieuw = {f"{naam}, {s}": [nul[naam][s]["diepst_mm"], q["diepst_mm"]] for naam, r in met.items() for s, q in r.items() if q["diepst_mm"] > 2 and q["diepst_mm"] > nul[naam][s]["diepst_mm"] + 0.05}
    p.cijfers(**c, controle_drivers=H.netjes({"grootste_verschil_waarde_met_de_regel": fout["waarde"], "grootste_verschil_punt_met_eigen_rekenwijze_mm": fout["punt_mm"], "hoe": "alle standen en onderweg, in Blender gezet en teruggelezen"}), waarde_per_stand=H.netjes(w_), met_vormen=met, dieper_dan_2_mm_en_dieper_dan_zonder_vorm_mm=nieuw)


def vervormd_hash(x):
    import hashlib

    return hashlib.sha1(np.ascontiguousarray(x).tobytes()).hexdigest()


# ================================================================ stap raakt


def stap_raakt(p):
    """Wat de vormen raken, zonder en met: de rok van de schort, de batterijkast met lussen en slang, en de zakken op de dij. Alleen gemeld."""
    from scipy.spatial import cKDTree

    sk, s, d, rok, bat = Skelet(p), p.lees("skelet"), p.lees("lijf"), p.lees("rok"), p.lees("batterij")
    n = Net(d["v"], d["f"], d["bot"], d["gew"], sk)
    dn, I = bat["namen"].tolist(), sk.B
    wie = {"slang": np.isin(bat["wie"], [i for i, q in enumerate(dn) if "_slang" in q or "_tape" in q]), "lussen": bat["wie"] == dn.index("LV01_K_batterij_lussen")}
    wie = {"kast": ~wie["slang"] & ~wie["lussen"], **wie}
    # ---- zakken en kleppen: de buitenkant van de dij
    e = np.unique(np.sort(np.concatenate([n.f[:, [0, 1]], n.f[:, [1, 2]]]), 1), axis=0)
    zak = {}
    for k, t in (("l", 1), ("r", -1)):
        q = n.langs_been(k)
        m = (n.zijde[k] > 0.5) & (q > 0.2) & (q < 0.85) & (n.v[:, 0] * t > sk.kop("thigh_" + k)[0] * t + 0.03)
        zak[k] = m, e[m[e].all(1)]
    uit = {"schort": {}, "batterij": {}, "zakken": {}}
    for naam, a, g in meetstanden(sk):
        b = sk.houding(a, g)
        D = sk.matrices(b)
        u, w = hele_verschuiving(p, sk, b)
        if not any(w.values()):
            continue
        x = {"zonder": n.pose(D), "met": n.pose(D, u[n.orig])}
        st = {k: L.Straal(q, n.f) for k, q in x.items()}
        r = H.regel(H.buiging(b[I("thigh_r")]))
        D[I(H.BOT)], D[I(H.BOT2)] = D[I("pelvis")] @ H.botstand(r), D[I("pelvis")] @ H.botstand2(r)
        q = R.vervorm(bat["v"], bat["bot"].astype(int), bat["gew"], D)
        uit["batterij"][naam] = {k: {j: {"diepst_mm": (z := H.diepte(q[m], x[j], n.f, 0.13, st[j])).max() * 1e3, "punten_dieper_dan_2_mm": int((z > 0.002).sum()), "kleinste_afstand_mm": cKDTree(x[j]).query(q[m][z == 0])[0].min() * 1e3 if (z == 0).any() else 0.0} for j in x} for k, m in wie.items()}
        uit["zakken"][naam] = {}
        for k, (m, r_) in zak.items():
            l0 = np.linalg.norm(n.v[r_[:, 0]] - n.v[r_[:, 1]], axis=1)
            goed = l0 > 3e-4
            uit["zakken"][naam][k] = {"grootste_verschuiving_door_de_vormen_mm": np.linalg.norm(x["met"] - x["zonder"], axis=1)[m].max() * 1e3,
                                      **{j: dict(zip(("rek_ribben_1_%", "rek_ribben_99_%"), np.percentile((np.linalg.norm(q_[r_[:, 0]] - q_[r_[:, 1]], axis=1) / np.maximum(l0, 1e-9))[goed], (1, 99)))) for j, q_ in x.items()}}
        if g == 1 and a in s["rokstanden"]:
            q = R.vervorm(rok["v"], rok["bot"].astype(int), rok["gew"], s["rokD"][s["rokstanden"].tolist().index(a)])
            uit["schort"][naam] = {}
            for j in x:
                z = H.diepte(q, x[j], n.f, 0.13, st[j])
                uit["schort"][naam][j] = {"diepst_mm": z.max() * 1e3, "punten_dieper_dan_2_mm": int((z > 0.002).sum()), "deel_dieper_dan_2_mm_%": (z > 0.002).mean() * 100}
        kort = lambda q_: {j: round(float(q_[j]["diepst_mm"]), 1) for j in x}
        print("  ", naam, "schort", kort(uit["schort"][naam]) if naam in uit["schort"] else "-", {k: kort(q_) for k, q_ in uit["batterij"][naam].items()}, "zakken tot", {k: round(float(q_["grootste_verschuiving_door_de_vormen_mm"]), 1) for k, q_ in uit["zakken"][naam].items()}, "mm", flush=True)
    p.cijfers(raakt=H.netjes({"uitleg": "alleen standen waarin minstens een vorm aan staat; elders verandert er niets", **uit}))


# ================================================================ stap beelden


def stap_beelden(p, wat=("knie", "heup", "standen")):
    import haar
    from samen_arm import paneel

    import bpy

    sc, neem, sk = haar.opstelling(p, p.werkblend, donker=(0.86, 0.86, 0.86))
    haar.zichtbaar("kaarten")
    vorm = [k for k in bpy.data.objects[LIJF].data.shape_keys.key_blocks if k.name in VORMEN]
    schort = [o for o in bpy.data.objects if o.name.startswith("LV01_schort") and o.type == "MESH" and not o.hide_render]
    uitpad = lambda n: os.path.join(p.beelden, n + ".jpg")

    def punt(bot):
        return np.array(sk.pose.bones[bot].head)

    def blad(rijen_, naam, half, b=440, h=440):
        sc.cycles.samples = 32
        for o in schort:  # de schort volgt alleen de acties SCHORT_*, en hij hangt ervoor
            o.hide_render = True
        rijen, titels = [], []
        for stand, k, plek, kanten in rijen_:
            H.zet_actie(sk, stand)
            M, rij, tit = plek(k), [], []
            for n, hoek, op in kanten:
                for w in ("zonder", "met"):
                    for q in vorm:
                        q.mute = w == "zonder"
                    bpy.context.view_layer.update()
                    rij.append(neem(M, half, hoek if k == "l" else -hoek, op, True, b, h)), tit.append(f"{stand[3:]} {'links' if k == 'l' else 'rechts'}, {n}, {w}")
            rijen.append(rij), titels.append(tit)
        for q in vorm:
            q.mute = False
        for o in schort:
            o.hide_render = False
        paneel(rijen, titels, uitpad(naam))

    STANDEN = (("ST_hurkzit", "l"), ("ST_hurkzit", "r"), ("ST_hoge_trap", "l"), ("ST_uitval", "l"))
    if "knie" in wat:
        blad([(a, k, lambda k: punt("calf_" + k), (("voren", 0, 5), ("opzij", 90, 5), ("achteren", 150, -10))) for a, k in STANDEN], "knie_zonder_met", 0.20)
    if "heup" in wat:
        blad([(a, k, lambda k: punt("thigh_" + k) + [0, 0, -0.02], (("voren", 15, 15), ("opzij", 90, 5), ("achteren", 150, 5))) for a, k in STANDEN], "heup_zonder_met", 0.22)
    if "standen" in wat:
        sc.cycles.samples = 24
        rijen, titels = [], []
        for a in ONDERWEG:
            H.zet_actie(sk, None)
            act = bpy.data.actions["SCHORT_" + a[3:]]
            sk.animation_data.action = act
            sc.frame_set(int(act.frame_range[1]))
            bpy.context.view_layer.update()
            M = (punt("pelvis") + punt("head")) / 2
            laag = min(punt(f"ball_{k}")[2] for k in "lr")
            top = max(punt(q)[2] for q in ("head", "hand_l", "hand_r")) + 0.24
            half = max((top - laag) / 2 + 0.08, 0.75)
            M = np.array([M[0], M[1], (top + laag) / 2])
            hoeken = (0, 60, 120, 180, 240, 300)
            rijen.append([neem(M, half, q, 4, True, 460, 560) for q in hoeken]), titels.append([f"{a}, {q} graden" for q in hoeken])
        paneel(rijen, titels, uitpad("standen_rondom"))


STAPPEN = {"haal": stap_haal, "nulmeting": stap_nulmeting, "vlees": stap_vlees, "vorm": stap_vorm, "bouw": stap_bouw, "meten": stap_meten, "raakt": stap_raakt, "beelden": stap_beelden, "bewaar": H.stap_bewaar}


def main(argv):
    import time

    argv, optie = list(argv), {"--werk": None, "--naam": "personage_correctie_v1", "--kopie": None}
    for k in optie:
        if k in argv:
            i = argv.index(k)
            optie[k] = argv[i + 1]
            del argv[i : i + 2]
    import bpy

    bpy.context.preferences.filepaths.save_version = 0
    p = Paden(*argv[:2], optie["--werk"], optie["--naam"])
    p.kopie = optie["--kopie"]
    for stap in argv[2:] or list(STAPPEN):
        print("==", stap, flush=True)
        naam, _, wat = stap.partition(":")
        t = time.time()
        STAPPEN[naam](p, *([wat.split(",")] if wat else []))
        print("   klaar in", round(time.time() - t), "s", flush=True)
        if naam != "bewaar":
            f = os.path.join(p.uit, "cijfers.json")
            oud = json.load(open(f)).get("duur_s", {}) if os.path.exists(f) else {}
            p.cijfers(duur_s={**oud, stap: round(time.time() - t)})


if __name__ == "__main__":
    main(sys.argv[1:])
