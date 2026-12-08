export function PrReviewersField({
  reviewers,
  defaultReviewers,
  onRemove,
  onRestoreDefaults,
}: {
  reviewers: string[];
  defaultReviewers: string[];
  onRemove: (email: string) => void;
  onRestoreDefaults: () => void;
}) {
  if (!defaultReviewers.length && !reviewers.length) {
    return null;
  }

  const missingDefaults = defaultReviewers.filter((email) => !reviewers.includes(email));

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs font-semibold text-ink">Revisores deste PR</p>
        {missingDefaults.length ? (
          <button
            type="button"
            className="text-[11px] font-semibold text-accent hover:underline"
            onClick={() => onRestoreDefaults()}
          >
            Restaurar padrao ({defaultReviewers.length})
          </button>
        ) : null}
      </div>
      <p className="mt-0.5 text-[11px] text-muted">Remova quem nao deve revisar neste PR; os tres aparecem por padrao em cada abertura.</p>
      <ul className="mt-2 flex flex-wrap gap-2">
        {reviewers.map((email) => (
          <li
            key={email}
            className="inline-flex items-center gap-1 rounded-full border border-line bg-slate-50 pl-2.5 pr-1 py-1 text-[11px] text-ink"
          >
            <span>{email}</span>
            <button
              type="button"
              className="inline-flex h-5 w-5 items-center justify-center rounded-full text-muted transition hover:bg-slate-200 hover:text-ink"
              aria-label={`Remover revisor ${email}`}
              title="Remover deste PR"
              onClick={() => onRemove(email)}
            >
              ×
            </button>
          </li>
        ))}
        {!reviewers.length ? (
          <li className="text-[11px] text-muted">Nenhum revisor selecionado — o PR sera criado sem revisores.</li>
        ) : null}
      </ul>
    </div>
  );
}
