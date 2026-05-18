# Frontend Test Dependencies

Add these to `front-end/package.json` under `devDependencies`:

```json
{
  "devDependencies": {
    "vitest": "^1.0.0",
    "@testing-library/react": "^14.1.0",
    "@testing-library/user-event": "^14.5.0",
    "@testing-library/jest-dom": "^6.1.5",
    "@vitest/ui": "^1.0.0",
    "jsdom": "^23.0.0"
  }
}
```

Add these scripts to `front-end/package.json` under `scripts`:

```json
{
  "scripts": {
    "test": "vitest",
    "test:watch": "vitest --watch",
    "test:ui": "vitest --ui",
    "test:coverage": "vitest --coverage"
  }
}
```

Then run:
```bash
npm install
npm run test
```
