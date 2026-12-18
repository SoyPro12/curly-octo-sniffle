# Spec: beweging van de speler op GASP met Motion Matching

Status: gepland (Jonas, 18 dec 2026: "lets go"). Branch `claude/gasp-motion-matching`, vanaf `main` na de merge van PR 19.

## Waarom

Vloeiendheid is Jonas' hoogste prioriteit. Lopen, starten, stoppen, keren en draaien bepalen het gevoel het meest, en de Game Animation Sample (GASP) is de vaste eerste animatiebron (zie `docs/projectomschrijving.md`). Dit haalt het locomotion-deel van fase 7 naar voren; de animatieset per robotniveau en de UAF-overstap blijven in fase 7.

## Afgesproken grenzen (uit de thread van 18 dec 2026)

- Alleen de animaties die nodig zijn: stilstaan, wandelen en rennen (starts, stops, loops, pivots, draaien ter plaatse), en springen en landen. Geen crouch, sprint-varianten, traversal, Mover of interacties. Mik op hoogstens ongeveer 500 MB extra LFS; meet de grootte vóór de commit en meld ze.
- Bouw het zo dat het in fase 7 naar UAF kan: de databases en de chooser zijn assets, de keuzelogica zit niet verspreid in de graph.
- Aanvallen blijven montages met Motion Warping bovenop het lopen. De overgang naar een slag en terug moet zonder knip; de draai-aanvallen van fase 3 blijven werken.
- Level 1 (PR 26, traag en mank) krijgt later eigen animaties; niets hier mag dat blokkeren.

## Bronnen

- GASP-project (lokaal, niet in de repo): `C:\Users\Gebruiker\Documents\Unreal Projects\GameAnimationSample`. Databases: `Content/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Dense/PSD_Dense_*`, chooser `CHT_PoseSearchDatabases_Dense`. Voorbeeld-ABP: `Content/Blueprints/SandboxCharacter_CMC_ABP` (Character Movement Component, niet Mover).
- Retarget: `Tools/EditorScripts/gasp_retarget.py` (UEFN_Mannequin naar `SK_Mannequin` met `RTG_UEFN_to_UE5_Mannequin`, notifies eruit, curve-compressie gezet). De 104 animaties in `Content/GASP/` komen daar al uit.
- Pose Search en Chooser zijn plugins in UE 5.9; kijk in `docs/referenties/ue-5-9-release-notes.md` wat er veranderde.

## Stappen

1. In het GASP-project bepalen welke databases en animaties de CMC-versie echt gebruikt voor stand/walk/run/jump; de lijst en de grootte vastleggen in deze spec.
2. Die animaties retargeten met `gasp_retarget.py` (uitbreiden waar nodig) en de Pose Search Schema/Databases in het Game-project aanmaken met een editorscript (geen handwerk in `.uasset`).
3. De Animation Blueprint van de speler: locomotion via Motion Matching (Pose Search-node of blend stack met de chooser), met de trajectory uit de Character Movement Component; de montage-slot voor aanvallen blijft. Instellingen van de beweging (snelheden, rotatie) zo afstemmen dat ze bij de animaties passen.
4. Tests (Automation, zoals in `Source/RobotRogueliteTests`): de speler loopt, stopt en keert zonder dat de voeten meer dan een paar cm glijden; een aanval start uit het lopen en het lopen hervat na de aanval; alle bestaande tests blijven groen (nu 103). Het UAF-proefpersonage blijft draaien.
5. Build en tests met `Tools\build-and-test.ps1`, docs bijwerken (`projectomschrijving.md`, roadmap fase 7, `hulpmiddelen.md`), vault-update, PR openen.

## Klaar-check

- Build slaagt, alle tests groen, met nieuwe tests voor lopen, stoppen en de overgang naar een aanval.
- Voetglijden gemeten en gemeld.
- Extra LFS-grootte gemeten en gemeld.
- Jonas speelt het in de editor en zegt of het vloeiend voelt.
