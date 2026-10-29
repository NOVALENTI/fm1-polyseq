# FM-1 Polyphonic Sequencer — Embedded C Prototype

A hardware-oriented **C99** polyphonic sequencer and audio-system prototype targeting the M-VAVE FM-1 synthesizer (JieLi AC7911B8 architecture).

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

## Engineering focus
This project explores constrained software design: fixed memory allocation, note scheduling, clock/event queues, hardware abstraction, and testable embedded logic.

## Hardware safety — read first
**Do not flash this code onto an M-VAVE FM-1 device.** Code comments identify unresolved USB-MIDI firmware-recovery integration and the risk of locking a device. Host simulation is the appropriate demonstration path until a safe rollback route is independently verified.

## Status
**Engineering prototype**, not a finished commercial firmware release or validated hardware upgrade.
