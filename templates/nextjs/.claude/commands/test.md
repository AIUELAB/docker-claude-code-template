# Run tests

Execute the test suite using Vitest for unit tests or Playwright for E2E tests.

## Unit Tests (Vitest)

```bash
# Run all tests
npm test

# Watch mode
npm run test:watch

# With coverage
npm run test:coverage

# Run specific test file
npx vitest run src/components/Button/Button.test.tsx

# Run tests matching pattern
npx vitest run -t "should render"
```

## E2E Tests (Playwright)

```bash
# Run all E2E tests
npm run test:e2e

# UI mode (interactive)
npm run test:e2e:ui

# Run specific test file
npx playwright test tests/home.spec.ts

# Debug mode
npx playwright test --debug

# Generate tests
npx playwright codegen localhost:3000
```

## Test Structure

```
tests/
├── unit/              # Unit tests (collocated with components)
└── e2e/               # E2E tests
    ├── home.spec.ts
    └── auth.spec.ts
```

## Best Practices

1. **Unit Tests**: Test components in isolation
2. **E2E Tests**: Test critical user flows
3. **Coverage**: Aim for 80%+ coverage on critical paths
4. **Mocking**: Use MSW for API mocking
