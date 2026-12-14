# Vault-update Robot Roguelite: projectstandaard (2026-12-14)

Gemaakt in een cloud-sessie zonder toegang tot de vault. De eerstvolgende sessie op Jonas' laptop zet dit in `C:\Users\jonas\Obsidian Vault\Projecten\Robot Roguelite\` (volgens "Obsidian-vault bijhouden" in `CLAUDE.md`) en verwijdert dit bestand daarna.

## Maak aan als het nog niet bestaat

### `Robot Roguelite.md` (hub)

```markdown
---
type: project
project: Robot Roguelite
status: actief
repo: https://github.com/SoyPro12/curly-octo-sniffle
bijgewerkt: 2026-12-14
---
# Robot Roguelite

**Doel**: Third-person roguelite actiegame in Unreal Engine 5 met freeflow combat. Het hoofdpersonage wordt met elke upgrade meer robot: gebroken mens op level 1, bijna volledig cyborg op level 10.

**Stack**: Unreal Engine 5 (C++ en Blueprints), unreal-mcp in de editor, Git LFS voor assets.

**Status**: Concept en opzet. De projectomschrijving staat in een open PR (#1).

## Open punten
- Zie de to-do-lijst in [[Logboek]] van 2026-12-14.

## Notities
- [[Beslissingen]]
- [[Logboek]]
- [[Architectuur]]
```

### `Beslissingen.md`, `Logboek.md`, `Architectuur.md`

Zelfde properties (`type` respectievelijk `beslissingen`, `logboek`, `architectuur`). `Architectuur.md` vul je uit de code en `CLAUDE.md`, met het archify-diagram zodra dat er is.

## Ingang voor `Logboek.md`

```markdown
## 2026-12-14 · Projectstandaard
- `CLAUDE.md` kreeg de secties "Werkinstructies (Fable 5.2)" en "Obsidian-vault bijhouden", volgens de standaard in skills-library (superprompt.md).
- PR: zie de PR "Projectstandaard: Fable-instructies en Obsidian-vault" in SoyPro12/curly-octo-sniffle.
```

## Ingang voor `Beslissingen.md`

```markdown
## 2026-12-14 · Vault bijhouden per project
- **Wat**: elk project houdt zijn eigen map bij onder `Projecten/` in de ene vault, met hub, beslissingen, logboek en architectuur. Cloud-sessies schrijven naar `vault-updates/` in de repo.
- **Waarom**: één plek waar de stand van elk project staat, ook voor sessies zonder context.
- **Afgevallen**: een aparte vault per project; notities alleen in de repo.
```
