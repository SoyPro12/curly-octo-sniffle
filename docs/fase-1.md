# Fase 1: basis

Doel uit de roadmap: een project op basis van de Third Person-template, de Motion Warping-plugin aan, en één aanval die naar een trainingspop warpt.

## Wat in deze PR zit

| Onderdeel | Bestand | Wat het doet |
|---|---|---|
| Project | `RobotRoguelite.uproject` | UE 5.8, C++-module `RobotRoguelite`, plugins Enhanced Input en Motion Warping aan |
| Config | `Config/Default*.ini` | Enhanced Input als standaard, `RobotRogueliteGameMode` als standaard-GameMode, pad naar `BP_RobotCharacter` |
| Personage | `ARobotCharacter` | Camera en beweging zoals de Third Person-template, plus een `MotionWarpingComponent`, een `CombatComponent` en een aanvalsknop |
| Combat | `UCombatComponent` | Kiest een doelwit, zet het warp-doel `AttackTarget`, speelt de aanvalsmontage en deelt schade uit bij de treffer |
| Doelselectie | `FCombatTargeting` | Pure rekenfuncties: beste doelwit (afstand, en met stickrichting ook hoek) en het warp-punt voor het doelwit |
| Treffer | `UAnimNotify_AttackHit` | Notify in de montage die de schade toepast |
| Trainingspop | `ATrainingDummy` | Cilinder die geraakt kan worden en zijn treffers op het scherm toont |
| Doelwit-interface | `ICombatTargetInterface` | Alles wat aanvalbaar is (pop, later vijanden en klonen) |
| Tests | `Private/Tests/CombatTargetingTests.cpp` | 9 Automation Tests onder `RobotRoguelite.Combat` |

Bewust nog niet in fase 1: combo's, input buffer en echte hitdetectie met sphere traces (fase 2), en doelselectie tussen meerdere poppen (fase 3, maar de stickrichting wordt al doorgegeven en meegeteld).

## Hoe de aanval werkt

1. De speler drukt op aanvallen. `ARobotCharacter` geeft de laatste stickrichting (in wereldruimte, nul als de stick los is) aan `UCombatComponent::TryAttack`.
2. Het component zoekt in een bol van `Targeting.MaxDistance` (standaard 8 m) naar actors met `ICombatTargetInterface` en kiest er één met `FCombatTargeting::SelectBestTarget`. Zonder stickrichting wint de dichtstbijzijnde.
3. `FCombatTargeting::ComputeWarpTransform` berekent het punt `StopDistance` (90 cm) voor het doelwit, met het gezicht naar het doelwit. Dat wordt het warp-doel `AttackTarget` op de `MotionWarpingComponent`.
4. De montage speelt. De Motion Warping-notify state in de montage buigt de root motion zo dat het personage op dat punt uitkomt.
5. De `Attack Hit`-notify roept `ApplyAttackHit` aan: binnen `StopDistance + HitTolerance` krijgt het doelwit schade. De pop toont "treffer N" op het scherm.

## Wat Jonas lokaal in de editor doet

Dit kan niet vanuit een cloudsessie: assets (`.uasset`, `.umap`) maak je in de editor.

### 1. Project openen en bouwen

1. `git lfs install` (één keer per machine) en haal de branch binnen.
2. Rechtsklik op `RobotRoguelite.uproject` > *Generate Visual Studio project files*, of draai meteen `/ue-build-test`. Dat bouwt de editor-target en draait de 9 tests (filter `RobotRoguelite`).
3. Open het project. Vraagt de editor om modules te bouwen: ja.

### 2. Third Person-content toevoegen

Content Drawer > *Add* > *Add Feature or Content Pack* > *Blueprint* > **Third Person** > *Add to Project*. Dat brengt de mannequin (Manny/Quinn), de AnimBP, de input-assets (`IMC_Default`, `IA_Move`, `IA_Look`, `IA_Jump`) en de voorbeeldmap mee.

Plan B als dat pack ontbreekt: maak ergens anders een tijdelijk project met de Third Person-template en migreer de map `Characters` en de input-assets naar dit project (rechtsklik > *Asset Actions* > *Migrate*).

### 3. Aanvalsinput

1. Maak in `Content/RobotRoguelite/Input/` een Input Action `IA_Attack` (Value Type: Digital/bool).
2. Open `IMC_Default` en voeg `IA_Attack` toe met *Gamepad Face Button Left* (X op Xbox) en *Left Mouse Button*.

### 4. Aanvalsanimatie en montage

Motion Warping werkt alleen op root motion, dus de aanvalsanimatie moet beweging op de root bone hebben.

1. Zoek een stoot of slag met root motion voor de UE5-mannequin. Opties: een gratis melee-pack op Fab voor de UE5-mannequin, Epic's Game Animation Sample Project, of een Mixamo-animatie die je met de IK Retargeter naar Manny retarget (gebruik daar de root-motion-optie van de retargeter, anders heeft de animatie geen root motion).
2. Open de animatie en zet *Enable Root Motion* aan.
3. Rechtsklik > *Create* > *Create AnimMontage*, sla op als `Content/RobotRoguelite/Animations/AM_Attack_Punch`.
4. Voeg in de montage een notify state toe: *Add Notify State* > **Motion Warping**. Laat hem lopen van de start tot net voor de slag. Stel in: Root Motion Modifier = *Skew Warp*, Warp Target Name = `AttackTarget`, *Warp Rotation* aan.
5. Voeg op het frame van de treffer een notify toe: *Add Notify* > **Attack Hit**.
6. Controleer dat de AnimBP van de mannequin in de AnimGraph een *Slot 'DefaultSlot'*-node heeft voor de Output Pose. Ontbreekt hij, voeg hem toe; anders speelt de montage niet.

### 5. Blueprint van het personage

1. Content Drawer > rechtsklik > *Blueprint Class* > zoek **RobotCharacter** > naam `BP_RobotCharacter` in `Content/RobotRoguelite/Blueprints/`. Precies dat pad, want `Config/DefaultGame.ini` verwijst ernaar.
2. Mesh: Skeletal Mesh = `SKM_Manny` (of Quinn), Anim Class = de AnimBP uit het Third Person-pack.
3. Input: `DefaultMappingContext` = `IMC_Default`, `MoveAction`/`LookAction`/`JumpAction` = de IA's uit het pack, `AttackAction` = `IA_Attack`.
4. Combat-component: `AttackMontage` = `AM_Attack_Punch`. Zet `bDrawDebug` aan om het zoekbereik en het warp-punt te zien.

### 6. Trainingsmap

1. Maak `Content/RobotRoguelite/Maps/L_Training` (dupliceer de Third Person-map of start met *Basic*).
2. Sleep een paar **TrainingDummy**-actors in de map (Place Actors > zoek *TrainingDummy*), op 3 tot 6 m van de Player Start.
3. Project Settings > *Maps & Modes*: Editor Startup Map en Game Default Map = `L_Training`. Default GameMode staat al op `RobotRogueliteGameMode`.

### 7. Testen in de editor

Druk op Play en loop naar een pop toe tot binnen 8 m. Druk op X of klik links.

Fase 1 is af als:

- [ ] het project bouwt en de 9 tests groen zijn (`/ue-build-test`);
- [ ] het personage zich verplaatst en draait in de aanval naar de pop, ook als die een paar meter verder staat;
- [ ] het personage voor de pop stopt, niet erin of erdoor;
- [ ] "treffer N" op het scherm verschijnt bij elke slag;
- [ ] zonder pop in de buurt speelt de aanval gewoon af zonder warp.

## Afstellen

Alle waarden staan op het Combat-component in `BP_RobotCharacter`: `StopDistance` (afstand tot de pop na de warp), `HitTolerance`, `Damage` en onder `Targeting` het bereik, de kegelhoek en de gewichten voor hoek en afstand.
