#Requires -Version 5.1
<#
.SYNOPSIS
  Publica docs/wiki/ (ou .wiki/) no repositório GitHub Wiki central_nape.wiki.git.

.DESCRIPTION
  1. Garante has_wiki=true na API do GitHub.
  2. Sincroniza docs/wiki -> .wiki/ (clone git local).
  3. commit + push para origin master.

  O GitHub só cria central_nape.wiki.git após a **primeira página** salva no site.
  Se o push falhar com "Repository not found", o script abre o formulário da primeira
  página; salve qualquer conteúdo e execute este script de novo.

.EXAMPLE
  .\FERRAMENTAS\publicar_wiki.ps1
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path $PSScriptRoot -Parent
$SourceDir = Join-Path $RepoRoot "docs\wiki"
$WikiDir = Join-Path $RepoRoot ".wiki"
$WikiRemote = "https://github.com/davidpestilli/central_nape.wiki.git"
$OwnerRepo = "davidpestilli/central_nape"

function Get-GitHubBasicAuthHeader {
    $ghExe = "${env:ProgramFiles}\GitHub CLI\gh.exe"
    if (Test-Path $ghExe) {
        $token = & $ghExe auth token 2>$null
        if ($token) {
            return @{ Authorization = "Bearer $token"; "User-Agent" = "central-nape-publicar-wiki"; Accept = "application/vnd.github+json" }
        }
    }

    $credInput = @"
protocol=https
host=github.com

"@
    $cred = $credInput | git credential fill 2>$null
    $userLine = $cred | Select-String '^username='
    $passLine = $cred | Select-String '^password='
    if (-not $userLine -or -not $passLine) {
        throw "Credencial GitHub não encontrada. Execute: gh auth login"
    }
    $user = $userLine.ToString().Substring(9)
    $pass = $passLine.ToString().Substring(9)
    $b64 = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("${user}:${pass}"))
    return @{ Authorization = "Basic $b64"; "User-Agent" = "central-nape-publicar-wiki"; Accept = "application/vnd.github+json" }
}

function Enable-GitHubWiki {
    $headers = Get-GitHubBasicAuthHeader
    $body = '{"has_wiki":true}'
    $r = Invoke-RestMethod -Uri "https://api.github.com/repos/$OwnerRepo" -Method PATCH -Headers $headers -Body $body -ContentType "application/json"
    if (-not $r.has_wiki) {
        throw "Não foi possível habilitar Wikis em $OwnerRepo"
    }
}

function Test-WikiRemoteExists {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    git ls-remote $WikiRemote 2>$null | Out-Null
    $ok = ($LASTEXITCODE -eq 0)
    $ErrorActionPreference = $prev
    return $ok
}

function Open-FirstWikiPagePrompt {
    $url = "https://github.com/$OwnerRepo/wiki/_new"
    Write-Host ""
    Write-Host "O repositório da wiki ainda não existe no GitHub." -ForegroundColor Yellow
    Write-Host "1. Abra: $url"
    Write-Host "2. Título: Home — cole um parágrafo qualquer e clique em Save Page."
    Write-Host "3. Execute novamente: .\FERRAMENTAS\publicar_wiki.ps1"
    Write-Host ""
    if ($env:OS -match "Windows") {
        Start-Process $url
    }
}

if (-not (Test-Path $SourceDir)) {
    throw "Fonte não encontrada: $SourceDir"
}

Enable-GitHubWiki

if (-not (Test-Path $WikiDir)) {
    New-Item -ItemType Directory -Path $WikiDir | Out-Null
}

Get-ChildItem -Path $SourceDir -Filter "*.md" -File | ForEach-Object {
    Copy-Item -Path $_.FullName -Destination (Join-Path $WikiDir $_.Name) -Force
}

Push-Location $WikiDir
try {
    if (-not (Test-Path ".git")) {
        git init -b master | Out-Null
        git remote add origin $WikiRemote 2>$null
    }

    if ((git remote) -notcontains "origin") {
        git remote add origin $WikiRemote
    }

    git add -A
    $status = git status --porcelain
    if ($status) {
        git commit -m "wiki: sincroniza documentação Central NAPE"
    }

    if (-not (Test-WikiRemoteExists)) {
        Open-FirstWikiPagePrompt
        exit 2
    }

    git push -u origin master
    Write-Host "Wiki publicada: https://github.com/$OwnerRepo/wiki" -ForegroundColor Green
}
finally {
    Pop-Location
}