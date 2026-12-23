# Robotarm LV 01: regels voor de bouwers

De rechterarm van een oude man die half robot is: een roestige, zelfgebouwde prothese van stangen, buizen, klemmen en een open kooi over de schouder, met een zwak oranje lampje. Ze is te zwaar voor hem en werkt maar half. De arm komt in een game op een personage dat veel beweegt, en in vooraf gerenderde cutscenes waar de camera tot op een halve meter komt. Ze moet dus twee dingen kunnen: van dichtbij echt lijken, en in elk gewricht draaien zonder dat een deel door een ander deel gaat. Hoe een keuring verloopt staat in `SCORE.md`.

Dit bestand heet RULES.md en niet CLAUDE.md of AGENTS.md: die namen laden zichzelf in elke agent in de map, en de blinde juryleden mogen dit niet lezen.

## Bestanden
- `parts.json`: elk onderdeel met maat, plaats, materiaal, bevestiging en aantal. **De bron van waarheid.** Waar een beeld of een opdracht ervan afwijkt, wint dit bestand. Lees ook de blokken `conventions`, `beweging`, `botten` en `interfaces`.
- `kaders.json` en `armkit.py`: de botten van Manny's arm in de bouwruimte. Lees de docstring van `armkit.py`.
- `views/`: de karaktersheet en de A-pose, uitgesneden rond de arm. Voor ontwerp en detailniveau. De lengtes in de beelden kloppen niet met het skelet: neem geen maat uit een beeld.
- `kit.py`, `build.py`: gedeeld. Lees beide docstrings eerst. Wijzig ze niet. Mist de kit iets, schrijf het in je eigen deel en meld het.
- `parts/NN_naam.py`: één bestand per deel, met `build(ctx)` erin. **Schrijf alleen je eigen bestand.**

## Draaien
```
python3 tools/bl.py --log logs/<deel>_r1.log -- --parts <NN> --views buiten,voor,achter --out previews/<NN>/r1
python3 tools/bl.py --log logs/<deel>_ctx.log -- --parts 06,10,20,<NN> --views buiten --out previews/<NN>/ctx
python3 tools/bl.py --log logs/<deel>_pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 10,20,30,40 --views none
```
`tools/bl.py` zoekt Blender (5.3.1, zonder venster, op de processor: geen videokaart hier), wacht op zijn beurt, schrijft de uitvoer naar het logbestand en toont de regels die tellen. Start nooit Blender met een venster, en geen andere Blender. Delen 00 tot 09 draaien alleen als je ze noemt: `06` is Manny's romp als omgeving (om te kijken, niet om tegenaan te bouwen), `07` toont de botten als rode staafjes. Views: `buiten`, `voor`, `achter`, `binnen`, `schouder`, `elleboog`, `hand`, `handrug`, of een eigen close-up met `--focus x,y,z --zoom N`.

## Regels
1. **Uit code gebouwd.** Geen downloads, geen afbeeldingen als texture, geen assetbestanden. Alles is geometrie en procedurele materialen, zodat de arm uit deze map opnieuw te bouwen is.
2. **Eerst de getallen.** Neem elke maat, plaats en elk aantal uit `parts.json`. Blijf binnen je envelope en van je buren af; in `interfaces` staat per gewricht wie wat bouwt. Sluit `build(ctx)` af met `ctx.kit.report(ctx.part)` en lees wat het meldt.
3. **Bouwruimte.** De arm ligt gestrekt langs +X, de oorsprong is het schoudergewricht, -Y is de buigkant van de elleboog, -Z de buitenkant. Bouw daarin en roep `kit.adopt(objs)` aan. De hand en de vingers bouw je per kootje in de segmentruimte van het bot en zet je met `armkit.put(objs, bot)`.
4. **Elk object aan één bot.** `armkit.tag(objs, bot)` of `armkit.put(objs, bot)` op alles wat je maakt. Een object mag nooit over een gewricht heen lopen: wat aan de bovenarm hangt, eindigt bij de elleboog. Alleen een kabel in `50_kabels` mag twee botten hebben (`armkit.flex`). Gebruik `kit.join` alleen voor objecten van hetzelfde bot, en zet het bot daarna opnieuw op het resultaat.
5. **Het moet bewegen.** Lees `beweging` in `parts.json`: de buigkantregel bij de elleboog, de zones bij de schouder, de vrije ruimte bij de pols, de opbouw van een vingerscharnier. Draai `tools/pose_check.py` op je deel samen met je buren zodra zij er zijn, en lees elke regel `[pose]`. De marges zijn klein (1.6 mm bij de elleboog, 3 mm tussen de vingers): een detail dat je toevoegt op een plek waar delen langs elkaar bewegen, is al een botsing.
6. **Huidige Blender-API.** `bpy.data` en `bmesh`, geen `bpy.ops` (renderen en bewaren doet build.py). Zoek nodes op `type`, niet op naam. Twijfel je of een naam in Blender 5.3 bestaat, test het in een kleine run.
7. **Detail is het werk.** De camera komt tot een halve meter. Geen groot kaal vlak: flenzen, boutcirkels, klinknagels, lasnaden, splitlijnen, ribben, beugels, klemmen. Zet een afschuining op harde randen (`kit.bevel`), zodat ze licht vangen. Herhaal met `kit.radial`; voeg kleine herhaalde dingen samen met `kit.join`.
8. **Oud, roestig en zelfgemaakt.** Materialen uit `kit.mat(sleutel)`; de sleutels van dit project staan in `parts.json` onder `materials` (`roest_staal`, `roest_zwaar`, `staal_grijs`, `messing_dof`, `koper_roest`, `rubber_oud`, `lamp_oranje`). Niets is schoon of egaal. Niets is netjes symmetrisch: een scheve bout, een las, een reparatie met ijzerdraad, twee verschillende schroeven. Het blijft wel een arm die iemand gebouwd heeft om te werken.
9. **Niets zweeft.** Elk stuk wordt door iets vastgehouden: een beugel, een klem, een las, een bout. Een stang die "in" een klem of kraag eindigt, raakt daar echt metaal: reken het na met de stralen. Zegt de opdracht niet wat het vasthoudt, voeg dan toe wat er zou zitten.
10. **Bekijk elke preview die je rendert.** Open het beeld. Leg het naast het beeld in `views/`. Zeg in gewone woorden wat er mis is, herstel het en render opnieuw. **Hoogstens drie herstelrondes** na je eerste volledige versie; dan stop je en meld je.
11. **Je keurt je eigen werk niet.** Meld feiten: wat er is, aantallen, de regels `[report]`, `[bot]` en `[pose]`, driehoeken, seconden per preview, wat je zelf nog zwak vindt.
12. **Kosten.** Hou de preview van je deel onder ongeveer 40 seconden (`--samples 24 --res 640` is genoeg om vorm te beoordelen). Vraag weinig previews: alle renders wachten in één rij. Geen volumes. Mik per deel op hoogstens 400.000 driehoeken.
13. **Namen waar anderen op rekenen:** de root heet `ROBOTARM`. Er is geen `ctx.shared`: elk punt waar twee delen elkaar raken staat in `parts.json` (`interfaces`, en de kabelbussen bij de items).

## Meld terug (aan de lead)
Je bestand; de regels `[report]`; aantallen tegenover `parts.json`; de paden van je previews per ronde en wat er veranderde; seconden per preview; wat je anders deed dan de opdracht en waarom; wat het zwakst is.
