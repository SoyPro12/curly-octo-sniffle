<#
.SYNOPSIS
    Bouwt de editor-target en draait de Automation Tests headless. Sluit de Unreal Editor eerst als die dit project open heeft.

.EXAMPLE
    .\Tools\build-and-test.ps1
    .\Tools\build-and-test.ps1 -Filter RobotRoguelite.Combat.Targeting
#>
param(
    # Testfilter: alle tests waarvan het pad hiermee begint.
    [string]$Filter = "RobotRoguelite",
    # Slaat de build over en draait alleen de tests.
    [switch]$SkipBuild,
    # Na zoveel minuten wordt een hangende testrun gestopt.
    [int]$TimeoutMinutes = 15
)

$ErrorActionPreference = "Stop"

$repo = Split-Path -Parent $PSScriptRoot
$project = Join-Path $repo "RobotRoguelite.uproject"

# De engine is die uit het .uproject, tenzij UE_ROOT iets anders zegt.
$engine = $env:UE_ROOT
if (-not $engine) {
    $version = (Get-Content $project -Raw | ConvertFrom-Json).EngineAssociation
    $engine = Join-Path "C:\Program Files\Epic Games" "UE_$version"
}
if (-not (Test-Path (Join-Path $engine "Engine\Build\BatchFiles\Build.bat"))) {
    throw "Unreal Engine niet gevonden in '$engine'. Zet de omgevingsvariabele UE_ROOT op de engine-map."
}

if (-not $SkipBuild) {
    & (Join-Path $engine "Engine\Build\BatchFiles\Build.bat") RobotRogueliteEditor Win64 Development "-Project=$project" -WaitMutex -NoHotReloadFromIDE
    if ($LASTEXITCODE -ne 0) {
        throw "De build is mislukt (exit code $LASTEXITCODE)."
    }
}

$reports = Join-Path $repo "Saved\Automation\Reports"
$index = Join-Path $reports "index.json"
Remove-Item $index -ErrorAction SilentlyContinue

$editorArguments = @(
    "`"$project`"",
    "`"-ExecCmds=Automation RunTests $Filter; Quit`"",
    "-unattended", "-nopause", "-nullrhi", "-nosound", "-nosplash",
    "`"-ReportExportPath=$reports`""
)
$editor = Start-Process -FilePath (Join-Path $engine "Engine\Binaries\Win64\UnrealEditor-Cmd.exe") -ArgumentList $editorArguments -PassThru -WindowStyle Hidden
if (-not $editor.WaitForExit($TimeoutMinutes * 60 * 1000)) {
    Stop-Process -Id $editor.Id -Force
    throw "De testrun liep langer dan $TimeoutMinutes minuten en is gestopt. Bekijk Saved\Logs\RobotRoguelite.log."
}

if (-not (Test-Path $index)) {
    throw "Geen testrapport gevonden in $reports. Bekijk Saved\Logs\RobotRoguelite.log."
}

$report = Get-Content $index -Raw | ConvertFrom-Json
if (-not $report.tests -or $report.tests.Count -eq 0) {
    "Geen tests gevonden voor het filter '$Filter'."
    exit 1
}

foreach ($test in $report.tests) {
    "{0,-8} {1}" -f $test.state, $test.fullTestPath
    foreach ($entry in $test.entries) {
        if ($entry.event.type -ne "Info") {
            "         [{0}] {1}" -f $entry.event.type, $entry.event.message
        }
    }
}
""
"Geslaagd: {0}, met waarschuwingen: {1}, mislukt: {2}, niet gedraaid: {3}, duur: {4:N2} s" -f `
    $report.succeeded, $report.succeededWithWarnings, $report.failed, $report.notRun, $report.totalDuration

# Een test die niet gedraaid heeft of is blijven hangen, telt als mislukt.
$notPassed = @($report.tests | Where-Object { $_.state -ne "Success" })
if ($report.failed -gt 0 -or $report.notRun -gt 0 -or $notPassed.Count -gt 0) {
    exit 1
}
exit 0
