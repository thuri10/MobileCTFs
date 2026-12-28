---
ctf: "UniVsThreats"
year: "2026"
stage: "Quals"
category: "mobile"
challenge: "phantomgate"
platform: "android"
author: null
difficulty: null
flag_format: null
source_url: "https://github.com/sajjadium/ctf-archives/tree/fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd/ctfs/UniVsThreats/2026/Quals/mobile/phantomgate"
upstream_commit: "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"
writeups: []
---
skyv3il

Deep in the outer-ring stations, PhantomGate protects command access to a classified orbital network.
You intercepted only an Android APK and the remote gateway endpoint. Somewhere inside the app is the path to forge an admin authentication proof and unlock the control channel.
Reverse the client, break the protection layers, and breach the gate before the auth window collapses.
The app doesn't run in unsafe environments.
At some point you will need to get the api system time.
