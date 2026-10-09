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

## 2026-09-07 - central e fluxo de branch

A central React executa inicio, parada, status e OTP sem abrir uma nova aba. Versoes incompletas nao aparecem como prontas para ativacao.

O fluxo de branch passou a ser: planejar, comparar `base` e `ajustado`, selecionar arquivos funcionais, criar o workspace a partir da `base`, copiar os arquivos selecionados, subir, validar, criar commit seletivo e somente entao fazer push.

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
