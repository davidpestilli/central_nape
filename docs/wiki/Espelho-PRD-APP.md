# Espelho PRD → APP

Pipeline para copiar dados do **MySQL de produção (PRD)** para o **MySQL APP local**, com staging, manifest, validação de schema e UI na aba **Espelho** (`?tab=espelho`).

## Objetivo

Testar **NAPE + Watcher** com dados próximos de produção (`[watcher] ambiente=app`) sem deploy na Azure a cada experimento.

## Decisões de produto (resumo)

| Decisão | Regra |
|---------|--------|
| Primeira carga | Sempre **completa** |
| Depois | Diff incremental, janela de **14 dias** |
| Modos | Todos os `avipe_pesquisa_*` descobertos no PRD |
| Schema | **Gate obrigatório**: APP e PRD devem coincidir no escopo; se divergir, **parar** e corrigir DDL no APP |
| Rollups | Backfill automático ao final do apply (pode ficar `concluido_com_aviso`) |
| PRD | **Somente leitura** — escrita só no APP local configurado |

Plano completo: [`PLANO_ESPELHAMENTO_PRD_MYSQL_APP.md`](https://github.com/davidpestilli/central_nape/blob/main/PAINEL_LOCAL/docs/PLANO_ESPELHAMENTO_PRD_MYSQL_APP.md).

## Pré-requisitos operacionais

- VPN até MySQL PRD
- Credenciais via `avipe_painel_sync` (`load_avipe_db_config.py`)
- Worker **parado** antes de **Aplicar**
- `nape_local.config.json` com host/database APP corretos

## Fluxo na central

1. **Validar schema** — exit `0` ok, `2` divergência, `1` conexão
2. **Baixar do PRD** — gera staging em `consultas/data/espelho_prd_app/` (gitignored)
3. **Aplicar no APP** — exige confirmação; backup `backups/app_pre_apply_*.sql.gz` antes da troca
4. Conferir Watcher (Pesquisa / Home)

Aviso esperado: `avipe_pesquisa_registro_civil` pode não entrar no espelho.

## CLI (`FERRAMENTAS/espelho_prd_mysql_app`)

Na raiz do repositório:

```text
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py status
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py schema-check
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py download --dry-run
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py download --run-id <uuid>
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py apply --run-id <uuid> --confirm
```

`apply` recusa com `worker.pid` ativo; rollups usam `executar_refresh_dia` da **versão ativa** (`VERSAO_ATIVA.txt`), não script legado com `kv:` não resolvido.

README técnico: [`FERRAMENTAS/espelho_prd_mysql_app/README.md`](https://github.com/davidpestilli/central_nape/blob/main/FERRAMENTAS/espelho_prd_mysql_app/README.md).

## UI — três contagens

A grade separa:

- total no PRD (`row_count_prd`)
- linhas no staging (`row_count_downloaded`)
- `COUNT(*)` ao vivo no APP (`row_count_app`)

## Reverter apply

Restaurar o `.sql.gz` do backup no MySQL APP (`local_mysql_avipe_*` no config). **Nunca** aplicar esse dump no PRD.

## Coleta APP e versão ativa

Com Coleta APP do AVIPE Sync ativa, `nape_metrica.log` vem da versão em `ATIVOS/VERSAO_ATIVA.txt` — alinhe versão antes de interpretar métricas na Pesquisa do Watcher.

## Fases de implementação

Detalhamento F0–F7: [`IMPLEMENTACAO_ESPELHO_FASES.md`](https://github.com/davidpestilli/central_nape/blob/main/PAINEL_LOCAL/docs/IMPLEMENTACAO_ESPELHO_FASES.md).