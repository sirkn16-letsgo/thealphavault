import Link from "next/link";
import { notFound } from "next/navigation";

import { PerformanceChart } from "@/components/PerformanceChart";
import { StrategyActions } from "@/components/StrategyActions";
import { api } from "@/lib/api";
import { formatPct, formatUSD, pnlColor, shortAddress } from "@/lib/format";
import type { PerformancePoint, StrategyDetail } from "@/lib/types";

export default async function StrategyProfilePage({
  params,
}: {
  params: { id: string };
}) {
  const strategyId = Number(params.id);
  if (!Number.isFinite(strategyId)) notFound();

  let strategy: StrategyDetail;
  let performance: PerformancePoint[] = [];

  try {
    [strategy, performance] = await Promise.all([
      api.getStrategy(strategyId),
      api.getPerformance(strategyId, 30).catch(() => []),
    ]);
  } catch {
    notFound();
  }

  const aumPct = (Number(strategy.current_aum) / Number(strategy.aum_cap || 1)) * 100;
  const aumFull = Number(strategy.aum_cap) > 0 && aumPct >= 100;

  return (
    <div className="space-y-8">
      <div>
        <Link href="/strategies" className="text-sm text-text-secondary hover:text-text-primary">
          ← Back to marketplace
        </Link>
      </div>

      <header className="flex items-start justify-between gap-6 flex-wrap">
        <div className="min-w-0">
          <div className="flex items-center gap-2 mb-2">
            <span className="pill bg-bg-elev text-text-secondary">{strategy.market_category}</span>
            <span className="pill bg-bg-elev text-text-secondary">{strategy.platform}</span>
            <span className="pill bg-bg-elev text-text-secondary">{strategy.risk_level}</span>
            <span
              className={`pill ${
                strategy.status === "live"
                  ? "bg-positive/10 text-positive"
                  : strategy.status === "paused"
                  ? "bg-warning/10 text-warning"
                  : "bg-bg-elev text-text-secondary"
              }`}
            >
              {strategy.status}
            </span>
          </div>
          <h1 className="text-3xl font-medium tracking-tight">{strategy.name}</h1>
          {strategy.description && (
            <p className="text-text-secondary mt-2 max-w-2xl">{strategy.description}</p>
          )}
          {strategy.vault_address && (
            <div className="mt-3 text-data-sm text-text-secondary">
              Vault:{" "}
              <code className="data text-text-primary">{shortAddress(strategy.vault_address)}</code>
            </div>
          )}
        </div>

        <StrategyActions
          strategyId={strategy.id}
          vaultAddress={strategy.vault_address}
          aumFull={aumFull}
          status={strategy.status}
        />
      </header>

      {aumFull && (
        <div className="panel border-warning/40 bg-warning/5 p-4 text-warning">
          Strategy full — deposits paused. Withdrawals still open.
        </div>
      )}

      {/* Risk metrics */}
      <section className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Metric label="Total return" value={formatPct(strategy.total_return, { signed: true })} valueClass={pnlColor(strategy.total_return)} />
        <Metric label="Sharpe ratio" value={strategy.sharpe_ratio ? Number(strategy.sharpe_ratio).toFixed(2) : "—"} />
        <Metric label="Max drawdown" value={formatPct(strategy.max_drawdown)} valueClass={strategy.max_drawdown ? "text-negative" : ""} />
        <Metric label="Win rate" value={formatPct(strategy.win_rate)} />
        <Metric label="Current AUM" value={formatUSD(strategy.current_aum, { compact: true })} />
        <Metric label="AUM cap" value={formatUSD(strategy.aum_cap, { compact: true })} />
        <Metric label="Creator stake" value={formatUSD(strategy.creator_stake_amount, { compact: true })} />
        <Metric label="Investors" value={strategy.investor_count.toString()} />
      </section>

      {/* Performance chart */}
      <section className="panel p-5">
        <div className="flex items-end justify-between mb-4">
          <h2 className="text-data-xs uppercase tracking-widest text-text-secondary">
            Cumulative return · 30d
          </h2>
        </div>
        <PerformanceChart data={performance} />
      </section>
    </div>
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
    <div className="panel p-4">
      <div className="text-data-xs uppercase tracking-widest text-text-secondary mb-1">{label}</div>
      <div className={`data text-xl ${valueClass || "text-text-primary"}`}>{value}</div>
    </div>
  );
}
