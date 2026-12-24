# Epics huidtextures op 4K op het hoofd van v3

Datum: 24 december 2026. Toestemming van Jonas voor het ophalen: 17:05Z ("Ja, Epics textures op 4K").

## Kort

Epics textures zijn opgehaald, het personage is compleet gebouwd en het staat in het project MHProef. Rimpels, poriën en vlekken zitten in de huid en bewegen mee met het gezicht. Epics kleur is roziger en schoner dan het portret. Onze kleurkaart zit dichter bij het portret, maar bevat geschilderde schaduwen en rimpels die niet samenvallen met die van Epic. De variant met onze normal map en de mengvorm (Epics huid met onze kleur) staan hieronder. De mengvorm lijkt van de drie met Epics normal het meest op het portret.

Er ging ook iets mis: Unreal heeft vanzelf een foutrapport naar Epic gestuurd, en de editor met venster zoekt bij elke start contact met Epic. Zie "Foutrapport naar Epic" en "Verbindingen van de editor".

## Werkwijze

Ik werkte op een kopie: `/Game/Proef/MHC_tripo_v1_v3_huid`. De versie met Epics rig, `MHC_tripo_v1_v3`, is niet aangeraakt. De controlesom van alle elf oudere assets is na afloop gelijk aan ervoor. Er is geen nieuwe rig aangevraagd.

## Huidinstellingen

| Instelling | Waarde |
|---|---|
| Gezichtstype | 053 (rimpels hoog, vlekken hoog, stoppels laag) |
| Huidtint U en V | 0,60 en 0,33 |
| Ruwheid | 1,05 |
| Sproeten als ouderdomsvlekken | Type2, dichtheid 0,45, sterkte 0,35, verzadiging 0,55, toonverschuiving 0,60 |
| Ogen | bruin: iris U 0,90, V 0,10, tweede kleur V 0,18 |

Van Epics 153 gezichtstypes hebben er 23 het kenmerk "rimpels hoog". Die heb ik alle 23 op ons hoofd bekeken. Type 053 heeft de diepste groeven in voorhoofd en wangen. De tweede keus is 050, met sterkere halspezen maar minder voorhoofdsrimpels. Zie `textures/huid_keuze.png`. Dat blad is gemaakt met de voorvertoning op 1K en nog met de standaard oogkleur. Een ander type kiezen betekent opnieuw ophalen; tint, sproeten en ogen niet.

## Ophalen

| Deel | Kaarten | Maat | Tijd |
|---|---|---|---|
| Gezicht | 9: kleur, normal, cavity, 3 kleurkaarten en 3 rimpelkaarten voor beweging | 4096 | 57 s |
| Lichaam | 11 | 2048, de laagste keuze | 32 s |

De bewaarde aanmelding werkte nog; er is niets ingevuld. Ik heb op schijf gemeten, niet op het netwerk: het asset groeide van 51 naar 254 MB, dus ongeveer 202 MB. Het staat in `unreal/MHProef/Content/Proef/MHC_tripo_v1_v3_huid.uasset`. Unreal houdt daarnaast een eigen cache bij, die heb ik niet gemeten.

## Bouw (assembly, cinematic)

Gelukt in ongeveer 6,5 minuten. Unreal meldt "MetaHuman Character assembly succeeded". Python gaf aan het eind wel een fout, over een verbinding in het gedeelde Control Rig `CR_MetaHuman_HeadMovement_IK_Proc` (hoofdbeweging). Dat bestand is bewaard, maar ik heb niet getest of het goed werkt.

Resultaat: 194 assets, 624 MB, in `/Game/Proef/LV01_huid`. Het personage is `LV01/BP_LV01`.

| Onderdeel | Maat |
|---|---|
| Gezichtsmesh en DNA (de rig) | 122 MB en 56 MB op schijf |
| Lichaamsmesh en DNA | 12 MB en 5 MB op schijf |
| Gezicht: normal en ruwheid (T_Head_N, T_Head_SRMF) | 8192 |
| Gezicht: kleur (T_Head_BC) | 2048 |
| Gezicht: rimpelkaarten en kleurkaarten voor beweging | 1024 en 512 |
| Lichaam: kleur, normal en ruwheid | 4096, 8192 en 8192 |

Let op: Unreal bakt met de standaardinstelling de gezichtskleur terug naar 2048, ook al is de bron 4096. De normal wordt juist groter gemaakt dan de bron. Dat is per kaart in te stellen bij een volgende bouw. Het huidmateriaal is `MI_Face_Skin_Baked_LOD0`, op basis van Epics `M_skin_unified_baked`.

## Rimpels die meebewegen

Ze werken. Ik nam dezelfde glimlach met de rimpelkaarten aan en uit: met de kaarten aan verschijnen er extra kraaienpootjes naast het oog. Bij de rustuitdrukking is het verschil nauwelijks te zien. Zie `textures/tussenstappen/_rimpel.png`.

## Wat de beelden tonen

`textures/huid_epic_naast_eigen.png` toont beide varianten in vier standen, van voren en driekwart, naast het portret. De losse beelden staan in `textures/beelden`.

* **Epics huid:** geloofwaardige poriën, glans, vlekken en diepe groeven. De kleur is roziger en de lippen zijn te roze voor deze man.
* **Onze kleurkaart met Epics rimpels:** warmer en doorleefder, dichter bij het portret. Van dichtbij lijkt de huid wat geschilderd. De geschilderde voorhoofdsrimpels en die van Epic liggen niet op dezelfde plek, dus je ziet dubbele lijnen. De ingebakken schaduwen draaien niet mee met het licht.
* **Beide:** in de oren zitten kleine lichte vlekjes, oorzaak niet onderzocht. Haar, wenkbrauwen, baard en stoppels ontbreken nog.

De beelden zijn gemaakt met de gebouwde gezichts- en lichaamsmesh en hun eigen materialen. De Blueprint `BP_LV01` heb ik alleen neutraal gefotografeerd. Die werkt, maar koos in de editor vanzelf een grovere versie van het hoofd.

## Geheugen, met de laptop (4 GB) als ondergrens

Uitgerekend uit wat Unreal zelf per kaart opgeeft, als alles volledig geladen is:

| Kaarten | Zoals gebouwd | Hoogstens 4096 | Hoogstens 2048 |
|---|---|---|---|
| Alleen gezicht | 218 MB | 90 MB | 58 MB |
| Gezicht, lichaam en gedeelde kaarten | 583 MB | 327 MB | 255 MB |

De twee rechterkolommen zijn berekend, niet gebouwd. Zoals gebouwd vraagt één personage al ongeveer 14 procent van 4 GB, zonder mesh, haar of omgeving. Voor de laptop raad ik hoogstens 2048 aan. Het meeste winst zit in de vier kaarten van 8192: samen 341 MB.

## Foutrapport naar Epic

Om 19:15:26 stuurde Unreals ingebouwde foutrapportage vanzelf een rapport naar Epic. Dat viel buiten de afspraken. De aanleiding was een interne waarschuwing (geen crash) toen ik het venster op realtime wilde zetten.

* **Inhoud:** de foutmelding, een geheugendump van 1,4 MB, het editorlogboek en gegevens over de computer. In het logboek stonden mapnamen, met de Windows-gebruikersnaam, en de weergavenaam van de Epic-login. Er zaten geen textures of modellen als bestand bij. Wat er precies in de geheugendump staat, kan ik niet uitlezen.
* **Kopie:** `unreal/MHProef/Saved/Crashes/UECC-Windows-1AB6867544672C14C3C9AF8B47D19234_0000`.
* **Daarna:** mijn startscript zet foutrapporten en gebruiksgegevens uit, alleen voor de editor die het zelf start, en controleert dat bij het opstarten. In de instellingen van Unreal zelf staat de rapportage nog aan.

## Verbindingen van de editor

Tijdens het maken van de mengvorm bleek dat de editor met venster ook zonder foutrapporten contact zoekt met Epic. Ik heb hem toen gesloten en alle logboeken van vandaag die er nog zijn nagekeken.

| Start | Aantal logboeken | Wat het logboek toont |
|---|---|---|
| Met venster (v3, textures, taak normal map) | 9, van 8 starts | bij elke start: 2 of meer geslaagde configuratieverzoeken en 1 of 2 keer "Start Session" van de statistieken van Epics online dienst (EOS) |
| Met venster, waarvan aangemeld bij Epic | 2 | daarnaast 3 en 13 controles van de aanmelding |
| Zonder venster (commandlet: v2, v3, v4 en v5) | 11 | geen enkel verzoek |

* **Oorzaak:** de Fab-plugin (Epics winkel, standaard aan) maakt bij het opstarten verbinding met EOS. In de broncode staat dat dit bij een commandlet wordt overgeslagen. In vier logboeken staat ook een verbindingstest naar `google.com/generate_204`; die komt van het startscherm van de editor.
* **Wat de dienst lokaal logt:** projectnaam MHProef, Windows-versie, Unreal-versie en vaste nummers van de Fab-app.
* **Wat ik niet kan zien:** wat er precies verstuurd is. De verbindingen zijn versleuteld. Ik vond geen spoor dat modellen of textures verstuurd zijn.
* **De instellingen voor foutrapporten en gebruiksgegevens houden dit niet tegen.** Mijn eerdere controle keek daar alleen naar.

**Waarmee er niets naar buiten ging.** De beelden van de mengvorm, en de halsbeelden van alle varianten, zijn zonder venster gerenderd: een commandlet met `-AllowCommandletRendering -RenderOffscreen`, met de Fab-plugin uit voor alleen die start (`-DisablePlugins=Fab`). Het `.uproject` en de engine-instellingen zijn niet gewijzigd. Tijdens beide runs keek een script om de paar seconden naar het logboek en naar de open verbindingen van Unreal: 197 en 267 controles, geen verbinding naar buiten gezien, en geen nieuw foutrapport op schijf. Een verbinding die korter duurt dan de tijd tussen twee controles kan ik zo missen. Starten gaat met `python stil_start.py <script.py>`; de uitslag staat in `textures/tussenstappen/verbindingen.txt`. De beelden zonder venster zijn gemiddeld 1 tot 2,5 van de 255 stappen donkerder dan die met venster (gemeten op 20 beeldparen). In het blad van de mengvorm komen Epics huid en onze kleurkaart uit de editor met venster, de mengvorm uit de stille start.

## Variant met onze normal map

`normal.png` is samengevoegd uit de drie delen; de sha256 klopt (`0cf10b34...f0a7ec`). Het blad is `textures/huid_drie_varianten.png`: portret, Epics huid, onze kleurkaart met Epics normal, en onze kleurkaart met onze normal map, met uitvergrotingen. Onze normal map komt in plaats van die van Epic. Epics meebewegende rimpels blijven aan.

**Wat hij toevoegt**
* Voorhoofd en neusbrug: de geschilderde groeven en het reliëf vallen nu samen. De dubbele lijnen en de verticale schraapsporen die je met Epics normal ziet, zijn daar weg. Dit is de grootste winst.
* De rimpels volgen het portret: vier doorlopende voorhoofdsgroeven in plaats van Epics ruitpatroon.

**Wat hij slechter maakt**
* Groeven worden zwaar en soms te hard: donker geschilderd en ook nog diep. In de diepste voorhoofdsgroeven loopt een dun licht lijntje.
* Bij de wang en neus is het verschil klein, en de huid glanst daar wat meer als klei. Epics poriën in de normal vallen weg.
* De geschilderde schaduwen in wangen, ooghoeken en onder de kin blijven: die zitten in de kleurkaart.
* Onder aan de hals is een restant van de afgesneden buste te zien: boven zijn rechter sleutelbeen loopt een stapel kleine ribbels, met daaronder twee harde horizontale groeven, en iets hoger zit een putje met een harde rand. In de versie met Epics normal zijn die er niet. Zie `textures/huid_hals.png`. Voor gebruik moet dat stuk van de normal map glad gemaakt worden.
* Ruis: op de wang naast de neus geeft onze normal map fijne kronkellijntjes die er met Epics normal niet zijn. Van dichtbij is dat te zien, op normale afstand nauwelijks.

Opnieuw maken: `python huid_normaal.py` in `scripts/metahuman`. Let op: dat start de editor met venster, dus met de verbindingen hierboven.

## Mengvorm: Epics huid met onze kleur

Blad: `textures/huid_mengvorm.png` (portret, Epics huid, onze kleurkaart, mengvorm, met uitvergrotingen). Hals: `textures/huid_hals.png`. Kaart: `textures/kleur_mengvorm.png` (4096, 8 bit). In Unreal: `T_mengvorm_kleur` en `MI_huid_mengvorm` in `/Game/Proef/LV01_huid_eigen`. `LV01_huid` is niet aangeraakt.

**Hoe hij gemaakt is.** De helderheid komt van Epic, dus ook de poriën en fijne lijnen. De kleurtoon komt van onze kaart, met de kleur van schaduwen er grotendeels uit gerekend. Daarbovenop komen onze ouderdomsvlekken, alleen buiten groeven en lijnen. Normal, glans, cavity en de meebewegende rimpels zijn helemaal van Epic.

**Verbeterrondes**
1. Eerste versie op het hoofd: lippen niet meer roze, geen dubbele rimpels, maar bleker en minder warm dan het portret.
2. Warmere huidtint, meer verschil tussen kleurvlekken, sterkere ouderdomsvlekken, neus en oren iets roder. Gevolg: iets te oranje, en de vlekken werden grijsblauw.
3. Tint iets teruggenomen, vlekken bruin gemaakt en iets zwakker. Dit is de eindversie.

**Hoe dicht bij het portret.** Van de drie varianten met Epics normal lijkt deze er het meest op, op het oog. Gemeten kleur in het gerenderde beeld (ln rood/groen en ln blauw/groen; verder van nul is warmer):

| Plek | Portret | Epic | Onze kleurkaart | Mengvorm |
|---|---|---|---|---|
| Voorhoofd | 0,67 / -0,52 | 0,61 / -0,33 | 0,36 / -0,34 | 0,53 / -0,42 |
| Neus | 0,93 / -0,73 | 0,57 / -0,40 | 0,47 / -0,37 | 0,66 / -0,46 |
| Wang | 0,79 / -0,81 | 0,55 / -0,26 | 0,46 / -0,38 | 0,54 / -0,36 |
| Hals | 0,78 / -0,74 | 0,66 / -0,58 | 0,68 / -0,65 | 0,71 / -0,67 |

Dit is een grove vergelijking: het portret heeft ander, warmer en donkerder licht, en de meetplekken zijn met de hand gekozen. De mengvorm blijft op alle plekken minder warm dan het portret. Epic is op voorhoofd en wang even rood of roder; de winst zit daar in minder blauw, dus minder roze.

**Wat nog niet goed is**
* De voorhoofdsrimpels zijn die van Epic (ruitpatroon), niet de vier lange groeven van het portret. Dubbele rimpels zag ik niet meer.
* Op de wangen, onder de jukbeenderen, zijn nog donkere vlekken te zien: resten van onze geschilderde schaduw.
* De neus is wat egaler en oranjer dan de rest.
* De lippen zijn huidkleurig en niet meer roze.
* Hals en gezicht sluiten op elkaar aan. De onderrand is bruiner dan de borst van Epics standaardlichaam, want de lichaamskleur is niet aangepast. De grijze banden op de schouders zijn het hemd dat Epic op het hoofdmodel schildert; die heb ik zo gelaten.
* In de oren zitten kleine lichte glimplekjes, in alle varianten.
* Epics gezichtskleur komt uit de gebakken kaart van 2048, vergroot naar 4096. De 4K-bron heb ik niet uitgelezen, dus de kleur is iets minder scherp dan mogelijk.

**Opnieuw maken** zodra mond en hals vastliggen: `python huid_mengkaart.py` in `scripts/metahuman` (ongeveer een halve minuut, zonder Unreal). De kaart hoort bij de vorm van v3 en onze `v2/kleur.png`; voor v5 moet eerst `kleur.png` opnieuw op die vorm gebakken worden. Instellingen van de eindversie: `kleur_sigma=14, vlek=(3,45), vlek_sterkte=1.4, vlek_drempel=.6, vlek_max=11, vlek_bruin=(.22,-.35), groot=(45,260), groot_sterkte=.4, epic_laag=.5, epic_kleur=.35, schaduwkleur=.85, kleurcontrast=1.25, doelkleur=(.98,-.93), rood=.05, groef=(.12,.30), lijn=(.62,.85), lip_L=0, L_schuif=0, mond_epic=.15`. De kaarten van ronde 1 tot 3 staan in `textures/tussenstappen`.

## Niet getest

* Een mengvorm van beide normal maps.
* De mengvorm op v4 of v5: alle huidbeelden zijn van v3.
* De mengvorm met baard en haar, zoals in het portret.
* Het personage in een spelend level, met lichaamsanimatie, en de snelheid of het geheugen op de laptop.
* De huid onder ander licht dan deze drie lampen.
* Andere standen dan de vier hierboven.
