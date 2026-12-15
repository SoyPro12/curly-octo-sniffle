# Plan: roadmapfase 1 (Basis)

Doel: een UE 5.9-project op basis van de Third Person-template, met Motion Warping, waarin één aanval naar een trainingspop warpt. Spec: [`docs/specs/fase-1-basis.md`](docs/specs/fase-1-basis.md).

## Stappen

1. [x] **Voorbereiding** – controleren dat Unreal Engine en een C++-compiler op de laptop staan.
2. [x] **Project** – `RobotRoguelite.uproject` in de repo-root, content en config uit de Third Person-template, plugins aan.
3. [x] **Code met tests** – doelkeuze en warp-punt als pure functies (eerst de tests), daarna combat-component, trainingspop en spelerspersonage.
4. [x] **Bouwen en testen** – editor-target bouwen, Automation Tests draaien.
5. [x] **Assets in de editor** – aanvalsmontage met warp-venster, input action en mapping, Blueprint van de pop, pop in het level, defaults op het spelerspersonage.
6. [x] **Controleren** – tests met de echte assets en een speeltest in de editor.
7. [x] **Review** – `ue-cpp-reviewer` en een code review, bevindingen verwerken.
8. [x] **Documentatie** – roadmapstatus in `docs/projectomschrijving.md`, daarna de Obsidian-vault.
9. [x] **Opleveren** – committen en pushen naar `claude/project-thread-ndemc0`.

Voortgang staat in [`progress.md`](progress.md), bevindingen in [`findings.md`](findings.md).
