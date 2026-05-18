from __future__ import annotations

from dataclasses import dataclass

from app.services.benchmark_service import BenchmarkResult, BenchmarkService
from app.services.optimizer_service import CleanupResult, OptimizerService
from app.services.system_models import ProcessInfo, SystemSnapshot
from app.services.system_service import SystemService


@dataclass(slots=True)
class SystemControlModule:
    system: SystemService
    optimizer: OptimizerService
    benchmark: BenchmarkService

    def overview(self) -> SystemSnapshot:
        return self.system.snapshot()

    def task_manager(self) -> list[ProcessInfo]:
        return self.system.processes()

    def optimize(self) -> CleanupResult:
        return self.optimizer.clean_temp()

    def benchmark_pc(self) -> BenchmarkResult:
        return self.benchmark.run()
