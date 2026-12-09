# Central NAPE (NAPE_LOCAL)

**Central NAPE** é a base de **governança local** do projeto **NAPE** no ambiente do TJSP: versões do [`nape-api`](https://dev.azure.com/tjsp/Nape/_git/nape-api) (Azure DevOps), **central operacional** (React + Django), integração com **OTP**, **AVIPE Painel**, espelhamento **PRD → MySQL APP** e fluxo de **branch / pull request**.

Repositório: [github.com/davidpestilli/central_nape](https://github.com/davidpestilli/central_nape)

[![Wiki](https://img.shields.io/badge/wiki-documenta%C3%A7%C3%A3o-1a7f37)](https://github.com/davidpestilli/central_nape/wiki)
![Windows](https://img.shields.io/badge/Windows-10%2F11-0078d4?logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776ab?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-Vite-61dafb?logo=react&logoColor=white)
![Django](https://img.shields.io/badge/Django-API-092e20?logo=django&logoColor=white)

## O que você encontra aqui

| Peça | Descrição |
|------|-----------|
| **`VERSOES/`** | Uma pasta por versão do bot: `base` (cópia limpa do remoto) e `ajustado` (execução local) |
| **`PAINEL_LOCAL/`** | Central operacional — frontend **React** (Vite) e backend **Django** (APIs e ações) |
| **`ATIVOS/`** | Versão ativa (`VERSAO_ATIVA.txt`), estado de branching, espelhos locais |
| **`RECRIACAO/`** | Remontagem em nova máquina + overlay `MODELO_LOCAL` |
| **`FERRAMENTAS/`** | PowerShell compartilhado, espelho PRD→APP, publicação da wiki |
| **`nape-api` (ativa)** | Bot NAPE em execução; caminho definido pela versão ativa (não versionado em `VERSOES/` no Git) |

O código oficial do robô permanece no **Azure DevOps**; este repositório guarda governança, central e automações locais.

## Documentação

| Onde | Conteúdo |
|------|----------|
| **[Wiki](https://github.com/davidpestilli/central_nape/wiki)** | Onboarding, arquitetura, operação diária, branching, espelho, recriação |
| [`README_GERAL.md`](README_GERAL.md) | Visão operacional detalhada e regras de versão/branch |
| [`GUIA_OPERACAO_DIARIA.md`](GUIA_OPERACAO_DIARIA.md) | Fluxo do dia a dia |
| [`MEMORIA_GERAL.md`](MEMORIA_GERAL.md) | Linha do tempo e decisões |
| [`docs/wiki/`](docs/wiki/) | Fonte Markdown da wiki (publicar com `FERRAMENTAS\publicar_wiki.ps1`) |

## Pré-requisitos

- **Windows** (scripts `.bat` / PowerShell, venv Python)
- **Python 3.11** — `nape-api` e `PAINEL_LOCAL`
- **Git** — este repo e clone do `nape-api` (PAT Azure DevOps)
- **Node.js 20+** — frontend React (a recriação pode instalar via winget)
- **Credenciais pessoais** — `NAPE_AZDO_PAT`, `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` (arquivo `.env` na raiz, não versionado)

## Início rápido

```powershell
git clone https://github.com/davidpestilli/central_nape.git
cd central_nape
```

Recriar ambiente (primeira vez ou nova máquina):

```bat
recriar_ambiente_nape_local.bat
```

Abrir a central:

```bat
abrir_central_nape_react.bat
```

| Serviço | URL padrão |
|---------|------------|
| Central React | http://127.0.0.1:5173/ |
| Backend Django | http://127.0.0.1:8787/ |
| AVIPE Painel | http://127.0.0.1:8000/ |

Verificação de nova versão do remoto:

```bat
verificar_atualizar_nape_local.bat
```

Passo a passo completo: [Wiki → Começando](https://github.com/davidpestilli/central_nape/wiki/Comecando).

## Central operacional (abas)

Rotina diária · Branching · Monitoramento · Regras do robô · OTP local · Espelho · Configuração — ver [Wiki → Painel local](https://github.com/davidpestilli/central_nape/wiki/Painel-Local).

## Estrutura de versão

- **`base`** — referência limpa do commit recebido
- **`ajustado`** — mesma aplicação + `config.ini`, `.venv` e scripts locais
- **`branch`** — só quando a mudança deve virar histórico compartilhado no Azure DevOps (origem: commit da `base`, não o `ajustado` informal)

Critérios e checklist: [Wiki → Versões e governança](https://github.com/davidpestilli/central_nape/wiki/Versoes-e-Governanca) e [`CHECKLIST_NOVA_VERSAO.md`](CHECKLIST_NOVA_VERSAO.md).

## Configuração local

- [`nape_local.config.json`](nape_local.config.json) — URL do remoto, branches, MySQL APP, AVIPE, Key Vault
- [`.env.example`](PAINEL_LOCAL/.env.example) — referência de variáveis da central (copiar para `.env` na raiz conforme documentação)

## Licença e uso

Ambiente interno TJSP / operação local. Não commitar `.env`, `VERSOES/` nem artefatos de runtime em `FERRAMENTAS/runtime/`.