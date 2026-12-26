# CorelliumDecoy
A tool (actually a LaunchDaemon) that should protect your device from post-exploitation and payload delivery through coruna exploit kit.

***ONLY ROOTFUL JAILBREAKS ARE SUPPORTED***

# Why?
Every major exploit chain cheks, whether it is running on a research device or a corellium platform. I decided to make it think the device is running on a corellium platform, because it is pretty hard to mimic apple SRD. <br>
The most obvious ways to check if th chain is running on corellium are: <br>
1. Check if `/uzr/libexec/corelliumd` exists.
2. Check if `corelliumd` process is running.
So I wrote a LaunchDaemon that just hangs in backround (and consumes no resources thanks to CFRunLoopRun) and makes exploit chain detect your device as corellium virtual hardware. <br>
Here is the example of the chain that worked and the chain that failed: <br>
In-The-Wild exploitation: <br>
Chain worked: <br>
![Worked](https://github.com/ghh-jb/CorelliumDecoy/raw/main/without_protection_ITW.png)
Chain failed: <br>
![Failed](https://github.com/ghh-jb/CorelliumDecoy/raw/main/with_protection_ITW.png)

Local (thanks to @khanhduytran0 for the deobfuscated chain):
Chain worked: <br>

It stops at the moment after sandbox escape. Highly-sophisticated chains like ones used in Operation Triangulation of Coruna Kit do not continue infecting the device - that is the goal, I suppose.

# Building


