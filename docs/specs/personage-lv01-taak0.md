# Level 1-personage, taak 0: Manny's skelet door Blender en terug

> Verslag van 23 dec 2026, gemaakt op de desktop. Hoort bij [`personage-lv01.md`](personage-lv01.md), taak 0. Er is niets gemodelleerd.

## Uitkomst

Manny's skelet gaat van Unreal naar Blender en terug zonder dat de rustpose merkbaar verandert. Na de rondreis wijkt geen enkel bot meer dan 0,00016 cm of 0,00031 graden af van `SKM_Manny_Simple`. De grens was 0,001 cm en 0,01 graden.

De scène in meters (variant a) haalt de controle en is het vertrekpunt voor de modelleur. De variant in centimeters (b) haalt ze ook.

| | Variant a, meters | Variant b, centimeters | Grens |
|---|---|---|---|
| Grootste verschil in plaats, per bot tegenover zijn ouder | 0,000153 cm (`lowerarm_r`) | 0,000194 cm | 0,001 cm |
| Grootste verschil in draai | 0,000308° (`thumb_01_r`) | 0,000832° | 0,01° |
| Grootste verschil in schaal | 0,0000063 (`clavicle_r`) | 0,0000052 | 0,00001 |
| Grootste verschil in plaats, gemeten vanaf de oorsprong | 0,000283 cm (`middle_03_r`) | 0,000173 cm | geen |
| Botten, namen, ouders, volgorde | 89 van 89, alles gelijk | 89 van 89, alles gelijk | |
| Rootbot | `root`, schaal 1 | `root`, schaal 1 | schaal 1 |

Die cijfers komen uit Unreal, na import van de FBX uit Blender op het bestaande skelet `SK_Mannequin`. Het skelet-asset bleef daarbij ongewijzigd: 161 botten voor en na, dezelfde rustpose, het pakket niet als gewijzigd gemarkeerd. De SHA-256 van `SK_Mannequin.uasset` en `SKM_Manny_Simple.uasset` op schijf is gelijk gebleven. De tijdelijke assets zijn verwijderd zonder iets te bewaren.

Wat overblijft aan afwijking komt van Blender zelf. Een bot is daar een kop, een staart en een rol in getallen van 32 bits, en dat geeft ongeveer 0,0001 cm en 0,0003 tot 0,0008 graden. Langere botten veranderen daar niets aan (geprobeerd met 10 en 40 cm).

## Waar alles staat

In de repo:

| Bestand | Wat |
|---|---|
| [`Tools/EditorScripts/manny_export.py`](../../Tools/EditorScripts/manny_export.py) | Exporteert `SKM_Manny_Simple` als FBX (alleen LOD 0, geen animatie) en schrijft `manny_skelet.json` |
| [`Tools/Blender/manny_rondreis.py`](../../Tools/Blender/manny_rondreis.py) | Leest de FBX in Blender, bewaart `manny_basis.blend` en exporteert opnieuw. Bevat `IMPORT_SETTINGS`, `EXPORT_SETTINGS` en `export_for_unreal` voor het latere exportscript van het personage |
| [`Tools/EditorScripts/manny_rondreis_check.py`](../../Tools/EditorScripts/manny_rondreis_check.py) | Importeert de FBX uit Blender tijdelijk op `SK_Mannequin`, vergelijkt elk bot en ruimt op. Bevat `import_on_mannequin` met de importinstellingen |
| [`Tools/EditorScripts/manny_skelet.py`](../../Tools/EditorScripts/manny_skelet.py) | Gedeelde hulpfuncties: botten lezen, vergelijken, maten nemen. Bewaart niets |
| [`docs/referenties/manny-skelet/`](../referenties/manny-skelet/) | Kopie van de drie meetbestanden: `manny_skelet.json` (elk bot met ouder, lokale rusttransformatie en plaats vanaf de oorsprong), `manny_blender.json` en `rondreis_rapport.json` |

Op de desktop, buiten de repo, in `C:\Users\Gebruiker\Claude projects\LV01-personage\manny\`:

| Bestand | Wat |
|---|---|
| `manny_basis.blend` | Vertrekpunt voor de modelleur: scène in meters, de armature `Armature` met 89 botten en de mesh `SKM_Manny_Simple` als maatvoering, beide zonder eigen verplaatsing, draai of schaal. Het tekstblok `LEESMIJ_manny_basis` in het bestand herhaalt de regels hieronder |
| `SKM_Manny_Simple.fbx` | De export uit Unreal |
| `SKM_Manny_rondreis.fbx` | Dezelfde inhoud na Blender, variant a |
| `manny_skelet.json`, `manny_blender.json`, `rondreis_rapport.json`, `manny_export.txt` | De metingen |
| `varianten\` | Beide varianten naast elkaar (`_a` en `_b`) |

De FBX-bestanden en het blend-bestand staan niet in de repo. De mesh van Manny is van Epic en de scripts maken alles in een paar minuten opnieuw.

## Manny in cijfers

Manny staat in A-pose. In Unreal kijkt hij langs +Y, in Blender langs −Y, met zijn linkerkant op +X en de vloer op z = 0. De lijn van schoudergewricht naar pols maakt 41 graden met de verticaal.

| Maat | Centimeter |
|---|---|
| Kruin van de mesh | 180,52 |
| Laagste punt van de mesh | −0,02 |
| Schouderbreedte, tussen de gewrichten `upperarm_l` en `upperarm_r` | 38,02 |
| Armlengte, van `upperarm` over `lowerarm` tot `hand` | 55,02 (bovenarm 27,77, onderarm 27,25) |
| Beenlengte, van `thigh` over `calf` tot `foot` | 85,56 (bovenbeen 43,34, onderbeen 42,22) |
| Bekkenhoogte (`pelvis`) | 95,90 |
| Hoogte van het heupgewricht (`thigh`) | 93,54 |
| Hoogte van het schoudergewricht (`upperarm`) | 143,58 |
| Hoogte van het bot `head` | 162,58 |
| Enkelhoogte (`foot`) | 8,24 |
| Heupbreedte, tussen `thigh_l` en `thigh_r` | 19,94 |
| Afstand tussen `clavicle_l` en `clavicle_r` | 2,86 |
| Breedte van de mesh, van hand tot hand | 110,87 |
| Diepte van de mesh | 42,49 |

Links en rechts zijn gelijk tot op 0,001 cm. De mesh telt in Unreal 48.705 vertices in LOD 0, drie LOD's en twee materialen (`M_HeadLegs`, `M_Torso`). In Blender zijn het 46.098 vertices en 92.178 driehoeken, omdat de FBX punten deelt die Unreal splitst op een naad in de UV's of de normalen.

Het referentiebord (`Tools/Blender/lv01/referentiebord.py`) rekent met 1,83 m van haarpunt tot zool. Manny's kruin ligt op 1,805 m.

## De 89 botten

In de volgorde van Unreal, met het nummer van het bot. Inspringen toont de ouder.

```
 0  root
 1    pelvis
 2      spine_01
 3        spine_02
 4          spine_03
 5            spine_04
 6              spine_05
 7                neck_01
 8                  neck_02
 9                    head
10                clavicle_l
11                  upperarm_l
12                    lowerarm_l
13                      lowerarm_twist_02_l
14                      lowerarm_twist_01_l
15                      hand_l
16                        index_metacarpal_l
17                          index_01_l
18                            index_02_l
19                              index_03_l
20                        middle_metacarpal_l
21                          middle_01_l
22                            middle_02_l
23                              middle_03_l
24                        thumb_01_l
25                          thumb_02_l
26                            thumb_03_l
27                        pinky_metacarpal_l
28                          pinky_01_l
29                            pinky_02_l
30                              pinky_03_l
31                        ring_metacarpal_l
32                          ring_01_l
33                            ring_02_l
34                              ring_03_l
35                    upperarm_twist_01_l
36                    upperarm_twist_02_l
37                clavicle_r
38                  upperarm_r
39                    lowerarm_r
40                      lowerarm_twist_02_r
41                      lowerarm_twist_01_r
42                      hand_r
43                        pinky_metacarpal_r
44                          pinky_01_r
45                            pinky_02_r
46                              pinky_03_r
47                        ring_metacarpal_r
48                          ring_01_r
49                            ring_02_r
50                              ring_03_r
51                        middle_metacarpal_r
52                          middle_01_r
53                            middle_02_r
54                              middle_03_r
55                        index_metacarpal_r
56                          index_01_r
57                            index_02_r
58                              index_03_r
59                        thumb_01_r
60                          thumb_02_r
61                            thumb_03_r
62                    upperarm_twist_01_r
63                    upperarm_twist_02_r
64      thigh_r
65        calf_r
66          foot_r
67            ball_r
68          calf_twist_02_r
69          calf_twist_01_r
70        thigh_twist_01_r
71        thigh_twist_02_r
72      thigh_l
73        calf_l
74          foot_l
75            ball_l
76          calf_twist_02_l
77          calf_twist_01_l
78        thigh_twist_01_l
79        thigh_twist_02_l
80    ik_foot_root
81      ik_foot_l
82      ik_foot_r
83    ik_hand_root
84      ik_hand_gun
85        ik_hand_l
86        ik_hand_r
87    interaction
88    center_of_mass
```

De mesh weegt op 74 van die botten. Vijftien dragen geen vertices: `root`, de zeven IK-botten, `interaction`, `center_of_mass`, en ook `spine_05`, `upperarm_l`, `upperarm_r`, `thigh_l` en `thigh_r`. Bovenarm en bovenbeen zijn bij Manny volledig gewogen op hun twistbotten.

## Wat `SK_Mannequin` meer heeft

Het skelet-asset telt 161 botten, 72 meer dan de Simple-mesh gebruikt. Het zijn correctiebotten voor spieren en gewrichten, plus de wapenbotten `weapon_l` en `weapon_r`. Geen enkel bot van de mesh ontbreekt in het skelet, en de 89 gedeelde botten hebben in het skelet exact dezelfde rustpose.

Per kant (`_l` en `_r`), met de ouder ervoor:

| Ouder | Extra botten |
|---|---|
| `clavicle` | `clavicle_out`, `clavicle_scap` |
| `upperarm` | `upperarm_correctiveRoot`, met daaronder `upperarm_bck`, `upperarm_fwd`, `upperarm_in`, `upperarm_out` |
| `upperarm_twist_01` | `upperarm_twistCor_01` |
| `upperarm_twist_02` | `upperarm_twistCor_02`, `upperarm_bicep`, `upperarm_tricep` |
| `lowerarm` | `lowerarm_correctiveRoot`, met daaronder `lowerarm_in`, `lowerarm_out`, `lowerarm_fwd`, `lowerarm_bck` |
| `hand` | `wrist_inner`, `wrist_outer`, `weapon` |
| `thigh` | `thigh_correctiveRoot`, met daaronder `thigh_fwd`, `thigh_bck`, `thigh_in`, `thigh_out`, `thigh_fwd_lwr`, `thigh_bck_lwr` |
| `thigh_twist_01`, `thigh_twist_02` | `thigh_twistCor_01`, `thigh_twistCor_02` |
| `calf` | `calf_correctiveRoot`, met daaronder `calf_knee`, `calf_kneeBack` |
| `calf_twist_02` | `calf_twistCor_02` |
| `foot` | `ankle_fwd`, `ankle_bck` |

Dat zijn 34 botten per kant. De laatste vier hangen onder `spine_05`: `clavicle_pec_l`, `clavicle_pec_r`, `spine_04_latissimus_l` en `spine_04_latissimus_r`.

## De instellingen die de controle halen

Ze staan als constanten in de scripts. Dit is de korte versie.

Import in Blender (`IMPORT_SETTINGS`): `automatic_bone_orientation=False`, hoofdas van het bot Y, tweede as X, `ignore_leaf_bones=False`, `force_connect_children=False`, `use_prepost_rot=True`, `bake_space_transform=False`, `global_scale=1.0`, geen animatie. Blender verandert de assen van de botten dan niet.

Na de import zet het script drie dingen recht:

- Blender maakt van het rootbot het armature-object, waardoor `root` als bot verdwijnt. Het script zet `root` terug als bot in de oorsprong en hangt `pelvis` en de andere kinderen eronder.
- De FBX van Unreal heeft een leeg object met schaal 0,01 boven alles. Het script rekent die schaal in de data zelf en verwijdert het lege object. Armature en mesh houden geen eigen transformatie over.
- Elk bot krijgt de matrix uit `manny_skelet.json`. Dat brengt de afwijking van de import (0,00044 cm) terug naar 0,00006 cm.

Export uit Blender (`EXPORT_SETTINGS`, via `export_for_unreal`): `apply_scale_options="FBX_SCALE_NONE"`, `apply_unit_scale=True`, `global_scale=1.0`, `axis_forward="Y"`, `axis_up="Z"`, `bake_space_transform=False`, hoofdas Y, tweede as X, `armature_nodetype="NULL"`, `add_leaf_bones=False`, `use_armature_deform_only=False`, `bake_anim=False`, `use_mesh_modifiers=False`, `mesh_smooth_type="FACE"`. Daarbij horen drie voorwaarden die de functie zelf regelt:

- De scène staat tijdens de export op unit scale 0,01. Een scène in meters gaat via tijdelijke kopieën die honderd keer groter zijn; de eigen objecten blijven onaangeroerd.
- Het armature-object heet `Armature`. Unreal slaat een leeg object met die naam over. Met een andere naam wordt het een extra rootbot.
- De armature staat in rustpose.

De FBX die zo ontstaat heeft dezelfde asinstellingen als de export van Unreal en `UnitScaleFactor` 1.

Import in Unreal (`IMPORT_OPTIONS` en `MESH_IMPORT_OPTIONS`, via `import_on_mannequin`): als skeletal mesh op het bestaande skelet `SK_Mannequin`, zonder animaties, materialen, textures of physics asset. Voor de mesh: `update_skeleton_reference_pose=False`, `use_t0_as_ref_pose=True`, `import_meshes_in_bone_hierarchy=True`, `convert_scene=True`, `convert_scene_unit=False`, `force_front_x_axis=False`, `import_uniform_scale=1.0`, normalen uit het bestand. In UE 5.9 loopt deze import via Interchange.

## Regels voor de modelleur

1. Het armature-object blijft `Armature` heten.
2. Verplaats, draai, hernoem of verwijder geen bot van Manny. De botten wijzen in Blender niet langs het lichaamsdeel, want ze houden de assen die ze in Unreal hebben. Wie ze rechtzet, verandert de rustpose.
3. Een extra bot hangt onder een bot van Manny of onder een ander extra bot, nooit tussen twee botten van Manny in.
4. Objecten die naar Unreal gaan, hebben geen eigen verplaatsing, draai of schaal.
5. Exporteer met `manny_rondreis.export_for_unreal(pad, armature, meshes)`.

## Wat misliep en wat niet is nagekeken

- De eerste rondreis faalde met 88 botten: het rootbot was weg (zie hierboven). Opgelost in het script.
- Unreal keurt de bind pose af die Blender in de FBX schrijft. Interchange meldt dan "Imported skeleton has some invalid bind poses" en neemt de pose op tijdstip nul. De cijfers zijn in beide gevallen gelijk. De controle zet daarom `use_t0_as_ref_pose=True`: het script kiest die pose dan zelf en de waarschuwing blijft weg. De export gebeurt altijd in rustpose, zodat de pose op tijdstip nul de rustpose is. Waarom de FBX SDK de bind pose afkeurt, heb ik niet gevonden: de matrices in het bestand kloppen tot op 0,00002.
- De rondreis is alleen in rustpose gemeten: botten, begrenzing van de mesh, aantal vertices. Skinning in beweging is niet getest. Dat hoort bij taak 9.
- Extra botten zijn niet getest. Een mesh met botten die `SK_Mannequin` niet kent, zal bij import het skelet-asset willen uitbreiden. Hoe dat loopt met de schort en de arm, is nog uit te zoeken voor taak 9 of 11.
- De botten zijn in het blend-bestand met getallen nagekeken en niet met het oog. In een render zie je alleen de mesh: rechtop, in A-pose, voeten op de vloer.
- Bij het inlezen van de FBX van Unreal meldt Blender "could not find any file path" voor een lege texture (`EnvSamplerTex`). Dat heeft geen gevolg; het script verwijdert de afbeeldingen.
- `manny_basis.blend` openen in Jonas' gewone Blender toont fouten van eigen add-ons (CloudRig bij Rigify, de module `bgl`). Die komen niet van dit bestand. Met `--factory-startup` zijn ze er niet.
- Het referentiebord op schaal uit de taakomschrijving is niet hier gemaakt. Dat staat intussen in `Tools/Blender/lv01/referentiebord.py`.

## MetaHuman in de installatie van UE 5.9

De plugins staan in `Engine\Plugins`. Onder `MetaHuman\`: MetaHumanAnimationTools, MetaHumanAnimator, MetaHumanCalibrationProcessing, MetaHumanCharacter, MetaHumanCoreML, MetaHumanCoreTechLib, MetaHumanCrowd, MetaHumanLiveLink en MetaHumanSDK. Daarnaast `Animation\DNACalib`, `Animation\RigLogic`, `Experimental\MetaHuman`, `Experimental\LiveLinkFaceImporter` en `Experimental\RigLogicUAF`. MetaHumanCoreML heeft geen map met binaries. Er is geen plugin aangezet en het `.uproject` is niet gewijzigd.

## Opnieuw draaien

Sluit eerst de Unreal Editor. Blender met een venster mag open blijven. De drie stappen na elkaar, in PowerShell vanuit de repo:

```powershell
$ue = "D:\Programma's\Unreal Engine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$project = "$PWD\RobotRoguelite.uproject"
& $ue $project -run=pythonscript "-script=$PWD\Tools\EditorScripts\manny_export.py" -unattended -nullrhi -nosplash -nosound
& "D:\Programma's\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python Tools\Blender\manny_rondreis.py -- --variant beide --kies a
& $ue $project -run=pythonscript "-script=$PWD\Tools\EditorScripts\manny_rondreis_check.py" -unattended -nullrhi -nosplash -nosound
```

De eerste schrijft `manny_export.txt` met `PASS` of `FAIL`. De tweede drukt per variant een regel `[manny] variant a: PASS ...` af. De derde schrijft `rondreis_rapport.json` en eindigt met een fout als een bot buiten de grens valt. De twee stappen in Unreal duren elk ongeveer twintig seconden; de eerste start van Unreal na een herstart van de pc duurt enkele minuten. Zet `$env:RR_MANNY_FBX` op een lijst van paden, gescheiden door puntkomma's, om meer bestanden in één keer te controleren.

De laatste run van 23 dec 2026, met beide varianten in `RR_MANNY_FBX`:

```
[manny] variant a: PASS, 89 botten, grootste afwijking 6.333e-05 cm (calf_r), 2.457e-04 graden (middle_02_r), hoogte 1.8054 eenheden
[manny] variant b: PASS, 89 botten, grootste afwijking 2.356e-04 cm (lowerarm_r), 8.319e-04 graden (upperarm_twist_01_r), hoogte 180.5439 eenheden
[manny] gekozen: variant a
[manny] PASS {'a': True, 'b': True}

LogPython: [manny] rondreis PASS: [{'bestand': 'SKM_Manny_rondreis.fbx', 'geslaagd': True, 'translatie_cm': 0.0001533958573606891, 'rotatie_graden': 0.000308411890594401, 'schaal': 6.25848770163806e-06, 'component_cm': 0.00028278851021420337}, {'bestand': 'SKM_Manny_rondreis_b.fbx', 'geslaagd': True, 'translatie_cm': 0.00019356731648735644, 'rotatie_graden': 0.0008323040582364281, 'schaal': 5.245208740234375e-06, 'component_cm': 0.00017347007208260183}]
```
