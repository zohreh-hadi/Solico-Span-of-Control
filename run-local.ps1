param(
    [Parameter(Mandatory=$true, Position=0)]
    [string]$WorkbookPath,
    [switch]$ShareOnLan,
    [ValidateRange(1,65535)]
    [int]$Port = 8501
)
$ErrorActionPreference = "Stop"
$resolved = (Resolve-Path -LiteralPath $WorkbookPath).Path
if (-not (Test-Path -LiteralPath $resolved -PathType Leaf)) {
    throw "Workbook file not found: $WorkbookPath"
}
$env:OD_DATA_WORKBOOK = $resolved
$address = if ($ShareOnLan) { "0.0.0.0" } else { "127.0.0.1" }
Write-Host "Workbook: $resolved"
Write-Host "Listening on $address`:$Port"
if ($ShareOnLan) {
    Write-Warning "LAN sharing is enabled. Other devices that can reach this host may access HR data. Use only an IT-approved protected host/network; do not expose this app publicly."
}
python -m streamlit run (Join-Path $PSScriptRoot "app.py") --server.address $address --server.port $Port
