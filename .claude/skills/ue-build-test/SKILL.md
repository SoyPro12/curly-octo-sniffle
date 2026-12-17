---
name: ue-build-test
description: Bouwt het UE5-project en draait de Unreal Automation Tests, en vat de resultaten samen. Gebruik na een C++- of gameplaywijziging voor je zegt dat iets werkt.
disable-model-invocation: true
argument-hint: "[testfilter, standaard het projectnaam-prefix]"
---

# UE5 bouwen en testen

Bouw de editor-target en draai de Automation Tests headless. Werkt op Windows (Jonas' laptop). In een cloudsessie zonder Unreal Engine kan dit niet: zeg dat dan in plaats van resultaten te verzinnen.

## Snelle weg

`Tools\build-and-test.ps1` doet stap 1 tot 3 in één keer en geeft exit code 1 als een test mislukt:

```
powershell -NoProfile -ExecutionPolicy Bypass -File Tools\build-and-test.ps1 [-Filter <testfilter>] [-SkipBuild]
```

De stappen hieronder beschrijven wat het script doet, voor als je ze los wil draaien.

## Voorbereiding

1. Zoek het `.uproject`-bestand in de repo-root. Noem de naam zonder extensie `<Project>`.
2. Zoek de engine-map met `Tools\Find-UnrealEngine.ps1`: die neemt `$UE_ROOT` als die gezet is, en zoekt anders de versie uit het `.uproject` op in het installatielogboek van de launcher, het register en `C:\Program Files\Epic Games\UE_5.x`. Zo werkt het op de laptop (engine op C:) en op de desktop (engine op D:). Vind je niets, vraag Jonas om het pad en stel voor `UE_ROOT` te zetten.
3. Testfilter: het argument van de gebruiker, of anders `<Project>`.

## Stap 1: bouwen

```
"<UE_ROOT>\Engine\Build\BatchFiles\Build.bat" <Project>Editor Win64 Development -Project="<repo>\<Project>.uproject" -WaitMutex -NoHotReloadFromIDE
```

Mislukt de build, stop dan. Toon de eerste compilerfouten (bestand, regel, melding) en stel een oplossing voor.

## Stap 2: tests draaien

```
"<UE_ROOT>\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "<repo>\<Project>.uproject" -ExecCmds="Automation RunTests <filter>; Quit" -unattended -nopause -nullrhi -nosound -nosplash -log -ReportExportPath="<repo>\Saved\Automation\Reports"
```

Sluit de Unreal Editor eerst als die hetzelfde project open heeft, of vraag Jonas dat te doen.

## Stap 3: resultaat

Lees `Saved\Automation\Reports\index.json` en meld:
- aantal geslaagd, mislukt en overgeslagen;
- per mislukte test de naam en de foutmelding;
- de duur.

Meld een wijziging pas als klaar wanneer de build slaagt en alle relevante tests groen zijn.
