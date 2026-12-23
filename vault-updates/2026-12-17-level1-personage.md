---
type: vault-update
project: Robot Roguelite
datum: 2026-12-17
onderwerp: Het level 1-model in Unreal als speler
---

# Vault-update: het level 1-model in Unreal (17 dec 2026)

Geschreven op de desktop, waar de vault niet staat. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand.

## Logboek.md (nieuwe ingang)

**17 dec 2026: level 1-model in Unreal.** Het model uit `LV01-UE` speelt nu als `BP_Level1Character` alle bestaande animaties en de combat. De mannequin animeert onzichtbaar, het model neemt zijn pose over met een IK Retargeter. Drie fouten in het pakket gevonden en opgelost: schaal 180 op het rootbot, een model dat 90 graden opzij keek, en een materiaal dat niet compileerde. Tests: 105 van 105 groen. Screenshots van negen houdingen naast de mannequin.

## Techniek/Animatie (aanvulling)

- Een nieuw personagemodel komt in het spel via `Tools/Blender/lv01_ue_export.py` (centimeters, kijkrichting) en `Tools/EditorScripts/level1_personage.py` (import, materiaal, retarget, personage).
- Lessen voor elk volgend model: exporteer in centimeters zonder schaal op het rootbot, laat het model langs +Y kijken zoals de mannequin, en geef elke texturesampler in een mastermateriaal een texture die bij zijn samplertype past.

## Ontwerp/Hoofdpersonage (aanvulling)

- Bekende problemen van het level 1-model: schort en kabels rekken uit bij brede bewegingen, grove gezichtsmorphs op de lo-versie, physics asset niet nagekeken.
- Hi-versie alleen bekeken in Blender: voor close-ups, te zwaar als speler op de laptop.
- Robotbeen B (de nieuwe basisversie) moet nog als 3D-model gemaakt worden; dezelfde scripts kunnen het daarna in het spel zetten.

Bron: `docs/projectomschrijving.md`, sectie "Het level 1-model in Unreal".
