# FM-1 Polyphonic Sequencer — Embedded Audio Engineering

**[Try the interactive browser application](https://novalenti-workbench.onrender.com/#sequencer)** — no installation required. This browser implementation complements the repository's original software.


A hardware-oriented **C99** polyphonic sequencer and audio-system implementation targeting the M-VAVE FM-1 synthesizer (JieLi AC7911B8 architecture).

**Created by Valentino Herrera** · C99 · Embedded systems · MIDI · Audio software · Testing

## Highlights
- Polyphonic 16-step sequencing with note timing, velocity, gate and swing.
- Fixed-size state and event queues in the sequencer's real-time path.
- Hardware abstraction for buttons, LEDs and shift registers.
- MIDI event handling, host-side audio simulation and test modules.

## Local host build
The repository supports host-side simulation separate from flashing a physical device:

```bash
make host
```

See `Makefile` and `tests/` for other host checks. Hardware toolchains and board integration are not bundled.

## Timing budget analysis

```bash
python tools/timing_budget.py --bpm 120 --polyphony 6 --gate 80
```

Calculates idealized sixteenth-note timing, gate duration, audio block duration, event throughput and queue capacity assumptions. This is a host-side analytical model, not a measured hardware benchmark.

## Engineering focus
This project explores constrained software design: fixed memory allocation, note scheduling, clock/event queues, hardware abstraction, and testable embedded logic.

## Hardware safety — read first
**Do not flash this code onto an M-VAVE FM-1 device.** Code comments identify unresolved USB-MIDI firmware-recovery integration and the risk of locking a device. Host simulation is the appropriate demonstration path until a safe rollback route is independently verified.

## Status
Host-side development; physical device compatibility and safe flashing are not validated.
