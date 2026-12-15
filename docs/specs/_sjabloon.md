# Spec: <onderwerp>

> Sjabloon voor een spec die de hoofdsessie schrijft voor ze werk delegeert. Kopieer dit bestand naar `docs/specs/<onderwerp>.md` en vul het in. De werkwijze staat in [`../werkwijze-agents.md`](../werkwijze-agents.md).

Roadmapfase en verwijzing naar [`projectomschrijving.md`](../projectomschrijving.md).

## Doel

Wat de speler na deze feature kan of ziet, in twee of drie zinnen.

## Wat erin zit en wat niet

- Erin: ...
- Niet erin (en in welke fase het wel komt): ...

## Gedrag

| Situatie | Resultaat |
|---|---|
| ... | ... |

## Grens C++ en Blueprint

Elke builder werkt alleen aan zijn eigen kolom. Wat hier niet staat, wordt niet gebouwd.

| Onderdeel | C++ (`ue-cpp-builder`) | Blueprint en assets (`ue-blueprint-builder`) |
|---|---|---|
| Logica en regels | Klassen, componenten, pure functies | Geen |
| Haken | `UFUNCTION`, `UPROPERTY` en delegates, met hun specifiers | Welke Blueprint welke haak gebruikt |
| Data en afstelling | Het type (Data Asset-klasse, struct, enum) en de standaardwaarden | De assets met de echte waarden, meshes, animaties, montages |
| Input en UI | Functies die input en UI aanroepen | Input Actions, mapping, widgets en hun animatie |

Bestaande namen die hernoemd of verwijderd worden, met de CoreRedirect die erbij hoort: ...

## Bronnen

- Fab-catalogus ([`../fab-catalogus.md`](../fab-catalogus.md)): welk pack bruikbaar is, of dat er niets past.
- UE 5.9 ([`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md)): welke nieuwe functie helpt, met de terugweg als ze experimenteel is.

## Taken

Eén taak is één beurt van één builder, klein genoeg om in één keer te bouwen, te testen en te reviewen. Na elke taak volgt een review; pas daarna begint de volgende.

| Nr | Builder | Taak | Klaar als |
|---|---|---|---|
| 1 | `ue-cpp-builder` | ... | Build geslaagd, test `RobotRoguelite....` groen |
| 2 | `ue-blueprint-builder` | ... | Asset bestaat, erft van ..., in de editor nagekeken |

## Tests

Welke Automation Tests het gedrag bewaken, en wat in de editor bekeken wordt.

## Ontwerpkeuzes en bekende grenzen

Waarom het zo gebouwd wordt, en wat bewust nog niet werkt.

## Open vragen

- [ ] ...
