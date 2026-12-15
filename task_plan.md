# Plan: UAF-proef met AM_Attack_01

Doel: een duidelijk antwoord op de vraag of de combat op Unreal Animation Framework (UAF, experimenteel in UE 5.9) kan draaien. Concreet: speelt de bestaande aanval `AM_Attack_01`, met zijn Motion Warping-venster, op een personage dat UAF gebruikt in plaats van de Animation Blueprint? De AnimBP-route blijft bestaan naast de proef. Spec: [`docs/specs/uaf-proef.md`](docs/specs/uaf-proef.md).

Het vorige plan (roadmapfase 1) is afgerond; zie de git-geschiedenis van dit bestand.

## Vragen die de proef beantwoordt

1. Werken montages op een UAF-personage?
2. Werkt Motion Warping (het warp-venster van `AM_Attack_01`)?
3. Werkt de bestaande C++-combatlogica (`URRCombatComponent`) zonder aanpassing?
4. Blijven de 13 bestaande Automation Tests groen, en slagen dezelfde combat-tests op het UAF-personage?
5. Wat ontbreekt er in UAF voor wat de roadmap nodig heeft?
6. Wat kost het op de laptop (CPU per personage; VRAM)?
7. Advies: vanaf fase 2 of 3 overstappen of niet?

## Stappen

1. [x] **Lezen** – CLAUDE.md, projectomschrijving, UE 5.9-notes, Fab-catalogus, bestaande code en tests.
2. [x] **UAF-bron onderzoeken** – montages, warping, root motion, Python-API in `Engine/Plugins/Experimental/UAF`.
3. [x] **Proef-assets** – eigen map `/Game/UAFProef`: UAF-systeem, anim tree met montageslot, kopie van het spelerspersonage met een UAF-component. Herhaalbaar script in `Tools/EditorScripts/uaf_proef_assets.py`.
4. [x] **Tests** – de bestaande combat-tests ook tegen het UAF-personage, plus tests die bewijzen dat UAF de pose levert.
5. [x] **Bekijken in de editor** – Play in Editor met het UAF-personage, schermafbeelding.
6. [x] **Performance** – meting met veel personages, AnimBP tegenover UAF.
7. [x] **Build en alle tests** – `Tools/build-and-test.ps1`.
8. [x] **Review** – `ue-cpp-reviewer` en een code review.
9. [x] **PR** – naar `main`.
10. [x] **Docs en vault** – projectomschrijving, UE 5.9-notes, hulpmiddelen, vault (Logboek, Beslissingen, hub, UE 5.9).

Voortgang staat in [`progress.md`](progress.md), bevindingen in [`findings.md`](findings.md).
