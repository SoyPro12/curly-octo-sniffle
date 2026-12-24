"""Legt het silhouet van een model over een referentiebeeld en meet het verschil.

De camera staat orthografisch op precies het vlak van het referentiebeeld, zodat een pixel van de render en dezelfde
pixel van het beeld op dezelfde plek in de wereld liggen. Het script rendert de meshes van één collectie als masker
(Workbench, doorzichtige achtergrond), haalt het masker van de figuur uit het referentiebeeld (alles wat van de
achtergrondkleur in de hoeken afwijkt) en schrijft:

- een overlay als PNG: referentie in rood, model in blauw, overlap in grijs, het skelet in geel;
- cijfers: de overlap (IoU) voor het hele beeld en voor de romp en de benen apart, en per hoogte de linker- en
  rechterrand van model en referentie in centimeter.

Gebruik, in Blender met het referentiebord geladen (`referentiebord.py`):
    import silhouet
    silhouet.vergelijk("A_voor", "LV01_blockout", r"C:\\...\\controle\\voor.png", armature="root")

Alleen de reeksen met een egale achtergrond (A_ en S_) geven een bruikbaar masker; de grote beelden (G_) niet.
"""

import math
import os

import bpy
import numpy as np

import referentiebord as bord

ROMP_HALVE_BREEDTE = 0.26  # meter links en rechts van de middellijn die als "romp en benen" telt (vooraanzicht)
DREMPEL = 40  # som van het kleurverschil (0 tot 765) waarboven een pixel bij de figuur hoort
# Zonder beeldscherm (bpy als Python-module in de cloud) werkt Workbench niet: zet LV01_ENGINE=CYCLES.
ENGINE = os.environ.get("LV01_ENGINE", "BLENDER_WORKBENCH")


def zet_engine(scene, samples=1):
    """Kiest de renderer voor maskers en panelen. Geeft terug wat nodig is om `herstel_engine` te laten werken."""
    oud = {"samples": scene.cycles.samples if hasattr(scene, "cycles") else None, "wereld": scene.world}
    if ENGINE == "CYCLES":
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = False
        if samples > 1:  # een paneel met kleur heeft licht nodig: egaal grijs van alle kanten
            wereld = bpy.data.worlds.new("SIL_wereld")
            wereld.use_nodes = True
            wereld.node_tree.nodes["Background"].inputs["Color"].default_value = (0.9, 0.9, 0.9, 1.0)
            wereld.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
            scene.world = wereld
    else:
        scene.render.engine = "BLENDER_WORKBENCH"
    return oud


def herstel_engine(scene, oud):
    if oud["samples"] is not None:
        scene.cycles.samples = oud["samples"]
    if scene.world is not oud["wereld"]:
        tijdelijk = scene.world
        scene.world = oud["wereld"]
        if tijdelijk is not None and tijdelijk.name.startswith("SIL_wereld"):
            bpy.data.worlds.remove(tijdelijk)


def _vlak(naam, hoogte):
    """Schaal en plaats van het beeldvlak: (meter per pixel, breedte, hoogte in pixels, middellijn, onderste rij)."""
    submap, bestand, aanzicht, boven, onder, midden = bord.BEELDEN[naam]
    beeld = bpy.data.objects["REF_" + naam].data
    breedte_px, hoogte_px = beeld.size
    return hoogte / (onder - boven), breedte_px, hoogte_px, midden, onder, aanzicht, beeld


def _camera(naam, hoogte):
    schaal, breedte_px, hoogte_px, midden, onder, aanzicht, _ = _vlak(naam, hoogte)
    u = (breedte_px / 2 - midden) * schaal  # midden van het beeld, naar rechts op het scherm
    v = (onder - hoogte_px / 2) * schaal  # en omhoog
    rotatie, _, _, breedte_as, richting = bord.AANZICHTEN[aanzicht]
    ver = 20.0
    if aanzicht == "voor":
        plek = (u, -ver, v)
    elif aanzicht == "achter":
        plek = (-u, ver, v)
    elif aanzicht == "rechts":
        plek = (-ver, -bord.LAARS_VOOR - u, v)
    else:
        plek = (ver, -bord.LAARS_VOOR + u, v)
    data = bpy.data.cameras.new("SIL_camera")
    data.type = "ORTHO"
    data.ortho_scale = max(breedte_px, hoogte_px) * schaal
    data.clip_start = 0.1
    data.clip_end = 100.0
    cam = bpy.data.objects.new("SIL_camera", data)
    cam.location = plek
    cam.rotation_euler = [math.radians(g) for g in rotatie]
    bpy.context.scene.collection.objects.link(cam)
    return cam


def _naar_pixel(naam, hoogte, punt):
    """Wereldpunt naar (kolom, rij van boven) in het referentiebeeld."""
    schaal, _, _, midden, onder, aanzicht, _ = _vlak(naam, hoogte)
    x, y, z = punt
    if aanzicht == "voor":
        u = x
    elif aanzicht == "achter":
        u = -x
    elif aanzicht == "rechts":
        u = -(y + bord.LAARS_VOOR)
    else:
        u = y + bord.LAARS_VOOR
    return midden + u / schaal, onder - z / schaal


def _pixels(beeld):
    breedte, hoogte = beeld.size
    buffer = np.empty(breedte * hoogte * 4, dtype=np.float32)
    beeld.pixels.foreach_get(buffer)
    return buffer.reshape(hoogte, breedte, 4)[::-1]  # rij 0 is de bovenste


def masker_referentie(naam):
    data = _pixels(bpy.data.objects["REF_" + naam].data)
    rgb = data[:, :, :3] * 255.0
    hoeken = np.array([rgb[4, 4], rgb[4, -5], rgb[-5, 4], rgb[-5, -5]])
    achtergrond = np.median(hoeken, axis=0)
    return np.abs(rgb - achtergrond).sum(axis=2) > DREMPEL


def masker_model(naam, collectie, hoogte, werkpad):
    scene = bpy.context.scene
    _, breedte_px, hoogte_px, *_ = _vlak(naam, hoogte)
    doel = set(o.name for o in bpy.data.collections[collectie].all_objects if o.type == "MESH")
    oud = {
        "engine": scene.render.engine,
        "camera": scene.camera,
        "x": scene.render.resolution_x,
        "y": scene.render.resolution_y,
        "pct": scene.render.resolution_percentage,
        "transparant": scene.render.film_transparent,
        "pad": scene.render.filepath,
        "formaat": scene.render.image_settings.file_format,
        "kleur": scene.render.image_settings.color_mode,
        "verborgen": {o.name: o.hide_render for o in bpy.data.objects},
    }
    cam = _camera(naam, hoogte)
    try:
        for obj in bpy.data.objects:
            obj.hide_render = obj.name not in doel
        oud["cycles"] = zet_engine(scene, 1)
        scene.display.shading.light = "FLAT"
        scene.display.shading.color_type = "SINGLE"
        scene.display.shading.single_color = (1.0, 1.0, 1.0)
        scene.camera = cam
        scene.render.resolution_x = breedte_px
        scene.render.resolution_y = hoogte_px
        scene.render.resolution_percentage = 100
        scene.render.film_transparent = True
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.filepath = werkpad
        bpy.ops.render.render(write_still=True)
        beeld = bpy.data.images.load(werkpad, check_existing=False)
        masker = _pixels(beeld)[:, :, 3] > 0.5
        bpy.data.images.remove(beeld)
    finally:
        for naam_obj, waarde in oud["verborgen"].items():
            if naam_obj in bpy.data.objects:
                bpy.data.objects[naam_obj].hide_render = waarde
        if "cycles" in oud:
            herstel_engine(scene, oud["cycles"])
        scene.render.engine = oud["engine"]
        scene.camera = oud["camera"]
        scene.render.resolution_x = oud["x"]
        scene.render.resolution_y = oud["y"]
        scene.render.resolution_percentage = oud["pct"]
        scene.render.film_transparent = oud["transparant"]
        scene.render.filepath = oud["pad"]
        scene.render.image_settings.file_format = oud["formaat"]
        scene.render.image_settings.color_mode = oud["kleur"]
        data = cam.data
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.data.cameras.remove(data)
    return masker


def _iou(a, b):
    samen = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / samen) if samen else 0.0


def _lijn(overlay, p, q, kleur):
    (x0, y0), (x1, y1) = p, q
    stappen = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    xs = np.clip(np.round(np.linspace(x0, x1, stappen)).astype(int), 0, overlay.shape[1] - 1)
    ys = np.clip(np.round(np.linspace(y0, y1, stappen)).astype(int), 0, overlay.shape[0] - 1)
    overlay[ys, xs] = kleur


def vergelijk(naam, collectie, pad_overlay, armature=None, hoogte=bord.HOOGTE, banden_cm=None):
    """Vergelijkt de meshes in `collectie` met referentiebeeld `naam` en bewaart de overlay. Geeft de cijfers terug."""
    schaal, breedte_px, hoogte_px, midden, onder, aanzicht, _ = _vlak(naam, hoogte)
    os.makedirs(os.path.dirname(pad_overlay), exist_ok=True)
    ref = masker_referentie(naam)
    model = masker_model(naam, collectie, hoogte, pad_overlay[:-4] + "_masker.png")

    overlay = np.full((hoogte_px, breedte_px, 4), (1.0, 1.0, 1.0, 1.0), dtype=np.float32)
    overlay[ref & ~model] = (0.90, 0.25, 0.20, 1.0)
    overlay[model & ~ref] = (0.20, 0.40, 0.90, 1.0)
    overlay[ref & model] = (0.55, 0.55, 0.55, 1.0)

    gewrichten = {}
    if armature is not None:
        arm = bpy.data.objects[armature]
        for bot in arm.data.bones:
            kop = arm.matrix_world @ bot.head_local
            gewrichten[bot.name] = _naar_pixel(naam, hoogte, kop)
        for bot in arm.data.bones:
            if bot.parent is not None:
                _lijn(overlay, gewrichten[bot.parent.name], gewrichten[bot.name], (0.95, 0.80, 0.0, 1.0))
        for x, y in gewrichten.values():
            xi, yi = int(round(x)), int(round(y))
            if 2 <= xi < breedte_px - 2 and 2 <= yi < hoogte_px - 2:
                overlay[yi - 2 : yi + 3, xi - 2 : xi + 3] = (0.0, 0.0, 0.0, 1.0)

    beeld = bpy.data.images.new("SIL_overlay", breedte_px, hoogte_px, alpha=True)
    beeld.pixels.foreach_set(overlay[::-1].ravel())
    beeld.filepath_raw = pad_overlay
    beeld.file_format = "PNG"
    beeld.save()
    bpy.data.images.remove(beeld)

    kolommen = np.arange(breedte_px)
    romp = np.abs(kolommen - midden) * schaal <= ROMP_HALVE_BREEDTE
    banden = {}
    for cm in banden_cm or range(5, int(hoogte * 100), 10):
        rij = int(round(onder - cm / 100 / schaal))
        if not 0 <= rij < hoogte_px:
            continue
        regel = {}
        for label, masker in (("ref", ref), ("model", model)):
            xs = np.where(masker[rij] & romp)[0]
            if len(xs):
                regel[label] = [round((xs[0] - midden) * schaal * 100, 1), round((xs[-1] - midden) * schaal * 100, 1)]
        banden[cm] = regel
    return {
        "beeld": naam,
        "aanzicht": aanzicht,
        "cm_per_pixel": round(schaal * 100, 4),
        "iou_alles": round(_iou(ref, model), 3),
        "iou_romp_en_benen": round(_iou(ref[:, romp], model[:, romp]), 3),
        "randen_cm_per_hoogte": banden,
        "overlay": pad_overlay,
    }
