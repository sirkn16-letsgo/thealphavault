import { create } from "zustand";
import { api } from "@/lib/api";
import type { PortfolioSummary } from "@/lib/types";

interface PortfolioState {
  summary: PortfolioSummary | null;
  loading: boolean;
  error: string | null;
  refresh: (wallet: string) => Promise<void>;
  clear: () => void;
}

export const usePortfolioStore = create<PortfolioState>((set) => ({
  summary: null,
  loading: false,
  error: null,
  refresh: async (wallet: string) => {
    set({ loading: true, error: null });
    try {
      const summary = await api.getPortfolio(wallet);
      set({ summary, loading: false });
    } catch (e) {
      set({ error: e instanceof Error ? e.message : "Failed to load portfolio", loading: false });
    }
  },
  clear: () => set({ summary: null, error: null, loading: false }),
}));
