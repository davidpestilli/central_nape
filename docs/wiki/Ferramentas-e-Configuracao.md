# Ferramentas e configuração

Scripts compartilhados, bibliotecas PowerShell e pontos de configuração que amarram automação, central e `nape-api`.

## `nape_local.config.json` (raiz)

JSON versionado com defaults operacionais. Campos principais:

| Grupo | Campos | Notas |
|-------|--------|-------|
| Git remoto | `repo_name`, `repo_url`, `branch`, `official_branch`, `work_branch` | Azure DevOps `nape-api` |
| Auth | `pat_env_var` (`NAPE_AZDO_PAT`), `pat_username` | PAT no `.env` |
| AVIPE | `avipe_root_dir`, `avipe_panel_repo_url`, `avipe_panel_url` | Path = `{root}/avipe_painel` |
| MySQL APP | `local_mysql_avipe_*` | Usado por espelho e validações |
| Key Vault | `local_key_vault_url` | Ex.: `https://nape-app-kv.vault.azure.net/` |
| Ajustes locais | `local_sigla_usuario`, `local_renajud_*`, `local_crcjud_*`, … | Mesclados no `config.ini` |

> [!WARNING]
> Segredos sensíveis devem usar referência `kv:` no `config.ini` do bot, não valores permanentes no JSON. O cofre `nape-hml-kv` pode exigir RBAC que a identidade local não possui — preferir `nape-app-kv` autorizado.

## `.env` (raiz, não versionado)

```env
NAPE_AZDO_PAT=
AZURE_TENANT_ID=
AZURE_CLIENT_ID=
AZURE_CLIENT_SECRET=
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
```

Opcional: `azure_git_credential` como alias do PAT. Precedência: variáveis do processo > `.env`.

## Bibliotecas PowerShell (`FERRAMENTAS/`)

| Módulo | Função |
|--------|--------|
| `lib_nape_local_config.ps1` | Leitura de `nape_local.config.json` |
| `lib_nape_local_env.ps1` | Carrega credenciais do `.env` |
| `lib_nape_local_toolchain.ps1` | Python 3.11, npm, validação de venv |
| `reaplicar_config_ajustado.ps1` | Reaplica overlay de config na versão ativa |

Runtime portátil (gitignored): `FERRAMENTAS/runtime/` (Node zip quando winget não resolve).

## Scripts na raiz

| Script | Função |
|--------|--------|
| `verificar_atualizar_nape_local.ps1` | Sincronização de versões |
| `recriar_ambiente_nape_local.ps1` | Delega para `RECRIACAO/` |

## Espelho PRD → APP

Pacote Python em [`FERRAMENTAS/espelho_prd_mysql_app/`](https://github.com/davidpestilli/central_nape/tree/main/FERRAMENTAS/espelho_prd_mysql_app). CLI:

```text
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py status
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py schema-check
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py download --run-id <uuid>
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py apply --run-id <uuid> --confirm
```

Leitura detalhada: [Espelho PRD → APP](https://github.com/davidpestilli/central_nape/wiki/Espelho-PRD-APP).

## `RECRIACAO/MODELO_LOCAL`

Contém overlay para nova versão `ajustado`:

- `nape-api-overlay/config.ini` (template)
- Scripts de início/parada locais

Aplicado automaticamente na recriação ou atualização de versão.

## Variáveis de ambiente Windows (Azure)

Além do `.env`, a central pode persistir credenciais no perfil do usuário via aba **Configuração** — útil para `DefaultAzureCredential` e resolução `kv:` no runtime do bot.

## Onde ajustar após mudança de máquina

1. `nape_local.config.json` → `avipe_root_dir`, paths MySQL se necessário
2. `.env` → PAT e Azure
3. `recriar_ambiente_nape_local.bat`
4. Conferir `ATIVOS/CAMINHOS_UTEIS.md`