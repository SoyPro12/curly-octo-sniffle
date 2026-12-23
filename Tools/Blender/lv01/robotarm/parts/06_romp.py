"""Hulpvorm: Manny's romp zonder rechterarm, in de bouwruimte. Draait alleen als je hem noemt (--parts 06,...).

Hij toont waar het lichaam zit, zodat je de schouder in zijn omgeving ziet. Het is Manny's atletische romp en niet
het lichaam van het personage: gebruik hem om te kijken, niet om tegenaan te bouwen. refs/romp.json maak je met
tools/romp_uit_manny.py; ontbreekt het bestand, dan doet dit deel niets.
"""
import json
import os


def build(ctx):
    kit = ctx.kit
    pad = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "refs", "romp.json")
    if not os.path.exists(pad):
        print("[part] 06_romp: refs/romp.json ontbreekt, overgeslagen")
        return
    d = json.load(open(pad))
    huid = kit.worn_metal("06_romp", base="#7d6a58", rough=0.75, metallic=0.0, wear="#8d7a68", wear_amount=0.1, grime=0.2)
    ob = kit.mesh("romp_manny", d["verts"], d["tris"], ctx.col(), huid, smooth=True)
    ob["bone"] = "clavicle_r"
    kit.adopt(ob)
