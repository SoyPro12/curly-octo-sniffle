"""Rekent uit Manny's rustpose de kaders van de rechterarm en schrijft kaders.json. Gewone Python met numpy.

  python tools/kaders_uit_manny.py <manny_skelet.json> [kaders.json]

Twee ruimtes per bot:
  F  het bot in Manny's rustpose, Blender-ruimte (meters, Z omhoog, het personage kijkt langs -Y, links is +X).
  G  het bot in de BOUWRUIMTE van de arm: Manny's rustpose met alleen de elleboog gestrekt, bekeken vanuit de
     bovenarm. De oorsprong is het schoudergewricht (upperarm_r), +X loopt langs de arm naar de hand, Z is de
     scharnieras van de elleboog. Alle andere gewrichten staan zoals in Manny's rustpose.

Een punt p in botruimte (Unreal-bot omgerekend naar Blender, meters) staat in de bouwruimte op G @ p en op Manny
op F @ p. Een object dat in de bouwruimte gebouwd is en star aan bot B hangt, komt dus op Manny met
  wereld = F[B] @ inverse(G[B]) @ matrix_in_bouwruimte.
"""
import json
import os
import sys

import numpy as np

VINGERS = ("thumb", "index", "middle", "ring", "pinky")
ARM = ["clavicle_r", "upperarm_r", "lowerarm_r", "hand_r"]
KOOTJES = [f"{f}_{s}_r" for f in VINGERS for s in ("01", "02", "03")]
MIDDENHAND = [f"{f}_metacarpal_r" for f in VINGERS[1:]]
RZ = np.diag([-1.0, -1.0, 1.0, 1.0])          # 180 graden om Z: bot -X wordt bouwruimte +X


def quat_m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def ue_naar_blender(t, q):
    """Unreal (cm, linkshandig) naar Blender (m): translatie (x, -y, z), quaternion (-x, y, -z, w)."""
    M = np.eye(4)
    M[:3, :3] = quat_m((-q[0], q[1], -q[2], q[3]))
    M[:3, 3] = np.array([t[0], -t[1], t[2]]) / 100.0
    return M


def reken(skelet_pad):
    d = json.load(open(skelet_pad, encoding="utf-8"))
    B = {b["naam"]: b for b in d["botten"]}

    def comp(n):
        c = B[n]["component"]
        return ue_naar_blender(c["translatie"], c["rotatie"])

    def lok(n):
        c = B[n]["lokaal"]
        return ue_naar_blender(c["translatie"], c["rotatie"])

    F = {n: comp(n) for n in ARM + KOOTJES + MIDDENHAND}
    assert np.allclose(comp("upperarm_r") @ lok("lowerarm_r"), F["lowerarm_r"], atol=1e-4)
    G = {"upperarm_r": RZ.copy()}
    T = np.eye(4)
    T[0, 3] = lok("lowerarm_r")[0, 3]
    G["lowerarm_r"] = G["upperarm_r"] @ T                         # elleboog gestrekt, verder niets veranderd
    G["hand_r"] = G["lowerarm_r"] @ lok("hand_r")                 # pols zoals in rust (met haar rol)
    for n in MIDDENHAND:
        G[n] = G["hand_r"] @ lok(n)
    G["thumb_01_r"] = G["hand_r"] @ lok("thumb_01_r")
    for f in VINGERS[1:]:
        G[f"{f}_01_r"] = G[f"{f}_metacarpal_r"] @ lok(f"{f}_01_r")
    for f in VINGERS:
        G[f"{f}_02_r"] = G[f"{f}_01_r"] @ lok(f"{f}_02_r")
        G[f"{f}_03_r"] = G[f"{f}_02_r"] @ lok(f"{f}_03_r")
    G["clavicle_r"] = G["upperarm_r"] @ np.linalg.inv(lok("upperarm_r"))
    wereld_naar_bouw = G["upperarm_r"] @ np.linalg.inv(F["upperarm_r"])
    ouder = {n: B[n]["ouder"] for n in F}
    return F, G, wereld_naar_bouw, ouder, lok


if __name__ == "__main__":
    np.set_printoptions(precision=4, suppress=True)
    hier = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    uit = sys.argv[2] if len(sys.argv) > 2 else os.path.join(hier, "kaders.json")
    F, G, W, ouder, lok = reken(sys.argv[1])
    R = W[:3, :3]
    print("richtingen van het lichaam in de bouwruimte:")
    for naam, v in (("lateraal", (-1, 0, 0)), ("voor", (0, -1, 0)), ("omhoog", (0, 0, 1))):
        print(f"  {naam:9s}", (R @ np.array(v, float)).round(3))
    rust = (G["upperarm_r"] @ lok("lowerarm_r"))[:3, 0] * -1
    print("onderarm in Manny's rust (bouwruimte):", rust.round(4), "buiging", round(float(np.degrees(np.arccos(rust[0]))), 2), "graden")
    data = {"uitleg": __doc__.strip().split("\n\n")[1], "wereld_naar_bouw": W.round(7).tolist(), "botten": {}}
    for n in ARM + MIDDENHAND + KOOTJES:
        g = G[n]
        print(f"  {n:22s} oorsprong {g[:3, 3].round(4)}  langs het bot {(-g[:3, 0]).round(3)}  scharnieras {g[:3, 2].round(3)}")
        data["botten"][n] = {"ouder": ouder[n], "G": g.round(7).tolist(), "F": F[n].round(7).tolist()}
    json.dump(data, open(uit, "w", encoding="utf-8"), indent=1)
    print("geschreven:", uit)
