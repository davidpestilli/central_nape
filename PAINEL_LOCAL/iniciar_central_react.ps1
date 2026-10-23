$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.Windows.Forms

$panelRootForLib = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRootForLib = Split-Path -Parent $panelRootForLib
$toolchainLibPath = Join-Path $repoRootForLib "FERRAMENTAS\lib_nape_local_toolchain.ps1"
if (-not (Test-Path -LiteralPath $toolchainLibPath)) {
    throw "Biblioteca de toolchain nao encontrada em '$toolchainLibPath'."
}
. $toolchainLibPath

function Stop-Listeners {
    param(
        [int[]] $Ports
    )

    foreach ($port in $Ports) {
        $connections = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
        if (-not $connections) {
            continue
        }

        $processIds = $connections | Select-Object -ExpandProperty OwningProcess -Unique
        foreach ($procId in $processIds) {
            Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
        }
    }
}

function Wait-Url {
    param(
        [string] $Url,
        [int] $Attempts = 40
    )

    for ($index = 0; $index -lt $Attempts; $index++) {
        Start-Sleep -Seconds 1
        try {
            Invoke-WebRequest -UseBasicParsing $Url -TimeoutSec 10 | Out-Null
            return $true
        }
        catch {
        }
    }

    return $false
}

try {
    $panelRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
    $frontendRoot = Join-Path $panelRoot "frontend"
    $pythonExe = Join-Path $panelRoot ".venv\Scripts\python.exe"
    $managePy = Join-Path $panelRoot "manage.py"
    $repoRoot = Split-Path -Parent $panelRoot
    $npmCmd = Ensure-NpmCmd -RepoRoot $repoRoot -AllowInstall
    $backendUrl = "http://127.0.0.1:8787/api/ping/"
    $frontendUrl = "http://127.0.0.1:5173/"
    $frontendHealthUrl = "http://127.0.0.1:5173/@vite/client"
    $backendRuntimeLog = Join-Path $panelRoot "central_react_backend_runtime.log"
    $frontendRuntimeLog = Join-Path $panelRoot "central_react_frontend_runtime.log"
    $launcherLog = Join-Path $panelRoot "central_react_launcher.log"

    "Inicio: $(Get-Date -Format s)" | Set-Content -LiteralPath $launcherLog -Encoding UTF8

    $venvPath = Join-Path $panelRoot ".venv"
    if (-not (Test-Python311VenvReady -VenvPath $venvPath)) {
        throw "A virtualenv Python 3.11 da central nao esta pronta nesta maquina. Execute recriar_ambiente_nape_local.bat na raiz do projeto para reparar o ambiente local."
    }

    if (-not (Test-Path -LiteralPath $pythonExe)) {
        throw "Python da central nao encontrado em '$pythonExe'."
    }

    if (-not (Test-Path -LiteralPath $managePy)) {
        throw "manage.py nao encontrado em '$managePy'."
    }

    if (-not (Test-Path -LiteralPath $frontendRoot)) {
        throw "Pasta do frontend React nao encontrada em '$frontendRoot'."
    }

    Stop-Listeners -Ports @(5173, 5174, 5175, 5176, 5177, 5178, 5179, 5180, 8787)
    Start-Sleep -Seconds 2

    Start-Process `
        -FilePath (Join-Path $env:WINDIR "System32\cmd.exe") `
        -ArgumentList "/c", "cd /d $panelRoot && .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8787 > central_react_backend_runtime.log 2>&1" `
        -WorkingDirectory $panelRoot `
        -WindowStyle Hidden | Out-Null

    if (-not (Wait-Url -Url $backendUrl)) {
        $backendLog = if (Test-Path -LiteralPath $backendRuntimeLog) { Get-Content -LiteralPath $backendRuntimeLog -Raw } else { "" }
        throw "O backend Django da central React nao respondeu em $backendUrl.`n$backendLog"
    }

    Start-Process `
        -FilePath (Join-Path $env:WINDIR "System32\cmd.exe") `
        -ArgumentList "/c", "cd /d $frontendRoot && `"$npmCmd`" run dev -- --host 127.0.0.1 --port 5173 > ..\central_react_frontend_runtime.log 2>&1" `
        -WorkingDirectory $frontendRoot `
        -WindowStyle Hidden | Out-Null

    if (-not (Wait-Url -Url $frontendHealthUrl)) {
        $frontendLog = if (Test-Path -LiteralPath $frontendRuntimeLog) { Get-Content -LiteralPath $frontendRuntimeLog -Raw } else { "" }
        throw "A central React nao respondeu em $frontendHealthUrl.`n$frontendLog"
    }

    Add-Content -LiteralPath $launcherLog -Value "Sucesso: $(Get-Date -Format s)"
    Start-Process $frontendUrl
}
catch {
    $message = $_.Exception.Message
    try {
        Add-Content -LiteralPath (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) "central_react_launcher.log") -Value "Erro: $message"
    }
    catch {
    }
    [System.Windows.Forms.MessageBox]::Show(
        "$message`n`nVeja tambem o arquivo central_react_launcher.log na pasta PAINEL_LOCAL.",
        "Falha ao abrir a Central React",
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Error
    ) | Out-Null
    exit 1
}
