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
        sahahly: {
          bg: "#F4F7FC",
          surface: "#FFFFFF",
          surface2: "#EEF3FB",
          stripe: "#E4ECF8",
          border: "#D3DEEE",
          navy: "#12224F",
          slate: "#4A5A78",
          blue: "#2E8BF0",
          blueStrong: "#1668C9",
          blueActive: "#0f57ad",
          teal: "#0d9488",
          tealText: "#0b6f66",
          warnBg: "#FDF1D6",
          warnText: "#8a5a00",
          okBg: "#DDF3E6",
          okText: "#156B3A",
          err: "#C0392B",
        },
      },
      fontFamily: {
        sans: ["var(--font-jakarta)", "var(--font-cairo)", "system-ui", "sans-serif"],
        arabic: ["var(--font-cairo)", "var(--font-jakarta)", "system-ui", "sans-serif"],
      },
      boxShadow: {
        card: "0 10px 28px rgba(18, 34, 79, 0.06)",
        soft: "0 4px 14px rgba(18, 34, 79, 0.05)",
        btn: "0 4px 14px rgba(46, 139, 240, 0.28)",
      },
    },
  },
  plugins: [],
};

export default config;
