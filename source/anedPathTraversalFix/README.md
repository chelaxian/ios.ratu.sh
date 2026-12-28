# anedPathTraversalFix
Fix for CVE-2022-32845 - aned path traversal. Patched in iOS 15.6.

This patches weightBufs exploit chain.
Here is the log:
```
[+] Loading AppleNeuralEngine framework ...OK
[+] Patching model.hwx with custom initInfo section ... OK
[+] Stage 1: Grooming kernel memory ...
[+] Grooming IOSurface_zone ... OK
[+] Grooming pageable maps ... OK
[+] Grooming kernel_map ... FAIL
[-] Unable to load model.hwx. First make sure the macho->cpusubtype is correct.
If so, type 'idevicesyslog -u UDID --debug --match AppleH11ANEInterface' to figure out the error
```

This looks like incorrect cpusubtype, but in fact it is the tweak blocking the loadModel with ../../ in the `kANEFIsInMemoryModelTypeKey`.

# Building
Prerequisites:
- Make sure you have theos installed
- Make sure you have specified your sdks in Makefile

Now you can simply run `make package` or `make package THEOS_PACKAGE_SCHEME=rootless` depending on your jailbreak environment.
After that install it via sileo/cydia/zebra/ssh.

# License
GNU GENERAL PUBLIC LICENSE Version 3. See the `LICENSE` file.