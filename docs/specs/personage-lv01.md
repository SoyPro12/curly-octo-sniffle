# Spec: het level 1-personage, fotorealistisch (LV01 / A)

> Plan van 23 dec 2026, op vraag van Jonas. Nog niets gebouwd: de taken starten na zijn antwoorden op de [open vragen](#open-vragen). De werkwijze staat in [`../werkwijze-agents.md`](../werkwijze-agents.md).

Hoort bij het hoofdpersonage in [`projectomschrijving.md`](../projectomschrijving.md#hoofdpersonage-de-robotmens) en loopt vooruit op roadmapfase 7 (modulaire onderdelen). Het vervangt het Tripo-basismodel van 18 dec als speler.

## Doel

De oude man van karaktersheet [Level 1 · A](../referenties/game-references/Robotarm-L01/LV01.png) staat als fotorealistisch personage in Unreal, in twee versies: een zware voor cutscenes en een lichte, met nieuwe topologie, om te spelen. Beide zitten op het skelet van Manny, zodat elke animatie van het project er zonder omweg op speelt. De schort beweegt mee en de sigaret is een los onderdeel.

## Wat Jonas vroeg (23 dec 2026)

- Opus 5.6 modelleert. Fable denkt na, deelt taken uit en kijkt na.
- De schort moet kunnen bewegen. Er zijn referenties zonder schort bij.
- Een hoog gedetailleerd model voor cutscenes en een model met retopologie om te spelen.
- Rig op het skelet van UE5 Manny.
- De sigaret is een aparte asset.
- De stijl van de game is fotorealisme.
- De game steunt zwaar op animatie, dus het model moet daar heel goed in zijn.

## Referenties

| Beeld | Wat | Waar |
|---|---|---|
| Karaktersheet LV 01 / A | Voor, rechterprofiel, achter, met details van gezicht, schouder en hand, en zes materiaalstalen | [`Robotarm-L01/LV01.png`](../referenties/game-references/Robotarm-L01/LV01.png) |
| Zeven aanzichten met schort, ontspannen houding | Voor, achter, links, rechts, twee schuin, boven | [`Robotarm-L01/AssetHub/`](../referenties/game-references/Robotarm-L01/AssetHub/) |
| Vier aanzichten zonder schort, A-pose (nieuw, 23 dec) | Voor, achter, links, rechts | Nog niet in de repo: Git LFS aanvaardt geen upload vanuit de cloudsessie. Ze staan in de projectbestanden onder `personage-lv01/referenties-zonder-schort/` en komen bij taak 0 vanaf de desktop in `Robotarm-L01/AssetHub-LV01-ZonderSchort/` |
| Ontwerpnotities | Leeftijd, bouw, arm, kleding | [`Robotarm-L01/README.md`](../referenties/game-references/Robotarm-L01/README.md) |

De beelden zijn 1024 bij 1536 pixels. Dat volstaat voor vorm en verhoudingen. Voor de huid en de fijne details van het gezicht is het weinig: het gezicht op de sheet is ongeveer 400 pixels breed.

Waar de twee reeksen elkaar tegenspreken:

| Onderdeel | Met schort | Zonder schort (A-pose) |
|---|---|---|
| Broek | Wijd, in de laarzen gestopt, zakken met gereedschap | Rechter, gewone cargobroek, geen gereedschap |
| Borststuk | Leren borststuk met bretellen, één geheel met de lange schort | Borststuk en bretellen blijven, alleen het rokdeel is weg |
| Robotarm | Veel losse kabels en slangen | Dezelfde bouw, bijna geen losse kabels |
| Robothand | Duim en drie vingers zichtbaar | Duim en drie vingers zichtbaar |
| Sigaret | Ja | Nee |

De ontwerpnotities zeggen over de hand: gebouwd voor vijf vingers, enkele ontbreken of zijn defect. Dat past bij Manny, die vijf vingers heeft.

## Wat erin zit en wat niet

- Erin: het lichaam, het hoofd met haar en baard, de robotarm met batterij en kabels, de kleding, de schort, de laarzen, de sigaret, textures en materialen, de rig op Manny, LOD's, de import in Unreal en de tests.
- Niet erin: nieuwe animaties (die komen uit GASP, Kimodo en Fab zoals nu), de gebroken gang van level 1 (fase 7), gezichtsanimatie voor een concrete cutscene, de latere upgrades (Robotbeen B, Beide Benen) en de vraag of Mutable de onderdelen samenvoegt (fase 7). Het model wordt wel in losse onderdelen gebouwd, zodat die upgrades later een onderdeel vervangen.

## Aanpak in het kort

1. **Manny's skelet is de maat.** De gewrichten van het personage staan exact waar die van Manny staan. Het lichaam wordt rond het skelet gevormd in plaats van het skelet naar het lichaam te verschuiven. Dan speelt elke animatie zonder retarget, staan de voeten waar de animatie ze zet en komt de hand uit waar de combatcode rekent. De onzichtbare mannequin met `Retarget Pose From Mesh` van nu valt weg.
2. **Het menselijke deel komt uit MetaHuman.** MetaHuman Creator in de editor heeft de tool From Custom Mesh: die maakt van een eigen of AI-gegenereerde mesh een MetaHuman met de standaardtopologie en de gezichtsrig. Die topologie vervormt goed bij schouder en elleboog, en de gezichtsrig is nodig zodra hij in een cutscene praat of reageert. Jonas' to-do van 18 dec (een MetaHuman-hoofd op het eigen lijf) wordt hiermee de basis.
3. **De robotarm wordt met code gemodelleerd.** Een open skelet van stangen, klemmen, zuigers en kabels is precies wat een AI-generator tot één klomp smelt. Opus bouwt de arm in Blender met Python: elk bewegend deel een eigen object met het draaipunt op het juiste gewricht van Manny, zodat zuigers echt schuiven en scharnieren echt draaien.
4. **De kleding start van een AI-basis en wordt opnieuw opgebouwd.** De vier A-pose-aanzichten zijn de invoer voor een generator met meerdere aanzichten (Tripo, Hy3D of Meshy). Het resultaat dient als vorm en als bron voor de bake. De echte meshes krijgen nieuwe topologie.
5. **De schort is een eigen mesh.** Vlakke panelen (borststuk, twee voorpanden, twee achterpanden, zak, bretellen) met dikte. Hij krijgt zowel een doeksimulatie (Chaos Cloth) als een rij botten per pand, zodat we in het spel kunnen kiezen wat het best standhoudt bij snelle aanvallen en warps.
6. **Twee versies uit één bron.** De cutsceneversie is de volledige MetaHuman met haar in strengen, doeksimulatie en textures tot 8K. De spelversie is daarvan afgeleid: een gewone skeletal mesh op Manny's skelet, zonder de zware gezichtsrig, met haarkaarten en een paar morphs (knipperen, inspanning, pijn).

## Rolverdeling

| Wie | Model | Doet |
|---|---|---|
| Hoofdsessie | Fable 5.2 | Spec, opdracht per taak, nakijken met metingen en renders, beslissen wat opnieuw moet |
| Modelleur | Opus 5.6 (subagent) | Blender op de desktop via de Blender-MCP: modelleren, retopologie, UV's, bakes, skinning |
| `ue-blueprint-builder` | Opus | Import, materialen, physics asset, cloth en sockets in de open editor |
| `ue-cpp-builder` | Opus | Alleen de kleine C++-haken uit de tabel hieronder |
| `ue-qa-reviewer` | Fable | Review van elke Unreal-ronde en de testrun |
| Jonas | | Kijkt bij elke poort naar de beelden en beslist of het goed is. Beweging beoordelen blijft van hem. |

Er werkt nooit meer dan één agent tegelijk in Blender, en nooit meer dan één in de editor.

## Technische doelen

Voorstellen, bij te stellen na de eerste meting op de laptop (4 GB VRAM blijft de ondergrens).

| | Spelversie | Cutsceneversie |
|---|---|---|
| Driehoeken, LOD0 | Ongeveer 80.000 voor alles samen | 0,5 tot 1,5 miljoen |
| LOD's | Vier, de laagste rond 8.000 | Eén of twee |
| Textures | 4K als bron, 2K op de laptop | 4K, 8K voor hoofd en arm |
| Materialen | Huid, kleding, leer en laarzen, metaal, haar | Zelfde indeling, plus ogen en tanden van MetaHuman |
| Haar en baard | Haarkaarten | Strengen (groom) |
| Gezicht | Enkele morphs | Volledige MetaHuman-gezichtsrig |
| Schort | Botten met fysica of Chaos Cloth, de proef beslist | Chaos Cloth |
| Botten per vertex | Hoogstens 8 op LOD0, 4 op de lagere | Geen grens |

Skelet: `SK_Mannequin` uit `Content/Characters/Mannequins/Meshes`, met dezelfde namen, ouders en rustpose. Extra botten komen er alleen als blad bij: de panden van de schort, losse kabels, zuigers en de batterij. Mechanische delen zijn star geskind (elk deel volledig aan één bot).

## Grens C++ en Blueprint

| Onderdeel | C++ (`ue-cpp-builder`) | Blueprint en assets (`ue-blueprint-builder`) |
|---|---|---|
| Logica en regels | Geen nieuwe spellogica | Geen |
| Haken | Eén functie die de doeksimulatie reset wanneer een warp het personage ver verplaatst (`ForceClothNextUpdateTeleportAndReset`), aangeroepen waar de warp start | `BP_Level1Character` gebruikt het nieuwe model direct als mesh |
| Data en afstelling | Geen | Skeletal meshes, materialen, physics asset, cloth-asset, LOD-instellingen, de socket voor de sigaret |
| Input en UI | Geen | Geen |

Namen die verdwijnen: `ABP_LV01_Volger`, `IK_LV01`, `IK_Mannequin`, `RTG_Mannequin_To_LV01`, `SK_LV01_Skeleton`. Voor ze weg mogen, zoekt de builder met `grep -rla "<Naam>" Content` wie ernaar verwijst. De tests in `RobotRoguelite.Character.Level1.*` die de retarget controleren, worden herschreven naar wat nu geldt: het model zit op Manny's skelet en draagt zijn eigen materialen.

## Bronnen

- Fab-catalogus ([`../fab-catalogus.md`](../fab-catalogus.md)): MetaHumans en de MetaHuman-plugin staan erin als bron voor het menselijke gezicht, met de waarschuwing dat ze zwaar zijn voor 4 GB. Daarom is de spelversie een afgeleide mesh zonder de MetaHuman-rig. Sci-fi Mech dient als materiaalvoorbeeld voor het metaal. Een kant-en-klaar personage dat past, zit niet in de bibliotheek. Voor leer, roest en stof zoeken we eerst in de bibliotheek (Megascans-oppervlakken, voor zover Jonas ze heeft).
- UE 5.9 ([`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md)): skeletal meshes behouden hun quads bij import (Retain Polygons), MetaHuman Animator kan door een script draaien (voor gezichtsanimatie in cutscenes), Mutable is stabiel (fase 7). De MetaHuman-tool From Custom Mesh staat beschreven in de [MetaHuman-documentatie](https://dev.epicgames.com/documentation/metahuman/metahuman-creator-from-custom-mesh-tool-in-unreal-engine): hij verwacht een menselijke vorm in A-pose en behandelt kleding als huid, dus de invoer is een hoofd en lichaam zonder kleren.
- AI-generatoren, stand december 2026: Tripo P2.0 levert quads tot 25.000 vlakken en neemt vier aanzichten ([test van Digital Production](https://digitalproduction.com/2026/09/29/tripo-p2-0-put-quad-mesh-generation-to-the-test/), die erbij zegt dat quads alleen nog geen goede topologie voor gewrichten zijn). Hy3D 3.6 van Tencent (27 nov 2026) mikt op zware geometrie met PBR-textures en draait alleen als dienst ([Pandaily](https://pandaily.com/tencent-hunyuan-hy3d-3-6-professional-3d-assets)). De Meshy-skill staat in dit project klaar maar vraagt een aanmelding.

## Taken

Eén taak is één beurt van één builder. Na elke taak kijkt Fable na; pas daarna start de volgende. Bij een poort beslist Jonas.

| Nr | Builder | Taak | Klaar als |
|---|---|---|---|
| 0 | Fable | Voorbereiding: Manny's skelet en mesh uit Unreal naar Blender, referentiebord op schaal (180 cm), werkmap op de desktop, de vier nieuwe referentiebeelden in de repo zetten, controle dat Blender en de MCP draaien | Het skelet in Blender heeft dezelfde botnamen, ouders en rustpose als `SK_Mannequin` |
| 1 | Opus (Blender) | Blockout rond het skelet: lichaam, kleding en arm als eenvoudige vormen, silhouet gelegd over de vier A-pose-aanzichten | Poort 1: Jonas ziet silhouet en gewrichten over de referentie |
| 2 | Opus (Blender) en Jonas' diensten | AI-basis genereren uit de A-pose-aanzichten met twee generatoren, vergelijken, de beste kiezen | Vergelijking met renders; keuze vastgelegd |
| 3 | Opus (Unreal, MetaHuman Creator) | Hoofd en lichaam door From Custom Mesh, daarna in MetaHuman Creator de huid, ogen en tanden afstellen | Een MetaHuman die op de referentie lijkt, in A-pose |
| 4 | Opus (Blender) | Robotarm, batterij en kabels met code, elk bewegend deel los, draaipunten op Manny's gewrichten | Renders naast de detailbeelden van schouder en hand; elk gewricht draait zonder doorsnijding |
| 5 | Opus (Blender) | Kleding in hoge resolutie: onderhemd, broek, riem, laarzen, gereedschap | Renders naast de referentie |
| 6 | Opus (Blender) | Schort als panelen met dikte, rafels en gaten; haar en baard als strengen; sigaret | Poort 2: Jonas ziet de volledige hoge versie rondom |
| 7 | Opus (Blender) | Spelversie: nieuwe topologie met lussen op de gewrichten, UV's, bake van normal, AO en kromming, LOD's | Budget gehaald, geen gaten of omgekeerde vlakken, bake zonder naden |
| 8 | Opus (Blender) | Textures en materialen voor beide versies | Renders in neutraal licht naast de materiaalstalen van de sheet |
| 9 | Opus (Blender) | Skinning op Manny, twistbotten, starre arm, extra botten; test met echte animaties uit het project (combo, opener, draaien, hurken, arm omhoog) | Poort 3: Jonas ziet beelden uit die animaties; geen ingeklapte schouder of elleboog, geen kleding die door het lichaam steekt |
| 10 | `ue-cpp-builder` | De cloth-reset bij een verre warp, met test | Build geslaagd, test groen |
| 11 | `ue-blueprint-builder` | Import met een herhaalbaar script, materialen, physics asset met de hand, cloth en botfysica voor de schort, socket en asset voor de sigaret, speler omzetten | Tests groen, schermafdrukken in negen houdingen, meting op de laptop |
| 12 | `ue-blueprint-builder` | Cutsceneversie samenstellen en één proefshot in Sequencer | Poort 4: Jonas ziet het shot |
| 13 | Fable | Projectomschrijving, architectuurdiagram, vault, Fab-catalogus als er een pack bij kwam | Documenten kloppen met wat er staat |

## Tests

- Automation Tests: het model gebruikt het skelet van Manny en heeft al zijn botten; hoogte 180 cm en kijkrichting; elk materiaal is het eigen materiaal en niet het grijze raster; combo, opener en stickkeuze werken op dit personage; de handsocket ligt tijdens een slag waar die van Manny ligt (binnen een centimeter); de schort blijft na een warp binnen een redelijke afstand van het bekken; de sigaret hangt aan zijn socket.
- Metingen in Blender per taak, door Fable nagelezen: aantal driehoeken per onderdeel, vlakken met meer dan vier hoeken, losse vertices, gewichten die niet tot 1 optellen, vertices met te veel botten, texeldichtheid.
- Kijken: renders uit vaste camera's die overeenkomen met de referentie-aanzichten, en beelden uit echte animaties. Beweging zelf beoordeelt Jonas in de editor.

## Ontwerpkeuzes en bekende grenzen

- **Verhoudingen volgen Manny.** De man op de sheet is mager met lange ledematen. Waar dat botst met Manny's gewrichten, wint het skelet: de armen en benen krijgen Manny's lengte en de magerte zit in de omtrek. De robotarm wordt dikker dan de linkerarm maar even lang, zodat de hand uitkomt waar de animatie haar zet.
- **Gebogen houding is animatie.** De ronde rug van de ontspannen beelden komt in de idle en de gang, niet in de rustpose.
- **Wat de referentie niet toont, wordt ingevuld**: de binnenkant van de armen, de zolen, de bovenkant van de schouders onder het haar.
- **Fotorealisme van het gezicht** hangt af van MetaHuman en van hoe goed From Custom Mesh de gelijkenis haalt. De eerste poging zal niet meteen raak zijn; reken op enkele rondes bij poort 2.
- **Fable ziet stilstaande beelden, geen beweging.** Vervorming controleren we op losse frames uit animaties. Of het in beweging goed voelt, moet Jonas zeggen.
- **De desktop heeft 16 GB werkgeheugen.** De hoge versie wordt per onderdeel bewerkt en niet als één sculpt van miljoenen vlakken.
- **Blender stond op 23 dec niet open.** De MCP-server is aangemeld, maar Blender zelf moet draaien met de add-on gestart voor taak 0 kan beginnen.
- **De bronbestanden zijn groot.** De `.blend`-bestanden van de hoge versie blijven op de desktop in `C:\Users\Gebruiker\Claude projects\LV01-personage`. In de repo komen de exports (FBX en textures) via LFS en de scripts.

## Open vragen

- [ ] Is LV 01 / A het startpersonage, en worden Robotbeen B en Beide Benen latere upgrades op dit model? (Aanname: ja.)
- [ ] Welke broek: de wijde met gereedschap van de sheet, of de rechte van de A-pose-beelden? (Voorstel: de wijde van de sheet.)
- [ ] Zonder schort blijven borststuk en bretellen staan. Is de schort één stuk dat helemaal af kan, of gaat alleen het rokdeel weg? (Voorstel: borststuk met bretellen en het rokdeel zijn twee meshes; alleen het rokdeel beweegt als doek.)
- [ ] Robothand: duim en drie werkende vingers, de pink een stomp? (Voorstel: ja, zoals de sheet.)
- [ ] Cutscenes: live op de laptop, of vooraf gerenderd op de desktop tot video? Dat bepaalt hoe zwaar de cutsceneversie mag zijn.
- [ ] Praat hij in cutscenes, of volstaat mimiek? (Bepaalt hoeveel van de gezichtsrig we afstellen.)
- [ ] Welke diensten mogen kosten maken, en tot welk bedrag: Tripo (welk abonnement), Hy3D 3.6, Meshy? Heeft Jonas Substance Painter, ZBrush of Marvelous Designer?
- [ ] Zijn er grotere versies van de referentiebeelden, of een close-up van het gezicht van opzij en van voren?
- [ ] Mag de MetaHuman-plugin met zijn inhoud op de desktop geïnstalleerd worden (enkele GB)?
