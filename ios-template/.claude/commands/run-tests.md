# Run Tests

Execute unit tests and report results.

## Usage
- `/run-tests` - Run all tests
- `/run-tests UnitTests` - Run specific test target
- `/run-tests HomeViewModelTests` - Run specific test class

## Steps

1. Determine test scope from arguments: $ARGUMENTS

2. Run tests using XcodeBuildMCP or xcodebuild:

```bash
# All tests
xcodebuild test \
  -scheme App \
  -destination 'platform=iOS Simulator,name=iPhone 15' \
  -resultBundlePath TestResults.xcresult

# Specific test class
xcodebuild test \
  -scheme App \
  -destination 'platform=iOS Simulator,name=iPhone 15' \
  -only-testing:AppTests/{TestClassName}
```

3. Parse and report results:
   - Total tests run
   - Passed/Failed count
   - Failed test details (if any)
   - Test duration

4. If tests fail, analyze failures and suggest fixes

## Output Format

```
📊 Test Results
===============
✅ Passed: X
❌ Failed: Y
⏱️ Duration: Z seconds

Failed Tests:
- TestClassName.testMethod: Error message

Suggestions:
- [Fix suggestions if applicable]
```
