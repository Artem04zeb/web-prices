from pathlib import Path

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
) -> tuple[list[PriceResult], list[SourceRecord]]:
    products = read_products(input_path, product_column=product_column)
    search_client = YandexSearchClient(
        folder_id=settings.yandex_folder_id,
        auth=settings.yandex_auth,
    )
    extractor = PageExtractor()
    whitelist = Whitelist()

    results: list[PriceResult] = []
    source_records: list[SourceRecord] = []

    for product in products:
        try:
            links = search_client.search(product.query, limit=max_links)
        except Exception:
            continue

        if not links:
            continue

        prices: list[str] = []
        source_urls: list[str] = []
        source_domains: list[str] = []
        for link in links:
            domain = link.domain or get_domain(link.url)
            allowed = whitelist.is_allowed(link)

            if not allowed:
                continue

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
                    allowed=allowed,
                )
            )
            prices.append(extracted.price)
            source_urls.append(link.url)
            source_domains.append(domain)

        if not prices:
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

    write_results(input_path=input_path, output_path=output_path, results=results)
    write_sources(sources_path, source_records)
    return results, source_records


def _join_values(values: list[str]) -> str:
    return "—".join(value for value in values if value)
