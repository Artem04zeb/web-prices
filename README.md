# Web Prices

Python-проект для поиска цен товаров из Excel через Yandex Search API.

## Установка

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

В `.env` должны быть данные для Yandex API:

```env
folder_id=...
auth=...
```

Также поддерживаются имена `YANDEX_FOLDER_ID` и `YANDEX_AUTH`.

## Запуск

```powershell
python -m web_prices --input test_10.xlsx
```

По умолчанию проект:

- читает товары из первого листа Excel;
- ищет колонку `товар`, `product`, `name`, `название` или берет первую колонку;
- получает ссылки из Yandex Search API;
- пока пропускает все домены через whitelist-заглушку;
- извлекает название и цену со страниц;
- пишет результат в `prices_result.xlsx`;
- сохраняет список источников в `sources.csv`.

Пример с явными параметрами:

```powershell
python -m web_prices --input products.xlsx --product-column "Товар" --output result.xlsx --sources sources.csv --max-links 5
```

Whitelist-фильтрация вынесена в `web_prices/whitelist.py`; сейчас она намеренно разрешает все ссылки.
