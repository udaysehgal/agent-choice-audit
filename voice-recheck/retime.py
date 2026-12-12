"""Re-time the published OB-Voice-Latency recordings with the repo's own judge.

The per-call artifacts (data/voice-runs/) that judge/verify_run.py needs are not
in the public repo, so the analyzer input is reconstructed from what is public:
the tape, the bench's pinned channel map, and the 4 turns every call is scripted
to speak (3 questions + goodbye). A call that spoke fewer turns is retried with
the count the analyzer itself found on the caller's channel.

Run with the repo's venv from the repo root:
  cd ~/oss/OB-Voice-Latency && .venv/bin/python ~/agent-choice-audit/voice-recheck/retime.py
"""
import csv
import json
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path.cwd()))
from judge.measure import ANALYZER_VERSION, measure_call  # noqa: E402
from judge.resample import resample_int16  # noqa: E402

HERE = Path(__file__).resolve().parent
REC = HERE / "recordings"
CHANNEL_MAP = {"near": 1, "far": 0}  # harness/dialog.py PLIVO_CHANNEL_MAP
RATE = 8000


def prepare(wav: Path, call_dir: Path) -> None:
    audio, rate = sf.read(wav, dtype="int16", always_2d=True)
    if rate != RATE:
        audio = np.stack([resample_int16(np.ascontiguousarray(audio[:, c]), rate, RATE)
                          for c in range(audio.shape[1])], axis=1)
    call_dir.mkdir(parents=True, exist_ok=True)
    sf.write(call_dir / "recording.wav", audio, RATE, subtype="PCM_16")


def measure(call_dir: Path, meta: dict, turns: int):
    (call_dir / "metadata.json").write_text(json.dumps({**meta, "turns_played": turns}))
    return measure_call(call_dir)


def main() -> None:
    rows, calls = [], []
    work = Path(tempfile.mkdtemp(prefix="retime-"))
    for wav in sorted(REC.glob("*/*.wav")):
        run_id, call_id = wav.parent.name, wav.stem
        vendor = run_id.split("-")[1]
        call_dir = work / run_id / call_id
        prepare(wav, call_dir)
        meta = {"call_id": call_id, "run_id": run_id, "vendor": vendor,
                "kind": "measure", "mode": "scripted_dialog", "channel_map": CHANNEL_MAP}
        result, turns = measure(call_dir, meta, 4), 4
        if result.discard_reason == "turn_count_mismatch":
            found = [int(m.group(1)) for f in result.flags
                     if (m := re.match(r"near_utterances=(\d+)", f))]
            if found and 0 < found[0] < 4:
                result, turns = measure(call_dir, meta, found[0]), found[0]
        calls.append({"vendor": vendor, "run_id": run_id, "call_id": call_id,
                      "turns": turns, "discard": result.discard_reason or "",
                      "flags": ";".join(result.flags)})
        if result.discard_reason is None:
            for t in result.turns:
                rows.append({"vendor": vendor, "call_id": call_id, "turn": t.index,
                             "usable": int(bool(t.usable)),
                             "discard": t.discard_reason or "",
                             "ttfab_onset_ms": t.ttfab_onset_ms,
                             "t1_ms": t.t1_ms, "t2_ms": t.t2_ms,
                             "vad_signed_ms": t.vad_disagreement_signed_ms,
                             "reply_ms": t.vendor_response_duration_ms,
                             "flags": ";".join(t.flags)})
        print(f"{run_id}/{call_id} turns={turns} {result.discard_reason or 'ok'}", flush=True)

    for name, data in (("turns.csv", rows), ("calls.csv", calls)):
        with open(HERE / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    print(f"analyzer {ANALYZER_VERSION}: {len(calls)} calls, {len(rows)} turns")


if __name__ == "__main__":
    main()
