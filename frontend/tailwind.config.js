/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: { 950: "#050a1a", 900: "#0a1128", 800: "#101b3d", 700: "#1a2a5c" },
        cyan: { glow: "#22d3ee" },
        violet: { glow: "#8b5cf6" },
      },
      fontFamily: { sans: ["Inter", "system-ui", "Segoe UI", "sans-serif"] },
      keyframes: {
        fadeUp: { "0%": { opacity: "0", transform: "translateY(12px)" }, "100%": { opacity: "1", transform: "none" } },
      },
      animation: { fadeUp: "fadeUp .5s ease-out both" },
    },
  },
  plugins: [],
};
