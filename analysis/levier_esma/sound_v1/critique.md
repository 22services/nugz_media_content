# Critique, round 1

| axis | score | basis |
|---|---|---|
| hook | 9.0 | first sound at 0.98s |
| sync | 9.7 | 31/32 sounds on their frame (peaks, arrivals, or first onsets for clicks) |
| coverage | n/a | not measured (pass --moments) |
| pacing | 9.0 | 5.0 weighted events per 10 s, longest silence 6.4 s |
| variety | 10.0 | 44 source recordings, 42 families in 45 sounds (runs and interface sounds not counted) |
| hierarchy | 10.0 | 18.5 dB between the loud and the quiet sounds |
| headroom | 10.0 | true peak -2.1 dBTP |
| loudness | 9.3 | final -14.0 LUFS is 1.6 dB UNDER the original (-12.4); where the original sounds the film is -1.5 dB: the ducking, the level match or the ceiling took it |
| balance | 7.0 | median event peak -12 dB vs the original around it, big sounds -11 dB (whole-track gap +11 LU) (21 event(s) on speech left to the speech axis) |
| audibility | 5.6 | 15 of 48 sounds sit more than 30 dB under the film's own sound in the mix (median -15 dB, after the ducking) |
| speech | 10.0 | 0 sound(s) in 0 moment(s) are within 3 dB of the voice or above it (0 above) even after ducking |
| low_end | 7.0 | 2 heavy sound(s) on top of existing bass |
| mono | 10.0 | the SFX track loses 1.4 dB when folded to mono (0 = the channels agree, 3 = unrelated, 6+ = parts cancel); 0 of 49 sounds lose more than 6 dB; the film loses 0.0 LU in mono against 0.0 LU for the original (+0.0 added) |

**FIX**: lowest axis 5.6 (every axis must reach 8; ok to show)

Three worst problems, fix only these, re-render, run again:
1. balance: median sound is -12 dB under the original, weakest at 29.03s, 22.00s: raise gain_db there (sheet.py gain --db +N --between A B) and render with --no-match-layer: the layer match keeps the whole layer at the loudness of the sound it replaces and takes back a raise that is made on every cue
2. audibility: 15 sounds (camera, click, coin) are 30+ dB under the film's own sound in the mix: they cannot be heard. The ducking took them out: --voice-depth light (or normal), or a higher gain_db on those
3. low end: '« MARGE » card: boom grave' at 16.37s piles onto the bass already there (-20 dB); lower it 4 dB, highpass >= 140 Hz (the check measures 30-140 Hz: 90 Hz is not enough), or drop its sub layer

Listen to these 5 moments, on headphones and then once on a phone speaker. This script cannot hear: they are the places where the numbers above are least certain, and none of them says that it sounds good:
  1.    0.98s  'slow zoom: tension build': the first sound of the film: the hook; its attack was moved 350 ms so that it lands on the moment. Listen for: does it land with the picture at once, and is it clearly there under the music or the voice? / does the lead-in still read as part of the sound?
  2.   17.27s  'into the arcade: DA flas': brought 6 dB up to the perceived level of its role. Listen for: a thin recording lifted that far can turn harsh: is it clean?
  3.   42.63s  'card slam: short impact': its arrival sits -60 ms from the moment. Listen for: does it feel early or late against the picture?
  4.   45.50s  'line 13: whoosh grave + ': pitched -5 st (its character changes). Listen for: is it still the same kind of sound?
  5.   59.66s  'the coin tower collapses': the highest peak of the film (-2 dBFS before the master). Listen for: is it big without hurting on headphones, and does the music under it pump?
  (--listen-out FILE.wav cuts them into one file of the film's own sound)

Still to judge by eye on review.png: character fit (each sound suits its picture), cleanliness (no mud in the low end under music/voice, nothing masks speech), taste (designed, not sprayed on).
