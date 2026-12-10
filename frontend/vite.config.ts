import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  // Use a relative env directory so no Node.js typings are required here.
  const env = loadEnv(mode, ".", "");
  const backendTarget = env.VITE_BACKEND_URL || "http://localhost:8000";

  return {
    server: {
      proxy: {
        "/api": {
          target: backendTarget,
          changeOrigin: true,
        },
      },
    },
    preview: {
      proxy: {
        "/api": {
          target: backendTarget,
          changeOrigin: true,
        },
      },
    },
  };
});
