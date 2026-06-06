import requests

response = requests.get("http://localhost:11434/api/tags", timeout=10)
print(response.json())