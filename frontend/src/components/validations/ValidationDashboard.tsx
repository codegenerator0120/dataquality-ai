"use client";
import { useAppStore } from "@/store/app-store";
import { useQuery, useMutation } from "@tanstack/react-query";
import { validations as validationsApi, rules as rulesApi } from "@/services/api";
import { toast } from "sonner";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { ValidationRun, ValidationResult } from "@/types";
import { Play, RefreshCw, CheckCircle, XCircle, Clock, AlertTriangle, Loader2 } from "lucide-react";
import { useState, useEffect, useMemo } from "react";
import { formatDate, formatNumber, formatPercent } from "@/lib/utils";

export function ValidationDashboard({ embedded }: { embedded?: boolean }) {
  const { selectedSource, selectedTable } = useAppStore();
  const [activeRunId, setActiveRunId] = useState<string | null>(null);

  const acceptedRulesQuery = useQuery({
    queryKey: ["rules", selectedSource!.id, selectedTable!.table_name, "accepted"],
    queryFn: async () => {
      const all = await rulesApi.list(selectedSource!.id, selectedTable!.table_name);
      return all.filter((rule) => rule.status === "accepted" || rule.status === "edited");
    },
    enabled: !!selectedSource && !!selectedTable,
  });

  const runsQuery = useQuery({
    queryKey: ["validation-runs", selectedSource!.id, selectedTable!.table_name],
    queryFn: () => validationsApi.listRuns(selectedSource!.id, selectedTable!.table_name),
    enabled: !!selectedSource && !!selectedTable,
  });

  const activeRunQuery = useQuery({
    queryKey: ["validation-run", activeRunId],
    queryFn: () => validationsApi.getRun(activeRunId!),
    enabled: !!activeRunId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "running" || status === "pending" ? 2000 : false;
    },
  });

  const latestRun = useMemo(() => {
    const activeRun = activeRunQuery.data;
    const listRun = runsQuery.data?.[0];
    if (activeRun) return activeRun;
    return listRun ?? null;
  }, [activeRunQuery.data, runsQuery.data]);

  const acceptedRuleCount = acceptedRulesQuery.data?.length ?? 0;

  useEffect(() => {
    setActiveRunId(null);
  }, [selectedSource?.id, selectedTable?.table_name]);

  useEffect(() => {
    const status = activeRunQuery.data?.status;
    if (status === "completed" || status === "failed") {
      void runsQuery.refetch();
    }
  }, [activeRunQuery.data?.id, activeRunQuery.data?.status, runsQuery]);

  const runMutation = useMutation({
    mutationFn: () => validationsApi.run(selectedSource!.id, selectedTable!.table_name),
    onSuccess: (data) => {
      setActiveRunId(data.id);
      void runsQuery.refetch();
      if (data.status === "completed") {
        toast.success(
          `Validation complete: ${data.passed_rules} passed, ${data.failed_rules} issue${data.failed_rules === 1 ? "" : "s"} found`
        );
      } else if (data.status === "failed") {
        toast.error(data.error_message ?? "Validation run failed");
      } else {
        toast.info("Validation started…");
      }
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const isRunning =
    activeRunQuery.data?.status === "running" ||
    activeRunQuery.data?.status === "pending" ||
    runMutation.isPending;

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      <div className="flex items-start justify-between">
        <div>
          {!embedded && <h1 className="text-lg font-semibold">Validations</h1>}
          <p className={`text-sm text-muted-foreground ${embedded ? "" : "mt-0.5"}`}>
            {acceptedRuleCount} accepted rule{acceptedRuleCount === 1 ? "" : "s"} · {runsQuery.data?.length ?? 0} runs
          </p>
        </div>
        <Button
          size="sm"
          onClick={() => runMutation.mutate()}
          disabled={isRunning || acceptedRuleCount === 0}
        >
          {isRunning ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <Play className="w-3.5 h-3.5" />
          )}
          {isRunning ? "Running…" : "Run Validation"}
        </Button>
      </div>

      {acceptedRuleCount === 0 && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Accept at least one rule on the Rules tab first.
        </div>
      )}

      {latestRun?.status === "completed" && (latestRun.failed_rules ?? 0) > 0 && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-900">
          Some rules failed. Demo tables include bad rows on purpose.
        </div>
      )}

      {runsQuery.isLoading ? (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-24 w-full" />)}
        </div>
      ) : latestRun ? (
        <>
          <RunSummaryCards run={latestRun} />
          <ResultsTable run={latestRun} />
        </>
      ) : (
        <EmptyRuns onRun={() => runMutation.mutate()} />
      )}

      {(runsQuery.data?.length ?? 0) > 1 && (
        <RunHistory runs={runsQuery.data!} />
      )}
    </div>
  );
}

function RunSummaryCards({ run }: { run: ValidationRun }) {
  const isRunning = run.status === "running" || run.status === "pending";
  const successRate = run.success_rate ?? 0;

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
      <MetricCard
        label="Success Rate"
        value={isRunning ? "—" : `${successRate.toFixed(1)}%`}
        valueClassName={successRate >= 90 ? "text-emerald-600" : successRate >= 70 ? "text-amber-600" : "text-red-500"}
        sub={
          isRunning ? (
            <span className="flex items-center gap-1 text-amber-600"><Clock className="w-3 h-3" /> Running</span>
          ) : (
            <Progress value={successRate} className={`h-1.5 mt-1 ${successRate >= 90 ? "[&>div]:bg-emerald-500" : successRate >= 70 ? "[&>div]:bg-amber-500" : "[&>div]:bg-red-500"}`} />
          )
        }
      />
      <MetricCard
        label="Total Rules"
        value={run.total_rules.toString()}
        sub={<span className="text-muted-foreground text-xs">{isRunning ? "Pending" : "Evaluated"}</span>}
      />
      <MetricCard
        label="Passed"
        value={isRunning ? "—" : run.passed_rules.toString()}
        valueClassName="text-emerald-600"
        sub={<CheckCircle className="w-4 h-4 text-emerald-400 mt-1" />}
      />
      <MetricCard
        label="Issues found"
        value={isRunning ? "—" : run.failed_rules.toString()}
        valueClassName={run.failed_rules > 0 ? "text-amber-600" : "text-foreground"}
        sub={<XCircle className={`w-4 h-4 mt-1 ${run.failed_rules > 0 ? "text-amber-400" : "text-muted-foreground"}`} />}
      />
    </div>
  );
}

function ResultsTable({ run }: { run: ValidationRun }) {
  const [showFailed, setShowFailed] = useState(false);
  const isRunning = run.status === "running" || run.status === "pending";

  if (isRunning) {
    return (
      <div className="border rounded-lg p-8 text-center">
        <Loader2 className="w-6 h-6 animate-spin text-muted-foreground mx-auto mb-3" />
        <p className="text-sm text-muted-foreground">
          Running validation against {run.table_name}
          {run.total_rules > 0 ? ` (${run.total_rules} rule${run.total_rules === 1 ? "" : "s"})` : ""}…
        </p>
      </div>
    );
  }

  if (run.status === "failed") {
    return (
      <div className="border border-destructive/20 rounded-lg p-6 bg-destructive/5">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-destructive flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-medium text-destructive">Validation run error</p>
            <p className="text-xs text-muted-foreground mt-1">{run.error_message}</p>
          </div>
        </div>
      </div>
    );
  }

  const results = run.results ?? [];
  const failedCount = results.filter((r) => !r.success).length;
  const displayed = showFailed ? results.filter((r) => !r.success) : results;

  return (
    <div className="border rounded-lg overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b bg-muted/20">
        <span className="text-sm font-medium">Rule Results</span>
        <div className="flex gap-2">
          <button
            onClick={() => setShowFailed(false)}
            className={`text-xs px-2.5 py-1 rounded-md transition-colors ${!showFailed ? "bg-secondary font-medium" : "text-muted-foreground hover:text-foreground"}`}
          >
            All ({results.length})
          </button>
          <button
            onClick={() => setShowFailed(true)}
            className={`text-xs px-2.5 py-1 rounded-md transition-colors ${showFailed ? "bg-secondary font-medium" : "text-muted-foreground hover:text-foreground"}`}
          >
            Failed only ({failedCount})
          </button>
        </div>
      </div>

      {results.length === 0 ? (
        <div className="py-8 text-center">
          <AlertTriangle className="w-6 h-6 text-muted-foreground mx-auto mb-2" />
          <p className="text-sm text-muted-foreground">No rule results were recorded for this run.</p>
        </div>
      ) : displayed.length === 0 ? (
        <div className="py-8 text-center">
          <CheckCircle className="w-6 h-6 text-emerald-500 mx-auto mb-2" />
          <p className="text-sm text-muted-foreground">All {results.length} rules passed.</p>
        </div>
      ) : (
        <table className="w-full text-sm">
          <thead className="bg-muted/30">
            <tr>
              <th className="text-left px-4 py-2.5 text-xs font-medium text-muted-foreground w-8"></th>
              <th className="text-left px-4 py-2.5 text-xs font-medium text-muted-foreground">Column</th>
              <th className="text-left px-4 py-2.5 text-xs font-medium text-muted-foreground">Expectation</th>
              <th className="text-right px-4 py-2.5 text-xs font-medium text-muted-foreground">Failures</th>
              <th className="text-right px-4 py-2.5 text-xs font-medium text-muted-foreground">% Failed</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {displayed.map((result) => (
              <ResultRow key={result.id} result={result} />
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function ResultRow({ result }: { result: ValidationResult }) {
  const [showSamples, setShowSamples] = useState(false);

  return (
    <>
      <tr
        className={`hover:bg-muted/20 cursor-pointer ${!result.success ? "bg-red-50/30" : ""}`}
        onClick={() => result.unexpected_values?.length && setShowSamples(!showSamples)}
      >
        <td className="px-4 py-2.5">
          {result.success ? (
            <CheckCircle className="w-4 h-4 text-emerald-500" />
          ) : (
            <XCircle className="w-4 h-4 text-red-500" />
          )}
        </td>
        <td className="px-4 py-2.5 font-mono text-xs text-muted-foreground">
          {result.column_name ?? "table"}
        </td>
        <td className="px-4 py-2.5 text-xs">
          <code className="bg-muted px-1.5 py-0.5 rounded text-[11px]">{result.expectation_type}</code>
          {result.error_message && (
            <p className="text-destructive mt-1 text-[11px]">{result.error_message}</p>
          )}
        </td>
        <td className="px-4 py-2.5 text-right text-xs">
          {result.unexpected_count != null ? formatNumber(result.unexpected_count) : "—"}
        </td>
        <td className="px-4 py-2.5 text-right text-xs">
          {result.unexpected_percent != null ? (
            <span className={result.unexpected_percent > 10 ? "text-red-500 font-medium" : "text-amber-600"}>
              {(result.unexpected_percent as number).toFixed(1)}%
            </span>
          ) : "—"}
        </td>
      </tr>
      {showSamples && result.unexpected_values && result.unexpected_values.length > 0 && (
        <tr className="bg-red-50/20">
          <td colSpan={5} className="px-4 py-2.5">
            <div className="text-xs text-muted-foreground">
              <span className="font-medium">Sample failures: </span>
              {result.unexpected_values.slice(0, 5).map(String).join(", ")}
              {result.unexpected_values.length > 5 && ` … and ${result.unexpected_values.length - 5} more`}
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

function RunHistory({ runs }: { runs: ValidationRun[] }) {
  return (
    <div>
      <h2 className="text-sm font-semibold mb-3">Run History</h2>
      <div className="border rounded-lg overflow-hidden divide-y">
        {runs.map((run) => (
          <div key={run.id} className="flex items-center gap-3 px-4 py-3">
            <RunStatusIcon status={run.status} />
            <div className="flex-1 min-w-0">
              <div className="text-xs text-muted-foreground">{formatDate(run.created_at)}</div>
            </div>
            <div className="flex items-center gap-3 flex-shrink-0">
              <span className="text-xs text-muted-foreground">{run.total_rules} rules</span>
              {run.success_rate != null && (
                <span className={`text-xs font-medium ${run.success_rate >= 90 ? "text-emerald-600" : run.success_rate >= 70 ? "text-amber-600" : "text-red-500"}`}>
                  {run.success_rate.toFixed(0)}%
                </span>
              )}
              <Badge
                variant={run.status === "completed" ? (run.failed_rules > 0 ? "warning" : "success") : run.status === "failed" ? "destructive" : "secondary"}
                className="text-[10px]"
              >
                {run.status}
              </Badge>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function RunStatusIcon({ status }: { status: string }) {
  if (status === "completed") return <CheckCircle className="w-4 h-4 text-emerald-500 flex-shrink-0" />;
  if (status === "failed") return <XCircle className="w-4 h-4 text-red-500 flex-shrink-0" />;
  return <Clock className="w-4 h-4 text-amber-500 flex-shrink-0 animate-pulse" />;
}

function MetricCard({ label, value, valueClassName, sub }: {
  label: string; value: string; valueClassName?: string; sub?: React.ReactNode;
}) {
  return (
    <div className="border rounded-lg p-4">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className={`text-2xl font-semibold mt-0.5 ${valueClassName ?? ""}`}>{value}</div>
      {sub}
    </div>
  );
}

function EmptyRuns({ onRun }: { onRun: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-4 text-center border rounded-lg">
      <Play className="w-8 h-8 text-muted-foreground" />
      <div>
        <p className="text-sm font-medium">No validations yet</p>
        <p className="text-xs text-muted-foreground mt-1 max-w-xs">
          Accept some rules, then run validation to see the results.
        </p>
      </div>
      <Button size="sm" onClick={onRun}>
        <Play className="w-3.5 h-3.5" />
        Run First Validation
      </Button>
    </div>
  );
}
