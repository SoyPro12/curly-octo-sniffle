---
type: vault-update
project: Robot Roguelite
datum: 2026-12-18
onderwerp: Het Tripo-basismodel (LV01-Tripo-Base-Rig) is de speler
---

# Vault-update: het Tripo-basismodel als speler (18 dec 2026)

Geschreven op de desktop, waar de vault niet staat. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand.

## Logboek.md (nieuwe ingang)

**18 dec 2026: Tripo-basismodel als speler.** `LV01-Tripo-Base-Rig.fbx` (Tripo Studio, al op het UE5-mannequinskelet) is nu `BP_Level1Character`, de speler in de GameMode. Het vervangt het model van 17 dec. De onzichtbare mannequin speelt de GASP-locomotion (Motion Matching) en de aanvalsmontages met Motion Warping; het model volgt via de IK Retargeter. Build geslaagd, 111 van 111 tests groen. Branch `claude/lv01-tripo-speler`, bovenop de GASP-branch en het level 1-werk van PR 26.

## Techniek/Animatie (aanvulling)

- `Tools/Blender/lv01_ue_export.py` leest nu ook een FBX van Tripo: `blender -b --factory-startup --python Tools/Blender/lv01_ue_export.py -- <uitvoer.fbx> <bron.fbx>`. Het maakt het model 180 cm, laat het langs +Y kijken en schrijft de ingebedde textures los weg. Blender staat op de desktop via Steam.
- Een FBX rechtstreeks uit Tripo is 1 m hoog, het rootbot krijgt in Unreal schaal 100 en kijkt langs +X: altijd eerst door de Blender-stap.
- De normal map van Tripo is OpenGL; de import draait het groene kanaal om.

## Ontwerp/Hoofdpersonage (aanvulling)

- Het basismodel (18 dec) is de man in overall met de mechanische linkerarm. Nog na te kijken door Jonas in beweging: kleding en kabels, voeten op de vloer, physics asset.

Bron: `docs/projectomschrijving.md`, sectie "Het Tripo-basismodel als speler".
