"""
Module de gestion de la base de données pour le système de contrôle d'accès
"""
import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import hashlib
import json

DB_NAME = "access_control.db"

class DatabaseManager:
    """Gestionnaire de base de données pour le contrôle d'accès"""
    
    def __init__(self, db_name: str = DB_NAME):
        self.db_name = db_name
        self.init_database()
    
    def get_connection(self):
        """Crée une connexion à la base de données"""
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Initialise les tables de la base de données"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Table des utilisateurs autorisés
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                face_encoding_path TEXT,
                role TEXT DEFAULT 'user',
                access_level INTEGER DEFAULT 1,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                access_hours_start TEXT DEFAULT '00:00',
                access_hours_end TEXT DEFAULT '23:59',
                allowed_days TEXT DEFAULT 'Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday'
            )
        """)
        
        # Table des logs d'accès
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS access_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                user_name TEXT,
                access_status TEXT NOT NULL,
                confidence REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                image_path TEXT,
                ip_address TEXT,
                device_info TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Table des alertes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT NOT NULL,
                message TEXT NOT NULL,
                severity TEXT DEFAULT 'medium',
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved INTEGER DEFAULT 0,
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Table des sessions d'accès
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS access_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                session_end TIMESTAMP,
                duration_seconds INTEGER,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    # ========== GESTION DES UTILISATEURS ==========
    
    def add_user(self, name: str, face_encoding_path: str = None, 
                 role: str = 'user', access_level: int = 1,
                 access_hours_start: str = '00:00', 
                 access_hours_end: str = '23:59',
                 allowed_days: str = 'Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday') -> int:
        """Ajoute un nouvel utilisateur"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO users (name, face_encoding_path, role, access_level, 
                                 access_hours_start, access_hours_end, allowed_days)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (name, face_encoding_path, role, access_level, 
                  access_hours_start, access_hours_end, allowed_days))
            
            user_id = cursor.lastrowid
            conn.commit()
            return user_id
        except sqlite3.IntegrityError:
            raise ValueError(f"L'utilisateur '{name}' existe déjà")
        finally:
            conn.close()
    
    def get_user(self, user_id: int) -> Optional[Dict]:
        """Récupère un utilisateur par son ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def get_user_by_name(self, name: str) -> Optional[Dict]:
        """Récupère un utilisateur par son nom"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE name = ?", (name,))
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def get_all_users(self, active_only: bool = False) -> List[Dict]:
        """Récupère tous les utilisateurs"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if active_only:
            cursor.execute("SELECT * FROM users WHERE is_active = 1 ORDER BY name")
        else:
            cursor.execute("SELECT * FROM users ORDER BY name")
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def update_user(self, user_id: int, **kwargs) -> bool:
        """Met à jour un utilisateur"""
        if not kwargs:
            return False
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Construire la requête dynamiquement
        allowed_fields = ['name', 'face_encoding_path', 'role', 'access_level', 
                         'is_active', 'access_hours_start', 'access_hours_end', 'allowed_days']
        
        updates = []
        values = []
        
        for key, value in kwargs.items():
            if key in allowed_fields:
                updates.append(f"{key} = ?")
                values.append(value)
        
        if not updates:
            conn.close()
            return False
        
        updates.append("updated_at = ?")
        values.append(datetime.now().isoformat())
        values.append(user_id)
        
        query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, values)
        
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        
        return success
    
    def delete_user(self, user_id: int) -> bool:
        """Supprime un utilisateur (soft delete)"""
        return self.update_user(user_id, is_active=0)
    
    def activate_user(self, user_id: int) -> bool:
        """Active un utilisateur"""
        return self.update_user(user_id, is_active=1)
    
    # ========== GESTION DES LOGS ==========
    
    def log_access(self, user_id: Optional[int], user_name: str, 
                   access_status: str, confidence: float = None,
                   image_path: str = None, ip_address: str = None,
                   device_info: str = None) -> int:
        """Enregistre une tentative d'accès"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO access_logs 
            (user_id, user_name, access_status, confidence, image_path, ip_address, device_info)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, user_name, access_status, confidence, image_path, ip_address, device_info))
        
        log_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return log_id
    
    def get_access_logs(self, limit: int = 100, user_id: int = None,
                       status: str = None, start_date: str = None,
                       end_date: str = None) -> List[Dict]:
        """Récupère les logs d'accès"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM access_logs WHERE 1=1"
        params = []
        
        if user_id:
            query += " AND user_id = ?"
            params.append(user_id)
        
        if status:
            query += " AND access_status = ?"
            params.append(status)
        
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_access_stats(self, days: int = 7) -> Dict:
        """Récupère les statistiques d'accès"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Total des tentatives
        cursor.execute("""
            SELECT COUNT(*) as total FROM access_logs 
            WHERE timestamp >= datetime('now', '-' || ? || ' days')
        """, (days,))
        total = cursor.fetchone()['total']
        
        # Accès autorisés
        cursor.execute("""
            SELECT COUNT(*) as authorized FROM access_logs 
            WHERE access_status = 'authorized' 
            AND timestamp >= datetime('now', '-' || ? || ' days')
        """, (days,))
        authorized = cursor.fetchone()['authorized']
        
        # Accès refusés
        cursor.execute("""
            SELECT COUNT(*) as denied FROM access_logs 
            WHERE access_status = 'denied' 
            AND timestamp >= datetime('now', '-' || ? || ' days')
        """, (days,))
        denied = cursor.fetchone()['denied']
        
        # Accès non reconnus
        cursor.execute("""
            SELECT COUNT(*) as unknown FROM access_logs 
            WHERE access_status = 'unknown' 
            AND timestamp >= datetime('now', '-' || ? || ' days')
        """, (days,))
        unknown = cursor.fetchone()['unknown']
        
        conn.close()
        
        return {
            'total': total,
            'authorized': authorized,
            'denied': denied,
            'unknown': unknown,
            'success_rate': (authorized / total * 100) if total > 0 else 0
        }
    
    # ========== GESTION DES ALERTES ==========
    
    def create_alert(self, alert_type: str, message: str, 
                    severity: str = 'medium', user_id: int = None) -> int:
        """Crée une alerte"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO alerts (alert_type, message, severity, user_id)
            VALUES (?, ?, ?, ?)
        """, (alert_type, message, severity, user_id))
        
        alert_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return alert_id
    
    def get_alerts(self, unresolved_only: bool = True, limit: int = 50) -> List[Dict]:
        """Récupère les alertes"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if unresolved_only:
            cursor.execute("""
                SELECT * FROM alerts 
                WHERE resolved = 0 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (limit,))
        else:
            cursor.execute("""
                SELECT * FROM alerts 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def resolve_alert(self, alert_id: int) -> bool:
        """Marque une alerte comme résolue"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("UPDATE alerts SET resolved = 1 WHERE id = ?", (alert_id,))
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        
        return success
    
    # ========== GESTION DES SESSIONS ==========
    
    def start_session(self, user_id: int) -> int:
        """Démarre une session d'accès"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO access_sessions (user_id) VALUES (?)
        """, (user_id,))
        
        session_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return session_id
    
    def end_session(self, session_id: int) -> bool:
        """Termine une session d'accès"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Calculer la durée
        cursor.execute("""
            SELECT session_start FROM access_sessions WHERE id = ?
        """, (session_id,))
        row = cursor.fetchone()
        
        if row:
            start_time = datetime.fromisoformat(row['session_start'])
            end_time = datetime.now()
            duration = int((end_time - start_time).total_seconds())
            
            cursor.execute("""
                UPDATE access_sessions 
                SET session_end = ?, duration_seconds = ?
                WHERE id = ?
            """, (end_time.isoformat(), duration, session_id))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            return success
        
        conn.close()
        return False

