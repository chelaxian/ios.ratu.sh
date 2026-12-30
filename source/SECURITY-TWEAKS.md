# Sources of the security tweaks

For anyone who wants to read the code before installing.

## Other authors

| Folder | Upstream | Version | Licence |
|---|---|---|---|
| [AntiDarkSword](AntiDarkSword/) | [EolnMsuk/AntiDarkSword](https://github.com/EolnMsuk/AntiDarkSword) | 5.0.1 | GPL-3.0 |
| [Lockdown-roothide](Lockdown-roothide-upstream/) | [roothide/lockdown](https://github.com/roothide/lockdown) | 2.0 | GPL-3.0 |
| [BoringSSLCertFix](BoringSSLCertFix/) | [iCrazeiOS/BoringSSLCertFix](https://github.com/iCrazeiOS/BoringSSLCertFix) | 1.2 | none stated by the author |
| [MobileBackupFix](MobileBackupFix/) | [iCrazeiOS/MobileBackupFix](https://github.com/iCrazeiOS/MobileBackupFix) | 1.0 | none stated by the author |
| [CorelliumDecoy](CorelliumDecoy/) | [ghh-jb/CorelliumDecoy](https://github.com/ghh-jb/CorelliumDecoy) | 0.0.1-5+debug (rootful only) | GPL-3.0 |
| [anedPathTraversalFix](anedPathTraversalFix/) | [ghh-jb/anedPathTraversalFix](https://github.com/ghh-jb/anedPathTraversalFix) | 0.0.1 (commit 8769cc4) | GPL-3.0 |
| [Hisn v1.0.2 source](https://github.com/Yousef-Dev921/Hisn/tree/v1.0.2) | [Official release](https://github.com/Yousef-Dev921/Hisn/releases/tag/v1.0.2) | 1.0.2 (official rootless) | [MIT](../licenses/hisn/LICENSE) |
| [Hisn ports](https://github.com/chelaxian/ios.ratu.sh/tree/6b92645/source/Hisn-ports) | [Hisn v1.0.2](https://github.com/Yousef-Dev921/Hisn/releases/tag/v1.0.2) | 1.0.2-1~ratu1 (experimental Rootful and RootHide; disabled on fresh install; not device-tested) | [MIT](../licenses/hisn/LICENSE) |

## Written for this repository

- [BlobswapGuard](BlobswapGuard-rootless/)
- [MediaGuard](MediaGuard-rootless/)
- [lockdown, Dopamine port](Lockdown-rootless/)

RootHide builds of BoringSSLCertFix, MobileBackupFix, BlobswapGuard and MediaGuard: [build script](../scripts/build-security-tweaks.sh).
Rootful builds of BlobswapGuard, MediaGuard and lockdown, and the RootHide repack of anedPathTraversalFix: [build script](../scripts/build-security-rootful.sh). The other rootful packages are the authors' own releases, unchanged. None of the rootful builds have been run on a device by this repository.
