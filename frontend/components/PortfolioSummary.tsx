"use client";

import Link from "next/link";

import type { PortfolioSummary } from "@/lib/types";
import { formatPct, formatUSD, pnlColor, shortAddress } from "@/lib/format";

export function PortfolioSummaryView({ summary }: { summary: PortfolioSummary }) {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-medium">Portfolio</h1>
        <p className="text-data-sm text-text-secondary mt-1">
          Wallet · <code className="data">{shortAddress(summary.wallet_address)}</code>
        </p>
      </header>

      <section className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <SummaryStat label="Total deposited" value={formatUSD(summary.total_deposited, { compact: true })} />
        <SummaryStat label="Current value" value={formatUSD(summary.total_current_value, { compact: true })} />
        <SummaryStat
          label="Unrealized P&L"
          value={formatUSD(summary.total_unrealized_pnl, { compact: true })}
          valueClass={pnlColor(summary.total_unrealized_pnl)}
        />
        <SummaryStat
          label="Unrealized %"
          value={formatPct(summary.total_unrealized_pnl_pct, { signed: true })}
          valueClass={pnlColor(summary.total_unrealized_pnl_pct)}
        />
      </section>

      <section>
        <h2 className="text-data-xs uppercase tracking-widest text-text-secondary mb-3">
          Positions
        </h2>
        <div className="panel divide-y divide-border-subtle">
          <div className="grid grid-cols-12 gap-3 px-4 py-2.5 text-data-xs uppercase tracking-wider text-text-secondary">
            <div className="col-span-4">Strategy</div>
            <div className="col-span-2 text-right">Deposited</div>
            <div className="col-span-2 text-right">Current value</div>
            <div className="col-span-2 text-right">P&L</div>
            <div className="col-span-2 text-right">P&L %</div>
          </div>
          {summary.positions.map((p) => (
            <Link
              key={p.strategy_id}
              href={`/strategies/${p.strategy_id}`}
              className="grid grid-cols-12 gap-3 px-4 py-3 text-sm hover:bg-bg-hover transition-colors"
            >
              <div className="col-span-4 font-medium truncate">{p.strategy_name}</div>
              <div className="col-span-2 text-right data text-text-secondary">
                {formatUSD(p.deposited_amount)}
              </div>
              <div className="col-span-2 text-right data">
                {formatUSD(p.current_value)}
              </div>
              <div className={`col-span-2 text-right data ${pnlColor(p.unrealized_pnl)}`}>
                {formatUSD(p.unrealized_pnl)}
              </div>
              <div className={`col-span-2 text-right data ${pnlColor(p.unrealized_pnl_pct)}`}>
                {formatPct(p.unrealized_pnl_pct, { signed: true })}
              </div>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}

function SummaryStat({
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
      <div className="text-data-xs uppercase tracking-widest text-text-secondary mb-2">{label}</div>
      <div className={`data text-2xl ${valueClass || "text-text-primary"}`}>{value}</div>
    </div>
  );
}
