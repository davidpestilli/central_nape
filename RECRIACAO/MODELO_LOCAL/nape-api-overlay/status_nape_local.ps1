$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$runtimeDir = Join-Path $repoRoot "consultas\data\runtime"
$workerPidFile = Join-Path $runtimeDir "worker.pid"
$panelPidFile = Join-Path $runtimeDir "panel.pid"

function Show-Status {
    param(
        [string] $PidFile,
        [string] $Label
    )

    if (-not (Test-Path -LiteralPath $PidFile)) {
        Write-Host "${Label}: não registrado"
        return
    }

    $pidText = (Get-Content -LiteralPath $PidFile | Select-Object -First 1).Trim()
    $targetPid = 0
    if (-not [int]::TryParse($pidText, [ref] $targetPid)) {
        Write-Host "${Label}: PID inválido no arquivo"
        return
    }

    $proc = Get-Process -Id $targetPid -ErrorAction SilentlyContinue
    if ($null -eq $proc) {
        Write-Host "${Label}: parado (PID registrado: $targetPid)"
        return
    }

    Write-Host "${Label}: em execução (PID $targetPid)"
}

Show-Status -PidFile $workerPidFile -Label "Worker"
Show-Status -PidFile $panelPidFile -Label "Painel"
