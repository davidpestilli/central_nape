# Recriação

Material para **nova máquina**, troca de usuário Windows ou **reparo** de virtualenv/npm sem perder a governança do NAPE_LOCAL.

## Onde está no repositório

Pasta [`RECRIACAO/`](https://github.com/davidpestilli/central_nape/tree/main/RECRIACAO):

| Arquivo | Uso |
|---------|-----|
| `GUIA_RECRIACAO_RAPIDA.md` | Guia enxuto |
| `CHECKLIST_RECRIACAO_NOVA_MAQUINA.md` | Checklist operacional |
| `PROCEDIMENTO_RECRIACAO_NOVA_MAQUINA.md` | Passo a passo longo |
| `MODELO_LOCAL/` | Overlay (`config.ini`, scripts) aplicado sobre o `ajustado` |
| `recriar_ambiente_nape_local.ps1` | Script principal |

Atalho na raiz: `recriar_ambiente_nape_local.bat`.

## O que a recriação faz

1. Cria ou valida estrutura `NAPE_LOCAL` / `central_nape`
2. Baixa versão atual do `nape-api` (PAT + `repo_url`)
3. Prepara `base` e `ajustado`
4. Aplica `MODELO_LOCAL` sobre o `ajustado`
5. Prepara `PAINEL_LOCAL` (venv + frontend)
6. Clona/atualiza `avipe_painel` conforme `avipe_panel_repo_url` e `avipe_root_dir`
7. Repara `.venv` se `pyvenv.cfg` apontar outra máquina
8. Instala deps Python e `npm ci` / `npm install` no React
9. Define versão ativa quando aplicável

## Credenciais necessárias

No `.env` da raiz (não versionado):

```env
NAPE_AZDO_PAT=...
AZURE_TENANT_ID=...
AZURE_CLIENT_ID=...
AZURE_CLIENT_SECRET=...
```

Cada usuário gera o próprio PAT no Azure DevOps.

## Toolchain (`FERRAMENTAS/lib_nape_local_toolchain.ps1`)

| Componente | Comportamento |
|------------|----------------|
| **Python 3.11** | Valida `.venv`; recria com `py -3.11` se inválida |
| **Node/npm** | PATH → `winget install OpenJS.NodeJS.LTS` → zip LTS em `FERRAMENTAS/runtime/` |
| **Frontend** | `npm ci` ou `npm install` em `PAINEL_LOCAL/frontend` |

`abrir_central_nape_react.bat` também tenta resolver npm, mas venv inválida exige recriação.

## `avipe_root_dir` em outra máquina

Se apontar para perfil de **outro** usuário (`C:\Users\outro\...`), o recriador **pula** AVIPE e continua NAPE + central. Ajuste `nape_local.config.json` para o perfil atual e configure `config.ini` do painel.

## Após recriar

1. Abrir central e salvar credenciais na UI se necessário
2. Conferir `ATIVOS/VERSAO_ATIVA.txt`
3. Teste mínimo: iniciar `nape-api` da versão ativa, health, worker
4. Marcar checklist em `CHECKLIST_RECRIACAO_NOVA_MAQUINA.md`

## Relação com verificação diária

| Situação | Ferramenta |
|----------|------------|
| Máquina nova ou venv quebrada | `recriar_ambiente_nape_local.bat` |
| Máquina saudável, só commit novo | `verificar_atualizar_nape_local.bat` |

## Documentos irmãos no repo

- [`RECRIACAO/README_RECRIACAO.md`](https://github.com/davidpestilli/central_nape/blob/main/RECRIACAO/README_RECRIACAO.md)
- [`README_GERAL.md`](https://github.com/davidpestilli/central_nape/blob/main/README_GERAL.md) (visão geral)