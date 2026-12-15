# Spec fase 1: Basis

Roadmapfase 1 uit [`projectomschrijving.md`](../projectomschrijving.md): een project op basis van de Third Person-template, met de Motion Warping-plugin aan en één aanval die naar een trainingspop warpt.

## Doel

De speler drukt op de aanvalsknop en het personage overbrugt met de aanvalsanimatie zelf de afstand naar de trainingspop. Staat er geen pop binnen bereik, dan speelt de aanval zonder warp.

## Wat erin zit

- UE 5.9-project `RobotRoguelite` in de root van de repo, gemaakt van de Third Person-template (C++), zonder de drie spelvarianten van de template.
- Plugins: Motion Warping aan. De Unreal MCP-server en de toolsets staan aan voor de editor.
- `URRCombatComponent`: de combatlogica, los van input. `TryAttack()` zoekt het dichtste doelwit binnen bereik, zet het warp target en speelt de aanvalsmontage.
- `RRCombatTargeting`: rekenfuncties voor doelkeuze en warp-punt, zonder wereld of actors.
- `IRRCombatTarget`: interface voor alles wat een doelwit kan zijn. `ARRTrainingDummy` is de eerste.
- `ARRPlayerCharacter`: het personage van de template, met een Motion Warping-component, het combat-component en een aanvalsknop.
- Assets: aanvalsmontage `AM_Attack_01` met een Motion Warping-venster (`AttackTarget`), input action `IA_Attack` (X op de controller, linkermuisknop), `BP_TrainingDummy` en een pop in het level.

## Wat er niet in zit

Combo's, input buffer en hitdetectie (fase 2), doelkeuze met de stick (fase 3), vijanden en counters (fase 4). De pop reageert dus nog niet op een slag.

## Gedrag

| Situatie | Resultaat |
|---|---|
| Pop binnen `MaxWarpDistance` (600 cm) | Het personage draait naar de pop en eindigt op `AttackStandOffDistance` (90 cm) ervan, aan het einde van het warp-venster |
| Meerdere doelwitten binnen bereik | Het dichtste wordt gekozen, horizontaal gemeten |
| Doelwit meer dan `MaxTargetHeightDifference` (150 cm) hoger of lager | Telt niet als doelwit |
| Geen doelwit binnen bereik | De aanval speelt zonder warp: het personage zet de uitval van de animatie zelf in (150 cm vooruit) en draait niet |
| Al dichter dan de aanvalsafstand | Het personage stapt niet achteruit, het draait alleen |
| Aanvalsknop tijdens een aanval | Genegeerd (de input buffer komt in fase 2) |
| Aanvalsknop in de lucht | Genegeerd: de aanval is een grondaanval |
| Springen tijdens een aanval | Kan niet |
| De montage wordt onderbroken of de animatie start opnieuw | Het personage is meteen weer vrij |

Een aanval is voorbij zodra de montage begint uit te faden. Vanaf dan kan de volgende aanval starten.

## Ontwerpkeuzes

- **C++ voor logica, assets voor data.** De projectomschrijving zei "eerst Blueprints, later C++". De logica staat nu van bij het begin in C++, omdat ze zo te testen en te reviewen is. Blueprints blijven voor wat data is: mesh, animaties, input en waarden om aan te draaien.
- **Combat in een component.** Speler, vijanden en klonen gebruiken later hetzelfde component. Het personage vertaalt alleen input naar `TryAttack()`.
- **Warp-venster in de montage.** De Motion Warping-notify in de montage bepaalt wanneer en hoe er gewarpt wordt. De code zet alleen het doel. Zo is de timing per animatie in de editor aan te passen. De montage mag pas uitfaden na het venster, anders komt de warp niet aan.
- **Doelwitten via een interface.** Het combat-component kent de klasse van zijn doelwit niet. Het doelwit beslist zelf wie het mag aanvallen (`CanBeTargetedBy`), zodat vijanden en klonen later niet hun eigen kant kiezen.
- **Zonder doelwit geen stilstand.** Een misser zet de uitval van de animatie gewoon in. Dat past bij freeflow: wie in het niets slaat, beweegt toch.
- **Alleen de basis van de template.** De template brengt ook een Combat-, Platforming- en SideScrolling-variant mee. Die zitten niet in de repo: de roadmap bouwt de combat zelf op.

## Bekende grenzen

- Het warp-punt wordt bij de start van de aanval berekend. Voor de stilstaande pop klopt dat; voor bewegende vijanden moet het doel gevolgd worden (fase 4).
- De doelkeuze kijkt niet of er een muur tussen aanvaller en doelwit staat (fase 3).
- De aanvalsafstand is van midden tot midden gemeten en houdt geen rekening met grotere vijanden.

## Tests

Automation Tests in de module `RobotRogueliteTests`, te draaien met `Tools/build-and-test.ps1` of `/ue-build-test`:

- `RobotRoguelite.Combat.Targeting.*`: doelkeuze en warp-punt als pure functies.
- `RobotRoguelite.Combat.Attack.*`: het echte spelerspersonage in een lege testwereld.
  - `WarpsToDummy`: de aanval draait naar de pop en eindigt op de aanvalsafstand.
  - `WithoutTargetPlaysUnwarped`: zonder doelwit volgt het personage alleen de animatie.
  - `PicksNearestTarget`: het dichtste doelwit wint; wie de interface niet heeft of net buiten bereik staat, telt niet.
  - `InterruptionFreesCharacter`: een onderbroken montage of een herstart van de animatie laat het personage niet hangen.
  - `GroundOnly`: niet aanvallen in de lucht, niet springen tijdens een aanval.

## Klaar wanneer

- De build slaagt en alle tests zijn groen.
- In de editor (Play in Editor) warpt de aanval zichtbaar naar de pop.
