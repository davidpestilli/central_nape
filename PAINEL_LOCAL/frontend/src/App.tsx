import { FormEvent, useCallback, useEffect, useState } from "react";
import {
  executeAction,
  fetchHomeContext,
  fetchMonitorData,
  saveAzureCredential,
  saveGitCredential,
  saveRuntimeConfig,
  testGitCredential,
} from "./api";
import { AppShell } from "./components/shell/AppShell";
import { BranchingTab } from "./components/tabs/BranchingTab";
import { ConfigTab } from "./components/tabs/ConfigTab";
import { MonitorTab } from "./components/tabs/MonitorTab";
import { OtpTab } from "./components/tabs/OtpTab";
import { EspelhoTab } from "./components/tabs/EspelhoTab";
import { RotinaTab } from "./components/tabs/RotinaTab";
import { RulesTab } from "./components/tabs/RulesTab";
import type { AppTab } from "./constants/tabs";
import type { ActionFeedback, BranchFlowFile, HomeContext, MonitorData, RuntimeSite } from "./types";
import { getTabFromUrl, setTabInUrl, subscribeToTabUrlChanges } from "./utils/tabRouting";

function App() {
  const [context, setContext] = useState<HomeContext | null>(null);
  const [toast, setToast] = useState<ActionFeedback | null>(null);
  const [monitorData, setMonitorData] = useState<MonitorData | null>(null);
  const [loading, setLoading] = useState(true);
  const [runningAction, setRunningAction] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<AppTab>(() => getTabFromUrl());
  const [followBranch, setFollowBranch] = useState("");
  const [workBranchInput, setWorkBranchInput] = useState("");
  const [followNewWorkBranch, setFollowNewWorkBranch] = useState(true);
  const [selectedLocalVersion, setSelectedLocalVersion] = useState("");
  const [branchVersionId, setBranchVersionId] = useState("");
  const [branchType, setBranchType] = useState("feature");
  const [branchShortName, setBranchShortName] = useState("");
  const [branchReason, setBranchReason] = useState("");
  const [prTitle, setPrTitle] = useState("");
  const [prDescription, setPrDescription] = useState("");
  const [prReviewers, setPrReviewers] = useState<string[]>([]);
  const [defaultPrReviewers, setDefaultPrReviewers] = useState<string[]>([]);
  const [prTargetMain, setPrTargetMain] = useState(false);
  const [prTargetDev, setPrTargetDev] = useState(true);
  const [prAdvancedMode, setPrAdvancedMode] = useState(false);
  const [devHomologationConfirmed, setDevHomologationConfirmed] = useState(false);
  const [selectedBranchFiles, setSelectedBranchFiles] = useState<Record<string, boolean>>({});
  const [gitPat, setGitPat] = useState("");
  const [azureTenantId, setAzureTenantId] = useState("");
  const [azureClientId, setAzureClientId] = useState("");
  const [azureClientSecret, setAzureClientSecret] = useState("");
  const [siteState, setSiteState] = useState<Record<string, { enabled: boolean; credential: string }>>({});
  useEffect(() => {
    void loadContext();
  }, []);

  useEffect(() => {
    setTabInUrl(activeTab);
  }, [activeTab]);

  useEffect(() => {
    return subscribeToTabUrlChanges(setActiveTab);
  }, []);

  const changeTab = useCallback((tab: AppTab) => {
    setActiveTab(tab);
  }, []);

  useEffect(() => {
    if (activeTab !== "monitoramento") {
      return;
    }

    void refreshMonitor();
    const timer = window.setInterval(() => {
      void refreshMonitor();
    }, 5000);

    return () => {
      window.clearInterval(timer);
    };
  }, [activeTab]);

  function primeSiteState(sites: RuntimeSite[]) {
    const nextState: Record<string, { enabled: boolean; credential: string }> = {};
    for (const site of sites) {
      nextState[site.site_name] = {
        enabled: site.is_enabled,
        credential: site.credential_value,
      };
    }
    setSiteState(nextState);
  }

  async function loadContext() {
    setLoading(true);
    try {
      const payload = await fetchHomeContext();
      setContext(payload);
      setMonitorData(payload.monitor_data);
      setFollowBranch(payload.daily_status.selected_follow_branch);
      setWorkBranchInput(payload.daily_status.work_branch ?? "");
      setSelectedLocalVersion(payload.daily_status.selected_local_version);
      setBranchVersionId((current) => current || payload.branch_flow.version_id || payload.version_id);
      setBranchType(payload.branch_flow.branch_type || "feature");
      setBranchShortName(payload.branch_flow.branch_name || "");
      setBranchReason(payload.branch_flow.reason || "");
      const reviewerDefaults = payload.branch_flow.default_pr_reviewers ?? [];
      setDefaultPrReviewers(reviewerDefaults);
      if (payload.branch_flow.status === "idle") {
        setPrReviewers([...reviewerDefaults]);
        setPrTitle("");
        setPrDescription("");
        setPrTargetMain(false);
        setPrTargetDev(true);
        setPrAdvancedMode(false);
        setDevHomologationConfirmed(false);
      } else {
        setPrReviewers((current) => (current.length === 0 ? [...reviewerDefaults] : current));
        const pkg = payload.branch_flow.pr_package;
        const integrationTitle = payload.branch_flow.publication?.integration_pr?.title;
        const titleFallback = pkg?.title ?? integrationTitle;
        if (titleFallback) {
          setPrTitle((current) => (current.trim() ? current : titleFallback));
        }
        if (pkg?.description !== undefined) {
          setPrDescription((current) => (current.trim() ? current : pkg.description ?? ""));
        }
        if (pkg?.reviewers?.length) {
          setPrReviewers((current) => (current.length === 0 ? [...pkg.reviewers!] : current));
        }
        setDevHomologationConfirmed(Boolean(payload.branch_flow.dev_homologation_confirmed));
      }
      const nextSelection: Record<string, boolean> = {};
      for (const item of payload.branch_flow.candidate_files) {
        nextSelection[item.path] = payload.branch_flow.selected_files.some((selected) => selected.path === item.path);
      }
      setSelectedBranchFiles(nextSelection);
      primeSiteState(payload.runtime_config.sites);
    } finally {
      setLoading(false);
    }
  }

  async function refreshMonitor() {
    const payload = await fetchMonitorData();
    setMonitorData(payload);
  }

  async function handleAction(action: string, payload: Record<string, string> = {}) {
    setRunningAction(action);
    try {
      const result = await executeAction(action, payload);
      setToast(result);
      await loadContext();
    } catch (fetchError) {
      const message =
        fetchError instanceof Error
          ? fetchError.message
          : "Falha de rede ao chamar a central.";
      setToast({
        ok: false,
        title: "Acao nao concluida",
        summary: message,
        output: "",
      });
    } finally {
      setRunningAction(null);
    }
  }

  const dismissToast = useCallback(() => {
    setToast(null);
  }, []);

  async function handleRoutineSubmit(event: FormEvent) {
    event.preventDefault();
    await handleAction("verificar_rotina", { follow_branch: followBranch });
  }

  async function handleActivateLocalVersion(versionId?: string) {
    const targetVersion = (versionId ?? selectedLocalVersion).trim();
    if (!targetVersion) {
      return;
    }
    await handleAction("ativar_versao_local", { version_id: targetVersion });
  }

  async function handleSaveWorkBranch(event: FormEvent) {
    event.preventDefault();
    const targetBranch = workBranchInput.trim();
    if (!targetBranch) {
      return;
    }
    await handleAction("salvar_branch_trabalho", {
      work_branch: targetBranch,
      follow_now: followNewWorkBranch ? "true" : "false",
    });
  }

  async function handleSaveGitCredential(event: FormEvent) {
    event.preventDefault();
    setRunningAction("save_git");
    try {
      const result = await saveGitCredential(gitPat);
      setToast(result);
      setGitPat("");
      await loadContext();
    } finally {
      setRunningAction(null);
    }
  }

  async function handleTestGitCredential() {
    setRunningAction("test_git");
    try {
      const result = await testGitCredential();
      setToast(result);
      await loadContext();
    } finally {
      setRunningAction(null);
    }
  }

  async function handleSaveAzureCredential(event: FormEvent) {
    event.preventDefault();
    setRunningAction("save_azure");
    try {
      const result = await saveAzureCredential({
        AZURE_TENANT_ID: azureTenantId,
        AZURE_CLIENT_ID: azureClientId,
        AZURE_CLIENT_SECRET: azureClientSecret,
      });
      setToast(result);
      setAzureTenantId("");
      setAzureClientId("");
      setAzureClientSecret("");
      await loadContext();
    } finally {
      setRunningAction(null);
    }
  }

  async function handleSaveRuntimeConfig(event: FormEvent) {
    event.preventDefault();
    if (!context) {
      return;
    }

    setRunningAction("save_runtime");
    try {
      const payload: Record<string, string | boolean> = {};
      for (const site of context.runtime_config.sites) {
        const state = siteState[site.site_name];
        payload[`site_enabled__${site.site_name}`] = Boolean(state?.enabled);
        if (site.credential_key) {
          payload[`credencial__${site.site_name}`] = state?.credential ?? "";
        }
      }

      const result = await saveRuntimeConfig(payload);
      setToast(result);
      await loadContext();
    } finally {
      setRunningAction(null);
    }
  }

  function updateSiteEnabled(siteName: string, enabled: boolean) {
    setSiteState((current) => ({
      ...current,
      [siteName]: {
        enabled,
        credential: current[siteName]?.credential ?? "",
      },
    }));
  }

  function updateSiteCredential(siteName: string, credential: string) {
    setSiteState((current) => ({
      ...current,
      [siteName]: {
        enabled: current[siteName]?.enabled ?? false,
        credential,
      },
    }));
  }

  async function handlePlanBranch(event: FormEvent) {
    event.preventDefault();
    await handleAction("preparar_branch_local", {
      version_id: branchVersionId,
      branch_type: branchType,
      branch_name: branchShortName,
      reason: branchReason,
    });
  }

  function toggleBranchFile(path: string, enabled: boolean) {
    setSelectedBranchFiles((current) => ({
      ...current,
      [path]: enabled,
    }));
  }

  function buildSelectedBranchFiles(candidateFiles: BranchFlowFile[]) {
    const byPath = new Map(candidateFiles.map((item) => [item.path, item]));
    const selected: BranchFlowFile[] = [];
    for (const [path, enabled] of Object.entries(selectedBranchFiles)) {
      if (!enabled) {
        continue;
      }
      const item = byPath.get(path);
      if (item) {
        selected.push(item);
      } else {
        selected.push({
          path,
          status: "M",
          classification: "candidato",
          include_by_default: true,
        });
      }
    }
    return selected;
  }

  function branchSelectionPayload(): Record<string, string> {
    if (!context) {
      return {};
    }
    return {
      selected_files: JSON.stringify(
        buildSelectedBranchFiles(context.branch_flow.candidate_files),
      ),
    };
  }

  async function handleRefreshBranchDiff() {
    await handleAction("atualizar_diff_branch_local", branchSelectionPayload());
  }

  async function handleUpdateBranchPlanning() {
    await handleAction("atualizar_motivo_branch_local", {
      reason: branchReason,
      branch_name: branchShortName,
    });
  }

  async function handleSyncBranchWorkspace() {
    await handleAction("sincronizar_workspace_branch_local", branchSelectionPayload());
  }

  async function handleCreateBranch() {
    if (!context) {
      return;
    }
    const selectedFiles = buildSelectedBranchFiles(context.branch_flow.candidate_files);
    await handleAction("criar_branch_local", {
      selected_files: JSON.stringify(selectedFiles),
    });
  }

  async function handleValidateBranch() {
    await handleAction("validar_branch_local", branchSelectionPayload());
  }

  async function handlePushBranch() {
    await handleAction("fazer_push_branch_local");
  }

  async function handleCreateIntegrationPullRequest() {
    await handleAction("criar_pull_request_branch_local", {
      pr_title: prTitle,
      pr_description: prDescription,
      pr_advanced_mode: prAdvancedMode ? "true" : "false",
      pr_target_main: prTargetMain ? "true" : "false",
      pr_target_dev: prTargetDev ? "true" : "false",
      pr_reviewers: JSON.stringify(prReviewers),
    });
  }

  async function handleRefreshPullRequestStatus() {
    await handleAction("atualizar_status_pull_requests_branch_local");
  }

  async function handleDevHomologationChange(confirmed: boolean) {
    setDevHomologationConfirmed(confirmed);
    await handleAction("confirmar_homologacao_dev_branch_local", {
      dev_homologation_confirmed: confirmed ? "true" : "false",
    });
  }

  async function handleCreatePromotionPullRequest() {
    await handleAction("criar_pull_request_promocao_branch_local", {
      pr_title: prTitle,
      pr_description: prDescription,
      pr_reviewers: JSON.stringify(prReviewers),
    });
  }

  function handleRemovePrReviewer(email: string) {
    setPrReviewers((current) => current.filter((item) => item !== email));
  }

  function handleRestorePrReviewers() {
    setPrReviewers([...defaultPrReviewers]);
  }

  async function handleCommitBranch() {
    await handleAction("criar_commit_branch_local", {
      ...branchSelectionPayload(),
      reason: branchReason,
    });
  }

  async function handleToggleBranchRun() {
    if (!context) {
      return;
    }
    await handleAction(context.branch_flow.running_now ? "parar_branch_local" : "subir_branch_local");
  }

  if (loading && !context) {
    return (
      <div className="flex h-screen items-center justify-center bg-shell px-6">
        <div className="loading-gear-card">
          <div className="loading-gear-wrap" aria-hidden="true">
            <div className="loading-gear loading-gear-outer" />
            <div className="loading-gear loading-gear-inner" />
            <div className="loading-gear-core" />
          </div>
          <div>
            <p className="loading-gear-label">Carregando Central do NAPE</p>
            <p className="loading-gear-subtitle">Preparando ambiente, leitura e atalhos operacionais.</p>
          </div>
        </div>
      </div>
    );
  }

  if (!context) {
    return (
      <div className="flex h-screen items-center justify-center bg-shell px-6">
        <div className="rounded-xl border border-danger/20 bg-dangerSoft px-8 py-6 shadow-panel">
          <p className="text-lg text-danger">Nao foi possivel carregar o contexto inicial.</p>
        </div>
      </div>
    );
  }

  const { daily_status: dailyStatus } = context;

  const workerStatus: "ok" | "warning" | "error" = monitorData?.worker_payload?.executando
    ? "ok"
    : monitorData?.worker_ok
      ? "warning"
      : "error";
  const workerDegraded = Boolean(
    monitorData?.worker_payload &&
      typeof monitorData.worker_payload === "object" &&
      ("degradado" in monitorData.worker_payload || "erro" in monitorData.worker_payload),
  );
  const workerText = monitorData?.worker_payload?.executando
    ? "executando"
    : monitorData?.worker_ok
      ? workerDegraded
        ? "painel ok, status AVIPE degradado"
        : "sem execucao ativa"
      : "status indisponivel";

  return (
    <AppShell
      activeTab={activeTab}
      onTabChange={changeTab}
      healthOk={Boolean(monitorData?.health_ok)}
      workerStatus={workerStatus}
      workerText={workerText}
      versionId={context.version_id}
      branchName={context.branch_flow.full_branch_name || null}
      toast={toast}
      onDismissToast={dismissToast}
    >
          {activeTab === "rotina" ? (
            <RotinaTab
              dailyStatus={dailyStatus}
              versionId={context.version_id}
              activePathShort={context.active_path_short}
              followBranch={followBranch}
              onFollowBranchChange={setFollowBranch}
              workBranchInput={workBranchInput}
              onWorkBranchInputChange={setWorkBranchInput}
              followNewWorkBranch={followNewWorkBranch}
              onFollowNewWorkBranchChange={setFollowNewWorkBranch}
              selectedLocalVersion={selectedLocalVersion}
              onSelectedLocalVersionChange={setSelectedLocalVersion}
              runningAction={runningAction}
              onRoutineSubmit={(event) => void handleRoutineSubmit(event)}
              onSaveWorkBranch={(event) => void handleSaveWorkBranch(event)}
              onAction={handleAction}
              onActivateLocalVersion={(versionId) => void handleActivateLocalVersion(versionId)}
            />
          ) : null}

          {activeTab === "branching" ? (
            <BranchingTab
              branchFlow={context.branch_flow}
              branchVersionId={branchVersionId}
              onBranchVersionIdChange={setBranchVersionId}
              branchType={branchType}
              onBranchTypeChange={setBranchType}
              branchShortName={branchShortName}
              onBranchShortNameChange={setBranchShortName}
              branchReason={branchReason}
              onBranchReasonChange={setBranchReason}
              selectedBranchFiles={selectedBranchFiles}
              onToggleBranchFile={toggleBranchFile}
              runningAction={runningAction}
              onPlanBranch={(event) => void handlePlanBranch(event)}
              onClearFlow={() => void handleAction("limpar_fluxo_branch")}
              onCreateBranch={() => void handleCreateBranch()}
              onToggleBranchRun={() => void handleToggleBranchRun()}
              onValidateBranch={() => void handleValidateBranch()}
              onCommitBranch={() => void handleCommitBranch()}
              onPushBranch={() => void handlePushBranch()}
              onRefreshBranchDiff={() => void handleRefreshBranchDiff()}
              onUpdateBranchPlanning={() => void handleUpdateBranchPlanning()}
              onSyncBranchWorkspace={() => void handleSyncBranchWorkspace()}
              prTitle={prTitle}
              onPrTitleChange={setPrTitle}
              prDescription={prDescription}
              onPrDescriptionChange={setPrDescription}
              prTargetMain={prTargetMain}
              onPrTargetMainChange={setPrTargetMain}
              prTargetDev={prTargetDev}
              onPrTargetDevChange={setPrTargetDev}
              prAdvancedMode={prAdvancedMode}
              onPrAdvancedModeChange={setPrAdvancedMode}
              devHomologationConfirmed={devHomologationConfirmed}
              onCreateIntegrationPullRequest={() => void handleCreateIntegrationPullRequest()}
              onRefreshPullRequestStatus={() => void handleRefreshPullRequestStatus()}
              onDevHomologationChange={(confirmed) => void handleDevHomologationChange(confirmed)}
              onCreatePromotionPullRequest={() => void handleCreatePromotionPullRequest()}
              prReviewers={prReviewers}
              defaultPrReviewers={defaultPrReviewers}
              onRemovePrReviewer={handleRemovePrReviewer}
              onRestorePrReviewers={handleRestorePrReviewers}
            />
          ) : null}

          {activeTab === "monitoramento" ? (
            <MonitorTab
              monitorData={monitorData}
              onRefresh={refreshMonitor}
              panelUrl={context.otp_url}
              systemRunning={monitorData?.health_ok ?? false}
            />
          ) : null}

          {activeTab === "regras" ? <RulesTab activeVersionId={context.version_id} /> : null}

          {activeTab === "otp" ? (
            <OtpTab otpUrl={context.otp_url} runningAction={runningAction} onAction={handleAction} />
          ) : null}

          {activeTab === "espelho" ? <EspelhoTab onTabChange={changeTab} /> : null}

          {activeTab === "configuracao" ? (
            <ConfigTab
              runtimeConfig={context.runtime_config}
              gitCredential={context.git_credential}
              azureCredentials={context.azure_credentials}
              siteState={siteState}
              gitPat={gitPat}
              azureTenantId={azureTenantId}
              azureClientId={azureClientId}
              azureClientSecret={azureClientSecret}
              runningAction={runningAction}
              onGitPatChange={setGitPat}
              onAzureTenantIdChange={setAzureTenantId}
              onAzureClientIdChange={setAzureClientId}
              onAzureClientSecretChange={setAzureClientSecret}
              onSiteEnabledChange={updateSiteEnabled}
              onSiteCredentialChange={updateSiteCredential}
              onSaveGitCredential={(event) => void handleSaveGitCredential(event)}
              onTestGitCredential={() => void handleTestGitCredential()}
              onSaveAzureCredential={(event) => void handleSaveAzureCredential(event)}
              onSaveRuntimeConfig={(event) => void handleSaveRuntimeConfig(event)}
            />
          ) : null}
    </AppShell>
  );
}

export default App;
