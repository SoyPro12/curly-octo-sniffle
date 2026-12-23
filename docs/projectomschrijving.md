# Projectomschrijving – Robot Roguelite (werktitel)

> Bron van waarheid voor wat de game is en hoe ze gebouwd wordt. Opgesteld door Jonas op 14 dec 2026.
> Wijzigt het concept, pas dan eerst dit document aan.

Architectuurschets, met wat gebouwd is en wat per fase gepland is (bijgewerkt na fase 4, 23 dec 2026): [`docs/diagrammen/architectuur.html`](diagrammen/architectuur.html) (open in een browser).

## Concept

Een third-person roguelite actiegame in Unreal Engine 5 waarin de speler golven vijanden verslaat met freeflow combat in de stijl van de Batman Arkham-games en de oude Assassin's Creed-games (1, 2, 3 en Black Flag). Elke gewonnen arena opent een portaal naar het volgende level; sterven hoort bij het spel.

Het hart van de game is het hoofdpersonage: een half kapotte mens die met elke upgrade meer robot wordt. Op level 1 is hij traag en gebroken, op level 10 is hij praktisch een volledige cyborg. De progressie is dus niet alleen zichtbaar in cijfers, maar ook in het uiterlijk en de manier van bewegen van het personage.

## Kernpijlers

- **Freeflow combat**: vloeiend, ritmisch gevecht tegen groepen vijanden, met aanvallen, counters, ontwijken en takedowns zoals in Batman Arkham en Assassin's Creed.
- **Zichtbare progressie**: het robotpersonage verandert per level in uiterlijk, animaties en kracht.
- **Roguelite-loop**: korte runs met waves, upgrades tijdens de run, sterven en opnieuw beginnen.
- **Speelbare variatie**: meerdere klassen met elk een eigen moveset, plus speciale abilities.
- **Performance eerst**: compacte arena's met baked lighting, zodat de game vlot draait met veel vijanden tegelijk.

## Hoofdpersonage: de robotmens

Het belangrijkste personage-idee van de game. De speler start als een bijna volledig mens met een traag, gebroken robotlichaam en verdient met level-upgrades nieuwe robotonderdelen. Op level 10 is hij praktisch een volledige cyborg.

### Hoe de progressie zichtbaar wordt

- **Uiterlijk**: het personage bestaat uit modulaire onderdelen (armen, benen, torso, hoofd). Elke upgrade (weapon) vervangt een menselijk of kapot onderdeel door een robotonderdeel. Upgrades kunnen ook verbeteringen zijn aan een robotonderdeel.
- **Beweging**: op lage levels mank, haperend en traag; op hoge levels strak, snel en mechanisch. Dit gebeurt door per niveau een andere animatieset te laden.
- **Kracht**: nieuwe onderdelen geven nieuwe aanvallen, snellere combo's of sterkere takedowns.

### Voorstel voor de opbouw per level

Alleen level 1 en 10 liggen vast.

| Level | Toestand | Beweging | Voorbeeld van upgrade |
|---|---|---|---|
| 1 | Bijna volledig mens, gebroken robotdelen | Traag, mank, haperend | Geen |
| 2–3 | Eerste werkende robotarm of -been | Iets vlotter, nog stroef | Sterkere slag of snellere dodge |
| 4–6 | Helft robot | Normale snelheid, mechanische accenten | Nieuwe combo-finishers, langere warp-afstand |
| 7–9 | Grotendeels robot | Snel en vloeiend | Krachtige takedowns, speciale aanvallen |
| 10 | Praktisch volledige cyborg | Strak, snel en precies | Volledige moveset en sterkste abilities |

### Uiterlijk en stijl (ontwerpkeuze, 15 dec 2026)

Jonas haalt de inspiratie uit gepantserde superhelden zoals Iron Man, maar het ontwerp is eigen. Er komen geen Marvel-assets en geen look-alikes in de game, want dat is beschermd materiaal.

- **Van wrak naar pak**: op level 1 een gebroken mens met ruwe, zelf aan elkaar gelaste platen en losse kabels. Op level 10 een strak, gesloten pak.
- **Eigen energiekern** als herkenningspunt, bijvoorbeeld in de rug of als zeshoek in de borst. Geen ronde borstlamp.
- **Handstralen** als ability op een schouderknop, met energie-effecten uit Mixed Magic of Mega Magic VFX (Fab-bibliotheek).
- **Stuwraketten in de voeten** voor dash en salto op hogere levels, met Rocket Thruster Exhaust FX (Fab-bibliotheek).
- **Eigen kleurenpalet**, dus geen rood met goud.

Voor beweging en ritme gaf Jonas op 17 dec 2026 een video met de vechtscènes van Iron Man op, met het gevecht rug aan rug uit Iron Man 2 (2:37 tot 3:02) als favoriet. De bewegingen staan beschreven in [`referenties/vechtreferentie-iron-man.md`](referenties/vechtreferentie-iron-man.md), met wat we ervan nemen per fase. Ook hier geldt: de beweging is inspiratie, het ontwerp blijft eigen.

Voor de handstralen gaf Jonas dezelfde dag eigen referentiemateriaal: een stoot naar de buik die overgaat in een straal van dichtbij (met timing, 0,8 seconden), vier finishers en zes concepten waarin de stralen deel zijn van de beweging. De hand raakt de vijand niet; ze vuurt op ongeveer 30 cm. Alles staat in [`referenties/vechtreferentie-handstralen.md`](referenties/vechtreferentie-handstralen.md), met wat we ervan nemen per fase.

### Basisversie voor de volgende upgrade: Robotbeen B (ontwerpkeuze, 17 dec 2026)

Jonas koos op 17 dec 2026 een vaste basisversie van het personage. De volgende upgrade bouwt hierop verder:

| Onderdeel | Toestand |
|---|---|
| Robotarmen | Beide op level 3 |
| Linkerbeen | Level 1: het eerste mechanische onderbeen (variant B) |
| Rechterbeen | Menselijk, met ondersteuning |
| Torso | Zichtbare implantaten aan voor- en achterkant |
| Kleding | Gescheurd onderhemd en kort schort, zonder bretellen |

De zeven aanzichten staan in [`referenties/game-references/Robotarm-L01/AssetHub-Been-B/`](referenties/game-references/Robotarm-L01/AssetHub-Been-B/), de vergelijking van de drie beenontwerpen in [`Linkerbeen-LV01.png`](referenties/game-references/Robotarm-L01/Linkerbeen-LV01.png). Gevolg voor het ontwerp (afgeleid, nog te bevestigen): elk onderdeel (elke arm, elk been, de torso) krijgt een eigen upgradeniveau, los van het levelnummer van de run. Het 3D-model in `LV01-UE` is nog de eerdere level 1-versie en moet voor deze basis opnieuw gemaakt worden.

### Volgende upgrade: Beide Benen (ontwerpkeuze, 17 dec 2026)

De stap na Robotbeen B. Ook het rechterbeen wordt een robotbeen, zodat beide benen mechanisch zijn (allebei level 1). Armen, torso en kleding blijven zoals bij Robotbeen B.

| Levert op | |
|---|---|
| Snelheid | Het personage beweegt sneller |
| Betere dodge | Ontwijken bestond al, maar wordt beter (zie hieronder) |
| Kick | Trappen als aanval |

Wat de onderdelen opleveren (Jonas, 17 dec 2026): **armupgrades** verhogen vooral de schade, **beenupgrades** geven snelheid, een betere dodge en de kick.

De zeven aanzichten staan in [`referenties/game-references/Robotarm-L01/AssetHub-BeideBenen/`](referenties/game-references/Robotarm-L01/AssetHub-BeideBenen/). 

**De dodge groeit mee met de benen (Jonas, 18 dec 2026).** Ontwijken kan vanaf het begin (A, 2x tikken), maar de dodge wordt beter met de benen: het slechtst zonder robotbenen, beter met één robotbeen, beter met twee, en daarna beter met elke beenupgrade. Beide Benen maakt de dodge dus niet beschikbaar, maar beter.

Een kant-en-klaar gepantserd personage zit niet in de Fab-bibliotheek. De modulaire onderdelen worden gemaakt of gekocht; de materialen van Sci-fi Mech dienen als voorbeeld.

### Het level 1-model in Unreal (17 dec 2026)

*Vervangen door het Tripo-basismodel van 18 dec (zie hieronder); de aanpak blijft dezelfde.*

Het eerdere level 1-model uit `LV01-UE` (Tripo en Blender, 180 cm, 87 botten met de namen van de UE5-mannequin, 12 gezichts- en 2 mechanische morphs) staat in het project als `BP_Level1Character` en is nu de speler in de GameMode van de template. Het is nog niet Robotbeen B, maar de pijplijn is dezelfde voor elk volgend model.

- **Hoe het werkt**: de mannequin van de template blijft onzichtbaar animeren, met de montages, root motion, Motion Warping en raakvensters zoals voorheen. Het nieuwe model hangt eraan en neemt elke frame zijn pose over via een IK Retargeter (`Retarget Pose From Mesh`). De combatcode merkt niets van het nieuwe uiterlijk; een model per robotniveau wordt later een andere mesh op dezelfde plek.
- **Opbouw met scripts**: `Tools/Blender/lv01_ue_export.py` maakt uit de `.blend` een FBX die Unreal goed leest, `Tools/EditorScripts/level1_personage.py` importeert die en bouwt materiaal, IK-rigs, retargeter, Animation Blueprint en personage. Beide zijn herhaalbaar.
- **Gevonden en opgelost**: de FBX uit het pakket had schaal 180 op het rootbot (het model werd 100 keer te groot) en keek 90 graden opzij, waardoor elke draai van de mannequin rond de verkeerde as op het model kwam. Het mastermateriaal compileerde niet en viel in het spel terug op het grijze rastermateriaal. Alle drie hebben nu een test.
- **Tests**: `RobotRoguelite.Character.Level1.*` controleert dat het model de mannequin volgt (hoogte, kijkrichting, richting van de handen tijdens een slag), zijn eigen materiaal draagt, en dat combo, opener en stickkeuze op dit personage werken. `Level1.Screenshots` rendert negen houdingen naast de mannequin naar `Saved/Screenshots/Level1` wanneer de test met een renderer draait.
- **Bekende problemen**: het schort en de kabels zijn deels aan de armen en benen gewogen en rekken uit bij brede bewegingen (een opgeheven arm trekt een doek mee). De gezichtsmorphs zijn grof omdat het gezicht van de lo-versie blokkerig is. De physics asset is automatisch gemaakt en niet nagekeken; het model botst nergens mee. De hi-versie (1,7 miljoen driehoeken) is alleen in Blender bekeken: geschikt voor close-ups, te zwaar voor de laptop als speler, en heeft dezelfde export nodig.

### Het Tripo-basismodel als speler (18 dec 2026)

`LV01-Tripo-Base-Rig.fbx` (Tripo Studio, 18 dec) vervangt het model van 17 dec als speler. Tripo zette het zelf op het skelet van de UE5-mannequin: 87 botten met dezelfde namen, één mesh (39.342 vertices) met één materiaal en vier ingebedde textures van 4K (basecolor, normal, roughness, metallic). Gezichtsmorphs heeft het niet.

- **Zelfde pijplijn, nu vanaf een FBX**: `Tools/Blender/lv01_ue_export.py` leest de FBX van Tripo (`-- <uitvoer.fbx> <bron.fbx>`), maakt het model 180 cm, laat het langs +Y kijken en schrijft de textures als losse bestanden. De uitvoer staat in `Game references/LV01-Tripo-Base-Rig/`. `Tools/EditorScripts/level1_personage.py` bouwt daaruit `SK_LV01`, `MI_LV01`, de IK-rigs, de retargeter, `ABP_LV01_Volger` en `BP_Level1Character`, en ruimt de assets van het vorige model (`SK_LV01_lo` en co.) op.
- **Dezelfde fouten als bij het vorige pakket**: rechtstreeks uit Tripo is het model 1 m hoog, krijgt het rootbot in Unreal schaal 100 en een draai, en kijkt het langs +X. De Blender-stap lost alle drie op.
- **Beweging en aanvallen**: de onzichtbare mannequin (Manny, de mannelijke; de template gebruikte Quinn) speelt de GASP-locomotion met Motion Matching (`ABP_PlayerMotionMatching`) en de aanvalsmontages met Motion Warping; het model volgt via `Retarget Pose From Mesh`. Er veranderde niets aan de combat of de locomotion.
- **Normal map**: Tripo schrijft hem in OpenGL-conventie (groen omhoog); de import draait het groene kanaal om naar die van Unreal (DirectX).
- **Open**: de physics asset is automatisch gemaakt en niet nagekeken. Hoe het model er in beweging uitziet (kleding en kabels die meerekken, voeten op de vloer) moet Jonas nog bekijken in de editor.

## Klassen

Naast de robotmens komen er meerdere klassen, elk met een eigen moveset bovenop hetzelfde freeflow-combatsysteem. De lijst ligt nog niet vast.

| Klasse | Speelstijl | Kenmerken |
|---|---|---|
| Robotmens | Melee, progressie via robotonderdelen | Hoofdpersonage; wordt per level meer cyborg |
| Ninja | Snel en wendbaar | Snelle combo's, lange warps tussen vijanden |
| Ridder | Zwaar en krachtig | Tragere maar harde slagen, wapen en schild |
| Magiër / oude koning | Magie | Oude koning met magie, in de geest van oude Viserys uit House of the Dragon |
| Gunslinger | Enkel vuurwapens | X = lichte aanval, Y = zware aanval (headshot); upgrade: herlaad 1 kogel bij een dodge |

De gunslinger wijkt het meest af: hij is nog steeds "melee", maar zijn aanvallen zijn grotendeels met pistolen. Er komt dus geen mikken aan te pas: hij richt zijn wapens automatisch met de aanvalsknoppen. Zijn zwakte is melee van dichtbij.

**De gunslinger speelt als het dronken zwaard (Jonas, 19 dec 2026).** Hij werkt zoals The Fanatic's Broken Blade in Phantom Blade Zero: de mechaniek van melee, maar de slagen komen aan op afstand. De stick kiest het doelwit en de combo loopt met hetzelfde ritme en combovenster als bij de andere klassen, maar hij warpt niet naar de vijand. Elke aanval is een schot, gespeeld als een slag met het hele lichaam, en de schade neemt af boven middelafstand. Waar het zwaard drinkt om tipsy te worden, moet de gunslinger herladen (Jonas, 19 dec 2026): pas met kogels vecht hij op afstand, leeg rest hem een kolfslag of trap. Daarbovenop komen een overdrive met automatisch ontwijken (zoals dronken) en een kogelstorm die het magazijn leegt (zoals de salvo), dus de hele cyclus (Jonas, 19 dec 2026). Ontwerp: [`specs/fase-9-gunslinger.md`](specs/fase-9-gunslinger.md).

## Combatsysteem: freeflow

De combat volgt volledig het freeflow-model van Batman Arkham en de oude Assassin's Creed-games: de speler vecht tegen een groep vijanden tegelijk en springt vloeiend van doelwit naar doelwit, met knoppen voor aanvallen en één voor counters. Het ritme en de timing zijn belangrijker dan ingewikkelde combo-inputs.

### Kernmechanieken

- **Aanvallen met doelselectie**: bij elke aanval bepaalt de richting van de stick (ten opzichte van de camera) welk doelwit gekozen wordt. Elke vijand in de buurt krijgt een score op basis van hoek en afstand; de beste wordt aangevallen.
- **Warpen naar het doelwit**: het personage overbrugt de afstand naar het gekozen doelwit met de aanvalsanimatie zelf (Motion Warping), zodat elke slag raak voelt, ook als de vijand een paar meter verder staat.
- **Counters**: een vijand die gaat aanvallen, toont een waarschuwingsindicator boven zijn hoofd. Drukt de speler binnen het venster op counter, dan volgt een counteranimatie. Bij meerdere aanvallers tegelijk volgt een multi-counter. Blind op counter drukken krijgt een straf samen met de combo-teller (fase 5); een van de straffen is dat de speler dan gegarandeerd geraakt wordt (Jonas, 23 dec 2026).
- **Ontwijken**: een snelle dodge of salto over een vijand heen, om uit een omsingeling te komen of onblokkeerbare aanvallen te vermijden.
- **Stun**: een snelle actie die een vijand kort uitschakelt, nodig voor vijanden met schild of vijanden die je niet frontaal kan raken.
- **Combo-teller**: elke opeenvolgende treffer verhoogt de teller. Een geraakte slag of een miss reset hem.
- **Speciale moves**: bij een bepaalde combo-waarde komen speciale takedowns vrij die een vijand meteen uitschakelen.
- **Grondtakedowns**: een neergeslagen vijand kan definitief uitgeschakeld worden voor hij weer rechtstaat.
- **Launchers en luchtcombo's** (ontwerpkeuze, 17 dec 2026): sommige aanvallen gooien een vijand in de lucht, waarna de speler hem daar verder kan raken. De voorbeelden staan in [`referenties/vechtreferentie-handstralen.md`](referenties/vechtreferentie-handstralen.md). Hoe dit in het freeflow-systeem past, is een open vraag.
- **Hit-impact**: korte hitstop, knockback, camera-shake en geluid maken elke treffer voelbaar.

### Principes voor beweging en gevoel (Jonas, 17 dec 2026)

Deze zeven punten gelden voor elke fase. Wie een aanval, een ontwijking of een reactie bouwt of kiest, toetst ze eraan.

Boven alles staat vloeiendheid (Jonas, 17 dec 2026, na het spelen van fase 3): aanvallen, ontwijken en voetenwerk moeten natuurlijk in elkaar overlopen. Een draai naar een nieuw doelwit past bij de hoek (tot 360 graden) en de eerste aanval volgt er zonder naad uit. Hoe fase 3 dat aanpakt, staat in [`specs/fase-3-draaien.md`](specs/fase-3-draaien.md).

| Principe | Wat dat betekent voor de bouw |
|---|---|
| Geen terugkeer naar idle tussen opeenvolgende aanvallen | Een aanval eindigt op haar doorzwaai. Het combovenster opent daar, voor het personage terug naar zijn houding gaat. De terugkeer naar idle speelt alleen als er geen volgende aanval komt |
| Het hoofd draait alvast naar de volgende tegenstander | Hoofd en nek kijken tijdens de lopende aanval naar het volgende doelwit van de doelselectie. Dat gebeurt in het spel zelf, bovenop de animatie |
| De heupen initiëren krachtige aanvallen | In een zware aanval draaien de heupen voor de arm of het been versnelt. Een animatie waarin alleen de arm beweegt, is geen zware aanval |
| Ontwijkingen gaan rechtstreeks over in tegenaanvallen | Een ontwijking eindigt in een houding waaruit een aanval kan starten, en de counter start uit de ontwijking zonder idle ertussen |
| De handstralen vuren ongeveer 30 cm voor lichamelijk contact | De hand raakt de vijand niet. Motion Warping stopt verder van het doelwit en het raakvenster ligt voor de hand |
| De robot beweegt atletisch, met korte mechanische versnellingen | Snelle, korte versnellingen in de slag zelf, met rustiger stukken ertussen. Dit is het eindbeeld van de progressie: op level 1 is het personage nog traag en gebroken |
| De camera komt dichterbij tijdens bijzondere finishers | Alleen bij speciale takedowns en finishers, zodat het een beloning blijft |

De taakverdeling die Jonas daarbij koos: Kimodo (Guided Animation) maakt de bewegingen van het lichaam. De energie-effecten, de reacties op een treffer en de camerabewegingen worden apart in Unreal uitgewerkt. Hoe je een beweging voor Kimodo beschrijft, staat in [`referenties/kimodo-prompting.md`](referenties/kimodo-prompting.md).

De [promptstudie van 17 dec 2026](referenties/kimodo-promptstudie-2026-12-17.md) zei wat dat voor de bouw betekent. Twee slagen zonder idle ertussen komen uit één beschrijving van Kimodo. Een ontwijking en de counter worden twee animaties, die het combovenster in Unreal aan elkaar koppelt. De korte versnellingen komen uit de afspeelsnelheid in de montage, want geen woord maakt een slag uit Kimodo sneller.

Voor de effecten gaf Jonas op 17 dec 2026 een video op over stof en puin die vanuit een Blueprint en vanuit Sequencer gestart worden. Wat we ervan nemen, staat in [`referenties/effectreferentie-stof-en-puin.md`](referenties/effectreferentie-stof-en-puin.md): een treffer bestaat uit lagen (gloed, flits, inslag, schokgolf, stof, brokstukken) die elk op een notify in de montage starten en zichzelf opruimen. Het voorstel is om alle effecten van het gevecht in Niagara te maken en vooraf gesimuleerd stof (VDB) alleen te overwegen voor een zeldzame finisher, na een test op de laptop. Er is nog niets van gebouwd.

### Vijandgedrag dat het systeem leesbaar houdt

- **Aanvalsmanager met tokens**: slechts 1 à 2 vijanden mogen tegelijk aanvallen (3 of misschien meer op een hogere moeilijkheidsgraad). De rest cirkelt rond de speler en wacht op hun beurt. Standaard is het er één tot de multi-counter er is; daarna kunnen het er meer worden (Jonas, 23 dec 2026).
- **Vijandtypes die je aanpak veranderen**: bijvoorbeeld met schild (eerst stunnen), met mes (niet te counteren, wel te ontwijken), groot en zwaar (eerst verzwakken) of op afstand met een vuurwapen.
- **Duidelijke signalen**: elke aanval van een vijand is vooraf te zien, zodat de speler altijd kan reageren.

## Besturing

Voorstel voor een controller-indeling in Xbox-benaming, gebaseerd op de Batman Arkham-indeling. De freeflow-melee gebruikt weinig knoppen; de linkerstick bepaalt altijd het doelwit.

| Knop | Melee-klassen | Gunslinger |
|---|---|---|
| Linkerstick | Bewegen en doelwit kiezen | Bewegen en doelwit kiezen |
| X | Aanvallen | Lichte aanval |
| Y | Counter | Zware aanval (headshot) |
| B | Stun | Stun |
| A (2x tikken) | Ontwijken / over vijand springen | Ontwijken (met upgrade: herlaad 1 kogel) |
| Schouderknoppen | Abilities, zoals klonen | Abilities, zoals klonen |
| Y+B bij volle combo-teller | Speciale takedown | Speciale schot-takedown |

De gunslinger heeft geen aparte counterknop meer, omdat Y zijn zware aanval is. Voorstel (19 dec 2026): hij ontwijkt met A en de ontwijking gaat over in een tegenschot; in overdrive ontwijkt hij vanzelf. Zie [`specs/fase-9-gunslinger.md`](specs/fase-9-gunslinger.md).

### HUD (ontwerpkeuze, 23 dec 2026)

De HUD blijft minimaal en dynamisch (Jonas, 23 dec 2026). De speler kiest in de instellingen welke informatie hij te zien krijgt. Een vaste levensbalk komt er waarschijnlijk niet. Dynamisch lezen we voorlopig als: informatie verschijnt wanneer ze ertoe doet en verdwijnt daarna, zoals de waarschuwing boven een aanvallende vijand uit fase 4. Hoe de speler zijn levenspunten afleest en in welke fase de HUD en zijn instellingen komen, staat bij de [open vragen](#open-vragen).

## Speciale ability: klonen

De speler kan klonen van zichzelf maken, geïnspireerd op Dupli-Kate uit Invincible. Klonen vechten mee in de freeflow-combat en trekken de aandacht van vijanden.

- **Technisch**: een kloon is een kopie van het spelerspersonage, aangestuurd door AI in plaats van door de speler. Omdat de combatlogica in een herbruikbaar onderdeel zit (zie [Technische aanpak](#technische-aanpak-in-unreal-engine)), kan een kloon meteen aanvallen, counteren en ontwijken.
- **Balans**: een beperkt aantal klonen tegelijk, een cooldown en een beperkte levensduur of levenspunten per kloon.
- **Upgrades**: meer klonen, sterkere klonen of klonen die exploderen wanneer ze verdwijnen.
- **Aanvalsmanager**: vijanden verdelen hun aanvallen over speler en klonen, zodat klonen de druk echt verlagen.

## Gameloop: roguelite, waves en portalen

Een run bestaat uit opeenvolgende levels. In elk level verslaat de speler golven vijanden; is de laatste golf verslagen, dan verschijnt een portaal naar het volgende level.

1. De speler start een run zonder upgrades, tegen makkelijke vijanden.
2. Een level bestaat uit meerdere golven vijanden in een afgesloten arena.
3. Na de laatste golf verschijnt een portaal naar het volgende level.
4. Tussen levels kiest de speler upgrades (voor de robotmens zijn dat nieuwe robotonderdelen).
5. Vijanden worden per level talrijker en moeilijker.
6. Sterft de speler, dan eindigt de run en begint hij opnieuw. Sterven hoort bij het spel.
7. Wie de eindbaas verslaat, mag één sterke upgrade houden voor volgende runs.

## Vijanden en moeilijkheidsopbouw

De moeilijkheid groeit samen met de speler: hoe meer upgrades, hoe meer en sterkere vijanden.

- **Begin van een run**: weinig vijanden, enkel basistypes die gewoon te slaan en te counteren zijn.
- **Midden van een run**: grotere golven en nieuwe types die een andere aanpak vragen (schild, mes, zwaar, afstand).
- **Einde van een run**: gemengde golven waarin de speler alle mechanieken moet combineren.
- **Knoppen om aan te draaien**: aantal vijanden per golf, aantal golven per level, mix van vijandtypes, levenspunten en schade, en hoeveel vijanden tegelijk mogen aanvallen.

## Eindbaas

De eindbaas krijgt een unieke map en eigen animaties en is het hoogtepunt van een run.

- **Transformatie**: tijdens het gevecht gaat de baas (of de speler) in een krachtigere vorm, in de stijl van een Super Saiyan-transformatie uit Dragon Ball.
- **Unieke arena**: een aparte map die alleen voor dit gevecht gebruikt wordt.
- **Beloning**: wie wint, mag één sterke upgrade houden voor volgende runs.

## Technische aanpak in Unreal Engine

De game wordt gebouwd in Unreal Engine 5.9. De spellogica staat in C++, zodat ze met Automation Tests te controleren en te reviewen is. Blueprints en Data Assets houden wat data is: meshes, animaties, input en waarden om aan te draaien. (Het eerste plan was "eerst Blueprints, later C++"; sinds fase 1 staat de logica van bij het begin in C++.)

Het project heet `RobotRoguelite` en staat in de root van de repo. De code is opgedeeld in de gamemodule `RobotRoguelite` en de testmodule `RobotRogueliteTests`. De module `RobotRogueliteUAFProef` hoort bij de UAF-proef en staat los van de game: de gamemodule weet niets van UAF.

### Animatie

- **Locomotion met Motion Matching** (sinds 18 dec 2026): stilstaan, wandelen, rennen, starts, stops, pivots, draaien en springen komen uit de Game Animation Sample (464 animaties, geretarget naar `SK_Mannequin`). `ABP_PlayerMotionMatching` volgt de anim-keten van GASP (Motion Matching, DefaultSlot voor de aanvallen, Offset Root Bone, Foot Placement en Leg IK); welke database speelt en met welke instellingen, staat in de data asset `DA_RR_LocomotionSet` en in `URRLocomotionAnimInstance`, niet verspreid in de graph. De beweging van de speler heeft de waarden van GASP (versnelling 800, wrijving 5). Zie [`specs/gasp-motion-matching.md`](specs/gasp-motion-matching.md#resultaat-18-dec-2026).
- **Root motion** voor aanvallen, counters, takedowns en grotere dodges, afgespeeld als Animation Montages.
- **Motion Warping** zorgt dat root-motion-aanvallen precies bij het gekozen doelwit uitkomen. Dit is de belangrijkste tool voor freeflow.
- **Anim Notifies** markeren het venster waarin een aanval kan raken en het moment waarop de volgende input wordt aanvaard.
- **Linked Anim Layers** wisselen hele animatiesets: per klasse, en per robotniveau van de robotmens.
- **Unreal Animation Framework (UAF)**, experimenteel in UE 5.9: Jonas wil het gebruiken. De proef van 15 dec 2026 laat zien dat de aanval met Motion Warping, de notifies in montages en de C++-combatlogica ongewijzigd werken op een UAF-personage. Jonas heeft beslist: nu nog niet overstappen, later wel. De combat groeit verder op de Animation Blueprint, het UAF-proefpersonage en zijn tests lopen mee, en een tweede proef in fase 7 bereidt de overstap voor. Zie [`specs/uaf-proef.md`](specs/uaf-proef.md), en [`referenties/uaf-regels-combatcode.md`](referenties/uaf-regels-combatcode.md) voor wat de code nu al volgt en wat nog verandert.
- **Eigen animaties** (keuze van Jonas, 15 dec 2026): packs en de animaties uit de template mogen, maar een deel van de animaties moeten we hoe dan ook zelf maken. Daarvoor is de eerste keuze Guided Animation (de plugins AnimGenOffline en Kimodo in UE 5.9, experimenteel), dat een animatie genereert uit een beschrijving, een pad of sleutelposes. Daarnaast MetaHuman Markerless Motion Capture om zelf een beweging op te nemen, later QuickMagic voor opnames met meerdere personages (een counter of takedown), en Cascadeur om het resultaat bij te werken. Geen van deze is al getest op de laptop; zie [`hulpmiddelen.md`](hulpmiddelen.md#eigen-animaties-maken) voor wat elk vraagt. De proef met Guided Animation liep op 16 dec 2026 ([spec en verslag](specs/kimodo-proef.md)): het draait op de laptop, en een gegenereerde stoot staat als tweede slag in de combo. Kimodo maakt geloofwaardige bewegingen van mensen, maar geen aanvallen met de snelheid en de uitval van een freeflow-game: de stap vooruit voegt ons script toe. Het is daarom het meest geschikt voor reacties, vallen en de gang per robotniveau, en voor aanvallen een ruwe basis. Hoe je de beschrijving voor Kimodo schrijft, staat sinds 17 dec 2026 in [`referenties/kimodo-prompting.md`](referenties/kimodo-prompting.md); de regels voor aanvallen daarin zijn nog niet gemeten. Op 23 dec 2026 zijn drie animatieplugins uit Fab bekeken (Cascadeur LiveLink, AnimGen Example en Root Motion Normalizer): geen ervan is al op UE 5.9 te installeren. Jonas wacht voorlopig met Cascadeur, dus ook met de LiveLink-plugin en een betaald plan; Root Motion Normalizer valt af omdat het in België niet te krijgen is, en de engine kan dat zelf. Zie [`specs/animatieplugins-proef.md`](specs/animatieplugins-proef.md).
- **Game Animation Sample (GASP) is de vaste eerste bron** (keuze van Jonas, 18 dec 2026). Wie een animatie nodig heeft (locomotion, draaien, pivots, starts en stops, sprongen, voetenwerk), kijkt eerst in Epic's Game Animation Sample: honderden mocap-animaties op de mannequin, met Motion Matching en Chooser als voorbeeld. Pas als GASP het niet heeft, volgen de Fab-bibliotheek en Kimodo. Het sample staat als eigen project op de desktop in `C:\Users\Gebruiker\Documents\Unreal Projects\GameAnimationSample`; wat we gebruiken, migreren we naar het Game-project.
- **Bestaande animaties** blijven bruikbaar: de aanvallen en reacties uit de Third Person-template (fase 2 begint ermee), packs uit Jonas' Fab-bibliotheek, Mixamo en Epic's Game Animation Sample Project. Een animatie vervangen is één regel in de moveset, dus de code wacht niet op de keuze.

### Contextuele animaties (ontwerpkeuze, 15 dec 2026)

De game gebruikt veel animaties, maar welke animatie speelt, hangt af van de situatie, zoals in de Arkham-games. Zo voelt elke slag anders zonder dat de speler moeilijke inputs moet leren, en is een nieuwe animatie een extra regel data in plaats van nieuwe code.

- **Contextuele aanvalskeuze**: bij elke aanval kiest de Combat Component een montage uit de moveset op basis van de context: afstand tot het doelwit, hoek (voor, opzij, achter), toestand van het doelwit (staand, gestunned, op de grond) en de stand van de combo-teller. Ver weg wordt een sprong- of glijaanval, dichtbij een korte stoot, een vijand achter je een draai-elleboog, een vijand op de grond een grondtakedown, een hoge combo een zwaardere finisher. Motion Warping laat elke gekozen animatie op het doelwit uitkomen.
- **Keuze in C++, opties als data**: de keuze zelf is een testbare C++-functie (context erin, aanval eruit). De aanvallen met hun voorwaarden staan in de moveset-Data Asset. Epic's Chooser Tables kunnen later dezelfde rol spelen zodra die plugin volwassen genoeg is.
- **Gepaarde animaties voor counters en takedowns**: counters, takedowns en de eindbaas gebruiken animaties waarin aanvaller en vijand samen en gesynchroniseerd bewegen, met Motion Matched Interactions uit de Game Animation Sample (keuze van Jonas, 18 dec 2026): per paar aanvaller/vijand een `PoseSearchInteractionAsset`, gekozen met Motion Matching en op hun plek gezet met warping. We beginnen met de takedowns die GASP al heeft. De gewone slagen van de combo blijven losse montages met Motion Warping, zoals in de Arkham-games: gepaarde animaties per slag zouden voor elke stoot een paar per reactie vragen, de vijand zou tijdens elke slag niet meer zelf kunnen reageren, en de combo zou trager aanvoelen. De Contextual Animation-plugin blijft de terugvaloptie.
- **Motion Matching voor locomotion** (in gebruik sinds 18 dec 2026): in plaats van een handgebouwde state machine kiest Motion Matching (Pose Search, zoals in Epic's Game Animation Sample) zelf de best passende pose uit een database. Het draait op de CPU, dus de beperkte VRAM van de ontwikkellaptop is geen probleem. Per robotniveau kan een eigen `URRLocomotionSet` met eigen databases komen (mank op level 1, strak op level 10).

Hoe dit in de roadmap past (de fases zelf blijven dezelfde):

- **Fase 2 (combo)**: de moveset-data krijgt al ruimte voor contextvoorwaarden, ook al gebruikt de combo ze nog niet.
- **Fase 3 (doelselectie)**: contextuele aanvalskeuze op basis van afstand en hoek. Gebouwd op 17 dec 2026: een aanval kan een afstandsbereik, een hoekbereik en een eigen eindafstand hebben. Jonas' bevinding van 16 dec 2026 (de eerste slag van ver "connect" niet: de pop reageert, maar je ziet de hand haar niet raken) is opgelost met een openingsaanval die alleen van ver speelt: een sprong die landt in een rechtse hoek (`AM_Attack_Opener_01`, vanaf 300 cm). Aanvallen die van de hoek afhangen (een slag naar achteren) kan de code al; de animaties komen later.
- **Fase 4 (vijanden)**: gepaarde counteranimaties met Motion Matched Interactions.
- **Fase 5 (freeflow compleet)**: gepaarde takedowns, grondtakedowns en finishers op basis van de combo-teller, met Motion Matched Interactions (eerst de takedowns uit GASP).
- **Fase 7 (robotprogressie)**: een eigen locomotionset (databases) per robotniveau; de Motion Matching zelf staat er sinds 18 dec 2026.

### Combatlogica

- **Combat Component**: alle combatlogica (aanvallen, counters, schade, toestanden) zit in één herbruikbaar component, los van de spelerinput. Speler, vijanden en klonen gebruiken hetzelfde component. Sinds fase 1 is dat `URRCombatComponent`; doelwitten implementeren de interface `IRRCombatTarget` en verwerken een treffer zelf (`ReceiveHit`), zodat een vijand met een schild later zelf beslist wat een slag doet.
- **Toestanden**: elk personage zit altijd in één toestand (vrij, aanvallen, counteren, ontwijken, gestunned, neergeslagen). De toestand bepaalt welke acties mogen. Sinds fase 4 bestaan vrij, aanvallen, counteren, geraakt en verslagen.
- **Input buffer**: een te vroege input wordt onthouden en uitgevoerd zodra het mag, zodat de combat responsief aanvoelt. Sinds fase 2: een druk blijft 0,4 s geldig en wordt gebruikt wanneer het combovenster opent, de aanval afloopt of het personage landt.
- **Hitdetectie**: tijdens het raakvenster een sphere sweep langs een bot of socket op het wapen, de vuist of de voet, van de vorige naar de huidige plek, met een lijst van al geraakte doelwitten om dubbele schade te vermijden. Het raakvenster is een notify state in de montage (sinds fase 2).
- **Montages via één helper** (sinds 23 dec 2026): het combat-component en de trainingspop spreken de animatie-instantie niet zelf aan. `RRMontagePlayback` speelt en stopt montages, meldt wanneer ze uitfaden en geeft elke afspeelbeurt een nummer waaraan een notify-venster haar slag herkent. Speelt UAF montages ooit anders, dan verandert alleen die helper.
- **Movesets als Data Assets**: een klasse is vooral data (animaties, schade, timings), geen nieuwe code. Sinds fase 2 is dat `URRMoveset`: een combo is een lijst stappen, en elke stap een lijst aanvallen met montage, schade en voorwaarden.
- **Aanvalsmanager**: een centraal systeem dat attack tokens uitdeelt aan vijanden. Sinds fase 4 is dat `URRAttackTokenSubsystem`, één pot per spelwereld, met de instellingen op de GameMode.
- **Levenspunten**: `URRHealthComponent` houdt de levenspunten bij van alles wat geraakt kan worden. Elke wijziging loopt via één functie en wordt gemeld (ook vanuit Blueprint), zodat UI, hit-reacties en de GameMode luisteren in plaats van zelf te rekenen. Het patroon komt uit Tom Looman's Action Roguelike (zie [`referenties/action-roguelike.md`](referenties/action-roguelike.md)).
- **Gameplay Ability System (GAS)**: kan later gebruikt worden voor abilities, cooldowns en upgrades, zodra het eenvoudige systeem werkt.

### Game- en levelstructuur

- **Wave-manager / GameMode** spawnt de golven en het portaal.
- **Upgrades als data**, met een willekeurige keuze na elk level.
- **SaveGame** bewaart de upgrade die de speler na een gewonnen run mag houden.
- **Modulaire meshes** voor de robotonderdelen van het hoofdpersonage. Mutable (uit beta sinds UE 5.9) is een kandidaat om ze samen te voegen tot één mesh met een eigen animatieset per niveau; de keuze valt na een proef in fase 7.

### Belichting en performance

- **Baked lighting** voor de arena's: Lumen uit, statische belichting aan in de projectinstellingen. Meshes hebben lightmap-UV's nodig.
- **Dynamische lichten** alleen spaarzaam, voor portalen, magie en effecten.

## Scope en roadmap

De volledige visie is groot, dus de bouw start met één personage (de robotmens) en de freeflow-kern. Elke fase moet speelbaar zijn voor de volgende begint.

| Fase | Naam | Inhoud | Status |
|---|---|---|---|
| 1 | Basis | Project op basis van de Third Person template, Motion Warping-plugin aan, één aanval die naar een trainingspop warpt | Klaar (15 dec 2026), zie [spec](specs/fase-1-basis.md) |
| 2 | Combo | Drie slagen via montages, input buffer en hitdetectie | Klaar (16 dec 2026), zie [spec](specs/fase-2-combo.md) |
| 3 | Doelselectie | Met de stickrichting kiezen tussen 3 à 4 trainingspoppen | Klaar (17 dec 2026), zie [spec](specs/fase-3-doelselectie.md) |
| 4 | Vijanden | Eenvoudige AI, aanvalsmanager met tokens, waarschuwingsindicator en counters | Klaar (23 dec 2026), zie [spec](specs/fase-4-vijanden.md) |
| 5 | Freeflow compleet | Ontwijken, stun, combo-teller met een straf voor blind counteren, speciale moves en grondtakedowns | Gepland. Voorbereid op 23 dec 2026: montages spelen via één helper, zie [spec](specs/montage-naad.md) |
| 6 | Eerste roguelite-loop | Wave-spawner, portaal, meerdere levels en sterven = opnieuw beginnen | Gepland |
| 7 | Robotprogressie | Modulaire onderdelen, animatiesets per niveau, upgrades tussen levels. Voor de tweede UAF-proef: de gamecode levert de invoer van de beweging aan de animatie, zie [Voorbereiding op UAF](#voorbereiding-op-uaf-23-dec-2026) | Gepland |
| 8 | Uitbreiding | Klonen, extra klassen (ninja, ridder, magiër) en meer vijandtypes | Gepland |
| 9 | Gunslinger | Freeflow op afstand zoals het dronken zwaard uit Phantom Blade Zero: aanvallen als melee, schoten als slag, herladen, overdrive en kogelstorm | Ontwerp (19 dec 2026), zie [ontwerp](specs/fase-9-gunslinger.md) |
| 10 | Eindbaas | Unieke map, transformatie en de blijvende upgrade als beloning | Gepland |

### Wat er staat na fase 1

- Project `RobotRoguelite` (UE 5.9) met de Third Person-template als basis. Alleen de basis van de template zit in de repo, niet de Combat-, Platforming- en SideScrolling-variant.
- De aanvalsknop (X op de controller, linkermuisknop) speelt `AM_Attack_01`. Staat er een trainingspop binnen 600 cm, dan draait het personage ernaartoe en eindigt het op 90 cm van de pop. Zonder doelwit zet het personage alleen de uitval van de animatie in.
- Aanvallen kan alleen op de grond, en tijdens een aanval kan het personage niet springen.
- De pop reageert nog niet op een slag: hitdetectie komt in fase 2.
- Zeven Automation Tests bewaken dit gedrag.
- Voorwerk voor fase 2, overgenomen uit Tom Looman's Action Roguelike: de trainingspop heeft levenspunten (`URRHealthComponent`), een uitgeschakelde pop is geen doelwit meer, en `RRHitReaction::ClassifyHitDirection` bepaalt aan welke kant een slag binnenkomt. Samen met de tests van fase 1 zijn er nu dertien Automation Tests.
- Bouwen en testen: `Tools/build-and-test.ps1`. De assets van fase 1 zijn gemaakt met `Tools/EditorScripts/fase1_assets.py`.
- UAF-proef (15 dec 2026): `BP_UAFProefCharacter` in `/Game/UAFProef` is hetzelfde personage op Unreal Animation Framework. De zes combat-tests draaien op beide personages, plus vier tests voor de proef zelf: 23 Automation Tests in totaal. Verslag en advies: [`specs/uaf-proef.md`](specs/uaf-proef.md).
- De belichting staat nog op de standaard van de template (Lumen). Het omschakelen naar baked lighting gebeurt wanneer de eerste echte arena komt.

### Wat er staat na fase 2

- Drie keer tikken op de aanvalsknop geeft drie verschillende slagen na elkaar: een rechtse hoek, een linkse stoot, en een hoge trap gevolgd door een uitval met een stoot. Elke slag kiest opnieuw een doelwit en warpt ernaartoe. Na de derde begint de reeks opnieuw.
- Wie te vroeg drukt, verliest zijn input niet: de volgende slag start zodra het combovenster van de lopende slag opent, of wanneer het personage vrij wordt of landt.
- Een slag die de trainingspop raakt, kost haar levenspunten (10, 10 en 20 van de 100). De pop speelt een reactie, zakt in bij nul en staat na 3 seconden weer recht.
- De aanvallen staan als data in `DA_Moveset_Unarmed`. Elke aanvalsmontage heeft een warp-venster, een of meer raakvensters, een combovenster en de curve `DisableFootIK`, die de voet-IK tijdens de aanval uitzet. De assets zijn gemaakt met `Tools/EditorScripts/fase2_assets.py`.
- Sweeps, treffers, de buffer en de combostap staan in de Visual Logger (categorie `LogRRCombat`).
- De combat-tests draaien op het personage met de Animation Blueprint en op het UAF-proefpersonage. Het aantal Automation Tests in totaal staat in de [spec](specs/fase-2-combo.md#tests).
- Sinds de Kimodo-proef (16 dec 2026) is de tweede slag een gegenereerde linkse stoot (`AM_Attack_Kimodo_01`); de templateslag `AM_Attack_02` blijft als reserve, één regel ver in `fase2_assets.py`. Jonas heeft beslist dat ze voorlopig blijft (16 dec 2026). Een test speelt elke slag van de combo op een pop vlak binnen `MaxWarpDistance`.
- Bekende grenzen: de animaties komen uit de template. De pop zakt voorover in maar ligt niet neer, haar reacties hebben een geweerhouding, en de eerste slag raakt van ver pas laat. Dat zijn de eerste kandidaten voor eigen animaties (zie [Animatie](#animatie)).

### Wat er staat na fase 3

- De stick kiest het doelwit. Bij elke slag gaat het personage naar de pop in de richting van de stick (ten opzichte van de camera); elke pop in een kegel van 60 graden naar elke kant krijgt een score op hoek en afstand en de beste wint. Zonder sturen kiest het de dichtste pop, zoals voorheen. Midden in een combo de stick naar een andere pop duwen, stuurt de volgende slag daarheen.
- Staat er in de richting van de stick geen pop, dan draait het personage naar de stick en slaat het in de lucht.
- Een pop achter een muur is geen doelwit (zichtlijn).
- Van ver (300 cm of meer) opent het personage in stap 0 en stap 1 van de combo met `AM_Attack_Opener_01`: een sprong naar het doelwit die landt in een rechtse hoek. De vuist raakt op het moment dat het personage aankomt, op elke afstand rond 0,72 s. De derde slag houdt van ver zijn eigen trap.
- De openingsaanval is samengesteld uit twee animaties van de template (`MM_Dash` en `MM_Attack_01`) door `Tools/EditorScripts/opener_aanval.py`; `fase2_assets.py` maakt de montage en zet ze in de moveset, `fase3_assets.py` zet vier poppen in `Lvl_ThirdPerson`. Alle drie draaien zonder editorvenster.
- Een aanval in de moveset kan nu een afstandsbereik, een hoekbereik en een eigen eindafstand hebben. De gewichten van de doelkeuze (`TargetConeHalfAngle`, `TargetAngleWeight`, `TargetDistanceWeight`) staan op het combat-component van `BP_ThirdPersonCharacter` om af te stellen.
- De keuze (stickrichting, kandidaten met hun score, het gekozen doelwit) staat in de Visual Logger (categorie `LogRRCombat`).
- Het aantal Automation Tests staat in de [spec](specs/fase-3-doelselectie.md#tests).
- Bekende grenzen: de openingsaanval is een samengestelde animatie, geen werk van een animator: bij de landing glijdt de achterste voet ongeveer 27 cm, en op 300 cm is de sprong even hoog als op 600 cm. Tussen ongeveer 200 en 300 cm raakt de gewone eerste slag nog laat. Het gekozen doelwit heeft geen markering, en het hoofd draait nog niet vooraf naar de volgende tegenstander (fase 4).

### Wat er staat na fase 4

- Achter de startplek van `Lvl_ThirdPerson` staan drie vijanden (`BP_Enemy_Basic`, de mannequin met een rode tint). Ze staan beneden op de begane grond; de startplek zelf ligt op een verhoog. Komt de speler binnen 12 meter, dan komen ze op hem af en cirkelen ze op 3,5 meter om hem heen.
- De vijanden vallen om beurten aan. Een aanvalsmanager deelt tokens uit: standaard mag er één vijand tegelijk aanvallen, er zit minstens een seconde tussen twee aanvallen, en wie net aanviel, wacht twee seconden. Die drie getallen staan op de GameMode en zijn de knoppen voor de moeilijkheid.
- Elke aanval kondigt zich aan. De vijand blijft staan, draait naar de speler, en boven zijn hoofd verschijnt een oranjerood vlak met een uitroepteken. Na 0,6 seconde vertrekt de slag, en de waarschuwing blijft staan tot de vuist aankomt: wat de speler ziet, is wat hij kan counteren, ook als de vijand al naar hem uitvalt. Van op de ring is dat 1,35 seconde.
- Counteren doet de speler met Y op de controller of de rechtermuisknop, zolang een vijand binnen 5 meter zijn waarschuwing toont. De aanval van de vijand stopt, de speler warpt ernaartoe en slaat terug (30 schade). Dat mag ook midden in een eigen aanval. Kondigen er meer vijanden tegelijk aan, dan worden ze allemaal afgebroken. Zonder waarschuwing in de buurt doet de knop niets. Tijdens de counter kan de speler niet geraakt worden.
- Wie niet countert, wordt geraakt. De speler heeft nu levenspunten (100), verliest er 10 per treffer, speelt een reactie en kan een ogenblik niets doen. Een treffer breekt zijn eigen aanval en zijn combo af. Op nul valt hij neer en staat hij na 3 seconden weer recht met volle levenspunten; sterven als einde van de run komt in fase 6.
- Een vijand reageert op dezelfde manier op een slag. Een verslagen vijand blijft liggen en verdwijnt na 5 seconden.
- Teams bepalen wie wie raakt: de speler raakt vijanden en poppen, een vijand alleen de speler. De vuist van een vijand die door een andere vijand gaat, doet niets.
- Bij een doelwissel midden in de combo draait het personage nu vroeg: de draai naar het nieuwe doelwit is klaar op het moment dat de slag vertrekt, in plaats van over de hele slag te lopen. Dat is stap 1 uit het [onderzoek naar de doelwissel](referenties/doelwissel-in-de-combo.md).
- De code: `ARREnemyCharacter` met een brein (`URREnemyBrainComponent`, een toestandsmachine in C++ met het rekenwerk los in `RREnemyBrain`), de aanvalsmanager (`URRAttackTokenSubsystem`), en teams, treffers en de counter in `URRCombatComponent`. De vijand gebruikt hetzelfde combat-component en dezelfde moveset-klasse als de speler.
- De assets zijn gemaakt met `Tools/EditorScripts/fase4_assets.py`, zonder editorvenster. De widget van de waarschuwing komt uit de nieuwe widget-API voor scripts van UE 5.9.
- Het aantal Automation Tests en de gemeten tijden staan in de [spec](specs/fase-4-vijanden.md#tests).
- Bekende grenzen: de vijand loopt in rechte lijn en kent geen obstakels (een navmesh komt met de eerste arena), dus wie op het verhoog blijft staan, ziet de vijanden tegen de wand lopen. De vijand kijkt waar hij loopt en stapt nog niet zijwaarts. De counter is niet gepaard: de speler speelt een slag en de vijand een reactie, elk los. De animaties zijn die van de template (de counter is `MM_Attack_02`). Wie verslagen wordt, schuift een tot twee meter met de val van de animatie mee.

### Voorbereiding op UAF (23 dec 2026)

Jonas legde de combatcode naast zes regels voor freeflow combat op UAF. Vijf ervan volgt de code al; het rapport en wat het nakijken opleverde staan in [`referenties/uaf-regels-combatcode.md`](referenties/uaf-regels-combatcode.md). Drie aanpassingen maken de overstap goedkoper. Jonas besliste op 23 dec 2026 welke nu komen:

- Nu, voor fase 5: het combat-component en de trainingspop spelen montages via één helper, `RRMontagePlayback`, in plaats van zelf de animatie-instantie aan te spreken. Verandert de manier waarop UAF montages speelt, dan verandert één bestand. De spec is [`specs/montage-naad.md`](specs/montage-naad.md).
- Nu: de test `RealTurnAttackPerSector` draait ook op het UAF-personage, zodat alle 91 combat-scenario's op beide runtimes lopen.
- In fase 7, voor de tweede UAF-proef: een component op het personage vult `FRRLocomotionInput` en een vlag "er speelt een montage" en geeft ze aan de animatie-instantie. Die roept dan `TryGetPawnOwner` en `IsSlotActive` niet meer aan. Op UAF zet hetzelfde component de variabelen van het systeem.

Geen van de drie verandert hoe de game speelt. Nieuwe animatiefuncties (gepaarde counters, takedowns, hit stop) krijgen hun scenario's in `RRCombatTestScene.cpp`, zodat ze op beide runtimes draaien.

### Hulpmiddelen per fase

Stand 15 dec 2026, met de nuttige nieuwigheden uit UE 5.9 erbij. Het volledige overzicht met links, licenties en wat het nakijken opleverde, staat in [`hulpmiddelen.md`](hulpmiddelen.md). Gratis en ingebouwd gaat voor. Betaalde packs zijn referentie tot Jonas beslist om iets te kopen, en grote downloads gebeuren pas na zijn akkoord (de ontwikkellaptop heeft 4 GB videogeheugen). Sinds 17 dec 2026 is er een tweede ontwikkel-pc met een RTX 3090 (24 GB videogeheugen, 16 GB werkgeheugen); de laptop blijft de ondergrens tot Jonas anders beslist.

Klaar voor fase 2: Unreal MCP draait in de editor, Epic's Claude Code-plugin staat vast in `.claude/settings.json`, en twee nieuwe hooks bewaken de tests. De Stop-hook laat Claude pas afronden als gewijzigde C++ na de wijziging getest is, en na elke wijziging aan een `.cpp` in de gamemodule volgt een waarschuwing als er geen test bij hoort.

Werkwijze sinds 15 dec 2026: features worden in rondes gebouwd met vaste rollen. De hoofdsessie op Fable schrijft de spec en controleert het werk; subagents op Opus bouwen de C++ en de Blueprint-laag, één deeltaak tegelijk, en een reviewer op Fable keurt elke ronde voor er gecommit wordt. Elke spec legt vast wat in C++ komt en wat in Blueprints. Zie [`werkwijze-agents.md`](werkwijze-agents.md). De eerste ronde leverde `URRHealthComponent::GetHealthFraction()` op, de verhouding van de levenspunten tussen 0 en 1 voor een healthbar, een hitflits en later de vijand-AI ([spec](specs/levenspunten-verhouding.md)), met een veertiende Automation Test.

| Fase | Gebruiken | Bestuderen | Later beslissen |
|---|---|---|---|
| 2 Combo | Motion Warping (5.9: overlappende warp-vensters werken), Anim Notifies, Visual Logger met tekst in de wereld om hit-traces te zien, Automation Spec voor de combo- en bufferregels, Low-Level Tests voor pure logica, `URRHealthComponent` en de hitrichting. De drie slagen uit de template als eerste animaties | Hoe slash-cpp-ue5 montages en notifies uit C++ aanstuurt; Looman's melee-notify met sphere overlap en zijn hitflits | De proef met Guided Animation (Kimodo) is gedaan: één eigen aanval in de combo, zie [verslag](specs/kimodo-proef.md#verslag-en-advies). De slag blijft voorlopig (Jonas, 16 dec 2026). Een Fab-pack blijft een optie |
| 3 Doelselectie | Pose Warping, socket als warp-punt (5.9) | MotionCombatSystem als idee voor de contextuele aanvalskeuze | |
| 4 Vijanden | StateTree of Behavior Tree met EQS, Motion Matched Interactions (GASP) voor counters, warp-doel vastleggen bij het begin van de uitval (5.9) | Looman's stun na opgestapelde schade en zijn controle tegen eigen vuur, de devlog over attack tokens, de Arkham-analyses, de demo van Freeflow Combat en Freeflow Arena om het gevoel te vergelijken | StateTree of Behavior Tree: fase 4 koos een brein in C++, en StateTree bekijken we opnieuw in fase 8 (Jonas, 23 dec 2026); een betaald counterpack (Counter Attack of Rapa Motion) |
| 5 Freeflow compleet | Motion Matched Interactions (GASP) voor gepaarde takedowns en finishers; Contextual Animation als terugvaloptie | GDC-talk over Arkham Shadow | Een betaald finisherpack |
| 6 Roguelite-loop | Eigen wavemanager in C++, GPU Lightmass voor baked lighting, Common UI voor het upgradescherm, PerfToolset en Insights MCP om een volle arena te meten | Pooling-subsystem en significance manager uit Tom Looman's Action Roguelike (code mag over, met bronvermelding) | |
| 7 Robotprogressie | Pose Search (Motion Matching) staat er sinds 18 dec 2026 voor de gewone beweging (GASP, `DA_RR_LocomotionSet`); per robotniveau komt een eigen set. Eerst een tweede UAF-proef (laag per robotniveau, voet-IK, springen, overslaan buiten beeld), en daarvoor levert de gamecode de invoer van de beweging aan: valt de proef goed uit, dan op UAF, anders op de gewone Animation Blueprint | Game Animation Sample (staat lokaal op de desktop; de locomotion is overgenomen), Mutable (uit beta in 5.9) | Mutable of losse meshes voor de robotonderdelen, na een proef; modulaire robot van Fab om wisselonderdelen te testen; GAS voor upgrades |
| 8 Uitbreiding | GAS | GASDocumentation (eerst lezen), Lyra als referentie | Paragon-movesets voor ridder, ninja en magiër (download na akkoord) |
| 9 Gunslinger | | Paragon-pistoolanimaties | GunFu Pistol Attacks |
| 10 Eindbaas | Guided Animation als ruwe basis en Markerless Motion Capture voor eigen baasanimaties; de proef na fase 2 toonde dat een gegenereerde aanval nog bijwerken vraagt | | |

## Open vragen

- [ ] Welke definitieve titel krijgt de game?
- [ ] Is de robotmens een aparte klasse, of krijgt elke klasse een robotprogressie?
- [ ] Transformeert bij de eindbaas de baas zelf, de speler, of allebei?
- [ ] Hoe weert de gunslinger aanvallen af zonder counterknop? Voorstel (19 dec 2026): ontwijken dat overgaat in een tegenschot, en automatisch ontwijken in overdrive ([ontwerp](specs/fase-9-gunslinger.md)). Jonas beslist.
- [x] Krijgt de gunslinger naast herladen ook een overdrive met automatisch ontwijken en een kogelstorm als afsluiter? Ja, de hele cyclus (Jonas, 19 dec 2026).
- [ ] Welke upgrades komen er buiten de robotonderdelen?
- [ ] Neemt Jonas een betaald plan van Cascadeur? Het gratis plan exporteert geen FBX en heeft geen Live Link met Unreal, dus zonder Indie (19 dollar per maand, of 8 per maand bij jaarbetaling) komt er niets uit Cascadeur in de game (nagekeken op 23 dec 2026, [verslag](specs/animatieplugins-proef.md#cascadeur)). Jonas wacht voorlopig met Cascadeur (23 dec 2026); de vraag komt terug als we het nodig hebben.
- [ ] Welke visuele stijl krijgt de game (realistisch of gestileerd)? De richting van de robotmens ligt vast (zie [Uiterlijk en stijl](#uiterlijk-en-stijl-ontwerpkeuze-15-dec-2026)); de stijl van de rest van de game nog niet.
- [ ] Welk platform eerst: pc of console?
- [x] Hoe opent de speler een gevecht van ver? Met een aparte openingsaanval voor lange afstand, zoals Jonas voorstelde (16 dec 2026): een sprong die landt in een rechtse hoek, vanaf 300 cm (fase 3, 17 dec 2026, zie [spec](specs/fase-3-doelselectie.md#de-openingsaanval)). Jonas moet ze nog spelen en zeggen of ze goed voelt.
- [ ] Voelt de openingsaanval goed, of komt er een springende trap of een animatie uit een pack of van Kimodo in de plaats? En krijgt het gekozen doelwit een markering (Hyper Outliner uit de Fab-bibliotheek)?
- [x] Komen er launchers en luchtcombo's? Ja (Jonas, 17 dec 2026). Drie aanvallen uit zijn [referentie voor handstralen](referenties/vechtreferentie-handstralen.md) gooien de vijand in de lucht voor een luchtcombo.
- [ ] Hoe passen launchers en luchtcombo's in het freeflow-systeem? Nog te kiezen: welke invoer een launcher start, hoe lang een vijand in de lucht blijft en wat de andere vijanden intussen doen, of de combo-teller doorloopt, en in welke fase het komt. Voorstel: fase 5, samen met de speciale moves.
- [x] Blijft het brein van de vijand in C++, of wil Jonas toch StateTree? Het blijft C++ tot fase 8 (Jonas, 23 dec 2026). Komen er dan types met een eigen opbouw, dan bekijken we StateTree opnieuw; StateTree-taken kunnen hetzelfde rekenwerk aanroepen ([spec](specs/fase-4-vijanden.md#ontwerpkeuzes-en-bekende-grenzen)).
- [x] Hoeveel vijanden mogen op de standaardmoeilijkheid tegelijk aanvallen? Eén, tot de multi-counter er is; daarna meer (Jonas, 23 dec 2026).
- [x] Mag blind op counter drukken straffeloos blijven tot de combo-teller van fase 5 er is? Ja (Jonas, 23 dec 2026). Een van de straffen wordt dan dat de speler gegarandeerd geraakt wordt.
- [x] Krijgt de basisvijand een eigen uiterlijk uit een pack? Voorlopig niet: hij blijft de rode mannequin (Jonas, 23 dec 2026).
- [x] In welke fase komt de levensbalk van de speler? Waarschijnlijk komt er geen (Jonas, 23 dec 2026). De HUD blijft minimaal en dynamisch, en de speler kiest in de instellingen welke informatie hij ziet. Zie [HUD](#hud-ontwerpkeuze-23-dec-2026).
- [ ] Hoe leest de speler zonder levensbalk af hoe hij ervoor staat, en in welke fase komen de HUD en zijn instellingen? Nog te kiezen. Mogelijkheden: schade die je aan het robotlijf zelf ziet, een rand of kleur in beeld, geluid, of informatie die alleen kort verschijnt na een treffer.
- [x] Lopen de gewone slagen van de combo via Motion Matched Interactions van GASP? Nee (Jonas, 18 dec 2026): alleen counters, takedowns en finishers; de gewone slagen blijven montages met Motion Warping.
- [x] Stapt het personage over op UAF? Ja, maar nog niet nu (Jonas, 15 dec 2026). Wanneer precies, ligt nog niet vast; de tweede proef in fase 7 bereidt het voor (zie [`specs/uaf-proef.md`](specs/uaf-proef.md#beslissing)).
