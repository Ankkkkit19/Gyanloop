import type { Config } from "tailwindcss";

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        heading: ["'Space Grotesk'", "sans-serif"],
        sans: ["'Inter'", "sans-serif"],
      },
      colors: {
        canvas: "var(--bg-canvas)",
        surface: "var(--bg-surface)",
        subtle: "var(--bg-subtle)",
        ink: "var(--text-primary)",
        muted: "var(--text-muted)",
        hairline: "var(--border-hairline)",
        primary: {
          DEFAULT: "var(--brand-primary)",
          fg: "var(--brand-primary-fg)",
        },
        accent: {
          DEFAULT: "var(--brand-accent)",
          fg: "var(--brand-accent-fg)",
        },
      },
      borderRadius: {
        card: "16px",
      },
    },
  },
  plugins: [],
} satisfies Config;
