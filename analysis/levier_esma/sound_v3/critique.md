# Critique, round 1

| axis | score | basis |
|---|---|---|
| hook | 9.0 | first sound at 0.98s |
| sync | 9.8 | 36/37 sounds on their frame (peaks, arrivals, or first onsets for clicks) |
| coverage | n/a | not measured (pass --moments) |
| pacing | 8.5 | 5.4 weighted events per 10 s, longest silence 5.6 s |
| variety | 10.0 | 39 source recordings, 37 families in 39 sounds (runs and interface sounds not counted) |
| hierarchy | 10.0 | 16.2 dB between the loud and the quiet sounds |
| headroom | 10.0 | true peak -3.2 dBTP |
| loudness | 8.4 | final -14.0 LUFS is 2.3 dB UNDER the original (-11.7); where the original sounds the film is -2.3 dB: the ducking, the level match or the ceiling took it |
| balance | 7.0 | median event peak -12 dB vs the original around it, big sounds -12 dB (whole-track gap +16 LU) (28 event(s) on speech left to the speech axis) |
| audibility | 6.4 | 13 of 51 sounds sit more than 30 dB under the film's own sound in the mix (median -20 dB, after the ducking) |
| speech | 8.5 | 1 sound(s) in 1 moment(s) are within 3 dB of the voice or above it (0 above) even after ducking |
| low_end | 10.0 | 0 heavy sound(s) on top of existing bass |
| mono | 10.0 | the SFX track loses 0.8 dB when folded to mono (0 = the channels agree, 3 = unrelated, 6+ = parts cancel); 0 of 52 sounds lose more than 6 dB; the film loses 0.0 LU in mono against 0.0 LU for the original (+0.0 added) |

**FIX**: lowest axis 6.4 (every axis must reach 8; ok to show)

Three worst problems, fix only these, re-render, run again:
1. balance: median sound is -12 dB under the original, weakest at 50.95s, 24.25s: raise gain_db there (sheet.py gain --db +N --between A B) and render with --no-match-layer: the layer match keeps the whole layer at the loudness of the sound it replaces and takes back a raise that is made on every cue
2. audibility: 13 sounds (click, coin, whoosh) are 30+ dB under the film's own sound in the mix: they cannot be heard. The ducking took them out: --voice-depth light (or normal), or a higher gain_db on those
3. sync: 'card slam: short impact' at 42.73s arrives -60 ms from the moment

Listen to these 4 moments, on headphones and then once on a phone speaker. This script cannot hear: they are the places where the numbers above are least certain, and none of them says that it sounds good:
  1.    0.98s  'slow zoom: tension build': the first sound of the film: the hook; its attack was moved 350 ms so that it lands on the moment. Listen for: does it land with the picture at once, and is it clearly there under the music or the voice? / does the lead-in still read as part of the sound?
  2.    5.87s  'zoom-through into the sp': 1 sound(s) on top of the voice, -0.5 dB against it; also 'ORDRE REFUSÉ: steel impa' at 5.35s: brought 6 dB down to the perceived level of its role. Listen for: is every word still understood? / a sound brought down that far can get lost: does it still carry its moment?
  3.   42.73s  'card slam: short impact': its arrival sits -60 ms from the moment; the highest peak of the film (-2 dBFS before the master). Listen for: does it feel early or late against the picture? / is it big without hurting on headphones, and does the music under it pump?
  4.   50.95s  '10 coins land (the 500 €': the quietest by perceived loudness among the sounds that are not ticks. Listen for: can it be heard at all?
  (--listen-out FILE.wav cuts them into one file of the film's own sound)

Still to judge by eye on review.png: character fit (each sound suits its picture), cleanliness (no mud in the low end under music/voice, nothing masks speech), taste (designed, not sprayed on).
