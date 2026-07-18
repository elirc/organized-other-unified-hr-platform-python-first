import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        page: "#f6f8fb",
        panel: "#ffffff",
        line: "#d7deea",
        ink: "#0f172a",
        muted: "#5b6578",
        accent: "#0f766e",
        accentSoft: "#d9f0ed",
        warning: "#a16207",
        danger: "#b42318",
      },
      boxShadow: {
        panel: "0 18px 50px rgba(15, 23, 42, 0.08)",
      },
      borderRadius: {
        "2xl": "1.25rem",
      },
    },
  },
  plugins: [],
};

export default config;
