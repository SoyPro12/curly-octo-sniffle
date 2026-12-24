# Opdracht v6: 40_hand

Bestand: `parts/40_hand.py`. Botten: `hand_r` en de vingerbotten. Beelden: `views/sheet_hand.png` (het belangrijkste) en de hand onderaan `views/sheet_arm_zij.png` en `views/sheet_arm_voor.png`. Grijs model: de functie `hand()` in `parts/90_blockout.py`, beeld `previews/blockout_v6/hand_naast.jpg`.

Wat de sheet toont en wij misten: **er is geen handpalm en geen handrug.** De pols bestaat uit twee brede geklonken ringen; uit de tweede ring komen de vingers rechtstreeks, als lange gelede staven met dikke knokkels. Wij hadden een handblok met een rugplaat ("een doos van sleufplaten" zei de jury) en daarvoor "een hark".

Vervalt (haal uit je bestand): `handblok`, `rugplaat` met haar vensters en dwarsbanden, `duimkap`, `middenhandstangen`.

Nieuw (maten in `parts.json`, items van `40_hand`, en in `MATEN`):
- **polsring_B** (aan `hand_r`): handsegment x 0.012 tot 0.032, r 0.018 tot 0.022, midden op y -0.004, z -0.002. Breed, dik, geklonken, met een dwarsplaat op het vlak naar de vingers en een hoekig gat zoals op het handdetail van de sheet. De polssteel zit in die plaat.
- **eerste_vingerleden** (vier, aan `hand_r`): van een knokkelschijf (r 0.0065) tegen de dwarsplaat van ring B naar de eerste knokkel van Manny. Ze bewegen niet, maar moeten lezen als het eerste lid van elke vinger: dezelfde schacht (r 0.0044) en dezelfde knokkel als de kootjes. De wangen en de pen aan het eind blijven zoals bij de middenhandstangen van v5, zodat de kootjes blijven passen.
- **duimsteun**: de strip vertrekt nu van de rand van ring B. De wangen bij het duimgewricht blijven waar ze zijn.
- **pinkstomp**: blijft aan `pinky_01_r` hangen (elk bot moet iets dragen). Het eerste lid van de pink gaat van ring B naar de pinkknokkel; daar zit het korte, afgebroken stompje zoals in v5. Op de sheet zit naast de pols een bol: geef het eerste lid van de pink een grotere knokkel bij de ring (r 0.008).
- Een trekdraad langs elk eerste lid, een ringetje of draadwikkel op twee ervan, de draadbusjes E op ring B.

Ongewijzigd, laat staan: `polskogel`, `polssteel`, alle `kootjes` (schacht, lip, hals, kraag, wangen, pen, gesloten top), de duim, de plaats van elk gewricht. Binnen 0.022 van het polsgewricht alleen de kogel en de steel.

Wat je niet kunt halen en dus niet moet proberen: op de sheet ligt de eerste knokkelrij 31 tot 35 mm dichter bij de pols dan Manny's skelet toelaat. Het eerste lid is daarom lang. Maak het een overtuigend vingerlid en geen stang.

Grenzen die je moet houden:
- Pols: `DOEL=55 python3 tools/bl.py --log logs/v6_pols_hand.log --extra tools/pols_ruimte.py -- --parts 30,40 --views none` moet PASS geven (de onderarm wordt tegelijk herbouwd; lukt de run niet, probeer het later één keer opnieuw). Op het grijze model: 57.2 graden, het krapst tussen kabel F en de pinkknokkel, 3.8 mm tussen de ringen bij 55 graden kantelen en 2.2 mm tussen ring A en de duim. Ring B mag niet groter dan r 0.022 en niet dichter bij het gewricht dan x 0.012; koppen op de rand naar de pols gaan van de marge af.
- Vingers: `POSES=bouw,hand_open,hand_greep,hand_vuist,hand_hangend,duim_alleen python3 tools/bl.py --log logs/v6_hand_pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 40 --views none` moet schoon blijven, en `[bot]` zonder fouten.

Kijk daarna naar `previews/v6_hand/hand_naast.jpg` en vraag je af wat iemand ziet die de arm niet kent: vingers die uit een ring komen, zoals links? Of een ring met een hark eraan? Zo niet, herstel de vorm (dikte en knokkels van de eerste leden, hoe dicht ze bij elkaar vertrekken) voor je detail toevoegt.

Meld ook: de hoek tot waar de pols schoon blijft, de kleinste afstand tussen twee eerste leden en tussen een eerste lid en de duim in de vuist, en de breedte van de hand op de knokkelrij naast de sheet.
