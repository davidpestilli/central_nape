function Get-LocalKeyVaultUrl {
    param($Config)

    $value = [string] $Config.local_key_vault_url
    if ($value) {
        return $value
    }

    return "https://nape-app-kv.vault.azure.net/"
}

function Get-LocalSiglaUsuario {
    param($Config)

    $value = [string] $Config.local_sigla_usuario
    if ($value) {
        return $value
    }

    return "NAPE_PE"
}

function Get-LocalSenhaUsuario {
    param($Config)

    $value = [string] $Config.local_senha_usuario
    if ($value) {
        return $value
    }

    return "teste"
}

function Get-LocalRenajudCredenciais {
    param($Config)

    $value = [string] $Config.local_renajud_credenciais
    if ($value) {
        return $value
    }

    return "37450364840;Bwv1007!!!"
}

function Get-LocalRenajudClientSecret {
    param($Config)

    return [string] $Config.local_renajud_client_secret
}

function Get-LocalMysqlAvipeValue {
    param(
        $Config,
        [string] $PropertyName,
        [string] $DefaultValue = ""
    )

    $value = [string] $Config.$PropertyName
    if ($value) {
        return $value
    }

    return $DefaultValue
}

function Get-LocalMysqlEprocUser {
    param($Config)

    $value = [string] $Config.local_mysql_eproc_user
    if ($value) {
        return $value
    }

    # Mesmo usuario da 1G legada no config.ini.example / overlay local.
    return "virtual"
}

function Get-LocalMysqlEprocHmlPasswordKv {
    param($Config)

    $value = [string] $Config.local_mysql_eproc_hml_password
    if ($value) {
        return $value
    }

    return "kv:mysql-eproc-password"
}

function Apply-LocalMultibaseKeyVaultAliases {
    param(
        $Config,
        [string] $Content
    )

    $passwordKv = Get-LocalMysqlEprocHmlPasswordKv -Config $Config
    $mysqlUser = Get-LocalMysqlEprocUser -Config $Config
    $updatedContent = $Content

    $baseSections = [regex]::Matches($updatedContent, '(?m)^\s*\[(base:[^\]]+)\]\s*$') | ForEach-Object {
        $_.Groups[1].Value
    } | Select-Object -Unique

    foreach ($sectionName in $baseSections) {
        if (-not (Get-IniValue -Content $updatedContent -SectionName $sectionName -KeyName "mysql.password")) {
            continue
        }
        $updatedContent = Set-IniValue -Content $updatedContent -SectionName $sectionName -KeyName "mysql.user" -Value $mysqlUser
        $updatedContent = Set-IniValue -Content $updatedContent -SectionName $sectionName -KeyName "mysql.password" -Value $passwordKv
    }

    return $updatedContent
}

function Apply-LocalMultibaseEprocApiOverrides {
    param(
        $Config,
        [string] $Content
    )

    $sigla = Get-LocalSiglaUsuario -Config $Config
    $senha = Get-LocalSenhaUsuario -Config $Config
    $updatedContent = $Content

    $baseSections = [regex]::Matches($updatedContent, '(?m)^\s*\[(base:[^\]]+)\]\s*$') | ForEach-Object {
        $_.Groups[1].Value
    } | Select-Object -Unique

    foreach ($sectionName in $baseSections) {
        if (Get-IniValue -Content $updatedContent -SectionName $sectionName -KeyName "eproc_api.sigla_usuario") {
            $updatedContent = Set-IniValue -Content $updatedContent -SectionName $sectionName -KeyName "eproc_api.sigla_usuario" -Value $sigla
        }
        $senhaUsuario = Get-IniValue -Content $updatedContent -SectionName $sectionName -KeyName "eproc_api.senha_usuario"
        if ($senhaUsuario -and $senhaUsuario.StartsWith("kv:")) {
            $updatedContent = Set-IniValue -Content $updatedContent -SectionName $sectionName -KeyName "eproc_api.senha_usuario" -Value $senha
        }
    }

    return $updatedContent
}

function Get-LocalWorkerName {
    param($Config)

    $value = [string] $Config.local_worker_name
    if ($value) {
        return $value
    }

    return "avipe-local"
}

function Get-LocalPauseControlEnabled {
    param($Config)

    $value = [string] $Config.local_pause_control_enabled
    if ($value) {
        return $value
    }

    return "false"
}

function Get-LocalCpfConsultaUnica {
    param($Config)

    return [string] $Config.local_cpf_consulta_unica
}

function Get-LocalTelemetriaAmbiente {
    param($Config)

    $value = [string] $Config.local_telemetria_ambiente
    if ($value) {
        return $value
    }

    return "app"
}

function Get-LocalCrcjudApi {
    param($Config)

    $value = [string] $Config.local_crcjud_api
    if ($value) {
        return $value
    }

    return "https://apibuscahmlg.registrocivil.org.br"
}

function Get-LocalCrcjudCredenciais {
    param($Config)

    return [string] $Config.local_crcjud_credenciais
}

function Get-LocalCrcjudCaBundleRelative {
    param($Config)

    $value = [string] $Config.local_crcjud_ca_bundle
    if ($value) {
        return $value
    }

    return "consultas/data/ca_corporativa.pem"
}

function Get-LocalSleepObitosSegundos {
    param($Config)

    $value = [string] $Config.local_sleep_obitos_segundos
    if ($value) {
        return $value
    }

    return "10"
}

function Get-IniValue {
    param(
        [string] $Content,
        [string] $SectionName,
        [string] $KeyName
    )

    $inSection = $false
    foreach ($line in (Split-IniLines -Content $Content)) {
        if ($line -match "^\s*\[(.+)\]\s*$") {
            $inSection = ($matches[1] -eq $SectionName)
            continue
        }

        if (-not $inSection) {
            continue
        }

        if ($line -match ("^\s*{0}\s*=\s*(.*)$" -f [regex]::Escape($KeyName))) {
            return ([string] $matches[1]).Trim()
        }
    }

    return ""
}

function Get-LocalHmlConfigPath {
    param([string] $TargetPath)

    $hmlPath = Join-Path $TargetPath "config.hml.ini"
    if (Test-Path -LiteralPath $hmlPath) {
        return $hmlPath
    }

    return ""
}

function Get-LocalHmlConfigContent {
    param([string] $TargetPath)

    $hmlPath = Get-LocalHmlConfigPath -TargetPath $TargetPath
    if (-not $hmlPath) {
        return ""
    }

    return Get-Content -LiteralPath $hmlPath -Raw -Encoding UTF8
}

function Get-LocalCodTipoDocumento {
    param(
        $Config,
        [string] $TargetPath
    )

    $explicit = [string] $Config.local_cod_tipo_documento
    if ($explicit) {
        return $explicit
    }

    $hmlContent = Get-LocalHmlConfigContent -TargetPath $TargetPath
    if (-not $hmlContent) {
        return ""
    }

    return Get-IniValue -Content $hmlContent -SectionName "eproc_api" -KeyName "cod_tipo_documento"
}

function Split-IniLines {
    param([string] $Content)

    if ([string]::IsNullOrEmpty($Content)) {
        return [string[]] @()
    }

    return [string[]] @(($Content -replace "`r`n", "`n" -replace "`r", "`n") -split "`n")
}

function Normalize-IniSections {
    param([string] $Content)

    $lines = Split-IniLines -Content $Content
    $seen = @{}
    $skipSection = $false
    $normalized = New-Object System.Collections.Generic.List[string]

    foreach ($line in $lines) {
        if ($line -match "^\s*\[(.+)\]\s*$") {
            $sectionName = $matches[1]
            $skipSection = $seen.ContainsKey($sectionName)
            if ($skipSection) {
                continue
            }
            $seen[$sectionName] = $true
        }

        if (-not $skipSection) {
            $normalized.Add($line)
        }
    }

    return ($normalized -join [Environment]::NewLine)
}

function Set-IniValue {
    param(
        [string] $Content,
        [string] $SectionName,
        [string] $KeyName,
        [string] $Value
    )

    $Content = Normalize-IniSections -Content $Content
    $lines = [System.Collections.Generic.List[string]](Split-IniLines -Content $Content)
    $inSection = $false
    $sectionIndex = -1

    for ($i = 0; $i -lt $lines.Count; $i++) {
        $line = $lines[$i]

        if ($line -match "^\s*\[(.+)\]\s*$") {
            $inSection = ($matches[1] -eq $SectionName)
            if ($inSection -and $sectionIndex -lt 0) {
                $sectionIndex = $i
            }
            continue
        }

        if (-not $inSection) {
            continue
        }

        if ($line -match ("^(\s*{0}\s*=).*$" -f [regex]::Escape($KeyName))) {
            $lines[$i] = ($matches[1].TrimEnd() + " " + $Value)
            return (Normalize-IniSections -Content ($lines -join [Environment]::NewLine))
        }
    }

    if ($sectionIndex -ge 0) {
        $lines.Insert($sectionIndex + 1, "$KeyName = $Value")
        return (Normalize-IniSections -Content ($lines -join [Environment]::NewLine))
    }

    if ($lines.Count -gt 0 -and $lines[$lines.Count - 1] -ne "") {
        $lines.Add("")
    }
    $lines.Add("[$SectionName]")
    $lines.Add("$KeyName = $Value")
    return (Normalize-IniSections -Content ($lines -join [Environment]::NewLine))
}

function Remove-IniSection {
    param(
        [string] $Content,
        [string] $SectionName
    )

    $lines = [System.Collections.Generic.List[string]](Split-IniLines -Content $Content)
    $output = New-Object System.Collections.Generic.List[string]
    $skipSection = $false

    foreach ($line in $lines) {
        if ($line -match "^\s*\[(.+)\]\s*$") {
            $skipSection = ($matches[1] -eq $SectionName)
            if ($skipSection) {
                continue
            }
        }

        if (-not $skipSection) {
            $output.Add($line)
        }
    }

    while ($output.Count -gt 0 -and [string]::IsNullOrWhiteSpace($output[$output.Count - 1])) {
        $output.RemoveAt($output.Count - 1)
    }

    return ($output -join [Environment]::NewLine)
}

function Get-IniSectionBlock {
    param(
        [string] $Content,
        [string] $SectionName
    )

    $lines = Split-IniLines -Content $Content
    $block = New-Object System.Collections.Generic.List[string]
    $inSection = $false

    foreach ($line in $lines) {
        if ($line -match "^\s*\[(.+)\]\s*$") {
            if ($inSection) {
                break
            }
            $inSection = ($matches[1] -eq $SectionName)
            if ($inSection) {
                $block.Add($line)
            }
            continue
        }

        if ($inSection) {
            $block.Add($line)
        }
    }

    if ($block.Count -eq 0) {
        return ""
    }

    return ($block -join [Environment]::NewLine)
}

function Merge-MultibaseFromHmlConfig {
    param(
        [string] $Content,
        [string] $TargetPath
    )

    $hmlContent = Get-LocalHmlConfigContent -TargetPath $TargetPath
    if (-not $hmlContent) {
        return $Content
    }

    $updatedContent = $Content
    $geralMultibaseKeys = @(
        "bases",
        "bases_obitos",
        "base_legado",
        "max_falhas_base",
        "voltas_suspensao_base"
    )

    foreach ($key in $geralMultibaseKeys) {
        $value = Get-IniValue -Content $hmlContent -SectionName "geral" -KeyName $key
        if ($value) {
            $updatedContent = Set-IniValue -Content $updatedContent -SectionName "geral" -KeyName $key -Value $value
        }
    }

    $baseSections = [regex]::Matches($hmlContent, '(?m)^\s*\[(base:[^\]]+)\]\s*$') | ForEach-Object {
        $_.Groups[1].Value
    } | Select-Object -Unique

    foreach ($sectionName in $baseSections) {
        $block = Get-IniSectionBlock -Content $hmlContent -SectionName $sectionName
        if (-not $block) {
            continue
        }

        $updatedContent = Remove-IniSection -Content $updatedContent -SectionName $sectionName
        if ($updatedContent -and -not $updatedContent.EndsWith([Environment]::NewLine)) {
            $updatedContent += [Environment]::NewLine
        }
        $updatedContent += ([Environment]::NewLine + $block)
    }

    return $updatedContent
}

function Resolve-LocalConfigSourcePath {
    param(
        [string] $TargetPath,
        [string] $OverlayRoot
    )

    $examplePath = Join-Path $TargetPath "config.ini.example"
    if (Test-Path -LiteralPath $examplePath) {
        return $examplePath
    }

    $overlayPath = Join-Path $OverlayRoot "config.ini"
    if (Test-Path -LiteralPath $overlayPath) {
        return $overlayPath
    }

    $hmlPath = Get-LocalHmlConfigPath -TargetPath $TargetPath
    if ($hmlPath) {
        return $hmlPath
    }

    throw "Nao foi possivel localizar config.ini.example em '$TargetPath' nem o overlay local em '$OverlayRoot'."
}

function Add-LocalConfigHeader {
    param([string] $Content)

    if ($Content -match '(?m)^#\s*Configuracao local do NAPE') {
        return $Content
    }

    $header = @(
        "# Configuracao local do NAPE (copia ajustada)",
        "# Base: config.ini.example da versao (estrutura e [mysql] 1G locais).",
        "# Overrides operacionais locais aplicados por NAPE_LOCAL (ver nape_local.config.json).",
        "# Multi-base eProc: [geral] bases* e [base:*] do config.hml.ini (hosts, localizadores).",
        "# mysql.password e eproc_api login das bases extras ajustados ao nape-app-kv/local.",
        "# [eproc_api] cod_tipo_documento segue config.hml.ini da versao (nao o example).",
        "# [urls]/[credenciais]/[geral] CRCJud local: API HML, CA bundle, credenciais e sleep_obitos.",
        ""
    ) -join [Environment]::NewLine

    return $header + $Content
}

function Apply-LocalConfigOverrides {
    param(
        $Config,
        [string] $Content,
        [string] $TargetPath
    )

    $updatedContent = Set-IniValue -Content $Content -SectionName "azure" -KeyName "key_vault_url" -Value (Get-LocalKeyVaultUrl -Config $Config)
    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "worker" -KeyName "name" -Value (Get-LocalWorkerName -Config $Config)
    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "worker" -KeyName "pause_control_enabled" -Value (Get-LocalPauseControlEnabled -Config $Config)
    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "telemetria" -KeyName "habilitado" -Value "true"
    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "telemetria" -KeyName "ambiente" -Value (Get-LocalTelemetriaAmbiente -Config $Config)

    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "eproc_api" -KeyName "sigla_usuario" -Value (Get-LocalSiglaUsuario -Config $Config)
    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "eproc_api" -KeyName "senha_usuario" -Value (Get-LocalSenhaUsuario -Config $Config)

    $codTipoDocumento = Get-LocalCodTipoDocumento -Config $Config -TargetPath $TargetPath
    if ($codTipoDocumento) {
        $updatedContent = Set-IniValue -Content $updatedContent -SectionName "eproc_api" -KeyName "cod_tipo_documento" -Value $codTipoDocumento
    }

    foreach ($field in @(
        @{ Property = "local_mysql_avipe_host"; Key = "host"; Default = "10.191.249.20" },
        @{ Property = "local_mysql_avipe_port"; Key = "port"; Default = "3306" },
        @{ Property = "local_mysql_avipe_database"; Key = "database"; Default = "avipebd" },
        @{ Property = "local_mysql_avipe_user"; Key = "user"; Default = "avipe" },
        @{ Property = "local_mysql_avipe_password"; Key = "password"; Default = "kv:mysql-avipe-password" }
    )) {
        $value = Get-LocalMysqlAvipeValue -Config $Config -PropertyName $field.Property -DefaultValue $field.Default
        $updatedContent = Set-IniValue -Content $updatedContent -SectionName "mysql_avipe" -KeyName $field.Key -Value $value
    }

    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "credenciais" -KeyName "renajud" -Value (Get-LocalRenajudCredenciais -Config $Config)
    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "credenciais" -KeyName "renajud_client_secret" -Value (Get-LocalRenajudClientSecret -Config $Config)

    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "urls" -KeyName "crcjud_api" -Value (Get-LocalCrcjudApi -Config $Config)
    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "urls" -KeyName "crcjud_api_ca_bundle" -Value (Get-LocalCrcjudCaBundleRelative -Config $Config)
    $crcjudCred = Get-LocalCrcjudCredenciais -Config $Config
    if ($crcjudCred) {
        $updatedContent = Set-IniValue -Content $updatedContent -SectionName "credenciais" -KeyName "crcjud" -Value $crcjudCred
    }

    $updatedContent = Set-IniValue -Content $updatedContent -SectionName "geral" -KeyName "sleep_obitos_segundos" -Value (Get-LocalSleepObitosSegundos -Config $Config)

    $cpfConsulta = Get-LocalCpfConsultaUnica -Config $Config
    if ($cpfConsulta) {
        $updatedContent = Set-IniValue -Content $updatedContent -SectionName "geral" -KeyName "cpf_consulta_unica" -Value $cpfConsulta
    }

    return $updatedContent
}

function Ensure-LocalCrcjudRuntimeAssets {
    param(
        $Config,
        [string] $OverlayRoot,
        [string] $TargetPath
    )

    $relative = Get-LocalCrcjudCaBundleRelative -Config $Config
    $relative = $relative -replace "/", [IO.Path]::DirectorySeparatorChar
    $targetFile = Join-Path $TargetPath $relative
    $targetDir = Split-Path -Parent $targetFile
    if ($targetDir -and -not (Test-Path -LiteralPath $targetDir)) {
        New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
    }

    $overlayFile = Join-Path $OverlayRoot $relative
    if (Test-Path -LiteralPath $overlayFile) {
        Copy-Item -LiteralPath $overlayFile -Destination $targetFile -Force
        return
    }

    if (-not (Test-Path -LiteralPath $targetFile)) {
        Write-Warning @"
CRCJud: arquivo CA nao encontrado em '$relative'.
Copie para RECRIACAO\MODELO_LOCAL\nape-api-overlay\$relative ou gere na versao:
  python -m sites.teste_crcjud_api --gerar-ca-bundle
"@
    }
}

function Assert-LocalConfigStructure {
    param(
        [string] $Content,
        [string] $TargetPath = "",
        $Config = $null
    )

    $updatedContent = Normalize-IniSections -Content $Content
    $sectionNames = [regex]::Matches($updatedContent, '(?m)^\s*\[(.+)\]\s*$') | ForEach-Object { $_.Groups[1].Value }
    $duplicadas = @($sectionNames | Group-Object | Where-Object { $_.Count -gt 1 })
    if ($duplicadas.Count -gt 0) {
        $nomes = ($duplicadas | ForEach-Object { $_.Name }) -join ", "
        throw "O config.ini gerado possui secoes duplicadas: $nomes"
    }

    if ($TargetPath -and $Config) {
        $expected = Get-LocalCodTipoDocumento -Config $Config -TargetPath $TargetPath
        if ($expected) {
            $actual = Get-IniValue -Content $updatedContent -SectionName "eproc_api" -KeyName "cod_tipo_documento"
            if ($actual -ne $expected) {
                throw "O config.ini gerado tem eproc_api.cod_tipo_documento='$actual', mas o padrao local deve seguir o HML ('$expected')."
            }
        }

        $hmlContent = Get-LocalHmlConfigContent -TargetPath $TargetPath
        if ($hmlContent) {
            $expectedBases = Get-IniValue -Content $hmlContent -SectionName "geral" -KeyName "bases"
            if ($expectedBases) {
                $actualBases = Get-IniValue -Content $updatedContent -SectionName "geral" -KeyName "bases"
                if ($actualBases -ne $expectedBases) {
                    throw "O config.ini gerado tem geral.bases='$actualBases', mas o HML define '$expectedBases'."
                }

                $baseLegado = Get-IniValue -Content $hmlContent -SectionName "geral" -KeyName "base_legado"
                if (-not $baseLegado) {
                    $baseLegado = "1g"
                }

                foreach ($code in ($expectedBases -split "," | ForEach-Object { $_.Trim().ToLower() } | Where-Object { $_ })) {
                    if ($code -eq $baseLegado.Trim().ToLower()) {
                        continue
                    }

                    $sectionName = "base:$code"
                    if (-not (Get-IniSectionBlock -Content $hmlContent -SectionName $sectionName)) {
                        continue
                    }

                    if (-not (Get-IniSectionBlock -Content $updatedContent -SectionName $sectionName)) {
                        throw "O config.ini gerado nao possui a secao [$sectionName] exigida pelo multibase do HML."
                    }
                }
            }
        }
    }

    return $updatedContent
}

function Ensure-LocalRuntimeConfig {
    param(
        $Config,
        [string] $TargetPath,
        [string] $OverlayRoot
    )

    Ensure-LocalCrcjudRuntimeAssets -Config $Config -OverlayRoot $OverlayRoot -TargetPath $TargetPath

    $sourcePath = Resolve-LocalConfigSourcePath -TargetPath $TargetPath -OverlayRoot $OverlayRoot
    $configIniPath = Join-Path $TargetPath "config.ini"
    $content = Get-Content -LiteralPath $sourcePath -Raw -Encoding UTF8
    $content = Add-LocalConfigHeader -Content $content
    $updatedContent = Apply-LocalConfigOverrides -Config $Config -Content $content -TargetPath $TargetPath
    $updatedContent = Merge-MultibaseFromHmlConfig -Content $updatedContent -TargetPath $TargetPath
    $updatedContent = Apply-LocalMultibaseKeyVaultAliases -Config $Config -Content $updatedContent
    $updatedContent = Apply-LocalMultibaseEprocApiOverrides -Config $Config -Content $updatedContent
    $updatedContent = Assert-LocalConfigStructure -Content $updatedContent -TargetPath $TargetPath -Config $Config

    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($configIniPath, $updatedContent, $utf8NoBom)

    return [pscustomobject]@{
        SourcePath = $sourcePath
        TargetPath = $configIniPath
    }
}
