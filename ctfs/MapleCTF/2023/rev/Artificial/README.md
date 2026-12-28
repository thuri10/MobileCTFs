---
ctf: "MapleCTF"
year: "2023"
category: "rev"
challenge: "Artificial"
platform: "android"
author: null
difficulty: null
flag_format: null
source_url: "https://github.com/sajjadium/ctf-archives/tree/fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd/ctfs/MapleCTF/2023/rev/Artificial"
upstream_commit: "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"
writeups: []
---
A synthetic heart knows not the embrace of a key.
Note: the original APK was missing some checks, resulting in multiple valid keys that did not properly decrypt the flag. The new APK adds two additional checks on the input: 1 for the length, and 1 for something else. The final encryption key should be unique.
