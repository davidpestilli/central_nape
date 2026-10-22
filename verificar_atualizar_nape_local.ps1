param(
    [switch] $AtivarNovaVersao
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$configPath = Join-Path $root "nape_local.config.json"
$versionsDir = Join-Path $root "VERSOES"
$ativosDir = Join-Path $root "ATIVOS"
$activeVersionFile = Join-Path $ativosDir "VERSAO_ATIVA.txt"
$generalMemoryPath = Join-Path $root "MEMORIA_GERAL.md"
$pathsFile = Join-Path $ativosDir "CAMINHOS_UTEIS.md"
$overlayRoot = Join-Path $root "RECRIACAO\MODELO_LOCAL\nape-api-overlay"
$configLibPath = Join-Path $root "FERRAMENTAS\lib_nape_local_config.ps1"
. $configLibPath
$envLibPath = Join-Path $root "FERRAMENTAS\lib_nape_local_env.ps1"
. $envLibPath

function Write-Step {
    param([string] $Message)
    Write-Host "[NAPE_LOCAL] $Message"
}

function Assert-Path {
    param(
        [string] $Path,
        [string] $Label
    )

    if (-not (Test-Path -LiteralPath $Path)) {
        throw "$Label não encontrado em '$Path'."
    }
}

function Ensure-Dir {
    param([string] $Path)
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
}

function Load-Config {
    Assert-Path -Path $configPath -Label "Arquivo de configuração"
    return Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
}

function Get-ActiveInfo {
    Assert-Path -Path $activeVersionFile -Label "Arquivo de versão ativa"
    $map = @{}
    foreach ($line in Get-Content -LiteralPath $activeVersionFile) {
        if ($line -match "^\s*([^=]+)=(.*)\s*$") {
            $map[$matches[1].Trim()] = $matches[2].Trim()
        }
    }
    return $map
}

function Get-GitRemoteUrl {
    param([string] $RepoUrl)

    if ($RepoUrl -match '^https://[^/@]+@(.+)$') {
        return "https://$($Matches[1])"
    }

    return $RepoUrl
}

function Get-GitPat {
    param($Config)

    $patVar = [string] $Config.pat_env_var
    if (-not $patVar) {
        return ""
    }

    $pat = Get-NapeEnvironmentValue -Name $patVar
    if (-not $pat) {
        $pat = Get-NapeEnvironmentValue -Name "azure_git_credential"
    }

    return [string] $pat
}

function Get-GitArgsForAuth {
    param($Config)

    if (-not (Get-GitPat -Config $Config)) {
        return @()
    }

    return @("-c", "credential.helper=", "-c", "credential.interactive=false")
}

function Get-GitAuthenticatedRemoteUrl {
    param($Config)

    $repoUrl = Get-GitRemoteUrl -RepoUrl ([string] $Config.repo_url)
    $pat = Get-GitPat -Config $Config
    if (-not $pat) {
        return $repoUrl
    }

    $escapedPat = [Uri]::EscapeDataString($pat)
    if ($repoUrl -match '^(https://)(.+)$') {
        # Azure DevOps aceita o PAT como "usuário" na URL, sem abrir o Git Credential Manager.
        return "{0}{1}@{2}" -f $Matches[1], $escapedPat, $Matches[2]
    }

    return $repoUrl
}

function Invoke-GitCapture {
    param(
        [string[]] $Arguments,
        [string] $WorkingDirectory
    )

    $oldPreference = $ErrorActionPreference
    $oldTerminalPrompt = $env:GIT_TERMINAL_PROMPT
    $oldGcmInteractive = $env:GCM_INTERACTIVE
    try {
        $ErrorActionPreference = "Continue"
        $env:GIT_TERMINAL_PROMPT = "0"
        $env:GCM_INTERACTIVE = "Never"
        $output = & git @Arguments 2>&1
        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $oldPreference
        if ($null -ne $oldTerminalPrompt) {
            $env:GIT_TERMINAL_PROMPT = $oldTerminalPrompt
        }
        else {
            Remove-Item -Path Env:GIT_TERMINAL_PROMPT -ErrorAction SilentlyContinue
        }
        if ($null -ne $oldGcmInteractive) {
            $env:GCM_INTERACTIVE = $oldGcmInteractive
        }
        else {
            Remove-Item -Path Env:GCM_INTERACTIVE -ErrorAction SilentlyContinue
        }
    }
    return [pscustomobject]@{
        ExitCode = $exitCode
        Output   = ($output -join [Environment]::NewLine).Trim()
    }
}

function Get-RemoteHead {
    param($Config)

    $gitArgs = @()
    $authArgs = Get-GitArgsForAuth -Config $Config
    if (-not $authArgs -or $authArgs.Count -eq 0) {
        throw @"
Credencial Git não encontrada para consultar o Azure DevOps.

Defina $($Config.pat_env_var) no arquivo .env na raiz do NAPE_LOCAL ou nas variáveis
de ambiente do Windows, com um PAT válido (Code read), e execute a rotina novamente.
"@
    }

    $gitArgs += $authArgs
    $repoUrl = Get-GitAuthenticatedRemoteUrl -Config $Config
    $gitArgs += @("ls-remote", $repoUrl, ("refs/heads/{0}" -f [string] $Config.branch))

    $result = Invoke-GitCapture -Arguments $gitArgs -WorkingDirectory $root
    if ($result.ExitCode -ne 0) {
        throw @"
Não foi possível consultar a versão mais atual do repositório remoto.

URL usada: $(Get-GitRemoteUrl -RepoUrl ([string] $Config.repo_url))
Branch: $($Config.branch)

Saída do Git:
$($result.Output)

Confira se o PAT em $($Config.pat_env_var) (.env na raiz) está válido e com permissão Code (read).
O token criado pelo Git Credential Manager na janela popup não entra automaticamente no .env.
"@
    }

    $line = ($result.Output -split "`r?`n" | Select-Object -First 1).Trim()
    if (-not $line) {
        throw @"
Não foi possível localizar um commit para a branch remota '$($Config.branch)'.

Isso normalmente acontece quando a branch:
- foi mesclada e removida no Azure DevOps;
- foi renomeada;
- ou não é mais a branch correta para acompanhar novas versões.

Se o trabalho dessa branch já foi incorporado, selecione a branch 'main' no frontend
e execute novamente a rotina diária.
"@
    }

    return ($line -split "\s+")[0]
}

function Get-LocalHead {
    param([string] $RepoPath)

    $result = Invoke-GitCapture -Arguments @("-C", $RepoPath, "rev-parse", "HEAD") -WorkingDirectory $root
    if ($result.ExitCode -ne 0) {
        throw "Não foi possível ler o commit local de '$RepoPath'."
    }
    return $result.Output.Trim()
}

function Get-CommitMetadata {
    param(
        $Config,
        [string] $Commit
    )

    $gitArgs = @()
    $gitArgs += Get-GitArgsForAuth -Config $Config
    $repoUrl = Get-GitAuthenticatedRemoteUrl -Config $Config
    $gitArgs += @("ls-remote", $repoUrl, $Commit)
    $check = Invoke-GitCapture -Arguments $gitArgs -WorkingDirectory $root
    if ($check.ExitCode -ne 0) {
        throw "Não foi possível confirmar o commit remoto '$Commit'."
    }

    $tempDir = Join-Path ([System.IO.Path]::GetTempPath()) ("nape-local-meta-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $tempDir -Force | Out-Null
    try {
        $cloneArgs = @()
        $cloneArgs += Get-GitArgsForAuth -Config $Config
        $repoUrl = Get-GitAuthenticatedRemoteUrl -Config $Config
        $cloneArgs += @("clone", "--quiet", "--no-checkout", "--filter=blob:none", "--branch", [string] $Config.branch, $repoUrl, $tempDir)
        $clone = Invoke-GitCapture -Arguments $cloneArgs -WorkingDirectory $root
        if ($clone.ExitCode -ne 0) {
            throw "Não foi possível obter os metadados do commit remoto.`n$($clone.Output)"
        }

        $show = Invoke-GitCapture -Arguments @("-C", $tempDir, "show", "-s", "--date=iso", "--format=%H%n%cd%n%s", $Commit) -WorkingDirectory $root
        if ($show.ExitCode -ne 0) {
            throw "Não foi possível ler os metadados do commit remoto.`n$($show.Output)"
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

function Copy-DirectoryRobust {
    param(
        [string] $SourcePath,
        [string] $TargetPath
    )

    Ensure-Dir -Path $TargetPath
    $source = $SourcePath.TrimEnd("\")
    $target = $TargetPath.TrimEnd("\")
    $cmd = "robocopy `"$source`" `"$target`" /E /XD .git __pycache__ consultas\data /XF *.pyc *.pyo /R:1 /W:1"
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
}

function Resolve-Python311 {
    $preferred = "C:\Users\dpestilli\AppData\Local\Python\pythoncore-3.11-64\python.exe"
    if (Test-Path -LiteralPath $preferred) { return $preferred }

    $pyCmd = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($null -ne $pyCmd) {
        return "py -3.11"
    }

    throw "Python 3.11 não foi localizado."
}

function Ensure-VenvAndRequirements {
    param([string] $AdjustedRepoPath)

    $venvPath = Join-Path $AdjustedRepoPath ".venv"
    $requirementsPath = Join-Path $AdjustedRepoPath "requirements.txt"
    Assert-Path -Path $requirementsPath -Label "requirements.txt"

    if (-not (Test-Path -LiteralPath $venvPath)) {
        Write-Step "Criando virtualenv Python 3.11..."
        $py = Resolve-Python311
        if ($py -eq "py -3.11") {
            cmd /c "py -3.11 -m venv `"$venvPath`"" | Out-Null
        } else {
            & $py -m venv $venvPath
        }
        if ($LASTEXITCODE -ne 0) {
            throw "Não foi possível criar a virtualenv em '$venvPath'."
        }
    }

    $pythonExe = Join-Path $venvPath "Scripts\python.exe"
    Assert-Path -Path $pythonExe -Label "Python da virtualenv"

    Write-Step "Instalando dependências da versão ajustada..."
    & $pythonExe -m pip install -r $requirementsPath | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Não foi possível instalar as dependências da versão ajustada."
    }
}

function Assert-ConfigCandidate {
    param([string] $TargetPath)

    foreach ($name in @("config.ini", "config.hml.ini", "config.ini.example")) {
        $candidate = Join-Path $TargetPath $name
        if (Test-Path -LiteralPath $candidate) {
            return
        }
    }

    throw "Nenhum arquivo de configuração base foi localizado em '$TargetPath'."
}

function Clone-BaseVersion {
    param(
        $Config,
        [string] $TargetPath
    )

    $gitArgs = @()
    $gitArgs += Get-GitArgsForAuth -Config $Config
    $repoUrl = Get-GitAuthenticatedRemoteUrl -Config $Config
    $gitArgs += @("clone", "--branch", [string] $Config.branch, "--single-branch", $repoUrl, $TargetPath)
    $clone = Invoke-GitCapture -Arguments $gitArgs -WorkingDirectory $root
    if ($clone.ExitCode -ne 0) {
        throw "Não foi possível baixar a nova versão do repositório.`n$($clone.Output)"
    }
}

function Assert-AdjustedVersionReady {
    param(
        [string] $TargetPath
    )

    $requiredPaths = @(
        @{ Path = (Join-Path $TargetPath ".venv\Scripts\python.exe"); Label = "Python da virtualenv" },
        @{ Path = (Join-Path $TargetPath "iniciar_nape_local.ps1"); Label = "Script de inicialização" },
        @{ Path = (Join-Path $TargetPath "worker.py"); Label = "Worker" },
        @{ Path = (Join-Path $TargetPath "app.py"); Label = "Aplicação web" }
    )

    foreach ($item in $requiredPaths) {
        Assert-Path -Path $item.Path -Label $item.Label
    }

    Assert-ConfigCandidate -TargetPath $TargetPath
}

function Write-VersionFile {
    param(
        [string] $VersionPath,
        [string] $VersionId,
        [string] $Commit,
        [string] $Branch,
        [string] $Subject
    )

    $basePath = Join-Path $VersionPath "base\nape-api"
    $adjustedPath = Join-Path $VersionPath "ajustado\nape-api"
    $shortCommit = if ($Commit.Length -ge 7) { $Commit.Substring(0, 7) } else { $Commit }
    $content = @(
        "# Versao $VersionId",
        "",
        "## Identificação",
        "",
        "- data de registro: $(Get-Date -Format 'yyyy-MM-dd')",
        "- branch: ``$Branch``",
        "- commit: ``$Commit``",
        "- commit curto: ``$shortCommit``",
        "- mensagem do último commit:",
        "  ``$Subject``",
        "",
        "## Pastas desta versão",
        "",
        "- base:",
        "  ``$basePath``",
        "- ajustado:",
        "  ``$adjustedPath``",
        "",
        "## Origem da cópia ajustada",
        "",
        "A cópia ``ajustado`` foi preparada automaticamente a partir da cópia ``base`` da mesma versão.",
        "A aplicação foi mantida igual à base, e apenas a infraestrutura local de execução foi recolocada.",
        "",
        "## Estado inicial esperado",
        "",
        "- base: cópia limpa do repositório baixado do Azure DevOps",
        "- ajustado: mesma aplicação da base, pronta para receber novas modificações locais"
    ) -join [Environment]::NewLine
    Set-Content -LiteralPath (Join-Path $VersionPath "VERSAO.md") -Value $content -Encoding utf8
}

function Update-GeneralMemory {
    param(
        [string] $VersionId,
        [string] $Commit,
        [string] $Subject
    )

    $entry = @"

## $(Get-Date -Format "yyyy-MM-dd") - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura `base` e `ajustado` foi criada automaticamente pela rotina da raiz do `NAPE_LOCAL`
- a nova `ajustado` nasceu da `base`, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação
"@
    Add-Content -LiteralPath $generalMemoryPath -Value $entry -Encoding utf8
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
        "## Versão ativa atual",
        "",
        "- ajustado:",
        "  ``$AdjustedPath``",
        "- base:",
        "  ``$BasePath``",
        "",
        "## Comando principal da versão ajustada",
        "",
        "- ``iniciar_nape_local.bat``",
        "",
        "## Log principal",
        "",
        "- ``consultas\data\avipe.log``"
    ) -join [Environment]::NewLine
    Set-Content -LiteralPath $pathsFile -Value $pathsContent -Encoding utf8
}

$config = Load-Config
Import-NapeLocalEnvironment -Root $root -PatVariableName ([string] $config.pat_env_var)
$active = Get-ActiveInfo
$activePath = [string] $active["CAMINHO"]
Assert-Path -Path $activePath -Label "Caminho da versão ativa"

$activeVersionDir = Join-Path -Path $versionsDir -ChildPath ([string] $active["VERSAO_ATIVA"])
$basePath = Join-Path -Path (Join-Path -Path $activeVersionDir -ChildPath "base") -ChildPath ([string] $config.repo_name)
Assert-Path -Path $basePath -Label "Cópia base da versão ativa"

$localCommit = Get-LocalHead -RepoPath $basePath
Write-Step "Versão local registrada: $localCommit"

$remoteCommit = Get-RemoteHead -Config $config
Write-Step "Versão remota atual: $remoteCommit"

if ($localCommit -eq $remoteCommit) {
    Write-Step "A versão local já é a mais atual. Nenhuma pasta nova foi criada."
    exit 0
}

$meta = Get-CommitMetadata -Config $config -Commit $remoteCommit
$versionId = "{0}_{1}" -f (Get-Date -Format "yyyy-MM-dd"), $remoteCommit.Substring(0, 7)
$versionPath = Join-Path -Path $versionsDir -ChildPath $versionId

if (Test-Path -LiteralPath $versionPath) {
    Write-Step "A pasta da versão $versionId já existe."
    exit 0
}

$newBaseRoot = Join-Path -Path (Join-Path -Path $versionPath -ChildPath "base") -ChildPath ([string] $config.repo_name)
$newAdjustedRoot = Join-Path -Path (Join-Path -Path $versionPath -ChildPath "ajustado") -ChildPath ([string] $config.repo_name)

New-Item -ItemType Directory -Path (Join-Path -Path $versionPath -ChildPath "base") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path -Path $versionPath -ChildPath "ajustado") -Force | Out-Null

Write-Step "Baixando versão nova para a cópia base..."
Clone-BaseVersion -Config $config -TargetPath $newBaseRoot

Write-Step "Criando a cópia ajustada como espelho inicial da base..."
Copy-DirectoryRobust -SourcePath $newBaseRoot -TargetPath $newAdjustedRoot

Write-Step "Reaplicando apenas a infraestrutura local de execução..."
Apply-LocalRuntimeSupport -OverlayPath $overlayRoot -TargetPath $newAdjustedRoot

Write-Step "Gerando config.ini local a partir de config.ini.example..."
$configResult = Ensure-LocalRuntimeConfig -Config $config -TargetPath $newAdjustedRoot -OverlayRoot $overlayRoot
Write-Step "config.ini gerado em: $($configResult.TargetPath) (base: $(Split-Path -Leaf $configResult.SourcePath))"

Write-Step "Preparando a virtualenv da cópia ajustada..."
Ensure-VenvAndRequirements -AdjustedRepoPath $newAdjustedRoot

Write-Step "Validando se a cópia ajustada está pronta para o primeiro início..."
Assert-AdjustedVersionReady -TargetPath $newAdjustedRoot

Write-Step "Registrando a nova versão..."
Write-VersionFile -VersionPath $versionPath -VersionId $versionId -Commit $meta.Commit -Branch ([string] $config.branch) -Subject $meta.Subject
Update-GeneralMemory -VersionId $versionId -Commit $meta.Commit -Subject $meta.Subject

if ($AtivarNovaVersao) {
    Update-ActivePointers -VersionId $versionId -AdjustedPath $newAdjustedRoot -BasePath $newBaseRoot
    Write-Step "A nova versão foi marcada como ativa."
} else {
    Write-Step "A nova versão foi preparada, mas a versão ativa não foi alterada."
}

Write-Host ""
Write-Host "Nova versão preparada:"
Write-Host "  $versionPath"
Write-Host ""
Write-Host "Base:"
Write-Host "  $newBaseRoot"
Write-Host ""
Write-Host "Ajustado:"
Write-Host "  $newAdjustedRoot"
Write-Host ""
if (-not $AtivarNovaVersao) {
    Write-Host "Se quiser marcar esta versão como ativa depois da revisão, rode novamente com:"
    Write-Host "  verificar_atualizar_nape_local.bat --ativar"
}

