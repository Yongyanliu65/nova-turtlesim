#!/usr/bin/env python3
"""Monitor wall-clock changes relative to monotonic time."""

import time
from datetime import datetime

def log(message):
    print(
        f"[{datetime.now().astimezone().isoformat()}] {message}",
        flush=True
    )

start = time.monotonic_ns()
previous_wall = time.time_ns()
previous_mono = time.monotonic_ns()
last_heartbeat = previous_mono

samples = 0
anomalies = 0
max_error = 0.0

log("Clock monitoring started")

try:
    while True:
        time.sleep(0.1)

        wall = time.time_ns()
        mono = time.monotonic_ns()

        error = (
            (wall - previous_wall)
            - (mono - previous_mono)
        ) / 1e6

        samples += 1
        max_error = max(max_error, abs(error))

        if abs(error) >= 10:
            anomalies += 1
            log(f"CLOCK STEP CANDIDATE: {error:+.3f} ms")

        if mono - last_heartbeat >= 5_000_000_000:
            elapsed = (mono - start) / 1e9
            log(
                f"Heartbeat | elapsed={elapsed:.1f}s | "
                f"samples={samples} | anomalies={anomalies} | "
                f"max_error={max_error:.3f} ms"
            )
            last_heartbeat = mono

        previous_wall = wall
        previous_mono = mono

except KeyboardInterrupt:
    elapsed = (time.monotonic_ns() - start) / 1e9
    log(
        f"Monitoring stopped | duration={elapsed:.2f}s | "
        f"samples={samples} | anomalies={anomalies} | "
        f"max_error={max_error:.3f} ms"
    )
