# Proef: Tripo-hoofd v1 door MetaHuman Creator (From Custom Mesh)

24 december 2026, desktop, Unreal Engine 5.9. Invoer: `export/hoofd_tripo_v1_mh.fbx`. Vergelijking: de proef van 23 december (`../verslag.md`).

## Uitkomst

**Gelukt, en het gezicht is nauwkeuriger overgenomen dan op 23 december.** Van voren ligt 86% van het gezicht (zonder oren en hals) binnen 0,5 mm van de invoer en 97% binnen 1 mm. Op 23 december was dat 84% en 94%, met een iets andere afbakening.

Dit gaat mis:

1. **Zijn rechteroor is te klein:** 4,3 cm hoog in plaats van 6,0 cm, met een platte bovenkant. Het linkeroor klopt wel (5,7 cm, net als de invoer).
2. **Alle rimpels zijn weg:** voorhoofdslijnen, fronsgroeven, kraaienpoten en huidstructuur. Het hoofd oogt daardoor veel jonger.
3. **De overhangende huid boven de ogen is glad.** De blik is opener dan in het portret.
4. **De hals is versimpeld** en de rand onderaan is scheef: aan zijn rechterschouder loopt een punt uit.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `MHC_tripo_v1_hoofd.obj` | Alle delen als aparte objecten, met UV's. Meter, Z omhoog, kijkt langs -Y, valt samen met de invoer |
| `MHC_tripo_v1_huid.obj` | Alleen de hoofdhuid, met UV's. Deze is bedoeld om op te bakken |
| `mh_*.png`, `invoer_*.png`, `afwijking_*.png` | `voor`, `profiel_rechts`, `driekwart_rechts`. Elk 2000 x 2000, zelfde uitsnede |
| `overzicht.png` | De negen beelden samen |
| `tussenstappen/` | Traceringen, metingen, logs, UV-beeld (`uv_huid.png`) en de fbx uit Unreal |

Bij driekwart staat de camera 30 graden naar zijn rechterkant gedraaid. Wimpers, oogschil, oogrand en speeksel staan niet op de beelden, want zonder hun doorzichtige materiaal zijn dat grijze blokjes. Ze zitten wel in de OBJ.

In het project MHProef staan drie nieuwe assets: `SM_tripo_v1`, `MHC_tripo_v1` en `MHC_tripo_v1_Head`. De scripts staan in `unreal/MHProef/Tools/tripo_v1`.

### Objecten in de OBJ

| Object | Punten | Driehoeken |
|---|---|---|
| `MH_huid` | 24.049 | 48.004 |
| `MH_tanden` | 4.246 | 8.350 |
| `MH_speeksel` | 660 | 1.004 |
| `MH_oogbol_l`, `MH_oogbol_r` | 770 elk | 1.536 elk |
| `MH_oogschil` | 552 | 980 |
| `MH_wimpers` | 2.144 | 1.722 |
| `MH_oogrand` | 268 | 386 |
| `MH_traanheuvel` | 386 | 576 |

### UV's van de huid

- Eén tegel van 0 tot 1, 95% gevuld, geen overlap (geteld op 1024 x 1024), niet gespiegeld. Het gezicht staat rechtop.
- De V-as loopt omhoog, zoals in OBJ en Blender. Unreal telt V omlaag; de export heeft dat al omgezet.
- De punten wijken hoogstens 0,00005 cm af van wat Unreal rechtstreeks geeft. Na teruglezen van de OBJ zijn ook de UV's gelijk.
- Elk ander onderdeel gebruikt zijn eigen 0-1-vlak. Bak dus op `MH_huid` alleen.

## Afstand per zone

Afstand van de invoer tot de MetaHuman-huid in mm, op 40.000 punten, met dezelfde rekenwijze als op 23 december. Ter controle heb ik de oude proef met het nieuwe script nagerekend. De medianen komen op hoogstens 0,09 mm na overeen met het oude verslag.

| Zone | Mediaan 23 dec | Mediaan nu | 95% 23 dec | 95% nu | Oordeel nu |
|---|---|---|---|---|---|
| Schedel | 0,07 | 0,11 | 0,28 | 0,46 | Vrijwel exact |
| Voorhoofd | 0,23 | 0,26 | 1,05 | 1,16 | Vorm goed, vier diepe lijnen weg |
| Wenkbrauwboog | 0,32 | 0,25 | zie noot | 3,07 | Rand goed, fronsgroeven dichtgetrokken |
| Oogleden | 0,90 | 0,34 | zie noot | 1,52 | Lidrand goed, overhangende plooi weg |
| Wallen | 0,28 | 0,29 | 0,95 | 1,28 | Zakken zichtbaar, maar zacht |
| Neus | 0,26 | 0,18 | 1,60 | 0,74 | Zeer goed, ook in profiel |
| Lippen | 0,37 | 0,14 | 0,92 | 0,64 | Zeer goed, hangende mondhoeken blijven |
| Kin | 0,27 | 0,22 | 6,81 | 1,38 | Goed |
| Kaaklijn | 0,39 | 0,36 | 1,93 | 1,39 | Goed, losse huid gladgetrokken |
| Wangen | 0,38 | 0,24 | 1,78 | 1,60 | Holtes blijven, plooien tot bijna 5 mm opgevuld |
| Oren (samen) | 4,78 | 0,81 | 13,11 | 8,96 | Links goed, rechts fout |
| Hals | 0,63 | 0,85 | 21,37 | 13,77 | Vooraan goed op hoofdlijnen, pezen en holtes deels weg. De uitschieters zitten achteraan, zie noot |

Noten:

- De zones liggen 1,9 cm hoger dan op 23 december, omdat dit hoofd hoger staat. Het blijven zelfgekozen banden: lees de cijfers als orde van grootte.
- Op 23 december had de invoer open oogkassen en gaven de ogen uitschieters van 14 mm die niets zeiden. Een deel van de winst bij oogleden en wenkbrauwboog komt dus door de invoer.
- **Oren apart**, met een grovere meting (tot het dichtste punt, dus niet te vergelijken met de tabel): rechts mediaan 2,26 en 95% 10,63 mm, links 1,01 en 3,82 mm.
- **Hals:** de uitschieters boven 8 mm liggen vrijwel allemaal achteraan in de nek, waar de MetaHuman-huid eerder ophoudt dan de invoer. Aan de voorkant ligt 95% binnen ongeveer 4,4 mm (grove meting tot het dichtste punt).
- De schouders zijn niet gemeten. De MetaHuman-huid stopt daar hoger dan de invoer. De grote blauwe vlakken op de kaarten horen daarbij.

## Stappen en handwerk

1. De fbx is geïmporteerd zonder aanpassing: 172.502 punten, 345.000 driehoeken, 143,0 tot 181,0 cm, neus langs +Y. Er zit geen textuur in de fbx, dus de tracering liep op grijs.
2. Beeld voor de tracker gemaakt met een eigen render. Die valt op een pixel na samen met de Unreal-render van 23 december.
3. Tracker zonder venster gedraaid. **Op het grijze hoofd zag hij de ogen als gesloten**, omdat er een gladde bol zit zonder iris.
4. **Handwerk 1:** een donkere iris en pupil op het beeld geschilderd (niet op de mesh). Daarna volgde de tracker de oogleden.
5. **Handwerk 2:** de vier ooglidlijnen op de lidrand gelegd, gemiddeld 4 tot 7 pixels verschoven, hoogstens 15.
6. De mond hoefde niet bijgesteld te worden. De pruillip van 23 december kwam niet terug.
7. Solve als commandlet: `HEAD_ONLY`, `auto_solve`, pijplijn `head_only`.

## Problemen onderweg

- De eerste start van de tracker crashte door een vlag die ik zelf meegaf (`-NoShaderCompile`). Zonder die vlag werkte het. Log: `tussenstappen/log_t2_track_poging1_crash.txt`.
- De app werd tijdens het inlezen van de bestanden een keer afgesloten. Er was toen nog niets gewijzigd.
- "MetaHuman Optional Content" ontbreekt nog steeds. Ik heb niets gedownload.

## Tijd

Ongeveer 20 minuten, van 11.33 tot 11.54 uur. De solve zelf duurde 44 seconden; opstarten en shaders kostten het meest.

## Niet getest

- Rig, knipperen, praten en animatie.
- Het bakken van de normal map.
- Of een tweede solve het rechteroor wel goed krijgt, en waarom dat oor misging.
- Een solve zonder de handcorrectie van de oogleden.
- Zijn linkerprofiel en de achterkant zijn niet bekeken op beeld.

## Advies

Gebruik dit hoofd als basis in plaats van dat van 23 december. Daarna, nog niet getest:

1. Herstel eerst het rechteroor, bijvoorbeeld door het goede linkeroor te spiegelen op hetzelfde puntennetwerk.
2. Bak dan pas de rimpels van de invoer op `MHC_tripo_v1_huid.obj`. Rond het rechteroor en onderaan achter in de nek liggen de oppervlakken 1 cm of meer uit elkaar, dus daar zijn fouten te verwachten.
3. De plooi boven de ogen verandert de omtrek van het oog. Een normal map alleen zal die waarschijnlijk niet terugbrengen.
