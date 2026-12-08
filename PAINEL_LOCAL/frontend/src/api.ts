import type {
  ActionFeedback,
  AvipeApiDashboard,
  AvipeApiDetail,
  AvipeApiList,
  FlowDocumentDetailResponse,
  FlowDocumentLayoutResponse,
  FlowDocumentLayoutSaveResult,
  FlowDocumentRecord,
  FlowDocumentsResponse,
  FlowLayoutResponse,
  FlowLayoutSaveResult,
  HomeContext,
  MonitorData,
  EspelhoAcao,
  EspelhoLog,
  EspelhoState,
} from "./types";

async function parseJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Falha HTTP ${response.status}`);
  }
  return response.json() as Promise<T>;
}

function readCookie(name: string): string {
  const prefix = `${name}=`;
  const cookies = document.cookie ? document.cookie.split(";") : [];
  for (const rawCookie of cookies) {
    const cookie = rawCookie.trim();
    if (cookie.startsWith(prefix)) {
      return decodeURIComponent(cookie.slice(prefix.length));
    }
  }
  return "";
}

function buildPostHeaders(): HeadersInit {
  const csrfToken = readCookie("csrftoken");
  return {
    "Content-Type": "application/json",
    ...(csrfToken ? { "X-CSRFToken": csrfToken } : {}),
  };
}

export async function fetchHomeContext(): Promise<HomeContext> {
  const response = await fetch("/api/contexto/", {
    credentials: "same-origin"
  });
  return parseJson<HomeContext>(response);
}

export async function executeAction(action: string, payload: Record<string, string> = {}): Promise<ActionFeedback> {
  const response = await fetch("/api/acao/", {
    method: "POST",
    credentials: "same-origin",
    headers: buildPostHeaders(),
    body: JSON.stringify({ action, ...payload })
  });
  return parseJson<ActionFeedback>(response);
}

export async function fetchMonitorData(): Promise<MonitorData> {
  const response = await fetch("/api/monitor/", {
    credentials: "same-origin"
  });
  return parseJson<MonitorData>(response);
}

export async function saveGitCredential(gitPat: string): Promise<ActionFeedback> {
  const response = await fetch("/api/credencial/salvar/", {
    method: "POST",
    credentials: "same-origin",
    headers: buildPostHeaders(),
    body: JSON.stringify({ git_pat: gitPat })
  });
  return parseJson<ActionFeedback>(response);
}

export async function testGitCredential(): Promise<ActionFeedback> {
  const response = await fetch("/api/credencial/testar/", {
    method: "POST",
    credentials: "same-origin",
    headers: buildPostHeaders()
  });
  return parseJson<ActionFeedback>(response);
}

export async function saveAzureCredential(payload: Record<string, string>): Promise<ActionFeedback> {
  const response = await fetch("/api/azure/salvar/", {
    method: "POST",
    credentials: "same-origin",
    headers: buildPostHeaders(),
    body: JSON.stringify(payload)
  });
  return parseJson<ActionFeedback>(response);
}

export async function saveRuntimeConfig(payload: Record<string, string | boolean>): Promise<ActionFeedback> {
  const response = await fetch("/api/config/salvar/", {
    method: "POST",
    credentials: "same-origin",
    headers: buildPostHeaders(),
    body: JSON.stringify(payload)
  });
  return parseJson<ActionFeedback>(response);
}

export async function fetchAvipeDashboard(): Promise<AvipeApiDashboard> {  const response = await fetch("/api/avipe/dashboard/", {
    credentials: "same-origin"
  });
  return parseJson<AvipeApiDashboard>(response);
}

export async function fetchAvipeList(query: URLSearchParams): Promise<AvipeApiList> {
  const suffix = query.toString();
  const response = await fetch(`/api/avipe/pesquisas/${suffix ? `?${suffix}` : ""}`, {
    credentials: "same-origin"
  });
  return parseJson<AvipeApiList>(response);
}

export async function fetchAvipeDetail(id: string): Promise<AvipeApiDetail> {
  const response = await fetch(`/api/avipe/pesquisas/detalhe/?id=${encodeURIComponent(id)}`, {
    credentials: "same-origin"
  });
  return parseJson<AvipeApiDetail>(response);
}

export async function fetchFlowLayout(): Promise<FlowLayoutResponse> {
  const response = await fetch("/api/fluxo/layout/", {
    credentials: "same-origin"
  });
  return parseJson<FlowLayoutResponse>(response);
}

export async function saveFlowLayout(payload: FlowLayoutResponse): Promise<FlowLayoutSaveResult> {
  const response = await fetch("/api/fluxo/layout/salvar/", {
    method: "POST",
    credentials: "same-origin",
    headers: buildPostHeaders(),
    body: JSON.stringify(payload)
  });
  return parseJson<FlowLayoutSaveResult>(response);
}

export async function fetchFlowDocuments(includeDrafts = true): Promise<FlowDocumentsResponse> {
  const query = includeDrafts ? "" : "?include_drafts=0";
  const response = await fetch(`/api/fluxo/documentos/${query}`, { credentials: "same-origin" });
  return parseJson<FlowDocumentsResponse>(response);
}

export async function fetchFlowDocument(versionId: string, flowKey: string): Promise<FlowDocumentDetailResponse> {
  const response = await fetch(
    `/api/fluxo/documentos/${encodeURIComponent(versionId)}/${encodeURIComponent(flowKey)}/`,
    { credentials: "same-origin" },
  );
  return parseJson<FlowDocumentDetailResponse>(response);
}

export async function createFlowDocumentDraft(
  versionId: string,
  flowKey: string,
): Promise<{ ok: boolean; document?: FlowDocumentRecord; erro?: string; reused?: boolean }> {
  const response = await fetch("/api/fluxo/documentos/criar/", {
    method: "POST",
    credentials: "same-origin",
    headers: buildPostHeaders(),
    body: JSON.stringify({ version_id: versionId, flow_key: flowKey }),
  });
  const body = (await response.json()) as {
    ok?: boolean;
    document?: FlowDocumentRecord;
    erro?: string;
    reused?: boolean;
  };
  if (!response.ok) {
    return { ok: false, erro: body.erro ?? `Falha HTTP ${response.status}` };
  }
  return { ok: body.ok !== false, document: body.document, reused: body.reused, erro: body.erro };
}

export async function importFlowDefinition(
  versionId: string,
  flowKey: string,
  definition: Record<string, unknown>,
): Promise<{ ok: boolean; document: FlowDocumentRecord; erro?: string }> {
  const response = await fetch(
    `/api/fluxo/documentos/${encodeURIComponent(versionId)}/${encodeURIComponent(flowKey)}/importar/`,
    {
      method: "POST",
      credentials: "same-origin",
      headers: buildPostHeaders(),
      body: JSON.stringify(definition),
    },
  );
  return parseJson(response);
}

export async function publishFlowDocument(
  versionId: string,
  flowKey: string,
): Promise<{ ok: boolean; document: FlowDocumentRecord; erro?: string }> {
  const response = await fetch(
    `/api/fluxo/documentos/${encodeURIComponent(versionId)}/${encodeURIComponent(flowKey)}/publicar/`,
    {
      method: "POST",
      credentials: "same-origin",
      headers: buildPostHeaders(),
    },
  );
  return parseJson(response);
}

export async function fetchFlowDocumentLayout(versionId: string, flowKey: string): Promise<FlowDocumentLayoutResponse> {
  const response = await fetch(
    `/api/fluxo/documentos/${encodeURIComponent(versionId)}/${encodeURIComponent(flowKey)}/layout/`,
    { credentials: "same-origin" },
  );
  return parseJson<FlowDocumentLayoutResponse>(response);
}

export async function saveFlowDocumentLayout(
  versionId: string,
  flowKey: string,
  revision: number,
  layout: Record<string, unknown>,
): Promise<FlowDocumentLayoutSaveResult> {
  const response = await fetch(
    `/api/fluxo/documentos/${encodeURIComponent(versionId)}/${encodeURIComponent(flowKey)}/layout/salvar/`,
    {
      method: "POST",
      credentials: "same-origin",
      headers: buildPostHeaders(),
      body: JSON.stringify({ revision, layout }),
    },
  );
  const payload = (await response.json()) as FlowDocumentLayoutSaveResult;
  if (!response.ok && !payload.conflict) {
    const erro = (payload as { erro?: string }).erro;
    throw new Error(typeof erro === "string" ? erro : `Falha HTTP ${response.status}`);
  }
  return payload;
}

export function flowDocumentPackageUrl(versionId: string, flowKey: string, asZip = true): string {
  const base = `/api/fluxo/documentos/${encodeURIComponent(versionId)}/${encodeURIComponent(flowKey)}/pacote/`;
  return asZip ? `${base}?format=zip` : base;
}

async function postEspelho(path: string, body?: Record<string, unknown>): Promise<EspelhoAcao> {
  const response = await fetch(path, {
    method: "POST",
    credentials: "same-origin",
    headers: buildPostHeaders(),
    body: JSON.stringify(body ?? {}),
  });
  return response.json() as Promise<EspelhoAcao>;
}

export async function fetchEspelhoState(): Promise<EspelhoState> {
  const response = await fetch("/api/espelho/estado/", { credentials: "same-origin" });
  return parseJson<EspelhoState>(response);
}

export async function fetchEspelhoLog(runId: string | null): Promise<EspelhoLog> {
  const query = runId ? `?run_id=${encodeURIComponent(runId)}` : "";
  const response = await fetch(`/api/espelho/log/${query}`, { credentials: "same-origin" });
  return parseJson<EspelhoLog>(response);
}

export function validarEspelho(): Promise<EspelhoAcao> {
  return postEspelho("/api/espelho/validar/");
}

export function baixarEspelho(completo = false): Promise<EspelhoAcao> {
  return postEspelho("/api/espelho/baixar/", completo ? { full: true } : {});
}

export function aplicarEspelho(): Promise<EspelhoAcao> {
  return postEspelho("/api/espelho/aplicar/", { confirm: true });
}

export async function fetchEspelhoConexoes(): Promise<{ prd: boolean; app: boolean }> {
  const response = await fetch("/api/espelho/conexoes/", { credentials: "same-origin" });
  return parseJson(response);
}
