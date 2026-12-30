# Experimental Hisn ports

These are build inputs for unofficial Hisn 1.0.2 test packages for `iphoneos-arm` (rootful) and `iphoneos-arm64e` (RootHide). They do not affect the official rootless package. The upstream source is pinned to the [v1.0.2 release](https://github.com/Yousef-Dev921/Hisn/releases/tag/v1.0.2); the [MIT notices](../../licenses/hisn/) are retained.

- Rootful uses the root filesystem paths and standard LaunchDaemons. RootHide uses the native Theos scheme, `jbroot()` for package-owned files, and RootHide's virtual-root path convention in shell scripts and daemon plists. The port does not assume that plain Bootstrap can inject into every system process or run every LaunchDaemon.
- Both candidates start **disabled** on a fresh install; code hooks also stay off if no trusted policy file can be read. The permission audit and permission-changing commands are disabled: the original implementation is designed for a separate `/var/jb` tree. Upstream device confirmation data is not used to certify these ports.
- The three tweaks and the Settings bundle are built for arm64 and arm64e; `hisnctl` remains standalone arm64. CI validates the package, paths, plists, Mach-O slices, signatures and CLI entitlements without running the package's scripts on an iPhone.

The macOS workflow builds both variants independently. Its artifacts are **not** APT releases. Before publication, test install and removal, launchd `apply`/`guard`/`respond`, policy and kill switch reads from an injected process, the Settings bundle, and observed injection on each target. Record OS and jailbreak version, then test level 1 behind a reversible setup. An unverified build is not a claim that a fix is active.
