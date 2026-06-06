import requests


def ask_ollama(prompt: str, model: str = "qwen3:8b") -> str:
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0
            }
        },
        timeout=120
    )

    response.raise_for_status()
    data = response.json()
    return data["response"]


prompt = """
Извлеки название товара и цену.
Верни строго JSON.

Текст:
Трековый светильник Maytoni Focus S TR020-1-10W4K-W. Цена: 3 490 ₽.
"""

answer = ask_ollama(prompt)
print(answer)