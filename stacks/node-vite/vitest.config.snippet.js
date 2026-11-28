// Agrega esto a vite.config.js (bloque `test`), con devDependencies:
//   vitest jsdom @testing-library/react @testing-library/dom @playwright/test
export default {
  test: {
    include: ["src/**/*.test.{js,jsx,ts,tsx}"], // las E2E viven en e2e/ y corren con Playwright
    environment: "jsdom",
    restoreMocks: true,
  },
};
