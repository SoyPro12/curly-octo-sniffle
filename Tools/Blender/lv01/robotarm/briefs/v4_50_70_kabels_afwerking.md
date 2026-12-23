# Opdracht v4: 50_kabels, 70_afwerking en de kogel van 10_schouderbasis

Bestanden: `parts/50_kabels.py`, `parts/70_afwerking.py`, `tools/kleur_meting.py`, `afwerking_meting.json`, en in `parts/10_schouderbasis.py` alleen het materiaal van de kogel. Beelden: alle vier `views/sheet_*.png`.

## Kabels
- **A**: eindigt nu in bus A_eind op klem 0, op (0.106, 0, -0.030). De lampplaat reikt tot r 0.079 van het gewricht: blijf buiten r 0.085.
- **D**: D340 zoals het was, met een klemmetje op klem 3 (band r 0.0305 op X 0.415 tot 0.427). D200 hangt los: een slappe boog naar buiten, halverwege op r 0.058, zonder klemmetje.
- **F** (nieuw): zwarte kabel r 0.003 van bus F op klem 2 naar bus F_eind op polsklem A, door de drie punten onder `via`, een handbreedte los van de arm. Met een lus isolatieband en een knik.
- B, C en E ongewijzigd.
De bovenarm en de onderarm worden tegelijk herbouwd; de bussen staan op de punten uit `parts.json`.

## Kogel
De jury noemde de kogel van de schouder "een glanzende chromen bol". Maak hem donker en dof: vettig staal met roest in de groeven (zie het item `kogel`). Alleen het materiaal, de vorm blijft.

## Afwerking
De jury: "één vlakke zalmroze poederlaag", "geen donkere naden, geen blank gesleten randen", "schone zilveren cilinderstukken en schone gele banden", "drie van de vier beelden te donker". De sheet: donker bronsbruin metaal met diepe schaduwen in de naden, blanke sleet op randen en koppen, vlekken van oranje roest op een donkere ondergrond, en geen enkel schoon vlak.

`70_afwerking.py` trekt nu alleen het gemiddelde van elk materiaal naar een doel. Breid het uit tot een laag die op elk metaalmateriaal van de arm komt, na de bouw van de delen:
1. Vuil in holtes: donkerder (30 tot 40 procent) en doffer waar het oppervlak ingesloten ligt, op de schaal van deze arm (millimeters, geen centimeters).
2. Sleet op randen en koppen: blank, gladder metaal op een smalle rand (onder een millimeter).
3. Vlekken: de roest wisselt tussen donkerbruin en bruinoranje in vlekken van een halve tot twee centimeter, met putjes.
4. Het gemiddelde naar donker bronsbruin: meet de sheet. Schrijf een meting (uitbreiding van `tools/kleur_meting.py` of een nieuw script in `tools/`) die op `views/sheet_schouder.png` en `views/sheet_hand.png` de kleur van het metaal meet (gemiddelde, en de spreiding van de helderheid: 10e, 50e en 90e percentiel) en hetzelfde op onze keuringsbeelden, zodat het doel een getal is.
5. Messing en grijs staal doen mee: geen schoon geel en geen schoon zilver meer.
Alles procedureel en in Cycles (de cutscenes worden vooraf gerenderd; de spelversie krijgt later gebakken textures). Geen afbeeldingen.

De keuringsbeelden maakt `tools/keur_beelden.py` (lees de kop; `RES=960 SAMPLES=48` volstaat om te meten, één beeld tegelijk met `BEELDEN=hand`). Je mag daarin de belichting en de lampen aanpassen zodat alle vier de beelden even helder zijn als de sheet ernaast; de standen en de camera's blijven. De delen 20, 30 en 40 veranderen terwijl je werkt: je afwerking moet op elk metaalmateriaal werken, wat de vorm ook is.

Meld ook: per kabel de lengte en het dichtste en verste punt tot de armas en tot het schoudergewricht; de gemeten kleur en spreiding van de sheet en van onze beelden, voor en na.
