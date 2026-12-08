/** Kyiv Radar — static Tailwind build (replaces the runtime CDN).
 *  The config mirrors the inline `tailwind.config` block in index.html so the
 *  compiled CSS matches what the CDN generated at runtime. */
module.exports = {
  content: [
    "../index.html",
    "../*.js",
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          950: "#000000",
          900: "#1c1c1e",
          850: "#2c2c2e",
          800: "#3a3a3c",
          700: "#48484a",
        },
        apple: {
          blue: "#0a84ff",
          green: "#30d158",
          orange: "#ff9f0a",
          red: "#ff453a",
          gray: "#8e8e93",
          grayDark: "#636366",
        },
      },
      borderRadius: {
        "ios-card": "20px",
        "ios-sheet": "26px",
        "ios-btn": "14px",
      },
    },
  },
  corePlugins: { preflight: true },
};
