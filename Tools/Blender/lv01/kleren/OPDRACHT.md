# Kleren van LV 01: opdracht voor de bouwers

24 dec 2026. Taak 5 van [`docs/specs/personage-lv01.md`](../../../../docs/specs/personage-lv01.md): de kleren in hoge resolutie, voor de cutsceneversie. De spelversie (nieuwe topologie, UV's, bakes) en de textures komen later en horen hier niet bij.

## Wat er al is

- **De basisscène** `basis.blend` (werkbestand, niet in de repo; `maak_basis.py` bouwt ze): Manny's skelet `Armature` en mesh `SKM_Manny_Simple` in de rustpose, het ruwe model in de collectie `LV01_blockout` (Jonas keurde dat silhouet goed bij poort 1) en het referentiebord (`REF_...`).
- **Ruimte**: meters, Z omhoog, vloer op z = 0, het personage kijkt langs -Y, zijn linkerkant is +X. De robotarm is zijn rechterarm.
- **Referenties**: `ref/zonder-schort/{Front,Back,Left,Right}.png` (A-pose, egale achtergrond: hierop meet je), `ref/met-schort/` (met het rokdeel en de karaktersheet `LV01-sheet.png`) en `ref/groot/LV01-{voor,achter,zij}.png` (groter, voor detail).
- **Meten**: `silhouet.vergelijk(beeld, collectie, pad)` en `toon.paneel(beeld, collectie, pad, armature="Armature")` leggen een collectie over een referentiebeeld (`A_voor`, `A_achter`, `A_links`, `A_rechts`) en geven de overlap en de randen per hoogte. Zonder beeldscherm: `LV01_ENGINE=CYCLES`.

## Wat je bouwt

Eén script `Tools/Blender/lv01/kleren/<naam>.py` dat de basisscène opent, jouw kledingstukken bouwt in de collectie `LV01_K_<naam>` en het resultaat bewaart als `uit/<naam>.blend` naast de basisscène. Het script is herhaalbaar: twee keer draaien geeft hetzelfde.

Eisen voor elk kledingstuk:

1. **Het silhouet van het ruwe model blijft.** Je stuk blijft binnen 1,5 cm van de vorm met dezelfde naam in `LV01_blockout`, behalve waar de referentie duidelijk iets anders toont. Meld elke plek waar je afwijkt, met de reden.
2. **Het is kleding, geen schil.** Stof heeft dikte aan elke zichtbare rand (zomen, armsgaten, broekspijpen, zakkleppen). Naden zijn een richel of een groef in de vorm. Stiksels komen later als textuur.
3. **Plooien uit zwaartekracht en gebruik**: waar stof hangt, trekt of opstropt. Hoe je ze maakt, kies je zelf (patroondelen met een doeksimulatie, of gevormd met code); wat telt is dat ze kloppen met de stof. Zwaar, stug canvas plooit anders dan een dun katoenen hemd of dik leer.
4. **Gedragen en scheef.** Niets is symmetrisch tot op de millimeter: een zak hangt lager, een zoom is uitgerekt, een bretel is gedraaid. Twee blinde keuringen van de robotarm gaven dezelfde les: net en recht leest als een fabrieksontwerp met vuil erop.
5. **Niets steekt door iets anders.** Minstens 1 mm vrij van het lichaam en van de laag eronder. Meet het (BVH) en meld het kleinste getal.
6. **Het moet kunnen bewegen.** Dit model wordt geskind op Manny's skelet en zwaar geanimeerd. Geen plooi die een gewricht op slot zet (knie, heup, schouder), genoeg lussen rond elk gewricht, en elk star onderdeel (gesp, klinknagel, oog) krijgt `ob["bone"]` met het bot waaraan het hangt.
7. **Budget**: hoogstens 1,5 miljoen driehoeken per kledingstuk. Geen open randen behalve waar een kledingstuk open hoort te zijn; geen losse punten.

## Lagen en raakvlakken

Van binnen naar buiten: lichaam, onderhemd, broek, borststuk van de schort, bretellen, riem, batterij. Zo kan iedereen tegelijk werken:

- De vormen in `LV01_blockout` zijn de afspraak. Wie een raakvlak met een ander stuk heeft, gebruikt de blockout-vorm van dat andere stuk als botsvorm.
- Het onderhemd loopt minstens 8 cm door onder de bovenrand van de broek.
- De broekspijp stropt op over de schacht van de laars; de laars is compleet tot aan haar bovenrand, ook onder de broek.
- De riem ligt over de broek, door lussen. De batterij hangt rechts aan de riem.
- Het rokdeel van de schort hoort bij een latere taak. Het borststuk en de bretellen blijven altijd aan.

## Hoe je werkt

- Kijk eerst. Meet in de referenties wat je gaat maken: hoogten, breedten, waar de plooien zitten, waar de naden lopen. Schrijf de maten bovenaan je script.
- Eerst de grote vorm en de grote plooien, van op afstand naast de referentie. Dan pas zakken, naden en gespen.
- Bekijk na elke ronde je eigen beelden naast de referentie (Read op het beeldbestand): een paneel per aanzicht met `toon.paneel`, en een render van dichtbij in grijs met strijklicht naast een uitsnede van `ref/groot/`.
- Hoogstens drie rondes van bouwen, bekijken en verbeteren na je eerste volledige versie.
- Eén Blender-proces tegelijk; er bouwen drie anderen op dezelfde machine (4 kernen, 15 GB). Renders klein: hoogstens 1400 pixels hoog en 32 samples.

## Wat je meldt

- Wat je bouwde, per stuk: maten, aantal driehoeken, open randen, de kleinste afstand tot het lichaam en tot de laag eronder.
- De overlap (IoU) per aanzicht voor de hoogteband van jouw stuk, voor het ruwe model en voor jouw versie.
- Waar je van het ruwe model afwijkt en waarom.
- De paden van je beelden.
- Een eerlijk oordeel per onderdeel: wat staat er naast de referentie nog het zwakst bij, en wat is niet getest.
