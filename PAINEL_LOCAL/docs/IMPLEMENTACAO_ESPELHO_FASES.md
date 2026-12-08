# Implementação faseada — Espelho PRD → MySQL APP

**Documento de execução** (complementa o [plano de produto/arquitetura](./PLANO_ESPELHAMENTO_PRD_MYSQL_APP.md)).  
**Uso:** implementar **uma fase por sessão** (ou por PR), validar critério de saída antes de avançar.

**Decisões de produto:** primeira carga **full**; diff **14 dias** após `first_full_apply_at`; todas `avipe_pesquisa_*` do PRD; rollups **automáticos**; aba **「Espelho」**; **schema APP ≡ PRD** antes de qualquer download.

**Spike 2026-12-08** (APP `avipebd` e PRD `nape_core_db`, só leitura): colunas, ordem, tipos, nullable e chaves das tabelas do escopo **batem**. Única tabela a mais no APP: `avipe_pesquisa_registro_civil` (aviso, não entra no espelho e **não** é apagada). Views diferem só no `DEFINER` (`avipe` × `napadmin`). Volumes PRD na data do spike: fila endereço 34 623; telemetria 34 606; `avipe_log_execucao` 414 374; rollup 402 dias (`enderecos` desde 2025-11-18, `obitos` desde 2026-11-21).

---

## Visão das fases

```mermaid
flowchart LR
  F0[F0 Fundação]
  F1[F1 Schema gate]
  F2[F2 Download]
  F3[F3 Apply]
  F4[F4 Rollups]
  F5[F5 API]
  F6[F6 UI Espelho]
  F7[F7 Docs e testes]
  F0 --> F1 --> F2 --> F3 --> F4
  F4 --> F5 --> F6 --> F7
```

| Fase | Nome | Entrega principal | Depende de |
|------|------|-------------------|------------|
| **F0** | Fundação | Pacote, paths, inventário, guardrails | — |
| **F1** | Schema gate | `schema-check` bloqueante + relatório | F0 |
| **F2** | Download | Export PRD → staging (full / diff) | F1 |
| **F3** | Apply | Staging → APP + backup | F2 |
| **F4** | Rollups | Backfill automático pós-apply | F3 |
| **F5** | API Central | Endpoints + jobs assíncronos | F1–F4 (CLI estável) |
| **F6** | UI Espelho | Aba `?tab=espelho` | F5 |
| **F7** | Docs e testes | Guia, MEMORIA, testes | F6 |

---

## Especificação `schema-check`

### Objetos no escopo

Conjunto **dirigido pelo PRD** (referência canônica = produção).

| Grupo | Como montar a lista |
|-------|---------------------|
| **Fila** | `information_schema.tables` no PRD: `table_name LIKE 'avipe_pesquisa_%'` |
| **Logs** | Tabelas fixas; **incluir só se existirem no PRD:** `avipe_log_execucao`, `avipe_log_processo`, `avipe_log_parte`, `avipe_log_consulta`, `avipe_log_autenticacao` |
| **Watcher (dados)** | Tabelas fixas; **incluir só se existirem no PRD:** `avipe_watcher_telemetria_parte`, `avipe_watcher_preferido`, `avipe_watcher_dia_nao_util`, `avipe_watcher_rollup_dia` |
| **Watcher (leitura)** | Views; **incluir se existirem no PRD:** `avipe_watcher_linha`, `avipe_watcher_linha_obito` |

Tabela no PRD **ausente no APP** → divergência **bloqueante** (`missing_table_in_app`).

Tabela só no APP (extra local) → **aviso** (`extra_table_in_app`), **não bloqueia** na v1.

### Níveis de comparação

| Nível | ID | Obrigatório para download? | Quando implementar |
|-------|-----|----------------------------|--------------------|
| **Mínimo (gate v1)** | `schema_v1` | **Sim** — implementação **F1** | Primeira entrega |
| **Completo (gate v1.1)** | `schema_v1_1` | Não na v1; opt-in `--schema-strict` ou F1.1 | Após F6 ou se DBA pedir |

---

### Gate v1 — mínimo (bloqueante)

Implementar **todos** os itens abaixo. Exit code `0` só se zero divergências bloqueantes.

#### A. Presença de objetos

| Check | PRD | APP | Severidade |
|-------|-----|-----|------------|
| Tabela do escopo | existe | deve existir | **block** se faltar no APP |
| View do escopo | existe | deve existir | **block** se faltar no APP |
| Tabela extra | — | existe sem par no PRD | **warn** |

#### B. Colunas (por tabela do escopo)

Fonte: `information_schema.COLUMNS` nos dois lados (`TABLE_SCHEMA = DATABASE()`).

Comparar, por `COLUMN_NAME`:

| Campo | Regra de igualdade |
|-------|-------------------|
| Conjunto de nomes | Idêntico (mesmas colunas; mesma contagem) |
| `ORDINAL_POSITION` | Idêntico por coluna |
| `COLUMN_TYPE` | Igual após **normalização** (§ normalização) |
| `IS_NULLABLE` | Igual (`YES`/`NO`) |
| `COLUMN_KEY` | Igual para `PRI` e `UNI` (detecta PK e índices únicos por coluna) |

**Fora do v1 mínimo:** `COLUMN_DEFAULT`, `EXTRA` (`auto_increment`), `GENERATION_EXPRESSION`.

#### C. Chave primária (por tabela)

Fonte: `SHOW KEYS FROM t WHERE Key_name = 'PRIMARY'` ou `information_schema.STATISTICS`.

| Check | Severidade |
|-------|------------|
| Mesmo conjunto de colunas PK | **block** |
| Mesma ordem (`Seq_in_index`) | **block** |

#### D. Índices UNIQUE relevantes ao espelho

Não comparar todos os índices na v1. Comparar **apenas** UK declaradas em `tables.py` (por tabela), por exemplo:

| Tabela | UK a validar (confirmado no PRD em 2026-12-08) |
|--------|-----------------------------------------------------|
| `avipe_pesquisa_endereco` | PK `(id)` — não há UK de negócio |
| `avipe_pesquisa_obito` | PK `(id)` — não há UK de negócio |
| `avipe_log_execucao` | PK `(execucao_id)` — UUID, sem `id` numérico |
| `avipe_log_processo` | PK `(id)` e UK `(execucao_id, num_processo)` |
| `avipe_log_parte` | PK `(id)` e UK `(execucao_id, num_processo, documento)` |
| `avipe_log_autenticacao` | PK `(id)` |
| `avipe_log_consulta` | PK `(id)` — sem UK; índice em `log_parte_id` e `execucao_id` |
| `avipe_watcher_telemetria_parte` | PK `(pesquisa_endereco_id)` e UK `(pesquisa_chave)`; FK para `avipe_pesquisa_endereco(id)` |
| `avipe_watcher_preferido` | PK `(ambiente, nuprocesso)` |
| `avipe_watcher_dia_nao_util` | PK `(id)` — sem UK de intervalo |
| `avipe_watcher_rollup_dia` | PK `(ambiente, dia, fila)` |

Se UK documentada divergir (colunas ou ordem) → **block** (`unique_mismatch`).

#### E. Views

| Check | Método | Severidade |
|-------|--------|------------|
| Definição lógica | `SHOW CREATE VIEW` nos dois lados | **block** se diferente após normalização |

**Normalização de SQL de view** (obrigatória; sem isto o gate acusa falso positivo):

1. Remover comentários `--` e `/* */`.
2. Remover a cláusula `DEFINER=...` e `SQL SECURITY DEFINER|INVOKER` (no spike, a única diferença era `` `avipe`@`%` `` × `` `napadmin`@`%` ``).
3. Remover prefixo de database (`` `avipebd`. `` / `` `nape_core_db`. ``).
4. Colapsar espaços e quebras para um espaço.
5. Comparar o resultado em lowercase.

#### F. Fingerprint

Após sucesso, calcular `schema_fingerprint`:

```
SHA256( canonical_json( lista_objetos + colunas_v1 + pk + uk_documentadas + view_sql_normalizado ) )
```

Persistir em `manifest.json` e `ATIVOS/espelho_prd_app_state.json`. Na UI: aviso se fingerprint PRD atual ≠ último apply bem-sucedido.

#### G. Saída do comando

| Artefato | Conteúdo |
|----------|----------|
| `schema_diff_<timestamp>.json` | `{ "ok", "level": "schema_v1", "blocking": [], "warnings": [], "fingerprint_prd", "objects_in_scope": [] }` |
| stdout | Resumo humano + caminho do relatório |
| Exit code | `0` = ok; `2` = schema_mismatch; `1` = erro infra (conexão, permissão) |

Cada item em `blocking`:

```json
{
  "code": "column_type_mismatch",
  "object": "avipe_pesquisa_endereco",
  "column": "base",
  "prd": "varchar(8)",
  "app": "varchar(4)",
  "hint": "Aplicar DDL Watcher/sql da versão ativa no APP"
}
```

**Códigos sugeridos:** `missing_table_in_app`, `missing_view_in_app`, `extra_column_in_app`, `missing_column_in_app`, `column_type_mismatch`, `column_nullable_mismatch`, `column_order_mismatch`, `primary_key_mismatch`, `unique_mismatch`, `view_definition_mismatch`.

---

### Gate v1.1 — completo (opcional / fase posterior)

Ativar com `schema-check --level schema_v1_1` ou flag `--schema-strict`.

| Check adicional | Severidade |
|-----------------|------------|
| Todos os índices (`SHOW INDEX`) — nome, colunas, `NON_UNIQUE`, `INDEX_TYPE` | **block** em strict |
| `COLUMN_DEFAULT` após normalização (`NULL`, `CURRENT_TIMESTAMP`, literais) | **block** em strict |
| `ENGINE`, `TABLE_COLLATION` (`information_schema.TABLES`) | **warn** (block só se collation quebrar diff de strings) |
| FK formais (`REFERENCED_TABLE_NAME`) | **block** se existirem no escopo |

**Recomendação:** entregar **F1 só com v1**. Abrir **F1.1** se operação reportar falso positivo/negativo em tipos defaults.

---

### Normalização de `COLUMN_TYPE` (v1)

Aplicar antes de comparar PRD vs APP:

| Caso | Tratamento |
|------|------------|
| `int(11)` vs `int` | Equivalentes |
| `tinyint(1)` vs `tinyint(4)` | **Diff** (não equivalentes) |
| `varchar(N)` charset/collation no tipo | Remover sufixo `CHARACTER SET … COLLATE …` para comparar só `varchar(N)` |
| `datetime` vs `datetime(3)` vs `datetime(6)` | **Diff** (precisão importa para juntada) |
| `json` | Igualdade literal |
| `unsigned` | Deve bater (`int unsigned` ≠ `int`) |

Documentar exceções descobertas em `FERRAMENTAS/espelho_prd_mysql_app/schema.py` + testes unitários com strings fixas.

---

### Quando rodar o gate

| Momento | Nível | Ação se falhar |
|---------|-------|----------------|
| Início de `cli.py download` | v1 | Abortar; não criar staging |
| Início de `cli.py apply` | v1 | Abortar; não alterar APP |
| `cli.py validate` / botão Validar na UI | v1 | Só relatório |
| Pós-deploy DDL no PRD (fingerprint mudou) | v1 | UI avisa; próximo download bloqueado até APP alinhado |

---

## Regras de dados fechadas no spike

### Fases do state (`phase`)

Uma lista só, em `espelho_prd_app_state.json`:

`ocioso` · `checando_schema` · `bloqueado_schema` · `baixando` · `pronto_para_aplicar` · `aplicando` · `gerando_rollups` · `concluido` · `concluido_com_aviso` · `erro`

### O que copiar e como aplicar

| Grupo | Diff (depois do full) | Apply |
|-------|------------------------|-------|
| Filas `avipe_pesquisa_*` | `id > max_id` **ou** `data_insercao` / `data_processamento` / `STR_TO_DATE(data_inclusao_localizador, '%d/%m/%Y %H:%i:%s')` dentro de 14 dias. O texto de inclusão no PRD está em `dd/mm/aaaa HH:MM:SS` (19 caracteres). Essas datas são hora local do servidor, não UTC. | Full: esvaziar e carregar. Diff: `INSERT ... ON DUPLICATE KEY UPDATE` pela PK, sem truncate. |
| `avipe_log_execucao` | Sem `id` numérico. Marca d’água = `MAX(iniciada_em)`. Incluir `iniciada_em` na janela de 14 dias **em UTC** (os `DATETIME(6)` da trilha são UTC). | Idem fila, pela PK `execucao_id`. |
| `avipe_log_processo`, `avipe_log_parte`, `avipe_log_consulta`, `avipe_log_autenticacao` | `id > max_id` **ou** data da linha na janela UTC (`iniciado_em` / `juntado_em` / `ocorrido_em`) **ou** `execucao_id` de uma execução baixada **ou**, no processo, o par (`base`, `num_processo`) de uma fila baixada (`nuprocesso` na fila = `num_processo` no log) **ou**, na consulta, `log_parte_id` de uma parte baixada. | Idem, pela PK. |
| `avipe_watcher_telemetria_parte` | `atualizado_em` na janela local **ou** `pesquisa_endereco_id` de endereço baixado. | Depois da fila endereço (há FK). `origem_ambiente` **permanece** `prd`: a UI não filtra essa coluna; ela registra a origem da ingestão. |
| `avipe_watcher_preferido`, `avipe_watcher_dia_nao_util` | Sempre a fatia inteira `ambiente='prd'` (531 e 5 linhas no spike). | Apagar no APP só `ambiente='app'` e inserir com `ambiente='app'`. |
| `avipe_watcher_rollup_dia` | Não há diff por linha. O backfill reescreve os dias. | Importar com `ambiente='app'` (PK já é `ambiente, dia, fila`) e em seguida rodar o backfill. |

Ordem de carga: execução → processo → parte → consulta → autenticação → filas → telemetria → preferido → dia não útil → rollup. Limpeza do full na ordem inversa, com `FOREIGN_KEY_CHECKS=0` só na sessão do apply.

`avipe_log_consulta` entra no escopo (decisão de 2026-12-08; 68 298 linhas no PRD no spike). Não há FK formal; a ligação é `log_parte_id` → `avipe_log_parte.id`.

### Janela de 14 dias

`America/Sao_Paulo`. Para colunas UTC da trilha, converter o início da janela para UTC antes do `WHERE`. Flag CLI `--reconcile-days 14`, sem outro valor na UI.

---

## Fase F0 — Fundação

### Objetivo

Esqueleto do pacote, inventário de tabelas, paths, lock, guardrail de escrita, `.gitignore`.

### Tarefas

- [x] Criar `FERRAMENTAS/espelho_prd_mysql_app/` (`__init__.py`, `README.md` stub).
- [x] `config.py`: carregar PRD/APP via `load_avipe_db_config.py` (mesmo padrão `aplicar_ddl_watcher_hml.py`).
- [x] `tables.py`: ordem de truncate/carga, PK, UK documentadas, colunas de data para janela 14d por tabela, lista fixa logs/watcher.
- [x] `lock.py`: `ATIVOS/espelho_prd_app.lock`.
- [x] Guardrail: `assert_write_target_is_app` só aceita host + porta + database iguais a `local_mysql_avipe_*` de `nape_local.config.json`, e recusa se o host for o do PRD devolvido por `load_avipe_db_config.py prd`.
- [x] Atualizar `.gitignore`: `/consultas/data/espelho_prd_app/`.
- [x] Esquema JSON de `ATIVOS/espelho_prd_app_state.json` e `manifest.json` (version `1`).
- [x] **Spike read-only (2026-12-08):** filas no PRD = `avipe_pesquisa_endereco`, `avipe_pesquisa_obito`. UK reais na tabela da seção D. `avipe_pesquisa_registro_civil` existe só no APP.

### Critério de saída

- `py -3 .../cli.py` existe com subcomando `status` retornando paths e versão do pacote.
- Documentação de conexão no README.

### Arquivos

`FERRAMENTAS/espelho_prd_mysql_app/*`, `NAPE_LOCAL/.gitignore`

---

## Fase F1 — Schema gate (v1 mínimo)

### Objetivo

`schema-check` bloqueante com relatório JSON e fingerprint.

### Tarefas

- [x] `schema.py`: descoberta de escopo (PRD), comparações A–F do gate v1.
- [x] `cli.py schema-check [--level schema_v1] [--json-out path]`.
- [x] Integrar em stub `download`/`apply`: chamar schema-check e sair se falhar.
- [x] Testes unitários: normalização `COLUMN_TYPE`; diff sintético (dicts mock, sem MySQL).
- [x] Teste de integração manual documentado no README (VPN + PRD + APP).

### Critério de saída

- Com APP desalinhado: exit `2` + `schema_diff_*.json` com `blocking` preenchido.
- Com APP alinhado (após DDL): exit `0` + fingerprint gravado.
- UI ainda **não** necessária.

### Arquivos

`schema.py`, `cli.py`, `tests/test_schema.py` (ou pasta de testes ao lado do pacote)

---

## Fase F2 — Download (export PRD → staging)

### Objetivo

Fase 1 do fluxo operacional: baixar dados sem tocar no APP.

### Pré-requisitos

F1 concluída (`schema-check` ok).

### Tarefas

- [x] `manifest.py`: `first_full_apply_at`, watermarks por tabela, fingerprint.
- [x] `export.py`: modo **full** se sem `first_full_apply_at`; senão `max_id` + janela **14 dias** (fuso SP).
- [x] Exportar **todas** tabelas do escopo (fila dinâmica + logs + watcher).
- [x] Staging: `consultas/data/espelho_prd_app/staging/<run_id>/<table>.jsonl.gz` (um objeto JSON por linha, datas em ISO-8601). Sem CSV.
- [x] Metadados do run: `staging/<run_id>/meta.json` (contagens, processos distintos por fila).
- [x] `cli.py download --run-id <uuid> [--full] [--dry-run]`.
- [x] Atualizar `espelho_prd_app_state.json` (`phase=baixando` → `pronto_para_aplicar`).
- [x] Log em `consultas/data/espelho_prd_app/logs/download_<run_id>.log`.

### Critério de saída

- Primeiro download: todas as tabelas do escopo no staging; `meta.json` com totais.
- Segundo download (após apply simulado ou teste): volume menor + reconciliação 14d documentada no log.
- PRD **somente leitura** (auditoria de queries).

### Dependências de dados

- Colunas de data para janela definidas em `tables.py` (ex.: fila `data_inclusao_localizador`, logs por `id` + join processo).

---

## Fase F3 — Apply (staging → APP)

### Objetivo

Fase 2: substituir dados do escopo no APP com backup prévio.

### Pré-requisitos

F2 com staging válido; **worker parado** (checagem manual na CLI v1; API na F5).

### Tarefas

- [x] `import_app.py`: backup `app_pre_apply_*.sql.gz` (escopo só).
- [x] Truncate/delete na ordem inversa de `tables.py`.
- [x] Carga com **IDs preservados** do PRD; remapear `ambiente` → `app` onde aplicável.
- [x] Validação pós-carga: contagens, órfãos `telemetria_parte`, amostra de PK.
- [x] `cli.py apply --run-id <uuid> --confirm`.
- [x] Atualizar manifest: `first_full_apply_at` (se full), watermarks, `last_apply_at`.
- [x] State: `phase=aplicando` → `gerando_rollups` (F4).

### Critério de saída

- APP reflete contagens do staging; queries no `avipe_pesquisa_*` batem com `meta.json`.
- Backup gerado antes de mutação.
- Tentativa de apply com schema mismatch falha sem alterar APP.

---

## Fase F4 — Rollups automáticos

### Objetivo

Após import OK, backfill Watcher no APP sem intervenção manual.

### Tarefas

- [x] `rollups.py`: subprocess do script da versão em `ATIVOS/VERSAO_ATIVA.txt` (`CAMINHO`), cwd = raiz do `nape-api`:
  `py -3 scripts/watcher_rollup_backfill.py --ambiente=app --desde=YYYY-MM-DD --ate=YYYY-MM-DD`
  Não usar `rollup_backfill_app_m9.py` (hardcoda a união com 365 dias já em cache).
- [x] Intervalo: `ate` = ontem em `America/Sao_Paulo` (o script ignora o dia corrente). Full: `desde` = `MIN(dia)` do rollup importado nesse run. Diff: `desde` = o menor entre (hoje−14 dias) e os dias civis tocados pela fila importada (`data_insercao`, `data_processamento` e `data_inclusao_localizador`).
- [x] Encadear no fim de `cli.py apply` (mesmo log).
- [x] Estados: `concluido` vs `concluido_com_aviso` se rollups falharem.
- [x] Documentar comando exato descoberto no spike (caminho do script, `--ambiente=app`). O `[mysql_avipe]` da versão ativa é o APP local; o pacote recusa se o host for o do PRD.

### Critério de saída

- Após apply, `avipe_watcher_rollup_dia` com `ambiente=app` atualizado no período esperado.
- Watcher local Home/Pesquisa não vazios por rollup ausente (smoke manual).

---

## Fase F5 — API Django (Central)

### Objetivo

Expor estado e disparar CLI em background.

### Tarefas

- [x] `painel/espelho_prd_services.py`: leitura state/manifest, tail de log, spawn CLI detached.
- [x] Rotas: `GET /api/espelho/estado/`, `GET /api/espelho/log/`, `POST /api/espelho/validar/`, `POST /api/espelho/baixar/`, `POST /api/espelho/aplicar/`.
- [x] `urls.py` + wiring.
- [x] Pré-check apply: worker parado (`get_worker_status` / health existente).
- [x] Testes `painel/tests.py`: mock subprocess, state transitions, schema mismatch payload.

### Critério de saída

- `curl`/fetch estado retorna JSON alinhado ao `types.ts` (preparar contrato na F6).
- Download/apply longos não estouram timeout HTTP (job em background).

### Nota de naming

Rotas `/api/espelho/` (aba **Espelho**), não `espelho-prd`.

---

## Fase F6 — UI aba 「Espelho」

### Objetivo

Controle e visibilidade no padrão visual da Central.

### Tarefas

- [x] `constants/tabs.ts`: `espelho` / label `Espelho`.
- [x] `EspelhoTab.tsx`: status, pré-requisitos, grade PRD/staging/APP, schema diff expansível, botões fase 1/2, log polling.
- [x] `types.ts`: `EspelhoState`, `SchemaDiffItem`, `EspelhoTableStats` (estes nomes; sem prefixo `Prd`).
- [x] `api.ts`: fetch estado, baixar, aplicar, log, validar.
- [x] `App.tsx`: render condicional; modal confirmação apply (LGPD + resumo modos).
- [x] Indicadores: primeira carga vs diff 14d; fingerprint desatualizado.

### Critério de saída

- Operador consegue validar schema, baixar, aplicar e ler log só pela aba.
- Layout consistente com `ConfigTab` / `RotinaTab` (sections `rounded-xl border border-line bg-panel`).

---

## Fase F7 — Documentação e testes finais

### Objetivo

Operação sustentável e regressão mínima.

### Tarefas

- [x] `GUIA_OPERACAO_DIARIA.md`: seção Espelho (schema → full → diffs).
- [x] `MEMORIA_GERAL.md`: entrada datada da entrega.
- [x] README do pacote FERRAMENTAS completo (troubleshooting VPN, DDL, rollback backup).
- [x] Checklist smoke: [x] schema [x] full [ ] watcher pesquisa [x] rollups.
- [ ] (Opcional) **F1.1** gate `schema_v1_1` se necessário.

### Critério de saída

- Novo operador segue o guia sem ler o código.

---

## Ordem de PRs sugerida

| PR | Fases | Título sugerido |
|----|-------|-----------------|
| 1 | F0 + F1 | `feat(espelho): fundação e schema-check v1` |
| 2 | F2 | `feat(espelho): download PRD staging full/diff` |
| 3 | F3 + F4 | `feat(espelho): apply APP e rollups automáticos` |
| 4 | F5 + F6 | `feat(espelho): API Central e aba Espelho` |
| 5 | F7 | `docs(espelho): guia operacional e testes` |

---

## Checklist rápido por sessão de implementação

Copiar no início de cada sessão:

```text
[ ] Ler fase atual neste documento
[ ] Critério de saída da fase anterior atendido
[ ] VPN/credenciais PRD disponíveis (se teste integração)
[ ] Versão ativa nape-api anotada (rollups F4)
[ ] Ao fechar: atualizar checkboxes da fase neste arquivo ou no PR
```

---

## Referências cruzadas

| Documento | Conteúdo |
|-----------|----------|
| [PLANO_ESPELHAMENTO_PRD_MYSQL_APP.md](./PLANO_ESPELHAMENTO_PRD_MYSQL_APP.md) | Objetivo, inventário, fluxos, riscos, aceite |
| `watcher_migration/MODELO_COMPOSICIONAL_AVIPEDB.md` | Modelo de dados |
| `FERRAMENTAS/aplicar_ddl_watcher_hml.py` | Aplicar DDL APP após schema diff |

---

## Histórico

| Data | Alteração |
|------|-----------|
| 2025-12-08 | Documento faseado criado; gate schema v1 vs v1.1 especificado |
| 2026-12-08 | Spike PRD×APP: UK, janela de diff, formato JSONL, rollup, `DEFINER` das views, enum de fase |
| 2026-12-08 | F0 e F1 implementados; schema-check ao vivo ok (aviso só `avipe_pesquisa_registro_civil`) |
| 2026-12-08 | F3 e F4 no código: apply com backup no APP e rollup só se `[mysql_avipe]` for o APP |
| 2026-12-08 | Revisão: diff por subquery (filas antes dos logs), `counts.py` com COUNT ao vivo, rollup in-process com preflight, aba com PRD/staging/APP, recarga `--full` e atalhos |

## Correções da revisão (2026-12-08)

- O diff de `avipe_log_processo` inclui `(base, num_processo)` como subquery da fila no PRD. A ordem de **export** põe as filas antes dos logs. A ordem de **carga** no APP continua logs → filas → telemetria.
- `counts.py` grava `row_count_prd`, `row_count_downloaded` e `row_count_app`. A coluna APP da aba não repete o staging.
- O rollup usa `watcher.rollups.executar_refresh_dia` da versão ativa, com a senha já resolvida do APP. O subprocesso `watcher_rollup_backfill.py` não é chamado: o `kv:` do `config.ini` foi recusado pelo MySQL. O preflight falha com mensagem clara se a função não existir. Se `[mysql_avipe]` da versão apontar para o host do PRD, o rollup é recusado.
- A aba tem chips de conexão PRD/APP (consulta sob demanda, fora do polling), **Atualizar painel**, **Recarga completa** (`download --full`), e atalhos para Rotina, Monitoramento e Watcher local.
- Smoke da Pesquisa do Watcher continua sem verificação visual. O gate `schema_v1_1` continua opcional e não implementado.
- Dry-run do diff (08/12/2026, sem gravar arquivos): endereços 5 356, execuções 107 245, processos 11 607. O WHERE de `avipe_log_processo` contém a subquery `(base, num_processo)`.

---