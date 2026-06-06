import csv
from pathlib import Path
from typing import Iterable

from .models import SourceRecord


def write_sources(path: str | Path, records: Iterable[SourceRecord]) -> None:
    with Path(path).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["query", "domain", "url", "search_title", "allowed"],
        )
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    "query": record.query,
                    "domain": record.domain,
                    "url": record.url,
                    "search_title": record.search_title,
                    "allowed": record.allowed,
                }
            )
