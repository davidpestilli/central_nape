# Espelho PRD → MySQL APP

Copia dados do MySQL de produção para um staging local e, com `apply --confirm`, para o MySQL APP. **O PRD só é lido.** A escrita só ocorre no APP configurado em `nape_local.config.json`.

## Conexão

O mesmo carregador de `FERRAMENTAS/aplicar_ddl_watcher_hml.py`:

```text
py -3 src/shared/load_avipe_db_config.py prd
py -3 src/shared/load_avipe_db_config.py app
```

Diretório: `C:\Users\dpestilli\projetos\avipe_painel_sync`.

- PRD: sessão `TRANSACTION READ ONLY`.
- APP na leitura do schema-check e das contagens: somente leitura.
- Escrita só se host, porta e database forem os de `local_mysql_avipe_*` em `nape_local.config.json` e o host não for o do PRD.

Precisa de VPN até o MySQL de produção e de `mysql-connector-python`.

## Comandos

Na raiz `NAPE_LOCAL`:

```text
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py status
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py schema-check
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py download --dry-run
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py download --run-id <uuid>
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py apply --run-id <uuid> --confirm
```

`apply` exige `--confirm`, recusa se o worker NAPE estiver com `worker.pid` ativo, gera `backups/app_pre_apply_<timestamp>.sql.gz` e só então apaga/carrega o escopo no APP.

O rollup **não** chama `scripts/watcher_rollup_backfill.py`. Esse script lê a senha `kv:` do `config.ini` da versão ativa e, nesta máquina, o MySQL recusou o login. O apply importa `watcher.rollups.executar_refresh_dia` da versão em `ATIVOS/VERSAO_ATIVA.txt` e usa a senha já resolvida do APP. Antes disso, recusa se `[mysql_avipe]` dessa versão apontar para o host do PRD. Se a versão ativa não tiver `executar_refresh_dia`, o preflight registra o erro e a carga segue; o estado fica `concluido_com_aviso`.

A grade da aba Espelho separa três números: total atual no PRD (`row_count_prd`), linhas do staging (`row_count_downloaded`) e `COUNT(*)` ao vivo no APP (`row_count_app`, módulo `counts.py`).

Exit do `schema-check`: `0` ok, `2` divergência, `1` falha de conexão ou permissão.

O relatório fica em `consultas/data/espelho_prd_app/reports/schema_diff_<timestamp>.json` (pasta no `.gitignore`).

Enquanto `manifest.json` não tiver `first_full_apply_at`, o download é carga completa. `--reconcile-days` só aceita `14`.

O catálogo do Atlas (`avipe_nape_*`) entra em todo download e é sempre copiado por inteiro, mesmo no diff. `avipe_atlas_admin` fica de fora. Para atualizar só o mapa territorial, sem a fila:

```text
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py download --somente-catalogo --run-id <uuid>
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py apply --run-id <uuid> --confirm
```

## Teste manual

1. VPN ativa.
2. `schema-check` com exit `0`. Aviso esperado: `avipe_pesquisa_registro_civil` só no APP.
3. `download --dry-run` lista contagens e não cria staging.
4. `download` grava `staging/<run_id>/<tabela>.jsonl.gz`. Não chama `INSERT` no PRD nem no APP.
5. `apply --run-id <uuid> --confirm` só depois do worker parado. Gera backup e grava no APP.

## Problemas comuns

- **Conexão recusada ou timeout no PRD:** a VPN não está no MySQL de produção. O schema-check sai com código `1` e não cria staging.
- **Exit 2:** o schema do APP divergiu. O relatório `schema_diff_*.json` lista o objeto. Aplique o DDL da versão ativa no APP e rode o schema-check de novo. Não baixe enquanto houver bloqueio.
- **Rollup com access denied no script da versão:** o `config.ini` com `kv:` pode não autenticar. O apply usa a credencial já resolvida do APP (`load_avipe_db_config.py app`) e recusa se o host for o do PRD.
- **Desfazer apply:** o arquivo `consultas/data/espelho_prd_app/backups/app_pre_apply_*.sql.gz` é um SQL só do escopo, gerado antes da troca. Restaure no APP. Não execute no PRD.

## Testes unitários

```text
py -3 -m unittest discover -s FERRAMENTAS/espelho_prd_mysql_app/tests -v
```
