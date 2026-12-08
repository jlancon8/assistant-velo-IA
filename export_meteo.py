from src.assistant.tools import get_weather_history

df = get_weather_history("2016-01-01", "2025-12-31")
df.to_csv("data/meteo_paris.csv", index=False)
print(f"{len(df)} jours enregistrés dans data/meteo_paris.csv")