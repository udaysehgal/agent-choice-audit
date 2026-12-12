"""Transcribe the first utterance the judge timed, for short first bursts."""
import csv, collections, random, sys
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel
R = "recordings/"
rows = [r for r in csv.DictReader(open("turns.csv")) if r["usable"] == "1" and r["reply_ms"]]
model = WhisperModel("small.en", device="cpu", compute_type="int8")
random.seed(0)
out = csv.writer(open("bursts.csv", "w", newline=""))
out.writerow(["vendor", "call_id", "turn", "ttfab_ms", "burst_ms", "burst_text", "next_3s_text"])
def clip(far, sr, a, b):
    seg = far[int(a*sr):int(b*sr)]
    return np.pad(seg, (int(0.2*sr), int(0.2*sr)))
def text(audio, sr):
    import scipy.signal as S
    a16 = S.resample_poly(audio, 2, 1).astype(np.float32) if sr == 8000 else audio
    segs, _ = model.transcribe(a16, language="en", beam_size=5, vad_filter=False,
                               condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs)
for v in ["telnyx", "elevenlabs", "bland", "vapi", "retell"]:
    for kind, turns in (("q", {"1", "2", "3"}), ("bye", {"4"})):
        pool = [r for r in rows if r["vendor"] == v and r["turn"] in turns and float(r["reply_ms"]) < 700]
        for r in random.sample(pool, min(12, len(pool))):
            a, sr = sf.read(f"{R}bench-{v}-20260731-152959/{r['call_id']}.wav", dtype="float32", always_2d=True)
            far = a[:, 0]; t2 = float(r["t2_ms"]) / 1000; d = float(r["reply_ms"]) / 1000
            out.writerow([v, r["call_id"], r["turn"], r["ttfab_onset_ms"], r["reply_ms"],
                          text(clip(far, sr, t2 - 0.05, t2 + d + 0.1), sr),
                          text(clip(far, sr, t2 - 0.05, t2 + 3.0), sr)])
        print(v, kind, len(pool), flush=True)
