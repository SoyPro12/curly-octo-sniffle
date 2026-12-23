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
| Dezelfde montage start opnieuw terwijl de vorige beurt nog loopt | De nieuwe beurt heeft een ander nummer. `IsPlaying` met het oude nummer is `false`. De meldingen van de oude beurt blijven bij de oude beurt. De oude beurt faadt uit met de blend-in van de nieuwe, zo doet de engine dat |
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
| 1 | Hoofdsessie (klein werk) | `RRMontagePlayback` met tests, het combat-component, de trainingspop en de notifyklassen erop overgezet, `RealTurnAttackPerSector` geregistreerd voor UAF | Klaar (23 dec 2026): geschreven in de cloud, gecompileerd in taak 2 |
| 2 | Sessie op de desktop | Volledige build (er zijn headers gewijzigd), `RobotRoguelite.Combat.MontagePlayback` groen, daarna de hele suite. Compileerfouten en verkeerde verwachtingen in de nieuwe tests herstellen. Faalt `UAFProef.Attack.RealTurnAttackPerSector` om een reden die bij UAF hoort, dan de registratie vervangen door een notitie in `RRUAFProefTests.cpp` die de reden en de meting noemt | Klaar (23 dec 2026): build geslaagd, 251 tests groen, geen test overgeslagen of uitgezet |
| 3 | `ue-qa-reviewer` | Review van de diff tegen deze spec: geen gedrag gewijzigd, geen montage-aanroep meer buiten de helper | Klaar (23 dec 2026): akkoord na kleine punten, alle verwerkt |

## Tests

Nieuw, in `RRMontagePlaybackTests.cpp`, onder `RobotRoguelite.Combat.MontagePlayback.`:

- `ToleratesMissingParts`: geen mesh, geen animatie-instantie, geen montage.
- `PlaysStopsAndReports`: afspelen, het nummer, de twee meldingen na `Stop` (de tweede pas na de blend-out van de montage), en een tweede `Stop` die niets doet.
- `SameMontageTwice`: twee beurten van dezelfde montage hebben een eigen nummer en eigen meldingen.
- `DurationAndFailedStart`: halve snelheid, een montage zonder lengte, een montage zonder geldig slot, en snelheid nul.

Nieuw voor UAF: `RobotRoguelite.UAFProef.Attack.RealTurnAttackPerSector`.

Dat het gedrag gelijk bleef, bewaken de 91 bestaande scenario's op de Animation Blueprint en hun 90 tegenhangers op UAF, plus de tests van de trainingspop. Ze zijn niet aangepast.

`GetPlaybackId` heeft geen eigen test. De scenario's dekken het af op beide runtimes: `HitTwoTargetsInPath` laat een treffer landen via een gewoon venster en via een Branching Point, en `HitSameMontageBackToBack` en `ComboSameMontageTwice` bewaken het onderscheid tussen twee beurten van dezelfde montage.

Voor deze wijziging stonden er 246 tests, allemaal groen; nu zijn het er 251. In de editor valt niets te bekijken: er verandert geen asset en geen gedrag.

## Ontwerpkeuzes en bekende grenzen

- Vrije functies in een namespace en geen component of interface. Er is één manier van afspelen, en een tweede komt er pas als Epic montages anders laat spelen. Tot dan zou een interface met één uitvoering alleen omweg zijn.
- De helper neemt een mesh, geen animatie-instantie. Zo ziet de aanroeper `UAnimInstance` niet meer, en vangt de helper ook het geval op waarin de instantie er nog niet is.
- Het nummer per afspeelbeurt is vandaag het instantienummer van `FAnimMontageInstance`. De notifyklassen lezen het uit de context die de engine aan een notify meegeeft. Een UAF Notify Handler zonder legacy-instantie heeft een andere bron nodig; ook die komt dan in `RRMontagePlayback.cpp`.
- `Play` vraagt de engine altijd om de duur, niet om de lengte. Nul betekent "niet gestart", elke andere waarde "gestart". Zo geven de vier plekken die tot nu toe elk hun eigen vergelijking deden hetzelfde resultaat als voorheen. `StartCounterStrike` houdt zijn vergelijking `Duration <= 0`. Nagekeken in `UAnimInstance::Montage_PlayInternal` van UE 5.9: de functie geeft precies `0.f` als de montage niet start, en anders de lengte gedeeld door de afspeelsnelheid maal `RateScale`. Eén geval wijkt in theorie af: bij een oneindige `RateScale` is de duur nul terwijl de montage wel start, en dan zien `TryAttack`, `EnterDefeated` en de trainingspop haar als niet gestart.
- De helper zoekt de animatie-instantie bij elke aanroep opnieuw op, waar het component vroeger één pointer vasthield door `TryAttack` en `BeginStrike`. Dat verschilt alleen als een luisteraar de animatie-instantie midden in de aanroep vervangt; de helper werkt dan op de nieuwe instantie, waar de montage niet speelt, en doet niets.
- `FRRMontageFinished` is een eigen delegate. De engine heeft twee types met dezelfde vorm (`FOnMontageBlendingOutStarted` en `FOnMontageEnded`); de helper koppelt beide aan dezelfde melding, zoals het component al deed.
- `RRUAFProefBenchmark.cpp` in de proefmodule roept `Montage_Play` nog rechtstreeks aan. De proefmodule hangt niet van de gamemodule af en blijft zo.
- De code is in de cloud geschreven en daar niet gecompileerd. Wat de build op de desktop opleverde, staat hieronder.
- Een timer op de duur van `Play` vraagt twee controles: `Duration > 0` en `FMath::IsFinite`. Bij een negatieve snelheid is de duur negatief en eindig.

## Resultaat

Gebouwd en getest op de desktop op 23 dec 2026, UE 5.9, branch `claude/montage-naad-desktop`.

- Build: de volledige build slaagde bij de eerste poging. De code uit de cloud had geen compileerfout en clang-format wijzigde niets. Na de review compileerden `RRMontagePlayback.cpp` en `RRMontagePlaybackTests.cpp` ook buiten de unity-build, dus hun includes kloppen op zichzelf.
- De helper: niets hersteld. De aanname over `Montage_Play` klopt met de engine-broncode (zie de ontwerpkeuzes).
- De nieuwe tests: alle vier groen bij de eerste run. De verwachtingen over de engine klopten: na `Stop` komt de melding van het uitfaden meteen en die van het einde na de blend-out, allebei met `bInterrupted` op `true`, en `IsPlaying` is `false` zodra de montage uitfaadt.
- `UAFProef.Attack.RealTurnAttackPerSector`: groen, de registratie blijft. Op het UAF-personage raken de 21 slagen (zeven draai-aanvallen, elk aan beide randen en in het midden van hun hoekvak) elk één keer. De warp draait hoogstens 20,5 graden bij en het snelste frame is 497 graden per seconde, dezelfde cijfers als op de Animation Blueprint. Alle 91 combat-scenario's lopen nu op beide runtimes.
- Review (`ue-qa-reviewer`): akkoord na kleine punten, eigen run 251 groen. Geen bevinding in de code: elke vervangen aanroep geeft hetzelfde resultaat als op `main`, buiten `RRMontagePlayback.cpp` staat er in de gamemodule geen montage-aanroep meer, en geen reflectienaam verdween. Verwerkt:
  - `SameMontageTwice` wachtte op de blend-out van de montage, terwijl de engine een beurt die door een nieuwe gestopt wordt laat uitfaden met de blend-in van die nieuwe. Ze wacht nu op de langste van de twee.
  - `PlaysStopsAndReports` zou ook geslaagd zijn als `Stop` de montage afkapte. De kopie krijgt nu een blend-out van 0,3 s en de test eist dat het einde na 0,1 s nog niet gemeld is.
  - `DurationAndFailedStart` test nu ook een montage zonder geldig slot (twee sporen op hetzelfde slot).
  - Het commentaar bij `Duration` in `RRMontagePlayback.h` noemt nu beide controles voor een timer.
- Eindrun, volledige build en de hele suite zonder filter: `Geslaagd: 251, met waarschuwingen: 0, mislukt: 0, niet gedraaid: 0, duur: 21.20 s`.

Niet nagekeken: hoe het speelt in de editor. De spec verwacht daar geen verschil, en geen asset is gewijzigd.

## Open vragen

- [ ] Geen.
