import { useMemo, useState } from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  Handle,
  MiniMap,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";

type FlowMode = "enderecos" | "obitos";
type NodeKind = "start" | "process" | "decision" | "warning" | "success" | "data";

interface OperationData {
  [key: string]: unknown;
  title: string;
  eyebrow: string;
  summary: string;
  details: string[];
  source: string;
  kind: NodeKind;
}

type OperationNode = Node<OperationData, "operation">;

const VERSION_LABEL = "2026-10-07_6951eeb · hotfix de telemetria da juntada";

const addressNodes: OperationNode[] = [
  {
    id: "start",
    type: "operation",
    position: { x: 570, y: 30 },
    data: {
      kind: "start",
      eyebrow: "INICIALIZACAO",
      title: "Worker de enderecos",
      summary: "python main.py · modo padrao",
      details: [
        "Carrega config.ini, instancia Controller, auditoria e controle operacional.",
        "O modo enderecos executa em loop continuo.",
      ],
      source: "main.py · main() (linha 4215) · Controller.executar() (linha 3211)",
    },
  },
  {
    id: "renajud",
    type: "operation",
    position: { x: 570, y: 150 },
    data: {
      kind: "process",
      eyebrow: "PRE-LOGIN",
      title: "Autenticar no RENAJUD",
      summary: "So quando RENAJUD esta ativo",
      details: [
        "Tenta o pre-login antes do primeiro ciclo; a mesma instancia mantem o token em memoria.",
        "Se exigir interacao, aguarda OTP e tenta novamente. Erros de configuracao, credenciais ou rede nao sao mascarados como falta de OTP.",
      ],
      source: "main.py · _aguardar_pre_login_renajud() (linha 1973)",
    },
  },
  {
    id: "pause",
    type: "operation",
    position: { x: 570, y: 270 },
    data: {
      kind: "data",
      eyebrow: "INICIO DO CICLO",
      title: "Aguardar worker liberado",
      summary: "Retoma o ciclo quando a pausa e liberada",
      details: [
        "Enquanto aguarda, o worker pode consumir uma consulta unica de diagnostico.",
        "Ao retomar, registra a mudanca de estado e continua o processamento.",
      ],
      source: "main.py · _aguardar_controle_pausa() e _processar_fila_consulta_unica()",
    },
  },
  {
    id: "cycle",
    type: "operation",
    position: { x: 570, y: 390 },
    data: {
      kind: "start",
      eyebrow: "ABERTURA DO CICLO",
      title: "Iniciar auditoria e conexoes",
      summary: "Abre registro antes de conectar aos bancos",
      details: [
        "Registra ciclo, modo, localizadores e fontes habilitadas.",
        "Falhas no ciclo sao registradas; conexoes sao fechadas e o worker aguarda antes de tentar novamente.",
      ],
      source: "main.py · Controller.executar() (linha 3211)",
    },
  },
  {
    id: "read",
    type: "operation",
    position: { x: 570, y: 510 },
    data: {
      kind: "process",
      eyebrow: "ENTRADA",
      title: "Ler processos do localizador",
      summary: "eProc + metadados da inclusao",
      details: [
        "Conecta aos bancos AVIPE/eProc e consulta os processos no localizador configurado.",
        "Lembrete nape_pe valido escolhe os documentos indicados. Sem lembrete, o padrao considera somente o polo passivo; nao ha fallback para os outros polos.",
        "Uma inclusao ja resolvida nao e pesquisada de novo: e preciso incluir o processo novamente no localizador.",
      ],
      source: "main.py · _ler_partes_eproc() (linha 1222)",
    },
  },
  {
    id: "has-processes",
    type: "operation",
    position: { x: 570, y: 630 },
    data: {
      kind: "decision",
      eyebrow: "DECISAO",
      title: "Ha partes para processar?",
      summary: "Se nao, ainda verifica juntadas pendentes",
      details: [
        "Com partes, segue para a selecao da origem e montagem da fila.",
        "Sem partes, o ciclo ainda procura PDFs de ciclos anteriores para unificar e peticionar.",
      ],
      source: "main.py · Controller.executar() (ramo sem _partes_pf)",
    },
  },
  {
    id: "pending-check",
    type: "operation",
    position: { x: 170, y: 750 },
    data: {
      kind: "decision",
      eyebrow: "CICLO SEM PARTES NOVAS",
      title: "Ha PDFs pendentes?",
      summary: "Verifica arquivos de ciclos anteriores",
      details: [
        "Com PDFs pendentes, segue para unificacao e tentativa de juntada.",
        "Sem PDFs pendentes, fecha o ciclo normalmente e aguarda o proximo.",
      ],
      source: "main.py · Controller.executar() · _peticionar_pendentes()",
    },
  },
  {
    id: "reminder",
    type: "operation",
    position: { x: 970, y: 750 },
    data: {
      kind: "decision",
      eyebrow: "SELECAO DE DOCUMENTOS",
      title: "Lembrete nape_pe aplicavel?",
      summary: "O lembrete substitui a selecao padrao",
      details: [
        "Documentos do lembrete sao conferidos contra as partes cadastradas no eProc.",
        "Sem lembrete valido, a consulta padrao segue somente com o polo passivo.",
        "Documento sem correspondencia pode levar o processo ao tratamento de erro.",
      ],
      source: "main.py · _ler_partes_eproc() · _partes_do_lembrete()",
    },
  },
  {
    id: "reminder-parts",
    type: "operation",
    position: { x: 170, y: 870 },
    data: {
      kind: "data",
      eyebrow: "LEMBRETE",
      title: "Validar partes indicadas",
      summary: "Partes validas seguem para consulta; inconsistencias vao para erro",
      details: [
        "Documentos informados sao associados as partes do processo.",
        "Itens sem correspondencia seguem para classificacao de erro; nao viram consultas comuns.",
      ],
      source: "main.py · _partes_do_lembrete() · _ler_partes_eproc()",
    },
  },
  {
    id: "passive-parts",
    type: "operation",
    position: { x: 1170, y: 870 },
    data: {
      kind: "data",
      eyebrow: "PADRAO",
      title: "Selecionar polo passivo",
      summary: "Deduplica documentos validos do polo R",
      details: [
        "Partes ativas e interessadas ficam de fora no fluxo padrao.",
        "Processo sem parte passiva elegivel e classificado como erro, sem chamar as bases.",
      ],
      source: "main.py · _ler_partes_eproc() (linha 1222)",
    },
  },
  {
    id: "queue",
    type: "operation",
    position: { x: 570, y: 990 },
    data: {
      kind: "process",
      eyebrow: "FILA E PROTECOES",
      title: "Validar, deduplicar e limitar",
      summary: "Combina pendencias e novas partes",
      details: [
        "Normaliza CPF/CNPJ, retoma pendencias desta maquina e consulta o cache avipe_pesquisa_endereco.",
        "Respeita o limite de partes sem interromper um processo pela metade.",
        "Orgaos especiais tem cota separada, limitada a metade do lote.",
        "As flags de teste --reprocessar e --ignorar-cache podem contornar os caches.",
      ],
      source: "main.py · _filtrar_partes_em_processamento() (linha 1622)",
    },
  },
  {
    id: "sites",
    type: "operation",
    position: { x: 570, y: 1110 },
    data: {
      kind: "data",
      eyebrow: "FONTES",
      title: "Montar bases habilitadas",
      summary: "config.ini seleciona sites e conexoes",
      details: [
        "Somente sites ligados em [sites] participam das consultas.",
        "O codigo instancia fontes como INFOJUD, RENAJUD, SISP, BNMP e SEEU; a lista efetiva depende da configuracao.",
        "Fontes que nao consultam pessoa juridica sao puladas para CNPJ.",
      ],
      source: "main.py · _construir_sites() (linha 2000)",
    },
  },
  {
    id: "search",
    type: "operation",
    position: { x: 570, y: 1230 },
    data: {
      kind: "process",
      eyebrow: "PESQUISA",
      title: "Consultar cada parte nas bases",
      summary: "Registra resultados, ausencias e falhas",
      details: [
        "Consulta sequencialmente as fontes habilitadas e registra sucesso, ausencia de resultado ou erro.",
        "Falhas elegiveis podem ser repetidas; a pesquisa pode ser interrompida para partes do mesmo processo quando a geracao de certidao falha.",
        "PDF unificado existente bloqueia uma nova pesquisa, salvo quando um modo de teste ignora o cache.",
      ],
      source: "main.py · _pesquisar_sites() (linha 2149) · _tentar_pesquisar_com_retry()",
    },
  },
  {
    id: "errors",
    type: "operation",
    position: { x: 570, y: 1350 },
    data: {
      kind: "warning",
      eyebrow: "TRATAMENTO DE ERROS",
      title: "Classificar erros por processo",
      summary: "Erros totais e parciais tem tratamento proprio",
      details: [
        "Processos com documento invalido, parte ausente ou falha em base podem gerar certidao de erro ou seguir para o localizador de erro, conforme a classificacao.",
        "Este tratamento ocorre antes do disjuntor geral da rodada.",
      ],
      source: "main.py · _tratar_processos_com_erro() (linha 2714)",
    },
  },
  {
    id: "breaker",
    type: "operation",
    position: { x: 570, y: 1470 },
    data: {
      kind: "decision",
      eyebrow: "DECISAO PRINCIPAL",
      title: "A rodada pode ser unificada?",
      summary: "Fonte com erro < 50% ou nenhuma pesquisa aplicavel",
      details: [
        "Sim: ao menos uma fonte consultada ficou abaixo de 50% de erro, ou todas as partes dispensaram consulta a uma base.",
        "O calculo avalia cada fonte separadamente; nao usa a media de erros entre elas.",
        "Se todas as fontes consultadas atingirem ou excederem 50% de erro, desfaz o processamento e deixa as partes nao processadas.",
      ],
      source: "main.py · _deve_unificar() (linha 3051) · Controller.executar()",
    },
  },
  {
    id: "discard",
    type: "operation",
    position: { x: 170, y: 1590 },
    data: {
      kind: "warning",
      eyebrow: "NAO",
      title: "Desfazer rodada e reprocessar",
      summary: "Mantem partes disponiveis para nova tentativa",
      details: [
        "Marca as partes da rodada para nova tentativa.",
        "Fecha a auditoria como concluida com descarte e aguarda o proximo ciclo.",
      ],
      source: "main.py · Controller.executar() · _update_partes_para_nao_processado()",
    },
  },
  {
    id: "unify",
    type: "operation",
    position: { x: 570, y: 1590 },
    data: {
      kind: "process",
      eyebrow: "RESULTADOS",
      title: "Unificar certificados por processo",
      summary: "Agrupa PDFs das fontes consultadas",
      details: [
        "Gera um PDF pesquisado por processo a partir das certidoes individuais.",
        "Unificados de processos com erro pendente ficam retidos para evitar que entrem no protocolo normal.",
      ],
      source: "main.py · _unificar_certificados() (linha 2817) · util/pdf_merge.py",
    },
  },
  {
    id: "already-attached",
    type: "operation",
    position: { x: 570, y: 1710 },
    data: {
      kind: "decision",
      eyebrow: "IDEMPOTENCIA",
      title: "Este mesmo PDF ja foi juntado?",
      summary: "Confere o conteudo antes de peticionar de novo",
      details: [
        "Compara o hash do documento no eProc para recuperar uma juntada anterior que ficou sem confirmacao local.",
        "Se ja existe, nao repete o evento; se nao, peticiona o arquivo pendente.",
      ],
      source: "main.py · _peticionar_pendentes() (linha 2863)",
    },
  },
  {
    id: "petition",
    type: "operation",
    position: { x: 970, y: 1830 },
    data: {
      kind: "process",
      eyebrow: "ePROC",
      title: "Peticionar documento",
      summary: "Login e juntada via servico do eProc",
      details: [
        "Envia o PDF unificado com evento, tipo de documento e comentario da configuracao.",
        "A inclusao no localizador de destino e opcional; o fluxo atual preserva o localizador de origem.",
        "Falha de peticionamento mantem o arquivo pendente para nova tentativa.",
      ],
      source: "main.py · _peticionar_pendentes() · eproc/peticionamento.py",
    },
  },
  {
    id: "petition-result",
    type: "operation",
    position: { x: 970, y: 1950 },
    data: {
      kind: "decision",
      eyebrow: "RESULTADO DA JUNTADA",
      title: "Peticionamento concluido?",
      summary: "Falhas mantem o PDF pendente",
      details: [
        "Sucesso: confirma a juntada e segue para o fechamento do ciclo.",
        "Falha: preserva o arquivo para nova tentativa sem interromper o worker.",
      ],
      source: "main.py · _peticionar_pendentes() · eproc/peticionamento.py",
    },
  },
  {
    id: "petition-pending",
    type: "operation",
    position: { x: 1170, y: 2070 },
    data: {
      kind: "warning",
      eyebrow: "PENDENCIA CONTROLADA",
      title: "Manter PDF para nova tentativa",
      summary: "A falha nao interrompe o worker",
      details: [
        "O arquivo continua pendente para ser tentado em um proximo ciclo.",
        "O ciclo atual segue para fechamento e espera normalmente.",
      ],
      source: "main.py · _peticionar_pendentes()",
    },
  },
  {
    id: "finish",
    type: "operation",
    position: { x: 570, y: 2190 },
    data: {
      kind: "success",
      eyebrow: "FECHAMENTO",
      title: "Confirmar estado e fechar ciclo",
      summary: "Atualiza fila, telemetria e auditoria",
      details: [
        "Marca a pesquisa como juntada quando confirmada e conclui a auditoria do ciclo.",
        "Telemetria de localizador e de partes e emitida quando habilitada.",
      ],
      source: "main.py · _peticionar_pendentes() · Controller.executar() · util/metrica_localizador.py",
    },
  },
  {
    id: "wait",
    type: "operation",
    position: { x: 570, y: 2310 },
    data: {
      kind: "data",
      eyebrow: "PROXIMO CICLO",
      title: "Aguardar intervalo configurado",
      summary: "Retoma a verificacao do localizador",
      details: [
        "Escolhe sleep_cheio_segundos quando o lote atinge o limite; nos demais ciclos usa sleep_normal_segundos.",
        "A espera verifica o controle de pausa e volta ao inicio do loop.",
      ],
      source: "main.py · Controller.executar() · _aguardar_entre_ciclos()",
    },
  },
];

const addressEdges: Edge[] = [
  { id: "a1", source: "start", target: "renajud", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a2", source: "renajud", target: "pause" },
  { id: "a3", source: "pause", target: "cycle" },
  { id: "a4", source: "cycle", target: "read", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a5", source: "read", target: "has-processes", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a6", source: "has-processes", target: "reminder", sourceHandle: "right", targetHandle: "left", label: "Sim", type: "smoothstep" },
  { id: "a7", source: "has-processes", target: "pending-check", sourceHandle: "left", targetHandle: "right", label: "Nao", type: "smoothstep" },
  { id: "a8", source: "reminder", target: "reminder-parts", sourceHandle: "left", targetHandle: "right", label: "Sim", type: "smoothstep" },
  { id: "a9", source: "reminder", target: "passive-parts", sourceHandle: "right", targetHandle: "left", label: "Nao", type: "smoothstep" },
  { id: "a10", source: "reminder-parts", target: "queue", sourceHandle: "bottom", targetHandle: "merge-left", type: "smoothstep" },
  { id: "a11", source: "passive-parts", target: "queue", sourceHandle: "bottom", targetHandle: "merge-right", type: "smoothstep" },
  { id: "a12", source: "queue", target: "sites", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a13", source: "sites", target: "search", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a14", source: "search", target: "errors", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a15", source: "errors", target: "breaker", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a16", source: "breaker", target: "discard", sourceHandle: "left", targetHandle: "right", label: "Nao", type: "smoothstep", className: "exception-flow" },
  { id: "a17", source: "breaker", target: "unify", sourceHandle: "bottom", targetHandle: "top", label: "Sim", type: "smoothstep" },
  { id: "a18", source: "discard", target: "wait", sourceHandle: "bottom", targetHandle: "left", label: "Reprocessar no proximo ciclo", type: "smoothstep", className: "exception-flow" },
  { id: "a19", source: "unify", target: "already-attached", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a20", source: "already-attached", target: "finish", sourceHandle: "bottom", targetHandle: "top", label: "Sim", type: "smoothstep" },
  { id: "a21", source: "already-attached", target: "petition", sourceHandle: "right", targetHandle: "left", label: "Nao", type: "smoothstep" },
  { id: "a22", source: "petition", target: "petition-result", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a23", source: "finish", target: "wait", sourceHandle: "bottom", targetHandle: "top" },
  { id: "a24", source: "wait", target: "pause", sourceHandle: "right", targetHandle: "right", label: "Novo ciclo", type: "smoothstep", className: "cycle-return" },
  { id: "a25", source: "reminder-parts", target: "errors", sourceHandle: "left", targetHandle: "left", label: "Inconsistente", type: "smoothstep", className: "exception-flow" },
  { id: "a26", source: "pending-check", target: "unify", sourceHandle: "bottom", targetHandle: "left", label: "Sim · unificar PDFs", type: "smoothstep" },
  { id: "a27", source: "pending-check", target: "finish", sourceHandle: "right", targetHandle: "left", label: "Nao", type: "smoothstep" },
  { id: "a28", source: "petition-result", target: "finish", sourceHandle: "bottom", targetHandle: "right", label: "Sim", type: "smoothstep" },
  { id: "a29", source: "petition-result", target: "petition-pending", sourceHandle: "right", targetHandle: "left", label: "Nao", type: "smoothstep", className: "exception-flow" },
  { id: "a30", source: "petition-pending", target: "finish", sourceHandle: "left", targetHandle: "right", type: "smoothstep", className: "exception-flow" },
].map((edge) => ({
  ...edge,
  style: {
    stroke: edge.className === "cycle-return" ? "#0d9488" : edge.className === "exception-flow" ? "#be7b62" : "#52727b",
    strokeWidth: edge.className === "cycle-return" ? 2.4 : edge.className === "exception-flow" ? 1.4 : 1.9,
    strokeDasharray: edge.className === "exception-flow" ? "5 4" : undefined,
  },
  markerEnd: {
    type: MarkerType.ArrowClosed,
    width: 18,
    height: 18,
    color: edge.className === "cycle-return" ? "#0d9488" : edge.className === "exception-flow" ? "#be7b62" : "#52727b",
  },
  labelStyle: { fill: "#475569", fontSize: 11, fontWeight: 600 },
  labelBgStyle: { fill: "#ffffff", fillOpacity: 1 },
  labelBgPadding: [7, 4] as [number, number],
}));

const obitNodes: OperationNode[] = [
  {
    id: "obit-start",
    type: "operation",
    position: { x: 35, y: 35 },
    data: {
      kind: "start",
      eyebrow: "MODO INDEPENDENTE",
      title: "Worker de obitos",
      summary: "python main.py --modo obitos",
      details: [
        "Executa como worker proprio, em loop continuo e separado do modo enderecos.",
        "Usa localizador, fila, pasta de PDFs, configuracao de juntada e identidade de worker proprios.",
      ],
      source: "main.py · main() (linha 4215) · executar_modo_obitos() (linha 3995)",
    },
  },
  {
    id: "obit-config",
    type: "operation",
    position: { x: 355, y: 35 },
    data: {
      kind: "decision",
      eyebrow: "CONFIGURACAO",
      title: "Localizador de obitos configurado?",
      summary: "Sem localizador, o worker encerra sem processar",
      details: [
        "Le [geral] localizador_id_obitos.",
        "Com valor, seleciona localizadores, fila e parametros de peticionamento exclusivos do modo.",
      ],
      source: "main.py · executar_modo_obitos() (linha 3995)",
    },
  },
  {
    id: "obit-pause",
    type: "operation",
    position: { x: 675, y: 35 },
    data: {
      kind: "data",
      eyebrow: "CONTROLE OPERACIONAL",
      title: "Aguardar worker liberado",
      summary: "Respeita pausa antes de iniciar cada ciclo",
      details: [
        "Conecta aos bancos e abre trilha de auditoria identificada como modo obitos.",
        "Espera sleep_obitos_segundos entre ciclos (padrao no codigo: 300 segundos).",
      ],
      source: "main.py · executar_modo_obitos() · _aguardar_controle_pausa()",
    },
  },
  {
    id: "obit-stop",
    type: "operation",
    position: { x: 1320, y: 35 },
    data: {
      kind: "warning",
      eyebrow: "CONFIGURACAO AUSENTE",
      title: "Encerrar sem processar",
      summary: "Nao ha localizador de obitos configurado",
      details: [
        "Se [geral] localizador_id_obitos estiver vazio, o modo registra a falha e retorna antes de iniciar o worker.",
      ],
      source: "main.py · executar_modo_obitos() (linha 3995)",
    },
  },
  {
    id: "obit-cycle",
    type: "operation",
    position: { x: 995, y: 35 },
    data: {
      kind: "start",
      eyebrow: "CICLO",
      title: "Ler candidatos do eProc",
      summary: "Usa o localizador configurado para obitos",
      details: [
        "Inicia ciclo isolado, atualiza o estado de login CRCJud e carrega os processos e partes candidatas.",
        "Filtra documentos, partes inelegiveis e itens ja resolvidos na mesma inclusao.",
      ],
      source: "main.py · _ciclo_obitos() (linha 3940) · _ler_partes_obito() (linha 3415)",
    },
  },
  {
    id: "obit-queue",
    type: "operation",
    position: { x: 995, y: 275 },
    data: {
      kind: "process",
      eyebrow: "FILA DE OBITOS",
      title: "Retomar ou enfileirar partes",
      summary: "Deduplica e respeita limite de consultas",
      details: [
        "Retoma pendencias anteriores e evita repetir pesquisa ja concluida para a mesma inclusao do processo.",
        "Obito previamente confirmado pode gerar uma certidao informativa sem nova chamada a API.",
        "CPF/CNPJ e limite sao validados antes de gravar a fila.",
      ],
      source: "main.py · _filtrar_partes_obito() (linha 3522)",
    },
  },
  {
    id: "crc-query",
    type: "operation",
    position: { x: 675, y: 275 },
    data: {
      kind: "process",
      eyebrow: "FONTE",
      title: "Consultar CRCJud via API",
      summary: "Verifica registro de obito para cada parte apta",
      details: [
        "CRCJud API e a fonte do modo; partes inelegiveis ou obitos previamente confirmados nao sao consultados novamente.",
        "Desfecho, resultado da fonte e estado da parte sao registrados.",
      ],
      source: "main.py · _pesquisar_obito_parte() (linha 3679) · sites/crcjud_api.py",
    },
  },
  {
    id: "crc-result",
    type: "operation",
    position: { x: 355, y: 275 },
    data: {
      kind: "decision",
      eyebrow: "DESFECHO DA FONTE",
      title: "Consulta CRCJud concluida?",
      summary: "Indisponibilidade deixa a parte para retomada",
      details: [
        "API disponivel: registra obito encontrado ou ausencia de registro e fecha o estado da parte.",
        "Falha/indisponibilidade: nao marca como processada; a fila permite retomar em ciclo posterior.",
        "Documentos invalidos e itens fora do processo nao disparam consulta a API.",
      ],
      source: "main.py · _pesquisar_obito_parte() · _fechar_parte_obito() (linha 3660)",
    },
  },
  {
    id: "obit-docs",
    type: "operation",
    position: { x: 35, y: 525 },
    data: {
      kind: "data",
      eyebrow: "DOCUMENTOS",
      title: "Gerar certidoes do resultado",
      summary: "Registra resultado encontrado ou nao encontrado",
      details: [
        "Tambem pode gerar PDF informativo quando o obito ja havia sido confirmado anteriormente.",
        "Partes inelegiveis e documentos invalidos seguem a classificacao do processo, sem consulta indevida.",
      ],
      source: "main.py · _pesquisar_obito_parte() · util/certidao_pdf.py",
    },
  },
  {
    id: "obit-error",
    type: "operation",
    position: { x: 355, y: 525 },
    data: {
      kind: "warning",
      eyebrow: "CLASSIFICACAO",
      title: "Tratar processos com erro",
      summary: "Nao usa o disjuntor de taxa de erro das bases",
      details: [
        "O modo tem uma unica fonte; a classificacao e feita por processo e o disjuntor de multiplas fontes nao se aplica.",
        "Falhas parciais ou totais recebem o fluxo de erro proprio antes do protocolo normal.",
      ],
      source: "main.py · _ciclo_obitos() (linha 3940) · _tratar_processos_com_erro()",
    },
  },
  {
    id: "obit-unify",
    type: "operation",
    position: { x: 675, y: 525 },
    data: {
      kind: "process",
      eyebrow: "PUBLICACAO",
      title: "Unificar e peticionar PDFs",
      summary: "Usa saida e parametros proprios de obitos",
      details: [
        "Agrupa certidoes por processo e tenta peticionar pendencias no eProc.",
        "Localizador de destino, evento, tipo de documento e filas sao configurados separadamente do modo enderecos.",
      ],
      source: "main.py · _ciclo_obitos() · _unificar_certificados() · _peticionar_pendentes()",
    },
  },
  {
    id: "obit-wait",
    type: "operation",
    position: { x: 995, y: 525 },
    data: {
      kind: "success",
      eyebrow: "PROXIMO CICLO",
      title: "Fechar auditoria e aguardar",
      summary: "Volta ao localizador apos o intervalo",
      details: [
        "Fecha a auditoria como concluida ou vazia, fecha conexoes e aguarda o intervalo configurado.",
        "O worker de enderecos e o responsavel por consolidar a fila global de metricas.",
      ],
      source: "main.py · executar_modo_obitos() · _ciclo_obitos()",
    },
  },
];

const obitEdges: Edge[] = [
  { id: "o1", source: "obit-start", target: "obit-config" },
  { id: "o2", source: "obit-config", target: "obit-pause", label: "Sim" },
  { id: "o-stop", source: "obit-config", target: "obit-stop", sourceHandle: "right", targetHandle: "left", label: "Nao", type: "smoothstep" },
  { id: "o3", source: "obit-pause", target: "obit-cycle" },
  { id: "o4", source: "obit-cycle", target: "obit-queue", sourceHandle: "bottom", targetHandle: "top" },
  { id: "o5", source: "obit-queue", target: "crc-query", sourceHandle: "left", targetHandle: "right" },
  { id: "o6", source: "crc-query", target: "crc-result", sourceHandle: "left", targetHandle: "right" },
  { id: "o7", source: "crc-result", target: "obit-docs", sourceHandle: "left", targetHandle: "top", label: "Concluida / elegivel", type: "smoothstep" },
  { id: "o8", source: "crc-result", target: "obit-error", sourceHandle: "bottom", targetHandle: "top", label: "Erro / nao elegivel", type: "smoothstep" },
  { id: "o9", source: "obit-docs", target: "obit-error", sourceHandle: "right", targetHandle: "left" },
  { id: "o10", source: "obit-error", target: "obit-unify", sourceHandle: "right", targetHandle: "left" },
  { id: "o11", source: "obit-unify", target: "obit-wait" },
  { id: "o12", source: "obit-wait", target: "obit-cycle", sourceHandle: "right", targetHandle: "top", label: "Novo ciclo", type: "smoothstep" },
].map((edge) => ({
  ...edge,
  style: { stroke: "#66848c", strokeWidth: 1.8 },
  markerEnd: { type: MarkerType.ArrowClosed, width: 18, height: 18, color: "#66848c" },
  labelStyle: { fill: "#475569", fontSize: 11, fontWeight: 600 },
  labelBgStyle: { fill: "#ffffff", fillOpacity: 1 },
  labelBgPadding: [7, 4] as [number, number],
}));

const nodeTypes = { operation: OperationNodeView };

function OperationNodeView({ id, data, selected }: NodeProps<OperationNode>) {
  const palette: Record<NodeKind, { border: string; badge: string; dot: string }> = {
    start: { border: "border-blue-200", badge: "bg-blue-50 text-blue-700", dot: "bg-blue-500" },
    process: { border: "border-slate-200", badge: "bg-slate-100 text-slate-600", dot: "bg-slate-500" },
    decision: { border: "border-amber-200", badge: "bg-amber-50 text-amber-700", dot: "bg-amber-500" },
    warning: { border: "border-rose-200", badge: "bg-rose-50 text-rose-700", dot: "bg-rose-500" },
    success: { border: "border-emerald-200", badge: "bg-emerald-50 text-emerald-700", dot: "bg-emerald-500" },
    data: { border: "border-cyan-200", badge: "bg-cyan-50 text-cyan-700", dot: "bg-cyan-600" },
  };
  const colors = palette[data.kind];

  return (
    <div
      className={`w-[248px] rounded-xl border bg-white p-3 shadow-md transition ${
        selected
          ? "border-accent ring-2 ring-accent/20 shadow-lg"
          : id === "breaker"
            ? "border-amber-400 bg-amber-50/70 shadow-lg"
            : colors.border
      }`}
    >
      <Handle type="target" position={Position.Top} id="top" className="!h-2 !w-2 !border-2 !border-white !bg-slate-400" />
      <Handle type="target" position={Position.Left} id="left" className="!h-2 !w-2 !border-2 !border-white !bg-slate-400" />
      <Handle type="target" position={Position.Right} id="right" className="!h-2 !w-2 !border-2 !border-white !bg-slate-400" />
      {id === "queue" ? (
        <>
          <Handle
            type="target"
            position={Position.Top}
            id="merge-left"
            style={{ left: "30%" }}
            className="!h-2 !w-2 !border-2 !border-white !bg-slate-400"
          />
          <Handle
            type="target"
            position={Position.Top}
            id="merge-right"
            style={{ left: "70%" }}
            className="!h-2 !w-2 !border-2 !border-white !bg-slate-400"
          />
        </>
      ) : null}
      <div className="flex items-center justify-between gap-2">
        <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-1 text-[9px] font-bold tracking-[0.12em] ${colors.badge}`}>
          <span className={`h-1.5 w-1.5 rounded-full ${colors.dot}`} />
          {data.eyebrow}
        </span>
        {data.kind === "decision" ? <span className="text-xs font-bold text-amber-600">?</span> : null}
      </div>
      <h3 className="mt-2 text-sm font-semibold leading-snug text-slate-900">{data.title}</h3>
      <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-slate-500">{data.summary}</p>
      <Handle type="source" position={Position.Bottom} id="bottom" className="!h-2 !w-2 !border-2 !border-white !bg-accent" />
      <Handle type="source" position={Position.Left} id="left" className="!h-2 !w-2 !border-2 !border-white !bg-accent" />
      <Handle type="source" position={Position.Right} id="right" className="!h-2 !w-2 !border-2 !border-white !bg-accent" />
    </div>
  );
}

function FlowDiagram({ mode }: { mode: FlowMode }) {
  const [selectedId, setSelectedId] = useState(mode === "enderecos" ? "start" : "obit-start");
  const [detailsExpanded, setDetailsExpanded] = useState(false);
  const { nodes, edges } = useMemo(
    () => ({
      nodes: mode === "enderecos" ? addressNodes : obitNodes,
      edges: mode === "enderecos" ? addressEdges : obitEdges,
    }),
    [mode],
  );
  const selectedNode = nodes.find((node) => node.id === selectedId) ?? nodes[0];

  return (
    <div className="grid gap-3 lg:h-[min(74vh,740px)] lg:min-h-[420px] lg:grid-cols-[minmax(0,1fr)_minmax(270px,310px)]">
      <section className="relative flex h-[42vh] min-h-[320px] min-w-0 flex-col overflow-hidden rounded-xl border border-line bg-white shadow-sm lg:h-full lg:min-h-0">
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-line bg-slate-50/80 px-3 py-2">
          <p className="text-xs font-semibold text-slate-700">
            {mode === "enderecos" ? "Fluxo continuo · enderecos" : "Worker proprio · pesquisa de obitos"}
          </p>
          <p className="text-[10px] text-slate-500">Visao geral do fluxo · use os controles para ampliar e explorar as etapas</p>
        </div>
        <div className="min-h-0 flex-1">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={{ padding: 0.06, minZoom: 0.15, maxZoom: 0.85 }}
            minZoom={0.15}
            maxZoom={1.4}
            nodesDraggable={false}
            nodesConnectable={false}
            elementsSelectable
            panOnScroll
            zoomOnDoubleClick={false}
            proOptions={{ hideAttribution: false }}
            onNodeClick={(_, node) => {
              setSelectedId(node.id);
              setDetailsExpanded(true);
            }}
          >
            <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#dbe4e8" />
            <MiniMap
              pannable
              zoomable
              nodeColor={(node) => {
                const kind = (node.data as OperationData).kind;
                return kind === "decision" ? "#f59e0b" : kind === "warning" ? "#e11d48" : kind === "success" ? "#059669" : "#0d9488";
              }}
              maskColor="rgba(241, 245, 249, 0.72)"
            />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
      </section>

      <section
        className={`absolute bottom-2 left-2 right-2 z-10 rounded-xl border border-line bg-white/95 p-3 shadow-lg backdrop-blur-sm lg:static lg:max-h-full lg:min-h-0 lg:overflow-y-auto lg:rounded-xl lg:bg-panel lg:p-4 lg:shadow-sm lg:backdrop-blur-none ${
          detailsExpanded ? "max-h-[43%] overflow-y-auto" : "max-h-11 overflow-hidden"
        }`}
        aria-live="polite"
        aria-label={`Detalhes da etapa: ${selectedNode.data.title}`}
      >
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <p className="hidden text-[10px] font-bold uppercase tracking-[0.16em] text-accent lg:block">{selectedNode.data.eyebrow}</p>
            <h3 className="mt-0.5 text-sm font-semibold leading-snug text-ink lg:mt-1">{selectedNode.data.title}</h3>
            <p className="mt-1 hidden text-xs leading-relaxed text-muted lg:block">{selectedNode.data.summary}</p>
          </div>
          <span className="hidden shrink-0 rounded-full border border-line bg-white px-2 py-1 text-[9px] font-semibold uppercase tracking-wide text-slate-500 lg:inline-flex">
            {selectedNode.data.kind === "decision" ? "Decisao" : selectedNode.data.kind === "warning" ? "Excecao" : "Operacao"}
          </span>
          <button
            type="button"
            className="shrink-0 rounded-full border border-line bg-white px-2.5 py-1 text-[10px] font-semibold text-accent lg:hidden"
            aria-expanded={detailsExpanded}
            onClick={() => setDetailsExpanded((expanded) => !expanded)}
          >
            {detailsExpanded ? "Recolher" : "Detalhes"}
          </button>
        </div>
        <p className={`mt-1 hidden text-xs leading-relaxed text-muted ${detailsExpanded ? "max-lg:block" : ""}`}>{selectedNode.data.summary}</p>
        <ul className={`mt-3 grid gap-2 ${detailsExpanded ? "max-lg:block" : "max-lg:hidden"}`}>
          {selectedNode.data.details.map((detail) => (
            <li key={detail} className="rounded-lg border border-line bg-white px-3 py-2 text-[11px] leading-relaxed text-slate-700">
              {detail}
            </li>
          ))}
        </ul>
        <p className={`mt-3 break-words rounded-lg bg-slate-900 px-3 py-2 font-mono text-[9px] leading-relaxed text-slate-100 ${detailsExpanded ? "max-lg:block" : "max-lg:hidden"}`}>
          {selectedNode.data.source}
        </p>
      </section>
    </div>
  );
}

export function RulesTab() {
  const [mode, setMode] = useState<FlowMode>("enderecos");
  const [section, setSection] = useState<"flow" | "tests">("flow");

  return (
    <div className="flex min-h-0 flex-col gap-3">
      <section className="rounded-xl border border-line bg-panel p-3 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Regras do robo</p>
            <h2 className="mt-0.5 text-base font-semibold text-ink">Fluxos e controles do codigo</h2>
            <p className="mt-1 text-xs text-muted">Diagrama operacional revisado manualmente a partir do codigo-fonte.</p>
          </div>
          <span className="rounded-full border border-line bg-white px-3 py-1.5 font-mono text-[10px] text-slate-600">
            {VERSION_LABEL}
          </span>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <nav className="flex flex-wrap gap-1.5" aria-label="Secoes das regras do robo">
            <button
              type="button"
              aria-pressed={section === "flow"}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                section === "flow" ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm" : "bg-slate-50 text-muted hover:text-ink"
              }`}
              onClick={() => setSection("flow")}
            >
              Fluxos e controles
            </button>
            <button
              type="button"
              aria-pressed={section === "tests"}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                section === "tests" ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm" : "bg-slate-50 text-muted hover:text-ink"
              }`}
              onClick={() => setSection("tests")}
            >
              Testes validados
            </button>
          </nav>
          {section === "flow" ? (
            <div className="flex flex-wrap gap-1.5" aria-label="Modo do fluxo">
              {([
                ["enderecos", "Enderecos"],
                ["obitos", "Obitos"],
              ] as const).map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  aria-pressed={mode === id}
                  className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                    mode === id
                      ? "border-accent bg-accentSoft text-accent"
                      : "border-line bg-white text-muted hover:text-ink"
                  }`}
                  onClick={() => setMode(id)}
                >
                  {label}
                </button>
              ))}
            </div>
          ) : null}
        </div>

        {section === "flow" ? (
          <div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 border-t border-line pt-2 text-[10px] text-muted">
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-blue-500" />Inicio / ciclo</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-cyan-600" />Dados / fila</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-slate-500" />Operacao</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-amber-500" />Decisao</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-rose-500" />Erro / desvio</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-emerald-600" />Conclusao</span>
            {mode === "enderecos" ? (
              <>
                <span className="inline-flex items-center gap-1.5"><i className="h-px w-5 bg-teal-600" />Proximo ciclo</span>
                <span className="inline-flex items-center gap-1.5"><i className="w-5 border-t border-dashed border-rose-400" />Excecao controlada</span>
              </>
            ) : null}
          </div>
        ) : null}
      </section>

      {section === "flow" ? (
        <FlowDiagram key={mode} mode={mode} />
      ) : (
        <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
          <p className="text-sm text-muted">Nenhum conteudo disponivel nesta secao.</p>
        </section>
      )}
    </div>
  );
}
