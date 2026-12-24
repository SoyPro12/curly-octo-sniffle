# Hoofd LV01 (v5): mondhoeken van v4 en een nieuwe onderrand van de hals

24 december 2026, desktop, Unreal Engine 5.9, project `unreal/MHProef`, personage `/Game/Proef/MHC_tripo_v1_v5` (zonder rig).

## Uitkomst

1. **MetaHuman neemt de nieuwe halsvorm volledig aan.** Vers van schijf gelezen ligt geen enkel huidpunt verder dan 0,001 mm van het doel, ook de 1.255 halspunten niet. Er springt niets terug en de rest van het hoofd vervormt niet mee.
2. **De rand zelf is niet overal mooi.** Dat zit in het doelbestand, niet in MetaHuman. Zie "Aandachtspunten in de vorm".
3. **Er is geen rig aangevraagd.** v5 staat klaar, zonder rig.

Beeld: `vergelijk_hals_v4_v5.png` (v4 boven, v5 onder: voor, opzij, achter, driekwart, met dezelfde uitsnede).

## Werkwijze

Dezelfde weg als v3 en v4: een kopie van `MHC_tripo_v1_v2`, daarin `doel_mond_hals.txt` met `fit_state_to_target_vertices` (`MetaHumanAlignmentOptions.NONE`, `adapt_neck=False`, `disable_high_frequency_delta=True`), bewaren, Unreal sluiten en in een nieuwe start teruglezen.

## Het doelbestand

| Controle | Uitkomst |
|---|---|
| Regels | 33.845 |
| Anders dan v4 | 1.255, allemaal huid van de hals |
| Anders dan v3 bij de mond | 4.020, zoals in v4; geen overlap met de hals |
| Tanden, ogen en overige delen | gelijk aan v4 |
| Verschuiving van de halspunten | mediaan 1,9 mm, 95% onder 12,2 mm, grootste 25,6 mm |
| Punten op de open onderrand | 92, waarvan 88 verschoven |

## Teruggelezen van schijf

Afstand tot het doel, in mm:

| Deel | Mediaan | 95% | Grootste |
|---|---|---|---|
| Huid, alles (24.049 punten) | 0,0005 | 0,0007 | 0,0010 |
| Halspunten (1.255) | 0,0005 | 0,0007 | 0,0008 |
| Open onderrand (92) | 0,0005 | 0,0007 | 0,0008 |
| Mondpunten (4.020) | 0,0005 | 0,0007 | 0,0009 |
| Tanden | 0,0000 | 0,0000 | 0,0000 |
| Oogbollen | 0,0005 | 0,0007 | 0,0008 |

* De huid buiten de hals ligt hoogstens 0,001 mm van v4.
* Oogschil, wimpers en oogrand wijken tot 0,62 mm af van het doelbestand. Die delen berekent MetaHuman zelf. Ze liggen hoogstens 0,001 mm van dezelfde delen in v4, dus dit is niet nieuw.

## Aandachtspunten in de vorm

* **Inham in de rand bij de rechterschouder** (zijn rechts). De onderrand springt daar naar binnen; in v4 liep hij recht door. Dit is waar de punten het verst verschoven.
* **De onderrand aan de voorkant is licht gekarteld**, met trapjes van een paar punten.
* **Knikje op de rug van de rechterschouder**, zichtbaar in het silhouet van voren.
* Tegenover v4 zijn 2 van de 2.561 halsvlakken omgeklapt en 23 meer dan 45 graden gedraaid. De randen tussen buurpunten zijn 0,10 tot 7,5 keer zo lang als in v4. Een rig rekt zulke samengeknepen plekken makkelijk uit, zoals eerder bij de mondhoeken.

Uitvergroting: `tussenstappen/hals_dichtbij.png` (boven v4, onder v5). Ik raad aan deze plekken na te kijken voor de rig wordt aangevraagd, want daarna ligt de vorm vast.

## Niet getest

* **Aansluiting op ons eigen lichaam.** Dat staat niet in dit project. Op het standaardlichaam in MetaHuman sluit de rand niet aan: afstand tot het dichtstbijzijnde lichaamspunt mediaan 8,6 mm, grootste 36,5 mm (v4: 5,2 en 37,1).
* Een rig op deze vorm, en dus ook elke beweging van hals of gezicht.
* De kleurkaart en normal map op v5. De UV's zijn gelijk, maar de punten zijn verschoven, dus de kaarten schuiven daar mee.
* Bouwen (assembly) met v5.

## Grenzen

Er ging geen aanvraag naar Epic. Foutrapporten en gebruiksgegevens stonden uit; elk script controleerde dat bij de start. Er kwamen geen foutrapporten bij op schijf. Niets gekocht, gedownload, gecommit of gepusht. `MHC_tripo_v1_v2`, `_v3`, `_v3_huid`, `_v4`, de proefrigs en `LV01_huid` zijn ongewijzigd (controlegetallen gelijk).

## Bestanden

| Bestand | Inhoud |
|---|---|
| `doel_mond_hals.txt` | Het doel, 33.845 punten in cm |
| `vergelijk_hals_v4_v5.png`, `neutraal_*.png` | Beelden, uit de teruggelezen vorm, met eigen rendercode |
| `tussenstappen/meting_eind.txt`, `meting_doel.txt` | De metingen |
| `unreal/MHProef/Content/Proef/MHC_tripo_v1_v5.uasset` | Het personage |
| `scripts/metahuman/v5_*.py` | Volgorde: `v5_doel_na`, `v5_start v5_ue_hals`, `v5_start v5_ue_herladen`, `v5_eind`, `v5_beelden`, `v5_dichtbij` |
