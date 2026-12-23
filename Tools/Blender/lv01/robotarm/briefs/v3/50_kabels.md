# Opdracht: 50_kabels (lussen en draden)

Bouw `parts/50_kabels.py` volgens `parts.json` -> `50_kabels`. De losse kabels maken de arm zelfgebouwd: een grote koperen hoepel over de schouder, een tweede langs de bovenarm, een zwarte ribbelslang om de elleboog en dunne draden langs onderarm en pols. Ze hangen, ze zijn te lang of net te kort, en ze zijn met klemmetjes en ijzerdraad vastgezet. Beelden: `views/sheet_schouder.png` (de hoepels), `views/sheet_arm_voor.png`, `views/sheet_hand.png`.

Je bouwt alleen de buizen en draden. De bussen waar ze in steken bouwen de andere delen, op de punten die in `parts.json` staan (`interfaces.kabelbussen` en de items): reken daarmee, niet met wat je in een preview van een buur ziet. Laat elke kabel 0.003 in zijn bus eindigen.

Moet er zijn:
- A, schouderlus: r 0.0035, `koper_roest`, van bus SA op de schouderbasis recht uit de bus, dan in een ruime boog achterlangs over de buitenkant van de kooi naar bus A_eind op de bovenarm, door de vier punten onder `via` (lengte ongeveer 0.30). Blijft overal buiten r 0.085 van het schoudergewricht (de lamp reikt tot 0.074) en komt hoogstens tot r 0.108. `armkit.flex(obj, "clavicle_r,upperarm_r")`.
- B, bovenarmhoepel: r 0.003, `koper_roest`, van bus B op klem 1 naar bus B_eind op de kraag, door de drie punten onder `via`, met het verste punt op r 0.075 van de armas (lengte ongeveer 0.16). `armkit.tag(obj, "upperarm_r")`.
- C, elleboogslang: r 0.0045, `rubber_oud`, geribbeld, van bus C (bovenarm) in een boog naar achter om de elleboog naar bus C_eind (onderarm), verste punt (hart van de slang) op Y +0.097, lengte 0.185 van bus tot bus. Twee slangklemmetjes. `armkit.flex(obj, "upperarm_r,lowerarm_r")`.
- D, twee onderarmdraden: r 0.002, `roest_zwaar`, van de busjes op klem 2 naar de busjes op polsklem A, licht golvend, halverwege op r 0.038 en nergens verder dan r 0.040 van de as, elk met één klemmetje (lengte ongeveer 0.12). `armkit.tag(obj, "lowerarm_r")`.
- E, twee polsdraden: r 0.0018, van de busjes op polsklem B (hoek 270 en 134) naar de busjes op het handblok recht ertegenover, 0.012 naar buiten gebogen (lengte ongeveer 0.05). `armkit.flex(obj, "lowerarm_r,hand_r")`. De plaats van de busjes op het handblok staat bij het item ook in de bouwruimte.

Klemmetjes en ijzerdraad die een kabel aan een stang vastzetten, hangen aan het bot van die stang.

Blijf vrij: de kooi (tot r 0.062, lamp tot 0.074), de naafschijf op de buitenkant van de elleboog (tot Z -0.044), de klemlippen aan de achterkant (tot Y 0.052). De voorkant van de elleboog blijft leeg: daar vouwt de arm dicht. Een kabel raakt een deel alleen in zijn bus of waar een klemmetje hem vasthoudt.

Wat leest op een halve meter: de ribbels van de slang, een knik in het koper, een klemmetje met een schroefje, het doorhangen. Wat faalt: wiskundig perfecte bogen, kabels die in het niets eindigen of zweven.

Meld: per kabel de lengte, het dichtste en het verste punt tot de armas en tot het schoudergewricht, en de regel `[report]`.
