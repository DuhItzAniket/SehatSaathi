/// <reference types="vitest/jsdom" />
import '@testing-library/jest-dom/vitest'

// Use the browser emulator's in-memory store, not Node 25's native storage.
// Vitest exposes this JSDOM instance: https://vitest.dev/config/environment
Object.defineProperty(globalThis, 'localStorage', {
  configurable: true, get: () => jsdom.window.localStorage,
})
