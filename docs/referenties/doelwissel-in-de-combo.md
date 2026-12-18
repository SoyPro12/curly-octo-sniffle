# Doelwissel midden in de combo: hoe andere games het doen

Onderzocht op 18 dec 2026, na Jonas' melding: "de animaties bij een doelwissel midden in de combo zijn echt slecht". De vraag was hoe games het lopende combo naar een andere vijand verleggen, en wat we daarvan overnemen. Dit document hoort bij [`../specs/fase-3-draaien.md`](../specs/fase-3-draaien.md) en bij Jonas' principes in de [projectomschrijving](../projectomschrijving.md#principes-voor-beweging-en-gevoel-jonas-17-dec-2026).

Niets gebouwd of gemeten in de editor: dit is het onderzoek en een voorstel. De diagnose hieronder komt uit de code en de scripts op `main`.

## Kort

De studio's die dit goed doen (Rocksteady met Arkham, Ubisoft met de oude Assassin's Creed, Sloclap met Absolver en Sifu, Santa Monica met God of War) laten de animatie het werk doen en de code alleen bijsturen. Vier dingen komen overal terug:

1. **Elke combostap heeft varianten per richting.** Een vijand opzij krijgt een elleboog of een zijwaartse stoot, een vijand achter een draaiende backfist of een trap naar achter. De draai zit in de slag zelf.
2. **De draai gebeurt in de aanloop, niet over de hele slag.** Het lichaam staat binnen een paar frames naar het nieuwe doelwit; daarna komt de slag recht. Bijsturen gebeurt vroeg en kort.
3. **Een vervolgslag begint waar de vorige eindigde.** Absolver maakt dat expliciet: elke aanval begint in een van vier houdingen en eindigt in een andere, en de volgende aanval moet uit die houding vertrekken. Zo is er niets om te overbruggen.
4. **Overgangen zijn kort.** Een paar frames, en liefst inertiaal, geen kwart seconde lineair mengen.

Bij ons gebeurt midden in de combo geen van die vier. Daarom ziet het er slecht uit. Het goede nieuws: twee van de vier (vroeg draaien en kort overgaan) zijn instellingen die we in een middag kunnen proberen, zonder nieuwe animaties.

## Waarom het nu slecht oogt

Uit de stand van `main` (na PR 19):

| Wat | Waar | Gevolg bij een doelwissel in stap 2 of 3 |
|---|---|---|
| De draai-aanvallen per hoekvak bestaan alleen in stap 1 | `COMBO` in `Tools/EditorScripts/fase2_assets.py`: stap 2 is `[ATTACK_OPENER_01, SECOND_STRIKE]`, stap 3 is `[ATTACK_03]` | Een vervolgslag naar een vijand opzij of achter is altijd de slag recht vooruit |
| Skew Warp draait over het hele warp-venster | Het venster loopt van 0 tot het einde van de root motion (`setup_attack_montage`), zonder `warp_rotation_time_multiplier` of een maximum draaisnelheid | Bij 90 tot 180 graden draait de capsule gelijkmatig rond tijdens de hele slag, terwijl het lichaam recht vooruit slaat: het "schaatsen" uit de spec, nu midden in de combo |
| De aanvalsmontages mengen lineair in, met de standaardtijd | `fase2_assets.py` zet voor aanvallen alleen `blend_out`; `blend_in` blijft de standaard van 0,25 s | Een kwart seconde lang is het personage een gemiddelde van de vorige slag en de nieuwe, terwijl de capsule al draait. Dat is het zwevende stuk |
| De draai-aanvallen van stap 1 beginnen uit stilstand | `draai_aanval.py` bouwt ze uit GASP-draaien ter plaatse | Ook als we ze in stap 2 en 3 zetten, beginnen ze uit een rustpose, niet uit de uitgestrekte arm van de vorige slag. Het mengen wordt dan nog langer zichtbaar |

Er speelt dus geen fout in de code; de combo heeft de middelen gewoon niet. Stap 1 kreeg ze in PR 19, de vervolgstappen niet.

## Hoe de grote games het doen

Over de interne systemen van Rocksteady, Ubisoft en Insomniac is weinig gepubliceerd. Wat hieronder staat, komt uit wat de studio's zelf vertelden, uit analyses van animatoren, en uit wat je frame per frame in de games ziet. Waar een bron iets niet letterlijk zegt, staat dat erbij.

### Arkham: veel kleine slagen, gekozen op richting en afstand

- Het systeem kiest automatisch het volgende doelwit en laat elke animatie in de volgende overvloeien; Batman "flitst" naar een verre vijand met een eigen overbruggende aanval ([Game Design Skills over Arkham](https://gamedesignskills.com/game-design/batman-arkham-combat/)). Dat laatste hebben wij al: de openingsaanval.
- Wat je in de game ziet en wat in elke analyse terugkomt: een vijand achter Batman krijgt een trap naar achter of een draaiende slag, een vijand opzij een elleboog of een zijwaartse stoot. De slag zelf begint al met de draai. Er is geen moment waarop Batman eerst draait en dan slaat.
- De slagen zijn kort (ongeveer een halve seconde tot het raakmoment) en eindigen in een neutrale gevechtshouding, zodat elke volgende slag erop past. Dat is een keuze van het ontwerp: wie veel richtingen wil, houdt de slagen kort en de eindhouding gelijk.

### Absolver en Sifu: houdingen als lijm tussen slagen

- In Absolver begint elke aanval in een van vier houdingen en eindigt in een (andere) houding. De eerste aanval van een reeks moet uit de juiste houding vertrekken, de volgende uit de houding waarin de vorige eindigde ([Absolver-wiki, Combat Deck](https://absolver.wiki.fextralife.com/Combat+Deck)). Een overgang hoeft dus nooit iets te overbruggen.
- Sloclap bouwde voor Sifu een eigen combo-editor met knopen, om bewegingen aan elkaar te ketenen; ze kozen technieken van een Pak Mei-meester en moesten die "aan andere ketenen", zo'n 200 bewegingen in totaal, allemaal met de hand gekeyed ([interview met animation director Kevin Roger](https://www.pointnthink.fr/en/interview-kevin-roger-sifu/), [Digital Trends](https://www.digitaltrends.com/gaming/sloclap-sifu-animation-interview/)). Roger zegt ook dat de animator technische eisen (tijd tot impact, waar de slag vandaan komt, welk ledemaat) "subtiel moet camoufleren" in de beweging.

### God of War: korte overgangen, niet te veel tussenanimaties

- Animator Kristjan Zadziuk ontleedde de combat van God of War (2018): bij de overgang naar de schildhouding maakte het team geen reeks overgangsanimaties maar "liet het de blend het werk doen", een volledige blend van drie tot vijf frames ([Game Developer](https://gamedeveloper.com/production/creating-fluid-combat-animations-for-the-new-i-god-of-war-i-)). Drie tot vijf frames is 0,1 tot 0,17 s op 30 fps. Wij gebruiken 0,25 s.
- De GDC-talk [Evolving Combat in 'God of War' for a New Perspective](https://gdcvault.com/play/1026423/Evolving-Combat-in-God-of) gaat over hoe de aanvallen werken met de camera over de schouder; niet zelf bekeken, genoteerd om te kijken.

### Assassin's Creed (1 tot Black Flag)

Geen bruikbare openbare bron over hun techniek gevonden. Wat je in de games ziet (zeker in AC3 en Black Flag): kill streaks wisselen van doelwit met een korte, vaste instap per richting (een draai op het standbeen, dan de finisher) en het personage glijdt het laatste stuk naar de vijand. Dezelfde twee ideeën als hierboven: richting in de animatie, warp alleen voor de rest.

### Spider-Man, Shadow of Mordor en anderen

Voor Spider-Man vond ik alleen algemene uitspraken over vloeiende, acrobatische combat ([Wccftech over de Game Informer-video](https://wccftech.com/spider-man-combat/)); de GDC-talks over het spel gaan over AI en animatie in het algemeen. Kleinere projecten die Arkham nadoen in Unreal gebruiken allemaal Motion Warping om het laatste stuk te overbruggen ([Sidhvi Gandikota](https://www.sidhvigandikota.com/Standalone_Melee_Combat.html), [Directional Combat System](https://nemesismechanics.gitbook.io/directinonal-combat-system-docs/the-combat-system/seamless-attacks-and-motion-warping)), en geven allemaal toe dat het aantal animaties de grens is: met weinig slagen ziet het er snel herhalend of geforceerd uit.

## Wat Unreal 5.9 daarvoor biedt

| Techniek | Wat het doet | Hoe we het inzetten |
|---|---|---|
| `warp_rotation_time_multiplier` op Skew Warp | De draai is klaar in een fractie van het warp-venster, de verplaatsing loopt door ([Python-API](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/RootMotionModifier_SkewWarp)). Bij 0,3 en een venster van 0,7 s staat het lichaam na 0,21 s naar het doelwit | Per aanval in `fase2_assets.py`. Snelste winst: geen schaatsen meer over de hele slag |
| `warp_max_rotation_rate` en `rotation_method` | Een bovengrens op de draaisnelheid, of een constante draaisnelheid in plaats van slerp | Bovengrens zodat een 180-gradendraai zonder draai-animatie niet in drie frames omklapt |
| Blendmodus `Inertialization` op een montage | De nieuwe montage begint meteen, en het verschil met de vorige pose dempt uit in plaats van lineair te mengen. Vraagt een Inertialization- of Dead Blending-node in de Animation Blueprint | `blend_in` op 0,1 tot 0,15 s inertiaal. Valkuil: sinds 5.4 toont de node het oranje lampje niet meer bij montages, terwijl het wel werkt ([forum](https://forums.unrealengine.com/t/the-inertialization-blend-mode-for-montages-does-not-work-anymore/1973743)). Dus meten, niet op het lampje vertrouwen |
| Pose Search `MotionMatch` in Blueprint of C++ | Zoekt in een database, of in animaties met de notify "Motion Matched Branch In", de beste animatie **en het beste startmoment** voor de huidige pose ([Motion Match](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Animation/PoseSearch/MotionMatch), [BranchIn](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PoseSearch/UAnimNotifyState_PoseSearchBranc-)). GASP gebruikt BranchIn veel | Proef: per combostap een kleine database met de varianten, en laten kiezen welke variant en vanaf welk frame het best aansluit op de pose van de vorige slag. Experimenteel, met de gewone keuze als terugweg |
| Mirror Data Table | Een animatie gespiegeld afspelen | Een draai-aanval naar rechts maken en de linkse spiegelen: half zoveel animaties per stap. Let op: ons personage is niet symmetrisch (in Robotbeen-B is het linkerbeen robot, het rechterbeen mens), dus een gespiegelde slag zet het andere been onder spanning. Bruikbaar voor armslagen, niet voor trappen en niet als het onderlijf de robotprogressie moet tonen |
| Look-at op hoofd en nek | Hoofd draait al naar het volgende doelwit | Staat al in de spec (taak 4); hoort hier ook bij: de doelwissel begint met de blik |

## Voorstel voor ons project

In volgorde van effect tegen moeite. Stap 1 en 2 zijn snel en hebben geen nieuwe animaties nodig; stap 3 is het echte werk.

### 1. Vroeg draaien in plaats van over de hele slag

In `setup_attack_montage` op elke aanval `warp_rotation_time_multiplier` zetten, zo dat de draai klaar is rond het einde van de aanloop (voor de meeste slagen 0,15 tot 0,25 s), plus een `warp_max_rotation_rate` als vangnet. Test: een nieuwe meting in `RealTurnAttackPerSector` en een test voor stap 2 en 3 met een pop op 90 en 180 graden, die nakijkt dat de capsule na de aanloop binnen een paar graden van het doelwit staat en dat de slag nog raakt.

Verwachting: het schaatsen wordt een snelle draai op de voeten. Bij 180 graden zal dat nog altijd geforceerd ogen, want de slag zelf is een slag naar voren. Daarvoor is stap 3.

### 2. Korte, inertiale overgang tussen slagen

- Een Inertialization-node in `ABP_Unarmed` (net voor de output, na de montage-slot), via Unreal MCP.
- In `fase2_assets.py` voor aanvalsmontages `blend_in` op inertiaal en 0,1 tot 0,15 s.
- Op het UAF-personage apart nakijken (UAF heeft een eigen blend-stack).

Verwachting: het zwevende tussenstuk verdwijnt. De vervolgslag begint meteen en het lichaam "valt" in de nieuwe slag.

### 3. Richtingsvarianten voor stap 2 en 3, die beginnen waar de vorige slag eindigt

Dit is wat Arkham en Absolver doen, en wat de draai echt goed maakt.

- **Welke varianten**: per vervolgstap vier vakken (opzij links, opzij rechts, schuin achter, achter), niet de zeven van stap 1. Midden in de combo staat het personage al in gevechtshouding en is de keuze van het ledemaat belangrijker dan de precieze hoek: links een linkse elleboog of backfist, rechts een rechtse hoek of elleboog, achter een trap naar achter of een draaiende backfist. Skew Warp draait de rest bij (met stap 1 hoogstens een veertigtal graden, en vroeg).
- **Beginpose**: elke variant van stap N begint in de pose waarin de slag van stap N-1 zijn combovenster opent. Dat is het recept van Absolver, en het betekent dat `draai_aanval.py` een nieuwe modus krijgt: in plaats van een GASP-draai uit stilstand neemt hij als begin de pose van de vorige slag op het combomoment, en laat die in 0,1 s overgaan in de draai. Dan is er bij het spelen niets meer te mengen.
- **Bron van de beweging**:
  - Kimodo, met de beschrijving van een draai die eindigt in een slag met een bepaald ledemaat (de promptstudie van 17 dec: een draai alleen lukte, een draai gevolgd door een slag nog niet). `kimodo_aanval.py` geeft al pose-sleutels mee (`pose_keyframes`), dus de beginpose kan als sleutel op het eerste frame. Het eerste om te proberen.
  - GASP-pivots (`GASP/Run`, `GASP/Walk`) als onderlijf, met het bovenlijf van een bestaande slag, zoals de openingsaanval gebakken is.
  - [Flexible Combat System - Basic](https://www.fab.com/listings/40d402ad-0b0d-42c5-ab14-fffe458f6308) uit Jonas' Fab-bibliotheek: 50 combat-animaties, nog niet bekeken op draaiende slagen. Toevoegen vraagt Jonas' ja.
- **Kimodo regisseren in plaats van alleen beschrijven** (Jonas' ja, 18 dec 2026): zie de uitwerking hieronder.
- **Stap 3 eindigt in een neutrale houding**: dan kan de combo na stap 3 terug naar stap 1 zonder een nieuwe set overgangen. Dat is de Arkham-keuze.

#### Uitwerking: een draai-slag regisseren met Kimodo

Tot nu toe gaf `kimodo_aanval.py` Kimodo vooral een zin, en hooguit een eindeffector op de hand. De promptstudie leerde dat tekst geen hoek, afstand of houding vastlegt ([`kimodo-prompting.md`](kimodo-prompting.md), regel 6: "los afstand, plaats en exacte houding op met een pad, target transforms of een eindeffector"). Een draai-slag midden in de combo is precies zo'n geval: de hoek en de beginhouding liggen vast, alleen de beweging ertussen moet het model maken. AnimGenOffline kan dat: een personage een traject laten volgen, sleutelposes zetten en de beweging in tekst beschrijven ([Loops Creative Studio](https://loopscreativestudio.com/labs/unreal-5-9-animgenoffline-kimodo/), [NVIDIA](https://developer.nvidia.com/blog/whats-new-for-game-developers-ai-animation-and-rtx-tools-2/)).

Recept per variant (voorbeeld: stap 2, vijand 90 graden rechts):

| Kanaal in de sequence | Op welk frame | Wat |
|---|---|---|
| Pose-sleutel, heel het lichaam | 0 | De pose van de vorige slag (`SECOND_STRIKE` voor stap 3, de slag van stap 1 voor stap 2) op het moment dat haar combovenster opent. Zo begint de variant exact waar de vorige eindigt (het recept van Absolver) |
| Root-transform (target transform) | einde van de draai, rond 0,25 s | Dezelfde plek, 90 graden gedraaid. Geen spline: een draai ter plaatse heeft geen pad nodig, en een spline gaf in 5.9 een gebakken animatie die ter plaatse bleef lopen ([forum](https://forums.unrealengine.com/t/ue-5-9-preview-kimodo-animgenoffline-exported-animation-walks-in-place/2856312)). De uitval naar voren voegt het script toe, zoals nu |
| Beschrijving | hele sectie | Eén zin met de draai en het ledemaat, bijvoorbeeld "pivots on the left foot and drives a right elbow". Twee beschrijvingen met een sleutel ertussen als de volgorde niet klopt (P11 en P12 uit de promptstudie) |
| Eindeffector op de hand (optioneel) | raakmoment | Alleen als de slag anders mis gaat: een effector remde de stoot in de proef af van 440 naar 178 cm/s |

`kimodo_aanval.py` heeft de bouwstenen al (`transform_keyframes`, `pose_keyframes`, `add_effector_target_keys`). Wat erbij moet: de pose van een bestaande animatie op een tijdstip als pose-sleutel, en een root-sleutel met rotatie. Het script blijft meten zoals nu (draaihoek, raakt de slag, snelheid van de vuist) en bewaart alleen wat de eisen haalt. Eerste proef: één variant, stap 2 naar rechts, met acht seeds (`NumVariations`), op de desktop.

#### UAF AnimGen

5.9 heeft naast AnimGenOffline (in Sequencer) ook **UAF AnimGen**, dat het genereren in het Unreal Animation Framework brengt ([release notes, via Loops Creative Studio](https://loopscreativestudio.com/labs/unreal-5-9-animgenoffline-kimodo/)). Wat het precies kan, staat nergens openbaar uitgelegd; de plugin en zijn documentatie zitten bij de engine op de desktop. Voorstel:

- Eerst nalezen wat UAF AnimGen doet (de plugin in `Engine/Plugins/Experimental/Animation` en zijn voorbeelden). Genereert het tijdens het spel of alleen in de editor? Kan het een overgang maken van de huidige pose naar een gekozen slag?
- Gebruiken op `BP_UAFProefCharacter`, niet op het spelerspersonage: de combat draait op de Animation Blueprint tot we overstappen (Jonas, 15 dec 2026). Wat goed werkt in de editor, bakken we naar een Anim Sequence, zodat beide runtimes het kunnen spelen.
- Kan het tijdens het spel overgangen maken, dan is het een kandidaat voor later, naast Pose Search. Nu niet: geen spellogica die alleen op UAF draait.

### 4. Pose Search als proef

Als stap 3 genoeg varianten oplevert: Pose Search laten kiezen welke variant en vanaf welk frame, op basis van de huidige pose en de richting naar het doelwit. Dan hoeft de beginpose niet exact te kloppen en kan een vervolgslag ook vroeg of laat in het combovenster starten. Dit is experimenteel en hoort pas na stap 3: zonder genoeg varianten valt er niets te kiezen.

### 5. Het hoofd eerst

De look-at van taak 4 in de spec. Klein, en het verkoopt de doelwissel: het hoofd draait al tijdens de vorige slag.

## Wat ik niet kon nagaan

- Geen GDC-video bekeken: de talks staan achter de GDC Vault of op YouTube, en vanuit deze cloudsessie kan ik geen video's afspelen. De God of War-talk en de Spider-Man-animatietalk van GDC 2024 ([Thwips and Hugs](https://gdcvault.com/play/1034543/Animation-Summit-Thwips-and-Hugs)) zijn het bekijken waard.
- De uitspraken over Arkham en Assassin's Creed buiten de bronnen zijn waarnemingen uit de games, geen gepubliceerde techniek.
- `warp_rotation_time_multiplier` en de inertiale montageblend zijn uit de documentatie; nog niet in ons project gemeten.

## Volgende stap

Stap 1 en 2 samen als één kleine bouwronde (script en Animation Blueprint, een test voor stap 2 en 3), dan spelen met Jonas. Daarna stap 3 per vervolgstap, te beginnen met stap 2.
