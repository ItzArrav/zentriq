module.exports = {
  content: ["./src/zentriq/ui/index.html", "./src/zentriq/ui/admin.html"],
  theme: {
    extend: {
      colors: {
        ink: "#0A0A0A",
        panel: "#141414",
        panel2: "#191919",
        raised: "#222222",
        line: "#2A2A2A",
        accent: "#E4F87A",
        accent2: "#D8EF5F",
      },
      borderRadius: { sm: "2px", DEFAULT: "3px", md: "4px", lg: "6px", xl: "8px" },
      fontFamily: {
        sans: ['"Geist"', "ui-sans-serif", "system-ui", "sans-serif"],
        display: ['"Geist"', "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ['"Geist Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
};
