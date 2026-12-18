# Spec: beweging van de speler op GASP met Motion Matching

Status: gebouwd op 18 dec 2026 (Jonas: "lets go"), branch `claude/gasp-motion-matching`. Wacht op Jonas' speeltest in de editor. Uitkomst en afwijkingen: zie "Resultaat" onderaan.

## Waarom

Vloeiendheid is Jonas' hoogste prioriteit. Lopen, starten, stoppen, keren en draaien bepalen het gevoel het meest, en de Game Animation Sample (GASP) is de vaste eerste animatiebron (zie `docs/projectomschrijving.md`). Dit haalt het locomotion-deel van fase 7 naar voren; de animatieset per robotniveau en de UAF-overstap blijven in fase 7.

## Afgesproken grenzen (uit de thread van 18 dec 2026)

- Alleen de animaties die nodig zijn: stilstaan, wandelen en rennen (starts, stops, loops, pivots, draaien ter plaatse), en springen en landen. Geen crouch, sprint-varianten, traversal, Mover of interacties. Mik op hoogstens ongeveer 500 MB extra LFS; meet de grootte vóór de commit en meld ze.
- Bouw het zo dat het in fase 7 naar UAF kan: de databases en de chooser zijn assets, de keuzelogica zit niet verspreid in de graph.
- Aanvallen blijven montages met Motion Warping bovenop het lopen. De overgang naar een slag en terug moet zonder knip; de draai-aanvallen van fase 3 blijven werken.
- Level 1 (PR 26, traag en mank) krijgt later eigen animaties; niets hier mag dat blokkeren.

## Bronnen

- GASP-project (lokaal, niet in de repo): `C:\Users\Gebruiker\Documents\Unreal Projects\GameAnimationSample`. Databases: `Content/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Dense/PSD_Dense_*`, chooser `CHT_PoseSearchDatabases_Dense`. Voorbeeld-ABP: `Content/Blueprints/SandboxCharacter_CMC_ABP` (Character Movement Component, niet Mover).
- Retarget: `Tools/EditorScripts/gasp_retarget.py` (UEFN_Mannequin naar `SK_Mannequin` met `RTG_UEFN_to_UE5_Mannequin`, notifies eruit, curve-compressie gezet). De 104 animaties in `Content/GASP/` komen daar al uit.
- Pose Search en Chooser zijn plugins in UE 5.9; kijk in `docs/referenties/ue-5-9-release-notes.md` wat er veranderde.

## Stappen

1. In het GASP-project bepalen welke databases en animaties de CMC-versie echt gebruikt voor stand/walk/run/jump; de lijst en de grootte vastleggen in deze spec.
2. Die animaties retargeten met `gasp_retarget.py` (uitbreiden waar nodig) en de Pose Search Schema/Databases in het Game-project aanmaken met een editorscript (geen handwerk in `.uasset`).
3. De Animation Blueprint van de speler: locomotion via Motion Matching (Pose Search-node of blend stack met de chooser), met de trajectory uit de Character Movement Component; de montage-slot voor aanvallen blijft. Instellingen van de beweging (snelheden, rotatie) zo afstemmen dat ze bij de animaties passen.
4. Tests (Automation, zoals in `Source/RobotRogueliteTests`): de speler loopt, stopt en keert zonder dat de voeten meer dan een paar cm glijden; een aanval start uit het lopen en het lopen hervat na de aanval; alle bestaande tests blijven groen (nu 103). Het UAF-proefpersonage blijft draaien.
5. Build en tests met `Tools\build-and-test.ps1`, docs bijwerken (`projectomschrijving.md`, roadmap fase 7, `hulpmiddelen.md`), vault-update, PR openen.

## Klaar-check

- Build slaagt, alle tests groen, met nieuwe tests voor lopen, stoppen en de overgang naar een aanval.
- Voetglijden gemeten en gemeld.
- Extra LFS-grootte gemeten en gemeld.
- Jonas speelt het in de editor en zegt of het vloeiend voelt.

## Resultaat (18 dec 2026)

### Welke animaties

De CMC-versie van GASP kiest haar databases met de chooser `CHT_PoseSearchDatabases_Dense`. Voor stilstaan, wandelen, rennen en springen zijn dat 19 databases met samen 464 unieke animaties. Zes eigen databases groeperen ze per toestand; elk heeft een kopie van het GASP-schema, op `SK_Mannequin`:

| Database | Schema | Animaties | Bron (GASP Dense) |
|---|---|---|---|
| `PSD_RR_Idle` | `PSS_RR_Idle` | 2 | Stand_Idles |
| `PSD_RR_Moving` | `PSS_RR_Default` | 386 | Walk/Run Loops, Starts, Pivots, SpinTransition, Stand_TurnInPlace |
| `PSD_RR_Stopping` | `PSS_RR_Stop` | 46 | Walk/Run Stops |
| `PSD_RR_InAir` | `PSS_RR_Jump` | 21 | Jumps |
| `PSD_RR_LandLight` | `PSS_RR_Jump` | 18 | Idle/Walk/Run Lands_Light |
| `PSD_RR_LandHeavy` | `PSS_RR_Jump` | 17 | Idle/Walk/Run Lands_Heavy |

Grootte: 464 animaties, 473,8 MB in `Content/GASP`. Daarvan stonden er 85 al in de repo; nieuw zijn 379 animaties plus de schema's, databases, `PSN_RR_All`, `DA_RR_LocomotionSet` en `ABP_PlayerMotionMatching`: 391 bestanden, 382 MB (364 MiB) extra LFS. Dat is onder de grens van 500 MB.

### Hoe het werkt

- `URRLocomotionSet` (`DA_RR_LocomotionSet`): de databases per toestand (Idle, Moving, Stopping, InAir, LandLight, LandHeavy), de drempels van de keuze, en de instellingen die GASP in zijn AnimBlueprint heeft: blendtijden van Motion Matching, halfwaardetijden van de wortel en de plant- en interpolatie-instellingen van Foot Placement (gewoon en bij stoppen). `SelectState` is zuiver en getest.
- `URRLocomotionAnimInstance` leest de Character Movement Component, kiest de toestand en rekent alles uit wat de graph leest. De AnimGraph van `ABP_PlayerMotionMatching` volgt GASP: Motion Matching -> DefaultSlot (aanvallen) -> Offset Root Bone -> RemapCurves (contactcurves naar voetsnelheid) -> Copy Bone (voet naar IK-voetbot) -> Foot Placement -> Leg IK -> Pose History met een trajectory uit de CMC. De graph staat als DSL in `motion_matching_assets.py`.
- De beweging van de speler staat op de waarden die GASP bij rennen zet (uit `SandboxCharacter_CMC`, `UpdateMovement_PreCMC`): `MaxAcceleration` 800, `GroundFriction` 5, `BrakingDecelerationWalking` 2000 zonder input, `MaxWalkSpeed` 500.
- Nieuwe plugins: `PoseSearch`, `AnimationWarping` (Offset Root Bone, Foot Placement) en `CurveExpression` (RemapCurves, experimenteel, zoals in GASP). Voor het vullen van de databases: editorplugin `RRPoseSearchTools`, want de animatielijst van een database is in UE 5.9 niet vanuit Python te schrijven.

### Gemeten

- Voetglijden (`RobotRoguelite.Animation.Locomotion.WalkStopTurn`: 1 s stil, 2 s rennen, 1,5 s de andere kant op, 2 s stoppen). Een voet staat waar zijn contactcurve in de animatie dat zegt. Tien contacten: negen glijden 0,0 cm, één kort contact (4 frames) midden in de pivot glijdt 15,5 cm. Gemiddeld 1,1 cm per contact. Grens in de test: gemiddeld onder 3 cm, geen contact boven 20 cm. Ter vergelijking, zonder Foot Placement: gemiddeld 12,6 cm en 46 tot 93 cm in de pivot.
- Geen knip: het bekken springt ten opzichte van het personage hoogstens 4,3 cm per frame (pivot), en 3,0 cm van lopen naar een slag en terug (`AttackFromRun`).
- Bij het rennen komt de bal van elke voet 55 tot 65 cm van de grond (de test eist meer dan 30 cm).

### Tests

Vier nieuwe Automation Tests in `RobotRoguelite.Animation.Locomotion`: `SelectState` (de keuze van de toestand), `SetIsComplete` (zes databases op `SK_Mannequin`, de speler speelt de set, de bewegingswaarden van GASP), `WalkStopTurn` (toestanden, voetglijden, voeten die optillen, geen knip) en `AttackFromRun` (een slag uit het rennen en verder rennen). Samen met de bestaande 103: 107 tests, alle groen op 18 dec 2026.

Eén bestaande test is aangepast: `UAFProef.Attack.PoseMatchesAnimBlueprint` mat in rust dat de voet-IK van `ABP_Unarmed` het bekken van het personage van de game 2 cm of meer laat zakken. Dat personage speelt nu `ABP_PlayerMotionMatching`; de test meldt het verschil nu (1,52 cm) en eist dat het personage rechtop blijft (minder dan 5 cm verschil). Het deel tijdens de aanval is ongewijzigd en blijft op 0,00 cm.

Een GASP-animatie die al in de repo stond (`M_Neutral_Walk_Turn_L_180_Rfoot`) verwees nog naar foley-notifies en een animatiemodifier van het GASP-project, die hier niet bestaan. Die verwijzingen zijn eruit; geen enkele asset in `/Game/GASP` verwijst nu nog naar iets buiten `/Game/GASP`, `/Game/Characters/Mannequins` of de engine.

### Afwijkingen van het plan en wat nog open is

- **Geen Chooser.** De keuze van de database staat in `URRLocomotionSet::SelectState` in plaats van in een Chooser Table. Dat is ook een asset met de logica op één plek, en zuiver te testen; een UAF-graph kan dezelfde functie aanroepen. GASP's chooser kiest daarnaast op gait, strafe en crouch, die wij niet hebben.
- **De Control Rig-voet-IK van `ABP_Unarmed` is weg uit de beweging.** Die hield de voeten tijdens het rennen tegen de vloer (bal hoogstens 6 cm hoog, terwijl de animatie hem tot 57 cm optilt) en liet ze dan over de grond schuiven. Foot Placement + Leg IK van GASP doen nu het neerzetten en vasthouden. `ABP_Unarmed` zelf is niet veranderd; de UAF-proef vergelijkt er nog mee.
- **IK-voetbotten.** De retarget van UEFN naar `SK_Mannequin` vult `ik_foot_l/r` niet; twee Copy Bone-nodes zetten ze op de voeten vóór Foot Placement. Netter is de retarget de IK-ketens te laten meenemen.
- **Draaien.** GASP zet de draaisnelheid van de capsule op de grond op -1 (meteen) en laat de wortel van de mesh met Offset Root Bone de draai van de animatie volgen (Accumulate). Dat is geprobeerd: het glijden in de pivot werd erger (35 cm in één contact), dus wij houden `RotationRate` 500 met oriënteren op de bewegingsrichting, en Offset Root Bone interpoleert de draai (halfwaardetijd 0,1 s).
- **De pivot glijdt nog**: één kort contact van 15,5 cm bij een volle omkeer van de stick op topsnelheid. Kandidaten om het verder te verkleinen: de draai van de capsule op de trajectory laten volgen, en de pivots in hun eigen database met een eigen schema (zoals GASP's chooser ze apart houdt).
- **Niet overgenomen uit GASP:** lean (additieve blendspace), aim offset, de experimentele state machine met blend stack, de blendprofielen (die staan op het UEFN-skelet), strafe, sprint en crouch.
- **Schuine vloeren** zijn niet getest; de testvloer is vlak. Foot Placement traceert de vloer zoals in GASP.
- Jonas' speeltest in de editor staat nog open.
