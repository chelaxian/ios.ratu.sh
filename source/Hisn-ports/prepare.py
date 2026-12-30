#!/usr/bin/env python3
"""Prepare one opt-in test port from an unmodified Hisn v1.0.2 tree."""
import argparse
import json
import plistlib
import re
import shutil
from pathlib import Path


def prepare(src: Path, dest: Path, variant: str) -> None:
    rootful = variant == 'rootful'
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns('.git', '.theos', 'packages'))

    def read(file):
        return (dest / file).read_text(encoding='utf-8')

    def write(file, text):
        (dest / file).write_text(text, encoding='utf-8', newline='\n')

    def edit(file, old, new):
        text = read(file)
        if text.count(old) != 1:
            raise ValueError(f'{file}: expected exactly one occurrence of {old!r}')
        write(file, text.replace(old, new))

    def replace(file, old, new):
        text = read(file)
        if old not in text:
            raise ValueError(f'{file}: missing {old!r}')
        write(file, text.replace(old, new))

    scheme = '' if rootful else 'roothide'
    for mk in ('Makefile', 'web/Makefile', 'media/Makefile', 'fixes/Makefile', 'tool/Makefile', 'prefs/Makefile'):
        edit(mk, 'export THEOS_PACKAGE_SCHEME = rootless', f'export THEOS_PACKAGE_SCHEME = {scheme}')
    if not rootful:
        for mk, product in (('web', 'HisnWeb'), ('media', 'HisnMedia'), ('fixes', 'HisnFix'), ('tool', 'hisnctl'), ('prefs', 'HisnPrefs')):
            file = f'{mk}/Makefile'
            text, count = re.subn(r'(?m)^include \$\(THEOS_MAKE_PATH\)/', f'{product}_LDFLAGS += -lroothide\ninclude $(THEOS_MAKE_PATH)/', read(file))
            if count != 1:
                raise ValueError(f'{file}: missing product include')
            write(file, text)
    edit('control', 'Architecture: iphoneos-arm64', 'Architecture: ' + ('iphoneos-arm' if rootful else 'iphoneos-arm64e'))
    edit('control', 'Depends: mobilesubstrate', 'Depends: ' + ('' if rootful else 'roothide, ') + 'mobilesubstrate')
    edit('control', 'Icon: file:///var/jb/Library/PreferenceBundles/HisnPrefs.bundle/icon@3x.png\n', '')
    text = re.sub(r'(?m)^Description: [^\n]*\n(?: [^\n]*\n)*',
                  f'Description: Hisn v1.0.2 experimental {variant} port. Disabled at installation. Not device-tested.\n', read('control'))
    write('control', text)
    # Upstream compatibility reports refer to upstream builds, not to these ports.
    write('db/devices.json', json.dumps({'devices': []}) + '\n')

    write('shared/hisn_paths.h', '''#pragma once
// Jailbreak-owned paths only; normal iOS data stays at its physical path.
''' + ('#define HISN_JB_C(path) (path)\n#define HISN_JB_NS(path) (path)\n' if rootful else
        '#include <roothide.h>\n#define HISN_JB_C(path) jbroot(path)\n#define HISN_JB_NS(path) jbroot(path)\n'))
    edit('shared/hisn_policy.h', '#define HISN_DIR          "/var/jb/etc/hisn"',
         '#include "hisn_paths.h"')
    replace('shared/hisn_policy.h', 'HISN_DIR "/policy.conf"', 'HISN_JB_C("/etc/hisn/policy.conf")')
    replace('shared/hisn_policy.h', 'HISN_DIR "/disabled"', 'HISN_JB_C("/etc/hisn/disabled")')
    replace('shared/hisn_policy.h', 'HISN_DIR "/symbols.conf"', 'HISN_JB_C("/etc/hisn/symbols.conf")')
    edit('shared/hisn_policy.c', '    if (fd < 0) return true;', '    if (fd < 0) { p->enabled = false; return false; }')
    edit('shared/hisn_policy.c', '    close(fd);\n    return p->enabled;', '    close(fd);\n    if (!p->from_file) p->enabled = false;\n    return p->enabled;')

    edit('tool/HUtil.h', '#import "HCore.h"', '#import "HCore.h"\n#import "../shared/hisn_paths.h"')
    for name, suffix in (('POLICY', '/policy.conf'), ('STATE', '/state.plist'), ('PERMS', '/perms-backup.plist'), ('KILL', '/disabled')):
        edit('tool/HUtil.h', f'H_ETC @"{suffix}"', f'HISN_JB_NS(@"/etc/hisn{suffix}")')
    edit('tool/HPolicy.m', 'H_ETC @"/.send.XXXXXX"', 'HISN_JB_NS(@"/etc/hisn/.send.XXXXXX")')
    for file in ('tool/HPolicy.m', 'tool/HSymbols.m', 'tool/HVerify.m'):
        edit_sym = read(file)
        assert '@HISN_SYMS_PATH' in edit_sym, file
        write(file, edit_sym.replace('@HISN_SYMS_PATH', '@(HISN_SYMS_PATH)'))
    edit('tool/HUtil.m', 'HRealPath(@"/var/jb")', 'HRealPath(HISN_JB_NS(@"/"))')
    edit('tool/HPolicy.m', 'HErr(@"/var/jb is missing; is the device jailbroken now?")', 'HErr(@"Could not resolve the jailbreak root")')
    edit('tool/HVerify.m', '    NSString *jb = [HJBRoot() stringByAppendingString:@"/"];\n', '')
    edit('tool/HVerify.m', '        NSString *rel = jb && [p hasPrefix:jb] ? [p substringFromIndex:jb.length] : [p hasPrefix:@"/var/jb/"] ? [p substringFromIndex:8] : nil;\n', '')
    edit('tool/HVerify.m', 'else if (rel && ![rel hasPrefix:@"basebin/"]) l.tweaks = YES;',
         'else if (HIsJailbreakImage(p)) l.tweaks = YES;')
    edit('tool/HUtil.h', 'NSString *HJBRoot(void);', 'BOOL HIsJailbreakImage(NSString *path);\nNSString *HJBRoot(void);')
    edit('tool/HUtil.m', '\nstatic NSString *errnoText', '''
BOOL HIsJailbreakImage(NSString *path) {
    NSString *real = HRealPath(path) ?: path;
    for (NSString *dir in @[@"/Library/MobileSubstrate/DynamicLibraries", @"/usr/lib/TweakInject", @"/Library/PreferenceBundles"]) {
        if (HPathInside(real, HRealPath(HISN_JB_NS(dir)))) return YES;
    }
    return NO;
}

static NSString *errnoText''')
    edit('tool/HScan.m', '(jb && HPathInside(c, jb))', '(HIsJailbreakImage(c) || (jb && HPathInside(c, jb)))')
    edit('tool/HScan.m', '@"/var/jb could not be resolved, so jailbreak files may be reported below."',
         '@"The jailbreak root could not be resolved, so jailbreak files may be reported below."')
    # The scanner must not treat the entire device as the jailbreak on rootful.
    if rootful:
        edit('tool/HScan.m', 'NSString *jb = HJBRoot();', 'NSString *jb = nil;')
        edit('tool/HScan.m', 'if (!jb) HNote(notes, @"jailbreak_root_unknown", @"", @"The jailbreak root could not be resolved, so jailbreak files may be reported below.");',
             'HNote(notes, @"rootful_layout", @"", @"Rootful layout: jailbreak components outside known tweak paths can appear in results.");')
    edit('tool/HGuard.m', '    return [@[@"HisnWeb.dylib", @"HisnMedia.dylib", @"HisnFix.dylib"] containsObject:name ?: @""] && [path isKindOfClass:NSString.class] && HPathInside(HRealPath(path), HJBRoot());', '''
    if (![@[@"HisnWeb.dylib", @"HisnMedia.dylib", @"HisnFix.dylib"] containsObject:name ?: @""] || ![path isKindOfClass:NSString.class]) return NO;
    NSString *expected = HDylibPath(name.stringByDeletingPathExtension);
    return expected && [HRealPath(path) isEqual:HRealPath(expected)];'''.lstrip('\n'))
    # Upstream permission hardening assumes a separate /var/jb filesystem tree.
    # Keep the report shape, but do not walk/chmod/chown directories on either port.
    write('tool/HHarden.m', '''#import "HUtil.h"

NSDictionary *HHardenCheck(void) {
    return @{@"files": @[], @"summary": @{@"fixable": @0, @"manual": @0},
             @"changed": @[], @"failed": @[], @"access_risks": @[],
             @"notes": @[@"Permission auditing and changes are disabled in this test build."], @"note_items": @[]};
}

int HCmdHarden(NSString *mode, BOOL json) {
    if (![mode isEqual:@"--check"]) { HErr(@"Permission changes are disabled in this test build."); return H_FAIL; }
    if (json) HPrintJSON(HHardenCheck());
    else HOut(@"Permission auditing is disabled in this test build.");
    return H_FAIL;
}
''')
    edit('tool/HSymbols.m', '    void *ek = dlopen("/var/jb/usr/lib/libellekit.dylib", RTLD_NOW);\n    if (!ek) { HErr(@"cannot load ElleKit: %s", dlerror()); return H_FAIL; }', '''    void *ek = dlopen(HISN_JB_C("/usr/lib/libellekit.dylib"), RTLD_NOW);
    if (!ek) ek = dlopen(HISN_JB_C("/usr/lib/libsubstrate.dylib"), RTLD_NOW);
    if (!ek) ek = dlopen(HISN_JB_C("/Library/Frameworks/CydiaSubstrate.framework/CydiaSubstrate"), RTLD_NOW);
    if (!ek) { HErr(@"cannot load a supported hook library: %s", dlerror()); return H_FAIL; }''')
    edit('tool/HSymbols.m', 'ElleKit has no symbol search', 'The hook library has no symbol search')
    edit('prefs/HisnMonitor.m', 'static NSString *const DEVICES = @"/var/jb/usr/share/hisn/devices.json";',
         '#define DEVICES HISN_JB_NS(@"/usr/share/hisn/devices.json")')
    # Keep literal path composition enclosed inside the macro, not after its call.
    edit('prefs/HisnMonitor.m', '#define ETC @"/var/jb/etc/hisn"\n', '')
    for suffix in ('disabled', 'policy.conf', 'symbols.conf'):
        replace('prefs/HisnMonitor.m', f'ETC @"/{suffix}"', f'HISN_JB_NS(@"/etc/hisn/{suffix}")')
    for file in ('tool/HUtil.h', 'tool/HPolicy.m', 'tool/HVerify.m', 'tool/HSymbols.m', 'prefs/HisnMonitor.m'):
        text = re.sub(r'@"/var/jb(/[^"\n]*)"', r'HISN_JB_NS(@"\1")', read(file))
        text = text.replace('PATH=/var/jb/usr/bin:/usr/bin:/bin', 'PATH=/usr/bin:/bin')
        write(file, text)

    for job in ('apply', 'guard', 'respond'):
        file = dest / f'tool/com.yousef.hisn.{job}.plist'
        data = plistlib.loads(file.read_bytes())
        data['ProgramArguments'][0] = '/usr/bin/hisnctl'
        if not rootful:
            data['WatchPaths'] = ['/rootfs' + p for p in data['WatchPaths']]
        file.write_bytes(plistlib.dumps(data, sort_keys=False))
    for script in ('postinst', 'prerm', 'postrm'):
        file = f'layout/DEBIAN/{script}'
        replace(file, '/var/jb', '')
    launchctl = '''LAUNCHCTL=/usr/bin/launchctl
''' + ('''[ -x /bin/launchctl ] && LAUNCHCTL=/bin/launchctl
''' if rootful else '')
    for script in ('postinst', 'prerm'):
        file = f'layout/DEBIAN/{script}'
        text = read(file).replace('J=\n', launchctl).replace('$J/usr/bin/launchctl', '$LAUNCHCTL').replace('$J', '')
        write(file, text)
    edit('layout/DEBIAN/postinst', 'mkdir -p "$E" && chown root:wheel "$E" && chmod 755 "$E"',
         '[ ! -L "$E" ] && mkdir -p "$E" && chown root:wheel "$E" && chmod 755 "$E" || exit 1')
    edit('layout/DEBIAN/postinst', 'rm -f "$E/symbols.conf"', '''# Keep experimental ports disabled on a fresh install, even if preferences survived.
if [ "$new" = 1 ] && [ ! -e "$E/disabled" ]; then
  (umask 022; set -C; printf '%s\\n' 'experimental port: enable manually after validation' > "$E/disabled") || exit 1
fi
rm -f "$E/symbols.conf"''')
    if not rootful:
        replace('layout/DEBIAN/postrm', 'P=/var/mobile/', 'P=/rootfs/var/mobile/')
        file = dest / 'tool/entitlements.plist'
        data = plistlib.loads(file.read_bytes())
        for key in ('AppBundles', 'AppDataContainers'):
            data[f'com.apple.private.security.storage.{key}'] = True
        file.write_bytes(plistlib.dumps(data, sort_keys=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=('rootful', 'roothide'))
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    prepare(args.source, args.destination, args.variant)
