import streamlit as st
import cv2
import numpy as np
import tensorflow as tf
from PIL import Image
import tempfile
import time
import os
import matplotlib.pyplot as plt

# Configuration de la page
st.set_page_config(
    page_title="Reconnaissance Faciale VGG19 - LFW",
    page_icon="👤",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Titre principal avec style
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
    </style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="main-title">Reconnaissance Faciale VGG19</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Modèle entraîné sur le dataset LFW - Détection en temps réel</p>', unsafe_allow_html=True)

# Informations sur le modèle (de votre notebook)
MODEL_INFO = {
    "dataset": "LFW (Labeled Faces in the Wild)",
    "samples": 1288,
    "classes": 7,
    "image_size": "224x224",
    "base_model": "VGG19",
    "trainable_params": "12.8M",
    "non_trainable_params": "20.0M",
    "total_params": "32.9M",
    "training_epochs": 10,
    "final_accuracy": "93% (validation)"
}

# Noms des classes exacts de votre modèle
CLASS_NAMES = [
    'Ariel Sharon',
    'Colin Powell',
    'Donald Rumsfeld',
    'George W Bush',
    'Gerhard Schroeder',
    'Hugo Chavez',
    'Tony Blair'
]

# Sidebar avec informations détaillées
with st.sidebar:
    st.markdown("## Informations du Modèle")
    
    # Logo/Avatar
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/0/04/ChatGPT_logo.svg/512px-ChatGPT_logo.svg.png", 
                 width=80, caption="VGG19 Model")
    
    st.divider()
    
    # Métriques du modèle
    st.metric("**Dataset**", MODEL_INFO["dataset"])
    st.metric("**Échantillons**", f"{MODEL_INFO['samples']:,}")
    st.metric("**Personnes**", MODEL_INFO["classes"])
    st.metric("**Taille image**", MODEL_INFO["image_size"])
    st.metric("**Précision finale**", MODEL_INFO["final_accuracy"])
    
    st.divider()
    
    # Paramètres de détection
    st.markdown("### ⚙️ Paramètres de détection")
    
    min_neighbors = st.slider(
        "Min Neighbors", 
        1, 10, 5, 
        help="Nombre minimum de voisins pour la détection. Plus élevé = moins de détections mais plus précises."
    )
    
    scale_factor = st.slider(
        "Scale Factor", 
        1.01, 1.5, 1.1, 
        step=0.01,
        format="%.2f",
        help="Facteur de réduction d'échelle à chaque étape de l'image."
    )
    
    min_size = st.slider(
        "Taille min du visage", 
        50, 200, 100,
        help="Taille minimale en pixels pour détecter un visage."
    )
    
    confidence_threshold = st.slider(
        "Seuil de confiance", 
        50, 100, 70,
        help="Confiance minimale (%) pour afficher l'identification."
    )
    
    st.divider()
    
    # Liste des personnes reconnues
    st.markdown("### Personnes reconnaissables")
    for i, person in enumerate(CLASS_NAMES, 1):
        st.markdown(f"{i}. **{person}**")
    
    st.divider()
    
    # Informations techniques
    with st.expander("🔧 Détails techniques"):
        st.markdown(f"""
        **Architecture:** {MODEL_INFO['base_model']}
        
        **Paramètres entraînables:** {MODEL_INFO['trainable_params']}
        
        **Paramètres non-entraînables:** {MODEL_INFO['non_trainable_params']}
        
        **Total des paramètres:** {MODEL_INFO['total_params']}
        
        **Époques d'entraînement:** {MODEL_INFO['training_epochs']}
        """)

# Fonction pour charger le modèle (avec cache pour performance)
@st.cache_resource
def load_face_recognition_model():
    """
    Charge le modèle VGG19 entraîné sur LFW
    """
    try:
        # Vérifier si le modèle existe
        if not os.path.exists('facial_recognition_vgg19_lfw.keras'):
            st.error("❌ Modèle non trouvé !")
            st.info("""
            Veuillez vous assurer que le fichier `facial_recognition_vgg19_lfw.keras` 
            se trouve dans le même répertoire que cette application.
            """)
            return None
        
        # Charger le modèle
        model = tf.keras.models.load_model('facial_recognition_vgg19_lfw.keras')
        
        # Vérifier la structure du modèle
        if len(model.layers) < 20:  # VGG19 a beaucoup de couches
            st.warning("⚠️ Le modèle chargé ne semble pas être un VGG19 complet")
        
        return model
        
    except Exception as e:
        st.error(f"❌ Erreur lors du chargement du modèle: {str(e)}")
        st.code(f"Erreur détaillée: {e}", language="python")
        return None

# Fonction de prétraitement (identique à celle du notebook)
def preprocess_face(face_crop):
    """
    Prétraite une image de visage pour la compatibilité avec VGG19
    Identique à la fonction du notebook
    """
    IMG_SIZE = 224
    
    # 1. Redimensionner à 224x224
    resized_img = cv2.resize(face_crop, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_LINEAR)
    
    # 2. Conversion BGR vers RGB
    rgb_img = cv2.cvtColor(resized_img, cv2.COLOR_BGR2RGB)
        
    # 3. Normalisation (0 à 1)
    normalized_img = rgb_img / 255.0
    
    # 4. Ajout de la dimension batch
    input_tensor = np.expand_dims(normalized_img, axis=0)
    
    return input_tensor

# Initialisation de l'état de session
if 'recognition_active' not in st.session_state:
    st.session_state.recognition_active = False
if 'video_capture' not in st.session_state:
    st.session_state.video_capture = None
if 'stats' not in st.session_state:
    st.session_state.stats = {
        'total_faces': 0,
        'detections_today': 0,
        'highest_confidence': 0,
        'most_recognized': 'Aucun'
    }
if 'detection_history' not in st.session_state:
    st.session_state.detection_history = []

# Charger le modèle au démarrage
model = load_face_recognition_model()

# Zone principale
col_main, col_side = st.columns([3, 1])

with col_main:
    # Conteneur principal
    main_container = st.container()
    
    with main_container:
        # En-tête avec état
        col_status, col_stats = st.columns([2, 1])
        
        with col_status:
            status_text = "🟢 ACTIF" if st.session_state.recognition_active else "🔴 INACTIF"
            st.markdown(f"### **Statut:** {status_text}")
        
        with col_stats:
            st.metric("Visages détectés", st.session_state.stats['total_faces'])
        
        st.divider()
        
        # Zone d'affichage vidéo
        video_placeholder = st.empty()
        
        # Zone d'information en temps réel
        info_placeholder = st.empty()

with col_side:
    # Panneau de contrôle
    st.markdown("### Contrôles")
    
    # Bouton principal
    if not st.session_state.recognition_active:
        if st.button("▶Démarrer la reconnaissance", 
                    type="primary", 
                    use_container_width=True,
                    help="Activer la reconnaissance faciale en temps réel"):
            st.session_state.recognition_active = True
            st.rerun()
    else:
        if st.button("⏸Arrêter la reconnaissance", 
                    type="secondary", 
                    use_container_width=True):
            st.session_state.recognition_active = False
            if st.session_state.video_capture:
                st.session_state.video_capture.release()
                st.session_state.video_capture = None
            st.rerun()
    
    st.divider()
    
    # Capture d'image
    st.markdown("### Capture")
    
    if st.button("Capturer l'image actuelle", 
                use_container_width=True,
                disabled=not st.session_state.recognition_active):
        if 'last_frame' in st.session_state:
            # Sauvegarder l'image
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"capture_{timestamp}.jpg"
            cv2.imwrite(filename, st.session_state.last_frame)
            st.success(f"✅ Image sauvegardée: `{filename}`")
            
            # Afficher l'image capturée
            with st.expander("📁 Voir la capture"):
                img_rgb = cv2.cvtColor(st.session_state.last_frame, cv2.COLOR_BGR2RGB)
                st.image(img_rgb, caption=f"Capture - {timestamp}")
    
    st.divider()
    
    # Statistiques en temps réel
    st.markdown("### 📈 Statistiques")
    
    if st.session_state.detection_history:
        with st.expander("📊 Historique des détections"):
            for detection in st.session_state.detection_history[-5:]:  # 5 dernières détections
                st.text(f"{detection['time']}: {detection['person']} ({detection['confidence']:.1f}%)")
    
    # Réinitialiser les statistiques
    if st.button("🔄 Réinitialiser stats", use_container_width=True):
        st.session_state.stats = {
            'total_faces': 0,
            'detections_today': 0,
            'highest_confidence': 0,
            'most_recognized': 'Aucun'
        }
        st.session_state.detection_history = []
        st.rerun()

# Fonction principale de reconnaissance
def run_face_recognition():
    """
    Fonction principale pour la reconnaissance faciale en temps réel
    """
    try:
        # Initialiser la capture vidéo
        if st.session_state.video_capture is None:
            st.session_state.video_capture = cv2.VideoCapture(0)
            if not st.session_state.video_capture.isOpened():
                st.error("❌ Impossible d'ouvrir la webcam")
                st.session_state.recognition_active = False
                return
        
        # Charger le classificateur Haar Cascade
        haar_cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        face_classifier = cv2.CascadeClassifier(haar_cascade_path)
        
        if face_classifier.empty():
            st.error("❌ Impossible de charger le détecteur de visages")
            st.session_state.recognition_active = False
            return
        
        # Lire une frame
        ret, frame = st.session_state.video_capture.read()
        if not ret:
            st.warning("⚠️ Impossible de lire depuis la webcam")
            return
        
        # Effet miroir pour un retour naturel
        frame = cv2.flip(frame, 1)
        
        # Sauvegarder la dernière frame pour capture
        st.session_state.last_frame = frame.copy()
        
        # Conversion en niveaux de gris pour la détection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Détection des visages avec les paramètres actuels
        faces = face_classifier.detectMultiScale(
            gray,
            scaleFactor=scale_factor,
            minNeighbors=min_neighbors,
            minSize=(min_size, min_size)
        )
        
        # Variables pour cette frame
        detected_persons = []
        max_confidence = 0
        best_match = None
        
        # Traiter chaque visage détecté
        for (x, y, w, h) in faces:
            # Dessiner le rectangle
            color = (0, 255, 0)  # Vert pour visage détecté
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            
            # Extraire le visage
            face_crop = frame[y:y + h, x:x + w]
            
            # Faire la prédiction si le modèle est chargé
            if model is not None:
                try:
                    # Prétraitement
                    input_tensor = preprocess_face(face_crop)
                    
                    # Prédiction
                    predictions = model.predict(input_tensor, verbose=0)
                    
                    # Récupérer la meilleure prédiction
                    predicted_idx = np.argmax(predictions[0])
                    confidence = np.max(predictions[0]) * 100
                    
                    # Mettre à jour les statistiques globales
                    st.session_state.stats['total_faces'] += 1
                    
                    if confidence > st.session_state.stats['highest_confidence']:
                        st.session_state.stats['highest_confidence'] = confidence
                    
                    # Identifier la personne
                    if predicted_idx < len(CLASS_NAMES):
                        person_name = CLASS_NAMES[predicted_idx]
                        
                        # Ajouter à l'historique si confiance suffisante
                        if confidence >= confidence_threshold:
                            timestamp = time.strftime("%H:%M:%S")
                            st.session_state.detection_history.append({
                                'time': timestamp,
                                'person': person_name,
                                'confidence': confidence
                            })
                            
                            # Mettre à jour la personne la plus reconnue
                            person_counts = {}
                            for d in st.session_state.detection_history:
                                person_counts[d['person']] = person_counts.get(d['person'], 0) + 1
                            
                            if person_counts:
                                st.session_state.stats['most_recognized'] = max(
                                    person_counts, 
                                    key=person_counts.get
                                )
                        
                        # Déterminer la couleur du texte
                        if confidence >= 80:
                            text_color = (0, 255, 0)  # Vert haute confiance
                        elif confidence >= 60:
                            text_color = (0, 255, 255)  # Jaune confiance moyenne
                        else:
                            text_color = (0, 165, 255)  # Orange faible confiance
                        
                        # Créer le label
                        label = f"{person_name}: {confidence:.1f}%"
                        
                        # Ajouter au suivi de cette frame
                        detected_persons.append({
                            'name': person_name,
                            'confidence': confidence,
                            'position': (x, y, w, h)
                        })
                        
                        # Garder la meilleure correspondance
                        if confidence > max_confidence:
                            max_confidence = confidence
                            best_match = person_name
                        
                        # Afficher le label sur l'image
                        cv2.putText(frame, label, (x, y - 10),
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.6, text_color, 2)
                        
                        # Afficher un petit visage dans le coin
                        face_thumbnail = cv2.resize(face_crop, (60, 60))
                        frame[10:70, 10:70] = face_thumbnail
                        cv2.rectangle(frame, (10, 10), (70, 70), text_color, 2)
                
                except Exception as e:
                    st.error(f"❌ Erreur lors de la prédiction: {e}")
                    label = "Erreur de prédiction"
                    cv2.putText(frame, label, (x, y - 10),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Convertir l'image pour Streamlit (BGR -> RGB)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Afficher l'image
        video_placeholder.image(frame_rgb, channels="RGB", use_column_width=True)
        
        # Afficher les informations
        with info_placeholder.container():
            if faces.shape[0] > 0:
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.success(f"✅ **{faces.shape[0]}** visage(s) détecté(s)")
                
                with col2:
                    if best_match:
                        st.info(f"👤 **Meilleure correspondance:** {best_match}")
                
                with col3:
                    if max_confidence > 0:
                        st.metric("Confiance", f"{max_confidence:.1f}%")
            else:
                st.warning("👀 **Aucun visage détecté** - Positionnez-vous face à la caméra")
        
        # Mettre à jour les statistiques dans la sidebar
        with col_side:
            st.metric("Total détections", st.session_state.stats['total_faces'])
            if st.session_state.stats['highest_confidence'] > 0:
                st.metric("Confiance max", f"{st.session_state.stats['highest_confidence']:.1f}%")
            if st.session_state.stats['most_recognized'] != 'Aucun':
                st.metric("Plus reconnu", st.session_state.stats['most_recognized'])
    
    except Exception as e:
        st.error(f"❌ Erreur lors de la reconnaissance: {e}")
        st.session_state.recognition_active = False

# Section d'information sur le modèle
st.divider()
st.markdown("## ℹ️ À propos de ce modèle")

tab1, tab2, tab3, tab4 = st.tabs(["📚 Dataset", "🏗️ Architecture", "🎯 Performance", "🚀 Utilisation"])

with tab1:
    st.markdown("""
    **Dataset LFW (Labeled Faces in the Wild)**
    
    Le modèle a été entraîné sur le dataset LFW qui contient:
    
    - **1,288 images** de visages
    - **7 personnalités** politiques internationales
    - Images en **niveaux de gris** redimensionnées à 50x37 pixels
    - Transformées en **224x224 RGB** pour VGG19
    """)
    
    # Créer un tableau des personnes
    st.markdown("**Personnes dans le dataset:**")
    for i, person in enumerate(CLASS_NAMES, 1):
        st.markdown(f"{i}. **{person}**")

with tab2:
    st.markdown("""
    **Architecture VGG19 avec Transfer Learning**
    
    - **Modèle de base:** VGG19 pré-entraîné sur ImageNet
    - **Couches gelées:** Toutes les couches de VGG19 (20M paramètres)
    - **Couches ajoutées:**
      - Couche Flatten
      - Dense(512, activation='relu')
      - Dense(7, activation='softmax') - couche de sortie
    - **Total:** 32.9M paramètres (12.8M entraînables)
    """)
    
    # Schéma simplifié
    st.code("""
    Input (224x224x3)
    │
    ├── VGG19 Base (gelé)
    │     ├── Block1-5 (convolutions + pooling)
    │     └── Output: (7, 7, 512)
    │
    ├── Flatten() → 25088 neurones
    │
    ├── Dense(512, relu)
    │
    └── Dense(7, softmax) → Classification
    """, language="python")

with tab3:
    st.markdown("""
    **Performances d'entraînement**
    
    - **Époques:** 10
    - **Batch size:** 32
    - **Optimiseur:** Adam
    - **Fonction de coût:** Categorical Crossentropy
    
    **Courbes d'apprentissage:**
    - Précision entraînement: ~96%
    - Précision validation: ~93%
    - Meilleure epoch: 8 (93.02% validation)
    """)
    
    # Simulation des courbes d'apprentissage (si on avait les données)
    if st.button("📈 Visualiser les courbes d'apprentissage (simulation)"):
        # Données simulées basées sur votre notebook
        epochs = list(range(1, 11))
        train_acc = [0.40, 0.72, 0.82, 0.88, 0.93, 0.96, 0.96, 0.96, 0.98, 0.96]
        val_acc = [0.67, 0.74, 0.66, 0.83, 0.85, 0.91, 0.91, 0.93, 0.87, 0.86]
        
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.plot(epochs, train_acc, 'b-', label='Entraînement', marker='o')
        ax.plot(epochs, val_acc, 'r-', label='Validation', marker='s')
        ax.set_xlabel('Époques')
        ax.set_ylabel('Précision')
        ax.set_title('Courbes d\'apprentissage du modèle VGG19')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        st.pyplot(fig)

with tab4:
    st.markdown("""
    **Instructions d'utilisation:**
    
    1. **Démarrer la reconnaissance:** Cliquez sur le bouton "Démarrer la reconnaissance"
    2. **Positionnement:** Placez-vous face à la caméra avec un bon éclairage
    3. **Résultats:** Les visages détectés apparaissent avec un cadre vert
    4. **Identification:** Le nom et la confiance s'affichent au-dessus du visage
    5. **Paramètres:** Ajustez la sensibilité dans la sidebar si nécessaire
    6. **Capture:** Sauvegardez une image avec le bouton "Capturer"
    
    **Conseils pour de meilleurs résultats:**
    - Assurez-vous d'avoir un bon éclairage frontal
    - Gardez votre visage dans le cadre
    - Évitez les angles extrêmes
    - La distance optimale est de 0.5 à 1.5 mètre
    """)

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #666; font-size: 0.9rem;">
    <p>🧠 Modèle VGG19 - Transfer Learning sur LFW | 
    <a href="https://scikit-learn.org/stable/modules/generated/sklearn.datasets.fetch_lfw_people.html" target="_blank">Dataset LFW</a> | 
    Streamlit Interface v1.0</p>
</div>
""", unsafe_allow_html=True)

# Gestion de la reconnaissance en temps réel
if st.session_state.recognition_active:
    # Exécuter la reconnaissance
    run_face_recognition()
    
    # Ajouter un délai pour éviter de surcharger
    time.sleep(0.03)  # ~30 FPS
    
    # Rerun pour mise à jour continue
    st.rerun()
else:
    # Message d'attente
    with video_placeholder.container():
        st.info("""
        ## 👋 Bienvenue dans le système de reconnaissance faciale !
        
        **Pour commencer:**
        1. Cliquez sur "▶️ Démarrer la reconnaissance" dans la sidebar
        2. Autorisez l'accès à votre webcam si demandé
        3. Positionnez-vous face à la caméra
        4. Le système détectera et identifiera les visages en temps réel
        
        **Note:** Ce modèle reconnaît 7 personnalités politiques internationales
        """)
    
    # Afficher une image de démo
    with info_placeholder.container():
        st.image("https://miro.medium.com/v2/resize:fit:1400/1*9D0Y8MhGwQCGW3o-2n_8oQ.png", 
                caption="Architecture VGG19 - Exemple de détection faciale")