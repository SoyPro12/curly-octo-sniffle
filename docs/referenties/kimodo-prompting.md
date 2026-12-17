# Kimodo prompten

Hoe je een beschrijving schrijft waar Kimodo (Guided Animation in UE 5.9) een bruikbare animatie van maakt. Geschreven op 17 dec 2026 na de vraag van Jonas om te leren hoe je Kimodo het best prompt.

Wat hier staat, komt uit drie soorten bronnen, en bij elke regel staat welke:

- gemeten: zelf gemeten in het project, in de [Kimodo-proef](../specs/kimodo-proef.md) van 16 dec 2026 of in de broncode van de plugin;
- officieel: uit de documentatie en het technisch rapport van NVIDIA, de gids van Epic in de plugin, of geteld in de openbare trainingsannotaties;
- te toetsen: een afleiding uit de twee vorige die nog niemand bij ons gemeten heeft.

De regels voor aanvallen zijn nog niet gemeten. Het [testplan](#testplan) onderaan zegt hoe dat gebeurt; daarvoor moet het model op de machine staan waar de proef draait.

## De regels in het kort

1. Schrijf één Engelse zin in de tegenwoordige tijd die begint met "A person". Mik op 8 tot 20 woorden. (officieel)
2. Beschrijf één gedrag, hoogstens twee. Twee gedragingen verbind je met "and then" of "while". (officieel)
3. Zeg vanuit welke houding de beweging start, wat het lichaam doet, hoe, met welke arm of been en in welke richting, en in welke houding ze eindigt. (officieel voor de vorm, te toetsen voor het effect op aanvallen)
4. Leg stijl in het onderwerp of in een bijwoord: "An injured person", "A tired person", "quickly", "aggressively". (officieel)
5. Vraag niets wat het model niet kent: geen afstanden, hoeken of seconden, geen voorwerpen, tegenstanders of namen, geen vliegen of stralen. (officieel)
6. Los afstand, plaats en exacte houding op met een pad, target transforms of een eindeffector, of in het script. Tekst kan dat niet. (gemeten)
7. Zoek op lage kwaliteit met guidance aan, meet elke generatie met cijfers en maak alleen de winnaar op hoge kwaliteit. (gemeten)
8. Verander eerst de zin of de duur. Een andere seed is de tweede poging. (officieel)
9. Vraag Kimodo alleen de beweging van het lichaam. Energie-effecten, de reactie op een treffer en de camera worden apart in Unreal gemaakt. (keuze van Jonas, 17 dec 2026)

## Wat Kimodo doet en wat Unreal doet

Jonas legde op 17 dec 2026 vast wat hij belangrijk vindt voor de combat. De zeven principes staan in de [projectomschrijving](../projectomschrijving.md#principes-voor-beweging-en-gevoel-jonas-17-dec-2026). Kimodo levert daarin de bewegingen van het lichaam; de rest gebeurt in Unreal.

| Onderdeel | Waar het gemaakt wordt |
|---|---|
| De beweging van het lichaam: aanval, ontwijking, gang, houding | Kimodo, daarna bijknippen en waar nodig bijwerken |
| Energie-effecten: de handstraal, de flits, de schokgolf | Niagara, gestart door een notify in de montage |
| De reactie op een treffer: wanneer, in welke richting, met hoeveel knockback en hitstop | Het combatsysteem in Unreal. De animatie van een wankelende of vallende vijand is een lichaamsbeweging en mag uit Kimodo komen; R1 tot R3 in het testplan meten of dat bruikbaar is |
| De camera, ook het inzoomen bij een finisher | Unreal |
| Het hoofd dat naar de volgende tegenstander kijkt | Een kijkrichting op hoofd en nek in het spel zelf. Kimodo weet niet waar een tegenstander staat |
| De afstand tot het doelwit, ook de 30 cm van een handstraal | Motion Warping en het raakvenster |

Wat de principes veranderen aan een prompt en aan wat we meten:

| Principe | In de prompt | In de meting |
|---|---|---|
| Geen terugkeer naar idle tussen aanvallen | Laat een slag in een combo eindigen op de doorzwaai. Een eindhouding ("and returns to a fighting stance") mag in de zin staan als dat een betere slag geeft, maar het bereik dat je uitknipt stopt voor de terugkeer. Twee slagen na elkaar vraag je met twee beschrijvingen en een sleutel ertussen (P11) | Het bereik eindigt op de doorzwaai. Het stuk terug naar de houding wordt een eigen einde dat alleen zonder vervolg speelt |
| De heupen initiëren krachtige aanvallen | "turning their whole body to the left", "twisting their whole body" | `hips_lead_s`: het moment waarop de heupen het snelst draaien, tegenover de piek van de hand. Positief betekent dat de heupen eerst gaan |
| Ontwijkingen gaan over in tegenaanvallen | Ontwijking en aanval in één zin met "and then", of als twee beschrijvingen (P12) | De volgorde klopt, en het personage staat tussen de twee niet stil in zijn rusthouding |
| Atletisch, met korte mechanische versnellingen | Bijwoorden als "quickly", "abruptly" en "suddenly". "Robot" en "mechanical" kent de data alleen als dans ("robot dance") | `strike_snap`: de pieksnelheid van de hand gedeeld door haar gemiddelde. De versnelling zelf kan ook in de montage, met een hogere afspeelsnelheid op de slag |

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

Vechtwoorden die in de openbare set voorkomen: punch, hook punch, straight jab, kick, dodge, shadowboxing, swing, strike, thrusts their arm forward. "Uppercut" komt er niet in voor en "sword" twee keer. De openbare set bevat weinig gevechten (64 rijen met "punch" op 142 000). Het model in de plugin kreeg er meer, maar welke woorden daar werken, weten we pas na het testplan.

Sommige woorden betekenen in de data iets anders dan je bedoelt. "Duck" is er de duck walk uit een dans, dus schrijf "drops into a crouching stance" als je bukken bedoelt. "Lunge" is de fitnessoefening ("performs a forward lunge with their right foot"), wat bruikbaar is voor een lage uitval. "Block" vonden we alleen in de zin van geluid buiten houden; beschrijf een blok daarom als beweging: "raises their left forearm in front of their face". "Slide" is een danspas ("slides to their right twice") en "push" is een voorwerp wegduwen of opdrukken. "Dive", "somersault" en "shove" komen niet voor. Zoek een woord eerst op in de [annotaties](https://huggingface.co/datasets/nvidia/SEED-Timeline-Annotations) voor je erop bouwt.

Woorden voor acrobatiek en reacties die wel voorkomen: "jumps backward", "does a back flip", "performs a forward flip", "leaps forward", "rolls on the ground to their side and then stands back up", "a kneeling person gets up", "spins their body to avoid bumping" en, voor iemand die weggeslagen wordt, "jumps in the air, spins, and falls down".

## Wat tekst niet kan

| Je wil | Tekst alleen geeft | Gebruik |
|---|---|---|
| Een uitval naar het doelwit | Een stoot ter plaatse: 3 tot 4 cm vooruit (gemeten). Met "walks forward and throws a punch" 51 cm, maar een slappe stoot die opzij drijft (gemeten) | De verplaatsing in het script (`apply_root_motion` in `kimodo_aanval.py`), en Motion Warping in het spel |
| De hand op een exact punt | Niets betrouwbaars | Een eindeffector op de hand. Dat haalt de cijfers maar remt de slag af: 178 cm/s tegen 440 zonder sleutels (gemeten) |
| Een vaste afstand, hoek of duur | Het model kent geen getallen | Een pad met een snelheid, target transforms, de lengte van de sectie |
| Opzij of achteruit lopen | Bijna geen verplaatsing, of een draai naar de looprichting (gemeten door Epic) | Een recht pad met `Direction` op `Left`, `Right` of `Backward` |
| Twee acties in een vaste volgorde | Volgens Epic geen vaste volgorde binnen één segment; volgens NVIDIA begrijpt het model "then". Te toetsen | Twee beschrijvingen met een sleutel ertussen (`set_anim_description_keys`), elk minstens 3 seconden |
| Een voorwerp, een wapen of een tegenstander | Het model ziet ze niet | Beschrijf de beweging van het lichaam: "swings their right arm down in front of them" |
| Vliegen, stralen, een robot | Het model maakt alleen geloofwaardige beweging van een mens | VFX, of de animatie zelf bijwerken |
| De snelheid van een game-animatie | Een stoot van 440 cm/s; de templateslag haalt 1341 (gemeten) | Bijknippen, sneller afspelen, bijwerken in Cascadeur. Of andere woorden het verschil verkleinen, is te toetsen |
| Vingers | De hand blijft open of half gesloten | Een eigen handpose bovenop de animatie |

## Instellingen

Je zet ze met `scripting.set_pose_generator_properties(section, json_text)`. De waarden onder `Override` gelden alleen met `"QualityMode": "Override"` in dezelfde aanroep.

| Instelling | Standaard | Wanneer je eraan komt |
|---|---|---|
| `QualityLevel` | `Medium` (50 stappen) | `Low` (20 stappen, zonder guidance en zonder nabewerking) voor een snelle blik, `High` (100 stappen) voor het eindresultaat |
| `DiffusionSteps` | 50 | Meer stappen kosten evenredig meer tijd. NVIDIA noemt 100 tot 200 voor de beste kwaliteit; de plugin gaat tot 100 |
| `bEnableCfg` | aan | Laat aan als je zinnen vergelijkt. Zonder guidance weegt de tekst nauwelijks, en dan zegt de proef niets over de zin. Het script heeft daarvoor de zoekkwaliteit `LowCfg`: 20 stappen met guidance |
| `CfgTextWeight` | 2,0 (0 tot 5) | Hoger als de beweging de zin niet volgt. Probeer 3 tot 4. Of dat een stoot ook feller maakt, is te toetsen |
| `CfgConstraintWeight` | 2,0 (0 tot 5) | Hoger om sleutels en pad strakker te volgen. Lager (1,0) op een snel pad waar het personage glijdt (gemeten door Epic) |
| `bPostProcessing` | aan | Aan laten zodra er sleutels zijn of de voeten moeten kloppen |
| `RootMargin` | 0,04 m | 0 als de root exact op een sleutel moet staan |
| `RandomSeed` | 777 | Dezelfde seed en instellingen geven bijna dezelfde animatie. Pas hem aan als tweede poging, één stap per keer |
| `NumVariations` | 1 (tot 8) | Meer versies in één generatie, als je wil kiezen op uitstraling. Het kost tijd en videogeheugen. Gebruik het niet om een gemiste eis op te lossen: herstel dan eerst de invoer |
| Lengte van de sectie | | Epic raadt minstens 3 seconden per segment aan en nooit minder dan 1. De trainingsstukken duren doorgaans rond de 2 seconden. Of een kortere sectie een aanval feller maakt, is te toetsen |

Grenzen: hoogstens 20 sleutels per kanaal per segment, een segment langer dan 10 seconden wordt in stukken geknipt, en één generatie geeft hoogstens 4096 modelbeelden terug.

## Werkwijze

1. Kijk eerst in [`fab-catalogus.md`](../fab-catalogus.md) of een pack de beweging al heeft. Genereren is voor wat ontbreekt.
2. Beschrijf de beweging voor jezelf in drie delen: beginhouding, actie, eindhouding. Voor een beweging uit een video noteer je alleen wat het lichaam doet.
3. Schrijf drie tot vijf zinnen volgens de vorm hierboven. Varieer één ding per zin, zodat je weet wat het verschil maakt.
4. Genereer elke zin op `LowCfg` met dezelfde seed en dezelfde duur.
5. Meet elke generatie. Kijken alleen volstaat niet: de proef toonde dat een animatie die er goed uitziet, de eisen kan missen.
6. Maak de beste zin op `High` en meet opnieuw.
7. Zet het recept (zin, seed, duur, kwaliteit, bereik) in het script. Het script is de bron, de asset het resultaat.
8. Schrijf de zin en zijn cijfers in de tabel [Gemeten prompts](#gemeten-prompts), ook als hij slecht scoorde.

Wat je meet, hangt af van het soort beweging:

| Soort | Maat | Richtwaarde |
|---|---|---|
| Aanval | Pieksnelheid van de slaande hand vooruit (`hand_stats`) | Zo hoog mogelijk. De beste tot nu toe is 440 cm/s, de templateslag 1341 |
| Aanval | Tijd van de eerste frame tot de piek | Kort. In de proef stond het personage tot 0,3 s stil met de handen bij de kin |
| Aanval | Bekkenhoogte in de eerste en de laatste frame tegenover `MM_Idle` | Binnen 10 cm |
| Aanval | Lengte na bijknippen | 0,8 tot 1,6 s |
| Reactie of val | Hoogte van het bekken aan het einde, en de richting van de verplaatsing | Past bij de kant van de slag |
| Lopen | `travel_distance`, `step_count` en de waarschuwing `AnimGenOffline.PossibleGlide` uit de samenvatting | Stappen passen bij de afstand, geen glijden |

De volledige eisen voor een aanval staan in de [spec van de proef](../specs/kimodo-proef.md) en het script `Tools/EditorScripts/kimodo_aanval.py` meet ze.

## Zinnen per soort beweging

Eigen zinnen in de stijl van de trainingsdata. Alleen de eerste is gemeten.

| Voor | Zin | Stand |
|---|---|---|
| Linkse stoot (in de combo) | A person punches hard with the left fist. | Gemeten: 440 cm/s, passieve aanzet |
| Linkse stoot, feller | A person in a fighting stance quickly throws a straight punch with their left arm and returns to a fighting stance. | Te toetsen |
| Rechtse hoek | A person in a fighting stance aggressively throws a hook punch with their right arm, twisting their whole body to the left. | Te toetsen |
| Openingsaanval van ver | A person runs forward, jumps and quickly delivers a punch with their right arm in the air. | Te toetsen |
| Trap | A person in a fighting stance quickly kicks forward with their right leg and stands in a fighting stance again. | Te toetsen |
| Ontwijken | A person standing in a combat stance quickly dodges backward and stands in a combat stance again. | Te toetsen |
| Geraakt worden | A person gets hit on the right shoulder and staggers back. | Te toetsen |
| Neervallen | A person standing upright suddenly collapses backward and lands on their back. | Te toetsen |
| Opstaan | A person lying flat on the ground slowly stands up. | Te toetsen |
| Gang op level 1 | An injured person slowly walks forward with a limp, dragging their right leg. | Te toetsen |
| Gang op level 1, zwaarder | A tired person walks forward unsteadily with an uneven gait at a slow pace. | Te toetsen |
| Gevechtshouding | A person stands in a fighting stance, shifting their weight from one foot to the other. | Te toetsen |

Reacties, vallen en de gebroken gang zijn de beste kandidaten: daar klopt het realisme van een opname. Dat was ook het advies na de proef.

## Testgevallen uit de vechtreferentie

De bewegingen uit Jonas' [vechtreferentie](vechtreferentie-iron-man.md), vertaald naar wat één menselijk lichaam doet. Ze zijn nog niet gegenereerd.

| Nr | Beweging (tijd in de video) | Zin | Maat |
|---|---|---|---|
| V1 | Rechtse hoek die doordraait (2:56) | A person in a fighting stance steps forward and aggressively throws a hook punch with their right arm, turning their whole body to the left. | Pieksnelheid van de rechterhand, draai van het bekken in graden |
| V2 | Bukken onder een aanval (2:44) | A person in a fighting stance quickly drops into a crouching stance and then stands back up. | Laagste bekkenhoogte, tijd tot het laagste punt |
| V3 | Opspringen en neerkomen met een slag (2:44 tot 2:45) | A person in a crouching stance jumps straight up and lands in a forward lunge, swinging their right arm downward. | Hoogste bekkenhoogte, pieksnelheid van de hand omlaag |
| V4 | Armzwaai opzij uit een lage uitval (2:45) | A person in a forward lunge quickly swings their right arm out to the right side. | Pieksnelheid van de hand opzij, bekkenhoogte blijft laag |
| V5 | Blok met de onderarm (2:47) | A person quickly raises their left forearm in front of their face and staggers back. | Hoogte van de linkerhand, verplaatsing achteruit |
| V6 | Laag wegdraaien (2:48) | A person in a crouching stance quickly spins over their left shoulder and stands up in a fighting stance. | Draai van het bekken, verplaatsing opzij |
| V7 | Handstraal: arm strekken met terugslag (2:40) | A person in a wide stance aggressively thrusts their right arm forward with an open palm and holds it there. | Pieksnelheid van de hand, hoe lang de arm gestrekt blijft |
| V8 | Volle draai met gespreide armen (2:59 tot 3:01) | A person raises their arms out to the sides and quickly spins around in a circular motion. | Draai van het bekken (360 graden), hoogte van beide handen |
| V9 | Zware slag van boven, War Machine (2:55) | A person raises their right arm overhead and forcefully swings it down in front of them. | Pieksnelheid van de hand omlaag |

V3 en V6 vragen twee gedragingen in één zin. Als de volgorde niet klopt, worden het twee beschrijvingen met een sleutel ertussen.

## Testgevallen uit de handstraal-referentie

De aanvallen uit Jonas' [referentie voor handstralen](vechtreferentie-handstralen.md), vertaald naar wat één lichaam doet. De straal en de vijand staan niet in de zin: dat zijn VFX en Motion Warping. Ze zijn nog niet gegenereerd.

| Nr | Beweging | Zin | Maat |
|---|---|---|---|
| H1 | Repulsor Gut Strike | A person in a fighting stance steps forward and aggressively thrusts their right arm forward with an open palm, then quickly pulls it back. | Pieksnelheid van de rechterhand, hoogte van de hand bij de verste reik, tijd van aanzet tot piek |
| H2 | A, Rotational Blast | A person quickly crouches, then steps into a forward lunge and thrusts their right arm forward, turning their whole body to the left. | Laagste bekkenhoogte, draai van de heupen, pieksnelheid van de hand |
| H3 | B, Rising Repulsor | A person quickly drops into a crouching stance and then rises, thrusting their right arm upward in front of them. | Laagste bekkenhoogte, hoogste stand van de hand |
| H4 | C, Spinning Repulsor | A person quickly spins over their left shoulder and ends in a wide stance, thrusting their right arm out to the right side. | Draai van de heupen, reik van de hand opzij |
| H5 | D, Double Palm Overload | A person steps into a forward lunge and forcefully thrusts both arms forward with open palms. | Pieksnelheid van beide handen, bekkenhoogte, afstand vooruit |
| H6 | 01, Slide Launcher | A person runs forward, drops to their knees and then thrusts their right arm upward. | Laagste bekkenhoogte, afstand vooruit, hoogste stand van de hand |
| H7 | 02, Aerial Corkscrew | A person runs forward, jumps in the air, spins, and lands in a crouching stance. | Hoogste bekkenhoogte, draai van de heupen |
| H8 | 03, Phantom Counter | A person quickly spins their body to avoid a hit and then thrusts their right arm out to the right side. | Draai van de heupen, reik van de hand opzij |
| H9 | 04, Rising Shockwave | A person crouches down with one hand on the ground and then quickly stands up, thrusting their right arm upward. | Laagste stand van de hand en het bekken, hoogste stand van de hand |
| H10 | 05, Repulsor Reversal | A person crosses their arms in front of their chest, then quickly thrusts both arms out to the sides in a wide stance. | Reik van beide handen opzij |
| H11 | 06, Recoil Burst | A person quickly jumps backward while thrusting both arms forward and lands in a crouching stance. | Afstand achteruit, hoogste bekkenhoogte |
| R1 | Vijand na de Gut Strike | A person gets hit in the stomach, bends forward and staggers back. | Laagste stand van het hoofd, afstand achteruit |
| R2 | Vijand die weggeslagen wordt | A person in a fighting stance jumps in the air, spins, and falls down. | Hoogste bekkenhoogte, eindhoogte van het bekken |
| R3 | Vijand na een zware finisher | A person gets hit hard, stumbles backward and falls on their back. | Afstand achteruit, eindhoogte van het bekken |

De duik van 02 en het glijden van 01 staan er niet in, want die woorden kent de data niet. De zin vraagt het dichtste dat wel voorkomt.

## Testplan

Elke proef verandert één ding tegenover de zin die nu in de combo staat. De maat is de pieksnelheid van de linkerhand, tenzij anders vermeld. Alles op `LowCfg`, seed 777, 3 seconden.

| Nr | Vraag | Proef |
|---|---|---|
| P0 | Is de meting herhaalbaar? | De huidige zin twee keer genereren |
| P1 | Helpt een begin- en eindhouding? | De huidige zin tegenover "A person in a fighting stance quickly throws a straight punch with their left arm and returns to a fighting stance." |
| P2 | Welk woord geeft snelheid? | Dezelfde zin met quickly, swiftly, aggressively, ruthlessly, abruptly en zonder bijwoord |
| P3 | Helpt een boos onderwerp? | "A person" tegenover "An angry person" |
| P4 | Helpt meer gewicht op de tekst? | `CfgTextWeight` 2,0, 3,5 en 5,0 op de beste zin |
| P5 | Helpt een kortere sectie? | 2, 3 en 4 seconden. Ook de tijd tot de piek meten |
| P6 | Volgt het model "and then"? | "steps forward and then throws" in één segment tegenover twee beschrijvingen. Maat: afstand vooruit en de volgorde |
| P7 | Hoeveel verschilt een andere seed? | Acht versies van de beste zin (`NumVariations` 8). Is de spreiding groter dan het verschil tussen zinnen, dan loont kiezen uit versies meer dan sleutelen aan de zin |
| P8 | Klopt het advies over reacties? | De zinnen voor geraakt worden, neervallen en de gang op level 1 |
| P9 | De vechtreferentie | V1 tot V9 |
| P10 | De handstraal-referentie | H1 tot H11 en R1 tot R3 |
| P11 | Lukken twee slagen zonder terugkeer naar de houding? | "throws a straight punch with their left arm and then a hook punch with their right arm" in één zin, tegenover twee beschrijvingen met een sleutel op 1,5 s |
| P12 | Gaat een ontwijking over in een tegenaanval? | "quickly dodges to the left and then throws a hook punch" in één zin, tegenover twee beschrijvingen met een sleutel op 2 s |

Dat zijn 55 generaties, samen 62 versies. Bij elke generatie meet het script ook `hips_lead_s` en `strike_snap`. De gevallen staan in `Tools/EditorScripts/kimodo_promptstudie_gevallen.json` en `Tools/EditorScripts/kimodo_promptstudie.py` draait en meet ze. Op lage kwaliteit duurt er één enkele seconden, plus 11 seconden per nieuwe zin op de laptop.

## Gemeten prompts

| Datum | Zin | Instellingen | Resultaat |
|---|---|---|---|
| 16 dec 2026 | A person walks forward. | 3 s, Low | 311 cm vooruit in 6 stappen, geen waarschuwingen |
| 16 dec 2026 | Een zin over een stoot, zonder sleutels | 3 s | Stoot ter plaatse, 3 tot 4 cm vooruit |
| 16 dec 2026 | "Walks forward and throws a punch" | 3 s | 51 cm vooruit, slappe stoot die opzij drijft |
| 16 dec 2026 | A person steps forward and throws a straight punch with the left hand. | 3 s, High, seed 777, target transforms en een eindeffector op de linkerhand | Haalt alle eisen, oogt als reiken met open hand, 178 cm/s |
| 16 dec 2026 | A person punches hard with the left fist. | 3 s, High, seed 777, geen sleutels, 90 cm vooruit door het script | Bewaard als `AS_Attack_Kimodo_01`. 440 cm/s, bekken 5 tot 7 cm laag, tot 0,3 s passief |

## Bronnen

- NVIDIA, documentatie van Kimodo: [beperkingen en tips](https://research.nvidia.com/labs/sil/projects/kimodo/docs/key_concepts/limitations.html) en [instellingen](https://research.nvidia.com/labs/sil/projects/kimodo/docs/user_guide/configuration.html)
- NVIDIA, [technisch rapport](https://research.nvidia.com/labs/sil/projects/kimodo/assets/kimodo_tech_report.pdf) (arXiv 2603.15546)
- [Het model op Hugging Face](https://huggingface.co/nvidia/Kimodo-SOMA-RP-v1.1) en de [trainingsannotaties](https://huggingface.co/datasets/nvidia/SEED-Timeline-Annotations)
- [De code en de voorbeelden van de demo](https://github.com/nv-tlabs/kimodo)
- Epic, de gidsen in de engine: `Engine/Plugins/Experimental/Animation/Kimodo/Content/Python/kimodo_toolset/KimodoPythonGuide.md` en `Engine/Plugins/Experimental/Animation/AnimGenOffline/Content/Python/animgenoffline_toolset/AnimGenOfflinePythonGuide.md`
- Onze proef: [`specs/kimodo-proef.md`](../specs/kimodo-proef.md) en `Tools/EditorScripts/kimodo_aanval.py`
