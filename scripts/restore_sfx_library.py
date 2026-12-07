#!/usr/bin/env python3
"""Re-download the SFX files a frozen cue sheet uses, from their original free sources.

  python3 -I scripts/restore_sfx_library.py analysis/sound_v5/library_manifest.jsonl ~/sfx_library

Sound files are never committed (licences forbid redistributing them as standalone audio);
the manifest keeps the URL, licence and author of each one.
"""
import json, os, sys, time, urllib.request

man, lib = sys.argv[1], sys.argv[2]
n = 0
for line in open(man):
    m = json.loads(line)
    dst = os.path.join(lib, m["path"])
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for k in range(4):
        try:
            req = urllib.request.Request(m["url"], headers={"User-Agent": "Mozilla/5.0 nugz-reel-sound-kit"})
            data = urllib.request.urlopen(req, timeout=60).read()
            break
        except Exception:
            if k == 3: raise
            time.sleep(2 ** k * 2)
    open(dst, "wb").write(data); n += 1; time.sleep(0.3)
print(f"{n} downloaded into {lib}")
