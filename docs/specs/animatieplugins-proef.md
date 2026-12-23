# Proef: drie animatieplugins uit Fab op UE 5.9

Jonas vroeg op 23 dec 2026 om drie plugins uit Fab toe te voegen en ze los van de game te testen: [Cascadeur LiveLink](https://www.fab.com/listings/0a9ede1f-a442-49b8-9e29-fddc6992c803), [AnimGen Example](https://www.fab.com/listings/df37eb46-09bf-4604-9307-cdc39c769790) en [Root Motion Normalizer](https://www.fab.com/listings/aa6bc0ee-f7b1-4d94-9520-7c7bed1b9305). De vraag was vooral of ze op UE 5.9 werken.

> Stand op 23 dec 2026: geen van de drie is vandaag op 5.9 te installeren. Jonas wacht voorlopig met Cascadeur: geen UE 5.8 voor de LiveLink-plugin en nu geen betaald plan. Root Motion Normalizer is in België niet beschikbaar en valt af. Wat de plugins moesten opleveren, is wel getest met wat er al is: de AnimGen-plugin van de engine, de IK Retargeter, Blender en FBX.

## Kort

| Plugin | Werkt het op 5.9? | Wat levert het op voor deze game? | Advies |
|---|---|---|---|
| Cascadeur LiveLink | Nee. Fab heeft builds voor 5.5 tot 5.8, en Cascadeur schrijft zelf dat de plugin alleen met 5.5 tot 5.8 werkt | Een aanval of de gebroken gang in Cascadeur bijwerken en het resultaat meteen in Unreal zien. Het vraagt het betaalde Indie-plan van Cascadeur; het gratis plan heeft geen Live Link en exporteert ook geen FBX | Wachten op de 5.9-build (beslist door Jonas). Eerst beslissen of Cascadeur Indie het geld waard is, want zonder dat plan komt er niets uit Cascadeur in Unreal |
| AnimGen Example | Nee. Het is een code-plugin met alleen een build voor 5.8, en Fab weigert die in een 5.9-editor. De AnimGen-plugin zelf zit wel in 5.9 en werkt | Een voorbeeld van een personage dat zijn houding per frame uit een neuraal netwerk haalt en in veel stijlen wandelt. Dat past bij een gang per robotniveau. Gevechten zitten er niet in | Het voorbeeld bekijken zodra Epic een 5.9-build uitbrengt. Zelf trainen heeft pas zin met veel meer loopanimaties dan we nu hebben, en dan op de desktop |
| Root Motion Normalizer | Niet te zeggen: het staat alleen voor 5.8 op Fab en is in België niet te krijgen | Animaties zonder root-bot (Mixamo) echte root motion geven | Niet nodig. De IK Retargeter van 5.9 en een Blender-script doen hetzelfde, allebei gemeten |

## Fab en UE 5.9

Nagekeken met de FabToolset in een open 5.9-editor, aangemeld met Jonas' account.

- AnimGen Example staat in Jonas' bibliotheek (toegevoegd op 23 dec 2026), maar Fab meldt dat het niet te installeren is: de code-plugin heeft geen build voor 5.9, en een build voor een oudere engine laadt niet. Een poging om de 5.8-build te installeren, weigert de toolset met dezelfde reden. Die weigering is niet omzeild.
- Cascadeur LiveLink staat niet in de bibliotheek. De listing noemt 5.5 tot 5.8, zonder installatieoptie voor 5.9. De [handleiding van Cascadeur](https://cascadeur.com/help/category/268) zegt hetzelfde: alleen 5.5 tot 5.8, met Cascadeur 2026.1 of nieuwer. Cascadeur zelf levert de plugin niet mee; hij komt alleen van Fab.
- Root Motion Normalizer staat niet in de bibliotheek. Jonas krijgt op Fab de melding dat het product in zijn regio niet beschikbaar is.

Een plugin voor 5.8 naar 5.9 omzetten kan alleen met zijn broncode, en die krijg je pas na installatie in een 5.8-engine. UE 5.8 staat niet op de desktop en vraagt tientallen GB. Jonas heeft beslist dat niet te doen.

## AnimGen, de plugin in de engine

AnimGen is iets anders dan Guided Animation (Kimodo), dat al in het project zit. Kimodo maakt in de editor een animatie die je daarna als gewone Anim Sequence afspeelt. AnimGen traint een netwerk op een verzameling animaties, en dat netwerk bepaalt tijdens het spelen elk frame de houding van het personage, gestuurd door een doel zoals een snelheid of een pad. Het voorbeeld op Fab laat daarmee één personage in veel stijlen wandelen.

De plugin (`Experimental/Animation/AnimGen`, experimenteel) is aangezet in het testproject en getest op de desktop:

- De editor start en de plugin laadt. `PythonMLPackages` installeert bij de eerste start PyTorch en de andere pakketten in `Intermediate/PipInstall` van het project. Dat duurde hier tweeënhalve minuut, omdat pip de pakketten nog in zijn cache had van het Game-project.
- Alles is vanuit Python te sturen: 48 klassen met AnimGen in de naam, en de trainers hebben `start_training`, `get_iteration`, `get_training_loss` en `is_valid`.
- Een Animation Database met de 26 animaties van de mannequin uit de template (wandelen, joggen, stilstaan, springen, aanvallen): 1414 frames op 30 beelden per seconde, samen 46 seconden.
- Een auto-encoder getraind op die database: 3000 stappen in ongeveer 25 seconden, daarna geldig.
- Een controller met het gedrag Velocity Follow: 4000 trainingsstappen in 70 seconden (verlies van 1,35 naar 0,15) en 2000 distillatiestappen in bijna 5 minuten, daarna geldig. De trainer draait als apart proces en gebruikte ongeveer 3 GB videogeheugen bovenop de editor.

De keten werkt dus op 5.9. Of het resultaat bruikbaar is, zegt deze proef niet: de standaardinstellingen zijn 500.000 trainingsstappen en 200.000 distillatiestappen. Met de snelheid van deze proef (ongeveer 57 en 7 stappen per seconde) kom je op ruwweg 2,5 uur en 8 uur op de RTX 3090; dat is een schatting, geen meting. En 46 seconden animatie is te weinig om stijlen uit te leren.

## Root motion zonder de plugin

Root Motion Normalizer zet de voorwaartse beweging van het bekken over naar een root-bot, voor animaties die zonder root-bot geleverd worden. Getest met twee clips van de mannequin waar het root-bot eerst uit weggehaald is, zodat het juiste antwoord bekend was: de openingsaanval `AS_Attack_Opener_01` (bekken 544,3 cm vooruit) en `MF_Unarmed_Walk_Fwd` (450 cm).

| Weg | Root na afloop, aanval | Root na afloop, wandelen | Afwijking van de houding |
|---|---|---|---|
| Blender-script: root terugzetten onder het bekken | 544,3 cm | 450,0 cm | 0,002 cm (aanval) |
| IK Retargeter van 5.9, automatisch opgezet, standaardinstellingen | 525,2 cm, root 89 graden gedraaid | 450,0 cm, root 7 graden gedraaid | tot 5,7 cm |
| IK Retargeter, met Rotate With Pelvis en Maintain Offset From Pelvis uit | 544,3 cm | 450,0 cm | tot 4,7 cm |

Wat dit zegt:

- De engine kan het zelf. De op Root Motion in de IK Retargeter heeft de instelling Generate From Target Pelvis met Snap To Ground. Sinds 5.9 zet `IKRetargetBatchOperation.auto_generate_retarget_assets` (experimenteel) de IK Rigs en de retargeter in één aanroep op, en die kiest deze instelling vanzelf als de bron geen root-bot heeft.
- De standaardinstellingen zijn fout voor een aanval. De root draait mee met de heupen en zwaait onder een voorovergebogen lichaam tot 80 cm weg. Zet Rotate With Pelvis en Maintain Offset From Pelvis uit: dan staat de root recht, op de grond, onder het bekken.
- Blender is nauwkeuriger. Het script verandert de houding niet. De retargeter rekent de hele houding om naar een ander skelet en wijkt daardoor een paar centimeter af.
- De verdeling die de animator koos, is niet terug te halen. In de echte openingsaanval gaat de root 500 cm vooruit en buigt het lichaam nog 44 cm verder. Beide wegen leggen alle 544 cm in de root.
- Zet na afloop Enable Root Motion aan op de animatie; dat staat uit.

Twee valkuilen bij het inlezen in 5.9:

1. Lees het personage apart in, in ruststand, en zet de animaties daarna op dat skelet. Uit een FBX met animatie nam 5.9 het eerste beeld van de animatie als ruststand (bekken op 81,5 cm in plaats van 98,7), en de retargeter gaf dan 641 cm in plaats van 544.
2. Een clip die langs Blender gaat, krijgt er aan het einde één beeld bij (46 in plaats van 45). Knip dat weg bij een animatie die in een lus speelt.

## Animatie via FBX

Zonder LiveLink komt een animatie uit Cascadeur als FBX in Unreal. Cascadeur zelf kon niet meedoen (zie hieronder), dus Blender stond model voor een ander programma: een animatie uit Unreal exporteren, in Blender inlezen, opnieuw exporteren en in 5.9 op `SK_Mannequin` zetten.

- De openingsaanval komt terug met hoogstens 0,002 cm verschil per bot, geen verschil in draaiing, en dezelfde root motion (500 cm).
- De wandelclip verschilt 0,001 cm van wat Unreal zelf exporteerde. Tegenover de animatie in het project is het 3,3 cm aan de hand, maar dat verschil zit al in de export van Unreal, vermoedelijk omdat die clip door Manny en Quinn gedeeld wordt en de export de verhoudingen van het voorbeeldpersonage meeneemt.
- Blender leest het root-bot van Unreal als het armature-object, en Unreal maakt er bij het inlezen weer een root-bot van als dat object `root` heet.

Het inlezen in 5.9 werkt dus. Of een bestand uit Cascadeur zich net zo gedraagt, is niet getest.

## Cascadeur

- Cascadeur 2026.3.2 staat op de desktop (`D:\Programma's\Cascadeur`), met voorbeeldscènes voor Manny en Quinn. Het is op dit account nog nooit gestart: aanmelden en de licentie aanvaarden doet Jonas zelf.
- De [plannen](https://cascadeur.com/plans), gelezen op 23 dec 2026:

| Plan | Prijs | Export | Live Link met Unreal | Commercieel gebruik |
|---|---|---|---|---|
| Free | gratis | alleen `.casc` | nee | nee |
| Indie | 19 dollar per maand, of 8 per maand bij jaarbetaling (kerstactie: 6) | FBX, DAE, USD, glTF | ja | ja, tot 100.000 dollar omzet per jaar |
| Pro | 49 dollar per maand, of 33 per maand bij jaarbetaling (kerstactie: 20) | zoals Indie | ja | ja, zonder grens |

- Met het gratis plan komt er dus niets uit Cascadeur in Unreal, met of zonder plugin. Retargeten tussen verschillende skeletten zit pas in Pro; voor Manny is dat niet nodig, want Cascadeur heeft een scène met het UE5-skelet.
- Elk plan heeft Kimodo ingebouwd (tekst naar beweging, met credits) en een MCP-koppeling voor een AI-agent. Kimodo hebben we al in Unreal; de MCP-koppeling is niet bekeken.

## Wat niet getest is

- De drie plugins zelf. Geen ervan is op 5.9 geïnstalleerd.
- Hoe een AnimGen-personage beweegt, wat het tijdens het spelen kost en of het op de laptop draait. Er is alleen getraind, niet gespeeld.
- Een FBX die echt uit Cascadeur komt, en Live Link.
- Een echte Mixamo-animatie. De clips zonder root-bot zijn gemaakt uit animaties van de mannequin; bij Mixamo komt het omzetten naar het skelet van Manny er nog bij, en dat doet dezelfde retargeter.

## Testproject en scripts

Alles staat buiten de game, in `C:\Users\Gebruiker\Claude projects\animatie-plugins-proef` op de desktop: een leeg C++-project op UE 5.9 met de mannequin en zijn animaties, gekopieerd uit het Game-project. Het Game-project is niet aangeraakt.

- `Tools/rootmotion/b2_blender.py` maakt in Blender zonder venster de drie varianten van een clip: heen en terug, zonder root, en met de root teruggezet. `b2_meshonly.py` schrijft het personage in ruststand weg.
- `Tools/rootmotion/b6b_retarget.py` en `b10_variant.py` zetten de retargeter op en draaien de batch; `b4_measure.py` en `b7_measure_engine.py` meten.
- `Tools/animgen/` bevat de scripts voor de database, de auto-encoder en de controller.
- De map is bijna 9 GB groot, vooral door PyTorch in `Intermediate/PipInstall` en de tussenbestanden van de build. Ze mag weg als de proef niet herhaald wordt.

## Open

- Neemt Jonas Cascadeur Indie? Zonder dat plan heeft de LiveLink-plugin geen zin. Jonas wacht er voorlopig mee (23 dec 2026).
- Opnieuw kijken zodra Fab een 5.9-build heeft van Cascadeur LiveLink of AnimGen Example.
- Als Mixamo-achtige packs in beeld komen: het Blender-script of de retargeter uit deze proef naar `Tools/` van het Game-project halen.
