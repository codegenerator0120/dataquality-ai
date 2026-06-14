"use client";
import { useAppStore } from "@/store/app-store";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { rules as rulesApi } from "@/services/api";
import { toast } from "sonner";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { QualityRule } from "@/types";
import {
  Sparkles, MessageSquare, Check, X, Trash2, RefreshCw, ChevronDown, ChevronUp, Loader2
} from "lucide-react";
import { useState } from "react";
import { confidenceColor, confidenceLabel, ruleTypeLabel, formatDate } from "@/lib/utils";
import { NLRuleInput } from "./NLRuleInput";

export function RulesPanel({ embedded }: { embedded?: boolean }) {
  const { selectedSource, selectedTable } = useAppStore();
  const qc = useQueryClient();
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [filterStatus, setFilterStatus] = useState<"all" | "suggested" | "accepted" | "rejected">("all");

  const rulesQuery = useQuery({
    queryKey: ["rules", selectedSource!.id, selectedTable!.table_name],
    queryFn: () => rulesApi.list(selectedSource!.id, selectedTable!.table_name),
    enabled: !!selectedSource && !!selectedTable,
  });

  const generateMutation = useMutation({
    mutationFn: () => rulesApi.generate(selectedSource!.id, selectedTable!.table_name),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ["rules"] });
      if (data.total_created === 0 && data.total_skipped > 0) {
        toast.info(
          `All ${data.total_skipped} suggested rule${data.total_skipped === 1 ? "" : "s"} already exist for this table`
        );
      } else if (data.total_skipped > 0) {
        toast.success(
          `Added ${data.total_created} new rule${data.total_created === 1 ? "" : "s"} (${data.total_skipped} duplicate${data.total_skipped === 1 ? "" : "s"} skipped)`
        );
      } else {
        toast.success(`Added ${data.total_created} suggested rule${data.total_created === 1 ? "" : "s"}`);
      }
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const acceptMutation = useMutation({
    mutationFn: (id: string) => rulesApi.accept(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["rules"] }),
    onError: (e: Error) => toast.error(e.message),
  });

  const rejectMutation = useMutation({
    mutationFn: (id: string) => rulesApi.reject(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["rules"] }),
    onError: (e: Error) => toast.error(e.message),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => rulesApi.delete(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["rules"] });
      toast.success("Rule deleted");
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const allRules = rulesQuery.data ?? [];
  const filteredRules = filterStatus === "all" ? allRules : allRules.filter((r) => r.status === filterStatus);

  const counts = {
    all: allRules.length,
    suggested: allRules.filter((r) => r.status === "suggested").length,
    accepted: allRules.filter((r) => r.status === "accepted").length,
    rejected: allRules.filter((r) => r.status === "rejected").length,
  };

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="flex items-start justify-between mb-6">
        <div>
          {!embedded && <h1 className="text-lg font-semibold">Quality Rules</h1>}
          <p className={`text-sm text-muted-foreground ${embedded ? "" : "mt-0.5"}`}>
            {counts.accepted} accepted · {counts.suggested} pending review
            {embedded ? "" : ` · ${selectedTable!.table_name}`}
          </p>
        </div>
        <Button
          size="sm"
          onClick={() => generateMutation.mutate()}
          disabled={generateMutation.isPending}
        >
          {generateMutation.isPending ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <Sparkles className="w-3.5 h-3.5" />
          )}
          {generateMutation.isPending ? "Generating…" : "Suggest rules"}
        </Button>
      </div>

      <NLRuleInput sourceId={selectedSource!.id} tableName={selectedTable!.table_name} />

      <div className="flex gap-1 mb-4 mt-5 border-b">
        {(["all", "suggested", "accepted", "rejected"] as const).map((s) => (
          <button
            key={s}
            onClick={() => setFilterStatus(s)}
            className={`px-3 py-2 text-sm capitalize transition-colors border-b-2 -mb-px flex items-center gap-1.5 ${
              filterStatus === s
                ? "border-primary text-foreground font-medium"
                : "border-transparent text-muted-foreground hover:text-foreground"
            }`}
          >
            {s}
            <span className="text-xs bg-muted rounded-full px-1.5 py-0.5 font-normal">{counts[s]}</span>
          </button>
        ))}
      </div>

      {rulesQuery.isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-16 w-full" />)}
        </div>
      ) : filteredRules.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 gap-3 text-center">
          <Sparkles className="w-8 h-8 text-muted-foreground" />
          <div>
            <p className="text-sm font-medium">No rules yet</p>
            <p className="text-xs text-muted-foreground mt-1">
              Use &ldquo;Suggest rules&rdquo; to get started from this table&apos;s schema.
            </p>
          </div>
        </div>
      ) : (
        <div className="space-y-2">
          {filteredRules.map((rule) => (
            <RuleCard
              key={rule.id}
              rule={rule}
              expanded={expandedId === rule.id}
              onToggle={() => setExpandedId(expandedId === rule.id ? null : rule.id)}
              onAccept={() => acceptMutation.mutate(rule.id)}
              onReject={() => rejectMutation.mutate(rule.id)}
              onDelete={() => deleteMutation.mutate(rule.id)}
              isActing={acceptMutation.isPending || rejectMutation.isPending || deleteMutation.isPending}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function RuleCard({
  rule, expanded, onToggle, onAccept, onReject, onDelete, isActing,
}: {
  rule: QualityRule;
  expanded: boolean;
  onToggle: () => void;
  onAccept: () => void;
  onReject: () => void;
  onDelete: () => void;
  isActing: boolean;
}) {
  const statusVariant = {
    suggested: "warning" as const,
    accepted: "success" as const,
    rejected: "destructive" as const,
    edited: "info" as const,
  }[rule.status] ?? "secondary";

  const sourceLabel = {
    ai_generated: "AI",
    natural_language: "NL",
    manual: "Manual",
  }[rule.source] ?? rule.source;

  return (
    <div className="border rounded-lg overflow-hidden">
      <div
        className="flex items-center gap-3 px-4 py-3 cursor-pointer hover:bg-muted/30 transition-colors"
        onClick={onToggle}
      >
        <Badge variant="secondary" className="text-[10px] flex-shrink-0">{ruleTypeLabel(rule.rule_type)}</Badge>

        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium truncate">{rule.description}</p>
          {rule.column_name && (
            <p className="text-xs text-muted-foreground mt-0.5 font-mono">{rule.column_name}</p>
          )}
        </div>

        <div className="flex items-center gap-2 flex-shrink-0">
          {rule.confidence_score != null && (
            <span className={`text-xs font-medium ${confidenceColor(rule.confidence_score)}`}>
              {Math.round(rule.confidence_score * 100)}%
            </span>
          )}
          <Badge variant={statusVariant} className="text-[10px]">{rule.status}</Badge>
          <Badge variant="muted" className="text-[10px]">{sourceLabel}</Badge>
          {expanded ? <ChevronUp className="w-3.5 h-3.5 text-muted-foreground" /> : <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />}
        </div>
      </div>

      {expanded && (
        <div className="px-4 pb-4 border-t bg-muted/20 space-y-3 pt-3">
          {rule.reasoning && (
            <div>
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">Why</p>
              <p className="text-sm text-foreground">{rule.reasoning}</p>
            </div>
          )}

          {rule.natural_language_input && (
            <div>
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">From</p>
              <p className="text-sm italic text-foreground">&ldquo;{rule.natural_language_input}&rdquo;</p>
            </div>
          )}

          <div>
            <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">Expectation</p>
            <code className="text-xs bg-muted px-2 py-1.5 rounded block font-mono">
              {rule.expectation_type}({JSON.stringify(rule.expectation_kwargs)})
            </code>
          </div>

          <div className="flex items-center gap-2 pt-1">
            {rule.status === "suggested" && (
              <>
                <Button size="sm" variant="outline" onClick={onAccept} disabled={isActing} className="text-emerald-600 border-emerald-200 hover:bg-emerald-50">
                  <Check className="w-3.5 h-3.5" /> Accept
                </Button>
                <Button size="sm" variant="outline" onClick={onReject} disabled={isActing} className="text-red-500 border-red-200 hover:bg-red-50">
                  <X className="w-3.5 h-3.5" /> Reject
                </Button>
              </>
            )}
            {rule.status === "rejected" && (
              <Button size="sm" variant="outline" onClick={onAccept} disabled={isActing} className="text-emerald-600">
                <Check className="w-3.5 h-3.5" /> Restore
              </Button>
            )}
            <Button size="sm" variant="ghost" onClick={onDelete} disabled={isActing} className="text-muted-foreground hover:text-destructive ml-auto">
              <Trash2 className="w-3.5 h-3.5" />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
