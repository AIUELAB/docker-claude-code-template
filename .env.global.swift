# ============================================
# Swift開発用グローバル環境変数
# ~/.zshrc または ~/.bashrc に追加
# ============================================

# 🌐 開発ツール（グローバル）
export DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer"
export SOURCEKIT_TOOLCHAIN_PATH="/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain"
export XCODE_PATH="/Applications/Xcode.app"

# 🔧 ビルド設定（デフォルト値）
export DEFAULT_SDK="iphoneos"
export DEFAULT_SIMULATOR="iPhone 15 Pro"
export DEFAULT_CONFIGURATION="Debug"
export BUILD_DIR="$HOME/Library/Developer/Xcode/DerivedData"

# 📦 パッケージマネージャー
export CP_HOME="$HOME/.cocoapods"
export CARTHAGE_DIR="$HOME/Library/Caches/org.carthage.CarthageKit"
export SPM_CACHE="$HOME/Library/Caches/org.swift.swiftpm"

# 🔍 コード品質ツール
export SWIFTLINT_CONFIG="$HOME/.swiftlint.yml"
export SWIFTFORMAT_CONFIG="$HOME/.swiftformat"
export PERIPHERY_CONFIG="$HOME/.periphery.yml"
export SONAR_USER_HOME="$HOME/.sonar"

# 🚀 Fastlane（グローバル）
export FASTLANE_USER=""  # 後で設定: Apple ID
export FASTLANE_SKIP_UPDATE_CHECK=1
export FASTLANE_HIDE_CHANGELOG=1
export FASTLANE_XCODEBUILD_SETTINGS_TIMEOUT=180
export FASTLANE_XCODE_LIST_TIMEOUT=120
export DELIVER_ITMSTRANSPORTER_ADDITIONAL_UPLOAD_PARAMETERS="-t DAV"

# 📱 シミュレータ設定
export SIMULATOR_DEVICE_NAME="iPhone 15 Pro"
export SIMULATOR_RUNTIME="iOS 17.5"
export SIMULATOR_UDID=""  # 自動検出

# 🔐 証明書管理（Match）
export MATCH_TYPE="development"  # または adhoc, appstore
export MATCH_READONLY=false
export MATCH_FORCE_ENTERPRISE=false

# 📊 テスト・CI
export XCPRETTY_OPTIONS="--color --simple"
export SCAN_SLACK_URL=""  # Slack通知用
export SCAN_CLEAN=true
export SCAN_OUTPUT_TYPES="html,junit"

# 🌍 ローカライゼーション
export DEFAULT_LANGUAGE="en"
export SUPPORTED_LANGUAGES="en,ja,es,fr,de,zh-Hans,zh-Hant"

# 🎨 アセット生成
export SWIFTGEN_CONFIG="$HOME/.swiftgen.yml"
export SOURCERY_CONFIG="$HOME/.sourcery.yml"

# 🔧 デバッグ・開発
export XCODEBUILD_ALLOW_ANALYTICS=NO
export XCODE_INSTALL_TIMEOUT=1800
export ENABLE_INCREMENTAL_BUILDS=1
export PARALLEL_WORKERS=8

# 📡 ネットワーク・プロキシ
export NO_PROXY="localhost,127.0.0.1,*.local"
export HTTP_PROXY=""
export HTTPS_PROXY=""

# ============================================
# エイリアス（グローバル）
# ============================================

alias xc='open *.xcworkspace 2>/dev/null || open *.xcodeproj'
alias xclean='rm -rf ~/Library/Developer/Xcode/DerivedData'
alias xcselect='sudo xcode-select -s'
alias xcreset='killall Xcode; rm -rf ~/Library/Developer/Xcode/DerivedData'

alias spm='swift package'
alias sbuild='swift build'
alias stest='swift test'
alias srun='swift run'
alias sclean='swift package clean'
alias supdate='swift package update'
alias sresolve='swift package resolve'

alias pod='bundle exec pod'
alias podi='bundle exec pod install'
alias podu='bundle exec pod update'
alias podr='bundle exec pod install --repo-update'

alias cart='carthage'
alias cartu='carthage update --platform iOS --use-xcframeworks'
alias cartb='carthage build --platform iOS --use-xcframeworks'

alias fl='bundle exec fastlane'
alias flbeta='bundle exec fastlane ios beta'
alias flrel='bundle exec fastlane ios release'

alias format='swiftformat .'
alias lint='swiftlint'
alias lintfix='swiftlint --fix'
alias unused='periphery scan'

alias simlist='xcrun simctl list devices'
alias simboot='xcrun simctl boot'
alias simshut='xcrun simctl shutdown'
alias simreset='xcrun simctl erase all'

# ============================================
# 関数（グローバル）
# ============================================

# Xcodeバージョン切り替え
xcode_switch() {
    sudo xcode-select -s "/Applications/Xcode$1.app/Contents/Developer"
    echo "Switched to Xcode $1"
}

# DerivedData削除
clean_derived() {
    rm -rf ~/Library/Developer/Xcode/DerivedData
    echo "DerivedData cleaned"
}

# シミュレータリセット
reset_simulators() {
    xcrun simctl erase all
    echo "All simulators reset"
}

# プロジェクト初期化
swift_init() {
    swift package init --type ${1:-library}
    swiftformat .
    echo "Swift package initialized"
}

# 依存関係インストール
deps_install() {
    if [ -f "Podfile" ]; then
        bundle exec pod install
    fi
    if [ -f "Cartfile" ]; then
        carthage bootstrap --platform iOS --use-xcframeworks
    fi
    if [ -f "Package.swift" ]; then
        swift package resolve
    fi
    echo "Dependencies installed"
}