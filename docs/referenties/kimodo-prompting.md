# Kimodo prompten

Hoe je een beschrijving schrijft waar Kimodo (Guided Animation in UE 5.9) een bruikbare animatie van maakt. Geschreven op 17 dec 2026 na de vraag van Jonas om te leren hoe je Kimodo het best prompt.

Wat hier staat, komt uit drie soorten bronnen, en bij elke regel staat welke:

- gemeten: zelf gemeten in het project, in de [Kimodo-proef](../specs/kimodo-proef.md) van 16 dec 2026, in de [promptstudie](kimodo-promptstudie-2026-12-17.md) van 17 dec 2026 of in de broncode van de plugin;
- officieel: uit de documentatie en het technisch rapport van NVIDIA, de gids van Epic in de plugin, of geteld in de openbare trainingsannotaties;
- te toetsen: een afleiding uit de twee vorige die nog niemand bij ons gemeten heeft.

Het [testplan](#testplan) is op 17 dec 2026 op de desktop gedraaid: 63 generaties, alle op 20 stappen met guidance. De cijfers per versie staan in de [promptstudie](kimodo-promptstudie-2026-12-17.md). De animaties zijn gemeten en nog niet bekeken; wie een zin uit deze richtlijn gebruikt, kijkt het resultaat in de editor na.

## De regels in het kort

1. Schrijf één Engelse zin in de tegenwoordige tijd die begint met "A person". Mik op 8 tot 20 woorden. (officieel)
2. Beschrijf één gedrag, hoogstens twee. Twee gedragingen verbind je met "and then" of "while". Drie slagen in één zin vallen uiteen. (officieel, gemeten)
3. Begin een aanval met "A person in a fighting stance". De slag zet dan 0,1 s eerder in en de heupen gaan de hand voor. (gemeten)
4. Zeg wat het lichaam doet, met welke arm of welk been en in welke richting. (officieel)
5. Een bijwoord of een boos onderwerp maakt een slag niet sneller. Gebruik ze voor stijl: "An injured person", "A tired person", "unsteadily". (gemeten voor snelheid, officieel voor stijl)
6. Geef een losse slag of twee slagen na elkaar 2 seconden. Met meer tijd wacht het personage eerst. (gemeten)
7. Twee slagen na elkaar vraag je in één zin met "and then". Met een sleutel tussen twee beschrijvingen keert het personage tussendoor terug naar zijn rusthouding. (gemeten)
8. Maak een ontwijking en de tegenaanval als twee animaties en koppel ze in Unreal. In één animatie lukt alleen "steps to the left and then throws a hook punch", met stappen die je niet vroeg. (gemeten)
9. Vraag niets wat het model niet kent: geen afstanden, hoeken of seconden, geen voorwerpen, tegenstanders of namen, geen vliegen of stralen. (officieel)
10. Los afstand, plaats en exacte houding op met een pad, target transforms of een eindeffector, of in het script. Tekst kan dat niet. (gemeten)
11. Snelheid komt uit Unreal. Een stoot uit Kimodo blijft ver onder een game-animatie, welk woord je ook kiest. Speel de slag sneller af of knip hem bij. (gemeten)
12. Zoek op lage kwaliteit met guidance aan, maak 4 tot 8 versies, meet ze allemaal en maak alleen de winnaar op hoge kwaliteit. Van 8 versies van één zin waren er 3 onbruikbaar. (gemeten)
13. Verander eerst de zin of de duur, dan de seed. Dezelfde invoer geeft exact dezelfde animatie. (gemeten)
14. Vraag Kimodo alleen de beweging van het lichaam. Energie-effecten, de reactie op een treffer en de camera worden apart in Unreal gemaakt. (keuze van Jonas, 17 dec 2026)

## Wat Kimodo doet en wat Unreal doet

Jonas legde op 17 dec 2026 vast wat hij belangrijk vindt voor de combat. De zeven principes staan in de [projectomschrijving](../projectomschrijving.md#principes-voor-beweging-en-gevoel-jonas-17-dec-2026). Kimodo levert daarin de bewegingen van het lichaam; de rest gebeurt in Unreal.

| Onderdeel | Waar het gemaakt wordt |
|---|---|
| De beweging van het lichaam: aanval, ontwijking, gang, houding | Kimodo, daarna bijknippen en waar nodig bijwerken |
| Energie-effecten: de handstraal, de flits, de schokgolf | Niagara, gestart door een notify in de montage |
| De reactie op een treffer: wanneer, in welke richting, met hoeveel knockback en hitstop | Het combatsysteem in Unreal. De animatie van een wankelende of vallende vijand is een lichaamsbeweging en mag uit Kimodo komen. R1, R3 en P8b gaven bruikbare reacties en vallen (gemeten) |
| De camera, ook het inzoomen bij een finisher | Unreal |
| Het hoofd dat naar de volgende tegenstander kijkt | Een kijkrichting op hoofd en nek in het spel zelf. Kimodo weet niet waar een tegenstander staat |
| De afstand tot het doelwit, ook de 30 cm van een handstraal | Motion Warping en het raakvenster |

Wat de principes veranderen aan een prompt, en wat de meting van 17 dec 2026 zei:

| Principe | In de prompt | Gemeten |
|---|---|---|
| Geen terugkeer naar idle tussen aanvallen | Twee slagen in één zin met "and then", 2 seconden, vanuit gevechtshouding (P13b). Knip het bereik af op de doorzwaai van de laatste slag, voor de terugkeer naar de houding | In één zin vertrekt de tweede slag terwijl de eerste hand nog terugkomt. Met een sleutel ertussen (P11b) stond de hand tussen de slagen stil op 2 cm van haar beginstand: de idle die we niet willen |
| De heupen initiëren krachtige aanvallen | "A person in a fighting stance ...". "turning their whole body to the left" voegde niets toe aan de houding | `hips_lead_s` +0,07 s met gevechtshouding en -0,27 s zonder. Positief betekent dat de heupen eerst gaan |
| Ontwijkingen gaan over in tegenaanvallen | Twee animaties, in Unreal gekoppeld met het combovenster | Geen zin gaf een snelle ontwijking met een stevige slag. "steps to the left and then throws a hook punch" (P14c) kwam het dichtst bij, met 70 cm vooruit erbij |
| Atletisch, met korte mechanische versnellingen | Geen woord helpt: quickly, swiftly, aggressively, ruthlessly en abruptly gaven 315 tot 364 cm/s, zonder bijwoord 353. "thrusts their right arm forward with an open palm" is de snelste beweging (456 tot 473 cm/s) | De versnelling komt uit de montage: een hogere afspeelsnelheid op de slag, of bijknippen. "Robot" en "mechanical" kent de data alleen als dans ("robot dance") |

## Hoe Kimodo een zin leest

Kimodo is een diffusiemodel voor beweging van NVIDIA (`nvidia/Kimodo-SOMA-RP-v1.1`, ruim 280 miljoen parameters, 30 beelden per seconde, hoogstens 10 seconden per prompt). De tekst gaat eerst door een tekstencoder op basis van Llama 3 (LLM2Vec), die de hele zin omzet in één vector. Daar volgen vier dingen uit.

De zin telt als geheel. Het model krijgt geen woorden met een tijdstip, alleen één betekenis voor het hele segment. Een lange opsomming per lichaamsdeel vervaagt daarin. NVIDIA raadt een gemiddeld detailniveau aan: "A person walks." is te vaag, en een zin die elk gewricht beschrijft is te veel.

Het model kent wat in zijn trainingsdata stond. Dat is Bones Rigplay, ongeveer 700 uur motion capture van 170 acteurs, onder wie stuntmensen, soldaten en dansers. De categorieën zijn onder meer lopen en rennen, gebaren, dagelijkse handelingen, omgaan met voorwerpen, gevechten uit videogames, dansen en sport. Ook stijlen zitten erin: moe, boos, blij, verdrietig, bang, dronken, gewond, sluipend, oud en kinderlijk. Een beweging buiten die data geeft een slecht resultaat.

De beschrijvingen in die data hebben een vaste vorm. Mensen beschreven elke opname in het geheel en in korte stukken, en een taalmodel herschreef dat naar zinnen van het type "A [onderwerp] ...". Tijdens de training werden ook twee opnames aan elkaar geplakt, met zinnen als "A person walks forward then waves their arms". Daarom begrijpt het model "then" en "while". Een zin in die vorm ligt het dichtst bij wat het model geleerd heeft.

De plugin maakt de tekst schoon voor hij naar de encoder gaat: spaties worden samengevoegd, alles wordt kleine letters behalve de eerste letter van elke zin, en er komt een punt achter. Hoofdletters en eigennamen hebben dus geen zin. Twee zinnen die na het schoonmaken gelijk zijn, delen één berekening. Een nieuwe zin kost een beurt van de tekstencoder (op de laptop ongeveer 11 seconden op de CPU); een zin die al gebruikt is, kost niets.

## De vorm van een goede zin

```
[A / An + toestand + person] [in of vanuit een beginhouding] [bijwoord] [werkwoord + wat]
[met welke arm of been] [in welke richting] [and then / while + tweede gedrag of eindhouding].
```

Niet elk vak moet gevuld zijn. Een zin met een onderwerp, een werkwoord, een lichaamskant en een richting is al goed.

De openbare trainingsannotaties (`nvidia/SEED-Timeline-Annotations`, 142 000 rijen) laten zien hoe de zinnen er echt uitzien. In een steekproef van 3900 rijen met 8324 beschreven stukken:

| Kenmerk | Waarde |
|---|---|
| Lengte van een beschrijving | 8 woorden (p10), 12 (mediaan), 21 (p90) |
| Duur van een beschreven stuk | 0,95 s (p10), 2,2 s (mediaan), 6,55 s (p90). 11 procent is korter dan 1 s |
| Begin van de zin | 76 procent "A person", 15 procent "The person". Daarnaast "A standing person", "The crouched person", "An injured person", "A tired person", "A scared person" |
| Werkwoordsvorm | Meestal de gewone tegenwoordige tijd ("walks"); 21 procent de duurvorm ("is walking") |
| Verbindingswoorden | "and" in 38 procent, "to" in 34, "with" in 25, "while" in 20, "then" in 8 |

De zinnen volgen bijna altijd hetzelfde patroon: beginhouding, actie, manier, lichaamskant of richting, eindhouding. Het lichaam heet "their" ("with their right arm"), nooit "his" of "her". Van alles bestaat een linkse en een rechtse versie.

Voorbeelden van NVIDIA zelf, uit de demo van het model (Apache 2.0):

- "A person runs forward and then leaps over an obstacle in front of them."
- "A person walking backward points to the right side with their right hand"
- "A zombie with their left arm extended forward walks with an uneven gait at a slow pace."

De demo gebruikt overal 100 stappen en guidance 2,0 voor tekst en 2,0 voor sleutels.

## Woordenschat

Woorden uit de openbare trainingsannotaties en uit de documentatie van NVIDIA. Het model in de plugin is op een grotere, niet openbare set getraind, dus de lijst is een ondergrens.

| Vak | Woorden |
|---|---|
| Onderwerp | A person, A standing person, An upright person, A crouched person, An injured person, A tired person, A scared person, An old person, A drunk person |
| Beginhouding | in a fighting stance, standing in a combat stance, in a wide stance, in a crouching stance, standing upright, lying flat on the ground, walking forward, running forward |
| Snel en hard | quickly, swiftly, rapidly, abruptly, suddenly, aggressively, vigorously, energetically, ruthlessly |
| Traag en gebroken | slowly, gradually, deliberately, unsteadily, clumsily, strenuously, with a limp, with an uneven gait |
| Richting | forward, backward, to the left, to the right, diagonally to the front right, toward the front, upward |
| Lichaamskant | with their right arm, with their left hand, with their right leg, with both arms |
| Verbinden | and, and then, then, while, to, with, by (zoals in "dodges by jumping") |
| Eindhouding | and stands in a combat stance again, and then stands straight, landing on their right side, and stands back up |
| Draaien en vallen | spins over their left shoulder, spins around, turns around, staggers back, loses balance, collapses |

Vechtwoorden die in de openbare set voorkomen: punch, hook punch, straight jab, kick, dodge, shadowboxing, swing, strike, thrusts their arm forward. "Uppercut" komt er niet in voor en "sword" twee keer. De openbare set bevat weinig gevechten (64 rijen met "punch" op 142 000). Het model in de plugin kreeg er meer. Gemeten werkten: "throws a straight punch", "hook punch", "thrusts their right arm forward with an open palm", "kicks forward with their right leg", "dodges backward" en "steps to the left". Niet gewerkt: "leans to the left" (geen zijwaartse beweging) en "quickly dodges to the left" vlak voor een slag (geen ontwijking).

Sommige woorden betekenen in de data iets anders dan je bedoelt. "Duck" is er de duck walk uit een dans, dus schrijf "drops into a crouching stance" als je bukken bedoelt. "Lunge" is de fitnessoefening ("performs a forward lunge with their right foot"), wat bruikbaar is voor een lage uitval. "Block" vonden we alleen in de zin van geluid buiten houden; beschrijf een blok daarom als beweging: "raises their left forearm in front of their face". "Slide" is een danspas ("slides to their right twice") en "push" is een voorwerp wegduwen of opdrukken. "Dive", "somersault" en "shove" komen niet voor. Zoek een woord eerst op in de [annotaties](https://huggingface.co/datasets/nvidia/SEED-Timeline-Annotations) voor je erop bouwt.

Woorden voor acrobatiek en reacties die wel voorkomen: "jumps backward", "does a back flip", "performs a forward flip", "leaps forward", "rolls on the ground to their side and then stands back up", "a kneeling person gets up", "spins their body to avoid bumping" en, voor iemand die weggeslagen wordt, "jumps in the air, spins, and falls down".

## Wat tekst niet kan

| Je wil | Tekst alleen geeft | Gebruik |
|---|---|---|
| Een uitval naar het doelwit | Een stoot ter plaatse: 3 tot 4 cm vooruit (gemeten). Met "walks forward and throws a punch" 51 cm, maar een slappe stoot die opzij drijft (gemeten) | De verplaatsing in het script (`apply_root_motion` in `kimodo_aanval.py`), en Motion Warping in het spel |
| De hand op een exact punt | Niets betrouwbaars | Een eindeffector op de hand. Dat haalt de cijfers maar remt de slag af: 178 cm/s tegen 440 zonder sleutels (gemeten) |
| Een vaste afstand, hoek of duur | Het model kent geen getallen | Een pad met een snelheid, target transforms, de lengte van de sectie |
| Opzij of achteruit lopen | Bijna geen verplaatsing, of een draai naar de looprichting (gemeten door Epic) | Een recht pad met `Direction` op `Left`, `Right` of `Backward` |
| Twee acties in een vaste volgorde | Twee slagen, een stap en een slag, of bukken en opstaan komen in één zin met "and then" in de goede volgorde (gemeten). Met twee beschrijvingen en een sleutel komt er een rustmoment tussen, of verdwijnt de tweede actie (gemeten) | Eén zin met "and then". Twee beschrijvingen met een sleutel alleen als het rustmoment ertussen mag |
| Een voorwerp, een wapen of een tegenstander | Het model ziet ze niet | Beschrijf de beweging van het lichaam: "swings their right arm down in front of them" |
| Vliegen, stralen, een robot | Het model maakt alleen geloofwaardige beweging van een mens | VFX, of de animatie zelf bijwerken |
| De snelheid van een game-animatie | Een stoot van 440 cm/s op `High`, 270 tot 413 cm/s op `LowCfg`; de templateslag haalt 1341. Geen woord en geen bijwoord verkleint dat verschil (gemeten) | Bijknippen, sneller afspelen in de montage, bijwerken in Cascadeur |
| Vingers | De hand blijft open of half gesloten | Een eigen handpose bovenop de animatie |

## Instellingen

Je zet ze met `scripting.set_pose_generator_properties(section, json_text)`. De waarden onder `Override` gelden alleen met `"QualityMode": "Override"` in dezelfde aanroep.

| Instelling | Standaard | Wanneer je eraan komt |
|---|---|---|
| `QualityLevel` | `Medium` (50 stappen) | `Low` (20 stappen, zonder guidance en zonder nabewerking) voor een snelle blik, `High` (100 stappen) voor het eindresultaat |
| `DiffusionSteps` | 50 | Meer stappen kosten evenredig meer tijd. NVIDIA noemt 100 tot 200 voor de beste kwaliteit; de plugin gaat tot 100 |
| `bEnableCfg` | aan | Laat aan als je zinnen vergelijkt. Zonder guidance weegt de tekst nauwelijks, en dan zegt de proef niets over de zin. Het script heeft daarvoor de zoekkwaliteit `LowCfg`: 20 stappen met guidance |
| `CfgTextWeight` | 2,0 (0 tot 5) | Hoger als de beweging de zin niet volgt. Op 5,0 werd een stoot 10 procent sneller en draaide het lichaam verder mee, maar kwamen er een of twee stappen bij (gemeten) |
| `CfgConstraintWeight` | 2,0 (0 tot 5) | Hoger om sleutels en pad strakker te volgen. Lager (1,0) op een snel pad waar het personage glijdt (gemeten door Epic) |
| `bPostProcessing` | aan | Aan laten zodra er sleutels zijn of de voeten moeten kloppen |
| `RootMargin` | 0,04 m | 0 als de root exact op een sleutel moet staan |
| `RandomSeed` | 777 | Dezelfde seed en invoer geven exact dezelfde animatie (gemeten). Pas hem aan als tweede poging |
| `NumVariations` | 1 (tot 8) | 4 tot 8 bij een aanval. Van 8 versies van één zin gaven er 5 een bruikbare linkse stoot (238 tot 351 cm/s), 2 sloegen met de rechterhand en 1 deed niets (gemeten). Mist elke versie dezelfde eis, herstel dan eerst de zin |
| Lengte van de sectie | | 2 seconden voor een slag of twee slagen: 2 en 3 seconden gaven dezelfde slag, bij 4 seconden kwam de piek pas op 1,4 s, en een combo in 3 seconden wachtte eerst 1,2 s (gemeten). Opstaan was na 3 seconden maar half af; geef zo'n beweging meer tijd. Epic raadt minstens 3 seconden aan per segment tussen sleutels |

Grenzen: hoogstens 20 sleutels per kanaal per segment, een segment langer dan 10 seconden wordt in stukken geknipt, en één generatie geeft hoogstens 4096 modelbeelden terug.

De instellingen van Kimodo zelf (Editor Preferences, Plugins, Kimodo) zijn per gebruiker. Op de desktop met 16 GB werkgeheugen crashte het eerste laden met de tekstencoder op de CPU, de standaard. Met `TextEncoderPlacement` op `Gpu` laadde het model in 3,6 minuten en duurde een generatie op `LowCfg` 1 tot 3 seconden, ook met een nieuwe zin. Het is Jonas' instelling: zet hem alleen om met zijn ja en zet hem daarna terug. Meer in `findings.md`.

## Werkwijze

1. Kijk eerst in [`fab-catalogus.md`](../fab-catalogus.md) of een pack de beweging al heeft. Genereren is voor wat ontbreekt.
2. Beschrijf de beweging voor jezelf in drie delen: beginhouding, actie, eindhouding. Voor een beweging uit een video noteer je alleen wat het lichaam doet.
3. Schrijf drie tot vijf zinnen volgens de vorm hierboven. Varieer één ding per zin, zodat je weet wat het verschil maakt.
4. Genereer elke zin op `LowCfg` met dezelfde seed en dezelfde duur.
5. Meet elke generatie. Kijken alleen volstaat niet: de proef toonde dat een animatie die er goed uitziet, de eisen kan missen.
6. Maak van de beste zin 4 tot 8 versies, kies op de cijfers, maak de winnaar op `High` en meet opnieuw.
7. Zet het recept (zin, seed, duur, kwaliteit, bereik) in het script. Het script is de bron, de asset het resultaat.
8. Schrijf de zin en zijn cijfers in de tabel [Gemeten prompts](#gemeten-prompts), ook als hij slecht scoorde.

Wat je meet, hangt af van het soort beweging:

| Soort | Maat | Richtwaarde |
|---|---|---|
| Aanval | Pieksnelheid van de slaande hand vooruit (`hand_stats`) | Zo hoog mogelijk. Op `LowCfg` haalden stoten 270 tot 413 cm/s en de handstraal 456 tot 473; op `High` gaf de huidige zin 440. De templateslag haalt 1341 |
| Aanval | Tijd van de eerste frame tot de piek | Kort. Met gevechtshouding 0,37 tot 0,47 s, de handstraal 0,23 s. Zonder houding stond het personage tot 0,3 s stil met de handen bij de kin |
| Aanval | Bekkenhoogte in de eerste en de laatste frame tegenover `MM_Idle` | Binnen 10 cm |
| Aanval | Lengte na bijknippen | 0,8 tot 1,6 s |
| Reactie of val | Hoogte van het bekken aan het einde, en de richting van de verplaatsing | Past bij de kant van de slag |
| Lopen | `travel_distance`, `step_count` en de waarschuwing `AnimGenOffline.PossibleGlide` uit de samenvatting | Stappen passen bij de afstand, geen glijden |

De volledige eisen voor een aanval staan in de [spec van de proef](../specs/kimodo-proef.md) en het script `Tools/EditorScripts/kimodo_aanval.py` meet ze.

## Zinnen per soort beweging

Eigen zinnen in de stijl van de trainingsdata, gemeten op `LowCfg` op 17 dec 2026 tenzij anders vermeld. Het nummer verwijst naar de [promptstudie](kimodo-promptstudie-2026-12-17.md).

| Voor | Zin | Gemeten |
|---|---|---|
| Linkse stoot (nu in de combo) | A person punches hard with the left fist. | 440 cm/s op `High` (16 dec), 346 op `LowCfg`, aanzet op 0,33 s (P0) |
| Linkse stoot vanuit gevechtshouding | A person in a fighting stance throws a straight punch with their left arm. | 364 cm/s, aanzet op 0,23 s, heupen eerst (P1b). Beter verloop dan de huidige zin |
| Linkse en rechtse in één zet | A person in a fighting stance throws a straight punch with their left arm and then a hook punch with their right arm. | Op 2 s: linkse op 0,43 s, rechtse hoek op 0,87 s met 413 cm/s, zonder rustmoment (P13b) |
| Handstraal | A person in a fighting stance aggressively thrusts their right arm forward with an open palm. | 456 cm/s op 0,23 s, aanzet op 0,07 s (P15a) |
| Handstraal die blijft staan | A person in a wide stance aggressively thrusts their right arm forward with an open palm and holds it there. | 473 cm/s op 0,23 s, de arm blijft gestrekt (V7) |
| Rechtse hoek met stap | A person in a fighting stance steps forward and aggressively throws a hook punch with their right arm, turning their whole body to the left. | Half: 44 cm vooruit en 271 cm/s, maar de linkerhand beweegt harder (V1) |
| Openingsaanval van ver | A person runs forward, jumps and quickly delivers a punch with their right arm in the air. | 568 cm rennen, ongeveer 40 cm sprong, 382 cm/s (P8h) |
| Trap | A person in a fighting stance quickly kicks forward with their right leg and stands in a fighting stance again. | 466 cm/s met de voet, 87 cm hoog, maar pas op 1,4 s (P8g) |
| Ontwijken naar achter | A person standing in a combat stance quickly dodges backward and stands in a combat stance again. | 55 cm terug in 3 stappen (P8f) |
| Ontwijken en tegenaanval | A person in a fighting stance quickly steps to the left and then throws a hook punch with their right arm. | 36 cm opzij en een hoek van 326 cm/s op 1,8 s, met 70 cm vooruit erbij (P14c). Liever twee animaties |
| Bukken | A person in a fighting stance quickly drops into a crouching stance and then stands back up. | Het bekken zakt 35 cm en komt terug (V2) |
| Laag wegdraaien | A person in a crouching stance quickly spins over their left shoulder and stands up in a fighting stance. | 182 graden en weer rechtop (V6) |
| Geraakt in de buik | A person gets hit in the stomach, bends forward and staggers back. | Buigt voorover, 80 cm terug (R1) |
| Geraakt op de schouder | A person gets hit on the right shoulder and staggers back. | Alleen een kleine beweging ter plaatse (P8a) |
| Neervallen | A person standing upright suddenly collapses backward and lands on their back. | Op de rug, 117 cm terug (P8b) |
| Weggeslagen worden | A person gets hit hard, stumbles backward and falls on their back. | 106 cm terug, op de rug (R3) |
| Opstaan | A person lying flat on the ground slowly stands up. | Na 3 s halverwege (P8c). Meer tijd is te toetsen |
| Gang op level 1 | An injured person slowly walks forward with a limp, dragging their right leg. | 220 cm in 6 stappen, geen glijden (P8d) |
| Gang op level 1, zwaarder | A tired person walks forward unsteadily with an uneven gait at a slow pace. | 94 cm in 3 stappen, geen glijden (P8e) |
| Gevechtshouding | A person stands in a fighting stance, shifting their weight from one foot to the other. | Rustig, de handen bijna stil (P8i) |

Reacties, vallen en de gebroken gang waren na de proef de beste kandidaten, en de meting bevestigt dat. Aanvallen lukken ook, maar trager dan een game-animatie, dus hun snelheid komt uit Unreal.

## Testgevallen uit de vechtreferentie

De bewegingen uit Jonas' [vechtreferentie](vechtreferentie-iron-man.md), vertaald naar wat één menselijk lichaam doet. Gegenereerd en gemeten op 17 dec 2026.

| Nr | Beweging (tijd in de video) | Zin | Maat | Resultaat |
|---|---|---|---|---|
| V1 | Rechtse hoek die doordraait (2:56) | A person in a fighting stance steps forward and aggressively throws a hook punch with their right arm, turning their whole body to the left. | Pieksnelheid van de rechterhand, draai van het bekken in graden | Half: 44 cm vooruit, 271 cm/s, de linkerhand beweegt harder |
| V2 | Bukken onder een aanval (2:44) | A person in a fighting stance quickly drops into a crouching stance and then stands back up. | Laagste bekkenhoogte, tijd tot het laagste punt | Lukt: het bekken zakt 35 cm en komt terug |
| V3 | Opspringen en neerkomen met een slag (2:44 tot 2:45) | A person in a crouching stance jumps straight up and lands in a forward lunge, swinging their right arm downward. | Hoogste bekkenhoogte, pieksnelheid van de hand omlaag | Lukt: ongeveer 21 cm hoog, landt lager |
| V4 | Armzwaai opzij uit een lage uitval (2:45) | A person in a forward lunge quickly swings their right arm out to the right side. | Pieksnelheid van de hand opzij, bekkenhoogte blijft laag | Lukt: 366 cm/s, het bekken blijft laag |
| V5 | Blok met de onderarm (2:47) | A person quickly raises their left forearm in front of their face and staggers back. | Hoogte van de linkerhand, verplaatsing achteruit | Mislukt: de handen staan al hoog, geen stap terug |
| V6 | Laag wegdraaien (2:48) | A person in a crouching stance quickly spins over their left shoulder and stands up in a fighting stance. | Draai van het bekken, verplaatsing opzij | Lukt: 182 graden, weer rechtop |
| V7 | Handstraal: arm strekken met terugslag (2:40) | A person in a wide stance aggressively thrusts their right arm forward with an open palm and holds it there. | Pieksnelheid van de hand, hoe lang de arm gestrekt blijft | Lukt: 473 cm/s op 0,23 s, de arm blijft gestrekt |
| V8 | Volle draai met gespreide armen (2:59 tot 3:01) | A person raises their arms out to the sides and quickly spins around in a circular motion. | Draai van het bekken (360 graden), hoogte van beide handen | Lukt: twee keer rond |
| V9 | Zware slag van boven, War Machine (2:55) | A person raises their right arm overhead and forcefully swings it down in front of them. | Pieksnelheid van de hand omlaag | Lukt: 372 cm/s |

V3 en V6 vragen twee gedragingen in één zin. Beide kwamen in de goede volgorde.

## Testgevallen uit de handstraal-referentie

De aanvallen uit Jonas' [referentie voor handstralen](vechtreferentie-handstralen.md), vertaald naar wat één lichaam doet. De straal en de vijand staan niet in de zin: dat zijn VFX en Motion Warping. Gegenereerd en gemeten op 17 dec 2026.

| Nr | Beweging | Zin | Maat | Resultaat |
|---|---|---|---|---|
| H1 | Repulsor Gut Strike | A person in a fighting stance steps forward and aggressively thrusts their right arm forward with an open palm, then quickly pulls it back. | Pieksnelheid van de rechterhand, hoogte van de hand bij de verste reik, tijd van aanzet tot piek | Half: 276 cm/s en de heupen eerst, maar geen stap vooruit |
| H2 | A, Rotational Blast | A person quickly crouches, then steps into a forward lunge and thrusts their right arm forward, turning their whole body to the left. | Laagste bekkenhoogte, draai van de heupen, pieksnelheid van de hand | Mislukt: blijft gehurkt, geen slag |
| H3 | B, Rising Repulsor | A person quickly drops into a crouching stance and then rises, thrusting their right arm upward in front of them. | Laagste bekkenhoogte, hoogste stand van de hand | Mislukt: blijft gehurkt |
| H4 | C, Spinning Repulsor | A person quickly spins over their left shoulder and ends in a wide stance, thrusting their right arm out to the right side. | Draai van de heupen, reik van de hand opzij | Lukt: een volle draai; de straal opzij is traag (204 cm/s) |
| H5 | D, Double Palm Overload | A person steps into a forward lunge and forcefully thrusts both arms forward with open palms. | Pieksnelheid van beide handen, bekkenhoogte, afstand vooruit | Half: 302 cm/s, maar zonder lage uitval |
| H6 | 01, Slide Launcher | A person runs forward, drops to their knees and then thrusts their right arm upward. | Laagste bekkenhoogte, afstand vooruit, hoogste stand van de hand | Lukt: 338 cm vooruit, op de knieën |
| H7 | 02, Aerial Corkscrew | A person runs forward, jumps in the air, spins, and lands in a crouching stance. | Hoogste bekkenhoogte, draai van de heupen | Mislukt: rent 9 meter zonder sprong of draai |
| H8 | 03, Phantom Counter | A person quickly spins their body to avoid a hit and then thrusts their right arm out to the right side. | Draai van de heupen, reik van de hand opzij | Mislukt: geen draai, trage slag |
| H9 | 04, Rising Shockwave | A person crouches down with one hand on the ground and then quickly stands up, thrusting their right arm upward. | Laagste stand van de hand en het bekken, hoogste stand van de hand | Lukt: van 65 naar 98 cm, arm omhoog |
| H10 | 05, Repulsor Reversal | A person crosses their arms in front of their chest, then quickly thrusts both arms out to the sides in a wide stance. | Reik van beide handen opzij | Lukt: 370 cm/s |
| H11 | 06, Recoil Burst | A person quickly jumps backward while thrusting both arms forward and lands in a crouching stance. | Afstand achteruit, hoogste bekkenhoogte | Half: 102 cm terug, zonder sprong |
| R1 | Vijand na de Gut Strike | A person gets hit in the stomach, bends forward and staggers back. | Laagste stand van het hoofd, afstand achteruit | Lukt: buigt voorover, 80 cm terug |
| R2 | Vijand die weggeslagen wordt | A person in a fighting stance jumps in the air, spins, and falls down. | Hoogste bekkenhoogte, eindhoogte van het bekken | Lukt: draait en valt op de grond |
| R3 | Vijand na een zware finisher | A person gets hit hard, stumbles backward and falls on their back. | Afstand achteruit, eindhoogte van het bekken | Lukt: 106 cm terug, op de rug |

De duik van 02 en het glijden van 01 staan er niet in, want die woorden kent de data niet. De zin vraagt het dichtste dat wel voorkomt. Wat lukt, gaat over één houding of één draai; een reeks van drie dingen (H2, H7) of een opkomende beweging na een hurk (H3) lukt niet in één zin. Die worden twee animaties of een eigen bewerking.

## Testplan

Elke proef verandert één ding tegenover de zin die nu in de combo staat. De maat is de pieksnelheid van de linkerhand, tenzij anders vermeld. Alles op `LowCfg`, seed 777, 3 seconden.

| Nr | Vraag | Proef | Antwoord (17 dec 2026) |
|---|---|---|---|
| P0 | Is de meting herhaalbaar? | De huidige zin twee keer genereren | Ja: exact dezelfde cijfers |
| P1 | Helpt een begin- en eindhouding? | De huidige zin tegenover "A person in a fighting stance quickly throws a straight punch with their left arm and returns to a fighting stance." | Ja, voor het verloop: aanzet 0,1 s eerder, heupen eerst, meer draai. Niet voor de snelheid |
| P2 | Welk woord geeft snelheid? | Dezelfde zin met quickly, swiftly, aggressively, ruthlessly, abruptly en zonder bijwoord | Geen: 315 tot 364 cm/s, zonder bijwoord 353 |
| P3 | Helpt een boos onderwerp? | "A person" tegenover "An angry person" | Nee: 364 cm/s |
| P4 | Helpt meer gewicht op de tekst? | `CfgTextWeight` 2,0, 3,5 en 5,0 op de beste zin | Weinig: 5,0 gaf 390 cm/s en meer draai, maar ook stappen |
| P5 | Helpt een kortere sectie? | 2, 3 en 4 seconden. Ook de tijd tot de piek meten | 2 en 3 s gelijk; bij 4 s komt de slag pas op 1,4 s |
| P6 | Volgt het model "and then"? | "steps forward and then throws" in één segment tegenover twee beschrijvingen. Maat: afstand vooruit en de volgorde | Ja, in één zin: 52 tot 59 cm vooruit, dan de slag. Met twee beschrijvingen verdwijnt de slag |
| P7 | Hoeveel verschilt een andere seed? | Acht versies van de beste zin (`NumVariations` 8). Is de spreiding groter dan het verschil tussen zinnen, dan loont kiezen uit versies meer dan sleutelen aan de zin | Groot: 5 van 8 bruikbaar, 2 met de verkeerde hand, 1 zonder slag |
| P8 | Klopt het advies over reacties? | De zinnen voor geraakt worden, neervallen en de gang op level 1 | Ja voor vallen, gang, trap en ontwijken naar achter. Geraakt op de schouder geeft weinig, opstaan is na 3 s half af |
| P9 | De vechtreferentie | V1 tot V9 | 7 van 9 lukken, V1 half, V5 mislukt |
| P10 | De handstraal-referentie | H1 tot H11 en R1 tot R3 | 7 van 14 lukken, 3 half, 4 mislukt (H2, H3, H7, H8). De drie reacties lukken |
| P11 | Lukken twee slagen zonder terugkeer naar de houding? | "throws a straight punch with their left arm and then a hook punch with their right arm" in één zin, tegenover twee beschrijvingen met een sleutel op 1,5 s | Ja, in één zin. Met een sleutel komt het rustmoment terug |
| P12 | Gaat een ontwijking over in een tegenaanval? | "quickly dodges to the left and then throws a hook punch" in één zin, tegenover twee beschrijvingen met een sleutel op 2 s | Nee, niet in één zin en niet met een sleutel |
| P13 | Werkt de combo beter met gevechtshouding en korter? | P11a met "in a fighting stance", op 3 en 2 s, en een zin met drie slagen | Ja op 2 s: linkse op 0,43 s, rechtse op 0,87 s met 413 cm/s. Drie slagen vallen uiteen |
| P14 | Welk woord geeft een ontwijking voor de slag? | "leans to the left", "crouches to avoid a hit" en "steps to the left" voor de hoek | Alleen "steps to the left": 36 cm opzij, hoek van 326 cm/s, maar 70 cm vooruit erbij |
| P15 | Is de handstraal ook snel vanuit gevechtshouding? | V7 vanuit gevechtshouding, en met de linkerarm | Ja: 456 cm/s op 0,23 s. Links 275 |

P13 tot P15 kwamen erbij na de eerste resultaten. Samen zijn dat 63 generaties en 70 versies. Bij elke generatie meet het script ook `hips_lead_s` en `strike_snap`. De gevallen staan in `Tools/EditorScripts/kimodo_promptstudie_gevallen.json` en `Tools/EditorScripts/kimodo_promptstudie.py` draait en meet ze. Op de desktop, met de tekstencoder op de videokaart, duurde een generatie 1 tot 3 seconden; op de laptop komt er 11 seconden bij per nieuwe zin. Alle cijfers staan in de [promptstudie](kimodo-promptstudie-2026-12-17.md).

## Gemeten prompts

| Datum | Zin | Instellingen | Resultaat |
|---|---|---|---|---|
| 16 dec 2026 | A person walks forward. | 3 s, Low | 311 cm vooruit in 6 stappen, geen waarschuwingen |
| 16 dec 2026 | Een zin over een stoot, zonder sleutels | 3 s | Stoot ter plaatse, 3 tot 4 cm vooruit |
| 16 dec 2026 | "Walks forward and throws a punch" | 3 s | 51 cm vooruit, slappe stoot die opzij drijft |
| 16 dec 2026 | A person steps forward and throws a straight punch with the left hand. | 3 s, High, seed 777, target transforms en een eindeffector op de linkerhand | Haalt alle eisen, oogt als reiken met open hand, 178 cm/s |
| 16 dec 2026 | A person punches hard with the left fist. | 3 s, High, seed 777, geen sleutels, 90 cm vooruit door het script | Bewaard als `AS_Attack_Kimodo_01`. 440 cm/s, bekken 5 tot 7 cm laag, tot 0,3 s passief |
| 17 dec 2026 | De 63 zinnen van het testplan | LowCfg, seed 777 | Alle cijfers in de [promptstudie](kimodo-promptstudie-2026-12-17.md). De beste staan hieronder |
| 17 dec 2026 | A person in a fighting stance throws a straight punch with their left arm and then a hook punch with their right arm. | 2 s, LowCfg | Twee slagen zonder rustmoment: linkse op 0,43 s, rechtse hoek op 0,87 s met 413 cm/s |
| 17 dec 2026 | A person in a fighting stance aggressively thrusts their right arm forward with an open palm. | 3 s, LowCfg | 456 cm/s op 0,23 s, aanzet op 0,07 s |
| 17 dec 2026 | A person in a wide stance aggressively thrusts their right arm forward with an open palm and holds it there. | 3 s, LowCfg | 473 cm/s op 0,23 s, de snelste slag van de studie |
| 17 dec 2026 | A person in a fighting stance throws a straight punch with their left arm. | 3 s, LowCfg | 364 cm/s, aanzet op 0,23 s, heupen eerst |
| 17 dec 2026 | Dezelfde stoot met quickly, swiftly, aggressively, ruthlessly of abruptly | 3 s, LowCfg | 315 tot 364 cm/s: geen bijwoord maakt de stoot sneller |
| 17 dec 2026 | A person in a fighting stance quickly steps to the left and then throws a hook punch with their right arm. | 3 s, LowCfg | Beste ontwijking met tegenaanval in één animatie, met 70 cm vooruit die niemand vroeg |
| 17 dec 2026 | A person runs forward, jumps in the air, spins, and lands in a crouching stance. | 3 s, LowCfg | Mislukt: rent 9 meter zonder sprong of draai |

## Bronnen

- NVIDIA, documentatie van Kimodo: [beperkingen en tips](https://research.nvidia.com/labs/sil/projects/kimodo/docs/key_concepts/limitations.html) en [instellingen](https://research.nvidia.com/labs/sil/projects/kimodo/docs/user_guide/configuration.html)
- NVIDIA, [technisch rapport](https://research.nvidia.com/labs/sil/projects/kimodo/assets/kimodo_tech_report.pdf) (arXiv 2603.15546)
- [Het model op Hugging Face](https://huggingface.co/nvidia/Kimodo-SOMA-RP-v1.1) en de [trainingsannotaties](https://huggingface.co/datasets/nvidia/SEED-Timeline-Annotations)
- [De code en de voorbeelden van de demo](https://github.com/nv-tlabs/kimodo)
- Epic, de gidsen in de engine: `Engine/Plugins/Experimental/Animation/Kimodo/Content/Python/kimodo_toolset/KimodoPythonGuide.md` en `Engine/Plugins/Experimental/Animation/AnimGenOffline/Content/Python/animgenoffline_toolset/AnimGenOfflinePythonGuide.md`
- Onze proef: [`specs/kimodo-proef.md`](../specs/kimodo-proef.md) en `Tools/EditorScripts/kimodo_aanval.py`
- Onze promptstudie: [`kimodo-promptstudie-2026-12-17.md`](kimodo-promptstudie-2026-12-17.md), `Tools/EditorScripts/kimodo_promptstudie.py` en `kimodo_promptstudie_gevallen.json`
