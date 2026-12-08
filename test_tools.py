from src.assistant.tools import (
    predict_bike_count,
    get_weather,
    get_public_holidays
)

print("PRÉDICTION VÉLO")
print(predict_bike_count("2026-05-01", "1001"))

print("\nMÉTÉO")
print(get_weather("2026-05-01", "Paris"))

print("\nJOUR FÉRIÉ")
print(get_public_holidays("2026-05-01"))