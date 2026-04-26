"use client";

import { ConnectButton } from "@rainbow-me/rainbowkit";
import { useEffect, useRef } from "react";
import { useAccount, useSignMessage } from "wagmi";

import { performSignIn } from "@/lib/auth";
import { useAuthStore } from "@/stores/useAuthStore";

/**
 * Wallet UI + auth side-effect.
 *
 * On first wallet connect (or after disconnect/reconnect with a new address),
 * automatically prompt the user to sign in. JWT is stored in localStorage and
 * mirrored into useAuthStore so the rest of the app sees it.
 */
export function WalletConnect() {
  const { address, isConnected } = useAccount();
  const { signMessageAsync } = useSignMessage();
  const { token, wallet, setAuth, signOut } = useAuthStore();

  // Guard against repeated sign-in prompts on every re-render
  const inFlight = useRef(false);

  useEffect(() => {
    const ensureAuth = async () => {
      if (!isConnected || !address) {
        if (token) signOut();
        return;
      }
      if (token && wallet === address.toLowerCase()) return;
      if (inFlight.current) return;

      inFlight.current = true;
      try {
        const { token: newToken } = await performSignIn(address, signMessageAsync);
        setAuth(newToken, address);
      } catch (e) {
        console.error("sign-in failed", e);
      } finally {
        inFlight.current = false;
      }
    };
    ensureAuth();
  }, [address, isConnected, token, wallet, signMessageAsync, setAuth, signOut]);

  return <ConnectButton showBalance={false} chainStatus="icon" />;
}
