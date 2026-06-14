import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatNumber(n: number | undefined): string {
  if (n === undefined || n === null) return "—";
  return new Intl.NumberFormat().format(n);
}

export function formatPercent(n: number | undefined): string {
  if (n === undefined || n === null) return "—";
  return `${n.toFixed(1)}%`;
}

export function formatDate(d: string | undefined): string {
  if (!d) return "—";
  return new Date(d).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function confidenceColor(score: number): string {
  if (score >= 0.85) return "text-emerald-600";
  if (score >= 0.6) return "text-amber-600";
  return "text-red-500";
}

export function confidenceLabel(score: number): string {
  if (score >= 0.85) return "High";
  if (score >= 0.6) return "Medium";
  return "Low";
}

export function ruleTypeLabel(type: string): string {
  const labels: Record<string, string> = {
    not_null: "Not Null",
    unique: "Unique",
    range: "Range",
    regex: "Pattern",
    categorical: "Categorical",
    row_count: "Row Count",
    type: "Data Type",
    positive: "Positive",
    email: "Email",
    length: "Length",
  };
  return labels[type] ?? type.replace(/_/g, " ");
}

export function truncate(s: string, n = 60): string {
  return s.length > n ? s.slice(0, n) + "…" : s;
}
