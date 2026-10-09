import type { AppTab } from "../constants/tabs";
import { tabs } from "../constants/tabs";

const VALID_TAB_IDS = new Set<string>(tabs.map((tab) => tab.id));

export function isAppTab(value: string | null): value is AppTab {
  return value !== null && VALID_TAB_IDS.has(value);
}

export function getTabFromUrl(): AppTab {
  const tab = new URLSearchParams(window.location.search).get("tab");
  return isAppTab(tab) ? tab : "rotina";
}

export function setTabInUrl(tab: AppTab): void {
  const url = new URL(window.location.href);
  url.searchParams.set("tab", tab);
  window.history.replaceState(window.history.state, "", url);
}

export function subscribeToTabUrlChanges(onTabChange: (tab: AppTab) => void): () => void {
  const handler = () => {
    onTabChange(getTabFromUrl());
  };

  window.addEventListener("popstate", handler);
  return () => {
    window.removeEventListener("popstate", handler);
  };
}
