TARGET := iphone:clang:15.2:15.2

include $(THEOS)/makefiles/common.mk

TOOL_NAME = corelliumd

corelliumd_FILES = main.m
corelliumd_CFLAGS = -fobjc-arc
corelliumd_CODESIGN_FLAGS = -Sentitlements.plist
corelliumd_INSTALL_PATH = /usr/libexec

include $(THEOS_MAKE_PATH)/tool.mk
