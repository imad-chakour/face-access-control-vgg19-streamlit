"""
Interface d'administration pour le système de contrôle d'accès
"""

import streamlit as st
from database import DatabaseManager
from datetime import datetime, timedelta
import pandas as pd
import os

# Configuration de la page
st.set_page_config(
    page_title="Administration - Système de Contrôle d'Accès",
    layout="wide"
)

# Initialisation de la base de données
@st.cache_resource
def get_db():
    return DatabaseManager()

db = get_db()

# Titre principal
st.title("Administration du Système de Contrôle d'Accès")
st.markdown("---")

# Menu latéral
menu = st.sidebar.selectbox(
    "Menu principal",
    [
        "Gestion des utilisateurs",
        "Journaux d'accès",
        "Alertes de sécurité",
        "Statistiques"
    ]
)

# =======================
# GESTION DES UTILISATEURS
# =======================
if menu == "Gestion des utilisateurs":
    st.header("Gestion des utilisateurs")

    tab1, tab2, tab3 = st.tabs(
        ["Liste des utilisateurs", "Ajouter un utilisateur", "Modifier un utilisateur"]
    )

    # ---- Liste des utilisateurs ----
    with tab1:
        st.subheader("Liste des utilisateurs")

        col1, col2 = st.columns(2)
        with col1:
            show_inactive = st.checkbox("Afficher les utilisateurs désactivés")
        with col2:
            if st.button("Actualiser"):
                st.rerun()

        users = db.get_all_users(active_only=not show_inactive)

        if users:
            df_data = []
            for user in users:
                df_data.append({
                    "ID": user["id"],
                    "Nom": user["name"],
                    "Rôle": user["role"],
                    "Niveau d'accès": user["access_level"],
                    "Statut": "Actif" if user["is_active"] else "Inactif",
                    "Horaires": f"{user['access_hours_start']} - {user['access_hours_end']}",
                    "Créé le": user["created_at"][:10] if user["created_at"] else "N/A"
                })

            df = pd.DataFrame(df_data)
            st.dataframe(df, use_container_width=True, hide_index=True)

            st.subheader("Actions administratives")

            col1, col2, col3 = st.columns(3)

            with col1:
                user_id = st.number_input("ID de l'utilisateur à activer", min_value=1)
                if st.button("Activer"):
                    if db.activate_user(user_id):
                        st.success("Utilisateur activé avec succès.")
                        st.rerun()
                    else:
                        st.error("Échec de l'activation.")

            with col2:
                user_id = st.number_input("ID de l'utilisateur à désactiver", min_value=1)
                if st.button("Désactiver"):
                    if db.update_user(user_id, is_active=0):
                        st.success("Utilisateur désactivé avec succès.")
                        st.rerun()
                    else:
                        st.error("Échec de la désactivation.")

            with col3:
                user_id = st.number_input("ID de l'utilisateur à supprimer", min_value=1)
                if st.button("Supprimer", type="primary"):
                    if db.delete_user(user_id):
                        st.success("Utilisateur supprimé avec succès.")
                        st.rerun()
                    else:
                        st.error("Échec de la suppression.")
        else:
            st.info("Aucun utilisateur trouvé.")

    # ---- Ajouter un utilisateur ----
    with tab2:
        st.subheader("Ajouter un nouvel utilisateur")

        with st.form("add_user_form"):
            name = st.text_input(
                "Nom de l'utilisateur",
                help="Le nom doit correspondre à l'identité reconnue par le modèle facial."
            )
            role = st.selectbox("Rôle", ["user", "admin", "manager", "guest"])
            access_level = st.slider(
                "Niveau d'accès",
                1, 5, 1,
                help="1 = accès restreint, 5 = accès complet"
            )

            col1, col2 = st.columns(2)
            with col1:
                start_time = st.time_input(
                    "Heure de début",
                    value=datetime.strptime("00:00", "%H:%M").time()
                )
            with col2:
                end_time = st.time_input(
                    "Heure de fin",
                    value=datetime.strptime("23:59", "%H:%M").time()
                )

            allowed_days = st.multiselect(
                "Jours autorisés",
                ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
                default=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            )

            submitted = st.form_submit_button("Ajouter l'utilisateur", type="primary")

            if submitted:
                if not name:
                    st.error("Le nom de l'utilisateur est obligatoire.")
                else:
                    try:
                        user_id = db.add_user(
                            name=name,
                            role=role,
                            access_level=access_level,
                            access_hours_start=start_time.strftime("%H:%M"),
                            access_hours_end=end_time.strftime("%H:%M"),
                            allowed_days=",".join(allowed_days)
                        )
                        st.success(f"Utilisateur ajouté avec succès (ID : {user_id}).")
                        st.info(
                            "Remarque : l'utilisateur doit être reconnu par le modèle de reconnaissance faciale."
                        )
                    except ValueError as e:
                        st.error(str(e))

    # ---- Modifier un utilisateur ----
    with tab3:
        st.subheader("Modifier un utilisateur")

        user_id = st.number_input("ID de l'utilisateur", min_value=1)

        if st.button("Charger les informations"):
            user = db.get_user(user_id)
            if user:
                st.session_state["edit_user"] = user
                st.success("Utilisateur chargé avec succès.")
            else:
                st.error("Utilisateur introuvable.")
                st.session_state["edit_user"] = None

        if "edit_user" in st.session_state and st.session_state["edit_user"]:
            user = st.session_state["edit_user"]

            with st.form("edit_user_form"):
                st.write(f"Modification de l'utilisateur : {user['name']}")

                new_name = st.text_input("Nom", value=user["name"])
                new_role = st.selectbox(
                    "Rôle",
                    ["user", "admin", "manager", "guest"],
                    index=["user", "admin", "manager", "guest"].index(user["role"])
                )
                new_access_level = st.slider(
                    "Niveau d'accès",
                    1, 5,
                    user["access_level"]
                )

                start_time = datetime.strptime(
                    user["access_hours_start"], "%H:%M"
                ).time()
                end_time = datetime.strptime(
                    user["access_hours_end"], "%H:%M"
                ).time()

                col1, col2 = st.columns(2)
                with col1:
                    new_start = st.time_input("Heure de début", value=start_time)
                with col2:
                    new_end = st.time_input("Heure de fin", value=end_time)

                new_days = st.multiselect(
                    "Jours autorisés",
                    ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
                    default=user["allowed_days"].split(",")
                )

                is_active = st.checkbox(
                    "Utilisateur actif",
                    value=bool(user["is_active"])
                )

                submitted = st.form_submit_button(
                    "Enregistrer les modifications",
                    type="primary"
                )

                if submitted:
                    updates = {}

                    if new_name != user["name"]:
                        updates["name"] = new_name
                    if new_role != user["role"]:
                        updates["role"] = new_role
                    if new_access_level != user["access_level"]:
                        updates["access_level"] = new_access_level
                    if new_start.strftime("%H:%M") != user["access_hours_start"]:
                        updates["access_hours_start"] = new_start.strftime("%H:%M")
                    if new_end.strftime("%H:%M") != user["access_hours_end"]:
                        updates["access_hours_end"] = new_end.strftime("%H:%M")
                    if ",".join(new_days) != user["allowed_days"]:
                        updates["allowed_days"] = ",".join(new_days)
                    if is_active != bool(user["is_active"]):
                        updates["is_active"] = 1 if is_active else 0

                    if updates:
                        if db.update_user(user_id, **updates):
                            st.success("Utilisateur mis à jour avec succès.")
                            st.session_state["edit_user"] = None
                            st.rerun()
                        else:
                            st.error("Erreur lors de la mise à jour.")
                    else:
                        st.info("Aucune modification détectée.")

# =======================
# JOURNAUX D'ACCÈS
# =======================
elif menu == "Journaux d'accès":
    st.header("Journaux d'accès")

    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.selectbox(
            "Statut",
            ["Tous", "authorized", "denied", "unknown"]
        )
    with col2:
        days_filter = st.number_input(
            "Période (jours)",
            min_value=1,
            max_value=365,
            value=7
        )
    with col3:
        limit_filter = st.number_input(
            "Nombre maximum de résultats",
            min_value=10,
            max_value=1000,
            value=100
        )

    status = None if status_filter == "Tous" else status_filter
    start_date = (datetime.now() - timedelta(days=days_filter)).isoformat()

    logs = db.get_access_logs(
        limit=limit_filter,
        status=status,
        start_date=start_date
    )

    if logs:
        df = pd.DataFrame([{
            "ID": log["id"],
            "Utilisateur": log["user_name"] or "N/A",
            "Statut": log["access_status"],
            "Confiance": f"{log['confidence']*100:.1f}%" if log["confidence"] else "N/A",
            "Horodatage": log["timestamp"]
        } for log in logs])

        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Aucun journal trouvé pour la période sélectionnée.")

# =======================
# ALERTES
# =======================
elif menu == "Alertes de sécurité":
    st.header("Alertes de sécurité")

    unresolved_only = st.checkbox(
        "Afficher uniquement les alertes non résolues",
        value=True
    )

    alerts = db.get_alerts(unresolved_only=unresolved_only)

    if alerts:
        for alert in alerts:
            with st.expander(
                f"{alert['alert_type']} — {alert['timestamp']}"
            ):
                st.write(f"Message : {alert['message']}")
                st.write(f"Sévérité : {alert['severity']}")
                st.write(f"État : {'Résolue' if alert['resolved'] else 'Non résolue'}")

                if not alert["resolved"]:
                    if st.button(
                        "Marquer comme résolue",
                        key=f"resolve_{alert['id']}"
                    ):
                        if db.resolve_alert(alert["id"]):
                            st.success("Alerte marquée comme résolue.")
                            st.rerun()
    else:
        st.info("Aucune alerte disponible.")

# =======================
# STATISTIQUES
# =======================
elif menu == "Statistiques":
    st.header("Statistiques d'accès")

    days = st.slider("Période analysée (jours)", 1, 90, 7)
    stats = db.get_access_stats(days=days)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Tentatives totales", stats["total"])
    col2.metric("Accès autorisés", stats["authorized"])
    col3.metric("Accès refusés", stats["denied"])
    col4.metric("Taux de réussite", f"{stats['success_rate']:.1f}%")

    if stats["total"] > 0:
        chart_data = pd.DataFrame({
            "Statut": ["Autorisés", "Refusés", "Inconnus"],
            "Nombre": [
                stats["authorized"],
                stats["denied"],
                stats["unknown"]
            ]
        })
        st.bar_chart(chart_data.set_index("Statut"))
