import json
import re
from dataclasses import dataclass
from typing import Any

import requests
from bs4 import BeautifulSoup


PRICE_PATTERN = re.compile(
    r"(?P<price>(?:\d{1,3}(?:[\s\u00a0]\d{3})+|\d+)(?:[,.]\d{1,2})?)\s*(?:₽|руб\.?|р\.)",
    flags=re.IGNORECASE,
)
NUMERIC_PRICE_PATTERN = re.compile(r"(?:\d{1,3}(?:[\s\u00a0]\d{3})+|\d+)(?:[,.]\d{1,2})?")


@dataclass(frozen=True)
class ExtractedPage:
    name: str
    price: str


class PageExtractor:
    def __init__(self, timeout: int = 20) -> None:
        self._session = requests.Session()
        self._timeout = timeout
        self._session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/125.0 Safari/537.36"
                )
            }
        )

    def extract(self, url: str) -> ExtractedPage:
        response = self._session.get(url, timeout=self._timeout)
        response.raise_for_status()
        response.encoding = response.apparent_encoding or response.encoding

        soup = BeautifulSoup(response.text, "html.parser")
        name = _extract_name(soup)
        price = _extract_price(soup)

        return ExtractedPage(name=name, price=price)


def _extract_name(soup: BeautifulSoup) -> str:
    json_ld_name = _extract_json_ld_name(soup)
    if json_ld_name:
        return json_ld_name

    for selector in ('meta[property="og:title"]', 'meta[name="twitter:title"]'):
        tag = soup.select_one(selector)
        content = tag.get("content") if tag else None
        if content:
            return _clean_text(content)

    h1 = soup.find("h1")
    if h1:
        return _clean_text(h1.get_text(" "))

    title = soup.find("title")
    return _clean_text(title.get_text(" ")) if title else ""


def _extract_price(soup: BeautifulSoup) -> str:
    json_ld_price = _extract_json_ld_price(soup)
    if json_ld_price:
        return json_ld_price

    for selector in (
        '[itemprop="price"]',
        'meta[property="product:price:amount"]',
        'meta[itemprop="price"]',
    ):
        tag = soup.select_one(selector)
        if not tag:
            continue
        value = tag.get("content") or tag.get_text(" ")
        if value:
            return _clean_price(value)

    text = soup.get_text(" ")
    match = PRICE_PATTERN.search(text)
    return _clean_price(match.group("price")) if match else ""


def _extract_json_ld_name(soup: BeautifulSoup) -> str:
    for item in _iter_json_ld(soup):
        product = _find_product(item)
        if product and product.get("name"):
            return _clean_text(str(product["name"]))
    return ""


def _extract_json_ld_price(soup: BeautifulSoup) -> str:
    for item in _iter_json_ld(soup):
        product = _find_product(item)
        if not product:
            continue

        offers = product.get("offers")
        if isinstance(offers, list):
            offers = offers[0] if offers else None
        if isinstance(offers, dict) and offers.get("price"):
            return _clean_price(str(offers["price"]))
    return ""


def _iter_json_ld(soup: BeautifulSoup) -> list[Any]:
    items: list[Any] = []
    for tag in soup.select('script[type="application/ld+json"]'):
        text = tag.string or tag.get_text()
        if not text.strip():
            continue
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            continue
        items.extend(data if isinstance(data, list) else [data])
    return items


def _find_product(item: Any) -> dict[str, Any] | None:
    if isinstance(item, dict):
        item_type = item.get("@type")
        if item_type == "Product" or (isinstance(item_type, list) and "Product" in item_type):
            return item
        graph = item.get("@graph")
        if isinstance(graph, list):
            for graph_item in graph:
                product = _find_product(graph_item)
                if product:
                    return product
    return None


def _clean_text(value: str) -> str:
    return " ".join(value.split())


def _clean_price(value: str) -> str:
    normalized = _clean_text(str(value).replace("\u00a0", " "))
    match = NUMERIC_PRICE_PATTERN.search(normalized)
    return match.group(0) if match else normalized
