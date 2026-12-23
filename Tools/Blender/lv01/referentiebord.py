"""Zet de referentiebeelden van het level 1-personage als beeldvlakken rond de oorsprong van de Blender-scène.

Het personage kijkt langs -Y (zoals Manny na import van een Unreal-FBX), zijn linkerkant ligt op +X en de vloer op z = 0.
Elk beeld staat achter de figuur en is alleen zichtbaar in het orthografische aanzicht waar het bij hoort:
voor (numpad 1), achter (ctrl+numpad 1), zijn rechterkant (ctrl+numpad 3) en zijn linkerkant (numpad 3).

Draaien, in de open Blender via de MCP of zonder venster:
    blender <bestand.blend> --python Tools/Blender/lv01/referentiebord.py -- <map met referenties> [hoogte in meter]
De map heeft de submappen `zonder-schort`, `met-schort` en `groot` (zie docs/specs/personage-lv01.md).
Het script is herhaalbaar: het ruimt zijn eigen collecties eerst op.

De tabel BEELDEN komt uit een meting van de beelden (eerste en laatste rij van de figuur, middellijn in pixels).
Bij de drie grote beelden met een gekleurde achtergrond is de onderrand met het oog geschat, omdat de schaduw op de
vloer de meting verstoort.
"""

import math
import os
import sys

import bpy

# Van de punt van het haar tot de zool, in meter. Te ijken op Manny zodra zijn skelet in de scène staat.
HOOGTE = 1.83
# Hoe ver het midden van de laarzen voor de lijn door het bekken ligt, in meter (zijaanzichten).
LAARS_VOOR = 0.06
AFSTAND = 1.5  # hoe ver een beeldvlak achter de figuur staat

# naam: (submap, bestand, aanzicht, bovenste rij, onderste rij, middellijn in pixels)
BEELDEN = {
    "A_voor": ("zonder-schort", "Front.png", "voor", 8, 1508, 505.5),
    "A_achter": ("zonder-schort", "Back.png", "achter", 12, 1509, 510.0),
    "A_links": ("zonder-schort", "Left.png", "links", 9, 1505, 453.0),
    "A_rechts": ("zonder-schort", "Right.png", "rechts", 11, 1506, 513.5),
    "S_voor": ("met-schort", "Front.png", "voor", 8, 1510, 502.5),
    "S_achter": ("met-schort", "Back.png", "achter", 18, 1516, 510.0),
    "S_links": ("met-schort", "Left.png", "links", 14, 1499, 487.0),
    "S_rechts": ("met-schort", "Right.png", "rechts", 12, 1525, 498.5),
    "G_voor": ("groot", "LV01-voor.png", "voor", 14, 1484, 510.0),
    "G_achter": ("groot", "LV01-achter.png", "achter", 16, 1474, 512.0),
    "G_rechts": ("groot", "LV01-zij.png", "rechts", 21, 1482, 520.0),
}
COLLECTIES = {"A": "REF_A-pose_zonder_schort", "S": "REF_met_schort", "G": "REF_groot"}

# aanzicht: (rotatie in graden, as waarlangs het vlak naar achter schuift, teken van die schuif,
#            as van de breedte, richting van de breedte op het scherm)
AANZICHTEN = {
    "voor": ((90, 0, 0), "y", +1, "x", +1),
    "achter": ((90, 0, 180), "y", -1, "x", -1),
    "rechts": ((90, 0, -90), "x", +1, "y", -1),
    "links": ((90, 0, 90), "x", -1, "y", +1),
}


def bouw(map_referenties, hoogte=HOOGTE):
    for naam in COLLECTIES.values():
        oud = bpy.data.collections.get(naam)
        if oud is not None:
            for obj in list(oud.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(oud)
    gemaakt = []
    for naam, (submap, bestand, aanzicht, boven, onder, midden) in BEELDEN.items():
        pad = os.path.join(map_referenties, submap, bestand)
        if not os.path.isfile(pad):
            print("ontbreekt:", pad)
            continue
        beeld = bpy.data.images.load(pad, check_existing=True)
        breedte_px, hoogte_px = beeld.size
        meter_per_px = hoogte / (onder - boven)
        obj = bpy.data.objects.new("REF_" + naam, None)
        obj.empty_display_type = "IMAGE"
        obj.data = beeld
        # Een beeld-empty tekent zijn langste zijde op empty_display_size.
        obj.empty_display_size = max(breedte_px, hoogte_px) * meter_per_px
        # De oorsprong van het object komt op de zool, op de middellijn van de figuur.
        obj.empty_image_offset = (-midden / breedte_px, -(hoogte_px - onder) / hoogte_px)
        rotatie, diepte_as, diepte_teken, breedte_as, _ = AANZICHTEN[aanzicht]
        obj.rotation_euler = [math.radians(g) for g in rotatie]
        plek = {"x": 0.0, "y": 0.0, "z": 0.0}
        plek[diepte_as] = diepte_teken * AFSTAND
        if breedte_as == "y":
            # Zijaanzicht: de laarzen liggen iets voor de lijn door het bekken, en voor is -Y.
            plek["y"] = -LAARS_VOOR
        obj.location = (plek["x"], plek["y"], plek["z"])
        obj.empty_image_side = "FRONT"
        obj.show_empty_image_perspective = False
        obj.show_empty_image_only_axis_aligned = True
        obj.use_empty_image_alpha = True
        obj.color[3] = 0.6
        obj.hide_select = True
        collectie_naam = COLLECTIES[naam[0]]
        collectie = bpy.data.collections.get(collectie_naam)
        if collectie is None:
            collectie = bpy.data.collections.new(collectie_naam)
            bpy.context.scene.collection.children.link(collectie)
        collectie.objects.link(obj)
        gemaakt.append((obj.name, round(meter_per_px * 100, 4)))
    return gemaakt


if __name__ == "__main__":
    argumenten = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if argumenten:
        print(bouw(argumenten[0], float(argumenten[1]) if len(argumenten) > 1 else HOOGTE))
