# Tom Looman's Action Roguelike

Bron: [github.com/tomlooman/ActionRoguelike](https://github.com/tomlooman/ActionRoguelike), gelezen op 15 dec 2026 (commit `42a9f05`, branch `main`, UE 5.8). Het is een C++-roguelike die Looman als lesproject onderhoudt: een eigen action- en attribuutsysteem, melee- en projectiel-AI, pooling, een significance manager en een savesysteem.

## Licentie

De repo heeft geen licentiebestand. De README regelt het gebruik: de Paragon-assets vallen onder Epic's voorwaarden en mogen alleen in Unreal Engine gebruikt worden, maar de code en de overige content mag je gebruiken om je eigen Unreal-game te bouwen. We nemen ideeën en patronen over en schrijven ze opnieuw in onze eigen stijl, met tests en met een verwijzing naar Looman in het commentaar. Paragon-assets uit deze repo nemen we niet over; Paragon zelf staat apart in [`hulpmiddelen.md`](../hulpmiddelen.md) en wacht op Jonas' akkoord.

## Nu overgenomen

| Bij Looman | Bij ons | Verschil |
|---|---|---|
| `RogueAttributeSet` en `RogueActionComponent`: elke wijziging aan een attribuut loopt via één functie en wordt gemeld met de delta en de veroorzaker | `URRHealthComponent` in `Source/RobotRoguelite/Combat/` | Alleen levenspunten, met een maximum. Drie meldingen die ook Blueprint en UMG kunnen binden: levenspunten veranderd, maximum veranderd en verslagen. Looman bouwt een volledig attribuutsysteem; die rol neemt GAS bij ons later over (fase 7–8). |
| `FHitReactConfig::GetAnimFromAngle` in `RogueMonsterData`: de hit-reactie hangt af van de kant waar de slag binnenkomt | `RRHitReaction::ClassifyHitDirection` | Een pure functie zonder actors, zodat ze zonder level te testen is. De as waar de slag het meest langs gaat, wint; Looman werkt met een drempel van 0,5. |
| De trainingspop (`RogueTargetDummy`) heeft levenspunten | `ARRTrainingDummy` heeft een `URRHealthComponent` | Een uitgeschakelde pop is geen doelwit meer, zodat de volgende aanval naar een andere pop warpt. |

Zes nieuwe Automation Tests dekken dit: `Combat.Health.DamageAndHeal`, `Combat.Health.Defeat`, `Combat.Health.MaxHealth`, `Combat.Health.NestedChange`, `Combat.HitReaction.ClassifyHitDirection` en `Combat.Attack.SkipsDefeatedTarget`. `NestedChange` bewaakt wat er gebeurt als een luisteraar zelf de levenspunten aanpast, zoals een bloeding of een tweede leven later: de nederlaag komt dan precies één keer, of helemaal niet als het doelwit meteen terugkomt.

## Later, per fase

| Fase | Bij Looman | Wat we ervan nemen |
|---|---|---|
| 2 Combo | `RogueAnimNotifyState_Melee` | Een notify-state op de aanvalsmontage die elke tick een sphere overlap doet op een socket van de vuist of het wapen. Bij ons raakt elke actor maar één keer per slag. Looman's minion-aanval (`RogueAction_MinionMeleeAttack`) doet één schadebeurt per slag en heeft "één keer per actor" nog als todo. |
| 2 Combo | Debugtekening achter de console-variabele `game.drawdebugmelee` | Een eigen CVar om de raakbollen te tekenen tijdens het afstellen. |
| 2 Combo | `RogueTargetDummy`: hitflits via `SetCustomPrimitiveDataFloat` met het tijdstip van de slag | Een hitflits op de pop zonder dynamisch materiaal per hit. |
| 4 Vijanden | `RogueActionEffect_StunFromDamage` | Schade optellen binnen een tijdvenster en bij een drempel stunnen; slagen tijdens een stun tellen niet mee. Past bij de toestand "gestunned" uit de projectomschrijving. |
| 4 Vijanden | `RogueGameplayFunctionLibrary::ApplyDamage` | Een `CanApplyDamage`-controle tegen eigen vuur (klonen tegen de speler) en schade als factor van de aanvalskracht van de aanvaller. |
| 4–5 | `SharedGameplayTags` | Native gameplay tags in C++, zodat toestanden en schadetypes geen losse strings zijn. |
| 6 Roguelite-loop | `RogueActorPoolingSubsystem` en `RogueActorPoolingInterface` | Een WorldSubsystem met een pool per klasse en `PrimeActorPool` om vijanden en projectielen voor een golf klaar te zetten. |
| 6 Roguelite-loop | `RogueSignificanceManager` en `RogueSignificanceComponent` | Verre vijanden minder vaak laten updaten. Pas nodig als een golf groot wordt. |
| Altijd | `RogueCheatManager` | Een eigen CheatManager voor testcommando's (golf overslaan, onsterfelijk, upgrade geven). |

## Open voor de spec van fase 2

- Wat er met een verslagen pop gebeurt: na een paar seconden terug, collision uit of een toestand "neergeslagen". Nu blijft ze staan en botsen, en niets in de game doet al schade.
- Een dunne `UBlueprintFunctionLibrary` rond `ClassifyHitDirection`, zodat een AnimBlueprint de hitrichting kan opvragen.
- Zodra vijanden komen (fase 4): één hulpfunctie voor "heeft dit doelwit nog levenspunten", zodat niet elke klasse `CanBeTargetedBy` opnieuw schrijft.

## Niet voor ons

- Looman's eigen action-systeem (`RogueAction`, `RogueActionComponent`) vervangen we door GAS zodra upgrades en abilities komen.
- De savegame, de UI en de projectielen passen nog niet bij een fase op de roadmap.
