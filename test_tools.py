from datetime import date, timedelta

from src.assistant.tools import (
    find_counter, predict_bike_count, get_weather, get_public_holidays,
)

demain = (date.today() + timedelta(days=3)).isoformat()

print("COMPTEUR")
r = find_counter("Sébastopol")
print(r)

print("\nPRÉDICTION VÉLO")
print(predict_bike_count(demain, r["matches"][0]["counter_id"]))

print("\nMÉTÉO")
print(get_weather(demain))

print("\nJOUR FÉRIÉ")
print(get_public_holidays("2026-12-25"))