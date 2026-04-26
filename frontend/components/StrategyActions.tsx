"use client";

import { useState } from "react";
import { useAccount } from "wagmi";

import { DepositModal } from "./DepositModal";
import { WithdrawModal } from "./WithdrawModal";
import { useAuthStore } from "@/stores/useAuthStore";

interface Props {
  strategyId: number;
  vaultAddress: string | null;
  aumFull: boolean;
  status: string;
}

export function StrategyActions({ strategyId, vaultAddress, aumFull, status }: Props) {
  const [open, setOpen] = useState<"deposit" | "withdraw" | null>(null);
  const { isConnected } = useAccount();
  const isAuthed = useAuthStore((s) => !!s.token);

  const ready = isConnected && isAuthed && vaultAddress;
  const canDeposit = ready && !aumFull && status === "live";

  return (
    <>
      <div className="flex items-center gap-2">
        <button
          className="btn-primary"
          onClick={() => setOpen("deposit")}
          disabled={!canDeposit}
          title={!ready ? "Connect & sign in first" : aumFull ? "Strategy is full" : ""}
        >
          Deposit
        </button>
        <button
          className="btn-secondary"
          onClick={() => setOpen("withdraw")}
          disabled={!ready}
          title={!ready ? "Connect & sign in first" : ""}
        >
          Withdraw
        </button>
      </div>

      {open === "deposit" && vaultAddress && (
        <DepositModal
          strategyId={strategyId}
          vaultAddress={vaultAddress}
          onClose={() => setOpen(null)}
        />
      )}
      {open === "withdraw" && vaultAddress && (
        <WithdrawModal
          strategyId={strategyId}
          vaultAddress={vaultAddress}
          onClose={() => setOpen(null)}
        />
      )}
    </>
  );
}
