# CorelliumDecoy (modified)

- Upstream: https://github.com/ghh-jb/CorelliumDecoy
- Commit: [2f7bb88](https://github.com/ghh-jb/CorelliumDecoy/tree/2f7bb88cc4cbb387630f113f0a12e10be452d61e)
- Licence: GPL-3.0 (LICENSE in this folder)
- Package version in this repository: 0.0.1-5+ratu1

Changes made on 2026-12-26:

- `main.m`: added `#include <fcntl.h>`.
- `build.sh` (new): builds rootless and RootHide packages with clang on the device. It writes the control file, launchd plist and maintainer scripts; the upstream `Makefile`, `control` and `layout/` are kept for reference and not used.
- The binary is installed to `/usr/libexec/corelliumd-decoy/corelliumd` inside the jailbreak root, so it does not collide with the decoy shipped by AntiDarkSword.
- Screenshots are left out.

The `/usr/libexec/corelliumd` file check used by some exploit chains cannot be satisfied without a writable system volume; only the process-name check works. The rootless package was installed, run and removed on iOS 17.0 with Dopamine. The RootHide package has not been run on a device.
