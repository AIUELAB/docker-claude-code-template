---
command: refactor
description: Refactor code for better structure and maintainability
arguments: [target, type]
---

# Refactor Command

Intelligently refactor code to improve structure, readability, and maintainability.

## Usage

```bash
/refactor [target] [type]
```

## Arguments

- `target`: File, function, or class to refactor
- `type` (optional): Specific refactoring type (extract, rename, simplify)

## Refactoring Types

### Extract
- **Extract Method** - Pull out code into new function
- **Extract Variable** - Create variable for repeated expression
- **Extract Class** - Move related methods to new class

### Rename
- **Rename Symbol** - Consistently rename across codebase
- **Rename File** - Update imports automatically

### Simplify
- **Simplify Logic** - Reduce complexity
- **Remove Duplication** - DRY principle
- **Improve Naming** - Better variable/function names

## Process

1. **Analyze** - Understand code structure and dependencies
2. **Plan** - Identify refactoring opportunities
3. **Execute** - Apply refactoring safely
4. **Test** - Verify behavior unchanged
5. **Commit** - Save changes with clear message

## Examples

```bash
/refactor src/utils.py extract         # Extract methods from utils
/refactor "class UserManager" simplify  # Simplify UserManager class
/refactor calculate_total rename        # Rename function
```

## Safety Features

- Runs tests before and after
- Creates backup branch
- Preserves functionality
- Updates all references
- Maintains type hints

## Best Practices Applied

- SOLID principles
- DRY (Don't Repeat Yourself)
- KISS (Keep It Simple)
- Clean Code principles
- PEP 8 compliance