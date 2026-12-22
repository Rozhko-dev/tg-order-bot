from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

COLUMNS: list[tuple[str, int]] = [
    ("№ заявки", 12),
    ("Дата створення", 20),
    ("Статус", 15),
    ("Клієнт", 22),
    ("Телефон", 18),
    ("Username", 18),
    ("Telegram ID", 15),
    ("Послуга", 34),
    ("Коментар", 42),
]

HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Calibri", size=11)
ALT_ROW_FILL = PatternFill(start_color="F5F8FC", end_color="F5F8FC", fill_type="solid")

THIN_SIDE = Side(border_style="thin", color="D9E1EC")
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)


def generate_orders_excel(
    orders: list[dict[str, Any]],
    output_path: str | Path,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Заявки"

    headers = [title for title, _ in COLUMNS]
    ws.append(headers)
    ws.row_dimensions[1].height = 24

    for col_idx, (_, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = CELL_BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    for row_idx, order in enumerate(orders, start=2):
        username = order.get("username")
        formatted_username = f"@{username}" if username else "—"
        comment = order.get("comment") or "—"

        values = [
            f"#{order['id']}",
            order.get("created_at") or "",
            order.get("status") or "",
            order.get("client_name") or "",
            str(order.get("phone") or ""),
            formatted_username,
            order.get("user_id") or "",
            order.get("service") or "",
            comment,
        ]
        ws.append(values)

        is_alt = row_idx % 2 == 1
        for col_idx in range(1, len(COLUMNS) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = BODY_FONT
            cell.border = CELL_BORDER
            horizontal = "center" if col_idx in (1, 2, 3, 7) else "left"
            cell.alignment = Alignment(
                horizontal=horizontal,
                vertical="top",
                wrap_text=True,
            )
            if is_alt:
                cell.fill = ALT_ROW_FILL

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{max(ws.max_row, 1)}"

    wb.save(path)
    return path
