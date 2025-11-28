# Run linting and formatting

Execute code quality checks using ESLint and Prettier.

## Commands

```bash
# ESLint - Check for issues
npm run lint

# ESLint - Auto-fix issues
npm run lint -- --fix

# Prettier - Format all files
npm run format

# TypeScript - Type check
npm run typecheck

# Run all checks
make check  # lint + typecheck
```

## Pre-commit

If you're using lint-staged and husky:

```bash
# Install husky
npx husky install

# Add pre-commit hook
npx husky add .husky/pre-commit "npx lint-staged"
```

## Configuration Files

- `.eslintrc.json` - ESLint configuration
- `.prettierrc` - Prettier configuration
- `tsconfig.json` - TypeScript configuration

## Common Issues

### "Parsing error: Cannot find module 'next/babel'"

Add to `.eslintrc.json`:
```json
{
  "extends": "next/core-web-vitals"
}
```

### Import order issues

Configure import sorting in ESLint or use `@trivago/prettier-plugin-sort-imports`
