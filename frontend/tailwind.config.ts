import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./pages/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#2563EB", // blue-600
        },
        warning: {
          DEFAULT: "#FACC15", // yellow-400
        },
        danger: {
          DEFAULT: "#DC2626", // red-600
        },
        success: {
          DEFAULT: "#16A34A", // green-600
        },
      },
    },
  },
  plugins: [],
};

export default config;

