# Hoofd LV01 (v4): mondhoeken zonder plooi

24 december 2026, desktop, Unreal Engine 5.9, project `unreal/MHProef`, personage `/Game/Proef/MHC_tripo_v1_v4` (zonder rig).

## Uitkomst

1. **De scherpe plooi in de mondhoeken is weg** bij mond open, glimlach en "oo", op beide manieren getoetst. Bij mond open draait de huid in de hoek nog wel verder open dan bij Epics standaardhoofd (zie de cijfers).
2. **Het gezicht ziet er in rust hetzelfde uit.** Het zichtbare oppervlak ligt overal binnen 0,19 mm van v3, bij het bovenlid binnen 0,22 mm. De sluitlijn van de lippen schuift nergens meer dan 0,28 mm (mediaan 0,04).
3. **Dit is een schatting.** Zekerheid komt pas met een nieuwe rig van Epic. Die heb ik niet aangevraagd.
4. **Het ruwe randje in het linker bovenlid is ongeveer half zo groot**, niet helemaal weg.

Beelden: `vergelijk_mond_v3_v4.png` (standen) en `draadmodel_mondhoek_v3_v4.png` (netwerk voor en na, naast Epics standaardhoofd).

## Oorzaak

De punten lagen op een hoopje. Het vermoeden klopt dus, maar alleen voor een smalle strook.

- Tussen buitenlip en binnenlip loopt een strook van 10 kringen punten. In elke mondhoek was die strook samengeknepen tot bijna een punt: randen van 0,03 mm waar Epics hoofd 0,69 mm heeft. Langs de rest van de lippen was ze smaller dan normaal.
- Gaat de mond open, dan moeten die randjes het hele stuk huid leveren. Vandaar 12,7 keer rek en een scherpe vouw.
- 19 vlakken in de mondhoeken stonden in rust al binnenstebuiten tegenover Epics hoofd.
- De vorm zelf was goed: mondbreedte, diepte van de groef en de zak achter de lippen kloppen met Epics hoofd (`tussenstappen/verken_snedes.png`). Boetseren was dus niet nodig.

## Wat ik deed

- 4.012 punten rond de lippen kregen de onderlinge verhoudingen van Epics hoofd terug. Ze schoven daarvoor over het bestaande v3-oppervlak. De grootste verschuiving is 3,2 mm, de mediaan 0,17 mm.
- Vlak bij de mondhoek mogen punten tot 0,18 mm loskomen van dat oppervlak. De puntenrij in de groef naast de mond ligt precies op de oude groeflijn.
- Het verste verschoven punt ligt 15 mm van de lippen. Daarbuiten verschuift niets. Tanden en ogen zijn in het doelbestand letterlijk gelijk aan v3.
- Linker bovenlid: 8 punten, elk hoogstens 0,28 mm. De grootste oneffenheid bij gesloten ogen gaat van 0,44 naar 0,24 mm.
- Twee verbeterrondes na de eerste volledige versie: eerst de groeflijn, daarna de kortste randjes. Binnen elke ronde heb ik enkele instellingen vergeleken.

## Cijfers

Rek = hoeveel keer de sterkst uitgerekte rand bij de mondhoeken langer wordt. Omgeklapt = vlakken die meer dan 90 graden draaien tegenover rust.

| Stand | Epics rig, v3 | Epics rig, v4 | Proefrig, v3 | Proefrig, v4 | Standaardhoofd |
|---|---|---|---|---|---|
| Mond open | 12,9 / 78 | **5,1 / 39** | 13,8 / 86 | **3,8 / 48** | 3,7 / 2 |
| Glimlach | 4,2 / 92 | **2,4 / 5** | 6,4 / 128 | **2,0 / 0** | 2,0 / 0 |
| "Oo" | 7,2 / 16 | **1,9 / 0** | 5,8 / 15 | **1,9 / 0** | 1,9 / 0 |
| Extra: mond wijd open (`jawOpen` 1,0) | 20,5 / 122 | 7,9 / 81 | 22,1 / 113 | 5,8 / 95 | 5,7 / 29 |
| Extra: lach met open mond | 13,7 / 121 | 5,5 / 21 | 16,9 / 130 | 4,5 / 10 | 4,4 / 0 |

- **Epics rig** is de rig van v3 met de nieuwe rustvorm als neutraal. Zijn blendshapes zijn gemaakt voor de oude, samengeknepen punten. Dat verklaart waarschijnlijk waarom de proefrig hier beter scoort.
- **Proefrig** is de eigen benadering, opnieuw gebouwd op de nieuwe vorm.
- De cijfers van v3 wijken hoogstens 0,2 (rek) en één vlak af van het vorige verslag, omdat de rust nu uit het doelbestand of het teruggelezen personage komt.
- **Omgeklapte vlakken bij mond open:** 39 in plaats van 78, nog altijd meer dan de 2 van het standaardhoofd. Ze draaien 90 tot ongeveer 110 graden. Onze mondhoek is in rust een scherpere groef, dus de huid moet verder opendraaien. Randen die scherp dubbelgevouwen liggen (meer dan 120 graden) zijn er bij mond open niet meer: van 5 naar 0, bij de proefrig van 7 naar 0.

**Mondopening** recht van voren, breed x hoog in mm:

| Stand | v3 | v4 | Standaardhoofd |
|---|---|---|---|
| Mond open | 40,6 x 13,8 | 40,9 x 13,8 | 39,5 x 15,6 |
| Glimlach | 53,4 x 1,6 | 55,3 x 1,4 | 56,7 x 1,7 |
| "Oo" | 26,2 x 2,6 | 26,9 x 2,7 | 26,8 x 3,8 |

Dit verbetert het vorige verslag: de opening was in v3 niet te smal. Wat smal leek, was de scherpe vouw.

**Ogen.** Neutraal en gesloten geven dezelfde spleten als v3. Met Epics rig sluiten ze volledig. Het aantal omgeklapte vlakken bij de oogleden stijgt met alleen `eyeBlink` van 245 naar 249 (standaardhoofd: 429).

## In MetaHuman

`MHC_tripo_v1_v4` is een kopie van v2 met `doel_mond.txt` erin, dezelfde weg als v3. Vers van schijf gelezen ligt de huid hoogstens 0,001 mm van het doel. Tanden, ogen en de overige delen liggen binnen 0,002 mm van v3. v4 heeft geen rig: Unreal weigert te bouwen met de melding "Character is not rigged", terwijl v3 voorbij die controle komt en alleen textures mist. Alle andere assets in MHProef zijn ongewijzigd (controlegetallen gelijk), ook v3 met zijn rig.

Het bestand van v4 is 9,9 MB, tegenover 3,7 MB voor v2. Waarom weet ik niet. De eigen proefrig van v2 is even groot. Aan een rig ligt het niet.

## Niet gelukt of niet getest

- Het randje in het bovenlid is niet helemaal weg. Meer verschuiven kan niet binnen de 0,3 mm.
- Epics rig op deze vorm. De standen zijn nagerekend met eigen code, voor v4 niet in Unreal zelf.
- Spraak, beweging en andere standen dan die in de tabel.
- De normal map en kleurkaart op v4. De UV's zijn gelijk, maar rond de lippen schoven punten tot 3,2 mm, dus de kaarten schuiven daar mee. Bak ze opnieuw op `MHC_tripo_v1_huid_v4.obj` of kijk ze daar na.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `doel_mond.txt` | 33.845 punten in cm, stand van het personage. 4.020 regels anders dan `v3/doel_ogen.txt` |
| `MHC_tripo_v1_huid_v4.obj` | Huid met dezelfde vlakken en UV's als v3 |
| `vergelijk_mond_v3_v4.png`, `draadmodel_mondhoek_v3_v4.png` | De bladen |
| `tussenstappen/meting_*.txt`, `rust_v3_v4.png` | Metingen en het verschil in rust |
| `scripts/metahuman/v4_*.py` | `v4_basis`, `v4_beeld`, `v4_snede`, `v4_mond`, `v4_stand` en `v4_lid` zijn hulpcode. Volgorde: `v4_gebied`, `v4_oplos`, `v4_doel`, `v4_toets`, `v4_rust`, `v4_ue_mond`, `v4_ue_herladen`, `v4_eind`, `v4_beelden` |

`v4_oplos` draaide met `{"its":31,"w_h":1,"tol":0.018,"kr":5,"w_g":30,"macht":2,"w_z":6}`, uitvoer `u3.npy`. Er ging geen aanvraag naar Epic. Niets gekocht, gedownload, gecommit of gepusht.
