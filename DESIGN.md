# CC_Call — Offline Korean Call Captioner (Design v0.1)

Goal: a small box that sits next to my grandparents' landline phone in Seoul, picks up the
audio of the person on the **other end** of the call, and shows it as large Hangul captions
on a screen with low latency. It runs fully offline. Optional: translate English speech
into Korean.

---

## 1. System overview

```
 Seoul wall jack (KT analog / 070 VoIP gateway port)
        │  RJ11
        ▼
 ┌──────────────┐  coiled handset cord (RJ9/4P4C)   ┌─────────┐
 │ Corded phone │◄────────────┬─────────────────────►│ Handset │
 │    base      │             │                      └─────────┘
 └──────────────┘             │  passive tap (pass-through, isolated)
                              ▼
                  ┌────────────────────────┐
                  │  CC_Call Tap Board     │  1:1 600Ω audio transformers,
                  │  L = earpiece (far end)│  clamp diodes, level trim
                  │  R = mic (near end)    │
                  └───────────┬────────────┘
                              │ 3.5mm stereo line-in
                              ▼
                  ┌────────────────────────┐
                  │ USB stereo audio input │
                  └───────────┬────────────┘
                              │ USB
                              ▼
   ┌─────────────────────────────────────────────────────────┐
   │ Raspberry Pi 5 (8 GB) — all offline                     │
   │  capture 16 kHz ─► VAD ─► streaming ASR ─► (opt.) MT    │
   │                    └─ near-end channel used to suppress │
   │                       grandparents' own voice/sidetone  │
   │  ─► fullscreen caption UI (large Hangul font)           │
   └───────────────────────────┬─────────────────────────────┘
                               ▼
                  7" touch display (captions, big text)
```

## 2. Key design decisions & recommendations

### 2.1 Where to tap the audio — **handset-cord tap (recommended)**

| Option | Pros | Cons |
|---|---|---|
| **A. Handset-cord tap (RJ9 between handset & base)** ✅ | Low voltage (no 48 V / ring voltage), electrically safe; earpiece wires carry mostly the *far-end* voice, so the two sides are already separated; not connected to the telephone network itself (avoids KC/PSTN approval issues) | Needs a corded phone; pinout varies by phone model (verify with multimeter); only works when handset is used (not speakerphone) |
| B. Line tap (RJ11 in parallel at wall) | Works with any phone incl. cordless | Both voices mixed on one 2-wire pair, grandparents' voice is louder → needs echo cancellation; line has ~48 V DC and ~75–90 Vrms ringing → needs a proper isolation/protection front end |
| C. Acoustic (mic near speakerphone) | Zero wiring | Poor quality, picks up room noise and grandparents' voice |

**Recommendation:** Option A for the proof-of-concept. If their current phone is cordless, buy
an inexpensive corded phone (with a big-button design for elderly users) as part of the project.
Option B can come later as a "v2" board.

Note: many Seoul "landlines" are actually KT/LG/SK internet phones (070 or 02 numbers through a
home gateway with an analog phone port). Option A works the same way regardless.

### 2.2 Tap board (analog front end)

Per channel (earpiece and microphone pairs):
- **High-impedance bridging** (≥10 kΩ series) so the phone is not loaded and its sound stays the same.
- **DC-blocking capacitor** (the electret mic pair carries a few volts of DC bias).
- **1:1 600 Ω audio isolation transformer** for galvanic isolation and ground-loop/hum rejection
  (the Pi and phone are on different grounds).
- **Back-to-back clamp diodes** (1N4148) on the secondary side to protect the ADC.
- **Trimmer pot** to adjust level into line-in.
- Pass-through of all 4 handset wires using two RJ9 jacks so the phone works normally if the box is off.

Typical handset pinout (4P4C): pins 1 & 4 = microphone, pins 2 & 3 = earpiece — **but it
varies**; earpiece reads ~100–300 Ω DC on a multimeter, the mic pair shows DC bias during a call.

### 2.3 Compute — **Raspberry Pi 5 8 GB** (POC), Jetson Orin Nano Super as upgrade

- Pi 5 can run a true **streaming** Korean ASR model in real time on CPU.
- If translation (English → Korean) + Whisper-class accuracy is needed with low latency,
  the **Jetson Orin Nano Super** (GPU) is the upgrade path. Same tap board & audio input.

### 2.4 Speech recognition (offline)

| Engine | Model | Streaming? | Pi 5 latency | Notes |
|---|---|---|---|---|
| **sherpa-onnx** ✅ | Streaming Zipformer Korean (k2-fsa) | Yes (word-by-word partials) | ~0.3–0.6 s | Best fit for "live captions" |
| Vosk | small Korean model | Yes | ~0.5 s | Lighter, lower accuracy |
| whisper.cpp | Whisper small/medium (ko) | No (chunked) | 2–6 s on Pi, <1 s on Jetson | Best accuracy; use as "final" correction pass on Jetson |

Telephone audio is narrowband (8 kHz, 300–3400 Hz). Models are mostly trained on 16 kHz
wideband audio, so expect lower accuracy. Plan to test with real phone audio early.
A "partial then final" UI (gray text updating live, turning black when finalized) gives
low *perceived* latency.

### 2.5 Translation (optional mode)

English caller → English streaming ASR (sherpa-onnx Zipformer EN or Moonshine) → sentence-level
MT → Hangul display.
- MT options: **NLLB-200 distilled 600M** or **Opus-MT en→ko** via CTranslate2 (int8).
- Translation needs whole phrases, so latency is ~1–3 s per sentence on Pi 5, less on Jetson.
- Could auto-detect language per utterance and choose captions-only or translate.

### 2.6 Display / UX for elderly users

- 7" touchscreen, fullscreen, **very large Hangul font** (Noto Sans KR / Nanum Gothic, ≥40 px),
  high contrast, last 3–4 lines only.
- Auto-wake when the handset goes off-hook (detected by audio/mic bias), sleep when on-hook.
- Two big on-screen buttons only: 글자 크게/작게 (text size) and 지우기 (clear).
- No setup, no network, auto-start on power-up.

### 2.7 Power / Korea specifics

- Korea: 220 V / 60 Hz, Type C/F outlets. Official Pi 27 W USB-C PSU is 100–240 V → buy the
  EU-plug version or use a Type C/F plug adapter.
- Fanless or quiet active cooler (the Pi will run at sustained load during calls).

## 3. Latency budget (Pi 5, captions mode)

| Stage | Target |
|---|---|
| Audio capture buffer | 20–40 ms |
| VAD + feature chunk | ~100 ms |
| Streaming ASR partial | 200–400 ms |
| Render | <30 ms |
| **First words on screen** | **~0.4–0.6 s** |

## 4. Proof-of-concept plan

1. **Software-only (desk):** run sherpa-onnx Korean streaming on Pi 5 with a USB mic; then
   with Korean audio resampled to 8 kHz to simulate phone audio.
2. **Tap board (US):** build on breadboard with any US corded phone, call it and check
   captions/levels/isolation. The handset side works identically in Korea.
3. **Caption UI:** fullscreen app, large font, partial/final rendering.
4. **Field test in Seoul:** plug in, tune levels, gather feedback from grandparents.
5. v2: translation mode, Jetson, line-side tap, 3D-printed enclosure.

## 5. Decisions (2026-11-27)

- **Language:** Korean captions only for the PoC. English→Korean translation comes later and may move to the Jetson.
- **Phone:** the grandparents' phone is corded, so the handset-cord tap is confirmed. Buy 2 corded phones plus a loop box for testing in the US.
- **Cell phone input:** **Bluetooth hands-free** (the Pi acts like a car kit, and call audio arrives digitally). This is tested in Phase 2, before any audio interface is bought. The fallback is a TRRS headset pass-through on the tap board (S1 selects HANDSET or CELL), built only if Bluetooth falls short.
- **Compute:** develop on the Windows PC first. The target box is a **Raspberry Pi 5 1 GB** (~$45) running Pi OS Lite. Pi 5 2 GB and larger models cost $77.50+ after the 2026 memory price increases. Fallbacks are a Pi 4 1 GB (~$35) or a used mini PC ($60–100). 
- **Display (standalone):** Raspberry Pi Touch Display 2, 7" ($60). It connects by ribbon cable and is powered from the Pi. Budget alternative: the 5" version at $40.
- **Build:** soldered perfboard. Tools are included in the shopping list.

- **Speech engine changed after Phase 1 testing (2026-11-27):** the streaming Korean Zipformer **outputs nothing on landline-quality audio** (8 kHz, 300–3400 Hz). The default is now **SenseVoice + Silero VAD**: the sentence so far is re-read about every 0.4 s for live text, and finalized at each pause. It scored ~2.3% character error rate on full, HD Voice and landline-simulated samples, and ran ~18× real time on the PC. Silero VAD misses narrowband speech unless its copy of the audio gets a faint −45 dBFS hiss. See `software/README.md`.

- **Whisper added (2026-11-27):** a hybrid engine shows SenseVoice's live text and an instant finished line, then **Whisper small** corrects the line in the background. It scored 0.0% CER on the reading test (SenseVoice alone: 2–4%). Whisper tiny and base were too inaccurate for Korean, especially on landline audio. The hybrid needs about 600 MB of models, so the target is now a **Pi 5 4 GB**. Everything runs offline; the model files are downloaded once.

See `SCHEMATIC.md`, `SHOPPING_LIST.md`, `software/`, and the phone-friendly page `cc_call.html`
(published: https://claude.ai/artifact/RJuHm4KucJAmCKdpAw2MQw).
