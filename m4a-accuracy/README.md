# Does keeping meeting recordings as M4A hurt transcription?

Voxt keeps a meeting's recording as M4A (AAC, about 24 kbps at 16 kHz mono) instead of WAV ([sgl-project/sglang-omni#4993](https://github.com/sgl-project/sglang-omni/pull/4993)). "Transcribe again" then reads the M4A. This measures what that costs the two models of the meeting's final pass.

## Method

- Clips: Voxt's eval set (`Voxt/testdata/eval`): 29 short Chinese, English and mixed clips, 16 kHz mono TTS speech, and two long clips of about 95 s and 104 s joined from them. 2838 tokens (Chinese characters, English words).
- Round trip: `roundtrip.sh` encodes each clip as Voxt does (`afconvert -f m4af -d aac -s 1`, about 25 kbps here) and decodes it back to 16 kHz PCM.
- Eval: Voxt's `TestEvalMTD` (file mode, as the final pass), at sglang-omni `20f54e53e` (branch `voxt-meeting-m4a`), once on the original clips and once on the round-tripped ones, 3 rounds per clip, every round scored. `dump-texts.patch` adds `texts.json` (every round's transcript) to its output.
- Machine: MacBook Pro M1 Max, 32 GB, macOS 27.2.1, the runtime of Voxt in /Applications.

The eval is deterministic: three runs on the WAVs, and two on the M4As, gave the same transcripts clip by clip, and the rounds within a run agree. Every difference below comes from the codec.

## Results

Error rate (fillers, punctuation and case aside):

| Model | WAV | M4A round trip |
|---|---|---|
| Qwen3-ASR 1.7B 8-bit + DFlash | 3.1% | 3.1% |
| MOSS-Transcribe-Diarize | 3.9% | 4.2% |

[diff.html](https://htmlpreview.github.io/?https://github.com/ultragtx/voxt-echo-test/blob/main/m4a-accuracy/diff.html) shows every transcript that changed, the WAV's and the M4A's side by side with the changes marked ([diff.md](diff.md) as plain text).

- **Qwen3-ASR** changed 8 of 31 clips, mostly punctuation. Of the words, two got better (`Vox` → `Voxt`, `P R` → `PR`) and a few filler and short words moved in the long clips.
- **MOSS-Transcribe-Diarize** changed 10 of 31. Three are only punctuation or case. Of the words:
  - worse: `wait` → `way` in "no wait" (en-2 and the same sentence in long-all), `发版` → `发板` twice (dict2-1), an extra `是` in long-zh;
  - better: `9:00` → `nine` (en-3), `注塑` → `注署` in long-zh (the reference is `部署`);
  - wrong either way: `注输` → `注属` (dict-4), `阿米` → `安妮` for "Omni" (dict2-3).

The losses are single near-homophones, the kind a model also trades between versions. This set is clean TTS speech; real meetings have room noise and distant voices, which this does not measure.

## Reproduce

```sh
# in sglang-omni/Voxt, on a Mac with the models installed
git apply ../../voxt-echo-test/m4a-accuracy/dump-texts.patch
export VOXTNEW_EVAL=1 VOXTNEW_OMNI_RUNTIME=/Applications/Voxt.app/Contents/Resources/omni
export VOXTNEW_MTD_DIR=<MOSS-Transcribe-Diarize snapshot>
VOXTNEW_EVAL_OUT=out/wav go test -count=1 -timeout 2h -run 'TestEvalMTD$' -v .
../../voxt-echo-test/m4a-accuracy/roundtrip.sh testdata/eval /tmp/rt
cp /tmp/rt/wav/*.wav testdata/eval/
VOXTNEW_EVAL_OUT=out/m4a go test -count=1 -timeout 2h -run 'TestEvalMTD$' -v .
git checkout testdata/eval
```

Copy `out/wav` and `out/m4a` to `results/`, then `python3 -I diff.py` writes `diff.md` and `diff.html`.
