ARCHS = arm64 arm64e
INSTALL_TARGET_PROCESSES = backupd BackupAgent2
export SDKVERSION = 14.5
export PREFIX = $(THEOS)/toolchain/Xcode16.xctoolchain/usr/bin/

include $(THEOS)/makefiles/common.mk

TWEAK_NAME = MobileBackupFix

MobileBackupFix_FILES = Tweak.x
MobileBackupFix_CFLAGS = -fobjc-arc
MobileBackupFix_LIBRARIES = substrate
MobileBackupFix_FRAMEWORKS = Foundation
MobileBackupFix_USE_MODULES = 0

include $(THEOS)/makefiles/tweak.mk
