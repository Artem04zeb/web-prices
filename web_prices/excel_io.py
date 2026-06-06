from pathlib import Path
from typing import Iterable

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

from .models import PriceResult, Product


DEFAULT_PRODUCT_COLUMNS = ("товар", "product", "name", "название", "наименование")
DEFAULT_ID_COLUMNS = ("id", "№", "#", "no", "number", "номер")
RESULT_SHEET_NAME = "prices_results"


def read_products(path: str | Path, product_column: str | None = None) -> list[Product]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook.active

    if sheet.max_row < 1:
        return []

    first_row = next(sheet.iter_rows(min_row=1, max_row=1), None)
    if first_row is None:
        return []

    header_values = [cell.value for cell in first_row]
    column_index = _detect_product_column(header_values, product_column)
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

        query = str(value).strip()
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
    source_headers = [f"souce_url_{index}" for index in range(1, max_source_urls + 1)]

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
        raise ValueError(f"Колонка с товарами не найдена: {requested}")

    for expected in DEFAULT_PRODUCT_COLUMNS:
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


def _normalize(value: object) -> str:
    return str(value or "").strip().casefold()
