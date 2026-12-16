# Plan: proef met Guided Animation (Kimodo)

Doel: één eigen aanval genereren met Kimodo en ze als tweede slag in de combo zetten, en vaststellen of Guided Animation op de laptop draait en root motion behoudt. Spec: [`docs/specs/kimodo-proef.md`](docs/specs/kimodo-proef.md). Werkwijze: [`docs/werkwijze-agents.md`](docs/werkwijze-agents.md).

Het vorige plan (roadmapfase 2, Combo) is afgerond met PR 12; zie de git-geschiedenis van dit bestand.

## Stappen

1. [x] **Lezen** – CLAUDE.md, projectomschrijving, fase 2-spec, Fab-catalogus, UE 5.9-notes, de gidsen van Kimodo en AnimGenOffline in de engine, de vault.
2. [x] **Toegang nakijken** – het token staat in de editor, maar heeft geen toegang tot `meta-llama/Meta-Llama-3-8B-Instruct`. Niets gedownload. Aan Jonas gemeld.
3. [x] **Nakijken wat zonder model kan** – een Kimodo-personage op de mesh van het spelerspersonage krijgt vanzelf retargeters; geheugen van de laptop gemeten.
4. [x] **Spec** – `docs/specs/kimodo-proef.md`, met de grens C++ en Blueprint en vijf taken.
5. [ ] **Wachten op Jonas** – toegang aanvragen bij Meta (hij), de editor en de zware programma's dicht voor de build en voor de eerste keer laden.
6. [ ] **Taak 1, C++** – het scenario "elke slag bereikt een ver doelwit" (`ue-cpp-builder`), review, commit. Kan zodra de editor dicht is, ook zonder toegang.
7. [ ] **Taak 2, hoofdsessie** – de eerste generatie: download, eerste keer laden, metingen van werkgeheugen, videogeheugen en tijd.
8. [ ] **Taak 3, editor** – `kimodo_aanval.py` en `AS_Attack_Kimodo_01` (`ue-blueprint-builder`), review, commit.
9. [ ] **Taak 4, editor** – de aanval in de combo via `fase2_assets.py`, Play in Editor, een opname voor Jonas, review, commit.
10. [ ] **Taak 5** – `Tools/build-and-test.ps1`, het verslag in de spec, docs en vault, PR als Jonas erom vraagt.

Branch: `claude/project-thread-e1hmwv`, vertrokken van `claude/project-thread-5ttu7x` (PR 13, de plugins aan), omdat PR 13 nog niet in `main` zit.

Voortgang staat in [`progress.md`](progress.md), bevindingen in [`findings.md`](findings.md).
