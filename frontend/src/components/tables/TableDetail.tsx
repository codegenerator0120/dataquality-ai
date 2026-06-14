"use client";
import { useQuery } from "@tanstack/react-query";
import { tables } from "@/services/api";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { ColumnInfo } from "@/types";
import { Key, Link, Shield, BarChart3 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { formatNumber, formatPercent, formatDate } from "@/lib/utils";
import { useState } from "react";
import { useAppStore } from "@/store/app-store";

interface Props {
  sourceId: string;
  tableName: string;
  embedded?: boolean;
}

export function TableDetail({ sourceId, tableName, embedded }: Props) {
  const [activeTab, setActiveTab] = useState<"schema" | "sample" | "stats">("schema");
  const { setWorkspaceTab } = useAppStore();

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["table-detail", sourceId, tableName],
    queryFn: () => tables.detail(sourceId, tableName),
    staleTime: 60 * 1000,
  });

  const semanticBadge = (col: ColumnInfo) => {
    if (!col.semantic_type) return null;
    const labels: Record<string, string> = {
      email: "Email", phone: "Phone", url: "URL", identifier: "ID",
      timestamp: "Timestamp", currency: "Currency", enum: "Enum", percentage: "%",
    };
    return <Badge variant="info" className="text-[10px] px-1.5 py-0">{labels[col.semantic_type] ?? col.semantic_type}</Badge>;
  };

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {!embedded && (
        <div className="flex items-center gap-2 mb-6">
          <h1 className="text-lg font-semibold">{tableName}</h1>
          {data && <Badge variant="secondary">{formatNumber(data.stats.row_count)} rows</Badge>}
        </div>
      )}

      {embedded && data && (
        <div className="flex flex-wrap items-center gap-2 mb-5">
          <Badge variant="secondary">{formatNumber(data.stats.row_count)} rows</Badge>
          {data.last_profiled_at && (
            <span className="text-xs text-muted-foreground">
              Profiled {formatDate(data.last_profiled_at)}
            </span>
          )}
          <div className="flex-1" />
          <Button size="sm" variant="outline" onClick={() => setWorkspaceTab("rules")}>
            <Shield className="w-3.5 h-3.5" />
            Quality rules
          </Button>
          <Button size="sm" onClick={() => setWorkspaceTab("validations")}>
            <BarChart3 className="w-3.5 h-3.5" />
            Run validation
          </Button>
        </div>
      )}

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 8 }).map((_, i) => <Skeleton key={i} className="h-10 w-full" />)}
        </div>
      ) : isError ? (
        <div className="p-6 text-center border border-destructive/20 rounded-lg bg-destructive/5">
          <p className="text-sm text-destructive font-medium">Failed to load table details</p>
          <p className="text-xs text-muted-foreground mt-1">{(error as Error).message}</p>
        </div>
      ) : data ? (
        <>
          <div className="grid grid-cols-3 gap-3 mb-5">
            <StatCard label="Rows" value={formatNumber(data.stats.row_count)} />
            <StatCard label="Columns" value={data.stats.column_count.toString()} />
            <StatCard
              label="Nullability"
              value={
                data.stats.column_stats.length > 0
                  ? formatPercent(
                      data.stats.column_stats.reduce((acc, c) => acc + c.null_percent, 0) /
                        data.stats.column_stats.length
                    ) + " avg null"
                  : "—"
              }
            />
          </div>

          <div className="flex gap-1 mb-4 border-b">
            {(["schema", "sample", "stats"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-3 py-2 text-sm capitalize transition-colors border-b-2 -mb-px ${
                  activeTab === tab
                    ? "border-primary text-foreground font-medium"
                    : "border-transparent text-muted-foreground hover:text-foreground"
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          {activeTab === "schema" && (
            <div className="border rounded-lg overflow-hidden">
              <table className="w-full text-sm">
                <thead className="bg-muted/50">
                  <tr>
                    <th className="text-left px-4 py-2.5 text-xs font-medium text-muted-foreground">Column</th>
                    <th className="text-left px-4 py-2.5 text-xs font-medium text-muted-foreground">Type</th>
                    <th className="text-left px-4 py-2.5 text-xs font-medium text-muted-foreground">Flags</th>
                    <th className="text-left px-4 py-2.5 text-xs font-medium text-muted-foreground">Semantic</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {data.columns.map((col) => (
                    <tr key={col.name} className="hover:bg-muted/20">
                      <td className="px-4 py-2.5 font-mono text-xs font-medium flex items-center gap-1.5">
                        {col.primary_key && <Key className="w-3 h-3 text-amber-500 flex-shrink-0" />}
                        {col.foreign_key && <Link className="w-3 h-3 text-blue-500 flex-shrink-0" />}
                        {col.name}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-muted-foreground">{col.data_type}</td>
                      <td className="px-4 py-2.5">
                        <div className="flex gap-1">
                          {!col.nullable && <Badge variant="warning" className="text-[10px] px-1.5 py-0">NOT NULL</Badge>}
                          {col.primary_key && <Badge variant="warning" className="text-[10px] px-1.5 py-0">PK</Badge>}
                          {col.foreign_key && (
                            <Badge variant="info" className="text-[10px] px-1.5 py-0" title={col.foreign_key}>FK</Badge>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-2.5">{semanticBadge(col)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeTab === "sample" && (
            <div className="border rounded-lg overflow-auto max-h-[500px]">
              <table className="w-full text-xs whitespace-nowrap">
                <thead className="bg-muted/50 sticky top-0">
                  <tr>
                    {data.columns.map((col) => (
                      <th key={col.name} className="text-left px-3 py-2.5 font-medium text-muted-foreground border-r last:border-r-0">
                        {col.name}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {data.sample_rows.map((row, i) => (
                    <tr key={i} className="hover:bg-muted/20">
                      {data.columns.map((col) => {
                        const val = row[col.name];
                        return (
                          <td key={col.name} className="px-3 py-2 border-r last:border-r-0 max-w-[200px] truncate font-mono">
                            {val === null || val === undefined ? (
                              <span className="text-muted-foreground italic">null</span>
                            ) : (
                              String(val)
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeTab === "stats" && (
            <div className="border rounded-lg overflow-hidden">
              <table className="w-full text-sm">
                <thead className="bg-muted/50">
                  <tr>
                    <th className="text-left px-4 py-2.5 text-xs font-medium text-muted-foreground">Column</th>
                    <th className="text-right px-4 py-2.5 text-xs font-medium text-muted-foreground">Null %</th>
                    <th className="text-right px-4 py-2.5 text-xs font-medium text-muted-foreground">Distinct</th>
                    <th className="text-right px-4 py-2.5 text-xs font-medium text-muted-foreground">Min</th>
                    <th className="text-right px-4 py-2.5 text-xs font-medium text-muted-foreground">Max</th>
                    <th className="text-right px-4 py-2.5 text-xs font-medium text-muted-foreground">Mean</th>
                    <th className="text-left px-4 py-2.5 text-xs font-medium text-muted-foreground">Samples</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {data.stats.column_stats.map((stat) => (
                    <tr key={stat.column_name} className="hover:bg-muted/20">
                      <td className="px-4 py-2.5 font-mono text-xs font-medium">{stat.column_name}</td>
                      <td className="px-4 py-2.5 text-right text-xs">
                        <span className={stat.null_percent > 20 ? "text-amber-600" : "text-muted-foreground"}>
                          {formatPercent(stat.null_percent)}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 text-right text-xs text-muted-foreground">{formatNumber(stat.distinct_count)}</td>
                      <td className="px-4 py-2.5 text-right text-xs text-muted-foreground font-mono">{stat.min_value?.toString() ?? "—"}</td>
                      <td className="px-4 py-2.5 text-right text-xs text-muted-foreground font-mono">{stat.max_value?.toString() ?? "—"}</td>
                      <td className="px-4 py-2.5 text-right text-xs text-muted-foreground font-mono">{stat.mean_value?.toFixed(2) ?? "—"}</td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground max-w-[200px]">
                        <span className="truncate block">{stat.sample_values.slice(0, 3).join(", ")}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      ) : null}
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="border rounded-lg p-4">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="text-lg font-semibold mt-0.5">{value}</div>
    </div>
  );
}
