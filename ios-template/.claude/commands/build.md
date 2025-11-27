# Build Project

Build the iOS project and report results.

## Usage
- `/build` - Build for Debug (default)
- `/build release` - Build for Release
- `/build clean` - Clean and build

## Steps

1. Parse arguments: $ARGUMENTS

2. Execute build:

```bash
# Debug build
xcodebuild build \
  -scheme App \
  -destination 'platform=iOS Simulator,name=iPhone 15' \
  -configuration Debug

# Release build
xcodebuild build \
  -scheme App \
  -destination 'generic/platform=iOS' \
  -configuration Release

# Clean build
xcodebuild clean build \
  -scheme App \
  -destination 'platform=iOS Simulator,name=iPhone 15'
```

3. Report results:
   - Build status (Success/Failure)
   - Build duration
   - Warnings count
   - Errors (if any)

4. If build fails, analyze errors and suggest fixes

## Output Format

```
🔨 Build Results
================
Status: ✅ Success / ❌ Failed
Configuration: Debug/Release
Duration: X seconds
Warnings: Y

[If failed]
Errors:
- File:Line - Error message

Suggested Fixes:
- [Fix suggestions]
```
