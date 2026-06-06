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

        product_has_price = False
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
            results.append(
                PriceResult(
                    input_row=product.row_number,
                    query=product.query,
                    found_name=extracted.name,
                    price=extracted.price,
                    source_url=link.url,
                    source_domain=domain,
                    status="ok",
                )
            )
            product_has_price = True

        if not product_has_price:
            continue

    write_results(input_path=input_path, output_path=output_path, results=results)
    write_sources(sources_path, source_records)
    return results, source_records
