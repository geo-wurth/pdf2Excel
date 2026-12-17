"""Processing report generator supporting Markdown and JSON formats."""
from pathlib import Path
from typing import Union
import io
from app.core.models import ExtractionReport


class ReportExporter:
    """Exports extraction audit reports to Markdown (.md) and JSON (.json)."""

    def export_markdown(self, report: ExtractionReport, destination: Union[str, Path, io.StringIO]) -> None:
        content = report.to_markdown()
        if isinstance(destination, (str, Path)):
            p = Path(destination)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        else:
            destination.write(content)

    def export_json(self, report: ExtractionReport, destination: Union[str, Path, io.StringIO]) -> None:
        content = report.to_json(indent=2)
        if isinstance(destination, (str, Path)):
            p = Path(destination)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        else:
            destination.write(content)
