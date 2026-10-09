import { ActionButton } from "../ui/ActionButton";

interface OtpTabProps {
  otpUrl: string;
  runningAction: string | null;
  onAction: (action: string) => Promise<void>;
}

export function OtpTab({ otpUrl, runningAction, onAction }: OtpTabProps) {
  return (
    <div className="flex min-h-0 flex-col gap-3 lg:max-h-[calc(100vh-7.5rem)] lg:h-full">
      <section className="shrink-0 rounded-xl border border-line bg-panel p-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">OTP local</p>
            <h2 className="mt-0.5 text-base font-semibold text-ink">Acesso ao painel de autenticao</h2>
            <p className="mt-1 break-all text-xs text-muted">{otpUrl}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <ActionButton
              label="Iniciar OTP no navegador"
              action="abrir_otp"
              runningAction={runningAction}
              onClick={onAction}
            />
            <a
              className="inline-flex items-center justify-center rounded-full border border-line bg-slate-50 px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
              href={otpUrl}
              target="_blank"
              rel="noreferrer"
            >
              Abrir em nova guia
            </a>
          </div>
        </div>
      </section>

      <section className="flex min-h-[360px] flex-1 flex-col overflow-hidden rounded-xl border border-line bg-panel p-3 shadow-sm">
        <div className="mb-2 flex shrink-0 items-center justify-between gap-2">
          <h2 className="text-sm font-semibold text-ink">Painel OTP</h2>
          <span className="text-xs text-muted">Pre-visualizacao local</span>
        </div>
        <iframe className="min-h-0 w-full flex-1 rounded-lg border border-line bg-white" src={otpUrl} title="Painel OTP local" />
      </section>
    </div>
  );
}
