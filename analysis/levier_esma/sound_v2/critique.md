# Critique, round 1

| axis | score | basis |
|---|---|---|
| hook | 9.0 | first sound at 0.98s |
| sync | 9.7 | 30/31 sounds on their frame (peaks, arrivals, or first onsets for clicks) |
| coverage | n/a | not measured (pass --moments) |
| pacing | 9.5 | 5.0 weighted events per 10 s, longest silence 5.6 s |
| variety | 10.0 | 44 source recordings, 42 families in 45 sounds (runs and interface sounds not counted) |
| hierarchy | 10.0 | 18.5 dB between the loud and the quiet sounds |
| headroom | 10.0 | true peak -2.2 dBTP |
| loudness | 9.0 | final -14.0 LUFS is 1.8 dB UNDER the original (-12.2); where the original sounds the film is -1.7 dB: the ducking, the level match or the ceiling took it |
| balance | 7.0 | median event peak -12 dB vs the original around it, big sounds -11 dB (whole-track gap +12 LU) (21 event(s) on speech left to the speech axis) |
| audibility | 5.9 | 14 of 48 sounds sit more than 30 dB under the film's own sound in the mix (median -14 dB, after the ducking) |
| speech | 7.0 | 2 sound(s) in 2 moment(s) are within 3 dB of the voice or above it (0 above) even after ducking |
| low_end | 8.5 | 1 heavy sound(s) on top of existing bass |
| mono | 10.0 | the SFX track loses 1.4 dB when folded to mono (0 = the channels agree, 3 = unrelated, 6+ = parts cancel); 0 of 49 sounds lose more than 6 dB; the film loses 0.0 LU in mono against 0.0 LU for the original (+0.0 added) |

**FIX**: lowest axis 5.9 (every axis must reach 8; ok to show)

Three worst problems, fix only these, re-render, run again:
1. balance: median sound is -12 dB under the original, weakest at 29.37s, 22.33s: raise gain_db there (sheet.py gain --db +N --between A B) and render with --no-match-layer: the layer match keeps the whole layer at the loudness of the sound it replaces and takes back a raise that is made on every cue
2. audibility: 14 sounds (camera, click, coin) are 30+ dB under the film's own sound in the mix: they cannot be heard. The ducking took them out: --voice-depth light (or normal), or a higher gain_db on those
3. hierarchy: 'collapse weight: metal' at 56.89s is 13 dB quieter (perceived level) than the other hit sounds: a thin recording, pick a fuller one (search.py --role hit --sheet) or raise it

Masking model (critical bands, 192 ms energy window): 49 sounds
  clear (10 dB and more over the masked threshold) 38, ok (3..10) 5, marginal (0..3) 2, masked (under it) 4
  the least audible (the bed, layers and the texture layer left out):
     0.98s slow zoom: tension builds (s riser      -8.7 dB   at 9500-12000 Hz, under: quiet
     61.83s leverage slider to ×100 (TBZ click      -5.2 dB   at 7700-9500 Hz, under: original
     5.23s riser lands on « ouvrir » (T riser      -1.8 dB   at 4400-5300 Hz, under: cues
     20.59s « 0,20 LOT » block grows     whoosh     -0.6 dB   at 510-630 Hz, under: original
     17.60s into the arcade: whoosh      whoosh     +0.5 dB   at 0-100 Hz, under: cues
  A textbook model of tones and noise on transients: it orders the places, it does not hear. Check the first ones by ear (listen_page.py).

Listen to these 5 moments, on headphones and then once on a phone speaker. This script cannot hear: they are the places where the numbers above are least certain, and none of them says that it sounds good:
  1.    0.98s  'slow zoom: tension build': the masking model puts it 9 dB under the threshold set by quiet; the first sound of the film: the hook. Listen for: can you hear it at all? / does it land with the picture at once, and is it clearly there under the music or the voice?
  2.    5.87s  'cut to image 1 + beat dr': 1 sound(s) on top of the voice, -0.2 dB against it; also '' at 5.73s: the busiest two seconds (5 sounds). Listen for: is every word still understood? / is every sound still distinct, or does it turn to mud?
  3.   17.60s  'into the arcade: DA flas': brought 6 dB up to the perceived level of its role; 1 sound(s) on top of the voice, -2.1 dB against it. Listen for: a thin recording lifted that far can turn harsh: is it clean? / is every word still understood?
  4.   42.73s  'card slam: short impact': its arrival sits -60 ms from the moment; also 'line 13: whoosh grave + ' at 44.17s: pitched -5 st (its character changes). Listen for: does it feel early or late against the picture? / is it still the same kind of sound?
  5.   56.93s  'the coin tower collapses': the highest peak of the film (-2 dBFS before the master). Listen for: is it big without hurting on headphones, and does the music under it pump?
  (--listen-out FILE.wav cuts them into one file of the film's own sound)

Still to judge by eye on review.png: character fit (each sound suits its picture), cleanliness (no mud in the low end under music/voice, nothing masks speech), taste (designed, not sprayed on).
