import csv
from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from .audit import log_audit


def csv_export_response(filename: str, headers: list[str], rows: list[list], *, user=None, model_name="Export"):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    log_audit(action="export", model=model_name, after={"format": "csv", "rows": len(rows)}, user=user)
    return response


def xlsx_export_response(
    filename: str,
    sheet_title: str,
    headers: list[str],
    rows: list[list],
    *,
    user=None,
    model_name="Export",
):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]

    header_fill = PatternFill(start_color="16845B", end_color="16845B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.append(headers)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font

    for row in rows:
        ws.append([str(v) if v is not None else "" for v in row])

    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 42)

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    log_audit(action="export", model=model_name, after={"format": "xlsx", "rows": len(rows)}, user=user)

    response = HttpResponse(
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
