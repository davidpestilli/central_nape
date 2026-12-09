# Publicando uma página

Como manter esta wiki alinhada ao modelo Elfio: edição na interface GitHub ou **git push** em lote.

## Pela interface GitHub

1. Abra [Wiki do repositório](https://github.com/davidpestilli/central_nape/wiki).
2. **New page** ou edite uma existente.
3. Markdown + **Preview**.
4. **Save page** (mensagem de commit opcional mas recomendada).

`_Sidebar.md` e `_Footer.md` não listam na UI, mas valem globalmente.

## Pelo git (recomendado para várias páginas)

A wiki é repositório separado:

```powershell
git clone https://github.com/davidpestilli/central_nape.wiki.git
cd central_nape.wiki
notepad Home.md
git add -A
git commit -m "wiki: descreve alteração"
git push
```

### Trabalho a partir deste projeto

Na raiz de `central_nape`, a pasta `.wiki/` é um clone local (não versionado no repo principal). Script auxiliar:

```powershell
.\FERRAMENTAS\publicar_wiki.ps1
```

Copia ou faz push do conteúdo de `.wiki/` para `central_nape.wiki.git`.

## Hierarquia e nomes

Wiki do GitHub é **plano**:

| Como criou | Arquivo no repo | URL |
|------------|-----------------|-----|
| Título `Guia/Exemplo` na UI | `Guia-Exemplo.md` | `/wiki/Guia-Exemplo` |
| Pasta `Guia/foo.md` via git | pasta existe | `/wiki/foo` (pasta ignorada na URL) |

Use cabeçalhos na sidebar (`**Guia**`) para agrupar visualmente.

## Convenções desta wiki

| Regra | Motivo |
|-------|--------|
| Nome de arquivo sem acento; acento no título da página se quiser | URLs previsíveis |
| Uma ideia por página | Busca e links |
| Links internos absolutos para `github.com/davidpestilli/central_nape/wiki/...` | Sidebar não resolve relativos |
| Links ao código em `blob/main/...` | Estável para leitores web |
| Imagens em `images/` + URL `raw` | Só confiável em repo **público** |

## Checklist de publicação

- [ ] Título e nome do arquivo coerentes
- [ ] Links internos testados
- [ ] `_Sidebar.md` atualizado se página de primeiro nível
- [ ] Conteúdo técnico conferido com `PAINEL_LOCAL/docs/` ou `MEMORIA_GERAL.md`
- [ ] Mensagem de commit descritiva (`wiki: ...`)

## Habilitar wiki no repositório

Se `git clone ...central_nape.wiki.git` retornar *Repository not found*:

1. GitHub → **central_nape** → **Settings** → **Features**
2. Marque **Wikis**
3. Crie a primeira página (pode ser vazia) ou rode `publicar_wiki.ps1` após habilitar