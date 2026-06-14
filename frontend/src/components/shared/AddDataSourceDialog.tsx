"use client";
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { dataSources } from "@/services/api";
import { useAppStore } from "@/store/app-store";
import type { DataSource } from "@/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { X, Loader2, CheckCircle, AlertCircle } from "lucide-react";

interface Props {
  open: boolean;
  onClose: () => void;
}

const DEFAULT_DOCKER_CONNECTION =
  "postgresql://postgres:postgres@postgres:5432/dataquality";

export function AddDataSourceDialog({ open, onClose }: Props) {
  const qc = useQueryClient();
  const setSelectedSource = useAppStore((s) => s.setSelectedSource);
  const [name, setName] = useState("");
  const [connString, setConnString] = useState(DEFAULT_DOCKER_CONNECTION);
  const [description, setDescription] = useState("");
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);

  const createMutation = useMutation({
    mutationFn: () => dataSources.create({ name, connection_string: connString, description }),
    onSuccess: (source: DataSource) => {
      qc.invalidateQueries({ queryKey: ["data-sources"] });
      qc.invalidateQueries({ queryKey: ["tables", source.id] });
      setSelectedSource(source);
      toast.success("Connected");
      handleClose();
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const testMutation = useMutation({
    mutationFn: async () => {
      // Create a temporary source, test it, then clean it up
      const tempName = `__temp_test_${Date.now()}`;
      const created = await dataSources.create({ name: tempName, connection_string: connString });
      try {
        const result = await dataSources.test(created.id);
        return result;
      } finally {
        await dataSources.delete(created.id).catch(() => {});
        qc.invalidateQueries({ queryKey: ["data-sources"] });
      }
    },
    onSuccess: (data) => {
      setTestResult(data);
    },
    onError: (e: Error) => setTestResult({ success: false, message: e.message }),
  });

  function handleClose() {
    setName("");
    setConnString(DEFAULT_DOCKER_CONNECTION);
    setDescription("");
    setTestResult(null);
    onClose();
  }

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
      <div className="bg-background border rounded-lg shadow-xl w-full max-w-md animate-slide-up">
        <div className="flex items-center justify-between p-5 border-b">
          <div>
            <h2 className="text-sm font-semibold">Connect Database</h2>
            <p className="text-xs text-muted-foreground mt-0.5">Add a PostgreSQL data source</p>
          </div>
          <button onClick={handleClose} className="text-muted-foreground hover:text-foreground">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 space-y-4">
          <div>
            <label className="text-xs font-medium mb-1.5 block">Name</label>
            <Input
              placeholder="Production Database"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>

          <div>
            <label className="text-xs font-medium mb-1.5 block">Connection String</label>
            <Input
              placeholder="postgresql://user:password@host:5432/dbname"
              value={connString}
              onChange={(e) => {
                setConnString(e.target.value);
                setTestResult(null);
              }}
              className="font-mono text-xs"
            />
            <p className="text-[11px] text-muted-foreground mt-1">
              Format: postgresql://user:password@host:5432/database
            </p>
          </div>

          <div>
            <label className="text-xs font-medium mb-1.5 block">Description (optional)</label>
            <Input
              placeholder="e.g. Production"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>

          {testResult && (
            <div className={`flex items-start gap-2 p-3 rounded-md text-xs ${testResult.success ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700"}`}>
              {testResult.success ? <CheckCircle className="w-4 h-4 flex-shrink-0 mt-0.5" /> : <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />}
              <span>{testResult.message}</span>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between p-5 border-t gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => testMutation.mutate()}
            disabled={!connString || !name || testMutation.isPending}
          >
            {testMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
            Test Connection
          </Button>
          <div className="flex gap-2">
            <Button variant="ghost" size="sm" onClick={handleClose}>Cancel</Button>
            <Button
              size="sm"
              onClick={() => createMutation.mutate()}
              disabled={!name || !connString || createMutation.isPending}
            >
              {createMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
              Connect
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
