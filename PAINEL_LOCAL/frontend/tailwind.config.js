/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        sand: "#f8fafc",
        panel: "#ffffff",
        ink: "#0f172a",
        muted: "#475569",
        accent: "#0d9488",
        accentSoft: "#ccfbf1",
        amber: "#f59e0b",
        amberSoft: "#fef3c7",
        blue: "#2563eb",
        blueSoft: "#dbeafe",
        danger: "#dc2626",
        dangerSoft: "#fee2e2",
        line: "#e2e8f0"
      },
      boxShadow: {
        panel: "0 4px 24px rgba(15, 23, 42, 0.08)"
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
        display: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
        body: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
        mono: ["Consolas", "Courier New", "monospace"]
      },
      backgroundImage: {
        shell:
          "radial-gradient(circle at top left, rgba(13, 148, 136, 0.08), transparent 28%), radial-gradient(circle at top right, rgba(37, 99, 235, 0.06), transparent 32%), linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%)"
      }
    }
  },
  plugins: []
};
