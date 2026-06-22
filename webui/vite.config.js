import { defineConfig } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";

// SPA estática: o build gera dist/ (servido por nginx em Docker)
// Servidor de dev e preview na porta 8000
export default defineConfig({
  plugins: [svelte()],
  server: { host: true, port: 8000, strictPort: false },
  preview: { port: 8000, strictPort: false },
});
