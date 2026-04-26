"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";

interface Initial {
  market_category?: string;
  platform?: string;
  risk_level?: string;
  sort_by?: string;
}

const CATEGORIES = [
  { value: "", label: "All categories" },
  { value: "politics", label: "Politics" },
  { value: "sports", label: "Sports" },
  { value: "crypto", label: "Crypto" },
  { value: "macro", label: "Macro" },
];

const RISK_LEVELS = [
  { value: "", label: "All risk levels" },
  { value: "conservative", label: "Conservative" },
  { value: "moderate", label: "Moderate" },
  { value: "aggressive", label: "Aggressive" },
];

const SORTS = [
  { value: "total_return", label: "Total return" },
  { value: "sharpe_ratio", label: "Sharpe ratio" },
  { value: "current_aum", label: "AUM" },
  { value: "created_at", label: "Newest" },
];

export function StrategyFilters({ initial }: { initial: Initial }) {
  const router = useRouter();
  const searchParams = useSearchParams();

  const update = useCallback(
    (key: string, value: string) => {
      const params = new URLSearchParams(searchParams.toString());
      if (value) params.set(key, value);
      else params.delete(key);
      router.push(`/strategies${params.toString() ? `?${params.toString()}` : ""}`);
    },
    [router, searchParams],
  );

  return (
    <div className="panel p-4 space-y-5">
      <FilterSection label="Market category">
        <Select
          value={initial.market_category || ""}
          options={CATEGORIES}
          onChange={(v) => update("market_category", v)}
        />
      </FilterSection>
      <FilterSection label="Risk level">
        <Select
          value={initial.risk_level || ""}
          options={RISK_LEVELS}
          onChange={(v) => update("risk_level", v)}
        />
      </FilterSection>
      <FilterSection label="Sort by">
        <Select
          value={initial.sort_by || "total_return"}
          options={SORTS}
          onChange={(v) => update("sort_by", v)}
        />
      </FilterSection>
    </div>
  );
}

function FilterSection({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="text-data-xs uppercase tracking-widest text-text-secondary mb-2">{label}</div>
      {children}
    </div>
  );
}

function Select({
  value,
  options,
  onChange,
}: {
  value: string;
  options: { value: string; label: string }[];
  onChange: (v: string) => void;
}) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="w-full bg-bg-elev border border-border rounded px-2 py-1.5 text-sm text-text-primary
                 focus:outline-none focus:border-accent"
    >
      {options.map((opt) => (
        <option key={opt.value} value={opt.value}>
          {opt.label}
        </option>
      ))}
    </select>
  );
}
