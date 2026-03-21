import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        accent:     "#22C55E",
        primary:    "#4cd6ff",
        surface:    "#111317",
        "text-main":  "#e2e2e8",
        "text-muted": "#8b90a0",
      },
      fontFamily: {
        sans:    ["var(--font-inter)"],
        display: ["var(--font-space-grotesk)"],
        mono:    ["var(--font-jetbrains-mono)"],
      },
    },
  },
  plugins: [],
};
export default config;
