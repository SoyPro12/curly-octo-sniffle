# Opdracht v4: 40_hand

Bestand: `parts/40_hand.py`. Botten: `hand_r` en de vingerbotten. Beeld: `views/sheet_hand.png`, en de hand onderaan `views/sheet_arm_voor.png`.

Wat de jury zag: "een haak, geen knokige hand", "vierkante blokjes, even dik als de polsbuis", "vingers zijn niet te tellen", "verbrokkelde vingertoppen". Wat de sheet toont: dunne ronde stangen met een ringetje aan elk eind, tonvormige knokkels die duidelijk dikker zijn dan de stangen en een schroefkop op de kopse kant hebben, bolle vingertoppen, en vingers die uit een geklonken ring met vierkante gaten waaieren.

Nieuw of gewijzigd (alle maten in `parts.json`, items en `beweging.vingers.regel`):
- **kootjes**: lip r 0.0064 (z -0.0032 tot 0.0032), ronde hals r 0.0032 tot x 0.0075, ronde schacht r 0.0038 tot lengte - 0.0080 met een ringetje r 0.0048 op elk eind, een ronde kraag r 0.0050 en daaruit twee wangen r 0.0068 (z 0.0038 tot 0.0064) als ronde lepels, pen r 0.0022, schroefkop. Geen rechthoekige armen en geen platte hals meer. De wangen staan om de scharnieras van het volgende bot, zoals in v3.
- **topkootje**: de schacht versmalt naar r 0.0032 en eindigt in een bol r 0.0046, met een rubber dop op de palmkant. Eén gesloten, schone vorm.
- **duim**: zwaarder, maten in het item (schacht r 0.0046, wangen r 0.0078, top r 0.0054).
- **middenhandstangen**: r 0.0036, stoppen 0.0080 voor de knokkel, met dezelfde kraag en wangen, en per stang een trekdraad r 0.0008 op de handrug.
- **handring** (item `handblok`): een ovale geklonken band met een dwarsplaat met vier vierkante gaten, binnen de doos van het oude blok. De busjes van de polsdraden E blijven op hun plaats.
- **duimsteun**: kleinere wangen (r 0.0078 op z 0.0042 tot 0.0072). De strip zelf blijft exact zoals ze is.
- **pinkstomp**: schacht r 0.0038.
- **verschillen** tussen de vingers: de vier vaste uit het item, en wat je er zelf bij bedenkt binnen de maten.

Ongewijzigd, laat staan: polskogel, polssteel, de strip van de duimsteun, de plaats van elk gewricht (de botten), de busjes E. Binnen 0.022 van het polsgewricht alleen de kogel en de steel. De ruimte van de pols (55 graden kantelen) hangt aan de handring en de duimsteun: maak daar niets groter dan v3.

Toets: `POSES=bouw,hand_open,hand_greep,hand_vuist,duim_alleen python3 tools/bl.py --log logs/v4_hand_pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 40 --views none`, en de pols met `DOEL=55 python3 tools/bl.py --log logs/v4_pols_hand.log --extra tools/pols_ruimte.py -- --parts 30,40 --views none` (de onderarm wordt tegelijk herbouwd; lukt de run niet, meld dat). De standen moeten schoon blijven.

Kijk naar je preview in de views `hand` en `handrug` en tel: zie je duim, drie vingers en een stomp, elk met drie tonnetjes en stangen ertussen? Lees je bij elk kootje een stang die dunner is dan haar knokkels? Zo niet, herstel de vorm voor je detail toevoegt.

Meld ook: per vinger de zichtbare schachtlengte van elk kootje, de kleinste afstand tussen wangen van buurvingers in de vuist, en hoe ver de duim nu schoon kan met de vingers in de vuist.
