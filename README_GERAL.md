# NAPE_LOCAL

**Wiki (GitHub):** [central_nape/wiki](https://github.com/davidpestilli/central_nape/wiki) — fonte versionada em [`docs/wiki/`](docs/wiki/). Publicar atualizações: `FERRAMENTAS\publicar_wiki.ps1`.

Este diretorio e a base de governanca local do projeto NAPE no ambiente do TJSP.

Hoje ele organiza:

- versoes limpas e ajustadas do `nape-api`
- a central operacional local
- a documentacao de memoria, operacao e recriacao
- a integracao local com OTP e AVIPE Painel

## Estado operacional atual

Na sexta-feira, 21 de agosto de 2026, o ambiente local esta organizado assim:

- repositorio governado:
  `C:\Users\dpestilli\projetos\NAPE_LOCAL`
- central operacional:
  `C:\Users\dpestilli\projetos\NAPE_LOCAL\PAINEL_LOCAL`
- versao ativa do `nape-api`:
  controlada por `ATIVOS\VERSAO_ATIVA.txt`
- AVIPE Painel integrado:
  `C:\Users\dpestilli\projetos\avipe_painel`

Importante:

- o `avipe_painel` nao fica mais dentro de `TJSP_AVIPE`
- a central local resolve esse caminho a partir de `nape_local.config.json`
- hoje o valor de `avipe_root_dir` esta em `C:\Users\dpestilli\projetos`
- por isso, a central procura o painel em `C:\Users\dpestilli\projetos\avipe_painel`

## Objetivo pratico

O `NAPE_LOCAL` foi organizado para:

1. preservar uma copia limpa de cada versao recebida
2. preservar uma copia ajustada como espelho inicial da base, pronta para novas modificacoes locais
3. registrar o historico tecnico e operacional das mudancas
4. verificar de forma padronizada se o `nape-api` local ainda e a versao mais atual
5. manter a central atual enxuta, sem misturar a interface legada com a aplicacao em uso

## Regra para criacao de branch

Quando houver interesse em evoluir codigo a partir de uma versao local, a branch nao deve nascer da pasta `ajustado` como origem informal.

O fluxo recomendado e:

1. manter a `base` como referencia limpa do que veio do repositorio
2. manter a `ajustado` como espelho operacional local da `base`
3. criar branch apenas quando houver intencao de preservar historico de desenvolvimento
4. fazer a branch nascer do commit da `base` daquela versao
5. promover para a branch somente as mudancas do `ajustado` que realmente devem virar codigo versionado

Em outras palavras:

- `base` guarda a origem confiavel
- `ajustado` guarda a adaptacao local
- `branch` guarda a evolucao que merece continuar existindo como linha de codigo

Essa separacao evita misturar:

- infraestrutura local de execucao
- correcao funcional
- experimento temporario
- mudanca que ainda nao deve entrar no historico

## Estrutura principal

### `VERSOES`

Contem uma pasta para cada versao recebida ou preparada.

Padrao:

`AAAA-MM-DD_<commit-curto>`

Dentro de cada versao:

- `base`
  copia limpa do `nape-api`, sem adaptacoes locais
- `ajustado`
  copia criada a partir da `base`, mantendo a mesma aplicacao e recebendo apenas a infraestrutura local de execucao
- `branch` ou registro de branch, quando existir
  linha de desenvolvimento criada a partir do commit da `base`, usada apenas quando uma mudanca local precisa virar historico Git proprio
- `VERSAO.md`
  registro resumido daquela versao especifica

### `ATIVOS`

Contem apontamentos rapidos sobre o que esta em uso.

Arquivos principais:

- `VERSAO_ATIVA.txt`
- `CAMINHOS_UTEIS.md`

### `PAINEL_LOCAL`

Concentra a central operacional.

Estrutura funcional atual:

- `frontend`
  aplicacao React com Vite, TypeScript e Tailwind
- `painel`
  backend Django com APIs e servicos operacionais
- `central_operacional`
  configuracao do projeto Django
- `docs`
  documentacao da central (`FLUXOGRAMAS_VERSIONADOS.md`, plano e fases do Espelho)
- `supabase/migrations`
  SQL das tabelas de fluxogramas versionados
- `Legado`
  frontend Django antigo preservado fora do fluxo principal

Fluxogramas da aba **Regras do robo** persistem no Supabase por versao de codigo
(`enderecos` / `obitos`). Ver `PAINEL_LOCAL/docs/FLUXOGRAMAS_VERSIONADOS.md`.
Requer `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` no `.env` da raiz do repositorio.

### `RECRIACAO`

Contem o material necessario para reconstruir o ambiente em outra maquina ou remontar o ambiente atual.

Documentacao principal:

- `RECRIACAO\README_RECRIACAO.md`
- `RECRIACAO\GUIA_RECRIACAO_RAPIDA.md`
- `RECRIACAO\PROCEDIMENTO_RECRIACAO_NOVA_MAQUINA.md`
- `RECRIACAO\CHECKLIST_RECRIACAO_NOVA_MAQUINA.md`

### `FERRAMENTAS`

Scripts compartilhados do ambiente local.

Arquivos relevantes:

- `lib_nape_local_config.ps1` — leitura de `nape_local.config.json`
- `lib_nape_local_env.ps1` — credenciais do `.env` local
- `lib_nape_local_toolchain.ps1` — resolucao/instalacao de npm e validacao de venv Python 3.11

Runtime baixado automaticamente (ignorado pelo Git):

- `FERRAMENTAS\runtime\` — Node.js LTS portatil quando winget/PATH nao resolvem

## Stack atual da central

- frontend principal:
  React + Vite + TypeScript + Tailwind
- backend principal:
  Django como camada de API e integracao operacional
- integracao operacional:
  `nape-api` ativo, OTP local e AVIPE Painel

### URLs operacionais

- central React:
  `http://127.0.0.1:5173/`
- backend da central:
  `http://127.0.0.1:8787/`
- legado Django:
  `http://127.0.0.1:8787/legado/`
- AVIPE Painel:
  `http://127.0.0.1:8000/`

## Atalhos principais

Na raiz do repositorio clonado (`central_nape`):

- central React:
  `abrir_central_nape_react.bat`
- verificacao de versao:
  `verificar_atualizar_nape_local.bat`
- recriacao de ambiente (nova maquina ou reparo de venv/npm):
  `recriar_ambiente_nape_local.bat`

Em maquinas ja documentadas no TJSP, a raiz costuma ser equivalente a
`C:\Users\<usuario>\projetos\central_nape` ou `...\NAPE_LOCAL`.

## Fluxo recomendado no dia a dia

Quando comecar um novo dia:

1. abrir a central atual com `abrir_central_nape_react.bat`
2. conferir a versao ativa mostrada na tela
3. conferir se as credenciais Git e Azure do usuario estao cadastradas
4. na aba Rotina diaria, escolher qual canal deseja seguir no dia
5. executar a rotina diaria
6. observar a leitura dos canais
7. decidir se continua na versao atual ou se prepara nova versao
8. iniciar ou reiniciar o sistema pela central
9. acompanhar Monitoramento, OTP local e AVIPE Painel pela interface React

## Canais da rotina diaria

A rotina diaria nao compara mais apenas local e remoto.

Ela compara:

- a `main` oficial configurada
- a branch de trabalho configurada
- a versao local atualmente ativa

Com isso, a central consegue sugerir melhor o proximo passo:

- seguir trabalhando na versao atual
- permanecer na `main` mesmo havendo uma branch de homologacao
- ou preparar uma nova versao baseada na branch de trabalho

Se surgir necessidade de criar uma branch a partir da versao em uso, a decisao deve seguir esta regra:

- se a mudanca for apenas operacional, manter na `ajustado`
- se a mudanca for evolucao funcional, correcao reutilizavel ou linha de homologacao propria, criar branch a partir da `base`

O canal seguido pela rotina fica salvo em `nape_local.config.json`, no campo `branch`.

## Legado preservado

O frontend Django antigo foi retirado do caminho principal e preservado em:

- `C:\Users\dpestilli\projetos\NAPE_LOCAL\PAINEL_LOCAL\Legado`

Atalho do legado:

- `C:\Users\dpestilli\projetos\NAPE_LOCAL\PAINEL_LOCAL\Legado\abrir_central_nape_legado.bat`

## Arquivos-chave

- [MEMORIA_GERAL.md](C:/Users/dpestilli/projetos/NAPE_LOCAL/MEMORIA_GERAL.md)
- [GUIA_OPERACAO_DIARIA.md](C:/Users/dpestilli/projetos/NAPE_LOCAL/GUIA_OPERACAO_DIARIA.md)
- [CHECKLIST_NOVA_VERSAO.md](C:/Users/dpestilli/projetos/NAPE_LOCAL/CHECKLIST_NOVA_VERSAO.md)
- [ATIVOS/VERSAO_ATIVA.txt](C:/Users/dpestilli/projetos/NAPE_LOCAL/ATIVOS/VERSAO_ATIVA.txt)
- [RECRIACAO/README_RECRIACAO.md](C:/Users/dpestilli/projetos/NAPE_LOCAL/RECRIACAO/README_RECRIACAO.md)

## Regra final

O `NAPE_LOCAL` continua sendo o registro operacional do projeto local.

A central em uso deve permanecer assim:

- React como interface principal
- Django como backend operacional
- legado isolado em `Legado`
- mudancas importantes sempre documentadas

## Preparo de uma nova versao

Ao baixar uma nova versao, a rotina cria `base` e `ajustado`. A `base` e a referencia Git limpa. A `ajustado` e a copia operacional local.

O `config.ini` da copia ajustada parte do `config.ini.example` da versao; telemetria, worker e credenciais locais vêm de `nape_local.config.json` e do overlay. Desde **27/10/2026**, o multibase eProc (`[geral] bases*` e secoes `[base:*]`) e mesclado **somente** do `config.hml.ini` da mesma versao, com overrides de MySQL/Key Vault e login eProc nas bases extras — ver `MEMORIA_GERAL.md` (secao 2026-10-27). A rotina cria a virtualenv apos gerar o INI.

Uma versao so deve ser ativada quando possuir `config.ini`, `.venv\Scripts\python.exe`, scripts de inicio/parada/status e `VERSAO.md`.

## Criacao e publicacao de codigo

O fluxo de branch possui dois modos:

- criar uma nova branch a partir da `base`;
- trabalhar em uma branch existente, informando o nome completo, como `codex/telemetria-localizadores-hml`.

Em ambos os modos, a ordem segura e: preparar, revisar o diff, selecionar arquivos de codigo, criar o workspace, subir, validar, criar o commit da selecao, fazer push e abrir pull request na central. O push fica bloqueado sem validacao aprovada e sem commit. O pull request fica bloqueado sem push concluido.

Na etapa **Planejar**, informe tipo, nome curto e **motivo**. O tipo e o nome curto compoem o nome da branch remota (`tipo/versao-nome-curto`). O motivo passa a integrar a **mensagem do commit** enviada ao Azure DevOps: a primeira linha fica `tipo: nome-curto` (visivel na listagem) e o texto do motivo vira o corpo do commit (visivel ao abrir o commit). Se o motivo for editado depois do planejamento, a versao vigente no formulario e usada na hora de **Criar commit**.

Somente os arquivos selecionados entram no commit. Os scripts locais `iniciar_nape_local.ps1`, `parar_nape_local.ps1` e `status_nape_local.ps1` sao necessarios para execucao, mas nao devem ser publicados com o codigo do bot.

### Pull request (etapa 6 da aba Branching)

Depois do push, a central pode criar pull request no Azure DevOps sem abrir o portal manualmente:

1. marcar a branch alvo: `main`, `dev` ou as duas (quando pedirem publicacao dupla);
2. preencher **titulo** e **descricao** do PR (campos em branco para voce ou para um agente redigir conforme o trabalho feito);
3. confirmar **Criar pull request**.

A origem do PR e sempre a branch publicada no fluxo (`full_branch_name`). Os revisores padrao sao fixos na central:

- `plucena@tjsp.jus.br`
- `ksilva2@tjsp.jus.br`
- `fesouza@tjsp.jus.br`

Se ja existir PR ativo com a mesma origem e destino, a central reutiliza o link em vez de duplicar. Os links ficam registrados em `ATIVOS/branch_flow_state.json` (`pull_requests`).

O PAT cadastrado na Configuracao precisa permitir push **e** criacao de pull request (escopo tipico: **Code: Read & write**). A URL do repositorio em `nape_local.config.json` / config da central deve ser a do Azure DevOps (`dev.azure.com/.../_git/...`).

Acao backend: `criar_pull_request_branch_local`.

## Baseline da validacao

A validacao inicia temporariamente a versao ajustada que originou o workspace, captura aplicacao, worker e OTP, encerra essa versao e testa a branch. Ao final, a branch volta a ser o ambiente ativo.

## Branch existente

Para adicionar um commit em uma branch existente:

1. selecione a versao correspondente;
2. escolha `branch existente` no tipo;
3. informe o nome completo da branch remota;
4. prepare, crie e valide o workspace;
5. crie o commit da selecao;
6. faca o push;
7. abra o pull request na etapa 6, se a entrega exigir revisao formal.

Esse modo faz checkout de `origin/<branch>` e nao cria uma branch remota nova.

## Key Vault e RENAJUD

O `config.ini` nao deve conter segredos em texto aberto. Referencias como `kv:cred-renajud-client-secret` dependem de permissao de leitura no Key Vault configurado. Se a identidade local nao tiver RBAC no cofre HML, deve ser usado o cofre local autorizado, sem copiar segredos manualmente para a versao.
