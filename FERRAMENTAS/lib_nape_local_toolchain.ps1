function Get-NapeLocalNodeRuntimeCandidates {
    param(
        [string] $RepoRoot
    )

    if (-not $RepoRoot) {
        return @()
    }

    $runtimeRoot = Join-Path $RepoRoot "FERRAMENTAS\runtime"
    if (-not (Test-Path -LiteralPath $runtimeRoot)) {
        return @()
    }

    $candidates = @()
    foreach ($directory in Get-ChildItem -LiteralPath $runtimeRoot -Directory -ErrorAction SilentlyContinue) {
        $npmPath = Join-Path $directory.FullName "npm.cmd"
        if (Test-Path -LiteralPath $npmPath) {
            $candidates += $npmPath
        }
    }

    return $candidates
}

function Update-NapeProcessPathFromWindows {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $combined = @()
    if ($machinePath) { $combined += $machinePath }
    if ($userPath) { $combined += $userPath }
    if ($combined.Count -gt 0) {
        $env:Path = ($combined -join ";")
    }
}

function Write-NapeToolchainStep {
    param([string] $Message)
    Write-Host "[TOOLCHAIN] $Message"
}

function Resolve-NpmCmd {
    param(
        [string] $RepoRoot = ""
    )

    $candidates = @()
    $candidates += Get-NapeLocalNodeRuntimeCandidates -RepoRoot $RepoRoot

    $defaultPath = Join-Path $env:ProgramFiles "nodejs\npm.cmd"
    if (Test-Path -LiteralPath $defaultPath) {
        $candidates += $defaultPath
    }

    $command = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if ($command -and $command.Source) {
        $candidates += $command.Source
    }

    $whereMatches = & where.exe npm.cmd 2>$null
    if ($whereMatches) {
        $candidates += @($whereMatches)
    }

    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (Test-Path -LiteralPath $candidate) {
            return $candidate
        }
    }

    return $null
}

function Invoke-NapeNodeWingetInstall {
    $wingetCmd = Get-Command winget.exe -ErrorAction SilentlyContinue
    if (-not $wingetCmd) {
        return $false
    }

    & $wingetCmd.Source install `
        --id OpenJS.NodeJS.LTS `
        -e `
        --accept-package-agreements `
        --accept-source-agreements `
        --disable-interactivity | Out-Host

    Update-NapeProcessPathFromWindows
    return $true
}

function Install-NapePortableNodeRuntime {
    param(
        [Parameter(Mandatory = $true)]
        [string] $RepoRoot
    )

    $runtimeRoot = Join-Path $RepoRoot "FERRAMENTAS\runtime"
    New-Item -ItemType Directory -Path $runtimeRoot -Force | Out-Null

    $indexUrl = "https://nodejs.org/dist/index.json"
    $index = Invoke-RestMethod -Uri $indexUrl -Method Get
    $ltsRelease = $index | Where-Object { $_.lts -ne $false } | Select-Object -First 1
    if (-not $ltsRelease) {
        throw "Nao foi possivel identificar a versao LTS do Node.js em $indexUrl."
    }

    $version = [string] $ltsRelease.version
    $zipName = "node-$version-win-x64.zip"
    $downloadUrl = "https://nodejs.org/dist/$version/$zipName"
    $targetDir = Join-Path $runtimeRoot ("node-{0}-win-x64" -f $version.TrimStart("v"))
    $npmPath = Join-Path $targetDir "npm.cmd"
    if (Test-Path -LiteralPath $npmPath) {
        return $npmPath
    }

    $tempZip = Join-Path ([System.IO.Path]::GetTempPath()) ("nape-node-{0}.zip" -f ([guid]::NewGuid().ToString("N")))
    try {
        Write-NapeToolchainStep "Baixando Node.js LTS $version de nodejs.org..."
        Invoke-WebRequest -Uri $downloadUrl -OutFile $tempZip -UseBasicParsing

        $tempExtract = Join-Path ([System.IO.Path]::GetTempPath()) ("nape-node-{0}" -f ([guid]::NewGuid().ToString("N")))
        New-Item -ItemType Directory -Path $tempExtract -Force | Out-Null
        try {
            Expand-Archive -LiteralPath $tempZip -DestinationPath $tempExtract -Force
            $expandedRoot = Get-ChildItem -LiteralPath $tempExtract -Directory | Select-Object -First 1
            if (-not $expandedRoot) {
                throw "O pacote baixado de Node.js nao contem uma pasta raiz esperada."
            }

            if (Test-Path -LiteralPath $targetDir) {
                Remove-Item -LiteralPath $targetDir -Recurse -Force
            }

            Move-Item -LiteralPath $expandedRoot.FullName -Destination $targetDir
        }
        finally {
            if (Test-Path -LiteralPath $tempExtract) {
                Remove-Item -LiteralPath $tempExtract -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
    }
    finally {
        if (Test-Path -LiteralPath $tempZip) {
            Remove-Item -LiteralPath $tempZip -Force -ErrorAction SilentlyContinue
        }
    }

    if (-not (Test-Path -LiteralPath $npmPath)) {
        throw "A instalacao portatil do Node.js nao gerou npm.cmd em '$npmPath'."
    }

    Set-Content -LiteralPath (Join-Path $runtimeRoot "NODE_RUNTIME.txt") -Encoding UTF8 -Value @(
        "source=nodejs.org"
        "version=$version"
        "installed_at=$(Get-Date -Format s)"
        "path=$targetDir"
    )

    return $npmPath
}

function Ensure-NpmCmd {
    param(
        [Parameter(Mandatory = $true)]
        [string] $RepoRoot,
        [switch] $AllowInstall
    )

    $npmCmd = Resolve-NpmCmd -RepoRoot $RepoRoot
    if ($npmCmd) {
        return $npmCmd
    }

    if (-not $AllowInstall) {
        throw "npm.cmd nao encontrado. Execute recriar_ambiente_nape_local.bat na raiz do projeto para instalar o Node.js automaticamente."
    }

    Write-NapeToolchainStep "Node.js/npm nao encontrado. Tentando instalar via winget (OpenJS.NodeJS.LTS)..."
    if (Invoke-NapeNodeWingetInstall) {
        $npmCmd = Resolve-NpmCmd -RepoRoot $RepoRoot
        if ($npmCmd) {
            Write-NapeToolchainStep "Node.js/npm disponivel em '$npmCmd'."
            return $npmCmd
        }
    }

    Write-NapeToolchainStep "winget indisponivel ou sem sucesso. Instalando Node.js LTS portatil em FERRAMENTAS\runtime..."
    Install-NapePortableNodeRuntime -RepoRoot $RepoRoot | Out-Null
    $npmCmd = Resolve-NpmCmd -RepoRoot $RepoRoot
    if ($npmCmd) {
        Write-NapeToolchainStep "Node.js/npm portatil disponivel em '$npmCmd'."
        return $npmCmd
    }

    throw "Nao foi possivel instalar ou localizar npm.cmd. Instale o Node.js LTS manualmente (nodejs.org ou winget install OpenJS.NodeJS.LTS) e execute recriar_ambiente_nape_local.bat."
}

function Test-Python311VenvReady {
    param(
        [string] $VenvPath
    )

    if (-not $VenvPath) {
        return $false
    }

    $pythonExe = Join-Path $VenvPath "Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $pythonExe)) {
        return $false
    }

    $pyvenvCfg = Join-Path $VenvPath "pyvenv.cfg"
    if (Test-Path -LiteralPath $pyvenvCfg) {
        foreach ($line in Get-Content -LiteralPath $pyvenvCfg -Encoding UTF8) {
            if ($line -match '^\s*(home|executable)\s*=\s*(.+)\s*$') {
                $configuredPath = $Matches[2].Trim().Trim('"')
                if ($configuredPath -and -not (Test-Path -LiteralPath $configuredPath)) {
                    return $false
                }
            }
        }
    }

    $oldPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $versionOutput = (& $pythonExe --version 2>&1 | Out-String).Trim()
        return ($LASTEXITCODE -eq 0) -and ($versionOutput -match '^Python 3\.11\.')
    }
    finally {
        $ErrorActionPreference = $oldPreference
    }
}

function Invoke-NpmInDirectory {
    param(
        [string] $NpmCmd,
        [string] $WorkingDirectory,
        [string[]] $Arguments
    )

    if (-not $NpmCmd) {
        throw "npm.cmd nao foi informado."
    }

    if (-not (Test-Path -LiteralPath $WorkingDirectory)) {
        throw "Pasta de trabalho nao encontrada em '$WorkingDirectory'."
    }

    $nodeRoot = Split-Path -Parent $NpmCmd
    $envPath = $env:PATH
    if ($nodeRoot -and ($envPath -notlike "*$nodeRoot*")) {
        $env:PATH = "$nodeRoot;$envPath"
    }

    Push-Location -LiteralPath $WorkingDirectory
    try {
        & $NpmCmd @Arguments
        if ($LASTEXITCODE -ne 0) {
            throw "Comando npm falhou com codigo $LASTEXITCODE."
        }
    }
    finally {
        Pop-Location
        $env:PATH = $envPath
    }
}
