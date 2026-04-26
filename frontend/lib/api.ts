import type {
  LoginResponse,
  MarketplaceStats,
  NonceResponse,
  PerformancePoint,
  PortfolioSummary,
  StrategyDetail,
  StrategySummary,
  UnsignedTx,
  UserOut,
  VaultStatus,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("content-type", "application/json");

  const token = typeof window !== "undefined" ? localStorage.getItem("predmarket_jwt") : null;
  if (token) headers.set("authorization", `Bearer ${token}`);

  const res = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new ApiError(res.status, text || res.statusText);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  // Auth
  getNonce: (wallet: string) =>
    request<NonceResponse>(`/api/auth/nonce?wallet=${encodeURIComponent(wallet)}`),
  login: (wallet: string, signature: string, nonce: string) =>
    request<LoginResponse>(`/api/auth/login`, {
      method: "POST",
      body: JSON.stringify({ wallet_address: wallet, signature, nonce }),
    }),
  me: () => request<UserOut>(`/api/users/me`),

  // Strategies
  listStrategies: (params?: {
    market_category?: string;
    platform?: string;
    risk_level?: string;
    sort_by?: string;
  }) => {
    const qs = new URLSearchParams(
      Object.entries(params || {})
        .filter(([_, v]) => v !== undefined && v !== "")
        .map(([k, v]) => [k, String(v)])
    ).toString();
    return request<StrategySummary[]>(`/api/strategies${qs ? `?${qs}` : ""}`);
  },
  getStrategy: (id: number) => request<StrategyDetail>(`/api/strategies/${id}`),
  getPerformance: (id: number, days = 30) =>
    request<PerformancePoint[]>(`/api/strategies/${id}/performance?days=${days}`),

  // Vaults
  getVaultStatus: (id: number) => request<VaultStatus>(`/api/vaults/${id}/status`),
  prepareDeposit: (id: number, amount: string) =>
    request<UnsignedTx>(`/api/vaults/${id}/deposit`, {
      method: "POST",
      body: JSON.stringify({ amount }),
    }),
  prepareWithdraw: (id: number, shares: string) =>
    request<UnsignedTx>(`/api/vaults/${id}/withdraw`, {
      method: "POST",
      body: JSON.stringify({ shares }),
    }),

  // Portfolio + analytics
  getPortfolio: (wallet: string) =>
    request<PortfolioSummary>(`/api/portfolio/${wallet.toLowerCase()}`),
  getMarketplaceStats: () => request<MarketplaceStats>(`/api/analytics/marketplace`),
};

export { ApiError };
