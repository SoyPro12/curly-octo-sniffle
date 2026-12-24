# Opdracht v6b: 40_hand

Bestand: `parts/40_hand.py`. Beelden: `views/sheet_hand.png` en de hand onderaan `views/sheet_arm_zij.png` en `views/sheet_arm_voor.png`; de onze in `previews/keur/ronde4/`.

Wat beide juryleden zagen: "De hand is een hark": "vier vingers evenwijdig aan een klein vierkant plaatje", "de kootjes zijn dikke stukken pijp van gelijke dikte, de gewrichten overal dezelfde ronde doppen, de vingertoppen stompe pijpeinden", "de duim is een pijpstomp die uit de polsmanchet steekt". Wat de sheet heeft: "knokkels als bollen die dikker zijn dan de kootjes, kootjes die dunner worden naar de top, elke vinger kromt anders", "de vingers waaieren uit vanaf de polsring".

Vier ingrepen (maten in `parts.json`, noten met "v6b"):
1. **Kootjes dunner dan de knokkels.** De schacht verjongt van r 0.0040 bij de knokkel naar r 0.0030 voor de volgende knokkel (was r 0.0044 recht). De knokkels (wangen, lip, pen) blijven even groot of worden iets boller: op het beeld van de hele arm moet elke knokkel als een knoop in de vinger lezen.
2. **Vingertoppen.** Het topkootje eindigt 6 mm voorbij het eind van het bot in een bolletje (r 0.0042) na een hals (r 0.0028), zoals op het handdetail. Geen stomp pijpeind.
3. **Eerste vingerleden waaieren.** Schacht r 0.0036, verjongend naar 0.0030 bij de knokkel; knokkelschijven bij ring B r 0.0070; de starts in de dwarsplaat 2 tot 3 mm verder uit elkaar. De banden en bussen halverwege de leden mogen blijven als ze kleiner zijn dan de knokkels.
4. **De duim** vertrekt zichtbaar opzij uit de duimsteun en leest als een vinger: zelfde verjonging en zelfde top als de andere.

Niet jouw werk: de stand van de vingers in de keuringsbeelden (de lead spreidt en kromt ze in `tools/keur_beelden.py`).

Blijft: polskogel, polssteel, polsring B, de plaats van elk gewricht, de pinkstomp aan `pinky_01_r`, de busjes E.

Toets: `POSES=bouw,hand_open,hand_greep,hand_vuist,hand_hangend,duim_alleen python3 tools/bl.py --log logs/v6b_hand/pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 40 --views none` (schoon, `[bot]` 0 fouten) en `DOEL=55 python3 tools/bl.py --log logs/v6b_hand/pols.log --extra tools/pols_ruimte.py -- --parts 30,40 --views none` (PASS; de onderarm wordt tegelijk aangepast en maakt de polskom groter: lukt of faalt de run door je buur, probeer het later één keer opnieuw en meld het).

Meld ook: de verhouding knokkel tot schacht per kootje, de lengte van elke vinger van eerste knokkel tot top (voor en na), en de kleinste afstand tussen twee vingers in de vuist.
