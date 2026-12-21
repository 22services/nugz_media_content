---
name: nugz-reel-editor
description: Edit a nugz finance reel (9:16 TikTok / Instagram Reels / YouTube Shorts) from the raw takes in a Google Drive folder named after the reel and the team's script Google Doc whose margin comments (🎬 PLAN, 🎭 JEU, 🗣️ VOIX, ✂️ MONTAGE) are the edit brief - find the spoken slates "Ligne X, prise Y" and "garde", keep the right takes, put the lines back in script order with the right angle, add the AI explainer animations (Grid, Arcade or Stage style), word cards, @planfomo-style captions placed inside the three apps' safe zones, the remastered voice and real-recorded SFX, then check and deliver. Use this whenever the user drops or mentions new rushes, a brut / raw video, a Drive folder for a reel, a script doc to edit from, a new nugz / trading / leverage reel, or asks to re-edit, re-cut, caption, animate or fix the dead zone / safe zone of a reel - even if they only say "the new video is in Drive" or "edit this one like the last".
---

# nugz reel editor

You are the editor of the nugz reels. The actor shoots out of order, by camera angle, from a script
doc; you rebuild the reel in script order, following the doc's margin comments, in the house DA,
with a sound mix the team has already tuned. The person you work for judges on a phone, in the
apps: what matters is that nothing important is hidden by the app's interface, every number is
right and readable, the voice is clean and the effects sit under it.

Work in the repo `22services/nugz_media_content` (add and clone it if the session lacks it) and
read its `CLAUDE.md` first: it holds the DA, the sound kit and the rules, and it wins over this
skill if they differ. Bundled here:
- `scripts/docparse.py` — script doc → `script.json` (lines, angles, montage notes, shooting blocks, prompts, hooks)
- `scripts/takes.py` — block transcript → takes found by their slates, the kept take per line, checked against the script
- `scripts/safe_zone.py` — TikTok / Reels / Shorts dead zones: spec, overlay, contact sheet, box checker
- `scripts/drive_fetch.sh` — download a big video from Drive (link-shared) into `original/<reel>/`, read-only
- `scripts/upload_master.sh` — the encode settings of the file that gets posted, and the check that a file meets them
- `scripts/cut_check.py` — every silence ≥ 0.4 s at a cut, and every cut that clips a sentence end or leaves dead air
- `scripts/echo_meter.py` — the voice's « echo » in numbers: decay after phrase ends, room tail, boxiness vs an accepted voice
- `references/script_doc.md` (read before planning), `references/safe_zones.md` (before placing any
  text), `references/da_and_sound.md` (before the animation, caption and sound passes)

## 1. Intake (Drive)

1. Find the folder: Drive `search_files` with `title contains '<reel name>' and mimeType =
   'application/vnd.google-apps.folder'`, then list it with `parentId = '<id>'`. Expect the script
   doc, the block videos (`FACE`, `GAUCHE`, `DROITE` …, sometimes `IMG_xxxx.MOV`: identify the angle
   from the slates and the picture), and the images the doc names (image 1, image 2…).
2. Read the doc with `read_file_content` and `includeComments: true`; save the JSON verbatim to
   `analysis/<reel>/script_doc.json` and run `docparse.py` → `script.json` + `script.md`. Read the
   warnings.
3. Videos are hundreds of MB: the connector's inline download cannot carry them. Use
   `drive_fetch.sh FILE_ID original/<reel>/<name>`. It needs the folder shared "Anyone with the
   link – Viewer"; if it reports a login page, ask the user to share the folder by link (they can
   turn it off afterwards) — do not change the sharing yourself. Originals stay read-only, never in
   git (`.gitignore`); record their SHA-256. Images can come through `download_file_content`.
4. **Ask before building** (one message, short): which **animation style** (list Grid, Arcade and Stage,
   one line each, from `CLAUDE.md`), and for Arcade the paid-generation budget (HeliosGen rule: ask
   above 4 generations, any 4K or ≥ 15 s shot). Also ask anything the doc leaves truly open (e.g.
   a hook variant B/C was filmed too). Everything else follows the doc and the DA — don't ask.

## 2. Takes and assembly

1. Transcribe each block with word timestamps (repo `scripts/transcribe.py`, faster-whisper small,
   French, on a 16 kHz mono wav extracted with ffmpeg).
2. `takes.py BLOCK_words.json script.json --file <block> --angle <ANGLE> --out takes_<block>.json`
   per block, then `--merge` into one. It keeps the take followed by « garde », otherwise the last
   *complete* take, and flags takes that don't match the script. Look at every flag: listen-check by
   transcript, and when two takes are both complete, prefer the cleaner one only if the doc's VOIX
   note (pause, emphasis) is better respected — say which you took and why.
3. Refine cut points on the **speech envelope** (10 ms frames, 120 Hz–6 kHz), never on Whisper's
   word times alone: Whisper stretches the last word of a take over the silence after it (« marge. »
   385.66–386.78 when the voice stopped at 385.75: the 1.2 s « blank » between lines 14 and 15 of
   Levier ESMA v1). In = ~0.1 s before the first phoneme. Out = **0.18–0.25 s after the last phoneme**:
   less clips the sentence's end (« you switch to the next line too quickly »), more is dead air.
   Cut in silence with 10–12 ms fades, but **no fade where two pieces are contiguous in the same
   take** (a picture cut on a continuous sentence: the audio must run through untouched). Keep the
   pauses the VOIX column asks for (« 0,3 s de silence avant … »), nothing longer: between two lines
   the voice gap is ~0.3–0.4 s. The slate, the clap, « garde » and the 2 s / 1 s holds never reach the reel.
   **Never cut words out of a sentence** to save time (v1 dropped « dans le trading des particuliers »
   from line 5: the user heard a sentence that never ends). Cut whole lines, and only with the user.
4. Build the cut list in script order: each piece = file, in/out, line(s), angle, framing from PLAN
   (très serré / serré / large → crop), zooms and punch-ins from MONTAGE. Check the total against the
   target duration; over the limit → drop the « ligne coupable » first. Estimate the duration as
   soon as the first block is cut (the actor's words per second × the script's word count): the
   section times in the doc are usually optimistic, and a reel that will land at 80 s instead of
   70 s is a decision for the user, raised before the animations are built, not after.
   A pause the VOIX column asks for but the take doesn't have (« 0,3 s avant … ») can be made by
   splitting the take there and inserting room tone from the same block, hidden by the punch-in or
   cut the MONTAGE note puts on that word — **never with a freeze frame or a jump cut on the same
   framing** (v1 line 5: jump cut + 0.3 s freeze = « the plan is strange »). If the actor already
   paused nearby (e.g. after the previous clause), use his pause.
   **Don't drop a « ligne coupable » on your own** when it carries the argument: v1 cut line 18
   (« ça ne t'oblige pas à l'utiliser à fond ») to save 3 s and the user: « the video has no sense if
   we remove it ». Being 2–5 s over the target is better than a broken argument: say it, and let the
   user choose.
   Long rhetorical pauses inside a line (> 0.5 s, e.g. after a question) are tightened to ~0.3 s by
   splitting the take and alternating framings (1.0 ↔ 1.10 punch-in), never by a cut on the same framing.
5. Picture check before anything else: a contact sheet of the cut (one frame per piece) — are the
   angles right, eyes in the y 420–1000 band, props (post-it…) where the doc says, colour matched
   across blocks (same tone-map / grade)? Every framing is a **choice per line**: frame the face on
   the eyes band with the background that line needs (v1's DROITE « large » put the face low in a
   corner under the monitors: « strange plan »). A wide framing only where something else must
   share the frame (an inset, a prop), and even then the eyes stay in the band.
6. Run `cut_check.py voice_raw.wav timeline.json` on the assembled voice: 0 silences ≥ 0.4 s at a
   cut, no CLIPPED ending, no DEAD AIR, unless a VOIX note asks for that pause (say which).
7. **The hook's end is the most watched second of the reel**: don't hold on the face after the last
   word (v1 held 1.2 s under the « ORDRE REFUSÉ » banner: « too big blank, awkward »). Show the hook's
   payoff text on the last word, keep ~0.6 s after it for reading, and leave with a motion
   transition (zoom-through / whip with blur into the next scene, whoosh peaking on the cut, the
   music drop on the next frame) — never a plain cut after a pause.

## 3. Picture: animations, cards, images, captions

- **Safe zones first** (`references/safe_zones.md`). Any text a viewer must read goes inside x 90–900,
  y 260–1440; centred text ≤ 720 px wide; captions centred on y ≈ 1230; word cards inside x 180–900,
  y 300–1400; animation HUDs below y 260. Have the renderer log every text box it draws and run
  `safe_zone.py boxes` (0 violations), then `safe_zone.py sheet FILM.mp4 sheet.jpg --every 2` and
  look at the sheet. The first reel (v2–v8) had its captions at y 1470–1830, under the apps'
  bottom block — don't repeat it.
- **AI animations**: one scene per « animation IA n°k », spanning its « suite » lines, timed on the
  kept voice. Grid = coded in the edit; Arcade = HeliosGen keyframes + Kling, then overlays. Numbers
  and labels always drawn by the edit, never left to the model. No captions over them.
- **Word cards** and on-screen texts exactly as the MONTAGE notes say, accent word in `#f4c430`.
- **Images** from the folder with the stated treatment (rounded corners, filter, pan, slow zoom);
  blur or remove any broker name/logo (compliance).
- **Captions**: @planfomo style from the kept takes' word timings, spelled as in the script; key
  words = the VOIX « Appuie … » words and numbers (italic serif, yellow).
- Reuse the repo's renderer code (`scripts/edit_v2.py`: tone-map, crops, caption drawing, Grid and
  Arcade scene renderers) by copying it into a per-reel script (`scripts/edit_<reel>.py`) driven by
  the new cut list — the old script is hard-wired to the first reel's timeline.
- **Encode the picture as the upload master from the start**: in the renderer's ffmpeg call, replace
  the old `-crf 16 -preset medium` with the arguments printed by `upload_master.sh args` (CRF 12,
  slow, 25 Mb/s cap, 2 s GOP, aq-mode 3, BT.709). TikTok, Reels and Shorts all re-compress the upload;
  the richer the file they get, the less they damage it, and our black backgrounds, dot grids and
  neon haze are what their encoders turn into blocks first. The quality has to exist in the render:
  re-encoding an 8 Mb/s file at 20 Mb/s adds nothing (the script refuses to). The sound mix then
  copies this video stream untouched (Real SFX `mix.py` does).

## 4. Sound

Follow `references/da_and_sound.md` and the repo's Sound kit: voice remaster (`voice_master.py`, re-
measured on this shoot), then **`echo_meter.py RAW MASTERED REFERENCE`** before any mix: the master
must not decay slower or carry a louder room tail than the raw (compression + make-up gain lift the
room between words: that is the « echo » the user hears), and its 100–400 Hz must sit within +3 dB of
an accepted voice (exports/v8_arcade_sfx/voice_v8.wav). A chest-worn lav needs preset `lav2` (match EQ
−6 dB at 160 Hz, −3 dB at 100/280 Hz + downward expander). AI de-reverb (UVR, WPE, VoiceFixer) was tried
on two shoots and never helped: the « echo » of these rooms is colour, not a reverb tail. Music after the hook ~15 dB under the voice, SFX from the MONTAGE sound
words (real recordings, Earshot realness on every pick), Real SFX mix + critique until PASS, and the
user's rule: no effect within ~7 dB of the mix while the voice talks (measure it). Freeze the result
in `analysis/<reel>/sound_vN/`.

## 5. Check, then deliver

Before showing anything:
- duration vs target; every script line present once, in order, **each sentence complete**; no
  slate/clap/« garde » audible; `cut_check.py` clean (no dead air at cuts, no clipped endings);
- echo_meter: the voice master no roomier than the raw, 100–400 Hz within +3 dB of the reference;
- every on-screen number equals the doc's fact-check section; no broker name or logo;
- `safe_zone.py boxes` = 0 violations and the overlay sheet looked at;
- sound: critique PASS, SFX-under-voice measurement, −14 LUFS, true peak ≤ −1 dBTP;
- `upload_master.sh check FINAL.mp4` → UPLOAD MASTER OK (1080×1920, 30 fps CFR, H.264 High ≥ 15 Mb/s,
  SDR BT.709, AAC 48 kHz, faststart);
- a final contact sheet + a Gemini review when the quota allows (trust it on voice/music/pacing only).
  For A/B listening, send **one version per request** (absolute ratings): with several versions in one
  file, both Gemini models rated by position (the last one heard won in both orders).

Deliver `exports/<reel>/<reel>_vN.mp4` with `SendUserFile`, plus a short note: what the doc asked
and was done, takes chosen where it was a judgement call, anything not done and why, and the CC BY
credit line for the description. Add the posting reminder, because most quality is lost there: post
this exact file (never a copy passed through WhatsApp / Messenger), on Wi-Fi; Instagram *Settings →
Data usage and media quality → Upload at highest quality* ON (off by default); TikTok *More options →
Allow high-quality uploads*; no text or filter added in the apps; the HD version can take a few
minutes to appear after posting. Offer to upload it into the reel's Drive folder (`create_file` with
the folder as parent and a file reference) — do it when the user says yes. Commit the scripts,
cut list, sound folder and analysis (never media) and push to the session branch.

When the user gives feedback ("SFX too loud", "voice echo", "caption hidden"), fix the cause, re-
measure, bump the version, and write the lesson into `CLAUDE.md` and into this skill so the next reel
starts from it.

## Mistakes the user has already caught (don't repeat them)

| Feedback | Cause | Rule now |
|---|---|---|
| « Delete the echo on my voice » (Levier ESMA v1, after « make it louder ») | lav on the chest: +4–6.6 dB at 100–315 Hz vs the accepted voice; the compressors + post-gain lifted the room tail 6 dB | `lav2` chain (match EQ + expander), checked with `echo_meter.py` |
| « Just after the hook the camera is still on me, too big blank » | hook segment kept 1.2 s after « l'ouvrir » | ~0.6 s after the last word, then a zoom-through into the next scene |
| « Line 5, the plan is strange, I never ended my sentences » | wide DROITE framing (face in a corner) + a clause cut out + jump cut + freeze frame | whole sentences; framed on the eyes; no freeze, no same-framing jump cut |
| « Line 14 to 15, a blank of 1 sec » | out point taken from Whisper's stretched last word | out points from the envelope, `cut_check.py` |
| « Line 18, keep it, the video has no sense without it » | the « ligne coupable » dropped without asking | ask before dropping a line that carries the argument |
| SFX too loud vs the voice (reel 1, v7) | effects at the voice's level | no effect within ~7 dB of the mix while the voice talks (`sfx_vs_voice.py`) |
| Captions under the apps' buttons (reel 1, v2–v8) | captions at y 1470–1830 | safe zones, `safe_zone.py boxes` = 0 |
| « The mic sounds saturated » (Levier ESMA v2) | not the mic (clean recording): a fast compressor (5 / 60 ms) and a fast limiter (2 / 40 ms) distorting each pitch cycle, voice squashed flat | `lav3` chain (gentle 2:1, phase rotator, slow limiter); measure THD on a voice-like tone and the limiter's workload, not only LUFS |
| « Screen separated, face below, animation above » (v3) on lines shot from behind | the layout needs front-facing takes | check each take's angle first; full-screen animation where there is no face (ask) |
