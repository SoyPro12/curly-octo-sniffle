<#
.SYNOPSIS
    UAF-proef: meet wat een groep personages per frame kost met de Animation Blueprint en met UAF.
    Bouw het project eerst (Tools\build-and-test.ps1) en sluit de Unreal Editor.

.DESCRIPTION
    Er zijn drie varianten: AnimBP (het personage van de game, met voet-IK), AnimBPKlein (een Animation Blueprint
    die precies doet wat de anim tree van de proef doet) en UAF.
    Deel 1 draait zonder beeld en meet de tijd per wereldtick (console-commando RR.UAFProef.Benchmark).
    Deel 2 start het spel per variant twee keer in een venster, met de personages voor en achter de camera, en meet
    frametijd, game thread, render thread, GPU en het videogeheugen van het proces (RR.UAFProef.Arena).

.EXAMPLE
    .\Tools\uaf-proef-benchmark.ps1
    .\Tools\uaf-proef-benchmark.ps1 -Count 100 -SkipArena
#>
param(
    # Aantal personages per meting.
    [int]$Count = 50,
    # Aantal gemeten frames per fase.
    [int]$Frames = 600,
    # Slaat de metingen met beeld over.
    [switch]$SkipArena,
    # Na zoveel minuten wordt een hangende meting gestopt.
    [int]$TimeoutMinutes = 5
)

$ErrorActionPreference = "Stop"

$variants = "AnimBP", "AnimBPKlein", "UAF"

$repo = Split-Path -Parent $PSScriptRoot
$project = Join-Path $repo "RobotRoguelite.uproject"
$logs = Join-Path $repo "Saved\Logs"

$engine = $env:UE_ROOT
if (-not $engine) {
    $version = (Get-Content $project -Raw | ConvertFrom-Json).EngineAssociation
    $engine = Join-Path "C:\Program Files\Epic Games" "UE_$version"
}
$binaries = Join-Path $engine "Engine\Binaries\Win64"
if (-not (Test-Path (Join-Path $binaries "UnrealEditor-Cmd.exe"))) {
    throw "Unreal Engine niet gevonden in '$engine'. Zet de omgevingsvariabele UE_ROOT op de engine-map."
}

# Leest "sleutel=waarde"-paren uit de logregels met het gegeven label. Het label staat in hoofdletters in het log.
function Read-Results([string]$Log, [string]$Label) {
    if (-not (Test-Path $Log)) { return @() }
    Select-String -Path $Log -CaseSensitive -Pattern "LogRRUAFProef: Display: $Label (\w+=.+)$" | ForEach-Object {
        $row = [ordered]@{}
        foreach ($pair in $_.Matches[0].Groups[1].Value.Trim() -split "\s+") {
            $key, $value = $pair -split "=", 2
            $row[$key] = $value
        }
        [pscustomobject]$row
    }
}

# Videogeheugen (MB) dat het proces nu vasthoudt, of $null als Windows die teller niet geeft.
function Get-GpuMemoryMB([int]$ProcessId) {
    try {
        $samples = (Get-Counter "\GPU Process Memory(pid_${ProcessId}_*)\Dedicated Usage" -ErrorAction Stop).CounterSamples
        return [math]::Round(($samples | Measure-Object -Property CookedValue -Sum).Sum / 1MB)
    } catch {
        return $null
    }
}

# Start de engine, wacht tot hij sluit en geeft het hoogste videogeheugen terug dat onderweg gezien is.
function Invoke-Engine([string]$Executable, [string[]]$Arguments, [switch]$SampleGpuMemory) {
    $process = Start-Process -FilePath (Join-Path $binaries $Executable) -ArgumentList $Arguments -PassThru
    $deadline = (Get-Date).AddMinutes($TimeoutMinutes)
    $peak = $null
    while (-not $process.HasExited) {
        if ((Get-Date) -gt $deadline) {
            Stop-Process -Id $process.Id -Force
            throw "De meting liep langer dan $TimeoutMinutes minuten en is gestopt."
        }
        if ($SampleGpuMemory) {
            $now = Get-GpuMemoryMB $process.Id
            if ($null -ne $now -and ($null -eq $peak -or $now -gt $peak)) { $peak = $now }
        }
        Start-Sleep -Milliseconds 500
    }
    if ($process.ExitCode -ne 0) {
        Write-Warning "$Executable sloot af met code $($process.ExitCode)."
    }
    return $peak
}

"Zonder beeld: $Count personages, $Frames frames per fase."
$benchmarkLog = Join-Path $logs "UAFProefBenchmark.log"
Remove-Item $benchmarkLog -ErrorAction SilentlyContinue
Invoke-Engine "UnrealEditor-Cmd.exe" @(
    "`"$project`"",
    "`"-ExecCmds=RR.UAFProef.Benchmark $Count $Frames quit`"",
    "-unattended", "-nopause", "-nullrhi", "-nosound", "-nosplash",
    "`"-abslog=$benchmarkLog`""
) | Out-Null

$benchmark = @(Read-Results $benchmarkLog "BENCHMARK")
$benchmark | Format-Table -AutoSize
# Elke variant moet er staan, met al zijn personages en op elk een montage. Anders is er iets anders gemeten dan bedoeld.
foreach ($variant in $variants) {
    $row = $benchmark | Where-Object { $_.variant -eq $variant }
    if (-not $row) {
        throw "Geen resultaat voor $variant. Bekijk $benchmarkLog."
    }
    if ([int]$row.personages -ne $Count -or [int]$row.montages -ne $Count) {
        throw "$variant mat $($row.personages) personages en $($row.montages) montages in plaats van $Count. Bekijk $benchmarkLog."
    }
}

if ($SkipArena) { return }

"Met beeld (venster van 1280 x 720): $Count personages, $Frames frames per meting."
$arena = @()
try {
    foreach ($variant in $variants) {
        foreach ($place in "", "achter") {
            $label = if ($place) { "achter" } else { "voor" }
            $arenaLog = Join-Path $logs "UAFProefArena-$variant-$label.log"
            Remove-Item $arenaLog -ErrorAction SilentlyContinue
            $peak = Invoke-Engine "UnrealEditor.exe" @(
                "`"$project`"", "/Game/ThirdPerson/Lvl_ThirdPerson",
                "-game", "-windowed", "-ResX=1280", "-ResY=720", "-nosound", "-nosplash", "-unattended",
                "`"-ExecCmds=RR.UAFProef.Arena $variant $Count $Frames $place quit`"",
                "`"-abslog=$arenaLog`""
            ) -SampleGpuMemory

            $result = Read-Results $arenaLog "ARENA" | Select-Object -First 1
            if (-not $result -or [int]$result.personages -ne $Count) {
                throw "Geen geldig resultaat voor $variant ($label). Bekijk $arenaLog."
            }
            $arena += $result | Add-Member -NotePropertyName "vram_mb" -NotePropertyValue $(if ($null -ne $peak) { $peak } else { "onbekend" }) -PassThru
        }
    }
} finally {
    # Ook na een fout tonen wat er al gemeten is.
    $arena | Format-Table -AutoSize
}
