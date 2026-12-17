<#
.SYNOPSIS
    Zoekt de map van de Unreal Engine die bij het .uproject hoort. Wordt ingelezen door de andere scripts in Tools\.

.DESCRIPTION
    De engine staat niet op elke machine op dezelfde plek (laptop: C:\Program Files\Epic Games, desktop: D:\).
    Volgorde:
      1. de omgevingsvariabele UE_ROOT (staat die er en klopt hij niet, dan stopt het script);
      2. het installatielogboek van de launcher: installations.jsonl (nieuwe launcher) en LauncherInstalled.dat (oude);
      3. het register (HKLM\SOFTWARE\EpicGames\Unreal Engine\<versie>);
      4. de standaardmap C:\Program Files\Epic Games\UE_<versie>.
    Een kandidaat telt alleen als Engine\Build\BatchFiles\Build.bat er staat.

.EXAMPLE
    . (Join-Path $PSScriptRoot "Find-UnrealEngine.ps1")
    $engine = Find-UnrealEngine -Project $project
#>

function Find-UnrealEngine {
    param(
        # Pad van het .uproject; EngineAssociation geeft de versie, bijvoorbeeld "5.9".
        [Parameter(Mandatory = $true)][string]$Project
    )

    # [IO.Path]::Combine in plaats van Join-Path: die laatste faalt op een schijf die niet bestaat.
    $buildScript = "Engine\Build\BatchFiles\Build.bat"

    # UE_ROOT is een uitdrukkelijke keuze: klopt hij niet, dan stoppen we in plaats van stil een andere engine te nemen.
    if ($env:UE_ROOT) {
        if (Test-Path ([IO.Path]::Combine($env:UE_ROOT, $buildScript))) {
            return $env:UE_ROOT
        }
        throw "UE_ROOT wijst naar '$($env:UE_ROOT)', maar daar staat geen Unreal Engine. Verbeter of verwijder de omgevingsvariabele."
    }

    $version = (Get-Content $Project -Raw | ConvertFrom-Json).EngineAssociation
    $candidates = @()

    # Nieuwe launcher: een regel per wijziging, de laatste volledige regel voor UE_<versie> geldt.
    $journal = Join-Path $env:LOCALAPPDATA "com.epicgames.eglv2\installations.jsonl"
    if (Test-Path $journal) {
        $found = $null
        foreach ($line in Get-Content $journal) {
            try { $entry = $line | ConvertFrom-Json } catch { continue }
            if ($entry.artifactId -eq "UE_$version" -and $entry.complete -and $entry.dir) {
                $found = $entry.dir
            }
        }
        if ($found) { $candidates += $found }
    }

    # Oude launcher.
    $installed = Join-Path $env:ProgramData "Epic\UnrealEngineLauncher\LauncherInstalled.dat"
    if (Test-Path $installed) {
        try {
            $list = (Get-Content $installed -Raw | ConvertFrom-Json).InstallationList
            $candidates += @($list | Where-Object { $_.AppName -eq "UE_$version" } | ForEach-Object { $_.InstallLocation })
        } catch { }
    }

    $key = "HKLM:\SOFTWARE\EpicGames\Unreal Engine\$version"
    if (Test-Path $key) {
        $directory = (Get-ItemProperty $key -ErrorAction SilentlyContinue).InstalledDirectory
        if ($directory) { $candidates += $directory }
    }

    $candidates += "C:\Program Files\Epic Games\UE_$version"

    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path ([IO.Path]::Combine($candidate, $buildScript)))) {
            return $candidate
        }
    }

    throw "Unreal Engine $version niet gevonden. Gezocht in: $($candidates -join '; '). Zet de omgevingsvariabele UE_ROOT op de engine-map."
}
