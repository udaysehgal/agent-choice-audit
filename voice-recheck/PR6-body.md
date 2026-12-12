The board ranks by p50 with no uncertainty, so it can't say whether 100 calls per tool separate two tools. This adds:

- `build_report`: `ttfab_onset_ci95_ms`, a 95% bootstrap interval on p50 and p95. It resamples whole calls, because turns within a call share a connection and warmup.
- `build_manifest`: per row, `p50_gap_to_leader_ms` with its 95% interval, `tied_with_leader`, and `tied_with_previous` (interval includes zero). This is the tie-set rule the other Openbenchmarks boards use.
- Seeded, so rebuilds are byte-identical. 9 tests. In simulation, two runs from one distribution are marked tied 95.7% of the time (300 trials), and p50 coverage is 92%.

`data/manifest.json` is not regenerated, because that needs the per-call artifacts (see the last section).

## What the intervals show on the 2026-07-31 runs

I re-timed all 500 public recordings with `judge.measure` 2.4.0. All sha256s match. Telnyx, ElevenLabs and Bland reproduce the published usable turns, p50, p95 and discard counts exactly. Vapi and Retell are within 1–3 turns: one call on each comes out `channel_map_suspect` because I had to rebuild `metadata.json`.

| tool | p50 (95% CI) | gap to previous rank (95% CI) |
|---|---|---|
| Telnyx | 1302 (1265–1330) | – |
| ElevenLabs | 1430 (1412–1456) | +128 (96–178) |
| Bland | 1528 (1514–1552) | +98 (69–128) |
| Vapi | 1563 (1530–1586) | **+35 (−10–64), tied** |
| Retell | 1738 (1686–1779) | +175 (121–224) |

#3 and #4 are not separable. The rest of the order holds as published.

## The #1 position comes from the goodbye turn

`ttfab_scenarios.json` labels the goodbye `"measure": "TTFAB of goodbye (secondary)"`, and the system prompt makes it one fixed sentence ("Goodbye, and thanks for choosing Northwind Internet."). The board still pools it with the questions at equal weight, and it is 1 turn in 4.

p50 by turn position (turn 4 = goodbye):

| tool | turn 1 | turn 2 | turn 3 | goodbye |
|---|---|---|---|---|
| Telnyx | 1376 | 1426 | 1344 | **1064** |
| ElevenLabs | 1429 | 1428 | 1446 | 1428 |
| Bland | 1556 | 1532 | 1534 | 1518 |
| Vapi | 1634 | 1589 | 1564 | **680** |
| Retell | 1745 | 1708 | 1758 | 1704 |

The same board on the questions only (turns 1–3):

| tool | p50 (95% CI) | gap to previous rank (95% CI) |
|---|---|---|
| Telnyx | 1386 (1340–1432) | – |
| ElevenLabs | 1430 (1408–1464) | **+44 (−8–103), tied** |
| Bland | 1543 (1514–1566) | +113 (65–144) |
| Vapi | 1598 (1572–1618) | +55 (18–92) |
| Retell | 1744 (1696–1794) | +146 (95–205) |

Pairing by sync round (call N of each tool shared a round and a question set) gives the same answer for Telnyx vs ElevenLabs on the questions: p50 gap +44, 95% CI −12 to +102. On per-call means the gap is 69 ± 52 ms (Wilcoxon p = 0.046), with Telnyx faster in 54 of 100 rounds. Telnyx is probably a little faster on questions, but not by a margin that 100 calls can rank. The 128 ms headline gap comes mostly from the scripted line.

To check what the fast goodbyes are, I transcribed the first utterance the judge timed (faster-whisper small.en, 12 random short replies per tool and turn type). Every goodbye is the scripted sentence. So Telnyx and Vapi are genuinely faster at producing that one fixed line than at answering a question, which fits a cached or short-circuited end-of-call path. That is a different thing from answer latency.

**Suggestion:** rank on the case questions, and report goodbye as the secondary figure the scenario file already calls it.

## Vapi: constant audio on the far channel, and 12% of turns discarded

Quietest 10% of 20 ms frames on the far channel, median over 30 calls per tool:

| Telnyx | ElevenLabs | Bland | Retell | Vapi |
|---|---|---|---|---|
| −72.2 dBFS | −72.2 | −72.2 | −72.2 | **−61.1** |

−72.2 dBFS is the line-noise floor documented in `harness/dialog.py`. Vapi's side carries audio about 11 dB above it for the whole call. The receipt records `background_sound: null`, so this isn't visible anywhere on the board. It lines up with Vapi's 47 discarded turns (46 `vad_disagree`), against 3–13 for the others. The discarded turns I re-derived are faster than Vapi's kept turns (median 1439 ms vs 1563 ms). Re-including them at webrtcvad's onset (the later, conservative one) moves Vapi's p50 from 1563 to 1544 ms. That doesn't change any conclusion, but it shows the background audio is what is driving the discards.

## Smaller: negative TTFAB turns count as usable

`negative_ttfab_count` already reports 6 Telnyx and 4 Vapi turns, but they stay in the percentiles. The transcripts show the agent answering before the caller finished the question ("Moving your service…" over the caller). Vapi's include an audible "boop". These are interruptions, not fast replies. Dropping them moves p50 by 6 ms (Telnyx) and 3 ms (Vapi). They could be discarded like `double_talk`.

## `verify_run` can't run from a clone

`judge/verify_run.py` and `manifest.json` reference `data/voice-runs/<run>/call-*.json`, but none of the 550 files are committed. So `verify_run --all` finds nothing on a fresh clone, and `build_manifest --check` reports stale (0 runs). I rebuilt `metadata.json` from `PLIVO_CHANNEL_MAP` and the 4-turn script to get the numbers above. Committing the slim artifacts would let anyone run your own check. Until then, this PR's new board fields are `null` on a clone.

<details><summary>How I reproduced it</summary>

1. Download the 500 `recording_url`s for the `*-20260731-152959` runs from `data/manifest.json` and check each `recording_sha256`.
2. Resample to 8 kHz exactly as `verify_run.rebuild_call` does.
3. Write `metadata.json` = `{"mode": "scripted_dialog", "channel_map": {"near": 1, "far": 0}, "turns_played": 4}`. If the call is discarded `turn_count_mismatch`, retry with the `near_utterances` count.
4. Run `judge.measure.measure_call` and pool usable turns per tool. The intervals use the functions added in this PR.

</details>

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01UrqTgmMuqEixdaGbgVV2t6
