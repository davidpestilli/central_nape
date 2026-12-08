export type ScenarioTone = "atualizado" | "nova_versao" | "indisponivel";

export interface FlowLayoutResponse {
  version: number;
  updatedAt: string;
  flows: Record<string, unknown>;
}

export interface FlowLayoutSaveResult {
  ok: boolean;
  version: number;
  updatedAt: string;
}

export interface FlowDocumentListItem {
  version_id: string;
  flow_key: string;
  status: "rascunho" | "publicado";
  revision: number;
  schema_version: number;
  updated_at: string;
  has_definition: boolean;
  version_local: boolean;
  version_title: string;
}

export interface FlowDocumentRecord {
  id: string;
  version_id: string;
  flow_key: string;
  status: "rascunho" | "publicado";
  definition: Record<string, unknown> | null;
  layout: Record<string, unknown>;
  revision: number;
  schema_version: number;
  created_at: string;
  updated_at: string;
}

export interface FlowDocumentsResponse {
  backend: string;
  items: FlowDocumentListItem[];
  local_versions: LocalVersionOption[];
}

export interface FlowDocumentDetailResponse {
  ok: boolean;
  backend: string;
  document: FlowDocumentRecord;
  version_title: string;
  version_local: boolean;
}

export interface FlowDocumentLayoutResponse {
  ok: boolean;
  revision: number;
  updatedAt: string;
  layout: Record<string, unknown>;
  status: string;
}

export interface FlowDocumentLayoutSaveResult {
  ok: boolean;
  revision?: number;
  updatedAt?: string;
  conflict?: boolean;
  document?: FlowDocumentRecord;
}

export interface ChannelOption {
  value: string;
  label: string;
}

export interface ChannelCard {
  role: string;
  branch: string;
  status: string;
  title: string;
  message: string;
  commit: string | null;
}

export interface LocalVersionOption {
  value: string;
  label: string;
  branch: string;
  commit: string;
  path: string;
  path_short: string;
  is_active: boolean;
}

export interface DailyStatus {
  scenario: ScenarioTone;
  scenario_title: string;
  scenario_message: string;
  official_branch: string;
  work_branch: string;
  recommendation_title: string;
  recommendation_message: string;
  next_steps: string[];
  channel_cards: ChannelCard[];
  channel_options: ChannelOption[];
  selected_follow_branch: string;
  local_versions: LocalVersionOption[];
  selected_local_version: string;
  latest_version: LocalVersionOption | null;
  quick_activate_version: LocalVersionOption | null;
}

export interface BranchFlowFile {
  path: string;
  status: string;
  classification: string;
  include_by_default: boolean;
}

export interface BranchFlowValidationCheck {
  label: string;
  status: "ok" | "warning" | "error";
  details: string;
}

export interface BranchFlowValidation {
  status: "pending" | "ok" | "error";
  summary: string;
  baseline_source: string;
  checks: BranchFlowValidationCheck[];
  push_allowed: boolean;
}

export interface BranchFlowVersionOption {
  value: string;
  label: string;
  branch: string;
  commit: string;
  path: string;
  path_short: string;
}

export interface BranchFlowPullRequest {
  kind?: "integration" | "promotion" | "direct" | "legacy" | string;
  source_branch?: string;
  target_branch: string;
  pull_request_id: number;
  web_url: string;
  title?: string;
  created_at?: string;
  reused_existing?: boolean;
  azdo_status?: string;
  completed_at?: string;
}

export interface BranchFlowPrPackage {
  title?: string;
  description?: string;
  reviewers?: string[];
}

export interface BranchFlowPublication {
  stage: "integrate" | "homologate" | "promote" | "done";
  feature_branch?: string;
  integration_pr?: BranchFlowPullRequest | null;
  promotion_pr?: BranchFlowPullRequest | null;
  integration_merge_completed?: boolean;
  dev_homologation_confirmed?: boolean;
  can_promote_to_main?: boolean;
}

export interface BranchFlowState {
  status: "idle" | "planned" | "created" | "validated";
  version_id: string;
  branch_type: string;
  branch_name: string;
  full_branch_name: string;
  reason: string;
  workspace_path: string;
  workspace_path_short: string;
  base_commit: string;
  selected_files: BranchFlowFile[];
  candidate_files: BranchFlowFile[];
  created_at: string;
  pushed_at?: string;
  commit_hash?: string;
  commit_message?: string;
  committed_at?: string;
  running_now?: boolean;
  validation: BranchFlowValidation;
  version_options: BranchFlowVersionOption[];
  workspace_ready: boolean;
  push_remote_name?: string;
  push_remote_url?: string;
  default_pr_reviewers?: string[];
  pull_requests?: BranchFlowPullRequest[];
  pr_package?: BranchFlowPrPackage;
  dev_homologation_confirmed?: boolean;
  publication?: BranchFlowPublication;
  /** Aviso quando o disco do workspace difere do ultimo commit registrado. */
  workspace_commit_hint?: string;
}

export interface ActionFeedback {
  ok: boolean;
  title: string;
  summary: string;
  output: string;
}

export interface GitCredentialStatus {
  variable_name: string;
  is_configured: boolean;
  masked_value: string;
}

export interface AzureCredentialItem {
  variable_name: string;
  is_configured: boolean;
  masked_value: string;
}

export interface AzureCredentialStatus {
  items: AzureCredentialItem[];
  all_configured: boolean;
  configured_count: number;
  total: number;
}

export interface RuntimeSite {
  site_name: string;
  credential_key: string;
  is_enabled: boolean;
  credential_value: string;
  masked_value: string;
}

export interface RuntimeConfigStatus {
  exists: boolean;
  config_path: string;
  config_path_short: string;
  path_mode: string;
  path_label: string;
  is_default_path?: boolean;
  sites: RuntimeSite[];
}

export interface MonitorLine {
  raw: string;
  html: string;
  css_class: string;
}

export interface ImportantEvent {
  raw: string;
  html: string;
  css_class: string;
  group: string;
}

export interface SummaryItem {
  label: string;
  value: string;
  tone: string;
}

export interface WorkerPayload {
  executando?: boolean;
  [key: string]: unknown;
}

export interface MonitorData {
  health_ok: boolean;
  worker_ok?: boolean;
  worker_payload: WorkerPayload;
  log_path: string;
  log_path_short: string;
  metric_log_path: string;
  metric_log_path_short: string;
  metric_lines: MonitorLine[];
  metric_line_count: number;
  lines: MonitorLine[];
  important_events: ImportantEvent[];
  summary: SummaryItem[];
}

export interface RobotRuleMode {
  name: string;
  entrypoint: string;
  summary: string;
}

export interface RobotRuleItem {
  title: string;
  text?: string;
  value?: string;
}

export interface RobotSiteRule {
  site: string;
  kind: string;
  supports_pj: boolean;
  status: string;
  rule: string;
  attention: string;
}

export interface RobotValidatedTest {
  label: string;
  result: string;
  details: string[];
}

export interface RobotRules {
  config_path: string;
  enabled_sites: RuntimeSite[];
  execution_modes: RobotRuleMode[];
  flow_steps: string[];
  gating_rules: RobotRuleItem[];
  configurable_points: Array<{ title: string; value: string }>;
  site_rules: RobotSiteRule[];
  exceptions: string[];
  validated_tests: RobotValidatedTest[];
  study_axes: string[];
}

export interface AvipePanelStatus {
  path: string;
  path_short: string;
  venv_exists: boolean;
  config_exists: boolean;
  online: boolean;
  payload: string;
  url: string;
}

export interface AvipeSnapshot {
  available: boolean;
  error: string;
  metricas: Record<string, unknown>;
  info_banco: Record<string, unknown>;
  ultimos_registros: Array<Record<string, unknown>>;
  siglas_orgaos: string[];
  migration_notes: string[];
}

export interface AvipeApiDashboard {
  metricas: Record<string, unknown>;
  info_banco: Record<string, unknown>;
  ultimos_registros: Array<Record<string, unknown>>;
  siglas_orgaos: string[];
  erro?: string;
}

export interface AvipeApiPagination {
  itens: Array<Record<string, unknown>>;
  pagina: number;
  por_pagina: number;
  total: number;
  total_paginas: number;
  tem_anterior: boolean;
  tem_proxima: boolean;
  anterior_url: string;
  proxima_url: string;
}

export interface AvipeApiList {
  filtros: Record<string, string>;
  siglas_orgaos: string[];
  paginacao: AvipeApiPagination;
  erro?: string;
}

export interface AvipeApiDetail {
  registro?: Record<string, unknown>;
  erro?: string;
}

export interface HomeContext {
  active_tab: string;
  active_path: string;
  active_path_short: string;
  version_id: string;
  available_versions: LocalVersionOption[];
  daily_status: DailyStatus;
  branch_flow: BranchFlowState;
  git_credential: GitCredentialStatus;
  azure_credentials: AzureCredentialStatus;
  runtime_config: RuntimeConfigStatus;
  monitor_data: MonitorData;
  avipe_panel: AvipePanelStatus;
  avipe_snapshot: AvipeSnapshot;
  robot_rules: RobotRules;
  last_result: ActionFeedback | null;
  readme_html: string;
  memory_html: string;
  recreation_html: string;
  otp_url: string;
  health_url: string;
}

export interface SchemaDiffItem {
  code: string;
  object: string;
  column?: string;
  prd?: string;
  app?: string;
  hint?: string;
}

export interface EspelhoTableStats {
  table: string;
  rows_prd: number | null;
  rows_downloaded: number | null;
  distinct_nuprocesso: number | null;
  rows_app: number | null;
}

export interface EspelhoState {
  version: number;
  phase: string;
  run_id: string | null;
  schema_ok: boolean | null;
  fingerprint_prd: string | null;
  fingerprint_last_apply: string | null;
  fingerprint_desatualizado: boolean;
  modo: "primeira_carga" | "diff_14d";
  last_download_at: string | null;
  last_apply_at: string | null;
  error: string | null;
  progress: string | null;
  worker_parado: boolean | null;
  worker_detalhe?: string;
  lock_livre: boolean;
  blocking: SchemaDiffItem[];
  warnings: SchemaDiffItem[];
  avisos: string[];
  tables: EspelhoTableStats[];
}

export interface EspelhoLog {
  ok: boolean;
  run_id: string;
  linhas: string[];
  arquivo: string | null;
}

export interface EspelhoAcao {
  ok: boolean;
  erro?: string;
  mensagem?: string;
  run_id?: string;
  exit_code?: number;
  blocking?: SchemaDiffItem[];
  warnings?: SchemaDiffItem[];
}
