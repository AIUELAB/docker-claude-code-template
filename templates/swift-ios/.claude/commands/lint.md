# Run SwiftLint

Analyze code quality using SwiftLint.

## Usage
- `/lint` - Lint all Swift files
- `/lint --fix` - Auto-fix violations where possible
- `/lint App/Sources/Features` - Lint specific directory

## Steps

1. Check if SwiftLint is installed:

```bash
if ! command -v swiftlint &> /dev/null; then
    echo "Installing SwiftLint..."
    brew install swiftlint
fi
```

2. Run SwiftLint:

```bash
# Lint all files
swiftlint lint --reporter json

# Auto-fix
swiftlint lint --fix

# Specific directory
swiftlint lint --path App/Sources/Features
```

3. Parse and categorize results:
   - Errors (must fix)
   - Warnings (should fix)
   - By rule type (line length, naming, etc.)

4. Report findings with suggestions

## Output Format

```
🔍 SwiftLint Results
====================
❌ Errors: X
⚠️ Warnings: Y

Top Issues:
1. line_length (15 violations)
   - Consider extracting long views into subviews

2. force_unwrapping (3 violations)
   - Use optional binding or nil coalescing

Files with Most Issues:
- HomeView.swift: 5 issues
- SettingsViewModel.swift: 3 issues

[Detailed list if requested]
```

## SwiftLint Configuration

Ensure `.swiftlint.yml` exists with appropriate rules:

```yaml
disabled_rules:
  - trailing_whitespace
opt_in_rules:
  - empty_count
  - closure_spacing
line_length:
  warning: 120
  error: 200
file_length:
  warning: 400
  error: 1000
```
