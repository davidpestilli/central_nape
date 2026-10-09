# Checklist de Nova Versao do NAPE

Use este checklist sempre que chegar uma nova versao do `nape-api`.

## 1. Identificacao

- [ ] Registrar a data de recebimento
- [ ] Registrar branch
- [ ] Registrar commit completo
- [ ] Registrar mensagem do ultimo commit
- [ ] Definir o identificador local no formato `AAAA-MM-DD_<commit-curto>`

## 2. Estrutura

- [ ] Criar a pasta da versao em `VERSOES`
- [ ] Criar subpastas `base` e `ajustado`
- [ ] Salvar a copia limpa em `base`
- [ ] Duplicar a versao para `ajustado`

## 3. Comparacao com a versao anterior

- [ ] Verificar se scripts locais ainda existem na versao nova
- [ ] Verificar se o `README.md` mudou
- [ ] Verificar se `config.ini.example` ou `config.hml.ini` mudaram
- [ ] Verificar se o fluxo de OTP mudou
- [ ] Verificar se o acesso a banco mudou
- [ ] Verificar se o uso de Azure Key Vault mudou

## 4. Infraestrutura local a reavaliar

- [ ] `iniciar_nape_local.bat`
- [ ] `iniciar_nape_local.ps1`
- [ ] `parar_nape_local.bat`
- [ ] `parar_nape_local.ps1`
- [ ] `reiniciar_nape_local.bat`
- [ ] `status_nape_local.bat`
- [ ] `status_nape_local.ps1`
- [ ] confirmar qual arquivo de configuracao da `base` sera usado no primeiro inicio
- [ ] documentacao operacional criada localmente

## 5. Testes minimos

- [ ] ambiente sobe com um comando usando configuracao que veio da `base`
- [ ] painel abre no navegador
- [ ] `/health` responde `ok`
- [ ] `/api/worker/status` responde
- [ ] `/api/otp/status` responde
- [ ] worker entra em execucao
- [ ] OTP fica aguardando pelo painel, se aplicavel

## 6. Registro obrigatorio

- [ ] criar `VERSAO.md` da nova versao
- [ ] atualizar `MEMORIA_GERAL.md`
- [ ] atualizar `ATIVOS\VERSAO_ATIVA.txt`, se essa passar a ser a principal
- [ ] anotar se a `ajustado` nasceu como espelho da `base`
- [ ] anotar se houve decisao de criar branch propria a partir desta versao
- [ ] registrar o nome da branch, se criada
- [ ] registrar se a branch nasceu do commit da `base`

## 7. Perguntas que devem ficar respondidas

- [ ] esta versao nova substituiu a anterior?
- [ ] houve regressao?
- [ ] os scripts locais continuaram validos sem alterar o conteudo funcional da `base`?
- [ ] o banco local continuou o mesmo?
- [ ] foi necessario recomecar algo do zero?
- [ ] as mudancas desta versao devem ficar so na `ajustado` ou precisam virar branch?

## 8. Regra para criacao de branch

Criar branch somente quando a mudanca deixar de ser apenas ajuste operacional local.

Criar branch quando houver pelo menos um destes casos:

- correcao funcional que pode continuar em futuras versoes
- evolucao negocial
- linha de homologacao propria
- necessidade de compartilhar o historico da mudanca
- necessidade de reenviar ou reaplicar a mudanca de forma rastreavel

Nao criar branch quando a mudanca for apenas:

- configuracao local
- script de inicializacao local
- apontamento de caminho
- credencial, segredo ou variavel de ambiente
- ajuste temporario de operacao sem valor de historico

Quando criar branch:

1. identificar o commit da `base` da versao
2. comparar `base` x `ajustado`
3. separar o que e infraestrutura local do que e mudanca funcional
4. criar a branch a partir do commit da `base`
5. aplicar na branch apenas o que deve virar historico permanente
6. registrar essa promocao no `VERSAO.md` e no `MEMORIA_GERAL.md`
