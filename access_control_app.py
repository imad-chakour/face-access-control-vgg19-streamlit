"""
Application principale de contrôle d'accès intelligent par reconnaissance faciale
"""

import streamlit as st
import cv2
import numpy as np
import time
import os
from datetime import datetime
from database import DatabaseManager
from access_control import AccessControlSystem
import pandas as pd

# Configuration de la page
st.set_page_config(
    page_title="Système de Contrôle d'Accès Intelligent",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Styles personnalisés
st.markdown("""
<style>
.main-title {
    font-size: 3rem;
    color: #1E3A8A;
    text-align: center;
    margin-bottom: 1rem;
}
.sub-title {
    font-size: 1.2rem;
    color: #4B5563;
    text-align: center;
    margin-bottom: 2rem;
}
.access-granted {
    background-color: #10B981;
    color: white;
    padding: 1rem;
    border-radius: 0.5rem;
    text-align: center;
    font-size: 1.4rem;
    font-weight: bold;
}
.access-denied {
    background-color: #EF4444;
    color: white;
    padding: 1rem;
    border-radius: 0.5rem;
    text-align: center;
    font-size: 1.4rem;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<h1 class="main-title">Système de Contrôle d\'Accès Intelligent</h1>',
    unsafe_allow_html=True
)
st.markdown(
    '<p class="sub-title">Reconnaissance faciale en temps réel et gestion des autorisations</p>',
    unsafe_allow_html=True
)

# Initialisation des ressources
@st.cache_resource
def init_system():
    db = DatabaseManager()
    model_path = 'facial_recognition_vgg19_lfw.keras'

    if not os.path.exists(model_path):
        st.error(f"Modèle introuvable : {model_path}")
        return None, None

    try:
        access_system = AccessControlSystem(model_path, db)
        return access_system, db
    except Exception as e:
        st.error(f"Erreur d'initialisation : {e}")
        return None, None

access_system, db = init_system()

# État de session
if 'recognition_active' not in st.session_state:
    st.session_state.recognition_active = False
if 'video_capture' not in st.session_state:
    st.session_state.video_capture = None
if 'last_access_result' not in st.session_state:
    st.session_state.last_access_result = None
if 'access_history' not in st.session_state:
    st.session_state.access_history = []

# Barre latérale
with st.sidebar:
    st.markdown("## Paramètres du système")

    if access_system is None:
        st.error("Le système n'est pas opérationnel.")
        st.stop()

    st.divider()

    st.markdown("### Paramètres de détection")

    confidence_threshold = st.slider(
        "Seuil de confiance",
        0.0, 1.0, 0.7, 0.05
    )

    min_size = st.slider(
        "Taille minimale du visage (px)",
        50, 200, 100
    )

    scale_factor = st.slider(
        "Facteur d'échelle",
        1.01, 1.5, 1.1, 0.01,
        format="%.2f"
    )

    min_neighbors = st.slider(
        "Voisins minimum",
        1, 10, 5
    )

    st.divider()

    st.markdown("### Statistiques (24 heures)")
    stats = db.get_access_stats(days=1)

    col1, col2 = st.columns(2)
    col1.metric("Accès autorisés", stats['authorized'])
    col2.metric("Accès refusés", stats['denied'])

    st.metric("Taux de réussite", f"{stats['success_rate']:.1f}%")

    st.divider()

    st.markdown("### Administration")
    if st.button("Accéder à l'interface d'administration", use_container_width=True):
        st.info("Veuillez ouvrir le fichier admin_interface.py dans un nouvel onglet.")

# Zone principale
col_main, col_info = st.columns([2, 1])

with col_main:
    st.markdown(
        f"### Statut du système : {'ACTIF' if st.session_state.recognition_active else 'INACTIF'}"
    )
    st.divider()

    video_placeholder = st.empty()
    access_info_placeholder = st.empty()

with col_info:
    st.markdown("### Commandes")

    if not st.session_state.recognition_active:
        if st.button("Démarrer le contrôle d'accès", type="primary", use_container_width=True):
            st.session_state.recognition_active = True
            st.rerun()
    else:
        if st.button("Arrêter le système", type="secondary", use_container_width=True):
            st.session_state.recognition_active = False
            if st.session_state.video_capture:
                st.session_state.video_capture.release()
                st.session_state.video_capture = None
            st.rerun()

    st.divider()

    st.markdown("### Dernière tentative d'accès")

    if st.session_state.last_access_result:
        r = st.session_state.last_access_result
        if r['authorized']:
            st.success(
                f"{r['user_name']} — Accès autorisé\n\nConfiance : {r['confidence']:.1%}"
            )
        else:
            st.error(
                f"{r['user_name']} — Accès refusé\n\nMotif : {r['reason']}"
            )

    st.divider()

    st.markdown("### Historique récent")
    if st.session_state.access_history:
        for entry in st.session_state.access_history[-5:]:
            st.write(
                f"{entry['time']} — {entry['user_name']} — "
                f"{'Autorisé' if entry['authorized'] else 'Refusé'}"
            )
    else:
        st.info("Aucune tentative enregistrée.")

# Fonction principale
def run_access_control():
    try:
        if st.session_state.video_capture is None:
            st.session_state.video_capture = cv2.VideoCapture(0)
            if not st.session_state.video_capture.isOpened():
                st.error("Impossible d'accéder à la webcam.")
                st.session_state.recognition_active = False
                return

        ret, frame = st.session_state.video_capture.read()
        if not ret:
            st.warning("Lecture vidéo impossible.")
            return

        frame = cv2.flip(frame, 1)

        processed_frame, results = access_system.process_frame(
            frame,
            confidence_threshold=confidence_threshold,
            draw_results=True
        )

        frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
        video_placeholder.image(frame_rgb, channels="RGB", use_column_width=True)

        if results:
            latest = results[0]
            st.session_state.last_access_result = latest

            timestamp = datetime.now().strftime("%H:%M:%S")
            st.session_state.access_history.append({
                'time': timestamp,
                'user_name': latest['user_name'],
                'authorized': latest['authorized'],
                'confidence': latest['confidence']
            })

            if len(st.session_state.access_history) > 50:
                st.session_state.access_history = st.session_state.access_history[-50:]

            with access_info_placeholder.container():
                if latest['authorized']:
                    st.markdown(
                        f"<div class='access-granted'>Accès autorisé<br>"
                        f"{latest['user_name']}<br>"
                        f"Niveau : {latest['access_level']}<br>"
                        f"Confiance : {latest['confidence']:.1%}</div>",
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f"<div class='access-denied'>Accès refusé<br>"
                        f"{latest['user_name']}<br>"
                        f"{latest['reason']}</div>",
                        unsafe_allow_html=True
                    )
        else:
            access_info_placeholder.info(
                "Aucun visage détecté. Veuillez vous positionner face à la caméra."
            )

    except Exception as e:
        st.error(f"Erreur système : {e}")
        st.session_state.recognition_active = False

# Boucle temps réel
if st.session_state.recognition_active:
    run_access_control()
    time.sleep(0.03)
    st.rerun()
else:
    video_placeholder.info(
        "Le système est prêt. Démarrez le contrôle d'accès pour commencer."
    )

# Pied de page
st.divider()
st.markdown(
    "<div style='text-align:center;color:#666;font-size:0.9rem;'>"
    "Système de contrôle d'accès intelligent par reconnaissance faciale<br>"
    "VGG19 – SQLite – Interface Streamlit"
    "</div>",
    unsafe_allow_html=True
)
