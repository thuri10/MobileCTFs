---
ctf: "Cryovault"
year: "2026"
stage: "Quals"
category: "mobile"
challenge: "Field_Console"
platform: "android"
author: null
difficulty: null
flag_format: null
source_url: "https://github.com/sajjadium/ctf-archives/tree/fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd/ctfs/Cryovault/2026/Quals/mobile/Field_Console"
upstream_commit: "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"
writeups: []
---
SR

Field teams use the Field Console handset app to talk to dispatch nodes on the depot network. Routine jobs go through fine from the handset. The maintenance side is supposed to be off-limits to it.

Connect to the node at the host and port you are given (nc). Attachment: field-console.apk. Flag format: isfcr{...}.
