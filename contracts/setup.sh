#!/usr/bin/env bash
# Install Foundry dependencies. Run once after cloning.
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -d "lib/forge-std" ]; then
    forge install foundry-rs/forge-std --no-commit
fi

if [ ! -d "lib/openzeppelin-contracts" ]; then
    forge install OpenZeppelin/openzeppelin-contracts --no-commit
fi

echo "Dependencies installed. Run: forge build && forge test -vv"
