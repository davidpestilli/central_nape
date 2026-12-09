# Branching e pull requests

Fluxo na aba **Branching** da central para levar mudanças selecionadas do ambiente local ao Azure DevOps, com validação, commit, push e PR.

## Dois modos

| Modo | Quando usar |
|------|-------------|
| **Nova branch** | A partir do commit da `base` da versão escolhida |
| **Branch existente** | Checkout de `origin/<nome-completo>` (ex.: `codex/telemetria-localizadores-hml`) |

## Ordem segura (ambos os modos)

1. **Preparar** — workspace e diff
2. **Revisar** diff entre o que será versionado e o remoto
3. **Selecionar** arquivos de código (excluir infra local)
4. **Criar workspace** Git na versão
5. **Validar** — baseline: sobe temporariamente o `ajustado` de origem, captura estado, testa branch
6. **Criar commit** da seleção
7. **Push** (bloqueado sem validação aprovada e sem commit)
8. **Pull request** (bloqueado sem push)

Estado persistido em `ATIVOS/branch_flow_state.json`.

## Planejamento (tipo, nome, motivo)

Na etapa **Planejar**:

- **Tipo** + **nome curto** → nome remoto `tipo/versao-nome-curto`
- **Motivo** → corpo da mensagem de commit no Azure DevOps  
  - Linha 1: `tipo: nome-curto`  
  - Corpo: texto do motivo

Se o motivo for editado depois do planejamento, a versão vigente no formulário vale na hora de **Criar commit**.

## O que não entra no commit remoto

Scripts puramente locais de ciclo de vida (`iniciar_nape_local.ps1`, etc.) — necessários para executar, mas não fazem parte da entrega funcional ao repositório `nape-api`.

## Pull request (etapa 6)

Após push bem-sucedido:

1. Escolher destino: `main`, `dev` ou **ambos** (publicação dupla)
2. Preencher **título** e **descrição** do PR
3. Confirmar **Criar pull request**

- Origem: sempre `full_branch_name` publicada no fluxo
- Se já existir PR ativo mesma origem/destino, a central **reutiliza** o link
- Ação backend: `criar_pull_request_branch_local`

### Revisores padrão (fixos na central)

- `plucena@tjsp.jus.br`
- `ksilva2@tjsp.jus.br`
- `fesouza@tjsp.jus.br`

### Permissões do PAT

O PAT na Configuração precisa permitir **push** e **criação de PR** (escopo típico: Code Read & write). URL do repositório em `nape_local.config.json` deve ser a do Azure DevOps (`dev.azure.com/.../_git/nape-api`).

## Validação (baseline)

A validação:

1. Inicia temporariamente a versão `ajustado` que originou o workspace
2. Captura aplicação, worker e OTP
3. Encerra essa versão
4. Testa a branch
5. Ao final, a branch volta como ambiente ativo

## Branch existente — passos fechados

1. Selecionar versão correspondente
2. Tipo: branch existente
3. Informar nome completo remoto
4. Preparar → workspace → validar → commit → push → PR se necessário

Modo faz checkout de `origin/<branch>` **sem** criar branch remota nova.

## Registro obrigatório após entrega

- `VERSAO.md` da versão (nome da branch, links PR)
- `MEMORIA_GERAL.md` (decisão e links)
- Atualizar esta wiki apenas se o **processo** mudar (não cada PR)

## Pergunta filtro (reprise)

> *Essa mudança precisa continuar existindo como histórico de código, além desta máquina e desta versão?*

**Não** → `ajustado` apenas. **Sim** → fluxo desta página.

Documento de referência: [`FERRAMENTAS/MODELO_REGISTRO_BRANCH.md`](https://github.com/davidpestilli/central_nape/blob/main/FERRAMENTAS/MODELO_REGISTRO_BRANCH.md).