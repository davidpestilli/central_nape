import type { FormEvent } from "react";
import type { AzureCredentialStatus, GitCredentialStatus, RuntimeConfigStatus } from "../../types";
import { Field } from "../ui/Field";

type SiteDraft = { enabled: boolean; credential: string };

interface ConfigTabProps {
  runtimeConfig: RuntimeConfigStatus;
  gitCredential: GitCredentialStatus;
  azureCredentials: AzureCredentialStatus;
  siteState: Record<string, SiteDraft>;
  gitPat: string;
  azureTenantId: string;
  azureClientId: string;
  azureClientSecret: string;
  runningAction: string | null;
  onGitPatChange: (value: string) => void;
  onAzureTenantIdChange: (value: string) => void;
  onAzureClientIdChange: (value: string) => void;
  onAzureClientSecretChange: (value: string) => void;
  onSiteEnabledChange: (siteName: string, enabled: boolean) => void;
  onSiteCredentialChange: (siteName: string, credential: string) => void;
  onSaveGitCredential: (event: FormEvent) => void;
  onTestGitCredential: () => void;
  onSaveAzureCredential: (event: FormEvent) => void;
  onSaveRuntimeConfig: (event: FormEvent) => void;
}

const inputClass =
  "w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent";

function CredentialStatus({ configured, value }: { configured: boolean; value: string }) {
  return (
    <span className={`rounded-full px-2.5 py-1 text-[10px] font-semibold ${configured ? "bg-accentSoft text-accent" : "bg-amberSoft text-ink"}`}>
      {configured ? value : "Nao configurada"}
    </span>
  );
}

export function ConfigTab({
  runtimeConfig,
  gitCredential,
  azureCredentials,
  siteState,
  gitPat,
  azureTenantId,
  azureClientId,
  azureClientSecret,
  runningAction,
  onGitPatChange,
  onAzureTenantIdChange,
  onAzureClientIdChange,
  onAzureClientSecretChange,
  onSiteEnabledChange,
  onSiteCredentialChange,
  onSaveGitCredential,
  onTestGitCredential,
  onSaveAzureCredential,
  onSaveRuntimeConfig,
}: ConfigTabProps) {
  const enabledSiteCount = runtimeConfig.sites.filter((site) => siteState[site.site_name]?.enabled).length;

  return (
    <div className="flex min-h-0 flex-col gap-3">
      <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Configuracao local</p>
            <h2 className="mt-0.5 text-base font-semibold text-ink">
              {runtimeConfig.exists ? runtimeConfig.path_label : "Arquivo de configuracao nao encontrado"}
            </h2>
            <p className="mt-1 break-all text-xs text-muted">{runtimeConfig.config_path_short}</p>
          </div>
          <span className={`rounded-full px-3 py-1.5 text-xs font-semibold ${runtimeConfig.exists ? "bg-accentSoft text-accent" : "bg-dangerSoft text-danger"}`}>
            {runtimeConfig.exists ? `${enabledSiteCount} sites ativos` : "Indisponivel"}
          </span>
        </div>
      </section>

      <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Execucao do robo</p>
            <h2 className="mt-0.5 text-sm font-semibold text-ink">Sites e credenciais do config.ini</h2>
          </div>
          <span className="text-xs text-muted">Ative somente os sites necessarios para a rotina.</span>
        </div>

        {runtimeConfig.exists ? (
          <form className="mt-3 space-y-3" onSubmit={(event) => onSaveRuntimeConfig(event)}>
            <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
              {runtimeConfig.sites.map((site) => (
                <label
                  key={site.site_name}
                  className="flex items-center justify-between gap-3 rounded-lg border border-line bg-white px-3 py-2.5"
                >
                  <span className="min-w-0">
                    <strong className="block text-sm text-ink">{site.site_name}</strong>
                    <small className="block truncate text-xs text-muted">
                      {site.credential_key ? `Credencial: ${site.credential_key}` : "Sem credencial dedicada"}
                    </small>
                  </span>
                  <input
                    type="checkbox"
                    checked={siteState[site.site_name]?.enabled ?? false}
                    onChange={(event) => onSiteEnabledChange(site.site_name, event.target.checked)}
                    aria-label={`Ativar site ${site.site_name}`}
                  />
                </label>
              ))}
            </div>

            {runtimeConfig.sites.some((site) => site.credential_key && siteState[site.site_name]?.enabled) ? (
              <details className="rounded-lg border border-line bg-white">
                <summary className="cursor-pointer px-3 py-2.5 text-xs font-semibold text-accent">
                  Editar credenciais dos sites ativos
                </summary>
                <div className="grid gap-3 border-t border-line p-3 sm:grid-cols-2">
                  {runtimeConfig.sites
                    .filter((site) => site.credential_key && siteState[site.site_name]?.enabled)
                    .map((site) => (
                      <label key={site.site_name} className="block">
                        <span className="mb-1 block text-xs font-semibold text-ink">
                          {site.site_name} — [credenciais] {site.credential_key}
                        </span>
                        <textarea
                          className={inputClass}
                          rows={3}
                          value={siteState[site.site_name]?.credential ?? ""}
                          onChange={(event) => onSiteCredentialChange(site.site_name, event.target.value)}
                          placeholder="usuario;senha ou kv:nome-do-segredo"
                          autoComplete="off"
                        />
                      </label>
                    ))}
                </div>
              </details>
            ) : null}

            <button
              className="rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2.5 text-sm font-semibold text-white shadow-sm disabled:opacity-60"
              type="submit"
              disabled={runningAction === "save_runtime"}
            >
              {runningAction === "save_runtime" ? "Salvando..." : "Salvar configuracao dos sites"}
            </button>
          </form>
        ) : (
          <p className="mt-3 rounded-lg border border-danger/20 bg-dangerSoft px-3 py-2 text-xs text-danger">
            O arquivo ativo nao esta disponivel para edicao.
          </p>
        )}
      </section>

      <div className="grid gap-3 xl:grid-cols-2">
        <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Git / Azure DevOps</p>
              <h2 className="mt-0.5 text-sm font-semibold text-ink">Credencial de acesso aos canais remotos</h2>
            </div>
            <CredentialStatus configured={gitCredential.is_configured} value={gitCredential.masked_value} />
          </div>
          <p className="mt-2 text-xs text-muted">
            Variavel local: <strong className="text-ink">{gitCredential.variable_name}</strong>
          </p>
          <form className="mt-3 space-y-2" onSubmit={(event) => onSaveGitCredential(event)}>
            <label className="block">
              <span className="mb-1 block text-xs font-semibold text-ink">Nova credencial Git</span>
              <textarea
                className={inputClass}
                rows={3}
                value={gitPat}
                onChange={(event) => onGitPatChange(event.target.value)}
                placeholder="Cole a credencial gerada no Azure DevOps"
                autoComplete="off"
              />
            </label>
            <div className="flex flex-wrap gap-2">
              <button
                className="rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2.5 text-sm font-semibold text-white shadow-sm disabled:opacity-60"
                type="submit"
                disabled={runningAction === "save_git"}
              >
                {runningAction === "save_git" ? "Salvando..." : "Salvar credencial"}
              </button>
              <button
                className="rounded-full border border-line bg-slate-50 px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-100 disabled:opacity-60"
                type="button"
                onClick={onTestGitCredential}
                disabled={runningAction === "test_git"}
              >
                {runningAction === "test_git" ? "Testando..." : "Testar atual"}
              </button>
            </div>
          </form>
        </section>

        <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Azure</p>
            <h2 className="mt-0.5 text-sm font-semibold text-ink">Credenciais da integracao</h2>
          </div>
          <div className="mt-3 grid gap-2 sm:grid-cols-3">
            {azureCredentials.items.map((item) => (
              <div key={item.variable_name} className="flex min-w-0 flex-col gap-1 rounded-lg border border-line bg-white px-2.5 py-2">
                <strong className="break-all text-[10px] text-ink">{item.variable_name}</strong>
                <CredentialStatus configured={item.is_configured} value={item.masked_value} />
              </div>
            ))}
          </div>
          <form className="mt-3 space-y-2" onSubmit={(event) => onSaveAzureCredential(event)}>
            <div className="grid gap-2 sm:grid-cols-2">
              <Field label="AZURE_TENANT_ID" value={azureTenantId} onChange={onAzureTenantIdChange} placeholder="Tenant ID" />
              <Field label="AZURE_CLIENT_ID" value={azureClientId} onChange={onAzureClientIdChange} placeholder="Client ID" />
            </div>
            <label className="block">
              <span className="mb-1 block text-xs font-semibold text-ink">AZURE_CLIENT_SECRET</span>
              <textarea
                className={inputClass}
                rows={2}
                value={azureClientSecret}
                onChange={(event) => onAzureClientSecretChange(event.target.value)}
                placeholder="Client secret"
                autoComplete="new-password"
              />
            </label>
            <button
              className="rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2.5 text-sm font-semibold text-white shadow-sm disabled:opacity-60"
              type="submit"
              disabled={runningAction === "save_azure"}
            >
              {runningAction === "save_azure" ? "Salvando..." : "Salvar credenciais Azure"}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
