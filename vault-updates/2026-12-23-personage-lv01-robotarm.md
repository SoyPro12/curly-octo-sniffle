---
type: vault-update
project: Robot Roguelite
onderwerp: Personage LV 01, robotarm in delen en blinde keuring
datum: 2026-12-23
repo: soypro12/curly-octo-sniffle
branch: claude/project-thread-h7cawh
---

# Personage LV 01: robotarm in delen en blinde keuring

Te verwerken in de vault (map Game) door de eerstvolgende sessie op de laptop. Verwijder dit bestand daarna.

## Logboek

> [!note] 23 dec 2026, avond
> - Het hoofd kreeg twee rondes van Opus. De maten kloppen op enkele millimeters, de gelijkenis nog niet. Jonas koos "eerst meer gelijkenis" en gaf twee kale portretten (voor en rechterprofiel). De derde ronde loopt tegen die beelden.
> - Jonas vroeg om de skill blender-by-parts te gebruiken voor de definitieve robotarm en om de blinde keuring ook voor het hoofd over te nemen. De scripts zijn nagelezen en getest op Blender 5.3.1.
> - De robotarm heeft een maatbestand: vijf delen, 50 onderdelen, elk aan een bot van Manny. De draaipunten komen uit Manny's skelet en de keten geeft Manny's rustpose terug op 0,0 mm.
> - Blender draait nu ook in de cloud (de bpy-module 5.3.1, zonder videokaart). De arm wordt daar gebouwd, zodat de Blender op de desktop vrij blijft voor het hoofd.

## Beslissingen

- **Kaak, kin en wenkbrauwen van het hoofd** (Jonas, 23 dec): "De kaaklijn moet steviger en mannelijker zijn evenals zijn kin die zou ook stevig en puntiger moeten zijn. De wenkbrauwen moet je ook eens bekijken". De twee kale portretten zijn vanaf nu de hoofdbron voor het hoofd; waar ze de oudere beelden tegenspreken, winnen ze.
- **Blender-by-parts voor de robotarm** (Jonas, 23 dec, "do it"). Alleen de werkwijze en de lokale scripts; de map voor gehuurde videokaarten is weggelaten en er wordt niets gehuurd.
- **Blinde keuring** voor de arm en het hoofd: verse agents die geen eerdere ronde zagen, beoordelen referentie en render naast elkaar. De regel voor geslaagd ligt vooraf vast. Geslaagd betekent klaar om aan Jonas te tonen.

## Techniek

Voor [[Architectuur]] of een nieuwe notitie `Techniek/Personage LV 01`:

- De arm wordt gebouwd in een bouwruimte waarin hij gestrekt langs één as ligt: Manny's rustpose met alleen de elleboog gestrekt. Elk object hangt star aan één bot; terug naar Manny is één matrix per bot (`kaders.json`).
- Bij elk gewricht legt het maatbestand vast welke ruimte van wie is. De elleboog vouwt schoon dicht tot 125 graden, de schouder draait schoon tot 60 graden uit de ruststand. `pose_check.py` meet negentien standen na.
- De kooi over de schouder beweegt mee met de bovenarm en is open naar de romp, anders slaat ze bij het heffen tegen de steel van het gewricht.
- Rolverdeling: Fable schrijft het maatbestand en de opdrachten, een verse inspecteur rekent na, Opus bouwt één deel per bouwer, verse juryleden keuren.

## Hub

- Status personage LV 01: taak 2 (hoofd) en taak 4 (robotarm) lopen naast elkaar.
- Open: de batterij, de slang naar de schouder en de nekkabels wachten op het lichaam en de riem.
- Open: de twee kale portretten staan nog niet in de repo (Git LFS kan niet vanuit de cloud).

## Nagekomen: blinde keuring van het hoofd, ronde 3

Voor [[Logboek]]:

- 23 dec 2026, avond. De derde ronde van het hoofd (kaak, kin, wenkbrauwboog tegen de kale portretten) is nagemeten en blind gekeurd door twee verse juryleden. Niet geslaagd: beiden zeggen "zou familie kunnen zijn", gelijkenis 5 en 6. De omtrek klopt, de oogkassen (3 en 3), wangen, neuspunt en mond niet. Ronde 4 loopt met hun verschillen als opdracht.
- Les: een omtrek die op de millimeter klopt, maakt nog geen gelijkenis. De juryleden lazen het gezicht af aan de oogkassen en de mond, en die zaten in geen enkele meting.
- Les: het voorpaneel was met een camera gemaakt die ongeveer 4 graden gekanteld stond. Beide juryleden zagen het, de metingen niet.

## Nagekomen: ronde 4 van het hoofd en versie 2 van het maatbestand

Voor [[Logboek]]:

- 23 dec 2026, laat. Ronde 4 van het hoofd haalt de blinde keuring opnieuw niet: 6 en 5, beide juryleden "zou familie kunnen zijn". Over twee rondes en vier juryleden krijgt de omtrek een 8 of 9 en de vormen erbinnen een 4. Jonas kreeg een keuzekaart: hoofd uit Tripo en Opus past het aan (aanbevolen), nog één ronde Opus, dit hoofd door MetaHuman, of het hoofd laten rusten.
- De inspecteur van het maatbestand van de arm vond 20 fouten voor er iets gebouwd was, waaronder een hoofdbuis die de kraag niet raakte, twee zwevende klemmen en een duim die in de vuist door de vingers ging. Versie 2 is gecommit; vijf Opus-bouwers bouwen elk één deel en een tweede inspecteur rekent versie 2 na.

Voor [[Beslissingen]] (open, wacht op Jonas):

- Hoe het hoofd verder moet nu de gelijkenis op 5 à 6 blijft steken.

Lessen voor `Techniek/Personage LV 01`:

- Een hoofd uit code (een volume uit functies, dan een mesh) haalt een omtrek op millimeters, maar geen dunne, overhangende vormen: oogleden, lippen, losse huid.
- Een jurylid schat op het oog. De maattabel van de modelleur sprak de jury op drie punten tegen. Laat bij een tegenspraak meten.
- Bladen voor de jury krijgen zacht frontaal licht. Hard zijlicht maakte kaak en hals smaller dan ze zijn.

## Nagekomen: het hoofd uit Tripo, de pols van de arm

Voor [[Beslissingen]]:

- 23 dec 2026, 22:51. Jonas over het hoofd: "Laat ons A eens proberen maar hou zeker het hoofd bij dat je nu al gemaakt hebt. Probeer ook eens C." A is een hoofd uit Tripo dat Opus aanpast, C is het hoofd van ronde 4 door MetaHuman From Custom Mesh. Het hoofd van ronde 4 blijft bewaard. Jonas voegde de Tripo-connector toe; Hy3D en Meshy gebruiken we niet.

Voor [[Logboek]]:

- 23 dec 2026, laat. Het hoofd uit Tripo kwam in één generatie uit de twee kale portretten (raming 80 credits). Zonder bewerking haalt het in de blinde keuring 6 en 7, tegen 6 en 5 voor ronde 4. Kaak, kin en wenkbrauwboog halen de lat, de ogen niet (4 en 5). Opus zet het op ware grootte, haalt kleren en kabels weg en herstelt vorm en ogen. De proef met MetaHuman draait in een eigen Unreal-project op de desktop.
- De robotarm is gebouwd door vijf Opus-bouwers en staat in de repo. Samenbouw, botten en 34 standen zijn schoon. De pols botste bij 44 graden kantelen; na een smallere klem met een kegel ervoor is ze schoon tot 55 graden. De materialen van de vijf delen zijn gemeten en gelijkgetrokken.

Lessen voor `Techniek/Personage LV 01`:

- Een beeld-naar-3D-model geeft in één keer de dunne en geplooide vormen die uit code niet lukten (oogkassen, wallen, mond, hals), met textuur erbij. Wat het niet geeft: ware grootte, losse ogen met oogleden, en een mesh zonder kleren.
- Een tool die in een lopende thread wordt toegevoegd, verschijnt daar niet. De coördinator of een nieuwe thread heeft hem wel.
- Vijf bouwers maken vijf soorten roest. Meet metaalwaarde en ruwheid per materiaal en trek ze gelijk voor je de belichting beoordeelt.
- Een gewricht reken je na per schil rond het draaipunt: een punt van het bewegende deel blijft op dezelfde afstand, dus alleen hoeken op dezelfde afstand kunnen botsen. Dat gaf meteen het profiel waarbinnen de onderarm moest blijven.
- Leg de camera van een jurybeeld op de referentie vast (afstand en kanteling) voor je rendert. Een render van dichterbij maakt een gezicht breder dan het is.

## Nagekomen (24 dec): de arm faalt de blinde keuring, MetaHuman-proef gelukt

Voor [[Logboek]]:

- 24 dec 2026, 00:15. De robotarm is blind gekeurd naast de karaktersheet: 5 tegen 8, niet geslaagd. Beide juryleden noemen dezelfde drie punten: één koker in plaats van een bundel buizen, een hand van vierkante blokjes, een kleine dichte kooi met een te groot lampje. De gewrichten scoren gelijk met de sheet. Het maatbestand is herzien (v4) en vier Opus-bouwers bouwen de tweede ronde.
- 23 dec 2026, 23:55. De MetaHuman-proef met het hoofd van ronde 4 is gelukt, in een eigen proefproject op de desktop. De grote vorm komt over (94 procent van het gezicht binnen 1 mm), de oren worden te klein (4,8 in plaats van 6,7 cm) en alle rimpels, de wallen en de overhangende ooglidplooi verdwijnen: dezelfde man, gladder en jonger. Het MetaHuman-hoofd heeft 24.049 punten; fijn detail moet uit een normal map van ons eigen hoofd komen. Huid, rig en animatie zijn niet getest.

Lessen voor `Techniek/Personage LV 01`:

- Groene controles zeggen dat een model klopt met zijn maatbestand, niet dat het maatbestand klopt met de referentie. De arm was botsingsvrij en nagemeten en las toch als een koker. Leg eerst een ruw beeld van het geheel naast de referentie.
- MetaHuman From Custom Mesh zonder venster: via Python (`MetaHumanCharacterEditorSubsystem`), als commandlet, met de tracering van oogleden en mondhoeken met de hand bijgestuurd. De editor zelf crasht op 16 GB als Blender open staat.
