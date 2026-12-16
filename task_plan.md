# Plan: proef met Guided Animation (Kimodo)

Doel: één eigen aanval genereren met Kimodo en ze als tweede slag in de combo zetten, en vaststellen of Guided Animation op de laptop draait en root motion behoudt. Spec: [`docs/specs/kimodo-proef.md`](docs/specs/kimodo-proef.md). Werkwijze: [`docs/werkwijze-agents.md`](docs/werkwijze-agents.md).

Het vorige plan (roadmapfase 2, Combo) is afgerond met PR 12; zie de git-geschiedenis van dit bestand.

## Stappen

1. [x] **Lezen** – CLAUDE.md, projectomschrijving, fase 2-spec, Fab-catalogus, UE 5.9-notes, de gidsen van Kimodo en AnimGenOffline in de engine, de vault.
2. [x] **Toegang nakijken** – het token staat in de editor, maar heeft geen toegang tot `meta-llama/Meta-Llama-3-8B-Instruct`. Niets gedownload. Aan Jonas gemeld.
3. [x] **Nakijken wat zonder model kan** – een Kimodo-personage op de mesh van het spelerspersonage krijgt vanzelf retargeters; geheugen van de laptop gemeten.
4. [x] **Spec** – `docs/specs/kimodo-proef.md`, met de grens C++ en Blueprint en vijf taken.
5. [x] **Wachten op Jonas** – toegang aangevraagd en goedgekeurd (12:52), de editor mocht dicht, de zware programma's zijn gesloten.
6. [x] **Taak 1, C++** – `RealEveryStrikeReachesFarTarget` en drie nieuwe regels in `RealMovesetIsComplete` (`ue-cpp-builder`), review akkoord, 78 van 78 groen, gecommit.
7. [x] **Taak 2, hoofdsessie** – de eerste generatie: het draait op de laptop (model op de GPU, 3,7 van 4 GB VRAM) en de export houdt root motion. Metingen in de spec.
8. [x] **Taak 3, editor** – `kimodo_aanval.py` en `AS_Attack_Kimodo_01`: een linkse stoot, ter plaatse gegenereerd, met de uitval door het script toegevoegd. Gecommit.
9. [x] **Taak 4, editor** – `AM_Attack_Kimodo_01` als tweede slag via `fase2_assets.py`, Play in Editor, opname, review akkoord na kleine punten.
10. [x] **Taak 5** – eigen run 78 van 78 groen, verslag en advies in de spec, docs en vault bijgewerkt. Een PR komt er als Jonas erom vraagt.

Beslist door Jonas op 16 dec 2026: de gegenereerde stoot blijft voorlopig in de combo. Open punt voor fase 3: een openingsaanval voor lange afstand (zie de spec, Open vragen).

Branch: `claude/project-thread-e1hmwv`, vertrokken van `claude/project-thread-5ttu7x` (PR 13, de plugins aan), omdat PR 13 nog niet in `main` zit.

Voortgang staat in [`progress.md`](progress.md), bevindingen in [`findings.md`](findings.md).
