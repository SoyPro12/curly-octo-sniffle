"""Afwerking (v6b): één laag oud metaal over elk metaalmateriaal van de arm, na de bouw van de delen. Maakt geen objecten.

De blinde keuring van ronde 2 noemde v4 "één roest over alles", met "slijtage alleen in de verf". De laag van v4 legde op
elk metaal dezelfde drie dingen. Deze laag maakt verschil per soort, per plaats en per stuk (groep "afwerking"):

  1. grond     vijf metalen (SOORT): blank grijs staal, bronsbruin staal, oranje doorgeroest staal, geel messing, rood koper;
               elk met zijn eigen ruwheid. Staal en ijzer roesten, messing en koper lopen aan (donker, met wat groen in naden)
  2. tekening  per stuk (STUKKEN): gepoetst, zwart gebrand, met verfresten, roestiger of juist een later vervangstuk
  3. roest     in vlekken en in strepen langs +X (zo loopt het water als de arm hangt); onder bouten een eigen streep
  4. vuil      donker en dof in holtes en naden
  5. blank     smalle gladde zones waar iets schuift: rond elk gewricht (GEWRICHT) en waar een klem op een buis zit (KLEMRANDEN)
  6. sleet     blank metaal op een rand smaller dan een millimeter
  7. vet       in de spleet van elk scharnier: bijna zwart, glanzend, met stof erin; eromheen een korst van oud vet (koek)
  8. eigen     grote vlakken (EIGEN) krijgen elk hun krassen, een verkleurde plek en een deuk op een vaste plaats

Hoe de laag weet waar ze is: elke mesh krijgt het attribuut aw_pos (de plaats in de bouwruimte, dus ook juist als de arm
in een andere stand staat) en elk object een paar eigenschappen aw_* (zijn gewrichten, de bouten boven een streep, zijn
tekening). De groep leest die met Attribute-nodes. Een object zonder zo'n eigenschap krijgt nul: dan gebeurt er niets.
De kogel van de schouder en de lamp krijgen de laag niet.
v6b, voor het beeld van op afstand: de banden bijna zwart met blanke randen (aw_bloot houdt de sleet op een donker stuk vast),
de grote buizen rustig grijsbruin met een glimlijn en roest in spikkels (aw_pijp), knokkels en vingertoppen blank (aw_bloot).
Doel in cijfers: tools/sheet_meting.py (helderheid van de sheet) en tools/kleur_meting.py (de soorten onderling).
Alles procedureel en voor Cycles (de nodes Ambient Occlusion en Bevel). De spelversie krijgt later gebakken textures.
"""
import math
import re

import armkit
import bpy
import kit
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# Kleuren lineair. donker/licht: de grond; metaal en ruw van de grond; blank: kleur van het blote metaal; sleet: hoe blank de
# randen. vlek: hoeveel van het vlak roest (staal) of aanslag (messing, koper) draagt, met drie kleuren (rand, midden, kern),
# de ruwheid en hoeveel metaal er doorheen schijnt. groen: aanslag in naden en rond bussen.
IJZER = ((0.024, 0.0105, 0.005), (0.094, 0.041, 0.015), (0.175, 0.076, 0.024))
# Ronde 3 van de keuring: "blank chroom, helgele messing, egaal oranje koper". Gemeten op het schouderbeeld lag ons koper
# op (114, 57, 20) waar de sheet alles binnen een warm bruin houdt (rood : groen : blauw ongeveer 1 : 0,76 : 0,6). Koper
# en messing zijn daarom minder verzadigd en ruwer, en staal, messing en koper hebben elk meer vlekken.
SOORT = {
    "staal_grijs": dict(donker=(0.040, 0.033, 0.026), licht=(0.120, 0.098, 0.076), metaal=1.0, ruw=0.42, blank=(0.36, 0.31, 0.25), sleet=0.75,
                        vlek=0.36, vkleur=IJZER, vruw=0.60, vmetaal=0.30, groen=0.0),
    "roest_staal": dict(donker=(0.032, 0.0225, 0.0145), licht=(0.112, 0.079, 0.051), metaal=0.92, ruw=0.47, blank=(0.40, 0.33, 0.255), sleet=0.85,
                        vlek=0.34, vkleur=IJZER, vruw=0.74, vmetaal=0.25, groen=0.0),
    "roest_zwaar": dict(donker=(0.034, 0.0160, 0.0075), licht=(0.098, 0.047, 0.0195), metaal=0.45, ruw=0.74, blank=(0.33, 0.235, 0.155), sleet=0.55,
                        vlek=0.82, vkleur=((0.030, 0.0135, 0.006), (0.086, 0.043, 0.0185), (0.158, 0.073, 0.0265)), vruw=0.86, vmetaal=0.15, groen=0.0),
    "messing_dof": dict(donker=(0.042, 0.0280, 0.0140), licht=(0.096, 0.0660, 0.0360), metaal=1.0, ruw=0.44, blank=(0.33, 0.240, 0.145), sleet=0.80,
                        vlek=0.50, vkleur=((0.021, 0.0165, 0.006), (0.055, 0.035, 0.014), (0.040, 0.029, 0.014)), vruw=0.50, vmetaal=0.75, groen=0.12),
    "koper_roest": dict(donker=(0.050, 0.0220, 0.0120), licht=(0.140, 0.060, 0.025), metaal=1.0, ruw=0.46, blank=(0.33, 0.165, 0.078), sleet=0.70,
                        vlek=0.60, vkleur=((0.026, 0.0095, 0.005), (0.070, 0.025, 0.011), (0.036, 0.058, 0.041)), vruw=0.55, vmetaal=0.70, groen=0.70),
}
# Gemiddelde helderheid van het patroon dat de bouwers per soort maken (gemeten in ronde 1). Zet dat patroon rond 1; het telt
# maar voor een kwart mee in licht en donker, dus een bouwer die ernaast zit verschuift het beeld nauwelijks.
BOUWER = {"roest_staal": 0.045, "roest_zwaar": 0.040, "staal_grijs": 0.080, "messing_dof": 0.090, "koper_roest": 0.055, "rubber_oud": 0.008}
RUBBER = (0.011, 0.009, 0.007)
KLAAR = "kogel"               # het kogelstaal komt af uit 10_schouderbasis (donker, vettig, roest in de groeven): alleen meetellen
GEEN_METAAL = ("lamp", "glas", "gloei", "leer", "draad", "vet", "rubber", "romp", "manny", "bot_", "clay", "huid")
PIJP_DONKER, PIJP_LICHT = (0.040, 0.0295, 0.0205, 1), (0.092, 0.0690, 0.0480, 1)      # de buizen van de sheet: warm grijsbruin
BELICHTING = -0.6            # alleen de gewone previews; tools/keur_beelden.py zet zijn eigen licht


def soort(m):
    """Welke soort is dit materiaal? None: geen metaal van de arm, blijft zoals het is."""
    naam = m.name.lower()
    if "kogelstaal" in naam or "kogelbasis" in naam:
        return KLAAR
    if "dop_oud" in naam:                                      # de vingertoppen: op de sheet blanke metalen knoppen
        return "roest_staal"
    if any(w in naam for w in GEEN_METAAL) and not any(s in naam for s in SOORT):
        return None
    for s in SOORT:
        if s in naam:
            return s
    if "messing" in naam or "brons" in naam:
        return "messing_dof"
    if "koper" in naam:
        return "koper_roest"
    b = bsdf_van(m)
    if b is None:
        return None
    s = b.inputs["Metallic"]
    return "roest_staal" if s.links or s.default_value > 0.3 else None      # een eigen materiaal van een bouwer (las, plaat)


def bsdf_van(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None


# ---------- wat er per stuk anders is ----------
# naam (regex) -> extra vlekken, glans (gepoetst in de lengte), helderheid van de grond; daarna verf: kleur en hoeveel er nog zit
STUKKEN = [
    (r"nagel|bout", (-0.06, 0.25, 0.92), None, 0),                                             # koppen: grijs, geen oranje stippen; ze tekenen de donkere banden
    # de drie banden en het raam van de lamp: zwart gesmeed, de donkerste stukken van de arm (de randen: BLOOT)
    (r"^(bovenarm_band_1_(lang|kort|oor_\w+)|band_2_(kort|voor|achter)|band_3|juk_(wang|kopplaat)_\w+)$", (-0.15, 0.10, 0.30), None, 0),
    (r"bovenarm_lampraam_(achter|boven|onder)$", (-0.12, 0.10, 0.40), None, 0),
    (r"^juk_(blok|stomp)", (-0.05, 0.10, 0.45), None, 0),                                    # donker smeedwerk, iets lichter dan de banden
    # bovenarm: buis A is de blanke, buis B de roestige; de kast wisselt per balk
    (r"bovenarm_buis_A$", (0.0, 0.10, 1.05), None, 0),
    (r"bovenarm_buis_B$", (0.12, 0.0, 0.88), None, 0),
    (r"bovenarm_buis_C$", (0.05, 0.10, 0.98), None, 0),
    (r"bovenarm_huls_A$", (0.10, 0.10, 0.80), None, 0),
    (r"bovenarm_messing_huls$", (0.02, 0.0, 0.30), None, 0),                                 # was het felste vlak van de bovenarm
    (r"bovenarm_(wartel|koper_wartels)$", (0.05, 0.0, 0.42), None, 0),
    (r"bovenarm_lampplaat$", (0.22, 0.05, 0.62), (0.030, 0.021, 0.013), 0.35),              # lead, v6: warm bruinzwart
    (r"bovenarm_lamp_(wig|wiglas)$", (0.15, 0.0, 0.60), None, 0),
    (r"bovenarm_kast_rand_voor$", (0.04, 0.15, 0.76), None, 0),
    (r"bovenarm_kast_(staander_\w+|dwars_voor|schuin_achter)$", (-0.05, 0.15, 0.90), None, 0),
    (r"bovenarm_kast_(top_\w+|bovenbalk|schuin_voor|dwars_achter)$", (-0.10, 0.0, 0.75), None, 0),
    (r"bovenarm_basisraam_(voor|buiten)$", (0.10, 0.05, 0.65), None, 0),
    (r"bovenarm_basisraam_achter$", (0.05, 0.10, 0.75), None, 0),
    (r"bovenarm_(vorkplaat|vork_verst|brugblok)", (0.06, 0.0, 0.58), None, 0),
    (r"bovenarm_naaf(schijf|tanden)$", (0.02, 0.15, 0.80), None, 0),
    # onderarm
    (r"^buis_1$", (0.0, 0.10, 1.05), None, 0),
    (r"^buis_2$", (0.06, 0.10, 0.95), None, 0),
    (r"^buis_3$", (0.12, 0.0, 0.92), None, 0),
    (r"^messing_huls$", (0.02, 0.0, 0.42), None, 0),
    (r"^polsring_A$", (0.08, 0.20, 0.68), None, 0),
    (r"^polskom$", (0.0, 0.0, 0.60), None, 0),
    # hand
    (r"^40_polsring_B$", (0.06, 0.20, 0.68), None, 0),
    (r"^40_(index_02|middle_01|thumb_02)_r$", (0.06, 0.20, 0.64), None, 0),
    (r"^40_ring_02_r$", (0.25, 0.10, 0.75), None, 0),
    (r"^40_(index_01|ring_01|middle_03)_r$", (0.18, 0.05, 0.50), None, 0),
    (r"^40_eerste_lid_(index|ring)$", (0.08, 0.15, 0.60), None, 0),
    (r"^40_polskogel$", (0.0, 0.0, 0.70), None, 0),
    (r"^40_", (0.16, 0.05, 0.52), None, 0),
    # kabels: het koper is oud en donker, met blanke plekken
    (r"^D_draad_\d+$|^E_oude_stomp$", (-0.05, 0.0, 0.70), None, 0),
    (r"^E_polsleiding_\w+$", (0.05, 0.05, 0.72), None, 0),
    (r"^E_wartel_\w+$", (0.12, 0.0, 0.60), None, 0),
    (r"^[AB]_(schouderlus|bovenarmhoepel)$", (0.05, 0.20, 0.88), None, 0),
]
# grote vlakken, elk met een eigen tekening: kras = hoe sterk en hoe gedraaid (graden om X, Y, Z); plek = midden, straal, sterkte
# van een verbrande of verkleurde plek; deuk = midden, straal, diepte. Bouwruimte; bij de hand het handsegment.
EIGEN = [
    (r"bovenarm_lampplaat$", dict(kras=(0.9, (0, 0, 34)), plek=((0.0790, 0.0120, -0.0335), 0.010, 0.8), deuk=((0.0460, -0.0200, -0.0365), 0.0070, 0.0009))),
    (r"bovenarm_kast_rand_voor$", dict(kras=(0.7, (0, 0, -12)), plek=((0.0800, -0.0290, -0.0380), 0.011, 0.7), deuk=((0.0440, -0.0310, -0.0415), 0.0075, 0.0008))),
    (r"bovenarm_kast_staander_achter$", dict(kras=(0.8, (0, 0, 62)), plek=((0.0300, 0.0380, -0.0340), 0.011, 0.7), deuk=((0.0720, 0.0400, -0.0300), 0.0070, 0.0008))),
    (r"bovenarm_lampraam_achter$", dict(kras=(0.7, (0, 0, 24)), deuk=((0.0640, 0.0200, -0.0390), 0.0075, 0.0009))),
    (r"bovenarm_lampraam_(boven|onder)$", dict(kras=(0.7, (0, 0, 70)), plek=((0.0860, -0.0200, -0.0400), 0.009, 0.6))),
    (r"bovenarm_kast_staander_voor$", dict(kras=(0.7, (0, 25, 0)), deuk=((0.0640, -0.0390, -0.0290), 0.0070, 0.0008))),
    (r"bovenarm_basisraam_(voor|achter)$", dict(kras=(0.8, (0, 70, 0)), plek=((0.0960, -0.0310, 0.0050), 0.010, 0.7))),
    (r"bovenarm_vorkplaat_buiten$", dict(kras=(0.8, (0, 0, 48)), plek=((0.2440, 0.0060, -0.0315), 0.012, 0.6), deuk=((0.2340, -0.0100, -0.0315), 0.0070, 0.0007))),
    (r"bovenarm_brugblok$", dict(kras=(0.6, (0, 40, 0)))),
    (r"bovenarm_band_1_lang$", dict(kras=(0.8, (15, 0, 0)), plek=((0.2120, 0.0000, 0.0290), 0.012, 0.7), deuk=((0.2110, -0.0220, -0.0180), 0.0080, 0.0008))),
    (r"bovenarm_naafschijf$", dict(kras=(0.7, (0, 0, 20)), plek=((0.2900, 0.0100, -0.0440), 0.012, 0.6))),
    (r"^band_2_voor$", dict(kras=(0.9, (0, 0, 40)), plek=((0.3520, -0.0100, 0.0380), 0.015, 0.8), deuk=((0.3500, -0.0240, -0.0180), 0.0100, 0.0010))),
    (r"^band_2_achter$", dict(kras=(0.9, (0, 0, -55)), plek=((0.3500, 0.0350, -0.0360), 0.013, 0.8), deuk=((0.3480, 0.0470, -0.0240), 0.0090, 0.0010))),
    (r"^band_3$", dict(kras=(0.7, (0, 0, 28)), plek=((0.4650, 0.0220, -0.0200), 0.011, 0.6), deuk=((0.4660, -0.0190, 0.0130), 0.0085, 0.0009))),
    (r"^polsring_A$", dict(kras=(0.9, (0, 0, 52)), plek=((0.5210, 0.0120, -0.0185), 0.012, 0.8), deuk=((0.5230, -0.0170, -0.0140), 0.0080, 0.0010))),
    (r"^40_polsring_B$", dict(hand=True, kras=(0.9, (0, 0, -38)), plek=((0.0220, -0.0220, -0.0130), 0.012, 0.8), deuk=((0.0210, -0.0240, 0.0080), 0.0080, 0.0010))),
]
BUIZEN = re.compile(r"bovenarm_(buis_[ABC]|dunne_stang|koperen_stang)$|^(buis_[123]|stang_[23]|kromme_stang|leiding_(achter|buiten))$")
PLATEN = re.compile(r"bovenarm_(binnenplaat|lampplaat|lampraam_(achter|boven|onder)|basisraam_\w+|kast_(rand|staander|top|dwars|schuin)_\w+|kast_(bovenbalk|middenbalk)|plaatstrook_\w+|"
                    r"band_1_(lang|kort)|vorkplaat_\w+|naafschijf|brugblok|herstelplaat)$|^(band_2_(kort|voor|achter)|band_3|polsring_A|tonghals|40_polsring_B|10_basisflens|10_stompkom)$")
BOUTEN = re.compile(r"nagel|bout|schroef|moer|las")
# rustige, dikke buizen: hoeveel van de laag "pijp" ze krijgen
PIJP = [(re.compile(r"bovenarm_buis_[AC]$|^buis_[12]$|^stang_[23]$"), 1.0), (re.compile(r"bovenarm_buis_B$|^buis_3$"), 0.80)]
# blanke sleet die ook op een donker stuk blijft staan: (randen, vlakken, hoeveel lichter dan de blanke kleur van de soort)
# hoeveel donkerder de huid van een stuk is dan haar soort (alleen de grond en de roest, niet de blanke randen)
ZWART = [(re.compile(r"^(bovenarm_band_1_(lang|kort|oor_\w+)|band_2_(kort|voor|achter)|band_3|juk_(wang|kopplaat)_\w+)$"), 0.80), (re.compile(r"bovenarm_lampraam_(achter|boven|onder)$"), 0.45),
         (re.compile(r"^juk_"), 0.40), (re.compile(r"messing_huls$"), 0.45), (re.compile(r"bovenarm_(vorkplaat|brugblok)"), 0.45), (re.compile(r"bovenarm_naaf(schijf|tanden)$"), 0.30)]
BLOOT = [(re.compile(r"^(bovenarm_band_1_(lang|kort|oor_\w+)|band_2_(kort|voor|achter)|band_3|bovenarm_lampraam_(achter|boven|onder))$"), (0.90, 0.0, 0.45)),
         (re.compile(r"^juk_"), (0.6, 0.0, 0.3)),
         (re.compile(r"^40_(thumb|index|middle|ring|eerste_lid)_"), (0.90, 0.55, 0.72)),
         (re.compile(r"^40_"), (0.75, 0.5, 0.60)),
         (re.compile(r"^bovenarm_kast_|^bovenarm_basisraam_|^polsring_A$"), (0.80, 0.0, 0.50))]
NBRON = 5                    # zoveel strepen onder een bout per plaat


def gewrichten():
    """naam (regex) -> lijst van (midden, as, vet, blank). vet = (afstand langs de as, halve breedte, tot straal); blank = (straal,
    halve breedte, tot afstand langs de as). Uit parts.json (botten, interfaces)."""
    ex, px = armkit.oorsprong("lowerarm_r"), armkit.oorsprong("hand_r")
    X, Y, Z, O = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((0, 0, 0))
    vork = (ex, Z, (0.0225, 0.0018, 0.0240), (0.0202, 0.0026, 0.0238))
    naaf = (ex, Z, (0.0318, 0.0016, 0.0290), (0.0128, 0.0020, 0.0500))
    pen = (ex, Z, (0.0455, 0.0016, 0.0085), (0.0, 0.0, 0.0))
    H = armkit.seg("hand_r")
    # de pols: de kogel blank waar de kom schuift; de twee ringen vet op het vlak naar elkaar toe en blank op de rand daarvan
    pols = (px, X, (0.0040, 0.0013, 0.0150), (0.0098, 0.0016, 0.0125))
    kom = (px, X, (0.0165, 0.0135, 0.0175), (0.0, 0.0, 0.0))              # de groeven van de kom staan vol vet en vuil
    ring_a = (px, X, (0.0185, 0.0012, 0.0212), (0.0222, 0.0010, 0.0200))
    ring_b = (H @ Vector((0, -0.0040, -0.0020)), H.to_3x3() @ X, (0.0120, 0.0012, 0.0212), (0.0218, 0.0012, 0.0138))
    wiel, wiel2 = Vector((0.0670, -0.0335, -0.0005)), Vector((0.0530, -0.0325, -0.0137))      # de assen van de twee tandwielen in de kast (20)
    c = armkit.as_c()
    # de tong zelf krijgt alleen vet: met de blanke zone erbij was haar hele vat zilver (de zone is een straal, geen strook)
    g = [(r"^tong|las_tong", [(ex, Z, vork[2], (0.0, 0.0, 0.0))]),
         (r"bovenarm_(vorkplaat|vork_verst|brugblok)", [vork]),
         (r"bovenarm_(naaf|pen$|penmoer)", [naaf, pen]),
         (r"bovenarm_kogelpan", [(O, X, (0.0325, 0.0020, 0.0240), (0.0210, 0.0030, 0.0420))]),
         (r"bovenarm_mechaniek_tandwiel$|bovenarm_mechaniek_as|bovenarm_plaatstrook_voor", [(wiel, Y, (0.0, 0.0050, 0.0062), (0.0112, 0.0012, 0.0024)), (wiel2, Y, (0.0, 0.0050, 0.0050), (0.0, 0.0, 0.0))]),
         (r"bovenarm_mechaniek_(tandwiel_klein|beugel)", [(wiel2, Y, (0.0, 0.0050, 0.0050), (0.0070, 0.0012, 0.0024))]),
         (r"^10_tandwiel_groot", [(O, c, (0.0425, 0.0018, 0.0170), (0.0232, 0.0016, 0.0600))]),
         (r"^10_tandwiel_klein", [(O, c, (0.0435, 0.0018, 0.0140), (0.0155, 0.0014, 0.0600))]),
         (r"^10_steel", [(O, c, (0.0425, 0.0050, 0.0165), (0.0140, 0.0010, 0.0380))]),
         (r"^40_polskogel", [pols]), (r"^polskom|^las_kom", [kom]),
         (r"^polsring_A|^dwarsplaat|^klinknagels_polsring", [ring_a]), (r"^40_polsring_B", [ring_b])]

    def vinger(bot):
        duim = bot.startswith("thumb")
        as_ = armkit.seg(bot).to_3x3() @ Z
        return (armkit.oorsprong(bot), as_, (0.0039, 0.0013, 0.0096) if duim else (0.0035, 0.0012, 0.0088),
                (0.0081, 0.0017, 0.0076) if duim else (0.0073, 0.0016, 0.0068))      # de bolle rand van de knokkel (v6b: r 7.2 en 8.0)

    def top(bot):
        """De vingertop: een bol, blank waar hij alles aanraakt."""
        S = armkit.seg(bot)
        return (S @ (X * (armkit.lengte(bot) + 0.0005)), S.to_3x3() @ X, (0.0, 0.0, 0.0), (0.0046, 0.0030, 0.0052))
    for f in ("index", "middle", "ring", "thumb"):
        for i in (1, 2, 3):
            g.append((rf"^40_{f}_0{i}_r$", [vinger(f"{f}_0{k}_r") if k < 4 else top(f"{f}_03_r") for k in (i, i + 1)]))
    for f in ("index", "middle", "ring", "pinky"):
        g.append((rf"^40_eerste_lid_{f}$", [vinger(f"{f}_01_r")]))
    g += [(r"^40_pinkstomp", [vinger("pinky_01_r")]), (r"^40_duimsteun", [vinger("thumb_01_r")])]
    return [(re.compile(p), v) for p, v in g]


def klemranden():
    """(richting, plaats langs die richting) van elke rand waar een band of ring op een buis zit, 1,5 tot 2,5 mm ernaast. De
    banden staan scheef: hun randen zijn vlakken, nagemeten op de gebouwde delen (20 en 30)."""
    recht = (1.0, 0.0, 0.0)
    b1, b2, b3, hk = (0.9975, -0.0700, 0.0), (0.9975, 0.0560, 0.0200), (0.9962, 0.0, -0.0870), (0.9987, -0.0510, 0.0)
    return [(recht, 0.1065), (recht, 0.0705), (recht, 0.0955), (b1, 0.1995), (b1, 0.2230), (b2, 0.3335), (b2, 0.3715), (hk, 0.4090), (hk, 0.4220),
            (b3, 0.4482), (b3, 0.4775), (recht, 0.5100)]


# ---------- de groep ----------
def groep():
    g = bpy.data.node_groups.get("afwerking")
    if g:
        return g
    g = bpy.data.node_groups.new("afwerking", "ShaderNodeTree")
    N, L = g.nodes, g.links
    F, K_, V_ = "NodeSocketFloat", "NodeSocketColor", "NodeSocketVector"
    for naam, st in (("Patroon", F), ("Donker", K_), ("Licht", K_), ("Blank", K_), ("Metaal", F), ("Ruw", F), ("Sleet", F), ("Vlek", F),
                     ("Vlekrand", K_), ("Vlekmidden", K_), ("Vlekkern", K_), ("Vlekruw", F), ("Vlekmetaal", F), ("Groen", F), ("Normal", V_)):
        g.interface.new_socket(naam, in_out="INPUT", socket_type=st)
    for naam, st in (("Kleur", K_), ("Metaal", F), ("Ruw", F), ("Normal", V_)):
        g.interface.new_socket(naam, in_out="OUTPUT", socket_type=st)
    IN, UIT = N.new("NodeGroupInput").outputs, N.new("NodeGroupOutput").inputs

    def vul(sock, w):
        if hasattr(w, "is_output"):
            L.new(w, sock)
        else:
            sock.default_value = w

    def reken(op, a, b=0.0, klem=False):
        n = N.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, klem
        vul(n.inputs[0], a)
        vul(n.inputs[1], b)
        return n.outputs[0]

    def maal(a, b):
        return reken("MULTIPLY", a, b)

    def plus(a, b, klem=False):
        return reken("ADD", a, b, klem)

    def min_(a, b, klem=False):
        return reken("SUBTRACT", a, b, klem)

    def bereik(x, a, b, c=0.0, d=1.0, zacht=True):
        n = N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP" if zacht else "LINEAR"
        for naam, w in (("Value", x), ("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            vul(n.inputs[naam], w)
        return n.outputs["Result"]

    def meng(f, a, b, soort_="MIX"):
        n = N.new("ShaderNodeMixRGB")
        n.blend_type = soort_
        for i, w in zip(("Fac", "Color1", "Color2"), (f, a, b)):
            vul(n.inputs[i], w)
        return n.outputs["Color"]

    def naar(f, a, b):
        """a wordt b waar f 1 is (getallen)."""
        return bereik(f, 0.0, 1.0, a, b, False)

    def vec(op, a, b=None, uit=0, schaal=None):
        n = N.new("ShaderNodeVectorMath")
        n.operation = op
        vul(n.inputs[0], a)
        if b is not None:
            vul(n.inputs[1], b)
        if schaal is not None:
            vul(n.inputs["Scale"], schaal)
        return n.outputs[uit]

    def eigen(naam, uit="Vector", soort_="OBJECT"):
        n = N.new("ShaderNodeAttribute")
        n.attribute_type, n.attribute_name = soort_, naam
        return n.outputs[uit]

    def delen(v):
        n = N.new("ShaderNodeSeparateXYZ")
        L.new(v, n.inputs[0])
        return n.outputs

    def ruis(schaal, detail=5.0, ruw=0.6, vervorm=0.0, waar=None):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = schaal, detail
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = ruw, vervorm
        L.new(waar or plek, n.inputs["Vector"])
        return next(o for o in n.outputs if o.name in ("Fac", "Factor"))

    # plaats: objectcoördinaat plus een sprong per object; bouw = de plaats op de arm in de bouwruimte
    toeval = N.new("ShaderNodeObjectInfo").outputs["Random"]
    sprong = N.new("ShaderNodeVectorMath")
    sprong.operation = "MULTIPLY_ADD"
    L.new(toeval, sprong.inputs[0])
    sprong.inputs[1].default_value = (7.0, 5.0, 3.0)
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], sprong.inputs[2])
    plek = sprong.outputs[0]
    bouw = eigen("aw_pos", soort_="GEOMETRY")
    lang = vec("ADD", vec("MULTIPLY", bouw, (0.07, 1.0, 1.0)), vec("SCALE", (0.0, 3.0, 5.0), schaal=toeval))

    grof = ruis(70.0, 6.0, 0.62, 0.6)         # vlekken van ongeveer een halve tot twee centimeter
    midden = ruis(330.0, 5.0, 0.65)
    fijn = ruis(1500.0, 2.0, 0.6)             # putjes van een halve millimeter
    veeg = ruis(38.0, 3.0, 0.55, 0.8)         # grote, zachte wisseling
    streep = ruis(420.0, 3.0, 0.6, 0.0, lang)         # banen van 2 tot 4 mm breed die langs de arm lopen
    kras = ruis(2300.0, 2.0, 0.6, 0.0, lang)          # trekkrassen in de lengte
    wiebel = min_(midden, 0.5)

    tek = delen(eigen("aw_tek"))                      # extra vlekken, glans, helderheid - 1
    vast = delen(eigen("aw_bloot"))                   # sleet die blijft: randen, vlakken, extra licht
    pijp = eigen("aw_pijp", "Fac")

    # insluiting op millimeters: een wijde holte (7 mm) en de naad zelf (AO kijkt dichterbij door de macht)
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 6
    ao.inputs["Distance"].default_value = 0.007
    dicht = min_(1.0, ao.outputs["AO"])
    holte = bereik(plus(dicht, maal(wiebel, 0.35)), 0.12, 0.62)

    #    wijde insluiting: hier blijft roet en stof liggen (onder een plaat, tussen de buizen, binnen de kast)
    ver = N.new("ShaderNodeAmbientOcclusion")
    ver.samples = 6
    ver.inputs["Distance"].default_value = 0.028
    diep = bereik(plus(min_(1.0, ver.outputs["AO"]), maal(min_(veeg, 0.5), 0.5)), 0.30, 0.85)

    # eigen tekening van een groot vlak: krassen, een verkleurde plek, een deuk (EIGEN)
    kr = delen(eigen("aw_kras"))                      # sterkte
    dr = N.new("ShaderNodeVectorRotate")
    dr.rotation_type = "EULER_XYZ"
    L.new(bouw, dr.inputs["Vector"])
    L.new(eigen("aw_krasas"), dr.inputs["Rotation"])
    haal = ruis(620.0, 2.0, 0.5, 0.15, vec("MULTIPLY", dr.outputs[0], (0.035, 1.0, 1.0)))
    haal2 = ruis(900.0, 2.0, 0.5, 0.15, vec("MULTIPLY", dr.outputs[0], (1.0, 0.05, 1.0)))
    haal = reken("MAXIMUM", bereik(haal, 0.655, 0.685), maal(bereik(haal2, 0.690, 0.715), 0.8))
    haal = maal(maal(haal, bereik(grof, 0.40, 0.52)), kr[0])
    pl = delen(eigen("aw_plekm"))                     # straal, sterkte
    pd = plus(vec("LENGTH", vec("SUBTRACT", bouw, eigen("aw_plek")), uit="Value"), maal(min_(grof, 0.5), 0.016))
    plekv = maal(bereik(pd, pl[0], maal(pl[0], 0.55)), pl[1])
    plekrand = maal(maal(bereik(pd, maal(pl[0], 1.25), pl[0]), min_(1.0, bereik(pd, pl[0], maal(pl[0], 0.8)))), pl[1])
    dk = delen(eigen("aw_deukm"))                     # straal, diepte
    dd = vec("LENGTH", vec("SUBTRACT", bouw, eigen("aw_deuk")), uit="Value")
    deuk = bereik(plus(dd, maal(min_(midden, 0.5), 0.002)), dk[0], 0.0)

    # rand: verschil tussen de afgeronde en de echte normaal
    bev, geo = N.new("ShaderNodeBevel"), N.new("ShaderNodeNewGeometry")
    bev.samples = 6
    bev.inputs["Radius"].default_value = 0.0008
    rand = bereik(vec("DOT_PRODUCT", bev.outputs["Normal"], geo.outputs["Normal"], "Value"), 0.992, 0.925)
    rand = maal(rand, bereik(plus(midden, maal(veeg, 0.5)), 0.56, 0.78))          # onderbroken, niet als een lijn getrokken
    rand = maal(rand, min_(1.0, maal(holte, 0.9)))
    rand = maal(rand, reken("MAXIMUM", vast[0], plus(1.0, maal(reken("MINIMUM", tek[2], 0.0), 1.6))))        # een donker stuk is ook minder blank gesleten
    rand = reken("MULTIPLY", rand, IN["Sleet"], True)

    # blank en vet rond de gewrichten van dit object
    blank, vet, koek = None, None, None
    for i in (1, 2):
        d = vec("SUBTRACT", bouw, eigen(f"aw_c{i}"))
        as_ = eigen(f"aw_a{i}")
        h = vec("DOT_PRODUCT", d, as_, "Value")
        straal = vec("LENGTH", vec("SUBTRACT", d, vec("SCALE", as_, schaal=h)), uit="Value")
        h = reken("ABSOLUTE", h)
        v, b = delen(eigen(f"aw_v{i}")), delen(eigen(f"aw_b{i}"))
        korst = maal(bereik(plus(vec("LENGTH", d, uit="Value"), maal(wiebel, 0.010)), plus(maal(v[2], 1.40), 0.002), maal(v[2], 0.80)), reken("GREATER_THAN", v[2], 0.0001))
        koek = korst if koek is None else reken("MAXIMUM", koek, korst)
        s = maal(reken("MULTIPLY", min_(v[1], reken("ABSOLUTE", min_(h, v[0]))), 2200.0, True),
                 reken("MULTIPLY", min_(v[2], plus(straal, maal(wiebel, 0.004))), 900.0, True))
        k = maal(reken("MULTIPLY", min_(b[1], reken("ABSOLUTE", min_(straal, b[0]))), 1600.0, True), reken("MULTIPLY", min_(b[2], h), 1600.0, True))
        vet, blank = (s, k) if vet is None else (reken("MAXIMUM", vet, s), reken("MAXIMUM", blank, k))
    blank = maal(blank, reken("MAXIMUM", vast[1], plus(1.0, maal(reken("MINIMUM", tek[2], 0.0), 1.3))))
    # blank waar een klem op een buis zit: de buis is er ooit in verschoven
    schuif = None
    for r, x in klemranden():
        s = min_(0.0036, reken("ABSOLUTE", min_(vec("DOT_PRODUCT", bouw, r, "Value"), x)))
        schuif = s if schuif is None else reken("MAXIMUM", schuif, s)
    schuif = maal(reken("MULTIPLY", plus(schuif, maal(wiebel, 0.0035)), 700.0, True), eigen("aw_buis", "Fac"))
    blank = maal(reken("MAXIMUM", blank, schuif), bereik(plus(maal(kras, 0.6), maal(streep, 0.4)), 0.38, 0.54, 0.30, 1.0))

    # 1. grond: het patroon van de bouwer samen met de grote wisseling
    toon_ = plus(maal(IN["Patroon"], 0.26), bereik(veeg, 0.30, 0.72, -0.05, 0.48))
    toon_ = plus(toon_, bereik(midden, 0.35, 0.68, -0.12, 0.16))
    toon_ = plus(toon_, maal(min_(toeval, 0.5), 0.26))
    toon_ = plus(toon_, maal(tek[2], 0.8), True)
    kleur = meng(toon_, IN["Donker"], IN["Licht"])
    ruw = plus(IN["Ruw"], bereik(midden, 0.35, 0.70, 0.05, -0.04))
    # 2. tekening: gepoetst in de lengte, met trekkrassen
    poets = maal(tek[1], bereik(plus(maal(streep, 0.45), maal(veeg, 0.55)), 0.40, 0.58))
    poets = maal(poets, bereik(kras, 0.30, 0.52, 0.55, 1.0))
    kleur = meng(maal(poets, 0.55), kleur, IN["Blank"])
    ruw = min_(ruw, maal(poets, 0.09))
    metaal = IN["Metaal"]
    #    de grote buizen: warm grijsbruin en gelijkmatig, glad genoeg voor een smalle glimlijn in de lengte, nergens chroom
    rustig = meng(plus(bereik(veeg, 0.32, 0.70, 0.10, 0.62), plus(maal(min_(streep, 0.5), 0.7), maal(tek[2], 0.8)), True), PIJP_DONKER, PIJP_LICHT)
    kleur = meng(maal(pijp, 0.90), kleur, rustig)
    ruw = naar(maal(pijp, 0.9), ruw, bereik(midden, 0.35, 0.70, 0.33, 0.25))
    metaal = naar(pijp, metaal, 0.94)
    #    verkleurde plek: verbrand, blauwzwart met een bruine rand; krassen door de huid heen, om en om blank en vol vuil
    kleur = meng(maal(plekrand, 0.55), kleur, (0.105, 0.052, 0.020, 1))
    kleur = meng(maal(plekv, 0.80), kleur, (0.0155, 0.0135, 0.0140, 1))
    ruw = naar(plekv, ruw, 0.58)
    #    verfresten: bladdert af in schilfers, met een donkere rand eromheen
    zit = eigen("aw_verfs", "Fac")
    schil = plus(maal(grof, 0.66), maal(midden, 0.34))
    schil = plus(schil, maal(bereik(ao.outputs["AO"], 0.97, 0.80), 0.05))
    gr = min_(0.72, maal(zit, 0.40))
    verf = maal(bereik(schil, gr, plus(gr, 0.012)), reken("GREATER_THAN", zit, 0.01))
    bijna = maal(bereik(schil, min_(gr, 0.035), gr), reken("GREATER_THAN", zit, 0.01))
    kleur = meng(maal(bijna, 0.65), kleur, IN["Vlekrand"])
    kleur = meng(verf, kleur, meng(bereik(veeg, 0.35, 0.65, 0.0, 0.5), eigen("aw_verf", "Color"), (0.055, 0.050, 0.041, 1)))
    ruw = naar(verf, ruw, 0.50)
    metaal = maal(metaal, min_(1.0, maal(verf, 0.95)))

    # 3. roest of aanslag in vlekken: kruipt uit de holtes en loopt in strepen langs de arm
    grens = min_(0.70, maal(plus(IN["Vlek"], tek[0]), 0.36))
    grens = min_(grens, maal(min_(toeval, 0.5), 0.05))
    bron = plus(plus(maal(grof, 0.62), maal(midden, 0.16)), maal(streep, 0.22))
    spat = plus(plus(maal(midden, 0.62), maal(grof, 0.24)), maal(streep, 0.14))       # op een buis: spikkels van 1 tot 3 mm, geen lappen
    bron = naar(pijp, bron, min_(spat, 0.035))
    bron = plus(bron, maal(dicht, 0.13))
    bron = min_(bron, maal(verf, 0.10))
    vlek = bereik(bron, grens, plus(grens, 0.055))
    kern = bereik(bron, plus(grens, 0.05), plus(grens, 0.19))
    #    onder een bout of een las: een streep naar +X, die smaller en lichter wordt
    loop = None
    for i in range(NBRON):
        d = vec("SUBTRACT", bouw, eigen(f"aw_s{i}"))
        dx = delen(d)[0]
        zij = vec("LENGTH", vec("MULTIPLY", d, (0.0, 1.0, 1.0)), uit="Value")
        s = maal(reken("MULTIPLY", min_(0.0036, plus(zij, maal(dx, 0.055))), 650.0, True), reken("MULTIPLY", plus(dx, 0.0004), 900.0, True))
        s = maal(s, reken("MULTIPLY", min_(0.029, dx), 60.0, True))
        loop = s if loop is None else reken("MAXIMUM", loop, s)
    loop = maal(loop, bereik(streep, 0.34, 0.52, 0.45, 1.0))
    rk = meng(bereik(midden, 0.36, 0.66), IN["Vlekrand"], IN["Vlekmidden"])
    rk = meng(maal(kern, bereik(fijn, 0.40, 0.62)), rk, IN["Vlekkern"])
    put = bereik(fijn, 0.56, 0.68)
    rk = meng(maal(put, 0.70), rk, (0.010, 0.006, 0.004, 1))
    kleur = meng(vlek, kleur, rk)
    kleur = meng(maal(loop, 0.92), kleur, meng(bereik(plus(streep, maal(min_(toeval, 0.5), 0.1)), 0.42, 0.60), IN["Vlekrand"], IN["Vlekkern"]))
    vuil = reken("MAXIMUM", vlek, maal(loop, 0.92))
    metaal = maal(metaal, naar(vuil, 1.0, IN["Vlekmetaal"]))
    ruw = naar(vuil, ruw, IN["Vlekruw"])
    #    groen op koper en messing: alleen waar het vocht blijft staan
    groen = maal(IN["Groen"], maal(bereik(dicht, 0.16, 0.42), bereik(grof, 0.46, 0.60)))
    kleur = meng(groen, kleur, meng(bereik(midden, 0.35, 0.65), (0.012, 0.020, 0.014, 1), (0.050, 0.098, 0.070, 1)))
    metaal = maal(metaal, min_(1.0, maal(groen, 0.9)))
    ruw = naar(groen, ruw, 0.75)

    # 4. vuil in de holtes: donkerder in de wijde holte, zwart in de naad zelf
    kleur = meng(holte, kleur, (0.70, 0.64, 0.57, 1), "MULTIPLY")
    naad = bereik(dicht, 0.44, 0.82)
    kleur = meng(maal(naad, 0.86), kleur, (0.0330, 0.0235, 0.0165, 1))
    metaal = maal(metaal, min_(1.0, maal(naad, 0.85)))
    ruw = plus(ruw, maal(holte, 0.10), True)

    #    roet en stof verderop in de schaduw, en de korst van oud vet rond een scharnier
    kleur = meng(maal(diep, 0.65), kleur, (0.42, 0.36, 0.31, 1), "MULTIPLY")
    metaal = maal(metaal, min_(1.0, maal(diep, 0.45)))
    ruw = plus(ruw, maal(diep, 0.10), True)
    koek = maal(koek, bereik(plus(maal(holte, 0.55), maal(grof, 0.80)), 0.42, 0.62))
    kleur = meng(maal(koek, 0.88), kleur, meng(bereik(fijn, 0.42, 0.62), (0.0130, 0.0095, 0.0068, 1), (0.042, 0.0290, 0.0180, 1)))
    metaal = maal(metaal, min_(1.0, maal(koek, 0.9)))
    ruw = naar(koek, ruw, bereik(midden, 0.40, 0.60, 0.42, 0.85))

    #    zwart gesmeed: de hele huid donkerder en doffer
    zwart = eigen("aw_zwart", "Fac")
    kleur = meng(zwart, kleur, (0.42, 0.355, 0.295, 1), "MULTIPLY")
    ruw = plus(ruw, maal(zwart, 0.18), True)
    metaal = maal(metaal, min_(1.0, maal(zwart, 0.35)))

    # 5 en 6. blank waar het schuift, en sleet op de randen
    bloot = reken("MAXIMUM", reken("MAXIMUM", rand, maal(blank, 0.92)), maal(haal, bereik(veeg, 0.42, 0.50, 0.25, 0.75)))
    kleur = meng(maal(haal, bereik(veeg, 0.42, 0.50, 0.80, 0.0)), kleur, (0.012, 0.009, 0.0065, 1))
    kleur = meng(bloot, kleur, meng(maal(blank, bereik(kras, 0.35, 0.60)), IN["Blank"], (0.82, 0.80, 0.77, 1), "MULTIPLY"))
    kleur = meng(maal(bloot, vast[2]), kleur, (0.355, 0.245, 0.150, 1))
    metaal = plus(metaal, maal(bloot, 0.9), True)
    ruw = naar(maal(rand, 0.6), ruw, 0.24)
    ruw = naar(blank, ruw, 0.36)          # satijn, geen spiegel: op 0.25 lichtten banden en buizen wit op in de armbeelden

    # 7. vet: bijna zwart en glanzend, met stof erin
    vet = maal(vet, bereik(midden, 0.28, 0.44, 0.45, 1.0))
    stof = maal(bereik(fijn, 0.55, 0.66), bereik(grof, 0.40, 0.60))
    kleur = meng(maal(vet, 0.95), kleur, meng(maal(stof, 0.7), (0.0060, 0.0050, 0.0042, 1), (0.060, 0.047, 0.034, 1)))
    metaal = maal(metaal, min_(1.0, vet))
    ruw = naar(vet, ruw, naar(stof, 0.16, 0.65))
    ruw = reken("MAXIMUM", ruw, 0.14)

    # reliëf: de roest staat iets op en is geput; het blote metaal heeft ondiepe deukjes; verf ligt erbovenop
    ho = plus(maal(vlek, 0.35), maal(maal(put, vlek), -0.8))
    ho = plus(ho, maal(midden, naar(vlek, 0.30, 0.8)))
    ho = plus(ho, maal(verf, 0.35))
    ho = plus(ho, maal(koek, plus(maal(midden, 1.4), 0.5)))
    ho = min_(ho, maal(haal, 0.5))
    b = N.new("ShaderNodeBump")
    vul(b.inputs["Strength"], naar(reken("MAXIMUM", blank, maal(poets, 0.7)), 0.55, 0.10))
    b.inputs["Distance"].default_value = 0.00035
    L.new(ho, b.inputs["Height"])
    #    de deukjes en korrel van de bouwer verdwijnen waar het metaal glad geschuurd is
    glad = reken("MAXIMUM", maal(blank, 0.85), maal(poets, 0.70))
    basis = vec("ADD", vec("SCALE", IN["Normal"], schaal=min_(1.0, glad)), vec("SCALE", geo.outputs["Normal"], schaal=glad))
    db = N.new("ShaderNodeBump")                      # de deuk: een kom van een millimeter diep, alleen in de normal
    db.inputs["Strength"].default_value, db.inputs["Distance"].default_value = 1.0, 1.0
    L.new(maal(maal(deuk, dk[1]), -1.7), db.inputs["Height"])
    L.new(vec("NORMALIZE", basis), db.inputs["Normal"])
    L.new(db.outputs["Normal"], b.inputs["Normal"])

    for naam, w in (("Kleur", kleur), ("Metaal", metaal), ("Ruw", ruw), ("Normal", b.outputs["Normal"])):
        L.new(w, UIT[naam])
    return g


# ---------- per materiaal ----------
def leg(m, s):
    """Zet de groep tussen wat de bouwer op de shader aansloot en de shader zelf."""
    nt, b, d = m.node_tree, bsdf_van(m), SOORT[s]
    for n in nt.nodes:                       # de holtes en randen van de bouwer tellen nog maar voor een kwart mee
        if n.type in ("AMBIENT_OCCLUSION", "BEVEL"):
            n.samples = 2
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree, g.label = groep(), "afwerking"
    sock = b.inputs["Base Color"]
    if sock.links:
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(sock.links[0].from_socket, bw.inputs[0])
        deel = nt.nodes.new("ShaderNodeMath")
        deel.operation = "MULTIPLY"
        deel.inputs[1].default_value = 1.0 / BOUWER[s]
        nt.links.new(bw.outputs[0], deel.inputs[0])
        klem = nt.nodes.new("ShaderNodeClamp")
        klem.inputs["Max"].default_value = 2.6
        nt.links.new(deel.outputs[0], klem.inputs["Value"])
        nt.links.new(klem.outputs[0], g.inputs["Patroon"])
    else:
        g.inputs["Patroon"].default_value = 1.0
    if b.inputs["Normal"].links:
        nt.links.new(b.inputs["Normal"].links[0].from_socket, g.inputs["Normal"])
    else:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nt.links.new(geo.outputs["Normal"], g.inputs["Normal"])
    for naam, w in (("Donker", d["donker"]), ("Licht", d["licht"]), ("Blank", tuple(v * 0.74 for v in d["blank"])), *zip(("Vlekrand", "Vlekmidden", "Vlekkern"), d["vkleur"])):
        g.inputs[naam].default_value = (*w, 1.0)
    for naam, w in (("Metaal", "metaal"), ("Ruw", "ruw"), ("Sleet", "sleet"), ("Vlek", "vlek"), ("Vlekruw", "vruw"), ("Vlekmetaal", "vmetaal"), ("Groen", "groen")):
        g.inputs[naam].default_value = d[w]
    for uit, naar in (("Kleur", "Base Color"), ("Metaal", "Metallic"), ("Ruw", "Roughness"), ("Normal", "Normal")):
        nt.links.new(g.outputs[uit], b.inputs[naar])


def rubber(m):
    """Oud rubber: geen metaal, dof, en één donkere kleur met het patroon van de bouwer."""
    nt, b = m.node_tree, bsdf_van(m)
    for l in list(b.inputs["Metallic"].links):
        nt.links.remove(l)
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Specular IOR Level"].default_value = 0.18
    sock = b.inputs["Base Color"]
    if sock.links:
        bw, deel, klem, mx = (nt.nodes.new("ShaderNode" + x) for x in ("RGBToBW", "Math", "Clamp", "MixRGB"))
        nt.links.new(sock.links[0].from_socket, bw.inputs[0])
        deel.operation = "DIVIDE"
        nt.links.new(bw.outputs[0], deel.inputs[0])
        deel.inputs[1].default_value = BOUWER["rubber_oud"]
        klem.inputs["Min"].default_value, klem.inputs["Max"].default_value = 0.3, 3.5
        nt.links.new(deel.outputs[0], klem.inputs["Value"])
        mx.blend_type = "MULTIPLY"
        mx.inputs["Fac"].default_value = 1.0
        mx.inputs["Color1"].default_value = (*RUBBER, 1.0)
        nt.links.new(klem.outputs[0], mx.inputs["Color2"])
        nt.links.new(mx.outputs["Color"], sock)


# ---------- per object ----------
def eilanden(me, P):
    """Middens en maten van de losse stukken in een mesh (een samengevoegd object vol bouten is er een per bout)."""
    n = len(P)
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    a, b = e[::2], e[1::2]
    lab = np.arange(n)
    while True:
        m = np.minimum(lab[a], lab[b])
        nieuw = lab.copy()
        np.minimum.at(nieuw, a, m)
        np.minimum.at(nieuw, b, m)
        nieuw = nieuw[nieuw]
        if (nieuw == lab).all():
            break
        lab = nieuw
    _, w = np.unique(lab, return_inverse=True)
    k = w.max() + 1
    lo, hi = np.full((k, 3), 9.0), np.full((k, 3), -9.0)
    np.minimum.at(lo, w, P)
    np.maximum.at(hi, w, P)
    return (lo + hi) / 2, (hi - lo).max(1)


def kaal(naam):
    return re.sub(r"\.\d+$", "", naam)


def merk():
    """Geeft elke metalen mesh haar plaats in de bouwruimte mee en elk object wat het van zichzelf moet weten."""
    bpy.context.view_layer.update()
    inv = kit.root().matrix_world.inverted()
    gw = gewrichten()
    metaal = [o for o in bpy.data.objects if o.type == "MESH" and any(s.material and s.material.get("afgewerkt") in SOORT for s in o.material_slots)]
    plaats, tel = {}, dict(gewricht=0, stuk=0, eigen=0, buis=0, streep=0, pijp=0, bloot=0, zwart=0)
    for o in metaal:
        if o.data.users > 1:                                # kopieën van kit.radial delen een mesh, maar niet hun plaats
            o.data = o.data.copy()
        me, M = o.data, inv @ o.matrix_world
        P = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", P)
        P = P.reshape(-1, 3) @ np.array(M.to_3x3()).T + np.array(M.translation)
        plaats[o.name] = P
        at = me.attributes.get("aw_pos") or me.attributes.new("aw_pos", "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", P.astype(np.float32).ravel())
        naam = kaal(o.name)
        for p, lijst in gw:
            if p.search(naam):
                for i, (c, a, v, b) in enumerate(lijst, 1):
                    o[f"aw_c{i}"], o[f"aw_a{i}"], o[f"aw_v{i}"], o[f"aw_b{i}"] = ([float(x) for x in w] for w in (c, a, v, b))
                tel["gewricht"] += 1
                break
        for p, t, vk, vs in STUKKEN:
            if re.search(p, naam):
                o["aw_tek"] = [t[0], t[1], t[2] - 1.0]
                if vk:
                    o["aw_verf"], o["aw_verfs"] = list(vk), float(vs)
                tel["stuk"] += 1
                break
        for p, w in EIGEN:
            if re.search(p, naam):
                S = armkit.seg("hand_r") if w.get("hand") else Matrix.Identity(4)
                if "kras" in w:
                    o["aw_kras"], o["aw_krasas"] = [float(w["kras"][0]), 0.0, 0.0], [math.radians(g) for g in w["kras"][1]]
                for k in ("plek", "deuk"):
                    if k in w:
                        c, straal, sterk = w[k]
                        o["aw_" + k], o[f"aw_{k}m"] = [float(x) for x in S @ Vector(c)], [float(straal), float(sterk), 0.0]
                tel["eigen"] += 1
                break
        for lijst, sleutel in ((PIJP, "aw_pijp"), (BLOOT, "aw_bloot"), (ZWART, "aw_zwart")):
            w = next((w for p, w in lijst if p.search(naam)), None)
            if w is not None:
                o[sleutel] = [float(x) for x in w] if isinstance(w, tuple) else float(w)
                tel[sleutel[3:]] += 1
        if BUIZEN.search(naam):
            o["aw_buis"] = 1.0
            tel["buis"] += 1
    # strepen: zoek boven elke plaat de bouten waaronder nog plaat ligt, en neem er hoogstens NBRON die ver uit elkaar staan
    bouten = []
    for o in metaal:
        if BOUTEN.search(o.name) or PLATEN.search(kaal(o.name)):
            mid, maat = eilanden(o.data, plaats[o.name])
            bouten += [tuple(m) for m, g in zip(mid, maat) if 0.0015 < g < 0.011]
    for o in metaal:
        if not PLATEN.search(kaal(o.name)):
            continue
        P = plaats[o.name]
        me = o.data
        boom = BVHTree.FromPolygons([Vector(p) for p in P], [tuple(p.vertices) for p in me.polygons])
        lo, hi = P.min(0) - 0.003, P.max(0) + 0.003
        kan = [b for b in bouten if all(lo[i] < b[i] < hi[i] for i in range(3))]
        kan = [b for b in kan if boom.find_nearest(b, 0.003)[0] and boom.find_nearest((b[0] + 0.005, b[1], b[2]), 0.0028)[0]]
        kies = []
        while kan and len(kies) < NBRON:                      # eerst de buitenkant, dan telkens de verste
            b = min(kan, key=lambda q: q[2]) if not kies else max(kan, key=lambda q: min(math.dist(q, k) for k in kies))
            if kies and min(math.dist(b, k) for k in kies) < 0.004:
                break
            kies.append(b)
            kan.remove(b)
        for i, b in enumerate(kies):
            o[f"aw_s{i}"] = [float(x) for x in b]
        tel["streep"] += len(kies)
    return tel


def build(ctx):
    ctx.scene.view_settings.exposure = BELICHTING
    tel, niet = {}, []
    for m in list(bpy.data.materials):
        if not m.node_tree or not m.users or m.get("afgewerkt") or bsdf_van(m) is None:
            continue
        s = soort(m)
        if s in SOORT:
            leg(m, s)
        elif s is None and "rubber" in m.name:
            s = "rubber"
            rubber(m)
        elif s is None:
            niet.append(m.name)
            continue
        m["afgewerkt"] = s
        tel[s] = tel.get(s, 0) + 1
    print(f"[report] 70_afwerking: laag op {sum(v for k, v in tel.items() if k in SOORT)} metaalmaterialen; alles per soort: "
          f"{', '.join(f'{k} {v}' for k, v in sorted(tel.items()))}; onaangeraakt: {', '.join(niet) or 'geen'}")
    n = merk()
    print(f"[report] 70_afwerking: objecten met een gewricht {n['gewricht']}, met een eigen toon {n['stuk']}, grote vlakken met krassen, plek of deuk {n['eigen']}, buizen met schuurplekken {n['buis']}, strepen onder bouten {n['streep']}, rustige buizen {n['pijp']}, met vaste sleet {n['bloot']}, zwart gesmeed {n['zwart']}")
