import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#070811",
        surface: "#0F1224",
        card: "#151933",
        border: "#252B52",
      },
      backgroundImage: {
        "brand-gradient": "linear-gradient(135deg, #8B5CF6 0%, #3B82F6 55%, #06B6D4 100%)",
        "hero-radial":
          "radial-gradient(ellipse 80% 50% at 50% -15%, rgba(139,92,246,0.34), rgba(37,99,235,0.14) 50%, transparent 75%)",
      },
      boxShadow: {
        glow: "0 0 36px -8px rgba(124, 58, 237, 0.55)",
      },
      keyframes: {
        floatSlow: {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-6px)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
      },
      animation: {
        "float-slow": "floatSlow 6s ease-in-out infinite",
        shimmer: "shimmer 2.4s linear infinite",
      },
    },
  },
  plugins: [],
};

export default config;
