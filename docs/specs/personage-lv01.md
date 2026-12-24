# Spec: het level 1-personage, fotorealistisch (LV01 / A)

> Plan van 23 dec 2026, op vraag van Jonas, bijgewerkt met zijn antwoorden van dezelfde dag. Jonas koos op 23 dec voor Manny's skelet met exacte verhoudingen (zie [Manny's skelet: voor- en nadelen](#mannys-skelet-voor--en-nadelen)); taak 0 en taak 1 zijn die dag afgerond en poort 1 is gehaald (zie [Stand](#stand)). De werkwijze staat in [`../werkwijze-agents.md`](../werkwijze-agents.md).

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
| Vier aanzichten zonder schort, A-pose (nieuw, 23 dec) | Voor, achter, links, rechts | [`Robotarm-L01/AssetHub-LV01-ZonderSchort/`](../referenties/game-references/Robotarm-L01/AssetHub-LV01-ZonderSchort/) |
| Vier grotere beelden (nieuw, 23 dec, na de vragen) | Voor, rechterprofiel, achter en een close-up van het gezicht van voren | [`Robotarm-L01/LV01-groot/`](../referenties/game-references/Robotarm-L01/LV01-groot/) |
| Twee kale portretten (nieuw, 23 dec, na de eerste beelden van het hoofd) | Voor en rechterprofiel van dichtbij, zonder haar, baard of wenkbrauwen. De hoofdbron voor schedel, kaak, kin, lippen en wenkbrauwboog | Nog niet in de repo (afbeeldingen gaan via LFS en dat kan alleen vanaf de desktop of laptop). Op de desktop: `C:\Users\Gebruiker\Claude projects\LV01-personage\referenties\groot\LV01-kaal-voor.png` en `LV01-kaal-zij.png` |
| Ontwerpnotities | Leeftijd, bouw, arm, kleding | [`Robotarm-L01/README.md`](../referenties/game-references/Robotarm-L01/README.md) |

Alle beelden zijn 1024 bij 1536 pixels. Dat volstaat voor vorm en verhoudingen. De close-up van 23 dec toont het gezicht van voren op ongeveer 600 pixels breed, met de rimpels, de vlekken, de baard en de kabels in de hals. Een close-up van opzij ontbrak eerst; sinds de twee kale portretten van 23 dec is die er wel. Waar de kale portretten de oudere beelden tegenspreken (het voorhoofd wijkt in het kale profiel duidelijk naar achteren), winnen de kale portretten.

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

1. **Manny's skelet is de maat (Jonas, 23 dec).** De gewrichten van het personage staan waar die van Manny staan, en het lichaam wordt rond het skelet gevormd. Dan speelt elke animatie zonder retarget, staan de voeten waar de animatie ze zet en komt de hand uit waar de combatcode rekent. De onzichtbare mannequin met `Retarget Pose From Mesh` van nu valt weg. De afweging staat in [Manny's skelet: voor- en nadelen](#mannys-skelet-voor--en-nadelen).
2. **Opus modelleert alles zelf.** Jonas wil vooral zien wat Opus 5.6 kan (23 dec). Elk onderdeel start dus als werk van Opus in Blender, met Python en de gereedschappen van Blender: het lichaam en het hoofd, de robotarm, de kleding, de schort, het haar en de sigaret. Een AI-generator is geen vertrekpunt meer.
3. **Tripo is een aanvulling, tot 3000 credits.** Tripo komt er alleen bij als een onderdeel van Opus na twee rondes bij een poort nog tekortschiet, en dan voor dat ene onderdeel. Elk gebruik staat met zijn credits in het verslag van de taak. Hy3D en Meshy gebruiken we niet.
4. **De robotarm wordt met code gemodelleerd.** Een open skelet van stangen, klemmen, zuigers en kabels is exact werk: elk bewegend deel een eigen object met het draaipunt op het juiste gewricht, zodat zuigers echt schuiven en scharnieren echt draaien. Hier verwacht ik het sterkste resultaat van Opus.
5. **Het hoofd is het moeilijkste onderdeel.** Een fotorealistisch gezicht uit code is veel lastiger dan metaal of doek. Opus maakt het hoofd zelf, met de close-up als maat. Omdat hij in cutscenes praat, heeft het hoofd daarna een gezichtsrig nodig: het hoofd van Opus gaat door From Custom Mesh in MetaHuman Creator, dat er de MetaHuman-topologie en de gezichtsrig op zet en de verhoudingen bewaart. Haalt het hoofd van Opus de gelijkenis niet, dan zijn de terugwegen het beeldhouwen in MetaHuman Creator zelf of een hoofd uit Tripo.
6. **De schort bestaat uit twee meshes.** Het borststuk met de bretellen zit vast aan het lichaam. Het rokdeel (twee voorpanden, twee achterpanden, zak) beweegt als doek. Het krijgt zowel een doeksimulatie (Chaos Cloth) als een rij botten per pand, zodat we in het spel kunnen kiezen wat het best standhoudt bij snelle aanvallen en warps.
7. **Twee versies uit één bron.** De cutscenes worden vooraf gerenderd op de desktop. De cutsceneversie hoeft dus nooit op de laptop te draaien en mag zo zwaar zijn als de desktop aankan: de volledige MetaHuman-gezichtsrig voor spraak, haar in strengen, doeksimulatie en textures tot 8K. De spelversie is daarvan afgeleid: een gewone skeletal mesh zonder de zware gezichtsrig, met haarkaarten en een tiental morphs voor mimiek tijdens het spelen (knipperen, inspanning, pijn, woede).

### Koers sinds 24 dec 2026

Punten 2, 3 en 5 hierboven beschrijven het plan van 23 dec. Na vier rondes op het hoofd en vijf op de robotarm heeft Jonas de koers verlegd: het hoofd en het lichaam vertrekken van een Tripo-generatie, en Opus bewerkt die daarna (schaal, Manny's rustpose, knippen, herstellen, riggen). Wat Opus eerder uit code maakte, blijft bewaard. Harde voorwerpen waar code sterk in is (batterij, slang, sigaret) komen nog uit code. Wat de proeven leerden: code haalt maten, omtrek en mechaniek, en een generator haalt de organische vorm en het karakter van de referentie. De stand per taak staat onder [Stand](#stand).

## Rolverdeling

| Wie | Model | Doet |
|---|---|---|
| Hoofdsessie | Fable 5.2 | Spec, opdracht per taak, nakijken met metingen en renders, beslissen wat opnieuw moet |
| Modelleur | Opus 5.6 (subagent) | Blender op de desktop via de Blender-MCP: al het modelleren, retopologie, UV's, bakes, skinning |
| `ue-blueprint-builder` | Opus | Import, materialen, physics asset, cloth en sockets in de open editor |
| `ue-cpp-builder` | Opus | Alleen de kleine C++-haken uit de tabel hieronder |
| `ue-qa-reviewer` | Fable | Review van elke Unreal-ronde en de testrun |
| Jonas | | Kijkt bij elke poort naar de beelden en beslist of het goed is. Beweging beoordelen blijft van hem. |

Er werkt nooit meer dan één agent tegelijk in Blender, en nooit meer dan één in de editor.

## Technische doelen

Voorstellen, bij te stellen na de eerste meting op de laptop (4 GB VRAM blijft de ondergrens).

| | Spelversie | Cutsceneversie |
|---|---|---|
| Draait op | Laptop (4 GB VRAM) en desktop | Alleen de desktop, vooraf gerenderd tot video |
| Driehoeken, LOD0 | Ongeveer 80.000 voor alles samen | Enkele miljoenen, zolang de desktop het rendert |
| LOD's | Vier, de laagste rond 8.000 | Eén of twee |
| Textures | 4K als bron, 2K op de laptop | 4K, 8K voor hoofd en arm |
| Materialen | Huid, kleding, leer en laarzen, metaal, haar | Zelfde indeling, plus ogen en tanden van MetaHuman |
| Haar en baard | Haarkaarten, in plukken aan enkele bladbotten die licht meeveren | Strengen (groom) met een lichte simulatie |
| Gezicht | Een tiental morphs voor mimiek | Volledige MetaHuman-gezichtsrig, spraak via MetaHuman Animator |
| Schort | Botten met fysica of Chaos Cloth, de proef beslist | Chaos Cloth |
| Botten per vertex | Hoogstens 8 op LOD0, 4 op de lagere | Geen grens |

Skelet: `SK_Mannequin` uit `Content/Characters/Mannequins/Meshes`, met dezelfde namen, ouders en rustpose. Extra botten komen er alleen als blad bij: de panden van de schort, losse kabels, zuigers en de batterij. Mechanische delen zijn star geskind (elk deel volledig aan één bot).

## Grens C++ en Blueprint

| Onderdeel | C++ (`ue-cpp-builder`) | Blueprint en assets (`ue-blueprint-builder`) |
|---|---|---|
| Logica en regels | Geen nieuwe spellogica | Geen |
| Haken | Eén functie die de doeksimulatie reset wanneer een warp het personage ver verplaatst (`ForceClothNextUpdateTeleportAndReset`), aangeroepen waar de warp start | `BP_Level1Character` gebruikt het nieuwe model direct als mesh |
| Data en afstelling | Geen | Skeletal meshes, materialen, physics asset, cloth-asset, LOD-instellingen, de socket voor de sigaret |
| Lichtjes van arm en batterij | Een component op het personage met één functie per lichtgroep (arm, batterij) die kleur, sterkte en ritme zet op de dynamische materiaalinstantie, en een delegate voor wie wil meeluisteren. De regels voor wanneer ze veranderen horen hier zodra ze beslist zijn | De materialen met de parameters `LichtKleur`, `LichtSterkte` en `LichtRitme` en het gloeimasker; de beginwaarden per onderdeel |
| Input en UI | Geen | Geen |

Namen die verdwijnen: `ABP_LV01_Volger`, `IK_LV01`, `IK_Mannequin`, `RTG_Mannequin_To_LV01`, `SK_LV01_Skeleton`. Voor ze weg mogen, zoekt de builder met `grep -rla "<Naam>" Content` wie ernaar verwijst. De tests in `RobotRoguelite.Character.Level1.*` die de retarget controleren, worden herschreven naar wat nu geldt: het model zit op Manny's skelet en draagt zijn eigen materialen.

## Bronnen

- Fab-catalogus ([`../fab-catalogus.md`](../fab-catalogus.md)): MetaHumans en de MetaHuman-plugin staan erin als bron voor het menselijke gezicht, met de waarschuwing dat ze zwaar zijn voor 4 GB. Daarom is de spelversie een afgeleide mesh zonder de MetaHuman-rig. Sci-fi Mech dient als materiaalvoorbeeld voor het metaal. Een kant-en-klaar personage dat past, zit niet in de bibliotheek. Voor leer, roest en stof zoeken we eerst in de bibliotheek (Megascans-oppervlakken, voor zover Jonas ze heeft).
- UE 5.9 ([`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md)): skeletal meshes behouden hun quads bij import (Retain Polygons), MetaHuman Animator kan door een script draaien (voor gezichtsanimatie in cutscenes), Mutable is stabiel (fase 7). De MetaHuman-tool From Custom Mesh staat beschreven in de [MetaHuman-documentatie](https://dev.epicgames.com/documentation/metahuman/metahuman-creator-from-custom-mesh-tool-in-unreal-engine): hij verwacht een menselijke vorm in A-pose en behandelt kleding als huid, dus de invoer is een hoofd en lichaam zonder kleren. Nagelezen op 23 dec 2026: de tool kan ook alleen een hoofd passen (modus Head And Body met enkel het hoofd), wat een vroege proef met het hoofd van taak 2 mogelijk maakt voor het lichaam er is. De invoer moet één samenhangende mesh zonder gaten of zelfdoorsnijdingen zijn. Zonder texture zoekt de tool de gelaatstrekken op een matcap. De documentatie noemt een zware wenkbrauwboog bij de vormen die wisselend passen; daar letten we op bij de proef. Het resultaat staat altijd in de A-pose en de topologie van MetaHuman.
- [OpenRigLogic](https://github.com/EpicGames/OpenRigLogic) van Epic (Jonas vroeg ernaar op 23 dec): MIT, C++ met Python-bindings om MetaHuman-DNA te lezen, te schrijven en de gezichtsrig te evalueren. De stabiele branch is 5.8; een branch voor 5.9 staat niet vermeld. Mogelijk nuttig in taak 3 en 7: zodra het hoofd door MetaHuman Creator is en de DCC Export de DNA levert, kan de mimiek in Blender getest worden en kunnen de morphs van de spelversie uit de rig komen. Af te wegen op dat moment; het verandert nu niets.
- Tripo, als aanvulling (Jonas: tot 3000 credits): Tripo P2.0 levert quads tot 25.000 vlakken en neemt vier aanzichten ([test van Digital Production](https://digitalproduction.com/2026/09/29/tripo-p2-0-put-quad-mesh-generation-to-the-test/), die erbij zegt dat quads alleen nog geen goede topologie voor gewrichten zijn). Hy3D 3.6 en Meshy zijn bekeken en vallen af: Jonas noemde alleen Tripo.

## Taken

Eén taak is één beurt van één builder. Na elke taak kijkt Fable na; pas daarna start de volgende. Bij een poort beslist Jonas.

| Nr | Builder | Taak | Klaar als |
|---|---|---|---|
| 0 | Fable | Voorbereiding: Manny's skelet en mesh uit Unreal naar Blender, referentiebord op schaal (183 cm van haarpunt tot zool), werkmap op de desktop, de vier nieuwe referentiebeelden in de repo zetten, controle dat Blender en de MCP draaien | Het skelet in Blender heeft dezelfde botnamen, ouders en rustpose als `SK_Mannequin` |
| 1 | Opus (Blender) | Blockout rond het skelet: lichaam, kleding en arm als eenvoudige vormen, silhouet gelegd over de vier A-pose-aanzichten | Poort 1: Jonas ziet silhouet en gewrichten over de referentie |
| 2 | Opus (Blender) | Lichaam en hoofd in hoge resolutie, zonder kleren, in A-pose: de magere bouw, de aders en pezen van de linkerarm, het gezicht naar de close-up | Renders naast de close-up en de aanzichten; Fable meet de verhoudingen van het gezicht tegen de referentie |
| 3 | Opus (Unreal, MetaHuman Creator) | Het hoofd en lichaam van taak 2 door From Custom Mesh, daarna huid, ogen en tanden afstellen | Een MetaHuman met gezichtsrig die op de referentie lijkt, in A-pose. Lukt de gelijkenis na twee rondes niet: terugweg kiezen (MetaHuman Creator of Tripo) |
| 4 | Opus (Blender) | Robotarm, batterij en kabels met code, elk bewegend deel los, draaipunten op Manny's gewrichten | Renders naast de detailbeelden van schouder en hand; elk gewricht draait zonder doorsnijding |
| 5 | Opus (Blender) | Kleding in hoge resolutie: onderhemd, de wijde broek met zakken en gereedschap, riem, laarzen, borststuk met bretellen. Plooien uit een doeksimulatie over het lichaam van taak 2 | Renders naast de referentie |
| 6 | Opus (Blender) | Rokdeel van de schort als panelen met dikte, rafels en gaten; haar en baard als strengen; sigaret | Poort 2: Jonas ziet de volledige hoge versie rondom |
| 7 | Opus (Blender) | Spelversie: nieuwe topologie met lussen op de gewrichten, UV's, bake van normal, AO en kromming, LOD's | Budget gehaald, geen gaten of omgekeerde vlakken, bake zonder naden |
| 8 | Opus (Blender) | Textures en materialen voor beide versies | Renders in neutraal licht naast de materiaalstalen van de sheet |
| 9 | Opus (Blender) | Skinning op het gekozen skelet, twistbotten, starre arm, extra botten; test met echte animaties uit het project (combo, opener, draaien, hurken, arm omhoog) | Poort 3: Jonas ziet beelden uit die animaties; geen ingeklapte schouder of elleboog, geen kleding die door het lichaam steekt |
| 10 | `ue-cpp-builder` | De cloth-reset bij een verre warp, met test | Build geslaagd, test groen |
| 11 | `ue-blueprint-builder` | Import met een herhaalbaar script, materialen, physics asset met de hand, cloth en botfysica voor de schort, socket en asset voor de sigaret, speler omzetten | Tests groen, schermafdrukken in negen houdingen, meting op de laptop |
| 12 | `ue-blueprint-builder` | Cutsceneversie samenstellen en één proefshot met een gesproken zin, gerenderd op de desktop met Movie Render Queue | Poort 4: Jonas ziet de video |
| 13 | Fable | Projectomschrijving, architectuurdiagram, vault, Fab-catalogus als er een pack bij kwam | Documenten kloppen met wat er staat |

## Stand

Bijgewerkt op 24 dec 2026.

| Taak | Stand | Waar |
|---|---|---|
| 0 | Klaar. Manny's skelet (89 botten van `SKM_Manny_Simple`) staat in Blender en gaat ongewijzigd terug naar Unreal: grootste afwijking 0,000153 cm en 0,000308 graden. | Verslag: [`personage-lv01-taak0.md`](personage-lv01-taak0.md). Scripts: `Tools/Blender/manny_rondreis.py`, `Tools/EditorScripts/manny_*.py` |
| 1 | Klaar, poort 1 gehaald. Het ruwe model staat op Manny's gewrichten. | `Tools/Blender/lv01/blockout.py` |
| 2 | Bezig. Het hoofd uit code (vier rondes van Opus) bleef in de blinde keuring op 5 à 6 steken. Jonas koos voor een hoofd uit Tripo dat Opus aanpast, en voor een proef met MetaHuman op het hoofd van ronde 4. Het Tripo-hoofd haalde zonder bewerking 6 en 7. Opus zette het op ware grootte, haalde kleren en kabels weg en trok achterhoofd, neus en omtrek naar de portretten; dat hoofd is op 24 dec **geslaagd** in de blinde keuring (ronde 6: twee keer "dezelfde man", twee keer een 8). Een tweede versie (oor, mond, kin, kaak, wangplooien, echte ogen) slaagde in ronde 7 opnieuw ("dezelfde man", 8 en 7) maar scoorde niet hoger: kaak en kin gingen vooruit, terwijl de echte ogen lieten zien dat de oogleden te ver open staan, en lippen, neusgaten en oorschelp bleven achter. De omtrek zit binnen 1 à 2 procent van het portret; wat scheelt zijn middelgrote vormen. Versie 3, waarin Opus oogleden, lippen, neus, oren en hals per onderdeel boetseerde, zakte in ronde 8 naar 6 en 6,5 ("zou familie kunnen zijn"): de plooien kregen rechte wanden, de oren werden vinnen en van opzij is er geen oog meer te zien. Boetseren met code haalt de grote vorm en stopt daar. Versie 1 blijft daarom het hoofd van optie A; versie 2 en 3 zijn bewaard en gaan niet verder. De volgende stap is versie 1 door MetaHuman From Custom Mesh, met de rimpels terug als normal map; dat wacht op de desktop. Huid, knipperen en de MetaHuman-stap met dit hoofd zijn niet getest. De MetaHuman-proef met het hoofd van ronde 4 is gelukt: de grote vorm komt over (94 procent van het gezicht binnen 1 mm), de oren worden te klein en alle rimpels verdwijnen. Jonas koos op 24 dec voor optie A, het Tripo-hoofd. Versie 1 is dezelfde dag door MetaHuman gehaald (tweede run, eigen project op de desktop): 97 procent van het gezicht ligt binnen 1 mm, de mond klopt, het rechteroor wordt te klein (4,3 in plaats van 6,0 cm) en alle rimpels en de overhangende ooglidplooi verdwijnen. Opus herstelde het oor (68,4 mm, versie 1 heeft 68,5) en bakte de rimpels van versie 1 als normal map op de UV's van MetaHuman (`hoofd_mh.py`); punten, vlakken en UV's zijn dezelfde 24.049 gebleven. Blinde keuring ronde 9 op dat hoofd: twee keer "dezelfde man", 7 en 7,5, dus geslaagd volgens de regel en een halve tot hele punt onder versie 1 (8 en 8). Beide juryleden zouden het nog niet doorlaten als fotorealistisch hoofd, met de ogen als eerste reden: de irissen staan samen 5 mm te dicht, de plooi onder de wenkbrauw ligt 3 mm te hoog en het oog is in profiel een spleet. Daarna: de onderlip als band, ondiepe neusgaten, een te lange oorklep. De ogen in die beelden waren gladde bollen met een ingekleurde iris, niet de ogen van het eindmodel. Er wordt daarom niet opnieuw aan oogleden en lippen geboetseerd: het afgewerkte hoofd gaat terug door MetaHuman op de desktop voor de gezichtsrig, echte ogen en een rustuitdrukking met zware oogleden, en wordt daarna opnieuw gekeurd. Die terugweg loopt en is nog niet nagekeken. | `Tools/Blender/lv01/hoofd.py` (ronde 4, commit `e806f29`), `Tools/Blender/lv01/hoofd_tripo.py`, `Tools/Blender/lv01/hoofd_tripo_v2.py`, `Tools/Blender/lv01/hoofd_tripo_v3.py`, [`keuring-hoofd/`](../../Tools/Blender/lv01/keuring-hoofd/ronde9-uitslag.md), `Tools/Blender/lv01/hoofd_mh.py`, [`metahuman-proef/verslag.md`](../../Tools/Blender/lv01/metahuman-proef/verslag.md), [`metahuman-proef/verslag-tripo-v1.md`](../../Tools/Blender/lv01/metahuman-proef/verslag-tripo-v1.md) **Ogen (24 dec, `Tools/Blender/lv01/hoofd_ogen.py`):** de oogstand zat in het model zelf (oogbolmiddelpunten 57,4 mm, blik 7 en 11 graden naar buiten). Op het portret gemeten met een gepaste camera is de irisafstand voor dit hoofd 62,7 mm (95%: 61,5 tot 64,2). Beide oogbollen staan nu star recht vooruit op 62,0 mm, het ooggebied is als één stuk 2,0 mm per kant naar buiten geschoven (grootste verplaatsing 2,87 mm, niets buiten 35 mm rond het oog). Met de lokale proefrig: spleet bij `eyeBlink` 1 van 0,38 en 0,50 mm naar 0 en 0,06 mm, zichtbare oogbol van 7,8 en 6,1 naar 3,7 en 2,9 mm². Nog afwijkend: de iris ligt 1,7 en 1,3 mm dichter bij de neus dan het midden van de opening, en bij gesloten ogen steekt de oogbol op 14 tot 46 punten tot 1,1 mm door het lid. Niet getest in MetaHuman of Unreal; het doelbestand staat op de desktop voor de rig van Epic. |
| 4 | Bezig. Ronde 1 van de blinde keuring naast de karaktersheet gaf 5 tegen 8: de gewrichten goed, de vorm niet. Het maatbestand is herzien (v4: een bundel buizen, een open kooi, een hand met dunne kootjes, roest en vuil per materiaal) en opnieuw gebouwd, met alle controles schoon (232 objecten, pols 61 graden). Ronde 2 (24 dec) gaf 6,5 en 6 tegen 7,5 en 8: dichterbij, niet geslaagd. Bouw en detail scoren nu gelijk met de sheet; silhouet, materiaal en karakter niet. Ronde 3 (v5: dikkere buizen in de bovenarm, drie soorten klemmen, een rugplaat op de hand, gesloten vingertoppen, per metaalsoort een eigen afwerking) gaf 6 tegen 8: niet vooruit. Drie rondes stond hetzelfde bovenaan (een gedraaide kolom van trommels, een te lichte kooi, een hand als klomp) en drie rondes kwamen er onderdelen bij op dezelfde opbouw. De aanpak is daarom omgegooid: de omtrek van de sheet is gemeten ([`briefs/v6_silhouet.md`](../../Tools/Blender/lv01/robotarm/briefs/v6_silhouet.md)), eerst kwam er een grijs model dat alleen die omtrek haalt, daarna het detail. Ronde 4 (v6) gaf 7 tegen 8 en 7 tegen 7,5: detail, materialen en bouw gelijk of beter, alleen het silhouet bleef drie punten achter. Ronde 5 (v6b, na een herstelronde op schouder, banden, pols en vingers) gaf 6 tegen 8 en 7 tegen 7,5: niet vooruit. Vier rondes staat de arm op 6 à 7 tegen 7,5 à 8. Hij wint op bouw en op detail van dichtbij en verliest op karakter en silhouet: de sheet heeft een bundel van drie gelijke buizen, een hand met een middenhand en een kooi van banden om de schouder, en alles staat er een beetje scheef. De arm is op 24 dec **vastgezet op v6b** (commit `9528fa0`) zodat het hoofd, het lichaam en de kleren verder kunnen; alle controles zijn schoon (245 objecten, 0 botsingen, pols 56,3 graden). Dat is een voorlopige keuze van de coördinator: een Tripo-arm als basis of een extra ronde op de vorm kan later nog, de bronnen blijven staan. De arm staat sinds 24 dec op Manny (`tools/naar_manny.py`: 245 objecten, drie kabels over een gewricht). Op het Tripo-lichaam, naast de arm die Tripo met dat lichaam meegaf, oogt hij dun en donker, en de Tripo-arm ligt in vorm, dikte en kleur dichter bij de referentie. De Tripo-arm is wel één versmolten stuk waar niets aan beweegt. Jonas koos op 24 dec (paneel `robotarmen-op-tripo-lichaam.jpg`): "A maar werk B ook uit". A is de Tripo-arm, in starre delen geknipt; B is de arm uit code. Voor A knipt Opus de Tripo-arm in delen per bot (`robotarm_tripo.py`), vertrekkend van de onvervormde arm. B is dezelfde dag herbouwd op dit lichaam (v7, drie rondes): de schouder is rond de schouder van het lichaam gebouwd met een leren lap, een kraagring, een kooi en de lamp opzij, boven- en onderarm zijn bundels van drie buizen, de hand heeft een middenhand en de metalen zijn warmer. De controles zijn schoon (167 objecten, 0 botsingen in de standen, pols 56 graden) en een nieuwe controle toetst de arm tegen het lichaam in acht standen. Twee kanttekeningen: `pose_check` slaat negen cellen van het schouderraster over waar de bovenarm in de romp zelf steekt, en de stand met de arm 90 graden zijwaarts botst nu. Naast de referentie blijft A dichter in silhouet: bij v7 zie je vooraan een bol tussen kooi en grondplaat waar de referentie een dicht blok heeft, en de elleboog is van opzij te smal (48 tegen 76 mm). v6b staat in `review/parts-v6b.json`. De Tripo-arm is daarna in 36 starre delen geknipt (`robotarm_tripo.py`): elleboog, pols, onderarm en vingers scharnieren schoon, de schouder kruist tot 18 mm bij arm vooruit en omhoog. Jonas zag beide armen en koos op 24 dec om 16:00 de arm uit code: "i want to go furthe with the Opus code arm, the only thing is where its attached to the body with a plate, it sits too high up". Het werk aan de Tripo-arm is gepauzeerd en bewaard (de schouderherbouw `robotarm_tripo_schouder.py` is niet af). Bij v7 klom de grondplaat over de schoudertop tot tegen de hals, waar de referentie blote huid, de hemdband en de bretel toont; Jonas omcirkelde dat stuk. In v7b (alleen deel 10 gewijzigd) volgt de lap de rand van het gat en blijft ze binnen het armsgat: de top van het metaal aan de romp ligt van voren 2 mm onder de bovenhoek van het armsgat (referentie 8 eronder, v7 24 erboven) en de bevestiging loopt nog 9 mm voorbij die hoek naar de hals (referentie 5, v7 66). Het dak steunt nu met voeten op de grondplaat, de batterijslang komt voor onder de lap uit. Controles op v7b: 169 objecten zonder botfouten, 0 botsingen in de standen, pols 56,1 graden, 8 van 8 standen schoon tegen het lichaam. Nog anders dan de referentie: de metalen rand loopt in de oksel ongeveer 4 cm lager door, tussen kraagring en kooi is de naaf te zien, en voor op het armsgat steekt een rest van de Tripo-arm uit die aan het lichaam vastzit. | `Tools/Blender/lv01/robotarm/` (`BUILD-LOG.md`, [`review/keuring-ronde5-uitslag.md`](../../Tools/Blender/lv01/robotarm/review/keuring-ronde5-uitslag.md)) |
| 5 | Bezig sinds 24 dec. De kleren worden in de cloud gebouwd, zonder de Blender op de desktop: een basisscène met Manny, het ruwe model en het referentiebord (`kleren/maak_basis.py`), en vier Opus-bouwers die elk één stuk maken als één script: de broek met de riem, de laarzen, het onderhemd met het borststuk en de bretellen, en de batterij met haar slang plus de sigaret. De eisen staan in [`kleren/OPDRACHT.md`](../../Tools/Blender/lv01/kleren/OPDRACHT.md): het silhouet van het ruwe model blijft binnen 1,5 cm, stof heeft dikte en naden, niets gaat door elkaar, en elk stuk moet kunnen bewegen. De takentabel vroeg plooien uit een doeksimulatie over het lichaam van taak 2. Dat lichaam is er nog niet, dus de bouwer vormt de plooien zelf en het ruwe model dient onder de kleren als lichaam. `silhouet.py` en `toon.py` renderen nu ook zonder beeldscherm (`LV01_ENGINE=CYCLES`). De vier bouwers zijn klaar. De batterij met haar slang en de sigaret (een rechte filtersigaret, zoals op de referentie) liggen na twee rondes dicht bij de referentie. De broek met de riem, de laarzen en het onderhemd met borststuk en bretellen zijn nette lagen met dikte en naden, maar eerste versies: het kruis raakt het lichaam, Manny's kuit steekt door de laars, het borststuk snijdt de riem en het leer oogt nieuw. Ze kregen geen verdere ronde, omdat Jonas dezelfde dag voor een lichaam uit Tripo koos (zie de rij hieronder). Ze blijven bewaard. | `Tools/Blender/lv01/kleren/` (`broek.py`, `laarzen.py`, `hemd_schort.py`, `batterij.py`) |
| 2 en 5, lichaam uit Tripo | Bezig sinds 24 dec. Eén Tripo-generatie van de hele figuur in A-pose zonder rokdeel (voor- en achteraanzicht als invoer, 4K-textures, 4,95 miljoen driehoeken, raming 80 tot 100 credits). Opus zette ze op ware grootte, bracht de gewrichten naar Manny's rustpose (rest hoogstens 0,1 cm; de bal van de voet ligt 3,2 cm naast `ball_l/r` omdat de laarzen niet vervormd zijn) en knipte hoofd, robotarm en lichaam los zonder een driehoek te verliezen. De vervorming is een functie van de plek en is herbruikbaar. Het lichaam is één versmolten buitenschil, hol onder de kleren. Tripo gaf twee batterijkastjes op de rechterheup; de referentie heeft er één, dus ze worden vervangen door de batterij uit code. De linkervingers zijn 1 tot 3 cm langer dan die van Manny en nog niet per kootje gericht. Elke driehoek heeft een label voor zijn materiaal (`lichaam_delen.py`: huid, hemd, borststuk, bretellen, riem, broek, twee laarzen, twee batterijen, metaal, rest). De grenzen zijn goed op enkele smalle stroken leer en zoom na; de topologie is niet gewijzigd. De eerste proef op het skelet (`lichaam_rig.py`) nam de gewichten van Manny over per lichaamsdeel en zette acht standen: armen omhoog, stoot, hurkzit, hoge trap, voorover met draai, uitval, op de tenen. De schil vervormt ongeveer zo goed als Manny's eigen mesh: de rek per streek ligt dicht bij Manny, en het volume van de bovenarm ook (0,97, 1,06 en 1,13 tegen 0,98, 1,06 en 1,12). Oksel, armsgat, taille, riem en kruis blijven heel. Wat fout gaat: de versmolten robotschouder scheurt open bij armen omhoog, de batterijen steken in de hurkzit in de dij, de knie verliest daar 20 procent volume (Manny 7), de klep van de dijzak buigt als rubber en de neus van de achterste laars wordt ingedrukt bij de uitval. De linkerhand hangt star aan `hand_l`: een vuist kan nog niet. Daaruit volgt voor het eindmodel: de robotarm, de batterij, de gespen en de zakkleppen worden losse, starre stukken, en knie, bil en schoudertop krijgen een correctievorm of een hulpbot. Opus haalde daarna de twee batterijen en de kabelrest ertussen uit de schil (`lichaam_batterij.py`): de heup is gevuld met de gespiegelde linkerkant, zodat zak, zijnaad, lussen en riem doorlopen, en het hemd onder de rechteroksel is dicht. Bestaande punten zijn niet verschoven, de open randen in heup en hemd gaan van 643 naar 0. De batterij uit code hangt los aan `pelvis`, met de lampjes in een eigen materiaalslot (`LV01_licht_batterij`). Ze blijft vrij van de stof in zeven van de acht standen (2,3 mm in rust, 2,0 bij de hoge trap, 1,4 bij de uitval). In de hurkzit steekt de dij 53 mm in de kast: daar is een hulpbot onder `pelvis` voor nodig dat de kast laat wegkantelen, aangestuurd uit de buiging van `thigh_r`. Dat bot is niet gebouwd; 70 graden kantelen is veel, dus opschuiven hoort bij de afweging. De batterij telt 541.568 driehoeken en moet voor de spelversie fors omlaag. Niet getest: Unreal, echte animaties, de twist-botten zoals Unreal ze aanstuurt, de spelversie. | `Tools/Blender/lv01/lichaam_tripo.py`, `lichaam_delen.py`, `lichaam_rig.py` |

### Gereedschap in Blender

De scripts staan in `Tools/Blender/lv01/` en met dezelfde inhoud in de werkmap op de desktop (`C:\Users\Gebruiker\Claude projects\LV01-personage\scripts`). Het werkbestand is `blender\lv01_werk.blend` in die map.

- `referentiebord.py` zet de referentiebeelden op schaal in de scène. Het personage kijkt langs -Y, zijn linkerkant is +X, de zool staat op z = 0 en de man is 183 cm van haarpunt tot zool (0,122 cm per pixel). De robotarm is zijn rechterarm.
- `silhouet.py` rendert het model orthografisch op het vlak van een referentiebeeld en vergelijkt de twee maskers: de overlap voor het hele beeld, de overlap voor romp en benen (binnen 26 cm van de middellijn) en de randen per hoogte.
- `toon.py` maakt per aanzicht een paneel met de referentie, het model en de overlap, telkens met Manny's skelet erover.
- `blockout.py` bouwt het ruwe model. `bouw()` gebruikt Manny's gewrichten uit het armature; `bouw(GEWRICHTEN_REFERENTIE, "LV01_blockout_ref")` bouwt hetzelfde model op de gewrichten die uit de tekening gemeten zijn, om te vergelijken.

Een ijkblok van 50 bij 30 bij 183 cm lag in de meting op 1 mm van de randen van het referentiebord.

### De robotarm in delen (blender-by-parts)

Jonas vroeg op 23 dec om de skill blender-by-parts (github.com/cth9191/blender-to-web, MIT) te gebruiken voor de definitieve robotarm. De scripts zijn eerst nagelezen: `install.py` kopieert twee mappen en wist niets, de bouwscripts lezen en schrijven alleen in hun eigen projectmap, en alleen de map `farm/` (gehuurde videokaarten) gaat het net op. Die map is weggelaten. Het proefvoorwerp van de skill bouwt en rendert op Blender 5.3.1.

De arm staat in `Tools/Blender/lv01/robotarm/`. Hoe het werkt:

- **Eén bestand met alle maten.** `parts.json` beschrijft de arm in vijf delen: de schouderbasis op de romp, de bovenarm met de kooi en het lampje, de onderarm, de hand en de kabels. Waar een beeld en het bestand elkaar tegenspreken, wint het bestand.
- **De draaipunten komen uit Manny, niet uit de tekening.** `tools/kaders_uit_manny.py` rekent de 23 botten van schouder tot vingertop om naar een bouwruimte waarin de arm gestrekt langs één as ligt (`kaders.json`). Zet je die keten terug in Manny's rustpose, dan valt elke vingertop op 0,0 mm van Manny. Elk object hangt star aan één bot; alleen een kabel over een gewricht heeft er twee.
- **Het moet kunnen bewegen.** Het bestand legt per gewricht vast welke ruimte van wie is: bij de elleboog mag niets aan de buigkant verder uitsteken dan 0,52 keer zijn afstand tot de pen, zodat de arm tot 125 graden dichtvouwt. `tools/pose_check.py` zet de gebouwde arm in twintig standen en twaalf samengestelde polsstanden en meldt wat door elkaar gaat. `tools/pols_ruimte.py` meet per schil van 1 mm rond het polsgewricht hoeveel graden er tussen hand en onderarm blijft.
- **Wie wat doet.** Fable schrijft het maatbestand, de regels en de opdrachten en modelleert zelf niet. Een verse inspecteur rekent het bestand na. Daarna bouwt Opus de vijf delen, één bouwer per deel, elk in één bestand. Niemand keurt zijn eigen werk.
- **Alles draait in de cloud**, op de bpy-module 5.3.1 zonder videokaart. De Blender op de desktop blijft vrij voor het hoofd. Het resultaat gaat daarna naar het werkbestand op de desktop.

Stand op 23 dec 2026, laat: vijf Opus-bouwers hebben elk hun deel gebouwd. De materialen van de vijf delen zijn daarna gemeten en gelijkgetrokken (`tools/kleur_meting.py`, `parts/70_afwerking.py`): de basiskleuren lagen al dicht bij elkaar, metaalwaarde en ruwheid niet. De pols botste bij 44 graden kantelen (de duimsteun van de hand tegen polsklem B). In versie 3 van het maatbestand is die klem 10 mm breed met een kegel ervoor, en de pols is schoon tot 55 graden in elke richting bij elke rol tot 60 graden.

Niet in dit deel: de batterij aan de riem, de slang naar de schouder en de nekkabels (die volgen als het lichaam en de riem er zijn), en de rig, UV's, textures en de spelversie.

### Blinde keuring

Ook overgenomen uit de skill, voor de arm en voor het hoofd: een verse agent die geen eerdere ronde zag, krijgt alleen twee beelden naast elkaar (de referentie en onze render, zonder te weten welke van ons is) en noemt de drie dingen die het zwakkere beeld verraden. Twee juryleden per ronde, afzonderlijk gestart. De regel voor geslaagd ligt vooraf vast in `Tools/Blender/lv01/robotarm/SCORE.md`. Geslaagd betekent klaar om aan Jonas te tonen, niet goedgekeurd.

Uitslag ronde 3 (23 dec 2026): niet geslaagd. Beide juryleden zeggen "zou familie kunnen zijn" en geven de gelijkenis 5 en 6. De buitenomtrek klopt (jurylid 2 geeft die een 9); de oogkassen krijgen van beiden een 3, en ook de wangen, de neuspunt en de mond wijken af. Kaak en kin halen 4 en 6, de wenkbrauwboog 4 en 6. De scheefstand die beiden in het voorblad zagen, zit in de camera van het paneel: in de mesh staan ogen en oren links en rechts even hoog. Rapporten en tabel: [`Tools/Blender/lv01/keuring-hoofd/`](../../Tools/Blender/lv01/keuring-hoofd/ronde3-uitslag.md). Ronde 4 neemt hun verschillen als opdracht en krijgt nieuwe juryleden.

Uitslag ronde 4 (23 dec 2026): weer niet geslaagd, en de cijfers staan stil. Twee nieuwe juryleden geven 6 en 5 en zeggen allebei "zou familie kunnen zijn". Over twee rondes en vier juryleden krijgt de omtrek een 8 of 9 en de vormen erbinnen een 4: oogleden, mond, wallen en hals lukken niet uit een volume van functies. Het fijne reliëf van ronde 4 is afgeleid uit de helderheid van de twee kale portretten; `hoofd.py` leest die beelden dus bij het bouwen. Volgens de regel verandert nu de aanpak. De keuze ligt bij Jonas: een hoofd uit Tripo dat Opus op Manny zet (aanbevolen), nog één ronde Opus, dit hoofd door MetaHuman halen, of het hoofd laten rusten. Tabel: [`ronde4-uitslag.md`](../../Tools/Blender/lv01/keuring-hoofd/ronde4-uitslag.md).

### Poort 1: het ruwe model op Manny's skelet

Overlap met de A-pose-beelden zonder schort (1 is volledig):

| Aanzicht | Op de gewrichten uit de tekening | Op Manny's gewrichten |
|---|---|---|
| Voor, romp en benen | 0,936 | 0,906 |
| Achter, romp en benen | 0,938 | 0,905 |
| Rechts | 0,915 | 0,872 |
| Links | 0,924 | 0,883 |
| Voor, hele beeld met armen | 0,909 | 0,801 |

Het hele beeld scoort op Manny lager omdat zijn rustpose de armen wijder houdt en de ellebogen buigt. Dat verschil komt van de houding; de vorm van de armen is dezelfde.

Wat de meting over Manny zegt, op dezelfde schaal als de tekening:

- De schoudergewrichten staan 38,0 cm uit elkaar tegen 31,4 cm in de tekening: 3,3 cm per kant breder, en 3,4 cm lager.
- Heup en knie liggen op een halve centimeter van de tekening.
- De enkel ligt op 8,2 cm boven de vloer; in de tekening op 14 cm, door de laars. De laars krijgt daarom een zool van 3,8 cm en de enkel zit 4,4 cm boven de binnenzool. Het bot `ball_l` ligt in de zool. (Cijfers van de modelleur, niet apart nagemeten.)
- De romp houdt de maat van de tekening (halve breedte 14,4 cm op z = 1,30 m en 14,8 cm op 1,40 m). Alleen de schouderkop volgt Manny's gewricht. De wervelbotten liggen volgens de modelleur 7,5 tot 11 cm onder het oppervlak; ze hoeven de vorm niet te bepalen.
- De negen delen van de robotarm hebben hun oorsprong exact op hun bot (`clavicle_r`, `upperarm_r`, `lowerarm_r`, `hand_r` en de eerste kootjes van de vijf vingers).
- Het model is 180,4 cm hoog, 59.909 vlakken, zonder open randen.

Jonas koos bij deze poort (23 dec) om Manny's schouders te houden (weg A). Het skelet blijft dus exact dat van Manny en poort 1 is gehaald.

Vastgesteld tijdens het werk:

- De bretels lopen op de rug evenwijdig. Alle achteraanzichten tonen dat zo.
- De zijaanzichten spreken elkaar tegen: in het rechterprofiel staat het hoofd 3 cm verder naar voren dan in het linker.
- Zwak in het ruwe model, en bewust zo gelaten: het gezicht heeft geen gelijkenis, het haar bestaat uit dikke strengen, de linkerarm is te glad, en gereedschap, halsdraadjes en extra slangen ontbreken.

## Tests

- Automation Tests: het model gebruikt het skelet van Manny en heeft al zijn botten; hoogte 180 cm en kijkrichting; elk materiaal is het eigen materiaal en niet het grijze raster; combo, opener en stickkeuze werken op dit personage; de handsocket ligt tijdens een slag waar die van Manny ligt (binnen een centimeter); de schort blijft na een warp binnen een redelijke afstand van het bekken; de sigaret hangt aan zijn socket.
- Metingen in Blender per taak, door Fable nagelezen: aantal driehoeken per onderdeel, vlakken met meer dan vier hoeken, losse vertices, gewichten die niet tot 1 optellen, vertices met te veel botten, texeldichtheid.
- Kijken: renders uit vaste camera's die overeenkomen met de referentie-aanzichten, en beelden uit echte animaties. Beweging zelf beoordeelt Jonas in de editor.

## Ontwerpkeuzes en bekende grenzen

- **Verhoudingen volgen Manny.** De man op de sheet is mager met lange ledematen. Waar dat botst met Manny's gewrichten, wint het skelet: de armen en benen krijgen Manny's lengte en de magerte zit in de omtrek. De robotarm wordt dikker dan de linkerarm maar even lang, zodat de hand uitkomt waar de animatie haar zet.
- **Gebogen houding is animatie.** De ronde rug van de ontspannen beelden komt in de idle en de gang, niet in de rustpose.
- **Wat de referentie niet toont, wordt ingevuld**: de binnenkant van de armen, de zolen, de bovenkant van de schouders onder het haar, en het gezicht van opzij in detail.
- **Fotorealisme van het gezicht** is het grootste risico. Het hangt af van wat Opus uit code haalt en van hoe goed From Custom Mesh de gelijkenis bewaart. De eerste poging zal niet meteen raak zijn; reken op enkele rondes bij poort 2. De terugwegen staan in de aanpak.
- **Fable ziet stilstaande beelden, geen beweging.** Vervorming controleren we op losse frames uit animaties. Of het in beweging goed voelt, moet Jonas zeggen.
- **De desktop heeft 16 GB werkgeheugen.** De hoge versie wordt per onderdeel bewerkt en niet als één sculpt van miljoenen vlakken.
- **Blender moet open staan.** De modelleur werkt via de MCP-server in de open Blender (5.3.1) op de desktop, met de add-on gestart. Staat Blender dicht, dan ligt het werk stil.
- **De bronbestanden zijn groot.** De `.blend`-bestanden van de hoge versie blijven op de desktop in `C:\Users\Gebruiker\Claude projects\LV01-personage`. In de repo komen de exports (FBX en textures) via LFS en de scripts.

## Manny's skelet: voor- en nadelen

Jonas vroeg dit op 23 dec, voor de start. Er zijn vier wegen:

| Weg | Wat het is |
|---|---|
| A. Manny exact | Het skelet `SK_Mannequin` met dezelfde botten en dezelfde gewrichtsposities. Het lichaam wordt eromheen gevormd. |
| B. Manny met eigen verhoudingen | Dezelfde botten en namen, maar de gewrichten verschoven naar het lichaam van de oude man. Unreal past de animaties aan via de retarget-instelling van het skelet. Zo zat het Tripo-model in elkaar. |
| C. MetaHuman-skelet | Het lichaamsskelet van MetaHuman, met veel extra correctiebotten. Animaties van Manny komen er via een retarget op. |
| D. Eigen skelet met onzichtbare mannequin | Wat nu in main staat: Manny animeert onzichtbaar, het model neemt elke frame de pose over. |

Voordelen van Manny (A of B):

- Alles wat het project aan animatie heeft, staat op `SK_Mannequin`: de GASP-locomotion met haar Motion Matching-databases, de combomontages, de counter, wat Kimodo oplevert en bijna elk animatiepack op Fab. Het speelt zonder tussenstap.
- Geen tweede skelet dat elke frame meerekent. Bij weg D animeren er twee meshes per personage.
- Wat de code berekent, is wat je ziet. Warps, raakvensters en sockets rekenen op de botten van de mesh die je ziet, zodat een vuist het doel raakt waar ze volgens de code raakt. Dat was Jonas' bevinding van 16 dec.
- Voetplaatsing, IK-rig, Control Rig en physics asset van de mannequin zijn herbruikbaar.
- Latere onderdelen (Robotbeen B, Beide Benen) en Mutable in fase 7 hangen allemaal aan één skelet.
- Vijanden gebruiken hetzelfde skelet, wat gepaarde animaties (counter, takedown) eenvoudiger maakt.

Nadelen van Manny:

- **De verhoudingen zijn die van een atletische man.** Bij weg A krijgt de oude man Manny's schouderbreedte en beenlengte. Mager kan, smal in de schouders niet. Weg B lost dat op, maar dan komt een hand een paar centimeter anders uit dan in de bronanimatie; voet-IK en sockets op de zichtbare mesh vangen dat op.
- **Geen botten voor het gezicht.** Manny heeft alleen een hoofdbot. Mimiek in het spel loopt via morphs, en spraak in cutscenes via het MetaHuman-gezicht als apart onderdeel bovenop het lichaam.
- **Weinig hulp bij vervorming.** Manny heeft twistbotten voor armen en benen, maar niet de tientallen correctiebotten van MetaHuman. De blote linkerschouder en elleboog zijn daardoor het gevoeligste punt. Oplossing: correctiemorphs of enkele extra hulpbotten, gestuurd door de pose.
- **De robotarm moet een mensenarm volgen.** Schouder, elleboog, pols en vijf vingers met elk drie kootjes liggen vast. Zuigers en losse kabels vragen extra botten met een eigen aansturing.
- **Schort, kabels en haar hebben geen botten.** Die komen erbij als bladbotten. Dat wijzigt het gedeelde skelet-asset, of het personage krijgt een eigen skelet dat Unreal als compatibel met Manny behandelt.
- **Het karakter zit niet in het skelet.** Animaties voor Manny zijn gemaakt voor een gezond lichaam. De gebroken gang en de kromme rug moeten uit eigen animaties komen (fase 7), welk skelet we ook kiezen.
- Manny is van Epic en mag alleen in Unreal-projecten gebruikt worden. Voor deze game is dat geen beperking.

Advies: Manny, met weg A als vertrekpunt. Het MetaHuman-skelet (C) vervormt mooier, maar elke animatie moet er via een retarget op en het kost veel meer botten, wat op de laptop telt. De onzichtbare mannequin (D) werkt vandaag, maar kost dubbel rekenwerk en zet een foutmarge tussen wat de code berekent en wat de speler ziet. Poort 1 toont het silhouet op Manny's exacte gewrichten naast de referentie. Ziet de oude man er daar te breed uit, dan versmallen we de schouders met weg B, zonder de botnamen of de animaties te verliezen.

Jonas koos op 23 dec voor twee wegen tegelijk: een hoofd uit Tripo dat Opus aanpast, en het hoofd van ronde 4 door MetaHuman From Custom Mesh. Het hoofd van ronde 4 blijft bewaard als aparte versie (commit `e806f29`, en op de desktop `blender\archief\hoofd_ronde4.blend`).

Uitslag ronde 5 (23 dec 2026), het hoofd uit Tripo zonder bewerking: niet geslaagd, wel beter. Twee nieuwe juryleden geven 6 en 7 en zeggen opnieuw "zou familie kunnen zijn". Kaak en kin (6 en 7) en de wenkbrauwboog (7 en 7) halen de lat; de ogen krijgen 4 en 5. Tripo maakte het hoofd in één generatie uit de twee kale portretten (raming 80 credits): één mesh van 5,0 miljoen driehoeken met een textuur van 8192 pixels, als buste met hemd, bretels en kabels erin. Een jurylid toonde aan dat het vooraanzicht van de render van dichterbij genomen was dan het portret; de bladen van de volgende ronde krijgen de afgestelde camera's uit `hoofd.py`. Tabel: [`ronde5-uitslag.md`](../../Tools/Blender/lv01/keuring-hoofd/ronde5-uitslag.md).

## Beslissingen van Jonas (23 dec 2026)

- LV 01 / A is het startpersonage. Robotbeen B en Beide Benen zijn latere upgrades op dit model.
- De wijde broek met gereedschap van de sheet.
- Alleen het rokdeel van de schort gaat af, en dat beweegt als doek. Borststuk en bretellen blijven.
- Robothand: duim en drie werkende vingers, de pink een stomp.
- Cutscenes worden vooraf gerenderd.
- Hij praat in cutscenes; tijdens het spelen volstaat mimiek.
- Tripo mag tot 3000 credits, maar Jonas wil vooral zien wat Opus 5.6 zelf kan modelleren.
- Er zijn vier grotere beelden bijgekomen (voor, zij, achter, gezicht).
- De MetaHuman-plugin mag op de desktop.
- Het skelet is dat van Manny, met exacte verhoudingen (weg A). Poort 1 toont het ruwe model naast de referentie; zijn de schouders daar te breed, dan sturen we bij.
- Over het hoofd na twee rondes van Opus: eerst meer gelijkenis voor er iets anders gebeurt. "De kaaklijn moet steviger en mannelijker zijn evenals zijn kin die zou ook stevig en puntiger moeten zijn. De wenkbrauwen moet je ook eens bekijken."
- Na poort 1: Manny's schouders blijven, ook al zijn ze 3,3 cm per kant breder en 3,4 cm lager dan in de tekening. De schouders versmallen (weg B) is van tafel.
- Over het hoofd na vier rondes: "Laat ons A eens proberen maar hou zeker het hoofd bij dat je nu al gemaakt hebt. Probeer ook eens C." A is een hoofd uit Tripo dat Opus aanpast, C is het hoofd van ronde 4 door MetaHuman halen. Jonas voegde daarvoor de Tripo-connector toe; Hy3D en Meshy gebruiken we niet.

## Beslissingen van Jonas (24 dec 2026)

- Het hoofd: optie A, het Tripo-hoofd dat Opus bewerkt, gaat verder naar ogen, huid en gezichtsrig.
- Het lichaam: "Zullen we voor de body anders niet dezelfde weg gaan als het hoofd? Behoud wat je hebt gemaakt tot nu toe maar start een Tripo en bewerk het daarna met Opus". De textures zijn 4K (8K zit niet in het abonnement).
- Robotarm (13:28): "A maar werk B ook uit". De Tripo-arm, in starre delen geknipt, gaat verder; de arm uit code wordt daarnaast uitgewerkt.
- Robotarm (16:00, vervangt de keuze van 13:28): "nice work on the B (Opus) arm. Pauze work on the Tripo arm because i want to go furthe with the Opus code arm, the only thing is where its attached to the body with a plate, it sits too high up". De arm uit code gaat verder. De Tripo-arm is gepauzeerd en blijft bewaard. De bevestiging aan het lichaam komt lager.
- De gezichtsrig (16:37, op de kaart): "Ja, via Epic". De rig van het hoofd wordt door de onlinedienst van Epic gemaakt zodra de ogen goed staan. Jonas meldt zich daarvoor zelf aan op de desktop; de vorm van het hoofd gaat naar Epic. Andere downloads (Optional Content, Texture Sources) vallen hier niet onder.
- De robotarm met de lagere bevestiging (16:58, projectchat): "de arm ziet er goed uit, goed gedaan. Wat bedoel je met bol?" De arm uit code (v7b) is daarmee goedgekeurd. Op de vraag of de gestreepte bol tussen kraagring en kooi zichtbaar mag blijven, antwoordde hij "ja": er komt geen plaatwerk over en de schouder blijft op dat punt zoals hij is.
- MetaHuman-werk wacht (17:08, projectchat): "wacht even met metahuman werk. ik moet de metahuman core data nog downloaden". Stand op dat moment: de ogen zitten in `MHC_tripo_v1_v3` (binnen 0,001 mm van het doel, irissen 62,0 mm, blik recht), de rig van Epic is twee keer aangevraagd zonder aanmelding en niet gebouwd. Om 17:25 meldde Jonas "core data is installed" en ging het werk verder.
- De gezichtsrig van Epic zit op het hoofd (17:39, personage `MHC_tripo_v1_v3`, `MHC_tripo_v1_v3_Head.dna`: 870 gewrichten, 263 besturingen, 782 blendshapekanalen). Eén aanvraag nadat Jonas zich aanmeldde; met de twee mislukte pogingen erbij ging de vorm van het hoofd drie keer naar Epic. De neutrale huid bleef binnen 0,001 mm van het doel. Ogen dicht met alleen `eyeBlink`: spleet 0 mm (proefrig tot 0,67). Glimlach: rek aan de mondhoeken 4,2 keer (proefrig 6,4). Mond open: 12,7 keer en 79 omgeklapte vlakken (proefrig 13,8 en 85; Epics standaardhoofd 3,7 en 2), dus de oorzaak zit in de puntverdeling van ons hoofd aan de mondhoeken. De standen zijn nagerekend met eigen code en punt per punt vergeleken met Unreal (grootste verschil 0,33 mm). Niet getest: beweging, spraak, huid en textures, hoofd draaien, lagere detailniveaus. Voor een compleet personage vraagt Unreal nog "Download Texture Sources"; die keuze ligt bij Jonas. Verslag: `Tools/Blender/lv01/metahuman-proef/verslag-tripo-v1-v3.md`, scripts in `metahuman-proef/tripo-v1-v3/`.
- Textures van het hoofd (18:05, op de kaart): "Ja, Epics textures op 4K". Het ja dekt "Download Texture Sources" op 4K voor dit hoofd, geen andere downloads. Daarna bouwt Unreal het personage compleet en komen Epics huid en onze eigen kleur- en normal map naast elkaar.
- Arm uit code op het lichaam (24 dec, `Tools/Blender/lv01/samen_arm.py`, uitvoer `samen/arm/lichaam_v3.blend`): oude Tripo-arm, zijn resten en de generatorkabel weg; huidkap onder de schouder (8.236 punten, eigen textuur); flankstrook volgt hemd en huid (-6,1 tot +7,6 mm in alle standen); geen bestaand punt van de schil verschoven. Veertien standen gemeten: in elf steekt geen hard armdeel in het lichaam. Fout: `ST_stoot_links` (hand 40,9 mm in de borst, polsring 30,7 mm in het borststuk), duim in de broek in `ST_ontspannen` (18,1 mm) en `ST_op_de_tenen` (22,2 mm), wartelmoer, huls en slangklem vervormen omdat ze aan meer dan één bot hangen (huls rekt 6,6 keer bij armen omhoog), binnenkant zichtbaar bij armen omhoog (57,6 mm²), voorover draaien (32,0) en uitval (16,0). De bouwer haalde ook een strook weg in het halsgebied bij het rechterarmsgat (x -0,120 tot -0,086, z 1,45 tot 1,513): nakijken bij het samenvoegen met de hals. Niet getest: Unreal, beweging tussen de standen.
- Hoofd op het lichaam (24 dec, `Tools/Blender/lv01/samen_hoofd.py`, uitvoer `samen/hoofd/lichaam_hoofd_v1.blend`): het hoofd met MetaHuman-topologie staat zonder draaiing of schaal op het lichaam (verplaatsing 0, +7, -27 mm). De naad in de hals heeft in rust, in zes hoofdstanden en in de acht `ST_*` een spleet van 0,0 mm; alle 92 randen van de onderrand hebben een tegenrand met dezelfde gewichten. Kleurverschil over de naad van 27,5 naar 5,8 (dE), gelijk aan de variatie van de huid van het lichaam. 1.255 van de 24.049 huidpunten van het hoofd zijn verschoven, allemaal onder z = 1,545 m (grootste 25,6 mm, mediaan 1,9): die vorm staat in `doel_hals.txt` (33.845 regels) en hoort in de volgende rigaanvraag. Kleurkaart van het hoofd lichter gemaakt (lineair 1,40, 1,62, 2,18); de normal map heeft bij de hals een eigen versie. Haar en baard zijn voorlopig die van het oude hoofd. Zichtbaar: touwachtig haar, gezicht lichter en gladder dan de referentie, hemdrand licht gekarteld. Gemaakt op het lichaam zonder de arm uit code: samenvoegen volgt. Niet getest: Unreal, gezichtsuitdrukkingen, of MetaHuman `doel_hals.txt` aanneemt.
- Mondhoeken v4 en Epics huid (24 dec, desktop, verslagen in `Tools/Blender/lv01/metahuman-proef/verslag-tripo-v1-v4-mond.md` en `verslag-tripo-v1-v3-textures.md`): 4.012 punten rond de lippen herverdeeld, rust binnen 0,22 mm gelijk, rek bij mond open met Epics v3-rig van 12,9 naar 5,1 keer (standaardhoofd 3,7), nog 39 vlakken die meer dan 90 graden draaien. Epics huid (type 053) op 4K opgehaald en het personage gebouwd (`/Game/Proef/LV01_huid`, 194 assets, 624 MB; textures volledig geladen 583 MB, op 2K berekend 255 MB: de laptop krijgt hoogstens 2K). Rimpelkaarten bewegen mee. Epics kleur is te roze, onze kleurkaart heeft geschilderde schaduwen. Voorlopig geldt de mengvorm (Epics huid als basis, kleur en vlekken van onze kaart, zonder de geschilderde schaduwen): een keuze van de coördinator op 24 dec, niet van Jonas, dus de drie varianten blijven bewaard. Mond (4.020 punten) en hals (1.255 punten) overlappen niet; gezamenlijk doel in `hoofd/mh_v5_doel/doel_mond_hals.txt`. Om 19:15 stuurde Unreals foutrapportage vanzelf een rapport naar Epic; de startscripts zetten ze sindsdien uit. Niet getest: spelend level, laptop, Epics rig op de nieuwe vorm.
- Mengvorm van de huid en vorm v5 (24 dec, desktop, verslagen `verslag-tripo-v1-v3-textures.md` en `verslag-tripo-v1-v5-mond-hals.md`): `kleur_mengvorm.png` (4096) neemt helderheid en fijne tekening van Epic en kleurtoon en ouderdomsvlekken van onze kaart; opnieuw te maken met `huid_mengkaart.py` (instellingen in het verslag) zodra mond en hals vastliggen en `kleur.png` op die vorm gebakken is. Nog fout: minder warm dan het portret, resten geschilderde schaduw onder de jukbeenderen, voorhoofdsrimpels van Epic in plaats van de lange groeven van het portret. Onze normal map legt die groeven wel goed, maar is te hard en heeft onderaan de hals ribbels van de afgesneden buste. `MHC_tripo_v1_v5` (mond v4 + hals, zonder rig) ligt binnen 0,001 mm van het doel; de halsrand heeft bij de rechterschouder een inham en een knik (2 omgeklapte vlakken, randen 0,10 tot 7,5 keer zo lang) en moet glad voor de rigaanvraag. De editor met venster maakt via de Fab-plugin bij elke start verbinding met Epic; dit werk draait daarom zonder venster en met Fab uit.
- Het hele personage in één blend (24 dec, Opus, `Tools/Blender/lv01/samen_geheel.py` en `hals_glad.py`; `samen_arm.py` en `samen_hoofd.py` aangepast): lichaam, batterij, arm uit code en het hoofd met MetaHuman-topologie staan in `samen/geheel/personage_v1.blend`, met `kaart.npz`, `cijfers.json` en zes panelen. De halsnaad is dicht (0,0 mm) in rust, in zes hoofdstanden en in de acht standen van `lichaam_rig.py`. Harde armdelen en armkabels steken in geen van de 14 standen in het lichaam, en er is geen huid meer te zien voor de leren lap. Vijf standen van de rechterarm zijn aangepast aan de dikkere arm (`STANDEN_R`): de duim zit niet meer in de broek en de hand niet meer in de borst. Wartelmoer, huls en bovenste slangklem hangen star aan het sleutelbeen; de slang rekt bij armen omhoog nog 1,83 keer (was 3,5). De hals heeft een nieuwe, gladde vorm (`doel_hals_v2.txt`, 1.333 punten verschoven, hoogstens 24,5 mm, geen omgeklapte of sterk gedraaide vlakken, randlengtes 0,62 tot 1,74 keer het origineel): de inham en de knik bij de rechterschouder zijn weg. Mond v4 en hals v2 overlappen niet; het doel voor de volgende rig is `hoofd/mh_v6_doel/doel_mond_hals_v2.txt` (5.353 punten anders dan `doel_ogen.txt`). Nog fout: met hangende arm zakt de slang 12,3 mm in het hemd (was 3,3), de nek van de schouderbasis zit 18,7 mm in de huid achter de lap, drie open randen bij de schouder, het hoofd komt in drie standen tot 3,5 mm door de kleren, en een arm recht omhoog raakt met de kooi nog dak en haak (animaties houden de elleboog naar voren). Haar en baard zijn nog die van het oude hoofd. Niet getest: Unreal, de nieuwe hals in MetaHuman of met een rig, beweging tussen de standen, gezichtsuitdrukkingen.
- Hals in beweging en vorm v7 (24 dec, desktop, zonder editor; verslagen `verslag-tripo-v1-v6-hals.md` en `verslag-tripo-v1-v7-hals.md`): met Epics rig van v3 plooit de hals bij hoofd draaien (rechts 65 graden: rek 4,7 keer en 14 omgeklapte vlakken, standaardhoofd 1,6 en 0). In `hoofd/mh_v7_doel/doel_mond_hals_v3.txt` zijn 1.201 halspunten over het oppervlak herverdeeld (hoogstens 5,3 mm, oppervlak binnen 0,27 mm gelijk, onderrand, mond, gezicht, tanden en ogen exact gelijk). De groef onder het rechter sleutelbeen plooit niet meer en bij de halve hoofdstanden klapt niets om; bij volledig links en rechts blijven 25 en 11 omgeklapte vlakken. Met een proefrig op de eigen vorm klapt er in de hals van v7 niets om, wat erop wijst dat de rest uit de rig van v3 komt; zeker is dat pas met een nieuwe rig op v7. De editor is in deze ronde één keer gestart en na 25 s gesloten: `zen.exe` (Epics lokale cache, door de editor zelf gestart) legde een versleutelde verbinding naar buiten, vermoedelijk met Sentry. Dat gebeurde waarschijnlijk bij elke start van die dag, ook zonder venster. Editorstarts wachten op Jonas' antwoord (voorstel: `-NoZenAutoLaunch`).
- De lichtjes (15:13): "de lichtjes van de arm en van de batterij moeten ook customizable zijn". De lamp op de robotschouder en de lichtstrepen op de batterij krijgen dus elk een eigen materiaalvlak met een masker voor het gloeien, los van de texture. Kleur, sterkte en pulseren zijn dan parameters van het materiaal (in Unreal een Material Instance met parameters die C++ of een Blueprint per onderdeel zet), voor arm en batterij apart. Waar het licht in de texture gebakken zit (de arm en de batterij van Tripo), wordt het eruit gehaald en vervangen door het masker. Jonas antwoordde dezelfde minuut op de vraag of de speler ze kiest: "veranderen vanzelf". Geen keuzemenu dus: de spelcode stuurt kleur, sterkte en ritme aan. Waarop ze reageren, is nog open.
- Het haar (15:10): "ik zou ook graag het haar bewegend hebben bij beweging. minimaal maar wel iets". Het haar beweegt dus licht mee, in het spel en in de cutscenes. Voor de spelversie: de haarkaarten in een paar plukken aan bladbotten onder `head`, met een goedkope veer per pluk (geen strengensimulatie, zodat het op de laptop draait). Voor de cutscenes: de strengen met een lichte simulatie. De baard blijft star aan de kaak.

## Open vragen

- [ ] Waarop reageren de lichtjes van arm en batterij? Jonas: ze veranderen vanzelf (24 dec). De aanleidingen zijn nog te kiezen (per upgrade, bij weinig leven, in een combo). De component voor de lichtjes is nog niet gebouwd: dat hoort bij de import in Unreal (taak 10 en verder) en vraagt een build met tests op de laptop of desktop.
- [ ] Extra botten (schort, kabels, zuigers) breiden bij de import het skelet-asset uit. Of dat het gedeelde `SK_Mannequin` raakt of een eigen, compatibel skelet vraagt, is nog niet uitgezocht (zie het verslag van taak 0).
- [ ] De import in Unreal moet `use_t0_as_ref_pose` gebruiken, want Unreal keurt de bind pose uit Blender af. Skinning in beweging is nog niet getest.
- [ ] De knie ligt in de diepte niet centraal in de broekspijp (5,6 cm stof voor, 10,6 cm achter). Te bekijken bij het skinnen.
- [ ] Of de desktop Substance Painter, ZBrush of Marvelous Designer heeft, is niet beantwoord. Het plan rekent er niet op: textures en plooien komen uit Blender.
