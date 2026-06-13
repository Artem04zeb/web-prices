import argparse
from pathlib import Path

from .config import load_settings
from .pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Поиск цен товаров из Excel через Yandex Search API."
    )
    parser.add_argument("--input", "-i", required=True, help="Путь к Excel-файлу с товарами.")
    parser.add_argument(
        "--output",
        "-o",
        default="prices_result.xlsx",
        help="Путь к Excel-файлу с результатами.",
    )
    parser.add_argument(
        "--sources",
        default="sources.csv",
        help="CSV-файл со списком найденных источников.",
    )
    parser.add_argument(
        "--product-column",
        default=None,
        help="Название колонки с товарами. Если не указано, колонка определяется автоматически.",
    )
    parser.add_argument(
        "--max-links",
        type=int,
        default=10,
        help="Максимум ссылок Yandex Search API на один товар.",
    )

    parser.add_argument(
        "--progress-log",
        default=None,
        help="Progress log file. By default, uses a date-time filename.",
    )

    args = parser.parse_args()
    settings = load_settings()

    pipeline_kwargs = {}
    if args.progress_log is not None:
        pipeline_kwargs["progress_log_path"] = Path(args.progress_log)

    results, sources = run_pipeline(
        input_path=Path(args.input),
        output_path=Path(args.output),
        sources_path=Path(args.sources),
        settings=settings,
        product_column=args.product_column,
        max_links=args.max_links,
        **pipeline_kwargs,
    )

    ok_count = sum(1 for item in results if item.status == "ok")
    print(f"Готово. Результатов: {len(results)}, с ценой: {ok_count}, источников: {len(sources)}.")
    print(f"Excel: {args.output}")
    print(f"Sources CSV: {args.sources}")
