---
ctf: "Defcamp"
year: "2023"
stage: "Quals"
category: "mobile"
challenge: "papp"
platform: "android"
author: null
difficulty: null
flag_format: null
source_url: "https://github.com/sajjadium/ctf-archives/tree/fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd/ctfs/Defcamp/2023/Quals/mobile/papp"
upstream_commit: "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"
writeups: []
---
Time to prove you can reverse Android apps. Get password then to get flag:

print("CTF{"+hashlib.sha256(b"CTF_"+password+b"_CTF").hexdigest()+"}")

*This challenge is proudly sponsored by UNbreakable Romaia (program with a focus on beginners in cyber security). You might find writeups online but you should act like you don't know that. *
