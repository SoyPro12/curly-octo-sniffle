# Spec: proef met Guided Animation (Kimodo)

De proef die na roadmapfase 2 gepland stond in [`projectomschrijving.md`](../projectomschrijving.md#animatie) en in [`fase-2-combo.md`](fase-2-combo.md#open-vragen): één eigen aanval genereren met Guided Animation en ze in de combo zetten. Gebouwd volgens [`werkwijze-agents.md`](../werkwijze-agents.md).

> Stand op 16 dec 2026: de proef is gelopen. Guided Animation draait op de laptop, en een gegenereerde stoot staat als tweede slag in de combo; Jonas heeft beslist dat ze voorlopig blijft. Het oordeel en het advies staan in [Verslag en advies](#verslag-en-advies).

## Doel

De tweede slag van de combo speelt een animatie die we zelf gegenereerd hebben met Kimodo, in plaats van `MM_Attack_02` uit de template. De speler merkt verder geen verschil: de slag kiest een doelwit, warpt ernaartoe en raakt.

De proef moet drie vragen beantwoorden, ook als het antwoord nee is:

1. Draait Guided Animation op de laptop (16 GB werkgeheugen, 4 GB videogeheugen)?
2. Houdt een geëxporteerde animatie haar root motion, zodat Motion Warping ermee werkt?
3. Is het resultaat goed genoeg om in de game te staan, en hoeveel werk kost één aanval?

## Wat erin zit en wat niet

Erin:

- De eerste generatie op de laptop, met metingen van werkgeheugen, videogeheugen en tijd.
- Een herhaalbaar script dat de aanval genereert, meet, bijknipt en exporteert als Anim Sequence op het skelet van het personage.
- De gegenereerde aanval als tweede stap van `DA_Moveset_Unarmed`, met warp-venster, raakvenster, combovenster en de curve `DisableFootIK`, zoals elke aanval sinds fase 2.
- Tests die bewaken dat elke slag van de combo een doelwit op afstand bereikt, en dat de root van elke aanvalsanimatie in haar warp-venster zelf afstand aflegt. Ze meten bereik, vensters en de weg van de root. Of de voeten die weg ook stappen, meten ze niet.
- Een verslag met advies: waarvoor is Guided Animation bruikbaar in de volgende fases?

Niet erin:

- Meer dan één gegenereerde animatie. Reacties van de pop, de gang per robotniveau en baasanimaties volgen pas als de proef goed uitvalt.
- Animaties bijwerken in Cascadeur of met Control Rig. Sleutelposes en eindeffectoren van Kimodo zelf mogen wel, als een beschrijving alleen niet volstaat.
- Een omweg rond de afscherming van Llama 3. Krijgt Jonas geen toegang van Meta, dan stopt de proef daar en gaat het advies over de alternatieven.
- Het Kimodo-model of de tekstencoder in de repo. Alleen de geëxporteerde animatie komt in git.

## Gedrag

De combo zelf verandert niet; de regels van [`fase-2-combo.md`](fase-2-combo.md#gedrag) blijven gelden. Wat verandert, is de animatie van stap 1 (de tweede slag).

| Situatie | Resultaat |
|---|---|
| Tweede druk in de combo | `AM_Attack_Kimodo_01` speelt in plaats van `AM_Attack_02` |
| De tweede slag is de eerste op een doelwit tot `MaxWarpDistance` ver | Het personage warpt ernaartoe en raakt, zoals bij de slagen uit de template |
| De plugins `Kimodo` en `AnimGenOffline` staan uit | De game werkt ongewijzigd: de geëxporteerde animatie is een gewone Anim Sequence en hangt niet van de plugins af |
| De gegenereerde slag bevalt niet | Eén regel in `fase2_assets.py` zet `AM_Attack_02` terug; die montage blijft bestaan en bijgehouden |

Een gegenereerde animatie wordt pas een aanval als ze dit haalt. Het script meet het; niemand schat het op het oog.

| Eis | Maat |
|---|---|
| Root motion vooruit | De root beweegt in dezelfde richting als bij `MM_Attack_02`, minstens de helft van diens afstand (90 cm in het warp-venster, dus minstens 45 cm), met een zijwaartse afwijking van hoogstens een vijfde van de afstand vooruit. Een animatie waarvan de root ter plaatse blijft, valt af. Bij de bewaarde route schrijft het script de root zelf, dus die route haalt deze eis altijd |
| Eén hand slaat | De meting van `fase2_assets.py` slaagt ongewijzigd: voor elke startafstand van 90 cm tot `MaxWarpDistance` komt de hand minstens `REACH_MARGIN` (8 cm) binnen de straal van haar raakvenster, en minstens `HIT_MARGIN` (0,05 s) voor het venster sluit |
| Lengte | Bijgeknipt tussen 0,8 en 1,6 s, zoals de slagen uit de template (1,0 tot 1,67 s) |
| Begin en einde | Het bekken staat in de eerste en de laatste frame binnen 10 cm van zijn hoogte in `MM_Idle`, zodat het in- en uitfaden geen sprong geeft |
| Geen verwijzing naar de plugin | `AS_Attack_Kimodo_01` en `AM_Attack_Kimodo_01` laden met de plugins uit |

## Grens C++ en Blueprint

Elke builder werkt alleen aan zijn eigen kolom. Wat hier niet staat, wordt niet gebouwd.

| Onderdeel | C++ (`ue-cpp-builder`) | Blueprint en assets (`ue-blueprint-builder`) |
|---|---|---|
| Logica en regels | Geen nieuwe spellogica. Eén nieuw testscenario in `RRCombatTestScene.cpp` | Geen |
| Haken | Geen nieuwe. De bestaande volstaan: `URRMoveset`, `URRAnimNotifyState_HitWindow`, `URRAnimNotifyState_ComboWindow` | `AM_Attack_Kimodo_01` gebruikt de bestaande notify states |
| Data en afstelling | Geen | `AS_Attack_Kimodo_01` (de geëxporteerde animatie), `AM_Attack_Kimodo_01`, en stap 1 van `DA_Moveset_Unarmed` |
| Input en UI | Geen | Geen |

Er wordt geen naam hernoemd of verwijderd, dus er is geen CoreRedirect nodig.

Waar de assets komen: `/Game/Combat/Animations/AS_Attack_Kimodo_01` en `/Game/Combat/Animations/AM_Attack_Kimodo_01`. De level sequence waarin gegenereerd wordt, staat onder `/Temp` en wordt nooit bewaard: ze verwijst naar klassen van een editorplugin, en zo'n asset hoort niet in de content van de game. Het recept (beschrijving, seed, duur, kwaliteit, het bijgeknipte bereik) staat in het script.

## Bronnen

- Fab-catalogus ([`../fab-catalogus.md`](../fab-catalogus.md)): Flexible Combat System - Basic heeft 50 combat-animaties. Dat is het alternatief als de proef mislukt; een pack toevoegen vraagt Jonas' ja. Voor de proef zelf is geen pack nodig.
- UE 5.9 ([`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md)): Guided Animation is experimenteel. De terugweg staat in de tabel hierboven: de plugins zijn alleen voor de editor, het resultaat is een gewone animatie, en de templateslag blijft één regel ver.
- De gidsen van de plugins zelf, in de engine: `Engine/Plugins/Experimental/Animation/Kimodo/Content/Python/kimodo_toolset/KimodoPythonGuide.md` en `.../AnimGenOffline/Content/Python/animgenoffline_toolset/AnimGenOfflinePythonGuide.md`. Ze beschrijven elke functie met een werkend voorbeeld. De builder leest de secties die hij nodig heeft met `animgenoffline_agent.guide("<sectie>")` en `animgenoffline_agent.guide("<sectie>", "Kimodo")`.
- Licenties, zoals de bronnen ze zelf vermelden: het model `nvidia/Kimodo-SOMA-RP-v1.1` valt onder de NVIDIA Open Model License en noemt zichzelf klaar voor commercieel gebruik, met games als voorbeeld. De tekstencoder valt onder de Meta Llama 3 Community License. Wat dat betekent voor een uitgebrachte game, kijken we na voor een release; voor de proef volstaat dat Jonas de licentie zelf aanvaardt.

## Wat we al weten

Gemeten of gelezen op 16 dec 2026, op Jonas' laptop.

- **Toegang.** Het token staat in de editor (`hugging_face_token_set` is waar). Om 12:25 weigerde Kimodo te laden: het token had geen toegang tot `meta-llama/Meta-Llama-3-8B-Instruct`, en het account SoyPro stond niet op de lijst van dat model. Kimodo controleert de toegang voor elke download (`auth_check` in `kimodo_generate.py`), dus er was niets gedownload. Jonas vroeg de toegang aan, en om 12:52 kon het account het model lezen. Of het token in de editor van datzelfde account is, blijkt bij de eerste keer laden.
- **Het personage van de game werkt als doel.** Het spelerspersonage gebruikt `SKM_Quinn_Simple` op het skelet `SK_Mannequin`. Een Kimodo-personage op die mesh krijgt vanzelf retargeters, zonder fout, en `can_generate` is waar. De eindeffectoren komen uit op `hand_l`, `hand_r`, `foot_l`, `foot_r` en `pelvis`, de root is `root`. De export staat standaard op "begin in de oorsprong".
- **Een nieuw personage staat op de bewegingsbron Sequencer.** Zonder pad blijft de animatie dan ter plaatse, wat de beschrijving ook zegt. Dat kan de forummelding uit de preview verklaren (een export die ter plaatse loopt), maar nagekeken is dat niet. Voor een aanval moet de bron `GeneratedAnimation` zijn.
- **Geheugen.** De standaard past op papier: het bewegingsmodel op de GPU (1,2 GB videogeheugen) en de tekstencoder in 4 bit op de CPU (ongeveer 6 GB werkgeheugen). De eerste keer laden zet de volle gewichten om en piekt rond 14 GB werkgeheugen; daarna staat er een cache van 4 tot 5 GB onder `Intermediate/`. Beide getallen komen uit de plugin zelf en zijn hier nog niet gemeten.
- **De laptop zat aan zijn grens.** Met de editor, Chrome, de Epic Games Launcher en Steam open was 32,5 van de 33,2 GB toewijsbaar geheugen in gebruik en 1 GB werkgeheugen vrij. De editor zelf hield 1,7 GB videogeheugen vast, alle programma's samen 2,9 van de 4 GB. Na het sluiten van de editor was 16,1 GB toegewezen en 7,2 GB vrij: de editor weegt dus veel zwaarder dan de 6,7 GB die Windows als zijn eigen geheugen toont.
- **Download.** 17,5 GB voor de tekstencoder en 1,1 GB voor het model, naar `%USERPROFILE%\.cache\huggingface`. Er is 115 GB vrij.

## Taken

Eén taak is één beurt van één builder. Na elke taak volgt een review door `ue-qa-reviewer`; pas daarna begint de volgende. Taak 1 hangt niet van Kimodo af en kan eerst.

| Nr | Wie | Taak | Klaar als |
|---|---|---|---|
| 1 | `ue-cpp-builder` | Het scenario "elke slag bereikt een ver doelwit". Zie [Taak 1](#taak-1-elke-slag-bereikt-een-ver-doelwit) | Volledige build geslaagd, alle tests groen, het nieuwe scenario op beide personages |
| 2 | Hoofdsessie | De eerste generatie op de laptop. Zie [Taak 2](#taak-2-de-eerste-generatie) | Eén animatie gegenereerd, of vastgesteld waarom het niet lukt, met de metingen |
| 3 | `ue-blueprint-builder` | Het script `kimodo_aanval.py` en de geëxporteerde animatie. Zie [Taak 3](#taak-3-genereren-en-exporteren) | `AS_Attack_Kimodo_01` bestaat, haalt de eisen uit de tabel, en het script meldt de metingen |
| 4 | `ue-blueprint-builder` | De aanval in de combo. Zie [Taak 4](#taak-4-de-aanval-in-de-combo) | `fase2_assets.py` slaagt met de nieuwe aanval, in Play in Editor bekeken, een korte opname voor Jonas |
| 5 | Hoofdsessie | Build, alle tests, verslag, docs en vault | `Tools/build-and-test.ps1` groen, het verslag in deze spec |

### Taak 1: elke slag bereikt een ver doelwit

Voor deze taak bewaakte `RealFirstStrikeHitsNearMaxWarpDistance` dit alleen voor slag 1. Slag 2 en 3 speelden in de tests altijd vanaf de aanvalsafstand, waar een animatie zonder root motion ook raakt. Fase 3 laat elke slag een nieuw doelwit kiezen, dus elke slag moet de afstand kunnen overbruggen.

- Een nieuw scenario in `RRCombatTestScene.cpp`, geregistreerd in `RRCombatComponentTests.cpp` en `RRUAFProefTests.cpp`: voor elke stap van de moveset van het personage staat het doelwit van die slag vlak binnen `MaxWarpDistance`. De slag warpt tot bij de pop en raakt. Aantal stappen, schade en afstanden komen uit de assets, geen getal uit deze spec.
- Hoe de test bij stap 1 of 2 komt met een ver doelwit, kiest de builder: de eerdere slagen op een pop dichtbij die daarna geen doelwit meer is, of een andere weg die het component niet omzeilt. `RealFirstStrikeHitsNearMaxWarpDistance` mag opgaan in het nieuwe scenario als dat geen dekking kost.
- De builder schakelt voor de nieuwe test de logica tijdelijk uit (bijvoorbeeld een montage zonder root motion in stap 1) en kijkt of de test faalt.

De editor moet dicht zijn voor de build.

Gebouwd op 16 dec 2026: het scenario heet `RealEveryStrikeReachesFarTarget` en draait als `RobotRoguelite.Combat.Attack.RealEveryStrikeReachesFarTarget` en `RobotRoguelite.UAFProef.Attack.RealEveryStrikeReachesFarTarget`. `RealFirstStrikeHitsNearMaxWarpDistance` is erin opgegaan, dus het totaal blijft 78 tests.

- De echte moveset speelt als één combo. Voor elke slag staat een nieuwe pop recht voor het personage, 10 cm binnen `MaxWarpDistance`. Zodra het combovenster van de vorige slag opent, verdwijnt de vorige pop en start een druk de volgende stap, die zelf de verre pop moet kiezen.
- Per slag kijkt de test na: de juiste combostap, de montage van die stap, de verre pop als doelwit, aan het einde van het warp-venster op de aanvalsafstand (3 cm speling), en één treffer met de schade uit de moveset.
- De test bewijst zelf dat hij bijt, met twee ontregelde kopieën van de moveset: een vervolgslag waarvan de animatie geen root motion heeft, en een laatste slag zonder warp-venster. De controle moet precies die stap afkeuren.
- De pop staat altijd recht vooruit. Draaien naar een doelwit opzij bewaakt `AttackWarpsToDummy` voor slag 1; voor de andere slagen komt dat in fase 3.

Wat de test mat met de templateslagen, gelijk op beide personages:

| Slag | Montage | Pop op | Einde warp-venster | Dan van de pop | Treffer op | Schade |
|---|---|---|---|---|---|---|
| 1 | `AM_Attack_01` | 590 cm | 0,800 s | 90,0 cm | 0,783 s | 10 |
| 2 | `AM_Attack_02` | 590 cm | 0,500 s | 90,0 cm | 0,467 s | 10 |
| 3 | `AM_Attack_03` | 590 cm | 1,333 s | 90,0 cm | 1,267 s | 20 |

Wat de review opleverde (oordeel: akkoord, alle tests groen):

- **De test alleen vangt een animatie die ter plaatse blijft niet.** Staat root motion aan maar beweegt de root niet, dan schuift Skew Warp in UE 5.9 het personage zelf naar het doelwit (`RootMotionModifier_SkewWarp.cpp`: een root-translatie in het venster van bijna nul wordt lineair aangevuld). Het personage komt dan toch aan en raakt, met voeten die niet stappen. Dat is net het gebrek dat we van een Kimodo-export vrezen. Daarom komt er een tweede regel bij in `RealMovesetIsComplete`: de animatie legt in haar warp-venster zelf een echte afstand af.
- **Het warp-venster moet eindigen voor het combovenster opent.** Een druk uit de buffer start de vervolgslag zodra het combovenster opent; loopt de warp dan nog, dan komt het personage niet aan. De templateslagen halen dat met 0,05 s. Dat wordt een uitdrukkelijke regel in `RealMovesetIsComplete`, en `fase2_assets.py` moet ze in taak 4 ook afdwingen.
- Twee kleine punten: de pop krijgt in de test genoeg levenspunten om een zwaardere slag te overleven, en de kopieën van assets die de tests maken, blijven niet meer hangen in een open editor.

Verwerkt op 16 dec 2026 door dezelfde builder, 78 van 78 groen in de eigen run van de hoofdsessie. `RealMovesetIsComplete` eist nu ook van elke aanvalsmontage:

- root motion aan op de animatie;
- in het warp-venster legt de animatie zelf minstens één capsulestraal van het personage af (35 cm). De templateslagen leggen 150,6, 90,0 en 216,0 cm af;
- het combovenster opent niet voor het warp-venster eindigt.

Elke regel heeft een ontregelde kopie als bewijs. De kopie met een afgevlakte root (root motion aan, geen verplaatsing) slaagt in `RealEveryStrikeReachesFarTarget` en faalt in `RealMovesetIsComplete`: de engine schuift het personage inderdaad zelf, dus de tweede regel is nodig.

Dit is de lat voor taak 4: `AM_Attack_Kimodo_01` moet als stap 1 van 590 cm ver op de aanvalsafstand aankomen en de pop één keer raken voor haar combovenster opent, zonder dat de test verandert.

### Taak 2: de eerste generatie

De hoofdsessie doet dit zelf: het zijn weinig aanroepen, en het gaat om de machine, niet om bouwen.

1. Toegang opnieuw nakijken met `kimodo.load_model()`. Die controleert eerst de toegang en downloadt daarna.
2. Voor het laden: Jonas sluit de zware programma's. De hoofdsessie sluit niets van hem. Geheugen meten vooraf.
3. Laden en de fases volgen met `kimodo.get_model_status()`: downloaden, de tekstencoder omzetten, de cache bewaren. Werkgeheugen en videogeheugen noteren op hun piek.
4. Eén generatie op lage kwaliteit met het voorbeeld uit de gids ("A person walks forward."), om te zien dat de hele keten werkt. `generator_facts` zegt op welk toestel het model echt draait; `settings_match` onwaar betekent dat het teruggevallen is op de CPU.
5. Past het bewegingsmodel niet in het videogeheugen, dan `ModelPlacement` op `Cpu` en opnieuw meten. Die instelling is van Jonas: melden wat er veranderd is.

Gedaan op 16 dec 2026. Het draait op de laptop, en de export houdt zijn root motion.

| Stap | Wat er gebeurde | Gemeten |
|---|---|---|
| Toegang | `LoadModel` in de editor slaagde op de toegangscontrole met Jonas' token | 13:15 |
| Download | Het bewegingsmodel en Llama 3 naar `%USERPROFILE%\.cache\huggingface` | 13:15 tot 13:38, ongeveer 11 MB/s, 16,3 GB op schijf. Het werkproces hield tijdens de download tot 7 GB toegewezen |
| Eerste keer laden | De tekstencoder omzetten naar 4 bit en bewaren | 13:38 tot 13:50. Het werkproces piekte op 24,7 GB toegewezen geheugen, niet de 14 GB uit de plugin. Windows vergrootte het wisselbestand van 15,6 naar ruim 32 GB en comprimeerde 10 GB; er was 0 tot 0,3 GB werkgeheugen vrij. De laptop bleef werken, maar traag |
| Cache | `Intermediate/AnimGenOffline/KimodoTextEncoderCache` | 4,99 GB |
| Opnieuw laden uit de cache | Werkproces gestopt en `LoadModel` opnieuw | 27 seconden. Het werkproces houdt dan 9,9 GB toegewezen, er blijft 6 GB werkgeheugen vrij |
| Videogeheugen | Het bewegingsmodel op de GPU naast de editor | 1,18 GB voor het model, samen 3,7 van de 4 GB. `settings_match` is waar: geen terugval naar de CPU |
| Eerste generatie | "A person walks forward.", 3 s, lage kwaliteit, op `SKM_Quinn_Simple` | 38 seconden, waarvan de tekstencoder een nieuwe zin op de CPU omzet. 311 cm vooruit in 6 stappen, geen waarschuwingen |
| Export | `export_animation` naar een Anim Sequence op `SK_Mannequin` | De root beweegt van (0, 0) naar (25, 303) cm: root motion blijft behouden, langs +Y zoals de animaties van de template. `enable_root_motion` staat al aan |

Wat dat betekent:

- **Vraag 1, draait het op de laptop: ja.** Het eerste gebruik is eenmalig zwaar (een halfuur downloaden en twaalf minuten omzetten met de andere programma's dicht). Daarna laadt het in een halve minuut en blijft er ruimte over.
- **Vraag 2, houdt de export root motion: ja.** De forummelding uit de preview kwam bij ons niet voor, met de bewegingsbron op `GeneratedAnimation`.
- Na het eerste laden houdt het werkproces het geheugen van het omzetten vast. Stop het één keer (`UnloadModel`) en laad opnieuw: dan zakt het van 23 naar 10 GB.
- Het videogeheugen is krap maar genoeg. Play in Editor en genereren tegelijk is niet geprobeerd.

### Taak 3: genereren en exporteren

`Tools/EditorScripts/kimodo_aanval.py`, herhaalbaar en met een proefrun, naar het voorbeeld van `fase2_assets.py`.

- Een level sequence onder `/Temp`, een personage op de mesh van `BP_ThirdPersonCharacter` met Kimodo als generator, zonder spline en zonder Control Rig, bewegingsbron `GeneratedAnimation`.
- De beschrijving is één korte Engelse zin over één persoon in de tegenwoordige tijd, zoals de gids aanraadt. Begin met "A person steps forward and throws a straight punch with the left hand." Zoek op lage kwaliteit, maak het resultaat op hoge. Een andere seed is de tweede poging, niet de eerste: eerst de beschrijving of de duur bijstellen.
- Genereer ruimer dan nodig (2,5 tot 3 s) en knip bij met `export_animation_range`: van net voor de aanzet tot na het terugkeren. Het script vindt de slag in de data (de hand met de grootste snelheid vooruit, zoals in fase 2) en meldt welk bereik het koos.
- Na de export: root motion aan op de Anim Sequence, en de eisen uit de tabel meten. Het script stopt met een melding als een eis niet gehaald is, en bewaart dan niets.
- Bewaar alleen `AS_Attack_Kimodo_01`. Lees na of het pakket naar niets van `/Kimodo` of `/AnimGenOffline` verwijst.

Waar het mis kan gaan:

- De eerste generatie na een start van de editor duurt lang: het model laden kost tijd en werkgeheugen. Laad eerst met `kimodo.load_model()` en hou de wachttijd van één aanroep onder de time-out van de MCP-client; een langere taak pik je daarna weer op.
- Een beschrijving stuurt geen exacte houding. Raakt de hand niet ver genoeg, gebruik dan een eindeffector op de hand in de frame van de slag in plaats van een langere zin.
- De gegenereerde animatie staat op 30 frames per seconde. De montage en haar vensters rekenen in seconden, dus dat is geen probleem, maar het bijknippen gebeurt op hele frames.
- De editor kan vastlopen bij het bewaren (zie `findings.md`). Bewaar één pakket, en alleen als het verschilt.

Gedaan op 16 dec 2026 door `ue-blueprint-builder`, in twee rondes en achttien generaties. `AS_Attack_Kimodo_01` is bewaard en haalt elke eis, waarbij het script de eis "root motion vooruit" zelf invult. De bewaarde animatie komt uit de tweede route.

**Route A, met sleutels.** Een zin alleen gaf een stoot ter plaatse: 3 tot 4 cm root motion. "Walks forward and throws a punch" gaf 51 cm vooruit, maar een slappe stoot die opzij dreef. Target transforms op de root brachten het personage wel vooruit, maar dan sloeg het voor het aankwam of helemaal niet. Het lukte pas met een aankomstsleutel in frame 16, houdsleutels daarna, `RootMargin` 0 en een eindeffector op de linkerhand. Die versie haalde alle cijfers en oogde als reiken: een gestrekte arm met open hand, de hand op 178 cm/s ([beeld](kimodo-proef-slag-sleutels.png)). `MM_Attack_02` haalt 1341 cm/s.

**Route B, natuurlijk, bewaard.** Kimodo maakt de stoot zoals het model ze wil, ter plaatse en zonder sleutels, en het script legt de verplaatsing achteraf op de root: 90 cm langs +Y met een vloeiende curve, aankomst in de frame waarin de hand het snelst is. De zin die het best scoorde: "A person punches hard with the left fist." ([beeld](kimodo-proef-slag.png)).

| | Route A, sleutels | Route B, natuurlijk (bewaard) | `MM_Attack_02` |
|---|---|---|---|
| Hand vooruit, piek | 178 cm/s | 440 cm/s | 1341 cm/s |
| Reik voor de root | 51,9 cm | 83,4 cm | 99 cm |
| Lengte | 0,967 s | 1,300 s | 1,0 s |
| Root-afstand | 87,9 cm, stil vanaf 0,533 s | 90,0 cm, stil vanaf 0,500 s | 90 cm in 0,5 s |
| Bekken begin en eind (idle 93,9 cm) | 87,9 en 91,6 cm | 88,7 en 86,7 cm | |
| Treffer van 90 tot 600 cm | 0,380 tot 0,488 s | 0,433 tot 0,467 s | 0,467 s van 590 cm |

Wat dat zegt over vraag 3:

- **Een beschrijving geeft een geloofwaardige stoot, maar geen aanval voor dit spel.** Kimodo stoot ter plaatse, zoals een mens in een opnamestudio. De uitval van een freeflow-aanval moet er apart bij.
- **Sleutels halen de beweging uit de stoot.** Hoe meer we de root en de hand vastlegden, hoe trager en stijver het resultaat.
- **De verplaatsing van de bewaarde slag is niet gegenereerd.** Het script voegt ze toe, en de voeten glijden daardoor tijdens de uitval. In het spel rekt Motion Warping de afstand al uit en staat de voet-IK uit, dus het valt minder op dan het klinkt; hoe het oogt, beoordeelt Jonas op de opname.
- **Ook de beste stoot is drie keer trager dan de templateslag** en het bekken staat 5 tot 7 cm lager dan in rust. Dat is opnamerealisme tegenover een animatie die voor een spel overdreven is. De cijfers van `MM_Attack_02` (1341 cm/s, 99 cm) mat de builder één keer met de hand; het script meet de templateslag niet mee.
- **Vingers bewegen niet mee**: de vuist komt van de houding van de mannequin, niet van Kimodo.
- **Tijd**: een generatie kost 3 tot 5 s op zoekkwaliteit met een zin uit de cache, 23 tot 100 s op hoge kwaliteit, en een halve minuut extra voor een nieuwe zin. Eén generatie liep vijf minuten toen het geheugen vol zat.

Het script kent beide routes (`RECIPES`, met `SAVED_RECIPE` bovenaan) en zegt in zijn docstring wat bij route B door het script is toegevoegd.

### Taak 4: de aanval in de combo

- `fase2_assets.py`: de tweede ingang van `ATTACKS` wordt `AM_Attack_Kimodo_01` op `AS_Attack_Kimodo_01`, met het bot en het raakvenster uit de meting. Het script stopt voortaan ook als het combovenster van een aanval zou openen voor haar warp-venster eindigt. `AM_Attack_02` blijft een montage die het script bijhoudt, in een aparte lijst, zodat teruggaan één regel is.
- De test `RealMovesetIsComplete` en het scenario van taak 1 moeten slagen zonder dat er een test aangepast wordt. Faalt er een, dan ligt het aan de animatie of aan haar vensters.
- In Play in Editor: drie keer tikken, van dichtbij en van ver. Een korte opname met `SceneCaptureToolset` voor Jonas, want of de slag er goed uitziet, beoordeelt hij.
- `Combat.Dummy.PlaysMontages` en de UAF-benchmark laden `AM_Attack_01` op naam; die blijft ongemoeid.

Gedaan op 16 dec 2026 door `ue-blueprint-builder`. `AM_Attack_Kimodo_01` is stap 1 van `DA_Moveset_Unarmed`; geen test en geen C++ is ervoor gewijzigd.

| | `AM_Attack_Kimodo_01` | `AM_Attack_02` (reserve, ongewijzigd) |
|---|---|---|
| Lengte | 1,300 s | 1,000 s |
| Warp-venster | 0 tot 0,500 s, 90,0 cm eigen afstand | 0 tot 0,500 s, 90,0 cm |
| Raakvenster | `hand_l`, 0,40 tot 0,52 s, straal 20 | `hand_l`, 0,30 tot 0,55 s, straal 20 |
| Combovenster | 0,52 tot 1,05 s | 0,55 tot 0,75 s |
| Uitfaden | 0,25 s, vanaf 1,05 s | 0,25 s, vanaf 0,75 s |

- **In het script** heet de keuze `SECOND_STRIKE`: `ATTACK_KIMODO_01` of `ATTACK_02`. De andere komt vanzelf in de reservelijst, die het script blijft bijhouden. Teruggaan is die ene regel en een run van het script.
- **De meting van het script**: van 90 tot 600 cm raakt `hand_l` tussen 0,433 en 0,467 s en komt ze 7,5 cm binnen de capsule van de pop. De krapste marge is van 600 cm: de treffer valt 0,053 s voor het raakvenster sluit, tegen een eis van 0,05 s.
- **De test van taak 1** voor slag 2: pop op 590 cm, aan het einde van het warp-venster 90,0 cm van de pop, één treffer op 0,467 s, schade 10. Gelijk op beide personages.
- **Het script stopt nu ook** bij een animatie zonder root motion, bij minder dan één capsulestraal eigen afstand in het warp-venster, en bij een combovenster dat opent voor het warp-venster eindigt.

Wat de builder in Play in Editor zag, zwakke punten eerst:

- **Van ver glijdt het personage.** Met de pop op 400 cm overbrugt slag 2 ruim 300 cm in een halve seconde, rechtop en met stilstaande voeten. De treffer komt wel. In de combo van nu gebeurt dat niet, want slag 1 eindigt al op de aanvalsafstand; in fase 3, waar elke slag een nieuw doelwit kiest, gebeurt het vaak.
- **De aanzet oogt passief**: tot 0,3 s staat het personage rechtop met beide handen bij de kin.
- **De stoot zelf leest als een stoot**: de arm gestrekt, de vuist op hoofdhoogte van de pop, de romp leunt mee ([aanzet](kimodo-proef-combo-1.png), [treffer](kimodo-proef-combo-2.png), [terugkeer](kimodo-proef-combo-3.png)).
- **De overgangen** van slag 1 naar 2 en van 2 naar 3 geven geen sprong. De houding is dieper dan bij de templateslagen.
- **De lengte** van 1,3 s valt in de combo niet op: het combovenster opent op 0,52 s, dus wie doortikt, knipt de slag af. Wie na slag 2 stopt, zit wel 0,3 s langer in de aanval dan met de templateslag: het uitfaden begint op 1,05 s in plaats van 0,75 s.

De opname voor Jonas: [`kimodo-proef-combo.mp4`](kimodo-proef-combo.mp4), 23 seconden aan ongeveer 8 beelden per seconde (zo traag loopt Play in Editor op de laptop), eerst de combo van 150 cm en dan van 550 cm.

## Tests

- Het nieuwe scenario van taak 1, op het personage met de Animation Blueprint en op het UAF-proefpersonage.
- De bestaande tests op de echte assets (`Real*`) lezen de moveset en bewaken de nieuwe aanval vanzelf: één warp-venster, raakvensters die sluiten voor het uitfaden, een combovenster daarna, de curve `DisableFootIK`, en drie treffers op drie keer drukken.
- De meting in `fase2_assets.py` is de tweede poort: zonder treffer op elke startafstand stopt het script.
- Alle tests draaien met `Tools/build-and-test.ps1`. De generatie zelf zit in geen enkele test: ze vraagt het model, een token en minuten tijd. De tests bewaken het resultaat, niet de generator.

In de editor bekeken: zie taak 4.

## Ontwerpkeuzes en bekende grenzen

- **Slag 2 en niet slag 1 of 3.** Slag 2 is één hand met één raakvenster, en geen test verwijst naar haar animatie. Slag 1 en 3 hebben tests die aan hun templateanimatie hangen (de late treffer van ver, de trap en de stoot). Een rechte stoot met een stap is ook de beweging waar een model dat op opnames van mensen getraind is het meeste kans mee heeft.
- **De animatie in git, de generator niet.** Het model, de tekstencoder en de level sequence blijven lokaal. Wie de repo uitcheckt zonder Kimodo, heeft een werkende game.
- **Het recept in een script.** Dezelfde seed en instellingen geven bijna dezelfde animatie, dus het script is de bron en de asset het resultaat. Een nieuwe aanval is later een nieuwe ingang in dat script.
- **Tests voor de eis, niet voor de asset.** "Elke slag bereikt een ver doelwit" en "de animatie legt zelf afstand af" gelden even goed voor een animatie uit een pack of een opname. De tests blijven dus nuttig als de proef mislukt.
- **De hoofdsessie doet de eerste generatie zelf.** Geheugen vrijmaken vraagt overleg met Jonas, en een builder kan niet met hem praten.

Bekende grenzen:

- **Een root-curve van het script komt door de regel "de animatie legt zelf afstand af".** Die regel meet de root, niet de voeten. De bewaarde stoot is ter plaatse gegenereerd en glijdt dus tijdens de uitval. Een test op voetcontact bestaat niet.
- **Het raakvenster van de gegenereerde slag is krap.** Van 600 cm valt de treffer 0,053 s voor het venster sluit. De tests lopen op een vaste stap en zijn elke run gelijk; in het spel bij een lage framerate is deze slag de eerste die van heel ver kan missen. Blijft de slag, dan sluit het venster beter op 0,55 s, zoals bij `AM_Attack_02` (een run van het script en de tests).
- `kimodo_aanval.py` kent de capsulestraal als vast getal (35 cm); `fase2_assets.py` leest ze uit de Blueprint.

- Kimodo genereert op zijn eigen skelet (SOMA, een dertigtal botten, geen vingers) en retarget naar de mannequin. Vingers en gezicht bewegen niet mee.
- Een beschrijving kent geen afstanden, tijden of doelwitten. Hoe ver de stap is en wanneer de hand aankomt, volgt uit de meting achteraf.
- De eerste keer laden kan op deze laptop alleen met de andere zware programma's dicht.

## Verslag en advies

De proef liep op 16 dec 2026, van de toegangscontrole tot de slag in de combo.

| Vraag | Antwoord |
|---|---|
| Draait Guided Animation op de laptop? | Ja. Het eerste gebruik is eenmalig zwaar: 23 minuten downloaden en 12 minuten omzetten, met een piek van bijna 25 GB in het werkproces en de andere programma's dicht. Daarna laadt het model in 27 seconden en past het naast de editor in het videogeheugen (3,7 van 4 GB) |
| Houdt een export root motion? | Ja, voor een beweging waarin het personage zelf loopt: een wandeling van 3 meter kwam met root motion in de Anim Sequence. Een aanval beweegt Kimodo uit zichzelf niet vooruit |
| Is het goed genoeg, en wat kost één aanval? | De stoot staat in de combo en haalt elke test. Ze is geloofwaardig maar tam: drie keer trager dan de templateslag, met een passieve aanzet, en van ver glijdt het personage. Eén aanval kostte achttien generaties en ongeveer een uur werk van de builder, waarvan het meeste ging naar uitzoeken wat niet werkt. Een tweede aanval met het script van nu gaat veel sneller |

Wat we ervan leren:

- **Kimodo maakt opnames, geen game-animaties.** Het model is getraind op mensen in een studio. Wat het goed kan, is wat een mens gewoon doet: lopen, sluipen, strompelen, vallen, reageren. Een freeflow-aanval is overdreven, snel en legt meters af; dat moet erbij gemaakt worden.
- **Sturen met sleutels werkt tegen.** Hoe preciezer we de root en de hand vastlegden, hoe stijver het resultaat. De beste aanpak was Kimodo zijn zin geven en daarna in de export bijwerken.
- **Het script is de winst.** `kimodo_aanval.py` genereert, meet tegen de eisen en bewaart alleen wat ze haalt. De tests van taak 1 keuren van elke aanval het bereik, de vensters en de weg van de root, waar ze ook vandaan komt.

Advies:

1. **Gebruik Guided Animation eerst waar opnamerealisme klopt.** De pop die echt neervalt en blijft liggen, reacties zonder geweerhouding (allebei bekende grenzen van fase 2), en later de gebroken gang van level 1. De gids van de plugin noemt "An old person shuffles forward" als voorbeeld, en een wandeling kwam bij ons meteen goed uit.
2. **Voor aanvallen: Kimodo als ruwe basis, niet als eindresultaat.** De slag van nu wordt beter met een hogere afspeelsnelheid of een ronde in Cascadeur (vraagt Jonas' ja). Zonder dat blijven de templateslagen en een pack de betere aanvallen.
3. **Het glijden van ver oplossen met de moveset.** Een stap mag sinds fase 2 meerdere aanvallen met een afstandsvoorwaarde hebben. De gegenereerde stoot van dichtbij en `AM_Attack_02` van ver, in dezelfde stap, haalt het zwakste punt weg zonder nieuwe code. Dat past bij fase 3, die de aanval toch op afstand gaat kiezen.
4. **Beslissen na de opname.** Of de stoot in de combo blijft, kiest Jonas: laten staan, alleen van dichtbij gebruiken, of terug naar de templateslag (één regel). Beslist op 16 dec 2026: ze blijft voorlopig staan.

## Stand

- [x] Lezen en nakijken wat zonder model kan (16 dec 2026).
- [x] Toegang tot Llama 3: Jonas vroeg ze aan kort na 12:30, en om 12:52 was ze goedgekeurd (16 dec 2026).
- [x] Taak 1: de test "elke slag bereikt een ver doelwit" (16 dec 2026).
- [x] Taak 2: de eerste generatie op de laptop, met metingen (16 dec 2026).
- [x] Taak 3: `kimodo_aanval.py` en `AS_Attack_Kimodo_01` (16 dec 2026).
- [x] Taak 4: de stoot als tweede slag in de combo, met een opname (16 dec 2026).
- [x] Taak 5: review van taak 3 en 4 (akkoord na kleine punten, ook met de plugins uit 78 van 78 groen), eigen testrun 78 van 78, docs en vault (16 dec 2026).

## Open vragen

- [x] Blijft de gegenereerde stoot in de combo: zoals ze is, alleen van dichtbij, of terug naar de templateslag? Ze blijft voorlopig in de combo (Jonas, 16 dec 2026).
- [ ] Jonas' bevinding na de opname (16 dec 2026): de eerste slag van ver "connect" niet: de pop reageert, maar je ziet de hand haar niet raken. Dat gaat over de eerste slag, `AM_Attack_01` uit de template, en het was al een bekende grens van fase 2 (van ver raakt ze laat, met een ruime straal). Zijn voorstel: een openingsaanval die alleen van ver speelt, zoals een superman punch of een springende trap, of eerst een beweging naar de vijand toe en dan de eerste stoot. De moveset kan dat al aan met een afstandsvoorwaarde per aanval. Genoteerd voor fase 3; nu wordt er niet aan gewerkt.

- [x] Krijgt het account toegang tot `Meta-Llama-3-8B-Instruct`? Ja, binnen twintig minuten na de aanvraag (16 dec 2026).
- [x] Past het bewegingsmodel naast de editor in 4 GB videogeheugen, of moet het op de CPU? Het past: 3,7 van de 4 GB in gebruik (16 dec 2026).
- [x] Is een rechte stoot uit één zin bruikbaar, of vraagt een aanval altijd sleutelposes? De stoot zelf komt uit één zin; de uitval niet, en sleutels maakten de stoot slechter. De verplaatsing voegt het script toe (16 dec 2026).
- [ ] Mag een uitgebrachte game animaties bevatten die met deze modellen gemaakt zijn? Na te kijken in de twee licenties voor een release.
