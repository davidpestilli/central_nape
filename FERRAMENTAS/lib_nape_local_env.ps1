function Get-NapeEnvironmentValue {
    param([string] $Name)

    foreach ($scope in @("Process", "User", "Machine")) {
        $value = [Environment]::GetEnvironmentVariable($Name, $scope)
        if ($value) {
            return $value
        }
    }

    return ""
}

function Import-NapeLocalEnvironment {
    param(
        [string] $Root,
        [string] $PatVariableName = "NAPE_AZDO_PAT"
    )

    $localValues = @{}
    $envPath = Join-Path $Root ".env"
    if (Test-Path -LiteralPath $envPath) {
        foreach ($line in Get-Content -LiteralPath $envPath -Encoding UTF8) {
            $line = $line.TrimStart([char] 0xFEFF)
            if ($line -match '^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$') {
                $name = $Matches[1]
                $value = $Matches[2].Trim()
                if ($value.StartsWith('"') -and $value.EndsWith('"')) {
                    $value = $value.Substring(1, $value.Length - 2)
                }
                elseif ($value.StartsWith("'") -and $value.EndsWith("'")) {
                    $value = $value.Substring(1, $value.Length - 2)
                }
                else {
                    $value = [regex]::Replace($value, '\s+#.*$', '')
                }
                $localValues[$name] = $value
            }
        }
    }

    $credentialNames = @(
        "AZURE_TENANT_ID",
        "AZURE_CLIENT_ID",
        "AZURE_CLIENT_SECRET",
        $PatVariableName,
        "azure_git_credential"
    ) | Select-Object -Unique

    foreach ($name in $credentialNames) {
        if ($localValues.ContainsKey($name)) {
            $value = [string] $localValues[$name]
        }
        else {
            $value = Get-NapeEnvironmentValue -Name $name
        }
        if ($value) {
            [Environment]::SetEnvironmentVariable($name, $value, "Process")
        }
    }

    if (-not [Environment]::GetEnvironmentVariable($PatVariableName, "Process")) {
        if ($localValues.ContainsKey("azure_git_credential")) {
            [Environment]::SetEnvironmentVariable($PatVariableName, [string] $localValues["azure_git_credential"], "Process")
        }
        else {
            $gitCredential = Get-NapeEnvironmentValue -Name "azure_git_credential"
            if ($gitCredential) {
                [Environment]::SetEnvironmentVariable($PatVariableName, $gitCredential, "Process")
            }
        }
    }

    Import-NapeLocalWatcherDevPrincipal -Root $Root
}

function Import-NapeLocalWatcherDevPrincipal {
    param([string] $Root)

    $configPath = Join-Path $Root "nape_local.config.json"
    if (-not (Test-Path -LiteralPath $configPath)) {
        return
    }

    $config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
    $email = [string] $config.local_watcher_principal
    if ($email -and $email.Contains("@")) {
        [Environment]::SetEnvironmentVariable("WATCHER_DEV_PRINCIPAL", $email.Trim(), "Process")
    }
}
