<#
.SYNOPSIS
  اجرای محلی Streamlit روی 127.0.0.1 و انتشار آن با Cloudflare Tunnel.

.DESCRIPTION
  این اسکریپت فقط روی همین ماشین اجرا می‌شود و هیچ DNS یا Billing
  ابری را بدون لاگین کاربر تغییر نمی‌دهد. برای تونل سریع (آدرس موقت)
  نیازی به دامنه نیست؛ برای تونل نام‌دار باید قبلاً با
  `cloudflared tunnel login` وارد Cloudflare شده باشید و مسیر DNS
  را طبق docs/CLOUDFLARE_TUNNEL_FA.md ساخته باشید.

.PARAMETER Port
  پورت محلی Streamlit (پیش‌فرض 8502؛ با start.bat هم‌خوان است).

.PARAMETER TunnelName
  نام تونل نام‌دار؛ وقتی Hostname خالی است نادیده گرفته می‌شود.

.PARAMETER Hostname
  اگر پر شود، تونل نام‌دار برای همین نام میزبان اجرا می‌شود؛
  اگر خالی باشد از حالت تونل سریع با آدرس موقت استفاده می‌شود.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/cloudflare_tunnel.ps1
  powershell -ExecutionPolicy Bypass -File scripts/cloudflare_tunnel.ps1 -Hostname ac.example.com -TunnelName horus-ac
#>
[CmdletBinding()]
param(
    [int]$Port = 8502,
    [string]$TunnelName = "horus-ac",
    [string]$Hostname = ""
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$StreamlitExe = Join-Path $ProjectRoot ".venv\Scripts\streamlit.exe"
$AppPy = Join-Path $ProjectRoot "app.py"
$LocalUrl = "http://127.0.0.1:$Port"

if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue)) {
    Write-Host "cloudflared پیدا نشد. نصب با winget:" -ForegroundColor Yellow
    Write-Host "  winget install --id Cloudflare.cloudflared -e"
    Write-Host "پس از نصب، ترمینال را ببندید و باز کنید و دوباره اجرا کنید."
    exit 2
}

if (-not (Test-Path -LiteralPath $StreamlitExe)) {
    Write-Host ".venv پیدا نشد؛ ابتدا محیط را بسازید:" -ForegroundColor Yellow
    Write-Host "  python -m venv .venv"
    Write-Host "  .venv\Scripts\python.exe -m pip install -r requirements.txt"
    exit 2
}

function Test-LocalPort {
    param([int]$CheckPort)
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $async = $client.BeginConnect("127.0.0.1", $CheckPort, $null, $null)
        if (-not $async.AsyncWaitHandle.WaitOne(500)) { return $false }
        $client.EndConnect($async)
        return $true
    }
    catch {
        return $false
    }
    finally {
        $client.Close()
    }
}

$streamlitProcess = $null
if (Test-LocalPort -CheckPort $Port) {
    Write-Host "Streamlit روی $LocalUrl در حال اجراست؛ از همان استفاده می‌شود."
}
else {
    Write-Host "Streamlit شروع می‌شود: $LocalUrl"
    $streamlitProcess = Start-Process `
        -FilePath $StreamlitExe `
        -ArgumentList @("run", $AppPy, "--server.port", "$Port", "--server.address", "127.0.0.1") `
        -WorkingDirectory $ProjectRoot `
        -PassThru
    $deadline = (Get-Date).AddSeconds(60)
    while (-not (Test-LocalPort -CheckPort $Port) -and (Get-Date) -lt $deadline) {
        Start-Sleep -Milliseconds 500
    }
    if (-not (Test-LocalPort -CheckPort $Port)) {
        Write-Host "Streamlit در مهلت ۶۰ ثانیه بالا نیامد؛ خروجی ترمینال را بررسی کنید." -ForegroundColor Red
        exit 1
    }
}

try {
    if ([string]::IsNullOrWhiteSpace($Hostname)) {
        Write-Host "تونل سریع با آدرس موقت ساخته می‌شود (بدون دامنه و بدون Billing):"
        Write-Host "  cloudflared tunnel --url $LocalUrl"
        Write-Host "آدرس عمومی را از خروجی cloudflared کپی کنید. با بستن این پنجره تونل تمام می‌شود."
        & cloudflared tunnel --url $LocalUrl
    }
    else {
        Write-Host "تونل نام‌دار '$TunnelName' برای $Hostname اجرا می‌شود."
        Write-Host "پیش‌نیاز: cloudflared tunnel login و ساخت route طبق docs/CLOUDFLARE_TUNNEL_FA.md"
        & cloudflared tunnel run $TunnelName
    }
}
finally {
    if ($null -ne $streamlitProcess -and -not $streamlitProcess.HasExited) {
        Write-Host "Streamlit شروع‌شده توسط این اسکریپت متوقف می‌شود..."
        Stop-Process -Id $streamlitProcess.Id -ErrorAction SilentlyContinue
    }
}
