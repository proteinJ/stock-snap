// @ts-check
const { defineConfig } = require('@playwright/test');

module.exports = defineConfig({
  testDir: '.',
  use: {
    baseURL: 'http://localhost:8000',
    // 실패한 테스트만 스크린샷을 test-results/에 남긴다 (CI가 아티팩트로 올린다)
    screenshot: 'only-on-failure',
  },
  webServer: {
    command: 'python3 -m http.server 8000 --directory ../site',
    url: 'http://localhost:8000',
    reuseExistingServer: !process.env.CI,
  },
});
