import Link from "next/link";

import { api } from "@/lib/api";
import { formatUSD, formatNumber } from "@/lib/format";

// Server component — fetches stats at request time. If backend is down, render zeros.
async function getStats() {
  try {
    return await api.getMarketplaceStats();
  } catch {
    return {
      total_aum: "0",
      strategy_count: 0,
      investor_count: 0,
      total_volume_24h: "0",
    };
  }
}

export default async function LandingPage() {
  const stats = await getStats();

  return (
    <div className="space-y-16">
      {/* Hero */}
      <section className="pt-12 pb-8 border-b border-border">
        <div className="max-w-3xl">
          <p className="text-data-xs uppercase tracking-widest text-accent mb-4">
            Polygon Amoy · MVP · Polymarket
          </p>
          <h1 className="text-5xl font-medium tracking-tight mb-6 leading-tight">
            A hedge-fund marketplace for prediction markets.
          </h1>
          <p className="text-lg text-text-secondary mb-8 max-w-2xl">
            Allocate USDC to dockerized trading strategies via non-custodial vaults.
            Strategies trade Polymarket; you deposit and withdraw on-chain. No platform
            ever holds your funds.
          </p>
          <div className="flex gap-3">
            <Link href="/strategies" className="btn-primary">
              Browse strategies
            </Link>
            <Link href="/portfolio" className="btn-secondary">
              View portfolio
            </Link>
          </div>
        </div>
      </section>

      {/* Marketplace stats */}
      <section>
        <h2 className="text-data-xs uppercase tracking-widest text-text-secondary mb-4">
          Marketplace
        </h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard label="Total AUM" value={formatUSD(stats.total_aum, { compact: true })} />
          <StatCard label="Live strategies" value={formatNumber(stats.strategy_count, 0)} />
          <StatCard label="Investors" value={formatNumber(stats.investor_count, 0)} />
          <StatCard label="24h volume" value={formatUSD(stats.total_volume_24h, { compact: true })} />
        </div>
      </section>

      {/* How it works */}
      <section>
        <h2 className="text-data-xs uppercase tracking-widest text-text-secondary mb-4">
          How it works
        </h2>
        <div className="grid md:grid-cols-3 gap-4">
          <HowCard
            num="01"
            title="Browse strategies"
            body="Each strategy is an ERC-4626 vault. You see aggregate performance — never individual trades. Creators stake their own capital first."
          />
          <HowCard
            num="02"
            title="Deposit USDC"
            body="Funds go to the vault contract directly. The bot has trading rights but cannot withdraw your deposit. You hold vault share tokens."
          />
          <HowCard
            num="03"
            title="Withdraw anytime"
            body="Redeem your shares for proportional USDC during the next withdrawal window. Drawdown breakers and AUM caps protect downside."
          />
        </div>
      </section>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="panel p-4">
      <div className="text-data-xs uppercase tracking-widest text-text-secondary mb-2">{label}</div>
      <div className="text-2xl data text-text-primary">{value}</div>
    </div>
  );
}

function HowCard({ num, title, body }: { num: string; title: string; body: string }) {
  return (
    <div className="panel p-5">
      <div className="text-data-xs data text-accent mb-3">{num}</div>
      <h3 className="font-medium mb-2">{title}</h3>
      <p className="text-sm text-text-secondary leading-relaxed">{body}</p>
    </div>
  );
}
