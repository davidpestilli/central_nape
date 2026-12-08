# Plano de implementação — Espelhamento PRD → MySQL APP (Central NAPE)

**Data:** 2025-12-08  
**Atualização:** 2025-12-08 — decisões de produto + gate de paridade de schema  
**Status:** planejamento (execução em sessão futura)  
**Escopo:** MySQL `avipebd` apenas (sem Supabase / Watcher legado).  
**Conteúdo:** fila + logs + extensão Watcher + rollups.

### Decisões fechadas (produto)

| # | Decisão |
|---|---------|
| 1 | **Primeira transferência sempre carga completa.** Só depois dela: diff incremental com **janela de reconciliação de 14 dias**. |
| 2 | **Todos os modos/filas presentes em PRD** entram no espelhamento (descoberta dinâmica de tabelas `avipe_pesquisa_*` no PRD, não apenas endereço). |
| 3 | **Backfill de rollups automático** ao final da fase 2 (apply), sem passo manual. |
| 4 | Nome da aba na Central: **「Espelho」** (`?tab=espelho`). |
| 5 | **Gate obrigatório de schema:** antes de **qualquer** download (agora e na operação futura), APP e PRD devem ter o **mesmo schema** no escopo do espelho; se divergir, **interromper** e exibir diferenças — corrigir DDL no APP (alinhar ao PRD) **antes** de baixar dados. |

---

## 1. Objetivo

Permitir testar localmente o **NAPE + Watcher Azure** (`nape-api` com `[watcher] ambiente=app`) com dados equivalentes aos de **produção**, sem depender de deploy na Azure para cada experimento.

A **Central Operacional** (`PAINEL_LOCAL`) ganhará uma aba dedicada com:

- visibilidade do que está no APP (contagens, marcas d’água, últimas operações);
- fluxo em **duas fases**: (1) baixar diff PRD→staging local; (2) aplicar no MySQL APP;
- rastreio e logs para auditoria operacional na máquina.

---

## 2. Contexto técnico (estado atual)

| Peça | Papel |
|------|--------|
| **MySQL APP** | Host em `nape_local.config.json` (`local_mysql_avipe_*`); seção `[mysql_avipe]` no `config.ini` ajustado da versão ativa. |
| **MySQL PRD** | `[mysql_avipe_prd]` no `avipe_painel/config.ini` + Key Vault (`load_avipe_db_config.py` em `avipe_painel_sync`). |
| **Ferramentas** | `FERRAMENTAS/aplicar_ddl_watcher_hml.py`, `consultar_rollup_watcher.py` — padrão de conexão por `--ambiente app\|prd`. |
| **Central** | Django `painel/services.py` + React (`App.tsx`, abas em `constants/tabs.ts`); ações via `POST /api/acao/` (`execute_named_action`). |
| **Modelo Watcher** | Fila canônica em `avipe_pesquisa_endereco`; extensão em `avipe_watcher_*`; leitura via VIEW `avipe_watcher_linha` (`watcher_migration/MODELO_COMPOSICIONAL_AVIPEDB.md`). |

**Lacuna:** não existe pipeline único PRD→APP com manifest, diff e UI. Este plano define esse pipeline.

**Execução faseada:** ver **[IMPLEMENTACAO_ESPELHO_FASES.md](./IMPLEMENTACAO_ESPELHO_FASES.md)** (F0–F7, PRs sugeridos, especificação completa do `schema-check` v1 / v1.1).

---

## 3. Inventário de tabelas (escopo fechado)

### 3.1 Fila (AVIPE)

| Tabela | Métricas na UI | Notas |
|--------|----------------|--------|
| `avipe_pesquisa_endereco` | linhas + `COUNT(DISTINCT nuprocesso)` | Núcleo Pesquisa/Lotes |
| `avipe_pesquisa_obito` | linhas + processos distintos | Modo óbitos |
| *Outras `avipe_pesquisa_*`* | idem | **Incluir automaticamente** toda tabela no PRD que case com `avipe_pesquisa_%` (qualquer modo futuro em produção) |

**Descoberta de modos:** na fase `schema-check` e no `download`, consultar PRD:

```sql
SELECT table_name FROM information_schema.tables
WHERE table_schema = DATABASE()
  AND table_name LIKE 'avipe_pesquisa_%'
ORDER BY table_name;
```

O conjunto resultante no PRD define o escopo de fila daquele run. O APP deve ter **as mesmas tabelas** (gate de schema); tabelas só no APP (ex.: experimento local) são aviso, mas tabelas no PRD ausentes no APP **bloqueiam** o download.

### 3.2 Logs (detalhe / juntada)

| Tabela | Métricas na UI | Notas |
|--------|----------------|--------|
| `avipe_log_execucao` | linhas | Pai de vários logs |
| `avipe_log_processo` | linhas + processos distintos | `juntado_em` para Watcher |
| `avipe_log_parte` | linhas | Detalhe por parte |
| `avipe_log_consulta` | linhas | Uma linha por chamada a fonte externa; liga em `log_parte_id` |
| `avipe_log_autenticacao` | linhas | Diagnóstico (volume menor) |

Ordem de **carga**: execucao → processo → parte → consulta → autenticacao → fila → extensão.  
Ordem de **limpeza no APP** (fase 2, se política for replace parcial): inversa, respeitando FKs lógicas.

### 3.3 Extensão Watcher

| Tabela | Métricas na UI | Notas |
|--------|----------------|--------|
| `avipe_watcher_telemetria_parte` | linhas | FK lógica `pesquisa_endereco_id` — **preservar IDs da fila** |
| `avipe_watcher_preferido` | linhas | Coluna `ambiente`: **remapear `prd` → `app`** na aplicação |
| `avipe_watcher_dia_nao_util` | linhas | Idem remapeamento de `ambiente` |

### 3.4 Rollups (cache)

| Tabela | Métricas na UI | Notas |
|--------|----------------|--------|
| `avipe_watcher_rollup_dia` | linhas (+ dias distintos) | Remapear `ambiente` `prd` → `app`; **backfill automático** após apply (ver §4.5) |

### 3.5 Fora do escopo (explícito)

- Supabase (`watcher_*`), coletor `avipe_painel_sync` para painel legado.
- Catálogo Atlas (`avipe_nape_*`) — ETL separado (`atlas_etl_supabase_mysql.py`).
- `avipe_metrica_*` (dashboard BI agregado).
- Views (`avipe_watcher_linha`, `avipe_watcher_linha_obito`) — **recriar por DDL**, não copiar dados.
- Tabelas operacionais não listadas (filas paralelas, OTP, etc.).

---

## 4. Estratégia de sincronização

### 4.0 Gate de paridade de schema (bloqueante — sempre primeiro)

**Regra:** nenhum byte de dado PRD é baixado enquanto o schema do escopo no **APP** não for **equivalente** ao do **PRD**.

**Especificação detalhada** (o que comparar no **v1 mínimo** vs **v1.1 completo**, normalização de tipos, códigos de erro, fingerprint): **[IMPLEMENTACAO_ESPELHO_FASES.md § Especificação schema-check](./IMPLEMENTACAO_ESPELHO_FASES.md#especificação-schema-check)**.

Resumo:

- Escopo **dirigido pelo PRD** (`avipe_pesquisa_%` + logs/watcher/views se existirem em PRD).
- **v1 (F1):** tabelas/views presentes, colunas (nome, ordem, tipo normalizado, nullable, `COLUMN_KEY`), PK, UK documentadas em `tables.py`, `SHOW CREATE VIEW` normalizado.
- Falha → `schema_mismatch`, relatório `schema_diff_*.json`, download abortado (exit `2`).
- Sucesso → `schema_fingerprint` no manifest; UI avisa se PRD evoluiu desde o último apply.

### 4.1 Modos de dados

| Modo | Quando | Comportamento |
|------|--------|----------------|
| **Full inicial** | **Obrigatório** na primeira execução (`manifest` sem `first_full_apply_at`) ou botão “Recarga completa” (confirmação) | Export PRD inteiro (por tabela do escopo) → staging; fase 2 substitui escopo no APP (truncate seletivo + carga). |
| **Diff incremental** | Somente **após** primeira carga completa aplicada com sucesso | `max_id` + **janela de reconciliação de 14 dias** (§4.2). |

### 4.2 Marca d’água (manifest)

Arquivo: `consultas/data/espelho_prd_app/manifest.json` (não versionado).

Por tabela, persistir:

```json
{
  "version": 1,
  "last_download_at": "ISO-8601",
  "last_apply_at": "ISO-8601",
  "prd_snapshot_at": "ISO-8601",
  "tables": {
    "avipe_pesquisa_endereco": {
      "max_id": 123456,
      "max_data_inclusao": "2026-12-08 10:00:00",
      "row_count_prd": 50000,
      "row_count_downloaded": 120,
      "distinct_nuprocesso_downloaded": 95
    }
  }
}
```

**Regras de diff (após primeira carga completa):** detalhe fechado no spike de 2026-12-08, em [IMPLEMENTACAO_ESPELHO_FASES.md § Regras de dados](./IMPLEMENTACAO_ESPELHO_FASES.md#regras-de-dados-fechadas-no-spike).

1. **Fila:** `id > max_id` **ou** `data_insercao` / `data_processamento` / `data_inclusao_localizador` (`dd/mm/aaaa HH:MM:SS`) nos últimos 14 dias, hora local.
2. **`avipe_log_execucao`:** sem `id`. Marca d’água `iniciada_em` (UTC).
3. **Demais logs do escopo** (processo, parte, consulta, autenticação): `id > max_id`, data UTC na janela, `execucao_id` tocado, processo da fila tocada (`num_processo` = `nuprocesso`) ou, na consulta, `log_parte_id` de parte baixada.
4. **Preferido e dia não útil:** substituir a fatia `ambiente='app'` inteira a cada run. **Telemetria:** pela fila baixada; `origem_ambiente` não é remapeado. **Rollup:** importar e recalcular pelo script de backfill, não por watermark.

Flag fixa na CLI: `--reconcile-days 14` (não expor outro valor na UI na v1).

Campo no manifest: `first_full_apply_at` — ausente ⇒ forçar `--full` no download.

### 4.3 Política de IDs e ambiente

- Carga no APP usa **`INSERT` com `id` do PRD** (ou `REPLACE`/`ON DUPLICATE KEY UPDATE` onde houver UK).
- Tabelas com coluna `ambiente`: gravar sempre **`app`** no destino, independentemente de terem vindo como `prd` no export.
- Não alterar **PRD** em nenhuma fase (conexões somente leitura; validar usuário MySQL).

### 4.4 Backup antes da fase 2

Antes de aplicar, gerar snapshot compactado do escopo atual no APP:

`consultas/data/espelho_prd_app/backups/app_pre_apply_<timestamp>.sql.gz`

Permite rollback manual documentado na aba.

### 4.5 Pós-apply: rollups automáticos

Após import bem-sucedido na fase 2 (ainda no mesmo job assíncrono):

1. Revalidar schema (rápido).
2. Disparar `scripts/watcher_rollup_backfill.py` da versão em `ATIVOS/VERSAO_ATIVA.txt`, com `--ambiente=app`. `ate` = ontem em São Paulo. Full: `desde` = menor `dia` importado. Diff: `desde` = o menor entre hoje−14 dias e os dias civis da fila importada.
3. Atualizar `refreshed_at` / contagens no state para a UI.
4. Se o backfill falhar: marcar apply como `concluido_com_aviso` (dados de fila OK, rollups pendentes) e registrar erro no log — **não** reverter a carga de fila.

Implementação: subprocess para script Python do `nape-api` ativo (`VERSOES/.../ajustado/nape-api/scripts/...`) ou módulo reutilizável em `FERRAMENTAS/espelho_prd_mysql_app/rollups.py` que chame a mesma lógica SQL do Watcher.

---

## 5. Artefatos no disco (não versionáveis)

| Caminho | Conteúdo |
|---------|----------|
| `consultas/data/espelho_prd_app/manifest.json` | Marcas d’água e resumo da última execução |
| `consultas/data/espelho_prd_app/staging/<run_id>/` | JSONL ou CSV.gz por tabela (diff baixado) |
| `consultas/data/espelho_prd_app/logs/` | Log textual da CLI (download/apply) |
| `consultas/data/espelho_prd_app/backups/` | Dumps APP pré-apply |
| `consultas/data/espelho_prd_app/reports/` | `schema_diff_*.json` e relatórios de validação |
| `ATIVOS/espelho_prd_app_state.json` | **Resumo leve** para a UI (datas, contagens, `run_id`, fase, `schema_ok`, erros) — sem dados pessoais |

**Git:** estender `.gitignore` na raiz `NAPE_LOCAL`:

```
/consultas/data/espelho_prd_app/
```

(Opcional: versionar `ATIVOS/espelho_prd_app_state.json.example` vazio.)

---

## 6. CLI / serviço de backend (`FERRAMENTAS`)

### 6.1 Layout proposto

```
FERRAMENTAS/espelho_prd_mysql_app/
  __init__.py
  cli.py                 # argparse: download | apply | status | validate | schema-check
  config.py              # resolve app/prd via load_avipe_db_config (subprocess)
  schema.py              # paridade PRD×APP (tabelas + views) — gate bloqueante
  manifest.py
  tables.py              # metadados: ordem, PK, queries de diff; descobre avipe_pesquisa_*
  export.py              # PRD → staging
  import_app.py          # staging → APP
  rollups.py             # backfill automático pós-apply
  counts.py              # contagens PRD/APP/staging
  lock.py                # arquivo de lock em ATIVOS
  README.md
```

Invocação típica:

```text
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py download --run-id <uuid>
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py apply --run-id <uuid> --confirm
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py status
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py schema-check
py -3 FERRAMENTAS/espelho_prd_mysql_app/cli.py validate
```

Flags: `--dry-run`, `--full` (recarga; ignorar diff), `--reconcile-days 14` (só pós-primeira-carga).

**Ordem interna do `download`:** `schema-check` → se OK → export (full ou diff).

### 6.2 Pré-requisitos (validate)

- Credenciais Azure/KV para PRD e senha APP (`AVIPE_PAINEL_MYSQL_AVIPE_PASSWORD` ou `config.ini`).
- Rede/VPN até PRD Azure MySQL e host APP local.
- `mysql-connector-python` (mesmo padrão dos scripts em `FERRAMENTAS/`).
- **`schema-check` OK** (APP ≡ PRD no escopo) — substitui o item genérico “DDL Watcher OK”.
- **Worker NAPE parado** (`parar_sistema`) — obrigatório na fase 2; recomendado na fase 1.

### 6.3 Execução assíncrona

Jobs longos **não** podem bloquear `POST /api/acao/` até o fim (timeout HTTP).

Padrão:

1. API dispara `subprocess.Popen` (como `run_bat(..., detached=True)`).
2. CLI atualiza `ATIVOS/espelho_prd_app_state.json` (`phase`, `progress`, `log_path`).
3. UI faz polling em `GET /api/espelho/estado/` a cada 2–5 s.

Lock: `ATIVOS/espelho_prd_app.lock` — recusar nova fase se job ativo.

---

## 7. API Django (novos endpoints)

| Método | Rota | Função |
|--------|------|--------|
| `GET` | `/api/espelho/estado/` | Lê state + manifest resumido + contagens live APP (queries leves) |
| `GET` | `/api/espelho/log/` | Últimas N linhas do log do run ativo (`?run_id=`) |
| `POST` | `/api/espelho/baixar/` | Inicia fase 1 (`download`) |
| `POST` | `/api/espelho/aplicar/` | Inicia fase 2 (`apply`) — exige `confirm: true` |
| `POST` | `/api/espelho/validar/` | `schema-check` + conexões (síncrono curto) |
| `POST` | `/api/espelho/cancelar/` | Best-effort (v2 se necessário) |

Implementação em `painel/espelho_prd_services.py` (novo módulo) para não inflar mais `services.py`.

Registrar rotas em `painel/urls.py`.

**Integração opcional com `execute_named_action`:** atalhos `espelho_prd_baixar` / `espelho_prd_aplicar` que delegam aos mesmos handlers (para botões genéricos), mas a aba usará endpoints dedicados com payload mais rico.

---

## 8. Aba na Central (React)

### 8.1 Navegação

- `AppTab`: adicionar `"espelho"` (id URL `?tab=espelho`).
- Label: **「Espelho」**.
- Arquivos: `constants/tabs.ts`, `Sidebar.tsx`, `App.tsx`, `utils/tabRouting.ts` (automático via lista).

### 8.2 Componente `EspelhoTab.tsx`

Seguir padrão visual de `ConfigTab` / `RotinaTab`:

- `section` com `rounded-xl border border-line bg-panel p-4 shadow-sm`.
- Eyebrow `text-[10px] font-bold uppercase tracking-[0.16em] text-accent`.
- Botões via `ActionButton` / estados `runningAction`.

#### Blocos da tela

1. **Status geral**  
   - Fase atual: `ocioso` \| `baixando` \| `pronto_para_aplicar` \| `aplicando` \| `erro` \| `concluido`.  
   - Último download / última aplicação (ISO → `pt-BR`).  
   - `run_id` ativo (link para abrir pasta de log — texto apenas; sem expor caminho completo se preferir atalho “Copiar”).

2. **Pré-requisitos** (chip verde/vermelho)  
   - Conexão PRD OK  
   - Conexão APP OK  
   - **Schema APP ≡ PRD** (expandir painel com tabela de divergências se falhar)  
   - Worker parado (obrigatório para apply)  
   - Lock livre  
   - Indicador: **Primeira carga** vs **Modo diff (14 dias)**  

3. **Tabela comparativa** (PRD referência vs staging vs APP)

   | Domínio | Tabela | Proc. distintos (fila) | Linhas PRD (ref.) | Baixadas (último diff) | Linhas APP |
   |---------|--------|------------------------|-------------------|------------------------|------------|

   Atualizar via `GET /api/espelho/estado/` (contagens PRD podem ser cache 5 min ou só pós-download).

4. **Ações (duas fases)**  
   - **Fase 1 — Baixar:** full na primeira vez; depois diff 14d; **desabilitado** se `schema_mismatch`, worker rodando (opcional) ou job ativo.  
   - **Fase 2 — Aplicar no APP:** exige `schema_ok` + staging validado; modal com resumo (linhas, modos `avipe_pesquisa_*`, LGPD).  
   - Secundário: **Validar schema e conexões**, **Atualizar painel**, **Recarga completa** (avançado, com confirmação).

5. **Log da execução**  
   - Painel estilo `MonitorTab` (textarea ou lista monospace, auto-scroll opcional).  
   - Poll `/api/espelho/log/` enquanto fase ≠ ocioso.

6. **Atalhos operacionais**  
   - `parar_sistema` / link Monitoramento  
   - Abrir Watcher local (`panelUrl/watcher/`) quando sistema iniciado  

### 8.3 Tipos TypeScript

Estender `types.ts`:

- `EspelhoState`, `EspelhoTableStats`, `SchemaDiffItem`.

Funções em `api.ts`: `fetchEspelhoState`, `startEspelhoDownload`, `startEspelhoApply`, `fetchEspelhoLog`.

---

## 9. Fluxo operacional (mermaid)

```mermaid
stateDiagram-v2
  [*] --> Ocioso
  Ocioso --> ChecandoSchema: Fase1_ou_Validar
  ChecandoSchema --> Bloqueado: schema_mismatch
  Bloqueado --> Ocioso: corrigir_DDL_APP
  ChecandoSchema --> Baixando: schema_ok
  Baixando --> Pronto: staging_OK
  Baixando --> Erro: falha_export
  Pronto --> Aplicando: Fase2_Aplicar_APP
  Aplicando --> Rollups: import_OK
  Rollups --> Concluido: rollups_OK
  Rollups --> ConcluidoAviso: rollups_falhou
  Aplicando --> Erro: falha_import
  Erro --> Ocioso: corrigir_e_retry
  Concluido --> Ocioso: novo_ciclo
  ConcluidoAviso --> Ocioso: novo_ciclo
```

**Checklist humano antes da fase 2:**

1. **Schema APP ≡ PRD** (aba sem divergências).  
2. Parar worker (`parar_sistema`).  
3. Confirmar backup pré-apply gerado.  
4. Aplicar (rollups rodam automaticamente ao final).  
5. Conferir contagens na grade + status de rollups no log.  
6. Iniciar sistema e smoke na aba Pesquisa do Watcher local.

---

## 10. Pontos adicionais (além do pedido original)

Estes itens são recomendados para controle e segurança:

| # | Ponto | Motivo |
|---|--------|--------|
| 1 | **Lock + job assíncrono** | Evita timeout da Central e corridas duplas. |
| 2 | **Backup APP pré-apply** | Rollback sem depender de DBA. |
| 3 | **Modo `--dry-run`** | Validar queries de diff sem gravar. |
| 4 | **Recarga completa** (avançado) | Primeiro espelhamento ou divergência grande. |
| 5 | **Janela de reconciliação** | Updates em linhas antigas da fila (status/juntada). |
| 6 | **Remapeamento `ambiente`** | Preferidos/rollups PRD passam a valer como APP no Watcher local. |
| 7 | **Preservação de `id`** | Integridade `telemetria_parte` ↔ fila. |
| 8 | **Parar worker obrigatório** | Evita corrida com fila/log durante truncate/carga. |
| 9 | **Gate schema PRD×APP** | Bloqueia download; relatório JSON + UI com diferenças. |
| 10 | **`.gitignore` + LGPD** | Dados PRD só em `consultas/data/`; aviso na UI. |
| 11 | **Contagem por `nuprocesso`** | Métrica alinhada ao vocabulário operacional (“processos”). |
| 12 | **Pós-apply: rollups automáticos** | Parte do job apply; UI mostra sucesso/aviso. |
| 13 | **Testes automatizados** | `painel/tests.py`: mock manifest, state transitions; testes unitários Python com MySQL fake/mock. |
| 14 | **Documentação operacional** | Trecho em `GUIA_OPERACAO_DIARIA.md` + entrada em `MEMORIA_GERAL.md` após entrega. |
| 15 | **Não gravar em PRD** | Guardrail no código (hosts permitidos para write só APP). |

---

## 11. Riscos e mitigações

| Risco | Mitigação |
|-------|-----------|
| Volume grande / tempo longo | Staging por tabela; compressão `.gz`; progress no state JSON. |
| FK órfã (telemetria sem fila) | Ordem de carga + validação pós-apply (`counts.py` + query órfãos). |
| Colisão worker + apply | Pré-check obrigatório + documentação. |
| Dados pessoais na máquina | Pasta ignorada pelo Git; confirmação na fase 2. |
| Divergência schema PRD vs APP | Gate bloqueante + `schema_diff_*.json`; operador aplica DDL no APP até paridade. |
| Credencial PRD indisponível | Mensagem clara na aba (KV / VPN). |

---

## 12. Plano de entrega (resumo)

Detalhamento por fase (**F0–F7**), tarefas, critérios de saída e PRs sugeridos:

→ **[IMPLEMENTACAO_ESPELHO_FASES.md](./IMPLEMENTACAO_ESPELHO_FASES.md)**

| Fase | Entrega |
|------|---------|
| F0 | Fundação + `tables.py` |
| F1 | **Schema-check v1** (gate) |
| F2 | Download full / diff 14d |
| F3 | Apply + backup |
| F4 | Rollups automáticos |
| F5 | API `/api/espelho/*` |
| F6 | Aba **Espelho** |
| F7 | Docs + testes |

---

## 13. Critérios de aceite

1. Aba **Espelho** exibe **último download**, **última aplicação**, **linhas e processos** (por modo/fila) coerentes com o APP.  
2. Download **bloqueado** com relatório claro se schema APP ≠ PRD.  
3. Primeira execução: **carga completa**; execuções seguintes: diff com janela **14 dias**.  
4. Fase 2 aplica staging com worker parado; rollups rodam **automaticamente** ao final.  
5. Todas as tabelas `avipe_pesquisa_*` existentes em PRD são espelhadas.  
6. Nenhum arquivo de staging commitado no Git.  
7. Falhas exibem log na aba e estado `erro` recuperável.

---

## 14. Referências no monorepo

- `watcher_migration/MODELO_COMPOSICIONAL_AVIPEDB.md` — o que copiar vs compor  
- `watcher_migration/ANALISE_FONTE_MYSQL_AVIPEDB.md` — tabelas fonte  
- `watcher_migration/MIGRACAO_SUPABASE_SUPLEMENTAR.md` — o que **não** duplicar  
- `FERRAMENTAS/aplicar_ddl_watcher_hml.py` — conexão por ambiente  
- `avipe_painel_sync/src/shared/load_avipe_db_config.py` — resolução PRD/APP  
- `PAINEL_LOCAL/painel/services.py` — `run_bat`, `CommandResult`, `execute_named_action`  
- `PAINEL_LOCAL/frontend/src/components/tabs/ConfigTab.tsx` — padrão visual de seções  

---

## 15. Fechado no spike (2026-12-08) e o que segue opcional

Confirmado ao vivo (APP e PRD):

- Filas PRD: `avipe_pesquisa_endereco`, `avipe_pesquisa_obito`.
- Chaves, colunas e views (depois de ignorar `DEFINER`) alinhadas. Extra só no APP: `avipe_pesquisa_registro_civil` (aviso; o apply não mexe nela).
- Staging em **JSONL.gz**. Escrita só no MySQL apontado por `local_mysql_avipe_*`, nunca no host do PRD.
- Tipos da UI: `EspelhoState`, `SchemaDiffItem`, `EspelhoTableStats`.
- Fases do state listadas em [IMPLEMENTACAO_ESPELHO_FASES.md](./IMPLEMENTACAO_ESPELHO_FASES.md#regras-de-dados-fechadas-no-spike).

Ainda opcional, sem bloquear F0:

- **Schema v1.1** (`--schema-strict`): depois da F6, se o gate v1 deixar passar divergência relevante.
- Nova `avipe_pesquisa_*` no PRD: o gate já bloqueia até o DDL existir no APP.
- **`avipe_log_consulta`:** incluída no escopo (2026-12-08).