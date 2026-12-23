# Proef: level 1-hoofd door MetaHuman Creator (From Custom Mesh)

23 december 2026, desktop, Unreal Engine 5.9. Invoer: `export/hoofd_ronde4_mh_licht.fbx`.

## Uitkomst

**De proef is gelukt: MetaHuman Creator neemt de grote vorm van dit hoofd goed over.** Van voren gezien ligt 84% van het gezicht (zonder oren en hals) binnen 0,5 mm van de invoer en 94% binnen 1 mm. Schedel, haakneus, mond, kin, kaak en ingevallen wangen zijn herkenbaar dezelfde man.

Drie dingen gaan mis:

1. **De oren worden veel te klein:** in profiel ongeveer 4,8 cm hoog in plaats van 6,7 cm.
2. **Alle rimpels en fijne plooien verdwijnen.** Het hoofd oogt daardoor glad en een stuk jonger.
3. **De pezen en holtes in de hals zijn deels opgevuld.**

Gebruik `MHC_LV01_hand_hoofd`. De versie `auto` staat er alleen ter vergelijking: zonder handcorrectie van de tracering krijgt de mond een misvormde pruillip.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `MHC_LV01_hand_hoofd.obj` | Resultaat in Blender-assen (meter, Z omhoog, kijkt langs -Y), valt samen met de invoer. Alleen punten en vlakken, geen UV's |
| `MHC_LV01_hand_hoofd.fbx` | Hetzelfde hoofd, geëxporteerd door Unreal (cm). Nagekeken: 33.845 punten, grootste verschil met de OBJ 0,0001 cm |
| `mh_hand_voor.png`, `mh_hand_profiel_rechts.png` | Beelden, 2000 x 2000, grijs |
| `..._overlay.png` | Invoer half doorzichtig in oranje erover |
| `..._afwijking.png` | Kleurkaart: rood steekt uit, blauw ligt dieper, volle kleur vanaf 3 mm |
| `invoer_*.png` | De invoer in dezelfde beelduitsnede |
| `MHC_LV01_auto_hoofd.obj`, `mh_auto_*` | Vergelijking zonder handcorrectie |

De mesh bevat ook oogbollen, tanden en wimpers als losse delen. Het hoofddeel zelf telt 24.049 punten. De blokjes rond de ogen op de beelden zijn de wimperkaarten, zonder hun doorzichtige textuur.

## Stappen

1. Leeg project `unreal/MHProef` gemaakt met de plugin MetaHuman Creator aan. Het gameproject is niet aangeraakt.
2. FBX geïmporteerd als static mesh: 159.560 punten, 319.116 driehoeken, hoogte 142,2 tot 179,1 cm, gezicht langs +Y. Dat is de richting die MetaHuman verwacht, dus schaal en stand kloppen zonder aanpassing.
3. Gelaatstrekken getraceerd met de tracker van de tool, op een render met het matcap-materiaal van de plugin.
4. De oogleden en mondhoeken van die tracering met de hand bijgewerkt. In de tool is dat het verslepen van punten in "2D View - Facial Tracking".
5. Solve gedraaid en het hoofd geëxporteerd.
6. Beelden gemaakt en nagemeten tegen het invoerhoofd.

Het venster van de tool is niet gebruikt. Alles loopt via de Python-functies van `MetaHumanCharacterEditorSubsystem`, met dezelfde parameters als de knop Auto Solve in de modus "Head And Body" met alleen het Head Mesh-slot gevuld: `HEAD_ONLY`, `auto_solve = True`, pijplijn `head_only`, verder standaardwaarden.

## Tracering

| Variant | Camera en materiaal | Wat er gebeurde |
|---|---|---|
| `auto` | Inkadering van Auto Solve (35 graden), donkere matcap | Ogen redelijk, maar de mond wordt als open gezien |
| `licht` | Hele hoofd in beeld, lichte matcap | Lippen goed in het midden, mondhoeken scheef, ogen als gesloten gezien (er is geen iris) |
| `hand` | `licht`, met oogleden en mondhoeken met de hand bijgewerkt | Curves liggen op de oogleden, lippen en neusplooien |

Zie `tussenstappen/tracering_*_curves.png`.

## Wat blijft en wat verloren gaat

Afstand van de invoer tot het MetaHuman-oppervlak, in mm, op 40.000 punten. De zones zijn hoogtebanden die ik zelf heb gekozen, dus lees de cijfers als orde van grootte.

| Zone | Mediaan | 95% | Oordeel |
|---|---|---|---|
| Schedel | 0,07 | 0,28 | Vrijwel exact |
| Voorhoofd | 0,23 | 1,05 | Vorm goed, rimpels weg |
| Wenkbrauwboog | 0,32 | zie noot | Vorm en zware rand goed, de twee diepe fronsgroeven zijn weg |
| Oogleden | 0,90 | zie noot | Matig: de overhangende huidplooi aan de buitenkant is weg, het oog staat ronder en iets opener |
| Wallen | 0,28 | 0,95 | De holte blijft als zachte schaduw, de zakjes en plooien zijn weg |
| Neus | 0,26 | 1,60 | Zeer goed, ook de haak in profiel |
| Lippen | 0,37 | 0,92 | Goed: dun en met hangende hoeken, maar de bovenlip is vlakker |
| Kin | 0,27 | 6,81 | Voorkant goed, de uitschieters zitten eronder, bij de overgang naar de hals |
| Kaaklijn | 0,39 | 1,93 | Goed, de losse huid langs de rand is gladgetrokken |
| Wangen en plooien | 0,38 | 1,78 | Ingevallen wangen blijven, de neus-lippenplooi is tot 3 mm of meer opgevuld |
| Oren | 4,78 | 13,11 | Fout: te klein en andere binnenvorm |
| Hals | 0,63 | 21,37 | Omtrek goed, de diepe holtes naast het strottenhoofd zijn dichtgetrokken |

Noot: het invoerhoofd heeft open oogkassen zonder oogbollen, MetaHuman heeft daar wel oogbollen. Punten binnenin de oogkas geven bij wenkbrauwboog en oogleden uitschieters van 14 mm die niets over de vorm zeggen. Alleen op het zichtbare oppervlak gemeten zit 95% van de wenkbrauwboog binnen 1,3 mm.

Zonder handcorrectie (`auto`) zijn de cijfers bijna gelijk (lippen 95%: 1,46 in plaats van 0,92 mm), terwijl de mond er duidelijk verkeerd uitziet. Vertrouw dus niet alleen op de afstand, kijk ook naar het beeld.

## Problemen onderweg

- **Geheugen.** De pc heeft 16 GB RAM en was al bijna vol. De eerste solve, in de gewone editor, liet de editor crashen ("Het wisselbestand is te klein", log in `tussenstappen/log_poging1_geheugencrash.txt`). Als commandlet past het wel (piek 7,3 GB).
- **Export zonder interface.** Als commandlet (Unreal zonder interface) slaagt de solve, maar `export_geometry` crasht, omdat die een melding op het scherm wil tonen. De editor met `-nullrhi` crashte al bij het opstarten. Oplossing: de mesh rechtstreeks vanuit Python uitlezen en wegschrijven.
- **Foute FBX van `auto`.** De FBX-export van de vergelijkingsversie bevatte een ander hoofd dan de solve. Hij staat als `FOUT_auto_niet_gebruiken.fbx` in `tussenstappen`. De OBJ en de beelden van `auto` kloppen wel. In het proefproject kan ook `MHC_LV01_auto_Head` dus fout zijn.
- **Ontbrekende data.** De plugin meldt "MetaHuman Optional Content folder not found". Zonder die data kun je geen huidtextures maken. Voor deze vormproef is ze niet nodig en ik heb niets gedownload.

## Tijd

Ongeveer 65 minuten in totaal. De solve zelf duurt 1 tot 2 minuten. De rest ging naar de eerste start van de editor (ruim 14 minuten) en naar de crashes.

## Niet gedaan

- `hoofd_ronde4_mh_vol.fbx` niet geprobeerd. Het detail gaat verloren omdat het MetaHuman-hoofd maar 24.049 punten heeft, dus ik verwacht geen winst van een fijnere invoer.
- "Refine Vertices" als aparte stap is niet via Python bereikbaar en dus niet getest.
- Geen huid, rig of animatie getest. Bewegen met dit hoofd is dus nog niet bewezen.

## Advies

Bruikbaar als basis, met twee vervolgstappen (nog niet getest):

1. De rimpels van het invoerhoofd in een normal map bakken (een textuur die reliëf nabootst) en op het MetaHuman-hoofd leggen.
2. De oren met de hand groter maken, of ze als los onderdeel van het invoerhoofd overnemen.

