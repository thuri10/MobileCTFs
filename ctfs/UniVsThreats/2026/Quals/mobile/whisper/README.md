---
ctf: "UniVsThreats"
year: "2026"
stage: "Quals"
category: "mobile"
challenge: "whisper"
platform: "android"
author: null
difficulty: null
flag_format: null
source_url: "https://github.com/sajjadium/ctf-archives/tree/fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd/ctfs/UniVsThreats/2026/Quals/mobile/whisper"
upstream_commit: "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"
writeups: []
---
skyv3il

A deep-space relay known as Whisper streams encrypted telemetry from orbital stations.
Your mission is to analyze the Android client and recover the access token used by the control API.
Something in the local signal path is leaking more than it should. Capture the right artifact, authenticate to the relay endpoint, and retrieve the flag.
