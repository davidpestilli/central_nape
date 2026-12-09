# Painel local

A **central operacional** (`PAINEL_LOCAL`) é a interface principal do NAPE_LOCAL: React no navegador, Django servindo APIs e executando ações sobre versões, Git, espelho e fluxogramas.

## Como subir

```bat
abrir_central_nape_react.bat
```

O launcher (`PAINEL_LOCAL/iniciar_central_react.ps1`) valida venv Python 3.11, resolve Node/npm (PATH ou `FERRAMENTAS/runtime/`) e inicia Vite + `runserver` Django.

## URLs

| Recurso | URL |
|---------|-----|
| App React | `http://127.0.0.1:5173/` |
| API Django | `http://127.0.0.1:8787/` |
| Legado | `http://127.0.0.1:8787/legado/` |
| Deep link por aba | `?tab=<id>` (ex.: `?tab=espelho`) |

## Abas

| `tab` | Nome na UI | Função resumida |
|-------|------------|-----------------|
| `rotina` | Rotina diária | Canal do dia, comparação remoto/local, iniciar/parar/reiniciar NAPE |
| `branching` | Branching | Planejar branch, workspace, diff, commit, push, PR |
| `monitoramento` | Monitoramento | Status worker, logs, saúde operacional |
| `regras` | Regras do robô | Fluxogramas versionados (endereços / óbitos) |
| `otp` | OTP local | Fluxo OTP do painel do `nape-api` |
| `espelho` | Espelho | Pipeline PRD → staging → MySQL APP |
| `configuracao` | Configuração | PAT, Azure, parâmetros salvos no perfil Windows |

Definição no código: [`frontend/src/constants/tabs.ts`](https://github.com/davidpestilli/central_nape/blob/main/PAINEL_LOCAL/frontend/src/constants/tabs.ts).

## Padrão de ações backend

Muitas operações passam por `POST /api/acao/` com **ação nomeada** (`execute_named_action` em `painel/services.py`): iniciar sistema, criar branch, espelho download/apply, criar pull request, etc.

Fluxogramas usam rotas dedicadas sob `/api/fluxo/` — ver [Fluxogramas](https://github.com/davidpestilli/central_nape/wiki/Fluxogramas-Regras-do-Robo).

## Stack frontend

- **React** + **Vite** + **TypeScript** + **Tailwind**
- Fluxogramas: React Flow (aba Regras), layout salvo separado da definição IA
- Estado de aba na query string para compartilhar links operacionais

Build de produção opcional em `frontend/dist/`; desenvolvimento usa Vite com proxy para Django.

## Stack backend

- **Django** (`central_operacional/settings.py`)
- Testes em `painel/tests.py`, `test_espelho.py`, etc.
- `.env` na **raiz do repositório** (`central_nape/.env`) para `SUPABASE_*`, credenciais Azure e PAT

## Legado

O frontend Django antigo foi movido para `PAINEL_LOCAL/Legado/`. Use apenas para consulta ou compatibilidade:

```bat
PAINEL_LOCAL\Legado\abrir_central_nape_legado.bat
```

## Documentação técnica no repo

| Documento | Conteúdo |
|-----------|----------|
| [`FLUXOGRAMAS_VERSIONADOS.md`](https://github.com/davidpestilli/central_nape/blob/main/PAINEL_LOCAL/docs/FLUXOGRAMAS_VERSIONADOS.md) | Modelo Supabase, APIs, UI |
| [`PLANO_ESPELHAMENTO_PRD_MYSQL_APP.md`](https://github.com/davidpestilli/central_nape/blob/main/PAINEL_LOCAL/docs/PLANO_ESPELHAMENTO_PRD_MYSQL_APP.md) | Decisões de produto do Espelho |
| [`IMPLEMENTACAO_ESPELHO_FASES.md`](https://github.com/davidpestilli/central_nape/blob/main/PAINEL_LOCAL/docs/IMPLEMENTACAO_ESPELHO_FASES.md) | Fases F0–F7 |
| [`frontend/docs/UX_REFORMULACAO.md`](https://github.com/davidpestilli/central_nape/blob/main/PAINEL_LOCAL/frontend/docs/UX_REFORMULACAO.md) | Notas de UX |

## Variáveis úteis

| Variável | Efeito |
|----------|--------|
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | Persistência de fluxogramas (backend only) |
| `NAPE_AZDO_PAT` / `azure_git_credential` | Azure DevOps |
| `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` | Key Vault e integrações Azure |

Sem Supabase configurado, fluxogramas caem no espelho local `ATIVOS/fluxogramas_mirror.json` (não versionado).