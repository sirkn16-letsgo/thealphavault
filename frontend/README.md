# Frontend — Prediction Strategy Marketplace

Next.js 14 (App Router) + TypeScript + Tailwind. Wallet flow via wagmi + viem +
RainbowKit. State via Zustand. Charts via Recharts.

## Layout

```
frontend/
├── app/
│   ├── layout.tsx              root layout, mounts Providers + Navbar
│   ├── providers.tsx           WagmiProvider + QueryClient + RainbowKitProvider
│   ├── globals.css             Tailwind + dark-theme tokens
│   ├── page.tsx                Landing
│   ├── strategies/page.tsx     Marketplace listing (server component)
│   ├── strategies/[id]/page.tsx Strategy profile (server component)
│   └── portfolio/page.tsx      Portfolio dashboard (client, requires wallet)
├── components/                 UI building blocks
├── lib/                        wagmi config, ABIs, API client, types, formatters
└── stores/                     Zustand stores (auth, portfolio)
```

## Local dev

```bash
npm install
npm run dev
```

Then open http://localhost:3000. Backend must be running at http://localhost:8000
(or override via `NEXT_PUBLIC_API_URL`).

## Auth flow

1. User connects wallet via RainbowKit
2. `WalletConnect` detects connection and calls `/api/auth/nonce` to get a sign-in message
3. wagmi prompts the user to sign the message in their wallet
4. Signature is exchanged for a JWT via `/api/auth/login`
5. JWT is stored in localStorage; subsequent API calls include the bearer token

The flow is idempotent — re-renders won't re-prompt as long as the stored token's
wallet matches the connected address.

## Deposit flow

The deposit modal is a 2-tx state machine:

1. **Approve** USDC for the vault (skipped if existing allowance is sufficient)
2. **Deposit** USDC into the vault, receiving share tokens

Each transaction goes through `useWriteContract` and waits for confirmation via
`useWaitForTransactionReceipt`. Phase transitions are driven by `useEffect` watching
the receipt status, not by polling.

## Required env vars

- `NEXT_PUBLIC_API_URL` — backend URL
- `NEXT_PUBLIC_WALLETCONNECT_PROJECT_ID` — get one free at https://cloud.walletconnect.com
- `NEXT_PUBLIC_VAULT_FACTORY_ADDRESS` — populated after contract deploy
- `NEXT_PUBLIC_USDC_ADDRESS` — testnet USDC (or MockUSDC) address
- `NEXT_PUBLIC_CHAIN_ID` — 80002 for Polygon Amoy

## Theme

Dark-only by default. Tokens defined in `tailwind.config.ts`:
- `bg`, `bg-panel`, `bg-elev` — surface elevations
- `text-primary`, `text-secondary`, `text-muted`
- `accent` (cyan), `positive`, `negative`, `warning`
- `data` utility class for tabular numbers (mono + tabular-nums)
