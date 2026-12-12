"""Host-side sequencer timing and queue-capacity planning; never accesses hardware."""
import argparse
import json

def budget(bpm, polyphony=6, gate=80, buffer=128, sample_rate=48000):
    if not 30 <= bpm <= 300 or not 1 <= polyphony <= 6 or not 1 <= gate <= 100:
        raise ValueError("BPM 30–300, polyphony 1–6, gate 1–100")
    if buffer <= 0 or sample_rate <= 0:
        raise ValueError("Buffer and sample rate must be positive")
    step_us = 60_000_000 / bpm / 4
    block_us = 1_000_000 * buffer / sample_rate
    return {"bpm": bpm, "step_us": round(step_us, 2),
            "gate_us": round(step_us * gate / 100, 2),
            "audio_block_us": round(block_us, 2),
            "estimated_note_events_per_second": round(2 * polyphony * 1_000_000 / step_us, 2),
            "simultaneous_boundary_events_upper_bound": 2 * polyphony,
            "fifo_slots": 128, "model": "idealized 16th-note clock; not a hardware latency measurement"}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bpm", type=float, required=True)
    p.add_argument("--polyphony", type=int, default=6)
    p.add_argument("--gate", type=float, default=80)
    p.add_argument("--buffer", type=int, default=128)
    p.add_argument("--sample-rate", type=int, default=48000)
    a = p.parse_args()
    try:
        print(json.dumps(budget(a.bpm, a.polyphony, a.gate, a.buffer, a.sample_rate), indent=2))
    except ValueError as e:
        p.error(str(e))

if __name__ == "__main__":
    main()
