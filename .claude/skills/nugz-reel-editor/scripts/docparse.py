#!/usr/bin/env python3
"""Turn the reel's script Google Doc (as returned by the Drive connector's read_file_content with
includeComments=true, saved verbatim to a .json file) into an edit plan skeleton.

  python3 -I docparse.py script_doc.json out/script.json [--md out/script.md]

Each numbered script line ("**05  **<comment_start id=X>text<comment_end id=X>") is paired with its
margin comment, whose fields follow the team's fixed order:
  🎬 PLAN (angle + framing)  🎭 JEU (acting)  🗣️ VOIX (delivery)  ✂️ MONTAGE (what the editor adds)
Also extracted: sections with their target times, the shooting sheet (block -> angle -> file -> lines),
the AI-animation prompt base and per-animation prompts, the 3 hook variants, the "ligne coupable"
(the line to drop first if the cut runs long), the target duration, and the un-anchored comments
(general notes such as the set-up checklist).
"""
import json, re, sys, argparse

FIELDS = {"🎬": "plan", "🎭": "jeu", "🗣": "voix", "✂": "montage"}
ANGLES = ("FACE", "GAUCHE", "DROITE")


def split_fields(txt):
    out, cur = {}, "note"
    for raw in txt.splitlines():
        line = raw.strip()
        hit = next((k for k in FIELDS if line.startswith(k)), None)
        if hit:
            cur = FIELDS[hit]
            line = re.sub(r"^\S+\s*(PLAN|JEU|VOIX|MONTAGE)\s*:\s*", "", line)
        if line:
            out[cur] = (out.get(cur, "") + " " + line).strip()
    return out


def table_rows(text, header_word):
    """Rows of the markdown table whose header row contains header_word."""
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if l.startswith("|") and header_word in l:
            rows = []
            for r in lines[i + 1:]:
                if not r.startswith("|"):
                    break
                cells = [c.strip().strip("*").strip() for c in r.strip().strip("|").split("|")]
                if not all(set(c) <= set(":- ") for c in cells):
                    rows.append(cells)
            return rows
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("doc"); ap.add_argument("out"); ap.add_argument("--md")
    a = ap.parse_args()
    d = json.load(open(a.doc))
    text = d["fileContent"]
    comments = {c["commentId"]: c["headPost"]["content"] for c in d.get("commentThreads", [])}
    anchored = set(re.findall(r"<comment_start id=([^>]+)>", text))

    # sections: "## **HOOK — 0:00 à 0:06**"
    sections = []
    for m in re.finditer(r"^##\s+\**(.+?)\**\s*$", text, re.M):
        title = m.group(1).strip("* ")
        tm = re.search(r"(\d+:\d\d)\s*à\s*(\d+:\d\d)", title)
        sections.append(dict(title=title, pos=m.start(), start=tm and tm.group(1), end=tm and tm.group(2)))

    lines = []
    for m in re.finditer(r"\*\*(\d{2})\s*\*\*\s*<comment_start id=([^>]+)>(.*?)<comment_end id=\2>", text, re.S):
        num, cid, body = m.group(1), m.group(2), m.group(3).strip()
        sec = [s for s in sections if s["pos"] < m.start()]
        f = split_fields(comments.get(cid, ""))
        plan = f.get("plan", "")
        hits = [(m.start(), m.group(0)) for m in re.finditer(r"\b(FACE|GAUCHE|DROITE)\b", plan)]  # upper-case = the angle
        angle = min(hits)[1] if hits else None   # first one: "DROITE … face à l'écran" is DROITE
        cut_first = "✂" in body[:3] or "COUPABLE" in comments.get(cid, "").upper()
        lines.append(dict(
            n=int(num), text=re.sub(r"^✂️?\s*", "", body), section=sec[-1]["title"] if sec else None,
            angle=angle, under_ai="sous IA" in plan or "(sous IA)" in plan,
            no_subtitles="Pas de sous-titres" in f.get("montage", "") or "sous IA" in plan,
            cut_first=cut_first, comment_id=cid, **{k: f.get(k, "") for k in ("plan", "jeu", "voix", "montage")}))

    blocks = [dict(block=r[0], angle=r[1], file=r[2], lines=[int(x) for x in re.findall(r"\d{2}", r[3])], notes=r[4])
              for r in table_rows(text, "Bloc") if len(r) >= 5 and r[0].isdigit()]
    prompts = [dict(anim=r[0], prompt=r[1]) for r in table_rows(text, "Prompt") if len(r) >= 2]
    base = re.search(r"Base commune[^\n]*\n\*?[«\"]\s*(.+?)\s*[»\"]\*?\s*\n", text)
    recap = [dict(time=r[0], image=r[1], text=r[2], sound=r[3]) for r in table_rows(text, "Temps") if len(r) >= 4]
    hooks = re.findall(r"\*\*([A-Z]) — ([^:*]+?)(?:\s*\(celle du script\))?\s*:\*\*\s*«\s*(.+?)\s*»", text)
    dur = re.search(r"durée visée\s*([\d–-]+\s*s)", text)
    title = re.sub(r"^#\s*", "", text.splitlines()[0]).strip()
    general = [comments[c] for c in comments if c not in {l["comment_id"] for l in lines}]

    plan = dict(title=title, doc_title=d.get("title"), target_duration=dur and dur.group(1),
                sections=[{k: s[k] for k in ("title", "start", "end")} for s in sections],
                lines=lines, shooting_blocks=blocks, ai_prompt_base=base and base.group(1),
                ai_prompts=prompts, montage_recap=recap,
                hooks=[dict(id=h[0], name=h[1].strip(), text=h[2]) for h in hooks],
                general_notes=general, unanchored_comment_ids=sorted(set(comments) - anchored))
    json.dump(plan, open(a.out, "w"), ensure_ascii=False, indent=1)

    missing = [l["n"] for l in lines if not l["angle"]]
    print(f"{title}: {len(lines)} lines, {len(blocks)} shooting blocks, {len(prompts)} AI prompts, "
          f"{len(hooks)} hooks, target {plan['target_duration']}")
    if missing: print("WARNING lines without an angle in their comment:", missing)
    shot = sorted(n for b in blocks for n in b["lines"])
    if blocks and shot != sorted(l["n"] for l in lines):
        print("WARNING shooting sheet lines != script lines:", sorted(set(shot) ^ {l['n'] for l in lines}))

    if a.md:
        with open(a.md, "w") as o:
            o.write(f"# {title}\n\nTarget {plan['target_duration']}\n\n| # | angle | IA | text | montage |\n|---|---|---|---|---|\n")
            for l in lines:
                o.write(f"| {l['n']:02d}{' ✂' if l['cut_first'] else ''} | {l['angle']} | {'IA' if l['under_ai'] else ''} "
                        f"| {l['text']} | {l['montage']} |\n")


if __name__ == "__main__":
    main()
