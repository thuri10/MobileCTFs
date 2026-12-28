---
ctf: "UniVsThreats"
year: "2026"
stage: "Quals"
category: "mobile"
challenge: "irondrop"
platform: "android"
author: null
difficulty: null
flag_format: null
source_url: "https://github.com/sajjadium/ctf-archives/tree/fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd/ctfs/UniVsThreats/2026/Quals/mobile/irondrop"
upstream_commit: "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"
writeups: []
---
skyv3il

A decommissioned space relay is still forwarding “secure” command traffic through a hardened Android client.
The app is packed with anti-root and anti-instrumentation checks, and it speaks a custom binary protocol over raw TCP.

Your mission: reverse the client, reproduce the protocol logic, gain privileged access to the relay inbox, and extract the classified transmission
The app doesn't run in unsafe environments.
