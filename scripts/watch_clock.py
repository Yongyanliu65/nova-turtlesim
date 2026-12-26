#!/usr/bin/env python3
"""Flag wall-clock jumps relative to monotonic time during an experiment."""
import time

previous_wall = time.time_ns()
previous_monotonic = time.monotonic_ns()
print("Monitoring wall vs monotonic clock; Ctrl+C to stop.", flush=True)
try:
    while True:
        time.sleep(0.1)
        wall, monotonic = time.time_ns(), time.monotonic_ns()
        error = ((wall - previous_wall) - (monotonic - previous_monotonic)) / 1e6
        if abs(error) >= 100:
            print(f"Clock-step candidate: {time.strftime('%Y-%m-%d %H:%M:%S')} "
                  f"wall-minus-monotonic increment = {error:.3f} ms", flush=True)
        previous_wall, previous_monotonic = wall, monotonic
except KeyboardInterrupt:
    print("Clock monitoring stopped.", flush=True)
