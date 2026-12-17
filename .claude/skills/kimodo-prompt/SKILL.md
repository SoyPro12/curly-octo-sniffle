---
name: kimodo-prompt
description: Schrijft en toetst een beschrijving (prompt) voor Kimodo, de tekst-naar-beweging-generator van Guided Animation in UE 5.9. Gebruik voor je een animatie genereert met Kimodo of AnimGenOffline, een zin voor een aanval, reactie, val of gang bedenkt, of een beweging uit een referentievideo wil namaken.
argument-hint: "[de beweging die je wil, in gewone woorden]"
---

# Een Kimodo-prompt schrijven

De volledige richtlijn met bronnen, woordenlijst en gemeten resultaten staat in `docs/referenties/kimodo-prompting.md`. Lees ze voor je begint. Dit is de korte versie.

## Voor je genereert

1. Kijk in `docs/fab-catalogus.md` of een pack de beweging al heeft.
2. Lees de tabel "Gemeten prompts" in de richtlijn: misschien is de zin al geprobeerd.
3. Genereren kan alleen op een machine met de editor open, de plugins `Kimodo` en `AnimGenOffline` aan en het model gedownload. Het token op Hugging Face is van Jonas: lees het niet, kopieer het niet en zet het nergens. De eerste download (ongeveer 16 GB) vraagt Jonas' ja.
4. Eén schrijver in de editor. Werkt een andere thread met Unreal MCP, wacht dan.

## De zin

Eén Engelse zin, tegenwoordige tijd, 8 tot 20 woorden, die begint met "A person":

```
[A / An + toestand + person] [in of vanuit een beginhouding] [bijwoord] [werkwoord + wat]
[met welke arm of been] [in welke richting] [and then / while + tweede gedrag of eindhouding].
```

- Eén gedrag, hoogstens twee.
- "their" voor het lichaam: "with their right arm".
- Stijl in het onderwerp ("An injured person") of in een bijwoord ("quickly", "aggressively", "unsteadily").
- Beschrijf alleen wat het lichaam doet. Geen getallen, voorwerpen, tegenstanders, namen, vliegen of stralen. Energie-effecten, de reactie op een treffer en de camera worden apart in Unreal gemaakt (keuze van Jonas, 17 dec 2026).
- Een slag in een combo eindigt op de doorzwaai: knip het bereik af voor de terugkeer naar de houding. Voor een zware aanval zetten de heupen in ("turning their whole body").
- Zoek een twijfelwoord op in de trainingsannotaties. "Duck" is daar een danspas en "block" gaat over geluid.

Voor een beweging uit een video: noteer beginhouding, actie en eindhouding, en vertaal dat naar één menselijk lichaam. Zie `docs/referenties/vechtreferentie-iron-man.md` en `docs/referenties/vechtreferentie-handstralen.md` voor uitgewerkte voorbeelden.

## Wat tekst niet oplost

Afstand, plaats en exacte houding van een hand of voet. Gebruik daarvoor een pad, target transforms of een eindeffector, of laat `Tools/EditorScripts/kimodo_aanval.py` de verplaatsing toevoegen. Een stoot uit tekst alleen blijft ter plaatse.

## Zoeken, meten, bewaren

1. Schrijf drie tot vijf zinnen en verander één ding per zin.
2. Genereer op 20 stappen met guidance aan (`LowCfg` in het script), met dezelfde seed en duur.
3. Meet elke generatie met cijfers: pieksnelheid van de hand, tijd tot de piek, bekkenhoogte, afstand, aantal stappen. De richtwaarden staan in de richtlijn.
4. Maak de beste op `High` en meet opnieuw.
5. Volgt de beweging de zin niet, verhoog dan `CfgTextWeight` naar 3 tot 4. Een andere seed is de tweede poging.
6. Zet het recept in het script en schrijf de zin met zijn cijfers in de tabel "Gemeten prompts", ook als hij slecht scoorde.

Zeg het eerlijk als je niet kon genereren of meten. Een zin die niet gemeten is, blijft "te toetsen".
