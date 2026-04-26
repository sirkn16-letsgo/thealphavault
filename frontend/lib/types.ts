// Types mirror the backend Pydantic schemas. Keep in sync with backend/app/schemas/.

export type MarketCategory = "politics" | "sports" | "crypto" | "macro";
export type Platform = "polymarket" | "kalshi" | "multi";
export type RiskLevel = "conservative" | "moderate" | "aggressive";
export type StrategyStatus = "pending" | "probation" | "live" | "paused" | "retired";
export type TxStatus = "pending" | "confirmed" | "failed";

export interface StrategySummary {
  id: number;
  name: string;
  market_category: MarketCategory;
  platform: Platform;
  risk_level: RiskLevel;
  status: StrategyStatus;
  vault_address: string | null;
  aum_cap: string;
  current_aum: string;
  creator_stake_amount: string;
  sharpe_ratio: string | null;
  max_drawdown: string | null;
  total_return: string | null;
  win_rate: string | null;
}

export interface StrategyDetail extends StrategySummary {
  description: string;
  bot_docker_image: string;
  creator_id: number;
  investor_count: number;
  created_at: string;
}

export interface PerformancePoint {
  timestamp: string;
  vault_value: string;
  cumulative_return: string;
  drawdown_from_peak: string | null;
}

export interface VaultStatus {
  vault_id: number;
  strategy_id: number;
  vault_contract_address: string;
  current_value: string;
  high_water_mark: string;
  total_deposits: string;
  total_withdrawals: string;
  fee_tier_pct: string;
  is_paused: boolean;
  is_trading_halted: boolean;
  is_withdrawal_window_open: boolean;
}

export interface UnsignedTx {
  to: string;
  data: string;
  value: string;
  chain_id: number;
}

export interface UserOut {
  id: number;
  wallet_address: string;
  created_at: string;
}

export interface NonceResponse {
  message: string;
  nonce: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: UserOut;
}

export interface PortfolioPosition {
  strategy_id: number;
  strategy_name: string;
  vault_contract_address: string;
  shares_held: string;
  deposited_amount: string;
  current_value: string;
  unrealized_pnl: string;
  unrealized_pnl_pct: string;
  fees_paid: string;
}

export interface PortfolioSummary {
  wallet_address: string;
  total_deposited: string;
  total_current_value: string;
  total_unrealized_pnl: string;
  total_unrealized_pnl_pct: string;
  positions: PortfolioPosition[];
}

export interface MarketplaceStats {
  total_aum: string;
  strategy_count: number;
  investor_count: number;
  total_volume_24h: string;
}
