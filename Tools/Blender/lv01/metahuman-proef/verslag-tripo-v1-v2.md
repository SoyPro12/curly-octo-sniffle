# Proef: het afgewerkte hoofd (v2) terug in MetaHuman

24 december 2026, desktop, Unreal Engine 5.9, project `unreal/MHProef`. Invoer: `MHC_tripo_v1_huid_v2.obj`.

## Uitkomst

1. **De terugweg werkt.** Het personage `MHC_tripo_v1_v2` draagt de afgewerkte vorm. Van schijf teruggelezen ligt elk van de 24.049 huidpunten binnen 0,001 mm van de OBJ, na terugdraaien van één starre verplaatsing (zie stap 2).
2. **De officiële gezichtsrig is niet gebouwd.** Die komt van een onlinedienst van Epic en vraagt een aanmelding met een Epic-account. Daar ben ik gestopt.
3. **Met een lokale proefrig kan het gezicht knipperen, de mond openen en fronsen.** Dat is een eigen benadering met de rig van Epics standaardhoofd. De beelden laten zien wat haalbaar is, niet hoe Epics eigen rig er precies uitziet.
4. **De ogen staan te dicht bij elkaar en kijken naar buiten.** Irisafstand 61,0 mm, het portret heeft 67 tot 68 mm.

## Wat Epic voor de officiële rig vraagt

Vastgesteld in de broncode van de plugin. Ik heb de dienst niet aangeroepen.

- `RequestAutoRigging` stuurt een verzoek naar `mh-uemhc-autorig-service...on.epicgames.com`.
- Daarvoor is een aanmelding met een Epic-account nodig. Is er geen bewaarde aanmelding, dan opent de plugin de aanmeldpagina van Epic. Of er op deze pc een bewaarde aanmelding is, heb ik niet nagekeken.
- Verstuurd worden de puntposities van hoofd, ogen, tanden, wimpers en speeksel, plus de modelparameters. De vorm van dit hoofd gaat dus naar Epic.
- Terug komt een DNA-bestand (Epics rigformaat) met de rig.
- "MetaHuman Optional Content" wordt in deze code niet gevraagd voor de rig. Voor het samenstellen van een compleet personage ontbreken wel textures: MetaHuman meldt "The Character is missing textures, use Download Texture Sources".

## Stap 2: punten terugzetten

Gebruikte weg: `fit_state_to_target_vertices`, met `MetaHumanAlignmentOptions.NONE`, `adapt_neck = False` en `disable_high_frequency_delta = True`. De huid, de tanden en beide oogbollen gingen samen mee.

| Onderdeel | Mediaan | 95% | Grootste |
|---|---|---|---|
| Huid tegenover v2 | 0,0005 mm | 0,0007 mm | 0,0010 mm, op het voorhoofd (x -0,17, y -12,60, z 176,57 cm) |
| Tanden, oogbollen, traanheuvel tegenover v1 | 0,000 tot 0,001 | 0,001 | 0,001 |
| Speeksel tegenover v1 | 0,007 | 0,013 | 0,021 |
| Oogschil en oogrand tegenover v1 | 0,10 | 0,30 | 0,56 |
| Wimpers tegenover v1 | 0,38 | 1,06 | 1,79 |

Oogschil, oogrand en wimpers schuiven vanzelf mee met de aangepaste oogleden. De huidafwijking is afronding van de OBJ.

**Let op de stand.** Het bewaarde personage staat 6,85 graden gedraaid en ongeveer 30 cm lager dan de OBJ. MetaHuman zette het hoofd bij het bewaren van v1 in de standaardhouding van het lichaam. Ik heb v2 als star geheel in die stand gezet (`tussenstappen/stand.npz`). `MHC_tripo_v1_v2_teruggelezen.obj` is teruggedraaid en valt samen met de invoer.

**Gevolg voor de hals.** MetaHuman had de hals van v1 mee verbogen naar het standaardlichaam. In v2 staat de hals weer exact zoals in de OBJ, dus de onderrand sluit niet aan op dat lichaam. Een tweede variant, met de wijzigingen boven op de verbogen hals, lukte ook. Die staat alleen als `tussenstappen/y_hals_in_lichaamsstand.obj` en is niet nagemeten.

## Stap 3: de lokale proefrig

- Vertrekpunt is `SKM_Face.dna` uit de plugin: 870 gewrichten, 263 besturingen en dezelfde 24.049 huidpunten.
- De gewrichten zijn verplaatst met een vervorming van Epics standaardhoofd naar ons hoofd. Gewichten en gedrag zijn ongewijzigd.
- De standen zijn berekend met eigen code (`rig.py`), niet door Unreal. In rust geeft die code de invoer terug op 0,0004 mm na, en op Epics eigen hoofd zien knipperen, mond open en fronsen er goed uit (`tussenstappen/test_archetype.png`).
- MetaHuman nam de proefrig volledig over (`import_from_face_dna`, "import whole rig": SUCCESS). Teruggeschreven zijn huid, gewrichten en gedrag gelijk. Hij zit in een aparte kopie, `MHC_tripo_v1_v2_proefrig`.

## Stap 4: standen

Alle besturingen heten `CTRL_expressions.<naam>`, links (L) en rechts (R) gelijk.

| Stand | Besturingen |
|---|---|
| Neutraal | geen |
| Ogen dicht | `eyeBlink` 1,0 en `eyeLowerLidUp` 1,0 |
| Mond open (aa) | `jawOpen` 0,6 |
| Wenkbrauwen omlaag | `browDown` 1,0 |
| Rustuitdrukking | `eyeBlink` 0,38 en `browDown` 0,3 |

In de rustuitdrukking zakt de oogopening van 8,9 naar 5,7 mm (rechts) en van 8,4 naar 5,7 mm (links), dus ongeveer een derde.

Van elke stand staan er drie beelden van 2000 x 2000 (`_voor`, `_profiel_rechts`, `_driekwart_rechts`), met camera, licht en uitsnede van de beelden van v1. Alles samen: `overzicht.png`. Uitvergroot op ogen, rechteroor en mond: `tussenstappen/details.png`.

## Stap 5: metingen

**Ogen in neutraal**

- Afstand tussen de irismiddelpunten: **61,0 mm**, 6 tot 7 mm te weinig. De middelpunten van de oogbollen liggen maar 57,4 mm uit elkaar.
- De oogbollen kijken ongeveer 7 graden (links) en 11 graden (rechts) naar buiten. Zet je ze recht, dan wordt de irisafstand nog kleiner, rond 57 mm.
- De zichtbare oogopeningen liggen ook maar ongeveer 61 mm uit elkaar. Alleen de oogbollen verschuiven is dus niet genoeg; de oogleden moeten mee.
- Dit komt niet door de terugweg: de ogen staan nog waar ze in v1 stonden.
- De lidrand ligt voor de oogbol, mediaan 0,37 mm (rechts) en 0,23 mm (links). Op 17 tot 19% van de rand is dat minder dan 0,1 mm. Bij Epics standaardhoofd is dat 42 tot 43%. Op de beelden steekt de oogbol nergens door het lid.

**Ogen dicht**

- Met alleen `eyeBlink` 1,0 blijft een spleet van 0,4 tot 0,5 mm open. Op Epics standaardhoofd sluit dezelfde stand volledig.
- Met `eyeLowerLidUp` erbij is de spleet in het midden dicht. In de buitenhoeken blijft een restje oogbol zichtbaar: recht van voren 0,2 mm2 (rechts) en 0,8 mm2 (links), schuin gezien tot 2,9 mm2.

**Scheuren of knikken**

- **Rechteroor:** geen. Het beweegt nauwelijks mee (hoogstens 7% rek op één rand bij mond open).
- **Hals:** geen (hoogstens 5% rek).
- **Mondhoeken:** bij mond open is dit de zwakke plek. De buitenste mondhoeken blijven als plooi dicht, waardoor de opening smaller is dan de mond. Eén rand rekt 13,6 keer uit (Epics hoofd: 3,7) en 86 vlakken klappen om (Epics hoofd: 2). Op de beelden zie ik geen gat.
- **Oogleden:** bij ogen dicht rekt één rand 5,5 keer uit (Epics hoofd: 2,5).

## Wat onderweg misging

- Eerste poging: verkeerde naam voor een instelling, er werd niets bewaard.
- Tweede poging: de huid klopte, maar ogen en tanden stonden 31 cm te laag door de stand hierboven. Die versie van `MHC_tripo_v1_v2` heb ik verwijderd en opnieuw gemaakt.
- In `tussenstappen` staan daar nog restanten van, die je niet moet gebruiken: `b_alleen_huid.obj`, `c_huid_ogen_tanden.obj` en `uit_u1.txt`. Bij de scripts horen `u1_terugzetten.py` en `m1_meet.py` daarbij. Opruimen met `rm -rf` was niet toegestaan, dus ik heb niets gewist.

## Niet getest

- De officiële rig van Epic, en dus ook of die de oogleden en mondhoeken beter oplost.
- De standen in Unreal zelf, in beweging, of met spraak. "Praten" is alleen getoetst met één open mond.
- Andere klanken, glimlachen, kijken in richtingen, hoofd draaien.
- Zijn linkerprofiel en de achterkant.
- Wimpers en andere doorzichtige delen in de standen: die zijn niet getekend.
- Aansluiting op een lichaam.

## Advies

1. Zet eerst de ogen goed: oogbollen en oogleden verder uit elkaar tot 67 à 68 mm en recht vooruit. Een rig die je daarvoor laat maken, moet daarna opnieuw.
2. Beslis daarna of de officiële rig via Epic mag. Dat vraagt een aanmelding door Jonas zelf en het versturen van de hoofdvorm.
3. Kijk bij de rig als eerste naar de mondhoeken en de buitenste ooghoeken.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `MHC_tripo_v1_v2_teruggelezen.obj` | Neutrale huid uit MetaHuman, zelfde volgorde, vlakken en UV's als de invoer |
| `overzicht.png` en 15 losse PNG's | De standen |
| `tussenstappen/proefrig.dna` | De lokale proefrig |
| `tussenstappen/meting_*.txt` | Metingen per stand |
| `scripts/metahuman/` | Volgorde: `u0_wacht` (Unreal openhouden), `m0_stand`, `u2_terugzetten`, `u3_herladen`, `m2_eind`, `r1_rig`, `r2_meet`, `r2b`, `r3_dna`, `u4_rig`, `r4_render`. `dna.py` en `rig.py` zijn hulpcode |

`m0_stand` gebruikt `tussenstappen/a_begin.obj`, de beginstand die `u1_terugzetten` wegschreef. Bewaar dat bestand.

Nieuw in MHProef: `MHC_tripo_v1_v2` en `MHC_tripo_v1_v2_proefrig`. `MHC_tripo_v1` is ongewijzigd (controlegetal gelijk). Niets gekocht, gedownload, gecommit of gepusht.
