import { useState } from "react";
import type { BranchFlowPublication, BranchFlowPullRequest, BranchFlowState } from "../../types";
import { PrDescriptionField } from "./PrDescriptionField";
import { PrReviewersField } from "./PrReviewersField";
import { TooltipButton } from "../ui/TooltipButton";

type PublicationStage = BranchFlowPublication["stage"];

interface BranchPublicationSectionProps {
  branchFlow: BranchFlowState;
  runningAction: string | null;
  prTitle: string;
  onPrTitleChange: (value: string) => void;
  prDescription: string;
  onPrDescriptionChange: (value: string) => void;
  prReviewers: string[];
  defaultPrReviewers: string[];
  onRemovePrReviewer: (email: string) => void;
  onRestorePrReviewers: () => void;
  prAdvancedMode: boolean;
  onPrAdvancedModeChange: (value: boolean) => void;
  prTargetMain: boolean;
  onPrTargetMainChange: (value: boolean) => void;
  prTargetDev: boolean;
  onPrTargetDevChange: (value: boolean) => void;
  devHomologationConfirmed: boolean;
  onCreateIntegrationPullRequest: () => void;
  onRefreshPullRequestStatus: () => void;
  onDevHomologationChange: (confirmed: boolean) => void;
  onCreatePromotionPullRequest: () => void;
}

function PrLink({ item, label }: { item: BranchFlowPullRequest; label: string }) {
  const status = item.azdo_status ? item.azdo_status : "ativo";
  return (
    <p className="text-xs text-muted">
      <span className="font-semibold text-ink">{label}</span>
      {" — "}
      <a
        href={item.web_url}
        target="_blank"
        rel="noreferrer"
        className="font-medium text-accent underline-offset-2 hover:underline"
      >
        #{item.pull_request_id}
      </a>
      <span className="text-muted"> ({status})</span>
      {item.reused_existing ? <span className="text-muted"> — PR existente reutilizado</span> : null}
    </p>
  );
}

function stageIndex(stage: PublicationStage): number {
  switch (stage) {
    case "integrate":
      return 0;
    case "homologate":
      return 1;
    case "promote":
      return 2;
    case "done":
      return 3;
    default:
      return 0;
  }
}

function PipelineRail({
  featureBranch,
  stage,
}: {
  featureBranch: string;
  stage: PublicationStage;
}) {
  const active = stageIndex(stage);
  const nodes = [
    { id: "feature", label: featureBranch || "sua branch", hint: "Integrar" },
    { id: "dev", label: "dev", hint: "Homologar" },
    { id: "main", label: "main", hint: "Promover" },
  ] as const;

  return (
    <div className="overflow-hidden rounded-lg border border-line bg-slate-50 p-3">
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3 sm:gap-3">
        {nodes.map((node, index) => {
          const complete = index < active;
          const current = index === active;
          const locked = index > active;
          return (
            <div
              key={node.id}
              className="flex min-w-0 items-start gap-2 rounded-md border border-line/70 bg-white p-2.5"
            >
              <div
                className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                  complete
                    ? "bg-accent text-white"
                    : current
                      ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm"
                      : "border border-line bg-white text-muted"
                }`}
                aria-hidden="true"
              >
                {complete ? "✓" : locked ? "·" : index + 1}
              </div>
              <div className="min-w-0 flex-1">
                <p className="break-all text-xs font-semibold leading-snug text-ink sm:truncate" title={node.label}>
                  {node.label}
                </p>
                <p className="text-[10px] uppercase tracking-wide text-muted">{node.hint}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function BranchPublicationSection({
  branchFlow,
  runningAction,
  prTitle,
  onPrTitleChange,
  prDescription,
  onPrDescriptionChange,
  prReviewers,
  defaultPrReviewers,
  onRemovePrReviewer,
  onRestorePrReviewers,
  prAdvancedMode,
  onPrAdvancedModeChange,
  prTargetMain,
  onPrTargetMainChange,
  prTargetDev,
  onPrTargetDevChange,
  devHomologationConfirmed,
  onCreateIntegrationPullRequest,
  onRefreshPullRequestStatus,
  onDevHomologationChange,
  onCreatePromotionPullRequest,
}: BranchPublicationSectionProps) {
  const [promoteEditMetadata, setPromoteEditMetadata] = useState(false);

  const publication = branchFlow.publication;
  const stage: PublicationStage = publication?.stage ?? "integrate";
  const integrationPr = publication?.integration_pr ?? null;
  const promotionPr = publication?.promotion_pr ?? null;
  const mergeCompleted = Boolean(publication?.integration_merge_completed);
  const canPromote = Boolean(publication?.can_promote_to_main);
  const featureBranch = branchFlow.full_branch_name || publication?.feature_branch || "";

  const canCreateIntegration =
    Boolean(branchFlow.pushed_at) && prTitle.trim().length > 0 && stage === "integrate" && !prAdvancedMode;

  const packageTitle =
    branchFlow.pr_package?.title?.trim() || integrationPr?.title?.trim() || "";
  const effectiveTitle = prTitle.trim() || packageTitle;

  const canCreatePromotion =
    canPromote && Boolean(effectiveTitle) && stage === "promote" && !promotionPr;

  const promotionDisabledReason = !canPromote
    ? "Conclua merge em dev e confirme homologacao antes de promover."
    : !effectiveTitle
      ? "Titulo do PR ausente; use Ajustar texto ou recarregue apos Atualizar status."
      : undefined;

  return (
    <article className="rounded-xl border border-line bg-panel p-4 shadow-sm">
      <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Etapa 6 — Publicacao</p>
      <h2 className="mt-1 text-base font-semibold text-ink">Integrar em dev e promover para main</h2>
      <p className="mt-1 text-xs text-muted">
        Fluxo padrao: pull request da sua branch para <span className="font-medium text-ink">dev</span>, homologacao, depois
        pull request de <span className="font-medium text-ink">dev</span> para <span className="font-medium text-ink">main</span>.
      </p>

      <div className="mt-3 space-y-4">
        <PipelineRail featureBranch={featureBranch} stage={stage} />

        {stage === "integrate" && !prAdvancedMode ? (
          <div className="space-y-3">
            <p className="text-xs text-ink">
              Envie as alterações de <span className="font-semibold">{featureBranch || "—"}</span> para homologacao em dev.
            </p>
            <label className="block" htmlFor="pr-title">
              <span className="mb-1 block text-xs font-semibold text-ink">Titulo do PR</span>
              <input
                id="pr-title"
                type="text"
                className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent"
                value={prTitle}
                placeholder="Ex.: feature: ajuste consulta RENAJUD"
                onChange={(event) => onPrTitleChange(event.target.value)}
              />
            </label>
            <PrDescriptionField value={prDescription} onChange={onPrDescriptionChange} />
            <PrReviewersField
              reviewers={prReviewers}
              defaultReviewers={defaultPrReviewers}
              onRemove={onRemovePrReviewer}
              onRestoreDefaults={onRestorePrReviewers}
            />
            <TooltipButton
              type="button"
              primary
              disabled={runningAction === "criar_pull_request_branch_local" || !canCreateIntegration}
              disabledReason={
                !branchFlow.pushed_at
                  ? "Faca o push da branch antes de abrir pull request."
                  : !prTitle.trim()
                    ? "Informe o titulo do pull request."
                    : undefined
              }
              onClick={() => onCreateIntegrationPullRequest()}
            >
              {runningAction === "criar_pull_request_branch_local" ? "Criando..." : "Criar pull request → dev"}
            </TooltipButton>
          </div>
        ) : null}

        {(stage === "homologate" || stage === "promote" || stage === "done") && integrationPr ? (
          <HomologationPanel
            integrationPr={integrationPr}
            mergeCompleted={mergeCompleted}
            devHomologationConfirmed={devHomologationConfirmed}
            runningAction={runningAction}
            stage={stage}
            onRefresh={onRefreshPullRequestStatus}
            onHomologationChange={onDevHomologationChange}
          />
        ) : null}

        {stage === "promote" || stage === "done" ? (
          <PromotionPanel
            stage={stage}
            promotionPr={promotionPr}
            canCreatePromotion={canCreatePromotion}
            promoteEditMetadata={promoteEditMetadata}
            onToggleEditMetadata={() => setPromoteEditMetadata((current) => !current)}
            prTitle={prTitle}
            onPrTitleChange={onPrTitleChange}
            prDescription={prDescription}
            onPrDescriptionChange={onPrDescriptionChange}
            prReviewers={prReviewers}
            defaultPrReviewers={defaultPrReviewers}
            onRemovePrReviewer={onRemovePrReviewer}
            onRestorePrReviewers={onRestorePrReviewers}
            runningAction={runningAction}
            onCreatePromotionPullRequest={onCreatePromotionPullRequest}
            promotionDisabledReason={promotionDisabledReason}
          />
        ) : null}

        <details className="rounded-lg border border-dashed border-line bg-white/60 p-3 text-xs">
          <summary className="cursor-pointer font-semibold text-ink">Modo avancado: publicacao direta da feature</summary>
          <div className="mt-3 space-y-3">
            <label className="flex items-center gap-2 text-sm text-ink">
              <input
                type="checkbox"
                className="h-4 w-4 rounded border-line text-accent focus:ring-accent"
                checked={prAdvancedMode}
                onChange={(event) => onPrAdvancedModeChange(event.target.checked)}
              />
              Habilitar destinos diretos da branch (pula o funil dev → main)
            </label>
            {prAdvancedMode && stage === "integrate" ? (
              <>
                <fieldset>
                  <legend className="mb-1.5 text-xs font-semibold text-ink">Branches alvo</legend>
                  <div className="flex flex-wrap gap-4">
                    <label className="flex items-center gap-2 text-sm text-ink">
                      <input
                        type="checkbox"
                        className="h-4 w-4 rounded border-line text-accent focus:ring-accent"
                        checked={prTargetDev}
                        onChange={(event) => onPrTargetDevChange(event.target.checked)}
                      />
                      dev
                    </label>
                    <label className="flex items-center gap-2 text-sm text-ink">
                      <input
                        type="checkbox"
                        className="h-4 w-4 rounded border-line text-accent focus:ring-accent"
                        checked={prTargetMain}
                        onChange={(event) => onPrTargetMainChange(event.target.checked)}
                      />
                      main
                    </label>
                  </div>
                </fieldset>
                <label className="block" htmlFor="pr-title-advanced">
                  <span className="mb-1 block text-xs font-semibold text-ink">Titulo do PR</span>
                  <input
                    id="pr-title-advanced"
                    type="text"
                    className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent"
                    value={prTitle}
                    onChange={(event) => onPrTitleChange(event.target.value)}
                  />
                </label>
                <PrDescriptionField value={prDescription} onChange={onPrDescriptionChange} />
                <PrReviewersField
                  reviewers={prReviewers}
                  defaultReviewers={defaultPrReviewers}
                  onRemove={onRemovePrReviewer}
                  onRestoreDefaults={onRestorePrReviewers}
                />
                <TooltipButton
                  type="button"
                  primary
                  disabled={
                    runningAction === "criar_pull_request_branch_local" ||
                    !branchFlow.pushed_at ||
                    !prTitle.trim() ||
                    (!prTargetMain && !prTargetDev)
                  }
                  disabledReason={
                    !prTargetMain && !prTargetDev ? "Selecione dev, main ou ambas." : undefined
                  }
                  onClick={() => onCreateIntegrationPullRequest()}
                >
                  {runningAction === "criar_pull_request_branch_local" ? "Criando..." : "Criar pull request(s)"}
                </TooltipButton>
              </>
            ) : null}
          </div>
        </details>
      </div>
    </article>
  );
}

function HomologationPanel({
  integrationPr,
  mergeCompleted,
  devHomologationConfirmed,
  runningAction,
  stage,
  onRefresh,
  onHomologationChange,
}: {
  integrationPr: BranchFlowPullRequest;
  mergeCompleted: boolean;
  devHomologationConfirmed: boolean;
  runningAction: string | null;
  stage: PublicationStage;
  onRefresh: () => void;
  onHomologationChange: (confirmed: boolean) => void;
}) {
  return (
    <div className="space-y-3 rounded-lg border border-line bg-slate-50 p-3">
      <p className="text-xs font-semibold text-ink">Homologacao em dev</p>
      <PrLink item={integrationPr} label="Integracao (feature → dev)" />
      <p className="text-xs text-muted">
        Merge em dev:{" "}
        <span className="font-medium text-ink">{mergeCompleted ? "concluido" : "pendente"}</span>
      </p>
      <div className="flex flex-wrap gap-2">
        <TooltipButton
          type="button"
          disabled={runningAction === "atualizar_status_pull_requests_branch_local"}
          onClick={() => onRefresh()}
        >
          {runningAction === "atualizar_status_pull_requests_branch_local" ? "Atualizando..." : "Atualizar status"}
        </TooltipButton>
      </div>
      <label className="flex items-start gap-2 text-sm text-ink">
        <input
          type="checkbox"
          className="mt-0.5 h-4 w-4 rounded border-line text-accent focus:ring-accent"
          checked={devHomologationConfirmed}
          disabled={stage === "done" || stage === "promote" || !mergeCompleted}
          onChange={(event) => onHomologationChange(event.target.checked)}
        />
        <span>
          Confirmo que o pipeline em dev foi homologado
          {!mergeCompleted ? (
            <span className="mt-0.5 block text-[11px] text-muted">Disponivel apos o merge do PR em dev.</span>
          ) : null}
        </span>
      </label>
    </div>
  );
}

function PromotionPanel({
  stage,
  promotionPr,
  canCreatePromotion,
  promoteEditMetadata,
  onToggleEditMetadata,
  prTitle,
  onPrTitleChange,
  prDescription,
  onPrDescriptionChange,
  prReviewers,
  defaultPrReviewers,
  onRemovePrReviewer,
  onRestorePrReviewers,
  runningAction,
  onCreatePromotionPullRequest,
  promotionDisabledReason,
}: {
  stage: PublicationStage;
  promotionPr: BranchFlowPullRequest | null;
  canCreatePromotion: boolean;
  promoteEditMetadata: boolean;
  onToggleEditMetadata: () => void;
  prTitle: string;
  onPrTitleChange: (value: string) => void;
  prDescription: string;
  onPrDescriptionChange: (value: string) => void;
  prReviewers: string[];
  defaultPrReviewers: string[];
  onRemovePrReviewer: (email: string) => void;
  onRestorePrReviewers: () => void;
  runningAction: string | null;
  onCreatePromotionPullRequest: () => void;
  promotionDisabledReason?: string;
}) {
  if (promotionPr) {
    return (
      <div className="space-y-2 rounded-lg border border-accent/20 bg-accentSoft p-3">
        <p className="text-xs font-semibold text-ink">Promocao para main</p>
        <PrLink item={promotionPr} label="Promocao (dev → main)" />
        {stage === "done" ? (
          <p className="text-xs text-muted">Fluxo de publicacao concluido para esta entrega.</p>
        ) : (
          <p className="text-xs text-muted">Conclua o merge do PR em main no Azure DevOps.</p>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-4 rounded-lg border border-line bg-white p-3">
      <div className="space-y-1">
        <p className="text-xs font-semibold text-ink">Promover para main</p>
        <p className="text-xs text-muted">
          Cria pull request de <span className="font-medium text-ink">dev</span> para{" "}
          <span className="font-medium text-ink">main</span> com o pacote homologado.
        </p>
        {!promoteEditMetadata ? (
          <p className="text-xs text-muted">
            Serao reutilizados descricao e revisores do PR em dev; o titulo em main sera{" "}
            <span className="font-medium text-ink">Promoção:</span> seguido do titulo da integracao.
          </p>
        ) : null}
      </div>

      <div className="border-t border-line pt-3">
        <button
          type="button"
          className="text-left text-xs font-medium text-accent underline-offset-2 hover:underline"
          onClick={onToggleEditMetadata}
        >
          {promoteEditMetadata ? "Ocultar ajustes" : "Ajustar texto antes de promover"}
        </button>
      </div>

      {promoteEditMetadata ? (
        <div className="space-y-3 border-t border-line pt-3">
          <label className="block" htmlFor="pr-title-promote">
            <span className="mb-1 block text-xs font-semibold text-ink">Titulo do PR</span>
            <input
              id="pr-title-promote"
              type="text"
              className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent"
              value={prTitle}
              onChange={(event) => onPrTitleChange(event.target.value)}
            />
          </label>
          <PrDescriptionField value={prDescription} onChange={onPrDescriptionChange} />
          <PrReviewersField
            reviewers={prReviewers}
            defaultReviewers={defaultPrReviewers}
            onRemove={onRemovePrReviewer}
            onRestoreDefaults={onRestorePrReviewers}
          />
        </div>
      ) : null}

      <div className="border-t border-line pt-4">
        <TooltipButton
          type="button"
          primary
          className="w-full max-w-md"
          disabled={runningAction === "criar_pull_request_promocao_branch_local" || !canCreatePromotion}
          disabledReason={promotionDisabledReason}
          onClick={() => onCreatePromotionPullRequest()}
        >
          {runningAction === "criar_pull_request_promocao_branch_local" ? "Criando..." : "Criar pull request dev → main"}
        </TooltipButton>
      </div>
    </div>
  );
}