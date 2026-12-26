#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <string.h>
#import <substrate.h>

// used in 27.3.1's MBShouldCompactFileAtRelativePath
static const char *excludedPrefixes[] = {
	"/Library/SMS/Attachments/",
	"/Library/SMS/Parts/",
	"/Library/SMS/Recents/",
	"/Library/SMS/StickerCache/",
	"/Library/MessagesMetaData/",
};

static BOOL isExcludedPath(NSString *path) {
	if (!path.length) return NO;

	const char *p = [[NSString stringWithFormat:@"/%@/", path] UTF8String];
	for (size_t i = 0; i < sizeof(excludedPrefixes) / sizeof(*excludedPrefixes); i++) {
		if (strcasestr(p, excludedPrefixes[i])) return YES;
	}

	return NO;
}

static BOOL (*orig_isSQLiteFileAtPath)(id, SEL, NSString *, BOOL *, NSError *__autoreleasing *);
static BOOL hooked_isSQLiteFileAtPath(id self, SEL _cmd, NSString *path, BOOL *result, NSError *__autoreleasing *error) {
	if (isExcludedPath(path)) {
		if (result) *result = NO;
		return YES;
	}
	return orig_isSQLiteFileAtPath(self, _cmd, path, result, error);
}

static BOOL (*orig_copySQLiteFileAtPath)(id, SEL, NSString *, NSString *, NSTimeInterval, NSError *__autoreleasing *);
static BOOL hooked_copySQLiteFileAtPath(id self, SEL _cmd, NSString *src, NSString *dst, NSTimeInterval timeout, NSError *__autoreleasing *error) {
	if (isExcludedPath(src)) return NO;
	return orig_copySQLiteFileAtPath(self, _cmd, src, dst, timeout, error);
}

%ctor {
	Class meta = object_getClass(objc_getClass("MBSQLiteFileHandle"));
	if (!meta) return;

	MSHookMessageEx(meta, @selector(isSQLiteFileAtPath:result:error:), (IMP)hooked_isSQLiteFileAtPath, (IMP *)&orig_isSQLiteFileAtPath);
	MSHookMessageEx(meta, @selector(copySQLiteFileAtPath:toPath:timeout:error:), (IMP)hooked_copySQLiteFileAtPath, (IMP *)&orig_copySQLiteFileAtPath);
}
