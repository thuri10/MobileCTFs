---
ctf: "0xV01D"
year: "2026-V2"
category: "mobile"
challenge: "LosIlluminados.apk"
platform: "android"
author: null
difficulty: null
flag_format: "0xV0ID{...}"
source_url: "https://github.com/sajjadium/ctf-archives/tree/fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd/ctfs/0xV01D/2026-V2/mobile/LosIlluminados.apk"
upstream_commit: "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"
writeups: []
---
0xkhaled

Our threat intel team pulled this APK off a decommissioned internal notification pipeline before the server was wiped.

The developer left a signal bundle inside — supposedly encrypted. The receiver logic is still intact. Multiple decoy flags are buried in the app to waste your time.

Reverse the interceptor, figure out how the key is derived, and decrypt the signal.

Flag format: 0xV0ID{...}
