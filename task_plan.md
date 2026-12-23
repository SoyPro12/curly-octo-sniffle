# Plan: roadmapfase 4 (Vijanden)

Doel: vijanden die naderen, cirkelen en om beurten aanvallen, met een waarschuwing boven hun hoofd en een counter voor de speler. Spec: [`docs/specs/fase-4-vijanden.md`](docs/specs/fase-4-vijanden.md). Werkwijze: [`docs/werkwijze-agents.md`](docs/werkwijze-agents.md).

Het vorige plan (de proef met Guided Animation) is afgerond met PR 14; zie de git-geschiedenis van dit bestand.

## Stappen

1. [x] **Lezen** – CLAUDE.md, projectomschrijving, de specs van fase 3, het onderzoek naar de doelwissel, Fab-catalogus, UE 5.9-notes, de code van het combat-component, de vault (hub, logboek, beslissingen, fase 4).
2. [x] **Spec** – `docs/specs/fase-4-vijanden.md`, met de grens C++ en Blueprint en zeven taken.
3. [x] **Taak 1, C++** – teams, treffers op personages, de speler als doelwit (`ue-cpp-builder`), review, commit.
4. [x] **Taak 2, C++** – de aanvalsmanager, review, commit.
5. [x] **Taak 3, C++** – de vijand, zijn brein, het countervenster en de waarschuwing, review, commit.
6. [x] **Taak 4, C++** – de counter, review, commit.
7. [x] **Taak 5, assets** – `fase4_assets.py` en de widget, review, commit.
8. [x] **Taak 6, C++** – tests op de echte assets, review, commit.
9. [x] **Taak 7** – vroeg draaien bij een doelwissel (script en test), review, commit.
10. [x] **Na de review van taak 6** – het countervenster blijft open tot de treffer (`ue-cpp-builder`), review, commit.
11. [x] **Kijken** – `fase4_kijken.py` speelt het level in de editor en bewaart schermafdrukken.
12. [x] **Afronden** – volledige build en testrun (237 groen), projectomschrijving, architectuurdiagram, vault. De PR en de merge doet de cloudthread.

Branch: `claude/project-thread-xk9rhf`, vertrokken van `claude/project-thread-syb6p4` (`cdcac16`, de spec; die vertrok van `main` na PR 30 en PR 31, `8f3673b`). De sessie op de laptop mag alleen naar `xk9rhf` pushen.

Nulmeting op de laptop (22 dec 2026): build geslaagd, 103 van 103 tests groen.

Niet in `main` en dus niet in deze branch: `claude/lv01-tripo-speler` (de speler op het Tripo-model, GASP-locomotion met Motion Matching). Wat dat betekent voor de merge staat in de spec onder "Samenloop met andere branches".

Voortgang staat in [`progress.md`](progress.md), bevindingen in [`findings.md`](findings.md).
