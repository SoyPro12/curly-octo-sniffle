# Spec fase 3, vervolg: vloeiend draaien naar een nieuw doelwit

Status: klaargezet op 18 dec 2026, nog niet gebouwd. Hoort bij [PR 19](https://github.com/SoyPro12/curly-octo-sniffle/pull/19) (fase 3) en wordt daarin of in een PR erop gebouwd.

## Waarom

Jonas speelde fase 3 op 17 dec 2026. Zijn twee punten:

1. Bij een doelwissel met de stick moet de draai veel vloeiender. Hoe ver het personage moet draaien (tot 360 graden) bepaalt welke animatie speelt, en de eerste aanval of beweging moet er naadloos uit volgen.
2. Vloeiende animaties die in elkaar overlopen zijn een van de hoogste prioriteiten van het hele project: combat, ontwijken en voetenwerk moeten natuurlijk in elkaar overgaan.

## Wat er nu gebeurt (stand van PR 19)

- **Met een doelwit**: elke aanval draait het personage met Skew Warp naar de pop, gelijkmatig over het warp-venster van de montage. De animatie zelf is een slag recht vooruit. Bij een doelwit opzij of achter draait dus de capsule rond terwijl het lichaam een slag naar voren toont: het personage draait als op schaatsen.
- **Zonder doelwit, stick opzij**: het personage springt in één frame naar de stickrichting (`SetActorRotation` in `URRCombatComponent::TryAttack`).
- De moveset kan al per combostap een aanval kiezen op hoek (`FRRAttackConditions::MinTargetAngle` en `MaxTargetAngle`, getest in `AttackChoiceByTargetAngle`). Er bestaan alleen nog geen aanvallen met een draai erin.
- In het project zit geen enkele draai-, pivot- of ontwijkanimatie. De template heeft alleen `MM_Dash`.

## Aanpak

Wat het draaien vloeiend maakt, in volgorde van effect:

1. **Draai-aanvallen per hoekvak.** Per combostap, naast de aanval recht vooruit, varianten voor ongeveer 90 graden links, 90 graden rechts en 180 graden. In zo'n variant zit de draai in het lichaam: standvoet, heupen eerst, dan de slag (principe "de heupen initiëren krachtige aanvallen"). De moveset kiest de variant met de hoekvoorwaarden die al bestaan; Motion Warping draait alleen nog het restje bij, hoogstens een veertigtal graden in plaats van tot 180.
2. **Draai op het standbeen zonder doelwit.** De harde draai in één frame wordt een korte draai-animatie (of dezelfde draai-aanvallen, die zonder doelwit ook spelen), zodat ook een misser vloeit.
3. **Inertialisatie bij elke overgang.** Montages starten met een inertiale blend in plaats van een lineaire crossfade, zodat er geen zwevend tussenstuk is tussen twee aanvallen. Vraagt een Inertialization-node in `ABP_Unarmed` (Unreal MCP of met de hand) en de blendmodus op de montages (`fase2_assets.py`). Op het UAF-personage apart nakijken.
4. **Hoofd vooraf naar het volgende doelwit** (principe 2). Een look-at op hoofd en nek naar het doelwit dat de stick op dat moment aanwijst, tijdens de lopende aanval. Zo begint de draai al voor de slag. Vraagt dat de doelkeuze elke frame een kandidaat kan geven (de functie bestaat: `FindAttackTarget`).
5. **Voetenwerk buiten de slag** (stappen, ontwijken, herpositioneren): Motion Matching. Dat hoort bij een latere fase (ontwijken is fase 5); hier alleen genoteerd.

## Waar de draai-animaties vandaan komen

| Bron | Wat het geeft | Stand | Vraagt |
|---|---|---|---|
| Kimodo (Guided Animation) | Draai-aanvallen uit een zin, op ons skelet via de plugin. In de promptstudie lukte "quickly spins over their left shoulder" (182 graden, weer rechtop) en een volle draai; een draai gevolgd door een slag lukte nog niet (promptstudie van 17 dec, [PR 27](https://github.com/SoyPro12/curly-octo-sniffle/pull/27)) | Draait op de desktop | Niets nieuws. Kost generaties en nakijken |
| Samenstellen met een script | Zoals de openingsaanval: een draai-animatie en een slag aan elkaar, onderlijf en bovenlijf apart gemengd (`opener_aanval.py`) | Werkt, maar er is geen draai-animatie om mee te beginnen | Een bron voor de draai zelf |
| Game Animation Sample (GASP) | Honderden locomotion-animaties van Epic op de mannequin: draaien ter plaatse, pivots, starts en stops, plus Motion Matching als voorbeeld | Niet gedownload (groot) | Jonas' ja voor de download (`CLAUDE.md`: geen grote downloads zonder zijn ja) |
| Fab: Flexible Combat System - Basic | 50 combat-animaties; of er draaiende slagen in zitten, is niet bekeken | In Jonas' bibliotheek | Jonas' ja om het pack toe te voegen |
| MotionBricks | Overgangen tussen twee poses. Proef van 17 dec: draait precies uit, maar met glijdende voeten en traag (1,67 s), dus ongeschikt voor de snelle draai ([`motionbricks.md`](../referenties/motionbricks.md), PR 25) | Proef gedaan, buiten de repo | Blijft in beeld voor rustig voetenwerk, met voeten vastgezet in Unreal |

Voorstel: eerst GASP voor de draai zelf (echte mocap, gemaakt voor de mannequin, en meteen het materiaal voor Motion Matching later), dan per hoekvak een draai-aanval samenstellen zoals de openingsaanval, en Kimodo ernaast proberen voor draai-aanvallen uit één stuk. MotionBricks blijft een optie voor voetenwerk, niet voor deze draai.

## GASP in het project (18 dec 2026)

Jonas koos de Game Animation Sample als bron. 104 animaties staan omgezet naar ons `SK_Mannequin` in `Content/GASP` (110 MB), met [`Tools/EditorScripts/gasp_retarget.py`](../../Tools/EditorScripts/gasp_retarget.py):

- `GASP/Idle`: draaien op de plek van 45, 90, 135 en 180 graden, links en rechts. De wortel draait exact die hoek, zonder verplaatsing; ze duren 1,67 tot 2,17 s inclusief het uitlopen, dus voor combat nemen we het begin en blenden we eruit.
- `GASP/Run` en `GASP/Walk`: pivots per richting en voet, draaien tijdens het rennen of wandelen, en "reface starts" (vertrekken in een nieuwe richting).

Gemeten verloop van de wortel bij de draaien op de plek: de draai is klaar na 0,5 s, de rest is uitlopen. Bij 90 graden is na 0,2 s 57 graden gedraaid en na 0,33 s 80 graden; bij 180 graden na 0,2 s 98 tot 113 graden en na 0,33 s 151 tot 159 graden. Recept voor de draai-aanvallen (taak 3): het begin van de draai (0 tot ongeveer 0,33 s) met de heupen voorop, dan overvloeien in de aanzet van de slag, zodat de laatste graden en de slag samenvallen en Motion Warping alleen nog een kleine rest hoeft te draaien.

Notifies van het sample zijn weggehaald. Jonas besliste op 18 dec 2026 dat het volledige sample een lokale bibliotheek blijft en niet in de repo komt. De rest van het sample (2,7 GB animaties) blijft als lokale bibliotheek op de desktop.

## Taken

1. **Bron kiezen** (Jonas): GASP downloaden, het Fab-pack toevoegen, of alleen Kimodo.
2. **Meten wat er nu is**: draaisnelheid van de capsule bij een doelwissel van 90 en 180 graden per aanval (graden per seconde over het warp-venster), als nulmeting voor de tests.
3. **Draai-aanvallen maken**: per hoekvak (90 links, 90 rechts, 180) voor stap 0, met een script zoals `opener_aanval.py`, en in `COMBO` van `fase2_assets.py` met hoekvoorwaarden.
4. **C++**: de draai zonder doelwit via een animatie in plaats van in één frame; inertiale blend bij de start van een aanval; look-at van het hoofd naar het volgende doelwit.
5. **Tests**: elke draai-aanval op een pop in haar hoekvak raakt, de restdraai die Motion Warping nog doet blijft onder een grens, en geen frame draait de capsule sneller dan een grens.
6. **Spelen met Jonas**: is de draai vloeiend genoeg?

## Stand (18 dec 2026)

- Taak 1 en 2: GASP gekozen en gemeten (zie hierboven).
- Taak 3 klaar: zeven draai-aanvallen (`AS_Attack_Turn_045/090/135_L/R` en `_180_L`) uit [`Tools/EditorScripts/draai_aanval.py`](../../Tools/EditorScripts/draai_aanval.py), in stap 1 van de combo met hoekvakken van 45 graden en een kantvoorwaarde (`FRRAttackConditions::TargetSide`), tot 300 cm; verder weg speelt de opener. Onder 22,5 graden blijft de gewone slag.
- Taak 5 deels: `RealTurnAttackPerSector` speelt elke draai-aanval op een pop aan beide randen en in het midden van haar hoekvak. Gemeten: elke slag raakt één keer, de warp draait hoogstens 20,5 graden bij (0 in het midden), en de capsule draait hoogstens 497 graden per seconde (grens 720).
- Nog open: taak 4 (de draai zonder doelwit gebeurt nog in één frame; inertiale blend; look-at van het hoofd) en taak 6 (spelen met Jonas).
- 18 dec 2026, Jonas: de doelwissel midden in de combo (stap 2 en 3) oogt slecht. Daar zijn geen draai-aanvallen, draait Skew Warp over de hele slag en mengen de montages 0,25 s lineair in. Onderzoek en voorstel (vroeg draaien, inertiale overgang, richtingsvarianten die beginnen in de eindpose van de vorige slag): [`../referenties/doelwissel-in-de-combo.md`](../referenties/doelwissel-in-de-combo.md).

## Grens van deze spec

Ontwijken, counters en Motion Matching voor locomotion zijn latere fasen. Ze volgen dezelfde eis (vloeiend in elkaar overlopen) en staan daarom bij de principes in de projectomschrijving.
