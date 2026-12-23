# Spec: de montagenaad en de ontbrekende UAF-test

Voorbereiding op fase 5 en op de overstap naar UAF, zie [`projectomschrijving.md`](../projectomschrijving.md#scope-en-roadmap). Aanleiding: Jonas' rapport [`../referenties/uaf-regels-combatcode.md`](../referenties/uaf-regels-combatcode.md) en zijn keuze van 23 dec 2026 om twee van de drie aanpassingen nu te bouwen.

## Doel

De speler merkt niets: de game speelt zoals voor deze wijziging. Wat verandert zit in de code. Het combat-component en de trainingspop spreken de animatie-instantie niet meer zelf aan, maar laten montages spelen door één helper, `RRMontagePlayback`. Laat Epic montages ooit spelen zonder de Legacy Montage AnimInstance, dan verandert één bestand in plaats van veertien regels op twee plekken. Fase 5 voegt gepaarde takedowns toe en krijgt zo van bij het begin één plek om montages te starten.

Daarnaast draait `RealTurnAttackPerSector` voortaan ook op het UAF-personage, zodat alle 91 combat-scenario's op beide runtimes lopen.

## Wat erin zit en wat niet

- Erin: `RRMontagePlayback` (afspelen, stoppen, speelt-ze-nog, de melding bij het uitfaden en een nummer per afspeelbeurt), het combat-component en de trainingspop erop overgezet, de notifyklassen die het nummer van hun afspeelbeurt bij de helper opvragen, tests voor de helper, en de registratie van `RealTurnAttackPerSector` voor UAF.
- Niet erin: de invoer van de beweging aanleveren vanuit de gamecode (regel 1 uit het rapport). Dat komt voor de tweede UAF-proef in fase 7.
- Niet erin: een eigen UAF-uitvoering van de helper. Onder UAF 5.9 spelen montages nog op een `UAnimInstance`, dus de helper werkt daar ongewijzigd.
- Niet erin: de tests overzetten op de helper. De scenario's in `RRCombatTestScene.cpp` lezen de animatie-instantie rechtstreeks om het component te controleren, en blijven dat doen.

## Gedrag

Geen nieuw gedrag. Elke rij is wat de code voor deze wijziging al deed, en wat de helper moet blijven doen.

| Situatie | Resultaat |
|---|---|
| Geen mesh, geen animatie-instantie (de eerste frames op UAF) of geen montage | `CanPlay` is `false`, `Play` start niets (`bStarted` `false`, duur 0, geen nummer), `Stop` en `NotifyWhenFinished` doen niets, `IsPlaying` is `false` |
| Een montage start | `bStarted` is `true`, de duur is de lengte gedeeld door de afspeelsnelheid, en de beurt krijgt een nummer |
| Een montage met snelheid nul | Ze speelt en de duur is oneindig. De aanroeper kijkt met `FMath::IsFinite` voor hij een timer zet, zoals nu |
| Een montage zonder lengte of zonder geldig slot | Ze start niet, en wat al speelde loopt door |
| Dezelfde montage start opnieuw terwijl de vorige beurt nog loopt | De nieuwe beurt heeft een ander nummer. `IsPlaying` met het oude nummer is `false`. De meldingen van de oude beurt blijven bij de oude beurt |
| `Stop` op een montage die speelt | Ze faadt uit met haar eigen blend-out. De melding van het uitfaden komt meteen, die van het einde na de blend-out |
| `Stop` op een montage die niet speelt | Niets |
| Een notify-venster uit een montage | `GetPlaybackId` geeft het nummer van de beurt die het venster afvuurt, ook voor een Branching Point. Buiten een montage `INDEX_NONE` |

## Grens C++ en Blueprint

| Onderdeel | C++ (`ue-cpp-builder`) | Blueprint en assets (`ue-blueprint-builder`) |
|---|---|---|
| Logica en regels | `RRMontagePlayback` (namespace met vrije functies in `Combat/RRMontagePlayback.h` en `.cpp`), `FRRMontagePlayback`, `FRRMontageFinished` | Geen |
| Haken | Geen nieuwe `UFUNCTION` of `UPROPERTY`. De helper is alleen voor C++ | Geen |
| Data en afstelling | Geen | Geen: geen enkel asset verandert |
| Input en UI | Geen | Geen |

Hernoemd, alleen in C++ en zonder reflectie, dus zonder CoreRedirect: de parameter `MontageInstanceID` van `OpenComboWindow`, `CloseComboWindow`, `OpenHitWindow`, `UpdateHitWindow` en `CloseHitWindow` heet nu `PlaybackId`, en het private veld `AttackMontageInstanceID` heet `AttackPlaybackId`. De private functie `GetAnimInstance` van het combat-component is vervangen door `GetMontageMesh`, en `IsAttackMontagePlaying` neemt geen argument meer. Geen van die namen is een `UFUNCTION` of `UPROPERTY`; `grep -rla` in `Content` hoeft dus niets te vinden.

## Bronnen

- Fab-catalogus ([`../fab-catalogus.md`](../fab-catalogus.md)): niet van toepassing, er komt geen asset bij.
- UE 5.9 ([`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md)): UAF is experimenteel en speelt montages via de Legacy Montage AnimInstance ([`uaf-proef.md`](uaf-proef.md)). De helper steunt op dezelfde functies van `UAnimInstance` als de code tot nu toe. De terugweg is de helper zelf: een andere manier van afspelen komt in `RRMontagePlayback.cpp`.

## Taken

| Nr | Builder | Taak | Klaar als |
|---|---|---|---|
| 1 | Hoofdsessie (klein werk) | `RRMontagePlayback` met tests, het combat-component, de trainingspop en de notifyklassen erop overgezet, `RealTurnAttackPerSector` geregistreerd voor UAF | Geschreven in de cloud, niet gecompileerd |
| 2 | Sessie op de desktop | Volledige build (er zijn headers gewijzigd), `RobotRoguelite.Combat.MontagePlayback` groen, daarna de hele suite. Compileerfouten en verkeerde verwachtingen in de nieuwe tests herstellen. Faalt `UAFProef.Attack.RealTurnAttackPerSector` om een reden die bij UAF hoort, dan de registratie vervangen door een notitie in `RRUAFProefTests.cpp` die de reden en de meting noemt | Build geslaagd, alle tests groen, geen test overgeslagen of uitgezet |
| 3 | `ue-qa-reviewer` | Review van de diff tegen deze spec: geen gedrag gewijzigd, geen montage-aanroep meer buiten de helper | Akkoord |

## Tests

Nieuw, in `RRMontagePlaybackTests.cpp`, onder `RobotRoguelite.Combat.MontagePlayback.`:

- `ToleratesMissingParts`: geen mesh, geen animatie-instantie, geen montage.
- `PlaysStopsAndReports`: afspelen, het nummer, de twee meldingen na `Stop`, en een tweede `Stop` die niets doet.
- `SameMontageTwice`: twee beurten van dezelfde montage hebben een eigen nummer en eigen meldingen.
- `DurationAndFailedStart`: halve snelheid, een montage zonder lengte, en snelheid nul.

Nieuw voor UAF: `RobotRoguelite.UAFProef.Attack.RealTurnAttackPerSector`.

Dat het gedrag gelijk bleef, bewaken de 91 bestaande scenario's op de Animation Blueprint en hun 90 tegenhangers op UAF, plus de tests van de trainingspop. Ze zijn niet aangepast.

Voor deze wijziging stonden er 246 tests, allemaal groen. In de editor valt niets te bekijken: er verandert geen asset en geen gedrag.

## Ontwerpkeuzes en bekende grenzen

- Vrije functies in een namespace en geen component of interface. Er is één manier van afspelen, en een tweede komt er pas als Epic montages anders laat spelen. Tot dan zou een interface met één uitvoering alleen omweg zijn.
- De helper neemt een mesh, geen animatie-instantie. Zo ziet de aanroeper `UAnimInstance` niet meer, en vangt de helper ook het geval op waarin de instantie er nog niet is.
- Het nummer per afspeelbeurt is vandaag het instantienummer van `FAnimMontageInstance`. De notifyklassen lezen het uit de context die de engine aan een notify meegeeft. Een UAF Notify Handler zonder legacy-instantie heeft een andere bron nodig; ook die komt dan in `RRMontagePlayback.cpp`.
- `Play` vraagt de engine altijd om de duur, niet om de lengte. Nul betekent "niet gestart", elke andere waarde "gestart". Zo geven de vier plekken die tot nu toe elk hun eigen vergelijking deden hetzelfde resultaat als voorheen. `StartCounterStrike` houdt zijn vergelijking `Duration <= 0`.
- `FRRMontageFinished` is een eigen delegate. De engine heeft twee types met dezelfde vorm (`FOnMontageBlendingOutStarted` en `FOnMontageEnded`); de helper koppelt beide aan dezelfde melding, zoals het component al deed.
- `RRUAFProefBenchmark.cpp` in de proefmodule roept `Montage_Play` nog rechtstreeks aan. De proefmodule hangt niet van de gamemodule af en blijft zo.
- De code is in de cloud geschreven en daar niet gecompileerd. Wat de build op de desktop opleverde, staat hieronder.

## Resultaat

Nog in te vullen na de build en de testrun op de desktop.

## Open vragen

- [ ] Geen.
