"""Total journalier prévu contre total réel, sur des jours de 2025 (jamais vus à l'entraînement)."""
from datetime import date, timedelta

import pandas as pd

from src.assistant.tools import get_weather
from src.prediction.predict import predict_daily, _historique

compteurs = pd.read_csv("data/compteurs.csv", dtype={"counter_id": str})
echantillon = compteurs.sample(20, random_state=0)["counter_id"].tolist()
dates = [date(2025, 1, 1) + timedelta(days=n) for n in range(20, 360, 30)]  # 12 jours répartis sur 2025

meteo = {d: get_weather(d.isoformat()) for d in dates}

rows = []
for c in echantillon:
    s = _historique(c)
    jours = s.groupby(s.index.date).agg(["sum", "count"])
    for d in dates:
        veille = d - timedelta(days=7)
        if "error" in meteo[d] or d not in jours.index or jours.loc[d, "count"] != 24:
            continue
        if veille not in jours.index or jours.loc[veille, "count"] != 24:
            continue
        ligne = {"compteur": c, "date": d, "reel": jours.loc[d, "sum"],
                 "baseline": jours.loc[veille, "sum"]}
        try:
            for modele in ("prevision", "reference"):
                ligne[modele] = predict_daily(d.isoformat(), c, meteo[d], modele)["valeur"]
        except Exception as error:
            print("ignoré :", c, d, error)
            continue
        rows.append(ligne)

df = pd.DataFrame(rows)
print(f"\n{len(df)} cas (compteur x jour), {df['compteur'].nunique()} compteurs\n")
for col, nom in [("reference", "modèle avec lags"), ("prevision", "modèle sans lags"),
                 ("baseline", "même jour la semaine d'avant")]:
    ecart = df[col] - df["reel"]
    print(f"{nom:32s} MAE = {ecart.abs().mean():7.1f} vélos/jour | "
          f"erreur relative = {100 * ecart.abs().sum() / df['reel'].sum():5.1f} % | "
          f"biais = {100 * ecart.sum() / df['reel'].sum():+5.1f} %")

df["mois"] = pd.to_datetime(df["date"]).dt.month
print(df.groupby("mois").apply(lambda g: 100 * (g["prevision"] - g["reel"]).sum() / g["reel"].sum()).round(1))