import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#ecf6ff",
          100: "#d7ebff",
          200: "#add8ff",
          300: "#7cc0ff",
          400: "#3ea0ff",
          500: "#187dff",
          600: "#1261db",
          700: "#114eb1",
          800: "#153f8a",
          900: "#17376e",
        },
      },
      boxShadow: {
        soft: "0 8px 30px rgba(18, 38, 63, 0.08)",
      },
      fontFamily: {
        sans: [
          '"Avenir Next"',
          '"Hiragino Kaku Gothic ProN"',
          '"Yu Gothic"',
          '"Noto Sans JP"',
          "Meiryo",
          "sans-serif",
        ],
      },
      backgroundImage: {
        "hero-glow":
          "radial-gradient(circle at 10% 10%, rgba(24,125,255,0.16), transparent 45%), radial-gradient(circle at 90% 20%, rgba(17,207,176,0.14), transparent 40%)",
      },
    },
  },
  plugins: [],
};

export default config;
