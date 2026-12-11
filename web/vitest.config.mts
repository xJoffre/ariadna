import path from "node:path";

import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": path.resolve(import.meta.dirname) } },
  test: {
    environment: "jsdom",
    env: { NEXT_PUBLIC_API_URL: "http://api.test" },
    setupFiles: ["./lib/i18n.ts"],
  },
});
