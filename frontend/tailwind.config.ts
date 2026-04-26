import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        // Bloomberg-meets-DeFi dark palette
        bg: {
          DEFAULT: "#0a0d12",
          panel: "#11151c",
          elev: "#161b24",
          hover: "#1c2230",
        },
        border: {
          DEFAULT: "#1f2937",
          subtle: "#161b24",
          strong: "#374151",
        },
        text: {
          primary: "#e6e9ef",
          secondary: "#9ca3af",
          muted: "#6b7280",
          inverse: "#0a0d12",
        },
        accent: {
          DEFAULT: "#22d3ee",
          hover: "#06b6d4",
          subtle: "#0e7490",
        },
        positive: "#22c55e",
        negative: "#ef4444",
        warning: "#f59e0b",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular"],
      },
      fontSize: {
        "data-xs": ["0.6875rem", { lineHeight: "1rem" }],
        "data-sm": ["0.75rem", { lineHeight: "1.125rem" }],
      },
    },
  },
  plugins: [],
};

export default config;
