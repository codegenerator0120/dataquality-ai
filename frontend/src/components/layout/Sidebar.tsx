"use client";
import { Database, Shield, BarChart3, Plus, ChevronRight, LayoutGrid } from "lucide-react";
import { cn } from "@/lib/utils";
import { useAppStore, type WorkspaceTab } from "@/store/app-store";
import { useState, useEffect } from "react";
import { AddDataSourceDialog } from "@/components/shared/AddDataSourceDialog";
import { useQuery } from "@tanstack/react-query";
import { dataSources } from "@/services/api";

const WORKSPACE_SHORTCUTS: { id: WorkspaceTab; label: string; icon: React.ReactNode }[] = [
  { id: "overview", label: "Overview", icon: <LayoutGrid className="w-3.5 h-3.5" /> },
  { id: "rules", label: "Quality Rules", icon: <Shield className="w-3.5 h-3.5" /> },
  { id: "validations", label: "Validations", icon: <BarChart3 className="w-3.5 h-3.5" /> },
];

export function Sidebar() {
  const {
    selectedSource,
    selectedTable,
    workspaceTab,
    setSelectedSource,
    setWorkspaceTab,
    clearTable,
  } = useAppStore();
  const [showAddSource, setShowAddSource] = useState(false);

  const { data: sources = [] } = useQuery({
    queryKey: ["data-sources"],
    queryFn: dataSources.list,
  });

  useEffect(() => {
    if (!selectedSource && sources.length > 0) {
      setSelectedSource(sources[0]);
    }
  }, [sources, selectedSource, setSelectedSource]);

  return (
    <aside className="w-56 flex-shrink-0 border-r bg-background flex flex-col h-full">
      <div className="p-4 border-b">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-md bg-primary flex items-center justify-center">
            <Shield className="w-4 h-4 text-primary-foreground" />
          </div>
          <div>
            <div className="text-sm font-semibold">DataQuality</div>
            <div className="text-[10px] text-muted-foreground">PostgreSQL</div>
          </div>
        </div>
      </div>

      <nav className="p-2 flex-1 overflow-y-auto">
        <button
          onClick={() => clearTable()}
          className={cn(
            "w-full flex items-center gap-2.5 px-3 py-2 rounded-md text-sm transition-colors",
            !selectedTable
              ? "bg-secondary text-foreground font-medium"
              : "text-muted-foreground hover:text-foreground hover:bg-secondary/50"
          )}
        >
          <Database className="w-4 h-4" />
          Table Explorer
        </button>

        {selectedTable && (
          <div className="mt-4">
            <div className="px-3 mb-1.5">
              <span className="text-[11px] font-medium text-muted-foreground uppercase tracking-wider">
                Current table
              </span>
            </div>
            <div className="mx-1 mb-2 p-2 rounded-md bg-secondary/50 border border-border/50">
              <div className="text-xs font-medium truncate">{selectedTable.table_name}</div>
              <div className="text-[10px] text-muted-foreground truncate">{selectedSource?.name}</div>
            </div>
            <div className="space-y-0.5">
              {WORKSPACE_SHORTCUTS.map((item) => (
                <button
                  key={item.id}
                  onClick={() => setWorkspaceTab(item.id)}
                  className={cn(
                    "w-full flex items-center gap-2 px-3 py-1.5 rounded-md text-xs transition-colors",
                    workspaceTab === item.id
                      ? "bg-secondary text-foreground font-medium"
                      : "text-muted-foreground hover:text-foreground hover:bg-secondary/50"
                  )}
                >
                  {item.icon}
                  {item.label}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="mt-6">
          <div className="flex items-center justify-between px-3 mb-1">
            <span className="text-[11px] font-medium text-muted-foreground uppercase tracking-wider">
              Sources
            </span>
            <button
              onClick={() => setShowAddSource(true)}
              className="text-muted-foreground hover:text-foreground transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
            </button>
          </div>

          {sources.length === 0 ? (
            <button
              onClick={() => setShowAddSource(true)}
              className="w-full text-left px-3 py-2 text-xs text-muted-foreground hover:text-foreground border border-dashed border-border rounded-md transition-colors"
            >
              + Connect a database
            </button>
          ) : (
            <div className="space-y-0.5">
              {sources.map((source) => (
                <button
                  key={source.id}
                  onClick={() => {
                    setSelectedSource(source);
                    clearTable();
                  }}
                  className={cn(
                    "w-full flex items-center gap-2 px-3 py-1.5 rounded-md text-xs transition-colors group",
                    selectedSource?.id === source.id
                      ? "bg-secondary text-foreground font-medium"
                      : "text-muted-foreground hover:text-foreground hover:bg-secondary/50"
                  )}
                >
                  <div
                    className={cn(
                      "w-1.5 h-1.5 rounded-full flex-shrink-0",
                      source.is_active ? "bg-emerald-500" : "bg-gray-300"
                    )}
                  />
                  <span className="truncate flex-1 text-left">{source.name}</span>
                  <ChevronRight className="w-3 h-3 opacity-0 group-hover:opacity-100 flex-shrink-0" />
                </button>
              ))}
            </div>
          )}
        </div>
      </nav>

      <div className="p-3 border-t">
        <div className="text-[10px] text-muted-foreground text-center">
          Rule suggestions · Pandas checks
        </div>
      </div>

      <AddDataSourceDialog open={showAddSource} onClose={() => setShowAddSource(false)} />
    </aside>
  );
}
