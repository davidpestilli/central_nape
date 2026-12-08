import { FormEvent, useState } from "react";
import type { BranchFlowFile, BranchFlowState } from "../../types";
import { Field } from "../ui/Field";
import { BranchPublicationSection } from "./BranchPublicationSection";
import { Stepper } from "../ui/Stepper";
import { TooltipButton } from "../ui/TooltipButton";
import { BRANCH_STEPS, getBranchActiveStepIndex } from "./branchingSteps";

type ReviewSubtab = "diff" | "homologacao";

interface BranchingTabProps {
  branchFlow: BranchFlowState;
  branchVersionId: string;
  onBranchVersionIdChange: (value: string) => void;
  branchType: string;
  onBranchTypeChange: (value: string) => void;
  branchShortName: string;
  onBranchShortNameChange: (value: string) => void;
  branchReason: string;
  onBranchReasonChange: (value: string) => void;
  selectedBranchFiles: Record<string, boolean>;
  onToggleBranchFile: (path: string, enabled: boolean) => void;
  runningAction: string | null;
  onPlanBranch: (event: FormEvent) => void;
  onClearFlow: () => void;
  onCreateBranch: () => void;
  onToggleBranchRun: () => void;
  onValidateBranch: () => void;
  onCommitBranch: () => void;
  onPushBranch: () => void;
  onRefreshBranchDiff: () => void;
  onUpdateBranchPlanning: () => void;
  onSyncBranchWorkspace: () => void;
  prTitle: string;
  onPrTitleChange: (value: string) => void;
  prDescription: string;
  onPrDescriptionChange: (value: string) => void;
  prTargetMain: boolean;
  onPrTargetMainChange: (value: boolean) => void;
  prTargetDev: boolean;
  onPrTargetDevChange: (value: boolean) => void;
  prAdvancedMode: boolean;
  onPrAdvancedModeChange: (value: boolean) => void;
  devHomologationConfirmed: boolean;
  onCreateIntegrationPullRequest: () => void;
  onRefreshPullRequestStatus: () => void;
  onDevHomologationChange: (confirmed: boolean) => void;
  onCreatePromotionPullRequest: () => void;
  prReviewers: string[];
  defaultPrReviewers: string[];
  onRemovePrReviewer: (email: string) => void;
  onRestorePrReviewers: () => void;
}

function StatusInline({
  label,
  status,
  text,
}: {
  label: string;
  status: "ok" | "warning" | "error";
  text: string;
}) {
  const tone =
    status === "ok"
      ? "border-accent/20 bg-accentSoft"
      : status === "warning"
        ? "border-amber/20 bg-amberSoft"
        : "border-danger/20 bg-dangerSoft";

  return (
    <div className={`rounded-lg border px-3 py-2 text-xs ${tone}`}>
      <span className="font-semibold text-ink">{label}</span>
      <p className="mt-0.5 text-muted">{text}</p>
    </div>
  );
}

export function BranchingTab({
  branchFlow,
  branchVersionId,
  onBranchVersionIdChange,
  branchType,
  onBranchTypeChange,
  branchShortName,
  onBranchShortNameChange,
  branchReason,
  onBranchReasonChange,
  selectedBranchFiles,
  onToggleBranchFile,
  runningAction,
  onPlanBranch,
  onClearFlow,
  onCreateBranch,
  onToggleBranchRun,
  onValidateBranch,
  onCommitBranch,
  onPushBranch,
  onRefreshBranchDiff,
  onUpdateBranchPlanning,
  onSyncBranchWorkspace,
  prTitle,
  onPrTitleChange,
  prDescription,
  onPrDescriptionChange,
  prTargetMain,
  onPrTargetMainChange,
  prTargetDev,
  onPrTargetDevChange,
  prAdvancedMode,
  onPrAdvancedModeChange,
  devHomologationConfirmed,
  onCreateIntegrationPullRequest,
  onRefreshPullRequestStatus,
  onDevHomologationChange,
  onCreatePromotionPullRequest,
  prReviewers,
  defaultPrReviewers,
  onRemovePrReviewer,
  onRestorePrReviewers,
}: BranchingTabProps) {
  const [reviewSubtab, setReviewSubtab] = useState<ReviewSubtab>("diff");
  const activeStep = getBranchActiveStepIndex(branchFlow);

  const canCreate = branchFlow.status === "planned";
  const canRefreshDiff = branchFlow.status === "planned" || branchFlow.status === "created" || branchFlow.status === "validated";
  const canSyncWorkspace = branchFlow.status === "created" || branchFlow.status === "validated";
  const canToggleRun =
    branchFlow.running_now || branchFlow.status === "created" || branchFlow.status === "validated";
  const canValidate = branchFlow.status === "created" || branchFlow.status === "validated";
  const canCommit = branchFlow.status === "validated" && branchFlow.validation.push_allowed;
  const canPush = branchFlow.validation.push_allowed && Boolean(branchFlow.commit_hash);
  const executionStatus: "ok" | "warning" | "error" = branchFlow.running_now
    ? "ok"
    : branchFlow.status === "created"
      ? "warning"
      : "error";

  return (
    <div className="flex min-h-0 flex-col gap-4 lg:max-h-[calc(100vh-7.5rem)]">
      <Stepper steps={[...BRANCH_STEPS]} activeIndex={activeStep} />

      <div className="grid min-h-0 flex-1 grid-cols-1 gap-4 lg:grid-cols-[minmax(0,45%)_minmax(0,55%)]">
        <div className="flex min-h-0 flex-col gap-4 overflow-y-auto pr-1">
          <article className="rounded-xl border border-line bg-panel p-4 shadow-sm">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Etapa 1 — Planejar</p>
            <h2 className="mt-1 text-base font-semibold text-ink">
              {branchFlow.full_branch_name || "Definir nova branch"}
            </h2>

            <form className="mt-3 space-y-3" onSubmit={(event) => void onPlanBranch(event)}>
              <label className="block">
                <span className="mb-1 block text-xs font-semibold text-ink">Versao de origem</span>
                <select
                  className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent"
                  value={branchVersionId}
                  onChange={(event) => onBranchVersionIdChange(event.target.value)}
                >
                  {branchFlow.version_options.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>

              <div className="grid gap-3 sm:grid-cols-2">
                <label className="block">
                  <span className="mb-1 block text-xs font-semibold text-ink">Tipo da branch</span>
                  <select
                    className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent"
                    value={branchType}
                    onChange={(event) => onBranchTypeChange(event.target.value)}
                  >
                    <option value="feature">feature</option>
                    <option value="hotfix">hotfix</option>
                    <option value="homolog">homolog</option>
                    <option value="experimento">experimento</option>
                    <option value="existente">branch existente</option>
                  </select>
                </label>

                <Field
                  label="Nome curto"
                  value={branchShortName}
                  onChange={onBranchShortNameChange}
                  placeholder={
                    branchType === "existente" ? "Ex.: codex/telemetria-localizadores-hml" : "Ex.: ajuste-otp"
                  }
                />
              </div>

              <label className="block">
                <span className="mb-1 block text-xs font-semibold text-ink">Motivo</span>
                <textarea
                  className="min-h-[72px] w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent"
                  value={branchReason}
                  onChange={(event) => onBranchReasonChange(event.target.value)}
                  placeholder="Explique por que essa mudanca deve virar historico proprio."
                />
              </label>
              <div className="flex w-full flex-wrap items-center gap-2">
                <TooltipButton
                  type="submit"
                  primary
                  disabled={runningAction === "preparar_branch_local" || !branchVersionId || !branchShortName.trim()}
                  disabledReason={
                    !branchVersionId || !branchShortName.trim()
                      ? "Informe versao de origem e nome curto para preparar."
                      : undefined
                  }
                >
                  {runningAction === "preparar_branch_local" ? "Preparando..." : "Preparar branch"}
                </TooltipButton>
                <TooltipButton
                  type="button"
                  disabled={runningAction === "limpar_fluxo_branch"}
                  onClick={() => void onClearFlow()}
                >
                  {runningAction === "limpar_fluxo_branch" ? "Limpando..." : "Limpar fluxo"}
                </TooltipButton>
                {canRefreshDiff ? (
                  <div className="ml-auto flex shrink-0">
                    <TooltipButton
                      type="button"
                      disabled={
                        !branchReason.trim() ||
                        !branchShortName.trim() ||
                        runningAction === "atualizar_motivo_branch_local"
                      }
                      disabledReason={
                        !branchShortName.trim()
                          ? "Informe o nome curto antes de salvar."
                          : !branchReason.trim()
                            ? "Digite o motivo antes de salvar."
                            : undefined
                      }
                      onClick={() => void onUpdateBranchPlanning()}
                    >
                      {runningAction === "atualizar_motivo_branch_local"
                        ? "Salvando..."
                        : "Atualizar motivo e nome curto"}
                    </TooltipButton>
                  </div>
                ) : null}
              </div>
            </form>
          </article>

          <article className="rounded-xl border border-line bg-panel p-4 shadow-sm">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Estado e execucao</p>

            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              <StatusInline
                label="Origem"
                status="ok"
                text={
                  branchFlow.version_id
                    ? `${branchFlow.version_id} | base ${branchFlow.base_commit?.slice(0, 7) || "—"}`
                    : "Escolha uma versao para comecar"
                }
              />
              <StatusInline label="Execucao" status={executionStatus} text={
                branchFlow.running_now
                  ? "branch rodando agora"
                  : branchFlow.status === "created"
                    ? "branch criada, pronta para subir"
                    : "ainda nao preparado"
              } />
            </div>

            <p className="mt-2 truncate text-xs text-muted" title={branchFlow.workspace_path_short}>
              {branchFlow.workspace_path_short || "Workspace sera criado apos planejar."}
            </p>
            <p className="mt-1 text-xs leading-relaxed text-muted">
              O workspace no disco reflete o ajustado apos sincronizar; o Azure DevOps mostra o ultimo commit e push. Antes
              do commit, exclusoes e alteracoes podem existir so localmente.
            </p>
            {branchFlow.workspace_commit_hint ? (
              <p className="mt-1 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-2 text-xs leading-relaxed text-amber-950">
                {branchFlow.workspace_commit_hint}
              </p>
            ) : null}
            {branchFlow.pushed_at && branchFlow.push_remote_url ? (
              <p className="mt-1 truncate text-xs text-muted" title={branchFlow.push_remote_url}>
                Push em {branchFlow.push_remote_name} registrado.
              </p>
            ) : null}
            <p className="mt-2 text-xs leading-relaxed text-muted">{branchFlow.validation.summary}</p>

            <div className="mt-3 space-y-3">
              <div>
                <p className="mb-1.5 text-[10px] font-bold uppercase tracking-[0.14em] text-muted">Executar</p>
                <div className="flex flex-wrap gap-2">
                  <TooltipButton
                    type="button"
                    primary
                    disabled={runningAction === "criar_branch_local" || !canCreate}
                    disabledReason={!canCreate ? "Prepare a branch antes de criar o workspace local." : undefined}
                    onClick={() => void onCreateBranch()}
                  >
                    {runningAction === "criar_branch_local" ? "Criando..." : "Criar branch local"}
                  </TooltipButton>
                  <TooltipButton
                    type="button"
                    primary
                    disabled={
                      runningAction === "subir_branch_local" ||
                      runningAction === "parar_branch_local" ||
                      !canToggleRun
                    }
                    disabledReason={!canToggleRun ? "Crie a branch local antes de subir ou parar." : undefined}
                    onClick={() => void onToggleBranchRun()}
                  >
                    {runningAction === "subir_branch_local"
                      ? "Subindo..."
                      : runningAction === "parar_branch_local"
                        ? "Parando..."
                        : branchFlow.running_now
                          ? "Parar branch"
                          : "Subir branch"}
                  </TooltipButton>
                </div>
              </div>

              <div>
                <p className="mb-1.5 text-[10px] font-bold uppercase tracking-[0.14em] text-muted">Validar</p>
                <TooltipButton
                  type="button"
                  disabled={runningAction === "validar_branch_local" || !canValidate}
                  disabledReason={!canValidate ? "Crie e suba a branch antes de validar." : undefined}
                  onClick={() => void onValidateBranch()}
                >
                  {runningAction === "validar_branch_local" ? "Validando..." : "Validar antes do push"}
                </TooltipButton>
              </div>

              <div>
                <p className="mb-1.5 text-[10px] font-bold uppercase tracking-[0.14em] text-muted">Publicar</p>
                <div className="flex flex-wrap gap-2">
                  <TooltipButton
                    type="button"
                    disabled={runningAction === "criar_commit_branch_local" || !canCommit}
                    disabledReason={
                      branchFlow.status !== "validated"
                        ? "Valide a branch local antes de criar o commit."
                        : !branchFlow.validation.push_allowed
                          ? "A validacao local ainda nao liberou o push."
                          : undefined
                    }
                    onClick={() => void onCommitBranch()}
                  >
                    {runningAction === "criar_commit_branch_local" ? "Criando commit..." : "Criar commit"}
                  </TooltipButton>
                  <TooltipButton
                    type="button"
                    primary
                    disabled={runningAction === "fazer_push_branch_local" || !canPush}
                    disabledReason={
                      !branchFlow.commit_hash
                        ? "Crie o commit da selecao antes do push."
                        : !branchFlow.validation.push_allowed
                          ? "Valide antes do push."
                          : undefined
                    }
                    onClick={() => void onPushBranch()}
                  >
                    {runningAction === "fazer_push_branch_local" ? "Enviando..." : "Fazer push"}
                  </TooltipButton>
                </div>
              </div>
            </div>

            {branchFlow.pushed_at ? (
              <p className="mt-3 text-xs text-muted">Push registrado em {branchFlow.pushed_at}.</p>
            ) : null}
            {branchFlow.commit_hash ? (
              <p className="mt-1 text-xs text-muted">Commit local: {branchFlow.commit_hash.slice(0, 7)}.</p>
            ) : null}
          </article>

          <BranchPublicationSection
            branchFlow={branchFlow}
            runningAction={runningAction}
            prTitle={prTitle}
            onPrTitleChange={onPrTitleChange}
            prDescription={prDescription}
            onPrDescriptionChange={onPrDescriptionChange}
            prReviewers={prReviewers}
            defaultPrReviewers={defaultPrReviewers}
            onRemovePrReviewer={onRemovePrReviewer}
            onRestorePrReviewers={onRestorePrReviewers}
            prAdvancedMode={prAdvancedMode}
            onPrAdvancedModeChange={onPrAdvancedModeChange}
            prTargetMain={prTargetMain}
            onPrTargetMainChange={onPrTargetMainChange}
            prTargetDev={prTargetDev}
            onPrTargetDevChange={onPrTargetDevChange}
            devHomologationConfirmed={devHomologationConfirmed}
            onCreateIntegrationPullRequest={onCreateIntegrationPullRequest}
            onRefreshPullRequestStatus={onRefreshPullRequestStatus}
            onDevHomologationChange={onDevHomologationChange}
            onCreatePromotionPullRequest={onCreatePromotionPullRequest}
          />
        </div>

        <article className="flex min-h-0 flex-col rounded-xl border border-line bg-panel shadow-sm">
          <div className="flex shrink-0 gap-2 border-b border-line p-3">
            <button
              type="button"
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                reviewSubtab === "diff"
                  ? "bg-gradient-to-r from-accent to-blue text-white"
                  : "bg-slate-50 text-muted hover:text-ink"
              }`}
              onClick={() => setReviewSubtab("diff")}
            >
              Diff do ajustado
            </button>
            <button
              type="button"
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                reviewSubtab === "homologacao"
                  ? "bg-gradient-to-r from-accent to-blue text-white"
                  : "bg-slate-50 text-muted hover:text-ink"
              }`}
              onClick={() => setReviewSubtab("homologacao")}
            >
              Homologacao
            </button>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto p-3">
            {reviewSubtab === "diff" ? (
              <DiffPanel
                candidateFiles={branchFlow.candidate_files}
                selectedBranchFiles={selectedBranchFiles}
                onToggleBranchFile={onToggleBranchFile}
                canRefreshDiff={canRefreshDiff}
                canSyncWorkspace={canSyncWorkspace}
                runningAction={runningAction}
                onRefreshBranchDiff={onRefreshBranchDiff}
                onSyncBranchWorkspace={onSyncBranchWorkspace}
              />
            ) : (
              <HomologacaoPanel branchFlow={branchFlow} />
            )}
          </div>
        </article>
      </div>
    </div>
  );
}

function DiffPanel({
  candidateFiles,
  selectedBranchFiles,
  onToggleBranchFile,
  canRefreshDiff,
  canSyncWorkspace,
  runningAction,
  onRefreshBranchDiff,
  onSyncBranchWorkspace,
}: {
  candidateFiles: BranchFlowFile[];
  selectedBranchFiles: Record<string, boolean>;
  onToggleBranchFile: (path: string, enabled: boolean) => void;
  canRefreshDiff: boolean;
  canSyncWorkspace: boolean;
  runningAction: string | null;
  onRefreshBranchDiff: () => void;
  onSyncBranchWorkspace: () => void;
}) {
  if (!candidateFiles.length) {
    return (
      <p className="rounded-lg border border-line bg-slate-50 p-4 text-sm text-muted">
        Planeje uma branch para carregar o diff entre base e ajustado.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-muted">
          Selecione os arquivos que devem virar historico de codigo. A lista reflete base×ajustado na preparacao;
          use atualizar se o ajustado ou o workspace mudou depois.
        </p>
        <div className="flex shrink-0 flex-wrap gap-2">
          <TooltipButton
            type="button"
            disabled={!canRefreshDiff || runningAction === "atualizar_diff_branch_local"}
            disabledReason={!canRefreshDiff ? "Prepare a branch para habilitar a atualizacao do diff." : undefined}
            onClick={() => void onRefreshBranchDiff()}
          >
            {runningAction === "atualizar_diff_branch_local" ? "Atualizando..." : "Atualizar diff"}
          </TooltipButton>
          <TooltipButton
            type="button"
            disabled={
              !canSyncWorkspace ||
              runningAction === "sincronizar_workspace_branch_local"
            }
            disabledReason={
              !canSyncWorkspace
                ? "Crie a branch local para copiar arquivos marcados do ajustado."
                : undefined
            }
            onClick={() => void onSyncBranchWorkspace()}
          >
            {runningAction === "sincronizar_workspace_branch_local"
              ? "Sincronizando..."
              : "Copiar do ajustado"}
          </TooltipButton>
        </div>
      </div>
      {candidateFiles.map((item) => (
        <label
          key={`${item.path}-${item.status}`}
          className={`flex items-start justify-between gap-3 rounded-lg border px-3 py-2.5 ${
            item.classification === "candidato" ? "border-accent/20 bg-accentSoft/50" : "border-amber/20 bg-amberSoft/50"
          }`}
        >
          <span className="min-w-0 grid gap-0.5">
            <strong className="truncate text-sm text-ink" title={item.path}>
              {item.path}
            </strong>
            <small className="text-xs text-muted">
              {item.status} | {item.classification === "candidato" ? "candidato" : "operacional"}
            </small>
          </span>
          <input
            type="checkbox"
            className="mt-1 h-4 w-4 shrink-0 rounded border-line text-accent focus:ring-accent"
            checked={Boolean(selectedBranchFiles[item.path])}
            onChange={(event) => onToggleBranchFile(item.path, event.target.checked)}
          />
        </label>
      ))}
    </div>
  );
}

function HomologacaoPanel({ branchFlow }: { branchFlow: BranchFlowState }) {
  if (!branchFlow.validation.checks.length) {
    return (
      <p className="rounded-lg border border-line bg-slate-50 p-4 text-sm text-muted">
        A validacao local ainda nao foi executada.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      {branchFlow.validation.checks.map((check) => (
        <article
          key={`${check.label}-${check.details}`}
          className={`rounded-lg border p-3 ${
            check.status === "ok"
              ? "border-accent/20 bg-accentSoft"
              : check.status === "warning"
                ? "border-amber/20 bg-amberSoft"
                : "border-danger/20 bg-dangerSoft"
          }`}
        >
          <strong className="text-sm text-ink">{check.label}</strong>
          <p className="mt-1 whitespace-pre-line break-words text-xs leading-relaxed text-ink">{check.details}</p>
        </article>
      ))}
      {branchFlow.validation.baseline_source ? (
        <p className="text-xs text-muted">Baseline: {branchFlow.validation.baseline_source}</p>
      ) : null}
    </div>
  );
}
