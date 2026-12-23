# De combatcode tegenover de zes UAF-regels

Rapport van Jonas van 23 dec 2026, hier in het Nederlands vastgelegd. Het leest de repo op commit `83619ec` (na fase 4) en toetst de combatcode aan zes regels uit zijn document "Unreal Animation Framework (UAF) for free-flow combat". Dat document staat niet in de repo; de regels zelf staan in de scorekaart hieronder. Voor het rapport is niets gebouwd of gedraaid en is geen spelbestand gewijzigd.

Dezelfde dag is het rapport nagekeken tegen `main`, die toen ook op `83619ec` stond. Wat klopt en wat niet staat onder [Nagekeken tegen main](#nagekeken-tegen-main). Wat Jonas met de drie aanpassingen beslist heeft, staat onder [Wat verandert](#wat-verandert).

Het hoort bij het verslag van de UAF-proef, [`../specs/uaf-proef.md`](../specs/uaf-proef.md), en bij de keuze om later op UAF over te stappen.

## Oordeel

De combatcode volgt vijf van de zes regels al, en er hoeft niets te veranderen voor er verder gebouwd wordt. Het ene echte gat is regel 1, en het zit in de beweging, niet in de combat: de animatiekant haalt haar invoer zelf op bij het personage.

Drie kleine aanpassingen maken de latere overstap goedkoper. Geen ervan is dringend.

## Scorekaart

| Regel | Oordeel | In één zin |
|---|---|---|
| 1. Geef de animatie haar invoer vanuit C++, door één kleine interface | Deels | C++ berekent elke waarde die de graph van de speler leest, maar de animatie-instantie haalt ze op bij het personage in plaats van ze te krijgen |
| 2. Notify-logica in C++ of in het combat-component | Past | Twee C++-notifyklassen geven door aan het combat-component, en de montages komen uit scripts die alleen die twee en de Motion Warping-notify van de engine zetten |
| 3. Tel nooit notify-ticks, hou de lijst van al geraakte doelwitten | Past | Treffers komen uit een sweep tussen de vorige en de huidige plek van het bot, met één treffer per doelwit per slag |
| 4. Reken niet op `InitAnim` om een montage te stoppen | Past | De gamemodule roept het nooit aan, en elke stop is uitdrukkelijk of wordt opgevangen door een vangnet |
| 5. Een eigen montage per beweging, of test het herstarten van dezelfde montage | Past | Op twee plekken kan een montage zich herhalen, en beide herstarttests draaien op beide runtimes |
| 6. Het combat-component vrij van wat alleen een Animation Blueprint kan | Past | Het gebruikt niets dat van een graph is, en 90 van de 91 scenario's zijn ook voor het UAF-personage geregistreerd |

## Regel per regel

### 1. Invoer vanuit C++ door één kleine interface

De graph van de speler bevat geen logica en de invoer is al één kleine struct. Wat ontbreekt is de richting: de animatie-instantie haalt op, waar UAF vraagt dat de game aanlevert.

Wat past:

- Elke dynamische pin in `ABP_PlayerMotionMatching` leest een property die `URRLocomotionAnimInstance` in C++ berekent. De graph staat als tekst in `motion_matching_assets.py`.
- De invoer is vijf waarden in `FRRLocomotionInput`, en de keuze van de toestand, `URRLocomotionSet::SelectState`, is een zuivere functie met een eigen test.
- De UAF-proef levert al aan: `URRUAFProefLocomotionComponent` zet elke frame de variabele voor de loopsnelheid.

Wat nog niet past:

- De animatie-instantie haalt haar invoer zelf op. `NativeUpdateAnimation` roept `TryGetPawnOwner` aan en leest de Character Movement Component. Een UAF-systeem draait op een werkthread en kan dat niet.
- Ze vraagt het animatiesysteem of er een montage speelt, met `IsSlotActive("DefaultSlot")`. Op UAF moet dat antwoord uit de gamecode komen.
- De laatste node van de graph, de Pose History, heeft `bGenerateTrajectory` aan: de node bouwt het traject zelf uit het personage.
- Vijanden gebruiken `ABP_Unarmed`, de Animation Blueprint van de Third Person-template. Die leest het personage in zijn event graph. Het rapport kon deze kopie niet openen om dat te bevestigen.

Het punt van de vijanden kan wachten. Het UAF-onderzoek houdt vijanden op Animation Blueprints tot UAF werk overslaat voor personages buiten beeld.

### 2. Notify-logica in C++ of in het combat-component

Alle notify-logica staat in C++ en de notifyklassen zijn dun.

- `URRAnimNotifyState_ComboWindow` en `URRAnimNotifyState_HitWindow` zoeken alleen het `URRCombatComponent` van de eigenaar en vragen het een venster te openen, bij te werken of te sluiten.
- De montages worden gegenereerd. `fase1_assets.py`, `fase2_assets.py` en `fase4_assets.py` zetten drie soorten notify en geen andere: het Motion Warping-venster van de engine, het raakvenster en het combovenster.
- De importscripts voor GASP halen elk notify-spoor uit de geïmporteerde animaties.
- De waarschuwing van de vijand en het countervenster lopen op toestand en timers in C++, in het brein en het combat-component.

Eén detail telt voor een latere UAF-notify. De notifyklassen onderscheiden slagen met het nummer van de montage-instantie van de engine (`GetMontageInstanceID` en de payload van een Branching Point). Een UAF Notify Handler heeft een andere manier nodig om te zeggen bij welke slag een venster hoort. De logica erachter blijft dezelfde.

### 3. Geen ticks tellen, wel de lijst van geraakte doelwitten

- `SweepHitWindow` sweept een bol van de vorige plek van het bot naar de huidige. De deltatijd van de notify wordt genegeerd en niets telt ticks.
- Een tweede tick in dezelfde frame geeft een sweep van lengte nul. Het commentaar in de code noemt de dubbele tick van root-motion-montages.
- `HitActors` geeft elk doelwit één treffer per slag, en `BeginStrike` maakt de lijst leeg voor elke nieuwe slag.

### 4. Niet rekenen op InitAnim

- Elke stop is uitdrukkelijk: `AbortStrike`, `FinishStagger` en `Revive` gaan langs `StopMontage`.
- Een montage die zonder melding verdwijnt, wordt op drie manieren opgevangen: `FinishLostAttack`, de timer van de reactie en de timer van de counter.
- Het scenario `AttackInterruptionFreesCharacter` roept `InitAnim` met opzet aan en verwacht per runtime iets anders: op een Animation Blueprint stopt de montage, op UAF loopt ze door.
- Dat de animatie-instantie in de eerste frames op UAF ontbreekt, is afgedekt: `TryAttack` geeft dan `false`.

### 5. Een eigen montage per beweging

Elke beweging heeft een eigen montage, met twee uitzonderingen die de tests afdekken.

- `DA_Moveset_Unarmed` gebruikt 11 montages over drie stappen, en de counter heeft een eigen montage.
- `AM_Attack_Opener_01` staat in de eerste twee stappen van de combo, voor doelwitten verder dan 300 cm. Twee openers na elkaar kunnen dus.
- `DA_Moveset_Enemy_Basic` heeft één stap met `AM_Attack_01`: elke aanval van een vijand is dezelfde montage.
- `ComboSameMontageTwice` en `HitSameMontageBackToBack` zijn voor beide runtimes geregistreerd. Op UAF meldt de tweede alleen wat ze meet, met opzet.

Geen van beide uitzonderingen lijkt te passen op de UAF-fout die op 22 december gemeten is. Die fout vraagt een venster dat in de oude instantie open staat en de frame erna in de nieuwe. Het raakvenster van de opener opent 0,60 s na het begin van de nieuwe montage. Dit volgt uit de tijden in de scripts en is niet gemeten.

Ook een reactie herstart dezelfde montage als een personage in zijn reactie opnieuw geraakt wordt. Reacties hebben nu geen vensters, dus er kan niets verloren gaan. Krijgt een reactie ooit een venster, dan valt ze onder deze regel.

### 6. Het combat-component vrij van wat alleen een Animation Blueprint kan

Het component gebruikt niets dat van een graph is. Het steunt wel op de montagefuncties van `UAnimInstance`, die UAF in 5.9 nog aanbiedt via zijn Legacy Montage AnimInstance.

- Geen cast naar een Animation Blueprint-klasse, geen variabele uit een graph, geen vraag aan een state machine en geen gelinkte lagen.
- De gamemodule hangt niet van UAF af, en de proefmodule raakt de gamemodule niet aan.
- 91 combat-scenario's zijn geregistreerd voor het gewone personage en 90 daarvan ook voor het UAF-personage. Alleen `RealTurnAttackPerSector` ontbreekt op UAF, zonder notitie waarom.
- `RRCombatComponent.cpp` doet 12 montage-aanroepen op de animatie-instantie en `RRTrainingDummy.cpp` doet er 2. Dat zijn de regels die veranderen als Epic montages laat afspelen zonder de legacy-instantie.
- `ForceBoneRefresh` laat de mesh tijdens een slag zijn botten bijwerken, ook buiten beeld. Zodra er voor UAF een manier is om buiten beeld werk over te slaan, heeft de hitdetectie daar dezelfde garantie nodig.

## Wat verandert

Het rapport stelt drie aanpassingen voor, alle drie in C++ of in de tests, bewaakt door de bestaande scenario's. Geen ervan verandert hoe de game speelt. Jonas heeft op 23 dec 2026 beslist: de montagenaad en de test nu, de beweging later.

| Aanpassing | Regel | Wanneer | Stand |
|---|---|---|---|
| De montage-aanroepen achter één naad. Een kleine helper met afspelen, stoppen, speelt-ze-nog, de melding bij het uitfaden en een nummer per slag vervangt de 12 aanroepen in het combat-component en de 2 in de trainingspop | 6 | Nu, voor fase 5 de gepaarde takedowns toevoegt | Gebouwd en getest op 23 dec 2026, zie [`../specs/montage-naad.md`](../specs/montage-naad.md) |
| `RealTurnAttackPerSector` registreren voor het UAF-personage, of in het testbestand noteren waarom het daar niet kan draaien | 6 | Nu | Geregistreerd en groen op 23 dec 2026, met dezelfde cijfers als op de Animation Blueprint. Zelfde spec |
| De gamecode levert de invoer van de beweging aan. Een component op het personage vult `FRRLocomotionInput` en een vlag "er speelt een montage" en geeft ze aan de animatie-instantie, die `TryGetPawnOwner` en `IsSlotActive` niet meer aanroept. Op UAF roept hetzelfde component `SetVariable` aan | 1 | Voor de tweede UAF-proef in fase 7 | Gepland, zie de [roadmap](../projectomschrijving.md#scope-en-roadmap) |

Vier dingen blijven liggen tot de proef in fase 7:

- Vijanden op `ABP_Unarmed`. Ze blijven op Animation Blueprints tot UAF buiten beeld werk overslaat.
- Het traject van de Pose History. Motion Matching op UAF is het onderwerp van die proef.
- Het level 1-personage. Zijn zichtbare mesh neemt de houding van de mannequin over via `ABP_LV01_Volger`, en de proef moet tonen dat dit een mesh volgt die door UAF gestuurd wordt.
- De moveset van de vijand met één montage. Kijk ze na op UAF voor de overstap, zoals het verslag van de proef al zegt.

Nieuwe animatiefuncties houden de overstap op dezelfde manier goedkoop: zet de scenario's voor gepaarde counters, takedowns en hit stop in `RRCombatTestScene.cpp`, zodat ze op beide runtimes draaien.

## Wat het rapport niet kon nakijken

De Blueprints, montages en animaties zijn binaire bestanden in Git LFS, en de sessie van het rapport mocht ze niet downloaden. Elke uitspraak hierboven over een asset komt uit de scripts en specs die het asset bouwen.

| Niet nagekeken | Waarom het telt | Hoe na te kijken in de editor |
|---|---|---|
| De event graphs van `ABP_PlayerMotionMatching`, `ABP_Unarmed`, `ABP_TrainingDummy` en `ABP_LV01_Volger` | Een Blueprint-node die het personage leest breekt regel 1, en een notify-event dat in een graph afgehandeld wordt breekt regel 2 | Open elke Event Graph en zoek met Find in Blueprints naar `AnimNotify_` |
| Of de bewaarde montages overeenkomen met de scripts | Een notify die met de hand is toegevoegd staat in geen script | Draai `fase2_assets.py` en `fase4_assets.py` opnieuw voor hun eigen drie sporen, en open elke montage om te zien of er een notify op een ander spoor staat: dat vergelijken de scripts niet |
| De graphs van `BP_ThirdPersonCharacter`, `BP_Enemy_Basic`, `BP_Level1Character` en de widget van de waarschuwing | Een Play Montage-node in een Blueprint gaat om het combat-component heen | Zoek met Find in Blueprints naar `Montage` |
| Notifies in de bronanimaties van de template voor aanvallen, reacties en nederlagen | Een Blueprint-notify in een bronanimatie vuurt niet af onder UAF | Open de notify-sporen van de animaties achter elke montage |
| Testresultaten | Het rapport las welke tests geregistreerd zijn, en bouwde of draaide niets | `Tools/build-and-test.ps1` |

Het gedrag van de engine achter de regels, zoals de legacy-montage-instantie en de samengevoegde notify op UAF, komt uit het proefverslag van 15 en 22 december. De engine-broncode is voor het rapport niet gelezen.

## Nagekeken tegen main

Nagekeken op 23 dec 2026 in de code en de scripts van `main` (`83619ec`, dezelfde commit als het rapport). Ook hier zijn de binaire assets niet geopend.

Wat klopt, met de plek waar het staat:

- Regel 1: `TryGetPawnOwner` en `IsSlotActive(TEXT("DefaultSlot"))` staan in `RRLocomotionAnimInstance.cpp`, `FRRLocomotionInput` heeft vijf velden, en `bGenerateTrajectory` staat op `true` in de graphtekst van `motion_matching_assets.py`.
- Regel 2: de scripts zetten alleen `AnimNotifyState_MotionWarping`, `RRAnimNotifyState_HitWindow` en `RRAnimNotifyState_ComboWindow`. `gasp_motion_matching.py` en `gasp_retarget.py` halen alle notify-sporen weg.
- Regel 3 en 4: `SweepHitWindow`, `HitActors`, `BeginStrike`, `FinishLostAttack` en de twee timers doen wat het rapport zegt. `InitAnim` komt alleen in de tests voor.
- Regel 5: 11 montages in `COMBO` (zeven draai-aanvallen, de opener, `AM_Attack_01`, de tweede slag en `AM_Attack_03`), de opener in stap 1 en 2 met `min_distance` 300, en het raakvenster van de opener van 0,60 tot 0,85 s.
- Regel 6: 12 aanroepen in `RRCombatComponent.cpp` (vier keer `Montage_Play`, twee keer elk van de twee meldingen, `Montage_IsActive`, `Montage_StopWithBlendOut` en twee keer `GetActiveInstanceForMontage`) en 2 in `RRTrainingDummy.cpp`. De testbestanden registreren 91 scenario's voor het gewone personage en 90 voor het UAF-personage; `RealTurnAttackPerSector` is het enige verschil.

Wat niet klopt of een nuance vraagt:

| Punt in het rapport | Wat de code zegt | Gevolg |
|---|---|---|
| "Een vijand wacht 0,6 s tussen aanvallen" (regel 5) | 0,6 s is `TelegraphDuration`, de aankondiging voor elke aanval. Tussen twee aanvallen zit `RecoverDuration` (1 s) plus een toevallige wachttijd tussen `MinAttackInterval` (1,5 s) en `MaxAttackInterval` (4 s), en dan nog de aankondiging | De conclusie blijft en wordt sterker: tussen het sluiten van het raakvenster en de volgende `AM_Attack_01` van dezelfde vijand zit ruim drie seconden |
| Bij twee openers na elkaar kijkt het rapport alleen naar het raakvenster (regel 5) | Elke aanvalsmontage heeft ook een Motion Warping-venster dat op 0 s opent. Een vervolgslag start pas in het combovenster, en `fase2_assets.py` weigert een combovenster dat opent voor het warp-venster sluit. Bij de opener eindigt de root motion volgens het script rond 0,73 s en opent het combovenster op 0,85 s | Het warp-venster van de oude en de nieuwe opener staan niet in opeenvolgende frames open zolang de game boven ongeveer 9 beelden per seconde draait. De conclusie blijft, maar de marge is 0,12 s en geen 0,6 s. Krijgt een aanval een combovenster dat precies op het einde van haar warp-venster opent en kan ze zichzelf opvolgen, dan mist de tweede op UAF haar warp |
| "De waarschuwing en het countervenster lopen op toestand en timers, niet op notifies" (regel 2) | Het brein opent het countervenster bij `Telegraph`. Sluiten doet het combat-component bij de eerste treffer of als het laatste raakvenster sluit, en dat laatste komt binnen via de raakvenster-notify. Het brein sluit het zelf als de vijand zijn beurt opgeeft | De logica staat in C++, zoals de regel vraagt. Wel hangt het einde van de waarschuwing aan een notify: opent een raakvenster op UAF niet, dan blijft de waarschuwing staan tot de aanval afloopt |
| De montage-aanroepen: 12 en 2 (regel 6) | Klopt voor de gamemodule. `RRUAFProefBenchmark.cpp` in de proefmodule doet er ook twee | Geen: de proefmodule hoort niet bij de game |
| De bron van de zes regels | Het document "Unreal Animation Framework (UAF) for free-flow combat" staat niet in de repo | De regels staan alleen in de scorekaart hierboven. Wie de redenering erachter wil, heeft het document van Jonas nodig |

## Bronnen

Alle bestanden komen uit de repo op commit `83619ec`.

- Combat: `RRCombatComponent.h`, `RRCombatComponent.cpp`, `RRCombatNotifies.cpp`, `RRMoveset.h`, `RRTrainingDummy.cpp`
- Animatie: `RRLocomotionAnimInstance.h`, `RRLocomotionAnimInstance.cpp`, `RRUAFProefLocomotionComponent.cpp`
- Vijand: `RREnemyBrainComponent.cpp`, en voor de controle ook `RREnemyBrain.h`
- Tests: `RRCombatComponentTests.cpp`, `RRUAFProefTests.cpp`, `RRCombatTestScene.h`
- Assetscripts: `fase2_assets.py`, `fase4_assets.py`, `motion_matching_assets.py`, `level1_personage.py`
- Specs: [`uaf-proef.md`](../specs/uaf-proef.md), [`gasp-motion-matching.md`](../specs/gasp-motion-matching.md)
- De zes regels: "Unreal Animation Framework (UAF) for free-flow combat" (document van Jonas, niet in de repo)
