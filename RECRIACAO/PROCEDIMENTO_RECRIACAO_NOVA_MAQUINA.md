# Procedimento de recriacao do NAPE em outra maquina

Este procedimento prepara uma copia local executavel do `nape-api` quando
`VERSOES` esta vazia, foi limpa pelo Git ou `ATIVOS\VERSAO_ATIVA.txt` aponta
para um caminho de outra maquina. A recriacao baixa o codigo do Azure DevOps,
aplica os arquivos locais do modelo e atualiza o caminho ativo para a maquina
atual.

## Pre-requisitos

- Windows com Git e PowerShell.
- Python 3.11 instalado e disponivel pelo launcher `py -3.11`.
- Node.js LTS e opcional antes da recriacao: o script tenta instalar npm
  automaticamente (winget ou pacote portatil em `FERRAMENTAS\runtime`).
- Acesso a internet para baixar repositorios, dependencias Python/npm e, se
  necessario, o runtime Node.
- Acesso de rede ao Azure DevOps e ao repositorio configurado.
- Um PAT do Azure DevOps com permissao para ler o repositorio `nape-api`.
- Credenciais Azure validas para os recursos usados pelo NAPE e pelo Key Vault.
- Acesso aos bancos e servicos usados pelas tarefas que serao executadas.

Nao e necessario commitar as pastas geradas dentro de `VERSOES`.

## 1. Preparar as credenciais

Na raiz do repositorio, criar ou conferir o arquivo local `.env`. Ele deve
conter estas variaveis, preenchidas com credenciais proprias:

```dotenv
AZURE_TENANT_ID=<tenant-id>
AZURE_CLIENT_ID=<client-id>
AZURE_CLIENT_SECRET=<client-secret>
NAPE_AZDO_PAT=<pat-do-azure-devops>
```

Para compatibilidade, o nome `azure_git_credential` tambem e aceito no lugar de
`NAPE_AZDO_PAT`. Se o `.env` usar esse nome, nao defina ambos com valores
diferentes. Variaveis ja definidas no processo, no usuario ou na maquina tem
precedencia sobre o arquivo.

O `.env` e secreto, local e ignorado pelo Git. Nunca o adicione ao commit, nao
cole seus valores em logs e nao compartilhe uma copia preenchida. Os valores
sao carregados apenas nos processos de recriacao e execucao; nao sao gravados
nas variaveis permanentes do Windows pelo procedimento.

## 2. Executar a recriacao

Abra PowerShell ou Prompt de Comando, va para a raiz do repositorio e rode:

```bat
recriar_ambiente_nape_local.bat
```

O script consulta a branch configurada em `nape_local.config.json`, baixa a
versao remota do `nape-api` e:

1. cria `VERSOES\<data>_<commit>\base\nape-api` como copia limpa;
2. cria `VERSOES\<data>_<commit>\ajustado\nape-api`;
3. instala ali os scripts e a configuracao local a partir de
   `RECRIACAO\MODELO_LOCAL\nape-api-overlay`;
4. cria ou repara a virtualenv com Python 3.11 e instala os requisitos;
5. valida a Central Operacional, aplica suas migracoes e prepara seus
   requisitos;
6. localiza ou instala Node.js/npm e instala as dependencias do frontend React
   em `PAINEL_LOCAL\frontend` quando o Vite ainda nao estiver presente;
7. tenta preparar a integracao do AVIPE Painel, se o caminho estiver
   configurado para esta maquina;
8. atualiza `ATIVOS\VERSAO_ATIVA.txt` e `ATIVOS\CAMINHOS_UTEIS.md`.

Virtualenvs ja existentes sao testadas. Se o Python nelas estiver ausente,
quebrado, nao for Python 3.11 ou o `pyvenv.cfg` apontar para outro usuario,
o recriador tenta repara-las usando o `py -3.11` disponivel na maquina.

O processo nao inicia automaticamente workers do NAPE. Depois de revisar a
configuracao local, inicie-os pelo atalho descrito abaixo.

## 3. Conferir a versao preparada

Confira o caminho escrito em `ATIVOS\VERSAO_ATIVA.txt`. Ele deve apontar para a
pasta `ajustado\nape-api` dentro desta copia local do repositorio, e nao para o
perfil de usuario de outra maquina.

Dentro desse caminho, confirme que existem:

- `iniciar_nape_local.bat` e `iniciar_nape_local.ps1`;
- `parar_nape_local.bat` e `parar_nape_local.ps1`;
- `reiniciar_nape_local.bat`;
- `status_nape_local.bat` e `status_nape_local.ps1`;
- `lib_nape_local_env.ps1`;
- `config.ini`, `requirements.txt` e `.venv\Scripts\python.exe`.

O `config.ini` e local para aquela maquina e deve ser conferido antes de
executar consultas. O arquivo gerado a partir do exemplo nao fornece, por si
so, credenciais funcionais para os sistemas consultados. Confirme banco, Key
Vault, certificados, endpoints, usuarios e senhas de acordo com os requisitos
de acesso autorizados para o ambiente.

## 4. Iniciar e validar o NAPE

Depois de conferir o `config.ini`, execute na pasta `ajustado\nape-api`:

```bat
iniciar_nape_local.bat
```

O iniciador carrega as credenciais Azure e Git do `.env` na raiz, inicia os
workers e o painel web, e verifica a disponibilidade do servico. Confirme:

- `http://127.0.0.1:5000/health`
- o estado do painel e dos workers com `status_nape_local.bat`
- os logs em `consultas\data\avipe.log`

Use `parar_nape_local.bat` para encerrar e `reiniciar_nape_local.bat` para
reiniciar. O inicio dos workers pode executar rotinas de consulta: valide o
`config.ini` e os sites habilitados antes de inicia-los.

## 5. Iniciar e validar a Central Operacional

Na raiz do repositorio, execute:

```bat
abrir_central_nape_react.bat
```

Valide a interface em `http://127.0.0.1:5173/` e a API Django em
`http://127.0.0.1:8787/api/ping/`. A Central usa as credenciais do `.env` para
seu proprio contexto Azure e para a credencial Git configurada.

Se a abertura falhar:

- `PAINEL_LOCAL\central_react_launcher.log` — resumo do launcher
- `PAINEL_LOCAL\central_react_backend_runtime.log` — Django
- `PAINEL_LOCAL\central_react_frontend_runtime.log` — Vite/npm

Mensagem pedindo recriacao da virtualenv Python indica que `recriar_ambiente_nape_local.bat`
precisa ser executado nesta maquina (venv copiada de outro ambiente).

## Integracao opcional com AVIPE Painel

O AVIPE Painel tem instalacao, `config.ini`, conexoes e credenciais proprias;
preparar o NAPE nao significa que o painel ou seus bancos estejam configurados.
O recriador pula essa parte se `avipe_root_dir` apontar para o perfil de outro
usuario do Windows, para evitar criar arquivos no local errado. Ele informa
isso sem invalidar a preparacao do NAPE e da Central.

Para habilitar a integracao, ajuste `avipe_root_dir` em
`nape_local.config.json` para uma pasta apropriada nesta maquina, obtenha ou
prepare o repositorio do painel nesse local e configure seu `config.ini` e
credenciais conforme o guia proprio do AVIPE Painel. Depois, rode novamente o
recriador e valide `http://127.0.0.1:8000/health/`.

## Diagnostico de falhas

- **O caminho ativo aponta para uma pasta inexistente:** execute novamente o
  recriador a partir da raiz; ele baixa e prepara a versao antes de atualizar
  o apontamento.
- **Python ou virtualenv nao inicia:** confirme `py -3.11 --version` e rode o
  recriador novamente para reparar a virtualenv.
- **npm.cmd nao encontrado / frontend nao sobe:** rode o recriador (instala Node
  via winget ou `FERRAMENTAS\runtime`) ou instale manualmente o Node.js LTS.
- **Erro de npm so em `C:\Program Files\nodejs`:** normal em instalacoes WinGet;
  os scripts nao dependem mais desse caminho fixo.
- **Falha ao acessar o Azure DevOps:** confirme conectividade, a branch e a
  URL em `nape_local.config.json`, e se o PAT no `.env` tem acesso de leitura.
- **Credenciais Azure ausentes:** confira os nomes das variaveis no `.env`;
  nao compartilhe nem registre os valores.
- **NAPE inicia mas nao consulta os sistemas:** valide o `config.ini`, o acesso
  a bancos/Key Vault e os certificados antes de repetir a operacao.
- **AVIPE Painel foi pulado:** atualize `avipe_root_dir` para um caminho desta
  maquina e siga a secao de integracao opcional.

Mais contexto esta em `GUIA_RECRIACAO_RAPIDA.md` e
`CHECKLIST_RECRIACAO_NOVA_MAQUINA.md`.
