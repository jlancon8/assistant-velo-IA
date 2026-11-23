
import ollama

from src.assistant.tools import (
    predict_bike_count,
    get_weather,
    get_public_holidays
)

MODEL = "ministral-3:3b"

# Déclaration des outils accessibles au LLM
tools = [
    {
        "type": "function",
        "function": {
            "name": "predict_bike_count",
            "description": "Prévoir le nombre de vélos à une date donnée sur un compteur parisien.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date_prevision": {
                        "type": "string",
                        "description": "Date au format YYYY-MM-DD"
                    },
                    "counter_id": {
                        "type": "string",
                        "description": "Identifiant du compteur vélo"
                    }
                },
                "required": ["date_prevision", "counter_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Obtenir la météo prévue à Paris pour une date donnée.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date_prevision": {"type": "string"},
                    "location": {"type": "string"}
                },
                "required": ["date_prevision"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_public_holidays",
            "description": "Vérifier si une date correspond à un jour férié.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date_prevision": {"type": "string"}
                },
                "required": ["date_prevision"]
            }
        }
    }
]

# Association entre les noms des outils et les fonctions Python
available_functions = {
    "predict_bike_count": predict_bike_count,
    "get_weather": get_weather,
    "get_public_holidays": get_public_holidays
}


def ask_llm(message: str):

    messages = [
        {
            "role": "system",
            "content": (
                "Tu es un assistant spécialisé dans les déplacements "
                "à vélo à Paris. Réponds toujours en français. "
                "Utilise les outils disponibles lorsque la question "
                "nécessite une prédiction, une météo ou une information "
                "sur les jours fériés. N'invente jamais les résultats "
                "des outils."
            )
        },
        {
            "role": "user",
            "content": message
        }
    ]

    # Premier appel : le LLM analyse la question
    response = ollama.chat(
        model=MODEL,
        messages=messages,
        tools=tools
    )

    # Boucle pour exécuter les outils demandés
    while response.message.tool_calls:

        messages.append(response.message)

        for tool_call in response.message.tool_calls:

            function_name = tool_call.function.name
            function_args = tool_call.function.arguments

            print(f"Outil appelé : {function_name}")
            print(f"Arguments : {function_args}")

            function = available_functions.get(function_name)

            if function is None:
                result = {"error": "Outil inconnu"}
            else:
                try:
                    result = function(**function_args)
                except Exception as error:
                    result = {"error": str(error)}

            # Retourner le résultat de l'outil au LLM
            messages.append({
                "role": "tool",
                "content": str(result)
            })

        # Le LLM analyse le résultat et formule sa réponse
        response = ollama.chat(
            model=MODEL,
            messages=messages,
            tools=tools
        )

    return response.message.content


if __name__ == "__main__":

    question = (
        "Combien de vélos sont prévus le 1er mai 2026 "
        "sur le compteur 1001 ? Vérifie aussi si c'est un jour férié."
    )

    print("\nQuestion :", question)
    print("\nRéponse :", ask_llm(question))
