#!/usr/bin/env python3
"""Check generated sources and test installer opt-in in a temporary tree."""
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile


def check(variant, port):
    rootful = variant == 'rootful'
    arch = 'iphoneos-arm' if rootful else 'iphoneos-arm64e'
    assert f'Architecture: {arch}\n' in (port / 'control').read_text()
    for script in ('postinst', 'prerm', 'postrm'):
        subprocess.run(['sh', '-n', str(port / 'layout/DEBIAN' / script)], check=True)
    for job in ('apply', 'guard', 'respond'):
        daemon = plistlib.loads((port / f'tool/com.yousef.hisn.{job}.plist').read_bytes())
        assert daemon['ProgramArguments'] == ['/usr/bin/hisnctl', job]
        assert all(path.startswith('/var/mobile/' if rootful else '/rootfs/var/mobile/') for path in daemon['WatchPaths'])
    for source in ('shared/hisn_policy.h', 'tool/HUtil.h', 'tool/HPolicy.m', 'tool/HSymbols.m', 'prefs/HisnMonitor.m'):
        assert '"/var/jb/' not in (port / source).read_text(), source
    assert 'ETC @"' not in (port / 'prefs/HisnMonitor.m').read_text()
    assert 'if (!p->from_file) p->enabled = false;' in (port / 'shared/hisn_policy.c').read_text()
    assert 'Permission changes are disabled' in (port / 'tool/HHarden.m').read_text()
    if not rootful:
        assert '#include <roothide.h>' in (port / 'shared/hisn_paths.h').read_text()

    with tempfile.TemporaryDirectory(prefix='hisn-installer-') as tmp:
        # Use relative paths in the fixture to avoid MSYS/Win32 path conversion.
        root = Path(tmp)
        (root / 'bin').mkdir()
        (root / 'LaunchDaemons').mkdir()
        mocks = {
            'chown': '#!/bin/sh\nexit 0\n',
            'launchctl': '#!/bin/sh\nprintf "%s\\n" "$*" >> calls\n',
            'hisnctl': '''#!/bin/sh
case "$1" in
  version) echo 'hisnctl 1.0.2';;
  apply) test -f etc/hisn/disabled || exit 3; printf 'enabled=0\\n' > etc/hisn/policy.conf; echo 'applied safely' >> calls;;
  *) exit 2;;
esac
''',
        }
        for name, body in mocks.items():
            path = root / 'bin' / name
            path.write_text(body, newline='\n')
            path.chmod(0o755)
        for job in ('apply', 'guard', 'respond'):
            (root / f'LaunchDaemons/com.yousef.hisn.{job}.plist').touch()
        script = (port / 'layout/DEBIAN/postinst').read_text()
        assert script.count('E="/etc/hisn"\n') == 1, 'fixture must redirect the policy directory'
        script = script.replace('E="/etc/hisn"\n', 'E=etc/hisn\n').replace('/usr/bin/hisnctl', './bin/hisnctl')
        script = script.replace('LAUNCHCTL=/usr/bin/launchctl', 'LAUNCHCTL=./bin/launchctl')
        script = script.replace('[ -x /bin/launchctl ] && LAUNCHCTL=/bin/launchctl\n', '')
        script = script.replace('/Library/LaunchDaemons/', './LaunchDaemons/').replace('chown root:wheel', './bin/chown root:wheel')
        env = dict(os.environ)
        env.pop('CYDIA', None)
        for previous in ('', '1.0.0-1~ratu1'):
            subprocess.run(['sh', '-s', 'configure', previous], cwd=root, input=script, text=True, env=env, check=True)
            assert (root / 'etc/hisn/disabled').read_text().startswith('experimental port:')
        calls = (root / 'calls').read_text()
        assert calls.count('applied safely') == 2
        assert calls.count('bootstrap system ') == 6
    print(f'{variant}: paths, scripts and default-off installer verified')


if __name__ == '__main__':
    check(sys.argv[1], Path(sys.argv[2]))
