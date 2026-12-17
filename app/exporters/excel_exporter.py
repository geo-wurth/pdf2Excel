"""Excel (.xlsx) exporter conforming strictly to the requested schema."""
from typing import List, Union
import io
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from app.core.config import config
from app.core.models import ExtractedQuestion


class ExcelExporter:
    """Exports extracted questions to a clean, strictly formatted .xlsx spreadsheet."""

    def __init__(self, headers: List[str] = None):
        self.headers = headers or config.EXCEL_HEADERS

    def export(self, questions: List[ExtractedQuestion], destination: Union[str, Path, io.BytesIO]) -> None:
        """Exports questions to destination filepath or BytesIO buffer."""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Questions"

        # Define Styles
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        thin_side = Side(border_style="thin", color="D9D9D9")
        thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

        data_alignment_left = Alignment(horizontal="left", vertical="center", wrap_text=True)
        data_alignment_center = Alignment(horizontal="center", vertical="center")

        # Write Header Row
        ws.append(self.headers)
        ws.row_dimensions[1].height = 28

        for col_idx in range(1, len(self.headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        # Write Data Rows
        for row_idx, q in enumerate(questions, start=2):
            row_data = q.to_excel_row()
            ws.append(row_data)
            ws.row_dimensions[row_idx].height = 30

            for col_idx, val in enumerate(row_data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.border = thin_border

                # Center align Type, Correct Answer, Time in seconds, Question Number
                header_name = self.headers[col_idx - 1]
                if header_name in ["Question Type", "Correct Answer", "Time in seconds", "Question Number"]:
                    cell.alignment = data_alignment_center
                else:
                    cell.alignment = data_alignment_left

        # Adjust Column Widths
        column_widths = {
            "Question Text": 50,
            "Question Type": 18,
            "Option 1": 35,
            "Option 2": 35,
            "Option 3": 35,
            "Option 4": 35,
            "Option 5": 35,
            "Correct Answer": 16,
            "Time in seconds": 16,
            "Question Number": 16,
        }

        for col_idx, col_name in enumerate(self.headers, start=1):
            letter = get_column_letter(col_idx)
            ws.column_dimensions[letter].width = column_widths.get(col_name, 20)

        # Freeze header row
        ws.freeze_panes = "A2"

        # Save workbook
        if isinstance(destination, (str, Path)):
            destination_path = Path(destination)
            destination_path.parent.mkdir(parents=True, exist_ok=True)
            wb.save(str(destination_path))
        else:
            wb.save(destination)
