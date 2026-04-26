"use client";

import { useEffect, useState } from "react";
import { parseUnits } from "viem";
import { useAccount, useReadContract, useWaitForTransactionReceipt, useWriteContract } from "wagmi";

import { Modal } from "./Modal";
import { USDC_ABI, USDC_ADDRESS, VAULT_ABI } from "@/lib/contracts";

interface Props {
  strategyId: number;
  vaultAddress: string;
  onClose: () => void;
}

const USDC_DECIMALS = 6;

type Phase = "input" | "approving" | "approve_sent" | "depositing" | "deposit_sent" | "done";

export function DepositModal({ vaultAddress, onClose }: Props) {
  const [amount, setAmount] = useState("");
  const [phase, setPhase] = useState<Phase>("input");
  const [error, setError] = useState<string | null>(null);
  const [approveHash, setApproveHash] = useState<`0x${string}` | undefined>();
  const [depositHash, setDepositHash] = useState<`0x${string}` | undefined>();

  const { address } = useAccount();
  const vault = vaultAddress as `0x${string}`;

  const { data: balance, refetch: refetchBalance } = useReadContract({
    abi: USDC_ABI,
    address: USDC_ADDRESS,
    functionName: "balanceOf",
    args: address ? [address] : undefined,
    query: { enabled: !!address },
  });

  const { data: allowance, refetch: refetchAllowance } = useReadContract({
    abi: USDC_ABI,
    address: USDC_ADDRESS,
    functionName: "allowance",
    args: address ? [address, vault] : undefined,
    query: { enabled: !!address },
  });

  const { writeContractAsync } = useWriteContract();

  const { isSuccess: approveConfirmed, isError: approveErrored } = useWaitForTransactionReceipt({
    hash: approveHash,
  });
  const { isSuccess: depositConfirmed, isError: depositErrored } = useWaitForTransactionReceipt({
    hash: depositHash,
  });

  const amountRaw = (() => {
    try {
      return amount ? parseUnits(amount, USDC_DECIMALS) : 0n;
    } catch {
      return 0n;
    }
  })();

  const balanceNum = balance ? Number(balance) / 10 ** USDC_DECIMALS : 0;
  const insufficient = amountRaw > 0 && balance !== undefined && amountRaw > (balance as bigint);
  const needsApproval = allowance !== undefined && (allowance as bigint) < amountRaw;

  // Once approval confirms, automatically kick off the deposit step.
  useEffect(() => {
    if (phase !== "approve_sent") return;
    if (approveErrored) {
      setError("Approval transaction failed");
      setPhase("input");
      return;
    }
    if (!approveConfirmed) return;

    (async () => {
      try {
        setPhase("depositing");
        await refetchAllowance();
        const hash = await writeContractAsync({
          abi: VAULT_ABI,
          address: vault,
          functionName: "deposit",
          args: [amountRaw, address!],
        });
        setDepositHash(hash);
        setPhase("deposit_sent");
      } catch (e) {
        setError(e instanceof Error ? e.message : "Deposit failed");
        setPhase("input");
      }
    })();
  }, [phase, approveConfirmed, approveErrored, amountRaw, address, vault, writeContractAsync, refetchAllowance]);

  // Once deposit confirms, mark done and refresh balance.
  useEffect(() => {
    if (phase !== "deposit_sent") return;
    if (depositErrored) {
      setError("Deposit transaction failed");
      setPhase("input");
      return;
    }
    if (depositConfirmed) {
      setPhase("done");
      refetchBalance();
    }
  }, [phase, depositConfirmed, depositErrored, refetchBalance]);

  const handleSubmit = async () => {
    if (amountRaw <= 0n || insufficient) return;
    setError(null);

    try {
      if (needsApproval) {
        setPhase("approving");
        const hash = await writeContractAsync({
          abi: USDC_ABI,
          address: USDC_ADDRESS,
          functionName: "approve",
          args: [vault, amountRaw],
        });
        setApproveHash(hash);
        setPhase("approve_sent");
      } else {
        setPhase("depositing");
        const hash = await writeContractAsync({
          abi: VAULT_ABI,
          address: vault,
          functionName: "deposit",
          args: [amountRaw, address!],
        });
        setDepositHash(hash);
        setPhase("deposit_sent");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Transaction failed");
      setPhase("input");
    }
  };

  const buttonLabel = (() => {
    if (phase === "approving") return "Confirming approval in wallet…";
    if (phase === "approve_sent") return "Waiting for approval to confirm…";
    if (phase === "depositing") return "Confirming deposit in wallet…";
    if (phase === "deposit_sent") return "Waiting for deposit to confirm…";
    if (needsApproval && amountRaw > 0n) return "Approve & deposit";
    return "Deposit";
  })();

  return (
    <Modal title="Deposit USDC" onClose={onClose}>
      <div className="space-y-4">
        <div>
          <label className="text-data-xs uppercase tracking-widest text-text-secondary mb-1 block">
            Amount (USDC)
          </label>
          <input
            type="number"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            placeholder="0.00"
            disabled={phase !== "input"}
            className="w-full bg-bg-elev border border-border rounded px-3 py-2 text-lg data
                       focus:outline-none focus:border-accent disabled:opacity-50"
          />
          <div className="flex items-center justify-between mt-1.5 text-data-sm text-text-secondary">
            <span>Wallet balance</span>
            <button
              className="data hover:text-accent"
              onClick={() => setAmount(balanceNum.toFixed(USDC_DECIMALS))}
              disabled={phase !== "input"}
            >
              {balanceNum.toFixed(2)} USDC
            </button>
          </div>
        </div>

        {insufficient && (
          <div className="text-negative text-sm">Insufficient USDC balance</div>
        )}
        {error && <div className="text-negative text-sm">{error}</div>}

        {phase === "done" ? (
          <div className="text-positive text-sm py-2">
            Deposit confirmed. Your shares should appear in your portfolio shortly.
          </div>
        ) : (
          <button
            className="btn-primary w-full"
            disabled={amountRaw <= 0n || insufficient || phase !== "input"}
            onClick={handleSubmit}
          >
            {buttonLabel}
          </button>
        )}

        <div className="text-data-xs text-text-secondary leading-relaxed pt-2 border-t border-border-subtle">
          Funds go directly to the vault contract. The bot can trade them but cannot
          withdraw — only you can, by redeeming your share tokens.
        </div>
      </div>
    </Modal>
  );
}
