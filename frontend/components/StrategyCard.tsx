import Link from "next/link";

import type { StrategySummary } from "@/lib/types";
import { formatPct, formatUSD, pnlColor } from "@/lib/format";

const RISK_PILL: Record<string, string> = {
  conservative: "bg-positive/10 text-positive",
  moderate: "bg-warning/10 text-warning",
  aggressive: "bg-negative/10 text-negative",
};

const CATEGORY_PILL = "bg-bg-elev text-text-secondary";

export function StrategyCard({ s }: { s: StrategySummary }) {
  const aumPct = (Number(s.current_aum) / Number(s.aum_cap || 1)) * 100;
  const aumFull = Number(s.aum_cap) > 0 && aumPct >= 100;

  return (
    <Link
      href={`/strategies/${s.id}`}
      className="panel p-5 hover:bg-bg-hover transition-colors block group"
    >
      <div className="flex items-start justify-between mb-4">
        <div className="min-w-0">
          <h3 className="font-medium text-text-primary truncate group-hover:text-accent transition-colors">
            {s.name}
          </h3>
          <div className="flex items-center gap-1.5 mt-2">
            <span className={`pill ${CATEGORY_PILL}`}>{s.market_category}</span>
            <span className={`pill ${RISK_PILL[s.risk_level] || CATEGORY_PILL}`}>
              {s.risk_level}
            </span>
          </div>
        </div>
        {aumFull && (
          <span className="pill bg-negative/10 text-negative shrink-0">FULL</span>
        )}
      </div>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <Metric label="Total return" value={formatPct(s.total_return, { signed: true })} valueClass={pnlColor(s.total_return)} />
        <Metric label="Sharpe" value={s.sharpe_ratio ? Number(s.sharpe_ratio).toFixed(2) : "—"} />
        <Metric label="Max drawdown" value={formatPct(s.max_drawdown)} valueClass={s.max_drawdown ? "text-negative" : ""} />
        <Metric label="Win rate" value={formatPct(s.win_rate)} />
      </div>

      <div className="pt-3 border-t border-border-subtle">
        <div className="flex items-center justify-between text-sm">
          <span className="text-text-secondary">AUM</span>
          <span className="data">
            {formatUSD(s.current_aum, { compact: true })}{" "}
            <span className="text-text-secondary">/ {formatUSD(s.aum_cap, { compact: true })}</span>
          </span>
        </div>
        <div className="mt-2 h-1 bg-bg-elev rounded overflow-hidden">
          <div
            className="h-full bg-accent"
            style={{ width: `${Math.min(100, Math.max(0, aumPct))}%` }}
          />
        </div>
        <div className="mt-3 text-data-xs text-text-secondary uppercase tracking-wider">
          Creator stake: {formatUSD(s.creator_stake_amount, { compact: true })}
        </div>
      </div>
    </Link>
  );
}

function Metric({
  label,
  value,
  valueClass = "",
}: {
  label: string;
  value: string;
  valueClass?: string;
}) {
  return (
    <div>
      <div className="text-data-xs uppercase tracking-wider text-text-secondary">{label}</div>
      <div className={`data text-base mt-0.5 ${valueClass || "text-text-primary"}`}>{value}</div>
    </div>
  );
}
