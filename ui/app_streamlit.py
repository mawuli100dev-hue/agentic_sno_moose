# ui/app_streamlit.py

import os
import sys
import uuid
from datetime import datetime

import streamlit as st

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.supervisor.agent import executer_supervisor_stream as executer_agent_stream

st.set_page_config(page_title="Dust Agent", layout="wide")


if "conversations" not in st.session_state:
    st.session_state.conversations = {}
if "conversation_active" not in st.session_state:
    st.session_state.conversation_active = None


def nouvelle_conversation():
    conv_id = str(uuid.uuid4())
    st.session_state.conversations[conv_id] = {
        "titre": "Nouvelle discussion",
        "messages": [],
        "created_at": datetime.now().isoformat(),
    }
    st.session_state.conversation_active = conv_id


def normaliser_images(valeur):
    if not valeur:
        return []
    if isinstance(valeur, str):
        return [valeur]
    return list(valeur)


def afficher_images(chemins, prefixe_cle):
    for chemin in normaliser_images(chemins):
        if chemin and os.path.exists(chemin):
            st.image(chemin)
            extension = os.path.splitext(chemin)[1].lower()
            mime = "image/gif" if extension == ".gif" else "image/png"
            libelle = "🎬 Télécharger l'animation" if extension == ".gif" else "📥 Télécharger la carte"
            with open(chemin, "rb") as f:
                st.download_button(
                    libelle,
                    data=f,
                    file_name=os.path.basename(chemin),
                    mime=mime,
                    key=f"{prefixe_cle}_{chemin}",
                )


with st.sidebar:
    st.title("💬 Discussions")
    if st.button("➕ Nouvelle discussion", use_container_width=True):
        nouvelle_conversation()

    st.divider()

    for conv_id, conv in sorted(
        st.session_state.conversations.items(),
        key=lambda x: x[1]["created_at"], reverse=True
    ):
        actif = conv_id == st.session_state.conversation_active
        label = f"{'🟢 ' if actif else ''}{conv['titre']}"
        if st.button(label, key=f"btn_{conv_id}", use_container_width=True):
            st.session_state.conversation_active = conv_id


if st.session_state.conversation_active is None:
    nouvelle_conversation()


conv_active = st.session_state.conversations[st.session_state.conversation_active]

st.title("🌍 Agent Dust Deposition")


for msg in conv_active["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        afficher_images(msg.get("image_paths"), prefixe_cle=f"dl_{id(msg)}")


entree = st.chat_input(
    "Écrire une question de suivi",
    accept_file=True,
    file_type=["zip"],
)


if entree:
    prompt = entree.text if hasattr(entree, "text") else entree
    fichier_shp = entree.files[0] if hasattr(entree, "files") and entree.files else None

    if not prompt:
        prompt = "Analyse le fichier joint et propose-moi une carte adaptée."

    conv_active["messages"].append({"role": "user", "content": prompt})
    if conv_active["titre"] == "Nouvelle discussion":
        conv_active["titre"] = prompt[:40]

    with st.chat_message("user"):
        st.markdown(prompt)
        if fichier_shp:
            st.caption(f"📎 {fichier_shp.name}")

    with st.chat_message("assistant"):
        placeholder = st.empty()
        texte_complet = ""
        images_generees = []

        for morceau, chemin_image in executer_agent_stream(
            prompt, conv_active["messages"], fichier_shp
        ):
            texte_complet += morceau
            placeholder.markdown(texte_complet + "▌")
            if chemin_image:
                for chemin in normaliser_images(chemin_image):
                    if chemin not in images_generees:
                        images_generees.append(chemin)

        placeholder.markdown(texte_complet if texte_complet else "Je n'ai pas pu traiter cette demande.")

        afficher_images(images_generees, prefixe_cle="dl_new")

    conv_active["messages"].append({
        "role": "assistant",
        "content": texte_complet,
        "image_paths": images_generees,
    })