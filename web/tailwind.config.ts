import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#070B14",
          900: "#0B1120",
          800: "#111827",
          700: "#1E293B",
        },
        gold: {
          700: "#7C580B",
          600: "#9E7316",
          500: "#B8860B",
          400: "#D4AF37",
          200: "#F3E5AB",
        },
      },
      fontFamily: {
        serif: ['"Times New Roman"', "Times", "Georgia", "serif"],
        sans: ['"Inter"', "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
