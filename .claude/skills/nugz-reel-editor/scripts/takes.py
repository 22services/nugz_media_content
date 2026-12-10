#!/usr/bin/env python3
"""Find the spoken slates ("Ligne cinq, prise deux" + hand clap) in a shooting block, cut each take,
pick the take to keep and check it against the script.

  python3 -I takes.py BLOCK_words.json script.json --file DROITE.mp4 [--angle DROITE] --out takes.json
  (several blocks: run once per block, then merge with --merge out.json a.json b.json ...)

BLOCK_words.json = word timestamps of the block (repo scripts/transcribe.py format: a list of
segments {text, words:[{w, s, e, p}]}). script.json = docparse.py output.

Rules from the team's shooting sheet:
- a take starts after its slate; the actor then holds 2 s of silence (clap included) and ends with
  1 s of held silence: the take is cut on its first and last spoken word, plus short margins;
- "garde" said right after a take marks the take to keep; with no "garde", the LAST take of the
  line is kept - unless it is incomplete (covers < 90 % of the script words, e.g. an aborted take):
  then the last complete take is kept and the choice is flagged for a human check;
- "ligne un-deux" = lines 01 and 02 played in one go (one take covers both lines).
Every kept take is compared word by word with the script text (similarity 0..1, coverage 0..1).
Similarity < 0.6 or coverage < 0.9 is flagged, with the best-matching take named.
"""
import argparse, difflib, json, re, unicodedata

UNITS = {"zero": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
         "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12, "treize": 13, "quatorze": 14,
         "quinze": 15, "seize": 16, "vingt": 20, "trente": 30}
SLATE = {"ligne", "lignes", "line", "lines", "lign"}
TAKE = {"prise", "prises", "prisee", "pris", "sequence", "sequences"}   # actors say « séquence » too
RANGE = {"a", "au", "et"}        # « ligne 3 à 5 » = lines 3, 4, 5
KEEP = {"garde", "gardes", "gardez", "garder"}
PRE, POST = 0.12, 0.30        # seconds kept before the first / after the last spoken word


def norm(w):
    w = unicodedata.normalize("NFKD", w.lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9€]+", " ", w).strip()


def flat_words(path):
    out = []
    for seg in json.load(open(path)):
        for x in seg["words"]:
            for k, t in enumerate(norm(x["w"]).split()):   # "un-deux" -> "un", "deux"; "dix-sept" -> "dix", "sept"
                out.append(dict(t=t, s=x["s"], e=x["e"], raw=x["w"].strip() if k == 0 else ""))
    return out


def read_number(ws, i):
    """Parse one number at ws[i] (digits or French words up to 39). Returns (value, next_index)."""
    if i >= len(ws): return None, i
    t = ws[i]["t"]
    if t.isdigit(): return int(t), i + 1
    if t not in UNITS: return None, i
    v, j = UNITS[t], i + 1
    if v in (10,) and j < len(ws) and ws[j]["t"] in ("sept", "huit", "neuf"):
        return 10 + UNITS[ws[j]["t"]], j + 1
    if v in (20, 30):
        if j + 1 < len(ws) and ws[j]["t"] == "et" and ws[j + 1]["t"] in ("un", "une"): return v + 1, j + 2
        if j < len(ws) and ws[j]["t"] in UNITS and 1 <= UNITS[ws[j]["t"]] <= 9: return v + UNITS[ws[j]["t"]], j + 1
    return v, j


def find_slates(ws):
    slates, i = [], 0
    while i < len(ws):
        t = ws[i]["t"]
        # Whisper hears « ligne » as « l'une » / « une »: « l'une douze » = ligne 12, « l'une à deux » = ligne 1 à 2
        lune = t == "l" and i + 1 < len(ws) and ws[i + 1]["t"] == "une"
        if t in SLATE or lune or (t == "une" and i + 1 < len(ws) and read_number(ws, i + 1)[0] is not None
                                    and any(x["t"] in TAKE for x in ws[i + 1:i + 6])):
            nums, j = [], i + (2 if lune else 1)
            if lune and j < len(ws) and ws[j]["t"] in RANGE: nums = [1]
            while True:
                if nums and j < len(ws) and ws[j]["t"] in RANGE:
                    v, k = read_number(ws, j + 1)
                    if v is not None and v > nums[-1]:
                        nums += list(range(nums[-1] + 1, v + 1)); j = k; continue
                v, k = read_number(ws, j)
                if v is None: break
                if v > 100 and len(str(v)) == 4:          # « 1415 » = lines 14-15
                    a_, b_ = divmod(v, 100); nums += list(range(a_, b_ + 1)) if a_ < b_ else [a_, b_]
                else: nums.append(v)
                j = k
            while j < len(ws) and ws[j]["t"] in ("plan", "animation", "ia", "voix", "voit", "off", "face",
                                                  "gauche", "droite", "ya"):   # « plan animation IA, voix off »
                j += 1
            take = None
            if nums and j < len(ws) and ws[j]["t"] in TAKE:
                take, j = read_number(ws, j + 1)
            elif nums and j >= 1 and ws[j - 1]["t"] == "plan" and read_number(ws, j)[0] is not None:
                take, j = read_number(ws, j)                  # « ligne 3 à 5, plan 1 » (plan used as prise)
            if nums and all(1 <= n <= 60 for n in nums):
                slates.append(dict(lines=nums, take=take, s=ws[i]["s"], e=ws[j - 1]["e"], i0=i, i1=j))
                i = j; continue
        i += 1
    return slates


def similarity(a, b):
    a, b = norm(a).split(), norm(b).split()
    return round(difflib.SequenceMatcher(None, a, b).ratio(), 3) if a and b else 0.0


def coverage(said, ref):
    """Share of the script's words found in order in the take (an aborted take scores low)."""
    a, b = norm(said).split(), norm(ref).split()
    if not b: return 0.0
    m = difflib.SequenceMatcher(None, a, b)
    return round(sum(x.size for x in m.get_matching_blocks()) / len(b), 3)


def block_takes(words_path, script, file, angle):
    ws = flat_words(words_path)
    slates = find_slates(ws)
    text_of = {l["n"]: l["text"] for l in script["lines"]}
    takes = []
    for k, sl in enumerate(slates):
        end_i = slates[k + 1]["i0"] if k + 1 < len(slates) else len(ws)
        body = ws[sl["i1"]:end_i]
        keep = False
        # "garde" after the take (the last word(s) before the next slate)
        while body and body[-1]["t"] in KEEP:
            keep = True; body = body[:-1]
        if not body:
            continue
        nxt = slates[k + 1]["s"] if k + 1 < len(slates) else body[-1]["e"] + POST
        a = max(body[0]["s"] - PRE, sl["e"])
        b = min(body[-1]["e"] + POST, nxt)
        said = " ".join(x["raw"] for x in body if x["raw"])
        ref = " ".join(text_of.get(n, "") for n in sl["lines"])
        takes.append(dict(file=file, angle=angle, lines=sl["lines"], take=sl["take"], a=round(a, 3), b=round(b, 3),
                          dur=round(b - a, 3), garde=keep, said=said, similarity=similarity(said, ref),
                          coverage=coverage(said, ref),
                          slate_at=sl["s"], gap_after_slate=round(body[0]["s"] - sl["e"], 2)))
    return takes


def select(takes, script):
    by_line = {}
    for t in takes:
        by_line.setdefault(tuple(t["lines"]), []).append(t)
    chosen, report = [], []
    for key, ts in by_line.items():
        kept = [t for t in ts if t["garde"]]
        complete = [t for t in ts if t["coverage"] >= 0.9]
        if kept:
            pick, reason = kept[-1], "garde"
        elif complete:
            pick = complete[-1]
            reason = "last take (no garde)" if pick is ts[-1] else \
                f"last COMPLETE take (take {ts[-1]['take']} is incomplete: coverage {ts[-1]['coverage']:.2f})"
        else:
            pick, reason = ts[-1], "last take (no garde) - no complete take"
        best = max(ts, key=lambda t: (t["coverage"], t["similarity"]))
        flag = pick["similarity"] < 0.6 or pick["coverage"] < 0.9 or (pick is not ts[-1] and not kept)
        chosen.append(dict(pick, reason=reason, flag=flag,
                           alternative=(best["take"] if flag and best is not pick else None)))
    lines_needed = {l["n"] for l in script["lines"]}
    covered = {n for c in chosen for n in c["lines"]}
    report = dict(missing_lines=sorted(lines_needed - covered), flagged=[c["lines"] for c in chosen if c["flag"]])
    return sorted(chosen, key=lambda c: c["lines"][0]), report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words", nargs="?"); ap.add_argument("script", nargs="?")
    ap.add_argument("--file"); ap.add_argument("--angle"); ap.add_argument("--out", required=True)
    ap.add_argument("--merge", nargs="+", help="merge several per-block takes.json into one plan")
    a = ap.parse_args()
    if a.merge:
        script = json.load(open(a.script)) if a.script else None
        allt = [t for p in a.merge for t in json.load(open(p))["takes"]]
        chosen, rep = select(allt, script) if script else (allt, {})
        json.dump(dict(takes=allt, chosen=chosen, report=rep), open(a.out, "w"), ensure_ascii=False, indent=1)
    else:
        script = json.load(open(a.script))
        takes = block_takes(a.words, script, a.file, a.angle)
        chosen, rep = select(takes, script)
        # missing lines are only meaningful for the lines this block was supposed to hold
        if a.angle:
            want = {l["n"] for l in script["lines"] if l["angle"] == a.angle}
            rep["missing_lines"] = sorted(want - {n for c in chosen for n in c["lines"]})
        json.dump(dict(takes=takes, chosen=chosen, report=rep), open(a.out, "w"), ensure_ascii=False, indent=1)
    d = json.load(open(a.out))
    for c in d["chosen"]:
        print(f"lines {'+'.join(f'{n:02d}' for n in c['lines'])}  take {c.get('take')}  {c['file']} "
              f"{c['a']:.2f}-{c['b']:.2f}s  sim {c['similarity']:.2f} cov {c['coverage']:.2f}  {c.get('reason','')}"
              f"{'  ⚠ CHECK' + (' (take ' + str(c['alternative']) + ' matches better)' if c.get('alternative') else '') if c.get('flag') else ''}")
    if d["report"].get("missing_lines"): print("MISSING lines (no take found):", d["report"]["missing_lines"])


if __name__ == "__main__":
    main()
