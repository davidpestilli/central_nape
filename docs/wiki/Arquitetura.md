# Arquitetura

Visão das pastas, dos papéis `base` / `ajustado` / `branch` e de como a central se conecta ao `nape-api`, Azure e AVIPE.

## Mapa lógico

```
central_nape (NAPE_LOCAL)/
├── nape_local.config.json     # remoto, branches, MySQL, avipe, Key Vault
├── .env                       # credenciais locais (não versionado)
├── ATIVOS/                    # versão ativa, fluxos de branch, espelhos locais
├── VERSOES/<id>/              # uma versão por pasta
│   ├── base/nape-api          # cópia limpa do Git remoto
│   ├── ajustado/nape-api      # espelho operacional local
│   └── VERSAO.md              # registro da versão
├── PAINEL_LOCAL/              # central React + Django
├── RECRIACAO/                 # remontagem + MODELO_LOCAL
└── FERRAMENTAS/               # PowerShell, espelho PRD→APP, libs
```

```
                    ┌─────────────────────┐
                    │  Central React      │
                    │  :5173              │
                    └──────────┬──────────┘
                               │ REST
                    ┌──────────▼──────────┐
                    │  Django (painel)    │
                    │  :8787              │
                    └──────────┬──────────┘
           ┌───────────────────┼───────────────────┐
           │                   │                   │
    ┌──────▼──────┐    ┌───────▼───────┐   ┌──────▼──────┐
    │ nape-api    │    │ Supabase      │   │ avipe_painel│
    │ (ajustado)  │    │ fluxogramas   │   │ :8000       │
    └──────┬──────┘    └───────────────┘   └─────────────┘
           │
    ┌──────▼──────┐         ┌──────────────┐
    │ MySQL APP   │◄────────│ Espelho CLI  │── read ──► MySQL PRD
    │ (local)     │  apply  │ (FERRAMENTAS)│
    └─────────────┘         └──────────────┘
```

> O diagrama acima está em ASCII porque o GitHub Wiki **não** renderiza Mermaid — ver [Recursos da wiki](https://github.com/davidpestilli/central_nape/wiki/Recursos-da-Wiki).

## Três papéis de código

| Papel | Onde | Função |
|-------|------|--------|
| **`base`** | `VERSOES/<id>/base/nape-api` | Referência limpa do commit recebido do Azure DevOps |
| **`ajustado`** | `VERSOES/<id>/ajustado/nape-api` | Mesma aplicação + infraestrutura local (`config.ini`, scripts, `.venv`) |
| **`branch`** | workspace Git na versão ou pasta dedicada | Linha de desenvolvimento que **merece** histórico compartilhado |

Regra prática: branch **não** nasce informalmente do `ajustado`; origem correta é o commit da **`base`**. Detalhes em [Versões e governança](https://github.com/davidpestilli/central_nape/wiki/Versoes-e-Governanca) e [Branching](https://github.com/davidpestilli/central_nape/wiki/Branching-e-Pull-Requests).

## Identificador de versão

Padrão de pasta:

```text
AAAA-MM-DD_<commit-curto>
```

Exemplo: `2026-12-04_d692114`. O arquivo `ATIVOS/VERSAO_ATIVA.txt` contém apenas esse identificador.

## `nape_local.config.json`

Fonte única para automações PowerShell e defaults da central:

| Campo (exemplos) | Uso |
|------------------|-----|
| `repo_url`, `branch`, `official_branch`, `work_branch` | Sincronização e rotina diária |
| `pat_env_var`, `pat_username` | Autenticação Azure DevOps |
| `avipe_root_dir`, `avipe_panel_*` | Localização e health do AVIPE Painel |
| `local_mysql_avipe_*` | MySQL APP local (espelho e bot) |
| `local_key_vault_url` | Cofre autorizado na máquina |

Valores sensíveis preferem `kv:` no `config.ini` do `nape-api`, não texto claro no JSON — ver memória do projeto sobre RENAJUD e RBAC.

## Central operacional (`PAINEL_LOCAL`)

| Camada | Tecnologia | Responsabilidade |
|--------|------------|------------------|
| Frontend | React, Vite, TypeScript, Tailwind | Abas operacionais, fluxogramas, branching UI |
| Backend | Django | APIs REST, ações nomeadas, integração Supabase (service role) |
| Legado | Django templates em `Legado/` | Interface antiga preservada em `/legado/` |

Especificação das abas: [Painel local](https://github.com/davidpestilli/central_nape/wiki/Painel-Local).

## Repositórios externos

| Repositório | Hospedagem | Relação |
|-------------|------------|---------|
| `nape-api` | Azure DevOps `tjsp/Nape` | Código do bot; versões locais em `VERSOES/` |
| `avipe_painel` | GitHub `davidpestilli/avipe_painel` | Painel auxiliar; path `{avipe_root_dir}/avipe_painel` |
| `avipe_painel_sync` | (máquina local) | Scripts de carga PRD usados pelo espelho |

## Documentação no repositório vs wiki

| usar **wiki** | usar **arquivos no repo** |
|---------------|---------------------------|
| Onboarding e visão operacional | `MEMORIA_GERAL.md`, linha do tempo |
| Guias por aba | `PAINEL_LOCAL/docs/*.md` |
| Checklists vivos | `CHECKLIST_NOVA_VERSAO.md`, `RECRIACAO/*.md` |

A wiki **linka** os documentos técnicos; evita duplicar tabelas longas dos planos de implementação.