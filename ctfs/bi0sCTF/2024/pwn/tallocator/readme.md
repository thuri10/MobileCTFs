---
ctf: "bi0sCTF"
year: "2024"
category: "pwn"
challenge: "tallocator"
platform: "android"
author: null
difficulty: null
flag_format: null
source_url: "https://github.com/sajjadium/ctf-archives/tree/fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd/ctfs/bi0sCTF/2024/pwn/tallocator"
upstream_commit: "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"
writeups: []
---
Built our enhanced memory allocator, designed specifically for admins and prioritizing both speed and security. Experience the boost in performance firsthand with our website speed tester.


docker build -t tallocator .
docker run -d -it --net=host --privileged -v /dev/kvm:/dev/kvm tallocator
