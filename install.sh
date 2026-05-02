#!/bin/bash
# md-router install script
# Detects python3, compiles AppleScript wrapper to .app, patches Info.plist,
# copies router.py, registers as default markdown handler.

set -e

APP_PATH="/Applications/md-router.app"
BUNDLE_ID="com.sanghunkang.md-router"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "→ Detecting python3..."
PYTHON_BIN="$(command -v python3 2>/dev/null || true)"
if [ -z "$PYTHON_BIN" ]; then
    echo "✗ python3 not found in PATH. Install Python 3 first."
    echo "  On a fresh macOS: xcode-select --install"
    echo "  Or: brew install python"
    exit 1
fi
if ! "$PYTHON_BIN" -c "import json, http.server, urllib.parse" >/dev/null 2>&1; then
    echo "✗ python3 at $PYTHON_BIN is not functional."
    echo "  If on fresh macOS: xcode-select --install"
    exit 1
fi
echo "  Using: $PYTHON_BIN"

echo "→ Compiling AppleScript wrapper..."
TMP_AS="$(mktemp -t md-router-build).applescript"
sed "s|__PYTHON_BIN__|$PYTHON_BIN|g" "$SCRIPT_DIR/src/md-router.applescript" > "$TMP_AS"
osacompile -o "$APP_PATH" "$TMP_AS"
rm "$TMP_AS"

echo "→ Patching Info.plist..."
PLIST="$APP_PATH/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :CFBundleIdentifier string $BUNDLE_ID" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier $BUNDLE_ID" "$PLIST"

# Replace generic "*" document type with markdown handler
/usr/libexec/PlistBuddy -c "Delete :CFBundleDocumentTypes" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0 dict" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeName string Markdown Document" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeRole string Viewer" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:LSHandlerRank string Default" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeExtensions array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeExtensions:0 string md" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeExtensions:1 string markdown" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeExtensions:2 string mdx" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes:0 string net.daringfireball.markdown" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes:1 string public.plain-text" "$PLIST"

echo "→ Copying router.py..."
cp "$SCRIPT_DIR/src/router.py" "$APP_PATH/Contents/Resources/"

echo "→ Setting osascript open panel to expanded mode (sidebar visible)..."
defaults write com.apple.osascript NSNavPanelExpandedStateForOpenMode -bool YES
defaults write com.apple.osascript NSNavPanelExpandedSizeForOpenMode -string "{800, 600}"

echo "→ Re-registering with Launch Services..."
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$APP_PATH"

echo "→ Registering as default markdown handler..."
if command -v duti &>/dev/null; then
    duti -s "$BUNDLE_ID" net.daringfireball.markdown all
    duti -s "$BUNDLE_ID" public.plain-text all
    echo "  Done."
else
    echo "  ⚠ duti not found. Install with: brew install duti"
    echo "  Then run:"
    echo "    duti -s $BUNDLE_ID net.daringfireball.markdown all"
    echo "    duti -s $BUNDLE_ID public.plain-text all"
fi

echo ""
echo "✓ Installed: $APP_PATH"
echo "  Double-click the app to configure routes."
