# Herstelronde v6b: voor elke bouwer

De v6-bouw is blind gekeurd naast de karaktersheet: 7 tegen 8 en 7 tegen 7,5 (was drie rondes 5 tot 6 tegen 8). Van dichtbij vinden beide juryleden de onze gelijk of beter (detail, bouw, variatie in metalen). Op de hele arm van op afstand wint de sheet, en alleen op silhouet: 6 en 5,5 tegen 9 en 8,5. Lees `review/keuring-ronde4-uitslag.md` en de twee rapporten ernaast.

Dit is een herstelronde, geen herbouw. **Je deel blijft zoals het is, behalve wat je opdracht `briefs/v6b/<deel>.md` noemt.** Gewrichten, maten en marges die in v6 gemeten zijn, blijven.

Lees eerst: `RULES.md`, `review/keuring-ronde4-uitslag.md`, je opdracht, je deel in `parts.json` (v6b, lees het veld `version` en de noten met "v6b"), en je eigen bestand in `parts/`. Bekijk met je Read-tool de uitsneden van de sheet in `views/` en onze keuringsbeelden van ronde 4 in `previews/keur/ronde4/` (`schouder.png`, `hand.png`, `arm_zij.png`, `arm_voor.png`).

Zo werk je:
- **Kijk van op afstand.** De keuring wordt verloren op de twee beelden van de hele arm. Maak na elke wijziging het beeld van de hele arm en bekijk het verkleind: lees je jouw ingreep nog?
  `VERGELIJK=v6b_<deel> python3 tools/bl.py --log logs/v6b_<deel>/vgl.log --extra tools/blockout_beelden.py -- --parts 06,10,20,30,40 --views none` en daarna `VERGELIJK=v6b_<deel> python3 tools/blockout_beelden.py` geeft `previews/v6b_<deel>/<beeld>_naast.jpg` (sheet links, wij rechts) voor schouder, hand, arm_zij en arm_voor. `BEELDEN=arm_zij,arm_voor` beperkt de run.
- **Blender alleen via `python3 tools/bl.py`** (RULES.md). Er bouwen tegelijk twee andere bouwers en er loopt nog een ander Blender-werk op deze machine: kleine renders (`--samples 24 --res 640`), één run tegelijk.
- Gebruik geen tools waarvan de naam `remote-devices`, `Blender__`, `hearthbot` of `memory` bevat. Start geen subagents.
- **Eigen werkmap.** Hulpscripts, shell-scripts en tussenbestanden zet je alleen in `logs/v6b_<deel>/`. Nooit in een gedeelde scratch-map: in de vorige ronde overschreven twee bouwers elkaars `run.sh`.
- Schrijf alleen je eigen bestand in `parts/`, je werkmap in `logs/` en `previews/v6b_<deel>/`. Niet `parts.json`, `tools/` of een deel van een ander. Commit en push niets, en gebruik geen git-commando's die iets wijzigen.
- De andere delen worden tegelijk aangepast: een run kan mislukken op de code van je buur. Probeer het een paar minuten later één keer opnieuw en meld het anders.
- Hoogstens twee herstelrondes na je eerste volledige versie.

Meld terug: wat je gewijzigd hebt; de regels `[report]`, `[bot]`, `[pose]` (en `[check] pols` waar je opdracht het vraagt) uit je laatste run; de kleinste marges; elke afwijking van `parts.json` met het getal; de paden van je beelden; wat van op afstand nog het zwakst is naast de sheet.
