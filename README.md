## Prérequis et installation

Avant de lancer l'application, les éléments suivants doivent être installés.

### 1. Données de comptage vélo

Télécharger les données depuis Paris Data :

https://opendata.paris.fr/explore/dataset/comptage-velo-historique-donnees-compteurs/information/

Télécharger les fichiers CSV compressés `donnees-compteurs` des années 2016 à 2025, puis les placer dans data le dossier `data/`.

Les fichiers `donnees-sites-comptage` ne sont pas nécessaires.

### 2. Ollama et modèle Ministral 3B

Télécharger et installer Ollama :

https://ollama.com/download

Une fois installé, ouvrir un terminal et télécharger le modèle Ministral 3B :

```bash
ollama pull ministral-3:3b
```

Pour vérifier son installation :

```bash
ollama list
```

Pour tester le modèle :

```bash
ollama run ministral-3:3b
```

Ollama doit être installé et actif pour permettre à l'application de communiquer avec le LLM.

Aucune clé API n'est nécessaire : le modèle fonctionne localement sur l'ordinateur.

### 3. Dépendances Python

Installer les dépendances du projet :

```bash
pip install -r requirements.txt
```

### 4. Lancement de l'application

```bash
streamlit run app.py
```

*