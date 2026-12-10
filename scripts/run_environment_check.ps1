#!/usr/bin/env pwsh
# =============================================================================
# run_environment_check.ps1
# AC Energy Management v0.1 - Development environment check script
# Runs virtual environment check, package verification, tests, EPW validation
# This script makes NO system changes and installs NOTHING.
# =============================================================================

$ErrorActionPreference = "Continue"
$PROJECT_ROOT = (Get-Item -Path ".").FullName
$VENV_PYTHON = Join-Path $PROJECT_ROOT ".venv\Scripts\python.exe"
$REPORT_PATH = Join-Path $PROJECT_ROOT "reports\environment_check_report.md"

Write-Host "`n==========================================" -ForegroundColor Cyan
Write-Host " AC Energy Management - Environment Check" -ForegroundColor Cyan
Write-Host "==========================================`n" -ForegroundColor Cyan

function Write-Section {
    param([string]$Title)
    Write-Host "`n--- $Title ---" -ForegroundColor Yellow
}

function Write-OK {
    param([string]$Message)
    Write-Host "  [OK]  $Message" -ForegroundColor Green
}

function Write-WARN {
    param([string]$Message)
    Write-Host "  [!]   $Message" -ForegroundColor Yellow
}

function Write-FAIL {
    param([string]$Message)
    Write-Host "  [FAIL] $Message" -ForegroundColor Red
}

$reportLines = @()
$reportLines += "# AC Energy Management - Environment Check Report"
$reportLines += "Date: $(Get-Date -Format 'yyyy/MM/dd HH:mm:ss')"
$reportLines += "Project: $PROJECT_ROOT`n"

# 1. Check virtual environment
Write-Section "1. Virtual Environment (.venv)"
if (Test-Path -LiteralPath $VENV_PYTHON) {
    Write-OK "Virtual environment .venv exists"
    $reportLines += "OK: Virtual environment .venv exists"
} else {
    Write-FAIL "Virtual environment .venv not found"
    $reportLines += "FAIL: Virtual environment .venv not found"
    exit 1
}

# 2. Python version
Write-Section "2. Python Version"
$pyVersion = & $VENV_PYTHON --version 2>&1
Write-Host "  $pyVersion" -ForegroundColor Gray
$reportLines += "Python: $pyVersion"

# 3. pip version
$pipVersion = & $VENV_PYTHON -m pip --version 2>&1
Write-Host "  $pipVersion" -ForegroundColor Gray
$reportLines += "pip: $pipVersion"

# 4. Core packages
Write-Section "3. Core Packages"
$corePackages = @(@{name="numpy"; import="numpy"}, @{name="scipy"; import="scipy"}, @{name="pandas"; import="pandas"}, @{name="matplotlib"; import="matplotlib"}, @{name="plotly"; import="plotly"}, @{name="pydantic"; import="pydantic"}, @{name="PyYAML"; import="yaml"}, @{name="openpyxl"; import="openpyxl"})
foreach ($pkg in $corePackages) {
    $importName = $pkg.import
    $pkgName = $pkg.name
    $result = ""
    try {
        $result = & $VENV_PYTHON -c "import $importName; print(getattr($importName, '__version__', 'installed'))" 2>&1
    } catch {}
    if ($LASTEXITCODE -eq 0) {
        Write-OK "$pkgName : $result"
        $reportLines += "OK: $pkgName = $result"
    } else {
        Write-WARN "$pkgName : not installed"
        $reportLines += "MISSING: $pkgName"
    }
}

# 5. Optional packages
Write-Section "4. Optional Packages"
$optionalPackages = @(@{name="streamlit"; import="streamlit"}, @{name="pyserial"; import="serial"}, @{name="pymodbus"; import="pymodbus"}, @{name="esptool"; import="esptool"}, @{name="CoolProp"; import="CoolProp"}, @{name="psychrolib"; import="psychrolib"}, @{name="jupyterlab"; import="jupyterlab"})
foreach ($pkg in $optionalPackages) {
    $importName = $pkg.import
    $pkgName = $pkg.name
    $result = & $VENV_PYTHON -c "import $importName; print(getattr($importName, '__version__', 'installed'))" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-OK "$pkgName : $result"
        $reportLines += "OK(optional): $pkgName = $result"
    } else {
        Write-WARN "$pkgName : not installed (optional)"
        $reportLines += "MISSING(optional): $pkgName"
    }
}

# 6. Run tests
Write-Section "5. Running Tests"
$testLogPath = Join-Path $PROJECT_ROOT "reports\test_output.txt"
& $VENV_PYTHON -m pytest tests/ -v > $testLogPath 2>&1
$testExitCode = $LASTEXITCODE
Get-Content -LiteralPath $testLogPath | ForEach-Object { Write-Host "  $_" -ForegroundColor Gray }
if ($testExitCode -eq 0) {
    Write-OK "All tests passed"
    $reportLines += "OK: All tests passed"
} else {
    Write-FAIL "Some tests failed"
    $reportLines += "FAIL: Some tests failed"
}

# 7. EPW validation
Write-Section "6. EPW Weather Data Validation (Kashan)"
$epwPath = Join-Path $PROJECT_ROOT "weather\kashan_tmyx_2011_2025\IRN_ES_Kashan.407850_TMYx.2011-2025.epw"
if (Test-Path -LiteralPath $epwPath) {
    $epwSize = (Get-Item -LiteralPath $epwPath).Length
    Write-OK "EPW file exists ($epwSize bytes)"
    $reportLines += "OK: EPW file exists ($epwSize bytes)"

    $epwCheck = & $VENV_PYTHON -c "
from acsim.weather import load_kashan_weather
try:
    p = load_kashan_weather()
    print(f'records={len(p.records)}, errors={len(p._parse_errors)}')
    df = p.to_dataframe()
    print(f'columns={len(df.columns)}')
    print(f'temp_range={df.dry_bulb_c.min():.1f} to {df.dry_bulb_c.max():.1f} C')
except Exception as e:
    print(f'ERROR: {e}')
" 2>&1
    Write-Host $epwCheck -ForegroundColor Gray
    $reportLines += "EPW: $($epwCheck -join ' | ')"
} else {
    Write-FAIL "EPW file not found: $epwPath"
    $reportLines += "FAIL: EPW file not found"
}

# 8. Git status
Write-Section "7. Git Status"
if (Get-Command git -ErrorAction SilentlyContinue) {
    $gitStatus = git -C $PROJECT_ROOT status --short 2>&1
    if ($LASTEXITCODE -eq 0) {
        if ([string]::IsNullOrWhiteSpace($gitStatus)) {
            Write-OK "Git repository is clean"
            $reportLines += "OK: Git repository is clean"
        } else {
            Write-WARN "Uncommitted changes in Git repository"
            $reportLines += "WARN: Uncommitted changes in Git"
            $gitStatus | ForEach-Object { Write-Host "    $_" -ForegroundColor Gray }
        }
    } else {
        Write-WARN "Git repository not initialized"
        $reportLines += "WARN: Git repository not initialized"
    }
} else {
    Write-WARN "Git not installed"
    $reportLines += "MISSING: Git not installed"
}

# Generate report
$reportContent = $reportLines -join "`n"
New-Item -ItemType Directory -Path (Split-Path -Parent $REPORT_PATH) -Force | Out-Null
$reportContent | Out-File -FilePath $REPORT_PATH -Encoding utf8

Write-Host "`n==========================================" -ForegroundColor Cyan
Write-Host " Report saved to: $REPORT_PATH" -ForegroundColor Cyan
Write-Host "==========================================`n" -ForegroundColor Cyan

if ($testExitCode -eq 0 -and (Test-Path -LiteralPath $VENV_PYTHON)) {
    Write-OK "Environment check completed successfully." -ForegroundColor Green
} else {
    Write-FAIL "Environment check completed with errors above." -ForegroundColor Red
}