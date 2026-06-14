"use client";

import { Sidebar } from "@/components/layout/Sidebar";
import { TableWorkspaceHeader } from "@/components/layout/TableWorkspaceHeader";
import { TableExplorer } from "@/components/tables/TableExplorer";
import { TableDetail } from "@/components/tables/TableDetail";
import { RulesPanel } from "@/components/rules/RulesPanel";
import { ValidationDashboard } from "@/components/validations/ValidationDashboard";
import { useAppStore } from "@/store/app-store";

export default function Home() {
  const { selectedSource, selectedTable, workspaceTab } = useAppStore();
  const inTableWorkspace = !!(selectedSource && selectedTable);

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <Sidebar />
      <main className="flex-1 flex flex-col overflow-hidden">
        {inTableWorkspace && <TableWorkspaceHeader />}
        <div className="flex-1 overflow-y-auto">
          {!inTableWorkspace ? (
            <TableExplorer />
          ) : workspaceTab === "overview" ? (
            <TableDetail
              sourceId={selectedSource!.id}
              tableName={selectedTable!.table_name}
              embedded
            />
          ) : workspaceTab === "rules" ? (
            <RulesPanel embedded />
          ) : (
            <ValidationDashboard embedded />
          )}
        </div>
      </main>
    </div>
  );
}
