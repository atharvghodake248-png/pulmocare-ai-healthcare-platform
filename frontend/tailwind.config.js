/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: "#102A43",
          light: "#1E3A5F",
          dark: "#0B1E33",
        },
        teal: {
          DEFAULT: "#0D9488",
          600: "#0D9488",
          700: "#0F766E",
          50: "#F0FDFA",
          100: "#CCFBF1",
        },
        surface: {
          bg: "#F5F8FC",
          card: "#FFFFFF",
          border: "#E2E8F0",
        },
        ink: {
          main: "#243B53",
          muted: "#627D98",
        },
        coral: {
          DEFAULT: "#F97360",
        },
        status: {
          success: "#16A34A",
          warning: "#D97706",
          error: "#DC2626",
        },
      },
    },
  },
  plugins: [],
};
