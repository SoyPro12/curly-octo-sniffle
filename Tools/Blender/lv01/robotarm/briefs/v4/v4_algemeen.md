# Tweede bouwronde (v4): voor elke bouwer

De eerste versie van de arm is blind gekeurd naast de karaktersheet en haalde een 5 tegen een 8 (`review/keuring-ronde1-uitslag.md`, met de twee juryrapporten ernaast). De gewrichten en de botsingsvrije standen waren goed. Wat faalde is de vorm: één dikke koker in plaats van een bundel buizen, een hand van vierkante blokjes, een kleine dichte kooi met een te groot lampje, en één egale laag roest. `parts.json` is daarom herzien (v4, lees het veld `version`). Jouw opdracht staat in `briefs/v4_<deel>.md`.

Lees eerst, in deze volgorde: `RULES.md`, `review/keuring-ronde1-uitslag.md`, je opdracht, je deel in `parts.json` met de blokken `conventions`, `beweging`, `botten` en `interfaces`, en je bestaande bestand in `parts/`. De opdrachten van de eerste ronde staan in `briefs/v3/`; ze gelden alleen nog voor wat v4 niet wijzigt.

Zo werk je:
- **Pas je bestaande bestand aan.** Wat in v4 ongewijzigd is (de opdracht noemt het), laat je staan zoals het gebouwd is: het is nagemeten en de marges zijn klein. Bouw de gewijzigde onderdelen opnieuw.
- **Kijk naar de karaktersheet in `views/`** (`sheet_schouder.png`, `sheet_hand.png`, `sheet_arm_voor.png`, `sheet_arm_zij.png`) voor je iets bouwt, en leg na elke render je preview ernaast. De jury vergelijkt precies die beelden met de jouwe. Maten neem je uit `parts.json`, vorm en karakter uit de sheet.
- **Blender alleen via `python3 tools/bl.py`** (zie RULES.md). Gebruik geen tools waarvan de naam `remote-devices`, `Blender__` of `hearthbot` bevat: die sturen een andere computer aan waar iemand anders werkt.
- Schrijf alleen je eigen bestand(en). Niet `parts.json`, `kit.py`, `armkit.py`, `build.py` of een deel van een ander. Klopt een maat in `parts.json` niet (iets botst, zweeft of past niet), bouw dan de kleinste afwijking die werkt en meld het getal.
- De andere delen worden tegelijk herbouwd. Een run met een buurdeel erbij kan daardoor mislukken op de code van je buur: probeer het een paar minuten later één keer opnieuw en meld het anders. De lead draait de volledige controles op het geheel.
- Vier processorkernen voor iedereen en alle renders in één rij: `--samples 24 --res 640` voor vorm, hoogstens één betere render per herstelronde. Hoogstens drie herstelrondes na je eerste volledige versie.
- Vorm komt voor detail. Kijk eerst op een beeld van de hele arm (`--views buiten,voor`) of jouw deel van op twee meter leest als wat het moet zijn. Pas daarna klinknagels en lassen.
- Niets is gedraaid fabriekswerk: een deuk in een band, een band die scheef zit, een las, een vervangen stuk, ongelijke bouten. Maar blijf binnen de maten.

Meld terug: wat je gebouwd en gewijzigd hebt; de regels `[report]`, `[bot]` en `[pose]`; aantallen tegenover `parts.json`; de paden van je previews; elke afwijking van `parts.json` met het getal; wat het zwakst is naast de sheet.
