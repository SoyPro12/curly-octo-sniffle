# Spec: verhouding van de levenspunten

Voorwerk voor roadmapfase 2 en 4 uit [`projectomschrijving.md`](../projectomschrijving.md). Dit is ook de eerste ronde volgens [`werkwijze-agents.md`](../werkwijze-agents.md): een bewust kleine taak om de drie subagents te testen.

## Doel

Een healthbar, een hitflits en later de vijand-AI willen weten hoe vol de levenspunten zijn, als getal tussen 0 en 1. Nu moet elke luisteraar dat zelf uitrekenen uit `GetHealth()` en `GetMaxHealth()`. `URRHealthComponent` geeft die verhouding voortaan zelf.

## Wat erin zit en wat niet

- Erin: één functie op `URRHealthComponent`, met een Automation Test.
- Niet erin: de healthbar zelf (fase 4, samen met de waarschuwingsindicator) en de hitflits (fase 2, samen met de hitdetectie).

## Gedrag

| Situatie | Resultaat |
|---|---|
| Volle levenspunten | 1 |
| 25 schade op een maximum van 100 | 0,75 |
| Verslagen | 0 |
| Het maximum verandert met `SetMaxHealth` | De verhouding volgt de nieuwe waarden van `GetHealth()` en `GetMaxHealth()` |

De uitkomst ligt altijd tussen 0 en 1. Via `SetMaxHealth` is het maximum minstens 1, dus daar kan delen door nul niet.

## Grens C++ en Blueprint

| Onderdeel | C++ (`ue-cpp-builder`) | Blueprint en assets (`ue-blueprint-builder`) |
|---|---|---|
| Logica en regels | `URRHealthComponent::GetHealthFraction()` | Geen |
| Haken | `UFUNCTION(BlueprintPure, Category = "Combat|Health") float GetHealthFraction() const` | Nog geen Blueprint gebruikt de haak; de healthbar komt in fase 4 |
| Data en afstelling | Geen nieuwe waarden | Geen |
| Input en UI | Geen | Geen |

Er worden geen bestaande namen hernoemd of verwijderd.

## Bronnen

- Fab-catalogus: niet van toepassing, er komt geen asset bij.
- UE 5.9: niets nieuws nodig.

## Taken

| Nr | Builder | Taak | Klaar als |
|---|---|---|---|
| 1 | `ue-cpp-builder` | `GetHealthFraction()` toevoegen aan `URRHealthComponent`, met eerst een test in `RRHealthComponentTests.cpp` voor de vier situaties hierboven | Volledige build geslaagd, alle tests groen, de nieuwe test erbij |
| 2 | `ue-blueprint-builder` | In de open editor nakijken dat de haak er is: `GetHealthFraction` bestaat op de Health-component van `BP_TrainingDummy` en geeft 1 bij volle levenspunten. Geen asset wijzigen | Uitkomst teruggelezen in de editor, `git status --short Content` leeg |

## Tests

`RobotRoguelite.Combat.Health.*` in `RRHealthComponentTests.cpp`, met een nieuwe test voor de verhouding.

## Ontwerpkeuzes en bekende grenzen

- De functie rekent met `GetHealth()` en `GetMaxHealth()` en houdt zelf niets bij, zodat ze niet uit de pas kan lopen.
- Een default van nul of minder, buiten `SetMaxHealth` om gezet (bijvoorbeeld via een script; `ClampMin` begrenst alleen het invoerveld in de editor), geeft 0. Zo klopt de verhouding met `IsDefeated()`. De C++-builder voegde deze controle toe en de reviewer vroeg er een test bij.
- Er komt geen aparte melding voor de verhouding. Wie ze wil volgen, luistert naar `OnHealthChanged` en `OnMaxHealthChanged`.
