# Critique, round 1

| axis | score | basis |
|---|---|---|
| hook | 9.0 | the original audio carries the first 2 s (-16 dB mean); first added sound at 4.30s |
| sync | 9.4 | 15/16 sounds on their frame (peaks, arrivals, or first onsets for clicks) |
| coverage | n/a | 31 cues for 31 declared events (the list is the reference; runs and clusters are thinned on purpose) |
| pacing | 9.0 | 5.1 weighted events per 10 s, longest silence 4.3 s |
| variety | 10.0 | 26 source recordings, 26 families in 26 sounds (runs and interface sounds not counted) |
| hierarchy | 10.0 | 18.3 dB between the loud and the quiet sounds |
| headroom | 10.0 | true peak -1.5 dBTP |
| loudness | 10.0 | final -14.1 LUFS (the author's own balance is kept) |
| balance | 10.0 | median event peak -8 dB vs the original around it, big sounds -6 dB (whole-track gap +11 LU) (9 event(s) on speech left to the speech axis) |
| audibility | 9.5 | 1 of 30 sounds sit more than 30 dB under the film's own sound in the mix (median -15 dB, after the ducking) |
| speech | 10.0 | 0 sound(s) in 0 moment(s) are within 3 dB of the voice or above it (0 above) even after ducking |
| low_end | 8.5 | 1 heavy sound(s) on top of existing bass |
| mono | 10.0 | the SFX track loses 0.6 dB when folded to mono (0 = the channels agree, 3 = unrelated, 6+ = parts cancel); 0 of 31 sounds lose more than 6 dB; the film loses 0.0 LU in mono against 0.0 LU for the original (+0.0 added) |

**PASS**: lowest axis 8.5 (every axis must reach 8; a new film needs at least 3 rounds)

Nothing blocks showing it. If there is time, the cheapest polish:
1. low end: 'hit x1.10' at 13.77s piles onto the bass already there (-24 dB); lower it 8 dB, highpass >= 140 Hz (the check measures 30-140 Hz: 90 Hz is not enough), or drop its sub layer
2. sync: 'coin x0.80' at 29.97s peaks -25 ms from the moment

Listen to these 5 moments, on headphones and then once on a phone speaker. This script cannot hear: they are the places where the numbers above are least certain, and none of them says that it sounds good:
  1.    4.30s  'riser x0.50': the first sound of the film: the hook; also '' at 4.80s: the busiest two seconds (4 sounds). Listen for: does it land with the picture at once, and is it clearly there under the music or the voice? / is every sound still distinct, or does it turn to mud?
  2.   19.97s  'coin x0.80': brought 6 dB down to the perceived level of its role. Listen for: a sound brought down that far can get lost: does it still carry its moment?
  3.   21.65s  'coin x0.60': the quietest by perceived loudness among the sounds that are not ticks. Listen for: can it be heard at all?
  4.   29.97s  'coin x0.80': its peak sits -25 ms from the moment; the highest peak of the film (-3 dBFS before the master). Listen for: does it feel early or late against the picture? / is it big without hurting on headphones, and does the music under it pump?
  5.   36.37s  'cash register (TRADE OUV': retuned +0.97 st to the note C7 of the score under it. Listen for: does it sit in the key of the music, or does it clash?
  (--listen-out FILE.wav cuts them into one file of the film's own sound)

Still to judge by eye on review.png: character fit (each sound suits its picture), cleanliness (no mud in the low end under music/voice, nothing masks speech), taste (designed, not sprayed on).
