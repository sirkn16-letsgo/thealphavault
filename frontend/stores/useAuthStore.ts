import { create } from "zustand";
import { clearAuth, getStoredToken, getStoredWallet } from "@/lib/auth";

interface AuthState {
  token: string | null;
  wallet: string | null;
  setAuth: (token: string, wallet: string) => void;
  hydrate: () => void;
  signOut: () => void;
  isAuthed: () => boolean;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: null,
  wallet: null,
  setAuth: (token, wallet) => set({ token, wallet: wallet.toLowerCase() }),
  hydrate: () => {
    set({ token: getStoredToken(), wallet: getStoredWallet() });
  },
  signOut: () => {
    clearAuth();
    set({ token: null, wallet: null });
  },
  isAuthed: () => !!get().token,
}));
