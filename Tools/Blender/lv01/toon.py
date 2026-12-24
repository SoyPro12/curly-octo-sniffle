"""Zet per aanzicht drie beelden naast elkaar: de referentie, het model met kleur en skelet, en de overlay van de maskers.

De render gebruikt dezelfde camera als `silhouet.py`, dus de drie panelen liggen pixel op pixel gelijk.

Gebruik, in Blender met het referentiebord en het model geladen:
    import toon
    toon.paneel("A_voor", "LV01_blockout", r"C:\\...\\controle\\poort1_voor.jpg", armature="Armature")
"""

import os

import bpy
import numpy as np

import referentiebord as bord
import silhouet

ACHTERGROND = (0.82, 0.82, 0.84)


def render(naam, collectie, werkpad, hoogte=bord.HOOGTE):
    """Het model met materiaalkleur en studiolicht, vanuit de camera van referentiebeeld `naam`. Geeft RGBA terug."""
    scene = bpy.context.scene
    _, breedte_px, hoogte_px, *_ = silhouet._vlak(naam, hoogte)
    doel = set(o.name for o in bpy.data.collections[collectie].all_objects if o.type == "MESH")
    weergave = scene.display.shading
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
        "licht": weergave.light,
        "kleurtype": weergave.color_type,
        "transform": scene.view_settings.view_transform,
        "verborgen": {o.name: o.hide_render for o in bpy.data.objects},
    }
    cam = silhouet._camera(naam, hoogte)
    try:
        for obj in bpy.data.objects:
            obj.hide_render = obj.name not in doel
        oud["cycles"] = silhouet.zet_engine(scene, 24)
        weergave.light = "STUDIO"
        weergave.color_type = "MATERIAL"
        scene.view_settings.view_transform = "Standard"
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
        pixels = silhouet._pixels(beeld).copy()
        bpy.data.images.remove(beeld)
    finally:
        for naam_obj, waarde in oud["verborgen"].items():
            if naam_obj in bpy.data.objects:
                bpy.data.objects[naam_obj].hide_render = waarde
        if "cycles" in oud:
            silhouet.herstel_engine(scene, oud["cycles"])
        scene.render.engine = oud["engine"]
        scene.camera = oud["camera"]
        scene.render.resolution_x = oud["x"]
        scene.render.resolution_y = oud["y"]
        scene.render.resolution_percentage = oud["pct"]
        scene.render.film_transparent = oud["transparant"]
        scene.render.filepath = oud["pad"]
        scene.render.image_settings.file_format = oud["formaat"]
        scene.render.image_settings.color_mode = oud["kleur"]
        weergave.light = oud["licht"]
        weergave.color_type = oud["kleurtype"]
        scene.view_settings.view_transform = oud["transform"]
        data = cam.data
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.data.cameras.remove(data)
    return pixels


def _skelet(doek, naam, armature, hoogte, kleur=(1.0, 0.85, 0.0), dikte=1):
    arm = bpy.data.objects[armature]
    punten = {b.name: silhouet._naar_pixel(naam, hoogte, arm.matrix_world @ b.head_local) for b in arm.data.bones}
    for bot in arm.data.bones:
        if bot.parent is None:
            continue
        (x0, y0), (x1, y1) = punten[bot.parent.name], punten[bot.name]
        for dx in range(-dikte, dikte + 1):
            for dy in range(-dikte, dikte + 1):
                silhouet._lijn(doek, (x0 + dx, y0 + dy), (x1 + dx, y1 + dy), kleur)
    for x, y in punten.values():
        xi, yi = int(round(x)), int(round(y))
        if 3 <= xi < doek.shape[1] - 3 and 3 <= yi < doek.shape[0] - 3:
            doek[yi - 3 : yi + 4, xi - 3 : xi + 4] = (0.0, 0.0, 0.0)


def paneel(naam, collectie, pad, armature=None, hoogte=bord.HOOGTE):
    """Bewaart referentie, model en overlay naast elkaar als JPG en geeft de cijfers van `silhouet.vergelijk` terug."""
    os.makedirs(os.path.dirname(pad), exist_ok=True)
    stam = pad[:-4]
    cijfers = silhouet.vergelijk(naam, collectie, stam + "_overlay.png", armature=armature, hoogte=hoogte)
    ref = silhouet._pixels(bpy.data.objects["REF_" + naam].data)[:, :, :3].copy()
    rgba = render(naam, collectie, stam + "_render.png", hoogte)
    alfa = rgba[:, :, 3:4]
    # Workbench geeft de kleuren donker terug; voor het oog lichter gemaakt. De meting gebruikt alleen de maskers.
    helder = np.clip(rgba[:, :, :3], 0.0, 1.0)
    if silhouet.ENGINE != "CYCLES":
        helder = np.power(helder, 1.0 / 2.2)
    model = helder * alfa + np.array(ACHTERGROND, dtype=np.float32) * (1.0 - alfa)
    ref_met_skelet = ref.copy()
    if armature is not None:
        _skelet(model, naam, armature, hoogte)
        _skelet(ref_met_skelet, naam, armature, hoogte)
    overlay_beeld = bpy.data.images.load(stam + "_overlay.png", check_existing=False)
    overlay = silhouet._pixels(overlay_beeld)[:, :, :3].copy()
    bpy.data.images.remove(overlay_beeld)
    samen = np.concatenate([ref_met_skelet, model, overlay], axis=1)
    hoogte_px, breedte_px = samen.shape[:2]
    uit = np.ones((hoogte_px, breedte_px, 4), dtype=np.float32)
    uit[:, :, :3] = samen
    beeld = bpy.data.images.new("TOON_paneel", breedte_px, hoogte_px, alpha=False)
    beeld.pixels.foreach_set(uit[::-1].ravel())
    beeld.filepath_raw = pad
    beeld.file_format = "JPEG"
    beeld.save()
    bpy.data.images.remove(beeld)
    for rest in ("_render.png",):
        if os.path.isfile(stam + rest):
            os.remove(stam + rest)
    cijfers["paneel"] = pad
    return cijfers
