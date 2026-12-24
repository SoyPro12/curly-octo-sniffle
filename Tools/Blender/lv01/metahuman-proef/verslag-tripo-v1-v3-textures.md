# Epics huidtextures op 4K op het hoofd van v3

Datum: 24 december 2026. Toestemming van Jonas voor het ophalen: 17:05Z ("Ja, Epics textures op 4K").

## Kort

Epics textures zijn opgehaald, het personage is compleet gebouwd en het staat in het project MHProef. Rimpels, poriën en vlekken zitten in de huid en bewegen mee met het gezicht. Epics kleur is roziger en schoner dan het portret. Onze kleurkaart zit dichter bij het portret, maar bevat geschilderde schaduwen en rimpels die niet samenvallen met die van Epic. De variant met onze normal map wacht op `normal.png` en is met één commando te maken.

Er ging ook iets mis: Unreal heeft vanzelf een foutrapport naar Epic gestuurd. Zie het kopje "Foutrapport naar Epic".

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

## Variant met onze normal map

1. Zet de kaart in `metahuman/tripo_v1/v2/kaarten/normal.png` (16 bit, OpenGL, MetaHuman-UV).
2. Sluit elke Unreal-editor.
3. Voer uit in `scripts/metahuman`: `python huid_normaal.py`

Het script start de editor, importeert de kaart met omgekeerd groen, maakt de beelden met alleen onze normal map en met beide eigen kaarten, sluit de editor en maakt het vergelijkingsblad opnieuw. Het haalt niets op.

Getest: het hele commando met `epic kleur` als varianten, van start tot vergelijkingsblad, in één minuut (na een koude start duurt het tot zes minuten). De import en het omkeren van groen testte ik apart met een kunstmatige 16 bit kaart vol bulten: die komen bol op het hoofd, zoals het hoort. Alleen de echte `normal.png` is nog niet geprobeerd.

Onze normal map komt in dit script in plaats van die van Epic, niet erbovenop. Epics fijne poriën en meebewegende rimpels blijven wel actief.

## Niet getest

* Onze echte `normal.png`, en een mengvorm van beide normal maps.
* Het personage in een spelend level, met lichaamsanimatie, en de snelheid of het geheugen op de laptop.
* De huid onder ander licht dan deze drie lampen.
* Andere standen dan de vier hierboven.
