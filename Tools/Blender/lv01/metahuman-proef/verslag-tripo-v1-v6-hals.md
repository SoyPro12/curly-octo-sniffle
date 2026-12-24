# Hoofd LV01 (v6): nieuwe hals, nog niet in MetaHuman

24 december 2026, desktop, Unreal Engine 5.9, project `unreal/MHProef`.

## Uitkomst

1. **Taak 1, v6 in MetaHuman: niet gelukt, ligt stil.** Bij de eerste start van de editor zag ik verkeer naar buiten. Ik heb de editor toen gesloten en niet opnieuw gestart. `MHC_tripo_v1_v6` bestaat niet, er is niets teruggemeten en er is geen teruggelezen OBJ.
2. **Taak 2, halsrand: v6 is in rust duidelijk beter dan v5.** De hap bij de rechterschouder en de kartels zijn weg, en er zijn geen omgeklapte of sterk gedraaide vlakken meer. De rand ligt bij zijn rechterschouder nog wel ruim 2 cm verder naar binnen dan in v4.
3. **Taak 3, beweging: het gezicht is goed, de hals nog niet.** Mond, glimlach, "oo" en ogen zijn gelijk aan v5. Bij ver gedraaid hoofd rekt en plooit de hals in v3, v5 en v6 veel sterker dan bij Epics standaardhoofd. Op één plek, onder zijn rechter sleutelbeen, is v6 slechter dan v5.

Taak 2 en 3 zijn gerekend op het doelbestand, niet op een personage uit MetaHuman. Bij v5 lag de huid na het terugzetten hoogstens 0,001 mm van het doel. Voor v6 verwacht ik hetzelfde, maar dat is niet getest.

Beelden: `vergelijk_hals_v4_v5_v6.png`, `standen_v6.png`. Van dichtbij: `tussenstappen/hals_dichtbij_v4_v5_v6.png` en `tussenstappen/hals_rek.png`.

## Het doelbestand

`doel_mond_hals_v2.txt`: 33.845 regels, sha256 klopt (`b0c27214...6b0b7a`).

| Controle | Uitkomst |
|---|---|
| Anders dan v4 | 1.333 punten, allemaal huid van de hals; mediaan 1,9 mm, 95% onder 14,4 mm, grootste 24,5 mm |
| Anders dan v5 | 1.342 punten; mediaan 0,6 mm, grootste 13,8 mm |
| Mond | 4.020 punten, gelijk aan v4; geen overlap met de hals |
| Tanden, ogen, overige delen | gelijk aan v4 |
| Open onderrand | 92 punten, alle verschoven |

## Taak 2: de halsrand

Gemeten tegenover v4, over dezelfde 2.561 halsvlakken als in het v5-verslag:

| | v5 | v6 |
|---|---|---|
| Omgeklapte vlakken | 2 | **0** |
| Meer dan 45 graden gedraaid | 23 | **0** |
| Randlengte tegenover v4 | 0,10 tot 7,5 keer | **0,45 tot 1,9 keer** |
| Randen korter dan de helft van v4 | 12 | 4 |
| Randen langer dan 2 keer v4 | 5 | 0 |

Over de 2.678 vlakken rond de eigen halspunten van v6 zijn de uitkomsten voor v6 gelijk. Vouwen en onderrand, met v4 erbij (v4 is hierboven de maatstaf, dus daar altijd 0 en 1):

| | v4 | v5 | v6 |
|---|---|---|---|
| Scherpste vouw in de hals | 82 graden | 158 | **76** |
| Vouwen boven 90 graden | 0 | 3 | 0 |
| Grootste knik in de onderrand | 15 graden | 28 | 16 |
| Grootste knik, rechterschouder | 11 graden | 28 | 16 |
| Grootste knik, voorkant | 11 graden | 16 | 14 |
| Afwijking van een glad verloop, mediaan | 0,30 mm | 0,75 | 0,57 |
| Langste stuk rand tussen twee punten | 14,3 mm | 14,1 | 17,4 |

**Op het beeld**
* **Rechterschouder:** de hap van v5 is weg, de rand loopt vloeiend. Van onder gezien is hij daar een bijna recht stuk in plaats van een ronde boog. De rand ligt tot 23,8 mm verder naar binnen dan in v4 (v5: 24,2). Van voor lijkt die schouder daardoor afgesneden naast de linker. Of dat zo bedoeld is, weet ik niet: dat hangt af van de aansluiting op ons lichaam.
* **Achter de rechterschouder** gaat dat rechte stuk met een kortere bocht over in de achterkant. Daar zit ook het langste randstuk, 17,4 mm.
* **Voorkant:** de trapjes van v5 zijn weg. Links naast het midden blijft een zwakke hoek, die ook in v4 zit.
* **Knikje op de rug van de rechterschouder,** naast de hals: kleiner dan in v5, maar nog te zien in het silhouet van voren. In v4 zit het er niet.
* **Links** is de rand vrijwel gelijk aan v4 (binnen ongeveer 1 mm, van 56 tot 127 graden opzij).

## Taak 3: v6 in beweging

**Dit is een schatting.** Ik gebruik Epics rig-DNA van v3 met de eigen rekencode. De gewrichten en correcties daarin zijn voor de v3-vorm geplaatst. Zekerheid komt pas met een nieuwe rig.

De DNA heeft halsgewrichten (`neck_01`, `neck_02`, `head`) en een aparte laag met halscorrecties. Die laag kende `rig.py` niet; ik heb hem nagebouwd naar Epics lokale broncode (`v6_rbf.py`). De hoofdstanden zijn Epics eigen uiterste standen uit de DNA: 65 graden links en rechts, 55 omhoog, 50 omlaag. Als extra mat ik ze ook half zo ver.

Per vak: grootste randrek / omgeklapte vlakken. Omgeklapt = meer dan 90 graden gedraaid tegenover rust. Bij hoofdstanden staat tussen haakjes het aantal nadat ik het meedraaien van de omgeving eraf haalde; dat is daar het eerlijkste getal.

**Mondhoeken**

| Stand | v3 | v5 | v6 | Standaardhoofd |
|---|---|---|---|---|
| Mond open | 12,9 / 70 | 5,1 / 38 | 5,1 / 38 | 3,7 / 2 |
| Glimlach | 4,2 / 90 | 2,4 / 4 | 2,4 / 4 | 2,0 / 0 |
| "Oo" | 7,2 / 16 | 1,9 / 0 | 1,9 / 0 | 1,9 / 0 |
| Ogen dicht | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Hoofd links | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Hoofd rechts | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Hoofd omhoog | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Hoofd omlaag | 1,9 / 0 | 1,1 / 0 | 1,1 / 0 | 1,0 / 0 |

**Hals**

| Stand | v3 | v5 | v6 | Standaardhoofd |
|---|---|---|---|---|
| Mond open | 1,2 / 0 | 1,2 / 0 | 1,2 / 0 | 1,1 / 0 |
| Glimlach | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| "Oo" | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Ogen dicht | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Hoofd links 65 | 2,6 / 28 (21) | 2,5 / 25 (14) | 2,6 / 28 (21) | 1,7 / 0 (0) |
| Hoofd rechts 65 | 4,7 / 15 (7) | 4,7 / 14 (9) | 4,7 / 14 (8) | 1,6 / 0 (0) |
| Hoofd omhoog 55 | 2,7 / 4 (4) | 2,3 / 0 (0) | 2,7 / 8 (8) | 2,0 / 0 (0) |
| Hoofd omlaag 50 | 3,0 / 8 (4) | 2,0 / 5 (2) | 3,0 / 8 (3) | 1,3 / 0 (0) |
| Extra: links, half | 1,5 / 0 (0) | 1,5 / 2 (2) | 1,5 / 1 (1) | 1,3 / 0 (0) |
| Extra: rechts, half | 1,9 / 1 (1) | 1,9 / 1 (1) | 1,9 / 1 (1) | 1,3 / 0 (0) |
| Extra: omhoog, half | 1,6 / 0 (0) | 1,6 / 0 (0) | 1,6 / 0 (0) | 1,5 / 0 (0) |
| Extra: omlaag, half | 1,3 / 0 (0) | 1,3 / 0 (0) | 1,3 / 0 (0) | 1,1 / 0 (0) |

De omgeklapte aantallen bij de mond zijn iets lager dan in het v4-verslag (78 en 39 bij mond open). Hier tel ik alleen vlakken die helemaal in de mondzone liggen. De rek is gelijk.

**Wat goed is:** in de gezichtsstanden zie ik geen scherpe plooi in de mondhoeken, de ogen sluiten, en de nieuwe hals verstoort niets in het gezicht. Tot de halve hoofdstanden blijft de hals op cijfers redelijk; die heb ik niet gerenderd.

**Wat fout is**
* **Pees links vooraan, bij hoofd rechts:** de huid boven het sleutelbeen rekt tot 4,7 keer en plooit hoekig. Dat zit in alle drie de vormen; het gladstrijken veranderde daar niets.
* **Groef onder zijn rechter sleutelbeen:** daar liggen punten op 0,28 mm van elkaar. In v5 waren die uit elkaar gehaald, in v6 liggen ze weer zoals in v3 en v4. Dat verklaart waarom v6 bij omhoog en omlaag slechter scoort dan v5. Dit is in het doelbestand te herstellen.
* **Links gedraaid** ontstaan scherpe plooien boven het sleutelbeen, in alle drie de vormen.

Een nieuwe rig kan een deel van de halsplooien oplossen, omdat de gewrichten dan bij de vorm passen. Of dat genoeg is, weet ik niet.

**Controle van de rekencode:** zonder besturing komt de rustvorm terug (verschil hoogstens 0,0003 mm). De gezichtsstanden zijn gelijk aan de code van v4. De draaias van "links" valt samen met de verticale as van het hoofd. De halscorrecties zijn niet met Unreal vergeleken.

## Editorstarts en verbindingen

Er was in deze ronde één start.

| Start | Script | Einde | Logboek | Verbindingen |
|---|---|---|---|---|
| 21:29:47 | `v6_start.py v6_ue_hals.py` | na 25 s door mij gestopt | geen Fab, geen EOS, geen foutrapport; laatste regel (21:30:12) is de start van `zen.exe service status` | **`zen.exe` naar `[2600:1901:0:5e8a::]`, poort 443, verbonden** |

Zonder venster, met de Fab-plugin uit (`-DisablePlugins=Fab`) en foutrapporten en gebruiksgegevens uit via de opdrachtregel. De eigen controle van die twee instellingen zit in het Python-script, en zover kwam het niet.

**Hoe ik het vaststelde.** Mijn startscript kijkt elke 0,3 seconde naar de open verbindingen (`netstat`) van de editor en van alle programma's die hij start. Bij controle 78 stond er een verbinding naar buiten op naam van `zen.exe`, en het script sloot de editor meteen.

**Wat `zen.exe` is.** Epics hulpprogramma voor de lokale cache. De editor start het zelf tijdens het opstarten, voor ons script en voor er een personage geladen is.

**Waarop het vermoeden van Sentry berust.** Sentry is een dienst die foutmeldingen van programma's verzamelt. In `zen.exe` staat een ingebouwd Sentry-adres (`o10593.ingest.us.sentry.io`) en een optie `no-sentry`. Het programma staat dus klaar om met Sentry te praten.

**Wat ik niet kon vaststellen**
* Dat het adres echt van Sentry is. In de naamcache van Windows stond er niets meer over.
* Wat er verstuurd is en hoeveel. De verbinding is versleuteld.
* Of het bij eerdere starts ook gebeurde. De 25 andere logboeken van vandaag tonen dezelfde start van `zen.exe`, dus dat is waarschijnlijk. Mijn eerdere bewaking keek alleen naar de editor zelf en miste dit.

**Na afloop:** geen proces van mij draait nog, geen nieuw foutrapport op schijf, en alle 223 bestanden in `Content`, `Config` en het `.uproject` hebben hetzelfde controlegetal als ervoor.

**Mogelijke oplossing, niet geprobeerd.** Starten met `-NoZenAutoLaunch`. Volgens Epics broncode (`ZenServerInterface.cpp`, regel 1781) schakelt dat de automatische start van de cacheserver uit. Of `zen.exe` dan nergens anders meer gestart wordt, moet de bewaking uitwijzen. Deze vraag ligt bij Jonas.

## Niet getest

* v6 in MetaHuman, dus ook de afstand van huid, tanden en ogen tot het doel na terugzetten.
* Een rig op deze vorm, en de aansluiting op ons eigen lichaam.
* Hoofd scheef, combinaties van standen, en of de kin bij hoofd omlaag door de borst gaat.
* De kleurkaart en normal map op v6.

## Grenzen

Geen rigaanvraag, geen aanmelding, niets gedownload, gekocht, geïnstalleerd, gecommit of gepusht. Het gameproject is niet aangeraakt. In `v3/verslag_textures.md` staat nu een correctie over `zen.exe`; verder is er aan oudere rondes niets gewijzigd.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `vergelijk_hals_v4_v5_v6.png`, `standen_v6.png` | De bladen |
| `tussenstappen/meting_doel.txt`, `meting_hals.txt`, `meting_rand.txt` | Metingen van taak 2 |
| `tussenstappen/meting_standen.txt`, `meting_standaardhoofd.txt` | Metingen van taak 3 |
| `tussenstappen/log_v6_ue_hals.txt`, `verbindingen.txt`, `md5_voor.txt` | Logboek, verbindingen, controlegetallen |
| `scripts/metahuman/v6_*.py` | Taak 1 (klaar om te draaien): `v6_start v6_ue_hals`, daarna `v6_start v6_ue_herladen`. Taak 2: `v6_doel_na`, `v6_hals`, `v6_rand`, `v6_beelden`. Taak 3: `v6_toets_assen`, `v6_standen`, `v6_std`, `v6_standbeelden` |
