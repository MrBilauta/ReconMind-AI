/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cyber: {
          black: "#0b0c10",
          dark: "#1f2833",
          gray: "#c5c6c7",
          light: "#f5f5f5",
          red: "#880000",
          neon: "#ff0000",
          accent: "#ff3333",
        }
      }
    },
  },
  plugins: [],
}
