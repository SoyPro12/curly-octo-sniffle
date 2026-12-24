"""Hulpvorm: de romp zonder rechterarm, in de bouwruimte. Draait alleen als je hem noemt (--parts 06,...).

v7: staat refs/romp_tripo.json er (tools/romp_uit_tripo.py), dan is dat de schouder van het echte lichaam. Anders, of met
ROMP=manny, de romp van Manny zoals hieronder.

Hij toont waar het lichaam zit, zodat je de schouder in zijn omgeving ziet. Het is Manny's atletische romp en niet
het lichaam van het personage: gebruik hem om te kijken, niet om tegenaan te bouwen. refs/romp.json maak je met
tools/romp_uit_manny.py; ontbreekt het bestand, dan doet dit deel niets.
"""
import collections
import json
import math
import os


def _stomp(d, kit):
    """Sluit het gat waar Manny's arm zat. De open rand (straal ongeveer 78 mm om het gewricht) is groter dan de
    stompkom (r 55): zonder dit kijk je langs de kom in de holle romp, en staat de schouder in een zwart gat. De rand
    loopt nu naar een ring net binnen de komrand en gaat daar dicht: een ondiepe stomp waar de kom op zit."""
    c = next(i for i in kit.P["parts"]["10_schouderbasis"]["items"] if i["id"] == "steel")["note"].split("c = [")[1].split("]")[0]
    c = [float(x) for x in c.split(",")]
    V, T = d["verts"], d["tris"]
    tel = collections.Counter()
    for t in T:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            tel[(a, b)] += 1
    volgende = {a: b for (a, b), n in tel.items() if (b, a) not in tel}        # gerichte grensranden
    if not volgende:
        return
    lus, v = [], next(iter(volgende))
    while v not in lus:
        lus.append(v)
        v = volgende[v]
    n = len(lus)
    # hulpassen loodrecht op c
    u = [c[1], -c[0], 0.0]
    lu = math.sqrt(sum(x * x for x in u))
    u = [x / lu for x in u]
    w = [c[1] * u[2] - c[2] * u[1], c[2] * u[0] - c[0] * u[2], c[0] * u[1] - c[1] * u[0]]
    ring = []
    for i in lus:                                                              # elk randpunt recht naar binnen, op de ring
        p = V[i]
        a, b = sum(p[k] * u[k] for k in range(3)), sum(p[k] * w[k] for k in range(3))
        h = math.atan2(b, a)
        ring.append(len(V))
        V.append([c[k] * 0.108 + (u[k] * math.cos(h) + w[k] * math.sin(h)) * 0.050 for k in range(3)])
    midden = len(V)
    V.append([c[k] * 0.112 for k in range(3)])
    for j in range(n):
        a, b, ra, rb = lus[j], lus[(j + 1) % n], ring[j], ring[(j + 1) % n]
        T += [[b, a, ra], [b, ra, rb], [rb, ra, midden]]                       # tegen de richting van de grensrand in


def build(ctx):
    kit = ctx.kit
    refs = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "refs")
    tripo = os.path.join(refs, "romp_tripo.json")
    if os.path.exists(tripo) and os.environ.get("ROMP", "tripo") == "tripo":      # v7: de schouder van het echte lichaam
        d = json.load(open(tripo))
        huid = kit.worn_metal("06_romp", base="#7d6a58", rough=0.75, metallic=0.0, wear="#8d7a68", wear_amount=0.1, grime=0.2)
        import smeed                                       # verdraagt dubbele driehoeken uit het uitdunnen
        ob = smeed._ob("romp_tripo", d["verts"], d["tris"], huid)
        ob.users_collection[0].objects.unlink(ob)
        ctx.col().objects.link(ob)
        ob["bone"] = "clavicle_r"
        kit.adopt(ob)
        return
    pad = os.path.join(refs, "romp.json")
    if not os.path.exists(pad):
        print("[part] 06_romp: refs/romp.json ontbreekt, overgeslagen")
        return
    d = json.load(open(pad))
    _stomp(d, kit)
    huid =kit.worn_metal("06_romp", base="#7d6a58", rough=0.75, metallic=0.0, wear="#8d7a68", wear_amount=0.1, grime=0.2)
    ob = kit.mesh("romp_manny", d["verts"], d["tris"], ctx.col(), huid, smooth=True)
    ob["bone"] = "clavicle_r"
    kit.adopt(ob)
