# Central NAPE (NAPE_LOCAL)

**Central NAPE** é a base de governança local do projeto **NAPE** no ambiente do TJSP: versões do `nape-api`, central operacional (React + Django), integração com **OTP**, **AVIPE Painel**, espelhamento **PRD → MySQL APP** e fluxo de **branch / pull request** no Azure DevOps.

[![Repo](https://img.shields.io/badge/reposit%C3%B3rio-davidpestilli%2Fcentral__nape-0969da?logo=github&logoColor=white)](https://github.com/davidpestilli/central_nape)
[![Wiki](https://img.shields.io/badge/wiki-%C3%ADndice%20completo-1a7f37)](https://github.com/davidpestilli/central_nape/wiki)
![Windows](https://img.shields.io/badge/Windows-10%2F11-0078d4?logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776ab?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-Vite-61dafb?logo=react&logoColor=white)

## Por onde começar

| Página | Para quê |
|--------|----------|
| **[Começando](https://github.com/davidpestilli/central_nape/wiki/Comecando)** | Clone, recriação do ambiente, primeira abertura da central |
| **[Arquitetura](https://github.com/davidpestilli/central_nape/wiki/Arquitetura)** | Pastas, `base` / `ajustado` / `branch`, integrações |
| **[Painel local](https://github.com/davidpestilli/central_nape/wiki/Painel-Local)** | Abas da central React, URLs e backend Django |
| **[Operação diária](https://github.com/davidpestilli/central_nape/wiki/Operacao-Diaria)** | Rotina do dia, credenciais, cenários |
| **[Versões e governança](https://github.com/davidpestilli/central_nape/wiki/Versoes-e-Governanca)** | `VERSOES/`, nova versão, ativação |
| **[Branching e pull requests](https://github.com/davidpestilli/central_nape/wiki/Branching-e-Pull-Requests)** | Workspace, commit, push, PR no Azure DevOps |
| **[Recriação](https://github.com/davidpestilli/central_nape/wiki/Recriacao)** | Nova máquina, checklist, `MODELO_LOCAL` |
| **[Recursos da wiki](https://github.com/davidpestilli/central_nape/wiki/Recursos-da-Wiki)** | O que o GitHub Wiki oferece — e o que **não** faz |

## As peças

| Peça | O que é |
|------|---------|
| **`VERSOES/`** | Uma pasta por versão recebida: `base` (limpa), `ajustado` (operacional local), `branch` quando existir |
| **`PAINEL_LOCAL/`** | Central: frontend React (Vite) + backend Django + Supabase para fluxogramas |
| **`nape-api` (versão ativa)** | Bot NAPE em execução; caminho em `ATIVOS/VERSAO_ATIVA.txt` |
| **`avipe_painel`** | Painel AVIPE no GitHub; caminho derivado de `avipe_root_dir` no config |
| **`FERRAMENTAS/`** | Scripts PowerShell, espelho PRD→APP, bibliotecas de config |
| **`RECRIACAO/`** | Procedimentos e overlay `MODELO_LOCAL` para remontar o ambiente |

## URLs operacionais (padrão local)

| Serviço | URL |
|---------|-----|
| Central React | `http://127.0.0.1:5173/` |
| Backend Django | `http://127.0.0.1:8787/` |
| Legado Django | `http://127.0.0.1:8787/legado/` |
| AVIPE Painel | `http://127.0.0.1:8000/` |
| `nape-api` (versão ativa) | painel/worker conforme scripts da pasta `ajustado` |

> [!NOTE]
> Na máquina de referência a raiz costuma ser `C:\Users\<usuario>\projetos\central_nape` ou `NAPE_LOCAL`. O repositório Git é [`davidpestilli/central_nape`](https://github.com/davidpestilli/central_nape); o código do bot oficial continua no **Azure DevOps** (`nape-api`).

## Atalhos na raiz do repositório

| Arquivo | Função |
|---------|--------|
| `abrir_central_nape_react.bat` | Sobe frontend + backend da central |
| `verificar_atualizar_nape_local.bat` | Compara remoto e prepara nova versão se necessário |
| `recriar_ambiente_nape_local.bat` | Recriação completa (nova máquina ou reparo de venv/npm) |

## Estado documental

- [x] Governança `base` / `ajustado` / critério de branch
- [x] Central React com abas Rotina, Branching, Monitoramento, Regras, OTP, Espelho, Configuração
- [x] Fluxogramas versionados (Supabase ou espelho local)
- [x] Pipeline Espelho PRD → MySQL APP (`FERRAMENTAS/espelho_prd_mysql_app`)
- [x] Criação de PR na central (Azure DevOps)
- [ ] Conteúdo técnico longo permanece em `docs/` no repositório — a wiki **explica**; os arquivos em `PAINEL_LOCAL/docs/` **especificam**

---

*Última revisão: dezembro de 2026.*