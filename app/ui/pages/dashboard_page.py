from __future__ import annotations

from datetime import timedelta

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QGridLayout, QLabel, QVBoxLayout, QWidget

from app.core.di import ServiceContainer
from app.core.events import EventBus
from app.services.system_service import SystemService
from app.ui.widgets import MetricCard, PageHeader


class DashboardPage(QWidget):
    def __init__(self, container: ServiceContainer) -> None:
        super().__init__()
        self._system = container.resolve(SystemService)
        self._event_bus = container.resolve(EventBus)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(18)
        layout.addWidget(PageHeader("Панель управления", "Краткое состояние компьютера и здоровья системы."))

        grid = QGridLayout()
        grid.setSpacing(12)
        self._cpu = MetricCard("CPU", "0%")
        self._ram = MetricCard("RAM", "0%")
        self._disk = MetricCard("Диски", "0%")
        self._net = MetricCard("Сеть", "0 MB")
        self._health = MetricCard("PC Health", "100")
        self._uptime = MetricCard("Uptime", "0:00:00")
        for index, card in enumerate([self._cpu, self._ram, self._disk, self._net, self._health, self._uptime]):
            grid.addWidget(card, index // 3, index % 3)
        layout.addLayout(grid)

        self._diagnostics = QLabel("")
        self._diagnostics.setObjectName("PanelText")
        self._diagnostics.setWordWrap(True)
        layout.addWidget(self._diagnostics)
        layout.addStretch(1)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(2_000)
        self.refresh()

    def refresh(self) -> None:
        snapshot = self._system.snapshot()
        max_disk = max((disk.percent for disk in snapshot.disks), default=0.0)
        self._cpu.set_value(f"{snapshot.cpu_percent:.0f}%", f"{snapshot.cpu_count} потоков")
        self._ram.set_value(f"{snapshot.ram_percent:.0f}%", f"{snapshot.ram_used_gb}/{snapshot.ram_total_gb} GB")
        self._disk.set_value(f"{max_disk:.0f}%", f"{len(snapshot.disks)} устройств")
        net_mb = (snapshot.network.bytes_recv + snapshot.network.bytes_sent) / (1024**2)
        self._net.set_value(f"{net_mb:.0f} MB", "суммарный трафик")
        self._health.set_value(str(snapshot.health_score), "оценка 0-100")
        self._uptime.set_value(str(timedelta(seconds=int(snapshot.uptime_seconds))), "с момента запуска ОС")
        self._diagnostics.setText("\n".join(snapshot.diagnostics))
        self._event_bus.publish("system.snapshot", health_score=snapshot.health_score)
