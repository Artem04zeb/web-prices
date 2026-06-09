from pathlib import Path
from time import monotonic

from .config import Settings
from .excel_io import read_products, write_results
from .models import PriceResult, SourceRecord
from .page_extractor import PageExtractor
from .search_client import YandexSearchClient
from .sources import write_sources
from .whitelist import Whitelist, get_domain


def run_pipeline(
    input_path: str | Path,
    output_path: str | Path,
    sources_path: str | Path,
    settings: Settings,
    product_column: str | None = None,
    max_links: int = 10,
    verbose: bool = True,
) -> tuple[list[PriceResult], list[SourceRecord]]:
    started_at = monotonic()
    load_started_at = monotonic()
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
    whitelist = Whitelist()

    results: list[PriceResult] = []
    source_records: list[SourceRecord] = []

    for product_index, product in enumerate(products, start=1):
        product_started_at = monotonic()
        _log(
            verbose,
            started_at,
            f"Product {product_index}/{total_products}: id={product.product_id}, query={product.query!r}",
        )

        try:
            _log(verbose, started_at, f"Product {product_index}/{total_products}: searching Yandex")
            search_started_at = monotonic()
            links = search_client.search(product.query, limit=max_links)
        except Exception as exc:
            _log(
                verbose,
                started_at,
                (
                    f"Product {product_index}/{total_products}: search error: {exc}; "
                    f"duration={_format_duration(monotonic() - search_started_at)}"
                ),
            )
            continue

        if not links:
            _log(
                verbose,
                started_at,
                (
                    f"Product {product_index}/{total_products}: no search links; "
                    f"duration={_format_duration(monotonic() - search_started_at)}"
                ),
            )
            continue

        _log(
            verbose,
            started_at,
            (
                f"Product {product_index}/{total_products}: received links: {len(links)}; "
                f"duration={_format_duration(monotonic() - search_started_at)}"
            ),
        )

        prices: list[str] = []
        source_urls: list[str] = []
        source_domains: list[str] = []

        for link_index, link in enumerate(links, start=1):
            domain = link.domain or get_domain(link.url)
            _log(
                verbose,
                started_at,
                f"Product {product_index}/{total_products}, site {link_index}/{len(links)}: {domain}",
            )

            allowed = whitelist.is_allowed(link)
            if not allowed:
                _log(
                    verbose,
                    started_at,
                    (
                        f"Product {product_index}/{total_products}, "
                        f"site {link_index}/{len(links)}: skipped by whitelist"
                    ),
                )
                continue

            try:
                site_started_at = monotonic()
                extracted = extractor.extract(link.url)
            except Exception as exc:
                _log(
                    verbose,
                    started_at,
                    (
                        f"Product {product_index}/{total_products}, "
                        f"site {link_index}/{len(links)}: open/parse error: {exc}; "
                        f"duration={_format_duration(monotonic() - site_started_at)}"
                    ),
                )
                continue

            if not extracted.price:
                _log(
                    verbose,
                    started_at,
                    (
                        f"Product {product_index}/{total_products}, "
                        f"site {link_index}/{len(links)}: price not found; "
                        f"duration={_format_duration(monotonic() - site_started_at)}"
                    ),
                )
                continue

            _log(
                verbose,
                started_at,
                (
                    f"Product {product_index}/{total_products}, "
                    f"site {link_index}/{len(links)}: price found: {extracted.price}; "
                    f"duration={_format_duration(monotonic() - site_started_at)}"
                ),
            )
            source_records.append(
                SourceRecord(
                    query=product.query,
                    domain=domain,
                    url=link.url,
                    search_title=link.title,
                    allowed=allowed,
                )
            )
            prices.append(extracted.price)
            source_urls.append(link.url)
            source_domains.append(domain)

        if not prices:
            _log(
                verbose,
                started_at,
                (
                    f"Product {product_index}/{total_products}: no prices found; "
                    f"duration={_format_duration(monotonic() - product_started_at)}"
                ),
            )
            continue

        results.append(
            PriceResult(
                product_id=product.product_id,
                query=product.query,
                price=_join_values(prices),
                source_urls=tuple(source_urls),
                source_domain=_join_values(source_domains),
                status="ok",
            )
        )
        _log(
            verbose,
            started_at,
            (
                f"Product {product_index}/{total_products}: saved prices: {len(prices)}; "
                f"duration={_format_duration(monotonic() - product_started_at)}"
            ),
        )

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


def _log(enabled: bool, started_at: float, message: str) -> None:
    if not enabled:
        return
    print(f"[{_format_elapsed(monotonic() - started_at)}] {message}", flush=True)


def _format_elapsed(seconds: float) -> str:
    total_seconds = int(seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def _format_duration(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.1f}s"
    return _format_elapsed(seconds)
