from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.di import ServiceContainer
from app.services.benchmark_service import BenchmarkService
from app.services.optimizer_service import OptimizerService
from app.services.system_service import SystemService
from app.ui.widgets import PageHeader, Toolbar, square_button
from app.ui.workers import Worker


class SystemPage(QWidget):
    def __init__(self, container: ServiceContainer) -> None:
        super().__init__()
        self._system = container.resolve(SystemService)
        self._optimizer = container.resolve(OptimizerService)
        self._benchmark = container.resolve(BenchmarkService)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        layout.addWidget(PageHeader("Система", "Процессы, службы, порты, автозагрузка, драйверы и диагностика."))

        toolbar = Toolbar()
        refresh = square_button("Обновить")
        refresh.clicked.connect(self.refresh_all)
        clean = square_button("Temp clean", "SecondaryButton")
        clean.clicked.connect(self._clean_temp)
        benchmark = square_button("Benchmark", "SecondaryButton")
        benchmark.clicked.connect(self._benchmark_pc)
        toolbar.layout.addWidget(refresh)
        toolbar.layout.addWidget(clean)
        toolbar.layout.addWidget(benchmark)
        layout.addWidget(toolbar)

        self._tabs = QTabWidget()
        self._process_table = self._table(["PID", "Name", "User", "CPU %", "RAM MB", "Status"])
        self._service_table = self._table(["Name", "Display", "Status", "Start"])
        self._port_table = self._table(["Local", "Remote", "Status", "PID"])
        self._startup_table = self._table(["Name", "Command", "Location"])
        self._driver_table = self._table(["Device", "Version", "Manufacturer"])
        self._diagnostics = QLabel("")
        self._diagnostics.setObjectName("PanelText")
        self._diagnostics.setWordWrap(True)

        process_page = QWidget()
        process_layout = QVBoxLayout(process_page)
        kill = QPushButton("Завершить выбранный процесс")
        kill.setObjectName("DangerButton")
        kill.clicked.connect(self._kill_selected_process)
        process_layout.addWidget(self._process_table)
        process_layout.addWidget(kill)

        diagnostics_page = QWidget()
        diagnostics_layout = QVBoxLayout(diagnostics_page)
        diagnostics_layout.addWidget(self._diagnostics)
        diagnostics_layout.addStretch(1)

        self._tabs.addTab(process_page, "Процессы")
        self._tabs.addTab(self._service_table, "Службы")
        self._tabs.addTab(self._port_table, "Порты")
        self._tabs.addTab(self._startup_table, "Автозагрузка")
        self._tabs.addTab(self._driver_table, "Драйверы")
        self._tabs.addTab(diagnostics_page, "Диагностика")
        layout.addWidget(self._tabs, 1)
        self.refresh_all()

    def _table(self, headers: list[str]) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSortingEnabled(True)
        return table

    def refresh_all(self) -> None:
        self._load_processes()
        self._load_services()
        self._load_ports()
        self._load_startup()
        self._load_drivers()
        self._diagnostics.setText("\n".join(self._system.snapshot().diagnostics))

    def _set_rows(self, table: QTableWidget, rows: list[list[object]]) -> None:
        table.setSortingEnabled(False)
        table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for col_index, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                item.setData(Qt.ItemDataRole.UserRole, value)
                table.setItem(row_index, col_index, item)
        table.setSortingEnabled(True)

    def _load_processes(self) -> None:
        rows = [
            [p.pid, p.name, p.username, p.cpu_percent, p.memory_mb, p.status]
            for p in self._system.processes(limit=350)
        ]
        self._set_rows(self._process_table, rows)

    def _load_services(self) -> None:
        rows = [[s.name, s.display_name, s.status, s.start_type] for s in self._system.services()]
        self._set_rows(self._service_table, rows)

    def _load_ports(self) -> None:
        rows = [[p.local_address, p.remote_address, p.status, p.pid or ""] for p in self._system.ports()]
        self._set_rows(self._port_table, rows)

    def _load_startup(self) -> None:
        rows = [[a["name"], a["command"], a["location"]] for a in self._system.startup_apps()]
        self._set_rows(self._startup_table, rows)

    def _load_drivers(self) -> None:
        rows = [
            [d.get("DeviceName", ""), d.get("DriverVersion", ""), d.get("Manufacturer", "")]
            for d in self._system.drivers()
        ]
        self._set_rows(self._driver_table, rows)

    def _kill_selected_process(self) -> None:
        row = self._process_table.currentRow()
        if row < 0:
            return
        pid_item = self._process_table.item(row, 0)
        if pid_item is None:
            return
        pid = int(pid_item.text())
        if self._system.kill_process(pid):
            self._load_processes()
        else:
            QMessageBox.warning(self, "Process control", "Процесс не завершен. Проверьте sandbox/permissions.")

    def _clean_temp(self) -> None:
        worker = Worker(self._optimizer.clean_temp)
        worker.signals.result.connect(
            lambda result: QMessageBox.information(
                self,
                "Temp clean",
                (
                    f"Scanned: {result.scanned_files}\n"
                    f"Deleted: {result.deleted_files}\n"
                    f"Potential reclaimed: {result.reclaimed_bytes / (1024**2):.1f} MB\n"
                    f"Sandbox: {result.sandboxed}"
                ),
            )
        )
        worker.signals.error.connect(lambda error: QMessageBox.critical(self, "Temp clean", error))
        from PySide6.QtCore import QThreadPool

        QThreadPool.globalInstance().start(worker)

    def _benchmark_pc(self) -> None:
        worker = Worker(self._benchmark.run)
        worker.signals.result.connect(
            lambda result: QMessageBox.information(
                self,
                "Benchmark",
                (
                    f"CPU score: {result.cpu_score}\n"
                    f"Disk write: {result.disk_write_mb_s} MB/s\n"
                    f"Duration: {result.duration_seconds:.2f}s"
                ),
            )
        )
        worker.signals.error.connect(lambda error: QMessageBox.critical(self, "Benchmark", error))
        from PySide6.QtCore import QThreadPool

        QThreadPool.globalInstance().start(worker)
