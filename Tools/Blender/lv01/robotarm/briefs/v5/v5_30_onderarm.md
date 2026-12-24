# Opdracht v5: 30_onderarm

Bestand: `parts/30_onderarm.py`. Bot: `lowerarm_r`. Beeld: de onderarm in `views/sheet_arm_zij.png` en `views/sheet_hand.png`.

Wat de jury zag: "zeven bijna gelijke ringen op gelijke afstand", "alles ligt recht op één as", "geen enkel stuk is krom". De bovenarm wordt in deze ronde dikker; de onderarm blijft zo slank als hij is en moet vooral minder regelmatig worden.

Gewijzigd (maten in `parts.json`, items van `30_onderarm`):
- **klem_3**: een slangklem met wormschroef in plaats van de geklonken band: dun bandstaal van 9 mm breed en 1,8 mm dik met sleufjes naast het slot, een huisje met een wormschroef op hoek 65, en een staart van de band die uitsteekt. Ze staat 9 graden scheef. Geen oor en geen klinknagels meer. De drie bruggetjes naar de dunne stangen blijven.
- **klem_2**: de buitenwand is gehamerd (vlakjes van 6 tot 10 mm) en één rand is omgeslagen. Maat, plaats en klinknagels blijven exact, en geen punt mag verder naar voren (-Y) komen dan nu: de marge bij 125 graden buiging is 1,6 mm.
- **dunne_stangen**: stang 325 krijgt een knik van 3 graden naar buiten.
- Vrij, binnen de envelope en buiten de voorkant (hoek 240 tot 300): één zichtbare reparatie die het silhouet breekt, bijvoorbeeld een spalk van hoekijzer die met ijzerdraad tegen een zijstang gebonden is. Zeg wat je koos.

Ongewijzigd, laat staan: tong, tonghals, hoofdbuis, zijstangen, polsklem A, polsstangen, polsas, polsklem B, polskegel, polskom, alle kabelbussen.

Toets: `python3 tools/bl.py --log logs/v5_30_pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 10,20,30,40 --views none` en de pols met `DOEL=55 python3 tools/bl.py --log logs/v5_30_pols.log --extra tools/pols_ruimte.py -- --parts 30,40 --views none`. De buren worden tegelijk herbouwd; lukt een run niet op hun code, probeer het later één keer opnieuw en meld het anders.

Kijk in de views `buiten` en `voor`: zie je op de onderarm drie verschillende klemmen (klem 2 gehamerd, klem 3 een slangklem, de polsringen), staat klem 3 zichtbaar scheef, en breekt de reparatie de rechte lijn?
