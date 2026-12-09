# The script doc — how to read it and turn it into an edit

The team writes one Google Doc per reel (example: `SCRIPT_REEL_LEVIER_ESMA_V2`, fixture in
`evals/edit-plan-from-script-doc/files/script_doc.json`). Its comments in the margin are the real edit brief, so
always read it with `includeComments: true`.

## Anatomy

- **Title + subtitle comment**: format (9:16), **target duration** (e.g. 65–75 s), what changed vs V1.
- **Feuille de tournage**: the actor shoots **by angle**, not in story order: one camera block per
  angle = one file (`FACE.mp4`, `GAUCHE.mp4`, `DROITE.mp4`). Before every take they say
  **« Ligne X, prise Y »** + a hand clap, hold 2 s of silence, play the line, hold 1 s. **« garde »**
  after a take = keep it; no « garde » = the last take. « ligne un-deux » = lines 01+02 in one take.
- **Numbered lines** grouped in sections with target times (HOOK 0:00–0:06, PARTIE 1…). Each line
  has one margin comment, always in this order:
  - 🎬 **PLAN** — angle (FACE / GAUCHE / DROITE) + framing (très serré, serré, large). "(sous IA)"
    = the line is covered by an AI animation: the voice is used, the picture is not.
  - 🎭 **JEU** — acting (for the shoot; also tells you which gesture/moment to cut on).
  - 🗣️ **VOIX** — delivery. **« Appuie X »** = X is a key word → caption accent (italic serif, yellow)
    and the natural place for a hit/zoom. « 0,3 s de silence avant X » = keep that pause in the cut.
  - ✂️ **MONTAGE** — what the editor adds: zooms / punch-ins (with %), on-screen text, word cards,
    images (with treatment), AI animation n°, sounds (« bruit de pièce », « whoosh grave »…),
    « pas de sous-titres sur l'IA », loop ending.
- **« ✂️ LIGNE COUPABLE »**: the line to drop first if the cut runs over the duration limit stated
  in its comment (shoot it anyway).
- **Annexes**: AI-animation prompts (a common base + one prompt per animation n°), a montage recap
  table (time / picture / on-screen text / sound), **3 hooks to test** (only the one in the script
  is filmed unless the folder has extra takes), a fact check (numbers and sources), compliance notes.
- **General comments** not anchored to a line: "how to read", set-up checklist (props, light, mic,
  outfit), why the shoot is out of order.

## From doc to edit plan

1. `docparse.py` → `script.json` (lines with angle / under_ai / montage / voix, shooting blocks,
   prompts, hooks, duration). Check its warnings: a line without an angle, or a shooting sheet that
   does not list every line, is a doc error to raise with the user before cutting.
2. Map each montage note to a concrete edit event with a time once the takes are cut:
   - zoom / punch-in → scale keyframes on that line (punch-in = a cut to a tighter crop, not a ramp);
   - « Texte : … » → overlay text in the DA fonts, inside the safe zone;
   - « carton plein écran X » → word card (DA background, impact sound);
   - « image 1 / image 2 » → the image files from the Drive folder, treatment as written
     (rounded corners, newspaper filter, pan); **blur/remove any broker logo or name**;
   - « animation IA n°k » (+ « suite ») → one animation scene spanning all its lines;
   - every sound word → a cue in the SFX event list (real recordings only, caused by the picture).
3. Under-AI lines get **no captions** (the doc says so: the animation carries the numbers).
4. Duration: sum the kept takes. Above the limit → drop the « ligne coupable » first, then tighten
   pauses (never the silences the VOIX column asks for).
5. Numbers drawn on screen must match the doc's fact-check section (667 €, 50 €, 250 €…).
6. End as the doc asks (dry cut for the loop, on-screen CTA text, no « abonne-toi »).
