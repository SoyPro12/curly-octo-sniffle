# Opdracht v5: 20_bovenarm

Bestand: `parts/20_bovenarm.py`. Bot: `upperarm_r`. Beeld: `views/sheet_schouder.png` en de bovenarm in `views/sheet_arm_zij.png`.

Wat de jury zag: "de bovenarm is dunner dan de onderarm", "zeven bijna gelijke ringen op gelijke afstand", "alles ligt recht op één as". Wat de sheet toont: drie dikke buizen die de klemmen bijna vullen, zodat de bovenarm het zwaarste stuk van de arm is, en klemmen die elk anders zijn.

Gewijzigd (alle maten in `parts.json`, items van `20_bovenarm`):
- **buis_A, buis_B, buis_C**: dikker en op een nieuwe plaats (r 0.011, 0.0105, 0.0095; assen in het item). Hulzen en wartel groeien mee. De bundel is nu 46 mm breed van buiten gezien, met een spleet van 3,5 mm tussen A en B waar je doorheen kijkt. Nieuw: een deuk in A die je in de omtrek ziet, een opgelaste lap op B.
- **klem_0**: een tweedelige klem met flenzen en bouten in plaats van de geklonken band, groter (r 0.028 tot 0.0325 om [0.007, 0.0005]), 14 mm breed, 8 graden scheef. De band is om de twee dunne stangen heen geklopt. De bus van kabel A verhuist mee naar [0.106, 0.0, -0.0312].
- **dunne_stangen**: stang 250 krijgt een knik van 3 graden.
- **kraag**: drie grotere gaten op de nieuwe plaatsen met een lasrups rond elke buis, en zeven bouten met één leeg gat.
- **vork**: het brugblok loopt van Y -0.0175 tot 0.030; de herstelplaat verhuist mee naar het nieuwe achtervlak. De platen blijven zoals ze zijn.
- **klem_1**: alleen de drie gaten van de zadelplaat. Maat, plaats en klinknagels van de klem blijven exact: de marge bij 125 graden buiging hangt eraan.
- **lamp**: laat `gloei()` staan zoals ze is. De lead heeft de sterkte en de kleur nagemeten onder AgX.

Ongewijzigd, laat staan: kogelpan, kooi, lampplaat, kooimechaniek, klem 1 (buitenmaat), de platen van de vork, pen, naafschijf, penmoer, bus_B_eind.

Reken na en meld: de lucht tussen de buizen onderling, tussen elke buis en de boring van klem 1, tussen stang 250 en buis A (ook bij de huls en de spanner), en het voorste punt (-Y) van elk gewijzigd onderdeel tegenover de buigkantregel (`beweging.elleboog.regel`).

Toets: `python3 tools/bl.py --log logs/v5_20_pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 10,20,30 --views none`. De standen moeten schoon blijven tot 125 graden buiging; `elleboog_145` mag botsen.

Kijk in de views `buiten` en `voor`: lees je drie dikke buizen met lucht ertussen, en is de bovenarm nu zwaarder dan de onderarm? Staat klem 0 zichtbaar scheef? Zo niet, herstel dat voor je detail toevoegt.
