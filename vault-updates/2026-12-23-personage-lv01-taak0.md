---
type: vault-update
project: Robot Roguelite
bijgewerkt: 2026-12-23
---

# Vault-update: taak 0 van het level 1-personage (Manny's skelet)

Te verwerken door de eerstvolgende sessie op de laptop. Verwijder dit bestand daarna.

## Logboek (nieuwe ingang bovenaan)

**23 dec 2026, taak 0 level 1-personage.** Op de desktop is Manny's skelet uit Unreal gehaald, door Blender gestuurd en terug ingelezen. Na de rondreis wijkt geen bot meer dan 0,00016 cm of 0,00031 graden af van `SKM_Manny_Simple` (grens 0,001 cm en 0,01 graden). De scène in meters haalt de controle en is het vertrekpunt voor de modelleur: `manny_basis.blend` in de werkmap `C:\Users\Gebruiker\Claude projects\LV01-personage\manny\` op de desktop. Verslag in `docs/specs/personage-lv01-taak0.md`, cijfers in `docs/referenties/manny-skelet/`. De acht nieuwe referentiebeelden staan in `docs/referenties/game-references/Robotarm-L01/AssetHub-LV01-ZonderSchort/` en `.../LV01-groot/`.

## Techniek (nieuwe notitie of bij de notitie over het level 1-personage)

- Manny (`SKM_Manny_Simple`, UE 5.9) heeft 89 botten; het skelet `SK_Mannequin` heeft er 161. De 72 extra zijn correctiebotten en `weapon_l`/`weapon_r`.
- Maten: kruin 180,5 cm, schouderbreedte tussen de gewrichten 38,0 cm, arm 55,0 cm, been 85,6 cm, bekken op 95,9 cm.
- Bovenarm, bovenbeen en `spine_05` dragen bij Manny geen vertices; het gewicht zit op de twistbotten.
- Scripts: `Tools/EditorScripts/manny_export.py`, `Tools/Blender/manny_rondreis.py` (met `export_for_unreal` voor het latere exportscript) en `Tools/EditorScripts/manny_rondreis_check.py`.
- Regels in Blender: het armature-object heet `Armature`, de botten van Manny blijven onaangeroerd en worden niet rechtgezet, objecten hebben geen eigen transformatie, exporteren gebeurt met `export_for_unreal`.
- De MetaHuman-plugins staan in de installatie van UE 5.9 op de desktop (`Engine\Plugins\MetaHuman`). Er is nog niets aangezet.

## Open punten

- Unreal keurt de bind pose van een FBX uit Blender af en neemt de pose op tijdstip nul. De import zet dat nu uitdrukkelijk aan en de export gebeurt in rustpose. De oorzaak is niet gevonden.
- Extra botten (schort, arm) en skinning in beweging zijn nog niet door de rondreis gegaan.
