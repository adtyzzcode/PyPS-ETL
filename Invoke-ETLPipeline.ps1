[CmdletBinding()]
param(
    [string]$ApiUrl = "https://data.bmkg.go.id/DataMKG/TEWS/gempaterkini.json",
    [string]$RawDir = ".\data\raw",
    [string]$DbPath = ".\data\processed\bmkg_quakes.db",
    [string]$LogDir = ".\logs"
)

$ErrorActionPreference = "Stop"
$stamp = (Get-Date).ToString("yyyyMMdd_HHmmss")
$logFile = Join-Path $LogDir "etl_$stamp.log"

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] [$Level] $Message"
    Add-Content -Path $logFile -Value $line
    Write-Host $line -ForegroundColor $(if ($Level -eq "ERROR") { "Red" } elseif ($Level -eq "SUCCESS") { "Green" } else { "Cyan" })
}

try {
    Write-Log "Memulai PyPS-ETL Pipeline..."

    # 1. EXTRACT: Tarik JSON dari API BMKG
    $rawFile = Join-Path $RawDir "bmkg_raw_$stamp.json"
    Write-Log "Mengunduh data dari $ApiUrl..."
    $response = Invoke-RestMethod -Uri $ApiUrl -Method Get -TimeoutSec 15
    $response | ConvertTo-Json -Depth 6 | Set-Content -Path $rawFile -Encoding UTF8
    Write-Log "Data mentah tersimpan di $rawFile" "SUCCESS"

    # 2. TRANSFORM & LOAD: Jalankan validasi Pydantic & simpan ke SQLite
    Write-Log "Menjalankan validasi Pydantic dan load ke SQLite..."
    .\.venv\Scripts\python.exe ".\src\etl_processor.py" $rawFile $DbPath

    if ($LASTEXITCODE -ne 0) {
        throw "Proses Python gagal dengan exit code $LASTEXITCODE"
    }

    Write-Log "Pipeline ETL selesai dengan sukses (Exit Code: 0)." "SUCCESS"
}
catch {
    Write-Log "Pipeline gagal: $_" "ERROR"
    exit 1
}


