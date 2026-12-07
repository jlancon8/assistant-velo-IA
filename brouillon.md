## Partie IA générative : tool use

**Rôle.** Le LLM (Ministral 3B, local via Ollama) reçoit une question en langage
naturel et choisit lui-même quels outils appeler : `find_counter` (rue → compteur),
`predict_bike_count` (prévision), `get_weather` (Open-Meteo), `get_public_holidays`
(API Etalab). Notre code exécute les fonctions, renvoie les résultats au LLM, qui
rédige la réponse. Sans le tool use, le LLM inventerait les chiffres.

**Expérience.** 15 questions annotées à la main (outils et arguments attendus),
température 0. On compare trois versions du prompt système :

| Version | Contenu | Cas parfaits |
|---|---|---|
| v1 | prompt de base | 11/15 |
| v2 | + règles « appelle toujours l'outil » + étiquettes demain/après-demain | 13/15 |
| v3 | + étiquettes « dans N jours » sur tout le calendrier | 15/15 |

Principal enseignement : un petit modèle calcule mal les dates ; fournir un
calendrier prérempli supprime ce calcul et corrige les erreurs.
Validation sur 8 questions non vues pendant le réglage : XX/8 (à compléter).

**Limites.**
- Le prompt a été réglé sur le jeu d'évaluation : le score de v3 est optimiste.
- 15 questions : résultats indicatifs, pas statistiques.
- Le calendrier couvre 14 jours : « dans 20 jours » n'est pas géré.
- La météo prévue n'est disponible qu'environ 16 jours à l'avance.
- L'évaluation vérifie les appels d'outils, pas la justesse de la réponse finale.
- Un 3B peut oublier un outil malgré le prompt ; un garde-fou en code relance
  le LLM si `predict_bike_count` n'a pas été appelé.
- Chaque question est indépendante (pas de mémoire de la conversation).