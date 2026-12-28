TARGET := iphone:clang:15.2:14.0


include $(THEOS)/makefiles/common.mk

TWEAK_NAME = anedPathTraversalFix

anedPathTraversalFix_FILES = Tweak.x
anedPathTraversalFix_CFLAGS = -fobjc-arc -Wno-unused

include $(THEOS_MAKE_PATH)/tweak.mk
