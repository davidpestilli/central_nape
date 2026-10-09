import type { ButtonHTMLAttributes, ReactNode } from "react";

interface TooltipButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  disabledReason?: string;
  primary?: boolean;
  children: ReactNode;
}

export function TooltipButton({
  disabledReason,
  primary = false,
  disabled,
  children,
  className = "",
  ...props
}: TooltipButtonProps) {
  const baseClass = primary
    ? "inline-flex justify-center rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2 text-sm font-semibold text-white shadow-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 disabled:opacity-60"
    : "inline-flex justify-center rounded-full border border-line bg-slate-50 px-4 py-2 text-sm font-semibold text-ink transition hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 disabled:opacity-60";

  const button = (
    <button {...props} disabled={disabled} className={`${baseClass} ${className}`}>
      {children}
    </button>
  );

  if (disabled && disabledReason) {
    return (
      <span title={disabledReason} className="inline-flex cursor-not-allowed">
        <span className="pointer-events-none">{button}</span>
      </span>
    );
  }

  return button;
}
