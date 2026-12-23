import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#F7F5EE",
        ivory: "#FFFFFF",
        panel: "#EFECE3",
        hairline: "#DDD8CA",
        "hairline-strong": "#C4BEB0",
        charcoal: "#0F172A",
        graphite: "#334155",
        stone: "#64748B",
        forest: "#15803D",
        "forest-soft": "#DCFCE7",
        olive: "#B45309",
        "olive-soft": "#FEF3C7",
        sky: "#0284C7",
        "sky-soft": "#E0F2FE",
        terracotta: "#DC2626",
        "terracotta-soft": "#FEE2E2",
      },
      fontFamily: {
        sans: [
          "IBM Plex Sans",
          "Segoe UI",
          "-apple-system",
          "BlinkMacSystemFont",
          "Helvetica Neue",
          "Arial",
          "sans-serif",
        ],
        mono: [
          "IBM Plex Mono",
          "JetBrains Mono",
          "Cascadia Code",
          "Consolas",
          "ui-monospace",
          "SFMono-Regular",
          "monospace",
        ],
      },
    },
  },
  plugins: [],
};

export default config;
