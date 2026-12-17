import {defineConfig} from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(),tailwindcss()],
  server: {
    host: "127.0.0.1",
    proxy: {"/api": {target:"http://127.0.0.1:8767",changeOrigin:false}}
  },
  test: {environment:"node",include:["src/**/*.test.ts"]}
});
