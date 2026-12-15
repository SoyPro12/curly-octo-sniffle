# UAF-proef: werkt de combat op Unreal Animation Framework?

Gedaan op 15 dec 2026, op UE 5.9.0 en Jonas' laptop (Ryzen 9 6900HX, RTX 3050 met 4 GB videogeheugen). Achtergrond: [`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md#uaf-voor-robot-roguelite).

## Vraag

Speelt de bestaande aanval `AM_Attack_01`, met zijn Motion Warping-venster, op een personage dat Unreal Animation Framework (UAF) gebruikt in plaats van de Animation Blueprint? En als dat zo is: moet de combat vanaf fase 2 of 3 op UAF meegroeien?

## Antwoord in het kort

| Vraag | Antwoord |
|---|---|
| Werken montages? | Ja, zonder aanpassing. |
| Werkt Motion Warping? | Ja. Het UAF-personage volgt tot op de centimeter hetzelfde pad naar de pop als het gewone. |
| Werkt de C++-combatlogica? | Ja. `URRCombatComponent` en de gamemodule zijn niet gewijzigd. |
| Werken de tests? | De 13 bestaande tests zijn groen. Dezelfde zes combat-tests slagen ook op het UAF-personage, plus vier nieuwe. Samen 23. |
| Werken anim notifies? | Ja: een notify gaat één keer af, een notify-venster begint en eindigt één keer. |
| Wat ontbreekt? | Voet-IK, springen en vallen, overslaan van wie niet in beeld is, en alles waarvoor we UAF eigenlijk willen (lagen per robotniveau, Motion Matching). Zie [Wat ontbreekt](#wat-ontbreekt). |
| Performance? | Geen verschil in framerate: de laptop zit met de belichting van de template aan zijn GPU-grens. De game thread is met UAF iets goedkoper voor personages in beeld en duurder voor personages buiten beeld. Het videogeheugen is gelijk. |
| Advies | Niet overstappen in fase 2 of 3. De combat blijft op de Animation Blueprint, het UAF-proefpersonage en zijn tests lopen mee, en de keuze valt opnieuw bij fase 7. |

![Het UAF-proefpersonage slaat naar de trainingspop in Play in Editor](uaf-proef-aanval.png)

Het proefpersonage midden in de aanval, na de warp naar de pop. De rode melding over videogeheugen komt van de belichting van de template in de editor en staat er ook met het gewone personage.

## Waarom het zo makkelijk werkt

In UE 5.9 speelt UAF montages niet zelf af. Het systeem zet een kale `UAnimInstance` op de mesh (in de engine heet dat de "Legacy Montage AnimInstance") en laat die de montage voortbewegen, op de game thread, zoals altijd. De Character Movement Component haalt daar de root motion uit, en Motion Warping stuurt ze bij. UAF doet alleen het laatste stuk: de node Montage Slot in de anim tree leest waar de montage staat en maakt er de houding van.

Voor onze code verandert er daardoor niets. `Montage_Play`, de meldingen bij uitfaden en einde, `Montage_Stop`, de root motion en het warp-venster zijn dezelfde aanroepen op hetzelfde object. Dat is ook de keerzijde: voor montages, notifies en warping levert UAF vandaag niets op wat de Animation Blueprint niet heeft.

## Wat er gebouwd is

Alles staat los van de game en is weg te halen: de map `Content/UAFProef`, de module `Source/RobotRogueliteUAFProef`, de map `Source/RobotRogueliteTests/Private/UAFProef`, de regel in het `.uproject` en in de twee `.Target.cs`-bestanden.

- **`BP_UAFProefCharacter`**: een kopie van `BP_ThirdPersonCharacter`, dus dezelfde C++-klasse, mesh, montage en combat-component. De animatie van de mesh staat uit en een UAF-component draait het systeem.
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
- `Attack.PoseMatchesAnimBlueprint`: dezelfde aanval op beide personages, frame voor frame vergeleken.
- `Montage.NotifiesFire`: een notify en een notify-venster in de montage gaan af.
- `Locomotion.SpeedDrivesBlendSpace`: de loopsnelheid bereikt de blend space en de benen bewegen.

Wat de vergelijking oplevert:

| Meting | Verschil tussen UAF en Animation Blueprint |
|---|---|
| Plaats van het personage, over de hele aanval | 0,00 cm |
| Draaiing | 0,00 graden |
| Hand en hoofd ten opzichte van het bekken | 0,00 cm |
| Hoogte van het bekken | 3,00 cm |
| Voet | tot 42 cm |
| Root-bot ten opzichte van de capsule | 0 cm: de root motion zit niet dubbel in de houding |

Het verschil in bekken en voeten komt niet van UAF. De Animation Blueprint van de template zet met een Control Rig (`CR_Mannequin_FootIK`) de voeten op de grond en laat daarvoor het bekken zakken. De anim tree van de proef heeft die stap niet.

## Wat anders is dan met de Animation Blueprint

- **`InitAnim` doet niets.** Op een mesh zonder eigen animatie keert `USkeletalMeshComponent::InitAnim` meteen terug. Een lopende montage loopt dus door. Met de Animation Blueprint start de animatie opnieuw en is de montage weg. De test `InterruptionFreesCharacter` controleert daarom per runtime iets anders: het personage mag in geen van beide gevallen vast blijven zitten.
- **Notify-vensters tikken één keer per frame.** Met de Animation Blueprint tikt een venster in een root-motion-montage twee keer per frame (50 ticks in een venster van 0,4 s bij 60 fps, tegen 25 met UAF). Waarschijnlijk vuurt de engine die notifies één keer af vanuit de beweging en nog eens na de animatie-update; dat is uit de engine-code afgeleid, niet apart gemeten. Voor fase 2 betekent dit: hitdetectie in een notify-venster mag niet tellen op het aantal ticks, en de lijst van al geraakte vijanden is echt nodig.
- **De eerste frames is er geen `AnimInstance`.** UAF maakt hem pas na de eerste update van het systeem. `TryAttack` geeft tot dan `false` terug.
- **Waarden moeten naar UAF geduwd worden.** Een Animation Blueprint leest de snelheid zelf uit het personage. Een UAF-systeem draait op een worker thread en mag dat niet, dus spelcode zet een invoervariabele.

## Valkuilen die tijd kostten

- **Stille fout bij variabelen.** `UUAFComponent::SetVariable` meldt succes, ook als de anim tree de waarde nooit leest. Het Shared Variables-asset moet ook aan het systeem zelf gekoppeld zijn (`add_shared_variables`). Zonder die koppeling stond het personage stil te lopen, zonder één waarschuwing in het log.
- **Scope Input kan niet overal.** Alleen invoervariabelen zijn van buiten te zetten, en een anim tree mag ze niet declareren. Ze horen in het systeem of in een Shared Variables-asset.
- **Twee generaties door elkaar.** De wizard-template van Epic (`BasicCharacter`) gebruikt nog de oudere trait-graph. De nieuwe weg in 5.9 is de anim tree met anim nodes, en de trait-nodes staan standaard verborgen. Klassen heten nog half `AnimNext`. Voorbeelden van vóór 5.9 kloppen dus vaak niet meer.
- **De blend space van de template heeft de snelheid op as Y**, niet op X.
- **`-ExecCmds` splitst op komma's.** En `Quit` sluit een editor zonder venster niet af: de meetcommando's sluiten daarom zelf af.

## Wat ontbreekt

Niets hiervan is geprobeerd. Het is de lijst van wat er nog moet gebeuren voor een personage op UAF hetzelfde kan als `ABP_Unarmed` vandaag, en voor wat de roadmap later vraagt.

| Wat | Waarom het telt | Hoe het zou moeten |
|---|---|---|
| Voet-IK | Zonder zweven de voeten boven een helling of trede | Plugin `UAFControlRig` (staat uit) |
| Springen, vallen, landen | Het proefpersonage speelt in de lucht zijn loopanimatie | Toestanden bouwen, met `UAFStateTree` of blend-nodes |
| Overslaan buiten beeld | Zie [Performance](#performance): UAF rekent door voor wie niet getekend wordt | Zelf inbouwen; er bestaat een node `Is Recently Rendered` |
| Lagen per robotniveau | De reden om UAF te willen (fase 7) | `UAFLayering`, niet getest |
| Motion Matching en Chooser op UAF | Fase 7 en de contextuele aanvalskeuze | `UAFPoseSearch`, `UAFChooser`, niet getest |
| Gepaarde animaties (fase 4 en 5) | Counters en takedowns | De Contextual Animation-plugin speelt montages, dus het zou moeten werken. Niet getest. |
| Mutable met een animatieset per configuratie | Fase 7 | De Anim Class-nodes van Mutable wisselen een Animation Blueprint. Of dat met een UAF-systeem kan, is niet nagekeken. |
| Stabiliteit | Epic noemt UAF experimenteel en raadt het af voor productie | Elke engineversie opnieuw testen; de proef-tests doen dat |

## Performance

Gemeten met `Tools/uaf-proef-benchmark.ps1`, 50 personages, Development-build van de editor. De cijfers zijn van één laptop en één middag: lees ze als richting, niet als belofte.

**Zonder beeld** (alleen CPU, vaste stap van 1/60 s, elk personage werkt elke frame zijn botten bij). Tijd per wereldtick, het gemiddelde van de runs:

| | Animation Blueprint | UAF |
|---|---|---|
| Stilstaan, 50 personages (vijf runs) | 6,4 tot 7,6 ms | 4,4 tot 6,0 ms |
| Allemaal aanvallen, 50 personages (vijf runs) | 10,1 tot 12,1 ms | 7,9 tot 9,5 ms |
| Stilstaan, 100 personages | 14,9 ms | 12,3 ms |
| Allemaal aanvallen, 100 personages | 23,8 ms | 19,2 ms |

UAF is hier in elke run goedkoper op de thread die de framerate bepaalt, meestal 20 tot 30 procent, en de kosten groeien bij allebei recht evenredig met het aantal. In deze tijd zit ook de beweging van de personages (50 capsules die tegelijk met root motion schuiven): de meting scheidt animatie en beweging niet.

**Met beeld** (venster van 1280 x 720, de belichting van de template met Lumen, 50 personages, elke drie seconden een aanval):

| | Framerate | Game thread | GPU | Videogeheugen |
|---|---|---|---|---|
| Animation Blueprint, in beeld | 41 tot 42 fps | 12,8 en 17,1 ms | 23,2 en 23,4 ms | 3,1 GB |
| UAF, in beeld | 39 tot 41 fps | 11,4 en 16,5 ms | 23,6 en 24,3 ms | 3,1 GB |
| Animation Blueprint, achter de camera | 42 fps | 8,8 en 10,2 ms | 22,8 en 23,1 ms | 3,2 GB |
| UAF, achter de camera | 40 tot 41 fps | 12,3 en 13,2 ms | 23,5 en 23,9 ms | 3,2 GB |

Elke rij is twee keer gemeten. Tijdens de tweede meting was de laptop ook met iets anders bezig, vandaar de hogere game thread; de volgorde tussen de rijen bleef dezelfde.

Wat hieruit volgt:

- **De GPU is de grens, niet de animatie.** Met 23 tot 24 ms per frame op de GPU maakt het voor de framerate niet uit welke runtime draait. Dat verandert pas als de arena's baked lighting krijgen (fase 6).
- **Het videogeheugen hangt niet van de runtime af.** 3,1 GB van de 4 GB is al bezet door de template (Lumen, Virtual Shadow Maps). UAF kost of spaart daar niets.
- **In beeld is er weinig verschil op de game thread**, met een klein voordeel voor UAF.
- **Buiten beeld is de Animation Blueprint goedkoper**, in beide metingen ongeveer 3 ms op 50 personages. De engine slaat voor een mesh die niet getekend wordt het bijwerken van de botten over. Het UAF-systeem van de proef rekent gewoon door. In een arena waar de helft van de vijanden achter de speler staat, is dat het verschil dat telt.

## Advies

**Niet overstappen in fase 2 of 3.** De combat blijft op de Animation Blueprint tot en met fase 5.

- Fase 2 tot 5 draait op montages, notifies en Motion Warping. Precies die drie lopen op een UAF-personage nog altijd over de oude route. Overstappen levert daar dus niets op.
- Het kost wel: de toestanden van `ABP_Unarmed` (springen, vallen, landen), de voet-IK en het overslaan buiten beeld moeten opnieuw gebouwd worden, in een systeem dat Epic zelf nog aan het ombouwen is.
- De winst op de game thread is echt, maar op deze laptop niet te zien zolang de GPU de grens is.

**Wel doen:**

1. Het proefpersonage en zijn tests blijven in de repo. Elke combat-test die erbij komt, draait op beide runtimes. Zo weten we bij elke fase en elke engine-update of de combat nog op UAF werkt, en kost overstappen later geen herschrijfwerk.
2. `URRCombatComponent` blijft vrij van alles wat alleen een Animation Blueprint kan. De proef laat zien dat dat nu zo is.
3. Bij fase 7 (robotprogressie) een tweede proef, want daar zit het voordeel van UAF: een laag per robotniveau en Motion Matching. Die proef moet ook de voet-IK, het springen en het overslaan buiten beeld bevatten. Valt ze goed uit, dan stapt het hele personage over.

De keuze is aan Jonas. Wil hij UAF toch eerder in de vingers krijgen, dan is fase 3 het vroegste zinnige moment: na de combo van fase 2, en met de lijst hierboven als eerste werk.
