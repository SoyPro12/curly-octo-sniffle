# MotionBricks: bruikbaar voor vloeiende overgangen?

Onderzocht op 17 dec 2026, na Jonas' vraag of NVIDIA MotionBricks helpt met zijn topprioriteit: animaties die vloeiend in elkaar overlopen, en een draai naar een nieuw doelwit die per draaihoek past en naadloos in de eerste aanval overgaat (zie [`../projectomschrijving.md`](../projectomschrijving.md#principes-voor-beweging-en-gevoel-jonas-17-dec-2026)).

Gelezen: de repository [NVlabs/motionbricks](https://github.com/NVlabs/motionbricks) (versie 0.2.0 van 23 okt 2026, README, model card, runtime-API, ONNX-documentatie), de [paper](https://arxiv.org/abs/2604.24833) (via een samenvatting voor de hoofdstukken 7 en 8 en de bijlagen) en het [model op Hugging Face](https://huggingface.co/nvidia/MotionBricks). Dezelfde dag, na Jonas' ja, liep een eerste proef op de desktop (RTX 3090), zonder editor en zonder de game aan te raken. De uitkomst staat in [Proef op de desktop](#proef-op-de-desktop-17-dec-2026).

## Kort

MotionBricks is technisch precies het soort model dat overgangen maakt: het krijgt de laatste vier poses van het personage en één tot vier doelposes, en vult de beweging ertussen in (0,6 tot 1,9 s). Maar het is vandaag geen kant-en-klaar stuk voor onze game:

- De Unreal-plugin uit de paper is niet vrijgegeven. Wat openbaar is, is een Python-runtime met TensorRT en de modellen als ONNX.
- Het model kent alleen het SOMA-skelet. Naar onze mannequin moet er geretarget worden, en de paper zegt zelf dat het retargeten tijdens het spel in hun UE5-demo "snel maar van lage kwaliteit" was.
- Het is getraind op studio-opnames van mensen, vooral locomotion. Snelle freeflow-aanvallen met warp-vensters en raakvensters maakt het niet.

Advies: het draaiprobleem uit Jonas' feedback lossen we in fase 3 op met wat UE 5.9 al heeft (zie [Het draaiprobleem nu oplossen](#het-draaiprobleem-nu-oplossen)). MotionBricks is de moeite van één kleine proef waard als **bron van overgangsanimaties**, offline, naast Kimodo: de eindpose van aanval A en de beginpose van aanval B onder een hoek erin, een draai-overgang eruit. Tijdens het spel gebruiken we het nu niet. De proef bevestigt dat: MotionBricks is snel en draait precies tot de gevraagde hoek, maar bij een draai op de plek glijden de voeten, en het kiest uit zichzelf trage overgangen.

## Wat MotionBricks is

| | |
|---|---|
| Wat het doet | Vult beweging in tussen vier recente poses (context) en een tot vier doelposes (target), op 30 Hz. Het model kiest zelf hoe lang de overgang duurt. Langere beweging ontstaat door generaties aan elkaar te ketenen: de laatste vier gespeelde poses worden de context van de volgende |
| Opbouw | Drie modules, samen ongeveer 200 miljoen parameters: een root-module (duur en pad van de root), een pose-module (transformer die bewegingstokens voorspelt) en een decoder (VQ-VAE) |
| "Smart Primitives" | Doelposes die rond een object of een snelheid geplaatst worden, zodat lopen, rennen, stoppen, over iets springen en gaan zitten als bouwstenen aan elkaar klikken, zonder hertraining |
| Invoer | Alleen poses en root-gegevens. Geen tekst (daarvoor is Kimodo er), geen scènegeometrie |
| Uitvoer | Per beeld de root, gewrichtsposities, rotaties en voetcontacten (hiel en teen, links en rechts) |
| Snelheid | Volgens de ONNX-documentatie, op een RTX 4090 met TensorRT: 2,5 ms per generatie in FP32, 1,3 ms in gemengd FP16. Een generatie gebeurt alleen bij een nieuw doel of als de buffer leegloopt, niet elke frame |
| Skeletten | SOMA (30 botten, dezelfde familie als Kimodo, geen vingers) en de Unitree G1-robot |
| Data | Bones RigPlay 1: ongeveer 350.000 clips, 700 uur, 36 categorieën. Locomotion is veruit de grootste groep. De paper noemt "combat" in één zin; welke aanvallen of ontwijkingen erin zitten, staat nergens. Bij de voorbeeldclips zitten wel drie "combat quickstep"-draaien (90°, 180° en 360°) |

## Past het bij ons project?

| Vraag | Antwoord |
|---|---|
| Unreal | Geen plugin. De paper beschrijft hun demo: ONNX-modellen in een eigen C++-plugin met TensorRT, een StateTree voor de toestanden, en een node in de Anim Graph die alleen bij een nieuw doel het model aanroept. Een belofte om die plugin uit te brengen staat er niet in. Zelf bouwen kan via NNE (Unreal laadt ONNX) of TensorRT, maar dat is een eigen project |
| Skelet | SOMA, niet `SK_Mannequin`. Kimodo zit in hetzelfde geval en de Kimodo-plugin in UE 5.9 bouwt de retargeters naar de mannequin vanzelf (zie [`../specs/kimodo-proef.md`](../specs/kimodo-proef.md)). Offline kunnen we dat dus waarschijnlijk hergebruiken. Tijdens het spel kost het retargeten elke frame, en de makers noemen hun eigen versie zwak |
| Licentie | Code onder Apache 2.0. Gewichten onder de NVIDIA Open Model Agreement, die commercieel gebruik toelaat; de model card noemt games uitdrukkelijk. Let op: de voorbeeldclips (BVH) vallen onder een evaluatielicentie en mogen niet in de game. Doelposes moeten uit onze eigen animaties komen |
| Hardware | TensorRT vraagt een NVIDIA-kaart. Getest is alleen een RTX 4090 onder Windows. De desktop (RTX 3090, 24 GB) kan het zeker draaien. Op de laptop (RTX 3050, 4 GB) stond de editor met Kimodo al op 3,7 GB; het FP16-model alleen is 380 MB groot. De laptop blijft de ondergrens van de game, dus een runtime-versie zou daar eerst gemeten moeten worden |
| Onze tests | Onze combat steunt op meetbare animaties: warp-venster, raakvenster, combovenster, root die zelf afstand aflegt (`RealMovesetIsComplete`). Wat MotionBricks tijdens het spel maakt, is elke keer anders en staat niet in een montage. Daar haken die tests niet op in. Een offline gegenereerde overgang is gewoon een Anim Sequence en loopt door dezelfde tests |
| Freeflow-aanvallen | Niet zijn sterkte. Net als Kimodo maakt het menselijke opnames na; snelheid, overdrijving en de "mechanische versnellingen" uit Jonas' principes moeten erbij gemaakt worden. Waar het wel goed in zou moeten zijn: voetenwerk, stappen, draaien, stoppen en weer vertrekken, precies de stukken tussen de aanvallen |

## Vergelijking

| | MotionBricks | Kimodo (Guided Animation) | Motion Matching (Pose Search) | Inertialisatie, Motion Warping en draaivarianten |
|---|---|---|---|---|
| Wat het is | Generatief model, van pose naar pose | Generatief model, uit tekst, pad of sleutelposes | Kiest elke frame de best passende pose uit een database met eigen animaties | Bestaande technieken in UE 5.9 voor overgangen tussen montages |
| Waar het draait | Python en TensorRT, buiten Unreal | In de editor, alleen offline | In de game, op de CPU | In de game |
| Sterk in | Overgangen tussen twee gegeven poses, locomotion | Menselijke bewegingen uit een zin: reacties, vallen, gebroken gang | Vloeiende locomotion en starts, stops en draaien, als de database ze bevat | Precieze, testbare combat: elke aanval is een montage die we meten |
| Zwak in | Freeflow-aanvallen, ons skelet, geen UE-plugin | Snelle aanvallen, overgangen naar een exacte pose | Hangt helemaal af van de animaties in de database | Elke draai of overgang moet als animatie bestaan |
| Stand bij ons | Niet geprobeerd | Getest, één stoot in de combo | In UE 5.9 aanwezig (ook op UAF), nog niet gebruikt | Motion Warping en montages in gebruik sinds fase 1 |

Ze sluiten elkaar niet uit. Motion Matching en de bestaande technieken spelen in de game. Kimodo en MotionBricks kunnen de animaties maken die daarin ontbreken: Kimodo uit een beschrijving, MotionBricks als overgang tussen twee poses die we al hebben.

## Het draaiprobleem nu oplossen

Jonas' feedback was: bij een doelwissel met de stick moet de draai passen bij de hoek (tot 360°) en vloeiend in de eerste aanval overgaan. Daarvoor is MotionBricks niet nodig. Voor fase 3 stellen we dit voor, in deze volgorde:

1. **Draai-aanvallen per hoekvak.** Naast elke openingsaanval varianten voor ongeveer 90° links en rechts en 180°, waarin de draai op het standbeen en de heupen al in de slag zit. De moveset kiest al op afstand; een hoekvoorwaarde erbij is hetzelfde soort regel in testbare C++. Motion Warping draait de rest van de hoek bij, binnen het vak dus hoogstens een paar tientallen graden in plaats van tot 180°.
2. **De draai spreiden over de aanzet.** De rotatie-warp loopt over het hele warp-venster en begint met de heupen, niet in één klap in de eerste frames. Het hoofd kijkt al naar het volgende doelwit tijdens de lopende slag (principe 2), zodat de draai daar al begint.
3. **Inertialisatie bij elke overgang.** Montages starten met een inertiale blend in plaats van een lineaire crossfade, zodat er geen zwevend tussenstuk is.
4. **Waar halen we die draaivarianten?** In deze volgorde: de Fab-catalogus (Flexible Combat System - Basic heeft 50 combat-animaties; draaivarianten nakijken), Kimodo met een beschrijving als "turns sharply to the left and throws a punch", en pas daarna MotionBricks als de proef hieronder goed uitvalt.
5. **Motion Matching voor voetenwerk buiten de slag.** Voor stappen, ontwijken en herpositioneren tussen vijanden past Motion Matching beter dan een state machine. Dat staat al als optie in de projectomschrijving; met de draaiproblemen erbij wordt het een sterke kandidaat voor fase 3 of 4.

Dit hoort in de spec van fase 3, niet in deze notitie. De thread die fase 3 bouwt, kan het daar opnemen.

## Voorstel voor een proef

Dit was het voorstel; stap 1 en een deel van stap 3 zijn gedaan, zie hieronder. Klein, offline, op de desktop (RTX 3090), zonder iets aan de game te veranderen. Ze vraagt Jonas' ja omdat ze downloadt: de Python-omgeving met TensorRT (een paar GB) en het SOMA-model (380 MB in FP16, 758 MB in FP32).

1. De repository clonen met `git lfs pull` en `uv sync`, en de Inbetweener-demo draaien. Meten: tijd per generatie en videogeheugen op de 3090.
2. Twee poses uit onze eigen animaties naar SOMA brengen: de laatste vier frames van `AM_Attack_01` en de eerste frames van dezelfde slag, 90° en 180° gedraaid. Voor het retargeten eerst kijken of de SOMA-retargeters van de Kimodo-plugin bruikbaar zijn.
3. MotionBricks de overgang laten maken, terug naar de mannequin, en als Anim Sequence importeren.
4. Oordeel met Jonas: is de overgang beter dan wat Motion Warping nu doet? Haalt ze de eisen die we ook aan een Kimodo-animatie stellen (root, begin en einde, lengte)?

Valt ze goed uit, dan wordt MotionBricks een tweede generator naast Kimodo, met een script zoals `kimodo_aanval.py`. Valt ze tegen, dan kost dat een middag en twee downloads.

## Proef op de desktop (17 dec 2026)

Gedraaid op Jonas' desktop (RTX 3090, 24 GB), in `C:\Users\Gebruiker\Claude projects\motionbricks-proef`, buiten de game-repo. De Unreal Editor bleef dicht. MotionBricks 0.2.0, het SOMA-model, met de Python-runtime en TensorRT. Alles staat in die map: `resultaten\verslag.md` met alle tabellen, 32 BVH's, 32 gifs (boven- en schuinaanzicht, voetcontact in rood) en de scripts `scripts\bench.py` en `scripts\turns.py`. De voorbeeldclips van NVIDIA en wat ervan afgeleid is, blijven in die map: ze vallen onder een evaluatielicentie.

### Snelheid en geheugen

| | FP16 | FP32 |
|---|---|---|
| Eén generatie (0,6 tot 1,9 s beweging) | ongeveer 2,2 ms | ongeveer 4,0 ms |
| Extra videogeheugen | 0,7 GB | 1,5 GB |
| Eerste TensorRT-build (eenmalig) | 160 s | 67 s |
| Laden daarna | ongeveer 1 s | ongeveer 1 s |

Snelheid is dus geen probleem, ook niet voor gebruik tijdens het spel. Het videogeheugen zou op de laptop (4 GB, editor met Kimodo al op 3,7 GB) wel krap zijn.

### Draaien van 90° en 180°

Zestien gevallen per precisie: 90° links, 90° rechts en 180°, ter plaatse en 0,5 m verder, met 1, 2 of 4 doelposes. Context en doel kwamen uit een "combat quickstep"-clip van NVIDIA.

- De eindhoek klopt overal binnen 0,1°, de eindplek binnen 1 mm. Twee keer hetzelfde vragen geeft dezelfde uitkomst.
- **De voeten glijden bij een draai op de plek.** Het punt dat op de grond staat, schuift mediaan ongeveer 20 cm/s; in de echte opname is dat 1,6 cm/s. Bij 90° links schuift de rechtervoet 45 cm zonder op te tillen. Met 0,5 m vooruit is het ongeveer de helft.
- Het model kiest steeds de langste toegelaten duur (1,67 s). Dat is traag voor combat. Met een opgelegde duur van 0,6 s klopt de hoek nog, maar stapt het personage nauwelijks: het draait op zijn voeten rond als op schaatsen.

### Retargeten naar de mannequin

Alleen bestanden gelezen in de engine, de editor bleef dicht:

- De Kimodo-plugin heeft een SOMA-mesh en -skelet (`soma_neutral`). De 30 botten die MotionBricks maakt, staan daar met dezelfde naam in; alleen vingers en eindbotten ontbreken.
- Een IK Rig of IK Retargeter naar de mannequin staat er niet als asset. AnimGenOffline bouwt ze tijdens het werk in C++.
- Er is geen Python in de plugins die BVH importeert. MotionBricks schrijft zelf ook geen BVH; voor de proef is een eigen writer gemaakt (heen en terug inlezen klopt). Van BVH naar `soma_neutral` in Unreal is nog een stap, via Blender naar FBX of met een klein script. Niet getest.

### Wat installeren vroeg

- `uv sync` faalde eerst: uv kon zijn Python niet in `AppData\Roaming` zetten. Python en de cache in de proefmap zetten loste het op. De letterlijke fout staat in het verslag.
- Op C: ging de vrije ruimte van 38,6 naar 27,5 GB. Daarvan is 4,65 GB downloadcache (`uv-cache` in de proefmap) die weg mag.

### Wat de proef zegt

MotionBricks maakt een draai die precies uitkomt, maar met glijdende voeten en in een tempo dat niet bij freeflow past. Voor de snelle draai bij een doelwissel blijft het plan uit [Het draaiprobleem nu oplossen](#het-draaiprobleem-nu-oplossen) staan: draai-aanvallen uit echte animaties. MotionBricks kan nog nuttig zijn voor rustiger voetenwerk tussen vijanden, maar alleen met voeten die in Unreal vastgezet worden (foot locking of voet-IK). Dat is een volgende, aparte proef: één BVH via Blender naar FBX, op `soma_neutral`, retargeten naar de mannequin en voet-IK erop. Die doen we pas als fase 3 laat zien dat het nodig is.

## Wanneer opnieuw bekijken

- Als NVIDIA of Epic de UE5-plugin uitbrengt. Epic bouwde Kimodo al in UE 5.9 in, dus MotionBricks in een latere versie ligt voor de hand. Dan is een runtime-proef de moeite: overgangen die tijdens het spel ontstaan, precies waar Jonas om vraagt.
- Als er een model komt op een skelet dat dichter bij de mannequin ligt, of met beter retargeten.

## Bronnen

- [NVlabs/motionbricks op GitHub](https://github.com/NVlabs/motionbricks): README, `docs/soma_model.md`, `docs/onnx_inference.md`, `docs/runtime_api.md`, `docs/scene_preview.md`, `CHANGELOG.md`
- [Paper op arXiv (2604.24833)](https://arxiv.org/abs/2604.24833), ACM Transactions on Graphics 45(4), 2026
- [nvidia/MotionBricks op Hugging Face](https://huggingface.co/nvidia/MotionBricks)
- [Projectpagina](https://nvlabs.github.io/motionbricks/) en [NVIDIA Research](https://research.nvidia.com/labs/dair/publication/motionbricks2026/)
- [NVIDIA Open Model Agreement](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-agreement/)
