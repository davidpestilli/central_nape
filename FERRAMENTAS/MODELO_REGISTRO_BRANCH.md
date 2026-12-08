# Modelo de Registro de Branch por Versao

Use este modelo quando uma versao gerar uma branch propria.

## Campos minimos

- versao de origem:
- tipo da origem: `base` ou `ajustado`
- decisao aprovada: `criar branch` ou `manter apenas ajustado`
- motivo:
- branch de origem remota:
- commit base completo:
- branch local criada:
- tipo da branch: `infra_local`, `feature`, `hotfix`, `homolog`, `experimento`
- promovido do ajustado: `sim` ou `nao`
- o que ficou fora da branch:
- validacao executada:
- pull request(s) criado(s): destino (`main` / `dev`), URL, numero
- titulo do PR:
- data do registro:

## Regra de preenchimento

O campo `tipo da origem` deve ficar como `base` sempre que a branch tiver sido criada corretamente a partir do commit limpo da versao.

Se houve comparacao com a `ajustado` para reaplicar mudancas, isso deve aparecer apenas em `promovido do ajustado`, e nao como origem da branch.

O campo `motivo` deve ser coerente com o corpo da mensagem do commit publicado no Azure DevOps. A central monta o commit com assunto `tipo: nome-curto` e corpo igual ao motivo informado no planejamento (atualizado na hora de criar o commit, se voce revisar o texto).

**Workspace vs commit:** sincronizar do `ajustado` altera o disco do workspace da branch; isso **nao** altera o historico Git ate **Criar commit** e **Push**. Exclusoes na raiz (status `D` no diff) so entram no remoto se forem incluidas na selecao e commitadas — o explorador de arquivos local pode estar limpo enquanto o Azure DevOps ainda lista os arquivos antigos.

O **titulo e a descricao do pull request** sao independentes do motivo do planejamento: preencha na etapa 6 da aba Branching (ou registre aqui o texto que foi enviado). Quando pedirem publicacao em `main` e `dev`, anote dois PRs ou indique ambos os destinos.

## Exemplo

- versao de origem: `2026-08-26_e25e62c`
- tipo da origem: `base`
- decisao aprovada: `criar branch`
- motivo: `correcao funcional do fluxo OTP com reaproveitamento futuro`
- branch de origem remota: `main`
- commit base completo: `e25e62c606abc9e4c3ca6be8ae5b530ea08675f7`
- branch local criada: `feature/otp-ajuste-local`
- tipo da branch: `feature`
- promovido do ajustado: `sim`
- o que ficou fora da branch: `scripts locais, caminhos e configuracao de maquina`
- validacao executada: `subida local, health ok, worker ok, otp aguardando`
- data do registro: `2026-08-26`
