/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ivory: "#F6F0E5",
        terracotta: "#B85C38",
        espresso: "#35241D",
        gold: "#C49A56",
        olive: "#777B52",
        cream: "#EFE4D2",
        sand: "#E4D4BC",
        walnut: "#5A3D2B",
        sage: "#DDE1D1",
        charcoal: "#302B27",
      },
      fontFamily: {
        serif: ['"Playfair Display"', '"Cormorant Garamond"', "Georgia", "serif"],
        sans: ['"DM Sans"', '"Inter"', '"Noto Sans Tamil"', "system-ui", "sans-serif"],
        tamil: ['"Noto Sans Tamil"', '"DM Sans"', "sans-serif"],
      },
      boxShadow: {
        heritage: "0 14px 38px -14px rgba(53, 36, 29, 0.16)",
        loom: "0 8px 24px -8px rgba(184, 92, 56, 0.22)",
      },
    },
  },
  plugins: [],
};
