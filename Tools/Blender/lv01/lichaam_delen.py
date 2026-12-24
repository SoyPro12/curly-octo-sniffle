"""Verdeelt LV01_T_lichaam (de versmolten schil van het Tripo-lichaam) in materiaaldelen, één label per driehoek.

Er wordt niets geknipt of verplaatst: topologie, puntvolgorde en UV's blijven die van lichaam_tripo_v1.blend.

Stappen, los aan te roepen (elke stap leest wat de vorige in <uit>/werk zette):
    kenmerken   mesh en textures uit het blend-bestand halen; buren, holte en kleur per driehoek berekenen
    labels      de getekende vlakken (TEKENING, KNOPEN) op de mesh leggen, elke grens naar de dichtste holle plooi
                trekken (graph cut) en snippers opruimen: labels_driehoek.npy en labels.json
    beelden     controlebeelden in <uit>/beelden: rondom, van dichtbij en elk label apart
    blend       lichaam_delen_v1.blend: attribuut lv01_deel op de vlakken en een materiaalslot per label
    cycles      laadt lichaam_delen_v1.blend opnieuw, vergelijkt met de bron en rendert vier kanten met Cycles

Draaien (bpy als module, zonder venster; extra nodig: scipy, embreex, pillow):
    python lichaam_delen.py <lichaam_tripo_v1.blend> <map uit> [stap ...]      zonder stap: alles

Hoe een grens ontstaat: op vaste orthografische beelden (KIJK) zijn de delen met het oog omlijnd, in beeldpunten. Die
lijn zit er een paar millimeter naast. Binnen een smalle band rond de lijn zoekt een minimale snede daarom de weg
waar snijden het minst kost: door een holle plooi, en liever over een kleursprong dan over een effen vlak. Buiten de
band blijft de tekening gelden. `python lichaam_delen.py <blend> <uit> kijk:<naam>` bewaart een beeld uit KIJK om op
te tekenen. Alle beelden behalve die van stap cycles komen uit een eigen straaltrekker (embree), niet uit Blender.
"""

import json
import math
import os
import sys

import numpy as np

NAMEN = ["huid", "hemd", "borststuk", "bretellen", "riem", "broek", "laars_l", "laars_r", "batterij_voor",
         "batterij_achter", "metaal", "rest"]  # fmt: skip
HUID, HEMD, BORST, BRETEL, RIEM, BROEK, LAARS_L, LAARS_R, BAT_V, BAT_A, METAAL, REST = range(12)
KLEUR = np.array([[235, 150, 120], [240, 230, 120], [150, 70, 20], [230, 60, 200], [60, 220, 60], [70, 110, 230],
                  [20, 200, 200], [0, 130, 130], [255, 40, 40], [255, 150, 0], [255, 255, 255], [110, 0, 160]], float)  # fmt: skip

# ---------------------------------------------------------------- met het oog gekozen plekken

# Beelden waarop getekend is: midden (m), halve breedte (m), draaiing rond Z (0 = voor, 90 = zijn linkerkant),
# kanteling (90 = van boven), breedte en hoogte in beeldpunten.
KIJK = {
    "voor": ((0, 0, 1.33), 0.23, 0, 0, 1400, 1500),
    "achter": ((0, 0, 1.33), 0.23, 180, 0, 1400, 1500),
    "rechts": ((0, 0, 1.33), 0.2, 270, 0, 1200, 1500),
    "boven": ((0.03, 0, 1.45), 0.2, 0, 89.9, 1400, 1000),
    "oksel_voor": ((0.16, 0, 1.37), 0.1, 30, -10, 900, 900),
    "oksel_achter": ((0.16, 0, 1.37), 0.1, 150, -10, 900, 900),
    "oksel_schuin": ((0.05, -0.05, 1.27), 0.17, 60, 0, 1000, 1000, 0.13),  # door de arm heen
    "riem_voor": ((-0.005, 0, 1.06), 0.18, 0, 0, 1500, 800),
    "riem_achter": ((0, 0, 1.06), 0.18, 180, 0, 1500, 800),
    "riem_rechts": ((0, 0, 1.06), 0.16, 270, 0, 1500, 1000),
    "riem_links": ((0, 0, 1.06), 0.16, 90, 0, 1500, 800, 0.21),  # begint op x = 0,21: anders hangt de arm ervoor
}

# Vlakken waar geen tekening voor nodig is (meter).
BOORD_Z = 0.264  # onderkant van de broekomslag boven de laars
OMSLAG_Z = 0.243  # hierboven is alleen de schacht nog laars; de onderkant van de omslag hangt er wijd omheen
SCHACHT = (0.143, 0.005)  # midden (|x|, y) van de schacht op die hoogte; gemeten straal per 30 graden vanaf -165:
SCHACHT_R = [0.057, 0.060, 0.063, 0.061, 0.062, 0.056, 0.055, 0.061, 0.068, 0.070, 0.064, 0.060]
RIEM_ONDER = [(-0.14, 1.0820), (-0.10, 1.0835), (-0.07, 1.0870), (-0.04, 1.0895), (0.0, 1.0915), (0.1, 1.0918)]  # (y, z)
RIEM_BOVEN = [(-0.14, 1.1172), (-0.10, 1.1168), (-0.053, 1.1205), (0.0, 1.1235), (0.05, 1.1250), (0.1, 1.1268)]
# Achterkant van het borststuk en voorkant van de rugbretellen, (z, y): van voren gezien loopt het hemd er steil langs.
BORST_Y = [(1.10, -0.095), (1.13, -0.095), (1.16, -0.101), (1.30, -0.1035), (1.36, -0.092), (1.39, -0.080)]
BORST_Y_LINKS = 0.006  # op zijn linkerkant loopt de zijkant van het borststuk zoveel dieper door
RUG_Y = [(1.08, 0.068), (1.157, 0.068), (1.165, 0.0740), (1.25, 0.0755), (1.272, 0.076), (1.276, 0.070), (1.36, 0.060),
         (1.60, 0.030)]  # fmt: skip
RUG_BINNEN = (0.060, 0.010)  # tussen de bretellen (|x| kleiner dan dit) ligt het hemd dieper: zoveel verder naar voren
ARM = ((0.230, 0.80), (0.178, 1.20))  # (x, z): alles verder naar links en hoger dan een van de twee is arm

HALS_VOOR = [(500, 60), (503, 150), (520, 220), (545, 290), (575, 350), (615, 400), (660, 435), (715, 455), (770, 457),
             (830, 447), (880, 425), (920, 390), (945, 345), (962, 290), (968, 230), (962, 150), (958, 60)]  # fmt: skip
HALS_BOVEN = [(365, 490), (362, 400), (370, 330), (395, 290), (440, 255), (520, 240), (600, 237), (700, 235), (790, 240),
              (830, 268), (860, 312), (884, 370), (898, 440), (895, 560), (895, 640), (870, 700), (820, 750), (760, 785),
              (690, 790), (640, 782), (575, 800), (520, 790), (470, 750), (430, 690), (400, 620), (380, 550)]  # fmt: skip
ARM_BOVEN = [(1072, 150), (1075, 215), (1085, 290), (1095, 350), (1100, 420), (1152, 428), (1162, 530), (1156, 600),
             (1164, 700), (1185, 760), (1400, 760), (1400, 150)]  # fmt: skip
OKSEL_VOOR = [(328, -200), (321, 81), (310, 202), (310, 297), (321, 391), (348, 472), (389, 540), (450, 594), (517, 624),
              (578, 629), (600, 540), (900, 900), (1100, 900), (1100, -200)]  # fmt: skip
OKSEL_ACHTER = [(715, -200), (718, 81), (714, 189), (698, 283), (664, 378), (610, 459), (536, 533), (455, 587),
                (381, 621), (354, 628), (345, 610), (0, 1000), (-300, 900), (-300, -200)]  # fmt: skip
OKSEL_SCHUIN = [(628, 0), (613, 70), (611, 145), (628, 222), (656, 272), (711, 306), (778, 320), (867, 317), (880, 190),
                (845, 0)]  # fmt: skip
ARM_VOOR = [(1194, 100), (1194, 205), (1184, 290), (1178, 380), (1185, 480), (1195, 560), (1210, 640), (1215, 720),
            (1500, 720), (1500, 100)]  # fmt: skip
ARM_ACHTER = [(200, 100), (270, 190), (286, 220), (288, 300), (282, 400), (270, 480), (245, 590), (210, 680), (165, 745),
              (-100, 745), (-100, 100)]  # fmt: skip
ARMSGAT_R = [(450, 212), (370, 245), (350, 300), (340, 380), (330, 450), (330, 530), (345, 590), (380, 650), (430, 700),
             (500, 745), (545, 765), (590, 770), (600, 785), (650, 775), (700, 745), (745, 700), (768, 640), (772, 560),
             (755, 480), (735, 400), (700, 340), (650, 290), (590, 240), (520, 215)]  # fmt: skip
BORSTSTUK = [(442, 600), (540, 590), (700, 588), (978, 585), (1082, 590), (1078, 640), (1055, 740), (1035, 850),
             (1022, 990), (1020, 1120), (1028, 1230), (1037, 1310), (1030, 1375), (1000, 1392), (880, 1400), (740, 1405),
             (620, 1400), (500, 1397), (463, 1375), (460, 1290), (455, 1160), (450, 1020), (447, 850), (442, 700)]  # fmt: skip
BRETEL_VOOR = [
    [(418, 100), (418, 150), (425, 290), (430, 380), (440, 450), (448, 490), (458, 520), (460, 580), (465, 635),
     (475, 660), (497, 670), (520, 665), (540, 640), (540, 520), (545, 490), (538, 450), (528, 380), (520, 300),
     (508, 200), (500, 110), (500, 90)],
    [(962, 80), (962, 110), (972, 250), (975, 380), (972, 430), (980, 500), (977, 530), (978, 630), (995, 657),
     (1018, 665), (1045, 655), (1060, 620), (1063, 530), (1080, 490), (1075, 440), (1070, 380), (1068, 250), (1050, 145),
     (1050, 80)],
]  # fmt: skip
BRETEL_ACHTER = [
    [(350, 90), (350, 145), (375, 185), (388, 270), (398, 380), (405, 480), (415, 600), (430, 700), (440, 820),
     (460, 905), (470, 1000), (475, 1100), (475, 1200), (475, 1275), (462, 1290), (465, 1345), (452, 1480), (458, 1487),
     (530, 1487), (535, 1480), (545, 1345), (562, 1340), (562, 1290), (553, 1270), (553, 1200), (555, 1100), (553, 1000),
     (550, 905), (543, 820), (530, 700), (522, 600), (515, 480), (508, 350), (497, 230), (480, 160), (440, 100)],
    [(895, 90), (880, 150), (858, 240), (845, 350), (835, 480), (833, 600), (835, 700), (838, 820), (840, 905),
     (838, 1000), (835, 1100), (833, 1200), (832, 1275), (818, 1290), (826, 1345), (832, 1480), (838, 1487), (898, 1487),
     (905, 1480), (908, 1345), (918, 1340), (920, 1290), (915, 1275), (922, 1200), (927, 1100), (928, 1000), (930, 905),
     (932, 820), (932, 650), (932, 500), (937, 400), (942, 300), (960, 200), (980, 145), (980, 90)],
]  # fmt: skip
BRETEL_BOVEN = [
    [(330, 130), (322, 180), (290, 240), (272, 290), (272, 400), (275, 500), (280, 600), (290, 700), (300, 780),
     (395, 780), (383, 700), (372, 600), (362, 500), (358, 400), (365, 300), (385, 230), (430, 165), (433, 135)],
    [(805, 155), (830, 210), (870, 280), (895, 380), (898, 500), (905, 600), (910, 700), (910, 780), (1025, 780),
     (1022, 700), (1015, 600), (1005, 500), (1000, 400), (975, 290), (945, 210), (920, 155)],
]  # fmt: skip
# Beugels: buitenrand, en de leren lus die erdoor zichtbaar blijft.
BEUGEL_VOOR = [
    ([(438, 478), (452, 478), (452, 520), (540, 518), (540, 470), (555, 472), (555, 530), (545, 546), (450, 546), (438, 530)], None),
    ([(953, 475), (985, 475), (985, 520), (1072, 522), (1076, 478), (1090, 480), (1088, 532), (1080, 546), (970, 546), (953, 530)], None),
]  # fmt: skip
BEUGEL_ACHTER = [
    ([(435, 825), (555, 823), (562, 905), (450, 910)], [(455, 839), (533, 839), (533, 892), (460, 892)]),
    ([(833, 825), (930, 823), (946, 850), (942, 910), (835, 910)], [(848, 839), (922, 839), (922, 892), (848, 892)]),
]
GESP = [(808, 180), (820, 155), (850, 148), (935, 150), (960, 175), (970, 235), (968, 320), (940, 338), (840, 340),
        (822, 325), (810, 300)]  # fmt: skip
GESP_GAT = [(842, 178), (922, 178), (922, 308), (842, 308)]
LUS_VOOR = [[(1092, 150), (1163, 146), (1172, 360), (1100, 370)], [(452, 162), (470, 146), (527, 146), (527, 400), (500, 400), (495, 290), (457, 262)]]
LUS_LINKS = [(768, 92), (853, 90), (875, 340), (795, 335)]
LUS_RECHTS = [(568, 172), (647, 172), (625, 250), (610, 320), (545, 312)]
KABEL = [(685, 600), (690, 480), (695, 330), (700, 300), (703, 240), (715, 225), (738, 225), (740, 260), (735, 300),
         (795, 285), (808, 330), (800, 450), (795, 602)]  # fmt: skip
# Een kastje is alles wat in twee omtrekken tegelijk valt.
BATTERIJ_VOOR = (
    [(905, 350), (930, 330), (1000, 298), (1070, 290), (1075, 260), (1110, 240), (1150, 245), (1180, 280), (1185, 300),
     (1290, 322), (1400, 340), (1425, 360), (1440, 440), (1455, 590), (1490, 740), (1480, 830), (1400, 878), (1330, 890),
     (1250, 884), (1180, 862), (1060, 848), (990, 837), (960, 800), (945, 740), (925, 600), (915, 500), (900, 430)],
    [(-200, 720), (-200, 190), (100, 212), (232, 216), (245, 195), (285, 165), (325, 180), (345, 240), (440, 260),
     (480, 285), (502, 330), (497, 450), (490, 560), (467, 650), (450, 725), (400, 745), (330, 745), (200, 735)],
)  # fmt: skip
BATTERIJ_ACHTER = (
    [(250, 440), (262, 370), (290, 335), (360, 322), (450, 322), (560, 312), (610, 325), (645, 350), (662, 400),
     (660, 440), (650, 500), (655, 600), (667, 740), (657, 790), (620, 822), (540, 837), (430, 844), (320, 840),
     (275, 812), (255, 760), (265, 700), (250, 600), (252, 500)],
    [(1145, 360), (1150, 280), (1190, 250), (1240, 240), (1330, 225), (1440, 220), (1500, 220), (1700, 330), (1700, 760),
     (1420, 710), (1290, 712), (1230, 697), (1195, 650), (1183, 520), (1163, 420)],
)  # fmt: skip

# Volgorde telt: later gaat voor eerder. (label, beeld, omtrek, opties); opties: x/y/z = grenzen in meter, diep = hoe
# ver (m) achter het zichtbare oppervlak een driehoek nog meedoet, uit = alleen over deze labels heen, gat = uitsparing.
TEKENING = [
    (HUID, "voor", HALS_VOOR, {"diep": 0.03, "y": (-1, -0.02), "uit": (HEMD,)}),
    (HUID, "boven", HALS_BOVEN, {"diep": 0.12, "z": (1.505, 2), "uit": (HEMD,)}),
    (HUID, "boven", HALS_BOVEN, {"diep": 0.12, "z": (1.47, 2), "y": (-0.06, 0.01), "uit": (HEMD,)}),
    (HUID, "voor", ARM_VOOR, {"diep": 0.02, "y": (-1, 0), "z": (1.475, 2), "uit": (HEMD,)}),
    (HUID, "achter", ARM_ACHTER, {"diep": 0.02, "y": (0.022, 1), "uit": (HEMD,)}),
    (HUID, "boven", ARM_BOVEN, {"diep": 0.02, "z": (1.47, 2), "uit": (HEMD,)}),
    (HUID, "oksel_voor", OKSEL_VOOR, {"diep": 0.02, "x": (0.1, 1), "uit": (HEMD,)}),
    (HUID, "oksel_achter", OKSEL_ACHTER, {"diep": 0.02, "x": (0.1, 1), "uit": (HEMD,)}),
    (HUID, "oksel_schuin", OKSEL_SCHUIN, {"diep": 0.02, "x": (0.1, 1), "y": (-1, 0.01), "uit": (HEMD,)}),
    (HUID, "rechts", ARMSGAT_R, {"diep": 0.06, "x": (-1, -0.06), "uit": (HEMD,)}),
    (BORST, "voor", BORSTSTUK, {"diep": 0.02, "voor_lijn": BORST_Y}),
    *[(BROEK, "riem_voor", v, {"diep": 0.01, "uit": (RIEM, HEMD, BORST)}) for v in LUS_VOOR],
    (BROEK, "riem_links", LUS_LINKS, {"diep": 0.01, "uit": (RIEM, HEMD, BORST)}),
    (BROEK, "riem_rechts", LUS_RECHTS, {"diep": 0.01, "uit": (RIEM, HEMD, BORST)}),
    *[(BRETEL, "voor", v, {"diep": 0.012, "y": (-1, -0.02)}) for v in BRETEL_VOOR],
    *[(BRETEL, "achter", v, {"diep": 0.012, "achter_lijn": RUG_Y}) for v in BRETEL_ACHTER],
    *[(BRETEL, "achter", b, {"diep": 0.02, "achter_lijn": RUG_Y}) for b, _ in BEUGEL_ACHTER],
    *[(BRETEL, "boven", v, {"diep": 0.012, "z": (1.47, 2)}) for v in BRETEL_BOVEN],
    (REST, "riem_rechts", KABEL, {"diep": 0.02, "x": (-1, -0.1)}),
    *[(METAAL, "voor", b, {"diep": 0.007, "gat": g}) for b, g in BEUGEL_VOOR],
    *[(METAAL, "achter", b, {"diep": 0.007, "gat": g}) for b, g in BEUGEL_ACHTER],
    *[(BRETEL, "achter", g, {"diep": 0.02, "uit": (HEMD,)}) for _, g in BEUGEL_ACHTER],
    (METAAL, "riem_voor", GESP, {"diep": 0.018, "gat": GESP_GAT}),
]

# Ronde knoppen: beeld, plek in beeldpunten, straal in meter.
KNOPEN = [
    ("voor", 482, 410, 0.0060), ("voor", 1028, 413, 0.0070), ("voor", 497, 634, 0.0080), ("voor", 1018, 628, 0.0085),
    ("voor", 574, 798, 0.0070), ("voor", 928, 796, 0.0070),
    ("achter", 503, 1325, 0.0070), ("achter", 495, 1400, 0.0080), ("achter", 868, 1325, 0.0070), ("achter", 868, 1400, 0.0080),
]  # fmt: skip
# Drukknopen op de broekzakken: draaiing van het beeld, plek (dwars, hoogte) in meter.
ZAKKNOPEN = [
    (0, 0.1293, 0.8114), (90, -0.1245, 0.8117), (90, -0.0908, 0.8106), (90, -0.0380, 0.8195), (90, 0.0105, 0.8185),
    (90, 0.0258, 0.8190), (90, 0.0766, 0.8190), (180, -0.1670, 0.8185),
    (0, -0.1810, 0.8094), (0, -0.1315, 0.8110), (270, -0.0793, 0.8184), (270, -0.0149, 0.8150), (270, 0.0398, 0.8176),
    (270, 0.0950, 0.8090), (180, 0.1625, 0.8185),
    (180, -0.1433, 1.0288), (180, -0.0504, 1.0271), (180, 0.0384, 1.0270),
]  # fmt: skip
ZAKKNOOP_R = 0.0062

# Restanten van de robotarm in het rechterarmsgat: donker (0-255, na uitsmeren) en in dit blok (meter).
REST_DONKER = 95
REST_BLOK = ((-0.30, -0.085), (-0.12, 0.12), (1.385, 1.52))
REST_BUITEN = (-0.1185, 1.41)  # verder naar rechts dan x en hoger dan z steken alleen flarden van de arm uit

# Volgorde en bandbreedte (m) waarin de grenzen naar de plooi getrokken worden.
SNEDE = [
    (LAARS_L, 0.010), (LAARS_R, 0.010), (HUID, 0.003), (RIEM, 0.005), (BORST, 0.005), (BRETEL, 0.004), (BAT_V, 0.009),
    (BAT_A, 0.009), (REST, 0.004), (METAAL, 0.0022),
]  # fmt: skip
MIN_STUK = {HEMD: 4e-4, BROEK: 1.5e-4, HUID: 3e-4, RIEM: 1e-4}  # m2, anders 4e-5: een los lapje kleiner dan dit gaat
# op in de buur met de langste gedeelde grens


# ---------------------------------------------------------------- stappen: kenmerken


class Paden:
    def __init__(self, bron, uit):
        self.bron, self.uit = bron, uit
        self.werk, self.beelden = os.path.join(uit, "werk"), os.path.join(uit, "beelden")
        self.labels, self.json = os.path.join(uit, "labels_driehoek.npy"), os.path.join(uit, "labels.json")
        self.blend = os.path.join(uit, "lichaam_delen_v1.blend")
        for m in (self.werk, self.beelden):
            os.makedirs(m, exist_ok=True)

    def npy(self, naam):
        return os.path.join(self.werk, naam + ".npy")


def _haal(verz, veld, breedte, soort):
    a = np.empty(len(verz) * breedte, soort)
    verz.foreach_get(veld, a)
    return a.reshape(-1, breedte) if breedte > 1 else a


def _som(plek, waarde, n):
    return np.stack([np.bincount(plek, waarde[:, k], n) for k in range(waarde.shape[1])], 1)


def _eenheid(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-20)


def stap_kenmerken(p):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    me = bpy.data.objects["LV01_T_lichaam"].data
    co = _haal(me.vertices, "co", 3, np.float32)
    tri = _haal(me.loops, "vertex_index", 1, np.int32).reshape(-1, 3)
    uv = _haal(me.uv_layers[0].data, "uv", 2, np.float32).reshape(-1, 3, 2)
    kleur = next(i for i in bpy.data.images if i.name.startswith("Color_"))
    pix = np.empty(kleur.size[0] * kleur.size[1] * 4, np.float32)
    kleur.pixels.foreach_get(pix)
    tex = (pix.reshape(kleur.size[1], kleur.size[0], 4)[:, :, :3] * 255 + 0.5).astype(np.uint8)
    n = len(tri)
    a, b, c = (co[tri[:, k]].astype(float) for k in range(3))
    kruis = np.cross(b - a, c - a)
    opp = np.linalg.norm(kruis, axis=1) / 2
    midden = (a + b + c) / 3
    puntnormaal = _eenheid(_som(tri.ravel(), np.repeat(kruis, 3, 0), len(co))).astype(np.float32)

    # Buren over een gedeelde rand; UV-naden zijn dubbele punten, dus eerst punten op dezelfde plek samennemen.
    _, las = np.unique(co, axis=0, return_inverse=True)
    t = las.ravel()[tri]
    rand = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    vlak = np.tile(np.arange(n), 3)
    sleutel = rand[:, 0].astype(np.int64) * len(co) + rand[:, 1]
    volg = np.argsort(sleutel, kind="stable")
    gelijk = np.flatnonzero(sleutel[volg][1:] == sleutel[volg][:-1])
    i, j = vlak[volg[gelijk]], vlak[volg[gelijk + 1]]
    eerste = np.empty((len(co), 3))
    eerste[las.ravel()] = co
    lengte = np.linalg.norm(eerste[rand[volg[gelijk], 0]] - eerste[rand[volg[gelijk], 1]], axis=1)

    def uitsmeren(w, rondes):
        for _ in range(rondes):
            som, gew = w * opp[:, None], opp.copy()
            som = som + _som(i, w[j] * opp[j, None], n) + _som(j, w[i] * opp[i, None], n)
            gew += np.bincount(i, opp[j], n) + np.bincount(j, opp[i], n)
            w = som / (gew[:, None] + 1e-20)
        return w

    # Holte: hoe hard de normaal naar elkaar toe draait over een rand (1/m), daarna licht uitgesmeerd.
    nor = _eenheid(uitsmeren(_eenheid(kruis), 2))
    d = midden[j] - midden[i]
    draai = -np.einsum("ij,ij->i", nor[j] - nor[i], d) / (np.einsum("ij,ij->i", d, d) + 1e-12)
    hol = np.bincount(i, draai * lengte, n) + np.bincount(j, draai * lengte, n)
    hol /= np.bincount(i, lengte, n) + np.bincount(j, lengte, n) + 1e-20
    hol = uitsmeren(hol[:, None], 2)[:, 0]
    px = np.clip((uv.mean(1) * tex.shape[0]).astype(int), 0, tex.shape[0] - 1)
    rgb = tex[px[:, 1], px[:, 0]].astype(float)
    np.savez(p.npy("mesh")[:-4] + ".npz", co=co, tri=tri, uv=uv, pn=puntnormaal, opp=opp, midden=midden, nor=nor)
    np.savez(p.npy("buren")[:-4] + ".npz", i=i, j=j, lengte=lengte, afstand=np.linalg.norm(d, axis=1))
    np.savez(p.npy("kenmerk")[:-4] + ".npz", hol=hol, rgb=uitsmeren(rgb, 2), rgb_breed=uitsmeren(rgb, 8))
    np.save(p.npy("tex"), tex)
    print(f"{n} driehoeken, {len(co)} punten, {len(i)} gedeelde randen; holte", np.percentile(hol, [1, 50, 90, 99]).round(0))


# ---------------------------------------------------------------- kijken


class Kijker:
    """Straaltrekker over de mesh: per beeldpunt de driehoek, zodat labels zonder nieuwe render te tonen zijn."""

    def __init__(self, p):
        from embreex import rtcore_scene
        from embreex.mesh_construction import TriangleMesh

        m = np.load(p.npy("mesh")[:-4] + ".npz")
        self.co, self.tri, self.uv, self.pn, self.midden = (m[k] for k in ("co", "tri", "uv", "pn", "midden"))
        self.tex = np.load(p.npy("tex"), mmap_mode="r")
        self.scene = rtcore_scene.EmbreeScene()
        self._mesh = TriangleMesh(self.scene, self.co[self.tri].astype(np.float32))

    def zicht(self, midden, half, az, el, b, h, weg_m=3.0):
        a, e = math.radians(az), math.radians(el)
        weg = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        re = np.array([math.cos(a), math.sin(a), 0.0])
        op = np.cross(weg, re)
        s, midden = 2 * half / b, np.array(midden, float)
        X, Y = np.meshgrid((np.arange(b) + 0.5 - b / 2) * s, (h / 2 - np.arange(h) - 0.5) * s)
        O = (midden + weg * weg_m + X[..., None] * re + Y[..., None] * op).reshape(-1, 3).astype(np.float32)
        r = self.scene.run(O, np.tile(-weg.astype(np.float32), (len(O), 1)), output=1)
        z = dict(f=r["primID"].reshape(h, b), u=r["u"].reshape(h, b), v=r["v"].reshape(h, b))
        z["diep"] = np.where(z["f"] >= 0, r["tfar"].reshape(h, b), np.inf)
        z.update(weg=weg, re=re, op=op, m=midden, s=s, b=b, h=h, weg_m=weg_m)
        return z

    def plek(self, z, punten):
        q = punten - z["m"]
        return q @ z["re"] / z["s"] + z["b"] / 2, z["h"] / 2 - q @ z["op"] / z["s"], z["weg_m"] - q @ z["weg"]

    def beeld(self, z, lab=None, dek=0.45, lijn=False, alleen=None, tex=True, rooster=False):
        from PIL import Image, ImageDraw

        f, ok = z["f"], z["f"] >= 0
        if alleen is not None:
            ok = ok & np.isin(lab[f], alleen)
        F = f[ok]
        w = np.stack([1 - z["u"][ok] - z["v"][ok], z["u"][ok], z["v"][ok]], 1)[..., None]
        px = np.clip(((self.uv[F] * w).sum(1) * self.tex.shape[0]).astype(int), 0, self.tex.shape[0] - 1)
        c = self.tex[px[:, 1], px[:, 0]] * 1.35 if tex else np.full((len(F), 3), 170.0)
        licht = _eenheid(z["weg"] * 0.6 - z["re"] * 0.7 + z["op"] * 0.45)
        c = c * (0.55 + 0.75 * np.clip((self.pn[self.tri[F]] * w).sum(1) @ licht, 0, 1))[:, None]
        if lab is not None and not lijn and alleen is None:
            c = c * (1 - dek) + KLEUR[lab[F]] * dek
        im = np.full((z["h"], z["b"], 3), 70.0 if alleen is None else 128.0)
        im[ok] = c
        if lab is not None and lijn:
            g = np.where(ok, lab[np.maximum(f, 0)], -1)
            e = np.zeros(g.shape, bool)
            e[:, 1:] |= (g[:, 1:] != g[:, :-1]) & (g[:, 1:] >= 0) & (g[:, :-1] >= 0)
            e[1:] |= (g[1:] != g[:-1]) & (g[1:] >= 0) & (g[:-1] >= 0)
            im[e] = KLEUR[g[e]]
        beeld = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
        if rooster:
            teken = ImageDraw.Draw(beeld)
            for x in range(0, z["b"], 100):
                teken.text((x, 0), str(x), fill=(255, 255, 0))
                teken.line([x, 0, x, z["h"]], fill=(120, 120, 0))
            for y in range(0, z["h"], 100):
                teken.text((0, y), str(y), fill=(255, 255, 0))
                teken.line([0, y, z["b"], y], fill=(120, 120, 0))
        return beeld


def _blad(rij, kolommen, pad):
    from PIL import Image

    b, h = rij[0].size
    blad = Image.new("RGB", (b * kolommen, h * -(-len(rij) // kolommen)))
    for k, im in enumerate(rij):
        blad.paste(im, (k % kolommen * b, k // kolommen * h))
    blad.save(pad, quality=90)
    print(os.path.basename(pad), flush=True)


# ---------------------------------------------------------------- stappen: labels


def _binnen(x, y, omtrek):
    """Even-oneven-regel, voor alle punten tegelijk."""
    uit = np.zeros(len(x), bool)
    for (x0, y0), (x1, y1) in zip(omtrek, omtrek[1:] + omtrek[:1]):
        if y0 != y1:
            uit ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return uit


def _teken(k, nor, rgb_breed):
    c = k.midden
    x, y, z = c.T
    lab = np.full(len(c), BROEK, np.int8)
    lab[z < BOORD_Z] = np.where(x[z < BOORD_Z] > 0, LAARS_L, LAARS_R)
    dx, dy = np.abs(x) - SCHACHT[0], y - SCHACHT[1]
    over = np.hypot(dx, dy) - np.interp(np.degrees(np.arctan2(dy, dx)), np.arange(-165, 180, 30), SCHACHT_R, period=360)
    omslag = (z > OMSLAG_Z) & (z < BOORD_Z) & ((over > 0) | (over > -0.004) & (nor[:, 2] < -0.6))
    lab[omslag] = BROEK
    lab[z > np.interp(y, *np.transpose(RIEM_ONDER))] = RIEM
    lab[z > np.interp(y, *np.transpose(RIEM_BOVEN))] = HEMD
    for ax, az in ARM:
        lab[(x > ax) & (z > az)] = HUID
    beelden = {n: k.zicht(*v) for n, v in KIJK.items()}
    plek = {n: k.plek(b, c) for n, b in beelden.items()}

    def masker(naam, omtrek, diep=None, gat=None, uit=None, voor_lijn=None, achter_lijn=None, **blok):
        u, v, d = plek[naam]
        m = _binnen(u, v, omtrek)
        if gat:
            m &= ~_binnen(u, v, gat)
        if diep is not None:
            b = beelden[naam]
            i = np.flatnonzero(m)
            ui, vi = np.clip(u[i].astype(int), 0, b["b"] - 1), np.clip(v[i].astype(int), 0, b["h"] - 1)
            buiten = (u[i] < 0) | (v[i] < 0) | (u[i] >= b["b"]) | (v[i] >= b["h"])
            m[i] = ~buiten & (d[i] < b["diep"][vi, ui] + diep)
        if voor_lijn:
            m &= y < np.interp(z, *np.transpose(voor_lijn)) + BORST_Y_LINKS * (x > 0)
        if achter_lijn:
            m &= y > np.interp(z, *np.transpose(achter_lijn)) - RUG_BINNEN[1] * (np.abs(x) < RUG_BINNEN[0])
        for as_, (laag, hoog) in blok.items():
            q = c[:, "xyz".index(as_)]
            m &= (q > laag) & (q < hoog)
        return m & np.isin(lab, uit) if uit else m

    for label, naam, omtrek, opties in TEKENING:
        lab[masker(naam, omtrek, **opties)] = label
    lab[masker("riem_rechts", BATTERIJ_VOOR[0], x=(-1, 0)) & masker("riem_voor", BATTERIJ_VOOR[1])] = BAT_V
    lab[masker("riem_rechts", BATTERIJ_ACHTER[0], x=(-1, 0)) & masker("riem_achter", BATTERIJ_ACHTER[1])] = BAT_A
    donker = rgb_breed.mean(1) < REST_DONKER
    for q, (laag, hoog) in zip((x, y, z), REST_BLOK):
        donker &= (q > laag) & (q < hoog)
    u, v, _ = plek["rechts"]
    lab[(x < REST_BUITEN[0]) & (z > REST_BUITEN[1]) & np.isin(lab, (HUID, HEMD))] = REST
    lab[donker & np.isin(lab, (HUID, HEMD)) & (_binnen(u, v, ARMSGAT_R) | (x < -0.105) & (z > 1.40))] = REST

    # Knoppen: een bol rond het punt waar de straal de mesh raakt; het hart ligt vast.
    hart = np.zeros(len(c), bool)
    raak = [(beelden[n], u, v, r) for n, u, v, r in KNOPEN]
    zak = {a: k.zicht((0, 0, 0.92), 0.25, a, 0, 1600, 1200, 0.225 if a in (90, 270) else 3.0) for a in (0, 90, 180, 270)}
    raak += [(zak[a], 800 + u / zak[a]["s"], 600 - (h - 0.92) / zak[a]["s"], ZAKKNOOP_R) for a, u, h in ZAKKNOPEN]
    for nr, (b, u, v, r) in enumerate(raak):
        f = b["f"][int(v), int(u)]
        if f < 0:
            raise SystemExit(f"knop {nr} raakt niets")
        afst = np.linalg.norm(c - c[f], axis=1)
        lab[afst < r] = METAAL
        hart |= afst < 0.7 * r
    return lab, hart


def _snede(lab, label, band, vast, bur, kost):
    """Minimale snede tussen `label` en de rest, binnen een band rond de huidige grens."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import breadth_first_order, dijkstra, maximum_flow

    i, j, n = bur["i"], bur["j"], len(lab)
    is_l = lab == label
    grens = is_l[i] != is_l[j]
    bron = np.unique(np.concatenate([i[grens], j[grens]]))
    if not len(bron):
        return lab
    graaf = coo_matrix((bur["afstand"] + 1e-9, (i, j)), (n, n)).tocsr()
    ver = dijkstra(graaf, False, bron, min_only=True, limit=band)
    los = np.isfinite(ver) & ~vast
    # Knoop 0 = label, knoop 1 = rest; losse driehoeken krijgen hun eigen knoop.
    knoop = np.where(is_l, 0, 1)
    knoop[los] = 2 + np.arange(los.sum())
    a, b = knoop[i], knoop[j]
    houd = a != b
    a, b, w = a[houd], b[houd], np.maximum(1, np.round(kost[houd] * 2e6)).astype(np.int64)
    m = 2 + int(los.sum())
    cap = coo_matrix((np.concatenate([w, w]), (np.concatenate([a, b]), np.concatenate([b, a]))), (m, m)).tocsr()
    cap.data = np.minimum(cap.data, 2**30)
    cap = cap.astype(np.int32)
    over = cap - maximum_flow(cap, 0, 1).flow
    over.data[over.data < 0] = 0
    over.eliminate_zeros()
    kant = np.zeros(m, bool)
    kant[breadth_first_order(over, 0, return_predecessors=False)] = True
    nieuw = kant[knoop]
    uit = lab.copy()
    uit[nieuw] = label
    verlies = is_l & ~nieuw
    if verlies.any():
        # Wat het label afgeeft, krijgt het label van de dichtste driehoek die er nooit bij hoorde.
        van = np.flatnonzero(~nieuw & ~verlies & np.isfinite(ver))
        _, _, wie = dijkstra(graaf, False, van, min_only=True, limit=3 * band, return_predecessors=True)
        q = np.flatnonzero(verlies)
        raakt = wie[q] >= 0
        uit[q[raakt]] = lab[wie[q[raakt]]]
    print(f"  {NAMEN[label]:16s} band {int(los.sum()):7d}  erbij {int((nieuw & ~is_l).sum()):6d}  eraf {int(verlies.sum()):6d}", flush=True)
    return uit


def _stukken(lab, bur):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    i, j = bur["i"], bur["j"]
    g = lab[i] == lab[j]
    return connected_components(coo_matrix((np.ones(g.sum(), np.int8), (i[g], j[g])), (len(lab),) * 2), False)[1]


def _opruimen(lab, vast, bur, opp):
    for ronde in range(8):
        st = _stukken(lab, bur)
        groot = np.bincount(st, opp)
        van = np.zeros(len(groot), int)
        van[st] = lab
        klein = groot < np.array([MIN_STUK.get(q, 4e-5) for q in range(len(NAMEN))])[van]
        klein[st[vast]] = False
        i, j = bur["i"], bur["j"]
        g = (st[i] != st[j]) & (klein[st[i]] | klein[st[j]])
        a = np.concatenate([st[i[g]], st[j[g]]])
        b = np.concatenate([lab[j[g]], lab[i[g]]]).astype(np.int64)
        w = np.concatenate([bur["lengte"][g]] * 2)
        k = klein[a]
        if not k.any():
            break
        stem = np.zeros((klein.sum(), len(NAMEN)))
        nr = np.cumsum(klein) - 1
        np.add.at(stem, (nr[a[k]], b[k]), w[k])
        doel = np.where(stem.any(1), stem.argmax(1), -1)
        q = np.flatnonzero(klein[st])
        d = doel[nr[st[q]]]
        lab[q[d >= 0]] = d[d >= 0]
        print(f"  opruimen {ronde}: {int(klein.sum())} snippers", flush=True)
    return lab


def _cijfers(lab, bur, opp, midden):
    st = _stukken(lab, bur)
    groot = np.bincount(st, opp)
    van = np.zeros(len(groot), int)
    van[st] = lab
    i, j = bur["i"], bur["j"]
    g = lab[i] != lab[j]
    paar = np.zeros((len(NAMEN),) * 2)
    np.add.at(paar, (lab[i[g]], lab[j[g]]), bur["lengte"][g])
    paar += paar.T
    uit = {}
    for k, naam in enumerate(NAMEN):
        m = lab == k
        s = np.flatnonzero(van == k)
        s = s[np.argsort(-groot[s], kind="stable")]
        uit[naam] = dict(
            nummer=k, driehoeken=int(m.sum()), oppervlakte_cm2=round(float(opp[m].sum() * 1e4), 1), stukken=len(s),
            grootste_stukken_cm2=[round(float(groot[q] * 1e4), 2) for q in s[:8]],
            grens_cm=round(float(paar[k].sum() * 100), 1),
            grenst_aan_cm={NAMEN[q]: round(float(paar[k, q] * 100), 1) for q in np.argsort(-paar[k]) if paar[k, q] > 0},
            blok_m=[midden[m].min(0).round(3).tolist(), midden[m].max(0).round(3).tolist()] if m.any() else None,
        )  # fmt: skip
    return uit


def stap_labels(p):
    k = Kijker(p)
    ken = np.load(p.npy("kenmerk")[:-4] + ".npz")
    bur = dict(np.load(p.npy("buren")[:-4] + ".npz"))
    mesh = np.load(p.npy("mesh")[:-4] + ".npz")
    opp = mesh["opp"]
    i, j = bur["i"], bur["j"]
    lab, vast = _teken(k, mesh["nor"], ken["rgb_breed"])
    np.save(p.npy("tekening"), lab)
    holte = np.maximum(0, (ken["hol"][i] + ken["hol"][j]) / 2)
    sprong = np.linalg.norm(ken["rgb"][i] - ken["rgb"][j], axis=1) / (bur["afstand"] + 2e-4) / 1000  # per mm
    kost = bur["lengte"] * (0.02 + np.exp(-holte / 120.0) * (0.5 + 0.5 * np.exp(-sprong / 12.0)))
    lab = _opruimen(lab, vast, bur, opp)
    for label, band in SNEDE:
        lab = _snede(lab, label, band, vast, bur, kost)
    lab = _opruimen(lab, vast, bur, opp).astype(np.int8)
    np.save(p.labels, lab)
    cijfers = _cijfers(lab, bur, opp, k.midden)
    with open(p.json, "w", encoding="utf-8") as f:
        json.dump(dict(legenda=dict(enumerate(NAMEN)), driehoeken=len(lab), labels=cijfers), f, indent=1, ensure_ascii=False)
    for n, c in cijfers.items():
        print(f"{n:16s}{c['driehoeken']:9d}{c['oppervlakte_cm2']:9.1f} cm2 {c['stukken']:3d} st {c['grens_cm']:7.1f} cm", c["grootste_stukken_cm2"], c["grenst_aan_cm"])


# ---------------------------------------------------------------- stappen: beelden en blend

DICHTBIJ = {
    "borst": KIJK["voor"],
    "rug": KIJK["achter"],
    "riem_voor": KIJK["riem_voor"],
    "riem_achter": KIJK["riem_achter"],
    "batterijen": KIJK["riem_rechts"],
    "riem_links": KIJK["riem_links"],
    "oksel_voor": KIJK["oksel_voor"],
    "oksel_achter": KIJK["oksel_achter"],
    "armsgat_rechts": ((-0.12, 0, 1.43), 0.12, 270, 0, 1200, 1200),
    "schouder_l": ((0.09, 0, 1.51), 0.09, 60, 30, 1000, 1000),
    "schouder_r": ((-0.08, 0, 1.51), 0.09, 300, 30, 1000, 1000),
    "boven": KIJK["boven"],
    "omslag_l_voor": ((0.14, 0, 0.22), 0.1, 20, -15, 1000, 1000),
    "omslag_l_achter": ((0.14, 0, 0.22), 0.1, 200, -15, 1000, 1000),
    "omslag_r_voor": ((-0.15, 0, 0.22), 0.1, 340, -15, 1000, 1000),
    "omslag_r_achter": ((-0.15, 0, 0.22), 0.1, 160, -15, 1000, 1000),
    "schuin_borst_l": ((0.05, -0.05, 1.27), 0.17, 60, 0, 1000, 1000, 0.13),
    "schuin_borst_r": ((-0.05, -0.05, 1.27), 0.17, 300, 0, 1000, 1000),
    "schuin_rug_l": ((0.05, 0.05, 1.27), 0.17, 125, 0, 1000, 1000, 0.13),
    "schuin_rug_r": ((-0.05, 0.05, 1.27), 0.17, 235, 0, 1000, 1000),
    "zak_l": ((0, 0, 0.77), 0.14, 90, 0, 1200, 1000, 0.225),
    "zak_r": ((0, 0, 0.77), 0.14, 270, 0, 1200, 1000),
}


def stap_beelden(p, wat=("rondom", "dichtbij", "apart")):
    k, lab = Kijker(p), np.load(p.labels)
    if "rondom" in wat:
        z = [k.zicht((0.12, 0, 0.78), 0.5, a, 0, 900, 1440) for a in (0, 45, 90, 180, 270, 315)]
        _blad([k.beeld(q, lab, 0.6) for q in z], 3, os.path.join(p.beelden, "rondom_kleur.jpg"))
        _blad([k.beeld(q, lab, lijn=True) for q in z], 3, os.path.join(p.beelden, "rondom_lijn.jpg"))
    for naam, v in DICHTBIJ.items():
        if "dichtbij" in wat or naam in wat:
            z = k.zicht(*v)
            _blad([k.beeld(z, lab, lijn=True), k.beeld(z, lab, 0.5)], 2, os.path.join(p.beelden, f"dichtbij_{naam}.jpg"))
    if "apart" in wat:
        for nr, naam in enumerate(NAMEN):
            q = k.midden[lab == nr]
            lo, hi = q.min(0), q.max(0)
            half = float(np.linalg.norm(hi - lo) / 2 * 1.02)
            m = (lo + hi) / 2
            kijkers = []
            # Alleen de driehoeken van dit label in de scène: wat erachter verdwaald ligt, wordt dan ook zichtbaar.
            deel = Kijker.__new__(Kijker)
            sel = np.flatnonzero(lab == nr)
            from embreex import rtcore_scene
            from embreex.mesh_construction import TriangleMesh

            deel.co, deel.tri, deel.uv, deel.pn, deel.midden, deel.tex = k.co, k.tri[sel], k.uv[sel], k.pn, k.midden[sel], k.tex
            deel.scene = rtcore_scene.EmbreeScene()
            deel._mesh = TriangleMesh(deel.scene, deel.co[deel.tri].astype(np.float32))
            for a in (0, 90, 180, 270):
                kijkers.append(deel.beeld(deel.zicht(m, half, a, 0, 700, 700)))
            _blad(kijkers, 4, os.path.join(p.beelden, f"apart_{nr:02d}_{naam}.jpg"))


def stap_kijk(p, wat):
    k = Kijker(p)
    for naam in wat:
        k.beeld(k.zicht(*KIJK[naam]), rooster=True).save(os.path.join(p.werk, f"kijk_{naam}.jpg"), quality=92)


def stap_blend(p):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=p.bron)
    lab = np.load(p.labels)
    me = bpy.data.objects["LV01_T_lichaam"].data
    if len(me.polygons) != len(lab):
        raise SystemExit("labels horen niet bij deze mesh")
    me.attributes.new("lv01_deel", "INT", "FACE").data.foreach_set("value", lab.astype(np.int32))
    bron = me.materials[0]
    me.materials.clear()
    for nr, naam in enumerate(NAMEN):
        m = bron.copy()
        m.name = f"LV01_M_{nr:02d}_{naam}"
        m.diffuse_color = (*(KLEUR[nr] / 255), 1.0)
        me.materials.append(m)
    me.polygons.foreach_set("material_index", lab.astype(np.int32))
    me.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=p.blend, copy=True)


def stap_cycles(p):
    import bpy
    from mathutils import Vector

    m = np.load(p.npy("mesh")[:-4] + ".npz")
    lab = np.load(p.labels)
    bpy.ops.wm.open_mainfile(filepath=p.blend)
    ob = bpy.data.objects["LV01_T_lichaam"]
    me = ob.data
    print("punten gelijk:", np.array_equal(_haal(me.vertices, "co", 3, np.float32), m["co"]))
    print("driehoeken gelijk:", np.array_equal(_haal(me.loops, "vertex_index", 1, np.int32).reshape(-1, 3), m["tri"]))
    print("attribuut gelijk:", np.array_equal(_haal(me.attributes["lv01_deel"].data, "value", 1, np.int32), lab))
    print("slots gelijk:", np.array_equal(_haal(me.polygons, "material_index", 1, np.int32), lab), len(me.materials))
    sc = bpy.data.scenes.new("LT_controle")
    sc.collection.objects.link(ob)
    ob.hide_render = False
    sc.render.engine, sc.cycles.device, sc.cycles.samples = "CYCLES", "CPU", 10
    sc.cycles.use_denoising = True
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("LT_wereld")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.7, 0.7, 0.72, 1)
    zon = bpy.data.objects.new("LT_zon", bpy.data.lights.new("LT_zon", "SUN"))
    zon.data.energy = 2.2
    cam = bpy.data.objects.new("LT_cam", bpy.data.cameras.new("LT_cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 1.6
    for o in (zon, cam):
        sc.collection.objects.link(o)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 750, 1200
    # Half labelkleur, half texture: de materiaalslots zelf doen het werk.
    for nr, mat in enumerate(me.materials):
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        meng = nt.nodes.new("ShaderNodeMix")
        meng.data_type = "RGBA"
        meng.inputs[0].default_value = 0.55
        van = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.new(van, meng.inputs[6])
        meng.inputs[7].default_value = (*((KLEUR[nr] / 255) ** 2.2), 1)
        nt.links.new(meng.outputs[2], bsdf.inputs["Base Color"])
    for a in (0, 90, 180, 270):
        r = math.radians(a)
        weg = Vector((math.sin(r), -math.cos(r), 0))
        cam.location, cam.rotation_euler = Vector((0.12 * math.cos(r), 0.12 * math.sin(r), 0.78)) + weg * 4, (math.pi / 2, 0, r)
        zon.rotation_euler = (weg + Vector((0, 0, 0.7))).to_track_quat("Z", "Y").to_euler()
        sc.render.filepath = os.path.join(p.beelden, f"cycles_{a:03d}.png")
        bpy.ops.render.render(write_still=True, scene=sc.name)


STAPPEN = {"kenmerken": stap_kenmerken, "labels": stap_labels, "beelden": stap_beelden, "blend": stap_blend, "cycles": stap_cycles}


def main(argv):
    p = Paden(os.path.abspath(argv[0]), os.path.abspath(argv[1]))
    for stap in argv[2:] or list(STAPPEN):
        print("==", stap, flush=True)
        stap, _, wat = stap.partition(":")
        {**STAPPEN, "kijk": stap_kijk}[stap](p, *([wat.split(",")] if wat else []))


if __name__ == "__main__":
    main(sys.argv[1:])
