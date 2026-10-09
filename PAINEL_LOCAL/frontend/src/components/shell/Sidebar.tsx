import type { AppTab } from "../../constants/tabs";
import { tabs } from "../../constants/tabs";

interface SidebarProps {
  activeTab: AppTab;
  open: boolean;
  onTabChange: (tab: AppTab) => void;
  onClose: () => void;
}

export function Sidebar({ activeTab, open, onTabChange, onClose }: SidebarProps) {
  return (
    <>
      {open ? (
        <button
          type="button"
          className="fixed inset-0 z-40 bg-slate-900/30 xl:hidden"
          aria-label="Fechar menu de navegacao"
          onClick={onClose}
        />
      ) : null}

      <aside
        id="app-sidebar"
        className={`fixed inset-y-0 left-0 z-50 flex w-64 min-h-0 flex-col border-r border-line/80 bg-white/95 backdrop-blur transition-transform duration-200 motion-reduce:transition-none xl:relative xl:z-auto xl:w-60 xl:translate-x-0 xl:bg-white/90 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
        aria-label="Navegacao principal"
      >
        <div className="flex shrink-0 items-start justify-between px-5 py-5">
          <div>
            <span className="text-xs font-bold uppercase tracking-[0.18em] text-accent">NAPE_LOCAL</span>
            <h1 className="mt-2 font-display text-2xl font-semibold leading-tight text-ink">Central Operacional</h1>
          </div>
          <button
            type="button"
            className="rounded-lg p-2 text-muted transition hover:bg-slate-100 hover:text-ink xl:hidden"
            aria-label="Fechar menu"
            onClick={onClose}
          >
            ✕
          </button>
        </div>

        <nav className="min-h-0 flex-1 overflow-y-auto px-4 pb-4 xl:px-5" aria-label="Abas do painel">
          <ul className="grid list-none gap-1.5 p-0 m-0">
            {tabs.map((tab) => (
              <li key={tab.id}>
              <button
                type="button"
                aria-current={activeTab === tab.id ? "page" : undefined}
                className={`rounded-xl px-3 py-2.5 text-left text-sm font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 ${
                  activeTab === tab.id
                    ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm"
                    : "text-muted hover:bg-slate-50 hover:text-ink"
                }`}
                onClick={() => onTabChange(tab.id)}
              >
                {tab.label}
              </button>
              </li>
            ))}
          </ul>
        </nav>
      </aside>
    </>
  );
}
