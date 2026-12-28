// Refuses two file formats behind exploited parser bugs, only in messaging and mail processes:
//   DNG images      - ImageIO,   CVE-2025-43300 (fixed by Apple in 18.6.2)
//   APAC audio      - CoreAudio, CVE-2025-31200 (fixed by Apple in 18.4.1)
// Plain C on purpose: the on-device clang gets ObjC literals and block calls wrong on arm64e.
#include <CoreFoundation/CoreFoundation.h>
#include <AudioToolbox/AudioToolbox.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
#include <syslog.h>
#include <unistd.h>

typedef const void *ImageSource;
static ImageSource (*orig_data)(CFDataRef, CFDictionaryRef);
static ImageSource (*orig_url)(CFURLRef, CFDictionaryRef);
static void (*orig_update)(ImageSource, CFDataRef, bool);
static OSStatus (*orig_conv)(const AudioStreamBasicDescription *, const AudioStreamBasicDescription *, AudioConverterRef *);
static OSStatus (*orig_conv_specific)(const AudioStreamBasicDescription *, const AudioStreamBasicDescription *,
                                      UInt32, const AudioClassDescription *, AudioConverterRef *);

// DNG is TIFF with a DNGVersion tag (0xC612) in the first directory.
static int is_dng(const uint8_t *p, size_t len) {
    if (len < 16) return 0;
    int le = p[0] == 'I' && p[1] == 'I' && p[2] == 42 && p[3] == 0;
    int be = p[0] == 'M' && p[1] == 'M' && p[2] == 0 && p[3] == 42;
    if (!le && !be) return 0;
#define U16(o) (le ? (uint32_t)(p[o] | p[(o) + 1] << 8) : (uint32_t)(p[o] << 8 | p[(o) + 1]))
#define U32(o) (le ? (U16(o) | U16((o) + 2) << 16) : (U16(o) << 16 | U16((o) + 2)))
    size_t ifd = U32(4);
    if (ifd > len - 2) return 1;  // directory is outside what we can inspect: refuse
    uint32_t n = U16(ifd);
    for (uint32_t i = 0; i < n; i++) {
        size_t e = ifd + 2 + (size_t)i * 12;
        if (e + 12 > len) return 1;
        if (U16(e) == 0xC612) return 1;
    }
    return 0;
}

static int data_is_dng(CFDataRef d) {
    return d && is_dng(CFDataGetBytePtr(d), (size_t)CFDataGetLength(d));
}

static ImageSource hook_data(CFDataRef d, CFDictionaryRef o) {
    if (data_is_dng(d)) { syslog(LOG_WARNING, "[MediaGuard] blocked DNG data"); return NULL; }
    return orig_data(d, o);
}

static ImageSource hook_url(CFURLRef url, CFDictionaryRef o) {
    char path[PATH_MAX];
    if (url && CFURLGetFileSystemRepresentation(url, true, (UInt8 *)path, sizeof(path))) {
        int fd = open(path, O_RDONLY | O_NONBLOCK);
        if (fd >= 0) {
            uint8_t head[65536];
            ssize_t n = read(fd, head, sizeof(head));
            close(fd);
            if (n > 0 && is_dng(head, (size_t)n)) { syslog(LOG_WARNING, "[MediaGuard] blocked DNG file"); return NULL; }
        }
    }
    return orig_url(url, o);
}

static void hook_update(ImageSource s, CFDataRef d, bool final) {
    if (data_is_dng(d)) { syslog(LOG_WARNING, "[MediaGuard] blocked DNG stream"); return; }
    orig_update(s, d, final);
}

static int is_apac(const AudioStreamBasicDescription *in, const AudioStreamBasicDescription *out) {
    return (in && in->mFormatID == 'apac') || (out && out->mFormatID == 'apac');
}

static OSStatus hook_conv(const AudioStreamBasicDescription *in, const AudioStreamBasicDescription *out, AudioConverterRef *c) {
    if (is_apac(in, out)) { syslog(LOG_WARNING, "[MediaGuard] blocked APAC converter"); if (c) *c = NULL; return kAudioConverterErr_FormatNotSupported; }
    return orig_conv(in, out, c);
}

static OSStatus hook_conv_specific(const AudioStreamBasicDescription *in, const AudioStreamBasicDescription *out,
                                   UInt32 n, const AudioClassDescription *d, AudioConverterRef *c) {
    if (is_apac(in, out)) { syslog(LOG_WARNING, "[MediaGuard] blocked APAC converter"); if (c) *c = NULL; return kAudioConverterErr_FormatNotSupported; }
    return orig_conv_specific(in, out, n, d, c);
}

__attribute__((constructor)) static void init(void) {
    void *ek = dlopen("/var/jb/usr/lib/libellekit.dylib", RTLD_NOW);  // Dopamine
    if (!ek) ek = dlopen("@loader_path/.jbroot/usr/lib/libsubstrate.dylib", RTLD_NOW);  // RootHide
    if (!ek) ek = dlopen("/usr/lib/libsubstrate.dylib", RTLD_NOW);  // rootful
    if (!ek) ek = dlopen("/Library/Frameworks/CydiaSubstrate.framework/CydiaSubstrate", RTLD_NOW);  // rootful
    void (*hook)(void *, void *, void **) = ek ? (void (*)(void *, void *, void **))dlsym(ek, "MSHookFunction") : NULL;
    if (!hook) return;
    void *io = dlopen("/System/Library/Frameworks/ImageIO.framework/ImageIO", RTLD_NOW);
    void *at = dlopen("/System/Library/Frameworks/AudioToolbox.framework/AudioToolbox", RTLD_NOW);
    void *f;
    if (io && (f = dlsym(io, "CGImageSourceCreateWithData"))) hook(f, (void *)hook_data, (void **)&orig_data);
    if (io && (f = dlsym(io, "CGImageSourceCreateWithURL"))) hook(f, (void *)hook_url, (void **)&orig_url);
    if (io && (f = dlsym(io, "CGImageSourceUpdateData"))) hook(f, (void *)hook_update, (void **)&orig_update);
    if (at && (f = dlsym(at, "AudioConverterNew"))) hook(f, (void *)hook_conv, (void **)&orig_conv);
    if (at && (f = dlsym(at, "AudioConverterNewSpecific"))) hook(f, (void *)hook_conv_specific, (void **)&orig_conv_specific);
}
