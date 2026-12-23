# Spec: fase 4, vijanden

Roadmapfase 4 uit [`projectomschrijving.md`](../projectomschrijving.md#scope-en-roadmap): eenvoudige AI, een aanvalsmanager met tokens, een waarschuwingsindicator en counters. De werkwijze staat in [`../werkwijze-agents.md`](../werkwijze-agents.md).

Status: spec geschreven op 22 dec 2026, vertrokken van `main` na PR 30 en PR 31. Gebouwd op 22 en 23 dec 2026 op de laptop, branch `claude/project-thread-xk9rhf`. Wat bij het bouwen anders uitviel dan de eerste versie aannam, staat telkens bij de taak en onder [Ontwerpkeuzes en bekende grenzen](#ontwerpkeuzes-en-bekende-grenzen).

## Doel

Er staan vijanden in het level die naar de speler komen, rond hem cirkelen en om beurten aanvallen. Elke aanval kondigt zich aan met een waarschuwing boven het hoofd van de vijand. Wie dan op counter drukt, breekt de aanval af en slaat terug; wie niets doet, wordt geraakt en verliest levenspunten.

## Wat erin zit en wat niet

Erin:

- Teams: wie wie mag aanvallen (speler, vijand, geen).
- De speler is zelf een doelwit: levenspunten, een reactie op een treffer, en een treffer breekt zijn eigen aanval af.
- De aanvalsmanager: een pot met tokens die bepaalt hoeveel vijanden tegelijk mogen aanvallen.
- Eén vijandtype, de basisvijand, met een brein dat nadert, cirkelt, een token vraagt, zijn aanval aankondigt en aanvalt.
- De waarschuwing boven het hoofd, zolang de aanval te counteren is.
- De counter: knop, venster, afbreken van de aanval, tegenslag en schade.
- Vroeg draaien bij een doelwissel (stap 1 uit [`../referenties/doelwissel-in-de-combo.md`](../referenties/doelwissel-in-de-combo.md)), als laatste taak.

Niet erin:

| Wat | Waar het wel komt |
|---|---|
| Vijandtypes met schild, mes, zwaar of op afstand | Fase 8 |
| Stun, ontwijken, combo-teller, speciale moves, grondtakedowns | Fase 5 |
| Wave-spawner, portaal, sterven is opnieuw beginnen | Fase 6. In deze fase staat een verslagen speler na een paar seconden weer recht |
| Gepaarde counteranimatie (speler en vijand in één beweging) | Zodra de branch `claude/lv01-tripo-speler` in `main` staat. Jonas koos op 18 dec 2026 voor Motion Matched Interactions uit GASP; Pose Search en de GASP-assets staan op die branch. Deze fase bouwt de regels van de counter en speelt aan elke kant een losse montage |
| Een pad om obstakels heen (navmesh) | Fase 6, bij de eerste echte arena. De vijand loopt nu in rechte lijn |
| Vijanden die zijwaarts stappen met het gezicht naar de speler | Na de merge van de Motion Matching-branch, die de animaties daarvoor meebrengt |
| Doelwissel stap 2 (inertiale overgang) en stap 5 (hoofd kijkt vooruit) | Na de merge van `claude/lv01-tripo-speler`: die branch vervangt de Animation Blueprint van de speler, en beide stappen wijzigen precies die Blueprint |
| Doelwissel stap 3 (richtingsvarianten) en stap 4 (Pose Search) | Een eigen ronde op de desktop: ze vragen Kimodo of GASP-materiaal |
| Een markering op het gekozen doelwit | Open vraag uit fase 3, vraagt een pack toevoegen |

## Gedrag

### Teams

Elk doelwit heeft een team: `None`, `Player` of `Enemy`. De trainingspop is `None`.

| Aanvaller | Doelwit `None` | Doelwit `Player` | Doelwit `Enemy` |
|---|---|---|---|
| `None` (een actor zonder team, zoals in de bestaande tests) | Ja | Ja | Ja |
| `Player` | Ja | Nee | Ja |
| `Enemy` | Nee | Ja | Nee |

De regel geldt op twee plekken: bij de doelkeuze en bij de sweep van een raakvenster. Een vijand kiest dus nooit een pop of een andere vijand, en zijn vuist die door een andere vijand gaat, raakt die niet.

### De speler wordt geraakt

| Situatie | Resultaat |
|---|---|
| Een slag van een vijand raakt de speler | De speler verliest de schade van die aanval, speelt een reactie naar de kant waar de slag binnenkomt en is `Staggered` tot de reactie uitfaadt |
| De speler was zelf aan het aanvallen | Zijn aanval stopt, zijn raak- en combovenster sluiten, de input buffer is leeg |
| De speler is `Staggered` | Aanvallen, counteren en springen starten niet. De stick beweegt het personage niet. Een nieuwe treffer komt wel aan en start de reactie opnieuw |
| Er is geen reactiemontage voor die kant | De montage van `Front`. Is die er ook niet, dan duurt `Staggered` `StaggerDuration` (0,4 s) zonder animatie |
| De levenspunten komen op nul | De speler speelt de nederlaagmontage en is `Defeated`: geen acties, geen doelwit meer. Na `RecoverDelay` (3 s) zijn de levenspunten weer vol en is hij `Free` |
| De speler is aan het counteren | Een slag komt niet aan (`ReceiveHit` geeft false) |
| De speler drukt op aanvallen terwijl hij `Staggered` is | De druk gaat in de input buffer. Is hij nog vers (0,4 s) als de reactie uitfaadt, dan start de aanval, op het doelwit in de stickrichting van dat moment. Een druk van voor de treffer is weg |
| De speler was midden in een combo | Een treffer zet de combo terug op stap 0 |
| De levenspunten komen op nul zonder slag (een effect, een val) | Ook `Defeated`, met de nederlaagmontage van `Front`, zonder `OnHitReceived` |
| Iets zet de levenspunten terug zonder `Revive()` | Het personage blijft `Defeated`. Rechtzetten gaat altijd via `Revive()` |

`OnHitReceived` meldt de schade van de slag, ook als er minder levenspunten over waren. Een nieuwe treffer in `Staggered` geeft geen `OnCombatStateChanged` (de toestand blijft dezelfde), wel `OnHitReceived`.

Een vijand reageert op een treffer volgens dezelfde regels, met één verschil: een verslagen vijand staat niet meer recht. Zijn capsule laat pawns door en hij verdwijnt na `DefeatedLifeSpan` (5 s).

### De aanvalsmanager

Eén pot per wereld. Een vijand vraagt een token voor hij zijn aanval aankondigt en geeft het terug als zijn aanval voorbij is.

| Situatie | Resultaat |
|---|---|
| Er zijn minder dan `MaxTokens` tokens uit, de vorige toekenning is minstens `MinTimeBetweenGrants` geleden en de vrager zit niet in zijn `HolderCooldown` | De vrager krijgt een token |
| Alle tokens zijn uit | Geweigerd |
| De vorige toekenning is korter dan `MinTimeBetweenGrants` geleden | Geweigerd, ook als er tokens vrij zijn |
| De vrager gaf zijn token minder dan `HolderCooldown` geleden terug | Geweigerd; een andere vijand komt eerst aan de beurt |
| De vrager heeft al een token | Toegekend, zonder dat er een tweede token uit gaat |
| Een houder wordt geraakt, gecounterd, verslagen of verdwijnt uit de wereld | Zijn token komt meteen vrij: het brein geeft het terug, ook in `EndPlay`. Een houder die vernietigd wordt zonder teruggave mag de pot nooit blokkeren: `GetNumTokensHeld()` telt hem meteen niet meer, en de eerstvolgende aanvraag ruimt hem op |
| `MaxTokens` is 0 of negatief | Niemand krijgt een token |
| Iemand geeft terug zonder een token te hebben | Er gebeurt niets, en hij krijgt geen cooldown |
| `MaxTokens` gaat omlaag terwijl er meer tokens uit zijn | Niemand verliest zijn token; nieuwe aanvragen wachten tot er weer plaats is |

Standaard: `MaxTokens` 1, `MinTimeBetweenGrants` 1,0 s, `HolderCooldown` 2,0 s. Het zijn de knoppen voor de moeilijkheid uit de projectomschrijving ("hoeveel vijanden tegelijk mogen aanvallen").

### Het brein van de vijand

| Toestand | Wat de vijand doet | Gaat naar |
|---|---|---|
| `Idle` | Staat stil | `Approach` zodra zijn doelwit binnen `EngageDistance` (1200 cm) komt. Daarna blijft hij betrokken |
| `Approach` | Loopt recht naar het doelwit | `Circle` zodra hij binnen `CircleRadius` + `CircleTolerance` staat |
| `Circle` | Houdt `CircleRadius` (350 cm) aan, met `CircleTolerance` (50 cm) speling, loopt traag rond het doelwit (`StrafeInputScale` 0,4) en wijkt uit voor buren binnen `SeparationDistance` (150 cm). Staat er een buur vlak voor hem in zijn looprichting, dan keert hij om | `Approach` als het doelwit verder dan `CircleRadius` + 2 × `CircleTolerance` weg is. `Telegraph` als zijn wachttijd om is, het doelwit binnen `AttackRange` (450 cm), op ongeveer dezelfde hoogte (`MaxTargetHeightDifference` van het combat-component) en in zicht staat, en hij een token krijgt |
| `Telegraph` | Staat stil, draait naar het doelwit, het countervenster staat open | `Attack` na `TelegraphDuration` (0,6 s) |
| `Attack` | Speelt zijn aanval via `URRCombatComponent::TryAttack`. Het countervenster blijft open tot zijn slag iets raakt, of tot zijn raakvenster sluit zonder treffer | `Recover` als de aanval voorbij is of niet kon starten. Het token gaat terug |
| `Recover` | Beweegt zoals in `Circle`, vraagt geen token | `Circle` na `RecoverDuration` (1,0 s), met een nieuwe wachttijd |
| `Staggered` | Niets. Token terug, countervenster dicht | `Circle` als zijn combat-component weer `Free` is |
| `Defeated` | Niets. Token terug, countervenster dicht | Blijft |

Verder:

- De wachttijd voor een aanval is een toevallige waarde tussen `MinAttackInterval` (1,5 s) en `MaxAttackInterval` (4,0 s), uit een `FRandomStream` met een zaadje per vijand, zodat een test hetzelfde verloop krijgt. `RandomSeed` 0 (de standaard) geeft elke vijand een eigen toevallig zaadje: de property is `EditDefaultsOnly`, dus met een vast getal zouden alle vijanden van dezelfde Blueprint gelijk lopen.
- De wachttijd loopt door als de vijand van `Circle` naar `Approach` moet. Anders wordt een speler die blijft bewegen nooit aangevallen. Na een aanval, een treffer of `Idle` begint een nieuwe wachttijd.
- Een geweigerd token: de vijand probeert het na `TokenRetryInterval` (0,5 s) opnieuw.
- Een vijand die het doelwit is van een lopende aanval van zijn eigen doelwit, beweegt niet. Zo landt de slag van de speler op een vijand die net nog cirkelde.
- Heeft de vijand geen doelwit, of is het verslagen, dan gaat hij naar `Idle` en geeft hij zijn token terug.
- Het doelwit is de pawn van de eerste speler, ook als die van pawn wisselt. Een test zet het met `SetTarget`; `SetTarget(nullptr)` betekent geen doelwit.
- Wie naar `Idle` terugviel, komt pas weer in actie als het doelwit opnieuw binnen `EngageDistance` komt.
- Een token en een open countervenster bestaan alleen in `Telegraph` en `Attack`. Elke andere toestand en `EndPlay` geven ze terug.
- De vijand kijkt in zijn looprichting. Pas bij `Telegraph` draait hij naar het doelwit, even snel als hij bij het lopen draait (`RotationRate` van zijn beweging, 500 graden per seconde).

### De waarschuwing

| Situatie | Resultaat |
|---|---|
| Het countervenster van een vijand opent | De widget boven zijn hoofd is zichtbaar |
| Het countervenster sluit (de slag raakt, het raakvenster sluit zonder treffer, de aanval stopt, de vijand wordt geraakt of gecounterd) | De widget is onzichtbaar |

Het countervenster en de waarschuwing zijn altijd tegelijk open: wat de speler ziet, is wat hij kan counteren. De waarschuwing blijft dus staan tot de vuist aankomt, en counteren kan tot dat moment, ook als de vijand al naar de speler uitvalt.

De eerste versie sloot het countervenster zodra het raakvenster opende. Taak 6 mat wat dat betekende: van op de ring opent het raakvenster van `AM_Attack_01` op 0,30 s, maar de vuist komt pas op 0,767 s aan. In die 0,467 s viel de vijand 260 cm uit zonder waarschuwing en deed een druk op counter niets. De regel is na de review van taak 6 gewijzigd.

### De counter

| Situatie | Resultaat |
|---|---|
| De speler drukt op counter terwijl een vijand binnen `MaxCounterDistance` (500 cm) een open countervenster heeft | De aanval van die vijand stopt en zijn token komt vrij. De speler speelt `CounterMontage` en warpt naar de vijand, tot op `CounterStandOffDistance`. De slag van de countermontage raakt de vijand via haar raakvenster, met `CounterDamage` (30) |
| De speler was zelf aan het aanvallen | Zijn aanval stopt en de counter begint. Een counter mag op elk moment van een eigen aanval |
| Er zijn meer vijanden met een open countervenster binnen bereik | Ze worden allemaal afgebroken. De speler warpt naar de dichtste; de andere krijgen `CounterDamage` op het moment van de druk |
| Geen vijand heeft een open countervenster binnen bereik | Er gebeurt niets. De druk wordt niet onthouden |
| De speler is `Staggered`, `Defeated`, in de lucht of al aan het counteren | Er gebeurt niets |
| De speler drukt op aanvallen tijdens de counter | De druk gaat in de input buffer. Is hij nog vers (0,4 s) als de countermontage begint uit te faden, dan start de aanval, op het doelwit in de stickrichting van dat moment. Met `AM_Counter_01` (uitfaden vanaf 0,75 s) telt dus elke druk vanaf 0,35 s; de slag landt rond 0,41 tot 0,46 s. Opnieuw te bekijken als de gepaarde counter een montage met een langere staart brengt |
| Er is geen `CounterMontage` ingesteld | De aanvallen worden afgebroken, elke vijand krijgt `CounterDamage` meteen, en de speler blijft `Free` |
| Een gecounterde vijand | Is `Staggered` met `CounteredMontage`; zonder die montage speelt zijn reactie van `Front` |
| De speler was midden in een combo | Na een counter begint de combo bij stap 0: een counter staat buiten de combo, zoals een treffer |
| Een aanvalsdruk van voor de counter zat nog in de buffer | Hij vervalt als de counter start, zoals bij een nieuwe aanval |
| Een vijand kreeg zijn `CounterDamage` op het moment van de druk | De vuist van de counter die later langs hem komt, raakt hem niet nog eens |
| Een vijand die niets aankondigde, staat in de baan van de counterslag | Hij wordt geraakt, zoals bij een aanval |

## Grens C++ en Blueprint

| Onderdeel | C++ (`ue-cpp-builder`) | Blueprint en assets (`ue-blueprint-builder`, scripts) |
|---|---|---|
| Teams | `ERRCombatTeam`, `RRCombatTeams::CanTarget` en `GetTeamOf`, `IRRCombatTarget::GetCombatTeam()` | Geen |
| Treffers op personages | `URRCombatComponent::HandleIncomingHit`, de toestanden `Countering`, `Staggered` en `Defeated`, `Revive()`, `RRHitReaction::ChooseMontage` | Geen |
| Speler | `ARRPlayerCharacter` implementeert `IRRCombatTarget`, krijgt een `URRHealthComponent` en `RecoverDelay` | Reactie- en nederlaagmontages op het combat-component van `BP_ThirdPersonCharacter` |
| Aanvalsmanager | `FRRAttackTokenPool` (zonder wereld), `URRAttackTokenSubsystem`, `FRRAttackTokenSettings` op `ARRGameMode` | Geen. De standaardwaarden staan in C++ |
| Vijand | `ARREnemyCharacter`, `URREnemyBrainComponent`, `RREnemyBrain` (rekenwerk zonder wereld), `FRREnemyTuning` | `BP_Enemy_Basic`: mesh, Animation Blueprint, moveset, montages, afstelling |
| Waarschuwing | Het `UWidgetComponent` op de vijand en wanneer het zichtbaar is | `WBP_AttackWarning`: hoe het eruitziet |
| Counter | `TryCounter`, het countervenster, `HandleCountered`, `ARRPlayerCharacter::DoCounter` | `IA_Counter`, de mapping in `IMC_Default`, `AM_Counter_01`, de waarden op het combat-component |
| Data | Geen nieuw type: de vijand gebruikt `URRMoveset` | `DA_Moveset_Enemy_Basic` |
| Level | Geen | Drie vijanden in `Lvl_ThirdPerson` |

Haken voor Blueprint, met hun specifiers:

| Klasse | Haak |
|---|---|
| `URRCombatComponent` | `TryCounter()` `BlueprintCallable`; `Revive()` `BlueprintCallable`; `IsCounterWindowOpen()` `BlueprintPure`; `OnCombatStateChanged(Component, NewState, OldState)`, `OnHitReceived(Component, Instigator, Damage, bDefeated)` en `OnCounterWindowChanged(Component, bOpen)` `BlueprintAssignable`; `HitReactionMontages`, `DefeatMontages`, `StaggerDuration`, `CounterMontage`, `CounteredMontage`, `CounterDamage`, `MaxCounterDistance`, `CounterStandOffDistance` `EditDefaultsOnly, BlueprintReadOnly` |
| `ARRPlayerCharacter` | `DoCounter()` `BlueprintCallable`; `CounterAction` en `RecoverDelay` `EditDefaultsOnly` |
| `ARREnemyCharacter` | `DefeatedLifeSpan` `EditDefaultsOnly`; de componenten `VisibleAnywhere, BlueprintReadOnly` |
| `URREnemyBrainComponent` | `GetState()` `BlueprintPure`; `OnEnemyStateChanged(Brain, NewState, OldState)` `BlueprintAssignable`; `Tuning` en `RandomSeed` `EditDefaultsOnly, BlueprintReadOnly` |
| `URRAttackTokenSubsystem` | `SetSettings(const FRRAttackTokenSettings&)` `BlueprintCallable` en `GetNumTokensHeld()` `BlueprintPure`, categorie `Combat\|Attack Tokens` |
| `FRRAttackTokenSettings` | `BlueprintType`; `MaxTokens`, `MinTimeBetweenGrants` en `HolderCooldown` `EditAnywhere, BlueprintReadWrite` |
| `ARRGameMode` | `AttackTokens` `EditDefaultsOnly`, categorie `Combat` |

Bestaande namen die hernoemd of verwijderd worden: geen. `ERRCombatState` krijgt drie waarden achteraan, zodat bestaande assets hun waarde houden. `ARRTrainingDummy::ChooseReactionMontage` blijft bestaan en roept `RRHitReaction::ChooseMontage` aan.

## Bronnen

Fab-catalogus ([`../fab-catalogus.md`](../fab-catalogus.md)), nagekeken op 22 dec 2026:

| Pack | Oordeel voor deze fase |
|---|---|
| Parry Attack System (counters en finishers, 5.0 tot 5.6, score 3,4) | Niet gebruikt. De regels van de counter staan in ons eigen component; de animaties komen via Motion Matched Interactions (keuze van Jonas) |
| Hyper Outliner and Symbol System V5 | Kan aanvallers omlijnen. Niet in deze fase: de waarschuwing is een widget. Blijft een open vraag samen met de markering van het gekozen doelwit |
| Military Mercenary Bandit (basisvijand, UE4-skelet) en Sci-fi Mech | Niet in deze fase. De basisvijand is de mannequin (`SKM_Manny_Simple`), zodat alle bestaande animaties passen. Een eigen uiterlijk vraagt een pack toevoegen en Jonas' ja |
| Flexible Combat System - Basic (50 combat-animaties) | Niet toegevoegd. Blijft een bron voor een countermontage als de tijdelijke niet volstaat |
| Advanced AI Spawn System | Fase 6 |

Er komt dus geen pack bij. Alle animaties van deze fase staan al in het project: `MM_Attack_01` (aanval van de vijand), `MM_Attack_02` (de counter, vrij sinds de Kimodo-stoot de tweede slag werd) en de reactie- en nederlaagmontages van fase 2.

UE 5.9 ([`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md)):

| Functie | Wat we ermee doen |
|---|---|
| StateTree (completion-status, geforceerde transities) | Niet in deze fase, zie [Ontwerpkeuzes](#ontwerpkeuzes-en-bekende-grenzen). Het rekenwerk van het brein staat los, zodat StateTree-taken het later kunnen aanroepen |
| Motion Warping: warp-doel vastleggen bij het begin van het venster, een component volgen met een offset | De aanval van de vijand mikt op waar de speler stond toen de aanval startte; dat is wat we willen, want zo kan de speler eruit lopen. Voor de speler die een cirkelende vijand aanvalt, meet taak 6 of de slag landt. Landt ze niet, dan is het volgen van het doelwit met `AddOrUpdateWarpTargetFromComponent` de volgende stap |
| In-world widgets die met de scène mengen (experimenteel) | Niet geprobeerd. De waarschuwing is een gewone widget in schermruimte: het was het uitgangspunt, en de proef vraagt een open editor met beeld, terwijl deze fase zonder editorvenster gebouwd is. Blijft een kandidaat voor het moment dat de waarschuwing een eigen ontwerp krijgt |
| Widget-API voor scripts (`WidgetBlueprintEditorSubsystem`, experimenteel) | Gebruikt in taak 5: `fase4_assets.py` maakt `WBP_AttackWarning` ermee, zonder editorvenster en zonder `ue-blueprint-builder` |
| Socket-warp voor gepaarde counters | Niet nodig: de gepaarde counter komt via Motion Matched Interactions |
| `warp_rotation_time_multiplier` op Skew Warp | Taak 7 |
| UAF | De nieuwe combat-scenario's draaien op het personage met de Animation Blueprint en op het UAF-proefpersonage. `URRCombatComponent` krijgt niets wat alleen een Animation Blueprint kan |

## Taken

Eén taak is één beurt van één builder. Na elke taak volgt een review door `ue-qa-reviewer`; pas na een akkoord en groene tests commit de hoofdsessie en begint de volgende taak.

| Nr | Builder | Taak | Klaar als |
|---|---|---|---|
| 1 | `ue-cpp-builder` | Teams, treffers op personages, de speler als doelwit | Volledige build geslaagd, alle bestaande tests en de nieuwe van taak 1 groen |
| 2 | `ue-cpp-builder` | De aanvalsmanager | Idem, met de tests van taak 2 |
| 3 | `ue-cpp-builder` | De vijand, zijn brein, het countervenster en de waarschuwing | Idem, met de tests van taak 3 |
| 4 | `ue-cpp-builder` | De counter | Idem, met de tests van taak 4 |
| 5 | Hoofdsessie met scripts, `ue-blueprint-builder` voor de widget | De assets | Assets bestaan en zijn teruggelezen; een tweede run van het script wijzigt niets |
| 6 | `ue-cpp-builder` | Tests op de echte assets | Idem, met de tests van taak 6 |
| 7 | Hoofdsessie met script, `ue-cpp-builder` voor de test | Vroeg draaien | Montages opnieuw gemaakt, test groen, de bestaande metingen van fase 2 en 3 blijven binnen hun grenzen |

### Taak 1: teams, treffers en de speler als doelwit

1. `Combat/RRCombatTeams.h`: `ERRCombatTeam` (`UENUM`), `RRCombatTeams::CanTarget(Attacker, Target)` volgens de tabel, en `RRCombatTeams::GetTeamOf(const AActor&)` (het team van een `IRRCombatTarget`, anders `None`). `IRRCombatTarget::GetCombatTeam()` met `None` als standaard. `ARRTrainingDummy::CanBeTargetedBy` past de teamregel toe.
2. `RRHitReaction::ChooseMontage(Montages, VictimForward, StrikeDirection)`: de montage voor de kant waar de slag binnenkomt, anders die van `Front`, anders null. De pop gebruikt ze.
3. `URRCombatComponent`: de toestanden `Countering`, `Staggered` en `Defeated`; `HandleIncomingHit(const FRRHitInfo&)` volgens de tabel "De speler wordt geraakt", met schade via de `URRHealthComponent` van de eigenaar als die er is; `Revive()`; `OnCombatStateChanged` en `OnHitReceived`. Een personage mag nooit in `Staggered` blijven hangen: verdwijnt de reactiemontage zonder melding (de mesh of de animatie wisselt), dan maakt een timer het vrij.
4. `ARRPlayerCharacter`: implementeert `IRRCombatTarget` (team `Player`), krijgt `URRHealthComponent`, geeft `ReceiveHit` door aan het combat-component, en staat `RecoverDelay` na een nederlaag weer recht (0: blijft liggen). `DoMove` voegt geen beweging toe zolang het combat-component niet `Free` of `Attacking` is, maar geeft de stickrichting wel altijd door: de doelkeuze van een aanval uit de buffer leest ze. Springen start alleen in `Free`, zoals sinds fase 2 (de eerste versie van deze zin liet springen ook in `Attacking` toe; dat was een fout in de spec).
5. Tests. Zonder wereld: `CanTarget` (elke cel van de tabel), `ChooseMontage`. Scenario's in `RRCombatTestScene.cpp`, op beide personages: een treffer kost levenspunten en geeft `Staggered` en daarna `Free`; een treffer breekt de eigen aanval af en maakt de buffer leeg; `Staggered` zonder montage eindigt na `StaggerDuration`; een verdwenen reactiemontage laat het personage niet vastzitten; nederlaag en rechtstaan; aanvallen en springen starten niet in `Staggered`; de teamregel bij de doelkeuze en bij de sweep.

### Taak 2: de aanvalsmanager

1. `Combat/RRAttackTokens.h`: `FRRAttackTokenSettings` (`USTRUCT`) en `FRRAttackTokenPool`, zonder wereld en zonder actors. Houders zijn getallen (`uint32`), tijd komt als argument binnen: `TryAcquire(Id, Now)`, `Release(Id, Now)`, `Holds(Id)`, `NumHeld()`, `Forget(Id)`, en `SetSettings` om de instellingen te zetten.
2. `Combat/RRAttackTokenSubsystem.h`: `URRAttackTokenSubsystem` (`UWorldSubsystem`) met `RequestToken(AActor*)`, `ReleaseToken(AActor*)`, `HasToken(const AActor*)`, `SetSettings`, `GetNumTokensHeld()`. Het houdt per houder een zwakke verwijzing bij en ruimt bij elke aanvraag houders op die niet meer bestaan. Gebouwd: de sleutel is `TObjectKey<AActor>` (objectindex plus serienummer) met een eigen oplopend nummer per houder, zodat een nieuwe actor op de index van een vernietigde geen token of cooldown erft. Het subsystem bestaat alleen in spelwerelden (Game en PIE), niet in de editorwereld. `GetNumTokensHeld()` telt alleen houders die nog bestaan.
3. `ARRGameMode`: `AttackTokens` (`EditDefaultsOnly`), doorgegeven aan het subsystem bij de start van het spel.
4. Tests zonder wereld voor elke rij van de tabel "De aanvalsmanager". In een testwereld: een houder die vernietigd wordt zonder teruggave, blokkeert de pot niet.

### Taak 3: de vijand, zijn brein, het countervenster en de waarschuwing

1. `AI/RREnemyBrain.h`: `ERREnemyState` (`UENUM`), `FRREnemyTuning` (`USTRUCT`, alle waarden uit de tabel als `EditAnywhere`) en het rekenwerk zonder wereld: de bewegingsinvoer per toestand (naderen, ring houden, rondlopen, uitwijken voor buren; horizontaal, lengte hoogstens 1), de wissel tussen `Approach` en `Circle` met hysterese, en of een aanval mag starten (afstand, zicht, doelwit aanvalbaar).
2. `AI/RREnemyBrainComponent.h`: de toestandsmachine uit de tabel. Het brein geeft zijn token terug in `EndPlay`, voor elke reden: het vangnet van de aanvalsmanager werkt pas na `Destroy()` of een garbage collection. Het component tikt, want bewegingsinvoer moet elke frame komen; alles wat op tijd wacht, vergelijkt tijdstippen in plaats van af te tellen.
3. `URRCombatComponent`: `OpenCounterWindow()`, `CloseCounterWindow()`, `IsCounterWindowOpen()` en `OnCounterWindowChanged`. Het venster opent alleen in `Free` en sluit vanzelf: zodra het eerste raakvenster van de aanval opent, als de aanval stopt, en bij een treffer of nederlaag. Het kan dus nooit open staan in `Staggered` of `Defeated`. Erbij gekomen bij het bouwen: `FinishLostAttack()` (verdwijnt de aanvalsmontage zonder melding, dan zou de vijand zijn token voorgoed houden; het brein roept dit aan in `Attack`), en `CanAttack` en `HasLineOfSight` zijn publiek, zodat het brein dezelfde regels vraagt als de aanval zelf.
4. `Character/RREnemyCharacter.h`: `ARREnemyCharacter` (`ACharacter`, `IRRCombatTarget`, team `Enemy`) met `URRCombatComponent`, `UMotionWarpingComponent`, `URRHealthComponent`, `URREnemyBrainComponent` en een `UWidgetComponent` `AttackWarning` (schermruimte, boven het hoofd, onzichtbaar tot het countervenster opent). `AAIController` als controller, automatisch bij plaatsen en spawnen. Loopsnelheid 300 cm/s. Bij een nederlaag: capsule laat pawns door, `SetLifeSpan(DefeatedLifeSpan)`. Capsule en mesh negeren het camerakanaal, anders trekt een vijand die achter de speler langs cirkelt de camera naar voren (de camera-arm is 400 cm, de ring 350 cm).
5. `RobotRoguelite.Build.cs`: `AIModule`.
6. Tests. Zonder wereld: elke regel van het rekenwerk. In een testwereld, met een vijand van de C++-klasse en een moveset die de test zelf maakt: van 1500 cm blijft hij `Idle`, binnen `EngageDistance` nadert hij en houdt hij de ring; twee vijanden met één token kondigen nooit tegelijk aan en komen binnen een redelijke tijd allebei aan de beurt; de waarschuwing is zichtbaar van het begin van `Telegraph` tot het raakvenster opent; de aanval raakt een stilstaande speler en kost hem levenspunten; een treffer op een vijand in `Telegraph` breekt de aankondiging af en geeft het token terug; een verslagen of vernietigde vijand geeft zijn token terug; een vijand die het doelwit is van een lopende aanval van de speler, beweegt niet. De teamregel met een echte aanvaller van team `Enemy` (toegevoegd na de review van taak 1): de vijand kiest geen pop en geen andere vijand, en zijn vuist door een andere vijand raakt die niet. Het doelwit in die test is een `ARRTestCombatTarget`, want de pop en de speler passen de regel zelf toe en zouden een fout in het component verbergen.

### Taak 4: de counter

1. `URRCombatComponent`: `TryCounter()` en `HandleCountered(AActor* CounteredBy)` volgens de tabel "De counter", met de instellingen `CounterMontage`, `CounteredMontage`, `CounterDamage` (30), `MaxCounterDistance` (500 cm) en `CounterStandOffDistance` (90 cm). Gebouwd: een counter is een slag zoals een aanval, met hetzelfde warp target (`AttackTarget`) en dezelfde raakvensters; het gedeelde deel van `TryAttack` staat in `BeginStrike` en `AbortStrike`. Een timer (de duur van de montage plus 0,1 s) maakt een speler vrij die in `Countering` zou blijven hangen. Bij schade op het moment van de druk komt eerst de schade en dan `HandleCountered`, anders verdringt de gewone reactie meteen `CounteredMontage`. Tijdens `Countering` geeft `HandleIncomingHit` false. De schade van het raakvenster tijdens de counter is `CounterDamage`.
2. `ARRPlayerCharacter`: `CounterAction` en `DoCounter()`.
3. Scenario's in `RRCombatTestScene.cpp`, op beide personages, één per rij van de tabel. De belangrijkste: een counter tijdens `Telegraph` laat de aanval van de vijand nooit landen, kost de vijand `CounterDamage`, laat de levenspunten van de speler ongemoeid en geeft het token terug. Ook: een slag op de speler tijdens `Countering` komt niet aan (de rij uit "De speler wordt geraakt" die in taak 1 nog niet te testen was), en de aanval die na de counter uit de buffer start, kiest het doelwit in de stickrichting.

### Taak 5: de assets

Alles wat kan via `Tools/EditorScripts/fase4_assets.py`, herhaalbaar en zonder editorvenster, zoals `fase2_assets.py` en `fase3_assets.py`. Het script bewaart alleen wat verschilt en leest terug wat het schreef.

| Asset | Inhoud |
|---|---|
| `/Game/Input/Actions/IA_Counter` | Digitaal. In `IMC_Default`: Y op de controller (`Gamepad_FaceButton_Top`) en de rechtermuisknop |
| `/Game/Combat/Animations/AM_Counter_01` | Uit `MM_Attack_02`, opgezet zoals de aanvalsmontages (warp-venster, gemeten raakvenster, `DisableFootIK`), zonder combovenster |
| `/Game/Combat/Materials/MI_Enemy_Basic_01` en `_02` | Kinderen van de twee materialen van de mannequin, met `Paint Tint` op donkerrood |
| `BP_ThirdPersonCharacter` | `CounterAction`; op het combat-component `CounterMontage`, `HitReactionMontages` (`AM_HitReact_Front`, `_Back`) en `DefeatMontages` (`AM_Death_*`) |
| `/Game/Combat/Data/DA_Moveset_Enemy_Basic` | Eén stap met `AM_Attack_01`, schade 10 |
| `/Game/Combat/Blueprints/BP_Enemy_Basic` | Kind van `ARREnemyCharacter`: `SKM_Manny_Simple` met `ABP_Unarmed`, de moveset, dezelfde reactie- en nederlaagmontages, `WBP_AttackWarning` als widgetklasse. Een rode tint op het materiaal als dat met een materiaalinstantie kan |
| `/Game/Combat/UI/WBP_AttackWarning` | Een eenvoudig waarschuwingsteken: een oranjerood vlak (`Border` als rootwidget) met een uitroepteken (`TextBlock`). Het script maakt het zelf, met de widget-API voor scripts van UE 5.9 (`WidgetBlueprintEditorSubsystem`); `ue-blueprint-builder` was niet nodig |
| `Lvl_ThirdPerson` | Drie `BP_Enemy_Basic`, minstens 1500 cm van de startplek en van de poppen, zodat de hoek met de poppen rustig blijft tot de speler naar de vijanden loopt. Ze staan op de begane grond achter de startplek, op (-1550, 0), (-1500, 500) en (-1500, -500): de middelste in het verlengde van de helling achter de start |

Gemaakt op 23 dec 2026, in één run zonder editorvenster; een tweede run wijzigde en bewaarde niets.

Gemeten door het script voor `AM_Counter_01` (1,00 s lang, eindafstand 90 cm, `MaxCounterDistance` 500 cm):

| | Waarde |
|---|---|
| Warp-venster | 0 tot 0,50 s, de animatie legt zelf 90 cm af |
| Raakvenster | `hand_l`, 0,30 tot 0,55 s, straal 20 cm |
| Uitfaden | vanaf 0,75 s |
| Eerste treffer van 90 cm | 0,408 s |
| Eerste treffer van 150, 250 en 350 cm | 0,417, 0,433 en 0,442 s |
| Eerste treffer van 500 cm | 0,458 s |
| Dichtste nadering van de hand | 39 cm binnen de capsule, op elke afstand |

Uit de verkenning: de reactiemontages (`AM_HitReact_Front`, `_Back`) hebben geen root motion en verplaatsen de speler niet. De nederlaagmontages (`AM_Death_*`) hebben root motion en verplaatsen wie valt 126 tot 218 cm; ze faden niet vanzelf uit.

### Taak 6: tests op de echte assets

1. `RealEnemyBlueprintIsComplete`: `BP_Enemy_Basic` laadt, zijn moveset heeft geen problemen, de reactie- en nederlaagmontages en de widgetklasse zijn gezet.
2. `RealPlayerCounterSetupIsComplete`: `CounterMontage` heeft een warp- en een raakvenster, `CounterAction` is gezet, en de speler heeft reactiemontages.
3. `RealEnemyAttackHitsPlayer`: een echte vijand op de ring kondigt aan en raakt een stilstaande speler; de test meet de tijd van het begin van de waarschuwing tot de treffer.
4. `RealCounterConnects`: counter tijdens de waarschuwing; de slag van `AM_Counter_01` raakt de vijand in een raakvenster van de montage, en de speler eindigt op de eindafstand. Drie gevallen: van de ring, van 495 cm, en met de vijand achter de rug (uit de review).
5. `RealPlayerHitsCirclingEnemy`: de eerste slag van de combo landt op een vijand die net nog cirkelde.
6. `RealGameModeIsOurs` (uit de review van taak 2): de klasse uit `GlobalDefaultGameMode` laadt en is een kind van `ARRGameMode`. `BP_ThirdPersonGameMode` komt daar via een CoreRedirect; de test pint die vast.
7. `RealDefeatMovesAndRecovers` (uit de reviews): een speler met zijn echte nederlaagmontages blijft liggen tot `Revive()`, verschuift zo ver als de root motion van de montage, en staat daarna weer recht.
8. `RealLevelHasEnemies`: `Lvl_ThirdPerson` heeft drie `BP_Enemy_Basic`, geteld via het assetregister zonder het level te laden.

Gemeten op 23 dec 2026 (gelijk op de Animation Blueprint en op UAF):

| Wat | Waarde |
|---|---|
| Vijand raakt de speler, van 350 cm met `AM_Attack_01` | De treffer valt 1,350 s na het begin van de waarschuwing (0,767 s in de montage) |
| Hoe lang de waarschuwing er staat | 1,350 s, tot in het frame van de treffer. Bij de eerste regel (sluiten als het raakvenster opent) was dat 0,883 s |
| Verschuiving van de speler door de reactie | 0,00 cm |
| Counter van 350 cm | De treffer valt 0,450 s na de druk; de speler eindigt op 90,0 cm van waar de vijand stond |
| Counter van 495 cm | 0,467 s na de druk, eindafstand 90,0 cm |
| Counter op een vijand achter de rug (350 cm, 180 graden) | 0,450 s na de druk, eindafstand 90,0 cm. Als het raakvenster opent, staat de speler nog 3,1 graden naast de vijand (0,3 graden bij een vijand op 42 graden); bij de treffer 0,0 |
| Speler raakt een cirkelende vijand (120 cm/s op 351 cm) | De opener raakt 0,717 s na de druk; de vijand liep tot dan nog 0,9 cm uit |
| Verschuiving bij een nederlaag | Front 127,3 cm, Back 195,5 cm, Left 204,0 cm, Right 218,3 cm: telkens de root motion van de montage |

### Na de review van taak 6: het countervenster blijft open tot de treffer

Gebouwd op 23 dec 2026, als eigen ronde na de commit van taak 6 en 7. De regel en de reden staan onder [De waarschuwing](#de-waarschuwing). In de code: `OpenHitWindow` sluit het countervenster niet meer, `SweepHitWindow` sluit het zodra een doelwit geraakt wordt (net voor `ReceiveHit`), en `CloseHitWindow` sluit het als er geen raakvenster meer open is.

Gemeten met de echte assets, van op de ring (350 cm), gelijk op de Animation Blueprint en op UAF:

| Wat | Waarde |
|---|---|
| De waarschuwing staat er | 1,350 s (was 0,883 s), waarvan 28 frames met een open raakvenster |
| Verdwijnen tegenover de treffer | In hetzelfde frame |
| Een slag die mist | De waarschuwing verdwijnt op 0,517 s in de aanval, als het raakvenster sluit (0,50 s); de aanval zelf loopt tot 1,083 s |
| Counter in het frame voor de treffer | Countert nog. Na de treffer is het venster dicht en is de speler `Staggered` |

Counter terwijl de vijand al uitvalt (`RealCounterDuringLunge`; het raakvenster opent na 17 frames, de slag zou landen na 45):

| Druk | Vijand al uitgevallen | Afstand bij de druk | Treffer van de counter na de druk | Vijand verschuift nog | Eindafstand |
|---|---|---|---|---|---|
| Als het raakvenster opent | 10,6 cm | 339,9 cm | 0,450 s | 0,0 cm | 90,0 cm |
| Halverwege de uitval | 131,6 cm | 218,8 cm | 0,433 s | 0,0 cm | 90,0 cm |
| Een frame voor de treffer | 244,3 cm | 106,1 cm | 0,417 s | 0,0 cm | 90,0 cm |

De eerste run van deze ronde was rood op het middelste geval: de vijand schoof na de druk nog 15,7 cm door (6,0 en 7,8 cm in de andere twee) en de speler bleef op 93,4 cm steken. Sinds `HandleCountered` de snelheid van de vijand op nul zet, is dat 0,0 cm. Hoe het abrupte stoppen oogt, is niet bekeken.

### Bekeken in Play in Editor

Op 23 dec 2026, na alle bouwrondes, met `Tools/EditorScripts/fase4_kijken.py`. Het script start de editor, speelt het level, zet de speler op de begane grond op 6 meter van de vijanden, wacht op een aankondiging, laat de eerste aanval landen, countert de tweede en bewaart schermafdrukken. Niemand speelt: de speler staat stil. Twee runs, elk ongeveer 55 s van start tot afsluiten, 47 en 54 beelden per seconde op de laptop.

![De waarschuwing boven de vijand die aankondigt](fase-4-waarschuwing.png)

![De eerste aanval landt](fase-4-treffer.png)

![De counter](fase-4-counter.png)

![De waarschuwing blijft staan terwijl de vijand uitvalt](fase-4-uitval.png)

Wat het liet zien:

- De drie vijanden staan op de vloer, zijn rood, komen op de speler af en cirkelen.
- Er kondigt telkens één vijand aan. De waarschuwing (`WBP_AttackWarning`) staat boven zijn hoofd: een oranje vlak met een wit uitroepteken.
- De eerste aanval landde 1,26 en 1,34 s na het begin van de waarschuwing (de test meet 1,350 s bij vaste frames), en de waarschuwing verdween in hetzelfde frame. De speler ging van 100 naar 90 levenspunten.
- De counter op de tweede aankondiging brak de aanval af; die vijand ging van 100 naar 70.
- De volgende vijand kondigde 0,2 tot 0,3 s na de treffer al aan. Met drie vijanden en één token komt er ongeveer elke anderhalve seconde een aanval; `MinTimeBetweenGrants` en `HolderCooldown` op de GameMode zijn de knoppen.

Wat opviel en niet opgelost is:

- **Een vijand kan het beeld vullen.** De vijand negeert het camerakanaal (anders trok hij de camera naar voren), dus een vijand die tussen de camera en de speler doorloopt, staat groot in beeld. Zie de schermafdruk van de counter.
- **De editor zit op de laptop boven zijn videogeheugen.** Tijdens het spelen meldde de viewport "Video memory has been exhausted" (ongeveer 200 MB boven het budget); het log noemt 3,5 tot 4,3 GB in gebruik tegen een budget van 3,3 GB. Dat is de editor met al zijn plugins, niet het level. Of het ook zonder editor speelt, is niet gemeten.
- De rode tekst in de schermafdrukken is die melding van de engine.
- Niet bekeken: beweging. Een schermafdruk toont niet hoe het cirkelen, het abrupte stoppen na een counter of de snelle draai ogen. Dat blijft voor Jonas.

### Taak 7: vroeg draaien bij een doelwissel

Stap 1 uit [`../referenties/doelwissel-in-de-combo.md`](../referenties/doelwissel-in-de-combo.md#1-vroeg-draaien-in-plaats-van-over-de-hele-slag): in `setup_attack_montage` van `fase2_assets.py` krijgt elke aanval een `warp_rotation_time_multiplier`, zo dat de draai klaar is aan het einde van de aanloop, en een `warp_max_rotation_rate` als vangnet.

Gebouwd op 23 dec 2026. De aanloop eindigt waar het eerste raakvenster van de aanval opent. `warp_rotation` in `fase2_assets.py` rekent per montage twee waarden uit:

- De `WarpRotationTimeMultiplier`. De engine draait elke frame het deel `dt / (resterende venstertijd x multiplier)` van wat nog te draaien is. Zonder grens rest na de aanloop nog `((T - aanloop) / T) ^ (1 / multiplier)` van de hoek; de multiplier is zo gekozen dat dat 1 procent is.
- De `WarpMaxRotationRate`, met de rotatiemethode `SlerpWithClampedRate`. Zonder grens doet een draai van 180 graden in de eerste frame al tientallen graden. De grens laat 180 graden passen in 75 procent van de aanloop.

De twee werken op elkaar in: een grote draai loopt eerst een tijd op de grens en begint pas daarna uit te lopen, dus er rest meer dan die 1 procent. De eerste versie rekende met 3 procent en 85 procent en hield daar geen rekening mee. De test van deze taak viel daarop rood uit: slag 3 op een pop op 180 graden stond nog 12,6 graden naast het doelwit toen de slag vertrok. Met de bijgestelde waarden is dat 5,0 graden.

| Montage | Warp-venster | Aanloop | Multiplier | Grens (graden per seconde) |
|---|---|---|---|---|
| `AM_Attack_01` | 0 tot 0,80 s | 0,30 s | 0,102 | 800 |
| `AM_Attack_Kimodo_01` | 0 tot 0,50 s | 0,40 s | 0,349 | 600 |
| `AM_Attack_03` | 0 tot 1,33 s | 0,25 s | 0,045 | 960 |
| `AM_Attack_Opener_01` | 0 tot 0,73 s | 0,59 s | 0,349 | 409 |
| `AM_Attack_02` (reserve) en `AM_Counter_01` | 0 tot 0,50 s | 0,30 s | 0,199 | 800 |

Gemeten door `RealEarlyTurnOnTargetSwitch` (de hoek tussen de capsule en het doelwit op het moment dat het eerste raakvenster opent; "zonder" is dezelfde montage met de standaard van Skew Warp):

| Slag | Pop op | Met vroeg draaien | Zonder | Bij de treffer, met en zonder | Snelste frame en grens (graden per seconde) |
|---|---|---|---|---|---|
| 2, `AM_Attack_Opener_01` | 90 graden | 0,6 | 16,8 | 0,0 en 2,1 | 360 en 409 |
| 2, `AM_Attack_Opener_01` | 180 graden | 1,7 | 33,5 | 0,0 en 4,2 | 409 en 409 |
| 2, `AM_Attack_Kimodo_01` | 90 graden | 0,7 | 18,7 | 0,1 en 6,2 | 533 en 600 |
| 2, `AM_Attack_Kimodo_01` | 180 graden | 2,1 | 37,3 | 0,1 en 6,2 | 600 en 600 |
| 3, `AM_Attack_03` | 90 graden | 0,7 | 74,1 | 0,0 en 8,0 | 960 en 960 |
| 3, `AM_Attack_03` | 180 graden | 5,0 | 148,1 | 0,0 en 11,4 | 960 en 960 |

Elke slag raakt de pop één keer, met de schade van die aanval. De test eist hoogstens 3,0 graden bij 90 en 7,0 bij 180, en dat de kopie zonder vroeg draaien minstens vier keer verder van het doelwit staat. `RealTurnAttackPerSector` bleef groen met ongewijzigde grenzen (hoogstens 20,5 graden warp en 497 graden per seconde). `RealMovesetIsComplete` eist nu dat elke aanval zonder hoek- of kantvoorwaarde vroeg draait.

De draai-aanvallen (`AM_Attack_Turn_*`) houden de standaard (`Slerp`, 1, geen grens): hun draai zit in de animatie, Skew Warp draait hoogstens 22,5 graden bij, en `RealTurnAttackPerSector` bewaakt hun draaisnelheid. De counter draait ook vroeg. Omdat de basisvijand `AM_Attack_01` speelt, draait ook hij vroeg naar waar de speler stond.

Volgorde: de montages zijn opnieuw gemaakt voor taak 6 begon (alle 217 tests bleven groen), en de test van deze taak is in dezelfde beurt van de builder geschreven als de tests van taak 6. Zo was er één bouwronde en één review minder nodig. De test speelt stap 2 en stap 3 van de echte combo op een pop op 90 en op 180 graden en kijkt na dat de capsule na de aanloop binnen een paar graden van het doelwit staat en dat de slag nog raakt. De draai-aanvallen bewaakt hij niet; dat blijft het werk van `RealTurnAttackPerSector`.

Na de review rekent het script de draai ook zelf na. `predicted_remaining` in `fase2_assets.py` speelt de formule van de engine na (`RootMotionModifier.cpp`, `SlerpWithClampedRate` met lineaire easing) en het script weigert een aanval die na de aanloop nog meer dan 7 graden naast een doelwit op 180 graden zou staan. De draaisnelheid is begrensd op 1000 graden per seconde (`EARLY_TURN_MAX_RATE`): een aanval met een aanloop van 0,15 s zou anders ongemerkt 1600 graden per seconde krijgen, en met de grens weigert het script haar. De narekening is een schatting; de test meet 1 tot 2 graden meer. Bij 30 beelden per seconde rest er volgens de narekening minder dan bij 60, bij 120 iets meer (hoogstens 4,4 graden voor slag 3); gemeten is alleen 60. Het script zet en controleert ook `AddRotationEasingFunc` op `Linear` (experimenteel in UE 5.9): de formule geldt alleen daarmee.

Deze taak staat los van de vijanden. Ze zit in deze fase omdat ze alleen het script en de montages raakt en dus niet botst met de branch die de Animation Blueprint van de speler vervangt.

## Tests

Uitgangspunt (nulmeting op de laptop, 22 dec 2026, stand `cdcac16`): build geslaagd, 103 van 103 tests groen in 21,62 s. De namen en het aantal per taak volgen hieronder naarmate de taken af zijn.

| Na taak | Tests | Nieuw |
|---|---|---|
| Nulmeting | 103 | |
| 1 | 127 | `Combat.Teams.CanTarget` en `.GetTeamOf`, `Combat.HitReaction.ChooseMontage`, `Combat.Dummy.TeamRule`. Onder `Combat.Hit.` en `UAFProef.Hit.` (elk scenario op beide personages): `PlayerHitStaggers`, `PlayerHitInterruptsAttack`, `StaggerWithoutMontageEnds`, `StaggerSurvivesLostMontage`, `StaggerBlocksActions`, `PlayerDefeatAndRevive`, `TeamRuleTargetSelection`, `TeamRuleSweep`, `StaggerBufferedAttackReadsStick`. Onder `Combat.Attack.` en `UAFProef.Attack.`: `HitSameMontageBackToBack` |
| 2 | 142 | Onder `Combat.AttackTokens.`: `GrantsFreeToken`, `RefusesWhenAllOut`, `MinTimeBetweenGrants`, `HolderCooldown`, `HolderAsksAgain`, `ReleaseWithoutToken`, `Forget`, `LowerMaxTokens`, `NoTokens`. Onder `Combat.AttackTokenSubsystem.`: `WorldTypes`, `DefaultSettings`, `DestroyedHolder`, `ReusedObjectId`, `LowerMaxTokens`, `GameModeSettings` |
| 3 | 189 | Onder `AI.EnemyBrain.`: `ShouldEngage`, `ApproachOrCircle`, `ApproachInput`, `RingInput`, `OrbitInput`, `SeparationInput`, `CanStartAttack`, `AttackInterval`, `ReverseOrbit`. Onder `Combat.Enemy.` en `UAFProef.Enemy.` (de speler wisselt van personage, de vijand draait altijd op de Animation Blueprint): `EngagesAndHoldsRing`, `KeepsWaitingWhileChasing`, `TakeTurns`, `WarningFollowsCounterWindow`, `AttackHitsPlayer`, `HitGivesUpTurn`, `DefeatFreesToken`, `StandsStillWhenAttacked`, `TeamRule`, `RetriesRefusedToken`, `WithoutTargetIdles`, `TargetsFirstPlayer`, `NeedsRangeAndSight`, `KeepApart`, `AttackThatStopsGivesUpTurn`, `TurnAroundWhenTheyMeet`, `WaitComesFromSeed`, `IgnoresTargetOnOtherLevel`. Onder `Combat.Hit.` en `UAFProef.Hit.`: `CounterWindow` |
| 4 | 217 | Onder `Combat.Counter.` en `UAFProef.Counter.`: `BreaksTelegraph`, `BreaksRunningAttack`, `NothingToCounter`, `BlocksIncomingHit`, `BufferedAttackReadsStick`, `TwoAttackers`, `WithoutMontage`, `SurvivesLostMontage`, `PlayerButton`, `InterruptsOwnAttack`, `BlockedStates`, `ReactionOfEnemy`, `StalePressExpires`, `HitsBystander` |
| 5 | 217 | Geen nieuwe tests. De testscène van de vijanden maakt nu ook de nederlaagmontages van de speler leeg: met de echte montages erop schoof een verslagen speler van de ring en vielen twee scenario's (`Enemy.WithoutTargetIdles` op beide personages) rood uit |
| 6 en 7 | 233 | Na de review bleef het aantal gelijk: het geval achter de rug zit in `RealCounterConnects`, en `RealEarlyTurnOnTargetSwitch` eist nu minstens één rechte slag per vervolgstap. Op beide personages: `Enemy.RealEnemyBlueprintIsComplete`, `Enemy.RealEnemyAttackHitsPlayer`, `Enemy.RealPlayerHitsCirclingEnemy`, `Counter.RealPlayerCounterSetupIsComplete`, `Counter.RealCounterConnects`, `Hit.RealDefeatMovesAndRecovers`, `Attack.RealEarlyTurnOnTargetSwitch`. Eén keer: `Game.RealGameModeIsOurs`, `Game.RealLevelHasEnemies` |
| Countervenster tot de treffer | 237 | Op beide personages: `Enemy.MissEndsWarning`, `Counter.RealCounterDuringLunge`. Aangepast omdat ze de oude regel vastlegden: `Enemy.WarningFollowsCounterWindow`, `Enemy.RealEnemyAttackHitsPlayer`, `Hit.CounterWindow` (missen, raken, en twee botten waarvan het ene eerder sluit) en `Counter.NothingToCounter` ("te laat" is nu na de treffer) |

De namen beginnen met `RobotRoguelite.`. De builder keek elke nieuwe test na met een tijdelijke mutatie: zonder de regel die ze bewaakt, faalt ze.

Niet vastgepind na taak 6 en 7: waar de drie vijanden in het level staan en of ze op de vloer staan (`RealLevelHasEnemies` telt ze alleen, zonder het level te laden; het script controleert de plek bij het plaatsen), de rode tint, en het vroeg draaien van `AM_Attack_01` als eerste slag van de speler (de statische regel in `RealMovesetIsComplete` dekt haar, de meting in `RealEarlyTurnOnTargetSwitch` speelt alleen de vervolgstappen). Het vroeg draaien is gemeten bij 60 beelden per seconde.

Niet vastgepind na taak 4: het wissen van de countertimer in `EndPlay`, een countermontage met afspeelsnelheid nul, een aanvaller die midden in de counter vernietigd wordt, en het verversen van de botten tijdens een counter (dezelfde code als bij de aanval).

Niet vastgepind na taak 3: dat het brein voor de beweging tikt (het scheelt hoogstens één frame), dat `RandomSeed` 0 elke vijand een eigen zaadje geeft, `SetTickMode(Enabled)` op de waarschuwing, en hoe de widget er op het scherm uitziet (de tests kijken naar de zichtbaarheid van het component; `fase4_kijken.py` heeft het daarna in beeld gebracht, zie [Bekeken in Play in Editor](#bekeken-in-play-in-editor)). Een vijand tussen twee buren keert niet om en kan even stilvallen; dat geval heeft een rekentest, geen scenario met drie vijanden.

Niet vastgepind na taak 2: dat de instellingen van de GameMode aankomen voor `BeginPlay` van de actors (de testwereld speelt dan al; in de engine-bron nagekeken: `StartPlay` loopt voor de actors beginnen), en dat de echte `BP_ThirdPersonGameMode` bij `ARRGameMode` uitkomt (taak 6 pint dat vast).

Niet vastgepind na taak 1: het wissen van de `StaggerTimer` (door de controle in `FinishStagger` is het verschil van buiten niet te zien), het opruimen in `EndPlay`, en een reactiemontage met afspeelsnelheid nul.

In de editor, door Jonas: naar de drie vijanden lopen, zien dat er telkens één aankondigt, counteren op de waarschuwing, laat counteren (als de vijand al naar je uitvalt), een aanval laten landen, en midden in een eigen combo counteren.

## Samenloop met andere branches

`claude/lv01-tripo-speler` (de speler op het Tripo-model met Manny, GASP-locomotion met Motion Matching) is nog niet gemerged en raakt deels dezelfde bestanden.

| Bestand | Wat er gebeurt bij de merge |
|---|---|
| `RobotRoguelite.Build.cs`, `RobotRogueliteTests.Build.cs` | Beide voegen modules toe op naburige regels. Met de hand samenvoegen |
| `RRPlayerCharacter.cpp` | Die branch wijzigt de bewegingsinstellingen in de constructor, deze fase voegt het levenscomponent en de counter toe. Samen te voegen |
| `BP_ThirdPersonCharacter.uasset` | Binair, aan beide kanten gewijzigd. De versie van die branch nemen en `fase4_assets.py` opnieuw draaien: het script zet `CounterAction` en de montages terug |
| `Lvl_ThirdPerson` | Het level bewaart elke actor in een eigen bestand. De vijanden zijn nieuwe bestanden en botsen niet |

## Ontwerpkeuzes en bekende grenzen

- **Het brein is C++, geen StateTree.** De documenten gaven StateTree de voorkeur en lieten de keuze aan deze fase. Voor één vijandtype met acht toestanden wegen de nadelen zwaarder: een StateTree is een binair asset dat in de open editor gemaakt moet worden (het zwakke punt van elke ronde tot nu toe), het is niet te reviewen in een diff, en elke test zou het asset nodig hebben. Het brein staat nu als rekenwerk zonder wereld plus een kleine toestandsmachine in een component, allebei onder test. Komen er in fase 8 vijandtypes met een eigen opbouw, dan kunnen StateTree-taken hetzelfde rekenwerk aanroepen. Jonas heeft de keuze bevestigd (23 dec 2026): het brein blijft C++ tot fase 8, en dan bekijken we StateTree opnieuw.
- **De vijand loopt in rechte lijn.** Een navmesh komt met de eerste arena met obstakels. De eerste versie van deze spec noemde `Lvl_ThirdPerson` open en vlak; dat klopt niet. De startplek van de speler ligt op een verhoog van 2 m in het midden, met een helling aan elke kant. De drie vijanden staan daarom beneden, achter de startplek, en het gevecht hoort op de begane grond. Wie op het verhoog blijft staan, ziet de vijanden tegen de wand lopen; ze kondigen dan niet aan, omdat het hoogteverschil te groot is.
- **De vijand kijkt waar hij loopt.** De Animation Blueprint van de template heeft alleen lopen vooruit. Zijwaarts stappen met het gezicht naar de speler komt met de animaties van de Motion Matching-branch.
- **Geen eigen aanloopanimatie.** Tijdens de aankondiging staat de vijand stil en draait hij; de waarschuwing is het signaal. Een zichtbare aanloop is de eerste verbetering voor de leesbaarheid.
- **De counter is niet gepaard.** De speler speelt een slag en de vijand een reactie, elk los. Ze sluiten dus niet op elkaar aan zoals een gepaarde animatie. Jonas' keuze (Motion Matched Interactions) vervangt beide montages zonder dat de regels veranderen.
- **Meer aanvallers tegelijk counteren heeft geen eigen animatie.** De regels kloppen (iedereen wordt afgebroken en krijgt schade), het beeld toont alleen de counter op de dichtste.
- **Een counter kijkt alleen naar de afstand.** Geen zichtlijn en geen hoogteverschil: een vijand met een open countervenster achter een muur of op een andere hoogte is te counteren, en de speler warpt er dan naartoe. In de open arena speelt de muur niet; het hoogteverschil kan niet voorkomen zolang een vijand alleen aankondigt op de hoogte van de speler.
- **Een counter zonder aanvaller doet niets en kost niets.** Zonder combo-teller is er nog geen straf voor blind drukken. Die komt in fase 5, en Jonas is daarmee akkoord (23 dec 2026). Een van de straffen wordt dat de speler dan gegarandeerd geraakt wordt.
- **Onkwetsbaar tijdens de counter.** Eenvoudig en voorspelbaar; met één token is er toch maar één aanvaller. Het blijft bij één token tot de multi-counter er is (Jonas, 23 dec 2026). Of de speler onkwetsbaar blijft bij twee of drie tokens, is een vraag voor het afstellen.
- **De speler sterft nog niet.** Hij staat na 3 s weer recht, zoals de pop. Fase 6 maakt er het einde van de run van.
- **Eén pot tokens per wereld.** Genoeg voor één speler. Vallen vijanden later ook klonen aan, dan krijgt elk doelwit zijn eigen pot.
- **De vangnetten voor `Staggered` en `Countering` lopen op wereldtijd.** Verdwijnt de reactie- of countermontage zonder melding, dan maakt een timer het personage vrij na de duur van de montage plus 0,1 s. Vertraagt een hitstop in fase 5 alleen het personage, dan kan die timer te vroeg komen; dan moet hij meeschalen.
- **Wie verslagen wordt, schuift.** De nederlaagmontages hebben root motion: een speler of vijand die valt, verplaatst zich 126 tot 218 cm, en de speler staat daar na `RecoverDelay` weer recht. Dat is de val uit de animatie, geen fout; de pop schuift niet, want zij is geen `ACharacter`. De testscènes maken de montages van de speler leeg, zodat een scenario niet van die verplaatsing afhangt.
- **Op UAF opent een venster niet opnieuw als dezelfde montage meteen herstart.** Gevonden in taak 1 en gemeten: zie [`uaf-proef.md`](uaf-proef.md#wat-anders-is-dan-met-de-animation-blueprint). De combat draait op de Animation Blueprint, dus het raakt de game nu niet. De basisvijand heeft een moveset met één montage en is het eerste geval om na te kijken bij de overstap.
- **Namen in testbestanden krijgen een voorvoegsel per bestand.** Unreal Build Tool voegt de bestanden van een module samen (een unity-build) zodra ze er 32 telt, de gegenereerde `.gen.cpp` meegerekend; bestanden die nog niet gecommit zijn, vallen er tot na de commit buiten. De gamemodule haalt die drempel sinds taak 3 (35), de testmodule nog niet (27). In een unity-build botsen gelijke namen uit anonieme namespaces, in een build die niets met die wijziging te maken heeft.
- **Het brein tikt.** Bewegingsinvoer moet elke frame komen. Per vijand per frame kost dat één overlap van 150 cm (de buren) en, zolang het zicht geblokkeerd is, één zichtlijn. Bij drie vijanden is dat niets; bij de golven van fase 6 opnieuw te bekijken.
- **Een doelwit dat wisselt tijdens een aanval.** Gaat het brein tijdens `Attack` naar `Idle` terwijl de speler nog aanvalbaar is (alleen via `SetTarget(nullptr)` of een wissel van pawn), dan loopt de slag door zonder token en zonder waarschuwing.
- **Een aanval met twee raakvensters na elkaar verliest haar waarschuwing te vroeg.** Het countervenster sluit bij de eerste treffer, of als een raakvenster sluit en er geen ander meer open is. Mist de eerste slag van zo'n aanval, dan is de tweede niet meer te counteren. De basisvijand heeft één raakvenster; het telt pas bij een vijand met een dubbele slag.
- **Een gecounterde vijand stopt ter plaatse.** `HandleCountered` zet zijn snelheid op nul. Zonder die regel schoof een vijand die midden in zijn uitval gecounterd werd nog 6 tot 16 cm door (hij gaat dan 597 cm/s), en liep de speler tegen zijn capsule aan. Een gewone treffer doet dat niet: wie geraakt wordt terwijl hij loopt, remt gewoon af.
- **Een rechte slag draait sneller dan de grens van fase 3.** Fase 3 hield 720 graden per seconde aan als bovengrens voor de capsule, en de draai-aanvallen blijven daaronder (hoogstens 497). Met vroeg draaien haalt een rechte slag op een doelwit achter de rug 800 (`AM_Attack_01`, `AM_Attack_02`, de counter) tot 960 graden per seconde (`AM_Attack_03`, 180 graden in 0,19 s). Dat gebeurt alleen als de speler een rechte slag kiest voor een doelwit ver naast of achter hem; de draai-aanvallen bestaan om dat geval op te vangen. Of het klappen stoort, moet Jonas zien. Trager draaien kan met `EARLY_TURN_RATE_FRACTION`, maar dan staat de capsule nog scheef als de slag vertrekt.
- **De speler is smaller dan de vijand.** `BP_ThirdPersonCharacter` zet de capsule van de speler op een straal van 35 cm (halve hoogte 90); de constructor in C++ en de vijand hebben 42 (halve hoogte 96). Speler en vijand raken elkaar dus op 77 cm, niet op 84. De eindafstanden (90 en 110 cm) liggen daarboven. `fase2_assets.py` meet het bereik van `AM_Attack_01` tegen de pop van 42 cm, terwijl de vijand er de speler van 35 cm mee raakt: de marge is dan ruim 7 cm in plaats van de 8 die het script eist, en `RealEnemyAttackHitsPlayer` bewaakt het van op de ring. Of 35 cm bedoeld is of uit de template komt, is niet uitgezocht.
- **Een counter breekt ook een pad af.** `StopMovementImmediately` wist naast de snelheid een lopende path-following. Het brein stuurt nu met `AddMovementInput`, dus het doet niets; loopt een vijand later met `MoveTo` over een navmesh, dan moet hij na een counter zijn pad opnieuw vragen.
- **De vijand deelt `AM_Attack_01` met de speler.** Elke bijstelling van de eerste slag van de speler verandert de vijand mee, ook hoe lang zijn waarschuwing staat. Taak 7 deed dat al één keer (de draaigrens ging van 706 naar 800). Een eigen montage ontkoppelt dat; uiterlijk bij de vijandtypes van fase 8.
- **Geen levensbalk.** De enige widget is de waarschuwing. De speler ziet zijn levenspunten niet en valt na tien treffers (10 schade op 100 levenspunten) zonder aankondiging om. Een vaste levensbalk komt er waarschijnlijk ook niet (Jonas, 23 dec 2026): de HUD blijft minimaal en dynamisch, en de speler kiest in de instellingen wat hij ziet. Hoe hij dan afleest hoe hij ervoor staat, is een open vraag. Zie [HUD](../projectomschrijving.md#hud-ontwerpkeuze-23-dec-2026).
- **De aanval van de vijand mikt op waar de speler stond.** Wie wegloopt, wordt niet geraakt. Dat is bedoeld zolang er geen ontwijkknop is.

## Open vragen

- [x] Blijft het brein in C++, of wil Jonas toch StateTree voor de vijanden? C++ tot fase 8; dan bekijken we StateTree opnieuw (Jonas, 23 dec 2026).
- [x] Hoeveel tokens op de standaardmoeilijkheid: 1, of 2 zoals de projectomschrijving als bovengrens noemt? Eén, tot de multi-counter er is; daarna meer (Jonas, 23 dec 2026).
- [x] Mag blind op counter drukken straffeloos blijven tot fase 5? Ja. Een van de straffen wordt dan dat de speler gegarandeerd geraakt wordt (Jonas, 23 dec 2026).
- [x] Krijgt de basisvijand een eigen uiterlijk uit een pack (Military Mercenary Bandit), of blijft hij de mannequin tot de stijl van de game vastligt? Voorlopig blijft hij de rode mannequin (Jonas, 23 dec 2026).
- [x] In welke fase komt de levensbalk van de speler? Waarschijnlijk komt er geen: de HUD blijft minimaal en dynamisch, en de speler kiest in de instellingen welke informatie hij ziet (Jonas, 23 dec 2026).
- [ ] Hoe leest de speler zonder levensbalk af hoe hij ervoor staat, en in welke fase komen de HUD en zijn instellingen? Nog te kiezen; de mogelijkheden staan bij de [open vragen](../projectomschrijving.md#open-vragen) van de projectomschrijving.
