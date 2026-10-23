# Guia de Recriacao Rapida

## Uso mais simples

1. abrir a raiz do projeto `central_nape`
2. conferir o `.env` local da raiz, com `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`,
   `AZURE_CLIENT_SECRET` e a credencial Git
3. rodar:

```bat
recriar_ambiente_nape_local.bat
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
- valida e prepara a `PAINEL_LOCAL` (venv Python 3.11, migracoes Django)
- localiza ou instala Node.js/npm (winget ou runtime portatil em `FERRAMENTAS\runtime`)
- instala dependencias do frontend React (`PAINEL_LOCAL\frontend`) quando necessario
- baixa ou atualiza o `avipe_painel` mais recente do repositorio GitHub configurado
- valida e prepara o `avipe_painel`
- atualiza `ATIVOS\VERSAO_ATIVA.txt`

O recriador carrega as credenciais desse `.env` sem gravar os valores nas
variaveis permanentes do Windows. Para a credencial Git, aceita `NAPE_AZDO_PAT`
ou o nome legado `azure_git_credential`. O arquivo `.env` e local e ignorado
pelo Git.

Virtualenvs existentes sao verificadas e reparadas para usar Python 3.11, inclusive
quando o `pyvenv.cfg` ainda aponta para o perfil de outro usuario do Windows.

Node.js nao precisa estar preinstalado em `C:\Program Files\nodejs`: o recriador
resolve npm no PATH, via winget ou via download portatil (detalhes em
`README_RECRIACAO.md`).

## Caminho atual do AVIPE Painel

O caminho configurado deve pertencer a esta maquina/usuario. Se `avipe_root_dir`
ainda apontar para o perfil de outro usuario do Windows, a recriacao prepara o
NAPE e a central, mas pula o AVIPE Painel e mostra um aviso; ajuste o caminho e
configure o `config.ini` proprio antes de habilitar essa integracao.

No ambiente originalmente documentado, o painel integrado ficava em:

`C:\Users\dpestilli\projetos\avipe_painel`

Esse local e derivado de `nape_local.config.json`.

## O que ainda deve ser conferido ao final

- se o `config.ini` esta correto para a nova maquina
- se o banco esta acessivel
- se o Key Vault esta acessivel
- se o painel sobe normalmente com `iniciar_nape_local.bat`
- se a central sobe normalmente com `abrir_central_nape_react.bat`
- se o `avipe_painel` abre corretamente em `http://127.0.0.1:8000/`
