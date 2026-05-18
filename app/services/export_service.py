from __future__ import annotations

from datetime import datetime
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.core.paths import AppPaths


class ExportService:
    """Export text artifacts to PDF and DOCX."""

    def __init__(self, paths: AppPaths) -> None:
        self._paths = paths

    def export_docx(self, title: str, body: str) -> Path:
        path = self._target_path(title, "docx")
        document = Document()
        document.add_heading(title or "FTHP Export", level=1)
        for paragraph in body.splitlines() or [""]:
            document.add_paragraph(paragraph)
        document.save(path)
        return path

    def export_pdf(self, title: str, body: str) -> Path:
        path = self._target_path(title, "pdf")
        pdf = canvas.Canvas(str(path), pagesize=A4)
        width, height = A4
        y = height - 60
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(50, y, (title or "FTHP Export")[:90])
        y -= 30
        pdf.setFont("Helvetica", 10)
        for line in body.splitlines() or [""]:
            for chunk in self._wrap(line, 100):
                if y < 50:
                    pdf.showPage()
                    pdf.setFont("Helvetica", 10)
                    y = height - 50
                pdf.drawString(50, y, chunk)
                y -= 14
        pdf.save()
        return path

    def _target_path(self, title: str, suffix: str) -> Path:
        safe = "".join(ch for ch in (title or "export") if ch.isalnum() or ch in (" ", "-", "_")).strip()
        safe = safe.replace(" ", "_")[:60] or "export"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._paths.exports_dir.mkdir(parents=True, exist_ok=True)
        return self._paths.exports_dir / f"{safe}_{stamp}.{suffix}"

    def _wrap(self, text: str, width: int) -> list[str]:
        if len(text) <= width:
            return [text]
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            if len(current) + len(word) + 1 > width:
                lines.append(current)
                current = word
            else:
                current = f"{current} {word}".strip()
        if current:
            lines.append(current)
        return lines or [text[:width]]
