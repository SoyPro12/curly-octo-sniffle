# Spec fase 2: Combo

Roadmapfase 2 uit [`projectomschrijving.md`](../projectomschrijving.md): drie slagen via montages, een input buffer en hitdetectie. Gebouwd volgens [`werkwijze-agents.md`](../werkwijze-agents.md).

## Doel

De speler tikt drie keer op de aanvalsknop en het personage slaat drie keer na elkaar, elke slag met een eigen animatie die naar de pop warpt. Wie te vroeg drukt, verliest zijn input niet: de volgende slag start zodra het mag. Een slag die de pop raakt, kost haar levenspunten en laat haar reageren; een verslagen pop valt neer en staat na een paar tellen weer recht.

## Wat erin zit en wat niet

Erin:

- Een moveset als Data Asset: een combo is een lijst stappen, en elke stap heeft een of meer aanvallen met een montage, schade en voorwaarden.
- De combo: de volgende druk speelt de volgende stap, na de laatste stap begint de reeks opnieuw.
- Een input buffer in `URRCombatComponent`.
- Hitdetectie met een sphere sweep langs een bot of socket tijdens een raakvenster in de montage.
- De trainingspop verwerkt een treffer: schade, een reactie per kant, neervallen bij nul levenspunten en weer rechtstaan.
- Visual Logger-uitvoer voor de sweeps, de treffers, de buffer en de combostap.

Niet erin:

- Doelkeuze met de stick en contextuele aanvalskeuze op hoek (fase 3). De voorwaarden in de moveset bestaan al, maar de drie slagen van nu gebruiken ze niet.
- Vijanden, counters, en een doelwit dat een slag blokkeert (fase 4).
- De combo-teller, hitstop, camera-shake en geluid (fase 5).
- Een healthbar (fase 4) en een hitflits op het materiaal (fase 5, bij hit-impact).
- Eigen animaties. Jonas wil naast packs en template-animaties ook zelf animaties maken, met Guided Animation (Kimodo) als eerste keuze (zie [`../hulpmiddelen.md`](../hulpmiddelen.md#eigen-animaties-maken)). Fase 2 speelt de drie slagen en de reacties uit de template; een proef met Guided Animation volgt na deze fase.

## Begrippen

| Begrip | Betekenis |
|---|---|
| Combostap | Plaats in de reeks, geteld vanaf 0. Stap 0 is de eerste slag. |
| Combovenster | Deel van een aanvalsmontage waarin de volgende slag mag starten. Een notify state in de montage. |
| Raakvenster | Deel van een aanvalsmontage waarin de slag kan raken. Een notify state in de montage, met de naam van het bot of de socket en de straal van de bol. |
| Input buffer | Onthoudt de laatste druk op een combatknop en het tijdstip ervan. |

## Gedrag

### Combo en input buffer

| Situatie | Resultaat |
|---|---|
| Aanvalsknop, personage vrij en op de grond, geen lopende combo | Stap 0 start, zoals de aanval van fase 1: doelwit kiezen, warp zetten, montage spelen |
| Aanvalsknop tijdens een aanval, het combovenster staat open | De volgende stap start meteen. Hij kiest opnieuw een doelwit en zet de warp opnieuw |
| Aanvalsknop tijdens een aanval, voor het combovenster | De druk gaat in de buffer. Opent het venster binnen `InputBufferDuration` (0,4 s) na de druk, dan start de volgende stap op dat moment |
| De druk is ouder dan `InputBufferDuration` wanneer het mag | Er gebeurt niets, de buffer is leeg |
| Twee keer drukken voor het venster opent | De laatste druk telt; er start één volgende stap |
| De aanval loopt af zonder vervolg en er zit nog een verse druk in de buffer | De volgende stap start op het moment dat het personage vrij wordt |
| Aanvalsknop binnen `ComboResetDelay` (0,4 s) na het einde van een aanval | De combo gaat verder met de volgende stap |
| Aanvalsknop later dan `ComboResetDelay` na het einde | De combo begint opnieuw bij stap 0 |
| Na de laatste stap | De volgende stap is stap 0. Of dat vloeiend aansluit, hangt af van het combovenster in de montage van de laatste stap |
| Aanvalsknop in de lucht | De druk gaat in de buffer. Landt het personage binnen `InputBufferDuration`, dan start de aanval bij de landing |
| Een montage zonder combovenster | De volgende slag kan pas starten als de aanval afgelopen is |
| Dezelfde montage in twee opeenvolgende stappen | Werkt: de tweede keer start de montage opnieuw en gelden haar eigen vensters |
| Geen moveset, een lege moveset of een stap zonder montage | De aanval start niet; een waarschuwing in het log bij `BeginPlay` |
| De montage wordt onderbroken of de animatie start opnieuw | Het personage is meteen vrij (zoals in fase 1), en een open combovenster of raakvenster is dicht |

`TryAttack()` probeert het meteen en onthoudt niets: het start stap 0 of de volgende stap als dat op dit moment mag, en geeft anders `false`. `RequestAttack()` is wat de knop aanroept: het probeert `TryAttack()` en zet de druk in de buffer als dat niet lukt. AI gebruikt later `TryAttack()`.

Vensters en meldingen van een oudere montage tellen niet. Een montage die nog uitfaadt terwijl de volgende slag al loopt, mag het combovenster of het raakvenster van de nieuwe slag niet openen of sluiten, ook niet als het dezelfde montage is.

### Aanvalskeuze uit de moveset

| Situatie | Resultaat |
|---|---|
| Een stap heeft één aanval | Die aanval speelt |
| Een stap heeft meerdere aanvallen | De eerste waarvan de voorwaarden kloppen met de context speelt |
| Geen enkele aanval in de stap past | De laatste aanval in de lijst speelt. De algemeenste aanval staat dus onderaan |
| Voorwaarden zonder afstandsgrens (beide 0) | Passen altijd, ook zonder doelwit |
| Voorwaarden met een afstandsgrens | Passen alleen met een doelwit waarvan de horizontale afstand tussen `MinTargetDistance` en `MaxTargetDistance` ligt. `MaxTargetDistance` 0 betekent geen bovengrens |

De context van fase 2 is: is er een doelwit, en hoe ver staat het. Fase 3 breidt de context en de voorwaarden uit met de hoek.

### Hitdetectie

| Situatie | Resultaat |
|---|---|
| Het raakvenster opent | Vanaf nu volgt het component het bot of de socket uit de notify |
| Elke animatie-update tijdens het venster | Een sphere sweep van de vorige plek van het bot naar de huidige, tegen objecten van het type Pawn, zonder de aanvaller zelf |
| De sweep raakt een actor met `IRRCombatTarget` die `CanBeTargetedBy` goedkeurt en in deze slag nog niet geraakt is | `ReceiveHit` op dat doelwit, met de schade van de lopende aanval. Het doelwit komt op de lijst van deze slag |
| Dezelfde actor nog eens in dezelfde slag | Niets: één treffer per doelwit per slag |
| Twee doelwitten in de baan van de vuist | Allebei één treffer |
| Een actor zonder `IRRCombatTarget`, of een verslagen pop | Geen treffer |
| De volgende slag | Begint met een lege lijst |
| Het raakvenster sluit, de aanval eindigt of wordt onderbroken | Geen sweeps meer |
| Lage framerate | De sweep overbrugt de hele weg van het bot tussen twee updates, dus een snelle slag gaat niet door een doelwit heen |
| Het personage is niet in beeld, of de run is headless | De sweep werkt ook: tijdens een aanval laat het component de botten van de mesh elke frame bijwerken, en zet de instelling van de mesh daarna terug |

De richting van de slag is de horizontale richting van de aanvaller naar het doelwit.

### De trainingspop

| Situatie | Resultaat |
|---|---|
| `ReceiveHit` op een pop met levenspunten | De schade gaat via `URRHealthComponent::ApplyHealthChange`, met de aanvaller als instigator |
| De pop leeft nog na de treffer | Ze speelt de reactiemontage voor de kant waar de slag binnenkomt (`RRHitReaction::ClassifyHitDirection`) |
| De pop komt op nul | Ze speelt de nederlaagmontage voor die kant, blijft liggen en is geen doelwit meer (dat laatste bestond al) |
| Voor een kant is geen montage ingesteld | De montage van `Front` speelt. Is die er ook niet, dan speelt er niets; de schade telt wel |
| `RecoverDelay` (3 s) na de nederlaag | De levenspunten zijn weer vol, de nederlaagmontage stopt en de pop is weer een doelwit. `RecoverDelay` 0: de pop blijft liggen |
| Een reactie of nederlaag | Verplaatst de pop niet: ze staat daarna op dezelfde plek |

## Grens C++ en Blueprint

Elke builder werkt alleen aan zijn eigen kolom. Wat hier niet staat, wordt niet gebouwd.

| Onderdeel | C++ (`ue-cpp-builder`) | Blueprint en assets (`ue-blueprint-builder`) |
|---|---|---|
| Logica en regels | `FRRInputBuffer`, `RRCombo::ResolveComboStep`, `URRMoveset::SelectAttack` en `FRRAttackConditions::Matches` als rekenwerk zonder wereld. Combo, buffer en hitdetectie in `URRCombatComponent`. De reactie van de pop in `ARRTrainingDummy` | Geen. Geen graph met logica |
| Haken | Zie de lijst hieronder | De notify states in de aanvalsmontages; `Moveset` op het combat-component van `BP_ThirdPersonCharacter`; de reactiemontages en `RecoverDelay` op `BP_TrainingDummy` |
| Data en afstelling | De types `URRMoveset`, `FRRComboStep`, `FRRAttackDefinition`, `FRRAttackConditions`, met standaardwaarden | `DA_Moveset_Unarmed` met drie stappen; `AM_Attack_01` tot `_03` met warp-venster, raakvenster en combovenster; reactie- en nederlaagmontages; `ABP_TrainingDummy` |
| Input en UI | `ARRPlayerCharacter::DoAttack` roept `RequestAttack()` aan | Niets nieuws: `IA_Attack` bestaat al |

Haken voor Blueprint en assets:

- `URRMoveset : UDataAsset`, `BlueprintType`. `ComboSteps`: `TArray<FRRComboStep>`, `EditDefaultsOnly, BlueprintReadOnly, Category = "Combat"`.
- `FRRComboStep` (`BlueprintType`): `Attacks`, `TArray<FRRAttackDefinition>`.
- `FRRAttackDefinition` (`BlueprintType`): `Montage` (`TObjectPtr<UAnimMontage>`), `Damage` (float, standaard 10, `ClampMin` 0), `Conditions` (`FRRAttackConditions`).
- `FRRAttackConditions` (`BlueprintType`): `MinTargetDistance` en `MaxTargetDistance` (float, cm, standaard 0, `ClampMin` 0).
- Op `URRCombatComponent`: `Moveset` (`TObjectPtr<URRMoveset>`, `EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack"`), `InputBufferDuration` en `ComboResetDelay` (float, seconden, `EditDefaultsOnly, BlueprintReadOnly`, `ClampMin` 0, standaard 0,4), `RequestAttack()` (`BlueprintCallable`), `GetComboStep()` en `IsComboWindowOpen()` (`BlueprintPure`). `TryAttack()` blijft `BlueprintCallable`.
- `URRAnimNotifyState_ComboWindow` en `URRAnimNotifyState_HitWindow` in de gamemodule, te plaatsen in montages. Het raakvenster heeft `SocketName` (`FName`, standaard `hand_r`) en `Radius` (float, cm, standaard 20), allebei `EditAnywhere, BlueprintReadOnly`.
- Op `ARRTrainingDummy`: `HitReactionMontages` en `DefeatMontages` (`TMap<ERRHitDirection, TObjectPtr<UAnimMontage>>`) en `RecoverDelay` (float, seconden, standaard 3, `ClampMin` 0), allemaal `EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Reactions"`.

Alleen C++ (geen `UFUNCTION`, want geen Blueprint gebruikt ze): `SetMoveset`, `GetMoveset`, de functies die de notify states aanroepen om een venster te openen, bij te werken en te sluiten, `FRRHitInfo` en `IRRCombatTarget::ReceiveHit`.

Bestaande namen die verdwijnen: `URRCombatComponent::AttackMontage` en `GetAttackMontage()`, in taak 4. Een property die verdwijnt, heeft geen CoreRedirect: de waarde gaat naar de moveset. Daarom zet taak 3 `AttackMontage` op `BP_ThirdPersonCharacter` eerst leeg en bewaart de Blueprint, zodat geen asset de naam nog bevat wanneer taak 4 hem weghaalt. Controle: `grep -rla "AttackMontage" Content` geeft dan niets meer. Tot taak 4 geldt: is `Moveset` leeg en `AttackMontage` gezet, dan gedraagt het component zich als een moveset met één stap die `AttackMontage` speelt, met schade 0. Zo blijven de bestaande tests groen tussen de taken.

## Bronnen

- Fab-catalogus ([`../fab-catalogus.md`](../fab-catalogus.md)):
  - Flexible Combat System - Basic heeft 50 combat-animaties die als tijdelijke aanvallen kunnen dienen. Een pack toevoegen mag van Jonas, maar is voor fase 2 niet nodig: `MM_Attack_01`, `_02` en `_03` uit de template zijn als reeks bedoeld en staan al in het project.
  - Did it hit en Easy Combo Buffering zijn referentie. Did it hit doet wat onze hitdetectie doet (traces tussen sockets, per frame overbrugd, met een lijst van geraakte actors); Easy Combo Buffering werkt met vensters in de montage, zoals ons combovenster. Geen van beide wordt geïnstalleerd: de logica is klein en staat getest in onze eigen C++.
  - Reacties en neervallen van de pop: de template brengt `MM_HitReact_*` (voor, achter) en `MM_Death_*` (vier kanten) mee, al in `Content/Characters/Mannequins/Anims`. De reacties staan in de map Rifle en kunnen een geweerhouding hebben; de Blueprint-builder bekijkt ze en meldt wat hij ziet.
- UE 5.9 ([`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md)):
  - Visual Logger met `UE_VLOG_WORLDTEXT` (nieuw in 5.9): sweeps, treffers, de buffer en de combostap zichtbaar maken. Geen terugweg nodig: de macro's vallen weg in een Shipping-build.
  - Motion Warping: elke aanval is een eigen montage met één warp-venster, dus de fix voor overlappende warp-notifies is hier niet nodig. Een socket als warp-punt (fase 3) en het warp-doel vastleggen bij het begin van het venster (fase 4, bewegende vijanden) blijven voor later.
  - UAF: de combat blijft op de Animation Blueprint. Notify states in montages werken op beide runtimes (test `UAFProef.Montage.NotifiesFire`), dus de nieuwe scenario's draaien ook op `BP_UAFProefCharacter`.

## Taken

Eén taak is één beurt van één builder. Na elke taak volgt een review door `ue-qa-reviewer`; pas daarna begint de volgende.

| Nr | Builder | Taak | Klaar als |
|---|---|---|---|
| 1 | `ue-cpp-builder` | Moveset, combo en input buffer. Zie [Taak 1](#taak-1-moveset-combo-en-input-buffer) | Volledige build geslaagd, alle tests groen: de 24 bestaande en de nieuwe van taak 1 |
| 2 | `ue-cpp-builder` | Hitdetectie en de pop die reageert. Zie [Taak 2](#taak-2-hitdetectie-en-de-pop) | Volledige build geslaagd, alle tests groen, de nieuwe van taak 2 erbij |
| 3 | `ue-blueprint-builder` | De assets. Zie [Taak 3](#taak-3-assets) | Assets bestaan en zijn teruggelezen, in Play in Editor bekeken, de tests in de editor groen |
| 4 | `ue-cpp-builder` | Tests op de echte assets, en `AttackMontage` weg. Zie [Taak 4](#taak-4-tests-op-de-echte-assets-en-opruimen) | Volledige build geslaagd, alle tests groen, `grep -rla "AttackMontage" Content` leeg |

### Taak 1: moveset, combo en input buffer

Nieuw, elk met tests eerst:

- `Combat/RRInputBuffer.h/.cpp`: `ERRCombatInput` (`None`, `Attack`) en `FRRInputBuffer`. Een gewone struct zonder wereld: onthoudt één input met zijn tijdstip, de laatste wint, en geeft hem alleen terug als hij niet ouder is dan de meegegeven duur. De tijd komt als getal binnen, zodat de test hem zelf kiest.
- `Combat/RRMoveset.h/.cpp`: de data-types uit de lijst met haken, `FRRAttackContext` (heeft een doelwit, afstand tot het doelwit), `FRRAttackConditions::Matches`, `URRMoveset::SelectAttack(Step, Context)` en `RRCombo::ResolveComboStep(PreviousStep, NumSteps, bContinues)`. In de editor meldt `IsDataValid` een stap zonder aanvallen en een aanval zonder montage.
- `Combat/RRCombatNotifies.h/.cpp`: `URRAnimNotifyState_ComboWindow`. De notify zoekt het combat-component van de eigenaar van de mesh en doet niets als er geen is (de montage-editor heeft er geen).
- `URRCombatComponent`: `Moveset`, `SetMoveset`, `GetMoveset`, `InputBufferDuration`, `ComboResetDelay`, `RequestAttack`, `GetComboStep`, `IsComboWindowOpen`, en het combogedrag uit de tabel. De tijdelijke terugval op `AttackMontage` uit de vorige sectie.
- `ARRPlayerCharacter::DoAttack` roept `RequestAttack()` aan.
- Visual Logger: een logregel bij elke start van een aanval (stap, doelwit), bij een druk die in de buffer gaat, die gebruikt wordt of vervalt, en bij het openen en sluiten van het combovenster. Een eigen logcategorie `LogRRCombat` in `RobotRoguelite.h`.

Waar het mis kan gaan:

- Een nieuwe montage starten stopt de vorige. De melding dat de vorige uitfaadt komt dan binnen `Montage_Play`, dus voor de code erna, als de aanroep buiten de animatie-update valt (een druk op de knop). Start de vervolgslag vanuit een notify, dan wacht de melding tot na de notifies. Het component moet beide volgordes aankunnen. In fase 1 verhoogt `TryAttack` het volgnummer pas na `Montage_Play`; bij een vervolgslag zou de melding van de oude montage de nieuwe aanval dan afsluiten en het warp target weghalen. De test "de vervolgslag heeft een warp target en warpt naar de pop" bewaakt dit.
- Een montage die vanzelf uitfaadt, blijft notifies afvuren. Een onderbroken montage doet dat in 5.9 niet meer: een venster dat nog open stond, krijgt alleen nog zijn einde (nagekeken bij de review van taak 1, `FAnimMontageInstance::HandleEvents`). Een notify weet bij welke montage-instantie hij hoort (`UE::Anim::FAnimNotifyMontageInstanceContext` in `Animation/ActiveMontageInstanceScope.h`, naast `FAnimMontageInstance::GetInstanceID()`). Kijk dat na in de engine-bron en gebruik het om oude vensters te negeren, ook bij dezelfde montage in twee stappen.
- De buffer legen bij de landing: `ACharacter::LandedDelegate` komt voor de bewegingsmodus terug op lopen staat (`ProcessLanded` roept `Landed` aan voor `SetPostLandedPhysics`), dus `TryAttack` faalt daar nog op de grondcontrole. `MovementModeChangedDelegate` komt erna.
- Geen logica in `Tick`. De buffer wordt gebruikt op drie momenten: het combovenster opent, het personage wordt vrij, het personage landt. Of een druk vervallen is, blijkt uit zijn tijdstip op dat moment.

Tests:

- `RobotRoguelite.Combat.InputBuffer.*` en `RobotRoguelite.Combat.Moveset.*`: het rekenwerk, zonder wereld.
- Nieuwe scenario's in `RRCombatTestScene.cpp`, geregistreerd in `RRCombatComponentTests.cpp` en in `RRUAFProefTests.cpp`, zodat ze op beide personages draaien. Ze gebruiken een moveset die de test zelf opbouwt en met `SetMoveset` zet: kopieën van de aanvalsmontage met een combovenster op een gekend tijdstip, gemaakt zoals `CountMontageNotifies` in `RRUAFProefTests.cpp` dat doet. Zo hangen de regels niet af van de afstelling van de echte assets. Minstens:
  - drie keer drukken in het combovenster geeft stap 0, 1, 2 en daarna weer 0, elk met de montage van die stap;
  - een druk voor het venster start de volgende stap pas als het venster opent, en die vervolgslag heeft een warp target en warpt naar de pop;
  - een te oude druk start niets;
  - binnen `ComboResetDelay` na het einde gaat de combo verder, daarna begint hij bij stap 0;
  - een druk in de lucht start de aanval bij de landing, en niet als de landing te laat komt;
  - dezelfde montage in twee opeenvolgende stappen;
  - een onderbroken montage sluit het combovenster en laat de buffer niet hangen.

### Taak 2: hitdetectie en de pop

- `FRRHitInfo` (in `RRCombatTarget.h`): instigator, schade, richting van de slag, plek van de treffer.
- `IRRCombatTarget::ReceiveHit(const FRRHitInfo&)`: het doelwit verwerkt de slag zelf en geeft terug of hij aankwam. Zo beslist een vijand met een schild in fase 4 zelf wat een slag doet, net zoals het doelwit nu al beslist wie het mag aanvallen.
- `URRAnimNotifyState_HitWindow` in `RRCombatNotifies.h/.cpp`: opent het raakvenster bij het begin, laat het component sweepen bij elke tick van de notify, sluit het aan het einde.
- `URRCombatComponent`: het raakvenster en de sweeps uit de tabel, met de lijst van geraakte doelwitten per slag en de schade van de lopende aanval. Tijdens een aanval staat `VisibilityBasedAnimTickOption` van de mesh op `AlwaysTickPoseAndRefreshBones`, en na de aanval weer op de waarde van voordien (ook na een reeks vervolgslagen en na een onderbreking).
- `ARRTrainingDummy`: `ReceiveHit`, de twee montagelijsten, `RecoverDelay` en het gedrag uit de tabel. De timer voor het rechtstaan loopt niet door na `EndPlay`.
- Visual Logger: elke sweep als vorm (een andere kleur bij een treffer) en bij een treffer `UE_VLOG_WORLDTEXT` met de schade op de plek van de treffer.

Waar het mis kan gaan:

- Een `ACharacter` zet zijn mesh op `AlwaysTickPose`: buiten beeld en headless worden de botten dan niet bijgewerkt en staat de vuist stil. Daarom de instelling tijdens een aanval.
- De eerste sweep van een venster heeft nog geen vorige plek. Begin op de plek van het bot bij het openen; een sweep van lengte nul moet een doelwit dat al in de bol staat wel vinden (kijk na hoe de engine daarmee omgaat).
- Een notify van een root-motion-montage kan twee keer per frame tikken op de Animation Blueprint en één keer op UAF (zie de opmerking in `UAFProef.Montage.NotifiesFire`). Het resultaat mag daar niet van afhangen.
- Het raakvenster van een oudere montage-instantie telt niet, zoals bij het combovenster. Een onderbroken montage geeft haar raakvenster geen tick meer, alleen nog het einde; dat einde mag het venster van de nieuwe slag niet sluiten. Een notify state met tick type Branching Point krijgt geen montage-context mee: vang dat op zoals het combovenster dat doet.

Tests:

- Scenario's in `RRCombatTestScene.cpp` op beide personages, met een moveset van de test (raakvenster op een gekend tijdstip): een slag op een pop binnen bereik kost haar één keer de schade van die aanval; een pop buiten bereik van de vuist verliest niets; twee poppen in de baan krijgen elk één treffer; de volgende slag raakt opnieuw; na een onderbreking in het raakvenster volgt geen schade meer; de instelling van de mesh staat na de aanval terug.
- `RobotRoguelite.Combat.Dummy.*`: schade en instigator, de keuze van de montage per kant met de terugval op `Front`, neervallen en na `RecoverDelay` weer doelwit, en de pop blijft op haar plek.

### Taak 3: assets

Met een herhaalbaar script `Tools/EditorScripts/fase2_assets.py`, naar het voorbeeld van `fase1_assets.py`:

- `AM_Attack_02` en `AM_Attack_03` in `/Game/Combat/Animations`, van `MM_Attack_02` en `MM_Attack_03`, met een warp-venster voor `AttackTarget` zoals `AM_Attack_01` (venster tot het einde van de root motion, uitfaden pas daarna).
- In de drie aanvalsmontages een `URRAnimNotifyState_HitWindow` en een `URRAnimNotifyState_ComboWindow`. Het raakvenster ligt rond het moment waarop de slag aankomt, met het bot dat slaat (`hand_r`, `hand_l`, `foot_r` of `foot_l`). Bepaal bot en tijdstip uit de animatie zelf, bijvoorbeeld door per tijdstap te meten welk bot het verst voor het personage uitkomt (`unreal.AnimPoseExtensions`), en bekijk het resultaat. Het combovenster begint na het raakvenster en loopt tot de montage begint uit te faden. De derde slag krijgt een later combovenster dan de eerste twee.
- `DA_Moveset_Unarmed` in `/Game/Combat/Data`: drie stappen met elk één aanval zonder voorwaarden, schade 10, 10 en 20.
- `BP_ThirdPersonCharacter`: `Moveset` op het combat-component wijst naar `DA_Moveset_Unarmed`, en `AttackMontage` is leeg. `BP_UAFProefCharacter` en `BP_UAFProefVergelijk` erven dat; lees na dat ze niets overschrijven.
- `ABP_TrainingDummy` in `/Game/Combat/Animations`: de idle-animatie door een `DefaultSlot` naar de uitvoer, zodat de pop montages kan spelen. De toolset `AnimBlueprintToolset.AnimBlueprintDslToolset` kan een Animation Blueprint opbouwen (zie `findings.md`).
- Reactiemontages `AM_HitReact_Front` en `AM_HitReact_Back`, en nederlaagmontages `AM_Death_Front`, `_Back`, `_Left` en `_Right`, van de animaties uit de template. Een nederlaagmontage houdt haar laatste houding vast tot de pop rechtstaat.
- `BP_TrainingDummy`: de mesh gebruikt `ABP_TrainingDummy` in plaats van één losse animatie, en de twee montagelijsten zijn gevuld.
- `fase1_assets.py` zet `attack_montage` niet meer.

Wat taak 2 hierover leerde (gemeten door de C++-builder en nagekeken door de reviewer):

- In `AM_Attack_01` slaat `hand_r`, en de vuist komt laat aan: op 0,65 s staat ze nog 82 cm van de as van de pop, op 0,80 s 63 cm, vlak voor het uitfaden (0,90 s) ongeveer 55 cm. De capsule van de pop is 42 cm. Met de standaardstraal van 20 cm raakt de bol dus pas rond 0,82 s en blijft er maar een paar centimeter marge. Zet `Radius` per notify op wat de meting vraagt (voor deze slag eerder 25 tot 30), en meet `_02` en `_03` zelf.
- Een raakvenster telt maar tot de montage begint uit te faden: daar eindigt de aanval en sluit het component alle vensters. Laat het venster daarvoor sluiten.
- Het combovenster mag pas openen als de slag aangekomen is, anders breekt de vervolgslag de treffer af. Bij deze animaties blijft er dan weinig over voor het uitfaden. Dat is in orde: een vroege druk wacht in de buffer, en na het einde van de aanval gaat de combo nog `ComboResetDelay` verder.
- Per bot één raakvenster tegelijk in een montage. Een `SocketName` die de mesh niet heeft, geeft een waarschuwing en geen venster. Tick type Queued (de standaard).
- Namen voor het script: `socket_name` en `radius` op de notify; `hit_reaction_montages` en `defeat_montages` (sleutels Front, Back, Left, Right) en `recover_delay` op de pop.
- `ABP_TrainingDummy`: Root Motion Mode op de standaard (Root Motion from Montages Only). De pop is geen Character, dus de root motion van een montage wordt uit de pose gehaald en nergens toegepast, en de pop blijft op haar plek. Kijk dat na bij `MM_Death_*`.
- Nederlaagmontages zonder Enable Auto Blend Out. Bij het rechtstaan stopt de code de montage met haar eigen blend-out-tijd, dus die tijd is de overgang naar rechtstaan.
- De test `Combat.Dummy.PlaysMontages` laadt `/Game/Combat/Animations/AM_Attack_01` en `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple` op naam: verhuis of hernoem die niet.

Wat er in taak 3 bij kwam, buiten de lijst hierboven:

- **Voet-IK uit tijdens een aanval.** De Control Rig voor de voet-IK in `ABP_Unarmed` hield de voet van de trap in slag 3 op 39 cm, zodat hij de pop niet raakte. Elke aanvalsmontage heeft nu een curve `DisableFootIK` met waarde 1, en de Control Rig-node leest zijn alpha uit die curve (alpha-invoertype Curve, `AlphaScaleBiasClamp` met schaal -1 en bias 1; in die modus telt alleen `AlphaScaleBiasClamp`, en de curvenaam moet in de pin staan). Zonder de curve staat de IK volledig aan. Een nieuwe aanvalsmontage heeft de curve dus ook nodig; `fase2_assets.py` zet ze.
- **Twee raakvensters in `AM_Attack_03`.** De animatie is een hoge trap met `foot_r` en daarna een uitval met een linkse stoot. Van dichtbij raakt de trap, van verder de stoot. De vensters volgen elkaar op, elk op een eigen bot.
- **Root motion aan op `MM_Death_*_01`**, met de root vast op de referentiepose, zodat de pop bij het inzakken niet van haar capsule schuift.
- **De geplaatste pop in `Lvl_ThirdPerson`** had uit fase 1 eigen animatiewaarden en volgt nu haar Blueprint.

De vensters zoals ze in de assets staan (seconden). Sinds de Kimodo-proef speelt de tweede slag `AM_Attack_Kimodo_01` en is `AM_Attack_02` de reserve; de vensters van de nieuwe montage staan in [`kimodo-proef.md`](kimodo-proef.md#taak-4-de-aanval-in-de-combo).

| Montage | Lengte | Uitfaden vanaf | Warp | Raakvenster | Combovenster |
|---|---|---|---|---|---|
| `AM_Attack_01` | 1,0 | 0,90 | 0 tot 0,80 | `hand_r`, 0,30 tot 0,85 | 0,85 tot 0,90 |
| `AM_Attack_02` | 1,0 | 0,75 | 0 tot 0,50 | `hand_l`, 0,30 tot 0,55 | 0,55 tot 0,75 |
| `AM_Attack_03` | 1,667 | 1,433 | 0 tot 1,333 | `foot_r`, 0,25 tot 0,70; `hand_l`, 0,70 tot 1,38 | 1,38 tot 1,433 |

Zo ziet het eruit in Play in Editor: de trap van slag 3 die raakt ([`fase-2-combo-treffer.png`](fase-2-combo-treffer.png)) en de pop na haar laatste levenspunt ([`fase-2-combo-neer.png`](fase-2-combo-neer.png)).

Nakijken in de editor: drie keer tikken geeft drie verschillende slagen die elk de pop raken; de pop reageert, valt na genoeg slagen neer en staat weer recht; te vroeg drukken geeft toch de volgende slag. Schermafbeeldingen van een slag die raakt en van de pop die neerligt. De Visual Logger of `git status --short Content` erbij in het rapport.

### Taak 4: tests op de echte assets en opruimen

- Scenario's op het echte personage met zijn eigen moveset, op beide runtimes: de moveset heeft drie stappen; elke montage heeft precies één warp-venster, minstens één raakvenster dat sluit voor de montage uitfaadt, een combovenster dat pas na het laatste raakvenster opent en de curve `DisableFootIK`; drie keer drukken tegen een `BP_TrainingDummy` geeft drie treffers en kost haar samen de schade van de drie aanvallen (uit de moveset gelezen, niet als getal in de test); de pop speelt na een treffer een reactiemontage. Een `BP_TrainingDummy` die verslagen wordt, speelt een nederlaagmontage, blijft zo staan en is na `RecoverDelay` weer recht op haar plek (verslaan vraagt acht slagen; gebruik `SetMaxHealth` of een rechtstreekse treffer).
- Slag 3 twee keer: van dichtbij raakt `foot_r` (dat faalt zonder de voet-IK-curve en bewaakt dus die koppeling), van verder dan 200 cm raakt `hand_l`. Slag 1 ook vlak bij `MaxWarpDistance`.
- `UAFProef.Attack.PoseMatchesAnimBlueprint`: tijdens een aanval staat de voet-IK nu uit, dus bekken en voet van het personage van de game liggen binnen 1 cm van het UAF-personage; maak daar controles van. Voeg een meting in rust toe: het bekken staat met `ABP_Unarmed` minstens 2 cm lager dan bij het vergelijkingspersonage, wat bewijst dat de voet-IK buiten een aanval werkt. Pas de commentaar in `RRUAFProefTests.cpp` aan.
- `AttackMontage`, `GetAttackMontage()` en de tijdelijke terugval verdwijnen. De tests lezen hun montage sinds de review van taak 1 al uit de moveset, zodat ze groen blijven wanneer taak 3 `AttackMontage` leegmaakt.

## Tests

Alle tests draaien met `Tools/build-and-test.ps1`. Na fase 2:

- `RobotRoguelite.Combat.InputBuffer.*`, `RobotRoguelite.Combat.Moveset.*`: rekenwerk.
- `RobotRoguelite.Combat.Attack.*` en dezelfde scenario's als `RobotRoguelite.UAFProef.Attack.*`: combo, buffer en hitdetectie op het personage met de Animation Blueprint en op het UAF-personage.
- `RobotRoguelite.Combat.Dummy.*`: de pop.
- De 24 tests van voor fase 2 blijven groen.

Stand op 16 dec 2026: 78 Automation Tests in totaal, allemaal groen. Dat zijn de 24 van voor fase 2 en 54 nieuwe: 6 voor het rekenwerk, 4 voor de pop, en 22 scenario's die elk op beide personages draaien. Zeven daarvan spelen de echte assets (`Real*` en `PoseMatchesAnimBlueprint`); de andere bouwen hun eigen moveset, zodat ze niet afhangen van de afstelling.

Sinds de [Kimodo-proef](kimodo-proef.md#taak-1-elke-slag-bereikt-een-ver-doelwit) (16 dec 2026) speelt `RealEveryStrikeReachesFarTarget` elke slag van de combo op een pop vlak binnen `MaxWarpDistance`. `RealFirstStrikeHitsNearMaxWarpDistance` is daarin opgegaan; het totaal blijft 78.

In de editor bekeken: zie taak 3.

## Ontwerpkeuzes en bekende grenzen

- **Elke slag een eigen montage, de reeks als data.** Eén montage met secties is de klassieke manier voor een combo. Wij kiezen een montage per aanval, omdat fase 3 per slag een animatie kiest op afstand en hoek. De volgorde staat in de moveset, niet in een montage.
- **Stappen met opties.** Een stap is een lijst aanvallen met voorwaarden, ook al heeft elke stap er nu één. De projectomschrijving vraagt dat de data in fase 2 al ruimte heeft voor contextvoorwaarden; zo hoeft fase 3 de assets niet om te bouwen.
- **Een tijdvenster voor de buffer, een notify voor het combovenster.** De buffer is één regel voor alle acties ("een druk blijft 0,4 s geldig") en krijgt in fase 4 en 5 ook counter en ontwijken. Wanneer een vervolg mag, verschilt per animatie en staat daarom in de montage.
- **De buffer werkt met gebeurtenissen, niet met Tick.** Er zijn drie momenten waarop een aanval opnieuw mag. Daar wordt de buffer bekeken.
- **Het doelwit verwerkt de treffer.** `ReceiveHit` op de interface, in plaats van een aanvaller die zelf levenspunten afneemt. De aanvaller hoeft dan niets te weten over schilden, blokken of reacties.
- **Sweep tussen twee updates.** Een overlap per frame, zoals in Looman's melee-notify, mist een snelle slag bij een lage framerate. De sweep van de vorige naar de huidige plek van het bot niet.
- **Botten bijwerken tijdens een aanval.** Zonder dat werkt hitdetectie alleen voor personages in beeld. Vijanden en klonen gebruiken hetzelfde component en staan vaak achter de camera.
- **De moveset houdt harde verwijzingen naar zijn montages.** Een personage heeft zijn eigen moveset toch nodig zodra het spawnt. Movesets van andere klassen en robotniveaus worden pas geladen als ze gezet worden.

Bekende grenzen:

- De richting van een slag is de lijn van aanvaller naar doelwit, niet de beweging van de vuist. Voor reacties per kant volstaat dat.
- De reacties uit de template zijn er alleen voor en achter. Een slag van opzij speelt de reactie van voor. Ze komen uit de map Rifle en hebben een geweerhouding: de handen staan op borsthoogte.
- De pop valt niet echt neer. De `MM_Death_*`-animaties uit de template zakken voorover in en rekenen daarna op een ragdoll; het bekken blijft op 81 tot 93 cm. Echt neerliggen vraagt een ragdoll in C++ of een andere animatie, en is een goede eerste kandidaat voor een eigen animatie.
- Slag 1 raakt van ver pas laat (rond 0,78 s), aan het einde van de uitval. Jonas zag het op 16 dec 2026 zo: de pop reageert, maar de hand raakt haar niet zichtbaar. Zijn voorstel voor later: een openingsaanval die alleen van ver speelt, of eerst een beweging naar de vijand toe (zie [`kimodo-proef.md`](kimodo-proef.md#open-vragen)). Opgelost in fase 3 voor doelwitten vanaf 300 cm: daar speelt de openingsaanval `AM_Attack_Opener_01` (zie [`fase-3-doelselectie.md`](fase-3-doelselectie.md#de-openingsaanval)). De combovensters van slag 1 en 3 zijn daardoor kort (0,05 s); de input buffer en `ComboResetDelay` vangen dat op.
- Slag 3 speelt in een combo altijd vanaf de aanvalsafstand: de uitval van 216 cm gebeurt dan ter plaatse, en de volgende druk telt pas na 1,38 s.
- De pop heeft geen healthbar en geen hitflits. Hoeveel levenspunten ze nog heeft, zie je in de Visual Logger.
- Het warp-punt wordt nog bij de start van elke slag berekend (zie fase 1).
- Tijdens een aanval staat de voet-IK volledig uit. De voeten volgen dan geen helling of trede, en in rust staat het bekken 3 cm lager dan tijdens een aanval, dus het lichaam komt bij elke slag een paar centimeter omhoog. Op de vlakke testvloer valt dat niet op; in een arena met hoogteverschillen moet het opnieuw bekeken worden.
- Slag 3 heeft twee raakvensters maar geeft één treffer per doelwit. In een combo telt de trap op 0,28 s, en de zichtbare stoot een seconde later doet dezelfde pop niets meer. Beide delen doen de schade van de aanval (20). Een aanval die twee keer raakt, met een eigen schade per raakvenster, bestaat nog niet.
- Per bot is er één raakvenster tegelijk in een montage, en een raakvenster telt maar tot de montage begint uit te faden.
- Na een onderbroken aanval loopt de combo nog `ComboResetDelay` door. Of een treffer op de speler de combo breekt, beslist fase 4.

## Open vragen

- [x] Volstaan de drie slagen uit de template, of komt er een Fab-pack bij? Voor fase 2 volstaan ze. Packs en template-animaties mogen van Jonas, en daarnaast wil hij zelf animaties maken met Guided Animation (Kimodo), MetaHuman Markerless Motion Capture, later QuickMagic, en Cascadeur om bij te werken (15 dec 2026).
- [ ] Moet een aanval met twee delen, zoals de trap en de stoot van slag 3, twee keer kunnen raken? Dat vraagt een eigen lijst geraakte doelwitten en een eigen schade per raakvenster. Te bekijken in fase 3, samen met de contextuele aanvalskeuze.
- [x] Draait Guided Animation op de laptop, en levert het een aanval met bruikbare root motion op? Het draait. Een wandeling komt met root motion, een aanval maakt Kimodo ter plaatse; zie het verslag in [`kimodo-proef.md`](kimodo-proef.md#verslag-en-advies) (16 dec 2026). Oorspronkelijke vraag: Een proef na fase 2 moet dat tonen. Jonas gaf zijn ja voor de download van ruim 16 GB (15 dec 2026); hij zet zelf het Hugging Face-token. De proef heeft een eigen spec: [`kimodo-proef.md`](kimodo-proef.md). Stand 16 dec 2026: het token staat, maar het account heeft nog geen toegang tot Llama 3.
