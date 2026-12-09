# Fluxogramas (Regras do robô)

A aba **Regras do robô** persiste definições e layout de fluxogramas **por versão de código** (`VERSOES/<version_id>`), separando fluxos **endereços** e **óbitos**.

Especificação completa: [`PAINEL_LOCAL/docs/FLUXOGRAMAS_VERSIONADOS.md`](https://github.com/davidpestilli/central_nape/blob/main/PAINEL_LOCAL/docs/FLUXOGRAMAS_VERSIONADOS.md).

## Modelo de dados

Cada documento é identificado por:

- `version_id` — pasta em `VERSOES/` (ex.: `2026-10-07_6951eeb`)
- `flow_key` — `enderecos` ou `obitos`

| Campo | Conteúdo |
|-------|----------|
| `definition` | JSON gerado/importado (IA externa) |
| `layout` | Posições, rótulos, conexões na UI |
| `revision` | Controle otimista ao salvar layout |
| `status` | `rascunho` ou `publicado` |

Histórico de publicações: tabela `fluxograma_publicacoes` no Supabase.

## Infraestrutura

- Migration: `PAINEL_LOCAL/supabase/migrations/20260323143000_fluxogramas_versionados.sql`
- Backend Django usa **service role**; frontend **nunca** recebe a chave
- Sem Supabase: espelho `ATIVOS/fluxogramas_mirror.json` (local, gitignored)

### Variáveis (`.env` na raiz)

```env
SUPABASE_URL=https://<ref>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=eyJ...
```

## APIs Django (resumo)

| Método | Rota | Uso |
|--------|------|-----|
| GET | `/api/fluxo/documentos/` | Lista documentos |
| POST | `/api/fluxo/documentos/criar/` | Rascunho idempotente |
| GET | `/api/fluxo/documentos/<version>/<flow>/` | Detalhe |
| POST | `.../importar/` | Valida e grava definição |
| POST | `.../publicar/` | Publica para outras máquinas |
| GET | `.../pacote/?format=zip` | Pacote para IA externa |
| GET/POST | `.../layout/` e `.../layout/salvar/` | Layout + revision |

Rotas legadas `/api/fluxo/layout/` ainda existem (arquivo `ATIVOS/flow_layout_state.json`); a aba nova usa rotas versionadas.

## Fluxo na UI

1. Selecionar fluxograma **publicado** (versão + modo)
2. **Novo fluxograma (IA externa):** cadastrar rascunho → baixar pacote → importar JSON → publicar
3. Modo edição: **Salvar** explícito (sem autosave remoto por arraste)
4. Rascunho local: `localStorage` `nape.fluxo.draft.<versionId>.<flowKey>`
5. Modal **Como criar?** — `FlowCreationHelperModal.tsx`

## Seed inicial

```powershell
cd PAINEL_LOCAL
.\.venv\Scripts\python.exe manage.py seed_fluxogramas
```

Fonte: `painel/data/flow_seed_2026-10-07_6951eeb.json`.

## Validação

Schema JSON: `painel/data/fluxo_definition_schema.json`  
Prompt de referência IA: `painel/data/fluxo_ia_prompt.md`

## Compatibilidade

Versões antigas só com layout em arquivo local continuam legíveis pelas rotas legadas; migração operacional é publicar no store versionado quando estabilizar.