#!/usr/bin/env bash
# macOS (Xcode, Theos, ldid, dpkg): rootful debs of BlobswapGuard, MediaGuard and lockdown,
# and the RootHide repack of anedPathTraversalFix. The other rootful debs are the authors' own.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
root=$PWD; w=$(mktemp -d); out=$root/out; rm -rf "$out"; mkdir -p "$out"

pack() { # dir package version arch
  dpkg-deb --root-owner-group -Zgzip -b "$1" "$out/$2_$3_$4.deb"
}
control() { # file package name version arch description author depends
  printf 'Package: %s\nName: %s\nVersion: %s\nArchitecture: %s\nDescription: %s\nMaintainer: chelaxian\nAuthor: %s\nSection: Tweaks\nDepends: %s\n' \
    "$2" "$3" "$4" "$5" "$6" "$7" "$8" > "$1"
}
DL=Library/MobileSubstrate/DynamicLibraries

# MediaGuard: built from source
sdk=$(xcrun --sdk iphoneos --show-sdk-path)
d=$w/mg; mkdir -p "$d/DEBIAN" "$d/$DL"
xcrun --sdk iphoneos clang -isysroot "$sdk" -arch arm64 -arch arm64e -miphoneos-version-min=14.0 -O2 -Wall -Wno-four-char-constants -dynamiclib \
  -framework CoreFoundation -framework AudioToolbox -install_name "/$DL/MediaGuard.dylib" \
  -o "$d/$DL/MediaGuard.dylib" source/MediaGuard-rootless/MediaGuard.c
ldid -S "$d/$DL/MediaGuard.dylib"
cp source/MediaGuard-rootless/MediaGuard.plist "$d/$DL/"
control "$d/DEBIAN/control" sh.ratu.mediaguard MediaGuard 1.1 iphoneos-arm \
  "Refuses DNG images and APAC audio in messaging and mail apps (mitigates CVE-2025-43300, CVE-2025-31200). ProRAW attachments will not preview there." chelaxian "mobilesubstrate, firmware (>= 14.0)"
pack "$d" sh.ratu.mediaguard 1.1 iphoneos-arm

# BlobswapGuard: the published dylib as is, it has no jailbreak paths
d=$w/bg; mkdir -p "$d/DEBIAN" "$d/$DL"
dpkg-deb -x debs/sh.ratu.blobswapguard_1.4_iphoneos-arm64.deb "$w/bgx"
cp "$w"/bgx/var/jb/usr/lib/TweakInject/BlobswapGuard.* "$d/$DL/"
control "$d/DEBIAN/control" sh.ratu.blobswapguard BlobswapGuard 1.4 iphoneos-arm \
  "Blocks the blobswap sandbox escape via the Shortcuts daemon" chelaxian "mobilesubstrate, firmware (>= 15.0)"
pack "$d" sh.ratu.blobswapguard 1.4 iphoneos-arm

# lockdown: the port without RootHide paths, rootful scheme
( cd source/Lockdown-rootless && make clean all FINALPACKAGE=1 THEOS_PACKAGE_SCHEME= TARGET=iphone:clang:latest:15.0 )
d=$w/ld; mkdir -p "$d/DEBIAN" "$d/$DL"
cp source/Lockdown-rootless/.theos/obj/lockdown2.dylib source/Lockdown-rootless/lockdown2.plist "$d/$DL/"
install -m 755 source/Lockdown-rootless/layout/DEBIAN/post* "$d/DEBIAN/"
control "$d/DEBIAN/control" com.roothide.lockdown lockdown 2.0 iphoneos-arm \
  "JavaScriptCore hardening for WebContent, enabled by default. Rootful build of the port; not tested on a device." "roothide, chelaxian (port)" "mobilesubstrate, firmware (>= 15.0)"
pack "$d" com.roothide.lockdown 2.0 iphoneos-arm

# anedPathTraversalFix: the author's rootless deb moved to the RootHide layout
v=0.0.1-2+debug; d=$w/an; mkdir -p "$d/DEBIAN" "$d/Library"
dpkg-deb -x "debs/c.ghh.anedcvefix_${v}_iphoneos-arm64.deb" "$w/anx"
cp -R "$w/anx/var/jb/Library/MobileSubstrate" "$d/Library/"
f=$d/$DL/anedPathTraversalFix.dylib
install_name_tool -change @rpath/CydiaSubstrate.framework/CydiaSubstrate @loader_path/.jbroot/usr/lib/libsubstrate.dylib "$f"
ldid -S "$f"
dpkg-deb -f "debs/c.ghh.anedcvefix_${v}_iphoneos-arm64.deb" | sed 's/^Architecture: .*/Architecture: iphoneos-arm64e/' > "$d/DEBIAN/control"
pack "$d" c.ghh.anedcvefix "$v" iphoneos-arm64e

for f in "$out"/*.deb; do
  x=$(mktemp -d); dpkg-deb -x "$f" "$x"; echo "== $(basename "$f")"; dpkg-deb -f "$f" Architecture Depends
  if find "$x" -path '*/var/jb*' | grep -q .; then echo "rootless path in $f"; exit 1; fi
  find "$x" -name '*.dylib' | while read -r l; do lipo -info "$l"; otool -L "$l" | sed 1d; codesign -dv "$l" 2>&1 | grep -E 'Signature|flags' || true; done
done
( cd "$out" && shasum -a 256 *.deb | tee SHA256SUMS )
