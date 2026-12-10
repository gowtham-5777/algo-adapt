import { defineConfig, loadEnv } from "vite";
import { fileURLToPath } from "node:url";
import { functionBaseUrl } from "@neon/env";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { monacoAssets } from "./monacoAssets.js";

export default defineConfig(({ mode }) => {
  const root = fileURLToPath(new URL("..", import.meta.url));
  const env = loadEnv(mode, root, "");
  // Explicit public allowlist: database, gateway and signing secrets never enter the bundle.
  const publicConfig = {
    authUrl: env.NEON_AUTH_BASE_URL || "",
    realtimeUrl: env.NEON_REALTIME_URL || "",
    functionUrl:
      env.NEON_BRANCH_ID && env.NEON_FUNCTION_HOST_SUFFIX
        ? functionBaseUrl("curriculum", env)
        : "",
  };
  return {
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
    define: { __NEON_PUBLIC_CONFIG__: JSON.stringify(publicConfig) },
    server: {
      port: 5173,
      strictPort: true,
      proxy: { "/api/v1": "http://127.0.0.1:8000" },
    },
  };
});
