from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

MODELS_DIR = Path(__file__).resolve().parents[2] / "models"

# variable du modèle -> clé renvoyée par get_weather
METEO = {
    "temperature_2m_max": "temperature_max",
    "temperature_2m_min": "temperature_min",
    "precipitation_sum": "precipitation_mm",
    "wind_speed_10m_max": "wind_speed_max_kmh",
    "weather_code": "weather_code",
}

_bundle = None
_fiche = None


def _load():
    global _bundle, _fiche
    if _bundle is None:  # chargé une seule fois, jamais réentraîné
        _bundle = joblib.load(MODELS_DIR / "xgb_prevision.joblib")
        _fiche = pd.read_csv(MODELS_DIR / "compteurs.csv").set_index(
            "Identifiant du compteur"
        )
    return _bundle, _fiche


def predict_daily(date_prevision: str, counter_id: str, meteo: dict | None = None) -> dict:
    """Total de cyclistes prévu sur la journée (somme des 24 prévisions horaires)."""
    bundle, fiche = _load()
    model, colonnes = bundle["modele"], bundle["colonnes"]

    if counter_id not in bundle["compteurs"] or counter_id not in fiche.index:
        raise ValueError(f"compteur {counter_id} inconnu du modèle")
    info = fiche.loc[counter_id]
    if pd.isna(info["niveau_actuel"]):
        raise ValueError(f"pas de données récentes pour le compteur {counter_id}")
    if meteo is None or "error" in meteo:
        raise ValueError("météo indisponible pour cette date")

    d = date.fromisoformat(date_prevision)
    X = pd.DataFrame({"heure": range(24)})
    X["jour_semaine"] = d.weekday()          # lundi = 0
    X["mois"] = d.month
    X["weekend"] = int(d.weekday() >= 5)
    X["lat"] = float(info["lat"])
    X["lon"] = float(info["lon"])
    X["niveau_28j"] = float(info["niveau_actuel"])
    X["cpt"] = pd.Categorical([counter_id] * 24, categories=bundle["compteurs"])
    for col, key in METEO.items():
        X[col] = float(meteo[key])

    X = X[colonnes].copy()
    # mêmes types (entier / décimal) qu'à l'entraînement
    types = model.get_booster().feature_types
    if types:
        for col, t in zip(colonnes, types):
            if t == "int":
                X[col] = X[col].astype("int64")
            elif t == "float":
                X[col] = X[col].astype("float64")

    pred = np.clip(model.predict(X), 0, None)
    return {
        "nom": "XGBoost (calendrier, compteur, météo, niveau récent)",
        "valeur": int(round(pred.sum())),
    }