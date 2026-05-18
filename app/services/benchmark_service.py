from __future__ import annotations

import math
import os
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path


def _prime_count(limit: int) -> int:
    count = 0
    for value in range(2, limit):
        root = int(math.sqrt(value))
        for divisor in range(2, root + 1):
            if value % divisor == 0:
                break
        else:
            count += 1
    return count


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    cpu_score: int
    disk_write_mb_s: float
    duration_seconds: float


class BenchmarkService:
    """Small benchmark suitable for weak PCs."""

    def run(self) -> BenchmarkResult:
        start = time.perf_counter()
        workers = max(1, min(4, os.cpu_count() or 1))
        with ProcessPoolExecutor(max_workers=workers) as pool:
            counts = list(pool.map(_prime_count, [12_000] * workers))
        cpu_duration = max(time.perf_counter() - start, 0.001)
        cpu_score = int(sum(counts) / cpu_duration)
        write_speed = self._disk_write_speed()
        return BenchmarkResult(cpu_score=cpu_score, disk_write_mb_s=write_speed, duration_seconds=time.perf_counter() - start)

    def _disk_write_speed(self) -> float:
        payload = b"0" * (1024 * 1024)
        target = Path(tempfile.gettempdir()) / "fthp_benchmark.bin"
        start = time.perf_counter()
        try:
            with target.open("wb") as file:
                for _ in range(16):
                    file.write(payload)
            duration = max(time.perf_counter() - start, 0.001)
            return round(16 / duration, 2)
        finally:
            target.unlink(missing_ok=True)
