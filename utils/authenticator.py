"""Authentification des utilisateurs avec bcrypt"""

import bcrypt
import pandas as pd
from models.user import User
from config import Config
from error.exceptions import AuthenticationError

class Authenticator:
    """Gère l'authentification des utilisateurs"""
    
    def __init__(self, config: Config):
        self._config = config
        self._users_file = config.metadata_path + '/users.csv'
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash un mot de passe avec bcrypt"""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """Vérifie un mot de passe contre son hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        except Exception:
            return False
    
    def authenticate(self, user: User) -> bool:
        """Authentifie un utilisateur"""
        try:
            # Charger les utilisateurs
            users_df = pd.read_csv(self._users_file)
            
            # Chercher l'utilisateur
            user_row = users_df[users_df['username'] == user.username]
            
            if user_row.empty:
                raise AuthenticationError(f"Utilisateur '{user.username}' introuvable")
            
            stored_password = user_row.iloc[0]['password']
            
            # Vérifier le mot de passe
            if self._config.hash_passwords:
                if not self.verify_password(user.password, stored_password):
                    raise AuthenticationError("Mot de passe incorrect")
            else:
                if user.password != stored_password:
                    raise AuthenticationError("Mot de passe incorrect")
            
            return True
        
        except AuthenticationError:
            raise
        except Exception as e:
            raise AuthenticationError(f"Erreur d'authentification: {e}")
    
    def get_user_with_role(self, username: str) -> User:
        """Récupère un utilisateur avec son rôle"""
        try:
            users_df = pd.read_csv(self._users_file)
            user_row = users_df[users_df['username'] == username]
            
            if user_row.empty:
                raise AuthenticationError(f"Utilisateur '{username}' introuvable")
            
            user = User(
                username=username,
                user_id=int(user_row.iloc[0]['user_id']),
                role=user_row.iloc[0]['role']
            )
            
            return user
        
        except Exception as e:
            raise AuthenticationError(f"Erreur de récupération de l'utilisateur: {e}")