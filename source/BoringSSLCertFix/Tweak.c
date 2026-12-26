#include <CoreFoundation/CoreFoundation.h>
#include <dlfcn.h>
#include <mach-o/dyld.h>
#include <substrate.h>

typedef struct __SecCertificate *SecCertificateRef;
extern SecCertificateRef SecCertificateCreateWithBytes(CFAllocatorRef, const uint8_t *, CFIndex);

static const uint8_t *(*buffer_data)(const void *);
static size_t (*buffer_len)(const void *);

// https://github.com/google/boringssl/blob/44fd7610cb31e1be32736ed9028073f446cc6976/crypto/stack/stack.cc#L31-L34
typedef struct {
    size_t num;
    void **data;
} StackHeader;

static CFArrayRef (*orig_copy_certs)(void *, void *);
static CFArrayRef hooked_copy_certs(void *ctx, void *certs) {
    if (certs) {
        const StackHeader *stack = (const StackHeader *)certs;
        if (stack->num > 0 && stack->data) {
            const void *leaf = stack->data[0];
            if (leaf) {
                // validate leaf
                SecCertificateRef cert = SecCertificateCreateWithBytes(kCFAllocatorDefault, buffer_data(leaf), (CFIndex)buffer_len(leaf));
                if (!cert) return NULL; // leaf invalid, reject
                CFRelease(cert);
            }
        }
    }
    return orig_copy_certs(ctx, certs);
}

static BOOL hooked = NO;

static void attempt_hook(void) {
    if (hooked) return;

    MSImageRef image = MSGetImageByName("/usr/lib/libboringssl.dylib");
    if (!image) return;

    buffer_data = (const uint8_t *(*)(const void *))MSFindSymbol(image, "_CRYPTO_BUFFER_data");
    buffer_len = (size_t (*)(const void *))MSFindSymbol(image, "_CRYPTO_BUFFER_len");

    void *target = MSFindSymbol(image, "_boringssl_helper_copy_certificates_from_CRYPTO_BUFFERs"); // ios 13-27
    if (!target) target = MSFindSymbol(image, "_boringssl_context_extract_certificates_from_CRYPTO_BUFFERs"); // ios 12

    if (!buffer_data || !buffer_len || !target) return;

    MSHookFunction(target, (void *)hooked_copy_certs, (void **)&orig_copy_certs);
    hooked = YES;
}

static void on_image_added(const struct mach_header *mh, intptr_t slide) {
    if (hooked) return;

    Dl_info info;
    if (!dladdr(mh, &info) || !info.dli_fname) return;
    if (!strstr(info.dli_fname, "libboringssl.dylib")) return;

    attempt_hook();
}

__attribute__((constructor)) static void init(void) {
    _dyld_register_func_for_add_image(on_image_added);
}
