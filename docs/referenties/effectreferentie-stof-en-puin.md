# Effectreferentie: stof en puin starten vanuit Blueprint en Sequencer

Jonas gaf deze video op 17 dec 2026 op als informatie voor het maken van effecten: [How to Trigger Dust Effects Blueprints and Sequencer](https://www.youtube.com/watch?v=DQuRb1Gpkq8) (2:53, kanaal Dazzling Divine CGI, geplaatst op 27 mei 2026). Het is een schermopname van de Unreal Editor met muziek eronder en zonder gesproken uitleg. De maker toont hoe je de effecten uit zijn eigen Fab-pack, het VDB Dust Effects Pack, laat afspelen: eerst vanuit de Level Blueprint, daarna vanuit Sequencer.

De video gaat over stof en puin op de grond. Een handstraal, een flits of een energiebol komt er niet in voor; daarvoor blijft [`vechtreferentie-handstralen.md`](vechtreferentie-handstralen.md) de bron. Wat deze video toevoegt, is de grondkant van een treffer (een stofring, een plaat die breekt, een strook grond die openscheurt) en het patroon om zo'n effect op het juiste moment te starten.

De video is bekeken op 17 dec 2026: de hele opname met één beeld per drie tot vier seconden, de twee stukken waarin een effect afspeelt met één beeld per halve seconde, en de panelen van de editor op volle resolutie om namen en waarden te lezen. Er staan geen beelden uit de video in de repo. Wat hier staat, zijn tijdstippen en een eigen beschrijving.

Er is voor deze referentie niets gebouwd of in de editor getest. De getallen onder [Lagen van een treffer](#lagen-van-een-treffer) zijn een voorstel om mee te beginnen.

## Wat de video toont

### Deel 1: starten vanuit de Level Blueprint (0:00 tot 1:20)

| Tijd | Wat er gebeurt | Wat je eruit leest |
|---|---|---|
| 0:00 tot 0:07 | Het voorbeeldlevel van het pack: een lege zandvlakte. In de Content Browser staat de map `VDB_DustEffectsPack/Effects/Blueprints/VDB+Alembic` met 28 items | Elk effect is een eigen Blueprint, met namen als `BP_Dust_Effect_Type_1_Medium_1_VDB_v1` |
| 0:06 | De tooltip van één effect | Ouderklasse `BP_DustEffect_Parent`, "Is Data Only: True", vier componenten. Het kind bevat alleen gegevens; het gedrag zit in de ouder |
| 0:08 tot 0:11 | `BP_Dust_Effect_Type_2_Medium_1_VDB_v1` wordt in het level gesleept: een dunne oranje ring op de grond | Componenten: `DefaultSceneRoot`, `GeometryCache`, `HeterogeneousVolume`, `GeometryCache1`. Eén volume voor het stof en twee geometry caches voor brokstukken |
| 0:12 tot 0:21 | Level Blueprint open. Een verwijzing naar de actor in de graph, een draad vanuit de pin, zoeken op "trigger" | De ouder biedt één functie aan: `Trigger Effect` ("Target is BP Dust Effect Parent") |
| 0:21 tot 0:31 | `Event BeginPlay`, dan `Delay`, dan `Trigger Effect`. De wachttijd gaat van de standaard 0,2 naar 2,0 seconden | Het effect start niet vanzelf. Tot `Trigger Effect` komt, ligt het in zijn beginstand |
| 0:33 tot 0:41 | Play in Editor: de stofring speelt af | Zie [Stofring](#stofring-type-2) |
| 0:43 tot 1:07 | Een tweede effect erbij, `BP_Dust_Effect_Type_3_Medium_2_VDB_v1`: een witte, grillige plaat op de grond. In de graph komt er een tweede `Delay` van 2,0 seconden en een tweede `Trigger Effect` achter de eerste | Effecten na elkaar zetten is een ketting van wachttijden |
| 1:07 tot 1:20 | Play in Editor: eerst de stofring, twee seconden later breekt de plaat | Zie [Plaat die breekt](#plaat-die-breekt-type-3) |

### Deel 2: starten vanuit Sequencer (1:21 tot 2:53)

| Tijd | Wat er gebeurt | Wat je eruit leest |
|---|---|---|
| 1:21 tot 1:34 | Een ander project: een wit, leeg level met een geblokte vloerplaat. `BP_Dust_Effect_Type_18_Medium_1_VDB_v1` wordt erin gesleept | Een lange, smalle strook grond: bruine korst met een grijze kern, een stuk langer dan de vloerplaat |
| 1:36 tot 1:38 | De actor gaat in een Level Sequence | 30 beelden per seconde, 204 beelden lang |
| 1:40 tot 1:48 | Plus-knop op de actor, component `GeometryCache`, dan een Geometry Cache-track | De sectie heet `Dust_Effect_Type_18_Medium_1`. De brokstukken zijn nu te scrubben met de tijdlijn |
| 1:48 tot 1:53 | Plus-knop op de component, eigenschap `Running`, vinkje aan | `Running` staat in het lijstje van de geometry cache naast `Looping`, `Playback Speed` en `Start Time Offset` |
| 1:54 tot 1:58 | Scrubben | De strook breekt vanaf één uiteinde open. Op beeld 149 is ze over de hele lengte een veld scherven |
| 1:58 tot 2:10 | Plus-knop op de actor, component `HeterogeneousVolume`, eigenschap `Frame`. Een sleutel op beeld 34 met waarde 0 | Het stofvolume speelt niet vanzelf mee in Sequencer. Je zet zelf sleutels op het beeldnummer van het volume |
| 2:14 tot 2:24 | De component geselecteerd, Details-paneel | Materiaal `MI_VDB_Dust_Effect_Type_18_Medium_1_VDB_v1`, Volume Resolution 192 × 413 × 450, Frame Rate 24, Start Frame 0, End Frame 164, `Playing` en `Looping` uit. Een tweede sleutel krijgt de waarde 164, het laatste beeld van het volume |
| 2:28 tot 2:36 | Beide sleutels geselecteerd, interpolatie op Linear, sleutels naar het begin en het einde van de sequence | Op beeld 34 staat de teller daarna op 27,9: het volume loopt gelijkmatig van 0 naar 164 over 200 beelden, bijna op zijn eigen snelheid |
| 2:38 tot 2:53 | Afspelen in Sequencer, de camera draait rond het effect | Zie [Strook die openscheurt](#strook-die-openscheurt-type-18) |

## De drie effecten

### Stofring (type 2)

In rust is het een dunne ring op de grond. Na `Trigger Effect`:

| Tijd na de start | Wat je ziet |
|---|---|
| 0 s | De ring zwelt op tot een krans van stofbollen |
| 0,5 s | De bollen rollen in lobben naar buiten. Het midden van de ring blijft leeg |
| 1 tot 1,5 s | De wolk is enkele keren zo breed als de ring en laag bij de grond |
| 2 s | Het stof wordt dun en doorzichtig |
| 3 s | Bijna weg |

Het stof beweegt naar buiten en blijft laag. Dat is het beeld van een schokgolf over de grond: de vorm past bij een landing, een stamp of een hand die op de grond slaat.

### Plaat die breekt (type 3)

In rust is het een platte, witte plaat met een grillige rand. Na `Trigger Effect` spat ze uiteen in brokken die omhoog en naar buiten vliegen, sommige tot voorbij de camera. Na ongeveer anderhalve seconde zijn de meeste brokken gevallen. Na twee tot drie seconden ligt alles stil als een hoop puin met losse stenen eromheen, en die hoop blijft liggen. De brokken zijn een geometry cache: een opgenomen simulatie die elke keer exact hetzelfde afspeelt.

### Strook die openscheurt (type 18)

Een lange strook grond breekt als een golf van het ene uiteinde naar het andere. Scherven vliegen op, erboven stijgt een donkere stofkolom die overhelt en uitzakt. Het volume telt 165 beelden op 24 beelden per seconde, dus het hele effect duurt bijna zeven seconden. Aan het einde ligt de strook er als los puin bij en is het stof weg.

## Hoe het pack is opgebouwd

- Elk effect is een actor met een stofvolume (een Heterogeneous Volume dat een Sparse Volume Texture afspeelt, geïmporteerd uit VDB-bestanden) en een of twee geometry caches (Alembic) voor de brokstukken.
- De simulaties zijn vooraf gemaakt en opgenomen. De [Fab-pagina van het pack](https://www.fab.com/listings/a6c3ccaf-c9fc-46d5-bd96-e35dc14122b3) zegt het zelf: het zijn geen Niagara- of andere deeltjeseffecten, en ze reageren niet op de omgeving.
- Eén ouderklasse heeft de functie `Trigger Effect`. De 28 kinderen wijzen alleen naar een ander volume en andere caches.
- De verkoper noemt twee consolecommando's: `r.HeterogeneousVolumes 1` als het stof verdwijnt na een wijziging van de scalability-instellingen, en `r.HeterogeneousVolumes.MaxTraceDistance` voor de afstand waarop het stof zichtbaar blijft.

## Wat we ervan nemen voor de game

| Uit de video | In de game | Fase |
|---|---|---|
| Eén ouder met één startfunctie, kinderen die alleen gegevens bevatten | Dezelfde opzet als onze moveset: het effect van een aanval is een verwijzing in de data, en één plek in de code start het. Een nieuw effect toevoegen is een regel data | 3 tot 5 |
| Een effect ligt klaar en start pas op een signaal | Het signaal komt bij ons uit de montage: een notify op het beeld waarop de slag raakt of de handpalm vuurt. Een `Delay` zoals in de video gebruiken we daar niet voor, want een wachttijd in een graph loopt niet mee als een animatie versnelt, afbreekt of door een hitstop stilstaat | 4 en 5 |
| Stof, brokstukken en resten zijn aparte lagen met elk een eigen duur | Een treffer opbouwen uit lagen die los van elkaar starten en uitdoven. Zie [Lagen van een treffer](#lagen-van-een-treffer) | 4 en 5 |
| Stofring die laag naar buiten rolt | Landing na een sprong of salto, de hand op de grond bij concept 04 (Rising Shockwave), de zware finisher D (Double Palm Overload), en de volle draai uit de Iron Man-referentie die de hele kring raakt | 5 |
| Plaat die breekt en als puin blijft liggen | Een grondtakedown, of een vijand die na een launcher op de grond smakt. De resten moeten na enkele seconden verdwijnen, anders ligt de arena vol | 5 |
| Strook die als een golf openscheurt | Het spoor van concept 01 (Slide Launcher), in het klein, of een aanval van de eindbaas die een lijn over de arena trekt | 5 en 10 |
| Effect en camera samen in Sequencer, met sleutels op het beeldnummer | Speciale finishers als korte Level Sequence waarin de camera dichterbij komt en het effect beeld voor beeld gelijkloopt met de animatie. Door de sleutels te verschuiven kan het effect ook trager of sneller dan de animatie lopen | 5 |
| Vooraf gesimuleerd stof en puin, altijd identiek | Alleen voor zeldzame momenten. Bij tientallen treffers per minuut valt herhaling op en telt de kost; zie [Niagara of VDB](#niagara-of-vdb) | 5 en 10 |

## Lagen van een treffer

De video toont het effect op de grond. Samen met de timing uit de handstraal-referentie (de Gut Strike vuurt op 0,43 s en duurt 0,8 s) geeft dat een opbouw in lagen. De tijden zijn gerekend vanaf de notify die de straal start. Ze zijn een voorstel en nog niet in de editor afgesteld.

| Laag | Start | Duur | Waar | Voor welke aanvallen |
|---|---|---|---|---|
| Gloed in de handpalm | Tijdens de aanzet, ongeveer 0,25 s voor het vuren | Tot het vuren | Socket in de handpalm | Elke aanval met een handstraal |
| Flits en korte straal | 0 s | 0,05 tot 0,1 s | Van de handpalm tot het raakpunt, ongeveer 30 cm verder | Elke aanval met een handstraal |
| Inslag op de vijand | 0 s | 0,2 tot 0,3 s | Het raakpunt uit de hitdetectie | Elke treffer |
| Schokgolfring | 0,05 s | 0,3 tot 0,4 s | Het raakpunt, loodrecht op de slagrichting; bij een slag naar de grond plat op de vloer | Zware aanvallen, launchers, finishers |
| Stof van de grond | 0,1 s | 1 s, in de video 3 s | Onder de vijand of onder de speler | Landingen, launchers, grondtakedowns, finishers |
| Brokstukken | 0,1 s | 1 tot 1,5 s vliegen, daarna liggen en uitdoven | De vloer rond het raakpunt | Grondtakedowns en speciale finishers |

In de video blijft het stof drie seconden hangen en is de wolk een paar meter breed. In een gevecht tegen een kring vijanden is dat te lang en te groot: het stof moet weg zijn voor de volgende slag, en het mag de waarschuwing boven het hoofd van een vijand niet bedekken.

## Getoetst aan de principes voor beweging en gevoel

Jonas' [zeven principes](../projectomschrijving.md#principes-voor-beweging-en-gevoel-jonas-17-dec-2026) gaan over het lichaam. Voor de effecten volgt hieruit:

| Principe | Wat dat betekent voor een effect |
|---|---|
| Geen terugkeer naar idle tussen opeenvolgende aanvallen | Een effect houdt het personage nooit tegen. Het start, loopt zelf af en ruimt zichzelf op. De lagen die lang duren (stof, resten) mogen doorlopen terwijl de volgende slag al bezig is |
| Het hoofd draait alvast naar de volgende tegenstander | De speler kijkt al naar het volgende doelwit, dus het stof van de vorige treffer mag dat doelwit niet verbergen: laag bij de grond, dun, en binnen een seconde weg |
| De heupen initiëren krachtige aanvallen | Het effect start op het raakmoment en niet bij de aanzet. Tijdens de aanzet is er hoogstens de gloed in de handpalm |
| Ontwijkingen gaan rechtstreeks over in tegenaanvallen | Het stof van een ontwijking (een glijspoor, een afzet) hangt aan de ontwijking en is kort. Het effect van de tegenaanval start vanuit dezelfde montage, zonder pauze |
| De handstralen vuren ongeveer 30 cm voor lichamelijk contact | Twee plekken per straal: de flits aan de handpalm en de inslag 30 cm verder op de vijand. Tussen die twee staat de korte straal |
| De robot beweegt atletisch, met korte mechanische versnellingen | Effecten beginnen hard en doven snel: het grootste deel van de helderheid en de grootte zit in de eerste tiende van een seconde |
| De camera komt dichterbij tijdens bijzondere finishers | De zware lagen (volumetrisch stof, brokstukken, een effect in Sequencer) horen alleen bij die finishers. Zo blijven ze een beloning en blijft de kost beperkt tot één moment |

## Niagara of VDB

| | Niagara | VDB en geometry cache, zoals in de video |
|---|---|---|
| Wat het is | Deeltjes die tijdens het spel berekend worden | Een opgenomen simulatie die afspeelt |
| Status in UE 5.9 | Stabiel | Heterogeneous Volumes staan in Epic's lijst van experimentele functies van 5.9, met de waarschuwing om voorzichtig te zijn bij een release |
| Variatie | Elke keer anders, en aan te sturen per treffer (grootte naar schade, kleur per robotniveau, richting van de slag) | Altijd identiek. Schalen en draaien kan, de vorm ligt vast |
| Reageert op de omgeving | Kan botsen met de vloer en de muren | Nee |
| Kost | Laag en schaalbaar. Tientallen tegelijk is haalbaar | Volgens Epic's documentatie hangt de kost rechtstreeks af van de resolutie van het volume. Het volume uit de video is 192 × 413 × 450, tot 35,7 miljoen voxels per beeld, 165 beelden lang |
| Geschikt voor | Alles wat vaak gebeurt: elke slag, elke straal, elke landing | Eén groot moment dat je van dichtbij ziet |

Advies: alle effecten van het gevecht in Niagara. De engine heeft de notify Play Niagara Effect om een systeem vanuit een montage te starten, en ons script `Tools/EditorScripts/fase2_assets.py` kan zo'n notify zetten zoals het nu de raakvensters zet.

VDB-stof is een kandidaat voor één of twee momenten per run, zoals de speciale finisher bij een volle combo-teller of de transformatie van de eindbaas. Volgens de werkregel voor experimentele functies gebruiken we het pas na een test, met een terugweg. De test: één volumetrisch stofeffect naast een Niagara-versie van hetzelfde moment, gemeten op de laptop met de PerfToolset (GPU-tijd en videogeheugen). De terugweg is de Niagara-versie. Een eigen VDB-simulatie om mee te testen kan uit een gratis programma zoals Blender komen, dus de test vraagt geen aankoop.

## Wat er in de Fab-bibliotheek zit

Het VDB Dust Effects Pack uit de video staat niet in [Jonas' Fab-catalogus](../fab-catalogus.md). Op Fab kost het 9,99 dollar, de pagina noemt UE 5.3 tot 5.7 (5.9 staat er niet bij) en het heeft twee beoordelingen met een gemiddelde van 2 op 5. Kopen is voor deze referentie niet nodig.

| Pack uit de bibliotheek | Bruikbaar voor | Opmerking |
|---|---|---|
| Niagara Mega VFX Pack vol. 1 | Flits, straal en inslag van de handstraal | Volgens de Fab-pagina 96 Niagara-effecten uit zes deelpacks, waaronder een straalpack (energie, straal, inslag), een projectielpack (flits, projectiel, inslag) en een pack met aanvalseffecten. Noemt UE 5.9 |
| Mega Magic VFX Bundle en Mixed Magic | Energie van de handstraal, de gloed in de handpalm | Al gekozen in de projectomschrijving |
| Rocket Thruster Exhaust FX | Stuwraketten in de voeten, afzet bij een dash | Al gekozen in de projectomschrijving |
| Blink and Dash VFX | Spoor bij een ontwijking of een lange warp | |
| Big Niagara Bundle | Mogelijk inslagen en explosies | De Fab-pagina noemt vooral abstracte effecten, hologrammen, weer en symbolen, en vier "Effect Mix"-packs. Welke inslagen erin zitten, moet in de editor bekeken worden |

Geen enkel pack in de bibliotheek is een stof- of puinpack. Een stofring en een handvol brokstukken zijn in Niagara eenvoudig zelf te maken: een stoot deeltjes met een stoftextuur die naar buiten bewegen, een ring die groeit en vervaagt, en een paar kleine meshes die opspringen en vallen.

## UE 5.9

Uit [`ue-5-9-release-notes.md`](ue-5-9-release-notes.md) en de officiële release notes, opnieuw nagelezen op 17 dec 2026 voor Niagara, volumes en Sequencer:

- Niagara krijgt in 5.9 geen nieuwe functies voor het renderen van effecten. De beschrijvingen van modules en dynamic inputs zijn wel uitgebreid, uitdrukkelijk ook voor agents die scripts zoeken.
- Python bereikt in 5.9 ook Niagara en Sequencer. Effecten en de notifies die ze starten, kunnen dus uit een script komen, net als de assets van fase 2.
- De PerfToolset koppelt GPU-kosten aan de asset die ze veroorzaakt. Daarmee meten we op de laptop wat een effect kost.
- Heterogeneous Volumes en Sparse Volume Textures zijn in 5.9 nog experimenteel. Over geometry caches staat niets nieuws in de notes.

## Open punten

- Niets hiervan is gebouwd of getest. De tijden in [Lagen van een treffer](#lagen-van-een-treffer) zijn een startpunt voor het afstellen.
- Of een Niagara-systeem in Sequencer in 5.9 even nauwkeurig te scrubben is als het volume uit de video, is niet nagekeken.
- De effecten in de zes VFX-packs uit de bibliotheek zijn alleen op hun Fab-pagina bekeken, niet in de editor. Een pack aan het project toevoegen vraagt Jonas' ja.
- Waar de grens tussen C++ en Blueprint voor effecten ligt (welke notify of delegate de plek en het soort treffer doorgeeft, en welk asset het systeem kiest), hoort in de spec van de fase die de eerste effecten bouwt.
