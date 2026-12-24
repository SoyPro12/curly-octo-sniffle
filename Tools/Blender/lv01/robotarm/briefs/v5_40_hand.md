# Opdracht v5: 40_hand

Bestand: `parts/40_hand.py`. Botten: `hand_r` en de vingerbotten. Beeld: `views/sheet_hand.png`, en de hand onderaan `views/sheet_arm_voor.png`. Ons beeld van ronde 2: `previews/keur/ronde2/hand.png`.

Wat de jury zag: "een hark zonder handpalm", "dunne draden die uit een ringetje waaieren", "open, holle vingertoppen", "de duim is een losse lange tak". Wat de sheet toont: vingers die dicht bij elkaar uit een zwaar stuk komen, met kootjes die duidelijk dikker zijn dan een draad, en gesloten, afgeronde toppen.

Nieuw of gewijzigd (maten in `parts.json`, items van `40_hand`):
- **rugplaat** (nieuw, aan `hand_r`): een plaat van 2 mm op de rugkant van de vier middenhandstangen, van de handring tot 10 mm voor de knokkels, met twee of drie ongelijke vensters en een ingescheurde rand. Twee dwarsbanden lopen om de stangen heen en zijn op de plaat geklonken; aan de palmkant zie je alleen die twee banden.
- **duimkap** (nieuw, aan `hand_r`): een gebogen plaatje van de rand van de rugplaat naar het eerste duimgewricht, over de strip van de duimsteun. De strip zelf blijft exact zoals ze is.
- **kootjes**: schacht r 0.0044 (was 0.0038). Lip, hals, kraag, wangen en pen blijven.
- **topkootje** (`topkootje_v5` in het item): een gesloten top als een vingerhoed, r 0.0050 over de laatste 12 mm met een halve bol als eind. Eén gesloten vorm, zonder gat.
- **pinkstomp**: schacht r 0.0044.
- De trekdraden van de middenhandstangen lopen nu over of door de rugplaat (door een oogje of onder een dwarsband): kies wat klopt en zeg het.

Ongewijzigd, laat staan: polskogel, polssteel, handring (`handblok`), de strip en de wangen van de duimsteun, de middenhandstangen zelf, de plaats van elk gewricht, de busjes E. Binnen 0.022 van het polsgewricht alleen de kogel en de steel.

Toets: `POSES=bouw,hand_open,hand_greep,hand_vuist,hand_hangend,duim_alleen python3 tools/bl.py --log logs/v5_hand_pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 40 --views none`, en de pols met `DOEL=55 python3 tools/bl.py --log logs/v5_pols_hand.log --extra tools/pols_ruimte.py -- --parts 30,40 --views none` (de onderarm wordt tegelijk herbouwd; lukt de run niet, probeer het later één keer opnieuw). De standen moeten schoon blijven en de pols moet PASS geven op 55 graden. Past de dikkere schacht niet in de vuist, maak ze dan zo dik als nog schoon blijft en meld het getal.

Kijk in de views `hand` en `handrug` en vraag je af wat iemand ziet die de arm niet kent: een hand met een rug, of nog altijd een hark? Zo niet, herstel de vorm voor je detail toevoegt.

Meld ook: de maat van de rugplaat, hoeveel procent de vensters innemen, de kleinste afstand tussen de rugplaat en een eerste kootje bij 90 graden buiging, en de hoek tot waar de pols schoon blijft.
