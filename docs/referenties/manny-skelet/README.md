# Manny's skelet in cijfers

Meetbestanden van taak 0 van het level 1-personage (23 dec 2026). Het verslag staat in [`docs/specs/personage-lv01-taak0.md`](../../specs/personage-lv01-taak0.md).

| Bestand | Wat | Gemaakt door |
|---|---|---|
| `manny_skelet.json` | De 89 botten van `SKM_Manny_Simple` in UE 5.9: naam, ouder, lokale rusttransformatie (centimeter, quaternion, schaal) en plaats vanaf de oorsprong. Ook de maten van Manny en de 72 botten die alleen `SK_Mannequin` heeft | `Tools/EditorScripts/manny_export.py` |
| `manny_blender.json` | Wat Blender inlas en hoe ver de rustpose daar van Unreal afwijkt (variant a, scène in meters) | `Tools/Blender/manny_rondreis.py` |
| `rondreis_rapport.json` | De controle in Unreal na de rondreis door Blender, per bot | `Tools/EditorScripts/manny_rondreis_check.py` |

De getallen in `manny_skelet.json` staan in het assenstelsel van Unreal: linkshandig, Z omhoog, de mesh kijkt langs +Y. Naar Blender wordt een translatie (x, y, z) dan (x, −y, z) en een quaternion (x, y, z, w) wordt (−x, y, −z, w).

Het zijn kopieën. De scripts schrijven naar de werkmap op de desktop (`C:\Users\Gebruiker\Claude projects\LV01-personage\manny\`).
