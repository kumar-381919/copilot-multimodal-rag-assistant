const { defineConfig } = require('cypress')

module.exports = defineConfig({
  e2e: {
    specPattern: 'cypress/e2e/**/*.cy.{js,ts}',
    supportFile: 'cypress/support/e2e.js',
    baseUrl: 'http://localhost:3000',
    setupNodeEvents(on, config) {
      // no-op for now; add plugins if needed
      return config
    }
  }
})
