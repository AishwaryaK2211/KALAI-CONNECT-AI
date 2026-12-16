import { defineConfig } from "vite";

// Backend address for the dev proxy (override with KALAI_BACKEND_URL if the API runs elsewhere).
const BACKEND = process.env.KALAI_BACKEND_URL || "http://127.0.0.1:8000";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    // Local only by default. To test QR codes from a phone on the same Wi-Fi: set KALAI_HOST=0.0.0.0 and
    // PUBLIC_BASE_URL=http://<this-PC-LAN-IP>:5173 in backend/.env, then restart both servers.
    host: process.env.KALAI_HOST || "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": {
        target: BACKEND,
        changeOrigin: true,
      },
      "/uploads": {
        target: BACKEND,
        changeOrigin: true,
      },
    },
  },
});
