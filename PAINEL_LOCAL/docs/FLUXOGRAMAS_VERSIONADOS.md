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
| POST | `/api/fluxo/documentos/criar/` | Cadastra rascunho `{ version_id, flow_key }` |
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
- Modal **Como criar?** — passo a passo (`FlowCreationHelperModal.tsx`).
- Modo edicao: **Salvar** explicito (sem autosave remoto por arraste).
- Rascunho local: `localStorage` `nape.fluxo.draft.<versionId>.<flowKey>`; ao reabrir, pergunta se restaura.
- Offline: fallback de definicao compilada apenas para `2026-10-07_6951eeb`.

## Pacote IA

Arquivos em `painel/data/`:

- `fluxo_ia_prompt.md` — instrucoes fixas para a IA
- `fluxo_definition_schema.json` — esquema JSON
- Manifesto de codigo: `main.py`, `util/certidao_pdf.py`, etc. sob
  `VERSOES/<version_id>/ajustado/nape-api/`

## Codigo principal

| Area | Arquivos |
|------|----------|
| Store Supabase / espelho | `painel/fluxograma_store.py` |
| Regras de negocio | `painel/fluxograma_services.py` |
| Validacao import | `painel/fluxograma_validation.py` |
| Views / URLs | `painel/views.py`, `painel/urls.py` |
| Frontend | `RulesTab.tsx`, `useFlowLayout.ts`, `flowDocumentUtils.ts`, `api.ts` |

## Fluxo operacional (nova versao local)

1. Escolher **Enderecos** ou **Obitos**.
2. Versao local → **Cadastrar rascunho**.
3. **Baixar pacote IA** → gerar JSON na IA externa.
4. **Importar JSON** → revisar na tela.
5. **Publicar** → disponivel no seletor e no Supabase.
6. (Opcional) **Edicao** → ajustar layout → **Salvar**.

Repetir para o outro `flow_key` na mesma `version_id` se necessario.
