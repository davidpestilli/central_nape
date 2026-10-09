$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$runtimeDir = Join-Path $repoRoot "consultas\data\runtime"
$workerPidFile = Join-Path $runtimeDir "worker.pid"
$workerObitosPidFile = Join-Path $runtimeDir "worker_obitos.pid"
$panelPidFile = Join-Path $runtimeDir "panel.pid"

function Write-Step {
    param([string] $Message)
    Write-Host "[NAPE] $Message"
}

function Stop-ProcessFromPidFile {
    param(
        [string] $PidFile,
        [string] $Label
    )

    if (-not (Test-Path -LiteralPath $PidFile)) {
        Write-Step "$Label não estava registrado."
        return
    }

    $pidText = (Get-Content -LiteralPath $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
    $targetPid = 0
    if ([int]::TryParse($pidText, [ref] $targetPid)) {
        $proc = Get-Process -Id $targetPid -ErrorAction SilentlyContinue
        if ($null -ne $proc) {
            Stop-Process -Id $targetPid -Force -ErrorAction SilentlyContinue
            Write-Step "$Label encerrado (PID $targetPid)."
        } else {
            Write-Step "$Label já não estava em execução."
        }
    } else {
        Write-Step "PID inválido registrado para $Label."
    }

    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}

Stop-ProcessFromPidFile -PidFile $workerPidFile -Label "Worker (enderecos)"
Stop-ProcessFromPidFile -PidFile $workerObitosPidFile -Label "Worker (obitos)"
Stop-ProcessFromPidFile -PidFile $panelPidFile -Label "Painel"
