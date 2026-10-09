# Guia de Recriacao Rapida

## Uso mais simples

1. abrir a pasta `NAPE_LOCAL`
2. garantir as variaveis Azure e `NAPE_AZDO_PAT`
3. rodar:

```bat
RECRIACAO\recriar_ambiente_nape_local.bat
```

## O que o script faz

- garante a estrutura base do `NAPE_LOCAL`
- consulta o commit remoto atual do `nape-api`
- cria a pasta da versao se necessario
- baixa a copia limpa em `base`
- cria a copia `ajustado`
- aplica o modelo local atual
- cria a `.venv` do `nape-api`
- instala `requirements.txt`
- valida e prepara a `PAINEL_LOCAL`
- baixa ou atualiza o `avipe_painel` mais recente do repositorio GitHub configurado
- valida e prepara o `avipe_painel`
- atualiza `ATIVOS\VERSAO_ATIVA.txt`

## Caminho atual do AVIPE Painel

No ambiente atual, o painel integrado fica em:

`C:\Users\dpestilli\projetos\avipe_painel`

Esse local e derivado de `nape_local.config.json`.

## O que ainda deve ser conferido ao final

- se o `config.ini` esta correto para a nova maquina
- se o banco esta acessivel
- se o Key Vault esta acessivel
- se o painel sobe normalmente com `iniciar_nape_local.bat`
- se a central sobe normalmente com `abrir_central_nape_react.bat`
- se o `avipe_painel` abre corretamente em `http://127.0.0.1:8000/`
