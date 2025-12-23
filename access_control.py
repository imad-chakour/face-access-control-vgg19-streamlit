"""
Module de contrôle d'accès intelligent par reconnaissance faciale
"""
import cv2
import numpy as np
import tensorflow as tf
from datetime import datetime, time as dt_time
from typing import Dict, Optional, Tuple, List
import os
from database import DatabaseManager

class AccessControlSystem:
    """Système de contrôle d'accès intelligent"""
    
    def __init__(self, model_path: str, db_manager: DatabaseManager):
        self.model_path = model_path
        self.db = db_manager
        self.model = None
        self.face_classifier = None
        self.load_model()
        self.load_face_detector()
    
    def load_model(self):
        """Charge le modèle de reconnaissance faciale"""
        if os.path.exists(self.model_path):
            self.model = tf.keras.models.load_model(self.model_path)
        else:
            raise FileNotFoundError(f"Modèle non trouvé: {self.model_path}")
    
    def load_face_detector(self):
        """Charge le détecteur de visages"""
        haar_cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_classifier = cv2.CascadeClassifier(haar_cascade_path)
        
        if self.face_classifier.empty():
            raise RuntimeError("Impossible de charger le détecteur de visages")
    
    def preprocess_face(self, face_crop: np.ndarray) -> np.ndarray:
        """Prétraite une image de visage pour la reconnaissance"""
        IMG_SIZE = 224
        
        # Redimensionner à 224x224
        resized_img = cv2.resize(face_crop, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_LINEAR)
        
        # Conversion BGR vers RGB
        rgb_img = cv2.cvtColor(resized_img, cv2.COLOR_BGR2RGB)
        
        # Normalisation (0 à 1)
        normalized_img = rgb_img / 255.0
        
        # Ajout de la dimension batch
        input_tensor = np.expand_dims(normalized_img, axis=0)
        
        return input_tensor
    
    def recognize_face(self, face_crop: np.ndarray) -> Tuple[Optional[str], float]:
        """
        Reconnaît un visage et retourne le nom et la confiance
        
        Returns:
            (nom, confiance) ou (None, 0.0) si non reconnu
        """
        if self.model is None:
            return None, 0.0
        
        try:
            # Prétraitement
            input_tensor = self.preprocess_face(face_crop)
            
            # Prédiction
            predictions = self.model.predict(input_tensor, verbose=0)
            
            # Récupérer la meilleure prédiction
            predicted_idx = np.argmax(predictions[0])
            confidence = float(np.max(predictions[0]))
            
            # Noms des classes (doivent correspondre au modèle)
            CLASS_NAMES = [
                'Ariel Sharon',
                'Colin Powell',
                'Donald Rumsfeld',
                'George W Bush',
                'Gerhard Schroeder',
                'Hugo Chavez',
                'Tony Blair'
            ]
            
            if predicted_idx < len(CLASS_NAMES):
                person_name = CLASS_NAMES[predicted_idx]
                return person_name, confidence
            
            return None, 0.0
            
        except Exception as e:
            print(f"Erreur lors de la reconnaissance: {e}")
            return None, 0.0
    
    def check_access_permission(self, user: Dict, current_time: datetime = None) -> Tuple[bool, str]:
        """
        Vérifie si un utilisateur a la permission d'accéder à ce moment
        
        Returns:
            (autorisé, raison)
        """
        if current_time is None:
            current_time = datetime.now()
        
        # Vérifier si l'utilisateur est actif
        if not user.get('is_active', 0):
            return False, "Utilisateur désactivé"
        
        # Vérifier les heures d'accès
        access_start = user.get('access_hours_start', '00:00')
        access_end = user.get('access_hours_end', '23:59')
        
        current_time_str = current_time.strftime('%H:%M')
        
        if not (access_start <= current_time_str <= access_end):
            return False, f"Accès hors horaires autorisés ({access_start} - {access_end})"
        
        # Vérifier les jours autorisés
        allowed_days = user.get('allowed_days', '').split(',')
        current_day = current_time.strftime('%A')
        
        if current_day not in allowed_days:
            return False, f"Accès non autorisé le {current_day}"
        
        return True, "Accès autorisé"
    
    def verify_access(self, face_crop: np.ndarray, confidence_threshold: float = 0.7,
                     save_image: bool = True, image_dir: str = "access_images") -> Dict:
        """
        Vérifie l'accès d'une personne via reconnaissance faciale
        
        Returns:
            Dictionnaire avec les informations d'accès
        """
        result = {
            'authorized': False,
            'user_id': None,
            'user_name': None,
            'confidence': 0.0,
            'reason': '',
            'access_level': 0,
            'image_path': None
        }
        
        # Reconnaître le visage
        recognized_name, confidence = self.recognize_face(face_crop)
        
        result['confidence'] = confidence
        
        if recognized_name is None or confidence < confidence_threshold:
            result['reason'] = f"Visage non reconnu (confiance: {confidence:.2%})"
            result['user_name'] = "Inconnu"
            
            # Logger l'accès refusé
            if save_image:
                os.makedirs(image_dir, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                image_path = os.path.join(image_dir, f"unknown_{timestamp}.jpg")
                cv2.imwrite(image_path, face_crop)
                result['image_path'] = image_path
            
            self.db.log_access(
                user_id=None,
                user_name="Inconnu",
                access_status='unknown',
                confidence=confidence,
                image_path=result['image_path']
            )
            
            # Créer une alerte
            self.db.create_alert(
                alert_type='unknown_person',
                message=f"Tentative d'accès par une personne non reconnue (confiance: {confidence:.2%})",
                severity='high'
            )
            
            return result
        
        # Vérifier si l'utilisateur existe dans la base de données
        user = self.db.get_user_by_name(recognized_name)
        
        if user is None:
            result['reason'] = f"Utilisateur '{recognized_name}' non enregistré dans le système"
            result['user_name'] = recognized_name
            
            # Logger
            if save_image:
                os.makedirs(image_dir, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                image_path = os.path.join(image_dir, f"unregistered_{recognized_name}_{timestamp}.jpg")
                cv2.imwrite(image_path, face_crop)
                result['image_path'] = image_path
            
            self.db.log_access(
                user_id=None,
                user_name=recognized_name,
                access_status='denied',
                confidence=confidence,
                image_path=result['image_path']
            )
            
            # Créer une alerte
            self.db.create_alert(
                alert_type='unregistered_user',
                message=f"Tentative d'accès par '{recognized_name}' non enregistré",
                severity='high',
                user_id=None
            )
            
            return result
        
        # Vérifier les permissions d'accès
        authorized, reason = self.check_access_permission(user)
        
        result['user_id'] = user['id']
        result['user_name'] = user['name']
        result['access_level'] = user['access_level']
        result['reason'] = reason
        
        # Sauvegarder l'image
        if save_image:
            os.makedirs(image_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            status = "authorized" if authorized else "denied"
            image_path = os.path.join(image_dir, f"{status}_{recognized_name}_{timestamp}.jpg")
            cv2.imwrite(image_path, face_crop)
            result['image_path'] = image_path
        
        # Logger l'accès
        access_status = 'authorized' if authorized else 'denied'
        self.db.log_access(
            user_id=user['id'],
            user_name=user['name'],
            access_status=access_status,
            confidence=confidence,
            image_path=result['image_path']
        )
        
        if authorized:
            # Démarrer une session
            session_id = self.db.start_session(user['id'])
            result['session_id'] = session_id
            
            # Créer une alerte de succès (optionnel, pour les logs)
            self.db.create_alert(
                alert_type='access_granted',
                message=f"Accès autorisé pour {user['name']}",
                severity='low',
                user_id=user['id']
            )
        else:
            # Créer une alerte de refus
            self.db.create_alert(
                alert_type='access_denied',
                message=f"Accès refusé pour {user['name']}: {reason}",
                severity='medium',
                user_id=user['id']
            )
        
        result['authorized'] = authorized
        return result
    
    def detect_faces(self, frame: np.ndarray, min_size: int = 100,
                    scale_factor: float = 1.1, min_neighbors: int = 5) -> List[Tuple]:
        """
        Détecte les visages dans une image
        
        Returns:
            Liste de tuples (x, y, w, h) pour chaque visage détecté
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        faces = self.face_classifier.detectMultiScale(
            gray,
            scaleFactor=scale_factor,
            minNeighbors=min_neighbors,
            minSize=(min_size, min_size)
        )
        
        return faces
    
    def process_frame(self, frame: np.ndarray, confidence_threshold: float = 0.7,
                     draw_results: bool = True) -> Tuple[np.ndarray, List[Dict]]:
        """
        Traite une frame vidéo et retourne la frame annotée et les résultats
        
        Returns:
            (frame_annotée, liste_des_résultats)
        """
        results = []
        
        # Détecter les visages
        faces = self.detect_faces(frame)
        
        for (x, y, w, h) in faces:
            # Extraire le visage
            face_crop = frame[y:y+h, x:x+w]
            
            # Vérifier l'accès
            access_result = self.verify_access(face_crop, confidence_threshold)
            results.append(access_result)
            
            if draw_results:
                # Déterminer la couleur selon le résultat
                if access_result['authorized']:
                    color = (0, 255, 0)  # Vert
                    label = f"{access_result['user_name']}: AUTORISÉ ({access_result['confidence']:.1%})"
                elif access_result['user_name'] and access_result['user_name'] != "Inconnu":
                    color = (0, 165, 255)  # Orange
                    label = f"{access_result['user_name']}: REFUSÉ - {access_result['reason']}"
                else:
                    color = (0, 0, 255)  # Rouge
                    label = "ACCÈS REFUSÉ - Visage non reconnu"
                
                # Dessiner le rectangle
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                
                # Ajouter le label
                cv2.putText(frame, label, (x, y - 10),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        return frame, results

