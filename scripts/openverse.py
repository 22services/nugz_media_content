#!/usr/bin/env python3
"""Openverse sound search + download for the agent (tool 1 of 3 of the sound kit).

Openverse (api.openverse.org, WordPress Foundation) indexes millions of openly licensed sounds
(Freesound, Jamendo, Wikimedia Commons). The anonymous API is free and needs no key.
Only licences safe for a monetised reel are allowed: CC0, PDM (public domain), CC BY (credit).

  python3 -I scripts/openverse.py search "whoosh" [--max-dur 3] [-n 20] [--license cc0,pdm,by]
  python3 -I scripts/openverse.py get "whoosh" --to LIB/whoosh [-n 8] [--max-dur 3]

`get` downloads the top results and appends one line per file to LIB/openverse_manifest.jsonl
(title, creator, licence, landing page) so analysis/audio_credits.md can be written from it.
"""
import argparse, json, os, re, sys, time, urllib.parse, urllib.request

API = "https://api.openverse.org/v1/audio/"
UA = "nugz-reel-sound-kit/1.0"
SAFE = {"cc0", "pdm", "by"}


def call(url):
    for k in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:                       # rate limit / network: back off politely
            if k == 3: raise
            time.sleep(2 ** k * 2); last = e


def search(q, n=20, license="cc0,pdm,by", max_dur=None, min_dur=None):
    lic = ",".join(x for x in license.split(",") if x in SAFE)
    out, page = [], 1
    while len(out) < n and page <= 5:
        url = API + "?" + urllib.parse.urlencode({"q": q, "license": lic, "page_size": 20, "page": page})
        d = json.loads(call(url))
        for r in d["results"]:
            dur = (r.get("duration") or 0) / 1000
            if max_dur and (not dur or dur > max_dur): continue
            if min_dur and dur < min_dur: continue
            if r["license"] not in SAFE: continue
            out.append({"id": r["id"], "title": r["title"], "dur": round(dur, 2), "license": r["license"],
                        "license_version": r.get("license_version"), "creator": r.get("creator"),
                        "landing": r.get("foreign_landing_url"), "url": r["url"], "source": r.get("source"),
                        "filetype": r.get("filetype") or "mp3",
                        "tags": [t["name"] for t in (r.get("tags") or [])][:10]})
        if page >= d.get("page_count", 1): break
        page += 1; time.sleep(0.5)
    return out[:n]


def slug(s): return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_")[:40] or "sound"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["search", "get"]); ap.add_argument("query")
    ap.add_argument("-n", type=int, default=12); ap.add_argument("--license", default="cc0,pdm,by")
    ap.add_argument("--max-dur", type=float); ap.add_argument("--min-dur", type=float)
    ap.add_argument("--to", help="folder for `get`")
    a = ap.parse_args()
    res = search(a.query, a.n, a.license, a.max_dur, a.min_dur)
    if a.cmd == "search":
        for r in res:
            print(f"{r['id'][:8]}  {r['dur']:6.2f}s  {r['license']:4}  {r['source']:10} {r['title'][:50]}  ({r['creator']})")
        print(f"{len(res)} results for {a.query!r}"); return
    if not a.to: sys.exit("get needs --to FOLDER")
    os.makedirs(a.to, exist_ok=True)
    man = os.path.join(os.path.dirname(os.path.abspath(a.to)), "openverse_manifest.jsonl")
    for r in res:
        f = os.path.join(a.to, f"ov_{slug(r['title'])}_{r['id'][:8]}.{r['filetype']}")
        if not os.path.exists(f):
            with open(f, "wb") as fh: fh.write(call(r["url"]))
            with open(man, "a") as m: m.write(json.dumps({**r, "file": os.path.relpath(f, os.path.dirname(man)),
                                                          "query": a.query}) + "\n")
            time.sleep(0.4)
        print(f"{r['license']:4} {r['dur']:6.2f}s {f}")


if __name__ == "__main__":
    main()
