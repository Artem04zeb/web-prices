#!/usr/bin/env python3

from yandex_ai_studio_sdk import AIStudio

# Инициализация SDK
sdk = AIStudio(
    folder_id="",
    auth="",
)

# Выполнение поиска
search = sdk.search_api.web(search_type="ru")
result = search.run("кофемашина", format="xml")

# Сохранение результата в файл
with open("result.html", "w", encoding="utf-8") as f:
    f.write(result.decode("utf-8") if isinstance(result, bytes) else result)

print("Результаты сохранены в файл result.html")
