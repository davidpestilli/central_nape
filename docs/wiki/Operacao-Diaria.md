# Operação diária

Fluxo recomendado para cada dia de trabalho com o NAPE local. Espelha o [`GUIA_OPERACAO_DIARIA.md`](https://github.com/davidpestilli/central_nape/blob/main/GUIA_OPERACAO_DIARIA.md) em formato de wiki.

## Regra de ouro

**Primeiro verificar, depois decidir, e só então iniciar o trabalho do dia.**

## Sequência matinal

1. Abrir `abrir_central_nape_react.bat`
2. Conferir a **versão ativa** exibida na central
3. Verificar credenciais na aba **Configuração**:
   - PAT Git (push + criar PR)
   - `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`
4. Na aba **Rotina diária**, escolher o **canal** antes de executar:
   - `main` oficial (`official_branch` no config)
   - branch de trabalho (`work_branch`, ex.: `dev`)
5. Executar a rotina diária
6. Interpretar o cenário (tabela abaixo)
7. Iniciar ou reiniciar o sistema conforme a decisão
8. Acompanhar **Monitoramento**, **OTP** e **AVIPE Painel**

## Como a rotina decide

A rotina compara **três referências** ao mesmo tempo:

- branch **oficial** configurada
- branch de **trabalho** configurada
- **versão local ativa** (`ATIVOS/VERSAO_ATIVA.txt`)

Ela responde não só “há commit novo?”, mas também se o canal escolhido ainda faz sentido para o dia.

O canal segue em `nape_local.config.json` (campos `branch`, `official_branch`, `work_branch`).

## Cenários

### Cenário 1 — Sem versão nova

- Iniciar o sistema
- Acompanhar worker e OTP
- Trabalhar na versão atual

### Cenário 2 — Versão nova, sem migrar agora

- Manter versão ativa do dia
- Deixar nova pasta em `VERSOES/` para revisão
- Registrar decisão em `MEMORIA_GERAL.md` se relevante

### Cenário 3 — Versão nova, migrar

- Validar scripts e testes mínimos ([Checklist nova versão](https://github.com/davidpestilli/central_nape/wiki/Checklist-Nova-Versao))
- Ativar somente após `config.ini`, `.venv` e scripts de ciclo de vida OK
- Atualizar `VERSAO_ATIVA.txt`

### Cenário 4 — Mudança que vira linha de código

Pergunta filtro:

> *Essa mudança precisa continuar existindo como histórico de código, além desta máquina e desta versão?*

- **Não** → manter só no `ajustado`
- **Sim** → branch a partir do commit da `base` — ver [Branching](https://github.com/davidpestilli/central_nape/wiki/Branching-e-Pull-Requests)

## Credenciais em nova máquina

1. Login no Azure DevOps com a conta pessoal
2. Gerar PAT com escopo adequado (Code read/write + PR)
3. Colar na central ou no `.env`
4. Preencher três variáveis Azure
5. Salvar (persistência no perfil Windows via central)

Sem credenciais: rotina diária, espelho PRD e Key Vault ficam incompletos.

## Espelho PRD → APP (resumo)

Use a aba **Espelho** quando precisar dados de produção no MySQL APP local.

1. VPN e credenciais OK
2. **Validar schema** sem bloqueio
3. **Parar o worker** antes de aplicar
4. **Baixar do PRD** (primeira vez = carga completa; depois diff 14 dias)
5. **Aplicar no APP** com confirmação (backup `.sql.gz` automático)

Detalhes: [Espelho PRD → APP](https://github.com/davidpestilli/central_nape/wiki/Espelho-PRD-APP).

## AVIPE Painel

Caminho padrão (com `avipe_root_dir` = pasta `projetos` do usuário):

```text
<avipe_root_dir>\avipe_painel
```

Health: `http://127.0.0.1:8000/health/`

Se `avipe_root_dir` apontar para outro perfil Windows, ajuste antes de depender da integração.

## Atalhos

| Ação | Atalho |
|------|--------|
| Central React | `abrir_central_nape_react.bat` |
| Verificar remoto | `verificar_atualizar_nape_local.bat` |
| Recriar ambiente | `recriar_ambiente_nape_local.bat` |
| Legado Django | `PAINEL_LOCAL\Legado\abrir_central_nape_legado.bat` |