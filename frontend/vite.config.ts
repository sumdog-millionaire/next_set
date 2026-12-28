import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // "@/components/..." means "src/components/..."; tsconfig.app.json says the same to TypeScript
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
})
