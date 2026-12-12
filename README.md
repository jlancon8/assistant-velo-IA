# Assistant vélo Paris

Application web qui combine **séries temporelles** (IA prédictive) et **tool use** (IA générative).

On pose une question en langage naturel, par exemple « Combien de cyclistes passeront samedi boulevard de Sébastopol ? ». Un LLM local choisit d'appeler quatre outils : la recherche du compteur, le modèle de prévision, la météo prévue et le calendrier des jours fériés. Il rédige ensuite une réponse justifiée à partir des résultats de ces outils.

Chaque notion a un vrai rôle : sans le modèle de prévision, le LLM inventerait les chiffres ; sans le tool use, le modèle ne serait pas utilisable en langage naturel (il ne comprend ni « samedi » ni « boulevard de Sébastopol »).

## Sommaire

1. [Prérequis et installation](#prérequis-et-installation)
2. [Données utilisées](#données-utilisées)
3. [IA prédictive : séries temporelles](#ia-prédictive--séries-temporelles)
4. [IA générative : tool use](#ia-générative--tool-use)
5. [Limites constatées](#limites-constatées)
6. [Structure du dépôt](#structure-du-dépôt)

## Prérequis et installation

Python 3.12 est utilisé. Aucune clé d'API n'est nécessaire : le LLM tourne en local et les deux API externes (météo, jours fériés) sont ouvertes.

### 1. Données de comptage vélo

Télécharger les données depuis Paris Data :

https://opendata.paris.fr/explore/dataset/comptage-velo-historique-donnees-compteurs/information/

Télécharger les fichiers CSV compressés `donnees-compteurs` des années 2016 à 2025, puis les décompresser dans le dossier `data/raw/`. Les fichiers `donnees-sites-comptage` ne sont pas nécessaires.

Le fichier 2025 a un format différent des autres années (séparateur virgule, encodage cp1252, alors que les autres sont séparés par des points-virgules). Les scripts du projet gèrent ce cas.

### 2. Ollama et modèle Ministral 3B

Télécharger et installer Ollama : https://ollama.com/download

Puis, dans un terminal :

```bash
ollama pull ministral-3:3b
ollama list              # pour vérifier l'installation
```

Ollama doit être installé et actif pour que l'application puisse communiquer avec le LLM.

### 3. Environnement virtuel et dépendances Python

Créer l'environnement virtuel à la racine du projet :

```bash
python -m venv .venv
```

Activer l'environnement virtuel :

```powershell
.venv\Scripts\Activate.ps1      # Windows (PowerShell)
.venv\Scripts\activate.bat      # Windows (CMD)
source .venv/bin/activate       # Linux / macOS
```

Installer les dépendances :

```bash
pip install -r requirements.txt
```

### 4. Préparation des données et du modèle (une seule fois)

À lancer depuis la racine du projet, dans cet ordre :

```bash
python export_meteo.py
```

Ce script télécharge la météo quotidienne de Paris pour 2016-2025 (Open-Meteo) et crée `data/meteo_paris.csv`.

Exécuter ensuite, dans l'ordre de leur numéro, les notebooks du dossier `notebooks/`. Ils préparent les données (`data/processed/*.parquet`), puis le dernier, `03_entrainement_et_evaluation.ipynb`, entraîne les modèles et crée `models/xgb_prevision.joblib`, `models/xgb_reference.joblib` et `models/compteurs.csv`.

```bash
python build_counters.py
```

Ce script crée `data/compteurs.csv`, la liste des compteurs utilisables par l'assistant, à partir des noms des CSV et de la fiche `models/compteurs.csv`.

### 5. Lancement de l'application

```bash
streamlit run app.py
```

Chaque réponse s'accompagne d'un encadré « Outils appelés » qui montre les appels faits par le LLM, leurs arguments et leurs résultats. Un menu latéral permet de choisir le modèle de prévision (voir plus bas).

### 6. Rejouer l'évaluation du tool use

```bash
python evaluate.py v1
python evaluate.py v3
python evaluate.py v4
python evaluate.py v1 eval_questions_new.json
python evaluate.py v3 eval_questions_new.json
python evaluate.py v4 eval_questions_new.json
```

Les résultats détaillés sont enregistrés dans des fichiers `eval_results_*.json`. Le calendrier injecté dans le prompt dépend de la date du jour : un score peut varier légèrement d'un jour à l'autre, et une question formulée avec le nom du jour courant (« jeudi » posée un jeudi) est ambiguë.

## Données utilisées

| Donnée | Source | Licence |
|---|---|---|
| Comptages horaires de vélos à Paris, 2016-2025 | Paris Data, jeu `comptage-velo-historique-donnees-compteurs` | ODbL |
| Météo quotidienne (historique et prévision) | [Open-Meteo](https://open-meteo.com/) | CC BY 4.0 (API gratuite pour un usage non commercial) |
| Jours fériés en France métropolitaine | API `calendrier.api.gouv.fr` (Etalab) | Licence Ouverte 2.0 |

Données météo : Open-Meteo.com.

## IA prédictive : séries temporelles

### Rôle dans l'application

Le modèle prévoit le nombre de cyclistes sur un compteur à partir d'une date. Il est appris sur des données horaires. Pour une journée, l'outil `predict_bike_count` additionne les 24 prévisions horaires, puis additionne les deux sens de circulation d'un site.

Le modèle est entraîné et enregistré en dehors de l'application (`joblib.dump`) et chargé une seule fois au premier appel : l'application ne réentraîne jamais rien.

### Données et séparation des périodes

- Données horaires de 415 compteurs, 9,1 millions de lignes, de 2016 à 2025.
- Séparation **chronologique** : entraînement 2016-2024, test 2025. Aucune donnée de 2025 n'est utilisée pour l'entraînement.
- Pour les expériences, 2016-2023 servent à l'entraînement, 2024 à arrêter l'entraînement au bon moment, 2025 reste réservé au test.

### Métriques

- **MAE** : moyenne des écarts absolus entre la valeur réelle et la prédiction, en vélos par heure et par compteur.
- **RMSE** : racine de la moyenne des carrés des écarts. Elle pénalise davantage les grosses erreurs.

Les deux sont calculées sur 2025, qui n'a pas servi à l'entraînement.

### Expériences (test sur 2025)

| Modèle | MAE | RMSE |
|---|---:|---:|
| Baseline : même heure la semaine précédente | 14,84 | 34,54 |
| Baseline : moyenne par compteur, jour et heure | 21,54 | 42,97 |
| XGBoost : calendrier + compteur | 40,70 | 73,06 |
| + niveau de l'année précédente | 40,15 | 71,03 |
| + niveau de l'année précédente + météo | 40,24 | 71,44 |
| + niveau récent (28 jours, décalé de 7 jours) | 21,47 | 44,82 |
| + niveau récent + météo (modèle sans lags) | 20,24 | 43,09 |
| Avec lags : calendrier + compteur + lags 1 h, 24 h, 168 h | 9,07 | 19,45 |
| Avec lags + niveau de l'année précédente + météo | 9,22 | 20,31 |

Ce qu'on retient :

- Sans information sur le passé, le modèle se trompe de 40 vélos par heure, pire que les baselines. Le niveau de trafic d'un compteur change beaucoup d'une année à l'autre, et 83 des 171 compteurs actifs en 2025 n'existent pas avant 2024.
- Donner le niveau récent du compteur (moyenne sur 28 jours, décalée de 7 jours) divise l'erreur par deux. La météo apporte un gain supplémentaire.
- Les lags courts (heure précédente, veille, semaine précédente) font descendre l'erreur autour de 9, mais ces valeurs ne sont connues que pour prédire à très court terme.
- Les baselines et les modèles ne sont pas évalués exactement sur les mêmes lignes : les écarts sont des indications, pas des preuves.

### Les deux modèles finaux

Réentraînés sur 2016-2024, puis évalués sur 2025 :

| Modèle | Usage | MAE | RMSE |
|---|---|---:|---:|
| `xgb_prevision` (sans lags) | utilisé par l'application, horizon d'au moins 7 jours | 14,34 | 29,88 |
| `xgb_reference` (avec lags) | référence pour le rapport, horizon d'une heure | 8,40 | 17,50 |

Le modèle avec lags est plus précis, mais il a besoin des comptages passés, qui n'existent pas pour une date future : il ne peut pas prévoir l'avenir. Dans l'interface, il n'est disponible que pour les dates couvertes par les données (jusqu'au 31/12/2025), où il rejoue une prévision à 1 heure avec les vrais comptages. C'est le modèle sans lags qui prévoit les dates futures.

Variables du modèle de l'application : compteur, heure, jour de la semaine, mois, week-end, latitude, longitude, niveau récent du compteur, et cinq variables météo (températures minimale et maximale, précipitations, vent maximal, code météo).

Exemple sur le samedi 13 décembre 2025 (boulevard de Sébastopol, deux sens) : 13 654 cyclistes comptés ; 13 215 prévus par le modèle avec lags (−3 %) ; 8 494 prévus par le modèle sans lags (−38 %). C'est un seul jour sur un seul site : une illustration, pas une évaluation. Sur une date passée, le modèle sans lags reçoit le niveau de fin 2025 et non celui des semaines précédentes, ce qui le pénalise.

## IA générative : tool use

### Rôle dans l'application

Le LLM (Ministral 3B, local via Ollama) reçoit la question en langage naturel et décide quels outils appeler. Notre code exécute les fonctions, renvoie les résultats au LLM, qui rédige la réponse. Le LLM ne fait jamais le calcul lui-même.

| Outil | Rôle |
|---|---|
| `find_counter` | traduit un nom de rue en identifiant de site de comptage (liste dans `data/compteurs.csv`) |
| `predict_bike_count` | prévoit le total de cyclistes de la journée, tous sens confondus, avec le modèle XGBoost |
| `get_weather` | météo prévue pour la date (Open-Meteo), utilisée aussi comme entrée du modèle |
| `get_public_holidays` | indique si la date est un jour férié |

Choix de conception, pour compenser les faiblesses d'un petit modèle de 3 milliards de paramètres :

- **Température 0** : les réponses sont reproductibles.
- **Calendrier dans le prompt** : la date du jour et les 14 prochains jours sont fournis au LLM, qui recopie une date au lieu de la calculer.
- **Règles explicites** dans le prompt : appeler toujours les outils pour une prévision, une météo ou un jour férié, ne jamais inventer un identifiant ni un chiffre, ne pas proposer de rue qui ne vient pas de `find_counter`.
- **Garde-fou en code** : si le LLM a trouvé un compteur mais veut répondre sans avoir appelé la prévision, il est relancé (2 fois au maximum). Il n'est pas relancé si le compteur n'existe pas.
- **Boucle bornée** : 5 tours d'outils au maximum.
- **Un identifiant par site** : `find_counter` renvoie un seul identifiant par site, et `predict_bike_count` additionne les sens. Le LLM n'a qu'une valeur à recopier.
- **Choix du modèle dans l'interface** : le modèle sans lags (défaut) prévoit n'importe quelle date ; le modèle avec lags, plus précis, ne fonctionne que pour les dates couvertes par les données (jusqu'au 31/12/2025), car il a besoin des comptages passés. Le choix est un paramètre ajouté par le code, pas décidé par le LLM.

### Expérience : trois versions du prompt

Jeu 1 : 15 questions annotées à la main (outil attendu, date attendue, rue attendue), utilisées pour construire et régler le prompt. Jeu 2 : 8 questions écrites ensuite. Un cas est « parfait » quand l'ensemble des outils appelés est exactement l'ensemble attendu et que les arguments (date, nom de rue) sont corrects.

Les mesures ont été faites deux jours de suite (mercredi 9 et jeudi 10 décembre 2026), car le calendrier injecté dans le prompt change chaque jour. Chaque cellule indique : cas parfaits du jeu 1 + cas parfaits du jeu 2.

| Version | Contenu du prompt | 9 décembre | 10 décembre |
|---|---|---:|---:|
| v1 | calendrier sans étiquettes, règles de base | 10 + 3 = 13/23 | 10 + 2 = 12/23 |
| v3 | + règles « appelle toujours l'outil », conversion des dates, étiquettes « dans N jours » | 13 + 7 = 20/23 | 13 + 6 = 19/23 |
| v4 | + noms de jours supprimés au-delà de 7 jours, « prendre la première date correspondante » | 14 + 8 = **22/23** | 15 + 7 = **22/23** |

Le classement est identique les deux jours, mais les questions qui échouent changent. Le 10 décembre, « Va-t-il pleuvoir jeudi à Paris ? » est ambiguë (nous étions jeudi) : le LLM choisit le jour même et le script attend jeudi prochain, ce qui compte une erreur pour les trois versions.

Erreurs observées :

- **v1** : dates calculées de tête et fausses, réponse de tête aux questions sur les jours fériés sans appeler l'outil, appel de la météo et des jours fériés alors qu'aucun compteur n'a été trouvé.
- **v3** : un jour de la semaine placé à la mauvaise semaine (le calendrier contient chaque jour deux fois), une année erronée (2022) dans un seul des appels d'une même question, et un appel supplémentaire pour une date voisine après une erreur d'outil.
- **v4** : une année erronée (2022) dans un appel de jour férié le 9 décembre ; le 10 décembre, seule la question ambiguë « jeudi » échoue.

Enseignement : moins le LLM calcule, mieux il fait. Fournir un calendrier prérempli et des règles précises corrige la plupart des erreurs d'un petit modèle, mais pas toutes.

## Limites constatées

**Données et modèle**

- **Niveau récent périmé.** Les données s'arrêtent au 31 décembre 2025. Pour une date de 2026, l'application utilise le niveau du compteur de fin 2025, alors que le modèle a été évalué avec un niveau datant de 7 jours avant la date. Les erreurs mesurées (MAE 14,34) ne s'appliquent donc pas telles quelles aux prévisions de l'application, et leur erreur réelle n'est pas mesurée.
- **Erreur sur le total journalier, mesurée dans les conditions de l'application** (`python test_modeles.py` : 237 cas, 20 compteurs tirés au hasard × 12 jours répartis sur 2025, avec le niveau de fin 2025). Modèle sans lags : erreur relative 24,1 % (MAE 479 vélos par jour), biais −11,2 %. Modèle avec lags : 7,0 %, biais +0,2 %. Baseline « même jour la semaine d'avant » : 20,0 %, mais elle exige les comptages de la semaine précédente, que l'application n'a pas pour 2026. L'erreur relative est la somme des écarts absolus divisée par la somme des comptages réels ; le biais est la même somme avec les signes.
- **Le modèle sans lags sous-estime hors de la saison de son niveau de référence** : biais de −18 % à −31 % de mai à novembre (sauf août), entre −2 % et +10 % de janvier à mars, −22 % en décembre. Le niveau de fin 2025, fêtes comprises, est trop bas pour les mois à fort trafic. En avril, le biais est de +91 % : la date testée, le 21 avril 2025, est le lundi de Pâques, un jour férié que le modèle ne connaît pas. Chaque mois ne repose que sur une vingtaine de cas : ces chiffres sont indicatifs.
- **Pas de jours fériés dans le modèle.** L'assistant les mentionne pour justifier sa réponse, mais ils ne changent pas le chiffre.
- **Météo observée à l'entraînement, prévue à l'usage**, et la prévision météo n'est disponible qu'environ 16 jours à l'avance : au-delà, l'outil de prévision renvoie une erreur.
- **136 compteurs retenus sur 415, regroupés en 86 sites.** Ne sont gardés que les compteurs connus du modèle (présents avant 2025) avec un niveau récent. Quand un même sens a deux identifiants (anciens et nouveaux capteurs), seul le plus actif est gardé : une partie du trafic (capteurs secondaires) n'est pas comptée.
- **Le modèle avec lags n'est utilisable que sur des dates passées** : il rejoue une prévision à 1 heure avec les vrais comptages, ce qui n'est pas une prévision réelle.

**Tool use**

- **Évaluation limitée** : 23 questions, résultats indicatifs. Le prompt a été réglé à partir des erreurs observées sur ces mêmes questions, donc les scores de v3 et v4 sont optimistes. La question sur une rue inconnue a servi à régler le garde-fou.
- **L'évaluation vérifie les appels d'outils, pas la justesse de la réponse finale.**
- **Un petit modèle fait encore des erreurs aléatoires** (une année fausse dans un appel, un jour de la semaine mal choisi) malgré le calendrier et les règles.
- **Avec le modèle avec lags, le LLM remplace parfois l'année d'une date passée (2025) par celle du calendrier (2026)** : l'outil refuse alors la prévision, ce qui évite d'inventer un chiffre.
- **Le calendrier couvre 14 jours** : une question sur une date plus lointaine n'est pas garantie.
- **Chaque question est indépendante** : l'assistant ne garde pas la conversation en mémoire (« et dimanche ? » ne fonctionne pas).
- **Les scores varient avec la date de lancement**, car le calendrier injecté change chaque jour.

## Structure du dépôt

```
app.py                      interface Streamlit
evaluate.py                 évaluation du tool use
eval_questions.json         jeu 1 (15 questions annotées)
eval_questions_new.json     jeu 2 (8 questions)
export_meteo.py             télécharge la météo 2016-2025
build_counters.py           crée data/compteurs.csv
src/assistant/llm.py        boucle de tool use avec Ollama, prompts v1 à v4
src/assistant/tools.py      outils : compteurs, prévision, météo, jours fériés
src/prediction/predict.py   prévision journalière à partir des modèles XGBoost
notebooks/                  préparation des données, entraînement, évaluation
models/                     modèles .joblib et fiche des compteurs
data/                       données (non versionnées) : raw/, processed/
```