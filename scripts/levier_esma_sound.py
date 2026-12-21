#!/usr/bin/env python3
"""Sound of the reel « Levier ESMA ×30 vs ×400 »: stems + frozen cue sheet for Real SFX.

  python3 -I scripts/levier_esma_sound.py analysis/levier_esma/sound_v1 <work_dir>

Reads exports/levier_esma/timeline.json (the edit's own word times) and the remastered voice $VOICE_WAV
(v2: exports/levier_esma/voice_lav2.wav = voice_raw.wav through `voice_master.py chain --preset lav2 --gain 26
--post-gain 7`, the de-echoed chain; v1 used voice_lav.wav, preset lav, post-gain 6). Writes into <work_dir>:
  voice.wav  the remastered voice on the reel timeline (speech stem)
  music.wav  Mixkit « C.B.P.D » (96 BPM): its drop (13.23 s) on the hook's last cut, ~16 dB under the voice,
             ducked, arcade sections shelved (v6 lesson), dips under the word cards, dry end (« fin sèche »)
and into the sound folder: cue_sheet.json (${SFX_LIBRARY} paths, placed by Real SFX mix.py) and
library_manifest.jsonl (source, licence and author of every file the sheet uses).

Every pick was checked with `earshot realness` (no "likely code-synthesized" file); the user's own TBZ pack
(Drive VIDEOS_BRUT) is copied into $SFX_LIBRARY/user_tbz/ (the originals stay read-only). The error sound the
doc asks for (« fonds insuffisants », tunnel reverb) is NEGATIVE.wav (CC0, a real recording, p_real 0.98) run
through a tunnel of early reflections + a long tail, built here with ffmpeg so it is reproducible.
"""
import json, os, shutil, subprocess, sys, wave
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SOUND, WORK = sys.argv[1], sys.argv[2]
LIB = os.environ.get("SFX_LIBRARY", os.path.expanduser("~/sfx_library"))
SR = 48000
os.makedirs(SOUND, exist_ok=True); os.makedirs(WORK, exist_ok=True)
TL = json.load(open(os.path.join(ROOT, os.environ.get("TIMELINE", "exports/levier_esma/timeline.json"))))
STAGE = any(it["scene"] == "stage1" for it in TL["items"])           # v3 picture (scripts/edit_levier_esma_v3.py)
TOTAL = TL["total_s"]; N = int(round(TOTAL * SR))
ITEM = {it["seg"]: it for it in TL["items"] if "seg" in it}

def run(cmd): subprocess.run(cmd, check=True)
def decode(path, ch=1):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    return x.reshape(-1, ch) if ch > 1 else x
def write(path, x):
    x = np.atleast_2d(x.T).T if x.ndim == 1 else x
    with wave.open(path, "w") as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(3); w.setframerate(SR)
        v = (np.clip(x, -1, 1) * (2 ** 23 - 1)).astype("<i4")
        w.writeframes(np.frombuffer(v.tobytes(), np.uint8).reshape(-1, 4)[:, :3].tobytes())
def wt(seg, tok, nth=0):
    hits = [w[0] for w in ITEM[seg]["words"] if w[2] == tok] or [w[0] for w in ITEM[seg]["words"] if w[2].startswith(tok)]
    return hits[nth]

# ---------------------------------------------------------------- library: user pack + the tunnel error
TBZ_SRC = os.path.join(ROOT, "original/SCRIPT_LEVIER_ESMA/sfx_user")
os.makedirs(os.path.join(LIB, "user_tbz"), exist_ok=True)
for f in os.listdir(TBZ_SRC):
    if f.startswith("TBZ_") and not os.path.exists(os.path.join(LIB, "user_tbz", f)):
        shutil.copyfile(os.path.join(TBZ_SRC, f), os.path.join(LIB, "user_tbz", f))
NEG = os.path.join(LIB, "openverse/error/ov_negative_wav_a699a910.mp3")
TUNNEL = os.path.join(LIB, "derived/error_tunnel.wav"); os.makedirs(os.path.dirname(TUNNEL), exist_ok=True)
if not os.path.exists(TUNNEL):
    run(["ffmpeg", "-v", "error", "-y", "-i", NEG, "-filter_complex",
         "[0:a]aformat=sample_rates=48000:channel_layouts=mono,apad=pad_dur=2.6,asplit[d][w];"
         "[w]highpass=f=250,lowpass=f=3800,"
         "aecho=0.9:0.9:41|83|127|181|251|337|443:0.55|0.5|0.45|0.4|0.34|0.28|0.22,"
         "aecho=0.9:0.8:571|797|1093|1451:0.32|0.24|0.17|0.11[wt];"
         "[d][wt]amix=inputs=2:weights=1 0.85:normalize=0,afade=t=out:st=2.9:d=0.7", "-ar", "48000", TUNNEL])

# heavy hits that land on the voice: steep 8-pole highpass copies (the voice's own 100-140 Hz is the "bass already
# there"; a 2-pole cue highpass leaves the sub under it = mud; phones play nothing under ~150 Hz anyway)
HP_SRC = {"boom_hp.wav": ("openverse/hit/ov_boom_impact_2_4c99d7d3.mp3", 130),          # the reel-1 « LA MARGE » boom
          "stamp_hp.wav": ("openverse/hit/ov_stamp_bb6f404c.mp3", 170),
          "swell1_hp.wav": ("openverse/whoosh/ov_tyrael_sword_swoosh_01_wav_68fac2a9.mp3", 180),
          "swell4_hp.wav": ("openverse/whoosh/ov_tyrael_sword_swoosh_04_wav_86175cb7.mp3", 180)}
for name, (src, fc) in HP_SRC.items():
    dst = os.path.join(LIB, "derived", name)
    if not os.path.exists(dst):
        run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(LIB, src), "-af", ",".join([f"highpass=f={fc}:poles=2"] * 4),
             "-ar", "48000", dst])

# ---------------------------------------------------------------- stems
voice = decode(os.environ.get("VOICE_WAV", os.path.join(ROOT, "exports/levier_esma/voice_lav2.wav")))[:N]
voice = np.pad(voice, (0, N - len(voice)))
write(os.path.join(WORK, "voice.wav"), voice)

MUSIC = os.path.join(LIB, "mixkit/music_cbpd_400.mp3")
mus = decode(MUSIC, 2)
DROP_SONG, DROP_REEL = 13.23, ITEM["A03"]["t0"]                    # the beat's first kick on the cut out of the hook
off = int(round((DROP_SONG - DROP_REEL) * SR)); i0 = int(round((DROP_REEL - 0.02) * SR))
music = np.zeros((N, 2), np.float32); seg = mus[off + i0: off + N]
music[i0:i0 + len(seg)] = seg[: N - i0]
fi = int(0.03 * SR); music[i0:i0 + fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(0.012 * SR); music[N - fo:] *= np.linspace(1, 0, fo)[:, None]      # « fin sèche »: the loop restarts on the hook
# speech envelope -> ducking (fast attack, slow release, 150 ms look-ahead), as audio_v3.py
hop = 480; e = np.sqrt((voice[: N // hop * hop].reshape(-1, hop) ** 2).mean(1))
act = (20 * np.log10(e + 1e-9) > -38).astype(np.float32)
g = np.zeros_like(act); a_up, a_dn = 1 - np.exp(-1 / 3), 1 - np.exp(-1 / 30)
for k in range(1, len(act)): g[k] = g[k - 1] + (a_up if act[k] > g[k - 1] else a_dn) * (act[k] - g[k - 1])
g = np.concatenate([g[15:], np.repeat(g[-1:], 15)])
duck = np.repeat(1 - 0.45 * g, hop); duck = np.pad(duck, (0, N - len(duck)), constant_values=duck[-1])
dip = np.ones(N, np.float32)
def dip_at(t1, t2, depth, r=0.05):
    k1, k2, rr = int(t1 * SR), int(t2 * SR), int(r * SR)
    dip[k1:k2] = np.minimum(dip[k1:k2], depth)
    dip[k1 - rr:k1] = np.minimum(dip[k1 - rr:k1], np.linspace(1, depth, rr)); dip[k2:k2 + rr] = np.minimum(dip[k2:k2 + rr], np.linspace(depth, 1, rr))
dip_at(ITEM["A05c"]["t0"] - 0.25, ITEM["A06"]["t0"] - 0.05, 0.15)   # « MARGE »: the boom lands in near-silence
card = next(it for it in TL["items"] if it["scene"] == "card_change")
dip_at(card["t0"] - 0.03, card["t0"] + 0.45, 0.12)                    # « SEULE LA MARGE CHANGE » slam
mask = np.repeat(act, hop)[:N] > 0; v_rms = np.sqrt(np.mean(voice[: len(mask)][mask] ** 2))
m_rms = np.sqrt(np.mean(music[i0:] ** 2)) + 1e-9
music *= ((v_rms / m_rms) * 10 ** (-16 / 20) * duck * dip)[:, None]
# arcade sections: the beat's synth lead and hats were heard as "synthesized coins" on the first reel (v6):
# -3 dB and a -5 dB shelf at 5 kHz there, so the real coins read
mpath = os.path.join(WORK, "music_dry.wav"); write(mpath, music)
spath = os.path.join(WORK, "music_shelf.wav"); run(["ffmpeg", "-v", "error", "-y", "-i", mpath, "-af", "highshelf=f=5000:g=-5", spath])
shelved = decode(spath, 2)[:N]
win = np.zeros(N, np.float32); rr = int(0.35 * SR)
for a, b in ((ITEM["A06"]["t0"], ITEM["A12a"]["t0"]), (ITEM["A14"]["t0"], ITEM["A16"]["t0"])):
    ka, kb = int(a * SR), int(b * SR); win[ka:kb] = 1
    win[ka - rr:ka] = np.maximum(win[ka - rr:ka], np.linspace(0, 1, rr)); win[kb:kb + rr] = np.maximum(win[kb:kb + rr], np.linspace(1, 0, rr))
music = music * (1 - win)[:, None] + shelved * 10 ** (-3 / 20) * win[:, None]
write(os.path.join(WORK, "music.wav"), music)

# ---------------------------------------------------------------- cue sheet
T = lambda seg: ITEM[seg]["t0"]
F = {  # short name -> library path (relative to $SFX_LIBRARY); every one passed `earshot realness`
 "riser_tbz": "user_tbz/TBZ_Riser04_Steel_Ascent.wav", "whoosh_tbz": "user_tbz/TBZ_Whoosh16_Brief_Sweep.wav",
 "steel_tbz": "user_tbz/TBZ_Impact14_Steel_Edge.mp3", "flash_tbz": "user_tbz/TBZ_Camera07_Flash_Pop.mp3",
 "tap_tbz": "user_tbz/TBZ_FX04_Cursor_Tap.mp3", "error": "derived/error_tunnel.wav",
 "swipe": "openverse/whoosh/ov_swipe_whoosh_b7ae7822.mp3", "swing": "openverse/whoosh/ov_fast_swing_air_woosh_e60ae405.mp3",
 "swish": "openverse/whoosh/ov_swish_4_176d7ceb.mp3", "double": "openverse/whoosh/ov_classic_double_swwosh_wav_5b7b3afa.mp3",
 "boom": "openverse/hit/ov_deep_cinematic_impact_4eefa3d1.mp3", "stamp": "openverse/hit/ov_stamp_bb6f404c.mp3",
 "thunder": "openverse/hit/ov_metal_thunder_impact_1_8lrs_mltprcssg_wa_86fd9b8c.mp3",
 "insert": "openverse/coin/ov_insertcoin_wav_e71db078.mp3", "coin1": "openverse/coin/ov_coin_dropped_ef74b76b.mp3",
 "coins_small": "openverse/coin/ov_coins_small_sound_65fd49e7.mp3", "coin_fall": "openverse/coin/ov_coin_fall_2_wav_136108a6.mp3",
 "coins_drop": "openverse/coin/ov_coins_dropping_aef19648.mp3", "register": "openverse/coin/ov_cash_register_deafdf72.mp3",
 "tick": "openverse/tick/ov_mab_clock_tick_1_20080713_wav_934a047b.mp3", "button": "openverse/click/ov_arcade_button_1_click_sound_mp3_3c42f95c.mp3",
 "siren": "openverse/alarm/ov_siren_ogg_f22f815d.mp3",
 "boom_hp": "derived/boom_hp.wav", "stamp_hp": "derived/stamp_hp.wav",
 "swell1_hp": "derived/swell1_hp.wav", "swell4_hp": "derived/swell4_hp.wav",
 "tension": "openverse/riser/ov_risers_horror_whooshes_tension_builder_1_4cb9dc5a.mp3",
 "bamboo": "openverse/whoosh/ov_fast_whoosh_bamboo_swoosh_through_air_ve_d6290f9e.mp3", "wh1": "openverse/whoosh/ov_whoosh_1_34ba7605.mp3",
 "wh26": "openverse/whoosh/ov_whoosh_wav_26ab3948.mp3", "wh39": "openverse/whoosh/ov_whoosh_wav_39fe0057.mp3",
 "vs1": "openverse/whoosh/ov_vs_short_whoosh_1_mp3_0984181c.mp3", "vs5": "openverse/whoosh/ov_vs_short_whoosh_5_mp3_41d9ff29.mp3",
 "swish03": "openverse/whoosh/ov_whoosh_swish_03_wav_3d0e8e5f.mp3",
 "swell1": "openverse/whoosh/ov_tyrael_sword_swoosh_01_wav_68fac2a9.mp3", "swell4": "openverse/whoosh/ov_tyrael_sword_swoosh_04_wav_86175cb7.mp3",
 "flash": "openverse/pop/ov_camera_flash_96ec0d2a.mp3", "stick": "openverse/click/ov_xbox_360_analogue_stick_click_3e0739ac.mp3",
 "btn": "openverse/click/ov_button_click_641e51ef.mp3", "wind": "openverse/whoosh/ov_wind_swish_swoosh_cf4b9e19.mp3",
 "air": "openverse/whoosh/ov_swosh_swoosh_whoosh_air_sound_free_high__f1dc6045.mp3", "swish02": "openverse/whoosh/ov_whoosh_swish_02_wav_e7225cc4.mp3",
 "collect": "openverse/coin/ov_money_collect_3_c2d17bd0.mp3", "floor": "openverse/coin/ov_coin_falling_on_floor_wav_6e85e52c.mp3",
 "crown": "openverse/coin/ov_half_crown_coin_fall_04d7177b.mp3", "cboom": "openverse/hit/ov_cinematic_boom_130730_06_wav_83623c61.mp3",
 "tvclick": "openverse/glitch/ov_tv_click_on_or_off_flac_6d9ea51f.mp3",
 "metal": "openverse/hit/ov_horror_thriller_metallic_impact_1_mp3_7beec084.mp3", "flash2": "openverse/pop/ov_camera_flash_lift_d_wav_932c176e.mp3", "tick2": "openverse/tick/ov_clock_tick_tik_tak_815ccec4.mp3",
}
for k, p in F.items():
    if not os.path.exists(os.path.join(LIB, p)):
        alt = [q for q in os.listdir(os.path.join(LIB, os.path.dirname(p))) if q.startswith(os.path.basename(p)[:30])]
        F[k] = os.path.join(os.path.dirname(p), alt[0]) if alt else None    # only an error if a cue uses it (below)

t_ouv = wt("A01", "ouvrir"); t_ban = t_ouv + 0.12                    # v2: banner 0.12 s after « ouvrir » (edit)
# anim n°5 inset (edit's INSET_MAP): clip time 0 at A17, 1.5 on « maîtrise », 1.9 at « levier »+0.3, 2.65 at « fond »-0.05;
# the clip shows ×100 from 0.9 and ×5 from 2.6
i17 = ITEM["A17"]; t_ma, t_le, t_fo = wt("A17", "maitrise"), wt("A17", "levier") + 0.3, wt("A17", "fond") - 0.05
t_x100 = i17["t0"] + 0.9 / 1.5 * (t_ma - i17["t0"]); t_x5 = t_le + (2.6 - 1.9) / (2.65 - 1.9) * (t_fo - t_le)
# v1 times that were hard-coded on the picture (arcade clips) -> now relative to their item, whose start moved in v2
R = lambda seg, dt: T(seg) + dt
C = [  # (t, label, file, role, gain_db, extra)
 # hook: slow zoom under tension, dead stop on « ouvrir », the platform error in a tunnel
 (t_ouv - 4.25, "slow zoom: tension builds (stretched x2)", "tension", "riser", -3, dict(anchor="start", fit_dur=6.6, max_dur=4.35, fade_out=0.12)),
 (t_ouv, "riser lands on « ouvrir » (TBZ)", "riser_tbz", "riser", -8, dict(anchor="peak", fade_in=0.6)),
 (t_ouv, "punch-in 120 % (TBZ flash pop)", "flash_tbz", "camera", -8, dict(anchor="arrive")),
 (t_ban, "ORDRE REFUSÉ: platform error, tunnel", "error", "error", 0, dict(anchor="arrive")),
 (t_ban, "ORDRE REFUSÉ: steel impact (TBZ)", "steel_tbz", "hit", -5, dict(anchor="arrive", highpass=140)),
 (T("A03"), "cut to image 1 + beat drop (TBZ whoosh)", "whoosh_tbz", "whoosh", -5, dict(anchor="peak")),
 (T("A04"), "image 2 slides in", "bamboo", "whoosh", -3, dict(anchor="peak")),
 (T("A05"), "image -> face", "wh1", "whoosh", -5, dict(anchor="peak")),
 (T("A05c") - 0.02, "into « MARGE »: reverse swell", "swell1_hp", "whoosh", -5, dict(anchor="peak", fit_dur=0.55)),
 (T("A05c"), "« MARGE » card: boom grave", "boom_hp", "hit", -3, dict(anchor="arrive")),
 # arcade 1 (animation IA n°1-3)
 (T("A06"), "into the arcade: DA flash", "flash2", "camera", -14, dict(anchor="arrive")),
 (T("A06"), "into the arcade: whoosh", "vs1", "whoosh", -11, dict(anchor="peak")),
 (wt("A06", "500"), "500 € on the account: coin in the slot", "insert", "coin", 4, dict(anchor="arrive")),
 (wt("A07", "0"), "« 0,20 LOT » block grows", "swipe", "whoosh", -5, dict(anchor="peak", pitch=2)),
 (R("A07", 2.50), "a coin lands on the tower", "coins_small", "coin", -1, dict(anchor="arrive")),
 (wt("A08", "10"), "red STOP line: small click (TBZ tap)", "tap_tbz", "click", 0, {}),
 (T("A09"), "cut to the ×30 case", "wh26", "whoosh", -7, dict(anchor="peak")),
 (R("A09", 0.42), "coin drops into the slot", "coin1", "coin", -6, dict(anchor="arrive")),
 (R("A09", 3.00), "coins rejected out of the slot", "coin_fall", "coin", 1, dict(anchor="arrive")),
 (R("A09", 3.72), "coins spill on the floor", "floor", "coin", -5, dict(anchor="arrive", max_dur=1.4, fade_out=0.4)),
 (wt("A09", "refus"), "REFUSÉ: the same error as the hook", "error", "error", -4, dict(anchor="arrive", same_source=True)),
 (wt("A09", "refus"), "REFUSÉ: steel impact (TBZ)", "steel_tbz", "hit", -8, dict(anchor="arrive", highpass=140, same_source=True)),
 (T("A10"), "cut to the ×400 case", "vs5", "whoosh", -6, dict(anchor="peak")),
 (R("A10", 1.23), "a coin drops in the green case", "collect", "coin", -8, dict(anchor="arrive")),
 (wt("A10", "50") + 0.45, "VALIDÉ: cash register", "register", "coin", 0, dict(anchor="arrive")),
 (T("A11"), "cut to the two screens", "swish03", "whoosh", -7, dict(anchor="peak")),
 (wt("A11", "mouvement"), "tic 1: même mouvement", "tick", "click", 0, {}),
 (wt("A11", "gain"), "tic 2: même gain", "tick", "click", 0, dict(same_source=True)),
 (wt("A11", "perte"), "tic 3: même perte", "tick", "click", 0, dict(pitch=-2, same_source=True)),
 (T("A12a"), "out of the arcade", "double", "whoosh", -8, dict(anchor="peak", pitch=-1)),
 # line 12 card, line 13
 (card["t0"] - 0.02, "into « SEULE LA MARGE CHANGE »: swell", "swell4_hp", "whoosh", -6, dict(anchor="peak")),
 (card["t0"], "card slam: short impact", "stamp_hp", "hit", -4, dict(anchor="arrive")),
 (T("A13"), "line 13: whoosh grave + light goes down (TBZ)", "whoosh_tbz", "whoosh", -5, dict(anchor="peak", pitch=-5, lowpass=2600)),
 # arcade 4 (animation IA n°4)
 (T("A14"), "into the arcade: whoosh", "wind", "whoosh", -6, dict(anchor="peak")),
 (R("A14", 0.27), "green burst in the case", "flash", "camera", -12, dict(anchor="arrive")),
 (R("A14", 3.05), "the giant tower appears", "thunder", "hit", -7, dict(anchor="arrive", highpass=180)),
 (wt("A14", "250"), "MARGE 250 € lights up", "button", "click", -2, {}),
 (T("A15a"), "cut to the screens", "wh39", "whoosh", -7, dict(anchor="peak")),
 (wt("A15a", "0") + 0.06, "the red candle drops", "swing", "whoosh", -4, dict(anchor="peak", pitch=-4)),
 (R("A15b", 1.42), "the coin tower collapses", "crown", "coin", 1, dict(anchor="arrive")),
 (R("A15b", 1.46), "the coin tower collapses (layer)", "coins_drop", "coin", 8, dict(anchor="arrive")),
 (R("A15b", 1.42), "collapse weight: metal", "metal", "hit", -10, dict(anchor="arrive", max_dur=1.6, fade_out=0.5)),
 (R("A15b", 1.75), "alarm: the red beacon", "siren", "foley", -8, dict(anchor="arrive", max_dur=0.9, fade_out=0.3)),
 (T("A16"), "out of the arcade", "swish02", "whoosh", -8, dict(anchor="peak")),
 (T("A17"), "inset slides in", "swish", "whoosh", -7, dict(anchor="peak")),
 (t_x100, "leverage slider to ×100 (TBZ tap)", "tap_tbz", "click", 0, {}),
 (t_x5, "line 18: leverage slider back down to ×5 (doc: « Clic. »)", "stick", "click", 0, {}),
 (T("A19a"), "cut to the question", "air", "whoosh", -8, dict(anchor="peak")),
 (wt("A19c", "dis") - 0.05, "CTA banner + 👇", "btn", "click", -3, {}),
]
if STAGE:   # v3: the « Stage » animations (coded) and the split screens; every cue is caused by an event drawn there
    TM = lambda seg, tok, nth=0, d=0.0: wt(seg, tok, nth) + d
    C = [c for c in C if c[0] < T("A03") - 0.01] + [
     (T("A03"), "zoom-through into the split screen + beat drop (TBZ whoosh)", "whoosh_tbz", "whoosh", -7, dict(anchor="peak")),
     (TM("A03", "30"), "« ×30 » pops in the panel (TBZ tap)", "tap_tbz", "click", -6, {}),
     (T("A04"), "image 2 slides into the card", "bamboo", "whoosh", -3, dict(anchor="peak")),
     (TM("A04", "400"), "« ×400 » pops, red (switch click)", "tvclick", "click", -6, {}),
     (T("A05"), "split -> face", "wh1", "whoosh", -5, dict(anchor="peak")),
     (T("A05c") - 0.02, "into « MARGE »: reverse swell", "swell1_hp", "whoosh", -5, dict(anchor="peak", fit_dur=0.55)),
     (T("A05c"), "« MARGE » card: boom grave", "boom_hp", "hit", -3, dict(anchor="arrive")),
     (T("A06"), "into the stage: DA flash", "flash2", "camera", -14, dict(anchor="arrive")),
     (T("A06"), "into the stage: whoosh", "vs1", "whoosh", -11, dict(anchor="peak")),
     (TM("A06", "500"), "5 coins drop onto the stage", "coins_small", "coin", 0, dict(anchor="arrive")),
     (TM("A07", "0"), "« 0,20 LOT » block appears", "swipe", "whoosh", -6, dict(anchor="peak", pitch=2)),
     (TM("A07", "20", 1), "the block grows to 20 000 €", "swish", "whoosh", -9, dict(anchor="peak")),
     (T("A08"), "coins and block leave, the chart draws", "air", "whoosh", -10, dict(anchor="peak")),
     (TM("A08", "stop"), "red STOP line appears (TBZ tap)", "tap_tbz", "click", -2, dict(same_source=True)),
     (T("A09"), "COMPTE block rises", "wh26", "whoosh", -7, dict(anchor="peak")),
     (TM("A09", "667"), "MARGE block rises above the account", "wh39", "whoosh", -8, dict(anchor="peak")),
     (TM("A09", "refus"), "❌ REFUSÉ: the same error as the hook", "error", "error", -4, dict(anchor="arrive", same_source=True)),
     (TM("A09", "refus"), "❌ REFUSÉ: steel impact (TBZ)", "steel_tbz", "hit", -8, dict(anchor="arrive", highpass=140, same_source=True)),
     (T("A10"), "LEVIER ×400 replaces ×30", "vs5", "whoosh", -6, dict(anchor="peak")),
     (TM("A10", "50"), "the margin block shrinks to 50 €", "swish02", "whoosh", -8, dict(anchor="peak", pitch=3)),
     (TM("A10", "suffisent"), "✅ ordre accepté (click)", "btn", "click", -2, {}),
     (T("A11"), "the two charts appear", "swish03", "whoosh", -7, dict(anchor="peak")),
     (TM("A11", "mouvement"), "tic 1: même mouvement (both lines start)", "tick", "click", 0, {}),
     (TM("A11", "gain"), "tic 2: même gain", "tick", "click", 0, dict(same_source=True)),
     (TM("A11", "perte"), "tic 3: même perte (lines turn red)", "tick", "click", 0, dict(pitch=-2, same_source=True)),
     (T("A12a"), "stage -> face", "double", "whoosh", -8, dict(anchor="peak", pitch=-1)),
     (card["t0"] - 0.02, "into « SEULE LA MARGE CHANGE »: swell", "swell4_hp", "whoosh", -6, dict(anchor="peak")),
     (card["t0"], "card slam: short impact", "stamp_hp", "hit", -4, dict(anchor="arrive")),
     (T("A13"), "line 13: whoosh grave + light goes down (TBZ)", "whoosh_tbz", "whoosh", -9, dict(anchor="peak", pitch=-5, lowpass=2600)),
     (T("A14"), "into the stage: whoosh", "wind", "whoosh", -6, dict(anchor="peak")),
     (T("A14") + 0.2, "×400 badge pops (flash pop)", "flash", "camera", -10, {}),
     (TM("A14", "500"), "the 500 € coins appear", "collect", "coin", -6, {}),
     (TM("A14", "lot"), "the 1-lot block towers over the 0,20 lot", "thunder", "hit", -7, dict(anchor="arrive", highpass=180)),
     (TM("A14", "pour"), "10 coins land (the 500 €)", "coins_small", "coin", -2, dict(anchor="arrive", same_source=True)),
     (TM("A14", "250"), "MARGE 250 €: bracket on 5 coins", "button", "click", -2, {}),
     (T("A15a"), "LE MARCHÉ BOUGE: the coins slide left", "wh39", "whoosh", -7, dict(anchor="peak", same_source=True)),
     (TM("A15a", "0", 0, 0.06), "the red chart line drops", "swing", "whoosh", -4, dict(anchor="peak", pitch=-4)),
     (TM("A15b", "perds", 0, 0.1), "5 coins fall off the stack", "crown", "coin", 1, dict(anchor="arrive")),
     (TM("A15b", "perds", 0, 0.14), "5 coins fall (layer)", "coins_drop", "coin", 6, dict(anchor="arrive")),
     (TM("A15b", "perds"), "−250 €: red burst (metal weight)", "metal", "hit", -10, dict(anchor="arrive", max_dur=1.6, fade_out=0.5)),
     (TM("A15b", "moitie", 0, 0.25), "« −50 % » badge stamps in", "stamp_hp", "hit", -8, dict(anchor="arrive", same_source=True)),
     (T("A16"), "stage -> face", "swish02", "whoosh", -8, dict(anchor="peak", same_source=True)),
     (T("A17"), "split screen: the slider panel arrives", "swish", "whoosh", -7, dict(anchor="peak", same_source=True)),
     (TM("A17", "maitrise"), "the slider runs up to ×100 (TBZ tap)", "tap_tbz", "click", 0, dict(same_source=True)),
     (TM("A17", "fond", 0, -0.3), "line 18: back down to ×5 (doc: « Clic. »)", "stick", "click", 0, {}),
     (T("A19a"), "cut to the question", "air", "whoosh", -8, dict(anchor="peak", same_source=True)),
     (wt("A19c", "dis") - 0.05, "CTA banner + 👇", "btn", "click", -3, dict(same_source=True)),
    ]
missing = sorted({k for _, _, k, *_ in C if F[k] is None})
if missing: sys.exit(f"missing library files for: {missing}")
cues = []
for t, label, k, role, gdb, extra in C:
    c = {"t": round(t, 3), "label": label, "file": "${SFX_LIBRARY}/" + F[k], "role": role, "gain_db": gdb}
    c.update(extra); cues.append(c)
sheet = {"video": "${PICTURE}", "keep_audio": "yes", "base_audio": ["${WORK}/voice.wav", "${WORK}/music.wav"], "cues": cues}
json.dump(sheet, open(os.path.join(SOUND, "cue_sheet.json"), "w"), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- manifest (licences, authors)
ov, known = {}, {}
if os.path.exists(os.path.join(LIB, "openverse/openverse_manifest.jsonl")):     # absent after a restore: the
    for line in open(os.path.join(LIB, "openverse/openverse_manifest.jsonl")):     # frozen manifests cover every file
        m = json.loads(line); ov[m["id"][:8]] = m
for v in sorted(os.listdir(os.path.join(ROOT, "analysis"))) + ["levier_esma/sound_v1", "levier_esma/sound_v2"]:   # already credited
    mf = os.path.join(ROOT, "analysis", v, "library_manifest.jsonl")
    if v.split("/")[-1].startswith("sound_v") and os.path.exists(mf) and os.path.abspath(os.path.dirname(mf)) != os.path.abspath(SOUND):
        for line in open(mf): m = json.loads(line); known[m["path"]] = m
man = []
for p in sorted({F[c[2]] for c in C}):                               # only the files the sheet uses
    if p.startswith("openverse/"):
        if p in known: man.append(known[p]); continue
        m = ov[os.path.splitext(p)[0][-8:]]
        man.append(dict(path=p, url=m["url"], license=m["license"], license_version=m.get("license_version"),
                        title=m["title"], creator=m["creator"], landing=m["landing"]))
    elif p.startswith("user_tbz/"):
        man.append(dict(path=p, source="user pack, Drive folder VIDEOS_BRUT (original/SCRIPT_LEVIER_ESMA/sfx_user)", license="user-provided"))
    else:
        src_ = {"derived/error_tunnel.wav": "openverse/error/ov_negative_wav_a699a910.mp3",
                **{"derived/" + k: v[0] for k, v in HP_SRC.items()}}[p]
        man.append(dict(path=p, derived_from=src_, how="scripts/levier_esma_sound.py (ffmpeg)"))
        if src_ in known: man.append(known[src_])
        else:
            m = ov[os.path.splitext(src_)[0][-8:]]
            man.append(dict(path=src_, url=m["url"], license=m["license"], license_version=m.get("license_version"),
                            title=m["title"], creator=m["creator"], landing=m["landing"]))
with open(os.path.join(SOUND, "library_manifest.jsonl"), "w") as f:
    for m in man: f.write(json.dumps(m, ensure_ascii=False) + "\n")
print(f"stems in {WORK}; {len(cues)} cues; music offset {DROP_SONG - DROP_REEL:+.2f} s (song drop {DROP_SONG} s on reel {DROP_REEL:.2f} s)")
