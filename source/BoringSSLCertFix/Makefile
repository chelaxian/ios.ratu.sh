ARCHS = arm64 arm64e
INSTALL_TARGET_PROCESSES = SpringBoard

# Xcode16 for rootless builds
ifeq ($(THEOS_PACKAGE_SCHEME),rootless)
export PREFIX = $(THEOS)/toolchain/Xcode16.xctoolchain/usr/bin/
TARGET = iphone:clang:14.5:14.0
else
export PREFIX = $(THEOS)/toolchain/Xcode11.xctoolchain/usr/bin/
TARGET = iphone:clang:14.5:12.0
endif

include $(THEOS)/makefiles/common.mk

TWEAK_NAME = BoringSSLCertFix

BoringSSLCertFix_FILES = Tweak.c
BoringSSLCertFix_CFLAGS = -fobjc-arc
BoringSSLCertFix_LIBRARIES = substrate
BoringSSLCertFix_FRAMEWORKS = CoreFoundation Security
BoringSSLCertFix_USE_MODULES = 0

include $(THEOS)/makefiles/tweak.mk
