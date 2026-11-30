/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./apps/**/templates/**/*.html",
    "./static/js/**/*.js"
  ],
  corePlugins: {
    preflight: false
  },
  theme: {
    extend: {
      colors: {
        vc: {
          primary: "#16845B",
          "primary-dark": "#0F6644",
          "primary-light": "#E5F4EB",
          forest: "#183B2D",
          bg: "#F5F8F6",
          card: "#FFFFFF",
          text: "#27332D",
          muted: "#84918A",
          border: "#E7ECE8",
          success: "#16A34A",
          warning: "#F59E0B",
          danger: "#DC5252",
          info: "#3B82F6"
        }
      },
      fontFamily: {
        sans: ["Inter", "Manrope", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"]
      },
      borderRadius: {
        card: "14px",
        btn: "9px"
      }
    }
  },
  plugins: []
};
