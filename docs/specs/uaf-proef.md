# UAF-proef: werkt de combat op Unreal Animation Framework?

Gedaan op 15 dec 2026, op UE 5.9.0 en Jonas' laptop (Ryzen 9 6900HX, RTX 3050 met 4 GB videogeheugen). Achtergrond: [`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md#uaf-voor-robot-roguelite).

## Vraag

Speelt de bestaande aanval `AM_Attack_01`, met zijn Motion Warping-venster, op een personage dat Unreal Animation Framework (UAF) gebruikt in plaats van de Animation Blueprint? En als dat zo is: moet de combat vanaf fase 2 of 3 op UAF meegroeien?

## Antwoord in het kort

| Vraag | Antwoord |
|---|---|
| Werken montages? | Ja, zonder aanpassing. |
| Werkt Motion Warping? | Ja. Het UAF-personage volgt tot op de centimeter hetzelfde pad naar de pop als het gewone, en staat er elke frame in dezelfde houding bij als met een Animation Blueprint die hetzelfde doet. |
| Werkt de C++-combatlogica? | Ja. `URRCombatComponent` en de gamemodule zijn niet gewijzigd. |
| Werken de tests? | De 13 bestaande tests zijn groen. Dezelfde zes combat-tests slagen ook op het UAF-personage, plus vier nieuwe. Samen 23. |
| Werken notifies in montages? | Ja: een notify gaat één keer af, een notify-venster begint en eindigt één keer. |
| Wat ontbreekt? | Voet-IK, springen en vallen, overslaan van wie niet in beeld is, en alles waarvoor we UAF eigenlijk willen (lagen per robotniveau, Motion Matching). Zie [Wat ontbreekt](#wat-ontbreekt). |
| Performance? | Geen verschil in framerate: de laptop zit met de belichting van de template aan zijn GPU-grens. Op de CPU is UAF ongeveer even duur als een Animation Blueprint die hetzelfde doet, en ruim twee keer zo duur voor personages buiten beeld. Het videogeheugen is gelijk. |
| Advies | Niet overstappen in fase 2 of 3. De combat blijft op de Animation Blueprint, het UAF-proefpersonage en zijn tests lopen mee, en een tweede proef bij fase 7 bereidt de overstap voor. |
| Beslissing | Jonas, 15 dec 2026: nu nog niet overstappen, later wel. |

![Het UAF-proefpersonage slaat naar de trainingspop in Play in Editor](uaf-proef-aanval.png)

Het proefpersonage midden in de aanval, na de warp naar de pop. De rode melding over videogeheugen komt van de belichting van de template in de editor en staat er ook met het gewone personage.

## Waarom het zo makkelijk werkt

In UE 5.9 speelt UAF montages niet zelf af. Het systeem zet een kale `UAnimInstance` op de mesh (in de engine heet dat de "Legacy Montage AnimInstance") en laat die de montage voortbewegen, op de game thread, zoals altijd. De Character Movement Component haalt daar de root motion uit, en Motion Warping stuurt ze bij. UAF doet alleen het laatste stuk: de node Montage Slot in de anim tree leest waar de montage staat en maakt er de houding van.

Voor onze code verandert er daardoor niets. `Montage_Play`, de meldingen bij uitfaden en einde, `Montage_Stop`, de root motion en het warp-venster zijn dezelfde aanroepen op hetzelfde object. Dat is ook de keerzijde: voor montages, notifies en warping levert UAF vandaag niets op wat de Animation Blueprint niet heeft.

## Wat er gebouwd is

Alles staat los van de game en is weg te halen: de map `Content/UAFProef`, de module `Source/RobotRogueliteUAFProef`, de map `Source/RobotRogueliteTests/Private/UAFProef`, de regel in het `.uproject` en in de twee `.Target.cs`-bestanden, de twee afhankelijkheden (`RobotRogueliteUAFProef`, `UAF`) in de `Build.cs` van de testmodule en de twee paden naar de proefpersonages in `RRCombatTestScene`.

- **`BP_UAFProefCharacter`**: een kind van `BP_ThirdPersonCharacter`, dus dezelfde C++-klasse, mesh, montage en combat-component, en wat aan het spelerspersonage verandert, komt vanzelf mee. De animatie van de mesh staat uit en een UAF-component draait het systeem.
- **`BP_UAFProefVergelijk`** met **`ABP_UAFProefVergelijk`**: ook een kind van het spelerspersonage, met een Animation Blueprint die precies doet wat de anim tree doet (de blend space en de montageslot) en niets meer. Dient om UAF eerlijk met de Animation Blueprint te vergelijken: `ABP_Unarmed` van de game doet meer (springen, vallen, voet-IK).
- **`S_UAFProef`** (UAF-systeem): draait elke frame, voor de physics, de anim tree en schrijft de houding naar de mesh.
- **`AT_UAFProef`** (anim tree): de blend space `BS_Idle_Walk_Run` van de template, met daarboven een Montage Slot voor `DefaultSlot`.
- **`SV_UAFProef`** (Shared Variables): de invoervariabele `Speed`.
- **`URRUAFProefLocomotionComponent`** (C++): geeft elke frame de loopsnelheid door aan `Speed`.
- **`Tools/EditorScripts/uaf_proef_assets.py`**: maakt de assets, herhaalbaar. Draait ook zonder editorvenster.
- **`Tools/uaf-proef-benchmark.ps1`** en de console-commando's `RR.UAFProef.Benchmark` en `RR.UAFProef.Arena`: de metingen.

Er zijn geen animaties uit de Fab-bibliotheek gebruikt. De proef draait op de aanval, de idle en de blend space van de template.

## Tests

De zes combat-tests van fase 1 zijn omgebouwd tot functies die de klasse van het personage meekrijgen (`RRCombatTestScene.cpp`). Ze draaien nu twee keer: op het gewone personage onder `RobotRoguelite.Combat.Attack.*` en op het UAF-personage onder `RobotRoguelite.UAFProef.Attack.*`. Een nieuwe combat-test loopt zo vanzelf op beide runtimes mee.

Nieuw, alleen voor de proef:

- `Character.RunsOnUAF`: op de mesh draait geen Animation Blueprint, en toch staat het personage in de idle-houding in plaats van de referentiepose.
- `Attack.PoseMatchesAnimBlueprint`: dezelfde aanval op het UAF-personage, het vergelijkingspersonage en het personage van de game, frame voor frame vergeleken.
- `Montage.NotifiesFire`: een notify en een notify-venster in de montage gaan af.
- `Locomotion.SpeedDrivesBlendSpace`: de loopsnelheid bereikt de blend space en de benen bewegen.

Wat de vergelijking oplevert:

| Meting | UAF tegenover de vergelijkbare Animation Blueprint | UAF tegenover het personage van de game |
|---|---|---|
| Plaats van het personage, over de hele aanval | 0,00 cm | 0,00 cm |
| Draaiing | 0,00 graden | 0,00 graden |
| Stand van de montage, per frame | 0,000 s | niet vergeleken |
| Hand en hoofd | 0,00 cm | 0,00 cm ten opzichte van het bekken |
| Bekken | 0,00 cm | 3,00 cm |
| Voet | 0,00 cm | tot 42 cm |

Sinds fase 2 (16 dec 2026) staat de voet-IK van `ABP_Unarmed` uit tijdens een aanval, via de curve `DisableFootIK` in de aanvalsmontages. Het verschil in bekken en voet met het personage van de game is tijdens een aanval daardoor 0,00 cm geworden; de 3,00 cm en 42 cm in de tabel zijn de meting van de proef zelf, van voor die wijziging. In rust staat het bekken met `ABP_Unarmed` nog 3 cm lager. Sinds 18 dec 2026 speelt het personage van de game Motion Matching (`ABP_PlayerMotionMatching`, met Foot Placement en Leg IK in plaats van deze Control Rig); tijdens een aanval blijft het verschil 0,00 cm, in rust staat het bekken 1,52 cm lager (zie [`gasp-motion-matching.md`](gasp-motion-matching.md#tests)).

Het root-bot van het UAF-personage blijft onder de capsule: de root motion zit niet dubbel in de houding.

Tegenover een Animation Blueprint die hetzelfde doet, is er dus geen verschil, in geen enkel bot dat gemeten is. Het verschil in bekken en voeten met het personage van de game komt van `ABP_Unarmed`: die zet met een Control Rig (`CR_Mannequin_FootIK`) de voeten op de grond en laat daarvoor het bekken zakken. De anim tree van de proef heeft die stap niet. Waarom de voet-IK op de vlakke testvloer zoveel verschil maakt, is niet uitgezocht.

## Wat anders is dan met de Animation Blueprint

- **`InitAnim` doet niets.** Op een mesh zonder eigen animatie keert `USkeletalMeshComponent::InitAnim` meteen terug. Een lopende montage loopt dus door. Met de Animation Blueprint start de animatie opnieuw en is de montage weg. De test `InterruptionFreesCharacter` controleert daarom per runtime iets anders: het personage mag in geen van beide gevallen vast blijven zitten.
- **Notify-vensters tikken één keer per frame.** Met de Animation Blueprint tikt een venster in een root-motion-montage twee keer per frame (50 ticks in een venster van 0,4 s bij 60 fps, tegen 25 met UAF). Waarschijnlijk vuurt de engine die notifies één keer af vanuit de beweging en nog eens na de animatie-update; dat is uit de engine-code afgeleid, niet apart gemeten. Voor fase 2 betekent dit: hitdetectie in een notify-venster mag niet tellen op het aantal ticks, en de lijst van al geraakte vijanden is echt nodig.
- **Dezelfde montage twee keer direct na elkaar opent haar venster niet opnieuw** (gemeten op 22 dec 2026, fase 4). Herstart dezelfde montage terwijl haar notify-venster in de vorige instantie de frame ervoor nog open stond, dan stuurt UAF geen `NotifyBegin` voor de nieuwe instantie: `FindSpan` in `UAFNotifyDispatcherComponent.cpp` vergelijkt alleen de notify, niet de montage-instantie, en kijkt niet naar `NoMergeOnConcurrentPlay`. In de meting stond het raakvenster van de tweede slag 0 van 66 frames open (met de Animation Blueprint 65 van 66), en miste de slag elk doelwit; de arm bewoog wel. Een derde slag een halve seconde later raakt weer. Het speelt alleen als het venster in de oude en de nieuwe instantie in opeenvolgende frames open is. De test `HitSameMontageBackToBack` bewaakt het gedrag met de Animation Blueprint en meldt op UAF alleen wat ze meet. Na te kijken voor de overstap: een moveset met één montage, zoals die van de basisvijand.
- **De eerste frames is er geen `AnimInstance`.** UAF maakt hem pas na de eerste update van het systeem. `TryAttack` geeft tot dan `false` terug.
- **Waarden moeten naar UAF geduwd worden.** Een Animation Blueprint leest de snelheid zelf uit het personage. Een UAF-systeem draait op een worker thread en mag dat niet, dus spelcode zet een invoervariabele.

## Valkuilen die tijd kostten

- **Stille fout bij variabelen.** `UUAFComponent::SetVariable` meldt succes, ook als de anim tree de waarde nooit leest. Het Shared Variables-asset moet ook aan het systeem zelf gekoppeld zijn (`add_shared_variables`). Zonder die koppeling stond het personage stil te lopen, zonder één waarschuwing in het log.
- **Scope Input kan niet overal.** Alleen invoervariabelen zijn van buiten te zetten, en een anim tree mag ze niet declareren. Ze horen in het systeem of in een Shared Variables-asset.
- **Twee generaties door elkaar.** De wizard-template van Epic (`BasicCharacter`) gebruikt nog de oudere trait-graph. De nieuwe weg in 5.9 is de anim tree met anim nodes, en de trait-nodes staan standaard verborgen. Klassen heten nog half `AnimNext`. Voorbeelden van vóór 5.9 kloppen dus vaak niet meer.
- **De blend space van de template heeft de snelheid op as Y**, niet op X.
- **Assets zijn alleen-lezen na een commit.** `.gitattributes` zet `.uasset` op `lockable`, dus Git LFS maakt ze na een commit alleen-lezen. Het assetscript stopt dan met een duidelijke fout. Maak de bestanden schrijfbaar of neem een LFS-lock voor je het opnieuw draait.
- **`-ExecCmds` splitst op komma's.** En `Quit` sluit een editor zonder venster niet af: de meetcommando's sluiten daarom zelf af.

## Wat ontbreekt

Niets hiervan is geprobeerd. Het is de lijst van wat er nog moet gebeuren voor een personage op UAF hetzelfde kan als `ABP_Unarmed` vandaag, en voor wat de roadmap later vraagt.

| Wat | Waarom het telt | Hoe het zou moeten |
|---|---|---|
| Voet-IK | Zonder zweven de voeten boven een helling of trede | Plugin `UAFControlRig` (staat uit) |
| Springen, vallen, landen | Het proefpersonage speelt in de lucht zijn loopanimatie | Toestanden bouwen, met `UAFStateTree` of blend-nodes |
| Overslaan buiten beeld | Zie [Performance](#performance): UAF rekent door voor wie niet getekend wordt en is daar ruim twee keer zo duur | Zelf inbouwen; er bestaat een node `Is Recently Rendered` |
| Lagen per robotniveau | De reden om UAF te willen (fase 7) | `UAFLayering`, niet getest |
| Motion Matching en Chooser op UAF | Fase 7 en de contextuele aanvalskeuze | `UAFPoseSearch`, `UAFChooser`, niet getest |
| Gepaarde animaties (fase 4 en 5) | Counters en takedowns | De Contextual Animation-plugin speelt montages, dus het zou moeten werken. Niet getest. |
| Mutable met een animatieset per configuratie | Fase 7 | De Anim Class-nodes van Mutable wisselen een Animation Blueprint. Of dat met een UAF-systeem kan, is niet nagekeken. |
| Stabiliteit | Epic noemt UAF experimenteel en raadt het af voor productie | Elke engineversie opnieuw testen; de proef-tests doen dat |

## Performance

Gemeten met `Tools/uaf-proef-benchmark.ps1`, 50 personages, Development-build van de editor. De cijfers zijn van één laptop en één middag: lees ze als richting, niet als belofte.

Er zijn drie varianten, want `ABP_Unarmed` van de game doet meer dan de anim tree van de proef:

- **AnimBP**: het personage van de game, met `ABP_Unarmed` (state machine, montageslot en voet-IK).
- **AnimBP klein**: `ABP_UAFProefVergelijk`, een Animation Blueprint met alleen de blend space en de montageslot.
- **UAF**: het proefpersonage, met dezelfde blend space en montageslot in een anim tree.

De eerlijke vergelijking is dus UAF tegenover AnimBP klein.

**Zonder beeld** (alleen CPU, vaste stap van 1/60 s). Tijd per wereldtick voor 50 personages, twee rustige runs:

| | AnimBP | AnimBP klein | UAF |
|---|---|---|---|
| Stilstaan, botten elke frame bijgewerkt | 7,0 en 7,2 ms | 4,5 en 4,8 ms | 4,1 en 4,2 ms |
| Allemaal aanvallen | 9,9 en 10,6 ms | 8,2 en 8,2 ms | 7,1 en 7,8 ms |
| Stilstaan, zoals de engine het doet voor wie niet in beeld is | 2,8 en 2,9 ms | 1,9 en 1,9 ms | 4,1 en 4,3 ms |

In deze tijd zit ook de beweging van de personages: de meting scheidt animatie en beweging niet. Een derde run, vlak na een build, gaf hogere cijfers in dezelfde volgorde.

**Met beeld** (venster van 1280 x 720, de belichting van de template met Lumen, 50 personages, elke drie seconden een aanval). Drie metingen van AnimBP en UAF, één van AnimBP klein:

| | Framerate | Game thread | GPU |
|---|---|---|---|
| AnimBP, in beeld | 41 tot 42 fps | 11,6 tot 17,1 ms | 23,0 tot 23,4 ms |
| UAF, in beeld | 39 tot 41 fps | 11,4 tot 16,5 ms | 23,6 tot 24,3 ms |
| AnimBP, achter de camera | 42 tot 45 fps | 8,8 tot 12,2 ms | 21,5 tot 23,1 ms |
| UAF, achter de camera | 40 tot 41 fps | 11,2 tot 13,2 ms | 23,5 tot 23,9 ms |
| AnimBP klein, in beeld en achter de camera | 41 fps | 18,8 en 8,7 ms | 23,3 en 23,5 ms |

Het proces hield in elke meting 3,1 tot 3,2 GB videogeheugen vast, met beide runtimes evenveel. De game thread schommelt met beeld van run tot run meer dan de varianten van elkaar verschillen; voor de vergelijking tellen daarom de cijfers zonder beeld.

Wat hieruit volgt:

- **UAF is ongeveer even duur als een Animation Blueprint die hetzelfde doet.** Zonder beeld is UAF 5 tot 15 procent goedkoper in de twee rustige runs, en in een eerdere run waren ze gelijk. Een grote winst is het niet.
- **Wat het personage van de game duurder maakt, is wat `ABP_Unarmed` extra doet**, vooral de voet-IK: 7 ms tegenover 4,6 ms voor 50 stilstaande personages. Een eerste meting vergeleek UAF alleen met `ABP_Unarmed` en leek daardoor 20 tot 30 procent winst te tonen. Die winst kwam van het weglaten van de voet-IK, niet van UAF.
- **Buiten beeld is de Animation Blueprint duidelijk goedkoper.** De engine slaat voor een mesh die niet getekend wordt het bijwerken van de botten over: de kleine Animation Blueprint zakt van 4,6 naar 1,9 ms. Het UAF-systeem van de proef rekent gewoon door en blijft op 4,2 ms, ruim twee keer zoveel. In een arena waar de helft van de vijanden achter de speler staat, telt dat.
- **De GPU is de grens, niet de animatie.** Met 23 tot 24 ms per frame op de GPU maakt het voor de framerate niet uit welke runtime draait. Dat verandert pas als de arena's baked lighting krijgen (fase 6).
- **Het videogeheugen hangt niet van de runtime af.** Ruim 3 GB van de 4 GB is al bezet door de template (Lumen, Virtual Shadow Maps). UAF kost of spaart daar niets.

## Advies

**Niet overstappen in fase 2 of 3.** De combat blijft op de Animation Blueprint tot en met fase 5.

- Fase 2 tot 5 draait op montages, notifies en Motion Warping. Precies die drie lopen op een UAF-personage nog altijd over de oude route. Overstappen levert daar dus niets op.
- Het kost wel: de toestanden van `ABP_Unarmed` (springen, vallen, landen), de voet-IK en het overslaan buiten beeld moeten opnieuw gebouwd worden, in een systeem dat Epic zelf nog aan het ombouwen is.
- Een winst in performance is er niet: UAF is ongeveer even duur als een Animation Blueprint die hetzelfde doet, en duurder voor personages buiten beeld.

**Wel doen:**

1. Het proefpersonage en zijn tests blijven in de repo. Elke combat-test die erbij komt, draait op beide runtimes. Zo weten we bij elke fase en elke engine-update of de combat nog op UAF werkt, en kost overstappen later geen herschrijfwerk.
2. `URRCombatComponent` blijft vrij van alles wat alleen een Animation Blueprint kan. De proef laat zien dat dat nu zo is.
3. Bij fase 7 (robotprogressie) een tweede proef, want daar zit het voordeel van UAF: een laag per robotniveau en Motion Matching. Die proef moet ook de voet-IK, het springen en het overslaan buiten beeld bevatten. Valt ze goed uit, dan stapt het hele personage over.

## Beslissing

Jonas heeft op 15 dec 2026 beslist: we stappen nu nog niet over, later wel. De combat groeit dus verder op de Animation Blueprint, het proefpersonage en zijn tests lopen mee, en de overstap komt later. Het moment ligt nog niet vast. De tweede proef bij fase 7 is het voorbereidende werk: wat ontbreekt (voet-IK, springen en vallen, overslaan buiten beeld) moet er zijn voor het personage overstapt.

Op 23 dec 2026 legde Jonas de combatcode naast zes regels voor freeflow combat op UAF: [`../referenties/uaf-regels-combatcode.md`](../referenties/uaf-regels-combatcode.md). De code volgt er vijf. Twee aanpassingen zijn die dag gebouwd (montages via één helper en de ontbrekende UAF-test, zie [`montage-naad.md`](montage-naad.md)); de derde, de invoer van de beweging aanleveren vanuit de gamecode, hoort bij de voorbereiding van de tweede proef.
