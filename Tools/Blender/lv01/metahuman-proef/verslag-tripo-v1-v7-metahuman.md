# Hoofd LV01 (v7) in MetaHuman, zonder rig

24 december 2026, desktop, Unreal Engine 5.9, project `unreal/MHProef`. Eén editorstart, 23:13:29 tot 23:17:01.

## Uitkomst

1. **Gelukt.** `/Game/Proef/MHC_tripo_v1_v7` bestaat, als kopie van v2 met de v7-vorm erin, en is opgeslagen.
2. **De teruggelezen vorm ligt op het doel:** huid hoogstens 0,0004 mm, tanden en ogen hoogstens 0,0002 mm.
3. **`zen.exe` en `zenserver.exe` zijn niet gestart,** en de bewaking zag geen enkele verbinding naar buiten.
4. Er is geen rig aangevraagd.

Beeld: `metahuman_terug.png`.

## Meetcijfers

Afstand van elk teruggelezen punt tot hetzelfde punt in `doel_mond_hals_v3.txt` (33.845 regels, sha256 vooraf gecontroleerd en juist).

| Deel | Punten | Mediaan | Grootste |
|---|---|---|---|
| **Huid** | 24.049 | 0,00004 mm | **0,00038 mm** |
| **Tanden** | 4.246 | 0,00004 mm | **0,00023 mm** |
| **Linkeroog** | 770 | 0,00004 mm | **0,00021 mm** |
| **Rechteroog** | 770 | 0,00004 mm | **0,00008 mm** |
| Verschoven halspunten van v7 | 1.201 | 0,00003 mm | 0,00018 mm |
| Mond | 4.020 | 0,00004 mm | 0,00023 mm |
| Open onderrand | 92 | 0,00003 mm | 0,00011 mm |

Vier kleine onderdelen geven we niet als doel mee; MetaHuman plaatst die zelf. Ze wijken net zoveel af als bij v5: oogschil hoogstens 0,46 mm, wimpers 0,62 mm en oogrand 0,16 mm. Speeksel en traanheuvel blijven onder 0,0013 mm.

Na het opslaan opende ik het personage opnieuw in dezelfde editor en las ik de vorm nog eens. Het verschil met de eerste lezing is 0.

De cijfers zijn kleiner dan bij v5 (0,001 mm) omdat ik nu met meer decimalen wegschrijf, niet omdat het terugzetten beter werd.

## De opdrachtregel

```
"D:/Programma's/Unreal Engine/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "C:/Users/Gebruiker/Claude projects/LV01-personage/unreal/MHProef/MHProef.uproject" -run=pythonscript -script="C:/Users/Gebruiker/Claude projects/LV01-personage/scripts/metahuman/v7_ue_hals.py" -DisablePlugins=Fab -NoMetaHumanAccountPortalLoginFallback -ini:EditorSettings:[/Script/UnrealEd.CrashReportsPrivacySettings]:bSendUnattendedBugReports=False,[/Script/UnrealEd.AnalyticsPrivacySettings]:bSendUsageData=False -ini:Engine:[Zen]:AutoLaunch=False -NoZenAutoLaunch -DDC=(EnginePak=InstalledEnginePak,Geheugen=(Type=Memory)) -nosplash -nosound -stdout
```

## Wat de broncode over de optie zegt

Bestand: `Engine/Source/Developer/Zen/Private/ZenServerInterface.cpp`.

- **`-NoZenAutoLaunch` alleen is niet genoeg.** Het schakelt de cacheserver `zenserver.exe` uit (regel 1781). Maar bij de eerste keer loopt er een opruimstap (regel 2895) die niet naar die optie kijkt. Die stap start `zen.exe service status` (regel 3602), precies de aanroep van de afgebroken v6-start.
- **`-ini:Engine:[Zen]:AutoLaunch=False` schakelt beide uit.** De opruimstap en de cacheserver kijken allebei naar die instelling.
- `-NoZenAutoLaunch` staat er alleen als extra zekerheid bij. Of `AutoLaunch=False` zonder die optie ook volstaat, volgt uit de code maar is niet apart getest.

De instelling geldt alleen voor deze start. Er is geen instellingenbestand aangepast.

## Wat de editor met zijn cache deed

- De standaardcache kan zonder Zen nergens schrijven. Volgens `DerivedDataCacheFactory.cpp` valt de editor dan **niet** terug op de bestandscache: hij stopt met een fatale fout.
- Daarom gaf ik zelf een cache op: Epics meegeleverde cachebestand (alleen lezen) plus een tijdelijke cache in het werkgeheugen.
- Het logboek toont dat het cachebestand geopend werd en geeft geen waarschuwing over de cache. De geheugencache meldt zichzelf niet in het logboek; dat hij werkte leid ik af uit de geslaagde start.
- De run duurde 212 seconden (v5: ongeveer een minuut). De geheugencache begint leeg en verdwijnt bij het sluiten, dus dat is de waarschijnlijke oorzaak. De pc had tijdens de run nog 1,7 van de 15,8 GB geheugen vrij.

## Verbindingsbewaking

| | |
|---|---|
| Controles | 6.323 in 212 s, ongeveer 30 per seconde; langste gat 0,09 s |
| Verbindingen naar buiten | geen gezien |
| Lokaal, alleen luisterend | `UnrealEditor-Cmd.exe` op 0.0.0.0:1985; `UnrealTraceServer.exe` op 0.0.0.0:1981 en 0.0.0.0:1989 |
| Gevolgde processen | `UnrealEditor-Cmd`, `CrashReportClientEditor`, `UnrealTraceServer`, `LiveCodingConsole`, `dotnet`, `cmd`, `conhost` |
| Einde | editor sloot zelf, exitcode 0, 0 fouten en 0 waarschuwingen |
| Draait nog | niets van deze run, ook geen `zen.exe` |

Vooraf testte ik de bewaking zonder editor: een nepverbinding naar buiten en een nep-`zen.exe` werden allebei meteen gestopt.

**Wat de bewaking niet ziet**
- Een verbinding die korter dan ongeveer 0,03 tot 0,09 seconde bestaat, kan tussen twee controles vallen.
- UDP-verkeer en naamopzoekingen (DNS) worden niet gevolgd.
- 0.0.0.0 betekent dat die drie poorten tijdens de run ook vanaf het lokale netwerk open konden staan, afhankelijk van de firewall. Er verbond niemand.

## Controles achteraf

- In `Content`, `Config` en het `.uproject` is precies één bestand bijgekomen: `MHC_tripo_v1_v7.uasset` (9,9 MB). De andere 223 hebben hetzelfde controlegetal.
- Alle 625 bestanden van ronde v2 tot v6 zijn ongewijzigd.
- Geen nieuw foutrapport op schijf.

## Niet getest

- Het asset vers van schijf lezen in een nieuwe editorstart. Bij v5 gaf dat geen verschil.
- De rigstatus: de functie daarvoor is in Python niet beschikbaar. Ik heb geen rig aangevraagd.
- Een rig op v7, en dus of de halsplooien bij een gedraaid hoofd weg zijn.
- De aansluiting op het lichaam, en de kleurkaart en normal map op v7.
- Of deze opties ook werken bij een editor met venster of bij een rigaanvraag.

## Grenzen

Geen rigaanvraag, aanmelding, download, installatie, assembly, commit of push. Geen tweede editorstart; `v7_start.py` weigert die ook, via `tussenstappen/start_gebruikt.txt`. In het spelproject heb ik niets gewijzigd.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `MHC_tripo_v1_huid_v7_terug.obj` | Teruggelezen huid (24.049 punten), in de stand van de eerdere huid-OBJ's |
| `metahuman_terug.png` | Doel, teruggelezen vorm en afstand naast elkaar |
| `tussenstappen/a_direct.obj`, `a_heropend.obj` | Alle 33.845 teruggelezen punten, voor en na opslaan |
| `tussenstappen/meting_metahuman.txt` | Alle meetcijfers |
| `tussenstappen/verbindingen.txt`, `verbindingen_ruw.txt` | Samenvatting en ruwe lijst van de bewaking |
| `tussenstappen/log_v7_ue_hals.txt`, `uit_v7_hals.txt` | Logboek van de editor en van het script |
| `tussenstappen/md5_project_voor.txt`, `md5_project_na.txt` | Controlegetallen van het project |
| `scripts/metahuman/v7_start.py`, `v7_ue_hals.py`, `v7_eind.py`, `v7_blad_terug.py` | Start met bewaking, editorscript, meting, blad |
