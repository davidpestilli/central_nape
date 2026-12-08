import { useState } from "react";
import { PrDescriptionPreview } from "../../utils/prDescriptionPreview";

type PrDescriptionMode = "editar" | "preview";

export function PrDescriptionField({
  value,
  onChange,
}: {
  value: string;
  onChange: (value: string) => void;
}) {
  const [mode, setMode] = useState<PrDescriptionMode>("editar");

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <label htmlFor="pr-description" className="text-xs font-semibold text-ink">
          Descricao do PR
        </label>
        <div className="flex gap-1 rounded-full border border-line bg-slate-50 p-0.5 text-xs font-semibold">
          <button
            type="button"
            className={`rounded-full px-3 py-1 transition ${
              mode === "editar" ? "bg-white text-ink shadow-sm" : "text-muted hover:text-ink"
            }`}
            onClick={() => setMode("editar")}
          >
            Editar
          </button>
          <button
            type="button"
            className={`rounded-full px-3 py-1 transition ${
              mode === "preview" ? "bg-white text-ink shadow-sm" : "text-muted hover:text-ink"
            }`}
            onClick={() => setMode("preview")}
          >
            Preview (Markdown)
          </button>
        </div>
      </div>

      <p className="text-[11px] text-muted">
        O Azure DevOps interpreta esta caixa como Markdown (titulos ##, listas, checklists - [ ]). O preview
        aproxima a leitura no PR; cole o template completo sem converter para HTML.
      </p>

      {mode === "editar" ? (
        <textarea
          id="pr-description"
          rows={14}
          spellCheck={false}
          className="w-full resize-y rounded-lg border border-line bg-white px-3 py-2 font-mono text-[13px] leading-relaxed text-ink outline-none transition focus:border-accent"
          value={value}
          placeholder={"## Summary\n- Item...\n\n## Test plan\n- [ ] Passo..."}
          onChange={(event) => onChange(event.target.value)}
        />
      ) : (
        <div
          id="pr-description"
          className="min-h-[14rem] rounded-lg border border-line bg-white px-3 py-2"
          aria-label="Pre-visualizacao da descricao do PR"
        >
          <PrDescriptionPreview markdown={value} />
        </div>
      )}
    </div>
  );
}
