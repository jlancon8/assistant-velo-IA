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



## Présentation

Application web qui combine **séries temporelles** (IA prédictive) et **tool use**
(IA générative) : un assistant répond en langage naturel à « combien de cyclistes
passeront samedi boulevard de Sébastopol ? » en appelant un modèle de prévision,
la météo et le calendrier des jours fériés, puis en justifiant sa réponse.

## Données

| Donnée | Source | Licence |
|---|---|---|
| Comptages vélo Paris (2016-2025) | Paris Data, `comptage-velo-historique-donnees-compteurs` | ODbL |
| Météo (historique et prévision) | Open-Meteo | CC BY 4.0 |
| Jours fériés | API Etalab `calendrier.api.gouv.fr` | Licence Ouverte 2.0 |

(Vérifie chaque licence sur la page du jeu de données avant de rendre.)

## IA prédictive : séries temporelles
*(à compléter avec ton binôme : modèle choisi, variables, métrique, split temporel,
baseline contre modèle, résultats)*

## IA générative : tool use

**Rôle.** Le LLM (Ministral 3B, local via Ollama) choisit lui-même quels outils
appeler : `find_counter` (rue → compteur), `predict_bike_count` (prévision du
modèle), `get_weather`, `get_public_holidays`. Notre code exécute les fonctions
et renvoie les résultats au LLM, qui rédige la réponse. Sans tool use, le LLM
inventerait les chiffres.

**Expérience.** 15 questions annotées à la main (outils et arguments attendus),
température 0, trois versions du prompt système :

| Version | Contenu | Cas parfaits |
|---|---|---|
| v1 | prompt de base | 11/15 |
| v2 | + règles « appelle toujours l'outil » + étiquettes demain/après-demain | 13/15 |
| v3 | + étiquettes « dans N jours » sur tout le calendrier | 15/15 |

Enseignement : un petit modèle calcule mal les dates ; un calendrier prérempli
supprime ce calcul. Validation sur 8 questions non vues pendant le réglage : XX/8.

Un garde-fou en code relance le LLM s'il oublie `predict_bike_count`.

## Limites
- Prompt réglé sur le jeu d'évaluation : le score de v3 est optimiste.
- 15 questions : résultats indicatifs.
- Le calendrier couvre 14 jours ; la météo prévue ~16 jours.
- L'évaluation vérifie les appels d'outils, pas la justesse de la réponse.
- Un 3B peut oublier un outil malgré le prompt.
- Modèle entraîné sur la météo observée, utilisé avec la météo prévue.
- Chaque question est indépendante (pas de mémoire de conversation).