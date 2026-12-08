import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests', workers: 1, retries: 0, timeout: 60000,
  use: { baseURL: 'http://127.0.0.1:5173', launchOptions: { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', timeout: 20000 } },
  webServer: [
    { command: process.env.SLAX_TEST_PYTHON === 'python' ? 'python ../scripts/serve-test.py' : '../.venv/bin/python ../scripts/serve-test.py', url: 'http://127.0.0.1:18120/api/health/live', reuseExistingServer: false },
    { command: 'npm run dev -- --port 5173', url: 'http://127.0.0.1:5173', reuseExistingServer: false },
  ],
})
