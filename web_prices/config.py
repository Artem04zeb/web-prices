from dataclasses import dataclass
from os import getenv

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    yandex_folder_id: str
    yandex_auth: str


def load_settings() -> Settings:
    load_dotenv()

    folder_id = getenv("YANDEX_FOLDER_ID") or getenv("folder_id")
    auth = getenv("YANDEX_AUTH") or getenv("auth")

    missing = []
    if not folder_id:
        missing.append("folder_id или YANDEX_FOLDER_ID")
    if not auth:
        missing.append("auth или YANDEX_AUTH")
    if missing:
        raise RuntimeError("Не найдены переменные окружения: " + ", ".join(missing))

    return Settings(yandex_folder_id=folder_id, yandex_auth=auth)
