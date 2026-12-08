import streamlit as st

from src.assistant.llm import ask_llm

st.title("Assistant vélo Paris")
st.caption("Pose une question sur l'affluence à vélo, la météo ou les jours fériés.")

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
            answer, calls = ask_llm(question)
        st.markdown(answer)
        show_calls(calls)

    st.session_state.history.append(
        {"role": "assistant", "content": answer, "calls": calls}
    )