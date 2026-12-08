# Regenera config.ini (e CA CRCJud) na copia ajustada informada ou na versao ativa.
# Watcher: APP (ambientes=app). Atlas: ambiente=prd + [mysql_avipe_prd] alias local do espelho.
# local_watcher_principal em nape_local.config.json -> [watcher] local_principal (preferidos sem Easy Auth).
param(
    [string] $AjustadoPath = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$configPath = Join-Path $root "nape_local.config.json"
$overlayRoot = Join-Path $root "RECRIACAO\MODELO_LOCAL\nape-api-overlay"
. (Join-Path $root "FERRAMENTAS\lib_nape_local_config.ps1")

$config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json

if (-not $AjustadoPath) {
    $activeFile = Join-Path $root "ATIVOS\VERSAO_ATIVA.txt"
    $map = @{}
    foreach ($line in Get-Content -LiteralPath $activeFile) {
        if ($line -match "^\s*([^=]+)=(.*)\s*$") {
            $map[$matches[1].Trim()] = $matches[2].Trim()
        }
    }
    $AjustadoPath = $map["CAMINHO"]
}

if (-not $AjustadoPath -or -not (Test-Path -LiteralPath $AjustadoPath)) {
    throw "Caminho ajustado invalido: '$AjustadoPath'"
}

$result = Ensure-LocalRuntimeConfig -Config $config -TargetPath $AjustadoPath -OverlayRoot $overlayRoot
Write-Host "config.ini regenerado: $($result.TargetPath) (fonte: $(Split-Path -Leaf $result.SourcePath))"
