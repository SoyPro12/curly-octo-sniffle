# Plan: de combatcode klaarmaken voor UAF

Doel: Jonas' rapport over de zes UAF-regels vastleggen en nakijken, en de twee aanpassingen bouwen die hij op 23 dec 2026 koos: montages via één helper, en de ontbrekende UAF-test. Rapport: [`docs/referenties/uaf-regels-combatcode.md`](docs/referenties/uaf-regels-combatcode.md). Spec: [`docs/specs/montage-naad.md`](docs/specs/montage-naad.md).

Het vorige plan (roadmapfase 4, Vijanden) is afgerond met PR 33; zie de git-geschiedenis van dit bestand.

## Stappen

1. [x] **Lezen** – CLAUDE.md, projectomschrijving, het verslag van de UAF-proef, de code van het combat-component, de notifies, de trainingspop, de beweging, de tests en de assetscripts.
2. [x] **Nakijken** – de kernbeweringen van het rapport tegen `main` (`83619ec`). Vijf afwijkingen of nuances, in het referentiedocument.
3. [x] **Vastleggen** – het rapport als referentie, de roadmap (helper en test nu, beweging in fase 7), CLAUDE.md, het verslag van de proef.
4. [x] **Spec** – `docs/specs/montage-naad.md`.
5. [x] **C++, in de cloud** – `RRMontagePlayback` met tests, het combat-component, de trainingspop en de notifyklassen erop overgezet, `RealTurnAttackPerSector` geregistreerd voor UAF. Niet gecompileerd.
6. [ ] **Bouwen en testen op de desktop** – volledige build, de nieuwe tests, daarna de hele suite. De laptop is offline.
7. [ ] **Review** – `ue-qa-reviewer` op de diff tegen de spec.
8. [ ] **Afronden** – resultaat in de spec, vault-update, PR.

Branch: `claude/project-thread-hhnqx8`, vertrokken van `main` (`83619ec`). De sessie op de desktop krijgt een eigen pushbranch.

Niet in dit plan: de invoer van de beweging aanleveren vanuit de gamecode (regel 1). Dat staat in de roadmap bij fase 7.

Voortgang staat in [`progress.md`](progress.md), bevindingen in [`findings.md`](findings.md).
