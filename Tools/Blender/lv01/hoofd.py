"""Bouwt het hoge model van het hoofd van het level 1-personage: huid met hals tot onder de sleutelbeenderen, en twee ogen.

De vorm is een afstandsveld op een raster. Eerst de schedel met het gezicht als één oppervlak door gemeten punten, dan de
hals en de borst, dan neus, ogen, lippen en oren, en daarna de spieren, vetkussens, pezen en plooien als streken op het
veld (zoals een penseel in een sculptprogramma, maar herhaalbaar). Blender maakt er met OpenVDB één gesloten mesh van.

Alles staat in centimeter in de ruimte van de referentiebeelden (x opzij, y naar achter, z boven de vloer; hij kijkt naar
-Y). Pas bij het maken van de mesh gaat het naar meter en naar Manny's gewrichten. Het rekenwerk vraagt alleen numpy.

Gebruik in Blender:
    import hoofd
    hoofd.bouw()                      # collectie LV01_hoofd_hoog
    hoofd.bouw(asymmetrie=False)      # de zuiver symmetrische basis
"""

import math

import numpy as np

COLLECTIE = "LV01_hoofd_hoog"
VOXEL = 0.068  # cm
GRENZEN = ((0.0, 10.2), (-17.4, 9.6), (142.6, 182.4))  # de helft met x >= 0; de andere helft is het spiegelbeeld

# ---------------------------------------------------------------------------------------------------------------------
# Maten (cm, referentieruimte). Hoogten en breedten uit Front.png, diepten uit het gemiddelde van Right.png en Left.png,
# verhoudingen in het gezicht uit de close-up LV01-gezicht.png.

OOG = np.array([3.15, -10.95, 170.35])
OOG_R = 1.20
HOORNVLIES = (-0.49, 0.80)  # y van het midden tegenover de oogbol, en de straal
IRIS, PUPIL = 0.57, 0.22  # stralen
# de lidranden tegenover het midden van de oogbol: x, boven, onder; buiten de pupil dekt de huidplooi de bovenrand af
LID = np.array([(-1.42, -1.06, -0.75, -0.47, -0.20, 0.15, 0.55, 0.90, 1.24), (-0.36, -0.16, 0.08, 0.24, 0.29, 0.28, 0.20, 0.06, -0.18),
                (-0.46, -0.50, -0.54, -0.57, -0.57, -0.57, -0.53, -0.44, -0.28)])
# de onderkant van de huidplooi: x, hoogte en diepte tegenover de oogbol, en de dikte (straal)
PLOOI = ((-1.15, 0.36, -1.95, 0.34), (-0.60, 0.27, -1.95, 0.36), (-0.20, 0.23, -1.88, 0.38), (0.20, 0.18, -1.80, 0.40), (0.60, 0.07, -1.60, 0.41),
         (0.95, -0.09, -1.32, 0.40), (1.30, -0.30, -0.92, 0.37), (1.70, -0.46, -0.36, 0.32), (2.20, -0.56, 0.30, 0.22))
MIDDEN = np.array([0.0, -4.5, 169.5])  # het schedeloppervlak is van hieruit in elke richting één keer te raken

SCHEDEL = [
    # middellijn, van de kruin over het gezicht naar onder de kin
    (0, -4.0, 180.95), (0, -7.4, 180.55), (0, -9.75, 179.5), (0, -11.6, 178.0), (0, -12.8, 176.0), (0, -13.1, 174.4), (0, -13.9, 173.1),
    (0, -14.2, 172.1), (0, -12.9, 170.2), (0, -12.4, 167.8), (0, -13.35, 165.5), (0, -13.4, 164.3), (0, -12.9, 163.1), (0, -12.85, 162.1),
    (0, -12.6, 161.3), (0, -12.3, 160.4), (0, -11.6, 159.6), (0, -9.2, 159.5), (0, -6.0, 159.5),
    # middellijn achter
    (0, -1.0, 180.05), (0, 0.8, 179.0), (0, 2.5, 177.0), (0, 3.5, 175.0), (0, 4.0, 172.7), (0, 3.4, 170.0), (0, 2.3, 168.0), (0, 1.6, 166.0),
    (0, 0.2, 162.5),
    # voorhoofd en kruin
    (2.4, -12.3, 175.8), (4.2, -10.9, 175.6), (2.4, -10.9, 178.0), (4.2, -8.9, 177.9), (5.5, -8.9, 175.2), (3.0, -13.0, 173.3), (4.9, -11.1, 173.3),
    (2.7, -3.2, 180.35), (4.4, -3.0, 179.2), (5.4, -2.7, 178.4), (6.15, -2.4, 177.3),
    # slaap: de ingevallen kuil achter de rand van het voorhoofd
    (5.8, -8.4, 172.9), (6.05, -6.4, 172.4), (6.6, -5.0, 174.4), (6.4, -3.4, 171.0),
    # zijkant en achterkant van de schedel
    (6.6, -2.0, 176.3), (6.9, -1.8, 175.2), (7.0, -1.5, 173.8), (6.9, -1.0, 172.0), (6.0, 1.8, 173.0), (3.7, 3.4, 173.0), (6.1, -0.2, 169.0),
    (4.2, 2.2, 168.8), (3.4, 1.3, 166.0), (5.4, 0.4, 177.0), (3.2, 2.2, 176.8),
    # oogkas en wenkbrauwrand
    (2.9, -13.0, 172.0), (5.0, -11.4, 171.8), (5.75, -9.7, 170.3), (3.2, -11.6, 170.3), (1.6, -12.3, 170.0),
    # jukbeen en jukboog
    (4.4, -10.7, 168.2), (5.55, -9.2, 168.5), (6.1, -7.2, 168.8), (6.35, -4.6, 169.2),
    # bovenkaak en wang
    (2.5, -11.5, 167.6), (2.6, -11.75, 165.5), (1.3, -12.95, 165.0), (2.0, -12.4, 164.8), (4.1, -10.6, 165.5), (4.8, -8.5, 165.4), (5.5, -5.8, 165.6),
    # mond en kin
    (1.6, -12.8, 163.0), (2.9, -11.6, 163.0), (3.6, -10.2, 162.8), (4.5, -7.8, 162.9), (1.5, -12.2, 160.7), (2.9, -10.9, 160.7),
    # kaakhoek en kaaklijn
    (5.8, -3.4, 165.4), (5.45, -3.9, 163.4), (4.9, -5.6, 161.9), (4.1, -8.0, 160.7), (2.2, -10.9, 159.5),
    (2.8, -7.0, 160.4), (1.6, -9.2, 159.5), (3.6, -4.0, 161.8),
]

# hoogte: (halve breedte, voorkant y, achterkant y)
HALS = [
    (146, 6.6, -4.4, 7.4), (149, 6.3, -4.6, 7.9), (151, 6.0, -5.0, 8.3), (154, 5.6, -5.4, 7.6), (157, 5.2, -5.3, 5.2),
    (160, 4.9, -4.7, 0.9), (163, 4.4, -4.2, -0.4), (167, 4.2, -4.2, -0.4), (170, 3.4, -5.0, -0.4),
]

# groeven en ruggen, punt voor punt uit de kale beelden op de huid gelegd: scherpte, en per punt x, y, z, bereik en hoogte
GROEVEN = [
    # voorhoofd: vier lange vouwen met een rol eronder
    (0.75, [(0.00, -13.73, 173.28, 0.36, -0.24), (0.59, -13.68, 173.28, 0.36, -0.24), (2.21, -13.38, 173.36, 0.36, -0.24),
           (4.27, -11.97, 173.32, 0.36, -0.24), (5.04, -11.03, 173.02, 0.36, -0.24), (5.50, -10.44, 172.54, 0.36, -0.24)]),
    (0, [(0.00, -13.95, 172.87, 0.5, 0.084), (0.57, -13.82, 172.88, 0.5, 0.084), (2.18, -13.48, 172.96, 0.5, 0.084),
           (4.24, -12.11, 172.91, 0.5, 0.084), (5.01, -11.29, 172.61, 0.5, 0.084), (5.47, -10.64, 172.12, 0.5, 0.084)]),
    (0.75, [(0.00, -13.30, 174.04, 0.36, -0.26), (0.64, -13.31, 174.04, 0.36, -0.26), (1.19, -13.25, 174.16, 0.36, -0.26),
           (2.14, -13.04, 174.26, 0.36, -0.26), (3.76, -12.19, 174.05, 0.36, -0.26), (4.88, -10.92, 173.75, 0.36, -0.26),
           (5.48, -10.14, 173.23, 0.36, -0.26)]),
    (0, [(0.00, -13.54, 173.63, 0.5, 0.091), (0.61, -13.53, 173.63, 0.5, 0.091), (1.16, -13.46, 173.75, 0.5, 0.091),
           (2.11, -13.23, 173.86, 0.5, 0.091), (3.73, -12.38, 173.64, 0.5, 0.091), (4.84, -11.20, 173.33, 0.5, 0.091),
           (5.44, -10.42, 172.82, 0.5, 0.091)]),
    (0.75, [(0.00, -13.02, 174.82, 0.36, -0.24), (0.69, -13.01, 174.83, 0.36, -0.24), (1.24, -12.94, 174.97, 0.36, -0.24),
           (2.19, -12.70, 175.06, 0.36, -0.24), (3.83, -11.70, 174.91, 0.36, -0.24), (5.09, -10.15, 174.53, 0.36, -0.24),
           (5.74, -9.05, 174.02, 0.36, -0.24)]),
    (0, [(0.00, -13.12, 174.42, 0.5, 0.084), (0.67, -13.14, 174.43, 0.5, 0.084), (1.21, -13.08, 174.57, 0.5, 0.084),
           (2.17, -12.88, 174.65, 0.5, 0.084), (3.80, -11.95, 174.49, 0.5, 0.084), (5.06, -10.41, 174.11, 0.5, 0.084),
           (5.70, -9.41, 173.60, 0.5, 0.084)]),
    (0.75, [(0.00, -12.86, 175.69, 0.36, -0.18), (0.75, -12.82, 175.70, 0.36, -0.18), (1.30, -12.67, 175.87, 0.36, -0.18),
           (2.26, -12.29, 175.99, 0.36, -0.18), (3.77, -11.26, 175.86, 0.36, -0.18), (5.02, -9.86, 175.40, 0.36, -0.18),
           (5.57, -9.17, 174.92, 0.36, -0.18)]),
    (0, [(0.00, -12.93, 175.28, 0.5, 0.063), (0.72, -12.91, 175.29, 0.5, 0.063), (1.27, -12.80, 175.46, 0.5, 0.063),
           (2.23, -12.48, 175.58, 0.5, 0.063), (3.74, -11.52, 175.44, 0.5, 0.063), (4.99, -10.11, 174.98, 0.5, 0.063),
           (5.53, -9.45, 174.50, 0.5, 0.063)]),
    # slaap: de ader en de rand van het slaapbeen
    (0, [(6.38, -5.42, 173.99, 0.6, 0), (6.26, -5.94, 174.41, 0.6, 0.1), (6.08, -6.65, 174.55, 0.6, 0.12), (5.90, -7.43, 174.21, 0.6, 0.11),
           (5.77, -7.94, 173.55, 0.6, 0.08), (5.77, -8.57, 173.25, 0.6, 0)]),
    (0.5, [(5.71, -10.10, 171.70, 0.4, 0), (5.45, -10.55, 172.48, 0.4, -0.14), (4.66, -11.68, 172.83, 0.4, -0.18),
           (3.46, -12.77, 172.64, 0.4, -0.14), (2.79, -13.26, 172.26, 0.4, 0)]),
    # jukboog: een harde rand tot voor het oor, met de holte eronder
    (0, [(4.50, -10.60, 167.72, 0.8, 0), (5.42, -9.71, 168.37, 1, 0.12), (5.86, -8.62, 169.01, 1.1, 0.18), (6.15, -7.17, 169.80, 1.1, 0.20),
           (6.17, -5.70, 170.45, 1, 0.14), (6.23, -4.66, 170.81, 0.8, 0)]),
    (0, [(6.32, -4.55, 169.76, 0.8, 0), (6.20, -5.72, 168.38, 1.1, -0.34), (5.83, -7.10, 167.66, 1.3, -0.46), (5.46, -8.50, 167.18, 1.4, -0.42),
           (4.99, -9.73, 166.76, 1.3, -0.26)]),
    (0, [(5.04, -9.80, 167.09, 1.1, -0.75), (4.94, -9.23, 166.03, 1.2, -0.9), (4.63, -8.33, 164.92, 1.3, -0.66), (4.70, -7.41, 163.91, 1.2, -0.36),
           (5.12, -6.46, 163.15, 1, 0)]),
    # wal: de rand naar de wang, de vouw onder het lid en twee plooien
    (0.75, [(1.32, -12.22, 169.76, 0.58, -0.14), (1.71, -11.97, 169.14, 0.58, -0.3), (2.38, -12.25, 168.61, 0.58, -0.4),
           (3.12, -12.14, 168.26, 0.58, -0.42), (3.83, -11.87, 168.24, 0.58, -0.4), (4.32, -11.72, 168.51, 0.58, -0.32),
           (4.67, -11.49, 168.83, 0.58, -0.2), (4.88, -11.17, 169.36, 0.58, 0)]),
    (0.7, [(2.02, -12.05, 169.61, 0.26, -0.05), (2.64, -12.22, 169.30, 0.26, -0.1), (3.32, -12.17, 169.20, 0.26, -0.11),
           (4.01, -11.91, 169.32, 0.26, -0.1), (4.43, -11.55, 169.67, 0.26, -0.05)]),
    (0.7, [(2.22, -12.23, 169.03, 0.26, -0.03), (2.87, -12.30, 168.71, 0.26, -0.07), (3.64, -12.12, 168.66, 0.26, -0.08),
           (4.40, -11.74, 168.96, 0.26, -0.05)]),
    # kraaienpoten
    (0.8, [(5.89, -10.32, 170.32, 0.46, -0.14), (5.97, -9.95, 170.11, 0.46, -0.22), (5.97, -9.32, 170.00, 0.46, -0.20),
           (5.98, -8.68, 169.94, 0.46, -0.14), (6.08, -7.98, 169.90, 0.46, -0.06), (6.14, -7.30, 169.90, 0.46, 0)]),
    (0.75, [(5.95, -9.92, 169.63, 0.3, 0), (6.07, -9.20, 169.30, 0.3, -0.18), (5.88, -8.63, 169.08, 0.3, -0.18), (5.99, -7.91, 168.85, 0.3, 0)]),
    (0.75, [(5.48, -10.43, 168.89, 0.3, 0), (5.47, -9.69, 168.45, 0.3, -0.2), (5.51, -9.06, 168.01, 0.3, -0.22), (5.63, -8.33, 167.68, 0.3, -0.14),
           (5.66, -7.81, 167.43, 0.3, 0)]),
    # neus-lippenplooi: van boven de vleugel langs de mondhoek tot naast de kin, met de wang als kussen ernaast
    (0, [(2.40, -11.60, 167.40, 0.8, 0), (3.13, -11.35, 165.98, 0.85, 0.14), (3.66, -10.80, 164.56, 0.8, 0.24), (3.91, -9.60, 163.25, 0.7, 0.22),
           (3.89, -9.45, 161.99, 0.6, 0)]),
    (0.3, [(1.95, -12.0, 167.6, 0.5, -0.12), (2.15, -12.15, 166.85, 0.7, -0.34), (2.47, -11.84, 165.72, 0.8, -0.38),
           (2.99, -11.55, 164.72, 0.8, -0.38), (3.24, -11.23, 163.79, 0.7, -0.3), (3.34, -10.76, 162.66, 0.6, -0.24),
           (3.34, -10.52, 161.60, 0.5, -0.16), (3.11, -10.67, 160.69, 0.45, 0)]),
    (0.9, [(1.95, -12.0, 167.6, 0.28, 0), (2.15, -12.15, 166.85, 0.3, 0), (2.47, -11.84, 165.72, 0.3, -0.24),
           (2.99, -11.55, 164.72, 0.3, -0.24), (3.24, -11.23, 163.79, 0.3, -0.22), (3.34, -10.76, 162.66, 0.28, -0.2),
           (3.34, -10.52, 161.60, 0.26, -0.16), (3.11, -10.67, 160.69, 0.25, 0)]),
    (0.3, [(4.20, -10.09, 164.95, 0.5, -0.12), (3.97, -9.71, 163.86, 0.6, -0.24), (3.92, -9.50, 162.84, 0.6, -0.26),
           (3.88, -9.46, 161.87, 0.55, -0.2), (3.68, -9.73, 161.29, 0.5, -0.05)]),
    (0.9, [(4.20, -10.09, 164.95, 0.26, -0.12), (3.97, -9.71, 163.86, 0.28, -0.2), (3.92, -9.50, 162.84, 0.28, -0.22),
           (3.88, -9.46, 161.87, 0.28, -0.2), (3.68, -9.73, 161.29, 0.26, -0.1)]),
    (0, [(4.17, -9.07, 163.83, 0.8, 0.06), (4.18, -8.79, 162.57, 0.8, 0.1), (4.13, -8.72, 161.42, 0.7, 0.06)]),
    # mondhoek omlaag
    (0.6, [(2.65, -11.91, 162.99, 0.45, -0.18), (2.91, -11.41, 162.59, 0.45, -0.22), (3.02, -11.08, 162.02, 0.45, -0.18),
           (2.93, -11.17, 161.48, 0.45, 0)]),
    # onder en achter de kaakrand valt de hals terug
    (0.25, [(5.90, -3.84, 165.96, 1.1, -0.55), (5.91, -3.89, 164.37, 1.2, -0.8), (5.68, -4.40, 162.99, 1.2, -0.75), (5.02, -5.56, 161.85, 1.1, -0.7),
           (4.19, -6.67, 160.96, 1, -0.5), (3.05, -7.54, 160.24, 0.8, -0.1)]),
    # hals: twee strengen losse huid van de kin naar het halskuiltje, de halsspier en de kuilen ernaast
    (0.2, [(1.03, -5.45, 158.38, 0.45, 0.2), (1.08, -6.18, 157.11, 0.45, 0.42), (1.24, -5.90, 155.67, 0.45, 0.46), (1.34, -6.10, 154.10, 0.45, 0.46),
           (1.46, -6.39, 152.93, 0.5, 0.44), (1.36, -6.75, 151.94, 0.5, 0.42), (1.04, -7.17, 150.69, 0.5, 0.36), (0.51, -7.61, 149.61, 0.45, 0)]),
    (0, [(0.36, -7.10, 158.31, 0.7, -0.1), (0.26, -6.95, 156.73, 0.8, -0.28), (0.00, -6.27, 153.81, 0.9, -0.34), (0.00, -6.34, 151.82, 0.9, -0.34),
           (0.00, -7.38, 150.00, 0.8, 0)]),
    (0, [(2.35, -5.09, 157.95, 0.8, -0.14), (2.38, -5.44, 156.26, 0.9, -0.32), (2.26, -5.81, 154.60, 0.9, -0.32), (1.84, -6.37, 153.13, 0.7, 0)]),
    (0.1, [(4.32, -3.78, 158.42, 0.9, 0.1), (3.81, -4.90, 156.54, 0.9, 0.24), (3.16, -5.68, 154.81, 0.8, 0.3), (2.37, -6.33, 153.38, 0.7, 0.28),
           (1.60, -6.71, 152.20, 0.6, 0)]),
    (0, [(2.62, -6.40, 152.94, 0.5, 0.12), (2.94, -6.57, 151.81, 0.5, 0.24), (3.13, -7.34, 150.78, 0.5, 0)]),
    (0, [(1.97, -6.61, 152.59, 0.8, -0.15), (2.06, -6.84, 151.54, 0.8, -0.34), (1.97, -7.20, 150.69, 0.7, 0)]),
    (0, [(4.12, -5.49, 153.73, 1, -0.15), (3.97, -6.35, 151.86, 1.2, -0.4), (3.70, -7.27, 150.88, 1, 0)]),
    (0.2, [(5.42, -1.35, 165.64, 0.6, -0.12), (4.51, -1.70, 163.02, 0.7, -0.3), (4.88, -2.45, 160.20, 0.7, -0.28), (5.13, -3.20, 157.64, 0.6, 0)]),
    (0.2, [(5.58, 0.12, 167.00, 0.6, -0.1), (5.28, -0.12, 163.93, 0.7, -0.22), (4.85, -0.72, 161.07, 0.7, -0.22), (5.51, -1.75, 158.27, 0.6, 0)]),
]


# ---------------------------------------------------------------------------------------------------------------------
# Gereedschap

def _zacht(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _vloei(a, b, k):
    """Vereniging van twee velden met een afgeronde overgang van ongeveer k centimeter."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * h * k / 6


def _kromme(punten, n=8):
    """Catmull-Rom door de punten; elk punt mag extra waarden (straal, sterkte) meedragen."""
    p = np.asarray(punten, dtype=np.float32)
    if len(p) < 3:
        return p
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    uit = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            uit.append(0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t * t
                              + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    uit.append(p[-1])
    return np.asarray(uit, dtype=np.float32)


class Veld:
    """Een afstandsveld op een regelmatig raster (negatief is binnen), met penselen die alleen hun omgeving rekenen."""

    def __init__(self, stap, grenzen=GRENZEN):
        self.stap = stap
        self.as_ = [np.arange(a, b + stap, stap, dtype=np.float32) for a, b in grenzen]
        self.d = np.full([len(a) for a in self.as_], 9.0, dtype=np.float32)

    def blok(self, laag=None, hoog=None):
        """Uitsnede van het raster rond een doos: (index, x, y, z), of None als er niets in valt."""
        if laag is None:
            laag, hoog = [-1e9] * 3, [1e9] * 3
        idx, co = [], []
        for i, a in enumerate(self.as_):
            s, e = np.searchsorted(a, laag[i]), np.searchsorted(a, hoog[i])
            if e <= s:
                return None
            idx.append(slice(s, e))
            co.append(a[s:e].reshape([-1 if j == i else 1 for j in range(3)]))
        return tuple(idx), co[0], co[1], co[2]

    def genormeerd(self, d):
        """Deelt door de helling, zodat de waarden dicht bij het oppervlak echte afstanden zijn."""
        g = np.gradient(d, self.stap)
        return d / np.clip(np.sqrt(sum(a * a for a in g)), 0.5, 6.0)

    # -- vormen toevoegen of weghalen ---------------------------------------------------------------------------------

    def _meng(self, i, w, k, af):
        if af:
            self.d[i] = -_vloei(-self.d[i], w, k)
        else:
            self.d[i] = _vloei(self.d[i], w, k)

    def bol(self, c, r, k=0.3, draai=None, af=False):
        """Ellipsoïde met stralen r; `draai` is een 3x3-matrix met de assen als rijen."""
        c, r = np.asarray(c, np.float32), np.broadcast_to(np.asarray(r, np.float32), 3)
        m = float(r.max()) + k + 0.3
        blok = self.blok(c - m, c + m)
        if blok is None:
            return
        i, x, y, z = blok
        self._meng(i, _ellipsoide(x - c[0], y - c[1], z - c[2], r, draai), k, af)

    def buis(self, punten, k=0.3, af=False, n=6):
        """Buis langs een kromme door punten (x, y, z, straal)."""
        p = _kromme(punten, n)
        m = float(p[:, 3].max()) + k + 0.3
        blok = self.blok(p[:, :3].min(0) - m, p[:, :3].max(0) + m)
        if blok is None:
            return
        i, x, y, z = blok
        beste = np.full(self.d[i].shape, 9.0, np.float32)
        for a, b in zip(p[:-1], p[1:]):
            r2, t = _segment(x, y, z, a, b)
            np.minimum(beste, np.sqrt(r2) - (a[3] + (b[3] - a[3]) * t), out=beste)
        self._meng(i, beste, k, af)

    # -- penselen: verschuiven het oppervlak langs zijn normaal --------------------------------------------------------

    def bult(self, c, r, hoogte, draai=None):
        """Zachte bult (of kuil bij een negatieve hoogte) met bereik r, een getal of drie."""
        c, r = np.asarray(c, np.float32), np.broadcast_to(np.asarray(r, np.float32), 3)
        blok = self.blok(c - r.max(), c + r.max())
        if blok is None:
            return
        i, x, y, z = blok
        v = [x - c[0], y - c[1], z - c[2]]
        if draai is not None:
            v = [a[0] * v[0] + a[1] * v[1] + a[2] * v[2] for a in np.asarray(draai, np.float32)]
        q = np.minimum(sum((a / b) ** 2 for a, b in zip(v, r)), 1)
        self.d[i] -= hoogte * (1 - q) ** 2

    def _waarde(self, p):
        """Het veld op losse punten, trilineair."""
        q = [np.clip((p[:, i] - self.as_[i][0]) / self.stap, 0, len(self.as_[i]) - 1.001) for i in range(3)]
        i = [a.astype(int) for a in q]
        f = [a - b for a, b in zip(q, i)]
        uit = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
                    uit = uit + w * self.d[i[0] + a, i[1] + b, i[2] + c]
        return uit

    def _op_huid(self, p):
        """Legt punten op het oppervlak (hoogstens 1,2 cm ver), zodat een streek overal even diep werkt."""
        q, h = p.astype(float).copy(), self.stap
        for _ in range(4):
            d = self._waarde(q)
            g = np.stack([self._waarde(np.abs(q + e * h) if i == 0 else q + e * h) - self._waarde(np.abs(q - e * h) if i == 0 else q - e * h)
                          for i, e in enumerate(np.eye(3))], 1)
            g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-6
            q -= g * np.clip(d, -0.4, 0.4)[:, None] * 0.9
        v = q - p
        q = p + v * np.minimum(1, 1.2 / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-6))
        q[p[:, 0] < 0.02, 0] = 0
        return q

    def streek(self, punten, scherp=0.0, n=8, leg=True):
        """Rug (positief) of groef (negatief) langs een kromme door punten (x, y, z, bereik, hoogte).

        `scherp` 0 geeft een ronde doorsnede, 1 een vouw met een knik in het midden."""
        p = _kromme(punten, n)
        # De uiteinden lopen uit, behalve op de middellijn: daar gaat de streek in zijn spiegelbeeld over.
        s = np.linspace(0, 1, len(p))
        for eind, buur, afstand in ((p[0], p[1], s), (p[-1], p[-2], 1 - s)):
            if abs(eind[0]) > 0.02 or abs(eind[0] - buur[0]) < abs(eind[2] - buur[2]) + abs(eind[1] - buur[1]):
                p[:, 4] *= _zacht(afstand / 0.22)
        if leg:
            p[:, :3] = self._op_huid(p[:, :3])
        m = float(p[:, 3].max())
        blok = self.blok(p[:, :3].min(0) - m, p[:, :3].max(0) + m)
        if blok is None:
            return
        i, x, y, z = blok
        beste = np.full(self.d[i].shape, 1.0, np.float32)
        som, gewicht = np.zeros_like(beste), np.zeros_like(beste)
        for a, b in zip(p[:-1], p[1:]):
            r2, t = _segment(x, y, z, a, b)
            q = np.sqrt(r2) / np.maximum(a[3] + (b[3] - a[3]) * t, 0.02)
            np.minimum(beste, q, out=beste)
            w = (q * q + 0.12) ** -3  # gewogen over de stukken, zodat de hoogte nergens verspringt
            som += w * (a[4] + (b[4] - a[4]) * t)
            gewicht += w
        rond = (1 - beste ** 2) ** 2
        self.d[i] -= som / gewicht * (rond if not scherp else rond * (1 - scherp) + (1 - beste) ** 2 * scherp)


def _segment(x, y, z, a, b):
    d = b[:3] - a[:3]
    t = ((x - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / max(float(d @ d), 1e-9)
    t = np.clip(t, 0, 1)
    return (x - a[0] - d[0] * t) ** 2 + (y - a[1] - d[1] * t) ** 2 + (z - a[2] - d[2] * t) ** 2, t


def _ellipsoide(dx, dy, dz, r, draai=None):
    if draai is not None:
        m = np.asarray(draai, np.float32)
        dx, dy, dz = (a[0] * dx + a[1] * dy + a[2] * dz for a in m)
    k0 = np.sqrt((dx / r[0]) ** 2 + (dy / r[1]) ** 2 + (dz / r[2]) ** 2)
    k1 = np.sqrt((dx / r[0] ** 2) ** 2 + (dy / r[1] ** 2) ** 2 + (dz / r[2] ** 2) ** 2)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def _draai(as_, graden):
    a, (x, y, z) = math.radians(graden), np.asarray(as_, float) / np.linalg.norm(as_)
    c, s, t = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y], [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
                     [t * x * z - s * y, t * y * z + s * x, t * z * z + c]]).T


# ---------------------------------------------------------------------------------------------------------------------
# De grote vormen

def _schedel(v):
    """Een glad oppervlak door de punten van SCHEDEL: de straal vanuit MIDDEN als functie van de richting."""
    p = np.array(SCHEDEL, float)
    p = np.vstack([p, p[p[:, 0] > 0] * (-1, 1, 1)]) - MIDDEN
    r = np.linalg.norm(p, axis=1)
    u = p / r[:, None]

    def kern(a, b):
        return np.sqrt(np.maximum(((a[:, None] - b[None]) ** 2).sum(-1), 0)) ** 3
    n = len(u)
    m = np.zeros((n + 4, n + 4))
    m[:n, :n] = kern(u, u) + np.eye(n) * 2e-4
    m[:n, n:n + 3], m[:n, n + 3] = u, 1
    m[n:, :n] = m[:n, n:].T
    w = np.linalg.solve(m, np.r_[r, np.zeros(4)])
    # Tabel over azimut (0 naar achter tot pi naar voren) en elevatie.
    az, el = np.linspace(0, math.pi, 361), np.linspace(-math.pi / 2, math.pi / 2, 361)
    a, e = np.meshgrid(az, el, indexing="ij")
    q = np.stack([np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), np.sin(e)], -1).reshape(-1, 3)
    t = np.concatenate([kern(s, u) @ w[:n] + s @ w[n:n + 3] + w[n + 3] for s in np.array_split(q, 40)]).reshape(361, 361)
    t = t.astype(np.float32)
    _, x, y, z = v.blok()
    dx, dy, dz = x - MIDDEN[0], y - MIDDEN[1], z - MIDDEN[2]
    vlak = np.sqrt(dx * dx + dy * dy)
    fa = np.arctan2(dx, dy) / math.pi * 360
    fe = (np.arctan2(dz, vlak) / math.pi + 0.5) * 360
    ia, ie = np.clip(fa.astype(np.int32), 0, 359), np.clip(fe.astype(np.int32), 0, 359)
    ta, te = fa - ia, fe - ie
    straal = ((t[ia, ie] * (1 - te) + t[ia, ie + 1] * te) * (1 - ta) + (t[ia + 1, ie] * (1 - te) + t[ia + 1, ie + 1] * te) * ta)
    return v.genormeerd(np.sqrt(vlak * vlak + dz * dz) - straal)


def _doorsneden(v, tabel, macht):
    """Veld van een stapel horizontale superellipsen (halve breedte, voorkant, achterkant per hoogte)."""
    _, x, y, z = v.blok()
    k = list(zip(*tabel))
    zz = z.ravel()
    fijn = np.arange(zz[0] - 3, zz[-1] + 3, 0.1)
    w = np.exp(-0.5 * (np.arange(-20, 21) * 0.1 / 0.7) ** 2)
    glad = [np.convolve(np.pad(np.interp(fijn, k[0], c), 20, mode="edge"), w / w.sum(), "valid") for c in k[1:]]
    hw, yf, yb = (np.interp(zz, fijn, c).astype(np.float32).reshape(1, 1, -1) for c in glad)
    c, b = (yf + yb) / 2, (yb - yf) / 2
    px, py = np.abs(x) / hw, np.abs(y - c) / b
    q = np.maximum((px ** macht + py ** macht) ** (1 / macht), 1e-3)
    g = q ** (1 - macht) * np.sqrt((px ** (macht - 1) / hw) ** 2 + (py ** (macht - 1) / b) ** 2)
    d = (q - 1) / np.maximum(g, 1e-2)
    return v.genormeerd(np.maximum(d, z - k[0][-1]))


def _romptabel():
    """De romp van het ruwe model, zodat hals en borst er zonder sprong op aansluiten."""
    import blockout
    uit = []
    for z, hw, yf, yb in blockout.ROMP:
        krimp = 0.6 * (1 - float(_zacht(np.float64((z - 150.0) / 4.0))))
        uit.append((z, hw - krimp, yf + krimp, yb - krimp))
    return uit + [(159, 4.3, -4.4, 4.0), (162, 3.0, -3.0, 1.9), (174, 1.5, -2.5, -0.5)]


# ---------------------------------------------------------------------------------------------------------------------
# De onderdelen

# hoogte: (halve breedte op de wang, y van de neusrug, y van de voet)
NEUSRUG = [(165.9, 1.05, -14.9, -12.0), (166.6, 1.40, -15.45, -12.0), (167.3, 1.45, -15.45, -12.0), (168.2, 1.22, -15.12, -12.0),
           (169.0, 1.05, -14.86, -12.0), (169.7, 0.92, -14.48, -12.0), (170.4, 0.85, -13.95, -12.1), (171.0, 0.90, -13.95, -12.3),
           (171.9, 0.95, -14.15, -12.6), (172.8, 0.8, -13.4, -12.6)]


def _neus(v):
    # rug: een smalle, benige wig met een lichte bult, tot in de neuswortel
    i, x, y, z = v.blok((-1, -17.4, 165.3), (3.2, -10.5, 173.2))
    k = np.array(NEUSRUG).T
    hw, yf, yb = (np.interp(z, k[0], a).astype(np.float32) for a in k[1:])
    px, py = np.abs(x) / hw, np.maximum(yb - y, 0) / (yb - yf)
    q = np.maximum((px ** 2.1 + py ** 2.1) ** (1 / 2.1), 1e-3)
    d = (q - 1) * np.sqrt(x * x + (yb - y) ** 2 + 0.05) / q * 0.9
    d = np.maximum(d, np.maximum(166.05 - z, z - 172.6))
    v._meng(i, d, 0.7, False)
    # punt, tussenschot en neusvleugels
    v.bol((0, -14.75, 166.62), (1.12, 1.12, 1.0), 0.9)
    v.bol((0, -14.75, 166.10), (0.66, 0.80, 0.60), 0.6)
    v.bol((0.45, -15.05, 166.50), (0.60, 0.60, 0.56), 0.6)
    v.bol((0, -13.7, 166.15), (0.70, 1.3, 0.52), 0.5)
    v.bol((0, -12.9, 166.0), (0.45, 0.8, 0.42), 0.6)
    v.bol((1.02, -13.7, 166.65), (0.66, 1.0, 0.52), 0.6, _draai((0, 0, 1), -18))
    v.bol((1.32, -13.35, 166.55), (0.50, 1.15, 0.92), 0.7, _draai((0, 0, 1), -14))
    # neusgaten, van voren net te zien
    v.bol((1.04, -13.95, 165.80), (0.38, 0.74, 0.46), 0.14, _draai((0, 0, 1), -16), af=True)
    v.bol((0.85, -13.5, 166.25), (0.26, 0.42, 0.45), 0.12, af=True)
    # groef tussen punt en vleugel, en boven en achter de vleugel
    v.streek([(0.98, -14.95, 165.9, 0.40, -0.10), (1.05, -14.85, 166.5, 0.45, -0.10), (1.30, -14.4, 167.15, 0.5, -0.12)])
    v.streek([(1.25, -14.6, 167.2, 0.40, -0.08), (1.65, -13.9, 167.75, 0.40, -0.20), (2.0, -13.1, 167.65, 0.40, -0.26), (2.2, -12.4, 166.9, 0.40, -0.28),
              (2.1, -12.2, 166.0, 0.40, -0.24), (1.8, -12.4, 165.4, 0.4, -0.10)], 0.5)


def _lidrand(x):
    """Hoogte van de bovenste en onderste ooglidrand bij een x, punt voor punt afgelezen uit de close-up."""
    boven = np.interp(x, OOG[0] + LID[0], OOG[2] + LID[1])
    onder = np.interp(x, OOG[0] + LID[0], OOG[2] + LID[2])
    return boven.astype(np.float32), onder.astype(np.float32)


def _oogbol_afstand(x, y, z):
    """Afstand tot de oogbol met de bolling van het hoornvlies, met het midden in de oorsprong."""
    bol = np.sqrt(x * x + y * y + z * z) - OOG_R
    return np.minimum(bol, np.sqrt(x * x + (y - HOORNVLIES[0]) ** 2 + z * z) - HOORNVLIES[1])


def _oog(v):
    c = OOG
    # het weefsel in de oogkas en de leden als een schil om de bol
    v.bol(c + (0, 0.05, 0), OOG_R + 0.24, 0.45)
    # traanheuvel en buitenhoek vullen
    v.bol(c + (-1.30, -0.30, -0.35), (0.50, 0.45, 0.45), 0.4)
    v.bol(c + (1.40, 0.15, -0.2), (0.45, 0.55, 0.5), 0.4)
    # de zak onder het oog: één losse kwab, onderaan het dikst
    v.bol(c + (0.05, -0.32, -1.22), (1.60, 0.82, 1.05), 0.6, _draai((0, 0, 1), 22))
    v.bol(c + (0.20, -0.48, -1.74), (1.30, 0.70, 0.66), 0.6, _draai((0, 0, 1), 22))
    v.bol(c + (0.80, 0.0, -1.25), (0.90, 0.80, 0.85), 0.6)
    # buiten de ooghoek loopt de huid van de wenkbrauw zonder kuil over in het jukbeen
    v.bol((4.95, -9.85, 169.25), (0.80, 0.95, 0.75), 0.9)
    # de huid van de wenkbrauw hangt over het bovenlid, aan de buitenkant tot over de ooghoek
    v.buis([(0.80, -13.35, 171.00, 0.55), (1.7, -13.35, 171.15, 0.62), (2.7, -12.65, 171.40, 0.66), (3.7, -12.10, 171.12, 0.70),
            (4.6, -11.20, 170.72, 0.72), (5.25, -10.20, 170.12, 0.62), (5.75, -9.10, 169.45, 0.36)], 0.5, n=16)


def _oog_open(v):
    """Snijdt de oogspleet open en haalt de ruimte voor de oogbol uit de kop."""
    c = OOG
    i, x, y, z = v.blok(c - (1.9, 2.6, 1.6), c + (1.9, 1.5, 1.6))
    boven, onder = _lidrand(x)
    bol = _oogbol_afstand(x - c[0], y - c[1], z - c[2])
    # Voor de bol wijkt de spleet: onder als het platte, schuin aflopende randje van het lid, boven als ruimte voor de plooi.
    voor = np.where(y < c[1], np.clip(bol, 0, 0.9), 0) * np.interp(x - c[0], (-1.42, -0.75), (0, 1)).astype(np.float32)
    onder = onder - 0.45 * np.minimum(voor, 0.3)
    boven = boven + 0.5 * voor
    spleet = np.maximum(np.maximum(z - boven, onder - z), np.abs(x - c[0] - (LID[0, 0] + LID[0, -1]) / 2) - (LID[0, -1] - LID[0, 0]) / 2)
    # in de hoeken naast de bol is de spleet ondiep: daar ligt de traanheuvel
    bodem = np.interp(x - c[0], (-1.5, -1.0, -0.8, 0.8, 1.0, 1.3), (-0.80, -0.60, 0.1, 0.1, -0.30, -0.42)).astype(np.float32)
    spleet = np.maximum(spleet, y - c[1] - bodem)
    v.d[i] = -_vloei(-v.d[i], spleet, 0.07)
    # dikke lidranden: onder een richel met een vouw erachter, boven een rol aan de neuskant
    def langs(rij, punten):
        return [(c[0] + a, c[1] - 0.25 - math.sqrt(max(1.45 - a * a, 0.05)), c[2] + float(np.interp(a, LID[0], LID[rij])) + h, r, d) for a, h, r, d in punten]
    v.streek(langs(2, [(a, -0.13, 0.17, 0.06) for a in (-1.35, -0.8, -0.2, 0.4, 0.9, 1.3)]))
    v.streek(langs(2, [(a, -0.36, 0.20, -0.07) for a in (-1.35, -0.8, -0.2, 0.4, 0.9, 1.3)]), 0.6)
    v.buis([(c[0] + a, c[1] - math.sqrt(max(1.40 ** 2 - a * a - h * h, 0.62)), c[2] + h, r)
            for a, h, r in ((-1.75, -0.42, 0.08), (-1.42, -0.20, 0.13), (-1.06, 0.01, 0.16), (-0.75, 0.25, 0.17), (-0.40, 0.44, 0.17), (0, 0.50, 0.17))], 0.07)
    v.bol(c + (-1.20, -0.66, -0.36), (0.19, 0.17, 0.12), 0.05)
    # de plooi hangt los voor het lid: een dikke, ronde rand die in de wenkbrauw overgaat
    v.buis([(c[0] + a, c[1] + d - 0.12, c[2] + h + r + 0.40, r + 0.12) for a, h, d, r in PLOOI], 0.45, n=10)
    v.buis([(c[0] + a, c[1] + d, c[2] + h + r, r) for a, h, d, r in PLOOI], 0.10, n=10)
    # het onderlid hangt een fractie van de bol af
    ruimte = 0.012 + 0.03 * np.clip((c[2] - 0.2 - z) / 0.2, 0, 1)
    v.d[i] = np.maximum(v.d[i], ruimte - bol)


def _kaak(v):
    """De onderkaak als bot onder de huid: een rechte rand van de kaakhoek tot een vierkante kin met een punt."""
    v.buis([(5.15, -2.9, 166.0, 0.62), (5.15, -3.7, 164.1, 0.66), (4.80, -5.2, 162.7, 0.64), (3.75, -7.4, 161.5, 0.60), (2.8, -9.5, 160.6, 0.58),
            (2.1, -11.2, 160.1, 0.62), (1.0, -11.9, 159.65, 0.60), (0, -12.05, 159.58, 0.60)], 0.55)
    # kinknobbel: breed van voren, met een punt in het midden
    v.bol((0, -11.95, 160.4), (1.40, 0.98, 0.92), 0.9)
    v.bol((1.35, -11.6, 160.45), (0.95, 0.85, 0.85), 0.9)
    v.bult((0, -12.9, 160.3), (1.25, 1.3, 1.15), 0.06)


def _mond(v):
    y0 = -13.3
    # een lange, vlakke bovenlip en dunne lippen, strak dicht
    v.buis([(0, y0 + 0.24, 163.42, 0.20), (0.45, y0 + 0.26, 163.46, 0.20), (1.2, y0 + 0.52, 163.36, 0.17), (2.2, y0 + 1.25, 163.05, 0.10)], 0.5)
    v.buis([(0, y0 + 0.36, 162.72, 0.28), (0.8, y0 + 0.44, 162.72, 0.27), (1.5, y0 + 0.80, 162.70, 0.24), (2.3, y0 + 1.45, 162.60, 0.12)], 0.45)
    # lippenlijn: een echte vouw, met de hoeken omlaag
    v.streek([(0, y0 + 0.05, 163.10, 0.38, -0.26), (0.5, y0 + 0.07, 163.16, 0.38, -0.26), (1.3, y0 + 0.42, 163.06, 0.38, -0.28),
              (2.1, y0 + 1.05, 162.86, 0.42, -0.30), (2.6, y0 + 1.55, 162.60, 0.48, -0.30), (2.95, y0 + 1.95, 162.15, 0.48, -0.26), (3.2, y0 + 2.3, 161.6, 0.4, 0)], 0.85)
    # filtrum, de groef onder de onderlip en de kinknobbel
    v.streek([(0, -13.4, 165.3, 0.42, -0.13), (0, -13.4, 163.9, 0.42, -0.10)])
    v.streek([(0, -12.75, 161.60, 0.75, -0.10), (0.7, -12.65, 161.52, 0.75, -0.10), (1.35, -12.2, 161.3, 0.7, -0.11), (2.3, -11.5, 161.5, 0.8, -0.16), (3.0, -10.9, 161.8, 0.7, 0)], 0.3)


def _gezicht(v):
    c = OOG

    def rond_oog(*punten):
        return [tuple(c + p[:3]) + tuple(p[3:]) for p in punten]
    # wenkbrauw: het kussen boven de overhangende rand, naar de neuswortel omlaag getrokken
    v.streek([(0.9, -13.6, 171.3, 0.9, 0.12), (1.9, -13.4, 171.4, 0.95, 0.34), (3.2, -12.9, 171.5, 1.0, 0.38), (4.5, -11.8, 171.3, 1.0, 0.28),
              (5.5, -10.3, 170.6, 0.9, 0.12), (6.0, -9.2, 169.9, 0.8, 0)])
    # de scherpe plooi waar de wenkbrauw over het lid valt
    v.streek([(1.3, -12.5, 170.75, 0.4, -0.16), (2.2, -12.5, 170.78, 0.36, -0.16), (3.2, -12.3, 170.72, 0.3, -0.10), (4.3, -11.2, 170.0, 0.30, -0.10),
              (4.9, -10.4, 169.5, 0.34, -0.12), (5.4, -9.8, 168.9, 0.36, 0)], 0.6)
    v.streek([(1.15, -12.6, 169.6, 0.7, -0.10), (1.35, -12.6, 170.4, 0.7, -0.24), (1.9, -12.6, 170.9, 0.4, 0)])
    # frons: twee scherpe vouwen die onderaan naar buiten draaien, met de wenkbrauwkussens ertegenaan
    v.bult((1.35, -13.7, 171.7), (1.05, 1.2, 1.35), 0.46)
    v.streek([(0, -13.7, 173.3, 0.5, 0.05), (0, -13.9, 172.4, 0.5, 0.20), (0, -13.7, 171.2, 0.5, 0.20), (0, -13.4, 170.8, 0.5, 0)])
    frons = [(0.42, -13.6, 173.6), (0.45, -13.7, 172.9), (0.47, -13.8, 171.8), (0.58, -13.7, 171.1), (0.95, -13.4, 170.8), (1.4, -13.0, 170.7)]
    for r, h, scherp in ((0.42, 0.26, 0.3), (0.24, 0.16, 0.9)):
        v.streek([p + (r, -h * g) for p, g in zip(frons, (0.2, 0.9, 1, 1, 0.7, 0))], scherp)
    v.streek([(0, -13.6, 170.62, 0.42, -0.18), (0.8, -13.3, 170.55, 0.4, -0.12)], 0.6)
    # slaap: ingevallen achter de rand van voorhoofd, oogkas en jukboog
    v.streek([(5.6, -10.1, 171.4, 0.8, 0.12), (5.65, -9.5, 173.4, 1.3, 0.15), (5.4, -8.8, 175.6, 1.4, 0.09), (5.0, -8.6, 177.2, 1.2, 0)])
    v.streek([(6.1, -8.0, 171.3, 1.4, -0.06), (6.3, -7.3, 172.6, 2.1, -0.20), (6.4, -6.2, 174.4, 2.4, -0.12), (6.4, -5.2, 176.4, 2.0, 0)])
    for scherp, punten in GROEVEN:
        v.streek(punten, scherp)
    # kauwspier
    v.bult((5.7, -4.6, 164.4), (1.2, 1.6, 2.4), 0.12)


def _oor(v):
    """Oorschelp in eigen vlak: u naar achter, w omhoog, n van het hoofd af."""
    o = np.array([7.0, -2.35, 169.15])
    u = np.array([0.60, 0.80, 0.10])
    w = np.array([0.10, -0.16, 1.0])
    u /= np.linalg.norm(u)
    w -= u * (w @ u)
    w /= np.linalg.norm(w)
    n = np.cross(u, w)

    def p(a, b, h, *rest):
        return tuple(o + u * a * 1.32 + w * b + n * h) + rest
    # schijf: van de aanhechting tot de rand
    vlak = np.array([u, w, n])
    v.bol(p(0.35, 0.60, 0.0), (2.02, 2.85, 0.34), 0.25, vlak)
    v.bol(p(-0.05, -2.2, 0.02), (1.05, 1.10, 0.32), 0.4, vlak)  # oorlel
    # aanhechting aan de schedel
    v.buis([p(-0.65, 2.55, -0.55, 0.45), p(-0.9, 1.6, -0.50, 0.50), p(-0.75, 0, -0.75, 0.55), p(-0.75, -1.5, -0.55, 0.42)], 0.5)
    v.bol(p(-0.1, 0.0, -0.55), (1.05, 1.7, 0.62), 0.4, vlak)  # achterwand van de schelp
    v.bol(p(-0.35, 1.15, -0.50), (1.0, 1.25, 0.60), 0.4, vlak)
    # schelpholte
    v.bol(p(-0.15, -0.35, 0.42), (0.78, 1.0, 0.62), 0.18, vlak, af=True)
    v.bol(p(-0.10, 0.72, 0.42), (0.66, 0.42, 0.42), 0.18, vlak, af=True)
    # buitenrand
    v.buis([p(-0.55, 0.05, 0.12, 0.13), p(-0.85, 0.75, 0.16, 0.19), p(-0.80, 1.9, 0.16, 0.22), p(-0.20, 2.95, 0.16, 0.25),
            p(0.75, 3.12, 0.18, 0.25), p(1.55, 2.4, 0.20, 0.25), p(1.85, 1.2, 0.20, 0.22), p(1.65, -0.1, 0.18, 0.19),
            p(1.15, -1.15, 0.14, 0.18), p(0.70, -1.95, 0.10, 0.20), p(0.35, -2.6, 0.02, 0.22)], 0.2)
    # binnenplooi met zijn twee benen
    v.buis([p(0.10, -1.55, 0.14, 0.16), p(0.72, -0.85, 0.20, 0.20), p(1.05, 0.2, 0.24, 0.22), p(0.92, 1.2, 0.22, 0.21),
            p(0.45, 2.05, 0.14, 0.17), p(0.05, 2.5, 0.08, 0.12)], 0.16)
    v.buis([p(0.92, 1.2, 0.20, 0.18), p(0.35, 1.35, 0.12, 0.15), p(-0.35, 1.45, 0.05, 0.12)], 0.14)
    # goot tussen rand en binnenplooi
    v.streek([p(0.35, 2.75, 0.32, 0.34, -0.05), p(1.2, 2.0, 0.32, 0.34, -0.09), p(1.45, 0.9, 0.32, 0.32, -0.09), p(1.25, -0.4, 0.3, 0.3, -0.08)], leg=False)
    # voorste en achterste klepje
    v.bol(p(-0.86, -0.45, 0.12), (0.36, 0.55, 0.30), 0.4, vlak)
    v.bol(p(0.22, -1.32, 0.20), (0.36, 0.26, 0.24), 0.2, vlak)
    v.bol(p(-0.42, -1.12, 0.38), (0.18, 0.34, 0.34), 0.15, vlak, af=True)
    # groef achter de kaak, voor de oorlel
    v.streek([p(-1.15, -1.3, 0.0, 0.45, -0.10), p(-1.0, -2.4, 0.1, 0.45, -0.12)], 0.4, leg=False)


def _hals(v):
    # schuine halsspier: van achter het oor naar het borstbeen, een streng die onderaan een pees wordt
    v.buis([(4.2, -0.4, 169.8, 0.5), (4.75, 0.1, 167.2, 0.7), (4.05, -1.0, 161.5, 0.85), (3.6, -2.6, 157.0, 0.88), (2.7, -4.3, 153.6, 0.75),
            (1.55, -5.7, 151.0, 0.50), (1.15, -6.4, 149.6, 0.42)], 0.9)
    v.streek([(4.3, -2.6, 158.5, 0.9, 0.04), (3.5, -4.0, 156.0, 0.9, 0.08), (2.4, -5.3, 153.2, 0.85, 0.18), (1.45, -6.4, 151.0, 0.7, 0.18), (1.1, -7, 149, 0.5, 0)])
    # tweede kop naar het sleutelbeen
    v.buis([(4.4, -1.6, 157.5, 0.6), (4.3, -3.0, 153.6, 0.5), (4.2, -4.6, 151.0, 0.38)], 0.9)
    # monnikskapspier
    v.buis([(2.0, -0.6, 167.0, 1.0), (2.4, -0.4, 161.5, 1.2), (3.4, 2.6, 156.6, 1.5), (5.8, 4.2, 153.6, 1.6), (10.5, 2.8, 151.0, 1.5)], 2.0)
    # strottenhoofd en adamsappel
    v.buis([(0, -7.2, 160.5, 0.8), (0, -5.9, 157.6, 0.95), (0, -5.45, 154.4, 0.85), (0, -5.5, 151.0, 0.75)], 1.2)
    v.bol((0, -6.2, 156.6), (0.75, 0.60, 1.20), 1.4)
    # slappe huid onder de kin
    v.streek([(0, -11.2, 159.4, 1.2, 0.02), (0, -9.4, 159.2, 1.3, 0.10), (0, -7.9, 158.8, 1.2, 0.08)])
    # sleutelbeenderen: van het kuiltje met een S-bocht naar buiten
    v.buis([(1.35, -6.95, 149.75, 0.66), (2.4, -7.1, 150.15, 0.56), (4.6, -6.85, 150.6, 0.47), (7.0, -5.4, 151.1, 0.44),
            (9.4, -3.5, 151.7, 0.50), (11, -2.4, 151.9, 0.5)], 0.55)
    v.bult((1.9, -7.6, 149.7), (1.3, 1.3, 1.0), 0.28)
    # halskuiltje, de holte boven het sleutelbeen, en de groef op het borstbeen
    v.bult((0, -6.4, 152.0), (1.35, 1.8, 3.0), -0.42)
    v.bult((5.2, -4.4, 152.9), (3.9, 3.6, 2.4), -0.40)
    v.streek([(0, -8.6, 148.4, 0.8, -0.10), (0, -9.6, 146.4, 0.9, -0.14), (0, -10.6, 144.0, 0.8, -0.10)])
    v.streek([(1.6, -9.0, 147.6, 1.4, 0.10), (4.0, -9.4, 146.6, 1.6, 0.12), (6.5, -8.5, 146.4, 1.5, 0.05)])


def _rand(v):
    """Snijdt de hals en de borst af tot een kraag onder het hemd."""
    _, x, y, z = v.blok()
    d = np.maximum(144.0 - z + np.maximum(y + 2.0, 0) * 0.85, np.sqrt(x * x + 0.05) - 9.4)
    v.d = -_vloei(-v.d, -d, 0.25)


def rooster(stap=VOXEL):
    """Rekent het hele veld voor de helft met x >= 0. Geeft een Veld terug."""
    v = Veld(stap)
    v.d = _vloei(_doorsneden(v, HALS, 2.1), _doorsneden(v, _romptabel(), 2.3), 3.0)
    kop = _schedel(v)
    v.d = _vloei(v.d, kop, 0.9)
    _hals(v)
    _neus(v)
    _oog(v)
    _kaak(v)
    _mond(v)
    _gezicht(v)
    _oor(v)
    _oog_open(v)
    _rand(v)
    return v


# ---------------------------------------------------------------------------------------------------------------------
# Naar Blender

def _scheef(p):
    """De kleine asymmetrie uit de close-up, in cm: neuspunt 2 mm naar zijn rechterkant, rechterooglid iets zwaarder."""
    def gewicht(c, r):
        q = np.minimum((((p - np.array(c)) / np.array(r)) ** 2).sum(1), 1)
        return (1 - q) ** 2
    p = p.copy()
    p[:, 0] -= 0.20 * gewicht((0, -14.6, 166.6), (3.2, 3.6, 4.2))
    p[:, 0] -= 0.22 * gewicht((0, -13.8, 172.0), (1.8, 2.2, 2.6))
    p[:, 2] += 0.13 * np.sin(1.3 * p[:, 0] + 0.8) * gewicht((0, -12.5, 175.0), (5.6, 6.0, 2.6))
    p[:, 2] -= 0.09 * gewicht((-3.4, -12.6, 171.6), (2.6, 2.4, 1.15))
    p[:, 2] -= 0.08 * gewicht((2.3, -12.2, 162.8), (1.6, 2.0, 1.3))
    return p


def _vrij_van_oog(p):
    """Duwt huid die door de asymmetrie in een oogbol zakte, terug tot net buiten de bol."""
    for s in (1, -1):
        c = OOG * (s, 1, 1)
        for m, straal in ((c, OOG_R + 0.012), (c + (0, HOORNVLIES[0], 0), HOORNVLIES[1] + 0.012)):
            r = np.linalg.norm(p - m, axis=1)
            diep = r < straal
            p[diep] = m + (p[diep] - m) * (straal / r[diep])[:, None]
    return p


def _raster_naar_mesh(v):
    """Eén gesloten huid uit het veld. Geeft (punten in cm, vierhoeken) van het grootste eiland."""
    import openvdb
    vol = np.concatenate([v.d[:0:-1], v.d], 0)
    # Een rand van lucht, zodat de huid ook aan de zijkant van het raster dicht is.
    vol = np.pad(np.clip(vol, -3 * v.stap, 3 * v.stap), 1, constant_values=3 * v.stap).astype(np.float32)
    grid = openvdb.FloatGrid(3 * v.stap)
    grid.copyFromArray(vol)
    punten, vlakken = grid.convertToQuads(isovalue=0.0)
    laag = np.array([-v.as_[0][-1], v.as_[1][0], v.as_[2][0]])
    punten = np.asarray(punten, np.float64) * v.stap + laag - v.stap
    return _grootste_eiland(punten, np.asarray(vlakken, np.int64))


def _grootste_eiland(p, f):
    label = np.arange(len(p))
    while True:  # het kleinste nummer verspreidt zich over elk samenhangend deel
        laagste = label[f].min(1)
        nieuw = label.copy()
        np.minimum.at(nieuw, f.ravel(), np.repeat(laagste, 4))
        nieuw = nieuw[nieuw]
        if (nieuw == label).all():
            break
        label = nieuw
    nummers, aantal = np.unique(label[f[:, 0]], return_counts=True)
    hou = label[f[:, 0]] == nummers[aantal.argmax()]
    f = f[hou]
    gebruikt, omgekeerd = np.unique(f, return_inverse=True)
    return p[gebruikt], omgekeerd.reshape(-1, 4), len(nummers)


def _naar_doel(p):
    """Van centimeter in de referentieruimte naar meter op Manny's gewrichten: alleen de hoogte schuift."""
    import blockout
    from mathutils import Vector
    pas = blockout.Pasvorm({k: Vector(v) for k, v in blockout.gewrichten_uit_armature().items()
                            if k in blockout.GEWRICHTEN_REFERENTIE})
    p = p / 100
    p[:, 2] += np.interp(p[:, 2], pas.hz, pas.hd)
    return p


def bouw(stap=VOXEL, asymmetrie=True, collectie=COLLECTIE):
    """Ruimt de collectie op en bouwt de huid en de ogen opnieuw. Geeft de cijfers van de mesh terug."""
    import bpy
    import blockout
    p, f, eilanden = _raster_naar_mesh(rooster(stap))
    if asymmetrie:
        p = _vrij_van_oog(_scheef(p))
    p = _naar_doel(p)
    # naar buiten gerichte normalen: het volume moet positief zijn
    a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
    if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0:
        f = f[:, ::-1]

    col = bpy.data.collections.get(collectie)
    if col is None:
        col = bpy.data.collections.new(collectie)
        bpy.context.scene.collection.children.link(col)
    for obj in list(col.objects):
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)

    mesh = bpy.data.meshes.new("LV01_hoofd_hoog")
    mesh.from_pydata(p, [], f)
    mesh.materials.append(blockout._materiaal("huid"))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    mesh.update()
    col.objects.link(bpy.data.objects.new("LV01_hoofd_hoog", mesh))
    for s, naam in ((1, "LV01_oog_l"), (-1, "LV01_oog_r")):
        _oogbol(naam, _naar_doel((OOG * (s, 1, 1))[None])[0], col)
    uit = keuring(collectie)
    uit["eilanden_voor_opruimen"] = eilanden
    return uit


def _oogbol(naam, plek, col):
    """Bol met de oorsprong in het midden, een bol hoornvlies voorop, en eigen materialen voor iris en pupil."""
    import bmesh
    import bpy
    import blockout
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=96, radius=1)
    mesh = bpy.data.meshes.new(naam)
    for w in bm.verts:  # de pool naar voren (-Y)
        opzij = math.hypot(w.co.x, w.co.y)
        vlies = max(HOORNVLIES[1] ** 2 - (HOORNVLIES[0] * opzij) ** 2, 0) ** 0.5 - HOORNVLIES[0] * w.co.z
        w.co = type(w.co)((w.co.x, -w.co.z, w.co.y)) * max(OOG_R, vlies) / 100
    for vlak in bm.faces:
        m = vlak.calc_center_median() * 100
        r = math.hypot(m.x, m.z) if m.y < 0 else 9
        vlak.smooth = True
        vlak.material_index = 2 if r < PUPIL else 1 if r < IRIS else 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(blockout._materiaal("oog"))
    for stof, kleur in (("iris", (0.10, 0.055, 0.025, 1)), ("pupil", (0.005, 0.005, 0.005, 1))):
        mat = bpy.data.materials.get("LV01_" + stof) or bpy.data.materials.new("LV01_" + stof)
        mat.diffuse_color, mat.roughness = kleur, 0.1
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(naam, mesh)
    obj.location = plek
    col.objects.link(obj)


def keuring(collectie=COLLECTIE):
    """Telt vlakken, open en gedeelde randen, eilanden, zelfdoorsnijdingen, en meet of de oogbol achter de leden ligt."""
    import bpy
    from mathutils.bvhtree import BVHTree
    obj = bpy.data.collections[collectie].objects["LV01_hoofd_hoog"]
    mesh = obj.data
    n = len(mesh.polygons)
    p = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    f = np.empty(n * 4, np.int64)
    mesh.loops.foreach_get("vertex_index", f)
    f = f.reshape(n, 4)
    r = np.sort(np.stack([f, np.roll(f, -1, 1)], -1).reshape(-1, 2), 1)
    _, aantal = np.unique(r[:, 0] * len(p) + r[:, 1], return_counts=True)
    randen = len(aantal)
    boom = BVHTree.FromPolygons(p.tolist(), f.tolist())
    snijdt = 0
    for a, b in boom.overlap(boom):
        if a < b and not set(f[a]) & set(f[b]):
            snijdt += 1
    uit = {"vlakken": n, "punten": len(p), "open_randen": int((aantal == 1).sum()), "randen_met_meer_dan_2_vlakken": int((aantal > 2).sum()),
           "euler": len(p) - randen + n, "eilanden": _grootste_eiland(p, f)[2], "zelfdoorsnijdingen": snijdt}
    for naam in ("LV01_oog_l", "LV01_oog_r"):
        c = np.array(bpy.data.objects[naam].location)
        d = _oogbol_afstand(*((p - c) * 100).T)
        uit[naam] = {"kleinste_afstand_huid_tot_oogbol_mm": round(float(d.min()) * 10, 3), "punten_in_de_oogbol": int((d < 0).sum())}
    return uit


# ---------------------------------------------------------------------------------------------------------------------
# Kijken en meten

# beeld: (bestand onder de map met referenties, cm per pixel, onderste rij, middellijn, richting, schuif opzij, schuif omhoog)
# De schuif legt het hoofd van dat beeld op het model: de zijbeelden zetten hetzelfde hoofd 3 cm uit elkaar.
KIJKBEELDEN = {
    "voor": ("Front.png", 183 / 1500, 1508, 505.5, 1, -0.7, 0.0),
    "rechts": ("Right.png", 183 / 1495, 1506, 513.5, -1, 1.2, 0.0),
    "links": ("Left.png", 183 / 1496, 1505, 453.0, 1, -1.6, 0.0),
    "zij": ("LV01-zij.png", 183 / 1461, 1482, 520.0, -1, 2.5, 2.3),
}
# De camera's van de kale beelden: het beeldpunt van het doel, pixels per cm op die diepte, de kanteling in graden, de afstand in cm,
# het doel in cm van de referentieruimte, en de richtingen naar rechts in beeld en van de camera af.
KAAL = {
    "voor": {"bestand": "LV01-kaal-voor.png", "punt": (530.0, 497.5), "px_per_cm": 36.9, "kanteling": -3.7, "afstand": 125.0,
             "doel": (0, -12.0, 170.35), "rechts": (1, 0, 0), "vooruit": (0, 1, 0)},
    "zij": {"bestand": "LV01-kaal-zij.png", "punt": (780.0, 478.0), "px_per_cm": 37.8, "kanteling": -3.5, "afstand": 125.0,
            "doel": (0, -12.24, 170.35), "rechts": (0, -1, 0), "vooruit": (1, 0, 0)},
}
# de omtrek van het hoofd in de kale beelden, in pixels en per zone; kaakrand en kin van voren liggen voor de hals en zijn met het oog gelegd
OMTREK = {
    "voor": {
        "kruin": [[(360, 190), (374, 179), (388, 168), (402, 158), (416, 149), (430, 142), (444, 137), (458, 132), (472, 128), (486, 125),
            (500, 122), (514, 121), (528, 121), (542, 122), (556, 125), (570, 128), (584, 132), (598, 137), (612, 142), (626, 150), (640, 158),
            (654, 167), (668, 179), (682, 192), (696, 207)]],
        "slaap": [[(316, 240), (311, 249), (306, 258), (301, 267), (297, 276), (293, 285), (290, 294), (287, 303), (285, 312), (282, 321),
            (280, 330), (279, 339), (278, 348), (277, 357), (277, 366), (276, 375), (277, 384), (277, 393), (278, 402), (279, 411), (279, 420)], [
            (720, 240), (724, 249), (729, 258), (733, 267), (737, 276), (741, 285), (744, 294), (747, 303), (750, 312), (752, 321), (755, 330),
            (757, 339), (758, 348), (759, 357), (761, 366), (762, 375), (763, 384), (764, 393), (764, 402), (763, 411), (763, 420)]],
        "oor": [[(232, 440), (228, 449), (226, 458), (224, 467), (223, 476), (223, 485), (225, 494), (228, 503), (231, 512), (234, 521),
            (237, 530), (240, 539), (242, 548), (244, 557), (246, 566), (249, 575), (252, 584), (255, 593), (258, 602), (262, 611), (266, 620),
            (269, 629), (272, 638), (276, 647)], [(813, 435), (818, 444), (820, 453), (821, 462), (822, 471), (823, 480), (824, 489), (824, 498),
            (822, 507), (820, 516), (818, 525), (817, 534), (816, 543), (814, 552), (812, 561), (811, 570), (809, 579), (806, 588), (802, 597),
            (797, 606), (794, 615), (791, 624), (788, 633), (782, 642)]],
        "kaakhoek": [[(330, 675), (331, 684), (333, 693), (334, 702), (336, 711), (338, 720), (341, 729), (344, 738), (348, 747), (354, 756)], [
            (742, 665), (741, 674), (741, 683), (739, 692), (738, 701), (737, 710), (735, 719), (732, 728), (729, 737), (724, 746), (722, 755)]],
        "kaakrand": [[(372, 790), (384, 812), (400, 835), (420, 860), (445, 880)], [(675, 858), (692, 832), (705, 805), (716, 772)]],
        "kin": [[(470, 894), (495, 904), (530, 911), (560, 912), (595, 908), (625, 897), (652, 879)]],
        "hals": [[(361, 790), (362, 799), (364, 808), (365, 817), (366, 826), (368, 835), (369, 844), (371, 853), (373, 862)], [(722, 775),
            (722, 784), (721, 793), (721, 802), (720, 811), (719, 820), (719, 829)]],
    },
    "zij": {
        "voorhoofd": [[(711, 170), (723, 179), (733, 188), (743, 197), (752, 206), (760, 215), (768, 224), (774, 233), (779, 242), (785, 251),
            (790, 260), (794, 269), (800, 278), (803, 287), (804, 296), (810, 305), (812, 314), (813, 323), (818, 332)]],
        "wenkbrauwboog": [[(826, 350), (834, 359), (840, 368), (846, 377), (850, 386), (853, 395), (855, 404), (856, 413), (856, 422), (855, 431),
            (852, 440), (848, 449), (847, 458)]],
        "neusrug": [[(849, 482), (857, 491), (867, 500), (874, 509), (879, 518), (883, 527), (888, 536), (892, 545), (897, 554), (902, 563),
            (907, 572)]],
        "neuspunt": [[(916, 588), (920, 597), (924, 606), (926, 615), (925, 624), (923, 633), (918, 642)]],
        "bovenlip": [[(843, 668), (841, 677), (841, 686), (842, 695), (841, 704), (839, 713), (838, 722), (836, 731)]],
        "lippen": [[(831, 740), (828, 749), (829, 758), (833, 767), (831, 776), (828, 785)]],
        "kin": [[(823, 795), (820, 804), (820, 813), (823, 822), (827, 831), (829, 840), (830, 849), (829, 858), (827, 867), (823, 876),
            (818, 885), (811, 894)]],
        "onderkin": [[(640, 900), (650, 896), (660, 894), (670, 894), (680, 894), (690, 894), (700, 894), (710, 894), (720, 895), (730, 897),
            (740, 900), (750, 904), (760, 908), (770, 910), (780, 909), (790, 906)]],
        "hals": [[(608, 930), (605, 939), (603, 948), (601, 957), (599, 966), (597, 975), (595, 984), (592, 993), (589, 1002)]],
        "kruin": [[(330, 130), (344, 123), (358, 118), (372, 113), (386, 109), (400, 106), (414, 103), (428, 101), (442, 99), (456, 98), (470, 97),
            (484, 96), (498, 97), (512, 99), (526, 101), (540, 103), (554, 105), (568, 108), (582, 111), (596, 115), (610, 119), (624, 123),
            (638, 128), (652, 134), (666, 141), (680, 149), (694, 157)]],
        "achterhoofd": [[(250, 190), (240, 202), (230, 214), (222, 226), (215, 238), (208, 250), (203, 262), (198, 274), (193, 286), (188, 298),
            (183, 310), (179, 322), (174, 334), (171, 346), (167, 358), (164, 370), (162, 382), (160, 394), (159, 406), (159, 418), (160, 430),
            (161, 442), (171, 454), (173, 466), (174, 478), (175, 490)]],
        "nek": [[(184, 515), (189, 527), (195, 539), (202, 551), (212, 563), (219, 575), (225, 587), (231, 599), (236, 611), (241, 623),
            (247, 635), (251, 647), (254, 659), (257, 671), (259, 683), (261, 695), (263, 707), (264, 719), (263, 731), (263, 743), (265, 755),
            (265, 767), (263, 779), (260, 791)]],
    },
}
# De camera van LV01-gezicht.png, geschat uit pupillen, oren, neusbasis en mond: pixels per cm op ooghoogte, het beeldpunt
# midden tussen de ogen, de kanteling van het hoofd in graden en de afstand in cm.
CLOSE = {"bestand": "LV01-gezicht.png", "px_per_cm": 35.6, "midden": (540.0, 501.0), "kanteling": 3.7, "afstand": 125.0}


def _zoek(map_ref, naam):
    import os
    for pad, _, namen in os.walk(map_ref):
        if naam in namen and (naam.startswith("LV01") or "-Front" in naam or "zonder" in pad):
            return os.path.join(pad, naam)
    raise FileNotFoundError(naam)


def _lees(pad, kanalen=3):
    import bpy
    beeld = bpy.data.images.load(pad)
    beeld.colorspace_settings.name = "Non-Color"
    b, h = beeld.size
    a = np.empty(b * h * beeld.channels, np.float32)
    beeld.pixels.foreach_get(a)
    a = a.reshape(h, b, -1)[::-1, :, :kanalen].copy()
    bpy.data.images.remove(beeld)
    return a


def _uitsnede(a, kol, rij):
    """Leest beeld a op de kolommen en rijen (reële getallen), bilineair."""
    k, r = np.clip(kol, 0, a.shape[1] - 1.01), np.clip(rij, 0, a.shape[0] - 1.01)
    k0, r0 = k.astype(int), r.astype(int)
    fk, fr = (k - k0)[None, :, None], (r - r0)[:, None, None]
    return ((a[r0][:, k0] * (1 - fk) + a[r0][:, k0 + 1] * fk) * (1 - fr) + (a[r0 + 1][:, k0] * (1 - fk) + a[r0 + 1][:, k0 + 1] * fk) * fr)


def _referentie(map_ref, naam, u0, u1, z0, z1, k):
    """Uitsnede van een referentiebeeld in cm van de referentieruimte (u is x van voren, y van opzij), k pixels per cm."""
    bestand, mp, onder, midden, richting, du, dz = KIJKBEELDEN[naam]
    u = u0 + (np.arange(round((u1 - u0) * k)) + 0.5) / k
    if naam in ("rechts", "zij"):
        u = u[::-1]
    z = z1 - (np.arange(round((z1 - z0) * k)) + 0.5) / k
    opzij = u - du + (0 if naam == "voor" else 6.0)
    return _uitsnede(_lees(_zoek(map_ref, bestand)), midden + richting * opzij / mp, onder - (z - dz) / mp)


class _Studio:
    """Een tijdelijke scène met kopieën van de objecten, eigen materialen en lampen. Laat de rest van het bestand met rust."""

    def __init__(self, namen, kleuren, lampen, omgeving=0.25, azimut=0):
        import bmesh
        import bpy
        from mathutils import Matrix, Vector
        self.weg = []
        self.scene = sc = bpy.data.scenes.new("_hoofd_studio")
        sc.render.engine = "CYCLES"
        sc.cycles.samples, sc.cycles.use_denoising = 40, True
        sc.view_settings.view_transform = "Standard"
        sc.render.image_settings.file_format = "PNG"
        wereld = bpy.data.worlds.new("_hoofd_studio")
        wereld.use_nodes = True
        wereld.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
        wereld.node_tree.nodes["Background"].inputs[1].default_value = omgeving
        sc.world = wereld
        self.weg += [(bpy.data.worlds, wereld)]
        mats = {}
        for stof, (kleur, ruw) in kleuren.items():
            m = mats[stof] = bpy.data.materials.new("_studio_" + stof)
            m.use_nodes = True
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            b.inputs["Base Color"].default_value = (*kleur, 1)
            b.inputs["Roughness"].default_value = ruw
            if stof in ("iris", "pupil"):  # anders wordt het zwart grijs van de witte omgeving
                b.inputs["Specular IOR Level"].default_value = 0.15
            self.weg.append((bpy.data.materials, m))
        knipsel = None
        for naam in namen:
            bron = bpy.data.objects[naam]
            data = bron.data
            if naam == "LV01_baard":  # de ruwe wenkbrauwen en bakkebaarden steken door de nieuwe huid
                data = data.copy()
                hoog = _naar_doel(np.array([[0, 0, 168.0]]))[0][2]
                bm = bmesh.new()
                bm.from_mesh(data)
                bmesh.ops.delete(bm, geom=[w for w in bm.verts if (bron.matrix_world @ w.co).z > hoog
                                                or any(bron.material_slots[q.material_index].name != "LV01_baard" for q in w.link_faces)], context="VERTS")
                bm.to_mesh(data)
                bm.free()
                knipsel = data
            o = bpy.data.objects.new("_studio_" + naam, data)
            o.matrix_world = bron.matrix_world.copy()
            for slot in o.material_slots:
                stof = slot.material.name.replace("LV01_", "") if slot.material else "huid"
                slot.link = "OBJECT"
                slot.material = mats.get(stof, mats["huid"])
            sc.collection.objects.link(o)
            self.weg.append((bpy.data.objects, o))
        if knipsel:
            self.weg.append((bpy.data.meshes, knipsel))
        a = math.radians(azimut)  # de lampen draaien mee met de camera
        for richting, sterkte, hoek in lampen:
            licht = bpy.data.lights.new("_studio", "SUN")
            licht.energy, licht.angle = sterkte, math.radians(hoek)
            o = bpy.data.objects.new("_studio_licht", licht)
            o.rotation_euler = (-(Matrix.Rotation(a, 3, "Z") @ Vector(richting))).to_track_quat("-Z", "Y").to_euler()
            sc.collection.objects.link(o)
            self.weg += [(bpy.data.objects, o), (bpy.data.lights, licht)]
        self.cam_data = bpy.data.cameras.new("_studio")
        self.cam = bpy.data.objects.new("_studio_cam", self.cam_data)
        sc.collection.objects.link(self.cam)
        sc.camera = self.cam
        self.weg += [(bpy.data.objects, self.cam), (bpy.data.cameras, self.cam_data)]

    def _schiet(self, b, h, kanalen=3):
        import os
        import bpy
        r = self.scene.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = b, h, 100
        pad = os.path.join(self.map, "_studio.png")
        r.filepath = pad
        bpy.ops.render.render(write_still=True, scene=self.scene.name)
        a = _lees(pad, kanalen)
        os.remove(pad)
        return a

    def ortho(self, azimut, midden, breed, hoog, k):
        """Orthografisch: azimut 0 van voren, 90 vanaf zijn linkerkant. Midden in cm van de referentieruimte."""
        a = math.radians(azimut)
        m = _naar_doel(np.array([midden], float))[0]
        self.cam_data.type, self.cam_data.sensor_fit = "ORTHO", "VERTICAL"
        self.cam_data.ortho_scale = hoog / 100
        self.cam.location = (m[0] + 3 * math.sin(a), m[1] - 3 * math.cos(a), m[2])
        self.cam.rotation_euler = (math.pi / 2, 0, a)
        return self._schiet(round(breed * k), round(hoog * k))

    def close(self, schaal=1.0, vak=None):
        """De camera van LV01-gezicht.png; `vak` (links, boven, rechts, onder) in pixels van dat beeld rendert alleen een uitsnede."""
        from mathutils import Matrix
        b, h = 1024, 1536
        c = self.cam_data
        c.type, c.sensor_fit, c.sensor_height, c.sensor_width = "PERSP", "VERTICAL", 24, 24
        c.lens = 24 * CLOSE["px_per_cm"] * CLOSE["afstand"] / h
        c.shift_x, c.shift_y = (b / 2 - CLOSE["midden"][0]) / h, (CLOSE["midden"][1] - h / 2) / h
        m = _naar_doel(np.array([[0, -12.0, OOG[2]]], float))[0]
        self.cam.matrix_world = (Matrix.Translation((m[0], m[1] - CLOSE["afstand"] / 100, m[2]))
                                 @ Matrix.Rotation(math.radians(CLOSE["kanteling"]), 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "X"))
        if vak:
            r = self.scene.render
            r.use_border = r.use_crop_to_border = True
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = vak[0] / b, vak[2] / b, 1 - vak[3] / h, 1 - vak[1] / h
        a = self._schiet(round(b * schaal), round(h * schaal))
        c.shift_x = c.shift_y = 0
        return a

    def kaal(self, naam, schaal=1.0, vak=None):
        """De camera van een kaal beeld, met doorzichtige achtergrond: geeft rood, groen, blauw en alfa."""
        from mathutils import Matrix, Vector
        k, c, r = KAAL[naam], self.cam_data, self.scene.render
        b, h = 1024, 1536
        r.film_transparent, r.image_settings.color_mode = True, "RGBA"
        c.type, c.sensor_fit, c.sensor_height, c.sensor_width = "PERSP", "VERTICAL", 24, 24
        c.lens = 24 * k["px_per_cm"] * k["afstand"] / h
        c.shift_x, c.shift_y = (b / 2 - k["punt"][0]) / h, (k["punt"][1] - h / 2) / h
        a = math.radians(k["kanteling"])
        opzij, weg, op = Vector(k["rechts"]), Vector(k["vooruit"]), Vector((0, 0, 1))
        assen = Matrix((opzij * math.cos(a) + op * math.sin(a), op * math.cos(a) - opzij * math.sin(a), -weg)).transposed().to_4x4()
        m = Vector(_naar_doel(np.array([k["doel"]], float))[0]) - weg * k["afstand"] / 100
        self.cam.matrix_world = Matrix.Translation(m) @ assen
        r.use_border = r.use_crop_to_border = bool(vak)
        if vak:
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = vak[0] / b, vak[2] / b, 1 - vak[3] / h, 1 - vak[1] / h
        beeld = self._schiet(round(b * schaal), round(h * schaal), 4)
        c.shift_x = c.shift_y = 0
        return beeld

    def ruim_op(self):
        import bpy
        bpy.data.scenes.remove(self.scene)
        for soort, ding in self.weg:
            soort.remove(ding)


def _bewaar(a, pad):
    import bpy
    a = np.clip(a, 0, 1)
    h, b = a.shape[:2]
    beeld = bpy.data.images.new("_paneel", b, h)
    beeld.colorspace_settings.name = "Non-Color"
    beeld.pixels.foreach_set(np.dstack([a, np.ones((h, b))])[::-1].astype(np.float32).ravel())
    beeld.filepath_raw, beeld.file_format = pad, "JPEG"
    beeld.save(quality=92)
    bpy.data.images.remove(beeld)


def _contour(a):
    """Per rij de eerste kolom van de figuur tegen een lichte achtergrond, gezien vanaf de kant van het gezicht (rechts)."""
    anders = np.abs(a - a[:4, -4:].reshape(-1, 3).mean(0)).sum(-1) > 0.22
    # haren los van het hoofd tellen niet: er moeten 6 pixels op rij gevuld zijn
    vol = np.stack([np.roll(anders, i, 1) for i in range(6)]).all(0)
    vol[:, :6] = False
    return np.where(vol.any(1), a.shape[1] - 1 - vol[:, ::-1].argmax(1), -1)


GRIJS = {"huid": ((0.42, 0.42, 0.42), 0.6), "oog": ((0.42, 0.42, 0.42), 0.4), "iris": ((0.12, 0.12, 0.12), 0.2),
         "pupil": ((0.01, 0.01, 0.01), 0.1)}
KLEUR = {"huid": ((0.36, 0.19, 0.115), 0.5), "oog": ((0.27, 0.21, 0.165), 0.2), "iris": ((0.055, 0.028, 0.012), 0.08),
         "pupil": ((0.002, 0.002, 0.002), 0.05),
         "haar": ((0.42, 0.38, 0.32), 0.7), "baard": ((0.42, 0.38, 0.32), 0.7)}
RUWKLEUR = dict(KLEUR, hemd=((0.36, 0.32, 0.24), 0.9), leer=((0.10, 0.055, 0.035), 0.7))
KOP = ("LV01_hoofd_hoog", "LV01_oog_l", "LV01_oog_r")
RUW = ("LV01_haar", "LV01_baard", "LV01_hemd", "LV01_schort_borst")  # van het ruwe model, alleen in de renders
OOGSTREEK = (320, 390, 760, 670)  # uitsnede van het kale vooraanzicht in pixels
GROND = np.array([0.40, 0.35, 0.29])  # achtergrond van de kale beelden
# bestand, azimut (geschat uit de pupillen), kolom van de as van het hoofd en rij van de ogen
DRIEKWART = (("Left-Front.png", 38, 525.0, 121.3), ("Right-Front.png", -38, 501.0, 121.3))


def panelen(map_uit, map_ref, welke=("kaal", "strijklicht", "ogen")):
    """Bewaart de vergelijkingspanelen en geeft de afwijking van de profielen terug (cm, model min referentie, + is verder naar voren)."""
    import os
    uit = {}
    zacht = [((-0.7, -0.8, 0.7), 1.9, 12), ((0.8, -0.7, 0.4), 1.0, 20)]
    if "voor" in welke or "profiel" in welke:
        st = _Studio(KOP, KLEUR, zacht, 0.45)
        st.map = map_uit
        try:
            if "voor" in welke:
                k, vak = 36, (-11.5, 11.5, 155.0, 183.0)
                close = _lees(_zoek(map_ref, CLOSE["bestand"]))
                s = CLOSE["px_per_cm"] / k
                kol = CLOSE["midden"][0] + (np.arange(23 * k) + 0.5 - 11.5 * k) * s
                rij = CLOSE["midden"][1] + (np.arange(28 * k) + 0.5 - (183 - OOG[2]) * k) * s
                _bewaar(np.hstack([_referentie(map_ref, "voor", *vak, k), st.ortho(0, (0, 0, 169), 23, 28, k), _uitsnede(close, kol, rij)]),
                        os.path.join(map_uit, "hoofd_voor.jpg"))
            if "profiel" in welke:
                k, (y0, y1, z0, z1) = 32, (-19.0, 9.0, 150.0, 183.0)
                for kant, azimut in (("rechts", -90), ("links", 90)):
                    ref = _referentie(map_ref, kant, y0, y1, z0, z1, k)
                    beeld = st.ortho(azimut, (0, (y0 + y1) / 2, (z0 + z1) / 2), y1 - y0, z1 - z0, k)
                    spiegel = kant == "links"
                    lijn = _contour(ref[:, ::-1] if spiegel else ref)
                    getekend = beeld.copy()
                    for r, c in enumerate(lijn):
                        if c > 0 and 155 < z1 - r / k < 179.5:
                            c = beeld.shape[1] - 1 - c if spiegel else c
                            getekend[r, max(c - 1, 0):c + 2] = (1, 0.1, 0.05)
                    uit[kant] = _afwijking(lijn, y1, z1, k)
                    delen = [ref, getekend, beeld] + ([_referentie(map_ref, "zij", y0, y1, z0, z1, k)] if kant == "rechts" else [])
                    _bewaar(np.hstack(delen), os.path.join(map_uit, "hoofd_profiel_%s.jpg" % kant))
        finally:
            st.ruim_op()
    if "close" in welke:
        foto, rijen = _lees(_zoek(map_ref, CLOSE["bestand"])), []
        for extra in ((), RUW):
            st = _Studio(KOP + extra, RUWKLEUR, zacht, 0.35)
            st.map = map_uit
            try:
                rijen.append(st.close())
            finally:
                st.ruim_op()
        _bewaar(np.hstack([foto] + rijen), os.path.join(map_uit, "hoofd_close.jpg"))
    if "strijklicht" in welke:
        delen = []
        for azimut in (0, 40, -40, 90):
            a = math.radians(azimut)
            # licht van opzij en van boven, vast ten opzichte van de camera
            x, y, z = -0.95, -0.12, 0.75
            if azimut == 90:
                x = -0.6
            licht = [((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z), 4.2, 3)]
            st = _Studio(KOP, GRIJS, licht, 0.06)
            st.map = map_uit
            try:
                delen.append(st.ortho(azimut, (0, -3.5, 165.5), 29, 36, 28))
            finally:
                st.ruim_op()
        _bewaar(np.hstack(delen), os.path.join(map_uit, "hoofd_strijklicht.jpg"))
    if "kaal" in welke:
        for naam in KAAL:
            st = _Studio(KOP, KLEUR, [((-0.45, -0.8, 0.95), 2.3, 14), ((0.8, -0.6, 0.35), 0.8, 25)], 0.28, 0 if naam == "voor" else -65)
            st.map = map_uit
            try:
                beeld = st.kaal(naam)
            finally:
                st.ruim_op()
            foto, masker = _lees(_zoek(map_ref, KAAL[naam]["bestand"])), beeld[:, :, 3] > 0.5
            beeld = beeld[:, :, :3] * beeld[:, :, 3:] + GROND * (1 - beeld[:, :, 3:])
            getekend = beeld.copy()
            for lijnen in OMTREK[naam].values():
                for lijn in lijnen:
                    q = _verdicht(lijn).round().astype(int)
                    for i in (-1, 0, 1):
                        for j in (-1, 0, 1):
                            getekend[q[:, 1] + i, q[:, 0] + j] = (1, 0.1, 0.05)
            uit[naam] = _omtrek_afwijking(naam, masker)
            _bewaar(np.hstack([foto, beeld, getekend])[:1240], os.path.join(map_uit, "hoofd_kaal_%s.jpg" % naam))
    if "ogen" in welke:
        x0, y0, x1, y1 = OOGSTREEK
        st = _Studio(KOP, KLEUR, [((-0.45, -0.8, 0.95), 2.3, 14), ((0.8, -0.6, 0.35), 0.8, 25)], 0.28)
        st.map = map_uit
        try:
            beeld = st.kaal("voor", 4, OOGSTREEK)
        finally:
            st.ruim_op()
        foto = _uitsnede(_lees(_zoek(map_ref, KAAL["voor"]["bestand"])), x0 + (np.arange((x1 - x0) * 4) + 0.5) / 4, y0 + (np.arange((y1 - y0) * 4) + 0.5) / 4)
        _bewaar(np.hstack([foto, beeld[:, :, :3] * beeld[:, :, 3:] + GROND * (1 - beeld[:, :, 3:])]), os.path.join(map_uit, "hoofd_ogen.jpg"))
    if "driekwart" in welke:
        rijen, k = [], 26
        for bestand, azimut, kolom, rij in DRIEKWART:
            u, z = (np.arange(34 * k) + 0.5) / k - 17, 13.5 - (np.arange(38 * k) + 0.5) / k
            delen = [_uitsnede(_lees(_zoek(map_ref, bestand)), kolom + u * 1500 / 183, rij - z * 1500 / 183)]
            for extra in ((), RUW):
                st = _Studio(KOP + extra, RUWKLEUR, [((-0.25, -1.0, 0.9), 2.3, 25), ((0.7, -0.5, 0.3), 0.7, 40)], 0.3, azimut)
                st.map = map_uit
                try:
                    delen.append(st.ortho(azimut, (0, 0, OOG[2] - 5.5), 34, 38, k))
                finally:
                    st.ruim_op()
            rijen.append(np.hstack(delen))
        _bewaar(np.vstack(rijen), os.path.join(map_uit, "hoofd_driekwart.jpg"))
    return uit


def _verdicht(lijn):
    """Een gebroken lijn in pixels als punten van hoogstens een halve pixel uit elkaar."""
    p = np.array(lijn, float)
    return np.concatenate([a + (b - a) * np.linspace(0, 1, int(2 * np.linalg.norm(b - a)) + 2)[:, None] for a, b in zip(p[:-1], p[1:])])


def _omtrek_afwijking(naam, masker):
    """Afstand van de omtrek in het kale beeld tot die van de render, in cm per zone: (gemiddeld, grootste); + is model te groot."""
    rand = masker & ~(np.roll(masker, 1, 0) & np.roll(masker, -1, 0) & np.roll(masker, 1, 1) & np.roll(masker, -1, 1))
    ry, rx = np.nonzero(rand)
    k, uit = KAAL[naam], {}
    for zone, lijnen in OMTREK[naam].items():
        d = []
        for lijn in lijnen:
            q = _verdicht(lijn)[::4]
            if naam == "voor" and zone in ("kaakrand", "kin"):
                d += _dieptesprong(naam, q)
                continue
            for x, y in q:
                a = np.hypot(rx - x, ry - y).min() / k["px_per_cm"]
                d.append(a if masker[int(y), int(x)] else -a)
        d = np.array(d)
        uit[zone] = (round(float(d.mean()), 2), round(float(d[np.abs(d).argmax()]), 2)) if len(d) else None
    return uit


def _dieptesprong(naam, punten):
    """Zoekt bij punten op de kaakrand waar het model van kaak naar hals springt; afstand langs de normaal van de lijn, in cm."""
    import bpy
    from mathutils import Vector
    k, uit = KAAL[naam], []
    obj = bpy.data.objects["LV01_hoofd_hoog"]
    obj_boom = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = math.radians(k["kanteling"])
    doel = _naar_doel(np.array([k["doel"]], float))[0]
    r, w = np.array(k["rechts"], float), np.array(k["vooruit"], float)
    oog = doel - w * k["afstand"] / 100

    def diepte(q):
        u, v = (q[0] - k["punt"][0]) / k["px_per_cm"], -(q[1] - k["punt"][1]) / k["px_per_cm"]
        p = doel + (r * (u * math.cos(a) - v * math.sin(a)) + np.array([0, 0, 1.0]) * (u * math.sin(a) + v * math.cos(a))) / 100
        raak, plek, _, _ = obj_boom.ray_cast(Vector(oog), Vector(p - oog).normalized())
        return (plek - Vector(oog)).length * 100 if raak else 1e3
    for i, q in enumerate(punten):
        t = punten[min(i + 1, len(punten) - 1)] - punten[max(i - 1, 0)]
        n = np.array([-t[1], t[0]]) / np.linalg.norm(t)
        n *= 1 if n[1] > 0 else -1  # naar de hals toe
        s = np.arange(-45, 46)
        d = np.array([diepte(q + n * e) for e in s])
        sprong = np.diff(d)
        kans = np.nonzero(sprong > 0.8)[0]
        if len(kans):
            uit.append(float(s[kans[np.abs(s[kans]).argmin()]] + 0.5) / k["px_per_cm"])
    return uit


def _huidpunten():
    """De huid terug in cm van de referentieruimte."""
    import blockout
    import bpy
    from mathutils import Vector
    pas = blockout.Pasvorm({k: Vector(v) for k, v in blockout.gewrichten_uit_armature().items() if k in blockout.GEWRICHTEN_REFERENTIE})
    mesh = bpy.data.objects["LV01_hoofd_hoog"].data
    p = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    doel = np.array(pas.hz) + np.array(pas.hd)
    p[:, 2] -= np.interp(p[:, 2], doel, pas.hd)
    return p * 100


def _afwijking(lijn, y1, z1, k):
    """Verschil van de voorste rand per halve cm hoogte; de rijen met snor en baard staan apart."""
    p, uit = _huidpunten(), {}
    for z in np.arange(155.5, 179.6, 0.5):
        r = int((z1 - z) * k)
        if lijn[r] < 0:
            continue
        ref = y1 - (lijn[r] + 0.5) / k
        band = p[np.abs(p[:, 2] - z) < 0.06]
        uit[float(z)] = round(float(ref - band[:, 1].min()), 2)
    return uit


def meet():
    """Maten van het model in cm; hoogten in de referentieruimte (op Manny ligt alles daar ongeveer 1,9 cm onder)."""
    p = _huidpunten()

    def breed(z, y):
        band = p[(np.abs(p[:, 2] - z) < 0.06) & (p[:, 1] > y[0]) & (p[:, 1] < y[1])]
        return round(float(np.ptp(band[:, 0])), 2)

    def voor(z):
        return round(float(p[(np.abs(p[:, 2] - z) < 0.06) & (np.abs(p[:, 0]) < 0.6)][:, 1].min()), 2)
    neus = p[(np.abs(p[:, 0]) < 2.3) & (p[:, 1] < -12.9) & (np.abs(p[:, 2] - 166.45) < 0.3)]
    tip = p[(p[:, 2] > 165.5) & (p[:, 2] < 168)]
    tip = tip[tip[:, 1].argmin()]
    return {"kruin": round(float(p[:, 2].max()), 2), "breed_jukbeen_168.6": breed(168.6, (-12, -4.6)), "breed_slaap_173": breed(173, (-12, -5)),
            "breed_kaakhoek_162.8": breed(162.8, (-8, -3)), "breed_oren": round(float(np.ptp(p[(p[:, 2] > 165) & (p[:, 2] < 173)][:, 0])), 2),
            "pupilafstand": 2 * float(OOG[0]), "ooglijn": float(OOG[2]), "neuspunt": [round(float(a), 2) for a in tip],
            "neusbreedte": round(float(np.ptp(neus[:, 0])), 2), "lippen_y": [voor(163.4), voor(162.5)], "kin_y": voor(160.5),
            "voorrand_y": {str(z): voor(z) for z in (175, 172, 170.7, 165, 163, 161.7, 160, 159.5)}}
