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
        background: "var(--background)",
        foreground: "var(--foreground)",
        "electric-blue": {
          DEFAULT: "#0040FF",
          light: "#0055FF",
          muted: "#3366FF",
        },
        navy: "#0A0A2E",
        "amber-gold": {
          DEFAULT: "#CC8800",
          light: "#FFB870",
        },
        "scorecard-bg": "#E8E8EA",
        "cyan-accent": "#00D4FF",
        "gray-1": "#F5F5F7",
        "gray-2": "#E8E8EA",
        "gray-3": "#D1D1D6",
      },
      borderRadius: {
        card: "22px",
        section: "40px",
        "section-md": "32px",
        "section-sm": "28px",
      },
      fontFamily: {
        display: ["var(--font-playfair)", "serif"],
        body: ["var(--font-inter)", "sans-serif"],
      },
      keyframes: {
        pulse: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.5" },
        },
      },
      animation: {
        "pulse-live": "pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      },
    },
  },
  plugins: [],
};
export default config;
