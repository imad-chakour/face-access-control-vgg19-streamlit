# 🔐 Système de Contrôle d'Accès Intelligent par Reconnaissance Faciale

## 📋 Description

Ce projet est un **système de contrôle d'accès intelligent** utilisant la reconnaissance faciale en temps réel. Il a été transformé depuis une simple application de reconnaissance faciale en un système complet de gestion d'accès avec base de données, journalisation, alertes et interface d'administration.

## ✨ Fonctionnalités

### 🔍 Reconnaissance Faciale
- Détection automatique des visages en temps réel
- Identification des personnes via modèle VGG19
- Calcul de la confiance de reconnaissance
- Support de la webcam

### 🔒 Contrôle d'Accès Intelligent
- **Gestion des utilisateurs** : Ajout, modification, suppression
- **Permissions** : Niveaux d'accès personnalisables (1-5)
- **Horaires d'accès** : Contrôle des heures autorisées
- **Jours autorisés** : Gestion des jours de la semaine
- **Vérification automatique** : Validation des permissions en temps réel

### 📝 Journalisation Complète
- Enregistrement de toutes les tentatives d'accès
- Sauvegarde automatique des images de reconnaissance
- Historique détaillé avec timestamps
- Statistiques et rapports

### 🚨 Système d'Alertes
- Alertes pour accès non autorisés
- Notifications pour personnes inconnues
- Gestion des alertes par niveau de sévérité (low, medium, high)
- Interface de résolution des alertes

### 📊 Tableau de Bord
- Statistiques en temps réel
- Graphiques et visualisations
- Historique des accès
- Rapports détaillés

## 🏗️ Architecture

### Fichiers Principaux

1. **`access_control_app.py`** - Application principale Streamlit pour le contrôle d'accès
2. **`admin_interface.py`** - Interface d'administration pour gérer les utilisateurs et voir les logs
3. **`access_control.py`** - Module de contrôle d'accès intelligent
4. **`database.py`** - Gestionnaire de base de données SQLite
5. **`streamlit_face_recognition.py`** - Application originale (conservée pour référence)
6. **`facial_recognition_vgg19_lfw.keras`** - Modèle de reconnaissance faciale VGG19

### Structure de la Base de Données

- **`users`** : Utilisateurs autorisés avec permissions
- **`access_logs`** : Journal de toutes les tentatives d'accès
- **`alerts`** : Alertes de sécurité
- **`access_sessions`** : Sessions d'accès actives

## 🚀 Installation

### Prérequis

- Python 3.8 ou supérieur
- Webcam
- Modèle de reconnaissance faciale (`facial_recognition_vgg19_lfw.keras`)

### Étapes d'Installation

1. **Cloner ou télécharger le projet**

2. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

3. **Vérifier que le modèle existe**
   - Le fichier `facial_recognition_vgg19_lfw.keras` doit être présent dans le répertoire

## 📖 Utilisation

### 1. Lancer l'Application Principale

```bash
streamlit run access_control_app.py
```

Cette application permet de :
- Démarrer/arrêter le contrôle d'accès en temps réel
- Voir les résultats de reconnaissance
- Consulter l'historique des accès
- Voir les statistiques

### 2. Lancer l'Interface d'Administration

```bash
streamlit run admin_interface.py
```

Cette interface permet de :
- Gérer les utilisateurs (ajouter, modifier, supprimer)
- Consulter les logs d'accès
- Voir et résoudre les alertes
- Consulter les statistiques détaillées

### 3. Configuration Initiale

**Important** : Avant d'utiliser le système, vous devez :

1. **Ajouter des utilisateurs** via l'interface d'administration
   - Les noms doivent correspondre aux noms reconnus par le modèle VGG19
   - Les noms disponibles sont : 'Ariel Sharon', 'Colin Powell', 'Donald Rumsfeld', 'George W Bush', 'Gerhard Schroeder', 'Hugo Chavez', 'Tony Blair'

2. **Configurer les permissions** pour chaque utilisateur :
   - Rôle (user, admin, manager, guest)
   - Niveau d'accès (1-5)
   - Horaires d'accès
   - Jours autorisés

## 🎯 Fonctionnement

### Processus de Contrôle d'Accès

1. **Détection** : Le système détecte un visage dans le flux vidéo
2. **Reconnaissance** : Le modèle VGG19 identifie la personne
3. **Vérification** : Le système vérifie si la personne est enregistrée
4. **Autorisation** : Vérification des permissions (horaires, jours, niveau)
5. **Journalisation** : Enregistrement de la tentative d'accès
6. **Alerte** : Génération d'alertes si nécessaire

### États d'Accès

- **✅ Autorisé** : Personne reconnue avec permissions valides
- **❌ Refusé** : Personne reconnue mais sans permissions (hors horaires, etc.)
- **⚠️ Inconnu** : Visage non reconnu par le modèle
- **🚫 Non enregistré** : Personne reconnue mais non enregistrée dans la base

## 📊 Statistiques Disponibles

- Total des tentatives d'accès
- Nombre d'accès autorisés/refusés
- Taux de succès
- Utilisateurs les plus actifs
- Alertes par niveau de sévérité

## 🔧 Configuration

### Paramètres de Détection

- **Seuil de confiance** : Confiance minimale pour la reconnaissance (défaut: 0.7)
- **Taille min du visage** : Taille minimale en pixels (défaut: 100)
- **Scale Factor** : Facteur de réduction d'échelle (défaut: 1.1)
- **Min Neighbors** : Nombre minimum de voisins (défaut: 5)

### Paramètres Utilisateur

- **Horaires d'accès** : Plage horaire autorisée
- **Jours autorisés** : Jours de la semaine autorisés
- **Niveau d'accès** : Niveau de permission (1-5)
- **Rôle** : Rôle de l'utilisateur (user, admin, manager, guest)

## 🛡️ Sécurité

- Toutes les tentatives d'accès sont enregistrées
- Images de reconnaissance sauvegardées automatiquement
- Alertes pour accès non autorisés
- Gestion des utilisateurs inactifs
- Contrôle des horaires et jours d'accès

## 📁 Structure des Fichiers

```
SIG_PROJET/
├── access_control_app.py          # Application principale
├── admin_interface.py              # Interface d'administration
├── access_control.py               # Module de contrôle d'accès
├── database.py                     # Gestionnaire de base de données
├── streamlit_face_recognition.py   # Application originale
├── requirements.txt                # Dépendances Python
├── README.md                       # Documentation
├── facial_recognition_vgg19_lfw.keras  # Modèle VGG19
├── access_control.db              # Base de données SQLite (créée automatiquement)
└── access_images/                  # Images de reconnaissance (créée automatiquement)
```

## 🔄 Améliorations Apportées

### Par rapport à l'application originale :

1. ✅ **Base de données SQLite** pour la gestion des utilisateurs
2. ✅ **Système de contrôle d'accès** avec vérification des permissions
3. ✅ **Journalisation complète** de toutes les tentatives
4. ✅ **Interface d'administration** pour gérer les utilisateurs
5. ✅ **Système d'alertes** pour les accès non autorisés
6. ✅ **Gestion des horaires et jours** d'accès
7. ✅ **Niveaux d'accès** personnalisables
8. ✅ **Statistiques et rapports** détaillés
9. ✅ **Sauvegarde automatique** des images de reconnaissance

## ⚠️ Notes Importantes

- Le modèle VGG19 actuel reconnaît uniquement 7 personnalités du dataset LFW
- Pour un usage en production, il faudrait entraîner le modèle sur vos propres utilisateurs
- Les images de reconnaissance sont sauvegardées dans le dossier `access_images/`
- La base de données est créée automatiquement au premier lancement

## 🐛 Dépannage

### Problème : "Modèle non trouvé"
- Vérifiez que `facial_recognition_vgg19_lfw.keras` est présent dans le répertoire

### Problème : "Impossible d'ouvrir la webcam"
- Vérifiez que la webcam n'est pas utilisée par une autre application
- Testez avec une autre application de caméra

### Problème : "Aucun utilisateur enregistré"
- Utilisez l'interface d'administration pour ajouter des utilisateurs
- Les noms doivent correspondre aux noms reconnus par le modèle

## 📝 Licence

Ce projet est fourni tel quel pour usage éducatif et de démonstration.

## 👥 Contribution

Pour améliorer ce système, vous pouvez :
- Ajouter l'authentification multi-facteurs
- Intégrer des notifications par email/SMS
- Ajouter la reconnaissance de masques
- Améliorer l'interface utilisateur
- Ajouter des rapports PDF

---

**🔐 Système de Contrôle d'Accès Intelligent - Version 2.0**

