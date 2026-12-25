// Blocks the hotd0g / blobswap sandbox escape: third-party apps may not call
// -[VCVoiceShortcutManagerAccessWrapper resolveBookmarkData:completion:] in siriactionsd.
// Plain C on purpose: the on-device clang gets ObjC literals, CFSTR and block calls wrong on arm64e.
#include <CoreFoundation/CoreFoundation.h>
#include <objc/runtime.h>
#include <objc/message.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>

extern int csops(pid_t pid, unsigned int ops, void *useraddr, size_t usersize);

#define CS_OPS_STATUS 0
#define CS_PLATFORM_BINARY 0x04000000

static IMP orig_resolve;

static void note(const char *what, const char *who) {
    char line[4400];
    int n = snprintf(line, sizeof(line), "%ld %s %s\n", (long)time(NULL), what, who);
    int fd = open("/var/mobile/Library/Shortcuts/BlobswapGuard.log", O_WRONLY | O_APPEND | O_CREAT, 0644);
    if (fd >= 0) { write(fd, line, n); close(fd); }
}

// proc_pidpath is refused by the daemon's sandbox, so identify the caller by code-signing state.
// Allowed: platform binaries and Apple's own apps (their application-identifier has no team prefix).
static int caller_allowed(id conn, char *who, size_t size) {
    pid_t pid = ((pid_t (*)(id, SEL))objc_msgSend)(conn, sel_registerName("processIdentifier"));
    uint32_t flags = 0;
    int rc = csops(pid, CS_OPS_STATUS, &flags, sizeof(flags));
    char app[256] = "?";
    CFStringRef key = CFStringCreateWithCString(NULL, "application-identifier", kCFStringEncodingUTF8);  // CFSTR crashes, see top
    CFTypeRef v = ((CFTypeRef (*)(id, SEL, CFStringRef))objc_msgSend)(
        conn, sel_registerName("valueForEntitlement:"), key);
    CFRelease(key);
    if (v && CFGetTypeID(v) == CFStringGetTypeID()) CFStringGetCString(v, app, sizeof(app), kCFStringEncodingUTF8);
    snprintf(who, size, "%s pid=%d csops=%d flags=%x", app, pid, rc, flags);
    return (rc == 0 && (flags & CS_PLATFORM_BINARY)) || strncmp(app, "com.apple.", 10) == 0;
}

static void hook_resolve(id self, SEL _cmd, id bookmark, id reply) {
    id conn = ((id (*)(Class, SEL))objc_msgSend)(objc_getClass("NSXPCConnection"), sel_registerName("currentConnection"));
    if (conn) {
        char path[400];
        if (!caller_allowed(conn, path, sizeof(path))) {
            note("blocked", path);
            ((void (*)(id, SEL))objc_msgSend)(conn, sel_registerName("invalidate"));
            return;  // no reply: the connection is gone
        }
        note("allowed", path);
    }
    ((void (*)(id, SEL, id, id))orig_resolve)(self, _cmd, bookmark, reply);
}

__attribute__((constructor)) static void init(void) {
    dlopen("/System/Library/PrivateFrameworks/VoiceShortcuts.framework/VoiceShortcuts", RTLD_NOW);
    Class cls = objc_getClass("VCVoiceShortcutManagerAccessWrapper");
    Method m = cls ? class_getInstanceMethod(cls, sel_registerName("resolveBookmarkData:completion:")) : NULL;
    if (!m) { note("method-not-found", ""); return; }
    orig_resolve = method_setImplementation(m, (IMP)hook_resolve);
    note("active", "");
}
