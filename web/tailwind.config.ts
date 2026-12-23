import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#F6F3EC",
        ivory: "#FCFBF7",
        panel: "#EFEBE2",
        hairline: "#DDD7CA",
        "hairline-strong": "#C7BFAE",
        charcoal: "#1B1E1A",
        graphite: "#4A4E48",
        stone: "#6B6D65",
        forest: "#2C4A3A",
        "forest-soft": "#E5ECE7",
        olive: "#667047",
        "olive-soft": "#ECEEE3",
        terracotta: "#9E5338",
        "terracotta-soft": "#F4E8E3",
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
