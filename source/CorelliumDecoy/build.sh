#!/bin/sh
# Builds the Dopamine (rootless) and RootHide packages of CorelliumDecoy on the device.
# Usage: sh build.sh <dir with main.m and entitlements.plist> <output dir>
set -eu
SRC=$1; OUT=$2; VER=0.0.1-5+ratu1
W=$(mktemp -d)
mkdir -p "$OUT"
clang -isysroot /var/jb/usr/share/SDKs/iPhoneOS.sdk -arch arm64 -miphoneos-version-min=15.0 \
  -fobjc-arc -O2 -framework CoreFoundation -framework Foundation "$SRC/main.m" -o "$W/corelliumd"
ldid -S"$SRC/entitlements.plist" "$W/corelliumd"
for ENV in rootless roothide; do
  if [ $ENV = rootless ]; then PREFIX=/var/jb; ARCH=iphoneos-arm64; else PREFIX=""; ARCH=iphoneos-arm64e; fi
  R="$W/$ENV"; P="$R$PREFIX"
  BIN=$PREFIX/usr/libexec/corelliumd-decoy/corelliumd
  PL=$PREFIX/Library/LaunchDaemons/c.ghh.corelliumd.plist
  mkdir -p "$R/DEBIAN" "$P/usr/libexec/corelliumd-decoy" "$P/Library/LaunchDaemons"
  cp "$W/corelliumd" "$R$BIN"; chmod 755 "$R$BIN"
  cat > "$R$PL" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>c.ghh.corelliumd</string>
  <key>ProgramArguments</key><array><string>$BIN</string></array>
  <key>KeepAlive</key><true/>
  <key>RunAtLoad</key><true/>
</dict>
</plist>
P
  chmod 644 "$R$PL"
  cat > "$R/DEBIAN/control" <<C
Package: c.ghh.corelliumd
Name: CorelliumDecoy
Version: $VER
Architecture: $ARCH
Author: untether (ghh-jb)
Maintainer: chelaxian
Section: Security
Depends: firmware (>= 15.0)
Description: Decoy "corelliumd" process: exploit chains such as Coruna stop when they believe they run in Corellium. Only the process-name check can be satisfied on a jailbreak without a writable system volume. Not needed if you have AntiDarkSword, which ships the same decoy.
C
  cat > "$R/DEBIAN/postinst" <<S
#!/bin/sh
chown root:wheel $PL $BIN
launchctl unload $PL 2>/dev/null || true
launchctl load $PL 2>/dev/null || true
exit 0
S
  cat > "$R/DEBIAN/prerm" <<S
#!/bin/sh
launchctl unload $PL 2>/dev/null || true
exit 0
S
  chmod 755 "$R/DEBIAN/postinst" "$R/DEBIAN/prerm"
  dpkg-deb --root-owner-group -Zxz -b "$R" "$OUT/c.ghh.corelliumd_${VER}_${ARCH}.deb"
done
rm -rf "$W"
