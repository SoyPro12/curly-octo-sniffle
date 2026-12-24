# Stand hoofd LV01, v3 (ogen en Epics gezichtsrig)

24 december 2026, 17:10. **Gepauzeerd op vraag van Jonas**, die eerst MetaHuman Core Data downloadt. Deel 1 is af. De rig van Epic is er nog niet.

## Af: de nieuwe ogen

`/Game/Proef/MHC_tripo_v1_v3` is een kopie van `MHC_tripo_v1_v2` met `doel_ogen.txt` erin. Bewaard en vers van schijf teruggelezen.

| Afstand tot het doel | Mediaan | 95% | Grootste |
|---|---|---|---|
| Huid | 0,0005 mm | 0,0007 | 0,0009 |
| Tanden | 0,0000 | 0,0000 | 0,0000 |
| Oogbollen (beide) | 0,0005 | 0,0007 | 0,0008 |
| Speeksel, traanheuvel | hoogstens 0,0007 | 0,0014 | 0,0017 |
| Oogrand | 0,04 | 0,11 | 0,16 |
| Oogschil | 0,04 | 0,28 | 0,46 |
| Wimpers | 0,13 | 0,44 | 0,62 |

- Irisafstand 62,0 mm (was 61,0), oogbolmiddens 62,0 mm (was 57,4).
- Kijkrichting: beide ogen recht vooruit, binnen 0,1 graad (was 7 en 11 graden naar buiten).
- De lidrand ligt voor de oogbol: mediaan 0,76 mm (rechts) en 0,64 mm (links). Op de beelden van voren en 30 graden schuin steekt de oogbol nergens door het lid.
- Er liggen per oog 65 huidpunten binnen de oogbol. In v2 waren dat er 92 en 98 met dezelfde telling. Op de beelden is er niets van te zien.
- Oogschil, oogrand en wimpers zijn meegeschoven en liggen even dicht tegen de huid als in v2. Op het controlebeeld vallen de bovenste wimpers deels over de huidplooi boven het oog. Of v2 dat ook had, is niet bekeken.

Beeld: `tussenstappen/controle_ogen.png`. Cijfers: `tussenstappen/meting_deel1.txt`.

## Half: de standen

De negen standen zijn gerenderd en gemeten met de **eigen proefrig**, opnieuw gebouwd op dit hoofd. Dat is een lokale benadering, niet Epics rig, en niet berekend in Unreal. Het is de linkerhelft van de latere vergelijking.

| Stand (proefrig op v3) | Uitkomst |
|---|---|
| Ogen dicht, alleen `eyeBlink` | grootste spleet 0,50 mm (rechts), 0,67 mm (links) |
| Ogen dicht, met `eyeLowerLidUp` | rechts dicht, links 0,28 mm in de hoek |
| Mond open | mondhoeken rekken tot 13,8 keer, 85 vlakken klappen om |
| Glimlach | mondhoeken rekken tot 6,4 keer, 128 vlakken klappen om |
| "Oo" | mondhoeken rekken tot 5,8 keer, 15 vlakken klappen om |
| Rustuitdrukking | oogopening bij de iris 5,5 mm (rechts), 5,2 mm (links) |
| Kijkt naar links | 42 graden (links), 38 graden (rechts) |

Beelden: `tussenstappen/proefrig_*.png`. Cijfers: `tussenstappen/meting_proef_*.txt`.

## Niet gedaan

- Epics rig, `MHC_tripo_v1_v3_Head.dna`, en de controle of de dienst de vorm verschuift.
- De renders met Epics rig, `overzicht.png`, `vergelijk_proefrig_epic.png`, `verslag.md` en de teruggedraaide neutrale OBJ.
- Epics deel van `v3_render.py` is geschreven maar niet getest, ook de blendshapes niet.

## Is de rigaanvraag verstuurd?

Ja, twee keer, en geen van beide leverde een rig op.

1. 16:59, zonder venster, alleen met een bewaarde aanmelding. Die is er niet op deze pc: "Login Failed".
2. 17:06, in de editor met venster. Epics aanmeldpagina is aangevraagd, niemand heeft zich aangemeld, en om 17:09 is de editor gesloten.

Volgens de broncode gaat de vorm van het hoofd al mee in het eerste bericht, nog voor de aanmelding. Epics server heeft dat bericht beide keren zonder geldige aanmelding gekregen. Of Epic er iets van bewaart, is niet bekend. Er loopt nu geen aanvraag meer.

Staat er in de browser nog een pagina van epicgames.com/activate open, dan mag die dicht. De code daarop hoort bij de gesloten editor en levert niets meer op. Die eenmalige code staat ook in `tussenstappen/log_v3_editor.txt`; er staan geen wachtwoorden in.

## Assets en bestanden

- `MHC_tripo_v1_v3.uasset`: bewaard om 16:55, met nieuwe ogen, zonder rig. Daarna niet meer gewijzigd.
- Alle oudere assets zijn ongewijzigd (controlegetallen in `md5_voor.txt` kloppen).
- Scripts in `scripts/metahuman/`: `v3_ue.sh`, `v3_ogen`, `v3_herladen`, `v3_meet1`, `v3_basis`, `v3_leden`, `v3_rig`, `v3_editor`, `v3_editor_start`, `v3_render`.
- Niets gewist, gedownload, gecommit of gepusht. Geen eigen proces draait nog.

## Hervatten

Pas na een ja van Jonas, en als de installatie van Core Data klaar is. Vanuit `LV01-personage\scripts\metahuman`:

1. `python v3_editor_start.py` opent de editor, vraagt meteen de rig aan en opent Epics aanmeldpagina. Jonas meldt zich daar zelf aan. Daarna bewaart het script het personage en schrijft het de DNA. Voortgang: `tussenstappen/uit_v3_rig.txt`.
2. Sluiten: zet het woord `stop` in `tussenstappen/opdracht.txt`.
3. `python v3_render.py epic neutraal ogen_dicht_alleen_blink ogen_dicht mond_open_aa wenkbrauwen_omlaag rustuitdrukking glimlach oo kijkt_links`

`v3_ogen.py` hoeft niet opnieuw en weigert ook als het personage al bestaat.
