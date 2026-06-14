"use client";

import { ArrowLeft, BarChart3, Database, Shield } from "lucide-react";
import { cn } from "@/lib/utils";
import { useAppStore, type WorkspaceTab } from "@/store/app-store";

const TABS: { id: WorkspaceTab; label: string; icon: React.ReactNode }[] = [
  { id: "overview", label: "Overview", icon: <Database className="w-3.5 h-3.5" /> },
  { id: "rules", label: "Quality Rules", icon: <Shield className="w-3.5 h-3.5" /> },
  { id: "validations", label: "Validations", icon: <BarChart3 className="w-3.5 h-3.5" /> },
];

export function TableWorkspaceHeader() {
  const { selectedSource, selectedTable, workspaceTab, setWorkspaceTab, clearTable } = useAppStore();

  if (!selectedSource || !selectedTable) return null;

  return (
    <div className="border-b bg-background/95 backdrop-blur sticky top-0 z-10">
      <div className="px-6 py-4 max-w-6xl mx-auto">
        <div className="flex items-center gap-3 mb-3">
          <button
            onClick={clearTable}
            className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            All tables
          </button>
          <span className="text-muted-foreground">/</span>
          <span className="text-xs text-muted-foreground">{selectedSource.name}</span>
        </div>

        <div className="flex items-center justify-between gap-4">
          <div>
            <h1 className="text-lg font-semibold">{selectedTable.table_name}</h1>
            <p className="text-xs text-muted-foreground mt-0.5">
              Rules and validations for this table.
            </p>
          </div>
        </div>

        <div className="flex gap-1 mt-4">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setWorkspaceTab(tab.id)}
              className={cn(
                "inline-flex items-center gap-1.5 px-3 py-2 rounded-md text-sm transition-colors",
                workspaceTab === tab.id
                  ? "bg-secondary text-foreground font-medium"
                  : "text-muted-foreground hover:text-foreground hover:bg-secondary/50"
              )}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
