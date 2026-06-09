from pathlib import Path
from typing import Iterable

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

from .models import PriceResult, Product


DEFAULT_PRODUCT_COLUMNS = (
    "\u0442\u043e\u0432\u0430\u0440",
    "product",
    "name",
    "\u043d\u0430\u0437\u0432\u0430\u043d\u0438\u0435",
    "\u043d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435",
)
DEFAULT_TYPE_COLUMNS = ("\u0442\u0438\u043f", "type")
DEFAULT_ID_COLUMNS = ("id", "\u2116", "#", "no", "number", "\u043d\u043e\u043c\u0435\u0440")
RESULT_SHEET_NAME = "prices_results"


def read_products(path: str | Path, product_column: str | None = None) -> list[Product]:
    workbook = load_workbook(path, read_only=False, data_only=True)
    sheet = workbook.active

    if sheet.max_row < 1:
        return []

    first_row = next(sheet.iter_rows(min_row=1, max_row=1), None)
    if first_row is None:
        return []

    header_values = [cell.value for cell in first_row]
    column_index = _detect_product_column(header_values, product_column)
    type_column_index = _detect_type_column(header_values)
    id_column_index = _detect_id_column(header_values)
    has_header = column_index is not None

    if column_index is None:
        column_index = 1
    if id_column_index is None:
        id_column_index = 0

    products: list[Product] = []
    start_row = 2 if has_header else 1

    for row in sheet.iter_rows(min_row=start_row, values_only=False):
        cell = row[column_index - 1] if len(row) >= column_index else None
        value = cell.value if cell else None
        if value is None:
            continue
        if not _has_white_background(cell):
            continue

        product_text = str(value).strip()
        type_text = ""
        if type_column_index:
            type_cell = row[type_column_index - 1] if len(row) >= type_column_index else None
            type_value = type_cell.value if type_cell else None
            type_text = str(type_value).strip() if type_value not in (None, "") else ""

        query = _join_query_parts(product_text, type_text)
        if query:
            product_id = cell.row
            if id_column_index:
                id_cell = row[id_column_index - 1] if len(row) >= id_column_index else None
                id_value = id_cell.value if id_cell else None
                product_id = id_value if id_value not in (None, "") else cell.row

            products.append(Product(row_number=cell.row, product_id=product_id, query=query))

    return products


def write_results(
    input_path: str | Path,
    output_path: str | Path,
    results: Iterable[PriceResult],
) -> None:
    input_path = Path(input_path)
    output_path = Path(output_path)

    if input_path.exists():
        workbook = load_workbook(input_path)
    else:
        workbook = Workbook()

    results = list(results)

    if RESULT_SHEET_NAME in workbook.sheetnames:
        del workbook[RESULT_SHEET_NAME]

    sheet = workbook.create_sheet(RESULT_SHEET_NAME)
    max_source_urls = max((len(item.source_urls) for item in results), default=0)
    source_headers = [f"source_url_{index}" for index in range(1, max_source_urls + 1)]

    sheet.append(
        [
            "id",
            "query",
            "price",
            *source_headers,
        ]
    )

    for item in results:
        row = [item.product_id, item.query, item.price, *item.source_urls]
        sheet.append(row)

        current_row = sheet.max_row
        for offset, source_url in enumerate(item.source_urls, start=4):
            cell = sheet.cell(row=current_row, column=offset)
            cell.hyperlink = source_url
            cell.style = "Hyperlink"
            cell.font = Font(color="0563C1", underline="single")

    for column in sheet.columns:
        max_length = max(len(str(cell.value or "")) for cell in column)
        sheet.column_dimensions[column[0].column_letter].width = min(max(max_length + 2, 12), 80)

    workbook.save(output_path)


def _detect_product_column(header_values: list[object], requested: str | None) -> int | None:
    normalized_headers = [_normalize(value) for value in header_values]

    if requested:
        requested_normalized = _normalize(requested)
        for index, header in enumerate(normalized_headers, start=1):
            if header == requested_normalized:
                return index
        raise ValueError(f"Product column not found: {requested}")

    for expected in DEFAULT_PRODUCT_COLUMNS:
        expected_normalized = _normalize(expected)
        for index, header in enumerate(normalized_headers, start=1):
            if header == expected_normalized:
                return index

    return None


def _detect_type_column(header_values: list[object]) -> int | None:
    normalized_headers = [_normalize(value) for value in header_values]

    for expected in DEFAULT_TYPE_COLUMNS:
        expected_normalized = _normalize(expected)
        for index, header in enumerate(normalized_headers, start=1):
            if header == expected_normalized:
                return index

    return None


def _detect_id_column(header_values: list[object]) -> int | None:
    normalized_headers = [_normalize(value) for value in header_values]

    for expected in DEFAULT_ID_COLUMNS:
        expected_normalized = _normalize(expected)
        for index, header in enumerate(normalized_headers, start=1):
            if header == expected_normalized:
                return index

    return None


def _join_query_parts(*parts: str) -> str:
    return " ".join(part for part in parts if part)


def _has_white_background(cell: object) -> bool:
    fill = getattr(cell, "fill", None)
    if fill is None or fill.fill_type in (None, "none"):
        return True

    color = fill.fgColor or fill.start_color
    return _is_white_color(color)


def _is_white_color(color: object) -> bool:
    color_type = getattr(color, "type", None)

    if color_type == "rgb":
        rgb = str(getattr(color, "rgb", "") or "").upper()
        return rgb.endswith("FFFFFF")

    if color_type == "indexed":
        return getattr(color, "indexed", None) == 9

    if color_type == "theme":
        return getattr(color, "theme", None) == 0

    return False


def _normalize(value: object) -> str:
    return str(value or "").strip().casefold()
