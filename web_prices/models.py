from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    row_number: int
    query: str


@dataclass(frozen=True)
class SearchLink:
    url: str
    domain: str
    title: str = ""


@dataclass(frozen=True)
class PriceResult:
    input_row: int
    query: str
    found_name: str
    price: str
    source_url: str
    source_domain: str
    status: str
    error: str = ""


@dataclass(frozen=True)
class SourceRecord:
    query: str
    domain: str
    url: str
    search_title: str
    allowed: bool
