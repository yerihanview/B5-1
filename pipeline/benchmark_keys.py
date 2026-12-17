"""Measure KEYS enumeration, CLI formatting, and buffered output separately."""

from math import ceil
import os
import platform
import tempfile
from time import perf_counter_ns

from miniredis.cli import format_bulk_array
from miniredis.engine import MiniRedis


KEY_COUNT = 100_000
WARMUP = 5
SAMPLES = 30


def write_lines(sink, lines):
    """Use the REPL's per-line writes and final flush."""
    for line in lines:
        sink.write(line + "\n")
    sink.flush()


def main():
    """Print phase latency percentiles for a fixed ASCII workload."""
    redis = MiniRedis()
    for index in range(KEY_COUNT):
        redis.set(f"key:{index:06d}", "v")

    phases = ("enumeration", "formatting", "devnull write", "file write")
    timings = [[], [], [], []]
    with open(os.devnull, "w", encoding="utf-8", newline="\n") as discard:
        with tempfile.TemporaryFile(
            mode="w+", encoding="utf-8", newline="\n", dir="."
        ) as output:
            for iteration in range(WARMUP + SAMPLES):
                output.seek(0)
                output.truncate()
                start = perf_counter_ns()
                keys = redis.keys()
                enumerated = perf_counter_ns()
                lines = format_bulk_array(keys)
                formatted = perf_counter_ns()
                write_lines(discard, lines)
                discarded = perf_counter_ns()
                write_lines(output, lines)
                written = perf_counter_ns()
                if iteration >= WARMUP:
                    marks = (start, enumerated, formatted, discarded, written)
                    for phase, begin, end in zip(timings, marks, marks[1:]):
                        phase.append((end - begin) / 1_000_000)
                del keys, lines
            print(f"Output: {output.tell():,} bytes, {KEY_COUNT:,} lines")
    print(f"Python {platform.python_version()} / {platform.system()} {platform.machine()}")
    print(f"{WARMUP} warm-ups, {SAMPLES} samples per phase")
    print("| Phase | p50 (ms) | p95 (ms) | p99 (ms) |")
    print("|---|---:|---:|---:|")
    for phase, values in zip(phases, timings):
        values.sort()
        p50, p95, p99 = (values[ceil(q * len(values)) - 1] for q in (0.50, 0.95, 0.99))
        print(f"| {phase} | {p50:.2f} | {p95:.2f} | {p99:.2f} |")


if __name__ == "__main__":
    main()
