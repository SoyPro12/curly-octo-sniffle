# Plan: roadmapfase 2, Combo

Doel: drie slagen na elkaar via montages, een input buffer en hitdetectie, zodat de trainingspop op een slag reageert. Spec: [`docs/specs/fase-2-combo.md`](docs/specs/fase-2-combo.md). Werkwijze: [`docs/werkwijze-agents.md`](docs/werkwijze-agents.md), dus de hoofdsessie schrijft de spec en controleert, de builders bouwen, de reviewer keurt elke ronde.

Het vorige plan (UAF-proef) is afgerond; zie de git-geschiedenis van dit bestand.

## Stappen

1. [x] **Lezen** – CLAUDE.md, projectomschrijving, werkwijze, Fab-catalogus, UE 5.9-notes, de combat-code en de tests, de vault.
2. [x] **Spec** – `docs/specs/fase-2-combo.md`, met de grens C++ en Blueprint en vier taken.
3. [x] **Taak 1, C++** – moveset als data, combo en input buffer (`ue-cpp-builder`), daarna review (`ue-qa-reviewer`) en commit.
4. [x] **Taak 2, C++** – hitdetectie en de pop die reageert, daarna review en commit.
5. [x] **Taak 3, editor** – montages, notifies, moveset-asset, Animation Blueprint en reacties van de pop (`ue-blueprint-builder`), daarna review, nakijken in Play in Editor en commit.
6. [x] **Taak 4, C++** – tests op de echte assets op beide runtimes, `AttackMontage` weg, daarna review en commit.
7. [x] **Build en alle tests** – `Tools/build-and-test.ps1`, ook de UAF-proeftests.
8. [x] **PR** – naar `main`, met de testoutput.
9. [x] **Docs en vault** – projectomschrijving, hulpmiddelen, werkwijze (wat de rondes lieten zien), vault (Logboek, hub, fase 2, Combatlogica).

Opgeleverd als [PR 12](https://github.com/SoyPro12/curly-octo-sniffle/pull/12). Open na deze fase: een proef met Guided Animation (Kimodo), zodra Jonas het Hugging Face-token gezet heeft.

Voortgang staat in [`progress.md`](progress.md), bevindingen in [`findings.md`](findings.md).
