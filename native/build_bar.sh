#!/bin/bash
# Build the native Jdive v2 bar helper (SwiftUI + AppKit, no Xcode needed).
#
#   ./native/build_bar.sh          -> native/JdiveBar
#
# Then, with Jdive running (python3 app.py):
#   ./native/JdiveBar --probe      # one-shot status check, no window
#   ./native/JdiveBar              # the floating bar
set -euo pipefail
cd "$(dirname "$0")"

SDK=$(xcrun --sdk macosx --show-sdk-path 2>/dev/null || echo "")
if [ -z "$SDK" ]; then echo "no macOS SDK found (install Xcode command line tools)"; exit 1; fi

echo "compiling JdiveBar.swift …"
swiftc -O \
  -target x86_64-apple-macos11.0 \
  -sdk "$SDK" \
  -framework AppKit -framework SwiftUI -framework Foundation \
  -o JdiveBar \
  JdiveBar.swift

echo "built: $(pwd)/JdiveBar  ($(stat -f%z JdiveBar) bytes)"
