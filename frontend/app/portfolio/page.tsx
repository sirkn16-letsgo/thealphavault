"use client";

import Link from "next/link";
import { useEffect } from "react";
import { useAccount } from "wagmi";

import { PortfolioSummaryView } from "@/components/PortfolioSummary";
import { useAuthStore } from "@/stores/useAuthStore";
import { usePortfolioStore } from "@/stores/usePortfolioStore";

export default function PortfolioPage() {
  const { address, isConnected } = useAccount();
  const isAuthed = useAuthStore((s) => !!s.token);
  const { summary, loading, error, refresh, clear } = usePortfolioStore();

  useEffect(() => {
    if (isConnected && address) {
      refresh(address);
    } else {
      clear();
    }
  }, [address, isConnected, refresh, clear]);

  if (!isConnected) {
    return (
      <div className="panel p-8 text-center max-w-lg mx-auto mt-12">
        <h2 className="text-lg font-medium mb-2">Connect your wallet</h2>
        <p className="text-text-secondary mb-4">
          Sign in to view your positions, deposits, and unrealized P&L across strategies.
        </p>
        <p className="text-data-xs text-text-secondary">
          Use the Connect button in the top-right corner.
        </p>
      </div>
    );
  }

  if (!isAuthed) {
    return (
      <div className="panel p-8 text-center max-w-lg mx-auto mt-12">
        <p className="text-text-secondary">Waiting for sign-in… please approve the message in your wallet.</p>
      </div>
    );
  }

  if (loading) {
    return <div className="panel p-8 text-center text-text-secondary">Loading portfolio…</div>;
  }

  if (error) {
    return (
      <div className="panel p-6 text-text-secondary">
        <div className="text-negative mb-2">Failed to load portfolio</div>
        <code className="text-data-sm">{error}</code>
      </div>
    );
  }

  if (!summary || summary.positions.length === 0) {
    return (
      <div className="panel p-8 text-center max-w-lg mx-auto mt-12">
        <h2 className="text-lg font-medium mb-2">No positions yet</h2>
        <p className="text-text-secondary mb-6">
          Browse the marketplace and deposit into a strategy to get started.
        </p>
        <Link href="/strategies" className="btn-primary">
          Browse strategies
        </Link>
      </div>
    );
  }

  return <PortfolioSummaryView summary={summary} />;
}
