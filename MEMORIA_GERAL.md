# Memoria Geral do Projeto Local NAPE

Este documento registra a linha do tempo, as decisoes e o estado estrutural do `NAPE_LOCAL`.

## 2026-08-09 - criacao da governanca local

Foi criada a pasta:

`C:\Users\dpestilli\projetos\NAPE_LOCAL`

Objetivos definidos:

- organizar as versoes do `nape-api`
- separar claramente copia limpa e copia ajustada
- preservar historico tecnico e operacional
- permitir retomada futura sem depender de memoria informal
- preparar um processo repetivel para novas versoes

### Estrutura criada

- `README_GERAL.md`
- `MEMORIA_GERAL.md`
- `CHECKLIST_NOVA_VERSAO.md`
- `ATIVOS\`
- `VERSOES\`
- `FERRAMENTAS\`

## 2026-08-09 - registro da primeira versao organizada

Foi registrada a primeira versao dentro da estrutura:

- identificador local: `2026-08-09_0e990d9`
- branch: `main`
- commit: `0e990d96cb4030ca3f96873cfca95730bf5b1028`
- data do ultimo commit base: `2026-08-04 14:33:47 -0300`
- mensagem do commit base:
  `Desativa o gatilho automatico do pipeline; execucao apenas manual`

### Pastas criadas para essa versao

- base:
  `C:\Users\dpestilli\projetos\NAPE_LOCAL\VERSOES\2026-08-09_0e990d9\base\nape-api`
- ajustado:
  `C:\Users\dpestilli\projetos\NAPE_LOCAL\VERSOES\2026-08-09_0e990d9\ajustado\nape-api`

## 2026-08-09 - consolidacao dos ajustes locais

Na copia `ajustado`, ficaram consolidados os seguintes pontos:

- `config.ini` local
- uso do mesmo banco consumido pelo `TJSP_AVIPE`
- resolucao de segredos via Azure Key Vault
- uso das variaveis de ambiente do Windows para Azure
- painel e worker em execucao local
- fluxo de OTP pelo painel web
- inicializacao com um unico comando
- abertura automatica do navegador
- atalho de reinicio com um clique
- atalho de parada
- atalho de status

## 2026-08-09 - migracao da pasta operacional

Foi feita a migracao da operacao do diretorio antigo de trabalho para a pasta:

`C:\Users\dpestilli\projetos\NAPE_LOCAL\VERSOES\2026-08-09_0e990d9\ajustado\nape-api`

Resultado:

- os processos ativos passaram a usar a `.venv` dessa pasta ajustada
- a versao ativa foi registrada em `ATIVOS\VERSAO_ATIVA.txt`
- a estrutura `NAPE_LOCAL` passou a ser a referencia principal do ambiente local

## 2026-08-09 - automacao para detectar nova versao

Foi criada uma automacao na raiz do `NAPE_LOCAL`:

- `verificar_atualizar_nape_local.ps1`
- `verificar_atualizar_nape_local.bat`
- `nape_local.config.json`

Objetivo:

- verificar se o `nape-api` local ainda corresponde a versao mais atual
- se necessario, criar automaticamente uma nova pasta em `VERSOES`
- gerar uma nova copia `base`
- gerar uma nova copia `ajustado`
- registrar a nova versao

## 2026-08-09 - autenticacao da automacao com Azure DevOps

Foi definido o uso da variavel de ambiente:

- `NAPE_AZDO_PAT`

Tambem foi validado diretamente no Azure DevOps, via navegador autenticado, que:

- o repositorio da aplicacao e `nape-api`
- a URL de clone exibida pela interface e:
  `https://tjsp@dev.azure.com/tjsp/Nape/_git/nape-api`

Essa URL foi refletida em `nape_local.config.json`.

## 2026-08-10 - nova versao a partir de branch remota

- branch localizada no Azure DevOps: `2026-08-07-alteracoes_solicitadas_nape`
- commit identificado: `bbdf85e4f7bff13817f2237a7ef9daa36f3c2aa9`
- nova versao criada: `2026-08-10_bbdf85e`
- a versao ativa atual foi preservada
- objetivo: validar alteracoes negociais mencionadas em conversa interna, sem depender apenas da branch `main`

## 2026-08-10 - validacao e promocao da versao 2026-08-10_bbdf85e

- a versao `2026-08-10_bbdf85e` foi iniciada localmente com sucesso
- o painel respondeu em `http://127.0.0.1:5000/`
- o endpoint de saude respondeu com `{"status":"ok"}`
- o worker respondeu como `EXECUTANDO`
- o fluxo OTP respondeu em estado `AGUARDANDO`, confirmando funcionamento basico do ciclo local
- a versao ativa passou de `2026-08-09_0e990d9` para `2026-08-10_bbdf85e`
- o arquivo `ATIVOS\VERSAO_ATIVA.txt` foi atualizado
- o arquivo `ATIVOS\CAMINHOS_UTEIS.md` foi atualizado
- a automacao diaria da raiz foi redirecionada para acompanhar a branch:
  `2026-08-07-alteracoes_solicitadas_nape`

## 2026-08-12 - migracao da central para React com backend Django

- a central operacional principal deixou de usar o frontend Django como interface principal
- o frontend ativo passou a ser React com Vite, TypeScript e Tailwind
- o Django permaneceu como backend da central, servindo APIs, acoes operacionais e integracoes
- a raiz do backend da central passou a redirecionar para a interface React em `http://127.0.0.1:5173/`
- o frontend Django antigo foi preservado como legado em:
  `C:\Users\dpestilli\projetos\NAPE_LOCAL\PAINEL_LOCAL\Legado`

## 2026-08-21 - alinhamento documental da central atual

- a documentacao geral foi atualizada para refletir a rotina diaria com escolha de canal
- a rotina diaria passou a ser entendida como comparacao entre:
  - `main` oficial
  - branch de trabalho
  - versao local ativa
- o campo `branch` em `nape_local.config.json` representa o canal seguido pela verificacao diaria
- o `avipe_painel` integrado deixou de ser tratado como pasta interna de `TJSP_AVIPE`
- o caminho operacional atual do painel ficou documentado como:
  `C:\Users\dpestilli\projetos\avipe_painel`
- a configuracao atual continua compativel com isso porque `avipe_root_dir` esta em:
  `C:\Users\dpestilli\projetos`

### Observacao de risco controlado

Se `avipe_root_dir` for alterado futuramente para outro diretorio, a central deixara de procurar o painel em
`C:\Users\dpestilli\projetos\avipe_painel` e passara a derivar um novo caminho automaticamente.
Esse ponto ficou registrado nos documentos de recriacao para evitar quebra silenciosa em outra maquina.

## 2026-08-26 - criterio operacional para criacao de branch

Ficou definido que a estrutura local passa a distinguir com mais clareza tres papeis:

- `base` como referencia limpa da versao recebida
- `ajustado` como espelho operacional local da `base`
- `branch` como linha de desenvolvimento criada apenas quando uma mudanca local merecer historico Git proprio

Tambem ficou definido que:

- branch nao deve nascer informalmente da pasta `ajustado`
- a origem correta da branch e o commit da `base` da versao escolhida
- a `ajustado` continua sendo o lugar de adaptacoes operacionais locais
- somente mudancas funcionais, reutilizaveis, homologatorias ou que precisem de rastreabilidade propria devem ser promovidas para branch

Fluxo aprovado:

1. escolher a versao de origem
2. identificar o commit da `base`
3. comparar `base` e `ajustado`
4. separar ajuste operacional de mudanca funcional
5. criar branch a partir da `base`
6. promover para a branch apenas o que deve continuar existindo como historico de codigo

Esse criterio foi incorporado ao `README_GERAL.md`, ao `GUIA_OPERACAO_DIARIA.md` e ao `CHECKLIST_NOVA_VERSAO.md`.

## 2026-08-26 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-07 - preparo completo da copia ajustada

- `config.ini` e derivado prioritariamente do `config.hml.ini` da propria base;
- parametros HML de telemetria e tratamento de erro sao preservados;
- a rotina aplica as substituicoes locais de Key Vault, banco e credenciais;
- a `.venv` e criada dentro da versao e recebe `requirements.txt`;
- a versao so e considerada pronta quando possui configuracao, virtualenv, scripts de ciclo de vida e `VERSAO.md`;
- a geracao do INI elimina secoes duplicadas e valida a estrutura antes de salvar.

O segredo do cliente RENAJUD deve ser referenciado por `kv:<nome>` e nunca gravado diretamente. O cofre local autorizado e `nape-app-kv`; o `nape-hml-kv` exige permissoes RBAC que podem nao existir para a identidade local.

## 2026-10-23 - motivo da branch na mensagem do commit remoto

- problema: o campo **Motivo** da aba Branching ficava apenas em `ATIVOS/branch_flow_state.json` e nao aparecia no historico do Azure DevOps apos o push
- correcao: ao **Criar commit**, a central grava assunto `tipo: nome-curto` e corpo com o texto do motivo; o frontend reenvia o motivo atualizado do formulario nessa etapa
- implementacao: `PAINEL_LOCAL/painel/services.py` (`_build_branch_commit_message`, `_sync_branch_reason_from_form`) e `PAINEL_LOCAL/frontend/src/App.tsx`

## 2026-10-23 - pull request local na aba Branching (etapa 6)

- problema: apos o push, era necessario abrir o Azure DevOps manualmente, criar o PR, preencher titulo e descricao e incluir revisores
- decisao: manter o fluxo na aba **Branching** (sem nova aba na sidebar), como sexta etapa do stepper apos **Push**
- comportamento:
  - destino selecionavel: `main`, `dev` ou os dois no mesmo envio
  - titulo e descricao informados na hora (campos vazios; redacao livre ou via agente conforme o trabalho)
  - revisores fixos: `plucena@tjsp.jus.br`, `ksilva2@tjsp.jus.br`, `fesouza@tjsp.jus.br`
  - se ja houver PR ativo mesma origem → destino, reutiliza o link
  - estado persistido em `pull_requests` dentro de `ATIVOS/branch_flow_state.json`
- implementacao:
  - backend: `create_branch_pull_requests`, acao `criar_pull_request_branch_local`, REST Azure DevOps (Git Pull Requests + resolucao de identidade dos revisores)
  - frontend: `BranchingTab.tsx` (formulario etapa 6), `branchingSteps.ts` (6 etapas), `App.tsx` (estado `prTitle`, `prDescription`, flags de destino)
- pre-requisito: PAT com permissao de criar pull request; `repo_url` apontando para repositorio Git no Azure DevOps

## 2026-09-07 - central e fluxo de branch

A central React executa inicio, parada, status e OTP sem abrir uma nova aba. Versoes incompletas nao aparecem como prontas para ativacao.

O fluxo de branch passou a ser: planejar, comparar `base` e `ajustado`, selecionar arquivos funcionais, criar o workspace a partir da `base`, copiar os arquivos selecionados, subir, validar, criar commit seletivo, fazer push e, quando necessario, abrir pull request pela etapa 6 da central.

A validacao captura um baseline fixo da versao ajustada de origem e compara aplicacao, worker e OTP. Ela nao depende mais de a versao ajustada estar ativa no momento da validacao.

O tipo `existente` permite trabalhar em uma branch remota ja criada, como `codex/telemetria-localizadores-hml`. Nesse modo o workspace faz checkout de `origin/<branch>` e o commit e enviado para a propria branch, sem criar outra linha.

Scripts locais como `iniciar_nape_local.ps1`, `parar_nape_local.ps1` e `status_nape_local.ps1` sao artefatos de execucao e ficam fora dos commits de codigo.

## 2026-08-26 - recriacao automatizada do ambiente

- versao preparada ou revalidada: `2026-08-26_2fa30a4`
- commit remoto identificado: `2fa30a4a25318308b264a0bbbdffc3671bb6c724`
- resumo do commit:
  `Merged PR 67558: Ajuste localizador erro`
- a rotina usada foi `RECRIACAO\recriar_ambiente_nape_local.bat`
- a pasta `ajustado` foi recriada como espelho da `base`
- a central `PAINEL_LOCAL` tambem foi preparada/validada
- o `avipe_painel` foi tratado como parte do ambiente completo

## 2026-08-26 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-07 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-10 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-10 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-10 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-14 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-16 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-17 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-19 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-20 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-20 - coletor APP na versao ativa da Central

O Watcher APP nao via as pesquisas do dia porque o coletor (`avipe_painel_sync`) lia `nape_metrica.log` da pasta `VERSOES` anterior, nao da versao que a Central marca como ativa.

Ajuste no coletor (nao no `nape-api`):

- a fonte APP passa a seguir `ATIVOS/VERSAO_ATIVA.txt` (`CAMINHO\consultas\data\nape_metrica.log`) a cada ciclo
- **Reiniciar coletor** no Windows mata todas as instancias `localizadores/main.js` (o `wmic` nao as encontrava e gerava processos zumbi)
- o Watcher, na base APP, continua lendo o Supabase; quem alimenta essa base e o coletor apontado para a versao ativa

Documentacao: `C:\Users\dpestilli\projetos\avipe_painel_sync\docs\COLETA_APP_VERSAO_ATIVA.md`

## 2026-09-25 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-09-29 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-10-01 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-10-03 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-10-03 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-10-05 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-10-07 - automação de nova versão

- nova versão preparada: $VersionId
- commit remoto identificado: $Commit
- resumo do commit:
  $Subject
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-10-07 - telemetria: localizador de destino na juntada

Na `ajustado` de `2026-10-07_6951eeb`, o evento `parte_atualizada` fase `juntado`
passou a levar `localizador` {nome, tipo, evidencia} com o destino enviado no
evento de juntada. Motivo: juntada atrasada de processo que ja saiu do
localizador de pesquisa nao emitia `localizador_*_confirmado` nem
`ciclo_encerrado` (caso PRD `40001954420268260150`, 07/10/2026 00:00:25), e o
painel ficava com localizador "Nao informado".

Mudanca funcional (candidata a branch): `main.py` (`_marcar_juntado` e
chamadores) e `util/metrica_ciclo.py`. Detalhes em
`VERSOES\2026-10-07_6951eeb\VERSAO.md` e `TELEMETRIA_PAINEL_OPERACIONAL.md` secao 5.3.
O coletor `avipe_painel_sync` foi ajustado para consumir o campo.

## 2026-10-07 - telemetria: juntada atrasada reemitia inclusoes antigas

No teste local da juntada atrasada (processo `40018874020268260001`, APP), a
juntada das 12:53:08 emitiu 16 `parte_atualizada`/juntado (4 CPFs x 4 inclusoes)
quando so a inclusao de 12:51:14 estava pendente. Causa anterior a esta versao:
sem partes em memoria, `_SQL_PARTES_TELEMETRIA` trazia todas as linhas
`processado = 1` do processo. Efeito so na telemetria/painel (`juntado_em` das
pesquisas antigas reescrito; com o campo `localizador`, o destino tambem seria).
eProc e AVIPE nao eram afetados.

Correcao em `main.py`: filtro `COALESCE(juntado, 0) = 0` e resolucao das partes
antes do UPDATE de juntado em `_marcar_juntado`. Coletor `avipe_painel_sync`:
localizador de `parte_atualizada` so preenche destino vazio. Detalhes em
`VERSOES\2026-10-07_6951eeb\VERSAO.md` e `TELEMETRIA_PAINEL_OPERACIONAL.md` secao 5.3.1.

## 2026-10-09 - recriacao automatizada do ambiente

- versao preparada ou revalidada: `2026-10-09_15bf337`
- commit remoto identificado: `15bf3379152e5a4d7586e4cd6463d32abb930fb6`
- resumo do commit:
  `Merged PR 69550: Revert 'fix(mysql): update host and port for eProc database connection'`
- a rotina usada foi `RECRIACAO\recriar_ambiente_nape_local.bat`
- a pasta `ajustado` foi recriada como espelho da `base`
- a central `PAINEL_LOCAL` tambem foi preparada/validada
- a integracao `avipe_painel` foi pulada porque seu caminho pertence a outro perfil do Windows

## 2026-10-09 - fluxograma da aba "Regras do robo": edicao, layout e fases

Problema relatado: o diagrama React Flow do modo **Enderecos** estava ilegivel.
Medicao feita nas posicoes fixas de `RulesTab.tsx`: 23 nos ocupavam
1248 x 2400 px (aspecto 0,52 em retrato) num canvas de ~1038 x 607 px, o que
forcava o `fitView` a ~0,23 de zoom (titulo de 14 px renderizado com ~3 px).
O modo Obitos (1533 x 610 px) nao tinha o problema por ser paisagem.

Tres etapas entregues (somente `PAINEL_LOCAL`, sem tocar no `nape-api`):

1. **Modo edicao com persistencia.** Estado padrao "Exibicao"; em "Edicao" o
   usuario arrasta nos, redimensiona, religa as pontas das conexoes, cria e
   oculta conexoes, ajusta o tracado com pontos de passagem e usa
   desfazer/refazer (40 niveis). Os ajustes sao gravados em
   `ATIVOS/flow_layout_state.json` pelos endpoints `GET /api/fluxo/layout/` e
   `POST /api/fluxo/layout/salvar/`, com cache em `localStorage`, exportacao e
   importacao em JSON e "Restaurar padrao". O arquivo guarda apenas o que difere
   do padrao versionado no codigo.
2. **Layout reorganizado.** O fluxo de enderecos passou a ser lido em 5 colunas
   sempre de cima para baixo (1480 x 795 px), com as conexoes que trocam de
   coluna saindo pela direita e as de retorno ("Novo ciclo", "Reprocessar no
   proximo ciclo") passando pela base. Zoom do `fitView` subiu de ~0,23 para
   ~0,72 (~0,9 com "Expandir").
3. **Fases.** Os nos ganharam `phaseId`. A aba passou a ter tres niveis:
   "Mapa de fases" (padrao, 7 cartoes em serpente com as conexoes agregadas),
   "Fase" (somente as etapas da fase escolhida, com nos-sentinela "VEM DE" e
   "VAI PARA" que levam para a fase vizinha) e "Tudo" (o fluxo completo).

Arquivos: `frontend/src/components/tabs/RulesTab.tsx` (reduzido),
`frontend/src/components/tabs/flow/*` (novo pacote: dados, layout, editor,
aresta com pontos de passagem, mapa de fases), `frontend/src/api.ts`,
`frontend/src/types.ts`, `painel/services.py`, `painel/views.py`, `painel/urls.py`.

Verificacao: `tsc -b` sem erros e conferencia visual por captura de tela nos tres
niveis. Sem nova dependencia npm (usa `@xyflow/react` 12.12 ja instalado).

### Correcao: conectores compartilhados no mapa de fases

Relato do usuario: no mapa de fases, o mesmo ponto do cartao recebia conexoes
diferentes (a saida da Fase 1 para a Fase 2 e a volta da Fase 7 para a Fase 1
caíam no mesmo pino da direita do cartao da Fase 1).

Diagnostico feito por script sobre as posicoes reais: 6 conectores recebiam mais
de uma conexao e 3 lados misturavam entrada e saida (Fase 1 direita, Fase 5
esquerda, Fase 7 direita). Correcao: `buildPhaseLinks` passou a reservar um ponto
exclusivo por conexao, distribuindo os pinos ao longo do lado (entradas primeiro,
depois saidas). Resultado: Fase 1 direita ficou com entrada em 33% e saida em 67%;
Fase 5 esquerda com 4 pinos (20/40/60/80%); Fase 7 direita com 3 pinos (25/50/75%).

A mesma classe de problema existia no nivel "Tudo" e foi corrigida nos dois casos:
`reminder-parts` (a10 para a fila e a25 "Inconsistente") e `petition-result`
(a28 "Sim" e a29 "Nao") ganharam um conector extra em `EXTRA_HANDLES`
(`bottom-out` e `right-out`).

### Correcao: cartoes do mapa se moviam sozinhos

Durante a verificacao, as posicoes dos cartoes do mapa mudavam entre o
carregamento e o autosave, gravando um "layout ajustado" que o usuario nunca fez.
Causa: o hook montava objetos de no novos a cada render (`renderedMapNodes`) para
injetar os conectores; o store interno do React Flow readotava esses objetos e
reposicionava os nos. Correcao: os conectores passaram a ser calculados dentro de
`buildPhaseMap` e guardados no proprio `data` do no, e o React Flow recebe os
objetos de estado estaveis. Confirmado por comparacao entre o DOM renderizado
(posicoes corretas em 9 s) e o arquivo salvo (nenhuma gravacao indevida), tanto no
mapa quanto em "Tudo".

Observacao: as conexoes do mapa sao derivadas das conexoes reais do fluxo, por
isso nao sao religaveis a mao (isso faria o diagrama mentir sobre o codigo). Nos
niveis "Tudo" e "Fase", com o modo Edicao ligado, as pontas das conexoes podem ser
arrastadas para outro conector normalmente.

### Sentinelas de fase movaveis e texto nas conexoes

Dois pedidos do usuario no nivel "Fase":

1. Os nos-sentinela ("VEM DE" / "VAI PARA") nao podiam ser movidos. Antes eles
   eram recriados a cada render com posicao calculada a partir da caixa da fase e
   com `draggable: false`. Agora os sentinelas vivem no estado de nos do hook
   (`useFlowLayout`) e suas posicoes sao gravadas em `ghosts` no mesmo arquivo de
   layout. A posicao automatica continua sendo o padrao; o que o usuario arrasta
   vence. "Restaurar padrao" devolve todos para o lugar automatico. A conexao
   pontilhada acompanha o cartao, porque sai sempre da alca dele.
   Os objetos dos sentinelas sao recriados apenas quando a fase em foco ou o
   conjunto de ligacoes entre fases muda, e nao a cada render: e a mesma
   precaucao que evitou a deriva de posicao dos cartoes do mapa.

2. Texto das conexoes. Ao clicar em uma conexao (nos niveis "Tudo" e "Fase"),
   aparece uma faixa contextual na barra de controles com o par origem/destino e
   os botoes `Sim`, `Nao`, `Custom` (texto livre) e `Limpar`. O texto e gravado em
   `edges[<id>].label`. No modo "Exibicao" a faixa aparece com o aviso e o atalho
   para ligar a edicao. A conexao selecionada ganha um realce verde no tracado e
   no rotulo, para nao haver duvida de qual linha a faixa esta editando.

Optou-se pela faixa na barra (e nao por controles soltos sobre a linha) porque o
espaco sobre a conexao ja e usado pelo proprio rotulo e pelos pontos de passagem;
somar mais um controle ali competiria com os dois.

### Correcao: ajustes de sentinela eram descartados no carregamento

`normalizeOverlay` (leitura do arquivo e do cache local) montava o objeto apenas
com `nodes`, `edges` e `mapNodes`, descartando `ghosts`. Resultado: a posicao
ajustada de um sentinela nunca era aplicada e o autosave regravava `ghosts` vazio.
Corrigido incluindo a chave na normalizacao e no saneamento do backend
(`painel/services.py`). Confirmado por leitura do DOM renderizado (sentinela na
posicao gravada) e por comparacao do arquivo antes/depois de 8 s (sem regravacao).

### Correcao: sentinelas nao se moviam ao arrastar

O cartao do sentinela ("VEM DE" / "VAI PARA") trazia a classe `nodrag` herdada da
versao em que ele era apenas informativo. Essa classe e exatamente o que o React
Flow usa para nao iniciar arraste (`isDraggable = !event.button && (!noDragClassName
|| !hasSelector(target, ".nodrag", domNode))`, com `noDragClassName` padrao
`nodrag`). Por isso o rotulo dizia "arraste para mover" e nada acontecia.
Conferido tambem que `selectable: false` nao bloqueia arraste: `isDraggable` olha
apenas `node.draggable` / `nodesDraggable`.

Correcao: o cartao virou um `div[role=button]` sem `nodrag`, com cursor de arraste
no modo Edicao e uma guarda de distancia (se o ponteiro andou mais de 4 px, o
clique nao navega para a outra fase). Os `nodrag` restantes sao intencionais
(botao "Abrir etapas desta fase" no mapa e rotulo da conexao).

### Verificacao por mouse real (Chrome DevTools Protocol)

Para nao repetir o erro de validar so por leitura de codigo, os dois recursos
passaram a ser testados com eventos de mouse de verdade, via
`--remote-debugging-port` + `Input.dispatchMouseEvent`:

- arraste do sentinela: saiu de `translate(656px, 190px)` para
  `translate(850px, 320px)`, com deslocamento de tela dx=119 / dy=80 coerente com
  o zoom, e o autosave gravou `ghosts: {ghost-out-f3: {x: 850, y: 320}}`;
- recarregamento com `Page.reload`: o sentinela voltou em `translate(850px, 320px)`;
- texto da conexao: clique no tracado de `a6` abriu a faixa, `Custom` +
  "Verificar lembrete" + Enter renderizou o texto no diagrama (o rotulo e
  portalado para `.react-flow__edgelabel-renderer`, nao fica dentro do `<g>` da
  conexao) e gravou `edges: {a6: {label: "Verificar lembrete"}}`.

Esses roteiros eram temporarios e foram removidos. Para repetir, o caminho e
subir o Chrome com `--remote-debugging-port=9222` e usar
`Input.dispatchMouseEvent` / `Page.captureScreenshot` sobre
`http://127.0.0.1:5173/?tab=regras`.

### Alinhamento entre nos com guias e encaixe exato

Relato do usuario: ao tentar alinhar o cartao do sentinela com um no do fluxo, a
conexao ficava com um degrau, porque os cartoes tem alturas diferentes e o
alinhamento pela borda nao zera a diferenca entre os centros (que e o que deixa a
linha reta). Alem disso o encaixe de grade de 10 px impedia o alinhamento exato:
a posicao que zera a diferenca de centros nem sempre e multipla de 10.

Solucao: guias de alinhamento com encaixe exato (`flowAlignment.ts` +
`FlowAlignmentGuides.tsx`). Ao arrastar qualquer no — etapa do fluxo, sentinela ou
cartao do mapa — o sistema compara centros e bordas com os demais nos. O
alinhamento de CENTRO tem prioridade, porque e ele que deixa a conexao reta.
Quando ha coincidencia dentro da folga, aparece uma guia e, ao soltar, a posicao e
gravada exata (fora da grade), zerando o degrau.

Detalhes que custaram para acertar, e que ficam registrados:

1. A folga precisa ser MAIOR que o passo da grade (10 px). Com folga de 7 px o
   alinhamento ficava a um pixel de acontecer e nao acontecia.
2. A middleware `experimental_useOnNodesChangeMiddleware` nao serve para o
   arraste: `updateNodePositions` ate a aplica, mas o `applyNodeChanges` MUTA o
   objeto do no no lugar, e o `adoptUserNodes` decide reconstruir o no interno
   comparando a referencia do objeto (`checkEquality`). Resultado: a posicao
   ajustada entrava no estado e o no continuava na posicao do arraste.
3. Por isso o encaixe exato e aplicado AO SOLTAR, criando um objeto de no novo
   (`setNodePosition`), enquanto durante o arraste apenas exibimos as guias.
   `onNodeDragStop` recebe os nos arrastados: com mais de um selecionado o
   encaixe e ignorado, para nao quebrar o conjunto.

Verificacao por mouse real (CDP): sentinela arrastado ate perto do alinhamento,
guia visivel durante o arraste, e no fim diferenca de centros de 0,05 px, com
amplitude vertical do tracado de 0,06 px (conexao reta) e posicao gravada
`{x: -220, y: 416.5}` — note que 416.5 nao e multiplo da grade, ou seja, o
encaixe exato foi mesmo aplicado. No nivel "Tudo", arrastar o no "cycle" 9 px para
o lado mostrou 2 guias e devolveu o no exatamente para a coluna alinhada.

### Correcao: ajuste feito pouco antes de trocar de aba era perdido

Relato do usuario: modificar um no pontilhado (sentinela) e trocar de aba fazia a
posicao voltar; os nos de fluxo pareciam persistir.

Causa: o autosave tem debounce de 900 ms e o cleanup do efeito cancelava o timer
pendente ao desmontar. Trocar de aba desmonta a `RulesTab`, entao o ajuste nunca
chegava ao arquivo nem ao cache local, e ao voltar a posicao antiga era recarregada.
O problema valia para qualquer no, nao so para os sentinelas: quem arrastava um no
de fluxo e esperava um pouco via a gravacao acontecer, quem saia na hora perdia.
Reproduzido com mouse real: esperando 2 s antes de trocar de aba a posicao se
mantinha; trocando na hora, voltava ao valor anterior.

Correcoes em `useFlowLayout.ts`:

1. Ao desmontar, o ajuste pendente e gravado em vez de descartado. A marca de
   desmonte e definida em um efeito declarado ANTES do efeito de autosave, porque
   no desmonte os cleanups rodam na ordem de declaracao. Em mudancas normais o
   timer apenas e reiniciado, sem gravacao extra a cada quadro de arraste.
2. Em `pagehide`/`beforeunload` (recarregar ou fechar a pagina) o ajuste pendente e
   gravado no cache local e enviado por `navigator.sendBeacon`, ja que o endpoint e
   `csrf_exempt` e aceita o corpo JSON sem cabecalhos extras.
3. Protecao extra: se o projeto nao tem nada gravado mas o navegador tem (gravacao
   anterior falhou, backend fora do ar), o ajuste local e mantido e reenviado em vez
   de ser sobrescrito pelo estado vazio do servidor.

Verificacao por mouse real (CDP): no de fluxo arrastado + troca de aba imediata
manteve; sentinela arrastado + recarga imediata da pagina manteve; e o arquivo
ficou com os dois ajustes (`nodes: {cycle: {y: 660}}` e
`ghosts: {ghost-in-f7: {x: -220, y: 170}}`).

### Correcao (causa real): trocar de NIVEL apagava os ajustes dos sentinelas

O relato anterior ("trocar de aba faz a posicao voltar") tinha uma causa diferente
da que eu corrigi antes. A evidencia estava no proprio arquivo do projeto: ele
havia sido gravado com TUDO VAZIO (`ghosts: {}`), ou seja, algo APAGOU o ajuste em
vez de perde-lo.

Causa: a posicao ajustada dos sentinelas era DERIVADA dos proprios nos-sentinela.
Quando o nivel deixa de ser "Fase" (troca para "Mapa de fases" ou "Tudo"), esses
nos saem da lista de nos; sem eles, a derivacao resultava vazia e a versao vazia
era gravada por cima da boa no arquivo e no cache. O `ghostBase` (que vem do
arquivo/cache) nao era atualizado com o que o usuario fazia na sessao, entao nao
segurava nada.

Reproduzido com mouse real: arrastar o sentinela em Fase/f1 gravava
`{ghost-in-f7: {x: -180, y: 200}}`; clicar em "Tudo" SEM MEXER EM NADA levava o
arquivo e o cache para `{}`; voltar para Fase/f1 mostrava o sentinela na posicao
automatica. Exatamente o sintoma relatado.

Correcao em `useFlowLayout.ts`: a posicao do sentinela passa a ser fixada NA
ORIGEM da mudanca (`rememberGhostPosition`), chamada pelo `onNodesChange` (arraste,
a cada quadro) e pelo `setNodePosition` (encaixe de alinhamento ao soltar). O
ajuste deixa de depender de o no continuar na lista, e sobrevive a troca de nivel,
de fase, de aba, de recarga e de pagina. Quando o sentinela volta para a posicao
automatica, a entrada e removida (nao fica sujeira no arquivo).

As duas correcoes anteriores continuam valendo e sao complementares: gravar o
ajuste pendente ao desmontar a aba (senao trocar de aba logo apos arrastar perde a
gravacao) e o reenvio quando o projeto esta vazio mas o navegador tem ajuste.

Verificacao por mouse real (jornada completa): editar os dois sentinelas em
Fase/f1 -> trocar para "Tudo" e voltar (manteve os dois) -> trocar de aba e voltar
(manteve) -> recarregar a pagina (manteve) -> "Restaurar padrao" (limpou o arquivo
E devolveu os sentinelas para a posicao automatica). Testado tambem o cenario de
gravacao que falhou: com o arquivo do projeto ausente e o cache local com ajuste,
o sentinela voltou na posicao ajustada e o arquivo foi reconstruido a partir do
cache.

Observacao: o ajuste que o usuario tinha feito antes desta correcao foi perdido de
fato (o cache local foi sobrescrito pelo mesmo defeito). Nao ha copia a recuperar.

### Correcao: a conexao do sentinela ganhava degrau no modo exibicao

Relato do usuario: no modo edicao as conexoes dos sentinelas ficam retas, mas ao
voltar para o modo exibicao o degrau reaparece.

Causa: o cartao do sentinela mostrava a linha "arraste para mover" apenas no modo
edicao, o que mudava a ALTURA do cartao e, com ela, a posicao da alca (que fica a
50% da altura). Medido com o app rodando: altura 48,36 px em edicao contra
36,56 px em exibicao — 11,8 px de diferenca, ou seja 5,9 px de deslocamento no
centro da alca. O alinhamento feito em edicao deixava de valer em exibicao.

Correcao em `OperationNodeView.tsx`: a dica passou a ocupar o layout sempre,
ficando apenas invisivel (`invisible`) fora do modo edicao. A altura do cartao
virou a mesma nos dois modos.

Verificacao por mouse real (CDP): alinhar o sentinela em edicao (diferenca de
centros 0,05 px e degrau do tracado 0,06 px) e trocar para exibicao manteve os
mesmos 0,05 px / 0,06 px, com a altura do cartao em 48,36 px nos dois modos.
Confirmado tambem por captura de tela no modo exibicao.

Licao registrada: qualquer conteudo que apareca ou suma conforme o modo altera a
altura do no e, portanto, a posicao das alcas — o que desfaz alinhamentos. Vale o
mesmo para os cartoes de fase, que tem a mesma estrutura.

### Texto nas conexoes derivadas (as pontilhadas dos sentinelas)

Pedido do usuario: no modo edicao, as conexoes entre um no de fluxo e um no
pontilhado nao eram editaveis; no minimo precisavam receber texto (exemplo: a
conexao de "Ha partes para processar?" para "VAI PARA Fechamento e ciclo" precisa
do texto "Nao").

Duas coisas foram feitas:

1. A conexao derivada passou a HERDAR o texto da conexao real que ela representa.
   Cada pontilhada corresponde exatamente a uma conexao do fluxo que atravessa a
   fronteira da fase (a do exemplo e a `a7`, `has-processes -> pending-check`, que
   ja tem o rotulo "Nao" no codigo). Antes esse texto simplesmente nao era levado
   para a pontilhada. Agora as conexoes de fronteira mostram a condicao do desvio
   ("Sim", "Nao", "Inconsistente", "Novo ciclo") sem trabalho extra.
2. A pontilhada ficou selecionavel, entao clicar nela abre a faixa de texto da
   barra de controles. Editar ali grava na conexao REAL (`setEdgeLabel` traduz
   `ghost-edge-out-a7` para `a7`), de modo que o texto e o mesmo nos dois niveis —
   uma fonte unica de verdade, em vez de dois textos diferentes para a mesma
   ligacao. Os controles de ponto de passagem nao aparecem na pontilhada, porque o
   tracado dela e recalculado a cada render.

Verificacao por mouse real (CDP), na fase "Leitura e documentos": antes de
qualquer clique as pontilhadas ja mostravam "Sim", "Nao", "Nao" e "Inconsistente";
clicar na pontilhada `ghost-edge-out-a7` abriu a faixa com o par
"Ha partes para processar? -> Fechamento e ciclo"; `Custom` + "Nao (para a Fase 7)"
+ Enter renderizou o texto no sub-fluxo e gravou
`edges: {a7: {label: "Nao (para a Fase 7)"}}`; no nivel "Tudo" a conexao `a7`
apareceu com o mesmo texto.

### Conectores nos quatro lados do sentinela e escolha do lado

Pedido do usuario: (1) as conexoes pontilhadas nao podiam ser movidas do conector
onde estavam acopladas e (2) o no pontilhado precisava de conectores em cada lado
da caixa, nao apenas em um.

Feito:

- O cartao-sentinela passou a ter um conector nos QUATRO lados, no papel que lhe
  cabe: o "VEM DE" emite a linha (source) e o "VAI PARA" recebe (target).
- A escolha automatica do lado agora olha para onde esta a etapa ligada (antes era
  sempre direita/esquerda), e conexoes diferentes do mesmo sentinela nao caem no
  mesmo pino: a primeira fica no lado virado para a etapa, as demais usam os lados
  que sobram.
- A escolha do usuario e gravada em `ghostEdges` no arquivo de layout, por conexao
  (`{"ghost-edge-in-a24": {"sourceHandle": "top"}}`).
- A conexao derivada ficou reconectavel: arrastar a ponta para outro conector
  funciona nos lados esquerdo, direito e inferior.
- Como o arraste NAO acerta o lado de cima (ver abaixo), a barra de controles
  ganhou botoes de lado (`LADO ← ↑ → ↓`) quando a conexao selecionada e derivada.
  Por eles a escolha e direta, visivel e vale para os quatro lados.

Limitacao registrada: ao arrastar a ponta ate o conector de CIMA, o React Flow nao
resolve o alvo. Investiguei no codigo da biblioteca e por medicao no navegador: os
quatro conectores existem no DOM com as classes e atributos corretos
(`data-handleid`, `data-handlepos`, classe `source`, `connectable`,
`connectableend`), o proprio tracado desenhado a partir do conector de cima fica
correto (logo os limites internos o conhecem) e `document.elementFromPoint`
devolve o proprio conector. Mesmo assim `getClosestHandle`/`isValidHandle` nao o
aceitam durante o arraste, em nenhum deslocamento de -30 a +40 px ao redor. E
especifico do lado de cima: esquerda, direita e base funcionam. Preferi entregar a
escolha por botoes, que e confiavel e ainda mais descobrivel, a continuar
escavando a biblioteca.

Verificacao por mouse real (CDP): clicar no meio da conexao derivada seleciona e
abre a faixa; os botoes ← ↑ → ↓ gravaram `sourceHandle` left, top, right e bottom,
e o inicio do tracado acompanhou cada um (x=-229 na esquerda, y=56 no topo, x=-16
na direita, y=127 na base). O arraste da ponta persistiu para left, right e bottom.

### Refatoracao: sentinelas deixaram de ser "derivados" e viraram nos e conexoes comuns

Pedido do usuario, depois de varios defeitos nos componentes pontilhados: "em vez de
continuar modificando a conexao pontilhada, que foi criada com uma logica muito
particular, por que nao fazemos que as conexoes pontilhadas sejam simplesmente
conexoes normais so que pontilhadas?".

Ele estava certo, e a evidencia estava nesta propria memoria: os DOIS defeitos
graves da sessao (cartoes que se moviam sozinhos e o ajuste dos sentinelas apagado
ao trocar de nivel) nasceram do desenho antigo, em que os sentinelas eram
recalculados a cada render. Cada interacao (selecionar, escrever, religar, escolher
lado) precisava de encanamento proprio.

O que mudou:

- `flowPhaseView.ts`: `buildPhaseSentinels` virou `buildSentinelBlueprint`, que
  devolve o PADRAO de todas as fases, no mesmo formato das etapas de
  `flowDefaults` (nos e conexoes declarados, com posicao e tracado padrao). O id
  passou a incluir a fase dona (`ghost-in-f1-f7`, `ghost-edge-f1-a24`) porque os
  sentinelas de todas as fases existem ao mesmo tempo.
- `useFlowLayout.ts`: a definicao completa e `etapas + sentinelas`, e tudo passa
  pelo mesmo caminho: `mergeFlow` para aplicar os ajustes, `extractOverlay` para
  gravar so o que difere, `overlay.nodes`/`overlay.edges` como unico lugar de
  gravacao. Um efeito de reconciliacao acrescenta e remove sentinelas quando o
  fluxo muda, PRESERVANDO o objeto dos que ja existiam (identidade estavel = sem
  remedicao e sem deriva).
- Sumiram: `ghosts` e `ghostEdges` do arquivo, `ghostBase`, `ghostEdgeBase`,
  `ghostNonce`, `phaseLinkSignature`, `ghostAutoRef`, `rememberGhostPosition`,
  `phaseEdges`, `sourceEdgeId` e os desvios por "e derivado" na barra e no
  `WaypointEdge`. Ganho de brinde: as conexoes pontilhadas agora aceitam pontos de
  passagem.
- `services.py`: deixa de gravar `ghosts`/`ghostEdges` (continua aceitando o
  formato antigo para nao descartar arquivo ja gravado). O formato antigo NAO e
  convertido: o id antigo (`ghost-in-f7`) nao diz a qual fase pertencia e serve a
  mais de uma (f1 e f5 recebem da f7), entao qualquer conversao seria um chute.

Dois defeitos encontrados ao verificar a refatoracao:

1. Ao reescrever o padrao eu perdi `selectable`/`reconnectable` nas conexoes
   pontilhadas. Sem essas marcas o React Flow trata a ponta como conector livre e
   CRIA uma conexao nova ao arrastar, em vez de religar a existente.
2. **Causa raiz do relato original do usuario** ("nao consigo alterar a conexao de
   chegada"): o `reconnectEdge` do React Flow, por padrao, usa
   `shouldReplaceId: true` — ele DESCARTA a conexao antiga e cria outra com id
   novo (`xy-edge__...`). Com o id trocando, o ajuste gravado deixa de casar com a
   conexao e a pontilhada some, virando "conexao manual". Corrigido com
   `{ shouldReplaceId: false }`, que tambem conserta as conexoes normais no nivel
   "Tudo" (o mesmo defeito existia la, sem ninguem notar).

Verificacao por mouse real (CDP): arrastar o sentinela grava
`nodes: {"ghost-in-f1-f7": {"x":-150,"y":110}}`; os botoes de lado e o texto gravam
`edges: {"ghost-edge-f1-a24": {"label":"Retorno do ciclo","sourceHandle":"top"}}`;
trocar de nivel, trocar de fase e recarregar preservam tudo; no nivel "Tudo" nenhum
sentinela aparece. Na fase "Leitura e documentos", a CHEGADA de uma conexao "VAI
PARA" muda pelos quatro botoes (`targetHandle` top/left/right/bottom) E por
arraste da ponta, sem criar conexao nova. O mapa de fases segue com 7 cartoes e 11
conexoes agregadas.

### A refatoracao tambem removeu a limitacao do conector de cima

A limitacao registrada antes ("o arraste nao acerta o conector de cima do
sentinela") NAO existe mais depois da refatoracao. Medido por mouse real: arrastar
a chegada de `ghost-edge-f2-a11` ate o conector de cima marca `["top"]` durante o
arraste e grava `{"targetHandle":"top"}`.

Faz sentido com o que se sabia: as posicoes dos conectores sao medidas pelo React
Flow e so sao remedidas quando o no muda de tamanho. Com os sentinelas recriados a
cada render, a medicao ficava inconsistente; com objetos estaveis, ela se mantem.

Situacao atual dos quatro lados: funcionam por ARRASTE e pelos botoes, sem criar
conexao nova.

### Alinhamento dos degraus das conexoes (e o limite do roteador do React Flow)

Relato do usuario: conexoes que saem do mesmo no e chegam em nos de alturas
diferentes ficam com o degrau (trecho horizontal) em alturas ligeiramente
diferentes; ele sugeriu reaproveitar a ideia do encaixe de alinhamento.

Por que acontece: o React Flow coloca o degrau no MEIO do caminho entre a origem e
o destino. Como o destino de cada conexao tem altura diferente, cada meio cai em
uma altura diferente.

O que foi feito: `flowLanes.ts` calcula a altura do degrau de cada conexao e, por
proximidade (mesma tolerancia de 12 px do encaixe de nos), faz os degraus vizinhos
compartilharem a mesma altura (pela media). A altura e aplicada como `centerY` no
`getSmoothStepPath`. A comparacao e sempre com o PRIMEIRO item do grupo, para nao
encadear uma faixa inteira de degraus. O valor e derivado das posicoes: nunca e
gravado no arquivo.

LIMITE DESCOBERTO, importante: o roteador do React Flow so aceita uma altura de
degrau fixa quando os dois conectores sao opostos NO EIXO VERTICAL (base->topo ou
topo->base). Nesse caso o tracado desce, corre na horizontal e desce de novo, e a
altura do trecho horizontal passa a ser nossa. Quando uma das pontas esta na
LATERAL da caixa (base->esquerda, direita->base, e afins), o roteador monta um "L"
e escolhe a altura sozinho, ignorando o pedido (`centerY`/`centerX` nao sao usados
no ramo nao-oposto do `getPoints`). Como os sentinelas ficam ao LADO das etapas,
quase todas as conexoes pontilhadas caem nesse caso — nelas o degrau continua
sendo decidido pelo roteador.

Consequencia pratica: o alinhamento vale para conexoes verticais (o caso
"Sim"/"Nao" de uma decisao para dois nos de alturas diferentes, que esta nas
imagens do usuario). Para as pontilhadas laterais, alinhar exigiria substituir o
roteamento por um proprio, com o custo de acrescentar uma curva no tracado — fica
registrado como opcao, nao como algo feito.

Verificacao: `computeLaneY` foi conferido com o diagnostico do estado real (as
conexoes `a8` e `ghost-edge-f2-a10` compartilham o degrau 366, uma vertical e uma
lateral, o que mostra o agrupamento funcionando). O limite do roteador foi
confirmado lendo `getPoints` no `@xyflow/system` e medindo o tracado renderizado.

### Onde os ajustes do fluxograma ficam gravados (historico ate 2026-10-19)

Antes da persistencia versionada no Supabase, os ajustes iam para
`ATIVOS/flow_layout_state.json` e cache `localStorage` (`nape.fluxo.layout.*`),
sem ligacao a `version_id`. Esse caminho legado ainda existe nas APIs
`/api/fluxo/layout/`, mas a aba Regras do robo passou a usar documentos por versao.

## 2026-10-23 - fluxogramas versionados no Supabase

Implementado o modelo `(version_id, flow_key)` com definicao (IA) e layout (edicao)
no Supabase, acessado somente pelo Django (`SUPABASE_URL` +
`SUPABASE_SERVICE_ROLE_KEY` no `.env` da raiz do repositorio).

Referencia de construcao: `PAINEL_LOCAL/docs/FLUXOGRAMAS_VERSIONADOS.md`.

Pontos principais:

1. **Tabelas** `fluxogramas` e `fluxograma_publicacoes` (migration em
   `PAINEL_LOCAL/supabase/migrations/`).
2. **Seed** `python manage.py seed_fluxogramas` publica Enderecos e Obitos da versao
   `2026-10-07_6951eeb` a partir de `painel/data/flow_seed_2026-10-07_6951eeb.json`.
3. **Nova versao de codigo:** cadastro de rascunho na aba, pacote ZIP para IA,
   importacao JSON validada, publicacao; modal **Como criar?** documenta o fluxo.
4. **Layout:** gravacao explicita com botao **Salvar** e `revision` (conflito 409);
   rascunho local `nape.fluxo.draft.<version>.<flow>` com confirmacao ao restaurar
   apos F5; sem autosave remoto por arraste.
5. **Fallback offline:** definicao compilada em `flowDefaults.ts` apenas para
   `2026-10-07_6951eeb` quando o backend falha.
6. **Espelho local** `ATIVOS/fluxogramas_mirror.json` quando Supabase nao esta
   configurado (nao versionar no Git).

Rotas novas sob `/api/fluxo/documentos/`. O arquivo `flow_layout_state.json` deixa
de ser a fonte da aba, mas pode ser migrado no seed para o layout inicial da versao
baseline quando existir na maquina.

## 2026-10-19 - automação de nova versão

- nova versão preparada: 2026-10-19_9cd3f63
- commit remoto identificado: 9cd3f6306324870b10e4a0b3c950d1b01155467c
- resumo do commit:
  Merged PR 69859: fix(renajud): certidao de erro mostra so RENAJUD, sem '(CNH)'
- a estrutura `base` e `ajustado` foi criada automaticamente pela rotina da raiz do `NAPE_LOCAL`
- a nova `ajustado` nasceu da `base`, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-10-27 - automação de nova versão (0bc94d9) e multibase local

### Versão recebida e ativação

- nova versão preparada: `2026-10-27_0bc94d9`
- commit remoto identificado: `0bc94d9e2e4b05ad6e06e922f381b4d8747a3499`
- resumo do commit: Merged PR 70212: config(prd): IP do banco do eProc Criminal corrigido para 10.191.56.23
- a estrutura `base` e `ajustado` foi criada automaticamente pela rotina da raiz do `NAPE_LOCAL`
- a nova `ajustado` nasceu da `base`, sem reaproveitar alterações funcionais da versão ativa anterior
- versão ativa registrada em `ATIVOS/VERSAO_ATIVA.txt` (`TIPO=ajustado`, caminho `...\2026-10-27_0bc94d9\ajustado\nape-api`)
- worker local validado com pesquisas em **1g**, **ef**, **cr** e **2g**; telemetria `NAPE_METRICA` já inclui `"base"` (`metrica_localizador.py`) — alimenta coletor/Watcher sem branch adicional no `nape-api` só para emitir `base`

### Geração do `config.ini` multibase (`FERRAMENTAS/lib_nape_local_config.ps1`)

Decisão operacional: **não** copiar o `config.hml.ini` inteiro para o `ajustado` (quebraria Key Vault local, MySQL AVIPE e credenciais). O fluxo `Ensure-LocalRuntimeConfig` passou a:

1. **Base do arquivo:** `config.ini.example` da versão (estrutura local, `[mysql]` 1G, Key Vault `nape-app-kv`, worker/telemetria locais).
2. **Do HML (somente multibase):** `Merge-MultibaseFromHmlConfig` traz de `config.hml.ini` da mesma versão:
   - em `[geral]`: `bases`, `bases_obitos`, `base_legado`, `max_falhas_base`, `voltas_suspensao_base`
   - blocos completos `[base:ef]`, `[base:cr]`, `[base:2g]`, … (hosts eProc, localizadores, URLs de homologação).
3. **Overrides locais** (`Apply-LocalConfigOverrides` + multibase):
   - `Apply-LocalMultibaseKeyVaultAliases`: em cada `[base:*]` com `mysql.password`, força `mysql.user` e `mysql.password` locais (ver `nape_local.config.json`).
   - `Apply-LocalMultibaseEprocApiOverrides`: replica `eproc_api.sigla_usuario` local; se `eproc_api.senha_usuario` no HML for `kv:…` inexistente no `nape-app-kv`, substitui pela senha literal de teste local (evita `cred-usuario-nape` / segredos só do cofre HML).
4. **Validação:** `Assert-LocalConfigStructure` exige `geral.bases` alinhado ao HML e presença das seções `[base:*]` extras (exceto a legada `1g`, que continua em `[mysql]` / example).

Cabeçalho do INI gerado documenta essa política (comentários no topo do arquivo).

**Regenerar** na versão ativa: `FERRAMENTAS\reaplicar_config_ajustado.ps1` (ou recriação/verificação de versão, que já chama `Ensure-LocalRuntimeConfig`).

### `nape_local.config.json` — novos campos

| Campo | Valor local adotado | Efeito |
|-------|---------------------|--------|
| `local_mysql_eproc_user` | `virtual` | MySQL eProc HML nas bases extras (mesmo usuário da 1G legada no example) |
| `local_mysql_eproc_hml_password` | `kv:mysql-eproc-password` | alias no `nape-app-kv` (segredo `mysql-eproc-nape-hml-password` não existia no cofre local) |
| `local_sigla_usuario` | `NAPE_PE` | `[eproc_api]` e bases extras (antes `WS-DSDP` no overlay) |
| `branch` (sync remoto) | `main` | alinhado ao fluxo oficial de novas versões |

Default em código: `Get-LocalSiglaUsuario` → `NAPE_PE`; `Get-LocalMysqlEprocUser` → `virtual`; senha KV → `kv:mysql-eproc-password`.

### Overlay e modelo

- `RECRIACAO/MODELO_LOCAL/nape-api-overlay/config.ini`: `sigla_usuario = NAPE_PE` (referência do overlay quando não há `config.ini.example`).

### Integração Watcher / Supabase (contexto)

- Coletor (`avipe_painel_sync`): persiste `base` em `watcher_pesquisas` (commit `b8041fd`).
- Painel (`avipe_painel_web`): coluna **Base** na aba Pesquisa (commit `cb7028c`).
- **Atenção (futuro, Supabase/coletor):** unicidade `(origem_ambiente, pesquisa_chave)` **não** inclui instância eProc; colisão possível se o mesmo processo/CPF/ciclo existir em duas bases com a mesma chave — ver `avipe_painel_sync/MEMORIA_CONSTRUCAO.md` e `avipe_painel_web/MEMORIA_CONSTRUCAO.md`. Risco baixo enquanto as instâncias forem distintas na prática.

## 2026-11-10 - automação de nova versão

- nova versão preparada: 2026-11-10_89f7505
- commit remoto identificado: 89f7505d4771b05f58b99236ebf3ca86c60f889e
- resumo do commit:
  Merged PR 70889: fix(renajud): homologa├º├úo passa a usar o client renajud-tjsp
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-13 - automação de nova versão

- nova versão preparada: 2026-11-13_29c5f83
- commit remoto identificado: 29c5f8348de0fc38fdcaa53adc04e26f55a0f7b8
- resumo do commit:
  Merged PR 70971: feat(watcher): M1 Azure ÔÇö SPA + API pesquisa (avipe_pesquisa_endereco)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-13 - automação de nova versão

- nova versão preparada: 2026-11-13_d235ca8
- commit remoto identificado: d235ca8d7e895203a709706de938bfae2e03aba5
- resumo do commit:
  Merged PR 71100: Watcher Azure M2 ÔÇö Lotes + Home Entradas (sem rollups)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-13 - automação de nova versão

- nova versão preparada: 2026-11-13_66fbae6
- commit remoto identificado: 66fbae618eace1c51e8ce5722ea2264d32c19c63
- resumo do commit:
  Merged PR 71120: feat(watcher): M3 preferidos Azure (API, DDL, UI HML)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-14 - automação de nova versão

- nova versão preparada: 2026-11-14_519b0b1
- commit remoto identificado: 519b0b1278eaf0aec5631d3f0a264728be896695
- resumo do commit:
  Merged PR 71136: Watcher M4 ÔÇö schema 2 com telemetria MySQL direta (sem job externo)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-16 - automação de nova versão

- nova versão preparada: 2026-11-16_d445409
- commit remoto identificado: d4454097369a8e1b3f514ed308e1f5e6afeea483
- resumo do commit:
  Merged PR 71175: Watcher M5 (HML): rollups, WebJob noturno e per├¡odos longos na Home
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-16 - automação de nova versão

- nova versão preparada: 2026-11-16_179ed1d
- commit remoto identificado: 179ed1d1708bb836d0aa4e2b163749dec15fc020
- resumo do commit:
  Merged PR 71185: Watcher M6 (Azure): paridade Home/Pesquisa e dias n├úo ├║teis
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-16 - automação de nova versão

- nova versão preparada: 2026-11-16_730ad88
- commit remoto identificado: 730ad8895650ce37bfa527835693977cec6caff1
- resumo do commit:
  Merged PR 71209: fix(watcher): M7 ÔÇö hotfixes Home, Evolu├º├úo, rollups h├¡bridos e worker
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-17 - automação de nova versão

- nova versão preparada: 2026-11-17_c010f13
- commit remoto identificado: c010f13712a82e4dcfed60f23fd0ffae96ab1761
- resumo do commit:
  Merged PR 71263: Watcher M7ÔÇôM9 ÔÇö specs, contagem unificada, rollup inser├º├úo tardia e dual-eixo
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-17 - automação de nova versão

- nova versão preparada: 2026-11-17_3e339f3
- commit remoto identificado: 3e339f347eb19ac56633e81acba5ae34b924dec4
- resumo do commit:
  Merged PR 71291: Watcher ÔÇö Lotes alinhados ao Modo 2 (dia├ù├│rg├úo) com rollup
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-17 - Atlas NAPE M1 (migração Azure)

- Entrega M1 concluída no `nape-api` da versão ativa `2026-11-17_3e339f3`: blueprint `/atlas`, `/api/atlas/me`, `/api/atlas/config`, static `static/atlas/`, testes `test_atlas_auth.py`.
- Frontend `nape`: `build:azure`, `AppAzure.tsx`, sem Supabase no boot do bundle Azure.
- Estudo: `projetos/atlas_migration/` — [ENTREGA_M1.md](../atlas_migration/ENTREGA_M1.md), spec `ATLAS_M1_AZURE.md` no nape-api.
- Próximo: M2 `GET /api/atlas/operacional/resumo` — [PROMPT_CONVERSA_M2.md](../atlas_migration/PROMPT_CONVERSA_M2.md).
- Política de dados: `nape_*` Supabase → `avipe_nape_*` (M3+); operação AVIPE só leitura — [MODELO_DADOS_ORIGENS.md](../atlas_migration/MODELO_DADOS_ORIGENS.md).

## 2026-11-17 - Atlas NAPE M2 (operação Azure)

- Entrega M2: `GET /api/atlas/operacional/resumo`, `atlas/operacional.py`, VIEW `avipe_watcher_linha`, testes `test_atlas_operacional` (7 OK).
- Frontend: `fetchOperacionalResumo`, `AppAzure.tsx`, ramo Azure em `supabase-metrics.ts`.
- Registro: [ENTREGA_M2.md](../atlas_migration/ENTREGA_M2.md). Evidência HML: paridade M0 + DDL Watcher na tabela do PR.
- M3 (17/11): estrutura MySQL, ETL, `/api/atlas/estrutura` — [ENTREGA_M3.md](../atlas_migration/ENTREGA_M3.md).
- M4 (17/11): home integrada — `main-azure.tsx` monta `App.tsx`; Easy Auth; `/admin` bloqueado — [ENTREGA_M4.md](../atlas_migration/ENTREGA_M4.md), [ATLAS_M4_AZURE.md](VERSOES/2026-11-17_3e339f3/ajustado/nape-api/ATLAS_M4_AZURE.md).
- M5 (17/11): admin leitura — allowlist `avipe_atlas_admin`, `GET /api/atlas/admin/overview` — [ENTREGA_M5.md](../atlas_migration/ENTREGA_M5.md), [ATLAS_M5_AZURE.md](VERSOES/2026-11-17_3e339f3/ajustado/nape-api/ATLAS_M5_AZURE.md).
- M6 (17/11): admin escrita — `atlas/admin_mutations.py`, REST `/api/atlas/admin/*`, paridade `supabase-admin.ts`, `/admin` editável Azure, `test_atlas_admin_mutations` — [ENTREGA_M6.md](../atlas_migration/ENTREGA_M6.md), [ATLAS_M6_AZURE.md](VERSOES/2026-11-17_3e339f3/ajustado/nape-api/ATLAS_M6_AZURE.md).
- M7 (17/11): exports Excel (home implantação, admin estrutura) + relatório HTML no bundle Azure; `features.exports` em `/api/atlas/config`; logos via `BASE_URL` embutidos no HTML; static rebuild — [ENTREGA_M7.md](../atlas_migration/ENTREGA_M7.md), [ATLAS_M7_AZURE.md](VERSOES/2026-11-17_3e339f3/ajustado/nape-api/ATLAS_M7_AZURE.md).
- M8 (17/11): **fechado** — CSP; bundle auditado; DDL+ETL HML; HML Easy Auth (401 anônimo); 27 testes — [ENTREGA_M8.md](../atlas_migration/ENTREGA_M8.md), [ATLAS_M8_AZURE.md](VERSOES/2026-11-17_3e339f3/ajustado/nape-api/ATLAS_M8_AZURE.md).
- M9 (17/11): **cutover técnico PRD** — DDL Watcher 002/003 + Atlas 001/002 em `nape_core_db`; ETL 1:1; `config.prd.ini` `[atlas]`; Easy Auth 302 na borda; pendências: deploy release, seed `avipe_atlas_admin`, matriz autenticada, comunicação formal — [ENTREGA_M9.md](../atlas_migration/ENTREGA_M9.md), [ATLAS_M9_AZURE.md](VERSOES/2026-11-17_3e339f3/ajustado/nape-api/ATLAS_M9_AZURE.md).
- Próximo: M10 descomissionamento Supabase Atlas.
- DDL/ETL APP/HML/PRD: [DDL_POR_MILESTONE.md](../atlas_migration/DDL_POR_MILESTONE.md), [PROMOCAO_HML_DDL_ETL.md](../atlas_migration/PROMOCAO_HML_DDL_ETL.md).

## 2026-11-17 - automação de nova versão

- nova versão preparada: 2026-11-17_2cb05c6
- commit remoto identificado: 2cb05c63590ec066e6cb11ae3760c912f5802eba
- resumo do commit:
  Merged PR 71318: Atlas NAPE no Azure ÔÇö promo├º├úo HML (M1ÔÇôM8)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-17 - automação de nova versão

- nova versão preparada: 2026-11-17_2e35dc8
- commit remoto identificado: 2e35dc85298b05d09cbc3eec4ac505e85cf4186d
- resumo do commit:
  Merged PR 71327: feat/azure-watcher-catalogo-atlas-hml
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-18 - automação de nova versão

- nova versão preparada: 2026-11-18_62db83c
- commit remoto identificado: 62db83c2d8ba32d10c6a7bc0ac6dba0b28b59927
- resumo do commit:
  Merged PR 71346: fix(watcher): alinhar Home Entradas por RAJ com a Pesquisa (eixo entrada)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-18 - automação de nova versão

- nova versão preparada: 2026-11-18_8d924a5
- commit remoto identificado: 8d924a5ac03c5a474d1811310468e3ef62ab6fdd
- resumo do commit:
  Merged PR 71350: fix(prd): telemetria MySQL no worker e Atlas com contagem Modo 3
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-18 - automação de nova versão

- nova versão preparada: 2026-11-18_7fb5216
- commit remoto identificado: 7fb52168c81061b3bee89540781284fa3e287203
- resumo do commit:
  Merged PR 71361: fix(watcher): corrigir +3h em Processado em / Juntado em (Azure ├ù Supabase)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-18 - automação de nova versão

- nova versão preparada: 2026-11-18_7c3502c
- commit remoto identificado: 7c3502c435f220a8b360f3d550027d6a05f76e8a
- resumo do commit:
  Merged PR 71381: Corrigir coluna RAJ vazia na aba Lotes (PRD)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-18 - automação de nova versão

- nova versão preparada: 2026-11-18_702457e
- commit remoto identificado: 702457ee21f3b5dec90b27695fc316635132bf8e
- resumo do commit:
  Merged PR 71398: Feature/2026 11 18 c17be86 feature/serpjud client proprio
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-18 - automação de nova versão

- nova versão preparada: 2026-11-18_fabed5a
- commit remoto identificado: fabed5a4375a055107674571aee83cec55746192
- resumo do commit:
  Merged PR 71445: fix(webjobs): run.py acha o bootstrap pela raiz do site (c├│pia do Kudu)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-19 - automação de nova versão

- nova versão preparada: 2026-11-19_25b43fd
- commit remoto identificado: 25b43fd9e5e3746f90489484b5731a4d1a760404
- resumo do commit:
  Merged PR 71470: Reorganiza documenta├º├úo (raiz limpa) e fixa su├¡te de testes (290 OK)
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-19 - automação de nova versão

- nova versão preparada: 2026-11-19_aca5804
- commit remoto identificado: aca5804ee4b30a62fb8a58715038233a7097cc94
- resumo do commit:
  Merged PR 71471: hotfix(HML): desativa singleton do WebJob avipe
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-19 - automação de nova versão

- nova versão preparada: 2026-11-19_b181433
- commit remoto identificado: b18143362623fdf8b53c4b6639c6529b6c63b500
- resumo do commit:
  Merged PR 71491: fix(otp): endere├ºos e ├│bitos compartilham a solicita├º├úo de OTP do painel
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-23 - automação de nova versão

- nova versão preparada: 2026-11-23_2427f98
- commit remoto identificado: 2427f98d5f44a5e86701e036e84a8ec683fb028b
- resumo do commit:
  Merged PR 71572: Atlas (Estrutura): modal de primeiras pesquisas e renomea├º├úo ÔÇ£Varas com utiliza├º├úoÔÇØ
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-11-23 - automação de nova versão

- nova versão preparada: 2026-11-23_a200b8c
- commit remoto identificado: a200b8cc2ad28a2a06baaa2145efbf49d4167c23
- resumo do commit:
  Merged PR 71659: Atlas: melhorias no modal "Unidades que iniciaram pesquisas"
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-12-03 - automação de nova versão

- nova versão preparada: 2026-12-03_700ab12
- commit remoto identificado: 700ab121d4a5fcb03463be843a4e1a2d9d1aa794
- resumo do commit:
  Merged PR 72411: Mapa de calor de utiliza├º├úo no Atlas
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-12-03 - automação de nova versão

- nova versão preparada: 2026-12-03_0c4bc69
- commit remoto identificado: 0c4bc697c8cc2805c3982d1ea3a404f7889fdef4
- resumo do commit:
  Merged PR 72500: chore(obitos): intervalo entre ciclos do modo ├│bitos em 40 s
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-12-03 - modo óbitos no Watcher e no Atlas

- versão: `2026-12-03_0c4bc69` (`ajustado`)
- o select Modo passa a escolher a fila (`avipe_pesquisa_endereco` ou `avipe_pesquisa_obito`), em vez de filtrar a telemetria da view de endereços
- view `avipe_watcher_linha_obito` e coluna `fila` no rollup aplicadas em HML (5.518 linhas) e produção (14 linhas)
- Home e Lotes têm select próprio; o Atlas tem um select para o aplicativo inteiro
- plano: `VERSOES/2026-12-03_0c4bc69/ajustado/PLANO_MODO_OBITOS_WATCHER_ATLAS.md`
- histórico de construção: `VERSOES/2026-12-03_0c4bc69/ajustado/MEMORIA_CONSTRUCAO.md`

## 2026-12-04 - automação de nova versão

- nova versão preparada: 2026-12-04_8b60063
- commit remoto identificado: 8b600634279e8365c7462e3f6903f6c708d96025
- resumo do commit:
  Merged PR 72521: feat(watcher-atlas): modo ├ôbitos com fila avipe_pesquisa_obito e select nas abas
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-12-04 - automação de nova versão

- nova versão preparada: 2026-12-04_0ed016c
- commit remoto identificado: 0ed016ccad0fe94f04d99851f50bf687c9be8e0b
- resumo do commit:
  Merged PR 72573: fix(watcher-atlas): chips Home, Modo na nav, calor por processo e loading
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-12-04 - automação de nova versão

- nova versão preparada: 2026-12-04_d692114
- commit remoto identificado: d692114444595c3b67ee48a0a18923e4b351833c
- resumo do commit:
  Merged PR 72587: fix(watcher): Home em Todo per├¡odo sem dias no rollup
- a estrutura ase e justado foi criada automaticamente pela rotina da raiz do NAPE_LOCAL
- a nova justado nasceu da ase, sem reaproveitar alterações funcionais da versão ativa anterior
- a ativação dessa nova versão depende de validação manual, salvo uso explícito da opção de ativação

## 2026-12-08 - espelho PRD → MySQL APP

- pacote `FERRAMENTAS/espelho_prd_mysql_app`: schema-check, download para staging e apply só no APP, com backup prévio
- primeira carga aplicada neste dia no APP local; rollups de 18/11/2025 a 07/12/2026 com `ambiente=app`
- o PRD permanece somente leitura
- Central: aba **Espelho** (`?tab=espelho`) e rotas `/api/espelho/`
- guia: seção Espelho em `GUIA_OPERACAO_DIARIA.md`

## 2026-12-08 - revisão do espelho

- diff de 14 dias passa a usar subquery no PRD para `(base, num_processo)`, em vez de montar a lista de pares em Python (IN grande estourava o tempo)
- exportação: filas antes dos logs; carga no APP permanece na ordem anterior
- `counts.py`: contagem ao vivo do APP separada das linhas baixadas
- rollup in-process (`executar_refresh_dia`) com preflight; o script `watcher_rollup_backfill.py` não autentica via `kv:` nesta máquina
- aba Espelho: colunas PRD / baixadas / APP, chips de conexão, recarga completa e atalhos de Rotina, Monitoramento e Watcher
- smoke visual da Pesquisa do Watcher ainda não foi feito
- dry-run do diff em 08/12/2026 (sem gravar staging): endereços 5 356 de 34 623, execuções 107 245 de 414 506, processos 11 607; o SQL de `avipe_log_processo` inclui a subquery `(base, num_processo)`

## 2026-12-08 - publicação na aba Branching, monitoramento e toast

- etapa 6 da aba Branching passou a **Publicacao**: PR feature → `dev`, homologação após merge, depois PR `dev` → `main` (`BranchPublicationSection.tsx`, snapshot `publication` em `branch_flow_state.json`)
- revisores do PR editáveis; pacote titulo/descricao reutilizado na promoção; status remoto atualizável pela central
- sincronizar workspace do `ajustado` não publica sozinho: precisa commit + push; exclusões rastreadas entram no `git add` quando selecionadas
- Monitoramento: atalhos Watcher e Atlas do nape-api local quando o sistema está no ar
- toast de ação: erro de rede visível; falha/`output` permanece até dispensar
- detalhe de construção da central: `PAINEL_LOCAL/docs/FLUXOGRAMAS_VERSIONADOS.md` (seção rodada 2026-12-08)
