# CC_Call

An offline Korean call captioner. A small box sits next to a corded landline phone, picks up the
voice of the person on the other end of the call, and shows it as large Hangul captions on a
screen with low latency. It's built for elderly users who have trouble hearing on the phone.

Everything runs locally. No internet connection is needed, and no audio leaves the device.

```
corded phone ─► handset-cord tap board ─► USB audio input ─┐
cell phone ──────────── Bluetooth hands-free ──────────────┼─► Raspberry Pi 5 ─► 7" touch display
                                                           │    (speech-to-text,     (big Hangul
PC (development) ── mic / Phone Link loopback / WAV ───────┘     offline)             captions)
```

## Status

| Phase | Goal | Status |
|---|---|---|
| 1 | Captions on a Windows PC (mic, Phone Link calls, WAV files) | Working |
| 2 | Raspberry Pi 5 with a cell phone over Bluetooth | Next |
| 3 | Standalone box with a 7" touch display | Planned |
| 4 | Landline handset-cord tap board | Planned |
| 5 | Packaged for use in Seoul (220 V) | Planned |

## Speech recognition

Speech recognition uses [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) with these models:

- **SenseVoice** with the Silero voice detector gives live text while the caller speaks. It's the
  default engine.
- **Hybrid** (`--engine hybrid-small`) shows SenseVoice's text right away. **Whisper small** then
  corrects each finished line in the background. This is the most accurate option.

Both hold up on landline-quality audio (8 kHz, 300–3400 Hz). On a Korean reading test, SenseVoice
had a 2–4% character error rate and the hybrid had 0%.

## Quick start (Windows)

```powershell
cd software
py -3.9 -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python download_model.py --whisper
.\cc_call.cmd --list-devices
.\cc_call.cmd --source mic --device <your mic> --engine hybrid-small
```

To caption a real phone call, pair your phone with Windows Phone Link and run
`.\cc_call.cmd --source loopback`. For the rest of the setup and every option, see
[`software/README.md`](software/README.md).

## Repository layout

| Path | Contents |
|---|---|
| [`DESIGN.md`](DESIGN.md) | System design, the decisions made, and why |
| [`SCHEMATIC.md`](SCHEMATIC.md) | Tap board, loop box and wiring schematics, plus bring-up checks |
| [`SHOPPING_LIST.md`](SHOPPING_LIST.md) | Parts and costs by phase |
| `cc_call.html` | All of the above as one phone-friendly page with diagrams and a parts checklist. Open it in a browser |
| [`software/`](software/) | The captioner: engines, audio sources, caption UI, self-test and benchmarks |

Speech models (~1 GB) are downloaded by `software/download_model.py` and aren't stored in the repo.

## Safety note

The tap board connects only to the handset cord between the handset and the phone base, which is
low voltage. It never connects to the telephone line or the wall jack, which carry about 48 V DC
and up to about 90 V AC when ringing. Isolation transformers separate the phone from the computer.
