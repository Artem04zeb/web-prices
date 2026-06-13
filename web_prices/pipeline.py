from pathlib import Path
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from time import monotonic
from urllib.parse import urlparse

from .config import Settings
from .excel_io import read_products, write_results
from .models import PriceResult, SourceRecord
from .page_extractor import PageExtractor
from .search_client import YandexSearchClient
from .sources import write_sources


_DEFAULT_PROGRESS_LOG_PATH = object()


def run_pipeline(
    input_path: str | Path,
    output_path: str | Path,
    sources_path: str | Path,
    settings: Settings,
    product_column: str | None = None,
    max_links: int = 10,
    verbose: bool = True,
    progress_log_path: str | Path | None | object = _DEFAULT_PROGRESS_LOG_PATH,
) -> tuple[list[PriceResult], list[SourceRecord]]:
    started_at = monotonic()
    load_started_at = monotonic()
    progress_log_path = _resolve_progress_log_path(progress_log_path)
    _reset_progress_log(progress_log_path)
    products = read_products(input_path, product_column=product_column)
    total_products = len(products)
    _log(
        verbose,
        started_at,
        f"Loaded products for search: {total_products}; duration={_format_duration(monotonic() - load_started_at)}",
    )

    search_client = YandexSearchClient(
        folder_id=settings.yandex_folder_id,
        auth=settings.yandex_auth,
    )
    extractor = PageExtractor()

    results: list[PriceResult] = []
    source_records: list[SourceRecord] = []

    for product in products:
        try:
            links = search_client.search(product.query, limit=max_links)
        except Exception:
            _log_position_progress(verbose, product.product_id, started_at, progress_log_path)
            continue

        if not links:
            _log_position_progress(verbose, product.product_id, started_at, progress_log_path)
            continue

        prices: list[str] = []
        source_urls: list[str] = []
        source_domains: list[str] = []

        for link in links:
            domain = link.domain or get_domain(link.url)

            try:
                extracted = extractor.extract(link.url)
            except Exception:
                continue

            if not extracted.price:
                continue
            source_records.append(
                SourceRecord(
                    query=product.query,
                    domain=domain,
                    url=link.url,
                    search_title=link.title,
                )
            )
            prices.append(extracted.price)
            source_urls.append(link.url)
            source_domains.append(domain)

        if not prices:
            _log_position_progress(verbose, product.product_id, started_at, progress_log_path)
            continue

        results.append(
            PriceResult(
                product_id=product.product_id,
                query=product.query,
                price=_average_price(prices),
                source_urls=tuple(source_urls),
                source_domain=_join_values(source_domains),
                status="ok",
            )
        )
        _log_position_progress(verbose, product.product_id, started_at, progress_log_path)

    _log(verbose, started_at, f"Writing Excel: {output_path}")
    write_started_at = monotonic()
    write_results(input_path=input_path, output_path=output_path, results=results)
    _log(
        verbose,
        started_at,
        f"Excel written: {output_path}; duration={_format_duration(monotonic() - write_started_at)}",
    )
    _log(verbose, started_at, f"Writing sources CSV: {sources_path}")
    write_sources_started_at = monotonic()
    write_sources(sources_path, source_records)
    _log(
        verbose,
        started_at,
        (
            f"Sources CSV written: {sources_path}; "
            f"duration={_format_duration(monotonic() - write_sources_started_at)}"
        ),
    )
    _log(
        verbose,
        started_at,
        (
            f"Done. Result rows: {len(results)}, sources: {len(source_records)}; "
            f"total_time={_format_duration(monotonic() - started_at)}"
        ),
    )
    return results, source_records


def _join_values(values: list[str]) -> str:
    return " | ".join(value for value in values if value)


def get_domain(url: str) -> str:
    host = urlparse(url).netloc.casefold()
    return host[4:] if host.startswith("www.") else host


def _average_price(values: list[str]) -> str:
    prices = [_parse_price(value) for value in values]
    prices = [price for price in prices if price is not None]
    if not prices:
        return ""

    average = sum(prices, Decimal("0")) / len(prices)
    average = average.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return _format_price(average)


def _parse_price(value: str) -> Decimal | None:
    normalized = value.replace("\u00a0", " ").replace(" ", "").replace(",", ".")
    try:
        return Decimal(normalized)
    except InvalidOperation:
        return None


def _format_price(value: Decimal) -> str:
    formatted = f"{value:.2f}".rstrip("0").rstrip(".")
    return formatted.replace(".", ",")


def _log(enabled: bool, started_at: float, message: str) -> None:
    if not enabled:
        return
    print(f"{_format_elapsed(monotonic() - started_at)} {message}", flush=True)


def _log_position_progress(
    enabled: bool,
    product_id: object,
    started_at: float,
    log_path: str | Path | None,
) -> None:
    message = _format_position_progress(product_id, monotonic() - started_at)
    if enabled:
        print(message, flush=True)
    _write_progress_log(log_path, message)


def _format_position_progress(product_id: object, seconds: float) -> str:
    return f'["{product_id}" - "{_format_elapsed(seconds)}"]'


def _resolve_progress_log_path(path: str | Path | None | object) -> str | Path | None:
    if path is _DEFAULT_PROGRESS_LOG_PATH:
        return Path(f"{datetime.now():%Y-%m-%d_%H-%M-%S}.log")
    return path


def _reset_progress_log(path: str | Path | None) -> None:
    if path is None:
        return
    progress_path = Path(path)
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    progress_path.write_text("", encoding="utf-8")


def _write_progress_log(path: str | Path | None, message: str) -> None:
    if path is None:
        return
    with Path(path).open("a", encoding="utf-8") as file:
        file.write(f"{message}\n")


def _format_elapsed(seconds: float) -> str:
    total_seconds = int(seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def _format_duration(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.1f}s"
    return _format_elapsed(seconds)
