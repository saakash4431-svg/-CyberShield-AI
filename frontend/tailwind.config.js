/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        base: {
          950: "#0a0e14",
          900: "#0e131b",
          850: "#121826",
          800: "#161d2e",
          700: "#1e273a",
          600: "#2a3550",
          500: "#3d4a6b",
        },
        ink: {
          100: "#e8ecf5",
          300: "#aeb8d1",
          500: "#7c88ab",
        },
        signal: {
          teal: "#3ecf9e",
          cyan: "#4fb8e0",
          amber: "#e0a13e",
          orange: "#e0793e",
          red: "#e05f5f",
          crimson: "#c2385a",
        },
      },
      fontFamily: {
        sans: ["'Manrope'", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      boxShadow: {
        panel: "0 1px 0 rgba(255,255,255,0.03) inset, 0 8px 24px -8px rgba(0,0,0,0.5)",
      },
    },
  },
  plugins: [],
}
