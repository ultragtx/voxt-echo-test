# Power-saving meetings eval

Measures Voxt's power-saving meetings (Cohere Transcribe 2 on the Neural Engine, in `voxtnew-ane`) on Voxt's own eval set, `Voxt/testdata/eval`. The set has 29 synthesised clips in five voices, in Chinese, English and both mixed, and the two long clips Voxt joins from them. Every number comes in two kinds:

- **Offline**: the audio is sent at once. For a single track this is `voxtnew-ane file`, which recognises a track the way the meeting's final pass does (`ane.Engine.Transcribe`).
- **Live**: the audio is sent 100 ms at a time at real time, each 100 ms once it has "been captured", as a meeting's capture does. The text is the stream's final text; the latencies are measured on the pieces as they arrive.

| What | Audio | Offline | Live |
|---|---|---|---|
| Clips | the 29 clips, one by one | file mode | |
| Long clips | `long-zh` (95 s) and `long-all` (104 s) | file mode | both at once, one mono stream each, as a meeting's two tracks without speaker labels |
| Meetings | a stereo meeting built from the clips (below), with and without the speakers' echo | the stereo stream, sent at once | the stereo stream, at real time |

The meetings are one stereo stream (microphone left, system audio right) with Silero and Nemotron 3, as Voxt sends a full meeting when `VOXTNEW_ANE_DIAR` is set. The remote side is the clips of Serena, Uncle_Fu, Ryan and Aiden on the system track. The local user is Vivian's clips on the microphone. Two remote turns are followed by one of hers, 0.8 s apart. `meeting-speakers` adds the speakers' echo to the microphone: the system track at 0.3, 2 ms later, which is how a MacBook's built-in speakers reach its microphone (see the sync test in the main README).

Scores:

- **Error rate** is scored as Voxt scores it (`score.py` ports `Voxt/internal/eval/score.go`): characters for Chinese and words for English, numerals folded, fillers ignored.
- **cpCER** scores each found speaker's text against the reference speaker it maps to. The mapping is the one with the fewest edits, and "me" counts as a speaker.
- **"me" pieces right** counts the pieces marked as the local user that overlap one of her turns more than any other turn.
- **Her turns found** counts her turns that have such a piece.
- **Piece lag** is the time from the end of a sentence's audio to its piece.
- **Finish to final** is the time from the last audio to the final text.
- **Duty** is the Neural Engine's busy time over the audio's length, from `voxtnew-ane`'s summary line.

## Run

You need Python 3, [uv](https://docs.astral.sh/uv/), a Voxt checkout with the power-saving meetings branch, the models as Voxt downloads them (Nano, 2B and Silero in `~/Library/Application Support/SGLang Omni/models`), and Nemotron 3's Core ML step from [cohere-transcribe-coreml-ane](https://github.com/ultragtx/cohere-transcribe-coreml-ane)'s `diar/export_nemotron3.py`.

```sh
./run.sh                       # builds voxtnew-ane, runs Nano and 2B, writes results/<date>.md
ONLY=nano ./run.sh             # one model
VOXT=… DIAR=… MODELS=… ./run.sh
```

The defaults expect Voxt at `../../sglang-omni/Voxt` and the diarizer at `../../cohere-transcribe-coreml-ane/build_diar`. A run takes about 10 minutes per model, most of it the live runs at real time. Keep the Mac otherwise idle, since the latencies depend on it. The first load of a model on a Mac compiles it for the Neural Engine (about 30 s for Nano and 75 s for 2B); later loads take a second.

`out/` keeps each run's raw results (`<model>.json`: every piece with its times, speaker and lag) and the meeting audio. `results/` keeps the reports.

`python3 -I score.py` checks the scorer.
