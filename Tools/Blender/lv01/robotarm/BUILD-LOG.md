# Bouwlog robotarm LV 01

Methode: blender-by-parts (github.com/cth9191/blender-to-web, MIT, zie `LICENSE-blender-by-parts`). De map `farm/` voor gehuurde videokaarten is weggelaten: alles draait op de processor van de cloudsessie met de bpy-module 5.3.1. Eigen toevoegingen: `armkit.py`, `kaders.json`, `tools/kaders_uit_manny.py`, `tools/romp_uit_manny.py`, `tools/bot_check.py`, `tools/pose_check.py`, `parts/06_romp.py`, `parts/07_botten.py`, en `[pose]` en `[bot]` in de regels die `tools/bl.py` toont.

## 23 dec 2026

- 19:53 UTC: Jonas zegt "do it" op het voorstel om de methode te gebruiken voor de robotarm en de blinde keuring over te nemen voor het hoofd.
- 19:58: scripts en install.py nagelezen; proefvoorwerp (baken) gebouwd, gerenderd en gecontroleerd op Blender 5.3.1.
- 20:05: `kaders.json` uit Manny's skelet. Controle: de keten van 23 botten geeft Manny's rustpose terug op 0,0 mm.
- 20:10: `parts.json` v1 (vijf delen, 50 onderdelen). `envelope_check`: 0 problemen, 7 paren delen ruimte (met opzet: gewrichten en kabels).
- 20:14: verse inspecteur gestart op `parts.json`. `RULES.md`, `SCORE.md` en de vijf opdrachten geschreven.
- 20:47: verslag van de inspecteur (`review/parts-check-v1.md`): FIX FIRST, 20 bevindingen en 13 ontbrekende getallen. De gewrichten zelf klopten. Fout waren: de hoofdbuis die de kraag niet raakte, twee klemmen die om de bundel zweefden, de duim die in greep en vuist door de vingers ging, middenhandstangen door de lip van het eerste kootje, wangen van buurvingers die elkaar raakten, een schouderregel die vijf items niet volgden, en bussen die voor twee derde in het metaal zaten.
- 20:58: `parts.json` v2 met zijn getallen (v1 staat in `review/parts-v1.json`). Zelf toegevoegd waar hij een getal miste: de lip en de klinknagels van de klemmen, de dwarsbanden en de kroonplaat van de kooi, de opbouw van de lamp, de ringen van de naafschijf, de armen en schroefkoppen van de kootjes, tussenpunten en lengtes van de kabels. `envelope_check`: 0 problemen. De vingerstanden in `tools/pose_check.py` zijn gelijkgetrokken met het maatbestand, en het script ziet nu ook een deel dat helemaal binnen een deel van een ander bot ligt (getest met een proefscène). De opdrachten en `RULES.md` zijn bijgewerkt.
- 21:00: tweede verse inspecteur op v2 (verslag komt in `review/parts-check.md`), en tegelijk de vijf bouwers gestart. Komt de inspecteur nog met getallen, dan krijgen de bouwers die als correctie.

## 23 dec, 22:55: bouwer 40 (hand) klaar

- `parts/40_hand.py`: 20 objecten, 192.808 driehoeken, binnen de envelope. 12 kootjes, 4 middenhandstangen, 13 scharnieren met pen, 1 stomp.
- `logs/40_r4.log`, met 10, 20, 30 en 40 samen: `[bot] 157 objecten, 0 fouten` en `[pose] totaal: 0 botparen door elkaar in 0 standen` over 20 standen. Boven de grens botst het waar `parts.json` het voorspelt (elleboog 145, vuist met duim, vingers 80).
- Bekeken: `previews/40/r4/hand.png` en `binnen.png`. De hand leest als gebouwd gereedschap, elk kootje heeft een eigen detail.
- Voor de lead: `roest_staal` is in de hand donkerder en fijner dan op de onderarm (eigen varianten `40_*`). Gelijktrekken na de andere bouwers. De scharniertrommels hebben allemaal hetzelfde profiel. Polsdraden E in de busjes zijn nog niet met `50_kabels` samen bekeken.

## 23 dec, 23:00: bouwer 10 (schouderbasis) klaar

- `parts/10_schouderbasis.py`: 23 objecten, 127.120 driehoeken, binnen de envelope. 8 flensbouten, 18 en 12 tanden, 4 bussen, 3 klinknagelstroken, 1 tophaak: gelijk aan `parts.json`.
- `[bot]` 0 fouten; `[pose]` met de toenmalige 20 erbij: alle standen schoon. `assembly_check` met 10 en 20: geen overlap, kogel raakt pan (0,5 mm).
- Voor de lead: eigen materiaalvarianten `10_*` (zelfde opmerking als bij de hand: gelijktrekken). Leren rand komt ongeveer 2 mm voorbij 0.105 langs c. De afgebroken tand en de lip onder de D-ring vallen in de beelden nauwelijks op.

## 23 dec, 23:10: bouwer 50 (kabels) klaar

- `parts/50_kabels.py`: 19 objecten, 132.372 driehoeken, binnen de envelope. Zeven kabels (A, B, C, twee D, twee E), elk in de bussen van de buren, geen snijdt een buur.
- Met 10 tot 50 samen: `[bot] 176 objecten, 0 fouten`, `[pose] totaal: 0 botparen door elkaar in 0 standen`. Kabels over een gewricht doen niet mee in `pose_check`.
- Voor v3 van `parts.json`: A is 0.323 lang en B 0.173 (het bestand zegt 0.30 en 0.16). De vaste punten leggen die lengte op; de lengtes in het bestand gaan naar de gemeten waarde. A komt met zijn wand op één plek 0,5 mm voorbij r 0.108.
- Voor de lead: D en E vallen qua kleur weg tegen de stangen; eigen materiaalvarianten `50_*`. `tools/bl.py` laat wachtende runs niet op volgorde voor.

## 23 dec, 23:20: bouwer 20 (bovenarm) klaar

- `parts/20_bovenarm.py`: 55 objecten, 163.288 driehoeken, binnen de envelope (r_max 0.0718 tegen 0.08). Aantallen gelijk aan `parts.json`; 12 kruisingen in de kooi (11 klinknagels, 1 zeskantbout).
- `[bot]` 157 objecten, 0 fouten (10, 20, 30, 40). `[pose]`: alle 20 standen schoon, ook elleboog 125. Geen spelingen in mm gemeten.
- Kooi tot het gewricht: r 0.0535 tot 0.0622, dus 0,5 mm onder en 0,2 mm boven de regel (lasrupsen en lagen tegen samenvallende vlakken). Voor v3: regel verruimen tot 0.0535–0.0625 of de lasrupsen terugnemen.
- Voor de lead: de lens gebruikt `lamp_oranje` maar past dat GEDEELDE materiaal tijdens de bouw aan (sterkte 22% en 9%). Het schijnsel rond de lamp is nagemaakte emissie op het metaal, geen licht: bij de export naar Unreal vervangen door een echte lichtbron. Messing van deel 30 is geler dan dat van deel 20. Vork en brugblok zijn kaal.

## 23 dec, 23:30: bouwer 30 (onderarm) klaar

- `parts/30_onderarm.py`: 59 objecten, 239.112 driehoeken, binnen de envelope. Aantallen gelijk aan `parts.json`. Buigkantregel: 0 punten erover.
- `logs/30_pose.log` (20, 30, 40): alle 20 standen schoon. `logs/30_samen.log` (20 tot 50): 0 zwevend, 0 overlap; speling naar 20 is 0,3 mm (pen), naar 40 0,5 mm (kogel). 30 x 50: 1074 driehoekparen op 5 plaatsen, door het script "verwacht" genoemd, niet per paar nagekeken.
- Voor de lead: lasrupsen op de tong lezen als bolletjes, de polskom is kaal, de messing hulzen zijn schoner dan de rest.

## 23 dec, 23:45: tweede inspecteur en eerste volledige samenbouw

- Tweede inspecteur op `parts.json` v2: FIX FIRST, negen bevindingen (`review/parts-check.md`). De bouwers hadden er vier al zelf opgelost in hun deel: boring in elke lip (r 0.0029), een dwarsblok aan het eind van de middenhandstangen, een ruggetje voor de bovenste duimwang, lagen in de kooi. Open voor v3 van het maatbestand: bevinding 2 (kooi: tekst "open" tegen stroken van 12 mm), 5 (voetcirkel klein tandwiel), 6 (voeten van bussen), 7 (pols), 8 en 9 (tekst en ontbrekende getallen).
- Samenbouw van 10 tot 50 (`logs/lead_assembly.log`): 221 objecten, 929.850 driehoeken. `[check] sections 5; outside envelope 0; overlaps between unattached sections 0; open attachments 0; floating objects 0`.
- `logs/lead_pose.log`: `[bot]` 0 fouten; `[pose] totaal: 0 botparen door elkaar in 0 standen` over de 20 standen.
- Nieuw in `tools/pose_check.py`: twaalf samengestelde standen ter informatie, en `POLS_RASTER=1` (kantelen in 12 richtingen maal 5 rollen). Uitkomst (`logs/lead_polsraster.log`): de pols is schoon tot 40 graden kantelen in elke richting bij elke rol van -60 tot 60. Bij 50 graden botst de duimsteun met polsklem B in 7 van de 60 cellen, waaronder buigen 50 met rol -60. Dat is bevinding 7 van de inspecteur, nu op de echte delen bevestigd.
- Beelden van de hele arm: `previews/lead/r1/` (buiten, voor, achter, schouder, elleboog, hand).

## 23 dec, avond: materialen op elkaar afgestemd (lead)

De tijden bij de ingangen van 23:10 tot 23:45 hierboven zijn geschat en lopen voor; deze ingang en de volgende zijn van dezelfde avond.


- De vijf bouwers maakten elk hun eigen roest. De basiskleuren lagen dicht bij elkaar, metaalwaarde en ruwheid niet: zware roest had in de hand metaal 0,90 en in de onderarm 0,29.
- `tools/kleur_meting.py` meet per materiaal de gemiddelde basiskleur, metaalwaarde en ruwheid zoals ze op het oppervlak staan (vier aanzichten, `afwerking_meting.json`). `parts/70_afwerking.py` vermenigvuldigt die drie waarden per materiaal naar zes doelen en zet de belichting van de studio op -1,3 stop: de studio van de kit belichtte doffe roest ruim twee stops te fel, zodat ze roze werd.
- `[report] 70_afwerking: 27 materialen bijgesteld naar 6 doelen; begrensd: 40_roest_zwaar Metallic`. Beelden: `previews/lead/r3/`.
- Deel 70 bouwt geen objecten en draait als laatste. Een bouwer die een materiaal wijzigt, draait daarna `kleur_meting.py` opnieuw.

## 23 dec, 23:35: de pols, en `parts.json` v3 (lead)

- Polsraster 2 (`logs/lead_polsraster2.log`): eerste botsing bij 44 graden kantelen, dus schoon tot 42. De duimsteun van de hand kwam tegen de voorste buitenhoek van polsklem B en tegen de busjes E op het voorvlak.
- Nieuw: `tools/pols_ruimte.py`. De hand draait om het polsgewricht, dus een punt van de hand blijft op dezelfde afstand van het gewricht. Het script meet per schil van 1 mm de kleinste hoek tussen hand en onderarm. Voor de wijziging: `[check] pols: schoon tot minstens 39.0 graden`, krapst tussen `bus_E_134` en de duimsteun op 28 mm.
- Wijziging in v3 (`review/parts-v2.json` is de vorige): polsklem B is 10 mm breed in plaats van 20 (X 0.512 tot 0.522), ervoor zit een kegel (`polskegel`, r 0.0250 naar 0.0170) tot aan de kom, en de busjes E liggen op de buitenwand van de klem. De klinknagels van klem B zijn kleiner en staan op 52 + 60k, tussen de busjes door. De lasrups van de kom ligt in de hoek tussen de hals van de kegel en de kom. De polsdraden E vertrekken van de nieuwe busjes en zijn 0.068 lang.
- Na de wijziging:
  - `[check] pols: schoon tot minstens 55.3 graden kantelen in elke richting en bij elke rol; krapst op 37 mm tussen las_kegel_klem en 40_duimsteun; doel 55 PASS`
  - Polsraster (`logs/lead_polsraster3.log`): 50, 54 en 56 graden schoon in alle 60 cellen; bij 58 graden botst het in 2 cellen.
  - `[check] sections 5; outside envelope 0; overlaps between unattached sections 0; open attachments 0; floating objects 0`
  - `[bot] 180 objecten, 0 fouten`
  - `[pose] totaal: 0 botparen door elkaar in 0 standen`; ook de twaalf samengestelde standen zijn nu schoon, waaronder `pols_buig50_rol-60`.
- In v3 staan ook de gebouwde lengtes van kabel A (0.323) en B (0.173). Nog open uit de tweede keuring van het maatbestand: bevinding 2 (tekst over de open kooi), 5 (voetcirkel klein tandwiel), 6 (voeten van bussen), 8 en 9 (tekst tegen getal, ontbrekende getallen).
- Beelden: `previews/lead/v3/` (hand, handrug, buiten).

## 24 dec, 00:15: blinde keuring ronde 1, en `parts.json` v4 (lead)

- Beelden voor de keuring: `tools/keur_beelden.py` rendert schouder, hand, arm opzij en arm van voren in de stand en de uitsnede van de karaktersheet (`previews/keur/`). De bladen (`tools/blind_sheet.py`) staan lokaal in `review/blind/ronde1/` en niet in de repo, omdat ze Jonas' referentiebeelden bevatten.
- Twee verse juryleden, los van elkaar: beide "een stap verschil", sheet 8 en onze 5, en beide wijzen de sheet aan als het werk van de vakman (85 en 93 procent). **Niet geslaagd.** Rapporten en uitslag: `review/keuring-ronde1-jury1.md`, `-jury2.md`, `-uitslag.md`.
- Zelfde drie punten bij beiden: (1) elk armdeel is één dikke koker in plaats van een bundel buizen met lucht ertussen, en de arm versmalt niet; (2) de hand is een haak van vierkante blokjes; (3) de kooi is klein en dicht, het lampje groot en schoon. Daarbij één egale laag roest en drie van de vier beelden te donker. Bouw scoort gelijk met de sheet (6 tegen 6 en 7).
- Les: alle controles van controle A waren groen en de arm faalde toch. De maten in `parts.json` v1 tot v3 kwamen uit het skelet en uit de botsingsregels, niet uit de verhoudingen van de sheet: een hoofdbuis van 33 mm in een bundel van 70 mm leest als een koker, wat je er ook omheen zet. Voortaan eerst een beeld van de hele arm naast de sheet, voor het detail.
- `parts.json` v4 (v3 in `review/parts-v3.json`). Bovenarm: drie ongelijke buizen (r 0.012, 0.009 en 0.0075 met een stap naar 0.0048) met 2.7 tot 7.8 mm lucht ertussen, een scheve klem 0, een dichte kraag van 16 mm; kooi in de schil r 0.062 tot 0.069 met vijf ongelijke stroken, één dwarsband, een vlakke lampplaat en een lamp van half de maat (lens r 0.0062), en een tandwiel binnen de kooi. Onderarm: draagbuis r 0.0095, zijstangen die van r 0.0235 naar 0.0190 toelopen, drie dunne stangen, een scheve klem 3, een losse kabel F. Hand: schacht r 0.0038 met ringetjes, tonvormige knokkels r 0.0068, bolle toppen, een ovale handring, trekdraden. Niet gewijzigd: alle gewrichten, vork en tong, klem 1 en 2, de pols van polsklem A tot de kom, de strip van de duimsteun.
- De regel van de schouder is herschreven: de kooi overlapt nu in straal met flens, kom en tophaak van de romp en blijft er alleen door de hoek van weg (geschat 15 mm na 60 graden zwaaien). `pose_check` moet dat na de bouw bevestigen.
- Opdrachten voor de tweede ronde in `briefs/v4_*.md` (die van de eerste ronde in `briefs/v3/`). Vier Opus-bouwers: bovenarm, onderarm, hand, en kabels met afwerking. Een verse inspecteur rekent v4 na (`review/parts-check-v4.md`).
- `tools/naar_manny.py` proefgedraaid op v3: `[check] naar Manny: 180 objecten, waarvan 6 kabels over een gewricht; 0 zonder bot overgeslagen`. Het script werkt; de overdracht zelf wacht op v4.

## 24 dec, 01:00: v4 gebouwd, controles op het geheel (lead)

- Vier Opus-bouwers bouwden `20_bovenarm`, `30_onderarm`, `40_hand` en `50_kabels` met `70_afwerking` volgens `briefs/v4_*.md`. De keuring van het maatbestand (`review/parts-check-v4.md`) is vooraf verwerkt.
- Controles op het geheel (`logs/v4_geheel.log`, delen 06, 10, 20, 30, 40, 50, 70):
  - `[check] sections 5; outside envelope 0; overlaps between unattached sections 0; open attachments 0; floating objects 0`
  - `[bot] 232 objecten, 0 fouten`
  - `[pose] rasters: 0 cellen met botten door elkaar` en `[pose] totaal: 0 botparen door elkaar in 0 standen`
  - `[check] pols: schoon tot minstens 61.0 graden kantelen in elke richting en bij elke rol; krapst op 37 mm tussen las_kegel_klem en 40_duimsteun; doel 55 PASS`
- `pose_check` draait het pols- en het schouderraster nu standaard mee (`RASTERS=0` slaat ze over).
- De bundel van de bovenarm las in het eerste beeld als één buis: B en C stonden achter de dikke buis A. Assen en stralen in `parts.json` aangepast (lucht A tot B 4,6 mm, A tot C 5,5, B tot C 13,3) en de bovenarm opnieuw gebouwd. Daarna opnieuw schoon (`logs/v5_keur.log`).
- Afwijkingen van `parts.json` die de bouwer van de bovenarm meldde en die blijven staan: de dwarsband ligt op 37 tot 50 graden van de plaatas in plaats van 36, de gaten in de kraag zijn niet uitgeboord, het tandwiel hangt aan een beugel op hoek 156.

## 24 dec, 03:35: blinde keuring ronde 2, en het lampje (lead)

- Bladen ronde 2 lokaal in `review/blind/ronde2/` (staande en liggende beelden apart gezet, zodat geen beeld meer 200 px breed is). Twee nieuwe juryleden.
- **Niet geslaagd, wel dichterbij.** Beide "een stap verschil": onze 6,5 en 6, de sheet 7,5 en 8, vakman de sheet met 65 en 70 procent zekerheid (ronde 1: 5 tegen 8, 85 en 93 procent). Bouw en detail scoren nu gelijk met of boven de sheet; silhouet, materialen en karakter blijven achter. Rapporten: `review/keuring-ronde2-jury1.md`, `-jury2.md`, `-uitslag.md`.
- Drie gedeelde punten: een rechte stapel van bijna gelijke ringen op één as, met een bovenarm die dunner is dan de onderarm; één roest over alles; een hand als een hark zonder handrug.
- Het lampje bleef bleek roze, wat de sterkte ook was. Oorzaak gemeten met een proefvlak: AgX maakt fel oranje bleek. `(1, 0.40, 0)` geeft bij sterkte 0.45 amber, bij 1.0 zalmroze en bij 2.7 bijna wit. De lens gloeit nu op 0.45 in de kern en 0.2 aan de rand, het glas zelf is bijna zwart, en `materials.lamp_oranje.emission_strength` staat op 1.0. De gloed op de plaat ernaast komt in de keuringsbeelden van een lichtje van 0,03 W voor de lens, dat de lens zelf overslaat (`gloed()` in `tools/keur_beelden.py`).
- `HANG` in `keur_beelden.py` buigt de elleboog nu 18 graden in plaats van 12.

## 24 dec, 05:19: v5 gebouwd, blinde keuring ronde 3, en de aanpak verandert (lead)

- `parts.json` v5 (v4 in `review/parts-v4.json`), opdrachten in `briefs/v5_*.md`. Vier Opus-bouwers: bovenarm (dikkere bundel, deuk, lap, tweedelige klem 0 met bulten om de dunne stangen, lasrupsen), onderarm (slangklem met slot, gehamerde klem 2, spalk van geperforeerd hoekijzer), hand (rugplaat met vensters, dwarsbanden, duimkap, vingerhoedtoppen), en kabels met een afwerking per metaalsoort (blank waar iets schuift, vet in de gewrichten, strepen onder bouten).
- Controles op het geheel (`logs/v5_keur_ronde3.log`, delen 06, 10, 20, 30, 40, 50, 70):
  - `[check] sections 5; outside envelope 0; overlaps between unattached sections 0; open attachments 0; floating objects 0`
  - `[bot] 240 objecten, 0 fouten`
  - `[pose] rasters: 0 cellen met botten door elkaar` en `[pose] totaal: 0 botparen door elkaar in 0 standen`
  - De pols is in deze run niet opnieuw gemeten; de bouwers van onderarm en hand maten elk 61,0 graden (doel 55).
- Afwijkingen die blijven staan: naden van klem 0 op 80 en 215 (op 200 sneden de flenzen de bus van kabel A), de stang op 250 knikt 4 mm uit de lijn onder 45 graden, dwarsband 2 van de hand steekt 0,5 mm buiten de doos aan de palmkant, de duimkap eindigt 4 mm voor de duimsteun. Boven de schone grens raken `elleboog_145`, `vuist_met_duim` en `vingers_80`.
- Door de lead bijgesteld na het eerste beeld: de elleboogtong was helemaal zilver (de blanke zone is een straal, geen strook), blank metaal 22 procent donkerder en ruwer (0.36), en het lichtje voor de lens van 0,03 W naar 0,007 W omdat het de hele lampplaat zalmroze kleurde.
- **Blinde keuring ronde 3: niet geslaagd en niet vooruit.** Beide juryleden "een stap verschil", de onze 6, de sheet 8, 85 en 80 procent zeker (ronde 2: 6,5 en 6 tegen 7,5 en 8, 65 en 70 procent). Silhouet 6 tegen 9, karakter 6 tegen 8 en 9. Rapporten: `review/keuring-ronde3-jury1.md`, `-jury2.md`, `-uitslag.md`.
- Les: drie rondes lang stond hetzelfde punt bovenaan (een gedraaide kolom van trommels), en drie rondes lang kwamen er onderdelen bij op dezelfde opbouw. Ronde 2 vroeg een handrug als plaat, ronde 3 noemt die plaat een doos. Woorden van juryleden volgen levert geen silhouet op. De scores staan twee rondes stil, dus verandert de aanpak: eerst de omtrek van de sheet meten en met een grijs model halen, dan pas detail. Zie de uitslag.

## 24 dec, 07:00: grijs silhouetmodel, parts.json v6, drie delen herbouwd (lead)

- De sheet is zelf gemeten (`briefs/v6_silhouet.md`). Een Opus-bouwer maakte een grijs model dat alleen de omtrek haalt (`parts/90_blockout.py`, verslag `review/silhouet-v6.md`). Hij vond de stand van de sheet door Manny's skelet op de uitsneden te leggen: bovenarm (11, -19, -23), elleboog 25 graden, hand open. Schaal 0,597 mm/px in zij en 0,654 in voor; mijn 0,62 was te grof.
- Wat het skelet wint van de sheet: de kast moet om de kogel (r 34) en is daardoor 82 bij 74 waar drie aanzichten van de sheet eerder 55 bij 51 geven; band 1 staat 15 tot 23 mm hoger en band 2 23 tot 25 mm lager dan op de sheet (vork en buigkantregel); de eerste knokkelrij ligt 31 tot 35 mm lager (Manny's middenhand).
- Twee beslissingen van de lead: de pinkstomp blijft aan `pinky_01_r` (elk bot draagt iets), en de envelope van de onderarm is ruimer (r_max 0.058).
- `parts.json` v6 volgt de tabel `MATEN` van het grijze model; v5 staat in `review/parts-v5.json`, de opdrachten van v5 in `briefs/v5/`.
- `tools/keur_beelden.py` gebruikt nu de stand en de camera's van het grijze model. Kabels over een gewricht buigen mee (`huid()`), de gloed staat op de nieuwe lampplaats, de romp is donker en warm zoals de kleren op de sheet. `tools/blockout_beelden.py` legt met `VERGELIJK=<naam>` elk deel naast en over de sheet.
- Drie Opus-bouwers herbouwden 20, 30 en 40 tegelijk (commit `9d711fa`). Per deel gemeld: 0 botsingen in alle standen en rasters, `[bot]` 0 fouten, pols PASS op 59,0 graden (krapst 2,1 mm tussen polsring A en de duimsteun), elleboog 8,5 mm tussen band 1 en band 2 bij 125 graden, kast 4,2 mm tot de kogel en 2,9 mm tot de romp.
- Afwijkingen die ik laat staan: het basisraam is 3,6 (zij) en 7,5 mm (voor) breder dan het grijze model door de uitstekende voorbalk en de boutkoppen; band 2 staat 4,5 graden scheef in plaats van 6 en komt aan de voorkant tot X 0.3708; de onderarmbouwer gebruikte vier herstelrondes in plaats van drie en draaide twee keer per ongeluk de testreeks van de handbouwer (gedeeld scratchpad, geen code gewijzigd). Volgende keer krijgt elke bouwer een eigen werkmap.
- Nog niet gedraaid op het geheel: `assembly_check`, `bot_check`, `pose_check`, `pols_ruimte` met kabels en afwerking. Dat volgt na 50 en 70.

## 24 dec, 09:30: kabels en afwerking v6, keuring 4, herstelronde v6b (lead)

- Een Opus-bouwer paste `50_kabels.py` en `70_afwerking.py` aan de v6-delen aan (commit `9a41af8`). Op het geheel (`logs/v6_keur_ronde4.log`): 0 open bevestigingen, 0 zwevende objecten, 250 objecten zonder botfouten, 0 botparen door elkaar in de standen en rasters, pols schoon tot 58,7 graden (doel 55).
- De lamp kreeg een gele kern en een donkeroranje rand (`gloei()`, `LAMPKERN`): onder AgX verbleekt fel oranje naar roze. Het licht van `arm_zij` staat op 0,70 (`LICHT_PER_BEELD`); de mediaan lag anders op 72 tegen 49 voor de sheet.
- Blinde keuring ronde 4 (`review/keuring-ronde4-uitslag.md`): 7 tegen 8 ("een stap verschil", 80% zeker) en 7 tegen 7,5 ("dezelfde klasse", 65%). Niet geslaagd. Detail, materialen, bouw en karakter zijn gelijk of beter; alleen het silhouet zakt 3 punten onder de sheet (6 tegen 9 en 5,5 tegen 8,5).
- Wat beide juryleden over het silhouet schreven: de schouder is een doos van geperforeerde platen met het lampje op een dichte plaat, de arm een rechte dunne stok waarop de banden wegvallen, de onderarm een kluwen draadjes, de pols snoert in, de hand is een hark.
- Herstelronde v6b (`briefs/v6b/`, commit `e948b4c`), drie Opus-bouwers, elk met een eigen werkmap:
  - Bovenarm: klein paneel in een raam van vier zware strips met open vakken, alle gaatjes weg, lamp 25 graden naar voren gekanteld op een wig, buis C op r 0.0095, band 1 6 dik en 5 van de bundel. Het buitenvlak van de kast is 22% open (was 11%).
  - Onderarm: band 2 en 3 6 dik, 5 van de bundel, zwart gesmeed met grote bouten; tussen de banden alleen nog de drie buizen, de kromme stang en de herstelklem; polskom r 0.019.
  - Hand: kootjes verjongen van r 4,0 naar 3,0, knokkels r 7,2, toppen met een bolletje r 4,2 na een hals; de verhouding knokkel tot schacht gaat van 1,55 naar 1,80 tot 2,40.
  - Per deel gemeld: 0 botsingen in de standen, `[bot]` 0 fouten, pols PASS op 56,3 graden (krapst tussen polskom en ring B), elleboog 6,9 mm tussen band 1 en band 2 bij 125 graden.
- Een proef van de lead die niet werkte: de vingers spreiden in de keuringsstand (8 graden om Y). De scharnieren hebben alleen een Z-as, dus de lip ging door de wangen (380 driehoekparen bij `index_01`). De spreiding staat uit (`SPREID=0,0,0,0`); de vingers krommen nu elk een beetje anders.
- Nog bezig: de hals tussen de elleboog en band 2 (alleen buis 1 van 19 mm tussen twee brede massa's) krijgt een juk, en kabels en afwerking worden aangepast aan v6b (banden donker, pols gevuld met twee dikke leidingen, minder draadjes). Daarna de controles op het geheel en keuring 5.

## 24 dec, 10:45: het juk, keuring 5 en de arm vastgezet (lead)

- De hals tussen de elleboog en band 2 kreeg een juk (`juk_blok`, twee wangen, een kopplaat voor buis 3 en een stomp voor buis 2): de arm is daar nu minstens 45,2 mm breed. Kabels en afwerking zijn aangepast aan v6b (`briefs/v6b/50_70_kabels_afwerking.md`): één draad D, twee dikke polsleidingen E met eigen wartels, banden en jukwangen bijna zwart met blanke randen.
- `keur_beelden.py`: een korte kabel zegt zelf waar ze buigt (`flex_van`, `flex_tot`); anders eindigde een polsleiding naast haar wartel. De lamp leest haar plaats uit `lens_midden` en `lens_as`.
- Op het geheel (`logs/v6b_keur_ronde5.log`, `logs/v6b_pols_ronde5.log`): 0 open bevestigingen, 0 zwevende objecten, 245 objecten zonder botfouten, 0 botparen door elkaar in de standen en rasters, pols schoon tot 56,3 graden (krapst 21 mm tussen polskom en ring B).
- Blinde keuring ronde 5 (`review/keuring-ronde5-uitslag.md`): 6 tegen 8 en 7 tegen 7,5, twee keer "een stap verschil". Niet geslaagd en niet vooruit tegenover ronde 4.
- Wat beide juryleden schreven: de klemringen lezen als blokken, de bovenarm is één dikke glanzende cilinder waar de sheet een bundel van drie gelijke buizen heeft, de hand bestaat uit twaalf dezelfde schijven zonder middenhand, de kooi is een rechthoekig raam vóór de schouder, het lampje is een glanzende kraal, de ribbelslang oogt nieuw. Samengevat door jurylid 1: een net ontwerp met roest erop.
- Een deel daarvan komt uit de opdracht van de lead voor v6b: banden dik en zwart, gaten en klinknagels weg, een glimlijn op de buizen. Opruimen kostte karakter. Klein spul, gaten, scheefheid en vuil in de vorm maken een ding zelfgebouwd.
- Vier rondes (2 tot 5) staat de arm op 6 à 7 tegen 7,5 à 8. Volgens `SCORE.md` verandert dan de aanpak. De arm is vastgezet op v6b (commit `9528fa0`), op keuze van de coördinator terwijl Jonas weg was; een Tripo-arm als basis of een ronde op de drie vormpunten (bundel, hand, kooi) kan later nog. Putten en slijtage horen bij de textures.
- Open voor de rig: kabel A raakt de bovenbalk binnen bus A (26 driehoekparen); de busjes `bus_D_340`, `bus_D_eind_340` en de twee busjes E in ring B staan leeg; `pose_check` toetst kabels over twee botten niet.
- `parts.json` heeft het juk nu als item van de onderarm. Nog te doen: de arm met `tools/naar_manny.py` op Manny zetten.

## 24 dec, 14:30: v7, arm B op het Tripo-lichaam

- Aanleiding: Jonas koos arm A (Tripo) en vroeg om B ook uit te werken. B moest op dit lichaam naast A en de referentie kunnen staan. v6b staat in `review/parts-v6b.json` en in commit `9528fa0`. Alle delen van 10 tot 70 zijn herschreven op een nieuwe vormbibliotheek, `smeed.py`.
- **Schouder**: `tools/romp_uit_tripo.py` haalt de schouder van het lichaam naar de bouwruimte (`refs/romp_tripo.json`, niet in git). Deel 10 maakt er een hoogteveld van en bewaart dat in `ondergrond.json`, zodat het ook zonder lichaam bouwt. Een leren lap met plaatijzer dekt het gat. Om het gewricht liggen drie schillen: naaf binnen r 56,5 mm, kooi tot 80,5, vast werk vanaf 83,5.
- **Dikte**: drie buizen (r 12,5, 11,8 en 11,2) in gegoten klembanden, voor en na de elleboog.
- **Hand**: handblok met rugplaat, dikkere kootjes met gaffel en pen, duim en drie vingers, pink als stomp.
- **Kleur**: materialen opnieuw opgebouwd in `70_afwerking.py`, beoordeeld in `Standard`.
- Breedte in mm (voor/zij), referentie, A, v6b, v7:
  - schouder 92/113, 142/124, 85/121, 118/109
  - midden bovenarm 67/72, 71/81, 47/59, 76/74
  - elleboog 72/76, 59/77, 86/52, 82/48
  - midden onderarm 58/56, 58/66, 43/53, 60/57
  - pols 55/51, 55/62, 43/47, 56/57
- Kleur (sRGB-gemiddelde), referentie, A, v7: schouder 121/93/68, 113/90/72, 122/94/73; buis bovenarm 144/110/83, 120/95/77, 124/94/73; band 1 139/103/72, 145/108/83, 144/117/95.
- Drie verbeterrondes na de eerste versie. Ronde 1: naafplaten, elleboogkap, lichtere metalen; te geel, en de naaf leek een gezicht. Ronde 2: banden over donkere platen, bruiner brons. Ronde 3: elleboogkap verder door, kraagring 1,5 mm verder van de kooi.
- Controles op de laatste versie:
  - `[check] sections 6; outside envelope 0; overlaps between unattached sections 0; open attachments 0; floating objects 0`
  - `[bot] 167 objecten, 0 fouten` (v6b had er 245; klein spul zit nu per bot samen)
  - `[pose] totaal: 0 botparen door elkaar in 0 standen`
  - pols schoon tot 56,0 graden (doel 55)
  - `tools/lichaam_check.py` (nieuw): 8 van 8 standen schoon; vanuit de A-pose omhoog tot 70 graden, vooruit 140, achteruit 90
- `pose_check` telt 9 cellen van het schouderraster niet meer mee, omdat de bovenarm daar in de romp zelf steekt. `LIJF=0` zet dat uit. `schouder_zijwaarts_90` (boven de grens) botst nu; bij v6b was die stand schoon.
- `naar_manny.py` buigt kabels over een gewricht nu mee in de rustpose en schrijft vertexgroepen.
- Nog anders dan de referentie: tussen kooi en grondplaat is van voren de naaf te zien, waar de referentie dicht is; de lap ligt over het hemd; de elleboog is van opzij smal; de hand is korter omdat Manny's botten vastliggen; er blijft een donkere holte in de oksel.
- Open voor de rig: batterijslang en flankstrook hangen star aan `clavicle_r` en horen aan de ribbenkast. Kabels over een gewricht zijn niet op botsing getest. UE-import, skinning en het bakken van textures zijn niet geprobeerd.

## 24 dec, 16:30: v7b, de bevestiging lager

- Aanleiding: Jonas koos arm B en vond één ding fout: de plaat waarmee de arm aan het lichaam vastzit, zit te hoog. In v7 liep de lap als een schild over de schoudertop tot tegen de hals. v7 staat in `review/parts-v7.json` en in git. Alleen `parts/10_schouderbasis.py` en `parts.json` zijn gewijzigd; de arm zelf en het gewricht staan waar ze stonden.
- Gemeten van voren, in mm. De referentie heeft een andere schouder, dus de verschillen tellen, niet de absolute plaatsen:
  - top van het metaal aan de romp tegenover de bovenhoek van het armsgat: referentie 8 eronder, v7 24 erboven, v7b 2 eronder
  - hoe ver de bevestiging voorbij die hoek naar de hals loopt: referentie 5, v7 66, v7b 9
  - bovenrand van de lap: z 1542 in v7, 1516 in v7b; de voet van de haak ligt op 1519 en is niet verplaatst
- De lap volgt nu de rand van het gat (`LAP`, afgelezen op een beeld langs c) en blijft binnen de armsboord. Hemdband, bretel en de huid voor en achter in de oksel zijn weer te zien. Een los stuk huid was niet nodig: ook bovenaan ligt de lap over het gat.
- Twee kleine wangplaten zitten over de resten van de Tripo-arm die voor en achter op het lichaam staan.
- Het dak steunt op de romp: elke dakbeugel loopt door tot een voet op de grondplaat, en de leidingen eindigen daar in een flens.
- De batterijslang komt nu voor onder de lap uit, zoals op de referentie. De flankstrook ligt op het lijf in plaats van erin; in v7 zag je daar het gat.
- De uitwijkruimte voor het basisraam (`XHS`) is weg: ze duwde de lap het lichaam in. Een eerste versie botste daardoor bij hangende arm en in 10 cellen van het schouderraster. Opgelost met een lagere lap in de oksel en een andere baan voor de slang; aan de controles is niets veranderd.
- Controles op de laatste versie:
  - `[check] sections 6; outside envelope 0; overlaps between unattached sections 0; open attachments 0; floating objects 0`
  - `[bot] 169 objecten, 0 fouten`
  - `[pose] totaal: 0 botparen door elkaar in 0 standen`
  - pols schoon tot 56,1 graden (doel 55)
  - `[check] arm tegen lichaam: 0 van de 8 standen niet schoon`; omhoog tot 70, vooruit 140, achteruit 90, gelijk aan v7
- Krap: onder in de oksel blijft bij 60 graden zwaaien maar enkele millimeters tussen kooi en lap. De bouw verschilt per keer een fractie van een millimeter (dat was in v7 ook zo), dus draai `pose_check` opnieuw na elke wijziging hier.
- Nog anders dan de referentie: de rand van metaal zit onderaan verder naar beneden, omdat het gat tot daar loopt; tussen kraagring en kooi zie je nog de naaf; voor op het armsgat steekt een donker stukje van de Tripo-arm achter de wangplaat uit, en dat hoort bij het lichaam.
- Alles in deel 10 hangt aan `clavicle_r`, ook de flankstrook en de slang. Die twee horen in de rig aan de ribbenkast.
