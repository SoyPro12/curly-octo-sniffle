# Hoofd LV01 (v3) met Epics gezichtsrig

24 december 2026, desktop, Unreal Engine 5.9, project `unreal/MHProef`, personage `/Game/Proef/MHC_tripo_v1_v3`.

## Uitkomst

1. **Epics rig zit op het hoofd.** Gewrichten en blendshapes, bewaard in het personage en weggeschreven als `MHC_tripo_v1_v3_Head.dna` (56 MB).
2. **De vorm is niet verschoven.** Elk van de 24.049 huidpunten ligt in rust binnen 0,001 mm van het doel.
3. **De ogen gaan volledig dicht met alleen `eyeBlink`.** Met de proefrig bleef een spleet tot 0,67 mm open.
4. **De mondhoeken blijven de zwakke plek.** Bij de glimlach is Epics rig beter dan de proefrig. Bij mond open is het verschil klein en bij "oo" is de grootste rek zelfs iets hoger.
5. **Het personage is nog niet compleet te bouwen.** Unreal meldt dat de textures ontbreken: "use Download Texture Sources". Dat heb ik niet gedaan.

Beelden: `overzicht.png` (alle standen) en `vergelijk_proefrig_epic.png` (proefrig naast Epics rig).

## De aanvraag

- MetaHuman Core Data staat in de enginemap van UE 5.9, `Plugins/MetaHuman/MetaHumanCharacter/Content/Optional` (5,8 GB, 1.816 bestanden). De launcher toont geen apart versienummer; het hoort bij de installatie van 5.9.0.
- Eén aanvraag, om 17:36. Jonas meldde zich zelf aan om 17:36, de rig was toegepast om 17:39. Volgens Unreal duurde het 96 seconden.
- Samen met de twee mislukte pogingen van vanmiddag is de vorm van dit hoofd volgens de broncode drie keer naar Epic verstuurd.
- De dienst vroeg niets extra: geen betaling, geen download, geen ander account.
- De rig bevat 870 gewrichten, 263 besturingen, 782 blendshapekanalen.

## Ligt de neutrale huid nog op het doel?

Gemeten op het personage nadat het in een nieuwe editor vers van schijf geladen was.

| Onderdeel | Mediaan | 95% | Grootste |
|---|---|---|---|
| Huid | 0,0005 mm | 0,0007 | 0,0009 |
| Tanden | 0,0000 | 0,0000 | 0,0000 |
| Oogbollen | 0,0005 | 0,0007 | 0,0008 |
| Speeksel, traanheuvel | hoogstens 0,0007 | 0,0014 | 0,0017 |
| Oogrand | 0,04 | 0,11 | 0,16 |
| Oogschil | 0,04 | 0,28 | 0,46 |
| Wimpers | 0,13 | 0,44 | 0,62 |

Dit zijn dezelfde waarden als voor de rig. De neutrale huid staat in `MHC_tripo_v1_v3_epic_teruggelezen.obj` en wijkt hoogstens 0,0015 mm af van `MHC_tripo_v1_huid_v3.obj` (afronding).

## Proefrig naast Epics rig

Zelfde hoofd, zelfde besturingen, zelfde camera's.

**Ogen.** Oogopening ter hoogte van de iris, en de grootste spleet over het hele oog, in mm.

| Stand | Proefrig rechts | Epic rechts | Proefrig links | Epic links |
|---|---|---|---|---|
| Neutraal | 8,67 / 8,94 | 8,67 / 8,94 | 8,44 / 8,50 | 8,44 / 8,50 |
| Ogen dicht, alleen `eyeBlink` | 0,17 / 0,50 | **0 / 0** | 0 / 0,67 | **0 / 0** |
| Ogen dicht, met `eyeLowerLidUp` | 0 / 0 | 0 / 0 | 0 / 0,28 | **0 / 0** |
| Mond open | 8,67 / 8,94 | 8,67 / 8,94 | 8,44 / 8,50 | 8,44 / 8,50 |
| Wenkbrauwen omlaag | 5,50 / 5,61 | 5,94 / 5,89 | 4,50 / 4,72 | 4,78 / 4,94 |
| Rustuitdrukking | 5,50 / 5,56 | 5,28 / 5,33 | 5,22 / 5,44 | 5,11 / 5,17 |
| Glimlach | 7,06 / 7,22 | 7,11 / 7,33 | 6,72 / 6,67 | 6,89 / 6,83 |
| "Oo" | 8,67 / 8,94 | 8,67 / 8,94 | 8,44 / 8,50 | 8,44 / 8,50 |
| Kijkt naar links | 5,33 / 8,56 | 5,33 / 8,67 | 7,61 / 8,50 | 7,61 / 8,33 |

Met Epics rig is er bij gesloten ogen ook van 30 graden links en rechts geen oogbol te zien (0,0 mm2).

**Vervorming.** Hoeveel keer de sterkst uitgerekte rand langer wordt, en hoeveel vlakken omklappen. Neutraal is overal 1,00 en 0.

| Stand | Plek | Proefrig | Epics rig | Epics rig op zijn standaardhoofd* |
|---|---|---|---|---|
| Mond open | mondhoeken | 13,8 keer, 85 vlakken | 12,7 keer, 79 vlakken | 3,7 keer, 2 vlakken |
| Glimlach | mondhoeken | 6,4 keer, 128 vlakken | **4,2 keer, 92 vlakken** | 2,0 keer, 0 vlakken |
| "Oo" | mondhoeken | 5,8 keer, 15 vlakken | 7,1 keer, 16 vlakken | 1,9 keer, 0 vlakken |
| Ogen dicht, alleen `eyeBlink` | oogleden | 5,2 keer, 396 vlakken | 7,1 keer, 245 vlakken | 2,5 keer, 429 vlakken |
| Ogen dicht, met `eyeLowerLidUp` | oogleden | 5,2 keer, 458 vlakken | 7,1 keer, 343 vlakken | 2,5 keer, 471 vlakken |
| Wenkbrauwen omlaag | oogleden | 3,1 keer, 0 vlakken | 3,0 keer, 0 vlakken | 2,2 keer, 0 vlakken |
| Rustuitdrukking | oogleden | 1,5 keer, 6 vlakken | 2,1 keer, 8 vlakken | 1,4 keer, 0 vlakken |
| Mond open | hals | 1,05 keer | 1,23 keer | 1,05 keer |
| Mond open | rechteroor | 1,07 keer | 1,19 keer | 1,03 keer |

\* Zonder blendshapes: het bestand van het standaardhoofd bevat er geen.

**Kijken naar links:** linkeroog 42,5 graden (proefrig 42,4), rechteroog 37,5 graden (37,7). Bij Epics rig kijken de ogen er 2,5 tot 2,9 graden bij omhoog, bij de proefrig niet.

## Wat je op de beelden ziet

- **Ogen dicht:** beide leden sluiten over de hele breedte. In het linker bovenlid zit een klein ruw randje, alleen zichtbaar van dichtbij (`tussenstappen/detail_vergelijk_ogen_mondhoek.png`, onderste rij). Met de proefrig was daar ook al een streepje.
- **Mond open:** de buitenste mondhoeken blijven als plooi dicht, net als bij de proefrig. De opening is daardoor smaller dan de mond. Ik zie geen gat.
- **Glimlach:** de mondhoeken gaan hoger mee omhoog en de tanden komen gelijkmatiger bloot dan met de proefrig.
- Omdat Epics eigen rig bij de mondhoeken bijna dezelfde plooi geeft, ligt de oorzaak waarschijnlijk in de vorm of de puntverdeling van ons hoofd daar, en niet in de proefrig. Dat heb ik niet verder uitgezocht.

## Hoe de standen berekend zijn

- De beelden en de tabellen komen uit `rig.py`, eigen code die Epics DNA narekent, blendshapes inbegrepen.
- Daarna heb ik alle negen standen ook in Unreal zelf laten berekenen, met Epics `ABP_Face_PostProcess` (RigLogic), en punt per punt vergeleken. Grootste verschil op de huid: 0,33 mm, bij een beweging tot 21 mm. In 99% van de huidpunten is het hoogstens 0,16 mm (`tussenstappen/meting_unreal_tegen_rigpy.txt`).
- Ook met de punten uit Unreal zijn de ogen in beide gesloten standen volledig dicht (`tussenstappen/meting_epic_eind.txt`).
- Bij die vergelijking telt 97% van de punten mee. De rest valt in rust samen met een ander punt en is niet te koppelen.

## Niet getest

- Beweging en spraak: dit zijn losse standen.
- Huid, textures en materialen. Wimpers en andere doorzichtige delen zijn niet getekend.
- Hoofd draaien, en de aansluiting op een lichaam. De hals van dit hoofd sluit niet aan op het standaardlichaam (zie het verslag van v2).
- De lagere detailniveaus (LOD 1 en verder).

## Advies

1. Pak de mondhoeken aan in de vorm van het hoofd, vooral waar de rand het sterkst rekt. Daarna is wel een nieuwe rigaanvraag nodig.
2. Bekijk bij dezelfde ronde het ruwe randje in het linker bovenlid.
3. Voor een compleet personage in Unreal zijn textures nodig. Dat kan via "Download Texture Sources" van Epic of met eigen textures. Die keuze is aan Jonas.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `MHC_tripo_v1_v3_Head.dna` | Epics rig |
| `MHC_tripo_v1_v3_epic_teruggelezen.obj` | Neutrale huid uit het personage met rig |
| `overzicht.png`, `vergelijk_proefrig_epic.png` | De bladen |
| 27 losse PNG's | Negen standen, `_voor`, `_profiel_rechts` en `_driekwart_rechts` |
| `tussenstappen/meting_*.txt` | Alle metingen |
| `tussenstappen/MHC_tripo_v1_v3_zonder_rig.uasset` | Het personage van voor de rig, om terug te zetten |
| `scripts/metahuman/v3_*.py` | De scripts. `v3_editor_start.py` vraagt een nieuwe rig aan bij Epic: niet zomaar draaien |

`MHC_tripo_v1_v3.uasset` is gewijzigd (nu 51 MB, met rig). Alle andere assets in MHProef zijn gelijk gebleven (controlegetallen kloppen). In de mappen van dit project staan geen wachtwoorden of tokens; de accountnaam heb ik uit het log gehaald. Windows bewaart wel aanmeldgegevens onder de naam "eos" in Referentiebeheer. Of die van deze aanmelding zijn, heb ik niet nagekeken. Niets gekocht, zelf gedownload, gecommit of gepusht.
