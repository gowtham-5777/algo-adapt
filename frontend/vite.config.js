import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { monacoAssets } from "./monacoAssets.js";

export default defineConfig({
  plugins: [react(), tailwindcss(), monacoAssets()],
  build: {
    rolldownOptions: {
      onwarn(warning, defaultHandler) {
        // React Compiler's source-only opt-out has no runtime bundle semantics.
        if (
          warning.code === "MODULE_LEVEL_DIRECTIVE" &&
          warning.message.includes("use no memo") &&
          warning.message.includes("react-compiler-runtime")
        )
          return;
        defaultHandler(warning);
      },
    },
  },
  define: {
    __NEON_PUBLIC_CONFIG__: JSON.stringify({
      authUrl: "",
      realtimeUrl: "",
      functionUrl: "",
    }),
  },
  server: {
    port: 5173,
    strictPort: true,
    proxy: { "/api/v1": "http://127.0.0.1:8000" },
  },
});