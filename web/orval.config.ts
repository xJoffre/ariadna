import { defineConfig } from "orval";

export default defineConfig({
  ariadna: {
    input: { target: "../api/openapi.json" },
    output: {
      client: "fetch",
      mode: "single",
      target: "api/client.ts",
      schemas: { path: "api/model", type: "zod" },
      clean: true,
      override: { mutator: { path: "lib/http.ts", name: "request" } },
    },
  },
});
