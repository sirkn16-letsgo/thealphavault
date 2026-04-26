import { getDefaultConfig } from "@rainbow-me/rainbowkit";
import { polygonAmoy } from "wagmi/chains";

const projectId = process.env.NEXT_PUBLIC_WALLETCONNECT_PROJECT_ID || "";

export const wagmiConfig = getDefaultConfig({
  appName: "Prediction Strategy Marketplace",
  projectId,
  chains: [polygonAmoy],
  ssr: true,
});

export const TARGET_CHAIN = polygonAmoy;
export const TARGET_CHAIN_ID = polygonAmoy.id;
