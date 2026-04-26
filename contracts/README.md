# Contracts — Prediction Strategy Marketplace

Foundry project for the on-chain vault infrastructure.

## Components

- **`StrategyVault.sol`** — ERC-4626 vault per strategy. Holds user USDC deposits, mints share tokens, gates trade execution behind `TRADER_ROLE` against an admin-allowlisted target set, enforces drawdown breaker / AUM cap / withdrawal windows / high-water-mark performance fees.
- **`VaultFactory.sol`** — Admin-only factory + registry of deployed vaults.

## Setup

```bash
./setup.sh           # installs forge-std and openzeppelin-contracts
forge build
forge test -vv
```

## Deploy to Polygon Amoy

```bash
export ADMIN_PRIVATE_KEY=0x...                # funded with test MATIC
export POLYGON_RPC_URL=https://rpc-amoy.polygon.technology

# 1) Deploy factory + (mock) USDC
forge script script/Deploy.s.sol --rpc-url amoy --broadcast --private-key $ADMIN_PRIVATE_KEY -vvvv

# 2) Deploy a strategy vault
export VAULT_FACTORY_ADDRESS=0x...            # from step 1 output
export USDC_ADDRESS=0x...                     # from step 1 output (or real USDC)
export STRATEGY_NAME="Momentum"
export STRATEGY_SYMBOL=svMOM
export BOT_WALLET_ADDRESS=0x...
export CREATOR_ADDRESS=0x...
export PLATFORM_FEE_RECEIVER=0x...
export AUM_CAP=100000000000                   # 100K USDC (6 decimals)
export PERF_FEE_BPS=1000                      # 10%
export PLATFORM_CUT_BPS=500                   # 5%
forge script script/DeployStrategy.s.sol --rpc-url amoy --broadcast --private-key $ADMIN_PRIVATE_KEY -vvvv
```

## Architecture notes

- **Why ERC-4626?** Standard interface across DeFi (Yearn, Aave, etc.) — share-price math is well-tested. Frontends can plug in existing SDKs.
- **Why an allowlist on `executeTrade` instead of letting the bot call any contract?** A compromised bot key is contained: it can only interact with vetted venues. Adding a new venue requires admin action.
- **Why is the breaker an opt-in `pokeBreaker`?** Trade execution and deposits/withdrawals auto-call it. External off-chain losses (e.g. unrealized P&L on Polymarket positions) can be reflected by anyone calling `pokeBreaker()`. Cheap and permissionless.
- **Why mint shares for fees instead of transferring USDC?** Avoids needing the vault to hold idle stablecoins for fee payouts. Fee receivers can redeem their shares like any other holder, subject to withdrawal windows.
- **Creator first-loss is a soft check** in this MVP — `creatorStakeOk()` is view-only. The platform's monitoring system reads it and pauses the vault if it falls below threshold. A future hard-on-chain version would track creator vs. user shares as separate classes and apply losses asymmetrically.
