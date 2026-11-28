# CC_Call software — Phase 1 (PC)

Live Korean captions with no internet connection. Audio comes from a mic, the PC's own sound output
(Phone Link calls) or a WAV file, and the words appear in a large-text window while they're spoken.

## How it works

```
audio source ─► resample to 16 kHz ─► voice detector (Silero VAD)
                                         │ speaking?
                                         ▼
                      SenseVoice re-reads the sentence so far every ~0.4 s  ─►  gray live text
                      when the speaker pauses (0.6 s), the sentence is final ─►  white text
```

- **SenseVoice** (default engine) is an offline multilingual model with Korean support. It holds up on
  landline-quality audio (8 kHz, 300–3400 Hz).
- **Zipformer** (`--engine zipformer`) is a true streaming Korean model. It does fine on wideband audio
  but **outputs nothing on landline-quality audio**, so it isn't the default.
- Everything runs locally. Nothing is sent anywhere.

Self-test results on this PC (4 Korean sample sentences, character error rate):

| Call quality | SenseVoice | Zipformer |
|---|---|---|
| Full quality | 2.3% | ~12% |
| HD Voice / Bluetooth (16 kHz, 50–7000 Hz) | 2.3% | ~11% |
| Landline (8 kHz, 300–3400 Hz, mu-law) | 2.3% | 100% (no output) |

Single runs vary by a few percent, because the model sometimes repeats a syllable depending on
exactly where a sentence starts and ends. Over repeated runs, SenseVoice averages about 2–5%.
It ran about 15–18× faster than real time on this PC. The Pi will be slower; Phase 2 measures it.

Quiet input is boosted automatically, so speech peaking as low as about −45 dBFS is still captioned.
Before this was added, anything peaking below about −30 dBFS was silently ignored.

## Setup (once)

From `CC_Call\software` in PowerShell:

```powershell
py -3.9 -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python download_model.py --zipformer
```

`download_model.py` fetches SenseVoice (~230 MB) and the voice detector. `--zipformer` adds the
streaming model (~350 MB), which also contains the 4 Korean sample recordings used by the self-test.

**Running it:** use the launcher `.\cc_call.cmd` from this folder. It uses the project's own Python,
so no activation is needed. The commands below show `python -m cc_call ...`; with the launcher, write
`.\cc_call.cmd ...` instead (and `.\cc_call.cmd selftest` for the self-test).

If you get *"Python was not found"*, you typed `python` without the launcher or an activated
environment. Use `.\cc_call.cmd`, or `.\.venv\Scripts\python.exe` in place of `python`.

## Phase 1 tests

**1. Self-test (accuracy and speed)**

```powershell
python -m cc_call.selftest
```

**2. A sample file, played in real time like a call (landline quality)**

```powershell
python -m cc_call --source wav --wav models\sherpa-onnx-streaming-zipformer-korean-2024-06-16\test_wavs\2.wav --phone narrow
```

Your own recordings work too (16-bit WAV). `--phone narrow` makes them sound like a KT landline, and
`--phone wide` makes them sound like an HD Voice cell call.

**3. Live microphone**

```powershell
python -m cc_call --list-devices
python -m cc_call --source mic --device Yeti
```

Speak Korean, or play a Korean video or podcast near the mic.

**4. A real phone call through Windows Phone Link**

1. Open **Phone Link** on the PC and pair your phone (Android or iPhone). Turn on **Calls**.
2. Start the captioner on the PC's sound output:
   ```powershell
   python -m cc_call --source loopback
   ```
3. Make or take a call in Phone Link. The caller's voice plays on the PC and gets captioned.
   You talk into the PC's microphone.

Phone Link uses the same Bluetooth hands-free connection the Pi will use in Phase 2, so this is a good
preview of real call audio.

**Done when:** a real call shows captions with under 1 s of delay.

## Window controls

| Key / button | Action |
|---|---|
| 글자 크게 / `+` | Bigger text |
| 글자 작게 / `-` | Smaller text |
| 지우기 / `C` | Clear the screen |
| `F` / `Esc` | Fullscreen on / off |
| `Q` | Quit |

The status bar shows the input level (aim for peaks between −30 and −6 dBFS) and the speed
(it must stay above ×1).

## Useful options

| Option | Meaning |
|---|---|
| `--ui console` | Captions in the terminal (for SSH on the Pi in Phase 2) |
| `--fullscreen` | Start fullscreen |
| `--lines 4` | Finished lines kept on screen |
| `--pause 0.6` | Seconds of silence that end a sentence. Raise it if lines break mid-sentence |
| `--channel left` | Caption only the left channel (the far end on the Phase 4 tap board) |
| `--language auto` | Let SenseVoice detect the language (Korean, English, Japanese, Chinese, Cantonese) |
| `--log calls.txt` | Save finished lines with timestamps. Off by default; it stays on this computer |
| `--threads 4` | More CPU threads |
| `--gain 12` | Fixed input boost in dB instead of automatic (automatic boosts quiet input by up to +24 dB) |

## Engines

Results on the reading-test recording (`my_test.wav`, 41 s), with networking blocked. CER is the
character error rate (lower is better). Decode times are for one 3-second sentence on this PC
(i5-9600K, 2 threads).

| `--engine` | Your recording | Same, landline quality | Samples, landline | One decode | Model files |
|---|---|---|---|---|---|
| `sensevoice` (default) | 2–4% | 5.9% | 2.3% | 130 ms | 228 MB |
| **`hybrid-small`** | **0.0%** | 4–5% | 1.9% | live text as sensevoice | 585 MB |
| `whisper-small` | 0.0% | 4.0% | 1.9% | 1,040 ms | 357 MB |
| `whisper-base` | 5.0% | 23.8% | 14.2% | 300 ms | 153 MB |
| `whisper-tiny` | 47.5% | 52.5% | 22.3% | 180 ms | 98 MB |
| `zipformer` | 71% | fails | fails | streaming | 130 MB |

**`hybrid-small`** shows SenseVoice's live text and an instant finished line. Whisper small then
re-reads that line in the background and corrects it in place, about 1–2.5 s later on this PC. On a
Pi the correction will take longer, but nothing waits for it.
Get the model with `.venv\Scripts\python download_model.py --whisper` and run it with
`.\cc_call.cmd --source mic --device Yeti --engine hybrid-small`.

Whisper runs entirely on this machine. The model files are downloaded once from the sherpa-onnx
releases, and no audio is sent anywhere. That's different from OpenAI's online Whisper API.

**Pi sizing:** the hybrid needs about 600 MB for the models plus working memory, so plan on a
**Pi 5 with 4 GB**. A 1 GB Pi is enough only for `sensevoice`.

## Measuring accuracy on your own audio

1. Record while captioning: `.\cc_call.cmd --source mic --device Yeti --record my_test.wav`
   (any source works, including `--source loopback`).
2. Read `test_script_ko.txt` aloud, or use any audio you have an exact transcript for.
3. Score each engine and setting: `.\cc_call.cmd bench my_test.wav test_script_ko.txt`

The first reading-test recording on this PC scored **2.0% CER** with the defaults.

**About the live (gray) text:** it's a guess at an unfinished sentence. The word still being spoken
is held back until it settles, and so is the period the model adds. The white line is the actual
result. Spaces the model wrongly puts before particles and endings ("날씨 가" → "날씨가") are joined
back up, and lone-syllable fragments from breaths or clicks ("너.") are dropped.

## No text appears?

1. **Check the status bar.** `level` is the raw input. If it stays below about −45 dBFS while you
   talk, the input is too quiet even with the automatic boost.
   - **Yeti:** talk into the **front side** (the side with the logo), not the top. Turn up the gain
     knob on its back, and set the pattern switch to cardioid (the heart shape).
   - Check **Windows Settings › Privacy › Microphone** and allow desktop apps to use it.
2. **Make sure it's the right mic.** Run `.\cc_call.cmd --list-devices` and pass `--device <name>`.
   If Voicemod or NVIDIA RTX Voice is set as the default mic, it may pass silence when its app isn't
   running.
3. **Speak Korean.** With the default `--language ko`, English comes out as Korean-sounding
   syllables (for example "testing 1, 2, 3" becomes "터팅 123"). To test in English, add
   `--language auto`.
4. **Wait a moment.** A line appears about 0.7 s after you start talking and is finished about
   1 s after you pause.

## Files

| File | Purpose |
|---|---|
| `cc_call/__main__.py` | Command line and wiring |
| `cc_call/engine.py` | SenseVoice + VAD engine, Zipformer engine |
| `cc_call/sources.py` | Mic, PC loopback and WAV sources |
| `cc_call/phone_sim.py` | Landline / HD Voice audio simulation |
| `cc_call/ui_window.py` | Large-text caption window |
| `cc_call/ui_console.py` | Terminal captions |
| `cc_call/selftest.py` | Accuracy and speed check |
| `download_model.py` | Model downloader |

## Notes for Phase 2 (Pi)

- The same code runs on the Pi. Use `--ui console` over SSH, and Bluetooth audio appears as a mic source.
- If the Pi falls behind, the live text updates less often by itself. Finished lines are unaffected.
