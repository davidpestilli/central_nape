# Fluxogramas versionados (Regras do robo)

Documentacao de construcao e operacao do recurso que persiste definicao e layout
de fluxogramas no Supabase, indexados por versao de codigo local (`VERSOES/`).

## Modelo

Cada documento e identificado por:

- `version_id` — nome da pasta em `VERSOES/` (ex.: `2026-10-23_91043a1`)
- `flow_key` — `enderecos` ou `obitos`

Conteudo armazenado:

| Campo | Ciclo de vida |
|-------|----------------|
| `definition` | JSON da IA (importar + publicar) |
| `layout` | Overlay de edicao (posicoes, rotulos, conexoes ocultas/criadas) |
| `revision` | Controle otimista ao salvar layout |
| `status` | `rascunho` ou `publicado` |

Historico de definicoes publicadas: tabela `fluxograma_publicacoes` no Supabase.

## Infraestrutura

- **Migration SQL:** `PAINEL_LOCAL/supabase/migrations/20260323143000_fluxogramas_versionados.sql`
- **Aplicacao:** via Supabase CLI/MCP ou SQL Editor no projeto configurado.
- **Acesso:** apenas o backend Django (`service_role` no `.env` da raiz do repositorio).
  O frontend React nunca recebe a chave de servico.

### Variaveis de ambiente (raiz `central_nape/.env`)

```env
SUPABASE_URL=https://<ref>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=eyJ...   # JWT service_role (nao anon, nao PAT_SUPABASE)
```

Opcional: `VITE_SUPABASE_URL` e reutilizada como URL se `SUPABASE_URL` estiver ausente.

Sem as duas variaveis de backend, o Django usa espelho local em
`ATIVOS/fluxogramas_mirror.json` (nao versionado).

### Seed inicial

Baseline compilada da versao `2026-10-07_6951eeb` (Enderecos + Obitos):

```powershell
cd PAINEL_LOCAL
.\.venv\Scripts\python.exe manage.py seed_fluxogramas
```

Fonte do JSON: `painel/data/flow_seed_2026-10-07_6951eeb.json` (gerado a partir de
`frontend/src/components/tabs/flow/flowDefaults.ts`).

## APIs Django

| Metodo | Rota | Uso |
|--------|------|-----|
| GET | `/api/fluxo/documentos/` | Lista documentos (+ versoes locais) |
| POST | `/api/fluxo/documentos/criar/` | Cadastra rascunho `{ version_id, flow_key }` (idempotente se ja existir `rascunho`) |
| GET | `/api/fluxo/documentos/<version>/<flow>/` | Detalhe (definicao + layout) |
| POST | `/api/fluxo/documentos/<version>/<flow>/importar/` | Valida e grava definicao |
| POST | `/api/fluxo/documentos/<version>/<flow>/publicar/` | Publica para outras maquinas |
| GET | `/api/fluxo/documentos/<version>/<flow>/pacote/?format=zip` | Pacote para IA externa |
| GET | `/api/fluxo/documentos/<version>/<flow>/layout/` | Le layout + revision |
| POST | `/api/fluxo/documentos/<version>/<flow>/layout/salvar/` | Salva layout (`revision` no body) |

Rotas legadas `/api/fluxo/layout/` e `/api/fluxo/layout/salvar/` (`ATIVOS/flow_layout_state.json`)
permanecem por compatibilidade; a aba Regras do robo usa as rotas versionadas.

## Interface (aba Regras do robo)

- Seletor de fluxogramas **publicados** (versao + modo).
- Faixa **Novo fluxograma (IA externa):** cadastrar rascunho, baixar pacote, importar JSON, publicar.
- **Rascunhos no store:** chips na faixa IA externa reabrem documentos com `status = rascunho` (definicao e layout no Supabase/espelho).
- **Cadastrar rascunho** e idempotente: se o par `version_id` + `flow_key` ja existir como rascunho, o backend devolve o documento existente (`reused: true`) em vez de erro.
- Ao carregar o catalogo, rascunhos da versao ativa podem ser auto-selecionados; importar/publicar/salvar layout usam o documento resolvido (publicado ou rascunho).
- Modal **Como criar?** — passo a passo (`FlowCreationHelperModal.tsx`).
- Modo edicao: **Salvar** explicito (sem autosave remoto por arraste).
- Rascunho local: `localStorage` `nape.fluxo.draft.<versionId>.<flowKey>`; ao reabrir, pergunta se restaura.
- Offline: fallback de definicao compilada apenas para `2026-10-07_6951eeb`.

### Diagrama (modo edicao)

- **Setas:** toda aresta (importada da IA, padrao ou conexao manual) recebe `markerEnd` automaticamente (`flowEdgeStyle.ts`, normalizacao na importacao em `fluxograma_validation.py`).
- **Conectores nos quatro lados:** cada etapa expoe entrada (`*-in`) e saida (`*-out`) em cima, baixo, esquerda e direita (`OperationNodeView.tsx`, `flowHandles.ts`). IDs legados (`top`, `bottom`, `left`, `right`) continuam validos na definicao JSON.
- **Conexao selecionada:** barra **Origem** / **Destino** com botoes ← ↑ → ↓ para fixar o lado quando o arraste falha (`FlowToolbar.tsx`, `setEdgeSide` em `useFlowLayout.ts`). Arestas pontilhadas (sentinela) espelham o handle na aresta real correspondente.
- Sentinelas **VEM DE / VAI PARA** mantem pinos simples (`top`, `left`, …) no cartao pontilhado; somente nos de etapa usam sufixos `-in`/`-out`.

## Pacote IA

Arquivos em `painel/data/`:

- `fluxo_ia_prompt.md` — instrucoes fixas para a IA (`markerEnd`/estilo de traco sao opcionais; o painel completa na importacao)
- `fluxo_definition_schema.json` — esquema JSON
- Exemplo gerado para importacao manual: `ATIVOS/fluxo_<version_id>_<flow_key>_import.json` (nao versionado por padrao, salvo quando commitado como referencia)
- Manifesto de codigo: `main.py`, `util/certidao_pdf.py`, etc. sob
  `VERSOES/<version_id>/ajustado/nape-api/`

## Codigo principal

| Area | Arquivos |
|------|----------|
| Store Supabase / espelho | `painel/fluxograma_store.py` |
| Regras de negocio | `painel/fluxograma_services.py` |
| Validacao import | `painel/fluxograma_validation.py` |
| Views / URLs | `painel/views.py`, `painel/urls.py` |
| Frontend | `RulesTab.tsx`, `useFlowLayout.ts`, `flowLayout.ts`, `flowEdgeStyle.ts`, `flowHandles.ts`, `FlowToolbar.tsx`, `OperationNodeView.tsx`, `flowDocumentUtils.ts`, `api.ts` |

## Fluxo operacional (nova versao local)

1. Escolher **Enderecos** ou **Obitos**.
2. Versao local → **Cadastrar rascunho**.
3. **Baixar pacote IA** → gerar JSON na IA externa.
4. **Importar JSON** → revisar na tela.
5. **Publicar** → disponivel no seletor e no Supabase.
6. (Opcional) **Edicao** → ajustar layout → **Salvar**.

Repetir para o outro `flow_key` na mesma `version_id` se necessario.

## Excluir rascunho

Nao ha botao na UI (2026-10-27). Procedimento manual:

- **Espelho local** (`Store: local_mirror`): editar `ATIVOS/fluxogramas_mirror.json` e remover o objeto em `fluxogramas` com o `version_id` e `flow_key` desejados (pare o backend antes, se possivel, para evitar sobrescrita).
- **Supabase:** `DELETE FROM fluxogramas WHERE version_id = '...' AND flow_key = '...' AND status = 'rascunho';`
- **Layout so no navegador:** apagar chave `nape.fluxo.draft.<versionId>.<flowKey>` no `localStorage`.

Fluxogramas **publicados** nao devem ser apagados sem revisao operacional (historico em `fluxograma_publicacoes`).

## Melhorias (rodada 2026-10-27)

Resumo do que entrou no codigo nesta iteracao:

1. Geracao/revisao de fluxo **Enderecos** para `2026-10-27_0bc94d9` (multi-base, pausa automatica, ciclo por base).
2. Setas em todas as conexoes (import, merge de layout, conexoes manuais).
3. Entrada/saida em qualquer lado do cartao de etapa; toolbar Origem/Destino na edicao de arestas.
4. Rascunhos reutilizaveis apos reinicio: cadastro idempotente, chips de rascunho, persistencia de layout para `rascunho`, mensagens de API sem engolir HTTP 400 no cadastro.
5. Documentacao de exclusao manual de rascunho (espelho / Supabase / localStorage).

## Melhorias da central (desde o commit `c98cbdc`, rodada 2026-12-08)

Tudo o que entrou na Central Operacional (`PAINEL_LOCAL`) depois do ultimo commit
(`Melhorar fluxogramas versionados: setas, pinos e rascunhos.`). A aba Regras do
robo nao mudou nesta rodada.

### 1. Aba Espelho (PRD → MySQL APP)

Copia so leitura do MySQL de producao para o MySQL APP local.

- **UI:** aba `Espelho` (`?tab=espelho`), `EspelhoTab.tsx`, tipos em `types.ts`,
  cliente em `api.ts`.
- **API Django:** `painel/espelho_views.py` + `painel/espelho_prd_services.py`.
  Rotas: `GET /api/espelho/estado/`, `GET /api/espelho/log/`,
  `GET /api/espelho/conexoes/`, `POST /api/espelho/validar/`,
  `POST /api/espelho/baixar/`, `POST /api/espelho/aplicar/`.
- **CLI:** pacote `FERRAMENTAS/espelho_prd_mysql_app` (schema-check, download
  full/diff 14 dias, apply com backup, rollups). Staging em
  `consultas/data/espelho_prd_app/` (gitignore). Estado em
  `ATIVOS/espelho_prd_app_state.json`.
- **UI operacional:** chips PRD/APP, colunas PRD / baixadas / APP, recarga
  completa (`download --full`), atalhos para Rotina, Monitoramento e Watcher.
- **Revisao do diff:** subquery no PRD para pares `(base, num_processo)` (evita
  `IN` gigante); exportacao de filas antes dos logs; `counts.py` com COUNT ao
  vivo no APP; rollup in-process (`executar_refresh_dia`) com preflight (o
  subprocesso `watcher_rollup_backfill.py` recusa `kv:` nesta maquina).
- **Docs:** `PAINEL_LOCAL/docs/PLANO_ESPELHAMENTO_PRD_MYSQL_APP.md`,
  `PAINEL_LOCAL/docs/IMPLEMENTACAO_ESPELHO_FASES.md`, secao Espelho em
  `GUIA_OPERACAO_DIARIA.md`.
- **Testes:** `painel/test_espelho.py`. Smoke visual da Pesquisa do Watcher
  ainda pendente.

### 2. Aba Branching — etapa Publicacao

A sexta etapa deixou de ser so “abrir PR” e passou a ser o pipeline
**Integrar → Homologar → Promover**.

- **UI:** `BranchPublicationSection.tsx`, `PrDescriptionField.tsx`,
  `PrReviewersField.tsx`, preview `utils/prDescriptionPreview.tsx`. Label da
  etapa: `Publicacao` (`branchingSteps.ts`).
- **Fluxo:** PR feature → `dev`; apos merge completed + confirmacao de
  homologacao, PR `dev` → `main`. Revisores editaveis (padrao da lista
  operacional; da para remover/restaurar). Modo avancado ainda permite
  destinos `main`/`dev` no mesmo envio.
- **Backend:** snapshot `publication` em `ATIVOS/branch_flow_state.json`;
  acoes `criar_pull_request_branch_local`,
  `criar_pull_request_promocao_branch_local`,
  `atualizar_status_pull_requests_branch_local`,
  `confirmar_homologacao_dev_branch_local`; pacote `pr_package` (titulo,
  descricao, revisores) reutilizado na promocao.
- **Workspace vs Git:** sincronizar do `ajustado` muda o disco; so entra no
  remoto apos **Criar commit** e **Push**. Planejamento (motivo/nome curto)
  atualizavel sem recriar a branch (`atualizar_motivo_branch_local`).
- **Testes:** publicacao, homologacao so apos merge, revisores, porcelain,
  filtro de `git add` (inclusao de `D` rastreados).

### 3. Aba Monitoramento

- Links para **Watcher** e **Atlas** do nape-api local quando o sistema esta
  no ar (`panelUrl` + `systemRunning`).
- Autoscroll unificado Live/Metricas; filtros e limpeza de metricas
  inalterados no restante.

### 4. Toast de acoes

- Erro de rede na `executeAction` vira toast (`Acao nao concluida`) em vez de
  falha silenciosa.
- Toast com falha ou `output` fica **fixo** ate dispensar; sucesso curto some
  em 8 s. Copiar titulo + resumo + saida.

### 5. Config local gerado pela rotina (apoio da central)

`FERRAMENTAS/lib_nape_local_config.ps1` (e `reaplicar_config_ajustado.ps1`):

- multi-base: copia o bloco `[base:*]` do `config.hml.ini` (todas as chaves);
- Watcher local so `ambiente=app`; Atlas `ambiente=prd` com alias
  `[mysql_avipe_prd]` = `[mysql_avipe]` (espelho PRD no APP);
- RENAJUD client id/secret do HML (override no `nape_local.config.json`);
- `serp_jud_client_secret` vazio no ajustado (segredo inexistente no
  `nape-app-kv`); `serp_jud_password` opcional;
- `watcher.local_principal` a partir de `local_watcher_principal`.

### 6. Bundle React

Rebuild em `PAINEL_LOCAL/frontend/dist/` (hashes novos de JS/CSS).
