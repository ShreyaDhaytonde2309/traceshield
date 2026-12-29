import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const bank = process.env.BANK_URL ?? "http://127.0.0.1:8001";
const guard = process.env.GUARD_URL ?? "http://127.0.0.1:8002";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api/bank": {
        target: bank,
        rewrite: (path) => path.replace(/^\/api\/bank/, ""),
      },
      "^/api/authorizations$": {
        target: guard,
        rewrite: () => "/authorizations",
      },
    },
  },
});
