param(
    [switch] $IniciarAoFinal
)

$ErrorActionPreference = "Stop"

$recriacaoDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $recriacaoDir
$configPath = Join-Path $root "nape_local.config.json"
$versionsDir = Join-Path $root "VERSOES"
$ativosDir = Join-Path $root "ATIVOS"
$ferramentasDir = Join-Path $root "FERRAMENTAS"
$activeVersionFile = Join-Path $ativosDir "VERSAO_ATIVA.txt"
$pathsFile = Join-Path $ativosDir "CAMINHOS_UTEIS.md"
$generalMemoryPath = Join-Path $root "MEMORIA_GERAL.md"
$overlayRoot = Join-Path $recriacaoDir "MODELO_LOCAL\nape-api-overlay"
$panelRoot = Join-Path $root "PAINEL_LOCAL"
$configLibPath = Join-Path $root "FERRAMENTAS\lib_nape_local_config.ps1"
. $configLibPath
$envLibPath = Join-Path $root "FERRAMENTAS\lib_nape_local_env.ps1"
. $envLibPath
$toolchainLibPath = Join-Path $root "FERRAMENTAS\lib_nape_local_toolchain.ps1"
. $toolchainLibPath

function Write-Step {
    param([string] $Message)
    Write-Host "[RECRIACAO] $Message"
}

function Ensure-Dir {
    param([string] $Path)
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
}

function Assert-Path {
    param(
        [string] $Path,
        [string] $Label
    )
    if (-not (Test-Path -LiteralPath $Path)) {
        throw "$Label nao encontrado em '$Path'."
    }
}

function Load-Config {
    Assert-Path -Path $configPath -Label "Arquivo de configuracao"
    return Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
}

function Assert-AzureEnv {
    foreach ($required in @("AZURE_CLIENT_ID", "AZURE_TENANT_ID", "AZURE_CLIENT_SECRET")) {
        $value = [Environment]::GetEnvironmentVariable($required, "Process")
        if (-not $value) { $value = [Environment]::GetEnvironmentVariable($required, "User") }
        if (-not $value) { $value = [Environment]::GetEnvironmentVariable($required, "Machine") }
        if (-not $value) {
            throw "A variavel de ambiente $required nao esta definida no Windows."
        }
    }
}

function Get-GitArgsForAuth {
    param($Config)

    $patVar = [string] $Config.pat_env_var
    if (-not $patVar) { return @() }

    $pat = [Environment]::GetEnvironmentVariable($patVar, "Process")
    if (-not $pat) { $pat = [Environment]::GetEnvironmentVariable($patVar, "User") }
    if (-not $pat) { $pat = [Environment]::GetEnvironmentVariable($patVar, "Machine") }
    if (-not $pat) {
        throw "A variavel $patVar nao esta definida no Windows."
    }

    $username = [string] $Config.pat_username
    if (-not $username) { $username = "pat" }

    $pair = "{0}:{1}" -f $username, $pat
    $bytes = [System.Text.Encoding]::ASCII.GetBytes($pair)
    $header = "AUTHORIZATION: basic {0}" -f [Convert]::ToBase64String($bytes)
    return @("-c", "http.extraheader=$header")
}

function Invoke-GitCapture {
    param([string[]] $Arguments)

    $oldPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $output = & git @Arguments 2>&1
        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $oldPreference
    }

    return [pscustomobject]@{
        ExitCode = $exitCode
        Output   = ($output -join [Environment]::NewLine).Trim()
    }
}

function Get-RemoteHead {
    param($Config)

    $gitArgs = @()
    $gitArgs += Get-GitArgsForAuth -Config $Config
    $gitArgs += @("ls-remote", [string] $Config.repo_url, ("refs/heads/{0}" -f [string] $Config.branch))
    $result = Invoke-GitCapture -Arguments $gitArgs
    if ($result.ExitCode -ne 0) {
        throw "Nao foi possivel consultar o repositorio remoto.`n$($result.Output)"
    }
    return (($result.Output -split "\s+" | Select-Object -First 1).Trim())
}

function Get-CommitMetadata {
    param(
        $Config,
        [string] $Commit
    )

    $tempDir = Join-Path ([System.IO.Path]::GetTempPath()) ("nape-local-clone-" + [guid]::NewGuid().ToString("N"))
    Ensure-Dir -Path $tempDir
    try {
        $cloneArgs = @()
        $cloneArgs += Get-GitArgsForAuth -Config $Config
        $cloneArgs += @("clone", "--quiet", "--branch", [string] $Config.branch, "--single-branch", [string] $Config.repo_url, $tempDir)
        $clone = Invoke-GitCapture -Arguments $cloneArgs
        if ($clone.ExitCode -ne 0) {
            throw "Nao foi possivel baixar a copia temporaria do repositorio.`n$($clone.Output)"
        }

        $show = Invoke-GitCapture -Arguments @("-C", $tempDir, "show", "-s", "--date=iso", "--format=%H%n%cd%n%s", $Commit)
        if ($show.ExitCode -ne 0) {
            throw "Nao foi possivel obter metadados do commit remoto.`n$($show.Output)"
        }

        $parts = $show.Output -split "`r?`n"
        return [pscustomobject]@{
            Commit  = $parts[0].Trim()
            DateIso = $parts[1].Trim()
            Subject = (($parts | Select-Object -Skip 2) -join " ").Trim()
        }
    }
    finally {
        if (Test-Path -LiteralPath $tempDir) {
            Remove-Item -LiteralPath $tempDir -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

function Clone-BaseVersion {
    param(
        $Config,
        [string] $TargetPath
    )

    $gitArgs = @()
    $gitArgs += Get-GitArgsForAuth -Config $Config
    $gitArgs += @("clone", "--branch", [string] $Config.branch, "--single-branch", [string] $Config.repo_url, $TargetPath)
    $clone = Invoke-GitCapture -Arguments $gitArgs
    if ($clone.ExitCode -ne 0) {
        throw "Nao foi possivel clonar a copia base.`n$($clone.Output)"
    }
}

function Copy-DirectoryRobust {
    param(
        [string] $SourcePath,
        [string] $TargetPath
    )
    Ensure-Dir -Path $TargetPath
    $source = $SourcePath.TrimEnd("\")
    $target = $TargetPath.TrimEnd("\")
    $cmd = "robocopy `"$source`" `"$target`" /E /R:1 /W:1"
    cmd /c $cmd | Out-Null
}

function Apply-LocalRuntimeSupport {
    param(
        [string] $OverlayPath,
        [string] $TargetPath
    )

    Assert-Path -Path $OverlayPath -Label "Infraestrutura local"

    foreach ($name in @(
        "iniciar_nape_local.bat",
        "iniciar_nape_local.ps1",
        "parar_nape_local.bat",
        "parar_nape_local.ps1",
        "reiniciar_nape_local.bat",
        "status_nape_local.bat",
        "status_nape_local.ps1"
    )) {
        Copy-Item -LiteralPath (Join-Path $OverlayPath $name) -Destination (Join-Path $TargetPath $name) -Force
    }

    Copy-Item -LiteralPath $envLibPath -Destination (Join-Path $TargetPath "lib_nape_local_env.ps1") -Force
}

function Resolve-Python311 {
    $pyCmd = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($null -ne $pyCmd) {
        $pythonPath = (& $pyCmd.Source -3.11 -c "import sys; print(sys.executable)" 2>$null | Select-Object -Last 1)
        if ($LASTEXITCODE -eq 0 -and $pythonPath -and (Test-Path -LiteralPath $pythonPath)) {
            return $pythonPath.Trim()
        }
    }

    $pythonCmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($null -ne $pythonCmd) {
        $pythonPath = (& $pythonCmd.Source -c "import sys; print(sys.executable)" 2>$null | Select-Object -Last 1)
        $pythonVersion = & $pythonCmd.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
        if ($LASTEXITCODE -eq 0 -and $pythonVersion -eq "3.11" -and $pythonPath -and (Test-Path -LiteralPath $pythonPath)) {
            return $pythonPath.Trim()
        }
    }

    throw "Python 3.11 nao foi localizado."
}

function Ensure-Python311Venv {
    param(
        [string] $VenvPath,
        [string] $ProjectLabel
    )

    $pythonExe = Join-Path $VenvPath "Scripts\python.exe"
    $venvIsReady = Test-Python311VenvReady -VenvPath $VenvPath

    if (-not $venvIsReady) {
        $basePython = Resolve-Python311
        $venvArgs = @("-m", "venv")
        if (Test-Path -LiteralPath $VenvPath) {
            Write-Step "Reparando a virtualenv Python 3.11 de $ProjectLabel..."
            $venvArgs += "--upgrade"
        }
        else {
            Write-Step "Criando virtualenv Python 3.11 de $ProjectLabel..."
        }
        $venvArgs += $VenvPath
        & $basePython @venvArgs
        if ($LASTEXITCODE -ne 0) {
            throw "Nao foi possivel preparar a virtualenv Python 3.11 de $ProjectLabel."
        }
    }

    Assert-Path -Path $pythonExe -Label "Python da virtualenv de $ProjectLabel"
    $versionOutput = & $pythonExe --version 2>&1
    if ($LASTEXITCODE -ne 0 -or $versionOutput -notmatch '^Python 3\.11\.') {
        throw "A virtualenv de $ProjectLabel nao esta usando Python 3.11."
    }

    return $pythonExe
}

function Ensure-VenvAndRequirements {
    param([string] $AdjustedRepoPath)

    $venvPath = Join-Path $AdjustedRepoPath ".venv"
    $requirementsPath = Join-Path $AdjustedRepoPath "requirements.txt"
    Assert-Path -Path $requirementsPath -Label "requirements.txt"

    $pythonExe = Ensure-Python311Venv -VenvPath $venvPath -ProjectLabel "nape-api"

    Write-Step "Instalando dependencias..."
    & $pythonExe -m pip install -r $requirementsPath
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao instalar as dependencias do nape-api."
    }
}

function Ensure-ReactFrontendReady {
    param(
        [string] $ProjectRoot
    )

    $frontendRoot = Join-Path $ProjectRoot "frontend"
    $packageJson = Join-Path $frontendRoot "package.json"
    Assert-Path -Path $packageJson -Label "package.json do frontend React"

    $repoRoot = Split-Path -Parent $ProjectRoot
    $npmCmd = Ensure-NpmCmd -RepoRoot $repoRoot -AllowInstall

    $viteBin = Join-Path $frontendRoot "node_modules\.bin\vite.cmd"
    if (Test-Path -LiteralPath $viteBin) {
        Write-Step "Dependencias do frontend React ja estao instaladas."
        return
    }

    Write-Step "Instalando dependencias do frontend React..."
    $lockFile = Join-Path $frontendRoot "package-lock.json"
    if (Test-Path -LiteralPath $lockFile) {
        Invoke-NpmInDirectory -NpmCmd $npmCmd -WorkingDirectory $frontendRoot -Arguments @("ci")
    }
    else {
        Invoke-NpmInDirectory -NpmCmd $npmCmd -WorkingDirectory $frontendRoot -Arguments @("install")
    }

    Assert-Path -Path $viteBin -Label "vite do frontend React"
}

function Ensure-DjangoProjectReady {
    param(
        [string] $ProjectRoot,
        [string] $ProjectLabel
    )

    $requirementsPath = Join-Path $ProjectRoot "requirements.txt"
    $managePy = Join-Path $ProjectRoot "manage.py"
    Assert-Path -Path $requirementsPath -Label "requirements.txt de $ProjectLabel"
    Assert-Path -Path $managePy -Label "manage.py de $ProjectLabel"

    $venvPath = Join-Path $ProjectRoot ".venv"
    $pythonExe = Ensure-Python311Venv -VenvPath $venvPath -ProjectLabel $ProjectLabel

    Write-Step "Instalando dependencias de $ProjectLabel..."
    & $pythonExe -m pip install -r $requirementsPath
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao instalar as dependencias de $ProjectLabel."
    }

    Write-Step "Validando $ProjectLabel..."
    & $pythonExe $managePy check | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "A validacao de $ProjectLabel falhou."
    }

    Write-Step "Aplicando migracoes de $ProjectLabel..."
    & $pythonExe $managePy migrate | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "As migracoes de $ProjectLabel falharam."
    }
}

function Ensure-AvipePanelLatest {
    param($Config)

    $avipeRoot = [string] $Config.avipe_root_dir
    if (-not $avipeRoot) {
        $avipeRoot = Split-Path -Parent $root
    }

    $currentUserProfile = [System.IO.Path]::GetFullPath($env:USERPROFILE).TrimEnd("\")
    $configuredUserProfile = [System.IO.Path]::GetFullPath($avipeRoot).TrimEnd("\")
    if (
        $configuredUserProfile -match '^[A-Za-z]:\\Users\\[^\\]+(?:\\.*)?$' -and
        -not (
            $configuredUserProfile.Equals(
                $currentUserProfile,
                [System.StringComparison]::OrdinalIgnoreCase
            ) -or
            $configuredUserProfile.StartsWith(
                "$currentUserProfile\",
                [System.StringComparison]::OrdinalIgnoreCase
            )
        )
    ) {
        Write-Step "AVIPE Painel nao preparado: avipe_root_dir aponta para o perfil de outro usuario do Windows. Atualize esse caminho quando configurar a integracao AVIPE nesta maquina."
        return ""
    }

    Ensure-Dir -Path $avipeRoot

    $panelRepoUrl = [string] $Config.avipe_panel_repo_url
    if (-not $panelRepoUrl) {
        $panelRepoUrl = "https://github.com/davidpestilli/avipe_painel.git"
    }

    $avipePanelPath = Join-Path $avipeRoot "avipe_painel"
    $avipeConfigPath = Join-Path $avipeRoot "config.ini"

    if (-not (Test-Path -LiteralPath $avipePanelPath)) {
        Write-Step "Clonando versao atual do avipe_painel..."
        $clone = Invoke-GitCapture -Arguments @("clone", $panelRepoUrl, $avipePanelPath)
        if ($clone.ExitCode -ne 0) {
            throw "Nao foi possivel clonar o avipe_painel.`n$($clone.Output)"
        }
    }
    elseif (Test-Path -LiteralPath (Join-Path $avipePanelPath ".git")) {
        $status = Invoke-GitCapture -Arguments @("-C", $avipePanelPath, "status", "--porcelain")
        if ($status.ExitCode -eq 0 -and -not $status.Output) {
            Write-Step "Atualizando avipe_painel para a versao mais recente..."
            $pull = Invoke-GitCapture -Arguments @("-C", $avipePanelPath, "pull", "--ff-only")
            if ($pull.ExitCode -ne 0) {
                throw "Nao foi possivel atualizar o avipe_painel.`n$($pull.Output)"
            }
        }
        else {
            Write-Step "A pasta avipe_painel possui alteracoes locais. A atualizacao automatica foi pulada para preservar o conteudo existente."
        }
    }

    Ensure-DjangoProjectReady -ProjectRoot $avipePanelPath -ProjectLabel "AVIPE Painel"

    if (-not (Test-Path -LiteralPath $avipeConfigPath)) {
        Write-Step "Aviso: avipe_painel\\config.ini ainda nao existe. O avipe_painel foi preparado, mas so funcionara plenamente quando esse config.ini estiver presente."
    }

    return $avipePanelPath
}

function Update-ActivePointers {
    param(
        [string] $VersionId,
        [string] $AdjustedPath,
        [string] $BasePath
    )

    $activeContent = @"
VERSAO_ATIVA=$VersionId
TIPO=ajustado
CAMINHO=$AdjustedPath
"@
    Set-Content -LiteralPath $activeVersionFile -Value $activeContent.Trim() -Encoding ascii

    $pathsContent = @(
        "# Caminhos Uteis",
        "",
        "## Versao ativa atual",
        "",
        "- ajustado:",
        "  ``$AdjustedPath``",
        "- base:",
        "  ``$BasePath``",
        "",
        "## Comando principal da versao ajustada",
        "",
        "- ``iniciar_nape_local.bat``",
        "",
        "## Log principal",
        "",
        "- ``consultas\data\avipe.log``"
    ) -join [Environment]::NewLine
    Set-Content -LiteralPath $pathsFile -Value $pathsContent -Encoding utf8
}

function Ensure-VersionFile {
    param(
        [string] $VersionPath,
        [string] $VersionId,
        [string] $Commit,
        [string] $Branch,
        [string] $Subject
    )

    $target = Join-Path $VersionPath "VERSAO.md"
    if (Test-Path -LiteralPath $target) { return }

    $basePath = Join-Path $VersionPath "base\nape-api"
    $adjustedPath = Join-Path $VersionPath "ajustado\nape-api"
    $shortCommit = if ($Commit.Length -ge 7) { $Commit.Substring(0, 7) } else { $Commit }
    $content = @(
        "# Versao $VersionId",
        "",
        "## Identificacao",
        "",
        "- data de registro: $(Get-Date -Format 'yyyy-MM-dd')",
        "- branch: ``$Branch``",
        "- commit: ``$Commit``",
        "- commit curto: ``$shortCommit``",
        "- mensagem do ultimo commit:",
        "  ``$Subject``",
        "",
        "## Pastas desta versao",
        "",
        "- base:",
        "  ``$basePath``",
        "- ajustado:",
        "  ``$adjustedPath``",
        "",
        "## Observacao",
        "",
        "Esta versao foi preparada pelo fluxo automatizado da pasta ``RECRIACAO``.",
        "A pasta ``ajustado`` foi recriada como espelho da ``base`` e recebeu apenas a infraestrutura local de execucao."
    ) -join [Environment]::NewLine
    Set-Content -LiteralPath $target -Value $content -Encoding utf8
}

function Append-GeneralMemory {
    param(
        [string] $VersionId,
        [string] $Commit,
        [string] $Subject,
        [bool] $AvipePanelPrepared
    )
    $entry = @(
        "",
        "## $(Get-Date -Format 'yyyy-MM-dd') - recriacao automatizada do ambiente",
        "",
        "- versao preparada ou revalidada: ``$VersionId``",
        "- commit remoto identificado: ``$Commit``",
        "- resumo do commit:",
        "  ``$Subject``",
        "- a rotina usada foi ``RECRIACAO\recriar_ambiente_nape_local.bat``",
        "- a pasta ``ajustado`` foi recriada como espelho da ``base``",
        "- a central ``PAINEL_LOCAL`` tambem foi preparada/validada",
        $(if ($avipePanelPrepared) { "- o ``avipe_painel`` foi preparado" } else { "- a integracao ``avipe_painel`` foi pulada porque seu caminho pertence a outro perfil do Windows" })
    ) -join [Environment]::NewLine
    Add-Content -LiteralPath $generalMemoryPath -Value $entry -Encoding utf8
}

$config = Load-Config
Import-NapeLocalEnvironment -Root $root -PatVariableName ([string] $config.pat_env_var)
Assert-AzureEnv
Ensure-Dir -Path $versionsDir
Ensure-Dir -Path $ativosDir
Ensure-Dir -Path $ferramentasDir

Write-Step "Consultando commit remoto atual do nape-api..."
$remoteCommit = Get-RemoteHead -Config $config
$meta = Get-CommitMetadata -Config $config -Commit $remoteCommit
$versionId = "{0}_{1}" -f (Get-Date -Format "yyyy-MM-dd"), $remoteCommit.Substring(0, 7)
$versionPath = Join-Path -Path $versionsDir -ChildPath $versionId
$baseRoot = Join-Path -Path (Join-Path -Path $versionPath -ChildPath "base") -ChildPath ([string] $config.repo_name)
$adjustedRoot = Join-Path -Path (Join-Path -Path $versionPath -ChildPath "ajustado") -ChildPath ([string] $config.repo_name)

Ensure-Dir -Path (Join-Path -Path $versionPath -ChildPath "base")
Ensure-Dir -Path (Join-Path -Path $versionPath -ChildPath "ajustado")

if (-not (Test-Path -LiteralPath $baseRoot)) {
    Write-Step "Baixando copia base da versao $versionId..."
    Clone-BaseVersion -Config $config -TargetPath $baseRoot
} else {
    Write-Step "A copia base da versao $versionId ja existe."
}

if (-not (Test-Path -LiteralPath $adjustedRoot)) {
    Write-Step "Criando a copia ajustada como espelho inicial da base..."
    Copy-DirectoryRobust -SourcePath $baseRoot -TargetPath $adjustedRoot
} else {
    Write-Step "A copia ajustada da versao $versionId ja existe."
}

Write-Step "Reaplicando apenas a infraestrutura local de execucao..."
Apply-LocalRuntimeSupport -OverlayPath $overlayRoot -TargetPath $adjustedRoot

Write-Step "Gerando config.ini local a partir de config.ini.example..."
$configResult = Ensure-LocalRuntimeConfig -Config $config -TargetPath $adjustedRoot -OverlayRoot $overlayRoot
Write-Step "config.ini gerado em: $($configResult.TargetPath) (base: $(Split-Path -Leaf $configResult.SourcePath))"

Ensure-VenvAndRequirements -AdjustedRepoPath $adjustedRoot
Ensure-DjangoProjectReady -ProjectRoot $panelRoot -ProjectLabel "Central Operacional"
Ensure-ReactFrontendReady -ProjectRoot $panelRoot
$avipePanelPath = Ensure-AvipePanelLatest -Config $config
Ensure-VersionFile -VersionPath $versionPath -VersionId $versionId -Commit $meta.Commit -Branch ([string] $config.branch) -Subject $meta.Subject
Update-ActivePointers -VersionId $versionId -AdjustedPath $adjustedRoot -BasePath $baseRoot
Append-GeneralMemory -VersionId $versionId -Commit $meta.Commit -Subject $meta.Subject -AvipePanelPrepared ([bool] $avipePanelPath)

Write-Step "Ambiente recriado/preparado com sucesso."
Write-Host ""
Write-Host "Versao ativa:"
Write-Host "  $versionId"
Write-Host ""
Write-Host "Copia ajustada:"
Write-Host "  $adjustedRoot"
Write-Host ""

Write-Host "Central local:"
Write-Host "  $panelRoot"
Write-Host ""
if ($avipePanelPath) {
    if ($avipePanelPath) {
        Write-Host "AVIPE Painel:"
        Write-Host "  $avipePanelPath"
    }
    else {
        Write-Host "AVIPE Painel: integracao pulada; falta configurar o caminho deste usuario."
    }
}
else {
    Write-Host "AVIPE Painel: integracao pulada; falta configurar o caminho deste usuario."
}
Write-Host ""

if ($IniciarAoFinal) {
    $starter = Join-Path $adjustedRoot "iniciar_nape_local.bat"
    if (Test-Path -LiteralPath $starter) {
        Write-Step "Iniciando o sistema ao final da recriacao..."
        cmd /c $starter
    }
}
