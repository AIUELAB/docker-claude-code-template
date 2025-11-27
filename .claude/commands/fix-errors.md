---
command: fix-errors
description: Automatically fix all errors in the codebase
arguments: [path]
---

# Fix Errors Command

This command automatically identifies and fixes errors in your codebase.

## Usage
```
/fix-errors [path]
```

## Arguments
- `path` (optional): Specific file or directory to fix. Defaults to current directory.

## What it does

1. **Analyze** - Scan for syntax errors, linting issues, and type errors
2. **Fix** - Apply automatic fixes where possible
3. **Report** - Show what was fixed and what needs manual attention

## Process

```bash
# 1. Run linters and formatters
ruff check --fix $ARGUMENTS
black $ARGUMENTS

# 2. Check for type errors
mypy $ARGUMENTS

# 3. Run tests to verify fixes
pytest tests/

# 4. Report results
```

## Examples

```
/fix-errors              # Fix all errors in project
/fix-errors src/         # Fix errors in src directory
/fix-errors src/main.py  # Fix errors in specific file
```

## Error Types Handled

- **Syntax Errors** - Python syntax issues
- **Import Errors** - Missing or incorrect imports
- **Type Errors** - Type hint mismatches
- **Linting Issues** - Style and convention violations
- **Format Issues** - Code formatting problems

## Notes

- Always creates a backup before making changes
- Runs tests after fixes to ensure nothing broke
- Some errors may require manual intervention