import { create } from "zustand";
import type { DataSource, TableListItem } from "@/types";

export type WorkspaceTab = "overview" | "rules" | "validations";

interface AppState {
  selectedSource: DataSource | null;
  selectedTable: TableListItem | null;
  workspaceTab: WorkspaceTab;
  setSelectedSource: (source: DataSource | null) => void;
  setSelectedTable: (table: TableListItem | null, tab?: WorkspaceTab) => void;
  setWorkspaceTab: (tab: WorkspaceTab) => void;
  clearTable: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  selectedSource: null,
  selectedTable: null,
  workspaceTab: "overview",
  setSelectedSource: (source) =>
    set({ selectedSource: source, selectedTable: null, workspaceTab: "overview" }),
  setSelectedTable: (table, tab = "overview") =>
    set({ selectedTable: table, workspaceTab: tab }),
  setWorkspaceTab: (tab) => set({ workspaceTab: tab }),
  clearTable: () => set({ selectedTable: null, workspaceTab: "overview" }),
}));
