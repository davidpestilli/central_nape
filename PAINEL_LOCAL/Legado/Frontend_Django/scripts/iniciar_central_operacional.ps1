$ErrorActionPreference = "Stop"

$panelRoot = (Resolve-Path (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) "..\..\..")).Path
$pythonExe = Join-Path $panelRoot ".venv\Scripts\python.exe"
$managePy = Join-Path $panelRoot "manage.py"
$url = "http://127.0.0.1:8787/legado/"
$stdoutLog = Join-Path $panelRoot "central_operacional.out.log"
$stderrLog = Join-Path $panelRoot "central_operacional.err.log"

if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw "Python da central não encontrado em '$pythonExe'."
}

if (-not (Test-Path -LiteralPath $managePy)) {
    throw "manage.py não encontrado em '$managePy'."
}

$process = Start-Process `
    -FilePath $pythonExe `
    -ArgumentList $managePy, "runserver", "127.0.0.1:8787" `
    -WorkingDirectory $panelRoot `
    -WindowStyle Hidden `
    -RedirectStandardOutput $stdoutLog `
    -RedirectStandardError $stderrLog `
    -PassThru

for ($i = 0; $i -lt 15; $i++) {
    Start-Sleep -Seconds 1
    try {
        Invoke-WebRequest -UseBasicParsing $url | Out-Null
        break
    }
    catch {
        if ($process.HasExited) {
            $stderr = if (Test-Path -LiteralPath $stderrLog) { Get-Content -LiteralPath $stderrLog -Raw } else { "" }
            throw "A central não conseguiu permanecer em execução.`n$stderr"
        }
    }
}

Start-Process $url

Write-Host "Central Operacional NAPE iniciada em $url"
