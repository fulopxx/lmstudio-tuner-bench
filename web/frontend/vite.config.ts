// Vite: development server on 127.0.0.1:5173, /api passed to the web server on 127.0.0.1:8770
// (architecture section 11.1, decision 8). Vitest runs the component tests in jsdom.
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    // changeOrigin: the server accepts only its own Host header (WEB-20); start it with --dev for the Origin check
    proxy: { "/api": { target: "http://127.0.0.1:8770", changeOrigin: true } },
  },
  build: { outDir: "dist", emptyOutDir: true },
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"],
    setupFiles: ["src/test-setup.ts"],
  },
});
