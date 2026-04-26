"use client";

import { api } from "./api";

const TOKEN_KEY = "predmarket_jwt";
const WALLET_KEY = "predmarket_wallet";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredWallet(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(WALLET_KEY);
}

export function clearAuth(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(WALLET_KEY);
}

/**
 * Walks the user through the sign-in flow:
 *   1. Ask backend for a nonce
 *   2. Have the user sign the message via wagmi's signMessage
 *   3. Exchange signature for a JWT
 *   4. Store JWT + wallet in localStorage
 *
 * The `signMessageAsync` callback is wired in by the consuming hook (see useAuth).
 */
export async function performSignIn(
  wallet: string,
  signMessageAsync: (args: { message: string }) => Promise<string>,
): Promise<{ token: string; user: { id: number; wallet_address: string } }> {
  const { message, nonce } = await api.getNonce(wallet);
  const signature = await signMessageAsync({ message });
  const { access_token, user } = await api.login(wallet, signature, nonce);
  localStorage.setItem(TOKEN_KEY, access_token);
  localStorage.setItem(WALLET_KEY, wallet.toLowerCase());
  return { token: access_token, user };
}
