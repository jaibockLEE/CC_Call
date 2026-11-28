# CC_Call — PoC Schematics (v0.1)

Three things to build:

1. **Tap board.** It sits in the handset cord and also has a cell-phone headset pass-through.
   It feeds a USB stereo audio interface connected to the Pi.
2. **Loop box.** A bench "phone line" made from a 12 V adapter, so two corded phones can talk
   to each other at home without a landline. This is only for testing in the US.
3. **System wiring.** How everything connects.

> ⚠️ **Isolation rule:** everything on the **PRIMARY (phone) side** of the transformers must
> never touch the **SECONDARY (AGND / Pi) side**. Inside a corded phone, the handset
> circuit can sit at telephone-line voltage. On perfboard, leave at least 2 empty hole columns
> (~5 mm) between the two sides, and cut any strip traces that cross the gap.

---

## 1. System wiring

```
 ┌────────────── TEST BENCH (US) ──────────────┐        In Seoul: replace the loop box +
 │                                             │        Phone A with the real wall jack.
 │  12V adapter ─► LOOP BOX ─► Phone A ("caller", you talk / play Korean audio into it)
 │                     └─────► Phone B ("grandparents' phone")
 └──────────────────────────────┬──────────────┘
                                │ Phone B handset cord (4P4C)
                                ▼
        Phone B base ◄── CORD-A ─┤ TAP BOARD ├─ CORD-B ──► 4P4C coupler ◄── original cord ──► handset
                                 │           │
   Cell phone ─ USB-C→3.5mm ─ TRRS-PLUG ─┤   ├─ TRRS-JACK ◄── wired earbuds w/ mic
                                 │           │
                                 │ S1: HANDSET / CELL
                                 └─────┬─────┘
                                       │ RCA L (far end) / RCA R (near end)
                                       ▼
                          Behringer UCA222 (line in) ──USB──► Raspberry Pi 5 ──DSI──► 7" Touch Display 2
                                                                    ▲
                                                               27W USB-C PSU
```

## 2. Tap board

### 2.1 Pass-throughs (primary side, no components in the signal path)

The board splices into the cables. **All wires pass straight through**, so the phone and earbuds
work normally even when the Pi is off. The taps simply bridge across the wires.

```
 HANDSET PASS-THROUGH (from a spare coiled handset cord cut in half)

   CORD-A (to base)            CORD-B (to coupler → handset)
   pin1 ●─────────────────────────● pin1   ┐ MIC pair   → CH2 tap
   pin2 ●─────────────────────────● pin2   ┐ EAR pair   → CH1 tap
   pin3 ●─────────────────────────● pin3   ┘
   pin4 ●─────────────────────────● pin4   ┘
   (pin numbers are typical — VERIFY with the multimeter, see §4)

 CELL PASS-THROUGH (from a TRRS male–female extension cable cut in half, CTIA wiring)

   TRRS-PLUG (to phone)        TRRS-JACK (to earbuds)
   Tip   (L)   ●───────────────● Tip     → CH3 tap HOT
   Ring1 (R)   ●───────────────● Ring1     (not tapped)
   Ring2 (GND) ●───────────────● Ring2   → CH3 & CH4 tap COLD
   Sleeve(MIC) ●───────────────● Sleeve  → CH4 tap HOT
```

### 2.2 Tap channel. Build 4 identical copies, changing only R1/R2.

```
        PRIMARY (phone side)                 ║ ║               SECONDARY (AGND side)
                                             ║ ║
  HOT  ──R1──┬──C1──┐                        ║ ║   ┌──────┬───────┬──────── CHx_OUT
             │      │      T1 600:600        ║ ║   │      │       │
                    └──────)          (──────╫─╫───┘      │      R3 10k
                           )  ||||    (      ║ ║        D1 ▼ ▲ D2  │
                           )  ||||    (      ║ ║          │   │    │
                    ┌──────)          (──────╫─╫───┐      │   │    │
                    │                        ║ ║   │      │   │    │
  COLD ──R2─────────┘                        ║ ║   └──────┴───┴────┴──────── AGND
                                             ║ ║
                                isolation gap (≥5 mm, no copper crossing)

  D1, D2 = 1N4148, back-to-back (anti-parallel) across the secondary. They clamp the signal to ±0.6 V
  to protect the ADC. R3 = 10k load, so the transformer always sees a load.
```

| Ch | Source | HOT | COLD | R1, R2 | Purpose |
|---|---|---|---|---|---|
| CH1 | Handset earpiece | ear wire A | ear wire B | 2.2 kΩ each | **Far-end voice** (what gets captioned) |
| CH2 | Handset mic | mic wire A | mic wire B | 10 kΩ each | Near-end reference (grandparents' voice) |
| CH3 | Cell headset L | Tip | Ring2 (GND) | 2.2 kΩ each | **Far-end voice** from cell |
| CH4 | Cell headset mic | Sleeve | Ring2 (GND) | 10 kΩ each | Near-end reference from cell |

- **C1 = 1 µF film, ≥100 V, non-polarized.** It blocks DC from the mic bias and from line-referenced handsets.
- The mic channels use 10 kΩ so they don't load the microphone. Your voice must not get quieter
  for the person at the other end.
- Reflected load on the earpiece is about 9 kΩ across a ~150 Ω speaker, so it is negligible.

### 2.3 Source select and level (secondary side only)

```
                    S1 (DPDT toggle)
   CH1_OUT ●─── 1 ┐
                  ├─ COM-A ──┐                 RV1 10k trim
   CH3_OUT ●─── 2 ┘          └──────────────── ┤top
                                               │◄─wiper── R4 1k ──► RCA LEFT  (tip)
                                     AGND ──── ┤bottom
   CH2_OUT ●─── 1 ┐
                  ├─ COM-B ──┐                 RV2 10k trim
   CH4_OUT ●─── 2 ┘          └──────────────── ┤top
                                               │◄─wiper── R5 1k ──► RCA RIGHT (tip)
                                     AGND ──── ┤bottom

   RCA shields (both) ──► AGND
   S1 position 1 = HANDSET, position 2 = CELL
```

**Start-up setting:** set RV1 and RV2 to the middle. Make a call and watch `arecord` levels
(see §5). Turn RV1 down if CH1 clips, though the clamp diodes cap it at about 0.6 V anyway.

### 2.4 Tap board parts (per board)

| Ref | Qty | Part |
|---|---|---|
| T1–T4 | 4 | 600:600 Ω telecom/audio transformer, through-hole (e.g. Xicon 42TL013-RC) |
| R1/R2 (CH1, CH3) | 4 | 2.2 kΩ ¼ W |
| R1/R2 (CH2, CH4) | 4 | 10 kΩ ¼ W |
| R3 | 4 | 10 kΩ ¼ W |
| R4, R5 | 2 | 1 kΩ ¼ W |
| C1 | 4 | 1 µF film, 100 V+ |
| D1, D2 | 8 | 1N4148 |
| RV1, RV2 | 2 | 10 kΩ trimmer pot |
| S1 | 1 | DPDT toggle switch |

---

## 3. Loop box (US test bench "phone line")

Two corded phones are wired **in series** with a DC supply. That is enough for them to talk
to each other. There's no ringing, so just pick up both handsets.

```
  12V DC adapter
   (+) ──── R1 100Ω 2W ────●──── Phone A line (RJ11 center pair: red)
                                  Phone A line (RJ11 center pair: green) ──●
                                                                           │
                                  Phone B line (red) ──────────────────────●
   (−) ────────────────────●───── Phone B line (green)

  R1 limits the current to ~120 mA if the wires short. Typical loop current with both phones off-hook is 20–40 mA.
  If the phones are too quiet or won't power up, use a 24 V adapter and R1 = 330 Ω 2W.
```

- Build it from **two RJ11 line cords** with one end cut off. Use only the two center wires
  (red/green, or the middle pair if the cord uses other colors).
- Mount it on a small piece of perfboard using a screw-terminal barrel-jack adapter.
- Polarity doesn't matter for modern phones (they contain a bridge rectifier).

## 4. Find the handset pinout (do this before soldering the taps)

1. Unplug the handset cord. Measure DC resistance with the multimeter between the pins
   of the **handset end**:
   - **Earpiece pair:** about 100–300 Ω (steady reading).
   - **Microphone pair:** about 1 kΩ to open/erratic (it's an electret mic plus an amplifier).
2. During a call on the loop box, measure DC volts on the base-side pins. The mic pair
   shows a few volts of DC bias. The earpiece pair shows about 0 V DC.
3. **Spliced-cord gotcha:** coiled cords are wired mirror-image, so after your splice the
   mic pair may come out with reversed polarity. If the far end can't hear you through
   Phone B, swap the two mic wires on CORD-B at the board.

## 5. Bring-up checks

```
arecord -l                                # find UCA222 card number
arecord -D plughw:1,0 -c 2 -r 48000 -f S16_LE -V stereo /dev/null   # live VU meter
```

- S1 = HANDSET. Talk into Phone A: **L** should move strongly, R only a little (that's sidetone).
- Talk into Phone B: **R** should move strongly.
- S1 = CELL. Play audio on the cell phone: **L** moves. Speak into the earbud mic: **R** moves.
- With nobody talking, there should be no audible 60 Hz hum. If there is, check that no wire crosses the isolation gap.
