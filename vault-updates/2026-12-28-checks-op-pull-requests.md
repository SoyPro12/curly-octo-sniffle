---
type: vault-update
project: Robot Roguelite
repo: SoyPro12/curly-octo-sniffle
bijgewerkt: 2026-12-28
---

# Automatische checks op pull requests

## Voor Logboek.md

- 2026-12-28: op vraag van Jonas draait GitHub nu checks bij elke pull request (`.github/workflows/checks.yml`): clang-format, LFS-pointers en de geldigheid van scripts en JSON. Bouwen en de Automation Tests blijven lokaal met `/ue-build-test`, want Unreal Engine staat niet op de runners van GitHub.
