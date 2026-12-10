import unicodedata
from datetime import date
from pathlib import Path
from src.prediction.predict import predict_daily
import pandas as pd
import requests
from functools import lru_cache

# Coordonnées de Paris
PARIS_LATITUDE = 48.8566
PARIS_LONGITUDE = 2.3522

# tools.py est dans src/assistant/ : la racine du projet est 2 niveaux au-dessus
COUNTERS_FILE = Path(__file__).resolve().parents[2] / "data" / "compteurs.csv"



@lru_cache(maxsize=8)
def _holidays_of_year(year: int) -> dict:
    url = f"https://calendrier.api.gouv.fr/jours-feries/metropole/{year}.json"
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.json()





def predict_bike_count(date_prevision: str, counter_id: str, modele: str = "prevision"):
    """Prévision du nombre de cyclistes sur la journée pour un site de comptage
    (somme des sens de circulation) ou pour un compteur précis."""
    df = _load_counters()
    sous_compteurs = df[df["site_id"] == str(counter_id)]
    if sous_compteurs.empty:                       # identifiant de compteur direct
        sous_compteurs = df[df["counter_id"] == str(counter_id)]
    if sous_compteurs.empty:
        return {"error": f"Identifiant {counter_id} inconnu : utiliser find_counter"}

    meteo = get_weather(date_prevision)
    total, details = 0, []
    try:
        for r in sous_compteurs.itertuples():
            res = predict_daily(date_prevision, r.counter_id, meteo, modele)
            total += res["valeur"]
            details.append({"direction": r.counter_name, "predicted": res["valeur"]})
    except Exception as error:
        return {"error": f"Prévision impossible : {error}"}

    return {
        "date": date_prevision,
        "counter_id": str(counter_id),
        "predicted_count": total,
        "details": details,
        "model": res["nom"],
        "unit": "nombre de cyclistes sur la journée entière, tous sens confondus",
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
        if (requested_date - today).days > 15:
            return {"error": "Météo indisponible : la prévision ne couvre que 16 jours à partir d'aujourd'hui."}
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
        holidays = _holidays_of_year(requested_date.year)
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

# ---------------------------------------------------------------------------
# Recherche de compteur (à partir de data/compteurs.csv, créé par build_counters.py)
# ---------------------------------------------------------------------------

STOP_WORDS = {"de", "du", "des", "la", "le", "les", "d", "l", "et"}
TYPE_WORDS = {"rue", "boulevard", "bd", "avenue", "av", "quai", "place", "pont", "faubourg"}

_counters_cache = None


def _tokens(text: str):
    """Découpe en mots sans accents ni majuscules ni mots vides."""
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    for ch in "'’-,.":
        text = text.replace(ch, " ")
    return [t for t in text.split() if t not in STOP_WORDS]


def _load_counters():
    global _counters_cache
    if _counters_cache is None:
        df = pd.read_csv(COUNTERS_FILE, dtype={"counter_id": str, "site_id": str}).fillna("")
        df["tokens"] = (df["counter_name"] + " " + df["site_name"]).map(
            lambda s: set(_tokens(s))
        )
        _counters_cache = df
    return _counters_cache




def find_counter(street_name: str):
    """Cherche les sites de comptage vélo dont le nom contient les mots de la rue."""
    if not COUNTERS_FILE.exists():
        return {"error": "data/compteurs.csv introuvable : lancer build_counters.py"}

    df = _load_counters()
    query = _tokens(street_name)

    # 1er essai avec tous les mots, 2e essai sans « rue », « boulevard », etc.
    for words in (query, [t for t in query if t not in TYPE_WORDS]):
        if not words:
            continue
        found = df[df["tokens"].map(lambda t: all(w in t for w in words))]
        if not found.empty:
            return {
                "matches": [
                    {
                        "counter_id": site_id,
                        "name": g["site_name"].iloc[0] or g["counter_name"].iloc[0],
                        "directions": g["counter_name"].tolist(),
                    }
                    for site_id, g in list(found.groupby("site_id"))[:5]
                ]
            }

    return {"error": f"Aucun compteur trouvé pour « {street_name} »"}







# ---------------------------------------------------------------------------
# Météo historique (pour entraîner le modèle, utilisée par export_meteo.py)
# ---------------------------------------------------------------------------

def get_weather_history(start_date: str, end_date: str) -> pd.DataFrame:
    """Météo quotidienne à Paris sur une période (pour entraîner le modèle)."""
    response = requests.get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={
            "latitude": PARIS_LATITUDE,
            "longitude": PARIS_LONGITUDE,
            "start_date": start_date,
            "end_date": end_date,
            "daily": (
                "temperature_2m_max,temperature_2m_min,"
                "precipitation_sum,wind_speed_10m_max,weather_code"
            ),
            "timezone": "Europe/Paris",
        },
        timeout=60,
    )
    response.raise_for_status()
    df = pd.DataFrame(response.json()["daily"]).rename(columns={"time": "date"})
    df["date"] = pd.to_datetime(df["date"])
    return df