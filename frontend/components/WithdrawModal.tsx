"use client";

import { useState } from "react";
import { formatUnits, parseUnits } from "viem";
import { useAccount, useReadContract, useWaitForTransactionReceipt, useWriteContract } from "wagmi";

import { Modal } from "./Modal";
import { VAULT_ABI } from "@/lib/contracts";

interface Props {
  strategyId: number;
  vaultAddress: string;
  onClose: () => void;
}

const SHARE_DECIMALS = 18; // ERC-4626 default

export function WithdrawModal({ vaultAddress, onClose }: Props) {
  const [shareInput, setShareInput] = useState("");
  const [phase, setPhase] = useState<"input" | "submitting" | "done">("input");
  const [error, setError] = useState<string | null>(null);

  const { address } = useAccount();
  const vault = vaultAddress as `0x${string}`;

  const { data: shareBalance } = useReadContract({
    abi: VAULT_ABI,
    address: vault,
    functionName: "balanceOf",
    args: address ? [address] : undefined,
    query: { enabled: !!address },
  });

  const sharesRaw = (() => {
    try {
      return shareInput ? parseUnits(shareInput, SHARE_DECIMALS) : 0n;
    } catch {
      return 0n;
    }
  })();

  const shareBalanceFmt = shareBalance ? formatUnits(shareBalance as bigint, SHARE_DECIMALS) : "0";
  const insufficient =
    sharesRaw > 0 && shareBalance !== undefined && sharesRaw > (shareBalance as bigint);

  const { data: estimatedAssets } = useReadContract({
    abi: VAULT_ABI,
    address: vault,
    functionName: "convertToAssets",
    args: sharesRaw > 0n ? [sharesRaw] : undefined,
    query: { enabled: sharesRaw > 0n },
  });

  const { writeContractAsync } = useWriteContract();
  const [pendingHash, setPendingHash] = useState<`0x${string}` | undefined>();
  const { isLoading: txConfirming } = useWaitForTransactionReceipt({ hash: pendingHash });

  const handleSubmit = async () => {
    if (sharesRaw <= 0n || insufficient) return;
    setError(null);
    try {
      setPhase("submitting");
      const hash = await writeContractAsync({
        abi: VAULT_ABI,
        address: vault,
        functionName: "redeem",
        args: [sharesRaw, address!, address!],
      });
      setPendingHash(hash);
      setPhase("done");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Transaction failed");
      setPhase("input");
    }
  };

  return (
    <Modal title="Withdraw" onClose={onClose}>
      <div className="space-y-4">
        <div>
          <label className="text-data-xs uppercase tracking-widest text-text-secondary mb-1 block">
            Vault shares to redeem
          </label>
          <input
            type="number"
            value={shareInput}
            onChange={(e) => setShareInput(e.target.value)}
            placeholder="0.00"
            disabled={phase !== "input"}
            className="w-full bg-bg-elev border border-border rounded px-3 py-2 text-lg data
                       focus:outline-none focus:border-accent disabled:opacity-50"
          />
          <div className="flex items-center justify-between mt-1.5 text-data-sm text-text-secondary">
            <span>Your shares</span>
            <button
              className="data hover:text-accent"
              onClick={() => setShareInput(shareBalanceFmt)}
              disabled={phase !== "input"}
            >
              {Number(shareBalanceFmt).toFixed(4)}
            </button>
          </div>
        </div>

        {estimatedAssets !== undefined && sharesRaw > 0n && (
          <div className="panel p-3 text-data-sm">
            <span className="text-text-secondary">You will receive ≈ </span>
            <span className="data">
              {Number(formatUnits(estimatedAssets as bigint, 6)).toFixed(2)} USDC
            </span>
          </div>
        )}

        {insufficient && (
          <div className="text-negative text-sm">Not enough vault shares</div>
        )}
        {error && <div className="text-negative text-sm">{error}</div>}

        {phase === "done" ? (
          <div className="text-positive text-sm py-2">
            Withdrawal submitted. Funds will arrive on confirmation.
          </div>
        ) : (
          <button
            className="btn-primary w-full"
            disabled={sharesRaw <= 0n || insufficient || phase !== "input"}
            onClick={handleSubmit}
          >
            {phase === "submitting" || txConfirming ? "Submitting…" : "Withdraw"}
          </button>
        )}

        <div className="text-data-xs text-text-secondary leading-relaxed pt-2 border-t border-border-subtle">
          Withdrawals are processed during the open withdrawal window. If the window
          is closed the transaction will revert; try again later.
        </div>
      </div>
    </Modal>
  );
}
