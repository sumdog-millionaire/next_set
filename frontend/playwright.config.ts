import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests/e2e',
  use: {
    baseURL: 'http://127.0.0.1:5174',
  },
  webServer: {
    command: 'npm run dev -- --host 127.0.0.1 --port 5174 --strictPort',
    url: 'http://127.0.0.1:5174',
    // Placeholder Firebase config: the smoke test renders the page but never signs in
    env: {
      VITE_API_URL: 'http://127.0.0.1:8000',
      VITE_FIREBASE_API_KEY: 'e2e-placeholder',
      VITE_FIREBASE_AUTH_DOMAIN: 'e2e-placeholder.firebaseapp.com',
      VITE_FIREBASE_PROJECT_ID: 'e2e-placeholder',
      VITE_FIREBASE_APP_ID: 'e2e-placeholder',
    },
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
})
