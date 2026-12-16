module.exports = {
  content: [
    "./src/zentriq/ui/landing.html",
    "./src/zentriq/ui/demo.html",
    "./src/zentriq/ui/signup.html",
    "./src/zentriq/ui/login.html",
    "./src/zentriq/ui/onboarding.html",
    "./src/zentriq/ui/docs.html",
    "./src/zentriq/site.py",
    "./src/zentriq/compare.py",
    "./src/zentriq/docs_site.py",
  ],
  theme: {
    extend: {
      colors: {
        ink: "#171717",
        muted: "#525252",
        faint: "#737373",
        line: "#E5E5E5",
        wash: "#FAFAF9",
        mark: "#E4F87A",
        good: "#15803D",
      },
      borderRadius: { DEFAULT: "4px", sm: "3px", md: "5px" },
      fontFamily: {
        sans: ['"Geist"', "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ['"Geist Mono"', "ui-monospace", "monospace"],
      },
      maxWidth: { shell: "1120px" },
    },
  },
};
