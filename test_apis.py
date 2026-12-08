
from src.assistant.tools import get_weather, get_public_holidays

date_test = "2026-05-01"

print("=== MÉTÉO ===")
print(get_weather(date_test))

print("\n=== JOUR FÉRIÉ ===")
print(get_public_holidays(date_test))
