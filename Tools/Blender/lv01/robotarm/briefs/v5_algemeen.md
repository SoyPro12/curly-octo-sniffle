# Derde bouwronde (v5): voor elke bouwer

De arm is een tweede keer blind gekeurd naast de karaktersheet: 6,5 en 6 tegen 7,5 en 8 (`review/keuring-ronde2-uitslag.md`, met de twee juryrapporten ernaast; ronde 1 was 5 tegen 8). Detail en bouw scoren nu gelijk met of boven de sheet. Wat nog achterblijft is silhouet, materiaal en karakter, en beide juryleden noemen dezelfde drie dingen: een rechte stapel van bijna gelijke ringen met een bovenarm die dunner is dan de onderarm, één roest over alles, en een hand die als een hark leest. `parts.json` is daarop herzien (v5, lees het veld `version`). Jouw opdracht staat in `briefs/v5_<deel>.md`.

Lees eerst, in deze volgorde: `RULES.md`, `review/keuring-ronde2-uitslag.md`, je opdracht, je deel in `parts.json` met de blokken `conventions`, `beweging`, `botten` en `interfaces`, en je bestaande bestand in `parts/`. De opdrachten van de vorige rondes staan in `briefs/v4/` en `briefs/v3/`; ze gelden alleen nog voor wat v5 niet wijzigt.

Zo werk je:
- **Pas je bestaande bestand aan.** Wat in v5 ongewijzigd is, laat je staan zoals het gebouwd is: het is nagemeten en de marges zijn klein. Bouw alleen wat de opdracht noemt opnieuw.
- **Kijk naar de karaktersheet in `views/`** (`sheet_schouder.png`, `sheet_hand.png`, `sheet_arm_voor.png`, `sheet_arm_zij.png`) voor je iets bouwt, en leg na elke render je preview ernaast. Maten neem je uit `parts.json`, vorm en karakter uit de sheet.
- **Blender alleen via `python3 tools/bl.py`** (zie RULES.md). Gebruik geen tools waarvan de naam `remote-devices`, `Blender__`, `hearthbot` of `memory` bevat: die horen bij iemand anders.
- Schrijf alleen je eigen bestand(en) in `parts/`, je logs en je previews. Niet `parts.json`, `kit.py`, `armkit.py`, `build.py`, `tools/` of een deel van een ander. Commit en push niets. Klopt een maat in `parts.json` niet (iets botst, zweeft of past niet), bouw dan de kleinste afwijking die werkt en meld het getal.
- De andere delen worden tegelijk herbouwd. Een run met een buurdeel erbij kan daardoor mislukken op de code van je buur: probeer het een paar minuten later één keer opnieuw en meld het anders. De lead draait de volledige controles op het geheel.
- Vier processorkernen voor iedereen en alle renders in één rij: `--samples 24 --res 640` voor vorm, hoogstens één betere render per herstelronde. Hoogstens drie herstelrondes na je eerste volledige versie.
- **Silhouet komt voor detail.** De jury zag genoeg klinknagels. Kijk op een beeld van de hele arm (`--views buiten,voor`) of jouw deel van op twee meter een ander silhouet heeft dan in `previews/keur/ronde2/`. Pas daarna het kleine werk.
- Dingen zijn ongelijk omdat ze gebruikt en hersteld zijn: een klem van een ander soort, een stang die krom is, een deuk die je in de omtrek ziet. Maar blijf binnen de maten.

Meld terug: wat je gebouwd en gewijzigd hebt; de regels `[report]`, `[bot]` en `[pose]`; aantallen tegenover `parts.json`; de paden van je previews; elke afwijking van `parts.json` met het getal; wat het zwakst is naast de sheet.
