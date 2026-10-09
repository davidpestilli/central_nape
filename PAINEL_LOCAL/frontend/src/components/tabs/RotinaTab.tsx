import { FormEvent, useState } from "react";
import type { DailyStatus, ScenarioTone } from "../../types";
import { ActionButton } from "../ui/ActionButton";

const scenarioToneMap: Record<ScenarioTone, string> = {
  atualizado: "border-accent/20 bg-accentSoft",
  nova_versao: "border-amber/25 bg-amberSoft",
  indisponivel: "border-line bg-slate-50",
};

interface RotinaTabProps {
  dailyStatus: DailyStatus;
  versionId: string;
  activePathShort: string;
  followBranch: string;
  onFollowBranchChange: (value: string) => void;
  workBranchInput: string;
  onWorkBranchInputChange: (value: string) => void;
  followNewWorkBranch: boolean;
  onFollowNewWorkBranchChange: (value: boolean) => void;
  selectedLocalVersion: string;
  onSelectedLocalVersionChange: (value: string) => void;
  runningAction: string | null;
  onRoutineSubmit: (event: FormEvent) => void;
  onSaveWorkBranch: (event: FormEvent) => void;
  onAction: (action: string) => Promise<void>;
  onActivateLocalVersion: (versionId?: string) => void;
}

export function RotinaTab({
  dailyStatus,
  versionId,
  activePathShort,
  followBranch,
  onFollowBranchChange,
  workBranchInput,
  onWorkBranchInputChange,
  followNewWorkBranch,
  onFollowNewWorkBranchChange,
  selectedLocalVersion,
  onSelectedLocalVersionChange,
  runningAction,
  onRoutineSubmit,
  onSaveWorkBranch,
  onAction,
  onActivateLocalVersion,
}: RotinaTabProps) {
  const [scenarioExpanded, setScenarioExpanded] = useState(false);
  const [advancedOpen, setAdvancedOpen] = useState(false);

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 lg:grid-rows-[auto_auto] lg:content-start">
      <section
        className={`rounded-xl border px-4 py-3 shadow-sm ${scenarioToneMap[dailyStatus.scenario]}`}
        aria-label="Cenario do dia"
      >
        <div className="flex items-start gap-3">
          <div className="min-w-0 flex-1">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Leitura atual</p>
            <h2 className="mt-0.5 truncate text-base font-semibold text-ink">{dailyStatus.scenario_title}</h2>
            <p
              className={`mt-0.5 text-sm text-muted ${scenarioExpanded ? "whitespace-pre-line leading-relaxed" : "truncate"}`}
              title={dailyStatus.scenario_message}
            >
              {dailyStatus.scenario_message}
            </p>
          </div>
          {dailyStatus.scenario_message.length > 72 ? (
            <button
              type="button"
              className="shrink-0 rounded-lg px-2 py-1 text-xs font-semibold text-accent hover:bg-white/50"
              onClick={() => setScenarioExpanded((current) => !current)}
            >
              {scenarioExpanded ? "Menos" : "Mais"}
            </button>
          ) : null}
        </div>
      </section>

      <article className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Acoes rapidas</p>
        <h2 className="mt-1 text-base font-semibold text-ink">Primeiro passo do dia</h2>

        <form className="mt-3 space-y-3" onSubmit={(event) => void onRoutineSubmit(event)}>
          <label className="block">
            <span className="mb-1 block text-xs font-semibold text-ink">Canal de atualizacao</span>
            <select
              className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent"
              value={followBranch}
              onChange={(event) => onFollowBranchChange(event.target.value)}
            >
              {dailyStatus.channel_options.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>

          <div className="flex flex-wrap gap-2">
            <button
              className="inline-flex justify-center rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2.5 text-sm font-semibold text-white shadow-sm disabled:opacity-60"
              type="submit"
              disabled={runningAction === "verificar_rotina"}
            >
              {runningAction === "verificar_rotina" ? "Executando..." : "Executar rotina"}
            </button>
            <ActionButton
              label="Iniciar sistema"
              action="iniciar_sistema"
              runningAction={runningAction}
              onClick={onAction}
            />
            <ActionButton label="Parar sistema" action="parar_sistema" runningAction={runningAction} onClick={onAction} subtle />
          </div>
        </form>
      </article>

      <article className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Versao ativa</p>
        <h2 className="mt-1 text-base font-semibold text-ink">{versionId}</h2>
        <p className="mt-1 truncate text-sm text-muted" title={activePathShort}>
          {activePathShort}
        </p>

        {dailyStatus.quick_activate_version ? (
          <div className="mt-3 rounded-lg border border-amber/25 bg-amberSoft p-3">
            <p className="text-xs font-bold uppercase tracking-[0.14em] text-accent">Nova versao preparada</p>
            <p className="mt-1 text-sm font-semibold text-ink">{dailyStatus.quick_activate_version.label}</p>
            <p className="mt-0.5 truncate text-xs text-muted" title={dailyStatus.quick_activate_version.path_short}>
              {dailyStatus.quick_activate_version.path_short}
            </p>
            <button
              type="button"
              className="mt-2 inline-flex justify-center rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2 text-sm font-semibold text-white shadow-sm disabled:opacity-60"
              onClick={() => void onActivateLocalVersion(dailyStatus.quick_activate_version?.value)}
              disabled={runningAction === "ativar_versao_local"}
            >
              {runningAction === "ativar_versao_local" ? "Ativando..." : "Usar nova versao"}
            </button>
          </div>
        ) : null}

        <div className="mt-3 border-t border-line pt-3">
          <button
            type="button"
            className="flex w-full items-center justify-between text-left text-xs font-semibold text-accent"
            aria-expanded={advancedOpen}
            onClick={() => setAdvancedOpen((current) => !current)}
          >
            <span>Modo avancado — trocar versao local</span>
            <span aria-hidden="true">{advancedOpen ? "▲" : "▼"}</span>
          </button>

          {advancedOpen ? (
            <div className="mt-3 flex flex-col gap-2">
              <select
                className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent"
                value={selectedLocalVersion}
                onChange={(event) => onSelectedLocalVersionChange(event.target.value)}
              >
                {dailyStatus.local_versions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.is_active ? `${option.label} (ativa)` : option.label}
                  </option>
                ))}
              </select>
              <button
                type="button"
                className="inline-flex w-fit justify-center rounded-full border border-line bg-slate-50 px-4 py-2 text-sm font-semibold text-ink transition hover:bg-slate-100 disabled:opacity-60"
                onClick={() => void onActivateLocalVersion()}
                disabled={runningAction === "ativar_versao_local" || !selectedLocalVersion}
              >
                {runningAction === "ativar_versao_local" ? "Ativando..." : "Definir como ativa"}
              </button>
            </div>
          ) : null}
        </div>
      </article>

      <article className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Branch de trabalho</p>
        <h2 className="mt-1 text-base font-semibold text-ink">Cadastrar canal no Azure DevOps</h2>

        <form className="mt-3 space-y-3" onSubmit={(event) => void onSaveWorkBranch(event)}>
          <label className="block">
            <span className="mb-1 block text-xs font-semibold text-ink">Nome da branch</span>
            <input
              className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent"
              value={workBranchInput}
              onChange={(event) => onWorkBranchInputChange(event.target.value)}
              placeholder="Ex.: 2026-08-13-ajustes_nape"
            />
          </label>

          <label className="flex items-start gap-2 text-xs text-muted">
            <input
              type="checkbox"
              className="mt-0.5 h-4 w-4 rounded border-line text-accent focus:ring-accent"
              checked={followNewWorkBranch}
              onChange={(event) => onFollowNewWorkBranchChange(event.target.checked)}
            />
            <span>Usar como canal de atualizacao hoje</span>
          </label>

          <button
            type="submit"
            className="inline-flex justify-center rounded-full border border-line bg-slate-50 px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-100 disabled:opacity-60"
            disabled={runningAction === "salvar_branch_trabalho" || !workBranchInput.trim()}
          >
            {runningAction === "salvar_branch_trabalho" ? "Salvando..." : "Salvar branch"}
          </button>
        </form>
      </article>
    </div>
  );
}
