from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = ROOT / "models"
PREPARED = ROOT / "data" / "processed" / "comptages_prepares.parquet"

# clé -> (fichier du modèle, nom affiché)
MODELES = {
    "prevision": ("xgb_prevision.joblib", "XGBoost sans lags (prévision)"),
    "reference": ("xgb_reference.joblib", "XGBoost avec lags (référence, court terme)"),
}

# variable du modèle -> clé renvoyée par get_weather
METEO = {
    "temperature_2m_max": "temperature_max",
    "temperature_2m_min": "temperature_min",
    "precipitation_sum": "precipitation_mm",
    "wind_speed_10m_max": "wind_speed_max_kmh",
    "weather_code": "weather_code",
}

_bundles = {}
_fiche = None
_historiques = {}


def _load(modele):
    global _fiche
    if modele not in MODELES:
        raise ValueError(f"modèle inconnu : {modele}")
    if modele not in _bundles:  # chargé une seule fois, jamais réentraîné
        _bundles[modele] = joblib.load(MODELS_DIR / MODELES[modele][0])
    if _fiche is None:
        _fiche = pd.read_csv(MODELS_DIR / "compteurs.csv").set_index(
            "Identifiant du compteur"
        )
    return _bundles[modele], _fiche


def _historique(counter_id):
    """Comptages horaires réels d'un compteur (pour les variables retardées)."""
    if counter_id not in _historiques:
        df = pd.read_parquet(
            PREPARED,
            columns=["Identifiant du compteur", "date_paris", "Comptage horaire"],
            filters=[("Identifiant du compteur", "==", counter_id)],
        )
        s = df.set_index("date_paris")["Comptage horaire"].sort_index()
        _historiques[counter_id] = s[~s.index.duplicated()]
    return _historiques[counter_id]


def predict_daily(date_prevision: str, counter_id: str,
                  meteo: dict | None = None, modele: str = "prevision") -> dict:
    """Total de cyclistes prévu sur la journée (somme des 24 prévisions horaires)."""
    bundle, fiche = _load(modele)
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

    if "lag_1" in colonnes:
        # Modèle avec lags : on rejoue la prévision à 1 h avec les vrais comptages
        s = _historique(counter_id)
        if s.empty or d > s.index.max().date():
            fin = s.index.max().date() if not s.empty else "?"
            raise ValueError(
                "le modèle avec lags a besoin des comptages passés : "
                f"il ne fonctionne que pour les dates jusqu'au {fin}"
            )
        minuit = pd.Timestamp(d, tz="Europe/Paris")
        heures = (minuit + pd.to_timedelta(range(24), unit="h")).as_unit(s.index.unit)
        for h in (1, 24, 168):
            X[f"lag_{h}"] = s.reindex(heures - pd.Timedelta(hours=h)).to_numpy()
        # niveau réel : moyenne sur 28 jours, décalée de 7 jours (comme à l'entraînement)
        fenetre = s[(s.index >= minuit - pd.Timedelta(days=34))
                    & (s.index < minuit - pd.Timedelta(days=6))]
        if len(fenetre) >= 14 * 24:
            X["niveau_28j"] = float(fenetre.mean())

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
    return {"nom": MODELES[modele][1], "valeur": int(round(pred.sum()))}