"""Zet het Tripo-lichaam van LV 01 op ware grootte, brengt zijn gewrichten naar Manny en knipt het in drie delen.

De bron is één gegenereerde mesh (hele figuur met kleren, robotarm en batterij in A-pose, 4,95 miljoen driehoeken, 4K-
textures). Het script verplaatst alleen punten: topologie, UV's en textures blijven zoals ze zijn, tot stap `delen`.

Stappen, los aan te roepen (elke stap leest wat de vorige in de werkmap zette):
    plaats      bron naar onze ruimte: meters, Z omhoog, zool op z = 0, kijkt langs -Y, robotarm op -X
    gewrichten  gewrichten van het Tripo-lichaam meten en naast Manny's gewrichten in rustpose zetten
    op_manny    de vervorming berekenen en op alle punten toepassen (numpy, zonder de mesh te laden)
    delen       LV01_T_hoofd, LV01_T_robotarm en LV01_T_lichaam knippen en het blend-bestand bewaren
    beelden     panelen met IoU, renders rondom, voor en na van dichtbij, skelet door het lichaam
                (los: beelden:panelen, beelden:rondom, beelden:dichtbij)

Draaien (bpy als module, zonder venster; LV01_ENGINE=CYCLES voor de maskers):
    python lichaam_tripo.py <map lichaam> <basis.blend> [stap ...]      zonder stap: alles
    python lichaam_tripo.py <map lichaam> <basis.blend> toepassen <in.blend> <uit.blend>
        zet dezelfde plaatsing en vervorming op elke mesh in een ander bestand uit dezelfde Tripo-generatie, mits
        die in dezelfde ruwe ruimte staat (Z omhoog, kijkt langs +X, figuur 0,98 hoog)

De vervorming is een functie van de plek in de ruimte, niet van de mesh: `vervorm(punten, gegevens)`. Zo krijgt een
losse broek of laars uit een gesplitste versie precies dezelfde verplaatsing als in de hele figuur.
"""

import json
import math
import os
import sys

import numpy as np

HOOGTE = 1.83  # haarpunt tot zool, zoals het referentiebord

# Plekken op het Tripo-lichaam die met het oog gekozen zijn, in de geplaatste ruimte (meter). Alleen de hoogte of een
# grove zoekplek staat hier; het midden van een doorsnede meet het script zelf.
RIEM_Z = 1.112  # midden van de riem; in het ruwe model op 1,095
KNIE_Z = 0.535  # onderrand van de bolling van de knie in de broekspijp ligt op 0,53 (links) en 0,545 (rechts)
SCHOUDERTOP_Z = 1.530  # bovenkant van de linkerschouder; in het ruwe model op 1,499
ELLEBOOG = {"l": (0.300, 1.250), "r": (-0.300, 1.245)}  # x, z: rimpels van de elleboog; midden tussen de twee ringen
POLS = {"l": (0.427, 1.045), "r": (-0.420, 1.050)}  # x, z: smalste plek boven de duimmuis; polsring
# Knokkels en toppen van de linkerhand (x, z); de diepte (y) wordt gemeten.
HAND_L = {
    "index": ((0.425, 0.958), (0.4435, 0.848)),
    "middle": ((0.448, 0.963), (0.4835, 0.841)),
    "ring": ((0.473, 0.970), (0.5125, 0.858)),
    "pinky": ((0.492, 0.978), (0.5325, 0.898)),
    "thumb": ((0.378, 0.985), (0.3650, 0.918)),
}


# ---------------------------------------------------------------- rekenwerk


def glad(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * t * (t * (6.0 * t - 15.0) + 10.0)


def helling(t, rond=0.2):
    """Van 0 naar 1 met een bijna gelijke helling: rekt stof gelijkmatig in plaats van op één plek (een bretel)."""
    t = np.clip(t, 0.0, 1.0)
    h = 1.0 / (1.0 - rond)
    begin, eind = h * t * t / (2 * rond), 1.0 - h * (1.0 - t) ** 2 / (2 * rond)
    return np.where(t < rond, begin, np.where(t > 1.0 - rond, eind, h * (t - rond / 2)))


def pchip(xk, yk, x):
    """Monotone kubische interpolatie (Fritsch-Carlson); buiten de knopen loopt de laatste verschuiving door."""
    xk, yk = np.asarray(xk, float), np.asarray(yk, float)
    h, d = np.diff(xk), np.diff(yk) / np.diff(xk)
    m = np.empty(len(xk))
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xk) - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    i = np.clip(np.searchsorted(xk, x) - 1, 0, len(h) - 1)
    t = np.clip((x - xk[i]) / h[i], 0.0, 1.0)
    return (
        yk[i] * (1 + 2 * t) * (1 - t) ** 2
        + h[i] * m[i] * t * (1 - t) ** 2
        + yk[i + 1] * t * t * (3 - 2 * t)
        + h[i] * m[i + 1] * t * t * (t - 1)
    )


def eenheid(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def draai(as_, hoek):
    """Draaimatrices rond een vaste as voor een rij hoeken (radialen): (n, 3, 3)."""
    a = eenheid(as_)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    h = np.atleast_1d(hoek)[:, None, None]
    return np.eye(3) + np.sin(h) * K + (1 - np.cos(h)) * (K @ K)


def draai_van_naar(a, b):
    """Kleinste draaiing die richting a op richting b legt."""
    a, b = eenheid(a), eenheid(b)
    as_ = np.cross(a, b)
    s = np.linalg.norm(as_)
    return np.eye(3) if s < 1e-9 else draai(as_, math.atan2(s, float(a @ b)))[0]


def as_en_hoek(R):
    hoek = math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2)))
    if hoek < 1e-7:
        return np.array([0.0, 0.0, 1.0]), 0.0
    return eenheid([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]), hoek


def assenstelsel(richting, dwars):
    x = eenheid(richting)
    z = eenheid(np.cross(x, dwars))
    return np.stack([x, np.cross(z, x), z], axis=1)


def doorsnede(co, plek, richting, straal=0.09, dikte=0.004, rondes=6):
    """Zwaartepunt van de buitenomtrek van een ledemaat in het vlak door `plek` haaks op `richting`."""
    r = eenheid(richting)
    u = eenheid(np.cross(r, [0.0, 1.0, 0.0]))
    v = np.cross(r, u)
    p = np.asarray(plek, float).copy()
    d = co - p
    d = d[(np.abs(d @ r) < dikte) & (np.linalg.norm(d, axis=1) < straal * 1.8)]
    a, b = d @ u, d @ v
    ca = cb = 0.0
    vakken = 60
    for _ in range(rondes):
        hoek = np.arctan2(b - cb, a - ca)
        afst = np.hypot(a - ca, b - cb)
        in_ = afst < straal
        k = ((hoek[in_] + math.pi) / (2 * math.pi) * vakken).astype(int) % vakken
        ver = np.zeros(vakken)
        np.maximum.at(ver, k, afst[in_])
        h = (np.arange(vakken) + 0.5) / vakken * 2 * math.pi - math.pi
        gevuld = ver > 0
        ver = np.interp(h, h[gevuld], ver[gevuld], period=2 * math.pi)
        X, Y = ca + ver * np.cos(h), cb + ver * np.sin(h)
        X2, Y2 = np.roll(X, -1), np.roll(Y, -1)
        kruis = X * Y2 - X2 * Y
        opp = kruis.sum() / 2
        ca, cb = ((X + X2) * kruis).sum() / (6 * opp), ((Y + Y2) * kruis).sum() / (6 * opp)
    return p + ca * u + cb * v


def randen(co, z, kant=0, breed=0.145, dikte=0.006):
    """Midden (x, y) tussen de uiterste randen van een horizontale plak; kant 0 is de romp, +1/-1 één been."""
    m = np.abs(co[:, 2] - z) < dikte
    m &= np.abs(co[:, 0]) < breed
    if kant:
        m &= co[:, 0] * kant > 0.0
    q = co[m][:, :2]
    return (q.min(0) + q.max(0)) / 2


# ---------------------------------------------------------------- plaatsing


def plaats_punten(ruw, pl):
    """Van de ruwe Tripo-ruimte (kijkt langs +X) naar onze ruimte: schaal, -90 graden om Z, schuif."""
    s, (dx, dy, dz) = pl["schaal"], pl["schuif"]
    return np.stack([ruw[:, 1] * s + dx, -ruw[:, 0] * s + dy, ruw[:, 2] * s + dz], axis=1)


def bepaal_plaatsing(ruw, blok):
    s = HOOGTE / float(ruw[:, 2].max() - ruw[:, 2].min())
    pl = {"schaal": s, "draaiing_om_z_graden": -90.0, "schuif": [0.0, 0.0, -float(ruw[:, 2].min()) * s]}
    co = plaats_punten(ruw, pl)
    # x: het midden van de twee laarzen samen met de romp; y: de doorsneden van romp en benen op die van het ruwe model.
    laars = [randen(co, z, k, 0.26)[0] for z in (0.02, 0.05, 0.15, 0.20) for k in (1, -1)]
    romp = [randen(co, z)[0] for z in (1.40, 1.45, 1.50)]
    pl["schuif"][0] = -float((np.mean(laars) + np.mean(romp)) / 2)
    broek = np.concatenate([blok["LV01_broek"], blok["LV01_hemd"], blok["LV01_schort_borst"]])
    dy = []
    for z in np.arange(0.40, 1.46, 0.05):
        breed = 0.26 if z < 0.86 else 0.145
        kanten = (1, -1) if z < 0.86 else (0,)
        for k in kanten:
            dy.append(randen(broek, z - 0.019, k, breed, 0.02)[1] - randen(co, z, k, breed)[1])
    laars = np.concatenate([blok["LV01_laars_l"], blok["LV01_laars_r"]])
    voet = [randen(laars, z, k, 0.26, 0.02)[1] - randen(co, z, k, 0.26)[1] for z in (0.03, 0.15, 0.2) for k in (1, -1)]
    pl["schuif"][1] = float((np.mean(dy) + np.mean(voet)) / 2)
    return pl


# ---------------------------------------------------------------- gewrichten


def meet_gewrichten(co, blok, manny):
    """Gewrichten van het geplaatste Tripo-lichaam.

    Een bot ligt niet zichtbaar aan de buitenkant. Romp, hals, heupen, knieën en enkels: hetzelfde punt ten opzichte
    van de doorsnede als bij het goedgekeurde ruwe model, dat op Manny gebouwd is. Schouders: idem, met de hoogte van
    de schoudertop. Ellebogen en polsen: het zwaartepunt van de doorsnede op de plek die aan de vorm te zien is.
    """
    M = {k: np.array(v["kop"]) for k, v in manny.items()}
    B = np.concatenate
    b_been, b_laars = blok["LV01_broek"], B([blok["LV01_laars_l"], blok["LV01_laars_r"]])
    b_romp = B([blok[k] for k in ("LV01_romp", "LV01_hemd", "LV01_schort_borst", "LV01_broek")])
    J = {}

    # Hoogte: knopen van bron naar doel. Tussen de knopen glad; onder de enkel en boven de kin een vaste schuif.
    schouder_z = float(M["upperarm_l"][2]) + SCHOUDERTOP_Z - float(blok["LV01_arm_l"][:, 2].max())
    haar = float(blok["LV01_haar"][:, 2].max())
    hoogte = [
        (0.0, 0.0),
        (0.10, 0.10),
        (0.16, 0.16),
        (KNIE_Z, float(M["calf_l"][2])),
        (0.954, float(M["thigh_l"][2])),
        (RIEM_Z, 1.095),
        (schouder_z, float(M["upperarm_l"][2])),
        (1.570, 1.570 + haar - HOOGTE),
        (HOOGTE, haar),
    ]
    bron_z = lambda z: float(np.interp(z, [b for _, b in hoogte], [a for a, _ in hoogte]))

    # Benen: midden van broekspijp en laars tegenover het ruwe model.
    for kant, k in (("l", 1), ("r", -1)):
        for bot, z_doel, vorm in (("thigh_", 0.80, b_been), ("calf_", None, b_been), ("foot_", 0.15, b_laars)):
            m = M[bot + kant]
            zm = m[2] if z_doel is None else z_doel
            verschil = np.mean(
                [randen(co, bron_z(zm + d), k, 0.26) - randen(vorm, zm + d, k, 0.26, 0.02) for d in (-0.03, 0.0, 0.03)],
                axis=0,
            )
            J[bot + kant] = np.array([m[0] + verschil[0], m[1] + verschil[1], bron_z(m[2])])
        # Bal van de voet: het breedste punt van de voorzool.
        breed = []
        for y in np.arange(J["foot_" + kant][1] - 0.17, J["foot_" + kant][1] - 0.06, 0.005):
            q = co[(co[:, 2] < 0.04) & (co[:, 0] * k > 0) & (np.abs(co[:, 1] - y) < 0.004)][:, 0]
            breed.append((q.max() - q.min(), y, (q.max() + q.min()) / 2))
        top = max(b[0] for b in breed)
        plek = np.mean([b[1:] for b in breed if b[0] > top - 0.001], axis=0)
        J["ball_" + kant] = np.array([plek[1], plek[0], M["ball_" + kant][2]])

    # Romp en hals. Boven de borst telt de hals zelf: keel tot nek, zonder baard en haar.
    for bot in ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05"):
        m = M[bot]
        d = randen(co, bron_z(m[2])) - randen(b_romp, m[2], 0, 0.145, 0.02)
        if bot in ("pelvis", "spine_01"):  # gesp en batterij maken de rand ongelijk
            d = randen(co, 1.15) - randen(b_romp, bron_z(1.13), 0, 0.145, 0.02)
        J[bot] = np.array([m[0] + d[0], m[1] + d[1], bron_z(m[2])])
    nek = lambda c, z, dk: c[(np.abs(c[:, 2] - z) < dk) & (np.abs(c[:, 0]) < 0.012)][:, 1].max()
    achter = np.mean([nek(co, bron_z(z), 0.006) - nek(blok["LV01_romp"], z, 0.02) for z in (1.545, 1.56, 1.575)])
    # Voorkant: het gezicht (voorhoofd tussen de wenkbrauwen) tegenover het hoofd van het ruwe model.
    voor = lambda c, z, dk: c[(np.abs(c[:, 2] - z) < dk) & (np.abs(c[:, 0]) < 0.03)][:, 1].min()
    hoofd = np.mean([voor(co, z - haar + HOOGTE, 0.006) - voor(blok["LV01_hoofd"], z, 0.01) for z in (1.72, 1.735, 1.75)])
    neus = co[(np.abs(co[:, 2] - 1.665) < 0.02) & (np.abs(co[:, 0]) < 0.05)]
    neus = neus[neus[:, 1] < neus[:, 1].min() + 0.012][:, 0].mean()
    borst = M["spine_05"][1] - J["spine_05"][1]
    nek_d = (achter - borst) / 2  # de nek van Tripo is dunner dan die van het ruwe model: het midden telt, niet de rand
    for bot, d in (("neck_01", nek_d), ("neck_02", nek_d), ("head", (nek_d + hoofd) / 2)):
        m = M[bot]
        J[bot] = np.array([m[0] + (neus if bot == "head" else neus / 2), m[1] + d, bron_z(m[2])])

    # Armen.
    for kant, k in (("l", 1), ("r", -1)):
        c = M["clavicle_" + kant]
        J["clavicle_" + kant] = np.array([c[0] + J["spine_05"][0], c[1] + J["spine_05"][1] - M["spine_05"][1], bron_z(c[2])])
        ex, ez = ELLEBOOG[kant]
        px, pz = POLS[kant]
        richting = np.array([px - 0.18 * k, 0.0, pz - schouder_z])
        J["lowerarm_" + kant] = doorsnede(co, (ex, 0.0, ez), richting, 0.075)
        J["hand_" + kant] = doorsnede(co, (px, -0.04, pz), richting, 0.065)
        # Schouder: de as van de bovenarm (elleboog tot twee doorsneden onder de oksel) doorgetrokken tot de hoogte
        # van het gewricht.
        assen = [doorsnede(co, (x * k, 0.0, z), richting, 0.075) for x, z in ((0.235, 1.365), (0.252, 1.335))]
        midden = np.mean(assen, axis=0)
        r_as = midden - J["lowerarm_" + kant]
        op_as = midden + r_as * (schouder_z - midden[2]) / r_as[2]
        # Zijwaarts wijst die as te ver naar binnen (de deltaspier zit buitenom). De kop van de bovenarm ligt bij een
        # magere man ongeveer 4,8 cm binnen de buitenrand van de schouder: het midden tussen de twee telt.
        rand = (co[(np.abs(co[:, 2] - schouder_z) < 0.01) & (co[:, 0] * k > 0.155)][:, 0] * k).max()
        buiten = rand - 0.048
        J["upperarm_" + kant] = np.array([(op_as[0] + buiten * k) / 2, op_as[1], schouder_z])

    # Vingers van de linkerhand: diepte op de aangewezen plekken.
    H = {}
    hand = co[(co[:, 0] > 0.33) & (co[:, 2] < 1.10)]
    for vinger, punten in HAND_L.items():
        H[vinger] = []
        for x, z in punten:
            q = hand[np.hypot(hand[:, 0] - x, hand[:, 2] - z) < 0.006][:, 1]
            H[vinger].append([x, float((q.min() + q.max()) / 2), z])
    return J, hoogte, H


def bereid_voor(J, hoogte, H, manny):
    """Alle getallen die `vervorm` nodig heeft, als gewone lijsten (gaan mee in cijfers.json)."""
    M = {k: np.array(v["kop"]) for k, v in manny.items()}
    g = {"hoogte": [list(h) for h in hoogte], "armen": {}}
    # Zijwaartse en voorwaartse schuif van romp en benen, per hoogte.
    lijf = {}
    for kant in "lr":
        knopen = []
        for bot in ("foot_", "calf_", "thigh_"):
            knopen.append((J[bot + kant][2], *(M[bot + kant] - J[bot + kant])[:2]))
        d0 = knopen[0][1:]
        knopen = [(0.0, *d0), (0.10, *d0), (0.20, *d0)] + knopen[1:]
        lijf[kant] = [list(map(float, r)) for r in knopen]
    romp = [(J[b][2], *(M[b] - J[b])[:2]) for b in ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "clavicle_l", "neck_01", "neck_02", "head")]
    romp.append((HOOGTE, *romp[-1][1:]))
    g["benen"] = lijf
    g["romp"] = [list(map(float, r)) for r in romp]
    # Armen: gewrichten, en de stand van de hand uit pols en knokkels.
    Rh = assenstelsel(
        np.mean([H[v][0] for v in ("index", "middle", "ring", "pinky")], axis=0) - J["hand_l"],
        np.subtract(H["pinky"][0], H["index"][0]),
    )
    Dh = assenstelsel(
        np.mean([M[v + "_01_l"] for v in ("index", "middle", "ring", "pinky")], axis=0) - M["hand_l"],
        M["pinky_01_l"] - M["index_01_l"],
    )
    hand_l = Dh @ Rh.T
    spiegel = np.diag([-1.0, 1.0, 1.0])
    for kant in "lr":
        S, E, W = (J[b + kant] for b in ("upperarm_", "lowerarm_", "hand_"))
        s, e, w = (M[b + kant] for b in ("upperarm_", "lowerarm_", "hand_"))
        R_boven = draai_van_naar(E - S, e - s)
        # De onderarm neemt de stand van de bovenarm mee en buigt daarna in de elleboog, zonder extra draai.
        R_onder = draai_van_naar(R_boven @ eenheid(W - E), w - e) @ R_boven
        R_hand = hand_l if kant == "l" else spiegel @ hand_l @ spiegel
        # Draai van de hand om de as van de onderarm: die loopt geleidelijk op tussen elleboog en pols.
        as_, hoek = as_en_hoek(R_onder.T @ R_hand)
        ba = eenheid(W - E)
        torsie = 2 * math.atan2(float(as_ @ ba) * math.sin(hoek / 2), math.cos(hoek / 2))
        rest = draai(ba, torsie)[0].T @ R_onder.T @ R_hand
        g["armen"][kant] = {
            "bron": [S.tolist(), E.tolist(), W.tolist()],
            "doel": [s.tolist(), e.tolist(), w.tolist()],
            "R_boven": R_boven.tolist(),
            "R_onder": R_onder.tolist(),
            "torsie": float(torsie),
            "R_rest": rest.tolist(),  # wat de hand in de pols nog knikt
            "torsie_graden": math.degrees(torsie),
            "polsknik_graden": math.degrees(as_en_hoek(rest)[1]),
            "elleboogknik_graden": math.degrees(as_en_hoek(R_onder @ R_boven.T)[1]),
            "band_elleboog": 0.075 if kant == "l" else 0.030,
            "band_pols": 0.035 if kant == "l" else 0.020,
        }
    return g


def _lijfveld(p, g):
    x, y, z = p.T
    zk = np.array(g["hoogte"])
    uit = np.empty_like(p)
    uit[:, 2] = z + pchip(zk[:, 0], zk[:, 1] - zk[:, 0], np.clip(z, zk[0, 0], zk[-1, 0]))
    links = glad((x + 0.05) / 0.10)
    romp = np.array(g["romp"])
    for i in (0, 1):
        d = 0.0
        for kant, w in (("l", links), ("r", 1.0 - links)):
            k = np.concatenate([np.array(g["benen"][kant]), romp])
            d = d + w * pchip(k[:, 0], k[:, 1 + i], np.clip(z, k[0, 0], k[-1, 0]))
        uit[:, i] = p[:, i] + d
    return uit


def _armveld(p, a):
    """De arm als keten: rek langs elk segment, buiging rond elleboog en pols, torsie verdeeld over de onderarm."""
    S, E, W = (np.array(v) for v in a["bron"])
    s, e, w = (np.array(v) for v in a["doel"])
    Rb, Ro, Rr = (np.array(a[k]) for k in ("R_boven", "R_onder", "R_rest"))
    ub, uo = eenheid(E - S), eenheid(W - E)
    lb, lo = np.linalg.norm(E - S), np.linalg.norm(W - E)
    rb, ro = np.linalg.norm(e - s) / lb, np.linalg.norm(w - e) / lo

    # Rond de elleboog: (R, rek) glad van bovenarm naar onderarm, beide met de elleboog als vast punt.
    d = p - E
    t = d @ eenheid(ub + uo)
    b = glad(t / (2 * a["band_elleboog"]) + 0.5)
    as_, hoek = as_en_hoek(Ro @ Rb.T)
    langs_b = (d @ ub)[:, None] * ub * (rb - 1)
    langs_o = (d @ uo)[:, None] * uo * (ro - 1)
    q = d + langs_b * (1 - b)[:, None] + langs_o * b[:, None]
    # torsie langs de onderarm
    marge = 0.03
    phi = a["torsie"] * glad(((d @ uo) - marge) / (lo - marge - 0.015))
    q = np.einsum("nij,nj->ni", draai(uo, phi), q)
    q = q @ Rb.T
    voor_pols = e + np.einsum("nij,nj->ni", draai(as_, hoek * b), q)

    # Hand: star rond de pols; de rek van de onderarm houdt daar op.
    dw = p - W
    c = glad((dw @ uo) / (2 * a["band_pols"]) + 0.5)
    as_h, hoek_h = as_en_hoek(Rr)
    qh = np.einsum("nij,nj->ni", draai(as_h, hoek_h * c), dw)
    qh = qh + (dw @ uo)[:, None] * uo * (ro - 1) * (1 - c)[:, None]
    R_hand = Ro @ draai(uo, a["torsie"])[0]
    hand = w + qh @ R_hand.T
    return voor_pols * (1 - c)[:, None] + hand * c[:, None]


def vervorm(punten, g, stuk=400_000):
    """Verplaatst punten in de geplaatste ruimte (na `plaats_punten`) naar Manny's rustpose. Alleen numpy."""
    punten = np.asarray(punten, float)
    uit = np.empty_like(punten)
    for i in range(0, len(punten), stuk):
        p = punten[i : i + stuk]
        q = _lijfveld(p, g)
        for kant, k in (("l", 1.0), ("r", -1.0)):
            a = g["armen"][kant]
            S = np.array(a["bron"][0])
            x, z = p[:, 0] * k, p[:, 2]
            # De schouder zelf: wat romp en sleutelbeen moeten meegeven om het gewricht op zijn plek te krijgen.
            d = np.array(a["doel"][0]) - _lijfveld(S[None], g)[0]
            f = helling(x / 0.17) * glad((z - 1.22) / 0.25) * glad((1.63 - z) / 0.07)
            q = q + f[:, None] * d
            # Grens tussen romp en arm: door de schouder, en onder de oksel door de spleet tussen arm en romp.
            sx = S[0] * k
            grens = sx - 0.170 + np.interp(z, [0.90, 1.10, 1.20, 1.30, 1.40, 1.46], [0.30, 0.26, 0.215, 0.187, 0.172, 0.165])
            half = 0.045 - 0.025 * glad((1.46 - z) / 0.12)
            w = glad((x - grens) / (2 * half) + 0.5)
            w = w * glad((1.63 - z) / 0.05)  # haar boven de schouder hoort bij het hoofd
            m = w > 0
            if m.any():
                q[m] = q[m] * (1 - w[m])[:, None] + _armveld(p[m], a) * w[m][:, None]
        uit[i : i + stuk] = q
    return uit


# ---------------------------------------------------------------- delen

# Sneden in de geplaatste ruimte (voor de vervorming). Hals: een schuin vlak, voor onder de kin en boven de
# sleutelbeenderen, achter net boven de kraag. Schouder: x van de snede per hoogte, net buiten het armsgat.
HALS = ((-0.072, 1.555), (0.035, 1.581))  # (y, z) voor en achter
SCHOUDERSNEDE = ((1.28, -0.190), (1.33, -0.176), (1.37, -0.150), (1.40, -0.128), (1.45, -0.113), (1.60, -0.106))
# Hartlijn van de kabel tussen schouder en batterij: (x, y, z), gemeten in horizontale doorsneden.
KABEL = (
    (-0.1445, -0.0170, 1.115),
    (-0.1440, -0.0170, 1.130),
    (-0.1330, -0.0180, 1.160),
    (-0.1245, -0.0135, 1.200),
    (-0.1256, -0.0120, 1.240),
    (-0.1320, -0.0150, 1.280),
    (-0.1345, -0.0145, 1.320),
    (-0.1400, -0.0106, 1.360),
    (-0.1430, -0.0080, 1.400),
)
KABEL_STRAAL = 0.0105


def las(ruw):
    """Tripo splitst punten op UV-naden. Geeft per punt een nummer dat op zo'n naad gelijk is."""
    rij = np.ascontiguousarray(ruw.astype(np.float32))
    _, eerste, nummer = np.unique(rij.view([("", rij.dtype)] * 3).ravel(), return_index=True, return_inverse=True)
    return nummer.ravel(), eerste


def randen_van(tri, n):
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]).astype(np.int64)
    e.sort(axis=1)
    return e[:, 0] * n + e[:, 1]


def eilanden(tri, n):
    """Samenhangende stukken van een set driehoeken: per punt het laagste puntnummer van zijn stuk."""
    k = np.unique(randen_van(tri, n))
    a, b = k // n, k % n
    lab = np.arange(n)
    while True:
        la, lb = lab[a], lab[b]
        d = la != lb
        if not d.any():
            return lab
        m = np.minimum(la[d], lb[d])
        np.minimum.at(lab, la[d], m)
        np.minimum.at(lab, lb[d], m)
        while True:
            nieuw = lab[lab]
            if (nieuw == lab).all():
                break
            lab = nieuw


def normalen(co, tri):
    a, b, c = (co[tri[:, i]] for i in range(3))
    f = np.cross(b - a, c - a)
    n = np.zeros((len(co), 3))
    for k in range(3):
        for i in range(3):
            n[:, i] += np.bincount(tri[:, k], f[:, i], len(co))
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)


def snijvelden(co):
    """Afstand tot de twee sneden, positief aan de kant van hoofd en robotarm."""
    (y0, z0), (y1, z1) = HALS
    schuin = (z1 - z0) / (y1 - y0)
    hals = (co[:, 2] - z0 - schuin * (co[:, 1] - y0)) / math.hypot(1, schuin)
    s = np.array(SCHOUDERSNEDE)
    arm = pchip(s[:, 0], s[:, 1], np.clip(co[:, 2], s[0, 0], s[-1, 0])) - co[:, 0]
    laag = np.clip(s[0, 0] - co[:, 2], 0.0, None)  # onder de oksel wijkt de grens met de arm mee naar buiten
    return hals, arm - 0.55 * np.minimum(laag, 0.20)


def verdeel(co, tri_las):
    """Deel per driehoek: 0 lichaam, 1 hoofd, 2 robotarm. `co` en `tri_las` zijn de gelaste punten en driehoeken."""
    n = len(co)
    hals, arm = snijvelden(co)
    f_hals, f_arm = hals[tri_las].mean(1), arm[tri_las].mean(1)
    deel = np.zeros(len(tri_las), np.int8)
    boven = np.where(f_hals > 0)[0]
    lab = eilanden(tri_las[boven], n)
    top = lab[int(np.argmax(co[:, 2]))]
    deel[boven[lab[tri_las[boven, 0]] == top]] = 1
    deel[(deel == 0) & (f_arm > 0)] = 2
    # Kabel: punten vlak bij de hartlijn waarvan de normaal van de hartlijn af wijst (het hemd wijst ernaartoe).
    N = normalen(co, tri_las)
    lijn = np.array(KABEL)
    m = (co[:, 2] > lijn[0, 2]) & (co[:, 2] < lijn[-1, 2]) & (np.abs(co[:, 0] + 0.135) < 0.04) & (np.abs(co[:, 1]) < 0.04)
    p = co[m]
    beste, straal = np.full(len(p), 9.0), np.zeros((len(p), 3))
    for a, b in zip(lijn[:-1], lijn[1:]):
        t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        d = p - (a + t[:, None] * (b - a))
        r = np.linalg.norm(d, axis=1)
        dicht = r < beste
        beste[dicht], straal[dicht] = r[dicht], d[dicht]
    kabel = np.zeros(n, bool)
    kabel[np.where(m)[0]] = (beste < KABEL_STRAAL) & ((straal * N[m]).sum(1) > 0.35 * beste)
    deel[(deel == 0) & (kabel[tri_las].sum(1) >= 2)] = 2
    # Losse snippers (haarpunten onder het vlak, klinknagels over de snede) gaan naar het deel waaraan ze vastzitten.
    for _ in range(3):
        anders = 0
        rand = randen_van(tri_las, n)
        van = np.tile(np.arange(len(tri_las)), 3)
        o = np.argsort(rand, kind="stable")
        rand, van = rand[o], van[o]
        paar = np.where((rand[1:] == rand[:-1]) & (deel[van[1:]] != deel[van[:-1]]))[0]
        fa, fb = van[paar], van[paar + 1]
        for d in range(3):
            mijn = np.where(deel == d)[0]
            stuk = eilanden(tri_las[mijn], n)
            per = np.full(len(tri_las), -1, np.int64)
            per[mijn] = stuk[tri_las[mijn, 0]]
            num, tel = np.unique(per[mijn], return_counts=True)
            groot = num[np.argmax(tel)]
            buur = {}
            for x, y in ((fa, fb), (fb, fa)):
                s = (deel[x] == d) & (per[x] != groot)
                for i, b in zip(per[x[s]], deel[y[s]]):
                    buur.setdefault(int(i), []).append(int(b))
            for i, b in buur.items():
                deel[per == i] = np.bincount(b).argmax()
                anders += 1
            if buur:
                break
        if not anders:
            break
    return deel


def snede_glad(co, tri_las, deel):
    """Schuift de punten op de snijlijn naar het snijvlak (minder dan een randlengte), zodat de rand glad is."""
    n = len(co)
    velden = snijvelden(co)
    uit = co.copy()
    hoort = [np.zeros(n, bool) for _ in range(3)]
    for d in range(3):
        hoort[d][tri_las[deel == d].ravel()] = True
    N = normalen(co, tri_las)
    verst = 0.0
    for d, f in ((1, velden[0]), (2, velden[1])):
        i = np.where(hoort[d] & hoort[0] & (np.abs(f) < 0.0015))[0]
        h = 1e-4
        g = np.stack([(snijvelden(co[i] + np.eye(3)[a] * h)[d - 1] - f[i]) / h for a in range(3)], axis=1)
        g -= (g * N[i]).sum(1)[:, None] * N[i]
        gg = (g * g).sum(1)
        stap = -f[i][:, None] * g / np.maximum(gg, 0.25)[:, None]
        uit[i] += stap
        verst = max(verst, float(np.linalg.norm(stap, axis=1).max()))
    return uit, verst


def lussen(tri_las, n):
    """Open randen van een deel (na lassen op UV-naden) en het aantal gesloten lussen met hun lengte in randen."""
    k, tel = np.unique(randen_van(tri_las, n), return_counts=True)
    k = k[tel == 1]
    a, b = k // n, k % n
    pt, idx = np.unique(np.concatenate([a, b]), return_inverse=True)
    lab = np.arange(len(pt))
    a, b = idx[: len(a)], idx[len(a) :]
    while len(a):
        la, lb = lab[a], lab[b]
        if (la == lb).all():
            break
        m = np.minimum(la, lb)
        np.minimum.at(lab, la, m)
        np.minimum.at(lab, lb, m)
        lab = lab[lab]
    if not len(a):
        return 0, [], []
    num, tel = np.unique(lab[a], return_counts=True)
    o = np.argsort(-tel)
    return len(k), tel[o].tolist(), [pt[num[i]] for i in o]


# ---------------------------------------------------------------- Blender

DELEN = ("LV01_T_lichaam", "LV01_T_hoofd", "LV01_T_robotarm")
COLLECTIE, COLLECTIE_RUW = "LV01_tripo_lichaam", "LV01_tripo_lichaam_ruw"


class Paden:
    def __init__(self, map_lichaam, basis):
        self.basis = basis
        self.bron = os.path.join(map_lichaam, "tripo_ruw.blend")
        self.werk = os.path.join(map_lichaam, "werk", "stappen")
        self.uit = os.path.join(map_lichaam, "uit")
        self.blend = os.path.join(self.uit, "lichaam_tripo_v1.blend")
        self.beelden = os.path.join(self.uit, "beelden")
        self.cijfers = os.path.join(self.uit, "cijfers.json")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)

    def npy(self, naam):
        return os.path.join(self.werk, naam + ".npy")

    def lees(self):
        return json.load(open(self.cijfers, encoding="utf-8")) if os.path.isfile(self.cijfers) else {}

    def schrijf(self, **deel):
        alles = self.lees()
        alles.update(deel)
        with open(self.cijfers, "w", encoding="utf-8") as f:
            json.dump(alles, f, indent=1, ensure_ascii=False)


def _haal(verz, veld, breedte, soort):
    a = np.empty(len(verz) * breedte, soort)
    verz.foreach_get(veld, a)
    return a.reshape(-1, breedte) if breedte > 1 else a


def _bron_mesh():
    import bpy

    return max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))


def stap_plaats(p):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    ob = _bron_mesh()
    ruw = _haal(ob.data.vertices, "co", 3, np.float32)
    ruw = (ruw @ np.array(ob.matrix_world)[:3, :3].T + np.array(ob.matrix_world)[:3, 3]).astype(np.float32)
    np.save(p.npy("ruw"), ruw)
    np.save(p.npy("tri"), _haal(ob.data.loops, "vertex_index", 1, np.int32).reshape(-1, 3))
    bpy.ops.wm.open_mainfile(filepath=p.basis)
    dg = bpy.context.evaluated_depsgraph_get()
    blok = {}
    for o in bpy.data.collections["LV01_blockout"].all_objects:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            m = e.to_mesh()
            mw = np.array(e.matrix_world)
            blok[o.name] = _haal(m.vertices, "co", 3, np.float32) @ mw[:3, :3].T + mw[:3, 3]
            e.to_mesh_clear()
    np.savez(os.path.join(p.werk, "blok.npz"), **blok)
    arm = bpy.data.objects["Armature"]
    manny = {b.name: {"kop": list(arm.matrix_world @ b.head_local), "ouder": b.parent.name if b.parent else None} for b in arm.data.bones}
    json.dump(manny, open(os.path.join(p.werk, "manny.json"), "w"))
    pl = bepaal_plaatsing(ruw.astype(float), blok)
    co = plaats_punten(ruw.astype(float), pl)
    p.schrijf(plaatsing=pl, afmeting_geplaatst_m=(co.max(0) - co.min(0)).tolist())
    print("plaats:", pl)


def _gegevens(p):
    ruw = np.load(p.npy("ruw"))
    blok = dict(np.load(os.path.join(p.werk, "blok.npz")))
    manny = json.load(open(os.path.join(p.werk, "manny.json")))
    return ruw, plaats_punten(ruw.astype(float), p.lees()["plaatsing"]), blok, manny


def stap_gewrichten(p):
    _, co, blok, manny = _gegevens(p)
    J, hoogte, H = meet_gewrichten(co, blok, manny)
    g = bereid_voor(J, hoogte, H, manny)
    na = vervorm(np.array(list(J.values())), g)
    tabel = {}
    for (bot, bron), n in zip(J.items(), na):
        m = np.array(manny[bot]["kop"])
        tabel[bot] = {
            "tripo_cm": (bron * 100).round(1).tolist(),
            "manny_cm": (m * 100).round(1).tolist(),
            "verschil_voor_cm": ((bron - m) * 100).round(1).tolist(),
            "afstand_voor_cm": round(float(np.linalg.norm(bron - m) * 100), 1),
            "afstand_na_cm": round(float(np.linalg.norm(n - m) * 100), 2),
        }
        print(f"{bot:14s} voor {tabel[bot]['afstand_voor_cm']:5.1f} {tabel[bot]['verschil_voor_cm']}  na {tabel[bot]['afstand_na_cm']}")
    vingers = {}
    for v, punten in H.items():
        q = vervorm(np.array(punten), g)
        botten = (("_02_l" if v == "thumb" else "_01_l"), "_03_l")
        m = [np.array(manny[v + b]["kop"]) for b in botten]
        # Manny heeft geen bot in de vingertop: zijn top ligt ongeveer 2,2 cm voorbij het laatste gewricht.
        vorig = np.array(manny[v + "_02_l"]["kop"])
        top = m[1] + eenheid(m[1] - vorig) * 0.022
        vingers[v] = {
            "knokkel_van_" + v + botten[0] + "_cm": round(float(np.linalg.norm(q[0] - m[0]) * 100), 1),
            "top_van_" + v + "_03_l_cm": round(float(np.linalg.norm(q[1] - m[1]) * 100), 1),
            "top_van_geschatte_top_cm": round(float(np.linalg.norm(q[1] - top) * 100), 1),
            "lengte_tripo_cm": round(float(np.linalg.norm(q[1] - q[0]) * 100), 1),
            "lengte_manny_geschat_cm": round(float(np.linalg.norm(vorig - m[0]) + np.linalg.norm(m[1] - vorig) + 0.022) * 100, 1),
        }
        print(v, vingers[v])
    p.schrijf(gewrichten=tabel, vingers_links=vingers, vervorming=g)


def stap_op_manny(p):
    _, co, _, _ = _gegevens(p)
    na = vervorm(co, p.lees()["vervorming"])
    np.save(p.npy("na"), na.astype(np.float32))
    tri = np.load(p.npy("tri"))
    a0, a1 = co[tri], na[tri]
    l0 = np.linalg.norm(a0[:, 1] - a0[:, 0], axis=1)
    rek = (np.linalg.norm(a1[:, 1] - a1[:, 0], axis=1) / np.maximum(l0, 1e-9))[l0 > 1e-4]
    # Vouwen: de afgeleide van de vervorming heeft overal een positieve determinant als er niets omklapt.
    h, g = 1e-4, p.lees()["vervorming"]
    i = np.arange(0, len(co), 5)
    J = np.stack([(vervorm(co[i] + np.eye(3)[k] * h, g) - na[i]) / h for k in range(3)], axis=2)
    det = np.linalg.det(J)
    maat = {
        "rek_randen_percentiel_0.1_1_50_99_99.9": np.percentile(rek, [0.1, 1, 50, 99, 99.9]).round(3).tolist(),
        "volumefactor_min_mediaan_max": [round(float(v), 3) for v in (det.min(), np.median(det), det.max())],
        "omgeklapte_punten": int((det <= 0).sum()),
        "plek_kleinste_volumefactor_m": co[i[int(det.argmin())]].round(3).tolist(),
    }
    print("op_manny:", maat)
    p.schrijf(vervorming_maat=maat)


def _nieuwe_mesh(naam, co, tri, uv, normaal, materiaal):
    import bpy

    pt, idx = np.unique(tri.ravel(), return_inverse=True)
    me = bpy.data.meshes.new(naam)
    me.vertices.add(len(pt))
    me.vertices.foreach_set("co", co[pt].astype(np.float32).ravel())
    me.loops.add(len(idx))
    me.loops.foreach_set("vertex_index", idx.astype(np.int32).ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set("loop_start", np.arange(0, len(idx), 3, dtype=np.int32))
    me.update(calc_edges=True)
    laag = me.uv_layers.new(name="UVMap", do_init=False)
    laag.data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.materials.append(materiaal)
    me.polygons.foreach_set("use_smooth", np.ones(len(tri), bool))
    me.normals_split_custom_set_from_vertices(normaal[pt].astype(np.float32))
    ob = bpy.data.objects.new(naam, me)
    return ob


def stap_delen(p):
    import bpy

    ruw, co, _, _ = _gegevens(p)
    g = p.lees()["vervorming"]
    tri, na = np.load(p.npy("tri")), np.load(p.npy("na")).astype(float)
    nummer, eerste = las(ruw)
    tl, cl = nummer[tri], co[eerste]
    deel = verdeel(cl, tl)
    np.save(p.npy("deel"), deel)
    glad_, verst = snede_glad(cl, tl, deel)
    bewogen = np.any(glad_ != cl, axis=1)
    nl = na[eerste]
    nl[bewogen] = vervorm(glad_[bewogen], g)
    na = nl[nummer]
    normaal = normalen(nl, tl)[nummer]
    tellingen = {"snijrand_hoogstens_verschoven_mm": round(verst * 1000, 2)}
    for d, naam in enumerate(DELEN):
        t = tl[deel == d]
        n_open, lus, _ = lussen(t, len(nl))
        stuk = eilanden(t, len(nl))
        tellingen[naam] = {
            "punten_in_bestand": int(len(np.unique(tri[deel == d]))),
            "punten_gelast": int(len(np.unique(t))),
            "driehoeken": int(len(t)),
            "open_randen": int(n_open),
            "lussen_in_randen": lus,
            "losse_stukken": int(len(np.unique(stuk[t[:, 0]]))),
        }
        print(naam, tellingen[naam])
    del cl, glad_, nl

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    ob = _bron_mesh()
    me = ob.data
    uv = _haal(me.uv_layers[0].data, "uv", 2, np.float32)
    mat = me.materials[0]
    # De ruwe versie is de bron zelf, met alleen de plaatsing in haar punten.
    ob.matrix_world.identity()
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    ob.name = me.name = "LV01_T_ruw"
    sc = bpy.context.scene
    for c in (COLLECTIE, COLLECTIE_RUW):
        sc.collection.children.link(bpy.data.collections.new(c))
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    bpy.data.collections[COLLECTIE_RUW].objects.link(ob)
    uv = uv.reshape(-1, 3, 2)
    for d, naam in enumerate(DELEN):
        m = deel == d
        bpy.data.collections[COLLECTIE].objects.link(_nieuwe_mesh(naam, na, tri[m], uv[m], normaal, mat))
    verborgen = bpy.data.collections[COLLECTIE_RUW]
    verborgen.hide_render = verborgen.hide_viewport = True
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=p.blend, compress=True)
    p.schrijf(delen=tellingen)


def stap_toepassen(p, bron, doel):
    """Zelfde plaatsing en vervorming op elke mesh van een ander bestand in dezelfde ruwe Tripo-ruimte."""
    import bpy

    c = p.lees()
    bpy.ops.wm.open_mainfile(filepath=bron)
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        co = _haal(ob.data.vertices, "co", 3, np.float32).astype(float)
        mw = np.array(ob.matrix_world)
        co = vervorm(plaats_punten(co @ mw[:3, :3].T + mw[:3, 3], c["plaatsing"]), c["vervorming"])
        ob.parent = None
        ob.matrix_world.identity()
        ob.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
        ob.data.update()
        print("vervormd:", ob.name, co.min(0).round(3), co.max(0).round(3))
    bpy.ops.wm.save_as_mainfile(filepath=doel, compress=True)


# ---------------------------------------------------------------- beelden

# naam: (midden in de geplaatste ruimte, halve breedte, [kijkhoeken in graden: 0 voor, 90 zijn linkerkant, 180 achter])
DICHTBIJ = {
    "schouder_links": ((0.16, -0.01, 1.42), 0.17, (0, 50, 180)),
    "schouder_rechts": ((-0.16, -0.01, 1.42), 0.17, (0, -50, 180)),
    "kruis_heupen": ((0.0, -0.04, 0.95), 0.24, (0, 180)),
    "knieen": ((0.0, -0.03, 0.53), 0.25, (0, 90)),
    "elleboog_links": ((0.30, -0.01, 1.24), 0.14, (0, 90, 180)),
    "hand_links": ((0.44, -0.06, 0.97), 0.16, (0, 90, 180)),
    "laarzen": ((0.0, -0.04, 0.17), 0.25, (0, 90)),
}
SKELET_WEG = ("root", "interaction", "center_of_mass")


def _panelen(p, silhouet, toon):
    """Panelen en IoU. De zijbeelden tonen hangende armen: daar tellen ook twee banden zonder onderarmen en handen."""
    import bpy

    iou = {}
    for beeld in ("A_voor", "A_achter", "A_links", "A_rechts"):
        ref = silhouet.masker_referentie(beeld)
        schaal, _, _, _, onder, _, _ = silhouet._vlak(beeld, silhouet.bord.HOOGTE)
        z = (onder - np.arange(len(ref))) * schaal
        for label, col in (("blockout", "LV01_blockout"), ("geplaatst", COLLECTIE_RUW), ("op_manny", COLLECTIE)):
            stam = os.path.join(p.werk, f"{beeld}_{label}")
            if label == "blockout":
                c = silhouet.vergelijk(beeld, col, stam + "_overlay.png")
            else:
                pad = os.path.join(p.beelden, f"paneel_{beeld}_{label}.jpg")
                c = toon.paneel(beeld, col, pad, armature="Armature")
                for rest in ("_overlay.png", "_overlay_masker.png"):
                    os.replace(pad[:-4] + rest, stam + rest)
            im = bpy.data.images.load(stam + "_overlay_masker.png", check_existing=False)
            model = silhouet._pixels(im)[:, :, 3] > 0.5
            bpy.data.images.remove(im)
            uit = {k: c[k] for k in ("iou_alles", "iou_romp_en_benen")}
            if beeld in ("A_links", "A_rechts"):
                for naam, laag, hoog in (("iou_benen_tot_0.80", 0.0, 0.80), ("iou_romp_1.22_tot_1.45", 1.22, 1.45)):
                    m = (z >= laag) & (z <= hoog)
                    uit[naam] = round(silhouet._iou(ref[m], model[m]), 3)
            iou.setdefault(beeld, {})[label] = uit
            print(beeld, label, uit, flush=True)
    p.schrijf(iou=iou)


def stap_beelden(p, wat=("panelen", "rondom", "dichtbij")):
    import bpy

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault("LV01_ENGINE", "CYCLES")
    import silhouet
    import toon

    bpy.ops.wm.open_mainfile(filepath=p.basis)
    with bpy.data.libraries.load(p.blend, link=False) as (van, naar):
        naar.collections = [COLLECTIE, COLLECTIE_RUW]
    sc = bpy.context.scene
    for c in (COLLECTIE, COLLECTIE_RUW):
        k = bpy.data.collections[c]
        sc.collection.children.link(k)
        k.hide_render = k.hide_viewport = False
    manny = json.load(open(os.path.join(p.werk, "manny.json")))
    g = p.lees()["vervorming"]
    tijdelijk = os.path.join(p.werk, "beeld.png")

    if "panelen" in wat:
        _panelen(p, silhouet, toon)

    # Eigen opstelling: egaal licht met een strijklicht dat met de camera meedraait.
    sc.render.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", 24, True
    sc.render.use_persistent_data = True
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
    sc.world = bpy.data.worlds.new("LT_wereld")
    sc.world.use_nodes = True
    achtergrond = sc.world.node_tree.nodes["Background"].inputs
    achtergrond["Color"].default_value = (0.7, 0.7, 0.72, 1)
    zon = bpy.data.objects.new("LT_zon", bpy.data.lights.new("LT_zon", "SUN"))
    zon.data.angle = 0.1
    cam = bpy.data.objects.new("LT_cam", bpy.data.cameras.new("LT_cam"))
    cam.data.type = "ORTHO"
    for o in (zon, cam):
        sc.collection.objects.link(o)
    sc.camera = cam
    grijs = bpy.data.materials.new("LT_grijs")
    grijs.use_nodes = True
    bsdf = grijs.node_tree.nodes["Principled BSDF"].inputs
    bsdf["Base Color"].default_value, bsdf["Roughness"].default_value = (0.5, 0.5, 0.5, 1), 0.75
    from mathutils import Vector

    def neem(col, midden, half, hoek, tex, px, hoogte=None):
        for o in bpy.data.objects:
            if o.type == "MESH":
                o.hide_render = o.name not in {q.name for q in bpy.data.collections[col].objects}
        a = math.radians(hoek)
        weg = Vector((math.sin(a), -math.cos(a), 0.0))
        cam.location = Vector([float(v) for v in midden]) + weg * 4
        cam.rotation_euler = (math.pi / 2, 0, a)
        sc.render.resolution_x, sc.render.resolution_y = px, hoogte or px
        cam.data.ortho_scale = 2 * half
        b = a + math.radians(-35 if tex else -68)
        zon.rotation_euler = Vector((math.sin(b), -math.cos(b), 0.7)).to_track_quat("Z", "Y").to_euler()
        zon.data.energy = 2.2 if tex else 3.4
        achtergrond["Strength"].default_value = 0.9 if tex else 0.35
        sc.view_layers[0].material_override = None if tex else grijs
        sc.render.filepath = tijdelijk
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tijdelijk, check_existing=False)
        d = silhouet._pixels(im)[:, :, :3].copy()
        bpy.data.images.remove(im)
        return d

    def bewaar(d, naam):
        h, b = d.shape[:2]
        v = np.ones((h, b, 4), np.float32)
        v[:, :, :3] = d
        im = bpy.data.images.new("LT_uit", b, h, alpha=False)
        im.pixels.foreach_set(v[::-1].ravel())
        im.filepath_raw, im.file_format = os.path.join(p.beelden, naam + ".jpg"), "JPEG"
        im.save()
        bpy.data.images.remove(im)
        print(naam, flush=True)

    if "rondom" in wat:
        midden = (0.0, -0.05, 0.905)
        for tex in (False, True):
            rij = [neem(COLLECTIE, midden, 0.94, h, tex, 900, 1400) for h in range(0, 360, 45)]
            soort = "tex" if tex else "grijs"
            for h, d in zip(range(0, 360, 45), rij):
                bewaar(d, f"rondom_{soort}_{h:03d}")
            klein = [d[::2, ::2] for d in rij]
            bewaar(np.concatenate([np.concatenate(klein[:4], 1), np.concatenate(klein[4:], 1)], 0), f"rondom_{soort}_blad")

        # Skelet door het lichaam: voor en zijn linkerkant.
        paneel = []
        for h in (0, 90):
            d = neem(COLLECTIE, midden, 0.94, h, False, 1000, 1400) * 0.6 + 0.35
            a, m_px = math.radians(h), 1.88 / 1400
            P = {}
            for n, b in manny.items():
                q = np.array(b["kop"]) - midden
                P[n] = (500 + (q[0] * math.cos(a) + q[1] * math.sin(a)) / m_px, 700 - q[2] / m_px)
            toon_bot = [n for n in manny if not n.startswith("ik_") and n not in SKELET_WEG and "twist" not in n]
            for n in toon_bot:
                o = manny[n]["ouder"]
                if o in toon_bot:
                    for s in (-1, 0, 1):
                        silhouet._lijn(d, (P[o][0] + s, P[o][1]), (P[n][0] + s, P[n][1]), (0.9, 0.1, 0.05))
                        silhouet._lijn(d, (P[o][0], P[o][1] + s), (P[n][0], P[n][1] + s), (0.9, 0.1, 0.05))
            for n in toon_bot:
                x, y = (int(round(v)) for v in P[n])
                r = 2 if any(v in n for v in ("index", "middle", "ring", "pinky", "thumb")) else 4
                d[y - r : y + r + 1, x - r : x + r + 1] = (0.0, 0.1, 0.8)
            paneel.append(d)
        bewaar(np.concatenate(paneel, 1), "skelet_door_lichaam")

    # Van dichtbij: per kijkhoek een rij met grijs voor, grijs na, textuur voor, textuur na.
    for naam, (plek, half, hoeken) in DICHTBIJ.items() if "dichtbij" in wat else ():
        na = vervorm(np.array([plek]), g)[0]
        rijen = {}
        for col, m in ((COLLECTIE_RUW, plek), (COLLECTIE, na)):
            for tex in (False, True):
                for h in hoeken:
                    rijen[h, tex, col] = neem(col, m, half, h, tex, 560)
        blad = [np.concatenate([rijen[h, t, c] for t in (False, True) for c in (COLLECTIE_RUW, COLLECTIE)], 1) for h in hoeken]
        bewaar(np.concatenate(blad, 0), "dichtbij_" + naam)


STAPPEN = {
    "plaats": stap_plaats,
    "gewrichten": stap_gewrichten,
    "op_manny": stap_op_manny,
    "delen": stap_delen,
    "beelden": stap_beelden,
}


def main(argv):
    p = Paden(os.path.abspath(argv[0]), os.path.abspath(argv[1]))
    if argv[2:3] == ["toepassen"]:
        return stap_toepassen(p, *argv[3:5])
    for stap in argv[2:] or list(STAPPEN):
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        STAPPEN[stap](p, *([wat.split(",")] if wat else []))


if __name__ == "__main__":
    main(sys.argv[1:])
