# Versões e governança

Como o NAPE_LOCAL organiza cada entrega do `nape-api` e quando promover mudanças para branch Git.

## Pasta `VERSOES/`

Cada versão recebida ou preparada ganha um diretório:

```text
VERSOES/2026-12-04_d692114/
  base/nape-api/       # clone limpo no commit registrado
  ajustado/nape-api/   # cópia operacional local
  VERSAO.md            # resumo, commit, decisões
  branch/ ou registro  # quando houver linha de desenvolvimento
```

Identificador: `AAAA-MM-DD_<commit-curto>`.

## `ATIVOS/`

| Arquivo | Função |
|---------|--------|
| `VERSAO_ATIVA.txt` | Uma linha com o id da versão em uso |
| `CAMINHOS_UTEIS.md` | Paths rápidos para base/ajustado |
| `branch_flow_state.json` | Estado do fluxo branching (PRs, etapas) |
| `fluxogramas_mirror.json` | Fallback local sem Supabase (gitignored) |

## Ciclo de vida de uma versão

```
Remoto Azure DevOps
        │
        ▼
  verificar_atualizar / recriação
        │
        ├──► base/     (referência Git limpa)
        │
        └──► ajustado/ (config.ini, .venv, scripts locais)
                 │
                 ├── operação diária
                 │
                 └── branch? (só se mudança merecer histórico)
```

## Preparo do `ajustado`

Ao criar uma versão, a rotina típica:

1. Copiar `base` → `ajustado`
2. Gerar `config.ini` a partir de `config.hml.ini` / example da base, com merges locais (Key Vault, MySQL, login eProc, multibase quando aplicável — ver `MEMORIA_GERAL`)
3. Criar `.venv` Python 3.11 e instalar `requirements.txt`
4. Copiar scripts `iniciar_*`, `parar_*`, `status_*` do `MODELO_LOCAL`
5. Só **ativar** quando existir `config.ini`, venv, scripts e `VERSAO.md`

## Quando ativar nova versão

Critérios mínimos (ver também [Checklist](https://github.com/davidpestilli/central_nape/wiki/Checklist-Nova-Versao)):

- Ambiente sobe com um comando
- Painel e `/health` OK
- Worker e OTP respondem
- Sem regressão conhecida vs versão anterior

Atualizar `ATIVOS/VERSAO_ATIVA.txt` e `CAMINHOS_UTEIS.md`.

## Base vs ajustado vs branch

| Pergunta | Resposta na prática |
|----------|---------------------|
| O que veio do TJSP? | `base` |
| O que roda na sua máquina hoje? | `ajustado` da versão ativa |
| O que volta para o Azure DevOps? | commits na **branch** criada da `base`, nunca scripts locais soltos |

**Não publicar** com o código do bot:

- `iniciar_nape_local.ps1`, `parar_nape_local.ps1`, `status_nape_local.ps1` (necessários localmente, fora do commit remoto de funcionalidade)

## Automação na raiz

| Script | Função |
|--------|--------|
| `verificar_atualizar_nape_local.ps1` | Detecta commit novo, pode criar estrutura em `VERSOES/` |
| `recriar_ambiente_nape_local.ps1` | Remontagem completa |

Configuração: `nape_local.config.json` + PAT em `NAPE_AZDO_PAT`.

## Registro histórico

Toda decisão estrutural relevante deve aparecer em:

- `MEMORIA_GERAL.md` (linha do tempo)
- `VERSAO.md` da pasta da versão
- Esta wiki (visão estável); detalhes pontuais permanecem na memória no repositório

## Nova versão manual

Siga o checklist dedicado: [Checklist — nova versão](https://github.com/davidpestilli/central_nape/wiki/Checklist-Nova-Versao).