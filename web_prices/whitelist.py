from urllib.parse import urlparse

from .models import SearchLink


class Whitelist:
    """Temporary allow-all whitelist scaffold.

    Domain filtering will be added later; keeping this object in the pipeline
    makes that change local to this file.
    """

    def is_allowed(self, link: SearchLink) -> bool:
        return True


def get_domain(url: str) -> str:
    host = urlparse(url).netloc.casefold()
    return host[4:] if host.startswith("www.") else host
