# Vechtreferentie: aanvallen met handstralen

Jonas gaf op 17 dec 2026 eigen referentiemateriaal voor aanvallen met de handstralen: één uitgewerkte aanval met timing, vier finishers en zes concepten waarin de stralen deel zijn van de beweging. De teksten en de twee afbeeldingen maakte hij met ChatGPT. Het storyboard van de eerste aanval staat op [zijn gedeelde pagina](https://chatgpt.com/s/p_8e9d0f8f7990819182e507648c75f2e5) en zit niet in de repo.

De namen zijn werktitels van Jonas. "Repulsor" is een woord van Marvel; in de game heet het een handstraal, zoals in de [projectomschrijving](../projectomschrijving.md#uiterlijk-en-stijl-ontwerpkeuze-15-dec-2026). Uit de afbeeldingen nemen we de houdingen, de gewichtsverplaatsing en de timing. Het pak, de kleuren en de blauwe ringen van de straal zijn geen ontwerp voor de game.

Hoort bij [`vechtreferentie-iron-man.md`](vechtreferentie-iron-man.md) (de video) en bij [`kimodo-prompting.md`](kimodo-prompting.md) (hoe je zo'n beweging beschrijft voor Kimodo).

## Het principe: de slag raakt niet

Elke aanval begint als een gewone slag en eindigt met een open handpalm die vuurt op ongeveer 30 cm van het lichaam van de vijand. De hand raakt de vijand niet. De kracht komt uit de terugslag van de arm en het lichaam en uit de reactie van de vijand.

Voor de game betekent dat:

- Motion Warping stopt het personage ongeveer 30 cm verder van het doelwit dan bij een vuistslag.
- Het raakvenster ligt voor de hand, of krijgt een grotere straal dan de 20 cm van de vuistslagen uit fase 2.
- De straal is kort en explosief, geen doorlopende laser.
- De hand die niet aanvalt, blijft in de dekking.

## Repulsor Gut Strike

Een stoot naar de buik die overgaat in een straal van dichtbij. De timing van Jonas staat in frames op 60 fps; Kimodo en onze animaties werken op 30 fps.

| Frames (60 fps) | Tijd | Wat het lichaam doet |
|---|---|---|
| 0 tot 8 | 0 tot 0,13 s | Gevechtshouding |
| 9 tot 18 | 0,15 tot 0,30 s | Aanzet: de romp draait weg, het gewicht zakt |
| 19 tot 25 | 0,32 tot 0,42 s | Explosieve stoot vooruit op buikhoogte, de vuist gaat open |
| 26 tot 28 | 0,43 tot 0,47 s | De handpalm vuurt, de elleboog blijft licht gebogen |
| 29 tot 36 | 0,48 tot 0,60 s | Terugslag van arm en lichaam |
| 37 tot 48 | 0,62 tot 0,80 s | Terug naar de gevechtshouding |

De hele aanval duurt 0,8 seconden. Dat is de ondergrens van onze eis voor een aanval (0,8 tot 1,6 s). Van aanzet tot vuren zit 0,3 seconden, ongeveer even snel als de rechtse hoek in de video.

Het storyboard toont zes houdingen: de houding, de aanzet met gebogen knieën, de stap vooruit met de arm laag, de open hand vlak voor de buik van de vijand, de teruggetrokken arm terwijl de vijand voorover klapt, en de houding terwijl de vijand achteruit wankelt.

Jonas' opdeling voor Unreal:

| Onderdeel | Wat het doet |
|---|---|
| Animation Montage | De beweging van de aanvaller |
| Anim Notify | Start de straal op frame 26 (0,43 s) |
| Niagara-systeem | De ontlading, de flits en de schokgolf |
| Hit Reaction Montage | De vijand klapt voorover en wankelt achteruit |

De combo uit fase 2 werkt al met montages en notifies voor het raakvenster. De straal komt daar als extra notify bij. Voor het effect staan Mega Magic VFX, Mixed Magic en Niagara Mega VFX vol. 1 in de [Fab-catalogus](../fab-catalogus.md).

## Vier finishers

![Vier finishers in drie houdingen elk](vechtreferentie-handstralen-finishers.jpg)

Elke rij toont de houding, het ontwijken van een rechtse stoot en de straal.

| Letter | Naam | Wat het lichaam doet | Rol volgens Jonas |
|---|---|---|---|
| A | Rotational Blast | Duikt onder de stoot met de romp weggedraaid. Stapt daarna diep uit en draait heup en schouder door. De andere arm strekt naar achter als tegengewicht | Lichte tegenaanval |
| B | Rising Repulsor | Zakt in een diepe hurkzit onder de stoot. Komt omhoog in een brede uitval met de handpalm schuin omhoog, zoals een uppercut. De vijand komt los van de grond | Launcher voor een luchtcombo |
| C | Spinning Repulsor | Draait langs de buitenkant van de stoot tot tegen de vijand. Eindigt in een brede stand met beide armen gespreid en vuurt opzij | Lichte tegenaanval |
| D | Double Palm Overload | Leunt eerst op het achterste been. Valt daarna diep uit met de armen naar achter en stoot beide handpalmen tegelijk vooruit | Zware finisher met knockback |

## Zes concepten met beweging

![Zes concepten in twee houdingen elk](vechtreferentie-handstralen-concepten.jpg)

Hier zijn de stralen deel van de verplaatsing. Sommige houdingen overdrijven de natuurkunde en de afstand van het vuren voor het effect; dat wordt bijgestuurd bij het animeren.

| Nr | Naam | Wat het lichaam doet | Doel in het spel |
|---|---|---|---|
| 01 | Slide Launcher | Glijdt laag op één knie onder een stoot door. Vuurt vanuit de knielende houding schuin omhoog | Lage dodge die een luchtcombo start |
| 02 | Aerial Corkscrew | Springt en draait om de lengteas in de lucht. Duikt daarna met gestrekte arm op de vijand | Acrobatische aanval van boven |
| 03 | Phantom Counter | Draait weg langs een stoot. Staat daarna breed en vuurt met één arm opzij | Draaiende dodge met tegenaanval |
| 04 | Rising Shockwave | Hurkt diep met één hand op de grond. Komt omhoog in een lage uitval met de arm schuin omhoog | Lage dodge die overgaat in een launcher |
| 05 | Repulsor Reversal | Vangt een stoot op met gekruiste armen en leunt achteruit. Staat daarna breed en vuurt met beide armen in tegengestelde richting | Tegenaanval met twee stralen die elkaar in evenwicht houden |
| 06 | Recoil Burst | Springt achteruit met opgetrokken knieën en vuurt in de lucht met beide handen. De terugslag duwt het personage weg | Verdedigende aanval die afstand maakt |

## Wat we ervan nemen voor de game

| Uit de referentie | In de game | Fase |
|---|---|---|
| Gut Strike | Een slag in de combo voor de robotmens vanaf het level waarop de arm werkt. De eerste aanval om met de straal als notify te bouwen | 5 of 7 |
| A en C | Counteranimaties: ze beginnen allebei met het ontwijken van een stoot | 4 |
| C en 03 | Slag naar een doelwit opzij zonder eerst te draaien, voor de contextuele aanvalskeuze | 3 en 4 |
| D | Speciale takedown bij een volle combo-teller | 5 |
| 05 | Multi-counter tegen twee aanvallers tegelijk: elke arm raakt er één | 4 |
| 01, 04 en 06 | Varianten van ontwijken die in een aanval eindigen | 5 |
| 02 en 06 | Bewegingen met de stuwraketten in de voeten, op hogere levels | 7 |
| B, 01 en 04 | Launchers: de vijand gaat de lucht in en de speler raakt hem daar verder | 5 (voorstel) |
| De vijand klapt voorover, wankelt of vliegt achteruit | Hitreacties per soort treffer | 4 |

B, 01 en 04 gooien de vijand in de lucht voor een luchtcombo. Jonas besliste op 17 dec 2026 dat launchers en luchtcombo's in de game komen. Hoe ze in het freeflow-systeem passen, is een open vraag in de [projectomschrijving](../projectomschrijving.md#open-vragen).

Bij alles gelden Jonas' [principes voor beweging en gevoel](../projectomschrijving.md#principes-voor-beweging-en-gevoel-jonas-17-dec-2026): geen terugkeer naar idle tussen aanvallen, de heupen zetten de slag in, en een ontwijking gaat rechtstreeks over in een tegenaanval. De finishers A tot D tonen dat laatste al.

## Wat hiervan met Kimodo kan

Kimodo kent geen stralen, geen tegenstander en geen vliegen. De beschrijving zegt daarom alleen wat één lichaam doet: de arm stoten met een open hand, hurken, uitvallen, draaien, achteruit springen. De straal is VFX en de afstand tot het doelwit is Motion Warping.

Een aantal woorden uit de referentie werkt niet in een prompt. In de trainingsdata is "slide" een danspas, en "dive", "somersault", "uppercut" en "shove" komen niet voor. Wat wel voorkomt: knielen en opstaan, "jumps backward", "back flip", "spins their body to avoid", en voor een weggeslagen vijand "jumps in the air, spins, and falls down".

De elf aanvallen en drie reacties staan als testgevallen H1 tot H11 en R1 tot R3 in [`kimodo-prompting.md`](kimodo-prompting.md#testgevallen-uit-de-handstraal-referentie).
