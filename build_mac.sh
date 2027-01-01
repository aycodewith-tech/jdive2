#!/bin/zsh
# Jdive v2 for macOS — build the native app bundle + the installer
#
#   ./build_mac.sh                 # dist/Jdive v2.app + dist/Jdive-v2-2.0.0.dmg
#
# Output:
#   dist/Jdive v2.app              native macOS app (own WKWebView window, own
#                                  notch, icon, signed with the local
#                                  "Jdive Local Signing" identity), bundle id
#                                  com.jdive.v2 → installs NEXT TO Jdive.app
#   dist/Jdive-v2-2.0.0.dmg        installer: drag Jdive v2 to Applications
#
# The bundle runs `jdive_launcher.py` → `app.main()`.  While frozen the app is
# windowed (console=False): stdout/stderr go to ~/Library/Logs/Jdive/jdive.log.
# Data folder: ~/.jdive2 (never shared with v1's ~/.jmak5).
set -e
cd "$(dirname "$0")"

VERSION="2.0.0"
APP="dist/Jdive v2.app"
BIN="$APP/Contents/MacOS/Jdive"
DMG="dist/Jdive-v2-${VERSION}.dmg"
LOG="$HOME/Library/Logs/Jdive/jdive.log"

# the selftest runs against a COPY of the data folder so the user's real data
# (~/.jdive2) is never touched by the build
SANDBOX=$(mktemp -d /tmp/jdive2_home.XXXXXX)
if [ -d "$HOME/.jdive2" ]; then rsync -a "$HOME/.jdive2/" "$SANDBOX/"; fi
export JDIVE2_HOME="$SANDBOX"
trap 'rm -rf "$SANDBOX"' EXIT

echo "── 1/5  selftest (source, sandboxed data home)"
python3 app.py --selftest > /tmp/jdive2_selftest.log 2>&1 || { tail -20 /tmp/jdive2_selftest.log; exit 1; }
tail -1 /tmp/jdive2_selftest.log

echo "── 2/5  PyInstaller → $APP"
rm -rf build dist
python3 -m PyInstaller --noconfirm --clean Jdive.spec > /tmp/jdive2_build.log 2>&1 || { tail -30 /tmp/jdive2_build.log; exit 1; }
du -sh "$APP"

# ── stable code identity ──────────────────────────────────────────────────
# TCC (Accessibility / Screen Recording) pins a grant to the app's code
# signature. An ad-hoc signature pins it to the cdhash, which changes on every
# rebuild — macOS then silently drops the permission the user already granted.
SIGN_ID="Jdive Local Signing"
if security find-identity -v -p codesigning 2>/dev/null | grep -q "$SIGN_ID"; then
  codesign --force --deep -s "$SIGN_ID" --timestamp=none "$APP" >/dev/null 2>&1 \
    && echo "    signed with stable identity: $SIGN_ID"
else
  echo "    !! no '$SIGN_ID' identity found — signing ad-hoc."
  codesign --force --deep -s - "$APP" >/dev/null 2>&1 || true
fi

echo "── 3/5  check the bundle"
test -x "$BIN" || { echo "  ✗ no executable at $BIN"; exit 1; }
file "$BIN"
plutil -lint "$APP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" \
                        -c "Print :CFBundleName" \
                        -c "Print :CFBundleShortVersionString" \
                        -c "Print :CFBundleIconFile" \
                        -c "Print :NSMicrophoneUsageDescription" \
                        -c "Print :LSMinimumSystemVersion" \
                        "$APP/Contents/Info.plist"
codesign --verify --deep --strict "$APP" && echo "    codesign: valid ($(codesign -dv --verbose=4 "$APP" 2>&1 | sed -n 's/^Authority=//p' | head -1))"

echo "── 4/5  selftest INSIDE the frozen bundle (real HTTP, real files)"
: > "$LOG"
set +e
"$BIN" --selftest
rc=$?
set -e
grep -E "^\[[0-9]+\]|selftest complete|Traceback|AssertionError" "$LOG" | tail -24
if [ $rc -ne 0 ]; then
  echo "  ✗ frozen selftest FAILED (exit $rc) — see $LOG"
  tail -25 "$LOG"
  exit 1
fi
echo "    frozen selftest: exit 0 — every section passed inside the .app"

echo "── 5/5  installer → $DMG"
STAGE=$(mktemp -d /tmp/jdive2_dmg.XXXXXX)
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
cat > "$STAGE/Read Me.txt" <<EOF
Jdive v2 (${VERSION}) — AI Agent Automation Harness
===================================================

Install
  Drag  Jdive v2  into the  Applications  folder on the right, then open it
  from Launchpad / Applications (or double-click it).
  It installs NEXT TO Jdive (v1): separate bundle id, separate data folder,
  separate port — the two run side by side.

First launch
  Jdive v2 opens its notch pill at the top of the screen (Record / Stop) and
  its own WKWebView window — no Terminal, no browser tab.
  macOS may ask for Accessibility / Screen Recording / Microphone the first
  time a feature needs them: System Settings ▸ Privacy & Security.

Data
  ~/.jdive2  — not touched by reinstalling.  Server: http://127.0.0.1:8792
  (override: JDIVE_PORT=NNNN · JDIVE2_HOME=/path · --port N)

Note
  Signed locally on this Mac (not notarised by Apple).  If macOS says it
  "cannot be opened", right-click the app ▸ Open once, or run:
      xattr -dr com.apple.quarantine "/Applications/Jdive v2.app"
EOF
hdiutil create -volname "Jdive v2 ${VERSION}" -srcfolder "$STAGE" -ov -format UDZO "$DMG" > /tmp/jdive2_dmg.log 2>&1 \
  || { tail -10 /tmp/jdive2_dmg.log; rm -rf "$STAGE"; exit 1; }
rm -rf "$STAGE"
hdiutil verify "$DMG" > /tmp/jdive2_dmg_verify.log 2>&1 && echo "    dmg: verified"
du -sh "$DMG"
echo
echo "done — $APP"
echo "       $DMG"
