$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
$logsDir = Join-Path $repoRoot "consultas\data"
$runtimeDir = Join-Path $logsDir "runtime"
$workerPidFile = Join-Path $runtimeDir "worker.pid"
$workerObitosPidFile = Join-Path $runtimeDir "worker_obitos.pid"
$panelPidFile = Join-Path $runtimeDir "panel.pid"
$sharedLog = Join-Path $logsDir "avipe.log"
$panelUrl = "http://127.0.0.1:5000/"
$environmentHelper = Join-Path $repoRoot "lib_nape_local_env.ps1"

if (Test-Path -LiteralPath $environmentHelper) {
    . $environmentHelper
    $napeLocalRoot = $repoRoot
    while ($napeLocalRoot -and -not (Test-Path -LiteralPath (Join-Path $napeLocalRoot "nape_local.config.json"))) {
        $napeLocalRoot = Split-Path -Parent $napeLocalRoot
    }
    if ($napeLocalRoot) {
        Import-NapeLocalEnvironment -Root $napeLocalRoot
    }
}

function Write-Step {
    param([string] $Message)
    Write-Host "[NAPE] $Message"
}

function Assert-File {
    param(
        [string] $Path,
        [string] $Label
    )

    if (-not (Test-Path -LiteralPath $Path)) {
        throw "$Label nao encontrado em '$Path'."
    }
}

function Get-ConfigPath {
    $candidates = @(
        (Join-Path $repoRoot "config.ini"),
        (Join-Path $repoRoot "config.hml.ini"),
        (Join-Path $repoRoot "config.ini.example")
    )

    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) {
            return $candidate
        }
    }

    throw "Nenhum arquivo de configuracao foi encontrado na pasta da versao local."
}

function Assert-AzureEnv {
    foreach ($required in @("AZURE_CLIENT_ID", "AZURE_TENANT_ID", "AZURE_CLIENT_SECRET")) {
        if (-not [Environment]::GetEnvironmentVariable($required, "Process")) {
            throw "A variavel de ambiente $required nao esta definida no Windows para esta sessao."
        }
    }
}

function Stop-ProcessFromPidFile {
    param(
        [string] $PidFile,
        [string] $Label
    )

    if (-not (Test-Path -LiteralPath $PidFile)) {
        return
    }

    $pidLine = Get-Content -LiteralPath $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -eq $pidLine) {
        Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
        return
    }

    $pidText = $pidLine.Trim()
    if (-not $pidText) {
        Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
        return
    }

    $targetPid = 0
    if (-not [int]::TryParse($pidText, [ref] $targetPid)) {
        Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
        return
    }

    $proc = Get-Process -Id $targetPid -ErrorAction SilentlyContinue
    if ($null -ne $proc) {
        Write-Step "Encerrando instancia anterior do $Label (PID $targetPid)..."
        Stop-Process -Id $targetPid -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 1
    }

    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}

function Save-PidFile {
    param(
        [string] $PidFile,
        [int] $ProcessId
    )

    Set-Content -LiteralPath $PidFile -Value $ProcessId -Encoding ascii
}

Assert-File -Path $pythonExe -Label "Python da virtualenv"
$configPath = Get-ConfigPath
Assert-File -Path $configPath -Label "Arquivo de configuracao"

New-Item -ItemType Directory -Path $logsDir -Force | Out-Null
New-Item -ItemType Directory -Path $runtimeDir -Force | Out-Null

Assert-AzureEnv
[Environment]::SetEnvironmentVariable("AVIPE_CONFIG_PATH", $configPath, "Process")
[Environment]::SetEnvironmentVariable("AVIPE_OTP_CHANNEL", "web", "Process")
[Environment]::SetEnvironmentVariable("AVIPE_LOG_PATH", $sharedLog, "Process")

Stop-ProcessFromPidFile -PidFile $workerPidFile -Label "worker"
Stop-ProcessFromPidFile -PidFile $workerObitosPidFile -Label "worker de obitos"
Stop-ProcessFromPidFile -PidFile $panelPidFile -Label "painel"

Write-Step "Iniciando worker (enderecos)..."
$worker = Start-Process `
    -FilePath $pythonExe `
    -ArgumentList "worker.py" `
    -WorkingDirectory $repoRoot `
    -WindowStyle Hidden `
    -PassThru
Save-PidFile -PidFile $workerPidFile -ProcessId $worker.Id

Write-Step "Iniciando worker de obitos..."
$workerObitos = Start-Process `
    -FilePath $pythonExe `
    -ArgumentList "worker_obitos.py" `
    -WorkingDirectory $repoRoot `
    -WindowStyle Hidden `
    -PassThru
Save-PidFile -PidFile $workerObitosPidFile -ProcessId $workerObitos.Id

Write-Step "Iniciando painel web..."
$panel = Start-Process `
    -FilePath $pythonExe `
    -ArgumentList "-m", "flask", "--app", "app", "run", "--host", "127.0.0.1", "--port", "5000" `
    -WorkingDirectory $repoRoot `
    -WindowStyle Hidden `
    -PassThru
Save-PidFile -PidFile $panelPidFile -ProcessId $panel.Id

$healthOk = $false
for ($attempt = 1; $attempt -le 10; $attempt++) {
    Start-Sleep -Seconds 2
    try {
        $response = Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:5000/health" -TimeoutSec 10
        if ($response.StatusCode -eq 200) {
            $healthOk = $true
            break
        }
    } catch {
        if ($attempt -eq 10) {
            $healthOk = $false
        }
    }
}

if (-not $healthOk) {
    Write-Step "O painel nao respondeu ao teste de saude."
    Write-Host "Confira o log compartilhado em:"
    Write-Host "  - $sharedLog"
    exit 1
}

Write-Step "Sistema iniciado com sucesso."
if ([Environment]::GetEnvironmentVariable("NAPE_SKIP_AUTO_OPEN", "Process") -ne "1") {
    Write-Step "Abrindo o painel no navegador..."
    Start-Process $panelUrl | Out-Null
}
Write-Host ""
Write-Host "Painel: $panelUrl"
Write-Host "Log compartilhado: $sharedLog"
Write-Host ""
Write-Host "Para parar tudo: .\parar_nape_local.bat"
