# voxt-echo-test

A one-take echo test for meetings in [Voxt](https://github.com/sgl-project/sglang-omni/tree/main/Voxt). The Mac's speakers play the other side (the system track) and a phone plays you (the microphone track), in sync. The take shows how well echo cancellation works at several speaker volumes, and how much of your own voice it costs.

| Slot | System track (Mac) | Microphone track (phone) |
|---|---|---|
| 1 | silent | speaks |
| 2 | speaks, volume 75% | silent |
| 3 | speaks, volume 30% | speaks |
| 4 | speaks, volume 50% | speaks |
| 5 | speaks, volume 75% | speaks |

- Each track says the same line in every slot, after the slot's number ("第三段。"), so the slots differ only in the Mac's volume. The number keeps Voxt's final pass from dropping a line as a repeat of the one before.
- Slot k starts with k beeps.
- The two tracks are Mandarin speech from the macOS voices Tingting and Meijia. Apart from the slot numbers they share no words, so Voxt's transcript echo check cannot confuse them (it needs half of a line in runs of three shared words).
- The microphone track is 12 dB louder with its peaks limited, because a phone's speaker at full volume is still quieter than a voice.

## Use

You need macOS (for `say`, `afconvert` and `osascript`), Python 3 and [uv](https://docs.astral.sh/uv/).

```sh
uv run --no-project --with numpy python -I make_ablation.py   # makes the audio in ablation/
python3 server.py                                              # port 8766, or set PORT
```

1. **Mac:** open http://localhost:8766/ and press "Ready".
2. **Phone:** on the same Wi-Fi, open the address the Mac page shows (or scan its code) in Safari and tap "Ready".
3. **Match the levels:** on the Mac page, press "Measure my voice" and read the line shown. Then press "Measure the phone" and set the phone's volume with its side buttons until the page says they match.
4. **Test:** start a meeting in Voxt, then press "Start test" on the Mac page. Both devices start together. The server sets the Mac's output volume for each slot and puts it back at the end.

The pages are in English and Chinese: use the switch at the top, or add `?lang=zh` or `?lang=en` to the address.

Without the pages, `./ablation.sh` plays the system track on the Mac. Start `ablation/mic.m4a` on the phone by hand when the script says "go".

## Sync test

To check only that Voxt's two recordings line up, the Mac's speakers alone are enough: the microphone hears them.

```sh
uv run --no-project --with numpy python -I sync_test.py make     # sync/chirps.wav
afplay sync/chirps.wav                                           # during a Voxt meeting
uv run --no-project --with numpy python -I sync_test.py measure ~/Library/Application\ Support/VoxtNew/meetings/<id>
```

It prints how much later each chirp is in `mic.wav` than in `system.wav`. Aligned, that is the sound's way from the speakers to the microphone (about 2 ms on a MacBook).

## Recordings

[recordings/](recordings/) holds Voxt meetings (`mic.wav`, `system.wav`, 16 kHz) from a MacBook Pro's built-in speakers and microphone, taken while Voxt's [meeting alignment](https://github.com/ultragtx/sglang-omni/tree/voxt-meeting-align-v2) was made. `sync_test.py measure <folder>` gives each one's lag (the whole recording's when it has no chirps):

| Folder | Voxt | What played | Mic behind system |
|---|---|---|---|
| `voxt-2.1.4-chirps` | 2.1.4 | chirps | 234.5 ms, and `mic.wav` is 0.3 s longer |
| `capture-time-ablation` | aligned by capture time, without the devices' latency | the ablation (system on the Mac, mic on a phone) | 61.0 ms |
| `aligned-chirps` | aligned, with the devices' latency | chirps | 1.6–1.8 ms |
| `aligned-chirps-pause-mode` | the same | chirps, with a pause and Meeting → Recording → Meeting | 1.6–1.8 ms; `system.wav` is silent while in Recording |

1.7 ms is the sound's way from the speakers to the microphone.

## M4A accuracy

[m4a-accuracy/](m4a-accuracy/) measures what keeping meeting recordings as M4A (AAC) costs Voxt's final-pass models: the eval set's error rate on WAV and after an M4A round trip, with every transcript that changed.

## Power-saving meetings

[ane-eval/](ane-eval/) measures Voxt's power-saving meetings (Cohere Transcribe 2 on the Neural Engine, with Silero and Nemotron 3) on Voxt's own eval set and on two 10-minute real recordings, against Qwen3-ASR. It reports error rates, speaker labels, model compute time and Neural Engine load, offline and live at real time. [The report](https://ultragtx.github.io/voxt-echo-test/ane-eval/report.en.html) puts the results on one page.
