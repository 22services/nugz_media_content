#!/usr/bin/env python3
"""Gemini watches AND listens to a reel and reviews it like a human editor (the "ears" of the pipeline).

Claude cannot hear; Earshot measures sound; Gemini is the one frontier model that takes an MP4 and
understands picture + soundtrack together. This script uploads the film (Files API), asks for a
timestamped sound-design review as JSON, and PROVES the model heard and saw the film before trusting
it: it must transcribe a stretch of the voice (compared with our own Whisper transcript) and read
on-screen text at known times. A review that fails the proof is reported as not heard.

  python3 -I scripts/gemini_review.py FILM.mp4 [--model gemini-4-hydrogen] [--fps 4]
         [--proof analysis/sound_v5/proof.json] [--focus "the arcade section"] [--out review.json]

Key: GEMINI_API_KEY in the environment, or none at all when the cloud proxy injects it
(x-goog-api-key for generativelanguage.googleapis.com). Free tier: Google may use the content to
improve its products; the paid tier does not.
"""
import argparse, json, os, re, sys, time, unicodedata, urllib.request, urllib.error

API = "https://generativelanguage.googleapis.com"
KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "proxy-injected"

RUBRIC = """You are a senior sound designer and video editor reviewing a 9:16 French finance reel
(Instagram / TikTok). Watch the picture AND listen to the soundtrack together, at the exact timestamps.
The sound design rules of this team: only real recorded sound effects (synthesized-sounding beeps or
game-show buzzers look cheap), every effect caused by something on screen and on its exact frame,
voice always intelligible, dark trap music ~96 BPM under the voice after the hook.

Return ONLY JSON with this schema:
{
 "proof": {"transcript": "<the exact French words spoken between PROOF_T0 and PROOF_T1 s>",
           "onscreen": {PROOF_ONSCREEN_KEYS}},
 "overall": {"score_10": <0-10 as a demanding professional>, "summary": "<3 sentences>",
             "voice_intelligibility": "<ok / problems>", "music": "<level, fit, entry>",
             "realism": "<do the effects sound like real recordings or cheap synthesis>"},
 "issues": [{"t": <seconds, 0.1 precision>, "severity": "high|medium|low",
             "kind": "sync|too_loud|too_quiet|wrong_sound|cheap_sound|missing_sound|masking|mix|other",
             "what_you_hear": "...", "what_you_see": "...", "fix": "<concrete, e.g. move 80 ms earlier, -4 dB, replace by a real ...>"}],
 "keep": [{"t": <s>, "why": "<moments that work well>"}]
}
List every issue you can actually hear, most severe first, and nothing you cannot hear. FOCUS"""


def call(method, url, body=None, headers=None, raw=False, timeout=300):
    h = {"x-goog-api-key": KEY, **(headers or {})}
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    if data is not None and not isinstance(body, bytes): h.setdefault("Content-Type", "application/json")
    for k in range(5):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=timeout)
            return r if raw else json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:600]
            if e.code in (429, 500, 503) and k < 4: time.sleep(10 * 2 ** k); continue
            sys.exit(f"Gemini API {e.code}: {msg}")


def upload(path):
    size = os.path.getsize(path)
    r = call("POST", f"{API}/upload/v1beta/files", {"file": {"display_name": os.path.basename(path)}}, raw=True, headers={
        "X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(size), "X-Goog-Upload-Header-Content-Type": "video/mp4"})
    up = r.headers["x-goog-upload-url"]
    f = call("POST", up, open(path, "rb").read(), headers={"Content-Length": str(size), "X-Goog-Upload-Offset": "0",
             "X-Goog-Upload-Command": "upload, finalize"})["file"]
    while f.get("state") == "PROCESSING":
        time.sleep(3); f = call("GET", f"{API}/v1beta/{f['name']}")
    if f.get("state") != "ACTIVE": sys.exit(f"upload failed: {f}")
    return f


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower()); s = "".join(c for c in s if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", s)


def overlap(a, b):
    a, b = norm(a), norm(b)
    if not a or not b: return 0.0
    # longest-common-subsequence ratio on words
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a)):
        for j in range(len(b)):
            dp[i + 1][j + 1] = dp[i][j] + 1 if a[i] == b[j] else max(dp[i][j + 1], dp[i + 1][j])
    return dp[-1][-1] / max(len(a), len(b))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film"); ap.add_argument("--model", default=os.environ.get("GEMINI_MODEL", "gemini-4-hydrogen"))
    ap.add_argument("--fps", type=float, default=4.0, help="frames per second the model sees (default 4: sync needs more than 1)")
    ap.add_argument("--proof", default=os.path.join(os.path.dirname(__file__), "..", "analysis/sound_v5/proof.json"))
    ap.add_argument("--focus", default=""); ap.add_argument("--out")
    ap.add_argument("--file-uri", help="reuse an upload (48 h)")
    a = ap.parse_args()
    proof = json.load(open(a.proof))
    prompt = (RUBRIC.replace("PROOF_T0", str(proof["speech"]["t0"])).replace("PROOF_T1", str(proof["speech"]["t1"]))
              .replace("PROOF_ONSCREEN_KEYS", ", ".join(f'"{t}": "<the big text on screen at {t} s>"' for t in proof["onscreen"]))
              .replace("FOCUS", f"Pay special attention to: {a.focus}" if a.focus else ""))
    f = {"uri": a.file_uri} if a.file_uri else upload(a.film)
    body = {"contents": [{"role": "user", "parts": [
                {"file_data": {"file_uri": f["uri"], "mime_type": "video/mp4"},
                 "video_metadata": {"fps": a.fps}},
                {"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}}
    t0 = time.time()
    r = call("POST", f"{API}/v1beta/models/{a.model}:generateContent", body, timeout=600)
    txt = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
    rev = json.loads(re.sub(r"^```(json)?|```$", "", txt.strip()))
    # ---- proof of hearing / seeing
    heard = overlap(rev["proof"]["transcript"], proof["speech"]["text"])
    seen = [(t, exp, rev["proof"]["onscreen"].get(t, "")) for t, exp in proof["onscreen"].items()]
    saw = sum(overlap(got, exp) >= 0.5 for _, exp, got in seen) / max(1, len(seen))
    rev["_check"] = {"model": a.model, "file_uri": f["uri"], "seconds": round(time.time() - t0, 1),
                     "heard_voice": round(heard, 2), "read_screen": round(saw, 2),
                     "trusted": heard >= 0.6 and saw >= 0.5, "usage": r.get("usageMetadata")}
    if a.out: json.dump(rev, open(a.out, "w"), indent=1, ensure_ascii=False)
    c = rev["_check"]; o = rev["overall"]
    print(f"{a.model}: heard the voice {c['heard_voice']:.0%}, read the screen {c['read_screen']:.0%} -> "
          f"{'TRUSTED' if c['trusted'] else 'NOT TRUSTED (did not really hear/see the film)'}")
    print(f"score {o['score_10']}/10 — {o['summary']}\n  voice: {o['voice_intelligibility']}\n  music: {o['music']}\n  realism: {o['realism']}")
    for i in rev["issues"]:
        print(f"  {i['t']:6.1f}s {i['severity']:6} {i['kind']:13} {i['what_you_hear']}  ->  {i['fix']}")
    for k in rev.get("keep", []): print(f"  keep {k['t']:6.1f}s {k['why']}")


if __name__ == "__main__":
    main()
