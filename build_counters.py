import glob

import pandas as pd
import pyarrow.parquet as pq

PREPARED = "data/processed/comptages_prepares.parquet"
FICHE = "models/compteurs.csv"  # fiche du collègue (lat, lon, niveau_actuel)
COLS = ["Identifiant du compteur", "Nom du compteur", "Nom du site de comptage"]


def read_names(path):
    """Lit un CSV en essayant plusieurs encodages et séparateurs."""
    for encoding in ("utf-8-sig", "cp1252"):
        for sep in (";", ",", "\t"):
            try:
                header = pd.read_csv(path, sep=sep, encoding=encoding, nrows=0).columns
                if all(c in header for c in COLS):
                    return pd.read_csv(path, sep=sep, encoding=encoding, usecols=COLS)
            except (UnicodeDecodeError, pd.errors.ParserError):
                continue
    raise ValueError("colonnes introuvables")


# 1. Noms des compteurs depuis les CSV (data/raw/ ou ailleurs dans data/)
frames = []
for path in sorted(glob.glob("data/**/*donnees-compteurs*", recursive=True)):
    print("Lecture de", path)
    try:
        frames.append(read_names(path).drop_duplicates())
    except Exception as error:
        print("  -> ignoré :", error)

if not frames:
    raise SystemExit("Aucun CSV de comptage trouvé dans data/ (voir le README).")

names = pd.concat(frames).drop_duplicates(subset="Identifiant du compteur")
names.columns = ["counter_id", "counter_name", "site_name"]

# 2. Compteurs du parquet préparé + période couverte
table = pq.read_table(PREPARED, columns=["Identifiant du compteur", "date_paris"])
agg = (
    table.group_by("Identifiant du compteur")
    .aggregate([("date_paris", "min"), ("date_paris", "max")])
    .to_pandas()
    .rename(columns={
        "Identifiant du compteur": "counter_id",
        "date_paris_min": "first_date",
        "date_paris_max": "last_date",
    })
)
agg["first_date"] = agg["first_date"].dt.strftime("%Y-%m-%d")
agg["last_date"] = agg["last_date"].dt.strftime("%Y-%m-%d")

# 3. Jointure : noms + période + niveau actuel (fiche du collègue)
fiche = pd.read_csv(FICHE).rename(columns={"Identifiant du compteur": "counter_id"})
counters = (
    agg.merge(names, on="counter_id", how="left")
       .merge(fiche[["counter_id", "niveau_actuel"]], on="counter_id", how="left")
)
counters["counter_name"] = counters["counter_name"].fillna("")
counters["site_name"] = counters["site_name"].fillna("")

# On ne garde que les compteurs connus du modèle (présents avant 2025)
# et ayant un niveau récent
counters = counters[
    counters["niveau_actuel"].notna() & (counters["first_date"] <= "2024-12-31")
]

# Un même sens a parfois deux identifiants (anciens et nouveaux capteurs) :
# on garde celui qui compte le plus aujourd'hui.
counters["site_id"] = counters["counter_id"].str.split("-").str[0]
counters = (
    counters.sort_values("niveau_actuel", ascending=False)
    .drop_duplicates(subset=["site_id", "counter_name"])
    .sort_values(["site_id", "counter_name"])
)
counters.to_csv("data/compteurs.csv", index=False, encoding="utf-8")
print(f"{len(counters)} compteurs retenus sur {counters['site_id'].nunique()} sites")