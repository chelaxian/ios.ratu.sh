// Loads MediaGuard and checks what is refused and what still works. Harmless hand-made inputs.
#include <CoreFoundation/CoreFoundation.h>
#include <AudioToolbox/AudioToolbox.h>
#include <ImageIO/ImageIO.h>
#include <dlfcn.h>
#include <stdio.h>

static int made(const void *bytes, size_t n) {
    CFDataRef d = CFDataCreate(NULL, bytes, n);
    CGImageSourceRef s = CGImageSourceCreateWithData(d, NULL);
    CFRelease(d);
    if (s) CFRelease(s);
    return s != NULL;
}

static OSStatus conv(UInt32 fmt) {
    AudioStreamBasicDescription in = {0}, out = {0};
    in.mSampleRate = out.mSampleRate = 48000;
    in.mChannelsPerFrame = out.mChannelsPerFrame = 2;
    in.mFormatID = fmt;
    if (fmt == 'lpcm') { in.mFormatFlags = 12; in.mBitsPerChannel = 16; in.mBytesPerFrame = in.mBytesPerPacket = 4; in.mFramesPerPacket = 1; }
    out.mFormatID = 'lpcm'; out.mFormatFlags = 12; out.mBitsPerChannel = 32; out.mBytesPerFrame = out.mBytesPerPacket = 8; out.mFramesPerPacket = 1;
    AudioConverterRef c = NULL;
    OSStatus r = AudioConverterNew(&in, &out, &c);
    if (c) AudioConverterDispose(c);
    return r;
}

int main(int argc, char **argv) {
    // II*\0, IFD at 8, one entry: DNGVersion (0xC612) / a plain ImageWidth (0x0100)
    unsigned char dng[] = {'I','I',42,0, 8,0,0,0, 1,0, 0x12,0xC6, 1,0, 4,0,0,0, 1,4,0,0, 0,0,0,0};
    unsigned char tif[] = {'I','I',42,0, 8,0,0,0, 1,0, 0x00,0x01, 3,0, 1,0,0,0, 1,0,0,0, 0,0,0,0};
    if (argc > 1 && !dlopen(argv[1], RTLD_NOW)) { puts(dlerror()); return 1; }
    printf("dng_source=%d tiff_source=%d apac_status=%d pcm_status=%d\n",
           made(dng, sizeof(dng)), made(tif, sizeof(tif)), (int)conv('apac'), (int)conv('lpcm'));
    return 0;
}
