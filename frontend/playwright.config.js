import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './e2e', fullyParallel: false, workers: 1, reporter: 'list',
  use: { baseURL: 'http://127.0.0.1:8765', channel: 'msedge', headless: true, viewport: { width: 1440, height: 1000 } },
  webServer: { command: '..\\.venv\\Scripts\\python.exe ..\\tests\\portal_browser_server.py', url: 'http://127.0.0.1:8765/api/health', reuseExistingServer: false, timeout: 30000 },
});
