#!/usr/bin/env python3
"""Inspect the built package without installing it or running its scripts."""
import pathlib
import plistlib
import struct
import subprocess
import sys
import tempfile


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def check_binary(binary, expected_slices, roothide):
    actual = set(run('lipo', '-archs', binary).split())
    assert actual == expected_slices, (binary, actual)
    if 'arm64e' in actual:
        with tempfile.TemporaryDirectory() as tmp:
            thin = pathlib.Path(tmp) / 'thin'
            subprocess.check_call(['lipo', binary, '-thin', 'arm64e', '-output', thin])
            with thin.open('rb') as f:
                magic, cpu, subtype = struct.unpack('<III', f.read(12))
            assert (magic, cpu, subtype) == (0xfeedfacf, 0x0100000c, 0x80000002), (binary, hex(subtype))
    links = run('otool', '-L', binary)
    assert '/var/jb/' not in links, links
    if roothide:
        assert '@loader_path/.jbroot/usr/lib/libroothide.dylib' in links, links
    assert run('ldid', '-h', binary), binary
    print(binary.name, sorted(actual), flush=True)


def check(variant, deb):
    roothide = variant == 'roothide'
    expected_arch = 'iphoneos-arm64e' if roothide else 'iphoneos-arm'
    assert run('dpkg-deb', '-f', deb, 'Architecture') == expected_arch
    assert run('dpkg-deb', '-f', deb, 'Package') == 'com.yousef.hisn'
    assert run('dpkg-deb', '-f', deb, 'Version').startswith('1.0.2-1~ratu')
    if roothide:
        assert 'roothide' in run('dpkg-deb', '-f', deb, 'Depends')
    with tempfile.TemporaryDirectory() as tmp:
        payload = pathlib.Path(tmp) / 'payload'
        control = pathlib.Path(tmp) / 'control'
        subprocess.check_call(['dpkg-deb', '-x', deb, payload])
        subprocess.check_call(['dpkg-deb', '-e', deb, control])
        assert not (payload / 'var/jb').exists()
        for name in ('postinst', 'prerm', 'postrm'):
            script = control / name
            subprocess.check_call(['sh', '-n', script])
            assert '/var/jb' not in script.read_text()
        assert 'experimental port: enable manually' in (control / 'postinst').read_text()
        for name in ('apply', 'guard', 'respond'):
            daemon = plistlib.loads((payload / f'Library/LaunchDaemons/com.yousef.hisn.{name}.plist').read_bytes())
            assert daemon['ProgramArguments'] == ['/usr/bin/hisnctl', name]
            assert daemon['Label'] == f'com.yousef.hisn.{name}'
            assert all(p.startswith('/rootfs/var/mobile/' if roothide else '/var/mobile/') for p in daemon['WatchPaths'])
        candidates = ('Library/MobileSubstrate/DynamicLibraries', 'usr/lib/TweakInject')
        for name in ('HisnFix', 'HisnMedia', 'HisnWeb'):
            matches = [payload / path / f'{name}.dylib' for path in candidates if (payload / path / f'{name}.dylib').is_file()]
            assert len(matches) == 1, matches
            filters = subprocess.check_output(['plutil', '-convert', 'xml1', '-o', '-', matches[0].with_suffix('.plist')])
            assert plistlib.loads(filters)['Filter']['Bundles']
            check_binary(matches[0], {'arm64', 'arm64e'}, roothide)
        bundle = payload / 'Library/PreferenceBundles/HisnPrefs.bundle'
        info = plistlib.loads((bundle / 'Info.plist').read_bytes())
        check_binary(bundle / info['CFBundleExecutable'], {'arm64', 'arm64e'}, roothide)
        ctl = payload / 'usr/bin/hisnctl'
        check_binary(ctl, {'arm64'}, roothide)
        entitlements = subprocess.check_output(['ldid', '-e', ctl])
        assert plistlib.loads(entitlements)['platform-application'] is True
        for name in ('devices.json', 'hisn-db.json', 'ioc.json'):
            assert (payload / 'usr/share/hisn' / name).stat().st_size > 0


if __name__ == '__main__':
    check(sys.argv[1], pathlib.Path(sys.argv[2]).resolve())
