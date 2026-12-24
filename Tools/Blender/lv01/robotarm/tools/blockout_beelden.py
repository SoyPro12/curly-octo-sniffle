"""Het grijze silhouetmodel (parts/90_blockout.py) naast en over de karaktersheet. Twee stappen, hetzelfde bestand:

  1. python3 tools/bl.py --log logs/90.log --extra tools/blockout_beelden.py -- --parts 06,10,90 --views none
     In Blender: zet de stand van de sheet en rendert per aanzicht een vlak masker (out/blockout/vlak_<naam>.png: arm wit,
     kabels rood, schouderbasis groen, romp zwart) en een egaal grijs beeld, plus projectie.json met de plaats van elk station.
  2. python3 tools/blockout_beelden.py
     Zonder Blender: previews/blockout_v6/<naam>_masker.png, <naam>_naast.jpg en <naam>_over.jpg, en de gemeten breedtes.

Camera's, standen en hulpfuncties komen uit tools/keur_beelden.py. AANPASSING hieronder zegt per beeld wat er anders moet
om de sheet te volgen; de lead kan die velden zo overnemen in BEELDEN. BEELDEN="hand" beperkt stap 1; RES=1000; SAMPLES=24.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
NAAM_UIT = os.environ.get("VERGELIJK", "blockout")          # VERGELIJK=v6_hand: eigen mappen, zodat het grijze model blijft staan
WERK = os.path.join(HERE, "out", NAAM_UIT)
UIT = os.path.join(HERE, "previews", "blockout_v6" if NAAM_UIT == "blockout" else NAAM_UIT)

# De stand van de sheet: per bot graden om (Z, Y, X) van de segmentruimte, in die volgorde na elkaar (rot Z @ rot Y @ rot X).
STAND_ARM = {
    "upperarm_r": (11, -19, -23), "lowerarm_r": (-25, 0, 0), "hand_r": (4, 7, 13),
    "index_01_r": (-2, 0, 0), "index_02_r": (-10, 0, 0), "index_03_r": (-8, 0, 0),
    "middle_01_r": (-15, 0, 0), "middle_02_r": (-15, 0, 0), "middle_03_r": (-10, 0, 0),
    "ring_01_r": (-15, 0, 0), "ring_02_r": (-8, 0, 0), "ring_03_r": (-5, 0, 0),
    "thumb_01_r": (-3, 0, 0), "thumb_02_r": (2, 0, 0), "thumb_03_r": (2, 0, 0)}
STAND_HAND = {
    "hand_r": (-2, -36, 0),
    "index_01_r": (-10, 0, 0), "index_02_r": (58, 0, 0), "index_03_r": (13, 0, 0),
    "middle_01_r": (3, 0, 0), "middle_02_r": (31, 0, 0), "middle_03_r": (16, 0, 0),
    "ring_01_r": (3, 0, 0), "ring_02_r": (17, 0, 0), "ring_03_r": (14, 0, 0),
    "thumb_01_r": (-8, 0, 0), "thumb_02_r": (-6, 0, 0), "thumb_03_r": (-4, 0, 0)}
STAND_SCHOUDER = {"lowerarm_r": (-20, 0, 0)}
LICHAAM = json.load(open(os.path.join(HERE, "parts.json"), encoding="utf-8"))["conventions"]["lichaam"]
OP, VOOR, LAT = LICHAAM["omhoog"], LICHAAM["voor"], LICHAAM["lateraal"]
# veld -> nieuwe waarde; wat er niet staat, blijft zoals in keur_beelden.BEELDEN
AANPASSING = {
    "arm_zij": {"stand": STAND_ARM, "doel": (0.3894, -0.0166, 0.0849), "van": LAT, "op": OP, "span": 0.878},
    "arm_voor": {"stand": STAND_ARM, "doel": (0.3062, 0.0086, 0.1375), "van": VOOR, "op": OP, "span": 0.942},
    "schouder": {"stand": STAND_SCHOUDER, "doel": (0.0998, -0.0151, 0.0007), "span": 0.290, "rol": -44},
    "hand": {"stand": STAND_HAND, "doel": (0.5763, -0.0295, 0.0429), "van": ("vinger", (0.464, -0.617, 0.636)), "span": 0.151, "rol": 28},
}
# stations voor de breedtemeting: naam -> (bot, x in de bouwruimte van dat bot)
STATIONS = {"kast midden": ("upperarm_r", 0.045), "basisraam": ("upperarm_r", 0.096), "bundel bovenarm": ("upperarm_r", 0.150), "band 1": ("upperarm_r", 0.210),
            "elleboog": ("upperarm_r", 0.2777), "band 2": ("lowerarm_r", 0.3505), "onderarm boven": ("lowerarm_r", 0.385), "onderarm midden": ("lowerarm_r", 0.420),
            "band 3": ("lowerarm_r", 0.465), "onderarm onder": ("lowerarm_r", 0.495), "polsring A": ("lowerarm_r", 0.522), "polsring B": ("hand_r", 0.572)}


def in_blender():
    import bpy
    from mathutils import Matrix, Vector
    import armkit
    import kit
    # keur_beelden.py roept main() aan zodra je het inlaadt; hier alleen de namen, zonder die laatste regel
    kb = {"__file__": os.path.join(HERE, "tools", "keur_beelden.py"), "__name__": "keur_beelden"}
    bron = open(kb["__file__"], encoding="utf-8").read().rstrip()
    assert bron.endswith("\nmain()")
    exec(compile(bron[:-len("main()")], kb["__file__"], "exec"), kb)

    def pose(s):
        return {b: kb["rot"]("Z", z) @ kb["rot"]("Y", y) @ kb["rot"]("X", x) for b, (z, y, x) in s.items()}
    scene = bpy.context.scene
    kit.setup_render(scene, "draft")
    if scene.world is None:
        scene.world = bpy.data.worlds.new("w")
    wereld = scene.world.node_tree
    wereld.nodes.clear()
    bg, wo = wereld.nodes.new("ShaderNodeBackground"), wereld.nodes.new("ShaderNodeOutputWorld")
    wereld.links.new(bg.outputs[0], wo.inputs["Surface"])
    W = kit.root().matrix_world

    def vlak(naam, k):
        m = bpy.data.materials.new(naam)
        m.node_tree.nodes.clear()
        e, u = m.node_tree.nodes.new("ShaderNodeEmission"), m.node_tree.nodes.new("ShaderNodeOutputMaterial")
        e.inputs["Color"].default_value = (*k, 1)
        m.node_tree.links.new(e.outputs[0], u.inputs["Surface"])
        return m

    def grijs(naam, v):
        m = bpy.data.materials.new(naam)
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (v, v, v, 1), 0.75
        return m
    groep = {"arm": vlak("v_arm", (1, 1, 1)), "kabel": vlak("v_kabel", (1, 0, 0)), "basis": vlak("v_basis", (0, 1, 0)), "romp": vlak("v_romp", (0, 0, 0))}
    egaal = {"basis": grijs("e_basis", 0.20), "romp": grijs("e_romp", 0.07)}
    wie = {}
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            c = ob.users_collection[0].name
            wie[ob] = "romp" if c.startswith("06") else "basis" if c.startswith("10") else "kabel" if c.startswith("50") else "arm"
    eigen = {ob: list(ob.data.materials) for ob in wie}

    def verf(soort):
        for ob, g in wie.items():
            m = [groep[g]] if soort == "vlak" else [egaal[g]] if g in egaal else eigen[ob]
            for i, x in enumerate(m if len(m) >= len(ob.data.materials) else m * len(ob.data.materials)):
                if i < len(ob.data.materials):
                    ob.data.materials[i] = x
                else:
                    ob.data.materials.append(x)
    slang = [ob for ob in wie if ob.get("bones") and "," in ob["bones"]]
    rust = {ob: [v.co.copy() for v in ob.data.vertices] for ob in slang}

    def huid(D):
        """Een slang over een gewricht volgt beide botten, met een zachte overgang van 12 cm rond het tweede gewricht."""
        for ob in slang:
            a, b = [x.strip() for x in ob["bones"].split(",")]
            x0 = armkit.oorsprong(b).x
            for v, p in zip(ob.data.vertices, rust[ob]):
                t = min(max((p.x - x0 + 0.06) / 0.12, 0), 1)
                t = t * t * (3 - 2 * t)
                v.co = (D[a] @ p).lerp(D[b] @ p, t)
    lang, kies = int(os.environ.get("RES", "1000")), [x for x in os.environ.get("BEELDEN", "").split(",") if x]
    os.makedirs(WERK, exist_ok=True)
    pj = os.path.join(WERK, "projectie.json")
    P = json.load(open(pj)) if os.path.exists(pj) else {}
    r, c = scene.render, scene.cycles
    r.resolution_percentage = 100
    for naam, basis in kb["BEELDEN"].items():
        if kies and naam not in kies:
            continue
        a = AANPASSING[naam]
        _, doel, van, op, span, verh, rol = basis
        doel, van, op, span, rol = a.get("doel", doel), a.get("van", van), a.get("op", op), a.get("span", span), a.get("rol", rol)
        D = kb["delta"](pose(a["stand"]))
        for ob in slang:
            ob["bone_"], ob["bones"] = ob["bones"], ""
        oud = kb["zet"](D)
        for ob in slang:
            ob["bones"] = ob["bone_"]
        huid(D)
        if van[0] == "vinger":
            R = D["hand_r"].to_3x3() @ armkit.seg("middle_01_r").to_3x3()
            van, op = R @ Vector(van[1]), R @ Vector((0, -1, 0))
        bx, by = (lang, round(lang / verh)) if verh >= 1 else (round(lang * verh), lang)
        kb["camera"](scene, naam, doel, van, op, span, bx, by, rol)
        cam = scene.camera
        bpy.context.view_layer.update()
        ci, f = cam.matrix_world.inverted(), 85 / 36

        def beeld(p):
            q = ci @ W @ p
            return [bx / 2 + q.x / -q.z * f * by, by / 2 - q.y / -q.z * f * by]
        P[naam] = {"maat": [bx, by], "span": span, "stations": {s: [beeld(D[b] @ Vector((x + d, 0, 0))) for d in (0, 0.01)] for s, (b, x) in STATIONS.items()},
                   "punten": {b: beeld(D[b] @ armkit.oorsprong(b)) for b in D}}
        for f3 in ("thumb", "index", "middle", "ring"):
            b = f3 + "_03_r"
            P[naam]["punten"][f3 + "_top"] = beeld(D[b] @ armkit.seg(b) @ Vector((armkit.lengte(b), 0, 0)))
        # vlak masker
        verf("vlak")
        bg.inputs["Color"].default_value = (0, 0, 0, 1)
        scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = "Standard", "None", 0
        c.samples, c.use_denoising, r.film_transparent = 8, False, False
        r.image_settings.color_mode = "RGB"
        r.filepath = os.path.join(WERK, f"vlak_{naam}.png")
        bpy.ops.render.render(write_still=True)
        # egaal grijs, zacht licht: één grote lamp van links boven en een lichte omgeving
        verf("eigen")
        bg.inputs["Color"].default_value = (0.42, 0.42, 0.42, 1)
        li = bpy.data.lights.new("zacht", "AREA")
        li.size, li.energy = 1.8 * span, 60 * span * span
        lo = bpy.data.objects.new("zacht", li)
        M = cam.matrix_world.to_3x3()
        lo.location = W @ Vector(doel) + M @ Vector((-1.2, 1.5, 1.6)) * span
        lo.rotation_euler = (W @ Vector(doel) - lo.location).to_track_quat("-Z", "Y").to_euler()
        lo.visible_camera = False
        scene.collection.objects.link(lo)
        c.samples, c.use_denoising = int(os.environ.get("SAMPLES", "24")), True
        r.filepath = os.path.join(WERK, f"grijs_{naam}.png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(lo)
        print(f"[preview] blockout {naam}: {bx}x{by}")
        for n, m in oud.items():
            bpy.data.objects[n].matrix_world = m
    json.dump(P, open(pj, "w"), indent=1)


def erbij():
    import numpy as np
    from PIL import Image, ImageFilter
    os.makedirs(UIT, exist_ok=True)
    P = json.load(open(os.path.join(WERK, "projectie.json")))
    meet = {}
    for naam in P:
        sheet = Image.open(os.path.join(HERE, "views", f"sheet_{naam}.png")).convert("RGB")
        vlak = np.asarray(Image.open(os.path.join(WERK, f"vlak_{naam}.png")).convert("RGB")).astype(int)
        gr = Image.open(os.path.join(WERK, f"grijs_{naam}.png")).convert("RGB")
        arm = vlak[..., 2] > 128
        basis = (vlak[..., 1] > 128) & (vlak[..., 0] < 128)
        kabel = (vlak[..., 0] > 128) & (vlak[..., 2] < 128)
        Image.fromarray(((arm | kabel | basis) * 255).astype("uint8")).save(os.path.join(UIT, f"{naam}_masker.png"))
        z = max(1.0, 1300 / max(sheet.size))
        wh = (round(sheet.width * z), round(sheet.height * z))
        s2 = sheet.resize(wh, Image.LANCZOS)
        gr2 = gr.resize(wh, Image.LANCZOS)
        naast = Image.new("RGB", (wh[0] * 2 + 8, wh[1]), (20, 20, 20))
        naast.paste(s2, (0, 0))
        naast.paste(gr2, (wh[0] + 8, 0))
        naast.save(os.path.join(UIT, f"{naam}_naast.jpg"), quality=88)
        over = np.asarray(s2).copy()

        def rand(m, dik):
            im = Image.fromarray((m * 255).astype("uint8")).resize(wh, Image.BICUBIC).point(lambda v: 255 if v > 127 else 0)
            return (np.asarray(im.filter(ImageFilter.MaxFilter(dik))) > 0) & ~(np.asarray(im) > 0)
        for m, k, d in ((basis, (120, 230, 120), 3), (kabel, (255, 90, 200), 3), (arm, (0, 240, 255), 5)):
            over[rand(m, d)] = k
        Image.fromarray(over).save(os.path.join(UIT, f"{naam}_over.jpg"), quality=90)
        # breedte van het metaal loodrecht op de armas, met gaten tot 8 mm overbrugd
        mm = P[naam]["span"] * 1000 / P[naam]["maat"][1]
        meet[naam] = {}
        for st, (a, b) in P[naam]["stations"].items():
            a, b = np.array(a), np.array(b)
            d = (b - a) / np.linalg.norm(b - a)
            n = np.array([-d[1], d[0]])
            uit = []
            for t in (1, -1):
                laatst, gat = 0.0, 0.0
                for i in range(1, 400):
                    q = a + n * t * i * 0.5
                    x, y = int(round(q[0])), int(round(q[1]))
                    if not (0 <= x < arm.shape[1] and 0 <= y < arm.shape[0]):
                        break
                    if arm[y, x]:
                        laatst, gat = i * 0.5, 0.0
                    else:
                        gat += 0.5 * mm
                        if gat > 8:
                            break
                uit.append(laatst * mm)
            meet[naam][st] = (round(sum(uit), 1), round(uit[0], 1), round(uit[1], 1))
    json.dump(meet, open(os.path.join(WERK, "meting.json"), "w"), indent=1)
    for naam in ("arm_zij", "arm_voor"):
        if naam in meet:
            print(naam, "mm/px sheet", round(P[naam]["span"] * 1000 / Image.open(os.path.join(HERE, "views", f"sheet_{naam}.png")).height, 3))
            for st, v in meet[naam].items():
                print(f"  {st:18s} {v}")


try:
    import bpy  # noqa: F401
    BLENDER = True
except ImportError:
    BLENDER = False
in_blender() if BLENDER else erbij()
