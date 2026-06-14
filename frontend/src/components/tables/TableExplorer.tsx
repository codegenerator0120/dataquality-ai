"use client";
import { useAppStore } from "@/store/app-store";
import { useQuery } from "@tanstack/react-query";
import { tables } from "@/services/api";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { formatNumber, formatDate } from "@/lib/utils";
import { Database, Table2, ChevronRight, RefreshCw } from "lucide-react";
import { useState } from "react";
import { AddDataSourceDialog } from "@/components/shared/AddDataSourceDialog";

export function TableExplorer() {
  const { selectedSource, setSelectedTable } = useAppStore();
  const [showAdd, setShowAdd] = useState(false);

  const tablesQuery = useQuery({
    queryKey: ["tables", selectedSource?.id],
    queryFn: () => tables.list(selectedSource!.id),
    enabled: !!selectedSource,
  });

  if (!selectedSource) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-5 text-center px-8">
        <div className="w-16 h-16 rounded-2xl bg-muted flex items-center justify-center">
          <Database className="w-8 h-8 text-muted-foreground" />
        </div>
        <div>
          <h2 className="font-semibold text-base">No database connected</h2>
          <p className="text-sm text-muted-foreground mt-1 max-w-sm">
            Connect a PostgreSQL database to browse tables and add rules.
          </p>
        </div>
        <button
          onClick={() => setShowAdd(true)}
          className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 transition-colors"
        >
          <Database className="w-4 h-4" />
          Connect Database
        </button>
        <AddDataSourceDialog open={showAdd} onClose={() => setShowAdd(false)} />
      </div>
    );
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-lg font-semibold">{selectedSource.name}</h1>
          <p className="text-sm text-muted-foreground mt-0.5">
            {tablesQuery.data?.total ?? "—"} tables
          </p>
        </div>
        <button
          onClick={() => tablesQuery.refetch()}
          disabled={tablesQuery.isFetching}
          className="flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${tablesQuery.isFetching ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {tablesQuery.isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-14 w-full" />
          ))}
        </div>
      ) : tablesQuery.isError ? (
        <div className="p-6 text-center border border-destructive/20 rounded-lg bg-destructive/5">
          <p className="text-sm text-destructive font-medium">Failed to load tables</p>
          <p className="text-xs text-muted-foreground mt-1">{(tablesQuery.error as Error).message}</p>
        </div>
      ) : tablesQuery.data?.tables.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 gap-3 text-center">
          <Table2 className="w-8 h-8 text-muted-foreground" />
          <p className="text-sm font-medium">No user tables found</p>
          <p className="text-xs text-muted-foreground max-w-md">
            Use <code className="bg-muted px-1 rounded">postgresql://postgres:postgres@postgres:5432/dataquality</code> with
            Docker Compose. Avoid <code className="bg-muted px-1 rounded">localhost</code> in the connection string.
          </p>
          <p className="text-xs text-muted-foreground">
            Expected: demo_customers, demo_orders, demo_employees, demo_events
          </p>
        </div>
      ) : (
        <div className="border rounded-lg overflow-hidden divide-y">
          {tablesQuery.data?.tables.map((table) => (
            <button
              key={table.table_name}
              onClick={() => setSelectedTable(table)}
              className="w-full flex items-center gap-4 px-5 py-4 hover:bg-muted/40 transition-colors text-left group"
            >
              <div className="w-8 h-8 rounded-md bg-secondary flex items-center justify-center flex-shrink-0">
                <Table2 className="w-4 h-4 text-muted-foreground" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="font-medium text-sm">{table.table_name}</div>
                <div className="text-xs text-muted-foreground mt-0.5">
                  {table.column_count != null ? `${table.column_count} columns` : "—"}
                  {table.row_count != null ? ` · ${formatNumber(table.row_count)} rows` : ""}
                </div>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                {table.last_validated_at && (
                  <span className="text-[11px] text-muted-foreground hidden sm:block">
                    Validated {formatDate(table.last_validated_at)}
                  </span>
                )}
                {table.has_rules && <Badge variant="info">Has Rules</Badge>}
                <ChevronRight className="w-4 h-4 text-muted-foreground group-hover:text-foreground transition-colors" />
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
