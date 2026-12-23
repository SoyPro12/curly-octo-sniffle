"""Hulpvorm: de botten als dunne staven met een bolletje op elk gewricht. Draait alleen als je hem noemt (--parts 07)."""
import armkit


def build(ctx):
    kit = ctx.kit
    rood = kit.worn_metal("07_botten", base="#b02a1a", rough=0.5, metallic=0.0, wear="#b02a1a", wear_amount=0.0, grime=0.0)
    made = []
    for bot in armkit.BOTTEN:
        if bot == "clavicle_r":
            continue
        L = armkit.lengte(bot)
        knoop = kit.lathe("gewricht_" + bot, [(-0.004, 0.0), (-0.0028, 0.0028), (0.0, 0.004), (0.0028, 0.0028), (0.004, 0.0)], ctx.col(), rood, seg=12)
        armkit.put(knoop, bot)
        made.append(knoop)
        if L:
            staaf = kit.cyl("bot_" + bot, 0.0015, L, ctx.col(), rood, seg=8, axis="X")
            armkit.put(staaf, bot)
            made.append(staaf)
    kit.adopt(made)
