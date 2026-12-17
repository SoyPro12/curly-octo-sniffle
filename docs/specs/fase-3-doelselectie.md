# Spec fase 3: Doelselectie

Roadmapfase 3 uit [`projectomschrijving.md`](../projectomschrijving.md): met de stickrichting kiezen tussen 3 à 4 trainingspoppen. De werkwijze staat in [`../werkwijze-agents.md`](../werkwijze-agents.md). Deze spec bouwt verder op [`fase-2-combo.md`](fase-2-combo.md).

## Doel

De speler kiest met de stick welke pop hij aanvalt: de aanval gaat naar de pop in de richting van de stick, ook midden in een combo. Staat die pop ver weg, dan opent het personage met een sprong die landt in een rechtse hoek, zodat je de vuist ziet raken op het moment dat hij aankomt. Dat lost Jonas' bevinding van 16 dec 2026 op: de eerste slag van ver raakte zonder dat de hand de pop zichtbaar raakte.

## Wat erin zit en wat niet

- Erin:
  - Doelselectie op stickrichting, met een score op hoek en afstand.
  - Zichtlijn: een pop achter een muur is geen doelwit.
  - De hoek naar het doelwit in de context en de voorwaarden van een aanval (naast de afstand van fase 2).
  - Een eigen eindafstand per aanval.
  - De openingsaanval `AM_Attack_Opener_01` voor doelwitten vanaf 300 cm, in stap 0 en stap 1 van de combo.
  - Vier poppen in `Lvl_ThirdPerson` om tussen te kiezen.
- Niet erin:
  - Een markering op het gekozen doelwit (omlijning, pijl). Kan met Hyper Outliner uit de Fab-catalogus; dat is een pack toevoegen en dus Jonas' keuze. Fase 4.
  - Counteren, vijanden die bewegen of terugslaan: fase 4.
  - Lock-on met de camera: geen onderdeel van freeflow combat.
  - Een tweede openingsaanval (springende trap) en aanvallen die van de hoek afhangen (slag naar achteren). De code kan het; de animaties komen later.
  - Het hoofd dat al naar de volgende tegenstander draait voor de slag start (Jonas' combat-principes, 17 dec 2026). Dat vraagt een look-at in de Animation Blueprint en een doelwit dat elke frame bekend is, niet alleen bij de start van een slag. `FindAttackTarget` met de stickrichting is daarvoor de bouwsteen; het komt in fase 4, als de vijanden bewegen.

## Begrippen

| Begrip | Betekenis |
|---|---|
| Stickrichting | De richting waarin de speler beweegt, in de wereld, al omgerekend ten opzichte van de camera. Het component leest ze van de pawn: de bewegingsinvoer van deze frame (`GetPendingMovementInputVector`), en is die nul, die van de vorige frame (`GetLastMovementInputVector`). |
| Neutraal | De stickrichting is (bijna) nul: de speler stuurt niet. |
| Kegel | Het gebied rond de stickrichting waarin een doelwit kan liggen: `TargetConeHalfAngle` graden naar elke kant. |
| Eindafstand | Afstand tussen aanvaller en doelwit aan het einde van de warp. Tot nu één waarde voor alles (`AttackStandOffDistance`, 90 cm). |

## Gedrag

### Doelselectie

De stickrichting wordt gelezen op het moment dat de aanval start, niet op het moment van de druk. Een druk uit de buffer gebruikt dus de richting van het moment waarop de slag begint.

| Situatie | Resultaat |
|---|---|
| Stick neutraal | Het dichtste doelwit binnen `MaxWarpDistance`, zoals in fase 1 en 2 |
| Stick in een richting, één of meer doelwitten in de kegel | Het doelwit met de hoogste score. Score = `TargetAngleWeight` × (1 − hoek / `TargetConeHalfAngle`) + `TargetDistanceWeight` × (1 − afstand / `MaxWarpDistance`). Hoek en afstand horizontaal gemeten |
| Twee doelwitten met dezelfde score | Het dichtste; is ook dat gelijk, het eerste in de lijst |
| Stick in een richting, geen doelwit in de kegel | Geen doelwit. Het personage draait naar de stickrichting en slaat in de lucht, zonder warp. De algemeenste aanval van de stap speelt |
| Een doelwit recht in de stickrichting maar ver, een ander dichtbij maar schuin | De score beslist. Met de standaardgewichten (hoek 1, afstand 0,5) wint het verre doelwit recht vooruit van een dichte op meer dan ongeveer 30 graden |
| Een doelwit buiten `MaxWarpDistance` of met meer hoogteverschil dan `MaxTargetHeightDifference` | Geen kandidaat, zoals nu |
| Een doelwit op de plek van de aanvaller (afstand bijna 0) | Hoek 0: het ligt in elke kegel |
| Tussen aanvaller en doelwit staat iets dat het zicht blokkeert (`ECC_Visibility`, pawns tellen niet mee) | Geen kandidaat. De lijn loopt van het midden van de aanvaller naar `GetCombatTargetLocation()` |
| Een doelwit dat `CanBeTargetedBy` afkeurt (verslagen pop) | Geen kandidaat, zoals nu |
| Midden in een combo de stick naar een andere pop | De volgende slag gaat naar die pop: elke slag kiest opnieuw |

### Aanvalskeuze met hoek en eindafstand

| Situatie | Resultaat |
|---|---|
| Voorwaarden zonder hoekgrens (`MinTargetAngle` en `MaxTargetAngle` 0) | De hoek telt niet mee |
| Voorwaarden met een hoekgrens | Passen alleen met een doelwit waarvan de hoek tussen `MinTargetAngle` en `MaxTargetAngle` ligt. `MaxTargetAngle` 0 betekent geen bovengrens. De hoek is die tussen de kijkrichting van de aanvaller en de richting naar het doelwit, horizontaal, 0 tot 180 graden |
| Afstandsgrens en hoekgrens samen | Allebei moeten kloppen |
| Een aanval met `StandOffDistance` groter dan 0 | De warp eindigt op die afstand van het doelwit |
| Een aanval met `StandOffDistance` 0 | De warp eindigt op `AttackStandOffDistance` van het component, zoals nu |

### De openingsaanval

| Situatie | Resultaat |
|---|---|
| Stap 0 of stap 1, doelwit op 300 cm of verder | `AM_Attack_Opener_01` speelt: een sprong naar het doelwit die landt in een rechtse hoek. Eindafstand 110 cm |
| Stap 0 of stap 1, doelwit dichter dan 300 cm, of geen doelwit | De gewone slag van die stap, zoals in fase 2 |
| Stap 2 | Altijd `AM_Attack_03`: die heeft zelf een uitval van 216 cm |
| De openingsaanval raakt | Op het moment dat het personage aankomt: de eerste treffer valt tussen 0,60 en 0,85 s, en de aanvaller staat dan hoogstens 15 cm van zijn eindplek. De combo gaat daarna gewoon verder met de volgende stap |

![De openingsaanval van 450 cm, als stokfiguur van opzij](fase-3-openingsaanval.png)

De gebakken animatie van opzij, met de pop op 450 cm: aanloop, sprong, landing rond 0,67 s en de hoek op 0,73 s. Getekend uit de botposities van `AS_Attack_Opener_01` met de warp van 450 cm erop; het is geen schermopname uit het spel.

## Grens C++ en Blueprint

Elke builder werkt alleen aan zijn eigen kolom. Wat hier niet staat, wordt niet gebouwd. De asset-kolom bouwt de hoofdsessie zelf met de scripts in `Tools/EditorScripts/`, zonder editorvenster.

| Onderdeel | C++ (`ue-cpp-builder`) | Blueprint en assets (scripts) |
|---|---|---|
| Logica en regels | `RRCombatTargeting::SelectTargetInDirection` en `FRRAttackConditions::Matches` als rekenwerk zonder wereld. Stickrichting lezen, zichtlijn, draaien zonder doelwit en eindafstand per aanval in `URRCombatComponent` | Geen. Geen graph met logica |
| Haken | Zie de lijst hieronder | `StandOffDistance` en `Conditions` per aanval in `DA_Moveset_Unarmed` |
| Data en afstelling | De nieuwe velden met hun standaardwaarden | `AS_Attack_Opener_01` (gebakken door `opener_aanval.py`), `AM_Attack_Opener_01` met warp-, raak- en combovenster, de moveset, vier poppen in `Lvl_ThirdPerson` |
| Input en UI | Niets nieuws: `ARRPlayerCharacter::DoMove` geeft de stick al door als bewegingsinvoer, `DoAttack` roept `RequestAttack()` aan | Niets nieuws |

Haken:

- `RRCombatTargeting::FTargetSelectionSettings` (gewone struct, geen `USTRUCT`): `MaxDistance`, `MaxHeightDifference`, `ConeHalfAngle` (graden), `AngleWeight`, `DistanceWeight`.
- `RRCombatTargeting::SelectTargetInDirection(AttackerLocation, Direction, CandidateLocations, Settings)`: index van het gekozen doelwit of `INDEX_NONE`. `Direction` hoeft niet genormaliseerd te zijn; (bijna) nul geeft het resultaat van `SelectNearestTarget`.
- Op `URRCombatComponent`, `EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Targeting"`: `TargetConeHalfAngle` (float, graden, standaard 60, `ClampMin` 1, `ClampMax` 180), `TargetAngleWeight` (float, standaard 1, `ClampMin` 0), `TargetDistanceWeight` (float, standaard 0,5, `ClampMin` 0).
- `FRRAttackContext`: `TargetAngle` (float, graden) erbij.
- `FRRAttackConditions`: `MinTargetAngle` en `MaxTargetAngle` (float, graden, standaard 0, `ClampMin` 0, `ClampMax` 180), `EditAnywhere, BlueprintReadOnly, Category = "Combat"`.
- `FRRAttackDefinition`: `StandOffDistance` (float, cm, standaard 0, `ClampMin` 0), `EditAnywhere, BlueprintReadOnly, Category = "Combat"`.

Alleen C++: `URRCombatComponent::GetAttackDirection()` (de stickrichting zoals het component ze leest), public zodat een test ze kan nakijken.

Bestaande namen die hernoemd of verwijderd worden: geen. `SelectNearestTarget` blijft bestaan en blijft getest; `FindAttackTarget` gebruikt voortaan `SelectTargetInDirection`.

## Bronnen

- Fab-catalogus ([`../fab-catalogus.md`](../fab-catalogus.md)):
  - Geen pack in Jonas' bibliotheek heeft een superman punch of een springende trap die past op de mannequin. Flexible Combat System - Basic (50 combat-animaties) is voor 4.27 tot 5.6 en zou een pack toevoegen zijn. Daarom is de openingsaanval samengesteld uit twee animaties die al in het project staan: `MM_Dash` (de sprong) en `MM_Attack_01` (de hoek).
  - Hyper Outliner and Symbol System V5 kan het gekozen doelwit omlijnen. Niet in deze fase; zie "Niet erin".
  - Blink and Dash VFX kan later een spoor achter de sprong leggen.
- UE 5.9 ([`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md)):
  - Motion Warping, socket als warp-punt en `VectorFromTargetToOwner2D` als offsetrichting: bekeken. Onze geteste `ComputeWarpPoint` doet hetzelfde voor een doelwit dat stilstaat en blijft de basis; de eindafstand per aanval is daar één getal bij. Het warp-doel vastleggen bij het begin van het venster blijft voor fase 4 (bewegende vijanden).
  - Visual Logger: de gekozen richting, de kandidaten en hun score komen in de Visual Logger, zoals de sweeps van fase 2.
  - Kimodo (generatieve animatie, proef in [`kimodo-proef.md`](kimodo-proef.md)) kan later een openingsaanval uit één stuk genereren. Nu niet: de token is van Jonas en de samengestelde animatie is herhaalbaar zonder.

## Taken

Eén taak is één beurt van één builder. Na elke taak volgt een review; pas daarna begint de volgende.

| Nr | Builder | Taak | Klaar als |
|---|---|---|---|
| 1 | `ue-cpp-builder` | Doelselectie, hoek en eindafstand. Zie [Taak 1](#taak-1-doelselectie-hoek-en-eindafstand) | Volledige build geslaagd, alle tests groen: de 78 bestaande en de nieuwe van taak 1 |
| 2 | Hoofdsessie, scripts | De assets. Zie [Taak 2](#taak-2-assets) | Assets bestaan en zijn teruggelezen door de scripts; een tweede run van elk script wijzigt niets |
| 3 | `ue-cpp-builder` | Tests op de echte assets. Zie [Taak 3](#taak-3-tests-op-de-echte-assets) | Volledige build geslaagd, alle tests groen, de nieuwe van taak 3 erbij |

### Taak 1: doelselectie, hoek en eindafstand

1. `RRCombatTargeting`: `FTargetSelectionSettings` en `SelectTargetInDirection`, puur rekenwerk. Tests zonder wereld in de testmodule (naast de bestaande tests van `SelectNearestTarget`), elk gedrag uit de tabel "Doelselectie" dat geen wereld vraagt: neutraal, kegel, score, gelijke score, niets in de kegel, afstand nul, hoogteverschil, buiten bereik.
2. `FRRAttackContext::TargetAngle`, `FRRAttackConditions::MinTargetAngle`/`MaxTargetAngle` en `Matches`. Tests zonder wereld naast de bestaande van `Matches`.
3. `FRRAttackDefinition::StandOffDistance`; `URRCombatComponent` geeft bij de warp de eindafstand van de gekozen aanval door, of `AttackStandOffDistance` als die 0 is.
4. `URRCombatComponent`: `GetAttackDirection()`, de drie instellingen, `FindAttackTarget` met stickrichting en zichtlijn, `TargetAngle` in de context, en draaien naar de stickrichting als er geen doelwit is en de stick niet neutraal staat (alleen de yaw, op het moment dat de aanval start). Visual Logger voor de keuze.
5. Scenario's in `RRCombatTestScene.cpp`, geregistreerd in `RRCombatComponentTests.cpp` en `RRUAFProefTests.cpp` (ze draaien op beide personages): stick kiest tussen twee poppen links en rechts; neutraal kiest de dichtste; stick naar niets draait het personage en slaat zonder doelwit; een muur ertussen (een blok dat `ECC_Visibility` blokkeert) sluit een pop uit; midden in de combo wisselen van pop; `StandOffDistance` van de aanval bepaalt waar de aanvaller eindigt; een aanval met hoekgrens wordt alleen gekozen binnen die hoek. In een test zet je de stick met `AddMovementInput` op het personage vlak voor `RequestAttack()`.

Bestaande tests blijven ongewijzigd groen: zonder stick is het gedrag dat van fase 2.

### Taak 2: assets

Alles via scripts in `Tools/EditorScripts/`, herhaalbaar, zonder editorvenster (`UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<pad>`).

1. `opener_aanval.py` bakt `AS_Attack_Opener_01` (30 fps, 40 frames, 1,333 s) uit `MM_Dash` en `MM_Attack_01`. Het recept staat bovenaan het script. Kern: de slag speelt 0,333 s later dan de sprong, zodat de vuist het verst reikt op 0,733 s; de root legt 500 cm af van 0 tot 0,733 s en staat daarna stil; het bovenlijf gaat al in de lucht naar de aanzet van de slag (0,33 tot 0,58 s), het onderlijf landt van 0,50 tot 0,70 s; na de hoek blijft het onderlijf in de uitvalshouding staan.
2. `fase2_assets.py` krijgt per aanval een eindafstand en een afstandsbereik, en per combostap een lijst aanvallen (van specifiek naar algemeen). De meting van de raakvensters gebruikt de eindafstand van de aanval en alleen startafstanden binnen haar bereik.

| Montage | Lengte | Uitfaden vanaf | Warp | Raakvenster | Combovenster | Eindafstand | Bereik |
|---|---|---|---|---|---|---|---|
| `AM_Attack_Opener_01` | 1,333 | 1,083 | 0 tot 0,733 | `hand_r`, 0,60 tot 0,85, straal 20 | 0,85 tot 1,083 | 110 | vanaf 300 cm |

| Stap | Aanvallen in `DA_Moveset_Unarmed` (van boven naar onder) |
|---|---|
| 0 | `AM_Attack_Opener_01` (schade 10, vanaf 300 cm, eindafstand 110); `AM_Attack_01` |
| 1 | `AM_Attack_Opener_01` (zelfde); `AM_Attack_Kimodo_01` |
| 2 | `AM_Attack_03` |

3. `fase3_assets.py` zet vier poppen (`BP_TrainingDummy`) in `Lvl_ThirdPerson` in een boog voor de startplek van de speler, op verschillende afstanden (dichtbij tot voorbij 300 cm), zodat zowel de gewone slag als de openingsaanval te proberen is. Bestaande poppen worden verplaatst, niet verdubbeld.

### Taak 3: tests op de echte assets

1. `RealMovesetIsComplete` en `RealEveryStrikeReachesFarTarget` kennen nu stappen met meer dan één aanval: elke aanval van elke stap wordt nagekeken, op afstanden binnen haar eigen bereik en met haar eigen eindafstand.
2. `RealOpenerConnects`: met de echte moveset, pop op 300, 450 en 600 cm. De openingsaanval wordt gekozen; de eerste treffer valt tussen 0,60 en 0,85 s na de start; de aanvaller staat op dat moment hoogstens 15 cm van zijn eindplek (eindafstand 110 cm); na de aanval staat hij op 110 cm (met de marge van de bestaande tests).
3. `RealOpenerNotFromClose`: pop op 150 cm: stap 0 speelt `AM_Attack_01`.
4. `RealStickPicksDummy`: vier echte poppen rond de speler; de stick naar elke pop om beurten, de slag raakt telkens die pop en geen andere.

## Tests

- Zonder wereld: `SelectTargetInDirection`, `Matches` met hoek.
- In een testwereld, op beide personages (Animation Blueprint en UAF-proef): de scenario's van taak 1 en taak 3.
- Stand op 17 dec 2026: 100 Automation Tests, alle groen (78 voor fase 3, 22 erbij). Per personage erbij: `StickPicksTarget`, `StickWithoutTargetTurns`, `LineOfSightExcludesTarget`, `StickSwitchesTargetMidCombo`, `StandOffPerAttack`, `AttackChoiceByTargetAngle`, `BufferedPressReadsStickAtStart`, `RealOpenerConnects`, `RealOpenerNotFromClose` en `RealStickPicksDummy`; zonder wereld `Targeting.SelectTargetInDirection` en `Moveset.ConditionsMatchAngle`.
- Gemeten op de echte assets: de openingsaanval raakt van 300, 450 en 600 cm op 0,717 s; de aanvaller staat dan 0,6 tot 1,5 cm van zijn eindplek en eindigt op 110,0 cm van de pop. Van 150 cm speelt `AM_Attack_01`. Met vier poppen raakt de slag telkens alleen de pop waar de stick naar wijst.
- In de editor (Jonas): in `Lvl_ThirdPerson` met de stick tussen de vier poppen wisselen, en van ver openen. Voelt de sprong goed, raakt de vuist zichtbaar?

## Ontwerpkeuzes en bekende grenzen

- **Neutraal kiest de dichtste.** Na een slag staat de speler vlak voor zijn doelwit; zonder sturen blijft hij dus op dezelfde pop slaan. Dat is wat Arkham doet en het houdt alle tests van fase 1 en 2 geldig.
- **Niets in de kegel is een misser.** Een kegel van 120 graden is ruim; daarbuiten kiezen zou de stick betekenisloos maken. De misser draait het personage in één keer naar de stickrichting. Dat is een harde draai; vloeiend draaien kan later met een warp op alleen de rotatie.
- **De richting op het moment van de start.** `Triggered` van de bewegingsinvoer vuurt niet als de stick neutraal staat, dus een richting die het personage zelf onthoudt, zou verouderen. De pawn houdt de invoer per frame bij en zet ze vanzelf op nul.
- **Gewichten als instelling.** Hoek 1 en afstand 0,5 zijn een beginpunt. Jonas stelt ze af op gevoel op `BP_ThirdPersonCharacter`.
- **De openingsaanval is samengesteld, niet gemaakt door een animator.** De sprong en de slag komen uit de template; de overgang is een crossfade. De slag van de template stapt na de hoek nog 118 cm door; hier blijft het onderlijf staan zodra de rechtervoet neerkomt, anders zou het personage ter plaatse stappen. Tussen 0,733 en 0,833 s glijdt de achterste voet daardoor ongeveer 27 cm. Een eigen animatie (Kimodo, een pack, of mocap) kan dit later vervangen zonder iets aan de code te veranderen: alleen het recept of de animatie in `fase2_assets.py`.
- **De sprong wordt korter op kortere afstand, niet lager.** Skew Warp schaalt alleen de verplaatsing. Op 300 cm is het een sprong van 190 cm met dezelfde hoogte. Daarom begint het bereik pas op 300 cm.
- **Tussen ongeveer 200 en 300 cm blijft de oude grens.** `AM_Attack_01` raakt daar nog laat (bekende grens uit fase 2). De drempel van de openingsaanval is één getal in `fase2_assets.py`.
- **Eindafstand 110 cm voor de openingsaanval.** De vuist reikt 92 cm voor de root; op 110 cm komt ze 23 cm van de as van de pop, ongeveer op de borst. Op 90 cm zou ze door de pop gaan.
- **Geen idle tussen aanvallen** (Jonas' combat-principes, 17 dec 2026). Het combovenster van de openingsaanval opent op 0,85 s, 0,12 s na de treffer en lang voor de montage uitfaadt (1,083 s): de volgende slag start vanuit de uitvalshouding, niet vanuit idle. Dat geldt al voor elke slag sinds fase 2; de openingsaanval volgt dezelfde regel.
- **Zichtlijn naar één punt.** Eén lijn naar het midden van het doelwit. Een pop die half achter een muur staat, kan dus net wel of net niet gekozen worden.

## Open punten uit de review van taak 3

De reviewer keurde taak 3 goed met opmerkingen: geen fout in de code, wel tests die strenger kunnen. Ze zijn nog niet verwerkt; dat vraagt een nieuwe build en testrun.

- `RealOpenerConnects` meet de 15 cm aan het einde van de frame waarin de treffer telde. De sweep zag de stand van een frame eerder, dus de echte afstand kan tot ongeveer 11 cm groter zijn dan de gemeten 0,6 tot 1,5 cm (een vermoeden van de reviewer, niet gemeten). Ook de stand van voor de tick toetsen.
- `CheckFarTargetProblemIsSeen` aanvaardt "raakt de pop niet" in één van de twee varianten. Beter: per variant vastleggen wat verwacht is (de ontregelde openingsaanval raakt, de ontregelde Kimodo-slag niet).
- De synthetische scenario's van fase 1 en 2 draaien nu op een kopie van de openingsaanval, omdat die de eerste aanval van stap 0 is. Beter de laatste aanval van stap 0 kopiëren (de gewone slag); een commentaar zegt nog "gemeten op AM_Attack_01".
- Geen test laat `Montage_Play` mislukken, dus "geen draai als er niets start" is niet vastgepind.
- `RealStickPicksDummy` heeft de opstelling van `fase3_assets.py` met de hand overgenomen en leest stap 0 van de moveset zonder te controleren dat ze bestaat.
- `FindFarDistanceFor` zoekt alleen recht vooruit; een aanval met een hoekgrens laat de test luid falen tot dat is uitgebreid.

## Open vragen

- [ ] Voelt de openingsaanval goed, of wil Jonas liever een springende trap of een animatie uit een pack? (Na het spelen.)
- [ ] Moet het gekozen doelwit een markering krijgen (Hyper Outliner), en al voor de aanval? Dat vraagt een pack toevoegen.
- [ ] Moet stap 2 van ver ook de openingsaanval krijgen, of houdt de derde slag altijd zijn eigen trap?
