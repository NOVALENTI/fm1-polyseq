# FM-1 Polyseq

A polyphonic step sequencer in C99 for a small synthesizer chip, written to run with no memory allocation and tested on an ordinary computer.

[![FM-1 Polyseq step grid in the browser](https://raw.githubusercontent.com/NOVALENTI/NOVALENTI/main/workbench/img/sequencer.png)](https://novalenti-workbench.onrender.com/#sequencer)

**[Play the browser version](https://novalenti-workbench.onrender.com/#sequencer)**, a hub of eight instruments you can swap mid-beat. It is a separate program written with Web Audio. This repository is the embedded code.

> [!WARNING]
> **Don’t flash this onto an M-VAVE FM-1.** USB recovery is unfinished and could lock the device. It has only been tested on a computer.

## What’s inside

| Part | What it does |
| --- | --- |
| `sequencer.c` | Sixteen steps of up to six notes, with velocity, gate and swing |
| `audio_core.c` | Takes timed events from the sequencer and renders audio blocks |
| `hal_shift_register.c` | Buttons and LEDs |
| `fm/` | FM engine: a C99 port of msfa, the engine used in Dexed |
| `tests/` | Host tests, including comparisons with the original C++ engine |

```mermaid
flowchart LR
  A[1 kHz timer] --> B[Sequencer] -->|lock-free queue| C[Audio callback] --> D[FM voices] --> E[Output]
```

## Build and test on your computer

```bash
make host               # builds and runs every host test
make check-no-malloc    # fails if any code allocates memory
python tools/timing_budget.py --bpm 120 --polyphony 6 --gate 80
```

The timing tool is a calculation, not a hardware measurement.

## Decisions worth knowing

- **No memory allocation.** Every buffer has a fixed size, so playback can’t fail halfway through a song.
- **One writer, one reader.** The timer and the audio callback share a queue that needs no lock.
- **Whole numbers in the time-critical path.** Floating-point math is kept to setup.
- **Checked against the source.** Tests run the C port and the original C++ side by side.

## Credits

The FM engine in `fm/` is a port, not original work. It comes from msfa by Google Inc., with changes by Pascal Gauthier for Dexed and portamento by Jean Pierre Cimalando, all under the Apache License 2.0. Test references also include Tunings by Paul Walker, under the MIT License. See [NOTICE](NOTICE) and [LICENSES](LICENSES).

## Rights

Third-party code keeps its own license. For everything else, © 2026 Valentino Herrera, all rights reserved. Contact [valentinoherreraofficial@gmail.com](mailto:valentinoherreraofficial@gmail.com).
