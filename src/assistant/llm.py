import ollama
from datetime import date, timedelta
import os
from src.assistant.tools import (
    predict_bike_count,
    get_weather,
    get_public_holidays,
    find_counter,
)

MODEL = os.environ.get("OLLAMA_MODEL", "ministral-3:3b")
MAX_TOURS = 5  # évite une boucle infinie si le LLM insiste
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


# Déclaration des outils accessibles au LLM
tools = [
    {
        "type": "function",
        "function": {
            "name": "predict_bike_count",
            "description": "Prévoir le nombre de cyclistes sur une journée pour un site de comptage.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date_prevision": {
                        "type": "string",
                        "description": "Date au format YYYY-MM-DD"
                    },
                    "counter_id": {
                        "type": "string",
                        "description": "Identifiant renvoyé par find_counter, à recopier tel quel"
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
    },
    {
        "type": "function",
        "function": {
            "name": "find_counter",
            "description": "Trouver l'identifiant du compteur vélo situé dans une rue ou un boulevard de Paris.",
            "parameters": {
                "type": "object",
                "properties": {
                    "street_name": {
                        "type": "string",
                        "description": "Nom de la rue, ex. 'Sébastopol'"
                    }
                },
                "required": ["street_name"]
            }
        }
    }
]


available_functions = {
    "predict_bike_count": predict_bike_count,
    "get_weather": get_weather,
    "get_public_holidays": get_public_holidays,
    "find_counter": find_counter,
}


def build_system_prompt(version: str = "v3", modele: str = "prevision") -> str:
    """
    v1 : calendrier sans étiquettes, règles de base
    v2 : v1 + 4 règles supplémentaires + étiquettes aujourd'hui/demain/après-demain
    v3 : v2 + étiquettes « dans N jours » sur tout le calendrier
    """
    today = date.today()
    jours = [today + timedelta(days=n) for n in range(14)]



    def label(n: int) -> str:
        if version == "v1":
            return ""
        if n == 0:
            return " (aujourd'hui)"
        if n == 1:
            return " (demain)"
        if n == 2:
            return " (après-demain)"
        return f" (dans {n} jours)" if version in ("v3", "v4") else ""

    calendrier = "\n".join(
        (
            f"- {d.isoformat()} : dans {n} jours"   # v4 : pas de nom de jour après 7 jours
            if version == "v4" and n >= 7
            else f"- {JOURS[d.weekday()]} : {d.isoformat()}{label(n)}"
        )
        for n, d in enumerate(jours)
    )

    prompt = (
        "Tu es un assistant spécialisé dans les déplacements à vélo à Paris. "
        "Réponds toujours en français.\n"
        f"Aujourd'hui : {JOURS[today.weekday()]} {today.isoformat()}.\n"
        "Calendrier des 14 prochains jours (utilise ces dates exactes, "
        "ne calcule jamais une date toi-même) :\n"
        f"{calendrier}\n\n"
        "Règles :\n"
        "- Pour trouver un compteur à partir d'une rue, appelle find_counter.\n"
        "- Pour toute question sur le nombre de cyclistes, appelle TOUJOURS "
        "predict_bike_count, get_weather ET get_public_holidays, puis "
        "justifie la prévision avec la météo et le calendrier.\n"
        "- N'invente jamais un identifiant de compteur ni un résultat d'outil.\n"
        "- Ta réponse doit citer le predicted_count renvoyé par "
        "predict_bike_count. Ne donne jamais un nombre qui ne vient pas "
        "d'un outil.\n"
    )

    if version in ("v2", "v3", "v4"):
        prompt += (
            "- Si find_counter ne trouve aucun compteur, dis-le à "
            "l'utilisateur sans essayer d'autres rues.\n"
            "- Si on te demande si une date est un jour férié, appelle "
            "TOUJOURS get_public_holidays, même si tu crois connaître la "
            "réponse.\n"
            "- Si on te demande la météo, appelle TOUJOURS get_weather.\n"
            "- Pour une date absolue (ex. 1er janvier 2027), convertis-la "
            "en YYYY-MM-DD.\n"
            "- Ne propose jamais de rue ou de compteur qui ne vient pas "
            "d'un résultat de find_counter.\n"
        )


    if version == "v4":
        prompt += (
            "- Pour un jour de la semaine (ex. samedi), prends la première "
            "date correspondante du calendrier.\n"
        )

    if modele == "reference":
        prompt += (
            "- Pour une date passée, garde exactement l'année indiquée par "
            "l'utilisateur : ne la remplace jamais par l'année en cours.\n"
        )


    return prompt


def ask_llm(message: str, prompt_version: str = "v3", modele: str = "prevision"):
    messages = [
        {"role": "system", "content": build_system_prompt(prompt_version, modele)},
        {"role": "user", "content": message},
    ]
    tool_log = []

    def chat():
        return ollama.chat(
            model=MODEL,
            messages=messages,
            tools=tools,
            options={"temperature": 0},
        )

    response = chat()
    tours = 0
    relances = 0

    while tours < MAX_TOURS:
        if response.message.tool_calls:
            tours += 1
            messages.append(response.message)

            for tool_call in response.message.tool_calls:
                name = tool_call.function.name
                args = dict(tool_call.function.arguments)
                if name == "predict_bike_count":
                    args["modele"] = modele   # choisi dans l'interface, pas par le LLM
                function = available_functions.get(name)
                if function is None:
                    result = {"error": "Outil inconnu"}
                else:
                    try:
                        result = function(**args)
                    except Exception as error:
                        result = {"error": str(error)}

                tool_log.append({"tool": name, "arguments": args, "result": result})
                messages.append({
                    "role": "tool",
                    "tool_name": name,
                    "content": str(result),
                })

            response = chat()
            continue

        # Le LLM veut conclure : on vérifie qu'il n'a pas oublié la prévision
        appeles = {c["tool"] for c in tool_log}
        compteur_trouve = any(
            c["tool"] == "find_counter" and "matches" in c["result"]
            for c in tool_log
        )
        if (
            compteur_trouve
            and "predict_bike_count" not in appeles
            and relances < 2
        ):
            relances += 1
            messages.append(response.message)
            messages.append({
                "role": "user",
                "content": (
                    "Tu n'as pas appelé predict_bike_count. Appelle-le "
                    "maintenant avec le counter_id trouvé, puis base ta "
                    "réponse sur son résultat."
                ),
            })
            response = chat()
            continue

        break

    return response.message.content or "Je n'ai pas réussi à répondre : trop d'appels d'outils.", tool_log

if __name__ == "__main__":
    question = "Combien de cyclistes passeront samedi boulevard de Sébastopol ?"

    print("Question :", question)
    answer, calls = ask_llm(question)

    print("\nOutils appelés :")
    for call in calls:
        print(f"- {call['tool']}({call['arguments']}) -> {call['result']}")

    print("\nRéponse :", answer)