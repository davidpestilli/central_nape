import { useCallback, useEffect, useState, type ReactNode } from "react";
import type { ActionFeedback } from "../../types";
import type { AppTab } from "../../constants/tabs";
import { Toast } from "../ui/Toast";
import { Sidebar } from "./Sidebar";
import { StatusBar } from "./StatusBar";

type StatusTone = "ok" | "warning" | "error";

interface AppShellProps {
  activeTab: AppTab;
  onTabChange: (tab: AppTab) => void;
  healthOk: boolean;
  workerStatus: StatusTone;
  workerText: string;
  versionId: string;
  branchName: string | null;
  toast: ActionFeedback | null;
  onDismissToast: () => void;
  children: ReactNode;
}

export function AppShell({
  activeTab,
  onTabChange,
  healthOk,
  workerStatus,
  workerText,
  versionId,
  branchName,
  toast,
  onDismissToast,
  children,
}: AppShellProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const handleTabChange = useCallback(
    (tab: AppTab) => {
      onTabChange(tab);
      setSidebarOpen(false);
    },
    [onTabChange],
  );

  useEffect(() => {
    if (!sidebarOpen) {
      return;
    }

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setSidebarOpen(false);
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [sidebarOpen]);

  useEffect(() => {
    const media = window.matchMedia("(min-width: 1280px)");
    const closeOnDesktop = () => {
      if (media.matches) {
        setSidebarOpen(false);
      }
    };

    closeOnDesktop();
    media.addEventListener("change", closeOnDesktop);
    return () => {
      media.removeEventListener("change", closeOnDesktop);
    };
  }, []);

  return (
    <div className="h-screen overflow-hidden bg-shell text-ink">
      <div className="mx-auto flex h-full max-w-[1680px]">
        <Sidebar
          activeTab={activeTab}
          open={sidebarOpen}
          onTabChange={handleTabChange}
          onClose={() => setSidebarOpen(false)}
        />

        <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
          <StatusBar
            healthOk={healthOk}
            workerStatus={workerStatus}
            workerText={workerText}
            versionId={versionId}
            branchName={branchName}
            onOpenBranching={() => handleTabChange("branching")}
            onOpenMonitor={() => handleTabChange("monitoramento")}
            onMenuToggle={() => setSidebarOpen((current) => !current)}
            menuExpanded={sidebarOpen}
          />

          <main id="main-content" className="min-h-0 flex-1 overflow-y-auto px-4 py-5 sm:px-6 xl:px-8" tabIndex={-1}>
            {children}
          </main>
        </div>
      </div>

      <Toast feedback={toast} onDismiss={onDismissToast} />
    </div>
  );
}
