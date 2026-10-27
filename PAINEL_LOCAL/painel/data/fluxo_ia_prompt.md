# Geracao de fluxograma do robo NAPE

Voce recebe o esquema JSON (`schema.json`), o manifesto de arquivos (`manifest.json`) e, quando disponiveis, trechos de codigo em `sources/`.

## Objetivo

Produzir **um unico objeto JSON** que descreva o fluxo operacional do worker para a versao e o modo indicados no manifesto (`flow_key`: `enderecos` ou `obitos`).

## Regras obrigatorias

1. Respeite `schema_version: 1` e a estrutura do `schema.json`.
2. Inclua `phases`, `nodes`, `edges`, `label`, `title` e `subtitle` em portugues, alinhados ao codigo analisado.
3. **Nao** inclua nos ou arestas sentinela (`ghost-*`, `ghost-edge-*`); o painel gera esses elementos.
4. Cada no deve ter `data.phaseId` referenciando uma fase existente e `data.kind` entre: `start`, `process`, `decision`, `warning`, `success`, `data`.
5. Posicoes (`position`) podem ser `{ "x": 0, "y": 0 }`; o usuario ajusta o layout depois.
6. Cada aresta precisa de `id`, `source` e `target` validos; use `label` quando houver ramificacao. `markerEnd` e estilo de traco sao opcionais — o painel completa seta e cores na importacao.
7. Baseie textos (`title`, `summary`, `details`, `source`) nos arquivos do manifesto; cite funcoes ou trechos reais quando possivel.
8. Responda **somente** com o JSON valido, sem markdown ou comentarios fora do objeto.

## Modo enderecos

Descreva o loop continuo do worker de enderecos: inicializacao, leitura, fila, pesquisa, disjuntor, juntada e fechamento de ciclo.

## Modo obitos

Descreva o worker independente de obitos: inicializacao, fila, consulta CRC, documentos, erros, unificacao e proximo ciclo.
