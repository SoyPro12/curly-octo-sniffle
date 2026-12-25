"""LV01: de hele keten van een doellijst voor het hoofd tot het personage, in één opdracht.

Gebruik: python samen_keten.py <doellijst.txt> <map voor het hoofd> <map voor het personage> <werkmap> [opties]
  bijvoorbeeld: python samen_keten.py doel_mond_hals_v3.txt .../hoofd/mh_v7/ .../samen/geheel_v3/ <scratch>/keten_v3 --naam personage_v3 --obj MHC_tripo_v1_huid_v7.obj
Opties: --naam <naam van de blend>   --obj <naam van de OBJ>   --vorige <blend voor het blad hoofd_v1_naast_v2.jpg>
        --herstel      ook de herstellingen van samen_herstel.py, met de bladen slang_, kleren_ en nek_achter_
        --kaarten <map>  bestaande kaarten gebruiken: er wordt niet gebakken en <map voor het hoofd> blijft ongemoeid
        --bron <map>   de map met hoofd-mh, lichaam en arm-b-plaat (standaard de map drie boven de Python-omgeving)

Alles wordt in de werkmap gemaakt en pas als het klaar is naar de twee mappen gekopieerd en teruggelezen. Een map die al een andere
blend bevat, wordt niet overschreven. Achter elkaar, nooit twee Blender-processen tegelijk.
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
LV01 = "/mnt/project-files/personage-lv01"


def som(pad):
    """Controlegetal. Van een png of jpg alleen het beeld: de projectmap zet er zelf een herkomstblok (C2PA) bij."""
    h = hashlib.sha256()
    if pad.endswith(".png"):
        b, i = open(pad, "rb").read(), 8
        while i < len(b):
            n = int.from_bytes(b[i:i + 4], "big")
            if b[i + 4:i + 8] in (b"IHDR", b"IDAT"):
                h.update(b[i + 4:i + 8 + n])
            i += n + 12
        return h.hexdigest()
    if pad.endswith(".jpg"):
        from PIL import Image

        return hashlib.sha256(Image.open(pad).tobytes()).hexdigest()
    with open(pad, "rb") as b:
        for d in iter(lambda: b.read(1 << 22), b""):
            h.update(d)
    return h.hexdigest()


def lever(van, naar, namen):
    paren = []
    for naam in namen:
        a, b = os.path.join(van, naam), os.path.join(naar, naam)
        os.makedirs(os.path.dirname(b), exist_ok=True)
        shutil.copyfile(a, b)
        paren.append((a, b))
    time.sleep(12)  # netwerkmap: even wachten en dan pas teruglezen
    for a, b in paren:
        assert som(a) == som(b), "niet goed aangekomen: " + b
        print("  geleverd", b, os.path.getsize(b), flush=True)


def main():
    k = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ("doel", "hoofd", "personage", "werk"):
        k.add_argument(a)
    k.add_argument("--naam", default="personage_v2")
    k.add_argument("--obj", default="MHC_tripo_v1_huid_v6.obj")
    k.add_argument("--vorige", default=LV01 + "/samen/geheel/personage_v1.blend")
    k.add_argument("--bron", default=os.path.abspath(os.path.join(sys.prefix, "..")))
    k.add_argument("--herstel", action="store_true")
    k.add_argument("--kaarten")
    a = k.parse_args()
    doel, werk = os.path.abspath(a.doel), os.path.abspath(a.werk)
    blend = os.path.join(a.personage, a.naam + ".blend")
    vreemd = [n for n in (os.listdir(a.personage) if os.path.isdir(a.personage) else []) if n.endswith(".blend") and n != a.naam + ".blend"]
    assert not vreemd, "in %s staat al %s: kies een andere map" % (a.personage, vreemd)
    h, g, bron = os.path.join(werk, "hoofd"), os.path.join(werk, "personage"), lambda *n: os.path.join(a.bron, *n)
    begin = time.time()

    def draai(script, *arg):
        t = time.time()
        subprocess.run([sys.executable, os.path.join(HIER, script), *arg], check=True)
        print("== %s: %.1f minuten" % (script, (time.time() - t) / 60), flush=True)

    if not a.kaarten:
        draai("hoofd_mh_v6.py", bron("hoofd-mh", "in"), bron("hoofd-mh", "werk"), LV01 + "/hoofd", os.path.join(werk, "bak"), h, "--doel", doel, "--obj", a.obj, "vorm", "bak", "meng", "meten")
    basis = [bron("lichaam", "batterij", "lichaam_v2.blend"), bron("arm-b-plaat", "robotarm_manny.blend"), bron("lichaam", "rig"), doel, g, "--kaarten", a.kaarten or os.path.join(h, "kaarten"), "--naam", a.naam] + ["--herstel"] * a.herstel
    draai("samen_geheel.py", *basis)
    draai("samen_geheel.py", *basis, "naast:" + os.path.abspath(a.vorige), *["naast_herstel:" + os.path.abspath(a.vorige)] * a.herstel)
    if not a.kaarten:
        lever(h, a.hoofd, [a.obj, "cijfers.json", "kaarten/kleur.png", "kaarten/normal.png"])
    lever(g, a.personage, [a.naam + ".blend", "kaart.npz", "cijfers.json"] + ["beelden/" + n for n in sorted(os.listdir(os.path.join(g, "beelden"))) if n.endswith(".jpg")])
    print("KLAAR %s in %.1f minuten" % (blend, (time.time() - begin) / 60), flush=True)


if __name__ == "__main__":
    main()
