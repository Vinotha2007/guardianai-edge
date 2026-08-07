/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0A0D10",
        panel: "#12171C",
        panel2: "#171D23",
        line: "#232B32",
        amber: "#F5A623",
        hazard: "#E5484D",
        safe: "#33D17A",
        info: "#4C8CFF",
      },
      fontFamily: {
        display: ["Rajdhani", "Oswald", "sans-serif"],
        mono: ["IBM Plex Mono", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};
