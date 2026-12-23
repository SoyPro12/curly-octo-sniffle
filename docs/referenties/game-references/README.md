# Game references

Kopie van Jonas' map `C:\Users\Gebruiker\Documents\ChatGPT\Game references` (17 dec 2026), zodat de laptop er ook aan kan. Zware bestanden (FBX, .blend, PNG, JPG, MP4, WAV, NPZ, WEBP) staan in Git LFS.

## Inhoud

| Map / bestand | Wat |
|---|---|
| `LV01-UE/Level1/` | Level 1-personage voor Unreal: `lo` (gameplay) en `hi` (close-ups), elk met FBX, `.blend` en textures. Zie de README daar. |
| `LV01-UE/hi`, `lo`, `test` | Ruwe Tripo-exports (FBX + `.fbm`-textures) waar `Level1/` uit gebouwd is. |
| `LV01-UE/*.py`, `*.npz`, `depth.png` | Bouw- en controlescripts en hun meetdata. |
| `Robotarm-L01/` | Conceptbeelden robotarm level 1 tot 3 en AssetHub-aanzichten (voor, achter, zij, boven). Zie de README daar. |
| `Robotarm-L01/AssetHub-LV01-ZonderSchort/` | Level 1 in A-pose zonder het rokdeel van de schort: voor, achter, links en rechts (23 dec 2026). Referentie voor het lichaam onder de schort. |
| `Robotarm-L01/LV01-groot/` | Vier grotere beelden van level 1 met schort: voor, rechterprofiel, achter en een close-up van het gezicht (23 dec 2026). |
| `Robotarm-L01/AssetHub-Been-B/` | **Robotbeen B: de basisversie voor de volgende upgrade** (zie hieronder). Zeven aanzichten, gelijk aan `Robotbeen-B.zip`. |
| `Robotarm-L01/AssetHub-BeideBenen/` | **Upgrade Beide Benen: de stap na Robotbeen B** (zie hieronder). Zeven aanzichten. |
| `Robotarm-L01/BeideBenen-LV01.png` | Overzichtsbeeld van de upgrade Beide Benen. |
| `Robotarm-L01/Linkerbeen-LV01.png` | Vergelijking van drie ontwerpen voor het eerste mechanische linkeronderbeen; B is gekozen. |
| `LV01-UE/Level1/lo/ue/` | Voor Unreal klaargezette export van het gameplaymodel (`SK_LV01_lo.fbx`). |
| `cel0-4.png`, `timing.txt`, `Unit20*.mp4`, `Pulse*`, `unit.wav`, `sound.wav`, `Unit20-Combat.html` | Unit 20 / Pulse Counter: vechtsequentie als cel-sheets, timing en filmpjes. |
| `LV01-HQ.png`, `LV01-Contrast.png`, `LV01-Tripo-preview.webp` | Losse beelden van het level 1-personage. |
| `edit.py`, `unit.py`, `score.py`, `fx.cjs`, `type.ps1`, `cut.txt` | Scripts en ffmpeg-filter waarmee de Unit 20-film gemonteerd is. |

## Robotbeen B: basisversie (Jonas, 17 dec 2026)

Deze versie is de basis voor de volgende upgrade van het personage:

- **Robotarmen**: beide op level 3.
- **Linkerbeen**: level 1 (het eerste mechanische onderbeen, variant B).
- **Rechterbeen**: menselijk, met ondersteuning.
- **Torso**: zichtbare implantaten aan voor- en achterkant.
- **Kleding**: gescheurd onderhemd en kort schort, zonder bretellen.

## Upgrade Beide Benen (Jonas, 17 dec 2026)

De volgende upgrade na Robotbeen B: ook het rechterbeen is nu een robotbeen, zodat beide benen mechanisch zijn (allebei level 1). Armen, torso en kleding blijven zoals bij Robotbeen B.

Wat deze upgrade oplevert: **snelheid, een betere dodge en kick**. Ontwijken kan vanaf het begin; de dodge wordt beter met elk robotbeen en elke beenupgrade. Ter vergelijking: de armupgrades verhoogden vooral de schade.

## Bewust weggelaten

- Alle `.zip`-bestanden (ook `Robotbeen-B.zip`): elk bestand erin staat al uitgepakt in deze map (per hash gecontroleerd).
- `c0p1xx.txt` tot `c4p1xx.txt` en `part1xx.txt` (22 MB): base64-stukken van `cel0-4.png` en `Pulse.png`, die er zelf al staan.
- `pose-inputs/` en `__pycache__/`: hulpscripts voor bestandsoverdracht van een andere tool, geen referentiemateriaal.
