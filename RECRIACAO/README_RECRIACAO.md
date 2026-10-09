# Recriacao do Ambiente NAPE

Esta pasta centraliza os materiais usados para recriar o ambiente local do NAPE em uma nova maquina ou remontar rapidamente o ambiente atual.

## O que existe aqui

- `GUIA_RECRIACAO_RAPIDA.md`
  guia enxuto de reconstrucao do ambiente
- `CHECKLIST_RECRIACAO_NOVA_MAQUINA.md`
  checklist operacional para montagem em outra maquina
- `MODELO_LOCAL\`
  arquivos reaproveitaveis que devem ser aplicados sobre uma copia limpa do `nape-api`
- `recriar_ambiente_nape_local.ps1`
  script principal de recriacao
- `recriar_ambiente_nape_local.bat`
  atalho para executar o script principal

## Proposito

O objetivo desta pasta e tornar repetivel o processo de:

1. criar a estrutura `NAPE_LOCAL`
2. baixar a versao atual do `nape-api`
3. preparar `base` e `ajustado`
4. aplicar o modelo local
5. preparar a `PAINEL_LOCAL`
6. preparar o `avipe_painel` mais recente do repositorio GitHub configurado
7. criar `.venv`
8. instalar dependencias
9. apontar a versao ativa
10. deixar o ambiente pronto para uso

## Como usar

Na raiz do `NAPE_LOCAL`, execute:

```bat
RECRIACAO\recriar_ambiente_nape_local.bat
```

Esse fluxo usa:

- a URL do repositorio em `..\nape_local.config.json`
- a variavel `NAPE_AZDO_PAT`
- o caminho base do `avipe_painel` em `..\nape_local.config.json`
- a URL do repositorio do `avipe_painel` em `..\nape_local.config.json`
- as variaveis Azure do Windows:
  - `AZURE_TENANT_ID`
  - `AZURE_CLIENT_ID`
  - `AZURE_CLIENT_SECRET`

## Credenciais por usuario

As credenciais usadas por este ambiente sao pessoais.

Cada usuario precisa:

1. entrar no Azure DevOps com a propria conta
2. abrir a opcao de gerar credencial Git
3. copiar a credencial gerada
4. reunir tambem as credenciais Azure exigidas pelo ambiente
5. salvar tudo localmente na propria maquina

No ambiente local, a credencial Git fica na variavel:

- `NAPE_AZDO_PAT`

As credenciais Azure ficam nestas variaveis:

- `AZURE_TENANT_ID`
- `AZURE_CLIENT_ID`
- `AZURE_CLIENT_SECRET`

Na central local do `NAPE_LOCAL`, existem campos proprios para salvar essas variaveis no Windows do usuario atual.

Sem essas credenciais:

- a rotina diaria nao consegue consultar novas versoes
- a automacao de atualizacao nao consegue acessar o remoto
- a recriacao automatizada pode falhar ao tentar baixar o repositorio
- o acesso aos recursos Azure do sistema nao fica completo

## Escopo atual da recriacao

Na sexta-feira, 21 de agosto de 2026, a recriacao considera o ambiente completo:

- `nape-api` ajustado
- `PAINEL_LOCAL`
- integracao com o `avipe_painel`

No caso do `avipe_painel`, a rotina tenta trabalhar com a versao mais recente do repositorio GitHub configurado.

Se a pasta local do `avipe_painel` estiver limpa, ela pode ser atualizada automaticamente.

Se houver alteracoes locais nessa pasta, a rotina preserva o conteudo existente e pula a atualizacao automatica.

## Local atual do AVIPE Painel

Hoje, o `avipe_painel` integrado ao ambiente esta fora da pasta `TJSP_AVIPE` e fica em:

`C:\Users\dpestilli\projetos\avipe_painel`

Isso funciona porque:

- `avipe_root_dir` esta configurado como `C:\Users\dpestilli\projetos`
- a rotina deriva o caminho final do painel como `avipe_root_dir\avipe_painel`

Se, em outro ambiente, `avipe_root_dir` for alterado para outra pasta, esse caminho final muda tambem.
Por isso, ao recriar o ambiente, esse valor precisa ser conferido antes de testar a integracao do AVIPE.

## Observacao importante

O modelo local foi baseado no ambiente operacional validado no TJSP. Ele serve como ponto de partida e ainda pode exigir revisao manual caso o `nape-api` mude estruturalmente no futuro.
