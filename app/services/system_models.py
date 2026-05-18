from __future__ import annotations

from pydantic import BaseModel, Field


class DiskInfo(BaseModel):
    device: str
    mountpoint: str
    filesystem: str
    total_gb: float
    used_gb: float
    free_gb: float
    percent: float


class NetworkInfo(BaseModel):
    bytes_sent: int
    bytes_recv: int
    packets_sent: int
    packets_recv: int


class BatteryInfo(BaseModel):
    percent: float | None = None
    plugged: bool | None = None
    seconds_left: int | None = None


class ProcessInfo(BaseModel):
    pid: int
    name: str = ""
    username: str = ""
    status: str = ""
    cpu_percent: float = 0.0
    memory_mb: float = 0.0
    executable: str = ""


class ServiceInfo(BaseModel):
    name: str
    display_name: str = ""
    status: str = ""
    start_type: str = ""


class PortInfo(BaseModel):
    local_address: str
    remote_address: str = ""
    status: str = ""
    pid: int | None = None


class SystemSnapshot(BaseModel):
    cpu_percent: float = 0.0
    cpu_count: int = 0
    ram_percent: float = 0.0
    ram_total_gb: float = 0.0
    ram_used_gb: float = 0.0
    gpu: list[dict[str, object]] = Field(default_factory=list)
    temperatures: dict[str, float] = Field(default_factory=dict)
    disks: list[DiskInfo] = Field(default_factory=list)
    network: NetworkInfo
    battery: BatteryInfo = Field(default_factory=BatteryInfo)
    uptime_seconds: float = 0.0
    boot_time: float = 0.0
    health_score: int = 100
    diagnostics: list[str] = Field(default_factory=list)
