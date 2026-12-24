# Hoofd LV01 (v7): puntverdeling in de hals

24 december 2026, desktop. Alleen gerekend op bestanden; de Unreal-editor is niet gestart.

## Uitkomst

1. **De puntverdeling in de hals is hersteld, en de vorm bleef binnen 0,3 mm van v6.** Alle harde grenzen zijn gehaald.
2. **Bij de halve hoofdstanden klapt er niets meer om,** en bij hoofd omhoog (55 graden) ook niet.
3. **Bij volledig links en rechts blijft de hals plooien,** met 25 en 11 omgeklapte vlakken (v6: 28 en 14). Bij omlaag blijven er 5 over (v6: 8). De rek daalt bij rechts van 4,7 naar 3,8 keer, tegenover 1,6 bij het standaardhoofd. Dat doel is dus niet gehaald.
4. **Die resterende plooien komen volgens mijn metingen vooral uit Epics v3-rig, niet uit de punten.** Dat wijkt af van het uitgangspunt van deze ronde. Met een proefrig die op de vorm zelf gebouwd is, klapt bij v7 in de hals geen enkel vlak om, in geen enkele stand. De rek is daar hoogstens 1,9.

Of een nieuwe rig van Epic op v7 het ook goed doet, is niet getest.

Beelden: `vergelijk_hals_v6_v7.png` (rust), `standen_v7.png` (hoofdstanden), `tussenstappen/hals_proefrig.png` (beide rigs naast elkaar), `tussenstappen/draadmodel_hals.png` (puntverdeling, met het standaardhoofd).

## Oorzaak per plek

Er zijn twee oorzaken. Per plek de sterkste rek / het aantal omgeklapte vlakken in de slechtste stand:

| Plek | Stand | Epics v3-rig, v6 | Epics v3-rig, v7 | Proefrig, v6 | Proefrig, v7 | Standaardhoofd | Oorzaak |
|---|---|---|---|---|---|---|---|
| Groef onder rechter sleutelbeen | omlaag 50 | 3,0 / 2 | **1,2 / 0** | 3,1 / 6 | **1,0 / 0** | 1,0 / 0 | punten |
| Pees links vooraan | rechts 65 | 4,7 / 9 | 3,8 / 8 | 1,6 / 0 | 1,6 / 0 | 1,5 / 0 | rig |
| Keel, rechts van het midden | links 65 | 2,2 / 22 | 2,1 / 22 | 1,5 / 0 | 1,5 / 0 | 1,6 / 0 | rig |

**Punten: de groef onder het rechter sleutelbeen.** Een strook van het netwerk was dichtgeknepen tot 0,28 mm, waar het standaardhoofd ongeveer 5 mm heeft. Naast het borstbeen liepen de lijnen in zigzag, en bij de pees links waren de vakken scheefgetrokken.

**Rig: de pees links en de plooien boven het sleutelbeen.** De randen waren daar in rust al bijna normaal van lengte. Bij hoofd rechts trekt Epics v3-rig buurpunten daar tot 18 mm uit elkaar (standaardhoofd: 6 mm). De correcties op de halsgewrichten zijn in de mediaan 1,7 tot 2,7 keer zo groot als in het standaardhoofd, met uitschieters tot 107 mm (standaardhoofd: 52 mm), en buurgewrichten trekken in verschillende richtingen. Waarom Epics dienst dat zo berekende, weet ik niet. Mogelijk speelt de geknepen puntverdeling van v3 mee; dat is een vermoeden.

Ik heb nagekeken of onze rekencode iets mist. De rig bevat geen lagen met inhoud die wij overslaan, en het standaardhoofd geeft met dezelfde code een gladde hals. De halsbeweging is nog altijd niet met Unreal vergeleken.

## Wat ik verschoof

`doel_mond_hals_v3.txt`: 33.845 regels, sha256 `35f734605ebbd853e6cdc179dbb0aa134154da2e8b75d0a6481dc82798d37af9`.

| Controle | Uitkomst |
|---|---|
| Vrijgegeven gebied | 1.201 huidpunten van de hals: hoogte in v3 onder 157,0 cm, vanaf de tweede ring boven de onderrand |
| Verschoven punten | alle 1.201; mediaan 0,7 mm, 95% onder 2,6 mm, grootste 5,3 mm (recht gemeten) |
| Grootste afstand tot het v6-oppervlak | **0,27 mm**; 99% onder 0,13 mm (259.001 meetpunten per richting, beide richtingen) |
| Open onderrand (92 punten) en eerste ring (92) | letterlijk gelijk aan v6 |
| Mond (4.020 punten van v4) | letterlijk gelijk |
| Overige huid: gezicht, oren, schedel | letterlijk gelijk |
| Tanden, ogen en rest (9.796 punten) | letterlijk gelijk |
| Omgeklapte vlakken in rust | 0 |
| Meer dan 45 graden gedraaid tegenover v6 | 0; het meest gedraaide vlak zit op 44,5 graden |

Randlengtes in rust, vergeleken met dezelfde rand in het standaardhoofd:

| | v6 | v7 | Standaardhoofd |
|---|---|---|---|
| Kortste rand, hele hals | 0,28 mm | 2,02 mm | 3,22 mm |
| Randen korter dan de helft van het standaardhoofd | 79 | 9 | 0 |
| Randen korter dan een derde | 23 | 0 | 0 |

Er blijven dus 9 randen over die korter zijn dan de helft: 1 bij de groef, 1 bij de pees links en 7 elders in de hals. Die 7 heb ik niet per stuk uitgezocht.

**In rust is er op de bladen geen verschil te zien.** Van dichtbij is één verschil zichtbaar: de scherpe lijn onder het rechter sleutelbeen is in v7 iets zachter. Verder verschilt 99% van de beeldpunten hoogstens 3 van de 255 helderheidsstappen. Alleen langs enkele randen van plooien en het silhouet is het meer (`tussenstappen/rust_dichtbij.png`).

**Werkwijze.** Elke rand kreeg de plaatselijke verhouding van het standaardhoofd terug, terwijl de punten over het v6-oppervlak schoven. Randen die de v3-rig sterk trekt, kregen iets extra ruimte. Dat verlaagde de rek bij hoofd rechts van ongeveer 4,4 naar 3,8. De puntverdeling is dus een klein beetje op de v3-rig afgestemd; bij een nieuwe rig is dat extraatje misschien niet nodig.

## Beweging

Zelfde standen en maat als in het v6-verslag: grootste randrek / omgeklapte vlakken. Tussen haakjes het aantal nadat het meedraaien van de omgeving eraf is; dat is bij hoofdstanden het eerlijkste getal.

**Hals**

| Stand | v6 | v7 | Standaardhoofd | Proefrig v6 | Proefrig v7 |
|---|---|---|---|---|---|
| Mond open | 1,2 / 0 | 1,2 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Glimlach | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| "Oo" | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Ogen dicht | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Hoofd links 65 | 2,6 / 28 (21) | **2,3 / 25 (10)** | 1,7 / 0 (0) | 3,0 / 1 (1) | 1,7 / 0 (0) |
| Hoofd rechts 65 | 4,7 / 14 (8) | **3,8 / 11 (1)** | 1,6 / 0 (0) | 4,0 / 1 (1) | 1,9 / 0 (0) |
| Hoofd omhoog 55 | 2,7 / 8 (8) | **2,1 / 0 (0)** | 2,0 / 0 (0) | 2,7 / 0 (0) | 1,8 / 0 (0) |
| Hoofd omlaag 50 | 3,0 / 8 (3) | **1,8 / 5 (2)** | 1,3 / 0 (0) | 3,1 / 6 (6) | 1,3 / 0 (0) |
| Extra: links, half | 1,5 / 1 (1) | **1,4 / 0 (0)** | 1,3 / 0 (0) | 1,8 / 1 (1) | 1,3 / 0 (0) |
| Extra: rechts, half | 1,9 / 1 (1) | **1,7 / 0 (0)** | 1,3 / 0 (0) | 2,3 / 0 (0) | 1,4 / 0 (0) |
| Extra: omhoog, half | 1,5 / 0 (0) | 1,5 / 0 (0) | 1,5 / 0 (0) | 1,7 / 0 (0) | 1,4 / 0 (0) |
| Extra: omlaag, half | 1,3 / 0 (0) | 1,2 / 0 (0) | 1,1 / 0 (0) | 1,9 / 0 (0) | 1,1 / 0 (0) |

**Mondhoeken**

| Stand | v6 | v7 | Standaardhoofd |
|---|---|---|---|
| Mond open | 5,1 / 38 | 5,1 / 38 | 3,7 / 2 |
| Glimlach | 2,4 / 4 | 2,4 / 4 | 2,0 / 0 |
| "Oo" | 1,9 / 0 | 1,9 / 0 | 1,9 / 0 |
| Ogen dicht | 1,0 / 0 | 1,0 / 0 | 1,0 / 0 |
| Hoofdstanden, vol en half | 1,0 tot 1,1 / 0 | gelijk aan v6 | 1,0 / 0 |

- **v6 en v7** zijn gerekend met Epics rig-DNA van v3, zoals in het vorige verslag. De punten van v6 komen tot op 0,0001 mm overeen met die ronde. Twee cellen verschillen 0,1 van het v6-verslag door afronding.
- **Proefrig:** gewichten, gedrag en halscorrecties van het standaardhoofd, met de gewrichten per vorm opnieuw geplaatst. Dit is een eigen benadering, geen rig van Epic. Bij de mond geeft hij dezelfde cijfers als in het v4-verslag (3,8 / 48 bij mond open).

## Op het beeld

- **Goed:** de harde groef onder het rechter sleutelbeen is in alle vier de standen weg. In rust blijft de vorm behouden, op die iets zachtere lijn na.
- **Fout gebleven, met Epics v3-rig:** bij hoofd rechts een kartelige plooi langs de pees links. Bij hoofd links een scherpe vouw boven het sleutelbeen en plooien langs de pees. Bij omhoog een knik onderaan de pees links. v7 is daar nauwelijks beter dan v6.
- **Met de proefrig** zijn die kartels en vouwen weg, ook bij v6. Er blijven zachte huidplooien onder de kaak.

## Wat er nog kan

- **Een nieuwe rig van Epic op v7.** Dat is de logische volgende stap. Pas daarna is te zien of de plooien weg zijn.
- **Meer punten verschuiven helpt nauwelijks.** Als proef liet ik de grens van 0,3 mm los (afwijking tot 1,5 mm). Bij hoofd rechts bleef de rek toen 3,6 en bij hoofd links klapten er nog 26 vlakken om.
- **Als de nieuwe rig ook plooit:** de halscorrecties van het standaardhoofd overnemen, zoals de proefrig doet. Of dat in Unreal werkt, is niet uitgezocht.

## Niet getest

- v7 in MetaHuman of Unreal, een rig van Epic op deze vorm, en de aansluiting op ons lichaam.
- Hoofd scheef en combinaties van standen.
- De kleurkaart en normal map op v7. De punten schoven tot 5,3 mm, dus de kaarten schuiven in de hals mee. Bak ze voor gebruik opnieuw op deze vorm.

## Grenzen

Geen editor, rigaanvraag, aanmelding, download, installatie of git. Het gameproject is niet aangeraakt. Alle 625 bestanden van v2 tot v6 hebben hetzelfde controlegetal als ervoor.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `doel_mond_hals_v3.txt` | Het nieuwe doel, zelfde opmaak als v6 |
| `tussenstappen/meting_doel.txt`, `meting_standen.txt`, `meting_plekken.txt` | Metingen van v7 |
| `tussenstappen/meting_oorzaak.txt`, `meting_rig.txt` | Metingen bij de oorzaak |
| `tussenstappen/tabel_standen.md`, `standen_v7.npz` | Volledige tabel en de berekende standen |
| `tussenstappen/md5_v2_v6_voor.txt` | Controlegetallen van v2 tot v6, vooraf |
| `tussenstappen/s_l.*`, `s_v.*`, `s_vrij.txt` | Tussenstap, gekozen oplossing, en de proef zonder oppervlaktegrens |
| `scripts/metahuman/v7_*.py` | Volgorde: `v7_oorzaak`, `v7_rigcheck`, `v7_lagen`, `v7_plek`, `v7_correctie`, `v7_oplos`, `v7_doel`, `v7_standen`, `v7_plekken`, `v7_beelden`, `v7_rust`. Hulpcode: `v7_basis`, `v7_proefrig` |

`v7_oplos` draaide twee keer: eerst naar `s_l.npy`, daarna met `s_l.npy` als start naar `s_v.npy`. De instellingen staan op de eerste regel van `s_l.txt` en `s_v.txt`.
