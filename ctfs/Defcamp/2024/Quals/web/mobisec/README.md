---
ctf: "Defcamp"
year: "2024"
stage: "Quals"
category: "web"
challenge: "mobisec"
platform: "android"
author: null
difficulty: null
flag_format: null
source_url: "https://github.com/sajjadium/ctf-archives/tree/fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd/ctfs/Defcamp/2024/Quals/web/mobisec"
upstream_commit: "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"
writeups: []
---
Secure note-taking app.

You are given a wordlist. Furthermore rockyou.txt may be of use.

Note that the initial data on the server was stored differently, and decryption should take in consideration: nonce, tag, ciphertext = encrypted_data[:16], encrypted_data[16:32], encrypted_data[32:]. Use pycryptodome and default key derivation hashing algorithm.
