
import requests
from datetime import date

# Coordonnées de Paris
PARIS_LATITUDE = 48.8566
PARIS_LONGITUDE = 2.3522


def predict_bike_count(date_prevision: str, counter_id: str):
    """
    Fonction temporaire.
    Elle sera remplacée par le modèle de prédiction du binôme.
    """
    return {
        "date": date_prevision,
        "counter_id": counter_id,
        "predicted_count": 1250,
        "source": "valeur fictive"
    }


def get_weather(date_prevision: str, location: str = "Paris"):
    """
    Récupère la météo quotidienne à Paris.
    Utilise les données historiques pour une date passée
    et les prévisions pour une date future.
    """
    try:
        requested_date = date.fromisoformat(date_prevision)
        today = date.today()

        if requested_date < today:
            url = "https://archive-api.open-meteo.com/v1/archive"
        else:
            url = "https://api.open-meteo.com/v1/forecast"

        params = {
            "latitude": PARIS_LATITUDE,
            "longitude": PARIS_LONGITUDE,
            "start_date": date_prevision,
            "end_date": date_prevision,
            "daily": (
                "temperature_2m_max,"
                "temperature_2m_min,"
                "precipitation_sum,"
                "wind_speed_10m_max,"
                "weather_code"
            ),
            "timezone": "Europe/Paris"
        }

        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()

        data = response.json()
        daily = data["daily"]

        return {
            "date": date_prevision,
            "location": location,
            "temperature_max": daily["temperature_2m_max"][0],
            "temperature_min": daily["temperature_2m_min"][0],
            "precipitation_mm": daily["precipitation_sum"][0],
            "wind_speed_max_kmh": daily["wind_speed_10m_max"][0],
            "weather_code": daily["weather_code"][0],
            "source": "Open-Meteo"
        }

    except (ValueError, KeyError, IndexError) as error:
        return {"error": f"Données météo invalides ou indisponibles : {error}"}

    except requests.RequestException as error:
        return {"error": f"Erreur lors de l'appel météo : {error}"}


def get_public_holidays(date_prevision: str):
    """
    Vérifie si une date est un jour férié en France métropolitaine.
    """
    try:
        requested_date = date.fromisoformat(date_prevision)
        year = requested_date.year

        url = (
            "https://calendrier.api.gouv.fr/"
            f"jours-feries/metropole/{year}.json"
        )

        response = requests.get(url, timeout=15)
        response.raise_for_status()

        holidays = response.json()
        holiday_name = holidays.get(date_prevision)

        return {
            "date": date_prevision,
            "is_holiday": holiday_name is not None,
            "holiday_name": holiday_name,
            "source": "API officielle des jours fériés"
        }

    except ValueError:
        return {"error": "Date invalide. Format attendu : YYYY-MM-DD"}

    except requests.RequestException as error:
        return {"error": f"Erreur lors de l'appel jours fériés : {error}"}


# Table PROVISOIRE : identifiants fictifs, à remplacer par les vrais compteurs des CSV
COUNTERS = {
    "100001": "Boulevard de Sébastopol (exemple)",
    "100002": "Quai d'Orsay (exemple)",
}


def find_counter(street_name: str):
    """Cherche un compteur vélo dont le nom contient le nom de rue donné."""
    query = street_name.lower()
    matches = [
        {"counter_id": cid, "name": name}
        for cid, name in COUNTERS.items()
        if query in name.lower()
    ]
    if not matches:
        return {"error": f"Aucun compteur trouvé pour « {street_name} »"}
    return {"matches": matches}


