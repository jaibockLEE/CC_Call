# CC_Call — Parts by Phase (v0.2)

Buy one phase at a time. Each phase ends with a test, so money is only spent once the previous step works.
Prices are rough US estimates (late 2026). **Check stock at your Micro Center.**
MC = Micro Center. Mouser = one small online order (Micro Center usually doesn't stock audio transformers or film capacitors).

| Phase | Goal | This phase | Running total |
|---|---|---|---|
| 1 | PC software test | $0 | $0 |
| 2 | Pi + Bluetooth cell input | ~$112 (+ headset if you don't own one) | ~$112 |
| 3 | Add the screen | ~$60 (+$15–30 optional) | ~$172 |
| 4 | Landline tap board (UCA222 arrives here) | ~$141 + ~$110 tools (+$28 if wired cell) | ~$313 |
| 5 | Ready for Seoul | ~$31 | ~$344 |

Running totals leave out optional items and the one-time tools.

---

## Phase 1 — PC software test (nothing to buy)

**Goal:** Korean captions on your Windows PC with no new hardware. Start with a mic and WAV files. Then pair your phone with **Windows Phone Link**, take a real call on the PC, and caption the PC's sound output (loopback capture).
**Done when:** a real phone call shows captions on the PC with under 1 s of delay.
**Already have:** your PC, any mic, and Phone Link (built into Windows). A desktop's blue rear line-in jack also works.

## Phase 2 — Pi + Bluetooth cell input (headless)

**Goal:** the software running on a Raspberry Pi 5 with no screen. Your cell phone pairs with the Pi over Bluetooth as a hands-free device, like a car kit. Call audio arrives digitally, so **no audio interface is needed yet**. You watch the captions from your PC over the network.
**Done when:** the phone pairs with the Pi, and a 10-minute call is captioned in real time while you talk and listen through the headset.
**Note:** over Bluetooth the call moves off the phone to the Pi, so you hear and talk through a USB headset or speakerphone on the Pi. Any USB headset you already own works.

| Item | Qty | ~Price | Where | Notes |
|---|---|---|---|---|
| Raspberry Pi 5, **4 GB** | 1 | $85+ | MC | Needed for the Whisper hybrid engine (~600 MB of models). A 1 GB Pi ($45) runs only SenseVoice |
| Raspberry Pi 27 W USB-C power supply | 1 | $12 | MC | 100–240 V |
| Raspberry Pi 5 Active Cooler | 1 | $5 | MC | |
| microSD card, 32–64 GB, A1 or A2 | 1 | $6–12 | MC | A1 is fine; buy a name brand (SanDisk, Samsung, Kingston) |
| Micro-HDMI → HDMI cable *(optional)* | 1 | $7 | MC | Only for first-boot troubleshooting |
| USB headset with mic, or USB speakerphone *(skip if you own one)* | 1 | $15–60 | MC | You talk and listen through this during Bluetooth calls |
| USB Bluetooth dongle *(only if needed)* | 1 | $10–15 | MC | Fallback if the Pi's built-in Bluetooth has call-audio problems |

## Phase 3 — Add the screen (standalone box)

**Goal:** the Pi boots straight into a fullscreen caption display. No PC needed.
**Done when:** captions are readable at arm's length, and the box starts by itself when plugged in.
**Reuse:** everything from Phases 1–2. The input is still the cell phone.

| Item | Qty | ~Price | Where | Notes |
|---|---|---|---|---|
| Raspberry Pi Touch Display 2, 7" | 1 | $60 | MC | One ribbon cable, powered from the Pi. Budget option: 5" at $40 |
| Stand or case for Touch Display 2 *(optional)* | 1 | $15–30 | MC / Amazon | Or 3D-print one later |

## Phase 4 — Landline tap board

**Goal:** a test bench plus the tap board, so captions come from a corded phone's handset cord.
**Done when:** all the level checks in `SCHEMATIC.md` §5 pass, and speech into Phone A shows up as captions on the screen.
**Reuse:** the Pi and the screen.

**Audio input**

| Item | Qty | ~Price | Notes |
|---|---|---|---|
| Behringer UCA222 new, or a used UCA202 | 1 | $30 / $15–20 | Turns the tap board's analog signal into digital audio for the Pi |
| 2× RCA male ↔ 3.5 mm stereo cable | 1 | $5 | Cut off the 3.5 mm end and solder the RCA leads to the board |

**Test bench (MC)**

| Item | Qty | ~Price | Notes |
|---|---|---|---|
| Basic corded phone with detachable coiled handset cord | 2 | $12–20 ea | Phone B = grandparents' phone, Phone A = caller |
| Spare coiled handset cord (4P4C) | 1 | $5 | Cut in half for the pass-through |
| 4P4C handset cord coupler | 1 | $3 | |
| RJ11 line cord, 6–7 ft | 2 | $3–4 ea | Cut for the loop box |
| 12 V DC 1 A wall adapter, 2.1 mm | 1 | $10 | |
| 2.1 mm barrel → screw-terminal adapter | 1 | $3 | |

**Wired cell pass-through (MC), only if Bluetooth falls short (~$28)**

| Item | Qty | ~Price | Notes |
|---|---|---|---|
| USB-C → 3.5 mm adapter with mic support | 1 | $9–15 | Apple or Samsung branded. Lightning for iPhone ≤14 |
| Wired earbuds with inline mic (TRRS) | 1 | $10 | |
| 3.5 mm TRRS (4-pole) male–female extension | 1 | $6 | Must be 4-pole. Cut in half |

**Tap board components (one Mouser order, ~$25 with shipping)**

| Item | Qty | Suggested part |
|---|---|---|
| 600:600 Ω audio transformer, through-hole | 5 | Xicon 42TL013-RC (check the isolation rating) |
| 1 µF film capacitor, 100 V | 6 | WIMA MKS2 / Kemet R82 |
| 1N4148 diode | 10 | |
| 2.2 kΩ / 10 kΩ / 1 kΩ ¼ W resistors | 10 / 10 / 5 | |
| 10 kΩ trimmer pot | 3 | Bourns 3362P |
| DPDT toggle switch | 1 | also at MC |
| 100 Ω 2 W resistor | 2 | loop box |

**Board and wiring (MC):** 2× perfboard ($5), 22 AWG solid hookup wire ($10), heat-shrink assortment ($6).

**Tools, one-time (~$110, MC):** Pinecil V2 ($26, needs a ≥45 W USB-C PD charger; alternative Weller WLC100 ~$45), 63/37 rosin-core solder 0.031" ($10), flux pen ($8), brass-wool tip cleaner ($8), **digital multimeter** ($15–25, required for the pinout), flush cutters + wire strippers ($15), helping hands ($10), desoldering braid ($5).

## Phase 5 — Ready for Seoul

**Goal:** a box that survives the trip and runs on Korean power.
**Done when:** the box is closed up, runs from a Korean outlet, and has a backup card.

| Item | Qty | ~Price | Where | Notes |
|---|---|---|---|---|
| Project box or enclosure | 1 | $8–15 | MC | Or 3D-print one that holds the screen |
| Type C/F plug adapter (US → Korea) | 1 | $5 | MC / Amazon | The Pi supply already accepts 100–240 V |
| Spare microSD with a backup image | 1 | $8–12 | MC | Family can swap it in if the card fails |
| Spare 4P4C coupler + coiled handset cord | 1 | $8 | MC | Handset cords wear out |

---

## Options considered

**Compute:** Pi 5 1 GB ($45, chosen) · Pi 4 1 GB ($35) · used mini PC ($60–100, needed later for Whisper or translation) · old Android phone ($0–40, mono input, app work) · Pi 5 2 GB / 4 GB ($77.50 / $85+, not needed).

**Display:** Touch Display 2 7" ($60, chosen) · Touch Display 2 5" ($40, budget) · generic 7" HDMI + USB touch ($30–45, extra cables, drivers vary) · 3.5" SPI TFT ($15–20, too small).

**Ways to cut cost:** choose the 5" display (−$20), skip the optional items, and build only the handset half of the tap board first (−$16).
