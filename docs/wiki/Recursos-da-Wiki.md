# Recursos da wiki

Esta página descreve o que o **GitHub Wiki** suporta neste projeto e o que foi testado em repositórios públicos (modelo alinhado ao [Elfio](https://github.com/davidpestilli/elfio/wiki/Recursos-da-Wiki)).

> A wiki é um **repositório git** (`central_nape.wiki.git`): cada edição salva é um commit. Não há CMS separado.

## 1. Estrutura: sidebar, footer e Home

| Recurso | Arquivo | Efeito |
|---------|---------|--------|
| **Sidebar** | `_Sidebar.md` | Navegação em todas as páginas |
| **Footer** | `_Footer.md` | Rodapé global |
| **Home** | `Home.md` | Página inicial (`/wiki`) |

## 2. Markdown suportado

Títulos com âncoras, ênfases, listas, **task lists interativas** (marcar gera commit), tabelas, citações, blocos de código com linguagem e `diff`, alerts `> [!NOTE]`, `<details>` / `<summary>`, `<kbd>`.

## 3. Imagens

Arquivos em `images/` no repositório da wiki, referenciados por URL `raw`:

```markdown
![Diagrama](https://raw.githubusercontent.com/wiki/davidpestilli/central_nape/images/exemplo.png)
```

| Repositório | Imagens `raw` na wiki |
|-------------|------------------------|
| **Público** | ✅ |
| **Privado** | ❌ (404 no `raw`) |

Badges e imagens externas passam pelo proxy do GitHub.

## 4. Histórico e edição local

```powershell
git clone https://github.com/davidpestilli/central_nape.wiki.git
cd central_nape.wiki
# editar páginas
git add -A
git commit -m "wiki: atualiza guia"
git push
```

Clone local de trabalho no projeto: pasta `.wiki/` na raiz (gitignored), sincronizada com o remoto.

## 5. O que **não** funciona

- **Mermaid** — bloco vazio (“Raw mermaid code”)
- **LaTeX** — aparece literal
- **Notas de rodapé** `[^1]`
- **Emoji** `:rocket:` — use unicode 🚀
- **Subpáginas** — namespace plano; use hífen no nome e seções na sidebar
- **PR de wiki** — só histórico git
- **Links relativos na sidebar** — use URL absoluta `https://github.com/.../wiki/Pagina`

## 6. Wiki vs documentos no repositório

| usar **wiki** | usar **`central_nape` no GitHub** |
|---------------|-----------------------------------|
| Onboarding e operação diária | `MEMORIA_GERAL.md`, decisões datadas |
| Visão por aba da central | `PAINEL_LOCAL/docs/` |
| Checklists vivos | `CHECKLIST_*.md`, `RECRIACAO/` |

Regra: **wiki explica, o repo especifica** — linkar em vez de duplicar planos longos.

## 7. Matriz rápida

| Recurso | Estado |
|---------|--------|
| Sidebar / footer | ✅ |
| Markdown + task lists + alerts | ✅ |
| Código + diff | ✅ |
| Imagens versionadas (repo público) | ✅ |
| Mermaid | ❌ |
| Subpáginas | ❌ |
| Clone + histórico | ✅ |

Publicação em lote: [Publicando uma página](https://github.com/davidpestilli/central_nape/wiki/Publicando-uma-Pagina).