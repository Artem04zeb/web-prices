from xml.etree import ElementTree

from yandex_ai_studio_sdk import AIStudio

from .models import SearchLink


class YandexSearchClient:
    def __init__(self, folder_id: str, auth: str, search_type: str = "ru") -> None:
        self._sdk = AIStudio(folder_id=folder_id, auth=auth)
        self._search = self._sdk.search_api.web(search_type=search_type)

    def search(self, query: str, limit: int = 10) -> list[SearchLink]:
        raw_result = self._search.run(query, format="xml")
        xml_text = raw_result.decode("utf-8") if isinstance(raw_result, bytes) else raw_result
        return parse_yandex_xml(xml_text, limit=limit)


def parse_yandex_xml(xml_text: str, limit: int = 10) -> list[SearchLink]:
    root = ElementTree.fromstring(xml_text.lstrip("\ufeff"))
    links: list[SearchLink] = []

    for doc in root.findall(".//doc"):
        url = _node_text(doc, "url")
        if not url:
            continue

        links.append(
            SearchLink(
                url=url,
                domain=_node_text(doc, "domain"),
                title=" ".join(_node_text(doc, "title").split()),
            )
        )

        if len(links) >= limit:
            break

    return links


def _node_text(node: ElementTree.Element, tag: str) -> str:
    child = node.find(tag)
    if child is None:
        return ""
    return "".join(child.itertext()).strip()
