<#
.SYNOPSIS
    Radioss 2026.1 Forklift Overhead Guard (GB/T 5143-2026) Starter Check & Queue Batch Runner
.DESCRIPTION
    1. Automatically locates Altair 2026.1 / 2026 / 2025 / 2024 radioss.bat;
    2. Runs -starter first and gates every job via tools/radioss_audit.py --check-out;
    3. Only submits Engine (-nt <Cores>) when Starter has 0 errors;
    4. Runs full post-solve audit (.out + T01) upon completion.
.EXAMPLE
    .\tools\run_batch.ps1 -SimDir .\projects\ohg_impact -StarterOnly
    .\tools\run_batch.ps1 -SimDir .\projects\ohg_doe -Cores 8
#>
param(
    [Parameter(Mandatory=$true)]
    [string]$SimDir,
    [string]$RadiossBat = "",
    [int]$Cores = 8,
    [switch]$StarterOnly
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$AuditPy = Join-Path $ScriptDir "radioss_audit.py"
$AbsSimDir = Resolve-Path $SimDir

if (-not $RadiossBat) {
    $Candidates = @(
        "D:\Program Files\Altair\2026.1\hwsolvers\scripts\radioss.bat",
        "C:\Program Files\Altair\2026.1\hwsolvers\scripts\radioss.bat",
        "D:\Program Files\Altair\2026\hwsolvers\scripts\radioss.bat",
        "C:\Program Files\Altair\2026\hwsolvers\scripts\radioss.bat",
        "D:\Program Files\Altair\2025\hwsolvers\scripts\radioss.bat",
        "C:\Program Files\Altair\2025\hwsolvers\scripts\radioss.bat",
        "D:\Program Files\Altair\2024\hwsolvers\scripts\radioss.bat",
        "C:\Program Files\Altair\2024\hwsolvers\scripts\radioss.bat"
    )
    foreach ($c in $Candidates) {
        if (Test-Path $c) {
            $RadiossBat = $c
            break
        }
    }
}

if (-not $RadiossBat -or -not (Test-Path $RadiossBat)) {
    Write-Warning "Altair radioss.bat was not found automatically."
    Write-Host "Pass -RadiossBat 'X:\Program Files\Altair\2026.1\hwsolvers\scripts\radioss.bat'"
    exit 1
}

Write-Host "Using Radioss: $RadiossBat (threads: $Cores)" -ForegroundColor Cyan

$StarterFiles = Get-ChildItem -Path $AbsSimDir -Recurse -Filter "*_0000.rad" | Sort-Object FullName
if ($StarterFiles.Count -eq 0) {
    Write-Error "No *_0000.rad files found under $AbsSimDir"
    exit 1
}

foreach ($rad in $StarterFiles) {
    $caseDir = $rad.DirectoryName
    $radName = $rad.Name
    $starterOut = Join-Path $caseDir ($rad.BaseName + ".out")

    Write-Host "`n============================================================" -ForegroundColor Cyan
    Write-Host ">>> Case: $radName  ($caseDir)" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan

    Push-Location $caseDir
    try {
        Write-Host "[1/3] Running Starter check (-starter)..." -ForegroundColor Yellow
        & $RadiossBat $radName -starter

        Write-Host "[2/3] Auditing Starter log ($starterOut)..." -ForegroundColor Yellow
        python $AuditPy --check-out $starterOut
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Starter check FAILED (errors found), skipping Engine: $radName"
            continue
        }

        if ($StarterOnly) {
            Write-Host "[SKIP Engine] -StarterOnly mode enabled." -ForegroundColor Green
            continue
        }

        Write-Host "[3/3] Submitting Radioss Engine (-nt $Cores)..." -ForegroundColor Green
        & $RadiossBat $radName -nt $Cores

        Write-Host "[POST] Auditing solved outputs (.out + T01)..." -ForegroundColor Yellow
        python $AuditPy --check-out $caseDir
        python $AuditPy --model-dir $caseDir
    }
    finally {
        Pop-Location
    }
}

Write-Host "`nAll queued Radioss batch tasks completed." -ForegroundColor Green
