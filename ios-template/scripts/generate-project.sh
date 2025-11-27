#!/bin/bash
# Generate Xcode project from project.yml using XcodeGen
# Usage: ./scripts/generate-project.sh [app-name]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
APP_DIR="$PROJECT_ROOT/App"
APP_NAME="${1:-MyApp}"

echo "🔨 Xcode Project Generator"
echo "=========================="
echo "App Name: $APP_NAME"
echo ""

# Check for XcodeGen
if ! command -v xcodegen &> /dev/null; then
    echo "📦 XcodeGen not found. Installing via Homebrew..."
    if command -v brew &> /dev/null; then
        brew install xcodegen
    else
        echo "❌ Homebrew not found. Please install XcodeGen manually:"
        echo "   brew install xcodegen"
        echo "   or: mint install yonaskolb/XcodeGen"
        exit 1
    fi
fi

echo "✅ XcodeGen $(xcodegen --version)"

# Update project.yml with custom app name if specified
if [[ "$APP_NAME" != "MyApp" ]]; then
    echo ""
    echo "📝 Updating project configuration for '$APP_NAME'..."

    # Create a temporary modified project.yml
    sed -e "s/name: MyApp/name: $APP_NAME/g" \
        -e "s/MyApp:/$APP_NAME:/g" \
        -e "s/MyAppTests:/${APP_NAME}Tests:/g" \
        -e "s/com.example.myapp/com.example.$(echo "$APP_NAME" | tr '[:upper:]' '[:lower:]')/g" \
        -e "s/MyApp.app/$APP_NAME.app/g" \
        "$APP_DIR/project.yml" > "$APP_DIR/project.yml.tmp"

    mv "$APP_DIR/project.yml.tmp" "$APP_DIR/project.yml"

    # Rename source files if needed
    if [[ -f "$APP_DIR/Sources/App/AppMain.swift" ]]; then
        sed -i '' "s/MyApp/$APP_NAME/g" "$APP_DIR/Sources/App/AppMain.swift"
    fi
fi

# Generate Xcode project
echo ""
echo "🚀 Generating Xcode project..."
cd "$APP_DIR"
xcodegen generate

# Success message
echo ""
echo "✅ Project generated successfully!"
echo ""
echo "📂 Generated files:"
echo "   $APP_DIR/$APP_NAME.xcodeproj"
echo ""
echo "🎯 Next steps:"
echo "   1. Open in Xcode:  open $APP_DIR/$APP_NAME.xcodeproj"
echo "   2. Select your development team in Signing & Capabilities"
echo "   3. Build and run: Cmd+R"
echo ""
echo "💡 Tips:"
echo "   - Use Claude Code's /build command for quick builds"
echo "   - Run tests with /run-tests"
echo "   - Add new screens with /add-screen"
