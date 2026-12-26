# Run on a jailbroken iPhone in a folder holding the sources and the unpacked iCrazeiOS debs (x_*): builds Dopamine (rootless) and RootHide debs of the security tweaks.
export PATH=/var/jb/usr/bin:/var/jb/bin:$PATH; cd /var/mobile/rh || exit 1
SDK=/var/jb/usr/share/SDKs/iPhoneOS.sdk; 
CC="clang -isysroot $SDK -arch arm64 -arch arm64e -miphoneos-version-min=15.0 -dynamiclib"
rm -rf build out; mkdir -p build out

$CC -lobjc -framework CoreFoundation -install_name @rpath/BlobswapGuard.dylib -o build/BlobswapGuard.dylib BlobswapGuard.c || exit 1
$CC -framework CoreFoundation -framework AudioToolbox -install_name @rpath/MediaGuard.dylib -o build/MediaGuard.dylib MediaGuard.c || exit 1
ldid -S build/BlobswapGuard.dylib build/MediaGuard.dylib || exit 1

own() { # name pkg version description
  for v in rootless roothide; do
    d=build/$v-$1; mkdir -p $d/DEBIAN
    if [ $v = rootless ]; then a=iphoneos-arm64; dir=$d/var/jb/usr/lib/TweakInject; dep=ellekit
    else a=iphoneos-arm64e; dir=$d/Library/MobileSubstrate/DynamicLibraries; dep=mobilesubstrate; fi
    mkdir -p $dir; cp build/$1.dylib $1.plist $dir/
    printf 'Package: %s\nName: %s\nVersion: %s\nArchitecture: %s\nDescription: %s\nMaintainer: chelaxian\nAuthor: chelaxian\nSection: Tweaks\nDepends: %s, firmware (>= 15.0)\n' "$2" "$1" "$3" "$a" "$4" "$dep" > $d/DEBIAN/control
    dpkg-deb --root-owner-group -Zgzip -b $d out/${2}_${3}_$a.deb >/dev/null || exit 1
  done
}
own BlobswapGuard sh.ratu.blobswapguard 1.4 "Blocks the blobswap sandbox escape via the Shortcuts daemon"
own MediaGuard sh.ratu.mediaguard 1.1 "Refuses DNG images and APAC audio in messaging and mail apps (mitigates CVE-2025-43300, CVE-2025-31200). ProRAW attachments will not preview there."

for n in boringsslcertfix_1.2 mobilebackupfix_1.0; do
  d=build/roothide-$n; rm -rf $d; mkdir -p $d/DEBIAN $d/Library
  src=x_com.icraze.${n}_iphoneos-arm64
  cp -r $src/var/jb/Library/MobileSubstrate $d/Library/
  sed -e 's/^Architecture: .*/Architecture: iphoneos-arm64e/' -e '/^Depends:/s/firmware (>= [0-9.]*)/firmware (>= 15.0)/' $src/DEBIAN/control > $d/DEBIAN/control
  for f in $d/Library/MobileSubstrate/DynamicLibraries/*.dylib; do
    install_name_tool -change @rpath/CydiaSubstrate.framework/CydiaSubstrate @loader_path/.jbroot/usr/lib/libsubstrate.dylib $f && ldid -S $f || exit 1
    echo "== $f"; otool -L $f | grep -E 'substrate|Substrate|/var/'
  done
  dpkg-deb --root-owner-group -Zgzip -b $d out/com.icraze.${n}_iphoneos-arm64e.deb >/dev/null || exit 1
done

