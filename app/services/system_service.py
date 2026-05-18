from __future__ import annotations

import json
import logging
import platform
import subprocess
import time
from typing import Any

import psutil

from app.core.permissions import Permission, PermissionManager
from app.services.system_models import (
    BatteryInfo,
    DiskInfo,
    NetworkInfo,
    PortInfo,
    ProcessInfo,
    ServiceInfo,
    SystemSnapshot,
)


logger = logging.getLogger(__name__)


class SystemService:
    """Read and control operating-system resources with permission checks."""

    def __init__(self, permissions: PermissionManager) -> None:
        self._permissions = permissions

    def snapshot(self) -> SystemSnapshot:
        cpu = psutil.cpu_percent(interval=0.05)
        memory = psutil.virtual_memory()
        net = psutil.net_io_counters()
        disks = self.disks()
        diagnostics = self.diagnostics(cpu, memory.percent, disks)
        return SystemSnapshot(
            cpu_percent=cpu,
            cpu_count=psutil.cpu_count(logical=True) or 0,
            ram_percent=memory.percent,
            ram_total_gb=round(memory.total / (1024**3), 2),
            ram_used_gb=round(memory.used / (1024**3), 2),
            gpu=self.gpu_info(),
            temperatures=self.temperatures(),
            disks=disks,
            network=NetworkInfo(
                bytes_sent=net.bytes_sent,
                bytes_recv=net.bytes_recv,
                packets_sent=net.packets_sent,
                packets_recv=net.packets_recv,
            ),
            battery=self.battery(),
            uptime_seconds=time.time() - psutil.boot_time(),
            boot_time=psutil.boot_time(),
            health_score=self.health_score(cpu, memory.percent, disks),
            diagnostics=diagnostics,
        )

    def disks(self) -> list[DiskInfo]:
        result: list[DiskInfo] = []
        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)
            except (PermissionError, OSError):
                continue
            result.append(
                DiskInfo(
                    device=partition.device,
                    mountpoint=partition.mountpoint,
                    filesystem=partition.fstype,
                    total_gb=round(usage.total / (1024**3), 2),
                    used_gb=round(usage.used / (1024**3), 2),
                    free_gb=round(usage.free / (1024**3), 2),
                    percent=usage.percent,
                )
            )
        return result

    def temperatures(self) -> dict[str, float]:
        try:
            sensors = psutil.sensors_temperatures(fahrenheit=False)
        except (AttributeError, OSError):
            return {}
        temps: dict[str, float] = {}
        for group, readings in sensors.items():
            values = [reading.current for reading in readings if reading.current is not None]
            if values:
                temps[group] = round(max(values), 1)
        return temps

    def gpu_info(self) -> list[dict[str, object]]:
        try:
            import GPUtil

            return [
                {
                    "name": gpu.name,
                    "load_percent": round(gpu.load * 100, 1),
                    "memory_percent": round(gpu.memoryUtil * 100, 1),
                    "temperature": gpu.temperature,
                }
                for gpu in GPUtil.getGPUs()
            ]
        except Exception:
            return []

    def battery(self) -> BatteryInfo:
        try:
            battery = psutil.sensors_battery()
            if battery is None:
                return BatteryInfo()
            seconds = None if battery.secsleft < 0 else int(battery.secsleft)
            return BatteryInfo(percent=battery.percent, plugged=battery.power_plugged, seconds_left=seconds)
        except Exception:
            return BatteryInfo()

    def processes(self, limit: int = 500) -> list[ProcessInfo]:
        rows: list[ProcessInfo] = []
        attrs = ["pid", "name", "username", "status", "cpu_percent", "memory_info", "exe"]
        for process in psutil.process_iter(attrs=attrs):
            try:
                info = process.info
                memory_info = info.get("memory_info")
                rows.append(
                    ProcessInfo(
                        pid=int(info.get("pid") or 0),
                        name=str(info.get("name") or ""),
                        username=str(info.get("username") or ""),
                        status=str(info.get("status") or ""),
                        cpu_percent=float(info.get("cpu_percent") or 0.0),
                        memory_mb=round(
                            float(getattr(memory_info, "rss", 0) or 0) / (1024**2),
                            1,
                        ),
                        executable=str(info.get("exe") or ""),
                    )
                )
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        rows.sort(key=lambda item: item.memory_mb, reverse=True)
        return rows[:limit]

    def kill_process(self, pid: int) -> bool:
        if not self._permissions.allowed(Permission.KILL_PROCESS):
            logger.warning("Process kill blocked by permissions: %s", pid)
            return False
        try:
            process = psutil.Process(pid)
            process.terminate()
            try:
                process.wait(timeout=3)
            except psutil.TimeoutExpired:
                process.kill()
            return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
            return False

    def services(self, limit: int = 400) -> list[ServiceInfo]:
        if platform.system().lower() != "windows":
            return []
        result: list[ServiceInfo] = []
        try:
            for service in psutil.win_service_iter():
                try:
                    info = service.as_dict()
                except (psutil.Error, OSError):
                    continue
                result.append(
                    ServiceInfo(
                        name=str(info.get("name", "")),
                        display_name=str(info.get("display_name", "")),
                        status=str(info.get("status", "")),
                        start_type=str(info.get("start_type", "")),
                    )
                )
        except Exception:
            logger.exception("Failed to enumerate Windows services")
        return result[:limit]

    def control_service(self, service_name: str, action: str) -> bool:
        if not self._permissions.allowed(Permission.CONTROL_SERVICE):
            return False
        if platform.system().lower() != "windows":
            return False
        try:
            service = psutil.win_service_get(service_name)
            if action == "start":
                service.start()
            elif action == "stop":
                service.stop()
            elif action == "restart":
                service.stop()
                service.start()
            else:
                return False
            return True
        except Exception:
            logger.exception("Failed to control service %s", service_name)
            return False

    def ports(self, limit: int = 500) -> list[PortInfo]:
        ports: list[PortInfo] = []
        try:
            connections = psutil.net_connections(kind="inet")
        except psutil.AccessDenied:
            connections = []
        for conn in connections[:limit]:
            local = f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else ""
            remote = f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else ""
            ports.append(PortInfo(local_address=local, remote_address=remote, status=conn.status, pid=conn.pid))
        return ports

    def startup_apps(self) -> list[dict[str, str]]:
        if platform.system().lower() != "windows":
            return []
        apps: list[dict[str, str]] = []
        try:
            import winreg

            locations = [
                (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"),
                (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run"),
            ]
            for hive, key_path in locations:
                try:
                    with winreg.OpenKey(hive, key_path) as key:
                        for index in range(winreg.QueryInfoKey(key)[1]):
                            name, command, _ = winreg.EnumValue(key, index)
                            apps.append({"name": name, "command": str(command), "location": key_path})
                except OSError:
                    continue
        except Exception:
            logger.exception("Failed to read startup apps")
        return apps

    def drivers(self, limit: int = 120) -> list[dict[str, Any]]:
        if platform.system().lower() != "windows":
            return []
        command = [
            "powershell",
            "-NoProfile",
            "-Command",
            (
                "Get-CimInstance Win32_PnPSignedDriver | "
                "Select-Object DeviceName,DriverVersion,Manufacturer | "
                f"Select-Object -First {limit} | ConvertTo-Json"
            ),
        ]
        try:
            output = subprocess.check_output(command, timeout=6, text=True, stderr=subprocess.DEVNULL)
            if not output.strip():
                return []
            data = json.loads(output)
            if isinstance(data, dict):
                data = [data]
            return [item for item in data if isinstance(item, dict)]
        except Exception:
            return []

    def diagnostics(
        self,
        cpu_percent: float | None = None,
        ram_percent: float | None = None,
        disks: list[DiskInfo] | None = None,
    ) -> list[str]:
        cpu = cpu_percent if cpu_percent is not None else psutil.cpu_percent(interval=0.05)
        memory = ram_percent if ram_percent is not None else psutil.virtual_memory().percent
        disk_info = disks if disks is not None else self.disks()
        messages: list[str] = []
        if cpu > 85:
            messages.append("Высокая нагрузка CPU. Проверьте фоновые процессы.")
        if memory > 85:
            messages.append("Высокое потребление RAM. Закройте тяжелые приложения.")
        for disk in disk_info:
            if disk.percent > 90:
                messages.append(f"На диске {disk.mountpoint} мало свободного места.")
        if not messages:
            messages.append("Критических проблем не обнаружено.")
        return messages

    def health_score(self, cpu_percent: float, ram_percent: float, disks: list[DiskInfo]) -> int:
        score = 100
        score -= max(0, int(cpu_percent - 70))
        score -= max(0, int(ram_percent - 70))
        for disk in disks:
            score -= max(0, int(disk.percent - 80) // 2)
        return max(0, min(100, score))
