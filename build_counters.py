import glob
import pandas as pd

COLS = ["Identifiant du compteur", "Nom du compteur", "Nom du site de comptage"]


def read_counters(path):
    """Lit un CSV en essayant plusieurs encodages."""
    for encoding in ("utf-8", "cp1252"):
        try:
            return pd.read_csv(path, sep=";", usecols=COLS, encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Encodage non reconnu : {path}")


frames = []
for path in sorted(glob.glob("data/*donnees-compteurs*")):
    print("Lecture de", path)
    try:
        frames.append(read_counters(path).drop_duplicates())
    except Exception as error:
        print("  -> ignoré :", error)

counters = pd.concat(frames).drop_duplicates(subset="Identifiant du compteur")
counters.columns = ["counter_id", "counter_name", "site_name"]
counters.to_csv("data/compteurs.csv", index=False, encoding="utf-8")
print(f"{len(counters)} compteurs enregistrés dans data/compteurs.csv")