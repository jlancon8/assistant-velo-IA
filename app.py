import streamlit as st

from src.assistant.llm import ask_llm

MODELES = {
    "Sans lags : prévision (par défaut)": "prevision",
    "Avec lags : référence (dates passées)": "reference",
}

st.title("Assistant vélo Paris")
st.caption("Pose une question sur l'affluence à vélo, la météo ou les jours fériés.")

choix = st.sidebar.radio("Modèle de prévision", list(MODELES))
st.sidebar.caption(
    "Le modèle sans lags prévoit n'importe quelle date. Le modèle avec lags est "
    "plus précis (MAE 8,4 contre 14,3) mais il a besoin des comptages passés : "
    "il ne fonctionne que pour une date jusqu'au 31/12/2025, par exemple "
    "« Combien de cyclistes le 13 décembre 2025 boulevard de Sébastopol ? »."
)

if "history" not in st.session_state:
    st.session_state.history = []


def show_calls(calls):
    if calls:
        with st.expander("Outils appelés"):
            for call in calls:
                st.write(f"**{call['tool']}**")
                st.json({"arguments": call["arguments"], "résultat": call["result"]})


for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        show_calls(msg.get("calls"))

question = st.chat_input("Ex. : Combien de cyclistes samedi boulevard de Sébastopol ?")

if question:
    st.session_state.history.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Réflexion en cours..."):
            try:
                answer, calls = ask_llm(question, modele=MODELES[choix])
            except Exception as error:
                answer = f"Impossible de joindre le LLM. Ollama est-il lancé ? ({error})"
                calls = []
        st.markdown(answer)
        show_calls(calls)

    st.session_state.history.append(
        {"role": "assistant", "content": answer, "calls": calls}
    )