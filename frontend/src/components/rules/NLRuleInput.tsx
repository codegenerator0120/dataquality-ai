"use client";
import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { rules as rulesApi, tables } from "@/services/api";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { MessageSquare, Loader2, Sparkles, ChevronDown, ChevronUp } from "lucide-react";
import { buildNlPlaceholder, buildNlRuleExamples } from "@/lib/nl-rule-examples";

interface Props {
  sourceId: string;
  tableName: string;
}

export function NLRuleInput({ sourceId, tableName }: Props) {
  const qc = useQueryClient();
  const [input, setInput] = useState("");
  const [expanded, setExpanded] = useState(false);
  const [lastResult, setLastResult] = useState<{
    description: string;
    confidence: string;
    alreadyExists: boolean;
  } | null>(null);

  const tableQuery = useQuery({
    queryKey: ["table-detail", sourceId, tableName],
    queryFn: () => tables.detail(sourceId, tableName),
    staleTime: 60 * 1000,
  });

  const columnNames = useMemo(
    () => tableQuery.data?.columns.map((col) => col.name) ?? [],
    [tableQuery.data?.columns]
  );

  const examples = useMemo(() => buildNlRuleExamples(columnNames), [columnNames]);
  const placeholder = useMemo(() => buildNlPlaceholder(columnNames), [columnNames]);

  const mutation = useMutation({
    mutationFn: () => rulesApi.fromNL(sourceId, tableName, input),
    onSuccess: (data) => {
      const alreadyExists = !!data.already_exists;
      setLastResult({
        description: data.parsed_rule.description,
        confidence: data.confidence,
        alreadyExists,
      });
      if (!alreadyExists) setInput("");
      qc.invalidateQueries({ queryKey: ["rules"] });
      if (alreadyExists) {
        toast.info(`Rule already exists: "${data.parsed_rule.description}"`);
      } else {
        toast.success(`Added: "${data.parsed_rule.description}"`);
      }
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    mutation.mutate();
  };

  return (
    <div className="border rounded-lg overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center gap-2.5 px-4 py-3 hover:bg-muted/30 transition-colors text-left"
      >
        <MessageSquare className="w-4 h-4 text-muted-foreground flex-shrink-0" />
        <div className="flex-1">
          <span className="text-sm font-medium">Type a rule</span>
          <p className="text-xs text-muted-foreground">e.g. email must not be null</p>
        </div>
        {expanded ? <ChevronUp className="w-4 h-4 text-muted-foreground" /> : <ChevronDown className="w-4 h-4 text-muted-foreground" />}
      </button>

      {expanded && (
        <div className="px-4 pb-4 border-t bg-muted/10 pt-3 space-y-3">
          <form onSubmit={handleSubmit} className="flex gap-2">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={placeholder}
              className="flex-1"
              disabled={mutation.isPending || tableQuery.isLoading}
            />
            <Button
              type="submit"
              size="sm"
              disabled={!input.trim() || mutation.isPending || tableQuery.isLoading || columnNames.length === 0}
            >
              {mutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
              {mutation.isPending ? "Parsing…" : "Add"}
            </Button>
          </form>

          {tableQuery.isLoading ? (
            <p className="text-xs text-muted-foreground">Loading table columns…</p>
          ) : columnNames.length === 0 ? (
            <p className="text-xs text-amber-700">Profile this table on Overview first.</p>
          ) : (
            <p className="text-xs text-muted-foreground">
              Columns: {columnNames.join(", ")}
            </p>
          )}

          {lastResult && (
            <div
              className={`flex items-center gap-2 text-xs rounded-md px-3 py-2 ${
                lastResult.alreadyExists
                  ? "bg-amber-50 border border-amber-200"
                  : "bg-emerald-50 border border-emerald-100"
              }`}
            >
              <span className={lastResult.alreadyExists ? "text-amber-800" : "text-emerald-700"}>
                {lastResult.alreadyExists ? "Already exists:" : "✓ Added:"}{" "}
                <strong>{lastResult.description}</strong>
              </span>
              {!lastResult.alreadyExists && (
                <Badge variant={lastResult.confidence === "high" ? "success" : "warning"} className="text-[10px] ml-auto">
                  {lastResult.confidence}
                </Badge>
              )}
            </div>
          )}

          {examples.length > 0 && (
            <div>
              <p className="text-xs text-muted-foreground mb-1.5">Examples:</p>
              <div className="flex flex-wrap gap-1.5">
                {examples.map((ex) => (
                  <button
                    key={ex}
                    type="button"
                    onClick={() => setInput(ex)}
                    className="text-xs px-2.5 py-1 bg-secondary border border-border rounded-full hover:bg-secondary/80 transition-colors"
                  >
                    {ex}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
