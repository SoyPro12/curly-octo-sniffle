"""Meet de kleur van het metaal op de karaktersheet en op onze keuringsbeelden, zodat het doel van de afwerking een getal is.
Gewone Python (numpy, Pillow), zonder Blender:

  python3 tools/sheet_meting.py                       alle vier de beelden van previews/keur
  python3 tools/sheet_meting.py --json previews/keur/ronde1 previews/keur    schrijft de getallen ook naar afwerking_meting.json
  python3 tools/sheet_meting.py previews/keur/ronde1  een andere map; --beeld bewaart de maskers in previews/70/maskers

Sheet (views/sheet_schouder.png en sheet_hand.png): een veelhoek om de arm, daarbinnen alles wat van de achtergrond
afwijkt, dichtgetrokken zodat een middentoon die toevallig op de achtergrond lijkt meetelt. De lamp telt niet mee.
Onze beelden: masker_<naam>.png van tools/keur_beelden.py (de zichtbare arm zonder romp, lamp en rubber); staat dat er
niet, dan dezelfde achtergrondmethode in een veelhoek.
Uitvoer: gemiddelde kleur (sRGB, 0 tot 255) en het 10e, 50e en 90e percentiel van de helderheid (Rec. 709 op de
sRGB-waarden, 0 tot 255), en hoeveel de kleur zelf wisselt (rood min blauw, 10e en 90e percentiel).
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = {      # veelhoek om het metaal, uitgesloten cirkels (x, y, r), in pixels van het beeld
    "schouder": ([(84, 846), (92, 740), (128, 690), (160, 640), (230, 575), (300, 522), (350, 520), (520, 330), (514, 295), (620, 180), (690, 100),
                  (735, 58), (800, 75), (900, 98), (985, 180), (1000, 290), (940, 300), (885, 285), (860, 350), (740, 392), (720, 432), (690, 440), (640, 492),
                  (500, 640), (470, 700), (430, 710), (385, 765), (430, 805), (465, 846)], [(648, 240, 46)]),
    "hand": ([(12, 14), (1228, 14), (1228, 680), (12, 680)], []),
}
ONS = {        # alleen voor beelden zonder masker (ronde 1), als deel van breedte en hoogte
    "schouder": ([(0.12, 1.0), (0.12, 0.80), (0.25, 0.64), (0.40, 0.42), (0.50, 0.27), (0.52, 0.10), (0.62, 0.05), (0.68, 0.25), (0.64, 0.47), (0.42, 0.75),
                  (0.38, 0.85), (0.30, 1.0)], [(0.565, 0.13, 0.035)]),
    "hand": ([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], []),
}


def helder(a):
    return a @ np.array([0.2126, 0.7152, 0.0722])


def veelhoek(vorm, wh, rel):
    pts, gaten = vorm
    s = wh if rel else (1, 1)
    im = Image.new("L", wh, 0)
    d = ImageDraw.Draw(im)
    d.polygon([(x * s[0], y * s[1]) for x, y in pts], fill=255)
    for x, y, r in gaten:
        x, y, r = x * s[0], y * s[1], r * s[0]
        d.ellipse((x - r, y - r, x + r, y + r), fill=0)
    return np.array(im) > 0


def achtergrond(a):
    """Tweedegraads vlak per kanaal door de achtergrond, in vijf rondes ontdaan van wat ervan afwijkt."""
    h, w, _ = a.shape
    y, x = np.mgrid[0:h, 0:w]
    x, y = x / w - 0.5, y / h - 0.5
    F = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], -1)
    med = np.median(a.reshape(-1, 3), axis=0)
    goed = np.abs(a - med).max(-1) < 22
    for _ in range(5):
        c, *_r = np.linalg.lstsq(F[goed][::7], a[goed][::7], rcond=None)
        vlak = F @ c
        goed = np.abs(a - vlak).max(-1) < 14
    return vlak, goed


def afwijkend(a, dicht):
    vlak, goed = achtergrond(a)
    glad = np.array(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(float)
    m = Image.fromarray(((np.abs(glad - vlak).max(-1) > 17) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
    m = m.filter(ImageFilter.MaxFilter(dicht)).filter(ImageFilter.MinFilter(dicht)).filter(ImageFilter.MinFilter(3))
    return np.array(m) > 0, a[goed].mean(0)


def getallen(a, m):
    p, l = a[m], helder(a[m])
    warm = p[:, 0] - p[:, 2]
    return {"kleur": p.mean(0), "hel": np.percentile(l, (10, 50, 90)), "warm": np.percentile(warm, (10, 50, 90)), "n": int(m.sum())}


def toon(naam, g, extra=""):
    k, h, w = g["kleur"], g["hel"], g["warm"]
    print(f"{naam:22s} gemiddeld ({k[0]:3.0f},{k[1]:3.0f},{k[2]:3.0f})  helderheid P10 {h[0]:3.0f}  P50 {h[1]:3.0f}  P90 {h[2]:3.0f}  "
          f"rood-blauw {w[0]:3.0f}/{w[1]:3.0f}/{w[2]:3.0f}  {g['n']} px{extra}")


def lees(pad):
    return np.array(Image.open(pad).convert("RGB")).astype(float)


def bewaar(naam, a, m):
    uit = os.path.join(HERE, "previews", "70", "maskers")
    os.makedirs(uit, exist_ok=True)
    b = np.where(m[..., None], a, np.array([255.0, 0, 255]))
    Image.fromarray(b.astype(np.uint8)).save(os.path.join(uit, naam + ".jpg"), quality=80)


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    beeld = "--beeld" in sys.argv
    alles, boek = [], {}
    for naam, vorm in SHEET.items():
        a = lees(os.path.join(HERE, "views", f"sheet_{naam}.png"))
        m, bg = afwijkend(a, 9)
        m &= veelhoek(vorm, (a.shape[1], a.shape[0]), False)
        g = getallen(a, m)
        alles.append(g)
        boek["sheet " + naam] = g
        toon("sheet " + naam, g, f"  achtergrond ({bg[0]:.0f},{bg[1]:.0f},{bg[2]:.0f})")
        if beeld:
            bewaar("sheet_" + naam, a, m)
    d = {k: (alles[0][k] + alles[1][k]) / 2 for k in ("kleur", "hel", "warm")}
    toon("DOEL (gemiddeld)", {**d, "n": 0})
    for map_ in args or ["previews/keur"]:
        for naam in ("schouder", "hand", "arm_zij", "arm_voor"):
            pad = os.path.join(HERE, map_, naam + ".png")
            if not os.path.exists(pad):
                continue
            a = lees(pad)
            mp = os.path.join(HERE, map_, f"masker_{naam}.png")
            if os.path.exists(mp):
                im = Image.open(mp).convert("RGBA").getchannel("A").resize((a.shape[1], a.shape[0]))
                m = np.array(im) > 250
            elif naam in ONS:
                m = afwijkend(a, 5)[0] & veelhoek(ONS[naam], (a.shape[1], a.shape[0]), True)
            else:
                continue
            g = boek[map_.rstrip("/") + " " + naam] = getallen(a, m)
            toon(os.path.basename(map_.rstrip("/")) + " " + naam, g)
            if beeld:
                bewaar(os.path.basename(map_.rstrip("/")) + "_" + naam, a, m)

    if "--json" in sys.argv:
        rond = {n: {"gemiddeld_srgb": [round(float(x)) for x in g["kleur"]], "helderheid_p10_p50_p90": [round(float(x)) for x in g["hel"]],
                    "rood_min_blauw_p10_p50_p90": [round(float(x)) for x in g["warm"]], "pixels": g["n"]} for n, g in boek.items()}
        with open(os.path.join(HERE, "afwerking_meting.json"), "w", encoding="utf-8") as f:
            json.dump(rond, f, indent=1)


main()
