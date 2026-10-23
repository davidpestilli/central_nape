# Guia de Operacao Diaria do NAPE_LOCAL

Este guia resume o fluxo atual da operacao local.

## Stack em uso

Desde 12 de agosto de 2026, a central principal usa:

- frontend: React + Vite + TypeScript + Tailwind
- backend: Django servindo APIs e acoes operacionais

O frontend Django antigo foi preservado apenas como legado.

## Fluxo recomendado

1. abrir a central principal com `abrir_central_nape_react.bat`
2. conferir a versao ativa mostrada na tela
3. conferir se a credencial Git do Azure DevOps esta cadastrada (PAT com permissao de push e de criar pull request)
4. conferir se as credenciais Azure do usuario tambem estao cadastradas
5. escolher o canal do dia antes de rodar a rotina:
   - `main` oficial
   - branch de trabalho
6. executar a rotina diaria
7. observar em qual cenario voce esta
8. decidir se continua na versao atual ou se prepara migracao
9. iniciar ou reiniciar o sistema
10. acompanhar Monitoramento, OTP local e AVIPE Painel pela central React

Quando a Coleta APP do console AVIPE Sync estiver ligada, o coletor le `nape_metrica.log` da **versao ativa** mostrada na Central (`ATIVOS/VERSAO_ATIVA.txt`). A Pesquisa do Watcher em ambiente APP reflete essa versao. Detalhe: `avipe_painel_sync/docs/COLETA_APP_VERSAO_ATIVA.md`.

## Como a rotina diaria decide

A tela de rotina diaria considera tres referencias ao mesmo tempo:

- `main` oficial
- branch de trabalho
- versao local ativa

Ela nao serve apenas para dizer se existe commit novo. Ela tambem ajuda a responder:

- se hoje voce quer seguir a linha oficial
- se hoje voce quer seguir uma branch de homologacao
- se a sua versao local ainda corresponde ao canal escolhido

## Credenciais do usuario

As credenciais Git e Azure continuam sendo pessoais.

Se esta for uma nova maquina, ou um novo usuario no mesmo ambiente:

1. entrar no Azure DevOps com a propria conta
2. gerar a propria credencial Git
3. abrir a central local
4. colar a credencial Git no campo proprio
5. preencher tambem:
   - `AZURE_TENANT_ID`
   - `AZURE_CLIENT_ID`
   - `AZURE_CLIENT_SECRET`
6. salvar tudo localmente no Windows

Para iniciar a central com credenciais locais em arquivo, coloque na raiz de
`NAPE_LOCAL` um `.env` com `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`,
`AZURE_CLIENT_SECRET` e a credencial Git. A central aceita `NAPE_AZDO_PAT`
ou, para compatibilidade com o nome usado neste ambiente, `azure_git_credential`.
Variaveis ja definidas no processo tem precedencia. O `.env` e local e nao deve
ser commitado.

Sem essas credenciais:

- a verificacao de novas versoes nao funciona
- o acesso aos recursos Azure fica incompleto
- a integracao com AVIPE pode nao aproveitar os segredos esperados

## Cenarios

### Cenario 1

Nao ha versao nova.

Acao recomendada:

- iniciar o sistema
- acompanhar o worker
- abrir o OTP se necessario
- seguir trabalhando normalmente

### Cenario 2

Ha versao nova, mas voce nao quer migrar ainda.

Acao recomendada:

- manter a versao atual como referencia do dia
- deixar a nova versao para revisao posterior
- registrar decisoes importantes na memoria geral

### Cenario 3

Ha versao nova e voce quer migrar.

Acao recomendada:

- preparar a nova versao
- validar scripts e comportamento
- so depois adotar a nova versao como principal

### Cenario 4

Ha interesse em transformar uma mudanca local em linha de desenvolvimento.

Acao recomendada:

- verificar se a mudanca esta apenas na `ajustado`
- decidir se ela e operacional ou funcional
- se for apenas operacional, manter fora de branch
- se for funcional, criar branch a partir da `base` da versao
- registrar claramente o nome da branch e o motivo (o motivo informado na aba Branching tambem vai para o corpo da mensagem do commit no Azure)

## Regra pratica para branch

Use esta pergunta como filtro:

`essa mudanca precisa continuar existindo como historico de codigo, alem desta maquina e desta versao?`

Se a resposta for `nao`:

- manter a mudanca na `ajustado`

Se a resposta for `sim`:

- criar branch a partir do commit da `base`
- levar para a branch apenas o que deve continuar valendo em outras retomadas

## Passo a passo fechado para criacao de branch

1. confirmar qual versao servira de origem
2. abrir a `base` dessa versao como referencia limpa
3. comparar `base` e `ajustado`
4. listar o que e:
   - infraestrutura local
   - correcao funcional
   - experimento
5. descartar da branch tudo o que for apenas operacional
6. na central, preencher **Motivo** no planejamento (ele sera reutilizado na mensagem do commit remoto)
7. criar a branch no repositorio da versao a partir do commit da `base`
8. aplicar somente as mudancas selecionadas
9. validar o comportamento
10. criar o commit da selecao (assunto `tipo: nome-curto`, corpo = motivo) e fazer push
11. na **Etapa 6 — Pull request** da aba Branching: escolher destino `main`, `dev` ou ambos; preencher titulo e descricao; criar o PR (revisores padrao ja entram automaticamente)
12. registrar a branch no `VERSAO.md` da versao
13. registrar a decisao na `MEMORIA_GERAL.md` (incluir links dos PRs quando existirem)

## Atalhos importantes

- central atual:
  `C:\Users\dpestilli\projetos\NAPE_LOCAL\abrir_central_nape_react.bat`
- verificar atualizacao:
  `C:\Users\dpestilli\projetos\NAPE_LOCAL\verificar_atualizar_nape_local.bat`
- recriar ambiente:
  `C:\Users\dpestilli\projetos\NAPE_LOCAL\recriar_ambiente_nape_local.bat`

## Local do AVIPE Painel

O AVIPE Painel integrado pela central esta atualmente em:

`C:\Users\dpestilli\projetos\avipe_painel`

Esse caminho depende do valor `avipe_root_dir` em `nape_local.config.json`.

Enquanto `avipe_root_dir` permanecer como `C:\Users\dpestilli\projetos`, a central encontrara o painel corretamente.

## Legado

Se for necessario consultar a interface Django antiga:

- atalho:
  `C:\Users\dpestilli\projetos\NAPE_LOCAL\PAINEL_LOCAL\Legado\abrir_central_nape_legado.bat`
- URL:
  `http://127.0.0.1:8787/legado/`

## Regra de ouro

Primeiro verificar, depois decidir, e so entao iniciar o trabalho do dia.
